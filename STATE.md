# STATE

## Current milestone
**Ladder revised (2026-12-01).** The active ladder is **L1 human motion** and **L2
object/furniture rearrangement** (`empty_room ↔ object_in_zone`). The old L3
"stationary human vs empty room" is now **Control C1**, not a claim rung. L2 breathing and
all video recordings are dropped. The ESP is a station, so the link is the **AP–ESP link**,
not "between two APs".

**Control C1 (stationary person).** Two 80 cm near-field alternating runs (2026-11-27,
2026-11-28) give **10/10 negative cycles** across two days, sign test p = 0.002. The
stable-regime effect is **~−1.1 dB**; the person at P1 (**120 cm from the node**) remains a
negative (+0.8 dB, p = 0.23). The **260 cm is always the node↔AP link**, never the person
distance. C1 shows the near-field detector responds to a large body; it does **not** show the
detector is person-specific. That is exactly what L2 now tests.

**L2 is measured (2026-12-01, frozen).** Four complete object sessions at P1n/P1:

| session | object | position | effect (object − empty) | t (4 df) | sign |
|---|---|---|---|---|---|
| 1802 | wooden chair | 80 cm | **−1.57 dB** (sd 0.26) | t = −13.32, p = 0.0002 | 5/5 |
| 1829 | paper bag | 80 cm | **+0.63 dB** (sd 0.39) | t = +3.66, p = 0.022 | 5/5 |
| 1901 | metal bottle on chair | 80 cm | **+5.61 dB** (sd 0.68) | t = +18.48, p = 0.0001 | 5/5 |
| 2002 | same wooden chair | 120 cm | **+7.31 dB** (sd 0.75) | t = +21.82, p < 0.0001 | 5/5 |

**L2a (supported): within-session object placement/removal detection.** The empty baseline
moved **~9 dB across the evening** (gain 23.0 → 14.1 dB; RSSI −37.3 → −45.6 dB), so an
absolute threshold is not portable. A detector must be relative to a fresh empty baseline and
sign-agnostic. The chair at 80 cm is comparable to C1 at 80 cm (−1.19 dB): the detector is an
**environmental-change detector**, not person-specific.

**L2b (not yet measured): rearrangement.** The current contrast is object vs empty, not
object-at-A vs object-at-B. A true "rearrangement" claim needs the same object at two
positions. The 2002 120 cm result is also baseline-confounded (empty-empty shape correlation
0.274; pairwise values as low as −0.50), so treat it as provisional. Full note:
`results/20261201_object_probe/ANALYSIS.md`.

**L1 is measured (2026-12-02, frozen).** One complete 1200 s motion session, 10 cycles:
`person_in_zone_moving` (person shuttles through P1 and back to the farthest corner at ~10 s
intervals) vs `empty_room`. Motion separates 10/10 cycles on all dynamic features:

| feature | motion − empty | t (9 df) | sign |
|---|---|---|---|
| gain-normalised temporal sd | **+0.0416** | t = +16.47, p < 1e−5 | 10/10 |
| 0.5–5 Hz band power | **+0.0431** | t = +11.04, p < 1e−5 | 10/10 |
| 0.1–0.5 Hz band power | **+0.0647** | t = +15.04, p < 1e−5 | 10/10 |
| mean gain | −0.155 dB | t = −4.74, p = 0.0011 | 9/10 |

A **10 s sliding window** is enough for perfect separation; 2 s is weak (|AUC−0.5| 0.31 vs
0.50). The protocol is a shuttle, not a steady walk-through; a standardised walk-through is
optional. Full note: `results/20261202_l1_motion/ANALYSIS.md`; figures in `results/figures/`.

**Standalone logger: storage working on a 16 GB card (2026-12-09).**
`firmware/standalone/` builds, flashes, and writes to microSD on Rig A. The
original 512 GB SDXC card was defective (`f3probe` confirmed): it mounted and
read, but locked up on the first multi-megabyte write and needed a full power
cycle. A **16 GB FAT32** card sustains 100 Hz / ~28 KB/s. Fixes found during
bring-up: enable FATFS long file names (`csi_<epoch>.bin` is not 8.3), call
`fsync()` once per second (`fflush` alone left a 0-byte file after reset), log
open errno, stop the writer cleanly on write failure, and monitor the SD socket
rail through a 10 kΩ/10 kΩ divider into GPIO4 (ADC1_CH3). Verified soak:
**40,423 records, 403.1 s, 100.3 Hz, 0 sequence gaps**, 375 feature rows, 0
non-finite; rail ~3.22 V with brief 2.66–3.0 V dips. Decoupling (100 nF +
10 µF) is still not fitted, so stay at 4 MHz. The pre-fsync 10-min soak wrote
17.3 MB but left a **0-byte** directory entry; do not use those files. Full
note: `results/20261209_standalone_soak/VERIFICATION.md`.

**Standalone C1 repeat (2026-12-10, untethered).** First labelled standalone
run: 5 cycles × 60 s, block 1 fixed at **60 s after reset**, two-sided 10 s
guard. 66,400 records, 662.8 s, 100.2 Hz; 3 ring-drop gaps, all outside the
measured windows; 620 feature rows, 0 non-finite. Paired subject − empty:
**−2.00 dB** (sd 0.52, t = −8.59, p = 0.0010, **5/5 negative**); RSSI −1.96 dB
(5/5, p = 0.00011); nsd not significant. The subject position is confirmed **P1n (80 cm)**. The alternating empty
blocks are the fresh within-session baseline. A separate wall-charger
empty-only baseline also exists (below); a powerbank re-taping would require
another. The rig change (wall charger, no PC cable, SD module) still means
these numbers are not directly comparable to the PC-powered C1. The clone's labelled RGB LED
did not respond reliably at 3.3 V data; use the phone timer, not the LED. Full
note: `results/20261210_standalone_c1/ANALYSIS.md`.

**Standalone empty-only baseline (2026-12-10).** A separate empty-room capture
followed the C1 repeat: 66,217 records, 662.3 s, 100.0 Hz, 4 ring-drop gaps
(~198 s and ~281 s), 613 feature rows, 0 non-finite. After a 10 s start guard:
gain **20.49 dB** (sd 0.25), RSSI **−44.74 dBm** (sd 0.29), nsd 0.188; drift
−0.062 dB/min (~−0.69 dB over 11 min). The alternating run's empty blocks
averaged 22.08 dB / −43.05 dBm, so the absolute empty level moved by
**−1.6 dB** between the two captures. The firmware's alternating schedule was
not followed (nobody entered); `schedule.csv` relabels all blocks
`empty_room`, with `schedule_firmware.txt` and `PROVENANCE.md` preserving the
original. A 10 s start guard is used; adding an end guard up to 60 s changes
the mean by <0.03 dB and the last 40 s is flat, so the drift is not a walk-in
artefact. The captures are ~33 min apart and the C1 empty blocks themselves
fall 23.38 → 21.76 dB, so the −1.6 dB difference is consistent with slow
channel/AGC drift. Use this baseline for cross-session context only;
within-session pairing remains mandatory. Full note:
`results/20261210_standalone_empty/ANALYSIS.md`.

**Standalone C1 on the final powerbank rig (2026-12-11).** ESP not moved; P1n
(80 cm) unchanged. MB102 removed, SD 3V3 now from the ESP 3V3 rail, ESP on a
hama powerbank (phone-app 4.3 V, ~1.0 A / 4.4 W into the phone after 30 s; PNY
4.3 V, ~0.48 A / 2.1 W). 66,168 records, 659.2 s, 100.4 Hz, 3 gaps at board
~50 s and ~63.8 s (outside the guarded blocks), 612 feature rows, 0
non-finite. **10 s start guard** (transitions are the first 10 s of each
block): gain **+0.865 dB** (sd 0.68, t = 2.84, p = 0.047, **5/5 positive**);
nsd **−0.103** (sd 0.018, t = −12.68, p = 0.00022, **5/5 negative**); RSSI
+0.46 dB (n.s.). The **gain sign flipped** vs the wall-charger C1 (−2.00 dB),
while the nsd drop is stronger and very consistent. Cause: the power/ground
topology changed (MB102 removed, SD on ESP 3V3, powerbank) plus the day's
multipath; a body can add or remove a multipath component, so the gain sign is
not portable, but the channel-stabilisation (nsd) signature is. The 4.3 V
powerbank reading is below USB spec; the hama bank completed 11 min but is
marginal for long L1 runs. Full note:
`results/20261211_standalone_c1_powerbank/ANALYSIS.md`.

A **correctness bug was found and fixed**: the CSI buffer reports 64 slots but only **52 are
real subcarriers** (slots 0 and 27–37 are always zero). Every earlier feature included the
zeros, which inflated the shape correlations and produced the too strong "frequency-flat, CSI
adds nothing" claim. `tools/csi_common.py` now masks the null slots; the shape numbers in
`results/20261126_alternating_probe/ANALYSIS.md` are superseded. The gain-level result and the
drift warning stand. At 80 cm there is a measurable frequency-selective component on 11-27
(across-condition shape distance 0.97 dB vs 0.53–0.58 dB drift), but it is not yet reliable and
the 11-28 repeat has a 2.5 dB baseline step. RSSI still ties CSI gain. Full note:
`results/20261128_detection_limits/ANALYSIS.md`.

Earlier history: on-hardware bring-up complete (2026-11-24); 6 h 23 m soak audited (zero lost
rows); six labelled 300 s sessions recorded 2026-11-25. The session-level design is
drift-limited — two empty sessions separate as strongly as empty vs person — so the unit of
analysis moved inside a single recording. See `results/20261125_l3_probe/ANALYSIS.md`.

## Rig geometry (placement A)
| Item | Value |
|---|---|
| AP ↔ node distance | **260 cm** (tape, written down by the operator) |
| Both antennas height | **88 cm** above floor |
| Node | bare board, on-module PCB antenna, non-metal surface |
| Mount | **taped down** — position committed for the whole soak |
| In-zone position (P1) | **~120 cm from the node** on the node–AP line (operator measurement; geometric mid-point 130 cm); **marked on the floor**, subject **stands** there (no chair) |
| Near-field position (P1n) | **80 cm from the node** on the node–AP line; subject **stands**; used 2026-11-27 and 2026-11-28 |
| Out-of-zone position (P3) | **on the sofa**, far side, well off the node–AP line; subject **sits** |
| Cable handling | USB broken **at the PC end only**, never at the board |
| Measured RSSI at this geometry | mean **−38.2 dBm** (range −32 … −52) |
| Room | 760 × 520 cm, node against the left wall in front of a 324 cm window, AP against the top wall |
| Floor plan | `docs/layout.md`, generated from `docs/layout-source.json` by `tools/render_plan.py` |

Distance and height are measured floor-to-floor with a tape and must be re-measured
(not estimated) after any movement of the rig. Taping and PC-end-only cable breaks
are protocol, not preference: the PCB antenna is parasitically coupled to the USB
cable, so breaking the cable at the board end changes the static channel.

**P1 and P1n are different conditions.** P1 is **~120 cm from the node** (the
geometric mid-point of the 260 cm link is 130 cm); P1n is 80 cm from the node.
The 11-27 and 11-28 runs used P1n, but their auto-generated
`session.md`/`cues.txt` still say "P1 (marked mid-point)". The per-session
`PROVENANCE.md` files record the correction; `docs/layout.md` defines both.
Never pool them. **The 260 cm is the node↔AP link, never the node↔person
distance.**

**The only distances used are tape/operator measurements: 88 cm node height,
88 cm AP height, 260 cm node ↔ AP, 120 cm node → P1, and 80 cm node → P1n.**
The 260 cm is the **link length**, not the person distance. Everything else in
`docs/layout.md` is a proportional sketch from the room planner and must not be
used to derive distances. In particular the planner's "AP" and "ESP32" markers
are text-label positions, offset so the words do not overlap the drawing — the
361 units between them is the distance between two labels, not between two
objects.

## Pinned versions
| Item | Pin | Location |
|---|---|---|
| ESP-IDF | **v5.3.6** (LTS, commit `79e3454c68248bd7d881721c9b2e94561378a8ce`) | `~/esp/esp-idf` |
| esp-csi | master @ `8633d67152db2808f141cc1595970aa9cf406045` (2026-04-22) | `~/esp/esp-csi` |
| Xtensa toolchain | esp-13.2.0_20250707 (GCC 13.2.0) | `~/.espressif` |
| Python env | idf5.3_py3.11_env (Python 3.11.5) | `~/.espressif/python_env` |
| Rig A board | ESP32-S3-DevKitC-1, WROOM-1 **N16R8** (16 MB flash, 8 MB octal PSRAM), 2× USB-C | on bench |
| Rig B board | same model — spare / `csi_send` diagnostic partner | unused |

Do not upgrade these mid-campaign; a toolchain change is a rig change (re-record empty baseline).

## Environment
- Debian (forky/sid), CMake 4.3.4, ninja 1.13.2.
- Activate in any shell: `get_idf` (alias in `~/.bashrc` → `. ~/esp/esp-idf/export.sh`).
- User is in `dialout` (serial access; re-login if a shell predates the change).

## Repository
- Git-initialised 2026-11-24, branch `main`, local identity `dobval <100198047+dobval@users.noreply.github.com>`.
- Tracked: `STATE.md`, `RESEARCH.md`, `repository_and_data_discipline.txt`, `firmware/`, `tools/`,
  `data/`, `sessions/`, `results/`, `docs/`.
- Ignored: ESP-IDF build artifacts (`build/`, `managed_components/`, `*.bin`), per-machine
  `sdkconfig*` (holds Wi-Fi credentials), Python caches, `.vscode/`.
- `*.csv` is marked `-text` in `.gitattributes` so raw captures are never line-ending-normalised.
- **Publication hygiene (2026-11-27).** The repository is prepared for a public remote. Across
  all commits: the AP BSSID and SSID are opaque labels (`ap_1`, `ssid_1`) rather than hashes —
  a hash of a MAC is still testable against a candidate list of nearby BSSIDs; the LAN address
  is `192.168.1.x`; absolute paths are `<repo>`; the operator line is `operator@workstation`;
  and every commit is authored as `dobval <100198047+dobval@users.noreply.github.com>`.
  `record_session.sh` writes only the opaque label, and `.githooks/pre-commit` plus
  `.githooks/commit-msg` refuse MAC addresses and anything in the local deny-list. Enable with
  `git config core.hooksPath .githooks`.
  This is a **documented exception to the append-only rule** for `data/`: scripted,
  date-stamped rewrites, not hand edits, touching metadata only — never `csi.csv`, so every
  `manifest.sha256` still verifies.
- **The untracked raw captures still contain the real BSSID**: every `csi.csv` row carries it
  and the 6 h soak log contains it 2.3 million times. They are gitignored and must never be
  pushed to a public remote.

## Hardware / rig A
- ESP32-S3-DevKitC-1 clone, WROOM-1 N16R8, chip rev v0.2, 240 MHz. On-module PCB antenna
  (no IPEX); no external antenna.
- **COM port = CH343 USB-UART bridge (`1a86:55d3`) → `/dev/ttyACM0`.** The CH343 uses the
  CDC-ACM class driver, so it enumerates as `ttyACM*`, **not** `ttyUSB*` (this differs from the
  CH340/CP210x guidance in most tutorials). Stable path:
  `/dev/serial/by-id/usb-1a86_USB_Single_Serial_5D33086450-if00`.
- Second USB-C port = ESP32-S3 native USB-Serial-JTAG (GPIO19/20), would appear as `/dev/ttyACM1`
  (`303a:1001`). Unused so far; required later for OpenOCD JTAG (`board/esp32s3-builtin.cfg`).
  Both ports power the board; never plug both in at once.
- Physical rig: bare board on a non-metal surface, one USB-C data cable, **nothing in the headers**,
  no breadboard (keeps metal and jumper wires out of the antenna near-field).
- AP: SSID `ssid_1` (dedicated 2.4 GHz SSID, separate from the 5 GHz one), BSSID
  `ap_1`, STA IP `192.168.1.x`.
- Router: Mercusys **MR30G** (AC1200; 2.4 GHz 802.11n 300 Mbps, 5 GHz 802.11ac). Settings live at
  **Advanced → Wireless → Wireless Settings** (Mercusys FAQ-321 lists MR30G explicitly).
- Pinned 2.4 GHz config (2026-11-24): **channel 6**, **20 MHz**, **802.11n only**, AP/client
  isolation off. Confirmed on air: `sig_mode=1` (HT), `mcs=7`, `bandwidth=0`, `sgi=0`,
  `secondary_channel=0`.

## Firmware config (csi_recv_router)
- Wi-Fi: SSID `ssid_1`; password in `CONFIG_EXAMPLE_WIFI_PASSWORD` (`sdkconfig` line 562).
  `sdkconfig` is gitignored (upstream `.gitignore:70`), so credentials stay out of the repo and
  exist only on this machine. `sdkconfig.defaults` carries the non-secret build settings.
- Flash: `CONFIG_ESPTOOLPY_FLASHSIZE="16MB"`.
- Partition table: **custom** `partitions.csv` (project root) —
  `factory` app **4 MB** @0x10000, `storage` (spiffs) **4 MB** @0x410000. No OTA (USB reflash only).
- Console: 921600 (`CONFIG_ESP_CONSOLE_UART_BAUDRATE`); monitor baud 921600.

## Verified
- `idf.py set-target esp32s3 && idf.py build` in `~/esp/esp-csi/examples/get-started/csi_recv_router` → success.
- `idf.py -p /dev/ttyACM0 -b 921600 flash` → success, hash verified (740,000 B image, app version `8633d67`).
- Flash/partition rebuild 2026-11-24: boot log now reports `SPI Flash Size : 16MB`, no size-mismatch
  warning, partition table `factory 0x10000/0x400000` + `storage 0x410000/0x400000`.
- CSI stream verified 2026-11-24 (pre-partition-change): clean boot log, `================ CSI RECV ================`
  header, then **2000 `CSI_DATA` rows in 20 s (100 Hz)**, RSSI −29 dBm, `len=128`, `sig_len=83`,
  `channel=10`, `secondary_channel=0`; all rows well-formed.
- CSI stream re-verified after 16 MB rebuild: 885 rows in 14 s ≈ **101 Hz** over an 8.7 s window
  (boot consumes 5.3 s), RSSI −28 dBm, `channel=8`, AP `ap_1`.
- CSI stream verified 2026-11-24 after SSID change + router pinning: connected to `ssid_1`,
  **channel 6**, BW20; **949 rows in 9.5 s ≈ 100 Hz**; RSSI −29 dBm; `sig_mode=1` (HT), `mcs=7`,
  `sgi=0`, `bandwidth=0`, `secondary_channel=0`, `len=128`.
- Console baud is already 921600 (`CONFIG_ESP_CONSOLE_UART_BAUDRATE`); ~44 KB/s ≈ 47 % of link
  capacity. A 115200 monitor would drop/truncate CSI lines — always pass `-b 921600`.
- **Soak 2026-11-24 14:39 → 21:02 (6 h 23 m, 958 MiB) audited — see
  `results/2026-1-24_1439-2102/ANALYSIS.md`.** 2 303 823 CSI rows, `seq` 0…2 303 822 with
  **zero missing packets**, 0 malformed rows, 383 consecutive minutes at exactly 6000 rows.
  100.18 Hz mean, p99 17.8 ms, 112 intervals > 50 ms (board-side stalls, max 273 ms; no
  transport loss), 5 counter wraps. All rows `channel=6`, `sig_mode=1`, `len=128`.
  Per-minute mean RSSI wandered **6.9 dB** (−42.0 … −35.2) with a 4.1 dB step; CSI amplitude
  sd correlates with mean RSSI at **r = +0.53** → variance features must be gain-normalised.
  Exploratory only; unlabelled occupancy; never enters M2/M4.
- **Geometry caveat — do not cite the −29 dBm figures.** Every RSSI value in the
  bullets above (−29 / −28 dBm) was taken **untaped, without a log file**, at an
  unrecorded position. They are "instrument alive" checks, not measurements of a
  geometry. The only reading with committed geometry is the soak's **−38.2 dBm at
  a 260 cm node↔AP link / 88 cm antenna height, taped**. The 9 dB gap between the
  two is **not** a distance measurement and must not be reconciled, attributed,
  or plotted.
- **Labelled sessions, 2026-11-25** — six 300 s sessions in `data/` (3 × `empty_room`,
  3 × `person_out_of_zone`), including an interleaved empty → person → empty block
  (15:25 / 15:33 / 15:40). All 0 sequence gaps, 100 Hz, channel 6, RSSI −37…−38 dBm.
  Analysis: `results/20261125_l3_probe/ANALYSIS.md`.
  **Result: drift-limited negative.** Two *empty* sessions recorded 15 min apart separate at
  |AUC−0.5| = **0.500** on `rssi_mean` alone (−37.39 vs −38.03 dBm). Every empty-vs-person
  comparison is 0.450–0.487, i.e. **no larger**. The amplitude change also flips sign between
  the two clean person sessions (−0.37 dB at 15:11, +0.80 dB at 15:33). Between-session drift
  therefore explains the apparent class difference; no person effect survives it.
  **Correction:** earlier figures of AUC 0.870–0.980 in this file were produced by a model
  trained on a single class (‖w‖ ≈ 2e-16) and are **withdrawn**. `tools/probe_l3.py` now uses a
  training-free rank test with a permutation null.
  **Standalone finding that does survive:** RSSI alone perfectly separated two empty sessions, so
  any RSSI-threshold occupancy detector reports a condition change on an unchanged room.
- **`person_out_of_zone` is a real physical perturbation** (mean |H| differs by 0.4–0.8 dB
  between conditions, above the 1 dB RSSI quantisation), but at one session per condition it is
  **smaller than the drift between sessions**. This is a resolution limit of the session-level
  design, not evidence that the person is invisible.
- **80 cm near-field repeats, 2026-11-27/28** — two complete alternating runs at P1n (80 cm).
  Paired deltas (person − empty): 11-27 −1.19 dB (sd 0.78, t = −3.42, p = 0.027, 5/5);
  11-28 −3.16 dB (sd 2.98, t = −2.37, p = 0.077, 5/5). Combined **10/10 negative, sign p = 0.002**.
  11-28 has a ~2.5 dB baseline step between cycles 2 and 3; its stable cycles 3–5 give −1.02 dB,
  matching 11-27. Excluding the two pre-step cycles, 8/8 negative, mean −1.13 dB, p = 0.0017.
  **Correction:** the CSI buffer has 12 always-zero slots; all prior shape numbers included them.
  With the 52 valid subcarriers masked, the across-condition shape distance at 80 cm is 0.97 dB
  (11-27) vs 0.53–0.58 dB drift, so a structural component exists; the 11-28 shape is confounded
  by the step. RSSI still ties CSI gain. Full note:
  `results/20261128_detection_limits/ANALYSIS.md`.

## Known issues / deferred
- **CSI slot layout: 64 reported, 52 real.** Slots 0 and 27–37 are always zero
  (DC/guard/null). `tools/csi_common.py` masks them; every tool must use it. An
  analysis that averages 64 slots dilutes the mean and inflates subcarrier-profile
  correlations. This was the source of the withdrawn "frequency-flat" claim.
- **11-28 has an unexplained 2.5 dB baseline step** between cycles 2 and 3, in both
  conditions; rate/MCS/bandwidth/SGI/channel/noise are constant. Treat cycles 1–2
  and 3–5 as different regimes until a stable-baseline repeat says otherwise.
- **P1n provenance:** the 11-27/11-28 `session.md`/`cues.txt` say "mid-point" because
  the template was stale. `PROVENANCE.md` in each folder records 80 cm. Future runs
  must pass `--position-text` / `--subject-distance-cm` to `record_session.sh`.
- **L2 cross-session baseline shift:** the four 2026-12-01 object sessions span a **~9 dB
  empty-gain shift** (23.0 → 14.1 dB) and **~8 dB RSSI shift** (−37.3 → −45.6 dB). Within
  each session the empty spread is ≤1.3 dB, so the shift is between sessions. The cause is
  not logged (object left in the room? node/cable bumped? AP state?). Do not use an absolute
  gain threshold across sessions.
- **L1 protocol caveat:** the motion session is a P1↔far-corner shuttle at ~10 s intervals,
  not a standardised walk-through. The result supports "a person is moving in the room"; it
  does not support gait/direction claims. A 2 s window is too short for a simple threshold
  (|AUC−0.5| 0.31); use 10 s, or 5 s with a small model.
- **`data/20261201_2002` position label is wrong:** it says "P1n (120 cm)" but 120 cm is
  **P1**; `PROVENANCE.md` records this. Its empty baseline is also shape-unstable
  (empty-empty correlation 0.274; pairwise as low as −0.50), so the 120 cm result is
  **provisional**.
- **Schedule files are now tracked metadata.** `.gitignore` keeps `data/**/schedule.csv`
  (machine-readable block boundaries) while still ignoring `csi.csv`. Older `capture.env`
  files do not contain `COND_A`/`COND_B`; `record_session.sh` now writes them for future runs.
- 8 MB octal PSRAM not enabled (`CONFIG_SPIRAM` unset). Not needed for CSI capture.
  Note: octal PSRAM occupies GPIO35–37 — never wire those.
- CSI rows are **CRLF-terminated** (`]"` then `\r\n`), mean ~437 B, max 509 B. `csv.reader` handles
  this natively; a hand-rolled `split(',')` + `json.loads` parser must strip `\r` first.
- RSSI at placement A is −38 dBm at the **260 cm node↔AP link**. The mission's person range
  is 1–3 m; P1 (1.2 m from the node) is inside, P1n (0.8 m) is below. The soak's 6.9 dB wander
  means a single RSSI reading proves nothing about the geometry. Record distance by tape, not
  by RSSI.
- Raw captures are ~150 MB/h. `data/**/*.csv|*.log` and `results/**/*.log` are gitignored
  (a 1 GB soak in git history is irreversible). The session dir carries `session.md` +
  `manifest.sha256`; raw files live on disk + external backup. Install `git-lfs` if raw data
  ever needs to be versioned.
- **The phone cue loop was SIGKILLed twice, both times around block 4.** `signal 9` is
  Android's process killer, and it cannot be trapped, so the PC capture is left running
  unguided. Cause: `wait_until` forked 16 processes per second (`date`, two `awk`, `sleep`
  every 0.25 s) — ~19 000 children over a 20 min run. Rewritten to use bash's
  `EPOCHREALTIME` and integer microseconds with one `sleep` per second.
  **That was not the cause.** With battery unrestricted and the fork storm fixed it still died
  at block 4. The real cause: `alarm()` backgrounded up to five jobs per cue (TTS, two
  vibrations, a torch subshell, a toast), twice per block, so ~32 concurrent children accumulated
  and Android's phantom-process killer SIGKILLed Termux. `alarm()` is now serial; nothing in the
  cue path runs in the background.
- **`ser.close()` can block in the kernel** (`wchan tty_wait_until_sent`) when a capture is
  stopped mid-stream on the CH343. Observed 2026-11-26: the worker stopped reading but never
  exited, holding the capture lock. Mitigated: `csi_stats.json` is now written *before* the
  port is closed, and close runs in a daemon thread with a 2 s join. If a worker still hangs,
  `kill -9 <pid>`; the wrapper then finalises the session (exit code 137, `stats missing`).
- **`data/20261126_0941_alternating_A_ABORTED/`** — a 3-minute alternating capture started from
  the phone and interrupted with Ctrl-C on the phone (which does not stop the PC). The subject
  never followed the cue schedule, so the block labels are meaningless. **Do not use it.** Kept
  for the record with its `manifest.sha256` intact.
- **`data/20261126_0949_alternating_A_PARTIAL/`** — the first alternating run that produced usable
  blocks. 360 s, 35 643 rows, 0 gaps. **Only blocks 1–3 are valid**; the phone cue loop died just
  before block 4 and the rest is unguided. Analyse with `--blocks 1-3`. Block means: empty 9.373,
  person 9.812, empty 9.187 — the two empties agree to 0.19 while person blocks sit +0.44 / +1.45
  above them. See `results/20261126_alternating_probe/ANALYSIS.md`. n = 1 paired observation:
  validates the mechanism, not the effect.
- The capture lock is a `flock` on `/tmp/esp32_csi_capture.lock`. **Never delete it.** Two
  readers on one serial port each receive part of the stream and both files look plausible;
  the corruption is undetectable afterwards. It is released automatically when the capture exits.
- Wi-Fi auth failures surface as `wifi:state: run -> init (0xf00)` + `Wi-Fi disconnected 15` —
  reason 15 is 4-way handshake timeout, i.e. **wrong PSK**. Check `CONFIG_EXAMPLE_WIFI_PASSWORD` first.

## Next action
1. **Standalone storage, C1 repeat, empty-only baseline and powerbank C1 are
   done.** 16 GB FAT32 card clean. Wall-charger P1n C1: −2.00 dB (5/5 negative,
   p = 0.001). Powerbank P1n C1: **+0.865 dB** (5/5 positive, p = 0.047) and
   **nsd −0.103** (5/5 negative, p = 0.0002); the gain sign flipped with the
   MB102→ESP-3V3/powerbank change, so use the sign-agnostic/nsd feature. The
   empty-only baseline is 20.49 dB / −44.74 dBm, 1.6 dB below the alternating
   empty blocks and drifting −0.06 dB/min; a 20 s end guard changes it by
   <0.03 dB, so the drift is real. Next: **L1 motion on the final powerbank
   rig**, 5 cycles first (10 cycles/1200 s if matching the frozen L1). Set
   `SESSION_COND_B` to `person_in_zone_moving`; the **current source and flashed
   build still have `person_in_zone_static`**, so change it and reflash before
   the run. The first 10 s of every block is the in/out transition; analyse with
   a 10 s start guard. Record whether the motion is the P1↔far-corner shuttle
   or a steady node–AP walk. Keep the fixed 60 s schedule and phone timer.
   Monitor the 4.3 V hama bank for resets/gaps (it is marginal); 4 MHz remains
   the operating point. The clone's RGB LED is not reliable. Do not use the
   pre-fsync 0-byte soak files.
2. **Frozen claims:** L1 motion and L2a object placement are in. Do not collect more of the
   same object-vs-empty data. The standalone rig now has C1 and empty baselines; an L1 motion
   repeat is the next standalone check.
3. **Optional, only if the wording needs it:** one A↔B rearrangement session (same object at
   P1n vs P1) and/or one standardised walk-through. Neither is required for L1/L2a as written.
4. **TinyML:** L1 is the target. A 10 s window gives perfect separation with a threshold; a
   5 s window needs a small model. Feature vector < 1 KB, int8 model < 10 KB, inference
   < 1 ms. L2 is a relative gain/shape threshold, not a learned model.
5. **Visualisation is done for the frozen data.** `tools/plot_results.py` generates the
   motion-excess field, waterfall, feature bars, window-length curve, spectrum, L2 summary and
   sensitivity schematic in `results/figures/`. A true spatial scan would need a grid capture;
   it is optional and would be a separate physical session.
6. **Protocol hygiene.** Every session must record subject/object position and node→position
   distance; `record_session.sh` writes `COND_A`/`COND_B` into `capture.env`. `schedule.csv` is
   tracked metadata. For untethered standalone sessions, create `capture.env`/`session.md` from
   the SD tag and correct `schedule.csv` if the firmware schedule was not followed
   (`PROVENANCE.md`). Log door/window state, AP uptime and where the object is during empty
   blocks.
7. Treat placement A as committed only as of the soak. The −29 dBm bring-up reading is
   unciteable (untaped, unlogged); do not "reconcile" it with −38.2 dBm. If the rig is
   moved, re-tape, re-measure, and re-record the baseline.

## Label taxonomy (settled 2026-12-01)
The active labels are:

- `empty_room` — verified no humans/pets, door closed.
- `object_in_zone` — a known object at the marked position (P1 or P1n), no person in the room.
- `person_in_zone_static` — person standing at the marked position (Control C1).
- `person_in_zone_moving` — scripted walk-throughs (L1).
- `person_out_of_zone` — person present on the sofa at P3, off the link (hard negative).

Labels describe **ground-truth geometry and occupancy**, never the link corridor or what the
sensor sees. The object type, size, material and orientation go in `--notes` / `session.md`;
they are attributes, not classes. `fidgeting` is a note, not a class. The earlier proposals
(`static_person_between_APs`, `no_people_between_APs`) are retired: they describe the link
corridor, not the world, and `no_people_between_APs` is ambiguous because an off-axis person
still perturbs the channel.

## Blockers
None.
