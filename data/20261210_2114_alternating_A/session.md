# 20261210_2114_alternating_A

| Field | Value |
|---|---|
| Started (UTC) | 2026-12-10T19:14:49Z |
| Label | `alternating` |
| Placement | `A` |
| Duration requested | 660 s (60 s pre-roll + 600 s blocks) |
| Node → AP distance | 260 cm |
| Node height (floor) | 88 cm |
| Subject position | **P1n (80 cm from the node)**, confirmed by operator |
| Subject distance from node | 80 cm |
| Node mount | `taped` |
| Cable / power | no PC cable; wall charger + MB102 |
| Rig | ESP32-S3-DevKitC-1 N16R8, on-module PCB antenna, 16 GB FAT32 SD |
| Firmware | standalone self-scheduled (76207b9), 4 MHz SD, fixed 60 s schedule |
| Console | none (untethered) |
| Operator | operator@workstation |

**Notes:** untethered wall-powered run. The firmware starts block 1 at
60 s after reset; a 60 s phone timer was started at power-on. Blocks alternate
`empty_room` and `person_in_zone_static`. Analysis uses a **two-sided 10 s guard**
at both ends of every block (40 s usable per block). The operator reports that
some room exits may have happened in the last 10 s rather than the first 10 s;
the two-sided guard removes those transitions. The subject stood at P1n
(80 cm from the node), confirmed by the operator after the run.

Three raw sequence gaps occurred at ~12.0 s and ~66.8 s after reset. Both are in
the pre-session warm-up or the block-1 start guard, so no measured block is
affected. The source binary SHA-256 is in `csi_stats.json`.

## Alternating schedule

Machine-readable boundaries are in `schedule.csv` (board microseconds from
reset). UTC times are derived from the SNTP-synced `start_unix`.

| block | condition | start UTC | end UTC | feature rows | gain (dB) | RSSI (dBm) |
|---|---|---|---|---|---|---|
| 1 | `empty_room` | 19:15:43 | 19:16:43 | 38 | 23.38 | -42.47 |
| 2 | `person_in_zone_static` | 19:16:43 | 19:17:43 | 37 | 20.53 | -44.56 |
| 3 | `empty_room` | 19:17:43 | 19:18:43 | 37 | 22.16 | -42.68 |
| 4 | `person_in_zone_static` | 19:18:43 | 19:19:43 | 38 | 20.11 | -44.99 |
| 5 | `empty_room` | 19:19:43 | 19:20:43 | 37 | 21.77 | -43.40 |
| 6 | `person_in_zone_static` | 19:20:43 | 19:21:43 | 37 | 19.98 | -45.07 |
| 7 | `empty_room` | 19:21:43 | 19:22:43 | 37 | 21.31 | -43.59 |
| 8 | `person_in_zone_static` | 19:22:43 | 19:23:43 | 37 | 19.86 | -45.23 |
| 9 | `empty_room` | 19:23:43 | 19:24:43 | 37 | 21.76 | -43.10 |
| 10 | `person_in_zone_static` | 19:24:43 | 19:25:43 | 39 | 19.88 | -45.18 |

## Capture result

```json
{
  "records": 66400,
  "seq_first": 0,
  "seq_last": 66465,
  "seq_gaps": 3,
  "board_span_s": 662.8,
  "mean_rate_hz": 100.2,
  "feat_rows": 620,
  "feat_nonfinite": 0,
  "clock_rows": 620,
  "gain_effect_db": -2.004729916600007,
  "gain_sd_db": 0.5216641514245629,
  "gain_t": -8.593100288382264,
  "gain_p": 0.0010076857682837362,
  "rssi_effect_db": -1.9594374658058868,
  "rssi_sd_db": 0.2882860885710875,
  "rssi_t": -15.19821991036338,
  "rssi_p": 0.00010928201186985794,
  "nsd_effect": -0.03717588605974398,
  "nsd_p": 0.3140361719774184
}
```

- raw records: 66400 (19.0 MB), seq 0..66465, **3 gaps**
- span 662.8 s, mean 100.2 Hz
- feature rows 620, non-finite 0
- paired effect (subject − empty): **-2.00 dB** (sd 0.52),
  t = -8.59, p = 0.001008, 5/5 negative

## Files

| file | content |
|---|---|
| `csi.csv` | raw CSI converted from the SD binary (read-only) |
| `csi_clock.csv` | 1 Hz `unix_s,board_us,seq` |
| `feat.csv` | 1 Hz features (`gain`, `nsd`, per-subcarrier mean/sd) |
| `schedule.csv` | firmware block boundaries in board microseconds |
| `meta.txt` | firmware/card metadata |
| `csi_stats.json` | integrity and paired-effect summary |
| `capture.env` | machine-readable session fields |
