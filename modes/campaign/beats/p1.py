"""Prologue, beat 1 - Too Many Prompts (service desk). Data and marking live in ../prologue.py."""
from .. import prologue as P
from ..util import fmt, F_select, F_text, F_area
from . import hd

META = {"id": "p1", "n": 1, "title": "Too Many Prompts", "desk": "helpdesk", "where": "Service Desk", "clock": "Mon 5 Oct · 07:20 CDT",
        "from": "Service desk queue", "role": "Service desk analyst (Level 1)",
        "brief": "It's your Monday shift on Kestrel's service desk. The phone rings: Rosa Delgado from Dispatch, and she sounds worried.",
        "objectives": ["Verify who you're talking to - follow policy SD-04", "Find out what happened", "Check Rosa's sign-in log",
                       "Secure the account without stopping Rosa working", "Tell Rosa what to do next time",
                       "Log the ticket: category, priority, routing and notes"]}
TICKET = [F_select("category", "Category", P.CATEGORIES), F_select("priority", "Priority", P.PRIORITIES), F_select("route", "Assignment", P.ROUTES),
          F_text("ip", "Suspicious source IP", "from the sign-in log"), F_area("notes", "Work notes", "What happened, what you found, what you did.", 8)]
CALLS = P.CALL


def view(st, F, d):
    said = st.get("said", [])
    u = P.ROSA
    verified = any(x in said for x in ("v_callback", "v_kba", "v_theirnum"))
    acts = st.get("actions", [])
    return hd.call_view(st, CALLS, P.CALL_OPEN, {"name": u["name"], "sub": f"{u['title']} · inbound call"}) | {
        "groups": [["verify", "Verify"], ["ask", "Ask"], ["advise", "Advise"]], "verified": verified,
        "tabs": [
            {"id": "dir", "label": "👤 Directory", "kind": "dir", "card": {"name": u["name"], "sub": f"{u['title']} · {u['dept']}", "rows": [
                ["Username", u["user"]], ["E-mail", u["email"]], ["Phone (on file)", u["phone"]], ["Office", u["office"]], ["Manager", u["manager"]],
                ["MFA methods", u["mfa"]], ["Account", u["status"] + (" → Disabled" if "disable" in acts else "")], ["Password last set", u["last_pw"]]]},
             "actions": [{"id": a, "label": l, "what": w, "done": a in acts} for a, l, w in P.ACTIONS], "target": u["user"],
             "locked": not verified, "lock_msg": "Verify the caller first (policy SD-04)."},
            {"id": "log", "label": "🔐 Sign-in log", "kind": "log", "title": f"Sign-in log - {u['user']}",
             "note": "Entra ID · times in UTC (Houston is UTC-5, so 11:52 UTC = 06:52 CDT)",
             "cols": ["Time (UTC, month-day)", "Application", "IP address", "Location", "Result", "Detail"],
             "rows": [{"cells": [fmt(e["_time"])[5:], e["app"].replace("Office 365 ", ""), e["src_ip"], e["location"], e["result"], e["detail"]],
                       "bad": e["result"] == "Failure", "pin": f"{fmt(e['_time'])} UTC {e['user']} {e['app']} {e['src_ip']} {e['location']} {e['result']}: {e['detail']}"}
                      for e in P.signins_p1()]},
            {"id": "pol", "label": "📘 Policy", "kind": "text", "title": "Identity verification - policy SD-04", "text": P.POLICY}],
        "ticket": {"title": "🎫 Ticket INC-0048213", "sub": "Caller: Rosa Delgado (rdelgado) · opened 07:20 CDT", "fields": TICKET,
                   "values": st.get("ticket") or {}, "submit": "Close the call and submit the ticket", "need": "route"}}


def act(st, op, body, F, d):
    if op == "say":
        hd.say(st, CALLS, body)
        return None
    if op == "account":
        verified = any(x in st.get("said", []) for x in ("v_callback", "v_kba", "v_theirnum"))
        hd.account(st, P.ACTIONS, body, verified, "Policy SD-04: verify the caller before you change anything on the account.")
        return None
    if op == "ticket":
        return hd.ticket(st, body, {f["id"] for f in TICKET})
    raise ValueError("Unknown action.")


def ready(st, F):
    if not (st.get("ticket") or {}).get("route"):
        return "Choose where the ticket goes (resolve, SOC or IT Ops) before you close the call."


def grade(st, F):
    return P.grade_p1(st)


def debrief_extra(st, F):
    return {"ticket": st.get("ticket") or {}}


def consequences(F):
    out = []
    if not F.get("revoked"):
        out.append("You didn't revoke Rosa's sessions. Whatever the attacker was signed in to, they still are - the SOC will see it.")
    if not F.get("reset"):
        out.append("Rosa's password wasn't reset. The attacker still knows it.")
    if F.get("advice") == "a_approve":
        out.append("You told Rosa it's fine to approve prompts. She will.")
    if not F.get("escalated"):
        out.append("The ticket never reached the SOC. They'll be working from the alert alone.")
    return out or ["The attacker's session was cut and the password changed within 40 minutes of the approved prompt. Good containment."]


def story(F):
    out = ["You " + ("revoked Rosa's sessions" if F.get("revoked") else "did not revoke Rosa's sessions") + " and "
           + ("reset her password." if F.get("reset") else "did not reset her password.")]
    if F.get("phish_lead"):
        out.append("Rosa told you about Friday's 'missed delivery invoice' e-mail - a lead for later.")
    return out


def mentor(st, F):
    by = {c[0]: c for c in CALLS}
    return ("Said so far: " + (" | ".join(by[k][1] for k in st.get("said", [])) or "nothing yet") + "\nAccount actions: "
            + (", ".join(st.get("actions", [])) or "none") + "\n" + P.POLICY)
