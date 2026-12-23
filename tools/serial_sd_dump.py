#!/usr/bin/env python3
"""Receive SD-card files streamed by standalone SD_DUMP_MODE over UART.

The firmware frames each file as:
    FILE_BEGIN,<name>,<size>\\n
    <size raw bytes>
    \\nFILE_END,<name>,<size>,<crc32>\\n
and ends with DUMP_DONE,<n>.

    python3 tools/serial_sd_dump.py --port /dev/ttyACM0 --out-dir ~/csi_16gb

Files are written to --out-dir and CRC32-verified. No pyserial dependency.
"""
from __future__ import annotations

import argparse
import fcntl
import os
import struct
import sys
import termios
import time
import zlib


def _set_modem_lines(fd: int, dtr: bool, rts: bool) -> None:
    bits = (termios.TIOCM_DTR if dtr else 0) | (termios.TIOCM_RTS if rts else 0)
    fcntl.ioctl(fd, termios.TIOCMBIC,
                struct.pack("I", termios.TIOCM_DTR | termios.TIOCM_RTS))
    if bits:
        fcntl.ioctl(fd, termios.TIOCMBIS, struct.pack("I", bits))


def open_raw_port(port: str, baud: int,
                  reset: bool = True) -> int:
    fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    attrs = termios.tcgetattr(fd)
    iflag, oflag, cflag, lflag = attrs[0], attrs[1], attrs[2], attrs[3]
    iflag &= ~(termios.IGNBRK | termios.BRKINT | termios.PARMRK |
               termios.ISTRIP | termios.INLCR | termios.IGNCR |
               termios.ICRNL | termios.IXON | termios.IXOFF | termios.IXANY)
    oflag &= ~termios.OPOST
    lflag &= ~(termios.ECHO | termios.ECHONL | termios.ICANON |
               termios.ISIG | termios.IEXTEN)
    cflag &= ~(termios.CSIZE | termios.PARENB | termios.CSTOPB | termios.CRTSCTS)
    cflag |= termios.CS8 | termios.CREAD | termios.CLOCAL
    speed = getattr(termios, f"B{baud}")
    attrs[0], attrs[1], attrs[2], attrs[3] = iflag, oflag, cflag, lflag
    attrs[4], attrs[5] = speed, speed
    attrs[6][termios.VMIN] = 0
    attrs[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, attrs)
    # Deassert DTR/RTS (logical HIGH == bit clear) so the chip runs; then
    # pulse RTS asserted (EN low) to hard-reset, matching esp_pylib.hard_reset.
    _set_modem_lines(fd, False, False)
    time.sleep(0.1)
    if reset:
        fcntl.ioctl(fd, termios.TIOCMBIS, struct.pack("I", termios.TIOCM_RTS))
        time.sleep(0.1)
        fcntl.ioctl(fd, termios.TIOCMBIC, struct.pack("I", termios.TIOCM_RTS))
        time.sleep(0.1)
    termios.tcflush(fd, termios.TCIOFLUSH)
    return fd


class Reader:
    def __init__(self, fd: int):
        self.fd = fd
        self.buf = bytearray()
        self.last_data = time.time()

    def _read_more(self, timeout: float) -> bool:
        import select
        r, _, _ = select.select([self.fd], [], [], 0.05)
        if not r:
            if time.time() - self.last_data > timeout:
                raise TimeoutError(f"no data for {timeout:.0f}s")
            return False
        chunk = os.read(self.fd, 65536)
        if chunk:
            self.buf.extend(chunk)
            self.last_data = time.time()
            return True
        return False

    def wait_for_text_marker(self, timeout: float):
        """Discard noise until a FILE_BEGIN/DUMP_DONE/DUMP_MOUNT_FAIL line."""
        markers = (b"FILE_BEGIN,", b"DUMP_DONE,", b"DUMP_MOUNT_FAIL", b"FILE_ERROR,")
        while True:
            positions = [(self.buf.find(m), m) for m in markers]
            positions = [(i, m) for i, m in positions if i >= 0]
            if positions:
                i, m = min(positions, key=lambda x: x[0])
                nl = self.buf.find(b"\n", i)
                if nl < 0:
                    self._read_more(timeout)
                    continue
                line = bytes(self.buf[i:nl]).decode("ascii", "replace").strip()
                del self.buf[:nl + 1]
                return line
            if len(self.buf) > 64:
                del self.buf[:-64]
            self._read_more(timeout)

    def read_exact(self, n: int, timeout: float) -> bytes:
        while len(self.buf) < n:
            self._read_more(timeout)
        data = bytes(self.buf[:n])
        del self.buf[:n]
        return data

    def read_line(self, timeout: float) -> str:
        while True:
            nl = self.buf.find(b"\n")
            if nl >= 0:
                line = bytes(self.buf[:nl]).decode("ascii", "replace").strip()
                del self.buf[:nl + 1]
                return line
            self._read_more(timeout)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="/dev/ttyACM0")
    ap.add_argument("--baud", type=int, default=921600)
    ap.add_argument("--out-dir", default=os.path.expanduser("~/csi_16gb"))
    ap.add_argument("--timeout", type=float, default=420.0,
                    help="idle timeout in seconds")
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    fd = open_raw_port(args.port, args.baud)
    rd = Reader(fd)
    files = 0
    total_bytes = 0
    errors = 0
    try:
        while True:
            line = rd.wait_for_text_marker(args.timeout)
            if line.startswith("DUMP_MOUNT_FAIL"):
                print("firmware reported DUMP_MOUNT_FAIL", file=sys.stderr)
                return 2
            if line.startswith("DUMP_DONE,"):
                print(f"dump complete: {files} files, {total_bytes:,} bytes, errors={errors}")
                return 0 if errors == 0 else 1
            if line.startswith("FILE_ERROR"):
                print(line, file=sys.stderr)
                errors += 1
                continue
            if not line.startswith("FILE_BEGIN,"):
                print("unexpected line:", line, file=sys.stderr)
                continue
            parts = line.split(",")
            if len(parts) != 3:
                print("bad FILE_BEGIN:", line, file=sys.stderr)
                errors += 1
                continue
            name = parts[1]
            size = int(parts[2])
            data = rd.read_exact(size, args.timeout)
            # firmware emits \nFILE_END,...; skip blank lines/noise
            while True:
                end = rd.read_line(args.timeout)
                if not end:
                    continue
                if end.startswith("FILE_END,"):
                    break
                if end.startswith("DUMP_DONE") or end.startswith("FILE_BEGIN"):
                    print("protocol desync at", end[:80], file=sys.stderr)
                    return 3
            ep = end.split(",")
            ok_name = len(ep) >= 4 and ep[1] == name
            ok_size = len(ep) >= 4 and int(ep[2]) == size
            crc_dev = int(ep[3], 16) if len(ep) >= 4 else -1
            crc_host = zlib.crc32(data) & 0xFFFFFFFF
            if not (ok_name and ok_size and crc_dev == crc_host):
                print(f"CRC/size mismatch for {name}: dev={crc_dev:08x} host={crc_host:08x}",
                      file=sys.stderr)
                safe_name = os.path.basename(name)
                with open(os.path.join(args.out_dir, safe_name + ".bad"), "wb") as f:
                    f.write(data)
                errors += 1
                continue
            safe_name = os.path.basename(name)
            path = os.path.join(args.out_dir, safe_name)
            with open(path, "wb") as f:
                f.write(data)
            files += 1
            total_bytes += size
            print(f"  {safe_name}  {size:,} B  crc={crc_host:08x}")
            sys.stdout.flush()
    except TimeoutError as exc:
        print(f"timeout: {exc} (files={files}, bytes={total_bytes:,})", file=sys.stderr)
        return 4
    finally:
        try:
            os.close(fd)
        except OSError:
            pass


if __name__ == "__main__":
    sys.exit(main())
