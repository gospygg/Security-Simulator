"""AppSec - generated practice: encoding/decoding, input-validation regexes, and response-header reviews."""
import base64
import html
import json
import re
import subprocess
import sys
from urllib.parse import quote, unquote

PAYLOADS = ["<script>alert(1)</script>", "' OR '1'='1", "../../etc/passwd", "admin'--", "\"><img src=x onerror=alert(1)>", "a&b=c d",
            "name=Ann Lee&role=admin", "50% off!", "café & crème", "javascript:alert(document.cookie)", "1; DROP TABLE users", "<b>hi</b> & 'bye'"]


# ============================================================================== encoding
def encoding(rng, level=1):
    kinds = ["url_enc", "url_dec", "html_enc", "b64_dec", "b64_enc", "identify"] + (["double_dec", "jwt_role"] if level >= 2 else [])
    k = rng.choice(kinds)
    p = rng.choice(PAYLOADS)
    if k == "url_enc":
        return {"kind": k, "q": f"URL-encode this value so it can go inside a query string (encode EVERY special character, spaces as %20):\n\n{p}",
                "answer": quote(p, safe=""), "explain": "Percent-encoding replaces each unsafe byte with %XX (its hex value): space %20, ' %27, < %3C, & %26, = %3D..."}
    if k == "url_dec":
        e = quote(p, safe="")
        return {"kind": k, "q": f"A WAF log shows this parameter value. Decode it - what did the attacker actually send?\n\n{e}", "answer": p,
                "explain": "Each %XX is one byte in hex. %27 is ', %3C is <, %20 is a space."}
    if k == "double_dec":
        e = quote(quote(p, safe=""), safe="")
        return {"kind": k, "q": f"This was DOUBLE URL-encoded to slip past a filter that decodes once. Decode it fully:\n\n{e}", "answer": p,
                "explain": "%2527 → %27 → '. A filter that checks after ONE decode sees harmless %27, then the app decodes again."}
    if k == "html_enc":
        return {"kind": k, "q": f"You're putting this user input inside an HTML page. HTML-encode it (& < > \" and ' must all be encoded):\n\n{p}",
                "answer": html.escape(p, quote=True), "check": "html", "orig": p,
                "explain": "& → &amp;  < → &lt;  > → &gt;  \" → &quot;  ' → &#x27; (or &#39;). Now the browser shows the text instead of running it."}
    if k == "b64_dec":
        return {"kind": k, "q": f"A suspicious cookie value. Base64-decode it:\n\n{base64.b64encode(p.encode()).decode()}", "answer": p,
                "explain": "Base64 is an encoding, not encryption - anyone can reverse it. Never use it to 'protect' data."}
    if k == "b64_enc":
        return {"kind": k, "q": f"Base64-encode this (standard alphabet, with = padding):\n\n{p}", "answer": base64.b64encode(p.encode()).decode(),
                "explain": "Base64 turns every 3 bytes into 4 characters from A-Z a-z 0-9 + / and pads the end with =."}
    if k == "jwt_role":
        role = rng.choice(["user", "admin", "billing", "support"])
        tok = ".".join(base64.urlsafe_b64encode(json.dumps(d, separators=(",", ":")).encode()).decode().rstrip("=")
                       for d in ({"alg": "HS256", "typ": "JWT"}, {"sub": rng.choice(["jdoe", "mlee", "you"]), "role": role, "iat": 1767225600})) + ".x7Qe2"
        return {"kind": k, "q": f"What role does this JWT claim? (Decode the middle part - it's Base64url JSON.)\n\n{tok}", "answer": role,
                "explain": "header.payload.signature - the payload is just Base64url-encoded JSON. Anyone can read it; the signature only stops changes."}
    enc = rng.choice(["URL", "HTML", "Base64", "Hex", "Double URL"])
    val = {"URL": quote(p, safe=""), "HTML": html.escape(p, quote=True), "Base64": base64.b64encode(p.encode()).decode(),
           "Hex": p.encode().hex(), "Double URL": quote(quote(p, safe=""), safe="")}[enc]
    return {"kind": "identify", "q": f"Which encoding is this?\n\n{val}", "answer": enc, "options": ["URL", "Double URL", "HTML", "Base64", "Hex"],
            "explain": "URL: %XX · Double URL: %25XX · HTML: &name; or &#..; · Base64: A-Z a-z 0-9 + / and = padding · Hex: only 0-9 a-f, even length."}


def check_encoding(p, answer):
    a = answer.strip("\n")
    k = p["kind"]
    if k == "html_enc":
        if any(c in a for c in "<>\"'") or html.unescape(a) != p["orig"]:
            return False
        return all(seg.startswith(("amp;", "lt;", "gt;", "quot;", "#x27;", "#39;", "#039;", "apos;")) for seg in a.split("&")[1:])
    if k == "url_enc":
        return unquote(a) == unquote(p["answer"]) and bool(re.fullmatch(r"[A-Za-z0-9%._~-]*", a))
    if k in ("identify", "jwt_role"):
        return a.strip().lower() == p["answer"].lower()
    return a == p["answer"] or a.strip() == p["answer"].strip()


# ============================================================================== input validation (allowlist regex)
VALIDATORS = [
    {"id": "username", "level": 1, "title": "Usernames", "rule": "3 to 16 characters: lowercase letters, digits and underscore only.",
     "accept": ["jdoe", "m_lee", "user123", "abc", "a_very_long_name"], "reject": ["ab", "JDOE", "j doe", "admin'--", "<script>", "this_name_is_way_too_long", "jdoe\nadmin", "jdoe;"],
     "sample": r"[a-z0-9_]{3,16}"},
    {"id": "zip", "level": 1, "title": "US ZIP codes", "rule": "5 digits, optionally followed by a dash and 4 more digits (12345 or 12345-6789).",
     "accept": ["77650", "12345-6789", "00501"], "reject": ["1234", "123456", "12345-678", "12345 6789", "abcde", "77650' OR '1'='1"], "sample": r"\d{5}(-\d{4})?"},
    {"id": "account", "level": 1, "title": "Account numbers", "rule": "BW- followed by exactly 8 digits (e.g. BW-00412345).",
     "accept": ["BW-00412345", "BW-99999999"], "reject": ["bw-00412345", "BW-0041234", "BW-004123456", "BW00412345", "BW-0041234a", "BW-00412345/../admin"], "sample": r"BW-\d{8}"},
    {"id": "invoice", "level": 2, "title": "Invoice file names", "rule": "invoice-YYYY-MM.txt where YYYY is 2000-2099 and MM is 01-12. Nothing else (no paths!).",
     "accept": ["invoice-2026-11.txt", "invoice-2000-01.txt", "invoice-2099-12.txt"],
     "reject": ["invoice-2026-13.txt", "invoice-1999-01.txt", "../invoice-2026-11.txt", "invoice-2026-11.txt.php", "invoice-2026-1.txt", "Invoice-2026-11.txt", "invoice-2026-00.txt"],
     "sample": r"invoice-20\d{2}-(0[1-9]|1[0-2])\.txt"},
    {"id": "color", "level": 2, "title": "Theme colours", "rule": "# followed by exactly 6 hex digits (upper or lower case).",
     "accept": ["#1a2B3c", "#FFFFFF", "#000000"], "reject": ["#FFF", "1a2b3c", "#1a2b3g", "#1a2b3c4", "red", "#1a2b3c;background:url(x)"], "sample": r"#[0-9a-fA-F]{6}"},
    {"id": "ipv4", "level": 3, "title": "IPv4 addresses", "rule": "Four numbers 0-255 separated by dots. No leading zeros except the number 0 itself.",
     "accept": ["8.8.8.8", "192.168.1.10", "255.255.255.255", "0.0.0.0", "10.0.0.1"],
     "reject": ["256.1.1.1", "1.2.3", "1.2.3.4.5", "01.2.3.4", "1.2.3.4; id", "a.b.c.d", "1.2.3.-4", "999.999.999.999"],
     "sample": r"((25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"},
    {"id": "date", "level": 3, "title": "ISO dates", "rule": "YYYY-MM-DD, month 01-12, day 01-31 (don't worry about 30/31 or leap years).",
     "accept": ["2026-11-25", "2000-01-01", "1999-12-31"], "reject": ["2026-13-01", "2026-00-10", "2026-11-32", "2026-11-00", "26-11-25", "2026/11/25", "2026-11-25T00:00"],
     "sample": r"\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])"},
    {"id": "url", "level": 4, "title": "Bill import URLs", "rule": "Only https://bills.brightwater.example followed by nothing or a path that starts with / and has only letters, digits, - _ . /",
     "accept": ["https://bills.brightwater.example", "https://bills.brightwater.example/2026-11.pdf", "https://bills.brightwater.example/a/b_c.pdf"],
     "reject": ["http://bills.brightwater.example/x.pdf", "https://bills.brightwater.example.evil.example/x", "https://bills.brightwater.example@evil.example/",
                "https://evil.example/bills.brightwater.example", "https://bills.brightwater.example/../../etc/passwd?", "https://bills-brightwater.example/x",
                "https://bills.brightwater.example/x.pdf?u=http://169.254.169.254/"], "sample": r"https://bills\.brightwater\.example(/[A-Za-z0-9._/-]*)?"},
]
VAL_BY_ID = {v["id"]: v for v in VALIDATORS}

_RX_RUNNER = r"""
import json, re, sys
d = json.loads(sys.stdin.read())
try:
    rx = re.compile(d["p"])
except re.error as e:
    print(json.dumps({"error": str(e)})); sys.exit()
print(json.dumps({"res": [bool(rx.fullmatch(s)) for s in d["s"]]}))
"""


def check_regex(vid, pattern):
    v = VAL_BY_ID[vid]
    pattern = pattern.strip()
    if not pattern or len(pattern) > 400:
        return {"error": "Write a pattern (up to 400 characters)."}
    tests = [(s, True) for s in v["accept"]] + [(s, False) for s in v["reject"]]
    try:
        r = subprocess.run([sys.executable, "-I", "-c", _RX_RUNNER], input=json.dumps({"p": pattern, "s": [t[0] for t in tests]}), capture_output=True,
                           text=True, timeout=3, creationflags=0x08000000 if sys.platform == "win32" else 0)
        out = json.loads(r.stdout or "{}")
    except subprocess.TimeoutExpired:
        return {"error": "Your pattern took too long (catastrophic backtracking - nested quantifiers like (a+)+). That's a ReDoS bug in itself!"}
    except ValueError:
        return {"error": "Couldn't test the pattern."}
    if "error" in out:
        return {"error": "Regex error: " + out["error"]}
    rows = [{"input": s, "should": want, "got": got, "ok": want == got} for (s, want), got in zip(tests, out["res"])]
    return {"rows": rows, "passed": all(r["ok"] for r in rows), "score": round(100 * sum(r["ok"] for r in rows) / len(rows))}


# ============================================================================== response header review
ISSUES = {
    "no_httponly": "Session cookie missing HttpOnly (JavaScript can read it - XSS steals sessions)",
    "no_secure": "Session cookie missing Secure (sent over plain HTTP)",
    "no_samesite": "Session cookie missing SameSite (easier CSRF)",
    "server_version": "Server / framework version disclosed (Server, X-Powered-By)",
    "no_csp": "No Content-Security-Policy",
    "no_hsts": "No Strict-Transport-Security on an HTTPS site",
    "cors_any": "CORS allows any origin with credentials",
    "no_nosniff": "No X-Content-Type-Options: nosniff",
    "cacheable": "Sensitive page is cacheable (no Cache-Control: no-store)",
    "framing": "Page can be framed by any site (no frame-ancestors / X-Frame-Options) - clickjacking",
}


def headers_case(rng):
    issues = set()
    h = ["HTTP/1.1 200 OK", "Content-Type: text/html; charset=utf-8"]
    if rng.random() < 0.6:
        h.append(rng.choice(["Server: Apache/2.4.29 (Ubuntu)", "Server: nginx/1.14.0", "X-Powered-By: PHP/7.2.24", "X-Powered-By: Express"]))
        issues.add("server_version")
    else:
        h.append("Server: web")
    if rng.random() < 0.5:
        issues.add("no_csp")
    else:
        h.append("Content-Security-Policy: default-src 'self'; frame-ancestors 'none'")
    if rng.random() < 0.5:
        issues.add("no_hsts")
    else:
        h.append("Strict-Transport-Security: max-age=31536000; includeSubDomains")
    if rng.random() < 0.5:
        issues.add("no_nosniff")
    else:
        h.append("X-Content-Type-Options: nosniff")
    if "no_csp" in issues:
        if rng.random() < 0.6:
            issues.add("framing")
        else:
            h.append("X-Frame-Options: DENY")
    if rng.random() < 0.3:
        h += ["Access-Control-Allow-Origin: *", "Access-Control-Allow-Credentials: true"]
        issues.add("cors_any")
    if rng.random() < 0.5:
        issues.add("cacheable")
        h.append("Cache-Control: public, max-age=3600")
    else:
        h.append("Cache-Control: no-store")
    flags = []
    for f, issue in (("HttpOnly", "no_httponly"), ("Secure", "no_secure"), ("SameSite=Lax", "no_samesite")):
        if rng.random() < 0.5:
            issues.add(issue)
        else:
            flags.append(f)
    h.append("Set-Cookie: SESSIONID=" + "".join(rng.choice("abcdef0123456789") for _ in range(32)) + "; Path=/" + "".join("; " + f for f in flags))
    if not issues:
        return headers_case(rng)
    return {"raw": "\n".join(h), "page": "https://portal.brightwater.example/account (logged-in account page)", "issues": sorted(issues), "options": ISSUES}


def check_headers(case, picked):
    want, got = set(case["issues"]), set(picked or [])
    right, wrong, missed = want & got, got - want, want - got
    score = max(0, round(100 * (len(right) - len(wrong)) / len(want)))
    return {"score": score, "passed": score >= 80 and not missed, "right": sorted(right), "wrong": sorted(wrong), "missed": sorted(missed),
            "labels": ISSUES}
