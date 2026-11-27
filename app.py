"""Security Simulator (SS) - one app, separate training modes. Local server, standard library only.

Run:  python app.py            (opens in your browser)
      python app.py --window   (its own app window - what the desktop shortcut uses)
      python app.py --selftest (checks every mode)

Security: listens on 127.0.0.1 only, checks the Host header (blocks DNS rebinding), and every POST needs a custom
header + JSON body that other websites can't send cross-origin.
"""
import hashlib
import json
import mimetypes
import os
import socket
import subprocess
import sys
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

from core import ai, localai, mentor, store
import modes

HOST = "127.0.0.1"
PORT = 8766                     # Night Shift uses 8765 - both can run side by side
APP_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(APP_DIR, "static")
MANUAL_DIR = os.path.join(APP_DIR, "Manual")
IDLE_SHUTDOWN = 25
BROWSER = {"proc": None, "server": None, "last_seen": 0.0, "started": 0.0}
BUILD = None
BOOT = {"state": "ready", "msg": ""}   # Ollama start-up status shown on the loading screen


class UserError(Exception):
    pass


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _host_ok(self):
        return self.headers.get("Host", "") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")

    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj).encode("utf-8"), "application/json")

    def _static(self, rel, base=None):
        base = base or STATIC_DIR
        full = os.path.normpath(os.path.join(base, rel))
        if not full.startswith(base + os.sep) or not os.path.isfile(full):
            return self._json(404, {"error": "not found"})
        ctype = "text/javascript" if full.endswith(".js") else (mimetypes.guess_type(full)[0] or "application/octet-stream")
        with open(full, "rb") as f:
            self._send(200, f.read(), ctype)

    def do_GET(self):
        if not self._host_ok():
            return self._json(403, {"error": "bad host"})
        path = urlparse(self.path).path
        if path == "/":
            return self._static("index.html")
        if path.startswith("/static/"):
            return self._static(path[len("/static/"):])
        if path in ("/manual", "/manual/"):
            return self._static("index.html", MANUAL_DIR)
        if path.startswith("/manual/"):
            return self._static(unquote(path[len("/manual/"):]), MANUAL_DIR)
        if path == "/api/version":
            return self._json(200, {"build": BUILD})
        if path == "/starting":
            return self._static("starting.html")
        if path == "/api/boot":
            return self._json(200, BOOT)
        return self._json(404, {"error": "not found"})

    def do_POST(self):
        if not self._host_ok() or self.headers.get("X-SS") != "1" or "application/json" not in self.headers.get("Content-Type", ""):
            return self._json(403, {"error": "forbidden"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(n).decode("utf-8") or "{}") if n else {}
            if not isinstance(body, dict):
                raise UserError("Bad request.")
            return self._json(200, route(urlparse(self.path).path, body) or {"ok": True})
        except UserError as e:
            return self._json(400, {"error": str(e)})
        except Exception as e:                       # noqa: BLE001 - keep the server alive, log the details
            if e.__class__.__name__ not in ("ModeError", "SPLError"):
                traceback.print_exc()
            msg = str(e) if e.__class__.__name__ in ("ModeError", "SPLError", "ValueError") else f"Something went wrong ({e.__class__.__name__})."
            return self._json(400, {"error": msg})


def _mode(body):
    m = str(body.get("mode", ""))
    if m not in modes.MODES:
        raise UserError("That mode isn't available yet.")
    return m, modes.MODES[m]


def route(path, body):
    if path == "/api/core/modes":
        return {"modes": modes.listing(), "settings": store.settings()}
    if path == "/api/core/settings":
        return {"settings": store.set_settings(body.get("set") or {})}
    if path == "/api/core/stats":
        return stats_all()
    if path == "/api/core/ping":
        BROWSER["last_seen"] = time.time()
        return {"ok": True}
    if path == "/api/core/outer":
        store.set_settings({"outer": body.get("outer") or {}})
        return {"ok": True}
    if path == "/api/core/quit":
        threading.Timer(0.6, shutdown_all).start()
        return {"ok": True, "closing": BROWSER["proc"] is not None}
    if path == "/api/core/reset":
        m, mod = _mode(body)
        lock = getattr(mod, "_lock", None) or threading.RLock()
        with lock:
            store.reset(m)
            from core import review
            review.clear(m)                          # finished-mission reviews are progress too
            if hasattr(mod, "_data"):                # the mode keeps its save in memory - drop it, or the next save writes the old progress back
                mod._data = None
        return {"ok": True}
    if path == "/api/core/mode_settings":           # extra per-mode buttons for the Settings page (e.g. the campaign's "restart this act")
        out = {}
        for m, mod in modes.MODES.items():
            if hasattr(mod, "settings_actions"):
                out[m] = mod.settings_actions()
        return {"actions": out}
    if path == "/api/core/mode_action":
        m, mod = _mode(body)
        if not hasattr(mod, "settings_action"):
            raise UserError("That mode has no settings actions.")
        return mod.settings_action(str(body.get("action", "")), body)

    # ---- notes: always inside one mode's own folder
    if path == "/api/notes/list":
        m, _ = _mode(body)
        return {"pages": store.note_list(m)}
    if path == "/api/notes/get":
        m, _ = _mode(body)
        return {"key": body.get("key", "general"), "text": store.note_get(m, body.get("key", "general")), "pages": store.note_list(m)}
    if path == "/api/notes/save":
        m, _ = _mode(body)
        store.note_put(m, body.get("key", "general"), str(body.get("text", "")))
        return {"ok": True}

    # ---- AI mentor: one per mode, separate history and persona
    if path == "/api/ai/start":
        ok = ai.ensure_running(wait=25)
        return {**ai.status(), "installed": bool(ai._ollama_exes()), "started": ok}
    if path == "/api/core/run":                     # the last run of a finished story mission, for "Review last run"
        m, _ = _mode(body)
        from core import review
        return {"run": review.get(m, str(body.get("id", "")))}
    if path == "/api/core/realtools":
        from core import realtools
        return {"wireshark": realtools.wireshark(), "autopsy": realtools.autopsy(), "windows": os.name == "nt"}
    if path == "/api/core/open":
        url = str(body.get("url", ""))
        if not url.startswith(("https://ollama.com/", "https://docs.ollama.com/", "https://github.com/ollama/", "https://www.wireshark.org/",
                               "https://www.autopsy.com/")):
            raise UserError("That link isn't allowed.")
        webbrowser.open(url)
        return {"ok": True}
    if path == "/api/ai/status":
        st = store.settings()
        return {**ai.status(), "installed": bool(ai._ollama_exes()), "model": st.get("ai_model", ""), "think": bool(st.get("ai_think")),
                "mentor": mentor.status(), "backend_choice": st.get("ai_backend", ""), "local": localai.info()}
    if path == "/api/mentor/backend":
        b = str(body.get("backend", ""))
        if b not in ("builtin", "ollama", "offline"):
            raise UserError("Unknown mentor.")
        store.set_settings({"ai_backend": b})
        if b == "builtin" and localai.ready():
            threading.Thread(target=localai.start, daemon=True).start()
        elif b != "builtin":
            threading.Thread(target=localai.stop, daemon=True).start()
            if b == "ollama":
                threading.Thread(target=ai.ensure_running, kwargs={"log": lambda m: None}, daemon=True).start()
        return {"ok": True}
    if path == "/api/mentor/local":
        return localai.info()
    if path == "/api/mentor/download":
        size = str(body.get("size", ""))
        if size not in localai.MODELS:
            raise UserError("Pick Light or Standard.")
        if os.name != "nt":
            raise UserError("The built-in mentor download is for Windows.")
        return {"download": localai.download(size)}
    if path == "/api/mentor/cancel_download":
        localai.cancel_download()
        return {"ok": True}
    if path == "/api/mentor/remove":
        return localai.remove(str(body.get("size", "")))
    if path == "/api/mentor/size":
        size = str(body.get("size", ""))
        if size not in localai.MODELS or not localai.installed()["models"].get(size):
            raise UserError("That size isn't downloaded.")
        store.set_settings({"mentor_size": size})
        localai.stop()
        threading.Thread(target=localai.start, daemon=True).start()
        return {"ok": True}
    if path == "/api/ai/history":
        m, _ = _mode(body)
        return {"history": store.mentor_history(m)}
    if path == "/api/mentor/save_chat":
        m, _ = _mode(body)
        hist = store.mentor_history(m)
        if not hist:
            raise UserError("There's nothing in this chat yet.")
        title = str(body.get("title") or "") or "Chat " + time.strftime("%Y-%m-%d %H:%M")
        from core import library
        return {"key": library.save_chat(m, title, hist), "title": title}
    if path == "/api/ai/clear":
        m, _ = _mode(body)
        store.mentor_save(m, [])
        return {"ok": True}
    if path == "/api/ai/ask":
        m, mod = _mode(body)
        hist = store.mentor_history(m)
        q = str(body.get("question", "")).strip()[:4000]
        if not q:
            raise UserError("Type a question first.")
        hist.append({"role": "user", "content": q})
        store.mentor_save(m, hist)
        st = store.settings()
        jid = mentor.start(m, mod.persona(), mod.mentor_context(body.get("context") or {}), hist, think=bool(st.get("ai_think")))
        return {"job": jid}
    if path == "/api/ai/poll":
        r = mentor.poll(str(body.get("job", "")))
        if r["done"] and r["text"] and body.get("mode") in modes.MODES and not body.get("saved"):
            m = body["mode"]
            hist = store.mentor_history(m)
            if not hist or hist[-1]["role"] != "assistant" or hist[-1]["content"] != r["text"]:
                hist.append({"role": "assistant", "content": r["text"]})
                store.mentor_save(m, hist)
        return r
    if path == "/api/ai/cancel":
        mentor.cancel(str(body.get("job", "")))
        return {"ok": True}
    if path == "/api/ai/warm":
        model = store.settings().get("ai_model") or ""
        if (body.get("target") or mentor.backend()) == "builtin":
            threading.Thread(target=localai.start, daemon=True).start()
        elif model:
            threading.Thread(target=ai.warm, args=(model,), daemon=True).start()
        return {"ok": True}
    if path == "/api/ai/unload":
        model = store.settings().get("ai_model") or ""
        if (body.get("target") or mentor.backend()) == "builtin":
            localai.stop()
            return {"ok": True}
        return {"ok": ai.unload(model) if model else True}

    # ---- everything else belongs to exactly one mode
    parts = path.strip("/").split("/")
    if len(parts) == 3 and parts[0] == "api" and parts[1] in modes.MODES:
        return modes.MODES[parts[1]].api(parts[2], body)
    raise UserError("Unknown request.")


def stats_all():
    per = {}
    for m, mod in modes.MODES.items():
        try:
            per[m] = mod.stats()
        except Exception:
            traceback.print_exc()
            per[m] = {}
    combined = {"xp": sum(v.get("xp", 0) for v in per.values()),
                "minutes": sum(v.get("minutes", 0) for v in per.values()),
                "completed": sum(v.get("completed", 0) for v in per.values()),
                "accuracy": round(sum(v.get("accuracy", 0) * v.get("graded", 0) for v in per.values()) /
                                  max(1, sum(v.get("graded", 0) for v in per.values())), 1)}
    return {"modes": modes.listing(), "per": per, "combined": combined}


# ================================================================ window + lifecycle
def build_id():
    h = hashlib.sha1()
    for root, dirs, files in os.walk(APP_DIR):
        if root == APP_DIR and "apps" in dirs:
            dirs.remove("apps")      # Wireshark/Autopsy installs - huge and not ours
        if os.sep + "save" in root or "__pycache__" in root or os.sep + "vendor" in root:
            continue
        for name in sorted(files):
            if name.endswith((".py", ".js", ".css", ".html")):
                st = os.stat(os.path.join(root, name))
                h.update(f"{name}:{st.st_size}:{int(st.st_mtime)}".encode())
    return h.hexdigest()[:12]


def _request(path, body=None, timeout=2):
    import urllib.request
    url = f"http://{HOST}:{PORT}{path}"
    if body is None:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read().decode())
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"X-SS": "1", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def already_running():
    try:
        with socket.create_connection((HOST, PORT), timeout=0.5):
            return True
    except OSError:
        return False


def watchdog():
    while True:
        time.sleep(5)
        now, seen = time.time(), BROWSER["last_seen"]
        if (seen and now - seen > IDLE_SHUTDOWN) or (not seen and now - BROWSER["started"] > 120):
            print("Window closed - shutting down.")
            shutdown_all()
            return


def shutdown_all():
    try:
        localai.stop()
    except Exception:
        pass
    try:
        model = store.settings().get("ai_model", "")
        if model and mentor.backend() == "ollama":
            ai.unload(model)
    except Exception:
        pass
    for mod in modes.MODES.values():
        try:
            mod.api("shutdown", {})
        except Exception:
            pass
    proc = BROWSER["proc"]
    if proc and proc.poll() is None:
        try:
            proc.terminate()
        except OSError:
            pass
    if BROWSER["server"]:
        threading.Thread(target=BROWSER["server"].shutdown, daemon=True).start()


def find_browser():
    forced = store.settings().get("browser_path")
    cands = [forced] if forced else []
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"), os.environ.get("LOCALAPPDATA")):
        if base:
            cands.append(os.path.join(base, "Google", "Chrome", "Application", "chrome.exe"))
    for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")):
        if base:
            cands.append(os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe"))
    return next((c for c in cands if c and os.path.isfile(c)), None)


def open_window(url, on_close=None):
    exe = find_browser()
    if not exe:
        webbrowser.open(url)
        return
    profile = os.path.join(APP_DIR, "save", "browser-profile")
    os.makedirs(profile, exist_ok=True)
    cmd = [exe, f"--app={url}", f"--user-data-dir={profile}", "--no-first-run", "--no-default-browser-check",
           "--disable-extensions", "--disable-background-mode"]
    o = store.settings().get("outer") or {}
    try:
        if o.get("max"):
            cmd.append("--start-maximized")
        elif int(o.get("w", 0)) >= 800 and int(o.get("h", 0)) >= 560:
            cmd += [f"--window-position={int(o['x'])},{int(o['y'])}", f"--window-size={int(o['w'])},{int(o['h'])}"]
        else:
            cmd.append("--window-size=1600,940")
    except (TypeError, ValueError, KeyError):
        cmd.append("--window-size=1600,940")
    proc = subprocess.Popen(cmd)
    BROWSER["proc"] = proc
    if on_close:
        def watch():
            t0 = time.time()
            proc.wait()
            if time.time() - t0 > 5:
                on_close()
        threading.Thread(target=watch, daemon=True).start()


# ================================================================ self test
def selftest():
    print("Security Simulator self test\n")
    from core import review
    review.DISABLED = True
    fails = 0
    for m, mod in modes.MODES.items():
        print(f"== {mod.META['name']}")
        try:
            fails += mod.selftest()
        except Exception:
            traceback.print_exc()
            fails += 1
    print("== Mentor")
    try:
        from core import mentortest
        fails += mentortest.run()
    except Exception:
        traceback.print_exc()
        fails += 1
    print("== Manual")
    try:
        from core import manualcheck
        fails += manualcheck.run()
    except Exception:
        traceback.print_exc()
        fails += 1
    print("\nALL PASSED" if not fails else f"\n{fails} PROBLEM(S) FOUND")
    return fails


def main():
    global BUILD
    if sys.version_info < (3, 9):
        print("Python 3.9 or newer is required.")
        sys.exit(1)
    if "--selftest" in sys.argv:
        sys.exit(1 if selftest() else 0)
    windowed = "--window" in sys.argv
    url = f"http://{HOST}:{PORT}/"
    if windowed and sys.stdout is None:
        os.makedirs(os.path.join(APP_DIR, "save"), exist_ok=True)
        sys.stdout = sys.stderr = open(os.path.join(APP_DIR, "save", "app.log"), "a", encoding="utf-8", buffering=1)
    BUILD = build_id()
    if already_running():
        try:
            running = _request("/api/version").get("build")
        except Exception:
            running = None
        if running == BUILD:
            open_window(url) if windowed else webbrowser.open(url)
            return
        try:
            _request("/api/core/quit", {})
        except Exception:
            pass
        for _ in range(40):
            if not already_running():
                break
            time.sleep(0.25)
    choice = mentor.backend()          # the player's last choice (remembered in settings), or the best one available
    if choice == "builtin":
        # The built-in mentor: load it in the background. The game opens straight away; the first answer waits for it if needed.
        if localai.ready():
            threading.Thread(target=localai.start, daemon=True).start()
    elif store.settings().get("ai_backend") == "offline" or not ai._ollama_exes():
        pass                                    # the offline guide answers: nothing to start
    elif not ai.status()["running"]:
        # Ollama isn't up: start it in the background and show a loading screen until it answers.
        BOOT.update(state="starting", msg="Starting the AI mentor (Ollama)...")

        def boot():
            def log(m):
                print(m)
                BOOT["msg"] = m
            if not ai._ollama_exes():
                BOOT.update(state="missing", msg="Ollama isn't installed on this PC.")
                print("Ollama not found - see static/ollama-setup.html")
                return
            try:
                ok = ai.ensure_running(log=log)
            except Exception:
                ok = False
            BOOT["state"] = "ready" if ok else "failed"
        threading.Thread(target=boot, daemon=True).start()
        url += "starting"
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    BROWSER["server"], BROWSER["started"] = server, time.time()
    print(f"Security Simulator  {time.ctime()}")
    if windowed:
        threading.Thread(target=watchdog, daemon=True).start()
        threading.Timer(0.5, lambda: open_window(url, on_close=lambda: threading.Thread(target=shutdown_all).start())).start()
    else:
        print(f"Open {url}  (Ctrl+C here to stop)")
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    shutdown_all()
    print("Stopped. Progress is saved in the save folder.")


if __name__ == "__main__":
    main()
