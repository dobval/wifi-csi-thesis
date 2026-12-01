#!/usr/bin/env python3
"""Analyse one alternating capture (both conditions in a single recording).

    python3 tools/probe_alt.py data/<...>_alternating_A/

Why this exists: between-session drift was shown to be as large as any occupancy
effect (two empty sessions 15 min apart separated at |AUC-0.5| = 0.50). Recording
both conditions inside one continuous capture makes drift common-mode, so the
comparison below is paired within the recording rather than across sessions.

The null is built from the same recording: odd empty blocks vs even empty blocks.
If the other-condition blocks are no more separable from empty blocks than the
empty blocks are from each other, drift still explains it. The other condition
may be `object_in_zone`, `person_in_zone_static`, or `person_in_zone_moving`.

Time base: `local_timestamp` (board microseconds), unwrapped across its 2**32 us
rollover. Row indices are NOT used, because the board stalls (max 273 ms observed)
would shift block boundaries.
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
from math import comb

import numpy as np

import csi_common as cc

BANDS = cc.BANDS
NPERM = 500


def load(session: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (amp[n,52], rssi[n], t_s[n]) with null subcarriers masked."""
    return cc.load_session(session)


def read_schedule(session: str) -> list[dict]:
    p = os.path.join(session, "schedule.csv")
    if not os.path.isfile(p):
        sys.exit(f"{p} not found — record with --alternate to create one")
    out = []
    with open(p, newline="") as f:
        for r in csv.DictReader(f):
            out.append({"block": int(r["block"]), "cond": r["condition"],
                        "t0": float(r["t_start_s"]), "t1": float(r["t_end_s"]),
                        "guard": float(r["guard_s"])})
    return out


def block_feats(amp, rssi, m):
    mu, sd = amp[m].mean(0), amp[m].std(0)
    g = mu.mean() + 1e-9
    mb = np.array([mu[idx].mean() / g for idx in cc.band_slices()])
    sb = np.array([sd[idx].mean() / g for idx in cc.band_slices()])
    return np.r_[mb, sb, mu.mean(), rssi[m].mean(), rssi[m].std()]


FEAT = ([f"mean_band{b}" for b in range(BANDS)]
        + [f"sd_band{b}" for b in range(BANDS)]
        + ["gain", "rssi_mean", "rssi_sd"])


def auc_1d(a, b):
    x = np.concatenate([a, b])
    order = np.argsort(x, kind="mergesort")
    xs = x[order]
    ranks = np.empty(len(x))
    i = 0
    while i < len(xs):
        j = i
        while j + 1 < len(xs) and xs[j + 1] == xs[i]:
            j += 1
        ranks[order[i:j + 1]] = 0.5 * (i + j) + 1.0
        i = j + 1
    r1 = ranks[:len(a)].sum()
    return (r1 - len(a) * (len(a) + 1) / 2) / (len(a) * len(b))


def max_auc(A, B):
    v = np.array([auc_1d(A[:, j], B[:, j]) for j in range(A.shape[1])])
    k = int(np.argmax(np.abs(v - 0.5)))
    return v[k], k


def perm_null(A, B, rng):
    P = np.vstack([A, B]); n = len(A)
    s = np.empty(NPERM)
    for i in range(NPERM):
        idx = rng.permutation(len(P))
        a, b = P[idx[:n]], P[idx[n:]]
        v = np.array([auc_1d(a[:, j], b[:, j]) for j in range(P.shape[1])])
        s[i] = np.max(np.abs(v - 0.5))
    return float(np.percentile(s, 95))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("session")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--blocks", default=None,
                    help="restrict to a block range, e.g. 1-3 (useful when a run was cut short)")
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)

    amp, rssi, t_s = load(args.session)
    sched = read_schedule(args.session)
    if args.blocks:
        if "-" in args.blocks:
            lo, hi = (int(v) for v in args.blocks.split("-", 1))
        else:
            lo = hi = int(args.blocks)
        sched = [b for b in sched if lo <= b["block"] <= hi]
        print(f"restricted to blocks {lo}-{hi} ({len(sched)} blocks)")

    rows, feats, skipped, shapes, nsd = [], [], 0, [], []
    for b in sched:
        lo, hi = b["t0"] + b["guard"], b["t1"] - b["guard"]
        m = (t_s >= lo) & (t_s < hi)
        if m.sum() < 100:
            skipped += 1
            continue
        feats.append(block_feats(amp, rssi, m))
        mu = amp[m].mean(0)
        shapes.append(mu / mu.mean())                 # gain-free subcarrier profile
        nsd.append(amp[m].std(0).mean() / mu.mean())  # gain-free temporal variability
        rows.append({"block": b["block"], "cond": b["cond"], "n": int(m.sum()),
                     "meanH": float(amp[m].mean()), "rssi": float(rssi[m].mean()),
                     "t0": b["t0"], "t1": b["t1"]})

    F = np.asarray(feats)
    cond = np.array([r["cond"] for r in rows])
    isE = cond == "empty_room"
    others = sorted(set(cond) - {"empty_room"})
    other_name = others[0] if len(others) == 1 else "other"
    print(f"blocks used {len(rows)} of {len(sched)} (skipped {skipped})   "
          f"rows {len(amp)}   span {t_s[-1]:.1f} s")
    print(f"contrast: empty_room vs {other_name}")

    # ---- paired comparison, cycle by cycle
    print(f"\n== per-cycle paired difference ({other_name} - empty) in mean|H| ==")
    dif = []
    for c in range(1, max(int(r["block"]) for r in rows) // 2 + 1):
        try:
            b1 = next(r for r in rows if r["block"] == 2 * c - 1)
            b2 = next(r for r in rows if r["block"] == 2 * c)
        except StopIteration:
            continue
        # The schedule may put either condition first. Always subtract empty
        # from the other condition, so the sign means "other - empty".
        if b1["cond"] == "empty_room" and b2["cond"] != "empty_room":
            e, p = b1, b2
        elif b2["cond"] == "empty_room" and b1["cond"] != "empty_room":
            e, p = b2, b1
        else:
            continue
        d = p["meanH"] - e["meanH"]
        dif.append(d)
        print(f"  cycle {c:3d}  empty {e['meanH']:7.3f}  {other_name} {p['meanH']:7.3f}  "
              f"delta {d:+7.3f} dB-equiv {20*np.log10(p['meanH']/e['meanH']):+6.2f} dB")
    if dif:
        dif = np.asarray(dif)
        same = np.mean(np.sign(dif) == np.sign(np.median(dif))) * 100
        se = dif.std(ddof=1) / np.sqrt(len(dif)) if len(dif) > 1 else np.nan
        tstat = f"{dif.mean()/se:.2f}" if se and np.isfinite(se) and se > 0 else "n/a"
        print(f"\n  n={len(dif)}  mean {dif.mean():+.3f}  sd {dif.std(ddof=1):.3f}  "
              f"se {se:.3f}  t={tstat}  sign-consistency {same:.0f}%")
        if se and np.isfinite(se) and se > 0:
            d_eff = abs(dif.mean()) / dif.std(ddof=1) if dif.std(ddof=1) else 0
            need = int(np.ceil(((1.96 + 0.84) / d_eff) ** 2)) if d_eff > 0 else 0
            print(f"      paired t-test: t={dif.mean()/se:.2f} on {len(dif)-1} df. "
                  f"At this effect size (d={d_eff:.2f}) ~{need} pairs are needed for 80% power.")
            kpos = int((dif > 0).sum())
            kk = min(kpos, len(dif) - kpos)
            p_sign = 2 * sum(comb(len(dif), i) for i in range(kk + 1)) / 2 ** len(dif)
            print(f"      sign test: {max(kpos, len(dif)-kpos)}/{len(dif)} same sign, "
                  f"two-sided p={p_sign:.4f}")

    # ---- block-level separability
    E, P = F[isE], F[~isE]
    obs, k = max_auc(E, P)
    null = perm_null(E, P, rng)
    print(f"\n== block-level separability ==")
    print(f"  empty blocks {len(E)}  {other_name} blocks {len(P)}")
    print(f"  best feature {FEAT[k]:12s} AUC {obs:5.3f}  |AUC-0.5| {abs(obs-0.5):.3f}")
    print(f"  permutation null 95th pct             {null:.3f}  -> "
          f"{'ABOVE null' if abs(obs-0.5) > null else 'within null'}")
    if null >= 0.499:
        print("  NOTE: this null is SATURATED at 0.500. With so few blocks, chance alone")
        print("        separates them perfectly on at least one of the features tested, so")
        print("        'within null' means the test has no power - not that the effect is")
        print("        absent. Use the paired t on per-cycle deltas instead.")

    # ---- is the effect structural, or just a level shift?
    S = np.asarray(shapes)
    C = np.corrcoef(S)
    def cpairs(pred):
        return [C[i, j] for i in range(len(S)) for j in range(i + 1, len(S))
                if pred(isE[i], isE[j])]
    ee = cpairs(lambda x, y: x and y)
    pp = cpairs(lambda x, y: (not x) and (not y))
    ep = cpairs(lambda x, y: x != y)
    gain = np.array([r["meanH"] for r in rows])
    nsd_a = np.asarray(nsd)
    print("\n== shape vs gain: is the perturbation structural? ==")
    print(f"  valid subcarriers {cc.N_SUBCARRIERS} of 64 (null slots masked)")
    print(f"  shape correlation   empty-empty {np.mean(ee):.3f}   "
          f"{other_name}-{other_name} {np.mean(pp):.3f}   across {np.mean(ep):.3f}")
    print(f"  gain                        AUC {auc_1d(gain[isE], gain[~isE]):5.3f}")
    print(f"  gain-normalised variability AUC {auc_1d(nsd_a[isE], nsd_a[~isE]):5.3f}")
    by_block = {r["block"]: i for i, r in enumerate(rows)}
    resid = []
    for c in range(1, max(r["block"] for r in rows) // 2 + 1):
        if 2 * c - 1 not in by_block or 2 * c not in by_block:
            continue
        i1, i2 = by_block[2 * c - 1], by_block[2 * c]
        if rows[i1]["cond"] == "empty_room" and rows[i2]["cond"] != "empty_room":
            ie, ip = i1, i2
        elif rows[i2]["cond"] == "empty_room" and rows[i1]["cond"] != "empty_room":
            ie, ip = i2, i1
        else:
            continue
        r = 20 * np.log10(S[ip] / S[ie])
        r -= r.mean()
        resid.append(float(r.std()))
    if resid:
        print(f"  paired ratio residual sd     mean {np.mean(resid):.2f} dB  "
              f"range {min(resid):.2f}..{max(resid):.2f} dB")
    print("  A structural effect drops the across-condition correlation towards the")
    print("  within-condition values and lifts the normalised AUC above ~0.7. If the")
    print(f"  across-condition correlation matches empty-empty/{other_name}-{other_name} and the")
    print("  normalised AUC stays near 0.5, the perturbation is a frequency-flat gain.")
    print("  The residual sd is the subcarrier-to-subcarrier spread of the paired dB")
    print("  change; a flat gain has residual sd ~0.")

    # ---- the null from inside the same recording
    idxE = np.where(isE)[0]
    if len(idxE) >= 4:
        a, b = F[idxE[0::2]], F[idxE[1::2]]
        o2, k2 = max_auc(a, b)
        n2 = perm_null(a, b, rng)
        print(f"\n== within-recording null: odd empty vs even empty blocks ==")
        print(f"  best feature {FEAT[k2]:12s} AUC {o2:5.3f}  |AUC-0.5| {abs(o2-0.5):.3f}"
              f"  null {n2:.3f} -> {'ABOVE null' if abs(o2-0.5) > n2 else 'within null'}")
        print("  Empty blocks should be indistinguishable from each other. If they are not,")
        print("  the recording is drifting faster than the block length and the")
        print(f"  empty_room vs {other_name} comparison cannot be trusted.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
