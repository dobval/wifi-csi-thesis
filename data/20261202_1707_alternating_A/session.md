# 20261202_1707_alternating_A

| Field | Value |
|---|---|
| Started (UTC) | 2026-12-02T15:07:00Z |
| Label | `alternating` |
| Placement | `A` |
| Duration requested | 1200 s |
| Exit countdown | 55 s (measurement starts at the first CSI row, ~5 s later) |
| Node → AP distance | 260 cm |
| Node height (floor) | 88 cm |
| Subject position | P1 (120 cm from the node) |
| Subject distance from node | 120 cm |
| Node mount | `taped` |
| USB cable broken at | `pc-end` |
| Subject | _ |
| Rig | ESP32-S3-DevKitC-1 N16R8, on-module PCB antenna |
| Firmware | esp-csi `8633d67` |
| Console | 921600 baud, CH343 → `/dev/ttyACM0` |
| Operator | operator@workstation |

**Notes:** a person moving through P1 and back to the farthest room corner at around 10 second intervals

## Occupancy timeline

<!-- Scripted entry/exit times, or why the label holds for the whole capture. -->

## Alternating schedule

One continuous capture, both conditions, so between-block drift is common-mode.
Machine-readable boundaries in `schedule.csv` (seconds from the first CSI row);
`guard_s` is discarded at each end of every block.

```
ALTERNATING SCHEDULE — 10 cycles x 60s per block (1200s)

Contrast: person_in_zone_moving  <->  empty_room

Start the phone timer the instant you press Enter. The measurement begins
55s + ~5s boot after that, i.e. at phone time ~60s, so:
  - block boundaries are phone readings 120s, 180s, ...
  - the first 20s and last 20s of each block are discarded as transition
  - floor marks and posture: docs/layout.md

block  condition                ready by   what to do
1      person_in_zone_moving    60s        walk slowly along the node-AP line, past the marked position
2      empty_room               120s       out of the room, door closed, nobody else in
3      person_in_zone_moving    180s       walk slowly along the node-AP line, past the marked position
4      empty_room               240s       out of the room, door closed, nobody else in
5      person_in_zone_moving    300s       walk slowly along the node-AP line, past the marked position
6      empty_room               360s       out of the room, door closed, nobody else in
7      person_in_zone_moving    420s       walk slowly along the node-AP line, past the marked position
8      empty_room               480s       out of the room, door closed, nobody else in
9      person_in_zone_moving    540s       walk slowly along the node-AP line, past the marked position
10     empty_room               600s       out of the room, door closed, nobody else in
11     person_in_zone_moving    660s       walk slowly along the node-AP line, past the marked position
12     empty_room               720s       out of the room, door closed, nobody else in
13     person_in_zone_moving    780s       walk slowly along the node-AP line, past the marked position
14     empty_room               840s       out of the room, door closed, nobody else in
15     person_in_zone_moving    900s       walk slowly along the node-AP line, past the marked position
16     empty_room               960s       out of the room, door closed, nobody else in
17     person_in_zone_moving    1020s      walk slowly along the node-AP line, past the marked position
18     empty_room               1080s      out of the room, door closed, nobody else in
19     person_in_zone_moving    1140s      walk slowly along the node-AP line, past the marked position
20     empty_room               1200s      out of the room, door closed, nobody else in
```

## Capture result

```
{
  "port": "/dev/ttyACM0",
  "baud": 921600,
  "out": "<repo>/data/20261202_1707_alternating_A/csi.csv",
  "started_unix_ns": 1796224075681783554,
  "stopped_unix_ns": 1796225281067397242,
  "elapsed_s": 1205.386,
  "boot_wait_s": 5.207,
  "first_csi_unix_ns": 1796224080888643271,
  "csi_span_s": 1200.179,
  "bytes": 52021855,
  "total_lines": 120288,
  "csi_rows": 120179,
  "rows_per_s": 100.134,
  "malformed_csi_rows": 0,
  "trailing_partial_line": false,
  "non_csi_lines": 109,
  "non_csi_samples": [
    "Build:Mar 27 2021",
    "rst:0x15 (USB_UART_CHIP_RESET),boot:0x8 (SPI_FAST_FLASH_BOOT)",
    "Saved PC:0x40041a76",
    "SPIWP:0xee",
    "mode:DIO, clock div:1",
    "load:0x3fce2810,len:0x1828",
    "load:0x403c8700,len:0x4",
    "load:0x403c8704,len:0xcf8",
    "load:0x403cb700,len:0x2ed0",
    "entry 0x403c891c",
    "\u001b[0;32mI (26) boot: ESP-IDF v5.3.6 2nd stage bootloader\u001b[0m",
    "\u001b[0;32mI (27) boot: compile time Nov 24 2026 12:35:25\u001b[0m",
    "\u001b[0;32mI (27) boot: Multicore bootloader\u001b[0m",
    "\u001b[0;32mI (27) boot: chip revision: v0.2\u001b[0m",
    "\u001b[0;32mI (28) boot: efuse block revision: v1.4\u001b[0m",
    "\u001b[0;32mI (28) boot.esp32s3: Boot SPI Speed : 80MHz\u001b[0m",
    "\u001b[0;32mI (29) boot.esp32s3: SPI Mode       : DIO\u001b[0m",
    "\u001b[0;32mI (29) boot.esp32s3: SPI Flash Size : 16MB\u001b[0m",
    "\u001b[0;32mI (30) boot: Enabling RNG early entropy source...\u001b[0m",
    "\u001b[0;32mI (30) boot: Partition Table:\u001b[0m"
  ],
  "first_seq": "0",
  "last_seq": "120178",
  "channels": {
    "6": 120179
  },
  "max_interrow_gap_ms": 5206.88,
  "last_board_local_timestamp_us": "1205569408"
}```

- finished (UTC): 2026-12-02T15:28:01Z
- capture worker exit code: 0
- AP identifier: `ap_1` (opaque label; MAC only in csi.csv)
