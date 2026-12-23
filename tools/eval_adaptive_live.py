#!/usr/bin/env python3
"""Offline check of the experimental adaptive live score on captured sessions.

Reads each session's 1 Hz `feat.csv` + `schedule.csv` and simulates the exact
browser-side rule in `tools/radar_live.html`:
  - calibrate on the first 5 s of nsd,
  - score the trailing 10 s mean nsd against that baseline,
  - p = sigmoid((z - 1.5) / 0.8), threshold 0.5,
  - slowly adapt the baseline while confidently quiet (p < 0.2, alpha 0.02).

Usage:
    python3 tools/eval_adaptive_live.py data/20261217_1526_alternating_A [more ...]

The guard excludes 10 s inside each block edge. This checks only the
labelled rig recordings; it is not a cross-room validation.
"""
import csv
import math
import os
import sys
from collections import deque

CAL_FRAMES = 5
NSD_WINDOW = 10
Z_THRESH = 1.5
Z_SCALE = 0.8
SD_FLOOR = 0.08
ADAPT_ALPHA = 0.02
GUARD_S = 10.0


def evaluate(session_dir):
    rows = list(csv.DictReader(open(os.path.join(session_dir, "feat.csv"), newline="")))
    blocks = list(csv.DictReader(open(os.path.join(session_dir, "schedule.csv"), newline="")))
    ts = [float(r["board_us"]) / 1e6 for r in rows]
    vals = [float(r["nsd"]) for r in rows]
    if len(vals) < CAL_FRAMES:
        return None

    cal = vals[:CAL_FRAMES]
    base = sum(cal) / len(cal)
    rms = math.sqrt(sum((v - base) ** 2 for v in cal) / len(cal))
    sd = max(rms, SD_FLOOR * abs(base), 0.02)

    win = deque(maxlen=NSD_WINDOW)
    scored = []
    for t, v in zip(ts, vals):
        win.append(v)
        rm = sum(win) / len(win)
        z = (rm - base) / sd
        p = 1.0 / (1.0 + math.exp(-(z - Z_THRESH) / Z_SCALE))
        if p < 0.2:
            old = base
            base = (1 - ADAPT_ALPHA) * base + ADAPT_ALPHA * rm
            var = (1 - ADAPT_ALPHA) * sd * sd + ADAPT_ALPHA * (rm - old) ** 2
            sd = max(math.sqrt(var), SD_FLOOR * abs(base), 0.02)
        scored.append((t, p >= 0.5))

    tot = ok = fp = fn = 0
    for b in blocks:
        start = float(b["start_us"]) / 1e6
        end = float(b["end_us"]) / 1e6
        moving = b["condition"].endswith("moving")
        for t, pred in scored:
            if start + GUARD_S <= t <= end - GUARD_S:
                tot += 1
                ok += pred == moving
                fp += pred and not moving
                fn += (not pred) and moving
    if not tot:
        return None
    return {
        "session": os.path.basename(session_dir.rstrip("/")),
        "guarded": tot,
        "accuracy": 100.0 * ok / tot,
        "fp": fp,
        "fn": fn,
    }


def main(argv):
    paths = argv[1:] or [
        "data/20261217_1526_alternating_A",
        "data/20261216_1425_alternating_A",
    ]
    for path in paths:
        res = evaluate(path)
        if not res:
            print(f"{path}: no labelled guarded frames")
            continue
        print(f"{res['session']}: {res['accuracy']:.2f}% "
              f"({res['guarded'] - res['fp'] - res['fn']}/{res['guarded']}), "
              f"FP={res['fp']} FN={res['fn']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
