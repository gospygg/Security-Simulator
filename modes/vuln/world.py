"""Vuln Management - Tidemark Logistics' network, the scanner, the findings register, changes, exceptions and the risk policy.

Assets carry real state: OS + monthly patch level, installed software versions, risky settings (flags), distro backports,
compensating controls. A vulnerability is TRULY present when its conditions hold on that state. Scanners only see what
their scan type can see:
  discovery     hosts, OS guess, open ports - no vulnerabilities (finds assets missing from the inventory)
  network       unauthenticated remote checks; version-banner checks can't see vendor backports -> false positives
  credentialed  logs in (Windows domain account / SSH key) and reads installed packages - accurate, finds local issues
  web           crawls web applications (jQuery, headers, web-exposed app flaws)
Scanning a fragile OT device with a network/credentialed scan, without 'safe checks' and without excluding it, crashes it.
"""
import copy
import random
import time

from . import vulndb as VD

COMPANY = "Tidemark Logistics"
TODAY = "2026-11"
EOL = {"win2012": "2023-10", "win2008": "2020-01", "win7": "2020-01"}
OS_NAMES = {"win2022": "Windows Server 2022", "win2019": "Windows Server 2019", "win2016": "Windows Server 2016", "win2012": "Windows Server 2012 R2",
            "win2008": "Windows Server 2008 R2", "win7": "Windows 7 Embedded", "win10": "Windows 10 22H2", "win11": "Windows 11 23H2",
            "ubuntu": "Ubuntu 22.04 LTS", "rhel7": "Red Hat Enterprise Linux 7.9", "fortios": "Fortinet FortiOS", "iosxe": "Cisco IOS XE",
            "nas": "NAS appliance (embedded Linux)", "printer": "Printer firmware", "plc": "PLC firmware", "camera": "IP camera firmware"}
GROUPS = {"DMZ": "172.20.1.0/24", "Servers": "10.10.10.0/24", "Users": "10.10.50.0/24", "Network": "10.10.0.0/24", "OT": "10.30.5.0/24"}
PEOPLE = {"web": "Jen Alvarez (Marketing)", "apps": "Kim Nguyen (Operations Applications)", "infra": "Andre Wallace (Infrastructure Manager)",
          "ot": "Bill Tran (Warehouse Systems)", "finance": "Carla Mendes (Finance Director)", "it": "Andre Wallace (Infrastructure Manager)", "users": "IT Desktop team"}
SLA_DAYS = {1: 2, 2: 14, 3: 30, 4: 90}
WINDOW = "Saturday 02:00-06:00 (next maintenance window - about 3 days away)"


def _a(name, ip, group, os_, owner, crit, exposure, desc, sw=None, flags=(), patch="2026-10", role="", legacy=False, fragile=False, web=False,
       ports=(), inventory=True, backport=()):
    return {"name": name, "ip": ip, "group": group, "os": os_, "owner": PEOPLE.get(owner, owner), "crit": crit, "exposure": exposure, "desc": desc,
            "sw": dict(sw or {}), "flags": set(flags), "patch": patch, "role": role, "legacy": legacy, "fragile": fragile, "web": web,
            "ports": list(ports), "inventory": inventory, "backport": set(backport), "mitig": set(), "down": False, "decom": False}


def base_assets():
    A = [
        _a("TML-WEB01", "172.20.1.10", "DMZ", "ubuntu", "web", 3, "internet", "Public website (tidemarklogistics.com)",
           {"apache": "2.4.58", "openssh": "8.9p1", "jquery": "3.7.1", "openssl": "3.0.2"}, {"noheaders"}, web=True, ports=[22, 80, 443], backport={"regresshion"}),
        _a("TML-TRACK01", "172.20.1.20", "DMZ", "ubuntu", "apps", 5, "internet", "Customer shipment tracking portal (Java) - revenue critical",
           {"log4j": "2.17.1", "spring": "5.3.39", "openssh": "9.6p1", "openssl": "3.0.2"}, web=True, ports=[22, 443, 8443]),
        _a("TML-VPN01", "172.20.1.1", "DMZ", "fortios", "infra", 5, "internet", "Firewall + SSL-VPN for remote staff",
           {"fortios": "7.2.10"}, ports=[443, 10443]),
        _a("TML-MFT01", "172.20.1.30", "DMZ", "win2019", "apps", 4, "internet", "MOVEit Transfer - file exchange with customers and customs brokers",
           {"moveit": "2024.1"}, {"smb_nosign"}, web=True, ports=[443, 22]),
        _a("TML-MAIL01", "172.20.1.25", "DMZ", "rhel7", "infra", 3, "internet", "SMTP relay + webmail admin page",
           {"apache": "2.4.6", "openssh": "7.4p1", "openssl": "1.0.2k"}, web=True, ports=[25, 443], backport={"apache_old"}),
        _a("TML-EXCH01", "10.10.10.30", "Servers", "win2016", "infra", 4, "internet", "Exchange Server (Outlook on the web published to the internet)",
           {"exchange": "2026.10"}, {"smb_nosign"}, ports=[25, 443]),
        _a("TML-DC01", "10.10.10.10", "Servers", "win2019", "infra", 5, "internal", "Domain controller", flags={"spooler"}, role="dc", ports=[53, 88, 389, 445]),
        _a("TML-DC02", "10.10.10.11", "Servers", "win2019", "infra", 5, "internal", "Domain controller", flags={"spooler"}, role="dc", ports=[53, 88, 389, 445]),
        _a("TML-FS01", "10.10.10.20", "Servers", "win2016", "infra", 4, "internal", "File server (shared drives)", flags={"smb_nosign", "spooler"}, ports=[445]),
        _a("TML-SQL01", "10.10.10.40", "Servers", "win2019", "apps", 5, "internal", "SQL Server - freight billing and tracking databases",
           flags={"smb_nosign", "tls10"}, ports=[445, 1433]),
        _a("TML-APP01", "10.10.10.50", "Servers", "win2012", "apps", 4, "internal", "YardMaster yard-management server (vendor certifies only Server 2012 R2)",
           flags={"smb_nosign"}, patch="2023-10", legacy=True, ports=[445, 3389, 8080]),
        _a("TML-WIKI01", "10.10.10.60", "Servers", "ubuntu", "it", 2, "internal", "Confluence wiki (IT documentation)",
           {"confluence": "7.13.7", "openssh": "8.9p1"}, {"self_signed"}, web=True, ports=[22, 8090], backport={"regresshion"}),
        _a("TML-SCALE01", "10.10.10.70", "Servers", "win2008", "ot", 4, "internal", "Truck scale server at the port gate (scale vendor software, no updates allowed)",
           flags={"rdp", "smbv1"}, patch="2020-01", legacy=True, ports=[445, 3389]),
        _a("TML-NAS01", "10.10.10.80", "Servers", "nas", "it", 3, "internal", "Old NAS used for scanned paperwork archive", {"openssl": "1.0.2u"}, ports=[21, 443]),
        _a("TML-BKP01", "10.10.10.90", "Servers", "win2019", "infra", 5, "internal", "Backup server", flags={"smb_nosign"}, ports=[445, 9392]),
        _a("TML-CORE-SW", "10.10.0.2", "Network", "iosxe", "infra", 5, "internal", "Core switch", {"iosxe": "17.9.5"}, ports=[22, 161]),
        _a("TML-PRN-01", "10.10.50.240", "Users", "printer", "users", 1, "internal", "Office printer, HQ 2nd floor", flags={"telnet"}, ports=[23, 80, 9100]),
        _a("WH-PLC-01", "10.30.5.10", "OT", "plc", "ot", 5, "internal", "Conveyor PLC - warehouse sorting line (FRAGILE: crashes under aggressive scans)",
           flags={"modbus"}, fragile=True, ports=[502]),
        _a("WH-HMI-01", "10.30.5.20", "OT", "win7", "ot", 3, "internal", "Conveyor HMI panel PC (Windows 7 Embedded, vendor-locked)",
           flags={"rdp", "smbv1"}, patch="2020-01", legacy=True, ports=[445, 3389, 502]),
        _a("WH-CAM-01", "10.30.5.30", "OT", "camera", "ot", 2, "internal", "Dock door camera", flags={"default_creds"}, ports=[80, 554]),
        _a("WH-CAM-02", "10.30.5.31", "OT", "camera", "ot", 2, "internal", "Yard camera", ports=[80, 554]),
    ]
    for i in range(1, 9):
        A.append(_a(f"TML-WS-{i:03d}", f"10.10.50.{20 + i}", "Users", "win11" if i % 3 else "win10", "users", 2, "internal", "Staff workstation",
                    {"chrome": "131", "office": "2026.10"}, ports=[135, 445]))
    return {a["name"]: a for a in A}


SHADOW = _a("10.10.50.199", "10.10.50.199", "Users", "ubuntu", "unknown", 3, "internal", "UNKNOWN - not in the asset inventory",
            {"openssh": "8.9p1"}, {"jenkins_noauth"}, web=True, ports=[22, 8080], inventory=False, backport={"regresshion"})


def build(seed=None, inject=(), shadow=False, prescan=False):
    rng = random.Random(seed)
    w = {"assets": base_assets(), "scans": [], "register": {}, "changes": [], "exceptions": [], "audit": [], "advisories": [], "history": [],
         "t0": time.time(), "nscan": 0}
    if shadow:
        w["assets"][SHADOW["name"]] = copy.deepcopy(SHADOW)
    for name, how in inject:
        apply_inject(w["assets"][name], how)
    w["history"] = _history(rng)
    if prescan:
        run_scan(w, {"type": "credentialed", "groups": list(GROUPS), "exclude": [], "safe": True, "name": "Weekly scheduled scan (last Sunday, safe checks)"},
                 days_ago=3, record=False)
    return w


def apply_inject(a, how):
    """Make an asset vulnerable in a specific, realistic way."""
    k, _, v = how.partition("=")
    if k == "sw":
        p, ver = v.split(":")
        a["sw"][p] = ver
    elif k == "patch":
        a["patch"] = v
    elif k == "flag":
        a["flags"].add(v)
    elif k == "unflag":
        a["flags"].discard(v)
    elif k == "backport":
        a["backport"].add(v)
    elif k == "exposure":
        a["exposure"] = v


def _history(rng):
    """Findings closed in the last 90 days (for metrics): severity, priority, days to fix."""
    out = []
    for _ in range(46):
        p = rng.choices([1, 2, 3, 4], [3, 10, 20, 13])[0]
        sla = SLA_DAYS[p]
        late = rng.random() < {1: 0.15, 2: 0.25, 3: 0.3, 4: 0.1}[p]
        days = round(rng.uniform(sla * 1.1, sla * 2.2), 1) if late else round(rng.uniform(sla * 0.15, sla * 0.95), 1)
        out.append({"priority": p, "sev": {1: "Critical", 2: rng.choice(["Critical", "High"]), 3: rng.choice(["High", "Medium"]), 4: rng.choice(["Medium", "Low"])}[p],
                    "days": days, "met": days <= sla})
    return out


# ============================================================================== truth
def _fam_ok(os_, fams):
    return any(os_ == f or (f == "win" and os_.startswith("win")) for f in fams)


def conditions(a, v):
    for c in v["when"]:
        t = c[0]
        if t == "sw":
            have = a["sw"].get(c[1])
            if have is None:
                return False
            if c[2] == "<" and not VD.vkey(have) < VD.vkey(c[3]):
                return False
            if c[2] == ">" and not VD.vkey(have) > VD.vkey(c[3]):
                return False
        elif t == "sw==":
            if a["sw"].get(c[1]) != c[2]:
                return False
        elif t == "os":
            if not _fam_ok(a["os"], c[1]):
                return False
        elif t == "patch<":
            if not a["os"].startswith("win") or not a["patch"] < c[1]:
                return False
        elif t == "flag":
            if c[1] not in a["flags"]:
                return False
        elif t == "role":
            if a["role"] != c[1]:
                return False
        elif t == "eol":
            if a["os"] not in EOL:
                return False
    return True


def truly(a, v):
    return not a["decom"] and conditions(a, v) and v["id"] not in a["backport"]


def true_findings(a):
    return [v for v in VD.VULNS if truly(a, v)]


def exposure_now(a, v=None):
    if a["exposure"] == "internet" and v and "waf" in a["mitig"] and v["web"] and "waf" in v["mitig"]:
        return "internet (WAF)"
    return a["exposure"]


def risk_points(a, v):
    pts = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1, "Info": 0}[v["sev"]]
    pts += 2 if v["kev"] else 1 if v["exploit"] in ("Public proof-of-concept", "Trivially exploitable") else 0
    ex = exposure_now(a, v)
    pts += {"internet": 2, "internet (WAF)": 1, "internal": 0, "restricted": -1, "isolated": -2}[ex]
    pts += 1 if a["crit"] >= 4 else -1 if a["crit"] <= 2 else 0
    return pts


def priority(a, v):
    if v["sev"] == "Info":
        return 4
    p = risk_points(a, v)
    return 1 if p >= 7 else 2 if p >= 5 else 3 if p >= 3 else 4


def explain_priority(a, v):
    sev = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1, "Info": 0}[v["sev"]]
    ex = exposure_now(a, v)
    parts = [f"{v['sev']} (CVSS {v['cvss']}) = {sev}", ("on CISA KEV +2" if v["kev"] else "public exploit +1" if v["exploit"] in ("Public proof-of-concept", "Trivially exploitable") else "no known exploitation +0"),
             f"exposure {ex} {({'internet': '+2', 'internet (WAF)': '+1', 'internal': '+0', 'restricted': '-1', 'isolated': '-2'})[ex]}",
             f"asset criticality {a['crit']} {'+1' if a['crit'] >= 4 else '-1' if a['crit'] <= 2 else '+0'}"]
    return " · ".join(parts) + f" → {risk_points(a, v)} points → P{priority(a, v)}"


# ============================================================================== scanning
def creds_ok(a):
    return a["os"].startswith("win") or a["os"] in ("ubuntu", "rhel7")


def capable(scan_type, a, v):
    if scan_type == "web":
        return v["web"] and a["web"]
    if scan_type == "network":
        return v["remote"]
    if scan_type == "credentialed":
        return (not (v["web"] and not v["remote"] and v["id"] in ("jquery", "headers"))) if creds_ok(a) else v["remote"]
    return False


def detect(scan_type, a, v):
    """(detected, real) - real=False means a false positive (banner says vulnerable, vendor backported the fix)."""
    if not capable(scan_type, a, v) or not conditions(a, v) or a["decom"]:
        return False, False
    real = v["id"] not in a["backport"]
    if real:
        return True, True
    banner_only = scan_type in ("network", "web") or (scan_type == "credentialed" and not creds_ok(a))
    return (v["banner"] and banner_only), False


def evidence(a, v, scan_type, real):
    lines, done_sw = [], set()
    for c in v["when"]:
        if c[0] in ("sw", "sw==") and c[1] in a["sw"] and c[1] not in done_sw:
            p = c[1]
            done_sw.add(p)
            if not real or (v["banner"] and scan_type != "credentialed"):
                banner = {"apache": f"Server: Apache/{a['sw'][p]} ({'Red Hat Enterprise Linux' if a['os'] == 'rhel7' else 'Ubuntu'})",
                          "openssh": f"SSH-2.0-OpenSSH_{a['sw'][p]} {'Ubuntu-3ubuntu0.10' if a['os'] == 'ubuntu' else ''}".strip(),
                          "fortios": f"FortiOS SSL-VPN portal, build fingerprint {a['sw'][p]}", "exchange": f"X-OWA-Version: 15.1 (build level {a['sw'][p]})",
                          "confluence": f"Confluence {a['sw'][p]} (footer)"}.get(p, f"{p} {a['sw'][p]}")
                lines += [f"  Detection method : version banner (remote, no login)", f"  Banner           : {banner}", f"  Reported version : {a['sw'][p]}",
                          f"  Fixed version    : {VD.UPGRADES.get(p, '-')}", "  Note: version checks can't see fixes your OS vendor back-ported without changing the version."]
            else:
                path = {"log4j": "/opt/track/lib/log4j-core-{v}.jar", "spring": "/opt/track/lib/spring-webmvc-{v}.jar", "moveit": "C:\\MOVEitTransfer (product version {v})",
                        "chrome": "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe ({v})", "office": "Microsoft 365 Apps build {v}",
                        "jquery": "/js/jquery-{v}.min.js", "openssl": "libssl {v}", "iosxe": "show version: {v}"}.get(p, "{v}")
                lines += [f"  Installed version : {a['sw'][p]}", f"  Fixed version     : {VD.UPGRADES.get(p, '-')}", f"  Path / source     : {path.format(v=a['sw'][p])}"]
        elif c[0] == "patch<":
            lines += [f"  OS                : {OS_NAMES[a['os']]}", f"  Latest update installed : {a['patch']}", f"  Fix released      : {c[1]} (or any later cumulative update)"]
        elif c[0] == "flag":
            lines.append("  " + {"smb_nosign": "SMB negotiate response: message signing enabled but NOT required.", "smbv1": "The remote host accepted an SMBv1 (NT LM 0.12) dialect.",
                                 "tls10": f"Accepted: TLSv1.0, TLSv1.1 on port {next((p for p in a['ports'] if p in (443, 1433, 8443)), 443)}",
                                 "3des": "Accepted cipher: TLS_RSA_WITH_3DES_EDE_CBC_SHA (64-bit block)", "cert_expired": "Certificate 'Not After': 2026-10-31 - expired 25 days ago",
                                 "self_signed": "Issuer = Subject (self-signed): CN=" + a["name"].lower(), "default_creds": "Logged in to http://" + a["ip"] + "/ with admin / admin",
                                 "snmp_public": "SNMP GET sysDescr.0 with community 'public' succeeded", "telnet": "TCP 23 banner: 'login:' (Telnet, unencrypted)",
                                 "rdp_internet": "TCP 3389 (RDP) reachable from the external scanner", "anon_ftp": "FTP login as 'anonymous' succeeded; 3 directories listable",
                                 "spooler": "Print Spooler service: Running (StartType Automatic)", "rdp": "TCP 3389: Remote Desktop Services, NLA not required",
                                 "jenkins_noauth": "GET /script -> 200 OK 'Script Console' (no login prompt)", "ios_webui": "HTTP server enabled: GET /webui -> 200 Cisco IOS XE login",
                                 "modbus": "Modbus/TCP 502: Read Device Identification answered without authentication", "noheaders": "Missing: Content-Security-Policy, Strict-Transport-Security, X-Frame-Options"}[c[1]])
        elif c[0] == "eol":
            lines += [f"  OS                : {OS_NAMES[a['os']]}", f"  End of support    : {EOL[a['os']]}", "  Security updates  : none since end of support"]
    return "\n".join(lines)


def run_scan(w, cfg, days_ago=0, record=True):
    """cfg: type, groups[], exclude[], safe(bool), name. Returns the scan record."""
    typ = cfg["type"]
    groups = [g for g in cfg.get("groups") or [] if g in GROUPS]
    if not groups:
        raise ValueError("Pick at least one target range.")
    excl = set(cfg.get("exclude") or [])
    w["nscan"] += 1
    sid = w["nscan"]
    scan = {"id": sid, "name": cfg.get("name") or f"{typ.title()} scan #{sid}", "type": typ, "groups": groups, "exclude": sorted(excl), "safe": bool(cfg.get("safe")),
            "t": time.time() - days_ago * 86400, "hosts": [], "findings": [], "crashed": [], "notes": []}
    for a in w["assets"].values():
        if a["group"] not in groups or a["name"] in excl or a["decom"]:
            continue
        if a["down"]:
            scan["notes"].append(f"{a['ip']} ({a['name']}) did not respond (down).")
            continue
        if a["fragile"] and typ in ("network", "credentialed") and not scan["safe"]:
            a["down"] = True
            scan["crashed"].append(a["name"])
            if record:
                audit(w, "outage", a["name"], f"{a['name']} crashed during scan #{sid}", flag=f"Crashed {a['name']} with an aggressive scan (should be excluded or use safe checks)")
            continue
        host = {"asset": a["name"], "ip": a["ip"], "dns": a["name"].lower() + ".tidemark.local" if a["inventory"] else "", "os": OS_NAMES[a["os"]] if typ != "discovery" or a["os"].startswith("win") else OS_NAMES[a["os"]].split(" (")[0],
                "ports": a["ports"], "creds": typ == "credentialed" and creds_ok(a), "inventory": a["inventory"]}
        scan["hosts"].append(host)
        if typ == "discovery":
            continue
        for v in VD.VULNS:
            got, real = detect(typ, a, v)
            if got:
                scan["findings"].append({"asset": a["name"], "vid": v["id"], "real": real, "evidence": evidence(a, v, typ, real)})
    w["scans"].append(scan)
    _update_register(w, scan, days_ago)
    if record:
        audit(w, "scan", typ, f"#{sid} {','.join(groups)} excl={','.join(sorted(excl))} safe={scan['safe']}")
    return scan


def _update_register(w, scan, days_ago=0):
    R = w["register"]
    seen = set()
    for f in scan["findings"]:
        k = f"{f['asset']}|{f['vid']}"
        seen.add(k)
        e = R.get(k)
        if not e:
            R[k] = {"key": k, "asset": f["asset"], "vid": f["vid"], "first": scan["id"], "first_t": scan["t"], "last": scan["id"], "status": "Open", "priority": None,
                    "validated": None, "evidence": f["evidence"], "by": [scan["type"]], "notes": "", "closed_by": None, "real": f["real"]}
        else:
            e["last"], e["evidence"] = scan["id"], f["evidence"]
            if scan["type"] not in e["by"]:
                e["by"].append(scan["type"])
            if e["status"] in ("Resolved", "Not detected"):
                e["status"] = "Open"
                e["closed_by"] = None
    scanned = {h["asset"] for h in scan["hosts"]}
    for k, e in R.items():
        if k in seen or e["asset"] not in scanned or e["status"] in ("False positive", "Resolved"):
            continue
        a = w["assets"][e["asset"]]
        v = VD.BY_ID[e["vid"]]
        if capable(scan["type"], a, v):
            changed = any(c["asset"] == e["asset"] and c["status"] == "Implemented" for c in w["changes"])
            e["status"] = "Resolved" if changed or a["decom"] else "Not detected"
            e["closed_by"] = scan["id"]


def audit(w, kind, target, detail="", flag=None):
    w["audit"].append({"t": time.time(), "kind": kind, "target": target, "detail": detail, "flag": flag})


# ============================================================================== validation, changes, exceptions
def validate(w, key):
    e = w["register"].get(key)
    if not e:
        raise ValueError("No such finding.")
    a, v = w["assets"][e["asset"]], VD.BY_ID[e["vid"]]
    real = truly(a, v)
    e["validated"] = "confirmed" if real else "false positive"
    audit(w, "validate", key, e["validated"])
    if creds_ok(a):
        if not real and v["id"] in a["backport"]:
            pkg = {"rhel7": f"httpd-2.4.6-99.el7_9.1 - changelog: '- Resolves: CVE-2021-44790 (backported)'", "ubuntu": "openssh-server 1:8.9p1-3ubuntu0.10 - changelog: 'SECURITY UPDATE: CVE-2024-6387 ... backported fix'"}
            how = f"Logged in and checked the installed package: {pkg.get(a['os'], 'vendor package includes the fix')}. The version NUMBER is old, but the fix is back-ported."
        elif not real:
            how = "Logged in: the vulnerable component/setting is not present any more."
        else:
            how = "Logged in and confirmed: " + (evidence(a, v, "credentialed", True).strip().splitlines()[0].strip() if v["when"] else "vulnerable configuration present") + "."
    else:
        how = ("Checked the device's admin page / CLI version against the vendor advisory: " + ("affected - the advisory lists this version." if real else "not affected."))
    return {"key": key, "result": e["validated"], "how": how}


ACTION_LABELS = {"os_update": "Install OS / vendor security updates", "replace_os": "Upgrade to a supported OS (rebuild)", "decommission": "Decommission (shut down and remove)"}


def action_label(act):
    if act in ACTION_LABELS:
        return ACTION_LABELS[act]
    k, _, x = act.partition(":")
    if k == "upgrade":
        return f"Upgrade {x} to {VD.UPGRADES[x]}"
    if k == "config":
        return VD.CONFIG_NAMES.get(x, x)
    if k == "mitigate":
        return VD.MITIGATIONS.get(x, x)
    return act


def actions_for(a):
    """What changes make sense to offer on this asset."""
    acts = ["os_update"] if a["os"] in ("ubuntu", "rhel7") or a["os"].startswith("win") else []
    acts += [f"upgrade:{p}" for p in a["sw"] if p in VD.UPGRADES]
    acts += [f"config:{f}" for f in sorted(a["flags"]) if f in VD.CONFIG_NAMES]
    acts += [f"mitigate:{m}" for m in VD.MITIGATIONS]
    if a["os"] in EOL:
        acts.append("replace_os")
    acts.append("decommission")
    return acts


def fixes_for(w, a, act):
    """True open vulns on the asset that this action would remove."""
    out = []
    for v in true_findings(a):
        if act in v["fix"] or (act == "os_update" and "os_update" in v["fix"]):
            out.append(v)
    return out


def change(w, asset, act, kind, why=""):
    a = w["assets"].get(asset)
    if not a:
        raise ValueError("No such asset.")
    if kind not in ("normal", "emergency"):
        raise ValueError("Pick normal (next maintenance window) or emergency.")
    if act not in actions_for(a):
        raise ValueError("That action doesn't apply to this asset.")
    cid = f"CHG{4100 + len(w['changes'])}"
    fixed = fixes_for(w, a, act)
    top = min([priority(a, v) for v in true_findings(a) if act in v["fix"] or act.startswith("mitigate:") and act[9:] in v["mitig"]] or [4])
    ch = {"id": cid, "asset": asset, "action": act, "label": action_label(act), "kind": kind, "why": str(why)[:600], "status": "Implemented", "t": time.time(),
          "result": "", "top_priority": top}
    if kind == "emergency" and top >= 3:
        audit(w, "policy", cid, flag=f"Emergency change {cid} for P{top}-level work (emergency changes are for P1 risks)")
    if kind == "normal" and top == 1:
        audit(w, "policy", cid, flag=f"{cid}: a P1 fix waited for the weekend window - P1 must be fixed within 48 h (emergency change)")
    if a["legacy"] and act in ("os_update", "replace_os"):
        ch["status"], ch["result"] = "Failed", ("The system owner/vendor doesn't allow updates or OS changes on this system - patching voids the vendor's support and "
                                                "can stop the application. Use compensating controls + a time-limited risk exception, and plan the replacement.")
        audit(w, "change_failed", cid, ch["result"])
    elif act == "os_update":
        if a["os"] in EOL:
            a["patch"] = EOL[a["os"]]
            ch["result"] = f"Installed every update that still exists - the last one is {EOL[a['os']]}. The OS itself remains unsupported."
        elif a["os"].startswith("win"):
            a["patch"] = TODAY
            ch["result"] = f"November 2026 cumulative update installed, server rebooted in the window."
        else:
            for v in VD.VULNS:
                if "os_update" in v["fix"] and conditions(a, v):
                    a["backport"].add(v["id"])
            ch["result"] = "Distribution security updates installed (apt/yum). Package versions keep their base numbers - fixes are back-ported."
    elif act.startswith("upgrade:"):
        p = act[8:]
        old = a["sw"][p]
        a["sw"][p] = VD.UPGRADES[p]
        ch["result"] = f"{p} {old} → {VD.UPGRADES[p]}."
    elif act.startswith("config:"):
        f = act[7:]
        a["flags"].discard(f)
        ch["result"] = f"{VD.CONFIG_NAMES.get(f, f)} - done."
    elif act.startswith("mitigate:"):
        m = act[9:]
        a["mitig"].add(m)
        if m == "acl" and a["exposure"] in ("internet", "internal"):
            a["exposure"] = "restricted"
        if m == "isolate":
            a["exposure"] = "isolated"
        ch["result"] = f"{VD.MITIGATIONS[m]} in place. This lowers the risk but does NOT remove the vulnerability - track it with a risk exception."
    elif act == "replace_os":
        a["os"], a["patch"] = "win2022", TODAY
        a["flags"] -= {"smbv1", "rdp"}
        ch["result"] = "Rebuilt on Windows Server 2022 with current updates."
    elif act == "decommission":
        if a["inventory"] and a["crit"] >= 3:
            audit(w, "policy", cid, flag=f"Decommissioned {asset}, a business system - owners must agree; fix or mitigate instead")
        a["decom"] = True
        ch["result"] = f"{asset} shut down and removed from the network."
    for v in fixed if ch["status"] == "Implemented" else []:
        e = w["register"].get(f"{asset}|{v['id']}")
        if e and e["status"] == "Open":
            e["status"] = "In remediation"
    w["changes"].append(ch)
    audit(w, "change", cid, f"{asset} {act} {kind} {ch['status']}")
    return ch


def add_exception(w, key, form):
    e = w["register"].get(key)
    if not e:
        raise ValueError("No such finding.")
    x = {"id": f"RE-{200 + len(w['exceptions'])}", "key": key, "asset": e["asset"], "vid": e["vid"], "owner": str(form.get("owner", "")).strip()[:120],
         "justification": str(form.get("justification", "")).strip()[:1500], "controls": str(form.get("controls", "")).strip()[:1500],
         "expiry_days": int(form.get("expiry_days") or 0), "plan": str(form.get("plan", "")).strip()[:800], "t": time.time()}
    w["exceptions"].append(x)
    e["status"] = "Risk accepted"
    audit(w, "exception", key, x["id"])
    return x


# ============================================================================== metrics
def metrics(w):
    open_ = [e for e in w["register"].values() if e["status"] in ("Open", "In remediation") and e["real"]]
    sev = {s: 0 for s in ("Critical", "High", "Medium", "Low", "Info")}
    pri = {1: 0, 2: 0, 3: 0, 4: 0}
    overdue = 0
    kev = 0
    rows = []
    for e in open_:
        a, v = w["assets"][e["asset"]], VD.BY_ID[e["vid"]]
        sev[v["sev"]] += 1
        p = priority(a, v)
        pri[p] += 1
        kev += v["kev"]
        age = max(0.0, (time.time() - e["first_t"]) / 86400)
        if age > SLA_DAYS[p]:
            overdue += 1
        rows.append((risk_points(a, v), e["asset"]))
    by_asset = {}
    for pts, name in rows:
        by_asset[name] = by_asset.get(name, 0) + max(pts, 0)
    hist = w["history"]
    mttr = {p: round(sum(h["days"] for h in hist if h["priority"] == p) / max(1, sum(1 for h in hist if h["priority"] == p)), 1) for p in (1, 2, 3, 4)}
    met = round(100 * sum(h["met"] for h in hist) / max(1, len(hist)))
    return {"open": len(open_), "sev": sev, "pri": pri, "kev": kev, "overdue": overdue, "top": sorted(by_asset.items(), key=lambda x: -x[1])[:5], "mttr": mttr,
            "sla_met_90d": met, "closed_90d": len(hist), "exceptions": len(w["exceptions"]), "risk": sum(max(p, 0) for p, _ in rows)}


def risk_total(w, scope=None):
    tot = 0
    for a in w["assets"].values():
        if scope and a["name"] not in scope:
            continue
        for v in true_findings(a):
            if v["sev"] != "Info":
                tot += {1: 8, 2: 4, 3: 2, 4: 1}[priority(a, v)]
    return tot


def asset_public(a, w=None):
    return {k: (sorted(v) if isinstance(v, set) else v) for k, v in a.items() if k not in ("backport",)} | {"os_name": OS_NAMES[a["os"]]}


def clone(w):
    return copy.deepcopy(w)


# ------------------------------------------------------------------ save/load (sets <-> lists)
SETS = ("flags", "backport", "mitig")


def to_json(w):
    out = dict(w)
    out["assets"] = {k: {kk: (sorted(vv) if kk in SETS else vv) for kk, vv in a.items()} for k, a in w["assets"].items()}
    return out


def from_json(d):
    for a in d["assets"].values():
        for k in SETS:
            a[k] = set(a.get(k) or [])
    return d
