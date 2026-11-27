"""Act 1, beat 5 - Heartbeat (packet analysis). A capture from KST-FIN-022, the laptop running BRACKISH TIDE's loader.
What the capture shows depends on beat 3: isolated -> the 20 minutes before isolation; C2 blocked -> the check-ins start failing;
neither -> a live capture in which data leaves. Built with core.pkt (the shared packet engine) - real, well-formed frames."""
import base64
import random

from core.pkt import analyze as A, dfilter as DF, net as N
from .. import world as W
from ..util import F_text, F_select, F_radio, F_area, g_eq, g_keywords

META = {"id": "a3", "n": 5, "title": "Heartbeat", "desk": "packet", "where": "SOC - packet analysis", "clock": "Tue 6 Oct · 13:30 CDT",
        "from": "Nadia Brennan, Security Operations Manager", "role": "SOC analyst (Tier 2 for the afternoon)",
        "brief": "The network team pulled a packet capture of KST-FIN-022, Kim Pham's laptop - the one that opened the ISO. Nadia wants to know how the loader "
                 "talks to BRACKISH TIDE, what it sends, and whether anything has left the building.",
        "objectives": ["Find the command-and-control (C2) domain and IP", "Work out how often it checks in", "Find what each check-in sends - and decode it",
                       "Find out whether any data left", "Write a display filter that isolates the C2 traffic", "Recommend what happens to the laptop"]}
VICTIM, DNS_SRV = "10.10.30.22", "10.10.1.10"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
BODY = "host=KST-FIN-022;user=kpham;pid=4412;ver=2.1"
BENIGN = [("outlook.office.com", "198.51.100.171"), ("kestrel.sharepoint.example", "198.51.100.172"), ("teams.example", "198.51.100.173"),
          ("dispatchpro.example", "198.51.100.174"), ("weather.example", "198.51.100.180")]
DATA_ANS = {"iso": "No - it only made small check-ins until the laptop was isolated", "blocked": "No - partway through, the connections stop getting any reply",
            "live": "Yes - one large upload of about 1.2 MB, after the server sent an 'upload' command"}
WHAT = ["The host name, the user name, a process ID and the loader version", "A list of file paths on the laptop that the attacker wants copied",
        "Kim Pham's Windows password and the Outlook session cookie", "An encryption key and a ransom note for the ransomware stage"]
NEXT = ["Collect memory and disk evidence, reimage from a known-good image, reset Kim's credentials",
        "Delete tide.dll and the TideSync Run key by hand, reboot, then put it back on the network",
        "Run a full antivirus scan with the latest signatures; if it comes back clean, reconnect it",
        "Nothing more - the C2 domain is blocked at the proxy, so the loader is harmless now"]


def branch(F):
    return "iso" if F.get("a1_isolated") else "blocked" if F.get("a1_c2_blocked") else "live"


_CAPS = {}


def cap(F):
    b = branch(F)
    if b not in _CAPS:
        _CAPS[b] = A.Cap(_build(b), name=f"KST-FIN-022_{b}.pcap")
    return _CAPS[b]


def _build(b):
    rng = random.Random(613)
    start = {"iso": W.cdt(W.TUE, "08:12"), "blocked": W.cdt(W.TUE, "08:20"), "live": W.cdt(W.TUE, "13:00")}[b]
    end = start + 1200
    block_at = W.cdt(W.TUE, "08:31") if b == "blocked" else None
    c = N.Capture(rng, start, gateway_mac=N.mac_for("10.10.30.1", "00:1b:54"))
    qid = [rng.randint(1000, 60000)]
    port = [rng.randint(49800, 50500)]

    def eport():
        port[0] += rng.randint(1, 4)
        return port[0]

    def resolve(t, name, ip):
        qid[0] += 1
        sp = eport()
        c.udp(t, VICTIM, sp, DNS_SRV, 53, N.dns_query(qid[0], name))
        c.udp(t + rng.uniform(0.001, 0.02), DNS_SRV, 53, VICTIM, sp, N.dns_response(qid[0], name, "A", [("A", ip, 300)]))
        return t + 0.03

    def http(t, method, uri, body, resp):
        f = c.tcp(VICTIM, eport(), W.C2_IP, 80, t)
        f.handshake()
        f.exchange(N.http_request(method, W.C2_DOMAIN, uri, UA, {"Content-Type": "text/plain" if method == "POST" and uri.endswith("sync") else "application/octet-stream",
                                                                  "Accept": "*/*"}, body),
                   N.http_response(200, resp, "application/json", "nginx"))
        f.close()

    # ordinary Microsoft 365 / line-of-business traffic
    t = start + 3
    while t < end:
        site, ip = rng.choice(BENIGN)
        t2 = resolve(t, site, ip)
        f = c.tcp(VICTIM, eport(), ip, 443, t2)
        f.handshake()
        f.send_chunks([N.tls_client_hello(rng, site)])
        f.send_chunks([N.tls_server_hello(rng)], False)
        f.send_chunks([N.tls_app_data(rng, rng.randint(90, 700))])
        f.send_chunks([N.tls_app_data(rng, rng.randint(700, 1380)) for _ in range(rng.randint(1, 5))], False)
        f.close()
        t += rng.uniform(25, 70)
    # the loader
    t = start + rng.uniform(4, 12)
    last_dns = -1e9
    body = base64.b64encode(BODY.encode())
    n = 0
    while t < end:
        if t - last_dns > 300:
            resolve(t, W.C2_DOMAIN, W.C2_IP)
            last_dns = t
            t += 0.05
        if block_at and t >= block_at:
            f = c.tcp(VICTIM, eport(), W.C2_IP, 80, t)          # the firewall drops it: SYN, retransmits, nothing back
            f.handshake(no_answer=True)
            for k in (1, 3):
                c.raw_tcp(t + k, VICTIM, f.cp, W.C2_IP, 80, f.cseq - 1, 0, 0x02, opts=N.SYN_OPTS_WIN)
        else:
            cmd = b'{"cmd":"sleep","t":60}'
            if b == "live" and n == 10:
                cmd = b'{"cmd":"upload","path":"C:\\\\Users\\\\kpham\\\\Documents\\\\AP\\\\*.xlsx"}'
            http(t, "POST", "/api/v2/sync", body, cmd)
            if b == "live" and n == 10:
                data = b"PK\x03\x04" + bytes(rng.getrandbits(8) for _ in range(1_200_000))
                http(t + 2.5, "POST", "/api/v2/upload?f=AP_Oct.zip", data, b'{"ok":true}')
        n += 1
        t += 60 + rng.uniform(-2.5, 2.5)
    return c.sorted_frames()


def c2_requests(cp):
    return {p.no for p in cp.pk if p.get("http.request") is not None and p.get("ip.dst") == W.C2_IP}


REPORT = [F_text("domain", "C2 domain", "name"), F_text("ip", "C2 IP address", "x.x.x.x"),
          F_select("interval", "How often does it check in?", ["About every 10 seconds", "About every 60 seconds", "About every 5 minutes", "About every hour"]),
          F_text("uri", "The URI path each check-in POSTs to", "/..."),
          F_radio("what", "Each check-in's body is Base64. Decode it. What does the loader send?", WHAT),
          F_radio("data", "Did any data leave the laptop in this capture?", list(DATA_ANS.values())),
          F_text("filter", "Write a display filter that shows the C2's HTTP requests - and nothing else", "Wireshark display filter"),
          F_radio("next", "What should happen to KST-FIN-022 now?", NEXT),
          F_area("summary", "Notes for the case", "What the loader does, how often, what it sent.", 4)]
KEYS = {f["id"] for f in REPORT}


def view(st, F, d):
    cp = cap(F)
    b = branch(F)
    note = {"iso": "EDR's recording of the last 20 minutes before KST-FIN-022 was isolated (08:12-08:32 CDT).",
            "blocked": "The network tap, 08:20-08:40 CDT - across the moment the C2 block went in.",
            "live": "A live capture from the network tap, 13:00-13:20 CDT. The laptop is still on the network."}[b]
    return {"cap": {"name": cp.name, "packets": len(cp.pk), "note": note, "host": f"KST-FIN-022 ({VICTIM})"},
            "report": {"fields": REPORT, "values": st.get("answers") or {}, "submit": "Submit the analysis"}}


def act(st, op, body, F, d):
    cp = cap(F)
    try:
        if op == "rows":
            return cp.rows(str(body.get("flt") or ""), int(body.get("offset") or 0), 400)
        if op == "detail":
            return cp.detail(int(body.get("no")))
        if op == "follow":
            return cp.follow(body.get("kind", "tcp"), int(body.get("sid")))
        if op == "conv":
            return cp.conversations(body.get("kind", "ipv4"), str(body.get("flt") or ""))
    except DF.FilterError as e:
        raise ValueError(str(e))
    if op == "answers":
        st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k in KEYS}
        return {"ok": True}
    raise ValueError("Unknown action.")


def _filter_ok(cp, flt):
    flt = (flt or "").strip()
    if not flt:
        return False
    try:
        got = set(cp.match(flt))
    except Exception:                                   # noqa: BLE001 - a broken filter just scores 0
        return False
    return got == c2_requests(cp)


def grade(st, F):
    a = st.get("answers") or {}
    cp = cap(F)
    b = branch(F)
    items = [g_eq("C2 domain", a.get("domain"), W.C2_DOMAIN, 10, "The DNS query right before each burst of check-ins."),
             g_eq("C2 IP address", a.get("ip"), W.C2_IP, 10, "The DNS answer - and every check-in goes there."),
             g_eq("Check-in interval", a.get("interval"), "About every 60 seconds", 10, "Look at the Time column of the POSTs: ~60 s apart, with a couple of seconds' jitter."),
             g_eq("URI path", a.get("uri"), "/api/v2/sync", 10, "In every POST's request line."),
             g_eq("What the check-in sends", a.get("what"), WHAT[0], 15, f"Base64-decoded: {BODY} - the loader registering the host with its operators."),
             g_eq("Did data leave?", a.get("data"), DATA_ANS[b], 15, {"iso": "Only check-ins before isolation.", "blocked": "After 08:31 every SYN goes unanswered - the block worked.",
                                                                       "live": "At the 11th check-in the server replied 'upload', and AP_Oct.zip (~1.2 MB) went straight out."}[b]),
             ("Display filter for the C2 requests", 15 if _filter_ok(cp, a.get("filter")) else 0, 15,
              'For example: http.request && ip.dst == 203.0.113.88 (or http.host == "cdn-sync.example"). It has to match every C2 request and nothing else.'),
             g_eq("What happens to the laptop", a.get("next"), NEXT[0], 10, "Malware with persistence and a C2 channel: preserve the evidence, then rebuild. "
                                                                             "Cleaning by hand leaves you guessing what you missed."),
             g_keywords("Case notes", a.get("summary"), [W.C2_DOMAIN, ["60", "minute"], ["base64", "host", "kst-fin-022"]], 5, "")]
    return items, {"a3_exfil": b == "live", "a3_filter_ok": _filter_ok(cp, a.get("filter"))}


def consequences(F):
    if F.get("a3_exfil"):
        return ["AP_Oct.zip - October's accounts payable spreadsheets, bank details and all - is in BRACKISH TIDE's hands. Finance and Legal need to know.",
                "KST-FIN-022 was still checking in when you finished. It's isolated now, on Nadia's order."]
    return ["The loader is mapped: host registration over HTTP every minute, no data taken. KST-FIN-022 goes to forensics before it's rebuilt."]


def story(F):
    return ["The loader on KST-FIN-022 " + ("uploaded October's accounts payable files (AP_Oct.zip) before it was stopped." if F.get("a3_exfil")
                                           else "was stopped before it sent any data.")]


def mentor(st, F):
    return f"Capture: {cap(F).name}, {len(cap(F).pk)} packets. Victim {VICTIM}."
