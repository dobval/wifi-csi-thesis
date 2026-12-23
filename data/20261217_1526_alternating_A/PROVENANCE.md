# Provenance — 20261217_1526_alternating_A

- **Original SD meta file absent.** Files on tag `1797513989` were `csi_1797513989.bin`,
  `feat_1797513989.csv`, `clock_1797513989.csv`, `schedule_1797513989.csv`, and
  `decision_1797513989.csv`; no `meta_1797513989.txt` was present on the card
  (list at extraction). `meta.txt` here is reconstructed from the firmware
  constants and is marked as reconstructed; no raw data was altered.
- **Block-order uncertainty resolved from the live log.** The operator could
  not remember whether the 60 s pre-roll was observed. Block 1 (`empty_room`,
  13:27:19–13:28:19 UTC) has 0/50 moving predictions and nsd 0.252; block 2
  (`person_in_zone_moving`, 13:28:19–13:29:19 UTC) has 49/50 moving
  predictions and nsd 0.408. The run therefore started with `empty_room` after
  the pre-roll; labels are correct and unchanged.
- **Pre-roll gaps:** two raw sequence gaps (45 and 2 records) at board ~39.09 s
  and ~39.12 s, before block 1 (starts at 60.43 s after reset); no measured
  block is affected.
- **Boot artifacts from plugging the live ESP into the PC** were separate tags
  `1797514706` and `1797515395` (small / 0-byte CSI, no completed blocks);
  they are not part of this session and were deleted from the SD on
  2026-12-22 (`/sdcard/cleanup.log`).
- Original tag `1797513989`; session starts 2026-12-17T13:26:29Z (2026-12-17
  15:26 EET).
