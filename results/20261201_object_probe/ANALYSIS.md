# L2 object probe — four object sessions, 2026-12-01

Four complete alternating captures on one evening, all at placement A
(node↔AP link 260 cm, both antennas 88 cm, taped, cable broken at the PC end).
This is the first L2 dataset: `empty_room ↔ object_in_zone`.

| session | object | object position | cycles | effect (object − empty) | paired t (4 df) | sign |
|---|---|---|---|---|---|---|
| `20261201_1802` | wooden chair, 88 cm high | **P1n, 80 cm** | 5 | **−1.57 dB** (sd 0.26) | t = −13.32, p = 0.0002 | 5/5 |
| `20261201_1829` | paper bag, 84×30×11.5 cm | **P1n, 80 cm** | 5 | **+0.63 dB** (sd 0.39) | t = +3.66, p = 0.022 | 5/5 |
| `20261201_1901` | insulated metal bottle, 29×7.9 cm, on the 88 cm chair | **P1n, 80 cm** | 5 | **+5.61 dB** (sd 0.68) | t = +18.48, p = 0.0001 | 5/5 |
| `20261201_2002` | same wooden chair | **P1, 120 cm** | 5 | **+7.31 dB** (sd 0.75) | t = +21.82, p < 0.0001 | 5/5 |

The **260 cm is the node↔AP link**, never the object distance. P1n = 80 cm
from the ESP; P1 = 120 cm from the ESP. The 2002 session's position string says
"P1n (120 cm)" by mistake; `PROVENANCE.md` records that it is P1. The object
type/size/material is from `session.md` notes.

Generated tables: `results/20261201_object_probe/<session>/blocks.csv`,
`cycles.csv`, and the combined `all_sessions/`.

## 1. Integrity

All four sessions:

- 900 s requested, 900.0–900.1 s captured;
- ~90 000 CSI rows, 100.0–100.4 Hz;
- **0 malformed rows**;
- `first_seq = 0`, `last_seq = rows − 1` → **0 sequence gaps**;
- channel 6, HT, MCS 7, SGI 1, rate 11, noise floor −96 dBm;
- `manifest.sha256` verifies.

The alternating schedule is `object_in_zone` first, `empty_room` second; the
analysis pairs the empty and object block in each cycle regardless of order.

## 2. Within-session result: strong and consistent

Every session shows a **5/5 same-sign** object effect, and the paired t is
significant at p ≤ 0.022 in all four. This is not a marginal result: the
within-session contrast is clean.

| session | empty gain | empty spread | object gain | empty RSSI | object RSSI |
|---|---|---|---|---|---|
| 1802 | 23.02 dB | 0.78 dB | 21.45 dB | −37.28 | −39.07 |
| 1829 | 20.82 dB | 0.56 dB | 21.45 dB | −37.44 | −37.10 |
| 1901 | 17.54 dB | 1.30 dB | 23.15 dB | −45.61 | −40.11 |
| 2002 | 14.09 dB | 0.73 dB | 21.40 dB | −45.33 | −38.51 |

The empty blocks are stable **inside** each session (spread ≤ 1.3 dB), so the
paired contrast is valid.

## 3. The effect is not a simple attenuation

The sign and size depend on object and position:

- wooden chair at **80 cm**: **−1.57 dB** — shadowing/absorption;
- paper bag at **80 cm**: **+0.63 dB** — small, low-loss dielectric;
- metal bottle on a chair at **80 cm**: **+5.61 dB** — metal reflector;
- same wooden chair at **120 cm**: **+7.31 dB** — reflector / coupling change.

The chair at 80 cm lowers the gain; the same chair at 120 cm raises it. This is
consistent with near-field loading at 80 cm versus a reflection/coupling change
farther out. It also means a **signed gain threshold is not a portable
detector**.

## 4. The cross-session baseline shift is the main limitation

The empty gain moves from **23.0 → 20.8 → 17.5 → 14.1 dB** across the evening,
and the empty RSSI from **−37.3 → −45.6 dB**. That is an **~9 dB shift between
sessions**, much larger than any within-session empty spread.

The object-block gain is much more stable: **21.45, 21.45, 23.15, 21.40 dB**.
Three different object/position combinations (chair at 80, bag at 80, chair at
120) land at ~21.4 dB, while the empty baseline moves. The metal bottle is the
outlier at 23.15 dB. A plausible reading is that the object re-tunes the
near-field coupling to a preferred state, while the empty baseline drifted; but
the experiment cannot separate that from a rig/room change.

The cause of the shift is **not logged**. Candidates: the object was left
somewhere in the room during the empty blocks, the node/cable was bumped, the
AP changed state, or the operator's position changed. None of the radio fields
(rate, MCS, bandwidth, SGI, channel, noise) changed.

## 5. Shape vs gain

| session | empty-empty corr | object-object corr | across corr | paired ratio residual sd | gain-norm variability AUC |
|---|---|---|---|---|---|
| 1802 chair 80 | 0.776 | 0.938 | **0.347** | 0.63 dB | 1.000 |
| 1829 bag 80 | 0.957 | 0.954 | 0.947 | 0.36 dB | 0.320 |
| 1901 metal 80 | 0.871 | 0.874 | **0.552** | 0.97 dB | 0.280 |
| 2002 chair 120 | **0.274** | 0.860 | 0.190 | 1.39 dB | 0.200 |

- The **chair at 80** and the **metal bottle at 80** change the subcarrier
  shape, not just the level (across correlations 0.347 and 0.552).
- The **paper bag** is almost purely a gain change (across 0.947); the bag is a
  weak, low-loss object.
- The **chair at 120** has a large gain change but its **empty baseline is not
  shape-stable** (empty-empty 0.274, pairwise correlations as low as −0.50).
  Treat the 120 cm result as **provisional** and baseline-confounded.
- The gain-normalised variability AUC is directional; the 1802 value of 1.000
  is a perfect separation, while the others are 0.18–0.30 away from chance.
  The object blocks are not uniformly more or less variable.

## 6. What L2 can and cannot claim

**Supported — L2a, object placement/removal detection.** Within one continuous
recording, an object placed at P1n (80 cm) or P1 (120 cm) is distinguishable
from a fresh empty baseline: 4/4 sessions, 5/5 cycles each, p ≤ 0.022. The
effect is 0.6–7.3 dB and can be structural or gain-only, depending on the
object.

**Not yet supported — L2b, rearrangement detection.** The experiment contrasts
object vs empty, not object-at-A vs object-at-B. A true rearrangement claim
needs the same object at two positions, with the detector distinguishing the
two object states. The 120 cm chair result is not a rearrangement test, and its
empty baseline is unstable.

**Not portable as an absolute threshold.** The empty baseline moves ~9 dB
between sessions and the chair flips sign between 80 and 120 cm. A usable
detector must be **relative to a recent empty baseline** and should use
`|Δgain|` or a shape distance, not a fixed dB threshold.

**Not person-specific.** The wooden chair at 80 cm (−1.57 dB) is comparable to
the stationary person at 80 cm from C1 (−1.19 dB). The near-field detector sees
a large object, not a human. That is the central interpretation: **L2 is
environmental-change detection**, and L1 motion is the person-specific channel.

## 7. Evaluation

The data are good enough to freeze **L2a**. The within-session evidence is
strong and internally consistent; the integrity is clean; the object matrix
covers a lossy dielectric (chair), a low-loss dielectric (bag), a metal object,
and a second distance. The honest headline is:

> A single ESP32-S3 detects an object placed on the AP–ESP link within a
> session, but the absolute gain is not portable across sessions: the empty
> baseline moved by ~9 dB and the sign depends on object position. The detector
> is not person-specific; a chair at 80 cm produces the same near-field
> signature as a stationary person.

That is a publishable qualified positive, not a failure. The cross-session
shift is the boundary condition the thesis should report.

## 8. Next steps

If the data are frozen now:

1. Word L2 as **object placement/removal detection** (L2a), not rearrangement.
2. Report the **~9 dB cross-session baseline shift** as the main limitation.
3. Report the chair/person equivalence as the **not-person-specific** result.
4. L1 motion is now measured (2026-12-02); see
   `results/20261202_l1_motion/ANALYSIS.md`. It is a separate, person-specific
   result, not a replacement for the L2 object claim.

If one more capture is possible before the freeze:

1. **A↔B rearrangement test:** same object at P1n vs P1, 5 cycles × 90 s,
   20 s guard. This directly supports the "rearrangement" wording.
2. **Stable-baseline repeat:** empty baseline before and after each object run;
   verify the empty gain returns to the same value; record where the object is
   during empty blocks (out of the room, not just outside the zone).
3. **Optional second L1 session** at P1n or with a standardised walk-through.
   The P1 shuttle is already measured (2026-12-02), so L1 is supported.

For the standalone/TinyML chapter, L2 does **not** need a learned model: a
relative gain/shape threshold is enough. The hard part is the baseline
calibration, not the classifier. The TinyML case remains L1 motion.

## 9. Reproduce

```bash
python3 tools/probe_alt.py data/20261201_1802_alternating_A
python3 tools/probe_alt.py data/20261201_1829_alternating_A
python3 tools/probe_alt.py data/20261201_1901_alternating_A
python3 tools/probe_alt.py data/20261201_2002_alternating_A

python3 tools/report_limits.py --out results/20261201_object_probe/20261201_1802_alternating_A data/20261201_1802_alternating_A
python3 tools/report_limits.py --out results/20261201_object_probe/20261201_1829_alternating_A data/20261201_1829_alternating_A
python3 tools/report_limits.py --out results/20261201_object_probe/20261201_1901_alternating_A data/20261201_1901_alternating_A
python3 tools/report_limits.py --out results/20261201_object_probe/20261201_2002_alternating_A data/20261201_2002_alternating_A
```

The combined `all_sessions/` tables are useful for plotting, but do **not**
read the 20-cycle aggregate as a single effect: four different objects/positions
and a 9 dB baseline shift are pooled there.
