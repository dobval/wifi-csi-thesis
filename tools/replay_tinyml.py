#!/usr/bin/env python3
"""Host-side mirror of the on-device 10 s L1 TinyML inference.

    /tmp/opencode/tinyml_env/bin/python tools/replay_tinyml.py \
        data/20261216_1425_alternating_A \
        --out results/20261216_tinyml_l1/decision_20261216.csv

Uses the same 1 s accumulators / 10 s ring / nine-feature vector as the
firmware and the exported int8 TFLite model. Writes one row per 1 s decision
(all windows, including transitions where label is -1) for the retrospective
viewer and prints accuracy on guarded labelled windows.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
spec = importlib.util.spec_from_file_location("train_l1_tinyml", os.path.join(ROOT, "tools/train_l1_tinyml.py"))
train = importlib.util.module_from_spec(spec)
spec.loader.exec_module(train)


def all_windows(bins, W=10):
    rows = []
    for i in range(W - 1, len(bins)):
        win = bins[i - W + 1:i + 1]
        n = sum(b["n"] for b in win)
        sumj = sum(b["sum"] for b in win)
        sumsqj = sum(b["sumsq"] for b in win)
        mu = sumj / n
        var = sumsqj / n - mu * mu
        sd = np.sqrt(np.maximum(var, 0.0))
        nsd10 = float((sd / (mu + 1e-9)).mean())
        vals = np.array([b["nsd"] for b in win], dtype=np.float64)
        idx = np.arange(W, dtype=np.float64)
        slope = float(np.polyfit(idx, vals, 1)[0])
        feat = [
            nsd10,
            float(vals.mean()),
            float(vals.std()),
            float(vals.min()),
            float(vals.max()),
            float(vals.max() - vals.min()),
            slope,
            float(vals[-1] - vals.mean()),
            float(vals[-1] - vals[0]),
        ]
        lab = -1
        if all(b["lab"] >= 0 for b in win) and len({b["lab"] for b in win}) == 1 \
                and len({b["bid"] for b in win}) == 1:
            lab = int(win[0]["lab"])
        rows.append({
            "t_end_s": bins[i]["t_end"],
            "feat": feat,
            "label": lab,
        })
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("session")
    ap.add_argument("--model", default=os.path.join(ROOT, "results/20261216_tinyml_l1/l1_motion_model.tflite"))
    ap.add_argument("--metrics", default=os.path.join(ROOT, "results/20261216_tinyml_l1/metrics.json"))
    ap.add_argument("--guard", type=float, default=10.0)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    import tensorflow as tf
    metrics = json.load(open(args.metrics))
    mean = np.asarray(metrics["feature_mean"], dtype=np.float32)
    scale = np.asarray(metrics["feature_scale"], dtype=np.float32)
    interp = tf.lite.Interpreter(model_path=args.model)
    interp.allocate_tensors()
    inp = interp.get_input_details()[0]
    out = interp.get_output_details()[0]
    iscale, izp = inp["quantization"]
    oscale, ozp = out["quantization"]

    bins = train.load_seconds(args.session, args.guard)
    rows = all_windows(bins)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    fields = ["t_end_s", "nsd10", "nsd1_mean", "nsd1_std", "nsd1_min", "nsd1_max",
              "nsd1_range", "nsd1_slope", "nsd1_last_minus_mean", "nsd1_last_minus_first",
              "motion_prob", "motion", "label"]
    tp = tn = fp = fn = 0
    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in rows:
            feat = np.asarray(r["feat"], dtype=np.float32)
            z = (feat - mean) / scale
            q = np.clip(np.round(z / iscale + izp), -128, 127).astype(np.int8).reshape(1, -1)
            interp.set_tensor(inp["index"], q)
            interp.invoke()
            o = int(interp.get_tensor(out["index"])[0, 0])
            p = (o - ozp) * oscale
            pred = int(p >= 0.5)
            lab = r["label"]
            if lab == 0:
                if pred == 0: tn += 1
                else: fp += 1
            elif lab == 1:
                if pred == 1: tp += 1
                else: fn += 1
            w.writerow({
                "t_end_s": f"{r['t_end_s']:.3f}",
                **{k: f"{v:.6f}" for k, v in zip(fields[1:10], feat)},
                "motion_prob": f"{p:.6f}",
                "motion": pred,
                "label": lab,
            })
    n = tn + fp + fn + tp
    acc = (tn + tp) / n if n else float("nan")
    print(f"session {os.path.basename(args.session)}: decisions={len(rows)}, labelled={n}, "
          f"accuracy={acc*100:.2f}% tn={tn} fp={fp} fn={fn} tp={tp}")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
