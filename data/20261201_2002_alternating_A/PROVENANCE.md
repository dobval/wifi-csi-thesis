# Provenance note — subject/object position

Added 2026-12-01, after the object analysis (metadata only; `csi.csv`
untouched).

This run placed the **same 88 cm symmetrical wooden chair** at **P1, 120 cm from
the node** — not at P1n. The `Subject position` field says "P1n (120 cm from the
node)" because the operator reused the near-field position string; the numeric
distance field is correct at **120 cm**, and 120 cm is P1 by the layout
definition. `docs/layout.md` defines P1 as ~120 cm and P1n as 80 cm.

The 260 cm in the header is the **node↔AP link**, not the node↔object distance.

This session also has an unstable empty baseline (empty-block shape correlations
from −0.50 to +0.82; see
`results/20261201_object_probe/ANALYSIS.md`). Treat its 120 cm result as
**provisional** until a stable-baseline repeat is available.
