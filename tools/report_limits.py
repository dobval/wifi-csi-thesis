#!/usr/bin/env python3
"""Generate the per-block and per-cycle detection-limit tables.

    python3 tools/report_limits.py --out results/<dir> \
        data/<session> [data/<session> ...]

Only alternating captures with a schedule.csv are accepted. The valid
subcarriers are masked (52 of 64); see csi_common.py. The output is two CSVs:

  blocks.csv  one row per block: mean |H|, mean RSSI, temporal sd, gain-
              normalised sd, and the block-mean shape vector summary
  cycles.csv  one row per A/B pair: the paired dB change and the subcarrier
              spread of that change (0 dB = frequency-flat)

The console summary is deliberately descriptive, not a significance claim.
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
from math import comb

import numpy as np

import csi_common as cc


def sign_test(d: np.ndarray) -> tuple[int, int, float]:
    n = len(d)
    k = int((d > 0).sum())
    kk = min(k, n - k)
    p = 2 * sum(comb(n, i) for i in range(kk + 1)) / 2 ** n
    return max(k, n - k), n, p


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("sessions", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--guard", type=float, default=None,
                    help="override the schedule guard (default: schedule value)")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    block_rows, cycle_rows = [], []
    all_deltas = []
    for session in args.sessions:
        name = os.path.basename(session.rstrip("/"))
        amp, rssi, t = cc.load_session(session)
        sched = list(csv.DictReader(open(os.path.join(session, "schedule.csv"),
                                         newline="")))
        blocks = []
        for b in sched:
            g = float(b["guard_s"]) if args.guard is None else args.guard
            m = (t >= float(b["t_start_s"]) + g) & (t < float(b["t_end_s"]) - g)
            if m.sum() < 100:
                continue
            mu = amp[m].mean(0)
            sd = amp[m].std(0)
            shape = mu / (mu.mean() + 1e-9)
            row = {
                "session": name,
                "block": int(b["block"]),
                "condition": b["condition"],
                "n": int(m.sum()),
                "mean_amp": float(mu.mean()),
                "mean_amp_db": float(20 * np.log10(mu.mean())),
                "rssi": float(rssi[m].mean()),
                "amp_sd": float(sd.mean()),
                "gain_norm_sd": float((sd / (mu + 1e-9)).mean()),
                "shape_sd": float(shape.std()),
            }
            block_rows.append(row)
            blocks.append((row, shape))

        by_block = {r["block"]: (r, s) for r, s in blocks}
        for c in range(1, max((r["block"] for r, _ in blocks), default=0) // 2 + 1):
            if 2 * c - 1 not in by_block or 2 * c not in by_block:
                continue
            (r1, s1), (r2, s2) = by_block[2 * c - 1], by_block[2 * c]
            # Either condition may be first; a is always empty, b is the other.
            if r1["condition"] == "empty_room" and r2["condition"] != "empty_room":
                e, se_, p, sp = r1, s1, r2, s2
            elif r2["condition"] == "empty_room" and r1["condition"] != "empty_room":
                e, se_, p, sp = r2, s2, r1, s1
            else:
                continue
            ratio = 20 * np.log10((sp + 1e-9) / (se_ + 1e-9))
            ratio -= ratio.mean()
            delta = p["mean_amp"] - e["mean_amp"]
            delta_db = 20 * np.log10(p["mean_amp"] / e["mean_amp"])
            all_deltas.append(delta_db)
            cycle_rows.append({
                "session": name,
                "cycle": c,
                "a_block": e["block"],
                "b_block": p["block"],
                "a_condition": e["condition"],
                "b_condition": p["condition"],
                "a_amp": e["mean_amp"],
                "b_amp": p["mean_amp"],
                "delta_amp": float(delta),
                "delta_db": float(delta_db),
                "ratio_resid_sd_db": float(ratio.std()),
            })

        if cycle_rows:
            d = np.array([r["delta_db"] for r in cycle_rows
                          if r["session"] == name])
            print(f"\n{name}")
            print(f"  cycles {len(d)}  mean {d.mean():+.2f} dB  sd {d.std(ddof=1):.2f}  "
                  f"range {d.min():+.2f}..{d.max():+.2f} dB")
            k, n, pval = sign_test(d)
            print(f"  sign {k}/{n}  two-sided p={pval:.4f}")

    if all_deltas:
        d = np.array(all_deltas)
        print(f"\nALL SESSIONS")
        print(f"  cycles {len(d)}  mean {d.mean():+.2f} dB  sd {d.std(ddof=1):.2f}  "
              f"range {d.min():+.2f}..{d.max():+.2f} dB")
        k, n, pval = sign_test(d)
        print(f"  sign {k}/{n}  two-sided p={pval:.4f}")

    for fname, rows in (("blocks.csv", block_rows), ("cycles.csv", cycle_rows)):
        path = os.path.join(args.out, fname)
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()),
                               lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
