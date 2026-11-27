"""Act 1, beat 6 - Pattern Matching (Python). Write a script that pulls the indicators out of the phishing headers and the proxy log, so the
next wave can be handled in seconds. Marked by running it on the real files and on a hidden second set (so hard-coding the answer fails)."""
import re

from .. import world as W
from .. import pyrun
from ..util import F_radio, g_eq

META = {"id": "a4", "n": 6, "title": "Pattern Matching", "desk": "script", "where": "SOC - automation", "clock": "Tue 6 Oct · 16:00 CDT",
        "from": "Nadia Brennan, Security Operations Manager", "role": "SOC analyst",
        "brief": "BRACKISH TIDE will send another wave - they always do. Nadia wants a script that pulls every indicator out of a phishing e-mail's headers "
                 "and the proxy log in one go, so next time the blocklist is ready in seconds instead of an hour of copy and paste.",
        "objectives": ["Read the task and the two input files", "Write a Python script that prints the indicators exactly as asked", "Run it until the output is right",
                       "Answer two questions about using the indicators"]}

TASK = """Write a Python script that reads two files in the current folder - **headers.txt** and **proxy.log** - and prints every indicator of compromise in them.

**What counts as an indicator**

- Every **IPv4 address** that isn't internal. Internal means it starts with `10.` or `127.`
- Every **domain name** that appears in an **e-mail address** (the part after `@`) or in a **URL** (the host between `://` and the next `/`, `:` or the end) - except `kestrel.example` and anything ending in `.kestrel.example`

**Output**

- One indicator per line, in lower case, **no duplicates**, **sorted** (plain string sort - Python's `sorted()`), domains and IPs mixed together
- Nothing else: no headings, no blank lines, no extra spaces

Your script is run on these two files, and then on a second, hidden pair in the same format - so don't hard-code the answer.

**Tips:** `re.findall()` with `r"\\b(?:\\d{1,3}\\.){3}\\d{1,3}\\b"` finds IPv4 addresses. `r"[\\w.+-]+@([\\w-]+(?:\\.[\\w-]+)+)"` captures the domain of an e-mail address, and `r"https?://([^/\\s:]+)"` captures a URL's host. A `set` removes duplicates."""

STARTER = '''import re

# Read both input files
headers = open("headers.txt", encoding="utf-8").read()
proxy = open("proxy.log", encoding="utf-8").read()
text = headers + "\\n" + proxy

indicators = set()

# TODO 1: add every IPv4 address that isn't internal (10.x or 127.x)

# TODO 2: add the domain of every e-mail address, and the host of every URL,
#         except kestrel.example and its subdomains

# Print them: lower case, sorted, one per line
for ioc in sorted(indicators):
    print(ioc)
'''


def _headers(msgs):
    out = []
    for m in msgs:
        out.append(f"""Received: from {m['helo']} ({m['helo']} [{m['ip']}])
        by mx1.kestrel.example (Postfix) with ESMTPS id 4Hq2Wk1RtXz
        for <{m['to']}>; {m['date']}
Received: from mx1.kestrel.example (10.10.1.25) by exch01.kestrel.example (10.10.1.26)
Return-Path: <{m['rp']}>
From: "{m['name']}" <{m['from']}>
Reply-To: {m['reply']}
To: {m['to']}
Subject: {m['subject']}
Date: {m['date']}
Message-ID: <{m['mid']}>
X-Originating-IP: [{m['ip']}]
Authentication-Results: mx1.kestrel.example; spf=pass smtp.mailfrom={m['rp'].split('@')[1]}; dkim=none; dmarc=none
List-Unsubscribe: <{m['unsub']}>
""")
    return "\n".join(out)


def _proxy(rows):
    return "\n".join(f"{t} {host} {user} {meth} {url} {code} {bts} dst={dst}" for t, host, user, meth, url, code, bts, dst in rows) + "\n"


VISIBLE = {
    "headers.txt": _headers([
        {"helo": f"mail.{W.PHISH_DOMAIN}", "ip": W.PHISH_SRC_IP, "to": "jnguyen@kestrel.example", "date": "Fri, 2 Oct 2026 14:02:41 -0500",
         "rp": f"bounce@{W.PHISH_DOMAIN}", "name": "Kestrel Accounts", "from": W.PHISH_FROM, "reply": "billing-desk@invoicefast.example",
         "subject": "Missed delivery - invoice INV-20417 overdue", "mid": f"7731.INV20417@{W.PHISH_DOMAIN}", "unsub": f"https://{W.HARVEST_DOMAIN}/u/7731"},
        {"helo": f"mail.{W.PHISH_DOMAIN}", "ip": W.PHISH_SRC_IP, "to": "kpham@kestrel.example", "date": "Fri, 2 Oct 2026 14:06:12 -0500",
         "rp": f"bounce@{W.PHISH_DOMAIN}", "name": "Kestrel Accounts", "from": W.PHISH_FROM, "reply": "billing-desk@invoicefast.example",
         "subject": "Missed delivery - invoice INV-20417 overdue", "mid": f"7744.INV20417@{W.PHISH_DOMAIN}", "unsub": f"https://{W.HARVEST_DOMAIN}/u/7744"}]),
    "proxy.log": _proxy([
        ("2026-10-02T19:40:11Z", "KST-DSP-109", "mtorres", "GET", f"https://{W.HARVEST_DOMAIN}/inv/INV-20417", 200, 612, W.HARVEST_IP),
        ("2026-10-02T19:40:52Z", "KST-DSP-109", "mtorres", "POST", f"https://{W.HARVEST_DOMAIN}/inv/login.php", 302, 1184, W.HARVEST_IP),
        ("2026-10-02T19:41:03Z", "KST-DSP-109", "mtorres", "GET", "https://intranet.kestrel.example/home", 200, 4410, "10.10.1.40"),
        ("2026-10-05T15:14:15Z", "KST-FIN-022", "kpham", "POST", f"http://{W.C2_DOMAIN}/api/v2/sync", 200, 212, W.C2_IP),
        ("2026-10-05T15:15:16Z", "KST-FIN-022", "kpham", "POST", f"http://{W.C2_DOMAIN}/api/v2/sync", 200, 212, W.C2_IP),
        ("2026-10-05T15:20:44Z", "KST-FIN-022", "kpham", "GET", "https://outlook.office.example/mail/", 200, 9120, "198.51.100.171"),
        ("2026-10-05T16:02:19Z", "KST-FIN-022", "kpham", "GET", "http://127.0.0.1:8080/status", 200, 88, "127.0.0.1")]),
}
HIDDEN = {
    "headers.txt": _headers([
        {"helo": "smtp.harbor-billing.example", "ip": "192.0.2.77", "to": "ochen@kestrel.example", "date": "Mon, 12 Oct 2026 09:11:05 -0500",
         "rp": "noreply@harbor-billing.example", "name": "Harbor Billing", "from": "ar@harbor-billing.example", "reply": "AR.Team@Collect-Now.example",
         "subject": "Remittance advice 88231", "mid": "q9.88231@harbor-billing.example", "unsub": "http://track.mailer-x.example/u?id=88231"}]),
    "proxy.log": _proxy([
        ("2026-10-12T14:20:00Z", "KST-FIN-031", "ochen", "GET", "https://Docs-Share.example:8443/r/88231", 200, 700, "203.0.113.150"),
        ("2026-10-12T14:20:31Z", "KST-FIN-031", "ochen", "POST", "https://docs-share.example:8443/r/login", 302, 990, "203.0.113.150"),
        ("2026-10-12T14:25:10Z", "KST-FIN-031", "ochen", "GET", "https://hr.kestrel.example/portal", 200, 3000, "10.10.1.41"),
        ("2026-10-12T14:26:02Z", "KST-FIN-031", "ochen", "GET", "http://198.51.100.210/a.bin", 200, 45120, "198.51.100.210")]),
}


def reference(files):
    """The marking script: what a correct solution prints."""
    text = files["headers.txt"] + "\n" + files["proxy.log"]
    out = set()
    for ip in re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", text):
        if not ip.startswith(("10.", "127.")):
            out.add(ip)
    doms = re.findall(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)", text) + re.findall(r"https?://([^/\s:]+)", text)
    for dmn in doms:
        dmn = dmn.lower()
        if dmn == "kestrel.example" or dmn.endswith(".kestrel.example"):
            continue
        if re.fullmatch(r"(?:\d{1,3}\.){3}\d{1,3}", dmn):
            continue                                    # an IP in a URL is already counted as an IP
        out.add(dmn)
    return sorted(out)


Q1 = ["The C2 server's IP address, 203.0.113.88", f"The C2 domain name, {W.C2_DOMAIN}", "The ISO-to-LNK-to-rundll32 delivery technique",
      "The SHA-256 hash of the tide.dll payload"]
Q2 = ["Post them on the company blog so customers can protect themselves", "STIX objects shared over TAXII with the ISAC",
      "A screenshot of the script's output in an e-mail", "Nothing - indicators are only useful inside Kestrel"]


def view(st, F, d):
    last = st.get("last")
    return {"task": TASK, "files": [{"name": k, "text": v} for k, v in VISIBLE.items()], "code": st.get("code") or STARTER, "starter": STARTER, "last": last,
            "report": {"fields": [F_radio("q1", "The Pyramid of Pain: which of these is the hardest for BRACKISH TIDE to change if you block it?", Q1),
                                  F_radio("q2", "The ISAC asked for these indicators. What's the standard way to share them?", Q2)],
                       "values": st.get("answers") or {}, "submit": "Submit the script"}}


def _check(code, files):
    r = pyrun.run(code, files)
    want = reference(files)
    got = pyrun.lines(r["stdout"])
    return r, got, want, got == want


def act(st, op, body, F, d):
    if op == "save":
        st["code"] = str(body.get("code", ""))[:20000]
        return {"ok": True}
    if op == "run":
        st["code"] = str(body.get("code", ""))[:20000]
        r, got, want, ok = _check(st["code"], VISIBLE)
        st["runs"] = st.get("runs", 0) + 1
        missing = [x for x in want if x not in got]
        extra = [x for x in got if x not in want]
        st["last"] = {"stdout": r["stdout"], "stderr": r["stderr"], "timeout": r["timeout"], "ok": ok, "missing": len(missing), "extra": len(extra),
                      "order": not ok and not missing and not extra, "want_n": len(want), "got_n": len(got)}
        return {"last": st["last"]}
    if op == "answers":
        st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k in ("q1", "q2")}
        return {"ok": True}
    raise ValueError("Unknown action.")


def ready(st, F):
    if not st.get("code") or st.get("code") == STARTER:
        return "Write and run your script first."


def grade(st, F):
    code = st.get("code") or ""
    _r, got, want, ok1 = _check(code, VISIBLE)
    _r2, got2, want2, ok2 = _check(code, HIDDEN)
    a = st.get("answers") or {}
    items = [("Correct output on the real files", 35 if ok1 else 0, 35, "Every indicator, lower case, sorted, nothing extra." if ok1
              else f"Expected {len(want)} lines; your script printed {len(got)}. Missing: {', '.join(x for x in want if x not in got)[:200] or 'none'}. "
                   f"Extra: {', '.join(x for x in got if x not in want)[:200] or 'none'}."),
             ("Correct output on the hidden files", 35 if ok2 else 0, 35, "It works on input it has never seen - that's automation." if ok2
              else "The hidden files have a mixed-case domain, a URL with a port number and a bare IP in a URL. Expected: " + ", ".join(want2)),
             g_eq("Pyramid of Pain", a.get("q1"), Q1[2], 15, "IPs, domains and hashes are cheap to change. A technique (a TTP) means retooling - that's what hurts."),
             g_eq("Sharing indicators", a.get("q2"), Q2[1], 15, "STIX is the format, TAXII is the transport - the standard way to share with an ISAC.")]
    return items, {"a4_script_ok": ok1 and ok2}


def debrief_extra(st, F):
    return {"iocs": reference(VISIBLE)}


def log_lines(F):
    return ["IOC extractor written: " + ", ".join(reference(VISIBLE))]


def consequences(F):
    if F.get("a4_script_ok"):
        return ["Your script is in the SOC's toolkit. The next phishing wave gets its blocklist in seconds."]
    return ["The script didn't handle every case yet. Nadia asks you to tidy it up - but the indicators from these files go to the blocklist either way."]


def story(F):
    return ["You wrote an IOC extractor for the phishing headers and proxy logs."]


def mentor(st, F):
    last = st.get("last") or {}
    return ("The player is writing a Python script.\nTask:\n" + TASK + "\nTheir current code:\n" + (st.get("code") or "")[:3000]
            + f"\nLast run: ok={last.get('ok')}, missing={last.get('missing')}, extra={last.get('extra')}, stderr={str(last.get('stderr'))[:400]}"
            + "\nHelp them debug - explain what their code does and point at the problem, but don't write the finished script for them.")
