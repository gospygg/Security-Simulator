"""AppSec mode: attack and defend a deliberately vulnerable web portal with a built-in Burp-style proxy, review code (SAST),
run a scanner (DAST), and learn the OWASP Top 10.

Sessions: story (missions) · free (endless, adaptive) · challenge (timed bug-bounty sprints, no hints) · practice (the sandbox:
change any vulnerability's level and try things freely).
"""
import random
import threading
import time

from core import coachkey as K, store
from . import portal as P, tools, review as RV, puzzles as Z, story, learn

META = {"id": "appsec", "name": "AppSec", "icon": "🔐"}
_lock = threading.RLock()
_data = None


class ModeError(Exception):
    pass


RANKS = [(0, "Trainee"), (300, "Junior AppSec Analyst"), (1000, "AppSec Analyst"), (2500, "Security Tester"), (5000, "Application Security Engineer"),
         (9000, "Senior AppSec Engineer"), (14000, "AppSec Lead")]
LEVEL_NAMES = ["", "Warm-up", "Basics", "Getting going", "Comfortable", "Solid", "Capable", "Strong", "Advanced", "Expert", "Master"]
EVENTS = {"sqli": ["sqli_login", "sqli_union", "sqli_api"], "xss": ["xss_search", "xss_support"], "idor": ["idor"],
          "access": ["access_admin", "access_forced_browse"], "traversal": ["traversal"], "redirect": ["open_redirect"], "cmdi": ["cmdi"],
          "ssrf": ["ssrf", "ssrf_internal"], "session": ["session_hijack"], "jwt": ["jwt_forge"], "csrf": ["csrf"], "brute": ["brute_force"],
          "misconfig": ["debug_page", "backup_leak", "dir_listing"]}
EVENT_VULN = {e: v for v, es in EVENTS.items() for e in es}
TIERS = [  # name, minutes, vulnerability types needed, level mix, code reviews
    ("Beginner I", 12, 2, "low", 0), ("Beginner II", 15, 3, "low", 0), ("Novice", 18, 3, "low", 1), ("Apprentice", 20, 4, "mixed", 1),
    ("Hunter", 24, 4, "mixed", 1), ("Seasoned", 26, 5, "mixed", 2), ("Veteran", 30, 5, "medium", 1), ("Senior", 34, 6, "medium", 2),
    ("Elite", 38, 6, "medium", 2), ("Expert", 45, 7, "medium", 3)]
REPORT_KEYS = {
    "cmdi": {"title": ["command", "injection"], "url": ["ping", "host"], "steps": ["|", ";", "id", "whoami", "cat"], "impact": ["command", "server", "config", "execute", "run"],
             "fix": ["execfile", "argument", "shell", "validat", "allowlist", "whitelist", "ip"]},
    "any": {"title": [], "url": ["/"], "steps": [], "impact": [], "fix": []},
}


# ============================================================================== save
def _load():
    global _data
    if _data is None:
        d = store.load("appsec")
        d.setdefault("xp", 0)
        d.setdefault("minutes", 0.0)
        d.setdefault("story", {"done": {}})
        d.setdefault("free", {"rating": 1.0, "solved": 0, "attempted": 0, "streak": 0, "best_streak": 0, "recent": []})
        d.setdefault("challenge", {"unlocked": 1, "best": {}, "runs": []})
        d.setdefault("stats", {"exploits": 0, "flags": 0, "reviews": 0, "review_score": 0, "triaged": 0, "triage_right": 0, "regex": 0, "reports": 0, "vulns": {}})
        d.setdefault("session", None)
        d.setdefault("last_seen", time.time())
        _data = d
        if d["session"]:                       # the portal is in memory only - a restart means a fresh portal for the running session
            lv = d["session"].get("levels") or (story.BY_ID[d["session"]["ref"]]["levels"] if d["session"]["kind"] == "story" else {})
            _portal_for(lv)
    return _data


def _save():
    store.save("appsec", _data)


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
        raise ModeError("Nothing is running. Start a mission, Free Roam, a Challenge or the Practice sandbox on AppSec Home.")
    return s


def _portal_for(levels, seed=None):
    P.start()
    base = {v: "low" for v in P.VULNS}
    base.update(levels or {})
    P.reset(base, seed=seed)


# ============================================================================== jobs
def _job(o, rng):
    j = {"key": f"j{random.randrange(10**9)}", "type": o["type"], "done": False, "score": None, "hints": 0, "attempts": 0, "wrong": 0}
    t = o["type"]
    if t in ("exploit", "flag", "answer"):
        j.update(text=o["text"], guide=o.get("guide", []))
        if t == "exploit":
            j.update(events=o["events"], need=o.get("need", 1))
        elif t == "flag":
            j["flag"] = o["key"]
        else:
            j.update(answers=o["answers"], explain=o["explain"])
    elif t == "review":
        j["snippet"] = o["snippet"]
    elif t == "sast":
        j["findings"] = RV.sast_report(rng)
    elif t == "dast":
        j["findings"] = None
    elif t == "encode":
        j["items"] = [dict(Z.encoding(rng, o.get("level", 1)), done=False, wrong=0) for _ in range(o.get("n", 3))]
    elif t == "regex":
        j["validator"] = o["validator"]
    elif t == "headers":
        j["case"] = Z.headers_case(rng)
    elif t == "quiz":
        j.update(text=o["text"], answer=o["answer"], explain=o["explain"], options=o.get("options"))
    elif t == "report":
        j["vuln"] = o["vuln"]
    return j


def _title(j):
    t = j["type"]
    if t in ("exploit", "flag", "answer", "quiz"):
        return j["text"]
    if t == "review":
        return "Code review: " + RV.BY_ID[j["snippet"]]["title"]
    return {"sast": "Triage the SAST findings", "dast": "Run the scanner and triage its findings", "encode": f"Decoder drills ({len(j.get('items', []))})",
            "regex": "Validation regex: " + Z.VAL_BY_ID[j.get("validator", "username")]["title"], "headers": "Review a response's security headers",
            "report": "Write the vulnerability finding"}[t]


def _hits(j):
    got = {e["name"] for e in P.events()}
    hit = [e for e in j["events"] if e in got]
    return hit, sorted({EVENT_VULN.get(e, e) for e in hit})


def _check_events(j):
    if j["type"] != "exploit" or j["done"]:
        return
    hit, kinds = _hits(j)
    if len(kinds if j["need"] > 1 else hit) >= j["need"]:
        j["done"] = True
        j["score"] = max(30, 100 - 10 * j["hints"])
        st = _load()["stats"]
        st["exploits"] += 1
        for k in kinds:
            st["vulns"][k] = st["vulns"].get(k, 0) + 1
        _after_done(j)


def _refresh():
    d = _load()
    s = d["session"]
    if not s:
        return
    changed = False
    for j in s["jobs"]:
        before = j["done"]
        _check_events(j)
        changed |= before != j["done"]
    if changed:
        _save()


def job_public(j):
    out = {"key": j["key"], "type": j["type"], "done": j["done"], "score": j["score"], "title": _title(j), "hints": j["hints"], "attempts": j["attempts"]}
    t = j["type"]
    if t in ("exploit", "flag", "answer"):
        out.update(text=j["text"], guide_total=len(j["guide"]), guide=j["guide"][:j["hints"]])
        if t == "exploit":
            hit, kinds = _hits(j)
            out.update(need=j["need"], found=[P.VULN_NAMES.get(k, k) for k in kinds] if j["need"] > 1 else hit)
        if t == "answer" and j["done"]:
            out["explain"] = j["explain"]
    elif t == "review":
        out["review"] = {k: v for k, v in RV.public(j["snippet"]).items() if not k.startswith("_")}
        if j.get("result"):
            out["result"] = j["result"]
    elif t in ("sast", "dast"):
        out["findings"] = [{k: v for k, v in f.items() if k != "truth"} for f in j["findings"]] if j["findings"] is not None else None
        if j.get("result"):
            out["result"] = j["result"]
    elif t == "encode":
        out["items"] = [{"q": i["q"], "options": i.get("options"), "done": i["done"], "wrong": i["wrong"],
                         "answer": i["answer"] if i["done"] or i["wrong"] >= 2 else None, "explain": i["explain"] if i["done"] or i["wrong"] >= 2 else None}
                        for i in j["items"]]
    elif t == "regex":
        v = Z.VAL_BY_ID[j["validator"]]
        out["validator"] = {"id": v["id"], "title": v["title"], "rule": v["rule"], "accept": v["accept"][:3], "reject": v["reject"][:3]}
        if j.get("last"):
            out["last"] = j["last"]
        if j["done"] or j["attempts"] >= 4:
            out["sample"] = v["sample"]
    elif t == "headers":
        out["case"] = {"raw": j["case"]["raw"], "page": j["case"]["page"], "options": j["case"]["options"]}
        if j.get("result"):
            out["result"] = j["result"]
    elif t == "quiz":
        out.update(text=j["text"], options=j["options"], wrong=j["wrong"], explain=j["explain"] if j["done"] or j["wrong"] >= 2 else None)
    elif t == "report":
        out["vuln"] = j["vuln"]
        if j.get("result"):
            out["result"] = j["result"]
    return out


def _find(key):
    s = _sess()
    for j in s["jobs"]:
        if j["key"] == key:
            return s, j
    raise ModeError("That task isn't part of what's running.")


def _after_done(j):
    s = _load()["session"]
    if s and s["kind"] == "free" and not j.get("rated"):
        j["rated"] = True
        f = _load()["free"]
        f["solved"] += 1
        f["attempted"] += 1
        f["streak"] += 1
        f["best_streak"] = max(f["best_streak"], f["streak"])
        sc = j["score"] or 0
        delta = 0.4 if sc >= 90 else 0.2 if sc >= 70 else 0.0 if sc >= 50 else -0.2
        f["rating"] = round(max(1.0, min(10.0, f["rating"] + delta)), 2)
        j["rating_change"] = delta
        _xp(sc * max(1, round(f["rating"])) / 10)


def do_submit(body):
    s, j = _find(body.get("key"))
    t = j["type"]
    if j["done"] and t != "report":
        raise ModeError("Already done.")
    d = _load()
    st = d["stats"]
    j["attempts"] += 1
    if t == "flag":
        ok = str(body.get("answer", "")).strip() == P.STATE["flags"][j["flag"]]
        if ok:
            j["done"], j["score"] = True, max(30, 100 - 10 * j["hints"] - 5 * j["wrong"])
            st["flags"] += 1
        else:
            j["wrong"] += 1
        out = {"correct": ok}
    elif t == "answer":
        ok = str(body.get("answer", "")).strip().lower() in [x.lower() for x in j["answers"]]
        if ok:
            j["done"], j["score"] = True, max(30, 100 - 10 * j["hints"] - 10 * j["wrong"])
        else:
            j["wrong"] += 1
        out = {"correct": ok, "explain": j["explain"] if ok else None}
    elif t == "quiz":
        ok = str(body.get("answer", "")).strip().lower() in [x.lower() for x in j["answer"]]
        if ok:
            j["done"], j["score"] = True, max(25, 100 - 25 * j["wrong"])
        else:
            j["wrong"] += 1
        out = {"correct": ok, "explain": j["explain"] if ok or j["wrong"] >= 2 else None}
    elif t == "review":
        g = RV.grade(j["snippet"], body.get("lines"), body.get("cls"), int(body.get("fix", -1)))
        j["done"], j["score"], j["result"] = True, g["score"], g
        st["reviews"] += 1
        st["review_score"] += g["score"]
        out = g
    elif t in ("sast", "dast"):
        if j["findings"] is None:
            raise ModeError("Run the scan first.")
        marks = body.get("marks") or {}
        rows, right = [], 0
        for f in j["findings"]:
            m = marks.get(str(f["n"]))
            ok = m in ("tp", "fp") and (m == "tp") == f["truth"]
            right += ok
            rows.append({"n": f["n"], "title": f.get("title") or f"{f['cls']} - {f['file']}:{f['line']}", "you": m, "truth": "tp" if f["truth"] else "fp", "ok": ok,
                         "why": _triage_why(f)})
        score = round(100 * right / len(j["findings"]))
        j["done"], j["score"], j["result"] = True, score, {"rows": rows, "score": score}
        st["triaged"] += len(rows)
        st["triage_right"] += right
        out = j["result"]
    elif t == "encode":
        i = int(body.get("item", 0))
        it = j["items"][i]
        if it["done"]:
            raise ModeError("Already answered.")
        ok = Z.check_encoding(it, str(body.get("answer", "")))
        if ok:
            it["done"] = True
        else:
            it["wrong"] += 1
            if it["wrong"] >= 3:
                it["done"] = True              # shown the answer after 2 misses; the third closes it
        if all(x["done"] for x in j["items"]):
            j["done"] = True
            j["score"] = max(30, round(100 - 15 * sum(x["wrong"] for x in j["items"]) / len(j["items"])))
        out = {"correct": ok, "explain": it["explain"] if ok or it["wrong"] >= 2 else None, "answer": it["answer"] if it["wrong"] >= 2 else None}
    elif t == "regex":
        r = Z.check_regex(j["validator"], str(body.get("pattern", "")))
        j["last"] = {"pattern": str(body.get("pattern", ""))[:400], **r}
        if r.get("passed"):
            j["done"], j["score"] = True, max(40, 100 - 10 * (j["attempts"] - 1))
            st["regex"] += 1
        out = r
    elif t == "headers":
        r = Z.check_headers(j["case"], body.get("picked"))
        j["done"], j["score"], j["result"] = True, r["score"], r
        out = r
    elif t == "report":
        r = grade_report(j["vuln"], body.get("form") or {})
        j["result"] = r
        if r["score"] >= 60 or j["attempts"] >= 3:
            if not j["done"]:
                st["reports"] += 1
            j["done"] = True
            j["score"] = max(j["score"] or 0, r["score"])
        out = r
    else:
        raise ModeError("This task is checked automatically - do it in the portal.")
    if j["done"]:
        _after_done(j)
    _save()
    out = dict(out)                     # never hand back the stored result itself (it would end up containing itself)
    out["job"] = job_public(j)
    out.update(_progress(s))
    return out


def _triage_why(f):
    if "evidence" in f:
        if f["truth"]:
            return "Real - the evidence proves it."
        return "False positive - " + {"xss_refl_enc": "the input comes back HTML-encoded, so it can't run.",
                                      "sqli_time": "one slow response isn't proof; Repeater shows no injection.",
                                      "traversal_fp": "the server rejects the traversal - it only looked suspicious.",
                                      "admin_exposed": "an admin page that correctly returns 403 isn't a vulnerability.",
                                      "rolecookie": "at this level the server ignores the role cookie.",
                                      "dirlist": "the folder isn't actually listed at this level."}.get(f["id"], "not exploitable here.")
    s = RV.BY_ID[f["snippet"]]
    return ("Real - " if f["truth"] else "False positive - ") + s["explain"]


def grade_report(vuln, form):
    keys = REPORT_KEYS.get(vuln, REPORT_KEYS["any"])
    f = {k: str(form.get(k, "")).strip() for k in ("title", "severity", "url", "steps", "impact", "fix")}
    items = []

    def part(name, mx, field, words, min_len):
        txt = f[field].lower()
        if len(txt) < min_len:
            items.append((name, 0, mx, "Too short - write at least a full sentence."))
            return
        hits = sum(1 for w in words if w in txt)
        pts = mx if not words or hits >= min(2, len(words)) else round(mx * 0.6) if hits else round(mx * 0.3)
        items.append((name, pts, mx, "Good." if pts == mx else "Be more specific - e.g. mention: " + ", ".join(words[:4])))
    part("Title", 15, "title", keys["title"], 8)
    part("Affected URL / parameter", 10, "url", keys["url"], 2)
    part("Steps to reproduce", 25, "steps", keys["steps"], 25)
    part("Impact", 20, "impact", keys["impact"], 25)
    part("Remediation", 20, "fix", keys["fix"], 20)
    sev = f["severity"].lower()
    good = ("critical", "high") if vuln == "cmdi" else ("critical", "high", "medium")
    items.append(("Severity", 10 if sev in good else 4 if sev else 0, 10, "Sensible." if sev in good else f"For this one: {good[0].title()}."))
    score = sum(i[1] for i in items)
    return {"score": score, "items": items, "passed": score >= 60}


def do_hint(body):
    s, j = _find(body.get("key"))
    if s["kind"] == "challenge":
        raise ModeError("No hints in a Challenge. Learn ▸ Lab guides has every walkthrough.")
    if j["type"] not in ("exploit", "flag", "answer") or j["hints"] >= len(j["guide"]):
        raise ModeError("No more hints for this one - ask the mentor.")
    j["hints"] += 1
    _save()
    return job_public(j)


def do_scan(body):
    s, j = _find(body.get("key"))
    if j["type"] != "dast":
        raise ModeError("Not a scanning task.")
    j["findings"] = tools.scan()
    _save()
    return job_public(j)


def _progress(s):
    if s["kind"] == "story":
        return {"mission_complete": all(x["done"] for x in s["jobs"])}
    if s["kind"] == "challenge":
        return {"challenge_complete": all(x["done"] for x in s["jobs"])}
    return {}


# ============================================================================== sessions
def _begin(s):
    d = _load()
    d["session"] = s
    _save()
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
    _portal_for(m["levels"])
    rng = random.Random()
    return _begin({"kind": "story", "ref": mid, "title": f"Mission {mid}: {m['title']}", "jobs": [_job(o, rng) for o in m["objectives"]], "t0": time.time(),
                   "levels": m["levels"]})


def story_finish():
    d = _load()
    s = _sess()
    if s["kind"] != "story":
        raise ModeError("No mission running.")
    _refresh()
    left = [j for j in s["jobs"] if not j["done"]]
    if left:
        raise ModeError(f"{len(left)} objective(s) still to do.")
    mid = s["ref"]
    score = round(sum(j["score"] for j in s["jobs"]) / len(s["jobs"]))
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
    P.intercept_set(False)
    _save()
    return {"score": score, "stars": stars, "xp": xp, "first": first, "debrief": m["debrief"], "title": m["title"], "who": story.PEOPLE[m["who"]],
            "next": ids[i + 1] if i + 1 < len(ids) else None,
            "chapter_done": i + 1 == len(ids) or story.MISSIONS[i + 1]["chapter"] != m["chapter"]}


# Keep this run for "Review last run" (core/review.py) - wraps the finish above without changing it.
_story_finish_raw = story_finish


def story_finish():
    import copy
    from core import review
    s = copy.deepcopy(_sess())
    r = _story_finish_raw()
    review.save("appsec", s["ref"], r, s)
    return r


# ---------------------------------------------------------------- Free Roam
def _free_job(d, s):
    r = d["free"]["rating"]
    rng = random.Random()
    kinds = ["exploit"] * 8 + ["review"] * 4 + ["encode"] * 2 + ["regex"] * 2 + ["headers", "sast"] + (["dast"] if r >= 4 else [])
    recent = d["free"]["recent"][-1:]
    kind = rng.choice([k for k in kinds if k not in recent] or kinds)
    d["free"]["recent"] = (d["free"]["recent"] + [kind])[-8:]
    if kind == "exploit":
        v = rng.choice([v for v in EVENTS if v != "misconfig" or r < 5])
        level = "medium" if v != "misconfig" and rng.random() < min(0.85, max(0.0, (r - 2.5) / 5)) else "low"
        levels = {x: "high" for x in P.VULNS} | {v: level}
        if v == "csrf":
            levels["session"] = "low"
        _portal_for(levels)
        s["levels"] = levels
        evs = EVENTS[v] if v != "access" else (["access_admin"] if level == "low" else ["access_forced_browse"])
        L = learn.LABS[v]
        j = _job({"type": "exploit", "text": f"Find and exploit the {P.VULN_NAMES[v]} weakness (level: {level}). Where to look: {L['where']}.",
                  "events": evs, "guide": L[level] if isinstance(L[level], list) else [L[level]]}, rng)
        j["vuln"], j["level"] = v, level
        return j
    if kind == "review":
        want = max(1, min(4, round(r / 2.5)))
        return _job({"type": "review", "snippet": rng.choice([x["id"] for x in RV.SNIPPETS if abs(x["level"] - want) <= 1])}, rng)
    if kind == "encode":
        return _job({"type": "encode", "n": 3, "level": 1 if r < 3 else 2}, rng)
    if kind == "regex":
        return _job({"type": "regex", "validator": rng.choice([v["id"] for v in Z.VALIDATORS if v["level"] <= max(1, round(r / 2.5))])}, rng)
    if kind == "dast":
        levels = {v: rng.choice(["low", "medium", "high"]) for v in P.VULNS}
        _portal_for(levels)
        s["levels"] = levels
        return _job({"type": "dast"}, rng)
    return _job({"type": kind}, rng)


def free_start():
    d = _load()
    s = {"kind": "free", "ref": "free", "title": "Free Roam", "jobs": [], "t0": time.time(), "levels": {}}
    s["jobs"].append(_free_job(d, s))
    return _begin(s)


def free_next():
    d = _load()
    s = _sess()
    if s["kind"] != "free":
        raise ModeError("Free Roam isn't running.")
    cur = s["jobs"][-1]
    if not cur["done"]:
        d["free"]["attempted"] += 1
        d["free"]["streak"] = 0
        d["free"]["rating"] = round(max(1.0, d["free"]["rating"] - 0.1), 2)
    s["jobs"] = (s["jobs"] + [_free_job(d, s)])[-10:]
    _save()
    return session_view()


# ---------------------------------------------------------------- Challenge (timed bug-bounty sprint)
def challenge_start(tier):
    d = _load()
    tier = int(tier)
    if not 1 <= tier <= d["challenge"]["unlocked"]:
        raise ModeError("That tier is locked - get a B or better on the one before it.")
    name, mins, need, mix, reviews = TIERS[tier - 1]
    rng = random.Random()
    if mix == "low":
        levels = {v: "low" for v in P.VULNS}
    elif mix == "medium":
        levels = {v: "medium" for v in P.VULNS} | {"misconfig": "low"}
    else:
        levels = {v: rng.choice(["low", "medium"]) for v in P.VULNS}
    _portal_for(levels)
    evs = [e for v, es in EVENTS.items() for e in es]
    jobs = [_job({"type": "exploit", "text": f"Find {need} different vulnerability types in the portal - anything you've learned counts.",
                  "events": evs, "need": need, "guide": []}, rng)]
    pool = [x["id"] for x in RV.SNIPPETS if x["level"] >= min(3, 1 + tier // 3)]
    for sid in rng.sample(pool, reviews):
        jobs.append(_job({"type": "review", "snippet": sid}, rng))
    return _begin({"kind": "challenge", "ref": f"tier{tier}", "title": f"Bug bounty sprint - {name}", "tier": tier, "jobs": jobs, "t0": time.time(),
                   "ends": time.time() + mins * 60, "levels": levels})


def challenge_finish():
    d = _load()
    s = _sess()
    if s["kind"] != "challenge":
        raise ModeError("No challenge running.")
    _refresh()
    ex = s["jobs"][0]
    hit, kinds = _hits(ex)
    found = len(kinds)
    exploit_pts = min(100, round(100 * found / ex["need"]))
    rev = s["jobs"][1:]
    rev_pts = round(sum(j["score"] or 0 for j in rev) / len(rev)) if rev else None
    score = exploit_pts if rev_pts is None else round(0.7 * exploit_pts + 0.3 * rev_pts)
    left = max(0, s["ends"] - time.time())
    if found >= ex["need"] and (rev_pts is None or rev_pts >= 70):
        score = min(100, score + round(10 * left / (TIERS[s["tier"] - 1][1] * 60)))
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
    P.intercept_set(False)
    _save()
    return {"tier": tier, "tier_name": TIERS[tier - 1][0], "score": score, "grade": grade, "found": [P.VULN_NAMES.get(k, k) for k in kinds], "need": ex["need"],
            "reviews": rev_pts, "unlocked": ch["unlocked"], "xp": xp, "time_left": round(left)}


def practice_start():
    _portal_for({})
    return _begin({"kind": "practice", "ref": "sandbox", "title": "Practice sandbox", "jobs": [], "t0": time.time(), "levels": {}})


# ============================================================================== views
def session_view():
    P.start()
    _refresh()
    d = _load()
    s = d["session"]
    out = {"portal": P.public_state()}
    if not s:
        out["session"] = None
        return out
    out["session"] = {"kind": s["kind"], "ref": s["ref"], "title": s["title"]}
    out["jobs"] = [job_public(j) for j in s["jobs"]]
    if s["kind"] == "story":
        m = story.BY_ID[s["ref"]]
        out["mission"] = {"id": m["id"], "chapter": m["chapter"], "title": m["title"], "who": story.PEOPLE[m["who"]], "brief": m["brief"],
                          "learn": [a for a in learn.catalog()["articles"] if a["id"] in m["learn"]], "complete": all(j["done"] for j in s["jobs"])}
    elif s["kind"] == "free":
        f = d["free"]
        out["free"] = {"rating": f["rating"], "level": LEVEL_NAMES[max(1, min(10, round(f["rating"])))], "streak": f["streak"], "solved": f["solved"]}
    elif s["kind"] == "challenge":
        out["challenge"] = {"tier": s["tier"], "tier_name": TIERS[s["tier"] - 1][0], "remaining": max(0, round(s["ends"] - time.time()))}
    return out


def hub():
    d = _load()
    ok = P.start()
    done = d["story"]["done"]
    chapters = []
    for n, title, blurb in story.CHAPTERS:
        ms = []
        for m in story.MISSIONS:
            if m["chapter"] == n:
                st = done.get(m["id"])
                ms.append({"id": m["id"], "title": m["title"], "status": "done" if st else ("open" if _unlocked(m["id"]) else "locked"), "stars": st["stars"] if st else 0})
        chapters.append({"n": n, "title": title, "blurb": blurb, "missions": ms, "complete": all(x["status"] == "done" for x in ms)})
    f = d["free"]
    s = d["session"]
    return {"xp": d["xp"], "rank": rank(d["xp"]), "chapters": chapters, "portal_ok": ok, "origin": P.ORIGIN,
            "free": {"rating": f["rating"], "level": LEVEL_NAMES[max(1, min(10, round(f["rating"])))], "solved": f["solved"], "best_streak": f["best_streak"]},
            "challenge": {"unlocked": d["challenge"]["unlocked"], "best": d["challenge"]["best"],
                          "tiers": [{"n": i + 1, "name": t[0], "minutes": t[1], "need": t[2], "mix": t[3], "reviews": t[4]} for i, t in enumerate(TIERS)]},
            "session": {"kind": s["kind"], "title": s["title"]} if s else None, "stats": d["stats"]}


def leave():
    d = _load()
    s = d["session"]
    if s and s["kind"] == "challenge":
        return {"result": challenge_finish()}
    d["session"] = None
    P.intercept_set(False)
    _save()
    return {"ok": True}


def tick():
    _count_time()
    _refresh()
    d = _load()
    s = d["session"]
    out = {"events": [e["name"] for e in P.events()], "intercepted": len(P.intercept_list()), "history": P.HISTORY[-1]["id"] if P.HISTORY else 0}
    if s:
        out["done"] = [j["key"] for j in s["jobs"] if j["done"]]
        if s["kind"] == "challenge":
            left = s["ends"] - time.time()
            out["remaining"] = max(0, round(left))
            if left <= 0:
                out["challenge_over"] = challenge_finish()
    _save()
    return out


# ============================================================================== API
def api(action, body):
    with _lock:
        try:
            return _api(action, body)
        except (tools.ToolError, ValueError) as e:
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
    if action == "submit":
        return do_submit(body)
    if action == "hint":
        return do_hint(body)
    if action == "scan_job":
        return do_scan(body)
    # ---- portal & proxy
    if action == "portal":
        P.start()
        return P.public_state()
    if action == "levels":
        s = _load()["session"]
        if not s or s["kind"] != "practice":
            raise ModeError("Levels can only be changed in the Practice sandbox (missions set them).")
        P.set_levels(body.get("levels") or {})
        return P.public_state()
    if action == "portal_reset":
        s = _load()["session"]
        if not s or s["kind"] != "practice":
            raise ModeError("Reset the portal from the Practice sandbox.")
        P.reset(dict(P.STATE["levels"]))
        return P.public_state()
    if action == "history":
        since = int(body.get("since", 0))
        return {"items": [{k: h[k] for k in ("id", "t", "method", "url", "status", "length", "mime", "source", "ms", "params")} for h in P.HISTORY if h["id"] > since][-400:]}
    if action == "history_item":
        h = next((x for x in P.HISTORY if x["id"] == int(body.get("id"))), None)
        if not h:
            raise ModeError("That request is no longer in the history.")
        return h
    if action == "history_clear":
        P.HISTORY.clear()
        return {"ok": True}
    if action == "intercept":
        if "on" in body:
            P.intercept_set(bool(body["on"]))
        return {"on": P.INTERCEPT["on"], "queue": P.intercept_list()}
    if action == "intercept_act":
        P.intercept_act(str(body.get("id")), "drop" if body.get("action") == "drop" else "forward", body.get("raw"))
        return {"on": P.INTERCEPT["on"], "queue": P.intercept_list()}
    if action == "repeat":
        return tools.repeat(str(body.get("raw", "")))
    if action == "intruder":
        words = body.get("payloads")
        if isinstance(words, str):
            words = words.splitlines()
        return tools.intruder(str(body.get("raw", "")), [str(w) for w in (words or [])], str(body.get("grep", "")))
    if action == "wordlists":
        return {"lists": tools.WORDLISTS}
    if action == "decode":
        return {"out": tools.decode(str(body.get("op")), str(body.get("text", "")), str(body.get("secret", "")))}
    if action == "jwt_crack":
        words = body.get("words") or tools.WORDLISTS["jwt secrets"]
        if isinstance(words, str):
            words = words.split()
        return tools.jwt_crack(str(body.get("token", "")), words)
    if action == "scan":
        s = _load()["session"]
        if not s or s["kind"] != "practice":
            raise ModeError("The free scanner runs in the Practice sandbox. In missions, scanning is part of a task.")
        return {"findings": [{k: v for k, v in f.items() if k != "truth"} for f in tools.scan()]}
    if action == "exploit_get":
        return {"html": P.EXPLOIT["html"], "url": P.ATTACKER}
    if action == "exploit_set":
        P.EXPLOIT["html"] = str(body.get("html", ""))[:50000]
        return {"ok": True, "url": P.ATTACKER}
    # ---- learning & drills (no session needed)
    if action == "learn_catalog":
        c = learn.catalog()
        c["vuln_names"] = P.VULN_NAMES
        return c
    if action == "learn_article":
        return learn.article(str(body.get("id")))
    if action == "learn_lab":
        v = str(body.get("vuln"))
        return {"vuln": v, "name": P.VULN_NAMES[v], **learn.LABS[v]}
    if action == "learn_mission":
        m = story.BY_ID[str(body.get("id"))]
        return {"id": m["id"], "title": m["title"], "brief": m["brief"], "who": story.PEOPLE[m["who"]], "levels": m["levels"],
                "objectives": [{"type": o["type"], "text": o.get("text") or ("Code review: " + RV.BY_ID[o["snippet"]]["title"] if o["type"] == "review" else
                                                                           {"sast": "Triage SAST findings", "dast": "Scan and triage", "encode": "Decoder drills",
                                                                            "regex": "Validation regex", "headers": "Header review", "report": "Write the finding"}.get(o["type"], o["type"])),
                                "guide": o.get("guide", [])} for o in m["objectives"]]}
    if action == "review_list":
        return {"snippets": [{"id": x["id"], "title": x["title"], "lang": x["lang"], "level": x["level"]} for x in RV.SNIPPETS]}
    if action == "review_get":
        return {k: v for k, v in RV.public(str(body.get("id"))).items() if not k.startswith("_")}
    if action == "review_check":
        return RV.grade(str(body.get("id")), body.get("lines"), body.get("cls"), int(body.get("fix", -1)))
    if action == "regex_list":
        return {"validators": [{"id": v["id"], "title": v["title"], "rule": v["rule"], "level": v["level"], "accept": v["accept"][:3], "reject": v["reject"][:3]}
                               for v in Z.VALIDATORS]}
    if action == "regex_check":
        return Z.check_regex(str(body.get("id")), str(body.get("pattern", "")))
    if action == "shutdown":
        P.stop()
        if _data:
            _save()
        return {"ok": True}
    raise ModeError("Unknown action.")


# ============================================================================== shell hooks
def stats():
    with _lock:
        d = _load()
        st = d["stats"]
        f = d["free"]
        graded = st["reviews"] + st["triaged"]
        acc = round(100 * (st["review_score"] / 100 + st["triage_right"]) / graded, 1) if graded else 0
        return {"xp": d["xp"], "rank": rank(d["xp"])["name"], "minutes": round(d["minutes"]), "completed": len(d["story"]["done"]),
                "completed_label": "story missions", "total_missions": len(story.MISSIONS), "graded": graded, "accuracy": acc,
                "extra": {"Exploits landed": st["exploits"], "Flags found": st["flags"], "Code reviews": st["reviews"], "Findings triaged": st["triaged"],
                          "Validation regexes": st["regex"], "Findings written": st["reports"], "Vulnerability types exploited": len(st["vulns"]),
                          "Free Roam level": f"{f['rating']} ({LEVEL_NAMES[max(1, min(10, round(f['rating'])))]})",
                          "Challenge tier unlocked": f"{d['challenge']['unlocked']} / {len(TIERS)}"}}


def persona():
    return """You are Elena Vasquez, Application Security Lead at Brightwater Utilities, mentoring a complete beginner inside an AppSec training
simulator. They attack a deliberately vulnerable practice portal running on their own PC (http://127.0.0.1:8767) through a built-in Burp-style
proxy (Browser, HTTP history, Intercept, Repeater, Intruder, Decoder with JWT tools, Scanner, Exploit server on 127.0.0.1:8768), review
code for vulnerabilities (SAST), triage scanner findings (DAST) and write findings. Each vulnerability has a level: low (wide open),
medium (a naive filter you can bypass) and high (fixed properly).
Teach the concept and the WHY, point to the exact request, parameter or line, and give the next small step. For graded tasks guide them
toward the answer rather than handing it over, unless they're clearly stuck - then walk through it step by step. Always also explain how
to FIX the issue (secure coding). When relevant, remind them to only ever test systems they are authorized to test."""


def mentor_context(ctx):
    with _lock:
        d = _load()
        s = d.get("session")
        parts = [("Portal levels: " + ", ".join(f"{k}={v}" for k, v in P.STATE.get("levels", {}).items())) if P.STATE else "Portal not started."]
        if P.STATE:
            parts.append("Attacks that have succeeded so far: " + (", ".join(e["name"] for e in P.events()) or "none"))
        if not s:
            parts.append("Nothing running - they're on AppSec Home or in Learn.")
        else:
            parts.append(f"Running: {s['title']} ({s['kind']}).")
            for j in s["jobs"]:
                if not j["done"]:
                    parts.append(f"Open task: {_title(j)}")
                    if s["kind"] != "challenge" and (j.get("guide") or j.get("answers")):
                        parts.append(K.block(list(j.get("guide") or []) + ([K.qa(j.get("text") or _title(j), j["answers"][0])] if j.get("answers") else [])))
                    if j["type"] == "review":
                        sn = RV.BY_ID[j["snippet"]]
                        parts.append(f"Code under review:\n{sn['code']}")
                        if s["kind"] != "challenge":
                            parts.append(K.block([K.qa("What's wrong with this code", sn["cls"])]))
        for k in ("screen", "request", "response", "selection"):
            if ctx.get(k):
                parts.append(f"{k.title()} they're looking at:\n{str(ctx[k])[:4000]}")
        return "\n\n".join(parts)


def selftest():
    fails = 0
    probe = [("POST", "/login", {"Content-Type": "application/x-www-form-urlencoded"}, "username=admin%27--&password=x", "sqli_login"),
             ("GET", "/download?file=../config.php", {}, "", "traversal"), ("GET", "/tools/ping?host=1.1.1.1%3Bid", {}, "", "cmdi"),
             ("GET", "/fetch?url=http://169.254.169.254/latest/meta-data/iam/security-credentials/portal-role", {}, "", "ssrf"),
             ("GET", "/goto?url=https://evil.example", {}, "", "open_redirect"), ("GET", "/debug", {}, "", "debug_page")]
    P.reset({v: "low" for v in P.VULNS}, seed=1)
    for m, t, h, b, ev in probe:
        P.dispatch(P.Req(m, t, h, b), "selftest")
        if ev not in [e["name"] for e in P.events()]:
            print(f"  FAIL portal: {ev} not detected at low")
            fails += 1
    P.reset({v: "high" for v in P.VULNS}, seed=1)
    for m, t, h, b, ev in probe:
        P.dispatch(P.Req(m, t, h, b), "selftest")
    if P.events():
        print("  FAIL portal: attacks succeed at high: " + ", ".join(e["name"] for e in P.events()))
        fails += 1
    print("  Practice portal: low/high levels ok" if not fails else "  Practice portal: problems above")
    for s in RV.SNIPPETS:
        g = RV.grade(s["id"], s["lines"], s["cls"], RV.public(s["id"])["fixes"].index(next(f[0] for f in s["fixes"] if f[1])))
        if g["score"] != 100:
            print(f"  FAIL review {s['id']}")
            fails += 1
    for v in Z.VALIDATORS:
        if not Z.check_regex(v["id"], v["sample"]).get("passed"):
            print(f"  FAIL validator {v['id']}")
            fails += 1
    rng = random.Random(4)
    for _ in range(30):
        q = Z.encoding(rng, 2)
        if not Z.check_encoding(q, q["answer"]):
            print("  FAIL encoding puzzle", q["kind"])
            fails += 1
    print(f"  Code review: {len(RV.SNIPPETS)} snippets · validators: {len(Z.VALIDATORS)} · encoding puzzles ok")
    for m in story.MISSIONS:
        for o in m["objectives"]:
            if (o["type"] == "review" and o["snippet"] not in RV.BY_ID) or (o["type"] == "regex" and o["validator"] not in Z.VAL_BY_ID):
                print(f"  FAIL mission {m['id']}")
                fails += 1
        for lid in m["learn"]:
            if lid not in [a["id"] for a in learn.ARTICLES]:
                print(f"  FAIL mission {m['id']} lesson {lid}")
                fails += 1
    print(f"  Story: {len(story.MISSIONS)} missions ok")
    P.HISTORY.clear()
    P.reset()
    return fails
