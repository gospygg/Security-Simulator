"""SOC Analyst mode. Everything here is SOC-only: its own saves, notes, learning, mentor and UI."""
import random
import threading
import time

from core import coachkey as K, store
from . import challenge, drill, engine as E, freeroam, learn, pk, scenarios as SC, story, th, world as W

META = {"id": "soc", "name": "SOC Analyst", "icon": "🛡️"}
ModeError = E.ModeError
_lock = threading.RLock()
_data = None
_range = None          # the Practice Range (static day used by Learn 'Try it' searches), rebuilt each run


def _load():
    global _data
    if _data is None:
        d = store.load("soc")
        d.setdefault("xp", 0)
        d.setdefault("minutes", 0.0)
        d.setdefault("story", {"done": {}})
        d.setdefault("free", freeroam.default_state())
        d.setdefault("challenge", challenge.default_state())
        d.setdefault("drill", {"active": None, "history": []})
        d.setdefault("stats", {"triaged": 0, "correct": 0, "missions": 0, "alerts_seen": 0, "searches": 0, "cases": 0, "reports": 0})
        d.setdefault("session", None)
        d.setdefault("last_seen", time.time())
        _data = d
    return _data


def _save():
    s = _data.get("session")
    if s:                                     # keep long free-roam sessions small: drop old, closed injections
        total = sum(len(r["events"]) for r in s["injected"])
        if total > 25000:
            keep = {a["inj"] for a in s["alerts"] if not a.get("triage") or time.time() - a["time"] < 7200}
            s["injected"] = [r for r in s["injected"] if r["id"] in keep]
    store.save("soc", _data)


def _sess():
    s = _load()["session"]
    if not s:
        raise ModeError("Nothing is running. Start a story mission, a free-roam shift or a challenge from the SOC home page.")
    return s


def _range_session():
    global _range
    if _range is None:
        _range = E.new_session("range", "range", 777, time.time(), 240, {"level": 1.0}, live=False, title="Practice Range")
        rng = random.Random(777)
        for n in ("ssh_brute", "port_scan", "beacon", "phishing", "sqli"):
            E.inject(_range, SC.build(n, rng, time.time() - rng.uniform(600, 9000)), alert=False)
    return _range


def _count_time():
    d = _load()
    now = time.time()
    gap = now - d.get("last_seen", now)
    if d.get("session") and 0 < gap < 120:
        d["minutes"] += gap / 60
    d["last_seen"] = now


def _xp(n):
    _load()["xp"] += int(n)
    return int(n)


# ============================================================================== hub / session
def hub():
    d = _load()
    done = d["story"]["done"]
    chapters = []
    unlocked_next = True
    for ch in story.CHAPTERS:
        ms = []
        for m in story.MISSIONS:
            if m["chapter"] != ch["n"]:
                continue
            st = done.get(m["id"])
            status = "done" if st else ("open" if unlocked_next else "locked")
            if not st:
                unlocked_next = False
            ms.append({"id": m["id"], "title": m["title"], "status": status, "stars": st["stars"] if st else 0, "score": st["score"] if st else None})
        chapters.append({**ch, "missions": ms, "complete": all(x["status"] == "done" for x in ms)})
    s = d["session"]
    return {"xp": d["xp"], "rank": rank(d["xp"]), "minutes": round(d["minutes"]), "chapters": chapters,
            "free": {**d["free"], "level": freeroam.level_name(d["free"]["rating"])},
            "challenge": {"unlocked": d["challenge"]["unlocked"], "best": d["challenge"]["best"],
                          "tiers": [{"n": i + 1, "name": t[0], "minutes": t[1], "alerts": t[2] + t[3]} for i, t in enumerate(challenge.TIERS)]},
            "drills": {"history": list(reversed(d["drill"]["history"]))[:10], "active": bool(d["drill"]["active"])},
            "session": {"kind": s["kind"], "title": s["title"], "ref": s["ref"]} if s else None, "stats": d["stats"]}


RANKS = [(0, "Trainee"), (300, "Tier 1 Analyst I"), (1200, "Tier 1 Analyst II"), (3000, "Tier 1 Analyst III"), (6000, "Senior Tier 1"),
         (10000, "Tier 2 Candidate"), (16000, "SOC Specialist")]


def rank(xp):
    name, nxt = RANKS[0][1], None
    for i, (lim, n) in enumerate(RANKS):
        if xp >= lim:
            name = n
            nxt = RANKS[i + 1][0] if i + 1 < len(RANKS) else None
    return {"name": name, "next": nxt}


def session_view():
    d = _load()
    s = d["session"]
    if not s:
        return {"session": None}
    out = {"session": {"kind": s["kind"], "title": s["title"], "ref": s["ref"], "live": s.get("live"), "now": E.session_now(s),
                       "now_str": E.spl.fmt_time(E.session_now(s)), "window": s["window"]}}
    if s["kind"] == "story":
        m = story.BY_ID[s["ref"]]
        out["mission"] = {"id": m["id"], "title": m["title"], "chapter": m["chapter"], "brief": m["brief"], "learn": m["learn"],
                          "objectives": story.public_objectives(s), "summary": story.summary(s), "debrief": m["debrief"],
                          "has_report": any(o["type"] == "report" for o in s["meta"]["objectives"]),
                          "has_handoff": any(o["type"] == "handoff" for o in s["meta"]["objectives"]),
                          "report": s["meta"].get("report"), "handoff_grade": s["meta"].get("handoff_grade")}
    elif s["kind"] == "free":
        out["free"] = {**d["free"], "level": freeroam.level_name(d["free"]["rating"])}
    elif s["kind"] == "challenge":
        out["challenge"] = {"tier": s["meta"]["tier"], "tier_name": challenge.TIERS[s["meta"]["tier"] - 1][0], **challenge.clock(s)}
    return out


def leave(body):
    d = _load()
    s = d["session"]
    if not s:
        return {"ok": True}
    res = None
    if s["kind"] == "challenge" and not s["meta"].get("done"):
        res = challenge.finish(s, d["challenge"])
        res["xp"] = _xp(res["score"])
    d["session"] = None
    _save()
    return {"ok": True, "result": res}


def _begin(s):
    d = _load()
    if d["session"] and d["session"]["kind"] == "challenge" and not d["session"]["meta"].get("done"):
        raise ModeError("A challenge run is in progress - finish or abandon it first.")
    d["session"] = s
    d["last_seen"] = time.time()
    _save()
    return session_view()


# ============================================================================== story
def story_finish():
    d = _load()
    s = _sess()
    if s["kind"] != "story":
        raise ModeError("No story mission running.")
    sm = story.summary(s)
    if not sm["complete"]:
        raise ModeError(f"{sm['total'] - sm['done']} objective(s) still to do.")
    mid = s["ref"]
    first = mid not in d["story"]["done"]
    prev = d["story"]["done"].get(mid)
    stars = story.stars(sm["score"])
    if not prev or sm["score"] > prev["score"]:
        d["story"]["done"][mid] = {"score": sm["score"], "stars": stars, "t": time.time()}
    xp = _xp(sm["score"] * 2 if first else sm["score"] // 4)
    if first:
        d["stats"]["missions"] += 1
    m = story.BY_ID[mid]
    idx = story.MISSIONS.index(m)
    nxt = story.MISSIONS[idx + 1]["id"] if idx + 1 < len(story.MISSIONS) else None
    d["session"] = None
    _save()
    return {"score": sm["score"], "stars": stars, "xp": xp, "first": first, "debrief": m["debrief"], "next": nxt, "title": m["title"]}


# Keep this run for "Review last run" (core/review.py) - wraps the finish above without changing it.
_story_finish_raw = story_finish


def story_finish():
    import copy
    from core import review
    s = copy.deepcopy(_sess())
    r = _story_finish_raw()
    review.save("soc", s["ref"], r, s)
    return r


# ============================================================================== triage hook (all session kinds)
def do_triage(body):
    d = _load()
    s = _sess()
    r = E.triage(s, str(body.get("id")), body)
    g = r["grade"]
    d["stats"]["triaged"] += 1
    d["stats"]["correct"] += 1 if g["correct"] else 0
    if s["kind"] == "free":
        r["rating"] = freeroam.on_triage(d["free"], g)
        r["xp"] = _xp(g["score"] // 5)
    if s["kind"] == "story":
        story.sync(s)
    _save()
    return r


def tick():
    d = _load()
    _count_time()
    s = d["session"]
    if not s:
        return {"new": []}
    new = []
    if s["kind"] == "free":
        new = freeroam.tick(s, d["free"])
    elif s["kind"] == "challenge":
        new = challenge.tick(s)
        if time.time() >= s["meta"]["ends"] and not s["meta"]["done"]:
            res = challenge.finish(s, d["challenge"])
            res["xp"] = _xp(res["score"])
            d["session"] = None
            _save()
            return {"new": [], "challenge_over": res}
    if new:
        d["stats"]["alerts_seen"] += len(new)
        _save()
    out = {"new": new}
    if s["kind"] == "challenge":
        out["clock"] = challenge.clock(s)
    return out


# ============================================================================== drills
def drill_api(action, body):
    d = _load()
    D = d["drill"]
    st = D["active"]
    try:
        if action == "view":
            return {"active": drill.view(st) if st else None, "history": list(reversed(D["history"]))[:20],
                    "scenarios": {k: {"title": v[0], "desc": v[1]} for k, v in drill.SCENARIOS.items()},
                    "levels": {k: v["label"] for k, v in drill.LEVELS.items()}}
        if action == "start":
            if st and st["state"] in ("active", "paused"):
                raise ModeError("A drill is already running - finish or abandon it first.")
            D["active"] = st = drill.start(str(body.get("scenario")), str(body.get("level")))
            st["last_tick"] = time.time()
        elif not st:
            raise ModeError("No drill running.")
        elif action == "act":
            if st["state"] == "paused":
                raise ModeError("The drill is paused - resume it first.")
            drill.act(st, str(body.get("action")), str(body.get("target", "")))
        elif action == "tick":
            if not drill.tick(st, time.time()):
                return {"t": round(st["t"], 1), "changed": False, "state": st["state"]}
        elif action == "pause":
            if not drill.LEVELS[st["level"]]["pause"]:
                raise ModeError("No pausing at Hard level - that's the point.")
            st["state"] = "paused" if st["state"] == "active" else "active"
            st["last_tick"] = time.time()
        elif action in ("finish", "abandon"):
            res = drill.finish(st)
            if action == "finish":
                res["xp"] = _xp(res["score"] // 2)
                D["history"] = (D["history"] + [{"title": res["title"], "level": res["level"], "score": res["score"], "grade": res["grade"],
                                                 "date": time.strftime("%Y-%m-%d %H:%M")}])[-30:]
            D["active"] = None
            _save()
            return {"result": res, "abandoned": action == "abandon"}
        else:
            raise ModeError("Unknown drill action.")
    except ValueError as e:
        raise ModeError(str(e))
    _save()
    return {"active": drill.view(st), "changed": True}


PK_READONLY = {"rows", "detail", "follow", "stat", "objects", "object_info", "check", "fields", "learn", "learn_catalog", "guide", "tools", "hub",
               "live_plan", "drill_view", "drill_rows", "apply", "save_pcap", "folder"}


# ============================================================================== dispatcher
def api(action, body):
    with _lock:
        d = _load()
        if action == "shutdown":
            _save()
            return {"ok": True}
        if action == "hub":
            _count_time()
            return hub()
        if action == "session":
            s = d["session"]
            if s and s["kind"] == "story":
                story.sync(s)
            return session_view()
        if action == "leave":
            return leave(body)
        if action == "tick":
            return tick()

        # ---- starting things
        if action == "story_start":
            mid = str(body.get("id"))
            if mid not in story.BY_ID:
                raise ModeError("Unknown mission.")
            h = hub()
            st = next((m["status"] for c in h["chapters"] for m in c["missions"] if m["id"] == mid), "locked")
            if st == "locked":
                raise ModeError("Finish the earlier missions first.")
            return _begin(story.start(mid))
        if action == "free_start":
            return _begin(freeroam.start(d["free"]))
        if action == "challenge_start":
            tier = int(body.get("tier", 1))
            if not 1 <= tier <= d["challenge"]["unlocked"]:
                raise ModeError("That tier is still locked - get a B or better on the one before it.")
            return _begin(challenge.start(tier))
        if action.startswith("drill_"):
            return drill_api(action[6:], body)

        # ---- Packet Lab add-on (its own sessions, saved inside the SOC save)
        if action.startswith("pk_"):
            before = pk.state(d)["xp"]
            try:
                r = pk.api(action[3:], body, d)
            except pk.PkError as e:
                raise ModeError(str(e))
            gained = pk.state(d)["xp"] - before
            if gained > 0:
                d["xp"] += gained
            if action[3:] not in PK_READONLY:
                _save()
            return r

        # ---- Threat Intel & Hunting add-on (its own sessions, saved inside the SOC save)
        if action.startswith("th_"):
            before = th.state(d)["xp"]
            try:
                r = th.api(action[3:], body, d)
            except th.ThError as e:
                raise ModeError(str(e))
            gained = th.state(d)["xp"] - before
            if gained > 0:
                d["xp"] += gained
            if action[3:] not in th.READONLY:
                _save()
            return r

        # ---- learning (never needs a session)
        if action == "learn_catalog":
            return learn.catalog()
        if action == "learn_article":
            return learn.article(str(body.get("id")))
        if action == "learn_course":
            return learn.course(str(body.get("id")))
        if action == "learn_playbook":
            return learn.playbook(str(body.get("id")))
        if action == "learn_severity":
            return learn.severity()
        if action == "learn_mission":
            return story.guide_all(str(body.get("id")))
        if action == "decode":
            return {"out": learn.decode(str(body.get("kind")), str(body.get("text", "")))}
        if action == "range_search":
            return E.search(_range_session(), str(body.get("query", "")), body.get("earliest") or "session", body.get("latest"))
        if action == "detections":
            return {"rules": list(SC.RULES.values())}
        if action == "assets":
            return {"assets": E.assets()}
        if action == "identities":
            return {"identities": E.identities()}
        if action == "sources":
            return {"sources": [{"index": k, "desc": v} for k, v in W.INDEXES.items()]}

        # ---- everything below works on the running session
        s = _sess()
        if action == "search":
            d["stats"]["searches"] += 1
            return E.search(s, str(body.get("query", "")), body.get("earliest"), body.get("latest"))
        if action == "dashboard":
            return E.dashboard(s)
        if action == "alerts":
            vis = E.visible_alerts(s)
            return {"alerts": [E.public_alert(a) for a in sorted(vis, key=lambda a: -a["time"])],
                    "sla": challenge.clock(s)["sla"] if s["kind"] == "challenge" else {}}
        if action == "alert":
            a = E.find_alert(s, str(body.get("id")))
            out = E.public_alert(a, True)
            out["related"] = E.related(s, a)
            if a.get("triage"):
                out["grade"] = {k: a["triage"][k] for k in ("score", "items", "correct", "why", "clue", "answer")}
            return out
        if action == "alert_update":
            r = E.update_alert(s, str(body.get("id")), body)
            _save()
            return r
        if action == "triage":
            return do_triage(body)
        if action == "intel":
            return E.intel(s, str(body.get("ioc", "")))
        if action == "calendar":
            return {"calendar": E.calendar(s)}
        if action == "cases":
            return {"cases": s["cases"], "alerts": [{"id": a["id"], "title": a["title"]} for a in E.visible_alerts(s)]}
        if action == "case_new":
            c = E.case_new(s, body.get("title", ""), body.get("alerts", []))
            d["stats"]["cases"] += 1
            if s["kind"] == "story":
                story.sync(s)
            _save()
            return c
        if action == "case_add":
            c = E.case_add(s, str(body.get("id")), body)
            if s["kind"] == "story":
                story.sync(s)
            _save()
            return c
        if action == "case_update":
            c = E.case_find(s, str(body.get("id")))
            if "alerts" in body:
                c["alerts"] = [str(x) for x in body["alerts"]][:40]
            if "notes" in body:
                c["notes"] = str(body["notes"])[:20000]
            if "status" in body:
                c["status"] = str(body["status"])[:20]
            if s["kind"] == "story":
                story.sync(s)
            _save()
            return c
        if action == "story_answer":
            r = story.answer(s, str(body.get("id")), str(body.get("answer", "")))
            _save()
            return r
        if action == "story_hint":
            r = story.hint(s, str(body.get("id")))
            _save()
            return r
        if action == "story_report":
            g = story.grade_report(s, body.get("form") or {})
            d["stats"]["reports"] += 1
            _save()
            return g
        if action == "story_handoff":
            g = story.grade_handoff(s, str(body.get("text", "")))
            _save()
            return g
        if action == "story_finish":
            return story_finish()
        if action == "challenge_finish":
            if s["kind"] != "challenge":
                raise ModeError("No challenge running.")
            res = challenge.finish(s, d["challenge"])
            res["xp"] = _xp(res["score"])
            d["session"] = None
            _save()
            return res
        raise ModeError("Unknown SOC action.")


# ============================================================================== shell hooks
def stats():
    with _lock:
        d = _load()
        st = d["stats"]
        return {"xp": d["xp"], "rank": rank(d["xp"])["name"], "minutes": round(d["minutes"]), "completed": st["missions"],
                "completed_label": "story missions", "total_missions": len(story.MISSIONS), "graded": st["triaged"],
                "accuracy": round(100 * st["correct"] / st["triaged"], 1) if st["triaged"] else 0,
                "extra": {"Alerts triaged": st["triaged"], "Correct dispositions": st["correct"], "Searches run": st["searches"],
                          "Cases opened": st["cases"], "Reports written": st["reports"],
                          "Free Roam level": f"{d['free']['rating']} ({freeroam.level_name(d['free']['rating'])})",
                          "Challenge tier unlocked": f"{d['challenge']['unlocked']} / {len(challenge.TIERS)}",
                          "Incident drills": len(d["drill"]["history"]), **pk.stats_extra(d), **th.stats_extra(d)}}


def persona():
    return """You are Maya Torres, SOC Lead at Kestrel Logistics, mentoring a brand-new Tier 1 SOC analyst inside a SOC training simulator.
The trainee works in a Splunk-like SIEM (SPL search language), triages alerts in Incident Review, builds cases and writes reports.
Their tools here: Search, Incident Review, Investigations (cases), Assets & Identities, Threat Intel, Change Calendar, Detections,
a Decoder, Playbooks with runbooks, and a Learn library. Dispositions: true positive (escalate to IR), true positive handled at Tier 1,
benign true positive, false positive. People: you (SOC lead), Sam Okoro (Incident Response), Leo Park (Threat Intel), Diane Webb (CISO).
You may suggest exact SPL searches. For graded questions and triage decisions, guide them to the evidence rather than stating the answer,
unless they've clearly tried and are stuck - then walk them through it step by step."""


def _coach_key(s):
    """The mentor's private key for the open story objectives: each one's guide steps, then its answer."""
    lines = []
    for o in s["meta"]["objectives"]:
        if s["meta"]["progress"][o["id"]]["done"]:
            continue
        lines.append(f"Objective: {o['text']}")
        for g in o.get("guide") or []:
            if isinstance(g, dict):
                lines.append(g.get("say", "") + (f" Search: {g['spl']}" if g.get("spl") else ""))
            else:
                lines.append(str(g))
        if o["type"] == "answer":
            lines.append(K.qa(o["text"], o["answer"]))
        elif o["type"] == "triage":
            try:
                a = E.find_alert(s, o["alert_id"])
                lines.append(K.qa(f"Triage {a['id']} ({a['title']})", f"{SC.DISP[a['truth']['disposition']]}, severity {a['truth']['severity']}"))
            except ModeError:
                pass
    return K.block(lines)


def mentor_context(ctx):
    with _lock:
        d = _load()
        s = d.get("session")
        if str(ctx.get("screen", "")).startswith("th"):
            return "The trainee is in THREAT INTEL & HUNTING (ATT&CK mapping, IOC pivoting, hunts and detection rules inside the SOC mode).\n" + th.mentor_context(d, ctx)
        if str(ctx.get("screen", "")).startswith("pk"):
            return "The trainee is in PACKET LAB (Wireshark-style packet analysis inside the SOC mode).\n" + pk.mentor_context(d, ctx)
        parts = [E.context_text(s) if s else "No session running (they may be in Learn or on the home page)."]
        if s and s["kind"] == "story":
            m = story.BY_ID[s["ref"]]
            parts.append(f"Mission brief: {m['brief']}")
            for o in story.public_objectives(s):
                if not o["done"]:
                    parts.append(f"Open objective: {o['text']}")
            parts.append(_coach_key(s))
        if ctx.get("screen"):
            parts.append(f"Screen they're on: {str(ctx['screen'])[:60]}")
        if ctx.get("alert") and s:
            try:
                a = E.find_alert(s, str(ctx["alert"]))
                if s["kind"] != "challenge" and a.get("truth"):
                    parts.append(K.block([K.qa(f"Disposition for {a['id']}", SC.DISP[a["truth"]["disposition"]]),
                                          K.qa(f"Severity for {a['id']}", a["truth"]["severity"])]))
                parts.append(f"Alert they have open: {a['id']} {a['title']} - rule '{a['rule']}' ({SC.RULES.get(a['rule'], {}).get('desc', '')}). "
                             f"Host {a['host']}, user {a['user']}, source {a['src']}. Drilldown search: {a['drilldown']}")
            except ModeError:
                pass
        if ctx.get("search"):
            parts.append(f"Search box: {str(ctx['search'])[:400]}")
        if ctx.get("selection"):
            parts.append(f"Text they highlighted:\n{str(ctx['selection'])[:1500]}")
        return "\n".join(parts)


def selftest():
    fails = 0
    t = time.time()
    n = 0
    for name, (fn, vs, diff, cat) in SC.SCENARIOS.items():
        for v in vs:
            for seed in range(3):
                r = SC.build(name, random.Random(seed), t, v)
                n += 1
                if not r["events"] or r["truth"]["disposition"] not in SC.DISP or max(e["_time"] for e in r["events"]) > t:
                    print(f"  FAIL scenario {name}/{v}")
                    fails += 1
    print(f"  Scenarios: {n} builds ok" if not fails else "  Scenarios: problems")
    bad = 0
    for m in story.MISSIONS:
        for seed in (1, 2):
            s = story.start(m["id"], seed)
            for o in s["meta"]["objectives"]:
                if o["type"] == "answer":
                    a = o["answer"][0] if isinstance(o["answer"], list) else o["answer"]
                    if a in ("", None) or not story.check(o, a):
                        print(f"  FAIL mission {m['id']} objective {o['id']}: answer {a!r}")
                        bad += 1
                    story.answer(s, o["id"], a)
                elif o["type"] == "triage":
                    al = E.find_alert(s, o["alert_id"])
                    E.triage(s, al["id"], {"disposition": al["truth"]["disposition"], "severity": al["truth"]["severity"],
                                           "note": f"Checked {al['src']} {al['host']} {al['user']}: " + al["truth"]["why"]})
                elif o["type"] == "case":
                    c = E.case_new(s, "test", o["alert_ids"])
                    for i in range(3):
                        E.case_add(s, c["id"], {"text": f"step {i}"})
                elif o["type"] == "report":
                    story.grade_report(s, {"summary": "x" * 90, "iocs": " ".join(map(str, o["iocs"])), "scope": "y" * 40,
                                           "actions": "z" * 40, "recommendations": "w" * 40})
                elif o["type"] == "handoff":
                    ids = " ".join(a["id"] for a in E.visible_alerts(s) if not a.get("triage"))
                    story.grade_handoff(s, "Open alerts for the next shift: " + ids + ". " + "Each needs a full review against the playbook. " * 3)
            sm = story.summary(s)
            if not sm["complete"] or sm["score"] < 99:
                print(f"  FAIL mission {m['id']}: perfect run gave {sm}")
                bad += 1
    print(f"  Story: {len(story.MISSIONS)} missions ok" if not bad else f"  Story: {bad} problems")
    fails += bad
    rs = _range_session()
    qbad = 0
    for c in learn.COURSE:
        for q in c["tries"]:
            try:
                E.search(rs, q, "session")
            except ModeError as e:
                print(f"  FAIL course search {q!r}: {e}")
                qbad += 1
    for m in story.MISSIONS:
        g = story.guide_all(m["id"])
        for o in g["objectives"]:
            for st in o["guide"]:
                if st.get("spl"):
                    try:
                        E.search(rs, st["spl"], "session")
                    except ModeError as e:
                        print(f"  FAIL guide search in {m['id']}: {st['spl']!r}: {e}")
                        qbad += 1
    print("  Course + guide searches: ok" if not qbad else f"  Searches: {qbad} problems")
    fails += qbad
    from . import playbooks, runbooks
    pf = playbooks.check() + runbooks.check()
    print("  Playbooks + runbooks: ok" if not pf else "  FAIL " + "; ".join(pf))
    fails += len(pf)
    f0 = fails
    fs = freeroam.start(freeroam.default_state())
    if not fs["alerts"]:
        print("  FAIL free roam started with no alerts")
        fails += 1
    for tier in (1, 10):
        cs = challenge.start(tier)
        res = challenge.finish(cs, challenge.default_state())
        if res["score"] != 0:
            print("  FAIL challenge scoring of an idle run")
            fails += 1
    for sc in drill.SCENARIOS:
        d0 = drill.start(sc, "training", 11)
        for _ in range(35):
            drill.act(d0, "wait")
        if drill.finish(d0)["score"] >= 70:
            print(f"  FAIL drill {sc}: doing nothing scored too high")
            fails += 1
    print("  Free roam, challenge, drills: ok" if fails == f0 else "  Free roam / challenge / drills: problems")
    print("  -- Packet Lab")
    try:
        fails += pk.selftest()
        fails += th.selftest()
    except Exception:
        import traceback
        traceback.print_exc()
        fails += 1
    return fails
