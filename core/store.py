"""Per-mode save files. Every mode keeps its own folder under save/<mode>/ and never reads another mode's data.

  save/<mode>/progress.json   that mode's progress (story, free roam, challenge, stats)
  save/<mode>/notes/          that mode's notes (one file per page; the mentor's library shelves are sub-folders)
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
        s.pop("ai_web", None)          # old online-lookup setting and key - the mentor no longer goes online
        s.pop("ai_web_key", None)
        for k, v in update.items():
            if k in ("ai_model", "ai_think", "ai_backend", "mentor_size", "mentor_cpu_only", "last_mode", "outer", "font_size", "reduce_motion") and len(json.dumps(v)) < 4000:
                s[k] = v
            elif k == "themes" and isinstance(v, dict) and len(json.dumps(v)) < 20000:      # one theme choice (or custom colours) per section
                s[k] = {str(m)[:20]: t for m, t in v.items() if isinstance(t, dict)}
        _write_json(os.path.join(SAVE_DIR, "settings.json"), s)
        return s


# ---------------- notes: one page per key, inside the mode's own folder
# A key is either a plain page name ("general", "mission-3") - the player's own pages - or "<shelf>/<name>" for the
# mentor's library shelves (notes, chats, scripts, formulas, processes). Shelves are sub-folders of the mode's notes folder.
SHELVES = ("notes", "chats", "scripts", "formulas", "processes")


def _clean_key(key):
    key = str(key)
    shelf, _, name = key.rpartition("/")
    name = re.sub(r"[^0-9A-Za-z_-]", "", name)[:60] or "general"
    return (shelf + "/" + name) if shelf in SHELVES else name


def _note_path(mode, key):
    key = _clean_key(key)
    if "/" in key:
        shelf, name = key.split("/")
        return os.path.join(mode_dir(mode, "notes", shelf), name + ".md")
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


def _title(path, fallback):
    try:
        with open(path, encoding="utf-8") as f:
            first = f.readline().strip()
        return first[2:].strip() if first.startswith("# ") else fallback
    except OSError:
        return fallback


def note_list(mode):
    """Every page: the player's own pages first (shelf ""), then the library shelves."""
    d = mode_dir(mode, "notes")
    out = []
    for n in sorted(os.listdir(d)):
        if n.endswith(".md"):
            st = os.stat(os.path.join(d, n))
            out.append({"key": n[:-3], "shelf": "", "title": n[:-3], "size": st.st_size, "mtime": int(st.st_mtime)})
    for shelf in SHELVES:
        sd = os.path.join(d, shelf)
        if os.path.isdir(sd):
            for n in sorted(os.listdir(sd)):
                if n.endswith(".md"):
                    p = os.path.join(sd, n)
                    st = os.stat(p)
                    out.append({"key": f"{shelf}/{n[:-3]}", "shelf": shelf, "title": _title(p, n[:-3]), "size": st.st_size, "mtime": int(st.st_mtime)})
    return out


# ---------------- mentor history (per mode)
def mentor_history(mode):
    return _read_json(os.path.join(mode_dir(mode), "mentor.json"), [])


def mentor_save(mode, history):
    with _lock:
        _write_json(os.path.join(mode_dir(mode), "mentor.json"), history[-60:])
