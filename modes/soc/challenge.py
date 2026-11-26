"""SOC Analyst - Challenge: the ONLY place in SOC mode with timers and pressure.

Rush shifts: a timed shift with a pre-filled queue, new alerts arriving, and SLA clocks per alert. Ten tiers from
Beginner to Expert; a B or better unlocks the next tier. (Incident drills live in drill.py.)
"""
import random
import time

from . import engine as E
from . import scenarios as SC

SLA = {"critical": 180, "high": 300, "medium": 480, "low": 720}       # seconds to triage, by the rule's severity
TIERS = [
    # (name, minutes, starting alerts, new alerts, max scenario difficulty, noise, subtle chance)
    ("Beginner I", 8, 3, 2, 1, 0.6, 0.0), ("Beginner II", 8, 4, 2, 2, 0.8, 0.0), ("Novice", 10, 4, 3, 2, 1.0, 0.1),
    ("Apprentice", 10, 5, 3, 3, 1.1, 0.2), ("Analyst", 12, 5, 4, 3, 1.3, 0.3), ("Seasoned", 12, 6, 4, 4, 1.5, 0.4),
    ("Veteran", 14, 6, 5, 4, 1.7, 0.5), ("Senior", 14, 7, 5, 5, 1.9, 0.6), ("Elite", 15, 7, 6, 5, 2.2, 0.7),
    ("Expert", 15, 8, 7, 5, 2.6, 0.8),
]


def default_state():
    return {"unlocked": 1, "best": {}, "runs": []}


def start(tier):
    name, mins, n0, n1, maxd, noise, subtle = TIERS[tier - 1]
    seed = random.randrange(10**9)
    rng = random.Random(seed)
    now = time.time()
    s = E.new_session("challenge", f"rush{tier}", seed, now, 60, {"level": noise}, live=True, title=f"Rush shift - {name}")
    names = [n for n, v in SC.SCENARIOS.items() if v[2] <= maxd]
    for i in range(n0):
        a = E.inject(s, SC.build(rng.choice(names), rng, now - rng.uniform(120, 2400), None, 1 if rng.random() < subtle else 0))
        a["time"] = now - (n0 - i) * 5
        a["sla_due"] = now + SLA[a["severity"]]
    plan = sorted(rng.uniform(40, mins * 60 - 90) for _ in range(n1))
    s["meta"] = {"tier": tier, "ends": now + mins * 60, "plan": plan, "spawned": 0, "names": names, "subtle": subtle, "done": False}
    return s


def tick(s):
    now = time.time()
    m = s["meta"]
    new = []
    if m["done"]:
        return new
    while m["spawned"] < len(m["plan"]) and now >= s["started"] + m["plan"][m["spawned"]]:
        rng = random.Random(f"{s['seed']}:{m['spawned']}")
        a = E.inject(s, SC.build(rng.choice(m["names"]), rng, now - rng.uniform(60, 300), None, 1 if rng.random() < m["subtle"] else 0))
        a["time"] = now
        a["sla_due"] = now + SLA[a["severity"]]
        m["spawned"] += 1
        new.append(E.public_alert(a))
    return new


def clock(s):
    now = time.time()
    return {"remaining": max(0, round(s["meta"]["ends"] - now)), "sla": {a["id"]: round(a.get("sla_due", now) - now) for a in s["alerts"]
                                                                         if not a.get("triage") and a["time"] <= now}}


def finish(s, st):
    m = s["meta"]
    m["done"] = True
    vis = E.visible_alerts(s)
    pts, mx, breaches, correct = 0, 0, 0, 0
    rows = []
    for a in vis:
        mx += 100
        if a.get("triage"):
            g = a["triage"]["score"]
            late = a["triage"]["t"] > a.get("sla_due", 1e18)
            breaches += late
            correct += a["triage"]["correct"]
            got = max(0, g - (25 if late else 0))
            pts += got
            rows.append({"id": a["id"], "title": a["title"], "score": g, "late": late, "correct": a["triage"]["correct"],
                         "answer": a["triage"]["answer"]["disposition_label"], "why": a["truth"]["why"]})
        else:
            breaches += 1
            rows.append({"id": a["id"], "title": a["title"], "score": 0, "late": True, "correct": False, "untriaged": True,
                         "answer": E.SC.DISP[a["truth"]["disposition"]], "why": a["truth"]["why"]})
    score = round(100 * pts / max(1, mx))
    grade = "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 65 else "D" if score >= 50 else "F"
    tier = m["tier"]
    if grade in ("A", "B") and st["unlocked"] == tier and tier < len(TIERS):
        st["unlocked"] = tier + 1
    prev = st["best"].get(str(tier))
    if not prev or score > prev["score"]:
        st["best"][str(tier)] = {"score": score, "grade": grade}
    st["runs"] = (st["runs"] + [{"t": time.time(), "tier": tier, "score": score, "grade": grade}])[-60:]
    return {"tier": tier, "tier_name": TIERS[tier - 1][0], "score": score, "grade": grade, "alerts": len(vis), "correct": correct,
            "breaches": breaches, "rows": rows, "unlocked": st["unlocked"]}
