#!/usr/bin/env python3
"""Single local app for retrospective CSI activity playback.

    python3 tools/radar_app.py [--root DIR ...] [--port 8765] [--open]
    python3 tools/radar_app.py --live-host ESP_IP   # also serve /live

Starts a localhost server with one frontend (`tools/radar_viewer.html`) and
auto-discovers recordings:

- every session folder under `data/` (PC `csi.csv` or standalone binary, with
  `schedule.csv`), and
- optional `--root` folders: either session folders or SD-card dumps with
  `csi_<tag>.bin` + `schedule_<tag>.csv` (e.g. `--root ~/csi_16gb`).

The server prepares features on demand using the same 52-valid-subcarrier mask
and feature definitions as the analysis tools, and optionally overlays a model
decision log (`decision*.csv`) found in the session folder, the SD root, or
`results/`. Nothing is embedded per recording: the single UI loads a session
from the API. Browser: http://127.0.0.1:<port>/
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import glob
import json
import math
import os
import re
import socket
import struct
import sys
import threading
import time
import urllib.parse
from collections import deque
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import csi_common as cc  # noqa: E402
from parse_standalone import record_fmt  # noqa: E402

DATA_ROOT = os.path.join(ROOT, "data")
RESULTS_ROOT = os.path.join(ROOT, "results")
VIEWER = os.path.join(ROOT, "tools/radar_viewer.html")
LIVE_VIEWER = os.path.join(ROOT, "tools/radar_live.html")
DEFAULT_GUARD_S = 10.0
APP_CACHE_VERSION = 2




# ---------------------------------------------------------------------------
# Experimental live telemetry (UDP from ESP32-S3, see LIVE_TELEMETRY)
# ---------------------------------------------------------------------------

LIVE_PKT = struct.Struct("<IBBHIIffff52f")
LIVE_MAGIC = 0x4353494C  # bytes "LSIC" little-endian
LIVE_MAX_FRAMES = 600


def decode_live_packet(data):
    if len(data) != LIVE_PKT.size:
        return None
    vals = LIVE_PKT.unpack(data)
    magic, version, flags, seq, unix_s, board_ms, rssi, gain_db, nsd, prob = vals[:10]
    if magic != LIVE_MAGIC or version != 1:
        return None
    act = vals[10:]
    has_model = bool(flags & 1) and prob >= 0.0
    return {
        "seq": int(seq),
        "unix_s": int(unix_s),
        "board_ms": int(board_ms),
        "rssi": round(float(rssi), 2),
        "gain_db": round(float(gain_db), 2),
        "nsd": round(float(nsd), 5),
        "prob": round(float(prob), 5) if has_model else None,
        "motion": (bool(flags & 2) if has_model else None),
        "act": [round(float(v), 5) for v in act],
    }


class LiveState:
    def __init__(self, log_path=None):
        self.frames = deque(maxlen=LIVE_MAX_FRAMES)
        self.count = 0
        self.lock = threading.Lock()
        self.last_rx = 0.0
        self.rx_times = deque(maxlen=20)
        self.log_path = log_path
        self.log_lock = threading.Lock()
        if log_path:
            os.makedirs(os.path.dirname(log_path), exist_ok=True)
            self.log_event({"event": "server_start", "log": os.path.basename(log_path)})

    def _append_log(self, rec):
        if not self.log_path:
            return
        line = json.dumps(rec, separators=(",", ":"), allow_nan=False) + "\n"
        with self.log_lock:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(line)

    def log_event(self, rec):
        try:
            rec = dict(rec)
            rec["t_wall"] = round(time.time(), 3)
            self._append_log(rec)
        except (OSError, ValueError):
            pass

    def add(self, frame, t_rx):
        with self.lock:
            self.count += 1
            frame["n"] = self.count
            frame["t_rx"] = round(t_rx, 3)
            self.frames.append(frame)
            self.last_rx = t_rx
            self.rx_times.append(t_rx)
            rate = 0.0
            if len(self.rx_times) >= 2:
                dt = self.rx_times[-1] - self.rx_times[0]
                if dt > 0:
                    rate = (len(self.rx_times) - 1) / dt
            self.rate_hz = round(rate, 2)
            logrec = dict(frame)
            logrec["event"] = "frame"
            logrec["t_wall"] = round(t_rx, 3)
        self._append_log(logrec)

    def snapshot(self, since=None, limit=160):
        now = time.time()
        with self.lock:
            age = (now - self.last_rx) if self.last_rx else None
            if since is None:
                frames = list(self.frames)[-limit:]
            else:
                frames = [f for f in self.frames if f["n"] > since]
            return {
                "now": self.count,
                "frames": frames,
                "age_s": None if age is None else round(age, 2),
                "rate_hz": getattr(self, "rate_hz", 0.0),
                "listening": True,
            }


def live_tcp_client(state, host, port, stop_event, quiet=False):
    while not stop_event.is_set():
        sock = None
        try:
            sock = socket.create_connection((host, port), timeout=2.0)
            sock.settimeout(1.0)
            if not quiet:
                print(f"Live telemetry: connected to {host}:{port}")
            state.log_event({"event": "tcp_connected", "host": host, "port": port})
            buf = b""
            last_data = time.time()
            while not stop_event.is_set():
                try:
                    data = sock.recv(4096)
                except socket.timeout:
                    if time.time() - last_data > 5.0:
                        state.log_event({"event": "tcp_disconnected", "reason": "stale"})
                        break
                    continue
                if not data:
                    state.log_event({"event": "tcp_disconnected", "reason": "eof"})
                    break
                last_data = time.time()
                buf += data
                while len(buf) >= LIVE_PKT.size:
                    frame = decode_live_packet(buf[:LIVE_PKT.size])
                    if frame is None:
                        buf = buf[1:]
                        continue
                    buf = buf[LIVE_PKT.size:]
                    state.add(frame, time.time())
        except OSError as exc:
            state.log_event({"event": "tcp_disconnected", "reason": str(exc)})
        finally:
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
        if not stop_event.is_set():
            time.sleep(1.0)

# ---------------------------------------------------------------------------
# Session discovery
# ---------------------------------------------------------------------------

def parse_kv_file(path):
    out = {}
    if not path or not os.path.isfile(path):
        return out
    for line in open(path, encoding="utf-8", errors="replace"):
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip('"')
    return out


def parse_md_table(path):
    out = {"notes": ""}
    if not path or not os.path.isfile(path):
        return out
    in_notes = False
    notes = []
    for line in open(path, encoding="utf-8", errors="replace"):
        m = re.match(r"\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|", line)
        if m:
            out[m.group(1)] = m.group(2).strip("` ")
        if line.startswith("**Notes:**"):
            in_notes = True
            notes.append(line.replace("**Notes:**", "").strip())
        elif in_notes:
            if not line.strip() or line.startswith("##"):
                in_notes = False
            else:
                notes.append(line.strip())
    out["notes"] = " ".join(notes)
    return out


def fmt_started_utc(started: str) -> str:
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})Z", started or "")
    if not m:
        return started or ""
    try:
        d = dt.datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)),
                        int(m.group(4)), int(m.group(5)), int(m.group(6)))
    except ValueError:
        return started
    return d.strftime("%-d %b %Y · %H:%M UTC")


def friendly_label(name: str) -> str:
    m = re.match(r"(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})_(.+)$", name or "")
    if not m:
        return name
    try:
        d = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return name
    return f"{d.strftime('%-d %b %Y')} · {m.group(4)}:{m.group(5)} local · {m.group(6)}"


def clean_md(s):
    if not s:
        return ""
    s = s.replace("**", "")
    return s.strip()


def first_csi_timestamp(session_dir):
    with open(os.path.join(session_dir, "csi.csv"), newline="") as f:
        for row in csv.reader(f):
            if len(row) >= 19 and row[0] == "CSI_DATA":
                return int(row[18])
    raise ValueError(f"no CSI_DATA rows in {session_dir}/csi.csv")


def guard_from_capture_env(session_dir):
    env = parse_kv_file(os.path.join(session_dir, "capture.env"))
    for k in ("GUARD", "START_GUARD"):
        if k in env:
            try:
                return float(env[k])
            except ValueError:
                pass
    return None


def make_descriptor(session_dir, kind="data", id_prefix=None):
    session_dir = os.path.abspath(session_dir)
    sched = os.path.join(session_dir, "schedule.csv")
    if not os.path.isfile(sched):
        return None
    csv_path = os.path.join(session_dir, "csi.csv")
    bins = sorted(glob.glob(os.path.join(session_dir, "csi_*.bin")))
    if os.path.isfile(csv_path):
        raw = csv_path
    elif bins:
        raw = bins[0]
    else:
        return None
    meta_path = os.path.join(session_dir, "meta.txt")
    if not os.path.isfile(meta_path):
        metas = sorted(glob.glob(os.path.join(session_dir, "meta_*.txt")))
        meta_path = metas[0] if metas else None
    meta = parse_kv_file(meta_path)
    md = parse_md_table(os.path.join(session_dir, "session.md"))
    env = parse_kv_file(os.path.join(session_dir, "capture.env"))
    base = os.path.basename(session_dir.rstrip("/"))
    tag = meta.get("start_epoch")
    if not tag and bins and os.path.basename(raw).startswith("csi_"):
        tag = os.path.basename(raw)[4:-4]
    if tag and not tag.isdigit():
        tag = None
    date = None
    m = re.match(r"(\d{8})_", base)
    if m:
        date = m.group(1)
    if not date and tag and int(tag) > 1_700_000_000:
        date = dt.datetime.fromtimestamp(int(tag), dt.timezone.utc).strftime("%Y%m%d")
    started = md.get("Started (UTC)", "")
    if not date and started:
        date = started.split("T")[0].replace("-", "")
    guard = None
    if env:
        guard = guard_from_capture_env(session_dir)
    if guard is None:
        try:
            guard = float(meta.get("guard_s", DEFAULT_GUARD_S))
        except (TypeError, ValueError):
            guard = DEFAULT_GUARD_S
    name = base if id_prefix is None else f"{id_prefix}/{base}"
    sid = base if id_prefix is None else f"{id_prefix}/{base}"
    return {
        "id": sid,
        "name": name,
        "kind": kind,
        "dir": session_dir,
        "raw": raw,
        "schedule": sched,
        "meta": meta_path,
        "session_md": os.path.join(session_dir, "session.md"),
        "tag": tag,
        "date": date,
        "guard": guard,
        "started": started,
        "md": md,
        "meta_dict": meta,
        "env": env,
    }


def make_tag_descriptor(root_dir, tag, root_label):
    root_dir = os.path.abspath(root_dir)
    raw = os.path.join(root_dir, f"csi_{tag}.bin")
    sched = os.path.join(root_dir, f"schedule_{tag}.csv")
    if not (os.path.isfile(raw) and os.path.isfile(sched)):
        return None
    meta_path = os.path.join(root_dir, f"meta_{tag}.txt")
    meta = parse_kv_file(meta_path)
    date = None
    if tag.isdigit() and int(tag) > 1_700_000_000:
        date = dt.datetime.fromtimestamp(int(tag), dt.timezone.utc).strftime("%Y%m%d")
    started = (dt.datetime.fromtimestamp(int(tag), dt.timezone.utc)
               .strftime("%Y-%m-%dT%H:%M:%SZ") if date else "")
    return {
        "id": f"{root_label}:{tag}",
        "name": f"{root_label}:{tag}",
        "kind": "sd",
        "dir": root_dir,
        "raw": raw,
        "schedule": sched,
        "meta": meta_path if os.path.isfile(meta_path) else None,
        "session_md": os.path.join(root_dir, f"session_{tag}.md")
        if os.path.isfile(os.path.join(root_dir, f"session_{tag}.md")) else None,
        "tag": tag,
        "date": date,
        "guard": DEFAULT_GUARD_S,
        "started": started,
        "md": {},
        "meta_dict": meta,
        "env": {},
    }


def discover_sessions(extra_roots):
    sessions = []
    seen_raw = set()

    def add(desc):
        if not desc:
            return
        key = (desc["raw"], desc["schedule"])
        if key in seen_raw:
            return
        seen_raw.add(key)
        sessions.append(desc)

    if os.path.isdir(DATA_ROOT):
        for name in sorted(os.listdir(DATA_ROOT)):
            add(make_descriptor(os.path.join(DATA_ROOT, name), "data"))

    for root in extra_roots:
        root = os.path.abspath(os.path.expanduser(root))
        if not os.path.isdir(root):
            print(f"warning: --root not found: {root}", file=sys.stderr)
            continue
        root_label = os.path.basename(root.rstrip("/")) or "root"
        # root may itself be a session folder
        desc = make_descriptor(root, "extra", None)
        if desc:
            desc["id"] = f"{root_label}:{os.path.basename(root)}"
            desc["name"] = desc["id"]
            add(desc)
            continue
        # immediate data-style session subfolders
        for sub in sorted(os.listdir(root)):
            p = os.path.join(root, sub)
            if os.path.isdir(p):
                add(make_descriptor(p, "extra", root_label))
        # SD-style tag files at root
        for raw in sorted(glob.glob(os.path.join(root, "csi_*.bin"))):
            tag = os.path.basename(raw)[4:-4]
            if not tag:
                continue
            add(make_tag_descriptor(root, tag, root_label))
    sessions.sort(key=lambda d: (d.get("date") or "", d["name"]), reverse=True)
    return sessions


# ---------------------------------------------------------------------------
# Recording loading and feature computation
# ---------------------------------------------------------------------------

def load_raw(desc):
    """Return (amp[n,52], rssi[n], t_s[n], first_ts_abs, fs)."""
    raw = desc["raw"]
    if raw.endswith(".csv"):
        amp, rssi, t = cc.load_session(desc["dir"])
        first_ts = first_csi_timestamp(desc["dir"])
        return amp, rssi, t, first_ts, 100.0

    rec = record_fmt()
    amps, rssis, ts = [], [], []
    first_raw = None
    prev_raw = 0
    wrap = 0
    with open(raw, "rb") as f:
        while True:
            b = f.read(rec.size)
            if len(b) != rec.size:
                break
            (seq, timestamp, rssi, rate, sig_mode, mcs, cwb, smoothing,
             not_sounding, aggregation, stbc, fec, sgi, noise, channel,
             sec_ch, ant, sig_len, rx_format, length, first_invalid,
             reserved, *iq) = rec.unpack(b)
            if first_raw is None:
                first_raw = timestamp
            else:
                if timestamp + 0x80000000 < prev_raw:
                    wrap += 1 << 32
            prev_raw = timestamp
            ts.append((timestamp + wrap) / 1e6)
            a = np.asarray(iq, dtype=np.float64)
            im = a[2 * cc.VALID_SUBCARRIERS]
            re = a[2 * cc.VALID_SUBCARRIERS + 1]
            amps.append(np.hypot(im, re))
            rssis.append(float(rssi))
    if not amps:
        raise ValueError(f"no records in {raw}")
    amp = np.asarray(amps)
    t = np.asarray(ts) - float(first_raw) / 1e6
    return amp, np.asarray(rssis), t, int(first_raw), 100.0


def parse_schedule(desc, first_ts):
    rows = list(csv.DictReader(open(desc["schedule"], newline="")))
    blocks = []
    if not rows:
        return blocks
    is_us = "start_us" in rows[0]
    for b in rows:
        if is_us:
            ts = (int(b["start_us"]) - first_ts) / 1e6
            te = (int(b["end_us"]) - first_ts) / 1e6
            guard = float(desc.get("guard") if desc.get("guard") is not None else DEFAULT_GUARD_S)
        else:
            ts = float(b["t_start_s"])
            te = float(b["t_end_s"])
            try:
                guard = float(b.get("guard_s", desc.get("guard", DEFAULT_GUARD_S)))
            except ValueError:
                guard = DEFAULT_GUARD_S
        blocks.append({
            "block": int(b["block"]),
            "condition": b["condition"],
            "t_start": round(ts, 3),
            "t_end": round(te, 3),
            "guard": guard,
        })
    return blocks


def band_rms_matrix(a, fs, lo, hi):
    n = a.shape[0]
    x = np.arange(n, dtype=float)
    xc = x - x.mean()
    mean = a.mean(0)
    slope = (xc[:, None] * (a - mean)).sum(0) / (xc * xc).sum()
    det = a - (mean + xc[:, None] * slope)
    F = np.fft.rfft(det, axis=0)
    f = np.fft.rfftfreq(n, 1.0 / fs)
    F[(f < lo) | (f > hi)] = 0
    filt = np.fft.irfft(F, n=n, axis=0)
    return filt.std(0) / (mean + 1e-9)


def compute_features(amp, rssi, t, fps=2.0, fs=100.0):
    tmax = float(t[-1])
    step = 1.0 / fps
    ends = np.arange(1.0, tmax + 1e-9, step)
    out = []
    for te in ends:
        m1 = (t >= te - 1.0) & (t < te)
        m2 = (t >= te - 2.0) & (t < te)
        if m1.sum() < 50 or m2.sum() < 80:
            continue
        a1 = amp[m1]
        mu1 = a1.mean(0)
        sd1 = a1.std(0)
        act = sd1 / (mu1 + 1e-9)
        a2 = amp[m2]
        mu2 = a2.mean(0)
        out.append({
            "t": round(float(te), 3),
            "nsd": float(act.mean()),
            "bp_motion": float(np.median(band_rms_matrix(a2, fs, 0.5, 5.0))),
            "bp_slow": float(np.median(band_rms_matrix(a2, fs, 0.1, 0.5))),
            "gain": float(20.0 * np.log10(mu1.mean() + 1e-12)),
            "rssi": float(rssi[m1].mean()),
            "act": act,
        })
    return out


def load_decisions(path, first_ts):
    rows = list(csv.DictReader(open(path, newline="")))
    if not rows:
        return None
    ts, probs, preds = [], [], []
    for r in rows:
        if r.get("t_end_s"):
            tt = float(r["t_end_s"])
        elif r.get("board_us"):
            tt = (int(r["board_us"]) - first_ts) / 1e6
        elif r.get("t"):
            tt = float(r["t"])
        else:
            continue
        p = r.get("motion_prob", r.get("prob", ""))
        try:
            p = float(p)
        except ValueError:
            continue
        if not math.isfinite(p) or p < 0:
            continue
        m = r.get("motion", r.get("pred", ""))
        try:
            m = int(float(m))
        except ValueError:
            m = 1 if p >= 0.5 else 0
        ts.append(tt)
        probs.append(p)
        preds.append(m)
    if not ts:
        return None
    return {"prob_t": ts, "prob": probs, "prob_pred": preds}


def find_decision(desc, first_ts):
    tag = str(desc.get("tag") or "")
    date = desc.get("date") or ""
    candidates = []
    seen = set()
    patterns = [os.path.join(desc["dir"], "decision*.csv")]
    if os.path.isdir(RESULTS_ROOT):
        patterns.append(os.path.join(RESULTS_ROOT, "**", "decision*.csv"))
    for pat in patterns:
        for p in glob.glob(pat, recursive=True):
            p = os.path.abspath(p)
            if p in seen or not os.path.isfile(p):
                continue
            seen.add(p)
            name = os.path.basename(p)
            in_session = (os.path.dirname(p) == desc["dir"]
                          and (desc.get("kind") == "data"
                               or not tag or tag in name))
            score = 0
            if in_session:
                score += 200
            if tag and tag in name:
                score += 120
            if date and date in name:
                score += 60
            if "replay_device" in name:
                score += 30
            elif "replay" in name:
                score += 20
            if in_session or (tag and tag in name) or (date and date in name):
                candidates.append((score, os.path.getmtime(p), p, in_session))
    candidates.sort(reverse=True)
    for score, mtime, path, in_session in candidates:
        dec = load_decisions(path, first_ts)
        if not dec:
            continue
        name = os.path.basename(path)
        if "replay_device" in name or ("replay" in name and in_session):
            source = "on-device replay"
        elif in_session:
            source = "on-device live"
        else:
            source = "host mirror"
        return dec, source, path
    return None, None, None


def build_session_data(desc):
    amp, rssi, t, first_ts, fs = load_raw(desc)
    blocks = parse_schedule(desc, first_ts)
    frames = compute_features(amp, rssi, t, 2.0, fs)
    meta = desc.get("meta_dict", {})
    md = desc.get("md", {})
    started = desc.get("started") or md.get("Started (UTC)", "")
    subject = clean_md(md.get("Subject position", ""))
    if not subject and "subject_position" in meta:
        subject = meta["subject_position"]
    cycles = meta.get("session_cycles")
    block_s = meta.get("session_block_s")
    if not cycles and blocks:
        cycles = str(max(1, len(blocks) // 2))
    if not block_s and blocks:
        try:
            block_s = str(int(round(blocks[0]["t_end"] - blocks[0]["t_start"])))
        except (TypeError, ValueError):
            block_s = None
    parts = []
    if started:
        parts.append(fmt_started_utc(started).split(" · ")[0])
    parts.append(f"{float(t[-1]):.1f} s")
    if cycles:
        parts.append(f"{cycles} cycles")
    if block_s:
        parts.append(f"{block_s} s blocks")
    subtitle = " · ".join(parts) if parts else desc["name"]

    data = {
        "id": desc["id"],
        "session": desc["name"],
        "title": f"CSI Activity Radar — {desc['name']}",
        "subtitle": subtitle,
        "duration_s": round(float(t[-1]), 3),
        "fs": 2.0,
        "window_s": 1.0,
        "t": [f["t"] for f in frames],
        "nsd": [round(f["nsd"], 5) for f in frames],
        "bp_motion": [round(f["bp_motion"], 5) for f in frames],
        "bp_slow": [round(f["bp_slow"], 5) for f in frames],
        "gain": [round(f["gain"], 4) for f in frames],
        "rssi": [round(f["rssi"], 3) for f in frames],
        "subcarrier_activity": [[round(float(v), 5) for v in f["act"]] for f in frames],
        "blocks": blocks,
        "meta": {
            "kind": desc["kind"],
            "raw": os.path.basename(desc["raw"]),
            "schedule": os.path.basename(desc["schedule"]),
            "tag": desc.get("tag"),
            "guard_s": desc.get("guard"),
        },
    }
    notes = (
        "green = empty · rose = moving · hatched = guard; "
        "traces = min–max 0–1 (2–98%); P = raw probability; spokes = 52 nsd values"
    )
    dec, source, dpath = find_decision(desc, first_ts)
    if dec:
        data.update(dec)
        data["prob_source"] = source
    else:
        data["prob_source"] = None
    data["notes"] = notes
    return data


# ---------------------------------------------------------------------------
# HTTP server
# ---------------------------------------------------------------------------

def session_catalog(sessions):
    payload = []
    for d in sessions:
        payload.append({
            "id": d["id"],
            "name": d["name"],
            "label": friendly_label(d["name"]),
            "kind": d["kind"],
            "date": d.get("date"),
            "tag": d.get("tag"),
            "subtitle": build_short_subtitle(d),
        })
    return payload


class RadarHandler(BaseHTTPRequestHandler):
    server_version = "CSIRadar/1.0"

    def log_message(self, fmt, *args):
        if getattr(self.server, "quiet", False):
            return
        super().log_message(fmt, *args)

    def _send(self, code, body, content_type):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path in ("/", "/index.html", "/radar_viewer.html"):
            if not os.path.isfile(VIEWER):
                self._send(500, "viewer missing", "text/plain; charset=utf-8")
                return
            html = open(VIEWER, encoding="utf-8").read()
            q = urllib.parse.parse_qs(parsed.query)
            sid = q.get("session", [""])[0]
            pre = ""
            if sid and sid in self.server.by_id:
                desc = self.server.by_id[sid]
                data = None
                try:
                    with self.server.lock:
                        if sid in self.server.cache:
                            data = self.server.cache[sid]
                        else:
                            data = build_session_data(desc)
                            self.server.cache[sid] = data
                except Exception:
                    data = None
                if data is not None:
                    try:
                        blob = json.dumps(data, separators=(",", ":"), allow_nan=False)
                        pre = ("<script>window.__PRELOAD__=" + blob + ";</script>")
                        html = html.replace("<!--__PRELOAD__-->", pre)
                    except ValueError:
                        pass
            catalog = session_catalog(self.server.sessions)
            html = html.replace(
                "<!--__PRELOAD_SESSIONS__-->",
                "<script>window.__PRELOAD_SESSIONS__=" +
                json.dumps(catalog, separators=(",", ":")) + ";</script>")
            html = html.replace("<!--__PRELOAD__-->", pre)
            self._send(200, html, "text/html; charset=utf-8")
            return
        if parsed.path in ("/live", "/live.html"):
            if not os.path.isfile(LIVE_VIEWER):
                self._send(500, "live viewer missing", "text/plain; charset=utf-8")
                return
            html = open(LIVE_VIEWER, encoding="utf-8").read()
            snap = self.server.live.snapshot(limit=160)
            blob = json.dumps(snap, separators=(",", ":"), allow_nan=False)
            pre = ("<script>window.__LIVE_PRELOAD__=" + blob + ";</script>")
            html = html.replace("<!--__LIVE_PRELOAD__-->", pre)
            self._send(200, html, "text/html; charset=utf-8")
            return
        if parsed.path == "/api/live":
            q = urllib.parse.parse_qs(parsed.query)
            try:
                since = int(q["since"][0]) if "since" in q else None
            except (TypeError, ValueError):
                since = None
            payload = self.server.live.snapshot(since=since)
            self._send(200, json.dumps(payload, separators=(",", ":"),
                                       allow_nan=False), "application/json")
            return
        if parsed.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if parsed.path == "/api/sessions":
            self._send(200, json.dumps(session_catalog(self.server.sessions)),
                       "application/json")
            return
        if parsed.path == "/api/session":
            sid = urllib.parse.parse_qs(parsed.query).get("id", [""])[0]
            with self.server.lock:
                desc = self.server.by_id.get(sid)
                if not desc:
                    self._send(404, json.dumps({"error": "unknown session"}), "application/json")
                    return
                if sid in self.server.cache:
                    data = self.server.cache[sid]
                else:
                    try:
                        data = build_session_data(desc)
                    except Exception as exc:  # keep server alive; report to UI
                        self._send(500, json.dumps({"error": f"{type(exc).__name__}: {exc}"}),
                                   "application/json")
                        return
                    self.server.cache[sid] = data
            try:
                body = json.dumps(data, separators=(",", ":"), allow_nan=False)
            except ValueError as exc:
                self._send(500, json.dumps({"error": f"non-finite feature: {exc}"}),
                           "application/json")
                return
            self._send(200, body, "application/json")
            return
        self._send(404, "not found", "text/plain; charset=utf-8")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/api/live_event":
            self._send(404, "not found", "text/plain; charset=utf-8")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > 4096:
            self._send(400, json.dumps({"error": "bad body"}), "application/json")
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("not an object")
            ev = {"event": "ui_" + str(payload.get("event", "event"))[:40]}
            for k in ("reason", "mean", "sd", "n", "frames", "nsd",
                      "transition_s", "cal_s"):
                if k in payload:
                    ev[k] = payload[k]
            self.server.live.log_event(ev)
        except (ValueError, UnicodeDecodeError):
            self._send(400, json.dumps({"error": "bad json"}), "application/json")
            return
        self._send(200, "{}", "application/json")


def build_short_subtitle(d):
    md = d.get("md", {})
    meta = d.get("meta_dict", {})
    parts = []
    started = d.get("started") or md.get("Started (UTC)")
    if started:
        parts.append(started.split(" ")[0])
    cycles = meta.get("session_cycles")
    bs = meta.get("session_block_s")
    if cycles and bs:
        parts.append(f"{cycles} × {bs} s")
    if not parts:
        parts.append(d["name"])
    return " · ".join(parts)


class RadarServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, addr, sessions, live_state, quiet=False):
        super().__init__(addr, RadarHandler)
        self.sessions = sessions
        self.by_id = {d["id"]: d for d in sessions}
        self.cache = {}
        self.lock = threading.Lock()
        self.live = live_state
        self.quiet = quiet


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--root", action="append", default=[],
                    help="extra session folder or SD-card dump root; may repeat")
    ap.add_argument("--open", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--live-host", default=None,
                    help="ESP IP/hostname for experimental live telemetry (TCP)")
    ap.add_argument("--live-port", type=int, default=8080,
                    help="TCP port for live telemetry (default 8080)")
    args = ap.parse_args()
    sessions = discover_sessions(args.root)
    if not sessions:
        sys.exit("no sessions discovered (looked in data/ and --root paths)")
    log_dir = os.path.join(RESULTS_ROOT, "live_demo")
    os.makedirs(log_dir, exist_ok=True)
    live_log = os.path.join(log_dir, "live_session.jsonl")
    live = LiveState(log_path=live_log)
    stop_event = threading.Event()
    if args.live_host:
        threading.Thread(target=live_tcp_client,
                         args=(live, args.live_host, args.live_port,
                               stop_event, args.quiet),
                         daemon=True).start()
    srv = RadarServer((args.host, args.port), sessions, live, quiet=args.quiet)
    host, port = srv.server_address
    url = f"http://{host}:{port}/"
    print(f"CSI Activity server at {url}")
    print(f"  live telemetry log: {live_log}")
    print(f"  live visualiser: {url}live")
    if args.live_host:
        print(f"  live telemetry: {args.live_host}:{args.live_port}")
    else:
        print("  live telemetry: pass --live-host <esp-ip> to connect")
    print(f"  discovered {len(sessions)} session(s):")
    for d in sessions[:12]:
        print(f"    - {d['id']}")
    if len(sessions) > 12:
        print(f"    ... and {len(sessions) - 12} more")
    print("Press Ctrl-C to stop.")
    sys.stdout.flush()
    if args.open:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopping")
    finally:
        stop_event.set()
        srv.server_close()

if __name__ == "__main__":
    main()
