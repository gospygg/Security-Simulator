"""Exam Prep mode: CompTIA CySA+ (CS0-004) practice.

Stage built so far: performance-based questions (PBQs) - a practice runner with per-field scoring, explanations and history.
Multiple-choice practice sets, the mock exam and weak-spot review read the private CertMaster bank in save/examprep/ (added next).
"""
import os
import random
import threading
import time

from core import coachkey as K, store
from . import exam as EX, pbq as P, pbqs as PB

META = {"id": "examprep", "name": "Exam Prep", "icon": "📝"}
_lock = threading.RLock()
_data = None

DOMAINS = {1: ("Security Operations", 34), 2: ("Vulnerability Management", 26), 3: ("Incident Response and Management", 24), 4: ("Reporting and Communication", 16)}
OBJECTIVES = {
    "1.1": "System and network architecture concepts in security operations",
    "1.2": "Analyze indicators of potential malicious activity",
    "1.3": "Use tools to determine malicious activity",
    "1.4": "Threat intelligence and threat-hunting concepts",
    "1.5": "Efficiency and process improvement in security operations",
    "1.6": "Use of AI in security operations",
    "2.1": "Implement the appropriate vulnerability scanning method",
    "2.2": "Analyze output from vulnerability assessment tools",
    "2.3": "Analyze data to prioritize and mitigate vulnerabilities",
    "2.4": "Control types, risks and vulnerability management",
    "3.1": "Attack methodology frameworks",
    "3.2": "The incident response process",
    "3.3": "Implement incident response techniques",
    "4.1": "Vulnerability management reporting and communication",
    "4.2": "Security operations and incident response reporting and communication",
}


class ModeError(Exception):
    pass


def _load():
    global _data
    if _data is None:
        d = store.load("examprep")
        d.setdefault("pbq", {})            # id -> {"attempts", "best", "last", "history": [...]}
        d.setdefault("qrec", {})           # question sid -> spaced-repetition record
        d.setdefault("results", [])        # finished practice sets / mock exams (summaries)
        d.setdefault("last_set", None)     # the last finished set, kept for item-by-item review
        d.setdefault("session", None)
        d.setdefault("minutes", 0.0)
        d.setdefault("last_seen", time.time())
        _data = d
    return _data


def _save():
    store.save("examprep", _data)


def _count_time():
    d = _load()
    now = time.time()
    gap = now - d.get("last_seen", now)
    if d.get("session") and 0 < gap < 180:
        d["minutes"] += gap / 60
    d["last_seen"] = now


def bank_path():
    return os.path.join(store.SAVE_DIR, "examprep", "certmaster_bank.json")


def _inst(s):
    return P.build(PB.BY_ID[s["id"]], s["seed"])


# ============================================================================== PBQ practice
def hub():
    d = _load()
    rows = []
    for p in PB.PBQS:
        rec = d["pbq"].get(p["id"], {})
        rows.append({"id": p["id"], "title": p["title"], "obj": p["obj"], "minutes": p.get("minutes", 8), "attempts": rec.get("attempts", 0), "lab": bool(p.get("lab")),
                     "best": rec.get("best"), "last": rec.get("last")})
    s = d.get("session")
    sess = None
    if s and s.get("kind") == "pbq":
        sess = {"kind": "pbq", "id": s["id"], "title": PB.BY_ID[s["id"]]["title"]}
    elif s and s.get("kind") == "set":
        sess = {"kind": "set", "mode": s["mode"], "title": s["title"]}
    b = EX.load_bank(store.SAVE_DIR)
    return {"pbqs": rows, "objectives": OBJECTIVES, "domains": {str(k): {"name": v[0], "weight": v[1]} for k, v in DOMAINS.items()}, "session": sess,
            "bank": bool(b["cm"]), "bank_n": len(b["cm"]), "bank_exam": sum(1 for q in b["cm"] if q["pool"] == "exam"), "game_n": len(b["game"]),
            "counts": EX.counts(store.SAVE_DIR), "readiness": EX.readiness(d, store.SAVE_DIR, OBJECTIVES), "weak": len(EX.weak_ids(d, store.SAVE_DIR)),
            "results": [{k: r[k] for k in ("mode", "title", "pct", "t", "secs") if k in r} | ({"scaled": r["scaled"]} if "scaled" in r else {})
                        for r in reversed(d["results"])][:12],
            "answered": sum(r["seen"] for r in d["qrec"].values())}


def pbq_start(body):
    d = _load()
    pid = str(body.get("id"))
    if pid not in PB.BY_ID:
        raise ModeError("Unknown PBQ.")
    cur = d.get("session")
    if cur and cur.get("kind") == "set" and cur["mode"] == "mock":
        raise ModeError("A mock exam is in progress - finish or abandon it first.")
    s = {"kind": "pbq", "id": pid, "seed": random.randint(1, 10 ** 9), "started": time.time(), "draft": {}}
    _inst(s)                                         # validates
    d["session"] = s
    return pbq_view()


def pbq_view():
    d = _load()
    s = d.get("session")
    if not s or s.get("kind") != "pbq":
        return {"session": None}
    pub = P.public(_inst(s))
    pub["elapsed"] = int(time.time() - s["started"])
    pub["draft"] = s.get("draft", {})
    pub["obj_title"] = OBJECTIVES.get(pub["obj"], "")
    return {"session": pub}


def pbq_draft(body):
    s = _load().get("session")
    if s and s.get("kind") == "pbq" and isinstance(body.get("answers"), dict):
        s["draft"] = body["answers"]
    return {"ok": True}


def pbq_submit(body):
    d = _load()
    s = d.get("session")
    if not s or s.get("kind") != "pbq":
        raise ModeError("No PBQ is open.")
    inst = _inst(s)
    answers = body.get("answers") or {}
    g = P.grade(inst, answers)
    secs = int(time.time() - s["started"])
    rec = d["pbq"].setdefault(s["id"], {"attempts": 0, "best": None, "last": None, "history": []})
    rec["attempts"] += 1
    rec["last"] = g["pct"]
    rec["best"] = max(rec["best"] or 0, g["pct"])
    rec["history"] = (rec["history"] + [{"t": time.time(), "pct": g["pct"], "score": g["score"], "total": g["total"], "secs": secs}])[-20:]
    d["session"] = None
    return {"result": g, "secs": secs, "title": inst["title"], "obj": inst["obj"], "public": P.public(inst), "answers": answers}


# ============================================================================== practice sets, mock exam, weak spots
def _set(d=None):
    d = d or _load()
    s = d.get("session")
    if not s or s.get("kind") != "set":
        raise ModeError("No practice set or exam is open.")
    _clock(d)
    if not d.get("session"):
        raise ModeError("Time is up - the exam was submitted automatically.")
    return s


def _clock(d):
    s = d.get("session")
    if s and s.get("kind") == "set" and s.get("ends") and time.time() > s["ends"]:
        d["_auto"] = _finish_set(d)


def set_start(body):
    d = _load()
    cur = d.get("session")
    if cur and cur.get("kind") == "set" and cur["mode"] == "mock" and not body.get("force"):
        raise ModeError("A mock exam is in progress - finish or abandon it first.")
    mode = body.get("mode")
    try:
        if mode == "practice":
            objs = [o for o in (body.get("objs") or list(OBJECTIVES)) if o in OBJECTIVES]
            n = int(body.get("n", 25))
            n = 100000 if n == 0 and body.get("pool") == "exam" else max(5, min(90, n))     # 0 = "All" (exam-coded pool only)
            s = EX.new_practice(d, store.SAVE_DIR, objs, n, body.get("pool", "all"), bool(body.get("timed")), bool(body.get("instant", True)))
        elif mode == "weak":
            s = EX.new_weak(d, store.SAVE_DIR, int(body.get("n", 20)))
        elif mode == "mock":
            pool_name = body.get("pool") if body.get("pool") in ("exam", "certmaster", "all", "game") else ("all" if body.get("game") else "certmaster")
            s = EX.new_mock(d, store.SAVE_DIR, pool_name, body.get("timed", True) is not False, bool(body.get("instant")))
        else:
            raise ModeError("Unknown set type.")
    except ValueError as e:
        raise ModeError(str(e))
    d["session"] = s
    return set_view({})


def set_view(body):
    d = _load()
    _clock(d)
    s = d.get("session")
    if not s or s.get("kind") != "set":
        return {"session": None, "auto": d.pop("_auto", None)}
    if "i" in body:
        s["cur"] = max(0, min(len(s["items"]) - 1, int(body["i"])))
    i = s["cur"]
    nav = []
    for k, it in enumerate(s["items"]):
        a = s["answers"].get(str(k))
        done = bool(a) if it["t"] == "mcq" else bool((a or {}).get("answers"))
        g = s["graded"].get(str(k)) if it["t"] == "mcq" else None
        nav.append({"t": it["t"], "done": done, "flag": k in s["flags"], "ok": g, "lab": it["t"] == "pbq" and bool(PB.BY_ID.get(it["id"], {}).get("lab"))})
    return {"session": {"mode": s["mode"], "title": s["title"], "instant": s["instant"], "n": len(s["items"]), "cur": i, "nav": nav,
                        "remaining": max(0, int(s["ends"] - time.time())) if s.get("ends") else None, "elapsed": int(time.time() - s["started"])},
            "item": EX.item_public(s, store.SAVE_DIR, i), "obj_titles": OBJECTIVES}


def set_answer(body):
    s = _set()
    i = int(body.get("i", s["cur"]))
    EX.save_answer(s, i, body.get("value"))
    return {"ok": True}


def set_check(body):
    d = _load()
    s = _set(d)
    if not s["instant"]:
        raise ModeError("Answers are revealed at the end of this one.")
    i = int(body.get("i", s["cur"]))
    if s["items"][i]["t"] == "pbq":
        return {"pbq_review": EX.check_pbq_now(s, i)}
    if not s["answers"].get(str(i)):
        raise ModeError("Pick an answer first.")
    return {"review": EX.check_now(d, s, store.SAVE_DIR, i)}


def set_flag(body):
    s = _set()
    i = int(body.get("i", s["cur"]))
    s["flags"] = [x for x in s["flags"] if x != i] if i in s["flags"] else s["flags"] + [i]
    return {"flags": s["flags"]}


def _finish_set(d, early=False):
    s = d["session"]
    res = EX.finish(d, s, store.SAVE_DIR, early)
    if not (early and not res["of"]):                # ended before answering anything: nothing goes in History
        d["results"] = (d["results"] + [{k: v for k, v in res.items() if k != "review"}])[-40:]
    d["last_set"] = s
    d["session"] = None
    return res


def set_finish(body):
    d = _load()
    _set(d)
    return _finish_set(d, bool(body.get("early")))


def review_item(body):
    d = _load()
    s = d.get("last_set")
    if not s:
        raise ModeError("Nothing to review.")
    i = int(body.get("i", 0))
    if not 0 <= i < len(s["items"]):
        raise ModeError("No such question.")
    it = s["items"][i]
    out = EX.item_public(s, store.SAVE_DIR, i)
    if it["t"] == "pbq":
        g = s["graded"].get(str(i))
        out["result"] = g
        out["answers"] = (s["answers"].get(str(i)) or {}).get("answers", {})
    return out


# ============================================================================== dispatcher
READONLY = {"hub", "pbq_view", "review_item"}


def api(action, body):
    with _lock:
        _load()
        _count_time()
        body = body or {}
        if action == "shutdown":
            return {"ok": True}
        fn = {"hub": lambda: hub(), "pbq_start": lambda: pbq_start(body), "pbq_view": lambda: pbq_view(), "pbq_draft": lambda: pbq_draft(body),
              "pbq_submit": lambda: pbq_submit(body), "pbq_leave": lambda: _leave(),
              "set_start": lambda: set_start(body), "set_view": lambda: set_view(body), "set_answer": lambda: set_answer(body),
              "set_check": lambda: set_check(body), "set_flag": lambda: set_flag(body), "set_finish": lambda: set_finish(body),
              "review_item": lambda: review_item(body)}.get(action)
        if not fn:
            raise ModeError("Unknown action.")
        r = fn()
        if action not in READONLY:
            _save()
        return r


def _leave():
    _load()["session"] = None
    return {"ok": True}


def stats():
    with _lock:
        d = _load()
        recs = d["pbq"].values()
        att = sum(r.get("attempts", 0) for r in recs)
        best = [r["best"] for r in recs if r.get("best") is not None]
        return {"xp": 0, "rank": "Candidate", "minutes": round(d["minutes"]), "completed": sum(1 for b in best if b >= 80), "completed_label": "PBQs at 80%+",
                "total_missions": len(PB.PBQS), "graded": att, "accuracy": round(sum(best) / len(best), 1) if best else 0,
                "extra": {"PBQ attempts": att, "PBQs tried": len(best), "Average best PBQ score": f"{round(sum(best) / len(best)) if best else 0}%"}}


def persona():
    return """You are an exam coach for CompTIA CySA+ (CS0-004). The exam has four domains - Security Operations 34%, Vulnerability Management 26%,
Incident Response and Management 24%, Reporting and Communication 16% - with up to 85 questions in 165 minutes and a passing score of 750 (scale 100-900),
including performance-based questions (PBQs). You help the candidate reason through scenarios: what the exhibit shows, what the question is really asking,
how to eliminate distractors, and which exam objective it targets. While a PBQ or question is open, never give the answer to an unanswered field -
teach the concept and point at the evidence in the exhibit instead. Be concise and plain-spoken; the candidate is a beginner."""


def _pbq_key(inst):
    labels = {}

    def walk(n):
        if isinstance(n, dict) and n.get("kind") == "table":           # table rows: [row label, field, field...] under column headings
            cols = n.get("cols") or []
            for row in n.get("rows") or []:
                if isinstance(row, list) and row and isinstance(row[0], str):
                    for ci, cell in enumerate(row[1:], 1):
                        if isinstance(cell, dict) and cell.get("id"):
                            labels[cell["id"]] = f"{row[0]} - {cols[ci] if ci < len(cols) else 'answer'}"
        if isinstance(n, dict):
            if isinstance(n.get("label"), str) and isinstance(n.get("field"), dict) and n["field"].get("id"):
                labels[n["field"]["id"]] = n["label"]
            for v in n.values():
                walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)
    walk(inst)
    try:
        ans = P.model_answers(inst)
    except Exception:
        return ""
    return K.block([K.qa(labels.get(k, k), v) for k, v in ans.items()])


def mentor_context(ctx):
    with _lock:
        s = _load().get("session")
        if not s:
            return "Nothing open (Exam Prep home)."
        if s.get("kind") == "pbq":
            inst = _inst(s)
            ex = " | ".join(f"{e.get('title', '')}: {str(e.get('text', ''))[:300]}" for e in inst.get("exhibits", []) if e.get("kind") != "table")
            return (f"PBQ open: {inst['title']} (objective {inst['obj']} - {OBJECTIVES.get(inst['obj'], '')}).\nScenario: {inst['scenario']}\n"
                    f"Instructions: {inst['instructions']}\nExhibits: {ex[:900]}\nThe PBQ is unanswered - coach the method, never fill in a field for them.\n"
                    + _pbq_key(inst))
        if s.get("kind") == "set":
            it = s["items"][s["cur"]]
            if s["mode"] == "mock":
                return "The candidate is sitting a timed MOCK EXAM. Do not help with the open question - offer only general exam-technique tips."
            if it["t"] == "mcq":
                q = EX.load_bank(store.SAVE_DIR)["by"][it["sid"]]
                graded = str(s["cur"]) in s["graded"]
                return (f"Practice question (objective {q['obj']} - {OBJECTIVES.get(q['obj'], '')}):\n{q['q']}\nOptions: " + " | ".join(q["opts"]) +
                        ("\nAlready answered - you may discuss the correct answer: " + "; ".join(q["opts"][c] for c in q["correct"]) if graded
                         else "\nNot answered yet - coach the reasoning, don't give the answer."))
        return "Exam Prep session open."


def selftest():
    fails = 0
    for p in PB.PBQS:
        for seed in (1, 2, 3):
            try:
                inst = P.build(p, seed)
                g = P.grade(inst, P.model_answers(inst))
                if g["score"] != g["total"]:
                    print("  FAIL PBQ", p["id"], "model answers don't score full marks"); fails += 1
                if P.grade(inst, {})["pct"] > 40:
                    print("  FAIL PBQ", p["id"], "blank answers score too high"); fails += 1
            except Exception as e:                     # noqa: BLE001
                print("  FAIL PBQ", p["id"], e); fails += 1
    from . import gamebank as GB
    gq, bad = GB.selfcheck()
    if bad or len(gq) < 100:
        print("  FAIL game question pool", len(gq), bad[:5]); fails += 1
    b = EX.load_bank(store.SAVE_DIR)
    if b["cm"]:
        broken = [q["sid"] for q in b["cm"] if not q["correct"] or len(q["opts"]) < 2 or q["obj"] not in OBJECTIVES]
        if broken:
            print("  FAIL CertMaster bank entries", broken[:5]); fails += 1
    # a mock exam can be built and graded
    try:
        tmp = {"qrec": {}, "pbq": {}}
        s = EX.new_mock(tmp, store.SAVE_DIR, "all")
        if len(s["items"]) != EX.MOCK_TOTAL or sum(1 for i in s["items"] if i["t"] == "pbq") != EX.MOCK_PBQS:
            print("  FAIL mock exam shape"); fails += 1
        r = EX.finish(tmp, s, store.SAVE_DIR)
        if r["pct"] > 10 or tmp["qrec"] or tmp["pbq"]:
            print("  FAIL blank mock exam should score near 0 and record nothing"); fails += 1
    except Exception as e:                             # noqa: BLE001
        print("  FAIL mock exam", e); fails += 1
    missing = set(OBJECTIVES) - {p["obj"] for p in PB.PBQS}
    if missing:
        print("  FAIL objectives without a PBQ:", sorted(missing)); fails += 1
    print(f"  Exam Prep: {len(PB.PBQS)} PBQs covering {len(OBJECTIVES) - len(missing)}/15 objectives, {len(gq)} game questions, "
          f"{len(b['cm'])} CertMaster questions - " + ("OK" if not fails else f"{fails} FAIL"))
    return fails
