#!/usr/bin/env python3
"""Shared CSI loading and subcarrier layout.

The ESP32-S3 HT20 CSI buffer has 64 complex slots, but only 52 carry a
subcarrier. Slots 0 and 27..37 are always zero on this firmware/rig; they are
the DC and guard/null subcarriers. Including them in a feature dilutes every
mean, biases a per-frame linear phase fit, and -- because the zeros are
identical in every block -- makes subcarrier-profile correlations look far
higher than they really are.

Every analysis tool must mask them. `VALID_SUBCARRIERS` is the observed valid
set; `check_layout()` can be used to re-verify it on a new firmware.
"""
from __future__ import annotations

import csv
import os
import sys

import numpy as np

# 52 usable subcarriers of the 64 reported slots.
VALID_SUBCARRIERS = np.r_[1:27, 38:64]
N_SUBCARRIERS = len(VALID_SUBCARRIERS)
ZERO_SLOTS = np.setdiff1d(np.arange(64), VALID_SUBCARRIERS)

BANDS = 8


def band_slices(n: int = N_SUBCARRIERS, bands: int = BANDS):
    """Split the valid-subcarrier axis into `bands` contiguous groups.

    Use this instead of `.reshape(bands, -1)`: 52 is not divisible by 8, and a
    reshape silently changes the group sizes or fails.
    """
    return tuple(np.array_split(np.arange(n), bands))


def load_session(session: str, phase: bool = False):
    """Load one capture folder.

    Returns (amp[n,52], rssi[n], t_s[n]) or, with `phase=True`,
    (amp, phase[n,52], rssi, t_s). `t_s` is the board clock unwrapped across
    its 32-bit microsecond rollover, in seconds from the first CSI row.
    Rows with a truncated CSI array (the capture seam) are dropped.
    """
    amp, ph, rssi, ts = [], [], [], []
    path = os.path.join(session, "csi.csv")
    with open(path, newline="") as f:
        for row in csv.reader(f):
            if len(row) != 25 or row[0] != "CSI_DATA":
                continue
            try:
                v = [int(t) for t in row[24].strip().strip('"[]').split(",")]
            except ValueError:
                continue
            if len(v) != 128:
                continue
            im = np.asarray(v[0::2], float)[VALID_SUBCARRIERS]
            re = np.asarray(v[1::2], float)[VALID_SUBCARRIERS]
            amp.append(np.hypot(im, re))
            if phase:
                ph.append(np.arctan2(im, re))
            rssi.append(float(row[3]))
            ts.append(int(row[18]))

    if not ts:
        sys.exit(f"{path}: no CSI rows")
    amp = np.asarray(amp)
    rssi = np.asarray(rssi)
    ts = np.asarray(ts, dtype=np.int64)
    d = np.diff(ts)
    wraps = np.concatenate([[0], np.cumsum(d < 0)]).astype(np.int64)
    t_s = (ts + wraps * 2 ** 32 - ts[0]) / 1e6
    if phase:
        return amp, np.asarray(ph), rssi, t_s
    return amp, rssi, t_s


def check_layout(session: str) -> None:
    """Print which slots are permanently zero, to detect a firmware change."""
    im, re = [], []
    with open(os.path.join(session, "csi.csv"), newline="") as f:
        for row in csv.reader(f):
            if len(row) != 25 or row[0] != "CSI_DATA":
                continue
            try:
                v = [int(t) for t in row[24].strip().strip('"[]').split(",")]
            except ValueError:
                continue
            if len(v) != 128:
                continue
            im.append(v[0::2])
            re.append(v[1::2])
    im, re = np.asarray(im), np.asarray(re)
    zero = [j for j in range(64)
            if ((im[:, j] == 0) & (re[:, j] == 0)).mean() > 0.99]
    expected = [int(v) for v in ZERO_SLOTS]
    print(f"{session}: zero slots {zero}")
    print(f"  expected {expected}; "
          f"{'OK' if zero == expected else 'LAYOUT CHANGED'}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python3 tools/csi_common.py data/<session> [...]")
    for s in sys.argv[1:]:
        check_layout(s)
