"""Act 1, beat 7 - Know Your Enemy (threat intelligence). Turn what Kestrel has seen into intelligence: map it to ATT&CK, fill in the Diamond
Model, decide who can see the ISAC's bulletin and how Kestrel shares back. A form beat: reference documents on the left, the analysis on the right."""
from .. import world as W
from ..util import F_head, F_select, F_checks, F_area, g_eq, g_checks, g_keywords

META = {"id": "a5", "n": 7, "title": "Know Your Enemy", "desk": "form", "where": "Threat intelligence", "clock": "Wed 7 Oct · 09:00 CDT",
        "from": "Nadia Brennan, Security Operations Manager", "role": "Threat intelligence analyst (for the morning)",
        "brief": "Three days in, Kestrel has seen a lot of BRACKISH TIDE. Nadia wants it turned into intelligence the whole company can act on - mapped to "
                 "MITRE ATT&CK, laid out on the Diamond Model, and shared properly: with the right people, at the right TLP.",
        "objectives": ["Read the ISAC bulletin and Kestrel's own findings", "Map each behaviour to its ATT&CK technique", "Fill in the Diamond Model",
                       "Decide who can see the TLP:AMBER bulletin", "Choose how Kestrel shares its indicators back", "Write the intel note"]}
TECH = ["T1566.001 Phishing: Spearphishing Attachment", "T1566.002 Phishing: Spearphishing Link", "T1566.004 Phishing: Spearphishing Voice",
        "T1621 Multi-Factor Authentication Request Generation", "T1114.003 Email Collection: Email Forwarding Rule",
        "T1218.011 System Binary Proxy Execution: Rundll32", "T1071.001 Application Layer Protocol: Web Protocols",
        "T1547.001 Boot or Logon Autostart Execution: Registry Run Keys", "T1110.003 Brute Force: Password Spraying", "T1486 Data Encrypted for Impact",
        "T1556.006 Modify Authentication Process: Multi-Factor Authentication"]
BEHAV = [("b1", "Fake 'missed delivery' e-mail linking to a look-alike login page", TECH[1]),
         ("b2", "Disk-image (ISO) attachment sent to Finance", TECH[0]),
         ("b3", "rundll32.exe loading tide.dll from the mounted image", TECH[5]),
         ("b4", "HKCU\\...\\Run\\TideSync added so the loader starts at every logon", TECH[7]),
         ("b5", "HTTP POST check-ins to /api/v2/sync about once a minute", TECH[6]),
         ("b6", "Dozens of Authenticator push prompts until one is approved", TECH[3]),
         ("b7", "Inbox rule forwarding invoice and payment mail to a look-alike domain", TECH[4]),
         ("b8", "A phone call to the service desk pretending to be a regional manager", TECH[2])]
DIAMOND = {"adversary": "BRACKISH TIDE (financially motivated, active since August 2026)",
           "capability": "TideSync loader (tide.dll), credential phishing, MFA fatigue, vishing",
           "infrastructure": f"{W.PHISH_DOMAIN}, {W.HARVEST_DOMAIN}, {W.C2_DOMAIN} ({W.C2_IP}), {W.MFA_IP}",
           "victim": "Kestrel Logistics: Dispatch, Finance and Fleet staff, and their invoices"}
D_OPTS = list(DIAMOND.values()) + ["Gulf Coast Maritime & Logistics ISAC and the other members it warned about the campaign",
                                    "Kestrel's Microsoft 365 tenant, Entra ID, the SecureGate SSL VPN and the staff laptops"]
SHARE = [("soc", "Kestrel's SOC team"), ("itops", "Kestrel IT Operations (they run the firewall and proxy)"), ("finance", "Kestrel Finance leadership (they're being targeted)"),
         ("client", "Calcasieu Freight - a Kestrel client the bulletin says was also targeted"), ("blog", "Kestrel's public blog"),
         ("linkedin", "A LinkedIn post warning the industry"), ("press", "A reporter from the Houston Chronicle who called asking about it")]
SHARE_OK = {"soc", "itops", "finance", "client"}
TLP = ["TLP:CLEAR - anyone at all, including the public and the press", "TLP:GREEN - the wider community (ISAC members and peers), not publicly",
       "TLP:AMBER - recipients' own organisations and clients, need-to-know", "TLP:RED - only the named recipients, in the room, nobody else"]
FIELDS = ([F_head("1. Map each behaviour to MITRE ATT&CK")] + [F_select(bid, text, TECH) for bid, text, _t in BEHAV]
          + [F_head("2. The Diamond Model")] + [F_select("d_" + k, k.capitalize(), D_OPTS) for k in DIAMOND]
          + [F_head("3. Sharing"),
             F_checks("share", "The ISAC's bulletin GCML-2026-114 is TLP:AMBER. Who can you share it with? (Select all that apply)", SHARE),
             F_select("tlp_out", "Kestrel is sending its indicator list back to the ISAC. You want every ISAC member to be able to pass it on within the logistics "
                                 "community - but not publicly. Which TLP do you mark it?", TLP),
             F_head("4. The intel note"),
             F_area("note", "Three or four sentences for Kestrel's leadership: who BRACKISH TIDE is, how they've attacked Kestrel, and what's most likely next.",
                    "", 6)])
KEYS = {f["id"] for f in FIELDS if f.get("id")}
DOCS = [
    {"title": f"{W.ISAC} - bulletin GCML-2026-114 · TLP:AMBER", "kind": "text", "text":
        "BRACKISH TIDE is a financially motivated group active against freight, port and logistics companies on the US Gulf Coast since August 2026. Members of "
        "this ISAC have reported the following pattern:\n\n"
        "1. Credential phishing themed on missed deliveries and overdue invoices, sent from look-alike domains, linking to fake document portals.\n"
        "2. Within days, MFA fatigue ('push bombing') against the harvested accounts, followed by inbox rules that forward invoice and payment mail to "
        "look-alike collection mailboxes - setting up invoice fraud.\n"
        "3. Disk-image (ISO) attachments sent to finance staff, delivering a loader the group calls TideSync (tide.dll), which checks in over plain HTTP.\n"
        "4. Calls to service desks impersonating managers to obtain password resets or MFA removal.\n"
        "5. At two members, the group returned weeks later with data theft and ransomware, timed for peak operational pressure.\n\n"
        "Calcasieu Freight (Lake Charles) reported the same phishing on 30 September.\n\n"
        "TLP:AMBER - recipients may share this with members of their own organisation and its clients, on a need-to-know basis, to protect themselves. "
        "Not for public release."},
    {"title": "Kestrel's findings so far (case BT-001)", "kind": "table", "cols": ["When (CDT)", "What we saw"], "rows": [
        ["Fri 2 Oct 14:02", f"22 phishing e-mails from {W.PHISH_FROM}: 17 with a link to {W.HARVEST_DOMAIN}, 5 with an ISO to Finance"],
        ["Fri 2 Oct - Mon 5 Oct", "5 people clicked; rdelgado, mtorres and dwashington typed their passwords in"],
        ["Mon 5 Oct 05:58", f"MFA push flood from {W.MFA_IP} - Rosa Delgado approved one at 06:52"],
        ["Mon 5 Oct 06:58", f"Inbox rule 'RSS Sync' forwarding invoice mail to {W.REMIT}"],
        ["Mon 5 Oct 10:14", "Kim Pham opened the ISO: LNK → rundll32 → tide.dll; Run key added; C2 to " + f"{W.C2_DOMAIN} ({W.C2_IP})"],
        ["Tue 6 Oct 10:05", f"Caller impersonating Greg Hollis asked for a reset and MFA removal (from {W.VISH_PHONE})"]]},
]


def view(st, F, d):
    return {"docs": DOCS, "report": {"fields": FIELDS, "values": st.get("answers") or {}, "submit": "Publish the intel report"}}


def act(st, op, body, F, d):
    if op == "answers":
        st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k in KEYS}
        return {"ok": True}
    raise ValueError("Unknown action.")


def grade(st, F):
    a = st.get("answers") or {}
    items = [g_eq(f"ATT&CK: {text[:60]}…", a.get(bid), tech, 5, tech) for bid, text, tech in BEHAV]
    items += [g_eq(f"Diamond Model: {k}", a.get("d_" + k), v, 5, v) for k, v in DIAMOND.items()]
    items.append(g_checks("Who can see a TLP:AMBER bulletin", a.get("share"), SHARE_OK, [s[0] for s in SHARE], 15,
                          "AMBER: your own organisation and your clients, need-to-know. Never public - and not to the press."))
    items.append(g_eq("TLP for Kestrel's indicators", a.get("tlp_out"), TLP[1], 10, "GREEN lets the whole community pass it on, but not publicly."))
    items.append(g_keywords("Intel note", a.get("note"), [["financ", "money", "invoice", "fraud"], ["phish", "mfa", "push"], ["ransom", "data theft", "steal", "return"]], 15,
                            "Who they are (financially motivated), how they got in (phishing, MFA fatigue), what's next (data theft and ransomware, per the ISAC)."))
    return items, {"a5_shared_ok": set(a.get("share") or []) == SHARE_OK, "a5_tlp_ok": a.get("tlp_out") == TLP[1]}


def consequences(F):
    out = ["Kestrel's leadership has its first intel note on BRACKISH TIDE. The ISAC's warning - data theft and ransomware weeks later - is now on their radar."]
    if not F.get("a5_shared_ok"):
        out.append("The bulletin's distribution wasn't quite right. The ISAC trusts members who handle TLP correctly - Nadia will have a word.")
    return out


def story(F):
    return ["BRACKISH TIDE is mapped to ATT&CK and the Diamond Model, and Kestrel's indicators went back to the ISAC."]
