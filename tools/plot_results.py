#!/usr/bin/env python3
"""Generate the thesis figures from the frozen captures.

    python3 tools/plot_results.py [--out results/figures]

Figures:

  l1_csi_waterfall.png   amplitude vs time and subcarrier for the L1 session,
                         with the moving/empty blocks shaded
  l1_motion_features.png per-cycle motion features (nsd, 0.5-5 Hz, 0.1-0.5 Hz)
  l1_spectrum.png        median amplitude PSD, moving vs empty
  l2_object_summary.png  per-session object effect and empty-baseline drift
  sensitivity_map.png    measured AP-ESP geometry and effect sizes at P1/P1n

The figures are measurements, not simulations. The sensitivity map is a
schematic of the measured positions, not a continuous field.
"""
from __future__ import annotations

import argparse
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse
import numpy as np

import csi_common as cc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L1 = os.path.join(ROOT, "data/20261202_1707_alternating_A")
L2_ROOT = os.path.join(ROOT, "results/20261201_object_probe")
L1_OUT = os.path.join(ROOT, "results/20261202_l1_motion")


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def block_mask(t, b, guard):
    return (t >= float(b["t_start_s"]) + guard) & (t < float(b["t_end_s"]) - guard)


def band_rms(x, fs, lo, hi):
    n = len(x)
    tt = np.arange(n, dtype=float)
    x = x - np.polyval(np.polyfit(tt, x, 1), tt)
    f = np.fft.rfftfreq(n, 1 / fs)
    X = np.fft.rfft(x)
    X[(f < lo) | (f > hi)] = 0
    return float(np.fft.irfft(X, n).std())


def l1_waterfall(out):
    amp, rssi, t = cc.load_session(L1)
    sched = read_csv(os.path.join(L1, "schedule.csv"))
    bin_s = 0.5
    edges = np.arange(0, t[-1] + bin_s, bin_s)
    idx = np.clip(np.digitize(t, edges) - 1, 0, len(edges) - 2)
    sums = np.zeros((len(edges) - 1, amp.shape[1]))
    counts = np.zeros(len(edges) - 1)
    np.add.at(sums, idx, amp)
    np.add.at(counts, idx, 1)
    wf = (sums / np.maximum(counts, 1)[:, None]).T

    fig, ax = plt.subplots(figsize=(11, 4.2))
    im = ax.imshow(wf, aspect="auto", origin="lower", cmap="viridis",
                   extent=[0, t[-1], 0, amp.shape[1]])
    for b in sched:
        color = "#d62728" if b["condition"] != "empty_room" else "#1f77b4"
        ax.axvspan(float(b["t_start_s"]), float(b["t_end_s"]),
                   color=color, alpha=0.08, lw=0)
    ax.set_xlabel("time from first CSI row (s)")
    ax.set_ylabel("valid subcarrier index (52)")
    ax.set_title("L1 CSI amplitude — red: person moving, blue: empty")
    fig.colorbar(im, ax=ax, label="mean |H| per 0.5 s bin")
    fig.tight_layout()
    path = os.path.join(out, "l1_csi_waterfall.png")
    fig.savefig(path, dpi=160)
    plt.close(fig)
    print(f"wrote {path}")


def l1_motion_energy(out):
    amp, rssi, t = cc.load_session(L1)
    sched = read_csv(os.path.join(L1, "schedule.csv"))
    bin_s = 1.0
    edges = np.arange(0, t[-1] + bin_s, bin_s)
    idx = np.clip(np.digitize(t, edges) - 1, 0, len(edges) - 2)
    sums = np.zeros((len(edges) - 1, amp.shape[1]))
    sums2 = np.zeros_like(sums)
    counts = np.zeros(len(edges) - 1)
    np.add.at(sums, idx, amp)
    np.add.at(sums2, idx, amp ** 2)
    np.add.at(counts, idx, 1)
    mean = sums / np.maximum(counts, 1)[:, None]
    var = sums2 / np.maximum(counts, 1)[:, None] - mean ** 2
    energy = np.sqrt(np.maximum(var, 0)) / (amp.mean(0)[None, :] + 1e-9)
    energy[counts < 5] = np.nan

    fig, ax = plt.subplots(figsize=(11, 4.2))
    vmax = np.nanpercentile(energy, 99)
    im = ax.imshow(energy.T, aspect="auto", origin="lower", cmap="magma",
                   vmin=0, vmax=vmax,
                   extent=[0, t[-1], 0, amp.shape[1]])
    for b in sched:
        if b["condition"] != "empty_room":
            ax.axvspan(float(b["t_start_s"]), float(b["t_end_s"]),
                       fill=False, edgecolor="#00ffff", lw=0.8, alpha=0.8)
    ax.set_xlabel("time from first CSI row (s)")
    ax.set_ylabel("valid subcarrier index (52)")
    ax.set_title("L1 motion energy — per-subcarrier amplitude sd / mean per 1 s bin\n"
                 "cyan boxes: person moving")
    fig.colorbar(im, ax=ax, label="normalised temporal sd")
    fig.tight_layout()
    path = os.path.join(out, "l1_motion_energy.png")
    fig.savefig(path, dpi=160)
    plt.close(fig)
    print(f"wrote {path}")


def l1_motion_excess(out):
    amp, rssi, t = cc.load_session(L1)
    sched = read_csv(os.path.join(L1, "schedule.csv"))
    bin_s = 1.0
    edges = np.arange(0, t[-1] + bin_s, bin_s)
    centres = edges[:-1] + bin_s / 2
    idx = np.clip(np.digitize(t, edges) - 1, 0, len(edges) - 2)
    sums = np.zeros((len(edges) - 1, amp.shape[1]))
    sums2 = np.zeros_like(sums)
    counts = np.zeros(len(edges) - 1)
    np.add.at(sums, idx, amp)
    np.add.at(sums2, idx, amp ** 2)
    np.add.at(counts, idx, 1)
    mean = sums / np.maximum(counts, 1)[:, None]
    var = sums2 / np.maximum(counts, 1)[:, None] - mean ** 2
    energy = np.sqrt(np.maximum(var, 0)) / (amp.mean(0)[None, :] + 1e-9)

    empty = np.zeros(len(centres), dtype=bool)
    moving = np.zeros(len(centres), dtype=bool)
    for b in sched:
        g = float(b["guard_s"])
        m = (centres >= float(b["t_start_s"]) + g) & (centres < float(b["t_end_s"]) - g)
        if b["condition"] == "empty_room":
            empty |= m
        else:
            moving |= m
    baseline = np.nanmedian(energy[empty], axis=0)
    excess = np.maximum(energy - baseline[None, :], 0)
    excess[counts < 5] = np.nan

    fig, ax = plt.subplots(figsize=(11, 4.2))
    vmax = np.nanpercentile(excess[moving], 99)
    im = ax.imshow(excess.T, aspect="auto", origin="lower", cmap="inferno",
                   vmin=0, vmax=vmax,
                   extent=[0, t[-1], 0, amp.shape[1]])
    for b in sched:
        if b["condition"] != "empty_room":
            ax.axvspan(float(b["t_start_s"]), float(b["t_end_s"]),
                       fill=False, edgecolor="#00ffff", lw=0.8, alpha=0.8)
    ax.set_xlabel("time from first CSI row (s)")
    ax.set_ylabel("valid subcarrier index (52)")
    ax.set_title("L1 motion excess — temporal sd above the empty-block baseline\n"
                 "cyan boxes: person moving")
    fig.colorbar(im, ax=ax, label="excess normalised sd")
    fig.tight_layout()
    path = os.path.join(out, "l1_motion_excess.png")
    fig.savefig(path, dpi=160)
    plt.close(fig)
    print(f"wrote {path}")


def _auc(a, b):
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
    return (ranks[:len(a)].sum() - len(a) * (len(a) + 1) / 2) / (len(a) * len(b))


def l1_window_auc(out):
    amp, rssi, t = cc.load_session(L1)
    sched = read_csv(os.path.join(L1, "schedule.csv"))
    fs = 100.0
    windows = [2, 5, 10, 20]
    res = {"nsd": [], "bp_motion": []}
    for win_s in windows:
        win = int(win_s * fs)
        hop = max(win // 2, 1)
        rows = []
        for b in sched:
            g = float(b["guard_s"])
            m = block_mask(t, b, g)
            if m.sum() < win:
                continue
            xall = amp[m]
            for s in range(0, len(xall) - win + 1, hop):
                x = xall[s:s + win]
                mu = x.mean(0)
                sd = x.std(0)
                nsd = float((sd / (mu + 1e-9)).mean())
                bp = float(np.median([
                    band_rms(x[:, j], fs, 0.5, 5) / (mu[j] + 1e-9)
                    for j in range(x.shape[1])
                ]))
                rows.append((b["condition"], nsd, bp))
        for key, idx in (("nsd", 1), ("bp_motion", 2)):
            e = [r[idx] for r in rows if r[0] == "empty_room"]
            p = [r[idx] for r in rows if r[0] != "empty_room"]
            res[key].append(abs(_auc(e, p) - 0.5))

    fig, ax = plt.subplots(figsize=(7, 4))
    x = np.arange(len(windows))
    w = 0.35
    ax.bar(x - w / 2, res["nsd"], w, label="gain-normalised sd", color="#2ca02c")
    ax.bar(x + w / 2, res["bp_motion"], w, label="0.5–5 Hz band power", color="#d62728")
    ax.set_xticks(x, [f"{v} s" for v in windows])
    ax.set_ylim(0, 0.55)
    ax.set_ylabel("|AUC − 0.5|")
    ax.set_xlabel("feature window")
    ax.set_title("L1 window length — 10 s is enough for perfect separation")
    ax.axhline(0.5, color="#999", ls="--", lw=1)
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    path = os.path.join(out, "l1_window_auc.png")
    fig.savefig(path, dpi=160)
    plt.close(fig)
    print(f"wrote {path}")


def l1_motion_features(out):
    rows = read_csv(os.path.join(L1_OUT, "cycles.csv"))
    cyc = np.array([int(r["cycle"]) for r in rows])
    fig, axes = plt.subplots(3, 1, figsize=(8, 7), sharex=True)
    specs = [
        ("delta_nsd", "Δ gain-normalised sd", "#2ca02c"),
        ("delta_bp_motion", "Δ 0.5–5 Hz band power", "#d62728"),
        ("delta_bp_slow", "Δ 0.1–0.5 Hz band power", "#9467bd"),
    ]
    for ax, (key, label, color) in zip(axes, specs):
        d = np.array([float(r[key]) for r in rows])
        ax.bar(cyc, d, color=color, alpha=0.85)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_ylabel(label)
        ax.grid(True, axis="y", alpha=0.25)
    axes[-1].set_xlabel("cycle")
    axes[0].set_title("L1 per-cycle motion − empty (10/10 positive on all three)")
    fig.tight_layout()
    path = os.path.join(out, "l1_motion_features.png")
    fig.savefig(path, dpi=160)
    plt.close(fig)
    print(f"wrote {path}")


def _block_psd(amp, t, b, guard, fs=100.0):
    m = block_mask(t, b, guard)
    x = amp[m]
    mu = x.mean(0, keepdims=True)
    x = x - mu
    w = np.hanning(len(x))[:, None]
    p = np.abs(np.fft.rfft(x * w, axis=0)) ** 2
    p /= (mu ** 2 + 1e-12)
    f = np.fft.rfftfreq(len(x), 1 / fs)
    return f, np.median(p, axis=1)


def l1_spectrum(out):
    amp, rssi, t = cc.load_session(L1)
    sched = read_csv(os.path.join(L1, "schedule.csv"))
    guard = float(sched[0]["guard_s"])
    by = {"empty_room": [], "person_in_zone_moving": []}
    f = None
    for b in sched:
        f, p = _block_psd(amp, t, b, guard)
        by.setdefault(b["condition"], []).append(p)
    n = min(len(p) for ps in by.values() for p in ps)
    f = f[:n]
    for cond in by:
        by[cond] = [p[:n] for p in by[cond]]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    for cond, color, label in (
            ("empty_room", "#1f77b4", "empty"),
            ("person_in_zone_moving", "#d62728", "person moving")):
        P = np.mean(by[cond], axis=0)
        ax.semilogy(f, P, color=color, label=label, lw=1.6)
    ax.set_xlim(0.05, 5)
    ax.set_xlabel("frequency (Hz)")
    ax.set_ylabel("median normalised amplitude PSD")
    ax.set_title("L1 amplitude spectrum — moving vs empty")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    path = os.path.join(out, "l1_spectrum.png")
    fig.savefig(path, dpi=160)
    plt.close(fig)
    print(f"wrote {path}")


def l2_object_summary(out):
    sessions = [
        ("20261201_1802_alternating_A", "chair 80 cm", "#1f77b4"),
        ("20261201_1829_alternating_A", "bag 80 cm", "#2ca02c"),
        ("20261201_1901_alternating_A", "metal 80 cm", "#d62728"),
        ("20261201_2002_alternating_A", "chair 120 cm", "#9467bd"),
    ]
    names, means, sds, empty_gain = [], [], [], []
    for s, label, _ in sessions:
        cyc = read_csv(os.path.join(L2_ROOT, s, "cycles.csv"))
        blocks = read_csv(os.path.join(L2_ROOT, s, "blocks.csv"))
        d = np.array([float(r["delta_db"]) for r in cyc])
        means.append(d.mean())
        sds.append(d.std(ddof=1))
        empty_gain.append(np.mean([
            float(b["mean_amp_db"]) for b in blocks
            if b["condition"] == "empty_room"
        ]))
        names.append(label)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    x = np.arange(len(names))
    axes[0].bar(x, means, yerr=sds, capsize=4,
                color=[c for _, _, c in sessions], alpha=0.85)
    axes[0].axhline(0, color="black", lw=0.8)
    axes[0].set_xticks(x, names, rotation=20, ha="right")
    axes[0].set_ylabel("object − empty (dB)")
    axes[0].set_title("L2 per-session object effect")
    axes[0].grid(True, axis="y", alpha=0.25)

    axes[1].plot(x, empty_gain, "o-", color="#444")
    axes[1].set_xticks(x, names, rotation=20, ha="right")
    axes[1].set_ylabel("mean empty gain (dB)")
    axes[1].set_title("Empty baseline drifts ~9 dB across the evening")
    axes[1].grid(True, axis="y", alpha=0.25)
    fig.tight_layout()
    path = os.path.join(out, "l2_object_summary.png")
    fig.savefig(path, dpi=160)
    plt.close(fig)
    print(f"wrote {path}")


def sensitivity_map(out):
    fig, ax = plt.subplots(figsize=(10, 3.8))
    # Schematic: measured distances only. ESP at 0, AP at 260 cm.
    ax.plot([0, 260], [0, 0], color="#333", lw=2, zorder=1)
    ax.scatter([0, 260], [0, 0], s=90, color="#333", zorder=2)
    ax.text(0, -16, "ESP32-S3", ha="center", va="top", fontsize=9)
    ax.text(260, -16, "AP", ha="center", va="top", fontsize=9)
    ax.text(130, 10, "node↔AP link 260 cm", ha="center", fontsize=8, color="#555")
    # First Fresnel zone, ~28 cm radius at the middle.
    ax.add_patch(Ellipse((130, 0), 260, 56, fill=False, ls="--",
                         lw=1, color="#999", alpha=0.8, zorder=0))
    # Measured positions and effects.
    marks = [
        (80, "P1n 80 cm", "person −1.19 dB\nchair −1.57 dB\nbag +0.63 dB\nmetal +5.61 dB",
         "#d62728"),
        (120, "P1 120 cm", "person +0.82 dB\nchair +7.31 dB", "#1f77b4"),
    ]
    for x, label, text, color in marks:
        ax.axvline(x, color=color, lw=1, alpha=0.5, ymin=0.35, ymax=0.75)
        ax.scatter([x], [0], s=80, color=color, zorder=3)
        ax.text(x, 32, label, ha="center", fontsize=9, color=color)
        ax.text(x, 24, text, ha="center", va="top", fontsize=7.5, color="#222")
    ax.set_xlim(-25, 285)
    ax.set_ylim(-30, 60)
    ax.set_yticks([])
    ax.set_xlabel("distance from ESP (cm) — measured, schematic, not to scale")
    ax.set_title("Measured near-field sensitivity (effect = condition − empty)")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    path = os.path.join(out, "sensitivity_map.png")
    fig.savefig(path, dpi=160)
    plt.close(fig)
    print(f"wrote {path}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "results/figures"))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    l1_waterfall(args.out)
    l1_motion_energy(args.out)
    l1_motion_excess(args.out)
    l1_motion_features(args.out)
    l1_window_auc(args.out)
    l1_spectrum(args.out)
    l2_object_summary(args.out)
    sensitivity_map(args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
