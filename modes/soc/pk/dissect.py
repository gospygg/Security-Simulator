"""Decode frames the way Wireshark does: the same protocol names, the same field names (ip.src, tcp.flags.syn, dns.qry.name,
http.request.uri ...), a details tree with byte ranges for the hex pane, and Wireshark-style Info and Protocol columns.

Covers: Ethernet II, ARP, IPv4, ICMP, TCP (streams, relative seq/ack, HTTP reassembly), UDP, DNS, LLMNR, DHCP, NTP,
HTTP/1.x, TLS, SSH, FTP + FTP-DATA, SMTP + IMF, Telnet. Anything else is shown as Data.
"""
import base64
import re
import struct
from urllib.parse import unquote_plus

TCP_APPS = {80: "http", 8080: "http", 8000: "http", 443: "tls", 8443: "tls", 22: "ssh", 21: "ftp", 25: "smtp", 587: "smtp",
            23: "telnet", 53: "dns", 445: "smb2"}
UDP_APPS = {53: "dns", 5355: "llmnr", 67: "dhcp", 68: "dhcp", 123: "ntp"}
SERVICES = {20: "ftp-data", 21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "domain", 67: "bootps", 68: "bootpc", 80: "http",
            110: "pop3", 123: "ntp", 135: "epmap", 139: "netbios-ssn", 143: "imap", 389: "ldap", 443: "https", 445: "microsoft-ds",
            587: "submission", 993: "imaps", 1433: "ms-sql-s", 3306: "mysql", 3389: "ms-wbt-server", 5355: "llmnr", 5900: "vnc",
            8080: "http-alt", 8443: "pcsync-https"}
METHODS = (b"GET ", b"POST ", b"PUT ", b"HEAD ", b"DELETE ", b"OPTIONS ", b"PATCH ")
QTYPE_NAMES = {1: "A", 2: "NS", 5: "CNAME", 6: "SOA", 12: "PTR", 15: "MX", 16: "TXT", 28: "AAAA", 33: "SRV", 255: "ANY"}
RCODES = {0: "No error", 1: "Format error", 2: "Server failure", 3: "No such name", 5: "Refused"}
DHCP_TYPES = {1: "Discover", 2: "Offer", 3: "Request", 4: "Decline", 5: "ACK", 6: "NAK", 7: "Release", 8: "Inform"}
ICMP_TYPES = {0: "Echo (ping) reply", 3: "Destination unreachable", 5: "Redirect", 8: "Echo (ping) request", 11: "Time-to-live exceeded"}
SSH_MSGS = {20: "Key Exchange Init", 21: "New Keys", 30: "Elliptic Curve Diffie-Hellman Key Exchange Init",
            31: "Elliptic Curve Diffie-Hellman Key Exchange Reply"}
TLS_HS = {1: "Client Hello", 2: "Server Hello", 4: "New Session Ticket", 8: "Encrypted Extensions", 11: "Certificate",
          12: "Server Key Exchange", 14: "Server Hello Done", 16: "Client Key Exchange", 20: "Finished"}
TLS_CT = {20: "Change Cipher Spec", 21: "Alert", 22: "Handshake", 23: "Application Data"}
TLS_VER = {0x0301: "TLS 1.0", 0x0302: "TLS 1.1", 0x0303: "TLS 1.2", 0x0304: "TLS 1.3"}


def mac_s(b):
    return ":".join(f"{x:02x}" for x in b)


def ip_s(b):
    return ".".join(str(x) for x in b)


def port_s(p):
    return f"{p}"


class Node:
    __slots__ = ("t", "s", "n", "kids", "f")

    def __init__(self, text, start=None, length=None, field=None):
        self.t, self.s, self.n, self.kids, self.f = text, start, length, [], field

    def add(self, text, start=None, length=None, field=None):
        k = Node(text, start, length, field)
        self.kids.append(k)
        return k

    def js(self):
        d = {"t": self.t}
        if self.s is not None:
            d["s"], d["n"] = self.s, self.n
        if self.f:
            d["f"] = self.f
        if self.kids:
            d["k"] = [k.js() for k in self.kids]
        return d


class Pkt:
    """One decoded frame."""
    __slots__ = ("no", "ts", "data", "fields", "tree", "proto", "info", "src", "dst", "color", "app", "payload", "dir", "stream", "objects")

    def __init__(self, no, ts, data):
        self.no, self.ts, self.data = no, ts, data
        self.fields = {}
        self.tree = []
        self.proto, self.info, self.src, self.dst, self.color = "Ethernet", "", "", "", "eth"
        self.app = None
        self.payload = b""
        self.dir = 0
        self.stream = None
        self.objects = None

    def f(self, name, value):
        self.fields.setdefault(name, []).append(value)

    def has(self, name):
        return name in self.fields

    def get(self, name, default=None):
        v = self.fields.get(name)
        return v[0] if v else default


class Dissector:
    """Decodes a whole capture in order (TCP state, streams and reassembly need the packets in sequence)."""

    def __init__(self, decode_as=None):
        self.tcp_streams = {}       # key -> state
        self.udp_streams = {}
        self.ftp_data_ports = {}    # (ip, port) -> description
        self.decode_as = dict(decode_as or {})   # {"tcp:4444": "http"}
        self.t0 = None
        self.prev = None
        self.icmp_req = {}

    # ------------------------------------------------------------------ top level
    def run(self, frames):
        out = []
        for i, (ts, data) in enumerate(frames, 1):
            p = Pkt(i, ts, data)
            try:
                self.frame(p)
            except (struct.error, IndexError, ValueError) as e:     # never let one odd frame break the capture
                p.proto, p.info = p.proto or "Data", f"[Malformed Packet] {e.__class__.__name__}"
                p.f("_ws.malformed", True)
            out.append(p)
        for req in self.icmp_req.values():
            req.info += " (no response found!)"
            req.f("icmp.no_resp", True)
        return out

    def frame(self, p):
        d = p.data
        if self.t0 is None:
            self.t0 = p.ts
        rel = p.ts - self.t0
        delta = p.ts - self.prev if self.prev is not None else 0.0
        self.prev = p.ts
        fr = Node(f"Frame {p.no}: {len(d)} bytes on wire ({len(d) * 8} bits), {len(d)} bytes captured ({len(d) * 8} bits)", 0, len(d))
        fr.add(f"Frame Number: {p.no}", field="frame.number")
        fr.add(f"Frame Length: {len(d)} bytes ({len(d) * 8} bits)", field="frame.len")
        fr.add(f"Time delta from previous displayed frame: {delta:.6f} seconds", field="frame.time_delta")
        fr.add(f"Time since reference or first frame: {rel:.6f} seconds", field="frame.time_relative")
        p.tree.append(fr)
        p.f("frame", True)
        p.f("frame.number", p.no)
        p.f("frame.len", len(d))
        p.f("frame.time_relative", round(rel, 6))
        p.f("frame.time_delta", round(delta, 6))
        p.f("frame.time_epoch", p.ts)
        self.eth(p, d)
        protos = [k for k in ("eth", "arp", "ip", "icmp", "tcp", "udp", "dns", "llmnr", "dhcp", "ntp", "http", "tls", "ssh", "ftp", "ftp-data",
                              "smtp", "imf", "telnet", "data", "smb2") if k in p.fields]
        p.f("frame.protocols", ":".join(protos))
        fr.add(f"[Protocols in frame: {':'.join(protos)}]", field="frame.protocols")

    def eth(self, p, d):
        dst, src, et = d[0:6], d[6:12], struct.unpack("!H", d[12:14])[0]
        n = Node(f"Ethernet II, Src: {mac_s(src)}, Dst: {mac_s(dst)}", 0, 14)
        n.add(f"Destination: {mac_s(dst)}", 0, 6, "eth.dst")
        n.add(f"Source: {mac_s(src)}", 6, 6, "eth.src")
        n.add(f"Type: {'IPv4' if et == 0x0800 else 'ARP' if et == 0x0806 else hex(et)} (0x{et:04x})", 12, 2, "eth.type")
        p.tree.append(n)
        p.f("eth", True)
        p.f("eth.dst", mac_s(dst))
        p.f("eth.src", mac_s(src))
        p.f("eth.addr", mac_s(src))
        p.f("eth.addr", mac_s(dst))
        p.f("eth.type", et)
        if dst == b"\xff" * 6:
            p.f("eth.dst.ig", True)
        p.src, p.dst = mac_s(src), mac_s(dst)
        if et == 0x0806:
            self.arp(p, d, 14)
        elif et == 0x0800:
            self.ip(p, d, 14)

    def arp(self, p, d, o):
        op = struct.unpack("!H", d[o + 6:o + 8])[0]
        smac, sip, tmac, tip = d[o + 8:o + 14], d[o + 14:o + 18], d[o + 18:o + 24], d[o + 24:o + 28]
        n = Node(f"Address Resolution Protocol ({'request' if op == 1 else 'reply'})", o, 28)
        n.add(f"Opcode: {'request' if op == 1 else 'reply'} ({op})", o + 6, 2, "arp.opcode")
        n.add(f"Sender MAC address: {mac_s(smac)}", o + 8, 6, "arp.src.hw_mac")
        n.add(f"Sender IP address: {ip_s(sip)}", o + 14, 4, "arp.src.proto_ipv4")
        n.add(f"Target MAC address: {mac_s(tmac)}", o + 18, 6, "arp.dst.hw_mac")
        n.add(f"Target IP address: {ip_s(tip)}", o + 24, 4, "arp.dst.proto_ipv4")
        p.tree.append(n)
        p.f("arp", True)
        p.f("arp.opcode", op)
        p.f("arp.src.hw_mac", mac_s(smac))
        p.f("arp.src.proto_ipv4", ip_s(sip))
        p.f("arp.dst.hw_mac", mac_s(tmac))
        p.f("arp.dst.proto_ipv4", ip_s(tip))
        p.proto, p.color = "ARP", "arp"
        if op == 1:
            p.info = f"Who has {ip_s(tip)}? Tell {ip_s(sip)}"
            if sip == tip:
                p.info = f"Gratuitous ARP for {ip_s(sip)} (Request)"
        else:
            p.info = f"{ip_s(sip)} is at {mac_s(smac)}"

    def ip(self, p, d, o):
        ihl = (d[o] & 0x0F) * 4
        tot, ident, fl, ttl, proto = struct.unpack("!HHHBB", d[o + 2:o + 10])
        src, dst = ip_s(d[o + 12:o + 16]), ip_s(d[o + 16:o + 20])
        n = Node(f"Internet Protocol Version 4, Src: {src}, Dst: {dst}", o, ihl)
        n.add(f"Total Length: {tot}", o + 2, 2, "ip.len")
        n.add(f"Identification: 0x{ident:04x} ({ident})", o + 4, 2, "ip.id")
        n.add(f"Flags: 0x{fl >> 13:x}{', Don’t fragment' if fl & 0x4000 else ''}", o + 6, 2, "ip.flags.df")
        n.add(f"Time to Live: {ttl}", o + 8, 1, "ip.ttl")
        pn = {1: "ICMP", 6: "TCP", 17: "UDP"}.get(proto, str(proto))
        n.add(f"Protocol: {pn} ({proto})", o + 9, 1, "ip.proto")
        n.add(f"Source Address: {src}", o + 12, 4, "ip.src")
        n.add(f"Destination Address: {dst}", o + 16, 4, "ip.dst")
        p.tree.append(n)
        p.f("ip", True)
        for k, v in (("ip.version", 4), ("ip.hdr_len", ihl), ("ip.len", tot), ("ip.id", ident), ("ip.flags.df", bool(fl & 0x4000)),
                     ("ip.ttl", ttl), ("ip.proto", proto), ("ip.src", src), ("ip.dst", dst), ("ip.addr", src), ("ip.addr", dst)):
            p.f(k, v)
        p.src, p.dst, p.proto = src, dst, "IPv4"
        body = d[o + ihl:o + tot]
        bo = o + ihl
        if proto == 1:
            self.icmp(p, body, bo)
        elif proto == 6:
            self.tcp(p, body, bo, src, dst)
        elif proto == 17:
            self.udp(p, body, bo, src, dst)

    def icmp(self, p, b, o):
        typ, code, _c, ident, seq = struct.unpack("!BBHHH", b[:8])
        name = ICMP_TYPES.get(typ, f"Type {typ}")
        n = Node("Internet Control Message Protocol", o, len(b))
        n.add(f"Type: {typ} ({name})", o, 1, "icmp.type")
        n.add(f"Code: {code}", o + 1, 1, "icmp.code")
        p.f("icmp", True)
        p.f("icmp.type", typ)
        p.f("icmp.code", code)
        if typ in (0, 8):
            n.add(f"Identifier (BE): {ident} (0x{ident:04x})", o + 4, 2, "icmp.ident")
            n.add(f"Sequence Number (BE): {seq} (0x{seq:04x})", o + 6, 2, "icmp.seq")
            p.f("icmp.ident", ident)
            p.f("icmp.seq", seq)
            if len(b) > 8:
                n.add(f"Data ({len(b) - 8} bytes)", o + 8, len(b) - 8, "data.data")
                p.f("data", True)
                p.f("data.data", b[8:])
                p.f("data.len", len(b) - 8)
            p.payload = b[8:]
            p.info = f"{name}  id=0x{ident:04x}, seq={seq}/{((seq & 0xFF) << 8) | (seq >> 8)}, ttl={p.get('ip.ttl')}"
            src, dst = p.get("ip.src"), p.get("ip.dst")
            if typ == 8:
                self.icmp_req[(src, dst, ident, seq)] = p
            else:
                req = self.icmp_req.pop((dst, src, ident, seq), None)
                if req:
                    p.info += f" (request in {req.no})"
                    p.f("icmp.resp_to", req.no)
                    req.info += f" (reply in {p.no})"
                    req.f("icmp.resp_in", p.no)
                else:
                    p.info += " (no request found!)"
        else:
            p.info = name
        p.tree.append(n)
        p.proto, p.color = "ICMP", "icmp"

    # ------------------------------------------------------------------ TCP
    def tcp(self, p, b, o, src, dst):
        sp, dp, seq, ack, off, fl, win = struct.unpack("!HHIIBBH", b[:16])
        hl = (off >> 4) * 4
        payload = b[hl:]
        key = (src, sp, dst, dp) if (src, sp) < (dst, dp) else (dst, dp, src, sp)
        st = self.tcp_streams.get(key)
        if st is None or (fl & 0x02 and not fl & 0x10 and st.get("closed")):
            st = {"id": len(self.tcp_streams) if st is None else st["id"], "isn": {}, "buf": {}, "app": None, "client": (src, sp),
                  "closed": False, "seen": 0, "ftp": None, "smtp_data": {}, "pending": {}, "wait": {}}
            if key in self.tcp_streams and fl & 0x02:
                st["id"] = max(s["id"] for s in self.tcp_streams.values()) + 1
            self.tcp_streams[key] = st
        direction = (src, sp)
        if direction not in st["isn"]:
            st["isn"][direction] = (seq - 1) if not fl & 0x02 else seq
        other = (dst, dp)
        rseq = (seq - st["isn"][direction]) & 0xFFFFFFFF
        rack = ((ack - st["isn"][other]) & 0xFFFFFFFF) if (fl & 0x10 and other in st["isn"]) else (ack if fl & 0x10 else 0)
        if fl & 0x05:
            st["closed"] = True
        if fl & 0x02:
            ws = [o2 for o2 in self._tcp_opts(b[20:hl]) if o2.startswith("WS=")]
            st.setdefault("ws", {})[direction] = int(ws[0][3:]) if ws else None
        wsd = st.get("ws", {})
        scale = wsd.get(direction) if (len(wsd) == 2 and all(v for v in wsd.values()) and not fl & 0x02) else 1
        cwin = win * (scale or 1)
        flags = [n for bit, n in ((0x01, "FIN"), (0x02, "SYN"), (0x04, "RST"), (0x08, "PSH"), (0x10, "ACK"), (0x20, "URG")) if fl & bit]
        order = {"SYN": 0, "FIN": 1, "RST": 1, "PSH": 2, "ACK": 3, "URG": 4}
        flags.sort(key=lambda x: order[x])
        fstr = ", ".join(flags)
        n = Node(f"Transmission Control Protocol, Src Port: {sp}, Dst Port: {dp}, Seq: {rseq}, Ack: {rack}, Len: {len(payload)}", o, hl)
        n.add(f"Source Port: {sp}", o, 2, "tcp.srcport")
        n.add(f"Destination Port: {dp}", o + 2, 2, "tcp.dstport")
        n.add(f"[Stream index: {st['id']}]", field="tcp.stream")
        n.add(f"[TCP Segment Len: {len(payload)}]", field="tcp.len")
        n.add(f"Sequence Number: {rseq}    (relative sequence number)", o + 4, 4, "tcp.seq")
        n.add(f"Sequence Number (raw): {seq}", o + 4, 4, "tcp.seq_raw")
        n.add(f"Acknowledgment Number: {rack}    (relative ack number)", o + 8, 4, "tcp.ack")
        fn = n.add(f"Flags: 0x{fl:03x} ({fstr})", o + 13, 1, "tcp.flags")
        for bit, nm, f in ((0x20, "Urgent", "urg"), (0x10, "Acknowledgment", "ack"), (0x08, "Push", "push"), (0x04, "Reset", "reset"),
                           (0x02, "Syn", "syn"), (0x01, "Fin", "fin")):
            fn.add(f"{'.' * 0}{nm}: {'Set' if fl & bit else 'Not set'}", o + 13, 1, f"tcp.flags.{f}")
        n.add(f"Window: {win}", o + 14, 2, "tcp.window_size_value")
        n.add(f"[Calculated window size: {cwin}]", field="tcp.window_size")
        opts = self._tcp_opts(b[20:hl])
        if opts:
            n.add(f"Options: ({hl - 20} bytes), {', '.join(opts)}", o + 20, hl - 20)
        p.tree.append(n)
        p.f("tcp", True)
        for k, v in (("tcp.srcport", sp), ("tcp.dstport", dp), ("tcp.port", sp), ("tcp.port", dp), ("tcp.stream", st["id"]),
                     ("tcp.len", len(payload)), ("tcp.seq", rseq), ("tcp.seq_raw", seq), ("tcp.ack", rack), ("tcp.ack_raw", ack),
                     ("tcp.flags", fl), ("tcp.flags.fin", bool(fl & 1)), ("tcp.flags.syn", bool(fl & 2)), ("tcp.flags.reset", bool(fl & 4)),
                     ("tcp.flags.push", bool(fl & 8)), ("tcp.flags.ack", bool(fl & 16)), ("tcp.flags.urg", bool(fl & 32)),
                     ("tcp.window_size_value", win), ("tcp.window_size", cwin), ("tcp.hdr_len", hl)):
            p.f(k, v)
        if payload:
            p.f("tcp.payload", payload)
        p.stream = ("tcp", st["id"])
        p.dir = 0 if direction == st["client"] else 1
        p.payload = payload
        p.proto, p.color = "TCP", "tcp"
        if fl & 0x04:
            p.color = "rst"
        elif fl & 0x03:
            p.color = "synfin"
        extra = (" " + " ".join(opts)) if fl & 0x02 else ""
        p.info = f"{sp} → {dp} [{fstr}] Seq={rseq}" + (f" Ack={rack}" if fl & 0x10 else "") + f" Win={cwin} Len={len(payload)}" + extra
        if payload:
            self.tcp_app(p, st, payload, o + hl, src, sp, dst, dp)

    @staticmethod
    def _tcp_opts(b):
        out, i = [], 0
        while i < len(b):
            k = b[i]
            if k == 0:
                break
            if k == 1:
                i += 1
                continue
            ln = b[i + 1] if i + 1 < len(b) else 2
            if k == 2:
                out.append(f"MSS={struct.unpack('!H', b[i + 2:i + 4])[0]}")
            elif k == 3:
                out.append(f"WS={2 ** b[i + 2]}")
            elif k == 4:
                out.append("SACK_PERM")
            i += max(ln, 2)
        return out

    def _app_for(self, st, sp, dp, src, dst):
        for port in (dp, sp):
            da = self.decode_as.get(f"tcp:{port}")
            if da:
                return da
        if (dst, dp) in self.ftp_data_ports or (src, sp) in self.ftp_data_ports:
            return "ftp-data"
        for port in (dp, sp) if dp < sp else (sp, dp):
            if port in TCP_APPS:
                return TCP_APPS[port]
        return None

    def tcp_app(self, p, st, payload, o, src, sp, dst, dp):
        app = st["app"] or self._app_for(st, sp, dp, src, dst)
        if not app:                                 # Wireshark's heuristics find HTTP and TLS on any port
            if payload.startswith(METHODS) or payload.startswith(b"HTTP/1."):
                app = "http"
            elif len(payload) > 5 and payload[0] == 0x16 and payload[1] == 3 and payload[2] <= 4 and len(payload) > 5 and payload[5] in (1, 2):
                app = "tls"
        st["app"] = app
        p.app = app
        fn = {"http": self.http, "tls": self.tls, "ssh": self.ssh, "ftp": self.ftp, "ftp-data": self.ftp_data, "smtp": self.smtp,
              "telnet": self.telnet, "dns": self.dns_tcp, "smb2": self.smb}.get(app)
        if fn:
            fn(p, st, payload, o, src, sp, dst, dp)
        else:
            self.data(p, payload, o)

    def data(self, p, payload, o):
        n = Node(f"Data ({len(payload)} bytes)", o, len(payload))
        n.add(f"Data: {payload[:24].hex()}{'…' if len(payload) > 24 else ''}", o, len(payload), "data.data")
        n.add(f"[Length: {len(payload)}]", field="data.len")
        p.tree.append(n)
        p.f("data", True)
        p.f("data.data", payload)
        p.f("data.len", len(payload))

    def smb(self, p, st, payload, o, *a):
        p.proto = "SMB2"
        p.info = "SMB2 traffic"
        p.f("smb2", True)
        self.data(p, payload, o)

    # ---- HTTP (with reassembly across segments)
    def http(self, p, st, payload, o, src, sp, dst, dp):
        key = p.dir
        buf = st["buf"].get(key, b"") + payload
        segs = st["pending"].get(key, []) + [p.no]
        if not buf.startswith(METHODS) and not buf.startswith(b"HTTP/1."):
            st["buf"][key] = b""
            st["pending"][key] = []
            p.proto, p.color = "HTTP", "http"
            p.info = "Continuation"
            p.f("http", True)
            self.data(p, payload, o)
            return
        he = buf.find(b"\r\n\r\n")
        need = None
        if he >= 0:
            m = re.search(rb"\r\nContent-Length:\s*(\d+)", buf[:he + 2], re.I)
            need = he + 4 + (int(m.group(1)) if m else 0)
        if need is None or len(buf) < need:
            st["buf"][key] = buf
            st["pending"][key] = segs
            p.info += " [TCP segment of a reassembled PDU]"
            p.f("_ws.segment", True)
            return
        msg, rest = buf[:need], buf[need:]
        st["buf"][key] = b""
        st["pending"][key] = []
        self._http_msg(p, st, msg, o if len(segs) == 1 else None, segs)
        if rest and (rest.startswith(METHODS) or rest.startswith(b"HTTP/1.")):
            st["buf"][key] = rest

    def _http_msg(self, p, st, msg, o, segs):
        he = msg.find(b"\r\n\r\n")
        head = msg[:he].decode("latin-1")
        body = msg[he + 4:]
        lines = head.split("\r\n")
        first = lines[0]
        hdrs = {}
        for ln in lines[1:]:
            if ":" in ln:
                k, v = ln.split(":", 1)
                hdrs[k.strip().lower()] = v.strip()
        title = "Hypertext Transfer Protocol"
        if len(segs) > 1:
            p.tree.append(Node(f"[{len(segs)} Reassembled TCP Segments ({len(msg)} bytes): {' '.join('#' + str(s) for s in segs[:12])}"
                               f"{' …' if len(segs) > 12 else ''}]"))
        n = Node(title, o, len(msg) if o is not None else None)
        pos = 0 if o is not None else None

        def at(s):
            return (o + s) if o is not None else None
        p.f("http", True)
        p.proto, p.color = "HTTP", "http"
        if first.startswith("HTTP/"):
            parts = first.split(" ", 2)
            code = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
            phrase = parts[2] if len(parts) > 2 else ""
            n.add(first + "\\r\\n", at(0), len(first) + 2, "http.response.line")
            n.add(f"Status Code: {code}", at(9), 3, "http.response.code")
            p.f("http.response", True)
            p.f("http.response.code", code)
            p.f("http.response.phrase", phrase)
            ct = hdrs.get("content-type", "")
            p.info = f"{first} " + (f" ({ct.split(';')[0]})" if ct else "")
            req = st.get("last_req")
            if req:
                p.f("http.request_in", req[0])
                p.f("http.response_for.uri", req[1])
                n.add(f"[Request URI: {req[1]}]", field="http.response_for.uri")
                if code == 200 and body:
                    name = req[1].split("?")[0].rstrip("/").split("/")[-1] or "index.html"
                    p.objects = {"kind": "http", "host": req[2], "name": name, "ctype": ct.split(";")[0], "size": len(body), "body": body,
                                 "uri": req[1]}
        else:
            method, uri, ver = (first.split(" ") + ["", "", ""])[:3]
            n.add(first + "\\r\\n", at(0), len(first) + 2, "http.request.line")
            n.add(f"Request Method: {method}", at(0), len(method), "http.request.method")
            n.add(f"Request URI: {uri}", at(len(method) + 1), len(uri), "http.request.uri")
            n.add(f"Request Version: {ver}", None, None, "http.request.version")
            p.f("http.request", True)
            p.f("http.request.method", method)
            p.f("http.request.uri", uri)
            p.f("http.request.version", ver)
            host = hdrs.get("host", "")
            p.f("http.request.full_uri", f"http://{host}{uri}")
            p.info = first
            st["last_req"] = (p.no, uri, host)
            if "?" in uri:
                q = uri.split("?", 1)[1]
                p.f("http.request.uri.query", q)
                for kv in q.split("&"):
                    p.f("http.request.uri.query.parameter", kv)
        off = len(first) + 2
        hmap = {"host": "http.host", "user-agent": "http.user_agent", "content-type": "http.content_type", "content-length": "http.content_length_header",
                "server": "http.server", "cookie": "http.cookie", "set-cookie": "http.set_cookie", "authorization": "http.authorization",
                "referer": "http.referer", "location": "http.location", "accept": "http.accept", "connection": "http.connection"}
        for ln in lines[1:]:
            k = ln.split(":", 1)[0].strip().lower()
            fld = hmap.get(k)
            node = n.add(ln + "\\r\\n", at(off), len(ln) + 2, fld)
            if fld:
                v = ln.split(":", 1)[1].strip()
                p.f(fld, v)
                if fld == "http.content_length_header":
                    p.f("http.content_length", int(v) if v.isdigit() else 0)
                if fld == "http.authorization" and v.lower().startswith("basic "):
                    try:
                        cred = base64.b64decode(v.split(" ", 1)[1]).decode("latin-1")
                        node.add(f"Credentials: {cred}", field="http.authbasic")
                        p.f("http.authbasic", cred)
                    except (ValueError, UnicodeDecodeError):
                        pass
            off += len(ln) + 2
        n.add("\\r\\n", at(off), 2)
        if body:
            ct = hdrs.get("content-type", "")
            label = "Line-based text data" if ct.startswith("text") or "x-www-form-urlencoded" in ct or "json" in ct else "Media Type"
            bn = n.add(f"File Data: {len(body)} bytes", at(he + 4), len(body), "http.file_data")
            p.f("http.file_data", body)
            if "x-www-form-urlencoded" in ct:
                fn = bn.add("HTML Form URL Encoded: application/x-www-form-urlencoded")
                for kv in body.decode("latin-1").split("&"):
                    k, _, v = kv.partition("=")
                    k, v = unquote_plus(k), unquote_plus(v)
                    fn.add(f'Form item: "{k}" = "{v}"', field="urlencoded-form.value")
                    p.f("urlencoded-form.key", k)
                    p.f("urlencoded-form.value", v)
            elif label == "Line-based text data":
                nlines = body.count(b"\n") + 1
                bn.add(f"{label}: {ct.split(';')[0]} ({nlines} lines)")
            else:
                bn.add(f"Media type: {ct.split(';')[0]} ({len(body)} bytes)")
                p.f("data", True)
                p.f("data.data", body)
                p.f("data.len", len(body))
        p.tree.append(n)

    # ---- TLS
    def tls(self, p, st, payload, o, src, sp, dst, dp):
        i = 0
        names = []
        p.f("tls", True)
        p.proto, p.color = "TLSv1.3" if st.get("tls13") else "TLSv1.2", "tls"
        while i + 5 <= len(payload):
            ct, ver, ln = payload[i], struct.unpack("!H", payload[i + 1:i + 3])[0], struct.unpack("!H", payload[i + 3:i + 5])[0]
            if ct not in TLS_CT:
                break
            rec = payload[i + 5:i + 5 + ln]
            vn = TLS_VER.get(ver, hex(ver))
            proto_ver = "TLSv1.3" if st.get("tls13") else vn.replace(" ", "v").replace("v1.0", "v1")
            if not st.get("tls13"):
                p.proto = proto_ver
            n = Node(f"Transport Layer Security", o + i, 5 + ln)
            rn = n.add(f"{proto_ver} Record Layer: {TLS_CT[ct]} Protocol", o + i, 5 + ln)
            ctf = "tls.record.opaque_type" if (st.get("tls13") and ct == 23) else "tls.record.content_type"
            rn.add(f"{'Opaque Type' if ctf.endswith('opaque_type') else 'Content Type'}: {TLS_CT[ct]} ({ct})", o + i, 1, ctf)
            rn.add(f"Version: {vn} (0x{ver:04x})", o + i + 1, 2, "tls.record.version")
            rn.add(f"Length: {ln}", o + i + 3, 2, "tls.record.length")
            p.f(ctf, ct)
            p.f("tls.record.version", ver)
            if ct == 22 and rec:
                ht = rec[0]
                hname = TLS_HS.get(ht, f"Handshake {ht}")
                names.append(hname)
                hn = rn.add(f"Handshake Protocol: {hname}", o + i + 5, len(rec))
                hn.add(f"Handshake Type: {hname} ({ht})", o + i + 5, 1, "tls.handshake.type")
                p.f("tls.handshake", True)
                p.f("tls.handshake.type", ht)
                if ht in (1, 2):
                    hv = struct.unpack("!H", rec[4:6])[0]
                    hn.add(f"Version: {TLS_VER.get(hv, hex(hv))} (0x{hv:04x})", o + i + 9, 2, "tls.handshake.version")
                    p.f("tls.handshake.version", hv)
                    self._tls_hello(p, hn, rec, o + i + 5, ht, st)
            elif ct == 23:
                names.append("Application Data")
                rn.add(f"Encrypted Application Data: {rec[:12].hex()}…", o + i + 5, len(rec), "tls.app_data")
                p.f("tls.app_data", True)
            elif ct == 20:
                names.append("Change Cipher Spec")
            else:
                names.append(TLS_CT[ct])
            p.tree.append(n)
            i += 5 + ln
        if st.get("tls13") and p.proto != "TLSv1.3":
            p.proto = "TLSv1.3"
        seen = []
        for x in names:
            if not seen or seen[-1] != x or x != "Application Data":
                seen.append(x)
        p.info = ", ".join(seen) if seen else "Continuation Data"
        sni = p.get("tls.handshake.extensions_server_name")
        if sni:
            p.info = f"Client Hello (SNI={sni})"

    def _tls_hello(self, p, hn, rec, o, ht, st):
        j = 4 + 2 + 32
        sid_len = rec[j]
        j += 1 + sid_len
        if ht == 1:
            cs_len = struct.unpack("!H", rec[j:j + 2])[0]
            hn.add(f"Cipher Suites ({cs_len // 2} suites)", o + j, 2 + cs_len)
            p.f("tls.handshake.cipher_suites_length", cs_len)
            j += 2 + cs_len
            j += 1 + rec[j]
        else:
            cs = struct.unpack("!H", rec[j:j + 2])[0]
            hn.add(f"Cipher Suite: 0x{cs:04x}", o + j, 2, "tls.handshake.ciphersuite")
            p.f("tls.handshake.ciphersuite", cs)
            j += 3
        if j + 2 > len(rec):
            return
        ext_len = struct.unpack("!H", rec[j:j + 2])[0]
        j += 2
        end = j + ext_len
        while j + 4 <= end:
            et, el = struct.unpack("!HH", rec[j:j + 4])
            ed = rec[j + 4:j + 4 + el]
            if et == 0 and len(ed) > 5:
                nl = struct.unpack("!H", ed[3:5])[0]
                name = ed[5:5 + nl].decode("latin-1")
                en = hn.add(f"Extension: server_name (len={el}) name={name}", o + j, 4 + el)
                en.add(f"Server Name: {name}", o + j + 9, nl, "tls.handshake.extensions_server_name")
                p.f("tls.handshake.extensions_server_name", name)
            elif et == 43:
                if ht == 2 and len(ed) >= 2 and struct.unpack("!H", ed[:2])[0] == 0x0304:
                    st["tls13"] = True
                    p.proto = "TLSv1.3"
                hn.add(f"Extension: supported_versions (len={el})", o + j, 4 + el)
            elif et == 16:
                hn.add(f"Extension: application_layer_protocol_negotiation (len={el})", o + j, 4 + el)
            else:
                hn.add(f"Extension: {({10: 'supported_groups', 11: 'ec_point_formats', 13: 'signature_algorithms', 23: 'extended_master_secret', 35: 'session_ticket', 45: 'psk_key_exchange_modes', 51: 'key_share', 0xff01: 'renegotiation_info'}).get(et, 'Unknown type ' + str(et))} (len={el})",
                       o + j, 4 + el)
            p.f("tls.handshake.extension.type", et)
            j += 4 + el

    # ---- SSH
    def ssh(self, p, st, payload, o, src, sp, dst, dp):
        p.f("ssh", True)
        p.proto, p.color = "SSHv2", "ssh"
        side = "Client" if p.dir == 0 else "Server"
        n = Node("SSH Protocol", o, len(payload))
        if payload.startswith(b"SSH-"):
            banner = payload.split(b"\r\n")[0].decode("latin-1")
            n.add(f"Protocol: {banner}", o, len(banner), "ssh.protocol")
            p.f("ssh.protocol", banner)
            p.info = f"{side}: Protocol ({banner})"
            if not st.get("ssh_banner"):
                p.proto = "SSH"
            st["ssh_banner"] = True
            p.tree.append(n)
            return
        if st.get("ssh_enc_" + side):
            n.add(f"Encrypted packet (len={len(payload)})", o, len(payload), "ssh.encrypted_packet")
            p.f("ssh.encrypted_packet", payload)
            p.info = f"{side}: Encrypted packet (len={len(payload)})"
            p.tree.append(n)
            return
        i, msgs = 0, []
        while i + 6 <= len(payload):
            plen = struct.unpack("!I", payload[i:i + 4])[0]
            if plen > 35000 or plen < 2:
                break
            code = payload[i + 5]
            msgs.append(SSH_MSGS.get(code, f"Message Code {code}"))
            n.add(f"Message Code: {SSH_MSGS.get(code, '')} ({code})", o + i + 5, 1, "ssh.message_code")
            p.f("ssh.message_code", code)
            if code == 21:
                st["ssh_enc_" + side] = True
            i += 4 + plen
        p.tree.append(n)
        p.info = f"{side}: {', '.join(msgs)}" if msgs else f"{side}: Encrypted packet (len={len(payload)})"

    # ---- FTP
    def ftp(self, p, st, payload, o, src, sp, dst, dp):
        p.f("ftp", True)
        p.proto, p.color = "FTP", "ftp"
        n = Node("File Transfer Protocol (FTP)", o, len(payload))
        infos = []
        pos = 0
        for line in payload.split(b"\r\n"):
            if not line:
                pos += 2
                continue
            s = line.decode("latin-1")
            ln = n.add(s + "\\r\\n", o + pos, len(line) + 2)
            if p.dir == 0:
                cmd, _, arg = s.partition(" ")
                ln.add(f"Request command: {cmd}", o + pos, len(cmd), "ftp.request.command")
                p.f("ftp.request", True)
                p.f("ftp.request.command", cmd.upper())
                if arg:
                    ln.add(f"Request arg: {arg}", o + pos + len(cmd) + 1, len(arg), "ftp.request.arg")
                    p.f("ftp.request.arg", arg)
                infos.append(f"Request: {s}")
                if cmd.upper() in ("RETR", "STOR"):
                    st["ftp_file"] = (cmd.upper(), arg)
                    for k, v in self.ftp_data_ports.items():
                        if v.get("owner") == st["id"] and not v.get("file"):
                            v["file"] = (cmd.upper(), arg)
                if cmd.upper() == "PORT":
                    nums = [int(x) for x in arg.split(",")]
                    self.ftp_data_ports[(".".join(map(str, nums[:4])), nums[4] * 256 + nums[5])] = {"mode": "PORT", "owner": st["id"]}
            else:
                code = s[:3]
                ln.add(f"Response code: {code}", o + pos, 3, "ftp.response.code")
                p.f("ftp.response", True)
                if code.isdigit():
                    p.f("ftp.response.code", int(code))
                p.f("ftp.response.arg", s[4:])
                infos.append(f"Response: {s}")
                m = re.search(r"\((\d+),(\d+),(\d+),(\d+),(\d+),(\d+)\)", s)
                if code == "227" and m:
                    nums = [int(x) for x in m.groups()]
                    self.ftp_data_ports[(".".join(map(str, nums[:4])), nums[4] * 256 + nums[5])] = {"mode": "PASV", "owner": st["id"]}
            pos += len(line) + 2
        p.tree.append(n)
        p.info = infos[0] if len(infos) == 1 else " | ".join(infos)[:200]

    def ftp_data(self, p, st, payload, o, src, sp, dst, dp):
        meta = self.ftp_data_ports.get((dst, dp)) or self.ftp_data_ports.get((src, sp)) or {}
        f = meta.get("file")
        p.f("ftp-data", True)
        p.proto, p.color = "FTP-DATA", "ftp"
        p.info = f"FTP Data: {len(payload)} bytes ({meta.get('mode', 'PASV')})" + (f" ({f[0]} {f[1]})" if f else "")
        n = Node("FTP Data", o, len(payload))
        if f:
            n.add(f"[Command: {f[0]} {f[1]}]", field="ftp-data.command")
            p.f("ftp-data.command", f"{f[0]} {f[1]}")
        p.tree.append(n)
        n.add(f"FTP Data: {payload[:40].decode('latin-1')!r}…", o, len(payload), "ftp-data.data")
        p.f("ftp-data.len", len(payload))

    # ---- SMTP / IMF
    def smtp(self, p, st, payload, o, src, sp, dst, dp):
        p.f("smtp", True)
        p.proto, p.color = "SMTP", "smtp"
        side = "C" if p.dir == 0 else "S"
        n = Node("Simple Mail Transfer Protocol", o, len(payload))
        if p.dir == 0 and st.get("smtp_in_data"):
            buf = st["smtp_data"].get("buf", b"") + payload
            st["smtp_data"]["buf"] = buf
            if buf.endswith(b"\r\n.\r\n"):
                st["smtp_in_data"] = False
                st["smtp_data"]["buf"] = b""
                self._imf(p, buf[:-5])
                n.add(f"C: DATA fragment, {len(payload)} bytes", o, len(payload))
                p.tree.append(n)
                return
            n.add(f"C: DATA fragment, {len(payload)} bytes", o, len(payload), "smtp.data.fragment")
            p.info = f"C: DATA fragment, {len(payload)} bytes"
            p.tree.append(n)
            return
        infos = []
        pos = 0
        for line in payload.split(b"\r\n"):
            if not line:
                pos += 2
                continue
            s = line.decode("latin-1")
            ln = n.add(f"{'Command' if side == 'C' else 'Response'} Line: {s}\\r\\n", o + pos, len(line) + 2)
            if side == "C":
                cmd, _, par = s.partition(" ")
                ln.add(f"Command: {cmd}", o + pos, len(cmd), "smtp.req.command")
                p.f("smtp.req", True)
                p.f("smtp.req.command", cmd.upper())
                if par:
                    p.f("smtp.req.parameter", par.strip())
                if cmd.upper() == "DATA":
                    st["smtp_wait354"] = True
            else:
                code = s[:3]
                ln.add(f"Response code: {code}", o + pos, 3, "smtp.response.code")
                p.f("smtp.response", True)
                if code.isdigit():
                    p.f("smtp.response.code", int(code))
                p.f("smtp.rsp.parameter", s[4:])
                if code == "354" and st.get("smtp_wait354"):
                    st["smtp_in_data"] = True
                    st["smtp_wait354"] = False
            infos.append(f"{side}: {s}")
            pos += len(line) + 2
        p.tree.append(n)
        p.info = " | ".join(infos)[:200]

    def _imf(self, p, msg):
        p.f("imf", True)
        p.proto, p.color = "SMTP/IMF", "smtp"
        head, _, body = msg.partition(b"\r\n\r\n")
        hdrs = {}
        for ln in head.decode("latin-1").split("\r\n"):
            if ":" in ln and not ln.startswith((" ", "\t")):
                k, v = ln.split(":", 1)
                hdrs[k.strip().lower()] = v.strip()
        n = Node("Internet Message Format")
        for k, f in (("from", "imf.from"), ("to", "imf.to"), ("subject", "imf.subject"), ("date", "imf.date"), ("reply-to", "imf.reply_to"),
                     ("message-id", "imf.message_id"), ("x-mailer", "imf.x_mailer")):
            if k in hdrs:
                n.add(f"{k.title()}: {hdrs[k]}", field=f)
                p.f(f, hdrs[k])
        atts = re.findall(rb'filename="([^"]+)"', body)
        for a in atts:
            n.add(f"Attachment: {a.decode('latin-1')}", field="imf.attachment")
            p.f("imf.attachment", a.decode("latin-1"))
        p.tree.append(n)
        p.info = f"from: {hdrs.get('from', '')}, subject: {hdrs.get('subject', '')}"
        parts = re.split(rb"--[A-Za-z0-9_=.-]+", body)
        for part in parts:
            m = re.search(rb'filename="([^"]+)"', part)
            if m and b"base64" in part.lower():
                data = part.split(b"\r\n\r\n", 1)[-1]
                try:
                    raw = base64.b64decode(b"".join(data.split()))
                except ValueError:
                    raw = b""
                p.f("data", True)
                p.f("data.len", len(raw))
                p.objects = {"kind": "imf", "host": hdrs.get("from", ""), "name": m.group(1).decode("latin-1"),
                             "ctype": "attachment", "size": len(raw), "body": raw, "uri": hdrs.get("subject", "")}

    # ---- Telnet
    def telnet(self, p, st, payload, o, *a):
        p.f("telnet", True)
        p.proto, p.color = "TELNET", "telnet"
        txt = payload.decode("latin-1")
        n = Node("Telnet", o, len(payload))
        shown = txt.replace("\r", "\\r").replace("\n", "\\n")
        n.add(f"Data: {shown}", o, len(payload), "telnet.data")
        p.f("telnet.data", txt)
        p.tree.append(n)
        p.info = "Telnet Data ..."

    # ------------------------------------------------------------------ UDP
    def udp(self, p, b, o, src, dst):
        sp, dp, ln = struct.unpack("!HHH", b[:6])
        key = (src, sp, dst, dp) if (src, sp) < (dst, dp) else (dst, dp, src, sp)
        sid = self.udp_streams.setdefault(key, len(self.udp_streams))
        n = Node(f"User Datagram Protocol, Src Port: {sp}, Dst Port: {dp}", o, 8)
        n.add(f"Source Port: {sp}", o, 2, "udp.srcport")
        n.add(f"Destination Port: {dp}", o + 2, 2, "udp.dstport")
        n.add(f"Length: {ln}", o + 4, 2, "udp.length")
        n.add(f"[Stream index: {sid}]", field="udp.stream")
        p.tree.append(n)
        p.f("udp", True)
        for k, v in (("udp.srcport", sp), ("udp.dstport", dp), ("udp.port", sp), ("udp.port", dp), ("udp.length", ln), ("udp.stream", sid)):
            p.f(k, v)
        payload = b[8:ln]
        p.payload = payload
        p.stream = ("udp", sid)
        p.dir = 0 if (src, sp) == (key[0], key[1]) else 1
        p.proto, p.color = "UDP", "udp"
        p.info = f"{sp} → {dp} Len={len(payload)}"
        app = self.decode_as.get(f"udp:{dp}") or self.decode_as.get(f"udp:{sp}")
        if not app:
            for port in sorted((sp, dp)):
                if port in UDP_APPS:
                    app = UDP_APPS[port]
                    break
        if not app and self._looks_dns(payload):
            app = "dns"
        p.app = app
        if app in ("dns", "llmnr"):
            self.dns(p, payload, o + 8, llmnr=app == "llmnr")
        elif app == "dhcp":
            self.dhcp(p, payload, o + 8)
        elif app == "ntp":
            self.ntp(p, payload, o + 8)
        elif payload:
            self.data(p, payload, o + 8)

    # ---- DNS / LLMNR
    def _looks_dns(self, b):
        if len(b) < 17:
            return False
        try:
            _qid, fl, qd, an, ns, ar = struct.unpack("!HHHHHH", b[:12])
            if not 1 <= qd <= 4 or an > 64 or ns > 64 or ar > 64 or (fl >> 11) & 0xF not in (0,):
                return False
            name, i = self._name(b, 12)
            if not name or not re.fullmatch(r"[A-Za-z0-9_.\-]+", name):
                return False
            qt = struct.unpack("!H", b[i:i + 2])[0]
            qc = struct.unpack("!H", b[i + 2:i + 4])[0]
            return qt in QTYPE_NAMES and qc in (1, 255) and (an or len(b) == i + 4)
        except (struct.error, IndexError):
            return False

    @staticmethod
    def _name(b, i, depth=0):
        labels, jumped, end = [], False, i
        while i < len(b) and depth < 20:
            ln = b[i]
            if ln == 0:
                i += 1
                break
            if ln & 0xC0 == 0xC0:
                ptr = ((ln & 0x3F) << 8) | b[i + 1]
                if not jumped:
                    end = i + 2
                jumped = True
                i = ptr
                depth += 1
                continue
            labels.append(b[i + 1:i + 1 + ln].decode("latin-1"))
            i += 1 + ln
        return ".".join(labels), (end if jumped else i)

    def dns_tcp(self, p, st, payload, o, *a):
        if len(payload) > 2:
            self.dns(p, payload[2:], o + 2)

    def dns(self, p, b, o, llmnr=False):
        qid, fl, qd, an, ns, ar = struct.unpack("!HHHHHH", b[:12])
        resp = bool(fl & 0x8000)
        rcode = fl & 0x0F
        proto = "llmnr" if llmnr else "dns"
        p.f(proto, True)
        p.proto, p.color = ("LLMNR" if llmnr else "DNS"), "dns"
        n = Node(f"{'Link-local Multicast Name Resolution' if llmnr else 'Domain Name System'} ({'response' if resp else 'query'})", o, len(b))
        n.add(f"Transaction ID: 0x{qid:04x}", o, 2, "dns.id")
        fn = n.add(f"Flags: 0x{fl:04x} {'Standard query response' if resp else 'Standard query'}{', ' + RCODES.get(rcode, '') if resp else ''}",
                   o + 2, 2, "dns.flags")
        fn.add(f"Response: Message is a {'response' if resp else 'query'}", o + 2, 2, "dns.flags.response")
        if resp:
            fn.add(f"Reply code: {RCODES.get(rcode, rcode)} ({rcode})", o + 2, 2, "dns.flags.rcode")
        n.add(f"Questions: {qd}", o + 4, 2, "dns.count.queries")
        n.add(f"Answer RRs: {an}", o + 6, 2, "dns.count.answers")
        for k, v in (("dns.id", qid), ("dns.flags", fl), ("dns.flags.response", resp), ("dns.count.queries", qd), ("dns.count.answers", an)):
            p.f(k, v)
        if resp:
            p.f("dns.flags.rcode", rcode)
        i = 12
        qn = n.add("Queries")
        qname, qtype = "", 1
        for _ in range(qd):
            st = i
            qname, i = self._name(b, i)
            qtype = struct.unpack("!H", b[i:i + 2])[0]
            i += 4
            tn = QTYPE_NAMES.get(qtype, str(qtype))
            q = qn.add(f"{qname}: type {tn}, class IN", o + st, i - st)
            q.add(f"Name: {qname}", o + st, i - st - 4, "dns.qry.name")
            q.add(f"[Name Length: {len(qname)}]", field="dns.qry.name.len")
            q.add(f"Type: {tn} ({qtype})", o + i - 4, 2, "dns.qry.type")
            p.f("dns.qry.name", qname)
            p.f("dns.qry.name.len", len(qname))
            p.f("dns.qry.type", qtype)
        answers = []
        if an:
            anode = n.add("Answers")
            for _ in range(an):
                st = i
                rname, i = self._name(b, i)
                typ, _cls, ttl, rdl = struct.unpack("!HHIH", b[i:i + 10])
                i += 10
                rd = b[i:i + rdl]
                tn = QTYPE_NAMES.get(typ, str(typ))
                if typ == 1:
                    val, fld = ip_s(rd), "dns.a"
                elif typ in (5, 2, 12):
                    val, _ = self._name(b, i)
                    fld = {5: "dns.cname", 2: "dns.ns", 12: "dns.ptr.domain_name"}[typ]
                elif typ == 16:
                    parts, j = [], 0
                    while j < len(rd):
                        parts.append(rd[j + 1:j + 1 + rd[j]].decode("latin-1"))
                        j += 1 + rd[j]
                    val, fld = "".join(parts), "dns.txt"
                elif typ == 15:
                    val, _ = self._name(b, i + 2)
                    fld = "dns.mx.mail_exchange"
                elif typ == 28:
                    val, fld = ":".join(rd[k:k + 2].hex() for k in range(0, 16, 2)), "dns.aaaa"
                else:
                    val, fld = rd.hex(), "dns.resp.data"
                a = anode.add(f"{rname}: type {tn}, class IN, {fld.split('.')[-1]} {val}", o + st, i + rdl - st)
                a.add(f"Name: {rname}", field="dns.resp.name")
                a.add(f"Time to live: {ttl}", field="dns.resp.ttl")
                a.add(f"{fld.split('.')[-1].upper()}: {val}", o + i, rdl, fld)
                p.f("dns.resp.name", rname)
                p.f("dns.resp.type", typ)
                p.f("dns.resp.ttl", ttl)
                p.f(fld, val)
                answers.append(f"{tn} {val}")
                i += rdl
        p.tree.append(n)
        tn = QTYPE_NAMES.get(qtype, str(qtype))
        if resp:
            err = f" {RCODES.get(rcode, '')}" if rcode else ""
            p.info = f"Standard query response 0x{qid:04x}{err} {tn} {qname}" + ("".join(" " + x for x in answers))
        else:
            p.info = f"Standard query 0x{qid:04x} {tn} {qname}"

    # ---- DHCP
    def dhcp(self, p, b, o):
        op, _ht, _hl, _hops, xid = struct.unpack("!BBBBI", b[:8])
        ciaddr, yiaddr, siaddr = ip_s(b[12:16]), ip_s(b[16:20]), ip_s(b[20:24])
        chaddr = mac_s(b[28:34])
        p.f("dhcp", True)
        p.proto, p.color = "DHCP", "udp"
        n = Node(f"Dynamic Host Configuration Protocol", o, len(b))
        n.add(f"Message type: {'Boot Request' if op == 1 else 'Boot Reply'} ({op})", o, 1, "dhcp.type")
        n.add(f"Transaction ID: 0x{xid:08x}", o + 4, 4, "dhcp.id")
        n.add(f"Client IP address: {ciaddr}", o + 12, 4, "dhcp.ip.client")
        n.add(f"Your (client) IP address: {yiaddr}", o + 16, 4, "dhcp.ip.your")
        n.add(f"Client MAC address: {chaddr}", o + 28, 6, "dhcp.hw.mac_addr")
        for k, v in (("dhcp.type", op), ("dhcp.id", xid), ("dhcp.ip.client", ciaddr), ("dhcp.ip.your", yiaddr), ("dhcp.ip.server", siaddr),
                     ("dhcp.hw.mac_addr", chaddr)):
            p.f(k, v)
        i = 240
        mt = 0
        while i < len(b) and b[i] != 255:
            code = b[i]
            if code == 0:
                i += 1
                continue
            ln = b[i + 1]
            val = b[i + 2:i + 2 + ln]
            if code == 53:
                mt = val[0]
                n.add(f"Option: (53) DHCP Message Type ({DHCP_TYPES.get(mt, mt)})", o + i, 2 + ln, "dhcp.option.dhcp")
                p.f("dhcp.option.dhcp", mt)
            elif code == 54:
                n.add(f"Option: (54) DHCP Server Identifier ({ip_s(val)})", o + i, 2 + ln, "dhcp.option.dhcp_server_id")
                p.f("dhcp.option.dhcp_server_id", ip_s(val))
            elif code == 3:
                n.add(f"Option: (3) Router ({ip_s(val[:4])})", o + i, 2 + ln, "dhcp.option.router")
                p.f("dhcp.option.router", ip_s(val[:4]))
            elif code == 6:
                dns = [ip_s(val[k:k + 4]) for k in range(0, ln, 4)]
                n.add(f"Option: (6) Domain Name Server ({', '.join(dns)})", o + i, 2 + ln, "dhcp.option.domain_name_server")
                for x in dns:
                    p.f("dhcp.option.domain_name_server", x)
            elif code == 12:
                n.add(f"Option: (12) Host Name ({val.decode('latin-1')})", o + i, 2 + ln, "dhcp.option.hostname")
                p.f("dhcp.option.hostname", val.decode("latin-1"))
            elif code == 50:
                n.add(f"Option: (50) Requested IP Address ({ip_s(val)})", o + i, 2 + ln, "dhcp.option.requested_ip_address")
                p.f("dhcp.option.requested_ip_address", ip_s(val))
            elif code == 51:
                n.add(f"Option: (51) IP Address Lease Time ({struct.unpack('!I', val)[0]}s)", o + i, 2 + ln, "dhcp.option.ip_address_lease_time")
                p.f("dhcp.option.ip_address_lease_time", struct.unpack("!I", val)[0])
            elif code == 1:
                n.add(f"Option: (1) Subnet Mask ({ip_s(val)})", o + i, 2 + ln, "dhcp.option.subnet_mask")
                p.f("dhcp.option.subnet_mask", ip_s(val))
            else:
                n.add(f"Option: ({code}) length {ln}", o + i, 2 + ln)
            i += 2 + ln
        p.tree.append(n)
        p.info = f"DHCP {DHCP_TYPES.get(mt, 'message')} - Transaction ID 0x{xid:x}"

    def ntp(self, p, b, o):
        mode = b[0] & 7
        p.f("ntp", True)
        p.f("ntp.flags.mode", mode)
        p.proto, p.color = "NTP", "udp"
        n = Node("Network Time Protocol (NTP Version 4, " + ("client" if mode == 3 else "server") + ")", o, len(b))
        n.add(f"Mode: {'client' if mode == 3 else 'server'} ({mode})", o, 1, "ntp.flags.mode")
        p.tree.append(n)
        p.info = f"NTP Version 4, {'client' if mode == 3 else 'server'}"


def dissect(frames, decode_as=None):
    return Dissector(decode_as).run(frames)
