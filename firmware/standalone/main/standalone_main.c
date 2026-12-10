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
#include <errno.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/time.h>

#include "freertos/FreeRTOS.h"
#include "freertos/ringbuf.h"
#include "freertos/task.h"

#include "driver/sdspi_host.h"
#include "driver/spi_common.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_random.h"
#include "esp_sntp.h"
#include "esp_timer.h"
#include "esp_vfs_fat.h"
#include "esp_wifi.h"
#include "led_strip.h"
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

// One-shot destructive format at boot. Flash with this set to 0 for normal
// operation; 64 KB clusters keep the FAT tables as small as FatFS allows.
#define FORMAT_SD_ON_BOOT 0
#define SD_ALLOC_UNIT (64 * 1024)

/*
 * Self-scheduled session. The firmware writes schedule.csv with exact board_us
 * boundaries and uses the on-board RGB LED as the cue, so no PC, phone timer
 * or SNTP is needed to label the blocks.
 *
 * DevKitC-1 revision: v1.0 RGB LED = GPIO48, v1.1 = GPIO38. Both are driven;
 * the unconnected one is harmless.
 */
#define SESSION_BLOCK_S 60
#define SESSION_CYCLES 5
#define SESSION_START_AT_S 60
#define SESSION_TAIL_S 10
#define SESSION_COND_A "empty_room"
#define SESSION_COND_B "person_in_zone_static"
#define LED_GPIO_V10 48
#define LED_GPIO_V11 38

// Set to 1 for a standalone LED colour test (red/green/blue/yellow/white/off).
#define LED_TEST 0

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
static FILE *s_sched;
static time_t s_epoch;
static sdmmc_card_t *s_card;

static volatile bool s_stop;
static volatile bool s_stopped;
static volatile bool s_failed;
static led_strip_handle_t s_led_v10;
static led_strip_handle_t s_led_v11;

static int64_t s_feat_t0;
static double s_sum[N_VALID];
static double s_sumsq[N_VALID];
static double s_rssi_sum;
static uint32_t s_feat_n;

/*
 * SD rail monitor.
 *
 * A 10k/10k divider on the microSD socket's 3V3 pin feeds GPIO4 (ADC1_CH3),
 * so the ADC pin sees half the rail. Readings are doubled to report the
 * actual socket voltage in mV.
 */
#define RAIL_ADC_CHANNEL ADC_CHANNEL_3
#define RAIL_ADC_ATTEN ADC_ATTEN_DB_12
#define RAIL_POLL_MS 20
#define RAIL_DIP_MV 3000
#define RAIL_LOW_MV 3150
#define RAIL_DIVIDER_MUL 2

static adc_oneshot_unit_handle_t s_adc;
static adc_cali_handle_t s_adc_cali;
static volatile int s_vbus_mv;

static int rail_adc_to_mv(int raw)
{
    int mv = 0;
    if (s_adc_cali &&
        adc_cali_raw_to_voltage(s_adc_cali, raw, &mv) == ESP_OK) {
        return mv * RAIL_DIVIDER_MUL;
    }
    // Fallback without calibration: assume ~3.1 V full scale at 12 dB.
    return raw * 3100 / 4095 * RAIL_DIVIDER_MUL;
}

static esp_err_t rail_monitor_init(void)
{
    adc_oneshot_unit_init_cfg_t unit_cfg = {
        .unit_id = ADC_UNIT_1,
    };
    esp_err_t err = adc_oneshot_new_unit(&unit_cfg, &s_adc);
    if (err != ESP_OK) {
        ESP_LOGW(TAG, "ADC unit init failed: %s", esp_err_to_name(err));
        return err;
    }

    adc_oneshot_chan_cfg_t chan_cfg = {
        .atten = RAIL_ADC_ATTEN,
        .bitwidth = ADC_BITWIDTH_DEFAULT,
    };
    err = adc_oneshot_config_channel(s_adc, RAIL_ADC_CHANNEL, &chan_cfg);
    if (err != ESP_OK) {
        ESP_LOGW(TAG, "ADC channel init failed: %s", esp_err_to_name(err));
        return err;
    }

    adc_cali_curve_fitting_config_t cali_cfg = {
        .unit_id = ADC_UNIT_1,
        .chan = RAIL_ADC_CHANNEL,
        .atten = RAIL_ADC_ATTEN,
        .bitwidth = ADC_BITWIDTH_DEFAULT,
    };
    err = adc_cali_create_scheme_curve_fitting(&cali_cfg, &s_adc_cali);
    if (err != ESP_OK) {
        ESP_LOGW(TAG, "ADC calibration unavailable: %s; using raw scaling",
                 esp_err_to_name(err));
        s_adc_cali = NULL;
    }

    int raw = 0;
    if (adc_oneshot_read(s_adc, RAIL_ADC_CHANNEL, &raw) == ESP_OK) {
        ESP_LOGI(TAG, "SD rail monitor on GPIO4: raw=%d, %d mV at socket",
                 raw, rail_adc_to_mv(raw));
    }
    return ESP_OK;
}

static void rail_monitor_task(void *arg)
{
    (void)arg;
    TickType_t last_wake = xTaskGetTickCount();
    int64_t win_start = esp_timer_get_time();
    int win_min = INT32_MAX;
    int win_max = 0;
    int all_min = INT32_MAX;
    int read_errors = 0;

    while (true) {
        int raw = 0;
        if (adc_oneshot_read(s_adc, RAIL_ADC_CHANNEL, &raw) == ESP_OK) {
            int mv = rail_adc_to_mv(raw);
            s_vbus_mv = mv;
            if (mv < win_min) {
                win_min = mv;
            }
            if (mv > win_max) {
                win_max = mv;
            }
            if (mv < all_min) {
                all_min = mv;
            }
            read_errors = 0;
        } else if (++read_errors == 1 || read_errors % 500 == 0) {
            ESP_LOGW(TAG, "SD rail ADC read failed (%d in a row)",
                     read_errors);
        }

        int64_t now = esp_timer_get_time();
        if (now - win_start >= 1000000) {
            ESP_LOGI(TAG,
                     "SD 3V3: %d mV (1s min %d, max %d, all-min %d)",
                     s_vbus_mv, win_min == INT32_MAX ? 0 : win_min, win_max,
                     all_min == INT32_MAX ? 0 : all_min);
            if (win_min < RAIL_DIP_MV) {
                ESP_LOGW(TAG, "SD rail DIP below %.1f V: %d mV",
                         RAIL_DIP_MV / 1000.0, win_min);
            } else if (win_min < RAIL_LOW_MV) {
                ESP_LOGW(TAG, "SD rail low: %d mV", win_min);
            }
            win_start = now;
            win_min = INT32_MAX;
            win_max = 0;
        }
        vTaskDelayUntil(&last_wake, pdMS_TO_TICKS(RAIL_POLL_MS));
    }
}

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
        .allocation_unit_size = SD_ALLOC_UNIT,
    };

    sdmmc_host_t host = SDSPI_HOST_DEFAULT();
    host.slot = SPI_HOST_ID;
    host.max_freq_khz = SD_FREQ_KHZ;
    // SDXC cards can hold the bus for tens of seconds while internally
    // erasing/programming. The 5 s default turns that into a bus timeout, and
    // SPI mode has no recovery path; 30 s is long enough to tell a slow card
    // apart from a hung one without blocking the writer for minutes.
    host.command_timeout_ms = 30000;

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
    s_card = card;
    sdmmc_card_print_info(stdout, card);
    return ESP_OK;
}

static FILE *open_output(const char *path, const char *mode)
{
    FILE *f = fopen(path, mode);
    if (!f) {
        ESP_LOGE(TAG, "open %s failed: errno %d (%s)", path, errno,
                 strerror(errno));
    }
    return f;
}

static esp_err_t open_files(void)
{
    s_epoch = time(NULL);
    if (s_epoch < 1700000000) {
        // No SNTP: use a random boot tag so files from different boots do not
        // collide. unix_s in the feature/clock CSVs stays 0.
        s_epoch = (time_t)(esp_random() & 0x7fffffff);
    }

    char path_raw[96];
    char path_feat[96];
    char path_clock[96];
    char path_sched[96];
    snprintf(path_raw, sizeof(path_raw), SD_MOUNT "/csi_%ld.bin", (long)s_epoch);
    snprintf(path_feat, sizeof(path_feat), SD_MOUNT "/feat_%ld.csv", (long)s_epoch);
    snprintf(path_clock, sizeof(path_clock), SD_MOUNT "/clock_%ld.csv", (long)s_epoch);
    snprintf(path_sched, sizeof(path_sched), SD_MOUNT "/schedule_%ld.csv", (long)s_epoch);
    s_raw = open_output(path_raw, "wb");
    s_feat = open_output(path_feat, "w");
    s_clock = open_output(path_clock, "w");
    s_sched = open_output(path_sched, "w");
    if (!s_raw || !s_feat || !s_clock || !s_sched) {
        ESP_LOGE(TAG, "cannot open output files on %s", SD_MOUNT);
        if (s_raw) {
            fclose(s_raw);
            s_raw = NULL;
            remove(path_raw);
        }
        if (s_feat) {
            fclose(s_feat);
            s_feat = NULL;
            remove(path_feat);
        }
        if (s_clock) {
            fclose(s_clock);
            s_clock = NULL;
            remove(path_clock);
        }
        if (s_sched) {
            fclose(s_sched);
            s_sched = NULL;
            remove(path_sched);
        }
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
    fputs("block,condition,start_us,end_us,start_unix\n", s_sched);
    fflush(s_feat);
    fflush(s_clock);
    fflush(s_sched);
    fsync(fileno(s_raw));
    fsync(fileno(s_feat));
    fsync(fileno(s_clock));
    fsync(fileno(s_sched));

    char path_meta[96];
    snprintf(path_meta, sizeof(path_meta), SD_MOUNT "/meta_%ld.txt", (long)s_epoch);
    FILE *meta = open_output(path_meta, "w");
    if (!meta) {
        ESP_LOGW(TAG, "meta file not written (capture continues)");
    } else {
        fprintf(meta, "firmware=standalone-v1\n");
        fprintf(meta, "start_epoch=%ld\n", (long)s_epoch);
        fprintf(meta, "record_size=%zu\n", sizeof(csi_record_t));
        fprintf(meta, "pin_cs=%d\npin_mosi=%d\npin_sck=%d\npin_miso=%d\n",
                PIN_SD_CS, PIN_SD_MOSI, PIN_SD_SCK, PIN_SD_MISO);
        fprintf(meta, "sd_freq_khz=%d\n", SD_FREQ_KHZ);
        fprintf(meta, "valid_subcarriers=1-26,38-63\n");
        fprintf(meta, "session_block_s=%d\n", SESSION_BLOCK_S);
        fprintf(meta, "session_cycles=%d\n", SESSION_CYCLES);
        fprintf(meta, "session_start_at_s=%d\n", SESSION_START_AT_S);
        fprintf(meta, "session_cond_a=%s\n", SESSION_COND_A);
        fprintf(meta, "session_cond_b=%s\n", SESSION_COND_B);
        fprintf(meta, "led_gpio_v10=%d\nled_gpio_v11=%d\n",
                LED_GPIO_V10, LED_GPIO_V11);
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
    fsync(fileno(s_feat));

    fprintf(s_clock, "%ld,%lld,%lu\n",
            unix_s, (long long)now_us, (unsigned long)rec->seq);
    fflush(s_clock);
    fsync(fileno(s_clock));

    memset(s_sum, 0, sizeof(s_sum));
    memset(s_sumsq, 0, sizeof(s_sumsq));
    s_rssi_sum = 0.0;
    s_feat_n = 0;
    s_feat_t0 = now_us;
}

static void close_data_files(void)
{
    if (s_raw) {
        fflush(s_raw);
        fclose(s_raw);
        s_raw = NULL;
    }
    if (s_feat) {
        fflush(s_feat);
        fclose(s_feat);
        s_feat = NULL;
    }
    if (s_clock) {
        fflush(s_clock);
        fclose(s_clock);
        s_clock = NULL;
    }
}

static void sd_writer_task(void *arg)
{
    (void)arg;
    s_feat_t0 = esp_timer_get_time();
    int64_t last_flush = 0;
    int64_t last_health = 0;
    uint32_t last_dropped = 0;
    uint64_t total_bytes = 0;
    uint32_t total_records = 0;

    while (true) {
        if (s_stop) {
            break;
        }
        size_t len = 0;
        csi_record_t *rec = (csi_record_t *)xRingbufferReceive(
            s_ring, &len, pdMS_TO_TICKS(100));
        if (!rec) {
            if (s_stop) {
                break;
            }
            continue;
        }
        if (len == sizeof(csi_record_t)) {
            int64_t wr0 = esp_timer_get_time();
            size_t wr = fwrite(rec, 1, sizeof(csi_record_t), s_raw);
            int64_t wr_us = esp_timer_get_time() - wr0;
            if (wr != sizeof(csi_record_t)) {
                ESP_LOGE(TAG,
                         "raw write failed after %lld ms (SD 3V3 %d mV); "
                         "stopping writer",
                         (long long)(wr_us / 1000), s_vbus_mv);
                close_data_files();
                s_failed = true;
                s_stop = true;
                s_stopped = true;
                vRingbufferReturnItem(s_ring, rec);
                vTaskDelete(NULL);
            } else {
                total_bytes += wr;
                total_records++;
                if (wr_us > 500000) {
                    ESP_LOGW(TAG, "slow raw write: %lld ms (SD 3V3 %d mV)",
                             (long long)(wr_us / 1000), s_vbus_mv);
                }
            }
            feature_update(rec);

            int64_t now = esp_timer_get_time();
            if (now - last_flush > 1000000) {
                int64_t fl0 = esp_timer_get_time();
                fflush(s_raw);
                int64_t fl_ms = (esp_timer_get_time() - fl0) / 1000;
                int64_t fs0 = esp_timer_get_time();
                if (fsync(fileno(s_raw)) != 0) {
                    ESP_LOGW(TAG, "fsync raw failed: errno %d", errno);
                }
                int64_t fs_ms = (esp_timer_get_time() - fs0) / 1000;
                if (fl_ms > 500) {
                    ESP_LOGW(TAG, "slow flush: %lld ms", (long long)fl_ms);
                }
                if (fs_ms > 500) {
                    ESP_LOGW(TAG, "slow fsync: %lld ms", (long long)fs_ms);
                }
                last_flush = now;
            }
            if (s_dropped != last_dropped) {
                ESP_LOGW(TAG, "ring drops: %lu", (unsigned long)s_dropped);
                last_dropped = s_dropped;
            }
            if (now - last_health > 10000000) {
                ESP_LOGI(TAG, "alive: rec=%lu bytes=%llu drops=%lu",
                         (unsigned long)total_records,
                         (unsigned long long)total_bytes,
                         (unsigned long)s_dropped);
                last_health = now;
            }
        }
        vRingbufferReturnItem(s_ring, rec);
    }

    close_data_files();
    s_stopped = true;
    vTaskDelete(NULL);
}

static void led_init_one(int gpio, led_strip_handle_t *out)
{
    led_strip_config_t strip_cfg = {
        .strip_gpio_num = gpio,
        .max_leds = 1,
    };
    led_strip_rmt_config_t rmt_cfg = {
        .resolution_hz = 10 * 1000 * 1000,
        .flags.with_dma = false,
    };
    esp_err_t err = led_strip_new_rmt_device(&strip_cfg, &rmt_cfg, out);
    if (err != ESP_OK) {
        ESP_LOGW(TAG, "RGB LED init failed on GPIO%d: %s", gpio,
                 esp_err_to_name(err));
        *out = NULL;
    }
}

static void led_set_rgb(led_strip_handle_t strip, uint8_t r, uint8_t g,
                        uint8_t b)
{
    if (!strip) {
        return;
    }
    led_strip_set_pixel(strip, 0, r, g, b);
    led_strip_refresh(strip);
}

static void session_led_rgb(uint8_t r, uint8_t g, uint8_t b)
{
    led_set_rgb(s_led_v10, r, g, b);
    led_set_rgb(s_led_v11, r, g, b);
}

static void led_blink(int times, int on_ms, int off_ms, uint8_t level)
{
    for (int i = 0; i < times; i++) {
        session_led_rgb(0, 0, level);
        vTaskDelay(pdMS_TO_TICKS(on_ms));
        session_led_rgb(0, 0, 0);
        vTaskDelay(pdMS_TO_TICKS(off_ms));
    }
}

static void session_task(void *arg)
{
    (void)arg;
    led_init_one(LED_GPIO_V10, &s_led_v10);
    led_init_one(LED_GPIO_V11, &s_led_v11);

    const int64_t block_us = (int64_t)SESSION_BLOCK_S * 1000000;
    int64_t now0 = esp_timer_get_time();
    int64_t block_start = (int64_t)SESSION_START_AT_S * 1000000;
    if (block_start < now0 + 1000000) {
        block_start = now0 + 1000000;
    }

    ESP_LOGI(TAG,
             "session: %d cycles x %d s; block 1 at %d s after reset. "
             "Start a %d s timer when you power on/RST; blue LED is optional",
             SESSION_CYCLES, SESSION_BLOCK_S, SESSION_START_AT_S,
             SESSION_BLOCK_S);

    bool led_on = false;
    while (esp_timer_get_time() < block_start && !s_stop) {
        led_on = !led_on;
        session_led_rgb(0, 0, led_on ? 255 : 0);
        vTaskDelay(pdMS_TO_TICKS(500));
    }
    session_led_rgb(0, 0, 0);

    for (int i = 0; i < SESSION_CYCLES * 2 && !s_stop; i++) {
        bool empty = (i % 2) == 0;
        const char *cond = empty ? SESSION_COND_A : SESSION_COND_B;
        session_led_rgb(0, 0, empty ? 0 : 255);

        int64_t start = esp_timer_get_time();
        int64_t end = start + block_us;
        time_t now = time(NULL);
        long unix_s = (now > 1700000000) ? (long)now : 0;
        if (s_sched) {
            fprintf(s_sched, "%d,%s,%lld,%lld,%ld\n", i + 1, cond,
                    (long long)start, (long long)end, unix_s);
            fflush(s_sched);
            fsync(fileno(s_sched));
        }
        ESP_LOGI(TAG, "block %d/%d: %s (%lld ms)", i + 1,
                 SESSION_CYCLES * 2, cond, (long long)(start / 1000));

        while (esp_timer_get_time() < end && !s_stop) {
            vTaskDelay(pdMS_TO_TICKS(50));
        }
    }

    // Short tail, then stop the writer so the files are closed cleanly.
    session_led_rgb(0, 0, 0);
    int64_t tail_end = esp_timer_get_time() +
                       (int64_t)SESSION_TAIL_S * 1000000;
    while (esp_timer_get_time() < tail_end && !s_stop) {
        vTaskDelay(pdMS_TO_TICKS(50));
    }

    s_stop = true;
    for (int i = 0; i < 1200 && !s_stopped; i++) {
        vTaskDelay(pdMS_TO_TICKS(50));
    }
    if (s_sched) {
        fclose(s_sched);
        s_sched = NULL;
    }
    if (s_failed) {
        ESP_LOGE(TAG, "session ended with an SD write failure");
        led_blink(10, 100, 100, 255);
    } else if (s_stopped) {
        ESP_LOGI(TAG, "session complete; safe to power off");
        led_blink(3, 150, 150, 255);
    } else {
        ESP_LOGE(TAG, "session ended but writer did not stop");
        led_blink(10, 100, 100, 255);
    }
    session_led_rgb(0, 0, 0);
    vTaskDelete(NULL);
}

#if LED_TEST
static void led_test_task(void *arg)
{
    (void)arg;
    led_init_one(LED_GPIO_V10, &s_led_v10);
    led_init_one(LED_GPIO_V11, &s_led_v11);

    static const struct {
        const char *name;
        uint8_t r, g, b;
    } colors[] = {
        {"red", 255, 0, 0},    {"green", 0, 255, 0},   {"blue", 0, 0, 255},
        {"yellow", 255, 255, 0}, {"white", 128, 128, 128}, {"off", 0, 0, 0},
    };

    for (int round = 0; round < 2; round++) {
        for (size_t i = 0; i < sizeof(colors) / sizeof(colors[0]); i++) {
            ESP_LOGI(TAG, "LED test: %s", colors[i].name);
            session_led_rgb(colors[i].r, colors[i].g, colors[i].b);
            vTaskDelay(pdMS_TO_TICKS(6000));
        }
    }
    ESP_LOGI(TAG, "LED test done");
    session_led_rgb(0, 0, 4);
    s_stop = true;
    for (int i = 0; i < 200 && !s_stopped; i++) {
        vTaskDelay(pdMS_TO_TICKS(50));
    }
    if (s_sched) {
        fclose(s_sched);
        s_sched = NULL;
    }
    vTaskDelete(NULL);
}

#endif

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
    if (rail_monitor_init() == ESP_OK) {
        xTaskCreate(rail_monitor_task, "rail_monitor", 3072, NULL, 3, NULL);
    }
    if (mount_sd() != ESP_OK) {
        ESP_LOGE(TAG, "storage not ready; not starting CSI");
        return;
    }
#if FORMAT_SD_ON_BOOT
    ESP_LOGW(TAG, "FORMAT_SD_ON_BOOT: erasing all files on %s", SD_MOUNT);
    esp_err_t fmt = esp_vfs_fat_sdcard_format(SD_MOUNT, s_card);
    if (fmt != ESP_OK) {
        ESP_LOGE(TAG, "SD format failed: %s", esp_err_to_name(fmt));
        return;
    }
    ESP_LOGI(TAG, "SD format complete");
#endif
    if (open_files() != ESP_OK) {
        ESP_LOGE(TAG, "storage not ready; not starting CSI");
        return;
    }

    xTaskCreate(sd_writer_task, "sd_writer", 8192, NULL, 5, NULL);
#if LED_TEST
    xTaskCreate(led_test_task, "led_test", 3072, NULL, 6, NULL);
#else
    xTaskCreate(session_task, "session", 3072, NULL, 6, NULL);
#endif
    wifi_csi_init();
    wifi_ping_router_start();
    ESP_LOGI(TAG, "standalone logger running");
}
