# Live adaptive demo — 2026-12-23 test feedback

Log: `results/live_demo/live_session.jsonl` (1 Hz telemetry + UI events).
Operator marks (chronological):

| mark frame | label | nsd | adaptive P (old rule) | status | fixed model P |
|---|---|---|---|---|---|
| 253 | still person | 0.344 | 0.111 | QUIET | 0.000 |
| 351 | moving arm 5 cm in front of ESP | 0.418 | 0.691 | ACTIVITY | 0.996 |
| 388 | moving person at P1 | 0.424 | 0.724 | ACTIVITY | 0.996 |
| 411 | moving person at P1n | 0.555 | 0.580 | LOW CONFIDENCE | 0.996 |

## What went wrong

- The page calibrated at frames 7–12 (`baseline nsd = 0.432`, `sd = 0.043`)
  while the board was still USB-connected on the desk. The operator then
  switched to the powerbank; packet seq dropped 58 → 1 and `board_ms` reset
  (17.6 s gap, frames 58 → 59).
- The page did not reset its baseline on that board reboot. After reboot,
  empty-room nsd was ~0.34; the adaptive baseline took roughly 3 minutes to
  creep from 0.432 down to 0.345, suppressing early activity scores.
- The adaptive score was conservative: baseline `sd` had a 10 % of mean floor
  and a 1.1 logistic scale, so real moving cases peaked around 0.69–0.72 and
  P1n at the mark was only 0.58.
- The fixed 9-feature int8 model was correct at all four marks in this room,
  but it is not adapted and is not evidence of cross-room generalisation.

## Changes after this test

- Board reboot/powerbank switch automatically discards old history and
  restarts the 7 s transition + 5 s empty-room calibration
  (`ui_transition_start` with `reason=board_reset`).
- Baseline sd floor reduced 10 % → 8 % of mean; logistic scale 1.1 → 0.8.
  Replaying the old frames with the updated rule gives marked-frame
  probabilities 0.04 / 0.82 / 0.85 / 0.68 (still QUIET, all three moving
  marks ACTIVITY).
- Offline guarded re-check (`tools/eval_adaptive_live.py`): `20261217`
  100.00 % (399/399); `20261216` 97.87 % (368/376; 7 FP, 1 FN).

## Caveats

- Marks are single moments, not labelled intervals; they show instant
  response, not full session accuracy.
- Cross-room validation still requires a real test in a different room with a
  fresh empty-room calibration.
- The adaptive score is a motion/activity detector relative to a calibrated
  room baseline; a long-stationary person can eventually be absorbed into the
  slow baseline.


## Second live test — same evening, after auto-recalibration + scoring changes

Fresh page load/server session; board had rebooted (sequence restarted at 1).
Calibration completed at frame 12 (`baseline nsd = 0.37434`, `sd = 0.02995`,
the 8% floor). Marks:

| frame | label | nsd | rolling mean | adaptive P | status | fixed model P |
|---:|---|---:|---:|---:|---|---:|
| 36 | moving arm 5 cm in front of ESP | 0.501 | 0.489 | **0.957** | ACTIVITY | 0.996 |
| 88 | still person | 0.364 | 0.377 | **0.165** | QUIET | 0.996 |
| 99 | still person | 0.371 | 0.374 | **0.141** | QUIET | 0.965 |
| 106 | still person | 0.370 | 0.369 | **0.122** | QUIET | 0.820 |
| 124 | moving person at P1 | 0.435 | 0.453 | **0.823** | ACTIVITY | 0.996 |
| 138 | moving person at P1n | 0.455 | 0.457 | **0.843** | ACTIVITY | 0.996 |

All six marked moments classified as expected with the adaptive score; the
fixed int8 model (not adapted) stayed high during the still-person marks
(0.82–0.996), showing why the adaptive baseline/confidence matters when the
board layout or conditions change. Both runs are in
`results/live_demo/live_session.jsonl`, separated by `server_start`; this
table uses the second run (frames after the second `server_start`).