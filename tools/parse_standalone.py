#!/usr/bin/env python3
"""Convert a standalone `csi_<epoch>.bin` file to the PC capture CSV format.

    python3 tools/parse_standalone.py data/standalone/csi_1700000000.bin \
        --out data/standalone/csi.csv

The binary layout is the packed `csi_record_t` in
`firmware/standalone/main/standalone_main.c` (286 bytes). The output has the
same 25 columns as `csi.csv`, so `probe_alt.py` / `probe_motion.py` can read it.
`ampdu_cnt` is not stored and is written as 0; `rx_format` is reserved (0).
"""
from __future__ import annotations

import argparse
import csv
import os
import struct
import sys


def record_fmt() -> struct.Struct:
    fmt = "<IIb" + "B" * 10 + "b" + "B" * 3 + "H" + "B" + "H" + "B" * 2 + "h" * 128
    s = struct.Struct(fmt)
    if s.size != 286:
        sys.exit(f"internal error: record size {s.size}, expected 286")
    return s


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("binary")
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    rec = record_fmt()
    rows = []
    with open(args.binary, "rb") as f:
        while True:
            b = f.read(rec.size)
            if not b:
                break
            if len(b) != rec.size:
                print(f"warning: trailing {len(b)} bytes ignored", file=sys.stderr)
                break
            (seq, ts, rssi, rate, sig_mode, mcs, cwb, smoothing, not_sounding,
             aggregation, stbc, fec, sgi, noise, channel, sec_ch, ant, sig_len,
             rx_format, length, first_invalid, reserved, *iq) = rec.unpack(b)
            rows.append([
                "CSI_DATA", seq, "ap_1", rssi, rate, sig_mode, mcs, cwb,
                smoothing, not_sounding, aggregation, stbc, fec, sgi, noise,
                0, channel, sec_ch, ts, ant, sig_len, rx_format, length,
                first_invalid,
                "[" + ",".join(str(v) for v in iq) + "]",
            ])
            if args.limit and len(rows) >= args.limit:
                break

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerows(rows)
    print(f"wrote {args.out} ({len(rows)} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
