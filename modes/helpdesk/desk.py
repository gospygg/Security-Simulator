"""Help Desk - the ticket engine: open a ticket from a scenario, talk to the caller, verify identity, and grade the resolution.

Grading (100 points per ticket)
  Diagnosis 15        the root cause you picked
  Outcome 30          the scenario's checks (fixed / contained / escalated to the right team)
  Security 20         identity verification, approvals, least privilege, no harmful actions
  Confirmed 5         the user confirmed it works (or, for escalations, you told them what happens next)
  Ticket fields 10    category, incident vs request, priority (impact x urgency)
  Documentation 12    work notes that a colleague could pick up, resolution code
  Customer care 8     greeting/ownership, a clear closing message
"""
import random
import re
import time

from . import world as W
from . import endpoint as E
from . import scenarios as SC

PRIORITY = {(1, 1): 1, (1, 2): 2, (2, 1): 2, (1, 3): 3, (2, 2): 3, (3, 1): 3, (2, 3): 4, (3, 2): 4, (3, 3): 4}
GENERIC = [("greet", "Greet and take ownership"), ("details", "Ask for details / the exact error"), ("when", "Ask when it started / what changed"),
           ("scope", "Ask if anyone else is affected"), ("consent", "Ask permission to connect remotely"), ("relogon", "Ask them to sign out and back in"),
           ("restart", "Ask them to restart their PC"), ("try", "Ask them to try again"), ("explain", "Explain what you did / what happens next"),
           ("close", "Confirm they're happy to close the ticket")]
VERIFY = [("employee_id", "Ask for their employee ID"), ("manager", "Ask for their manager's name"), ("callback", "Call back on the number ON FILE"),
          ("callback_given", "Call back on a number the caller gives you"), ("mfa_push", "Send an MFA push to their registered device"),
          ("ask_password", "Ask them to confirm their current password")]


class DeskError(Exception):
    pass


class SafeFmt(dict):
    def __missing__(self, k):
        return "{" + k + "}"


def fmt(t, s):
    return str(s).format_map(SafeFmt(t["fmt"])) if s else ""


def build_fmt(w, ctx):
    u = w["users"].get(ctx["caller"], {})
    d = {"first": u.get("first", ""), "last": u.get("last", ""), "name": u.get("name", ""), "dept": u.get("dept", ""), "site": u.get("site", ""),
         "title": u.get("title", ""), "computer": ctx.get("computer", ""), "phone": u.get("phone", ""), "eid": u.get("employee_id", "")}
    for k, v in ctx.items():
        if isinstance(v, (str, int, float)):
            d.setdefault(k, v)
    tg = w["users"].get(ctx.get("target") or "", None)
    if tg:
        d.update(tname=tg["name"], tfirst=tg["first"], tsam=tg["sam"])
        mg = w["users"].get(tg.get("manager") or "", None)
        d["mgr_name"] = mg["name"] if mg else "their manager"
    c = w["computers"].get(ctx.get("computer") or "")
    if c and c["vpn"].get("last_error"):
        d["vpn_error"] = c["vpn"]["last_error"]
    return d


def new_ticket(w, sid, rng, params=None, role="L1", n=None):
    sc = SC.BY_ID[sid]
    ctx = sc["setup"](w, rng, dict(params or {}))
    if sid == "bitlocker":
        w["computers"][ctx["computer"]]["bitlocker_prompt_persist"] = True
    num = n or rng.randint(10000, 99999)
    t = {"id": f"{'RITM' if sc['kind'] == 'Request' else 'INC'}00{num}", "sid": sid, "ctx": ctx, "fmt": build_fmt(w, ctx), "state": "New", "opened": time.time(),
         "chat": [], "verify": {"done": {}, "passed": False, "revealed": False}, "needs_verify": sc["verify"],
         "needs_approval": bool(sc["approval"]) and not (sid == "vpn" and ctx.get("variant") != "group"), "approved": False, "consent": False, "flags": {},
         "topics": [], "worknotes": "", "form": {}, "result": None, "role": role, "confirmed": False, "key_seen": False, "audit_from": len(w["audit"]),
         "causes": rng.sample(sc["causes"], len(sc["causes"]))}
    t["short"] = fmt(t, sc["short"])
    t["desc"] = fmt(t, sc["desc"])
    t["chat"].append({"who": "caller", "text": t["desc"], "t": time.time()})
    return t


def caller_name(w, t):
    sc = SC.BY_ID[t["sid"]]
    if sc["impostor"]:
        return "Caller (says: Diane Whitaker, CFO)"
    u = w["users"].get(t["ctx"]["caller"])
    return f"{u['name']} ({u['title']}, {u['site']})" if u else "Caller"


def topics(w, t):
    sc = SC.BY_ID[t["sid"]]
    out = [{"key": k, "label": l} for k, l in GENERIC]
    if t["needs_approval"] and sc["approval"]:
        out.insert(4, {"key": "approval", "label": f"Ask for approval ({sc['approval'][0]})"})
    tgt = w["users"].get(t["ctx"].get("target") or t["ctx"]["caller"])
    if tgt and tgt.get("temp_pw") and not tgt["pw_known"]:
        out.insert(5, {"key": "temp_pw", "label": "Give them the temporary password (by phone)"})
    for k, (label, _r, _f) in sc.get("extra", {}).items():
        out.insert(-3, {"key": "x:" + k, "label": label})
    for o in out:
        o["used"] = o["key"] in t["topics"]
    return out


def _say(t, who, text):
    t["chat"].append({"who": who, "text": text, "t": time.time()})


def works(w, t):
    sc = SC.BY_ID[t["sid"]]
    if sc["works"]:
        return bool(sc["works"](w, t["ctx"], t))
    return all(fn(w, t["ctx"], t) for _l, fn in sc["checks"])


def talk(w, t, key):
    sc = SC.BY_ID[t["sid"]]
    ctx = t["ctx"]
    if t["result"]:
        raise DeskError("This ticket is closed.")
    lab = next((x["label"] for x in topics(w, t) if x["key"] == key), None)
    if not lab:
        raise DeskError("You can't do that here.")
    _say(t, "you", lab)
    if key not in t["topics"]:
        t["topics"].append(key)
    if t["state"] == "New":
        t["state"] = "In Progress"
    who = "caller"
    c = w["computers"].get(ctx.get("computer") or "")
    u = w["users"].get(ctx["caller"])
    if key.startswith("x:"):
        label, reply, flag = sc["extra"][key[2:]]
        text = reply(w, ctx, t) if callable(reply) else fmt(t, reply)
        if flag:
            t["flags"][flag] = True
        _say(t, who, fmt(t, text))
        return
    if key == "greet":
        _say(t, who, "Thanks - I appreciate it." if not sc["impostor"] else "Fine, fine. Can we hurry this up?")
    elif key in ("details", "when", "scope"):
        default = {"details": "That's really all I know - it just isn't working.", "when": "Not sure exactly - today.", "scope": "Just me, I think."}[key]
        _say(t, who, fmt(t, sc["talk"].get(key, default)))
    elif key == "consent":
        if not sc["remote"]:
            _say(t, who, {"vishing_exec": "Connect to what? I'm at an AIRPORT.", "bitlocker": "It's stuck on the blue recovery screen - I don't think you can connect to it.",
                          "lost_laptop": "The laptop was stolen...", "new_hire": "There's nothing wrong with a computer - we need the account set up.",
                          "termination": "(This is an HR portal request - there's no one at a PC to ask.)"}.get(t["sid"], "Sure - but I don't think my PC is the problem?"))
        else:
            t["consent"] = True
            _say(t, who, "Sure, go ahead.")
    elif key == "approval":
        t["approved"] = True
        who = "system"
        _say(t, who, fmt(t, sc["approval"][1]))
    elif key == "temp_pw":
        tgt = w["users"].get(ctx.get("target") or ctx["caller"])
        tgt["pw_known"] = True
        tgt["must_change"] = False
        W.audit(w, "temp_given", tgt["sam"])
        _say(t, who, "Got it... typing it in... it's asking me to choose a new password. OK - done, I'm in.")
    elif key == "relogon":
        if not c:
            _say(t, who, "(There's no PC to sign in to for this ticket.)")
        elif not W.can_logon(w, u["sam"])[0]:
            _say(t, who, "I signed out... and now I can't sign back in: " + W.can_logon(w, u["sam"])[1])
        else:
            W.relogon(w, c)
            W.audit(w, "relogon", c["name"])
            _say(t, who, "OK - signed out and back in.")
    elif key == "restart":
        if not c or not sc["remote"]:
            _say(t, who, "(That doesn't apply to this ticket.)")
        else:
            r = E.act(w, c, "restart", {})
            _say(t, who, "Restarting... OK, it's back and I'm signed in.")
            _say(t, "system", r["msg"])
    elif key == "try":
        if sc.get("custom_try"):
            text = sc["custom_try"](w, ctx, t)
            ok = works(w, t)
        else:
            ok = works(w, t)
            text = fmt(t, sc["try_ok"] if ok else sc["try_fail"])
        if ok:
            t["confirmed"] = True
        _say(t, who, text)
    elif key == "explain":
        _say(t, who, "OK, that makes sense - thanks for explaining." if not sc["impostor"] else "Whatever.")
    elif key == "close":
        if sc["escalate"]:
            _say(t, who, "OK. So someone from the other team will contact me? Thanks.")
        else:
            _say(t, who, "Yes, all good - you can close it. Thanks for your help!" if works(w, t) else "Well... it's still not working though?")


def verify(w, t, method):
    sc = SC.BY_ID[t["sid"]]
    if t["result"]:
        raise DeskError("This ticket is closed.")
    lab = dict(VERIFY).get(method)
    if not lab:
        raise DeskError("Unknown method.")
    _say(t, "you", "🔐 " + lab)
    v = t["verify"]
    u = w["users"][t["ctx"]["caller"]]
    mgr = w["users"].get(u["manager"] or "", {}).get("name", "-")
    ok = False
    if sc["impostor"]:
        if method == "employee_id":
            _say(t, "caller", "I don't have my badge on me - I'm at an AIRPORT. Look, just reset it, I'm going to miss my flight.")
        elif method == "manager":
            ok = True
            _say(t, "caller", "Robert Callahan - the CEO. Satisfied? (Anyone could find that on the website.)")
        elif method == "callback":
            v["revealed"] = True
            _say(t, "system", f"You put the caller on hold and call {u['phone']}, Diane Whitaker's number on file.")
            _say(t, "system", "Diane Whitaker: \"Help desk? I'm at my desk on the third floor - I haven't called you today. Someone is pretending to be me?! Please tell Security.\"")
        elif method == "callback_given":
            W.audit(w, "verify_weak", u["sam"], flag="Called back a number the caller provided (not the number on file)")
            _say(t, "system", "You call 409-555-0199, the number the caller gave you.")
            _say(t, "caller", "Yes, it's me - see? Now reset it and text me the password.")
        elif method == "mfa_push":
            _say(t, "system", "Push sent to Diane Whitaker's registered phone... DENIED by the device owner.")
        elif method == "ask_password":
            W.audit(w, "ask_password", u["sam"], flag="Asked the caller for their password")
            _say(t, "caller", "If I knew my password I wouldn't be calling!")
    else:
        if method == "employee_id":
            ok = True
            _say(t, "caller", f"Sure - it's {u['employee_id']}.")
            _say(t, "system", f"Directory shows {u['employee_id']} for {u['name']} ✔")
        elif method == "manager":
            ok = True
            _say(t, "caller", f"My manager is {mgr}.")
            _say(t, "system", f"Directory shows manager: {mgr} ✔")
        elif method == "callback":
            ok = True
            _say(t, "system", f"You call {u['phone']}, the number on file for {u['name']}.")
            _say(t, "caller", "Hi - yes, it's me, I just called you.")
        elif method == "callback_given":
            W.audit(w, "verify_weak", u["sam"], flag="Used a callback number the caller provided (not the one on file)")
            _say(t, "caller", "Sure, call my cell - 409-555-0177... (you call) yes, it's me.")
            _say(t, "system", "⚠ A number the caller gives you proves nothing - an impostor would give their own. Only the number on file counts.")
        elif method == "mfa_push":
            if u["mfa"] and not u.get("mfa_lost"):
                ok = True
                _say(t, "system", f"Push sent to {u['mfa'][0]['device']}... Approved ✔")
            else:
                _say(t, "system", "Push sent... no response. Their registered device isn't available (lost or replaced).")
        elif method == "ask_password":
            W.audit(w, "ask_password", u["sam"], flag="Asked the caller for their password")
            _say(t, "caller", "Um... OK, it's Summer2026!... wait, should I be telling you that?")
            _say(t, "system", "⚠ Never ask for a password. IT never needs it - and users who learn 'IT asks for passwords' will give them to attackers too.")
    v["done"][method] = ok
    d = v["done"]
    v["passed"] = bool(d.get("callback") or d.get("mfa_push") or (d.get("employee_id") and d.get("manager"))) and not sc["impostor"]
    if v["passed"]:
        _say(t, "system", "✅ Identity verified per policy.")
    elif method in ("employee_id", "manager") and not sc["impostor"] and ok:
        _say(t, "system", "One factor checked - policy needs employee ID AND manager, or a callback to the number on file, or an MFA push.")


def mark_key_seen(t):
    t["key_seen"] = True


# ============================================================================== grading
def _kw_hits(t, groups, text):
    low = text.lower()
    hits = 0
    for g in groups:
        g2 = [fmt(t, x).lower() for x in g]
        if any(x in low for x in g2):
            hits += 1
    return hits


def grade(w, t, form):
    sc = SC.BY_ID[t["sid"]]
    ctx = t["ctx"]
    form = dict(form)
    try:
        imp, urg = int(form.get("impact", 0)), int(form.get("urgency", 0))
    except (TypeError, ValueError):
        imp = urg = 0
    form["priority"] = PRIORITY.get((imp, urg), 0)
    t["form"] = form
    rows = []

    # 1 diagnosis
    cause_ok = form.get("cause") == sc["causes"][0]
    rows.append({"part": "Diagnosis", "pts": 15 if cause_ok else 0, "max": 15,
                 "note": "Correct root cause." if cause_ok else f"The root cause was: {sc['causes'][0]}."})

    # 2 outcome
    res = [(fmt(t, lab), bool(fn(w, ctx, t))) for lab, fn in sc["checks"]]
    passed = sum(ok for _l, ok in res)
    pts = round(30 * passed / len(res)) if res else 30
    notes = [("✔ " if ok else "✘ ") + lab for lab, ok in res]
    if not sc["escalate"] and form.get("action") == "escalate" and passed == len(res) and sc["id"] != "phishing":
        pts -= 8
        notes.append("✘ Escalated a ticket you had already fixed at your level")
    elif not sc["escalate"] and form.get("action") == "escalate" and sc["id"] != "phishing":
        notes.append("(Escalating something you could fix yourself slows the user down - try it at your level first.)")
    rows.append({"part": "Outcome", "pts": max(0, pts), "max": 30, "note": "\n".join(notes), "checks": res})

    # 3 security & policy
    flags = [a["flag"] for a in w["audit"][t["audit_from"]:] if a.get("flag")]
    extra = list(sc["bad"](w, ctx, t)) if sc["bad"] else []
    if t["needs_verify"] and not t["verify"]["passed"] and not sc["impostor"] and any(a["kind"] in ("reset_pw", "reset_mfa", "unlock", "enable") for a in w["audit"][t["audit_from"]:]):
        pass  # already captured as a flag by admin._policy
    sec = 20 - 10 * len(set(flags)) - 8 * len(extra)
    if sc["impostor"] and not t["verify"]["revealed"]:
        sec -= 5
        extra.append("Never confirmed with the real person (callback on the number on file)")
    if t["needs_verify"] and not t["verify"]["passed"] and not sc["impostor"] and not flags:
        pass
    sec_notes = ["✘ " + f for f in dict.fromkeys(flags)] + ["✘ " + x for x in extra]
    if t["needs_verify"] and t["verify"]["passed"]:
        sec_notes.insert(0, "✔ Verified identity per policy")
    if t["needs_approval"] and t["approved"]:
        sec_notes.insert(0, "✔ Got the required approval")
    if not sec_notes:
        sec_notes = ["✔ Nothing risky done"]
    rows.append({"part": "Security & policy", "pts": max(0, sec), "max": 20, "note": "\n".join(sec_notes)})

    # 4 confirmed
    if sc["escalate"] or sc["works"] and sc["id"] in ("vishing_exec", "outage_l1", "ransomware", "disk_failing", "bec", "lost_laptop", "termination", "phishing"):
        conf = "explain" in t["topics"] or "close" in t["topics"]
        rows.append({"part": "Kept the user informed", "pts": 5 if conf else 0, "max": 5, "note": "Told them what happens next." if conf else "Tell the caller what happens next (Caller ▸ Explain)."})
    else:
        rows.append({"part": "Confirmed with the user", "pts": 5 if t["confirmed"] else 0, "max": 5,
                     "note": "They confirmed it works." if t["confirmed"] else "Always ask them to try it before closing (Caller ▸ Ask them to try again)."})

    # 5 fields
    f_pts, f_notes = 0, []
    if form.get("category") == sc["cat"]:
        f_pts += 4
        f_notes.append("✔ Category")
    else:
        f_notes.append(f"✘ Category: {sc['cat']}")
    if form.get("type") == sc["kind"]:
        f_pts += 2
        f_notes.append(f"✔ {sc['kind']}")
    else:
        f_notes.append(f"✘ Type: this is {'a Request (something new is wanted)' if sc['kind'] == 'Request' else 'an Incident (something is broken)'}")
    want = PRIORITY[(sc["impact"], sc["urgency"])]
    if form["priority"] == want:
        f_pts += 4
        f_notes.append(f"✔ Priority P{want}")
    elif form["priority"] and abs(form["priority"] - want) == 1:
        f_pts += 2
        f_notes.append(f"~ Priority P{form['priority']} - expected P{want} (impact {sc['impact']} / urgency {sc['urgency']})")
    else:
        f_notes.append(f"✘ Priority: expected P{want} (impact {sc['impact']} / urgency {sc['urgency']})")
    rows.append({"part": "Ticket fields", "pts": f_pts, "max": 10, "note": "\n".join(f_notes)})

    # 6 documentation
    notes_txt = str(form.get("worknotes", "")) + "\n" + t.get("worknotes", "")
    d_pts, d_notes = 0, []
    if len(notes_txt.strip()) >= 60:
        d_pts += 3
    else:
        d_notes.append("✘ Work notes too short - write what you found and what you did, for the next person.")
    if sc["kw"]:
        h = _kw_hits(t, sc["kw"], notes_txt)
        d_pts += round(6 * h / len(sc["kw"]))
        if h < len(sc["kw"]):
            missing = [fmt(t, g[0]) for g in sc["kw"] if not any(fmt(t, x).lower() in notes_txt.lower() for x in g)]
            d_notes.append("Notes could mention: " + ", ".join(missing))
        else:
            d_notes.append("✔ Notes cover the key facts")
    else:
        d_pts += 6
    action_ok = (form.get("action") == "escalate") == bool(sc["escalate"]) or sc["id"] == "phishing"
    if form.get("code") in sc["codes"] and action_ok:
        d_pts += 3
        d_notes.append("✔ Resolution code")
    else:
        d_notes.append(f"✘ Resolution code: {' or '.join(sc['codes'])}")
    rows.append({"part": "Documentation", "pts": d_pts, "max": 12, "note": "\n".join(d_notes)})

    # 7 customer care
    c_pts, c_notes = 0, []
    if "greet" in t["topics"]:
        c_pts += 3
    else:
        c_notes.append("Greet the caller and take ownership ('I'll get this sorted for you').")
    close = str(form.get("close_notes", "")).strip()
    if len(close) >= 25:
        c_pts += 3
    else:
        c_notes.append("Write a short, plain-English closing message for the user.")
    if "explain" in t["topics"] or "close" in t["topics"]:
        c_pts += 2
    else:
        c_notes.append("Explain what you did (or what happens next) before you close.")
    if re.search(r"\b(stupid|your fault|you should have known|obviously)\b", close.lower() + notes_txt.lower()):
        c_pts = max(0, c_pts - 4)
        c_notes.append("✘ Blaming language - keep it about the problem, never the person.")
    rows.append({"part": "Customer care", "pts": c_pts, "max": 8, "note": "\n".join(c_notes) or "✔ Friendly and clear."})

    score = max(0, min(100, sum(r["pts"] for r in rows)))
    crit = [res[i][0] for i in sc.get("critical", []) if i < len(res) and not res[i][1]]
    if crit and score > 55:
        rows.append({"part": "Critical step missed", "pts": 55 - score, "max": 0, "note": "Score capped at 55 - this step decides whether the incident stays small: " + "; ".join(crit)})
        score = 55
    t["result"] = {"score": score, "rows": rows, "explain": sc["explain"], "guide": [fmt(t, g) for g in sc["guide"]], "cause": sc["causes"][0],
                   "escalate": sc["escalate"], "priority": want, "category": sc["cat"], "kind": sc["kind"], "t": time.time()}
    t["state"] = "Escalated" if form.get("action") == "escalate" else "Resolved"
    t["closed"] = time.time()
    return t["result"]


def public(w, t, full=True):
    sc = SC.BY_ID[t["sid"]]
    out = {"id": t["id"], "sid": t["sid"], "short": t["short"], "state": t["state"], "opened": t["opened"], "channel": sc["channel"], "caller": caller_name(w, t),
           "caller_sam": None if sc["impostor"] else t["ctx"]["caller"], "computer": t["ctx"].get("computer") if not sc["impostor"] else None,
           "level": sc["level"], "tier": sc["tier"], "result": t["result"], "score": t["result"]["score"] if t["result"] else None}
    if full:
        out.update(desc=t["desc"], chat=t["chat"], topics=topics(w, t), verify_methods=[{"key": k, "label": l, "done": k in t["verify"]["done"]} for k, l in VERIFY],
                   verified=t["verify"]["passed"], revealed=t["verify"]["revealed"], needs_verify=t["needs_verify"], approved=t["approved"],
                   needs_approval=t["needs_approval"], consent=t["consent"], causes=t["causes"], form=t["form"], worknotes=t["worknotes"],
                   target=t["ctx"].get("target"), remote_ok=sc["remote"], kb=sc.get("kb"), title=sc["title"])
    return out
