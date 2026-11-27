"""Act 2, beat 14 - Track and Trace (AppSec, request editor). A client says BRACKISH TIDE knew details of its shipments. Test Kestrel's customer
portal API with a test customer account: it returns any shipment by ID without checking who owns it (IDOR / broken object level authorization).
The access log shows it was scraped. The portal is simulated here - requests never leave the game. Sets b4_idor (shown with evidence)."""
import json
import random

from .. import world as W
from ..util import F_select, F_text, F_radio, F_checks, F_area, g_eq, g_checks, g_keywords, g_flag
from . import tabs as T

META = {"id": "b4", "n": 14, "title": "Track and Trace", "desk": "tabs", "where": "AppSec", "clock": "Tue 13 Oct · 13:00 CDT",
        "from": "Priya Shah, General Counsel", "role": "Application security tester",
        "brief": "Calcasieu Freight's security team called Legal: a scammer phoned their customers last week quoting real Kestrel shipment details - "
                 "consignees, contents, delivery windows. Priya wants to know if the leak came from Kestrel's customer portal. You have a test customer "
                 "login and permission to test the portal's API.",
        "objectives": ["Log in to the portal API with the test account", "See what your own account can reach", "Test whether it can reach other customers' shipments",
                       "Check the portal's access log for signs it was abused", "Write up the finding"]}
USER, PASSWORD = "acme-test", "Test-Portal-2026!"
TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJhY21lLXRlc3QiLCJjdXN0IjoiQ1VTVC05MDAxIn0.m4cK3stR3l"
MINE = [51842, 51907]
CUSTOMERS = [("CUST-1104", "Calcasieu Freight"), ("CUST-1210", "Gulf Electronics"), ("CUST-1388", "Coastal Medical Supply"), ("CUST-1452", "Bayou Paper Co."),
             ("CUST-1517", "Port Arthur Chemicals"), ("CUST-9001", "ACME Test Account")]


def shipment(sid):
    if not 51000 <= sid <= 52100:
        return None
    rng = random.Random(sid)
    cust = ("CUST-9001", "ACME Test Account") if sid in MINE else rng.choice(CUSTOMERS[:-1])
    return {"id": sid, "customer_id": cust[0], "customer": cust[1], "status": rng.choice(["In transit", "Delivered", "At depot", "Out for delivery"]),
            "origin": rng.choice(["Houston, TX", "Galveston, TX", "Beaumont, TX"]), "consignee": rng.choice(["St. Mary's Hospital, Lafayette LA", "Lone Star Retail DC, Austin TX",
                                                                                                     "Delta Fabrication, Baton Rouge LA", "Pecan Grove Pharmacy, Tyler TX"]),
            "contents": rng.choice(["Surgical kits (12 pallets)", "Laptops (4 pallets)", "Paper reels", "Industrial solvents (hazmat 3)"]),
            "declared_value_usd": rng.randint(8, 140) * 1000, "delivery_window": f"2026-10-{rng.randint(5, 20):02d} {rng.choice(['08:00-12:00', '13:00-17:00'])}",
            "driver_phone": f"(713) 555-0{rng.randint(100, 199)}"}


def handle(raw):
    """Parse one raw HTTP request and answer as the portal would. Returns (status, headers, body)."""
    text = raw.replace("\r\n", "\n")
    head, _, body = text.partition("\n\n")
    lines = head.strip().split("\n")
    try:
        method, path, _ver = lines[0].split()
    except ValueError:
        return 400, {}, {"error": "Malformed request line. It looks like: GET /api/shipments HTTP/1.1"}
    hdrs = {}
    for ln in lines[1:]:
        if ":" in ln:
            k, v = ln.split(":", 1)
            hdrs[k.strip().lower()] = v.strip()
    if hdrs.get("host", "").lower() != W.PORTAL:
        return 400, {}, {"error": f"Unknown host. This lab only reaches {W.PORTAL}."}
    path = path.split("?")[0].rstrip("/")
    authed = hdrs.get("authorization", "") == f"Bearer {TOKEN}"
    if method == "POST" and path == "/api/login":
        try:
            j = json.loads(body or "{}")
        except ValueError:
            return 400, {}, {"error": "Body must be JSON"}
        if j.get("username") == USER and j.get("password") == PASSWORD:
            return 200, {}, {"token": TOKEN, "customer_id": "CUST-9001", "expires_in": 3600}
        return 401, {}, {"error": "Invalid credentials"}
    if not path.startswith("/api/"):
        return 404, {}, {"error": "Not found"}
    if not authed:
        return 401, {"WWW-Authenticate": "Bearer"}, {"error": "Missing or invalid token"}
    if method == "GET" and path == "/api/customers/me":
        return 200, {}, {"customer_id": "CUST-9001", "name": "ACME Test Account", "contact": "qa@acme-test.example"}
    if method == "GET" and path == "/api/shipments":
        return 200, {}, {"shipments": [{"id": s, "status": shipment(s)["status"]} for s in MINE]}
    if method == "GET" and path.startswith("/api/shipments/"):
        try:
            sid = int(path.rsplit("/", 1)[1])
        except ValueError:
            return 400, {}, {"error": "Shipment id must be a number"}
        s = shipment(sid)
        return (200, {}, s) if s else (404, {}, {"error": "No such shipment"})
    if method in ("PUT", "PATCH", "DELETE"):
        return 405, {}, {"error": "Method not allowed"}
    return 404, {}, {"error": "Not found"}


def _resp(status, hdrs, body):
    b = json.dumps(body, indent=2)
    reason = {200: "OK", 400: "Bad Request", 401: "Unauthorized", 404: "Not Found", 405: "Method Not Allowed"}[status]
    h = {"Content-Type": "application/json", "Content-Length": str(len(b)), "Server": "nginx", "X-Request-Id": f"{random.randint(10**7, 10**8):x}"} | hdrs
    return {"status": status, "len": len(b), "raw": f"HTTP/1.1 {status} {reason}\n" + "\n".join(f"{k}: {v}" for k, v in h.items()) + "\n\n" + b}


TEMPLATES = [{"label": "Log in", "raw": f'POST /api/login HTTP/1.1\nHost: {W.PORTAL}\nContent-Type: application/json\n\n{{"username": "{USER}", "password": "{PASSWORD}"}}'},
             {"label": "My shipments", "raw": f"GET /api/shipments HTTP/1.1\nHost: {W.PORTAL}\nAuthorization: Bearer <paste your token here>"},
             {"label": "One shipment", "raw": f"GET /api/shipments/{MINE[0]} HTTP/1.1\nHost: {W.PORTAL}\nAuthorization: Bearer <paste your token here>"}]


def access_log():
    rng = random.Random(1010)
    rows = []
    for _ in range(140):
        t = W.cdt(W.SAT1, "00:00") - rng.randint(0, 6 * 86400)
        sid = rng.randint(51000, 52100)
        rows.append((t, f"198.51.100.{rng.randint(20, 90)}", rng.choice(["CUST-1104", "CUST-1210", "CUST-1388", "CUST-1452", "CUST-1517"]), "GET", f"/api/shipments/{sid}", 200))
    t = W.cdt(W.SAT1, "01:02")
    for sid in range(51000, 51990, 1):
        if sid % 11 == 0:                                       # the log is sampled - one line in eleven is shown
            rows.append((t + (sid - 51000) * 2.4, W.SCRAPER_IP, "CUST-9314", "GET", f"/api/shipments/{sid}", 200))
    rows.append((W.cdt(W.SAT1, "00:58"), W.SCRAPER_IP, "-", "POST", "/api/login", 200))
    rows.append((W.cdt(W.FRI_BEFORE, "16:20") + 7 * 86400, "198.51.100.45", "-", "POST", "/api/register", 201))
    rows.sort()
    from ..util import fmt
    return [{"cells": [fmt(t)[5:], ip, cust, m, p, str(s)], "pin": f"portal {fmt(t)} UTC {ip} {cust} {m} {p} {s}"} for t, ip, cust, m, p, s in rows]


ACCOUNTS_DOC = {"title": "Portal customer accounts (extract)", "kind": "table", "cols": ["Customer ID", "Name", "Created", "Created from", "Notes"], "rows": [
    ["CUST-9001", "ACME Test Account", "2025-01-10", "internal", "QA test account"], ["CUST-9314", W.SCRAPER_ACCT, "2026-10-09", W.SCRAPER_IP + " (registered online)",
                                                                                   "Self-service trial signup - no shipments"],
    ["CUST-1104", "Calcasieu Freight", "2019-04-02", "sales", ""], ["CUST-1210", "Gulf Electronics", "2020-07-21", "sales", ""]]}

REPORT = [
    F_select("vuln", "What's the vulnerability?", ["Insecure direct object reference (IDOR) - broken access control",
                                                    "SQL injection in the shipment lookup (the ID goes into a query)",
                                                    "Stored cross-site scripting in the shipment notes field",
                                                    "Server-side request forgery through the tracking-link fetcher"]),
    F_select("owasp", "OWASP Top 10 (2021) category", ["A01 Broken Access Control", "A03 Injection", "A05 Security Misconfiguration", "A07 Identification and Authentication Failures"]),
    F_select("cwe", "CWE", ["CWE-639 Authorization Bypass Through User-Controlled Key", "CWE-79 Improper Neutralization of Input During Web Page Generation",
                    "CWE-89 Improper Neutralization of Special Elements in an SQL Command", "CWE-798 Use of Hard-coded Credentials"]),
    F_text("evidence", "Evidence: the ID of a shipment you retrieved that does NOT belong to the test account", "shipment id"),
    F_radio("fix", "What's the fix?", ["On every request, check server-side that the shipment belongs to the caller",
                                       "Switch shipment IDs to random UUIDs so that nobody can guess them",
                                       "Hide the shipment ID from the portal's pages and the browser's URL bar",
                                       "Rate-limit the API to 10 requests a minute for every customer token"]),
    F_radio("abused", "Was it abused?", ["Yes - one account pulled about 990 shipments in 40 minutes on Saturday",
                                         "No - the log only shows customers reading their own shipments",
                                         "Yes - but only by the test account, during earlier QA testing",
                                         "Can't tell - the log doesn't record which customer made a request"]),
    F_text("who", "Which portal account did the scraping?", "customer ID or name"),
    F_checks("impact", "What could someone do with the scraped data? (Select all that apply)", [
        ("scam", "Phone consignees posing as Kestrel - as Calcasieu reported"), ("theft", "Target high-value or hazmat loads for cargo theft"),
        ("priv", "Contact drivers using their phone numbers"), ("rce", "Run their own code on Kestrel's portal and API servers"), ("pw", "Log in to the portal as any of the other customers")]),
    F_area("summary", "Finding summary for Priya", "What's wrong, the evidence, the impact, the fix."),
]
KEYS = {f["id"] for f in REPORT}


def view(st, F, d):
    return {"tabs": [{"id": "rep", "label": "🧪 Request editor", "kind": "repeater", "templates": TEMPLATES, "history": st.get("history", []),
                      "note": f"Simulated {W.PORTAL} - requests never leave the game"},
                     T.records("log", "📜 Access log", f"{W.PORTAL} API access log (sampled)", ["Time (UTC)", "Client IP", "Customer", "Method", "Path", "Status"], access_log(),
                               note="One line in eleven is kept for busy clients"),
                     T.docs("ref", "📘 Reference", [{"title": "The test", "kind": "text", "text":
                         f"Scope: the customer portal API at {W.PORTAL}. Test account: {USER} / {PASSWORD} (customer CUST-9001, which owns shipments "
                         f"{MINE[0]} and {MINE[1]}).\n\nThe API: POST /api/login returns a token. Send it on every other request as 'Authorization: Bearer <token>'. "
                         "GET /api/shipments lists your shipments; GET /api/shipments/<id> returns one.\n\nAuthorised by Priya Shah (General Counsel) and Dana "
                         "Okafor (CISO). Read-only testing: don't change or delete anything."}, ACCOUNTS_DOC])],
            "report": T.report(st, REPORT, "Submit the finding") | {"title": f"Finding - {W.PORTAL}"}}


def act(st, op, body, F, d):
    if op == "send":
        raw = str(body.get("raw") or "")[:5000]
        status, hdrs, b = handle(raw)
        resp = _resp(status, hdrs, b)
        line = raw.replace("\r\n", "\n").split("\n")[0][:90]
        h = st.setdefault("history", [])
        h.append({"line": line, "raw": raw, "status": status, "resp": resp,
                  "foreign": status == 200 and isinstance(b, dict) and b.get("customer_id") not in (None, "CUST-9001") and "id" in b})
        st["history"] = h[-40:]
        return {"resp": resp, "with_view": True}
    if op == "answers":
        return T.answers(st, body, KEYS)
    raise ValueError("Unknown action.")


def grade(st, F):
    a = st.get("answers") or {}
    hist = st.get("history", [])
    logged_in = any(h["status"] == 200 and h["line"].startswith("POST /api/login") for h in hist)
    shown = any(h.get("foreign") for h in hist)
    try:
        ev = int(str(a.get("evidence", "")).strip())
    except ValueError:
        ev = None
    s = shipment(ev) if ev else None
    ev_ok = bool(s) and s["customer_id"] != "CUST-9001" and any(h.get("foreign") and h["line"].split()[1].rstrip("/").endswith(str(ev)) for h in hist)
    items = [g_flag("Logged in to the API", logged_in, 6, "", "Start with POST /api/login and use the token it returns."),
             g_flag("Demonstrated the flaw", shown, 18, "You retrieved another customer's shipment with the test account's token.",
                    "Change the ID in GET /api/shipments/<id> to one that isn't yours - the API should refuse, and doesn't."),
             g_flag("Evidence in the report", ev_ok, 8, "", "Quote the ID of a shipment you actually retrieved that isn't the test account's."),
             g_eq("Vulnerability", a.get("vuln"), REPORT[0]["options"][0], 8, "The API trusts the ID in the URL - it never checks ownership."),
             g_eq("OWASP category", a.get("owasp"), REPORT[1]["options"][0], 5, "IDOR is broken access control (API1:2023 in the API Top 10)."),
             g_eq("CWE", a.get("cwe"), REPORT[2]["options"][0], 5, ""),
             g_eq("The fix", a.get("fix"), REPORT[4]["options"][0], 12, "UUIDs only make IDs harder to guess - they don't make access correct. The check must be on the server."),
             g_eq("Was it abused", a.get("abused"), REPORT[5]["options"][0], 10, f"From {W.SCRAPER_IP}, CUST-9314, 01:02-01:42 UTC Saturday: IDs 51000-51989 in order."),
             g_eq("Who scraped it", a.get("who"), "CUST-9314", 8, f"CUST-9314 ({W.SCRAPER_ACCT}) - a self-service trial account opened the day before from the same IP.",
                  alts=[W.SCRAPER_ACCT]),
             g_checks("Impact", a.get("impact"), ["scam", "theft", "priv"], ["scam", "theft", "priv", "rce", "pw"], 10, "Data exposure: fraud, theft targeting, privacy. "
                      "Not code execution, and not other customers' logins."),
             g_keywords("Finding summary", a.get("summary"), [["idor", "authoriz", "access control"], ["cust-9314", W.SCRAPER_IP, "scrap"], ["owner", "server-side", "check"]], 10, "")]
    return items, {"b4_idor": shown, "b4_abuse_found": a.get("abused") == REPORT[5]["options"][0]}


def consequences(F):
    return ["The portal's shipment API now checks ownership (a hotfix went out at 17:30). CUST-9314 is closed and its IP blocked.",
            "Priya has a decision for IR: about 990 shipments from five customers were exposed. That's on the table at the tabletop."]


def story(F):
    return [f"The customer portal had an IDOR: BRACKISH TIDE scraped about 990 shipments through a trial account ({W.SCRAPER_ACCT})."]
