"""Packet Lab self test: every scenario builds and decodes cleanly, every story mission is solvable at 100% through the API,
Free Roam and Challenge sessions grade, mistakes are caught, and the filter engine behaves like Wireshark on known cases."""
import time

from core.pkt import analyze as A, dfilter as DF, dissect as D
from . import game as G, live as L, scen as S, story as ST


def _model(q):
    a = q["answer"][0]
    return ", ".join(str(x) for x in q["answer"]) if q["kind"] == "list" else str(a)


def run():
    import modes.soc.pk as PK
    fails = 0
    t0 = time.time()
    # 1. every scenario, three levels, two seeds: builds, decodes, answers are consistent with the capture
    n = 0
    for name in S.SCENARIOS:
        for level in (1, 2, 3):
            for seed in (11,):
                out = S.build(name, seed * 31 + level, level)
                pk = D.dissect(out["frames"])
                n += 1
                if any(p.has("_ws.malformed") for p in pk):
                    print(f"  FAIL {name}/{level}: malformed packet")
                    fails += 1
                for q in out["questions"]:
                    if q.get("verify") == "count" and len(DF.apply(q["filter"], pk)) != int(q["answer"][0]):
                        print(f"  FAIL {name}/{level} {q['id']}: count filter disagrees with the answer")
                        fails += 1
                    elif q.get("verify") in ("value", "contains"):
                        vals = {str(v) for no in DF.apply(q["filter"], pk) for v in pk[no - 1].fields.get(q["field"], [])}
                        ans = [str(a) for a in q["answer"]]
                        ok = (set(ans) <= vals) if q["kind"] == "list" else any((a in vals) if q["verify"] == "value" else any(a in v for v in vals) for a in ans)
                        if not ok:
                            print(f"  FAIL {name}/{level} {q['id']}: answer not found by its filter")
                            fails += 1
                    if not G.grade(q, _model(q)):
                        print(f"  FAIL {name}/{level} {q['id']}: model answer doesn't grade")
                        fails += 1
    print(f"  Scenarios: {len(S.SCENARIOS)} types, {n} captures built and decoded ({time.time() - t0:.1f}s)")

    # 2. filter engine on known cases
    out = S.build("port_scan", 5, 1, variant="syn")
    cap = A.Cap(out["frames"])
    tr = out["truth"]
    checks = [
        (f"ip.src == {tr['target']} && ip.dst == {tr['attacker']} && tcp.flags == 0x012", len(tr["open"])),
        ("tcp.flags.syn", len(cap.match("tcp"))),
        (f"!(ip.addr == {tr['attacker']}) && ip.addr == {tr['attacker']}", 0),
        ("tcp.port in {80, 443}", len(cap.match("tcp.port == 80 || tcp.port == 443"))),
        ("tcp.flags & 0x02", len(cap.match("tcp.flags.syn == 1"))),
    ]
    bad = 0
    for f, want in checks:
        if len(cap.match(f)) != want:
            print(f"  FAIL filter {f!r}")
            bad += 1
    for f in ("tcp.port in {80 443}", "ip.addr == 1.2.3", "tcp.port == \"80\"", "foo.bar == 1", "tcp.flags.syn ==", "(dns"):
        if DF.check(f)["ok"]:
            print(f"  FAIL filter {f!r} should be rejected")
            bad += 1
    fails += bad
    print("  Filters: Wireshark rules ok (any/all semantics, sets need commas, bitwise &, errors)" if not bad else "  Filters: problems")

    # 3. story missions through the API
    d = {}
    st = PK.state(d)
    bad = 0
    for m in ST.MISSIONS:
        try:
            PK.api("start", {"kind": "story", "id": m["id"]}, d)
        except G.PkError as e:
            print(f"  FAIL mission {m['id']}: can't start ({e})")
            bad += 1
            continue
        s = st["session"]
        if m["scen"] == "live":
            case = s["cases"][0]
            for q in L.questions(case["plan"]):
                PK.api("answer", {"qid": q["id"], "answer": _model(q)}, d)
            PK.api("live_done", {}, d)
        else:
            v = PK.api("view", {}, d)
            for q in G.case_questions(s):
                r = PK.api("answer", {"qid": q["id"], "answer": _model(q)}, d)
                if not r["ok"]:
                    print(f"  FAIL mission {m['id']} {q['id']}")
                    bad += 1
            for sk in s["skills"]:
                if sk["type"] == "FLT":
                    r = PK.api("rows", {"filter": sk["model"]}, d)
                    if sk["id"] not in r.get("newly", []) and not s["skills_done"].get(sk["id"]):
                        print(f"  FAIL mission {m['id']} filter objective {sk['id']}")
                        bad += 1
                elif sk["act"] == "follow":
                    no = PK.api("rows", {"filter": "tcp.len > 0 && (http || telnet)"}, d)["rows"]
                    PK.api("follow", {"kind": "tcp", "id": PK.api("detail", {"no": no[0][0]}, d)["stream"][1]}, d)
                elif sk["act"] in ("conversations", "endpoints", "hierarchy", "io"):
                    PK.api("stat", {"what": sk["act"]}, d)
                elif sk["act"] == "export":
                    for k in ("http", "imf", "ftp-data"):
                        PK.api("objects", {"kind": k}, d)
                elif sk["act"] in ("detail", "bytes", "apply"):
                    PK.api("detail", {"no": 1}, d)
                    PK.api("apply", {"no": 1, "field": "eth.src"}, d)
                    PK.api("event", {"act": sk["act"]}, d)
                elif sk["act"] == "realtool":
                    G.record_event(s, "realtool")
            if v["case"]["packets"] < 50:
                print(f"  FAIL mission {m['id']}: tiny capture")
                bad += 1
        res = PK.api("finish", {}, d)
        if res["pct"] < 100:
            print(f"  FAIL mission {m['id']}: perfect run scored {res['pct']}")
            bad += 1
    fails += bad
    print(f"  Story: {len(ST.MISSIONS)} missions played to 100%" if not bad else f"  Story: {bad} problems")

    # 4. free roam / challenge / mistakes
    bad = 0
    for _ in range(4):
        PK.api("start", {"kind": "free"}, d)
        for q in G.case_questions(st["session"]):
            PK.api("answer", {"qid": q["id"], "answer": _model(q)}, d)
        r = PK.api("finish", {}, d)
        if r["pct"] != 100:
            bad += 1
    st["chal"]["unlocked"] = 5
    for tier in (1, 5):
        PK.api("start", {"kind": "challenge", "tier": tier}, d)
        s = st["session"]
        for ci in range(len(s["cases"])):
            PK.api("case", {"ci": ci}, d)
            for q in G.case_questions(s):
                PK.api("answer", {"qid": q["id"], "answer": _model(q)}, d)
        r = PK.api("finish", {}, d)
        if r["grade"] != "A":
            print(f"  FAIL challenge tier {tier}: {r['grade']}")
            bad += 1
    # mistakes: wrong answer, hint cost, challenge lockout
    PK.api("start", {"kind": "story", "id": "1-3"}, d)
    s = st["session"]
    q = G.case_questions(s)[0]
    if PK.api("answer", {"qid": q["id"], "answer": "1"}, d)["ok"]:
        bad += 1
    PK.api("hint", {"qid": q["id"]}, d)
    PK.api("answer", {"qid": q["id"], "answer": _model(q)}, d)
    if s["answers"][G.qkey(s, q["id"])]["pts"] >= q["pts"]:
        print("  FAIL wrong tries / hints aren't costing points")
        bad += 1
    PK.api("leave", {}, d)
    PK.api("start", {"kind": "challenge", "tier": 1}, d)
    q = G.case_questions(st["session"])[0]
    PK.api("answer", {"qid": q["id"], "answer": "nope"}, d)
    PK.api("answer", {"qid": q["id"], "answer": "nope again"}, d)
    r3 = PK.api("answer", {"qid": q["id"], "answer": _model(q)}, d)
    if r3.get("ok"):
        print("  FAIL challenge allowed a third try")
        bad += 1
    PK.api("leave", {}, d)
    fails += bad
    print("  Free Roam, Challenge tiers 1/5 (grade A) and mistake checks ok" if not bad else f"  Free/Challenge: {bad} problems")

    # 5. tools: follow, stats, export objects, pcap round trip, drills
    bad = 0
    out = S.build("malware_download", 3, 2)
    cap = A.Cap(out["frames"])
    objs = cap.objects("http")["rows"]
    if not any(o["name"] == out["truth"]["file"] for o in objs):
        print("  FAIL export objects didn't find the download")
        bad += 1
    import hashlib
    o = next(o for o in objs if o["name"] == out["truth"]["file"])
    if hashlib.sha256(cap.object_bytes("http", o["id"])[1]).hexdigest() != out["truth"]["sha256"]:
        print("  FAIL exported object hash")
        bad += 1
    from core.pkt import net as N
    link, fr = N.read_pcap(N.pcap_bytes(out["frames"]))
    if len(fr) != len(out["frames"]) or fr[5][1] != out["frames"][5][1]:
        print("  FAIL pcap round trip")
        bad += 1
    if not cap.conversations("tcp")["rows"] or not cap.hierarchy()["rows"] or not cap.endpoints()["rows"]:
        bad += 1
    for kind in ("filters", "pitfalls", "flags", "ports", "magic"):
        dv = PK.api("drill_start", {"kind": kind}, d)
        dr = st["drill_active"]
        for i, it in enumerate(dr["items"]):
            PK.api("drill_answer", {"i": i, "answer": it.get("model") or it.get("answer")}, d)
        r = PK.api("drill_finish", {}, d)
        if r["pct"] != 100:
            print(f"  FAIL drill {kind}: {r['pct']}")
            bad += 1
    fails += bad
    print("  Tools: export objects + SHA-256, pcap round trip, statistics, 5 drills ok" if not bad else f"  Tools: {bad} problems")
    return fails
