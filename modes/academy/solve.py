"""Self-test for Python Academy: every exercise must be solvable and gradable.

For each write/fix exercise and project: the model answer passes on several data seeds (visible + hidden variants), the starting code
fails, a fix's bug fails, the fill-the-gaps version is different from the answer. Every predict question runs and prints something;
every read & explain question has a valid answer. Then a quick play-through of the progress rules, drills and a test-out."""
import random

from core import review


def run():
    from . import UNITS, EX_BY, check_code, check_predict, _expected, ModeError
    from .course import gap_code
    import modes.academy as A
    fails = 0
    n = 0

    def bad(msg):
        nonlocal fails
        fails += 1
        print("  FAIL " + msg)

    import collections
    ids = collections.Counter(x.id for u in UNITS for l in u.lessons for x in l.exercises + l.readers)
    for i, c in ids.items():
        if c > 1:
            bad(f"{i}: two exercises share this id (saved progress would mix them up)")
    for u in UNITS:
        xs = [x for l in u.lessons for x in l.exercises + l.readers] + [u.project] + u.quiz
        for x in xs:
            n += 1
            seeds = [1, 7, 12345] if x.hidden else [1]
            try:
                if x.kind in ("write", "fix"):
                    for sd in seeds:
                        r = check_code(x, x.solution, sd)
                        if not r["passed"]:
                            bad(f"{x.id}: model answer fails (seed {sd}): {r.get('why')} {r.get('diff')} {r['stderr'][-300:]}")
                            break
                    v = x.vars(1)
                    if check_code(x, x.start_code(v), 1)["passed"]:
                        bad(f"{x.id}: the starting code already passes")
                    if x.bug:
                        b = x.bug if isinstance(x.bug, str) else x.bug(v)
                        if check_code(x, b, 1)["passed"]:
                            bad(f"{x.id}: the bug doesn't break it")
                    g = gap_code(x.solution, random.Random(3), 1)
                    if "___" not in g:
                        bad(f"{x.id}: fill-the-gaps has no gap")
                    if not _expected(x, x.vars(1)).strip():
                        bad(f"{x.id}: the answer prints nothing")
                    if not x.hints:
                        bad(f"{x.id}: no hints")
                elif x.kind == "predict":
                    for sd in seeds:
                        out = _expected(x, x.vars(sd))
                        if not out.strip():
                            bad(f"{x.id}: predict code prints nothing")
                        if not check_predict(x, out, sd)["passed"]:
                            bad(f"{x.id}: predict check rejects the right answer")
                elif x.kind == "mcq":
                    if not (x.options and 0 <= x.answer < len(x.options) and x.why):
                        bad(f"{x.id}: options/answer/why missing")
                    if len(set(x.options)) != len(x.options):
                        bad(f"{x.id}: duplicate options")
                    ln = [len(o) for o in x.options]
                    if ln[x.answer] == max(ln) and max(ln) > 1.6 * sorted(ln)[-2]:
                        bad(f"{x.id}: the right option is by far the longest (an answer-length tell)")
                else:
                    bad(f"{x.id}: unknown kind {x.kind}")
            except ModeError as e:
                bad(f"{x.id}: {e}")
    # every unit's test-out builds a full set, the way the game does it; every pick-the-output question has distinct options
    for u in UNITS:
        for sd in (1, 2):
            items = A._quiz_items(u, random.Random(sd))
            if len(items) < A.QUIZ_N:
                bad(f"test-out u{u.n}: only {len(items)} questions could be built (needs {A.QUIZ_N})")
            for it in items:
                if it["type"] == "pick" and (len(set(it["options"])) != len(it["options"]) or not 0 <= it["answer"] < len(it["options"])):
                    bad(f"test-out {it['ex']}: options repeat or the answer is missing")
    print(f"  Exercises: {n} checked" + (" ok" if not fails else ""))

    # play-through on a scratch save
    import tempfile
    from core import store
    old_dir, old_data = store.SAVE_DIR, A._data
    store.SAVE_DIR = tempfile.mkdtemp()
    A._data = None
    review.DISABLED = True
    try:
        h = A.api("hub", {})
        u1 = h["units"][0]
        if not u1["open"] or h["units"][1]["open"]:
            bad("unlocking: unit 1 should be open and unit 2 locked")
        first = u1["lessons"][0]["id"]
        lv = A.api("lesson", {"id": first})
        for e in lv["exercises"]:
            x = EX_BY[e["id"]]
            if x.kind in ("write", "fix"):
                r = A.api("check", {"ex": x.id, "code": x.solution})
            elif x.kind == "predict":
                r = A.api("check", {"ex": x.id, "answer": _expected(x, x.vars(A._seed(x)))})
            else:
                r = A.api("check", {"ex": x.id, "answer": x.answer})
            if not r["passed"]:
                bad(f"play-through: {x.id} didn't pass with its own answer")
        if A.api("hub", {})["units"][0]["lessons"][1]["status"] != "open":
            bad("finishing lesson 1 didn't open lesson 2")
        # a link from Script Lab: a locked lesson opens as a preview, its exercises stay locked, progress untouched
        last = dict(A._data.get("last") or {})
        pv = A.api("lesson", {"id": "11.2", "preview": True})
        if not pv.get("preview") or A._data.get("last") != last:
            bad("preview: a locked lesson didn't open as a preview, or it moved 'last'")
        try:
            A.api("check", {"ex": pv["exercises"][0]["id"], "code": "print(1)"})
            bad("preview: a locked lesson's exercise could be checked")
        except ModeError:
            pass
        try:
            A.api("lesson", {"id": "11.2"})
            bad("preview: a locked lesson opened without preview")
        except ModeError:
            pass
        wx = next(x for x in UNITS[0].lessons[0].exercises if x.drill)
        dv = A.api("drill_start", {"ex": wx.id})["drill"]
        for _ in range(12):
            rep = A._data["session"]["rep"]
            if rep["fmt"] == "read":
                A.api("drill_check", {"answer": _expected(wx, wx.vars(rep["seed"]))})
            else:
                rr = A.api("drill_check", {"code": wx.solution})
                if not rr["passed"]:
                    bad(f"drill: the model answer fails a {rep['fmt']} rep")
                    break
            A.api("drill_next", {})
        if A._data["drill"][wx.id]["level"] < 3:
            bad("drill: clean reps didn't raise the level")
        q = A.api("quiz_start", {"unit": "u1"})["quiz"]
        for it in A._data["session"]["items"]:
            x = EX_BY[it["ex"]]
            ans = x.answer if it["type"] == "mcq" else it["answer"]
            res = A.api("quiz_answer", {"answer": ans})
        if not res.get("passed") or not A.api("hub", {})["units"][1]["open"]:
            bad("test-out: a perfect test-out didn't open unit 2")
        # an older save (content version 1) that had finished Unit 1's lessons and Unit 2's first lesson: after the upgrade nothing
        # it had reached is locked again - finished lessons stay finished, new lessons it had moved past count as finished, the
        # Unit 1 project is still open - and the new exercises show as new
        if A.CONTENT_V > 1:
            A._data = None
            v1 = [x for l in UNITS[0].lessons if l.v == 1 for x in l.exercises if x.v == 1] + [x for x in UNITS[1].lessons[0].exercises if x.v == 1]
            store.save("academy", {"xp": 100, "ex": {x.id: {"done": True} for x in v1}})
            h = A.api("hub", {})
            ls1 = h["units"][0]["lessons"]
            if any(l["status"] != "done" for l in ls1):
                bad("upgrade: a Unit 1 lesson an old save had finished isn't finished any more")
            if h["units"][0]["project"]["status"] != "open":
                bad("upgrade: the Unit 1 project an old save had opened is locked again")
            if not any(l["new"] for l in ls1):
                bad("upgrade: new exercises don't show as new")
            if h["units"][1]["lessons"][0]["status"] != "done":
                bad("upgrade: Unit 2's first lesson (finished) isn't finished any more")
            A._data = None
            store.save("academy", {"xp": 0})
            fresh = A.api("hub", {})
            if fresh["units"][0]["lessons"][1]["status"] != "locked":
                bad("upgrade: a new save got lessons unlocked by the upgrade rule")
        print("  Play-through: unlocking, previews, drills, test-out and upgrades" + (" ok" if not fails else ""))
    finally:
        store.SAVE_DIR, A._data = old_dir, old_data
        review.DISABLED = False
    return fails
