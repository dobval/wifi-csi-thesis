# Alternating protocol — first partial run, 2026-11-26

> **Correction 2026-11-28.** The shape correlations and the "frequency-flat /
> CSI adds nothing" conclusion below were computed over all 64 CSI slots.
> Slots 0 and 27–37 are always zero; including them inflated the correlations.
> With the 52 valid subcarriers masked, the across-condition shape correlation
> is **0.743** on 2026-11-27 and **0.264** on 2026-11-28, not 0.967/0.928, and
> the 80 cm perturbation has a measurable frequency-selective component. The
> gain-level result and the drift warning stand. Read
> `results/20261128_detection_limits/ANALYSIS.md` before citing any shape
> number in this file.
>
> **Ladder change (2026-12-01).** The stationary-person result in this file is
> now **Control C1**, not L3. The active ladder is **L1 human motion** and
> **L2 object/furniture rearrangement** (`object_in_zone`). Breathing is
> dropped.

`data/20261126_0949_alternating_A_PARTIAL/` — 360 s captured, 35 643 rows,
0 sequence gaps, 100.2 Hz, channel 6, 0 malformed rows.

**Only blocks 1–3 are valid.** The phone cue loop died just before block 4.
Blocks 4+ were recorded but the subject was not guided, so their labels are
meaningless. Always analyse this session with `--blocks 1-3`.

## What actually happened

| block | condition | mean \|H\| | mean RSSI |
|---|---|---|---|
| 1 | empty_room | 9.373 | −39.02 |
| 2 | person_out_of_zone | 9.812 | −38.84 |
| 3 | empty_room | 9.187 | −39.11 |
| 4 | person_out_of_zone *(not cued)* | 10.639 | −38.35 |

The two empty blocks agree to **0.19** in mean amplitude. The person blocks sit
**+0.44** and **+1.45** above their neighbours.

That ordering is the first evidence that the within-recording design works: with
both conditions in one continuous capture, the empty blocks are more similar to
each other than either is to a person block. The earlier session-level design
could not show this, because two empty sessions 15 min apart separated as
strongly as empty vs person.

## What this is not

Not evidence of detection. With 3 usable blocks there is **one** paired
observation, and the permutation null over 3 blocks is degenerate:

```
per-cycle paired difference: n=1, delta +0.44
best block feature AUC 0.000 -> permutation null 0.500 -> within null
```

`within null` is the correct verdict: one pair cannot exceed a null built from
one pair. This run validates the *mechanism*, not the effect.

## The failure

The phone script exited around block 4 (~6 min into the run) and Termux showed
its end-of-session prompt; pressing Enter closed the session. The PC capture
continued unguided until it was stopped manually.

Three fixes came out of it (`tools/phone/record_remote.sh`):

1. **Auto-stop on exit.** An `EXIT` trap now sends `SIGTERM` to the remote worker
   if the cue loop ends before the schedule completes. An unguided capture has no
   valid labels, so leaving it running only holds the serial port for an hour.
2. **Phone-side log** at `~/csi_cue.log`, timestamped, including every cue and the
   exit code, so a failure leaves evidence instead of a closed terminal.
3. **`</dev/null` on the background ssh**, so it cannot consume keystrokes meant
   for the cue loop.

Running the cue loop inside phone-side `tmux` protects against the *terminal*
closing. It does not protect against Android killing the app; that needs battery
optimisation disabled for Termux. The later SIGKILLs were caused by `alarm()`
backgrounding up to five jobs per cue and crossing Android's concurrent-child
limit; the cue loop is now terminal-only and forks once per second.

## Next

Re-run a full schedule. Then `probe_alt.py` with no `--blocks` restriction, and
read the within-recording null (odd vs even empty blocks) before the effect.

---

## First complete run — `20261126_1050_alternating_A` (600 s, 5 pairs)

Mechanical success: 10/10 blocks used, 60 186 rows, 0 skipped, phone survived the
whole run with the terminal-only cue display. The plumbing now works.

| block | condition | mean \|H\| | RSSI |
|---|---|---|---|
| 1 | empty_room | 10.324 | −37.50 |
| 2 | person_in_zone_static | 8.919 | −38.41 |
| 3 | empty_room | 10.296 | −37.49 |
| 4 | person_in_zone_static | 10.926 | −36.50 |
| 5 | empty_room | 8.313 | −39.03 |
| 6 | person_in_zone_static | 9.508 | −37.61 |
| 7 | empty_room | 8.309 | −39.03 |
| 8 | person_in_zone_static | 10.464 | −36.80 |
| 9 | empty_room | 10.479 | −36.94 |
| 10 | person_in_zone_static | 12.722 | −35.40 |

Paired deltas (person − empty): −1.27, +0.52, +1.17, +2.00, +1.68 dB.
Mean **+0.82 dB**, sd 1.49 units, **4/5 positive**, paired **t = 1.45 on 4 df**
(p ≈ 0.22). At d = 0.65 this needs **≈19 pairs** for 80 % power.

### Why the reported "within null" is not a negative result

The permutation null over 5-vs-5 blocks saturates at |AUC−0.5| = 0.500: with ten
blocks and nineteen features, chance alone separates them perfectly on at least
one feature. So "within null" here means the test has **no power**, not that the
effect is absent. `probe_alt.py` now prints that warning explicitly.

### The real problem: the empty baseline is bimodal

Empty means: 10.324, 10.296, **8.313, 8.309**, 10.479 — a **~2 dB step** down
between cycles 2 and 3 and back up by cycle 5. Person means scatter 8.919–12.722,
a range of ~3.8 units (~3.4 dB). Both are larger than the +0.82 dB effect.

The empty-vs-empty statistic (|AUC−0.5| = 0.333) is that step showing up, not
drift-free stability. Something about the "empty" condition was not constant
across the run, and the person blocks varied more than the condition did.

Until that is explained, more pairs will only buy precision about an unstable
contrast.

### Shape is invariant: the effect is frequency-flat gain

Block-mean subcarrier pattern correlates at **r = 0.991** between empty blocks,
**0.990** between person blocks, and **0.982** across conditions. The 64-subcarrier
profile is essentially the same in all ten blocks.

| feature | empty | person | AUC |
|---|---|---|---|
| gain (mean \|H\|) | 9.544 ± 1.01 | 10.508 ± 1.31 | 0.280 |
| gain-normalised temporal sd | 0.355 ± 0.037 | 0.350 ± 0.048 | **0.520** |
| RSSI | −37.0 | −36.6 | 0.240 |

**After dividing out the gain there is nothing left** (AUC 0.520 is chance). The
entire difference between the conditions is a scalar level shift of ~1 dB applied
uniformly across the 20 MHz band — which is exactly what RSSI measures, and RSSI
scores the same (0.240 vs 0.280).

Meanwhile the *empty* condition alone spans **2.17 dB over ten minutes** with
nobody in the room. The 6 h soak showed minute-to-minute steps up to 4.1 dB.

### What this means

With the node **260 cm from the AP** and both antennas at 88 cm, a stationary
person at **~120 cm from the node** (P1) is a **frequency-flat ~1 dB
perturbation, below the link's own drift**. (The 260 cm is the node↔AP link,
not the node↔person distance.) CSI carries no information that RSSI does not,
because the body is not changing the multipath *structure* — only the overall
level. Posture, facing and arm position are therefore not the source of the
variance; they were ruled out by the invariant shape.

Two honest options:

1. **Report it as the detection envelope.** "With the node 260 cm from the AP and
   both antennas at 88 cm, a stationary person 120 cm from the node is a ~1 dB
   frequency-flat perturbation, indistinguishable from the link's 2.2 dB/10 min
   drift. CSI offers no gain over RSSI at this geometry." That is a defensible
   negative result. (260 cm is the link length, not the person distance.)
2. **Change the geometry so the body intercepts a meaningful share of the power.**
   Standing in the near field of one antenna (~60–80 cm) loads and detunes it,
   producing large and frequency-selective changes. That is where CSI should
   separate from RSSI — but the detection zone is then the antenna's near field,
   not the middle of the room.

---

## Near-field position — `20261127_1124_alternating_A` (600 s, 5 pairs)

P1 moved from **~120 cm from the node** to **~80 cm from the node**. The node↔AP
link stayed at 260 cm. Same protocol, 10/10 blocks, 60 283 rows, 0 skipped.

| cycle | empty | person | delta |
|---|---|---|---|
| 1 | 9.931 | 7.709 | −2.20 dB |
| 2 | 8.423 | 8.148 | −0.29 dB |
| 3 | 8.425 | 7.759 | −0.72 dB |
| 4 | 8.441 | 6.899 | −1.75 dB |
| 5 | 8.528 | 7.616 | −0.98 dB |

**5/5 negative**, mean **−1.19 dB**, sd 0.77, **t = −3.27 on 4 df (p ≈ 0.03)**,
d = 1.46. At that effect size ~4 pairs suffice: this is the first statistically
significant L3 result.

The sign also flipped. At 120 cm the person *raised* the level (consistent with
phase cancellation); at 80 cm they consistently *lower* it. That is shadowing
dominating over cancellation, which is what moving into the antenna's near field
should do.

### But RSSI still ties CSI

| feature | empty | person | AUC |
|---|---|---|---|
| gain (mean \|H\|) | 8.45 | 7.63 | **1.000** |
| gain-normalised temporal sd | — | — | 0.600 |
| RSSI | −38.31 | −39.49 | **1.000** |
| shape correlation, empty↔person | | | **r = 0.967** |

The perturbation is still almost entirely frequency-flat: the subcarrier profile
correlates at 0.967 across conditions, and dividing out the gain leaves AUC 0.600.
RSSI separates the conditions **perfectly**. So at 80 cm this is a reliable
detector, but it is an RSSI-level detector — CSI is not contributing.

### The baseline was quieter this run

Empty blocks spread **1.51 dB** overall, and only **0.11 dB** if block 1 is set
aside (9.931 vs 8.42–8.53). Block 1 is an outlier, most likely residual transit at
the very start; it is the least trustworthy block in any session because the
subject has only just left. Excluding cycle 1 keeps the result: mean −0.94 dB,
t = −3.10 on 3 df.
