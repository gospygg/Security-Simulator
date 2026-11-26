"""Packet Lab story: 8 chapters from 'what is a packet' to running the real Wireshark against live traffic.

A mission = one scenario capture + some of its questions + skill objectives:
  FLT  apply a display filter that shows exactly the right packets (checked against a model filter)
  ACT  use a tool (follow, conv, endpoints, hierarchy, io, export, decode_as, detail, apply, realtool, live)
"""

CHAPTERS = [
    {"n": 1, "title": "Your first capture", "blurb": "The three panes, the status bar, and your first display filters."},
    {"n": 2, "title": "Reading protocols", "blurb": "TCP handshakes, DNS answers, HTTP requests and the statistics menu."},
    {"n": 3, "title": "Reconnaissance", "blurb": "Scans and sweeps - and when a scan is perfectly normal."},
    {"n": 4, "title": "Credentials in the clear", "blurb": "Why HTTP, Basic auth, Telnet and FTP give passwords away."},
    {"n": 5, "title": "Encrypted but not invisible", "blurb": "What you can still learn when you can't read the payload."},
    {"n": 6, "title": "Malware and phishing", "blurb": "Carve files out of traffic, hash them, read an email off the wire."},
    {"n": 7, "title": "Layer 2 and network attacks", "blurb": "ARP spoofing, rogue DHCP, LLMNR poisoning and SYN floods."},
    {"n": 8, "title": "Exfiltration, web attacks and the real tool", "blurb": "SQL injection, DNS tunnels, big uploads - then the real Wireshark."},
]


def M(mid, ch, title, scen, level, qs, skills=(), brief="", learn="", debrief="", guide=(), seed_base=0, kw=None):
    return {"id": mid, "chapter": ch, "title": title, "scen": scen, "level": level, "qs": list(qs), "skills": list(skills), "brief": brief,
            "learn": learn, "debrief": debrief, "guide": list(guide), "seed_base": seed_base, "kw": kw or {}}


def FLT(oid, text, model, hint=""):
    return {"id": oid, "type": "FLT", "text": text, "model": model, "hint": hint}


def ACT(oid, text, act, hint=""):
    return {"id": oid, "type": "ACT", "text": text, "act": act, "hint": hint}


MISSIONS = [
    # ---------------------------------------------------------------- 1
    M("1-1", 1, "Three panes", "orientation", 1, ["count", "dns_srv"],
      [ACT("detail", "Click any packet and expand a layer in the Packet Details pane", "detail",
           "Click a row in the top pane, then click the ▸ arrows in the middle pane."),
       ACT("bytes", "Click a field in the details and watch its bytes light up in the bottom pane", "bytes")],
      brief="Maya: 'Welcome to the packet desk. Before we hunt anything, learn the tool. This is five quiet minutes from the office switch.'",
      learn="ws_ui",
      debrief="Top pane = one line per packet. Middle = that packet decoded layer by layer (Ethernet → IP → TCP/UDP → the application). "
              "Bottom = the raw bytes. Click anything in one pane and the others follow.",
      guide=["Read the status bar at the bottom: 'Packets' is the total.", "Type dns in the filter bar and press Enter.",
             "Look at the Destination column of the queries - they all go to one server."]),
    M("1-2", 1, "Filters 101", "orientation", 1, ["gh", "tls_sni"],
      [FLT("f_dns", "Show only DNS traffic", "dns", "Protocol names work as filters on their own: dns, http, arp, tcp ..."),
       FLT("f_host", "Show only packets to or from the DNS server 10.10.0.53", "ip.addr == 10.10.0.53", "ip.addr matches source OR destination."),
       FLT("f_https", "Show only TCP traffic on port 443", "tcp.port == 443", "tcp.port matches source OR destination port."),
       FLT("f_combo", "Show DNS queries only (not the responses)", "dns.flags.response == 0", "Every DNS packet has dns.flags.response - 0 for questions, 1 for answers.")],
      brief="Maya: 'Nobody reads 900 packets. You filter. Learn four filters and you can already do half the job.'", learn="ws_filters",
      debrief="Display filters only HIDE packets - the capture is unchanged. Combine with && (and), || (or), ! (not). The bar turns green when the syntax is valid.",
      guide=["Type each filter, press Enter, check the bar is green.", "For the GitHub question: dns.qry.name == \"github.com\" then open the response."], seed_base=7),
    M("1-3", 1, "Hello, goodbye: the TCP handshake", "handshake", 1, ["cport", "synack", "relseq", "refused", "refused_port"],
      [FLT("f_syn", "Show only the first packet of every TCP connection (SYN without ACK)", "tcp.flags.syn == 1 && tcp.flags.ack == 0",
           "Two flags: SYN set, ACK not set. Or tcp.flags == 0x002.")],
      brief="Maya: 'Every TCP conversation starts the same way. Once you can see the handshake, scans and floods jump out at you.'", learn="tcp",
      debrief="SYN → SYN,ACK → ACK opens a connection. RST slams it shut. FIN, ACK closes it politely. "
              "A SYN answered by RST means closed; no answer means filtered."),
    # ---------------------------------------------------------------- 2
    M("2-1", 2, "Names and numbers", "dns", 1, ["nx", "nx_host", "mx", "cname", "port"],
      [FLT("f_nx", "Show only failed lookups (NXDOMAIN)", "dns.flags.rcode == 3")],
      brief="Maya: 'DNS is the phone book. Attackers use it, malware leans on it, and failed lookups tell stories.'", learn="dns",
      debrief="Query and response share a Transaction ID. rcode 3 = NXDOMAIN. Lots of NXDOMAINs from one host can mean malware trying generated domains."),
    M("2-2", 2, "Plain-text web", "http", 1, ["uri", "server", "forbidden", "codes"],
      [FLT("f_req", "Show only HTTP requests", "http.request"), ACT("follow", "Follow the TCP stream of one HTTP conversation", "follow",
                                                                    "Select an HTTP packet → Follow TCP Stream (button in the toolbar).")],
      brief="Maya: 'Plain HTTP is a gift to analysts: you see the request, the answer and every header.'", learn="http",
      debrief="Follow TCP Stream rebuilds the whole conversation: client text in red, server in blue - exactly like real Wireshark."),
    M("2-3", 2, "The statistics menu", "orientation", 2, ["count"],
      [ACT("hier", "Open Statistics → Protocol Hierarchy", "hierarchy"), ACT("conv", "Open Statistics → Conversations", "conversations"),
       ACT("ep", "Open Statistics → Endpoints", "endpoints"), ACT("io", "Open Statistics → I/O Graph", "io")],
      brief="Maya: 'Before you filter anything in a big capture, get the shape of it: who talks, how much, which protocols.'", learn="ws_stats",
      debrief="Protocol Hierarchy = what's in the capture. Conversations = who talks to whom and how much. Endpoints = top talkers. "
              "I/O Graph = bursts over time. These four views find the interesting part in seconds.", seed_base=31),
    # ---------------------------------------------------------------- 3
    M("3-1", 3, "Knocking on every door", "port_scan", 1, ["attacker", "target", "ports_total", "open", "type", "verdict"],
      [FLT("f_synack", "Show only SYN, ACK replies (the open ports)", "tcp.flags == 0x012")],
      brief="IDS alert: 'possible port scan'. Prove it, and find what's open.", learn="scans", kw={"variant": "syn"},
      debrief="SYN scan: the scanner never completes the handshake (it sends RST after SYN,ACK) - quick and quiet. Open ports are the SYN,ACKs."),
    M("3-2", 3, "Another way to knock", "port_scan", 2, ["attacker", "ports_total", "open", "type", "filtered", "verdict"],
      [ACT("conv", "Use Conversations (TCP tab) to see how many ports were touched", "conversations")],
      brief="A second scan, a different technique. Work out which.", learn="scans", seed_base=17, kw={"variant": "connect"},
      debrief="Connect scan (nmap -sT) completes the full handshake for open ports - noisier, and it shows up in the target's logs."),
    M("3-3", 3, "Who's home?", "ping_sweep", 1, ["attacker", "range", "alive", "noresp", "verdict"],
      [FLT("f_reply", "Show only echo replies", "icmp.type == 0")], brief="Sixty pings in two seconds from one workstation.", learn="icmp",
      debrief="A ping sweep (nmap -sn) finds live hosts before a port scan. icmp.no_resp shows the silent ones."),
    M("3-4", 3, "Same packets, different story", "benign", 2, ["scanner", "who", "verdict"], [],
      brief="Another 'port scan' alert. Check before you escalate.", learn="triage",
      debrief="Packets show WHAT happened. Asset inventory and the change calendar tell you WHETHER it was allowed. VULN01's scans are authorised."),
    # ---------------------------------------------------------------- 4
    M("4-1", 4, "Passwords in the clear", "http_login", 1, ["user", "first", "pw", "cookie", "fix"],
      [FLT("f_post", "Show only POST requests", 'http.request.method == "POST"')], brief="Prove the dispatch app leaks passwords.", learn="cleartext",
      debrief="Form posts over HTTP carry the password in clear text. A 302 redirect after a POST usually means the login worked."),
    M("4-2", 4, "Base64 is not encryption", "basic_auth", 1, ["hdr", "b64", "cred", "encoding"], [ACT("apply", "Right-click a field → Apply as Filter", "apply")],
      brief="The backup console uses HTTP Basic auth.", learn="cleartext",
      debrief="Basic auth = base64(user:password). Wireshark decodes it automatically. Only TLS protects it."),
    M("4-3", 4, "Telnet still lives", "telnet", 1, ["dev", "user", "pw", "cmd", "fix"], [ACT("follow", "Follow the Telnet TCP stream", "follow")],
      brief="Telnet is enabled on the core switch.", learn="cleartext",
      debrief="Telnet echoes the username (you see it twice) but not the password - which you still see, in the client's keystrokes."),
    M("4-4", 4, "Knock knock, it's FTP", "ftp_brute", 1, ["attacker", "user", "fails", "password", "file", "export", "verdict"],
      [FLT("f_530", "Show only failed FTP logins", "ftp.response.code == 530"), ACT("export", "Use File → Export Objects (FTP-DATA)", "export")],
      brief="A burst of failed FTP logins on FS01.", learn="bruteforce",
      debrief="Brute force = many failures then (maybe) a success. With FTP you can even read the winning password and the stolen file."),
    # ---------------------------------------------------------------- 5
    M("5-1", 5, "Hammering on SSH", "ssh_brute", 2, ["attacker", "conns", "client", "pw", "success", "verdict"], [ACT("conv", "Find the odd connection with Conversations", "conversations")],
      brief="sshd logs show failures from one address. The packets are encrypted - what can they still tell you?", learn="encrypted",
      debrief="Encrypted traffic still shows who, when, how often, how much and the client banner. A long two-way session after many short ones = likely success."),
    M("5-2", 5, "Like clockwork", "beacon", 2, ["dom", "victim", "ip", "interval", "count", "ua", "botid", "verdict"], [ACT("io", "Look at the I/O Graph with the beacon filtered", "io")],
      brief="Threat intel: a loader phones home about once a minute.", learn="c2", kw={"tls": False},
      debrief="Beacons are regular. Timing, a rare destination and an odd User-Agent together make the case."),
    M("5-3", 5, "Like clockwork, encrypted", "beacon", 3, ["dom", "victim", "ip", "interval", "count", "verdict"],
      [FLT("f_sni", "Show only TLS Client Hellos", "tls.handshake.type == 1")], brief="This time the implant uses HTTPS. You can't read the content - you don't need to.",
      learn="encrypted", seed_base=5, kw={"tls": True},
      debrief="SNI, DNS, timing and byte counts survive encryption. That's how analysts find C2 in HTTPS (and why JA3/JA4 fingerprints exist)."),
    # ---------------------------------------------------------------- 6
    M("6-1", 6, "Your document is ready", "malware_download", 2, ["victim", "file", "dom", "ip", "lure", "size", "magic", "sha", "verdict"],
      [ACT("export", "File → Export Objects → HTTP", "export")], brief="EDR flagged an unsigned program in a user's Downloads.", learn="carving",
      debrief="Export Objects carves files out of HTTP/SMB/FTP/IMF. Hash them and search intel - never run them. The 'MZ' magic bytes betray an .exe even when renamed."),
    M("6-2", 6, "Final notice", "phish_smtp", 2, ["sender", "look", "subject", "att", "relay", "to"], [ACT("export", "Export the attachment (Export Objects → IMF)", "export")],
      brief="A suspicious email arrived. The gateway capture has the whole delivery.", learn="phish",
      debrief="Unencrypted SMTP shows envelope (MAIL FROM/RCPT TO) and the message itself. Look-alike domains are the giveaway."),
    # ---------------------------------------------------------------- 7
    M("7-1", 7, "Who is the gateway, really?", "arp_spoof", 2, ["ip", "real", "amac", "aip", "victim", "why", "verdict"], [FLT("f_arpr", "Show only ARP replies", "arp.opcode == 2")],
      brief="Slow internet and certificate warnings on the 10.20 VLAN.", learn="l2",
      debrief="ARP has no authentication. Two MACs claiming one IP = spoofing. Dynamic ARP Inspection on the switch stops it."),
    M("7-2", 7, "Two answers to one question", "rogue_dhcp", 2, ["offers", "rogue", "chosen", "dns", "impact", "control"],
      [FLT("f_dhcp", "Show only DHCP traffic", "dhcp")], brief="A new laptop got a strange address.", learn="l2",
      debrief="First offer wins. A rogue DHCP server can hand out itself as gateway and DNS. DHCP snooping only trusts the real server's port."),
    M("7-3", 7, "Anybody know 'fileshrae'?", "llmnr", 3, ["name", "responder", "port", "why", "fix"], [FLT("f_llmnr", "Show only LLMNR", "llmnr")],
      brief="A workstation is sending SMB to another workstation.", learn="l2",
      debrief="LLMNR/NBT-NS poisoning (Responder) captures NTLM hashes. Disable both by Group Policy; require SMB signing."),
    M("7-4", 7, "Half-open everything", "syn_flood", 2, ["target", "port", "syns", "acks", "spoof", "verdict"], [ACT("io", "See the spike in the I/O Graph", "io")],
      brief="The tracking portal is down.", learn="dos",
      debrief="A SYN flood fills the server's half-open queue. SYN cookies and upstream DDoS protection are the fixes."),
    # ---------------------------------------------------------------- 8
    M("8-1", 8, "' OR the shipment", "sqli", 2, ["attacker", "tool", "param", "err", "table", "success", "filter"], [ACT("follow", "Follow the attacker's HTTP stream", "follow")],
      brief="Someone hammered track.php overnight.", learn="web",
      debrief="Errors, then boolean tests, then ORDER BY, then UNION SELECT - the classic sqlmap pattern. The response size tells you if it worked."),
    M("8-2", 8, "Data through the DNS pipe", "dns_tunnel", 3, ["victim", "dom", "type", "count", "decode", "verdict"],
      [FLT("f_long", "Show DNS queries with names longer than 50 characters", "len(dns.qry.name) > 50 && dns.flags.response == 0")],
      brief="One workstation's DNS rate jumped 40x.", learn="exfil",
      debrief="Long, random-looking labels under one domain, often TXT, at high volume = DNS tunnelling."),
    M("8-3", 8, "Something big left the building", "exfil_http", 2, ["victim", "dest", "method", "name", "size", "ua", "verdict"],
      [ACT("conv", "Sort Conversations by bytes", "conversations")], brief="DLP saw a large upload.", learn="exfil",
      debrief="Exfiltration shows as lopsided conversations: far more bytes out than in."),
    M("8-4", 8, "The real thing", "beacon", 2, ["dom", "victim", "ip", "interval", "verdict"],
      [ACT("realtool", "Open the capture in the real Wireshark (button in the toolbar)", "realtool",
           "Set the Wireshark path in Packet Lab → Real tools if the button says it can't find it.")],
      brief="Same skills, real tool. Open this capture in Wireshark and answer here.", learn="realtool", seed_base=99, kw={"tls": False},
      debrief="Everything you learned works the same in Wireshark: the filters, Follow Stream, Statistics, Export Objects."),
    M("8-5", 8, "Live wire", "live", 1, [], [ACT("live", "Capture live loopback traffic and answer the questions", "live")],
      brief="Capture REAL packets: the game will talk to its own little legacy portal on your PC while Wireshark listens.", learn="live",
      debrief="You captured, filtered, followed and decoded real traffic. Decode As is how you read a protocol on a non-standard port."),
]
BY_ID = {m["id"]: m for m in MISSIONS}
