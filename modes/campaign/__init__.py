"""Campaign mode: BRACKISH TIDE - one story across every kind of security work at Kestrel Logistics (fictional).

This mode is completely separate from the other modes. Its beats happen in the campaign's OWN workspaces (a Help Desk-style
desk, a SOC-style console, ...), built from the campaign's own data. It never reads, starts, changes or saves anything that
belongs to another mode - their free play, sessions and progress are untouchable from here. It shares only stateless helpers
(the SPL search engine in core/spl.py) and the look.

Save: save/campaign/progress.json
  beats   beat id -> {"done", "pct", "best", "runs", "t", "debrief"}
  flags   what the player's choices decided - read by later beats (only first runs set them; replays are practice)
  case    the case file: pinned evidence and the campaign log
  session the beat in progress
"""
import threading
import time

from core import spl, store
from . import prologue as P

META = {"id": "campaign", "name": "Campaign", "icon": "🌊"}
_lock = threading.RLock()
_data = None


class ModeError(Exception):
    pass


# ================================================================================================ structure
ACTS = [
    {"id": "prologue", "title": "Prologue", "name": "Slack Water", "blurb": "Monday, 5 October. A dispatcher's phone won't stop buzzing.", "beats": ["p1", "p2"]},
    {"id": "act1", "title": "Act 1", "name": "Low Tide", "blurb": "Initial access: the phishing wave, the vishing call, the VPN.", "beats": [], "soon": True},
    {"id": "act2", "title": "Act 2", "name": "Undertow", "blurb": "Persistence and spread across the domain.", "beats": [], "soon": True},
    {"id": "act3", "title": "Act 3", "name": "Riptide", "blurb": "The insider selling manifests.", "beats": [], "soon": True},
    {"id": "act4", "title": "Act 4", "name": "Storm Surge", "blurb": "Ransomware in hurricane season.", "beats": [], "soon": True},
    {"id": "epilogue", "title": "Epilogue", "name": "Clear Water", "blurb": "The report, the board and the final certification.", "beats": [], "soon": True},
]
BEATS = {
    "p1": {"id": "p1", "act": "prologue", "n": 1, "title": "Too Many Prompts", "desk": "helpdesk", "where": "Service Desk", "clock": "Mon 5 Oct · 07:20 CDT",
           "from": "Service desk queue", "role": "Service desk analyst (Level 1)",
           "brief": "It's your Monday shift on Kestrel's service desk. The phone rings: Rosa Delgado from Dispatch, and she sounds worried.",
           "objectives": ["Verify who you're talking to - follow policy SD-04", "Find out what happened", "Check Rosa's sign-in log",
                          "Secure the account without stopping Rosa working", "Tell Rosa what to do next time",
                          "Log the ticket: category, priority, routing and notes"]},
    "p2": {"id": "p2", "act": "prologue", "n": 2, "title": "Push and Shove", "desk": "soc", "where": "SOC", "clock": "Mon 5 Oct · 09:40 CDT",
           "from": "Nadia Brennan, Security Operations Manager", "role": "SOC analyst (Tier 1)",
           "brief": "The service desk's escalation landed in the SOC queue next to an alert that fired at 06:52. Nadia wants to know exactly what the "
                    "attacker did with Rosa's account, who else they went after, and who they are - before lunch.",
           "objectives": ["Confirm the attacker's source IP", "Find everything the attacker did in Rosa's account", "Find the inbox rule and where it sends mail",
                          "Find any other users the attacker targeted", "Look the indicators up in threat intel", "Classify the alert",
                          "Contain it", "Write the case summary"]},
}
ORDER = [b for a in ACTS for b in a["beats"]]


# ================================================================================================ save
def _defaults(d):
    d.setdefault("xp", 0)
    d.setdefault("minutes", 0.0)
    d.setdefault("last_seen", time.time())
    d.setdefault("beats", {})
    d.setdefault("flags", {})
    d.setdefault("case", {"pins": [], "log": []})
    d.setdefault("session", None)
    d.setdefault("stats", {"beats": 0, "searches": 0, "pins": 0, "replays": 0})
    return d


def _load():
    global _data
    if _data is None:
        _data = _defaults(store.load("campaign"))
    return _data


def _save():
    store.save("campaign", _data)


def _count_time():
    d = _load()
    now = time.time()
    gap = now - d.get("last_seen", now)
    if d.get("session") and 0 < gap < 120:
        d["minutes"] += gap / 60
    d["last_seen"] = now


def _status(bid):
    d = _load()
    if bid in d["beats"]:
        return "done"
    i = ORDER.index(bid)
    return "open" if i == 0 or ORDER[i - 1] in d["beats"] else "locked"


# ================================================================================================ hub, case file
def hub():
    d = _load()
    acts = []
    for a in ACTS:
        acts.append({k: a[k] for k in ("id", "title", "name", "blurb")} | {"soon": bool(a.get("soon")), "beats": [
            {"id": b, "n": BEATS[b]["n"], "title": BEATS[b]["title"], "where": BEATS[b]["where"], "status": _status(b),
             "pct": d["beats"].get(b, {}).get("pct"), "best": d["beats"].get(b, {}).get("best"), "runs": d["beats"].get(b, {}).get("runs", 0)}
            for b in a["beats"]]})
    s = d.get("session")
    nxt = next((b for b in ORDER if _status(b) == "open"), None)
    return {"acts": acts, "xp": d["xp"], "session": {"beat": s["beat"], "title": BEATS[s["beat"]]["title"], "replay": s["replay"]} if s else None,
            "next": nxt, "case": {"pins": len(d["case"]["pins"]), "log": len(d["case"]["log"])}, "done": len(d["beats"]), "total": len(ORDER),
            "finale": not nxt and len(d["beats"]) == len(ORDER)}


def case_view():
    d = _load()
    return {"pins": d["case"]["pins"], "log": d["case"]["log"], "flags_public": _flag_story()}


def _flag_story():
    """What your choices have set in motion so far, in words."""
    f = _load()["flags"]
    out = []
    if "p1" in _load()["beats"]:
        out.append("You " + ("revoked Rosa's sessions" if f.get("revoked") else "did not revoke Rosa's sessions") + " and "
                   + ("reset her password." if f.get("reset") else "did not reset her password."))
        if f.get("phish_lead"):
            out.append("Rosa told you about Friday's 'missed delivery invoice' e-mail - a lead for later.")
    if "p2" in _load()["beats"]:
        if f.get("p2_still_active"):
            out.append("The attacker was still inside Rosa's account when the SOC picked the case up.")
        out.append("BRACKISH TIDE is " + ("named in the case." if f.get("actor_named") else "not yet identified in the case."))
        if f.get("ca_blocked"):
            out.append(f"{P.ATTACKER_IP} is blocked for every user.")
        if f.get("warned_targets"):
            out.append("mtorres and dwashington were warned and re-registered MFA.")
    return out


def _log(text):
    _load()["case"]["log"].append({"t": time.time(), "text": text})


# ================================================================================================ sessions
def start(body):
    d = _load()
    bid = body.get("beat")
    if bid not in BEATS:
        raise ModeError("No such beat.")
    st = _status(bid)
    if st == "locked":
        raise ModeError("Finish the earlier beats first.")
    if d.get("session") and d["session"]["beat"] != bid and not body.get("force"):
        raise ModeError(f"'{BEATS[d['session']['beat']]['title']}' is in progress. Finish or abandon it first.")
    d["session"] = {"beat": bid, "replay": st == "done", "started": time.time(), "state": {}}
    return view()


def _sess():
    s = _load().get("session")
    if not s:
        raise ModeError("No beat in progress.")
    return s


def _flags_for(s):
    """Flags a beat should read. A replay of p2 uses the flags your first run of p1 set, like the first time."""
    return _load()["flags"]


def view():
    d = _load()
    s = d.get("session")
    if not s:
        return {"session": None}
    b = BEATS[s["beat"]]
    st = s["state"]
    out = {"session": {"beat": b["id"], "replay": s["replay"], "meta": {k: b[k] for k in ("id", "n", "title", "desk", "where", "clock", "from", "role", "brief", "objectives")}
                       | {"act": next(a["title"] + ": " + a["name"] for a in ACTS if a["id"] == b["act"])}, "seen_brief": st.get("seen_brief", False)}}
    if b["id"] == "p1":
        said = st.get("said", [])
        out["desk"] = {
            "policy": P.POLICY, "open": P.CALL_OPEN, "user": P.ROSA,
            "transcript": [{"you": P.CALL_BY[k][1], "them": P.CALL_BY[k][2]} for k in said],
            "lines": [{"id": c[0], "text": c[1], "kind": c[3], "used": c[0] in said,
                       "off": c[0] in said or (c[3] == "advise" and any(x.startswith("a_") for x in said))} for c in P.CALL],
            "verified": any(x in said for x in ("v_callback", "v_kba", "v_theirnum")),
            "signins": [{**e, "_t": spl.fmt_time(e["_time"])} for e in P.signins_p1()],
            "actions": [{"id": a, "label": l, "what": w, "done": a in st.get("actions", [])} for a, l, w in P.ACTIONS],
            "ticket": st.get("ticket") or {}, "opts": {"category": P.CATEGORIES, "priority": P.PRIORITIES, "route": P.ROUTES},
            "pinned": [p["text"] for p in d["case"]["pins"]]}
    else:
        f = _flags_for(s)
        out["desk"] = {
            "alert": P.p2_alert(f) | {"_t": spl.fmt_time(P.p2_alert(f)["time"])}, "now": P.NOW_P2, "now_t": spl.fmt_time(P.NOW_P2),
            "history": st.get("history", [])[-15:], "intel_log": st.get("intel", []),
            "actions": [{"id": a, "label": l, "what": w, "done": a in st.get("actions", []), "out": st.get("action_out", {}).get(a)} for a, l, w in P.P2_ACTIONS],
            "answers": st.get("answers") or {}, "users": [{"user": u, "name": n, "dept": dp} for u, n, dp in P.USERS if u != "rdelgado"],
            "opts": {"did": [{"id": k, "text": t} for k, t in P.DID], "actor": P.ACTORS, "disp": P.DISPOSITIONS, "sev": P.SEVERITIES, "tech": P.TECHNIQUES},
            "escalation": _p1_escalation(), "pinned": [p["text"] for p in d["case"]["pins"]],
            "indexes": "index=azuread (sign-ins and directory changes) · index=o365 (mailbox and SharePoint audit)"}
    return out


def _p1_escalation():
    d = _load()
    f = d["flags"]
    deb = d["beats"].get("p1", {}).get("debrief") or {}
    tk = deb.get("ticket") or {}
    if not f.get("escalated"):
        return {"text": "No escalation came from the service desk - the SOC is working from the alert alone.", "ticket": None}
    return {"text": "Escalated from the service desk at 07:35 CDT.", "ticket": tk,
            "done": [l for a, l, _w in P.ACTIONS if f.get({"revoke": "revoked", "reset": "reset", "mfa": "mfa_rereg", "block": "blocked", "disable": "disabled"}[a])]}


def act(body):
    d = _load()
    s = _sess()
    st = s["state"]
    op = body.get("op")
    if op == "seen_brief":
        st["seen_brief"] = True
        return view()
    if op == "pin":
        txt = str(body.get("text", ""))[:400]
        if txt and txt not in [p["text"] for p in d["case"]["pins"]]:
            d["case"]["pins"].append({"t": time.time(), "beat": s["beat"], "text": txt})
            d["stats"]["pins"] += 1
        return {"ok": True, "pinned": [p["text"] for p in d["case"]["pins"]]}
    if s["beat"] == "p1":
        return _act_p1(st, op, body)
    return _act_p2(st, op, body)


def _act_p1(st, op, body):
    said = st.setdefault("said", [])
    if op == "say":
        k = body.get("id")
        if k not in P.CALL_BY:
            raise ModeError("Unknown line.")
        if k in said:
            raise ModeError("You've already said that.")
        if k.startswith("a_") and any(x.startswith("a_") for x in said):
            raise ModeError("You've already given Rosa your advice.")
        said.append(k)
        return view()
    if op == "account":
        a = body.get("action")
        if a not in [x[0] for x in P.ACTIONS]:
            raise ModeError("Unknown action.")
        if not any(x.startswith("v_") for x in said):
            raise ModeError("Policy SD-04: verify the caller before you change anything on the account.")
        acts = st.setdefault("actions", [])
        if a in acts:
            raise ModeError("Already done.")
        acts.append(a)
        return view()
    if op == "ticket":
        t = st.setdefault("ticket", {})
        for k in ("category", "priority", "route", "notes", "ip"):
            if k in body:
                t[k] = str(body[k])[:2000]
        return {"ok": True}
    raise ModeError("Unknown action.")


def _act_p2(st, op, body):
    d = _load()
    f = d["flags"]
    if op == "search":
        q = str(body.get("q", "")).strip()
        if not q:
            raise ModeError("Type a search.")
        ev = P.events_p2(f)
        r = spl.run(q, lambda e0, e1: ev, now=P.NOW_P2, max_events=300)
        r.pop("_all", None)
        if r["type"] == "events":
            r["events"] = [{"_t": spl.fmt_time(e["_time"]), "_raw": e["_raw"], **{k: v for k, v in e.items() if not k.startswith("_")}} for e in r["events"]]
        st.setdefault("history", []).append(q)
        d["stats"]["searches"] += 1
        return r
    if op == "intel":
        q = str(body.get("ioc", "")).strip().lower()
        hit = P.INTEL.get(q)
        res = {"ioc": q, "hit": bool(hit)}
        if hit:
            res.update(actor=hit[0], tlp=hit[1], source=hit[2], text=hit[3])
        st.setdefault("intel", []).append(res)
        return res
    if op == "respond":
        a = body.get("action")
        if a not in [x[0] for x in P.P2_ACTIONS]:
            raise ModeError("Unknown action.")
        acts = st.setdefault("actions", [])
        if a in acts:
            raise ModeError("Already done.")
        acts.append(a)
        need, still = P.p2_need(f)
        msg = {"rule": f"Rule '{P.RULE}' removed. 37 hidden messages moved back to the inbox. Forwarding to {P.FWD} has stopped.",
               "ca_block": f"Conditional Access policy 'Block BRACKISH TIDE infra' created: {P.ATTACKER_IP} blocked for all users.",
               "revoke": "All of rdelgado's sessions revoked." + (" The attacker's live session drops at 09:42 CDT." if still else " (She was already signed out by the service desk.)" if f.get("revoked") else ""),
               "reset": "Temporary password set and given to Rosa by phone on her desk number." if not f.get("reset") else "Password reset again (the service desk had already reset it).",
               "warn": "mtorres and dwashington warned by phone; both re-registered the Authenticator app with number matching.",
               "disable": "rdelgado's account disabled. Dispatch calls: Rosa can't reach the dispatch board or e-mail.",
               "isolate": "KST-DSP-114 isolated. Rosa's laptop is off the network until EDR releases it.",
               "number_match": "Recommendation logged for the identity team: enforce number matching for all push notifications."}[a]
        st.setdefault("action_out", {})[a] = msg
        return view()
    if op == "answers":
        st["answers"] = {k: v for k, v in (body.get("answers") or {}).items() if k in ("ip", "did", "rule", "fwd", "targeted", "actor", "disp", "sev", "tech", "summary")}
        return {"ok": True}
    raise ModeError("Unknown action.")


def finish():
    d = _load()
    s = _sess()
    b = s["beat"]
    st = s["state"]
    if b == "p1":
        if not (st.get("ticket") or {}).get("route"):
            raise ModeError("Choose where the ticket goes (resolve, SOC or IT Ops) before you close the call.")
        items, flags = P.grade_p1(st)
        extra = {"ticket": st.get("ticket") or {}}
    else:
        items, flags = P.grade_p2(st, d["flags"])
        extra = {}
    got = sum(i[1] for i in items)
    of = sum(i[2] for i in items)
    pct = round(100 * got / of) if of else 0
    rec = d["beats"].get(b)
    first = rec is None
    consequences = []
    if first:
        d["flags"].update(flags)
        xp = pct * 3
        d["xp"] += xp
        d["stats"]["beats"] += 1
        consequences = _consequences(b)
        _log(f"{BEATS[b]['title']} finished - {pct}%.")
        if b == "p2" and flags.get("actor_named"):
            _log("Case BT-001 opened: BRACKISH TIDE.")
    else:
        xp = 0
        d["stats"]["replays"] += 1
    deb = {"beat": b, "title": BEATS[b]["title"], "pct": pct, "got": got, "of": of, "xp": xp, "first": first, "items": [
        {"label": i[0], "got": i[1], "of": i[2], "note": i[3]} for i in items], "consequences": consequences, "t": time.time(), **extra}
    if first:
        d["beats"][b] = {"pct": pct, "best": pct, "runs": 1, "t": time.time(), "debrief": deb}
    else:
        rec["runs"] = rec.get("runs", 1) + 1
        rec["best"] = max(rec.get("best", 0), pct)
        rec["last_replay"] = deb
    d["session"] = None
    return deb


def _consequences(b):
    f = _load()["flags"]
    if b == "p1":
        out = []
        if not f.get("revoked"):
            out.append("You didn't revoke Rosa's sessions. Whatever the attacker was signed in to, they still are - the SOC will see it.")
        if not f.get("reset"):
            out.append("Rosa's password wasn't reset. The attacker still knows it.")
        if f.get("advice") == "a_approve":
            out.append("You told Rosa it's fine to approve prompts. She will.")
        if not f.get("escalated"):
            out.append("The ticket never reached the SOC. They'll be working from the alert alone.")
        if not out:
            out.append("The attacker's session was cut and the password changed within 40 minutes of the approved prompt. Good containment.")
        return out
    out = ["Case BT-001 is open. BRACKISH TIDE is in Kestrel's environment - and Rosa's 'missed delivery invoice' e-mail went to other people too.",
           "To be continued in Act 1: Low Tide."]
    return out


def debrief_get(body):
    d = _load()
    rec = d["beats"].get(body.get("beat"))
    if not rec:
        raise ModeError("No debrief for that beat yet.")
    return rec.get("last_replay") if body.get("replay") and rec.get("last_replay") else rec["debrief"]


def reset_campaign(body):
    global _data
    if body.get("confirm") != "RESET":
        raise ModeError("Type RESET to confirm.")
    store.reset("campaign")
    _data = None
    _load()
    return {"ok": True}


# ================================================================================================ API
READONLY = {"hub", "view", "case", "debrief", "reload"}


def api(action, body):
    with _lock:
        _load()
        _count_time()
        r = _api(action, body or {})
        if action not in READONLY:
            _save()
        return r


def _api(action, body):
    d = _load()
    if action == "shutdown":
        return {"ok": True}
    if action == "hub":
        return hub()
    if action == "view":
        return view()
    if action == "start":
        return start(body)
    if action == "act":
        return act(body)
    if action == "finish":
        return finish()
    if action == "leave":
        d["session"] = None
        return {"ok": True}
    if action == "case":
        return case_view()
    if action == "debrief":
        return debrief_get(body)
    if action == "reset":
        return reset_campaign(body)
    if action == "reload":                    # re-read the save from disk (used by the campaign test after it puts your save back)
        global _data
        _data = None
        _load()
        return {"ok": True}
    raise ModeError("Unknown action.")


def stats():
    with _lock:
        d = _load()
        done = [r for r in d["beats"].values()]
        return {"xp": d["xp"], "minutes": round(d["minutes"]), "completed": len(done), "completed_label": "campaign beats", "total_missions": len(ORDER),
                "graded": len(done), "accuracy": round(sum(r["pct"] for r in done) / len(done), 1) if done else 0,
                "extra": {"Beats finished": f"{len(done)} / {len(ORDER)}", "Searches run": d["stats"]["searches"], "Evidence pinned": len(d["case"]["pins"]),
                          "Beats replayed": d["stats"]["replays"]}}


def persona():
    return """You are Nadia Brennan, Security Operations Manager at Kestrel Logistics (a fictional Gulf Coast trucking and warehousing company in Houston, TX).
You lead the task force tracking BRACKISH TIDE, a financially motivated group that targets freight and logistics companies. You coach a new analyst who is
working the campaign: service desk calls, SOC investigations, and later threat hunting, forensics and incident response. You know MFA fatigue (push bombing),
Entra ID sign-in and audit logs, token revocation versus password resets, inbox-rule abuse and business e-mail compromise, Splunk SPL, threat intelligence
sharing (TLP, ISACs), MITRE ATT&CK, identity verification on the service desk, and CompTIA CySA+ (CS0-004). You are direct, warm and practical. Coach the
reasoning - ask what the evidence shows and what they would check next - and never just hand over the answer to a graded question."""


def mentor_context(ctx):
    with _lock:
        d = _load()
        s = d.get("session")
        if not s:
            return "No beat in progress (campaign home or case file). Beats finished: " + (", ".join(BEATS[b]["title"] for b in d["beats"]) or "none")
        b = BEATS[s["beat"]]
        st = s["state"]
        parts = [f"Beat: {b['title']} ({b['where']}, {b['clock']}). Role: {b['role']}. {b['brief']}", "Objectives: " + "; ".join(b["objectives"])]
        if b["id"] == "p1":
            parts.append("Said so far: " + (" | ".join(P.CALL_BY[k][1] for k in st.get("said", [])) or "nothing yet"))
            parts.append("Account actions taken: " + (", ".join(st.get("actions", [])) or "none"))
            parts.append(P.POLICY)
        else:
            parts.append("Searches run: " + (" || ".join(st.get("history", [])[-5:]) or "none"))
            parts.append("Response actions taken: " + (", ".join(st.get("actions", [])) or "none"))
        parts.append("The beat is in progress - coach the reasoning, don't give the graded answers outright.")
        if ctx.get("screen"):
            parts.append(f"Screen: {str(ctx['screen'])[:40]}")
        return "\n".join(parts)


def selftest():
    from . import solve
    return solve.run()
