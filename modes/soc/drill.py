"""Incident drills: a live, stateful attack on the Kestrel network that you contain, eradicate and recover from.

Nothing runs unless the player starts a drill. Three levels:
  training - turn-based: simulated time only moves when you act (or press Wait). Coach hints after every step.
  standard - the clock also runs in real time (1 sim-minute per 30 s of play), pausable, hints optional.
  hard     - 1 sim-minute per 10 s, no pause, no hints.

Sim time is in minutes. The attacker follows a scenario: each stage has a time it becomes possible, conditions
(the channels it needs) and an effect. Your actions close channels - and some cost the business.
"""
import random
import time

import os

from core import store

LEVELS = {"training": {"rt": 0, "hints": True, "pause": True, "label": "Training (turn-based, coached)"},
          "standard": {"rt": 1 / 30, "hints": True, "pause": True, "label": "Standard (real time, slow)"},
          "hard": {"rt": 1 / 10, "hints": False, "pause": False, "label": "Hard (real time, fast, no hints)"}}

HOSTS = {   # name: (zone, role, business impact if offline per sim-minute, impact text)
    "WEB01": ("dmz", "Public web server - shipping portal", 3, "Customers can't track shipments"),
    "DB01": ("servers", "Customer & shipment database", 3, "Portal and billing can't read data"),
    "DC01": ("servers", "Domain controller", 5, "Nobody can log in; file shares down"),
    "BKP01": ("servers", "Backup server", 1, "Nightly backups paused"),
    "WS01": ("workstations", "Alice Moreno - Accounting", 0.4, "Alice can't work"),
    "WS03": ("workstations", "Carol Diaz - Finance", 0.4, "Carol can't work"),
    "WS05": ("workstations", "Jordan Smith - IT admin", 0.6, "IT admin can't work"),
    "WS09": ("workstations", "Hank Rivera - Help Desk", 0.4, "Help Desk is a person down"),
    "WS12": ("workstations", "Kim Nguyen - Customer Service", 0.4, "Customer calls go unanswered"),
}
ACCOUNTS = {"amoreno": "Alice Moreno - Accounting (WS01)", "cdiaz": "Carol Diaz - Finance (WS03)", "jsmith": "Jordan Smith - IT administrator, Domain Admin", "gkim": "Grace Kim - CFO",
            "jromero": "Jose Romero - Payroll", "fliu": "Frank Liu - Sales (VPN user)", "svc_web": "Service account: portal -> database", "svc_backup": "Service account: backups"}

ACTIONS = {  # id: (label, sim minutes, needs target type)
    "investigate": ("Investigate host (processes, connections, tasks, logons)", 1, "host"),
    "isolate": ("Isolate host from the network (EDR containment)", 1, "host"),
    "release": ("Release host from isolation", 1, "host"),
    "evidence": ("Collect evidence (memory + disk image)", 3, "host"),
    "kill": ("Kill malicious process", 0.5, "host"),
    "persist": ("Remove persistence (scheduled task / service / web shell)", 2, "host"),
    "reimage": ("Reimage host (wipe and rebuild)", 5, "host"),
    "restore": ("Restore host from backup", 4, "host"),
    "block": ("Block an indicator at the firewall / DNS", 1, "ioc"),
    "reset": ("Reset password + revoke sessions", 1, "account"),
    "disable": ("Disable account", 1, "account"),
    "notify_ir": ("Notify Incident Response (Sam Okoro) - declare an incident", 0.5, None),
    "notify_mgmt": ("Brief management (Maya / the CISO) on business impact", 0.5, None),
    "wait": ("Wait 1 minute (watch what happens)", 1, None),
}


# ------------------------------------------------------------------ scenarios
def _new_state(scenario, level, rng):
    st = {"scenario": scenario, "level": level, "t": 0.0, "state": "active", "started": time.time(), "last_tick": 0.0,
          "hosts": {h: {"status": "clean", "isolated": False, "investigated": False, "evidence": False, "reimaged": False,
                        "offline_until": 0, "procs": [], "conns": [], "tasks": [], "files": [], "logons": [], "alerted": False,
                        "isolated_since": None, "disruption": 0.0}
                    for h in HOSTS},
          "accounts": {a: {"stolen": False, "reset": False, "disabled": False} for a in ACCOUNTS},
          "blocked": [], "known_iocs": [], "feed": [], "actions": [], "stage": 0, "stalled_since": None, "contained_at": None,
          "damage": {"encrypted": [], "data_mb": 0, "backups_destroyed": False, "dc_owned": False},
          "notified": {"ir": None, "mgmt": None}, "attacker_log": [], "coach_seen": [], "ended": None}
    return st


def _ip(rng):
    return f"{rng.choice([45, 91, 103, 141, 185, 193, 212])}.{rng.randint(1, 254)}.{rng.randint(1, 254)}.{rng.randint(1, 254)}"


class Scenario:
    """Base: subclasses define setup() and STAGES [(id, at_minute, need(st)->reason|None, do(st))]."""
    title = ""
    brief = ""

    def __init__(self, st, rng):
        self.st, self.rng = st, rng


def feed(st, kind, text):
    st["feed"].append({"t": round(st["t"], 1), "kind": kind, "text": text})


def alert(st, host, text):
    st["hosts"][host]["alerted"] = True
    feed(st, "alert", f"🚨 {host}: {text}")


def reach(st, host):
    """Can the attacker touch this host over the network right now?"""
    h = st["hosts"][host]
    return not h["isolated"] and h["offline_until"] <= st["t"]


def blocked(st, ioc):
    return ioc in st["blocked"]


# ---- Scenario 1: phishing -> credential theft -> domain -> ransomware
def setup_phish(st, rng):
    c2d = rng.choice(["cdn-officesync", "msupdate-cloud", "teams-telemetry"]) + str(rng.randint(10, 99)) + ".top"
    st["iocs"] = {"c2_domain": c2d, "c2_ip": _ip(rng), "c2_ip2": _ip(rng), "hash": "%064x" % rng.getrandbits(256),
                  "task": rng.choice(["OneDriveSyncTask", "AdobeUpdaterCore", "EdgeUpdateTaskUA"]), "doc": f"Invoice_{rng.randint(1000, 9999)}.docm"}
    st["title"] = "Phishing to ransomware"
    st["brief"] = ("09:12 - EDR on WS01 (Alice Moreno, Accounting) flagged Word spawning PowerShell. Alice says she opened an invoice from a supplier "
                   "a few minutes ago. You're on point. Contain it before it spreads - and keep the business running.")
    I = st["iocs"]
    h = st["hosts"]["WS01"]
    h["status"] = "compromised"
    h["procs"] = [f"WINWORD.EXE  -> powershell.exe -nop -w hidden -enc ...  (sha256 {I['hash'][:16]}...)", "rundll32.exe C:\\Users\\Public\\upd.dll,Start"]
    h["conns"] = [f"rundll32.exe -> {I['c2_domain']} ({I['c2_ip']}):443 every 60 s"]
    h["tasks"] = [f"{I['task']}  runs C:\\Users\\Public\\upd.dll at logon (created 09:11)"]
    h["files"] = [f"C:\\Users\\amoreno\\Downloads\\{I['doc']}", "C:\\Users\\Public\\upd.dll"]
    h["logons"] = ["amoreno (interactive)", "jsmith (remote help desk session yesterday - cached credentials in memory)"]
    st["accounts"]["amoreno"]["stolen"] = True
    alert(st, "WS01", f"Office spawned hidden encoded PowerShell (parent WINWORD.EXE, document {I['doc']})")


def c2_up(st):
    I = st["iocs"]
    if blocked(st, I["c2_domain"]) and blocked(st, I["c2_ip"]):
        return blocked(st, I.get("c2_ip2", "")) is False and st.get("fallback_used")
    return True


def foothold_phish(st):
    """Hosts where the attacker currently has a working foothold (compromised, reachable, C2 working)."""
    if not c2_up(st):
        return []
    return [n for n, h in st["hosts"].items() if h["status"] == "compromised" and reach(st, n)]


def phish_stages():
    def creddump_need(st):
        if "WS01" not in foothold_phish(st):
            return "no foothold on WS01"
    def creddump_do(st):
        st["accounts"]["jsmith"]["stolen"] = True
        st["hosts"]["WS01"]["procs"].append("rundll32.exe accessing lsass.exe memory (credential dumping)")
        alert(st, "WS01", "LSASS memory read by rundll32.exe - credential dumping (T1003.001)")
        return "Dumped cached credentials on WS01 - got jsmith (Domain Admin) from yesterday's help desk session."

    def fallback_need(st):
        I = st["iocs"]
        if not (blocked(st, I["c2_domain"]) and blocked(st, I["c2_ip"])):
            return "primary C2 still works"
        if st.get("fallback_used"):
            return "already switched"
        if not any(h["status"] == "compromised" and reach(st, n) for n, h in st["hosts"].items()):
            return "no reachable infected host"
    def fallback_do(st):
        st["fallback_used"] = True
        ip2 = st["iocs"]["c2_ip2"]
        for n, h in st["hosts"].items():
            if h["status"] == "compromised":
                h["conns"].append(f"rundll32.exe -> {ip2}:8443 (hard-coded fallback, no DNS)")
        feed(st, "alert", f"🚨 Firewall: infected host now beaconing to {ip2}:8443 - a hard-coded fallback address (no DNS lookup)")
        return f"C2 blocked - malware switched to its hard-coded fallback IP {ip2}."

    def lateral_need(st):
        if not st["accounts"]["jsmith"]["stolen"] or st["accounts"]["jsmith"]["reset"] or st["accounts"]["jsmith"]["disabled"]:
            return "no valid admin credentials"
        if not foothold_phish(st):
            return "no foothold"
        if not reach(st, "DC01"):
            return "DC01 unreachable"
    def lateral_do(st):
        dc = st["hosts"]["DC01"]
        dc["status"] = "compromised"
        dc["procs"] = ["psexesvc.exe (remote execution service, started by jsmith from WS01)", "rundll32.exe C:\\Windows\\Temp\\upd.dll,Start"]
        dc["conns"] = [f"rundll32.exe -> {st['iocs']['c2_domain']}:443"]
        dc["tasks"] = ["Service 'PSEXESVC' installed 09:24", f"Scheduled task {st['iocs']['task']} (SYSTEM)"]
        dc["logons"] = ["jsmith from WS01 (network logon, 4624 type 3) - jsmith was not at work"]
        st["damage"]["dc_owned"] = True
        alert(st, "DC01", "New service PSEXESVC installed; jsmith logged on from WS01 (lateral movement, T1021.002)")
        return "Moved to DC01 with jsmith's credentials (PsExec). Domain controller owned."

    def backups_need(st):
        if st["hosts"]["DC01"]["status"] != "compromised" or "DC01" not in foothold_phish(st):
            return "no foothold on DC01"
        if not reach(st, "BKP01"):
            return "BKP01 unreachable"
    def backups_do(st):
        b = st["hosts"]["BKP01"]
        b["status"] = "compromised"
        b["procs"] = ["vssadmin.exe delete shadows /all /quiet", "wbadmin delete catalog -quiet"]
        st["damage"]["backups_destroyed"] = True
        alert(st, "BKP01", "Shadow copies and the backup catalog deleted (T1490 Inhibit System Recovery)")
        return "Deleted the backups on BKP01 so the victim can't restore."

    def exfil_need(st):
        if not st["accounts"]["jsmith"]["stolen"] or st["accounts"]["jsmith"]["reset"] or st["accounts"]["jsmith"]["disabled"]:
            return "no credentials for DB01"
        if not foothold_phish(st) or not reach(st, "DB01"):
            return "no path to DB01"
    def exfil_do(st):
        st["damage"]["data_mb"] += 2300
        st["hosts"]["DB01"]["conns"].append("sqlcmd export via jsmith -> staged on WS01 -> uploaded over C2 (2.3 GB)")
        feed(st, "alert", "🚨 Proxy: 2.3 GB uploaded over the C2 channel in 6 minutes (customer + shipment tables)")
        return "Dumped the customer database and uploaded it over C2 (double extortion)."

    def ransom_need(st):
        if st["hosts"]["DC01"]["status"] != "compromised" or "DC01" not in foothold_phish(st):
            return "no foothold on DC01"
    def ransom_do(st):
        hit = []
        for n, h in st["hosts"].items():
            if reach(st, n) and h["status"] != "encrypted":
                h["status"] = "encrypted"
                hit.append(n)
        st["damage"]["encrypted"] = sorted(set(st["damage"]["encrypted"] + hit))
        feed(st, "alert", f"🔥 RANSOMWARE: files encrypted on {', '.join(hit) or 'no reachable host'} (pushed by Group Policy from DC01). Ransom note: README_RESTORE.txt")
        return f"Deployed ransomware from DC01 to every reachable host: {', '.join(hit)}."

    return [("creddump", 5, creddump_need, creddump_do), ("fallback", 0, fallback_need, fallback_do),
            ("lateral", 11, lateral_need, lateral_do), ("backups", 17, backups_need, backups_do),
            ("exfil", 21, exfil_need, exfil_do), ("ransom", 27, ransom_need, ransom_do)]


# ---- Scenario 2: web shell on the public site -> database theft
def setup_web(st, rng):
    st["iocs"] = {"attacker_ip": _ip(rng), "attacker_ip2": _ip(rng), "shell": f"/var/www/html/uploads/{rng.choice(['img', 'thumb', 'cache'])}_{rng.randint(10, 99)}.php",
                  "exfil_ip": _ip(rng)}
    st["title"] = "Web shell on the shipping portal"
    st["brief"] = ("14:03 - The SIEM shows a burst of SQL injection against WEB01 followed by a 200 response, then a POST to a .php file in /uploads. "
                   "The shipping portal is customer-facing: taking it offline costs money every minute. Find out what happened and stop it.")
    I = st["iocs"]
    w = st["hosts"]["WEB01"]
    w["status"] = "compromised"
    w["procs"] = [f"php-fpm: www-data running 'sh -c id; cat /var/www/html/config.php' (from {I['shell']})"]
    w["conns"] = [f"inbound HTTPS from {I['attacker_ip']} -> {I['shell']} (POST, every few seconds)"]
    w["files"] = [I["shell"] + "  (uploaded 14:01, owner www-data, 'eval(base64_decode($_POST[c]))')", "/var/www/html/config.php (contains svc_web DB password)"]
    w["tasks"] = []
    w["logons"] = []
    alert(st, "WEB01", f"SQL injection then POST to {I['shell']} from {I['attacker_ip']} (T1190, T1505.003)")


def shell_present(st):
    return any(st["iocs"]["shell"] in f for f in st["hosts"]["WEB01"]["files"])


def foothold_web(st):
    I = st["iocs"]
    ok = shell_present(st) and reach(st, "WEB01") and st["hosts"]["WEB01"]["status"] == "compromised"
    ips = [I["attacker_ip"]] + ([I["attacker_ip2"]] if st.get("ip_switched") else [])
    if ok and any(not blocked(st, ip) for ip in ips):
        return ["WEB01"]
    return []


def web_stages():
    def creds_need(st):
        if not foothold_web(st):
            return "no web shell access"
    def creds_do(st):
        st["accounts"]["svc_web"]["stolen"] = True
        feed(st, "alert", "🚨 WEB01: www-data read config.php (contains the svc_web database password)")
        return "Read config.php through the web shell: got the svc_web database password."

    def switch_need(st):
        I = st["iocs"]
        if not blocked(st, I["attacker_ip"]) or st.get("ip_switched") or not shell_present(st) or not reach(st, "WEB01"):
            return "not needed / no shell"
    def switch_do(st):
        st["ip_switched"] = True
        ip2 = st["iocs"]["attacker_ip2"]
        st["hosts"]["WEB01"]["conns"].append(f"inbound HTTPS from {ip2} -> {st['iocs']['shell']} (new source address)")
        feed(st, "alert", f"🚨 WEB01: the same .php file is being used again - now from {ip2}")
        return f"Original IP blocked - came back from {ip2}. The web shell is still there, so blocking IPs is whack-a-mole."

    def db_need(st):
        a = st["accounts"]["svc_web"]
        if not a["stolen"] or a["reset"] or a["disabled"]:
            return "no valid DB credentials"
        if not foothold_web(st) or not reach(st, "DB01"):
            return "no path"
    def db_do(st):
        st["hosts"]["DB01"]["status"] = "compromised"
        st["hosts"]["DB01"]["logons"] = ["svc_web from WEB01 running 'SELECT * FROM customers' (unusual: the portal only reads single rows)"]
        alert(st, "DB01", "svc_web ran full-table SELECTs on customers and invoices (normally single-row lookups)")
        return "Used svc_web to dump the customers and invoices tables."

    def exfil_need(st):
        if st["hosts"]["DB01"]["status"] != "compromised":
            return "nothing dumped"
        if not foothold_web(st) or blocked(st, st["iocs"]["exfil_ip"]):
            return "exfil path blocked"
    def exfil_do(st):
        st["damage"]["data_mb"] += 1800
        st["hosts"]["WEB01"]["conns"].append(f"outbound: curl -X PUT 1.8 GB -> {st['iocs']['exfil_ip']}:443")
        feed(st, "alert", f"🚨 Firewall: WEB01 uploaded 1.8 GB to {st['iocs']['exfil_ip']} (web servers don't upload)")
        return "Uploaded the stolen tables (1.8 GB)."

    return [("creds", 3, creds_need, creds_do), ("switch", 0, switch_need, switch_do), ("db", 8, db_need, db_do), ("exfil", 14, exfil_need, exfil_do)]


SCENARIOS = {"phish": ("Phishing to ransomware", "Beginner-friendly: one infected workstation, then it spreads.", setup_phish, phish_stages, foothold_phish),
             "web": ("Web shell on the shipping portal", "Containment vs. business impact: the infected server is customer-facing.", setup_web, web_stages, foothold_web)}


# ------------------------------------------------------------------ engine
def start(scenario, level, seed=None):
    if scenario not in SCENARIOS or level not in LEVELS:
        raise ValueError("Unknown scenario or level.")
    rng = random.Random(seed or time.time())
    st = _new_state(scenario, level, rng)
    st["seed"] = rng.randrange(1, 10**9)
    SCENARIOS[scenario][2](st, rng)
    for h in st["hosts"].values():
        if h["status"] == "compromised":
            h["ever"] = True
    feed(st, "info", st["brief"])
    for ioc in _visible_iocs(st):
        _learn(st, ioc)
    coach(st)
    return st


def _visible_iocs(st):
    I = st["iocs"]
    if st["scenario"] == "phish":
        return [I["doc"]]
    return [I["attacker_ip"], I["shell"]]


def _learn(st, ioc):
    if ioc and ioc not in st["known_iocs"]:
        st["known_iocs"].append(ioc)


def advance(st, minutes):
    """Move sim time forward, letting the attacker act and costs accrue."""
    stages = SCENARIOS[st["scenario"]][3]()
    foothold = SCENARIOS[st["scenario"]][4]
    end = st["t"] + minutes
    while st["t"] < end - 1e-9:
        step = min(0.5, end - st["t"])
        st["t"] += step
        for n, h in st["hosts"].items():                    # business disruption while servers are down
            if h["status"] in ("compromised", "encrypted"):
                h["ever"] = True
            if h["isolated"] or h["offline_until"] > st["t"] or h["status"] == "encrypted":
                h["disruption"] += HOSTS[n][2] * step
        for sid, at, need, do in stages:
            if sid in st.get("done", []) or st["t"] < at:
                continue
            why = need(st)
            if why is None:
                msg = do(st)
                st.setdefault("done", []).append(sid)
                st["attacker_log"].append({"t": round(st["t"], 1), "text": msg})
        if not foothold(st):
            if st["contained_at"] is None:
                st["contained_at"] = round(st["t"], 1)
                feed(st, "good", "🛡 The attacker has no working foothold right now. Contained - now eradicate and recover.")
        elif st["contained_at"] is not None:
            st["contained_at"] = None
            feed(st, "alert", "⚠ The attacker is active again - a channel re-opened.")
        if st["state"] != "active":
            break


def act(st, action, target=""):
    if st["state"] not in ("active", "paused"):
        raise ValueError("The drill is over.")
    if action not in ACTIONS:
        raise ValueError("Unknown action.")
    label, cost, kind = ACTIONS[action]
    target = (target or "").strip()
    if kind == "host" and target not in HOSTS:
        raise ValueError("Pick a host.")
    if kind == "account" and target not in ACCOUNTS:
        raise ValueError("Pick an account.")
    if kind == "ioc" and not target:
        raise ValueError("Type or pick an indicator (IP, domain, hash...) to block.")
    msg, tip = _do(st, action, target)
    st["actions"].append({"t": round(st["t"], 1), "action": action, "target": target, "result": msg})
    feed(st, "action", f"▶ {label.split(' (')[0]}{(' - ' + target) if target else ''}: {msg}")
    if tip and LEVELS[st["level"]]["hints"]:
        feed(st, "coach", "🧑‍💼 Maya: " + tip)
    advance(st, cost)
    coach(st)
    return msg


def _do(st, a, tgt):
    I = st["iocs"]
    H = st["hosts"].get(tgt)
    if a == "investigate":
        H["investigated"] = True
        if H["status"] == "compromised":
            for line in H["conns"] + H["procs"] + H["tasks"] + H["files"]:
                for tok in line.replace("(", " ").replace(")", " ").replace(",", " ").split():
                    tok = tok.strip(".:;'")
                    if tok.count(".") == 3 and tok.replace(".", "").isdigit():
                        _learn(st, tok.split(":")[0])
                    elif tok.endswith((".top", ".info", ".xyz")) or tok in (I.get("task"), I.get("shell")):
                        _learn(st, tok)
            for k in ("task", "shell", "c2_domain", "c2_ip"):
                if k in I and any(I[k] in l for l in H["conns"] + H["tasks"] + H["files"]):
                    _learn(st, I[k])
            if st["scenario"] == "phish" and tgt == "WS01" and any("jsmith" in l for l in H["logons"]) and not st.get("lead_jsmith"):
                st["lead_jsmith"] = True
                feed(st, "info", "🔎 Lead: jsmith (Domain Admin) has cached credentials on WS01 from yesterday's help desk session.")
            return ("Findings shown in the host panel.",
                    "Read the connections first: anything talking out on a timer is your C2 - those are the indicators to block. Then tasks/services: that's how it survives a reboot.")
        if H["status"] == "encrypted":
            return "Files are encrypted (README_RESTORE.txt).", "Encrypted hosts need a restore from backup - after the attacker is out."
        return "Nothing suspicious on this host right now.", "Clean hosts are good news - but check again later if the attacker is still active."
    if a == "isolate":
        if H["isolated"]:
            return "Already isolated.", None
        H["isolated"] = True
        H["isolated_since"] = st["t"]
        impact = HOSTS[tgt][3]
        tip = ("Good - isolation cuts the attacker's network access to and from this host, and it stays powered on so memory evidence survives."
               if H["status"] == "compromised" else
               f"That host wasn't compromised: isolation costs the business ({impact}) for no security gain. Investigate before isolating servers.")
        return f"Isolated. Business impact: {impact}.", tip
    if a == "release":
        if not H["isolated"]:
            return "It wasn't isolated.", None
        H["isolated"] = False
        if H["status"] == "compromised":
            return "Released - but it's still infected!", "Never release a host that still has the malware or its persistence: clean or reimage first."
        return "Released - back in service.", None
    if a == "evidence":
        if H["evidence"]:
            return "Already collected.", None
        H["evidence"] = True
        return "Memory and disk images collected and hashed (chain of custody started).", \
               "Collect evidence BEFORE reimaging - once it's wiped, the attacker's tools and timeline are gone for good."
    if a == "kill":
        if H["status"] != "compromised":
            return "No malicious process running.", None
        H["procs"] = [p for p in H["procs"] if "upd.dll" not in p and "php-fpm" not in p]
        if H["tasks"] or (st["scenario"] == "web" and tgt == "WEB01" and shell_present(st)):
            return "Process killed - it'll come back via its persistence.", "Killing a process is a band-aid. Remove the persistence (or reimage), or it restarts at the next logon/request."
        return "Process killed.", None
    if a == "persist":
        if tgt == "WEB01" and st["scenario"] == "web" and shell_present(st):
            H["files"] = [f for f in H["files"] if I["shell"] not in f]
            H["status"] = "clean" if not H["tasks"] else H["status"]
            if H["status"] == "clean":
                H["procs"], H["conns"] = [], []
            return f"Deleted the web shell {I['shell']}.", ("That removes the attacker's way in through the portal without taking it offline. "
                                                              "Next: the svc_web password they read from config.php, and the hole they came in through.")
        if not H["tasks"]:
            return "No persistence found.", None
        H["tasks"] = []
        if H["status"] == "compromised":
            H["status"] = "clean"
            H["procs"], H["conns"] = [], []
        return "Persistence removed and malware cleaned.", "Cleaned in place. Safer still on a confirmed compromise: reimage. But only after evidence collection."
    if a == "reimage":
        if not H["evidence"] and H["status"] in ("compromised", "encrypted"):
            st["lost_evidence"] = st.get("lost_evidence", []) + [tgt]
        H.update(status="clean", procs=[], conns=[], tasks=[], files=[f for f in H["files"] if "config.php" in f], reimaged=True,
                 offline_until=st["t"] + 5)
        return "Wiped and rebuilt (offline ~5 min).", ("Reimaged without collecting evidence first - IR and legal lost the attacker's tools and timeline."
                                                      if tgt in st.get("lost_evidence", []) else "Clean rebuild. Keep it isolated until credentials are reset.")
    if a == "restore":
        if H["status"] != "encrypted":
            return "Nothing to restore.", None
        if st["damage"]["backups_destroyed"]:
            return "Restore failed - the backups were deleted by the attacker.", "This is why attackers go for backups first, and why offline/immutable backups matter."
        if foothold_and_live(st):
            return "Restoring while the attacker still has a foothold - it could be re-encrypted.", "Contain first, then recover."
        H["status"] = "clean"
        H["offline_until"] = st["t"] + 4
        return "Restored from backup (offline ~4 min).", None
    if a == "block":
        if tgt in st["blocked"]:
            return "Already blocked.", None
        st["blocked"].append(tgt)
        known_bad = tgt in I.values()
        if not known_bad:
            return "Blocked - but that indicator isn't part of this attack.", "Block indicators you actually found (Investigate the host). Blocking random addresses can break things."
        tip = None
        if st["scenario"] == "phish" and tgt in (I["c2_domain"], I["c2_ip"]):
            other = I["c2_ip"] if tgt == I["c2_domain"] else I["c2_domain"]
            tip = ("Block both the domain AND its IP - and watch for a fallback address. Malware often has one hard-coded." if other not in st["blocked"]
                   else "Both C2 indicators blocked. Watch the feed: if it switches to a fallback, block that too.")
        if st["scenario"] == "web" and tgt in (I["attacker_ip"], I.get("attacker_ip2")):
            tip = "Blocking the source IP helps for a minute - but the web shell is still on the server. Attackers just change IPs."
        return "Blocked at FW01 and DNS.", tip
    if a in ("reset", "disable"):
        acc = st["accounts"][tgt]
        acc["reset" if a == "reset" else "disabled"] = True
        if acc["stolen"]:
            return ("Password reset and all sessions revoked." if a == "reset" else "Account disabled."), \
                   "That kills the stolen credentials - any lateral movement that needed them stops here."
        return ("Password reset." if a == "reset" else "Account disabled - the user can't work."), \
               ("This account wasn't stolen - no gain." + (" Disabling it stops a real person working." if a == "disable" else ""))
    if a == "notify_ir":
        if st["notified"]["ir"] is None:
            st["notified"]["ir"] = st["t"]
        return "Sam (IR) acknowledged: incident IR-DRILL opened, she's coordinating.", "Declare early. A real incident needs one person running it and a record of every decision."
    if a == "notify_mgmt":
        if st["notified"]["mgmt"] is None:
            st["notified"]["mgmt"] = st["t"]
        return "Maya and the CISO briefed on impact and next steps.", "Management needs impact, not packets: what's down, what's at risk, what you're doing, when the next update is."
    if a == "wait":
        return "Watching...", None
    return "Done.", None


def foothold_and_live(st):
    return bool(SCENARIOS[st["scenario"]][4](st))


def coach(st):
    """Next-step hint for Training/Standard (shown in the coach panel, not forced)."""
    I = st["iocs"]
    H = st["hosts"]
    A = st["accounts"]
    sc = st["scenario"]
    tips = []
    if st["notified"]["ir"] is None:
        tips.append("Declare it: Notify the IR lead. Real incidents need one person running them and a record of every decision.")
    if sc == "phish":
        if not H["WS01"]["investigated"]:
            tips.append("Investigate WS01 - find out what it's talking to (your C2 indicators) and how it survives reboots.")
        elif H["WS01"]["status"] == "compromised" and not H["WS01"]["isolated"]:
            tips.append("Isolate WS01. It's confirmed infected, it's only one workstation, and isolation keeps it powered on for evidence.")
        if I["c2_domain"] in st["known_iocs"] and not (blocked(st, I["c2_domain"]) and blocked(st, I["c2_ip"])):
            tips.append(f"Block the C2: {I['c2_domain']} and {I['c2_ip']} - both, so other infected machines can't call home either.")
        if A["jsmith"]["stolen"] and not (A["jsmith"]["reset"] or A["jsmith"]["disabled"]):
            tips.append("jsmith's Domain Admin credentials were in WS01's memory and the EDR saw credential dumping - reset jsmith now, before they're used.")
        if H["WS01"]["investigated"] and not (A["amoreno"]["reset"] or A["amoreno"]["disabled"]) and (H["WS01"]["isolated"] or st["contained_at"] is not None):
            tips.append("Reset amoreno's password too: she ran the malware, so anything she typed or had saved on WS01 should be treated as stolen.")
        if st.get("fallback_used") and not blocked(st, I["c2_ip2"]):
            tips.append(f"The malware switched to a fallback address ({I['c2_ip2']}). Block it.")
        for n in ("DC01", "BKP01"):
            if H[n]["status"] == "compromised" and not H[n]["isolated"] and not H[n]["investigated"]:
                tips.append(f"{n} raised an alert - investigate it. If it's compromised, the whole domain is at risk.")
        if st["contained_at"] is not None:
            for n, h in H.items():
                if h["status"] == "compromised" and not h["evidence"]:
                    tips.append(f"Contained. Before cleaning {n}, collect evidence.")
                    break
            for n, h in H.items():
                if h["status"] == "compromised" and h["evidence"]:
                    tips.append(f"Eradicate on {n}: remove persistence or reimage it.")
                    break
    else:
        if not H["WEB01"]["investigated"]:
            tips.append("Investigate WEB01 - confirm the web shell and see what the attacker did with it.")
        if shell_present(st) and H["WEB01"]["investigated"]:
            tips.append(f"Remove the web shell ({I['shell']}) - that's the attacker's door. It's faster and cheaper than taking the whole portal offline.")
        if A["svc_web"]["stolen"] and not (A["svc_web"]["reset"] or A["svc_web"]["disabled"]):
            tips.append("The attacker read config.php: the svc_web database password is burned. Reset it (and update the portal config).")
        if not blocked(st, I["attacker_ip"]):
            tips.append(f"Block {I['attacker_ip']} - quick win while you work on the real fix.")
        if H["DB01"]["status"] == "compromised" and not blocked(st, I["exfil_ip"]) and I["exfil_ip"] in st["known_iocs"]:
            tips.append(f"Data is leaving to {I['exfil_ip']} - block it.")
    if st["notified"]["mgmt"] is None and (any(h["isolated"] for n, h in H.items() if HOSTS[n][0] != "workstations") or st["damage"]["encrypted"]):
        tips.append("Business systems are affected - brief management on impact.")
    st["coach"] = tips[:3] if LEVELS[st["level"]]["hints"] else []


def tick(st, now):
    """Real-time levels: advance sim time while the game is open and the drill isn't paused."""
    last = st.get("last_tick") or now
    st["last_tick"] = now
    gap = now - last
    rt = LEVELS[st["level"]]["rt"]
    if st["state"] != "active" or not rt or gap <= 0 or gap > 30:
        return False
    before = len(st["feed"])
    advance(st, gap * rt)
    coach(st)
    return len(st["feed"]) != before


def finish(st):
    """Score the response and build the debrief."""
    if st["state"] == "ended":
        return st["result"]
    H, D, A = st["hosts"], st["damage"], st["accounts"]
    live = foothold_and_live(st)
    still_infected = [n for n, h in H.items() if h["status"] == "compromised"]
    stolen_live = [a for a, v in A.items() if v["stolen"] and not (v["reset"] or v["disabled"])]
    shell_left = st["scenario"] == "web" and shell_present(st)
    disruption = round(sum(h["disruption"] for n, h in H.items() if not (h.get("ever") or n in D["encrypted"])))
    items = []

    def add(name, pts, mx, text):
        items.append({"name": name, "pts": max(0, min(mx, pts)), "max": mx, "text": text})
    dmg = 35
    dmg -= 18 if D["encrypted"] else 0
    dmg -= 8 if D["data_mb"] else 0
    dmg -= 5 if D["dc_owned"] else 0
    dmg -= 4 if D["backups_destroyed"] else 0
    add("Damage prevented", dmg, 35, ("No real damage." if dmg == 35 else
        "; ".join(x for x in [f"{len(D['encrypted'])} host(s) encrypted" if D["encrypted"] else "", f"{D['data_mb']} MB stolen" if D["data_mb"] else "",
                              "domain controller owned" if D["dc_owned"] else "", "backups destroyed" if D["backups_destroyed"] else ""] if x)))
    ct = st["contained_at"]
    add("Containment speed", 20 if ct is not None and ct <= 8 else 14 if ct is not None and ct <= 15 else 8 if ct is not None else 0, 20,
        f"Contained at minute {ct}." if ct is not None else "Never fully contained - the attacker still had a working foothold.")
    erad = 20
    notes = []
    if still_infected:
        erad -= 8
        notes.append("still infected: " + ", ".join(still_infected))
    if stolen_live:
        erad -= 6
        notes.append("stolen credentials never reset: " + ", ".join(stolen_live))
    if shell_left:
        erad -= 6
        notes.append("web shell still on WEB01")
    add("Eradication", erad, 20, "Attacker fully removed." if not notes else "; ".join(notes))
    proc = 15
    pn = []
    if st["notified"]["ir"] is None or st["notified"]["ir"] > 5:
        proc -= 5
        pn.append("declare the incident (notify IR) in the first 5 minutes")
    if st.get("lost_evidence"):
        proc -= 5
        pn.append("collect evidence before reimaging: " + ", ".join(st["lost_evidence"]))
    if (any(HOSTS[n][0] != "workstations" and h["isolated_since"] is not None for n, h in H.items()) or D["encrypted"]) and st["notified"]["mgmt"] is None:
        proc -= 3
        pn.append("brief management when business systems are hit")
    if any(a["action"] == "release" and "still infected" in a["result"] for a in st["actions"]):
        proc -= 2
        pn.append("don't release infected hosts")
    add("Process & communication", proc, 15, "By the book." if not pn else "Next time: " + "; ".join(pn) + ".")
    bus = 10 - min(10, disruption // 6)
    add("Business disruption", bus, 10, f"{disruption} impact-minutes from taking down systems that weren't compromised." if disruption else "You didn't take down anything unnecessarily.")
    score = sum(i["pts"] for i in items)
    grade = "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 70 else "D" if score >= 60 else "F"
    st["state"] = "ended"
    st["result"] = {"score": score, "grade": grade, "items": items, "attacker": st["attacker_log"], "actions": st["actions"],
                    "minutes": round(st["t"], 1), "title": st["title"], "level": LEVELS[st["level"]]["label"], "still_live": live,
                    "lessons": lessons(st)}
    try:
        _log(st)
    except Exception:
        pass
    return st["result"]


def lessons(st):
    I = st["iocs"]
    if st["scenario"] == "phish":
        return ["Patient zero (WS01) is the fastest place to win: investigate, isolate, block C2 - in the first few minutes.",
                "Credential dumping (LSASS access) means 'reset those accounts NOW'. Lateral movement runs on stolen passwords.",
                f"Block C2 domain AND IP, then watch for a fallback ({I['c2_ip2']} here). Malware authors plan for blocks.",
                "Domain controller + backups compromised = ransomware is minutes away. Isolate the DC even though it hurts.",
                "Order of operations: contain -> collect evidence -> eradicate (remove persistence / reimage) -> reset credentials -> recover -> release."]
    return ["A web shell is the real foothold - blocking the attacker's IP only buys a minute; they come back from another one.",
            "Removing the shell keeps the portal up; isolating WEB01 also works but costs the business every minute.",
            "Anything the shell could read is burned: config.php had the svc_web database password - reset it.",
            "Web servers don't upload gigabytes. Block the exfil destination and check what was taken.",
            "Then fix the cause: the SQL injection that let them upload the file (patch / WAF rule)."]


def view(st):
    out = {k: st[k] for k in ("scenario", "level", "state", "title", "brief", "known_iocs", "blocked", "feed", "contained_at", "notified")}
    out["t"] = round(st["t"], 1)
    out["coach"] = st.get("coach", [])
    out["level_info"] = LEVELS[st["level"]]
    out["hosts"] = {}
    for n, h in st["hosts"].items():
        known = h["investigated"] or h["alerted"] or h["status"] == "encrypted"
        out["hosts"][n] = {"zone": HOSTS[n][0], "role": HOSTS[n][1], "impact": HOSTS[n][3], "isolated": h["isolated"],
                           "offline": h["offline_until"] > st["t"], "alerted": h["alerted"], "investigated": h["investigated"], "evidence": h["evidence"],
                           "status": h["status"] if (h["investigated"] or h["status"] == "encrypted") else ("alert" if h["alerted"] else "unknown"),
                           "details": {"procs": h["procs"], "conns": h["conns"], "tasks": h["tasks"], "files": h["files"], "logons": h["logons"]}
                           if h["investigated"] else None}
    out["accounts"] = {a: {"desc": ACCOUNTS[a], "reset": v["reset"], "disabled": v["disabled"]} for a, v in st["accounts"].items()}
    out["actions"] = {k: {"label": v[0], "cost": v[1], "target": v[2]} for k, v in ACTIONS.items()}
    out["result"] = st.get("result")
    return out


def _log(st):
    r = st["result"]
    from pathlib import Path
    path = Path(store.mode_dir("soc", "files", "drills")) / f"{st['scenario']}.md"   # newest run of each scenario replaces the last
    L = [f"# Incident drill - {r['title']}", "", f"**Run:** {time.strftime('%Y-%m-%d %H:%M')} · **Level:** {r['level']} · **Score:** {r['score']}/100 ({r['grade']}) · **Sim time:** {r['minutes']} min", "",
         "## Brief", "", "> " + st["brief"], "", "## Grading", ""]
    L += [f"- {i['name']}: {i['pts']}/{i['max']} - {i['text']}" for i in r["items"]]
    L += ["", "## What the attacker did", ""] + [f"- min {a['t']}: {a['text']}" for a in r["attacker"]]
    L += ["", "## What you did", ""] + [f"- min {a['t']}: {ACTIONS[a['action']][0].split(' (')[0]} {a['target']} -> {a['result']}" for a in r["actions"]]
    L += ["", "## Lessons", ""] + [f"- {x}" for x in r["lessons"]]
    path.write_text("\n".join(L) + "\n", encoding="utf-8")
