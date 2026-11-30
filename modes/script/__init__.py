"""Script Lab mode: write Python, Bash and PowerShell for real security jobs. Everything is checked by actually running it.

Sessions (one at a time)
  story      a mission: a list of objectives (write / fix / quiz)
  free       Free Roam: endless jobs that adapt to how you're doing (no timers)
  challenge  timed tier runs - the only place with pressure; no hints
  practice   one task from Learn > Task guides, just for practice (nothing is graded)
  drill      Drill: one story mission: endless fresh reps of that mission's tasks (new data and numbers each
             time), in formats that move from a worked example to writing it from memory as you get it right
"""
import glob
import json
import os
import random
import re
import threading
import time

from core import coachkey as K, store
from . import runner, story, learn, academy_links
from . import tasks_core as T
from . import tasks_basic, tasks_mid, tasks_adv  # noqa: F401  (they register the task library)

META = {"id": "script", "name": "Script Lab", "icon": "⌨️"}
LANG_LABEL = {"python": "Python", "bash": "Bash", "powershell": "PowerShell"}
_lock = threading.RLock()
_data = None


class ModeError(Exception):
    pass


RANKS = [(0, "Trainee"), (250, "Junior Scripter"), (900, "Scripter"), (2200, "Automation Analyst"), (4500, "Automation Engineer"),
         (8000, "Senior Automation Engineer"), (13000, "Automation Lead")]
TIERS = [  # name, minutes, jobs, level range
    ("Beginner I", 10, 3, (1, 1)), ("Beginner II", 12, 3, (1, 2)), ("Novice", 15, 4, (2, 3)), ("Apprentice", 18, 4, (3, 4)),
    ("Analyst", 22, 4, (4, 5)), ("Seasoned", 26, 5, (4, 6)), ("Veteran", 30, 5, (5, 7)), ("Senior", 34, 5, (6, 8)),
    ("Elite", 38, 5, (7, 9)), ("Expert", 45, 6, (8, 10))]
LEVEL_NAMES = ["", "Warm-up", "Basics", "Getting going", "Comfortable", "Solid", "Capable", "Strong", "Advanced", "Expert", "Master"]


# ============================================================================== save
def _load():
    global _data
    if _data is None:
        d = store.load("script")
        d.setdefault("xp", 0)
        d.setdefault("minutes", 0.0)
        d.setdefault("lang", "python")
        d.setdefault("tools", {})
        d.setdefault("editor", {"font": 14, "tab": 4})
        d.setdefault("story", {"done": {}})
        d.setdefault("free", {"rating": 1.0, "solved": 0, "attempted": 0, "streak": 0, "best_streak": 0, "history": [], "recent": []})
        d.setdefault("challenge", {"unlocked": 1, "best": {}, "runs": []})
        d.setdefault("stats", {"runs": 0, "submits": 0, "passed": 0, "first_try": 0, "hints": 0, "fixes": 0, "quizzes": 0,
                               "by_lang": {"python": 0, "bash": 0, "powershell": 0}})
        d.setdefault("session", None)
        d.setdefault("drill", {})          # mission id -> practice record (reps, clean, streak, level...)
        d.setdefault("drill_return", None)  # a story mission paused while you drill it or practice a task guide
        d.setdefault("last_seen", time.time())
        _data = d
        runner.configure(d["tools"])
    return _data


def _save():
    store.save("script", _data)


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
    cur = RANKS[0][1]
    nxt = None
    for lim, name in RANKS:
        if xp >= lim:
            cur = name
        elif nxt is None:
            nxt = lim
    return {"name": cur, "next": nxt}


def _sess():
    s = _load()["session"]
    if not s:
        raise ModeError("Nothing is running. Start a mission, Free Roam or a Challenge on Script Lab Home.")
    return s


# ============================================================================== jobs
def _job(kind, tid=None, params=None, seed=None, lang="python", **extra):
    j = {"key": f"j{random.randrange(10**9)}", "type": kind, "tid": tid, "params": params or {}, "seed": seed if seed is not None else random.randrange(100000),
         "lang": lang, "hints": {}, "attempts": 0, "done": False, "score": None, "revealed": False, "drafts": {}, "t0": time.time()}
    j.update(extra)
    if kind == "fix":
        langs = [l for l in ([lang] + list(T.LANGS)) if T.bug(tid, l, j["params"])]
        j["lang"] = langs[0]
        j["drafts"][j["lang"]] = T.bug(tid, j["lang"], j["params"])[0]
        j["seed"] = _failing_seed(j)
    return j


def _failing_seed(j):
    """Pick a sample case where the broken script really does give the wrong answer (so 'Run' shows the bug)."""
    code = T.bug(j["tid"], j["lang"], j["params"])[0]
    for k in range(6):
        s = j["seed"] + 101 * k
        r = runner.check(j["lang"], code, T.case(j["tid"], j["params"], s))
        if r.get("missing") or not r["passed"]:
            return s
    return j["seed"]


def _find(key):
    s = _sess()
    for j in s["jobs"]:
        if j["key"] == key:
            return s, j
    raise ModeError("That job isn't part of what's running.")


def _starter(j, lang):
    if j["type"] == "fix":
        return T.bug(j["tid"], j["lang"], j["params"])[0]
    if j.get("fmt") == "gap":
        return _gap_code(j, lang)
    files = ", ".join(sorted(T.case(j["tid"], j["params"], j["seed"])["files"]))
    c = {"python": "#", "bash": "#", "powershell": "#"}[lang]
    return f"{c} {LANG_LABEL[lang]} - files in the current folder: {files}\n{c} Write your script below. Run tries it on the sample; Submit also runs hidden tests.\n\n"


def _hint_steps(j, lang):
    if j["type"] == "fix":
        bug_code, why = T.bug(j["tid"], j["lang"], j["params"])
        return [{"say": "Press Run and compare your output with the expected output. Which line is the first one that differs? "
                        "Then read the script line by line and ask: what does THIS line really do?", "code": None},
                {"say": "The bug: " + why, "code": None},
                {"say": "Here is a fixed, working version.", "code": T.solution(j["tid"], j["lang"], j["params"])}]
    return T.steps(j["tid"], lang, j["params"])


def job_public(j, s=None):
    out = {"key": j["key"], "type": j["type"], "done": j["done"], "score": j["score"], "lang": j["lang"], "attempts": j["attempts"],
           "revealed": j["revealed"], "locked_lang": j["type"] == "fix"}
    if j["type"] == "quiz":
        out.update(text=j["text"], options=j.get("options"), answered=j.get("answered"), explain=j["explain"] if j["done"] else None,
                   wrong=j.get("wrong", 0))
        return out
    t = T.public(j["tid"], j["params"])
    out.update(task=t, title=t["title"], level=t["level"])
    if j["type"] == "fix":
        out["title"] = "Fix: " + t["title"]
    if j.get("fmt"):
        out["fmt"] = j["fmt"]
        out["fmt_label"] = DRILL_FORMATS[j["fmt"]][0]
        if j["fmt"] != "fix":
            out["title"] = DRILL_FORMATS[j["fmt"]][1] + t["title"]
    return out


def job_view(key):
    s, j = _find(key)
    pref = _load()["lang"]
    if j["type"] == "write" and not j["done"] and not j["drafts"] and j["lang"] != pref and runner.tool_path(pref) \
            and not (s["kind"] in ("free", "drill") and pref not in s.get("langs", [pref])) and s["kind"] != "challenge":
        j["lang"] = pref                # untouched task: follow the language you're using now
    out = job_public(j, s)
    if j["type"] == "quiz":         # a quick question: point at the lessons behind the mission's tasks
        m = story.BY_ID.get(s.get("ref")) if s["kind"] == "story" else None
        seen, acad = set(), []
        for o in (m["objectives"] if m else []):
            for les in academy_links.lessons(o.get("tid")):
                if les["id"] not in seen:
                    seen.add(les["id"]); acad.append(les)
        out["academy"] = acad[:4]
        return out
    out["academy"] = academy_links.lessons(j["tid"])
    c = T.case(j["tid"], j["params"], j["seed"])
    lang = j["lang"]
    steps = _hint_steps(j, lang)
    n = j["hints"].get(lang, 0)
    out.update(files=T.file_view(c["files"]), expected=c["expected"], args=c.get("args"),
               code=j["drafts"].get(lang) or _starter(j, lang),
               hints_shown=steps[:n], hints_total=len(steps), hints_allowed=s["kind"] != "challenge" and j.get("fmt") != "recall",
               solution=T.solution(j["tid"], lang, j["params"]) if j["revealed"] else None,
               example=_example(j, lang) if j.get("fmt") == "example" else None,
               tools=runner.available())
    return out


def _score(j):
    if j["type"] == "quiz":
        return max(25, 100 - 25 * j.get("wrong", 0))
    h = sum(j["hints"].values())
    sc = 100 - min(50, 10 * h) - min(30, 5 * max(0, j["attempts"] - 1))
    if j["revealed"]:
        sc = min(sc, 30)
    return max(10, sc)


# ============================================================================== actions on a job
def do_lang(body):
    s, j = _find(body.get("key"))
    lang = body.get("lang")
    if lang not in T.LANGS:
        raise ModeError("Unknown language.")
    if j["type"] == "fix" and lang != j["lang"]:
        raise ModeError(f"This broken script is in {LANG_LABEL[j['lang']]} - fix it in {LANG_LABEL[j['lang']]}.")
    if "code" in body:
        j["drafts"][j["lang"]] = str(body["code"])[:200000]
    j["lang"] = lang
    _load()["lang"] = lang
    _save()
    return job_view(j["key"])


def do_draft(body):
    s = _load()["session"]
    if not s or not any(x["key"] == body.get("key") for x in s["jobs"]):
        return {"ok": False}            # the session ended meanwhile - nothing to save
    s, j = _find(body.get("key"))
    j["drafts"][j["lang"]] = str(body.get("code", ""))[:200000]
    _save()
    return {"ok": True}


def _exec_lang(j, body):
    """The language to run: the job's language, or its Kali twin when the user picked 'run on Kali'."""
    lang = j["lang"]
    if body.get("kali"):
        return {"python": "kali_py", "bash": "kali", "powershell": "kali_ps"}[lang]
    return lang


def do_run(body):
    s, j = _find(body.get("key"))
    code = str(body.get("code", ""))
    j["drafts"][j["lang"]] = code[:200000]
    c = T.case(j["tid"], j["params"], j["seed"])
    r = runner.check(_exec_lang(j, body), code, c)
    d = _load()
    d["stats"]["runs"] += 1
    j["last_run"] = {"stdout": r["stdout"][-3000:], "stderr": r["stderr"][-2000:], "passed": r["passed"]}
    _save()
    return r


def do_submit(body):
    s, j = _find(body.get("key"))
    if j["done"]:
        raise ModeError("Already done.")
    code = str(body.get("code", ""))
    j["drafts"][j["lang"]] = code[:200000]
    lang = _exec_lang(j, body)
    d = _load()
    d["stats"]["submits"] += 1
    j["attempts"] += 1
    results = []
    for k in range(4):
        c = T.case(j["tid"], j["params"], j["seed"] + 977 * k)
        r = runner.check(lang, code, c)
        if r.get("missing"):
            _save()
            return {"passed": False, "missing": True, "stderr": r["stderr"]}
        results.append({"name": "sample" if k == 0 else f"hidden test {k}", "passed": r["passed"], "first_diff": r["first_diff"],
                        "stdout": r["stdout"][:4000], "stderr": r["stderr"][:2000], "expected": r["expected"][:4000],
                        "files": T.file_view(c["files"], 4000) if (k and not r["passed"]) else None, "args": c.get("args")})
        if not r["passed"]:
            break
    passed = all(x["passed"] for x in results) and len(results) == 4
    out = {"passed": passed, "results": results}
    if passed:
        j["done"] = True
        j["score"] = _score(j)
        d["stats"]["passed"] += 1
        d["stats"]["by_lang"][j["lang"]] = d["stats"]["by_lang"].get(j["lang"], 0) + 1
        if j["attempts"] == 1 and not sum(j["hints"].values()) and not j["revealed"]:
            d["stats"]["first_try"] += 1
        if j["type"] == "fix":
            d["stats"]["fixes"] += 1
        out["score"] = j["score"]
        out.update(_on_pass(s, j))
    _save()
    return out


def do_hint(body):
    s, j = _find(body.get("key"))
    if s["kind"] == "challenge":
        raise ModeError("No hints in a Challenge - that's what makes it a challenge. Learn > Task guides has every walkthrough.")
    if j.get("fmt") == "recall":
        raise ModeError("This rep is 'from memory' - no hints. Give it your best shot; if you're stuck, Skip and the next reps go back to guided formats.")
    lang = j["lang"]
    steps = _hint_steps(j, lang)
    n = j["hints"].get(lang, 0)
    if n < len(steps):
        j["hints"][lang] = n + 1
        _load()["stats"]["hints"] += 1
    if j["hints"][lang] >= len(steps):
        j["revealed"] = True
    _save()
    return job_view(j["key"])


def do_reveal(body):
    s, j = _find(body.get("key"))
    if s["kind"] == "challenge":
        raise ModeError("No answers in a Challenge.")
    if j.get("fmt") == "recall":
        raise ModeError("This rep is 'from memory' - no answers. Skip it and the next reps go back to guided formats.")
    j["revealed"] = True
    j["hints"][j["lang"]] = len(_hint_steps(j, j["lang"]))
    if s["kind"] == "free" and not j.get("penalised"):
        j["penalised"] = True
        _rate(s, -0.3)
    _save()
    return job_view(j["key"])


def do_quiz(body):
    s, j = _find(body.get("key"))
    if j["type"] != "quiz" or j["done"]:
        raise ModeError("Nothing to answer.")
    a = str(body.get("answer", "")).strip().lower()
    ok = a in [x.lower() for x in j["answer"]]
    d = _load()
    d["stats"]["quizzes"] += 1
    if ok:
        j["done"] = True
        j["score"] = _score(j)
        j["answered"] = a
    else:
        j["wrong"] = j.get("wrong", 0) + 1
    _save()
    return {"correct": ok, "explain": j["explain"] if ok or j.get("wrong", 0) >= 2 else None, "job": job_public(j)}


# ============================================================================== session kinds
def _begin(s):
    d = _load()
    d["session"] = s
    d["drill_return"] = None            # a paused mission is only kept while you drill / practice (see _pause)
    _save()
    return session_view()


def story_start(mid):
    d = _load()
    m = story.BY_ID.get(mid)
    if not m:
        raise ModeError("Unknown mission.")
    if not _unlocked(mid):
        raise ModeError("Finish the earlier missions first.")
    jobs = []
    for o in m["objectives"]:
        if o["type"] == "quiz":
            jobs.append(_job("quiz", text=o["text"], answer=o["answer"], explain=o["explain"], options=o["options"]))
        else:
            jobs.append(_job(o["type"], o["tid"], dict(o["params"]), o["seed"], d["lang"]))
    return _begin({"kind": "story", "ref": mid, "title": f"Mission {mid}: {m['title']}", "jobs": jobs, "t0": time.time()})


def _unlocked(mid):
    done = _load()["story"]["done"]
    ids = [m["id"] for m in story.MISSIONS]
    i = ids.index(mid)
    return i == 0 or ids[i - 1] in done or mid in done


def story_finish():
    d = _load()
    s = _sess()
    if s["kind"] != "story":
        raise ModeError("No mission running.")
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
    _save()
    return {"score": score, "stars": stars, "xp": xp, "first": first, "debrief": m["debrief"], "title": m["title"], "who": story.PEOPLE[m["who"]],
            "next": ids[i + 1] if i + 1 < len(ids) else None, "chapter_done": (i + 1 == len(ids) or story.MISSIONS[i + 1]["chapter"] != m["chapter"])}


# Keep this run for "Review last run" (core/review.py) - wraps the finish above without changing it.
_story_finish_raw = story_finish


def story_finish():
    import copy
    from core import review
    s = copy.deepcopy(_sess())
    r = _story_finish_raw()
    review.save("script", s["ref"], r, s)
    return r


# ---------------------------------------------------------------- Free Roam
def _free_job(d, langs):
    r = d["free"]["rating"]
    lv = max(1, min(10, round(r)))
    recent = d["free"]["recent"][-4:]
    pool = [t for t in T.TASKS.values() if lv - 1 <= t["level"] <= lv and t["id"] not in recent] or \
           [t for t in T.TASKS.values() if t["level"] <= lv + 1 and t["id"] not in recent]
    t = random.choice(pool)
    lang = random.choice(langs)
    kind = "fix" if (t["bugs"] and random.random() < 0.2) else "write"
    p = T.new_params(t["id"], random.Random())
    d["free"]["recent"] = (d["free"]["recent"] + [t["id"]])[-8:]
    return _job(kind, t["id"], p, None, lang)


def free_start(body):
    d = _load()
    langs = [l for l in body.get("langs") or [d["lang"]] if l in T.LANGS] or ["python"]
    s = {"kind": "free", "ref": "free", "title": "Free Roam", "langs": langs, "jobs": [], "t0": time.time()}
    s["jobs"].append(_free_job(d, langs))
    return _begin(s)


def _rate(s, delta):
    f = _load()["free"]
    f["rating"] = round(max(1.0, min(10.0, f["rating"] + delta)), 2)
    return f["rating"]


def free_next():
    d = _load()
    s = _sess()
    if s["kind"] != "free":
        raise ModeError("Free Roam isn't running.")
    cur = s["jobs"][-1]
    if not cur["done"]:
        d["free"]["attempted"] += 1
        d["free"]["streak"] = 0
        _rate(s, -0.1 if not cur.get("penalised") else 0)
    s["jobs"] = (s["jobs"] + [_free_job(d, s["langs"])])[-12:]
    _save()
    return session_view()


# ---------------------------------------------------------------- Drill - one mission's skills, on repeat
# Every rep is the same CONCEPT with fresh data and fresh numbers. The format climbs as you get it right:
#   worked example -> fill the gaps -> fix the bug -> write it -> from memory (no hints).
# Two clean reps in a row (no hints, no answer, at most 2 submits) move you up a level; leaning on the answer moves you down.
# A drill never changes story stars, Free Roam level or Challenge tiers - it only adds a little XP.
DRILL_FORMATS = {"example": ("Worked example", "Study it, then write it: "), "gap": ("Fill the gaps", "Fill the gaps: "),
                 "fix": ("Fix the bug", "Fix: "), "write": ("Write it", "Write it: "), "recall": ("From memory", "From memory: ")}
DRILL_LEVELS = ["New", "Guided", "Getting it", "Solid", "Strong", "Locked in"]
_GAP_SKIP = {"}", "{", "done", "fi", "esac", "else", "else:", "try:", "})", ")", "do", "then", "end", "except:", "finally:"}


def _drill_tids(mid):
    out = []
    for o in story.BY_ID[mid]["objectives"]:
        if o["type"] != "quiz" and o["tid"] not in out:
            out.append(o["tid"])
    return out


def _drill_rec(d, mid):
    return d["drill"].setdefault(mid, {"level": 0, "streak": 0, "reps": 0, "clean": 0, "best": 0, "last": 0})


def _drill_fmt(level, rng):
    """Which format the next rep uses. Mostly the format for your level, sometimes one step easier for variety."""
    ladder = {0: [("example", 1)], 1: [("gap", 1)], 2: [("gap", 3), ("fix", 2)], 3: [("write", 3), ("fix", 1)],
              4: [("write", 3), ("recall", 2), ("fix", 1)], 5: [("recall", 4), ("write", 1), ("fix", 1)]}
    if level > 0 and rng.random() < 0.15:
        level -= 1
    opts = ladder[level]
    return rng.choices([f for f, _ in opts], [w for _, w in opts])[0], level


def _gap_code(j, lang):
    """The answer with the key line(s) blanked out (or one word, for a one-line answer)."""
    sol = T.solution(j["tid"], lang, j["params"]).rstrip("\n").split("\n")
    rng = random.Random(f"{j['seed']}/{lang}")
    cands = [i for i, l in enumerate(sol) if l.strip() and not l.strip().startswith("#") and l.strip() not in _GAP_SKIP and len(l.strip()) > 4]
    head = "# Fill the gaps: replace each ___ with the code that belongs there. Everything else is already right.\n"
    n = j.get("gaps", 1)
    if len(cands) <= 1:
        i = cands[0] if cands else 0
        toks = [m for m in re.finditer(r'"[^"]*"|\'[^\']*\'|\S+', sol[i])][1:]
        names = set(T.case(j["tid"], j["params"], j["seed"])["files"])
        toks = [m for m in toks if re.fullmatch(r'"[^"]*"|\'[^\']*\'|[-\w.$/:]+', m.group()) and m.group().strip("\"'") not in names]
        if not toks:
            sol[i] = "___"
        for m in sorted(rng.sample(toks, min(n, len(toks))), key=lambda m: -m.start()):
            sol[i] = sol[i][:m.start()] + "___" + sol[i][m.end():]
        return head + "\n".join(sol) + "\n"
    rng.shuffle(cands)
    picked = []
    for i in cands:
        if len(picked) < n and all(abs(i - k) > 1 for k in picked):
            picked.append(i)
    for i in picked:
        ind = sol[i][:len(sol[i]) - len(sol[i].lstrip())]
        sol[i] = ind + "# ___ fill in this line ___"
    return head + "\n".join(sol) + "\n"


def _example(j, lang):
    """A full worked example of the same task with DIFFERENT numbers/words - study it, then write yours."""
    ep = j["params"]
    for k in range(1, 8):
        ep = T.new_params(j["tid"], random.Random(j["seed"] + k))
        if ep != j["params"]:
            break
    return {"steps": [x["say"] for x in T.steps(j["tid"], lang, ep)], "code": T.solution(j["tid"], lang, ep),
            "prompt": T.public(j["tid"], ep)["prompt"], "same": ep == j["params"]}


def _drill_job(d, s):
    rec = _drill_rec(d, s["ref"])
    rng = random.Random()
    tids = s["tids"]
    pool = [t for t in tids if t != s.get("last_tid")] or tids
    tid = rng.choice(pool)
    lang = rng.choice(s["langs"])
    fmt, at = _drill_fmt(rec["level"], rng)
    p = T.new_params(tid, rng)
    if fmt == "fix" and not T.bug(tid, lang, p):
        fmt = "gap" if at < 3 else "write"
    s["last_tid"] = tid
    kind = "fix" if fmt == "fix" else "write"
    return _job(kind, tid, p, None, lang, fmt=fmt, gaps=2 if at >= 2 else 1)


def _pause(d):
    """The story mission to keep paused while a drill or a task-guide practice runs (None if there isn't one)."""
    cur = d["session"]
    if cur and cur["kind"] == "challenge":
        raise ModeError("Finish the Challenge first - it's timed.")
    if cur and cur["kind"] == "free" and cur["jobs"] and not cur["jobs"][-1]["done"]:
        d["free"]["attempted"] += 1
    return cur if cur and cur["kind"] == "story" else (d["drill_return"] if cur and cur["kind"] in ("drill", "practice") else None)


def drill_start(body):
    d = _load()
    mid = str(body.get("id"))
    if mid not in story.BY_ID:
        raise ModeError("Unknown mission.")
    if not _unlocked(mid):
        raise ModeError("The drill opens once you reach this mission.")
    if not _drill_tids(mid):
        raise ModeError("This mission has no scripting tasks to drill.")
    ret = _pause(d)
    langs = [l for l in body.get("langs") or [d["lang"]] if l in T.LANGS] or [d["lang"]]
    m = story.BY_ID[mid]
    s = {"kind": "drill", "ref": mid, "title": f"Drill: Mission {mid} - {m['title']}", "tids": _drill_tids(mid), "langs": langs,
         "jobs": [], "t0": time.time()}
    s["jobs"].append(_drill_job(d, s))
    _begin(s)
    d["drill_return"] = ret
    _save()
    return session_view()


def drill_next():
    d = _load()
    s = _sess()
    if s["kind"] != "drill":
        raise ModeError("No drill is running.")
    cur = s["jobs"][-1]
    rec = _drill_rec(d, s["ref"])
    if not cur["done"]:
        rec["streak"] = 0
        if cur.get("fmt") == "recall":
            rec["level"] = max(0, rec["level"] - 1)
    s["jobs"] = (s["jobs"] + [_drill_job(d, s)])[-10:]
    _save()
    return session_view()


def _drill_pass(d, s, j):
    rec = _drill_rec(d, s["ref"])
    h = sum(j["hints"].values())
    clean = not j["revealed"] and not h and j["attempts"] <= 2
    rec["reps"] += 1
    rec["last"] = time.time()
    out = {}
    before = rec["level"]
    if clean:
        rec["clean"] += 1
        rec["streak"] += 1
        if rec["streak"] >= 2 and rec["level"] < 5:
            rec["level"] += 1
            rec["streak"] = 0
    else:
        rec["streak"] = 0
        if j["revealed"] or h >= 3:
            rec["level"] = max(0, rec["level"] - 1)
    rec["best"] = max(rec["best"], rec["level"])
    if rec["level"] != before:
        out["drill_level"] = {"from": before, "to": rec["level"], "name": DRILL_LEVELS[rec["level"]]}
    out["clean"] = clean
    out["xp"] = _xp(3 + 2 * before if clean else 1)
    return out


# ---------------------------------------------------------------- Challenge
def challenge_start(body):
    d = _load()
    tier = int(body.get("tier", 1))
    if not 1 <= tier <= d["challenge"]["unlocked"]:
        raise ModeError("That tier is locked - get a B or better on the one before it.")
    lang = body.get("lang") if body.get("lang") in T.LANGS else d["lang"]
    name, mins, n, (lo, hi) = TIERS[tier - 1]
    pool = [t for t in T.TASKS.values() if lo <= t["level"] <= hi]
    picks = random.sample(pool, min(n, len(pool)))
    while len(picks) < n:
        picks.append(random.choice(pool))
    picks.sort(key=lambda t: t["level"])
    jobs = [_job("write", t["id"], T.new_params(t["id"], random.Random()), None, lang) for t in picks]
    return _begin({"kind": "challenge", "ref": f"tier{tier}", "title": f"Challenge - {name}", "tier": tier, "jobs": jobs,
                   "t0": time.time(), "ends": time.time() + mins * 60, "lang": lang})


def challenge_finish():
    d = _load()
    s = _sess()
    if s["kind"] != "challenge":
        raise ModeError("No challenge running.")
    rows, total = [], 0
    for j in s["jobs"]:
        sc = j["score"] if j["done"] else 0
        total += sc
        rows.append({"title": T.public(j["tid"], j["params"])["title"], "done": j["done"], "score": sc, "attempts": j["attempts"]})
    left = max(0, s["ends"] - time.time())
    score = round(total / len(s["jobs"]))
    if score >= 60 and all(j["done"] for j in s["jobs"]):
        score = min(100, score + round(10 * left / (TIERS[s["tier"] - 1][1] * 60)))      # time bonus only for a full clear
    grade = "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 65 else "D" if score >= 50 else "F"
    ch = d["challenge"]
    tier = s["tier"]
    if grade in ("A", "B") and ch["unlocked"] == tier and tier < len(TIERS):
        ch["unlocked"] = tier + 1
    prev = ch["best"].get(str(tier))
    if not prev or score > prev["score"]:
        ch["best"][str(tier)] = {"score": score, "grade": grade}
    ch["runs"] = (ch["runs"] + [{"t": time.time(), "tier": tier, "score": score, "grade": grade, "lang": s["lang"]}])[-60:]
    xp = _xp(score * tier // 2)
    d["session"] = None
    _save()
    return {"tier": tier, "tier_name": TIERS[tier - 1][0], "score": score, "grade": grade, "rows": rows, "unlocked": ch["unlocked"],
            "xp": xp, "time_left": round(left)}


# ---------------------------------------------------------------- after a pass
def _on_pass(s, j):
    d = _load()
    out = {}
    if s["kind"] == "free":
        f = d["free"]
        f["solved"] += 1
        f["attempted"] += 1
        f["streak"] += 1
        f["best_streak"] = max(f["best_streak"], f["streak"])
        lvl = T.TASKS[j["tid"]]["level"]
        h = sum(j["hints"].values())
        delta = 0.0 if j["revealed"] else (0.45 if not h and j["attempts"] == 1 else 0.25 if not h else 0.1)
        if lvl < round(f["rating"]) - 1:
            delta /= 2
        out["rating"] = {"rating": _rate(s, delta), "change": delta}
        out["xp"] = _xp(lvl * 6 * j["score"] / 100)
        f["history"] = (f["history"] + [{"t": time.time(), "tid": j["tid"], "lang": j["lang"], "score": j["score"]}])[-200:]
    elif s["kind"] == "story":
        out["mission_complete"] = all(x["done"] for x in s["jobs"])
    elif s["kind"] == "challenge":
        out["challenge_complete"] = all(x["done"] for x in s["jobs"])
    elif s["kind"] == "drill":
        out.update(_drill_pass(d, s, j))
    return out


# ============================================================================== views
def session_view():
    d = _load()
    s = d["session"]
    if not s:
        return {"session": None}
    out = {"session": {"kind": s["kind"], "ref": s["ref"], "title": s["title"]}, "jobs": [job_public(j, s) for j in s["jobs"]],
           "paused": d["drill_return"]["title"] if s["kind"] in ("drill", "practice") and d.get("drill_return") else None}
    if s["kind"] == "story":
        m = story.BY_ID[s["ref"]]
        out["mission"] = {"id": m["id"], "chapter": m["chapter"], "title": m["title"], "who": story.PEOPLE[m["who"]], "brief": m["brief"],
                          "learn": [l for l in learn.course() if l["id"] in m["learn"]],
                          "complete": all(j["done"] for j in s["jobs"])}
    elif s["kind"] == "free":
        f = d["free"]
        out["free"] = {"rating": f["rating"], "level": LEVEL_NAMES[max(1, min(10, round(f["rating"])))], "streak": f["streak"],
                       "solved": f["solved"], "attempted": f["attempted"], "langs": s["langs"]}
    elif s["kind"] == "challenge":
        out["challenge"] = {"tier": s["tier"], "tier_name": TIERS[s["tier"] - 1][0], "remaining": max(0, round(s["ends"] - time.time())),
                            "lang": s["lang"]}
    elif s["kind"] == "drill":
        m = story.BY_ID[s["ref"]]
        rec = _drill_rec(d, s["ref"])
        ret = d.get("drill_return")
        out["drill"] = {"mission": m["id"], "title": m["title"], "level": rec["level"], "level_name": DRILL_LEVELS[rec["level"]],
                        "streak": rec["streak"], "reps": rec["reps"], "clean": rec["clean"], "langs": s["langs"],
                        "tasks": list(dict.fromkeys(k for t in s["tids"] for k in T.TASKS[t]["skills"]))[:8], "levels": DRILL_LEVELS,
                        "paused": ret["title"] if ret else None,
                        "learn": [l for l in learn.course() if l["id"] in m["learn"]]}
    return out


def hub():
    d = _load()
    done = d["story"]["done"]
    chapters = []
    for n, title, blurb in story.CHAPTERS:
        ms = []
        for m in story.MISSIONS:
            if m["chapter"] != n:
                continue
            st = done.get(m["id"])
            dr = d["drill"].get(m["id"])
            ms.append({"id": m["id"], "title": m["title"], "status": "done" if st else ("open" if _unlocked(m["id"]) else "locked"),
                       "stars": st["stars"] if st else 0, "practice": bool(_drill_tids(m["id"])),
                       "drill": {"level": dr["level"], "name": DRILL_LEVELS[dr["level"]], "reps": dr["reps"]} if dr else None})
        chapters.append({"n": n, "title": title, "blurb": blurb, "missions": ms, "complete": all(x["status"] == "done" for x in ms)})
    f = d["free"]
    s = d["session"]
    return {"xp": d["xp"], "rank": rank(d["xp"]), "lang": d["lang"], "chapters": chapters, "tasks": len(T.TASKS),
            "free": {"rating": f["rating"], "level": LEVEL_NAMES[max(1, min(10, round(f["rating"])))], "solved": f["solved"],
                     "attempted": f["attempted"], "best_streak": f["best_streak"]},
            "challenge": {"unlocked": d["challenge"]["unlocked"], "best": d["challenge"]["best"],
                          "tiers": [{"n": i + 1, "name": t[0], "minutes": t[1], "jobs": t[2], "levels": t[3]} for i, t in enumerate(TIERS)]},
            "session": {"kind": s["kind"], "title": s["title"]} if s else None,
            "paused": d["drill_return"]["title"] if d.get("drill_return") else None, "tools": runner.available(), "stats": d["stats"]}


def leave():
    d = _load()
    s = d["session"]
    if s and s["kind"] == "challenge":
        return {"result": challenge_finish()}
    if s and s["kind"] == "free":
        cur = s["jobs"][-1] if s["jobs"] else None
        if cur and not cur["done"]:
            d["free"]["attempted"] += 1
    if s and s["kind"] in ("drill", "practice") and d.get("drill_return"):
        d["session"] = d["drill_return"]
        d["drill_return"] = None
        _save()
        return {"ok": True, "resumed": d["session"]["title"]}
    d["session"] = None
    _save()
    return {"ok": True}


def tick():
    d = _load()
    _count_time()
    s = d["session"]
    out = {}
    if s and s["kind"] == "challenge":
        left = s["ends"] - time.time()
        out["remaining"] = max(0, round(left))
        if left <= 0:
            out["challenge_over"] = challenge_finish()
    _save()
    return out


# ============================================================================== tools (Settings)
NS_SETTINGS = os.path.join(os.path.dirname(store.APP_DIR), "CySA+ CLI Practice App", "settings.json")
TOOL_KEYS = ("bash_path", "powershell_path", "kali_host", "kali_user", "kali_key")


def tools_view(test=False):
    d = _load()
    if test:
        runner.kali_ok(force=True)
    c = runner.kali_config()
    return {"tools": {k: d["tools"].get(k, "") for k in TOOL_KEYS}, "available": runner.available(),
            "found": {"bash": runner.find_bash(), "powershell": runner.find_powershell(), "ssh": runner.find_ssh()},
            "kali": {"host": c["host"], "user": c["user"], "key": c["key"], "key_exists": os.path.isfile(c["key"])},
            "night_shift": os.path.isfile(NS_SETTINGS), "editor": d["editor"], "lang": d["lang"]}


def tools_set(body):
    d = _load()
    for k in TOOL_KEYS:
        if k in body:
            v = str(body[k]).strip()[:400]
            if v:
                d["tools"][k] = v
            else:
                d["tools"].pop(k, None)
    if isinstance(body.get("editor"), dict):
        e = body["editor"]
        d["editor"] = {"font": max(10, min(24, int(e.get("font", 14)))), "tab": 2 if int(e.get("tab", 4)) == 2 else 4}
    if body.get("lang") in T.LANGS:
        d["lang"] = body["lang"]
    runner.configure(d["tools"])
    _save()
    return tools_view(test=bool(body.get("test")))


def tools_import_ns():
    try:
        with open(NS_SETTINGS, encoding="utf-8") as f:
            ns = json.load(f)
    except (OSError, ValueError):
        raise ModeError("Night Shift's settings.json wasn't found next to this app.")
    return tools_set({k: ns.get(k, "") for k in TOOL_KEYS if ns.get(k)} | {"test": True})


# ============================================================================== playground (your own scripts)
EXT = {"python": ".py", "bash": ".sh", "powershell": ".ps1"}


def _pfile(name):
    name = re.sub(r"[^A-Za-z0-9_.-]", "_", str(name))[:60]
    if not re.search(r"\.(py|sh|ps1)$", name):
        raise ModeError("Script names end in .py, .sh or .ps1")
    return os.path.join(store.mode_dir("script", "files"), name)


def play_list():
    out = []
    for p in sorted(glob.glob(os.path.join(store.mode_dir("script", "files"), "*"))):
        if re.search(r"\.(py|sh|ps1)$", p):
            out.append({"name": os.path.basename(p), "size": os.path.getsize(p), "t": os.path.getmtime(p)})
    return {"files": out, "samples": learn.samples()}


def play_get(name):
    with open(_pfile(name), encoding="utf-8") as f:
        return {"name": os.path.basename(_pfile(name)), "code": f.read()}


def play_save(name, code):
    with open(_pfile(name), "w", encoding="utf-8", newline="\n") as f:
        f.write(str(code)[:200000])
    return play_list()


def play_delete(name):
    p = _pfile(name)
    if os.path.exists(p):
        os.remove(p)
    return play_list()


def run_snippet(body):
    lang = body.get("lang")
    if lang not in runner.LANGUAGES:
        raise ModeError("Unknown language.")
    files = learn.sample_files(body.get("sample") or "app") if body.get("sample") != "none" else {}
    args = [str(a) for a in body.get("args", [])][:10] if isinstance(body.get("args"), list) else None
    d = _load()
    d["stats"]["runs"] += 1
    _save()
    return runner.run(lang, str(body.get("code", "")), files, args)


# ============================================================================== API
def api(action, body):
    with _lock:
        try:
            return _api(action, body)
        except ModeError:
            raise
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
        return free_start(body)
    if action == "free_next":
        return free_next()
    if action == "challenge_start":
        return challenge_start(body)
    if action == "challenge_finish":
        return {"result": challenge_finish()}
    if action == "drill_start":
        return drill_start(body)
    if action == "drill_next":
        return drill_next()
    if action == "practice_start":
        tid = str(body.get("tid"))
        if tid not in T.TASKS:
            raise ModeError("Unknown task.")
        d = _load()
        lang = body.get("lang") if body.get("lang") in T.LANGS else d["lang"]
        ret = _pause(d)
        _begin({"kind": "practice", "ref": tid, "title": "Practice: " + T.generic_title(tid),
                "jobs": [_job("write", tid, T.new_params(tid, random.Random()), None, lang)], "t0": time.time()})
        d["drill_return"] = ret
        _save()
        return session_view()
    if action == "job":
        return job_view(body.get("key"))
    if action == "lang":
        return do_lang(body)
    if action == "draft":
        return do_draft(body)
    if action == "run":
        return do_run(body)
    if action == "submit":
        return do_submit(body)
    if action == "hint":
        return do_hint(body)
    if action == "reveal":
        return do_reveal(body)
    if action == "quiz":
        return do_quiz(body)
    # ---- learning (no session needed)
    if action == "learn_course":
        return {"lessons": learn.course(), "samples": learn.samples()}
    if action == "learn_lesson":
        return learn.lesson(str(body.get("id")))
    if action == "learn_cheats":
        return {"rows": learn.CHEATS}
    if action == "learn_guides":
        return {"tasks": T.catalog(), "topics": T.TOPICS}
    if action == "learn_guide":
        tid = str(body.get("tid"))
        p = T.new_params(tid, random.Random(0))
        c = T.case(tid, p, 5)
        return {"task": T.public(tid, p), "steps": {l: T.steps(tid, l, p) for l in T.LANGS}, "files": T.file_view(c["files"], 20000),
                "expected": c["expected"], "args": c.get("args"), "bugs": {l: T.bug(tid, l, p) for l in T.TASKS[tid]["bugs"]},
                "missions": [m["id"] for m in story.MISSIONS if any(o.get("tid") == tid for o in m["objectives"])]}
    if action == "guide_run":
        tid = str(body.get("tid"))
        p = T.new_params(tid, random.Random(0))
        c = T.case(tid, p, 5)
        return runner.check(body.get("lang") if body.get("lang") in runner.LANGUAGES else "python", str(body.get("code", "")), c)
    if action == "learn_mission":
        m = story.BY_ID[str(body.get("id"))]
        return {"id": m["id"], "title": m["title"], "brief": m["brief"], "who": story.PEOPLE[m["who"]],
                "objectives": [{"type": o["type"], "text": o["text"] if o["type"] == "quiz" else T.public(o["tid"], o["params"])["title"],
                                "tid": o.get("tid")} for o in m["objectives"]]}
    if action == "run_snippet":
        return run_snippet(body)
    if action == "sample":
        return {"files": T.file_view(learn.sample_files(str(body.get("id"))), 30000)}
    # ---- playground & settings
    if action == "play_list":
        return play_list()
    if action == "play_get":
        return play_get(body.get("name"))
    if action == "play_save":
        return play_save(body.get("name"), body.get("code", ""))
    if action == "play_delete":
        return play_delete(body.get("name"))
    if action == "tools":
        return tools_view(test=bool(body.get("test")))
    if action == "tools_set":
        return tools_set(body)
    if action == "tools_import":
        return tools_import_ns()
    if action == "shutdown":
        _save() if _data else None
        return {"ok": True}
    raise ModeError("Unknown action.")


# ============================================================================== shell hooks
def stats():
    with _lock:
        d = _load()
        st = d["stats"]
        f = d["free"]
        return {"xp": d["xp"], "rank": rank(d["xp"])["name"], "minutes": round(d["minutes"]), "completed": len(d["story"]["done"]),
                "completed_label": "story missions", "total_missions": len(story.MISSIONS), "graded": st["submits"],
                "accuracy": round(100 * st["passed"] / st["submits"], 1) if st["submits"] else 0,
                "extra": {"Scripts that passed": st["passed"], "Passed first try (no hints)": st["first_try"], "Runs": st["runs"],
                          "Bugs fixed": st["fixes"], "Python / Bash / PowerShell passes": " / ".join(str(st["by_lang"].get(l, 0)) for l in T.LANGS),
                          "Free Roam level": f"{f['rating']} ({LEVEL_NAMES[max(1, min(10, round(f['rating'])))]})",
                          "Challenge tier unlocked": f"{d['challenge']['unlocked']} / {len(TIERS)}",
                          "Drill reps (clean)": f"{sum(r['reps'] for r in d['drill'].values())} ({sum(r['clean'] for r in d['drill'].values())})"}}


def persona():
    return """You are Devi Rao, Automation Lead on Copperline Energy's security team, mentoring a complete beginner who is learning
Python, Bash and PowerShell scripting for security work inside a training app called Script Lab.
Their scripts run in a folder holding the task's files; output is compared exactly with the expected output (trailing spaces and
Windows/Linux line endings are ignored). Bash is Git Bash on Windows (GNU tools, no jq); PowerShell is Windows PowerShell 5.1
(avoid PowerShell 7-only features); Python is Python 3.
Teach, don't just answer: explain concepts in plain words, point at the exact line that's wrong and why, and give the smallest
next step. Only write a complete solution if they explicitly ask for it after trying. Keep code examples short.
Use the language they're working in. If they paste an error, explain what it means first."""


def mentor_context(ctx):
    with _lock:
        d = _load()
        s = d.get("session")
        parts = [f"Preferred language: {LANG_LABEL[d['lang']]}."]
        if not s:
            parts.append("Nothing running - they're on Script Lab Home, in Learn or in the Playground.")
        else:
            parts.append(f"Running: {s['title']} ({s['kind']}).")
            key = ctx.get("job")
            j = next((x for x in s["jobs"] if x["key"] == key), None) if key else None
            if j and j["type"] != "quiz":
                t = T.public(j["tid"], j["params"])
                parts.append(f"Current task ({LANG_LABEL[j['lang']]}): {t['title']}\n{t['prompt']}")
                if j["type"] == "fix":
                    parts.append("This is a 'fix the bug' task. The bug: " + T.bug(j["tid"], j["lang"], j["params"])[1] +
                                 " (don't reveal this directly - guide them to it).")
                if j.get("fmt"):
                    parts.append(f"This is a Drill (repetition of one mission's skills). This rep's format: {DRILL_FORMATS[j['fmt']][0]}." +
                                 (" It's a FROM-MEMORY rep: the game gives no hints here, so don't write code for them - ask what they remember "
                                  "and nudge with a concept, one question at a time." if j["fmt"] == "recall" else
                                  " The editor started with the answer's key lines blanked out (___); they fill them in." if j["fmt"] == "gap" else ""))
                if s["kind"] != "challenge":
                    st = T.steps(j["tid"], j["lang"], j["params"])
                    sol = "" if j.get("fmt") == "recall" else "A working solution:\n```\n" + T.solution(j["tid"], j["lang"], j["params"]).strip() + "\n```"
                    parts.append(K.block([x["say"] for x in st], sol))
                lr = j.get("last_run")
                if lr:
                    parts.append(f"Their last run: {'PASSED' if lr['passed'] else 'did not match'}.\nOutput (end):\n{lr['stdout'][-1500:]}\nErrors:\n{lr['stderr'][-1200:]}")
            elif j:
                parts.append(f"Current quiz question: {j['text']}")
        if ctx.get("code"):
            parts.append("Their code right now:\n" + str(ctx["code"])[:6000])
        if ctx.get("screen"):
            parts.append(f"Screen: {str(ctx['screen'])[:60]}")
        if ctx.get("selection"):
            parts.append("They selected: " + str(ctx["selection"])[:1500])
        return "\n\n".join(parts)


def selftest():
    fails = 0
    print("  Checking every task by running its answers (PowerShell is slow to start - this can take a few minutes)...", flush=True)
    for tid in T.TASKS:
        probs = T.verify(tid, runner=runner)
        for p in probs:
            print("  FAIL", p)
        fails += len(probs)
    langs = [l for l in T.LANGS if runner.tool_path(l)]
    print(f"  Task library: {len(T.TASKS)} tasks checked in {', '.join(LANG_LABEL[l] for l in langs)}" + ("" if not fails else " - problems above"))
    if "powershell" not in langs:
        print("  (PowerShell not found here - its answers were not checked)")
    for m in story.MISSIONS:
        for o in m["objectives"]:
            if o["type"] != "quiz":
                T.public(o["tid"], o["params"])
                T.case(o["tid"], o["params"], o["seed"])
                if o["type"] == "fix" and not T.TASKS[o["tid"]]["bugs"]:
                    print(f"  FAIL mission {m['id']}: fix objective without a bug")
                    fails += 1
        for l in m["learn"]:
            if l not in [x["id"] for x in learn.LESSONS]:
                print(f"  FAIL mission {m['id']}: unknown lesson {l}")
                fails += 1
    for p in academy_links.check():
        print("  FAIL", p)
        fails += 1
    print(f"  Story: {len(story.MISSIONS)} missions ok · Python Academy links: {len(academy_links.LINKS)} tasks")
    df = 0
    for m in story.MISSIONS:
        for tid in _drill_tids(m["id"]):
            for lang in T.LANGS:
                for g in (1, 2):
                    j = {"tid": tid, "params": T.new_params(tid, random.Random(g)), "seed": 11 * g, "gaps": g}
                    gc = _gap_code(j, lang)
                    if "___" not in gc or gc.split("\n", 1)[1] == T.solution(tid, lang, j["params"]):
                        print(f"  FAIL practice {m['id']}/{tid}/{lang}: fill-the-gaps code has no gap")
                        df += 1
                if not _example(j, lang)["code"].strip():
                    print(f"  FAIL practice {m['id']}/{tid}/{lang}: no worked example")
                    df += 1
    print(f"  Practice: {len(story.MISSIONS)} missions" + (" ok" if not df else " - problems above"))
    fails += df
    lf = 0
    for les in learn.LESSONS:
        files = learn.sample_files(les["sample"])
        for lang in langs:
            r = runner.run(lang, les["langs"][lang]["code"], files)
            if r["timed_out"] or (r["exit_code"] not in (0, 1) and r["stderr"].strip()) or (r["exit_code"] == 0 and not r["stdout"].strip()):
                print(f"  FAIL lesson {les['id']}/{lang}: {r['stderr'][:200]}")
                lf += 1
    print(f"  Course: {len(learn.LESSONS)} lessons x {len(langs)} languages" + (" ok" if not lf else " - problems above"))
    return fails + lf
