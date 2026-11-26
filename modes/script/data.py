"""Script Lab - fake data generators. Every function takes a random.Random so the same seed always rebuilds the
same files. Values that tasks sort are kept to lowercase letters / digits / dots, so Python, Bash (LC_ALL=C) and
PowerShell all sort them the same way."""
import base64
import ipaddress
from datetime import datetime, timedelta

USERS = ["root", "admin", "alice", "bob", "carol", "dave", "ubuntu", "oracle", "test", "guest", "postgres", "jsmith", "deploy"]
REAL_USERS = ["alice", "bob", "carol", "jsmith", "deploy"]
STAFF = ["abarnes", "bchen", "cdiaz", "dokafor", "egarcia", "fliu", "gkhan", "hmoss", "ilopez", "jsmith", "kwong", "lnovak"]
HOSTS = ["web01", "db01", "app02", "bastion", "mail01", "fs01", "dc01"]
LEVELS = ["INFO", "INFO", "INFO", "WARN", "ERROR", "DEBUG"]
MESSAGES = {
    "INFO": ["request served in 120ms", "user session started", "cache warmed", "health check ok", "job finished", "backup completed"],
    "WARN": ["disk usage at 85 percent", "slow query detected", "retrying connection", "certificate expires soon", "login denied for svc_report"],
    "ERROR": ["connection refused by upstream", "authentication failed for service account", "database timeout after 30s",
              "permission denied writing report", "Access denied for user backup"],
    "DEBUG": ["payload size 512 bytes", "thread pool resized", "config reloaded"],
}


def public_ip(rng):
    while True:
        ip = ipaddress.IPv4Address(rng.randint(0x01000000, 0xDFFFFFFF))
        if ip.is_global:
            return str(ip)


def private_ip(rng):
    return f"10.{rng.randint(0, 255)}.{rng.randint(0, 255)}.{rng.randint(1, 254)}"


def start_time(rng):
    return datetime(2026, rng.randint(1, 12), rng.randint(1, 28), rng.randint(0, 20), rng.randint(0, 59), rng.randint(0, 59))


def times(rng, n, gap=(1, 90), t=None):
    t = t or start_time(rng)
    out = []
    for _ in range(n):
        t += timedelta(seconds=rng.randint(*gap))
        out.append(t)
    return out


def syslog_ts(t):
    return f"{t:%b} {t.day:>2} {t:%H:%M:%S}"


def distinct_weights(rng, n, lo=2, hi=30):
    """n different positive integers - so 'top' answers and count-sorted lists never tie."""
    return rng.sample(range(lo, hi + 1), n)


# ------------------------------------------------------------------ app.log  (DATE TIME LEVEL HOST MESSAGE...)
def app_log(rng, n=None):
    lines = []
    for t in times(rng, n or rng.randint(25, 45)):
        lvl = rng.choice(LEVELS)
        lines.append(f"{t:%Y-%m-%d %H:%M:%S} {lvl} {rng.choice(HOSTS)} {rng.choice(MESSAGES[lvl])}")
    for need in ("ERROR", "WARN"):
        if not any(f" {need} " in l for l in lines):
            k = rng.randrange(len(lines))
            p = lines[k].split(" ", 4)
            lines[k] = f"{p[0]} {p[1]} {need} {p[3]} {rng.choice(MESSAGES[need])}"
    return lines


# ------------------------------------------------------------------ auth.log (sshd)
def auth_log(rng, attackers=None, succeed=None, n=None):
    """Returns (lines, fails) - fails = [{"user", "ip", "t"}] for every 'Failed password' line.
    Attackers get distinct weights so the busiest one is unique."""
    attackers = attackers or [public_ip(rng) for _ in range(rng.randint(3, 6))]
    weights = distinct_weights(rng, len(attackers), 1, 25)
    legit = [private_ip(rng) for _ in range(3)]
    fails, lines = [], []
    for t in times(rng, n or rng.randint(70, 130)):
        ts, pid, port, r = syslog_ts(t), rng.randint(1000, 40000), rng.randint(30000, 65000), rng.random()
        if r < 0.55:
            ip = rng.choices(attackers, weights)[0]
            user = rng.choice(USERS)
            invalid = user not in REAL_USERS and user != "root" and rng.random() < 0.8
            who = f"invalid user {user}" if invalid else user
            lines.append(f"{ts} web01 sshd[{pid}]: Failed password for {who} from {ip} port {port} ssh2")
            fails.append({"user": user, "ip": ip, "t": t})
        elif r < 0.62:
            lines.append(f"{ts} web01 sshd[{pid}]: Invalid user {rng.choice(USERS)} from {rng.choices(attackers, weights)[0]} port {port}")
        elif r < 0.75:
            lines.append(f"{ts} web01 sshd[{pid}]: Accepted {rng.choice(['password', 'publickey'])} for {rng.choice(REAL_USERS)} from {rng.choice(legit)} port {port} ssh2")
        elif r < 0.83:
            lines.append(f"{ts} web01 sshd[{pid}]: pam_unix(sshd:session): session opened for user {rng.choice(REAL_USERS)}(uid=1001) by (uid=0)")
        elif r < 0.91:
            lines.append(f"{ts} web01 sshd[{pid}]: Connection closed by {rng.choices(attackers, weights)[0]} port {port} [preauth]")
        else:
            lines.append(f"{ts} web01 CRON[{pid}]: pam_unix(cron:session): session opened for user root(uid=0) by (uid=0)")
    if not fails:
        return auth_log(rng, attackers, succeed, n)
    if succeed is None:
        succeed = rng.random() < 0.4
    if succeed:
        counts = {a: sum(1 for f in fails if f["ip"] == a) for a in attackers}
        top = max(attackers, key=lambda a: counts[a])
        k = len(lines) - rng.randint(1, max(1, len(lines) // 6))
        lines.insert(k, f"{lines[k - 1][:15]} web01 sshd[{rng.randint(1000, 40000)}]: Accepted password for {rng.choice(REAL_USERS)} from {top} port {rng.randint(30000, 65000)} ssh2")
    return lines, fails


# ------------------------------------------------------------------ Apache combined access.log
NORMAL_UAS = ["Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
              "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_6) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15",
              "Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0",
              "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148", "curl/8.5.0"]
SCANNER_UAS = ["Mozilla/5.00 (Nikto/2.5.0) (Evasions:None) (Test:000123)", "sqlmap/1.8.2#stable (https://sqlmap.org)",
               "Mozilla/5.0 (compatible; Nmap Scripting Engine; https://nmap.org/book/nse.html)", "gobuster/3.6",
               "masscan/1.3 (https://github.com/robertdavidgraham/masscan)"]
PATHS = ["/", "/index.html", "/about", "/login", "/api/v1/items", "/static/app.js", "/static/style.css", "/docs/guide.html",
         "/admin", "/wp-login.php", "/.env", "/backup.zip", "/search?q=pumps", "/account/settings", "/api/v1/orders"]
STATUSES = [200, 200, 200, 200, 301, 302, 304, 400, 401, 403, 404, 404, 500, 503]
SQLI = ["/api/v1/items?id=1%27%20UNION%20SELECT%20username,password%20FROM%20users--", "/login?user=admin%27--",
        "/search?q=%27%20OR%201=1--", "/api/v1/orders?id=5%20UNION%20SELECT%20null,version()--",
        "/account?id=1%27%20AND%20SLEEP(5)--"]


def access_log(rng, scanners=True, sqli=0, n=None):
    """Returns (lines, rows). rows: {"ip", "method", "path", "status", "size", "ua", "t"}"""
    clients = [public_ip(rng) for _ in range(rng.randint(6, 10))]
    scan_ips = [public_ip(rng) for _ in range(rng.randint(2, 4))] if scanners else []
    rows = []
    for t in times(rng, n or rng.randint(80, 140)):
        if scan_ips and rng.random() < 0.25:
            ip, ua = rng.choice(scan_ips), rng.choice(SCANNER_UAS)
        else:
            ip, ua = rng.choice(clients), rng.choice(NORMAL_UAS)
        status = rng.choice(STATUSES)
        rows.append({"ip": ip, "method": rng.choice(["GET", "GET", "GET", "POST", "HEAD"]), "path": rng.choice(PATHS), "status": status,
                     "size": 0 if status == 304 else rng.randint(0, 50000), "ua": ua, "t": t})
    for _ in range(sqli):
        k = rng.randint(len(rows) // 3, len(rows) - 1)
        ip = rng.choice(scan_ips or clients)
        rows.insert(k, {"ip": ip, "method": "GET", "path": rng.choice(SQLI), "status": rng.choice([200, 500, 403]),
                        "size": rng.randint(200, 90000), "ua": SCANNER_UAS[1], "t": rows[k - 1]["t"]})
    lines = [f'{r["ip"]} - - [{r["t"]:%d/%b/%Y:%H:%M:%S} -0600] "{r["method"]} {r["path"]} HTTP/1.1" {r["status"]} {r["size"]} "-" "{r["ua"]}"' for r in rows]
    return lines, rows


def b64(s):
    return base64.b64encode(s.encode()).decode()


def ps_enc(s):
    return base64.b64encode(s.encode("utf-16-le")).decode()


def text(lines):
    return "\n".join(lines) + "\n"
