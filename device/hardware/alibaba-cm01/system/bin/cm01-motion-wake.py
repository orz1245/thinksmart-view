#!/usr/bin/env python3
"""CM-01 UVC camera motion-based screen wake daemon.

Captures low-FPS 160x120 grayscale frames from the built-in UVC camera when the screen
is blanked/dimmed, computes frame-to-frame mean absolute difference (MAD), and triggers
a screen wake when sustained motion is detected. Yields the camera immediately whenever
intercom/doccam is active or the screen is already awake.
"""
from __future__ import annotations

import glob
import json
import os
import select
import signal
import stat
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

FRAME_W = 160
FRAME_H = 120
FRAME_BYTES = FRAME_W * FRAME_H

FPS = max(1, min(5, int(os.environ.get('CM01_MOTION_FPS', '1'))))
DIFF_THRESHOLD = float(os.environ.get('CM01_MOTION_MAD', '12.0'))
PIXEL_DELTA = int(os.environ.get('CM01_MOTION_PIXEL_DELTA', '24'))
MIN_CHANGED_RATIO = float(os.environ.get('CM01_MOTION_RATIO', '0.035'))
CONFIRM_FRAMES = max(1, int(os.environ.get('CM01_MOTION_CONFIRM', '2')))
COOLDOWN_SEC = float(os.environ.get('CM01_MOTION_COOLDOWN', '15.0'))
QUIET_START_HOUR = int(os.environ.get('CM01_MOTION_QUIET_START', '23'))
QUIET_END_HOUR = int(os.environ.get('CM01_MOTION_QUIET_END', '7'))

RUNTIME_DIR = Path(os.environ.get('XDG_RUNTIME_DIR') or f'/run/user/{os.getuid()}')
HINT_PATH = RUNTIME_DIR / 'thinksmart-screen.json'
INTERCOM_FLAG = RUNTIME_DIR / 'intercom-call-active'
BACKLIGHT_PATH = Path('/sys/class/backlight/backlight/brightness')


def in_quiet_hours(hour: int | None = None) -> bool:
    if QUIET_START_HOUR == QUIET_END_HOUR:
        return False
    h = datetime.now().hour if hour is None else hour
    if QUIET_START_HOUR > QUIET_END_HOUR:
        return h >= QUIET_START_HOUR or h < QUIET_END_HOUR
    return QUIET_START_HOUR <= h < QUIET_END_HOUR


def is_screen_blanked() -> bool:
    try:
        raw = int(BACKLIGHT_PATH.read_text(encoding='utf-8').strip())
        return raw <= 2
    except (OSError, ValueError):
        return False


def frame_motion_metrics(prev: bytes, curr: bytes, pixel_delta: int = PIXEL_DELTA) -> tuple[float, float]:
    """Return (mean_abs_diff, changed_pixel_ratio) between two equal-length grayscale frames."""
    n = min(len(prev), len(curr))
    if n == 0:
        return 0.0, 0.0
    total_diff = 0
    changed = 0
    for a, b in zip(prev[:n], curr[:n]):
        d = a - b if a >= b else b - a
        total_diff += d
        if d >= pixel_delta:
            changed += 1
    return total_diff / n, changed / n


def detect_motion(prev: bytes, curr: bytes) -> bool:
    mad, ratio = frame_motion_metrics(prev, curr)
    return mad >= DIFF_THRESHOLD and ratio >= MIN_CHANGED_RATIO


def find_uvc_dev() -> str | None:
    forced = os.environ.get('TS_CAM_DEVICE', '').strip()
    if forced:
        try:
            if stat.S_ISCHR(os.stat(forced).st_mode):
                return forced
        except OSError:
            return None
    for dev in sorted(glob.glob('/dev/video*'), key=lambda p: (len(p), p)):
        try:
            if not stat.S_ISCHR(os.stat(dev).st_mode):
                continue
            out = subprocess.check_output(
                ['v4l2-ctl', '--device', dev, '--all'],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=3,
            )
        except Exception:
            continue
        if 'Driver name' in out and 'uvcvideo' in out and 'Video Capture' in out:
            if 'Device Caps' in out and 'Video Capture' not in out.split('Device Caps', 1)[1]:
                continue
            return dev
    return None


def trigger_wake() -> None:
    data: dict = {}
    try:
        parsed = json.loads(HINT_PATH.read_text(encoding='utf-8'))
        if isinstance(parsed, dict):
            data = parsed
    except (OSError, ValueError):
        pass
    data['dim'] = False
    data['wake_ts'] = int(time.time())
    data['wake_source'] = 'cm01-motion'
    tmp = HINT_PATH.with_suffix('.motion.tmp')
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        os.replace(tmp, HINT_PATH)
    except OSError as exc:
        print(f'cm01-motion-wake: failed to write wake hint: {exc}', file=sys.stderr, flush=True)


def _stop_proc(proc: subprocess.Popen | None) -> None:
    if proc is None:
        return
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except Exception:
            proc.kill()
            try:
                proc.wait(timeout=1)
            except Exception:
                pass


def main() -> int:
    stopping = False

    def _on_sig(_sig, _frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, _on_sig)
    signal.signal(signal.SIGINT, _on_sig)

    last_wake = 0.0
    proc: subprocess.Popen | None = None
    prev_frame: bytes | None = None
    hits = 0
    buf = bytearray()

    try:
        while not stopping:
            if INTERCOM_FLAG.exists() or in_quiet_hours() or not is_screen_blanked():
                if proc is not None:
                    _stop_proc(proc)
                    proc = None
                    prev_frame = None
                    hits = 0
                    buf.clear()
                time.sleep(1.0)
                continue

            if proc is None:
                dev = find_uvc_dev()
                if not dev:
                    time.sleep(5.0)
                    continue
                cmd = [
                    'ffmpeg', '-hide_banner', '-loglevel', 'error',
                    '-f', 'v4l2', '-framerate', str(FPS), '-video_size', '320x240', '-i', dev,
                    '-vf', f'scale={FRAME_W}:{FRAME_H},format=gray',
                    '-f', 'rawvideo', '-pix_fmt', 'gray', 'pipe:1',
                ]
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
                prev_frame = None
                hits = 0
                buf.clear()

            assert proc.stdout is not None
            rlist, _, _ = select.select([proc.stdout], [], [], 0.5)
            if not rlist:
                if proc.poll() is not None:
                    _stop_proc(proc)
                    proc = None
                    time.sleep(2.0)
                continue
            chunk = proc.stdout.read(FRAME_BYTES)
            if not chunk:
                _stop_proc(proc)
                proc = None
                time.sleep(2.0)
                continue
            buf.extend(chunk)
            while len(buf) >= FRAME_BYTES:
                frame = bytes(buf[:FRAME_BYTES])
                del buf[:FRAME_BYTES]
                if prev_frame is not None and detect_motion(prev_frame, frame):
                    hits += 1
                    now = time.monotonic()
                    if hits >= CONFIRM_FRAMES and (now - last_wake) >= COOLDOWN_SEC:
                        trigger_wake()
                        last_wake = now
                        hits = 0
                else:
                    hits = 0
                prev_frame = frame
    finally:
        _stop_proc(proc)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
