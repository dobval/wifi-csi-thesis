# 20261216_1425_alternating_A

| Field | Value |
|---|---|
| Started (UTC) | 2026-12-16T12:25:34Z |
| Label | `alternating` |
| Placement | `A` |
| Duration requested | 660 s (60 s pre-roll + 600 s blocks) |
| Node → AP distance | 260 cm |
| Node height (floor) | 88 cm |
| Subject position | **P1n (80 cm from the node)** |
| Subject distance from node | 80 cm |
| Node mount | `taped` |
| Cable / power | no PC cable; **hama powerbank** (final powerbank rig topology) |
| SD power | **ESP 3V3**, MB102 removed; 10 kΩ/10 kΩ divider on the SD rail |
| Rig | ESP32-S3-DevKitC-1 N16R8, on-module PCB antenna, 16 GB FAT32 SD |
| Firmware | standalone self-scheduled L1 (`SESSION_COND_B=person_in_zone_moving`), image SHA-256 `693edc5efe6a6bdf2dd11df7d978a2f28c936bae5277089c047eeeeaff727d60`; 4 MHz SD, fixed 60 s schedule |
| Console | none (untethered) |

**Notes:** first complete standalone L1 motion run on the final powerbank rig.
Five cycles × 60 s = 10 blocks (5 `empty_room` + 5 `person_in_zone_moving`),
10 s start guard. Motion protocol: back-and-forth traverse from **P1n (80 cm
from the node)** to the **other room edge**, passing through the ESP–AP path,
~10 s per traverse, repeated for each `person_in_zone_moving` block. This is
the same near-far traverse class as the 2026-12-02 session (near-field endpoint
P1, ~120 cm); the endpoint difference is geometry, not a different methodology.
Pre-run plan: `sessions/20261211_l1_motion_powerbank_PLAN.md`. Block 1 is
empty and block 10 is moving. The first 10 s of every block is the in/out
transition; analysis uses a **10 s start guard**; two-sided 10 s gives the same
conclusion. The hama bank completed the full 10-block run with **0 sequence
gaps**.

## Blocks (10 s start guard)

| block | condition | start UTC | n | gain (dB) | RSSI (dBm) | nsd | 0.5–5 Hz | 0.1–0.5 Hz |
|---|---|---|---|---|---|---|---|---|
| 1 | `empty_room` | 12:26:24 | 5010 | 20.950 | -44.95 | 0.321 | 0.086 | 0.030 |
| 2 | `person_in_zone_moving` | 12:27:24 | 5003 | 20.945 | -44.77 | 0.427 | 0.200 | 0.107 |
| 3 | `empty_room` | 12:28:24 | 5006 | 20.829 | -44.91 | 0.338 | 0.095 | 0.033 |
| 4 | `person_in_zone_moving` | 12:29:24 | 5008 | 21.008 | -44.76 | 0.444 | 0.213 | 0.116 |
| 5 | `empty_room` | 12:30:24 | 5008 | 20.944 | -44.77 | 0.351 | 0.097 | 0.034 |
| 6 | `person_in_zone_moving` | 12:31:24 | 5008 | 20.898 | -44.90 | 0.456 | 0.228 | 0.133 |
| 7 | `empty_room` | 12:32:24 | 5008 | 20.952 | -44.96 | 0.323 | 0.092 | 0.027 |
| 8 | `person_in_zone_moving` | 12:33:24 | 5008 | 20.789 | -45.05 | 0.438 | 0.207 | 0.132 |
| 9 | `empty_room` | 12:34:24 | 5006 | 20.968 | -44.88 | 0.343 | 0.099 | 0.032 |
| 10 | `person_in_zone_moving` | 12:35:24 | 5005 | 20.930 | -44.81 | 0.427 | 0.211 | 0.118 |

## Paired result

Motion − empty, 5 pairs:

| feature | effect | sd | t (4 df) | p | sign |
|---|---|---|---|---|---|
| nsd | **+0.103** | 0.012 | +19.98 | 3.7e−5 | **5/5 positive** |
| 0.5–5 Hz | **+0.118** | 0.008 | +33.60 | <1e−5 | **5/5 positive** |
| 0.1–0.5 Hz | **+0.090** | 0.012 | +17.00 | 7.0e−5 | **5/5 positive** |
| gain | -0.014 dB | 0.124 | -0.26 | 0.8073 | **4/5 negative** |
| RSSI | +0.037 dB | 0.136 | +0.61 | 0.5747 | **3/5 positive** |

The dynamic features separate the conditions cleanly in every cycle: empty
`nsd` ranges 0.321–0.351 vs moving
0.427–0.456; the 0.5–5 Hz and 0.1–0.5 Hz
band ranges also do not overlap. Mean gain is flat (n.s.), consistent with
the frozen L1 result and unlike the static-person C1 signature on the same
rig (which lowered `nsd`). With five pairs, 5/5 has a two-sided sign-test
p = 0.0625; the paired t is the primary test. Full note:
`results/20261216_standalone_l1_powerbank/ANALYSIS.md`.

## Integrity

- raw records: 65873 (18.8 MB), seq 0..65872, **0 gaps**
- span 657.8 s, mean 100.1 Hz
- feature rows 615, non-finite 0
- clock rows 615
- source binary SHA-256: `9486dfb67503f28286a1744b8c775d6b9dab189f9c3a83bbf3f25198c804b9e2`
- firmware image SHA-256: `693edc5efe6a6bdf2dd11df7d978a2f28c936bae5277089c047eeeeaff727d60`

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
