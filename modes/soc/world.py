"""The simulated company for SOC Analyst mode: Kestrel Logistics.

Assets, identities, the internet around them, and how every kind of log line is built.
Background ("normal day") events are generated deterministically per minute from a session seed, so the SIEM can
search hours of history without storing it. All internet addresses come from the IANA documentation ranges
(192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24) so no real address is ever involved.
"""
import hashlib
import random
import time

ORG = "Kestrel Logistics"
DOMAIN = "kestrellogistics.example"
AD_DOMAIN = "KESTREL"
OFFICE_IP = "192.0.2.10"        # HQ internet egress (Houston)
VPN_IP = "192.0.2.50"           # VPN concentrator egress (Dallas data centre)

SERVERS = {
    "FW01":   {"ip": "10.0.0.1",   "role": "Perimeter firewall", "owner": "Network team", "crit": "Critical", "os": "PAN-OS", "zone": "Edge"},
    "DC01":   {"ip": "10.10.0.5",  "role": "Domain controller (Active Directory, DNS)", "owner": "IT", "crit": "Critical", "os": "Windows Server 2022", "zone": "Servers"},
    "DC02":   {"ip": "10.10.0.6",  "role": "Domain controller (backup)", "owner": "IT", "crit": "Critical", "os": "Windows Server 2022", "zone": "Servers"},
    "WEB01":  {"ip": "10.10.1.10", "role": "Public web server - customer tracking portal", "owner": "Web team", "crit": "High", "os": "Ubuntu 22.04", "zone": "DMZ"},
    "MAIL01": {"ip": "10.10.1.20", "role": "Email security gateway", "owner": "IT", "crit": "High", "os": "Appliance", "zone": "DMZ"},
    "DB01":   {"ip": "10.10.2.20", "role": "Customer & shipment database", "owner": "DBA team", "crit": "Critical", "os": "Ubuntu 22.04", "zone": "Servers"},
    "FS01":   {"ip": "10.10.2.30", "role": "File server (department shares)", "owner": "IT", "crit": "High", "os": "Windows Server 2022", "zone": "Servers"},
    "APP01":  {"ip": "10.10.2.40", "role": "Dispatch / routing application", "owner": "Dispatch IT", "crit": "High", "os": "Windows Server 2019", "zone": "Servers"},
    "BKP01":  {"ip": "10.10.3.30", "role": "Backup server (nightly off-site backup)", "owner": "IT", "crit": "High", "os": "Windows Server 2022", "zone": "Servers"},
    "SCCM01": {"ip": "10.10.3.40", "role": "Endpoint management (patches, software deploys)", "owner": "IT", "crit": "High", "os": "Windows Server 2022", "zone": "Servers"},
    "VULN01": {"ip": "10.10.5.20", "role": "Vulnerability scanner (weekly authorised scans)", "owner": "Security team", "crit": "Medium", "os": "Ubuntu 22.04", "zone": "Security"},
    "DNS01":  {"ip": "10.10.0.53", "role": "Internal DNS resolver", "owner": "IT", "crit": "High", "os": "Ubuntu 22.04", "zone": "Servers"},
    "PROXY01": {"ip": "10.10.0.80", "role": "Web proxy", "owner": "Network team", "crit": "High", "os": "Appliance", "zone": "Edge"},
}

USERS = {
    "amoreno":  {"name": "Alice Moreno", "dept": "Accounting", "title": "Accounts Payable Specialist", "host": "WS01", "city": "Houston"},
    "btran":    {"name": "Bob Tran", "dept": "Dispatch", "title": "Dispatcher", "host": "WS02", "city": "Houston"},
    "cdiaz":    {"name": "Carol Diaz", "dept": "Finance", "title": "Financial Analyst", "host": "WS03", "city": "Houston"},
    "dokafor":  {"name": "Dave Okafor", "dept": "Warehouse", "title": "Warehouse Supervisor", "host": "WS04", "city": "Beaumont"},
    "jsmith":   {"name": "Jordan Smith", "dept": "IT", "title": "Systems Administrator", "host": "WS05", "city": "Houston", "admin": True},
    "ewalsh":   {"name": "Erin Walsh", "dept": "HR", "title": "HR Generalist", "host": "WS06", "city": "Houston"},
    "fliu":     {"name": "Frank Liu", "dept": "Sales", "title": "Account Executive (travels often)", "host": "WS07", "city": "Dallas", "traveler": True},
    "gkim":     {"name": "Grace Kim", "dept": "Executive", "title": "Chief Financial Officer", "host": "WS08", "city": "Houston", "vip": True},
    "hrivera":  {"name": "Hank Rivera", "dept": "IT", "title": "Help Desk Technician", "host": "WS09", "city": "Houston", "admin": True},
    "ipatel":   {"name": "Ivy Patel", "dept": "Dispatch", "title": "Dispatcher", "host": "WS10", "city": "Houston"},
    "jromero":  {"name": "Jose Romero", "dept": "Finance", "title": "Payroll Specialist", "host": "WS11", "city": "Houston"},
    "knguyen":  {"name": "Kim Nguyen", "dept": "Customer Service", "title": "CS Representative", "host": "WS12", "city": "Galveston"},
    "lbrooks":  {"name": "Liam Brooks", "dept": "Sales", "title": "Sales Manager (travels often)", "host": "WS13", "city": "Houston", "traveler": True},
    "mshah":    {"name": "Mira Shah", "dept": "Legal", "title": "Corporate Counsel", "host": "WS14", "city": "Houston", "vip": True},
    "nortiz":   {"name": "Nate Ortiz", "dept": "Warehouse", "title": "Forklift Operator (shared kiosk)", "host": "WS15", "city": "Beaumont"},
    "pchen":    {"name": "Priya Chen", "dept": "Executive", "title": "Chief Executive Officer", "host": "WS16", "city": "Houston", "vip": True},
    "rcole":    {"name": "Ray Cole", "dept": "IT", "title": "Network Engineer", "host": "WS17", "city": "Houston", "admin": True},
    "sward":    {"name": "Sara Ward", "dept": "Marketing", "title": "Marketing Coordinator", "host": "WS18", "city": "Houston"},
}
SERVICE_ACCOUNTS = {
    "svc_backup": {"desc": "Backup service (BKP01)", "host": "BKP01"},
    "svc_sccm":   {"desc": "Endpoint management push account (SCCM01)", "host": "SCCM01"},
    "svc_web":    {"desc": "Web application database account (WEB01 → DB01)", "host": "WEB01"},
    "svc_scan":   {"desc": "Vulnerability scanner credentials (VULN01)", "host": "VULN01"},
    "deploy":     {"desc": "Web deployment pipeline (SSH key)", "host": "SCCM01"},
}
WORKSTATIONS = {}
for _u, _d in USERS.items():
    n = int(_d["host"][2:])
    WORKSTATIONS[_d["host"]] = {"ip": f"10.20.{1 + n // 10}.{100 + n}", "role": f"Workstation - {_d['name']} ({_d['dept']})",
                                "owner": _d["name"], "crit": "High" if _d.get("vip") or _d.get("admin") else "Medium",
                                "os": "Windows 11", "zone": "Workstations", "user": _u}
HOSTS = {**SERVERS, **WORKSTATIONS}
IP2HOST = {h["ip"]: n for n, h in HOSTS.items()}
ADMINS = [u for u, d in USERS.items() if d.get("admin")]

# known-good services (domain -> category)
GOOD_DOMAINS = {
    "outlook.office365.com": "Webmail", "login.microsoftonline.com": "Business", "teams.microsoft.com": "Business",
    "www.google.com": "Search Engines", "www.bing.com": "Search Engines", "update.microsoft.com": "Software Updates",
    "ctldl.windowsupdate.com": "Software Updates", "definitionupdates.microsoft.com": "Software Updates",
    "www.kestrellogistics.example": "Business", "track.kestrellogistics.example": "Business",
    "maps.googleapis.com": "Business", "www.fedex.com": "Business", "www.ups.com": "Business", "api.weather.gov": "Government",
    "cdn.jsdelivr.net": "Content Delivery", "zoom.us": "Business", "github.com": "Technology", "www.linkedin.com": "Social Media",
    "www.youtube.com": "Streaming Media", "news.ycombinator.com": "News", "www.cnn.com": "News", "adobe.com": "Software Updates",
    "dropbox.com": "File Sharing", "salesforce.com": "Business", "docusign.net": "Business", "ocsp.digicert.com": "Technology",
}
PROC_NORMAL = [("chrome.exe", "explorer.exe"), ("EXCEL.EXE", "explorer.exe"), ("OUTLOOK.EXE", "explorer.exe"),
               ("Teams.exe", "explorer.exe"), ("msedge.exe", "explorer.exe"), ("WINWORD.EXE", "explorer.exe"),
               ("notepad.exe", "explorer.exe"), ("AcroRd32.exe", "explorer.exe"), ("Zoom.exe", "explorer.exe"),
               ("svchost.exe", "services.exe"), ("OneDrive.exe", "explorer.exe"), ("taskmgr.exe", "explorer.exe")]
UA_NORMAL = ["Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
             "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_2) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
             "Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148",
             "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
             "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131.0 Mobile Safari/537.36"]
UA_BOTS = ["Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
           "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)", "UptimeRobot/2.0"]
WEB_PATHS = ["/", "/track", "/track?id=KL{n}", "/login", "/static/app.js", "/static/style.css", "/img/logo.png",
             "/api/v1/shipments/{n}", "/api/v1/status", "/contact", "/careers", "/favicon.ico"]

# address pools - all documentation ranges
POOL_INTERNET = [f"203.0.113.{i}" for i in range(2, 255)] + [f"198.51.100.{i}" for i in range(2, 255)]
POOL_BENIGN = [f"192.0.2.{i}" for i in range(60, 250)]          # home ISPs, mobile, partners, customers
HOME_ISPS = ["Comcast Cable", "AT&T Internet", "Spectrum", "T-Mobile USA", "Verizon Wireless"]


def _h(*parts):
    return hashlib.sha256(":".join(map(str, parts)).encode()).hexdigest()


def internet_ip(rng):
    return rng.choice(POOL_INTERNET)


def benign_ip(rng):
    return rng.choice(POOL_BENIGN)


def ts(t, fmt="iso"):
    g = time.gmtime(t)
    if fmt == "syslog":
        return time.strftime("%b %d %H:%M:%S", g)
    if fmt == "apache":
        return time.strftime("%d/%b/%Y:%H:%M:%S +0000", g)
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", g)


def hip(host):
    return HOSTS.get(host, {}).get("ip", "10.20.9.99")


# ================================================================== event builders (one per log source)
def ev_linux(t, host, action, user, src_ip, invalid=False, method="password", proc="sshd"):
    pid = int(t * 7) % 40000 + 1000
    if action == "failure":
        msg = f"Failed password for {'invalid user ' if invalid else ''}{user} from {src_ip} port {int(t) % 30000 + 30000} ssh2"
    elif action == "success":
        msg = f"Accepted {method} for {user} from {src_ip} port {int(t) % 30000 + 30000} ssh2"
    else:
        msg = action
    return {"_time": t, "index": "linux", "sourcetype": "linux_secure", "host": host, "app": proc,
            "action": action if action in ("failure", "success") else "info", "user": user, "src_ip": src_ip,
            "_raw": f"{ts(t, 'syslog')} {host.lower()} {proc}[{pid}]: {msg}"}


WIN_NAMES = {4624: "An account was successfully logged on", 4625: "An account failed to log on", 4634: "An account was logged off",
             4648: "A logon was attempted using explicit credentials", 4672: "Special privileges assigned to new logon",
             4688: "A new process has been created", 4697: "A service was installed in the system",
             4698: "A scheduled task was created", 4720: "A user account was created", 4722: "A user account was enabled",
             4724: "An attempt was made to reset an account's password", 4725: "A user account was disabled",
             4728: "A member was added to a security-enabled global group", 4732: "A member was added to a security-enabled local group",
             4740: "A user account was locked out", 4768: "A Kerberos authentication ticket (TGT) was requested",
             4769: "A Kerberos service ticket was requested", 4771: "Kerberos pre-authentication failed", 4776: "The computer attempted to validate the credentials for an account",
             1102: "The audit log was cleared", 7045: "A new service was installed in the system", 5001: "Microsoft Defender real-time protection was disabled",
             4104: "PowerShell script block logged"}


def ev_win(t, code, host, user, **kw):
    channel = "System" if code == 7045 else "Microsoft-Windows-Windows Defender/Operational" if code == 5001 else \
        "Microsoft-Windows-PowerShell/Operational" if code == 4104 else "Security"
    e = {"_time": t, "index": "wineventlog", "sourcetype": f"WinEventLog:{channel}", "host": host, "EventCode": code,
         "signature": WIN_NAMES.get(code, ""), "user": user,
         "action": "failure" if code in (4625, 4771) else "success"}
    parts = [f"{ts(t)} {host} {channel} EventCode={code} \"{WIN_NAMES.get(code, '')}\" Account={AD_DOMAIN}\\{user}"]
    for k, v in kw.items():
        if v not in ("", None):
            e[k] = v
            parts.append(f"{k}={v if ' ' not in str(v) else chr(34) + str(v) + chr(34)}")
    e["_raw"] = " ".join(parts)
    return e


def ev_edr(t, host, user, process, parent, cmd, sha=None, action="allowed", signature="", signed=True, path=""):
    sha = sha or _h(process, cmd)[:64]
    e = {"_time": t, "index": "edr", "sourcetype": "edr:process", "host": host, "user": user, "process": process,
         "parent": parent, "cmd": cmd, "sha256": sha, "action": action, "signed": "true" if signed else "false"}
    if path:
        e["path"] = path
    if signature:
        e["signature"] = signature
        e["sourcetype"] = "edr:detection"
        e["_raw"] = (f"{ts(t)} {host} EDR detection signature=\"{signature}\" action={action} user={user} process={process} "
                     f"parent={parent} sha256={sha} cmd=\"{cmd}\"")
    else:
        e["_raw"] = (f"{ts(t)} {host} EDR process_start user={user} process={process} parent={parent} signed={e['signed']} "
                     f"sha256={sha} cmd=\"{cmd}\"")
    return e


def ev_dns(t, host, query, rcode="NOERROR", qtype="A", answer=""):
    labels = query.split(".")
    domain = ".".join(labels[-2:]) if len(labels) >= 2 else query
    e = {"_time": t, "index": "dns", "sourcetype": "dns:query", "host": "DNS01", "src": host, "src_ip": hip(host),
         "query": query, "domain": domain, "query_len": len(query), "qtype": qtype, "rcode": rcode}
    if answer:
        e["answer"] = answer
    e["_raw"] = f"{ts(t)} DNS01 client={hip(host)} ({host}) query={query} type={qtype} rcode={rcode}{' answer=' + answer if answer else ''}"
    return e


def ev_proxy(t, host, user, url, bytes_out, bytes_in, category, method="GET", status=200, action="allowed", ua=""):
    dom = url.split("/")[2] if "://" in url else url
    ua = ua or UA_NORMAL[0]
    return {"_time": t, "index": "proxy", "sourcetype": "proxy:access", "host": "PROXY01", "src": host, "src_ip": hip(host),
            "user": user, "url": url, "dest_domain": dom, "bytes_out": bytes_out, "bytes_in": bytes_in, "category": category,
            "http_method": method, "status": status, "action": action, "useragent": ua,
            "_raw": f"{ts(t)} PROXY01 {action.upper()} user={user} src={hip(host)} {method} {url} status={status} out={bytes_out} in={bytes_in} category=\"{category}\" ua=\"{ua}\""}


def ev_fw(t, action, src_ip, dest_ip, dest_port, proto="TCP", bytes_out=0, bytes_in=0, rule=""):
    rule = rule or ("default-deny-inbound" if action == "blocked" and not src_ip.startswith("10.") else
                    "allow-outbound-web" if action == "allowed" and dest_port in (80, 443) else "allow-internal" if action == "allowed" else "deny-rule")
    e = {"_time": t, "index": "firewall", "sourcetype": "pan:traffic", "host": "FW01", "action": action, "src_ip": src_ip,
         "dest_ip": dest_ip, "dest_port": dest_port, "transport": proto, "bytes_out": bytes_out, "bytes_in": bytes_in, "rule": rule}
    if src_ip in IP2HOST:
        e["src"] = IP2HOST[src_ip]
    if dest_ip in IP2HOST:
        e["dest"] = IP2HOST[dest_ip]
    e["_raw"] = (f"{ts(t)} FW01 TRAFFIC {action} rule={rule} {proto} {src_ip}:{int(t * 13) % 50000 + 10000} -> {dest_ip}:{dest_port} "
                 f"bytes_out={bytes_out} bytes_in={bytes_in}")
    return e


def ev_web(t, src_ip, method, uri, status, size, ua):
    return {"_time": t, "index": "web", "sourcetype": "access_combined", "host": "WEB01", "src_ip": src_ip, "http_method": method,
            "uri": uri, "uri_path": uri.split("?")[0], "status": status, "bytes": size, "useragent": ua,
            "_raw": f'{src_ip} - - [{ts(t, "apache")}] "{method} {uri} HTTP/1.1" {status} {size} "-" "{ua}"'}


def ev_signin(t, user, src_ip, city, country, result="success", mfa="passed", app="Microsoft 365", isp="", reason=""):
    e = {"_time": t, "index": "signin", "sourcetype": "azuread:signin", "host": "EntraID", "user": f"{user}@{DOMAIN}",
         "src_user": user, "src_ip": src_ip, "city": city, "country": country, "result": result, "mfa": mfa, "app": app, "isp": isp}
    if reason:
        e["reason"] = reason
    e["_raw"] = (f"{ts(t)} EntraID SignIn user={user}@{DOMAIN} app=\"{app}\" ip={src_ip} location=\"{city}, {country}\" "
                 f"isp=\"{isp}\" result={result} mfa={mfa}{' reason=' + chr(34) + reason + chr(34) if reason else ''}")
    return e


def ev_vpn(t, user, src_ip, city, assigned, action="connect", country="US"):
    return {"_time": t, "index": "vpn", "sourcetype": "vpn:session", "host": "VPN01", "user": user, "src_ip": src_ip,
            "city": city, "country": country, "assigned_ip": assigned, "action": action,
            "_raw": f"{ts(t)} VPN01 user={user} action={action} src_ip={src_ip} location=\"{city}, {country}\" assigned={assigned} egress={VPN_IP}"}


def ev_mail(t, sender, recipient, subject, action="delivered", attachment="", url="", spf="pass", dkim="pass", dmarc="pass", reply_to=""):
    e = {"_time": t, "index": "email", "sourcetype": "mail:gateway", "host": "MAIL01", "sender": sender, "recipient": recipient,
         "subject": subject, "action": action, "spf": spf, "dkim": dkim, "dmarc": dmarc}
    if attachment:
        e["attachment"] = attachment
    if url:
        e["url"] = url
    if reply_to:
        e["reply_to"] = reply_to
    e["_raw"] = (f"{ts(t)} MAIL01 {action} from=<{sender}> to=<{recipient}> subject=\"{subject}\" spf={spf} dkim={dkim} dmarc={dmarc}"
                 f"{' reply_to=<' + reply_to + '>' if reply_to else ''}{' attachment=' + chr(34) + attachment + chr(34) if attachment else ''}"
                 f"{' url=' + url if url else ''}")
    return e


INDEXES = {
    "linux": "Linux authentication logs (SSH, sudo) from the Linux servers",
    "wineventlog": "Windows event logs (Security, System, Defender, PowerShell) from domain controllers, servers and workstations",
    "edr": "Endpoint detection & response: process starts and detections on every Windows machine",
    "dns": "Every DNS lookup made through the internal resolver DNS01",
    "proxy": "Every web request from staff, through PROXY01",
    "firewall": "Traffic allowed and blocked by the perimeter firewall FW01",
    "web": "Access logs of the public customer portal on WEB01",
    "signin": "Microsoft 365 / Entra ID cloud sign-ins",
    "vpn": "Remote-access VPN connections",
    "email": "Inbound email processed by the mail gateway MAIL01",
}


# ================================================================== normal day
DEFAULT_NOISE = {"level": 1.0, "web": True, "dns": True, "proxy": True, "edr": True, "win": True, "fw": True, "linux": True,
                 "signin": True, "vpn": True, "email": True, "weird": True}


def background(minute, seed, profile=None):
    """Every ordinary event in one UTC minute. Deterministic per (seed, minute, profile).

    profile: dict like DEFAULT_NOISE - 'level' scales volume (0.2 quiet ... 3 very busy); each source can be switched off;
             'weird' adds benign-but-suspicious-looking activity (admin scripts, scanners, travel, backups) that real
             SOCs see every day and must learn to recognise as normal.
    """
    p = {**DEFAULT_NOISE, **(profile or {})}
    lvl = float(p["level"])
    rng = random.Random(f"{seed}:{minute}:{lvl}")
    base = minute * 60
    hour = time.gmtime(base).tm_hour
    local = (hour - 6) % 24                                   # company runs on US Central time
    busy = (1.0 if 7 <= local < 19 else 0.2) * lvl
    out = []
    users = list(USERS)
    T = lambda: base + rng.random() * 60
    n = lambda lo, hi, f=1.0: max(0, int(round(rng.randint(lo, hi) * f)))

    if p["web"]:
        for _ in range(n(3, 9, max(0.4, busy))):
            st = rng.choice([200] * 14 + [301, 302, 304, 404])
            path = rng.choice(WEB_PATHS).format(n=rng.randint(100000, 999999))
            out.append(ev_web(T(), benign_ip(rng), "POST" if path == "/login" and rng.random() < .5 else "GET", path, st,
                              0 if st == 304 else rng.randint(300, 48000), rng.choice(UA_NORMAL)))
        if rng.random() < 0.35 * lvl:
            out.append(ev_web(T(), benign_ip(rng), "GET", rng.choice(["/robots.txt", "/", "/sitemap.xml", "/track"]), 200, rng.randint(200, 9000), rng.choice(UA_BOTS)))
        if rng.random() < 0.25 * lvl:                         # internet background: random probes that get 404
            out.append(ev_web(T(), internet_ip(rng), "GET", rng.choice(["/.env", "/wp-login.php", "/phpmyadmin/", "/.git/config", "/admin"]),
                              404, 162, rng.choice(UA_NORMAL[:2] + ["python-requests/2.31.0", "curl/8.4.0"])))
    if p["dns"]:
        for _ in range(n(4, 10, busy)):
            u = rng.choice(users)
            q = rng.choice(list(GOOD_DOMAINS))
            out.append(ev_dns(T(), USERS[u]["host"], q))
        if rng.random() < 0.12 * busy:
            out.append(ev_dns(T(), USERS[rng.choice(users)]["host"], rng.choice(["outlok.office365.com", "gooogle.com", "fedx.com"]), rcode="NXDOMAIN"))
        if rng.random() < 0.3 * lvl:
            out.append(ev_dns(T(), rng.choice(["SCCM01", "BKP01", "DC01"]), rng.choice(["update.microsoft.com", "ctldl.windowsupdate.com", "ocsp.digicert.com"])))
    if p["proxy"]:
        for _ in range(n(2, 6, busy)):
            u = rng.choice(users)
            d = rng.choice(list(GOOD_DOMAINS))
            out.append(ev_proxy(T(), USERS[u]["host"], u, f"https://{d}/{rng.choice(['', 'api/v2', 'mail', 'search?q=freight', 'watch', 'files'])}",
                                rng.randint(300, 6000), rng.randint(2000, 600000), GOOD_DOMAINS[d], ua=rng.choice(UA_NORMAL[:2])))
        if rng.random() < 0.08 * busy:
            u = rng.choice(users)
            out.append(ev_proxy(T(), USERS[u]["host"], u, rng.choice(["http://free-games-online.example/play", "http://torrent-search.example/q"]),
                                700, 0, rng.choice(["Games", "Peer-to-Peer"]), status=403, action="blocked"))
    if p["edr"]:
        for _ in range(n(1, 4, busy)):
            u = rng.choice(users)
            pr, par = rng.choice(PROC_NORMAL)
            out.append(ev_edr(T(), USERS[u]["host"], u, pr, par, f"\"C:\\Program Files\\{pr}\"", path=f"C:\\Program Files\\{pr}"))
    if p["win"]:
        if rng.random() < 0.7 * busy:
            u = rng.choice(users)
            out.append(ev_win(T(), 4624, "DC01", u, src_ip=hip(USERS[u]["host"]), logon_type=rng.choice([2, 3, 3, 7]), workstation=USERS[u]["host"]))
        if rng.random() < 0.4 * busy:
            u = rng.choice(users)
            out.append(ev_win(T(), 4634, "DC01", u, logon_type=3, workstation=USERS[u]["host"]))
        if rng.random() < 0.08 * lvl:                         # someone mistypes their password
            u = rng.choice(users)
            out.append(ev_win(T(), 4625, "DC01", u, src_ip=hip(USERS[u]["host"]), logon_type=2, status="0xC000006A",
                              failure_reason="Unknown user name or bad password", workstation=USERS[u]["host"]))
        if rng.random() < 0.25 * busy:                        # admins log on with privileges
            u = rng.choice(ADMINS)
            out.append(ev_win(T(), 4672, rng.choice(["DC01", "FS01", "SCCM01"]), u, logon_type=rng.choice([3, 10])))
        if rng.random() < 0.3 * busy:
            u = rng.choice(users)
            out.append(ev_win(T(), 4768, "DC01", u, src_ip=hip(USERS[u]["host"]), ticket_encryption="0x12", status="0x0"))
        if rng.random() < 0.25 * busy:
            u = rng.choice(users)
            out.append(ev_win(T(), 4769, "DC01", u, service_name=rng.choice(["FS01$", "APP01$", "SCCM01$"]), ticket_encryption="0x12", src_ip=hip(USERS[u]["host"])))
    if p["fw"]:
        for _ in range(n(2, 6, max(0.5, lvl))):               # the internet knocking all day
            out.append(ev_fw(T(), "blocked", internet_ip(rng), rng.choice(["10.10.1.10", "10.10.1.20", OFFICE_IP]),
                             rng.choice([22, 23, 445, 3389, 8080, 1433, 5900, 3306, 25, 21])))
        for _ in range(n(2, 6, busy)):
            u = rng.choice(users)
            out.append(ev_fw(T(), "allowed", hip(USERS[u]["host"]), benign_ip(rng), 443, bytes_out=rng.randint(800, 60000), bytes_in=rng.randint(2000, 900000)))
        if rng.random() < 0.4 * lvl:
            out.append(ev_fw(T(), "allowed", benign_ip(rng), "10.10.1.10", 443, bytes_out=rng.randint(2000, 80000), bytes_in=rng.randint(400, 6000), rule="allow-web-portal"))
    if p["linux"]:
        if rng.random() < 0.55 * lvl:                         # SSH brute-force noise from the internet (always happening)
            ip = internet_ip(rng)
            for _ in range(rng.randint(1, 3)):
                u = rng.choice(["root", "admin", "test", "ubuntu", "oracle", "postgres", "user", "pi"])
                out.append(ev_linux(T(), "WEB01", "failure", u, ip, invalid=u not in ("root",)))
        if rng.random() < 0.12:
            out.append(ev_linux(T(), "WEB01", "success", "deploy", hip("SCCM01"), method="publickey"))
        if rng.random() < 0.06 * busy:
            out.append(ev_linux(T(), rng.choice(["DB01", "WEB01"]), "success", "jsmith", hip("WS05"), method="publickey"))
    if p["signin"]:
        if rng.random() < 0.45 * busy:
            u = rng.choice(users)
            home = rng.random() < 0.3
            out.append(ev_signin(T(), u, benign_ip(rng) if home else OFFICE_IP, USERS[u]["city"], "US",
                                 isp=rng.choice(HOME_ISPS) if home else "Kestrel HQ (AT&T Fiber)", mfa="passed" if home else "not required (trusted network)"))
    if p["vpn"]:
        if rng.random() < 0.08 * busy:
            u = rng.choice([x for x in users if USERS[x].get("traveler")] + ["jsmith", "rcole"])
            out.append(ev_vpn(T(), u, benign_ip(rng), rng.choice(["Dallas", "Austin", "Houston", "Denver", "Atlanta"]), f"172.16.8.{rng.randint(10, 200)}"))
    if p["email"]:
        for _ in range(n(0, 3, busy)):
            u = rng.choice(users)
            snd = rng.choice(["noreply@fedex.example", "billing@vendor-supplies.example", "news@freightweekly.example",
                              f"{rng.choice(users)}@{DOMAIN}", "support@zoom.example", "hr@benefits-provider.example"])
            out.append(ev_mail(T(), snd, f"{u}@{DOMAIN}", rng.choice(["Your shipment update", "Invoice #" + str(rng.randint(10000, 99999)),
                                                                      "Weekly freight news", "Meeting notes", "Re: route changes",
                                                                      "Benefits enrollment reminder", "Your Zoom meeting starts soon"])))
        if rng.random() < 0.15 * busy:
            u = rng.choice(users)
            out.append(ev_mail(T(), rng.choice(["promo@deals-today.example", "winner@prize-claim.example"]), f"{u}@{DOMAIN}",
                               rng.choice(["You've WON!!!", "Limited time offer"]), action="quarantined", spf="fail", dmarc="fail"))

    if p["weird"]:
        weird(out, rng, base, local, lvl)
    out.sort(key=lambda e: e["_time"])
    return out


def weird(out, rng, base, local, lvl):
    """Benign activity that LOOKS suspicious. A good analyst learns these are normal here."""
    T = lambda: base + rng.random() * 60
    # IT's nightly maintenance script uses encoded PowerShell (documented in the change calendar)
    if local == 2 and rng.random() < 0.5:
        out.append(ev_edr(T(), "SCCM01", "svc_sccm", "powershell.exe", "CcmExec.exe",
                          "powershell.exe -NoProfile -ExecutionPolicy Bypass -EncodedCommand " +
                          "UwB0AGEAcgB0AC0AUwBlAHIAdgBpAGMAZQAgAHcAdQBhAHUAcwBlAHIAdgA=", signed=True))
    # nightly backup: big transfer to the off-site provider
    if local in (1, 2, 3) and rng.random() < 0.6:
        out.append(ev_fw(T(), "allowed", hip("BKP01"), "192.0.2.200", 443, bytes_out=rng.randint(400_000_000, 900_000_000), bytes_in=rng.randint(20000, 90000), rule="allow-backup-offsite"))
    # weekly authorised vulnerability scan (Tuesday nights, local 22-24)
    wd = time.gmtime(base - 6 * 3600).tm_wday
    if wd == 1 and local in (22, 23) and rng.random() < 0.9:
        for _ in range(rng.randint(5, 15)):
            dst = rng.choice(list(HOSTS))
            out.append(ev_fw(T(), "allowed", hip("VULN01"), hip(dst), rng.choice([21, 22, 23, 25, 80, 135, 139, 443, 445, 1433, 3306, 3389, 5985, 8080]), rule="allow-internal"))
    # travelling sales staff sign in from other cities
    if rng.random() < 0.05 * lvl:
        u = rng.choice(["fliu", "lbrooks"])
        out.append(ev_signin(T(), u, benign_ip(rng), rng.choice(["Chicago", "Atlanta", "Denver", "Phoenix"]), "US", isp=rng.choice(["T-Mobile USA", "Hotel WiFi (Hilton)", "AT&T Wireless"])))
    # help desk resets passwords and unlocks accounts during the day
    if 8 <= local < 18 and rng.random() < 0.04 * lvl:
        u = rng.choice(list(USERS))
        out.append(ev_win(T(), 4724, "DC01", "hrivera", target_user=u))
    # admins RDP to servers
    if 8 <= local < 18 and rng.random() < 0.05 * lvl:
        a = rng.choice(ADMINS)
        out.append(ev_win(T(), 4624, rng.choice(["FS01", "APP01", "SCCM01"]), a, logon_type=10, src_ip=hip(USERS[a]["host"]), workstation=USERS[a]["host"]))
    # software deploys spawn installers from SCCM
    if rng.random() < 0.03 * lvl:
        h = rng.choice([USERS[u]["host"] for u in USERS])
        out.append(ev_edr(T(), h, "SYSTEM", "msiexec.exe", "CcmExec.exe", "msiexec.exe /i \"C:\\Windows\\ccmcache\\7f\\AdobeReaderUpdate.msi\" /qn"))


# ================================================================== threat intel feed
INTEL = {}       # the fixed, always-known feed (below)
CURRENT = None   # while a scenario is being built: the per-session intel it adds (see scenarios.build)


def intel_add(ioc, kind, verdict, desc, first_seen="2026-10-01", source="Kestrel TI feed"):
    entry = {"ioc": ioc, "type": kind, "verdict": verdict, "desc": desc, "first_seen": first_seen, "source": source}
    (CURRENT if CURRENT is not None else INTEL)[ioc] = entry


for _ip, _d in [("203.0.113.66", "Known SSH brute-force botnet node"), ("203.0.113.99", "Credential-stuffing proxy network"),
                ("198.51.100.23", "Cobalt Strike team server (reported by ISAC)"), ("198.51.100.77", "Commodity scanner (Shodan-like)")]:
    intel_add(_ip, "ip", "malicious" if "Cobalt" in _d or "stuffing" in _d else "suspicious", _d)
for _ip in POOL_BENIGN[:10]:
    intel_add(_ip, "ip", "clean", "Residential ISP address - no reports")
intel_add("192.0.2.200", "ip", "clean", "Kestrel's off-site backup provider (contracted)")
intel_add("192.0.2.10", "ip", "clean", "Kestrel HQ internet egress")
intel_add("192.0.2.50", "ip", "clean", "Kestrel VPN egress (Dallas data centre)")


def lookup(ioc, extra=None):
    ioc = str(ioc).strip()
    if extra and ioc in extra:
        return extra[ioc]
    if ioc in INTEL:
        return INTEL[ioc]
    if ioc in IP2HOST:
        return {"ioc": ioc, "type": "ip", "verdict": "internal", "desc": f"Internal address - {IP2HOST[ioc]} ({HOSTS[IP2HOST[ioc]]['role']})", "source": "Asset inventory"}
    if ioc.startswith(("10.", "172.16.", "192.168.")):
        return {"ioc": ioc, "type": "ip", "verdict": "internal", "desc": "Private address (RFC 1918) - not on the internet", "source": "RFC 1918"}
    if ioc in GOOD_DOMAINS or any(ioc.endswith("." + d) for d in GOOD_DOMAINS):
        return {"ioc": ioc, "type": "domain", "verdict": "clean", "desc": f"Well-known service ({GOOD_DOMAINS.get(ioc, 'Business')})", "source": "Reputation"}
    if ioc.endswith(DOMAIN):
        return {"ioc": ioc, "type": "domain", "verdict": "internal", "desc": "Kestrel's own domain", "source": "Asset inventory"}
    return {"ioc": ioc, "type": "unknown", "verdict": "unknown", "desc": "No intelligence on this indicator. Unknown is not the same as safe.", "source": "-"}


def asset(name):
    name = str(name).upper()
    if name in HOSTS:
        return {"name": name, **HOSTS[name]}
    return None


def identity(user):
    user = str(user).split("@")[0].split("\\")[-1].lower()
    if user in USERS:
        d = USERS[user]
        return {"user": user, **d, "email": f"{user}@{DOMAIN}", "admin": bool(d.get("admin")), "vip": bool(d.get("vip")),
                "workstation": d["host"], "workstation_ip": hip(d["host"])}
    if user in SERVICE_ACCOUNTS:
        return {"user": user, "name": user, "dept": "Service account", "title": SERVICE_ACCOUNTS[user]["desc"], "service": True}
    return None
