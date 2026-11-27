"""Vuln Management mode: run Tidemark Logistics' vulnerability management program - inventory, scan, validate, prioritise,
remediate (or mitigate + exception), verify, report.

Sessions: story (missions) · free (endless, adaptive) · challenge (timed patch sprints, no hints) · practice (sandbox).
"""
import json
import os
import random
import re
import threading
import time

from core import coachkey as K, store
from . import vulndb as VD, world as W, story, learn

META = {"id": "vuln", "name": "Vuln Management", "icon": "🩹"}
_lock = threading.RLock()
_data = None
WORLD = {"w": None}
_W = {"dirty": False, "last": 0.0}

RANKS = [(0, "VM Trainee"), (300, "Junior Vulnerability Analyst"), (1000, "Vulnerability Analyst"), (2500, "Senior Vulnerability Analyst"),
         (4500, "Vulnerability Management Engineer"), (7500, "VM Program Lead"), (12000, "Head of Exposure Management")]
LEVEL_NAMES = ["", "Warm-up", "Basics", "Getting going", "Comfortable", "Solid", "Capable", "Strong", "Advanced", "Expert", "Master"]
TIERS = [("Quiet week", 15, 3), ("Patch Tuesday", 18, 4), ("Busy month", 22, 5), ("KEV storm", 25, 6), ("Audit prep", 28, 7), ("Everything at once", 32, 8)]
POOL = [  # (asset, injections, vuln, difficulty)
    ("TML-VPN01", ["sw=fortios:6.0.4"], "fortios_vpn", 2), ("TML-TRACK01", ["sw=log4j:2.14.1"], "log4shell", 2), ("TML-TRACK01", ["sw=spring:5.3.17"], "spring4shell", 4),
    ("TML-MFT01", ["sw=moveit:2023.0.0"], "moveit", 3), ("TML-EXCH01", ["sw=exchange:2021.1"], "proxylogon", 3), ("TML-WEB01", ["sw=apache:2.4.49"], "apache_41773", 5),
    ("TML-WIKI01", ["sw=confluence:7.13.0"], "confluence", 3), ("TML-CORE-SW", ["flag=ios_webui", "sw=iosxe:17.6.1"], "ios_xe_webui", 4),
    ("TML-NAS01", ["sw=openssl:1.0.1e"], "heartbleed", 4), ("TML-DC01", ["patch=2020-06"], "zerologon", 3), ("TML-DC02", ["patch=2020-06"], "zerologon", 3),
    ("TML-FS01", ["patch=2021-05"], "printnightmare", 4), ("TML-FS01", ["patch=2017-01", "flag=smbv1"], "ms17_010", 5), ("TML-WS-002", ["patch=2021-06"], "hivenightmare", 3),
    ("TML-WS-005", ["sw=office:2023.1"], "outlook_23397", 3), ("TML-WS-004", ["sw=chrome:128"], "chrome", 1), ("TML-MFT01", ["flag=cert_expired"], "cert_expired", 1),
    ("TML-MAIL01", ["flag=tls10"], "tls_old", 1), ("TML-SQL01", ["flag=3des"], "sweet32", 2), ("TML-CORE-SW", ["flag=snmp_public"], "snmp_public", 2),
    ("TML-NAS01", ["flag=anon_ftp"], "anon_ftp", 1), ("WH-CAM-02", ["flag=default_creds"], "default_creds", 2), ("TML-PRN-01", ["flag=default_creds"], "default_creds", 1),
]
LEGACY = [("TML-APP01", "win_eol", []), ("TML-SCALE01", "win_eol", []), ("WH-HMI-01", "win_eol", []), ("WH-PLC-01", "modbus", [])]


class ModeError(Exception):
    pass


# ============================================================================== save
def _wpath():
    return os.path.join(store.mode_dir("vuln"), "world.json")


def _load():
    global _data
    if _data is None:
        d = store.load("vuln")
        d.setdefault("xp", 0)
        d.setdefault("minutes", 0.0)
        d.setdefault("story", {"done": {}})
        d.setdefault("free", {"rating": 1.0, "solved": 0, "attempted": 0, "streak": 0, "best_streak": 0, "recent": []})
        d.setdefault("challenge", {"unlocked": 1, "best": {}, "runs": []})
        d.setdefault("stats", {"scans": 0, "outages": 0, "triaged": 0, "triage_points": 0, "verified": 0, "fp_found": 0, "validated": 0, "exceptions": 0,
                               "policy_flags": 0, "cvss": 0, "cvss_right": 0, "reports": 0, "drills": 0, "drills_right": 0})
        d.setdefault("session", None)
        d.setdefault("last_seen", time.time())
        _data = d
        if d["session"]:
            try:
                with open(_wpath(), encoding="utf-8") as f:
                    WORLD["w"] = W.from_json(json.load(f))
            except (OSError, ValueError, KeyError):
                d["session"] = None
    return _data


def _save(world=False):
    store.save("vuln", _data)
    _W["dirty"] = True
    if world or time.time() - _W["last"] > 10:
        _save_world()


def _save_world():
    _W["dirty"], _W["last"] = False, time.time()
    p = _wpath()
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(W.to_json(WORLD["w"]) if WORLD["w"] and _data.get("session") else {}, f)
    os.replace(tmp, p)


def _count_time():
    d = _load()
    now = time.time()
    gap = now - d.get("last_seen", now)
    if 0 < gap < 120:
        d["minutes"] += gap / 60
    d["last_seen"] = now


def _xp(n):
    n = max(0, int(n))
    _load()["xp"] += n
    return n


def rank(xp):
    cur, nxt = RANKS[0][1], None
    for lim, name in RANKS:
        if xp >= lim:
            cur = name
        elif nxt is None:
            nxt = lim
    return {"name": cur, "next": nxt}


def _sess():
    s = _load()["session"]
    if not s:
        raise ModeError("Nothing is running. Start a mission, Free Roam, a Patch Sprint or the Practice sandbox on Vuln Management Home.")
    return s


def _w():
    _sess()
    if not WORLD["w"]:
        raise ModeError("The environment wasn't loaded - leave and restart this session.")
    return WORLD["w"]


# ============================================================================== jobs
def _dyn(w, name):
    if name == "inventory_count":
        return str(sum(1 for a in w["assets"].values() if a["inventory"]))
    if name == "dmz_criticals":
        sc = [s for s in w["scans"] if s["type"] == "network" and "DMZ" in s["groups"]]
        if not sc:
            return None
        return str(len({(f["asset"], f["vid"]) for f in sc[-1]["findings"] if VD.BY_ID[f["vid"]]["sev"] == "Critical" and w["assets"][f["asset"]]["group"] == "DMZ"}))
    if name == "open_kev":
        return str(W.metrics(w)["kev"])
    if name == "sla_pct":
        return str(W.metrics(w)["sla_met_90d"])
    raise ValueError(name)


def _truth_assets(w, vid):
    v = VD.BY_ID[vid]
    return sorted(a["name"] for a in w["assets"].values() if W.truly(a, v))


def _job(o, w, rng):
    j = {"key": f"j{random.randrange(10 ** 9)}", "type": o["type"], "done": False, "score": None, "hints": 0, "attempts": 0, "wrong": 0, "t0": time.time(),
         "audit_from": len(w["audit"]), "guide": list(o.get("guide", [])), "text": o.get("text", "")}
    t = o["type"]
    if t == "scan":
        j.update(need=o["need"], crashes=0)
    elif t == "answer":
        j.update(answers=o["answers"], explain=o["explain"])
    elif t == "pick":
        j["truth"] = _truth_assets(w, o["truth"][5:]) if isinstance(o["truth"], str) and o["truth"].startswith("vuln:") else list(o["truth"])
    elif t == "triage":
        j["groups"] = o["groups"]
    elif t == "validate":
        j["target"] = o["key"]
    elif t == "remediate":
        tg = o["targets"]
        j["targets"] = [[a, tg[5:]] for a in _truth_assets(w, tg[5:])] if isinstance(tg, str) else [list(x) for x in tg]
    elif t == "exception":
        j["target"] = o["key"]
    elif t == "quiz":
        opts = list(o["options"])
        rng.shuffle(opts)
        j.update(text=o["text"], options=opts, answer=o["answer"], explain=o["explain"])
    elif t == "cvss":
        j.update(vector="CVSS:3.1/" + o["vector"] if not o["vector"].startswith("CVSS") else o["vector"], note=o.get("note", ""), answer=VD.cvss31(o["vector"]))
        j["text"] = "Calculate the CVSS v3.1 base score: " + j["vector"]
    elif t == "sprint":
        j.update(targets=o["targets"], target_pts=o["target_pts"])
    return j


def _title(j):
    if j["text"]:
        return j["text"]
    return {"report": "Write the executive summary"}.get(j["type"], j["type"])


def _scan_ok(j, scan):
    n = j["need"]
    return scan["type"] == n["type"] and set(n["groups"]) <= set(scan["groups"]) and scan["t"] >= j["t0"] - 1 and not (n.get("safe") and scan["crashed"])


def verified(w, asset, vid, since=0.0):
    a = w["assets"].get(asset)
    if not a:
        return False
    v = VD.BY_ID[vid]
    if W.truly(a, v):
        return False
    fix_t = max([c["t"] for c in w["changes"] if c["asset"] == asset and c["status"] == "Implemented"] + [since])
    key = f"{asset}|{vid}"
    for s in w["scans"]:
        if s["t"] < fix_t:
            continue
        if a["decom"]:
            if a["group"] in s["groups"]:
                return True
            continue
        if not any(h["asset"] == asset for h in s["hosts"]):
            continue
        if W.capable(s["type"], a, v) and not any(f"{f['asset']}|{f['vid']}" == key for f in s["findings"]):
            return True
    return False


def _flags_since(w, j):
    return [a["flag"] for a in w["audit"][j["audit_from"]:] if a.get("flag")]


def _refresh(w=None):
    d = _load()
    s = d["session"]
    if not s:
        return []
    w = w or WORLD["w"]
    newly = []
    for j in s["jobs"]:
        if j["done"]:
            continue
        if j["type"] == "scan":
            for sc in w["scans"]:
                if sc["crashed"] and sc["t"] >= j["t0"] - 1 and sc["id"] not in j.setdefault("seen_crash", []):
                    j["seen_crash"].append(sc["id"])
                    j["crashes"] += 1
            if any(_scan_ok(j, sc) for sc in w["scans"]):
                j["done"], j["score"] = True, max(40, 100 - 10 * j["hints"] - 25 * j["crashes"])
                newly.append(j)
        elif j["type"] == "remediate":
            j["status"] = [[a, v, verified(w, a, v)] for a, v in j["targets"]]
            if all(x[2] for x in j["status"]):
                fl = _flags_since(w, j)
                j["done"], j["score"] = True, max(30, 100 - 10 * j["hints"] - 12 * len(set(fl)))
                j["flags"] = sorted(set(fl))
                d["stats"]["verified"] += len(j["targets"])
                newly.append(j)
        elif j["type"] == "exception":
            ex = [x for x in w["exceptions"] if x["key"] == j["target"]]
            if ex:
                j["result"] = grade_exception(w, j["target"], ex[-1])
                j["done"], j["score"] = True, max(0, j["result"]["score"] - 10 * j["hints"])
                newly.append(j)
    for j in newly:
        _after_done(j)
    return newly


def grade_exception(w, key, x):
    a = w["assets"][x["asset"]]
    v = VD.BY_ID[x["vid"]]
    rows = []
    ctl = bool(a["mitig"] & set(v["mitig"]))
    rows.append(("Compensating control applied", 30 if ctl else 0, 30, "✔ " + ", ".join(sorted(a["mitig"])) if ctl else f"✘ Apply one first: {', '.join(VD.MITIGATIONS[m] for m in v['mitig'])}"))
    sur = a["owner"].split(" (")[0].split()[-1].lower()
    own = sur in x["owner"].lower()
    rows.append(("Risk owner = the system's business owner", 15 if own else 0, 15, "✔" if own else f"✘ The owner is {a['owner']} - security doesn't accept business risk on their behalf."))
    exp = 1 <= x["expiry_days"] <= 90
    rows.append(("Time-limited (≤ 90 days)", 15 if exp else 0, 15, "✔" if exp else "✘ Policy max is 90 days, then re-review."))
    rows.append(("Justification", 15 if len(x["justification"]) >= 25 else 5 if x["justification"] else 0, 15, "✔" if len(x["justification"]) >= 25 else "✘ Say why it can't be fixed now (vendor lock, legacy, etc.)."))
    ctxt = x["controls"].lower()
    good = any(k in ctxt for k in ("acl", "firewall", "isolat", "segment", "vlan", "restrict", "waf", "monitor"))
    rows.append(("Compensating controls described", 15 if good and len(ctxt) >= 15 else 5 if ctxt else 0, 15, "✔" if good else "✘ Name the actual controls (ACL, isolation/VLAN, monitoring...)."))
    rows.append(("Remediation / replacement plan", 10 if len(x["plan"]) >= 10 else 0, 10, "✔" if len(x["plan"]) >= 10 else "✘ How and when will it really be fixed?"))
    return {"score": sum(r[1] for r in rows), "rows": rows}


def grade_report(w, text):
    m = W.metrics(w)
    t = text.lower()
    nums = set(re.findall(r"\d+(?:\.\d+)?", t))
    rows = []

    def num(label, val, pts):
        ok = str(val) in nums
        rows.append((label, pts if ok else 0, pts, f"✔ {val}" if ok else f"✘ Include the real number from Reports: {val}"))
    num("Open KEV findings", m["kev"], 15)
    num("Open critical findings", m["sev"]["Critical"], 15)
    num("SLA compliance %", m["sla_met_90d"], 15)
    biz = any(k in t for k in ("customer", "revenue", "shipment", "tracking", "operations", "domain", "business", "outage", "data", "ransomware"))
    rows.append(("Top risks in business terms", 15 if biz else 0, 15, "✔" if biz else "✘ Say what could happen to the business (customer data, operations, ransomware)."))
    ask = any(k in t for k in ("recommend", "request", "ask", "need", "approve", "decision", "budget", "resource"))
    rows.append(("Clear asks / recommendations", 15 if ask else 0, 15, "✔" if ask else "✘ End with what you need from leadership."))
    trend = any(k in t for k in ("trend", "down", "up", "improv", "increas", "decreas", "reduc", "progress", "compared"))
    rows.append(("Headline / trend", 10 if trend else 0, 10, "✔" if trend else "✘ Open with the headline: is risk going up or down?"))
    ln = len(text.strip())
    rows.append(("Length - one page, not one line", 15 if 350 <= ln <= 4000 else 5 if ln >= 150 else 0, 15, "✔" if 350 <= ln <= 4000 else "✘ Aim for a short page (about 150-500 words)."))
    return {"score": sum(r[1] for r in rows), "rows": rows, "metrics": m}


def _after_done(j):
    s = _load()["session"]
    if s and s["kind"] == "free" and not j.get("rated"):
        j["rated"] = True
        f = _load()["free"]
        f["solved"] += 1
        f["attempted"] += 1
        sc = j["score"] or 0
        f["streak"] = f["streak"] + 1 if sc >= 70 else 0
        f["best_streak"] = max(f["best_streak"], f["streak"])
        delta = 0.45 if sc >= 90 else 0.25 if sc >= 75 else 0.0 if sc >= 55 else -0.25
        f["rating"] = round(max(1.0, min(10.0, f["rating"] + delta)), 2)
        j["rating_change"] = delta
        _xp(sc * max(1, round(f["rating"])) / 10)


def _find(key):
    s = _sess()
    for j in s["jobs"]:
        if j["key"] == key:
            return s, j
    raise ModeError("That task isn't part of what's running.")


def _norm(x):
    return re.sub(r"[\s%]+", "", str(x).lower()).replace("p", "") if re.fullmatch(r"\s*p?\d+\s*%?\s*", str(x).lower()) else re.sub(r"\s+", " ", str(x).strip().lower())


def do_submit(body):
    s, j = _find(body.get("key"))
    w = _w()
    t = j["type"]
    d = _load()
    st = d["stats"]
    if j["done"] and t not in ("report",):
        raise ModeError("Already done.")
    j["attempts"] += 1
    out = {}
    if t == "answer":
        ans = j["answers"]
        if isinstance(ans, str) and ans.startswith("dyn:"):
            val = _dyn(w, ans[4:])
            if val is None:
                raise ModeError("Do the scan this question is about first.")
            ans = [val]
        ok = _norm(body.get("answer", "")) in [_norm(a) for a in ans]
        if ok:
            j["done"], j["score"] = True, max(30, 100 - 10 * j["hints"] - 15 * j["wrong"])
        else:
            j["wrong"] += 1
        out = {"correct": ok, "explain": j["explain"] if ok or j["wrong"] >= 2 else None, "answer": ans[0] if j["wrong"] >= 3 else None}
        if j["wrong"] >= 3 and not ok:
            j["done"], j["score"] = True, 20
    elif t == "quiz":
        ok = str(body.get("answer")) == j["answer"]
        if ok:
            j["done"], j["score"] = True, max(25, 100 - 25 * j["wrong"])
        else:
            j["wrong"] += 1
            if j["wrong"] >= 3:
                j["done"], j["score"] = True, 0
        out = {"correct": ok, "explain": j["explain"] if ok or j["wrong"] >= 2 else None, "answer": j["answer"] if j["wrong"] >= 2 else None}
    elif t == "cvss":
        try:
            val = float(str(body.get("answer", "")).strip())
        except ValueError:
            raise ModeError("Type a number like 7.5")
        ok = abs(val - j["answer"]) < 0.05
        st["cvss"] += 1
        st["cvss_right"] += ok
        if ok:
            j["done"], j["score"] = True, max(30, 100 - 20 * j["wrong"])
        else:
            j["wrong"] += 1
            if j["wrong"] >= 3:
                j["done"], j["score"] = True, 10
        out = {"correct": ok, "answer": j["answer"] if j["wrong"] >= 2 or ok else None, "breakdown": cvss_breakdown(j["vector"]) if ok or j["wrong"] >= 2 else None}
    elif t == "pick":
        picked = set(body.get("assets") or [])
        truth = set(j["truth"])
        score = round(100 * len(picked & truth) / max(1, len(picked | truth)))
        j["last"] = {"picked": sorted(picked), "score": score, "missed": sorted(truth - picked), "extra": sorted(picked - truth)}
        if score == 100 or j["attempts"] >= 2:
            j["done"], j["score"] = True, max(0, score - 10 * j["hints"])
        out = dict(j["last"], truth=sorted(truth) if j["done"] else None)
    elif t == "triage":
        r = grade_triage(w, j["groups"])
        if not r["rows"]:
            raise ModeError("No open findings in that scope yet - run (or wait for) the scan first.")
        j["result"] = r
        st["triaged"] += len(r["rows"])
        st["triage_points"] += r["score"] * len(r["rows"]) / 100
        if r["score"] >= 70 or j["attempts"] >= 2:
            j["done"], j["score"] = True, max(0, r["score"] - 10 * j["hints"])
        out = r
    elif t == "validate":
        e = w["register"].get(j["target"])
        if not e:
            raise ModeError("That finding isn't in the register yet - run the scan that reports it.")
        real = W.truly(w["assets"][e["asset"]], VD.BY_ID[e["vid"]])
        right = (e["status"] == "False positive") != real
        ok = right and e["validated"] is not None
        if ok:
            j["done"], j["score"] = True, max(30, 100 - 10 * j["hints"] - 30 * j["wrong"])
            st["fp_found"] += not real
        else:
            j["wrong"] += 1
            if j["wrong"] >= 2:
                j["done"], j["score"] = True, 20 if right else 0
        out = {"correct": ok, "real": real if j["done"] else None,
               "explain": ("Validated and statused correctly." if ok else "Validate it first (Findings ▸ Validate), then set the status the evidence supports.") if not j["done"] or ok
               else ("It was " + ("REAL - never mark a real finding False positive." if real else "a false positive (back-ported fix)."))}
    elif t == "report":
        r = grade_report(w, str(body.get("text", "")))
        j["result"] = r
        j["text_saved"] = str(body.get("text", ""))[:8000]
        if not j["done"]:
            st["reports"] += 1
        if r["score"] >= 60 or j["attempts"] >= 3:
            j["done"], j["score"] = True, max(j["score"] or 0, r["score"] - 10 * j["hints"])
        out = r
    elif t == "exception":
        newly = _refresh(w)
        if not j["done"]:
            raise ModeError("File the risk exception from the finding (Findings ▸ the finding ▸ Request risk exception).")
        out = j["result"]
    else:
        raise ModeError("This task is checked automatically as you work.")
    if j["done"]:
        _after_done(j)
    _save()
    out = dict(out)
    out["job"] = job_public(j)
    out.update(_progress(s))
    return out


def grade_triage(w, groups):
    rows = []
    for e in w["register"].values():
        a = w["assets"][e["asset"]]
        if a["group"] not in groups or e["status"] in ("Resolved", "Not detected"):
            continue
        v = VD.BY_ID[e["vid"]]
        real = W.truly(a, v)
        truth_p = W.priority(a, v) if real else None
        you = "FP" if e["status"] == "False positive" else e["priority"]
        if not real:
            pts, note = (100, "✔ False positive - correctly dismissed") if you == "FP" else (0, "✘ This is a FALSE POSITIVE (back-ported fix) - validate and mark it.")
        elif you == "FP":
            pts, note = 0, "✘ Real vulnerability marked False positive - the most dangerous mistake."
        elif not you:
            pts, note = 0, "✘ No priority set."
        elif int(you) == truth_p:
            pts, note = 100, "✔"
        elif abs(int(you) - truth_p) == 1:
            pts, note = 50, f"~ Policy says P{truth_p}"
        else:
            pts, note = 0, f"✘ Policy says P{truth_p}"
        rows.append({"key": e["key"], "asset": e["asset"], "title": v["title"], "you": you, "truth": "FP" if not real else f"P{truth_p}", "pts": pts, "note": note,
                     "why": W.explain_priority(a, v) if real else "Back-ported fix: the version banner is old, the installed package is patched."})
    return {"rows": sorted(rows, key=lambda r: (r["truth"], r["asset"])), "score": round(sum(r["pts"] for r in rows) / len(rows)) if rows else 0}


def cvss_breakdown(vec):
    m = VD.parse_vector(vec)
    return [{"metric": VD.METRICS[k][0], "value": VD.METRICS[k][1][m[k]], "code": f"{k}:{m[k]}"} for k in VD.METRICS] + [{"metric": "Base score", "value": str(VD.cvss31(vec)), "code": VD.severity(VD.cvss31(vec))}]


def job_public(j):
    out = {"key": j["key"], "type": j["type"], "done": j["done"], "score": j["score"], "title": _title(j), "hints": j["hints"], "attempts": j["attempts"],
           "guide_total": len(j["guide"]), "guide": j["guide"][:j["hints"]], "wrong": j["wrong"]}
    t = j["type"]
    if t == "quiz":
        out.update(options=j["options"], explain=j["explain"] if j["done"] or j["wrong"] >= 2 else None, answer=j["answer"] if j["done"] or j["wrong"] >= 2 else None)
    elif t == "cvss":
        out.update(vector=j["vector"], note=j["note"], answer=j["answer"] if j["done"] or j["wrong"] >= 2 else None)
    elif t == "answer" and j["done"]:
        out["explain"] = j["explain"]
    elif t == "pick":
        out["last"] = j.get("last")
        out["truth"] = j["truth"] if j["done"] else None
    elif t in ("triage", "report", "exception") and j.get("result"):
        out["result"] = j["result"]
        if t == "report":
            out["text_saved"] = j.get("text_saved", "")
    elif t == "remediate":
        out["targets"] = j.get("status") or [[a, v, False] for a, v in j["targets"]]
        out["flags"] = j.get("flags")
    elif t == "scan":
        out.update(need=j["need"], crashes=j["crashes"])
    elif t == "validate":
        out["target"] = j["target"]
    elif t == "sprint":
        out["targets"] = j["targets"]
    if t == "exception":
        out["target"] = j["target"]
    return out


def do_hint(key):
    s, j = _find(key)
    if s["kind"] == "challenge":
        raise ModeError("No hints during a Patch Sprint. Learn ▸ Mission guides has every walkthrough.")
    if j["hints"] >= len(j["guide"]):
        raise ModeError("No more hints - ask the mentor.")
    j["hints"] += 1
    _save()
    return job_public(j)


def _progress(s):
    if s["kind"] == "story":
        return {"mission_complete": all(x["done"] for x in s["jobs"])}
    return {}


# ============================================================================== sessions
def _begin(s, w):
    WORLD["w"] = w
    d = _load()
    d["session"] = s
    _save(world=True)
    return session_view()


def _unlocked(mid):
    done = _load()["story"]["done"]
    ids = [m["id"] for m in story.MISSIONS]
    i = ids.index(mid)
    return i == 0 or ids[i - 1] in done or mid in done


def story_start(mid):
    m = story.BY_ID.get(mid)
    if not m:
        raise ModeError("Unknown mission.")
    if not _unlocked(mid):
        raise ModeError("Finish the earlier missions first.")
    w = W.build(m["seed"], inject=[(a, i) for a, i in m["inject"]], shadow=m["shadow"], prescan=m["prescan"])
    w["advisories"] = sorted({VD.BY_ID[v]["id"] for v in _kev_in(w)})
    rng = random.Random(m["seed"])
    s = {"kind": "story", "ref": mid, "title": f"Mission {mid}: {m['title']}", "jobs": [_job(o, w, rng) for o in m["objectives"]], "t0": time.time()}
    return _begin(s, w)


def _kev_in(w):
    return [v["id"] for v in VD.VULNS if v["kev"] and any(W.truly(a, v) for a in w["assets"].values())]


def story_finish():
    d = _load()
    s = _sess()
    if s["kind"] != "story":
        raise ModeError("No mission running.")
    _refresh()
    left = [j for j in s["jobs"] if not j["done"]]
    if left:
        raise ModeError(f"{len(left)} objective(s) still to do.")
    mid = s["ref"]
    score = round(sum(j["score"] for j in s["jobs"]) / len(s["jobs"]))
    stars = 3 if score >= 90 else 2 if score >= 70 else 1
    first = mid not in d["story"]["done"]
    prev = d["story"]["done"].get(mid)
    if not prev or score > prev["score"]:
        d["story"]["done"][mid] = {"score": score, "stars": stars, "t": time.time()}
    xp = _xp(score * 2 if first else score // 4)
    ids = [m["id"] for m in story.MISSIONS]
    i = ids.index(mid)
    m = story.BY_ID[mid]
    d["stats"]["policy_flags"] += sum(1 for a in WORLD["w"]["audit"] if a.get("flag"))
    d["session"] = None
    _save(world=True)
    return {"score": score, "stars": stars, "xp": xp, "first": first, "debrief": m["debrief"], "title": m["title"], "who": story.PEOPLE[m["who"]],
            "next": ids[i + 1] if i + 1 < len(ids) else None, "chapter_done": i + 1 == len(ids) or story.MISSIONS[i + 1]["chapter"] != m["chapter"]}


# Keep this run for "Review last run" (core/review.py) - wraps the finish above without changing it.
_story_finish_raw = story_finish


def story_finish():
    import copy
    from core import review
    s = copy.deepcopy(_sess())
    r = _story_finish_raw()
    review.save("vuln", s["ref"], r, s)
    return r


# ---------------------------------------------------------------- Free Roam
def _free_task(d):
    r = d["free"]["rating"]
    rng = random.Random()
    kinds = ["remediate"] * 5 + ["triage"] * 3 + ["validate"] * 2 + ["pick"] * 2 + ["cvss"] * 2 + (["exception"] * 2 if r >= 3 else []) + (["scan_safe"] if r >= 2 else [])
    recent = d["free"]["recent"][-1:]
    kind = rng.choice([k for k in kinds if k not in recent] or kinds)
    d["free"]["recent"] = (d["free"]["recent"] + [kind])[-8:]
    seed = rng.randrange(10 ** 6)
    pool = [p for p in POOL if p[3] <= max(1, round(r)) + 1] or POOL[:4]
    if kind == "remediate":
        a, inj, vid, _ = rng.choice(pool)
        w = W.build(seed, inject=[(a, i) for i in inj], prescan=True)
        o = story.REM(f"Fix and verify '{VD.BY_ID[vid]['title']}' on {a} - with the change type the policy calls for.", [(a, vid)],
                      [f"Findings ▸ {a} ▸ check its priority (the policy maths).", f"Remediation ▸ {a} ▸ pick the action that fixes it.",
                       "P1 = emergency change; anything else = normal (window).", "Rescan the range with a scan type that can see the fix."])
    elif kind == "triage":
        picks = rng.sample(pool, min(len(pool), rng.randint(2, 4)))
        w = W.build(seed, inject=[(a, i) for a, inj, _v, _d in picks for i in inj], prescan=True)
        grp = rng.choice(sorted({w["assets"][p[0]]["group"] for p in picks}))
        o = story.TRI(f"Triage every open finding in the {grp} range (priority P1-P4 or False positive).", [grp],
                      ["Use the policy: severity + KEV/exploit + exposure + criticality.", "Validate version-banner findings before trusting them."])
    elif kind == "validate":
        cand = [("TML-MAIL01", "apache_old", []), ("TML-WEB01", "regresshion", []), ("TML-WEB01", "regresshion", ["sw=openssh:9.3p1"]),
                ("TML-MAIL01", "apache_old", ["sw=apache:2.4.39"])]
        a, vid, inj = rng.choice(cand)
        w = W.build(seed, inject=[(a, i) for i in inj])
        if inj:
            w["assets"][a]["backport"].discard(vid)
        W.run_scan(w, {"type": "network", "groups": ["DMZ"], "name": "Monday external scan"}, days_ago=1, record=False)
        o = story.VAL(f"The external scan flags '{VD.BY_ID[vid]['title']}' on {a}. Validate it and set the right status.", f"{a}|{vid}",
                      ["Read the evidence: banner or installed file?", "Validate (credentialed package check).", "Real → keep it open (and prioritise). Back-ported → False positive with a note."])
    elif kind == "pick":
        vid = rng.choice(["log4shell", "zerologon", "chrome", "default_creds", "tls_old"])
        cands = [p for p in POOL if p[2] == vid]
        picks = rng.sample(cands, min(len(cands), rng.randint(1, 2))) if cands else []
        w = W.build(seed, inject=[(a, i) for a, inj, _v, _d in picks for i in inj] + ([("TML-BKP01", "sw=log4j:2.14.1")] if vid == "log4shell" and rng.random() < .5 else []))
        o = story.PICK(f"Select every asset affected by '{VD.BY_ID[vid]['title']}'.", f"vuln:{vid}",
                       ["Assets ▸ search the software / settings - or scan (credentialed is most complete).", "Don't forget assets nobody has scanned recently."])
    elif kind == "cvss":
        v = rng.choice([x for x in VD.VULNS if x["vector"]])
        w = W.build(seed)
        o = story.CV(v["vector"][9:], v["title"])
    elif kind == "exception":
        a, vid, inj = rng.choice(LEGACY)
        w = W.build(seed, prescan=True)
        o = story.EXC(f"{a} can't be fixed ('{VD.BY_ID[vid]['title']}'). Apply a compensating control and file a complete risk exception.", f"{a}|{vid}",
                      ["Remediation ▸ ACL or isolation (normal change).", "Findings ▸ the finding ▸ Request risk exception: owner, justification, controls, ≤ 90 days, plan."])
    else:
        w = W.build(seed, inject=[("WH-CAM-02", "flag=default_creds")])
        o = story.SCAN("Scan the OT range for vulnerabilities without crashing the conveyor PLC.", "network", ["OT"], safe=True,
                       guide=["Safe checks and/or exclude WH-PLC-01."])
    w["advisories"] = _kev_in(w)
    return w, _job(o, w, rng)


def free_start():
    d = _load()
    w, j = _free_task(d)
    return _begin({"kind": "free", "ref": "free", "title": "Free Roam", "jobs": [j], "t0": time.time()}, w)


def free_next():
    d = _load()
    s = _sess()
    if s["kind"] != "free":
        raise ModeError("Free Roam isn't running.")
    cur = s["jobs"][-1]
    if not cur["done"]:
        d["free"]["attempted"] += 1
        d["free"]["streak"] = 0
        d["free"]["rating"] = round(max(1.0, d["free"]["rating"] - 0.15), 2)
    w, j = _free_task(d)
    s["jobs"] = [j]
    WORLD["w"] = w
    _save(world=True)
    return session_view()


# ---------------------------------------------------------------- Challenge: patch sprint
def challenge_start(tier):
    d = _load()
    tier = int(tier)
    if not 1 <= tier <= d["challenge"]["unlocked"]:
        raise ModeError("That sprint is locked - get a B or better on the one before it.")
    name, mins, k = TIERS[tier - 1]
    rng = random.Random()
    picks, used = [], set()
    for p in rng.sample(POOL, len(POOL)):
        if p[0] in used or p[3] > tier + 2:
            continue
        picks.append(p)
        used.add(p[0])
        if len(picks) >= k:
            break
    w = W.build(rng.randrange(10 ** 6), inject=[(a, i) for a, inj, _v, _d in picks for i in inj], prescan=True)
    targets = []
    for a, _inj, vid, _d in picks:
        pr = W.priority(w["assets"][a], VD.BY_ID[vid])
        targets.append([a, vid, pr, {1: 8, 2: 4, 3: 2, 4: 1}[pr]])
    tot = sum(t[3] for t in targets)
    o = {"type": "sprint", "text": f"Patch sprint: verify fixes worth at least {round(tot * 0.7)} of the {tot} risk points from this week's findings - highest risk first, no outages, right change types.",
         "targets": targets, "target_pts": round(tot * 0.7)}
    w["advisories"] = _kev_in(w)
    j = _job(o, w, rng)
    return _begin({"kind": "challenge", "ref": f"tier{tier}", "title": f"Patch sprint - {name}", "tier": tier, "jobs": [j], "t0": time.time(),
                   "ends": time.time() + mins * 60}, w)


def challenge_finish():
    d = _load()
    s = _sess()
    if s["kind"] != "challenge":
        raise ModeError("No sprint running.")
    w = WORLD["w"]
    j = s["jobs"][0]
    rows, pts = [], 0
    for a, vid, pr, p in j["targets"]:
        ok = verified(w, a, vid, since=s["t0"])
        pts += p if ok else 0
        rows.append({"asset": a, "title": VD.BY_ID[vid]["title"], "priority": pr, "points": p, "verified": ok})
    flags = sorted({x["flag"] for x in w["audit"] if x.get("flag")})
    base = min(100, round(100 * pts / max(1, j["target_pts"])))
    left = max(0, s["ends"] - time.time())
    score = max(0, base - 10 * len(flags) + (round(10 * left / (TIERS[s["tier"] - 1][1] * 60)) if base >= 100 and not flags else 0))
    score = min(100, score)
    grade = "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 65 else "D" if score >= 50 else "F"
    ch = d["challenge"]
    tier = s["tier"]
    if grade in ("A", "B") and ch["unlocked"] == tier and tier < len(TIERS):
        ch["unlocked"] = tier + 1
    prev = ch["best"].get(str(tier))
    if not prev or score > prev["score"]:
        ch["best"][str(tier)] = {"score": score, "grade": grade}
    ch["runs"] = (ch["runs"] + [{"t": time.time(), "tier": tier, "score": score, "grade": grade}])[-60:]
    d["stats"]["verified"] += sum(r["verified"] for r in rows)
    d["stats"]["policy_flags"] += len(flags)
    xp = _xp(score * tier // 2)
    d["session"] = None
    _save(world=True)
    return {"tier": tier, "tier_name": TIERS[tier - 1][0], "score": score, "grade": grade, "rows": rows, "points": pts, "target": j["target_pts"], "flags": flags,
            "unlocked": ch["unlocked"], "xp": xp}


def practice_start():
    rng = random.Random()
    picks = rng.sample(POOL, 6)
    w = W.build(rng.randrange(10 ** 6), inject=[(a, i) for a, inj, _v, _d in picks for i in inj], shadow=True)
    w["advisories"] = _kev_in(w)
    return _begin({"kind": "practice", "ref": "sandbox", "title": "Practice sandbox", "jobs": [], "t0": time.time()}, w)


def leave():
    d = _load()
    s = d["session"]
    if s and s["kind"] == "challenge":
        return {"result": challenge_finish()}
    d["session"] = None
    _save(world=True)
    return {"ok": True}


# ============================================================================== views
def session_view():
    d = _load()
    s = d["session"]
    if not s:
        return {"session": None}
    _refresh()
    out = {"session": {"kind": s["kind"], "ref": s["ref"], "title": s["title"]}, "jobs": [job_public(j) for j in s["jobs"]]}
    if s["kind"] == "story":
        m = story.BY_ID[s["ref"]]
        out["mission"] = {"id": m["id"], "chapter": m["chapter"], "title": m["title"], "who": story.PEOPLE[m["who"]], "brief": m["brief"],
                          "learn": [{"id": a, "title": learn.BY_ID[a]["title"]} for a in m["learn"] if a in learn.BY_ID], "complete": all(j["done"] for j in s["jobs"])}
    elif s["kind"] == "free":
        f = d["free"]
        out["free"] = {"rating": f["rating"], "level": LEVEL_NAMES[max(1, min(10, round(f["rating"])))], "streak": f["streak"], "solved": f["solved"]}
    elif s["kind"] == "challenge":
        out["challenge"] = {"tier": s["tier"], "tier_name": TIERS[s["tier"] - 1][0], "remaining": max(0, round(s["ends"] - time.time()))}
        j = s["jobs"][0]
        out["sprint"] = [{"asset": a, "title": VD.BY_ID[v]["title"], "verified": verified(WORLD["w"], a, v, since=s["t0"])} for a, v, _p, _pts in j["targets"]]
    return out


def hub():
    d = _load()
    done = d["story"]["done"]
    chapters = []
    for n, title, blurb in story.CHAPTERS:
        ms = []
        for m in story.MISSIONS:
            if m["chapter"] == n:
                st = done.get(m["id"])
                ms.append({"id": m["id"], "title": m["title"], "status": "done" if st else ("open" if _unlocked(m["id"]) else "locked"), "stars": st["stars"] if st else 0})
        chapters.append({"n": n, "title": title, "blurb": blurb, "missions": ms, "complete": all(x["status"] == "done" for x in ms)})
    f = d["free"]
    s = d["session"]
    return {"xp": d["xp"], "rank": rank(d["xp"]), "chapters": chapters,
            "free": {"rating": f["rating"], "level": LEVEL_NAMES[max(1, min(10, round(f["rating"])))], "solved": f["solved"], "best_streak": f["best_streak"]},
            "challenge": {"unlocked": d["challenge"]["unlocked"], "best": d["challenge"]["best"],
                          "tiers": [{"n": i + 1, "name": t[0], "minutes": t[1], "findings": t[2]} for i, t in enumerate(TIERS)]},
            "session": {"kind": s["kind"], "title": s["title"]} if s else None}


def tick():
    _count_time()
    d = _load()
    s = d["session"]
    out = {}
    if s:
        newly = _refresh()
        if newly:
            out["completed"] = [job_public(j)["title"] for j in newly]
            _save()
        if s["kind"] == "challenge":
            left = s["ends"] - time.time()
            out["remaining"] = max(0, round(left))
            if left <= 0:
                out["challenge_over"] = challenge_finish()
    store.save("vuln", d)
    if _W["dirty"] and time.time() - _W["last"] > 8 and d.get("session"):
        _save_world()
    return out


def _vpub(v):
    return {k: v[k] for k in ("id", "title", "cves", "vector", "cvss", "sev", "kev", "exploit", "desc", "solution", "cwe", "plugin", "product", "remote", "web", "banner")}


def assets_view(w):
    out = []
    for a in w["assets"].values():
        opn = [e for e in w["register"].values() if e["asset"] == a["name"] and e["status"] in ("Open", "In remediation")]
        out.append({"name": a["name"], "ip": a["ip"], "group": a["group"], "os": W.OS_NAMES[a["os"]], "owner": a["owner"], "crit": a["crit"], "exposure": a["exposure"],
                    "desc": a["desc"], "sw": a["sw"], "inventory": a["inventory"], "down": a["down"], "decom": a["decom"], "mitig": sorted(a["mitig"]),
                    "legacy": a["legacy"], "fragile": a["fragile"], "open": len(opn), "ports": a["ports"]})
    return sorted([x for x in out if x["inventory"] or any(h["asset"] == x["name"] for s in w["scans"] for h in s["hosts"])], key=lambda x: (x["group"], x["name"]))


def finding_rows(w):
    rows = []
    for e in w["register"].values():
        a, v = w["assets"][e["asset"]], VD.BY_ID[e["vid"]]
        rows.append({"key": e["key"], "asset": e["asset"], "ip": a["ip"], "group": a["group"], "vid": v["id"], "title": v["title"], "cves": v["cves"], "cvss": v["cvss"],
                     "sev": v["sev"], "kev": v["kev"], "status": e["status"], "priority": e["priority"], "validated": e["validated"], "by": e["by"],
                     "age": round((time.time() - e["first_t"]) / 86400, 1), "exposure": W.exposure_now(a, v), "crit": a["crit"]})
    order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3, "Info": 4}
    return sorted(rows, key=lambda r: (r["status"] in ("Resolved", "Not detected", "False positive", "Risk accepted"), order[r["sev"]], -r["cvss"], r["asset"]))


def finding_view(w, key):
    e = w["register"].get(key)
    if not e:
        raise ModeError("No such finding.")
    a, v = w["assets"][e["asset"]], VD.BY_ID[e["vid"]]
    out = {"entry": e, "vuln": _vpub(v), "asset": assets_view(w) and next(x for x in assets_view(w) if x["name"] == a["name"]),
           "exceptions": [x for x in w["exceptions"] if x["key"] == key], "fixes": [W.action_label(f) for f in v["fix"]],
           "mitigations": [VD.MITIGATIONS[m] for m in v["mitig"]], "sla_days": W.SLA_DAYS}
    s = _load()["session"]
    if e["priority"] or (s and s["kind"] == "practice"):
        out["policy"] = W.explain_priority(a, v)
    return out


def actions_view(w, asset):
    a = w["assets"].get(asset)
    if not a:
        raise ModeError("No such asset.")
    acts = []
    for act in W.actions_for(a):
        fx = [v["title"] for v in VD.VULNS if W.conditions(a, v) and (act in v["fix"])]
        mit = [v["title"] for v in VD.VULNS if W.conditions(a, v) and act.startswith("mitigate:") and act[9:] in v["mitig"]]
        acts.append({"act": act, "label": W.action_label(act), "fixes": fx, "mitigates": mit})
    return {"asset": asset, "actions": acts, "window": W.WINDOW, "legacy": a["legacy"]}


# ============================================================================== API
def api(action, body):
    with _lock:
        try:
            return _api(action, body)
        except ValueError as e:
            raise ModeError(str(e))
        except KeyError as e:
            raise ModeError(f"Not found: {e}")


def _api(action, body):
    if action == "hub":
        _count_time()
        return hub()
    if action == "session":
        return session_view()
    if action == "tick":
        return tick()
    if action == "leave":
        return leave()
    if action == "story_start":
        return story_start(str(body.get("id")))
    if action == "story_finish":
        return story_finish()
    if action == "free_start":
        return free_start()
    if action == "free_next":
        return free_next()
    if action == "challenge_start":
        return challenge_start(body.get("tier", 1))
    if action == "challenge_finish":
        return {"result": challenge_finish()}
    if action == "practice_start":
        return practice_start()
    if action == "submit":
        return do_submit(body)
    if action == "hint":
        return do_hint(body.get("key"))
    # ---- the program's tools
    if action == "assets":
        w = _w()
        return {"assets": assets_view(w), "groups": W.GROUPS}
    if action == "scan_run":
        w = _w()
        cfg = body.get("cfg") or {}
        sc = W.run_scan(w, {"type": str(cfg.get("type")), "groups": cfg.get("groups") or [], "exclude": cfg.get("exclude") or [], "safe": bool(cfg.get("safe")),
                            "name": str(cfg.get("name") or "")[:60] or None})
        st = _load()["stats"]
        st["scans"] += 1
        st["outages"] += len(sc["crashed"])
        newly = _refresh(w)
        _save()
        return {"scan": scan_summary(sc), "completed": [_title(j) for j in newly]}
    if action == "scans":
        return {"scans": [scan_summary(s) for s in reversed(_w()["scans"])]}
    if action == "scan_get":
        w = _w()
        s = next((x for x in w["scans"] if x["id"] == int(body.get("id"))), None)
        if not s:
            raise ModeError("No such scan.")
        return dict(scan_summary(s), hosts=s["hosts"], notes=s["notes"],
                    findings=[{"asset": f["asset"], "vid": f["vid"], "title": VD.BY_ID[f["vid"]]["title"], "sev": VD.BY_ID[f["vid"]]["sev"], "cvss": VD.BY_ID[f["vid"]]["cvss"],
                               "kev": VD.BY_ID[f["vid"]]["kev"], "key": f"{f['asset']}|{f['vid']}"} for f in s["findings"]])
    if action == "findings":
        return {"rows": finding_rows(_w())}
    if action == "finding":
        return finding_view(_w(), str(body.get("key")))
    if action == "finding_set":
        w = _w()
        e = w["register"].get(str(body.get("key")))
        if not e:
            raise ModeError("No such finding.")
        if "priority" in body:
            p = body.get("priority")
            e["priority"] = int(p) if p in (1, 2, 3, 4, "1", "2", "3", "4") else None
        if "status" in body:
            stt = str(body["status"])
            if stt not in ("Open", "False positive", "In remediation"):
                raise ModeError("Status can be Open, In remediation or False positive here. 'Risk accepted' comes from filing an exception; 'Resolved' from a rescan.")
            if stt == "False positive" and not e["validated"]:
                W.audit(w, "fp_unvalidated", e["key"], flag=None)
            e["status"] = stt
        if "notes" in body:
            e["notes"] = str(body["notes"])[:2000]
        _save()
        return finding_view(w, e["key"])
    if action == "validate":
        w = _w()
        r = W.validate(w, str(body.get("key")))
        _load()["stats"]["validated"] += 1
        _save()
        return r
    if action == "actions":
        return actions_view(_w(), str(body.get("asset")))
    if action == "change_new":
        w = _w()
        ch = W.change(w, str(body.get("asset")), str(body.get("act")), str(body.get("kind")), str(body.get("why", "")))
        newly = _refresh(w)
        _save()
        return {"change": ch, "completed": [_title(j) for j in newly]}
    if action == "changes":
        return {"changes": list(reversed(_w()["changes"])), "window": W.WINDOW}
    if action == "exception_new":
        w = _w()
        x = W.add_exception(w, str(body.get("key")), body.get("form") or {})
        _load()["stats"]["exceptions"] += 1
        newly = _refresh(w)
        _save()
        return {"exception": x, "grade": grade_exception(w, x["key"], x), "completed": [_title(j) for j in newly]}
    if action == "exceptions":
        return {"exceptions": list(reversed(_w()["exceptions"]))}
    if action == "intel":
        w = _w()
        return {"advisories": [learn.advisory(v) for v in w.get("advisories", [])],
                "kev": [{"id": v["id"], "title": v["title"], "cves": v["cves"], "product": v["product"]} for v in VD.VULNS if v["kev"]]}
    if action == "reports":
        w = _w()
        return {"metrics": W.metrics(w), "sla_days": W.SLA_DAYS}
    if action == "audit":
        return {"audit": [a for a in _w()["audit"] if a["kind"] in ("scan", "change", "exception", "validate", "outage", "policy", "change_failed")][-80:]}
    # ---- learning (no session needed)
    if action == "learn_catalog":
        c = learn.catalog()
        c["missions"] = [{"id": m["id"], "title": m["title"], "chapter": m["chapter"]} for m in story.MISSIONS]
        return c
    if action == "learn_article":
        return learn.article(str(body.get("id")))
    if action == "learn_mission":
        m = story.BY_ID[str(body.get("id"))]
        return {"id": m["id"], "title": m["title"], "brief": m["brief"], "who": story.PEOPLE[m["who"]],
                "objectives": [{"type": o["type"], "text": o.get("text") or (f"Score {o['vector']}" if o["type"] == "cvss" else ""), "guide": o.get("guide", []),
                                "answer": o.get("answer") if o["type"] == "quiz" else None} for o in m["objectives"]]}
    if action == "vulndb":
        return {"vulns": [_vpub(v) for v in VD.VULNS], "upgrades": VD.UPGRADES}
    if action == "cvss_calc":
        vec = str(body.get("vector", ""))
        return {"score": VD.cvss31(vec), "sev": VD.severity(VD.cvss31(vec)), "breakdown": cvss_breakdown(vec)}
    if action == "drill":
        q = learn.drill(str(body.get("kind")))
        return {"q": q["q"], "options": q["options"], "token": q["answer"], "explain": q["explain"]}
    if action == "drill_result":
        d = _load()
        d["stats"]["drills"] += 1
        d["stats"]["drills_right"] += bool(body.get("ok"))
        store.save("vuln", d)
        return {"ok": True}
    if action == "shutdown":
        if _data:
            _save(world=True)
        return {"ok": True}
    raise ModeError("Unknown action.")


def scan_summary(s):
    sev = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0, "Info": 0}
    for f in s["findings"]:
        sev[VD.BY_ID[f["vid"]]["sev"]] += 1
    return {"id": s["id"], "name": s["name"], "type": s["type"], "groups": s["groups"], "exclude": s["exclude"], "safe": s["safe"], "t": s["t"], "hosts_n": len(s["hosts"]),
            "sev": sev, "crashed": s["crashed"], "n": len(s["findings"])}


# ============================================================================== shell hooks
def stats():
    with _lock:
        d = _load()
        st = d["stats"]
        f = d["free"]
        graded = st["triaged"] + st["cvss"]
        acc = round(100 * (st["triage_points"] + st["cvss_right"]) / graded, 1) if graded else 0
        return {"xp": d["xp"], "rank": rank(d["xp"])["name"], "minutes": round(d["minutes"]), "completed": len(d["story"]["done"]),
                "completed_label": "story missions", "total_missions": len(story.MISSIONS), "graded": graded, "accuracy": acc,
                "extra": {"Scans run": st["scans"], "Outages caused by scans": st["outages"], "Findings triaged": st["triaged"], "Fixes verified": st["verified"],
                          "False positives caught": st["fp_found"], "Risk exceptions filed": st["exceptions"], "Policy flags": st["policy_flags"],
                          "CVSS scored": f"{st['cvss_right']}/{st['cvss']}", "Executive summaries": st["reports"],
                          "Free Roam level": f"{f['rating']} ({LEVEL_NAMES[max(1, min(10, round(f['rating'])))]})", "Patch sprint unlocked": f"{d['challenge']['unlocked']} / {len(TIERS)}"}}


def persona():
    return """You are Rafael Ortiz, Vulnerability Management Lead at Tidemark Logistics (freight and port logistics, Houston/Galveston), mentoring a complete
beginner inside a vulnerability management simulator. They run the whole lifecycle with in-game tools: Assets (inventory with criticality, exposure, owners,
software), Scanner (discovery, network/uncredentialed, credentialed, web scans with safe checks and exclusions - like Nessus/OpenVAS), Findings (the
register: validate, set priority P1-P4, false positive, request risk exception), Remediation (change requests: normal = Saturday maintenance window,
emergency = P1 only; patch/upgrade/config/compensating controls), Intel (CISA KEV advisories) and Reports (metrics, executive summary).
Tidemark's priority policy: severity points (Critical 4, High 3, Medium 2, Low 1) + KEV +2 or public exploit +1 + exposure (internet +2, internet behind
WAF +1, internal 0, restricted -1, isolated -2) + asset criticality (4-5 +1, 1-2 -1). >=7 P1 (48 h), 5-6 P2 (14 d), 3-4 P3 (30 d), <=2 P4 (90 d).
Teach the WHY, point to the exact tool and step, relate to CySA+ (Domain 2) and real jobs. Guide toward answers on graded tasks rather than handing them
over unless they're clearly stuck. Stress: credentialed scans, validating before acting, risk-based prioritisation, safe OT scanning, verifying fixes by
rescan, documented time-limited exceptions. Keep it short and practical."""


def mentor_context(ctx):
    with _lock:
        d = _load()
        s = d.get("session")
        parts = []
        if not s:
            parts.append("Nothing running - they're on Vuln Management Home or in Learn.")
        else:
            parts.append(f"Running: {s['title']} ({s['kind']}).")
            if s["kind"] == "challenge":
                parts.append("Timed patch sprint: no hints - explain concepts only.")
            for j in s["jobs"]:
                if not j["done"]:
                    parts.append(f"Open task: {_title(j)}")
                    if j["guide"] and s["kind"] != "challenge":
                        parts.append(K.block(j["guide"]))
            w = WORLD["w"]
            if w:
                m = W.metrics(w)
                parts.append(f"Register: {m['open']} open real findings, {m['kev']} on KEV, risk points {m['risk']}. Scans run: {len(w['scans'])}.")
                fl = [a["flag"] for a in w["audit"] if a.get("flag")]
                if fl:
                    parts.append("Policy problems so far: " + "; ".join(fl[-5:]))
        for k in ("screen", "finding", "selection"):
            if ctx.get(k):
                parts.append(f"{k.title()}:\n{str(ctx[k])[:3500]}")
        return "\n\n".join(parts)


def selftest():
    from . import solve
    return solve.selftest()
