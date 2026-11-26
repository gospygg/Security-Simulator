"""Self test: every mission, free roam and challenge session can be solved with the model answers, model detection
rules catch exactly the malicious events, model YARA rules pass, and naive answers fail."""
import json
import random

from . import attack as AT, content as C, hunts as H, yara as Y


def _model_answer(q):
    if q["kind"] == "order":
        return json.dumps(q["answer"])
    return str(q["answer"][0])


def _solve_session(TH, st):
    fails = 0
    s = st["session"]
    for pi in range(len(s["parts"])):
        TH.goto(st, {"i": pi})
        p = s["parts"][pi]
        for q in TH.part_questions(p):
            if q["kind"] == "spl_rule":
                bad = TH.answer(st, {"qid": q["id"], "answer": q["answer"][0].split(" NOT ")[0].split(" parent=")[0]})
                if bad.get("ok"):
                    print("  naive rule passed:", p["name"]); fails += 1
            if q["kind"] == "yara_rule":
                naive = TH.yara_test(st, {"rule": 'rule x { strings: $a = "TRAINING SAMPLE" condition: $a }'})
                if naive["ok"]:
                    print("  naive yara passed"); fails += 1
            r = TH.answer(st, {"qid": q["id"], "answer": _model_answer(q)})
            if not r.get("ok"):
                print("  FAIL", s["title"], p["type"], q["id"], r); fails += 1
        if p["type"] == "intel":
            lk = TH.lookup(st, {"q": TH._intel(p)[1]["sha"]})
            if not lk["found"]:
                print("  intel lookup of the start hash found nothing"); fails += 1
        if p["type"] in ("hunt", "detect"):
            r = TH.search(st, {"q": "index=* | stats count by index"})
            if r["type"] != "table":
                print("  search failed"); fails += 1
        if p["type"] == "yara":
            smp = TH.sample(st, {"name": "sample_a.bin"})
            if not smp["strings"]:
                print("  sample view empty"); fails += 1
    res = TH.finish(st)
    if res["pct"] < 60:
        print("  low score", s["title"], res["pct"]); fails += 1
    return fails


def run():
    import modes.soc.th as TH
    fails = 0
    d = {}
    st = TH.state(d)
    for m in C.MISSIONS:
        TH.start(st, {"kind": "story", "id": m["id"]})
        v = TH.view(st)
        if not v["questions"]:
            print("  no questions", m["id"]); fails += 1
        fails += _solve_session(TH, st)
    if len(st["story"]["done"]) != len(C.MISSIONS):
        print("  not every mission recorded"); fails += 1
    for _ in range(4):
        TH.start(st, {"kind": "free"})
        fails += _solve_session(TH, st)
    for tier in range(1, len(TH.TIERS) + 1):
        st["chal"]["unlocked"] = tier
        TH.start(st, {"kind": "challenge", "tier": tier})
        fails += _solve_session(TH, st)
    # every hunt / detection, several seeds; hunts must be deterministic from the seed
    for name in H.HUNTS:
        for seed in (3, 99):
            TH._hcache.clear()
            a = TH.part_questions({"type": "hunt", "name": name, "seed": seed})
            TH._hcache.clear()
            b = TH.part_questions({"type": "hunt", "name": name, "seed": seed})
            if [q["answer"] for q in a] != [q["answer"] for q in b]:
                print("  hunt not deterministic", name); fails += 1
    for name, dd in H.DETECTIONS.items():
        for seed in range(1, 25):                          # many seeds: a rare bad combination must show up here
            s, built = H.session(seed, dd["scen"])
            if not H.grade_detection(s, built, name, dd["model"])["ok"]:
                print("  model detection failed", name, seed); fails += 1
    for seed in range(1, 30):
        smp, info = Y.samples(seed)
        r = Y.run(info["model"], smp)
        if any(x["match"] != s_["bad"] for x, s_ in zip(r["results"], smp)):
            print("  model yara failed", seed); fails += 1
    # content sanity
    for tid in {t for _o, t in AT.OBS}:
        if tid not in AT.BY_ID:
            print("  OBS technique missing", tid); fails += 1
    for k in C.DRILLS:
        if not C.drill_items(k, random.Random(1)):
            print("  empty drill", k); fails += 1
    for m in C.MISSIONS:
        if m["learn"] not in C.LESSONS:
            print("  missing lesson", m["learn"]); fails += 1
    print(f"  threat intel & hunting: {len(C.MISSIONS)} missions, {len(H.HUNTS)} hunts, {len(H.DETECTIONS)} detections - "
          + ("OK" if not fails else f"{fails} FAIL"))
    return fails
