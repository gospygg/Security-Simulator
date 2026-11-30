"""Help Desk - the simulated company: Harbor Point Health (a regional clinic network, ~70 staff, three sites).

One world is built for every ticket session. It holds everything a service desk touches:
  directory  users, groups, OUs, computer objects (Active Directory)
  cloud      licenses, MFA, sign-in logs, sessions, mailboxes + rules (Microsoft 365 / Entra / Exchange)
  devices    managed laptops and phones (Intune-style)
  infra      DNS zone, DHCP scopes, print server queues, servers
  endpoints  every PC's live state: network adapters, services, processes, printers, disk, apps, event log, files

Scenarios break exactly one (or a few) things in a fresh world; the player's tools read and change this state; checks read it back.
Everything is fictional. Phone numbers use the reserved 555-01xx range.
"""
import copy
import random
import time

DOMAIN = "HARBORPOINT"
FQDN = "harborpoint.local"
MAIL = "harborpointhealth.org"
COMPANY = "Harbor Point Health"

SITES = {
    "Main Campus": {"code": "MAIN", "net": "10.20.10", "gw": "10.20.10.1", "dns": ["10.20.1.10", "10.20.1.11"], "dhcp": "DC01", "ou": "Main Campus"},
    "Bayside Clinic": {"code": "BAY", "net": "10.30.10", "gw": "10.30.10.1", "dns": ["10.30.1.10", "10.20.1.10"], "dhcp": "DC02", "ou": "Bayside"},
    "Westgate Clinic": {"code": "WEST", "net": "10.40.10", "gw": "10.40.10.1", "dns": ["10.40.1.10", "10.20.1.10"], "dhcp": "DC03", "ou": "Westgate"},
}
DEPTS = {  # dept: (titles, resource groups everyone in the dept gets)
    "Nursing": (["Registered Nurse", "Charge Nurse", "Medical Assistant", "LPN"], ["GRP-Nursing", "FS-Clinical-RW"]),
    "Front Desk": (["Patient Access Rep", "Front Desk Coordinator", "Scheduler"], ["GRP-FrontDesk", "FS-Shared-RW"]),
    "Billing": (["Billing Specialist", "Coding Specialist", "Claims Analyst"], ["GRP-Billing", "FS-Billing-RW"]),
    "Pharmacy": (["Pharmacist", "Pharmacy Technician"], ["GRP-Pharmacy", "FS-Clinical-RW"]),
    "Radiology": (["Radiology Technologist", "Imaging Coordinator"], ["GRP-Radiology", "FS-Clinical-RW"]),
    "HR": (["HR Generalist", "Recruiter", "Benefits Coordinator"], ["GRP-HR", "FS-HR-RW"]),
    "Finance": (["Accountant", "AP Specialist", "Payroll Specialist"], ["GRP-Finance", "FS-Finance-RW"]),
    "Physicians": (["Physician", "Nurse Practitioner", "Physician Assistant"], ["GRP-Physicians", "FS-Clinical-RW"]),
}
FIRST = ["Maria", "James", "Linda", "Robert", "Patricia", "Michael", "Jennifer", "David", "Elizabeth", "William", "Susan", "Daniel", "Jessica", "Thomas",
         "Sarah", "Kevin", "Karen", "Brian", "Nancy", "Anthony", "Lisa", "Mark", "Betty", "Steven", "Sandra", "Paul", "Ashley", "Andrew", "Kim", "Joshua",
         "Emily", "Kenneth", "Donna", "Ryan", "Michelle", "Jacob", "Carol", "Gary", "Amanda", "Nicholas", "Melissa", "Eric", "Deborah", "Jonathan",
         "Stephanie", "Larry", "Rebecca", "Justin", "Laura", "Scott", "Sharon", "Brandon", "Cynthia", "Raymond", "Kathleen", "Gregory", "Amy", "Samuel",
         "Angela", "Frank", "Priya", "Wei", "Aisha", "Mateo", "Fatima", "Hiro", "Olga", "Tomas", "Nia", "Diego"]
LAST = ["Garcia", "Johnson", "Nguyen", "Smith", "Patel", "Brown", "Martinez", "Davis", "Lopez", "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson",
        "Martin", "Lee", "Perez", "Thompson", "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker", "Young", "Allen", "King",
        "Wright", "Scott", "Torres", "Hill", "Flores", "Green", "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell", "Mitchell", "Carter", "Roberts",
        "Okafor", "Kowalski", "Haddad", "Tanaka", "Silva", "Novak", "Dubois", "Moreau", "Fischer", "Rossi", "Ivanova", "Larsen", "Murphy", "Brooks"]

# key people (fixed, so story text can name them)
FIXED = [
    # sam, first, last, dept, title, site, manager
    ("dwhitaker", "Diane", "Whitaker", "Executive", "Chief Financial Officer", "Main Campus", "rcallahan"),
    ("rcallahan", "Robert", "Callahan", "Executive", "Chief Executive Officer", "Main Campus", None),
    ("treyes", "Tasha", "Reyes", "IT", "IT Service Desk Lead", "Main Campus", "pnair"),
    ("pnair", "Prakash", "Nair", "IT", "IT Director", "Main Campus", "rcallahan"),
    ("jokafor", "Jude", "Okafor", "IT", "Systems Administrator (L3)", "Main Campus", "pnair"),
    ("lchen", "Lena", "Chen", "IT", "Security Analyst", "Main Campus", "pnair"),
    ("mhale", "Marcus", "Hale", "IT", "Network Engineer", "Main Campus", "pnair"),
    ("gbrooks", "Gloria", "Brooks", "HR", "HR Manager", "Main Campus", "rcallahan"),
    ("kdavis", "Kevin", "Davis", "Billing", "Billing Supervisor", "Main Campus", "dwhitaker"),
    ("aramirez", "Ana", "Ramirez", "Nursing", "Charge Nurse", "Bayside Clinic", "spatel"),
    ("spatel", "Sunita", "Patel", "Nursing", "Clinic Manager", "Bayside Clinic", "rcallahan"),
    ("bwright", "Ben", "Wright", "Front Desk", "Front Desk Coordinator", "Westgate Clinic", "hlarsen"),
    ("hlarsen", "Hanna", "Larsen", "Front Desk", "Clinic Manager", "Westgate Clinic", "rcallahan"),
    ("ffischer", "Frank", "Fischer", "Finance", "Controller", "Main Campus", "dwhitaker"),
]
IT_STAFF = {"treyes", "pnair", "jokafor", "lchen", "mhale"}

PROTECTED_GROUPS = {"Domain Admins", "Enterprise Admins", "Local-Admins-Workstations", "Server Operators", "Schema Admins"}
GROUPS = {
    "All Staff": "Everyone at Harbor Point Health (distribution + security)",
    "GRP-Nursing": "Nursing staff", "GRP-FrontDesk": "Front desk / patient access", "GRP-Billing": "Billing & coding", "GRP-Pharmacy": "Pharmacy",
    "GRP-Radiology": "Radiology", "GRP-HR": "Human Resources", "GRP-Finance": "Finance", "GRP-Physicians": "Physicians & providers",
    "GRP-Executives": "Executive team", "GRP-IT": "IT department",
    "FS-Shared-RW": "Read/write: \\\\fs01\\shared (S:)", "FS-Clinical-RW": "Read/write: \\\\fs01\\clinical (K:)", "FS-Billing-RW": "Read/write: \\\\fs01\\billing (B:)",
    "FS-HR-RW": "Read/write: \\\\fs01\\hr (H:) - confidential", "FS-Finance-RW": "Read/write: \\\\fs01\\finance (F:) - confidential",
    "VPN-Users": "Allowed to connect to the VPN", "SM-Billing-Inbox": "Full access: billing@ shared mailbox", "SM-FrontDesk-Bayside": "Full access: frontdesk-bayside@ shared mailbox",
    "SM-HR-Inbox": "Full access: hr@ shared mailbox",
    "Local-Admins-Workstations": "Local administrator on every workstation (IT only)", "Domain Admins": "Full control of the domain (L3 / sysadmins only)",
    "Enterprise Admins": "Full control of the forest", "Server Operators": "Log on to and manage servers",
}
SHARES = {"S:": ("\\\\fs01\\shared", "FS-Shared-RW"), "K:": ("\\\\fs01\\clinical", "FS-Clinical-RW"), "B:": ("\\\\fs01\\billing", "FS-Billing-RW"),
          "H:": ("\\\\fs01\\hr", "FS-HR-RW"), "F:": ("\\\\fs01\\finance", "FS-Finance-RW")}
PRINTERS = {  # name: site, model, location
    "MAIN-2F-HP": ("Main Campus", "HP LaserJet M611", "Main Campus, 2nd floor admin"),
    "MAIN-BILL-HP": ("Main Campus", "HP LaserJet M507", "Main Campus, Billing office"),
    "MAIN-HR-SECURE": ("Main Campus", "Xerox VersaLink C405", "Main Campus, HR (secure release)"),
    "BAY-FRONT-XER": ("Bayside Clinic", "Xerox VersaLink B405", "Bayside, front desk"),
    "BAY-NURSE-HP": ("Bayside Clinic", "HP LaserJet M404", "Bayside, nurses' station"),
    "WEST-FRONT-HP": ("Westgate Clinic", "HP LaserJet M507", "Westgate, front desk"),
    "WEST-LABEL-ZEB": ("Westgate Clinic", "Zebra ZD421 (labels)", "Westgate, specimen labels"),
}
CATALOG = [  # Software Center (approved, self-service) - name, version, size MB
    ("Adobe Acrobat Reader", "24.002", 410), ("Google Chrome", "126.0", 120), ("Zoom Workplace", "6.1", 95), ("7-Zip", "24.07", 2),
    ("Notepad++", "8.6.9", 6), ("Microsoft Visio Viewer", "16.0", 60), ("CareChart EHR Client", "11.4", 330), ("Citrix Workspace", "24.5", 140),
    ("Microsoft Power BI Desktop", "2.130", 600), ("Snagit", "2024.1", 310), ("VLC media player", "3.0.21", 40),
]
UNAPPROVED = ["PDF Super Converter FREE", "uTorrent", "TeamViewer (personal)", "CCleaner Free", "Driver Booster", "WinRAR (trial)", "AnyDesk"]
BASE_APPS = [("Microsoft 365 Apps for enterprise", "16.0"), ("Microsoft Edge", "126.0"), ("Microsoft Teams", "24165"), ("OneDrive", "24.116"),
             ("Harbor EDR Agent", "7.11"), ("CareChart EHR Client", "11.4"), ("Harbor VPN Client", "5.2"), ("Adobe Acrobat Reader", "24.002")]
SECURITY_APPS = {"Harbor EDR Agent"}
SERVICES = [  # name, display, status, start
    ("Spooler", "Print Spooler", "Running", "Automatic"), ("Dnscache", "DNS Client", "Running", "Automatic"), ("Dhcp", "DHCP Client", "Running", "Automatic"),
    ("W32Time", "Windows Time", "Running", "Manual"), ("LanmanWorkstation", "Workstation", "Running", "Automatic"),
    ("wuauserv", "Windows Update", "Running", "Manual"), ("WlanSvc", "WLAN AutoConfig", "Running", "Automatic"), ("BITS", "Background Intelligent Transfer", "Running", "Manual"),
    ("HarborEDR", "Harbor EDR Agent", "Running", "Automatic"), ("CareChartSync", "CareChart Sync Service", "Running", "Automatic"),
    ("Netlogon", "Netlogon", "Running", "Automatic"), ("gpsvc", "Group Policy Client", "Running", "Automatic"), ("Winmgmt", "Windows Management Instrumentation", "Running", "Automatic"),
    ("Audiosrv", "Windows Audio", "Running", "Automatic"), ("HarborVPN", "Harbor VPN Service", "Running", "Automatic"),
]
INTERNET = {"www.google.com": "142.250.115.104", "google.com": "142.250.115.104", "outlook.office365.com": "52.96.165.18", "portal.office.com": "52.108.8.12",
            "login.microsoftonline.com": "20.190.151.68", "www.microsoft.com": "23.45.105.66", "teams.microsoft.com": "52.112.98.50",
            "8.8.8.8": "8.8.8.8", "1.1.1.1": "1.1.1.1", "vpn.harborpointhealth.org": "203.0.113.20", "www.harborpointhealth.org": "203.0.113.10"}
INTERNAL = {  # host: ip (forward lookup zone harborpoint.local)
    "dc01": "10.20.1.10", "dc02": "10.30.1.10", "dc03": "10.40.1.10", "fs01": "10.20.1.20", "print01": "10.20.1.25", "intranet": "10.20.1.15",
    "ehr": "10.20.1.40", "ehr-db": "10.20.1.41", "pacs": "10.20.1.50", "timeclock": "10.20.1.60", "wiki": "10.20.1.16", "vpn": "10.20.1.5",
}
SERVERS = {  # name: ip, role, services
    "DC01": ("10.20.1.10", "Domain controller, DNS, DHCP (Main Campus)", [("NTDS", "Active Directory Domain Services"), ("DNS", "DNS Server"), ("DHCPServer", "DHCP Server"), ("W32Time", "Windows Time")]),
    "DC02": ("10.30.1.10", "Domain controller, DNS, DHCP (Bayside)", [("NTDS", "Active Directory Domain Services"), ("DNS", "DNS Server"), ("DHCPServer", "DHCP Server")]),
    "FS01": ("10.20.1.20", "File server", [("LanmanServer", "Server"), ("HarborEDR", "Harbor EDR Agent")]),
    "PRINT01": ("10.20.1.25", "Print server", [("Spooler", "Print Spooler"), ("HarborEDR", "Harbor EDR Agent")]),
    "EHR01": ("10.20.1.40", "CareChart EHR application server", [("CareChartApp", "CareChart Application Service"), ("W3SVC", "World Wide Web Publishing"), ("HarborEDR", "Harbor EDR Agent")]),
    "INTRANET01": ("10.20.1.15", "Intranet web server", [("W3SVC", "World Wide Web Publishing")]),
}
SSIDS = {"HPH-Corp": "corp", "HPH-Guest": "guest", "HPH-Medical-IoT": "iot"}


def _ip(rng, site, used):
    net = SITES[site]["net"]
    while True:
        ip = f"{net}.{rng.randint(50, 240)}"
        if ip not in used:
            used.add(ip)
            return ip


def _mac(rng):
    return "-".join(f"{rng.randint(0, 255):02X}" for _ in range(6)).replace(f"{0:02X}", "0A", 1)


def make_user(rng, sam, first, last, dept, title, site, manager, used_ids):
    while True:
        eid = f"HP{rng.randint(10000, 99999)}"
        if eid not in used_ids:
            used_ids.add(eid)
            break
    groups = ["All Staff"]
    if dept in DEPTS:
        groups += DEPTS[dept][1]
    elif dept == "Executive":
        groups += ["GRP-Executives", "FS-Shared-RW", "FS-Finance-RW", "VPN-Users"]
    elif dept == "IT":
        groups += ["GRP-IT", "FS-Shared-RW", "VPN-Users", "Local-Admins-Workstations"] + (["Domain Admins"] if sam in ("jokafor", "pnair") else [])
    if dept in ("Billing", "Finance", "HR", "Physicians") and rng.random() < 0.6:
        groups.append("VPN-Users")
    if dept == "Billing":
        groups.append("SM-Billing-Inbox")
    if dept == "HR":
        groups.append("SM-HR-Inbox")
    if site == "Bayside Clinic" and dept == "Front Desk":
        groups.append("SM-FrontDesk-Bayside")
    phone = f"409-555-01{rng.randint(0, 99):02d}"
    return {
        "sam": sam, "first": first, "last": last, "name": f"{first} {last}", "dept": dept, "title": title, "site": site, "manager": manager,
        "employee_id": eid, "email": f"{first.lower()}.{last.lower()}@{MAIL}", "phone": phone, "ext": str(rng.randint(2000, 4999)),
        "enabled": True, "locked": False, "bad_pw": 0, "pw_age": rng.randint(3, 80), "pw_max": 90, "must_change": False, "pw_known": True,
        "last_logon": time.time() - rng.randint(600, 60 * 60 * 30), "groups": sorted(set(groups)), "ou": f"OU=Users,OU={SITES[site]['ou']}",
        "license": "Microsoft 365 E3", "mfa": [{"type": "Authenticator app", "device": f"iPhone ({first})" if rng.random() < .5 else f"Pixel ({first})"}],
        "mfa_required": True, "signin_blocked": False, "sessions_revoked_at": 0, "computer": None, "lockout_source": None, "on_leave": False,
        "description": "",
    }


def make_computer(rng, name, user, site, kind, used_ips):
    s = SITES[site]
    ip = _ip(rng, site, used_ips)
    adapters = [{"name": "Ethernet", "desc": "Intel(R) Ethernet Connection I219-LM", "type": "wired", "enabled": True, "connected": kind == "desktop",
                 "dhcp": True, "ip": ip if kind == "desktop" else None, "mask": "255.255.255.0", "gw": s["gw"] if kind == "desktop" else None,
                 "dns": list(s["dns"]) if kind == "desktop" else [], "mac": _mac(rng), "ssid": None}]
    if kind == "laptop":
        adapters.append({"name": "Wi-Fi", "desc": "Intel(R) Wi-Fi 6E AX211 160MHz", "type": "wifi", "enabled": True, "connected": True, "dhcp": True,
                         "ip": ip, "mask": "255.255.255.0", "gw": s["gw"], "dns": list(s["dns"]), "mac": _mac(rng), "ssid": "HPH-Corp"})
    site_printers = [p for p, v in PRINTERS.items() if v[0] == site][:2]
    apps = [{"name": n, "version": v} for n, v in BASE_APPS]
    procs = [("System", 4, 0.1, 0.2), ("explorer.exe", 4120, 0.4, 95), ("svchost.exe", 1180, 0.2, 40), ("HarborEDR.exe", 2216, 0.6, 140),
             ("OUTLOOK.EXE", 6640, 0.8, 310), ("ms-teams.exe", 7124, 1.2, 420), ("msedge.exe", 8012, 1.5, 380), ("OneDrive.exe", 5300, 0.1, 60),
             ("CareChart.exe", 9100, 0.9, 290), ("spoolsv.exe", 2960, 0.0, 12), ("SearchHost.exe", 6010, 0.1, 88)]
    return {
        "name": name, "kind": kind, "site": site, "user": user, "os": "Windows 11 Enterprise 23H2 (22631.3880)", "model": "Dell OptiPlex 7010" if kind == "desktop" else "Dell Latitude 5440",
        "serial": "".join(rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ0123456789") for _ in range(7)), "ou": f"OU=Workstations,OU={s['ou']}",
        "adapters": adapters, "dns_cache": {}, "hosts": {}, "time_offset": 0, "uptime_h": rng.randint(2, 70),
        "services": {n: {"display": d, "status": st, "start": sp} for n, d, st, sp in SERVICES},
        "printers": [{"name": p, "server": "PRINT01", "default": i == 0, "queue": []} for i, p in enumerate(site_printers)] +
                    [{"name": "Microsoft Print to PDF", "server": None, "default": False, "queue": []}],
        "disk": {"size": 237.0, "free": round(rng.uniform(70, 140), 1), "temp": round(rng.uniform(0.6, 3.0), 1), "recycle": round(rng.uniform(0.0, 1.2), 1),
                 "downloads": round(rng.uniform(0.5, 4.0), 1)},
        "apps": apps, "processes": [{"name": n, "pid": p + rng.randint(0, 40) * 4, "cpu": c, "mem": m, "status": "Running", "path": "", "bad": False} for n, p, c, m in procs],
        "startup": [{"name": "Microsoft Teams", "publisher": "Microsoft", "impact": "Medium", "enabled": True},
                    {"name": "OneDrive", "publisher": "Microsoft", "impact": "Low", "enabled": True},
                    {"name": "Harbor EDR tray", "publisher": "Harbor Point Health IT", "impact": "Low", "enabled": True}],
        "drives": [], "events": [], "extensions": [{"name": "Microsoft Editor", "id": "hokifick...", "perms": "Read and change data on sites you visit (for spelling)", "enabled": True, "bad": False}],
        "bitlocker": {"on": True, "key_id": "-".join(f"{rng.randint(0, 0xFFFF):04X}" for _ in range(2)) + "...", "recovery": "-".join(f"{rng.randint(0, 999999):06d}" for _ in range(8)),
                      "prompt": False},
        "files": {"Documents": [{"name": n, "size": rng.randint(20, 900)} for n in ("Shift notes.docx", "Training checklist.xlsx", "Benefits 2026.pdf", "Contacts.xlsx")],
                  "Desktop": [{"name": "CareChart.lnk", "size": 1}, {"name": "Intranet.url", "size": 1}], "Downloads": []},
        "isolated": False, "token_groups": None, "token_stale": False, "gp_applied": [], "gp_pending": False, "pending_restart": False,
        "outlook": "ok", "vpn": {"version": "5.2", "required": "5.2", "last_error": None}, "conflict": False, "edr_scan": None, "local_admins": ["HARBORPOINT\\Local-Admins-Workstations"],
        "proxy": None,
    }


def build(seed=None):
    rng = random.Random(seed)
    w = {"t0": time.time(), "users": {}, "groups": {g: {"desc": d, "protected": g in PROTECTED_GROUPS} for g, d in GROUPS.items()},
         "computers": {}, "servers": {}, "audit": [], "signins": [], "devices": {}, "mailboxes": {}, "licenses": {"Microsoft 365 E3": {"total": 80, "used": 0},
                                                                                                                   "Microsoft 365 F3": {"total": 30, "used": 0},
                                                                                                                   "Visio Plan 2": {"total": 5, "used": 2}},
         "dns": {h: ip for h, ip in INTERNAL.items()}, "dhcp": {}, "printq": {}, "edr": {"isolated": [], "alerts": []}, "ous": [], "kb_viewed": [],
         "flags": {}}
    used_ids, used_names, used_ips = set(), set(), set()
    for sam, first, last, dept, title, site, mgr in FIXED:
        w["users"][sam] = make_user(rng, sam, first, last, dept, title, site, mgr, used_ids)
        used_names.add(sam)
    managers = {"Main Campus": ["kdavis", "gbrooks", "ffischer"], "Bayside Clinic": ["spatel"], "Westgate Clinic": ["hlarsen"]}
    for _ in range(56):
        first, last = rng.choice(FIRST), rng.choice(LAST)
        sam = (first[0] + last).lower()
        n = 2
        while sam in used_names:
            sam = (first[0] + last).lower() + str(n)
            n += 1
        used_names.add(sam)
        dept = rng.choice(list(DEPTS))
        site = rng.choices(list(SITES), weights=[5, 3, 3])[0] if dept not in ("HR", "Finance") else "Main Campus"
        mgr = {"Billing": "kdavis", "HR": "gbrooks", "Finance": "ffischer"}.get(dept) or rng.choice(managers[site])
        w["users"][sam] = make_user(rng, sam, first, last, dept, rng.choice(DEPTS[dept][0]), site, mgr, used_ids)
    # one PC per person; providers, managers, IT and execs get laptops
    for sam, u in w["users"].items():
        kind = "laptop" if u["dept"] in ("Executive", "IT", "Physicians", "Finance") or u["title"].endswith("Manager") or rng.random() < 0.15 else "desktop"
        pre = "HPH-LT-" if kind == "laptop" else "HPH-WS-"
        while True:
            name = pre + str(rng.randint(1000, 9999))
            if name not in w["computers"]:
                break
        c = make_computer(rng, name, sam, u["site"], kind, used_ips)
        u["computer"] = name
        w["computers"][name] = c
        apply_policy(w, c, initial=True)
        if kind == "laptop":
            w["devices"][name] = {"name": name, "owner": sam, "type": "Windows laptop", "os": "Windows 11 23H2", "compliance": "Compliant",
                                  "last_checkin": time.time() - rng.randint(300, 9000), "serial": c["serial"], "action": None, "encrypted": True}
        if rng.random() < 0.7 or u["dept"] in ("Executive", "IT"):
            pid = f"PH-{sam}"
            w["devices"][pid] = {"name": f"{u['first']}'s {u['mfa'][0]['device'].split(' (')[0]}", "owner": sam, "type": "Phone", "os": "iOS 17.5" if "iPhone" in u["mfa"][0]["device"] else "Android 14",
                                 "compliance": "Compliant", "last_checkin": time.time() - rng.randint(300, 20000), "serial": f"PH{rng.randint(100000, 999999)}", "action": None,
                                 "encrypted": True, "mail_profile": True}
        lic = u["license"]
        w["licenses"][lic]["used"] += 1
        w["mailboxes"][sam] = {"owner": sam, "type": "user", "rules": [], "forward_to": None, "full_access": [], "send_as": [], "auto_reply": None}
        for k in range(rng.randint(2, 5)):
            w["signins"].append(_signin(rng, sam, ok=True, hours_ago=rng.uniform(0.2, 70), site=u["site"]))
    for mb, grp, owner in (("billing", "SM-Billing-Inbox", "kdavis"), ("frontdesk-bayside", "SM-FrontDesk-Bayside", "spatel"), ("hr", "SM-HR-Inbox", "gbrooks")):
        w["mailboxes"][mb] = {"owner": owner, "type": "shared", "rules": [], "forward_to": None, "full_access": [grp], "send_as": [grp], "auto_reply": None,
                              "address": f"{mb}@{MAIL}"}
    for name, (ip, role, svcs) in SERVERS.items():
        w["servers"][name] = {"name": name, "ip": ip, "role": role, "services": {s: {"display": d, "status": "Running", "start": "Automatic"} for s, d in svcs},
                              "events": [], "time_offset": 0}
    for site, s in SITES.items():
        leases = sum(1 for c in w["computers"].values() if c["site"] == site)
        w["dhcp"][site] = {"server": s["dhcp"], "scope": f"{s['net']}.0/24", "range": f"{s['net']}.50 - {s['net']}.249", "size": 200, "leases": leases + rng.randint(20, 60),
                           "lease_hours": 8, "stale": 0, "active": True, "router": s["gw"], "dns": list(s["dns"])}
    for p, (site, model, loc) in PRINTERS.items():
        w["printq"][p] = {"site": site, "model": model, "location": loc, "status": "Ready", "jobs": [], "ip": f"{SITES[site]['net'][:-3]}.20.{30 + list(PRINTERS).index(p)}",
                          "toner": rng.randint(25, 95)}
    w["ous"] = sorted({u["ou"] for u in w["users"].values()} | {c["ou"] for c in w["computers"].values()} |
                      {"OU=Workstations,OU=Staging", "OU=Disabled Users", "OU=Servers"})
    w["rng_state"] = rng.random()
    return w


def _signin(rng, sam, ok=True, hours_ago=1.0, site="Main Campus", ip=None, loc=None, app=None, result=None):
    pub = {"Main Campus": "198.51.100.14", "Bayside Clinic": "198.51.100.37", "Westgate Clinic": "198.51.100.52"}
    return {"user": sam, "t": time.time() - hours_ago * 3600, "app": app or rng.choice(["Outlook", "Teams", "Office 365 portal", "SharePoint", "CareChart SSO"]),
            "ip": ip or pub.get(site, "198.51.100.14"), "location": loc or "Galveston County, TX, US", "result": result or ("Success" if ok else "Failed - wrong password"),
            "mfa": "Satisfied (app)" if ok else "-", "client": rng.choice(["Windows 11 / Edge", "Windows 11 / Outlook", "iOS / Outlook mobile", "Windows 11 / Teams"])}


# ------------------------------------------------------------------ group policy (simplified)
GPOS = {  # linked OU fragment -> GPOs
    "OU=Workstations,OU=Main Campus": ["HPH Workstation Baseline", "HPH Drive Maps", "Printers - Main Campus"],
    "OU=Workstations,OU=Bayside": ["HPH Workstation Baseline", "HPH Drive Maps", "Printers - Bayside"],
    "OU=Workstations,OU=Westgate": ["HPH Workstation Baseline", "HPH Drive Maps", "Printers - Westgate"],
    "OU=Workstations,OU=Staging": ["Staging - Imaging Only"],
}


def apply_policy(w, c, initial=False):
    """What gpupdate / a logon does: GPOs from the computer's OU, drive maps from the user's (token) groups."""
    u = w["users"].get(c["user"])
    if initial or c["token_groups"] is None:
        c["token_groups"] = list(u["groups"]) if u else []
    c["gp_applied"] = list(GPOS.get(c["ou"], []))
    drives = []
    if "HPH Drive Maps" in c["gp_applied"]:
        for letter, (path, grp) in SHARES.items():
            if grp in c["token_groups"]:
                drives.append({"letter": letter, "path": path, "via": "Group Policy"})
    keep = [d for d in c["drives"] if d.get("via") == "manual"]
    c["drives"] = drives + [d for d in keep if d["letter"] not in {x["letter"] for x in drives}]
    site_gpo = next((g for g in c["gp_applied"] if g.startswith("Printers - ")), None)
    if site_gpo and not initial and not any(p["server"] for p in c["printers"]):
        # a fresh/empty PC gets its site's printers from policy (existing printer choices are left alone)
        site_printers = [p for p, v in PRINTERS.items() if v[0] == c["site"]][:2]
        c["printers"] = [{"name": p, "server": "PRINT01", "default": i == 0, "queue": []} for i, p in enumerate(site_printers)] + \
                        [p for p in c["printers"] if not p["server"]]
        for p in c["printers"][len(site_printers):]:
            p["default"] = False
    c["gp_pending"] = False
    return c["gp_applied"]


def relogon(w, c):
    """User signs out and back in: fresh Kerberos token (new group memberships), logon scripts and user policy run again."""
    u = w["users"].get(c["user"])
    c["token_groups"] = list(u["groups"]) if u else []
    c["token_stale"] = False
    apply_policy(w, c)


# ------------------------------------------------------------------ helpers
def audit(w, kind, target, detail="", flag=None):
    w["audit"].append({"t": time.time(), "kind": kind, "target": target, "detail": detail, "flag": flag})


def find_user(w, q):
    q = str(q).strip().lower()
    if not q:
        return []
    out = []
    for u in w["users"].values():
        hay = " ".join([u["sam"], u["name"], u["email"], u["employee_id"], u["dept"], u["title"], u["phone"], u["computer"] or ""]).lower()
        if q in hay:
            out.append(u)
    return out[:40]


def pw_expired(u):
    return u["pw_age"] > u["pw_max"]


def can_logon(w, sam):
    """(ok, reason) - what the person sees when they try to sign in."""
    u = w["users"][sam]
    if not u["enabled"]:
        return False, "Your account has been disabled. Please see your system administrator."
    if u["locked"]:
        return False, "The referenced account is currently locked out and may not be logged on to."
    if pw_expired(u) and not u["must_change"]:
        return False, "Your password has expired and must be changed. (They don't know the old one to change it themselves.)"
    if not u["pw_known"]:
        return False, "The user name or password is incorrect."
    return True, "Signed in."


def sorted_users(w):
    return sorted(w["users"].values(), key=lambda u: (u["last"], u["first"]))


def clone(w):
    return copy.deepcopy(w)
