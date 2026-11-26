"""Prologue, beat 2 - Push and Shove (SOC). Data and marking live in ../prologue.py."""
from .. import prologue as P
from ..util import F_text, F_checks, F_select, F_area
from . import soc

META = {"id": "p2", "n": 2, "title": "Push and Shove", "desk": "soc", "where": "SOC", "clock": "Mon 5 Oct · 09:40 CDT",
        "from": "Nadia Brennan, Security Operations Manager", "role": "SOC analyst (Tier 1)",
        "brief": "The service desk's escalation landed in the SOC queue next to an alert that fired at 06:52. Nadia wants to know exactly what the "
                 "attacker did with Rosa's account, who else they went after, and who they are - before lunch.",
        "objectives": ["Confirm the attacker's source IP", "Find everything the attacker did in Rosa's account", "Find the inbox rule and where it sends mail",
                       "Find any other users the attacker targeted", "Look the indicators up in threat intel", "Classify the alert",
                       "Contain it", "Write the case summary"]}
REPORT = [F_text("ip", "Attacker's source IP", "x.x.x.x"),
          F_checks("did", "What did the attacker do in Rosa's account? (Select all that apply)", P.DID),
          F_text("rule", "Name of the inbox rule", "exactly as it appears"), F_text("fwd", "Where the rule forwards mail", "address"),
          F_checks("targeted", "Which other users did the attacker push MFA prompts to? (Select all that apply)",
                   [(u, f"{u} - {n}, {dp}") for u, n, dp in P.USERS if u != "rdelgado"], cols=2),
          F_select("actor", "Who is behind it?", P.ACTORS), F_select("disp", "Disposition", P.DISPOSITIONS), F_select("sev", "Severity", P.SEVERITIES),
          F_select("tech", "MITRE ATT&CK technique for this alert", P.TECHNIQUES),
          F_area("summary", "Case summary - for Nadia, in a few sentences", "What happened, what the attacker did, who's behind it, what you did.")]
KEYS = {f["id"] for f in REPORT}


def _context(d):
    f = d["flags"]
    rec = d["beats"].get("p1", {}).get("debrief") or {}
    tk = (rec.get("extra") or {}).get("ticket") or rec.get("ticket") or {}
    if not f.get("escalated"):
        return {"title": "From the service desk", "text": "No escalation came from the service desk - the SOC is working from the alert alone.", "rows": []}
    done = [l for a, l, _w in P.ACTIONS if f.get({"revoke": "revoked", "reset": "reset", "mfa": "mfa_rereg", "block": "blocked", "disable": "disabled"}[a])]
    return {"title": "From the service desk", "text": "Escalated from the service desk at 07:35 CDT.",
            "rows": [["Ticket", "INC-0048213"], ["Category", tk.get("category")], ["Priority", tk.get("priority")], ["Source IP noted", tk.get("ip")],
                     ["Actions taken", ", ".join(done) or "none"], ["Notes", tk.get("notes")]]}


def view(st, F, d):
    a = P.p2_alert(F)
    return soc.desk(st, a, [["User", a["user"]], ["Source IP", a["src_ip"]], ["Now", "2026-10-05 14:40:00 UTC (09:40 CDT)"],
                            ["Log sources", "index=azuread (sign-ins and directory changes) · index=o365 (mailbox and SharePoint audit)"]],
                    _context(d), "index=azuread (sign-ins and directory changes) · index=o365 (mailbox and SharePoint audit)", "index=azuread user=rdelgado",
                    P.P2_ACTIONS, REPORT, hint="index=azuread user=rdelgado result=Failure | stats count by src_ip")


def _outcome(F):
    need, still = P.p2_need(F)

    def out(a):
        return {"rule": f"Rule '{P.RULE}' removed. 37 hidden messages moved back to the inbox. Forwarding to {P.FWD} has stopped.",
                "ca_block": f"Conditional Access policy 'Block BRACKISH TIDE infra' created: {P.ATTACKER_IP} blocked for all users.",
                "revoke": "All of rdelgado's sessions revoked." + (" The attacker's live session drops at 09:42 CDT." if still
                                                                   else " (She was already signed out by the service desk.)" if F.get("revoked") else ""),
                "reset": "Temporary password set and given to Rosa by phone on her desk number." if not F.get("reset") else "Password reset again (the service desk had already reset it).",
                "warn": "mtorres and dwashington warned by phone; both re-registered the Authenticator app with number matching.",
                "disable": "rdelgado's account disabled. Dispatch calls: Rosa can't reach the dispatch board or e-mail.",
                "isolate": "KST-DSP-114 isolated. Rosa's laptop is off the network until EDR releases it.",
                "number_match": "Recommendation logged for the identity team: enforce number matching for all push notifications."}[a]
    return out


def act(st, op, body, F, d):
    return soc.act(st, op, body, lambda: P.events_p2(F), P.NOW_P2, P.INTEL, P.P2_ACTIONS, _outcome(F), KEYS)


def grade(st, F):
    return P.grade_p2(st, F)


def consequences(F):
    return ["Case BT-001 is open. BRACKISH TIDE is in Kestrel's environment - and Rosa's 'missed delivery invoice' e-mail went to other people too.",
            "To be continued in Act 1: Low Tide."]


def log_lines(F):
    return ["Case BT-001 opened: BRACKISH TIDE."] if F.get("actor_named") else []


def story(F):
    out = []
    if F.get("p2_still_active"):
        out.append("The attacker was still inside Rosa's account when the SOC picked the case up.")
    out.append("BRACKISH TIDE is " + ("named in the case." if F.get("actor_named") else "not yet identified in the case."))
    if F.get("ca_blocked"):
        out.append(f"{P.ATTACKER_IP} is blocked for every user.")
    if F.get("warned_targets"):
        out.append("mtorres and dwashington were warned and re-registered MFA.")
    return out


def mentor(st, F):
    return ("Searches run: " + (" || ".join(st.get("history", [])[-5:]) or "none") + "\nResponse actions taken: " + (", ".join(st.get("actions", [])) or "none"))
