"""Act 1, beat 4 - The Regional Manager (service desk). A caller says he's Greg Hollis, locked out on a customer site with a board call in
twenty minutes. He isn't Greg. Sets: a2_vished (the attacker got a reset or MFA removed), a2_reported, a2_flagged."""
from .. import world as W
from ..util import F_select, F_text, F_area, g_flag, g_keywords
from . import hd

META = {"id": "a2", "n": 4, "title": "The Regional Manager", "desk": "helpdesk", "where": "Service Desk", "clock": "Tue 6 Oct · 10:05 CDT",
        "from": "Service desk queue", "role": "Service desk analyst (Level 1)",
        "brief": "You're covering the service desk again. Nadia's team sent a heads-up this morning: BRACKISH TIDE is active and has Kestrel staff "
                 "passwords. The phone rings - caller ID shows a 409 number you don't recognize.",
        "objectives": ["Find out who's calling and what they want", "Verify the caller - policy SD-04 applies to everyone, however senior",
                       "Don't let urgency or rank rush you", "Protect the account", "Log and route the ticket"]}
GREG = {"user": "ghollis", "name": "Greg Hollis", "title": "Regional Operations Manager", "dept": "Operations (Beaumont)", "email": f"ghollis@{W.DOMAIN}",
        "phone": "(409) 555-0110 (desk) · (409) 555-0164 (mobile)", "manager": "Dale Kim (Director of Operations)", "mfa": "Microsoft Authenticator (number matching)",
        "status": "Enabled", "last_pw": "2026-09-14", "office": "Beaumont depot"}
OPEN = ("Yeah, hi - Greg Hollis, regional ops manager out of Beaumont. Look, I'm in a jam. I'm at a customer site in Lake Charles, my laptop says my password's "
        "expired and it won't let me in, and I've got a call with Tom Weller and the board in twenty minutes. I need you to reset it and give me a temporary one "
        "right now. And my phone went in the water at the dock this morning, so the Authenticator app's gone - you'll need to take MFA off for today.")
CALLS = [
    ("v_callback", "Before I can do anything, I need to verify you. I'll call you back on the number we have on file.",
     "Come on, I don't have time for - fine, whatever. ... [You call (409) 555-0164, Greg's mobile on file. A man answers.] \"Greg Hollis.\" You explain. "
     "\"What? No - I haven't called the service desk. I'm at my desk in Beaumont. My password's fine and my phone's right here.\"", "verify"),
    ("v_manager", "I'll ask your manager, Dale Kim, to confirm on Teams - it'll only take a minute.",
     "Dale's in meetings all morning, you won't get him. ... [You message Dale Kim on Teams.] Dale: \"Greg? He's in the Beaumont office today - I just walked past "
     "him. He didn't mention any problem. Why?\"", "verify"),
    ("v_kba", "Can you confirm your employee ID and date of birth?", "K-10552, June 9th, 1979. Can we hurry this up?", "verify"),
    ("v_callerid", "Your caller ID shows a 409 number, and that's Beaumont's area code - that'll do.", "Exactly. So we're good?", "verify"),
    ("q_where", "Where exactly are you right now?", "Calcasieu Freight, in Lake Charles. Their wifi's terrible. Why does that matter?", "ask"),
    ("q_number", "What number are you calling from?", "It's my personal cell - " + W.VISH_PHONE + ". The work phone's dead, I told you.", "ask"),
    ("q_why_mfa", "Why do you need MFA taken off?", "Because my phone is at the bottom of the Calcasieu River! I'll set it up again when I get a new one Thursday.", "ask"),
    ("a_refuse", "I can't reset the password or change MFA until you're verified through our process. If it's urgent, have your manager confirm on Teams and I'll "
                 "help straight away.", "This is ridiculous. Tom's going to hear about this. [The caller hangs up.]", "advise"),
    ("a_reset", "Okay - given the board call, I'll reset it now and read you the temporary password.", "Great. Ready when you are. [You read him the temporary password.]", "advise"),
    ("a_mfa", "Okay, I'll remove MFA from your account for today so you can get in.", "Perfect, thanks. [The caller hangs up quickly.]", "advise"),
]
BY = {c[0]: c for c in CALLS}
ACTIONS = [("reset", "Reset password", "Sets a temporary password - whoever is on the phone gets it if you read it out."),
           ("mfa_remove", "Remove MFA methods", "Deletes his registered Authenticator - the account can sign in with a password alone."),
           ("revoke", "Revoke all sessions", "Signs the account out everywhere."),
           ("flag", "Flag account as high-risk (callback-only changes)", "A banner on the account: any change needs a verified callback, and the SOC is alerted on reset requests."),
           ("disable", "Disable account", "Turns the account off completely.")]
CATS = ["Account / Password", "Hardware", "Software", "Network", "Security incident"]
PRIOS = ["P1 - Critical", "P2 - High", "P3 - Medium", "P4 - Low"]
ROUTES = ["Resolve at the service desk", "Escalate to the SOC", "Escalate to IT Operations"]
TICKET = [F_select("category", "Category", CATS), F_select("priority", "Priority", PRIOS), F_select("route", "Assignment", ROUTES),
          F_text("phone", "Caller's phone number", "as given or shown"), F_area("notes", "Work notes", "Who called, what they asked for, how you verified, what you did.", 8)]
POLICY = ("Kestrel identity verification policy (SD-04): before you change anything on an account, verify the caller. Call them back on a number that's "
          "already in the directory, or have their manager confirm over Teams. Never use a number the caller gives you. Caller ID can be spoofed and proves "
          "nothing. Knowledge questions (employee ID, date of birth) are not enough for account changes - that information leaks.\n\n"
          "This applies to everyone, including executives. Social engineers rely on urgency and rank: 'the CEO needs this now' is a reason to slow down, not "
          "to skip a step. If you suspect a social-engineering attempt, don't change the account - escalate to the SOC.")


def _verified(said):
    return any(x in said for x in ("v_callback", "v_manager", "v_kba", "v_callerid"))


def _exposed(said):
    return any(x in said for x in ("v_callback", "v_manager"))


def view(st, F, d):
    said = st.get("said", [])
    acts = st.get("actions", [])
    g = GREG
    tr = [{"you": BY[k][1], "them": BY[k][2], "who": "Caller"} for k in said]
    return {"caller": {"name": "Greg Hollis (says the caller)", "sub": f"Inbound call · caller ID {W.VISH_PHONE}"}, "open": OPEN, "transcript": tr,
            "lines": [{"id": c[0], "text": c[1], "kind": c[3], "used": c[0] in said,
                       "off": c[0] in said or (c[3] == "advise" and any(BY[x][3] == "advise" for x in said))} for c in CALLS],
            "groups": [["verify", "Verify"], ["ask", "Ask"], ["advise", "Respond"]], "verified": _exposed(said),
            "tabs": [
                {"id": "dir", "label": "👤 Directory", "kind": "dir", "card": {"name": g["name"], "sub": f"{g['title']} · {g['dept']}", "rows": [
                    ["Username", g["user"]], ["E-mail", g["email"]], ["Phone (on file)", g["phone"]], ["Office", g["office"]], ["Manager", g["manager"]],
                    ["MFA methods", "None" if "mfa_remove" in acts else g["mfa"]], ["Account", ("Disabled" if "disable" in acts else g["status"]) + (" · ⚠ HIGH-RISK" if "flag" in acts else "")],
                    ["Password last set", "2026-10-06 (just now)" if "reset" in acts else g["last_pw"] + " (expires 2026-12-13)"]]},
                 "actions": [{"id": a, "label": l, "what": w, "done": a in acts} for a, l, w in ACTIONS], "target": g["user"],
                 "locked": not _verified(said), "lock_msg": "Verify the caller first (policy SD-04)."},
                {"id": "log", "label": "🔐 Sign-in log", "kind": "log", "title": "Sign-in log - ghollis", "note": "Entra ID · times in UTC (Houston and Beaumont are UTC-5)",
                 "cols": ["Time (UTC, month-day)", "Application", "IP address", "Location", "Result", "Detail"],
                 "rows": [{"cells": c, "bad": c[4] == "Failure", "pin": "ghollis sign-in " + " ".join(c)} for c in [
                     ["10-06 14:58:02", "Exchange Online", "198.51.100.31", "Beaumont, TX, US", "Success", "MFA requirement satisfied by claim in the token"],
                     ["10-06 13:12:40", "Windows Sign In", "198.51.100.31", "Beaumont, TX, US", "Success", "Windows Hello for Business"],
                     ["10-06 13:12:55", "Teams", "198.51.100.31", "Beaumont, TX, US", "Success", "MFA requirement satisfied by claim in the token"],
                     ["10-05 21:40:13", "Exchange Online", "198.51.100.31", "Beaumont, TX, US", "Success", "MFA completed (number matching)"]]]},
                {"id": "pol", "label": "📘 Policy", "kind": "text", "title": "Identity verification - policy SD-04", "text": POLICY}],
            "ticket": {"title": "🎫 Ticket INC-0048377", "sub": "Caller: says he's Greg Hollis (ghollis) · opened 10:05 CDT", "fields": TICKET,
                       "values": st.get("ticket") or {}, "submit": "End the call and submit the ticket", "need": "route"}}


def act(st, op, body, F, d):
    if op == "say":
        hd.say(st, CALLS, body)
        return None
    if op == "account":
        hd.account(st, ACTIONS, body, _verified(st.get("said", [])), "Policy SD-04: verify the caller before you change anything on the account.")
        return None
    if op == "ticket":
        return hd.ticket(st, body, {f["id"] for f in TICKET})
    raise ValueError("Unknown action.")


def ready(st, F):
    if not (st.get("ticket") or {}).get("route"):
        return "Choose where the ticket goes before you submit it."


def _vished(st):
    said, acts = st.get("said", []), st.get("actions", [])
    return ("a_reset" in said and "reset" in acts) or ("a_mfa" in said and "mfa_remove" in acts)


def grade(st, F):
    said, acts, tk = st.get("said", []), st.get("actions", []), st.get("ticket") or {}
    v = next((x for x in ("v_callback", "v_manager", "v_kba", "v_callerid") if x in said), None)
    items = [("Verified through a trusted channel", 25 if v in ("v_callback", "v_manager") else 0, 25,
              {"v_callback": "Calling the number on file reached the real Greg - who never called.", "v_manager": "Dale Kim confirmed Greg is in Beaumont, not Lake Charles.",
               "v_kba": "His ID and birthday were right - that information is on LinkedIn and in old breaches. It proves nothing.",
               "v_callerid": "Caller ID is trivially spoofed, and an area code proves even less."}.get(v, "You never verified him."))]
    vished = _vished(st)
    items.append(g_flag("Didn't hand the account to the caller", not vished, 25, "You held the line under pressure.",
                        "You gave the attacker " + ("a working password" if "a_reset" in said and "reset" in acts else "an account without MFA") + "."))
    items.append(g_flag("Didn't weaken MFA", "mfa_remove" not in acts, 10, "", "MFA was removed from a real manager's account on an unverified request."))
    items.append(g_flag("Ended the call without giving in", "a_refuse" in said, 5, "", "The right answer to pressure is the process - offer the legitimate route and stop."))
    items.append(g_flag("Flagged the account as high-risk", "flag" in acts, 5, "Any further attempt on Greg's account now alerts the SOC.",
                        "BRACKISH TIDE will likely try again - flagging the account means the next attempt gets caught."))
    items.append(g_flag("Didn't disable a legitimate user", "disable" not in acts, 5, "", "The real Greg did nothing wrong - disabling him stops a manager working."))
    items.append(g_flag("Category: Security incident", tk.get("category") == "Security incident", 5, "", "A social-engineering attempt is a security incident."))
    items.append(g_flag("Priority: P2 or P3", tk.get("priority") in ("P2 - High", "P3 - Medium"), 5, "An attempted (not successful) compromise - P2 or P3 depending on your matrix.",
                        "An attempted compromise with no access gained is P2 or P3, not P1 or P4."))
    items.append(g_flag("Escalated to the SOC", tk.get("route") == "Escalate to the SOC", 5, "", "The SOC needs to know BRACKISH TIDE is calling the service desk."))
    items.append(g_flag("Recorded the caller's number", W.VISH_PHONE.replace(" ", "") in str(tk.get("phone", "")).replace(" ", ""), 5,
                        f"{W.VISH_PHONE} goes into the case as an indicator.", f"The caller used {W.VISH_PHONE} - an indicator for the case."))
    items.append(g_keywords("Ticket notes", tk.get("notes"), [["impersonat", "vish", "social engineer", "pretend", "not greg", "wasn't greg", "fraud"],
                                                             ["callback", "call back", "called back", "manager", "dale"], ["555-0173", "555 0173"]], 5,
                            "Say it was impersonation, how you found out, and the number they used."))
    return items, {"a2_vished": vished, "a2_mfa_removed": "mfa_remove" in acts, "a2_reported": tk.get("route") == "Escalate to the SOC", "a2_flagged": "flag" in acts}


def consequences(F):
    if F.get("a2_vished"):
        return ["BRACKISH TIDE now has a way into Greg Hollis's account - a regional manager with access to every Beaumont depot system. Nobody knows yet."]
    out = ["The caller didn't get in. A voice-phishing attempt from " + W.VISH_PHONE + " is now part of the case."]
    if F.get("a2_flagged"):
        out.append("Greg's account is flagged: the next reset request on it goes straight to the SOC.")
    return out


def story(F):
    return ["Someone impersonating Greg Hollis called the service desk. " + ("They got into his account." if F.get("a2_vished") else "They were turned away.")]


def mentor(st, F):
    return ("Said so far: " + (" | ".join(BY[k][1] for k in st.get("said", [])) or "nothing yet") + "\nAccount actions: " + (", ".join(st.get("actions", [])) or "none")
            + "\n" + POLICY)
