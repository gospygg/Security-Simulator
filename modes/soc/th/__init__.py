"""Threat Intel & Hunting - the SOC mode's intel / ATT&CK / hunting / detection-engineering add-on.
All actions arrive through the SOC API as th_<action>. State lives in the SOC save under "th".
A session is a list of parts (quiz, intel pivoting, hunt, detection rule, YARA rule); every part is rebuilt from its seed."""
import json
import random
import re
import time
from collections import OrderedDict

from core import coachkey as K
from .. import engine as E
from . import attack as AT, content as C, hunts as H, intel as IN, yara as Y


class ThError(Exception):
    pass


TIERS = [  # name, parts, minutes, hints
    ("Intel Analyst", [("quiz", "concepts", 6), ("intel", 1)], 12, True),
    ("ATT&CK Mapper", [("quiz", "map", 6), ("quiz", "tactic", 4), ("hunt",)], 16, True),
    ("Hunter", [("intel", 2), ("hunt",), ("detect",)], 22, True),
    ("Detection Engineer", [("hunt",), ("detect",), ("yara", "full")], 24, False),
]


def Q(qid, text, kind, answer, hints=(), explain="", choices=None, tol=0, pts=10):
    return {"id": qid, "q": text, "kind": kind, "answer": answer if isinstance(answer, list) else [answer], "hints": list(hints),
            "explain": explain, "choices": choices, "tol": tol, "pts": pts}


def default_state():
    return {"xp": 0, "story": {"done": {}}, "free": {"rating": 10, "runs": 0, "correct": 0, "answered": 0},
            "chal": {"unlocked": 1, "best": {}}, "session": None, "drills": [],
            "stats": {"questions": 0, "correct": 0, "pivots": 0, "searches": 0, "rules": 0, "rules_ok": 0, "yara": 0, "yara_ok": 0, "hunts": 0}}


def state(d):
    st = d.setdefault("th", default_state())
    base = default_state()
    for k, v in base.items():
        st.setdefault(k, v)
    for k, v in base["stats"].items():
        st["stats"].setdefault(k, v)
    return st


# ============================================================================== part building (deterministic from seed)
_hcache = OrderedDict()


def _hunt_data(part):
    k = (part["type"], part["name"], part["seed"])
    if k not in _hcache:
        spec = (H.HUNTS if part["type"] == "hunt" else H.DETECTIONS)[part["name"]]
        _hcache[k] = H.session(part["seed"], spec["scen"])
        if len(_hcache) > 6:
            _hcache.popitem(last=False)
    _hcache.move_to_end(k)
    return _hcache[k]


def _intel(part):
    return IN.build(part["seed"], part["level"])


def _yara(part):
    smp, info = Y.samples(part["seed"])
    if part.get("mode") == "basic":
        smp = [x for x in smp if not x["bad"] or x["name"] in ("sample_a.bin", "sample_b.bin")]
    return smp, info


def part_questions(part):
    t = part["type"]
    rng = random.Random(part["seed"])
    if t == "quiz":
        qs = []
        for item in part["items"]:
            kind = item[0]
            if kind == "concepts":
                qs += [C.concept_q(Q, cid, rng) for cid in item[1]]
            elif kind == "map":
                qs += [C.map_q(Q, i, rng) for i in rng.sample(range(len(AT.OBS)), item[1])]
            elif kind == "tactic":
                qs += [C.map_q(Q, i, rng, tactic=True) for i in rng.sample(range(len(AT.OBS)), item[1])]
            elif kind == "order":
                qs.append(C.order_q(Q, item[1], rng))
        seen, out = set(), []
        for q in qs:                                  # ids must be unique inside a part
            while q["id"] in seen:
                q["id"] += "_"
            seen.add(q["id"])
            out.append(q)
        return out
    if t == "intel":
        _db, facts = _intel(part)
        qs = IN.questions(facts, Q, part["level"])
        if part.get("qids"):
            qs = [q for q in qs if q["id"] in part["qids"]]
        return qs
    if t == "hunt":
        _s, built = _hunt_data(part)
        return H.hunt_questions(part["name"], built, Q)
    if t == "detect":
        d = H.DETECTIONS[part["name"]]
        tech = AT.BY_ID[d["mitre"]]
        others = random.Random(part["seed"]).sample([x for x in AT.T if x[0] != d["mitre"]], 3)
        ch = [f"{tech[0]} {tech[1]}"] + [f"{x[0]} {x[1]}" for x in others]
        random.Random(part["seed"] + 1).shuffle(ch)
        return [Q("rule", "Write the detection search. It must return every malicious event and nothing else (an event search - no | stats).",
                  "spl_rule", d["model"], ["Start broad (the index and EventCode/process), then look at what the benign version has in common.",
                                           "Add a condition the benign events don't meet - e.g. NOT user=<the approved admin>, or the parent process."],
                  explain=f"One good answer: {d['model']}", pts=30),
                Q("mitre", "Which ATT&CK technique does this detection cover?", "choice", f"{tech[0]} {tech[1]}", choices=ch, explain=tech[3])]
    if t == "yara":
        _smp, info = _yara(part)
        qs = [Q("rule", "Write a YARA rule that matches every sample of the family and none of the clean files.", "yara_rule", info["model"],
                ["Open the samples and find strings that appear in the bad ones but not the clean ones (the mutex, the user agent, the config marker).",
                 "One sample stores the mutex as UTF-16 - add the 'wide' modifier. One has the marker in lower case - add 'nocase'.",
                 "Use '2 of them' so one changed string doesn't break the rule."],
                explain="Model rule:\n" + info["model"], pts=30)]
        if part.get("mode") == "full":
            qs.append(Q("wide", "Which YARA string modifier matches text stored as UTF-16 (two bytes per character)?", "choice", "wide",
                        choices=["wide", "nocase", "fullword", "ascii"], explain="Windows programs often store strings as UTF-16LE. 'ascii wide' matches both."))
        return qs
    return []


def _quiz_items(spec, rng):
    """Story parts → session parts: consecutive quiz-type items are merged into one quiz part."""
    parts, cur = [], None
    for p in spec:
        if p[0] in ("concepts", "map", "tactic", "order"):
            if cur is None:
                cur = {"type": "quiz", "items": [], "seed": rng.randint(1, 10 ** 6)}
                parts.append(cur)
            cur["items"].append(list(p))
            continue
        cur = None
        seed = rng.randint(1, 10 ** 6)
        if p[0] == "intel":
            parts.append({"type": "intel", "level": p[1], "qids": p[2], "seed": seed})
        elif p[0] in ("hunt", "detect"):
            parts.append({"type": p[0], "name": p[1], "seed": seed})
        elif p[0] == "yara":
            parts.append({"type": "yara", "mode": p[1], "seed": seed})
    return parts


def _session(kind, ref, title, parts, minutes=None, hints=True):
    return {"kind": kind, "ref": ref, "title": title, "parts": parts, "pi": 0, "answers": {}, "hints": {}, "started": time.time(),
            "ends": time.time() + minutes * 60 if minutes else None, "allow_hints": hints, "searches": [], "pivots": [], "yara_runs": 0}


def story_session(mid):
    m = C.BY_ID[mid]
    rng = random.Random(f"{mid}-{time.time()}")
    return _session("story", mid, f"{mid} {m['title']}", _quiz_items(m["parts"], rng))


def _random_part(kind, rng, extra=None):
    seed = rng.randint(1, 10 ** 6)
    if kind == "quiz":
        sub = extra[0]
        n = extra[1]
        if sub == "concepts":
            return {"type": "quiz", "items": [["concepts", rng.sample(list(C.CONCEPTS), n)]], "seed": seed}
        return {"type": "quiz", "items": [[sub, n]], "seed": seed}
    if kind == "intel":
        return {"type": "intel", "level": extra[0] if extra else 1, "qids": None, "seed": seed}
    if kind == "hunt":
        return {"type": "hunt", "name": rng.choice(list(H.HUNTS)), "seed": seed}
    if kind == "detect":
        return {"type": "detect", "name": rng.choice(list(H.DETECTIONS)), "seed": seed}
    return {"type": "yara", "mode": extra[0] if extra else "full", "seed": seed}


def free_session(st):
    rng = random.Random()
    r = st["free"]["rating"]
    pool = ["intel", "hunt", "hunt", "detect", "yara"]
    main = rng.choice(pool)
    parts = [_random_part("quiz", rng, (rng.choice(["map", "tactic", "concepts"]), 4))]
    if main == "intel":
        parts.append(_random_part("intel", rng, (2 if r >= 40 else 1,)))
    elif main == "yara":
        parts.append(_random_part("yara", rng, ("full" if r >= 30 else "basic",)))
    else:
        parts.append(_random_part(main, rng))
    return _session("free", "free", "Free Roam", parts)


def challenge_session(tier):
    name, spec, minutes, hints = TIERS[tier - 1]
    rng = random.Random()
    parts = [_random_part(p[0], rng, p[1:] or None) for p in spec]
    return _session("challenge", str(tier), f"Challenge: {name}", parts, minutes, hints)


# ============================================================================== grading
def _norm(s):
    return re.sub(r"\s+", " ", str(s).strip().strip('"').strip("'").strip()).lower().rstrip(".")


def grade_simple(q, given):
    g = str(given or "").strip()
    if not g:
        return False
    if q["kind"] == "int":
        try:
            v = int(float(re.sub(r"[,\s_]", "", g)))
        except ValueError:
            return False
        return any(abs(v - int(a)) <= int(q.get("tol") or 0) for a in q["answer"])
    if q["kind"] == "choice":
        return g in [str(a) for a in q["answer"]]
    if q["kind"] == "order":
        try:
            got = json.loads(g)
        except ValueError:
            return False
        return [str(x) for x in got] == [str(x) for x in q["answer"]]
    n = _norm(g)
    return any(n == _norm(a) for a in q["answer"])


def _yara_check(part, rule):
    smp, _info = _yara(part)
    try:
        r = Y.run(rule, smp)
    except Y.YaraError as e:
        return {"ok": False, "error": str(e)}
    rows = [{"name": x["name"], "match": x["match"], "bad": s["bad"], "counts": x["counts"]} for x, s in zip(r["results"], smp)]
    missed = sum(1 for x in rows if x["bad"] and not x["match"])
    fps = sum(1 for x in rows if not x["bad"] and x["match"])
    ok = missed == 0 and fps == 0
    return {"ok": ok, "rows": rows, "missed": missed, "fps": fps,
            "msg": "Perfect: every family sample and no clean files." if ok else f"Missed {missed} family sample(s); matched {fps} clean file(s)."}


def _qkey(s, qid, pi=None):
    return f"{s['pi'] if pi is None else pi}:{qid}"


def _cur(s):
    return s["parts"][s["pi"]]


def _score(q, rec, hints):
    if not rec or not rec.get("ok"):
        return 0
    return max(int(q["pts"] * 0.3), q["pts"] - 3 * max(0, rec["tries"] - 1) - (2 if q["pts"] <= 10 else 5) * hints)


def summary(s):
    earned = possible = done = alln = 0
    for pi, p in enumerate(s["parts"]):
        for q in part_questions(p):
            rec = s["answers"].get(_qkey(s, q["id"], pi)) or {}
            alln += 1
            possible += q["pts"]
            if rec.get("ok") or rec.get("revealed"):
                done += 1
            earned += rec.get("pts", 0) if rec.get("ok") else 0
    return {"earned": earned, "possible": possible, "done": done, "all": alln, "complete": done == alln,
            "pct": round(100 * earned / possible) if possible else 0}


def _stars(pct):
    return 3 if pct >= 90 else 2 if pct >= 70 else 1


def _letter(pct):
    return "A" if pct >= 90 else "B" if pct >= 80 else "C" if pct >= 70 else "D" if pct >= 60 else "F"


def _sess(st):
    s = st.get("session")
    if not s:
        raise ThError("Nothing is open. Start a mission, Free Roam or a Challenge from the Threat Intel & Hunting home.")
    return s


def _find_q(s, qid):
    q = next((x for x in part_questions(_cur(s)) if x["id"] == qid), None)
    if not q:
        raise ThError("Unknown question.")
    return q


def answer(st, body):
    s = _sess(st)
    _check_clock(st)
    if not st.get("session"):
        raise ThError("Time's up - the challenge has ended.")
    q = _find_q(s, str(body.get("qid")))
    k = _qkey(s, q["id"])
    rec = s["answers"].setdefault(k, {"tries": 0})
    if rec.get("ok") or rec.get("revealed"):
        return {"ok": rec.get("ok", False), "already": True}
    limit = 3 if q["kind"] in ("spl_rule", "yara_rule") else 2
    if s["kind"] == "challenge" and rec["tries"] >= limit:
        raise ThError("No more tries on this one in a challenge.")
    given = str(body.get("answer", ""))[:4000]
    res = {}
    if q["kind"] == "spl_rule":
        s2, built = _hunt_data(_cur(s))
        g = H.grade_detection(s2, built, _cur(s)["name"], given)
        if g.get("error"):
            return {"ok": False, "error": g["error"], "tries": rec["tries"]}
        ok = g["ok"]
        res["detail"] = g
        st["stats"]["rules"] += 1
        st["stats"]["rules_ok"] += 1 if ok else 0
    elif q["kind"] == "yara_rule":
        g = _yara_check(_cur(s), given)
        if g.get("error"):
            return {"ok": False, "error": g["error"], "tries": rec["tries"]}
        ok = g["ok"]
        res["detail"] = g
        st["stats"]["yara"] += 1
        st["stats"]["yara_ok"] += 1 if ok else 0
    else:
        ok = grade_simple(q, given)
    rec["tries"] += 1
    rec["given"] = given
    st["stats"]["questions"] += 1
    if ok:
        rec["ok"] = True
        rec["pts"] = _score(q, rec, s["hints"].get(k, 0))
        st["stats"]["correct"] += 1
    elif s["kind"] == "challenge" and rec["tries"] >= limit:
        rec["revealed"] = True
        rec["pts"] = 0
    res.update(ok=ok, tries=rec["tries"])
    if ok or rec.get("revealed"):
        res["explain"] = q.get("explain", "")
        res["answer"] = _ans_text(q)
    return res


def _ans_text(q):
    if q["kind"] == "order":
        return " → ".join(map(str, q["answer"]))
    return str(q["answer"][0])


def hint(st, body):
    s = _sess(st)
    if not s["allow_hints"]:
        raise ThError("No hints at this challenge tier.")
    q = _find_q(s, str(body.get("qid")))
    k = _qkey(s, q["id"])
    n = s["hints"].get(k, 0)
    if n >= len(q.get("hints") or []):
        raise ThError("No more hints for this one." + (" You can reveal the answer instead." if s["kind"] != "challenge" else ""))
    s["hints"][k] = n + 1
    return {"hint": q["hints"][n], "used": n + 1, "total": len(q["hints"])}


def reveal(st, body):
    s = _sess(st)
    if s["kind"] == "challenge":
        raise ThError("No revealing answers in a challenge.")
    q = _find_q(s, str(body.get("qid")))
    rec = s["answers"].setdefault(_qkey(s, q["id"]), {"tries": 0})
    if not rec.get("ok"):
        rec["revealed"] = True
        rec["pts"] = 0
    return {"answer": _ans_text(q), "explain": q.get("explain", "")}


# ============================================================================== views
def _pub_q(s, q, pi):
    k = _qkey(s, q["id"], pi)
    rec = s["answers"].get(k) or {}
    hu = s["hints"].get(k, 0)
    done = bool(rec.get("ok") or rec.get("revealed"))
    out = {"id": q["id"], "q": q["q"], "kind": q["kind"], "choices": q.get("choices"), "pts": q["pts"], "done": done, "ok": bool(rec.get("ok")),
           "revealed": bool(rec.get("revealed")), "tries": rec.get("tries", 0), "given": rec.get("given"),
           "hints_total": len(q.get("hints") or []) if s["allow_hints"] else 0, "hints": (q.get("hints") or [])[:hu], "earned": rec.get("pts", 0)}
    if done:
        out["answer"] = _ans_text(q)
        out["explain"] = q.get("explain", "")
    return out


def _part_info(s, pi):
    p = s["parts"][pi]
    info = {"type": p["type"], "i": pi}
    if p["type"] == "quiz":
        info["title"] = "Knowledge check"
        info["brief"] = "Answer each question. Wrong answers cost a few points; hints and reveals are on the right."
    elif p["type"] == "intel":
        _db, f = _intel(p)
        info["title"] = "Intel workbench - pivoting"
        info["brief"] = (f"An EDR alert on a Kestrel workstation flagged a file. SHA-256:\n{f['sha']}\n"
                         "Search it in the workbench, then pivot on every new indicator you find (domain → WHOIS → e-mail → other domains…).")
        info["start"] = f["sha"]
    elif p["type"] == "hunt":
        hs = H.HUNTS[p["name"]]
        hs_s, _b = _hunt_data(p)
        info.update(title=f"Hunt: {hs['title']}", brief=hs["hypothesis"], mitre=[AT.technique(t) for t in hs["mitre"]],
                    window=hs_s["window"], hint_query=hs["model"] if s["allow_hints"] else None)
    elif p["type"] == "detect":
        d = H.DETECTIONS[p["name"]]
        hs_s, _b = _hunt_data(p)
        info.update(title=f"Detection: {d['title']}", brief=d["brief"], window=hs_s["window"])
    elif p["type"] == "yara":
        smp, info_y = _yara(p)
        info.update(title="YARA rule writing", brief="These files were pulled from quarantine. Some are the GullRAT family, some are clean. "
                                                    "Write one rule that matches only the family. (All samples are harmless training text.)",
                    samples=[{"name": x["name"], "size": len(x["data"]), "bad": x["bad"]} for x in smp],
                    template="rule GullRAT_Family {\n  strings:\n    $a = \"\"\n  condition:\n    any of them\n}")
    return info


def view(st):
    s = st.get("session")
    if not s:
        return {"session": None}
    _check_clock(st)
    s = st.get("session")
    if not s:
        return {"session": None, "ended": st.get("_last_result")}
    parts = []
    for pi, p in enumerate(s["parts"]):
        qs = part_questions(p)
        done = sum(1 for q in qs if (s["answers"].get(_qkey(s, q["id"], pi)) or {}).get("ok") or (s["answers"].get(_qkey(s, q["id"], pi)) or {}).get("revealed"))
        parts.append({"i": pi, "type": p["type"], "done": done, "total": len(qs)})
    out = {"session": {"kind": s["kind"], "ref": s["ref"], "title": s["title"], "pi": s["pi"], "allow_hints": s["allow_hints"]},
           "parts": parts, "part": _part_info(s, s["pi"]), "questions": [_pub_q(s, q, s["pi"]) for q in part_questions(_cur(s))],
           "summary": summary(s), "pivots": s["pivots"][-20:], "searches": s["searches"][-12:]}
    if s["kind"] == "story":
        m = C.BY_ID[s["ref"]]
        out["mission"] = {"id": m["id"], "chapter": m["chapter"], "brief": m["brief"], "learn": m["learn"]}
    if s.get("ends"):
        out["clock"] = {"remaining": max(0, int(s["ends"] - time.time())), "total": int(s["ends"] - s["started"])}
    return out


def _check_clock(st):
    s = st.get("session")
    if s and s.get("ends") and time.time() > s["ends"]:
        st["_last_result"] = finish(st, forced=True)


def hub(st):
    done = st["story"]["done"]
    chapters, unlocked = [], True
    for ch in C.CHAPTERS:
        ms = []
        for m in C.MISSIONS:
            if m["chapter"] != ch["n"]:
                continue
            rec = done.get(m["id"])
            status = "done" if rec else ("open" if unlocked else "locked")
            if not rec:
                unlocked = False
            ms.append({"id": m["id"], "title": m["title"], "status": status, "stars": rec["stars"] if rec else 0})
        chapters.append({**ch, "missions": ms, "complete": all(x["status"] == "done" for x in ms)})
    s = st.get("session")
    f = st["free"]
    return {"xp": st["xp"], "chapters": chapters, "free": {**f, "level": _lvl(f["rating"])},
            "chal": {"unlocked": st["chal"]["unlocked"], "best": st["chal"]["best"],
                     "tiers": [{"n": i + 1, "name": t[0], "minutes": t[2], "hints": t[3], "parts": [p[0] for p in t[1]]} for i, t in enumerate(TIERS)]},
            "session": {"kind": s["kind"], "title": s["title"]} if s else None, "stats": st["stats"],
            "drills": list(reversed(st["drills"]))[:8], "drill_kinds": {k: {"title": v[0], "desc": v[1]} for k, v in C.DRILLS.items()}}


def _lvl(r):
    return "Beginner" if r < 35 else "Intermediate" if r < 70 else "Advanced"


# ============================================================================== finishing
def finish(st, forced=False):
    s = _sess(st)
    sm = summary(s)
    res = {"kind": s["kind"], "title": s["title"], **sm}
    if s["kind"] == "story":
        if not sm["complete"] and not forced:
            raise ThError(f"{sm['all'] - sm['done']} question(s) still open.")
        mid = s["ref"]
        prev = st["story"]["done"].get(mid)
        first = prev is None
        stars = _stars(sm["pct"])
        if first or sm["pct"] > prev.get("pct", 0):
            st["story"]["done"][mid] = {"pct": sm["pct"], "stars": stars, "t": time.time()}
        gain = sm["pct"] * 2 if first else sm["pct"] // 4
        m = C.BY_ID[mid]
        idx = C.MISSIONS.index(m)
        res.update(stars=stars, first=first, debrief=m["debrief"], next=C.MISSIONS[idx + 1]["id"] if idx + 1 < len(C.MISSIONS) else None)
    elif s["kind"] == "free":
        f = st["free"]
        f["runs"] += 1
        f["answered"] += sm["all"]
        f["correct"] += sm["done"]
        delta = round((sm["pct"] / 100 - 0.65) * 18)
        f["rating"] = max(1, min(100, f["rating"] + delta))
        gain = sm["earned"] // 2
        res.update(rating=f["rating"], delta=delta, level=_lvl(f["rating"]))
    else:
        tier = int(s["ref"])
        grade = _letter(sm["pct"])
        best = st["chal"]["best"].get(str(tier))
        if not best or sm["pct"] > best["pct"]:
            st["chal"]["best"][str(tier)] = {"pct": sm["pct"], "grade": grade}
        if grade in ("A", "B") and tier == st["chal"]["unlocked"] and tier < len(TIERS):
            st["chal"]["unlocked"] = tier + 1
            res["unlocked"] = tier + 1
        gain = sm["earned"]
        res.update(grade=grade, tier=tier, forced=forced)
    if any(p["type"] == "hunt" for p in s["parts"]):
        st["stats"]["hunts"] += 1
    st["xp"] += gain
    res["xp"] = gain
    review = []
    for pi, p in enumerate(s["parts"]):
        for q in part_questions(p):
            rec = s["answers"].get(_qkey(s, q["id"], pi)) or {}
            review.append({"q": q["q"], "ok": bool(rec.get("ok")), "given": rec.get("given"), "answer": _ans_text(q), "explain": q.get("explain", "")})
    res["review"] = review
    st["session"] = None
    return res


# Keep each story run for "Review last run" (core/review.py) - wraps the finish above without changing it.
_finish_raw = finish


def finish(st, forced=False):
    import copy
    from core import review
    s = copy.deepcopy(st.get("session"))
    r = _finish_raw(st, forced)
    if s and s.get("kind") == "story":
        review.save("soc", "th:" + s["ref"], r, s)
    return r


def start(st, body):
    cur = st.get("session")
    if cur and cur["kind"] == "challenge" and not body.get("force"):
        raise ThError("A challenge is running - finish it first.")
    kind = str(body.get("kind"))
    if kind == "story":
        mid = str(body.get("id"))
        if mid not in C.BY_ID:
            raise ThError("Unknown mission.")
        h = hub(st)
        stt = next((m["status"] for c in h["chapters"] for m in c["missions"] if m["id"] == mid), "locked")
        if stt == "locked":
            raise ThError("Finish the earlier missions first.")
        s = story_session(mid)
    elif kind == "free":
        s = free_session(st)
    elif kind == "challenge":
        tier = int(body.get("tier", 1))
        if not 1 <= tier <= st["chal"]["unlocked"]:
            raise ThError("That tier is locked - get a B or better on the one before it.")
        s = challenge_session(tier)
    else:
        raise ThError("Unknown kind.")
    st["session"] = s
    st.pop("_last_result", None)
    return view(st)


# ============================================================================== workbench tools
def lookup(st, body):
    s = _sess(st)
    p = _cur(s)
    if p["type"] != "intel":
        raise ThError("The intel workbench is only open during a pivoting task.")
    q = str(body.get("q", "")).strip()[:200]
    db, _f = _intel(p)
    r = IN.lookup(db, q)
    if q and q.lower() not in [x.lower() for x in s["pivots"]]:
        s["pivots"].append(q)
        st["stats"]["pivots"] += 1
    return r


def search(st, body):
    s = _sess(st)
    p = _cur(s)
    if p["type"] not in ("hunt", "detect"):
        raise ThError("The SIEM is only open during a hunt or detection task.")
    hs, _b = _hunt_data(p)
    q = str(body.get("q", ""))[:2000]
    r = E.search(hs, q, body.get("earliest") or None, body.get("latest") or None)
    s["searches"] = (s["searches"] + [q])[-30:]
    st["stats"]["searches"] += 1
    return r


def yara_test(st, body):
    s = _sess(st)
    p = _cur(s)
    if p["type"] != "yara":
        raise ThError("YARA testing is only open during a YARA task.")
    s["yara_runs"] += 1
    return _yara_check(p, str(body.get("rule", ""))[:4000])


def sample(st, body):
    s = _sess(st)
    p = _cur(s)
    if p["type"] != "yara":
        raise ThError("No samples open.")
    smp, _i = _yara(p)
    x = next((x for x in smp if x["name"] == body.get("name")), None)
    if not x:
        raise ThError("Unknown sample.")
    data = x["data"]
    rows = []
    for off in range(0, min(len(data), 4096), 16):
        chunk = data[off:off + 16]
        rows.append({"off": f"{off:08x}", "hex": " ".join(f"{b:02x}" for b in chunk), "asc": "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)})
    strings = [m.group().decode() for m in re.finditer(rb"[\x20-\x7e]{5,}", data)]
    wide = [m.group().decode("utf-16-le") for m in re.finditer(rb"(?:[\x20-\x7e]\x00){5,}", data)]
    return {"name": x["name"], "size": len(data), "rows": rows, "strings": strings, "wide": wide}


def goto(st, body):
    s = _sess(st)
    i = int(body.get("i", 0))
    if not 0 <= i < len(s["parts"]):
        raise ThError("No such step.")
    s["pi"] = i
    return view(st)


# ============================================================================== dispatcher
READONLY = {"hub", "view", "lookup_ro", "sample", "attack", "learn", "learn_catalog", "drill_items"}


def api(action, body, d):
    st = state(d)
    if action == "hub":
        return hub(st)
    if action == "view":
        return view(st)
    if action == "start":
        return start(st, body)
    if action == "leave":
        s = st.get("session")
        res = finish(st, forced=True) if s and s["kind"] == "challenge" else None
        st["session"] = None
        return {"ok": True, "result": res}
    if action == "finish":
        return finish(st)
    if action == "answer":
        return answer(st, body)
    if action == "hint":
        return hint(st, body)
    if action == "reveal":
        return reveal(st, body)
    if action == "goto":
        return goto(st, body)
    if action == "lookup":
        return lookup(st, body)
    if action == "search":
        return search(st, body)
    if action == "yara_test":
        return yara_test(st, body)
    if action == "sample":
        return sample(st, body)
    if action == "attack":
        return AT.catalog()
    if action == "learn_catalog":
        return {"course": [{"id": k, "title": C.LESSONS[k][0]} for k in C.COURSE]}
    if action == "learn":
        k = str(body.get("id"))
        if k not in C.LESSONS:
            raise ThError("Unknown lesson.")
        return {"id": k, "title": C.LESSONS[k][0], "body": C.LESSONS[k][1].strip()}
    if action == "drill_items":
        k = str(body.get("kind"))
        if k not in C.DRILLS:
            raise ThError("Unknown drill.")
        return {"kind": k, "title": C.DRILLS[k][0], "items": C.drill_items(k, random.Random())}
    if action == "drill_done":
        k = str(body.get("kind"))
        if k not in C.DRILLS:
            raise ThError("Unknown drill.")
        right, total = int(body.get("right", 0)), max(1, int(body.get("total", 1)))
        right = max(0, min(right, total))
        st["drills"] = (st["drills"] + [{"kind": k, "title": C.DRILLS[k][0], "right": right, "total": total, "t": time.time()}])[-30:]
        gain = right * 2
        st["xp"] += gain
        return {"xp": gain}
    raise ThError("Unknown Threat Intel action.")


def stats_extra(d):
    st = state(d)
    return {"Intel & hunting missions": len(st["story"]["done"]), "Detection rules passed": st["stats"]["rules_ok"],
            "YARA rules passed": st["stats"]["yara_ok"]}


def mentor_context(d, ctx):
    st = state(d)
    s = st.get("session")
    lines = []
    if not s:
        return "Nothing open in Threat Intel & Hunting right now (they may be reading lessons or browsing ATT&CK)."
    p = _part_info(s, s["pi"])
    lines.append(f"Session: {s['title']} ({s['kind']}). Current step: {p['title']}.")
    lines.append("Brief: " + p.get("brief", ""))
    open_qs = []
    for q in part_questions(_cur(s)):
        rec = s["answers"].get(_qkey(s, q["id"])) or {}
        state_ = "answered correctly" if rec.get("ok") else "revealed" if rec.get("revealed") else f"open ({rec.get('tries', 0)} tries)"
        lines.append(f"Q: {q['q']} [{state_}]")
        if not rec.get("ok"):
            open_qs.append(q)
    if s["kind"] != "challenge":
        lines.append(K.block(K.questions(open_qs)))
    if s["searches"]:
        lines.append("Their recent searches: " + " | ".join(s["searches"][-4:]))
    if s["pivots"]:
        lines.append("Indicators they've pivoted on: " + ", ".join(s["pivots"][-8:]))
    lines.append("Coach them toward the method (what to search or pivot on next). Never give the answer to an open question outright.")
    return "\n".join(lines)


def selftest():
    from . import solve
    return solve.run()
