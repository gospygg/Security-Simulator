"""AppSec - Learn: articles (OWASP Top 10, topics, tools), and a lab guide for every vulnerability at every level."""

ARTICLES = []


def A(aid, cat, title, why, body):
    ARTICLES.append({"id": aid, "cat": cat, "title": title, "why": why, "body": body.strip()})


A("owasp", "Start here", "The OWASP Top 10 (2021) in plain words", "The list every AppSec job interview, scanner and report refers to.", """
| # | Category | In one sentence | Lab |
|---|---|---|---|
| A01 | Broken Access Control | Users can do or see things they shouldn't (other accounts, admin pages, files). | IDOR, admin cookie, traversal, redirect, CSRF |
| A02 | Cryptographic Failures | Data not protected properly - plain text, weak hashing (MD5), bad keys. | Code review |
| A03 | Injection | Input becomes code: SQL, OS commands, HTML/JS (XSS). | SQLi, XSS, command injection |
| A04 | Insecure Design | The design itself is unsafe (no rate limits, trusting the client). | Brute force, role cookie |
| A05 | Security Misconfiguration | Debug pages, directory listing, default settings, missing headers. | /debug, /backup, headers |
| A06 | Vulnerable & Outdated Components | Old libraries/servers with known CVEs. | Server banner |
| A07 | Identification & Authentication Failures | Weak sessions, no lockout, weak tokens. | Sessions, JWT, brute force |
| A08 | Software & Data Integrity Failures | Trusting unsigned code/data - insecure deserialization. | Code review |
| A09 | Security Logging & Monitoring Failures | Not logging attacks - or logging secrets. | Code review |
| A10 | Server-Side Request Forgery | Making the server fetch URLs you choose. | SSRF |

**How to use this mode:** each Story chapter covers one area. Learn ▸ Lab guides walks through every vulnerability at every level, and every guide ends with the *fixed* version so you learn to defend as well as attack.

> ⚖️ Only ever test systems you own or have written permission to test. The practice portal runs on your own PC for exactly this reason.""")

A("http", "Foundations", "HTTP: requests and responses", "Every web attack is just a request someone crafted. You have to read them fluently.", """
A **request** has a request line, headers, a blank line, and an optional body:
```
POST /login HTTP/1.1
Host: 127.0.0.1:8767
Cookie: sid=abc123
Content-Type: application/x-www-form-urlencoded

username=you&password=Password1%21
```
- **Method** - GET reads, POST sends data (forms), PUT/DELETE in APIs.
- **Path + query string** - `/search?q=pumps&page=2`: everything after `?` is parameters.
- **Headers** - `Host`, `Cookie` (who you are), `Content-Type` (body format), `Referer` (where you came from), `User-Agent`.
- **Body** - form fields (`a=1&b=2`) or JSON.

A **response** has a status line, headers and a body:
```
HTTP/1.1 302 Found
Set-Cookie: sid=...; Path=/; HttpOnly
Location: /account?id=4
```
Status codes: **2xx** OK · **3xx** redirect (`Location`) · **4xx** your fault (401 not logged in, 403 forbidden, 404 not found) · **5xx** server broke (often the most interesting for an attacker).

**Key idea:** the server only sees the request. Anything in it - parameters, headers, cookies, hidden form fields - can be changed by the client.""")

A("proxy", "Foundations", "Your proxy toolkit (how to use it)", "This is the Burp Suite workflow every web tester uses - here it's built in.", """
Open **Proxy** in the left menu. Tabs:

- **🌐 Browser** - the practice portal, loaded through the proxy. Type a path (e.g. `/robots.txt`) in the address bar and press Go.
- **📜 HTTP history** - every request the portal received (from the Browser, Repeater, Intruder and the scanner). Click one to see the raw request and response. **Send to Repeater / Intruder** from here.
- **✋ Intercept** - when ON, browser requests stop and wait for you. Edit anything (cookies, parameters), then **Forward** (or **Drop**). Turn it OFF when you're done or the browser will seem stuck.
- **🔁 Repeater** - edit a raw request and send it again and again. The fastest way to test one idea.
- **🎯 Intruder** - put `§marks§` around a value, load a payload list, and send one request per payload. Compare status/length to spot the odd one out.
- **🧩 Decoder** - URL / HTML / Base64 / hex encode & decode, hashes, and a JWT decoder/signer/cracker.
- **🛰️ Scanner** - automated DAST scan of the portal; you triage the findings.
- **💣 Exploit server** - your 'attacker website' (another origin, port 8768) for CSRF.
- **⚙️ Levels** - see and (in Practice) change each vulnerability's level: low (wide open), medium (a naive fix), high (fixed properly).

Typical loop: browse normally → find the interesting request in History → Send to Repeater → change one thing at a time → read the response.""")

A("encoding", "Foundations", "Encoding: URL, HTML, Base64 - and context", "Filters, browsers and databases each decode differently. Most bypasses live in those gaps.", """
| Encoding | Looks like | Used for |
|---|---|---|
| URL (percent) | `%27%20OR%201%3D1` | Putting data in URLs / form bodies |
| Double URL | `%2527` | Bypassing a filter that decodes once |
| HTML entities | `&lt;script&gt;` `&#x27;` | Showing text safely inside HTML |
| Base64 | `YWRtaW46MQ==` | Binary/text in cookies, tokens, headers - **not** security |
| Hex | `61646d696e` | Hashes, binary data |

**Encoding is not encryption.** Anyone can reverse Base64.

**Output encoding depends on CONTEXT** - where the data lands:
- HTML body → HTML-encode (`<` → `&lt;`).
- HTML attribute → HTML-encode *and* always quote the attribute.
- JavaScript string → JS-encode, or better, pass data as JSON.
- URL parameter → URL-encode.
Use your framework's auto-escaping templates; danger starts when someone uses the 'raw'/'safe' escape hatch.""")

A("validation", "Foundations", "Input validation: allowlists", "Stopping bad data at the door removes whole classes of bugs.", """
- **Allowlist** = describe exactly what's allowed (`^[a-z0-9_]{3,16}$`). Anything else is rejected. ✅
- **Blocklist** = try to list bad things (`<script>`, `../`, `;`). Attackers find the one you forgot. ❌

Good validation is: **server-side** (client-side checks are only UX), **strict** (type, length, format, range), applied to **every input** (parameters, headers, cookies, JSON fields, file names).

Regex tips for validators:
- Match the **whole** value. In this lab answers are checked with `fullmatch`; in your code use `^...$` with care (in Python and PHP `$` also matches before a final newline - use `\\Z` / `\\z` or fullmatch).
- Be specific: `\\d{5}` not `\\d+`. Escape literal dots: `\\.`.
- Avoid nested quantifiers like `(a+)+` - they can hang the server (ReDoS).

Validation is not a replacement for output encoding or parameterized queries - free text (comments, names like O'Brien) still needs those.""")

A("sqli", "Injection", "SQL injection", "Still one of the most damaging bugs: full database read, login bypass, sometimes server takeover.", """
**Cause:** building SQL by joining strings with user input:
```python
sql = f"SELECT * FROM users WHERE username = '{u}' AND password = '{p}'"
```
Input `admin'--` turns it into `... username = 'admin'--' AND password = ...` - the rest is a comment, so no password check.

**Kinds**
- *Auth bypass* - `admin'--`, `' OR '1'='1`.
- *UNION-based* - append a second query: `x' UNION SELECT username, password FROM users--` (column count must match).
- *Error-based* - errors leak data and structure.
- *Blind / time-based* - only yes/no or delays tell you the answer.
- *Numeric* - no quotes needed: `id=1 OR 1=1`.

**Finding it:** add `'` and watch for errors or changed results; compare `AND 1=1` vs `AND 1=2`.

**The fix:** parameterized queries (prepared statements) - the database receives code and data separately:
```python
db.execute("SELECT * FROM users WHERE username = ? AND password = ?", (u, p))
```
Identifiers (column names in ORDER BY) can't be parameters → allowlist them. Least-privilege DB accounts limit the damage. Filters that remove `--` or `OR` are always bypassable.""")

A("xss", "Injection", "Cross-site scripting (XSS)", "XSS runs the attacker's JavaScript in the victim's browser, as the victim.", """
**Types**
- *Reflected* - the input comes back in the response (search pages, error messages). Victim must click a crafted link.
- *Stored* - saved and shown to everyone (comments, profiles, tickets). Fires for every viewer.
- *DOM-based* - JavaScript in the page writes the input into the page (`innerHTML = location.hash`).

**Impact:** steal non-HttpOnly cookies, act as the user, change the page (fake login forms), keylog.

**Payloads to know:** `<script>alert(1)</script>` · `<img src=x onerror=alert(1)>` · `<svg onload=alert(1)>` · `"><script>...` (break out of an attribute).

**Why filters fail:** HTML has endless ways to run script - mixed case, event handlers, SVG, `javascript:` URLs.

**The fix:** **context-aware output encoding** (templates that auto-escape), `textContent` instead of `innerHTML`, a strict **Content-Security-Policy** as a second layer, and HttpOnly cookies to limit the damage.""")

A("access", "Access control", "Broken access control: IDOR, admin pages, files, redirects", "#1 on the OWASP Top 10. The server must check *every* request is allowed.", """
- **IDOR** (Insecure Direct Object Reference) - `/account?id=2`: change the id, see someone else's data. Fix: check the object belongs to the logged-in user. Random ids only *hide* the bug.
- **Client-side authorization** - `role=user` cookie, hidden admin buttons, `isAdmin` in local storage. Anything the client holds can be changed. Fix: decide on the server from the session.
- **Forced browsing** - protecting `/admin` but not `/admin/export`. Fix: every endpoint enforces authorization (deny by default).
- **Path traversal** - `/download?file=../../etc/passwd`. Fix: don't take paths from users (use an id → file lookup); if you must, canonicalize (realpath) and check the result is still inside the folder. Removing `../` once is bypassed by `....//`.
- **Open redirect** - `/goto?url=https://evil.example` lends your domain to phishers. Fix: allowlist destinations or only allow relative paths (`/` but not `//`).""")

A("sessions", "Sessions & auth", "Sessions, cookies and JWTs", "Whoever holds the session token IS the user. Protect it accordingly.", """
**Session IDs** must be long and from a cryptographic RNG. Never `base64(username:counter)` or `md5(username)` - those are predictable, so attackers forge them.

**Cookie flags**
- `HttpOnly` - JavaScript can't read it (limits XSS).
- `Secure` - only sent over HTTPS.
- `SameSite=Lax/Strict` - not sent on most cross-site requests (limits CSRF).
Also: new session ID at login (stops *session fixation*), expiry, server-side logout.

**JWT** (`header.payload.signature`, each Base64url): the payload is *readable by anyone*. Only the signature stops changes. Classic bugs:
- accepting `alg: none` (no signature),
- weak HMAC secrets (crackable with a wordlist),
- not checking `exp`.
Fix: pin the algorithm on the server, long random secrets (or asymmetric keys), verify every claim.""")

A("auth", "Sessions & auth", "Authentication: brute force and lockouts", "Weak passwords + unlimited guesses = account takeover.", """
- **Brute force / credential stuffing** - try many passwords (or leaked username:password pairs). Without limits it's only a matter of time.
- **Defenses:** MFA (the big one), rate limiting, progressive delays, lockout (careful - attackers can lock users out on purpose), breached-password checks, monitoring.
- **Rate limits must key on something the attacker can't change.** `X-Forwarded-For` is set by the client unless your own proxy overwrites it - trusting it lets attackers appear as a new IP on every request.
- Don't reveal which part was wrong ('unknown user' vs 'wrong password') - that lets attackers enumerate usernames.""")

A("csrf", "Sessions & auth", "Cross-site request forgery (CSRF)", "The browser sends cookies with requests that other sites trigger.", """
If a state-changing request (change email, transfer money) works with *only* the session cookie, any website the victim visits can submit it:
```html
<form method="POST" action="https://portal.example/account/email">
  <input name="email" value="attacker@evil.example">
</form>
<script>document.forms[0].submit()</script>
```
Change email → password reset → account takeover.

**Fixes:** a random **CSRF token** in every form, checked on the server · **SameSite** cookies · re-authentication for sensitive actions · never change state on GET.
**Weak fixes:** checking the `Referer` header (it can be stripped with `<meta name="referrer" content="no-referrer">` and the check 'fails open').""")

A("cmdi", "Server-side", "OS command injection", "Input that reaches a shell runs commands as the web server.", """
`exec("ping -c 1 " + host)` with host = `127.0.0.1; cat /etc/passwd` runs two commands.
Separators: `;` `|` `||` `&&` `&` newline (`%0a`), plus substitution `$(...)` and backticks.

**Fix:** don't use a shell. Call the program directly with an argument list (`execFile("ping", ["-c","1",host])`, `subprocess.run([...])` without `shell=True`) **and** validate the input (a strict IP/hostname allowlist). Blocking a few characters always misses one.""")

A("ssrf", "Server-side", "Server-side request forgery (SSRF)", "The server can reach places you can't - internal admin panels, databases, cloud credentials.", """
Features like 'import from URL', webhooks, PDF renderers and image fetchers make the **server** send requests.
Targets: `http://169.254.169.254/` (cloud metadata → temporary credentials), `http://localhost:8080/admin`, internal hostnames.

**Bypass tricks against blocklists:** decimal IPs (`2852039166`), IPv6 forms, DNS names that resolve to internal IPs, redirects.

**Fix:** allowlist exact hosts/schemes, resolve the hostname and refuse private, loopback and link-local ranges, disable redirects, and put the fetcher in a network segment that can't reach internal services. Use IMDSv2 in AWS.""")

A("misconfig", "Server-side", "Misconfiguration and information leaks", "Easy to find, easy to fix, and often the first foothold.", """
- **Debug pages / verbose errors** - stack traces, SQL queries, secret keys. Production shows a generic page; details go to logs.
- **Directory listing & backups** - `/backup/`, `.bak`, `.zip`, `.git/`. Never put backups in the web root.
- **Version banners** - `Server: Apache/2.4.29`, `X-Powered-By: PHP/7.2.24` tell attackers which CVEs to try (and these versions are end-of-life → A06).
- **robots.txt** is public - don't list secrets in it.
- **Security headers:** `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `Strict-Transport-Security` (HTTPS), clickjacking protection (`frame-ancestors` / `X-Frame-Options`), `Cache-Control: no-store` on sensitive pages, careful CORS.""")

A("sast", "Testing", "SAST: secure code review", "Finding bugs in source code before they ship - by hand and with tools.", """
**Method (follow the data):**
1. Find the **sources** - where user input enters (request params, headers, cookies, files, JSON).
2. Find the **sinks** - dangerous functions: SQL execution, shell commands, file paths, HTML output, redirects, deserializers, outbound HTTP, XML parsers.
3. Does input reach a sink **without** the right control (parameterization, encoding, allowlist, ownership check)?

**SAST tools** (Semgrep, SonarQube, CodeQL, Bandit...) automate pattern matching. They're fast but produce **false positives** (safe code that looks risky - a parameterized query, encoded output) and **false negatives** (logic bugs like missing ownership checks). Triage means confirming each finding with the code, marking FPs with a reason, and tuning rules.

Common review findings: string-built SQL, unencoded output, shell calls, path joins, hard-coded secrets, MD5/SHA1 for passwords, pickle/Java deserialization, client-side role checks, secrets in logs.""")

A("dast", "Testing", "DAST: scanning a running app", "Black-box testing at scale - and why you still verify by hand.", """
DAST tools (OWASP ZAP, Burp Scanner, Nikto...) crawl the running app and send attack payloads, then judge the responses.
- **Passive checks** - headers, cookie flags, banners, info leaks (no attack traffic).
- **Active checks** - SQLi/XSS/traversal/command payloads; they change data and can break things → only with permission, ideally not in production.

**Confidence matters:** *certain* (the evidence proves it - `root:x:0:0` in the response) vs *tentative* (a timing blip, reflected-but-encoded input). Tentative findings must be verified in Repeater before anyone is told to fix them.
**Limits:** scanners miss business-logic and access-control bugs (they don't know who should see what).""")

A("report", "Testing", "Writing a good finding", "The fix happens only if the developer and the manager both understand the report.", """
A finding has:
- **Title** - vulnerability + where: *OS command injection in /tools/ping (host parameter)*.
- **Severity** - based on impact and likelihood (CVSS if your team uses it). Remote command execution = Critical.
- **Affected URL / parameter.**
- **Steps to reproduce** - numbered, exact requests or payloads, so anyone can repeat it.
- **Evidence** - the response that proves it (`uid=33(www-data)`).
- **Impact** - in business words: *an attacker can run any command on the web server, read its configuration (database password) and pivot inside the network.*
- **Remediation** - specific: *call ping via execFile with an argument list; validate host against an IPv4 regex; run the service with least privilege.*""")

# ================================================================== lab guides: every vulnerability at every level
LABS = {
    "sqli": {"where": "/login (username, password), /search?q=, /api/products?id=",
             "low": ["Login: username admin'-- and any password.", "Search: x' UNION SELECT username, password FROM users--", "API: /api/products?id=1 OR 1=1"],
             "medium": ["The filter removes '--' and ' or ' (with spaces); search removes 'UNION' (uppercase).", "Login: username admin'/*  password */OR'1'='1",
                        "Search: x' union SELECT username, password FROM users--  (lowercase union)"],
             "high": "Parameterized queries everywhere (db.execute(sql, params)). Quotes are just characters in the data now.",
             "secure": 'db.execute("SELECT * FROM users WHERE username = ? AND password = ?", (u, pw))'},
    "xss": {"where": "/search?q= (reflected), /support (stored)",
            "low": ["Search for <script>alert(1)</script>", "Sign in and post <script>alert('x')</script> on Support."],
            "medium": ["<script> and </script> are stripped (exact lowercase match).", "Use <ScRiPt>alert(1)</ScRiPt> or <img src=x onerror=alert(1)>"],
            "high": "Every value is HTML-encoded at output (html.escape), and a Content-Security-Policy is sent.",
            "secure": "{{ q }}  in an auto-escaping template  /  html.escape(q)  /  element.textContent = q"},
    "idor": {"where": "/account?id=", "low": ["Sign in as you, change ?id= to 2."],
             "medium": ["The page compares ?id= with a 'uid' cookie the server set - but you control cookies.", "Set Cookie: uid=2 (Repeater or Intercept) and request ?id=2."],
             "high": "The server compares the requested id with the session's own user id.", "secure": "if account.owner_id != session.user_id: abort(403)"},
    "access": {"where": "/admin", "low": ["The login sets role=user. Send /admin with Cookie: ...; role=admin"],
               "medium": ["/admin checks the real role now. Try the export link: /admin/export"],
               "high": "Every admin route checks the session user's role on the server.", "secure": "@require_role('admin') on every admin route (deny by default)"},
    "traversal": {"where": "/download?file=", "low": ["file=../config.php  or  ../../../../etc/passwd"],
                  "medium": ["'../' is removed once. ....// becomes ../ after removal.", "file=....//config.php"],
                  "high": "Only names matching [a-z0-9-]+\\.txt are accepted.", "secure": "Look up files by id, or realpath() + check it starts with the base folder"},
    "redirect": {"where": "/goto?url=", "low": ["/goto?url=https://evil.example"],
                 "medium": ["External URLs must contain 'brightwater'.", "/goto?url=https://brightwater.evil.example"],
                 "high": "Only relative paths starting with a single / are allowed.", "secure": "redirect(url if url.startswith('/') and not url.startswith('//') else '/')"},
    "cmdi": {"where": "/tools/ping?host=", "low": ["host=127.0.0.1; id", "host=127.0.0.1; cat config.php"],
             "medium": ["; and && are blocked.", "host=127.0.0.1 | id   (or a newline: %0a)"],
             "high": "host must be a plain IPv4 address.", "secure": "validate IP; subprocess.run(['ping', '-c', '1', host]) - no shell"},
    "ssrf": {"where": "/fetch?url=", "low": ["url=http://169.254.169.254/latest/meta-data/iam/security-credentials/portal-role"],
             "medium": ["The strings 169.254.169.254 and localhost are blocked.", "Decimal IP: http://2852039166/latest/meta-data/iam/security-credentials/portal-role"],
             "high": "Only bills.brightwater.example is allowed.", "secure": "Allowlist hosts, resolve and refuse private/link-local IPs, no redirects"},
    "session": {"where": "sid cookie", "low": ["Decode your sid (Base64): username:number. Encode admin:1 and use it as sid."],
                "medium": ["sid is md5(username). Decoder ▸ MD5 of admin → use as sid."],
                "high": "Session IDs are 192 random bits (secrets.token_urlsafe).", "secure": "secrets.token_urlsafe(32); HttpOnly; Secure; SameSite=Lax"},
    "jwt": {"where": "/api/me (Authorization: Bearer ...)", "low": ["Sign a token with alg none and role admin in Decoder ▸ JWT; send it to /api/me."],
            "medium": ["alg none is rejected. Crack the HS256 secret with the 'jwt secrets' wordlist (Decoder ▸ JWT ▸ Crack), then sign role admin."],
            "high": "A long random secret; alg pinned to HS256.", "secure": "jwt.decode(tok, KEY, algorithms=['HS256'])"},
    "csrf": {"where": "POST /account/email", "low": ["Exploit server: auto-submitting form to http://127.0.0.1:8767/account/email; open it as the victim while signed in."],
             "medium": ["Requests with a foreign Referer are blocked - but a missing Referer is allowed.", "Add <meta name=\"referrer\" content=\"no-referrer\"> to the exploit page."],
             "high": "A CSRF token is required in the form.", "secure": "Per-session CSRF token + SameSite cookies"},
    "brute": {"where": "POST /login", "low": ["Intruder on the password with 'passwords (top 40)', username mlee. Look for the 302."],
              "medium": ["Lockout after 5 failures per username+IP, IP from X-Forwarded-For.", "Add X-Forwarded-For: 10.0.0.§x§ - each guess looks like a new IP."],
              "high": "Lockout per username regardless of IP.", "secure": "MFA + rate limiting keyed on the account, not client-controlled headers"},
    "misconfig": {"where": "/debug, /backup/, error pages, response headers", "low": ["/robots.txt → /debug, /backup/ → portal-db.sql.bak", "Search for ' to see the SQL error."],
                  "medium": ["Same as low (misconfig has no medium filter)."],
                  "high": "Debug and backups removed, generic errors, security headers sent.", "secure": "DEBUG=False; no backups in web root; CSP & nosniff headers"},
}


def catalog():
    cats = []
    for a in ARTICLES:
        if a["cat"] not in cats:
            cats.append(a["cat"])
    return {"articles": [{"id": a["id"], "cat": a["cat"], "title": a["title"]} for a in ARTICLES], "cats": cats, "labs": list(LABS)}


def article(aid):
    for a in ARTICLES:
        if a["id"] == aid:
            return a
    raise KeyError(aid)
