#!/usr/bin/env python3
"""Lightweight dual-system switcher for CM-01 (ThinkSmart View <-> Waydroid)."""
from __future__ import annotations

import json
import os
import re
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BIN = os.environ.get("CM01_WAYDROID_BIN", "/usr/local/bin/cm01-waydroid")
ICON_PATH = os.environ.get("CM01_BACK_ICON", "/usr/local/share/cm01-back-icon.png")
PIN_MODE_FILE = os.environ.get("CM01_PIN_MODE_FILE", "/tmp/cm01_pin_mode")
BIND = ("0.0.0.0", 18099)
PKG_RE = re.compile(r"^[a-zA-Z0-9_.]{3,120}$")
_ACTION_LOCK = threading.Lock()
_BUSY = {"active": False, "action": ""}


def validate_package(pkg: str) -> str:
    """Return stripped Android package name if valid, else empty string."""
    if not isinstance(pkg, str):
        return ""
    s = pkg.strip()
    return s if PKG_RE.match(s) else ""


def _get_status() -> dict:
    raw = ""
    try:
        raw = subprocess.check_output(["waydroid", "status"], stderr=subprocess.STDOUT, text=True, timeout=5)
    except Exception as exc:
        raw = str(exc)
    session = "UNKNOWN"
    container = "UNKNOWN"
    ip = ""
    for line in raw.splitlines():
        s = line.strip()
        if s.startswith("Session:"):
            session = s.split(":", 1)[1].strip()
        elif s.startswith("Container:"):
            container = s.split(":", 1)[1].strip()
        elif s.startswith("IP address:"):
            ip = s.split(":", 1)[1].strip()
    mem_avail = ""
    try:
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemAvailable:"):
                    kb = int(line.split()[1])
                    mem_avail = f"{kb / 1024 / 1024:.2f} GiB"
                    break
    except Exception:
        pass
    frozen = container == "FROZEN"
    return {
        "session": session,
        "container": container,
        "running": session == "RUNNING" and not frozen,
        "frozen": frozen,
        "ip": ip,
        "mem_available": mem_avail,
        "busy": _BUSY["active"],
        "busy_action": _BUSY["action"],
    }


def _run_action(action: str, extra_args: tuple[str, ...] = ()) -> bool:
    if not _ACTION_LOCK.acquire(blocking=False):
        return False

    def worker() -> None:
        _BUSY["active"] = True
        _BUSY["action"] = action
        try:
            subprocess.run([BIN, action, *extra_args], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
        except Exception:
            pass
        finally:
            _BUSY["active"] = False
            _BUSY["action"] = ""
            _ACTION_LOCK.release()

    threading.Thread(target=worker, daemon=True).start()
    return True


INDEX_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no">
<title>CM-01 双系统切换</title>
<style>
  *{box-sizing:border-box}
  body{margin:0;padding:24px;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans CJK SC",sans-serif;background:#0f172a;color:#f8fafc;min-height:100vh;display:flex;align-items:center;justify-content:center}
  .card{width:100%;max-width:440px;background:#1e293b;border-radius:20px;padding:28px;box-shadow:0 20px 40px rgba(0,0,0,.35)}
  h1{margin:0 0 8px;font-size:24px;font-weight:700}
  .sub{margin:0 0 20px;color:#94a3b8;font-size:14px}
  .status{background:#0f172a;border-radius:14px;padding:16px;margin-bottom:20px;font-size:15px;line-height:1.8}
  .badge{display:inline-block;padding:2px 10px;border-radius:999px;font-weight:600;font-size:13px}
  .on{background:#14532d;color:#86efac}
  .warm{background:#713f12;color:#fde047}
  .off{background:#1e3a8a;color:#93c5fd}
  button{width:100%;border:0;border-radius:14px;padding:16px;font-size:17px;font-weight:600;margin-top:10px;cursor:pointer;transition:opacity .15s}
  button:active{opacity:.8}
  button:disabled{opacity:.45;cursor:not-allowed}
  .btn-android{background:#10b981;color:#052e16}
  .btn-home{background:#3b82f6;color:#eff6ff}
  .btn-hard{background:#334155;color:#e2e8f0;font-size:15px;padding:13px}
  .msg{margin-top:14px;min-height:22px;font-size:14px;color:#cbd5e1;text-align:center}
  .tip{margin-top:18px;padding-top:14px;border-top:1px solid #334155;font-size:12px;color:#94a3b8;line-height:1.6}
  code{background:#0f172a;padding:2px 6px;border-radius:6px;color:#e2e8f0}
</style>
</head>
<body>
<div class="card">
  <h1>CM-01 双系统切换</h1>
  <p class="sub">ThinkSmart 桌面 ⇄ Android (Waydroid 热切)</p>
  <div class="status" id="st">正在读取状态…</div>
  <button class="btn-android" id="btnStart" onclick="act('start')">切换到 Android (Waydroid)</button>
  <button class="btn-home" id="btnStop" onclick="act('stop')">切回 ThinkSmart 桌面（冻结秒开）</button>
  <button class="btn-hard" id="btnHard" onclick="act('stop-hard')">彻底关闭 Android 释放内存</button>
  <div class="msg" id="msg"></div>
  <div class="tip">
    安卓内一键回桌面：在安卓浏览器打开当前地址的 <code>/back</code> 页面，然后点“添加快捷方式”。
  </div>
</div>
<script>
async function refresh(){
  try{
    const r=await fetch('/api/status',{cache:'no-store'});
    const d=await r.json();
    const badge=d.running
      ?'<span class="badge on">Android 运行中</span>'
      :(d.frozen?'<span class="badge warm">Android 已休眠（秒开）</span>':'<span class="badge off">ThinkSmart 桌面</span>');
    document.getElementById('st').innerHTML=
      '当前画面：'+badge+'<br>'+
      '容器状态：'+(d.container||'-')+(d.ip&&d.ip!=='UNKNOWN'?'（'+d.ip+'）':'')+'<br>'+
      '可用内存：'+(d.mem_available||'-');
    ['btnStart','btnStop','btnHard'].forEach(id=>{document.getElementById(id).disabled=d.busy;});
    if(d.busy){
      const m={start:'正在唤醒/启动 Android…',launch:'正在启动安卓应用…',stop:'正在冻结并切回桌面…','stop-hard':'正在彻底停止 Android…',prewarm:'正在后台预热 Android…'};
      document.getElementById('msg').textContent=m[d.busy_action]||'正在执行切换…';
    }
  }catch(e){
    document.getElementById('st').textContent='状态读取失败';
  }
}
async function act(a){
  ['btnStart','btnStop','btnHard'].forEach(id=>{document.getElementById(id).disabled=true;});
  try{
    await fetch('/api/'+a,{method:'POST'});
  }catch(e){}
  setTimeout(refresh,1200);
}
refresh();
setInterval(refresh,3000);
</script>
</body>
</html>
"""

BACK_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>回ThinkSmart</title>
<link rel="icon" type="image/png" href="/icon.png">
<style>body{margin:0;height:100vh;display:flex;align-items:center;justify-content:center;background:#0f172a;color:#f8fafc;font-family:sans-serif;text-align:center}</style>
</head>
<body><div><h2>正在切回 ThinkSmart 桌面…</h2><p style="color:#94a3b8">Android 已冻结待命，下次可秒开</p></div></body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        return

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return {}
        if length <= 0 or length > 8192:
            return {}
        try:
            raw = self.rfile.read(length)
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def do_OPTIONS(self) -> None:
        self._send(204, b"", "text/plain; charset=utf-8")

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/":
            self._send(200, INDEX_HTML.encode("utf-8"), "text/html; charset=utf-8")
        elif path == "/icon.png":
            try:
                with open(ICON_PATH, "rb") as fh:
                    data = fh.read()
                self._send(200, data, "image/png")
            except Exception:
                self._send(404, b"not found", "text/plain; charset=utf-8")
        elif path == "/back":
            if not os.path.exists(PIN_MODE_FILE):
                _run_action("stop")
            self._send(200, BACK_HTML.encode("utf-8"), "text/html; charset=utf-8")
        elif path == "/api/status":
            self._send(200, json.dumps(_get_status(), ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")
        else:
            self._send(404, b"not found", "text/plain; charset=utf-8")

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/api/start":
            ok = _run_action("start")
            self._send(200 if ok else 409, json.dumps({"ok": ok, "action": "start"}).encode("utf-8"), "application/json")
        elif path == "/api/stop":
            ok = _run_action("stop")
            self._send(200 if ok else 409, json.dumps({"ok": ok, "action": "stop"}).encode("utf-8"), "application/json")
        elif path == "/api/stop-hard":
            ok = _run_action("stop-hard")
            self._send(200 if ok else 409, json.dumps({"ok": ok, "action": "stop-hard"}).encode("utf-8"), "application/json")
        elif path == "/api/prewarm":
            ok = _run_action("prewarm")
            self._send(200 if ok else 409, json.dumps({"ok": ok, "action": "prewarm"}).encode("utf-8"), "application/json")
        elif path == "/api/launch":
            data = self._read_json_body()
            pkg = validate_package(data.get("package", ""))
            if not pkg:
                self._send(400, json.dumps({"ok": False, "error": "invalid package"}).encode("utf-8"), "application/json")
                return
            ok = _run_action("launch", (pkg,))
            self._send(
                200 if ok else 409,
                json.dumps({"ok": ok, "action": "launch", "package": pkg}).encode("utf-8"),
                "application/json",
            )
        else:
            self._send(404, b"not found", "text/plain; charset=utf-8")


if __name__ == "__main__":
    ThreadingHTTPServer(BIND, Handler).serve_forever()
