# 20261217_1526_alternating_A

| Field | Value |
|---|---|
| Started (UTC) | 2026-12-17T13:26:29Z |
| Label | `alternating` |
| Placement | `A` |
| Duration requested | 660 s (60 s pre-roll + 600 s blocks) |
| Node → AP distance | 260 cm |
| Node height (floor) | 88 cm |
| Subject position | **P1n (80 cm from the node) → other room edge** |
| Subject distance from node | 80 cm (P1n mark; traverse crosses the ESP–AP path) |
| Node mount | `taped` |
| Cable / power | no PC cable; **hama powerbank** (final powerbank rig topology) |
| SD power | **ESP 3V3**, MB102 removed; 10 kΩ/10 kΩ divider on SD rail |
| Rig | ESP32-S3-DevKitC-1 N16R8, on-module PCB antenna, 16 GB FAT32 SD |
| Firmware | standalone self-scheduled L1 live-inference build; int8 TFLM MLP 9-8-1; 4 MHz SD |
| Console | none (untethered during run; serial extraction afterwards) |

**Notes:** first live on-device TinyML capture (not replay) on the final
powerbank rig. Five cycles × 60 s = 10 blocks; 10 s start guard. Motion:
back-and-forth traverse from **P1n (80 cm)** to the **other room edge**,
through the ESP–AP path, ~10 s per pass. **Block-order uncertainty resolved
from data:** the operator could not remember whether walking started right
off or after the 60 s pre-roll; block 1 (`empty_room`) has **0/50** moving
predictions and block 2 (`person_in_zone_moving`) **49/50**, so the run
followed the empty-first schedule after the ~1 min start. Labels stand.

## Blocks (10 s start guard; raw features + live decisions)

| block | condition | start UTC | n | gain (dB) | RSSI (dBm) | nsd | 0.5–5 Hz | 0.1–0.5 Hz | live correct |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `empty_room` | 2026-12-17T13:27:19Z | 5020 | 22.520 | -44.49 | 0.252 | 0.055 | 0.019 | 50/50 |
| 2 | `person_in_zone_moving` | 2026-12-17T13:28:19Z | 5019 | 22.235 | -44.29 | 0.408 | 0.210 | 0.091 | 49/50 |
| 3 | `empty_room` | 2026-12-17T13:29:19Z | 5013 | 21.967 | -44.44 | 0.265 | 0.071 | 0.026 | 49/49 |
| 4 | `person_in_zone_moving` | 2026-12-17T13:30:19Z | 5016 | 22.234 | -44.28 | 0.423 | 0.228 | 0.112 | 50/50 |
| 5 | `empty_room` | 2026-12-17T13:31:19Z | 5012 | 21.836 | -44.50 | 0.265 | 0.079 | 0.029 | 50/50 |
| 6 | `person_in_zone_moving` | 2026-12-17T13:32:19Z | 5008 | 22.055 | -44.32 | 0.425 | 0.232 | 0.098 | 49/49 |
| 7 | `empty_room` | 2026-12-17T13:33:19Z | 5018 | 21.882 | -44.51 | 0.268 | 0.062 | 0.021 | 50/50 |
| 8 | `person_in_zone_moving` | 2026-12-17T13:34:19Z | 5006 | 21.957 | -44.46 | 0.407 | 0.204 | 0.085 | 50/50 |
| 9 | `empty_room` | 2026-12-17T13:35:19Z | 5010 | 21.897 | -44.52 | 0.272 | 0.064 | 0.029 | 50/50 |
| 10 | `person_in_zone_moving` | 2026-12-17T13:36:19Z | 5009 | 22.065 | -44.47 | 0.417 | 0.224 | 0.109 | 50/50 |

## Paired raw result (motion − empty, 5 pairs)

| feature | effect | sd | t (4 df) | p | sign |
|---|---|---|---|---|---|
| nsd | **+0.1521** | 0.0094 | +36.17 | 3.4e-06 | **5/5 positive** |
| 0.5–5 Hz | **+0.1533** | 0.0068 | +50.62 | 8.5e-07 | **5/5 positive** |
| 0.1–0.5 Hz | **+0.0743** | 0.0091 | +18.29 | 5.2e-05 | **5/5 positive** |
| gain | +0.089 dB | 0.2208 | +0.90 | 0.419 | 4/5 |
| RSSI | +0.128 dB | 0.0742 | +3.84 | 0.018 | 5/5 |

## Live on-device TinyML result

- `decision.csv`: 645 decisions total (1 Hz).
- **One-sided 10 s start guard: 497/498 = 99.80%**.
- Two-sided 10 s guard: 398/399 = 99.75%.
- One error: block 2 `person_in_zone_moving` at board time 142.93 s, `motion_prob` 0.180 (nsd10 0.3689); all empty blocks 0 false positives; blocks 4/6/8/10 perfect.
- The live model is the same int8 9–8–1 TFLM model trained on 2026-12-02 (`results/20261216_tinyml_l1/ANALYSIS.md`); no retraining/tuning on this capture.

## Integrity

- raw records: 66004 (18.9 MB), seq 0..66050, **2 gaps** (45 + 2 missing = 47 records) at board ~39.09 s and ~39.12 s, both **before block 1** (pre-roll); no guarded block affected.
- board span 658.7 s, mean rate 100.2 Hz.
- feature rows 654, non-finite 0; clock rows 654.
- source binary SHA-256: `4472cc64a1b8f8b45b077f5fc59d30a481fbb279b30eea5e9db63255a5c32407`.
- SD tag files were extracted over serial (CRC-verified) without removing the card.

## Files

| file | content |
|---|---|
| `csi.csv` | raw CSI converted from SD binary (read-only) |
| `csi_clock.csv` | 1 Hz clock sidecar |
| `feat.csv` | firmware 1 Hz features |
| `schedule.csv` | firmware block boundaries |
| `decision.csv` | on-device live 1 Hz TinyML decisions |
| `meta.txt` | reconstructed metadata (original meta file absent on SD; see PROVENANCE.md) |
| `csi_stats.json` | integrity + live/raw summary |
| `capture.env` | machine-readable session fields |
