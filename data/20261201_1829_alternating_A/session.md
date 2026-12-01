# 20261201_1829_alternating_A

| Field | Value |
|---|---|
| Started (UTC) | 2026-12-01T16:29:13Z |
| Label | `alternating` |
| Placement | `A` |
| Duration requested | 900 s |
| Exit countdown | 85 s (measurement starts at the first CSI row, ~5 s later) |
| Node → AP distance | 260 cm |
| Node height (floor) | 88 cm |
| Subject position | P1n (80 cm from the node, measured at the center of the bag and at the edge of the controller, the bag's long side is perpendicularto the AP-ESP path) |
| Subject distance from node | 80 cm |
| Node mount | `taped` |
| USB cable broken at | `pc-end` |
| Subject | _ |
| Rig | ESP32-S3-DevKitC-1 N16R8, on-module PCB antenna |
| Firmware | esp-csi `8633d67` |
| Console | 921600 baud, CH343 → `/dev/ttyACM0` |
| Operator | operator@workstation |

**Notes:** paper bag, 84x30x11.5

## Occupancy timeline

<!-- Scripted entry/exit times, or why the label holds for the whole capture. -->

## Alternating schedule

One continuous capture, both conditions, so between-block drift is common-mode.
Machine-readable boundaries in `schedule.csv` (seconds from the first CSI row);
`guard_s` is discarded at each end of every block.

```
ALTERNATING SCHEDULE — 5 cycles x 90s per block (900s)

Contrast: object_in_zone  <->  empty_room

Start the phone timer the instant you press Enter. The measurement begins
85s + ~5s boot after that, i.e. at phone time ~90s, so:
  - block boundaries are phone readings 180s, 270s, ...
  - the first 20s and last 20s of each block are discarded as transition
  - floor marks and posture: docs/layout.md

block  condition                ready by   what to do
1      object_in_zone           90s        place the object at P1n (80 cm from the node, measured at the center of the bag and at the edge of the controller, the bag's long side is perpendicularto the AP-ESP path), then leave the room
2      empty_room               180s       out of the room, door closed, nobody else in
3      object_in_zone           270s       place the object at P1n (80 cm from the node, measured at the center of the bag and at the edge of the controller, the bag's long side is perpendicularto the AP-ESP path), then leave the room
4      empty_room               360s       out of the room, door closed, nobody else in
5      object_in_zone           450s       place the object at P1n (80 cm from the node, measured at the center of the bag and at the edge of the controller, the bag's long side is perpendicularto the AP-ESP path), then leave the room
6      empty_room               540s       out of the room, door closed, nobody else in
7      object_in_zone           630s       place the object at P1n (80 cm from the node, measured at the center of the bag and at the edge of the controller, the bag's long side is perpendicularto the AP-ESP path), then leave the room
8      empty_room               720s       out of the room, door closed, nobody else in
9      object_in_zone           810s       place the object at P1n (80 cm from the node, measured at the center of the bag and at the edge of the controller, the bag's long side is perpendicularto the AP-ESP path), then leave the room
10     empty_room               900s       out of the room, door closed, nobody else in
```

## Capture result

```
{
  "port": "/dev/ttyACM0",
  "baud": 921600,
  "out": "<repo>/data/20261201_1829_alternating_A/csi.csv",
  "started_unix_ns": 1796142639283117881,
  "stopped_unix_ns": 1796143543961529653,
  "elapsed_s": 904.678,
  "boot_wait_s": 4.609,
  "first_csi_unix_ns": 1796142643891889090,
  "csi_span_s": 900.07,
  "bytes": 39311654,
  "total_lines": 90184,
  "csi_rows": 90075,
  "rows_per_s": 100.076,
  "malformed_csi_rows": 0,
  "trailing_partial_line": true,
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
  "last_seq": "90074",
  "channels": {
    "6": 90075
  },
  "max_interrow_gap_ms": 4608.8,
  "last_board_local_timestamp_us": "904847401"
}```

- finished (UTC): 2026-12-01T16:45:43Z
- capture worker exit code: 0
- AP identifier: `ap_1` (opaque label; MAC only in csi.csv)
