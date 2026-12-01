# Provenance note — subject position

Added 2026-11-29, after the distance-label correction (metadata only; `csi.csv`
untouched).

This run used **P1, ~120 cm from the node** (operator measurement), on the
**260 cm node↔AP link**. The subject stood there.

The auto-generated `session.md` and `cues.txt` say "P1 (marked mid-point of the
AP-node line)" because the capture template at the time described P1 as the
geometric mid-point. The geometric mid-point of the 260 cm link is 130 cm; the
tested mark is **120 cm from the node**, 10 cm short of the geometric centre.
That is within the 20 cm placement tolerance and does not change the Fresnel
argument, but the tested condition is 120 cm, not 130 cm.

The 260 cm figure in the header is **node → AP**, not node → subject. See
`docs/layout.md`, "P1 and P1n are different conditions".
