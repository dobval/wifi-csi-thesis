# L2 object / furniture rearrangement test

Purpose: decide whether a single ESP32-S3 can detect a **known object placed on
the AP–ESP link** when nobody is in the room. This is the L2 claim. It is also
the control that tells you whether the near-field detector from C1 is
person-specific or just an environmental-change detector.

The **260 cm is the AP–ESP link**, never the object/person distance. The object
positions are **P1n = 80 cm from the ESP** (near field) and **P1 = 120 cm from
the ESP**.

**Result (2026-12-01):** four sessions, 5/5 cycles each, p ≤ 0.022; effects
−1.57 dB (chair 80 cm), +0.63 dB (bag 80 cm), +5.61 dB (metal 80 cm), +7.31 dB
(chair 120 cm). The empty baseline moved ~9 dB across the evening, so an
absolute threshold is not portable. The chair at 80 cm is comparable to the
stationary person control. An object-A vs object-B **rearrangement** test is
still missing; the current protocol measures object vs empty. Full analysis:
`results/20261201_object_probe/ANALYSIS.md`.

## 1. What to test

Start with one object and one position. Do not change two things at once.

| order | object | position | why |
|---|---|---|---|
| 1 | wooden chair | P1n, 80 cm | large dielectric object, comparable to a seated person |
| 2 | cardboard box | P1n, 80 cm | large, low-metal; separates size from conductivity |
| 3 | metal tray / small metal object | P1n, 80 cm | high-contrast conductor; material sensitivity |
| 4 | wooden chair | P1, 120 cm | distance dependence: does it survive outside the near field? |

Record the object's type, dimensions, material and orientation in `--notes`.
The label is always `object_in_zone`; the object identity is an attribute, not a
class.

## 2. Mark the footprint

Put a floor mark around the object's footprint at P1n and at P1. The object must
return to the same footprint and the same orientation every cycle. A 20 cm shift
is the size of the Fresnel radius and is a different condition.

## 3. Capture

Five cycles, 90 s per block, **20 s guard** for placement/removal (50 s of
usable data per block; a 60 s pilot block is acceptable if placement is quick):

```bash
./tools/record_session.sh --label alternating --alternate 90 --cycles 5 --guard 20 \
    --condition-a empty_room --condition-b object_in_zone \
    --distance-cm 260 --height-cm 88 \
    --subject-distance-cm 80 --position-text "P1n (80 cm from the node)" \
    --notes "wooden chair, 45x45x90 cm, back to the window, footprint marked"
```

From the phone:

```bash
./record_remote.sh --alternate 90 --cycles 5 --guard 20 \
    --condition-a empty_room --condition-b object_in_zone \
    --subject-distance-cm 80 --position-text "P1n (80 cm from the node)" \
    --notes "wooden chair, 45x45x90 cm, back to the window, footprint marked"
```

For P1 use `--subject-distance-cm 120 --position-text "P1 (120 cm from the node)"`.

## 4. What to do during a block

**`empty_room`:** object out of the room or fully outside the zone; door closed;
nobody in the room.

**`object_in_zone`:** place the object on its footprint, same orientation, then
leave and close the door. The measured block starts after the 20 s guard, so the
placement transit is discarded.

Do not move other furniture between blocks. Do not leave the object in the room
during an `empty_room` block.

## 5. Analysis

```bash
python3 tools/probe_alt.py data/<session>
python3 tools/report_limits.py --out /tmp/object_result data/<session>
```

Read, in this order:

1. **Baseline stability:** the empty blocks must agree; if they step by more than
   ~1 dB, the run is drifting and the object effect is confounded.
2. **Paired delta:** object minus empty, per cycle, in dB. A sign-consistent
   effect in ≥4/5 cycles is the first evidence.
3. **Shape vs gain:** does the object change the 52-subcarrier shape, or only the
   scalar gain? The C1 human control changed shape by ~0.97 dB at 80 cm; a
   comparable object should be compared on the same metric.
4. **Within-recording null:** odd vs even empty blocks. If the empty blocks are
   not interchangeable, do not trust the object contrast.

## 6. Decision rule

- **Positive:** object separates from empty in ≥4/5 cycles, same sign, above the
  within-recording null.
- **Negative:** no consistent separation. Report object size, material and
  distance; that is a boundary result.
- **Near-field only:** detected at 80 cm, not at 120 cm. L2 is a near-field
  object-change detector.
- **Not person-specific:** the object produces the same signature as C1. Then the
  detector is an **environmental-change detector**, not a person-specific one.
  That is the thesis's main conceptual result.

## 7. Record in `session.md`

- object type, dimensions, material, orientation;
- footprint mark and position (P1n/P1);
- door/window state, AP uptime, any other furniture change;
- whether the object was fully removed for every empty block.

## 8. If the first run is negative

Do not tune the analysis. First check the obvious: was the object actually on
the footprint, was it fully removed for empty, was the baseline stable? Then try
a larger object or a closer position. A negative at 80 cm with a small object is
informative; a negative with a chair at 80 cm is a strong boundary result.
