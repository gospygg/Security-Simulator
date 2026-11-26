"""AppSec - the Burp-style toolkit: Repeater, Intruder, Decoder (incl. JWT), and a small DAST scanner.
Everything talks to the practice portal in-process (portal.dispatch), never to the internet."""
import base64
import binascii
import hashlib
import hmac
import html
import json
import re
import time
from urllib.parse import quote, unquote

from . import portal as P


class ToolError(Exception):
    pass


# ============================================================================== Repeater
def repeat(raw):
    try:
        req = P.parse_raw(raw)
    except ValueError as e:
        raise ToolError(str(e))
    t0 = time.time()
    resp = P.dispatch(req, "repeater")
    return {"raw": resp.raw(), "status": resp.status, "length": len(resp.body), "ms": round((time.time() - t0) * 1000, 1)}


# ============================================================================== Intruder (sniper / battering ram)
WORDLISTS = {
    "passwords (top 40)": "123456 password 12345678 qwerty 123456789 12345 1234 111111 1234567 dragon 123123 baseball abc123 football monkey letmein 696969 "
                          "shadow master 666666 qwertyuiop 123321 mustang 1234567890 michael 654321 superman 1qaz2wsx 7777777 121212 000000 qazwsx 123qwe "
                          "killer trustno1 jordan jennifer zxcvbnm asdfgh sunshine".split(),
    "usernames": "admin administrator root test guest user jdoe mlee you svc_billing support info webmaster".split(),
    "ids 1-20": [str(i) for i in range(1, 21)],
    "sqli probes": ["'", "''", "' OR '1'='1", "' OR 1=1--", "admin'--", "\" OR \"\"=\"", "1 OR 1=1", "' UNION SELECT NULL--", "' UNION SELECT NULL,NULL--", "1;--"],
    "xss probes": ["<script>alert(1)</script>", "<ScRiPt>alert(1)</ScRiPt>", "<img src=x onerror=alert(1)>", "<svg onload=alert(1)>", "\"><script>alert(1)</script>",
                   "javascript:alert(1)", "<body onload=alert(1)>"],
    "traversal": ["../etc/passwd", "../../etc/passwd", "../../../etc/passwd", "../../../../etc/passwd", "....//....//....//....//etc/passwd",
                  "..%2f..%2f..%2f..%2fetc%2fpasswd", "../config.php", "....//config.php"],
    "jwt secrets": "secret password changeme jwtsecret brightwater portal admin 123456 key s3cr3t supersecret qwerty".split(),
}


def intruder(raw, payloads, grep="", max_n=200):
    marks = re.findall(r"§[^§]*§", raw)
    if not marks:
        raise ToolError("Mark where the payload goes with § characters, e.g. password=§x§ (use the 'Add §' button).")
    payloads = [p for p in payloads if p != ""][:max_n]
    if not payloads:
        raise ToolError("Add at least one payload.")
    rows = []
    for p in payloads:
        r = re.sub(r"§[^§]*§", lambda m: p, raw)
        try:
            req = P.parse_raw(r)
        except ValueError as e:
            raise ToolError(str(e))
        t0 = time.time()
        resp = P.dispatch(req, "intruder")
        body = resp.body if isinstance(resp.body, str) else resp.body.decode("utf-8", "replace")
        loc = dict(resp.all_headers()).get("Location", "")
        rows.append({"payload": p, "status": resp.status, "length": len(body), "ms": round((time.time() - t0) * 1000, 1),
                     "match": bool(grep and grep.lower() in (body + loc).lower()), "location": loc, "resp": resp.raw()[:20000]})
    return {"rows": rows, "positions": len(marks)}


# ============================================================================== Decoder
def _b64d(s):
    s = s.strip()
    s += "=" * (-len(s) % 4)
    try:
        return base64.b64decode(s.replace("-", "+").replace("_", "/")).decode("utf-8", "replace")
    except (binascii.Error, ValueError):
        raise ToolError("That isn't valid Base64.")


def decode(op, text, secret=""):
    t = text
    if op == "url_dec":
        return unquote(t)
    if op == "url_enc":
        return quote(t, safe="")
    if op == "url_enc_all":
        return "".join(f"%{b:02X}" for b in t.encode())
    if op == "html_dec":
        return html.unescape(t)
    if op == "html_enc":
        return html.escape(t, quote=True)
    if op == "b64_dec":
        return _b64d(t)
    if op == "b64_enc":
        return base64.b64encode(t.encode()).decode()
    if op == "hex_dec":
        try:
            return bytes.fromhex(re.sub(r"[^0-9a-fA-F]", "", t)).decode("utf-8", "replace")
        except ValueError:
            raise ToolError("That isn't valid hex.")
    if op == "hex_enc":
        return t.encode().hex()
    if op == "md5":
        return hashlib.md5(t.encode()).hexdigest()
    if op == "sha1":
        return hashlib.sha1(t.encode()).hexdigest()
    if op == "sha256":
        return hashlib.sha256(t.encode()).hexdigest()
    if op == "smart":
        steps, cur = [], t.strip()
        for _ in range(6):
            nxt, how = None, None
            if re.search(r"%[0-9A-Fa-f]{2}", cur):
                nxt, how = unquote(cur), "URL-decoded"
            elif re.search(r"&(#\d+|#x[0-9a-fA-F]+|[a-z]+);", cur):
                nxt, how = html.unescape(cur), "HTML-decoded"
            elif re.fullmatch(r"[A-Za-z0-9+/_-]{8,}={0,2}", cur) and len(cur) % 4 in (0, 2, 3):
                try:
                    d = _b64d(cur)
                    if d and all(32 <= ord(c) < 127 or c in "\r\n\t" for c in d):
                        nxt, how = d, "Base64-decoded"
                except ToolError:
                    pass
            elif re.fullmatch(r"(?:[0-9a-fA-F]{2})+", cur) and len(cur) >= 8:
                d = bytes.fromhex(cur).decode("utf-8", "replace")
                if all(32 <= ord(c) < 127 for c in d):
                    nxt, how = d, "hex-decoded"
            if nxt is None or nxt == cur:
                break
            steps.append(how)
            cur = nxt
        return cur + (f"\n\n(steps: {' → '.join(steps)})" if steps else "\n\n(nothing to decode)")
    if op == "jwt_dec":
        return jwt_decode(t)
    if op == "jwt_sign":
        return jwt_sign(t, secret)
    raise ToolError("Unknown operation.")


def jwt_decode(tok):
    parts = tok.strip().split(".")
    if len(parts) != 3:
        raise ToolError("A JWT has three parts separated by dots: header.payload.signature")
    try:
        h = json.loads(_b64d(parts[0]))
        p = json.loads(_b64d(parts[1]))
    except (ValueError, ToolError):
        raise ToolError("Couldn't decode that token.")
    return f"HEADER\n{json.dumps(h, indent=2)}\n\nPAYLOAD\n{json.dumps(p, indent=2)}\n\nSIGNATURE\n{parts[2] or '(empty - unsigned token!)'}"


def jwt_sign(text, secret):
    """text = JSON with "header" and "payload", or just a payload JSON object."""
    try:
        d = json.loads(text)
    except ValueError:
        raise ToolError('Give JSON, e.g. {"header": {"alg": "HS256", "typ": "JWT"}, "payload": {"sub": "you", "role": "user"}}')
    hdr = d.get("header", {"alg": "HS256", "typ": "JWT"}) if "payload" in d else {"alg": "HS256", "typ": "JWT"}
    pl = d.get("payload", d)
    enc = lambda o: base64.urlsafe_b64encode(json.dumps(o, separators=(",", ":")).encode()).decode().rstrip("=")
    h, p = enc(hdr), enc(pl)
    if str(hdr.get("alg", "")).lower() == "none":
        return f"{h}.{p}."
    sig = hmac.new(secret.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest()
    return f"{h}.{p}." + base64.urlsafe_b64encode(sig).decode().rstrip("=")


def jwt_crack(tok, words):
    parts = tok.strip().split(".")
    if len(parts) != 3 or not parts[2]:
        raise ToolError("Paste a signed JWT (three parts).")
    for w in words[:5000]:
        sig = base64.urlsafe_b64encode(hmac.new(w.encode(), f"{parts[0]}.{parts[1]}".encode(), hashlib.sha256).digest()).decode().rstrip("=")
        if hmac.compare_digest(sig, parts[2]):
            return {"found": True, "secret": w, "tried": words.index(w) + 1}
    return {"found": False, "tried": min(len(words), 5000)}


# ============================================================================== DAST scanner
def _send(method, target, headers=None, body=""):
    h = dict(headers or {})
    if body:
        h.setdefault("Content-Type", "application/x-www-form-urlencoded")
    req = P.Req(method, target, h, body, source="scanner")
    resp = P.dispatch(req, "scanner")
    return req, resp


def _f(fid, title, sev, conf, url, evidence, truth, vuln, cwe, owasp):
    return {"id": fid, "title": title, "severity": sev, "confidence": conf, "url": url, "evidence": evidence[:1500], "truth": truth, "vuln": vuln,
            "cwe": cwe, "owasp": owasp}


def scan(session_cookie=""):
    """Crawl the known pages, run passive and active checks. Returns findings; each carries the hidden truth (is it real?)."""
    L = P.STATE["levels"]
    C = {"Cookie": session_cookie} if session_cookie else {}
    out = []
    # ---- passive
    req, resp = _send("GET", "/", C)
    hd = dict(resp.all_headers())
    if "Server" in hd:
        out.append(_f("banner", "Server version disclosed in headers", "low", "certain", "/", f"Server: {hd['Server']}\nX-Powered-By: {hd.get('X-Powered-By', '')}",
                      True, "misconfig", "CWE-200", "A05 Security Misconfiguration"))
        out.append(_f("outdated", "Outdated components: Apache 2.4.29 / PHP 7.2.24 (end of life)", "medium", "firm", "/", hd["Server"],
                      True, "misconfig", "CWE-1104", "A06 Vulnerable and Outdated Components"))
    if "Content-Security-Policy" not in hd:
        out.append(_f("csp", "Content-Security-Policy header missing", "low", "certain", "/", "No CSP header in the response.", True, "misconfig", "CWE-693", "A05 Security Misconfiguration"))
    req, resp = _send("POST", "/login", {}, "username=you&password=Password1%21")
    for c in resp.cookies:
        if c.startswith("sid=") and "HttpOnly" not in c:
            out.append(_f("httponly", "Session cookie without HttpOnly", "medium", "certain", "/login", "Set-Cookie: " + c, True, "session", "CWE-1004", "A05 Security Misconfiguration"))
        if c.startswith("sid=") and "SameSite" not in c:
            out.append(_f("samesite", "Session cookie without SameSite", "low", "certain", "/login", "Set-Cookie: " + c, True, "csrf", "CWE-1275", "A01 Broken Access Control"))
        if c.startswith("role="):
            out.append(_f("rolecookie", "Authorization decision stored in a client-side cookie (role=)", "high", "tentative", "/login", "Set-Cookie: " + c,
                          L["access"] == "low", "access", "CWE-565", "A01 Broken Access Control"))
    sid = next((c.split(";")[0] for c in resp.cookies if c.startswith("sid=")), "")
    C = {"Cookie": sid} if sid else C
    req, resp = _send("GET", "/robots.txt")
    if "/backup/" in resp.body:
        req2, resp2 = _send("GET", "/backup/")
        out.append(_f("dirlist", "Directory listing enabled on /backup/", "medium", "firm", "/backup/", resp2.body[:300] if resp2.status == 200 else f"HTTP {resp2.status}",
                      resp2.status == 200, "misconfig", "CWE-548", "A05 Security Misconfiguration"))
    # ---- active: SQL injection
    req, resp = _send("GET", "/search?q=" + quote("'"))
    if resp.status == 500 and "SQLite" in resp.body:
        out.append(_f("sqli_err", "SQL injection (error-based) in /search parameter q", "high", "firm", "/search?q='", resp.body[resp.body.find("SQLite"):][:300],
                      True, "sqli", "CWE-89", "A03 Injection"))
    req, resp = _send("GET", "/search?q=" + quote("x' AND SLEEP(5)--"))
    out.append(_f("sqli_time", "Possible blind SQL injection (time-based) in /search parameter q", "high", "tentative", "/search?q=x' AND SLEEP(5)--",
                  f"Response time {('~0.0 s' if True else '')} - the scanner's timing heuristic flagged a slower response.", False, "sqli", "CWE-89", "A03 Injection"))
    req, resp = _send("GET", "/api/products?id=" + quote("1 OR 1=1"))
    try:
        n = len(json.loads(resp.body).get("products", []))
    except ValueError:
        n = 0
    if n > 1 or resp.status == 500:
        out.append(_f("sqli_api", "SQL injection in /api/products parameter id", "high", "firm", "/api/products?id=1 OR 1=1", resp.body[:300], True, "sqli", "CWE-89", "A03 Injection"))
    # ---- XSS
    probe = "<ScRiPt>alert(31337)</ScRiPt>"
    req, resp = _send("GET", "/search?q=" + quote(probe))
    if probe in resp.body:
        out.append(_f("xss_refl", "Reflected cross-site scripting in /search parameter q", "high", "firm", "/search?q=" + probe, probe + " reflected unencoded", True, "xss", "CWE-79", "A03 Injection"))
    elif "&lt;ScRiPt&gt;" in resp.body:
        out.append(_f("xss_refl_enc", "Input reflected in /search (q) - possible XSS", "medium", "tentative", "/search?q=" + probe,
                      "&lt;ScRiPt&gt;alert(31337)&lt;/ScRiPt&gt; reflected (HTML-encoded)", False, "xss", "CWE-79", "A03 Injection"))
    # ---- traversal
    req, resp = _send("GET", "/download?file=" + quote("../../../../etc/passwd"))
    req2, resp2 = _send("GET", "/download?file=" + quote("....//....//....//....//etc/passwd"))
    if "root:x:0:0" in resp.body or "root:x:0:0" in resp2.body:
        out.append(_f("traversal", "Path traversal in /download parameter file", "high", "certain", "/download?file=../../../../etc/passwd", "root:x:0:0:root:/root:/bin/bash",
                      True, "traversal", "CWE-22", "A01 Broken Access Control"))
    else:
        out.append(_f("traversal_fp", "Possible path traversal in /download (file name parameter)", "medium", "tentative", "/download?file=..%2f..%2fetc%2fpasswd",
                      f"HTTP {resp.status} - parameter looks like a file name", False, "traversal", "CWE-22", "A01 Broken Access Control"))
    # ---- open redirect
    req, resp = _send("GET", "/goto?url=" + quote("https://evil.example/"))
    if "Redirect accepted" in resp.body or resp.status == 302 and "evil" in dict(resp.all_headers()).get("Location", ""):
        out.append(_f("redirect", "Open redirect in /goto parameter url", "medium", "firm", "/goto?url=https://evil.example/", "redirect accepted", True, "redirect", "CWE-601",
                      "A01 Broken Access Control"))
    # ---- command injection
    req, resp = _send("GET", "/tools/ping?host=" + quote("127.0.0.1|id"))
    if "uid=33" in resp.body:
        out.append(_f("cmdi", "OS command injection in /tools/ping parameter host", "critical", "certain", "/tools/ping?host=127.0.0.1|id", "uid=33(www-data) gid=33(www-data)",
                      True, "cmdi", "CWE-78", "A03 Injection"))
    # ---- SSRF
    req, resp = _send("GET", "/fetch?url=" + quote("http://169.254.169.254/latest/meta-data/"))
    if "ami-id" in resp.body:
        out.append(_f("ssrf", "Server-side request forgery in /fetch parameter url (cloud metadata reachable)", "high", "firm", "/fetch?url=http://169.254.169.254/latest/meta-data/",
                      "ami-id\nhostname\niam/", True, "ssrf", "CWE-918", "A10 Server-Side Request Forgery"))
    # ---- access control
    req, resp = _send("GET", "/account?id=2", C)
    if resp.status == 200 and "jdoe" in resp.body:
        out.append(_f("idor", "Insecure direct object reference in /account parameter id", "high", "firm", "/account?id=2", "Logged in as 'you', page shows account #2 (jdoe)",
                      True, "idor", "CWE-639", "A01 Broken Access Control"))
    out.append(_f("admin_exposed", "Administrative interface found at /admin", "info", "certain", "/admin", "HTTP 403 for a normal user (good) - but it's discoverable via robots.txt",
                  False, "access", "CWE-200", "A01 Broken Access Control"))
    # ---- debug
    req, resp = _send("GET", "/debug")
    if resp.status == 200:
        out.append(_f("debug", "Debug page exposes configuration and secrets", "high", "certain", "/debug", "SECRET_KEY=FLAG{...}", True, "misconfig", "CWE-215", "A05 Security Misconfiguration"))
    for i, f in enumerate(out):
        f["n"] = i + 1
    return out
