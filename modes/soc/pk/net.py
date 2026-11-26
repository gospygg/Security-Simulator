"""Packet builders for the Packet Lab: real, well-formed frames (Ethernet II / ARP / IPv4 / ICMP / TCP / UDP and the
application protocols on top), written as a standard libpcap file that Wireshark and tshark open directly.

Everything is generated - no real captures, no real malware. Checksums are computed so Wireshark shows them as correct.
"""
import os
import random
import struct

# --------------------------------------------------------------------------------------------- addresses
OUIS = ["f8:bc:12", "3c:52:82", "00:50:56", "d4:81:d7", "a4:bb:6d", "18:66:da", "b8:85:84", "e4:54:e8"]
ROUTER_OUI = "00:1b:54"  # Cisco


def mac_for(ip, oui=None):
    """A stable, realistic MAC for an IP (same IP -> same MAC in every capture)."""
    h = 0
    for ch in ip:
        h = (h * 131 + ord(ch)) & 0xFFFFFFFF
    oui = oui or OUIS[h % len(OUIS)]
    return f"{oui}:{(h >> 16) & 0xFF:02x}:{(h >> 8) & 0xFF:02x}:{h & 0xFF:02x}"


def mac_b(mac):
    return bytes(int(x, 16) for x in mac.replace("-", ":").split(":"))


def ip_b(ip):
    return bytes(int(x) for x in ip.split("."))


def is_internal(ip):
    return ip.startswith(("10.", "192.168.", "172.16.", "127.")) or ip.startswith("224.") or ip == "255.255.255.255" or ip == "0.0.0.0"


BROADCAST = "ff:ff:ff:ff:ff:ff"


# --------------------------------------------------------------------------------------------- checksums
def csum(data):
    if len(data) % 2:
        data += b"\0"
    s = sum(struct.unpack(f"!{len(data) // 2}H", data))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return (~s) & 0xFFFF


# --------------------------------------------------------------------------------------------- layers
def ether(dst, src, etype, payload):
    frame = mac_b(dst) + mac_b(src) + struct.pack("!H", etype) + payload
    if len(frame) < 60:                       # Ethernet minimum (without FCS) - real NICs pad
        frame += b"\0" * (60 - len(frame))
    return frame


def ipv4(src, dst, proto, payload, ttl=128, ident=None, df=True, rng=None):
    ident = ident if ident is not None else (rng or random).randint(0, 0xFFFF)
    hdr = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(payload), ident, 0x4000 if df else 0, ttl, proto, 0, ip_b(src), ip_b(dst))
    hdr = hdr[:10] + struct.pack("!H", csum(hdr)) + hdr[12:]
    return hdr + payload


def _pseudo(src, dst, proto, length):
    return ip_b(src) + ip_b(dst) + struct.pack("!BBH", 0, proto, length)


def tcp_seg(src, dst, sport, dport, seq, ack, flags, payload=b"", win=64240, opts=b""):
    off = (20 + len(opts)) // 4
    hdr = struct.pack("!HHIIBBHHH", sport, dport, seq & 0xFFFFFFFF, ack & 0xFFFFFFFF, off << 4, flags, win, 0, 0) + opts
    c = csum(_pseudo(src, dst, 6, len(hdr) + len(payload)) + hdr + payload)
    return hdr[:16] + struct.pack("!H", c) + hdr[18:] + payload


def udp_dgram(src, dst, sport, dport, payload):
    hdr = struct.pack("!HHHH", sport, dport, 8 + len(payload), 0)
    c = csum(_pseudo(src, dst, 17, 8 + len(payload)) + hdr + payload) or 0xFFFF
    return hdr[:6] + struct.pack("!H", c) + payload


def icmp_msg(typ, code, ident, seq, payload):
    hdr = struct.pack("!BBHHH", typ, code, 0, ident, seq)
    c = csum(hdr + payload)
    return hdr[:2] + struct.pack("!H", c) + hdr[4:] + payload


F_FIN, F_SYN, F_RST, F_PSH, F_ACK, F_URG = 1, 2, 4, 8, 16, 32
SYN_OPTS_WIN = b"\x02\x04\x05\xb4\x01\x03\x03\x08\x01\x01\x04\x02"   # MSS 1460, NOP, WS 256, NOP, NOP, SACK_PERM
SYN_OPTS_LIN = b"\x02\x04\x05\xb4\x04\x02\x01\x01\x01\x03\x03\x07"   # MSS, SACK_PERM, NOP, NOP, NOP? keep 12 bytes, WS 128
WIN_PING = b"abcdefghijklmnopqrstuvwabcdefghi"


# --------------------------------------------------------------------------------------------- capture
class Capture:
    """Collects frames with timestamps. Hosts are resolved to MACs; off-subnet traffic goes via the router MAC."""

    def __init__(self, rng, t0, gateway_mac=None):
        self.rng = rng
        self.t0 = t0
        self.frames = []          # (ts, bytes)
        self.gw = gateway_mac or mac_for("10.0.0.1", ROUTER_OUI)
        self.macs = {}

    def mac(self, ip):
        if ip in self.macs:
            return self.macs[ip]
        if ip == "255.255.255.255":
            return BROADCAST
        if ip.startswith("224."):
            o = ip_b(ip)
            return "01:00:5e:%02x:%02x:%02x" % (o[1] & 0x7F, o[2], o[3])
        if not is_internal(ip):
            return self.gw
        return mac_for(ip)

    def add(self, ts, frame):
        self.frames.append((ts, frame))

    def ip_frame(self, ts, src, dst, proto, payload, ttl=None, smac=None, dmac=None):
        ttl = ttl or (128 if is_internal(src) else self.rng.choice([52, 54, 57, 116, 118]))
        self.add(ts, ether(dmac or self.mac(dst), smac or self.mac(src), 0x0800, ipv4(src, dst, proto, payload, ttl=ttl, rng=self.rng)))

    # ---- simple packets
    def udp(self, ts, src, sport, dst, dport, payload, **kw):
        self.ip_frame(ts, src, dst, 17, udp_dgram(src, dst, sport, dport, payload), **kw)

    def icmp(self, ts, src, dst, typ, code=0, ident=1, seq=1, payload=WIN_PING, **kw):
        self.ip_frame(ts, src, dst, 1, icmp_msg(typ, code, ident, seq, payload), **kw)

    def arp(self, ts, op, smac, sip, tmac, tip, dst_mac=None):
        body = struct.pack("!HHBBH", 1, 0x0800, 6, 4, op) + mac_b(smac) + ip_b(sip) + mac_b(tmac) + ip_b(tip)
        self.add(ts, ether(dst_mac or (BROADCAST if op == 1 else tmac), smac, 0x0806, body))

    def raw_tcp(self, ts, src, sport, dst, dport, seq, ack, flags, payload=b"", win=64240, opts=b"", **kw):
        self.ip_frame(ts, src, dst, 6, tcp_seg(src, dst, sport, dport, seq, ack, flags, payload, win, opts), **kw)

    def tcp(self, client, sport, server, dport, t):
        return TCPFlow(self, client, sport, server, dport, t)

    def sorted_frames(self):
        return sorted(self.frames, key=lambda f: f[0])


class TCPFlow:
    """One TCP connection with correct sequence/ack numbers. Every call returns the time after it, so flows chain."""
    MSS = 1460

    def __init__(self, cap, client, sport, server, dport, t):
        self.c, self.cp, self.s, self.sp = client, sport, server, dport
        self.cap, self.rng = cap, cap.rng
        self.cseq = self.rng.randint(1, 0xFFFFFFF0)
        self.sseq = self.rng.randint(1, 0xFFFFFFF0)
        self.t = t
        self.rtt = 0.0004 if (is_internal(client) and is_internal(server)) else self.rng.uniform(0.012, 0.06)
        self.cwin = 1026 if self.rng.random() < 0.5 else 513
        self.swin = 501 if not is_internal(server) else 8212
        self.closed = False

    def _pkt(self, from_client, flags, payload=b"", opts=b"", win=None):
        if from_client:
            self.cap.raw_tcp(self.t, self.c, self.cp, self.s, self.sp, self.cseq, self.sseq if flags & F_ACK else 0, flags, payload,
                             win if win is not None else self.cwin, opts)
        else:
            self.cap.raw_tcp(self.t, self.s, self.sp, self.c, self.cp, self.sseq, self.cseq if flags & F_ACK else 0, flags, payload,
                             win if win is not None else self.swin, opts)

    def step(self, dt=None):
        self.t += self.rtt / 2 if dt is None else dt

    def handshake(self, refuse=False, no_answer=False):
        self._pkt(True, F_SYN, opts=SYN_OPTS_WIN, win=64240)
        self.cseq += 1
        self.step()
        if no_answer:
            return self.t
        if refuse:
            self.cap.raw_tcp(self.t, self.s, self.sp, self.c, self.cp, 0, self.cseq, F_RST | F_ACK, win=0)
            self.closed = True
            return self.t
        self._pkt(False, F_SYN | F_ACK, opts=SYN_OPTS_LIN, win=65160 if is_internal(self.s) else 64240)
        self.sseq += 1
        self.step()
        self._pkt(True, F_ACK)
        self.step(0.0002)
        return self.t

    def send(self, data, from_client=True, gap=None, ack=True):
        """Send bytes in MSS-sized segments; the receiver ACKs every second segment and at the end."""
        if not data:
            return self.t
        n = 0
        for i in range(0, len(data), self.MSS):
            chunk = data[i:i + self.MSS]
            last = i + self.MSS >= len(data)
            self._pkt(from_client, F_ACK | (F_PSH if last else 0), chunk)
            if from_client:
                self.cseq += len(chunk)
            else:
                self.sseq += len(chunk)
            n += 1
            self.step(0.00008 if not last else 0.0001)
            if ack and (n % 2 == 0 or last):
                self.step(self.rtt / 2 if last else 0.00005)
                self._pkt(not from_client, F_ACK)
        self.step(gap if gap is not None else 0.0005)
        return self.t

    def send_chunks(self, chunks, from_client=True, gap=0.0004):
        """Each chunk is its own segment (keeps TLS records and SSH packets whole), with an ACK every other segment."""
        for i, ch in enumerate(chunks):
            self._pkt(from_client, F_ACK | F_PSH, ch)
            if from_client:
                self.cseq += len(ch)
            else:
                self.sseq += len(ch)
            self.step(0.0001)
            if i % 2 == 1 or i == len(chunks) - 1:
                self.step(self.rtt / 2)
                self._pkt(not from_client, F_ACK)
        self.step(gap)
        return self.t

    def exchange(self, request, response, think=0.03):
        """Client sends a request, the server answers after `think` seconds (no separate ACK before the answer)."""
        self.send(request, True, ack=False)
        self.step(self.rtt / 2 + think)
        self.send(response, False)
        return self.t

    def close(self, by_client=True):
        if self.closed:
            return self.t
        self._pkt(by_client, F_FIN | F_ACK)
        if by_client:
            self.cseq += 1
        else:
            self.sseq += 1
        self.step()
        self._pkt(not by_client, F_FIN | F_ACK)
        if by_client:
            self.sseq += 1
        else:
            self.cseq += 1
        self.step()
        self._pkt(by_client, F_ACK)
        self.closed = True
        self.step(0.0002)
        return self.t

    def reset(self, by_client=True):
        self._pkt(by_client, F_RST | F_ACK, win=0)
        self.closed = True
        return self.t


# --------------------------------------------------------------------------------------------- application payloads
def dns_name(name):
    out = b""
    for part in name.rstrip(".").split("."):
        p = part.encode()
        out += bytes([len(p)]) + p
    return out + b"\0"


QTYPES = {"A": 1, "NS": 2, "CNAME": 5, "SOA": 6, "PTR": 12, "MX": 15, "TXT": 16, "AAAA": 28, "SRV": 33, "ANY": 255}


def dns_query(qid, name, qtype="A", rd=True):
    return struct.pack("!HHHHHH", qid, 0x0100 if rd else 0, 1, 0, 0, 0) + dns_name(name) + struct.pack("!HH", QTYPES[qtype], 1)


def dns_response(qid, name, qtype, answers, rcode=0, aa=False):
    """answers: list of (type, value, ttl). Names in answers point back at the question (compression 0xc00c)."""
    flags = 0x8180 | rcode | (0x0400 if aa else 0)
    body = dns_name(name) + struct.pack("!HH", QTYPES[qtype], 1)
    ans = b""
    cur_ptr = b"\xc0\x0c"
    for typ, val, ttl in answers:
        if typ == "A":
            rdata = ip_b(val)
        elif typ == "AAAA":
            rdata = bytes(16) if val == "::" else bytes.fromhex(val)
        elif typ == "CNAME" or typ == "NS" or typ == "PTR":
            rdata = dns_name(val)
        elif typ == "TXT":
            v = val.encode()
            rdata = b"".join(bytes([len(v[i:i + 255])]) + v[i:i + 255] for i in range(0, max(1, len(v)), 255))
        elif typ == "MX":
            rdata = struct.pack("!H", 10) + dns_name(val)
        else:
            raise ValueError(typ)
        ans += cur_ptr + struct.pack("!HHIH", QTYPES[typ], 1, ttl, len(rdata)) + rdata
        if typ == "CNAME":   # following records belong to the CNAME target - write it uncompressed next time
            cur_ptr = dns_name(val)
    return struct.pack("!HHHHHH", qid, flags, 1, len(answers), 0, 0) + body + ans


def http_request(method, host, uri, ua, extra=None, body=b""):
    lines = [f"{method} {uri} HTTP/1.1", f"Host: {host}", f"User-Agent: {ua}", "Accept: */*", "Accept-Encoding: identity"]
    for k, v in (extra or {}).items():
        lines.append(f"{k}: {v}")
    if body or method in ("POST", "PUT"):
        lines.append(f"Content-Length: {len(body)}")
    lines.append("Connection: keep-alive")
    return ("\r\n".join(lines) + "\r\n\r\n").encode() + body


REASONS = {200: "OK", 204: "No Content", 301: "Moved Permanently", 302: "Found", 304: "Not Modified", 400: "Bad Request",
           401: "Unauthorized", 403: "Forbidden", 404: "Not Found", 500: "Internal Server Error"}


def http_response(code, body=b"", ctype="text/html; charset=UTF-8", server="nginx", extra=None):
    lines = [f"HTTP/1.1 {code} {REASONS.get(code, 'OK')}", "Date: Tue, 18 Nov 2026 14:00:00 GMT", f"Server: {server}"]
    if ctype and code != 204:
        lines.append(f"Content-Type: {ctype}")
    lines.append(f"Content-Length: {len(body)}")
    for k, v in (extra or {}).items():
        lines.append(f"{k}: {v}")
    lines.append("Connection: keep-alive")
    return ("\r\n".join(lines) + "\r\n\r\n").encode() + body


def _ext(t, data):
    return struct.pack("!HH", t, len(data)) + data


def tls_client_hello(rng, sni):
    sn = sni.encode()
    exts = b""
    exts += _ext(0, struct.pack("!HBH", len(sn) + 3, 0, len(sn)) + sn)                      # server_name
    exts += _ext(23, b"")                                                                   # extended_master_secret
    exts += _ext(0xff01, b"\x00")                                                           # renegotiation_info
    groups = [0x001d, 0x0017, 0x0018]
    exts += _ext(10, struct.pack("!H", 2 * len(groups)) + b"".join(struct.pack("!H", g) for g in groups))
    exts += _ext(11, b"\x01\x00")                                                           # ec_point_formats
    exts += _ext(35, b"")                                                                   # session_ticket
    alpn = b"\x02h2\x08http/1.1"
    exts += _ext(16, struct.pack("!H", len(alpn)) + alpn)
    sigs = [0x0403, 0x0804, 0x0401, 0x0503, 0x0805, 0x0501, 0x0806, 0x0601]
    exts += _ext(13, struct.pack("!H", 2 * len(sigs)) + b"".join(struct.pack("!H", s) for s in sigs))
    ks = rng.randbytes(32) if hasattr(rng, "randbytes") else bytes(rng.randint(0, 255) for _ in range(32))
    exts += _ext(51, struct.pack("!HHH", 36, 0x001d, 32) + ks)                             # key_share x25519
    exts += _ext(45, b"\x01\x01")                                                           # psk_key_exchange_modes
    exts += _ext(43, b"\x04\x03\x04\x03\x03")                                               # supported_versions 1.3, 1.2
    suites = [0x1301, 0x1302, 0x1303, 0xc02b, 0xc02f, 0xc02c, 0xc030, 0xcca9, 0xcca8, 0xc013, 0xc014, 0x009c, 0x009d, 0x002f, 0x0035]
    rnd = _rb(rng, 32)
    sid = _rb(rng, 32)
    body = struct.pack("!H", 0x0303) + rnd + bytes([32]) + sid + struct.pack("!H", 2 * len(suites)) + \
        b"".join(struct.pack("!H", s) for s in suites) + b"\x01\x00" + struct.pack("!H", len(exts)) + exts
    hs = b"\x01" + struct.pack("!I", len(body))[1:] + body
    return b"\x16\x03\x01" + struct.pack("!H", len(hs)) + hs


def _rb(rng, n):
    return bytes(rng.randint(0, 255) for _ in range(n))


def tls_server_hello(rng, version13=True):
    exts = _ext(43, b"\x03\x04") + _ext(51, struct.pack("!HH", 0x001d, 32) + _rb(rng, 32)) if version13 else _ext(0xff01, b"\x00")
    body = struct.pack("!H", 0x0303) + _rb(rng, 32) + bytes([32]) + _rb(rng, 32) + struct.pack("!H", 0x1301 if version13 else 0xc02f) + \
        b"\x00" + struct.pack("!H", len(exts)) + exts
    hs = b"\x02" + struct.pack("!I", len(body))[1:] + body
    rec = b"\x16\x03\x03" + struct.pack("!H", len(hs)) + hs
    rec += b"\x14\x03\x03\x00\x01\x01"                                                       # change_cipher_spec
    return rec


def tls_app_data(rng, n):
    """Encrypted application data, split into records that each fit in one segment."""
    out = b""
    while n > 0:
        k = min(n, 1380)
        out += b"\x17\x03\x03" + struct.pack("!H", k) + _rb(rng, k)
        n -= k
    return out


def ssh_packet(payload, rng):
    pad = 8 - ((5 + len(payload)) % 8)
    if pad < 4:
        pad += 8
    return struct.pack("!IB", 1 + len(payload) + pad, pad) + payload + _rb(rng, pad)


def _sshstr(b):
    return struct.pack("!I", len(b)) + b


def ssh_kexinit(rng, server=False):
    lists = [b"curve25519-sha256,ecdh-sha2-nistp256,diffie-hellman-group14-sha256",
             b"ssh-ed25519,rsa-sha2-512,rsa-sha2-256" if server else b"ssh-ed25519,ecdsa-sha2-nistp256,rsa-sha2-512",
             b"chacha20-poly1305@openssh.com,aes256-gcm@openssh.com,aes128-ctr", b"chacha20-poly1305@openssh.com,aes256-gcm@openssh.com,aes128-ctr",
             b"umac-128-etm@openssh.com,hmac-sha2-256-etm@openssh.com", b"umac-128-etm@openssh.com,hmac-sha2-256-etm@openssh.com",
             b"none,zlib@openssh.com", b"none,zlib@openssh.com", b"", b""]
    payload = b"\x14" + _rb(rng, 16) + b"".join(_sshstr(x) for x in lists) + b"\x00" + b"\0\0\0\0"
    return ssh_packet(payload, rng)


def ssh_ecdh_init(rng):
    return ssh_packet(b"\x1e" + _sshstr(_rb(rng, 32)), rng)


def ssh_ecdh_reply(rng):
    hostkey = _sshstr(b"ssh-ed25519") + _sshstr(_rb(rng, 32))
    sig = _sshstr(b"ssh-ed25519") + _sshstr(_rb(rng, 64))
    return ssh_packet(b"\x1f" + _sshstr(hostkey) + _sshstr(_rb(rng, 32)) + _sshstr(sig), rng) + ssh_packet(b"\x15", rng)


def ssh_newkeys(rng):
    return ssh_packet(b"\x15", rng)


def ssh_encrypted(rng, n):
    return _rb(rng, n)


def dhcp_msg(op, xid, chaddr, msgtype, ciaddr="0.0.0.0", yiaddr="0.0.0.0", siaddr="0.0.0.0", opts=None):
    """BOOTP/DHCP. msgtype 1 Discover 2 Offer 3 Request 5 ACK 7 Release. opts: list of (code, bytes)."""
    body = struct.pack("!BBBBIHH", op, 1, 6, 0, xid, 0, 0x8000 if op == 1 else 0) + ip_b(ciaddr) + ip_b(yiaddr) + ip_b(siaddr) + \
        ip_b("0.0.0.0") + mac_b(chaddr) + bytes(10) + bytes(64) + bytes(128) + b"\x63\x82\x53\x63"
    body += bytes([53, 1, msgtype])
    for code, val in opts or []:
        body += bytes([code, len(val)]) + val
    body += b"\xff"
    if len(body) < 300:
        body += bytes(300 - len(body))
    return body


def ntp_msg(rng, mode):
    """NTPv4 client (3) or server (4) packet."""
    li_vn_mode = (0 << 6) | (4 << 3) | mode
    stratum = 0 if mode == 3 else 2
    ts = struct.pack("!II", 0xEB000000 + rng.randint(0, 0xFFFFFF), rng.randint(0, 0xFFFFFFFF))
    return struct.pack("!BBbb", li_vn_mode, stratum, 6 if mode == 3 else 3, -24 if mode == 4 else -23) + bytes(8) + \
        (b"\x0a\x0a\x00\x35" if mode == 4 else bytes(4)) + (ts if mode == 4 else bytes(8)) + bytes(8) + (ts if mode == 4 else bytes(8)) + ts


# --------------------------------------------------------------------------------------------- pcap
def pcap_bytes(frames, snaplen=262144):
    out = [struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, snaplen, 1)]
    for ts, data in frames:
        sec = int(ts)
        usec = int(round((ts - sec) * 1_000_000))
        if usec >= 1_000_000:
            sec, usec = sec + 1, usec - 1_000_000
        out.append(struct.pack("<IIII", sec, usec, len(data), len(data)) + data)
    return b"".join(out)


def write_pcap(path, frames):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(pcap_bytes(frames))
    os.replace(tmp, path)
    return path


def read_pcap(data):
    """Read a classic pcap (µs or ns, either byte order, Ethernet or Null/loopback link type). Returns (linktype, [(ts, bytes)])."""
    if len(data) < 24:
        raise ValueError("Not a pcap file (too short).")
    magic = data[:4]
    if magic == b"\xd4\xc3\xb2\xa1":
        e, ns = "<", False
    elif magic == b"\xa1\xb2\xc3\xd4":
        e, ns = ">", False
    elif magic == b"\x4d\x3c\xb2\xa1":
        e, ns = "<", True
    elif magic == b"\xa1\xb2\x3c\x4d":
        e, ns = ">", True
    elif magic == b"\x0a\x0d\x0d\x0a":
        return read_pcapng(data)
    else:
        raise ValueError("Not a pcap file.")
    linktype = struct.unpack(e + "I", data[20:24])[0]
    off, frames = 24, []
    while off + 16 <= len(data):
        sec, frac, incl, _orig = struct.unpack(e + "IIII", data[off:off + 16])
        off += 16
        frames.append((sec + frac / (1e9 if ns else 1e6), data[off:off + incl]))
        off += incl
    return linktype, frames


def read_pcapng(data):
    """Minimal pcapng reader (SHB / IDB / EPB / SPB) - what dumpcap writes by default."""
    frames, links, tsres = [], [], []
    off = 0
    e = "<"
    while off + 12 <= len(data):
        btype = struct.unpack(e + "I", data[off:off + 4])[0]
        if btype == 0x0A0D0D0A:
            bom = data[off + 8:off + 12]
            e = "<" if bom == b"\x4d\x3c\x2b\x1a" else ">"
        blen = struct.unpack(e + "I", data[off + 4:off + 8])[0]
        if blen < 12 or off + blen > len(data):
            break
        body = data[off + 8:off + blen - 4]
        if btype == 1:                      # interface description
            links.append(struct.unpack(e + "H", body[:2])[0])
            res = 6
            o = 8
            while o + 4 <= len(body):
                code, ln = struct.unpack(e + "HH", body[o:o + 4])
                if code == 0:
                    break
                if code == 9 and ln >= 1:
                    v = body[o + 4]
                    res = (v & 0x7F) if not v & 0x80 else -(v & 0x7F)
                o += 4 + ((ln + 3) // 4) * 4
            tsres.append(res)
        elif btype == 6:                    # enhanced packet
            iface, hi, lo, cap = struct.unpack(e + "IIII", body[:16])
            res = tsres[iface] if iface < len(tsres) else 6
            div = 10 ** res if res >= 0 else 2 ** (-res)
            frames.append((((hi << 32) | lo) / div, body[20:20 + cap]))
        elif btype == 3:                    # simple packet
            frames.append((0.0, body[4:]))
        off += blen
    return (links[0] if links else 1), frames


def to_ethernet(linktype, frames):
    """Loopback captures (Npcap 'Adapter for loopback traffic') use link type NULL (0): rewrap them as Ethernet."""
    if linktype == 1:
        return frames
    out = []
    lo = mac_for("127.0.0.1", "00:00:00")
    for ts, d in frames:
        if linktype == 0 and len(d) > 4:
            fam = struct.unpack("<I", d[:4])[0]
            if fam == 2:
                out.append((ts, ether(lo, lo, 0x0800, d[4:])))
        elif linktype in (101, 12, 228) and d[:1] and d[0] >> 4 == 4:   # raw IPv4
            out.append((ts, ether(lo, lo, 0x0800, d)))
    return out
