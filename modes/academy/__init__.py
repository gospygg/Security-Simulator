"""Python Academy: Python from zero, aimed at security scripting.

Units of lessons. Each lesson is a short read with runnable examples, then exercises (write / fix / predict / read & explain) that the
game checks by running your code - against the data you see AND two hidden variants, so the code has to really work. Every write/fix
exercise has a Drill: endless reps of the same concept with fresh data, the format climbing from reading code to writing it from memory.
Each unit ends in a project; finishing it (or passing the unit's test-out) opens the next unit.

Fully separate from every other mode: its own save folder (save/academy/), runner, settings, notes, mentor, stats and reset.
"""
import random
import threading
import time

from core import coachkey as K, review, store
from . import runner as R
from .course import gap_code
from . import u01, u02, u03, u04, u05, u06, u07, u08, u09, u10, u11, u12, u13, u14

META = {"id": "academy", "name": "Python Academy", "icon": "🐍"}
_lock = threading.RLock()
_data = None
UNITS = [u01.UNIT, u02.UNIT, u03.UNIT, u04.UNIT, u05.UNIT, u06.UNIT, u07.UNIT, u08.UNIT, u09.UNIT, u10.UNIT, u11.UNIT, u12.UNIT, u13.UNIT, u14.UNIT]
COMING = []
UNIT_BY = {u.id: u for u in UNITS}
LESSON_BY, EX_BY, EX_UNIT = {}, {}, {}
for _u in UNITS:
    for _l in _u.lessons:
        LESSON_BY[_l.id] = _l
        for _x in _l.exercises:
            EX_BY[_x.id] = _x
            EX_UNIT[_x.id] = _u
    EX_BY[_u.project.id] = _u.project
    EX_UNIT[_u.project.id] = _u
    for _x in _u.quiz + [r for _l in _u.lessons for r in _l.readers]:
        EX_BY[_x.id] = _x
        EX_UNIT[_x.id] = _u
# the newest content version: saves from before it keep every lesson they'd finished finished (see _migrate)
CONTENT_V = max([_l.v for _u in UNITS for _l in _u.lessons] + [_x.v for _x in EX_BY.values()])
RANKS = [(0, "Hello, World"), (150, "Script Kiddie (the good kind)"), (500, "Junior Scripter"), (1200, "Automation Analyst"), (2500, "Tool Builder"),
         (4500, "Security Developer"), (7500, "Detection Engineer")]
DRILL_FORMATS = {"read": ("Read it", "Read the code, then type what it prints."), "gap": ("Fill the gaps", "Key lines are blanked out as ___. Put them back."),
                 "fix": ("Fix the bug", "Almost right. Find and fix the bug."), "write": ("Write it", "Blank editor. Hints are allowed."),
                 "recall": ("From memory", "Blank editor, no hints, no answer.")}
DRILL_LEVELS = ["New", "Guided", "Getting it", "Solid", "Strong", "Locked in"]
XP = {"write": 10, "fix": 10, "predict": 6, "mcq": 5, "project": 60}
QUIZ_N, QUIZ_PASS = 6, 5


class ModeError(Exception):
    pass


def _load():
    global _data
    if _data is None:
        d = store.load("academy")
        fresh = "xp" not in d
        d.setdefault("xp", 0)
        d.setdefault("minutes", 0.0)
        d.setdefault("last_seen", time.time())
        d.setdefault("ex", {})          # exercise id -> {done, attempts, hints, revealed, first_try, t}
        d.setdefault("seeds", {})       # exercise id -> the seed of the data you're working on now
        d.setdefault("drafts", {})      # exercise id -> your code so far
        d.setdefault("units", {})       # unit id -> {tested_out, quiz_best}
        d.setdefault("drill", {})       # exercise id -> {level, streak, reps, clean, best, last}
        d.setdefault("session", None)   # a drill or a test-out in progress
        d.setdefault("last", None)      # where you were: {"page", "id"}
        d.setdefault("stats", {"checks": 0, "passes": 0, "first_try": 0, "runs": 0, "hints": 0, "reveals": 0, "examples": 0})
        d.setdefault("les_done", {})    # lesson id -> True: finished before new exercises arrived, so it stays finished
        d.setdefault("cv_start", CONTENT_V if fresh else 1)   # the content version this save started on (newer things show as new)
        d.setdefault("cv", CONTENT_V if fresh else 1)
        _data = d
        _migrate(d)
    return _data


def _save():
    store.save("academy", _data)


def _count_time():
    d = _load()
    now = time.time()
    gap = now - d.get("last_seen", now)
    if 0 < gap < 300:
        d["minutes"] += gap / 60
    d["last_seen"] = now


def rank(xp):
    cur, nxt = RANKS[0], None
    for i, (need, name) in enumerate(RANKS):
        if xp >= need:
            cur = (need, name)
            nxt = RANKS[i + 1][0] if i + 1 < len(RANKS) else None
    return {"name": cur[1], "next": nxt}


def _xp(n):
    _load()["xp"] += n
    return n


# ------------------------------------------------------------------ progress and unlocking
def _ex_done(x):
    return bool(_load()["ex"].get(x.id, {}).get("done"))


def _lesson_done(l):
    return bool(_load()["les_done"].get(l.id)) or all(_ex_done(x) for x in l.exercises)


def _migrate(d):
    """New content never re-locks anything you'd reached. For each content version a save hasn't seen yet: a lesson whose older
    exercises were all passed stays finished, and a brand-new lesson counts as finished if you'd already finished every older lesson
    before it in its unit (or the unit). Its exercises still show as new, to do whenever you like."""
    done = lambda xid: bool(d["ex"].get(xid, {}).get("done"))
    for ver in range(d.get("cv", 1) + 1, CONTENT_V + 1):
        for u in UNITS:
            unit_done = done(u.project.id) or bool(d["units"].get(u.id, {}).get("tested_out"))
            before_ok = True                     # every older lesson so far in this unit is finished
            for l in u.lessons:
                if l.v >= ver:                   # a lesson that's new in this version
                    if unit_done or before_ok:
                        d["les_done"][l.id] = True
                    continue
                old = [x for x in l.exercises if x.v < ver]
                if d["les_done"].get(l.id) or (old and all(done(x.id) for x in old)):
                    d["les_done"][l.id] = True
                else:
                    before_ok = False
    d["cv"] = CONTENT_V


def _unit_done(u):
    st = _load()["units"].get(u.id, {})
    return _ex_done(u.project) or bool(st.get("tested_out"))


def _unit_open(u):
    i = UNITS.index(u)
    return i == 0 or _unit_done(UNITS[i - 1])


def _lesson_open(l):
    u = next(u for u in UNITS if l in u.lessons)
    if not _unit_open(u):
        return False
    if _unit_done(u):
        return True
    i = u.lessons.index(l)
    return i == 0 or _lesson_done(u.lessons[i - 1])


def _project_open(u):
    return _unit_open(u) and (_unit_done(u) or all(_lesson_done(l) for l in u.lessons))


def _ex_open(x):
    if x.project:
        return _project_open(EX_UNIT[x.id])
    return _lesson_open(x.lesson)


def _seed(x):
    d = _load()
    if x.id not in d["seeds"]:
        d["seeds"][x.id] = random.randrange(1, 10 ** 9)
    return d["seeds"][x.id]


# ------------------------------------------------------------------ checking
_cache = {}


def _expected(x, v):
    """Expected output for this exercise and data: what the reference solution prints."""
    key = (x.id, repr(sorted(v.items())) if isinstance(v, dict) else repr(v))
    if key not in _cache:
        if x.kind == "predict":
            code = x.predict_code(v)
        else:
            code = x.given(v) + x.solution + x.probe_code(v)
        r = R.run(code, x.files(v), x.stdin(v), setup=x.setup(v), args=x.argv(v))
        if r["timeout"] or r["code"] not in (0, None) and r["stderr"]:
            raise ModeError(f"Internal: the reference answer for {x.id} failed:\n{r['stderr'][-600:]}")
        _cache[key] = r["stdout"]
        if len(_cache) > 400:
            _cache.pop(next(iter(_cache)))
    return _cache[key]


def _diff(exp, got):
    e, g = R.norm(exp), R.norm(got)
    for i in range(max(len(e), len(g))):
        a = e[i] if i < len(e) else None
        b = g[i] if i < len(g) else None
        if a != b:
            return {"line": i + 1, "expected": a, "got": b}
    return None


def check_code(x, code, seed):
    """Run code for exercise x on the visible data (and, if it passes, the hidden variants). Returns a result dict."""
    v = x.vars(seed)
    full = x.given(v) + code + x.probe_code(v)
    r = R.run(full, x.files(v), x.stdin(v), setup=x.setup(v), args=x.argv(v))
    exp = _expected(x, v)
    res = {"stdout": r["stdout"], "stderr": r["stderr"], "timeout": r["timeout"], "expected": exp, "passed": False, "given_lines": x.given(v).count("\n"),
           "probe": x.probe_code(v).strip() or None}
    if r["timeout"]:
        res["why"] = "Your code ran for more than 10 seconds and was stopped. Is there a loop that never ends?"
        return res
    if r["stderr"].strip() and r["code"]:
        res["why"] = "Your code crashed - read the error below, bottom line first."
        return res
    dif = _diff(exp, r["stdout"])
    if dif:
        res["diff"] = dif
        res["why"] = "The output isn't quite right yet." if r["stdout"].strip() else "Your code didn't print anything."
        return res
    if x.hidden:
        for hv in x.hidden_vars(seed):
            hr = R.run(x.given(hv) + code + x.probe_code(hv), x.files(hv), x.stdin(hv), setup=x.setup(hv), args=x.argv(hv))
            if hr["timeout"] or _diff(_expected(x, hv), hr["stdout"]):
                res["why"] = ("It works for the data you can see, but not for different data. Use the variables from the gray box instead of typing their "
                              "values into your code.")
                res["hidden_fail"] = True
                return res
    res["passed"] = True
    return res


def check_predict(x, answer, seed):
    v = x.vars(seed)
    exp = _expected(x, v)
    ok = R.norm(exp) == R.norm(answer)
    return {"passed": ok, "expected": exp if ok else None, "diff": None if ok else _diff(exp, answer),
            "why": "" if ok else "Not quite. Trace it line by line: what does each line print?"}


# ------------------------------------------------------------------ public views
def ex_view(x, seed=None, fmt=None):
    d = _load()
    seed = _seed(x) if seed is None else seed
    v = x.vars(seed)
    st = d["ex"].get(x.id, {})
    out = {"id": x.id, "kind": x.kind, "title": x.title, "prompt": x.text(v), "done": bool(st.get("done")), "project": x.project,
           "hints_total": len(x.hints), "hints_used": st.get("hints", 0), "hints": x.hints[:st.get("hints", 0)], "revealed": bool(st.get("revealed")),
           "drill": x.drill, "steps": x.steps, "new": x.v > d["cv_start"] and not st.get("done")}
    if x.kind in ("write", "fix"):
        out["given"] = x.given(v)
        out["files"] = x.files(v)
        out["code"] = d["drafts"].get(x.id) if d["drafts"].get(x.id) is not None else x.start_code(v)
        out["start"] = x.start_code(v)
        out["new_data"] = x.hidden
        out["argv"] = x.argv(v)
        out["lab"] = bool(x.setup(v))
        if st.get("revealed"):
            out["solution"] = x.solution
        dr = d["drill"].get(x.id)
        out["drill_level"] = {"level": dr["level"], "name": DRILL_LEVELS[dr["level"]], "reps": dr["reps"]} if dr else None
    elif x.kind == "predict":
        out["code"] = x.predict_code(v)
        if st.get("revealed"):
            out["solution"] = _expected(x, v)
    elif x.kind == "mcq":
        out["options"] = x.options
        if st.get("done") or st.get("revealed"):
            out["answer"] = x.answer
            out["why"] = x.why
    return out


def _status(x):
    if x.project:
        return "done" if _ex_done(x) else ("open" if _project_open(EX_UNIT[x.id]) else "locked")
    return "done" if _ex_done(x) else ("open" if _lesson_open(x.lesson) else "locked")


def hub():
    d = _load()
    units = []
    for u in UNITS:
        st = d["units"].get(u.id, {})
        ls = []
        for l in u.lessons:
            n = len(l.exercises)
            k = sum(_ex_done(x) for x in l.exercises)
            ls.append({"id": l.id, "title": l.title, "done": k, "total": n, "status": "done" if _lesson_done(l) else ("open" if _lesson_open(l) else "locked"),
                       "new": any(x.v > d["cv_start"] and not _ex_done(x) for x in l.exercises)})
        units.append({"id": u.id, "n": u.n, "title": u.title, "blurb": u.blurb, "lessons": ls, "open": _unit_open(u), "done": _unit_done(u),
                      "tested_out": bool(st.get("tested_out")), "quiz_best": st.get("quiz_best"),
                      "project": {"id": u.project.id, "title": u.project.title, "status": _status(u.project)}})
    s = d.get("session")
    total = sum(len(l.exercises) for u in UNITS for l in u.lessons)
    done = sum(_ex_done(x) for u in UNITS for l in u.lessons for x in l.exercises)
    return {"units": units, "coming": [{"n": n, "title": t} for n, t in COMING], "xp": d["xp"], "rank": rank(d["xp"]),
            "progress": {"done": done, "total": total}, "session": {"kind": s["kind"], "title": s["title"]} if s else None,
            "last": d.get("last"), "next": _next_step(), "drills": len(d["drill"]), "all_done": all(_unit_done(u) for u in UNITS)}


def _next_step():
    for u in UNITS:
        if not _unit_open(u):
            return None
        for l in u.lessons:
            if not _lesson_done(l) and not _unit_done(u):
                return {"page": "lesson", "id": l.id, "label": f"Lesson {l.id}: {l.title}"}
        if not _unit_done(u):
            return {"page": "project", "id": u.id, "label": f"Unit {u.n} project: {u.project.title.replace('Project: ', '')}"}
    return None


def lesson_view(lid, preview=False):
    """preview=True (a link from another section): a lesson you haven't reached opens to read and run its
    examples; its exercises stay locked and nothing about your progress changes."""
    l = LESSON_BY.get(str(lid))
    if not l:
        raise ModeError("Unknown lesson.")
    is_open = _lesson_open(l)
    if not is_open and not preview:
        raise ModeError("Finish the lesson before this one first (or pass the unit's test-out).")
    d = _load()
    if is_open:
        d["last"] = {"page": "lesson", "id": l.id}
    u = next(u for u in UNITS if l in u.lessons)
    i = u.lessons.index(l)
    nxt = u.lessons[i + 1].id if i + 1 < len(u.lessons) else None
    return {"id": l.id, "title": l.title, "body": l.body, "key": l.key, "unit": {"id": u.id, "n": u.n, "title": u.title},
            "exercises": [ex_view(x) for x in l.exercises], "prev": u.lessons[i - 1].id if i else None, "next": nxt,
            "next_open": bool(nxt) and _lesson_open(LESSON_BY[nxt]), "project_open": _project_open(u), "done": _lesson_done(l),
            "preview": not is_open}


def project_view(uid):
    u = UNIT_BY.get(str(uid))
    if not u:
        raise ModeError("Unknown unit.")
    if not _project_open(u):
        raise ModeError("The project opens when you've finished every lesson in this unit.")
    _load()["last"] = {"page": "project", "id": u.id}
    i = UNITS.index(u)
    return {"unit": {"id": u.id, "n": u.n, "title": u.title}, "ex": ex_view(u.project), "done": _ex_done(u.project),
            "next_unit": UNITS[i + 1].id if i + 1 < len(UNITS) else None}


def reference():
    """Key points of every lesson you've opened - a growing cheat sheet."""
    out = []
    for u in UNITS:
        ls = [{"id": l.id, "title": l.title, "key": l.key} for l in u.lessons if _lesson_open(l) and l.key]
        if ls:
            out.append({"n": u.n, "title": u.title, "lessons": ls})
    return {"units": out}


# ------------------------------------------------------------------ actions on one exercise
def _get_ex(body, need_open=True):
    x = EX_BY.get(str(body.get("ex")))
    if not x or x.id.startswith("q"):
        raise ModeError("Unknown exercise.")
    if need_open and not _ex_open(x):
        raise ModeError("That exercise isn't open yet.")
    return x


def do_run(body):
    x = _get_ex(body)
    d = _load()
    v = x.vars(_seed(x))
    code = str(body.get("code", ""))
    d["drafts"][x.id] = code
    d["stats"]["runs"] += 1
    r = R.run(x.given(v) + code + x.probe_code(v), x.files(v), x.stdin(v), setup=x.setup(v), args=x.argv(v))
    return {"stdout": r["stdout"], "stderr": r["stderr"], "timeout": r["timeout"], "written": r["written"], "given_lines": x.given(v).count("\n"),
            "probe": x.probe_code(v).strip() or None}


def do_check(body):
    x = _get_ex(body)
    d = _load()
    st = d["ex"].setdefault(x.id, {"done": False, "attempts": 0, "hints": 0, "revealed": False})
    seed = _seed(x)
    if x.kind in ("write", "fix"):
        code = str(body.get("code", ""))
        d["drafts"][x.id] = code
        res = check_code(x, code, seed)
    elif x.kind == "predict":
        res = check_predict(x, str(body.get("answer", "")), seed)
    else:
        try:
            pick = int(body.get("answer"))
        except (TypeError, ValueError):
            raise ModeError("Pick an answer.")
        res = {"passed": pick == x.answer, "why": x.why}
        if pick == x.answer or st["attempts"] >= 1:
            res["answer"] = x.answer
    st["attempts"] += 1
    d["stats"]["checks"] += 1
    if res["passed"]:
        d["stats"]["passes"] += 1
        first = not st["done"]
        if first:
            clean = st["attempts"] == 1 and not st["hints"] and not st["revealed"]
            if clean:
                d["stats"]["first_try"] += 1
            base = XP["project"] if x.project else XP[x.kind]
            res["xp"] = _xp(base if not st["revealed"] else max(1, base // 5))
            st["first_try"] = clean
        st["done"] = True
        st["t"] = time.time()
        if x.kind in ("write", "fix"):
            res["solution"] = x.solution        # once you've passed, compare with the model answer
        if x.project and first:
            u = EX_UNIT[x.id]
            review.save("academy", "project-" + u.id, {"title": x.title, "score": 100 if res.get("xp", 0) >= XP["project"] else 50,
                                                       "review": [{"q": x.title, "ok": True, "a": "Your code passed every check.", "code": str(body.get("code", ""))}]})
        if x.lesson and _lesson_done(x.lesson):
            res["lesson_done"] = True
        if x.project:
            res["unit_done"] = True
    return res


def do_hint(body):
    x = _get_ex(body)
    d = _load()
    st = d["ex"].setdefault(x.id, {"done": False, "attempts": 0, "hints": 0, "revealed": False})
    if st["hints"] >= len(x.hints):
        raise ModeError("No more hints - try 'Show me the answer' if you're stuck.")
    st["hints"] += 1
    d["stats"]["hints"] += 1
    return {"hints": x.hints[:st["hints"]], "left": len(x.hints) - st["hints"]}


def do_reveal(body):
    x = _get_ex(body)
    d = _load()
    st = d["ex"].setdefault(x.id, {"done": False, "attempts": 0, "hints": 0, "revealed": False})
    st["revealed"] = True
    d["stats"]["reveals"] += 1
    return ex_view(x)


def do_new_data(body):
    x = _get_ex(body)
    if not x.hidden:
        raise ModeError("This exercise doesn't use data.")
    d = _load()
    d["seeds"][x.id] = random.randrange(1, 10 ** 9)
    return ex_view(x)


def do_reset_code(body):
    x = _get_ex(body)
    _load()["drafts"].pop(x.id, None)
    return ex_view(x)


def do_example(body):
    code = str(body.get("code", ""))[:20000]
    _load()["stats"]["examples"] += 1
    r = R.run(code)
    return {"stdout": r["stdout"], "stderr": r["stderr"], "timeout": r["timeout"]}


# ------------------------------------------------------------------ Drill: one concept on repeat
def _drill_rec(xid):
    return _load()["drill"].setdefault(xid, {"level": 0, "streak": 0, "reps": 0, "clean": 0, "best": 0, "last": 0})


def _drill_fmt(x, level, rng):
    ladder = {0: [("gap", 1)], 1: [("gap", 1)], 2: [("gap", 3), ("fix", 2)], 3: [("write", 3), ("fix", 1)],
              4: [("write", 3), ("recall", 2), ("fix", 1)], 5: [("recall", 4), ("write", 1), ("fix", 1)]}
    if level > 0 and rng.random() < 0.15:
        level -= 1
    opts = [(f, w) for f, w in ladder[level] if f != "fix" or x.bug]
    if not opts:
        opts = [("write", 1)]
    return rng.choices([f for f, _ in opts], [w for _, w in opts])[0], level


def _drill_rep(x):
    rng = random.Random()
    rec = _drill_rec(x.id)
    fmt, at = _drill_fmt(x, rec["level"], rng)
    seed = rng.randrange(1, 10 ** 9)
    return {"fmt": fmt, "seed": seed, "gaps": 2 if at >= 2 else 1, "done": False, "attempts": 0, "hints": 0, "revealed": False,
            "draft": None, "key": f"{x.id}-{seed}"}


def drill_start(body):
    x = _get_ex(body)
    if not x.drill:
        raise ModeError("This exercise has no drill.")
    d = _load()
    cur = d.get("session")
    if cur and cur["kind"] == "quiz" and not cur.get("finished"):
        raise ModeError("Finish (or leave) the test-out first.")
    d["session"] = {"kind": "drill", "ex": x.id, "title": f"Drill: {x.title}", "rep": _drill_rep(x), "reps": 0, "t0": time.time()}
    return drill_view()


def _drill_code(x, rep):
    v = x.vars(rep["seed"])
    if rep["fmt"] == "gap":
        return gap_code(x.solution, random.Random(rep["seed"]), rep["gaps"])
    if rep["fmt"] == "fix":
        return x.start_code(v) if x.kind == "fix" else (x.bug if isinstance(x.bug, str) else x.bug(v))
    if rep["fmt"] in ("write", "recall"):
        return "# Write it from scratch (the gray box above runs first)\n" if x.given(x.vars(rep["seed"])) else "# Write it from scratch\n"
    return ""


def drill_view():
    d = _load()
    s = d.get("session")
    if not s or s["kind"] != "drill":
        return {"drill": None}
    x = EX_BY[s["ex"]]
    rep = s["rep"]
    v = x.vars(rep["seed"])
    rec = _drill_rec(x.id)
    out = {"title": x.title, "ex": x.id, "lesson": x.lesson.id if x.lesson else None, "prompt": x.text(v), "fmt": rep["fmt"],
           "fmt_label": DRILL_FORMATS[rep["fmt"]][0], "fmt_help": DRILL_FORMATS[rep["fmt"]][1], "done": rep["done"],
           "level": rec["level"], "level_name": DRILL_LEVELS[rec["level"]], "levels": DRILL_LEVELS, "streak": rec["streak"], "reps": rec["reps"],
           "clean": rec["clean"], "hints_total": 0 if rep["fmt"] == "recall" else len(x.hints), "hints": x.hints[:rep["hints"]], "key": rep["key"],
           "given": x.given(v), "files": x.files(v), "argv": x.argv(v), "lab": bool(x.setup(v))}
    if rep["fmt"] == "read":
        out["code"] = x.given(v) + x.solution
    else:
        out["code"] = rep["draft"] if rep["draft"] is not None else _drill_code(x, rep)
        out["start"] = _drill_code(x, rep)
    if rep["revealed"] or rep["done"]:
        out["solution"] = x.solution if rep["fmt"] != "read" else _expected(x, v)
    return {"drill": out}


def _drill_sess():
    s = _load().get("session")
    if not s or s["kind"] != "drill":
        raise ModeError("No drill is running.")
    return s, EX_BY[s["ex"]], s["rep"]


def drill_run(body):
    s, x, rep = _drill_sess()
    if rep["fmt"] == "read":
        raise ModeError("On a Read it rep you type what the code prints - no running it first!")
    v = x.vars(rep["seed"])
    rep["draft"] = str(body.get("code", ""))
    r = R.run(x.given(v) + rep["draft"] + x.probe_code(v), x.files(v), x.stdin(v), setup=x.setup(v), args=x.argv(v))
    return {"stdout": r["stdout"], "stderr": r["stderr"], "timeout": r["timeout"], "written": r["written"], "given_lines": x.given(v).count("\n"),
            "probe": x.probe_code(v).strip() or None}


def drill_check(body):
    d = _load()
    s, x, rep = _drill_sess()
    rep["attempts"] += 1
    if rep["fmt"] == "read":
        v = x.vars(rep["seed"])
        exp = _expected(x, v)
        ok = R.norm(exp) == R.norm(str(body.get("answer", "")))
        res = {"passed": ok, "diff": None if ok else _diff(exp, str(body.get("answer", ""))),
               "why": "" if ok else "Not quite - trace it line by line. Try again, or Skip to see the answer."}
    else:
        rep["draft"] = str(body.get("code", ""))
        res = check_code(x, rep["draft"], rep["seed"])
    if res["passed"] and not rep["done"]:
        rep["done"] = True
        rec = _drill_rec(x.id)
        clean = not rep["revealed"] and not rep["hints"] and rep["attempts"] <= 2
        before = rec["level"]
        rec["reps"] += 1
        rec["last"] = time.time()
        s["reps"] += 1
        if clean:
            rec["clean"] += 1
            rec["streak"] += 1
            if rec["streak"] >= 2 and rec["level"] < 5:
                rec["level"] += 1
                rec["streak"] = 0
        else:
            rec["streak"] = 0
            if rep["revealed"] or rep["hints"] >= 3:
                rec["level"] = max(0, rec["level"] - 1)
        rec["best"] = max(rec["best"], rec["level"])
        if rec["level"] != before:
            res["drill_level"] = {"from": before, "to": rec["level"], "name": DRILL_LEVELS[rec["level"]]}
        res["clean"] = clean
        res["xp"] = _xp(2 + before if clean else 1)
        res["solution"] = x.solution if rep["fmt"] != "read" else None
    return res


def drill_hint():
    s, x, rep = _drill_sess()
    if rep["fmt"] == "recall":
        raise ModeError("From memory means no hints. Skip if you're stuck - the next reps go back to guided formats.")
    if rep["hints"] >= len(x.hints):
        raise ModeError("No more hints.")
    rep["hints"] += 1
    return {"hints": x.hints[:rep["hints"]]}


def drill_reveal():
    s, x, rep = _drill_sess()
    if rep["fmt"] == "recall":
        raise ModeError("No answers on a From memory rep. Skip it - the next reps go back to guided formats.")
    rep["revealed"] = True
    return drill_view()


def drill_next():
    s, x, rep = _drill_sess()
    rec = _drill_rec(x.id)
    if not rep["done"]:
        rec["streak"] = 0
        if rep["fmt"] == "recall":
            rec["level"] = max(0, rec["level"] - 1)
    s["rep"] = _drill_rep(x)
    return drill_view()


# ------------------------------------------------------------------ Test-out: skip a unit you already know
def quiz_start(body):
    u = UNIT_BY.get(str(body.get("unit")))
    if not u:
        raise ModeError("Unknown unit.")
    if not _unit_open(u):
        raise ModeError("This unit isn't open yet.")
    d = _load()
    items = _quiz_items(u, random.Random())
    d["session"] = {"kind": "quiz", "unit": u.id, "title": f"Unit {u.n} test-out", "items": items, "i": 0, "answers": [], "right": 0, "t0": time.time()}
    return quiz_view()


def _quiz_items(u, rng):
    mcqs = [x for l in u.lessons for x in l.exercises if x.kind == "mcq"] + u.quiz
    rng.shuffle(mcqs)
    items = [{"ex": x.id, "type": "mcq"} for x in mcqs[:2]]
    pool = _pick_pool(u)
    rng.shuffle(pool)
    for x in pool:
        if len(items) >= QUIZ_N:
            break
        it = _pick_item(x, rng)
        if it:
            items.append(it)
    for x in mcqs[2:]:                       # a unit with little readable code (the practice network) tops up with more explain questions
        if len(items) >= QUIZ_N:
            break
        items.append({"ex": x.id, "type": "mcq"})
    rng.shuffle(items)
    return items


def _pick_pool(u):
    """Code worth reading for a test-out: data-driven exercises (and the old "what does it print" questions) whose whole story is
    on screen - no hidden files, lab or command line."""
    xs = [r for l in u.lessons for r in l.readers] + [x for l in u.lessons for x in l.exercises if x.kind in ("write", "fix") and x.make]
    return [x for x in xs if not (x.setup_fn or x.stdin_fn)]


def _shown_code(x, v):
    if x.kind == "predict":
        return x.predict_code(v)
    head = ""
    for name, body in (x.files(v) or {}).items():         # files the code reads, shown as comments so the whole story is on screen
        lines = str(body).rstrip("\n").split("\n")
        if len(lines) > 12:
            return None
        head += f"# --- {name} contains:\n" + "".join(f"#   {ln}\n" for ln in lines)
    if x.argv(v):
        head += "# --- run as: python main.py " + " ".join(x.argv(v)) + "\n"
    return (head + "\n" if head else "") + x.given(v) + x.solution + x.probe_code(v)


# Typical slips, used to make the wrong answers of a pick-the-output question: each one changes a single thing in the code, and the
# changed code is run on the SAME data. So every wrong option is something a near-miss reading of this code would print - you can't
# spot the right one by matching numbers or by its length; you have to read the code.
_SLIPS = [(r">=", ">"), (r"(?<![<>=!])>(?!=)", ">="), (r"<=", "<"), (r"(?<![<>=!])<(?!=)", "<="), (r"==", "!="), (r" and ", " or "), (r" or ", " and "),
          (r"\[0\]", "[-1]"), (r"\[-1\]", "[0]"), (r"\[1\]", "[0]"), (r"\[2\]", "[1]"), (r"\[(\d+)\]", lambda m: f"[{int(m.group(1)) + 1}]"),
          (r"\[:(\d+)\]", lambda m: f"[:{int(m.group(1)) + 1}]"), (r"\[(-?\d+):\]", lambda m: f"[{int(m.group(1)) + 1}:]"), (r" \+ 1\b", ""),
          (r" - 1\b", ""), (r"//", "%"), (r"(?<!/)/(?!/)", "//"), (r"%(?=\s)", "//"), (r"\.lower\(\)", ""), (r"\.upper\(\)", ".lower()"),
          (r"\.strip\(\)", ""), (r"\+= 1\b", "+= 2"), (r"reverse=True", "reverse=False"), (r"sorted\(([^()]*)\)", r"sorted(\1, reverse=True)"),
          (r"\bbreak\b", "continue"), (r"\bTrue\b", "False"), (r"\bnot ", ""), (r"\bmax\(", "min("), (r"\bmin\(", "max("),
          (r"round\(([^,()]+), 1\)", r"round(\1, 2)"), (r'", "\.join', '",".join'), (r'" \| "', '"|"'), (r"\.split\(\)", '.split(" ")'),
          (r"range\((\w+), (\w+) \+ 1\)", r"range(\1, \2)"), (r"range\((\w+)\)", r"range(1, \1)"), (r"\.items\(\)", ".items()"),
          (r"\blen\(", "1 + len("),
          # numbers in comparisons and arithmetic one off, formats, and the standard library's look-alike choices
          (r"(?<=[<>=] )(\d+)\b", lambda m: str(int(m.group(1)) + 1)), (r"(?<=[<>=] )(\d+)\b", lambda m: str(int(m.group(1)) - 1)),
          (r"(?<=[*+-] )(\d+)\b", lambda m: str(int(m.group(1)) + 1)), (r":\.1f", ":.2f"), (r":\.2f", ":.1f"), (r":>", ":<"), (r":<", ":>"),
          (r"\bsha256\b", "sha1"), (r"\bmd5\b", "sha1"), (r"\bsha1\b", "md5"), (r"is_private", "is_global"), (r"is_global", "is_private"),
          (r"most_common\((\d+)\)", lambda m: f"most_common({int(m.group(1)) + 1})"), (r"%H", "%M"), (r"%M", "%H"), (r"%d", "%m"),
          (r"\.days\b", ".seconds"), (r"\.seconds\b", ".days"), (r"\.title\(\)", ".capitalize()"), (r"\.count\(", ".find("),
          (r"\.find\(", ".rfind("), (r"\.startswith\(", ".endswith("), (r"\.endswith\(", ".startswith("), (r"\.keys\(\)", ".values()"),
          (r"\.values\(\)", ".keys()"), (r"\.append\(", ".insert(0, "), (r"\bsum\(", "len("), (r'"\\n"\.join', '" ".join'),
          # regular expressions: one quantifier or class off
          (r"\\d\+", r"\\d"), (r"\\w\+", r"\\w"), (r"\\d\{(\d)\}", lambda m: "\\d{" + str(int(m.group(1)) + 1) + "}"), (r"\\s\+", " "),
          (r"\.group\(1\)", ".group(0)"), (r"\.group\(2\)", ".group(1)"), (r"re\.IGNORECASE", "0"), (r"\[0-9\]", "[1-9]"),
          (r"\bfindall\b", "split"), (r"\bcount=1\b", "count=0")]


def _slips(code, rng):
    import re as _re
    outs = []
    for pat, rep in _SLIPS:
        for m in _re.finditer(pat, code):
            new = code[:m.start()] + (rep(m) if callable(rep) else m.expand(rep)) + code[m.end():]
            if new != code:
                outs.append(new)
    rng.shuffle(outs)
    return outs


def _pick_item(x, rng):
    """A pick-the-output question: the code with this data, its real output, and what near-miss versions of the same code print for
    the same data."""
    seed = rng.randrange(1, 10 ** 9)
    v = x.vars(seed)
    shown = _shown_code(x, v)
    if shown is None:
        return None
    try:
        right = "\n".join(R.norm(_expected(x, v)))
    except ModeError:
        return None
    if not right.strip() or len(right) > 400:
        return None
    pre = "" if x.kind == "predict" else x.given(v)
    body = x.predict_code(v) if x.kind == "predict" else x.solution + x.probe_code(v)
    outs = [right]
    for alt in _slips(body, rng)[:24]:
        r = R.run(pre + alt, x.files(v), x.stdin(v), setup=x.setup(v), args=x.argv(v), timeout=3)
        if r["timeout"] or r["stderr"].strip():
            continue
        o = "\n".join(R.norm(r["stdout"]))
        if o.strip() and o not in outs:
            outs.append(o)
        if len(outs) == 4:
            break
    if len(outs) < 3:
        return None
    order = list(range(len(outs)))
    rng.shuffle(order)
    return {"ex": x.id, "type": "pick", "seed": seed, "options": [outs[i] for i in order], "answer": order.index(0)}


def _quiz_item(it):
    x = EX_BY[it["ex"]]
    if it["type"] == "mcq":
        return {"type": "mcq", "prompt": x.text({}), "options": x.options}
    return {"type": "pick", "prompt": "What does this code print? Pick the exact output.", "code": _shown_code(x, x.vars(it["seed"])),
            "options": it["options"]}


def quiz_view():
    s = _load().get("session")
    if not s or s["kind"] != "quiz":
        return {"quiz": None}
    u = UNIT_BY[s["unit"]]
    out = {"unit": {"id": u.id, "n": u.n, "title": u.title}, "n": len(s["items"]), "i": s["i"], "right": s["right"], "need": QUIZ_PASS,
           "finished": s.get("finished", False), "answers": s["answers"]}
    if not out["finished"]:
        out["item"] = _quiz_item(s["items"][s["i"]])
    else:
        out["passed"] = s["right"] >= QUIZ_PASS
    return {"quiz": out}


def quiz_answer(body):
    d = _load()
    s = d.get("session")
    if not s or s["kind"] != "quiz" or s.get("finished"):
        raise ModeError("No test-out is running.")
    it = s["items"][s["i"]]
    x = EX_BY[it["ex"]]
    if it["type"] == "mcq":
        try:
            ok = int(body.get("answer")) == x.answer
        except (TypeError, ValueError):
            raise ModeError("Pick an answer.")
        right = x.options[x.answer]
        expl = x.why
    else:
        try:
            ok = int(body.get("answer")) == it["answer"]
        except (TypeError, ValueError):
            raise ModeError("Pick an answer.")
        right = it["options"][it["answer"]]
        expl = ""
    s["answers"].append({"ok": ok, "right": right, "why": expl, "q": _quiz_item(it)})
    s["right"] += ok
    s["i"] += 1
    res = {"ok": ok, "right": right, "why": expl}
    if s["i"] >= len(s["items"]):
        s["finished"] = True
        u = UNIT_BY[s["unit"]]
        st = d["units"].setdefault(u.id, {})
        st["quiz_best"] = max(st.get("quiz_best") or 0, s["right"])
        passed = s["right"] >= QUIZ_PASS
        res["finished"] = True
        res["passed"] = passed
        res["score"] = s["right"]
        if passed and not st.get("tested_out"):
            st["tested_out"] = True
            res["xp"] = _xp(40)
        review.save("academy", "quiz-" + u.id, {"title": s["title"], "score": round(100 * s["right"] / len(s["items"])),
                                                "review": [{"q": a["q"].get("code") or a["q"]["prompt"], "ok": a["ok"], "a": a["right"], "why": a["why"]}
                                                           for a in s["answers"]]})
    return res


# ------------------------------------------------------------------ dispatch
READONLY = {"hub", "lesson", "project", "reference", "drill_view", "quiz_view", "run_get"}


def api(action, body):
    with _lock:
        _load()
        _count_time()
        r = _api(action, body or {})
        if action not in READONLY or action in ("lesson", "project"):
            _save()
        return r


def _api(action, body):
    d = _load()
    if action == "shutdown":
        return {"ok": True}
    if action == "hub":
        return hub()
    if action == "lesson":
        return lesson_view(body.get("id"), bool(body.get("preview")))
    if action == "project":
        return project_view(body.get("id"))
    if action == "reference":
        return reference()
    if action == "run":
        return do_run(body)
    if action == "check":
        return do_check(body)
    if action == "hint":
        return do_hint(body)
    if action == "reveal":
        return do_reveal(body)
    if action == "new_data":
        return do_new_data(body)
    if action == "reset_code":
        return do_reset_code(body)
    if action == "draft":
        x = _get_ex(body)
        d["drafts"][x.id] = str(body.get("code", ""))[:50000]
        return {"ok": True}
    if action == "example":
        return do_example(body)
    if action == "drill_start":
        return drill_start(body)
    if action == "drill_view":
        return drill_view()
    if action == "drill_run":
        return drill_run(body)
    if action == "drill_check":
        return drill_check(body)
    if action == "drill_hint":
        return drill_hint()
    if action == "drill_reveal":
        return drill_reveal()
    if action == "drill_next":
        return drill_next()
    if action == "drill_draft":
        s, x, rep = _drill_sess()
        rep["draft"] = str(body.get("code", ""))[:50000]
        return {"ok": True}
    if action == "quiz_start":
        return quiz_start(body)
    if action == "quiz_view":
        return quiz_view()
    if action == "quiz_answer":
        return quiz_answer(body)
    if action == "leave":
        d["session"] = None
        return {"ok": True}
    if action == "run_get":
        return {"run": review.get("academy", str(body.get("key")))}
    raise ModeError("Unknown action.")


def stats():
    with _lock:
        d = _load()
        st = d["stats"]
        lessons = [l for u in UNITS for l in u.lessons]
        return {"xp": d["xp"], "rank": rank(d["xp"])["name"], "minutes": round(d["minutes"]), "completed": sum(_lesson_done(l) for l in lessons),
                "completed_label": "lessons", "total_missions": len(lessons), "graded": st["checks"],
                "accuracy": round(100 * st["passes"] / st["checks"], 1) if st["checks"] else 0,
                "extra": {"Exercises passed": sum(1 for v in d["ex"].values() if v.get("done")), "Passed on the first try": st["first_try"],
                          "Units finished": sum(_unit_done(u) for u in UNITS), "Projects built": sum(_ex_done(u.project) for u in UNITS),
                          "Code runs": st["runs"], "Examples run": st["examples"], "Hints used": st["hints"], "Answers shown": st["reveals"],
                          "Drill reps (clean)": f"{sum(r['reps'] for r in d['drill'].values())} ({sum(r['clean'] for r in d['drill'].values())})"}}


def persona():
    return """You are Dr. Ada Reyes, a patient senior security engineer who teaches Python to new analysts at Copperline Energy's security academy
(a fictional company). The trainee is learning Python from zero, aimed at security scripting: log parsing, IOC extraction, automation.
Explain in plain language with tiny examples, one idea at a time, and always connect it to security work. Never assume knowledge from later
lessons: stick to what the current lesson has taught unless they ask. Encourage reading error messages bottom-up. When they're stuck, ask what
they expect the code to do, then point at the exact line or concept - don't hand over the finished code unless they explicitly ask for the answer."""


def mentor_context(ctx):
    with _lock:
        d = _load()
        screen = str(ctx.get("screen") or "")
        parts = [f"Screen: {screen or 'home'}."]
        s = d.get("session")
        if s and s["kind"] == "quiz" and not s.get("finished") and screen == "quiz":
            u = UNIT_BY[s["unit"]]
            parts.append(f"They are taking the Unit {u.n} ({u.title}) test-out. It is graded: do NOT tell them answers or what code prints. "
                         "You may explain general concepts from the unit.")
            return "\n".join(parts)
        if s and s["kind"] == "drill" and screen == "drill":
            x = EX_BY[s["ex"]]
            rep = s["rep"]
            v = x.vars(rep["seed"])
            parts.append(f"Drill (repetition practice) on: {x.title} (lesson {x.lesson.id if x.lesson else '-'}). Format: {DRILL_FORMATS[rep['fmt']][0]}.")
            parts.append("Task: " + x.text(v))
            if x.given(v):
                parts.append("Given (already run before their code):\n" + x.given(v))
            if rep["fmt"] == "recall":
                parts.append("FROM-MEMORY rep: no hints and no code from you. Ask what they remember and nudge with one concept at a time.")
            else:
                parts.append(K.block(x.hints, "Model answer:\n```python\n" + x.solution.strip() + "\n```" if rep["fmt"] != "read" else ""))
            return "\n".join(parts)
        xid = ctx.get("ex")
        x = EX_BY.get(str(xid)) if xid else None
        if x and _ex_open(x):
            v = x.vars(_seed(x))
            where = f"the Unit {EX_UNIT[x.id].n} project" if x.project else f"lesson {x.lesson.id} ({x.lesson.title})"
            parts.append(f"Exercise {x.id} in {where}: {x.title} ({x.kind}).")
            parts.append("Task: " + x.text(v))
            if x.kind in ("write", "fix") and x.given(v):
                parts.append("Given (already run before their code):\n" + x.given(v))
            if x.kind == "predict":
                parts.append("Code they must predict the output of:\n" + x.predict_code(v))
            if x.kind == "mcq":
                parts.append("Options: " + " / ".join(x.options))
            code = d["drafts"].get(x.id)
            if code and x.kind in ("write", "fix"):
                parts.append("Their code right now:\n" + code[:3000])
            if x.project:
                parts.append("This is a unit PROJECT: coach with the steps and concepts only - never write the solution or whole lines for them.")
                parts.append(K.block(x.steps + x.hints))
            elif x.kind == "mcq":
                parts.append(K.block([K.qa("Correct option", x.options[x.answer]), x.why]))
            elif x.kind == "predict":
                parts.append(K.block(["Trace each line in order.", K.qa("Output", _expected(x, v).strip().replace("\n", " / "))]))
            else:
                parts.append(K.block(x.hints, "Model answer:\n```python\n" + x.solution.strip() + "\n```"))
        lid = ctx.get("lesson")
        if lid and str(lid) in LESSON_BY and not x:
            l = LESSON_BY[str(lid)]
            parts.append(f"They are reading lesson {l.id}: {l.title}. Key points: " + "; ".join(l.key))
        return "\n".join(parts)


def selftest():
    from . import solve
    return solve.run()
