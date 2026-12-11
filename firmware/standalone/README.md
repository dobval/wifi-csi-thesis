# Standalone CSI logger (ESP32-S3)

This is the first standalone build: Wi-Fi CSI capture to microSD plus a 1 Hz
feature stream. No PC, no on-device inference yet. It is a **new rig**: the
powerbank/SD wiring changes the channel, so re-tape and re-record the empty
baseline before comparing it with the PC-powered captures.

## Pin map — verified against the ESP32-S3-DevKitC-1 header tables

Use the **J1** header. GPIO10–13 are exposed and free; they are the FSPI/SPI2
pins. GPIO35–37 are the octal PSRAM/flash pins on the N16R8 module and must not
be used.

| Signal | GPIO | J1 pin | Notes |
|---|---|---|---|
| SD CS | **10** | 16 | chip select |
| SD MOSI | **11** | 17 | FSPID |
| SD SCK | **12** | 18 | FSPICLK |
| SD MISO | **13** | 19 | FSPIQ |
| 3V3 | — | 1 or 2 | 3.3 V to the SD breakout |
| GND | — | 22 | ground |

Avoid: GPIO0/3/45/46 (straps), GPIO19/20 (native USB), GPIO43/44 (UART0),
GPIO35/36/37 (octal PSRAM/flash), GPIO38/48 (RGB LED; board revision dependent).

### Wiring notes

- Use a **3.3 V-native** microSD breakout. Many modules have a 5 V regulator and
  a level shifter; powering them from 3.3 V can drop the regulator out. If your
  module has a 3.3 V pin and 3.3 V logic, use that.
- Add **100 nF + 10 µF** decoupling at the SD socket. SD cards draw current
  spikes; without local decoupling the socket rail dips by a few hundred mV on
  writes. The 16 GB bring-up card tolerated the dips at 4 MHz, but fit the caps
  before raising the clock.
- Add a **10 kΩ pull-up on CS to 3.3 V** so the card is deselected during boot.
- Keep the SD breakout and wires **away from the PCB antenna** (the antenna is at
  the end of the module). Mount the breakout below/behind the board, not on top
  of the antenna. This is a new reflector; re-baseline.
- Keep SPI wires short (<10 cm). **4 MHz is the operating point**
  (`SD_FREQ_KHZ 4000`): the stream needs ~29 KB/s, while 4 MHz SPI provides
  roughly 250 KB/s. Raising to **10 MHz** is optional and only worth trying
  with the 100 nF + 10 µF fitted; without them it reduces signal margin for no
  useful gain.
- Use a **16–32 GB FAT32** card. The 512 GB SDXC card used for the first
  attempts was defective (mounted, then locked up on writes); the firmware does
  not format on mount failure.

## Build

The project expects the pinned ESP-IDF v5.3.6 and the esp-csi component registry
entry (`esp_csi_gain_ctrl`).

```bash
. ~/esp/esp-idf/export.sh
cd firmware/standalone
idf.py set-target esp32s3
idf.py menuconfig
#   Example Connection Configuration -> Wi-Fi SSID / password
#   (or copy the machine-local sdkconfig from csi_recv_router)
idf.py build
idf.py -p /dev/ttyACM0 -b 921600 flash monitor
```

`sdkconfig` is machine-local and gitignored (Wi-Fi credentials). The non-secret
defaults are in `sdkconfig.defaults`; the 16 MB flash and custom partition table
are set there.

## What it writes

On the SD card, one folder per boot is not created; the files share a timestamp:

| file | content |
|---|---|
| `csi_<epoch>.bin` | raw CSI records, packed `csi_record_t` (see below) |
| `feat_<epoch>.csv` | 1 Hz features: `unix_s,board_us,seq,rssi,gain,nsd,mean0..51,sd0..51` |
| `clock_<epoch>.csv` | `unix_s,board_us,seq` at 1 Hz, for alignment |
| `meta_<epoch>.txt` | firmware, pin map, start time, struct size |

If SNTP is not synced, `unix_s` is 0 and the board timer is the only clock; the
filename tag is a random boot tag (so boots do not overwrite each other), and
the `meta` file records the boot tag and start time.

## Raw record layout (`csi_record_t`, packed, 286 B)

| offset | type | field |
|---|---|---|
| 0 | u32 | seq |
| 4 | u32 | timestamp (board µs) |
| 8 | i8 | rssi |
| 9 | u8 | rate |
| 10 | u8 | sig_mode |
| 11 | u8 | mcs |
| 12 | u8 | cwb |
| 13 | u8 | smoothing |
| 14 | u8 | not_sounding |
| 15 | u8 | aggregation |
| 16 | u8 | stbc |
| 17 | u8 | fec_coding |
| 18 | u8 | sgi |
| 19 | i8 | noise_floor |
| 20 | u8 | channel |
| 21 | u8 | secondary_channel |
| 22 | u8 | ant |
| 23 | u16 | sig_len |
| 25 | u8 | rx_format |
| 26 | u16 | len |
| 28 | u8 | first_word_invalid |
| 29 | u8 | reserved |
| 30 | i16[128] | I/Q, imag/real interleaved, gain-compensated |

The 128 I/Q values are the same 64 complex slots as the PC CSV; the 52 valid
subcarriers are indices `1–26, 38–63` (0 and 27–37 are null).

Convert a raw file to the PC CSV format with:

```bash
python3 tools/parse_standalone.py /sdcard/csi_<epoch>.bin --out data/standalone/csi.csv
```

The parser writes the same 25 columns as `csi.csv`, so `probe_alt.py` and
`probe_motion.py` can read it. The standalone capture has no alternating
schedule; create a `schedule.csv` manually or use the 1 Hz `feat_*.csv`.

## Feature definition

For each 1 s window, over the 52 valid subcarriers:

- `gain = mean(|H|)` over subcarriers;
- `nsd = mean(sd(|H|) / mean(|H|))` over subcarriers;
- `mean0..51`, `sd0..51` are the per-subcarrier values;
- `rssi` is the mean of the record RSSI.

The 10 s L1 feature (for the later detector) is computed on the PC for now; the
1 Hz stream is the on-device building block.

## Bring-up status (2026-12-09)

Rig A writes to microSD reliably on a **16 GB FAT32** card at **4 MHz**. The
original 512 GB SDXC card was defective: it mounted and read, but locked up on
the first multi-megabyte write and needed a full power cycle; `f3probe`
confirmed it. Two firmware details were needed for usable data:

- **Long file names** (`CONFIG_FATFS_LFN_HEAP=y`). `csi_<epoch>.bin` is not a
  valid 8.3 name, so without LFN every `fopen` fails with `EINVAL`.
- **`fsync()` once per second.** `fflush()` only reaches FatFS; the directory
  entry size is written on `f_sync`/`f_close`. Without it a reset produced
  0-byte `csi_*.bin` files even though the clusters held data.

A one-shot destructive format is available via `FORMAT_SD_ON_BOOT` (default 0)
if a card needs to be rebuilt on-device.

Verified soak (tag `1796846684`, ~6.7 min; see
`results/20261209_standalone_soak/VERIFICATION.md`):

| check | result |
|---|---|
| raw records | 40,423 (11.6 MB, 286 B) |
| sequence | 0..40422, **gaps = 0** |
| board span / rate | 403.1 s, 100.3 Hz |
| feature rows | 375, 110 cols, **0 non-finite** |
| clock rows | 375 |
| SD clock | 4 MHz |

The SD socket voltage is monitored through a 10 kΩ/10 kΩ divider into GPIO4
(ADC1_CH3); the firmware logs the doubled ADC reading in mV. Nominal is
~3.22 V, with brief dips to 2.66–3.0 V during card writes. The 16 GB card
tolerates them, but **decoupling (100 nF + 10 µF) is still not fitted**. Keep
**4 MHz as the operating point**: it already gives clean 100 Hz data, and a
10 MHz retry is optional only if that changes.

### Self-scheduled sessions

The firmware now runs a fixed 5 × 60 s `empty_room ↔ person_in_zone_static`
session. For L1, change `SESSION_COND_B` to `person_in_zone_moving` and
reflash; the first 10 s of every block is the in/out transition, so use a 10 s
start guard. Block 1 starts **60 s after reset**; start a 60 s repeating phone timer
at power-on/RST. Each block is written to `schedule_<epoch>.csv` with exact
`board_us` boundaries, so labels do not depend on the phone clock. Use a
**two-sided 10 s guard** in analysis (40 s usable per block).

The clone's labelled RGB LED did not respond reliably to 3.3 V data; do not
depend on it. The phone timer is the cue. A one-shot LED test is available
behind `LED_TEST` in `standalone_main.c` if the board is ever replaced.

### Final powerbank rig

Since 2026-12-11 the MB102 is removed: the SD 3V3 is taken from the ESP 3V3
rail and the ESP runs from a hama powerbank (phone-app reading 4.3 V,
~1.0 A / 4.4 W into the phone; the ESP draw is lower). The first C1 repeat on
this topology reproduced a clear static effect, but the **gain sign flipped**
relative to the wall-charger run while the **nsd drop stayed strong**
(5/5, p = 0.0002). Treat the gain sign as non-portable; use the nsd/shape or a
sign-agnostic detector. The 4.3 V reading is below USB spec, so watch for
resets/gaps on long L1 runs. See
`results/20261211_standalone_c1_powerbank/ANALYSIS.md`.

After copying the SD files to the PC:

```bash
python3 tools/check_standalone.py /path/to/copied/sdcard [--tag <epoch>]
```

It reports the raw record count, sequence gaps, board span, mean rate, feature
rows and non-finite values. `gaps=0` and `non-finite rows=0` is the pass.

## Bring-up checklist

- [x] SD breakout is 3.3 V; CS has a 10 kΩ pull-up.
- [x] Wiring matches the table; continuity checked.
- [x] Card is FAT32 and mounts; `sdmmc_card_print_info` shows the card.
- [x] 400 s capture has `seq` contiguous in the raw file (40,423 records, 0 gaps).
- [x] `feat_*.csv` has one row per second and finite values.
- [ ] Optional: fit 100 nF + 10 µF and try 10 MHz only if 4 MHz becomes
      unreliable. 4 MHz is the planned operating clock.
- [ ] Run on the powerbank (no PC), re-tape, and record a fresh empty baseline.
- [ ] Compare the standalone empty gain with the PC-powered baseline; if it
      moved, the cable/powerbank/SD module is part of the channel. Say so.

## Why this order

The PC capture is the known-good reference. The standalone build first
reproduces the raw stream and the 1 Hz features; only then should the 10 s L1
threshold or a TinyML model be added. L2 is a relative gain/shape threshold, not
a learned model.
