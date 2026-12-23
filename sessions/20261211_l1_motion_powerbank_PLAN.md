# Planned L1 motion run — final powerbank rig, 2026-12-11

> **Completed 2026-12-16.** The run is
> `data/20261216_1425_alternating_A/`; the result is in
> `results/20261216_standalone_l1_powerbank/ANALYSIS.md`. The actual traverse
> was **P1n (80 cm)** → other room edge at ~10 s per pass — the same near-far
> traverse class as the 2026-12-02 session (which used P1, ~120 cm).

Pre-run protocol record. The capture folder and its `session.md` are created by
the capture when the run starts; this file is the operator's plan, not the
session record.

| Field | Value |
|---|---|
| Run | L1 human motion, standalone powerbank rig |
| Schedule | **5 cycles × 60 s per block = 10 blocks = 600 s of blocks** (about 11 min from reset, including the 60 s pre-roll and tail) |
| Conditions | `empty_room` (block A) ↔ `person_in_zone_moving` (block B) |
| Start | block 1 at **60 s after reset**; start the phone timer at reset |
| Block order | block 1 `empty_room`, block 10 `person_in_zone_moving`; **10 minutes of blocks, not 5** |
| Position context | P1n (80 cm from the node) mark unchanged |
| Node → AP distance | 260 cm (the link length, not the person distance) |
| Node / AP height | 88 cm / 88 cm, taped |
| Rig | final powerbank topology: hama bank, MB102 removed, SD on ESP 3V3 |
| Firmware build | `person_in_zone_moving`, SHA-256 `693edc5efe6a6bdf2dd11df7d978a2f28c936bae5277089c047eeeeaff727d60` |
| Operator | operator@workstation |

## Motion protocol

**Block order: block 1 is `empty_room`. The first `person_in_zone_moving` block
is block 2.** Do not start walking until the second block; if you walk during
block 1 the labels are inverted and the run needs a provenance correction (or a
repeat). With the current 10-block firmware the **last block is moving**; a
schedule that both starts and ends empty would need an 11th empty block, which
this firmware does not add.

During every `person_in_zone_moving` block the operator walks **from P1n
(80 cm from the node) to the other room edge, passing through the ESP–AP
path**, at roughly **10 s per traverse**. Start at P1n, walk to the other edge,
turn, and repeat for the whole block. Do not stop inside the zone or turn
sharply mid-path.

This is a **back-and-forth traverse** at ~10 s per pass from the near-field
mark to the far room edge. The 2026-12-02 L1 session used the same traverse
class with the near-field endpoint at P1 (~120 cm); the endpoint difference
(P1n vs P1) is a geometry detail, not a different methodology. Record the
actual endpoints and any direction alternation in the session `session.md` /
notes.

## Empty blocks

Leave the room, close the door, and keep the room empty for the whole 60 s.
The firmware alternates conditions, so block 1 is `empty_room`, block 2 is
`person_in_zone_moving`, and so on for five pairs.

## Before the real run

- Flashing hard-resets the board and the firmware starts a session automatically.
  Remove any setup/boot captures from the SD card before the real run.
- **The previous post-reflash capture is recovered but label-inverted.**
  Tag `325888344` is in `~/csi_16gb`; see the recovery note below. It is only
  5 blocks (2.5 cycles) and block 5 is partial, so it is a sanity check, not the
  full run. If it is kept, record the inversion in a provenance note.
- **Do not touch the serial port during the run.** Resetting the board, running
  `esptool`, or starting a monitor stops the session. Run untethered on the
  powerbank; do not connect the PC until the firmware finishes.
- The 15:03 C1 capture (`1796994234`) is the real powerbank session and should
  remain: 66,168 records, 659.2 s, 3 gaps, 612 feature rows.

## Recovery note for tag `325888344`

The recopied capture has 30,625 records, 305.6 s of CSI (first row at 15.9 s,
last at 321.5 s), 100.2 Hz, one sequence gap, and five scheduled blocks. It
stopped **21 s into block 5**, so block 5 is partial; blocks 6–10 are absent.
Block features from the full-rate CSI, 10 s start guard:

| block | schedule label | n | gain (dB) | rssi | nsd | 0.5–5 Hz | 0.1–0.5 Hz |
|---|---|---|---|---|---|---|---|
| 1 | empty_room | 5001 | 20.288 | −36.39 | 0.452 | 0.171 | 0.127 |
| 2 | person_in_zone_moving | 5014 | 20.706 | −35.74 | 0.383 | 0.123 | 0.054 |
| 3 | empty_room | 5008 | 20.024 | −36.55 | 0.441 | 0.177 | 0.088 |
| 4 | person_in_zone_moving | 5008 | 20.865 | −35.64 | 0.354 | 0.107 | 0.036 |
| 5 | empty_room (partial) | 1132 | 18.920 | −37.97 | 0.494 | 0.153 | 0.119 |

The motion signature is in the **odd, `empty_room`-labelled blocks**, not the
`person_in_zone_moving` blocks. If the labels are inverted (odd = moving,
even = empty), the two complete pairs give:

| feature (motion − empty) | pair 1 | pair 2 | mean |
|---|---|---|---|
| nsd | +0.069 | +0.087 | **+0.078** |
| 0.5–5 Hz band | +0.048 | +0.070 | **+0.059** |
| 0.1–0.5 Hz band | +0.072 | +0.051 | **+0.062** |
| gain | −0.42 dB | −0.84 dB | **−0.63 dB** |

That is the L1 signature. The 5 s windows confirm it: the odd blocks have
sustained high `nsd`, while the even blocks are high only at their start
(the walk-to-empty transition) and then settle to the empty level. This is a
**label inversion**, not a null result. With only two complete pairs and a
partial fifth block it is a positive sanity check, not the full 5-cycle run.

## Analysis

- Pair each `person_in_zone_moving` block with the adjacent `empty_room` block.
- Primary features: gain-normalised temporal sd (`nsd`) and 0.1–5 Hz band
  power. Both should rise with motion. Mean gain/RSSI are weak, and the gain
  sign is not portable on this rig.
- Check sequence gaps and feature finiteness with `tools/check_standalone.py`
  before analysis.

## Cues and checks

- Use the phone timer, not the clone's RGB LED (it is unreliable at 3.3 V data).
- The first 10 s of every block is the in/out transition; analyse with a
  **10 s start guard** (a two-sided 10 s guard is also acceptable).
- Watch the 4.3 V hama bank for resets or sequence gaps; it is marginal for
  longer runs. Keep the SD at 4 MHz.
- After the run, append the capture statistics, copy the raw files, and verify
  `manifest.sha256` before analysis.
