# Standalone L1 motion on the final powerbank rig — 2026-12-16

First complete standalone L1 motion run on the final powerbank rig. The ESP was
not moved; node↔AP 260 cm, antennas 88 cm, taped; P1n (80 cm) floor mark
unchanged. The rig is the final powerbank topology: MB102 removed, SD 3V3 from
the ESP 3V3 rail, hama powerbank.

Session: `data/20261216_1425_alternating_A/` (SD tag `1797423934`).

## 1. Protocol

- Fixed firmware schedule: **5 cycles × 60 s = 10 blocks** (600 s of blocks;
  ~11 min including the 60 s pre-roll and tail). Block 1 `empty_room`, block 10
  `person_in_zone_moving`, alternating.
- Motion: back-and-forth traverse from **P1n (80 cm from the node)** to the
  **other room edge**, passing through the ESP–AP path, at ~10 s per traverse,
  repeated for each `person_in_zone_moving` block. The 2026-12-02 L1 session
  used the same traverse class with the near-field endpoint at P1 (~120 cm);
  the endpoint is a geometry detail, not a different methodology. Pre-run
  record: `sessions/20261211_l1_motion_powerbank_PLAN.md`.
- The first 10 s of every block is the in/out transition; the primary analysis
  uses a **10 s start guard** (50 s per block). A two-sided 10 s guard gives
  the same conclusion.
- Untethered on the hama powerbank; no serial/PC connection during the run.

## 2. Integrity

- 65,873 records (18.8 MB), seq 0..65872, **0 sequence gaps**.
- 657.8 s of CSI, **100.1 Hz** mean.
- 615 feature rows, **0 non-finite**; 615 clock rows.
- channel 6, HT20 (sig_mode=1, cwb=0, rate 11); MCS and SGI vary across records
  (MCS 0/2/4/5/6/7, SGI 0/1); the 52 valid subcarriers are masked by
  `tools/csi_common.py`.
- `manifest.sha256` verifies.
- The hama bank held the full 10-block run with no resets or gaps.

## 3. Blocks (10 s start guard)

| block | condition | start UTC | n | gain (dB) | RSSI (dBm) | nsd | 0.5–5 Hz | 0.1–0.5 Hz |
|---|---|---|---|---|---|---|---|---|
| 1 | `empty_room` | 12:26:24 | 5010 | 20.950 | -44.95 | 0.321 | 0.086 | 0.030 |
| 2 | `person_in_zone_moving` | 12:27:24 | 5003 | 20.945 | -44.77 | 0.427 | 0.200 | 0.107 |
| 3 | `empty_room` | 12:28:24 | 5006 | 20.829 | -44.91 | 0.338 | 0.095 | 0.033 |
| 4 | `person_in_zone_moving` | 12:29:24 | 5008 | 21.008 | -44.76 | 0.444 | 0.213 | 0.116 |
| 5 | `empty_room` | 12:30:24 | 5008 | 20.944 | -44.77 | 0.351 | 0.097 | 0.034 |
| 6 | `person_in_zone_moving` | 12:31:24 | 5008 | 20.898 | -44.90 | 0.456 | 0.228 | 0.133 |
| 7 | `empty_room` | 12:32:24 | 5008 | 20.952 | -44.96 | 0.323 | 0.092 | 0.027 |
| 8 | `person_in_zone_moving` | 12:33:24 | 5008 | 20.789 | -45.05 | 0.438 | 0.207 | 0.132 |
| 9 | `empty_room` | 12:34:24 | 5006 | 20.968 | -44.88 | 0.343 | 0.099 | 0.032 |
| 10 | `person_in_zone_moving` | 12:35:24 | 5005 | 20.930 | -44.81 | 0.427 | 0.211 | 0.118 |

## 4. Paired result (motion − empty, 5 pairs)

| feature | effect | sd | t (4 df) | p | sign |
|---|---|---|---|---|---|
| nsd | **+0.103** | 0.012 | +19.98 | 3.7e−5 | **5/5 positive** |
| 0.5–5 Hz | **+0.118** | 0.008 | +33.60 | <1e−5 | **5/5 positive** |
| 0.1–0.5 Hz | **+0.090** | 0.012 | +17.00 | 7.0e−5 | **5/5 positive** |
| gain | -0.014 dB | 0.124 | -0.26 | 0.8073 | **4/5 negative** |
| RSSI | +0.037 dB | 0.136 | +0.61 | 0.5747 | **3/5 positive** |

- **All three dynamic features separate 5/5 cycles.** Empty `nsd`
  0.321–0.351 vs moving
  0.427–0.456; the 0.5–5 Hz and 0.1–0.5 Hz
  block ranges also do not overlap.
- Mean gain is flat (-0.014 dB, p = 0.8073),
  and RSSI is not significant; this is the motion signature, not a level shift.
- With five pairs, 5/5 has a two-sided sign-test p = 0.0625 (the minimum for
  n = 5); the paired t-test is the primary test.

### Guard sensitivity

| guard | nsd | 0.5–5 Hz | 0.1–0.5 Hz |
|---|---|---|---|
| 5 s start | +0.1015 (7.1e−5) | +0.1167 (<1e−5) | +0.0858 (2.2e−4) |
| 10 s start | +0.1032 (3.7e−5) | +0.1180 (<1e−5) | +0.0898 (7.0e−5) |
| 10 s two-sided | +0.1006 (1.2e−4) | +0.1161 (<1e−5) | +0.0882 (3.6e−4) |

## 5. Interpretation

- **Standalone L1 repeat is positive on the final powerbank rig.** On the
  untethered logger, motion raises gain-normalised temporal sd and both band
  powers in every cycle, with the same sign and a larger effect than the
  frozen 2026-12-02 PC-powered L1 session (nsd +0.0416, 0.5–5 Hz +0.0431,
  0.1–0.5 Hz +0.0647). Mean gain is weak/absent, as expected.
- **Contrast with the static-person C1 on the same rig.** C1 at P1n lowered
  `nsd` (−0.103, 5/5) and raised gain (+0.865 dB); this L1 run raises `nsd`
  (+0.103, 5/5) with flat gain. The sign of the dynamic feature distinguishes
  a moving person from a static one; the gain sign alone is not portable.
- **On-device target.** A 10 s window is sufficient for perfect block
  separation on this run; the feature vector is small (nsd + band powers).
  The next step is the on-device/TinyML detector using this capture as an
  untethered validation session.

## 6. Caveats

- One final-rig session, 5 cycles, one operator, one day.
- The 5-cycle design gives 5/5 sign but only sign-test p = 0.0625; the paired
  t-test is strong. A 10-cycle repeat is optional if a sign-test p < 0.05 is
  required.
- The near-field endpoint was **P1n (80 cm)**; the 2026-12-02 session used
  **P1 (~120 cm)**. The traverse class is the same (near-field mark ↔ far room
  edge/corner, ~10 s per pass), so both are L1 motion protocols; record the
  endpoint rather than treating them as different methods. Neither is a
  standardised steady walk-through.
- The 10 s start guard assumes the transition is confined to the first 10 s of
  each block; the guard-sensitivity table shows the conclusion is unchanged.
