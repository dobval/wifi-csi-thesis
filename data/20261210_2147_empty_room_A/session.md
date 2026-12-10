# 20261210_2147_empty_room_A

| Field | Value |
|---|---|
| Started (UTC) | 2026-12-10T19:47:35Z |
| Label | `empty_room` |
| Placement | `A` |
| Duration requested | 662 s |
| Node → AP distance | 260 cm |
| Node height (floor) | 88 cm |
| Subject position | n/a (empty room, nobody present) |
| Node mount | `taped` |
| Cable / power | no PC cable; wall charger + MB102 |
| Rig | ESP32-S3-DevKitC-1 N16R8, on-module PCB antenna, 16 GB FAT32 SD |
| Firmware | standalone self-scheduled (76207b9), 4 MHz SD |
| Console | none (untethered) |

**Notes:** empty-only baseline. The operator stayed out of the room for the
whole run. The firmware's alternating schedule was not followed; every block
was empty, so `schedule.csv` relabels all blocks `empty_room` (see
`PROVENANCE.md`). Analysis uses a **10 s starting guard**; the rest of the run
is one continuous empty baseline.

## Integrity

- raw records: 66217 (18.9 MB), seq
  0..66326, **4 gaps**
- span 662.3 s, mean 100.0 Hz
- feature rows 613, non-finite 0
- 4 gaps at board time ~198 s and ~281 s; 4 dropped records out of 66 k.
- source binary SHA-256: `fe275025c01797f54f75e81d72cc05bfa1a73ef28c7cb55434fd27a9698c20f9`

## Empty baseline

After the 10 s start guard (n = 612):

| feature | value |
|---|---|
| gain | **20.486 dB** (sd 0.249; min 19.971, max 21.461) |
| RSSI | **-44.74 dBm** (sd 0.29) |
| nsd | 0.1884 (sd 0.0163) |
| drift | -0.062 dB/min (~-0.69 dB over 11 min) |

| minute | rows | gain (dB) | RSSI (dBm) |
|---|---|---|---|
| 0 | 47 | 21.049 | -44.05 |
| 1 | 54 | 20.767 | -44.34 |
| 2 | 56 | 20.607 | -44.63 |
| 3 | 55 | 20.569 | -44.70 |
| 4 | 55 | 20.472 | -44.73 |
| 5 | 56 | 20.404 | -44.83 |
| 6 | 54 | 20.458 | -44.77 |
| 7 | 57 | 20.337 | -44.97 |
| 8 | 56 | 20.234 | -44.99 |
| 9 | 56 | 20.305 | -44.99 |
| 10 | 56 | 20.262 | -45.00 |

## Comparison with the alternating run

The empty blocks of `20261210_2114_alternating_A` (P1n run) averaged
**22.08 dB gain / −43.05 dBm RSSI**; this empty-only run averages
**20.49 dB / −44.74 dBm**, i.e. **−1.59 dB lower gain** and **−1.70 dB lower
RSSI**. The empty level is close to the alternating run's *subject* blocks
(~20.0 dB), which is a vivid illustration of between-session drift: the
absolute empty level is not portable, and the paired within-session contrast
in the C1 run remains the right analysis. It does **not** mean the subject was
present here — the operator confirms the room was empty.

## Files

| file | content |
|---|---|
| `csi.csv` | raw CSI converted from the SD binary (read-only) |
| `csi_clock.csv` | 1 Hz `unix_s,board_us,seq` |
| `feat.csv` | 1 Hz features |
| `schedule.csv` | block times with all conditions relabelled `empty_room` |
| `schedule_firmware.txt` | original firmware alternating schedule (provenance) |
| `meta.txt` | firmware/card metadata |
| `csi_stats.json` | integrity + baseline summary |
| `capture.env` | machine-readable session fields |
| `PROVENANCE.md` | schedule relabel explanation |
