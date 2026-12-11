# 20261211_1503_alternating_A

| Field | Value |
|---|---|
| Started (UTC) | 2026-12-11T13:03:54Z |
| Label | `alternating` |
| Placement | `A` |
| Duration requested | 660 s (60 s pre-roll + 600 s blocks) |
| Node → AP distance | 260 cm |
| Node height (floor) | 88 cm |
| Subject position | **P1n (80 cm from the node)** |
| Subject distance from node | 80 cm |
| Node mount | `taped` |
| Cable / power | no PC cable; **hama powerbank** (phone-app: 4.3 V, ~1.0 A / 4.4 W to the phone after 30 s; ESP draw is lower) |
| SD power | **ESP 3V3**, MB102 removed; 10 kΩ/10 kΩ divider on the SD rail |
| Rig | ESP32-S3-DevKitC-1 N16R8, on-module PCB antenna, 16 GB FAT32 SD |
| Firmware | standalone self-scheduled (76207b9), 4 MHz SD, fixed 60 s schedule |
| Console | none (untethered) |

**Notes:** first final-rig run on the powerbank. The ESP was not moved (same
260 cm node↔AP, same P1n mark). The change from the wall-charger C1 run is the
power topology: MB102 removed, SD 3V3 now from the ESP 3V3 rail, and the ESP on
a hama powerbank. The first 10 s of every block are the in/out transition; the
analysis uses a **10 s start guard**. Two-sided 10 s gives a similar result.

Three raw sequence gaps occurred at board time ~50 s and ~63.8 s, i.e. before
block 1 or inside its 60–70 s start guard; no measured block is affected.

## Blocks (10 s start guard)

| block | condition | start UTC | n | gain (dB) | RSSI (dBm) | nsd |
|---|---|---|---|---|---|---|
| 1 | `empty_room` | 13:04:44 | 46 | 18.790 | -35.74 | 0.453 |
| 2 | `person_in_zone_static` | 13:05:44 | 47 | 19.125 | -35.63 | 0.362 |
| 3 | `empty_room` | 13:06:44 | 46 | 17.476 | -36.77 | 0.483 |
| 4 | `person_in_zone_static` | 13:07:44 | 48 | 19.052 | -35.73 | 0.358 |
| 5 | `empty_room` | 13:08:44 | 45 | 18.976 | -35.41 | 0.447 |
| 6 | `person_in_zone_static` | 13:09:44 | 47 | 19.199 | -35.56 | 0.368 |
| 7 | `empty_room` | 13:10:44 | 47 | 17.493 | -36.60 | 0.479 |
| 8 | `person_in_zone_static` | 13:11:44 | 47 | 19.117 | -35.55 | 0.367 |
| 9 | `empty_room` | 13:12:45 | 47 | 18.402 | -35.97 | 0.471 |
| 10 | `person_in_zone_static` | 13:13:45 | 47 | 18.969 | -35.71 | 0.362 |

## Paired result

Subject − empty, 5 pairs:

| feature | effect | sd | t (4 df) | p | sign |
|---|---|---|---|---|---|
| gain | **+0.865 dB** | 0.682 | 2.84 | 0.047 | **5/5 positive** |
| nsd | **−0.103** | 0.018 | −12.68 | 0.00022 | **5/5 negative** |
| RSSI | +0.46 dB | 0.55 | 1.87 | 0.13 | 4/5 positive |

The **gain sign is opposite** to the wall-charger P1n C1 (−2.00 dB), while the
**nsd drop is stronger and very consistent** (5/5). This is a different
power/ground topology and a different day; the static body is still detectable,
but the gain sign is not portable. The empty blocks also oscillate more
(17.5–19.0 dB) than the subject blocks (18.97–19.20 dB); the subject stabilises
the channel. Full note:
`results/20261211_standalone_c1_powerbank/ANALYSIS.md`.

## Integrity

- raw records: 66168 (18.9 MB), seq
  0..66231, **3 gaps**
- span 659.2 s, mean 100.4 Hz
- feature rows 612, non-finite 0
- source binary SHA-256: `ae35cfdcb7376561c0a95a0fe4895329d241bdcc4dd37736f0e5fe3d1d8ea5b2`

## Files

| file | content |
|---|---|
| `csi.csv` | raw CSI converted from the SD binary (read-only) |
| `csi_clock.csv` | 1 Hz `unix_s,board_us,seq` |
| `feat.csv` | 1 Hz features |
| `schedule.csv` | firmware block boundaries |
| `meta.txt` | firmware/card metadata |
| `csi_stats.json` | integrity + paired summary |
| `capture.env` | machine-readable session fields |
