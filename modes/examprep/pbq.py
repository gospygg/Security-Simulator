"""Performance-based question (PBQ) engine.

A PBQ has a scenario, instructions, exhibits (logs, captures, command output, tables) and sections of answer fields.
Field kinds (each scored separately, like the real exam's "You got X of Y"):
  select  - dropdown, 1 point
  text    - write-in, 1 point; accepted by regex list and/or a command-flag rule
  check   - checkbox group, 1 point per box (checked or unchecked correctly)
  slot    - drag one tile here, 1 point
  bucket  - drag several tiles here (order doesn't matter), 1 point per correct tile, up to `size`
Section layouts: fields (label + control rows) · table (grid of text and fields) · flow (stages with arrows) · cards (prompt cards each with a slot)
  · lab (a simulated tool - a console or a forensic browser - plus its task list; see labs.py)
An "auto" text field (A()) can't be typed into: the lab writes what the player actually did into it (the scan command they ran, the case
settings they entered), and it's graded like any write-in.
"""
import random
import re


# ------------------------------------------------------------------------------------------------ authoring helpers
def S(fid, options, answer, why=""):
    return {"t": "select", "id": fid, "options": list(options), "answer": answer if isinstance(answer, list) else [answer], "why": why}


def T(fid, accept, show, why="", flags=None, placeholder="", case=False, mono=True):
    return {"t": "text", "id": fid, "accept": list(accept), "show": show, "why": why, "flags": flags, "placeholder": placeholder, "case": case, "mono": mono}


def A(fid, rec, accept, show, why="", hint=""):
    """A field the lab fills in from the player's actions. rec names what the lab records into it (e.g. 'nmap', 'case_name')."""
    return T(fid, accept, show, why) | {"auto": True, "rec": rec, "hint": hint}


def C(fid, boxes, why=""):
    return {"t": "check", "id": fid, "boxes": [b[0] for b in boxes], "truth": [bool(b[1]) for b in boxes], "why": why}


def D(fid, answer, why=""):
    return {"t": "slot", "id": fid, "answer": answer if isinstance(answer, list) else [answer], "why": why}


def B(fid, answer, why=""):
    return {"t": "bucket", "id": fid, "answer": list(answer), "size": len(answer), "why": why}


def fields(title, rows, note=""):
    return {"kind": "fields", "title": title, "rows": [{"label": l, "field": f} for l, f in rows], "note": note}


def table(title, cols, rows, note=""):
    return {"kind": "table", "title": title, "cols": cols, "rows": rows, "note": note}


def flow(title, stages, note=""):
    return {"kind": "flow", "title": title, "stages": stages, "note": note}


def cards(title, items, note=""):
    return {"kind": "cards", "title": title, "items": [{"text": t, "field": f} for t, f in items], "note": note}


def lab(title, tool, world, tasks, note=""):
    """tool: 'console' or 'autopsy'. world: the data the tool shows. tasks: [(label, field)] - questions and auto fields."""
    return {"kind": "lab", "title": title, "tool": tool, "world": world, "tasks": [{"label": l, "field": f} for l, f in tasks], "note": note}


def code(title, text):
    return {"kind": "code", "title": title, "text": text}


def xtable(title, cols, rows):
    return {"kind": "table", "title": title, "cols": cols, "rows": rows}


def note(title, text):
    return {"kind": "text", "title": title, "text": text}


# ------------------------------------------------------------------------------------------------ instances
def _fields_of(sec):
    k = sec["kind"]
    if k == "fields":
        return [r["field"] for r in sec["rows"]]
    if k == "cards":
        return [i["field"] for i in sec["items"]]
    if k == "lab":
        return [t["field"] for t in sec["tasks"]]
    if k == "flow":
        return [f for st in sec["stages"] for f in st.get("fields", [])]
    out = []
    for row in sec["rows"]:
        for cell in row:
            if isinstance(cell, dict):
                out.append(cell)
    return out


def all_fields(inst):
    return [f for sec in inst["sections"] for f in _fields_of(sec)]


def build(defn, seed):
    rng = random.Random(seed)
    inst = defn["make"](rng) if callable(defn.get("make")) else {k: v for k, v in defn.items()}
    inst = dict(inst)
    for k in ("id", "title", "obj", "minutes", "lab"):
        inst.setdefault(k, defn.get(k))
    inst["seed"] = seed
    ids = set()
    for f in all_fields(inst):
        if f["id"] in ids:
            raise ValueError(f"{inst['id']}: duplicate field id {f['id']}")
        ids.add(f["id"])
        if f["t"] == "select":
            for a in f["answer"]:
                if a not in f["options"]:
                    raise ValueError(f"{inst['id']}/{f['id']}: answer {a!r} not in options")
    tiles = list(inst.get("tiles", []))
    for f in all_fields(inst):
        need = f["answer"] if f["t"] == "bucket" else (f["answer"][:1] if f["t"] == "slot" else [])
        for a in need:
            if a not in tiles:
                raise ValueError(f"{inst['id']}/{f['id']}: tile {a!r} missing")
    # per-instance shuffles (option order, tile order)
    inst["_order"] = {}
    for f in all_fields(inst):
        if f["t"] == "select" and not f.get("keep_order"):
            o = list(range(len(f["options"])))
            rng.shuffle(o)
            inst["_order"][f["id"]] = o
    t = list(range(len(tiles)))
    rng.shuffle(t)
    inst["_tiles"] = [tiles[i] for i in t]
    return inst


def _pub_field(inst, f):
    out = {"t": f["t"], "id": f["id"]}
    if f["t"] == "select":
        o = inst["_order"].get(f["id"], range(len(f["options"])))
        out["options"] = [f["options"][i] for i in o]
    elif f["t"] == "text":
        out.update(placeholder=f.get("placeholder", ""), mono=f.get("mono", True))
        if f.get("auto"):
            out.update(auto=True, rec=f["rec"], hint=f.get("hint", ""))
    elif f["t"] == "check":
        out["boxes"] = f["boxes"]
    elif f["t"] == "bucket":
        out["size"] = f["size"]
    return out


def public(inst):
    """Everything the player sees - no answers."""
    secs = []
    for sec in inst["sections"]:
        s = {k: v for k, v in sec.items() if k not in ("rows", "items", "stages", "tasks")}
        if sec["kind"] == "fields":
            s["rows"] = [{"label": r["label"], "field": _pub_field(inst, r["field"])} for r in sec["rows"]]
        elif sec["kind"] == "cards":
            s["items"] = [{"text": i["text"], "field": _pub_field(inst, i["field"])} for i in sec["items"]]
        elif sec["kind"] == "lab":
            s["tasks"] = [{"label": t["label"], "field": _pub_field(inst, t["field"])} for t in sec["tasks"]]
        elif sec["kind"] == "flow":
            s["stages"] = [{k: v for k, v in st.items() if k != "fields"} | {"fields": [_pub_field(inst, f) for f in st.get("fields", [])]}
                           for st in sec["stages"]]
        else:
            s["rows"] = [[_pub_field(inst, c) if isinstance(c, dict) else c for c in row] for row in sec["rows"]]
        secs.append(s)
    return {"id": inst["id"], "title": inst["title"], "obj": inst["obj"], "minutes": inst.get("minutes", 8), "scenario": inst["scenario"],
            "instructions": inst["instructions"], "exhibits": inst.get("exhibits", []), "sections": secs, "tiles": inst["_tiles"],
            "points": total_points(inst), "lab": bool(inst.get("lab"))}


def points(f):
    return len(f["boxes"]) if f["t"] == "check" else (f["size"] if f["t"] == "bucket" else 1)


def total_points(inst):
    return sum(points(f) for f in all_fields(inst))


# ------------------------------------------------------------------------------------------------ grading
def _norm(s, case=False):
    s = re.sub(r"\s+", " ", str(s or "").strip())
    return s if case else s.lower()


def text_ok(f, given):
    g = _norm(given, f.get("case"))
    if not g:
        return False
    for pat in f["accept"]:
        if re.fullmatch(pat, g, 0 if f.get("case") else re.I):
            return True
    fl = f.get("flags")
    if fl:
        parts = g.split()
        if parts and parts[0] in fl["cmd"]:
            letters = "".join(p.lstrip("-") for p in parts[1:] if p.startswith("-"))
            others = [p for p in parts[1:] if not p.startswith("-")]
            if not others and all(c in letters for c in fl["need"]) and all(c in fl.get("allow", fl["need"]) + fl["need"] for c in letters):
                return True
    return False


def grade(inst, answers):
    """answers: {field_id: value}. Returns per-field marks, score and total."""
    res, score, total = {}, 0, 0
    pool = list(inst.get("tiles", []))
    for f in all_fields(inst):
        a = answers.get(f["id"])
        p = points(f)
        total += p
        if f["t"] == "select":
            ok = a in f["answer"]
            got = 1 if ok else 0
            res[f["id"]] = {"ok": ok, "got": got, "of": 1, "answer": f["answer"][0]}
        elif f["t"] == "text":
            ok = text_ok(f, a)
            got = 1 if ok else 0
            res[f["id"]] = {"ok": ok, "got": got, "of": 1, "answer": f["show"]}
        elif f["t"] == "check":
            chosen = set(int(x) for x in (a or []) if str(x).lstrip("-").isdigit())
            per = [(i in chosen) == t for i, t in enumerate(f["truth"])]
            got = sum(per)
            res[f["id"]] = {"ok": all(per), "got": got, "of": p, "boxes": per, "truth": f["truth"]}
        elif f["t"] == "slot":
            ok = a in f["answer"]
            got = 1 if ok else 0
            res[f["id"]] = {"ok": ok, "got": got, "of": 1, "answer": f["answer"][0]}
        else:
            placed = [x for x in (a or []) if isinstance(x, str)][:f["size"]]
            want = list(f["answer"])
            got = 0
            for x in placed:
                if x in want:
                    want.remove(x)
                    got += 1
            res[f["id"]] = {"ok": got == p, "got": got, "of": p, "answer": f["answer"]}
        res[f["id"]]["why"] = f.get("why", "")
        score += got
    del pool
    return {"fields": res, "score": score, "total": total, "pct": round(100 * score / total) if total else 0}


def model_answers(inst):
    """The answers a perfect player would give (used by the self test)."""
    out = {}
    for f in all_fields(inst):
        if f["t"] in ("select", "slot"):
            out[f["id"]] = f["answer"][0]
        elif f["t"] == "text":
            out[f["id"]] = f["show"]
        elif f["t"] == "check":
            out[f["id"]] = [i for i, t in enumerate(f["truth"]) if t]
        else:
            out[f["id"]] = list(f["answer"])
    return out
