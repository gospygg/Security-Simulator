"""SOC Analyst - Free Roam: an endless live shift. No timers, no SLA, no pressure.

The network runs in real time. Alerts arrive at a relaxed pace, drawn from the whole scenario library. Difficulty
adapts to how you're doing: a rating from 1 (gentle) to 10 (expert) sets the noise level, how subtle the evidence
is, and which kinds of alerts appear. Do well and it gets richer; struggle and it eases off.
"""
import random
import time

from . import engine as E
from . import scenarios as SC


def default_state():
    return {"rating": 2.0, "triaged": 0, "correct": 0, "score_sum": 0, "history": [], "minutes": 0, "best_streak": 0, "streak": 0}


def profile(rating):
    return {"level": round(0.6 + rating * 0.17, 2)}


def pool(rating):
    max_diff = min(5, 1 + int(rating // 2))
    names = [n for n, v in SC.SCENARIOS.items() if v[2] <= max_diff]
    weights = [1 + (SC.SCENARIOS[n][2] >= max_diff - 1) * rating / 4 for n in names]
    return names, weights


def spawn(s, st, rng, t):
    names, w = pool(st["rating"])
    name = rng.choices(names, weights=w)[0]
    subtle = 1 if st["rating"] >= 6 and rng.random() < 0.6 else 0
    sc = SC.build(name, rng, t, None, subtle)
    return E.inject(s, sc)


def start(st):
    seed = random.randrange(10**9)
    now = time.time()
    s = E.new_session("free", "free", seed, now, 60, profile(st["rating"]), live=True, title="Free Roam shift")
    rng = random.Random(seed)
    for k in range(2):                         # two alerts already waiting
        spawn(s, st, rng, now - rng.uniform(300, 2400))
    s["meta"] = {"next_spawn": now + gap(st["rating"], rng), "rng_n": 0, "start_rating": st["rating"]}
    return s


def gap(rating, rng):
    mean = max(100, 330 - rating * 22)          # seconds between alerts (real time)
    return rng.uniform(mean * 0.6, mean * 1.4)


def tick(s, st):
    """Spawn new alerts when it's time. Skips spawning if the analyst already has 4+ untriaged alerts (no pile-ups)."""
    now = time.time()
    if now - s.get("last_tick", now) > 60:          # app was closed / asleep: don't flood on return
        s["meta"]["next_spawn"] = now + 30
    s["last_tick"] = now
    new = []
    if now >= s["meta"]["next_spawn"]:
        waiting = sum(1 for a in s["alerts"] if not a.get("triage"))
        rng = random.Random(f"{s['seed']}:{s['meta']['rng_n']}")
        s["meta"]["rng_n"] += 1
        if waiting < 4:
            a = spawn(s, st, rng, now - rng.uniform(60, 240))
            a["time"] = now
            new.append(E.public_alert(a))
        s["meta"]["next_spawn"] = now + gap(st["rating"], rng)
    return new


def on_triage(st, grade):
    st["triaged"] += 1
    st["score_sum"] += grade["score"]
    if grade["correct"]:
        st["correct"] += 1
        st["streak"] += 1
        st["best_streak"] = max(st["best_streak"], st["streak"])
    else:
        st["streak"] = 0
    sc = grade["score"]
    old = st["rating"]
    st["rating"] = round(min(10.0, max(1.0, st["rating"] + (0.45 if sc >= 85 else 0.15 if sc >= 65 else -0.5))), 2)
    st["history"] = (st["history"] + [sc])[-50:]
    return {"rating": st["rating"], "change": round(st["rating"] - old, 2)}


def level_name(r):
    return ["", "Gentle", "Gentle", "Easy", "Easy", "Moderate", "Moderate", "Busy", "Busy", "Expert", "Expert"][int(min(10, max(1, r)))]
