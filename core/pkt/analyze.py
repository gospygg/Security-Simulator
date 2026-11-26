"""Wireshark's analysis tools over a decoded capture: packet list, details + bytes, Follow Stream, Conversations,
Endpoints, Protocol Hierarchy, I/O graph, Export Objects, and "Apply as Filter"."""
import re
import time
from collections import OrderedDict

from . import dfilter as DF, dissect as D, fields as FD, net as N


class Cap:
    """One loaded capture: raw frames + decoded packets."""

    def __init__(self, frames, name="capture.pcap", decode_as=None):
        self.frames = frames
        self.name = name
        self.decode_as = dict(decode_as or {})
        self.pk = D.dissect(frames, self.decode_as)
        self.by_no = {p.no: p for p in self.pk}
        self.t0 = self.pk[0].ts if self.pk else 0.0
        self._filter_cache = OrderedDict()

    def redecode(self, decode_as):
        self.decode_as = dict(decode_as or {})
        self.pk = D.dissect(self.frames, self.decode_as)
        self.by_no = {p.no: p for p in self.pk}
        self._filter_cache.clear()

    # ---------------------------------------------------------------- packet list
    def match(self, flt):
        flt = (flt or "").strip()
        if flt in self._filter_cache:
            self._filter_cache.move_to_end(flt)
            return self._filter_cache[flt]
        nos = DF.apply(flt, self.pk)
        self._filter_cache[flt] = nos
        if len(self._filter_cache) > 30:
            self._filter_cache.popitem(last=False)
        return nos

    def row(self, p, tfmt="rel"):
        t = p.ts - self.t0 if tfmt == "rel" else p.ts
        return [p.no, round(t, 6), p.get("ip.src", p.src) if "ip" in p.fields else p.src, p.get("ip.dst", p.dst) if "ip" in p.fields else p.dst,
                p.proto, len(p.data), p.info, p.color]

    def rows(self, flt, offset=0, limit=400, tfmt="rel"):
        t = time.time()
        nos = self.match(flt)
        sel = nos[offset:offset + limit]
        return {"total": len(self.pk), "shown": len(nos), "offset": offset, "rows": [self.row(self.by_no[n], tfmt) for n in sel],
                "ms": round((time.time() - t) * 1000)}

    def detail(self, no):
        p = self.by_no.get(int(no))
        if not p:
            raise ValueError("No such packet.")
        return {"no": p.no, "tree": [n.js() for n in p.tree], "hex": p.data.hex(), "len": len(p.data),
                "stream": list(p.stream) if p.stream else None, "proto": p.proto}

    # ---------------------------------------------------------------- apply as filter
    def filter_for(self, no, field, idx=0):
        p = self.by_no.get(int(no))
        if not p or not FD.known(field):
            return field if FD.known(field) else None
        if FD.ftype(field) == "proto":
            return field
        vals = p.fields.get(field)
        if not vals:
            return field
        v = vals[min(int(idx), len(vals) - 1)]
        t = FD.ftype(field)
        if t == "bool":
            return f"{field} == {1 if v else 0}"
        if t in ("uint", "time"):
            if field in ("tcp.flags", "eth.type", "dns.flags", "dns.id", "ip.id", "dhcp.id"):
                return f"{field} == 0x{int(v):0{4 if field != 'dhcp.id' else 8}x}"
            return f"{field} == {v}"
        if t in ("ipv4", "ether"):
            return f"{field} == {v}"
        if t == "bytes":
            b = v if isinstance(v, bytes) else str(v).encode()
            return f"{field} == {':'.join(f'{x:02x}' for x in b[:64])}"
        s = str(v).replace("\\", "\\\\").replace('"', '\\"')
        return f'{field} == "{s}"'

    # ---------------------------------------------------------------- follow stream
    def follow(self, kind, sid):
        sid = int(sid)
        segs = [p for p in self.pk if p.stream == (kind, sid) and p.payload]
        if not segs:
            raise ValueError("That stream has no data to follow.")
        first = next(p for p in self.pk if p.stream == (kind, sid))
        a = (first.get("ip.src"), first.get(f"{kind}.srcport"))
        b = (first.get("ip.dst"), first.get(f"{kind}.dstport"))
        if kind == "tcp" and first.get("tcp.flags") == 0x12:
            a, b = b, a
        chunks, nbytes = [], [0, 0]
        for p in segs:
            d = 0 if (p.get("ip.src"), p.get(f"{kind}.srcport")) == a else 1
            nbytes[d] += len(p.payload)
            if chunks and chunks[-1]["d"] == d:
                chunks[-1]["data"] += p.payload
                chunks[-1]["pk"].append(p.no)
            else:
                chunks.append({"d": d, "data": p.payload, "pk": [p.no]})
        return {"kind": kind, "id": sid, "filter": f"{kind}.stream eq {sid}", "client": f"{a[0]}:{a[1]}", "server": f"{b[0]}:{b[1]}",
                "bytes": nbytes, "chunks": [{"d": c["d"], "text": _printable(c["data"]), "hex": c["data"][:4096].hex(), "pk": c["pk"][:50],
                                             "len": len(c["data"])} for c in chunks[:400]]}

    # ---------------------------------------------------------------- statistics
    def conversations(self, kind="ipv4", flt=""):
        nos = set(self.match(flt)) if flt else None
        conv = OrderedDict()
        for p in self.pk:
            if nos is not None and p.no not in nos:
                continue
            if kind == "ipv4":
                if "ip" not in p.fields:
                    continue
                a, b = p.get("ip.src"), p.get("ip.dst")
            elif kind == "eth":
                a, b = p.get("eth.src"), p.get("eth.dst")
            else:
                if kind not in p.fields:
                    continue
                a = f"{p.get('ip.src')}:{p.get(kind + '.srcport')}"
                b = f"{p.get('ip.dst')}:{p.get(kind + '.dstport')}"
            key = (a, b) if a <= b else (b, a)
            c = conv.get(key)
            if not c:
                c = conv[key] = {"a": key[0], "b": key[1], "packets": 0, "bytes": 0, "ab_pk": 0, "ab_bytes": 0, "ba_pk": 0, "ba_bytes": 0,
                                 "start": p.ts - self.t0, "end": p.ts - self.t0}
                if kind in ("tcp", "udp"):
                    c["stream"] = p.stream[1] if p.stream else None
            c["packets"] += 1
            c["bytes"] += len(p.data)
            c["end"] = p.ts - self.t0
            if a == key[0]:
                c["ab_pk"] += 1
                c["ab_bytes"] += len(p.data)
            else:
                c["ba_pk"] += 1
                c["ba_bytes"] += len(p.data)
        out = list(conv.values())
        for c in out:
            c["duration"] = round(c["end"] - c["start"], 4)
            c["start"] = round(c["start"], 4)
            del c["end"]
        out.sort(key=lambda c: -c["bytes"])
        return {"kind": kind, "rows": out[:2000], "count": len(out)}

    def endpoints(self, kind="ipv4", flt=""):
        nos = set(self.match(flt)) if flt else None
        ep = {}
        for p in self.pk:
            if nos is not None and p.no not in nos:
                continue
            if kind == "ipv4":
                if "ip" not in p.fields:
                    continue
                s, d = p.get("ip.src"), p.get("ip.dst")
            elif kind == "eth":
                s, d = p.get("eth.src"), p.get("eth.dst")
            else:
                if kind not in p.fields:
                    continue
                s, d = f"{p.get('ip.src')}:{p.get(kind + '.srcport')}", f"{p.get('ip.dst')}:{p.get(kind + '.dstport')}"
            for addr, tx in ((s, True), (d, False)):
                e = ep.setdefault(addr, {"addr": addr, "packets": 0, "bytes": 0, "tx_pk": 0, "tx_bytes": 0, "rx_pk": 0, "rx_bytes": 0})
                e["packets"] += 1
                e["bytes"] += len(p.data)
                e["tx_pk" if tx else "rx_pk"] += 1
                e["tx_bytes" if tx else "rx_bytes"] += len(p.data)
        out = sorted(ep.values(), key=lambda e: -e["packets"])
        return {"kind": kind, "rows": out[:2000], "count": len(out)}

    def hierarchy(self, flt=""):
        nos = set(self.match(flt)) if flt else None
        tree = {}
        total = 0
        for p in self.pk:
            if nos is not None and p.no not in nos:
                continue
            total += 1
            path = [x for x in p.get("frame.protocols", "").split(":") if x]
            node = tree
            for x in path:
                n = node.setdefault(x, {"_p": 0, "_b": 0})
                n["_p"] += 1
                n["_b"] += len(p.data)
                node = n

        def walk(node, depth):
            rows = []
            for k, v in sorted(((k, v) for k, v in node.items() if not k.startswith("_")), key=lambda kv: -kv[1]["_p"]):
                rows.append({"proto": k, "name": FD.PROTOCOLS.get(k, k), "depth": depth, "packets": v["_p"], "bytes": v["_b"],
                             "pct": round(100 * v["_p"] / total, 1) if total else 0})
                rows += walk(v, depth + 1)
            return rows
        return {"rows": walk(tree, 0), "total": total}

    def io(self, flt="", buckets=60):
        if not self.pk:
            return {"step": 1, "all": [], "match": []}
        span = max(1e-6, self.pk[-1].ts - self.t0)
        step = max(1, int(span / buckets) + 1) if span > buckets else max(0.01, round(span / buckets, 3))
        n = int(span / step) + 1
        allc, mc = [0] * n, [0] * n
        nos = set(self.match(flt)) if flt else set()
        for p in self.pk:
            i = min(n - 1, int((p.ts - self.t0) / step))
            allc[i] += 1
            if p.no in nos:
                mc[i] += 1
        return {"step": step, "all": allc, "match": mc if flt else []}

    def objects(self, kind="http"):
        out = []
        if kind == "ftp-data":
            streams = {}
            for p in self.pk:
                if "ftp-data" in p.fields and p.payload:
                    s = streams.setdefault(p.stream, {"no": p.no, "name": (p.get("ftp-data.command") or "unknown").split(" ", 1)[-1], "parts": [],
                                                      "host": p.get("ip.src")})
                    s["parts"].append(p.payload)
                    s["no"] = p.no
            for i, s in enumerate(streams.values()):
                body = b"".join(s["parts"])
                out.append({"id": i, "no": s["no"], "host": s["host"], "ctype": "FTP data", "size": len(body), "name": s["name"]})
            return {"kind": kind, "rows": out}
        for p in self.pk:
            if p.objects and p.objects["kind"] == kind:
                o = p.objects
                out.append({"id": p.no, "no": p.no, "host": o["host"], "ctype": o["ctype"], "size": o["size"], "name": o["name"]})
        return {"kind": kind, "rows": out}

    def object_bytes(self, kind, oid):
        if kind == "ftp-data":
            streams = {}
            for p in self.pk:
                if "ftp-data" in p.fields and p.payload:
                    s = streams.setdefault(p.stream, {"name": (p.get("ftp-data.command") or "unknown").split(" ", 1)[-1], "parts": []})
                    s["parts"].append(p.payload)
            s = list(streams.values())[int(oid)]
            return s["name"], b"".join(s["parts"])
        p = self.by_no[int(oid)]
        return p.objects["name"], p.objects["body"]

    def pcap(self):
        return N.pcap_bytes(self.frames)


def _printable(b):
    s = b.decode("latin-1")
    return re.sub(r"[^\x09\x0a\x0d\x20-\x7e]", ".", s)
