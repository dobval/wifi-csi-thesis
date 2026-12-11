# Standalone C1 on the powerbank rig — 2026-12-11

First C1 repeat on the final portable power topology: hama powerbank, MB102
removed, SD powered from the ESP 3V3 rail. The ESP itself was **not moved**;
the node↔AP distance and the P1n (80 cm) mark are unchanged. The first 10 s of
every 60 s block are the in/out transition; analysis uses a **10 s start
guard**. A two-sided 10 s guard gives the same conclusion.

Session: `data/20261211_1503_alternating_A/`.

## Power setup

- hama powerbank measured through a phone charging app (bank output **into the
  phone**, not the ESP draw): **4.3 V, ~1.0 A, ~4.4 W after 30 s** (initial
  134 mA / 0.6 W, ramping up). The ESP itself draws only ~150–220 mA average.
- PNY powerbank for comparison: **4.3 V, ~0.48 A, ~2.1 W** after 40 s.
- MB102 removed. SD 3V3 is now taken from the ESP 3V3 pin, with the existing
  10 kΩ/10 kΩ divider on that rail for the ADC monitor.
- 4.3 V is below USB spec (5 V ±5%); the ESP 3.3 V regulator is near dropout,
  and the SD shares that rail. The hama bank is adequate for this 11 min run
  but is marginal for long L1 sessions; a 5 V/2 A bank is safer.

## Integrity

- 66,168 records (18.9 MB), seq 0..66,231, **3 gaps** (0.005%).
- 659.2 s, 100.4 Hz; 612 feature rows, 110 columns, **0 non-finite**.
- The 3 gaps are at board time ~50 s and ~63.8 s: before block 1 or inside its
  60–70 s start guard. No measured block is affected.
- Source binary SHA-256:
  `ae35cfdcb7376561c0a95a0fe4895329d241bdcc4dd37736f0e5fe3d1d8ea5b2`.

## Blocks (10 s start guard)

| block | condition | start UTC | n | gain (dB) | RSSI (dBm) | nsd |
|---|---|---|---|---|---|---|
| 1 | empty | 13:04:44 | 46 | 18.790 | −35.74 | 0.453 |
| 2 | subject | 13:05:44 | 47 | 19.125 | −35.63 | 0.362 |
| 3 | empty | 13:06:44 | 46 | 17.476 | −36.77 | 0.483 |
| 4 | subject | 13:07:44 | 48 | 19.052 | −35.73 | 0.358 |
| 5 | empty | 13:08:44 | 45 | 18.976 | −35.41 | 0.447 |
| 6 | subject | 13:09:44 | 47 | 19.199 | −35.56 | 0.369 |
| 7 | empty | 13:10:44 | 47 | 17.493 | −36.60 | 0.479 |
| 8 | subject | 13:11:44 | 47 | 19.117 | −35.55 | 0.368 |
| 9 | empty | 13:12:44 | 47 | 18.402 | −35.97 | 0.471 |
| 10 | subject | 13:13:44 | 47 | 18.969 | −35.71 | 0.362 |

## Paired result (subject − empty, 5 pairs)

| feature | effect | sd | t (4 df) | p | sign |
|---|---|---|---|---|---|
| **gain** | **+0.865 dB** | 0.682 | 2.84 | 0.047 | **5/5 positive** |
| **nsd** | **−0.103** | 0.018 | −12.68 | **0.00022** | **5/5 negative** |
| RSSI | +0.46 dB | 0.55 | 1.87 | 0.13 | 4/5 positive |

Guard sensitivity:

| guard | gain | nsd |
|---|---|---|
| 5 s start | +0.761 dB (p = 0.049) | −0.0955 (p = 0.00012) |
| **10 s start** | **+0.865 dB (p = 0.047)** | **−0.1029 (p = 0.00022)** |
| 10 s two-sided | +0.799 dB (p = 0.054) | −0.1045 (p = 0.00027) |
| 10 s start / 20 s end | +0.729 dB (p = 0.042) | −0.1052 (p = 0.00027) |

The gain effect is borderline (p ≈ 0.05) but consistently positive; the nsd
drop is strong and 5/5 negative.

## Why the sign flipped versus the wall-charger C1

The wall-charger P1n C1 gave **−2.00 dB gain** and −0.037 nsd. This powerbank
run gives **+0.86 dB gain** and −0.103 nsd. The ESP position and the P1n mark are
unchanged, so the difference is the **rig/power topology and the day**:

- MB102 removed; the SD and its wiring now sit on the ESP 3V3 rail rather than
  a separate breadboard rail. That changes the ground/current path and the
  near-field loading around the antenna.
- The powerbank replaces the wall charger; the phone-app reading was 4.3 V,
  below USB spec. If the ESP sees a similar voltage, its 3.3 V regulator is near
  dropout; the actual ESP load is lower than the phone load, so this is a
  caution rather than a measured ESP-node voltage.
- Different day: AP/client/neighbour Wi-Fi and thermal state can move the
  multipath; the empty gain is ~3–4 dB below the wall-charger run.
- A body can add or remove a multipath component, so the **sign** of a
  narrowband gain change is not stable. Here the empty blocks oscillate
  (17.5–19.0 dB) while the subject blocks are stable (18.97–19.20 dB); the
  subject **stabilises** the channel. That is the robust signature (nsd −0.10,
  5/5), not the sign of the mean gain.

## Conclusion

A static person at P1n is still detectable on the final powerbank rig, but
**the gain sign is not portable** and the absolute level moved. A final-rig
detector should use a sign-agnostic/relative feature or the nsd/shape change;
the L1 motion feature (temporal variance) is the natural next check. Do not
carry the wall-charger C1 threshold into this rig.

## Caveats

- One session, 5 cycles, one operator; no repeated powerbank baseline.
- The hama bank is marginal at 4.3 V; monitor for resets/gaps on longer runs.
  The 3 gaps here are at transitions/guards, not a hard failure.
- The ADC rail monitor logs to UART only; the rail voltage is not in the
  capture.
- The clone's RGB LED is unreliable; the phone timer is the cue.

## Figure

`results/figures/powerbank_c1_gain_nsd.png` — block gain and nsd, empty vs
subject.
