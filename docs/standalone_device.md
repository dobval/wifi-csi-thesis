# Standalone ESP32-S3 logger and on-device inference

Goal: run the capture without a PC — power from a powerbank or phone charger,
log to microSD, and compute a decision on the chip. This is both an engineering
deliverable and the prerequisite for a TinyML claim.

The current rig is a DevKitC-1 N16R8 with the on-module PCB antenna, taped down,
USB cable broken at the PC end only. The PCB antenna is parasitically coupled to
the USB cable, so replacing the PC with a powerbank is a **rig change**: re-tape,
re-measure and re-record the empty baseline.

## 1. Bill of materials

| Item | Note |
|---|---|
| ESP32-S3-DevKitC-1 N16R8 | already owned; 16 MB flash, 8 MB octal PSRAM (PSRAM currently disabled) |
| microSD breakout, 3.3 V | SPI mode is enough; avoid a 5 V-only module |
| microSD card, 32 GB | class 10; ~8.5 days of raw text at 44 KB/s, ~35 days of binary CSI at 10.4 KB/s |
| powerbank, 10–20 Ah | 5 V USB; a phone charger is fine for bench runs |
| DS3231 RTC (optional) | wall-clock timestamps without NTP |
| USB power meter | measure the real average current before quoting a battery life |

## 2. Verified pin plan

Checked against the ESP32-S3-DevKitC-1 header tables (J1). GPIO10–13 are
exposed and free; they are the FSPI/SPI2 pins. Avoid the straps
(GPIO0/3/45/46), the native USB (GPIO19/20), UART0 (GPIO43/44), the octal
PSRAM/flash (GPIO35–37) and the RGB LED (GPIO38 or 48, revision dependent).

| Signal | GPIO | J1 pin | Note |
|---|---|---|---|
| SD CS | 10 | 16 | |
| SD MOSI | 11 | 17 | FSPID |
| SD SCK | 12 | 18 | FSPICLK |
| SD MISO | 13 | 19 | FSPIQ |
| 3V3 | — | 1/2 | 3.3 V SD breakout |
| GND | — | 22 | |
| RTC SDA/SCL | 8/9 | 12/15 | optional, I2C; not used with SNTP |

The compiling project is in `firmware/standalone/` (`idf.py build` succeeds
against the pinned ESP-IDF v5.3.6). It logs raw CSI plus a 1 Hz feature stream.
The first bring-up is at **4 MHz** while the SD socket has no local decoupling;
raise to 10 MHz after fitting 100 nF + 10 µF and repeating a clean 10 min run.

Keep the SD breakout and its wires **out of the antenna near field**. A card
socket next to the PCB antenna is a new reflector; mount it below or behind the
board and re-baseline.

## 3. Firmware architecture

```
Wi-Fi CSI callback (Wi-Fi task)
        |  copy 128 int8 + metadata into a ring buffer
        v
lock-free / FreeRTOS ring buffer (e.g. 64 KB)
        |
        +--> writer task: binary or CSV to microSD (4 KB blocks)
        |
        +--> feature task (1 Hz): Welford mean/sd, gain, shape, band power
                    |
                    +--> decision task: int8 model -> class + confidence
                    +--> log a one-line decision record
```

Rules:

- **Never write to SD from the CSI callback.** The callback runs in the Wi-Fi
  task; a blocking write drops CSI rows.
- The ring buffer must be large enough for the worst SD stall. 64 KB is ~1.5 s
  at 44 KB/s; 256 KB is safer if PSRAM is enabled.
- Write a 1 Hz clock sidecar (`board_us, unix_s`) so the capture can be aligned
  to wall time without the raw payload, exactly like `csi_clock.csv`.
- Keep the binary CSI format: `uint32 seq`, `int8 rssi`, `uint32 board_us`,
  `int8 iq[128]`. It is 141 B/row vs ~437 B for text, and it avoids parsing.

## 4. Feature extraction on chip

For every 1 s frame:

- 52-subcarrier mean amplitude (gain) and sd;
- gain-normalised shape (52 floats, optional);
- RSSI mean/sd;
- 0.5–5 Hz band power (motion) via a Goertzel bank or a small FFT;
- 0.5–5 Hz band power (motion) and the gain/shape change used for L2 object
  detection.

Do not buffer raw CSI for the model. A 2 s raw ring (52 × 2 × 200 = 20.8 KB) is
enough for streaming statistics; a 60 s object window is a ring of 1 Hz feature
frames (~8 KB), not raw CSI.

## 5. Model and runtime

- TensorFlow Lite Micro or ESP-DL; int8; static arena; model in flash as a
  `const` array.
- Start with logistic regression on gain + shape for L2 (object in zone) and a
  small MLP/1D-CNN on L1 motion features. A 10 KB model and < 1 ms inference are
  realistic.
- The ESP32-S3 is not the bottleneck. Labelled data, drift and domain shift are.

## 6. Power budget

| Load | Typical |
|---|---|
| ESP32-S3, Wi-Fi RX, 240 MHz | 100–150 mA |
| microSD write | 20–50 mA |
| CH343 USB-UART bridge (if powered) | ~20 mA |
| **total** | **~150–220 mA at 5 V** |

A 10,000 mAh bank at 5 V gives roughly 1.5–2 days at 150 mA; 20,000 mAh about
3–4 days. Measure it; do not quote the nominal capacity.

Continuous CSI is incompatible with deep sleep. If duty-cycling is needed, a
30 s on / 30 s off schedule halves the current but adds latency and breaks the
paired-block design; decide before the campaign.

## 7. Bring-up milestones

1. SD logger only: boot, connect to `ssid_1`, write binary CSI + clock sidecar
   for 10 min, verify zero sequence gaps and a valid manifest.
2. Powerbank run: repeat (1) with the PC disconnected. Re-tape and re-record the
   empty baseline; compare the mean gain to the PC-powered baseline. If it
   moves, the cable/powerbank is part of the channel — say so.
3. On-device features: log the 1 Hz feature stream next to the raw CSI; verify
   the PC and on-chip features agree.
4. L1 detector: 10 s window, variance + 0.5–5 Hz power, threshold; a 2 s
   window is too weak (|AUC−0.5| 0.31 vs 0.50 at 10 s);
   report false alarms on an empty room.
5. L2 is a relative gain/shape threshold, not a learned model; L1 motion is the
   TinyML target (the 2026-12-02 capture is the training/validation base).

## 8. Risks

- **Rig change:** the USB cable and powerbank change the static channel. A
  baseline recorded on the PC is not valid for the standalone rig.
- **SD EMI / near-field loading:** the card and wires can detune the antenna.
  Keep them away and re-baseline.
- **Clock:** the board counter is not wall time; without an RTC/NTP the session
  cannot be aligned to a phone cue or a wall-clock event log.
- **Power:** a powerbank that sleeps at low current will drop the board; use one
  with a always-on mode or a phone charger.
- **Data volume:** 32 GB is enough for weeks of binary CSI, but a corrupted card
  loses the campaign. Write a manifest per session and copy off daily.
