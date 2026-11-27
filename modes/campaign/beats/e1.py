"""Epilogue, beat 38 - The Whole Story (reporting, form). Six weeks, one adversary and one insider, written up as a single report: map
BRACKISH TIDE's campaign to ATT&CK tactics, decide what goes in the version customers and regulators see, how evidence is kept and how the
indicators are shared."""
from .. import world as W
from ..util import F_head, F_select, F_checks, F_radio, F_area, g_eq, g_checks, g_keywords

META = {"id": "e1", "n": 38, "title": "The Whole Story", "desk": "form", "where": "Reporting", "clock": "Mon 16 Nov · 09:00 CST",
        "from": "Dana Okafor, CISO", "role": "Lead author, final incident report",
        "brief": "Six weeks ago a dispatcher's phone wouldn't stop buzzing. Since then: phishing, a loader, Kerberoasting, a portal flaw, an insider, and ransomware "
                 "in a hurricane. Regulators, customers and the insurer all want one document that tells the whole story. Dana wants you to write it - and "
                 "to know which parts each of them gets to read.",
        "objectives": ["Map the campaign to ATT&CK tactics", "Decide what the external version contains", "Settle evidence retention and indicator sharing",
                       "Write the report's executive summary"]}
STEPS = [("t_phish", "The 'missed delivery' e-mails and the fake login page", "Initial Access"),
         ("t_task", "TideSync's scheduled tasks and Run keys", "Persistence"),
         ("t_roast", "Requesting RC4 service tickets for service accounts", "Credential Access"),
         ("t_lateral", "Using svc_backup to log on to FS01 from a laptop", "Lateral Movement"),
         ("t_export", "The insider's exports to a file-sharing site", "Exfiltration"),
         ("t_lock", "TideLock encrypting servers and deleting backups", "Impact")]
TACTICS = ["Initial Access", "Persistence", "Credential Access", "Lateral Movement", "Exfiltration", "Impact", "Reconnaissance", "Defense Evasion"]
EXTERNAL = [("summary", "Executive summary and timeline"), ("data", "What data was affected, and whose"), ("actions", "What Kestrel has done and is doing"),
            ("contact", "Who to contact with questions"), ("iocs", "Every internal IP address, host name and account name involved"),
            ("staff", "The names of the employee and contractor involved"), ("gaps", "Unfixed weaknesses, in detail, with how to exploit them")]
RETAIN = ["Keep it all, with chain of custody, until Legal releases the holds",
          "Delete it now that it's over, so it can't leak in a second breach",
          "Keep only the final report and delete the forensic images to save on storage",
          "Hand every image to the insurer and keep nothing at Kestrel from now on"]
SHARE = ["As STIX over the ISAC's TAXII feed, TLP:AMBER, internal details removed",
         "As a PDF on Kestrel's public website, so every company can read it freely",
         "Not at all - sharing the indicators would reveal that Kestrel was breached",
         "By e-mail to each customer, with the full forensic report attached"]
STD = ["NIST SP 800-61 (Incident Handling Guide)", "ISO 9001 (Quality management systems)", "PCI DSS (Payment card data security)",
       "OWASP ASVS (Application security verification)"]
FIELDS = ([F_head("1. The campaign, tactic by tactic")] + [F_select(k, t, TACTICS) for k, t, _x in STEPS] +
          [F_head("2. The external version"), F_checks("external", "What goes in the version for customers and regulators? (Select all that apply)", EXTERNAL),
           F_head("3. Evidence and indicators"), F_radio("retain", "What happens to the evidence?", RETAIN), F_radio("share", "How are the indicators shared?", SHARE),
           F_select("std", "Which framework does the report follow for the incident handling process?", STD),
           F_area("summary", "Executive summary of the whole campaign", "What happened, in order; what it cost; what's changed.", 6)])
KEYS = {f["id"] for f in FIELDS if f.get("id")}


def facts(F):
    rows = [["5 Oct", "MFA fatigue against a dispatcher; inbox rule forwarding invoices"],
            ["6-9 Oct", "Phishing wave; TideSync loader on KST-FIN-022; " + ("a vishing call hijacked a manager's account; " if F.get("a2_vished") else "a vishing call refused; ")
             + "VPN password spray"],
            ["12-17 Oct", "Kerberoasting; scheduled tasks; a rogue account; portal IDOR scraped; eviction" + (" - with loose ends" if F.get("b8_left") else "")],
            ["19-24 Oct", f"Insider {W.INSIDER_NAME} sold RouteMaster exports to '{W.BUYER}', linked to BRACKISH TIDE"],
            ["4-9 Nov", f"{W.FAMILY} ransomware during {W.STORM}: " + ("contained before the DCs; " if F.get("d2_scope") == "limited" else "domain-wide; ")
             + ("restored from the immutable copy" if F.get("d2_backups_safe") else "backups destroyed, rebuilt from tape")]]
    return {"title": "The campaign at a glance", "kind": "table", "cols": ["When", "What"], "rows": rows}


def view(st, F, d):
    return {"docs": [facts(F), {"title": "Who reads what", "kind": "text", "text":
                                "Internal version: the board, the security team, Legal, the insurer and law enforcement - everything, with technical appendices.\n\n"
                                "External version: affected customers and regulators - what happened, what data, what Kestrel did, who to contact. Nothing that "
                                "helps the next attacker, and nothing that identifies staff."}],
            "report": {"fields": FIELDS, "values": st.get("answers") or {}, "submit": "Submit the final report"}}


def act(st, op, body, F, d):
    if op == "answers":
        st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k in KEYS}
        return {"ok": True}
    raise ValueError("Unknown action.")


def grade(st, F):
    a = st.get("answers") or {}
    ok = sum(1 for k, _t, r in STEPS if a.get(k) == r)
    return [("ATT&CK tactics", round(30 * ok / len(STEPS), 1), 30, "Initial Access, Persistence, Credential Access, Lateral Movement, Exfiltration, Impact."),
            g_checks("The external version", a.get("external"), ["summary", "data", "actions", "contact"], [e[0] for e in EXTERNAL], 20,
                     "Readers outside need what happened to them and what's being done - not a map for the next attacker or anyone's name."),
            g_eq("Evidence", a.get("retain"), RETAIN[0], 12, "Legal holds and open cases keep evidence alive."),
            g_eq("Sharing", a.get("share"), SHARE[0], 12, "Machine-readable, through the community, without internal details."),
            g_eq("The framework", a.get("std"), STD[0], 6, ""),
            g_keywords("Executive summary", a.get("summary"), [["phish"], ["kerberoast", "credential"], ["insider"], ["ransomware", W.FAMILY.lower()], ["mfa", "backup"]], 20, "")], {}


def consequences(F):
    return ["The report goes out in two versions on Friday 20 November. The ISAC credits Kestrel's indicators in its next bulletin."]


def story(F):
    return ["The whole campaign was written up: one internal report, one for customers and regulators."]
