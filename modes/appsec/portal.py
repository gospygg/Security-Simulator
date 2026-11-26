"""AppSec - the deliberately vulnerable practice portal ("Brightwater Customer Portal").

Runs ONLY on 127.0.0.1:8767 (a different origin from the app, so nothing you inject here can touch Security Simulator itself).
An 'attacker site' for CSRF practice runs on 127.0.0.1:8768. Nothing here ever makes a real outbound network request or runs a
real system command: the 'ping tool', SSRF fetcher and file system are simulated.

Every vulnerability has a LEVEL:
  low     wide open
  medium  a naive filter / partial fix that can be bypassed
  high    fixed properly (the secure-coding reference)
The portal records EVENTS when an attack succeeds; missions and Free Roam check those.

All traffic is recorded for the Proxy (HTTP history), can be held by Intercept, and can be replayed by Repeater/Intruder.
"""
import base64
import hashlib
import hmac
import html
import json
import re
import secrets
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, unquote_plus, urlencode, urlparse

PORT, ATTACKER_PORT, HOST = 8767, 8768, "127.0.0.1"
ORIGIN = f"http://{HOST}:{PORT}"
ATTACKER = f"http://{HOST}:{ATTACKER_PORT}"
VULNS = ["sqli", "xss", "idor", "access", "traversal", "redirect", "cmdi", "ssrf", "session", "jwt", "csrf", "brute", "misconfig"]
VULN_NAMES = {"sqli": "SQL injection", "xss": "Cross-site scripting", "idor": "IDOR (object access)", "access": "Admin access control",
              "traversal": "Path traversal", "redirect": "Open redirect", "cmdi": "Command injection", "ssrf": "SSRF",
              "session": "Session IDs & cookies", "jwt": "JWT API auth", "csrf": "CSRF", "brute": "Login brute force",
              "misconfig": "Misconfiguration & info leaks"}

_lock = threading.RLock()
STATE = {}
HISTORY = []          # [{id, t, req_raw, method, url, status, length, mime, resp_raw, source, ms}]
INTERCEPT = {"on": False, "queue": {}, "scope": "all"}
EXPLOIT = {"html": "<!-- Your exploit page. It's served at http://127.0.0.1:8768/ -->\n<h1>Totally harmless page</h1>\n"}
_servers = []


# ============================================================================== state
def reset(levels=None, seed=None):
    """Fresh portal: new database, new secrets (flags), chosen levels. Clears events (not the proxy history)."""
    rng = secrets.SystemRandom() if seed is None else __import__("random").Random(seed)
    tok = lambda: "".join(rng.choice("abcdef0123456789") for _ in range(10))
    with _lock:
        db = sqlite3.connect(":memory:", check_same_thread=False)
        db.executescript("""
          CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, password TEXT, role TEXT, email TEXT, note TEXT, balance REAL);
          CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, price REAL);
          CREATE TABLE comments (id INTEGER PRIMARY KEY, author TEXT, body TEXT, t REAL);""")
        flags = {k: f"FLAG{{{k}-{tok()}}}" for k in ("admin_note", "config", "metadata", "backup", "debug", "jdoe_note", "internal")}
        users = [(1, "admin", "Adm!n-" + tok(), "admin", "it-admin@brightwater.example", "Root DB creds are in config.php. " + flags["admin_note"], 0),
                 (2, "jdoe", "summer2024", "user", "jdoe@mail.example", "Gate code 4417. " + flags["jdoe_note"], 182.40),
                 (3, "mlee", rng.choice(["dragon", "sunshine", "letmein", "football", "monkey"]), "user", "mlee@mail.example", "Pay by the 15th.", 96.10),
                 (4, "you", "Password1!", "user", "you@mail.example", "My own account.", 54.25),
                 (5, "svc_billing", "Billing#" + tok(), "service", "billing@brightwater.example", "Service account - do not log in.", 0)]
        db.executemany("INSERT INTO users VALUES (?,?,?,?,?,?,?)", users)
        db.executemany("INSERT INTO products VALUES (?,?,?)", [(1, "Smart thermostat", 129.0), (2, "Solar panel kit", 899.0), (3, "Surge protector", 24.5),
                                                               (4, "Heat pump service", 149.0), (5, "Smart meter upgrade", 0.0), (6, "EV charger", 549.0)])
        db.executemany("INSERT INTO comments (author, body, t) VALUES (?,?,?)",
                       [("jdoe", "My bill doubled this month?", time.time() - 7200), ("mlee", "Outage on Elm St since 9am.", time.time() - 3600)])
        db.commit()
        STATE.clear()
        STATE.update(db=db, levels={v: "low" for v in VULNS}, flags=flags, events=[], sessions={}, counter=1000, jwt_secret="brightwater",
                     fails={}, issued=set(), seed=seed, gen=secrets.token_hex(3), started=time.time(), users={u[1]: u for u in users})
        if levels:
            set_levels(levels)
        EXPLOIT["html"] = "<!-- Your exploit page. It's served at http://127.0.0.1:8768/ -->\n<h1>Totally harmless page</h1>\n"


def set_levels(levels):
    with _lock:
        for k, v in (levels or {}).items():
            if k in VULNS and v in ("low", "medium", "high"):
                STATE["levels"][k] = v


def lv(v):
    return STATE["levels"][v]


def event(name, detail=""):
    with _lock:
        if not any(e["name"] == name for e in STATE["events"][-200:]):
            STATE["events"].append({"name": name, "detail": str(detail)[:300], "t": time.time()})


def events():
    return list(STATE.get("events", []))


def public_state():
    if not STATE:
        reset()
    return {"levels": dict(STATE["levels"]), "events": events(), "origin": ORIGIN, "attacker": ATTACKER, "running": bool(_servers)}


# ============================================================================== simulated file system / internal network
def _files():
    f = STATE["flags"]
    return {
        "/var/www/portal/files/invoice-2026-10.txt": "Brightwater Utilities - Invoice 2026-10\nAccount: you\nAmount due: $54.25\n",
        "/var/www/portal/files/invoice-2026-11.txt": "Brightwater Utilities - Invoice 2026-11\nAccount: you\nAmount due: $61.80\n",
        "/var/www/portal/files/terms.txt": "Terms of service. Be nice to the grid.\n",
        "/var/www/portal/config.php": f"<?php\n$db_host = 'db01.internal';\n$db_user = 'portal';\n$db_pass = 'Pg-Prod-2026!';\n// {f['config']}\n",
        "/etc/passwd": "root:x:0:0:root:/root:/bin/bash\nwww-data:x:33:33:www-data:/var/www:/usr/sbin/nologin\nportal:x:1001:1001::/home/portal:/bin/bash\n",
        "/etc/hostname": "web01\n",
    }


INTERNAL = {
    "169.254.169.254/latest/meta-data/": "ami-id\nhostname\niam/\ninstance-id\n",
    "169.254.169.254/latest/meta-data/iam/security-credentials/portal-role": None,      # filled with the flag
    "localhost:8080/admin": "Internal admin console (not exposed to the internet).",
    "internal-db:5432/": "PostgreSQL 15 - authentication required",
}


def _internal(host, path):
    key = f"{host}{path}"
    if key == "169.254.169.254/latest/meta-data/iam/security-credentials/portal-role":
        event("ssrf", key)
        return json.dumps({"AccessKeyId": "ASIA" + STATE["flags"]["metadata"][5:15].upper(), "SecretAccessKey": "wJalr...EXAMPLEKEY",
                           "Token": STATE["flags"]["metadata"]}, indent=1)
    if key in INTERNAL:
        if host != "169.254.169.254" or path.endswith("/"):
            event("ssrf_internal", key)
        return INTERNAL[key]
    return None


# ============================================================================== request/response helpers
class Req:
    def __init__(self, method, target, headers, body=b"", source="browser"):
        self.method = method.upper()
        self.target = target
        u = urlparse(target)
        self.path = u.path or "/"
        self.query = {k: v[0] for k, v in parse_qs(u.query, keep_blank_values=True).items()}
        self.headers = {k.lower(): v for k, v in headers.items()}
        self.body = body.decode("utf-8", "replace") if isinstance(body, bytes) else (body or "")
        self.form = {k: v[0] for k, v in parse_qs(self.body, keep_blank_values=True).items()} \
            if "application/x-www-form-urlencoded" in self.headers.get("content-type", "") else {}
        self.cookies = {}
        for part in self.headers.get("cookie", "").split(";"):
            if "=" in part:
                k, v = part.strip().split("=", 1)
                self.cookies[k] = v
        self.source = source
        self.ip = self.headers.get("x-forwarded-for", "127.0.0.1").split(",")[0].strip()

    def raw(self):
        hdr = "".join(f"{k.title()}: {v}\r\n" for k, v in self.headers.items())
        return f"{self.method} {self.target} HTTP/1.1\r\n{hdr}\r\n{self.body}"


class Resp:
    def __init__(self, body="", status=200, ctype="text/html; charset=utf-8"):
        self.status = status
        self.body = body
        self.headers = [("Content-Type", ctype)]
        self.cookies = []

    def header(self, k, v):
        self.headers.append((k, v))
        return self

    def cookie(self, name, value, flags=""):
        self.cookies.append(f"{name}={value}; Path=/{flags}")
        return self

    def all_headers(self):
        h = list(self.headers) + [("Set-Cookie", c) for c in self.cookies]
        if lv("misconfig") == "high":
            h += [("Content-Security-Policy", f"default-src 'self'; frame-ancestors http://127.0.0.1:8766"), ("X-Content-Type-Options", "nosniff"),
                  ("Referrer-Policy", "same-origin")]
        else:
            h += [("Server", "Apache/2.4.29 (Ubuntu) PHP/7.2.24"), ("X-Powered-By", "PHP/7.2.24")]
        return h

    def raw(self):
        b = self.body.encode() if isinstance(self.body, str) else self.body
        hdr = "".join(f"{k}: {v}\r\n" for k, v in self.all_headers())
        return f"HTTP/1.1 {self.status} {STATUS.get(self.status, '')}\r\n{hdr}Content-Length: {len(b)}\r\n\r\n" + b.decode("utf-8", "replace")


STATUS = {200: "OK", 302: "Found", 400: "Bad Request", 401: "Unauthorized", 403: "Forbidden", 404: "Not Found", 429: "Too Many Requests", 500: "Internal Server Error"}


def redirect(loc):
    r = Resp("", 302)
    r.header("Location", loc)
    return r


def parse_raw(raw):
    """Parse an HTTP request typed in Repeater / edited in Intercept."""
    raw = raw.replace("\r\n", "\n")
    head, _, body = raw.partition("\n\n")
    lines = head.split("\n")
    parts = lines[0].split()
    if len(parts) < 2:
        raise ValueError("The first line must look like:  GET /path HTTP/1.1")
    headers = {}
    for l in lines[1:]:
        if ":" in l:
            k, v = l.split(":", 1)
            headers[k.strip()] = v.strip()
    target = parts[1]
    if target.startswith("http"):
        u = urlparse(target)
        target = u.path + ("?" + u.query if u.query else "")
    if body and not any(k.lower() == "content-type" for k in headers):
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    return Req(parts[0], target, headers, body.rstrip("\n"))


# ============================================================================== page chrome
CSS = """body{font-family:Segoe UI,Arial,sans-serif;margin:0;background:#f4f6f8;color:#1d2733}a{color:#0b6bcb}
header{background:#0f3d5e;color:#fff;padding:10px 22px;display:flex;gap:18px;align-items:center}header b{font-size:18px}header a{color:#cfe6ff;text-decoration:none}
main{max-width:900px;margin:22px auto;background:#fff;padding:20px 26px;border-radius:8px;box-shadow:0 1px 4px #0002}
input,textarea,select{padding:7px;border:1px solid #bcc7d3;border-radius:4px;font:inherit}button{padding:7px 14px;background:#0f3d5e;color:#fff;border:0;border-radius:4px;cursor:pointer}
table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #e3e8ee;padding:6px;text-align:left}.err{background:#fde8e8;color:#8a1c1c;padding:8px;border-radius:4px}
.ok{background:#e6f6ec;color:#17603a;padding:8px;border-radius:4px}pre{background:#f0f3f6;padding:10px;overflow:auto}small{color:#667}
#xssbar{position:fixed;bottom:0;left:0;right:0;background:#b00020;color:#fff;padding:8px 14px;font-weight:bold;display:none}"""
HOOK = """<script>(function(){function hit(k,a){try{var b=document.getElementById('xssbar');if(b){b.style.display='block';b.textContent='XSS fired: '+k+'('+a+')';}
var i=new Image();i.src='/_lab/xss?page='+encodeURIComponent(location.pathname)+'&how='+k+'&arg='+encodeURIComponent(String(a).slice(0,80));}catch(e){}}
window.alert=function(a){hit('alert',a)};window.prompt=function(a){hit('prompt',a);return ''};window.confirm=function(a){hit('confirm',a);return true};})();</script>"""


def page(title, body, req=None):
    user = current_user(req) if req else None
    nav = (f'<a href="/">Home</a><a href="/search">Products</a><a href="/support">Support</a><a href="/download?file=terms.txt">Terms</a>'
           f'<a href="/tools/ping">Network check</a><a href="/fetch">Bill import</a>')
    who = (f'<span style="margin-left:auto">Signed in as <b>{html.escape(user[1])}</b> · <a href="/account?id={user[0]}">My account</a> · <a href="/logout">Sign out</a></span>'
           if user else '<span style="margin-left:auto"><a href="/login">Sign in</a></span>')
    return Resp(f"<!doctype html><html><head><meta charset='utf-8'><title>{html.escape(title)} - Brightwater Customer Portal</title>{HOOK}<style>{CSS}</style></head>"
                f"<body><div id='xssbar'></div><header><b>⚡ Brightwater Utilities</b>{nav}{who}</header><main><h2>{html.escape(title)}</h2>{body}</main></body></html>")


def esc_for(v, text):
    """XSS output handling per level."""
    level = lv(v)
    if level == "high":
        return html.escape(text)
    if level == "medium":
        return re.sub(r"<script[^>]*>|</script>", "", text)          # naive: strips <script> tags only (case-sensitive)
    return text


# ============================================================================== sessions
def _new_sid(username):
    STATE["counter"] += 1
    s = lv("session")
    if s == "low":
        return base64.b64encode(f"{username}:{STATE['counter']}".encode()).decode()
    if s == "medium":
        return hashlib.md5(username.encode()).hexdigest()
    return secrets.token_urlsafe(24)


def current_user(req):
    if req is None:
        return None
    sid = req.cookies.get("sid", "")
    with _lock:
        name = STATE["sessions"].get(sid)
        if name is None and sid:
            s = lv("session")
            guess = None
            if s == "low":
                try:
                    guess = base64.b64decode(sid + "==").decode().split(":")[0]
                except Exception:
                    guess = None
            elif s == "medium":
                guess = next((u for u in STATE["users"] if hashlib.md5(u.encode()).hexdigest() == sid), None)
            if guess in STATE["users"]:
                name = guess
                if guess != "you":
                    event("session_hijack", f"forged sid for {guess}")
        return STATE["users"].get(name) if name else None


def _jwt(payload, alg="HS256", secret=None):
    enc = lambda d: base64.urlsafe_b64encode(json.dumps(d, separators=(",", ":")).encode()).decode().rstrip("=")
    h = enc({"alg": alg, "typ": "JWT"})
    p = enc(payload)
    if alg == "none":
        return f"{h}.{p}."
    sig = hmac.new((secret or STATE["jwt_secret"]).encode(), f"{h}.{p}".encode(), hashlib.sha256).digest()
    return f"{h}.{p}." + base64.urlsafe_b64encode(sig).decode().rstrip("=")


def _issue(payload):
    tok = _jwt(payload, secret=None if lv("jwt") != "high" else STATE["flags"]["internal"])
    STATE["issued"].add(tok)
    return tok


def _jwt_read(tok):
    pad = lambda s: s + "=" * (-len(s) % 4)
    try:
        h, p, sig = tok.split(".")
        hd = json.loads(base64.urlsafe_b64decode(pad(h)))
        pl = json.loads(base64.urlsafe_b64decode(pad(p)))
    except Exception:
        return None, "Malformed token"
    level = lv("jwt")
    alg = str(hd.get("alg", ""))
    if alg.lower() == "none":
        if level == "low":
            return pl, None
        return None, "alg 'none' rejected"
    secret = STATE["jwt_secret"] if level != "high" else STATE["flags"]["internal"]
    good = base64.urlsafe_b64encode(hmac.new(secret.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest()).decode().rstrip("=")
    if not hmac.compare_digest(good, sig):
        return None, "Invalid signature"
    return pl, None


# ============================================================================== routes
def handle(req):
    """The whole portal. Returns a Resp."""
    with _lock:
        if not STATE:
            reset()
        stale = req.cookies.get("gen") not in (None, STATE["gen"])
        if stale:                           # cookies from before the portal was reset: forget them (and tell the browser to)
            req.cookies = {}
        try:
            r = _route(req)
        except sqlite3.Error as e:
            if lv("misconfig") == "high":
                r = page("Error", "<p class='err'>Something went wrong. Please try again.</p>", req)
            else:
                event("sql_error", str(e))
                r = page("Database error", f"<p class='err'>SQLite error: {html.escape(str(e))}</p><pre>{html.escape(getattr(e, 'query', ''))}</pre>"
                                           f"<small>Stack: portal/search.php line 41 → db.php line 12</small>", req)
            r.status = 500
        if stale:
            for c in ("sid", "role", "uid", "token", "gen"):
                r.cookie(c, "", "; Max-Age=0")
        return r


def _route(req):
    p = req.path
    if p == "/":
        return home(req)
    if p == "/_lab/xss":
        where = req.query.get("page", "/").strip("/").split("/")[0] or "home"
        event("xss_" + re.sub(r"[^a-z]", "", where.lower()), req.query.get("arg", ""))
        event("xss", where)
        return Resp("", 200, "image/gif")
    if p == "/login":
        return login(req)
    if p == "/logout":
        r = redirect("/")
        STATE["sessions"].pop(req.cookies.get("sid", ""), None)
        return r.cookie("sid", "", "; Max-Age=0").cookie("role", "", "; Max-Age=0")
    if p == "/search":
        return search(req)
    if p == "/account":
        return account(req)
    if p == "/account/email":
        return change_email(req)
    if p == "/admin" or p.startswith("/admin/"):
        return admin(req)
    if p == "/download":
        return download(req)
    if p == "/goto":
        return goto(req)
    if p == "/support":
        return support(req)
    if p == "/tools/ping":
        return ping(req)
    if p == "/fetch":
        return fetch(req)
    if p == "/api/login":
        return api_login(req)
    if p == "/api/me":
        return api_me(req)
    if p == "/api/products":
        return api_products(req)
    if p == "/robots.txt":
        return Resp("User-agent: *\nDisallow: /admin\nDisallow: /backup/\nDisallow: /debug\n", 200, "text/plain")
    if p.startswith("/backup"):
        if lv("misconfig") == "high":
            return Resp("Not found", 404, "text/plain")
        if p in ("/backup", "/backup/"):
            event("dir_listing", p)
            return Resp("<html><body><h1>Index of /backup</h1><pre><a href='/backup/portal-db.sql.bak'>portal-db.sql.bak</a>     2026-10-02 03:00  4.1K\n"
                        "<a href='/backup/old-site.zip'>old-site.zip</a>          2025-12-11 22:14  1.2M</pre></body></html>")
        if p == "/backup/portal-db.sql.bak":
            event("backup_leak", p)
            return Resp(f"-- portal DB dump\nINSERT INTO users VALUES (1,'admin','{STATE['users']['admin'][2]}','admin');\n-- {STATE['flags']['backup']}\n", 200, "text/plain")
        return Resp("Not found", 404, "text/plain")
    if p == "/debug":
        if lv("misconfig") == "high":
            return Resp("Not found", 404, "text/plain")
        event("debug_page", p)
        return page("Debug info", f"<pre>APP_ENV=development\nDEBUG=true\nSECRET_KEY={STATE['flags']['debug']}\nJWT_SECRET=***\nDB_HOST=db01.internal\n"
                                  f"PHP 7.2.24 / Apache 2.4.29</pre>", req)
    return Resp("<h1>404 Not Found</h1>", 404)


def home(req):
    u = current_user(req)
    return page("Customer portal", f"""<p>Welcome{(', ' + html.escape(u[1])) if u else ''}! Pay bills, report outages and shop energy products.</p>
      <ul><li><a href="/search">Browse products</a></li><li><a href="/support">Support messages</a></li><li><a href="/download?file=invoice-2026-11.txt">Latest invoice</a></li>
      <li><a href="/tools/ping">Network check tool</a></li><li><a href="/fetch">Import a bill from a URL</a></li><li><a href="/goto?url=/search">Shop deals</a></li></ul>
      <small>Practice login: <b>you</b> / <b>Password1!</b></small>""", req)


# ---------------------------------------------------------------- SQL injection (login + search) / brute force / sessions
def login(req):
    msg = ""
    if req.method == "POST":
        u, pw = req.form.get("username", ""), req.form.get("password", "")
        key = u + "|" + (req.ip if lv("brute") == "medium" else "")
        fails = STATE["fails"].get(key, 0)
        total_fails = STATE["fails"].get("total|" + u, 0)
        if lv("brute") != "low" and fails >= 5:
            r = page("Sign in", "<p class='err'>Too many failed attempts. Account locked for 15 minutes.</p>", req)
            r.status = 429
            return r
        row = _login_query(u, pw)
        if row:
            if row[2] != pw:
                event("sqli_login", f"logged in as {row[1]} with username={u!r}")
            elif row[1] == "mlee" and total_fails >= 3:
                event("brute_force", f"guessed mlee after {total_fails} failures")
            STATE["fails"].pop(key, None)
            sid = _new_sid(row[1])
            STATE["sessions"][sid] = row[1]
            flags = "" if lv("session") == "low" else "; HttpOnly; SameSite=Lax" if lv("session") == "high" else "; HttpOnly"
            r = redirect(f"/account?id={row[0]}")
            r.cookie("sid", sid, flags)
            r.cookie("gen", STATE["gen"])
            if lv("access") == "low":
                r.cookie("role", row[3])
            r.cookie("token", _issue({"sub": row[1], "role": row[3], "iat": int(time.time())}))
            return r
        STATE["fails"][key] = fails + 1
        STATE["fails"]["total|" + u] = total_fails + 1
        msg = "<p class='err'>Wrong username or password.</p>"
    return page("Sign in", f"""{msg}<form method="post" action="/login"><p><input name="username" placeholder="Username"></p>
      <p><input name="password" type="password" placeholder="Password"></p><button>Sign in</button></form>""", req)


def _login_query(u, pw):
    db = STATE["db"]
    level = lv("sqli")
    if level == "high":
        return db.execute("SELECT * FROM users WHERE username = ? AND password = ?", (u, pw)).fetchone()
    if level == "medium":
        u = u.replace("--", "")
        u = re.sub(r"(?i) or ", " ", u)
        pw = pw.replace("--", "")
        pw = re.sub(r"(?i) or ", " ", pw)
    q = f"SELECT * FROM users WHERE username = '{u}' AND password = '{pw}'"
    try:
        return db.execute(q).fetchone()
    except sqlite3.Error as e:
        e.query = q
        raise


def search(req):
    q = req.query.get("q", "")
    db = STATE["db"]
    level = lv("sqli")
    if level == "high":
        rows = db.execute("SELECT name, price FROM products WHERE name LIKE ?", (f"%{q}%",)).fetchall()
    else:
        qq = q.replace("UNION", "") if level == "medium" else q
        sql = f"SELECT name, price FROM products WHERE name LIKE '%{qq}%'"
        try:
            rows = db.execute(sql).fetchall()
        except sqlite3.Error as e:
            e.query = sql
            raise
        secrets_seen = [r for r in rows if any(str(c) in (STATE["users"]["admin"][2], STATE["users"]["jdoe"][2]) for c in r)]
        if secrets_seen:
            event("sqli_union", f"q={q!r}")
    shown = esc_for("xss", q)
    if q and lv("xss") != "high" and shown != html.escape(q) and re.search(r"<\s*\w", shown):
        event("xss_reflected_html", q)
    table = "".join(f"<tr><td>{html.escape(str(a))}</td><td>${html.escape(str(b))}</td></tr>" for a, b in rows)
    return page("Products", f"""<form action="/search"><input name="q" value="{html.escape(q, quote=True)}" placeholder="Search products"> <button>Search</button></form>
      {f'<p>Results for: <b>{shown}</b></p>' if q else ''}<table><tr><th>Product</th><th>Price</th></tr>{table or '<tr><td colspan=2>No products found.</td></tr>'}</table>""", req)


# ---------------------------------------------------------------- IDOR / access control / CSRF
def account(req):
    u = current_user(req)
    if not u:
        return redirect("/login")
    try:
        want = int(req.query.get("id", u[0]))
    except ValueError:
        return page("Account", "<p class='err'>Bad id.</p>", req)
    level = lv("idor")
    if level == "high" and want != u[0]:
        r = page("Account", "<p class='err'>403 - that's not your account.</p>", req)
        r.status = 403
        return r
    if level == "medium" and str(want) != req.cookies.get("uid", str(u[0])):
        r = page("Account", "<p class='err'>403 - account id doesn't match your uid cookie.</p>", req)
        r.status = 403
        return r
    row = STATE["db"].execute("SELECT * FROM users WHERE id = ?", (want,)).fetchone()
    if not row:
        return page("Account", "<p>No such account.</p>", req)
    if row[0] != u[0]:
        event("idor", f"{u[1]} viewed account {row[0]} ({row[1]})")
    resp = page(f"Account #{row[0]}", f"""<table><tr><th>Username</th><td>{html.escape(row[1])}</td></tr><tr><th>Email</th><td>{html.escape(row[4])}</td></tr>
      <tr><th>Balance</th><td>${row[6]:.2f}</td></tr><tr><th>Private note</th><td>{html.escape(row[5])}</td></tr></table>
      <h3>Change email</h3><form method="post" action="/account/email"><input name="email" value="{html.escape(row[4])}">
      {'<input type="hidden" name="csrf" value="' + _csrf(u[1]) + '">' if lv('csrf') == 'high' else ''}<button>Update</button></form>""", req)
    if level == "medium":
        resp.cookie("uid", str(u[0]))
    return resp


def _csrf(user):
    return hmac.new(STATE["jwt_secret"].encode(), f"csrf:{user}".encode(), hashlib.sha256).hexdigest()[:20]


def change_email(req):
    u = current_user(req)
    if not u:
        return redirect("/login")
    email = req.form.get("email") or req.query.get("email", "")
    level = lv("csrf")
    ref = req.headers.get("referer", "")
    if level == "high" and req.form.get("csrf") != _csrf(u[1]):
        return page("Change email", "<p class='err'>Invalid or missing CSRF token.</p>", req)
    if level == "medium" and ref and not ref.startswith(ORIGIN):
        return page("Change email", "<p class='err'>Request blocked: bad Referer.</p>", req)
    if req.method != "POST" and level != "low":
        return page("Change email", "<p class='err'>Use POST.</p>", req)
    STATE["db"].execute("UPDATE users SET email = ? WHERE id = ?", (email, u[0]))
    STATE["users"][u[1]] = STATE["db"].execute("SELECT * FROM users WHERE id = ?", (u[0],)).fetchone()
    if ref.startswith(ATTACKER) or (not ref and req.headers.get("origin", "").startswith(ATTACKER)) or (level == "medium" and not ref and req.headers.get("sec-fetch-site") == "same-site"):
        event("csrf", f"email changed to {email} from {ref or 'no referer'}")
    return page("Change email", f"<p class='ok'>Email updated to {html.escape(email)}.</p>", req)


def admin(req):
    u = current_user(req)
    level = lv("access")
    ok = False
    if level == "low":
        ok = req.cookies.get("role") == "admin"
        if ok and (not u or u[3] != "admin"):
            event("access_admin", "role cookie set to admin")
    elif level == "medium":
        ok = bool(u and u[3] == "admin")
        if req.path == "/admin/export" and not ok:
            event("access_forced_browse", "/admin/export without admin")
            ok = True
    else:
        ok = bool(u and u[3] == "admin")
    if not ok:
        r = page("Admin", "<p class='err'>403 - administrators only.</p>", req)
        r.status = 403
        return r
    rows = STATE["db"].execute("SELECT id, username, role, email, note FROM users").fetchall()
    return page("Admin - user list", "<table><tr><th>#</th><th>User</th><th>Role</th><th>Email</th><th>Note</th></tr>" +
                "".join(f"<tr><td>{a}</td><td>{html.escape(b)}</td><td>{c}</td><td>{html.escape(d)}</td><td>{html.escape(e)}</td></tr>" for a, b, c, d, e in rows) +
                "</table><p><a href='/admin/export'>Export CSV</a></p>", req)


# ---------------------------------------------------------------- path traversal / open redirect / stored XSS
def download(req):
    name = req.query.get("file", "")
    level = lv("traversal")
    base = "/var/www/portal/files/"
    if level == "high":
        if not re.fullmatch(r"[a-z0-9-]+\.txt", name):
            return Resp("Invalid file name", 400, "text/plain")
        path = base + name
    else:
        n = name.replace("../", "") if level == "medium" else name
        path = _normpath(base + n)
    data = _files().get(path)
    if data is None:
        return Resp(f"File not found: {path if lv('misconfig') != 'high' else name}", 404, "text/plain")
    if not path.startswith(base):
        event("traversal", path)
    return Resp(data, 200, "text/plain")


def _normpath(p):
    out = []
    for part in p.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if out:
                out.pop()
        else:
            out.append(part)
    return "/" + "/".join(out)


def goto(req):
    url = req.query.get("url", "/")
    level = lv("redirect")
    ext = urlparse(url).netloc and not url.startswith(ORIGIN)
    if level == "high" and (not url.startswith("/") or url.startswith("//")):
        return page("Redirect", "<p class='err'>Only links inside the portal are allowed.</p>", req)
    if level == "medium" and ext and "brightwater" not in url:
        return page("Redirect", "<p class='err'>External links must go to a Brightwater site.</p>", req)
    if ext or url.startswith("//"):
        event("open_redirect", url)
        return page("Leaving the portal", f"<p class='ok'>Redirect accepted to <b>{html.escape(url)}</b> (the lab never really leaves this PC).</p>", req)
    return redirect(url)


def support(req):
    u = current_user(req)
    db = STATE["db"]
    if req.method == "POST" and u:
        db.execute("INSERT INTO comments (author, body, t) VALUES (?,?,?)", (u[1], req.form.get("body", "")[:2000], time.time()))
        return redirect("/support")
    rows = db.execute("SELECT author, body FROM comments ORDER BY id DESC LIMIT 30").fetchall()
    items = "".join(f"<div style='border-bottom:1px solid #e3e8ee;padding:8px 0'><b>{html.escape(a)}</b>: {esc_for('xss', b)}</div>" for a, b in rows)
    form = ("<form method='post' action='/support'><textarea name='body' rows='3' cols='60' placeholder='Describe your issue'></textarea><br><button>Post</button></form>"
            if u else "<p><a href='/login'>Sign in</a> to post a message.</p>")
    return page("Support messages", form + items, req)


# ---------------------------------------------------------------- command injection (simulated shell) / SSRF (simulated network)
FAKE = {"id": "uid=33(www-data) gid=33(www-data) groups=33(www-data)", "whoami": "www-data", "hostname": "web01", "uname -a": "Linux web01 5.15.0-91-generic x86_64 GNU/Linux",
        "pwd": "/var/www/portal", "ls": "config.php\nfiles\nindex.php\nping.php\nsearch.php"}


def ping(req):
    host = req.query.get("host", "")
    out = ""
    if host:
        level = lv("cmdi")
        if level == "high" and not re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host):
            out = "Invalid IP address."
        elif level == "medium" and (";" in host or "&&" in host):
            out = "Blocked characters detected."
        else:
            parts = re.split(r";|&&|\|\||\||\n", host)
            target = parts[0].strip()
            out = f"PING {target} ({target}) 56(84) bytes of data.\n64 bytes from {target}: icmp_seq=1 ttl=64 time=0.04 ms\n\n--- {target} ping statistics ---\n1 packets transmitted, 1 received, 0% packet loss"
            for extra in parts[1:]:
                cmd = extra.strip()
                if not cmd:
                    continue
                event("cmdi", cmd)
                if cmd.startswith("cat "):
                    f = _files().get(_normpath("/var/www/portal/" + cmd[4:].strip()) if not cmd[4:].strip().startswith("/") else cmd[4:].strip())
                    out += "\n" + (f if f is not None else f"cat: {cmd[4:].strip()}: No such file or directory")
                else:
                    out += "\n" + FAKE.get(cmd, f"sh: 1: {cmd.split()[0]}: not found (simulated shell - try id, whoami, ls, cat config.php)")
    return page("Network check", f"""<p>Check if a host is reachable from our servers.</p><form action="/tools/ping"><input name="host" value="{html.escape(host, quote=True)}" placeholder="8.8.8.8">
      <button>Ping</button></form>{f'<pre>{html.escape(out)}</pre>' if out else ''}""", req)


def fetch(req):
    url = req.query.get("url", "")
    out = ""
    if url:
        level = lv("ssrf")
        u = urlparse(url)
        host = (u.hostname or "").lower()
        hostport = u.netloc.lower()
        if host in ("2852039166", "0xa9fea9fe", "169.254.169.254.nip.io", "[::ffff:169.254.169.254]", "::ffff:169.254.169.254"):
            hostport = "169.254.169.254"
        if host in ("127.0.0.1", "0", "0.0.0.0", "[::1]", "::1", "127.1") and u.port == 8080:
            hostport = "localhost:8080"
        if level == "high" and host not in ("bills.brightwater.example",):
            out = "Only bills.brightwater.example is allowed."
        elif level == "medium" and ("169.254.169.254" in url or "localhost" in url):
            out = "Blocked: internal addresses are not allowed."
        else:
            body = _internal(hostport, u.path or "/")
            if body is not None:
                out = body
            elif host == "bills.brightwater.example":
                out = "BILL 2026-11  amount=61.80  account=you"
            else:
                out = f"(lab) {url} - outside the lab. This practice portal never makes real internet requests."
    return page("Import a bill", f"""<p>Paste the link to your PDF bill and we'll fetch it for you.</p><form action="/fetch"><input name="url" size="60" value="{html.escape(url, quote=True)}"
      placeholder="https://bills.brightwater.example/2026-11.pdf"> <button>Fetch</button></form>{f'<pre>{html.escape(out)}</pre>' if out else ''}""", req)


# ---------------------------------------------------------------- JSON API (JWT)
def _json(obj, status=200):
    return Resp(json.dumps(obj, indent=1), status, "application/json")


def api_login(req):
    try:
        b = json.loads(req.body or "{}")
    except ValueError:
        return _json({"error": "send JSON"}, 400)
    row = STATE["db"].execute("SELECT * FROM users WHERE username = ? AND password = ?", (b.get("username"), b.get("password"))).fetchone()
    if not row:
        return _json({"error": "bad credentials"}, 401)
    return _json({"token": _issue({"sub": row[1], "role": row[3], "iat": int(time.time())})})


def api_me(req):
    auth = req.headers.get("authorization", "")
    tok = auth[7:] if auth.lower().startswith("bearer ") else req.cookies.get("token", "")
    if not tok:
        return _json({"error": "missing token"}, 401)
    pl, err = _jwt_read(tok)
    if err:
        return _json({"error": err}, 401)
    user = STATE["users"].get(pl.get("sub"))
    if not user:
        return _json({"error": "no such user"}, 404)
    if pl.get("role") == "admin" or pl.get("sub") == "admin":
        if tok not in STATE["issued"]:
            event("jwt_forge", json.dumps(pl))
        return _json({"user": user[1], "role": "admin", "admin_note": STATE["users"]["admin"][5]})
    return _json({"user": user[1], "role": user[3], "email": user[4], "balance": user[6]})


def api_products(req):
    pid = req.query.get("id", "1")
    if lv("sqli") == "high":
        rows = STATE["db"].execute("SELECT id, name, price FROM products WHERE id = ?", (pid,)).fetchall()
    else:
        sql = f"SELECT id, name, price FROM products WHERE id = {pid}"
        try:
            rows = STATE["db"].execute(sql).fetchall()
        except sqlite3.Error as e:
            e.query = sql
            raise
        if len(rows) > 1 or any(str(c) == STATE["users"]["admin"][2] for r in rows for c in r):
            event("sqli_api", pid)
    return _json({"products": [{"id": a, "name": b, "price": c} for a, b, c in rows]})


# ============================================================================== proxy plumbing
def record(req, resp, source, ms):
    with _lock:
        body = resp.body if isinstance(resp.body, str) else resp.body.decode("utf-8", "replace")
        HISTORY.append({"id": len(HISTORY) + 1 if not HISTORY else HISTORY[-1]["id"] + 1, "t": time.time(), "method": req.method, "url": req.target,
                        "status": resp.status, "length": len(body), "mime": dict(resp.headers).get("Content-Type", "").split(";")[0],
                        "req_raw": req.raw(), "resp_raw": resp.raw()[:200000], "source": source, "ms": ms,
                        "params": bool(req.query or req.body)})
        del HISTORY[:-600]


def dispatch(req, source="browser"):
    """Send a request through the portal (used by the browser, Repeater and Intruder) and log it."""
    t0 = time.time()
    resp = handle(req)
    record(req, resp, source, round((time.time() - t0) * 1000, 1))
    return resp


def intercept_wait(req):
    """Called by the HTTP server for browser traffic while Intercept is on. Returns the (possibly edited) request, or None if dropped."""
    if not INTERCEPT["on"] or req.path.startswith("/_lab/") or req.path.endswith((".ico",)):
        return req
    iid = secrets.token_hex(4)
    ev = threading.Event()
    with _lock:
        INTERCEPT["queue"][iid] = {"id": iid, "t": time.time(), "raw": req.raw(), "event": ev, "action": None, "edited": None}
    ev.wait(180)
    with _lock:
        item = INTERCEPT["queue"].pop(iid, None)
    if not item or item["action"] in (None, "forward"):
        if item and item["edited"]:
            try:
                return parse_raw(item["edited"])
            except ValueError:
                return req
        return req
    return None


def intercept_list():
    with _lock:
        return [{"id": i["id"], "t": i["t"], "raw": i["raw"]} for i in INTERCEPT["queue"].values()]


def intercept_act(iid, action, raw=None):
    with _lock:
        item = INTERCEPT["queue"].get(iid)
        if not item:
            return False
        item["action"] = action
        item["edited"] = raw
        item["event"].set()
        return True


def intercept_set(on):
    INTERCEPT["on"] = bool(on)
    if not on:
        with _lock:
            for item in INTERCEPT["queue"].values():
                item["action"] = "forward"
                item["event"].set()


# ============================================================================== HTTP servers
class PortalHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _go(self):
        if self.headers.get("Host", "") not in (f"{HOST}:{PORT}", f"localhost:{PORT}"):
            self.send_response(403)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if self.path.startswith("/favicon"):
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(min(n, 200000)) if n else b""
        req = Req(self.command, self.path, {k: v for k, v in self.headers.items()}, body)
        req = intercept_wait(req)
        if req is None:
            resp = Resp("<h3>Request dropped by your proxy.</h3>", 200)
        else:
            if req.path.startswith("/_lab/"):
                resp = handle(req)
            else:
                resp = dispatch(req, "browser")
        b = resp.body.encode() if isinstance(resp.body, str) else resp.body
        self.send_response(resp.status)
        for k, v in resp.all_headers():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(b)
        except (BrokenPipeError, ConnectionResetError):
            pass                         # the browser moved on before the page arrived

    do_GET = do_POST = do_PUT = do_DELETE = _go


class AttackerHandler(BaseHTTPRequestHandler):
    """The 'attacker site' for CSRF practice: serves whatever HTML you write in the Exploit server tab."""
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.headers.get("Host", "") not in (f"{HOST}:{ATTACKER_PORT}", f"localhost:{ATTACKER_PORT}"):
            self.send_response(403)
            self.end_headers()
            return
        b = EXPLOIT["html"].encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)


def start():
    if _servers:
        return True
    if not STATE:
        reset()
    try:
        for port, h in ((PORT, PortalHandler), (ATTACKER_PORT, AttackerHandler)):
            srv = ThreadingHTTPServer((HOST, port), h)
            srv.daemon_threads = True
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            _servers.append(srv)
        return True
    except OSError:
        stop()
        return False


def stop():
    intercept_set(False)
    while _servers:
        s = _servers.pop()
        try:
            s.shutdown()
            s.server_close()
        except Exception:
            pass
