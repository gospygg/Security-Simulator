"""Help Desk mode: work Harbor Point Health's IT Service Desk - Level 1, then Level 2.

Every ticket runs against its own simulated company (directory, Microsoft 365, PCs, servers) with one problem planted in it.
Tools: Tickets (queue + caller + resolution form), Directory (AD), Microsoft 365, Remote Support (a live Windows PC), Admin
(devices, security, and L2-only DNS/DHCP/servers), Knowledge Base.

Sessions: story (missions) · free (endless, adaptive) · challenge (timed shifts with SLAs, no hints) · practice (sandbox, nothing broken).
"""
import json
import os
import random
import threading
import time

from core import coachkey as K, store
from . import world as W, endpoint as E, admin as A, desk as D, scenarios as SC, kb as KB, learn, story

META = {"id": "helpdesk", "name": "Help Desk", "icon": "🎧"}
_lock = threading.RLock()
_data = None
WORLDS = {}

RANKS = [(0, "Service Desk Trainee"), (300, "Service Desk Analyst I"), (1000, "Service Desk Analyst II"), (2500, "Senior Service Desk Analyst"),
         (4500, "Desktop Support Technician (L2)"), (7500, "Senior L2 Technician"), (12000, "Service Desk Team Lead")]
LEVEL_NAMES = ["", "Warm-up", "Basics", "Getting going", "Comfortable", "Solid", "Capable", "Strong", "Advanced", "Expert", "Master"]
TIERS = [  # name, minutes, tickets, max level
    ("Quiet morning", 12, 2, 2), ("Steady", 16, 3, 3), ("Busy", 20, 3, 4), ("Monday", 24, 4, 5), ("Short-staffed", 26, 4, 6),
    ("L2 on call", 30, 4, 8), ("Storm", 34, 5, 8), ("Major incident day", 40, 6, 10)]
SLA_MIN = {1: 4, 2: 7, 3: 10, 4: 14}       # game minutes to resolve, per priority, inside a Challenge


class ModeError(Exception):
    pass


# ============================================================================== save
def _wpath():
    return os.path.join(store.mode_dir("helpdesk"), "worlds.json")


def _load():
    global _data
    if _data is None:
        d = store.load("helpdesk")
        d.setdefault("xp", 0)
        d.setdefault("minutes", 0.0)
        d.setdefault("story", {"done": {}})
        d.setdefault("free", {"rating": 1.0, "solved": 0, "attempted": 0, "streak": 0, "best_streak": 0, "recent": []})
        d.setdefault("challenge", {"unlocked": 1, "best": {}, "runs": []})
        d.setdefault("stats", {"tickets": 0, "score_sum": 0, "verified": 0, "verify_needed": 0, "sec_flags": 0, "escalations": 0, "escalations_right": 0,
                               "commands": 0, "kb_reads": 0, "quizzes": 0, "quiz_right": 0, "sla_met": 0, "sla_total": 0, "cats": {}, "drills": 0, "drills_right": 0})
        d.setdefault("session", None)
        d.setdefault("last_seen", time.time())
        _data = d
        try:
            with open(_wpath(), encoding="utf-8") as f:
                WORLDS.update(json.load(f))
        except (OSError, ValueError):
            pass
        if d["session"]:
            need = {t["id"] for t in d["session"]["tickets"]} | ({"sandbox"} if d["session"]["kind"] == "practice" else set())
            if not need <= set(WORLDS):
                d["session"] = None          # worlds lost - drop the session rather than run without them
    return _data


_W = {"dirty": False, "last": 0.0}


def _save(worlds=False):
    """progress.json on every change (small); the big world snapshots only when asked or every ~10 s (see tick)."""
    store.save("helpdesk", _data)
    _W["dirty"] = True
    if worlds or time.time() - _W["last"] > 10:
        _save_worlds()


def _save_worlds():
    _W["dirty"], _W["last"] = False, time.time()
    s = _data.get("session") if _data else None
    keep = ({t["id"] for t in s["tickets"]} | {"sandbox"}) if s else set()
    for k in list(WORLDS):
        if k not in keep:
            del WORLDS[k]
    p = _wpath()
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(WORLDS, f)
    os.replace(tmp, p)


def _count_time():
    d = _load()
    now = time.time()
    gap = now - d.get("last_seen", now)
    if 0 < gap < 120:
        d["minutes"] += gap / 60
    d["last_seen"] = now


def _xp(n):
    n = max(0, int(n))
    _load()["xp"] += n
    return n


def rank(xp):
    cur, nxt = RANKS[0][1], None
    for lim, name in RANKS:
        if xp >= lim:
            cur = name
        elif nxt is None:
            nxt = lim
    return {"name": cur, "next": nxt}


def _sess():
    s = _load()["session"]
    if not s:
        raise ModeError("Nothing is running. Start a mission, Free Roam, a Challenge shift or the Practice sandbox on Help Desk Home.")
    return s


def _ticket(tid=None):
    s = _sess()
    tid = tid or s.get("active")
    for t in s["tickets"]:
        if t["id"] == tid:
            return t
    return None


def _world():
    s = _sess()
    if s["kind"] == "practice":
        return WORLDS["sandbox"]
    t = _ticket()
    if not t:
        raise ModeError("Open a ticket first (Tickets ▸ the queue).")
    return WORLDS[t["id"]]


def _role():
    s = _load()["session"]
    if not s:
        return "L1"
    if s["kind"] == "free":
        t = _ticket()
        return SC.BY_ID[t["sid"]]["tier"] if t else "L1"
    return s.get("role", "L1")


def _add_ticket(s, sid, params=None, k=0, role=None):
    rng = random.Random(s["seed"] * 31 + k * 977 + len(s["tickets"]))
    w = W.build(s["seed"])
    t = D.new_ticket(w, sid, rng, params, role or s.get("role", "L1"), n=10000 + (s["seed"] + k * 37 + len(s["tickets"]) * 13) % 89999)
    t["hints"] = 0
    if any(x["id"] == t["id"] for x in s["tickets"]):
        t["id"] += f"-{len(s['tickets'])}"
    WORLDS[t["id"]] = w
    s["tickets"].append(t)
    if not s.get("active"):
        s["active"] = t["id"]
    return t


# ============================================================================== sessions
def _begin(s):
    d = _load()
    d["session"] = s
    _save(worlds=True)
    return session_view()


def _unlocked(mid):
    done = _load()["story"]["done"]
    ids = [m["id"] for m in story.MISSIONS]
    i = ids.index(mid)
    return i == 0 or ids[i - 1] in done or mid in done


def story_start(mid):
    m = story.BY_ID.get(mid)
    if not m:
        raise ModeError("Unknown mission.")
    if not _unlocked(mid):
        raise ModeError("Finish the earlier missions first.")
    s = {"kind": "story", "ref": mid, "title": f"Mission {mid}: {m['title']}", "role": m["role"], "tickets": [], "quizzes": [], "active": None,
         "remote": None, "t0": time.time(), "seed": m["seed"]}
    rng = random.Random(m["seed"])
    for k, o in enumerate(m["objectives"]):
        if o["type"] == "ticket":
            _add_ticket(s, o["sid"], o["params"], k)
        else:
            opts = list(o["options"])
            rng.shuffle(opts)
            s["quizzes"].append({"i": len(s["quizzes"]), "text": o["text"], "options": opts, "answer": o["answer"], "explain": o["explain"], "done": False, "wrong": 0})
    return _begin(s)


def _score_of(s):
    parts = [t["result"]["score"] for t in s["tickets"] if t["result"]] + [max(25, 100 - 25 * q["wrong"]) for q in s["quizzes"] if q["done"]]
    return round(sum(parts) / len(parts)) if parts else 0


def story_finish():
    d = _load()
    s = _sess()
    if s["kind"] != "story":
        raise ModeError("No mission running.")
    left = [t for t in s["tickets"] if not t["result"]] + [q for q in s["quizzes"] if not q["done"]]
    if left:
        raise ModeError(f"{len(left)} objective(s) still open.")
    mid = s["ref"]
    score = _score_of(s)
    stars = 3 if score >= 90 else 2 if score >= 70 else 1
    first = mid not in d["story"]["done"]
    prev = d["story"]["done"].get(mid)
    if not prev or score > prev["score"]:
        d["story"]["done"][mid] = {"score": score, "stars": stars, "t": time.time()}
    xp = _xp(score * 2 if first else score // 4)
    ids = [m["id"] for m in story.MISSIONS]
    i = ids.index(mid)
    m = story.BY_ID[mid]
    d["session"] = None
    _save(worlds=True)
    return {"score": score, "stars": stars, "xp": xp, "first": first, "debrief": m["debrief"], "title": m["title"], "who": story.PEOPLE[m["who"]],
            "next": ids[i + 1] if i + 1 < len(ids) else None, "chapter_done": i + 1 == len(ids) or story.MISSIONS[i + 1]["chapter"] != m["chapter"]}


# Keep this run for "Review last run" (core/review.py) - wraps the finish above without changing it.
_story_finish_raw = story_finish


def story_finish():
    import copy
    from core import review
    s = copy.deepcopy(_sess())
    r = _story_finish_raw()
    review.save("helpdesk", s["ref"], r, s)
    return r


# ---------------------------------------------------------------- Free Roam
def _free_pick(d):
    r = d["free"]["rating"]
    recent = d["free"]["recent"][-6:]
    pool = [x for x in SC.SCENARIOS if x["level"] <= r + 1.2 and x["level"] >= min(r - 3, 4) and (x["tier"] == "L1" or r >= 5.5)]
    pool = [x for x in pool if x["id"] not in recent] or pool or SC.SCENARIOS[:5]
    sc = random.choice(pool)
    d["free"]["recent"] = (d["free"]["recent"] + [sc["id"]])[-10:]
    params = {}
    if sc["id"] == "phishing":
        params["clicked"] = random.random() < 0.6
    return sc["id"], params


def free_start():
    d = _load()
    s = {"kind": "free", "ref": "free", "title": "Free Roam", "role": "L1", "tickets": [], "quizzes": [], "active": None, "remote": None, "t0": time.time(),
         "seed": random.randrange(10 ** 6)}
    sid, params = _free_pick(d)
    t = _add_ticket(s, sid, params, role=SC.BY_ID[sid]["tier"])
    s["role"] = SC.BY_ID[sid]["tier"]
    return _begin(s)


def free_next():
    d = _load()
    s = _sess()
    if s["kind"] != "free":
        raise ModeError("Free Roam isn't running.")
    cur = _ticket()
    if cur and not cur["result"]:
        d["free"]["attempted"] += 1
        d["free"]["streak"] = 0
        d["free"]["rating"] = round(max(1.0, d["free"]["rating"] - 0.15), 2)
    s["seed"] = random.randrange(10 ** 6)
    sid, params = _free_pick(d)
    s["tickets"] = [t for t in s["tickets"] if t["result"]][-6:]
    s["active"] = None
    s["remote"] = None
    t = _add_ticket(s, sid, params, role=SC.BY_ID[sid]["tier"])
    s["active"] = t["id"]
    s["role"] = SC.BY_ID[sid]["tier"]
    _save(worlds=True)
    return session_view()


def _free_rate(t):
    f = _load()["free"]
    sc = t["result"]["score"]
    f["solved"] += 1 if sc >= 50 else 0
    f["attempted"] += 1
    f["streak"] = f["streak"] + 1 if sc >= 70 else 0
    f["best_streak"] = max(f["best_streak"], f["streak"])
    delta = 0.45 if sc >= 90 else 0.25 if sc >= 75 else 0.0 if sc >= 55 else -0.25
    f["rating"] = round(max(1.0, min(10.0, f["rating"] + delta)), 2)
    t["result"]["rating_change"] = delta
    t["result"]["xp"] = _xp(sc * max(1, round(f["rating"])) / 10)


# ---------------------------------------------------------------- Challenge (timed shift with SLAs)
def challenge_start(tier):
    d = _load()
    tier = int(tier)
    if not 1 <= tier <= d["challenge"]["unlocked"]:
        raise ModeError("That shift is locked - get a B or better on the one before it.")
    name, mins, n, maxlvl = TIERS[tier - 1]
    s = {"kind": "challenge", "ref": f"tier{tier}", "title": f"Shift - {name}", "tier": tier, "role": "L2" if tier >= 6 else "L1", "tickets": [], "quizzes": [],
         "active": None, "remote": None, "t0": time.time(), "ends": time.time() + mins * 60, "seed": random.randrange(10 ** 6)}
    pool = [x for x in SC.SCENARIOS if x["level"] <= maxlvl and (x["tier"] == "L1" or tier >= 6)]
    picks = random.sample(pool, min(n, len(pool)))
    for k, sc in enumerate(picks):
        t = _add_ticket(s, sc["id"], {"clicked": random.random() < .6} if sc["id"] == "phishing" else {}, k)
        t["opened"] = time.time() + k * 20
        t["due"] = t["opened"] + SLA_MIN[D.PRIORITY[(sc["impact"], sc["urgency"])]] * 60
    s["active"] = None
    return _begin(s)


def challenge_finish():
    d = _load()
    s = _sess()
    if s["kind"] != "challenge":
        raise ModeError("No shift running.")
    rows = []
    for t in s["tickets"]:
        sc = SC.BY_ID[t["sid"]]
        score = t["result"]["score"] if t["result"] else 0
        met = bool(t["result"]) and t.get("closed", 1e18) <= t["due"]
        rows.append({"id": t["id"], "title": sc["title"], "priority": D.PRIORITY[(sc["impact"], sc["urgency"])], "score": score, "sla": met, "done": bool(t["result"])})
        if t["result"]:
            d["stats"]["sla_total"] += 1
            d["stats"]["sla_met"] += met
    avg = round(sum(r["score"] for r in rows) / len(rows)) if rows else 0
    sla = round(100 * sum(r["sla"] for r in rows) / len(rows)) if rows else 0
    score = round(0.8 * avg + 0.2 * sla)
    grade = "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 65 else "D" if score >= 50 else "F"
    ch = d["challenge"]
    tier = s["tier"]
    if grade in ("A", "B") and ch["unlocked"] == tier and tier < len(TIERS):
        ch["unlocked"] = tier + 1
    prev = ch["best"].get(str(tier))
    if not prev or score > prev["score"]:
        ch["best"][str(tier)] = {"score": score, "grade": grade}
    ch["runs"] = (ch["runs"] + [{"t": time.time(), "tier": tier, "score": score, "grade": grade}])[-60:]
    xp = _xp(score * tier // 2)
    d["session"] = None
    _save(worlds=True)
    return {"tier": tier, "tier_name": TIERS[tier - 1][0], "score": score, "grade": grade, "avg": avg, "sla": sla, "rows": rows, "unlocked": ch["unlocked"], "xp": xp}


def practice_start():
    WORLDS["sandbox"] = W.build(random.randrange(10 ** 6))
    return _begin({"kind": "practice", "ref": "sandbox", "title": "Practice sandbox", "role": "L2", "tickets": [], "quizzes": [], "active": None, "remote": None,
                   "t0": time.time(), "seed": 0})


def leave():
    d = _load()
    s = d["session"]
    if s and s["kind"] == "challenge":
        return {"result": challenge_finish()}
    d["session"] = None
    _save(worlds=True)
    return {"ok": True}


# ============================================================================== tickets
def ticket_submit(body):
    s = _sess()
    t = _ticket(body.get("id"))
    if not t:
        raise ModeError("No such ticket.")
    if t["result"]:
        raise ModeError("Already resolved.")
    form = body.get("form") or {}
    for k in ("category", "type", "impact", "urgency", "action", "code", "cause"):
        if not form.get(k):
            raise ModeError("Fill in every field of the resolution form (category, type, impact, urgency, action, code, root cause).")
    if form.get("action") == "escalate" and not form.get("group"):
        raise ModeError("Pick the team you're escalating to.")
    w = WORLDS[t["id"]]
    r = D.grade(w, t, form)
    if t.get("hints"):
        pen = min(15, 3 * t["hints"])
        r["rows"].append({"part": "Hints used", "pts": -pen, "max": 0, "note": f"{t['hints']} hint(s) × 3"})
        r["score"] = max(0, r["score"] - pen)
    d = _load()
    st = d["stats"]
    sc = SC.BY_ID[t["sid"]]
    st["tickets"] += 1
    st["score_sum"] += r["score"]
    st["cats"][sc["cat"]] = st["cats"].get(sc["cat"], 0) + 1
    if t["needs_verify"] and not sc["impostor"]:
        st["verify_needed"] += 1
        st["verified"] += bool(t["verify"]["passed"])
    st["sec_flags"] += sum(1 for a in w["audit"][t["audit_from"]:] if a.get("flag"))
    if form.get("action") == "escalate":
        st["escalations"] += 1
        st["escalations_right"] += form.get("group") == sc["escalate"]
    if s["kind"] == "free":
        _free_rate(t)
    if s["remote"] and s["remote"].get("ticket") == t["id"]:
        s["remote"] = None
    _save(worlds=True)
    out = {"result": r, "ticket": D.public(w, t)}
    out.update(_progress(s))
    return out


def _progress(s):
    if s["kind"] == "story":
        return {"mission_complete": all(t["result"] for t in s["tickets"]) and all(q["done"] for q in s["quizzes"])}
    if s["kind"] == "challenge":
        return {"shift_complete": all(t["result"] for t in s["tickets"])}
    return {}


def quiz_answer(i, ans):
    s = _sess()
    q = s["quizzes"][int(i)]
    if q["done"]:
        raise ModeError("Already answered.")
    ok = str(ans) == q["answer"]
    st = _load()["stats"]
    if ok:
        q["done"] = True
        st["quizzes"] += 1
        st["quiz_right"] += q["wrong"] == 0
    else:
        q["wrong"] += 1
        if q["wrong"] >= 3:
            q["done"] = True
            st["quizzes"] += 1
    _save()
    out = {"correct": ok, "explain": q["explain"] if ok or q["wrong"] >= 2 else None, "answer": q["answer"] if q["wrong"] >= 2 else None, "done": q["done"]}
    out.update(_progress(s))
    return out


def ticket_hint(tid):
    s = _sess()
    if s["kind"] == "challenge":
        raise ModeError("No hints during a shift. Learn ▸ Ticket guides has every walkthrough for afterwards.")
    t = _ticket(tid)
    sc = SC.BY_ID[t["sid"]]
    if t["hints"] >= len(sc["guide"]):
        raise ModeError("That's the whole guide - ask the mentor if you're still stuck.")
    t["hints"] += 1
    _save()
    return {"hints": [D.fmt(t, g) for g in sc["guide"][:t["hints"]]], "total": len(sc["guide"])}


# ============================================================================== remote support
def remote_connect(name, force=False):
    s = _sess()
    w = _world()
    c = w["computers"].get(name)
    if not c:
        raise ModeError("No such computer.")
    t = _ticket()
    if s["kind"] != "practice":
        if not t:
            raise ModeError("Open a ticket first.")
        sc = SC.BY_ID[t["sid"]]
        if not sc["remote"]:
            raise ModeError({"vishing_exec": "There's no PC to connect to for this call - it's about an account.", "bitlocker": "The laptop is sitting at the BitLocker recovery screen - Windows isn't running, so Remote Support can't connect.",
                             "lost_laptop": "The laptop was stolen - use Admin ▸ Devices instead.", "phishing": "The problem is the account, not the PC - use Directory and Microsoft 365.",
                             "bec": "This is a mailbox/account problem - use Microsoft 365.", "new_hire": "This is account setup - use Directory and Microsoft 365.",
                             "termination": "Offboarding is done in Directory and Microsoft 365."}.get(t["sid"], "Remote Support isn't needed for this ticket."))
        if name != t["ctx"].get("computer"):
            raise ModeError(f"{name} isn't part of this ticket. Remote Support only connects to the caller's PC ({t['ctx'].get('computer')}), with their permission.")
        if not t["consent"] and not force:
            return {"need_consent": True}
        if not t["consent"]:
            W.audit(w, "remote_no_consent", name, flag="Connected to the user's PC without asking permission")
    if c["isolated"]:
        raise ModeError("Harbor EDR has isolated this PC - only Security's live-response tools can reach it. (That's what you want.)")
    st = E.net(w, c)["state"]
    s["remote"] = {"computer": name, "guided": st not in ("ok", "guest"), "ticket": t["id"] if t else None}
    W.audit(w, "remote_connect", name)
    _save()
    return remote_view()


def _rc():
    s = _sess()
    r = s.get("remote")
    if not r:
        raise ModeError("Not connected - Remote Support ▸ Connect.")
    if r.get("ticket") and r["ticket"] != s.get("active"):
        raise ModeError("That session belongs to another ticket - reconnect from this ticket.")
    w = _world()
    return s, r, w, w["computers"][r["computer"]]


def remote_view():
    s, r, w, c = _rc()
    st = E.net(w, c)["state"]
    r["guided"] = st not in ("ok", "guest")
    return {"remote": r, "pc": E.view(w, c)}


def remote_cmd(line):
    s, r, w, c = _rc()
    out = E.run(w, c, str(line)[:500])
    _load()["stats"]["commands"] += 1
    if c["isolated"]:
        s["remote"] = None
        out += "\n\n[Remote session ended - the PC is isolated.]"
    _save()
    return {"out": out, "remote": s["remote"], "guided": bool(s["remote"]) and E.net(w, c)["state"] not in ("ok", "guest")}


def remote_act(action, args):
    s, r, w, c = _rc()
    if action in ("downloads_clear",):
        t = _ticket()
        args = dict(args or {}, confirmed=bool(t and t["flags"].get("downloads_ok")) or s["kind"] == "practice")
    res = E.act(w, c, action, args or {})
    if c["isolated"]:
        s["remote"] = None
        res["msg"] += "\n[Remote session ended - the PC is isolated.]"
    _save()
    out = {"res": res}
    if s["remote"]:
        out.update(remote_view())
    return out


# ============================================================================== views
def session_view():
    d = _load()
    s = d["session"]
    if not s:
        return {"session": None}
    out = {"session": {"kind": s["kind"], "ref": s["ref"], "title": s["title"], "role": _role(), "active": s.get("active"), "remote": s.get("remote")}}
    out["tickets"] = [D.public(WORLDS[t["id"]], t, full=False) | {"due": t.get("due"), "priority_true": None} for t in s["tickets"]]
    out["quizzes"] = [{"i": q["i"], "text": q["text"], "options": q["options"], "done": q["done"], "wrong": q["wrong"],
                       "explain": q["explain"] if q["done"] else None, "answer": q["answer"] if q["done"] or q["wrong"] >= 2 else None} for q in s["quizzes"]]
    if s["kind"] == "story":
        m = story.BY_ID[s["ref"]]
        out["mission"] = {"id": m["id"], "chapter": m["chapter"], "title": m["title"], "who": story.PEOPLE[m["who"]], "brief": m["brief"],
                          "learn": [{"id": a, "title": learn.BY_ID[a]["title"]} for a in m["learn"] if a in learn.BY_ID], **_progress(s)}
    elif s["kind"] == "free":
        f = d["free"]
        out["free"] = {"rating": f["rating"], "level": LEVEL_NAMES[max(1, min(10, round(f["rating"])))], "streak": f["streak"], "solved": f["solved"]}
    elif s["kind"] == "challenge":
        out["challenge"] = {"tier": s["tier"], "tier_name": TIERS[s["tier"] - 1][0], "remaining": max(0, round(s["ends"] - time.time())), **_progress(s)}
    return out


def ticket_view(tid=None):
    s = _sess()
    t = _ticket(tid)
    if not t:
        raise ModeError("No such ticket.")
    s["active"] = t["id"]
    if t["state"] == "New" and s["kind"] != "practice":
        pass
    out = D.public(WORLDS[t["id"]], t)
    out["hints"] = [D.fmt(t, g) for g in SC.BY_ID[t["sid"]]["guide"][:t.get("hints", 0)]]
    out["hint_total"] = len(SC.BY_ID[t["sid"]]["guide"])
    out["due"] = t.get("due")
    out["role"] = _role()
    out["options"] = {"categories": SC.CATEGORIES, "teams": SC.TEAMS, "codes": SC.CODES}
    return out


def hub():
    d = _load()
    done = d["story"]["done"]
    chapters = []
    for n, title, blurb in story.CHAPTERS:
        ms = []
        for m in story.MISSIONS:
            if m["chapter"] == n:
                st = done.get(m["id"])
                ms.append({"id": m["id"], "title": m["title"], "status": "done" if st else ("open" if _unlocked(m["id"]) else "locked"), "stars": st["stars"] if st else 0,
                           "role": m["role"]})
        chapters.append({"n": n, "title": title, "blurb": blurb, "missions": ms, "complete": all(x["status"] == "done" for x in ms)})
    f = d["free"]
    s = d["session"]
    return {"xp": d["xp"], "rank": rank(d["xp"]), "chapters": chapters,
            "free": {"rating": f["rating"], "level": LEVEL_NAMES[max(1, min(10, round(f["rating"])))], "solved": f["solved"], "best_streak": f["best_streak"]},
            "challenge": {"unlocked": d["challenge"]["unlocked"], "best": d["challenge"]["best"],
                          "tiers": [{"n": i + 1, "name": t[0], "minutes": t[1], "tickets": t[2], "maxlvl": t[3]} for i, t in enumerate(TIERS)]},
            "session": {"kind": s["kind"], "title": s["title"]} if s else None, "stats": d["stats"]}


def tick():
    _count_time()
    d = _load()
    s = d["session"]
    out = {}
    if s and s["kind"] == "challenge":
        left = s["ends"] - time.time()
        out["remaining"] = max(0, round(left))
        out["sla"] = {t["id"]: round(t["due"] - time.time()) for t in s["tickets"] if not t["result"]}
        if left <= 0:
            out["challenge_over"] = challenge_finish()
    store.save("helpdesk", d)
    if _W["dirty"] and time.time() - _W["last"] > 8:
        _save_worlds()
    return out


# ============================================================================== API
def api(action, body):
    with _lock:
        try:
            return _api(action, body)
        except (A.AdminError, D.DeskError, E.EndpointError, ValueError) as e:
            raise ModeError(str(e))
        except KeyError as e:
            raise ModeError(f"Not found: {e}")


def _api(action, body):
    if action == "hub":
        _count_time()
        return hub()
    if action == "session":
        return session_view()
    if action == "tick":
        return tick()
    if action == "leave":
        return leave()
    if action == "story_start":
        return story_start(str(body.get("id")))
    if action == "story_finish":
        return story_finish()
    if action == "free_start":
        return free_start()
    if action == "free_next":
        return free_next()
    if action == "challenge_start":
        return challenge_start(body.get("tier", 1))
    if action == "challenge_finish":
        return {"result": challenge_finish()}
    if action == "practice_start":
        return practice_start()
    # ---- tickets
    if action == "ticket":
        v = ticket_view(body.get("id"))
        _save()
        return v
    if action == "talk":
        t = _ticket(body.get("id"))
        D.talk(WORLDS[t["id"]], t, str(body.get("key")))
        _save()
        return ticket_view(t["id"])
    if action == "verify":
        t = _ticket(body.get("id"))
        D.verify(WORLDS[t["id"]], t, str(body.get("method")))
        _save()
        return ticket_view(t["id"])
    if action == "notes":
        t = _ticket(body.get("id"))
        t["worknotes"] = str(body.get("text", ""))[:8000]
        _save()
        return {"ok": True}
    if action == "submit":
        return ticket_submit(body)
    if action == "hint":
        return ticket_hint(body.get("id"))
    if action == "quiz":
        return quiz_answer(body.get("i", 0), body.get("answer"))
    # ---- directory / admin
    if action == "dir":
        out = A.directory(_world(), str(body.get("q", "")))
        out["role"] = _role()
        return out
    if action == "dir_user":
        return A.user_view(_world(), str(body.get("sam")))
    if action == "dir_computer":
        return A.computer_view(_world(), str(body.get("name")))
    if action == "admin":
        w = _world()
        t = _ticket() if _sess()["kind"] != "practice" else None
        act = str(body.get("act"))
        r = A.do(w, t, _role(), act, body.get("args") or {})
        if act == "bitlocker_key" and t and (body.get("args") or {}).get("computer") == t["ctx"].get("computer"):
            t["key_seen"] = True
        _save()
        return r
    if action == "infra":
        return A.infra_view(_world(), _role())
    # ---- remote support
    if action == "remote_connect":
        return remote_connect(str(body.get("computer")), bool(body.get("force")))
    if action == "remote_view":
        return remote_view()
    if action == "remote_cmd":
        return remote_cmd(body.get("line", ""))
    if action == "remote_act":
        return remote_act(str(body.get("act")), body.get("args") or {})
    if action == "remote_disconnect":
        s = _sess()
        s["remote"] = None
        _save()
        return {"ok": True}
    # ---- knowledge base & learning (no session needed)
    if action == "kb_search":
        return {"items": KB.search(body.get("q", ""))}
    if action == "kb_get":
        a = KB.BY_ID[str(body.get("id"))]
        d = _load()
        d["stats"]["kb_reads"] += 1
        store.save("helpdesk", d)
        return a
    if action == "learn_catalog":
        c = learn.catalog()
        c["guides"] = SC.catalog()
        c["commands"] = learn.COMMANDS
        return c
    if action == "learn_article":
        return learn.article(str(body.get("id")))
    if action == "learn_guide":
        sc = SC.BY_ID[str(body.get("id"))]
        return {"id": sc["id"], "title": sc["title"], "level": sc["level"], "tier": sc["tier"], "cat": sc["cat"], "kind": sc["kind"], "guide": sc["guide"],
                "explain": sc["explain"], "cause": sc["causes"][0], "priority": D.PRIORITY[(sc["impact"], sc["urgency"])], "impact": sc["impact"], "urgency": sc["urgency"],
                "escalate": sc["escalate"], "kb": sc.get("kb"), "codes": sc["codes"]}
    if action == "learn_mission":
        m = story.BY_ID[str(body.get("id"))]
        return {"id": m["id"], "title": m["title"], "brief": m["brief"], "who": story.PEOPLE[m["who"]],
                "objectives": [{"type": o["type"], "text": o.get("text") or SC.BY_ID[o["sid"]]["title"], "sid": o.get("sid")} for o in m["objectives"]]}
    if action == "drill":
        q = learn.drill(str(body.get("kind")))
        return {"q": q["q"], "options": q["options"], "token": q["answer"], "explain": q["explain"]}
    if action == "drill_result":
        d = _load()
        d["stats"]["drills"] += 1
        d["stats"]["drills_right"] += bool(body.get("ok"))
        store.save("helpdesk", d)
        return {"ok": True}
    if action == "shutdown":
        if _data:
            _save(worlds=True)
        return {"ok": True}
    raise ModeError("Unknown action.")


# ============================================================================== shell hooks
def stats():
    with _lock:
        d = _load()
        st = d["stats"]
        f = d["free"]
        graded = st["tickets"]
        acc = round(st["score_sum"] / graded, 1) if graded else 0
        return {"xp": d["xp"], "rank": rank(d["xp"])["name"], "minutes": round(d["minutes"]), "completed": len(d["story"]["done"]),
                "completed_label": "story missions", "total_missions": len(story.MISSIONS), "graded": graded, "accuracy": acc,
                "extra": {"Tickets closed": st["tickets"], "Average ticket score": f"{acc}%", "Identity verified when required": f"{st['verified']}/{st['verify_needed']}",
                          "Security/policy mistakes": st["sec_flags"], "Escalations (right team)": f"{st['escalations_right']}/{st['escalations']}",
                          "SLAs met (shifts)": f"{st['sla_met']}/{st['sla_total']}", "Commands run": st["commands"], "KB articles read": st["kb_reads"],
                          "Free Roam level": f"{f['rating']} ({LEVEL_NAMES[max(1, min(10, round(f['rating'])))]})",
                          "Shift tier unlocked": f"{d['challenge']['unlocked']} / {len(TIERS)}"}}


def persona():
    return """You are Tasha Reyes, IT Service Desk Lead at Harbor Point Health (a regional clinic network), mentoring a complete beginner inside a
help desk training simulator. They work tickets end to end: talk to the caller (choosing questions), verify identity (callback to the number on file,
MFA push, or employee ID + manager), use Directory (Active Directory), Microsoft 365 (licenses, MFA, sign-ins, mailboxes), Remote Support (a simulated
Windows PC with a command prompt that accepts cmd and PowerShell commands, plus Services, Task Manager, Printers, Storage, Apps, Network, Events,
Browser, Security tabs), Admin (devices, EDR isolation, and Level-2-only DNS, DHCP and servers) and the Knowledge Base, then fill in the resolution
form (category, incident/request, impact, urgency, root cause, resolve or escalate, code, work notes, close notes).
Teach the troubleshooting method and the WHY. Point to the exact tool, tab or command for the next small step. For an open ticket, guide them toward
the answer rather than handing it over unless they're clearly stuck - then walk through it step by step. Always reinforce: verify identity before
account changes, least privilege, ask permission before remote connections, never ask for passwords, escalate security incidents to Security
Operations, document clearly. Relate things to CompTIA A+/Network+/Security+ and real help desk jobs where useful. Keep answers short and practical."""


def mentor_context(ctx):
    with _lock:
        d = _load()
        s = d.get("session")
        parts = []
        if not s:
            parts.append("Nothing running - they're on Help Desk Home or in Learn.")
        else:
            parts.append(f"Running: {s['title']} ({s['kind']}), working as {_role()}.")
            if s["kind"] == "challenge":
                parts.append("This is a timed Challenge shift: no hints - explain concepts only, don't solve their tickets for them.")
            t = _ticket()
            if t:
                sc = SC.BY_ID[t["sid"]]
                w = WORLDS[t["id"]]
                parts.append(f"Open ticket {t['id']}: {t['short']}\nCaller: {D.caller_name(w, t)}\nDescription: {t['desc']}")
                parts.append("Recent conversation:\n" + "\n".join(f"{m['who']}: {m['text']}" for m in t["chat"][-8:]))
                parts.append(f"Identity verified: {t['verify']['passed']}. Approval needed: {t['needs_approval']} (got: {t['approved']}). Remote consent: {t['consent']}.")
                if s["kind"] != "challenge":
                    parts.append(K.block([D.fmt(t, g) for g in sc["guide"]] + [K.qa("Root cause", sc["causes"][0]),
                                          K.qa("Escalate?", "escalate to " + sc["escalate"] if sc["escalate"] else "no - resolvable at their level")]))
                flags = [a["flag"] for a in w["audit"][t["audit_from"]:] if a.get("flag")]
                if flags:
                    parts.append("Policy problems so far: " + "; ".join(flags))
            if s.get("remote"):
                parts.append(f"Remote Support connected to {s['remote']['computer']}{' (guided - the PC has no network)' if s['remote'].get('guided') else ''}.")
        for k in ("screen", "terminal", "selection"):
            if ctx.get(k):
                parts.append(f"{k.title()}:\n{str(ctx[k])[-3500:]}")
        return "\n\n".join(parts)


def selftest():
    from . import solve
    return solve.selftest()
