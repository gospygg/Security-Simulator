"""Gives each mode some believable progress so the manual's pictures show a game in use, not an empty one.
Only for taking the manual's pictures. It replaces save/<mode>/progress.json, so it refuses to run unless
MANUAL_DEMO=1 is set, and it keeps a copy of the real file as progress.before-demo.json.
Run it while the game is closed:  set MANUAL_DEMO=1 && python tools/manual/demo.py"""
import json
import os
import shutil
import sys
import time

APP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, APP)


def _write(mode, data):
    d = os.path.join(APP, "save", mode)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "progress.json")
    if os.path.exists(p) and not os.path.exists(p.replace("progress.json", "progress.before-demo.json")):
        shutil.copy(p, p.replace("progress.json", "progress.before-demo.json"))
    json.dump(data, open(p, "w", encoding="utf-8"), indent=1)


def soc():
    from modes.soc import story
    now = time.time()
    done = {}
    for m in story.MISSIONS:
        if m["chapter"] <= 6:
            sc = 96 if m["id"].endswith(("1", "4")) else 84 if m["id"].endswith(("2", "5")) else 72
            done[m["id"]] = {"score": sc, "stars": story.stars(sc), "t": now - 86400}
    _write("soc", {
        "xp": 4870, "minutes": 612.0, "story": {"done": done},
        "free": {"rating": 4.35, "triaged": 37, "correct": 30, "score_sum": 2960, "history": [80, 92, 65, 100, 85], "minutes": 96,
                 "best_streak": 9, "streak": 3},
        "challenge": {"unlocked": 3, "best": {"1": {"grade": "A", "score": 94}, "2": {"grade": "B", "score": 83}}, "runs": []},
        "drill": {"active": None, "history": [{"title": "Phishing to ransomware", "level": "training", "score": 88, "grade": "B",
                                               "date": "2026-11-24 19:12"}]},
        "stats": {"triaged": 52, "correct": 43, "missions": len(done), "alerts_seen": 61, "searches": 188, "cases": 3, "reports": 1},
        "session": None, "last_seen": now})


def script():
    from modes.script import story
    now = time.time()
    done = {}
    for m in story.MISSIONS:
        if m["chapter"] <= 3:
            sc = 95 if m["id"].endswith(("1", "4")) else 82 if m["id"].endswith(("2", "5")) else 70
            done[m["id"]] = {"score": sc, "stars": 3 if sc >= 90 else 2 if sc >= 70 else 1, "t": now - 86400}
    _write("script", {
        "xp": 1640, "minutes": 305.0, "lang": "python", "story": {"done": done},
        "free": {"rating": 4.2, "solved": 23, "attempted": 27, "streak": 2, "best_streak": 7, "history": [], "recent": []},
        "challenge": {"unlocked": 3, "best": {"1": {"score": 96, "grade": "A"}, "2": {"score": 84, "grade": "B"}}, "runs": []},
        "stats": {"runs": 410, "submits": 96, "passed": 71, "first_try": 38, "hints": 44, "fixes": 6, "quizzes": 12,
                  "by_lang": {"python": 52, "bash": 13, "powershell": 6}},
        "drill": {"1-3": {"level": 5, "streak": 0, "reps": 16, "clean": 13, "best": 5, "last": now - 86400},
                  "2-2": {"level": 3, "streak": 1, "reps": 9, "clean": 6, "best": 3, "last": now - 7200},
                  "2-3": {"level": 1, "streak": 1, "reps": 3, "clean": 2, "best": 1, "last": now - 3600}},
        "drill_return": None, "session": None, "last_seen": now})


def appsec():
    from modes.appsec import story
    now = time.time()
    done = {}
    for m in story.MISSIONS:
        if m["chapter"] <= 7:
            sc = 94 if m["id"].endswith(("1", "4")) else 81 if m["id"].endswith(("2", "5")) else 73
            done[m["id"]] = {"score": sc, "stars": 3 if sc >= 90 else 2 if sc >= 70 else 1, "t": now - 86400}
    _write("appsec", {
        "xp": 5340, "minutes": 540.0, "story": {"done": done},
        "free": {"rating": 3.8, "solved": 19, "attempted": 22, "streak": 4, "best_streak": 6, "recent": []},
        "challenge": {"unlocked": 3, "best": {"1": {"score": 95, "grade": "A"}, "2": {"score": 82, "grade": "B"}}, "runs": []},
        "stats": {"exploits": 31, "flags": 9, "reviews": 12, "review_score": 1010, "triaged": 24, "triage_right": 20, "regex": 4, "reports": 1,
                  "vulns": {"sqli": 8, "xss": 6, "idor": 3}},
        "session": None, "last_seen": now})


def helpdesk():
    from modes.helpdesk import story
    now = time.time()
    done = {}
    for m in story.MISSIONS:
        if m["chapter"] <= 6:
            sc = 93 if m["id"].endswith(("1", "4")) else 85 if m["id"].endswith(("2", "5")) else 74
            done[m["id"]] = {"score": sc, "stars": 3 if sc >= 90 else 2 if sc >= 70 else 1, "t": now - 86400}
    _write("helpdesk", {
        "xp": 4310, "minutes": 480.0, "story": {"done": done},
        "free": {"rating": 4.6, "solved": 28, "attempted": 31, "streak": 5, "best_streak": 9, "recent": []},
        "challenge": {"unlocked": 4, "best": {"1": {"score": 92, "grade": "A"}, "2": {"score": 88, "grade": "B"}, "3": {"score": 81, "grade": "B"}}, "runs": []},
        "session": None, "last_seen": now})


def vuln():
    from modes.vuln import story
    now = time.time()
    done = {}
    for m in story.MISSIONS:
        if m["chapter"] <= 5:
            sc = 94 if m["id"].endswith(("1", "4")) else 83 if m["id"].endswith(("2", "5")) else 72
            done[m["id"]] = {"score": sc, "stars": 3 if sc >= 90 else 2 if sc >= 70 else 1, "t": now - 86400}
    _write("vuln", {
        "xp": 3120, "minutes": 395.0, "story": {"done": done},
        "free": {"rating": 4.1, "solved": 17, "attempted": 19, "streak": 3, "best_streak": 7, "recent": []},
        "challenge": {"unlocked": 3, "best": {"1": {"score": 93, "grade": "A"}, "2": {"score": 85, "grade": "B"}}, "runs": []},
        "session": None, "last_seen": now})


def forensics():
    from modes.forensics import story
    now = time.time()
    done = {}
    for m in story.MISSIONS:
        if m["chapter"] <= 3:
            pct = 95 if m["id"].endswith("1") else 84 if m["id"].endswith("2") else 76
            done[m["id"]] = {"pct": pct, "stars": 3 if pct >= 90 else 2 if pct >= 70 else 1, "t": now - 86400}
    _write("forensics", {
        "xp": 1520, "minutes": 210.0, "story": {"done": done},
        "free": {"rating": 41, "cases": 9, "answered": 52, "correct": 44, "recent": []},
        "chal": {"unlocked": 2, "best": {"1": {"pct": 91, "grade": "A"}}}, "drills": [],
        "session": None, "last_seen": now})


def academy():
    from modes.academy import UNITS, XP
    now = time.time()
    ex, xp, n = {}, 0, 0
    lessons = [l for u in UNITS[:5] for l in u.lessons] + list(UNITS[5].lessons[:2])     # Units 1-5 done, Unit 6 under way
    for l in lessons:
        for x in l.exercises:
            ex[x.id] = {"done": True, "attempts": 1 + n % 3, "hints": n % 4 == 0, "revealed": False, "first_try": n % 3 == 0, "t": now - 3600 * (len(ex) + 1)}
            xp += XP[x.kind]
            n += 1
    for u in UNITS[:5]:
        if u.n != 4:
            ex[u.project.id] = {"done": True, "attempts": 3, "hints": 1, "revealed": False, "first_try": False, "t": now - 7200}
            xp += XP["project"]
    l3 = UNITS[5].lessons[2]
    ex[l3.exercises[0].id] = {"done": True, "attempts": 2, "hints": 0, "revealed": False, "first_try": False, "t": now - 600}
    first = [x.id for x in UNITS[1].lessons[3].exercises if x.kind == "write"][:2]
    drill = {i: {"level": 3 - k, "streak": 1, "reps": 9 - 3 * k, "clean": 6 - 2 * k, "best": 3 - k, "last": now - 5000} for k, i in enumerate(first)}
    _write("academy", {
        "xp": xp + 40 + 30, "minutes": 410.0, "last_seen": now, "ex": ex, "seeds": {}, "drafts": {},
        "units": {"u4": {"tested_out": True, "quiz_best": 6}}, "drill": drill, "session": None,
        "last": {"page": "lesson", "id": l3.id},
        "stats": {"checks": 212, "passes": 151, "first_try": 58, "runs": 486, "hints": 37, "reveals": 4, "examples": 120}})


def ir():
    now = time.time()
    done = {"1": {"pct": 92, "stars": 3, "t": now - 172800}, "2": {"pct": 81, "stars": 2, "t": now - 86400}, "3": {"pct": 74, "stars": 2, "t": now - 43200}}
    _write("ir", {
        "xp": 1180, "minutes": 150.0, "story": {"done": done},
        "free": {"rating": 38, "runs": 4, "answered": 46, "correct": 33, "recent": []},
        "chal": {"unlocked": 2, "best": {"1": {"pct": 88, "grade": "B"}}},
        "stats": {"exercises": 7, "injects": 82, "best": 58, "harmful": 6, "hints": 5, "timeouts": 1, "checks": 21, "checks_ok": 17},
        "aars": [], "drills": [], "session": None, "last_seen": now})


def examprep():
    import random
    from core import store
    from modes.examprep import OBJECTIVES, exam as EX
    rng = random.Random(7)
    now = time.time()
    b = EX.load_bank(store.SAVE_DIR)
    # accuracy per objective: mostly strong, a few weak spots, one not practiced yet
    target = {"1.1": .9, "1.2": .85, "1.3": .8, "1.4": .88, "1.5": .9, "1.6": .55, "2.1": .72, "2.2": .83, "2.3": .78, "2.4": .92,
              "3.1": .86, "3.2": .9, "3.3": .64, "4.1": None, "4.2": .82}
    qrec = {}
    for obj, acc in target.items():
        if acc is None:
            continue
        qs = [q for q in b["by"].values() if q["obj"] == obj]
        for q in rng.sample(qs, min(14, len(qs))):
            hist = [1 if rng.random() < acc else 0 for _ in range(rng.randint(1, 3))]
            box = 0 if not hist[-1] else min(5, sum(hist))
            qrec[q["sid"]] = {"seen": len(hist), "right": sum(hist), "box": box, "due": now + (rng.randint(-2, 9) * 86400 if hist[-1] else 0),
                              "last": bool(hist[-1]), "hist": hist}
    pbq = {}
    for pid, best, last, n in [("controls", 100, 100, 2), ("ioc_sources", 88, 88, 1), ("nmap_scan", 93, 86, 3), ("cmd_injection", 75, 75, 1),
                               ("recon_lab", 83, 72, 2), ("autopsy_lab", 100, 100, 1)]:
        pbq[pid] = {"attempts": n, "best": best, "last": last, "history": [{"pct": last, "t": now - 86400}]}
    day = 86400
    results = [
        {"mode": "practice", "title": "Practice set - 25 questions", "pct": 76, "points": 19, "of": 25, "secs": 2710, "t": now - 9 * day},
        {"mode": "practice", "title": "Practice set - 25 questions", "pct": 84, "points": 21, "of": 25, "secs": 2480, "t": now - 6 * day},
        {"mode": "mock", "title": "Mock exam - CS0-004", "pct": 79, "points": 77.4, "of": 98, "secs": 8920, "t": now - 5 * day, "scaled": 732, "pass": False},
        {"mode": "weak", "title": "Weak spots - 20 questions", "pct": 70, "points": 14, "of": 20, "secs": 1340, "t": now - 3 * day},
        {"mode": "practice", "title": "Practice set - 50 questions", "pct": 88, "points": 44, "of": 50, "secs": 5100, "t": now - 2 * day},
        {"mode": "mock", "title": "Mock exam - CS0-004", "pct": 86, "points": 84.3, "of": 98, "secs": 8410, "t": now - day, "scaled": 788, "pass": True},
    ]
    _write("examprep", {"pbq": pbq, "qrec": qrec, "results": results, "last_set": None, "session": None, "minutes": 1430.0, "last_seen": now})


def campaign():
    _write("campaign", {})          # an empty campaign - the recipes play what each picture needs (your real one is backed up first)


def main():
    if os.environ.get("MANUAL_DEMO") != "1":
        print("This replaces your saved progress with demo progress for the manual's pictures.")
        print("Set MANUAL_DEMO=1 to run it (your real progress is copied to progress.before-demo.json first).")
        return 1
    soc()
    script()
    academy()
    appsec()
    helpdesk()
    vuln()
    forensics()
    ir()
    examprep()
    campaign()
    print("Demo progress written.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
