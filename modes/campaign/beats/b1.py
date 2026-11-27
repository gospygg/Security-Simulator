"""Act 2, beat 11 - Roasting (threat hunt, SOC desk). A hypothesis-driven hunt through ten days of Windows security and Sysmon logs:
Kerberoasting from KST-FIN-022, a cracked service account used against the file server, scheduled-task persistence and a rogue account.
Reads: a7_foothold (an extra infected host, KST-FLT-031), a7_webshell/a7_rebuilt/a7_rotated (LDAP binds from the VPN appliance).
Sets: b1_c2_blocked, b1_svc_reset, b1_rogue_disabled."""
import random

from .. import world as W
from ..util import F_text, F_checks, F_select, F_radio, F_area, raw, g_eq, g_checks, g_keywords
from . import soc

META = {"id": "b1", "n": 11, "title": "Roasting", "desk": "soc", "where": "SOC - threat hunting", "clock": "Mon 12 Oct · 09:00 CDT",
        "from": "Nadia Brennan, Security Operations Manager", "role": "Threat hunter",
        "brief": "A quiet weekend - too quiet. The ISAC's latest bulletin says TideSync's operators move fast once they're in: they Kerberoast service "
                 "accounts, crack the weak ones and plant scheduled tasks named to look like Windows maintenance. Nadia's hypothesis: 'They did that here, "
                 "and we haven't seen it.' Prove it or rule it out.",
        "objectives": ["Look for Kerberoasting: a burst of RC4 service-ticket requests", "Find which service accounts were targeted - and which one was used",
                       "Find scheduled tasks that shouldn't exist", "Find accounts that shouldn't exist", "Find where the tasks call home",
                       "Contain what you can, and hand the rest to IR"]}
NOW = W.cdt(W.MON2, "09:00")
SPNS = {"svc_routemaster": "HTTP/routemaster.kestrel.example", "svc_backup": "backup/bkp01.kestrel.example", "svc_sqlrpt": "MSSQLSvc/sql01.kestrel.example:1433",
        "svc_print": "PRINT/prn-wh-01.kestrel.example", "svc_scan": "HTTP/scan01.kestrel.example"}
HOSTS = {"KST-DSP-114": "10.10.20.14", "KST-DSP-109": "10.10.20.9", "KST-FIN-022": "10.10.30.22", "KST-FIN-031": "10.10.30.31", "KST-CSR-047": "10.10.40.47",
         "KST-WH-012": "10.10.50.12", "KST-FLT-031": "10.10.60.31", "KST-HR-008": "10.10.70.8", "KST-SAL-019": "10.10.80.19", "FS01": "10.10.1.20",
         "BKP01": "10.10.1.30", "SQL01": "10.10.1.40", "APP01": "10.10.1.50", "PRN-WH-01": "10.10.50.9"}
TASK = "\\Microsoft\\Windows\\TideSync\\Update"
TASK_CMD = "rundll32.exe C:\\ProgramData\\TideSync\\tide.dll,Start"


def infected(F):
    return ["FS01", "KST-FIN-022"] + (["KST-FLT-031"] if F.get("a7_foothold") else [])


def events(F):
    rng = random.Random(1012)
    ev = []
    t0 = NOW - 10 * 86400

    def add(**kw):
        ev.append(kw)
    # ordinary Kerberos: AES service tickets from all over
    users = ["rdelgado", "mtorres", "kpham", "jnguyen", "aharris", "cmills", "bfoster", "lortega", "dwashington", "tweller"]
    for _ in range(520):
        h = rng.choice([h for h in HOSTS if h.startswith("KST")])
        add(_time=t0 + rng.randint(0, 10 * 86400), index="wineventlog", sourcetype="WinEventLog:Security", host="DC01", EventCode=4769,
            Account_Name=rng.choice(users), Service_Name=rng.choice(["routemaster$", "sql01$", "fs01$", "app01$", "krbtgt"]), Client_Address=HOSTS[h],
            Ticket_Encryption_Type="0x12", Result="0x0")
    # the legacy label printer genuinely needs RC4 - one SPN, every few hours, from one known host (a distractor)
    t = t0
    while t < NOW:
        add(_time=t, index="wineventlog", sourcetype="WinEventLog:Security", host="DC01", EventCode=4769, Account_Name="svc_print",
            Service_Name="svc_print", Client_Address=HOSTS["PRN-WH-01"], Ticket_Encryption_Type="0x17", Result="0x0")
        t += 4 * 3600 + rng.randint(-200, 200)
    # Kerberoasting from KST-FIN-022, Monday night (TideSync's operators, as kpham)
    tr = W.cdt(W.MON, "21:42", 6)
    for k, svc in enumerate(W.ROASTED):
        add(_time=tr + k * 3, index="wineventlog", sourcetype="WinEventLog:Security", host="DC01", EventCode=4769, Account_Name="kpham",
            Service_Name=svc, Client_Address=W.FIN022[1], Ticket_Encryption_Type="0x17", Result="0x0")
    # local persistence on KST-FIN-022
    add(_time=W.cdt(W.MON, "22:05"), index="wineventlog", sourcetype="WinEventLog:Security", host="KST-FIN-022", EventCode=4698, Account_Name="kpham",
        Task_Name=TASK, Task_Command=TASK_CMD, Trigger="every 4 hours")
    # svc_backup (cracked) against the file server and the directory
    add(_time=W.cdt(W.TUE, "03:12", 30), index="wineventlog", sourcetype="WinEventLog:Security", host="FS01", EventCode=4624, Account_Name="svc_backup",
        Logon_Type=3, Source_Network_Address=W.FIN022[1], Workstation_Name="KST-FIN-022")
    add(_time=W.cdt(W.TUE, "03:13", 4), index="wineventlog", sourcetype="WinEventLog:Security", host="FS01", EventCode=4698, Account_Name="svc_backup",
        Task_Name=TASK, Task_Command=TASK_CMD, Trigger="every 4 hours")
    add(_time=W.cdt(W.TUE, "03:20", 11), index="wineventlog", sourcetype="WinEventLog:Security", host="DC01", EventCode=4720, Account_Name="svc_backup",
        Target_Account=W.ROGUE, Target_OU="OU=Service Accounts,DC=kestrel,DC=example", Description="Print spooler service")
    for g in ("VPN-Users", "Remote Desktop Users"):
        add(_time=W.cdt(W.TUE, "03:21", 2), index="wineventlog", sourcetype="WinEventLog:Security", host="DC01", EventCode=4728 if g == "VPN-Users" else 4732,
            Account_Name="svc_backup", Target_Account=W.ROGUE, Group_Name=g)
    # svc_backup's normal life: nightly batch logons from BKP01
    for dd in range(10):
        add(_time=W.cdt(W.FRI_BEFORE, "01:00") + dd * 86400, index="wineventlog", sourcetype="WinEventLog:Security", host="FS01", EventCode=4624,
            Account_Name="svc_backup", Logon_Type=4, Source_Network_Address=W.BKP[1], Workstation_Name="BKP01")
    # the VPN foothold reached Darius's PC
    if F.get("a7_foothold"):
        add(_time=W.cdt(W.WED, "02:29", 40), index="wineventlog", sourcetype="WinEventLog:Security", host="KST-FLT-031", EventCode=4624, Account_Name="dwashington",
            Logon_Type=10, Source_Network_Address="10.200.0.57", Workstation_Name="")
        add(_time=W.cdt(W.WED, "02:31", 15), index="wineventlog", sourcetype="WinEventLog:Security", host="KST-FLT-031", EventCode=4698, Account_Name="dwashington",
            Task_Name=TASK, Task_Command=TASK_CMD, Trigger="every 4 hours")
    # the VPN appliance's LDAP bind account, used at night from the appliance
    if F.get("a7_webshell"):
        for k in range(6):
            ok = not F.get("a7_rotated") and not F.get("a7_rebuilt")
            add(_time=W.cdt(W.WED, "16:40") + k * 7 * 3600, index="wineventlog", sourcetype="WinEventLog:Security", host="DC01",
                EventCode=4624 if ok else 4625, Account_Name="svc_sgldap", Logon_Type=3, Source_Network_Address="10.10.0.2", Workstation_Name="SG-HOU-01")
    # ordinary scheduled-task creation (software updaters)
    for name, host in [("\\GoogleUpdateTaskMachineUA", "KST-SAL-019"), ("\\Microsoft\\Office\\Office Automatic Updates 2.0", "KST-HR-008"),
                       ("\\Adobe Acrobat Update Task", "KST-CSR-047")]:
        add(_time=t0 + rng.randint(0, 9 * 86400), index="wineventlog", sourcetype="WinEventLog:Security", host=host, EventCode=4698, Account_Name="SYSTEM",
            Task_Name=name, Task_Command="(installer)", Trigger="daily")
    # Sysmon network connections: the tasks phoning home every 4 hours
    for h in infected(F):
        start = {"FS01": W.cdt(W.TUE, "03:15"), "KST-FIN-022": W.cdt(W.MON, "22:06"), "KST-FLT-031": W.cdt(W.WED, "02:33")}[h]
        stop = W.cdt(W.TUE, "08:32") if h == "KST-FIN-022" else NOW
        t = start
        while t < stop:
            add(_time=t, index="sysmon", sourcetype="sysmon", host=h, EventID=3, Image="C:\\Windows\\System32\\rundll32.exe", DestinationHostname=W.C2B_DOMAIN,
                DestinationIp=W.C2B_IP, DestinationPort=443, User="NT AUTHORITY\\SYSTEM")
            t += 4 * 3600 + rng.randint(-60, 60)
    for _ in range(300):
        h = rng.choice(list(HOSTS))
        add(_time=t0 + rng.randint(0, 10 * 86400), index="sysmon", sourcetype="sysmon", host=h, EventID=3,
            Image=rng.choice(["C:\\Program Files\\Microsoft Office\\root\\Office16\\OUTLOOK.EXE", "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
                              "C:\\Windows\\System32\\svchost.exe"]), DestinationHostname=rng.choice(["outlook.office.example", "kestrel.sharepoint.example", "update.example"]),
            DestinationIp=f"198.51.100.{rng.randint(150, 199)}", DestinationPort=443, User="KESTREL\\user")
    for _ in range(260):
        h = rng.choice([h for h in HOSTS if h.startswith("KST")])
        add(_time=t0 + rng.randint(0, 10 * 86400), index="wineventlog", sourcetype="WinEventLog:Security", host=rng.choice(["FS01", "APP01", "SQL01"]), EventCode=4624,
            Account_Name=rng.choice(users), Logon_Type=3, Source_Network_Address=HOSTS[h], Workstation_Name=h)
    for e in ev:
        raw(e)
    ev.sort(key=lambda e: e["_time"])
    return ev


_EV = {}


def ev_cached(F):
    k = (bool(F.get("a7_foothold")), bool(F.get("a7_webshell")), bool(F.get("a7_rotated")), bool(F.get("a7_rebuilt")))
    if k not in _EV:
        _EV[k] = events(F)
    return _EV[k]


INTEL = {W.C2B_DOMAIN: ("BRACKISH TIDE", "TLP:AMBER", f"{W.ISAC}, bulletin GCML-2026-123", "TideSync's fallback command-and-control, used by scheduled tasks "
                                                                                          "every 4 hours over HTTPS once the primary C2 is blocked."),
         W.C2B_IP: ("BRACKISH TIDE", "TLP:AMBER", f"{W.ISAC}, bulletin GCML-2026-123", f"Hosts {W.C2B_DOMAIN}.")}
ACTIONS = [
    ("block", f"Block {W.C2B_DOMAIN} and {W.C2B_IP} at the proxy and firewall", "Cuts the scheduled tasks off from their command-and-control."),
    ("reset_backup", "Reset svc_backup's password now (a long random one)", "The backup job is updated with the new password; nightly backups keep running."),
    ("disable_rogue", f"Disable {W.ROGUE}", "The account can't log on - it stays in the directory as evidence."),
    ("ir", "Open IR case BT-002 and hand over the hunt findings", "The IR lead gets your timeline, the infected hosts and the accounts involved."),
    ("rebuild_dcs", "Rebuild both domain controllers from scratch tonight", "Every Kestrel system loses authentication for the evening."),
    ("disable_svc", "Disable every service account in the domain", "Routing, backups, SQL reports and printing all stop."),
]
REQUIRED = ["block", "reset_backup", "disable_rogue", "ir"]
REPORT = [
    F_text("client", "Which client address requested RC4 tickets for several service accounts in a burst?", "IP or host"),
    F_checks("roasted", "Which service accounts were roasted? (Select all that apply)", [(s, s) for s in SPNS]),
    F_select("used", "Which roasted account did the attacker later log on with?", list(SPNS)),
    F_checks("tasks", "On which hosts was the TideSync scheduled task created? (Select all that apply)",
             [(h, h) for h in ["DC01", "FS01", "BKP01", "KST-FIN-022", "KST-FLT-031", "KST-DSP-114", "KST-SAL-019"]], cols=2),
    F_text("rogue", "Which account was created that shouldn't exist?", "account name"),
    F_select("creator", "Which account created it?", ["Administrator", "svc_backup", "kpham", "SYSTEM"]),
    F_text("c2", "Where do the scheduled tasks call home? (domain)", "domain"),
    F_radio("why", "Why could the attacker crack a service account's password offline?", [
        "The RC4 ticket is encrypted with the account's password hash, so guesses can be tested offline",
        "The domain controller sends the service's password in clear text inside the ticket",
        "Kerberos tickets carry the service password Base64-encoded, so it just needs decoding",
        "RC4 is a hashing algorithm, so the ticket itself is the password hash, ready to reuse"]),
    F_area("summary", "Hunt findings - for the IR lead", "Hypothesis, what you found, where, and what's still open."),
]
KEYS = {f["id"] for f in REPORT}


def view(st, F, d):
    a = {"id": "HUNT-2026-007", "title": "Hunt: Kerberoasting and scheduled-task persistence (TideSync TTPs)", "severity": "Medium", "time": NOW,
         "rule": "Hypothesis-driven hunt (no alert)", "user": "-",
         "detail": "Hypothesis: after the loader ran on KST-FIN-022 (5-6 Oct), its operators requested RC4 service tickets for service accounts, cracked one, "
                   "and used it to plant scheduled tasks and accounts. No alert has fired for any of this - you're looking for it."}
    idx = "index=wineventlog (Windows Security: 4624 logon, 4698 task created, 4720 user created, 4728/4732 group add, 4769 service ticket) · index=sysmon (network connections)"
    return soc.desk(st, a, [["Hunt window", "Fri 2 Oct - Mon 12 Oct (10 days)"], ["Ticket encryption", "0x12 = AES-256 (normal) · 0x17 = RC4 (old, crackable)"],
                            ["Log sources", idx]],
                    {"title": "From the ISAC (GCML-2026-123)", "text": "TideSync operators, once inside:", "rows": [
                        ["Kerberoasting", "RC4 ticket requests for every SPN they can find, minutes after landing"],
                        ["Persistence", "Scheduled tasks under \\Microsoft\\Windows\\ with a maintenance-sounding name"],
                        ["Accounts", "A new service-looking account, added to VPN and remote-access groups"]]},
                    idx, "index=wineventlog EventCode=4769 Ticket_Encryption_Type=0x17", ACTIONS, REPORT,
                    hint="index=wineventlog EventCode=4769 Ticket_Encryption_Type=0x17 | stats count dc(Service_Name) by Client_Address", days=10)


def _outcome(a):
    return {"block": f"{W.C2B_DOMAIN} and {W.C2B_IP} blocked. The tasks' next check-ins will fail.", "reset_backup": "svc_backup has a new 32-character password. Tonight's backup job is updated.",
            "disable_rogue": f"{W.ROGUE} disabled. It stays in the directory for the investigation.", "ir": "IR case BT-002 opened with your findings.",
            "rebuild_dcs": "Both DCs scheduled for rebuild. Mike Tran asks what evidence says the DCs are compromised.", "disable_svc": "Every service account disabled. Backups, routing and printing stop."}[a]


def act(st, op, body, F, d):
    return soc.act(st, op, body, lambda: ev_cached(F), NOW, INTEL, ACTIONS, _outcome, KEYS, days=10)


def grade(st, F):
    a = st.get("answers") or {}
    acts = set(st.get("actions") or [])
    inf = infected(F)
    items = [g_eq("The roasting client", a.get("client"), W.FIN022[1], 8, f"{W.FIN022[1]} (KST-FIN-022), Monday 21:42 CDT: three RC4 requests in six seconds.",
                  alts=[W.FIN022[0]]),
             g_checks("Roasted accounts", a.get("roasted"), W.ROASTED, list(SPNS), 10, "svc_routemaster, svc_backup and svc_sqlrpt. svc_print's RC4 tickets come from "
                      "the label printer every four hours - a legacy device, not an attack."),
             g_eq("Account used afterwards", a.get("used"), "svc_backup", 8, "4624 on FS01 at 03:12 Tuesday - from KST-FIN-022, not from BKP01 like every other night."),
             g_checks("Hosts with the task", a.get("tasks"), inf, ["DC01", "FS01", "BKP01", "KST-FIN-022", "KST-FLT-031", "KST-DSP-114", "KST-SAL-019"], 10,
                      "EventCode 4698 with TideSync in the name: " + ", ".join(inf) + "."),
             g_eq("Rogue account", a.get("rogue"), W.ROGUE, 7, "4720 on DC01, Tuesday 03:20, then added to VPN-Users and Remote Desktop Users."),
             g_eq("Who created it", a.get("creator"), "svc_backup", 5, "A backup account creating users is a misdelegated permission - Act 2 comes back to it."),
             g_eq("Fallback C2", a.get("c2"), W.C2B_DOMAIN, 7, "Sysmon network connections from rundll32 every four hours."),
             g_eq("Why roasting works", a.get("why"), REPORT[7]["options"][0], 8, "The ticket is encrypted with the account's key; crack it offline, no lockouts.")]
    per = round(28 / len(REQUIRED), 1)
    why = {"block": "The tasks are still calling home.", "reset_backup": "The attacker knows svc_backup's password.", "disable_rogue": "A backdoor account with VPN access.",
           "ir": "Persistence on several hosts is an incident, not just a hunt finding."}
    for k in REQUIRED:
        items.append((next(x[1] for x in ACTIONS if x[0] == k), per if k in acts else 0, per, why[k]))
    bad = [k for k in ("rebuild_dcs", "disable_svc") if k in acts]
    items.append(("Kept the response in proportion", 0 if bad else 4, 4, "No evidence touches the DCs' integrity, and disabling every service account breaks the business." if bad else ""))
    items.append(g_keywords("Hunt findings", a.get("summary"), [["kerberoast", "rc4", "4769"], ["svc_backup"], ["scheduled task", "4698", "tidesync"], [W.ROGUE]], 5, ""))
    return items, {"b1_c2_blocked": "block" in acts, "b1_svc_reset": "reset_backup" in acts, "b1_rogue_disabled": "disable_rogue" in acts}


def consequences(F):
    out = ["The hypothesis held: BRACKISH TIDE roasted three service accounts, cracked svc_backup and planted scheduled tasks on "
           + ", ".join(infected(F)) + "."]
    if not F.get("b1_c2_blocked"):
        out.append(f"{W.C2B_DOMAIN} isn't blocked - the tasks keep checking in every four hours.")
    if not F.get("b1_rogue_disabled"):
        out.append(f"{W.ROGUE} still works, and it's in VPN-Users.")
    out.append("Next: find every host with the task - not just the ones these logs cover.")
    return out


def story(F):
    return ["Kerberoasting found: svc_backup cracked; TideSync tasks on " + ", ".join(infected(F)) + f"; rogue account {W.ROGUE}."]


def mentor(st, F):
    return ("Searches run: " + (" || ".join(st.get("history", [])[-5:]) or "none") + "\nResponse actions taken: " + (", ".join(st.get("actions", [])) or "none"))
