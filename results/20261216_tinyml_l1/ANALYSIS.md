# On-device L1 TinyML and retrospective radar — 2026-12-16

First on-device int8 TinyML stage for L1 motion, plus the retrospective CSI
activity-radar viewer. The model and viewer were developed on 2026-12-16.
Design/context and the 2025–2026 Edge AI survey are in
`docs/edge_ai_radar.md`.

## 1. Model

- **Architecture:** MLP 9–8–1 (ReLU hidden, sigmoid output), full-integer int8
  TFLite Micro (`espressif/esp-tflite-micro ^1.4.4`, ESP-NN enabled).
- **Size:** 2,264 B `.tflite`; firmware-included C array; ops
  `FULLY_CONNECTED, FULLY_CONNECTED, LOGISTIC`.
- **Features (10 s ring of 1 s frames, nine floats):**
  `nsd10, nsd1_mean, nsd1_std, nsd1_min, nsd1_max, nsd1_range, nsd1_slope,
  nsd1_last_minus_mean, nsd1_last_minus_first`.
  `nsd10` is the gain-normalised temporal sd over the last 10 s; the others
  summarise the ten 1 s nsd values. Standardisation constants are baked into
  `firmware/standalone/main/l1_tinyml_model.h`.
- **Training:** frozen 2026-12-02 PC L1 session only; 220 guarded windows
  (110 empty, 110 moving). Training-set accuracy: 220/220.
- **Validation:** held-out 2026-12-16 standalone powerbank L1 session; 310
  guarded windows (155 empty, 155 moving). Float: 310/310; int8 quantized:
  **310/310 (100%)**. Leave-one-cycle-out on the 10 PC cycles: mean 99.55%.
- **Quantization:** representative calibration uses PC training features plus
  synthetic Gaussian coverage (no validation labels); input scale 0.05578,
  zero point −15; output scale 0.00390625, zero point −128.

## 2. On-device execution

The TFLM build ran on Rig A (ESP32-S3 N16R8, 240 MHz) in a replay/selftest
firmware without an SD card:

| metric | measured |
|---|---|
| model flash size | 2,264 B |
| tensor arena (used) | 1,004 B |
| inference time | **21.7 µs** (1,000 calls: 21,696 µs) |
| selftest | 4/4 vectors match expected class |
| selftest probabilities | empty 0.000, moving 0.996 (same as host TFLite) |

Component: `espressif/esp-tflite-micro 1.4.4` + `espressif/esp-nn 1.6.0`.
No PSRAM is needed. The live firmware image is 949,936 B (0xe7eb0) with 77%
of the 4 MB app partition free; the replay-only build is much smaller because
the Wi-Fi/session code is not linked into that build.

## 3. Firmware paths

- **Live session:** writes raw `csi_<epoch>.bin`, 1 Hz `feat_<epoch>.csv`,
  `clock_<epoch>.csv`, `schedule_<epoch>.csv`, and the new
  `decision_<epoch>.csv` (unix_s, board_us, seq, nine features, motion_prob,
  motion). Feature binning uses CSI record timestamps anchored at the first
  CSI record, matching replay/training. Inference begins after the 10 s ring
  fills.
- **Replay:** compile with `REPLAY_TAG="1797423934"` (or edit the macro);
  the replay task mounts SD, reads `/sdcard/csi_<tag>.bin`, runs the same
  pipeline on record timestamps, writes `/sdcard/decision_replay_<tag>.csv`,
  and emits `DEC,...` UART rows. A cold reseat fixed an earlier
  `ESP_ERR_TIMEOUT` mount failure; the card now mounts as SA16G (SDHC/SDXC,
  14,760 MB, 4 MHz) with the rail at 3.05–3.09 V.
- **On-device replay result (2026-12-16):** 65,873 records processed, **644
  decisions** (311 moving / 333 empty), span 657.8 s, no crashes. The first
  replay crashed with a main-task stack overflow (`feature_update` + TFLM
  locals); replay now runs in a dedicated 12 KB task (the live writer task was
  raised to 12 KB too). UART `DEC` rows are saved in
  `results/20261216_tinyml_l1/decision_replay_device_1797423934.csv`:
  **100% on matched guarded windows** (308/308 host-labelled; 293/293 under a
  conservative whole-window guard rule) and 99.53% agreement with the host
  mirror overall; the 3 differences are in unlabelled transition windows
  (1 s binning drifts ~5 s over 11 min because each accumulated second is
  slightly >1 s).

## 4. Host-side mirror and viewer

- `tools/replay_tinyml.py` mirrors the firmware feature/model path on a data
  folder and writes decision CSVs:
  - `decision_20261216.csv`: 649 decisions, 310 labelled guarded windows,
    **100%** (155 TN, 0 FP, 0 FN, 155 TP).
  - `decision_20261202.csv`: 1,191 decisions, 220 labelled, **100%**
    (110 TN, 0 FP, 0 FN, 110 TP).
- Retrospective viewer: one reusable local app, not per-recording HTML.
  Run `python3 tools/radar_app.py` and open http://127.0.0.1:8765/ (or
  `/?session=20261216_1425_alternating_A&t=250`); it auto-discovers the
  2026-12-16 standalone session, the 2026-12-02 frozen L1 reference, and
  optional decision logs.
- Viewer features: playback/scrub/click-to-seek, polar 52-subcarrier activity
  view, timeline with ground-truth/guard strip, subcarrier waterfall with
  colourbar, and model-probability overlay with 0.50 threshold. It is labelled
  as subcarrier activity, not spatial localisation. Code:
  `tools/radar_app.py` + `tools/radar_viewer.html`.

## 5. Caveats

- One training session and one held-out session, one operator, one room/day;
  accuracy is not yet a cross-room/cross-person claim.
- The 10 s window is the frozen L1 window; 5 s or streaming band powers are
  future improvements if lower latency is wanted. Real-time is not a project
  requirement.
- The model is a feature-based Edge AI detector, not a spatial radar: one
  AP–ESP link has no angle/range information.
- The live `decision_<epoch>.csv` path (as opposed to the verified replay
  path) still needs one live capture to confirm on the SD card.
