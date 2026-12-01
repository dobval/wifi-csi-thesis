# Detection limits, Control C1, and the L2 object baseline — 2026-12-01

This note does four things:

1. records a **correction** to the earlier shape/flatness analysis;
2. establishes **Control C1** — the stationary-person near-field result;
3. defines the **L2 object/furniture-rearrangement experiment** that replaces
   the old stationary-human claim rung;
4. evaluates the on-device / TinyML path.

It supersedes the *shape* claims in
`results/20261126_alternating_probe/ANALYSIS.md`. The session-level negative
result in `results/20261125_l3_probe/ANALYSIS.md` stands: between-session drift
is still as large as any occupancy effect, which is why the unit of analysis is
the within-recording alternating run. The old "L3" label is retired; the
stationary-person result is **Control C1**, not a claim rung.

Generated tables:

- `near_field_80cm/blocks.csv`, `near_field_80cm/cycles.csv` — person 80 cm (P1n)
- `p1_120cm_link260cm/blocks.csv`, `p1_120cm_link260cm/cycles.csv` — person 120 cm (P1)
- `out_of_zone_link260cm/blocks.csv`, `out_of_zone_link260cm/cycles.csv` — P3 sofa

Regenerate with `tools/report_limits.py` (commands at the end).

> **Distance convention.** In this note, **260 cm is always the ESP↔AP link**,
> never the ESP↔person distance. The only person positions tested are **P1,
> ~120 cm from the ESP**, and **P1n, 80 cm from the ESP**. P3 (sofa) is off the
> link and its distance is not a controlled in-zone condition.

---

## 1. Correction: 64 CSI slots, 52 subcarriers

Every CSI row carries 128 int8 values = 64 complex slots. On this
firmware/rig, **slots 0 and 27–37 are always exactly zero** in every row of
every capture checked (2026-11-25, 11-26, 11-27, 11-28):

```
zero slots: 0, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37   (12 of 64)
valid:      1–26, 38–63                                      (52 of 64)
```

These are the DC/guard/null subcarriers. The earlier tools averaged over all
64 slots. That has three consequences:

- every mean amplitude was multiplied by 52/64, so **dB ratios were unaffected**
  but absolute levels were not comparable to a 52-subcarrier mean;
- the per-frame linear phase fit was anchored on twelve constant zeros, biasing
  the SFO slope;
- the 64-slot subcarrier profile correlations were inflated by the twelve
  identical zeros. A correlation of 0.99 was partly the zeros correlating with
  themselves.

`tools/csi_common.py` now defines the valid set and every tool masks it. All
numbers below use the 52 real subcarriers. The correction does **not** change
the sign or size of the gain result (dB deltas are invariant), but it
materially changes the shape result. The sentence "the perturbation is
frequency-flat, so CSI adds nothing over RSSI" is therefore **withdrawn as
stated** and replaced by the qualified analysis in §3.

---

## 2. Control C1 — near-field 80 cm: the gain result is real

Both days used P1n, **80 cm from the ESP**; the ESP↔AP link was 260 cm. The
auto-generated session files still say "mid-point"; the per-session
`PROVENANCE.md` files record the correction. The subject stood, phone in the
right hand at chest height.

Per-cycle paired change, person minus empty, in mean |H| over the 52 valid
subcarriers:

| day | cycle 1 | cycle 2 | cycle 3 | cycle 4 | cycle 5 | mean | sd | paired t (4 df) | sign |
|---|---|---|---|---|---|---|---|---|---|
| 2026-11-27 | −2.20 | −0.29 | −0.72 | −1.75 | −0.98 | **−1.19 dB** | 0.78 | **t = −3.42, p = 0.027** | 5/5 |
| 2026-11-28 | −7.00 | −5.72 | −0.70 | −1.55 | −0.82 | **−3.16 dB** | 2.98 | t = −2.37, p = 0.077 | 5/5 |
| both days | | | | | | **−2.17 dB** | 2.30 | t = −2.99, p = 0.015 | **10/10, p = 0.002** |

The sign test is the robust summary: **ten out of ten cycles are negative**
across two days, two-sided binomial p = 0.002. The magnitude is not stable, and
the second day is visibly bimodal.

### The 2026-11-28 baseline step

The empty blocks on 11-28 are 12.36, 12.32, then 9.84, 9.66, 9.73. A **~2.5 dB
step** occurs between cycles 2 and 3, in both conditions. The person blocks are
5.52, 6.38, then 9.08, 8.08, 8.85. Rate, MCS, bandwidth, SGI and channel are
constant across all ten blocks, and the noise-floor estimate moves by at most
1 dB, so this is not rate adaptation. It is a real change of the static channel
or of the subject's coupling.

The stable cycles 3–5 on 11-28 give −0.70, −1.55, −0.82 dB: mean **−1.02 dB**,
which agrees with 11-27's −1.19 dB. The first two cycles are a different regime
(empty ~12.3, person ~5.5–6.4). We do not know whether the subject was closer,
the phone orientation changed, or the link state changed. **Do not pool the
first two cycles with the rest without saying so.**

Excluding the two 11-28 cycles before the step, the remaining eight pairs give
mean **−1.13 dB**, sd 0.64, t = −4.95 on 7 df, p = 0.0017, 8/8 negative. That is
the cleanest statement of the near-field effect: **a sign-stable ~1 dB drop in
gain when a person stands 80 cm from the node**, with occasional much larger
shadows when the baseline is high.

---

## 3. Control C1 — shape vs gain: the correction matters

For each block we form the 52-subcarrier mean-amplitude profile, convert to dB,
and subtract its mean. The RMS difference between two blocks is then a
frequency-flatness distance: 0 dB would be a pure gain change.

| session | within-empty | within-person | across empty↔person | gain-normalised variability AUC |
|---|---|---|---|---|
| 2026-11-26, person 120 cm (P1), link 260 cm | 0.49 dB | 0.53 dB | 0.70 dB | 0.520 |
| 2026-11-27, person 80 cm (P1n), link 260 cm | 0.53 dB | 0.58 dB | **0.97 dB** | 0.600 |
| 2026-11-28, person 80 cm (P1n), link 260 cm | 0.50 dB | **1.41 dB** | 1.38 dB | 1.000 |

Reading the table:

- **P1, person 120 cm:** the across-condition shape change (0.70 dB) is only
  ~0.2 dB above the within-condition drift (0.49–0.53 dB). The effect is
  predominantly a gain change. This is the original negative result, and it
  survives.
- **11-27, person 80 cm:** the across-condition change (0.97 dB) is ~0.4 dB above
  drift, and two cycles show 1.25–1.33 dB, larger than any within-condition
  pair. There is a **real frequency-selective component** at 80 cm. It is not
  present in every cycle, which is consistent with a small posture/position
  change between blocks.
- **11-28, person 80 cm:** the across-condition distance (1.38 dB) is not larger than
  the within-person distance (1.41 dB), because the person blocks themselves
  span the 2.5 dB baseline step. This session **cannot** separate a structural
  person effect from a link-state change.

Two details of the 11-28 run are worth keeping as leads, not claims. The empty
blocks keep a stable shape (0.50 dB) across the 2.5 dB gain step, so the step is
mostly a level change. The person blocks change shape more (1.41 dB) and their
gain-normalised temporal sd is **0.22–0.35** versus **0.43–0.46** for empty
blocks. That is a possible CSI-specific feature (a still body stabilising the
near-field coupling), but this run cannot separate it from a change in the
subject's exact position or phone orientation. A stable-baseline repeat with a
phone-only control is the test.

So the honest position is:

> At P1 (person 120 cm from the ESP) the perturbation is predominantly gain and
> is not separable from drift. At P1n (person 80 cm from the ESP) there is a
> measurable frequency-selective component on 11-27, but it is not yet
> consistent across cycles or days, and the 11-28 repeat is confounded by a
> baseline step. RSSI still ties the gain feature on every session. CSI is **not
> yet shown** to add a reliable feature over RSSI at 80 cm, but the earlier
> claim that it adds *nothing* was an artefact of the twelve null subcarriers
> and is withdrawn.

The P1 (120 cm) and P1n (80 cm) effects also have opposite signs: +0.82 dB at
P1 (consistent with phase cancellation) and −1.0 to −3.2 dB at P1n (consistent
with shadowing / near-field loading). That is physically sensible and is the
strongest argument that the 80 cm result is not an artefact of the analysis.

---

## 4. Established detection envelope

| condition | geometry | n | effect | test | verdict |
|---|---|---|---|---|---|
| **C1** `person_in_zone_static` | person 120 cm (P1); link 260 cm; standing | 5 pairs, 1 day | +0.82 dB | t = 1.41, p = 0.23; 4/5 | **not detected**; below drift |
| `person_out_of_zone` | P3 sofa, off the link; seated | 2 pairs, partial run | +0.84 dB | not interpretable | **not established** |
| `empty_room` vs `empty_room` | link 260 cm; two sessions 15 min apart | 2 sessions | AUC 1.000 on RSSI | drift | **drift dominates**; any RSSI threshold fires on an unchanged room |
| **C1** `person_in_zone_static` | person 80 cm (P1n); link 260 cm; standing | 10 pairs, 2 days | −1.1 to −3.2 dB | sign 10/10, p = 0.002; stable cycles −1.13 dB, p = 0.0017 | **detected in the near field** |
| **C1** `person_in_zone_static` | person 80 cm (P1n) | 2 days | shape change 0.97 dB (11-27) | within-condition 0.53–0.58 dB | **structural component present, not yet reliable** |
| L1 motion | not measured | — | — | — | not started |
| L2 `object_in_zone` | P1n (80 cm) and P1 (120 cm); object, no person | 4 sessions × 5 pairs | 0.6–7.3 dB | 5/5 each, p ≤ 0.022 | **within-session placement detection positive; cross-session baseline not portable** — `results/20261201_object_probe/ANALYSIS.md` |

What this fixes as the detection limit:

- **Person distance:** a stationary person is detectable only in the antenna's
  near field, **80 cm from the ESP**. At **120 cm from the ESP** (P1) the effect
  is ~1 dB and below the link's own 2.2 dB/10 min drift. The detection zone is
  the near field, not the room. The **260 cm is the ESP↔AP link**, not a person
  distance.
- **Feature:** the reliable feature is scalar gain / RSSI. RSSI ties CSI gain
  on every session. The CSI-specific shape feature is promising at 80 cm but
  not yet stable.
- **Duration / drift:** 60 s blocks with 10 s guards are enough for the gain
  test, but the empty baseline can step by 2.5 dB inside a 10 min run. A
  detection claim must be paired within the recording, and a classifier must
  not be trained on absolute levels.
- **Subject and posture:** one subject, standing, phone in the right hand. The
  phone is a metal object in the near field and is part of the condition. A
  phone-only control has not been done.
- **Statistics:** five pairs per day saturate the block-level permutation null
  (5 vs 5 blocks, 19 features). The paired t on per-cycle deltas and the sign
  test are the honest tests. Do not quote the block-level AUC from a single
  10-block session.

---

## 5. L1, L2 and Control C1 — what to do next

### L1 — motion (the primary deliverable)

L1 is the rung that should be finished first. A walking person changes the
multipath structure dynamically, not just the scalar gain, so the effect should
be much larger than the stationary case and should be visible in amplitude
variance and in the 0.5–5 Hz band.

Suggested capture: `--alternate 60 --cycles 10` with
`empty_room ↔ person_in_zone_moving`, at P1 (120 cm) and P1n (80 cm), two days.
The existing `probe_alt.py` computes the gain-normalised temporal variability,
which is the natural L1 feature; a spectral feature (band power 0.5–5 Hz) should
be added next.

### L2 — object / furniture rearrangement (the thesis centerpiece)

The L2 contrast is `empty_room ↔ object_in_zone`: one continuous recording,
90 s blocks, 5 cycles, 20 s guard (50 s usable per block). The object is a known
item at P1n (80 cm) or P1 (120 cm).
The label is always `object_in_zone`; the object type, size, material and
orientation go in `--notes`. Nobody is in the room during the measured block.

**Measured 2026-12-01.** Four sessions: chair 80 cm −1.57 dB, paper bag 80 cm
+0.63 dB, metal bottle 80 cm +5.61 dB, chair 120 cm +7.31 dB; 5/5 cycles each,
p ≤ 0.022. The empty baseline moved ~9 dB across the evening, so L2a is a
within-session placement detector; the 120 cm result is baseline-confounded.
Full analysis: `results/20261201_object_probe/ANALYSIS.md`.

Object matrix used:

| object | position | why |
|---|---|---|
| wooden chair | P1n, 80 cm | large dielectric object, comparable to a seated person |
| cardboard box | P1n, 80 cm | low-metal, large; isolates size from conductivity |
| metal tray / small metal object | P1n, 80 cm | high-contrast conductor; tests material sensitivity |
| wooden chair | P1, 120 cm | distance dependence: does the effect survive outside the near field? |

Use a **20 s guard** for placement/removal. The operator places the object,
leaves, closes the door, and the measured block starts after the guard. The
object must return to the same footprint and orientation every cycle.

Analysis: per-cycle paired gain, shape correlation, gain-normalised temporal
variability, and the within-recording empty-empty null. Decision rule:

- **Positive:** object blocks separate from empty in at least 4 of 5 cycles,
  with the same sign, and the effect is above the within-recording null.
- **Negative:** no consistent separation. Report the object size, material and
  distance; that is a boundary result, not a failed experiment.
- **Near-field only:** detected at 80 cm but not 120 cm means L2 is a near-field
  object-change detector, not a room-scale one.
- **Not person-specific:** if the object produces the same signature as the
  stationary person, the detector is an **environmental-change detector**. That
  is the main conceptual result and the honest interpretation of C1.

### Control C1 — stationary person

Two more 80 cm days with a **stable baseline** would settle the shape question.
Add:

- an empty baseline immediately before and after the alternating run;
- a `P1` (120 cm from the node) and `P1n` (80 cm from the node) distance sweep
  in the same day, same subject, same posture;
- a **phone-only** control at P1n (phone held, no person) to separate the body
  from the handset;
- log door/window state, AP uptime and any furniture change in `session.md`.

C1 is a control, not a claim rung. It tells you what the near-field detector can
see before you ask whether an object produces the same signature.

---

## 6. TinyML: what is feasible on the ESP32-S3

### 6.1 The data-rate argument

The serial stream is ~44 KB/s because every CSI row is ~437 B of text with
metadata. The actual CSI payload is 52 complex subcarriers × 2 bytes × 100 Hz
≈ **10.4 KB/s**. A decision is a few bytes. Sending raw CSI to a PC is the
expensive part; a feature vector plus a class label is three orders of
magnitude smaller. That is the privacy and bandwidth case for on-device
inference.

### 6.2 Feature budget

A 60 s block at 100 Hz is 6,000 frames. Storing it as int8 I/Q is **624 KB**;
as float32 it is 1.25 MB. The ESP32-S3 has 512 KB internal SRAM and 8 MB PSRAM
(currently disabled). Raw-block buffering is therefore a PSRAM job, not an SRAM
job.

Do not buffer raw CSI for the model. Stream the statistics:

| feature | size (float32) | notes |
|---|---|---|
| 52-subcarrier mean | 208 B | gain + shape |
| 52-subcarrier sd | 208 B | temporal variability |
| 8 band means | 32 B | coarse shape |
| 8 band sds | 32 B | coarse variability |
| gain-normalised shape | 208 B | gain-free profile |
| RSSI mean/sd | 8 B | scalar reference |
| 0.5–5 Hz band power | 8 B | motion; object change is in gain/shape |
| **total** | **< 1 KB** | per decision window |

A ring buffer of 2 s of raw CSI (52 × 2 × 200 = 20.8 KB) is enough for a
streaming mean/sd. For a 60 s object window, keep a 60 s ring of **feature
frames** (e.g. 1 Hz × 32 features × 4 B = 8 KB), not raw CSI.

### 6.3 Model budget

| model | parameters | int8 size | inference at 240 MHz |
|---|---|---|---|
| logistic regression on 20 features | ~21 | < 1 KB | < 0.1 ms |
| MLP 64→16→1 | ~1.1 k | ~1 KB | < 0.1 ms |
| 1D-CNN 8→16→1, 2 s window | ~2–5 k | 2–5 KB | < 1 ms |
| small tree ensemble | ~1–10 k nodes | 5–20 KB | < 1 ms |

The ESP32-S3 is not the bottleneck. The bottleneck is **labelled data and
domain shift**, not compute or memory.

### 6.4 What a TinyML model would actually add

- **L2 object detection:** a threshold on gain/shape already gets a strong
  signal in the near field. A learned model is only justified if it uses the
  shape features and beats RSSI under drift. A logistic regression on gain +
  shape is the right first model; a CNN is overkill until the object matrix is
  collected.
- **L1 motion:** this is where a small model earns its place. A 2 s window with
  amplitude variance and 0.5–5 Hz band power should separate walking from
  empty. A 1D-CNN or a small MLP on those features is a realistic TinyML
  deliverable.

### 6.5 Standalone device

The standalone logger is the right engineering move and a prerequisite for
TinyML:

- **Power:** ESP32-S3 Wi-Fi RX ~100–150 mA at 3.3 V; microSD write ~20–50 mA.
  A 10,000 mAh powerbank gives roughly 1.5–2 days at 150 mA; a 20,000 mAh bank
  about 3–4 days. A phone charger is fine for bench runs.
- **Storage:** a 32 GB card at ~44 KB/s holds ~8.5 days of raw text; at
  10.4 KB/s of binary CSI it holds ~35 days. Log raw CSI for ground truth and
  a feature stream for the model.
- **Pipeline:** CSI callback → lock-free ring buffer → feature task (1 Hz) →
  model → decision/log. Never write to SD from the Wi-Fi callback.
- **Rig change warning:** the PCB antenna is parasitically coupled to the USB
  cable (`STATE.md`). Unplugging the PC end and plugging a powerbank changes
  the static channel. Re-tape, re-measure and **re-record the empty baseline**
  after the change. Keep the powerbank, SD module and wires out of the antenna
  near field; a card module next to the board is a new reflector.
- **Time base:** the board clock is not wall time. Add an RTC or NTP sync at
  boot and write a 1 Hz clock sidecar, as the PC capture already does.

### 6.6 Evaluation protocol for a TinyML claim

- Split by **day**, not by block. Train on 11-27, test on 11-28, and vice
  versa; report both.
- Report per-cycle paired results and a sign test, not only AUC.
- Calibrate on an empty baseline recorded at the start of each session.
- Report false alarms on an empty room at the same threshold, including the
  2.2 dB/10 min drift.
- Quantise to int8 and report the accuracy drop versus float.
- Report model size, RAM, latency and average current.

**Verdict:** TinyML is feasible on this hardware, but the current dataset is
too small and too drift-confounded for a learned L2 model. The defensible
near-term sequence is: (1) standalone SD logger, (2) on-device feature
extraction, (3) L1 motion detector, (4) L2 object matrix on the PC rig,
(5) L2 object classifier only if the shape feature survives a stable-baseline
repeat.

---

## 7. Provenance and protocol fixes made with this note

- `data/20261127_1124_alternating_A/PROVENANCE.md` and
  `data/20261128_2208_alternating_A/PROVENANCE.md` record that both runs used
  P1n, 80 cm, despite the stale "mid-point" cue text.
- `docs/layout.md` now defines **P1** (person 120 cm from the node) and **P1n**
  (person 80 cm from the node) as different conditions. The 260 cm is the
  node↔AP link in both.
- `tools/record_session.sh` now accepts `object_in_zone`,
  `--subject-distance-cm` and `--position-text`, and writes
  `Subject position` / `Subject distance from node` into `session.md`. Object
  runs use `--condition-b object_in_zone` and put the object identity in
  `--notes`.
- `tools/csi_common.py` centralises the 52-subcarrier mask; `probe_alt.py`,
  `probe_l3.py` and `report_limits.py` use it.

The 11-28 baseline step is **not** explained. It is recorded here, not hidden.
The first two cycles of 11-28 should be treated as a separate regime until a
repeat with a stable baseline says otherwise.

---

## 8. Reproduce

```bash
python3 tools/csi_common.py data/20261127_1124_alternating_A   # layout check
python3 tools/probe_alt.py data/20261127_1124_alternating_A
python3 tools/probe_alt.py data/20261128_2208_alternating_A
python3 tools/probe_alt.py data/20261126_1050_alternating_A

python3 tools/report_limits.py --out results/20261128_detection_limits/near_field_80cm \
    data/20261127_1124_alternating_A data/20261128_2208_alternating_A
python3 tools/report_limits.py --out results/20261128_detection_limits/p1_120cm_link260cm \
    data/20261126_1050_alternating_A
python3 tools/report_limits.py --out results/20261128_detection_limits/out_of_zone_link260cm \
    data/20261126_0949_alternating_A_PARTIAL
```

The L2 object run is a normal 60 s alternating capture. The object identity
goes in `--notes`; the label stays `object_in_zone`:

```bash
./tools/record_session.sh --label alternating --alternate 90 --cycles 5 --guard 20 \
    --condition-a empty_room --condition-b object_in_zone \
    --distance-cm 260 --height-cm 88 \
    --subject-distance-cm 80 --position-text "P1n (80 cm from the node)" \
    --notes "wooden chair, 45x45x90 cm, same orientation"
```

Repeat at P1 with `--subject-distance-cm 120 --position-text "P1 (120 cm from
the node)"`. Repeat with a metal object and a cardboard box to separate size
from material.

---

## 9. Bottom line

- **Control C1:** the stationary person at 80 cm is real and sign-stable across
  two days: **10/10 cycles negative**, sign-test p = 0.002; the stable-regime
  effect is **~−1.1 dB**. At 120 cm the same person is ~+0.8 dB, p = 0.23,
  below drift. The 260 cm is the link length, not the person distance.
- **L2 is the open question:** does `object_in_zone` produce the same near-field
  signature as the stationary person? If yes, the detector is an
  environmental-change detector, not a person-specific one. If no, the body
  effect is stronger than a comparable object.
- The earlier "frequency-flat" claim was partly an artefact of twelve null
  subcarriers. At 80 cm there is a real shape component on 11-27, but it is not
  yet reliable and the 11-28 repeat is confounded by a 2.5 dB baseline step.
  **RSSI still ties CSI gain.**
- L1 is the primary person-specific deliverable. L2 is the object matrix at
  P1n and P1. Both are needed before a learned model is justified.
- TinyML is feasible on the ESP32-S3 (feature vector < 1 KB, model < 10 KB,
  < 1 ms inference), but the current data cannot support a learned L2 model.
  Build the standalone logger and the L1 detector first; let the L2 model
  follow the object data.
