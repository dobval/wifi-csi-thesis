# Standalone live TinyML L1 on the final powerbank rig — 2026-12-17

First **live on-device** TinyML capture on the final powerbank rig (previous
2026-12-16 run was replay/validation of the frozen session). Session:
`data/20261217_1526_alternating_A/`, SD tag `1797513989`.

## 1. Integrity

- 66,004 records (18.9 MB), seq 0..66050, **2 sequence gaps** (45 + 2 missing records)
  at board ~39.09 s and ~39.12 s, both in the pre-roll before block 1;
  no guarded block affected.
- 658.7 s span, 100.2 Hz mean; 654 feature rows,
  0 non-finite; 654 clock rows.
- `decision.csv`: 645 live 1 Hz decisions.
- Raw binary extracted over serial with CRC (tag `1797513989`), no card removal.

## 2. Protocol and block-order resolution

Schedule: 5 cycles × 60 s = 10 blocks; block 1 `empty_room` starting ~60.43 s
after reset, block 2 `person_in_zone_moving`, etc.; 10 s start guard. Motion:
P1n (80 cm) → other room edge through the ESP–AP path, ~10 s per pass.

The operator could not remember if the pre-roll was taken. The live log
resolves it: block 1 has **0/50** moving predictions (`nsd` 0.252), block 2 has
**49/50** (`nsd` 0.408). The capture started with `empty_room` after the
pre-roll; labels stand.

## 3. Raw feature result (motion − empty, 5 pairs, 10 s start guard)

| feature | effect | sd | t (4 df) | p | sign |
|---|---:|---:|---:|---:|---|
| nsd | **+0.1521** | 0.0094 | +36.17 | 3.4e−6 | **5/5 positive** |
| 0.5–5 Hz | **+0.1533** | 0.0068 | +50.62 | 8.5e−7 | **5/5 positive** |
| 0.1–0.5 Hz | **+0.0743** | 0.0091 | +18.29 | 5.2e−5 | **5/5 positive** |
| gain | +0.089 dB | 0.221 | +0.90 | 0.419 | 4/5 positive |
| RSSI | +0.128 dB | 0.074 | +3.84 | 0.018 | 5/5 positive |

## 4. Live on-device int8 TinyML

Same model as `results/20261216_tinyml_l1/ANALYSIS.md` (9–8–1 int8 TFLM MLP,
2,264 B, 1,004 B arena, 21.7 µs/inference; trained only on 2026-12-02; no
retraining on this capture):

| guard | correct / labelled | accuracy |
|---|---:|---:|
| **one-sided 10 s start** | **497/498** | **99.80%** |
| two-sided 10 s | 398/399 | 99.75% |

Only error: block 2 moving at board 142.93 s, `motion_prob` 0.180
(`nsd10` 0.3689), one low-confidence boundary second after the start of
motion; blocks 4, 6, 8 and 10 are 50/50 and all five empty blocks have zero
false positives. This is a live validation on a new day/session, not training
data. `decision.csv` is included in the session manifest.

Host-side mirror (`tools/replay_tinyml.py`) on the converted capture gives
99.68% on its labelled windows (1 false negative, 0 false positives); device
and host predictions agree on 98.1% of nearest-time rows overall, with
differences concentrated in unlabelled transition windows because the device's
accumulated 1 s bins drift ~5 s over 11 min relative to fixed integer seconds.
Both the device and host miss one adjacent early block-2 second at different
times (142.93 s device vs ~130.75 s host), consistent with a low-confidence
onset boundary rather than a different motion class.

## 5. Files

- `data/20261217_1526_alternating_A/` — session metadata + raw/sidecars + live `decision.csv`.
- `results/20261217_standalone_l1_live/blocks.csv`, `cycles.csv`.
- `results/20261217_standalone_l1_live/ANALYSIS.md`.
