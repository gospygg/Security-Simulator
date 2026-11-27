"""Small helpers the beats share: SPL search over a beat's own events, form-field schemas and grading."""
import re

from core import spl


def fmt(t):
    return spl.fmt_time(t)


def raw(e):
    """Fill in an event's _raw (key="value" pairs) - what the search results show."""
    e.setdefault("_raw", " ".join(f'{k}="{v}"' for k, v in e.items() if not k.startswith("_") and v not in ("", None)))
    return e


def search(events, q, now, st=None, days=1):
    q = str(q or "").strip()
    if not q:
        raise ValueError("Type a search.")
    r = spl.run(q, lambda e0, e1: events, now=now, earliest=now - days * 86400, latest=now, max_events=300)
    r.pop("_all", None)
    if r["type"] == "events":
        r["events"] = [{"_t": spl.fmt_time(e["_time"]), "_raw": e["_raw"]} for e in r["events"]]
    if st is not None:
        st.setdefault("history", []).append(q)
    return r


# ---------------------------------------------------------------- form fields (the browser's form.js renders these)
def F_text(id, label, placeholder="", mono=True):
    return {"id": id, "type": "text", "label": label, "placeholder": placeholder, "mono": mono}


def F_area(id, label, placeholder="", rows=5):
    return {"id": id, "type": "textarea", "label": label, "placeholder": placeholder, "rows": rows}


def F_select(id, label, options, keep_order=False):
    """keep_order: the options are a sequence (times, sizes) - don't shuffle them for display."""
    f = {"id": id, "type": "select", "label": label, "options": list(options)}
    return f | ({"keep_order": True} if keep_order else {})


def F_checks(id, label, options, cols=1):
    """options: [(value, text)]"""
    return {"id": id, "type": "checks", "label": label, "options": [{"id": v, "text": t} for v, t in options], "cols": cols}


def F_radio(id, label, options):
    return {"id": id, "type": "radio", "label": label, "options": list(options)}


def F_head(text):
    return {"type": "head", "label": text}


# ---------------------------------------------------------------- grading helpers -> (label, got, of, note)
def norm(s):
    return re.sub(r"\s+", " ", str(s or "").strip().lower())


def g_eq(label, given, want, pts, note="", alts=()):
    ok = norm(given) in {norm(want)} | {norm(a) for a in alts}
    return (label, pts if ok else 0, pts, note)


def g_checks(label, chosen, truth, all_ids, pts, note=""):
    chosen, truth = set(chosen or []), set(truth)
    right = sum(1 for i in all_ids if (i in chosen) == (i in truth))
    return (label, round(pts * right / len(all_ids), 1), pts, note)


def g_keywords(label, text, keys, pts, note=""):
    t = norm(text)
    hit = sum(1 for k in keys if (any(norm(x) in t for x in k) if isinstance(k, (list, tuple)) else norm(k) in t))
    return (label, round(pts * hit / len(keys), 1), pts, note)


def g_flag(label, ok, pts, note_ok="", note_no=""):
    return (label, pts if ok else 0, pts, note_ok if ok else note_no)
