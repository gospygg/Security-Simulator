"""Packet Lab game logic: sessions (story / free roam / challenge / open file / live), grading, hints, skill objectives,
real-tool launching and the capture cache. State lives inside the SOC save under the key "pk"."""
import base64
import hashlib
import os
import random
import re
import shutil
import subprocess
import time
from collections import OrderedDict

from core import store
from core.pkt import analyze as A, dfilter as DF, net as N
from . import live as L, scen as S, story as ST

PCAP_DIR_NAME = "pcaps"
TIERS = [("Analyst I", 2, 1, 14, True), ("Analyst II", 2, 2, 16, True), ("Investigator", 3, 2, 22, True),
         ("Hunter", 3, 3, 22, False), ("Packet Ninja", 4, 3, 28, False)]          # name, cases, level, minutes, hints
FREE_POOL = [k for k in S.SCENARIOS if S.SCENARIOS[k][1] != "Basics"]
CHAL_POOL = [k for k in FREE_POOL if k != "benign"]


class PkError(Exception):
    pass


def default_state():
    return {"xp": 0, "story": {"done": {}}, "free": {"rating": 10, "cases": 0, "correct": 0, "answered": 0, "recent": []},
            "chal": {"unlocked": 1, "best": {}}, "session": None, "stats": {"captures": 0, "questions": 0, "correct": 0, "filters": 0,
                                                                         "streams": 0, "exports": 0, "realtool": 0, "live": 0},
            "drills": []}


# ============================================================================== capture cache
_cache = OrderedDict()


def _key(case):
    return (case["scen"], case["seed"], case["level"], tuple(sorted((case.get("kw") or {}).items())), case.get("file"))


def load_case(case):
    k = _key(case)
    if k in _cache:
        _cache.move_to_end(k)
        return _cache[k]
    if case["scen"] in ("live", "file"):
        path = case.get("file")
        if not path or not os.path.isfile(path):
            raise PkError("The capture file for this session is gone - start it again.")
        frames = L.load_capture(path)
        if not frames:
            raise PkError("That capture has no Ethernet/IPv4 packets Packet Lab can read.")
        out = {"title": case.get("title", "Capture"), "brief": case.get("brief", ""), "questions": case.get("questions", []),
               "frames": frames, "name": os.path.basename(path), "tags": [], "cat": "", "level": 1}
    else:
        out = S.build(case["scen"], case["seed"], case["level"], **(case.get("kw") or {}))
    cap = A.Cap(out["frames"], out["name"], case.get("decode_as"))
    _cache[k] = (out, cap)
    if len(_cache) > 5:
        _cache.popitem(last=False)
    return out, cap


def pcap_dir():
    return store.mode_dir("soc", PCAP_DIR_NAME)


# ============================================================================== grading
def _norm(s):
    s = str(s).strip().strip('"').strip("'").strip()
    return re.sub(r"\s+", " ", s).lower()


def grade(q, given):
    g = str(given or "").strip()
    if not g:
        return False
    k = q["kind"]
    ans = q["answer"]
    if k == "ip":
        return g.strip() in [str(a) for a in ans]
    if k == "mac":
        h = re.sub(r"[^0-9a-f]", "", g.lower())
        return any(h == re.sub(r"[^0-9a-f]", "", str(a).lower()) for a in ans)
    if k == "int":
        m = re.sub(r"[,\s_]", "", g)
        try:
            v = int(float(m))
        except ValueError:
            return False
        return any(abs(v - int(a)) <= int(q.get("tol") or 0) for a in ans)
    if k == "list":
        got = sorted(set(int(x) for x in re.findall(r"\d+", g)))
        return got == sorted(set(int(a) for a in ans))
    if k == "prefix":
        h = re.sub(r"[^0-9a-f]", "", g.lower())
        return len(h) >= 12 and any(str(a).lower().startswith(h) for a in ans)
    if k == "choice":
        return g in [str(a) for a in ans]
    n = _norm(g)
    return any(n == _norm(a) for a in ans)


def pub_question(q, rec, hints_used, allow_hints=True, reveal=False):
    done = bool(rec and (rec.get("ok") or rec.get("revealed")))
    out = {"id": q["id"], "q": q["q"], "kind": q["kind"], "choices": q.get("choices"), "pts": q["pts"], "done": done,
           "ok": bool(rec and rec.get("ok")), "revealed": bool(rec and rec.get("revealed")), "tries": rec.get("tries", 0) if rec else 0,
           "given": rec.get("given") if rec else None, "hints_total": len(q.get("hints") or []) if allow_hints else 0,
           "hints": (q.get("hints") or [])[:hints_used], "earned": rec.get("pts", 0) if rec else 0}
    if done or reveal:
        out["answer"] = q["answer"][0] if q["kind"] != "list" else ", ".join(str(x) for x in q["answer"])
        out["explain"] = q.get("explain", "")
        if q.get("filter"):
            out["filter"] = q["filter"]
    return out


def score_q(q, rec, hints_used, hint_cost):
    if not rec or not rec.get("ok"):
        return 0
    pts = q["pts"] - 3 * max(0, rec["tries"] - 1) - hint_cost * hints_used
    return max(int(q["pts"] * 0.3), pts)


# ============================================================================== session building
def _case(scen, seed, level, kw=None, qids=None):
    return {"scen": scen, "seed": int(seed), "level": int(level), "kw": kw or {}, "qids": qids, "decode_as": {}}


def new_session(kind, ref, title, cases, skills=(), minutes=None, hints=True, real=False):
    s = {"kind": kind, "ref": ref, "title": title, "cases": cases, "ci": 0, "answers": {}, "hints": {}, "skills": list(skills),
         "skills_done": {}, "events": [], "started": time.time(), "ends": time.time() + minutes * 60 if minutes else None,
         "allow_hints": hints, "real": bool(real), "done": False}
    return s


def story_session(mid, real=False):
    m = ST.BY_ID[mid]
    if m["scen"] == "live":
        plan = L.new_plan()
        case = {"scen": "live", "seed": 0, "level": 1, "kw": {}, "qids": None, "decode_as": {}, "plan": plan, "file": None,
                "title": "Live Wire", "brief": ""}
        s = new_session("story", mid, m["title"], [case], m["skills"], real=real)
        return s
    seed = 1000 + sum(ord(c) for c in mid) * 7 + m["seed_base"]
    return new_session("story", mid, m["title"], [_case(m["scen"], seed, m["level"], m["kw"], m["qs"])], m["skills"], real=real)


def free_session(st, real=False):
    f = st["free"]
    r = f["rating"]
    level = 1 if r < 35 else 2 if r < 70 else 3
    rng = random.Random()
    pool = [k for k in FREE_POOL if k not in f["recent"][-4:] and (S.SCENARIOS[k][2] <= level + (1 if r > 25 else 0))]
    scen = rng.choice(pool or FREE_POOL)
    f["recent"] = (f["recent"] + [scen])[-8:]
    return new_session("free", scen, "Free Roam", [_case(scen, rng.randint(1, 10 ** 9), level)], real=real)


def challenge_session(tier, real=False):
    name, n, level, minutes, hints = TIERS[tier - 1]
    rng = random.Random()
    scens = rng.sample(CHAL_POOL, n)
    return new_session("challenge", str(tier), f"Challenge - {name}", [_case(x, rng.randint(1, 10 ** 9), level) for x in scens],
                       minutes=minutes, hints=hints, real=real)


def file_session(path, label):
    case = {"scen": "file", "seed": 0, "level": 1, "kw": {}, "qids": None, "decode_as": {}, "file": path, "title": label, "brief": "Your own capture - no questions, just the tools."}
    return new_session("file", label, f"Open file: {label}", [case])


# ============================================================================== questions of the current case
def case_questions(s, ci=None):
    ci = s["ci"] if ci is None else ci
    case = s["cases"][ci]
    if case["scen"] == "live":
        return L.questions(case["plan"])
    if case["scen"] == "file":
        return []
    out, _cap = load_case(case)
    qs = out["questions"]
    if case.get("qids"):
        by = {q["id"]: q for q in qs}
        qs = [by[x] for x in case["qids"] if x in by]
    return qs


def qkey(s, qid, ci=None):
    return f"{s['ci'] if ci is None else ci}:{qid}"


def hint_cost(s):
    return 5 if s["kind"] == "challenge" else 3


def summary(s):
    earned = total = 0
    done = all_n = 0
    for ci in range(len(s["cases"])):
        for q in case_questions(s, ci):
            k = qkey(s, q["id"], ci)
            rec = s["answers"].get(k)
            total += q["pts"]
            earned += score_q(q, rec, s["hints"].get(k, 0), hint_cost(s))
            all_n += 1
            done += 1 if rec and (rec.get("ok") or rec.get("revealed")) else 0
    for sk in s["skills"]:
        total += 10
        all_n += 1
        if s["skills_done"].get(sk["id"]):
            earned += 10
            done += 1
    pct = round(100 * earned / total) if total else 100
    return {"earned": earned, "total": total, "pct": pct, "done": done, "all": all_n, "complete": done >= all_n}


def stars(pct):
    return 3 if pct >= 90 else 2 if pct >= 70 else 1


def letter(pct):
    return "A" if pct >= 90 else "B" if pct >= 80 else "C" if pct >= 70 else "D" if pct >= 60 else "F"


# ============================================================================== events and skill objectives
def record_event(s, act, st=None):
    if act not in s["events"]:
        s["events"].append(act)
    for sk in s["skills"]:
        if sk["type"] == "ACT" and sk["act"] == act:
            s["skills_done"][sk["id"]] = True
    if st is not None:
        key = {"follow": "streams", "export": "exports", "realtool": "realtool", "live": "live"}.get(act)
        if key:
            st["stats"][key] += 1


def check_filters(s, flt, cap):
    """Mark FLT objectives whose model filter selects exactly the same packets as the trainee's filter."""
    got = None
    newly = []
    for sk in s["skills"]:
        if sk["type"] != "FLT" or s["skills_done"].get(sk["id"]):
            continue
        if got is None:
            got = cap.match(flt)
        try:
            want = cap.match(sk["model"])
        except DF.FilterError:
            continue
        if got == want:
            s["skills_done"][sk["id"]] = True
            newly.append(sk["id"])
    return newly


# ============================================================================== real tools
def tool_paths():
    st = store.settings()
    app = store.APP_DIR
    return {"wireshark": st.get("wireshark_path") or os.path.join(app, "apps", "Wireshark", "Wireshark.exe"),
            "autopsy": st.get("autopsy_path") or os.path.join(app, "apps", "Autopsy", "bin", "autopsy64.exe")}


def tool_status():
    p = tool_paths()
    ws = p["wireshark"]
    return {"wireshark": ws, "wireshark_ok": os.path.isfile(ws), "dumpcap": L.dumpcap_path(ws), "autopsy": p["autopsy"],
            "autopsy_ok": os.path.isfile(p["autopsy"]), "windows": os.name == "nt"}


def set_tool_paths(body):
    upd = {}
    for key, names in (("wireshark_path", ("wireshark.exe", "wireshark")), ("autopsy_path", ("autopsy64.exe", "autopsy.exe", "autopsy"))):
        if key in body:
            v = str(body[key] or "").strip().strip('"')
            if v and os.path.basename(v).lower() not in names:
                raise PkError(f"That path must point at {names[0]} (the program itself).")
            if v and len(v) > 400:
                raise PkError("That path is too long.")
            upd[key] = v
    if upd:
        s = store.settings()
        s.update(upd)
        store._write_json(os.path.join(store.SAVE_DIR, "settings.json"), s)
    return tool_status()


def write_case_pcap(s):
    case = s["cases"][s["ci"]]
    if case.get("file"):
        return case["file"]
    out, cap = load_case(case)
    path = os.path.join(pcap_dir(), out["name"])
    if not os.path.isfile(path):
        N.write_pcap(path, out["frames"])
    return path


def open_in_wireshark(path):
    ws = tool_paths()["wireshark"]
    if not os.path.isfile(ws):
        raise PkError(f"Wireshark wasn't found at {ws}. Set the right path in Packet Lab → Real tools.")
    try:
        subprocess.Popen([ws, "-r", path], close_fds=True)
    except OSError as e:
        raise PkError(f"Couldn't start Wireshark ({e}).")
    return path


def show_in_folder(path):
    if os.name == "nt":
        subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
    return path
