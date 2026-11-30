"""Fresh, security-flavored practice data for the Academy. Every exercise builds its data from a random.Random, so each run, drill rep and
hidden check gets different (but realistic) usernames, hosts, IPs, ports, log lines and so on. All of it is made up."""
import random

FIRST = ["alice", "bob", "carol", "dave", "erin", "frank", "grace", "heidi", "ivan", "judy", "mallory", "niaj", "olivia", "peggy", "rupert",
         "sybil", "trent", "victor", "walter", "yolanda", "zoe", "marcus", "priya", "tomas", "leah", "omar", "hana", "diego", "maya", "kenji"]
SVC = ["svc_backup", "svc_sql", "svc_web", "svc_scan", "admin", "administrator", "root", "helpdesk", "guest", "test"]
HOSTS = ["WS-0142", "WS-0377", "WS-1093", "LT-2210", "LT-4481", "SRV-DC01", "SRV-FILE02", "SRV-WEB01", "SRV-SQL03", "VPN-GW1", "FW-EDGE",
         "MAIL-01", "JUMP-02", "KIOSK-07", "PRN-3F"]
DOMAINS = ["example.com", "contoso.local", "brightwater.test", "harborpoint.test", "kestrel-logistics.test", "updates-cdn.test", "login-verify.test",
           "invoice-portal.test", "cdn-static.test", "secure-docs.test", "pay-checkout.test", "files-share.test"]
TLDS_BAD = ["login-verify.test", "invoice-portal.test", "secure-docs.test", "pay-checkout.test", "files-share.test", "updates-cdn.test"]
PATHS = ["/login", "/admin", "/invoice.pdf", "/update.exe", "/api/v1/token", "/wp-login.php", "/reset", "/download", "/index.html", "/shell.php"]
EVENTS = ["login_failed", "login_success", "file_deleted", "admin_added", "service_installed", "usb_inserted", "password_reset", "vpn_connect",
          "malware_detected", "firewall_block"]
SEVERITIES = ["low", "medium", "high", "critical"]
PORTS = {21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "dns", 80: "http", 110: "pop3", 139: "netbios", 143: "imap", 443: "https",
         445: "smb", 1433: "mssql", 3306: "mysql", 3389: "rdp", 5900: "vnc", 8080: "http-alt"}
RISKY_PORTS = [21, 23, 139, 445, 3389, 5900]
COUNTRIES = ["US", "CA", "GB", "DE", "NL", "BR", "RU", "CN", "KP", "IR", "NG", "IN", "JP", "FR"]
HEX = "0123456789abcdef"


def user(r):
    return r.choice(FIRST)


def users(r, n):
    return r.sample(FIRST, n)


def host(r):
    return r.choice(HOSTS)


def private_ip(r):
    k = r.randrange(3)
    if k == 0:
        return f"10.{r.randrange(0, 256)}.{r.randrange(0, 256)}.{r.randrange(1, 255)}"
    if k == 1:
        return f"192.168.{r.randrange(0, 256)}.{r.randrange(1, 255)}"
    return f"172.{r.randrange(16, 32)}.{r.randrange(0, 256)}.{r.randrange(1, 255)}"


def public_ip(r):
    while True:
        a = r.choice([23, 31, 45, 52, 66, 77, 89, 91, 103, 104, 141, 151, 162, 185, 193, 198, 203, 209])
        ip = f"{a}.{r.randrange(0, 256)}.{r.randrange(0, 256)}.{r.randrange(1, 255)}"
        return ip


def ip(r):
    return public_ip(r) if r.random() < 0.5 else private_ip(r)


def port(r):
    return r.choice(list(PORTS))


def domain(r, bad=None):
    if bad is True:
        return r.choice(TLDS_BAD)
    return r.choice(DOMAINS)


def url(r, bad=None):
    scheme = r.choice(["http", "https"])
    return f"{scheme}://{domain(r, bad)}{r.choice(PATHS)}"


def sha256(r):
    return "".join(r.choice(HEX) for _ in range(64))


def md5(r):
    return "".join(r.choice(HEX) for _ in range(32))


def time_str(r, hour=None):
    h = r.randrange(0, 24) if hour is None else hour
    return f"{h:02d}:{r.randrange(60):02d}:{r.randrange(60):02d}"


def date_str(r):
    return f"2026-{r.randrange(1, 13):02d}-{r.randrange(1, 29):02d}"


def auth_line(r, ok=None, who=None, src=None):
    ok = r.random() < 0.4 if ok is None else ok
    who = who or user(r)
    src = src or ip(r)
    return f"{date_str(r)} {time_str(r)} sshd: {'Accepted' if ok else 'Failed'} password for {who} from {src} port {r.randrange(40000, 65000)}"


def pick_distinct(r, pool, n):
    return r.sample(list(pool), n)


def rng(seed=None):
    return random.Random(seed)
