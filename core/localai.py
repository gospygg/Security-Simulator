"""The built-in mentor model: a small AI that runs inside the game folder, with no Ollama, no account and no internet once it's downloaded.

Two pieces, both downloaded once from their official sources and checked against pinned SHA-256 hashes before use:
  - llama.cpp's llama-server (MIT license) - the program that runs the model. Two builds: Vulkan (uses most graphics cards, and the
    CPU when there isn't one) and a plain CPU build as the fallback if the Vulkan one won't start.
  - a Qwen3 model in GGUF format (Apache 2.0 license). Light = Qwen3 1.7B (about 1.1 GB, fine with 4 GB+ RAM);
    Standard = Qwen3 4B Instruct 2507 (about 2.5 GB, wants 8 GB+ RAM). Standard gives clearly better answers.

Everything lives in apps/mentor/ (gitignored). The server listens only on 127.0.0.1:8767, starts hidden, and is stopped when the game closes.
Standard library only.
"""
import hashlib
import json
import os
import shutil
import subprocess
import threading
import time
import urllib.request
import zipfile

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(APP_DIR, "apps", "mentor")
PORT = 8767
URL = f"http://127.0.0.1:{PORT}"
CTX = 8192

_LLAMA = "https://github.com/ggml-org/llama.cpp/releases/download/b11785/"
RUNTIMES = {
    "vulkan": {"file": "llama-b11785-bin-win-vulkan-x64.zip", "url": _LLAMA + "llama-b11785-bin-win-vulkan-x64.zip", "size": 36804732,
               "sha256": "77445cf9d79347a23cf78775d513913798bd173a1168de192a41454dc8e10e67"},
    "cpu": {"file": "llama-b11785-bin-win-cpu-x64.zip", "url": _LLAMA + "llama-b11785-bin-win-cpu-x64.zip", "size": 24010888,
            "sha256": "c59e0d3e31e096b728b94e943d3ca60df42912c34cba33489d520daab775c6fd"},
}
MODELS = {
    "light": {"label": "Light - Qwen3 1.7B", "file": "Qwen3-1.7B-Q4_K_M.gguf", "size": 1107409472, "ram_gb": 4,
              "url": "https://huggingface.co/unsloth/Qwen3-1.7B-GGUF/resolve/main/Qwen3-1.7B-Q4_K_M.gguf",
              "sha256": "b139949c5bd74937ad8ed8c8cf3d9ffb1e99c866c823204dc42c0d91fa181897",
              "about": "For PCs with 4-8 GB of memory or an older processor. Quick, good at explaining terms and steps, weaker on long tricky questions."},
    "standard": {"label": "Standard - Qwen3 4B", "file": "Qwen3-4B-Instruct-2507-Q4_K_M.gguf", "size": 2497281120, "ram_gb": 8,
                 "url": "https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/main/Qwen3-4B-Instruct-2507-Q4_K_M.gguf",
                 "sha256": "3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597",
                 "about": "For PCs with 8 GB+ of memory. Noticeably smarter: better conversation, follow-up questions, logs and scripts. Recommended."},
}

DL = {"state": "idle", "what": "", "got": 0, "total": 0, "msg": "", "size": ""}
_dl_lock = threading.Lock()
SERVER = {"proc": None, "model": "", "build": "", "state": "stopped", "msg": ""}
_srv_lock = threading.Lock()


# ------------------------------------------------------------------ what's on disk
def ram_gb():
    try:
        if os.name == "nt":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MS()
            m.dwLength = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return round(m.ullTotalPhys / 2 ** 30, 1)
        return round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30, 1)
    except Exception:
        return 0.0


def suggested_size():
    return "standard" if ram_gb() >= 11.5 else "light"


def _server_exe(build):
    d = os.path.join(ROOT, "llama-" + build)
    for base, _, files in os.walk(d) if os.path.isdir(d) else []:
        for f in files:
            if f.lower() in ("llama-server.exe", "llama-server"):
                return os.path.join(base, f)
    return ""


def model_path(size):
    p = os.path.join(ROOT, "models", MODELS[size]["file"])
    return p if os.path.isfile(p) and os.path.getsize(p) == MODELS[size]["size"] else ""


def installed():
    """{'runtime': bool, 'models': {size: bool}}"""
    return {"runtime": bool(_server_exe("vulkan") or _server_exe("cpu")), "models": {k: bool(model_path(k)) for k in MODELS}}


def chosen_size():
    from core import store
    want = store.settings().get("mentor_size") or ""
    inst = installed()["models"]
    if want in MODELS and inst.get(want):
        return want
    if inst.get(suggested_size()):          # no choice saved (e.g. a shared copy of the game): use the size that suits this PC's memory
        return suggested_size()
    for k in ("standard", "light"):
        if inst.get(k):
            return k
    return ""


def ready():
    """True when everything needed to run the built-in model is on disk."""
    return installed()["runtime"] and bool(chosen_size())


def info():
    inst = installed()
    return {"installed": inst, "ready": ready(), "size": chosen_size(), "suggested": suggested_size(), "ram_gb": ram_gb(),
            "sizes": {k: {"label": v["label"], "gb": round(v["size"] / 1e9, 1), "ram_gb": v["ram_gb"], "about": v["about"]} for k, v in MODELS.items()},
            "download": dict(DL), "server": {"state": SERVER["state"], "msg": SERVER["msg"], "build": SERVER["build"], "model": SERVER["model"]},
            "folder": ROOT}


# ------------------------------------------------------------------ download (resumable, hash-checked)
def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(4 * 2 ** 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _fetch(item, dest, label):
    """Download item['url'] to dest, resuming a partial file, then check its size and SHA-256."""
    part = dest + ".part"
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.isfile(dest) and os.path.getsize(dest) == item["size"]:
        return
    have = os.path.getsize(part) if os.path.isfile(part) else 0
    if have > item["size"]:
        os.remove(part)
        have = 0
    DL.update(what=label, got=have, total=item["size"], msg="")
    if have < item["size"]:
        req = urllib.request.Request(item["url"], headers={"User-Agent": "SecuritySimulator/1.0"})
        if have:
            req.add_header("Range", f"bytes={have}-")
        with urllib.request.urlopen(req, timeout=60) as r:
            if have and r.status != 206:      # server ignored the resume - start again
                have = 0
            with open(part, "ab" if have else "wb") as f:
                while True:
                    if DL.get("cancel"):
                        raise InterruptedError("cancelled")
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
                    have += len(chunk)
                    DL["got"] = have
    if os.path.getsize(part) != item["size"]:
        raise IOError(f"{label}: the download stopped early ({os.path.getsize(part):,} of {item['size']:,} bytes). Press Download again to resume.")
    DL.update(state="verifying", msg=f"Checking {label}...")
    if _sha256(part) != item["sha256"]:
        os.remove(part)
        raise IOError(f"{label}: the file didn't match its published fingerprint (SHA-256), so it was deleted. Press Download to try again.")
    os.replace(part, dest)
    DL["state"] = "downloading"


def _install_runtime(build):
    if _server_exe(build):
        return
    item = RUNTIMES[build]
    z = os.path.join(ROOT, "downloads", item["file"])
    _fetch(item, z, f"llama.cpp ({build})")
    DL.update(state="installing", msg=f"Unpacking llama.cpp ({build})...")
    out = os.path.join(ROOT, "llama-" + build)
    tmp = out + ".tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    with zipfile.ZipFile(z) as zf:
        for n in zf.namelist():                       # refuse odd paths inside the zip
            if n.startswith(("/", "\\")) or ".." in n.replace("\\", "/").split("/"):
                raise IOError("The llama.cpp download contains an unexpected path - not installed.")
        zf.extractall(tmp)
    shutil.rmtree(out, ignore_errors=True)
    os.replace(tmp, out)
    os.remove(z)
    DL["state"] = "downloading"


def download(size):
    """Start downloading what's missing for this size, in the background. Safe to call again to resume."""
    if size not in MODELS:
        raise ValueError("unknown size")
    with _dl_lock:
        if DL["state"] in ("downloading", "verifying", "installing"):
            return dict(DL)
        DL.update(state="downloading", what="", got=0, total=0, msg="", size=size, cancel=False)

    def run():
        try:
            if os.name == "nt":
                _install_runtime("vulkan")
                _install_runtime("cpu")
            _fetch(MODELS[size], os.path.join(ROOT, "models", MODELS[size]["file"]), MODELS[size]["label"])
            from core import store
            store.set_settings({"mentor_size": size, "ai_backend": "builtin"})
            DL.update(state="done", msg="Installed. The built-in mentor is starting...")
            stop()
            threading.Thread(target=start, daemon=True).start()
        except InterruptedError:
            DL.update(state="idle", msg="Download paused. Press Download to resume where it stopped.")
        except Exception as e:
            DL.update(state="error", msg=str(e) if isinstance(e, IOError) else f"Download failed ({e.__class__.__name__}: {e}). "
                                                                              "Check your internet connection and press Download to resume.")
    threading.Thread(target=run, daemon=True).start()
    return dict(DL)


def cancel_download():
    DL["cancel"] = True


def remove(size):
    """Delete one downloaded model (and the llama.cpp programs when no model is left)."""
    if size in MODELS:
        if SERVER["model"] == MODELS[size]["file"]:
            stop()
        for p in (os.path.join(ROOT, "models", MODELS[size]["file"]), os.path.join(ROOT, "models", MODELS[size]["file"] + ".part")):
            if os.path.exists(p):
                os.remove(p)
    if not any(installed()["models"].values()):
        stop()
        shutil.rmtree(ROOT, ignore_errors=True)
    return info()


# ------------------------------------------------------------------ the server
def _get(path, timeout=2.0):
    with urllib.request.urlopen(URL + path, timeout=timeout) as r:
        return json.loads(r.read().decode() or "{}")


def health():
    try:
        return _get("/health").get("status") == "ok"
    except Exception:
        return False


def _launch(build, model):
    exe = _server_exe(build)
    if not exe:
        return None
    args = [exe, "-m", model, "--host", "127.0.0.1", "--port", str(PORT), "-c", str(CTX), "--jinja", "-np", "1",
            "-ngl", "99" if build == "vulkan" else "0"]
    kw = {}
    if os.name == "nt":
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0
        kw = {"creationflags": 0x00000200 | 0x08000000, "startupinfo": si}   # new process group, no window
    log = open(os.path.join(ROOT, "server.log"), "w", encoding="utf-8", errors="replace")
    return subprocess.Popen(args, cwd=os.path.dirname(exe), stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, close_fds=True, **kw)


def start(wait=120.0):
    """Start the built-in model if it's installed and not already answering. Returns True when it answers."""
    from core import store
    with _srv_lock:
        if health():
            SERVER.update(state="ready", msg="")
            return True
        size = chosen_size()
        if not size or not installed()["runtime"]:
            SERVER.update(state="missing", msg="The built-in mentor isn't downloaded yet (Settings ▸ AI Mentor).")
            return False
        model = model_path(size)
        builds = ["cpu"] if store.settings().get("mentor_cpu_only") or not _server_exe("vulkan") else ["vulkan", "cpu"]
        for build in builds:
            SERVER.update(state="starting", msg=f"Loading {MODELS[size]['label']}...", build=build, model=MODELS[size]["file"])
            try:
                proc = _launch(build, model)
            except OSError as e:
                proc, SERVER["msg"] = None, f"Couldn't start llama-server ({e})."
            if not proc:
                continue
            SERVER["proc"] = proc
            t0 = time.time()
            while time.time() - t0 < wait:
                if proc.poll() is not None:
                    break
                if health():
                    SERVER.update(state="ready", msg="")
                    if build == "cpu" and "vulkan" in builds:
                        store.set_settings({"mentor_cpu_only": True})   # Vulkan didn't work on this PC - don't try it every time
                    return True
                time.sleep(0.5)
            _kill(proc)
        SERVER.update(state="failed", proc=None,
                      msg="The built-in mentor didn't start. Details are in apps/mentor/server.log. Try the Light size, or use Ollama.")
        return False


def _kill(proc):
    if proc and proc.poll() is None:
        try:
            proc.terminate()
            proc.wait(5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass


def stop():
    with _srv_lock:
        _kill(SERVER.get("proc"))
        SERVER.update(proc=None, state="stopped", msg="")
