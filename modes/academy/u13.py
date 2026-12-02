"""Unit 13 - Sockets: talking to network services directly - port checks, banner grabbing, raw HTTP.

Every exercise runs against a small practice network that the game starts on 127.0.0.1 inside your script's own process, only for as
long as your script runs. Nothing leaves your PC, and no other machine is touched.
"""
from .course import Ex, Lesson, Unit, q, extend


def lab(services):
    """Hidden setup code: a practice host on 127.0.0.1. services: {port: ("banner", text) | ("http", server_name, body)}."""
    return f'''import socket as _s, threading as _t
_SERVICES = {services!r}
_ready = []


def _serve(port, kind):
    if kind[0] == "udp":
        u = _s.socket(_s.AF_INET, _s.SOCK_DGRAM)
        u.bind(("127.0.0.1", port))
        _ready.append(port)
        while True:
            try:
                d, a = u.recvfrom(1024)
                u.sendto(kind[1].encode() + d, a)
            except OSError:
                pass
    srv = _s.socket(_s.AF_INET, _s.SOCK_STREAM)
    srv.setsockopt(_s.SOL_SOCKET, _s.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port))
    srv.listen(16)
    _ready.append(port)
    while True:
        c, _a = srv.accept()
        try:
            c.settimeout(2)
            if kind[0] == "banner":
                c.sendall(kind[1].encode())
            else:
                data = b""
                while b"\\r\\n\\r\\n" not in data:
                    chunk = c.recv(1024)
                    if not chunk:
                        break
                    data += chunk
                line = data.split(b"\\r\\n")[0].decode(errors="replace").split()
                path = line[1] if len(line) > 1 else "/"
                if path == "/":
                    status, body = "200 OK", kind[2]
                else:
                    status, body = "404 Not Found", "not found\\n"
                c.sendall((f"HTTP/1.0 {{status}}\\r\\nServer: {{kind[1]}}\\r\\nContent-Type: text/plain\\r\\nContent-Length: {{len(body)}}\\r\\n\\r\\n{{body}}").encode())
        except OSError:
            pass
        finally:
            c.close()


_p = _k = None
for _p, _k in _SERVICES.items():
    _t.Thread(target=_serve, args=(_p, _k), daemon=True).start()
import time as _time
_end = _time.time() + 5
while len(_ready) < len(_SERVICES) and _time.time() < _end:
    _time.sleep(0.01)
del _p, _k, _end
'''


BANNERS = [("ssh", "SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.6\r\n"), ("ftp", "220 (vsFTPd 3.0.5)\r\n"), ("smtp", "220 mail.lab.test ESMTP Postfix\r\n"),
           ("telnet", "Ubuntu 22.04.3 LTS\r\nlab login: "), ("mysql", "5.7.44-log MySQL Community Server\r\n"), ("pop3", "+OK Dovecot ready.\r\n")]


def _net(r, n_open=3, n_closed=2, http=False):
    base = r.randrange(20000, 60000)
    ports = r.sample(range(base, base + 200), n_open + n_closed + (1 if http else 0))
    services = {}
    kinds = r.sample(BANNERS, n_open)
    for p, (name, banner) in zip(ports[:n_open], kinds):
        services[p] = ("banner", banner)
    if http:
        services[ports[-1]] = ("http", r.choice(["nginx/1.18.0", "Apache/2.4.41 (Ubuntu)", "Microsoft-IIS/10.0", "LabHTTP/1.2"]),
                               r.choice(["Welcome to the intranet\n", "Login required\n", "It works!\n"]))
    return {"services": services, "ports": sorted(ports[: n_open + n_closed] + ([ports[-1]] if http else [])), "http": ports[-1] if http else None}


GIVEN = lambda v: f'host = "127.0.0.1"\nports = {q(v["ports"])}'         # noqa: E731

# ------------------------------------------------------------------ 13.1 sockets and ports
L1 = Lesson("13.1", "Sockets and ports", """
Every network service - SSH, a web server, a database - **listens** on a **port** (a number from 1 to 65535) on an IP address. A
**socket** is your program's end of a network connection. Python's `socket` module is how every network tool - scanners, clients,
servers - talks to the network.

To check whether a port is open, try to connect:

```python
import socket

s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)   # IPv4, TCP
s.settimeout(0.5)                                       # don't wait forever
result = s.connect_ex(("127.0.0.1", 22))               # 0 means it connected
s.close()
print("open" if result == 0 else "closed")
```

- `AF_INET` = IPv4, `SOCK_STREAM` = TCP.
- `connect_ex` returns `0` on success and an error number otherwise (`connect` raises an exception instead).
- `settimeout` stops one silent port from hanging your script.
- Always `close()` the socket - or use `with socket.socket(...) as s:`, which closes it for you.

In these exercises, the game runs a small **practice network on 127.0.0.1**, only while your script runs. Only ever probe systems you own or
are authorized to test - scanning other people's hosts can be illegal.
""", [
    Ex("13.1a", "write", "Is it open?", "Print `open` or `closed` for the first port in `ports` on `host`. Use `connect_ex` with a 0.5 second timeout.",
       make=lambda r: _net(r, 1, 1), given=GIVEN, setup=lambda v: lab(v["services"]),
       solution='import socket\n\ns = socket.socket(socket.AF_INET, socket.SOCK_STREAM)\ns.settimeout(0.5)\nresult = s.connect_ex((host, ports[0]))\ns.close()\nprint("open" if result == 0 else "closed")',
       hints=["socket.socket(socket.AF_INET, socket.SOCK_STREAM), then settimeout(0.5).", "connect_ex((host, ports[0])) returns 0 when it's open.", "Note the double brackets: connect_ex takes one (host, port) tuple."]),
    Ex("13.1b", "write", "With a with block", "Same check, for **every** port in `ports`, printing `<port> open` or `<port> closed`. Use `with socket.socket(...) as s:` so each socket closes itself.",
       make=lambda r: _net(r, 2, 2), given=GIVEN, setup=lambda v: lab(v["services"]),
       solution='import socket\n\nfor port in ports:\n    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:\n        s.settimeout(0.5)\n        state = "open" if s.connect_ex((host, port)) == 0 else "closed"\n    print(port, state)',
       hints=["A new socket for each port - inside the loop.", "with socket.socket(...) as s: closes it at the end of the block."]),
    Ex("13.1c", "mcq", "connect or connect_ex?", "Why do port scanners usually use `connect_ex` rather than `connect`?",
       options=["It returns an error code instead of raising, so no try/except is needed", "It sends fewer packets, so scans finish faster on the network",
                "It hides the connection attempt from firewalls and logs", "It never needs a timeout, even for filtered ports"],
       answer=0, why="connect raises an exception for a closed or filtered port; connect_ex returns 0 or an error number, which reads naturally in a loop."),
], key=["socket.socket(socket.AF_INET, socket.SOCK_STREAM) = a TCP socket", "s.settimeout(0.5); s.connect_ex((host, port)) == 0 means open", "Close sockets - with socket.socket(...) as s:", "Only scan what you're authorized to"])

# ------------------------------------------------------------------ 13.2 a port scanner
L2 = Lesson("13.2", "A simple port scanner", """
A **TCP connect scan** is the loop you just wrote, wrapped in a function:

```python
import socket

def is_open(host, port, timeout=0.5):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(timeout)
        return s.connect_ex((host, port)) == 0

open_ports = [p for p in range(20, 1025) if is_open("127.0.0.1", p)]
print(open_ports)
```

This is what `nmap -sT` does (nmap is far faster: it runs many probes at once and has smarter timing). A connect scan completes the full
TCP handshake, so it **shows up in the target's logs** - defenders see it, which is why you only scan with permission.

A closed port answers immediately ("connection refused"); a **filtered** port (a firewall drops the packets) never answers, so the
timeout decides how long you wait. Short timeouts = fast scans, but you might miss slow services.
""", [
    Ex("13.2a", "write", "is_open() and a scan", "Write `is_open(host, port)` (0.5 s timeout), then use it to print a list of the open ports in `ports`.",
       make=lambda r: _net(r, 3, 2), given=GIVEN, setup=lambda v: lab(v["services"]),
       solution='import socket\n\n\ndef is_open(host, port):\n    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:\n        s.settimeout(0.5)\n        return s.connect_ex((host, port)) == 0\n\n\nprint([p for p in ports if is_open(host, p)])',
       hints=["is_open returns the comparison connect_ex(...) == 0.", "A list comprehension with if is_open(host, p)."]),
    Ex("13.2b", "write", "Scan summary", "Scan `ports` on `host`. Print `<n> open, <m> closed`, then `open: ` followed by the open ports joined with commas.",
       make=lambda r: _net(r, 2, 3), given=GIVEN, setup=lambda v: lab(v["services"]),
       solution='import socket\n\nopen_ports = []\nfor p in ports:\n    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:\n        s.settimeout(0.5)\n        if s.connect_ex((host, p)) == 0:\n            open_ports.append(p)\nprint(f"{len(open_ports)} open, {len(ports) - len(open_ports)} closed")\nprint("open: " + ",".join(str(p) for p in open_ports))',
       hints=["Collect the open ones in a list.", '",".join(str(p) for p in open_ports)']),
    Ex("13.2c", "mcq", "Filtered", "A scan of one port waits the full timeout every time and never gets an answer. What's the most likely reason?",
       options=["A firewall is silently dropping the packets (filtered)", "The port is closed", "The port is open but slow to start", "The host name is wrong"], answer=0,
       why="A closed port actively refuses (fast). Silence until the timeout usually means something in between drops the traffic - nmap calls that 'filtered'."),
], key=["Connect scan = try each port, 0 = open", "Closed answers fast; filtered stays silent until the timeout", "Connect scans are logged by the target"])

# ------------------------------------------------------------------ 13.3 banner grabbing
L3 = Lesson("13.3", "Banner grabbing", """
Many services announce themselves the moment you connect - a **banner**: software name and often the exact version. Versions map to known
vulnerabilities, so banners are gold for both attackers and defenders (find the outdated server before someone else does).

```python
import socket

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.settimeout(1)
    s.connect(("127.0.0.1", 22))
    banner = s.recv(1024).decode(errors="replace").strip()
print(banner)          # e.g. SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.6
```

- `recv(1024)` reads up to 1024 **bytes** that have arrived.
- `.decode(errors="replace")` turns bytes into text without crashing on odd characters.
- Some services (like HTTP) say nothing until you send a request - next lesson.

Common banner starts: `SSH-2.0-` (SSH), `220` (FTP and SMTP greetings), `+OK` (POP3). Telnet shows a login prompt - unencrypted, so its
mere presence is a finding.
""", [
    Ex("13.3a", "write", "Grab one banner", "Connect to the first port in `ports` (it's open) and print its banner, stripped.",
       make=lambda r: _net(r, 1, 0), given=GIVEN, setup=lambda v: lab(v["services"]),
       solution='import socket\n\nwith socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:\n    s.settimeout(1)\n    s.connect((host, ports[0]))\n    print(s.recv(1024).decode(errors="replace").strip())',
       hints=["connect((host, ports[0])), then recv(1024).", '.decode(errors="replace").strip() turns it into clean text.']),
    Ex("13.3b", "write", "Banner sweep", "For every **open** port in `ports`, print `<port> <first line of its banner>`. Skip closed ports. (Banners can be several lines - keep only the first.)",
       make=lambda r: _net(r, 3, 2), given=GIVEN, setup=lambda v: lab(v["services"]),
       solution='import socket\n\nfor p in ports:\n    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:\n        s.settimeout(0.5)\n        if s.connect_ex((host, p)) != 0:\n            continue\n        s.settimeout(1)\n        banner = s.recv(1024).decode(errors="replace").strip()\n    print(p, banner.splitlines()[0])',
       hints=["connect_ex tells you if it's open; continue if not.", "banner.splitlines()[0] is the first line."]),
    Ex("13.3c", "write", "Name the service", "For every open port in `ports`, print `<port> <service>`, where service is `ssh` if the banner starts with `SSH-`, `mail-or-ftp` if it starts with `220`, `pop3` if it starts with `+OK`, otherwise `unknown`.",
       make=lambda r: _net(r, 4, 1), given=GIVEN, setup=lambda v: lab(v["services"]),
       solution='import socket\n\nfor p in ports:\n    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:\n        s.settimeout(0.5)\n        if s.connect_ex((host, p)) != 0:\n            continue\n        s.settimeout(1)\n        banner = s.recv(1024).decode(errors="replace").strip()\n'
                '    if banner.startswith("SSH-"):\n        name = "ssh"\n    elif banner.startswith("220"):\n        name = "mail-or-ftp"\n    elif banner.startswith("+OK"):\n        name = "pop3"\n    else:\n        name = "unknown"\n    print(p, name)',
       hints=["Grab the banner as before.", "An if/elif chain on banner.startswith(...)."]),
], key=["s.recv(1024) reads up to 1024 bytes", ".decode(errors=\"replace\").strip()", "Banners reveal software and versions - a finding when outdated or unencrypted"])

# ------------------------------------------------------------------ 13.4 raw HTTP
L4 = Lesson("13.4", "Speaking HTTP by hand", """
HTTP is just text over a socket. The client sends a request; the server answers with a status line, headers, a blank line, then the body:

```python
import socket

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.settimeout(2)
    s.connect(("127.0.0.1", 8080))
    s.sendall(b"GET / HTTP/1.0\\r\\nHost: lab\\r\\n\\r\\n")
    data = b""
    while True:
        chunk = s.recv(4096)
        if not chunk:            # empty = the server closed the connection
            break
        data += chunk

head, body = data.decode().split("\\r\\n\\r\\n", 1)
lines = head.split("\\r\\n")
print(lines[0])                  # HTTP/1.0 200 OK
for h in lines[1:]:
    name, value = h.split(": ", 1)
    print(name, "=", value)
```

- `b"..."` is a **bytes** literal - sockets send bytes. `sendall` sends all of it.
- HTTP lines end with `\\r\\n`; a blank line (`\\r\\n\\r\\n`) separates headers from the body.
- A response can arrive in pieces, so keep calling `recv` until it returns `b""`.

The `Server` header often names the web server and version - another banner. (For real web work you'd use a library like `urllib` or
`requests`; doing it by hand once shows you what they hide.)
""", [
    Ex("13.4a", "write", "Status line", "The web server is on port `web`. Send `GET / HTTP/1.0` (with a Host header) and print just the status line of the response.",
       make=lambda r: _net(r, 0, 0, http=True), given=lambda v: f'host = "127.0.0.1"\nweb = {v["http"]}', setup=lambda v: lab(v["services"]),
       solution='import socket\n\nwith socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:\n    s.settimeout(2)\n    s.connect((host, web))\n    s.sendall(b"GET / HTTP/1.0\\r\\nHost: lab\\r\\n\\r\\n")\n    data = b""\n    while True:\n        chunk = s.recv(4096)\n        if not chunk:\n            break\n        data += chunk\nprint(data.decode().split("\\r\\n")[0])',
       hints=['Send b"GET / HTTP/1.0\\r\\nHost: lab\\r\\n\\r\\n".', "Read until recv gives b\"\".", 'The status line is everything before the first "\\r\\n".']),
    Ex("13.4b", "write", "Fingerprint the web server", "Request `/` from the web server on port `web`. Print the value of the `Server` header, then the body (stripped).",
       make=lambda r: _net(r, 0, 0, http=True), given=lambda v: f'host = "127.0.0.1"\nweb = {v["http"]}', setup=lambda v: lab(v["services"]),
       solution='import socket\n\nwith socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:\n    s.settimeout(2)\n    s.connect((host, web))\n    s.sendall(b"GET / HTTP/1.0\\r\\nHost: lab\\r\\n\\r\\n")\n    data = b""\n    while True:\n        chunk = s.recv(4096)\n        if not chunk:\n            break\n        data += chunk\n'
                'head, body = data.decode().split("\\r\\n\\r\\n", 1)\nfor line in head.split("\\r\\n")[1:]:\n    name, value = line.split(": ", 1)\n    if name == "Server":\n        print(value)\nprint(body.strip())',
       hints=['Split the response once on "\\r\\n\\r\\n": headers, then body.', 'Each header line splits on ": " into name and value.']),
    Ex("13.4c", "mcq", "Why loop on recv?", "Why does the code keep calling `recv()` until it returns `b\"\"`?",
       options=["Data can arrive in pieces; an empty result means the server closed", "recv() only ever reads one line of text at a time",
                "HTTP needs the request to be sent twice before replying", "To slow the connection down so the server can keep up"],
       answer=0, why="TCP is a stream: one recv may return part of the data. An empty bytes result means the other side closed the connection, so you have it all."),
], key=['s.sendall(b"GET / HTTP/1.0\\r\\nHost: x\\r\\n\\r\\n")', "Loop recv() until it returns b\"\"", "Status line, headers, blank line, body", "The Server header is a banner too"])

# ================================================================== more practice (content version 3)
SOCK = "with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:"
GET = ('import socket\n\n\ndef get(host, port, path):\n    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:\n        s.settimeout(2)\n        s.connect((host, port))\n'
       '        s.sendall(f"GET {path} HTTP/1.0\\r\\nHost: lab\\r\\n\\r\\n".encode())\n        data = b""\n        while True:\n            chunk = s.recv(4096)\n'
       '            if not chunk:\n                break\n            data += chunk\n    return data.decode()\n')


def _net_ssh(r, n_open=2, n_closed=1):
    """Like _net, but the first open port is always SSH."""
    v = _net(r, n_open, n_closed)
    first = next(p for p in v["ports"] if p in v["services"])
    v["services"][first] = ("banner", r.choice(["SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.6\r\n", "SSH-2.0-OpenSSH_7.4\r\n", "SSH-2.0-dropbear_2022.83\r\n"]))
    v["ssh"] = first
    return v


def _unet(r, n_ok=2, n_dead=1, tcp=0):
    """UDP practice ports: n_ok answer every datagram with "ACK " + what they got; n_dead have nothing listening."""
    base = r.randrange(20000, 60000)
    ports = r.sample(range(base, base + 200), n_ok + n_dead + tcp)
    services = {p: ("udp", "ACK ") for p in ports[:n_ok]}
    kinds = r.sample(BANNERS, tcp)
    for p, (name, banner) in zip(ports[n_ok + n_dead:], kinds):
        services[p] = ("banner", banner)
    udp = sorted(ports[:n_ok + n_dead])
    return {"services": services, "udp": udp, "tcp": sorted(ports[n_ok + n_dead:])}


extend(L1, [
    Ex("13.1d", "write", "connect and catch it", "For every port in `ports`, try `s.connect((host, port))` (0.5 s timeout). Print `<port> connected`, or `<port> failed` when it raises - catch `OSError`, which covers both a refusal and a timeout.",
       make=lambda r: _net(r, 2, 2), given=GIVEN, setup=lambda v: lab(v["services"]),
       solution=f'import socket\n\nfor port in ports:\n    {SOCK}\n        s.settimeout(0.5)\n        try:\n            s.connect((host, port))\n            print(port, "connected")\n        except OSError:\n            print(port, "failed")',
       hints=["connect() raises instead of returning a code.", "ConnectionRefusedError and timeouts are both kinds of OSError."], v=3),
    Ex("13.1e", "write", "How many are open?", "Print how many of the ports in `ports` are open on `host` (0.5 s timeout).",
       make=lambda r: _net(r, r.randrange(1, 4), 2), given=GIVEN, setup=lambda v: lab(v["services"]),
       solution=f'import socket\n\ncount = 0\nfor port in ports:\n    {SOCK}\n        s.settimeout(0.5)\n        if s.connect_ex((host, port)) == 0:\n            count += 1\nprint(count)',
       hints=["A counter, and the connect_ex check in the loop.", "count += 1 when connect_ex gives 0."], v=3),
    Ex("13.1f", "write", "First open port", "Print the first port in `ports` that's open on `host`, then stop checking. Print `none` if none are.",
       make=lambda r: _net(r, r.randrange(0, 3), 3), given=GIVEN, setup=lambda v: lab(v["services"]),
       solution=f'import socket\n\nfound = None\nfor port in ports:\n    {SOCK}\n        s.settimeout(0.5)\n        if s.connect_ex((host, port)) == 0:\n            found = port\n            break\nprint(found if found else "none")',
       hints=["break as soon as one connects.", "Keep the port in a variable that starts as None."], v=3),
])

extend(L2, [
    Ex("13.2d", "write", "A timeout parameter", "Write `is_open(host, port, timeout=0.5)`, then print `<port>:<open or closed>` for each port in `ports`, calling it with `timeout=0.3`.",
       make=lambda r: _net(r, 2, 2), given=GIVEN, setup=lambda v: lab(v["services"]),
       solution=f'import socket\n\n\ndef is_open(host, port, timeout=0.5):\n    {SOCK}\n        s.settimeout(timeout)\n        return s.connect_ex((host, port)) == 0\n\n\nfor p in ports:\n    print(f"{{p}}:{{\'open\' if is_open(host, p, timeout=0.3) else \'closed\'}}")',
       hints=["The default goes in the def line: timeout=0.5.", "Call it with is_open(host, p, timeout=0.3)."], v=3),
    Ex("13.2e", "write", "Closed list", "Scan `ports` on `host` and print the **closed** ports as a list.",
       make=lambda r: _net(r, 2, 3), given=GIVEN, setup=lambda v: lab(v["services"]),
       solution=f'import socket\n\nclosed = []\nfor p in ports:\n    {SOCK}\n        s.settimeout(0.5)\n        if s.connect_ex((host, p)) != 0:\n            closed.append(p)\nprint(closed)',
       hints=["Same scan, opposite test.", "connect_ex(...) != 0 means closed (or filtered)."], v=3),
    Ex("13.2f", "write", "Name what you find", "`names` maps some ports to service names. Scan `ports` and print `<port> <name>` for each open port, using `unknown` for ports not in `names`.",
       make=lambda r: (lambda v: dict(v, names=dict(zip(list(v["services"])[:2], r.sample(["ssh", "ftp", "smtp", "mysql"], 2)))))(_net(r, 3, 2)),
       given=lambda v: GIVEN(v) + f"\nnames = {q(v['names'])}", setup=lambda v: lab(v["services"]),
       solution=f'import socket\n\nfor p in ports:\n    {SOCK}\n        s.settimeout(0.5)\n        if s.connect_ex((host, p)) == 0:\n            print(p, names.get(p, "unknown"))',
       hints=["Scan as usual; look up open ones in the dict.", 'names.get(p, "unknown")'], v=3),
])

extend(L3, [
    Ex("13.3d", "write", "SSH software", "`ssh` is an SSH port on `host`. Grab its banner (like `SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.6`) and print just the software part: `OpenSSH_8.9p1`.",
       make=lambda r: _net_ssh(r, 1, 0), given=lambda v: f'host = "127.0.0.1"\nssh = {v["ssh"]}', setup=lambda v: lab(v["services"]),
       solution=f'import socket\n\n{SOCK}\n    s.settimeout(1)\n    s.connect((host, ssh))\n    banner = s.recv(1024).decode(errors="replace").strip()\nprint(banner.split("-", 2)[2].split()[0])',
       hints=['split("-", 2) splits only at the first two dashes.', "Part [2] is the rest; its first word is the software."], v=3),
    Ex("13.3e", "write", "Banner or silence", "For every port in `ports` (all open), print `<port> <first banner line>`, or `<port> (no banner)` when nothing arrives within 1 second - catch `socket.timeout`.",
       make=lambda r: (lambda v: dict(v, ports=sorted(v["services"])))(_net(r, 2, 0, http=True)), given=GIVEN, setup=lambda v: lab(v["services"]),
       solution=f'import socket\n\nfor p in ports:\n    {SOCK}\n        s.settimeout(1)\n        s.connect((host, p))\n        try:\n            banner = s.recv(1024).decode(errors="replace").strip()\n            print(p, banner.splitlines()[0])\n        except socket.timeout:\n            print(p, "(no banner)")',
       hints=["A web server waits for you to speak first, so recv() times out.", "try / except socket.timeout around the recv."], v=3),
    Ex("13.3f", "write", "Save the banners", "Grab the banner of every open port in `ports` and write `banners.txt` with one line per open port: `<port> <first banner line>`.",
       make=lambda r: _net(r, 3, 1), given=GIVEN, setup=lambda v: lab(v["services"]),
       solution=f'import socket\n\nwith open("banners.txt", "w", encoding="utf-8") as out:\n    for p in ports:\n        {SOCK}\n            s.settimeout(0.5)\n            if s.connect_ex((host, p)) != 0:\n                continue\n            s.settimeout(1)\n            banner = s.recv(1024).decode(errors="replace").strip()\n        print(p, banner.splitlines()[0], file=out)',
       probe='print(open("banners.txt", encoding="utf-8").read(), end="")',
       hints=["Open the output file once, around the whole scan.", "print(..., file=out) for each open port."], v=3),
])

extend(L4, [
    Ex("13.4d", "write", "Status codes", "`get(host, port, path)` is given: it returns the whole HTTP response as text. For each path in `paths`, print `<path> <status code>` (the number from the status line).",
       make=lambda r: dict(_net(r, 0, 0, http=True), paths=r.sample(["/", "/admin", "/login", "/backup.zip"], 3)),
       given=lambda v: GET + f'\nhost = "127.0.0.1"\nweb = {v["http"]}\npaths = {q(v["paths"])}', setup=lambda v: lab(v["services"]),
       solution='for path in paths:\n    resp = get(host, web, path)\n    print(path, resp.split("\\r\\n")[0].split()[1])',
       hints=['The status line is the first line: "HTTP/1.0 404 Not Found".', "Split it on spaces; the code is word [1]."], v=3),
    Ex("13.4e", "write", "Check the length", "`get()` is given. Request `/` from port `web`. Print the `Content-Length` header's value, then `ok` if it equals the body's length, otherwise `mismatch`.",
       make=lambda r: _net(r, 0, 0, http=True), given=lambda v: GET + f'\nhost = "127.0.0.1"\nweb = {v["http"]}', setup=lambda v: lab(v["services"]),
       solution='head, body = get(host, web, "/").split("\\r\\n\\r\\n", 1)\nfor line in head.split("\\r\\n")[1:]:\n    name, value = line.split(": ", 1)\n    if name == "Content-Length":\n        print(value)\n        print("ok" if int(value) == len(body) else "mismatch")',
       hints=['Split headers from body on "\\r\\n\\r\\n".', "The header value is text: int() it before comparing with len(body)."], v=3),
    Ex("13.4f", "write", "Your own GET", "Write `status(host, port, path)` that sends a `GET` for `path` and returns the status code as an **int**. Then print `status(host, web, \"/\")` and `status(host, web, \"/secret\")`.",
       make=lambda r: _net(r, 0, 0, http=True), given=lambda v: f'host = "127.0.0.1"\nweb = {v["http"]}', setup=lambda v: lab(v["services"]),
       solution=f'import socket\n\n\ndef status(host, port, path):\n    {SOCK}\n        s.settimeout(2)\n        s.connect((host, port))\n        s.sendall(f"GET {{path}} HTTP/1.0\\r\\nHost: lab\\r\\n\\r\\n".encode())\n        data = b""\n        while True:\n            chunk = s.recv(4096)\n            if not chunk:\n                break\n            data += chunk\n    return int(data.decode().split()[1])\n\n\nprint(status(host, web, "/"))\nprint(status(host, web, "/secret"))',
       hints=['Build the request with an f-string, then .encode() it to bytes.', "The second word of the response is the code: int(data.decode().split()[1])."], v=3),
])

# ------------------------------------------------------------------ 13.5 timeouts and UDP (new lesson)
L5 = Lesson("13.5", "Timeouts and UDP", """
### Timeouts

`settimeout(seconds)` puts a limit on **every** blocking call on that socket - `connect`, `recv`, `sendall`. When the limit runs out
Python raises `socket.timeout` (the same thing as `TimeoutError`). Catch it, and your tool reports "no answer" instead of hanging:

```python
s.settimeout(1)
try:
    data = s.recv(1024)
except socket.timeout:
    data = None              # the service said nothing
```

Choose timeouts on purpose: too short and you miss slow services; too long and a scan of a thousand filtered ports takes forever.

### UDP

DNS, SNMP, NTP, syslog and DHCP use **UDP**: no connection and no handshake - you just send a **datagram** and maybe get one back.

```python
import socket

with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:   # DGRAM = UDP
    s.settimeout(1)
    s.sendto(b"hello", ("127.0.0.1", 5353))                   # no connect() needed
    try:
        data, addr = s.recvfrom(1024)                          # the reply and who sent it
        print(data.decode())
    except OSError:
        print("no answer")
```

That makes UDP hard to scan: silence might mean "closed", "filtered", or "open but only answers the right question". Scanners report
such ports as **open|filtered**. Sometimes the OS does report a closed port (as a connection reset or refusal) - catching `OSError`
covers that and timeouts in one go.

In these exercises the practice UDP ports reply `ACK ` followed by whatever you sent.
""", [
    Ex("13.5a", "write", "Send and receive", "Send `ping` to UDP port `port` on `host` and print the reply (decoded).",
       make=lambda r: _unet(r, 1, 0), given=lambda v: f'host = "127.0.0.1"\nport = {v["udp"][0]}', setup=lambda v: lab(v["services"]),
       solution='import socket\n\nwith socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:\n    s.settimeout(1)\n    s.sendto(b"ping", (host, port))\n    data, addr = s.recvfrom(1024)\nprint(data.decode())',
       hints=["socket.SOCK_DGRAM makes a UDP socket.", "sendto(bytes, (host, port)), then data, addr = s.recvfrom(1024)."], v=3),
    Ex("13.5b", "write", "Ask a question", "Send the text `lookup <name>` (as bytes) to UDP port `port` and print the reply, stripped.",
       make=lambda r: dict(_unet(r, 1, 0), name=r.choice(["ws-0142.lab", "dc01.lab", "printer.lab"])),
       given=lambda v: f'host = "127.0.0.1"\nport = {v["udp"][0]}\nname = {q(v["name"])}', setup=lambda v: lab(v["services"]),
       solution='import socket\n\nwith socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:\n    s.settimeout(1)\n    s.sendto(f"lookup {name}".encode(), (host, port))\n    data, addr = s.recvfrom(1024)\nprint(data.decode().strip())',
       hints=["Build the text with an f-string, then .encode() it.", "recvfrom gives (data, address)."], v=3),
    Ex("13.5c", "write", "Who answers?", "For each UDP port in `udp`, send `probe` and print `<port> answered` or `<port> no answer` (1 second timeout, catch `OSError`).",
       make=lambda r: _unet(r, 2, 2), given=lambda v: f'host = "127.0.0.1"\nudp = {q(v["udp"])}', setup=lambda v: lab(v["services"]),
       solution='import socket\n\nfor p in udp:\n    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:\n        s.settimeout(1)\n        s.sendto(b"probe", (host, p))\n        try:\n            s.recvfrom(1024)\n            print(p, "answered")\n        except OSError:\n            print(p, "no answer")',
       hints=["A new UDP socket per port.", "The recvfrom goes in try; except OSError catches timeouts and resets."], v=3),
    Ex("13.5d", "write", "A silent TCP service", "Connect to the web port `web` but **don't** send anything. Wait up to 0.5 seconds for data; print `silent` if it times out, otherwise print what arrived.",
       make=lambda r: _net(r, 0, 0, http=True), given=lambda v: f'host = "127.0.0.1"\nweb = {v["http"]}', setup=lambda v: lab(v["services"]),
       solution=f'import socket\n\n{SOCK}\n    s.settimeout(0.5)\n    s.connect((host, web))\n    try:\n        print(s.recv(1024).decode())\n    except socket.timeout:\n        print("silent")',
       hints=["The timeout covers recv too.", "except socket.timeout: print(\"silent\")"], v=3),
    Ex("13.5e", "write", "UDP scan report", "Probe each port in `udp` as before. Print `<port> open` for ones that answer and `<port> open|filtered` for the rest, then a last line `answered: N`.",
       make=lambda r: _unet(r, r.randrange(1, 3), 2), given=lambda v: f'host = "127.0.0.1"\nudp = {q(v["udp"])}', setup=lambda v: lab(v["services"]),
       solution='import socket\n\nanswered = 0\nfor p in udp:\n    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:\n        s.settimeout(1)\n        s.sendto(b"probe", (host, p))\n        try:\n            s.recvfrom(1024)\n        except OSError:\n            print(p, "open|filtered")\n            continue\n    print(p, "open")\n    answered += 1\nprint("answered:", answered)',
       hints=["Silence isn't proof of closed - hence open|filtered.", "continue in the except; count after it."], v=3),
    Ex("13.5f", "write", "TCP and UDP together", "Print `tcp/<port> open|closed` for each port in `tcp` (0.5 s), then `udp/<port> answered|no answer` for each port in `udp` (1 s).",
       make=lambda r: (lambda v: dict(v, tcp=sorted(v["tcp"] + [v["udp"][-1] + 1000])))(_unet(r, 1, 1, tcp=1)),
       given=lambda v: f'host = "127.0.0.1"\ntcp = {q(v["tcp"])}\nudp = {q(v["udp"])}', setup=lambda v: lab(v["services"]),
       solution=f'import socket\n\nfor p in tcp:\n    {SOCK}\n        s.settimeout(0.5)\n        state = "open" if s.connect_ex((host, p)) == 0 else "closed"\n    print(f"tcp/{{p}} {{state}}")\nfor p in udp:\n    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:\n        s.settimeout(1)\n        s.sendto(b"probe", (host, p))\n        try:\n            s.recvfrom(1024)\n            state = "answered"\n        except OSError:\n            state = "no answer"\n    print(f"udp/{{p}} {{state}}")',
       hints=["Two loops: SOCK_STREAM for tcp, SOCK_DGRAM for udp.", 'f"tcp/{p} {state}"'], v=3),
], key=["settimeout covers connect, recv and send; except socket.timeout", "UDP: socket.SOCK_DGRAM, sendto(data, (host, port)), recvfrom(1024)",
        "No UDP answer = open|filtered, not closed", "except OSError catches timeouts, refusals and resets"], v=3)

# ------------------------------------------------------------------ 13.6 review (new lesson)
L6 = Lesson("13.6", "Unit review: network drills", """
No new reading - just reps. Check ports, grab banners, speak HTTP and UDP - all against the practice host on your own PC.
""", [
    Ex("13.6a", "write", "Open ports as a string", "Scan `ports` on `host` and print the open ones joined with commas, like `22,80,443`, or `none`.",
       make=lambda r: _net(r, r.randrange(0, 3), 2), given=GIVEN, setup=lambda v: lab(v["services"]),
       solution=f'import socket\n\nfound = []\nfor p in ports:\n    {SOCK}\n        s.settimeout(0.5)\n        if s.connect_ex((host, p)) == 0:\n            found.append(str(p))\nprint(",".join(found) if found else "none")',
       hints=["Collect them as strings so join() works.", '",".join(found)'], v=3),
    Ex("13.6b", "write", "Old SSH?", "`ssh` is an SSH port. Grab its banner and print `outdated` if the OpenSSH major version is below 8 (or it isn't OpenSSH at all), otherwise `current`.",
       make=lambda r: _net_ssh(r, 1, 0), given=lambda v: f'host = "127.0.0.1"\nssh = {v["ssh"]}', setup=lambda v: lab(v["services"]),
       solution=f'import socket\n\n{SOCK}\n    s.settimeout(1)\n    s.connect((host, ssh))\n    banner = s.recv(1024).decode(errors="replace").strip()\nsoftware = banner.split("-", 2)[2].split()[0]\nif software.startswith("OpenSSH_") and int(software[8]) >= 8:\n    print("current")\nelse:\n    print("outdated")',
       hints=['The software part looks like OpenSSH_8.9p1.', 'software[8] is the first digit after "OpenSSH_" - int() it.'], v=3),
    Ex("13.6c", "write", "Telnet finder", "Scan `ports`. Print every open port whose banner contains `login:` (an unencrypted Telnet prompt), or `no telnet`.",
       make=lambda r: _net(r, 4, 1), given=GIVEN, setup=lambda v: lab(v["services"]),
       solution=f'import socket\n\nfound = False\nfor p in ports:\n    {SOCK}\n        s.settimeout(0.5)\n        if s.connect_ex((host, p)) != 0:\n            continue\n        s.settimeout(1)\n        banner = s.recv(1024).decode(errors="replace")\n    if "login:" in banner:\n        print(p)\n        found = True\nif not found:\n    print("no telnet")',
       hints=["Grab each open port's banner.", 'Check "login:" in banner.'], v=3),
    Ex("13.6d", "write", "Every web server header", "Request `/` from port `web` (by hand) and print every header as `<name>: <value>`, sorted by name.",
       make=lambda r: _net(r, 0, 0, http=True), given=lambda v: f'host = "127.0.0.1"\nweb = {v["http"]}', setup=lambda v: lab(v["services"]),
       solution=f'import socket\n\n{SOCK}\n    s.settimeout(2)\n    s.connect((host, web))\n    s.sendall(b"GET / HTTP/1.0\\r\\nHost: lab\\r\\n\\r\\n")\n    data = b""\n    while True:\n        chunk = s.recv(4096)\n        if not chunk:\n            break\n        data += chunk\nhead = data.decode().split("\\r\\n\\r\\n")[0]\nfor line in sorted(head.split("\\r\\n")[1:]):\n    print(line)',
       hints=["Headers are the lines after the status line, up to the blank line.", "Each header line already reads name: value - sort them and print."], v=3),
    Ex("13.6e", "write", "Banner table", "Write `grab(host, port)` that returns the first banner line, or `None` if the port is closed or silent. Then print `<port> <banner or ->` for each port in `ports`.",
       make=lambda r: _net(r, 2, 1, http=True), given=GIVEN, setup=lambda v: lab(v["services"]),
       solution=f'import socket\n\n\ndef grab(host, port):\n    {SOCK}\n        s.settimeout(0.5)\n        if s.connect_ex((host, port)) != 0:\n            return None\n        s.settimeout(1)\n        try:\n            return s.recv(1024).decode(errors="replace").strip().splitlines()[0]\n        except socket.timeout:\n            return None\n\n\nfor p in ports:\n    b = grab(host, p)\n    print(p, b if b else "-")',
       hints=["Two ways to get None: closed (connect_ex) or silent (timeout).", 'print(p, b if b else "-")'], v=3),
    Ex("13.6f", "write", "Echo check", "For each UDP port in `udp`, send the port number as text and check the reply is `ACK <same number>`. Print `<port> ok`, `<port> wrong reply`, or `<port> no answer`.",
       make=lambda r: _unet(r, 2, 1), given=lambda v: f'host = "127.0.0.1"\nudp = {q(v["udp"])}', setup=lambda v: lab(v["services"]),
       solution='import socket\n\nfor p in udp:\n    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:\n        s.settimeout(1)\n        s.sendto(str(p).encode(), (host, p))\n        try:\n            data, addr = s.recvfrom(1024)\n        except OSError:\n            print(p, "no answer")\n            continue\n    if data.decode() == f"ACK {p}":\n        print(p, "ok")\n    else:\n        print(p, "wrong reply")',
       hints=["str(p).encode() sends the number as text.", 'Compare the decoded reply with f"ACK {p}".'], v=3),
], v=3)


# ------------------------------------------------------------------ Unit 13 project
def _p13_make(r):
    return _net(r, 4, 2, http=True)


P13 = Ex("p13", "write", "Project: Lab host recon report", """
Write a small recon tool for the practice host `host`, scanning the ports in `ports`.

For every port, in order, print one line:

```
<port>  <state>  <service>  <detail>
```

- `state`: `open` or `closed` (0.5 s timeout)
- for **closed** ports, print just `<port>  closed`
- `service` and `detail` for open ports:
  - if the port sends a banner within 1 second: `ssh` (starts `SSH-`), `ftp/smtp` (starts `220`), `pop3` (starts `+OK`),
    `telnet` (the banner contains `login:`), otherwise `other` - and the detail is the banner's first line
  - if it sends nothing (a timeout on `recv`), it's probably HTTP: send a `GET /` request on a **new** connection;
    service `http`, detail = the `Server` header's value
- Then a final line: `RISKY: ` followed by the open ports whose service is `telnet` or `ftp/smtp`, joined with commas (or `RISKY: none`).

Write it with functions: e.g. `is_open(host, port)`, `grab(host, port)` (returns the banner or `None` on timeout), `http_server(host, port)`.
""", make=_p13_make, given=GIVEN, setup=lambda v: lab(v["services"]),
       solution='import socket\n\n\ndef is_open(host, port):\n    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:\n        s.settimeout(0.5)\n        return s.connect_ex((host, port)) == 0\n\n\n'
                'def grab(host, port):\n    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:\n        s.settimeout(1)\n        s.connect((host, port))\n        try:\n            return s.recv(1024).decode(errors="replace").strip()\n'
                '        except socket.timeout:\n            return None\n\n\ndef http_server(host, port):\n    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:\n        s.settimeout(2)\n        s.connect((host, port))\n'
                '        s.sendall(b"GET / HTTP/1.0\\r\\nHost: lab\\r\\n\\r\\n")\n        data = b""\n        while True:\n            chunk = s.recv(4096)\n            if not chunk:\n                break\n            data += chunk\n'
                '    for line in data.decode().split("\\r\\n\\r\\n")[0].split("\\r\\n")[1:]:\n        name, value = line.split(": ", 1)\n        if name == "Server":\n            return value\n    return "?"\n\n\n'
                'risky = []\nfor port in ports:\n    if not is_open(host, port):\n        print(f"{port}  closed")\n        continue\n    banner = grab(host, port)\n    if banner is None:\n'
                '        service, detail = "http", http_server(host, port)\n    elif banner.startswith("SSH-"):\n        service, detail = "ssh", banner.splitlines()[0]\n'
                '    elif banner.startswith("220"):\n        service, detail = "ftp/smtp", banner.splitlines()[0]\n    elif banner.startswith("+OK"):\n        service, detail = "pop3", banner.splitlines()[0]\n'
                '    elif "login:" in banner:\n        service, detail = "telnet", banner.splitlines()[0]\n    else:\n        service, detail = "other", banner.splitlines()[0]\n'
                '    if service in ("telnet", "ftp/smtp"):\n        risky.append(str(port))\n    print(f"{port}  open  {service}  {detail}")\nprint("RISKY: " + (",".join(risky) if risky else "none"))',
       steps=["is_open(): the connect_ex check", "grab(): connect, recv with a 1 s timeout, return None on socket.timeout", "http_server(): a GET request on a new connection, return the Server header",
              "Loop over the ports; pick the service with an if/elif chain on the banner", "Collect the risky ports and print the last line"],
       hints=["recv() raises socket.timeout when nothing arrives in time - catch it and return None.", "Check the telnet 'login:' rule AFTER the startswith rules.",
              "The HTTP server waits for your request, so grab() times out on it - that's how you spot it."], project=True)

QUIZ13 = [
    Ex("13.q1", "mcq", "Read the scanner", "What does this code report for a port where nothing is listening and the host sends back a reset?\n\n```python\nimport socket\ns = socket.socket()\ns.settimeout(0.5)\nr = s.connect_ex((\"127.0.0.1\", port))\ns.close()\nprint(port, \"open\" if r == 0 else \"closed\")\n```",
       options=["The port number and closed", "The port number and open", "Nothing - connect_ex raises an exception for a refused port", "A timeout error after half a second"],
       answer=0, why="connect_ex returns an error number instead of raising: 0 means the connection was accepted. A reset (connection refused) gives a non-zero number straight away, so the code prints closed."),
    Ex("13.q2", "mcq", "Bytes and text", "A banner grab prints `b'SSH-2.0-OpenSSH_8.9\\r\\n'`. Which change prints just `SSH-2.0-OpenSSH_8.9`?",
       options=["print(data.decode().strip())", "print(str(data).strip())", "print(data.strip().upper)", "print(data.encode().strip())"],
       answer=0, why="recv() gives bytes. .decode() turns them into text, and .strip() removes the \\r\\n at the end. str(data) keeps the b'...' wrapper, .upper without () is the method itself rather than its result, and bytes have no .encode() - they're already encoded."),
    Ex("13.q3", "mcq", "Raw HTTP", "Why does this request end with two `\\r\\n` pairs?\n\n```python\ns.sendall(b\"GET / HTTP/1.1\\r\\nHost: 127.0.0.1\\r\\n\\r\\n\")\n```",
       options=["The empty line marks the end of the headers, so the server knows the request is complete", "HTTP needs every header line sent twice in case one of the copies is lost on the way", "It asks the server to close the connection as soon as it has sent the whole page", "It tells the server the request carries no body, by repeating the end of the Host header"],
       answer=0, why="An HTTP request is a request line, then headers, then one empty line. Without that empty line the server keeps waiting for more headers."),
]

UNIT = Unit(13, "Sockets", "Talk to network services directly: port checks, a connect scanner, banner grabbing and raw HTTP - on a practice network on your own PC.",
            [L1, L2, L3, L4, L5, L6], P13, quiz=QUIZ13)
