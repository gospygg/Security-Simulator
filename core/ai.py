"""Local AI mentor through Ollama (http://127.0.0.1:11434). Standard library only; everything stays on this PC.

Each mode supplies its OWN persona and context - the mentors never share history or knowledge of other modes.
Replies stream: start() runs the request in a thread; poll() returns the text so far.
"""
import json
import os
import threading
import time
import urllib.error
import urllib.request
import uuid

OLLAMA = "http://127.0.0.1:11434"
MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ollama", "models")
NUM_CTX = 8192
KEEP_ALIVE = "30m"

RULES = """
How you teach:
- Be brief: a few sentences or a short list. Plain words, no padding, no praise filler.
- The trainee is a beginner. Explain terms the first time you use them.
- Teach the reasoning and the next step. Don't just hand over answers to graded questions - guide them to find it,
  and if they're stuck after trying, walk them through it step by step.
- Never invent facts about the data in front of them: if you can't see it, say what to look for and where.
- Stay inside your own role and this training mode. If asked about something outside it, answer briefly and steer back.
"""

_jobs = {}
_lock = threading.Lock()


def _get(path, timeout=2.0):
    with urllib.request.urlopen(OLLAMA + path, timeout=timeout) as r:
        return json.loads(r.read().decode())


def status():
    try:
        v = _get("/api/version").get("version", "")
        tags = _get("/api/tags").get("models", [])
        models = [{"name": m["name"], "size_gb": round(m.get("size", 0) / 1e9, 1)} for m in tags if "embed" not in m["name"]]
        return {"running": True, "version": v, "models": models}
    except Exception:
        return {"running": False, "version": "", "models": []}


def start(model, persona, context, history, think=False):
    """persona: the mode's system prompt. context: text about what's on screen now. history: [{'role','content'}]."""
    system = persona.strip() + "\n" + RULES + "\nWhat the trainee is looking at right now:\n" + (context or "(nothing in particular)")
    messages = [{"role": "system", "content": system}] + history[-12:]
    jid = uuid.uuid4().hex[:12]
    job = {"text": "", "thinking": "", "done": False, "error": None, "t0": time.time(), "cancel": False}
    with _lock:
        _jobs[jid] = job
        for k in [k for k, v in _jobs.items() if v["done"] and time.time() - v["t0"] > 600]:
            del _jobs[k]
    threading.Thread(target=_run, args=(job, model, messages, think), daemon=True).start()
    return jid


def _run(job, model, messages, think):
    body = {"model": model, "messages": messages, "stream": True, "think": bool(think),
            "keep_alive": KEEP_ALIVE, "options": {"num_ctx": NUM_CTX, "temperature": 0.3}}
    req = urllib.request.Request(OLLAMA + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            for raw in r:
                if job["cancel"]:
                    break
                if not raw.strip():
                    continue
                msg = json.loads(raw.decode())
                if msg.get("error"):
                    job["error"] = msg["error"]
                    break
                m = msg.get("message") or {}
                job["thinking"] += m.get("thinking") or ""
                job["text"] += m.get("content") or ""
                if msg.get("done"):
                    break
    except urllib.error.HTTPError as e:
        try:
            job["error"] = json.loads(e.read().decode()).get("error", str(e))
        except Exception:
            job["error"] = str(e)
        if "think" in str(job["error"]).lower():
            job["error"] = None
            return _run_plain(job, model, messages)
    except Exception as e:
        job["error"] = f"Couldn't reach Ollama ({e.__class__.__name__}). Is it running?"
    job["done"] = True


def _run_plain(job, model, messages):
    body = {"model": model, "messages": messages, "stream": False, "keep_alive": KEEP_ALIVE,
            "options": {"num_ctx": NUM_CTX, "temperature": 0.3}}
    req = urllib.request.Request(OLLAMA + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            job["text"] = (json.loads(r.read().decode()).get("message") or {}).get("content", "")
    except Exception as e:
        job["error"] = str(e)
    job["done"] = True


def poll(jid):
    job = _jobs.get(jid)
    if not job:
        return {"done": True, "error": "Unknown request.", "text": ""}
    return {"text": job["text"], "thinking": job["thinking"][-600:], "done": job["done"], "error": job["error"],
            "secs": round(time.time() - job["t0"], 1)}


def cancel(jid):
    if jid in _jobs:
        _jobs[jid]["cancel"] = True


def warm(model):
    body = {"model": model, "prompt": "", "keep_alive": KEEP_ALIVE}
    try:
        req = urllib.request.Request(OLLAMA + "/api/generate", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=120).read()
        return True
    except Exception:
        return False


def unload(model):
    body = {"model": model, "keep_alive": 0}
    try:
        req = urllib.request.Request(OLLAMA + "/api/generate", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=10).read()
        return True
    except Exception:
        return False


def _ollama_exes():
    """Likely places for Ollama on Windows. A path saved in settings ('ollama_path') wins."""
    import os
    import shutil
    try:
        from core import store
        forced = store.settings().get("ollama_path")
    except Exception:
        forced = None
    cands = [forced] if forced else []
    for base in (os.environ.get("LOCALAPPDATA"), os.environ.get("ProgramFiles")):
        if base:
            d = os.path.join(base, "Programs", "Ollama") if base == os.environ.get("LOCALAPPDATA") else os.path.join(base, "Ollama")
            cands += [os.path.join(d, "ollama app.exe"), os.path.join(d, "ollama.exe")]
    w = shutil.which("ollama")
    if w:
        cands.append(w)
    return [c for c in cands if c and os.path.isfile(c)]


def ensure_running(wait=20.0, log=print):
    """If Ollama isn't answering, start it (tray app first, so its own settings apply) and wait until it answers.
    Returns True if Ollama is up. Never raises: the game still works without the mentor."""
    import os
    import subprocess
    if status()["running"]:
        return True
    exes = _ollama_exes()
    if not exes:
        log("Ollama not found - the AI mentor will be offline. (Set 'ollama_path' in settings if it's installed somewhere unusual.)")
        return False
    exe = exes[0]
    flags = 0
    if os.name == "nt":
        flags = 0x00000008 | 0x00000200 | 0x08000000  # detached, new process group, no window
    env = None
    cli = next((e for e in exes if os.path.basename(e).lower() in ("ollama.exe", "ollama")), None)
    if cli and os.path.isdir(os.path.join(MODELS_DIR, "manifests")):
        # the game's own copy of the models: run the Ollama server pointed at it
        args = [cli, "serve"]
        env = dict(os.environ, OLLAMA_MODELS=MODELS_DIR, OLLAMA_HOST="127.0.0.1:11434")
        log(f"Starting Ollama with the game's models ({MODELS_DIR})...")
    else:
        args = [exe] if exe.lower().endswith("ollama app.exe") else [exe, "serve"]
        log("Starting Ollama...")
    try:
        subprocess.Popen(args, creationflags=flags, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, close_fds=True, env=env)
    except OSError as e:
        log(f"Could not start Ollama ({e}) - the AI mentor will be offline.")
        return False
    t0 = time.time()
    while time.time() - t0 < wait:
        time.sleep(0.5)
        if status()["running"]:
            log("Ollama is running.")
            return True
    log("Ollama did not answer in time - the mentor may come online in a moment.")
    return False
