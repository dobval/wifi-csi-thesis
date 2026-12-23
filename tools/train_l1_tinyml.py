#!/usr/bin/env python3
"""Train and export the L1 motion TinyML model (int8 TFLite Micro).

Training data: the frozen 2026-12-02 PC-powered L1 session
(`data/20261202_1707_alternating_A`) only.
Validation data: the 2026-12-16 standalone powerbank L1 session
(`data/20261216_1425_alternating_A`), kept out of training.

Features are computed from the raw CSI exactly as the firmware does on the
ESP32-S3: 1 s bins accumulate per-subcarrier sums/sumsq; a 10 s ring gives the
10 s full-window nsd and the nine-feature vector. The model is a 9-8-1 MLP
quantized to int8; the generated RHS/h file is `firmware/standalone/main/
l1_tinyml_model.h`.

Run with a Python environment that has TensorFlow, e.g.:

    /tmp/opencode/tinyml_env/bin/python tools/train_l1_tinyml.py
"""
from __future__ import annotations

import csv
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import csi_common as cc  # noqa: E402

TRAIN_SESSION = os.path.join(ROOT, "data/20261202_1707_alternating_A")
VAL_SESSION = os.path.join(ROOT, "data/20261216_1425_alternating_A")
OUT_DIR = os.path.join(ROOT, "results/20261216_tinyml_l1")
FW_HEADER = os.path.join(ROOT, "firmware/standalone/main/l1_tinyml_model.h")
WINDOW_S = 10
HIDDEN = 8
SEED = 0
FEATURE_NAMES = [
    "nsd10",
    "nsd1_mean",
    "nsd1_std",
    "nsd1_min",
    "nsd1_max",
    "nsd1_range",
    "nsd1_slope",
    "nsd1_last_minus_mean",
    "nsd1_last_minus_first",
]


def load_seconds(session: str, guard_s: float):
    """Mirror the firmware's 1 Hz accumulators on a raw CSI session."""
    amp, rssi, t = cc.load_session(session)
    sched = list(csv.DictReader(open(os.path.join(session, "schedule.csv"), newline="")))
    if "start_us" in sched[0]:
        with open(os.path.join(session, "csi.csv"), newline="") as f:
            first_ts = int(next(csv.reader(f))[18])
        for b in sched:
            b["t_start_s"] = (int(b["start_us"]) - first_ts) / 1e6
            b["t_end_s"] = (int(b["end_us"]) - first_ts) / 1e6
            b["guard_s"] = guard_s
    nsec = int(np.floor(t[-1])) + 1
    bins = []
    for s in range(nsec):
        m = (t >= s) & (t < s + 1)
        if m.sum() < 80:  # need a nearly complete 1 s frame
            continue
        a = amp[m]
        sumj = a.sum(0).astype(np.float64)
        sumsqj = (a * a).sum(0).astype(np.float64)
        n = int(m.sum())
        mu = sumj / n
        var = sumsqj / n - mu * mu
        sd = np.sqrt(np.maximum(var, 0.0))
        nsd = float((sd / (mu + 1e-9)).mean())
        tm = s + 0.5
        lab = -1
        bid = -1
        for b in sched:
            a0, z0, g = float(b["t_start_s"]), float(b["t_end_s"]), float(b["guard_s"])
            if a0 + g <= tm < z0 - g:
                lab = 0 if b["condition"] == "empty_room" else 1
                bid = int(b["block"])
                break
        bins.append({
            "sum": sumj, "sumsq": sumsqj, "n": n, "nsd": nsd,
            "lab": lab, "bid": bid, "t_end": s + 1,
        })
    return bins


def window_features(bins, W=WINDOW_S):
    X, y, bid, tend = [], [], [], []
    for i in range(W - 1, len(bins)):
        win = bins[i - W + 1:i + 1]
        if any(b["lab"] < 0 for b in win):
            continue
        if len({b["lab"] for b in win}) != 1 or len({b["bid"] for b in win}) != 1:
            continue
        n = sum(b["n"] for b in win)
        sumj = sum(b["sum"] for b in win)
        sumsqj = sum(b["sumsq"] for b in win)
        mu = sumj / n
        var = sumsqj / n - mu * mu
        sd = np.sqrt(np.maximum(var, 0.0))
        nsd10 = float((sd / (mu + 1e-9)).mean())
        vals = np.array([b["nsd"] for b in win])
        idx = np.arange(W)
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
        X.append(feat)
        y.append(win[0]["lab"])
        bid.append(win[0]["bid"])
        tend.append(i)
    return np.asarray(X, dtype=np.float32), np.asarray(y, dtype=np.int32), np.asarray(bid), np.asarray(tend)


def confusion(y_true, y_pred):
    tn = int(((y_true == 0) & (y_pred == 0)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())
    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    return {"tn": tn, "fp": fp, "fn": fn, "tp": tp,
            "accuracy": (tn + tp) / max(1, len(y_true))}


def build_float_model(tf, seed=SEED):
    import tensorflow as tf  # local import
    tf.keras.backend.clear_session()
    tf.random.set_seed(seed)
    np.random.seed(seed)
    model = tf.keras.Sequential([
        tf.keras.layers.Input(shape=(len(FEATURE_NAMES),)),
        tf.keras.layers.Dense(HIDDEN, activation="relu"),
        tf.keras.layers.Dense(1, activation="sigmoid"),
    ])
    model.compile(optimizer=tf.keras.optimizers.Adam(0.01),
                  loss="binary_crossentropy", metrics=["accuracy"])
    return model


def main() -> int:
    import tensorflow as tf
    os.makedirs(OUT_DIR, exist_ok=True)
    print("TensorFlow", tf.__version__)

    pc_bins = load_seconds(TRAIN_SESSION, 20.0)
    st_bins = load_seconds(VAL_SESSION, 10.0)
    Xp, yp, bp, _ = window_features(pc_bins)
    Xs, ys, bs, _ = window_features(st_bins)
    print(f"train PC windows={len(Xp)} empty={int((yp==0).sum())} moving={int((yp==1).sum())}")
    print(f"val   ST windows={len(Xs)} empty={int((ys==0).sum())} moving={int((ys==1).sum())}")

    mean = Xp.mean(0).astype(np.float64)
    scale = Xp.std(0).astype(np.float64)
    scale[scale < 1e-6] = 1.0
    ZP = ((Xp - mean) / scale).astype(np.float32)
    ZS = ((Xs - mean) / scale).astype(np.float32)

    model = build_float_model(tf)
    model.fit(ZP, yp, epochs=400, batch_size=32, shuffle=True, verbose=0)
    prob_p = model.predict(ZP, verbose=0).ravel()
    prob_s = model.predict(ZS, verbose=0).ravel()
    pred_p = (prob_p >= 0.5).astype(int)
    pred_s = (prob_s >= 0.5).astype(int)
    cm_p = confusion(yp, pred_p)
    cm_s = confusion(ys, pred_s)
    print(f"float  PC {cm_p['accuracy']*100:.1f}% {cm_p}")
    print(f"float  ST {cm_s['accuracy']*100:.1f}% {cm_s}")

    # Leave-one-cycle-out on PC (10 cycles) to show the training pool is stable.
    locv = []
    for c in np.unique((bp + 1) // 2):
        tr = (bp + 1) // 2 != c
        te = (bp + 1) // 2 == c
        m = build_float_model(tf, seed=SEED + int(c))
        m.fit(ZP[tr], yp[tr], epochs=400, batch_size=32, shuffle=True, verbose=0)
        p = (m.predict(ZP[te], verbose=0).ravel() >= 0.5).astype(int)
        locv.append(float((p == yp[te]).mean()))
    print("LOCV PC cycles:", [round(a, 4) for a in locv], "mean", round(float(np.mean(locv)), 4))

    # Int8 full-integer quantization. Representative data includes the training
    # features plus synthetic Gaussian coverage of standardized feature space so
    # the input range is not clipped by a shifted validation day. Validation
    # labels/features are not used for training or calibration.
    rng = np.random.RandomState(SEED + 1)

    def rep():
        for z in ZP:
            yield [z.astype(np.float32).reshape(1, len(FEATURE_NAMES))]
        for _ in range(400):
            yield [rng.normal(0.0, 2.0, size=(1, len(FEATURE_NAMES))).astype(np.float32)]

    conv = tf.lite.TFLiteConverter.from_keras_model(model)
    conv.optimizations = [tf.lite.Optimize.DEFAULT]
    conv.representative_dataset = rep
    conv.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
    conv.inference_input_type = tf.int8
    conv.inference_output_type = tf.int8
    tflite = conv.convert()
    model_path = os.path.join(OUT_DIR, "l1_motion_model.tflite")
    with open(model_path, "wb") as f:
        f.write(tflite)

    interp = tf.lite.Interpreter(model_content=tflite)
    interp.allocate_tensors()
    inp = interp.get_input_details()[0]
    out = interp.get_output_details()[0]
    ops = [d["op_name"] for d in interp._get_ops_details()]

    def tfl_predict(Z):
        preds, probs = [], []
        iscale, izp = inp["quantization"]
        oscale, ozp = out["quantization"]
        for z in Z:
            q = np.clip(np.round(z / iscale + izp), -128, 127).astype(np.int8).reshape(1, len(FEATURE_NAMES))
            interp.set_tensor(inp["index"], q)
            interp.invoke()
            o = int(interp.get_tensor(out["index"])[0, 0])
            p = (float(o) - ozp) * oscale
            preds.append(int(p >= 0.5))
            probs.append(float(p))
        return np.asarray(preds), np.asarray(probs)

    qpred_p, qprob_p = tfl_predict(ZP)
    qpred_s, qprob_s = tfl_predict(ZS)
    cm_qp = confusion(yp, qpred_p)
    cm_qs = confusion(ys, qpred_s)
    print(f"int8   PC {cm_qp['accuracy']*100:.1f}% {cm_qp}")
    print(f"int8   ST {cm_qs['accuracy']*100:.1f}% {cm_qs} (prob {qprob_s.min():.3f}..{qprob_s.max():.3f})")
    print("ops:", ops, "input:", inp["quantization"], "output:", out["quantization"],
          "bytes:", len(tflite))

    # Generate the firmware C header.
    nums = [str(int(x)) for x in tflite]
    rows = [", ".join(nums[i:i + 16]) for i in range(0, len(nums), 16)]
    body = ",\n  ".join(rows)
    header = f"""/* Auto-generated by tools/train_l1_tinyml.py — do not edit by hand. */
#ifndef L1_TINYML_MODEL_H
#define L1_TINYML_MODEL_H

#define L1_MODEL_WINDOW_S {WINDOW_S}
#define L1_MODEL_FEATURE_COUNT {len(FEATURE_NAMES)}
#define L1_MODEL_INPUT_SCALE {inp['quantization'][0]:.9g}f
#define L1_MODEL_INPUT_ZERO_POINT {int(inp['quantization'][1])}
#define L1_MODEL_OUTPUT_SCALE {out['quantization'][0]:.9g}f
#define L1_MODEL_OUTPUT_ZERO_POINT {int(out['quantization'][1])}

/* Feature order: {", ".join(FEATURE_NAMES)} */
static const float g_l1_feature_mean[L1_MODEL_FEATURE_COUNT] = {{
  {", ".join(f"{v:.9g}f" for v in mean)}
}};
static const float g_l1_feature_scale[L1_MODEL_FEATURE_COUNT] = {{
  {", ".join(f"{v:.9g}f" for v in scale)}
}};

static const unsigned char g_l1_model_tflite[] = {{
  {body}
}};
static const unsigned int g_l1_model_tflite_len = {len(tflite)}u;

#endif /* L1_TINYML_MODEL_H */
"""
    with open(FW_HEADER, "w") as f:
        f.write(header)

    metrics = {
        "train_session": os.path.basename(TRAIN_SESSION),
        "val_session": os.path.basename(VAL_SESSION),
        "window_s": WINDOW_S,
        "features": FEATURE_NAMES,
        "model": f"MLP 9-{HIDDEN}-1 relu/sigmoid, int8 TFLite Micro",
        "tflite_bytes": len(tflite),
        "ops": ops,
        "input_quant": {"scale": float(inp["quantization"][0]), "zero_point": int(inp["quantization"][1])},
        "output_quant": {"scale": float(out["quantization"][0]), "zero_point": int(out["quantization"][1])},
        "feature_mean": mean.tolist(),
        "feature_scale": scale.tolist(),
        "train_pc": {"n": int(len(yp)), **cm_p},
        "val_st": {"n": int(len(ys)), **cm_qs},
        "val_st_float": cm_s,
        "val_st_quant": cm_qs,
        "locv_pc": {"cycles": locv, "mean": float(np.mean(locv))},
        "tf_version": tf.__version__,
        "seed": SEED,
    }
    with open(os.path.join(OUT_DIR, "metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)
        f.write("\n")
    print("wrote", model_path)
    print("wrote", FW_HEADER)
    print("wrote", os.path.join(OUT_DIR, "metrics.json"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
