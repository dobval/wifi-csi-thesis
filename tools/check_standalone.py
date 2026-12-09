#!/usr/bin/env python3
"""Validate a standalone SD-card capture.

    python3 tools/check_standalone.py /path/to/copied/sdcard [--tag 1700000000]

Checks the raw record count and sequence continuity, the 1 Hz feature rows
(finite values, expected count) and the clock rows. Exits non-zero if the raw
sequence has gaps or a feature row is non-finite.
"""
from __future__ import annotations

import argparse
import csv
import glob
import math
import os
import struct
import sys

from parse_standalone import record_fmt


def pick(pattern: str, tag: str | None) -> str | None:
    matches = sorted(glob.glob(pattern))
    if tag:
        matches = [m for m in matches if tag in os.path.basename(m)]
    return matches[-1] if matches else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--tag", default=None,
                    help="file tag to select when several captures are present")
    args = ap.parse_args()

    raw = pick(os.path.join(args.dir, "csi_*.bin"), args.tag)
    feat = pick(os.path.join(args.dir, "feat_*.csv"), args.tag)
    clock = pick(os.path.join(args.dir, "clock_*.csv"), args.tag)
    meta = pick(os.path.join(args.dir, "meta_*.txt"), args.tag)
    if not raw:
        sys.exit(f"no csi_*.bin in {args.dir}")
    print(f"raw   : {raw}")
    if feat:
        print(f"feat  : {feat}")
    if clock:
        print(f"clock : {clock}")
    if meta:
        print(f"meta  : {meta}")

    rec = record_fmt()
    n = 0
    gaps = 0
    first_seq = last_seq = None
    first_ts = last_ts = None
    size = os.path.getsize(raw)
    if size % rec.size:
        print(f"WARNING: raw size {size} is not a multiple of {rec.size}")
    with open(raw, "rb") as f:
        while True:
            b = f.read(rec.size)
            if len(b) != rec.size:
                break
            seq, ts = struct.unpack_from("<II", b)
            if first_seq is None:
                first_seq = seq
                first_ts = ts
            elif seq != last_seq + 1:
                gaps += 1
            last_seq = seq
            last_ts = ts
            n += 1

    print(f"raw records : {n:,}  ({size/1e6:.1f} MB, {rec.size} B each)")
    if n:
        span = (last_ts - first_ts) / 1e6 if last_ts >= first_ts else (2**32 - first_ts + last_ts) / 1e6
        print(f"seq         : {first_seq}..{last_seq}  gaps={gaps}")
        print(f"board span  : {span:.1f} s  mean rate {n/span if span else 0:.1f} Hz")

    ok = gaps == 0
    if feat:
        with open(feat, newline="") as f:
            rows = list(csv.reader(f))
        if not rows:
            print("feat rows   : 0")
            ok = False
        else:
            header, data = rows[0], rows[1:]
            bad = 0
            for r in data:
                for v in r:
                    try:
                        if not math.isfinite(float(v)):
                            bad += 1
                            break
                    except ValueError:
                        pass
            print(f"feat rows   : {len(data):,}  cols={len(header)}  non-finite rows={bad}")
            ok = ok and bad == 0
    if clock:
        with open(clock, newline="") as f:
            print(f"clock rows  : {sum(1 for _ in f) - 1:,}")
    if meta:
        print("meta:")
        for line in open(meta):
            print("  " + line.rstrip())
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
