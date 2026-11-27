"""Shared logic for tabletop beats: injects arrive one at a time; each decision is one-shot and graded 2 (best), 1 (acceptable) or 0 (harmful).
inject = {"id", "at", "who", "text", "opts": [(text, grade, outcome)]}"""
import random


def _perm(inj):
    """Display order of an inject's options: shuffled, the same way every time (beats list the best option first)."""
    p = list(range(len(inj["opts"])))
    random.Random("tt:" + inj["id"]).shuffle(p)
    return p


def view(st, injects, intro):
    ch = st.get("chosen", {})
    cur = next((i for i, inj in enumerate(injects) if inj["id"] not in ch), None)
    out = []
    for i, inj in enumerate(injects):
        if cur is not None and i > cur:
            break
        c = ch.get(inj["id"])
        p = _perm(inj)
        out.append({"id": inj["id"], "at": inj["at"], "who": inj["who"], "text": inj["text"], "options": [inj["opts"][j][0] for j in p],
                    "chosen": p.index(c) if c is not None else None, "outcome": inj["opts"][c][2] if c is not None else None, "grade": inj["opts"][c][1] if c is not None else None})
    return {"intro": intro, "injects": out, "done": cur is None, "total": len(injects)}


def choose(st, body, injects):
    ch = st.setdefault("chosen", {})
    cur = next((inj for inj in injects if inj["id"] not in ch), None)
    if not cur or body.get("id") != cur["id"]:
        raise ValueError("That decision isn't open.")
    k = int(body.get("opt", -1))
    if not 0 <= k < len(cur["opts"]):
        raise ValueError("Pick an option.")
    ch[cur["id"]] = _perm(cur)[k]


def grade(st, injects):
    ch = st.get("chosen", {})
    items = []
    for inj in injects:
        c = ch.get(inj["id"])
        g = inj["opts"][c][1] if c is not None else 0
        best = next(o[0] for o in inj["opts"] if o[1] == 2)
        items.append((f"{inj['at']} - {inj['who']}", g * 5, 10, ("Best practice. " if g == 2 else f"Best: {best}. ") + (inj.get("why") or "")))
    return items
