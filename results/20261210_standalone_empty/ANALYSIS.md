# Standalone empty-only baseline — 2026-12-10

Fresh empty-room baseline on the standalone rig, recorded immediately after the
P1n C1 repeat. The room was empty for the whole capture; no subject or object
was present.

Session: `data/20261210_2147_empty_room_A/`.

## Setup and provenance

- ESP32-S3-DevKitC-1 N16R8, node↔AP 260 cm, node 88 cm, taped; wall charger +
  MB102, no PC cable; 16 GB FAT32 SD at 4 MHz.
- The firmware still writes its 5 × 60 s alternating schedule. The operator did
  **not** follow it — the room stayed empty — so `schedule.csv` relabels every
  block `empty_room`; the original firmware schedule is preserved as
  `schedule_firmware.txt`, with the reason in `PROVENANCE.md`.
- Analysis uses a **10 s starting guard** and then treats the rest of the run
  as one continuous empty baseline.

## Integrity

- 66,217 records (18.9 MB), seq 0..66,326, **4 gaps** (0.006%).
- 662.3 s span, 100.0 Hz mean rate.
- 613 feature rows, 110 columns, **0 non-finite**.
- The 4 gaps are at board time ~198 s and ~281 s; only 4 records were dropped.
- Source binary SHA-256: `fe275025c01797f54f75e81d72cc05bfa1a73ef28c7cb55434fd27a9698c20f9`.

## Baseline

After the 10 s start guard (n = 612 one-second rows):

| feature | value |
|---|---|
| gain | **20.486 dB** (sd 0.249; min 19.971, max 21.461) |
| RSSI | **−44.74 dBm** (sd 0.29) |
| nsd | 0.1884 (sd 0.0163) |
| drift | **−0.062 dB/min** (~−0.69 dB over 11 min) |

| minute | rows | gain (dB) | RSSI (dBm) |
|---|---|---|---|
| 0 | 47 | 21.049 | −44.05 |
| 1 | 54 | 20.767 | −44.34 |
| 2 | 56 | 20.607 | −44.63 |
| 3 | 55 | 20.569 | −44.70 |
| 4 | 55 | 20.472 | −44.73 |
| 5 | 56 | 20.404 | −44.83 |
| 6 | 54 | 20.458 | −44.77 |
| 7 | 57 | 20.337 | −44.97 |
| 8 | 56 | 20.234 | −44.99 |
| 9 | 56 | 20.305 | −44.99 |
| 10 | 56 | 20.262 | −45.00 |

## End guard and drift

The headline baseline uses only the 10 s starting guard. Adding an end guard
changes the mean by less than 0.03 dB:

| start / end guard | gain | RSSI |
|---|---|---|
| 10 / 0 s | 20.486 dB | −44.74 dBm |
| 10 / 10 s | 20.487 dB | −44.74 dBm |
| 10 / 20 s | 20.488 dB | −44.74 dBm |
| 10 / 30 s | 20.493 dB | −44.73 dBm |
| 10 / 60 s | 20.505 dB | −44.72 dBm |

The last 40 s is flat (gain 20.1–20.6 dB, RSSI −45.0 dBm), so there is no
walk-in signature in the data. The drift is therefore real.

The two captures are ~33 min apart. Within the C1 run the empty blocks fall
from 23.38 to 21.76 dB; within this empty-only run the level falls at
−0.06 dB/min. The empty-only start is ~24 min after C1 block 9 and is 1.3 dB
lower; the 1.6 dB mean difference is consistent with the observed slow
channel/AGC drift. RSSI moves the same way, so this is a link-level gain
change, not a person-induced shadow.

## Comparison with the alternating run

The empty blocks of `20261210_2114_alternating_A` (P1n C1 run) averaged
**22.08 dB / −43.05 dBm**; this empty-only baseline is **−1.59 dB lower in
gain** and **−1.70 dB lower in RSSI**. The empty-only level is close to the
alternating run's **subject** blocks (~20.0 dB), which is exactly the kind of
between-session drift that makes an absolute threshold invalid.

This does **not** mean the subject was present in the baseline; the operator
confirms the room was empty. It means the static channel moved by ~1.6 dB
between the two captures. The P1n C1 result remains a valid **within-session**
paired contrast; the separate baseline cannot be used to rescale it.

## Caveats

- One session; no repeated empty-only baseline.
- The alternating schedule was not followed; all blocks are relabelled
  `empty_room`, with the original schedule kept for provenance.
- 4 ring-drop records, negligible.
- The clone's labelled RGB LED is unreliable at 3.3 V data; the phone timer is
  the cue.
- Decoupling at the SD socket is still not fitted; rail dips to ~2.7–3.0 V were
  seen earlier but the 16 GB card is stable at 4 MHz.

## Figure

`results/figures/standalone_empty_drift.png` — per-minute gain and RSSI.

## Conclusion

The standalone rig now has a fresh empty-only baseline. Its absolute level is
~1.6 dB below the earlier alternating empty blocks and drifts ~0.7 dB over
11 min; a 20 s end guard changes the mean by <0.03 dB, so this is slow channel
drift rather than end-of-run walking. Use it for cross-session comparison only;
keep **within-session pairing** for C1/L1/L2.
