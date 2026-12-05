"""Multiple-choice practice, the mock exam, weak-spot review and readiness - on top of the CertMaster bank (private, in save/)
and the game pool. Sessions hold a list of items (MCQ or PBQ); answers are saved as you go and graded at the end
(or straight away in instant-feedback practice)."""
import json
import os
import random
import time

from . import gamebank as GB, pbq as P, pbqs as PB

MOCK_TOTAL = 85
MOCK_MINUTES = 165
MOCK_PBQS = 7
PBQ_WEIGHT = 3                    # a PBQ counts as 3 multiple-choice questions in the overall score (estimate - CompTIA doesn't publish weights)
BOXES = [0, 1, 3, 7, 14, 30]      # spaced-repetition intervals (days) for the weak-spot queue
_bank = {"mtime": None, "cm": [], "game": None, "by": {}}


def bank_file(save_dir):
    return os.path.join(save_dir, "examprep", "certmaster_bank.json")


def load_bank(save_dir):
    f = bank_file(save_dir)
    mt = os.path.getmtime(f) if os.path.exists(f) else None
    if mt != _bank["mtime"] or _bank["game"] is None:
        cm = []
        if mt:
            try:
                with open(f, encoding="utf-8") as fh:
                    cm = json.load(fh)["questions"]
            except (OSError, ValueError, KeyError):
                cm = []
        game = GB.build()
        _bank.update(mtime=mt, cm=cm, game=game, by={q["sid"]: q for q in cm + game})
    return _bank


def pool(save_dir, name):
    b = load_bank(save_dir)
    if name == "exam":
        return [q for q in b["cm"] if q["pool"] == "exam"]
    if name == "certmaster":
        return list(b["cm"])
    if name == "game":
        return list(b["game"])
    return b["cm"] + b["game"]


def counts(save_dir):
    b = load_bank(save_dir)
    out = {}
    for q in b["cm"] + b["game"]:
        o = out.setdefault(q["obj"], {"exam": 0, "lesson": 0, "game": 0})
        o[q["pool"]] += 1
    return out


# ============================================================================== spaced repetition records
def rec_of(d, sid):
    return d["qrec"].setdefault(sid, {"seen": 0, "right": 0, "box": 0, "due": 0, "last": None, "hist": []})


def record(d, sid, ok):
    r = rec_of(d, sid)
    r["seen"] += 1
    r["right"] += 1 if ok else 0
    r["last"] = ok
    r["hist"] = (r["hist"] + [1 if ok else 0])[-8:]
    r["box"] = min(len(BOXES) - 1, r["box"] + 1) if ok else 0
    r["due"] = time.time() + BOXES[r["box"]] * 86400 if ok else time.time()


def weak_ids(d, save_dir):
    """Due for review: answered wrong (box 0) or past their review date, plus CertMaster questions you missed and haven't redone."""
    b = load_bank(save_dir)
    now = time.time()
    out = []
    for sid, q in b["by"].items():
        r = d["qrec"].get(sid)
        if r:
            if r["seen"] and (r["last"] is False or (r["box"] < len(BOXES) - 1 and r["due"] <= now and r["right"] < r["seen"])):
                out.append(sid)
        elif q.get("missed"):
            out.append(sid)
    return out


# ============================================================================== building sessions
def _pick(rng, cands, n, d):
    """Prefer unseen, then wrong, then least-recently right."""
    def key(q):
        r = d["qrec"].get(q["sid"])
        if not r or not r["seen"]:
            return (0, rng.random())
        return (1 if r["last"] is False else 2 + r["right"] / max(1, r["seen"]), rng.random())
    return sorted(cands, key=key)[:n]


def _mcq_item(rng, q):
    perm = list(range(len(q["opts"])))
    rng.shuffle(perm)
    return {"t": "mcq", "sid": q["sid"], "perm": perm}


def new_practice(d, save_dir, objs, n, pool_name, timed, instant):
    rng = random.Random()
    cands = [q for q in pool(save_dir, pool_name) if q["obj"] in objs]
    if not cands:
        raise ValueError("No questions match - pick more objectives or a bigger pool.")
    chosen = _pick(rng, cands, n, d)
    rng.shuffle(chosen)
    items = [_mcq_item(rng, q) for q in chosen]
    return _session("practice", f"Practice set - {len(items)} questions", items, round(len(items) * MOCK_MINUTES / MOCK_TOTAL) if timed else None, instant)


def new_weak(d, save_dir, n=20):
    ids = weak_ids(d, save_dir)
    if not ids:
        raise ValueError("Nothing due for review - your weak-spot queue is empty. Do a practice set or the mock exam first.")
    rng = random.Random()
    rng.shuffle(ids)
    b = load_bank(save_dir)
    items = [_mcq_item(rng, b["by"][s]) for s in ids[:n]]
    return _session("weak", f"Weak spots - {len(items)} questions", items, None, True)


def mock_split(n_mcq):
    """Multiple-choice count per domain, weighted like CS0-004 (largest remainder, so the parts always add up to n_mcq)."""
    from . import DOMAINS
    raw = {dom: n_mcq * w / 100 for dom, (_n, w) in DOMAINS.items()}
    out = {dom: int(x) for dom, x in raw.items()}
    for dom in sorted(raw, key=lambda k: raw[k] - out[k], reverse=True)[:n_mcq - sum(out.values())]:
        out[dom] += 1
    return out


def new_mock(d, save_dir, pool_name="certmaster", timed=True, instant=False):
    rng = random.Random()
    # PBQs: spread across domains, weighted like the exam
    # Both labs are always in (CompTIA's practice exam had two); the rest of the performance-based slots are ordinary PBQs.
    labs = [p for p in PB.PBQS if p.get("lab")]
    rng.shuffle(labs)
    byd = {}
    for p in PB.PBQS:
        if not p.get("lab"):
            byd.setdefault(p["obj"][0], []).append(p)
    pb = []
    order = ["1", "2", "3", "1", "2", "4", "1", "3", "2"]
    for dom in order:
        if len(pb) >= MOCK_PBQS - len(labs):
            break
        left = [p for p in byd.get(dom, []) if p not in pb]
        if left:
            pb.append(rng.choice(left))
    n_mcq = MOCK_TOTAL - len(pb) - len(labs)
    allq = pool(save_dir, pool_name)
    from . import DOMAINS
    split = mock_split(n_mcq)
    short = [f"{DOMAINS[dom][0]} needs {want}, the pool has {sum(1 for q in allq if q['dom'] == dom)}"
             for dom, want in split.items() if sum(1 for q in allq if q["dom"] == dom) < want]
    if short:
        raise ValueError("Not enough questions in this pool to keep the exam's domain weights: " + "; ".join(short) + ". Pick a bigger pool.")
    mcq = []
    for dom, want in split.items():                 # exact counts per domain - the weights are never bent to fill gaps
        dq = [q for q in allq if q["dom"] == dom]
        exam_first = sorted(dq, key=lambda q: (q["pool"] != "exam", rng.random()))
        k_exam = min(len([q for q in dq if q["pool"] == "exam"]), max(1, want // 3))      # about a third exam-coded where available
        if pool_name == "exam":
            k_exam = 0                              # everything is exam-coded already: just prefer unseen / missed ones
        pick = exam_first[:k_exam] + _pick(rng, [q for q in dq if q not in exam_first[:k_exam]], want - k_exam, d)
        mcq += pick
    rng.shuffle(mcq)
    perf = pb[:1] + labs[1:2] + pb[1:] if len(labs) > 1 else pb[:]          # lab, PBQ, lab, PBQs - the practice exam's layout
    perf = labs[:1] + perf
    items = [{"t": "pbq", "id": p["id"], "seed": rng.randint(1, 10 ** 9)} for p in perf] + [_mcq_item(rng, q) for q in mcq]
    return _session("mock", "Mock exam - CS0-004" + ("" if timed else " (untimed)"), items, MOCK_MINUTES if timed else None, instant)


def _session(mode, title, items, minutes, instant):
    return {"kind": "set", "mode": mode, "title": title, "items": items, "answers": {}, "flags": [], "graded": {}, "cur": 0, "started": time.time(),
            "ends": time.time() + minutes * 60 if minutes else None, "instant": instant}


# ============================================================================== views and answers
def item_public(s, save_dir, i):
    it = s["items"][i]
    if it["t"] == "pbq":
        pub = P.public(P.build(PB.BY_ID[it["id"]], it["seed"]))
        a = s["answers"].get(str(i)) or {}
        pub["draft"] = {"answers": a.get("answers", {}), "place": a.get("place", {})}
        out = {"t": "pbq", "pbq": pub}
        if s.get("instant") and str(i) in s["graded"]:
            out["review"] = s["graded"][str(i)]        # checked already (check-as-you-go mock)
        return out
    q = load_bank(save_dir)["by"][it["sid"]]
    out = {"t": "mcq", "q": q["q"], "opts": [q["opts"][j] for j in it["perm"]], "multi": q["multi"], "need": len(q["correct"]),
           "chosen": s["answers"].get(str(i)), "obj": q["obj"], "pool": q["pool"]}
    g = s["graded"].get(str(i))
    if g is not None:
        out["review"] = _mcq_review(q, it, g)
    return out


def _mcq_review(q, it, g):
    disp_correct = [it["perm"].index(c) for c in q["correct"]]
    return {"ok": g, "correct": disp_correct, "explain": q["explain"], "related": q.get("related", []), "sid": q["sid"], "src": q.get("src", [])}


def save_answer(s, i, value):
    if str(i) in s["graded"] and (s["mode"] != "mock" or s.get("instant")):
        return                                          # checked answers are locked in
    s["answers"][str(i)] = value


def mcq_ok(q, it, chosen):
    if not isinstance(chosen, list):
        return False
    try:
        picked = sorted(it["perm"][int(c)] for c in chosen)
    except (ValueError, IndexError, TypeError):
        return False
    return picked == sorted(q["correct"])


def check_now(d, s, save_dir, i):
    """Instant feedback (practice/weak)."""
    it = s["items"][i]
    q = load_bank(save_dir)["by"][it["sid"]]
    ok = mcq_ok(q, it, s["answers"].get(str(i)))
    if str(i) not in s["graded"]:
        s["graded"][str(i)] = ok
        record(d, it["sid"], ok)
    return _mcq_review(q, it, s["graded"][str(i)])


def check_pbq_now(s, i):
    """Check-as-you-go for a PBQ inside a set: grade it now and lock it."""
    it = s["items"][i]
    if str(i) not in s["graded"]:
        inst = P.build(PB.BY_ID[it["id"]], it["seed"])
        s["graded"][str(i)] = P.grade(inst, (s["answers"].get(str(i)) or {}).get("answers", {}))
    return s["graded"][str(i)]


def finish(d, s, save_dir, early=False):
    """early=True: you ended the set before the end - unanswered items are left out of the score (and, as always, out of weak spots)."""
    b = load_bank(save_dir)
    by_obj, by_dom = {}, {}
    pts = tot = 0
    review = []
    for i, it in enumerate(s["items"]):
        if it["t"] == "mcq":
            q = b["by"][it["sid"]]
            if str(i) in s["graded"]:
                ok = s["graded"][str(i)]
            else:
                ok = mcq_ok(q, it, s["answers"].get(str(i)))
                s["graded"][str(i)] = ok
                if s["answers"].get(str(i)):          # only answered questions feed the weak-spot queue
                    record(d, it["sid"], ok)
            got, of = (1 if ok else 0), 1
            review.append({"i": i, "t": "mcq", "ok": ok, "obj": q["obj"], "q": q["q"][:160], "answered": s["answers"].get(str(i)) is not None,
                           "flag": i in s["flags"]})
        else:
            inst = P.build(PB.BY_ID[it["id"]], it["seed"])
            a = (s["answers"].get(str(i)) or {}).get("answers", {})
            g = P.grade(inst, a)
            s["graded"][str(i)] = g
            got, of = PBQ_WEIGHT * g["score"] / g["total"], PBQ_WEIGHT
            if a:                                       # blank PBQs don't count as attempts
                rec = d["pbq"].setdefault(it["id"], {"attempts": 0, "best": None, "last": None, "history": []})
                rec["attempts"] += 1
                rec["last"] = g["pct"]
                rec["best"] = max(rec["best"] or 0, g["pct"])
                rec["history"] = (rec["history"] + [{"t": time.time(), "pct": g["pct"], "score": g["score"], "total": g["total"], "secs": 0}])[-20:]
            q = {"obj": inst["obj"], "dom": int(inst["obj"][0])}
            review.append({"i": i, "t": "pbq", "ok": g["pct"] >= 80, "pct": g["pct"], "obj": inst["obj"], "q": f"PBQ: {inst['title']}", "answered": bool(a),
                           "flag": i in s["flags"]})
        if early and not review[-1]["answered"]:
            review[-1]["skipped"] = True
            continue
        o = by_obj.setdefault(q["obj"], [0, 0])
        o[0] += got
        o[1] += of
        dd = by_dom.setdefault(str(q["obj"][0]), [0, 0])
        dd[0] += got
        dd[1] += of
        pts += got
        tot += of
    pct = round(100 * pts / tot) if tot else 0
    title = s["title"]
    if early:
        done = sum(1 for r in review if not r.get("skipped"))
        title += f" - ended early ({done} of {len(review)} answered)"
    res = {"mode": s["mode"], "title": title, "pct": pct, "points": round(pts, 1), "of": tot, "secs": int(time.time() - s["started"]),
           "by_obj": {k: {"got": round(v[0], 1), "of": v[1], "pct": round(100 * v[0] / v[1])} for k, v in sorted(by_obj.items())},
           "by_dom": {k: {"got": round(v[0], 1), "of": v[1], "pct": round(100 * v[0] / v[1])} for k, v in sorted(by_dom.items())},
           "review": review, "t": time.time()}
    if s["mode"] == "mock" and not early:            # no pass estimate for a partial exam
        res["scaled"] = round(100 + 800 * pts / tot) if tot else 100
        res["pass"] = res["scaled"] >= 750
    return res


def readiness(d, save_dir, objectives):
    """Per-objective readiness from the last 8 answers on each question + PBQ best scores."""
    b = load_bank(save_dir)
    out = {}
    for obj in objectives:
        hits = n = 0
        seen = 0
        for sid, r in d["qrec"].items():
            q = b["by"].get(sid)
            if q and q["obj"] == obj and r["hist"]:
                seen += 1
                hits += sum(r["hist"][-3:])
                n += len(r["hist"][-3:])
        pb = [rec["last"] for pid, rec in d["pbq"].items() if pid in PB.BY_ID and PB.BY_ID[pid]["obj"] == obj and rec.get("last") is not None]
        avail = sum(1 for q in b["by"].values() if q["obj"] == obj)
        mcq_pct = round(100 * hits / n) if n else None
        pbq_pct = round(sum(pb) / len(pb)) if pb else None
        parts = [x for x in (mcq_pct, pbq_pct) if x is not None]
        out[obj] = {"mcq": mcq_pct, "pbq": pbq_pct, "score": round(sum(parts) / len(parts)) if parts else None, "seen": seen, "avail": avail}
    return out
