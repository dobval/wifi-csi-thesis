# Provenance correction — 20261210_2147_empty_room_A

The firmware always writes a 5 × 60 s alternating schedule
(`empty_room / person_in_zone_static`) starting 60 s after reset. For this
session the operator stayed out of the room for the **entire** run, so every
block was an empty-room block. The alternating labels in the firmware schedule
do not describe the actual condition.

- Original firmware schedule: `schedule_firmware.txt`
  - SHA-256: `fdb95a3433a1d9350e72c155ad491fdd11b7f01fb76626f20e6da17a0bc64b8d`
- Analysis schedule: `schedule.csv` — identical block times and `start_unix`,
  with every `condition` changed to `empty_room`.
- The whole capture after the 10 s start guard is treated as one empty-room
  baseline. No subject/object was present.
