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
  spikes; a shared 3.3 V rail without decoupling causes mount/write failures.
- Add a **10 kΩ pull-up on CS to 3.3 V** so the card is deselected during boot.
- Keep the SD breakout and wires **away from the PCB antenna** (the antenna is at
  the end of the module). Mount the breakout below/behind the board, not on top
  of the antenna. This is a new reflector; re-baseline.
- Keep SPI wires short (<10 cm). Start at **4 MHz** (`SD_FREQ_KHZ 4000`) for
  the first bring-up while the socket has no local decoupling. Raise to
  **10 MHz** after the 100 nF + 10 µF are fitted and a 10 min run is clean.
  44 KB/s needs far less than either speed, so reliability wins.
- Use a FAT32-formatted card. The firmware does not format on mount failure.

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

## Current bring-up (2026-12-09)

Rig A is wired and ready for the first flash:

- ESP32-S3-DevKitC-1 N16R8 on the breadboard, PC via the **COM/UART** USB-C port.
- 3.3 V-native microSD SPI module on the **MB-102 3.3 V rail** (9 V DC input,
  green LED), common GND tied to the ESP32-S3.
- **CS 10** with 10 kΩ pull-up to 3.3 V, **MOSI 11**, **SCK 12**, **MISO 13**.
- 512 GB microSD, FAT32.
- **Decoupling not fitted yet**; the firmware is set to **4 MHz** for this run.

First flash: **Wi-Fi and SNTP work**, but the SD mount fails with
`sdmmc_card_init failed (0x107)` (timeout) at both 4 MHz and 1 MHz. Adding
10 kΩ pull-ups on CS, MOSI and MISO (2026-12-09) did **not** change the timeout.
This is not a clock-rate problem. Firmware is back at **4 MHz**; the next step
is physical.

Pending checks:

1. Measure 3.3 V at the SD module VCC **and at the card socket**; < 3.0 V means
   a module regulator/dropout or a bad rail.
2. Continuity: ESP32 J1 pin 16 (GPIO10) → CS, pin 17 (GPIO11) → MOSI/DI,
   pin 18 (GPIO12) → SCK/CLK, pin 19 (GPIO13) → MISO/DO, ESP32 GND → SD GND.
3. Confirm the module is truly 3.3 V-native (not a 5 V module with an AMS1117;
   those drop out when fed 3.3 V).
4. Try a smaller FAT32 card (≤32 GB) to rule out the 512 GB SDXC card.
5. Add a 100 µF bulk capacitor across 3.3 V/GND at the module and retry.
6. Try powering the module from the ESP32-S3 3V3 pin (J1 pin 1/2) instead of the
   MB-102 rail, with common GND.

After the mount works: run 10 min, check `seq` and features. Fit the 100 nF +
10 µF at the socket, then raise `SD_FREQ_KHZ` to 10000 and repeat.

After copying the SD files to the PC:

```bash
python3 tools/check_standalone.py /path/to/copied/sdcard
```

It reports the raw record count, sequence gaps, board span, mean rate, feature
rows and non-finite values. `gaps=0` and `non-finite rows=0` is the pass.

## Bring-up checklist

- [ ] SD breakout is 3.3 V; CS has a 10 kΩ pull-up. Decoupling is **not fitted
      for the first 4 MHz run**; fit it before raising the clock.
- [ ] Wiring matches the table; continuity checked.
- [ ] Card is FAT32 and mounts; `sdmmc_card_print_info` shows the card.
- [ ] 10 min capture has `seq` contiguous in the raw file.
- [ ] `feat_*.csv` has one row per second and finite values.
- [ ] Run on the powerbank (no PC), re-tape, and record a fresh empty baseline.
- [ ] Compare the standalone empty gain with the PC-powered baseline; if it
      moved, the cable/powerbank/SD module is part of the channel. Say so.

## Why this order

The PC capture is the known-good reference. The standalone build first
reproduces the raw stream and the 1 Hz features; only then should the 10 s L1
threshold or a TinyML model be added. L2 is a relative gain/shape threshold, not
a learned model.
