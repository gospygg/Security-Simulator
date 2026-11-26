"""A real FAT16 disk image, written and read in pure Python.

Writer: MBR + one FAT16 partition, directories, long file names (LFN), timestamps, deleted files (0xE5 entries with the
FAT chain freed but the data left in place - exactly what happens when Windows deletes from a USB stick), and data
dropped straight into unallocated space (only file carving finds it). The result opens in Autopsy / The Sleuth Kit.

Reader: the same logic The Sleuth Kit uses - walk the directory tree including deleted entries, recover deleted
content by assuming contiguous clusters, and list unallocated clusters for carving.
"""
import struct
import time

SECTOR = 512


# ------------------------------------------------------------------------------------------------ time helpers
def fat_dt(t):
    g = time.gmtime(t)          # images record "local" time; the cases treat it as the device's local time
    d = ((g.tm_year - 1980) << 9) | (g.tm_mon << 5) | g.tm_mday
    tm = (g.tm_hour << 11) | (g.tm_min << 5) | (g.tm_sec // 2)
    return d, tm, (g.tm_sec % 2) * 100


def from_fat(d, tm=0, tenth=0):
    if not d:
        return None
    y, mo, da = 1980 + (d >> 9), (d >> 5) & 0xF, d & 0x1F
    h, mi, s = tm >> 11, (tm >> 5) & 0x3F, (tm & 0x1F) * 2
    if not (1 <= mo <= 12 and 1 <= da <= 31):
        return None
    try:
        import calendar
        return calendar.timegm((y, mo, da, h, mi, s, 0, 0, 0)) + tenth / 100.0
    except (ValueError, OverflowError):
        return None


# ------------------------------------------------------------------------------------------------ 8.3 names
VALID = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!#$%&'()-@^_`{}~")


def is_83(name):
    if name.count(".") > 1 or name != name.upper():
        return False
    base, _, ext = name.partition(".")
    return 0 < len(base) <= 8 and len(ext) <= 3 and all(c in VALID for c in base + ext)


def _clean(s):
    return "".join(c if c in VALID else "_" for c in s.upper().replace(" ", "").replace(".", ""))


def lfn_checksum(sfn11):
    s = 0
    for b in sfn11:
        s = (((s & 1) << 7) + (s >> 1) + b) & 0xFF
    return s


class Node:
    def __init__(self, name, is_dir, parent=None):
        self.name, self.is_dir, self.parent = name, is_dir, parent
        self.children = []
        self.data = b""
        self.cluster = 0
        self.ctime = self.mtime = self.atime = 0
        self.deleted = False
        self.sfn = None
        self.attr = 0x10 if is_dir else 0x20


# ------------------------------------------------------------------------------------------------ writer
class FatWriter:
    def __init__(self, size_mb=32, label="EVIDENCE", serial=0x1A2B3C4D, oem=b"MSDOS5.0", spc=4, part_start=2048):
        self.part_start = part_start
        self.total = size_mb * 1024 * 1024 // SECTOR
        self.psecs = self.total - part_start
        self.spc = spc
        self.reserved = 4
        self.nfats = 2
        self.root_entries = 512
        self.root_secs = self.root_entries * 32 // SECTOR
        # solve FAT size
        fs = 1
        while True:
            data = self.psecs - self.reserved - self.nfats * fs - self.root_secs
            clusters = data // spc
            need = ((clusters + 2) * 2 + SECTOR - 1) // SECTOR
            if need <= fs:
                break
            fs = need
        self.fat_secs = fs
        self.nclusters = clusters
        if not 4085 <= clusters < 65525:
            raise ValueError("Image size gives a non-FAT16 cluster count.")
        self.data_start = self.reserved + self.nfats * fs + self.root_secs      # partition-relative sector
        self.csize = spc * SECTOR
        self.fat = [0] * (clusters + 2)
        self.fat[0], self.fat[1] = 0xFFF8, 0xFFFF
        self.img = bytearray(self.total * SECTOR)
        self.label, self.serial, self.oem = label.upper()[:11], serial, oem
        self.root = Node("", True)
        self.next_free = 2

    # ---- clusters
    def _coff(self, c):
        return (self.part_start + self.data_start + (c - 2) * self.spc) * SECTOR

    def alloc(self, n, contiguous=True):
        """Allocate n clusters next-fit (a fresh USB stick fills front to back, so files end up contiguous)."""
        top = self.nclusters + 2
        order = list(range(self.next_free, top)) + list(range(2, self.next_free))
        out = []
        for c in order:
            if self.fat[c] == 0:
                if contiguous and out and c != out[-1] + 1:
                    out = []
                out.append(c)
                if len(out) == n:
                    break
            elif contiguous:
                out = []
        if len(out) < n:
            raise ValueError("Image full.")
        for a, b in zip(out, out[1:]):
            self.fat[a] = b
        self.fat[out[-1]] = 0xFFFF
        self.next_free = out[-1] + 1 if out[-1] + 1 < top else 2
        return out

    def write_clusters(self, clusters, data):
        for i, c in enumerate(clusters):
            chunk = data[i * self.csize:(i + 1) * self.csize]
            o = self._coff(c)
            self.img[o:o + len(chunk)] = chunk

    def raw_unallocated(self, data, skip=0):
        """Drop bytes into free clusters with no directory entry (an old, overwritten file system's leftovers)."""
        n = max(1, (len(data) + self.csize - 1) // self.csize)
        self.next_free += skip
        cl = self.alloc(n)
        self.write_clusters(cl, data)
        for c in cl:
            self.fat[c] = 0                 # leave them unallocated
        return cl

    # ---- tree
    def _find(self, path, create_dirs=True, t=None):
        node = self.root
        parts = [p for p in path.replace("\\", "/").split("/") if p]
        for p in parts[:-1]:
            nxt = next((c for c in node.children if c.name.lower() == p.lower() and c.is_dir and not c.deleted), None)
            if not nxt:
                if not create_dirs:
                    raise KeyError(path)
                nxt = self.mkdir("/".join(parts[:parts.index(p) + 1]), t or time.time())
            node = nxt
        return node, parts[-1]

    def mkdir(self, path, t):
        parent, name = self._find(path, True, t)
        ex = next((c for c in parent.children if c.name.lower() == name.lower() and not c.deleted), None)
        if ex:
            return ex
        n = Node(name, True, parent)
        n.ctime = n.mtime = n.atime = t
        n.cluster = self.alloc(1)[0]
        parent.children.append(n)
        return n

    def add(self, path, data, ctime, mtime=None, atime=None, hidden=False, readonly=False):
        parent, name = self._find(path, True, ctime)
        n = Node(name, False, parent)
        n.data = bytes(data)
        n.ctime, n.mtime, n.atime = ctime, mtime or ctime, atime or (mtime or ctime)
        if hidden:
            n.attr |= 0x02
        if readonly:
            n.attr |= 0x01
        if n.data:
            cl = self.alloc((len(n.data) + self.csize - 1) // self.csize)
            n.cluster = cl[0]
            self.write_clusters(cl, n.data)
        parent.children.append(n)
        return n

    def delete(self, path):
        parent, name = self._find(path, False)
        n = next(c for c in parent.children if c.name.lower() == name.lower() and not c.deleted)
        n.deleted = True
        c = n.cluster
        while c and 2 <= c < 0xFFF8:          # free the chain; the bytes stay where they are
            nxt = self.fat[c]
            self.fat[c] = 0
            c = nxt
        return n

    # ---- directory entries
    def _sfn_for(self, node, used):
        if is_83(node.name):
            base, _, ext = node.name.partition(".")
            sfn = (base.ljust(8) + ext.ljust(3)).encode()
            if sfn not in used:
                return sfn, False
        base, _, ext = node.name.rpartition(".") if "." in node.name.strip(".") else (node.name, "", "")
        b, e = _clean(base) or "FILE", _clean(ext)[:3]
        for i in range(1, 99999):
            tail = f"~{i}"
            sfn = ((b[:8 - len(tail)] + tail).ljust(8) + e.ljust(3)).encode()
            if sfn not in used:
                return sfn, True
        raise ValueError("name clash")

    def _entry(self, sfn, node, cluster, size):
        cd, ct, cten = fat_dt(node.ctime)
        md, mt, _ = fat_dt(node.mtime)
        ad, _, _ = fat_dt(node.atime)
        e = struct.pack("<11sBBBHHHHHHHI", sfn, node.attr, 0, cten, ct, cd, ad, 0, mt, md, cluster, size)
        return e

    def _lfn_entries(self, name, chk):
        u = name.encode("utf-16-le")
        chars = [u[i:i + 2] for i in range(0, len(u), 2)]
        if len(chars) % 13:
            chars.append(b"\x00\x00")
        while len(chars) % 13:
            chars.append(b"\xff\xff")
        parts = [chars[i:i + 13] for i in range(0, len(chars), 13)]
        out = []
        for i, p in enumerate(parts, 1):
            seq = i | (0x40 if i == len(parts) else 0)
            e = bytes([seq]) + b"".join(p[0:5]) + bytes([0x0F, 0, chk]) + b"".join(p[5:11]) + b"\x00\x00" + b"".join(p[11:13])
            out.append(e)
        return list(reversed(out))

    def _dir_bytes(self, node):
        entries = []
        if node is self.root:
            vol = struct.pack("<11sBBBHHHHHHHI", self.label.ljust(11).encode(), 0x08, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
            entries.append(vol)
        else:
            entries.append(self._entry(b".          ", node, node.cluster, 0))
            pc = node.parent.cluster if node.parent is not self.root else 0
            entries.append(self._entry(b"..         ", node.parent if node.parent is not self.root else node, pc, 0))
        used = set()
        for ch in node.children:
            sfn, needs = self._sfn_for(ch, used)
            used.add(sfn)
            ch.sfn = sfn
            lfn = self._lfn_entries(ch.name, lfn_checksum(sfn)) if needs else []
            e = self._entry(sfn, ch, ch.cluster, 0 if ch.is_dir else len(ch.data))
            if ch.deleted:
                lfn = [b"\xe5" + x[1:] for x in lfn]
                e = b"\xe5" + e[1:]
            entries += lfn + [e]
        return b"".join(entries)

    def _write_dirs(self, node):
        raw = self._dir_bytes(node)
        if node is self.root:
            if len(raw) > self.root_entries * 32:
                raise ValueError("Too many entries in the root folder.")
            o = (self.part_start + self.reserved + self.nfats * self.fat_secs) * SECTOR
            self.img[o:o + len(raw)] = raw
        else:
            need = max(1, (len(raw) + self.csize - 1) // self.csize)
            chain = [node.cluster]
            while len(chain) < need:
                extra = self.alloc(1, contiguous=False)[0]
                self.fat[chain[-1]] = extra
                chain.append(extra)
            if not node.deleted:
                self.fat[chain[-1]] = 0xFFFF
            self.write_clusters(chain, raw + b"\x00" * (need * self.csize - len(raw)))
        for ch in node.children:
            if ch.is_dir:
                self._write_dirs(ch)

    def finalize(self):
        self._write_dirs(self.root)
        # boot sector
        p = self.part_start * SECTOR
        total16 = self.psecs if self.psecs < 65536 else 0
        total32 = 0 if total16 else self.psecs
        bs = struct.pack("<3s8sHBHBHHBHHHII", b"\xeb\x3c\x90", self.oem, SECTOR, self.spc, self.reserved, self.nfats, self.root_entries,
                         total16, 0xF8, self.fat_secs, 63, 255, self.part_start, total32)
        bs += struct.pack("<BBBI11s8s", 0x80, 0, 0x29, self.serial, self.label.ljust(11).encode(), b"FAT16   ")
        bs = bs.ljust(510, b"\x00") + b"\x55\xaa"
        self.img[p:p + 512] = bs
        # FATs
        fatb = b"".join(struct.pack("<H", v & 0xFFFF) for v in self.fat)
        for i in range(self.nfats):
            o = (self.part_start + self.reserved + i * self.fat_secs) * SECTOR
            self.img[o:o + len(fatb)] = fatb
        # MBR
        mbr = bytearray(512)
        mbr[440:444] = struct.pack("<I", self.serial ^ 0x5A5A5A5A)
        pe = struct.pack("<B3sB3sII", 0x00, b"\x20\x21\x00", 0x06, b"\xfe\xff\xff", self.part_start, self.psecs)
        mbr[446:462] = pe
        mbr[510:512] = b"\x55\xaa"
        self.img[0:512] = mbr
        return bytes(self.img)


# ------------------------------------------------------------------------------------------------ reader
class Entry:
    __slots__ = ("path", "name", "short", "is_dir", "deleted", "size", "cluster", "ctime", "mtime", "atime", "attr", "inode", "meta_off", "parent")

    def js(self):
        return {"path": self.path, "name": self.name, "short": self.short, "dir": self.is_dir, "deleted": self.deleted, "size": self.size,
                "cluster": self.cluster, "ctime": self.ctime, "mtime": self.mtime, "atime": self.atime, "attr": self.attr, "inode": self.inode}


class FatReader:
    def __init__(self, img):
        self.img = img
        if img[510:512] != b"\x55\xaa":
            raise ValueError("No boot signature - not a disk image Packet... er, the Forensics lab can read.")
        ptype = img[446 + 4]
        self.part_start = struct.unpack("<I", img[446 + 8:446 + 12])[0] if ptype in (0x04, 0x06, 0x0E, 0x0B, 0x0C) else 0
        self.part_sectors = struct.unpack("<I", img[446 + 12:446 + 16])[0] if self.part_start else len(img) // SECTOR
        p = self.part_start * SECTOR
        bs = img[p:p + 512]
        self.oem = bs[3:11].decode("latin-1").strip()
        self.bps, self.spc, self.reserved, self.nfats, self.root_entries = struct.unpack("<HBHBH", bs[11:19])
        self.fat_secs = struct.unpack("<H", bs[22:24])[0]
        self.serial = struct.unpack("<I", bs[39:43])[0]
        self.label = bs[43:54].decode("latin-1").strip()
        self.fstype = bs[54:62].decode("latin-1").strip()
        self.root_secs = self.root_entries * 32 // SECTOR
        self.data_start = self.reserved + self.nfats * self.fat_secs + self.root_secs
        self.csize = self.spc * SECTOR
        fo = (self.part_start + self.reserved) * SECTOR
        raw = img[fo:fo + self.fat_secs * SECTOR]
        self.fat = list(struct.unpack(f"<{len(raw) // 2}H", raw))
        data_secs = self.part_sectors - self.data_start
        self.nclusters = data_secs // self.spc
        self.entries = []
        self._inode = 2
        self.vol_label = self.label
        self._walk(None, "", set())

    def coff(self, c):
        return (self.part_start + self.data_start + (c - 2) * self.spc) * SECTOR

    def chain(self, c, limit=70000):
        out = []
        while 2 <= c < 0xFFF8 and len(out) < limit:
            out.append(c)
            c = self.fat[c] if c < len(self.fat) else 0
            if c == 0:
                break
        return out

    def _dir_raw(self, cluster):
        if cluster is None:
            o = (self.part_start + self.reserved + self.nfats * self.fat_secs) * SECTOR
            return self.img[o:o + self.root_secs * SECTOR], o
        cl = self.chain(cluster) or [cluster]
        return b"".join(self.img[self.coff(c):self.coff(c) + self.csize] for c in cl), self.coff(cl[0])

    def _walk(self, cluster, path, seen, deleted_parent=False):
        raw, base_off = self._dir_raw(cluster)
        lfn = []
        for i in range(0, len(raw), 32):
            e = raw[i:i + 32]
            first = e[0]
            if first == 0x00:
                break
            attr = e[11]
            if attr == 0x0F:
                lfn.append(e)
                continue
            if attr & 0x08:
                if cluster is None and first != 0xE5:
                    self.vol_label = e[:11].decode("latin-1").strip()
                lfn = []
                continue
            deleted = first == 0xE5
            sfn = e[:11]
            name83 = (sfn[:8].decode("latin-1").strip() + ("." + sfn[8:].decode("latin-1").strip() if sfn[8:].strip() else ""))
            if deleted:
                name83 = "_" + name83[1:]
            long_name = None
            if lfn:
                chk = lfn_checksum(b"\xe5" + sfn[1:]) if deleted else lfn_checksum(sfn)
                if all(x[13] == chk for x in lfn) or deleted:
                    chars = b""
                    for x in reversed(lfn):
                        chars += x[1:11] + x[14:26] + x[28:32]
                    long_name = chars.decode("utf-16-le", "replace").split("\x00")[0].replace("￿", "")
            lfn = []
            if name83 in (".", ".."):
                continue
            ctenth, ct, cd, ad, _hi, mt, md, cl, size = struct.unpack("<BHHHHHHHI", e[13:32])
            ent = Entry()
            ent.name = long_name or name83
            if deleted and not long_name:
                ent.name = name83
            ent.short = name83
            ent.is_dir = bool(attr & 0x10)
            ent.deleted = deleted or deleted_parent
            ent.size = size
            ent.cluster = cl
            ent.ctime, ent.mtime, ent.atime = from_fat(cd, ct, ctenth), from_fat(md, mt), from_fat(ad)
            ent.attr = attr
            ent.inode = self._inode
            self._inode += 1
            ent.meta_off = base_off + i
            ent.path = path + "/" + ent.name
            ent.parent = path or "/"
            self.entries.append(ent)
            if ent.is_dir and cl and cl not in seen and not (deleted and self.fat[cl] != 0 and False):
                seen.add(cl)
                self._walk(cl, ent.path, seen, ent.deleted)

    def content(self, ent):
        if ent.is_dir or not ent.size:
            return b""
        if not ent.deleted:
            cl = self.chain(ent.cluster)
        else:
            n = (ent.size + self.csize - 1) // self.csize
            cl = list(range(ent.cluster, ent.cluster + n))     # TSK's assumption for deleted FAT files: contiguous
        data = b"".join(self.img[self.coff(c):self.coff(c) + self.csize] for c in cl)
        return data[:ent.size]

    def recoverable(self, ent):
        """Is the deleted file's data still intact (none of its clusters reused by a live file)?"""
        if not ent.deleted or not ent.cluster:
            return True
        n = (ent.size + self.csize - 1) // self.csize
        return all(self.fat[c] == 0 for c in range(ent.cluster, ent.cluster + n) if c < len(self.fat))

    def unallocated(self):
        """Runs of free clusters (start, count)."""
        runs, start = [], None
        for c in range(2, self.nclusters + 2):
            free = self.fat[c] == 0 if c < len(self.fat) else True
            if free and start is None:
                start = c
            elif not free and start is not None:
                runs.append((start, c - start))
                start = None
        if start is not None:
            runs.append((start, self.nclusters + 2 - start))
        return runs

    def cluster_bytes(self, start, count):
        return self.img[self.coff(start):self.coff(start) + count * self.csize]

    def info(self):
        return {"oem": self.oem, "label": self.vol_label, "serial": f"{self.serial >> 16:04X}-{self.serial & 0xFFFF:04X}", "fs": self.fstype,
                "cluster_size": self.csize, "clusters": self.nclusters, "partition_start": self.part_start, "partition_sectors": self.part_sectors,
                "image_size": len(self.img), "sector_size": SECTOR}
