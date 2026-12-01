# Provenance note — subject position

Added 2026-11-28, after the analysis (metadata only; `csi.csv` untouched).

This run used the **near-field position P1n**, **80 cm from the node** on the
node–AP line (the node–AP distance is still 260 cm). The subject stood there.

The auto-generated `session.md` and `cues.txt` say "P1 (marked mid-point of the
AP-node line)" because the capture template at the time described the 260 cm
geometry. That text is stale for this run. See `docs/layout.md`, "P1 and P1n are
different conditions".

Evidence and limits:

- The operator's run log and the analysis note in
  `results/20261126_alternating_probe/ANALYSIS.md` record P1 moved to ~80 cm.
- The distance was **not** entered as a machine-readable field at capture time;
  it is operator-reported, not measured by the script. Treat it as 80 cm with
  the same ±few cm placement tolerance as any floor mark.
- The 260 cm figure in the header is node → AP, not node → subject.
