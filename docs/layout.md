# Room layout and floor marks — placement A

Topology comes from `docs/layout-source.json` (room planner export, 2026-11-26).
The plan below is generated from it, never drawn by hand:

```bash
python3 tools/render_plan.py docs/layout-source.json --width 76
```

## Plan (topology, not to scale)

```
+----------------------------------------------------------------------------+
|############################################################################|
|#                                                                          #|
|#                          :A                                              #|
|#                        ::                                                #|
|=                      ::                                                  #|
|=                   :::                                                    #|
|=            1  ::                                                         #|
|=          ::                                                              #|
|=        ::                                                                #|
|=     :::                                                                  #|
|=   ::                                                      3              #|
|= ::                                                                       #|
|E:                                                                         #|
|=                                                                          #|
|=                                                                          #|
|###########################################################...........######|
+----------------------------------------------------------------------------+
     E  ESP32-S3       A  AP router       1  in zone       3  out of zone
     # wall   = window   . door   : line of sight
```

## What is measured and what is only a sketch

| Quantity | Value | Status |
|---|---|---|
| Node height | **88 cm** | measured |
| AP height | **88 cm** | measured |
| AP ↔ node | **260 cm** | measured |
| Node → P1 (person) | **~120 cm** | operator measurement; geometric mid-point 130 cm |
| Node → P1n (person) | **80 cm** | operator measurement; near-field position |
| Room size | — | sketch; **do not quote** |
| Door 98 / window 324 / walls 270 | planner values | unverified |
| Seat positions, wall offsets | plan units | sketch |

Only the tape/operator measurements in the table may be used for anything. The
plan is "closely proportional", not to scale. The **260 cm is the node↔AP link**;
the person distances are **120 cm (P1)** and **80 cm (P1n)**.

**Do not compute distances from the plan.** Its "AP" and "ESP32" markers are
*text labels*, offset so the words do not sit on top of the drawing; the 361
units between them is the gap between two labels, not between two objects. No
scale factor can rescue that, so `render_plan.py` reports plan units only.

## What is fixed, and what is not

Fixed, so nothing drifts mid-session:

- the **board and its USB cable** are taped down
- **P1 is marked** on the floor — subject **stands** there
- **P3 is on the sofa** — subject **sits** there (the sofa is fixed, so the seat is reproducible)

Not fixed:

- there is no taped *zone boundary*; the 60 cm strip is a conceptual region and
  only matters for the moving condition

P1 is a floor mark; P3 is a sofa seat. Both are fixed in place, so both
conditions are reproducible **provided they are used consistently**: stand with P1
between your feet, sit on the same cushion. A 30 cm error is the size of the
Fresnel radius, i.e. a different condition.

## Positions

All distances from a tape measure, never from the plan.

| Position | Where | How to establish it |
|---|---|---|
| **Node** | 260 cm from the AP, 88 cm high, board and cable taped | already done |
| **AP** | 88 cm high | fixed |
| **P1** | **~120 cm from the node** on the node–AP line (operator measurement); the geometric mid-point is 130 cm. **Marked on the floor**, subject **stands** | use the existing mark |
| **P1n** | **80 cm from the node** on the node–AP line; subject **stands** | near-field position for Control C1 and the L2 object test; use a separate mark |
| **P3** | far side of the room, **at least 1.5 m off** the node–AP line; subject **sits on the sofa** | same cushion every session |
| **zone** | conceptual: 60 cm wide strip along the line, 40 cm short of each end | only needed for the moving condition |

Set P1 by running a string or tape from the node to the AP and measuring
**120 cm from the node** along it. The geometric mid-point of the 260 cm link is
130 cm; the 10 cm offset is within the 20 cm placement tolerance and does not
change the Fresnel argument. Do not estimate the position from the room.

**P1 and P1n are different conditions, not two names for the same place.** The
**260 cm is the node↔AP link length, never the node↔person distance.** The
tested person positions are **120 cm (P1)** and **80 cm (P1n)** from the node.
The 2026-11-27 and 2026-11-28 runs used P1n, but their auto-generated
`session.md`/`cues.txt` still said "P1 (marked mid-point)" because the capture
template had not been updated. The per-session `PROVENANCE.md` files record the
correction. A 30 cm position error is the size of the Fresnel radius, so never
mix the two labels.

## Why 60 cm wide and 20 cm tolerance

First Fresnel radius at 2.4 GHz over 260 cm, for P1 at 120 cm from the node
(140 cm from the AP):

```
sqrt(λ·d₁·d₂/(d₁+d₂)) = sqrt(0.125 · 1.20 · 1.40 / 2.60) ≈ 0.284 m  →  28 cm
```

A body further than ~28 cm from the line is no longer obstructing the direct path,
it is only changing reflections — which is the *other* condition. So P1 should be
within ~20 cm of the line to be safely inside.

## What each condition means, physically

| Label | What is at the position | Path affected |
|---|---|---|
| `empty_room` | nobody in the room, door closed | none |
| `object_in_zone` | a known object placed at P1 or P1n, nobody in the room | loads/detunes the near field or blocks the direct path |
| `person_in_zone_static` | standing at P1 (120 cm from the node) or P1n (80 cm), still | blocks the direct path — large, easy effect |
| `person_in_zone_moving` | walking along the zone | sweeps the direct path — largest effect |
| `person_out_of_zone` | seated at P3, still | reflected paths only — small, hard effect |

`object_in_zone` is the **primary L2 contrast**. It is a ground-truth state: a
known object at a marked position, with no person in the room. The object type,
size, material and orientation go in `--notes`, not in the label.

`person_in_zone_static` is **Control C1**: it shows that the near-field detector
responds to a large body, but it is not itself a claim rung. `person_out_of_zone`
is the hard negative for the person control — it decides whether a room-scale
person claim is interesting, and it is the one most likely to fail. Collect and
report both, in separate recordings — never in one schedule.

## What to do during a run

The cue script announces every transition. Beyond that:

**`empty_room`:**
- out of the room, door closed, nobody else in it
- do not open the door to check the capture; the data is on disk
- no pets, no fans switched on or off mid-run

**`object_in_zone`:**
- place the **same object** at the marked position (P1 or P1n) every block
- same orientation and same side; mark the object's footprint on the floor
- leave the room and close the door; nobody else in the room during the block
- use a longer guard (20 s) if placing/removing the object takes more than a
  few seconds; the transition must not leak into the measured block
- record type, size, material and orientation in `--notes`
- do not move other furniture between blocks; the object is the only change

**`person_in_zone_static`:**
- **standing** at P1 with the floor mark between your feet — there is no chair
- face the same direction every block (record which)
- cue phone in the **right hand**, elbow bent ~90°, held at chest height. That
  keeps it **above the 88 cm link line**, so it sits outside the direct path
  rather than in it. Held at the waist it would be a metal object in the beam.
- weight even, feet planted and unmoving
- do not lean on anything, sway, shift feet, or rest a hand on a wall or table
- breathe normally; do not talk or fidget
- glance down at the phone; do not raise it to read

The phone still changes your body's scattering cross-section, but it does so
identically in every block, so it cancels in the paired comparison. Changing
hands, pockets or height mid-session is a rig change, not a habit.

**`person_in_zone_moving`:**
- steady pace along the node–AP line, past P1, ~1 m/s
- same direction each pass, or alternate and note it
- do not stop inside the zone or turn sharply at the ends
- the 2026-12-02 L1 session instead used a back-and-forth traverse from P1
  (120 cm) to the far room corner at ~10 s intervals; the 2026-12-16
  standalone run used the same traverse class from **P1n (80 cm) to the other
  room edge** at ~10 s per pass. Record the actual endpoints and path in
  `session.md`; a standardised steady walk-through is optional, not assumed.

**`person_out_of_zone`:**
- seated on the sofa at P3, same cushion, same orientation, facing the same way
- do not lean forward, put your feet up, or move a cushion
- do not drift onto the node–AP line "to be safe" — that is the other condition

## Things that silently ruin a session

- moving the node, the cable or the router after the baseline — all shift the channel
- furniture moved into the zone during `empty_room`
- the object placed in a different spot or orientation between blocks
- the object left in the room during an `empty_room` block
- someone walking past the door during any block
- phone resting on the node (metal, next to the antenna)
- changing posture mid-block — the largest within-block variance source
- a window opened or a blind moved between blocks
- running on battery with the laptop set to suspend

## RF notes worth recording in the thesis

- The node sits close to a wall, so its PCB antenna has a reflecting plane
  immediately behind it. (How close is a sketch dimension — measure it if you
  want to state it.)
- The node is in front of a wide window. If the planner's 90 cm sill is right, the
  board at 88 cm is just below it. Verify with a tape before writing it down.
- AP and node are both at 88 cm, so the direct path is horizontal: no specular
  floor or ceiling reflection, which is why the direct ray dominates.
- P3 is a sofa: a large upholstered object, possibly with a metal frame. It is
  present during every condition, so it belongs to the static channel — do not
  move it, re-cover it or add cushions between sessions. It also means the
  out-of-zone class is "person seated on a sofa", not "person in free space";
  say so rather than implying the body is the only thing that changed.

## Checklist before the first block

- [ ] AP↔node taped at **260 cm**, both antennas 88 cm
- [ ] P1 mark at **120 cm from the node** (geometric mid-point 130 cm);
      P1n mark at **80 cm from the node**
- [ ] node and cable taped, cable broken only at the PC end
- [ ] object test: object identity, size, material and orientation written in
      `--notes`; object footprint marked so it returns to the same place
- [ ] the P1 mark is actually used (standing, mark between the feet)
- [ ] same sofa cushion used for P3
- [ ] posture recorded: P1 is **standing**, P3 is **seated** (do not compare the
      two conditions directly — posture is a confound for that comparison)
- [ ] same stance, same facing direction, same phone hand (~90° elbow, chest height)
- [ ] nobody else in the building who might walk past
- [ ] `~/rec.sh --status` on the phone says `(none), (none), free`
