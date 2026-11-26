"""The in-game Autopsy: ingest an image (file system walk incl. deleted, hashing, file type identification, extension
mismatch, EXIF/GPS, Office/PDF metadata, Chrome history, e-mail, carving of unallocated space), then answer the views
the UI asks for: tree, file lists, content (hex/text/image), results, keyword search, timeline, hash sets, tags."""
import base64
import hashlib
import math
import re

from . import artifacts as A, fat as F

IMAGE_EXT = ("jpg", "jpeg", "png", "gif", "bmp", "heic")
DOC_EXT = ("doc", "docx", "xls", "xlsx", "ppt", "pptx", "pdf", "txt", "rtf", "csv", "odt")
GROUPS = {"Images": IMAGE_EXT, "Documents": DOC_EXT, "Executables": ("exe", "dll", "bat", "ps1", "scr", "msi"),
          "Archives": ("zip", "rar", "7z", "gz", "tar"), "Email": ("eml", "mbox", "pst", "msg"), "Databases": ("db", "sqlite", "sqlite3")}


def ext_of(name):
    return name.rsplit(".", 1)[1].lower() if "." in name else ""


def entropy(b):
    if not b:
        return 0.0
    counts = [0] * 256
    for x in b[:65536]:
        counts[x] += 1
    n = min(len(b), 65536)
    return round(-sum(c / n * math.log2(c / n) for c in counts if c), 2)


class Case:
    def __init__(self, image, name="evidence.dd"):
        self.img = image
        self.name = name
        self.fs = F.FatReader(image)
        self.files = []
        self.by_id = {}
        self.results = {k: [] for k in ("exif", "gps", "web_history", "web_downloads", "web_search", "email", "mismatch", "metadata", "encrypted")}
        self.hashsets = {}
        self.hits = {}
        self.md5 = hashlib.md5(image).hexdigest()
        self.sha256 = hashlib.sha256(image).hexdigest()
        self._ingest()

    # ------------------------------------------------------------------ ingest
    def _add(self, fid, path, name, data, deleted=False, carved=False, ent=None, is_dir=False):
        f = {"id": fid, "path": path, "name": name, "dir": is_dir, "deleted": deleted, "carved": carved, "size": len(data) if not is_dir else 0,
             "ctime": ent.ctime if ent else None, "mtime": ent.mtime if ent else None, "atime": ent.atime if ent else None,
             "parent": path.rsplit("/", 1)[0] or "/", "ext": ext_of(name)}
        if not is_dir:
            mime, label, _e = A.identify(data, name)
            f.update(md5=hashlib.md5(data).hexdigest(), sha256=hashlib.sha256(data).hexdigest(), mime=mime, type=label,
                     mismatch=A.mismatch(name, data) and not carved, entropy=entropy(data),
                     recoverable=(self.fs.recoverable(ent) if (ent and deleted) else True))
        self.files.append(f)
        self.by_id[fid] = f
        return f

    def _ingest(self):
        self._data = {}
        for e in self.fs.entries:
            data = b"" if e.is_dir else self.fs.content(e)
            fid = f"f{e.inode}"
            f = self._add(fid, e.path, e.name, data, e.deleted, False, e, e.is_dir)
            f["short"] = e.short
            f["attr"] = e.attr
            self._data[fid] = data
        # carving: unallocated runs
        n = 0
        self.unalloc_bytes = 0
        for start, count in self.fs.unallocated():
            self.unalloc_bytes += count * self.fs.csize
            blob = self.fs.cluster_bytes(start, count)
            if not blob.strip(b"\x00"):
                continue
            for off, kind, data in A.carve(blob):
                # skip things that are just a deleted file the file system still knows about
                clu = start + off // self.fs.csize
                if any(x["deleted"] and self.fs.entries and self._clu(x) == clu for x in self.files if not x["dir"]):
                    continue
                n += 1
                fid = f"c{n}"
                name = f"f{(self.fs.part_start + self.fs.data_start) + (clu - 2) * self.fs.spc:07d}.{kind}"
                f = self._add(fid, f"/$CarvedFiles/{name}", name, data, False, True)
                f["offset"] = self.fs.coff(clu) + off % self.fs.csize
                self._data[fid] = data
        # results
        for f in self.files:
            if f["dir"]:
                continue
            d = self._data[f["id"]]
            if f["mismatch"]:
                self.results["mismatch"].append({"file": f["id"], "path": f["path"], "ext": f["ext"], "actual": f["type"]})
            if f["mime"] == "image/jpeg":
                ex = A.parse_exif(d)
                if ex:
                    f["exif"] = ex
                    self.results["exif"].append({"file": f["id"], "path": f["path"], **ex})
                    if "lat" in ex:
                        self.results["gps"].append({"file": f["id"], "path": f["path"], "lat": ex["lat"], "lon": ex["lon"], "taken": ex["taken"]})
            if "officedocument" in f["mime"]:
                m = A.office_meta(d)
                if m:
                    f["meta"] = m
                    self.results["metadata"].append({"file": f["id"], "path": f["path"], **m})
            if f["mime"] == "application/pdf":
                m = A.pdf_meta(d)
                if m:
                    f["meta"] = m
                    self.results["metadata"].append({"file": f["id"], "path": f["path"], **m})
            if f["name"] == "History" and f["mime"] == "application/x-sqlite3":
                ch = A.parse_chrome(d)
                if ch:
                    for v in ch["visits"]:
                        self.results["web_history"].append({"file": f["id"], "browser": "Chrome", **v})
                    for v in ch["downloads"]:
                        self.results["web_downloads"].append({"file": f["id"], "browser": "Chrome", **v})
                    for v in ch["searches"]:
                        self.results["web_search"].append({"file": f["id"], "browser": "Chrome", **v})
            if f["mime"] == "message/rfc822" or f["ext"] in ("eml", "mbox") or (f["name"] in ("Inbox", "Sent", "Drafts") and b"\nSubject:" in d[:5000]):
                for m in A.parse_emails(d, not d.startswith((b"Received", b"From:", b"Return"))):
                    self.results["email"].append({"file": f["id"], "path": f["path"], **m})
            if f["entropy"] > 7.6 and f["size"] > 1024 and f["mime"] == "application/octet-stream":
                self.results["encrypted"].append({"file": f["id"], "path": f["path"], "entropy": f["entropy"]})

    def _clu(self, f):
        for e in self.fs.entries:
            if f"f{e.inode}" == f["id"]:
                return e.cluster
        return None

    def data(self, fid):
        return self._data[fid]

    # ------------------------------------------------------------------ views
    def volume(self):
        fi = self.fs.info()
        return {**fi, "md5": self.md5, "sha256": self.sha256, "name": self.name, "files": sum(1 for f in self.files if not f["dir"] and not f["deleted"] and not f["carved"]),
                "deleted": sum(1 for f in self.files if f["deleted"] and not f["dir"]), "carved": sum(1 for f in self.files if f["carved"]),
                "unallocated": self.unalloc_bytes}

    def children(self, path):
        path = path or "/"
        if path == "/":
            out = [f for f in self.files if f["parent"] == "/"]
            if any(f["carved"] for f in self.files):
                out.append({"id": "carved", "path": "/$CarvedFiles", "name": "$CarvedFiles", "dir": True, "deleted": False, "carved": True, "size": 0})
            return out
        if path == "/$CarvedFiles":
            return [f for f in self.files if f["carved"]]
        return [f for f in self.files if f["parent"] == path]

    def tree(self):
        dirs = [{"path": f["path"], "name": f["name"], "deleted": f["deleted"]} for f in self.files if f["dir"]]
        return dirs

    def view(self, kind, sub=""):
        fs = [f for f in self.files if not f["dir"]]
        if kind == "deleted":
            return [f for f in fs if f["deleted"]]
        if kind == "carved":
            return [f for f in fs if f["carved"]]
        if kind == "type":
            exts = GROUPS.get(sub, ())
            return [f for f in fs if f["ext"] in exts]
        if kind == "mime":
            return [f for f in fs if f["mime"] == sub]
        if kind == "size":
            lim = {"1MB+": 1 << 20, "100KB+": 100 << 10}.get(sub, 0)
            return [f for f in fs if f["size"] >= lim]
        if kind == "all":
            return fs
        return []

    def counts(self):
        fs = [f for f in self.files if not f["dir"]]
        out = {g: sum(1 for f in fs if f["ext"] in e) for g, e in GROUPS.items()}
        out["Deleted"] = sum(1 for f in fs if f["deleted"])
        out["Carved"] = sum(1 for f in fs if f["carved"])
        mimes = {}
        for f in fs:
            mimes[f["mime"]] = mimes.get(f["mime"], 0) + 1
        return {"groups": out, "mimes": mimes, "results": {k: len(v) for k, v in self.results.items()},
                "hashsets": {k: len(v) for k, v in self.hits.items()}}

    def content(self, fid, mode="hex", offset=0):
        f = self.by_id[fid]
        d = self._data[fid]
        out = {"file": {k: v for k, v in f.items() if k not in ("exif", "meta")}, "exif": f.get("exif"), "meta": f.get("meta")}
        if mode == "hex":
            chunk = d[offset:offset + 4096]
            out["hex"] = chunk.hex()
            out["offset"] = offset
        elif mode == "text":
            t = A.text_of(f["name"], d)
            out["text"] = t[:60000]
        elif mode == "strings":
            out["text"] = "\n".join(s.decode() for s in re.findall(rb"[\x20-\x7e]{4,}", d[:500000]))[:60000]
        elif mode == "app":
            if f["mime"] in ("image/jpeg", "image/png", "image/gif"):
                out["image"] = f"data:{f['mime']};base64," + base64.b64encode(d).decode()
            elif "officedocument" in f["mime"] or f["mime"] in ("application/pdf",) or f["mime"].startswith("text/") or f["mime"] == "message/rfc822":
                out["text"] = A.text_of(f["name"], d)[:60000]
            elif f["mime"] == "application/x-sqlite3":
                out["sqlite"] = A.parse_chrome(d) or {}
        return out

    # ------------------------------------------------------------------ search
    def keyword(self, q, mode="substring"):
        q = str(q)
        if not q.strip():
            raise ValueError("Type something to search for.")
        if mode == "regex":
            try:
                rx = re.compile(q, re.I)
            except re.error as e:
                raise ValueError(f"That regular expression is broken: {e}")
        elif mode == "exact":
            rx = re.compile(r"(?<![A-Za-z0-9])" + re.escape(q) + r"(?![A-Za-z0-9])", re.I)
        else:
            rx = re.compile(re.escape(q), re.I)
        hits = []
        for f in self.files:
            if f["dir"]:
                continue
            text = A.text_of(f["name"], self._data[f["id"]])
            found = [m.group(0) for m in rx.finditer(text)][:500]
            if found:
                i = rx.search(text).start()
                hits.append({"file": f["id"], "path": f["path"], "count": len(found), "unique": sorted(set(x.upper() for x in found))[:50],
                             "preview": text[max(0, i - 60):i + 100].replace("\n", " ")})
        self.hits[f"Keyword: {q}"] = [h["file"] for h in hits]
        allu = sorted({u for h in hits for u in h["unique"]})
        return {"query": q, "mode": mode, "files": hits, "total": sum(h["count"] for h in hits), "unique": allu}

    def add_hashset(self, name, text):
        md5s = {m.lower() for m in re.findall(r"\b[0-9a-fA-F]{32}\b", text or "")}
        if not md5s:
            raise ValueError("No MD5 hashes found in that list.")
        self.hashsets[name] = md5s
        hits = [f["id"] for f in self.files if not f["dir"] and f.get("md5") in md5s]
        self.hits[f"Hashset: {name}"] = hits
        return {"name": name, "hashes": len(md5s), "hits": [{"file": h, "path": self.by_id[h]["path"], "md5": self.by_id[h]["md5"],
                                                              "deleted": self.by_id[h]["deleted"]} for h in hits]}

    def timeline(self, day=None):
        ev = []
        for f in self.files:
            if f["dir"] or f["carved"]:
                continue
            for k, lab in (("ctime", "Created"), ("mtime", "Modified"), ("atime", "Accessed")):
                if f.get(k):
                    ev.append({"t": f[k], "what": lab, "src": "File system", "desc": f["path"], "file": f["id"], "deleted": f["deleted"]})
        for x in self.results["exif"]:
            if x.get("taken"):
                try:
                    import calendar
                    import time as _t
                    t = calendar.timegm(_t.strptime(x["taken"], "%Y:%m:%d %H:%M:%S"))
                    ev.append({"t": t, "what": "Photo taken", "src": "EXIF", "desc": x["path"], "file": x["file"]})
                except ValueError:
                    pass
        for x in self.results["web_history"]:
            ev.append({"t": x["time"], "what": "Web visit", "src": "Chrome", "desc": x["url"], "file": x["file"]})
        for x in self.results["web_downloads"]:
            ev.append({"t": x["time"], "what": "Download", "src": "Chrome", "desc": x["path"], "file": x["file"]})
        for x in self.results["email"]:
            if x.get("time"):
                ev.append({"t": x["time"], "what": "E-mail", "src": "Mail", "desc": f"{x['from']} - {x['subject']}", "file": x["file"]})
        ev.sort(key=lambda e: e["t"])
        days = {}
        for e in ev:
            dd = A.ts_str(e["t"])[:10]
            days[dd] = days.get(dd, 0) + 1
        if day:
            ev = [e for e in ev if A.ts_str(e["t"]).startswith(day)]
        for e in ev:
            e["ts"] = A.ts_str(e["t"])
        return {"events": ev[:3000], "days": days}

    def object_info(self, fid):
        f = self.by_id[fid]
        return {"name": f["name"], "md5": f.get("md5"), "sha256": f.get("sha256"), "size": f["size"], "head": self._data[fid][:16].hex(" ")}
