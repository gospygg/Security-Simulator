"""Act 1, beat 3 - Missed Delivery (SOC). Scope Friday's phishing wave: who got it, who clicked, who typed their password in,
who opened the ISO - and contain it. Sets: a1_isolated, a1_reset, a1_c2_blocked, a1_purged (read by beats 5 and 9)."""
import random

from .. import world as W
from ..util import F_text, F_checks, F_select, F_area, F_radio, raw, g_eq, g_checks, g_keywords, g_flag
from . import soc

META = {"id": "a1", "n": 3, "title": "Missed Delivery", "desk": "soc", "where": "SOC", "clock": "Tue 6 Oct · 08:15 CDT",
        "from": "Nadia Brennan, Security Operations Manager", "role": "SOC analyst (Tier 1)",
        "brief": "Jenny Nguyen in Customer Service just reported a suspicious e-mail: 'Missed delivery - invoice overdue'. It looks a lot like the one Rosa "
                 "clicked on Friday. Nadia wants the full scope of the phishing wave - who got it, who clicked, who gave away a password - and it contained "
                 "before it spreads any further.",
        "objectives": ["Find the phishing e-mails and who sent them", "Find out who clicked the link", "Find out who typed their password into the fake page",
                       "Find out whether anyone opened the attachment - and what it did", "Contain it", "Write the case summary"]}
NOW = W.cdt(W.TUE, "08:15")
NET = {"KST-FIN-022": "10.10.30.22"}
EXTRA = [("lnguyen", "Linh Nguyen", "Finance"), ("rpatel", "Raj Patel", "Finance"), ("ochen", "Olivia Chen", "Finance"), ("jramos", "Jose Ramos", "Dispatch"),
         ("ewhite", "Emma White", "Customer Service"), ("hkhan", "Hamid Khan", "Fleet Maintenance"), ("sgarcia", "Sofia Garcia", "Dispatch"),
         ("tmiller", "Troy Miller", "Warehouse"), ("abaker", "Alice Baker", "Customer Service"), ("dlee", "Daniel Lee", "Sales"),
         ("mreed", "Megan Reed", "Dispatch"), ("pcole", "Pete Cole", "Fleet Maintenance")]
LINK_TO = ["rdelgado", "mtorres", "dwashington", "jnguyen", "aharris", "lortega", "bfoster", "cmills", "jramos", "ewhite", "hkhan", "sgarcia", "tmiller",
           "abaker", "dlee", "mreed", "pcole"]                               # 17 got the link
ISO_TO = ["kpham", "lnguyen", "rpatel", "ochen", "tweller"]                 # 5 in Finance got the ISO
QUARANTINED = ["tweller", "lortega"]                                        # VIP protection / bulk filter caught these two
CLICKED = ["rdelgado", "mtorres", "dwashington", "jnguyen", "aharris"]
SUBMITTED = ["rdelgado", "mtorres", "dwashington"]
OPENED = ("kpham", "KST-FIN-022")
URL = f"https://{W.HARVEST_DOMAIN}/inv/INV-20417"
SUBJ = "Missed delivery - invoice INV-20417 overdue"
ISO = "Invoice_INV-20417.iso"


def _name(u):
    return W.PEOPLE.get(u, (dict((x[0], x[1]) for x in EXTRA).get(u, u),))[0]


def events(F):
    rng = random.Random(1006)
    ev = []
    t = W.cdt(W.FRI_BEFORE, "14:02")
    for i, u in enumerate(LINK_TO + ISO_TO):
        iso = u in ISO_TO
        ev.append(dict(_time=t + i * 13, index="email", sourcetype="mailgw", **{"from": W.PHISH_FROM}, sender_domain=W.PHISH_DOMAIN, src_ip=W.PHISH_SRC_IP,
                       to=f"{u}@{W.DOMAIN}", subject=SUBJ, attachment=ISO if iso else "", url="" if iso else URL,
                       action="quarantined" if u in QUARANTINED else "delivered", spf="pass", dkim="none", dmarc="none",
                       message_id=f"<{rng.randint(10**9, 10**10)}.INV20417@{W.PHISH_DOMAIN}>"))
    ev.append(dict(_time=W.cdt(W.TUE, "07:58"), index="email", sourcetype="mailgw", **{"from": f"jnguyen@{W.DOMAIN}"}, sender_domain=W.DOMAIN, src_ip="10.10.40.47",
                   to=f"phishing@{W.DOMAIN}", subject=f"FW: {SUBJ}", attachment="", url="", action="delivered", spf="pass", dkim="pass", dmarc="pass", message_id="<report-1>"))
    clicks = {"mtorres": W.cdt(W.FRI_BEFORE, "14:40"), "rdelgado": W.cdt(W.FRI_BEFORE, "15:31"), "dwashington": W.cdt(W.FRI_BEFORE, "16:05"),
              "jnguyen": W.cdt(W.MON, "09:12"), "aharris": W.cdt(W.MON, "11:47")}
    for u, tc in clicks.items():
        host = W.PEOPLE[u][3]
        ev.append(dict(_time=tc, index="proxy", sourcetype="proxy", user=u, src_host=host, method="GET", url=URL, domain=W.HARVEST_DOMAIN, dest_ip=W.HARVEST_IP,
                       status=200, bytes_out=612, category="Newly Registered Domain", action="allowed"))
        if u in SUBMITTED:
            ev.append(dict(_time=tc + 41, index="proxy", sourcetype="proxy", user=u, src_host=host, method="POST", url=f"https://{W.HARVEST_DOMAIN}/inv/login.php",
                           domain=W.HARVEST_DOMAIN, dest_ip=W.HARVEST_IP, status=302, bytes_out=1184, category="Newly Registered Domain", action="allowed"))
    # the ISO that Kim opened, Monday morning
    tk = W.cdt(W.MON, "10:14")
    host, user = OPENED[1], OPENED[0]
    for dt, proc, parent, cmd, act in [
        (0, "explorer.exe", "userinit.exe", f"Mount-DiskImage C:\\Users\\kpham\\Downloads\\{ISO}", "image mounted as E:"),
        (9, "cmd.exe", "explorer.exe", "cmd.exe /c start /min rundll32.exe E:\\data\\tide.dll,Start", "process created (from Invoice_INV-20417.lnk)"),
        (10, "rundll32.exe", "cmd.exe", "rundll32.exe E:\\data\\tide.dll,Start", "process created"),
        (14, "rundll32.exe", "cmd.exe", f"network connection to {W.C2_IP}:80 ({W.C2_DOMAIN})", "network connection"),
        (16, "rundll32.exe", "cmd.exe", "C:\\Users\\kpham\\AppData\\Roaming\\TideSync\\tide.dll copied; HKCU\\...\\Run\\TideSync added", "persistence")]:
        ev.append(dict(_time=tk + dt, index="edr", sourcetype="edr", host=host, user=user, process=proc, parent=parent, cmdline=cmd, event=act,
                       severity="medium" if proc == "rundll32.exe" else "info", action="detected - not blocked" if proc == "rundll32.exe" else "allowed"))
    ev.append(dict(_time=tk + 15, index="proxy", sourcetype="proxy", user=user, src_host=host, method="POST", url=f"http://{W.C2_DOMAIN}/api/v2/sync",
                   domain=W.C2_DOMAIN, dest_ip=W.C2_IP, status=200, bytes_out=212, category="Uncategorized", action="allowed"))
    c = tk + 75
    while c < NOW:
        ev.append(dict(_time=c, index="proxy", sourcetype="proxy", user=user, src_host=host, method="POST", url=f"http://{W.C2_DOMAIN}/api/v2/sync",
                       domain=W.C2_DOMAIN, dest_ip=W.C2_IP, status=200, bytes_out=212, category="Uncategorized", action="allowed"))
        hour = int(((c - 5 * 3600) % 86400) // 3600)                       # Houston time
        c += 60 + rng.uniform(-3, 3) if 7 <= hour < 18 else 1800            # about once a minute while Kim's laptop is awake; it sleeps overnight
    # everybody else's ordinary browsing and mail
    sites = [("outlook.office.com", "Business"), ("kestrel.sharepoint.example", "Business"), ("weather.example", "News"), ("maps.example", "Travel"),
             ("dispatchpro.example", "Business"), ("news.example", "News"), ("fuelprices.example", "Business")]
    users = list(W.PEOPLE) + [e[0] for e in EXTRA]
    for _ in range(420):
        u = rng.choice(users)
        tt = NOW - rng.randint(0, 5 * 86400)
        dom, cat = rng.choice(sites)
        ev.append(dict(_time=tt, index="proxy", sourcetype="proxy", user=u, src_host=W.PEOPLE.get(u, ("", "", "", f"KST-PC-{rng.randint(100, 199)}"))[3],
                       method="GET", url=f"https://{dom}/", domain=dom, dest_ip=f"198.51.100.{rng.randint(150, 199)}", status=200, bytes_out=rng.randint(400, 3000),
                       category=cat, action="allowed"))
    for _ in range(160):
        a, b = rng.sample(users, 2)
        ev.append(dict(_time=NOW - rng.randint(0, 5 * 86400), index="email", sourcetype="mailgw", **{"from": f"{a}@{W.DOMAIN}"}, sender_domain=W.DOMAIN,
                       src_ip="10.10.1.25", to=f"{b}@{W.DOMAIN}", subject=rng.choice(["Pickup confirmation", "Re: route change", "Timesheet reminder",
                                                                                     "Lunch?", "Q4 lane rates", "Driver schedule"]),
                       attachment="", url="", action="delivered", spf="pass", dkim="pass", dmarc="pass", message_id="<int>"))
    for e in ev:
        raw(e)
    ev.sort(key=lambda e: e["_time"])
    return ev


_EV = {}


def ev_cached(F):
    if "x" not in _EV:
        _EV["x"] = events(F)
    return _EV["x"]


INTEL = {W.PHISH_DOMAIN: ("BRACKISH TIDE", "TLP:AMBER", f"{W.ISAC}, bulletin GCML-2026-114", "Look-alike sender domain used in 'missed delivery invoice' phishing."),
         W.PHISH_FROM: ("BRACKISH TIDE", "TLP:AMBER", f"{W.ISAC}, bulletin GCML-2026-114", "Sender address of the invoice phishing."),
         W.HARVEST_DOMAIN: ("BRACKISH TIDE", "TLP:AMBER", f"{W.ISAC}, bulletin GCML-2026-114", "Credential-harvesting page imitating a document portal."),
         W.HARVEST_IP: ("BRACKISH TIDE", "TLP:AMBER", f"{W.ISAC}, bulletin GCML-2026-114", "Hosts the credential-harvesting page."),
         W.C2_DOMAIN: ("BRACKISH TIDE", "TLP:AMBER", f"{W.ISAC}, bulletin GCML-2026-117", "Command-and-control for the group's 'TideSync' loader (tide.dll). "
                                                                                          "HTTP POST check-ins to /api/v2/sync about once a minute."),
         W.C2_IP: ("BRACKISH TIDE", "TLP:AMBER", f"{W.ISAC}, bulletin GCML-2026-117", "Command-and-control server for TideSync."),
         W.MFA_IP: ("BRACKISH TIDE", "TLP:AMBER", f"{W.ISAC}, bulletin GCML-2026-114", "MFA-fatigue infrastructure (seen Monday at Kestrel).")}
ACTIONS = [
    ("purge", "Search and purge the phishing e-mails from every mailbox", "Removes every copy of the message - read or not - from all Kestrel mailboxes."),
    ("block_sender", f"Block the sender domain {W.PHISH_DOMAIN} at the mail gateway", "Stops any more mail from that domain."),
    ("block_iso", "Block .iso, .img and .vhd attachments at the mail gateway", "Disk-image attachments are stripped from all inbound mail."),
    ("block_harvest", f"Block {W.HARVEST_DOMAIN} at the web proxy", "Nobody can reach the fake login page any more."),
    ("block_c2", f"Block {W.C2_DOMAIN} and {W.C2_IP} at the proxy and firewall", "Cuts the loader's command-and-control channel for every host."),
    ("isolate", "Isolate KST-FIN-022 with EDR", "Kim's laptop is cut off the network except for the EDR console."),
    ("reset", "Reset passwords and revoke sessions for everyone who entered credentials", "Forces new passwords for the users who submitted the fake login form."),
    ("nrd", "Block the 'Newly Registered Domain' category at the proxy", "Sites registered in the last 30 days are blocked for everyone."),
    ("reimage_all", "Reimage every laptop that received the e-mail", "22 laptops wiped and rebuilt."),
    ("disable_all", "Disable every recipient's account until further notice", "22 people can't work."),
]
REPORT = [
    F_text("sender", "Sender address of the phishing e-mails", "address"),
    F_select("delivered", "How many of the phishing e-mails were delivered to an inbox (not quarantined)?", ["17", "20", "22", "24"]),
    F_checks("clicked", "Who clicked the link? (Select all that apply)", [(u, f"{u} - {_name(u)}") for u in sorted(LINK_TO)], cols=2),
    F_checks("submitted", "Who typed their password into the fake page? (Select all that apply)", [(u, f"{u} - {_name(u)}") for u in sorted(LINK_TO)], cols=2),
    F_text("host", "Which host ran the attachment's payload?", "host name"),
    F_radio("technique", "What does the ISO attachment do, and why do attackers use it?", [
        "It's an HTML file that rebuilds the malware inside the browser from JavaScript, so the mail gateway only ever sees a web page (HTML smuggling).",
        "It's a disk image: opening it mounts a drive, and a shortcut on it runs a DLL with rundll32. Files inside an ISO lose Mark-of-the-Web, so no warnings.",
        "It's a macro-enabled Office document: when the user clicks Enable Content, a VBA macro runs PowerShell that downloads the payload.",
        "It exploits a flaw in Outlook's preview pane, so the payload runs as soon as the e-mail is selected, without the user opening anything."]),
    F_area("summary", "Case summary - for Nadia", "Who sent it, who's affected, what the attachment did, what you contained."),
]
KEYS = {f["id"] for f in REPORT}
REQUIRED = ["purge", "block_sender", "block_iso", "block_harvest", "block_c2", "isolate", "reset"]


def _context(d):
    F = d["flags"]
    lines = []
    if F.get("phish_lead"):
        lines.append(["From Monday's service desk call", "Rosa Delgado clicked a 'missed delivery invoice' link on Friday afternoon - the page was blank."])
    lines.append(["Monday's case", "BT-001: MFA fatigue from 203.0.113.47 against rdelgado, mtorres and dwashington. "
                                   + ("Their MFA was re-registered with number matching." if F.get("warned_targets") else "")])
    lines.append(["Already reset", "rdelgado (Monday)" if F.get("reset") else "Nobody yet"])
    return {"title": "Case BT-001 so far", "text": "What the case file already has:", "rows": lines}


def view(st, F, d):
    a = {"id": "ALR-20261006-0117", "title": "User-reported phishing: 'Missed delivery - invoice INV-20417 overdue'", "severity": "Medium",
         "time": W.cdt(W.TUE, "07:58"), "rule": "Phishing mailbox - user report", "user": "jnguyen",
         "detail": "Jenny Nguyen forwarded a suspicious e-mail to phishing@kestrel.example. It claims a delivery invoice is overdue and links to a document portal."}
    idx = "index=email (mail gateway) · index=proxy (web proxy) · index=edr (endpoint detections)"
    return soc.desk(st, a, [["Reported by", "jnguyen (Customer Service)"], ["Subject", SUBJ], ["Now", "2026-10-06 13:15:00 UTC (08:15 CDT)"], ["Log sources", idx]],
                    _context(d), idx, "index=email subject=\"*INV-20417*\"", ACTIONS, REPORT, hint="index=proxy domain=* | stats count by domain", days=7)


def _outcome(a):
    return {"purge": "20 delivered copies purged (15 had been opened). The 2 quarantined copies were deleted too.", "block_sender": f"{W.PHISH_DOMAIN} blocked at the gateway.",
            "block_iso": "Disk-image attachments (.iso, .img, .vhd) are now stripped from inbound mail.",
            "block_harvest": f"{W.HARVEST_DOMAIN} blocked at the proxy.", "block_c2": f"{W.C2_DOMAIN} and {W.C2_IP} blocked. KST-FIN-022's check-ins start failing at 08:31.",
            "isolate": "KST-FIN-022 isolated at 08:32 CDT. EDR keeps a copy of its last two hours of network traffic.",
            "reset": "Passwords reset and sessions revoked for " + ", ".join(SUBMITTED) + ".",
            "nrd": "'Newly Registered Domain' category blocked for all users.", "reimage_all": "22 reimage tickets opened. IT Ops asks why.",
            "disable_all": "22 accounts disabled. The phones start ringing."}[a]


def act(st, op, body, F, d):
    return soc.act(st, op, body, lambda: ev_cached(F), NOW, INTEL, ACTIONS, _outcome, KEYS, days=7)


def grade(st, F):
    a = st.get("answers") or {}
    acts = set(st.get("actions") or [])
    items = [g_eq("Sender address", a.get("sender"), W.PHISH_FROM, 8, f"{W.PHISH_FROM} - '{W.PHISH_DOMAIN}' is one letter short of a real-looking Kestrel domain."),
             g_eq("E-mails delivered", a.get("delivered"), "20", 6, "22 were sent; the gateway quarantined 2 (tweller and lortega). A search on the subject also finds Jenny's own report forwarding it - that one doesn't count."),
             g_checks("Who clicked", a.get("clicked"), CLICKED, LINK_TO, 10, "Proxy GETs to the fake portal: " + ", ".join(CLICKED) + "."),
             g_checks("Who gave away a password", a.get("submitted"), SUBMITTED, LINK_TO, 12, "A POST to /inv/login.php means the form was submitted: "
                      + ", ".join(SUBMITTED) + ". jnguyen and aharris only looked."),
             g_eq("Host that ran the payload", a.get("host"), OPENED[1], 8, "EDR: Kim Pham mounted the ISO on KST-FIN-022 on Monday at 10:14 CDT."),
             g_eq("What the ISO does", a.get("technique"), REPORT[5]["options"][1], 6, "ISO/LNK delivery is a classic Mark-of-the-Web bypass.")]
    per = round(36 / len(REQUIRED), 1)
    why = {"purge": "Fifteen people had opened it - and the rest still could.", "block_sender": "Stops round two from the same domain.",
           "block_iso": "Kestrel doesn't need disk images by e-mail; blocking them closes this whole technique.",
           "block_harvest": "Others could still give their password away.", "block_c2": "Cuts the loader off from its operators - on any host it might be on.",
           "isolate": "KST-FIN-022 is running BRACKISH TIDE's loader right now.", "reset": "Three passwords are in the attacker's hands."}
    for k in REQUIRED:
        items.append((next(x[1] for x in ACTIONS if x[0] == k), per if k in acts else 0, per, why[k]))
    items.append(("Newly registered domains blocked (good extra)", 3 if "nrd" in acts else 0, 3, "Both attacker domains were days old - this category would have stopped the clicks."))
    over = [k for k in ("reimage_all", "disable_all") if k in acts]
    items.append(("Kept the response in proportion", 0 if over else 5, 5, "Wiping or disabling 22 people who only received an e-mail does more harm than the attack." if over else ""))
    items.append(g_keywords("Case summary", a.get("summary"), [W.PHISH_DOMAIN, ["kst-fin-022", "kpham"], ["password", "credential"], ["isolat", "contain"]], 6,
                            "Name the sender, the infected host, the stolen passwords and what you contained."))
    flags = {"a1_isolated": "isolate" in acts, "a1_reset": "reset" in acts, "a1_c2_blocked": "block_c2" in acts, "a1_purged": "purge" in acts,
             "a1_iso_blocked": "block_iso" in acts}
    return items, flags


def consequences(F):
    out = []
    if F.get("a1_isolated"):
        out.append("KST-FIN-022 went dark at 08:32. EDR kept its last two hours of network traffic - the packet team will want it.")
    else:
        out.append("KST-FIN-022 is still on the network, still checking in with BRACKISH TIDE every minute.")
    if not F.get("a1_reset"):
        out.append("mtorres and dwashington still have the passwords they typed into the fake page. So does BRACKISH TIDE.")
    if not F.get("a1_c2_blocked"):
        out.append("cdn-sync.example isn't blocked. If the loader is anywhere else, it can still phone home.")
    return out


def story(F):
    return ["Friday's phishing: 22 sent, 3 passwords given away, one laptop (KST-FIN-022) running BRACKISH TIDE's loader.",
            "KST-FIN-022 " + ("was isolated on Tuesday morning." if F.get("a1_isolated") else "was left on the network."),
            "The three exposed passwords " + ("were reset." if F.get("a1_reset") else "were not reset.")]


def mentor(st, F):
    return ("Searches run: " + (" || ".join(st.get("history", [])[-5:]) or "none") + "\nResponse actions taken: " + (", ".join(st.get("actions", [])) or "none"))
