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
| L1 | Detect human motion in the room | **Detected** in the 2026-12-02 1200 s session (10/10 cycles, p < 1e−5 on gain-normalised temporal sd and 0.1–5 Hz band power; mean gain weak) and repeated untethered on the final powerbank rig (2026-12-16, 5/5 cycles, 0 gaps). Protocol: back-and-forth traverse at ~10 s per pass from the near-field mark to the far room edge, not a standardised steady walk-through (endpoint P1 120 cm in 2026-12-02; P1n 80 cm in 2026-12-16) | Primary positive deliverable; person-specific |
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

**L1 result (2026-12-02).** One 1200 s capture, 10 cycles. Motion vs empty is
10/10 on gain-normalised temporal sd (+0.042, t = 16.47), 0.5–5 Hz band power
(+0.043, t = 11.04), and 0.1–0.5 Hz band power (+0.065, t = 15.04), all
p < 1e−5. Mean gain is weak (−0.155 dB, 9/10). A 10 s sliding window is enough
for perfect separation; 2 s is not. The protocol is a back-and-forth traverse
at ~10 s per pass from the near-field mark to the far room edge, not a
standardised steady walk-through; the 2026-12-02 near-field endpoint was P1
(120 cm) and the far endpoint was the room corner. A standardised steady
walk-through is optional.

**L1 standalone repeat (2026-12-16).** A complete 5-cycle untethered run on the
final powerbank rig (10 blocks, 0 sequence gaps, 100.1 Hz) used the same
traverse class from P1n (80 cm) to the other room edge at ~10 s per pass.
Motion vs empty is 5/5 on nsd (+0.103, t = 19.98, p = 3.7e−5), 0.5–5 Hz band
power (+0.118, t = 33.60, p < 1e−5), and 0.1–0.5 Hz band power (+0.090,
t = 17.00, p = 7.0e−5); mean gain is flat (−0.014 dB, n.s.). The P1/P1n
endpoint difference is geometry, not a different methodology. Full note:
`results/20261216_standalone_l1_powerbank/ANALYSIS.md`.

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
