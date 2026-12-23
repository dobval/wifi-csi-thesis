# STATE

_Dashboard, updated 2026-12-23. Detailed evidence lives in the linked notes._

## Snapshot
- **Project:** single-link Wi-Fi CSI sensing on an AP ↔ ESP32-S3 link. Thesis claims are
  **L1 human motion** and **L2a within-session object placement/removal detection** on frozen
  captures; C1 is a control, not a claim rung.
- **Rig:** placement A; measured geometry 260 cm AP ↔ node, 88 cm antenna height, P1 120 cm and
  P1n 80 cm from the node. Details: `docs/layout.md`.
- **Bench state (2026-12-23):** ESP is on the powerbank running the continuous live-demo
  firmware (`LIVE_TELEMETRY=1`, `LIVE_SKIP_SD=1`, no SD writes). Source defaults are normal
  (`LIVE_TELEMETRY=0`, `LIVE_SKIP_SD=0`, `SD_DUMP_MODE=0`, `REPLAY_TAG=""`,
  `SD_CLEANUP_TAGS=""`). The `/live` server is stopped.
- **Live logs:** `results/live_demo/live_session.jsonl` (two 2026-12-23 test runs, with marks);
  summary in `results/live_demo/ANALYSIS.md`. Restart server with
  `python3 tools/radar_app.py --live-host <esp-ip>` and open `http://127.0.0.1:8765/live`.

## Status
| Area | Current status | Evidence |
|---|---|---|
| C1 static person, 80 cm | 10/10 negative cycles over two days (sign p = 0.002); ~−1.1 dB; **not person-specific**, not a claim rung | `results/20261128_detection_limits/ANALYSIS.md` |
| L2a object change, within session | Positive in 4/4 sessions, 5/5 cycles each, p ≤ 0.022; effect 0.6–7.3 dB; needs relative fresh-empty baseline (empty drift ~9 dB) | `results/20261201_object_probe/ANALYSIS.md` |
| L2b rearrangement (A ↔ B) | Not measured | — |
| L1 motion | Positive 5/5 pairs; standalone repeats 2026-12-16 and 2026-12-17; 10 s window required (2 s is weak); supports motion in room, not gait/direction | `results/20261202_l1_motion/`, `results/20261216_standalone_l1_powerbank/`, `results/20261217_standalone_l1_live/` |
| On-device TinyML | 9–8–1 int8 MLP: 2,264 B model, 1,004 B arena, 21.7 µs/inference. Replay 100% on matched guarded windows; live 2026-12-17 **497/498 = 99.80%** (one-sided 10 s guard) / 398/399 = 99.75% (two-sided) | `results/20261216_tinyml_l1/ANALYSIS.md`, `results/20261217_standalone_l1_live/ANALYSIS.md` |
| Retrospective viewer | Single reusable app: `tools/radar_app.py` + `tools/radar_viewer.html`; auto-discovers `data/` sessions and decision logs; no per-recording HTML | `docs/edge_ai_radar.md` |
| Experimental `/live` | Adaptive room-calibrated activity score: 7 s transition + 5 s empty baseline, then 10 s rolling nsd; room-A only. 2026-12-23 marks: arm 0.957, still ×3 0.165/0.141/0.122, P1 0.823, P1n 0.843. Fixed int8 tile is not adapted and false-alarmed during still marks (0.82–0.996) | `results/live_demo/ANALYSIS.md`, `tools/radar_live.html` |
| SD maintenance | Serial dump/cleanup works (`SD_DUMP_MODE`, `tools/serial_sd_dump.py`). Boot artifacts `1797514706` and `1797515395` deleted 2026-12-22 (`CLEANUP_DONE,10,10,0`; `/sdcard/cleanup.log`, 681 B) | `docs/edge_ai_radar.md`, `results/cleanup_tags.txt` |

## Rig and build facts
- **Board:** ESP32-S3-DevKitC-1 clone, WROOM-1 N16R8, 16 MB flash, 8 MB octal PSRAM (unused).
  Flash: factory app 4 MB @ 0x10000. Console baud 921600.
- **Ports:** `COM` = CH343 USB-UART bridge → `/dev/ttyACM0`; native `USB` (GPIO19/20) is unused.
  Both Type-C ports can power the board; do not plug both in at once or parallel PC + powerbank
  5 V supplies. Never use GPIO35–37 (octal PSRAM); SPI/SD pin map is in
  `firmware/standalone/README.md`.
- **Wi-Fi:** dedicated 2.4 GHz SSID (`ssid_1` in tracked files), channel 6, 20 MHz,
  802.11n-only, AP/client isolation off. Credentials live only in gitignored `sdkconfig`.
- **Toolchain:** ESP-IDF v5.3.6, esp-csi `8633d67`, GCC 13.2.0. Analysis needs Python 3 with
  numpy; training/replay needs TensorFlow (see `tools/train_l1_tinyml.py`). Do not upgrade
  mid-campaign without re-baselining.
- **Firmware pins:** `REPLAY_TAG=""` (live capture); `SD_DUMP_MODE=0`; `SD_CLEANUP_TAGS=""`.
  Demo build sets `LIVE_TELEMETRY=1` and `LIVE_SKIP_SD=1` (continuous, no SD logging/no
  11-minute stop). Labelled captures must use the default build.

## Data and repository rules
- Raw captures (~150 MB/h) are gitignored; keep `manifest.sha256` in every session. `*.csv`
  is `-text` in `.gitattributes`.
- **Publication hygiene:** raw CSV rows contain the real AP BSSID; never push raw captures.
  Use opaque labels (`ap_1`, `ssid_1`); `.githooks` block addresses in tracked metadata.
- Use the **52-valid-subcarrier mask** from `tools/csi_common.py` (64 reported slots; 0 and
  27–37 are null). Averaging all 64 inflates shape correlations.
- Every session must carry `session.md`, `PROVENANCE.md`, `capture.env`/schedule metadata;
  fix stale schedule labels in metadata only, never alter raw files.
- One serial reader only; capture lock `/tmp/esp32_csi_capture.lock` must not be deleted.

## Known caveats / gotchas
- **Between-session drift dominates absolute levels:** pair blocks within a session; use a
  fresh empty baseline for object/live detection. RSSI alone separated two empty sessions.
- **P1 ≠ P1n:** P1 ≈120 cm, P1n 80 cm from the node; never pool. Old 11-27/28 session headers
  say P1 but `PROVENANCE.md` corrects them to P1n. `data/20261201_2002` is mislabeled P1n
  (actually P1) and baseline-confounded → provisional.
- **L1 protocol:** near-field ↔ far-edge traverse (~10 s), not a standardised walk-through;
  no gait/direction claims. Rows are CRLF-terminated; strip `\r` before `json.loads`.
- **SD is marginal:** rail ~3.0–3.09 V (earlier ~3.22 V), 4 MHz SPI clock only; keep card
  seated and check seating if mount fails. Do not enable 10 MHz without decoupling.
- **Live prototype:** adaptive score is room-A evidence only; fixed-model tile is reference
  only; telemetry shares the Wi-Fi radio and is not yet A/B-tested against normal captures.
  Long-stationary occupants can slowly enter the adaptive baseline.

## Next action (MoSCoW)

**Goal** — Determine how reliably one ESP32-S3 detects movement in unfamiliar rooms
with minimal calibration and local processing. Keep the existing L1 and L2a results frozen.

**Must**
1. **Compare three detectors** on identical guarded windows from existing L1 captures.
   Fit a fixed threshold on Dec 2 only, compare it with the frozen int8 MLP and adaptive
   score on Dec 16–17, and report errors by session. Document calibration inputs and
   distinguish retrospective results from new tests.
2. **Measure false alarms** on existing empty, stationary-person and static-object recordings.
   Add labelled intervals with disturbances such as a fan or opening door. Report false
   alarm episodes per hour, observation duration and longest false alarm by condition.
3. **Test transfer to two additional rooms.** Freeze all detector settings before testing.
   Run the threshold and MLP unchanged. Allow the adaptive detector its standard 7 s
   transition and 5 s empty calibration. Use labelled quiet and moving intervals, record
   geometry, and report per-room sensitivity, specificity and onset delay without retraining.
4. **Document the deployment decision.** Compare detection errors, latency, CPU time and
   peak RAM for the embedded pipeline. Distinguish model inference time from end-to-end
   response. Provide reproducible scripts, build settings, figures and failure cases in
   `docs/edge_ai_radar.md` and the thesis. State when no detector is reliable enough.

**Capture and demo prerequisites**
- Before new labelled captures, audit the SD card for the possible partial 2026-12-23 boot
  tag, restore the default firmware (`LIVE_TELEMETRY=0`, `LIVE_SKIP_SD=0`,
  `SD_DUMP_MODE=0`) and record provenance.
- Before relying on Wi-Fi telemetry for evaluation, compare telemetry off vs connected and
  streaming with SD logging enabled in both runs. If shifts exceed normal repeatability,
  keep telemetry demo-only. Verify recalibration after a board reboot or powerbank switch.

**Should**
- If calibration improves transfer, port the adaptive score to the ESP32-S3 and verify
  agreement with the host implementation on the same recordings.
- Provide a local demo with a visible sensing indicator, an easy way to stop sensing and
  opt-in logging. Label the adaptive output as an activity score and the fixed MLP as a
  reference. Document setup, consent and sensing beyond the intended room.

**Could**
- **Coarse HAR feasibility study** — distinguish quiet, seated movement and walking.
  Train in one room and test in another. Report a confusion matrix and per-class recall.
  Expand only if seated movement and walking remain distinguishable in the unseen room.
  Otherwise document the limitation and stop.
- Evaluate shorter windows if measured onset delay limits use. Measure power draw if needed
  for standalone deployment.

**Won't**
- Repeat existing L1 or object-vs-empty captures without a new research question.
- Expand to large-scale HAR, new radar hardware, multiple nodes or more complex models
  without evidence that the current approach needs them.
- Claim occupancy from silence, fall detection, medical utility, identity, gait, breathing,
  spatial localisation or inherent privacy from camera-free operation.
- Add MQTT, Home Assistant or unrelated dashboard features before reliability is established.
- Add video or breathing captures, PSRAM/OTA for the current model, or privileged changes.

## Label taxonomy (settled 2026-12-01)
`empty_room` (verified empty), `object_in_zone` (known object at P1/P1n; no person),
`person_in_zone_static` (C1), `person_in_zone_moving` (L1), `person_out_of_zone` (person on
sofa off the link, hard negative). Labels describe ground-truth geometry/occupancy; object
attributes and `fidgeting` go in notes, not classes. Retired: `static_person_between_APs`,
`no_people_between_APs`.

## Blockers
None.
