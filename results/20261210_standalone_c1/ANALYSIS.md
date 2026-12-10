# Standalone C1 repeat — 2026-12-10

First untethered, labelled run on the standalone rig (Rig A) after the storage
bring-up. This is a **repeat of Control C1** (`empty_room ↔
person_in_zone_static`), not a new claim rung: the rig changed (no PC cable,
wall charger, SD module), so the result is a within-session sanity check and a
new baseline, not a replacement for the frozen 2026-11-27/28 C1 numbers.

Session: `data/20261210_2114_alternating_A/` (firmware `76207b9`).

## Setup

- ESP32-S3-DevKitC-1 N16R8, on-module PCB antenna, node↔AP 260 cm, node 88 cm.
- 16 GB FAT32 microSD, 4 MHz SPI, wall charger + MB102; **no PC cable**.
- Self-scheduled firmware: block 1 starts **60 s after reset**, then 5 cycles ×
  60 s `empty_room` / `person_in_zone_static`.
- A 60 s phone timer was started at power-on; block boundaries came from
  `schedule.csv` in board time.
- Subject position: **P1n, 80 cm from the node** (confirmed by the operator
  after the run).

## Integrity

- 66,400 raw records, 19.0 MB, seq 0..66,465, **3 sequence gaps** (0.005%).
  The gaps are at ~12.0 s and ~66.8 s after reset: pre-session warm-up or the
  block-1 start guard. None falls inside a measured 40 s window.
- 662.8 s span, 100.2 Hz mean rate.
- 620 feature rows, 110 columns, **0 non-finite**.
- `tools/check_standalone.py` reports the same counts; the SD write path had
  no hard failure (the 3 gaps are ring drops, not a stall).

## Analysis

**Two-sided 10 s guard:** 10 s discarded at the start and end of every 60 s
block, leaving 40 s per block (37–39 one-second feature rows). This handles the
operator's report that some room exits happened at the end rather than the
start of a block.

| block | condition | start UTC | gain (dB) | RSSI (dBm) | nsd |
|---|---|---|---|---|---|
| 1 | empty | 19:15:43 | 23.38 | −42.47 | 0.253 |
| 2 | subject | 19:16:43 | 20.53 | −44.56 | 0.341 |
| 3 | empty | 19:17:43 | 22.16 | −42.68 | 0.417 |
| 4 | subject | 19:18:43 | 20.11 | −44.99 | 0.325 |
| 5 | empty | 19:19:43 | 21.77 | −43.40 | 0.379 |
| 6 | subject | 19:20:43 | 19.98 | −45.07 | 0.334 |
| 7 | empty | 19:21:43 | 21.31 | −43.59 | 0.405 |
| 8 | subject | 19:22:43 | 19.86 | −45.23 | 0.333 |
| 9 | empty | 19:23:43 | 21.76 | −43.10 | 0.389 |
| 10 | subject | 19:24:43 | 19.88 | −45.18 | 0.323 |

Paired by cycle (subject − empty, 5 pairs):

| feature | effect | sd | t (4 df) | p | sign |
|---|---|---|---|---|---|
| **gain** | **−2.00 dB** | 0.52 | −8.59 | **0.0010** | **5/5 negative** |
| RSSI | −1.96 dB | 0.29 | −15.20 | 0.00011 | 5/5 negative |
| nsd | −0.037 | 0.072 | −1.15 | 0.31 | 4/5 negative |

The gain effect is not a guard artefact:

| two-sided guard | gain effect | t | p | sign |
|---|---|---|---|---|
| 5 s | −1.72 dB | −5.45 | 0.0055 | 5/5 |
| **10 s** | **−2.00 dB** | **−8.59** | **0.0010** | **5/5** |
| 15 s | −1.94 dB | −12.06 | 0.00027 | 5/5 |
| 20 s | −2.23 dB | −9.09 | 0.00081 | 5/5 |

## Comparison with the frozen C1

The historical C1 at **P1n (80 cm)** was ~**−1.1 dB**, 10/10 negative cycles
across two days; at **P1 (120 cm)** it was weak (+0.8 dB, p = 0.23). This run
is confirmed at P1n and gives a larger **−2.0 dB** with a strong RSSI drop
(−2.0 dB). The difference is likely the rig change (no PC cable, SD module on
the wall-charger side, new placement) and/or the exact body/phone posture;
it is not evidence of a new effect size.

This run shows that the **standalone chain reproduces a clear near-field
person effect at P1n**. It should not be pooled with the frozen C1 numbers:
the rig is different, and the absolute empty level (~21–23 dB gain) drifted
across the run. The alternating empty blocks are the fresh **within-session**
baseline used here; a separate empty-only session is only needed for an
absolute/cross-session baseline or after the final powerbank re-taping.

A separate empty-only baseline was recorded immediately after this run
(`results/20261210_standalone_empty/ANALYSIS.md`). It averages 20.49 dB /
−44.74 dBm, i.e. **1.6 dB below** the alternating empty blocks and close to
the subject level — direct evidence that the absolute empty level is not
portable. The within-session C1 contrast above is unaffected.

## Caveats

- Subject position confirmed: P1n, 80 cm from the node.
- One session, 5 cycles, one operator; the alternating empty blocks are the
  fresh within-session baseline, but there is no separate empty-only session
  for an absolute/cross-session comparison.
- 3 ring-drop gaps, all outside the measured windows.
- The board is a clone; its labelled RGB LED did not respond reliably to 3.3 V
  data, so the schedule/phone timer is the cue, not the LED.
- Decoupling at the SD socket is still not fitted; rail dips to ~2.7–3.0 V
  were seen earlier but the 16 GB card is stable at 4 MHz.

## Figure

`results/figures/standalone_c1_gain.png` — block gain and RSSI, empty vs
subject.

## Conclusion

The untethered standalone logger produced a clean 660 s alternating capture
and a **5/5 negative, −2.0 dB** static-person effect at **P1n (80 cm)**
(p = 0.001), with the same sign on RSSI. The alternating empty blocks are the
fresh within-session baseline. This validates the storage/scheduling path
end-to-end. A separate empty-only baseline is still needed only for
absolute/cross-session comparisons after the final powerbank re-taping.
