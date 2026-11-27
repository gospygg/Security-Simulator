"""The mentor's library: notes, saved chats, scripts, formulas and processes, kept inside one mode's own notes folder.

  save/<mode>/notes/<page>.md            the player's own pages (typed in the Notes panel)
  save/<mode>/notes/<shelf>/<name>.md    pages the mentor saved: shelves notes, chats, scripts, formulas, processes

Every page is plain Markdown: a "# Title" line, a small "_Saved ..._" line, then the content. The player can open and edit any of them in
the Notes panel, and the mentor can list, search, read and add to all of them - including the player's own pages. One mode never sees another's.
"""
import re
import time

from core import store

SHELVES = store.SHELVES
SHELF_LABEL = {"": "My pages", "notes": "Notes", "chats": "Saved chats", "scripts": "Scripts", "formulas": "Formulas & queries", "processes": "Processes & checklists"}


def _slug(title):
    s = re.sub(r"[^0-9A-Za-z]+", "-", title.lower()).strip("-")
    return s[:50].strip("-") or "note"


def shelf_for(kind):
    k = str(kind or "").lower().strip()
    for shelf, words in (("scripts", ("script", "code", "python", "bash", "powershell", "regex")),
                         ("formulas", ("formula", "query", "spl", "search", "kql", "equation", "calc")),
                         ("processes", ("process", "procedure", "checklist", "steps", "playbook", "runbook", "how")),
                         ("chats", ("chat", "conversation", "transcript")), ("notes", ("note",))):
        if k == shelf or k.rstrip("s") == shelf.rstrip("s") or any(w in k for w in words):
            return shelf
    return "notes"


def _stamp():
    return time.strftime("%Y-%m-%d %H:%M")


def save(mode, shelf, title, content, tags=()):
    """A new page on a shelf. A title that's already used gets -2, -3... Returns the page's key."""
    shelf = shelf if shelf in SHELVES else shelf_for(shelf)
    title = (str(title).strip() or "Untitled")[:120]
    existing = {p["key"] for p in store.note_list(mode)}
    base = f"{shelf}/{_slug(title)}"
    key, n = base, 2
    while key in existing:
        key, n = f"{base}-{n}", n + 1
    tag = (" · tags: " + ", ".join(str(t)[:30] for t in tags)) if tags else ""
    store.note_put(mode, key, f"# {title}\n\n_Saved {_stamp()}{tag}_\n\n{str(content).strip()}\n")
    return key


def append(mode, key, text):
    """Add to the end of a page (any page, the player's own included). Creates the page if it doesn't exist."""
    key = resolve(mode, key) if store._clean_key(key) not in {p["key"] for p in pages(mode)} and resolve(mode, key) else store._clean_key(key)
    old = store.note_get(mode, key)
    add = f"\n\n_Added {_stamp()}_\n\n{str(text).strip()}\n"
    if not old.strip() and "/" in key:
        old = f"# {key.split('/')[1].replace('-', ' ').capitalize()}\n"
    store.note_put(mode, key, (old.rstrip("\n") + add) if old.strip() else str(text).strip() + "\n")
    return key


def read(mode, key):
    return store.note_get(mode, store._clean_key(key))


def pages(mode):
    return store.note_list(mode)


def resolve(mode, ref):
    """A key from a title, a key, or a few words of either. Returns the best key or ''."""
    ref = str(ref or "").strip()
    if not ref:
        return ""
    ps = pages(mode)
    low = ref.lower()
    for p in ps:
        if p["key"].lower() == low or p["title"].lower() == low:
            return p["key"]
    words = set(re.findall(r"[a-z0-9]+", low))
    best, score = "", 0
    for p in ps:
        hay = set(re.findall(r"[a-z0-9]+", (p["title"] + " " + p["key"]).lower()))
        s = len(words & hay)
        if s > score:
            best, score = p["key"], s
    return best


def find(mode, query, limit=6):
    """Pages that mention the query words, best first: [{'key','title','shelf','snippet'}]."""
    words = [w for w in re.findall(r"[a-z0-9]{2,}", str(query).lower()) if w not in _STOP]
    out = []
    for p in pages(mode):
        text = read(mode, p["key"])
        low = (p["title"] + "\n" + text).lower()
        score = sum(low.count(w) for w in words) + 3 * sum(w in p["title"].lower() for w in words)
        if score or not words:
            i = min([low.find(w) for w in words if low.find(w) >= 0] or [0])
            snip = re.sub(r"\s+", " ", (p["title"] + "\n" + text)[max(0, i - 80): i + 220]).strip()
            out.append((score, p["mtime"], {"key": p["key"], "title": p["title"], "shelf": SHELF_LABEL.get(p["shelf"], p["shelf"]), "snippet": snip}))
    out.sort(key=lambda x: (-x[0], -x[1]))
    return [x[2] for x in out[:limit]]


def save_chat(mode, title, history):
    lines = []
    for m in history:
        who = "You" if m.get("role") == "user" else "Mentor"
        lines.append(f"**{who}:** {str(m.get('content', '')).strip()}")
    return save(mode, "chats", title or f"Chat {_stamp()}", "\n\n".join(lines))


def overview(mode, limit=40):
    """A short list of what's in the library, for the mentor's prompt."""
    ps = pages(mode)
    if not ps:
        return "The library is empty."
    rows = [f"- [{SHELF_LABEL.get(p['shelf'], p['shelf'])}] {p['title']} (key: {p['key']})" for p in sorted(ps, key=lambda x: -x["mtime"])[:limit]]
    more = f"\n(and {len(ps) - limit} more)" if len(ps) > limit else ""
    return "\n".join(rows) + more


_STOP = set("the a an and or of to in on for is are was it this that my me i you with what how do does can about from at by be as".split())
