"""Digital Forensics mode: the Bayside County Sheriff's Office Digital Evidence Unit.

Real FAT16 disk images of seized devices (deleted files, carving leftovers, EXIF/GPS photos, Office/PDF metadata, Chrome
history, mailboxes, renamed files, hash-set matches), an in-game Autopsy, and Real tool mode that hands the evidence to
the real Autopsy. Sessions: story · free (endless, adaptive) · challenge (timed) · file (open your own FAT image).
"""
import base64
import hashlib
import os
import random
import re
import subprocess
import threading
import time
from collections import OrderedDict

from core import coachkey as K, store
from . import analyze as AN, cases as C, learn as LN, story as ST

META = {"id": "forensics", "name": "Digital Forensics", "icon": "🔍"}
_lock = threading.RLock()
_data = None
RANKS = [(0, "Evidence Technician Trainee"), (300, "Evidence Technician"), (1000, "Digital Forensic Examiner I"), (2500, "Digital Forensic Examiner II"),
         (4500, "Senior Examiner"), (7500, "Lab Lead"), (12000, "Unit Supervisor")]
TIERS = [("Intake shift", 2, 1, 16, True), ("Busy docket", 2, 2, 18, True), ("Search warrant day", 3, 2, 25, True), ("Court deadline", 3, 2, 22, False),
         ("Major case", 3, 3, 26, False)]
FREE_POOL = [k for k in C.CASES if k not in ("orientation",)]


class ModeError(Exception):
    pass


def _load():
    global _data
    if _data is None:
        d = store.load("forensics")
        d.setdefault("xp", 0)
        d.setdefault("minutes", 0.0)
        d.setdefault("last_seen", time.time())
        d.setdefault("story", {"done": {}})
        d.setdefault("free", {"rating": 10, "cases": 0, "answered": 0, "correct": 0, "recent": []})
        d.setdefault("chal", {"unlocked": 1, "best": {}})
        d.setdefault("stats", {"cases": 0, "questions": 0, "correct": 0, "deleted_found": 0, "carved": 0, "keyword": 0, "hashsets": 0, "tags": 0,
                               "verified": 0, "realtool": 0, "reports": 0})
        d.setdefault("drills", [])
        d.setdefault("session", None)
        _data = d
    return _data


def _save():
    store.save("forensics", _data)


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


# ================================================================================= case cache
_cache = OrderedDict()


def _key(case):
    return (case["case"], case["seed"], case["level"], tuple(sorted((case.get("kw") or {}).items())), case.get("file"))


def load_case(case):
    k = _key(case)
    if k in _cache:
        _cache.move_to_end(k)
        return _cache[k]
    if case["case"] == "file":
        with open(case["file"], "rb") as f:
            img = f.read()
        try:
            eng = AN.Case(img, os.path.basename(case["file"]))
        except (ValueError, IndexError, Exception) as e:      # noqa: BLE001 - any parse failure is a user-facing message
            raise ModeError(f"That image couldn't be read as FAT ({e.__class__.__name__}). The lab reads FAT12/16 images (raw .dd/.img).")
        out = {"title": case.get("title", "Your image"), "brief": "Your own image - no questions, just the tools.", "questions": [], "notes": {}, "tags": [],
               "hashset": None, "keywords": [], "md5": eng.md5, "sha256": eng.sha256, "name": os.path.basename(case["file"]), "cat": "", "label": eng.fs.vol_label}
    else:
        out = C.build(case["case"], case["seed"], case["level"], **(case.get("kw") or {}))
        eng = AN.Case(out["image"], out["name"])
        out = {k: v for k, v in out.items() if k != "image"}
    _cache[k] = (out, eng)
    if len(_cache) > 4:
        _cache.popitem(last=False)
    return _cache[k]


# ================================================================================= grading
def _norm(s):
    return re.sub(r"\s+", " ", str(s).strip().strip('"').strip("'").strip()).lower()


def grade(q, given):
    g = str(given or "").strip()
    if not g:
        return False
    k, ans = q["kind"], q["answer"]
    if k == "int":
        try:
            v = int(float(re.sub(r"[,\s_$]", "", g)))
        except ValueError:
            return False
        return any(abs(v - int(a)) <= int(q.get("tol") or 0) for a in ans)
    if k == "prefix8":
        h = re.sub(r"[^0-9a-f]", "", g.lower())
        return len(h) >= 8 and any(str(a).lower().startswith(h) for a in ans)
    if k == "date":
        m = re.search(r"(\d{4})[-/.:](\d{1,2})[-/.:](\d{1,2})", g) or None
        if not m:
            m2 = re.search(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", g)
            if not m2:
                return False
            y, mo, d = m2.group(3), m2.group(1), m2.group(2)
        else:
            y, mo, d = m.groups()
        return any(f"{int(y):04d}-{int(mo):02d}-{int(d):02d}" == a for a in ans)
    if k == "choice":
        return g in [str(a) for a in ans]
    n = _norm(g)
    return any(n == _norm(a) for a in ans)


def score_q(q, rec, hints, cost):
    if not rec or not rec.get("ok"):
        return 0
    return max(int(q["pts"] * 0.3), q["pts"] - 3 * max(0, rec["tries"] - 1) - cost * hints)


# ================================================================================= sessions
def _case(case, seed, level, kw=None, qids=None):
    return {"case": case, "seed": int(seed), "level": int(level), "kw": kw or {}, "qids": qids, "tags": [], "hashsets": {}, "verified": False}


def new_session(kind, ref, title, cases, skills=(), minutes=None, hints=True, real=False):
    return {"kind": kind, "ref": ref, "title": title, "cases": cases, "ci": 0, "answers": {}, "hints": {}, "skills": list(skills), "skills_done": {},
            "events": [], "started": time.time(), "ends": time.time() + minutes * 60 if minutes else None, "allow_hints": hints, "real": bool(real)}


def story_seed(mid, m):
    return 5000 + sum(ord(c) for c in mid) * 11 + m["seed_base"]


def case_questions(s, ci=None):
    ci = s["ci"] if ci is None else ci
    case = s["cases"][ci]
    if case["case"] == "file":
        return []
    out, _e = load_case(case)
    qs = out["questions"]
    if case.get("qids"):
        by = {q["id"]: q for q in qs}
        qs = [by[x] for x in case["qids"] if x in by]
    return qs


def qkey(s, qid, ci=None):
    return f"{s['ci'] if ci is None else ci}:{qid}"


def hint_cost(s):
    return 5 if s["kind"] == "challenge" else 3


def tag_targets(s, ci=None):
    case = s["cases"][s["ci"] if ci is None else ci]
    out, _e = load_case(case)
    return set(out.get("tags") or [])


def summary(s):
    earned = total = done = alln = 0
    for ci in range(len(s["cases"])):
        for q in case_questions(s, ci):
            k = qkey(s, q["id"], ci)
            rec = s["answers"].get(k)
            total += q["pts"]
            earned += score_q(q, rec, s["hints"].get(k, 0), hint_cost(s))
            alln += 1
            done += 1 if rec and (rec.get("ok") or rec.get("revealed")) else 0
    for sk in s["skills"]:
        total += 10
        alln += 1
        if s["skills_done"].get(sk["id"]):
            earned += 10
            done += 1
    return {"earned": earned, "total": total, "pct": round(100 * earned / total) if total else 100, "done": done, "all": alln, "complete": done >= alln}


def event(s, act, d=None):
    if act not in s["events"]:
        s["events"].append(act)
    for sk in s["skills"]:
        if sk["type"] == "ACT" and sk["act"] == act:
            s["skills_done"][sk["id"]] = True
    if d is not None:
        key = {"deleted": "deleted_found", "carved": "carved", "keyword": "keyword", "regex": "keyword", "hashset": "hashsets", "verify": "verified",
               "realtool": "realtool"}.get(act)
        if key:
            d["stats"][key] += 1


def check_tags(s):
    case = s["cases"][s["ci"]]
    targets = tag_targets(s)
    tagged = {t["path"].lstrip("/") for t in case["tags"]}
    ok = bool(targets) and targets <= tagged and not (tagged - targets)
    for sk in s["skills"]:
        if sk["type"] == "TAG":
            s["skills_done"][sk["id"]] = ok
    return {"needed": len(targets), "right": len(targets & tagged), "extra": len(tagged - targets), "ok": ok}


# ================================================================================= hub / view
def hub():
    d = _load()
    done = d["story"]["done"]
    chapters, unlocked = [], True
    for ch in ST.CHAPTERS:
        ms = []
        for m in ST.MISSIONS:
            if m["chapter"] != ch["n"]:
                continue
            rec = done.get(m["id"])
            status = "done" if rec else ("open" if unlocked else "locked")
            if not rec:
                unlocked = False
            ms.append({"id": m["id"], "title": m["title"], "status": status, "stars": rec["stars"] if rec else 0})
        chapters.append({**ch, "missions": ms, "complete": all(x["status"] == "done" for x in ms)})
    s = d["session"]
    f = d["free"]
    return {"xp": d["xp"], "rank": rank(d["xp"]), "minutes": round(d["minutes"]), "chapters": chapters,
            "free": {**f, "level": "Beginner" if f["rating"] < 35 else "Intermediate" if f["rating"] < 70 else "Advanced"},
            "chal": {"unlocked": d["chal"]["unlocked"], "best": d["chal"]["best"],
                     "tiers": [{"n": i + 1, "name": t[0], "cases": t[1], "minutes": t[3], "hints": t[4]} for i, t in enumerate(TIERS)]},
            "session": {"kind": s["kind"], "title": s["title"]} if s else None, "tools": tool_status(), "stats": d["stats"],
            "drills": list(reversed(d["drills"]))[:8], "drill_kinds": {k: {"title": v[0], "desc": v[1]} for k, v in LN.DRILLS.items()}}


def _check_clock():
    d = _load()
    s = d.get("session")
    if s and s.get("ends") and time.time() > s["ends"]:
        d["_last_result"] = finish(forced=True)


def view():
    d = _load()
    _check_clock()
    s = d.get("session")
    if not s:
        return {"session": None, "ended": d.pop("_last_result", None)}
    case = s["cases"][s["ci"]]
    out, eng = load_case(case)
    qs = []
    for q in case_questions(s):
        k = qkey(s, q["id"])
        rec = s["answers"].get(k)
        hu = s["hints"].get(k, 0)
        done = bool(rec and (rec.get("ok") or rec.get("revealed")))
        item = {"id": q["id"], "q": q["q"], "kind": q["kind"], "choices": q.get("choices"), "pts": q["pts"], "done": done, "ok": bool(rec and rec.get("ok")),
                "revealed": bool(rec and rec.get("revealed")), "tries": rec.get("tries", 0) if rec else 0, "given": rec.get("given") if rec else None,
                "hints_total": len(q["hints"]) if s["allow_hints"] else 0, "hints": q["hints"][:hu], "earned": rec.get("pts", 0) if rec else 0}
        if done:
            item["answer"] = q["answer"][0]
            item["explain"] = q.get("explain", "")
        qs.append(item)
    res = {"session": {"kind": s["kind"], "ref": s["ref"], "title": s["title"], "real": s["real"], "ci": s["ci"], "ncases": len(s["cases"]),
                       "allow_hints": s["allow_hints"], "events": s["events"]},
           "case": {"title": out["title"], "brief": out["brief"], "notes": out.get("notes", {}), "name": out["name"], "cat": out.get("cat", ""),
                    "hashset": {"name": out["hashset"]["name"], "count": len(out["hashset"]["md5s"])} if out.get("hashset") else None,
                    "keywords": out.get("keywords", []), "verified": case.get("verified"), "tags": case["tags"], "hashsets": list(case["hashsets"])},
           "volume": eng.volume(), "questions": qs, "summary": summary(s),
           "skills": [{"id": k["id"], "type": k["type"], "text": k["text"], "hint": k.get("hint", ""), "done": bool(s["skills_done"].get(k["id"]))} for k in s["skills"]]}
    if s["kind"] == "story":
        m = ST.BY_ID[s["ref"]]
        res["mission"] = {"id": m["id"], "brief": m["brief"], "learn": m["learn"], "guide": m["guide"]}
    if any(sk["type"] == "TAG" for sk in s["skills"]):
        res["tagcheck"] = check_tags(s)
    if s.get("ends"):
        res["clock"] = {"remaining": max(0, int(s["ends"] - time.time()))}
    if s["kind"] == "challenge":
        res["cases"] = [{"i": i, "done": sum(1 for q in case_questions(s, i) if (s["answers"].get(qkey(s, q["id"], i)) or {}).get("ok")
                                             or (s["answers"].get(qkey(s, q["id"], i)) or {}).get("revealed")), "total": len(case_questions(s, i))}
                        for i in range(len(s["cases"]))]
    return res


# ================================================================================= actions
def start(body):
    d = _load()
    cur = d.get("session")
    if cur and cur["kind"] == "challenge":
        raise ModeError("A challenge is running - finish it first.")
    kind = str(body.get("kind"))
    real = bool(body.get("real"))
    rng = random.Random()
    if kind == "story":
        mid = str(body.get("id"))
        if mid not in ST.BY_ID:
            raise ModeError("Unknown mission.")
        st = next((m["status"] for c in hub()["chapters"] for m in c["missions"] if m["id"] == mid), "locked")
        if st == "locked":
            raise ModeError("Finish the earlier missions first.")
        m = ST.BY_ID[mid]
        s = new_session("story", mid, m["title"], [_case(m["case"], story_seed(mid, m), m["level"], m["kw"], m["qs"])], m["skills"], real=real)
    elif kind == "free":
        f = d["free"]
        lv = 1 if f["rating"] < 35 else 2 if f["rating"] < 70 else 3
        pool = [k for k in FREE_POOL if k not in f["recent"][-4:] and C.CASES[k][2] <= lv + (1 if f["rating"] > 25 else 0)]
        name = rng.choice(pool or FREE_POOL)
        f["recent"] = (f["recent"] + [name])[-8:]
        s = new_session("free", name, "Free Roam", [_case(name, rng.randint(1, 10 ** 9), lv)], real=real)
    elif kind == "challenge":
        tier = int(body.get("tier", 1))
        if not 1 <= tier <= d["chal"]["unlocked"]:
            raise ModeError("That tier is locked - get a B or better on the one before it.")
        name, n, lv, minutes, hints = TIERS[tier - 1]
        picks = rng.sample([k for k in FREE_POOL if k not in ("integrity",)], n)
        s = new_session("challenge", str(tier), f"Challenge - {name}", [_case(x, rng.randint(1, 10 ** 9), lv) for x in picks], minutes=minutes, hints=hints, real=real)
    else:
        raise ModeError("Unknown kind.")
    d["session"] = s
    d.pop("_last_result", None)
    _save()
    return view()


def answer(body):
    d = _load()
    _check_clock()
    s = d.get("session")
    if not s:
        raise ModeError("Time's up - the run has ended.")
    qid = str(body.get("qid"))
    q = next((x for x in case_questions(s) if x["id"] == qid), None)
    if not q:
        raise ModeError("Unknown question.")
    k = qkey(s, qid)
    rec = s["answers"].setdefault(k, {"tries": 0})
    if rec.get("ok") or rec.get("revealed"):
        return {"ok": rec.get("ok", False), "already": True}
    given = str(body.get("answer", ""))[:300]
    rec["tries"] += 1
    rec["given"] = given
    ok = grade(q, given)
    d["stats"]["questions"] += 1
    if ok:
        rec["ok"] = True
        rec["pts"] = score_q(q, rec, s["hints"].get(k, 0), hint_cost(s))
        d["stats"]["correct"] += 1
    elif s["kind"] == "challenge" and rec["tries"] >= 2:
        rec["revealed"] = True
        rec["pts"] = 0
    r = {"ok": ok, "tries": rec["tries"]}
    if ok or rec.get("revealed"):
        r["answer"] = q["answer"][0]
        r["explain"] = q.get("explain", "")
    return r


def finish(forced=False):
    d = _load()
    s = d.get("session")
    if not s:
        raise ModeError("Nothing is open.")
    sm = summary(s)
    res = {"kind": s["kind"], "title": s["title"], **sm}
    gain = 0
    if s["kind"] == "story":
        if not sm["complete"] and not forced:
            raise ModeError(f"{sm['all'] - sm['done']} item(s) still open.")
        mid = s["ref"]
        prev = d["story"]["done"].get(mid)
        first = prev is None
        stars = 3 if sm["pct"] >= 90 else 2 if sm["pct"] >= 70 else 1
        if first or sm["pct"] > prev.get("pct", 0):
            d["story"]["done"][mid] = {"pct": sm["pct"], "stars": stars, "t": time.time()}
        gain = sm["pct"] * 2 if first else sm["pct"] // 4
        m = ST.BY_ID[mid]
        i = ST.MISSIONS.index(m)
        res.update(stars=stars, first=first, debrief=m["debrief"], next=ST.MISSIONS[i + 1]["id"] if i + 1 < len(ST.MISSIONS) else None)
    elif s["kind"] == "free":
        f = d["free"]
        f["cases"] += 1
        f["answered"] += sm["all"]
        f["correct"] += sm["done"]
        delta = round((sm["pct"] / 100 - 0.65) * 18)
        f["rating"] = max(1, min(100, f["rating"] + delta))
        gain = sm["earned"] // 2
        res.update(rating=f["rating"], delta=delta)
    elif s["kind"] == "challenge":
        tier = int(s["ref"])
        g = "A" if sm["pct"] >= 90 else "B" if sm["pct"] >= 80 else "C" if sm["pct"] >= 70 else "D" if sm["pct"] >= 60 else "F"
        best = d["chal"]["best"].get(str(tier))
        if not best or sm["pct"] > best["pct"]:
            d["chal"]["best"][str(tier)] = {"pct": sm["pct"], "grade": g}
        if g in ("A", "B") and tier == d["chal"]["unlocked"] and tier < len(TIERS):
            d["chal"]["unlocked"] = tier + 1
            res["unlocked"] = tier + 1
        gain = sm["earned"]
        res.update(grade=g, tier=tier, forced=forced)
    d["xp"] += gain
    if s["kind"] != "file":
        d["stats"]["cases"] += 1
    res["xp"] = gain
    res["review"] = []
    for ci in range(len(s["cases"])):
        for q in case_questions(s, ci):
            rec = s["answers"].get(qkey(s, q["id"], ci)) or {}
            res["review"].append({"q": q["q"], "ok": bool(rec.get("ok")), "given": rec.get("given"), "answer": q["answer"][0], "explain": q.get("explain", "")})
    d["session"] = None
    _save()
    return res


# Keep each story run for "Review last run" (core/review.py) - wraps the finish above without changing it.
_finish_raw = finish


def finish(forced=False):
    import copy
    from core import review
    s = copy.deepcopy(_load().get("session"))
    r = _finish_raw(forced)
    if s and s.get("kind") == "story":
        review.save("forensics", s["ref"], r, s)
    return r


# ================================================================================= real tools
def tool_status():
    from core import realtools
    a = realtools.autopsy()
    return {"autopsy": a["path"], "autopsy_ok": a["found"], "autopsy_where": a["where"], "windows": os.name == "nt",
            "downloads": realtools.DOWNLOADS}


def evidence_folder(s):
    case = s["cases"][s["ci"]]
    out, eng = load_case(case)
    base = store.mode_dir("forensics", "evidence", re.sub(r"[^A-Za-z0-9_-]", "_", out["name"].rsplit(".", 1)[0]))
    img_path = os.path.join(base, out["name"])
    if case["case"] == "file":
        return case["file"], os.path.dirname(case["file"])
    if not os.path.isfile(img_path):
        with open(img_path, "wb") as f:
            f.write(eng.img)
        with open(img_path + ".md5.txt", "w") as f:
            f.write(f"{out['md5']}  {out['name']}\n")
        with open(img_path + ".sha256.txt", "w") as f:
            f.write(f"{out['sha256']}  {out['name']}\n")
        n = out.get("notes") or {}
        lines = [f"CASE NOTES - {n.get('case', '')}", "", f"Item:        {n.get('item', '')}", f"Offense:     {n.get('offence', '')}",
                 f"Suspect:     {n.get('suspect', '')}", f"Seized:      {n.get('seized', '')}", f"Requested by: {n.get('requesting', '')}",
                 f"Examiner:    {n.get('examiner', '')}", "", n.get("extra", ""), "", f"Image file:  {out['name']}",
                 f"MD5:         {n.get('acq_md5') or out['md5']}" + ("  (as recorded in the acquisition log)" if n.get("acq_md5") else ""),
                 f"SHA-256:     {out['sha256'] if not n.get('acq_md5') else '(not recorded)'}", "",
                 "Training evidence generated by Security Simulator. All people, places and data are invented."]
        with open(os.path.join(base, "case_notes.txt"), "w") as f:
            f.write("\n".join(lines) + "\n")
        if out.get("hashset"):
            with open(os.path.join(base, out["hashset"]["name"] + "_hashset.txt"), "w") as f:
                f.write(out["hashset"]["text"])
        if out.get("keywords"):
            with open(os.path.join(base, "keyword_list.txt"), "w") as f:
                f.write("\n".join(out["keywords"]) + "\n")
    return img_path, base


def open_autopsy(s):
    ts = tool_status()
    if not ts["autopsy_ok"]:
        raise ModeError(f"Autopsy wasn't found at {ts['autopsy']}. Set the path in Digital Forensics → Real tools.")
    img, base = evidence_folder(s)
    try:
        subprocess.Popen([ts["autopsy"]], cwd=os.path.dirname(ts["autopsy"]), close_fds=True)
    except OSError as e:
        raise ModeError(f"Couldn't start Autopsy ({e}).")
    if os.name == "nt":
        subprocess.Popen(["explorer", os.path.normpath(base)])
    return {"image": img, "folder": base}


# ================================================================================= dispatcher
READONLY = {"hub", "view", "tree", "list", "content", "results", "counts", "timeline", "learn", "learn_catalog", "guide", "tools", "notes"}


def api(action, body):
    with _lock:
        d = _load()
        _count_time()
        r = _api(action, body, d)
        if action not in READONLY:
            _save()
        return r


def _api(action, body, d):
    if action == "shutdown":
        return {"ok": True}
    if action == "hub":
        return hub()
    if action == "view":
        return view()
    if action == "start":
        return start(body)
    if action == "tools":
        return tool_status()
    if action == "tools_set":
        v = str(body.get("autopsy_path", "") or "").strip().strip('"')
        if v and os.path.basename(v).lower() not in ("autopsy64.exe", "autopsy.exe", "autopsy"):
            raise ModeError("That path must point at autopsy64.exe.")
        st = store.settings()
        st["autopsy_path"] = v
        store._write_json(os.path.join(store.SAVE_DIR, "settings.json"), st)
        return tool_status()
    if action == "learn_catalog":
        return LN.catalog()
    if action == "learn":
        if str(body.get("id")) not in LN.LESSONS:
            raise ModeError("Unknown lesson.")
        return LN.lesson(str(body.get("id")))
    if action == "guide":
        return guide(str(body.get("id")))
    if action.startswith("drill_"):
        return drill(action[6:], body, d)
    if action == "upload":
        return upload(body, d)
    if action == "leave":
        s = d.get("session")
        res = finish(forced=True) if s and s["kind"] == "challenge" else None
        d["session"] = None
        return {"ok": True, "result": res}

    s = d.get("session")
    if not s:
        raise ModeError("No case is open. Start one from the Digital Forensics home page.")
    case = s["cases"][s["ci"]]
    out, eng = load_case(case)
    if action == "case":
        ci = int(body.get("ci", 0))
        if not 0 <= ci < len(s["cases"]):
            raise ModeError("No such case.")
        s["ci"] = ci
        return view()
    if action == "real":
        s["real"] = bool(body.get("on"))
        return {"real": s["real"]}
    if action == "answer":
        return answer(body)
    if action == "hint":
        if not s["allow_hints"]:
            raise ModeError("No hints at this tier.")
        qid = str(body.get("qid"))
        q = next((x for x in case_questions(s) if x["id"] == qid), None)
        if not q:
            raise ModeError("Unknown question.")
        k = qkey(s, qid)
        n = s["hints"].get(k, 0)
        if n >= len(q["hints"]):
            raise ModeError("No more hints for this one.")
        s["hints"][k] = n + 1
        return {"hint": q["hints"][n]}
    if action == "reveal":
        if s["kind"] == "challenge":
            raise ModeError("No revealing answers in a challenge.")
        qid = str(body.get("qid"))
        q = next((x for x in case_questions(s) if x["id"] == qid), None)
        rec = s["answers"].setdefault(qkey(s, qid), {"tries": 0})
        if not rec.get("ok"):
            rec["revealed"], rec["pts"] = True, 0
        return {"answer": q["answer"][0], "explain": q.get("explain", "")}
    if action == "finish":
        return finish()
    if action == "event":
        act = str(body.get("act"))
        if act in ("volume", "hex", "deleted", "carved", "exif", "gps", "metadata", "mismatch", "web", "email", "timeline"):
            event(s, act, d)
        return {"ok": True}
    if action == "verify":
        expected = (out.get("notes") or {}).get("acq_md5") or out["md5"]
        case["verified"] = True
        event(s, "verify", d)
        return {"md5": eng.md5, "sha256": eng.sha256, "expected": expected, "match": expected.lower() == eng.md5}
    if action == "tree":
        return {"dirs": eng.tree(), "volume": eng.volume(), "counts": eng.counts()}
    if action == "list":
        path = body.get("path")
        if path is not None:
            items = eng.children(str(path))
        else:
            items = eng.view(str(body.get("view", "all")), str(body.get("sub", "")))
            if body.get("view") in ("deleted", "carved"):
                event(s, str(body.get("view")), d)
        return {"files": [_row(f, case) for f in items]}
    if action == "content":
        fid = str(body.get("id"))
        if fid not in eng.by_id:
            raise ModeError("No such file.")
        mode = str(body.get("mode", "hex"))
        if mode == "hex":
            event(s, "hex", d)
        r = eng.content(fid, mode, int(body.get("offset", 0)))
        r["tagged"] = any(t["id"] == fid for t in case["tags"])
        return r
    if action == "results":
        kind = str(body.get("kind"))
        ev = {"exif": "exif", "gps": "gps", "metadata": "metadata", "mismatch": "mismatch", "web_history": "web", "web_downloads": "web", "web_search": "web",
              "email": "email"}.get(kind)
        if ev:
            event(s, ev, d)
        if kind.startswith("hits:"):
            ids = eng.hits.get(kind[5:], [])
            return {"rows": [_row(eng.by_id[i], case) for i in ids], "files": True}
        rows = eng.results.get(kind, [])
        return {"rows": [{k: v for k, v in r.items() if k != "body"} | ({"body": r.get("body", "")[:400]} if "body" in r else {}) for r in rows]}
    if action == "keyword":
        try:
            r = eng.keyword(str(body.get("q", ""))[:300], str(body.get("mode", "substring")))
        except ValueError as e:
            raise ModeError(str(e))
        event(s, "regex" if body.get("mode") == "regex" else "keyword", d)
        return r
    if action == "hashset":
        hs = out.get("hashset")
        text = str(body.get("text") or (hs["text"] if hs else ""))
        name = str(body.get("name") or (hs["name"] if hs else "Imported"))[:40]
        try:
            r = eng.add_hashset(name, text)
        except ValueError as e:
            raise ModeError(str(e))
        case["hashsets"][name] = len(r["hits"])
        event(s, "hashset", d)
        return r
    if action == "timeline":
        event(s, "timeline", d)
        return eng.timeline(body.get("day") or None)
    if action == "tag":
        fid = str(body.get("id"))
        f = eng.by_id.get(fid)
        if not f:
            raise ModeError("No such file.")
        if any(t["id"] == fid for t in case["tags"]):
            case["tags"] = [t for t in case["tags"] if t["id"] != fid]
        else:
            case["tags"].append({"id": fid, "path": f["path"], "note": str(body.get("note", ""))[:300]})
            d["stats"]["tags"] += 1
        return {"tags": case["tags"], "check": check_tags(s) if any(sk["type"] == "TAG" for sk in s["skills"]) else None}
    if action == "realtool":
        r = open_autopsy(s)
        event(s, "realtool", d)
        return r
    if action == "evidence":
        img, base = evidence_folder(s)
        if os.name == "nt":
            subprocess.Popen(["explorer", os.path.normpath(base)])
        return {"image": img, "folder": base}
    raise ModeError("Unknown Digital Forensics action.")


def _row(f, case):
    keep = ("id", "path", "name", "dir", "deleted", "carved", "size", "ctime", "mtime", "atime", "ext", "mime", "type", "mismatch", "md5", "recoverable")
    r = {k: f.get(k) for k in keep}
    r["tagged"] = any(t["id"] == f["id"] for t in case["tags"])
    return r


def upload(body, d):
    name = re.sub(r"[^A-Za-z0-9_.-]", "_", str(body.get("name") or "image.dd"))[:80]
    try:
        data = base64.b64decode(str(body.get("b64", "")))
    except ValueError:
        raise ModeError("That file couldn't be read.")
    if len(data) > 300 * 1024 * 1024:
        raise ModeError("Keep images under 300 MB here - use the real Autopsy for big ones.")
    path = os.path.join(store.mode_dir("forensics", "uploads"), name)
    with open(path, "wb") as f:
        f.write(data)
    s = d.get("session")
    if s and s["kind"] == "challenge":
        raise ModeError("A challenge is running - finish it first.")
    case = {"case": "file", "seed": 0, "level": 1, "kw": {}, "qids": None, "tags": [], "hashsets": {}, "verified": False, "file": path, "title": name}
    load_case(case)
    d["session"] = new_session("file", name, f"Open image: {name}", [case])
    return view()


def guide(mid):
    m = ST.BY_ID.get(mid)
    if not m:
        raise ModeError("Unknown mission.")
    case = _case(m["case"], story_seed(mid, m), m["level"], m["kw"], m["qs"])
    qs = case_questions({"cases": [case], "ci": 0})
    return {"id": mid, "title": m["title"], "brief": m["brief"], "debrief": m["debrief"], "steps": m["guide"], "skills": m["skills"],
            "questions": [{"q": q["q"], "hints": q["hints"], "explain": q.get("explain", ""), "answer": q["answer"][0]} for q in qs]}


def drill(action, body, d):
    if action == "start":
        kind = str(body.get("kind"))
        if kind not in LN.DRILLS:
            raise ModeError("Unknown drill.")
        d["drill_active"] = {"kind": kind, "items": LN.drill_items(kind, random.Random()), "answers": {}}
    dr = d.get("drill_active")
    if action == "view":
        if not dr:
            return {"none": True}
    elif not dr:
        raise ModeError("No drill running.")
    if action == "answer":
        i = int(body.get("i", 0))
        it = dr["items"][i]
        if str(i) not in dr["answers"]:
            dr["answers"][str(i)] = {"ok": str(body.get("answer")) == it["answer"], "given": str(body.get("answer"))}
    if action == "finish":
        n = len(dr["items"])
        good = sum(1 for a in dr["answers"].values() if a["ok"])
        pct = round(100 * good / n) if n else 0
        d["drills"] = (d["drills"] + [{"kind": dr["kind"], "title": LN.DRILLS[dr["kind"]][0], "pct": pct, "date": time.strftime("%Y-%m-%d %H:%M")}])[-30:]
        d["xp"] += good * 3
        d["drill_active"] = None
        return {"pct": pct, "good": good, "n": n, "xp": good * 3}
    items = []
    for i, it in enumerate(dr["items"]):
        a = dr["answers"].get(str(i))
        items.append({"q": it["q"], "choices": it["choices"], "done": bool(a), **({"ok": a["ok"], "given": a["given"], "answer": it["answer"]} if a else {})})
    return {"kind": dr["kind"], "title": LN.DRILLS[dr["kind"]][0], "items": items}


# ================================================================================= shell hooks
def stats():
    with _lock:
        d = _load()
        st = d["stats"]
        return {"xp": d["xp"], "rank": rank(d["xp"])["name"], "minutes": round(d["minutes"]), "completed": len(d["story"]["done"]),
                "completed_label": "story missions", "total_missions": len(ST.MISSIONS), "graded": st["questions"],
                "accuracy": round(100 * st["correct"] / st["questions"], 1) if st["questions"] else 0,
                "extra": {"Cases worked": st["cases"], "Images verified": st["verified"], "Deleted-file views": st["deleted_found"], "Carving views": st["carved"],
                          "Keyword searches": st["keyword"], "Hash sets run": st["hashsets"], "Files tagged": st["tags"], "Opened in Autopsy": st["realtool"],
                          "Free Roam level": d["free"]["rating"], "Challenge tier unlocked": f"{d['chal']['unlocked']} / {len(TIERS)}"}}


def persona():
    return """You are Detective Sergeant Renee Alvarez, supervisor of the Digital Evidence Unit at the (fictional) Bayside County Sheriff's Office on the
Texas Gulf Coast, mentoring a new digital forensic examiner in a training simulator. They examine FAT16 disk images of seized USB sticks and SD cards
in an Autopsy-like tool (tree of data sources, views, results; hex / text / application / metadata viewers; keyword and regex search; hash sets;
timeline; tags) and can open the same evidence in the real Autopsy. You care about procedure: chain of custody, write blockers, hash verification,
working on copies, documenting everything, not overstating findings, and corroborating metadata. Explain forensic concepts plainly (FAT deletion,
carving, file signatures, EXIF/GPS, Office metadata, Chrome History SQLite and WebKit time, e-mail headers, MAC times, order of volatility).
For graded questions, point them to the right view or artifact rather than giving the answer, unless they've clearly tried and are stuck."""


def mentor_context(ctx):
    with _lock:
        d = _load()
        s = d.get("session")
        if not s:
            return "No case open (home page, Learn or drills)."
        out, eng = load_case(s["cases"][s["ci"]])
        n = out.get("notes") or {}
        parts = [f"Case: {out['title']} - {out['brief']}", f"Offense: {n.get('offence', '')}. Item: {n.get('item', '')}. {n.get('extra', '')}",
                 f"Image: {out['name']}, label {eng.fs.vol_label}, {eng.volume()['files']} files, {eng.volume()['deleted']} deleted, {eng.volume()['carved']} carved."]
        open_qs = []
        for q in case_questions(s):
            rec = s["answers"].get(qkey(s, q["id"])) or {}
            if not rec.get("ok"):
                parts.append(f"Open question: {q['q']}")
                open_qs.append(q)
        if s.get("kind") != "challenge":
            parts.append(K.block(K.questions(open_qs)))
        if ctx.get("file"):
            f = eng.by_id.get(str(ctx["file"]))
            if f:
                parts.append(f"Selected file: {f['path']} ({f.get('type')}, {f['size']} bytes{', deleted' if f['deleted'] else ''}{', carved' if f['carved'] else ''}).")
        if ctx.get("screen"):
            parts.append(f"Screen: {str(ctx['screen'])[:60]}")
        return "\n".join(parts)


def selftest():
    from . import solve
    return solve.run()
