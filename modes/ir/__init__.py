"""Incident Response mode: tabletop exercises at Kestrel Logistics (fictional).

You are the IR lead. Each exercise runs over several in-game days as a series of injects - messages from the CISO, Legal, IT,
the DFIR retainer, executives and the press. Decisions are one-shot and move five metrics (containment, evidence, operations,
trust, compliance) and the systems board. Sessions: story · free (random exercise, adaptive) · challenge (timed, per-inject clock).
Every finished exercise produces an after-action report.
"""
import random
import re
import threading
import time

from core import coachkey as K, store
from . import learn as LN, scen as SC

META = {"id": "ir", "name": "Incident Response", "icon": "🚨"}
_lock = threading.RLock()
_data = None
RANKS = [(0, "IR Trainee"), (300, "Incident Handler I"), (1000, "Incident Handler II"), (2500, "Senior Incident Handler"), (4500, "IR Lead"),
         (7500, "IR Manager"), (12000, "Director of Incident Response")]
TIERS = [  # name, scenario pool, total minutes, seconds per inject, hints
    ("Drill night", ["bec"], 25, 150, True),
    ("Long night", ["insider", "cloud"], 25, 120, True),
    ("Breach", ["webapp"], 25, 90, False),
    ("Crisis", ["ransomware"], 35, 90, False),
]
STORY = [{"id": f"{i + 1}", "scen": k} for i, k in enumerate(SC.ORDER)]
STORY_BY = {m["id"]: m for m in STORY}
PTS = {2: 10, 1: 5, 0: 0}
HINT_COST = 3
START_METRIC = 60


class ModeError(Exception):
    pass


def _load():
    global _data
    if _data is None:
        d = store.load("ir")
        d.setdefault("xp", 0)
        d.setdefault("minutes", 0.0)
        d.setdefault("last_seen", time.time())
        d.setdefault("story", {"done": {}})
        d.setdefault("free", {"rating": 10, "runs": 0, "answered": 0, "correct": 0})
        d.setdefault("chal", {"unlocked": 1, "best": {}})
        d.setdefault("stats", {"exercises": 0, "injects": 0, "best": 0, "harmful": 0, "hints": 0, "timeouts": 0, "checks": 0, "checks_ok": 0})
        d.setdefault("drills", [])
        d.setdefault("aars", [])
        d.setdefault("session", None)
        _data = d
    return _data


def _save():
    store.save("ir", _data)


def _count_time():
    d = _load()
    now = time.time()
    gap = now - d.get("last_seen", now)
    if d.get("session") and 0 < gap < 120:
        d["minutes"] += gap / 60
    d["last_seen"] = now


def rank(xp):
    name, nxt = RANKS[0][1], None
    for i, (lim, n) in enumerate(RANKS):
        if xp >= lim:
            name = n
            nxt = RANKS[i + 1][0] if i + 1 < len(RANKS) else None
    return {"name": name, "next": nxt}


# ============================================================================== helpers
def fill(text, vars_):
    return re.sub(r"\{(\w+)\}", lambda m: vars_.get(m.group(1), m.group(0)), text)


def flat(scen_key):
    sc = SC.SCENARIOS[scen_key]
    return [(di, inj) for di, day in enumerate(sc["days"]) for inj in day["injects"]]


def new_session(kind, ref, scen_key, title, seed=None, minutes=None, per_inject=None, hints=True):
    seed = seed if seed is not None else random.randint(1, 10 ** 9)
    rng = random.Random(seed)
    sc = SC.SCENARIOS[scen_key]
    vars_ = {k: rng.choice(v) for k, v in sc["vars"].items()}
    perm = {}
    for _di, inj in flat(scen_key):
        n = {"decide": len(inj.get("opts", [])), "ask": len(inj.get("choices", [])), "order": len(inj.get("items", [])), "match": len(inj.get("rows", []))}[inj["type"]]
        p = list(range(n))
        rng.shuffle(p)
        if inj["type"] == "order" and p == sorted(p) and n > 1:
            p[0], p[1] = p[1], p[0]                    # never show an ordering task already solved
        perm[inj["id"]] = p
    s = {"kind": kind, "ref": ref, "scen": scen_key, "title": title, "seed": seed, "vars": vars_, "perm": perm, "pos": 0,
         "metrics": {k: START_METRIC for k, _n, _d in SC.METRICS}, "hosts": {fill(h, vars_): "ok" for h, _r in sc["hosts"]},
         "flags": [], "log": [], "answers": {}, "hints": {}, "started": time.time(), "ends": time.time() + minutes * 60 if minutes else None,
         "per_inject": per_inject, "inj_started": time.time(), "allow_hints": hints, "seen_day": -1}
    _arrive(s)
    return s


def _cur(s):
    f = flat(s["scen"])
    return f[s["pos"]] if s["pos"] < len(f) else (None, None)


def _arrive(s):
    """An inject lands: apply its board changes and restart the per-inject clock."""
    _di, inj = _cur(s)
    if not inj:
        return
    for h, st in inj.get("sets", {}).items():
        h = fill(h, s["vars"])
        if s["hosts"].get(h) in (None, "ok", "suspect"):
            s["hosts"][h] = st
    s["inj_started"] = time.time()


def _apply(s, fx, hosts=None, flag=None):
    for k, v in (fx or {}).items():
        s["metrics"][k] = max(0, min(100, s["metrics"][k] + v))
    for h, st in (hosts or {}).items():
        s["hosts"][fill(h, s["vars"])] = st
    if flag and flag not in s["flags"]:
        s["flags"].append(flag)


def _log(s, inj, text, grade=None):
    di, _ = _cur(s)
    day = SC.SCENARIOS[s["scen"]]["days"][di]["label"]
    s["log"].append({"day": day, "at": inj["at"], "who": SC.CAST.get(inj["who"], inj["who"]), "text": text, "g": grade})


def _pub_inject(s, inj):
    v = s["vars"]
    text = fill(inj["text"], v)
    extra = [fill(t, v) for fl, t in inj.get("ifflag", {}).items() if fl in s["flags"]]
    out = {"id": inj["id"], "type": inj["type"], "who": SC.CAST.get(inj["who"], inj["who"]), "role": inj["who"], "at": inj["at"], "text": text,
           "extra": extra, "phase": inj["phase"], "has_hint": bool(inj.get("hint")) and s["allow_hints"]}
    p = s["perm"][inj["id"]]
    if inj["type"] == "decide":
        out["options"] = [fill(inj["opts"][i]["t"], v) for i in p]
    elif inj["type"] == "ask":
        out["choices"] = [fill(inj["choices"][i], v) for i in p]
    elif inj["type"] == "order":
        out["items"] = [fill(inj["items"][i], v) for i in p]
    else:
        out["rows"] = [fill(inj["rows"][i][0], v) for i in p]
        out["choices"] = inj["choices"]
    rec = s["answers"].get(inj["id"])
    if rec:
        out["tries"] = rec.get("tries", 0)
    hu = s["hints"].get(inj["id"], 0)
    if hu:
        out["hint"] = fill(inj["hint"], v)
    return out


def _best_text(s, inj):
    v = s["vars"]
    if inj["type"] == "decide":
        return fill(next(o["t"] for o in inj["opts"] if o["g"] == 2), v)
    if inj["type"] == "ask":
        return fill(inj["answer"], v)
    if inj["type"] == "order":
        return " → ".join(fill(x, v) for x in inj["items"])
    return "; ".join(f"{fill(a, v)} → {b}" for a, b in inj["rows"])


# ============================================================================== acting
def act(body):
    d = _load()
    s = d.get("session")
    if not s:
        raise ModeError("No exercise running.")
    _check_clock()
    if not d.get("session"):
        return {"ended": True, "result": d.get("_last_result")}
    di, inj = _cur(s)
    if not inj:
        raise ModeError("The exercise is complete - finish it to get your after-action report.")
    v = s["vars"]
    hint_pen = HINT_COST * s["hints"].get(inj["id"], 0)
    late = s.get("per_inject") and time.time() > s["inj_started"] + s["per_inject"] + 2
    rec = s["answers"].setdefault(inj["id"], {"tries": 0})
    st = d["stats"]
    out = {"id": inj["id"], "type": inj["type"]}
    if late:
        _apply(s, {"contain": -8, "ops": -5, "trust": -3})
        rec.update(done=True, pts=0, g=0, timeout=True)
        _log(s, inj, "No decision in time - the situation got worse while the team waited.", 0)
        st["timeouts"] += 1
        out.update(done=True, timeout=True, pts=0, why="Out of time. In a real incident, indecision is a decision - the attacker keeps moving.",
                   best=_best_text(s, inj), explain=fill(inj.get("explain", ""), v))
    elif inj["type"] == "decide":
        try:
            idx = s["perm"][inj["id"]][int(body.get("choice"))]
        except (TypeError, ValueError, IndexError):
            raise ModeError("Pick one of the options.")
        o = inj["opts"][idx]
        pts = max(0, PTS[o["g"]] - hint_pen) if o["g"] else 0
        before = dict(s["metrics"])
        _apply(s, o["fx"], o["hosts"], o.get("flag"))
        rec.update(done=True, pts=pts, g=o["g"], choice=idx)
        _log(s, inj, fill(o["t"], v), o["g"])
        st["injects"] += 1
        st["best"] += 1 if o["g"] == 2 else 0
        st["harmful"] += 1 if o["g"] == 0 else 0
        out.update(done=True, g=o["g"], pts=pts, why=fill(o["why"], v), chosen=fill(o["t"], v), best=_best_text(s, inj) if o["g"] < 2 else None,
                   delta={k: s["metrics"][k] - before[k] for k in s["metrics"] if s["metrics"][k] != before[k]})
    else:
        limit = 1 if s["kind"] == "challenge" or inj["type"] == "match" else 2
        if inj["type"] == "ask":
            given = str(body.get("answer", ""))
            ok = given == fill(inj["answer"], v)
            frac = 1.0 if ok else 0.0
        elif inj["type"] == "order":
            given = [str(x) for x in (body.get("order") or [])]
            ok = given == [fill(x, v) for x in inj["items"]]
            frac = 1.0 if ok else 0.0
        else:
            given = [str(x) for x in (body.get("rows") or [])]
            p = s["perm"][inj["id"]]
            right = [inj["rows"][i][1] for i in p]
            if len(given) != len(right) or any(g == "" for g in given):
                raise ModeError("Choose an owner for every row.")
            n_ok = sum(1 for a, b in zip(given, right) if a == b)
            frac = n_ok / len(right)
            ok = n_ok == len(right)
            out["row_ok"] = [a == b for a, b in zip(given, right)]
        rec["tries"] += 1
        st["checks"] += 1
        if not ok and rec["tries"] < limit:
            out.update(done=False, ok=False, tries=rec["tries"], msg="Not quite - one more try.")
            return out
        pts = round(10 * frac) if rec["tries"] == 1 else (5 if ok else 0)
        pts = max(0, pts - hint_pen) if pts else 0
        st["checks_ok"] += 1 if ok else 0
        g = 2 if ok else (1 if frac >= 0.5 else 0)
        rec.update(done=True, pts=pts, g=g)
        _apply(s, {"trust": 2} if ok else {})
        _log(s, inj, f"{'Correct' if ok else 'Missed'}: {fill(inj['text'], v)[:90]}", g)
        out.update(done=True, ok=ok, g=g, pts=pts, best=_best_text(s, inj), explain=fill(inj["explain"], v))
    # advance
    s["pos"] += 1
    ndi, ninj = _cur(s)
    out["complete"] = ninj is None
    out["new_day"] = ninj is not None and ndi != di
    _arrive(s)
    return out


def hint(body):
    d = _load()
    s = d.get("session")
    if not s:
        raise ModeError("No exercise running.")
    if not s["allow_hints"]:
        raise ModeError("No consultant tips at this tier.")
    _di, inj = _cur(s)
    if not inj or not inj.get("hint"):
        raise ModeError("No tip for this one.")
    if s["hints"].get(inj["id"]):
        return {"hint": fill(inj["hint"], s["vars"])}
    s["hints"][inj["id"]] = 1
    d["stats"]["hints"] += 1
    return {"hint": fill(inj["hint"], s["vars"])}


# ============================================================================== views
def summary(s):
    f = flat(s["scen"])
    earned = sum((s["answers"].get(inj["id"]) or {}).get("pts", 0) for _d, inj in f if (s["answers"].get(inj["id"]) or {}).get("done"))
    done = sum(1 for _d, inj in f if (s["answers"].get(inj["id"]) or {}).get("done"))
    possible = 10 * len(f)
    m = s["metrics"]
    health = round(sum(m.values()) / len(m))
    return {"earned": earned, "possible": possible, "done": done, "all": len(f), "complete": done == len(f),
            "pct": round(100 * earned / possible) if possible else 0, "health": health}


def view():
    d = _load()
    _check_clock()
    s = d.get("session")
    if not s:
        return {"session": None, "ended": d.pop("_last_result", None)}
    sc = SC.SCENARIOS[s["scen"]]
    di, inj = _cur(s)
    f = flat(s["scen"])
    feed = []
    for fdi, x in f[:s["pos"]]:
        rec = s["answers"].get(x["id"]) or {}
        item = {"id": x["id"], "day": sc["days"][fdi]["label"], "at": x["at"], "who": SC.CAST.get(x["who"], x["who"]), "role": x["who"],
                "text": fill(x["text"], s["vars"]), "type": x["type"], "g": rec.get("g"), "pts": rec.get("pts", 0), "timeout": rec.get("timeout", False)}
        if x["type"] == "decide" and "choice" in rec:
            o = x["opts"][rec["choice"]]
            item.update(chosen=fill(o["t"], s["vars"]), why=fill(o["why"], s["vars"]))
        elif x["type"] != "decide":
            item["explain"] = fill(x["explain"], s["vars"])
        if rec.get("g") != 2:
            item["best"] = _best_text(s, x)
        feed.append(item)
    sm = summary(s)
    out = {"session": {"kind": s["kind"], "ref": s["ref"], "title": s["title"], "scen": s["scen"], "allow_hints": s["allow_hints"], "icon": sc["icon"]},
           "days": [{"label": dd["label"], "n": len(dd["injects"]), "done": sum(1 for x in dd["injects"] if (s["answers"].get(x["id"]) or {}).get("done"))}
                    for dd in sc["days"]],
           "day": di if inj else len(sc["days"]) - 1, "intro": fill(sc["days"][di]["intro"], s["vars"]) if inj else "",
           "show_intro": bool(inj) and di != s["seen_day"],
           "inject": _pub_inject(s, inj) if inj else None, "feed": feed, "summary": sm,
           "metrics": [{"k": k, "name": n, "desc": ds, "v": s["metrics"][k]} for k, n, ds in SC.METRICS],
           "hosts": [{"name": fill(h, s["vars"]), "role": fill(r, s["vars"]), "state": s["hosts"].get(fill(h, s["vars"]), "ok")} for h, r in sc["hosts"]],
           "log": s["log"][-40:], "phase": inj["phase"] if inj else "Post-Incident Activity", "phases": SC.PHASES}
    if s.get("ends"):
        out["clock"] = {"remaining": max(0, int(s["ends"] - time.time()))}
    if s.get("per_inject") and inj:
        out["inject_clock"] = {"remaining": max(0, int(s["inj_started"] + s["per_inject"] - time.time())), "total": s["per_inject"]}
    if s["kind"] == "story":
        out["mission"] = {"id": s["ref"], "blurb": sc["blurb"]}
    return out


def seen_day():
    s = _load().get("session")
    if s:
        di, inj = _cur(s)
        if inj:
            s["seen_day"] = di
            s["inj_started"] = time.time()        # the clock starts once the day briefing is read
    return {"ok": True}


def _check_clock():
    d = _load()
    s = d.get("session")
    if s and s.get("ends") and time.time() > s["ends"]:
        d["_last_result"] = finish(forced=True)


def hub():
    d = _load()
    done = d["story"]["done"]
    missions, unlocked = [], True
    for m in STORY:
        sc = SC.SCENARIOS[m["scen"]]
        rec = done.get(m["id"])
        status = "done" if rec else ("open" if unlocked else "locked")
        if not rec:
            unlocked = False
        missions.append({"id": m["id"], "scen": m["scen"], "title": sc["title"], "icon": sc["icon"], "blurb": sc["blurb"], "days": len(sc["days"]),
                         "injects": len(flat(m["scen"])), "status": status, "stars": rec["stars"] if rec else 0})
    s = d.get("session")
    f = d["free"]
    return {"xp": d["xp"], "rank": rank(d["xp"]), "missions": missions, "free": {**f, "level": _lvl(f["rating"])},
            "chal": {"unlocked": d["chal"]["unlocked"], "best": d["chal"]["best"],
                     "tiers": [{"n": i + 1, "name": t[0], "minutes": t[2], "per": t[3], "hints": t[4],
                                "scen": " or ".join(SC.SCENARIOS[k]["title"] for k in t[1])} for i, t in enumerate(TIERS)]},
            "session": {"kind": s["kind"], "title": s["title"]} if s else None, "stats": d["stats"],
            "aars": [{"i": i, "title": a["title"], "t": a["t"], "grade": a.get("grade", ""), "pct": a["pct"]} for i, a in reversed(list(enumerate(d["aars"])))][:10],
            "drills": list(reversed(d["drills"]))[:8], "drill_kinds": {k: {"title": v[0], "desc": v[1]} for k, v in LN.DRILLS.items()}}


def _lvl(r):
    return "Beginner" if r < 35 else "Intermediate" if r < 70 else "Advanced"


def _letter(pct):
    return "A" if pct >= 90 else "B" if pct >= 80 else "C" if pct >= 70 else "D" if pct >= 60 else "F"


def _stars(pct):
    return 3 if pct >= 85 else 2 if pct >= 65 else 1


# ============================================================================== after-action report
def aar(s, sm, grade=None):
    sc = SC.SCENARIOS[s["scen"]]
    v = s["vars"]
    lines = [f"# After-Action Report - {s['title']}", "", f"**Organization:** Kestrel Logistics (training exercise)  ",
             f"**Scenario:** {sc['title']} - {fill(sc['blurb'], v)}  ", f"**Date of exercise:** {time.strftime('%Y-%m-%d')}  ",
             f"**Score:** {sm['earned']}/{sm['possible']} ({sm['pct']}%){f' - grade {grade}' if grade else ''}  ", "", "## Final incident metrics", "",
             "| Metric | Score | Meaning |", "|---|---|---|"]
    for k, n, ds in SC.METRICS:
        lines.append(f"| {n} | {s['metrics'][k]}/100 | {ds} |")
    lines += ["", "## Timeline of decisions", "", "| Day | Time | From | Decision / check | Rating |", "|---|---|---|---|---|"]
    for e in s["log"]:
        r = {2: "✅ best", 1: "⚠ acceptable", 0: "❌ poor"}.get(e["g"], "")
        lines.append(f"| {e['day']} | {e['at']} | {e['who']} | {e['text'].replace('|', '/')} | {r} |")
    good, improve = [], []
    for _di, inj in flat(s["scen"]):
        rec = s["answers"].get(inj["id"]) or {}
        if not rec.get("done"):
            improve.append(f"- **Not reached:** {fill(inj['text'], v)[:120]}…")
            continue
        if rec.get("g") == 2:
            good.append(f"- {fill(inj['text'], v)[:110]}…")
        else:
            why = ""
            if inj["type"] == "decide" and "choice" in rec:
                why = " " + fill(inj["opts"][rec["choice"]]["why"], v)
            improve.append(f"- **{inj['phase']}** - better: *{_best_text(s, inj)}*.{why}")
    lines += ["", "## What went well", ""] + (good or ["- (nothing rated best this time)"])
    lines += ["", "## What to improve", ""] + (improve or ["- Nothing - every decision was the best option."])
    lines += ["", "## Key lesson", "", fill(sc["debrief"], v), ""]
    return "\n".join(lines)


def finish(forced=False):
    d = _load()
    s = d.get("session")
    if not s:
        raise ModeError("No exercise running.")
    sm = summary(s)
    if s["kind"] == "story" and not sm["complete"] and not forced:
        raise ModeError(f"{sm['all'] - sm['done']} inject(s) still to handle.")
    res = {"kind": s["kind"], "title": s["title"], **sm, "metrics": [{"name": n, "v": s["metrics"][k]} for k, n, _d in SC.METRICS],
           "debrief": fill(SC.SCENARIOS[s["scen"]]["debrief"], s["vars"])}
    grade = None
    if s["kind"] == "story":
        mid = s["ref"]
        prev = d["story"]["done"].get(mid)
        first = prev is None
        stars = _stars(sm["pct"])
        if sm["complete"] and (first or sm["pct"] > prev.get("pct", 0)):
            d["story"]["done"][mid] = {"pct": sm["pct"], "stars": stars, "t": time.time()}
        gain = sm["pct"] * 3 if first and sm["complete"] else sm["pct"] // 4
        idx = STORY.index(STORY_BY[mid])
        res.update(stars=stars, first=first, next=STORY[idx + 1]["id"] if idx + 1 < len(STORY) and sm["complete"] else None)
    elif s["kind"] == "free":
        f = d["free"]
        f["runs"] += 1
        f["answered"] += sm["all"]
        f["correct"] += sum(1 for x in s["answers"].values() if x.get("g") == 2)
        delta = round((sm["pct"] / 100 - 0.65) * 20)
        f["rating"] = max(1, min(100, f["rating"] + delta))
        gain = sm["earned"] // 2
        res.update(rating=f["rating"], delta=delta, level=_lvl(f["rating"]))
    else:
        tier = int(s["ref"])
        grade = _letter(sm["pct"])
        best = d["chal"]["best"].get(str(tier))
        if not best or sm["pct"] > best["pct"]:
            d["chal"]["best"][str(tier)] = {"pct": sm["pct"], "grade": grade}
        if grade in ("A", "B") and tier == d["chal"]["unlocked"] and tier < len(TIERS):
            d["chal"]["unlocked"] = tier + 1
            res["unlocked"] = tier + 1
        gain = sm["earned"]
        res.update(grade=grade, tier=tier, forced=forced)
    d["xp"] += gain
    d["stats"]["exercises"] += 1
    res["xp"] = gain
    report = aar(s, sm, grade)
    d["aars"] = (d["aars"] + [{"title": s["title"], "t": time.time(), "pct": sm["pct"], "grade": grade or "", "md": report}])[-20:]
    res["aar"] = report
    res["aar_i"] = len(d["aars"]) - 1
    d["session"] = None
    return res


# Keep each story run for "Review last run" (core/review.py) - wraps the finish above without changing it.
_finish_raw = finish


def finish(forced=False):
    import copy
    from core import review
    s = copy.deepcopy(_load().get("session"))
    r = _finish_raw(forced)
    if s and s.get("kind") == "story":
        review.save("ir", s["ref"], r, s)
    return r


def start(body):
    d = _load()
    cur = d.get("session")
    if cur and cur["kind"] == "challenge" and not body.get("force"):
        raise ModeError("A challenge is running - finish it first.")
    kind = str(body.get("kind"))
    if kind == "story":
        mid = str(body.get("id"))
        if mid not in STORY_BY:
            raise ModeError("Unknown exercise.")
        h = hub()
        stt = next((m["status"] for m in h["missions"] if m["id"] == mid), "locked")
        if stt == "locked":
            raise ModeError("Finish the earlier exercises first.")
        k = STORY_BY[mid]["scen"]
        s = new_session("story", mid, k, f"Exercise {mid}: {SC.SCENARIOS[k]['title']}")
    elif kind == "free":
        r = d["free"]["rating"]
        pool = [k for k in SC.ORDER if k != "orientation" and SC.SCENARIOS[k]["level"] <= (1 if r < 25 else 2 if r < 55 else 3)]
        k = random.choice(pool)
        s = new_session("free", "free", k, f"Free Roam: {SC.SCENARIOS[k]['title']}")
    elif kind == "challenge":
        tier = int(body.get("tier", 1))
        if not 1 <= tier <= d["chal"]["unlocked"]:
            raise ModeError("That tier is locked - get a B or better on the one before it.")
        name, pool, minutes, per, hints = TIERS[tier - 1]
        k = random.choice(pool)
        s = new_session("challenge", str(tier), k, f"Challenge {tier}: {name}", minutes=minutes, per_inject=per, hints=hints)
    else:
        raise ModeError("Unknown kind.")
    d["session"] = s
    return view()


# ============================================================================== dispatcher
READONLY = {"hub", "view", "learn", "learn_catalog", "drill_items", "aar_get"}


def api(action, body):
    with _lock:
        _load()
        _count_time()
        r = _api(action, body or {})
        if action not in READONLY:
            _save()
        return r


def _api(action, body):
    d = _load()
    if action == "shutdown":
        return {"ok": True}
    if action == "hub":
        return hub()
    if action == "view":
        return view()
    if action == "start":
        return start(body)
    if action == "act":
        return act(body)
    if action == "hint":
        return hint(body)
    if action == "seen_day":
        return seen_day()
    if action == "finish":
        return finish()
    if action == "leave":
        s = d.get("session")
        res = finish(forced=True) if s and s["kind"] == "challenge" else None
        d["session"] = None
        return {"ok": True, "result": res}
    if action == "aar_get":
        i = int(body.get("i", -1))
        if not 0 <= i < len(d["aars"]):
            raise ModeError("No such report.")
        return d["aars"][i]
    if action == "learn_catalog":
        return {"course": [{"id": k, "title": LN.LESSONS[k][0]} for k in LN.COURSE]}
    if action == "learn":
        k = str(body.get("id"))
        if k not in LN.LESSONS:
            raise ModeError("Unknown lesson.")
        return {"id": k, "title": LN.LESSONS[k][0], "body": LN.LESSONS[k][1].strip()}
    if action == "drill_items":
        k = str(body.get("kind"))
        if k not in LN.DRILLS:
            raise ModeError("Unknown drill.")
        return {"kind": k, "title": LN.DRILLS[k][0], "items": LN.drill_items(k)}
    if action == "drill_done":
        k = str(body.get("kind"))
        if k not in LN.DRILLS:
            raise ModeError("Unknown drill.")
        total = max(1, int(body.get("total", 1)))
        right = max(0, min(int(body.get("right", 0)), total))
        d["drills"] = (d["drills"] + [{"kind": k, "title": LN.DRILLS[k][0], "right": right, "total": total, "t": time.time()}])[-30:]
        d["xp"] += right * 2
        return {"xp": right * 2}
    raise ModeError("Unknown action.")


def stats():
    with _lock:
        d = _load()
        st = d["stats"]
        n = st["injects"] + st["checks"]
        ok = st["best"] + st["checks_ok"]
        return {"xp": d["xp"], "rank": rank(d["xp"])["name"], "minutes": round(d["minutes"]), "completed": len(d["story"]["done"]),
                "completed_label": "story exercises", "total_missions": len(STORY), "graded": n, "accuracy": round(100 * ok / n, 1) if n else 0,
                "extra": {"Exercises finished": st["exercises"], "Decisions made": st["injects"], "Best-practice decisions": st["best"],
                          "Harmful decisions": st["harmful"], "Consultant tips used": st["hints"], "Decisions timed out": st["timeouts"],
                          "Free Roam level": d["free"]["rating"], "Challenge tier unlocked": f"{d['chal']['unlocked']} / {len(TIERS)}"}}


def persona():
    return """You are Marcus Bell, a veteran incident responder at Ironbark Response, the DFIR firm Kestrel Logistics (a fictional Gulf Coast trucking and
warehousing company) keeps on retainer. You are coaching Kestrel's new Incident Response lead through tabletop exercises. You know the NIST SP 800-61 lifecycle
(Preparation; Detection & Analysis; Containment, Eradication & Recovery; Post-Incident Activity) and its Rev. 3 mapping to the CSF 2.0 Functions, order of
volatility, chain of custody, legal holds, containment strategies, credential rotation (including krbtgt), restoring from clean backups, RTO/RPO, stakeholder
communication, breach notification (Legal decides), ransomware and extortion considerations (OFAC sanctions, insurer involvement, law enforcement), and
lessons learned. You are calm, practical and plain-spoken. When a decision is open, help them reason about trade-offs (evidence vs speed vs business impact)
and who should own the decision - don't just name the best option. Never present legal advice as definitive; say Legal counsel decides."""


def _coach_key(s, inj):
    v = s["vars"]
    lines = [f"Think about: {fill(inj['hint'], v)}"] if inj.get("hint") else []
    if inj["type"] == "decide":
        best = max(inj["opts"], key=lambda o: o.get("g", 0))
        lines.append(K.qa("Best decision", fill(best["t"], v) + (f" (why: {fill(best['why'], v)})" if best.get("why") else "")))
    elif inj["type"] == "ask":
        lines.append(K.qa("Answer", fill(inj["answer"], v)))
    elif inj["type"] == "order":
        lines.append(K.qa("Correct order", " -> ".join(fill(x, v) for x in inj["items"]).replace(" -> ", " then ")))
    elif inj["type"] == "match":
        lines += [K.qa(fill(a, v), fill(b, v)) for a, b in inj["rows"]]
    return K.block(lines)


def mentor_context(ctx):
    with _lock:
        d = _load()
        s = d.get("session")
        if not s:
            return "No exercise running (home page, lessons or drills)."
        sc = SC.SCENARIOS[s["scen"]]
        di, inj = _cur(s)
        parts = [f"Exercise: {s['title']} ({s['kind']}). {fill(sc['blurb'], s['vars'])}",
                 "Metrics: " + ", ".join(f"{n} {s['metrics'][k]}" for k, n, _d in SC.METRICS),
                 "Systems: " + ", ".join(f"{h}={st}" for h, st in s["hosts"].items())]
        if s["log"]:
            parts.append("Decisions so far: " + " | ".join(f"{e['day']} {e['at']}: {e['text'][:80]}" for e in s["log"][-6:]))
        if inj:
            p = _pub_inject(s, inj)
            parts.append(f"CURRENT INJECT ({sc['days'][di]['label']} {inj['at']}, from {p['who']}, phase {inj['phase']}): {p['text']} {' '.join(p['extra'])}")
            if p.get("options"):
                parts.append("Options shown: " + " / ".join(p["options"]))
            if p.get("choices") and inj["type"] == "ask":
                parts.append("Choices shown: " + " / ".join(p["choices"]))
            parts.append("This inject is still open - coach the reasoning, don't name the answer outright.")
            if s["kind"] != "challenge":
                parts.append(_coach_key(s, inj))
        if ctx.get("screen"):
            parts.append(f"Screen: {str(ctx['screen'])[:40]}")
        return "\n".join(parts)


def selftest():
    from . import solve
    return solve.run()
