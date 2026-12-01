## 1. Mission and claim ladder

**Revision note (2026-12-01).** The earlier L3 (stationary human vs empty room) is
now **Control C1**, not a claim rung. The earlier L2 (breathing) is dropped. The
ladder is now two rungs: human motion (L1) and furniture/object rearrangement
(L2). The ESP32-S3 is a station, not a second access point; the link is the
**AP–ESP link**, not "between two APs".

**Mission.** Determine what a single ESP32-S3 — no second inference node — can and
cannot infer about its environment from Wi-Fi Channel State Information (CSI)
obtained in router-ping mode against a stock home router. The two questions are
human motion and object rearrangement. The headline questions are:

> **RQ-L1: Can a single ESP32-S3 detect human motion in the room?**
>
> **RQ-L2: Can a single ESP32-S3 detect a furniture rearrangement — an object
> placed or moved — on the AP–ESP link?**

The work is a ladder of two claims plus one control. Each rung is a standalone
deliverable; failure at the higher rung erases nothing below it.

| Rung | Claim | Evidence status (memo) | Role in thesis |
|---|---|---|---|
| L1 | Detect human motion (walk-through) in the room | Mature in the literature; esp-csi ships a motion/presence demo | Primary positive deliverable; person-specific |
| L2 | Detect an object placed on the AP–ESP link | **Within-session detection positive** in 4/4 object sessions (5/5 cycles each, p ≤ 0.022; 0.6–7.3 dB). The empty baseline shifts ~9 dB between sessions, so an absolute threshold is not portable. Rearrangement (object A vs object B) is not yet tested | Thesis centerpiece: environmental change detection, not person-specific |

**Control C1 — stationary person vs empty room.** With the node 260 cm from the
AP and both antennas at 88 cm, a stationary person at **120 cm from the node**
(P1) perturbs the link by ~1 dB, below the link's own 2.2 dB/10 min drift. At
**80 cm from the node** (P1n) the same person produces a sign-stable ~1.1 dB
shadow: 10/10 cycles negative across two days, sign p = 0.002. C1 is **not** a
claim rung. It establishes (a) the near-field sensitivity and (b) that the
detector is not obviously person-specific.

**L2 result (2026-12-01).** Four object sessions at P1n/P1: wooden chair 80 cm
−1.57 dB, paper bag 80 cm +0.63 dB, metal bottle 80 cm +5.61 dB, same chair
120 cm +7.31 dB; 5/5 cycles each, p ≤ 0.022. The empty baseline moved ~9 dB
across the evening, so L2a is a **within-session** object-placement detection;
absolute thresholds are not portable. The chair at 80 cm is comparable to C1 at
80 cm, which is the not-person-specific result. A true rearrangement test
(object A vs object B) is still needed for the "rearrangement" wording.

**Worst case, by design.** If L2 comes back negative, the thesis still holds:
L1 lands as a positive result, C1 characterises the near-field detector, and L2
becomes a rigorous boundary analysis (at what object size, material, distance and
duration does the signal appear or vanish). If L2 is positive, the thesis has an
environmental-change detector and a clear explanation of why it is not a
person-specific presence detector. Either outcome is publishable, and the
2025 final approval of IEEE 802.11bf makes "what can commodity hardware actually
do?" timely.

**Scope note.** The old L3 label is retired. Historical files whose names contain
`l3` (e.g. `results/20261125_l3_probe/`, `tools/probe_l3.py`) are kept for the
record and should be read as "former L3, now Control C1". The object experiments
use the label `object_in_zone`; the object type, size, material and orientation
go in `session.md` notes, never in the label.

---
