"""Per-mode save files. Every mode keeps its own folder under save/<mode>/ and never reads another mode's data.

  save/<mode>/progress.json   that mode's progress (story, free roam, challenge, stats)
  save/<mode>/notes/          that mode's notes (one file per page)
  save/<mode>/files/          that mode's own file system
  save/<mode>/mentor.json     that mode's AI mentor chat history
  save/settings.json          app-wide settings (theme, AI model) - no mode content
"""
import json
import os
import re
import threading

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAVE_DIR = os.path.join(APP_DIR, "save")
_lock = threading.RLock()


def mode_dir(mode, *sub):
    if not re.fullmatch(r"[a-z]+", mode):
        raise ValueError("bad mode")
    p = os.path.join(SAVE_DIR, mode, *sub)
    os.makedirs(p, exist_ok=True)
    return p


def _read_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, type(default)) else default
    except (OSError, ValueError):
        return default


def _write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, path)


def load(mode):
    with _lock:
        return _read_json(os.path.join(mode_dir(mode), "progress.json"), {})


def save(mode, data):
    with _lock:
        _write_json(os.path.join(mode_dir(mode), "progress.json"), data)


def reset(mode):
    """Fresh progress for one mode. Notes and files are kept unless asked."""
    with _lock:
        p = os.path.join(mode_dir(mode), "progress.json")
        if os.path.exists(p):
            os.remove(p)


def settings():
    with _lock:
        return _read_json(os.path.join(SAVE_DIR, "settings.json"), {})


def set_settings(update):
    with _lock:
        s = settings()
        for k, v in update.items():
            if k in ("ai_model", "ai_think", "last_mode", "outer", "font_size", "reduce_motion") and len(json.dumps(v)) < 4000:
                s[k] = v
        _write_json(os.path.join(SAVE_DIR, "settings.json"), s)
        return s


# ---------------- notes: one page per key, inside the mode's own folder
def _note_path(mode, key):
    key = re.sub(r"[^0-9A-Za-z_-]", "", str(key))[:60] or "general"
    return os.path.join(mode_dir(mode, "notes"), key + ".md")


def note_get(mode, key):
    try:
        with open(_note_path(mode, key), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def note_put(mode, key, text):
    p = _note_path(mode, key)
    with _lock:
        if str(text).strip():
            with open(p, "w", encoding="utf-8") as f:
                f.write(str(text)[:200_000])
        elif os.path.exists(p):
            os.remove(p)


def note_list(mode):
    d = mode_dir(mode, "notes")
    out = []
    for n in sorted(os.listdir(d)):
        if n.endswith(".md"):
            st = os.stat(os.path.join(d, n))
            out.append({"key": n[:-3], "size": st.st_size, "mtime": int(st.st_mtime)})
    return out


# ---------------- mentor history (per mode)
def mentor_history(mode):
    return _read_json(os.path.join(mode_dir(mode), "mentor.json"), [])


def mentor_save(mode, history):
    with _lock:
        _write_json(os.path.join(mode_dir(mode), "mentor.json"), history[-60:])
