"""Self test: content is well-formed, every exercise can be played perfectly and badly, timers and reports work."""
import json
import re
import time


def _play(M, s, mode):
    """mode: 'best' | 'worst'. Plays the open session to the end through act()."""
    d = M._load()
    while True:
        s = d["session"]
        _di, inj = M._cur(s)
        if not inj:
            return
        M.seen_day()
        v = s["vars"]
        p = s["perm"][inj["id"]]
        if inj["type"] == "decide":
            want = 2 if mode == "best" else min(o["g"] for o in inj["opts"])
            shown = next(i for i, oi in enumerate(p) if inj["opts"][oi]["g"] == want)
            r = M.act({"choice": shown})
        elif inj["type"] == "ask":
            ans = M.fill(inj["answer"], v) if mode == "best" else next(M.fill(c, v) for c in inj["choices"] if c != inj["answer"])
            r = M.act({"answer": ans})
            while not r.get("done"):
                r = M.act({"answer": ans})
        elif inj["type"] == "order":
            items = [M.fill(x, v) for x in inj["items"]]
            r = M.act({"order": items if mode == "best" else list(reversed(items))})
            while not r.get("done"):
                r = M.act({"order": items if mode == "best" else list(reversed(items))})
        else:
            right = [inj["rows"][i][1] for i in p]
            given = right if mode == "best" else [next(c for c in inj["choices"] if c != a) for a in right]
            r = M.act({"rows": given})
        if not r.get("done"):
            raise AssertionError(f"inject {inj['id']} did not complete")


def run():
    import modes.ir as M
    from . import learn as LN, scen as SC
    fails = 0

    def bad(msg):
        nonlocal fails
        print("  FAIL", msg)
        fails += 1

    # ---- content checks
    ids = set()
    for k, sc in SC.SCENARIOS.items():
        sets_flags = {o.get("flag") for _d, inj in M.flat(k) for o in inj.get("opts", []) if o.get("flag")}
        hosts = {h for h, _r in sc["hosts"]}
        for _d, inj in M.flat(k):
            if inj["id"] in ids:
                bad(f"duplicate inject id {inj['id']}")
            ids.add(inj["id"])
            if inj["who"] not in SC.CAST:
                bad(f"{inj['id']}: unknown sender {inj['who']}")
            if inj["phase"] not in SC.PHASES:
                bad(f"{inj['id']}: unknown phase {inj['phase']}")
            if inj["type"] == "decide":
                if sum(1 for o in inj["opts"] if o["g"] == 2) != 1:
                    bad(f"{inj['id']}: needs exactly one best option")
                for o in inj["opts"]:
                    for h in o["hosts"]:
                        if h not in hosts:
                            bad(f"{inj['id']}: option sets unknown host {h}")
                    for mk in o["fx"]:
                        if mk not in dict((a, b) for a, b, _c in SC.METRICS):
                            bad(f"{inj['id']}: unknown metric {mk}")
            if inj["type"] == "ask" and inj["answer"] not in inj["choices"]:
                bad(f"{inj['id']}: answer not among choices")
            if inj["type"] == "match" and any(b not in inj["choices"] for _a, b in inj["rows"]):
                bad(f"{inj['id']}: match answer not among choices")
            for h in inj.get("sets", {}):
                if h not in hosts:
                    bad(f"{inj['id']}: sets unknown host {h}")
            for fl in inj.get("ifflag", {}):
                if fl not in sets_flags:
                    bad(f"{inj['id']}: ifflag {fl} is never set")
        for seed in range(6):
            s = M.new_session("free", "free", k, "t", seed=seed)
            blob = json.dumps([M._pub_inject(s, inj) for _d, inj in M.flat(k)] + [M._best_text(s, inj) for _d, inj in M.flat(k)] + list(s["hosts"]))
            left = re.findall(r"\{[a-z_]+\}", blob)
            if left:
                bad(f"{k}: unfilled placeholders {set(left)}")
    # ---- play every story exercise perfectly, then a bad run
    d = M._load()
    saved = json.loads(json.dumps(d))
    try:
        d.update(xp=0, story={"done": {}}, free={"rating": 10, "runs": 0, "answered": 0, "correct": 0}, chal={"unlocked": 1, "best": {}},
                 aars=[], session=None)
        for m in M.STORY:
            M.start({"kind": "story", "id": m["id"]})
            _play(M, d["session"], "best")
            r = M.finish()
            if r["pct"] != 100 or r["stars"] != 3:
                bad(f"story {m['id']} perfect run scored {r['pct']}%")
            if "## What went well" not in r["aar"]:
                bad("AAR missing sections")
        if len(d["story"]["done"]) != len(M.STORY):
            bad("story missions not all recorded")
        for k in SC.ORDER:
            d["session"] = M.new_session("free", "free", k, "worst")
            _play(M, d["session"], "worst")
            r = M.finish()
            if r["pct"] > 20:
                bad(f"{k}: worst run still scored {r['pct']}%")
            if min(x["v"] for x in r["metrics"]) >= 60 and k != "orientation":
                bad(f"{k}: bad decisions didn't hurt any metric")
        # free roam + every challenge tier
        M.start({"kind": "free"})
        _play(M, d["session"], "best")
        M.finish()
        for tier in range(1, len(M.TIERS) + 1):
            d["chal"]["unlocked"] = tier
            M.start({"kind": "challenge", "tier": tier})
            _play(M, d["session"], "best")
            r = M.finish()
            if r["grade"] != "A":
                bad(f"challenge tier {tier} perfect run graded {r['grade']}")
        # per-inject timeout
        d["chal"]["unlocked"] = 1
        M.start({"kind": "challenge", "tier": 1})
        d["session"]["inj_started"] = time.time() - 1000
        r = M.act({"choice": 0})
        if not r.get("timeout"):
            bad("per-inject timeout not applied")
        d["session"]["ends"] = time.time() - 1
        v = M.view()
        if v["session"] is not None or not v.get("ended"):
            bad("challenge clock did not end the session")
        # views + mentor context during a session
        M.start({"kind": "story", "id": "1"})
        v = M.view()
        if not v["inject"] or not v["metrics"] or not v["show_intro"]:
            bad("view missing parts")
        if "CURRENT INJECT" not in M.mentor_context({}):
            bad("mentor context missing the inject")
        d["session"] = None
        for k in LN.DRILLS:
            items = LN.drill_items(k)
            if not items or any(it["answer"] not in it["choices"] for it in items):
                bad(f"drill {k} broken")
    finally:
        d.clear()
        d.update(saved)
    n = sum(len(M.flat(k)) for k in SC.SCENARIOS)
    print(f"  Incident Response: {len(SC.SCENARIOS)} exercises, {n} injects, {len(LN.LESSONS)} lessons - " + ("OK" if not fails else f"{fails} FAIL"))
    return fails
