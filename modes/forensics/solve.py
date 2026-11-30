"""Digital Forensics self test: every case builds a valid image whose answers the in-game Autopsy can actually find,
every story mission plays to 100%, Free Roam / Challenge grade, mistakes are caught, drills work."""
import hashlib
import time

from . import analyze as AN, cases as C, story as ST


def _check_case(name, out, eng):
    """Independent checks: re-derive key answers from the image with the analysis engine."""
    q = {x["id"]: x for x in out["questions"]}
    a = lambda k: q[k]["answer"][0]
    v = eng.volume()
    bad = []

    def expect(cond, what):
        if not cond:
            bad.append(what)
    expect(v["md5"] == out["md5"], "image md5")
    files = [f for f in eng.files if not f["dir"]]
    if name == "orientation":
        expect(v["files"] == a("files"), "file count")
        expect(v["label"] == a("label"), "label")
        expect(any((f.get("meta") or {}).get("author") == a("owner") for f in files), "owner metadata")
    if name == "deleted":
        dl = [f for f in files if f["deleted"] and f["name"] == a("name")]
        expect(len(dl) == 1 and dl[0]["recoverable"], "deleted file recoverable")
        if dl:
            txt = AN.A.office_text(eng.data(dl[0]["id"]))
            expect(txt.count("\n") - 2 == a("rows"), f"row count {txt.count(chr(10))}")
    if name == "carving":
        expect(sum(1 for f in files if f["carved"] and f["ext"] == "jpg") == a("jpgs"), "carved jpg count")
        expect(any(f["carved"] and f["ext"] == "pdf" and a("pdf") in AN.A.pdf_text(eng.data(f["id"])) for f in files), "carved pdf")
    if name == "photos":
        ex = {r["path"].split("/")[-1]: r for r in eng.results["exif"]}
        expect(sum(1 for f in files if f["ext"] == "jpg") == a("count"), "photo count")
        tv = next(k for k in ex if k in q["model"]["q"])
        expect(ex[tv]["model"] == a("model"), "model")
        expect(ex[tv]["taken"][:10].replace(":", "-") == a("date"), "date")
        lat, lon = C.PLACES[a("where")]
        expect(abs(ex[tv]["lat"] - lat) < 0.001 and abs(ex[tv]["lon"] - lon) < 0.001, "gps")
        expect("lat" not in ex[a("nogps")], "no gps photo")
    if name == "mismatch":
        expect([r["path"].split("/")[-1] for r in eng.results["mismatch"]] == [a("file")], "mismatch result")
    if name == "keywords":
        r = eng.keyword(r"ACCT-\d{7}", "regex")
        expect(len(r["unique"]) == a("count"), f"unique accounts {len(r['unique'])}")
        expect(len(eng.keyword("Pelican Holdings")["files"]) == a("files"), "company hits")
    if name in ("hashset", "insider"):
        r = eng.add_hashset("NIGHTJAR", out["hashset"]["text"])
        expect(len(r["hits"]) == a("hits"), f"hashset hits {len(r['hits'])}")
    if name == "browser":
        expect(any(x["term"] == a("term") for x in eng.results["web_search"]), "search term")
        expect(any(x["path"].endswith(a("dl")) for x in eng.results["web_downloads"]), "download")
        expect(sum(1 for x in eng.results["web_history"] if "quick-cash-pawn" in x["url"]) == a("pawn"), "pawn visits")
    if name == "email":
        expect(sum(1 for m in eng.results["email"] if a("addr") in m["from"]) == a("count"), "threat count")
        expect(any(m["ip"] == a("ip") for m in eng.results["email"]), "ip")
        expect(any(x["name"] == a("att") for m in eng.results["email"] for x in m["attachments"]), "attachment")
    if name == "ransom":
        expect(sum(1 for f in files if f["name"].endswith(a("ext"))) == a("count"), "encrypted count")
    if name == "timeline":
        tl = eng.timeline()["days"]
        expect(sum(1 for f in files if f.get("ctime") and AN.A.ts_str(f["ctime"])[:10] == q["on"]["q"].split("on ")[1].rstrip("?")) == a("on"), "created-on count")
    return bad


def run():
    from modes import forensics as FX
    fails = 0
    t0 = time.time()
    n = 0
    for name in C.CASES:
        for level in (1, 2, 3):
            out = C.build(name, 31 + level, level)
            eng = AN.Case(out["image"], out["name"])
            n += 1
            for q in out["questions"]:
                if not FX.grade(q, str(q["answer"][0])):
                    print(f"  FAIL {name}/{level} {q['id']}: model answer doesn't grade")
                    fails += 1
            bad = _check_case(name, out, eng)
            if bad:
                print(f"  FAIL {name}/{level}: {', '.join(bad)}")
                fails += 1
    print(f"  Cases: {len(C.CASES)} types, {n} disk images built and analyzed, answers re-derived from the images ({time.time() - t0:.1f}s)")

    # story through the API, on an isolated save
    saved = FX._data
    FX._data = None
    real_save = FX._save
    FX._save = lambda: None
    orig_load = FX.store.load
    FX.store.load = lambda m: {}
    try:
        bad = 0
        for m in ST.MISSIONS:
            FX.api("start", {"kind": "story", "id": m["id"]})
            s = FX._data["session"]
            for q in FX.case_questions(s):
                if not FX.api("answer", {"qid": q["id"], "answer": str(q["answer"][0])})["ok"]:
                    bad += 1
            for sk in s["skills"]:
                if sk["type"] == "TAG":
                    out, eng = FX.load_case(s["cases"][0])
                    for p in out["tags"]:
                        fid = next(f["id"] for f in eng.files if f["path"].lstrip("/") == p)
                        FX.api("tag", {"id": fid})
                elif sk["act"] == "verify":
                    FX.api("verify", {})
                elif sk["act"] in ("deleted", "carved"):
                    FX.api("list", {"view": sk["act"]})
                elif sk["act"] in ("regex", "keyword"):
                    FX.api("keyword", {"q": r"ACCT-\d{7}", "mode": "regex"})
                elif sk["act"] == "hashset":
                    FX.api("hashset", {})
                elif sk["act"] == "timeline":
                    FX.api("timeline", {})
                elif sk["act"] == "hex":
                    FX.api("content", {"id": FX.load_case(s["cases"][0])[1].files[1]["id"], "mode": "hex"})
                elif sk["act"] == "realtool":
                    FX.event(s, "realtool")
                else:
                    FX.api("event", {"act": sk["act"]})
            res = FX.api("finish", {})
            if res["pct"] < 100:
                print(f"  FAIL mission {m['id']}: perfect run scored {res['pct']}")
                bad += 1
        fails += bad
        print(f"  Story: {len(ST.MISSIONS)} missions played to 100%" if not bad else f"  Story: {bad} problems")
        bad = 0
        for _ in range(3):
            FX.api("start", {"kind": "free"})
            for q in FX.case_questions(FX._data["session"]):
                FX.api("answer", {"qid": q["id"], "answer": str(q["answer"][0])})
            if FX.api("finish", {})["pct"] != 100:
                bad += 1
        FX._data["chal"]["unlocked"] = 5
        for tier in (1, 5):
            FX.api("start", {"kind": "challenge", "tier": tier})
            s = FX._data["session"]
            for ci in range(len(s["cases"])):
                FX.api("case", {"ci": ci})
                for q in FX.case_questions(s):
                    FX.api("answer", {"qid": q["id"], "answer": str(q["answer"][0])})
            r = FX.api("finish", {})
            if r["grade"] != "A":
                bad += 1
        # mistakes: wrong answer, tagging extra files, tampered image detected
        FX.api("start", {"kind": "story", "id": "2-1"})
        s = FX._data["session"]
        q = FX.case_questions(s)[0]
        if FX.api("answer", {"qid": q["id"], "answer": "wrong.xlsx"})["ok"]:
            bad += 1
        out, eng = FX.load_case(s["cases"][0])
        for f in eng.files[:6]:
            if not f["dir"]:
                FX.api("tag", {"id": f["id"]})
        if FX.check_tags(s)["ok"]:
            print("  FAIL tagging random files passed")
            bad += 1
        FX.api("leave", {})
        FX.api("start", {"kind": "story", "id": "1-3"})
        if FX.api("verify", {})["match"]:
            print("  FAIL tampered image verified as matching")
            bad += 1
        FX.api("leave", {})
        for k in ("magic", "volatility", "process", "fs"):
            dv = FX.api("drill_start", {"kind": k})
            for i, it in enumerate(FX._data["drill_active"]["items"]):
                FX.api("drill_answer", {"i": i, "answer": it["answer"]})
            if FX.api("drill_finish", {})["pct"] != 100:
                bad += 1
        fails += bad
        print("  Free Roam, Challenge tiers 1/5 (A), mistakes (wrong answer, over-tagging, tampered hash), 4 drills ok" if not bad else f"  Free/Challenge/drills: {bad} problems")
    finally:
        FX._data = saved
        FX._save = real_save
        FX.store.load = orig_load
    return fails
