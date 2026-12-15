"""What the mentor knows about the game: a small search index over the manual, the glossary and each mode's Learn lessons.

Built once in memory the first time a mentor needs it (a second or two). Ranked with BM25, the same scoring classic search engines use.
Each passage belongs to one mode (or to "general" for Getting Started and the glossary), and a mentor only ever searches its own mode
plus general - so the mentors still don't share knowledge between modes.
"""
import importlib
import math
import os
import re
import threading

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(APP_DIR, "tools", "manual", "content")
FILE_MODE = {"00": "general", "05": "campaign", "10": "soc", "20": "script", "25": "academy", "30": "appsec", "40": "helpdesk", "50": "vuln",
             "60": "forensics", "70": "ir", "zz": "general"}
LEARN = {"soc": ["modes.soc.learn", "modes.soc.pk.learn"], "script": ["modes.script.learn"], "appsec": ["modes.appsec.learn"],
         "helpdesk": ["modes.helpdesk.learn"], "vuln": ["modes.vuln.learn"], "forensics": ["modes.forensics.learn"], "ir": ["modes.ir.learn"]}

_IDX = {"docs": None}
_lock = threading.Lock()
_STOP = set("""a an and are as at be but by can do does for from has have how i if in into is it its me my of on or so that the their them then there
these they this to was we what when where which who why will with you your about would should could just""".split())


def tokens(text):
    out = []
    for w in re.findall(r"[a-z0-9][a-z0-9_.+#-]*", text.lower()):
        w = w.strip(".-")
        if len(w) < 2 or w in _STOP:
            continue
        if len(w) > 4 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        out.append(w)
    return out


def _clean_md(text):
    text = re.sub(r"^:::.*?^:::\s*$", "", text, flags=re.S | re.M)       # figure blocks
    text = re.sub(r"\{#[\w-]+\}", "", text)
    text = re.sub(r"\[\[([^\]|]+)\|?([^\]]*)\]\]", lambda m: m.group(2) or m.group(1), text)
    text = re.sub(r"\[([^\]]+)\]\(#[\w-]+\)", r"\1", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _manual():
    docs = []
    if not os.path.isdir(CONTENT):
        return docs
    for fn in sorted(os.listdir(CONTENT)):
        if not fn.endswith(".md"):
            continue
        mode = FILE_MODE.get(fn[:2])
        if not mode:                                                      # a chapter for a mode that no longer exists
            continue
        with open(os.path.join(CONTENT, fn), encoding="utf-8") as f:
            raw = f.read()
        if fn.startswith("zz"):
            for m in re.finditer(r"^### (.+?)\n(.*?)(?=^### |\Z)", raw, re.S | re.M):
                body = "\n".join(l for l in m.group(2).splitlines() if not re.match(r"^(case|aliases):", l))
                alias = re.search(r"^aliases:\s*(.+)$", m.group(2), re.M)
                docs.append({"mode": "general", "kind": "glossary", "title": m.group(1).strip(), "aliases": alias.group(1) if alias else "",
                             "text": _clean_md(body)})
            continue
        chapter = ""
        for part in re.split(r"(?=^#{1,3} )", raw, flags=re.M):
            h = re.match(r"^(#{1,3}) (.+?)(?:\s*\{#([\w-]+)\})?\s*$", part.split("\n", 1)[0])
            if not h:
                continue
            if len(h.group(1)) == 1:
                chapter = h.group(2)
            body = _clean_md(part.split("\n", 1)[1] if "\n" in part else "")
            if len(body) < 40 or (h.group(3) or "").startswith("campaign-beat-"):     # per-beat campaign pages would spoil later beats
                continue
            docs.append({"mode": mode, "kind": "manual", "title": f"{chapter} ▸ {h.group(2)}" if chapter and chapter != h.group(2) else h.group(2),
                         "anchor": h.group(3) or "", "text": body})
    return docs


def _harvest(obj, title, out, depth=0):
    """Collect (title, text) pairs from a Learn module's data, whatever its shape."""
    if depth > 6:
        return
    if isinstance(obj, dict):
        t = next((str(obj[k]) for k in ("title", "name", "label", "q") if isinstance(obj.get(k), str)), title)
        for k, v in obj.items():
            _harvest(v, t if t != title else (k if isinstance(k, str) and len(k) < 60 and not t else t), out, depth + 1)
    elif isinstance(obj, (list, tuple)):
        shorts = [x for x in obj if isinstance(x, str) and len(x) < 80]
        t = shorts[0] if shorts and len(obj) <= 6 else title
        for x in obj:
            if isinstance(x, str) and len(x) >= 120:
                out.append((t or title, x))
            elif not isinstance(x, str):
                _harvest(x, t, out, depth + 1)
    elif isinstance(obj, str) and len(obj) >= 120:
        out.append((title, obj))


def _learn():
    docs = []
    for mode, mods in LEARN.items():
        for name in mods:
            try:
                m = importlib.import_module(name)
            except Exception:
                continue
            pairs = []
            for attr in dir(m):
                if attr.isupper() and not attr.startswith("_"):
                    _harvest(getattr(m, attr), attr.replace("_", " ").title(), pairs)
            seen = set()
            for t, x in pairs:
                key = x[:120]
                if key in seen:
                    continue
                seen.add(key)
                docs.append({"mode": mode, "kind": "lesson", "title": str(t)[:80], "text": _clean_md(x)[:3000]})
    return docs


def _campaign():
    docs = []
    try:
        from modes.campaign.beats import BY_ID
    except Exception:
        return docs
    for bid, mod in BY_ID.items():
        m = getattr(mod, "META", {})
        txt = " ".join(str(m.get(k, "")) for k in ("brief", "where", "role")) + " Objectives: " + "; ".join(m.get("objectives", []))
        docs.append({"mode": "campaign", "kind": "beat", "title": f"Campaign beat {bid}: {m.get('title', '')}", "text": txt})
    return docs


def _build():
    docs = _manual() + _learn()      # not the campaign beats themselves: later beats would be spoilers
    df, lens = {}, []
    for d in docs:
        toks = tokens(d["title"] + " " + d["title"] + " " + d.get("aliases", "") + " " + d["text"])
        d["tf"] = {}
        for t in toks:
            d["tf"][t] = d["tf"].get(t, 0) + 1
        d["len"] = len(toks)
        lens.append(len(toks))
        for t in d["tf"]:
            df[t] = df.get(t, 0) + 1
    _IDX.update(docs=docs, df=df, n=len(docs), avg=(sum(lens) / len(lens)) if lens else 1)


def index():
    with _lock:
        if _IDX["docs"] is None:
            _build()
    return _IDX


def search(query, mode, limit=4, kinds=None):
    """Best passages for the query, from this mode and the general manual/glossary: [{'title','text','kind','anchor','score'}]."""
    ix = index()
    q = tokens(query)
    if not q:
        return []
    k1, b = 1.4, 0.75
    out = []
    for d in ix["docs"]:
        if d["mode"] not in (mode, "general") or (kinds and d["kind"] not in kinds):
            continue
        s = 0.0
        for t in set(q):
            f = d["tf"].get(t)
            if f:
                idf = math.log(1 + (ix["n"] - ix["df"][t] + 0.5) / (ix["df"][t] + 0.5))
                s += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * d["len"] / ix["avg"]))
        if s:
            ttl = d["title"].lower()
            if d["kind"] == "glossary" and (ttl in query.lower() or any(a.strip().lower() in query.lower().split() for a in d.get("aliases", "").split(",") if a.strip())):
                s *= 1.8
            if d["mode"] == mode:
                s *= 1.15
            out.append((s, d))
    out.sort(key=lambda x: -x[0])
    return [{"title": d["title"], "text": d["text"], "kind": d["kind"], "mode": d["mode"], "anchor": d.get("anchor", ""), "score": round(s, 2)} for s, d in out[:limit]]


def glossary(term):
    """The glossary entry for a term or one of its aliases, or None."""
    t = term.strip().lower().rstrip("?.!")
    for d in index()["docs"]:
        if d["kind"] == "glossary" and (d["title"].lower() == t or t in [a.strip().lower() for a in d.get("aliases", "").split(",")]):
            return {"title": d["title"], "text": d["text"]}
    return None


def passages_text(hits, budget=2600):
    """Hits as one block for a prompt, cut to about budget characters."""
    out, used = [], 0
    for h in hits:
        body = h["text"]
        room = budget - used
        if room < 200:
            break
        if len(body) > room:
            body = body[:room].rsplit(" ", 1)[0] + " …"
        src = {"glossary": "Glossary", "manual": "Manual", "lesson": "Learn", "beat": "Campaign"}.get(h["kind"], h["kind"])
        out.append(f"[{src}: {h['title']}]\n{body}")
        used += len(body) + 40
    return "\n\n".join(out)
