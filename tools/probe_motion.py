#!/usr/bin/env python3
"""Analyse one motion alternating capture (L1).

    python3 tools/probe_motion.py data/<session> [--out results/<dir>]

The L1 contrast is `empty_room` vs `person_in_zone_moving` (or any non-empty
motion label). Mean gain is a weak feature: a moving person can raise or lower
the average level. The useful L1 features are dynamic:

  nsd        gain-normalised temporal sd, median over the 52 valid subcarriers
  bp_motion  0.5-5 Hz band RMS / mean amplitude (gait, arm/body motion)
  bp_slow    0.1-0.5 Hz band RMS / mean amplitude (room-scale shuttle, sway)

The analysis pairs the empty and moving block in each cycle regardless of
schedule order, so the sign always means "motion - empty". A paired t and a
sign test are reported; the block-level permutation null is not used because it
saturates with few blocks.
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
from math import comb, gamma, pi, sqrt

import numpy as np

import csi_common as cc


def t_p(t: float, df: int) -> float:
    c = gamma((df + 1) / 2) / (sqrt(df * pi) * gamma(df / 2))
    x = np.linspace(abs(t), abs(t) + 50, 200001)
    y = c * (1 + x * x / df) ** (-(df + 1) / 2)
    return 2 * float(np.trapezoid(y, x))


def band_rms(x: np.ndarray, fs: float, lo: float, hi: float) -> float:
    n = len(x)
    t = np.arange(n, dtype=float)
    x = x - np.polyval(np.polyfit(t, x, 1), t)
    f = np.fft.rfftfreq(n, 1 / fs)
    X = np.fft.rfft(x)
    X[(f < lo) | (f > hi)] = 0
    return float(np.fft.irfft(X, n).std())


def block_features(amp: np.ndarray, rssi: np.ndarray, m: np.ndarray,
                   fs: float, band_motion, band_slow) -> dict:
    mu = amp[m].mean(0)
    sd = amp[m].std(0)
    nsd = float((sd / (mu + 1e-9)).mean())
    bp_motion = float(np.median([
        band_rms(amp[m, j], fs, *band_motion) / (mu[j] + 1e-9)
        for j in range(amp.shape[1])
    ]))
    bp_slow = float(np.median([
        band_rms(amp[m, j], fs, *band_slow) / (mu[j] + 1e-9)
        for j in range(amp.shape[1])
    ]))
    return {
        "n": int(m.sum()),
        "gain": float(mu.mean()),
        "gain_db": float(20 * np.log10(mu.mean())),
        "rssi": float(rssi[m].mean()),
        "nsd": nsd,
        "bp_motion": bp_motion,
        "bp_slow": bp_slow,
    }


def paired_stats(delta: np.ndarray) -> dict:
    n = len(delta)
    mean = float(delta.mean())
    sd = float(delta.std(ddof=1))
    se = sd / sqrt(n) if n > 1 else float("nan")
    t = mean / se if se and np.isfinite(se) and se > 0 else float("nan")
    p = t_p(t, n - 1) if np.isfinite(t) else float("nan")
    k = int((delta > 0).sum())
    kk = min(k, n - k)
    p_sign = 2 * sum(comb(n, i) for i in range(kk + 1)) / 2 ** n
    return {"n": n, "mean": mean, "sd": sd, "se": se, "t": t, "p": p,
            "same_sign": max(k, n - k), "p_sign": p_sign}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("session")
    ap.add_argument("--out", default=None,
                    help="directory for blocks.csv / cycles.csv")
    ap.add_argument("--fs", type=float, default=100.0)
    ap.add_argument("--band-motion", nargs=2, type=float, default=(0.5, 5.0))
    ap.add_argument("--band-slow", nargs=2, type=float, default=(0.1, 0.5))
    ap.add_argument("--guard", type=float, default=None)
    args = ap.parse_args()

    amp, rssi, t = cc.load_session(args.session)
    sched = list(csv.DictReader(open(os.path.join(args.session, "schedule.csv"),
                                     newline="")))
    fs = args.fs
    rows = []
    print(f"fs~{fs:.0f} Hz   motion band {args.band_motion[0]}–{args.band_motion[1]} Hz"
          f"   slow band {args.band_slow[0]}–{args.band_slow[1]} Hz\n")
    print(f"{'blk':>3} {'condition':<24} {'n':>5} {'gain':>8} {'rssi':>7} "
          f"{'nsd':>7} {'bp_motion':>9} {'bp_slow':>8}")
    for b in sched:
        g = float(b["guard_s"]) if args.guard is None else args.guard
        m = (t >= float(b["t_start_s"]) + g) & (t < float(b["t_end_s"]) - g)
        if m.sum() < 100:
            continue
        f = block_features(amp, rssi, m, fs, args.band_motion, args.band_slow)
        row = {"session": os.path.basename(args.session.rstrip("/")),
               "block": int(b["block"]), "condition": b["condition"], **f}
        rows.append(row)
        print(f"{row['block']:3d} {row['condition']:<24} {row['n']:5d} "
              f"{row['gain']:8.3f} {row['rssi']:7.2f} {row['nsd']:7.3f} "
              f"{row['bp_motion']:9.3f} {row['bp_slow']:8.3f}")

    by_block = {r["block"]: r for r in rows}
    cycles = []
    for c in range(1, max((r["block"] for r in rows), default=0) // 2 + 1):
        if 2 * c - 1 not in by_block or 2 * c not in by_block:
            continue
        r1, r2 = by_block[2 * c - 1], by_block[2 * c]
        if r1["condition"] == "empty_room" and r2["condition"] != "empty_room":
            e, p = r1, r2
        elif r2["condition"] == "empty_room" and r1["condition"] != "empty_room":
            e, p = r2, r1
        else:
            continue
        cycles.append({
            "session": e["session"], "cycle": c,
            "a_block": e["block"], "b_block": p["block"],
            "a_condition": e["condition"], "b_condition": p["condition"],
            "empty_nsd": e["nsd"], "motion_nsd": p["nsd"],
            "delta_nsd": p["nsd"] - e["nsd"],
            "empty_bp_motion": e["bp_motion"],
            "motion_bp_motion": p["bp_motion"],
            "delta_bp_motion": p["bp_motion"] - e["bp_motion"],
            "empty_bp_slow": e["bp_slow"], "motion_bp_slow": p["bp_slow"],
            "delta_bp_slow": p["bp_slow"] - e["bp_slow"],
            "delta_gain_db": p["gain_db"] - e["gain_db"],
        })

    if cycles:
        print("\n== per-cycle paired difference (motion − empty) ==")
        for key, label in (("delta_nsd", "nsd"),
                           ("delta_bp_motion", "0.5–5 Hz band"),
                           ("delta_bp_slow", "0.1–0.5 Hz band"),
                           ("delta_gain_db", "gain (dB)")):
            d = np.array([r[key] for r in cycles])
            s = paired_stats(d)
            print(f"  {label:16s} mean {s['mean']:+.4f}  sd {s['sd']:.4f}  "
                  f"t={s['t']:+.2f} on {s['n']-1} df  p={s['p']:.5f}  "
                  f"sign {s['same_sign']}/{s['n']} (p={s['p_sign']:.4f})")

    if args.out:
        os.makedirs(args.out, exist_ok=True)
        for name, data in (("blocks.csv", rows), ("cycles.csv", cycles)):
            path = os.path.join(args.out, name)
            with open(path, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(data[0].keys()),
                                   lineterminator="\n")
                w.writeheader()
                w.writerows(data)
            print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
