# Wi-Fi CSI sensing on a single ESP32-S3

BEng thesis project. The question: **what can one ESP32-S3 infer about people and
objects in a room from Channel State Information taken from ordinary router
pings?** No second inference node, no modified AP, no CSI tool on the router.

## Background

Wi-Fi signals fill a room and reflect off everything in it, people included. A
receiver can measure how the channel to the transmitter is altered — subcarrier by
subcarrier, about a hundred times a second. That measurement is **Channel State
Information (CSI)**, and it turns ordinary Wi-Fi into a sensing modality: presence,
motion, even vital signs, without a wearable, a camera, or any cooperation from
the person. Working without a camera is also the privacy argument.

Most published systems need two or more devices, or a modified access point.
Detecting a *stationary* person with a single cheap receiver against a stock home
router is not established — the strongest open-source ESP32 implementation
explicitly declines to claim it. IEEE 802.11bf, the first Wi-Fi sensing standard,
reached final approval in 2025, which makes "what can commodity hardware actually
do?" a timely question rather than a solved one.

The long-term aim is **inference on the microcontroller itself**: a few-kilobyte
quantised model producing a decision on-device, so no raw CSI stream ever leaves
the chip. That is the Edge AI / TinyML argument — the measurement stream is
~44 KB/s, while a decision is a few bytes.

## Claim ladder

The work is a two-rung ladder plus one control. Failure at the higher rung
erases nothing below it.

| Rung | Claim | Status |
|---|---|---|
| **L1** | Detect human motion in the room | **detected** in the 2026-12-02 1200 s session (10/10 cycles, p < 1e−5 on gain-normalised temporal sd and 0.1–5 Hz band power; mean gain weak) and repeated untethered on the final powerbank rig (2026-12-16, 5/5 cycles, 0 gaps). Protocol: back-and-forth traverse at ~10 s per pass from the near-field mark to the far room edge, not a standardised steady walk-through (endpoint P1 120 cm in 2026-12-02; P1n 80 cm in 2026-12-16). |
| **L2** | Detect an object placed on the AP–ESP link (`empty_room ↔ object_in_zone`) | **within-session detection positive** in 4/4 object sessions, 5/5 cycles each, p ≤ 0.022; effect 0.6–7.3 dB. The empty baseline shifts ~9 dB between sessions, so an absolute threshold is not portable. Rearrangement (object A vs object B) is not yet tested. |

**Control C1 — stationary person vs empty room.** With the node 260 cm from the
AP and both antennas at 88 cm, a stationary person standing **120 cm from the
node** (P1) perturbs the link by ~1 dB, predominantly as a frequency-flat gain,
which is *below the link's own 2.2 dB/10 min drift*. At **80 cm from the node**
(P1n) the same person produces a sign-stable ~1.1 dB shadow: 10/10 cycles
negative across two days, sign p = 0.002. This is **not** a claim rung. It is
the control that proves the near-field detector responds to a large body; L2
asks whether it also responds to a moved object. If it does, the detector is an
**environmental-change detector**, not a person-specific one. That distinction
is the point of the thesis now.

The **260 cm is always the node↔AP link length, never the node↔person
distance.** The controlled person/object positions are P1 (~120 cm from the
node) and P1n (80 cm from the node).

**L2 object result (2026-12-01).** Four complete sessions: wooden chair at
80 cm **−1.57 dB**, paper bag at 80 cm **+0.63 dB**, metal bottle at 80 cm
**+5.61 dB**, and the same wooden chair at 120 cm **+7.31 dB**. Every session is
5/5 cycles, p ≤ 0.022. The empty baseline moved by **~9 dB across the evening**,
so an absolute threshold is not portable; use a relative gain or shape distance
to a fresh empty baseline. The chair at 80 cm is comparable to the stationary
person at 80 cm (−1.19 dB): L2 is **environmental-change detection**, not
person-specific detection. Full note:
`results/20261201_object_probe/ANALYSIS.md`.

**L1 motion result (2026-12-02).** One 1200 s capture, 10 cycles. The person
made a back-and-forth traverse from P1 (120 cm) to the far room corner at ~10 s
intervals. Motion separates from empty **10/10 cycles** on gain-normalised
temporal sd (+0.042, t = 16.47), 0.5–5 Hz band power (+0.043, t = 11.04), and
0.1–0.5 Hz band power (+0.065, t = 15.04), all p < 1e−5. Mean gain moves only
−0.155 dB (9/10). A **10 s sliding window** is enough for perfect separation;
2 s is not. Full note: `results/20261202_l1_motion/ANALYSIS.md`.

**Edge AI and retrospective visualisation (2026-12-16).** A 9–8–1 int8
TFLite Micro MLP runs on the ESP32-S3 from a 10 s window of on-device 1 Hz
features (2,264 B model, 1,004 B tensor arena, 21.7 µs/inference). Trained on
the 2026-12-02 session, it reaches **100%** on the held-out 2026-12-16
standalone windows (310/310; 155 empty / 155 moving). The logger writes compact
1 Hz `decision_<epoch>.csv` logs, and a single local retrospective viewer
plays any session (`python3 tools/radar_app.py` → http://127.0.0.1:8765/;
one app auto-discovers all past/future captures, with polar subcarrier
activity, timeline and waterfall). An experimental adaptive live page
(`/live`) can stream 1 Hz features from the board when built with
`LIVE_TELEMETRY=1` and the server is given `--live-host <esp-ip>`; it
calibrates an empty-room baseline for the current room and shows adaptive
activity confidence. Real-world use cases
(privacy-preserving occupancy/energy management, ambient activity/change
monitoring, untethered edge nodes), the 2025–2026 Edge AI/TinyML context and
the roadmap are in `docs/edge_ai_radar.md`.

**L1 standalone repeat (2026-12-16).** A complete 5-cycle untethered run on the
final powerbank rig (10 blocks, **0 sequence gaps**, 100.1 Hz) used the same
back-and-forth traverse class from **P1n (80 cm)** to the other room edge at
~10 s per pass. Motion separates from empty **5/5 cycles** on nsd (+0.103,
t = 19.98, p = 3.7e−5), 0.5–5 Hz band power (+0.118, t = 33.60, p < 1e−5), and
0.1–0.5 Hz band power (+0.090, t = 17.00, p = 7.0e−5); mean gain is flat
(−0.014 dB, n.s.). The near-field endpoint difference (P1 vs P1n) is recorded
geometry, not a different methodology. Full note:
`results/20261216_standalone_l1_powerbank/ANALYSIS.md`.

**Live on-device TinyML L1 (2026-12-17).** First live (non-replay) capture on
the final powerbank rig: 66,004 records, 2 pre-roll gaps, live `decision.csv`
645 rows. The on-device int8 model scores **497/498 = 99.80%** on guarded
windows (one false negative, zero false positives); raw features are 5/5
positive (nsd +0.152, 0.5–5 Hz +0.153, 0.1–0.5 Hz +0.074). Block-order
uncertainty was resolved from the log (block 1 0/50 moving, block 2 49/50):
the run followed the empty-first 60 s pre-roll. Full note:
`results/20261217_standalone_l1_live/ANALYSIS.md`.

> **Correction (2026-11-28).** The CSI buffer reports 64 slots but only **52 are
> real subcarriers** (slots 0 and 27–37 are always zero). Earlier analyses
> included the zeros, which inflated the shape correlations and produced the too
> strong "frequency-flat, CSI adds nothing" claim. The tools now mask the null
> slots. See `results/20261128_detection_limits/ANALYSIS.md`.

## Where things are

| Path | What it is |
|---|---|
| `STATE.md` | rolling status: current milestone, rig config, known issues, next action |
| `RESEARCH.md` | frozen claim ladder and RQ wording |
| `repository_and_data_discipline.txt` | mandated layout and data rules |
| `firmware/` | what is flashed: pinned esp-csi commit, the one local change, rebuild steps |
| `tools/` | capture, cueing and analysis scripts (table below) |
| `data/` | **metadata** for every capture: protocol, stats, integrity manifest, clock sidecar |
| `sessions/INDEX.md` | generated index of every session and its status |
| `results/` | analysis write-ups, one folder per investigation |
| `docs/` | floor plan (`layout.md`), the L2 object-test protocol (`object_test.md`), the standalone-device plan (`standalone_device.md`), the Edge AI/TinyML + visualisation plan (`edge_ai_radar.md`), and rig documentation |

## Read this first

1. `STATE.md` — where the project stands right now
2. `RESEARCH.md` — what is actually being claimed
3. `results/20261128_detection_limits/ANALYSIS.md` — corrected detection limits,
   the null-subcarrier bug, and the TinyML evaluation
4. `results/20261201_object_probe/ANALYSIS.md` — the four L2 object sessions
   and the cross-session baseline limit
5. `results/20261202_l1_motion/ANALYSIS.md` — the L1 motion result and the
   10 s window constraint; figures in `results/figures/`
6. `results/20261126_alternating_probe/ANALYSIS.md` — the first alternating runs
   (read the correction banner first)
7. `docs/layout.md` — the room, the floor marks (P1 and P1n), and which numbers
   are measured
8. `docs/object_test.md` — the L2 object/furniture test, step by step

## What is deliberately not in git

Raw CSI is ~150 MB per hour (the 6 h 23 m soak is 960 MiB). None of it is
committed:

- `data/**/*.csv`, `results/**/*.log` are gitignored, with two metadata
  exceptions: the 1 Hz `*_clock.csv` alignment sidecar (~20 KB each) and the
  alternating `schedule.csv` block boundaries. Both are small, carry no MAC, and
  are needed to re-align or re-analyse a session on a fresh clone
- `sdkconfig` is gitignored because it contains the Wi-Fi password
- Live telemetry (`results/**/*.jsonl`) and per-second activity traces
  (`data/**/decision*.csv`, `results/**/decision*.csv`) stay local. The repository
  includes summaries such as `results/live_demo/ANALYSIS.md`.

## If you clone this repo

```bash
git config core.hooksPath .githooks   # blocks MAC addresses and the SSID
```

The hook is committed; the deny-list it optionally reads is not. Raw captures also
contain the access point's MAC in every row, which is why they stay out of git.

The repository is therefore ~600 KB of text: tooling, protocols, statistics and
analysis. Raw captures live on the rig machine and are catalogued by
`sessions/INDEX.md` with a SHA-256 manifest per session.

## Running a capture

On the PC:

```bash
./tools/record_session.sh --label alternating --alternate 60 --cycles 5 \
    --condition-a empty_room --condition-b person_in_zone_static \
    --distance-cm 260 --height-cm 88 \
    --subject-distance-cm 120 --position-text "P1 (120 cm from the node)"
```

For the L2 object test, swap condition B and put the object identity in the
notes:

```bash
./tools/record_session.sh --label alternating --alternate 90 --cycles 5 --guard 20 \
    --condition-a empty_room --condition-b object_in_zone \
    --distance-cm 260 --height-cm 88 \
    --subject-distance-cm 80 --position-text "P1n (80 cm from the node)" \
    --notes "wooden chair, 45x45x90 cm, same orientation"
```

This writes `data/<YYYYMMDD>_<HHMM>_alternating_A/`, prints a countdown so you can
leave the room, and records under tmux. It ends by itself, appends the capture
statistics to `session.md`, and writes `manifest.sha256`.

From a phone in Termux, `tools/phone/record_remote.sh` launches the above over SSH
and then cues the blocks on screen (terminal only — no Termux:API). It accepts
the same condition, position, distance and notes arguments.

## Analysing

```bash
python3 tools/index_sessions.py                 # refresh sessions/INDEX.md
python3 tools/probe_alt.py data/<session>       # paired deltas, shape-vs-gain
python3 tools/probe_motion.py data/<session>    # L1 nsd + 0.1-5 Hz band power
python3 tools/plot_results.py                   # regenerate results/figures/
```

## Tools

| Script | Purpose |
|---|---|
| `record_session.sh` | start a labelled capture; writes protocol + stats + manifest |
| `capture_serial.py` | serial → file worker, called by the above; verbatim bytes |
| `phone/record_remote.sh` | Termux: launch over SSH and cue the blocks on screen |
| `probe_alt.py` | analyse **one** alternating recording (gain/shape) |
| `probe_motion.py` | L1 motion features: `nsd`, 0.5–5 Hz and 0.1–0.5 Hz band power |
| `plot_results.py` | generate the figures in `results/figures/` |
| `parse_standalone.py` | convert the standalone `csi_<epoch>.bin` to the PC CSV format |
| `check_standalone.py` | validate a standalone capture: seq gaps, feature rows, clock |
| `probe_l3.py` | compare **two separate** sessions — legacy two-session comparison |
| `report_limits.py` | per-block and per-cycle detection-limit tables (CSV) |
| `csi_common.py` | shared loader and the 52-of-64 valid-subcarrier mask |
| `render_plan.py` | ASCII floor plan from `docs/layout-source.json` |
| `index_sessions.py` | regenerate `sessions/INDEX.md` |
| `radar_app.py` | local server for retrospective playback (`/`) and experimental live telemetry (`/live`, `--live-host`); `--root` also lists SD dump folders (`csi_<tag>.bin` + `schedule_<tag>.csv`) |
| `radar_viewer.html` / `radar_live.html` | single retrospective frontend / experimental adaptive live frontend |
| `replay_tinyml.py` | host mirror of the on-device feature/model pipeline |
| `train_l1_tinyml.py` | train/export the 9–8–1 int8 TFLite Micro model |
| `serial_sd_dump.py` | serial SD list/dump/cleanup receiver |
| `eval_adaptive_live.py` | offline simulation of the adaptive live score on labelled sessions |

## Pinned versions

ESP-IDF v5.3.6, esp-csi `8633d67`, GCC 13.2.0. Do not upgrade mid-campaign: a
toolchain change is a rig change, and the empty baseline must be re-recorded. The
full pin list lives at the top of `STATE.md`.

## Data availability

The repository carries everything needed to reproduce the analysis: capture code,
session protocols, per-session statistics, SHA-256 manifests and the 1 Hz clock
sidecars. The raw CSI itself is **not** published — it is ~150 MB per hour, and
every row carries the access point's hardware address. Raw captures are retained
by the author and can be shared on request for examination.

## Ethics

The only human subject is the author. No cameras, no third-party participants, and
no personal data beyond the author's own occupancy of the room. Access point
identifiers were replaced with opaque labels for publication, and a pre-commit hook
blocks hardware addresses from being added in future.

## Licence

- **Code and tooling** (`tools/`, `firmware/`): MIT — see `LICENSE`.
- **Documentation and written analysis** (`README.md`, `STATE.md`, `RESEARCH.md`,
  `docs/`, `results/`, `sessions/`): CC BY 4.0 — see `LICENSE-docs`.
