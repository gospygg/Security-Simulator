"""Live Wire: real packets on your own PC.

A tiny 'legacy portal' listens on 127.0.0.1:8781 (loopback only - nothing leaves the computer). On request the game plays a
short story against it: a failed and a successful plain-HTTP login, a report download, a few beacons, and DNS-format
questions sent to UDP 5300 (a non-standard port, so you need Decode As). You capture it with the real Wireshark on the
'Adapter for loopback traffic capture' (Npcap), or let the game run dumpcap for you.
"""
import json
import os
import random
import re
import socket
import string
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from core.pkt import net as N

PORT = 8781
UDP_PORT = 5300
CAPTURE_FILTER = f"tcp port {PORT} or udp port {UDP_PORT}"
_state = {"server": None, "thread": None, "plan": None, "running": False, "log": [], "capture": None, "error": None}
_lock = threading.Lock()


class _Portal(BaseHTTPRequestHandler):
    server_version = "KestrelLegacyPortal/0.9"
    sys_version = ""

    def version_string(self):
        return self.server_version

    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="text/html; charset=UTF-8", extra=None):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        plan = _state["plan"] or {}
        if u.path == "/":
            return self._send(200, "<html><h1>Kestrel Legacy Portal</h1><form method='post' action='/login'>"
                                   "<input name='username'><input name='password' type='password'></form></html>")
        if u.path.startswith("/reports/"):
            name = u.path.split("/")[-1]
            return self._send(200, f"Report {name}\nSECURITY SIMULATOR TRAINING FILE - harmless text.\nRows: 42\n", "text/plain")
        if u.path == "/api/ping":
            tok = parse_qs(u.query).get("token", [""])[0]
            return self._send(200, json.dumps({"ok": tok == plan.get("token"), "next": 2}), "application/json")
        return self._send(404, "<h1>Not Found</h1>")

    def do_POST(self):
        n = int(self.headers.get("Content-Length", "0") or 0)
        body = self.rfile.read(n).decode("latin-1") if n else ""
        form = {k: v[0] for k, v in parse_qs(body).items()}
        plan = _state["plan"] or {}
        if urlparse(self.path).path == "/login":
            if form.get("username") == plan.get("user") and form.get("password") == plan.get("password"):
                return self._send(302, "", extra={"Location": "/home", "Set-Cookie": "LEGACYSESS=" + plan.get("cookie", "x")})
            return self._send(200, "<html>Invalid username or password</html>")
        return self._send(404, "<h1>Not Found</h1>")


def ensure_server():
    with _lock:
        if _state["server"]:
            return True
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", PORT), _Portal)
        except OSError as e:
            _state["error"] = f"Port {PORT} is busy on this PC ({e})."
            return False
        _state["server"] = srv
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        _state["thread"] = th
        return True


def stop():
    with _lock:
        if _state["server"]:
            threading.Thread(target=_state["server"].shutdown, daemon=True).start()
            _state["server"] = None


def new_plan(seed=None):
    rng = random.Random(seed or time.time())
    words = ["harbor", "pelican", "barge", "tugboat", "anchor", "lighthouse", "cargo", "seawall"]
    return {"user": rng.choice(["jdoe", "dispatch2", "warehouse_lead", "ops_admin"]),
            "password": rng.choice(words).title() + "-" + str(rng.randint(10, 99)) + rng.choice("!#$%"),
            "wrong": "password123",
            "report": f"manifest_{rng.randint(1000, 9999)}.txt",
            "token": "".join(rng.choice(string.ascii_lowercase + string.digits) for _ in range(12)),
            "beacons": rng.randint(4, 7),
            "dnsname": f"{rng.choice(words)}{rng.randint(1, 99)}.lab.invalid",
            "dnscount": 3,
            "cookie": "".join(rng.choice("0123456789abcdef") for _ in range(16))}


def _http(method, path, body=None, ctype=None):
    s = socket.create_connection(("127.0.0.1", PORT), timeout=5)
    try:
        hdr = f"{method} {path} HTTP/1.1\r\nHost: 127.0.0.1:{PORT}\r\nUser-Agent: LegacyPortalClient/2.1\r\nConnection: close\r\n"
        b = (body or "").encode()
        if body is not None:
            hdr += f"Content-Type: {ctype or 'application/x-www-form-urlencoded'}\r\nContent-Length: {len(b)}\r\n"
        s.sendall(hdr.encode() + b"\r\n" + b)
        out = b""
        while True:
            chunk = s.recv(65536)
            if not chunk:
                break
            out += chunk
        return out
    finally:
        s.close()


def play(plan, log=None):
    """Send the story traffic. Takes ~15 seconds."""
    def say(x):
        if log is not None:
            log.append(x)
    say("Opening the portal home page")
    _http("GET", "/")
    time.sleep(0.8)
    say("Logging in with a wrong password")
    _http("POST", "/login", f"username={plan['user']}&password={plan['wrong']}")
    time.sleep(1.2)
    say("Logging in with the right password")
    _http("POST", "/login", f"username={plan['user']}&password={_enc(plan['password'])}")
    time.sleep(0.8)
    say("Downloading a report")
    _http("GET", f"/reports/{plan['report']}")
    for i in range(plan["beacons"]):
        time.sleep(1.5)
        say(f"Beacon {i + 1} of {plan['beacons']}")
        _http("GET", f"/api/ping?token={plan['token']}")
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        for i in range(plan["dnscount"]):
            u.sendto(N.dns_query(0x4000 + i, plan["dnsname"], "A"), ("127.0.0.1", UDP_PORT))
            time.sleep(0.3)
    finally:
        u.close()
    say("Done")


def _enc(s):
    return "".join(c if c.isalnum() or c in "-_." else "%%%02X" % ord(c) for c in s)


def questions(plan):
    from .scen import Q
    return [
        Q("pw", "Which password logged in successfully?", "text", plan["password"],
          ["Filter: http.request.method == \"POST\"", "The good login is answered with 302 (redirect). Expand HTML Form URL Encoded."]),
        Q("user", "Which username was used?", "text", plan["user"]),
        Q("code", "Which HTTP status code did the successful login get?", "int", 302),
        Q("server", "What does the portal's Server header say?", "text", ["KestrelLegacyPortal/0.9", "KestrelLegacyPortal"]),
        Q("report", "Which report file was downloaded?", "text", plan["report"], ["Filter: http.request.uri contains \"reports\""]),
        Q("token", "Every beacon carries a token. What is it?", "text", plan["token"], ["Filter: http.request.uri contains \"ping\""]),
        Q("beacons", "How many beacons were sent?", "int", plan["beacons"], ["Count the GET /api/ping requests: read Displayed in the status bar."]),
        Q("dns", f"Some DNS questions were sent to UDP port {UDP_PORT} instead of 53 (malware likes odd ports). Which name do they ask for?",
          "text", plan["dnsname"], [f"Filter: udp.port == {UDP_PORT}", "Wireshark recognizes DNS on most ports by itself. If a packet only shows as UDP/Data, "
                                    f"right-click it → Decode As… → set Current to DNS."]),
    ]


# ------------------------------------------------------------------------------------- dumpcap capture
def dumpcap_path(wireshark_exe):
    if not wireshark_exe:
        return None
    d = os.path.dirname(wireshark_exe)
    for name in ("dumpcap.exe", "dumpcap"):
        p = os.path.join(d, name)
        if os.path.isfile(p):
            return p
    return None


def loopback_iface(dumpcap):
    """Find Npcap's loopback adapter in `dumpcap -D`."""
    try:
        out = subprocess.run([dumpcap, "-D"], capture_output=True, text=True, timeout=20,
                             creationflags=0x08000000 if os.name == "nt" else 0).stdout
    except (OSError, subprocess.SubprocessError) as e:
        raise RuntimeError(f"Couldn't run dumpcap ({e}).")
    for line in out.splitlines():
        if "loopback" in line.lower() or re.search(r"\\Device\\NPF_Loopback", line, re.I) or re.match(r"^\d+\.\s+lo\b", line):
            m = re.match(r"^(\d+)\.", line.strip())
            if m:
                return m.group(1), line.strip()
    raise RuntimeError("dumpcap doesn't list a loopback adapter. Re-run the Npcap installer and tick 'Support loopback traffic' "
                       "(it's on by default), then restart the game.")


def capture_and_play(dumpcap, out_path, plan, seconds=24):
    """Start dumpcap on the loopback adapter, play the story, stop. Runs in a background thread."""
    st = {"phase": "starting", "log": [], "error": None, "path": out_path, "done": False, "iface": None}
    _state["capture"] = st

    def run():
        try:
            if not ensure_server():
                raise RuntimeError(_state["error"])
            iface, label = loopback_iface(dumpcap)
            st["iface"] = label
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            st["phase"] = "capturing"
            proc = subprocess.Popen([dumpcap, "-i", iface, "-f", CAPTURE_FILTER, "-a", f"duration:{seconds}", "-w", out_path, "-q"],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=0x08000000 if os.name == "nt" else 0)
            time.sleep(2.5)
            if proc.poll() is not None:
                err = proc.stderr.read().decode(errors="replace").strip()
                raise RuntimeError("dumpcap stopped straight away: " + (err[-300:] or "no details"))
            st["phase"] = "playing"
            play(plan, st["log"])
            st["phase"] = "finishing"
            proc.wait(timeout=seconds + 15)
            if not os.path.isfile(out_path) or os.path.getsize(out_path) < 100:
                raise RuntimeError("dumpcap finished but the capture file is empty.")
            st["phase"] = "done"
        except Exception as e:     # noqa: BLE001 - show the reason in the UI
            st["error"] = str(e)
            st["phase"] = "error"
        st["done"] = True
    threading.Thread(target=run, daemon=True).start()
    return st


def play_only(plan):
    st = {"phase": "playing", "log": [], "error": None, "done": False}
    _state["capture"] = st

    def run():
        try:
            if not ensure_server():
                raise RuntimeError(_state["error"])
            play(plan, st["log"])
            st["phase"] = "done"
        except Exception as e:     # noqa: BLE001
            st["error"] = str(e)
            st["phase"] = "error"
        st["done"] = True
    threading.Thread(target=run, daemon=True).start()
    return st


def status():
    st = _state.get("capture")
    if not st:
        return {"phase": "idle"}
    return {k: st.get(k) for k in ("phase", "log", "error", "done", "iface")}


def load_capture(path):
    with open(path, "rb") as f:
        data = f.read()
    link, frames = N.read_pcap(data)
    return N.to_ethernet(link, frames)
