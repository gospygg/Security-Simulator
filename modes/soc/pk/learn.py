"""Packet Lab learning: lessons, a filter reference, and drills."""
import random

from core.pkt import fields as FD

LESSONS = {
    "ws_ui": ("The Wireshark window", """
Wireshark (and this Packet Lab) shows a capture in **three panes**:

| Pane | What it shows |
|---|---|
| Packet List (top) | One line per packet: No., Time, Source, Destination, Protocol, Length, Info |
| Packet Details (middle) | The selected packet decoded layer by layer: Frame → Ethernet → IP → TCP/UDP → application |
| Packet Bytes (bottom) | The raw bytes in hex and ASCII. Click a field in the middle pane and its bytes light up |

The **status bar** at the bottom shows *Packets* (total in the file) and *Displayed* (what your filter leaves).

**Layers (the OSI model in practice):**
- Layer 2 - Ethernet: MAC addresses (eth.src / eth.dst). Only meaningful on the local network.
- Layer 3 - IP: IP addresses (ip.src / ip.dst), TTL.
- Layer 4 - TCP or UDP: ports. TCP also has flags, sequence numbers and streams.
- Layer 7 - the application: DNS, HTTP, TLS, SMTP, FTP...

**Colours** (View → Coloring Rules): light purple = TCP, light blue = UDP/DNS, light green = HTTP, grey = SYN/FIN, dark red = RST, pink = ICMP, yellow-ish = ARP.

**Time column:** by default seconds since the first packet. View → Time Display Format → *Seconds Since Previous Displayed Packet* is great for spotting regular beacons.
"""),
    "ws_filters": ("Display filters", """
A **display filter** hides packets that don't match. It never changes the file. The bar turns **green** when the syntax is right, **red** when it isn't.

| Filter | Shows |
|---|---|
| `dns` | any DNS packet (any protocol name works: http, tls, arp, icmp, tcp, udp, ftp, smtp, dhcp) |
| `ip.addr == 10.10.0.53` | packets to OR from that IP |
| `ip.src == 10.20.1.105` | packets FROM that IP |
| `ip.addr == 10.20.0.0/16` | a whole subnet (CIDR) |
| `tcp.port == 443` | source OR destination port 443 |
| `tcp.dstport in {80, 443, 8080}` | a set (commas between items) |
| `tcp.port in {1..1024}` | a range |
| `http.host contains "kestrel"` | text inside a field |
| `http.request.uri matches "\\.exe$"` | regular expression (case-insensitive) |
| `frame.len > 1000` | numeric comparisons: == != > < >= <= |
| `len(dns.qry.name) > 50` | functions: len(), lower(), upper(), count() |
| `tcp.flags & 0x02` | bitwise AND - any packet with the SYN bit set |

**Combine:** `&&` or `and`, `||` or `or`, `!` or `not`, and brackets: `ip.addr == 10.10.1.10 && !(tcp.port == 22)`.

**Two classic traps**
- `tcp.flags.syn` on its own is TRUE for every TCP packet - it only tests that the field exists. Write `tcp.flags.syn == 1`.
- `ip.addr != 10.0.0.5` means "no address in the packet equals 10.0.0.5" (Wireshark 4). In older versions it meant something else - `!(ip.addr == 10.0.0.5)` is the safe way to write it.

**Shortcuts that teach you filters:** right-click any field in the details → *Apply as Filter → Selected*. Wireshark writes the filter for you.

**Capture filters are different.** They are set *before* capturing, use BPF syntax (`host 10.0.0.5`, `port 53`, `tcp port 80`, `net 10.20.0.0/16`, `not arp`) and decide what gets saved at all. You can't undo a capture filter afterwards.
"""),
    "tcp": ("TCP: handshake, flags, streams", """
**Three-way handshake:** `SYN` → `SYN, ACK` → `ACK`. Then data with ACKs. Close with `FIN, ACK` from both sides, or abort with `RST`.

| tcp.flags | Meaning |
|---|---|
| 0x002 | SYN - "can we talk?" |
| 0x012 | SYN, ACK - "yes, the port is open" |
| 0x010 | ACK |
| 0x018 | PSH, ACK - data |
| 0x011 | FIN, ACK - polite close |
| 0x004 / 0x014 | RST / RST, ACK - "go away" (closed port, or aborted) |

**Reading a port's state from the reply to a SYN:** SYN, ACK = open · RST, ACK = closed · nothing = filtered (a firewall dropped it).

**Relative numbers:** Wireshark shows sequence numbers starting at 0 so they're readable. The SYN uses up one number, so data starts at Seq=1.

**Streams:** every TCP connection gets a `tcp.stream` number. Right-click → Follow → TCP Stream shows the whole conversation as text and sets the filter `tcp.stream eq N` for you.

**UDP** has no handshake, no flags, no guarantee: DNS, DHCP, NTP, syslog, VoIP and many games use it.
"""),
    "dns": ("DNS", """
DNS turns names into addresses. Query from client (random high port) → server **UDP 53** → response with the same **Transaction ID**.

| Field | Use |
|---|---|
| `dns.qry.name` | the name asked for |
| `dns.flags.response == 0 / 1` | queries / responses |
| `dns.qry.type` | 1 A (IPv4), 28 AAAA (IPv6), 5 CNAME (alias), 15 MX (mail), 16 TXT (text), 12 PTR (reverse) |
| `dns.a` | the IPv4 answer |
| `dns.flags.rcode == 3` | NXDOMAIN - no such name |

**Security angles**
- Many NXDOMAINs from one host → malware trying generated domains (DGA), or a typo.
- Very long, random-looking names under one domain, lots of TXT queries → **DNS tunnelling** (data hidden in queries).
- DNS to an outside server instead of your own resolver → a policy bypass, maybe malware.
- A newly-seen domain that's queried, then contacted on a timer → possible C2.
"""),
    "http": ("HTTP", """
Plain HTTP (port 80/8080) is readable end to end. Requests: `GET /path HTTP/1.1` plus headers (Host, User-Agent, Cookie, Referer...). Responses: `HTTP/1.1 200 OK` plus headers (Server, Content-Type, Set-Cookie, Location...) and the body.

| Code | Meaning |
|---|---|
| 200 | OK |
| 301 / 302 | Redirect (after a login POST, 302 often means success) |
| 401 / 403 | Not logged in / forbidden |
| 404 | Not found (lots of them = someone scanning for pages) |
| 500 | Server error (SQL errors often show up here) |

Useful filters: `http.request`, `http.request.method == "POST"`, `http.response.code >= 400`, `http.user_agent contains "curl"`, `http.host == "example.com"`.

**Follow TCP Stream** reconstructs the whole exchange. **File → Export Objects → HTTP** lists every file that went over HTTP and lets you save it.
"""),
    "ws_stats": ("The Statistics menu", """
Start every unfamiliar capture with the shape of it:

- **Protocol Hierarchy** - what protocols are in the file and how much of each. Odd ones (IRC, Telnet, lots of DNS TXT) stand out.
- **Conversations** - every pair that talked (Ethernet / IPv4 / TCP / UDP tabs) with packets, bytes, start and duration. Sort by bytes to find big transfers, by duration to find long sessions, by count to find scans.
- **Endpoints** - every address with how much it sent and received. Top talkers live here.
- **I/O Graph** - packets over time. Bursts (scans, floods) and evenly-spaced spikes (beacons) jump out.

In real Wireshark they're under the Statistics menu; tshark has them too: `tshark -r file.pcap -q -z conv,ip` and `-z io,phs`.
"""),
    "scans": ("Scans", """
| Scan (nmap flag) | On the wire | Open port | Closed port |
|---|---|---|---|
| SYN / half-open (-sS) | SYN | SYN, ACK then the scanner sends RST | RST, ACK |
| Connect (-sT) | full handshake | handshake completes, scanner closes | RST, ACK |
| Xmas (-sX) | FIN + PSH + URG | no reply | RST |
| NULL (-sN) | no flags | no reply | RST |
| UDP (-sU) | UDP packet | reply or nothing | ICMP port unreachable |

No reply at all usually means **filtered** (a firewall dropped it).

**Spotting it:** one source, many destination ports, tiny packets, seconds apart. Statistics → Conversations → TCP shows hundreds of 1-2 packet conversations. Filter the open ports with `tcp.flags == 0x012`.
"""),
    "icmp": ("ICMP and ping sweeps", """
ICMP carries ping and error messages. `icmp.type == 8` echo request, `0` echo reply, `3` destination unreachable, `11` TTL exceeded (traceroute).

A **ping sweep** pings every address in a range to find live hosts (nmap -sn). Wireshark pairs requests and replies: requests with no answer show *(no response found!)* and match `icmp.no_resp`.

**Large or odd ICMP payloads** can mean ICMP tunnelling. Normal Windows ping data is 32 bytes of `abcdefghijklmnopqrstuvwabcdefghi`.
"""),
    "triage": ("Context beats packets", """
The same packets can be an attack or a scheduled job. Before you escalate:
1. Who is the source? Check the asset inventory (a vulnerability scanner? a monitoring server?).
2. Was it expected? Check the change calendar / maintenance window.
3. Does it match the tool's normal behaviour (time, targets, rate)?

Write the reason down either way. "Benign true positive: authorised VULN01 scan, CHG ticket ..." is a perfectly good outcome.
"""),
    "cleartext": ("Clear-text protocols", """
These send passwords readable to anyone who can capture the traffic:

| Protocol | Port | Where the password is | Secure replacement |
|---|---|---|---|
| HTTP form login | 80 | POST body (urlencoded-form) | HTTPS |
| HTTP Basic auth | 80 | Authorization header, Base64 (Wireshark decodes it) | HTTPS + better auth |
| FTP | 21 | `PASS` command | SFTP / FTPS |
| Telnet | 23 | keystrokes (Follow TCP Stream) | SSH |
| POP3 / IMAP / SMTP AUTH | 110 / 143 / 25 | USER/PASS, LOGIN, AUTH PLAIN (Base64) | TLS versions (995 / 993 / 587+STARTTLS) |
| SNMPv1/v2c | 161 UDP | community string | SNMPv3 |

**Base64 is an encoding, not encryption** - anyone can decode it.
"""),
    "bruteforce": ("Brute force on the wire", """
The pattern: many login attempts from one source, close together, mostly failing.

- FTP: `ftp.response.code == 530` (failed) vs `230` (success).
- HTTP: many POSTs to the login page; failures return the same page/size, success often a 302 redirect.
- SSH/RDP (encrypted): you can't see the passwords, but you see **many short connections of the same size**. One much longer, bigger session at the end = probably a successful login.

Then ask: what did they do after getting in? (files downloaded, commands run.)
"""),
    "encrypted": ("When you can't read the payload", """
TLS, SSH and VPNs hide content - not metadata. You still get:
- **Who** talked to whom (IPs, ports) and **when**.
- **How much** and in which direction (Conversations: bytes A→B vs B→A).
- **How often** - regular timing = automation (beacons).
- **Names** - DNS queries before the connection, and the TLS **SNI** (`tls.handshake.extensions_server_name`) in the Client Hello.
- **Fingerprints** - the SSH client banner, the TLS Client Hello's cipher list (that's what JA3/JA4 hash).

That's enough to find most C2 and brute-force activity without decrypting anything.
"""),
    "c2": ("Command-and-control beacons", """
Implants "phone home" on a timer to ask for commands. Signs:
- The same rare destination contacted over and over by one host.
- Regular intervals (often with a little random **jitter**: 60 s ± 5 s).
- Small, similar-sized requests and responses.
- Odd User-Agents (old IE strings, library names) or URIs with an ID per victim.
- A freshly-registered or cheap-TLD domain (.top, .xyz, .click).

**Measuring the interval:** filter one beacon packet type (e.g. its SYNs), then View → Time Display Format → Seconds Since Previous Displayed Packet.
"""),
    "carving": ("Carving files out of traffic", """
**File → Export Objects** lists files carried over HTTP, SMB, IMF (email), TFTP and FTP-DATA, with the packet, host, type and size. Save them **to an isolated analysis folder** and never run them.

Then **hash** them: PowerShell `Get-FileHash .\\file -Algorithm SHA256` or Linux `sha256sum file`, and look the hash up in threat intel / your EDR.

**Magic bytes** reveal the real type whatever the name says:

| First bytes | ASCII | Type |
|---|---|---|
| 4D 5A | MZ | Windows executable (.exe .dll .scr) |
| 50 4B 03 04 | PK.. | ZIP - also .docx .xlsx .jar .apk |
| 25 50 44 46 | %PDF | PDF |
| 7F 45 4C 46 | .ELF | Linux executable |
| D0 CF 11 E0 | | old Office (.doc .xls) |
| 89 50 4E 47 | .PNG | PNG image |
"""),
    "phish": ("Email on the wire", """
SMTP (25, or 587 with STARTTLS) between mail servers is often unencrypted inside a capture point. Commands: `EHLO`, `MAIL FROM:` (envelope sender), `RCPT TO:` (recipient), `DATA`, then the message itself (IMF: headers, body, MIME attachments in Base64), ending with a line containing only `.`.

Checks: look-alike sender domains (kestre1 vs kestrel), From vs Reply-To mismatch, macro-enabled attachments (.docm .xlsm), archives, and the sending server's IP. **Export Objects → IMF** saves the whole message.
"""),
    "l2": ("Layer 2 and local attacks", """
| Attack | What you see | Defence |
|---|---|---|
| ARP spoofing / poisoning | Unrequested ARP replies; one IP claimed by two MACs | Dynamic ARP Inspection, static ARP for gateways |
| Rogue DHCP | Two DHCP Offers for one Discover; odd router / DNS options | DHCP snooping |
| LLMNR / NBT-NS poisoning (Responder) | A workstation answering name queries for names it doesn't own, then SMB to it | Disable LLMNR & NBT-NS by GPO, SMB signing |
| MAC flooding | Thousands of new source MACs | Port security |

ARP: `arp.opcode == 1` request ("who has?"), `2` reply ("is at"). DHCP: `dhcp.option.dhcp` 1 Discover, 2 Offer, 3 Request, 5 ACK.
"""),
    "dos": ("Denial of service", """
**SYN flood:** a flood of SYNs (often from spoofed, random sources with random TTLs) that never finish the handshake, filling the server's queue. Filter `tcp.flags == 0x002`, look at the I/O graph. Defences: SYN cookies, rate limits, upstream DDoS scrubbing.

Other shapes: UDP floods, ICMP floods, and **amplification** (small spoofed requests to DNS/NTP/memcached servers that send big answers to the victim).
"""),
    "web": ("Web attacks in a capture", """
| Attack | Look for |
|---|---|
| SQL injection | `'`, `%27`, `OR 1=1`, `UNION SELECT`, `ORDER BY`, `--`; then 500 errors or unusually big responses |
| XSS | `<script>`, `%3Cscript`, `onerror=`, `javascript:` |
| Path traversal | `../`, `..%2f`, `/etc/passwd`, `win.ini` |
| Command injection | `;`, a pipe character, `$(`, `whoami`, `wget` in parameters |
| Scanners | User-Agents like sqlmap, Nikto, gobuster; hundreds of 404s |

Useful filters: `http.request.uri contains "UNION"`, `http.request.uri matches "(%27|')"`, `http.response.code == 500`, `http.user_agent contains "sqlmap"`.
"""),
    "exfil": ("Exfiltration", """
Data leaving shows as **lopsided conversations**: far more bytes out than in (Statistics → Conversations, compare Bytes A→B and B→A).

Channels: HTTP(S) POST/PUT to file-sharing or paste sites, FTP STOR, cloud storage, email attachments, and covert ones - **DNS tunnelling** (long labels, TXT queries, one domain) and ICMP with fat payloads.

Encoding tricks you'll decode: Base64, Base32 (DNS-safe, A-Z 2-7), hex.
"""),
    "realtool": ("Using the real Wireshark", """
Everything here maps 1:1 to Wireshark:

| Packet Lab | Wireshark |
|---|---|
| Filter bar | Display filter toolbar (same syntax) |
| Follow stream | Right-click → Follow → TCP Stream (Ctrl+Alt+Shift+T) |
| Statistics buttons | Statistics menu |
| Export Objects | File → Export Objects |
| Decode As | Analyze → Decode As… |
| Apply as filter | Right-click a field → Apply as Filter → Selected |

**Open in Wireshark** writes the capture as a .pcap and starts Wireshark with it. Answer the questions back here.

**tshark** (the command-line version, in the same folder) for bulk work - in PowerShell:
```
& "G:\\Security Simulator\\apps\\Wireshark\\tshark.exe" -r capture.pcap -Y "http.request" -T fields -e ip.src -e http.host -e http.request.uri
& "...\\tshark.exe" -r capture.pcap -q -z conv,ip
& "...\\tshark.exe" -r capture.pcap -q -z follow,tcp,ascii,0
& "...\\tshark.exe" -r capture.pcap --export-objects http,C:\\temp\\objects
```
"""),
    "live": ("Capturing live traffic", """
**Live Wire** makes real packets on your own PC: the game runs a small "legacy portal" on `127.0.0.1:8781` and talks to it. Traffic to 127.0.0.1 never touches a network card, so Npcap provides a special interface for it.

**Capture it yourself in Wireshark:**
1. Start Wireshark. In the interface list pick **Adapter for loopback traffic capture**.
2. In the capture filter box (above the list) type `tcp port 8781 or udp port 5300` and press Enter to start.
3. Back in the game press **Send traffic now**. Wait for "Done".
4. Stop the capture (red square). Answer the questions.

**Or let the game do it:** *Capture for me* runs dumpcap (Wireshark's capture engine) with the same filter for ~25 seconds, then opens the file.

**Decode As:** the DNS questions go to UDP 5300, so Wireshark shows them as plain UDP data. Right-click one → Decode As… → set *Current* to DNS. Malware uses odd ports on purpose; Decode As is how you read them.
"""),
}

COURSE = ["ws_ui", "ws_filters", "tcp", "dns", "http", "ws_stats", "scans", "icmp", "triage", "cleartext", "bruteforce", "encrypted", "c2",
          "carving", "phish", "l2", "dos", "web", "exfil", "realtool", "live"]

PORTS = [(20, "FTP data"), (21, "FTP"), (22, "SSH / SFTP"), (23, "Telnet"), (25, "SMTP"), (53, "DNS"), (67, "DHCP server"), (68, "DHCP client"),
         (69, "TFTP"), (80, "HTTP"), (88, "Kerberos"), (110, "POP3"), (123, "NTP"), (135, "Microsoft RPC"), (137, "NetBIOS name"),
         (139, "NetBIOS session / SMB"), (143, "IMAP"), (161, "SNMP"), (389, "LDAP"), (443, "HTTPS"), (445, "SMB"), (514, "Syslog"),
         (587, "SMTP submission"), (636, "LDAPS"), (993, "IMAPS"), (995, "POP3S"), (1433, "Microsoft SQL"), (3306, "MySQL"), (3389, "RDP"),
         (5355, "LLMNR"), (5985, "WinRM (HTTP)"), (8080, "HTTP alternate")]
FLAGS = [("0x002", "SYN"), ("0x012", "SYN, ACK"), ("0x010", "ACK"), ("0x018", "PSH, ACK"), ("0x011", "FIN, ACK"), ("0x004", "RST"),
         ("0x014", "RST, ACK"), ("0x029", "FIN, PSH, URG (Xmas)"), ("0x000", "none (NULL scan)")]
MAGIC = [("4D 5A", "Windows executable"), ("50 4B 03 04", "ZIP / Office Open XML"), ("25 50 44 46", "PDF"), ("7F 45 4C 46", "Linux ELF executable"),
         ("89 50 4E 47", "PNG image"), ("FF D8 FF", "JPEG image"), ("D0 CF 11 E0", "Old Office (OLE2)"), ("1F 8B", "GZIP")]
PITFALLS = [
    ("Show only TCP packets with the SYN flag set", "tcp.flags.syn == 1", ["tcp.flags.syn", "tcp.syn", "tcp.flags == SYN"]),
    ("Hide everything to or from 10.0.0.5", "!(ip.addr == 10.0.0.5)", ["ip.addr = 10.0.0.5", "ip.addr !10.0.0.5", "not ip 10.0.0.5"]),
    ("HTTP requests whose URI contains 'admin'", 'http.request.uri contains "admin"', ["http.request.uri == admin*", "http contains admin", "uri contains 'admin'"]),
    ("Traffic on ports 80, 443 or 8080", "tcp.port in {80, 443, 8080}", ["tcp.port == 80, 443, 8080", "tcp.port in {80 443 8080} or", "port 80 or 443"]),
    ("A capture filter (BPF) for DNS only", "udp port 53", ["dns", "udp.port == 53", "port == 53"]),
    ("DNS names longer than 50 characters", "len(dns.qry.name) > 50", ["dns.qry.name > 50", "dns.qry.name.length > 50", "length(dns) > 50"]),
    ("The whole 10.20.0.0/16 network", "ip.addr == 10.20.0.0/16", ["ip.addr == 10.20.*.*", "ip.addr contains 10.20", "net 10.20"]),
    ("Failed FTP logins", "ftp.response.code == 530", ["ftp.response == 530", "ftp.code == 530", "ftp contains failed"]),
]

FILTER_TASKS = [
    ("Show only DNS responses", "dns.flags.response == 1"),
    ("Show only HTTP requests", "http.request"),
    ("Show only TCP SYN packets that are not SYN, ACK", "tcp.flags.syn == 1 && tcp.flags.ack == 0"),
    ("Show every packet to or from {host}", "ip.addr == {host}"),
    ("Show packets bigger than 1000 bytes", "frame.len > 1000"),
    ("Show everything except ARP and DNS", "!(arp || dns)"),
    ("Show only TLS Client Hellos", "tls.handshake.type == 1"),
    ("Show DNS queries for names containing \"{word}\"", 'dns.qry.name contains "{word}" && dns.flags.response == 0'),
    ("Show TCP resets", "tcp.flags.reset == 1"),
    ("Show HTTP responses with status 200", "http.response.code == 200"),
    ("Show UDP traffic that is not DNS", "udp && !dns"),
    ("Show packets from {host} to port 443", "ip.src == {host} && tcp.dstport == 443"),
    ("Show the NTP traffic", "ntp"),
    ("Show ARP requests (who-has)", "arp.opcode == 1"),
    ("Show ICMP echo replies", "icmp.type == 0"),
    ("Show TCP packets that carry data (payload length above 0)", "tcp.len > 0"),
]


def catalog():
    return {"lessons": [{"id": k, "title": LESSONS[k][0]} for k in COURSE], "fields": FD.catalog(), "ports": PORTS}


def lesson(lid):
    if lid not in LESSONS:
        raise KeyError(lid)
    t, body = LESSONS[lid]
    return {"id": lid, "title": t, "body": body.strip()}


# ------------------------------------------------------------------------------------------ drills
DRILLS = {"filters": ("Write the filter", "Write display filters against a real capture. Graded by the packets they show."),
          "pitfalls": ("Spot the right filter", "Pick the filter that really does the job - the others are classic mistakes."),
          "flags": ("TCP flags", "Read tcp.flags values like Wireshark shows them."),
          "ports": ("Ports", "Match well-known ports and services."),
          "magic": ("Magic bytes", "Identify a file from its first bytes.")}


def drill_items(kind, rng, cap=None):
    items = []
    if kind == "filters":
        hosts = sorted({p.get("ip.src") for p in cap.pk if p.get("ip.src", "").startswith("10.20.")})
        words = ["microsoft", "google", "kestrel", "zoom", "github"]
        for text, model in rng.sample(FILTER_TASKS, 8):
            h = rng.choice(hosts) if hosts else "10.20.1.101"
            w = rng.choice(words)
            items.append({"q": text.format(host=h, word=w), "model": model.format(host=h, word=w), "kind": "filter"})
    elif kind == "pitfalls":
        for task, good, bad in rng.sample(PITFALLS, 6):
            ch = [good] + rng.sample(bad, min(3, len(bad)))
            rng.shuffle(ch)
            items.append({"q": task, "choices": ch, "answer": good, "kind": "choice"})
    elif kind == "flags":
        for hexv, name in rng.sample(FLAGS, 7):
            ch = [name] + rng.sample([n for _h, n in FLAGS if n != name], 3)
            rng.shuffle(ch)
            items.append({"q": f"tcp.flags == {hexv} means…", "choices": ch, "answer": name, "kind": "choice"})
    elif kind == "ports":
        for port, svc in rng.sample(PORTS, 10):
            if rng.random() < 0.5:
                ch = [svc] + rng.sample([s for _p, s in PORTS if s != svc], 3)
                rng.shuffle(ch)
                items.append({"q": f"Port {port} is…", "choices": ch, "answer": svc, "kind": "choice"})
            else:
                ch = [str(port)] + [str(p) for p in rng.sample([p for p, _s in PORTS if p != port], 3)]
                rng.shuffle(ch)
                items.append({"q": f"Which port does {svc} use?", "choices": ch, "answer": str(port), "kind": "choice"})
    elif kind == "magic":
        for mb, typ in rng.sample(MAGIC, 6):
            ch = [typ] + rng.sample([t for _m, t in MAGIC if t != typ], 3)
            rng.shuffle(ch)
            items.append({"q": f"A file starts with {mb}. It is…", "choices": ch, "answer": typ, "kind": "choice"})
    return items
