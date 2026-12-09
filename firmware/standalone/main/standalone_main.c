/*
 * Standalone ESP32-S3 CSI logger.
 *
 * Wi-Fi CSI -> ring buffer -> microSD (raw binary + 1 Hz features + clock).
 * No PC, no inference. See ../README.md for the pin map and file formats.
 *
 * The CSI callback runs in the Wi-Fi task. It never touches the SD card; it
 * copies one record into a ring buffer and returns. A writer task drains the
 * ring, writes the raw record, and updates a 1 Hz feature accumulator.
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/time.h>

#include "freertos/FreeRTOS.h"
#include "freertos/ringbuf.h"
#include "freertos/task.h"

#include "driver/sdspi_host.h"
#include "driver/spi_common.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_random.h"
#include "esp_sntp.h"
#include "esp_timer.h"
#include "esp_vfs_fat.h"
#include "esp_wifi.h"
#include "nvs_flash.h"
#include "sdmmc_cmd.h"

#include "lwip/inet.h"
#include "lwip/sockets.h"
#include "ping/ping_sock.h"
#include "protocol_examples_common.h"

#include "esp_csi_gain_ctrl.h"

#define CSI_BUF_LEN 128
#define N_VALID 52
#define RING_BYTES (64 * 1024)
#define SD_MOUNT "/sdcard"

#define PIN_SD_CS 10
#define PIN_SD_MOSI 11
#define PIN_SD_SCK 12
#define PIN_SD_MISO 13
#define SPI_HOST_ID SPI2_HOST
// Initial bring-up: 4 MHz while the SD socket has no local decoupling.
// Raise to 10000 after the 100 nF + 10 uF are fitted and the 10 min run is clean.
#ifndef SD_FREQ_KHZ
#define SD_FREQ_KHZ 4000
#endif

#define SEND_FREQUENCY 100

static const char *TAG = "csi_sd";

typedef struct __attribute__((packed)) {
    uint32_t seq;
    uint32_t timestamp;      // board microseconds
    int8_t rssi;
    uint8_t rate;
    uint8_t sig_mode;
    uint8_t mcs;
    uint8_t cwb;
    uint8_t smoothing;
    uint8_t not_sounding;
    uint8_t aggregation;
    uint8_t stbc;
    uint8_t fec_coding;
    uint8_t sgi;
    int8_t noise_floor;
    uint8_t channel;
    uint8_t secondary_channel;
    uint8_t ant;
    uint16_t sig_len;
    uint8_t rx_format;       // reserved, set to 0
    uint16_t len;
    uint8_t first_word_invalid;
    uint8_t reserved;
    int16_t iq[CSI_BUF_LEN]; // imag, real interleaved, gain-compensated
} csi_record_t;

// 52 valid HT20 subcarriers: 1..26 and 38..63.
static const uint8_t s_valid[N_VALID] = {
    1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20,
    21, 22, 23, 24, 25, 26, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49,
    50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63
};

static RingbufHandle_t s_ring;
static volatile uint32_t s_seq;
static volatile uint32_t s_dropped;

static FILE *s_raw;
static FILE *s_feat;
static FILE *s_clock;
static time_t s_epoch;

static int64_t s_feat_t0;
static double s_sum[N_VALID];
static double s_sumsq[N_VALID];
static double s_rssi_sum;
static uint32_t s_feat_n;

static void wifi_csi_rx_cb(void *ctx, wifi_csi_info_t *info)
{
    if (!info || !info->buf) {
        return;
    }
    if (memcmp(info->mac, ctx, 6)) {
        return;
    }

    csi_record_t rec;
    memset(&rec, 0, sizeof(rec));
    rec.seq = s_seq++;
    rec.timestamp = info->rx_ctrl.timestamp;
    rec.rssi = info->rx_ctrl.rssi;
    rec.rate = info->rx_ctrl.rate;
    rec.sig_mode = info->rx_ctrl.sig_mode;
    rec.mcs = info->rx_ctrl.mcs;
    rec.cwb = info->rx_ctrl.cwb;
    rec.smoothing = info->rx_ctrl.smoothing;
    rec.not_sounding = info->rx_ctrl.not_sounding;
    rec.aggregation = info->rx_ctrl.aggregation;
    rec.stbc = info->rx_ctrl.stbc;
    rec.fec_coding = info->rx_ctrl.fec_coding;
    rec.sgi = info->rx_ctrl.sgi;
    rec.noise_floor = info->rx_ctrl.noise_floor;
    rec.channel = info->rx_ctrl.channel;
    rec.secondary_channel = info->rx_ctrl.secondary_channel;
    rec.ant = info->rx_ctrl.ant;
    rec.sig_len = info->rx_ctrl.sig_len;
    rec.len = info->len;
    rec.first_word_invalid = info->first_word_invalid ? 1 : 0;

    float compensate_gain = 1.0f;
#if CONFIG_IDF_TARGET_ESP32S3
    static int s_count = 0;
    static uint8_t agc_baseline = 0;
    static int8_t fft_baseline = 0;
    uint8_t agc_gain = 0;
    int8_t fft_gain = 0;
    esp_csi_gain_ctrl_get_rx_gain(&info->rx_ctrl, &agc_gain, &fft_gain);
    if (s_count < 100) {
        esp_csi_gain_ctrl_record_rx_gain(agc_gain, fft_gain);
    } else if (s_count == 100) {
        esp_csi_gain_ctrl_get_rx_gain_baseline(&agc_baseline, &fft_baseline);
    }
    esp_csi_gain_ctrl_get_gain_compensation(&compensate_gain, agc_gain, fft_gain);
    s_count++;
#endif

    int n = info->len;
    if (n > CSI_BUF_LEN) {
        n = CSI_BUF_LEN;
    }
    for (int i = 0; i < n; i++) {
        rec.iq[i] = (int16_t)(compensate_gain * (float)info->buf[i]);
    }

    if (xRingbufferSend(s_ring, &rec, sizeof(rec), 0) != pdTRUE) {
        s_dropped++;
    }
}

static void wifi_csi_init(void)
{
    wifi_csi_config_t csi_config = {
        .lltf_en = true,
        .htltf_en = false,
        .stbc_htltf2_en = false,
        .ltf_merge_en = true,
        .channel_filter_en = true,
        .manu_scale = true,
        .shift = true,
    };
    static wifi_ap_record_t s_ap_info = {0};
    ESP_ERROR_CHECK(esp_wifi_sta_get_ap_info(&s_ap_info));
    ESP_ERROR_CHECK(esp_wifi_set_csi_config(&csi_config));
    ESP_ERROR_CHECK(esp_wifi_set_csi_rx_cb(wifi_csi_rx_cb, s_ap_info.bssid));
    ESP_ERROR_CHECK(esp_wifi_set_csi(true));
}

static void wifi_ping_router_start(void)
{
    static esp_ping_handle_t ping_handle = NULL;
    esp_ping_config_t ping_config = ESP_PING_DEFAULT_CONFIG();
    ping_config.count = 0;
    ping_config.interval_ms = 1000 / SEND_FREQUENCY;
    ping_config.task_stack_size = 3072;
    ping_config.data_size = 1;

    esp_netif_ip_info_t local_ip;
    esp_netif_get_ip_info(esp_netif_get_handle_from_ifkey("WIFI_STA_DEF"), &local_ip);
    ping_config.target_addr.u_addr.ip4.addr = ip4_addr_get_u32(&local_ip.gw);
    ping_config.target_addr.type = ESP_IPADDR_TYPE_V4;

    esp_ping_callbacks_t cbs = {0};
    esp_ping_new_session(&ping_config, &cbs, &ping_handle);
    esp_ping_start(ping_handle);
}

static void start_sntp(void)
{
    setenv("TZ", "UTC", 1);
    tzset();
    esp_sntp_setoperatingmode(SNTP_OPMODE_POLL);
    esp_sntp_setservername(0, "pool.ntp.org");
    esp_sntp_init();

    for (int i = 0; i < 20; i++) {
        if (sntp_get_sync_status() == SNTP_SYNC_STATUS_COMPLETED) {
            ESP_LOGI(TAG, "SNTP synchronised: %lld", (long long)time(NULL));
            return;
        }
        vTaskDelay(pdMS_TO_TICKS(500));
    }
    ESP_LOGW(TAG, "SNTP not synchronised; unix_s will be 0");
}

static esp_err_t mount_sd(void)
{
    esp_vfs_fat_sdmmc_mount_config_t mount_config = {
        .format_if_mount_failed = false,
        .max_files = 5,
        .allocation_unit_size = 16 * 1024,
    };

    sdmmc_host_t host = SDSPI_HOST_DEFAULT();
    host.slot = SPI_HOST_ID;
    host.max_freq_khz = SD_FREQ_KHZ;

    spi_bus_config_t bus = {
        .mosi_io_num = PIN_SD_MOSI,
        .miso_io_num = PIN_SD_MISO,
        .sclk_io_num = PIN_SD_SCK,
        .quadwp_io_num = -1,
        .quadhd_io_num = -1,
        .max_transfer_sz = 4096,
    };
    ESP_ERROR_CHECK(spi_bus_initialize(SPI_HOST_ID, &bus, SPI_DMA_CH_AUTO));

    sdspi_device_config_t slot = SDSPI_DEVICE_CONFIG_DEFAULT();
    slot.gpio_cs = PIN_SD_CS;
    slot.host_id = SPI_HOST_ID;

    sdmmc_card_t *card = NULL;
    esp_err_t err = esp_vfs_fat_sdspi_mount(SD_MOUNT, &host, &slot,
                                            &mount_config, &card);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "SD mount failed: %s", esp_err_to_name(err));
        return err;
    }
    sdmmc_card_print_info(stdout, card);
    return ESP_OK;
}

static esp_err_t open_files(void)
{
    s_epoch = time(NULL);
    if (s_epoch < 1700000000) {
        // No SNTP: use a random boot tag so files from different boots do not
        // collide. unix_s in the feature/clock CSVs stays 0.
        s_epoch = (time_t)(esp_random() & 0x7fffffff);
    }

    char path[96];
    snprintf(path, sizeof(path), SD_MOUNT "/csi_%ld.bin", (long)s_epoch);
    s_raw = fopen(path, "wb");
    snprintf(path, sizeof(path), SD_MOUNT "/feat_%ld.csv", (long)s_epoch);
    s_feat = fopen(path, "w");
    snprintf(path, sizeof(path), SD_MOUNT "/clock_%ld.csv", (long)s_epoch);
    s_clock = fopen(path, "w");
    if (!s_raw || !s_feat || !s_clock) {
        ESP_LOGE(TAG, "cannot open output files on %s", SD_MOUNT);
        return ESP_FAIL;
    }
    setvbuf(s_raw, NULL, _IOFBF, 16 * 1024);

    fputs("unix_s,board_us,seq,rssi,gain,nsd", s_feat);
    for (int j = 0; j < N_VALID; j++) {
        fprintf(s_feat, ",mean%d", j);
    }
    for (int j = 0; j < N_VALID; j++) {
        fprintf(s_feat, ",sd%d", j);
    }
    fputc('\n', s_feat);
    fputs("unix_s,board_us,seq\n", s_clock);

    snprintf(path, sizeof(path), SD_MOUNT "/meta_%ld.txt", (long)s_epoch);
    FILE *meta = fopen(path, "w");
    if (meta) {
        fprintf(meta, "firmware=standalone-v1\n");
        fprintf(meta, "start_epoch=%ld\n", (long)s_epoch);
        fprintf(meta, "record_size=%zu\n", sizeof(csi_record_t));
        fprintf(meta, "pin_cs=%d\npin_mosi=%d\npin_sck=%d\npin_miso=%d\n",
                PIN_SD_CS, PIN_SD_MOSI, PIN_SD_SCK, PIN_SD_MISO);
        fprintf(meta, "sd_freq_khz=%d\n", SD_FREQ_KHZ);
        fprintf(meta, "valid_subcarriers=1-26,38-63\n");
        fclose(meta);
    }
    return ESP_OK;
}

static void feature_update(const csi_record_t *rec)
{
    for (int j = 0; j < N_VALID; j++) {
        int idx = s_valid[j];
        double im = (double)rec->iq[2 * idx];
        double re = (double)rec->iq[2 * idx + 1];
        double a = hypot(im, re);
        s_sum[j] += a;
        s_sumsq[j] += a * a;
    }
    s_rssi_sum += (double)rec->rssi;
    s_feat_n++;

    int64_t now_us = esp_timer_get_time();
    if (now_us - s_feat_t0 < 1000000) {
        return;
    }
    if (s_feat_n == 0) {
        s_feat_t0 = now_us;
        return;
    }

    double mean[N_VALID];
    double sd[N_VALID];
    double gain = 0.0;
    double nsd = 0.0;
    for (int j = 0; j < N_VALID; j++) {
        mean[j] = s_sum[j] / (double)s_feat_n;
        double var = s_sumsq[j] / (double)s_feat_n - mean[j] * mean[j];
        sd[j] = sqrt(var > 0.0 ? var : 0.0);
        gain += mean[j];
        nsd += sd[j] / (mean[j] + 1e-9);
    }
    gain /= (double)N_VALID;
    nsd /= (double)N_VALID;

    time_t t = time(NULL);
    long unix_s = (t > 1700000000) ? (long)t : 0;
    double rssi = s_rssi_sum / (double)s_feat_n;

    fprintf(s_feat, "%ld,%lld,%lu,%.2f,%.4f,%.6f",
            unix_s, (long long)now_us, (unsigned long)rec->seq, rssi, gain, nsd);
    for (int j = 0; j < N_VALID; j++) {
        fprintf(s_feat, ",%.4f", mean[j]);
    }
    for (int j = 0; j < N_VALID; j++) {
        fprintf(s_feat, ",%.4f", sd[j]);
    }
    fputc('\n', s_feat);
    fflush(s_feat);

    fprintf(s_clock, "%ld,%lld,%lu\n",
            unix_s, (long long)now_us, (unsigned long)rec->seq);
    fflush(s_clock);

    memset(s_sum, 0, sizeof(s_sum));
    memset(s_sumsq, 0, sizeof(s_sumsq));
    s_rssi_sum = 0.0;
    s_feat_n = 0;
    s_feat_t0 = now_us;
}

static void sd_writer_task(void *arg)
{
    (void)arg;
    s_feat_t0 = esp_timer_get_time();
    int64_t last_flush = 0;
    uint32_t last_dropped = 0;

    while (true) {
        size_t len = 0;
        csi_record_t *rec = (csi_record_t *)xRingbufferReceive(s_ring, &len,
                                                               portMAX_DELAY);
        if (!rec) {
            continue;
        }
        if (len == sizeof(csi_record_t)) {
            if (fwrite(rec, 1, sizeof(csi_record_t), s_raw) != sizeof(csi_record_t)) {
                ESP_LOGE(TAG, "raw write failed");
            }
            feature_update(rec);

            int64_t now = esp_timer_get_time();
            if (now - last_flush > 1000000) {
                fflush(s_raw);
                last_flush = now;
            }
            if (s_dropped != last_dropped) {
                ESP_LOGW(TAG, "ring drops: %lu", (unsigned long)s_dropped);
                last_dropped = s_dropped;
            }
        }
        vRingbufferReturnItem(s_ring, rec);
    }
}

void app_main(void)
{
    ESP_ERROR_CHECK(nvs_flash_init());
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());

    ESP_ERROR_CHECK(example_connect());
    start_sntp();

    s_ring = xRingbufferCreate(RING_BYTES, RINGBUF_TYPE_NOSPLIT);
    if (!s_ring) {
        ESP_LOGE(TAG, "cannot create ring buffer");
        return;
    }
    if (mount_sd() != ESP_OK || open_files() != ESP_OK) {
        ESP_LOGE(TAG, "storage not ready; not starting CSI");
        return;
    }

    xTaskCreate(sd_writer_task, "sd_writer", 8192, NULL, 5, NULL);
    wifi_csi_init();
    wifi_ping_router_start();
    ESP_LOGI(TAG, "standalone logger running");
}
