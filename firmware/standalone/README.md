# Standalone CSI logger and TinyML detector (ESP32-S3)

Wi-Fi CSI capture to microSD + 1 Hz feature stream, 1 Hz on-device int8 motion
inference, optional offline replay, and an experimental live TCP telemetry
mode. The powerbank/SD wiring changes the channel: re-tape and re-record the
empty baseline before comparing with PC-powered captures.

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
| `decision_<epoch>.csv` | 1 Hz L1 TinyML output after the 10 s window fills: nine features, `motion_prob`, `motion` (0/1) |
| `meta_<epoch>.txt` | firmware, pin map, start time, struct size, model/window metadata |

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

The 10 s L1 features are computed on the device (see below); the 1 Hz stream
remains the building block.

## On-device L1 TinyML

A 9–8–1 int8 MLP runs through TFLite Micro (`espressif/esp-tflite-micro`,
ESP-NN enabled) on the 10 s ring of 1 s frames. It is trained only on the
2026-12-02 PC session and reaches 100% on the held-out 2026-12-16 standalone
session (see `results/20261216_tinyml_l1/ANALYSIS.md`). Measured on Rig A:
2,264 B model, 1,004 B tensor arena, 21.7 µs/inference.

- `main/l1_tinyml_model.h` — generated C model array + standardisation
  constants (`tools/train_l1_tinyml.py` regenerates it).
- `main/l1_motion_model.{h,cpp}` — TFLite Micro wrapper.
- Live sessions log `decision_<epoch>.csv` at 1 Hz once the ring fills; raw
  CSI is unchanged.
- **Replay mode:** build with a tag (edit `REPLAY_TAG` in
  `standalone_main.c` or pass a compile definition), flash, and boot with the
  SD card inserted. It reads `/sdcard/csi_<tag>.bin`, runs the same feature /
  model path on record timestamps, writes `decision_replay_<tag>.csv`, and
  streams `DEC,...` rows over UART. The replay build also runs a 4-vector
  model self-test + timing on UART even without an SD card. It waits 2 s before
  mounting the card and logs the SD rail voltage; a mount timeout with the card
  inserted points to seating/SPI wiring or the 3V3 rail.
- Host mirror: `tools/replay_tinyml.py <session>` reproduces the on-device
  inference and writes decision CSVs. Retrospective viewer: single reusable
  app `python3 tools/radar_app.py` + `tools/radar_viewer.html` (auto-discovers
  all sessions and decision logs; no per-recording HTML).

The model fits in flash; no PSRAM is needed and model files are not executed
from SD. The SD card stores raw/feature/decision/replay logs.

### Experimental live telemetry (`LIVE_TELEMETRY`, default 0)

For the adaptive live demo, compile with `LIVE_TELEMETRY=1` (optionally
`LIVE_SKIP_SD=1` to run with no SD logging; useful on the marginal SD rail or
on the powerbank). The default source values stay `0`/`0` so validated logs are
unaffected.

- The ESP serves a TCP stream on port 8080; the host connects outbound, so no
  inbound host port/firewall change is required.
- Start the host server with `python3 tools/radar_app.py --live-host <esp-ip>`
  and open `http://127.0.0.1:8765/live` (the recording player remains at `/`).
- Each 1 Hz packet is 240 bytes: magic/version/flags/seq, unix_s, board_ms,
  RSSI, gain, nsd, fixed-model probability and 52 per-subcarrier `sd/mean`
  activity values.
- On the live page, opening/reloading, pressing **Calibrate 5 s**, or a
  board reboot/powerbank switch (`board_ms` rollback) runs a **7 s transition**
  (leave the room; frames discarded) followed by **5 s of empty-room
  calibration**. The adaptive score then uses the trailing 10 s
  mean `nsd` against that baseline and slowly adapts while confidently quiet;
  status shows TRANSITION / CALIBRATING / QUIET / ACTIVITY / LOW CONFIDENCE.
  The fixed int8 model tile is shown separately and is not adapted, so it can
  be wrong in a new room.
- `LIVE_SKIP_SD=1` also skips the 11-minute block schedule and runs
  continuous CSI, so the live demo does not stop after one protocol cycle.
- Host runs log frames/events to `results/live_demo/live_session.jsonl`; the
  page's **Mark** button records a timestamped event in that file. The server
  reconnects automatically after an ESP reset.
- This is experimental room-A evidence: offline simulation on the two L1 rig
  sessions scores 100.00% and 97.87% guarded frames; cross-room validation and a
  telemetry A/B test are still to do.
  Telemetry uses the Wi-Fi radio and USB tethering changes coupling, so keep
  lab validation captures on the default build.

### SD serial maintenance (`SD_DUMP_MODE`, default 0)

Compile-time maintenance mode for extraction/cleanup without removing the card:

- `SD_DUMP_TAG=""`: list files (`LIST,<name>,<size>` … `LIST_DONE`).
- `SD_DUMP_TAG="<tag>"`: stream matching files over UART as
  `FILE_BEGIN,<name>,<size>` + raw bytes + `FILE_END,<name>,<size>,<crc32>`.
- `SD_CLEANUP_TAGS="tag1,tag2"`: delete matching boot-artifact tags and append
  audit lines to `/sdcard/cleanup.log`, printing `CLEANUP_*` over UART.

Host receiver: `python3 tools/serial_sd_dump.py --out-dir ~/csi_16gb`
(CRC-verifies and writes files). Raw binary streaming needs the dump build to
use LF stdout line endings (`CONFIG_NEWLIB_STDOUT_LINE_ENDING_LF=y`); the
default build keeps CRLF for readable logs, so restore it after extraction.
The task runs in a dedicated 12 KB task; mount waits 2 s for the card.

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

The firmware now runs a fixed 5 × 60 s `empty_room ↔ person_in_zone_moving`
session (L1 build, flashed 2026-12-11). The first 10 s of every block is the
in/out transition, so use a 10 s start guard. Block 1 starts **60 s after
reset**; start a 60 s repeating phone timer
at power-on/RST. Each block is written to `schedule_<epoch>.csv` with exact
`board_us` boundaries, so labels do not depend on the phone clock. Use a
**two-sided 10 s guard** in analysis (40 s usable per block).

Flashing hard-resets the board, and the firmware then starts a session
automatically. Any capture made while setting up on the bench is unlabelled:
delete it from the card before the real run.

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

## Operational checklist

- [x] 16 GB FAT32 card mounts at 4 MHz; `check_standalone.py` passes on a
      400 s capture (`seq` gaps 0, finite feature rows).
- [x] Final powerbank rig validated on L1 (2026-12-16/17, ~11 min, no gaps).
- [ ] Before moving the rig: re-tape, record a fresh empty baseline and note
      the channel change in `PROVENANCE.md`.
- [ ] Optional: fit 100 nF + 10 µF decoupling before trying 10 MHz;
      4 MHz remains the operating point.

L2 is a relative gain/shape threshold, not a learned model. Keep the default
build for labelled captures; the live-demo build is a separate, unvalidated
mode.
