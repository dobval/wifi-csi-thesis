# Standalone storage soak — 2026-12-09

First successful end-to-end microSD capture from Rig A after the storage
bring-up. This is a **storage/soak check**, not a protocol session; the card
contains no labelled empty/object/motion blocks and is not part of an L1/L2
dataset.

## Setup

- Rig A: ESP32-S3-DevKitC-1 N16R8, `firmware/standalone` at `4fc5d1f`.
- SD SPI at **4 MHz** (GPIO10–13, CS pull-up 10 kΩ, common GND).
- **16 GB FAT32** microSDHC.
- SD socket 3V3 monitored with a 10 kΩ/10 kΩ divider into GPIO4 (ADC1_CH3).
  Decoupling at the socket is **not fitted**.

The original 512 GB SDXC card was **defective**: it mounted and read, but
locked up on the first multi-megabyte write and required a full power cycle.
`f3probe` confirmed the card was bad. It is not used anymore.

## Pre-fsync failure

An earlier 10-minute run wrote 17.3 MB but produced **0-byte** capture files.
`fflush()` reaches FatFS, but FatFS only writes the directory entry size on
`f_sync`/`f_close`; a reset therefore left the files with a stale size. The
firmware now calls `fsync()` once per second for the raw, feature and clock
files. The two files on the copied card show the before/after clearly:

```
0     csi_1796845900.bin        # pre-fsync soak
12M   csi_1796846684.bin        # synced soak
```

## Verification

Copied to `~/csi_16gb/` and checked with the project validator:

```bash
python3 tools/check_standalone.py ~/csi_16gb --tag 1796846684
```

```
raw records : 40,423  (11.6 MB, 286 B each)
seq         : 0..40422  gaps=0
board span  : 403.1 s  mean rate 100.3 Hz
feat rows   : 375  cols=110  non-finite rows=0
clock rows  : 375
meta:
  firmware=standalone-v1
  start_epoch=1796846684
  record_size=286
  pin_cs=10
  pin_mosi=11
  pin_sck=12
  pin_miso=13
  sd_freq_khz=4000
  valid_subcarriers=1-26,38-63
```

**Pass:** contiguous sequence, expected ~100 Hz, no non-finite feature rows.

## Rail

The socket sat at **~3.22 V** nominal during the run, with brief single-sample
dips to **2.66–3.0 V** during card writes and occasional 1–1.5 s slow
writes/flushes. The 16 GB card tolerated all of them; the run had no write
failures and no ring drops in the last 5-minute monitoring window. The dips are
still worth removing with 100 nF + 10 µF at the socket before trying 10 MHz.

## Follow-up

1. Optional: fit 100 nF + 10 µF and try 10 MHz only if the 4 MHz soak becomes
   unreliable. 4 MHz is the planned operating clock; the stream needs ~29 KB/s
   and 4 MHz SPI provides roughly 250 KB/s.
2. Re-tape/powerbank the rig and re-record the empty baseline before comparing
   with the PC captures (the SD wiring is a new reflector).
3. The raw capture is kept outside the repository (`~/csi_16gb/`); only this
   verification note is committed.
