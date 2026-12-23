# Edge AI, TinyML and CSI visualisation

This note records the on-device int8 TinyML detector, the retrospective
browser player, the experimental adaptive live page, and the real-world use
cases / 2025–2026 Edge AI context.

## 1. Goal and stance on real-time

The sensing stream is 100 Hz raw CSI (~28.6 KB/s binary), but the useful
output is a tiny decision at 1 Hz: `empty_room` or `person_in_zone_moving`.
The project's Edge AI goal is to produce that decision **on the ESP32-S3**
without sending raw CSI to a computer or cloud, while still storing raw CSI on
the microSD card for reproducible analysis and replay.

The **retrospective viewer is the primary, validated interface**: it plays a
recorded CSI session with richer visuals than the MCU can afford, needs no
network, and shows offline or on-device features/model traces. Human motion is
measured in 5–10 s windows, so any live indicator is inherently delayed.
An **experimental adaptive `/live` page** is an optional demonstration; it uses
small 1 Hz TCP telemetry and is not used for validated captures until a
telemetry A/B test passes.

## 2. Real-world applications and use cases

The claim is deliberately narrow: the detector is an **environmental-change /
activity detector**, not a person-specific or localisation sensor. The
realistic applications follow from that:

- **Privacy-preserving room occupancy and activity sensing** for smart homes,
  offices and shared spaces: turn HVAC/lighting down in unused rooms, schedule
  cleaning or meeting rooms, and count activity without a camera. The 2026
  occupancy-energy work on a dual-core ESP32-S3 reports 98.86% multi-level
  occupancy classification with a 138 K-parameter model and a 24 kB input
  representation, with more than 129× reduction in transmission volume versus
  image baselines [R1].
- **Ambient assisted living / activity monitoring**: detect prolonged
  inactivity or room-level motion for care settings, subject to the explicit
  caveat that a single AP–ESP link cannot claim fall detection or identity.
  Recent Wi-Fi CSI surveys and the 2026 STAR framework cover these
  applications and their privacy motivation [R2, R3].
- **Security, change detection and asset/furniture monitoring**: the L2 object
  work (chair, bag, bottle on the link) is a primitive "something changed in
  the zone" detector; a deployed node can log change events without recording
  images.
- **Low-cost untethered edge nodes**: one commodity AP and one ESP32-S3 with
  powerbank + microSD; no special router firmware, no camera, no wearable. The
  2026 ESP-Fi HAR dataset paper argues that commodity ESP32 nodes can reduce
  cost by roughly 10× and power by >95% compared with high-power CSI NICs [R4].
- **Retrospective logs, audit and demos**: raw CSI stays local on SD; compact
  1 Hz decisions and features can be reviewed later. A browser playback of a
  captured session makes the sensor behaviour inspectable without re-running
  the experiment — and is a much better thesis/demo artefact than a live plot
  that is limited by the sampling window.

The limitations must travel with the applications: one link has no angle or
range resolution; raw CSI can itself leak information (hence the CSI
fuzzing/obfuscation literature [R11, R12]); the current detector is trained
and validated on two sessions from one operator/room; and it is not a
certified security or medical device.

## 3. Recent Edge AI / TinyML landscape (2025–2026)

A short, deliberately practical survey of what is relevant to this rig:

- **TFLite Micro + ESP-NN on ESP32-S3.** Espressif's TFLite Micro component
  supports int8 models on ESP32-S3 at 240 MHz; its published person-detection
  example drops from ~2300 ms without ESP-NN to ~54 ms with ESP-NN [R5].
  Smaller sensor models are far cheaper: a 2026 ESP32-S3 benchmark lists an
  80 kB keyword spotter at 19 ms with a 64 kB arena and a 35 kB accelerometer
  autoencoder at 7 ms with a 22 kB arena [R6]. Our model is much smaller than
  both (2,264 B flash, ~1 kB arena) and is measured at **21.7 µs/inference**
  on the Rig A ESP32-S3.
- **Quantization and model compression.** Int8 quantization is standard for
  MCU deployment; recent compression reviews report ~4× size reduction for
  int8 with ~0.3–1.2% accuracy loss on larger models, with structured pruning
  and distillation as the next steps when a model is too large [R7]. Our
  nine-feature MLP needs no pruning: quantisation is a ~10× reduction from
  float weights and preserves 100% accuracy on both sessions.
- **Wi-Fi CSI edge AI.** Recent systems show what larger edge hardware can do:
  STAR (2026) uses a three-layer GRU (97.6 K parameters), int8 inference on a
  Rockchip RV1126 NPU with an ESP32-S3 as CSI front-end, reporting 93.52% mean
  accuracy over seven activities and 99.11% presence [R2]. A 2025 2D-CNN
  fusion model using four ESP32-S3 boards reported 84.5% test accuracy with a
  1.65 MB model and 72.4 ms inference on a Raspberry Pi 5 [R8]. These numbers
  justify not putting a large CNN/GRU on the ESP32-S3; a feature-based MLP
  with a 10 s window matches our measurements and leaves the MCU free for
  capture and SD logging.
- **On-device/edge projects and dashboards.** 2026 ESP32-S3 CSI projects
  (one/two nodes, random forest or logistic regression, PC/phone dashboard)
  report high within-room accuracy but explicitly note limited rooms and one
  subject [R13, R14]. The browser dashboard is a common and useful interface;
  our retrospective viewer goes further with playback, timeline, subcarrier
  waterfall and model probability.
- **TinyML evaluation and offloading.** PICO-tinyML (2025) recommends
  reporting latency, CPU/memory use and prediction stability, not accuracy
  alone [R9]. Split-learning experiments on ESP32-S3 (2025) show that
  offloading part of a larger model can work over ESP-NOW/UDP but incurs
  multi-second round-trip latency and radio traffic [R10]. For a <10 kB model
  and a privacy-first design, fully on-device inference is simpler and keeps
  the sensing radio free of extra traffic.
- **Privacy context.** CSI can leak occupancy/activity and has been used to
  study privacy leakage and obfuscation [R11, R12]. Keeping raw CSI and
  features on the microSD card and exporting only decisions (when desired) is
  a practical privacy boundary for a standalone node; it is not a claim that
  Wi-Fi sensing is inherently private.

## 4. Implemented architecture (2026-12-16)

### 4.1 On-device model

- **Model:** 9–8–1 MLP (ReLU hidden, sigmoid output), full-integer int8
  TFLite Micro; 2,264 B flash; ops: FULLY_CONNECTED, FULLY_CONNECTED,
  LOGISTIC.
- **Features (9, from a 10 s ring of 1 s CSI frames):**
  `nsd10` (10 s full-window gain-normalised temporal sd),
  `nsd1_mean`, `nsd1_std`, `nsd1_min`, `nsd1_max`, `nsd1_range`,
  `nsd1_slope`, `nsd1_last_minus_mean`, `nsd1_last_minus_first`.
  The values are standardised with training mean/scale stored in
  `firmware/standalone/main/l1_tinyml_model.h`.
- **Training/validation:** trained only on the frozen 2026-12-02 PC session
  (`data/20261202_1707_alternating_A`, 220 guarded windows: 110 empty / 110
  moving); validated on the held-out 2026-12-16 standalone capture
  (`data/20261216_1425_alternating_A`, 310 guarded windows: 155/155), plus
  leave-one-cycle-out on the 10 training cycles (mean 99.55%).
  Float and int8 both give 220/220 on training and **310/310 (100%)** on the
  held-out standalone session. Training/export: `tools/train_l1_tinyml.py`.
- **On-device results:** model self-test 4/4 vectors; arena 1,004 B;
  **21.7 µs/inference** (1,000 invocations: 21,696 µs total). The selftest is
  printed by a replay build without needing the SD card.

### 4.2 Firmware paths

- **Live session (`REPLAY_TAG=""`):** captures raw `csi_<epoch>.bin`, 1 Hz
  `feat_<epoch>.csv`, `clock_<epoch>.csv`, `schedule_<epoch>.csv`, plus a new
  1 Hz `decision_<epoch>.csv` with the nine features, `motion_prob` and
  `motion` (0/1). Features/clock now use the CSI record timestamp and start at
  the first CSI record, matching replay/training. The model runs on the writer
  task once the 10 s ring fills; raw CSI is still written unchanged.
- **Replay (`REPLAY_TAG="1797423934"`):** mounts the SD card, reads
  `/sdcard/csi_1797423934.bin`, feeds records through the same feature/model
  path using record timestamps, writes
  `/sdcard/decision_replay_1797423934.csv`, and streams `DEC,...` rows over
  UART. Build with the tag macro set when validating historical captures.
- **SD card role:** storage for raw/feature/decision/replay logs; the model
  lives in flash (no execute-in-place from SD). There is no need to load code
  from SD or enable the 8 MB PSRAM for this model.

### 4.3 Retrospective viewer — one reusable app

- `tools/radar_app.py` is the single local service for every past/future
  recording; `tools/radar_viewer.html` is the one frontend. No per-recording
  HTML is generated. Start it once with:

  ```bash
  python3 tools/radar_app.py                 # scans data/
  python3 tools/radar_app.py --root ~/csi_16gb   # also list SD-style tags
  ```

  then open `http://127.0.0.1:8765/` and pick any recording from the
  recording selector. A deep link `/?session=<id>` server-preloads the selected
  session for instant rendering (and screenshots); `&t=<seconds>` sets the
  initial playhead.
- It auto-discovers all sessions in `data/` (PC `csi.csv` or standalone binary +
  `schedule.csv`), optional SD-card dumps (`--root` with `csi_<tag>.bin` +
  `schedule_<tag>.csv`), and optional decision logs (`decision*.csv`) inside the
  session folder, the SD root, or `results/`, labelling the source as on-device
  live, on-device replay, or host mirror.
- Features are computed on demand with the same 52-valid-subcarrier mask and
  definitions as the analysis tools; the UI shows a polar subcarrier-activity
  view (not a spatial radar), a dedicated ground-truth/guard strip, normalised
  timeline, subcarrier waterfall with colourbar, and an optional model
  probability trace. Ground-truth colours (emerald/rose) are distinct from the
  feature/model colours; model probability uses lime with a 0.50 threshold tick.
- Host-side inference mirror: `tools/replay_tinyml.py` reproduces the firmware
  feature/model pipeline and writes decision CSVs. On the 2026-12-16 replay it
  gives 100% on guarded labelled windows (155/155 and 110/110).

### 4.4 SD extraction and cleanup without removing the card

- `SD_DUMP_MODE` in `standalone_main.c` (default 0) turns the ESP32-S3 into a
  serial SD maintenance tool: list files, dump files matching a tag with
  `FILE_BEGIN/<bytes>/FILE_END` and CRC32, or delete boot-artifact tags and
  append an audit line to `/sdcard/cleanup.log`.
- Host receiver: `python3 tools/serial_sd_dump.py --out-dir ~/csi_16gb`
  (pure termios, no pyserial; pulses RTS to reboot the dump firmware). **Note:**
  the default `sdkconfig` sets `CONFIG_NEWLIB_STDOUT_LINE_ENDING_CRLF=y`; raw
  binary streaming requires temporarily setting `NEWLIB_STDOUT_LINE_ENDING_LF`
  for the dump build, otherwise `\n` bytes are translated and CRCs fail.
- This avoids manual SD-card copying for extraction/cleanup. SD mount remains
  physically sensitive on the breadboard (rail ~3.05–3.09 V vs ~3.22 V; a
  reseat was needed once) — check seating/wiring before each maintenance boot.

### 4.5 Experimental live visualiser (adaptive, room-calibrated)

- `tools/radar_app.py --live-host <esp-ip>` connects outbound over TCP to the
  ESP32-S3 on port 8080 and serves `http://127.0.0.1:8765/live`. The same app
  still serves all retrospectives at `/`; no inbound host port or firewall
  change is needed.
- Firmware build knobs (default **off** in `standalone_main.c`):
  `LIVE_TELEMETRY=1` streams a 240-byte binary packet at 1 Hz containing nsd,
  gain, RSSI, the fixed-model probability after 10 s, and the 52 per-subcarrier
  activity values; `LIVE_SKIP_SD=1` runs without SD logging and also replaces
  the 11-minute block schedule with continuous CSI (useful for a powerbank
  demo or when the SD rail is marginal). Suggested demo build: set
  `#define LIVE_TELEMETRY 1` and `#define LIVE_SKIP_SD 1` (or pass the macros
  in your build flags), then build/flash as usual.
- Host telemetry log: every host run appends JSONL to
  `results/live_demo/live_session.jsonl` (raw 1 Hz frames plus TCP/UI events
  such as `ui_calibration_start`, `ui_calibration_done` and `ui_mark`).
  The live page has a **Mark** button that tags the current frame so feedback
  can be aligned with the log. The host client reconnects automatically after
  a board reset (5 s stale-socket timeout).
- The live page is deliberately minimal and metric-only: polar subcarrier
  activity, `Activity P` (0.5 threshold), baseline nsd, nsd/gain/RSSI tiles,
  fixed-model P tile, 10 s timeline and subcarrier waterfall. On load or when
  **Calibrate 5 s** is pressed, a **7 s transition** runs first (frames are
  discarded so the operator can leave the room), then a **5 s empty-room
  calibration** sets the baseline.
- Adaptive detector: the 5 s empty-room `nsd` sets the baseline (mean and
  sd with an 8% of mean floor); each 1 Hz update scores the trailing 10 s mean
  nsd via `sigmoid((z - 1.5)/0.8)`; the baseline slowly adapts only while
  confidently quiet (`p < 0.2`, alpha 0.02). UI status is TRANSITION /
  CALIBRATING / QUIET / ACTIVITY / LOW CONFIDENCE; the fixed int8 model tile is
  left untouched and is only a reference (room/training dependent).
- A board reboot/powerbank switch (`board_ms` rollback) discards old history
  and automatically restarts the 7 s transition + 5 s empty calibration; this
  was added after the 2026-12-23 test where the page kept a USB-desk baseline
  across the powerbank move.
- Offline simulation with the exact rule (`tools/eval_adaptive_live.py`) on
  the two labelled standalone L1 sessions with 10 s edge guards:
  `20261217` 100.00% (399/399), `20261216` 97.87% (368/376, 7 FP / 1 FN).
  This is still room-A evidence only: a different room/arrangement needs an
  empty-room recalibration, and a true cross-room validation has not been run.
  The 2026-12-23 live marks (still person / 5 cm arm / P1 / P1n) and old-rule
  scores are recorded in `results/live_demo/ANALYSIS.md`.
- Demo caveat: the 1 Hz TCP telemetry shares the Wi-Fi radio and a USB cable
  changes near-field coupling. The live build is a separate demonstration
  mode; recorded validation sessions keep the default firmware (telemetry and
  SD skip off).

## 5. On-device validation status

The card failed to mount after the first replay flash (`ESP_ERR_TIMEOUT`,
`sdmmc_init_sd_scr` 0x107, SD rail 3.03–3.07 V). A cold reseat of the card in
the module fixed it: the card now mounts as a 16 GB SA16G at 4 MHz (rail
3.05–3.09 V), still lower than the earlier ~3.22 V, so the SD connection/rail
remains worth watching.

On-device replay of tag `1797423934` then completed on the ESP32-S3:

- 65,873 records processed, **644 decisions** (311 moving / 333 empty),
  657.8 s span, no crashes;
- **100% on matched guarded windows** (308/308 host-labelled; 293/293 with a
  conservative whole-window guard rule), 99.53% agreement with the host
  mirror overall — the 3 differences are unlabelled transition windows;
- the first replay hit a main-task stack overflow; replay was moved to a
  dedicated 12 KB task (and the live writer task raised to 12 KB);
- device decision rows are in
  `results/20261216_tinyml_l1/decision_replay_device_1797423934.csv`.

**Live on-device capture (2026-12-17, tag `1797513989`).** First live
(non-replay) TinyML session on the powerbank rig: 66,004 records, 658.7 s,
100.2 Hz, 2 pre-roll sequence gaps, 654 feature rows, 0 non-finite;
`decision.csv` has 645 decisions. Guarded accuracy is **497/498 = 99.80%**
(one-sided 10 s guard) or 398/399 = 99.75% (two-sided); zero false positives
and one false negative at block 2 (board 142.93 s, probability 0.180). Raw
features are positive 5/5: nsd +0.152, 0.5–5 Hz +0.153, 0.1–0.5 Hz +0.074.
Operator block-order uncertainty (started right off vs 60 s pre-roll) is
resolved from the log: block 1 is 0/50 moving and block 2 is 49/50 — the
run followed the empty-first schedule. Full note:
`results/20261217_standalone_l1_live/ANALYSIS.md`; session
`data/20261217_1526_alternating_A/`.

The default live build starts a new capture on reset; use the 11-minute
protocol timer (or a 10-minute timer started at block 1, 1:00). SD cleanup and
current bench state are tracked in `STATE.md`.

## 6. Roadmap

**Must**
- Run a telemetry A/B check (default SD logging vs `LIVE_TELEMETRY=1`) and keep
  the live build separate from validated captures.
- Validate `/live` in a second room/arrangement with fresh 7 s transition + 5 s
  empty calibration; test the auto-reset on a board/powerbank reboot.
- Audit the SD card for any partial tag from setup boots and clean it.

**Should**
- Package the live demo for reuse: ESP IP discovery, opt-in logging, one-command
  launch, minimal-hardware quickstart.
- Drop or clearly mark the fixed int8 tile as reference-only (it false-alarmed
  during still-person marks; the adaptive score was correct).
- Add live/adaptive results (and the A/B outcome) to the thesis narrative.

**Could**
- Lower-latency 5 s-window or band-power detector; power/energy measurement.
- MQTT/webhook/Home Assistant integration for a local activity monitor.
- Optional L2b rearrangement or standardised walk-through capture.

**Won't now**
- More same L1/object-vs-empty data; spatial localisation, identity or gait
  claims from one link; PSRAM/OTA for this model.

## References (accessed 2026-12-16)

- [R1] "A Foundational Edge-AI Sensing Framework for Occupancy-Driven Energy
  Management in SMOs", MDPI, 2026. https://www.mdpi.com/2624-831X/7/1/25
- [R2] "STAR: A Privacy-Preserving, Energy-Efficient Edge AI Framework for
  Human Activity Recognition via Wi-Fi CSI...", Sensors 2026, 26(12), 3692.
  https://www.mdpi.com/1424-8220/26/12/3692
- [R3] "Wi-Fi Sensing Techniques for Human Activity Recognition: Brief Survey,
  Potential Challenges, and Research Directions", ACM Computing Surveys, 2025.
  https://dl.acm.org/doi/full/10.1145/3705893
- [R4] "ESP-Fi HAR: A low-power WiFi CSI dataset for Ad-Hoc IoT human activity
  recognition", 2026. https://www.sciencedirect.com/science/article/pii/S1570870526000582
- [R5] Espressif `esp-tflite-micro` / ESP-NN benchmarks, GitHub.
  https://github.com/espressif/esp-tflite-micro
- [R6] "TinyML on ESP32-S3: Running TensorFlow Lite Micro for Edge AI
  Inference", FSS Technology, 2026-04-24. https://fss.cc/tinyml-esp32-s3
- [R7] "TinyML in Practice: Engineering Methods and Performance Benchmarks for
  Compressing Deep Learning onto MCUs", Meta Intelligence, 2025-11-28.
  https://meta-intelligence.tech/en/paper-tinyml
- [R8] "A lightweight 2D CNN fusion model for CSI HAR..." IEEE APSCON 2025,
  DOI 10.1109/APSCON63569.2025.11144180.
- [R9] "Real-Time Performance Benchmarking of TinyML Models in Embedded
  Systems (PICO)", arXiv:2509.04721, 2025.
- [R10] "An Experimental Study of Split-Learning TinyML on Ultra-Low-Power
  Edge/IoT Nodes", arXiv:2507.16594, 2025.
- [R11] "Privacy Protection in WiFi Sensing via CSI Fuzzing", IEEE/ACM SEC
  2024, DOI 10.1109/SEC62691.2024.00045.
- [R12] "Privacy-preserving WiFi sensing in WSNs via CSI obfuscation",
  Computers & Security, 2025.
- [R13] IALR/csi-motion-detection, GitHub, 2026.
  https://github.com/IALR/csi-motion-detection
- [R14] "Wi-Fi Based Human Activity Recognition..." WiCNNAct, IEEE 2025,
  https://ieeexplore.ieee.org/document/11034978
- [R15] "A Tutorial-cum-Survey on Self-Supervised Learning for Wi-Fi Sensing",
  IEEE COMST 2025 / arXiv:2506.12052.
