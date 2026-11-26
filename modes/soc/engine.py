"""The SIEM engine behind SOC Analyst mode: one active session at a time (a story mission, a free-roam shift or a
challenge run), its log data, its notable events (alerts), triage, cases, intel and change calendar.

Session data lives in the SOC save. Background events are regenerated from the seed on demand; only injected
scenario events are stored.
"""
import random
import re
import time
from collections import Counter, OrderedDict

from core import spl
from . import scenarios as SC
from . import world as W

SEV_ORDER = ["low", "medium", "high", "critical"]
STATUSES = ["new", "in progress", "pending", "resolved", "closed"]


class ModeError(Exception):
    pass


# ------------------------------------------------------------------ background cache
_bg = OrderedDict()


def _background(minute, seed, profile):
    key = (minute, seed, tuple(sorted((profile or {}).items())))
    if key in _bg:
        _bg.move_to_end(key)
        return _bg[key]
    ev = W.background(minute, seed, profile)
    _bg[key] = ev
    if len(_bg) > 6000:
        _bg.popitem(last=False)
    return ev


# ------------------------------------------------------------------ sessions
def new_session(kind, ref, seed, now, window_minutes, profile, live=False, title="", meta=None):
    return {"kind": kind, "ref": ref, "title": title, "seed": seed, "now": now, "started": time.time(), "live": live,
            "window": [now - window_minutes * 60, now], "profile": profile, "injected": [], "alerts": [], "calendar": [],
            "intel": {}, "cases": [], "searches": [], "next_alert": 1, "next_case": 1, "meta": meta or {}, "last_tick": time.time()}


def session_now(s):
    if s.get("live"):
        return time.time()
    return s["now"]


def inject(s, scen, alert=True, at=None):
    """Add a scenario's events (and usually its alert) to the session."""
    rec = {"id": f"S{len(s['injected']) + 1}", "scenario": scen["scenario"], "variant": scen["variant"], "events": scen["events"]}
    s["injected"].append(rec)
    s["calendar"] += scen.get("calendar", [])
    s["calendar"].sort(key=lambda c: c["time"])
    s["intel"].update(scen.get("intel_entries", {}))
    if not alert:
        return None
    a = {"id": f"N-{s['next_alert']:04d}", "rule": scen["rule"], "title": scen["title"], "severity": scen["severity"],
         "time": at or scen["last_time"] + 30, "first": scen["first_time"], "host": scen.get("host", ""), "user": scen.get("user", ""),
         "src": scen.get("src", ""), "dest": scen.get("dest", ""), "status": "new", "owner": "", "comments": [],
         "mitre": scen.get("mitre", []), "playbook": scen.get("playbook", ""), "entities": scen.get("entities", []),
         "scenario": scen["scenario"], "variant": scen["variant"], "difficulty": scen.get("difficulty", 1), "category": scen.get("category", ""),
         "truth": scen["truth"], "facts": scen.get("facts", {}), "inj": rec["id"], "triage": None,
         "drilldown": drilldown(scen)}
    s["next_alert"] += 1
    s["alerts"].append(a)
    return a


def drilldown(scen):
    idx = sorted({e["index"] for e in scen["events"]})
    key = scen.get("src") or scen.get("host") or scen.get("user")
    term = f'"{key}"' if key else ""
    t0, t1 = int(scen["first_time"] - 300), int(scen["last_time"] + 300)
    q = ("index=" + idx[0]) if len(idx) == 1 else "(" + " OR ".join(f"index={i}" for i in idx) + ")"
    return f"{q} {term} earliest={t0} latest={t1}".replace("  ", " ")


def source_for(s):
    seed, prof = s["seed"], s.get("profile")
    injected = [e for r in s["injected"] for e in r["events"]]
    injected.sort(key=lambda e: e["_time"])

    def source(e0, e1):
        lo = max(e0, s["window"][0] if not s.get("live") else e0)
        hi = min(e1, session_now(s))
        out = []
        if hi - lo > 7 * 86400:
            lo = hi - 7 * 86400
        m0, m1 = int(lo // 60), int(hi // 60)
        if m1 - m0 > 3 * 1440:                       # very long ranges: sample background (keeps it fast)
            step = max(1, (m1 - m0) // 1440)
        else:
            step = 1
        for m in range(m0, m1 + 1, step):
            out.extend(_background(m, seed, prof))
        out.extend(e for e in injected if lo <= e["_time"] <= hi)
        return out
    return source


# ------------------------------------------------------------------ search
def _span_for(seconds):
    for lim, sp in ((900, 30), (3600, 60), (4 * 3600, 300), (24 * 3600, 1800), (7 * 86400, 3600 * 6)):
        if seconds <= lim:
            return sp
    return 86400


def search(s, query, earliest=None, latest=None):
    q = (query or "").strip()
    if not q:
        raise ModeError("Type a search first, e.g. index=linux action=failure")
    now = session_now(s)
    e0 = _time_arg(earliest, now, s)
    e1 = _time_arg(latest, now, s) if latest not in (None, "", "now") else now
    t_start = time.time()
    try:
        r = spl.run(q, source_for(s), now=now, earliest=e0, latest=e1, max_events=300)
    except spl.SPLError as e:
        raise ModeError(str(e))
    took = round(time.time() - t_start, 2)
    s["searches"] = (s["searches"] + [{"q": q, "t": time.time(), "total": r["total"]}])[-40:]
    out = {"type": r["type"], "total": r["total"], "scanned": r.get("scanned"), "earliest": r["earliest"], "latest": r["latest"],
           "took": took, "query": q}
    if r["type"] == "table":
        out.update(columns=r["columns"], rows=r["rows"])
        return out
    rows = r.pop("_all")
    span = _span_for(r["latest"] - r["earliest"])
    b0 = int(r["earliest"] // span * span)
    nb = int((r["latest"] - b0) // span) + 1
    buckets = [0] * max(1, nb)
    for e in rows:
        i = int((e["_time"] - b0) // span)
        if 0 <= i < len(buckets):
            buckets[i] += 1
    out["timeline"] = {"start": b0, "span": span, "counts": buckets}
    out["fields"] = field_summary(rows)
    out["events"] = [{"time": spl.fmt_time(e["_time"]), "t": e["_time"], "raw": e["_raw"],
                      "fields": {k: _str(v) for k, v in e.items() if k not in ("_raw", "_time")}} for e in r["events"]]
    return out


def _str(v):
    return v if isinstance(v, str) else str(v)


def field_summary(rows, top=8):
    counts, vals = Counter(), {}
    for e in rows:
        for k, v in e.items():
            if k in ("_raw", "_time"):
                continue
            counts[k] += 1
            vals.setdefault(k, Counter())[_str(v)] += 1
    out = []
    for k, n in counts.most_common():
        c = vals[k]
        out.append({"field": k, "count": n, "distinct": len(c), "pct": round(100 * n / max(1, len(rows))),
                    "top": [[v, x, round(100 * x / n)] for v, x in c.most_common(top)]})
    out.sort(key=lambda f: (f["field"] not in ("host", "index", "sourcetype", "source"), -f["count"], f["field"]))
    return out[:40]


def _time_arg(v, now, s):
    if v in (None, ""):
        return s["window"][0] if not s.get("live") else now - 3600
    if v == "session":
        return s["window"][0]
    try:
        return float(v)
    except (TypeError, ValueError):
        return spl.rel_time(str(v), now)


# ------------------------------------------------------------------ alerts
def public_alert(a, full=False):
    keys = ["id", "rule", "title", "severity", "time", "first", "host", "user", "src", "dest", "status", "owner", "mitre",
            "playbook", "entities", "category", "drilldown"]
    d = {k: a.get(k) for k in keys}
    d["time_str"] = spl.fmt_time(a["time"])
    d["triaged"] = bool(a.get("triage"))
    if a.get("triage"):
        d["triage"] = {k: v for k, v in a["triage"].items() if k not in ("truth",)}
    if full:
        d["comments"] = a.get("comments", [])
        d["rule_info"] = SC.RULES.get(a["rule"], {})
    return d


def visible_alerts(s):
    now = session_now(s)
    return [a for a in s["alerts"] if a["time"] <= now]


def find_alert(s, aid):
    for a in s["alerts"]:
        if a["id"] == aid:
            return a
    raise ModeError("No alert with that ID in this session.")


def related(s, a):
    ents = set(a.get("entities", []))
    out = []
    for b in visible_alerts(s):
        if b["id"] != a["id"] and ents & set(b.get("entities", [])):
            out.append({"id": b["id"], "title": b["title"], "time_str": spl.fmt_time(b["time"]), "status": b["status"]})
    return out


def update_alert(s, aid, body):
    a = find_alert(s, aid)
    if "status" in body and body["status"] in STATUSES:
        a["status"] = body["status"]
    if "owner" in body:
        a["owner"] = str(body["owner"])[:40]
    if body.get("comment"):
        a["comments"].append({"t": time.time(), "text": str(body["comment"])[:2000]})
    return public_alert(a, True)


def grade_triage(a, disposition, severity, escalate_note=""):
    """Returns the grade dict. 60 for the disposition, 25 for severity, 15 for a usable note."""
    truth = a["truth"]
    pts, items = 0, []
    d_ok = disposition == truth["disposition"]
    near = {("tp_tier1", "tp_escalate"), ("tp_escalate", "tp_tier1"), ("btp", "fp"), ("fp", "btp")}
    if d_ok:
        pts += 60
        items.append(["Disposition", 60, 60, "Correct."])
    elif (disposition, truth["disposition"]) in near:
        pts += 25
        items.append(["Disposition", 25, 60, f"Close - it was '{SC.DISP[truth['disposition']]}'."])
    else:
        items.append(["Disposition", 0, 60, f"It was '{SC.DISP[truth['disposition']]}'."])
    si = SEV_ORDER.index(severity) if severity in SEV_ORDER else -9
    ti = SEV_ORDER.index(truth["severity"])
    if si == ti:
        pts += 25
        items.append(["Severity", 25, 25, "Correct."])
    elif abs(si - ti) == 1:
        pts += 12
        items.append(["Severity", 12, 25, f"One level off - it was {truth['severity']}."])
    else:
        items.append(["Severity", 0, 25, f"It was {truth['severity']}."])
    note = (escalate_note or "").strip()
    keys = [str(v) for v in (a.get("src"), a.get("host"), a.get("user")) if v]
    if len(note) >= 40 and (not keys or any(k.lower() in note.lower() for k in keys)):
        pts += 15
        items.append(["Notes", 15, 15, "Your note names what happened and the key entity."])
    elif len(note) >= 15:
        pts += 7
        items.append(["Notes", 7, 15, "Good start - name the key host/IP/user and what you found."])
    else:
        items.append(["Notes", 0, 15, "Always leave a note: what you checked, what you found, why you decided."])
    return {"score": pts, "items": items, "correct": d_ok, "why": truth["why"], "clue": truth["clue"],
            "answer": {"disposition": truth["disposition"], "disposition_label": SC.DISP[truth["disposition"]], "severity": truth["severity"]}}


def triage(s, aid, body):
    a = find_alert(s, aid)
    if a.get("triage"):
        raise ModeError("You already triaged this alert.")
    disp = str(body.get("disposition", ""))
    sev = str(body.get("severity", ""))
    if disp not in SC.DISP or sev not in SEV_ORDER:
        raise ModeError("Choose a disposition and a severity.")
    g = grade_triage(a, disp, sev, str(body.get("note", "")))
    a["triage"] = {"disposition": disp, "severity": sev, "note": str(body.get("note", ""))[:3000], "t": time.time(), **g}
    a["status"] = "closed" if disp in ("btp", "fp", "tp_tier1") else "pending"
    if disp == "tp_escalate":
        a["owner"] = "IR (escalated)"
    return {"alert": public_alert(a, True), "grade": g}


# ------------------------------------------------------------------ cases (investigations)
def case_new(s, title, alert_ids):
    c = {"id": f"CASE-{s['next_case']:03d}", "title": str(title)[:120] or "Investigation", "alerts": list(alert_ids or []),
         "created": time.time(), "status": "open", "timeline": [], "notes": "", "report": None}
    s["next_case"] += 1
    s["cases"].append(c)
    return c


def case_find(s, cid):
    for c in s["cases"]:
        if c["id"] == cid:
            return c
    raise ModeError("No such case.")


def case_add(s, cid, item):
    c = case_find(s, cid)
    it = {"t": float(item.get("t") or time.time()), "text": str(item.get("text", ""))[:2000], "kind": str(item.get("kind", "note"))[:20]}
    c["timeline"].append(it)
    c["timeline"].sort(key=lambda x: x["t"])
    return c


# ------------------------------------------------------------------ lookups
def intel(s, ioc):
    r = W.lookup(ioc, s.get("intel"))
    seen = sum(1 for rec in s["injected"] for e in rec["events"] if str(ioc) in e["_raw"])
    return {**r, "seen_in_session": seen}


def calendar(s):
    now = session_now(s)
    return [dict(c, time_str=spl.fmt_time(c["time"])) for c in s["calendar"] if c["time"] <= now + 86400]


def assets():
    return [{"name": n, **h} for n, h in W.HOSTS.items()]


def identities():
    out = [{"user": u, **d, "email": f"{u}@{W.DOMAIN}", "admin": bool(d.get("admin")), "vip": bool(d.get("vip"))} for u, d in W.USERS.items()]
    out += [{"user": u, "name": u, "dept": "Service account", "title": d["desc"], "service": True} for u, d in W.SERVICE_ACCOUNTS.items()]
    return out


def dashboard(s):
    now = session_now(s)
    vis = visible_alerts(s)
    r = search(s, "index=* | stats count by index", earliest=s["window"][0] if not s.get("live") else now - 3600, latest=now)
    by_idx = {row[0]: int(row[1]) for row in r["rows"]} if r["type"] == "table" else {}
    sev = Counter(a["severity"] for a in vis if a["status"] not in ("closed", "resolved"))
    return {"events_by_index": by_idx, "open_by_severity": {k: sev.get(k, 0) for k in SEV_ORDER},
            "open": sum(1 for a in vis if a["status"] not in ("closed", "resolved")), "total_alerts": len(vis),
            "top_rules": Counter(a["rule"] for a in vis).most_common(6),
            "window": [s["window"][0] if not s.get("live") else now - 3600, now], "live": bool(s.get("live")),
            "now_str": spl.fmt_time(now)}


def context_text(s):
    """Short description of the session for the AI mentor."""
    if not s:
        return "No session is running."
    vis = visible_alerts(s)
    lines = [f"Session: {s['kind']} - {s.get('title', '')}. Simulated time: {spl.fmt_time(session_now(s))} UTC."]
    for a in vis[-8:]:
        lines.append(f"- Alert {a['id']} {a['title']} (severity {a['severity']}, status {a['status']})")
    if s["searches"]:
        lines.append(f"Their last search: {s['searches'][-1]['q']} ({s['searches'][-1]['total']} results)")
    return "\n".join(lines)
