"""Prologue: Slack Water - two beats on Monday 5 October.

  p1  Too Many Prompts   (Help Desk workspace)  Rosa Delgado in Dispatch calls about MFA prompts she never asked for.
  p2  Push and Shove     (SOC workspace)        The MFA-fatigue alert: what did the attacker do, who else was targeted, who are they?

Everything here belongs to the campaign. Names, domains and addresses are fictional (.example domains, documentation IP ranges).
What the player does in p1 (verification, which account actions, the advice to Rosa) decides what the attacker could still do in p2.
"""
import calendar
import random

# ------------------------------------------------------------------------------------------------ the day (UTC; Houston is CDT, UTC-5)
DAY = calendar.timegm((2026, 10, 5, 0, 0, 0))


def at(hhmm, sec=0):
    """UTC epoch for a CDT clock time on the campaign day."""
    h, m = map(int, hhmm.split(":"))
    return DAY + (h + 5) * 3600 + m * 60 + sec


ATTACKER_IP = "203.0.113.47"
ATTACKER_LOC = "Rotterdam, NL"
ATTACKER_ASN = "AS64500 NorthSea Hosting B.V."
HQ_IP = "198.51.100.14"          # Kestrel Houston HQ egress
WH_IP = "198.51.100.77"          # Galveston warehouse
FWD = "ap-remittance@kestrel-remit.example"
RULE = "RSS Sync"
ROSA = {"user": "rdelgado", "name": "Rosa Delgado", "title": "Dispatch Coordinator", "dept": "Dispatch", "office": "Houston HQ",
        "manager": "Luis Ortega (Dispatch Manager)", "phone": "(713) 555-0142 (desk) · (832) 555-0187 (mobile)", "email": "rdelgado@kestrel.example",
        "mfa": "Microsoft Authenticator (push notification) · registered 2025-02-11", "status": "Enabled", "last_pw": "2026-08-19"}
USERS = [("rdelgado", "Rosa Delgado", "Dispatch"), ("mtorres", "Miguel Torres", "Dispatch"), ("dwashington", "Darius Washington", "Fleet Maintenance"),
         ("kpham", "Kim Pham", "Finance"), ("jnguyen", "Jenny Nguyen", "Customer Service"), ("lortega", "Luis Ortega", "Dispatch"),
         ("sbrooks", "Sam Brooks", "IT Service Desk"), ("aharris", "Andre Harris", "Warehouse"), ("cmills", "Carla Mills", "HR"),
         ("bfoster", "Ben Foster", "Sales")]
TARGETED = ["mtorres", "dwashington"]           # pushed but never approved


# ================================================================================================ beat 1 - Help Desk
POLICY = ("Kestrel identity verification policy (SD-04): before you change anything on an account, verify the caller. Call them back on a number "
          "that's already in the directory, or have their manager confirm over Teams. Never use a number the caller gives you. "
          "Knowledge questions (employee ID, date of birth) are not enough for account changes.")

CALL_OPEN = ("Hi, this is Rosa in Dispatch. Sorry, this is probably nothing... my phone has been going crazy since about six this morning with those "
             "'approve sign-in' pop-ups from the Authenticator app. Dozens of them. I wasn't even at my desk yet. Is something wrong with my account?")

# id, what you say, what Rosa says, kind
CALL = [
    ("v_callback", "Before I change anything, I need to verify it's you. I'll hang up and call you straight back on the number in our directory.",
     "Oh - sure, that makes sense. ... [You call (713) 555-0142, the desk number on file. Rosa answers.] Hi, it's me again!", "verify"),
    ("v_kba", "Can you confirm your employee ID and date of birth for me?",
     "Sure, it's K-20417, and my birthday is March 3rd, 1988.", "verify"),
    ("v_theirnum", "What's a good number to reach you on? I'll call you back there.",
     "My cell is (281) 555-0199 - that's my personal one, I use it more than the work phone.", "verify"),
    ("q_approved", "Did you approve any of the prompts?",
     "Um... yes. One. Around ten to seven, while I was driving in. It just wouldn't stop, so I hit approve to make it go away. Was that bad?", "ask"),
    ("q_signing", "Were you trying to sign in to anything when they started?",
     "No, I was still at home. I didn't open anything until I got here at seven fifteen.", "ask"),
    ("q_unusual", "Have you noticed anything else unusual lately? E-mails, links, attachments?",
     "Now that you mention it, Friday afternoon I got an e-mail about a missed delivery invoice. I clicked the link but the page was blank, so I closed it.",
     "ask"),
    ("q_working", "Are you able to work right now?", "Yes, everything's working fine. It's just the phone.", "ask"),
    ("a_deny", "If you get a prompt you didn't start yourself, always deny it and call us straight away. Never approve one to make it stop.",
     "Got it. Deny and call you. I'm sorry about the one I approved.", "advise"),
    ("a_approve", "If they keep coming, it's fine to just approve them - it's probably a glitch.", "Okay, if you say so!", "advise"),
    ("a_phone", "Try turning your phone off for an hour and see if they stop.", "Okay... but I need my phone for the drivers.", "advise"),
]
CALL_BY = {c[0]: c for c in CALL}

ACTIONS = [  # id, label, what it does
    ("revoke", "Revoke all sessions", "Signs the account out everywhere. Every existing token and session stops working."),
    ("reset", "Reset password", "Sets a temporary password. Rosa gets it through a verified channel and must change it at next sign-in."),
    ("mfa", "Require MFA re-registration", "Clears her registered MFA methods. She sets up the Authenticator app again (with number matching) at next sign-in."),
    ("block", "Block sign-in", "Stops all new sign-ins to the account until you unblock it."),
    ("disable", "Disable account", "Turns the account off completely - mail, Teams, dispatch system, everything."),
]

CATEGORIES = ["Account / Password", "Hardware", "Software", "Network", "Security incident"]
PRIORITIES = ["P1 - Critical", "P2 - High", "P3 - Medium", "P4 - Low"]
ROUTES = ["Resolve at the service desk", "Escalate to the SOC", "Escalate to IT Operations"]


def signins_p1():
    """Rosa's sign-in log as the service desk sees it at 07:2x CDT (Entra ID sign-in logs, times in UTC)."""
    out = []
    t = at("05:58")
    for i in range(14):
        out.append({"_time": t + i * 177, "user": "rdelgado", "app": "Office 365 Exchange Online", "src_ip": ATTACKER_IP, "location": ATTACKER_LOC,
                    "client": "Chrome 129 / Windows 10", "result": "Failure", "detail": "MFA denied; user declined the authentication",
                    "auth": "Password + Authenticator push"})
    out.append({"_time": at("06:52", 14), "user": "rdelgado", "app": "Office 365 Exchange Online", "src_ip": ATTACKER_IP, "location": ATTACKER_LOC,
                "client": "Chrome 129 / Windows 10", "result": "Success", "detail": "MFA completed by user (Authenticator push approved)",
                "auth": "Password + Authenticator push"})
    out.append({"_time": at("06:55", 40), "user": "rdelgado", "app": "Office 365 SharePoint Online", "src_ip": ATTACKER_IP, "location": ATTACKER_LOC,
                "client": "Chrome 129 / Windows 10", "result": "Success", "detail": "MFA requirement satisfied by claim in the token", "auth": "Token"})
    out.append({"_time": at("07:16", 5), "user": "rdelgado", "app": "Windows Sign In", "src_ip": HQ_IP, "location": "Houston, TX, US",
                "client": "Windows 11 (KST-DSP-114)", "result": "Success", "detail": "Windows Hello for Business", "auth": "Windows Hello"})
    out.append({"_time": at("07:17", 30), "user": "rdelgado", "app": "Office 365 Exchange Online", "src_ip": HQ_IP, "location": "Houston, TX, US",
                "client": "Outlook 16 / Windows 11", "result": "Success", "detail": "MFA requirement satisfied by claim in the token", "auth": "Token"})
    out.append({"_time": at("17:02") - 86400 * 3, "user": "rdelgado", "app": "Office 365 Exchange Online", "src_ip": HQ_IP, "location": "Houston, TX, US",
                "client": "Outlook 16 / Windows 11", "result": "Success", "detail": "MFA completed (Authenticator push approved)", "auth": "Password + Authenticator push"})
    out.sort(key=lambda e: -e["_time"])
    return out


def grade_p1(st):
    """st: the beat state. Returns (items, flags). Each item: (label, got, of, note)."""
    said = st.get("said", [])
    acts = st.get("actions", [])
    tk = st.get("ticket") or {}
    items = []
    v = next((x for x in ("v_callback", "v_kba", "v_theirnum") if x in said), None)        # the best verification they did
    if v == "v_callback":
        items.append(("Verified the caller by calling back the number on file", 20, 20, "Exactly what the policy asks for."))
    elif v == "v_kba":
        items.append(("Verified the caller", 8, 20, "An employee ID and a birthday can be found or guessed. Policy SD-04 says call back the number on file "
                                                    "(or manager confirmation) before account changes."))
    elif v == "v_theirnum":
        items.append(("Verified the caller", 0, 20, "Calling a number the caller gives you proves nothing - an attacker would give you their own number."))
    else:
        items.append(("Verified the caller", 0, 20, "No verification."))
    items.append(("Asked whether she approved a prompt", 10 if "q_approved" in said else 0, 10,
                  "The key question: an approved prompt means the attacker got in." if "q_approved" in said else "You never asked - and she did approve one."))
    items.append(("Asked about anything else unusual", 5 if "q_unusual" in said else 0, 5,
                  "She clicked a 'missed delivery invoice' link on Friday - very likely how the password was stolen." if "q_unusual" in said
                  else "Asking would have turned up Friday's phishing e-mail."))
    ip = (tk.get("ip") or "").strip()
    items.append(("Recorded the attacker's source IP in the ticket", 10 if ip == ATTACKER_IP else 0, 10,
                  f"{ATTACKER_IP} ({ATTACKER_LOC}) - 14 denied pushes, then one approved at 11:52 UTC." if ip != ATTACKER_IP else "Right from the sign-in log."))
    items.append(("Revoked all sessions", 15 if "revoke" in acts else 0, 15,
                  "Ends the attacker's signed-in session." if "revoke" in acts else "Without this, the attacker's existing session keeps working."))
    items.append(("Reset the password", 15 if "reset" in acts else 0, 15,
                  "The attacker knew her password - that's how the pushes started." if "reset" in acts
                  else "The attacker still knows her password and can try again."))
    items.append(("Required MFA re-registration", 5 if "mfa" in acts else 0, 5, "Re-registering with number matching makes push fatigue much harder."))
    if "disable" in acts:
        items.append(("Didn't take the account offline unnecessarily", 0, 5, "Disabling stopped Rosa working - and Dispatch with her. Revoke + reset was enough."))
    else:
        items.append(("Didn't take the account offline unnecessarily", 5, 5, ""))
    adv = next((x for x in said if x.startswith("a_")), None)
    items.append(("Gave Rosa the right advice", 5 if adv == "a_deny" else 0, 5,
                  {"a_deny": "Deny unexpected prompts and report them.", "a_approve": "Never tell anyone to approve prompts they didn't start!",
                   "a_phone": "Switching the phone off doesn't fix anything - and she needs it."}.get(adv, "You didn't tell her what to do next time.")))
    items.append(("Category: Security incident", 5 if tk.get("category") == "Security incident" else 0, 5,
                  "An approved MFA prompt from an attacker is a compromise, not a password problem."))
    items.append(("Priority: P2 - High", 5 if tk.get("priority") == "P2 - High" else 0, 5,
                  "One user, but a confirmed account compromise. P1 is for business-wide outages."))
    items.append(("Escalated to the SOC", 10 if tk.get("route") == "Escalate to the SOC" else 0, 10,
                  "The SOC needs to find out what the attacker did while they were in."))
    notes = (tk.get("notes") or "").lower()
    good_notes = ATTACKER_IP in notes and "approv" in notes
    items.append(("Ticket notes say what happened", 5 if good_notes else 0, 5,
                  "Good: the IP and the approved prompt are both there." if good_notes else "The notes should include the attacker's IP and that she approved a prompt."))
    flags = {"verified": v, "revoked": "revoke" in acts, "reset": "reset" in acts, "mfa_rereg": "mfa" in acts, "disabled": "disable" in acts,
             "blocked": "block" in acts, "advice": adv, "phish_lead": "q_unusual" in said, "escalated": tk.get("route") == "Escalate to the SOC"}
    return items, flags


# ================================================================================================ beat 2 - SOC
NOW_P2 = at("09:40")


def attacker_timeline(f):
    """What the attacker managed to do after the service desk call, given beat 1's flags. Returns (events, still_active, notes)."""
    ev = []
    act_until = at("07:31") if f.get("revoked") else (at("08:40") if f.get("reset") else None)    # a reset alone leaves the token alive until it expires

    def a(t, **kw):
        ev.append(dict(_time=t, index="o365", sourcetype="o365:audit", user="rdelgado", src_ip=ATTACKER_IP, **kw))
    if f.get("revoked"):
        ev.append(dict(_time=at("07:31", 9), index="azuread", sourcetype="azure:audit", user="rdelgado", src_ip="", operation="Revoke user sessions",
                       result="Success", actor="sbrooks (service desk)", detail="All refresh tokens and sessions revoked"))
        ev.append(dict(_time=at("07:44", 2), index="azuread", sourcetype="azure:signin", user="rdelgado", src_ip=ATTACKER_IP, location=ATTACKER_LOC,
                       app="Office 365 Exchange Online", result="Failure", detail="Error 50173: the refresh token was revoked", auth="Token"))
    if f.get("reset"):
        ev.append(dict(_time=at("07:32", 40), index="azuread", sourcetype="azure:audit", user="rdelgado", src_ip="", operation="Reset user password",
                       result="Success", actor="sbrooks (service desk)", detail="Temporary password set; change required at next sign-in"))
    if f.get("mfa_rereg"):
        ev.append(dict(_time=at("07:33", 15), index="azuread", sourcetype="azure:audit", user="rdelgado", src_ip="", operation="Require MFA re-registration",
                       result="Success", actor="sbrooks (service desk)", detail="Authentication methods cleared"))
    if f.get("disabled"):
        ev.append(dict(_time=at("07:34"), index="azuread", sourcetype="azure:audit", user="rdelgado", src_ip="", operation="Disable account",
                       result="Success", actor="sbrooks (service desk)", detail="accountEnabled = false"))
    # carried on in the mailbox and SharePoint while the session lasted
    end = act_until or NOW_P2
    if end > at("07:50"):
        a(at("07:50", 33), operation="MailItemsAccessed", workload="Exchange", object="Inbox (212 items)", detail="Bind / sync")
    if end > at("08:12"):
        a(at("08:12", 20), operation="FileDownloaded", workload="SharePoint", object="Dispatch/Customers/Customer Master List.xlsx", detail="")
    if end > at("09:05"):
        a(at("09:05", 51), operation="FileDownloaded", workload="SharePoint", object="Dispatch/Manifests/manifest_export_2026-10-05.csv", detail="")
    if not act_until:
        a(at("09:31", 2), operation="MailItemsAccessed", workload="Exchange", object="Inbox (18 items)", detail="Bind / sync")
    if f.get("reset") and not f.get("revoked"):
        ev.append(dict(_time=at("08:41", 30), index="azuread", sourcetype="azure:signin", user="rdelgado", src_ip=ATTACKER_IP, location=ATTACKER_LOC,
                       app="Office 365 Exchange Online", result="Failure", detail="Error 50173: the password was changed - token no longer valid", auth="Token"))
    still = act_until is None
    # still knows the password? then they come back for another push
    if not f.get("reset"):
        approved = f.get("advice") == "a_approve"
        for k in range(3 if approved else 4):
            ev.append(dict(_time=at("08:20") + k * 140, index="azuread", sourcetype="azure:signin", user="rdelgado", src_ip=ATTACKER_IP, location=ATTACKER_LOC,
                           app="Office 365 Exchange Online", result="Failure", detail="MFA denied; user declined the authentication",
                           auth="Password + Authenticator push"))
        if approved:
            ev.append(dict(_time=at("08:27", 40), index="azuread", sourcetype="azure:signin", user="rdelgado", src_ip=ATTACKER_IP, location=ATTACKER_LOC,
                           app="Office 365 Exchange Online", result="Success", detail="MFA completed by user (Authenticator push approved)",
                           auth="Password + Authenticator push"))
            ev.append(dict(_time=at("08:36", 12), index="o365", sourcetype="o365:audit", user="rdelgado", src_ip=ATTACKER_IP, operation="MailItemsAccessed",
                           workload="Exchange", object="Inbox (31 items)", detail="Bind / sync"))
            still = True
    return ev, still


def events_p2(f):
    rng = random.Random(1005)
    ev = []
    # the attack before the call (same for everyone)
    for e in signins_p1():
        if e["src_ip"] == ATTACKER_IP or e["_time"] > at("05:00"):
            ev.append(dict(index="azuread", sourcetype="azure:signin", **e))
    for u, n0, start in (("mtorres", 9, "05:31"), ("dwashington", 5, "06:14")):
        for i in range(n0):
            ev.append(dict(_time=at(start) + i * 161, index="azuread", sourcetype="azure:signin", user=u, src_ip=ATTACKER_IP, location=ATTACKER_LOC,
                           app="Office 365 Exchange Online", result="Failure", detail="MFA denied; user declined the authentication",
                           auth="Password + Authenticator push", client="Chrome 129 / Windows 10"))
    for i, u in enumerate(("kpham", "jnguyen", "bfoster")):           # password spray that failed at the password stage
        ev.append(dict(_time=at("05:12") + i * 41, index="azuread", sourcetype="azure:signin", user=u, src_ip=ATTACKER_IP, location=ATTACKER_LOC,
                       app="Office 365 Exchange Online", result="Failure", detail="Error 50126: invalid username or password", auth="Password",
                       client="Chrome 129 / Windows 10"))

    def a(t, **kw):
        ev.append(dict(_time=t, index="o365", sourcetype="o365:audit", user="rdelgado", src_ip=ATTACKER_IP, **kw))
    a(at("06:54", 3), operation="MailItemsAccessed", workload="Exchange", object="Inbox (1,904 items)", detail="Bind / sync")
    a(at("06:58", 47), operation="New-InboxRule", workload="Exchange", object=RULE,
      detail=f"Name: {RULE}; SubjectOrBodyContainsWords: invoice, payment, remittance, wire, bank; ForwardTo: {FWD}; MoveToFolder: RSS Subscriptions; "
             "MarkAsRead: True", rule_name=RULE, forward_to=FWD)
    a(at("07:02", 10), operation="FileDownloaded", workload="SharePoint", object="Dispatch/Rate Sheets/Q4 Lane Rates.xlsx", detail="")
    a(at("07:03", 55), operation="FileDownloaded", workload="SharePoint", object="Dispatch/Manifests/manifest_index_2026-10.csv", detail="")
    a(at("07:06", 21), operation="FileDownloaded", workload="SharePoint", object="Dispatch/Carrier Contacts.xlsx", detail="")
    a(at("07:09", 2), operation="SearchQueryPerformed", workload="SharePoint", object="query: wire instructions", detail="")
    more, _still = attacker_timeline(f)
    ev += more
    # everybody else's normal Monday morning
    apps = ["Office 365 Exchange Online", "Microsoft Teams", "Office 365 SharePoint Online", "Kestrel DispatchPro"]
    ops = [("MailItemsAccessed", "Exchange", "Inbox"), ("FileAccessed", "SharePoint", "Dispatch/Schedules/week41.xlsx"),
           ("FileModified", "SharePoint", "Fleet/Maintenance log.xlsx"), ("Send", "Exchange", "Re: pickup confirmation"),
           ("FileAccessed", "SharePoint", "HR/Handbook 2026.pdf"), ("MessageSent", "Teams", "chat")]
    for u, _n, _d in USERS:
        for k in range(rng.randint(6, 14)):
            t = at("07:00") + rng.randint(0, int(NOW_P2 - at("07:00")))
            ip = WH_IP if u == "aharris" else HQ_IP
            if u == "rdelgado" and f.get("disabled"):
                continue
            if rng.random() < .45:
                ev.append(dict(_time=t, index="azuread", sourcetype="azure:signin", user=u, src_ip=ip, location="Houston, TX, US" if ip == HQ_IP else "Galveston, TX, US",
                               app=rng.choice(apps), result="Success", detail="MFA requirement satisfied by claim in the token", auth="Token",
                               client="Outlook 16 / Windows 11"))
            else:
                op, wl, ob = rng.choice(ops)
                ev.append(dict(_time=t, index="o365", sourcetype="o365:audit", user=u, src_ip=ip, operation=op, workload=wl, object=ob, detail=""))
    for e in ev:
        e.setdefault("client", "")
        e["_raw"] = " ".join(f'{k}="{v}"' for k, v in e.items() if not k.startswith("_") and v not in ("", None))
    ev.sort(key=lambda e: e["_time"])
    return ev


INTEL = {
    ATTACKER_IP: ("BRACKISH TIDE", "TLP:AMBER", "Gulf Coast Maritime & Logistics ISAC, bulletin GCML-2026-114",
                  "Hosting address used by BRACKISH TIDE since August for MFA-fatigue attacks on freight, port and logistics companies. "
                  "The group sends 'missed delivery invoice' phishing to harvest passwords, floods the victim with push prompts, then sets inbox rules "
                  "that forward invoice and payment mail to look-alike domains to stage invoice fraud. Later stages have included data theft and ransomware."),
    "kestrel-remit.example": ("BRACKISH TIDE", "TLP:AMBER", "Gulf Coast Maritime & Logistics ISAC, bulletin GCML-2026-114",
                              "Look-alike domain registered 2026-09-28. Receives forwarded invoice mail from compromised mailboxes."),
    FWD: ("BRACKISH TIDE", "TLP:AMBER", "Gulf Coast Maritime & Logistics ISAC, bulletin GCML-2026-114", "Collection mailbox for forwarded invoice mail."),
}
ACTORS = ["BRACKISH TIDE", "SALT MERIDIAN", "COPPER LANTERN", "An insider - no outside group"]
P2_ACTIONS = [
    ("rule", "Remove the inbox rule on rdelgado", "Deletes the forwarding rule and moves the hidden mail back to the inbox."),
    ("ca_block", f"Block {ATTACKER_IP} with a Conditional Access policy", "Stops any sign-in from that address, for every user."),
    ("revoke", "Revoke all sessions for rdelgado", "Signs her out everywhere."),
    ("reset", "Reset rdelgado's password", "Sets a temporary password, given to her through a verified channel."),
    ("warn", "Warn mtorres and dwashington and require them to re-register MFA", "They were pushed too. Their passwords are known to the attacker."),
    ("disable", "Disable rdelgado's account", "Turns the account off completely."),
    ("isolate", "Isolate rdelgado's laptop with EDR", "Cuts the laptop off the network except for the EDR console."),
    ("number_match", "Recommend number matching for all Authenticator pushes", "A tenant-wide change: the user must type the number shown at sign-in."),
]
DISPOSITIONS = ["True positive - malicious", "Benign true positive - authorised", "False positive - not what it seemed"]
SEVERITIES = ["Critical", "High", "Medium", "Low"]
TECHNIQUES = ["T1621 Multi-Factor Authentication Request Generation", "T1110.003 Brute Force: Password Spraying", "T1566.002 Phishing: Spearphishing Link",
              "T1556.006 Modify Authentication Process: Multi-Factor Authentication"]
DID = [("rule", "Created an inbox rule that forwards payment mail outside the company"), ("download", "Downloaded files from Dispatch's SharePoint"),
       ("search", "Searched SharePoint for wire instructions"), ("send", "Sent phishing e-mail to other Kestrel staff"),
       ("mfa_add", "Registered a new MFA device on the account"), ("payroll", "Changed Rosa's payroll direct-deposit details")]


def p2_need(f):
    """Which response actions are required, given beat 1."""
    _ev, still = attacker_timeline(f)
    need = {"rule", "ca_block", "warn"}
    if still or not f.get("revoked"):
        need.add("revoke")
    if not f.get("reset"):
        need.add("reset")
    return need, still


def grade_p2(st, f):
    ans = st.get("answers") or {}
    acts = set(st.get("actions") or [])
    need, still = p2_need(f)
    items = []
    items.append(("Attacker's source IP", 10 if (ans.get("ip") or "").strip() == ATTACKER_IP else 0, 10, f"{ATTACKER_IP}, {ATTACKER_LOC}."))
    did = set(ans.get("did") or [])
    truth = {"rule", "download", "search"}
    got = sum(1 for k, _ in DID if (k in did) == (k in truth))
    items.append(("What the attacker did in the account", round(15 * got / len(DID)), 15,
                  "Inbox rule, SharePoint downloads and a search for wire instructions. No mail sent, no MFA device added, no payroll change."))
    items.append(("Name of the inbox rule", 5 if (ans.get("rule") or "").strip().lower() == RULE.lower() else 0, 5,
                  f"'{RULE}' - an innocent-sounding name, and it hides the mail in RSS Subscriptions."))
    items.append(("Where the rule forwards mail", 10 if (ans.get("fwd") or "").strip().lower() == FWD else 0, 10,
                  f"{FWD} - a look-alike of a Kestrel domain."))
    tg = set(ans.get("targeted") or [])
    got = sum(1 for u, _n, _d in USERS if u != "rdelgado" and ((u in tg) == (u in TARGETED)))
    items.append(("Other users the attacker pushed", round(10 * got / (len(USERS) - 1)), 10,
                  "mtorres (9 pushes) and dwashington (5) - both denied every one. kpham, jnguyen and bfoster only had failed passwords."))
    items.append(("Who's behind it", 10 if ans.get("actor") == "BRACKISH TIDE" else 0, 10, "The IP and the domain both match the ISAC's BRACKISH TIDE bulletin."))
    items.append(("Disposition", 5 if ans.get("disp") == DISPOSITIONS[0] else 0, 5, ""))
    items.append(("Severity", 5 if ans.get("sev") == "High" else 0, 5, "Confirmed compromise with data taken, but contained to one account so far - High."
                  + (" (Critical would also be fair while the attacker is still inside.)" if still else "")))
    if still and ans.get("sev") == "Critical":
        items[-1] = (items[-1][0], 5, 5, items[-1][3])
    items.append(("ATT&CK technique for the alert", 5 if ans.get("tech") == TECHNIQUES[0] else 0, 5, "MFA fatigue is T1621, MFA Request Generation."))
    per = round(20 / len(need), 1)
    for k in sorted(need):
        lab = next(x[1] for x in P2_ACTIONS if x[0] == k)
        why = {"rule": "Payment mail is still being forwarded to the attacker.", "ca_block": "Stops the same address coming back - for anyone.",
               "warn": "Their passwords are known too: they're the attacker's next attempts.",
               "revoke": "The attacker is still signed in." if still else "Beat 1 left the attacker's session alive.",
               "reset": "The attacker still knows her password."}[k]
        items.append((lab, per if k in acts else 0, per, why))
    if "disable" in acts:
        items.append(("Didn't disable the account", 0, 5, "Revoke, reset and the rule removal contain it - disabling stops Rosa working for nothing."))
    else:
        items.append(("Didn't disable the account", 5, 5, ""))
    summ = (ans.get("summary") or "").lower()
    keys = [ATTACKER_IP, "rule", "forward", "brackish"]
    hit = sum(1 for k in keys if k in summ)
    items.append(("Case summary", round(5 * hit / len(keys)), 5, "A good summary names the IP, the forwarding rule and the actor."))
    flags = {"p2_still_active": still, "ca_blocked": "ca_block" in acts, "rule_removed": "rule" in acts, "warned_targets": "warn" in acts,
             "number_matching": "number_match" in acts, "actor_named": ans.get("actor") == "BRACKISH TIDE", "isolated_laptop": "isolate" in acts}
    return items, flags


def p2_alert(f):
    return {"id": "ALR-20261005-0412", "title": "Possible MFA fatigue: repeated push denials followed by approval", "severity": "High",
            "time": at("06:52", 14), "user": "rdelgado", "src_ip": ATTACKER_IP, "rule": "Entra ID - MFA fatigue (5+ denials then success, 60 min)",
            "detail": "14 Authenticator push requests were denied for rdelgado between 10:58 and 11:36 UTC, followed by an approved push at 11:52 UTC "
                      f"from {ATTACKER_IP} ({ATTACKER_LOC}). Rosa's normal sign-ins come from Kestrel HQ ({HQ_IP})."}
