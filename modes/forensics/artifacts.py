"""Builders AND parsers for the artifacts inside evidence images - real formats the real tools read:
JPEG + EXIF (camera, time, GPS), Chrome 'History' (SQLite), email (.eml / mbox), .docx / .xlsx (Office Open XML with
author metadata), PDF with an Info dictionary, ZIP. Plus file-signature identification and carving."""
import base64
import email
import email.policy
import hashlib
import io
import os
import re
import sqlite3
import struct
import tempfile
import time
import zipfile
from email.message import EmailMessage
from email.utils import format_datetime, parsedate_to_datetime
from datetime import datetime, timezone

from . import pics


def ts_str(t):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(t)) if t else ""


# =============================================================================================== JPEG / EXIF
def _rational(v, den=1):
    return (int(round(v * den)), den)


def _ifd(entries, base_off, next_off=0):
    """entries: list of (tag, type, count, value-bytes). Returns IFD bytes + data area, laid out at base_off (TIFF offset)."""
    n = len(entries)
    head = struct.pack("<H", n)
    data = b""
    data_off = base_off + 2 + 12 * n + 4
    body = b""
    for tag, typ, count, val in sorted(entries, key=lambda e: e[0]):
        if len(val) <= 4:
            body += struct.pack("<HHI", tag, typ, count) + val.ljust(4, b"\0")
        else:
            body += struct.pack("<HHII", tag, typ, count, data_off + len(data))
            data += val
            if len(data) % 2:
                data += b"\0"
    return head + body + struct.pack("<I", next_off) + data


def _ascii(s):
    b = s.encode() + b"\0"
    return (2, len(b), b)


def _rat3(deg):
    d = int(deg)
    m = int((deg - d) * 60)
    s = (deg - d - m / 60) * 3600
    return b"".join(struct.pack("<II", *x) for x in ((d, 1), (m, 1), _rational(s, 100)))


def exif_jpeg(pic, make="Apple", model="iPhone 13", taken=None, lat=None, lon=None, software=None, artist=None):
    """A JPEG with a real EXIF block (IFD0 + Exif IFD + GPS IFD)."""
    jpg = pics.jpeg(pic) if isinstance(pic, str) else pic
    dt = time.strftime("%Y:%m:%d %H:%M:%S", time.gmtime(taken or 0))
    ifd0 = [(0x010F, *_ascii(make)), (0x0110, *_ascii(model)), (0x0112, 3, 1, struct.pack("<H", 1)), (0x0132, *_ascii(dt))]
    if software:
        ifd0.append((0x0131, *_ascii(software)))
    if artist:
        ifd0.append((0x013B, *_ascii(artist)))
    # layout: TIFF header (8) + IFD0, then Exif IFD, then GPS IFD
    exif = [(0x9003, *_ascii(dt)), (0x9004, *_ascii(dt))]
    gps = None
    if lat is not None:
        gps = [(0x0000, 1, 4, b"\x02\x02\x00\x00"), (0x0001, 2, 2, (b"N" if lat >= 0 else b"S") + b"\0"), (0x0002, 5, 3, _rat3(abs(lat))),
               (0x0003, 2, 2, (b"E" if lon >= 0 else b"W") + b"\0"), (0x0004, 5, 3, _rat3(abs(lon)))]
    # two passes to know sizes
    ifd0_full = ifd0 + [(0x8769, 4, 1, b"\0\0\0\0")] + ([(0x8825, 4, 1, b"\0\0\0\0")] if gps else [])
    size0 = len(_ifd(ifd0_full, 8))
    exif_off = 8 + size0
    exif_b = _ifd(exif, exif_off)
    gps_off = exif_off + len(exif_b)
    ifd0_full = ifd0 + [(0x8769, 4, 1, struct.pack("<I", exif_off))] + ([(0x8825, 4, 1, struct.pack("<I", gps_off))] if gps else [])
    tiff = b"II*\x00" + struct.pack("<I", 8) + _ifd(ifd0_full, 8) + exif_b + (_ifd(gps, gps_off) if gps else b"")
    app1 = b"Exif\x00\x00" + tiff
    seg = b"\xff\xe1" + struct.pack(">H", len(app1) + 2) + app1
    # drop the JFIF APP0 so EXIF is the first segment, as cameras write it
    body = jpg[2:]
    if body[:2] == b"\xff\xe0":
        body = body[2 + struct.unpack(">H", body[2:4])[0]:]
    return b"\xff\xd8" + seg + body


def parse_exif(data):
    """Returns dict with make, model, taken, software, artist, lat, lon - or {} if no EXIF."""
    if data[:2] != b"\xff\xd8":
        return {}
    i = 2
    while i + 4 < len(data):
        if data[i] != 0xFF:
            return {}
        marker = data[i + 1]
        ln = struct.unpack(">H", data[i + 2:i + 4])[0]
        if marker == 0xE1 and data[i + 4:i + 10] == b"Exif\x00\x00":
            return _tiff(data[i + 10:i + 2 + ln])
        if marker == 0xDA:
            return {}
        i += 2 + ln
    return {}


def _tiff(t):
    e = "<" if t[:2] == b"II" else ">"

    def ifd(off):
        out = {}
        if off + 2 > len(t):
            return out
        n = struct.unpack(e + "H", t[off:off + 2])[0]
        for k in range(n):
            p = off + 2 + 12 * k
            tag, typ, cnt = struct.unpack(e + "HHI", t[p:p + 8])
            size = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1}.get(typ, 1) * cnt
            vo = p + 8 if size <= 4 else struct.unpack(e + "I", t[p + 8:p + 12])[0]
            raw = t[vo:vo + size]
            if typ == 2:
                val = raw.split(b"\0")[0].decode("latin-1")
            elif typ == 3:
                val = struct.unpack(e + "H", raw[:2])[0]
            elif typ == 4:
                val = struct.unpack(e + "I", raw[:4])[0]
            elif typ == 5:
                val = [struct.unpack(e + "II", raw[j:j + 8]) for j in range(0, len(raw), 8)]
            else:
                val = raw
            out[tag] = val
        return out
    try:
        i0 = ifd(struct.unpack(e + "I", t[4:8])[0])
        ex = ifd(i0[0x8769]) if 0x8769 in i0 else {}
        gp = ifd(i0[0x8825]) if 0x8825 in i0 else {}
    except (struct.error, KeyError, TypeError):
        return {}
    out = {"make": i0.get(0x010F, ""), "model": i0.get(0x0110, ""), "software": i0.get(0x0131, ""), "artist": i0.get(0x013B, ""),
           "taken": ex.get(0x9003) or i0.get(0x0132, "")}

    def deg(v):
        return sum(a / b / m for (a, b), m in zip(v, (1, 60, 3600)) if b)
    if 2 in gp and 4 in gp:
        lat = deg(gp[2]) * (-1 if gp.get(1, "N").startswith("S") else 1)
        lon = deg(gp[4]) * (-1 if gp.get(3, "E").startswith("W") else 1)
        out["lat"], out["lon"] = round(lat, 6), round(lon, 6)
    return out


# =============================================================================================== Chrome History
WEBKIT_EPOCH = 11644473600


def webkit(t):
    return int((t + WEBKIT_EPOCH) * 1_000_000)


def from_webkit(v):
    return v / 1_000_000 - WEBKIT_EPOCH if v else None


CHROME_SCHEMA = """
CREATE TABLE meta(key LONGVARCHAR NOT NULL UNIQUE PRIMARY KEY, value LONGVARCHAR);
CREATE TABLE urls(id INTEGER PRIMARY KEY AUTOINCREMENT, url LONGVARCHAR, title LONGVARCHAR, visit_count INTEGER DEFAULT 0 NOT NULL,
  typed_count INTEGER DEFAULT 0 NOT NULL, last_visit_time INTEGER NOT NULL, hidden INTEGER DEFAULT 0 NOT NULL);
CREATE TABLE visits(id INTEGER PRIMARY KEY AUTOINCREMENT, url INTEGER NOT NULL, visit_time INTEGER NOT NULL, from_visit INTEGER,
  transition INTEGER DEFAULT 0 NOT NULL, segment_id INTEGER, visit_duration INTEGER DEFAULT 0 NOT NULL, incremented_omnibox_typed_score BOOLEAN DEFAULT FALSE NOT NULL,
  opener_visit INTEGER, originator_cache_guid TEXT, originator_visit_id INTEGER, originator_from_visit INTEGER, originator_opener_visit INTEGER,
  is_known_to_sync BOOLEAN DEFAULT FALSE NOT NULL, consider_for_ntp_most_visited BOOLEAN DEFAULT FALSE NOT NULL, external_referrer_url TEXT, visited_link_id INTEGER);
CREATE TABLE keyword_search_terms(keyword_id INTEGER NOT NULL, url_id INTEGER NOT NULL, term LONGVARCHAR NOT NULL, normalized_term LONGVARCHAR NOT NULL);
CREATE TABLE downloads(id INTEGER PRIMARY KEY, guid VARCHAR NOT NULL, current_path LONGVARCHAR NOT NULL, target_path LONGVARCHAR NOT NULL,
  start_time INTEGER NOT NULL, received_bytes INTEGER NOT NULL, total_bytes INTEGER NOT NULL, state INTEGER NOT NULL, danger_type INTEGER NOT NULL,
  interrupt_reason INTEGER NOT NULL, hash BLOB NOT NULL, end_time INTEGER NOT NULL, opened INTEGER NOT NULL, last_access_time INTEGER NOT NULL,
  transient INTEGER NOT NULL, referrer VARCHAR NOT NULL, site_url VARCHAR NOT NULL, embedder_download_data VARCHAR NOT NULL, tab_url VARCHAR NOT NULL,
  tab_referrer_url VARCHAR NOT NULL, http_method VARCHAR NOT NULL, by_ext_id VARCHAR NOT NULL, by_ext_name VARCHAR NOT NULL, by_web_app_id VARCHAR NOT NULL,
  etag VARCHAR NOT NULL, last_modified VARCHAR NOT NULL, mime_type VARCHAR(255) NOT NULL, original_mime_type VARCHAR(255) NOT NULL);
CREATE TABLE downloads_url_chains(id INTEGER NOT NULL, chain_index INTEGER NOT NULL, url LONGVARCHAR NOT NULL, PRIMARY KEY (id, chain_index));
"""


def chrome_history(visits, downloads=(), searches=()):
    """visits: [(t, url, title, typed)], downloads: [(t, url, target_path, size, mime)], searches: [(t, term, url)]."""
    fd, path = tempfile.mkstemp(suffix=".sqlite")
    os.close(fd)
    try:
        db = sqlite3.connect(path)
        db.executescript(CHROME_SCHEMA)
        db.execute("INSERT INTO meta VALUES ('version','69'),('last_compatible_version','16')")
        ids = {}
        for t, url, title, typed in sorted(visits):
            if url not in ids:
                cur = db.execute("INSERT INTO urls(url,title,visit_count,typed_count,last_visit_time,hidden) VALUES (?,?,0,0,?,0)", (url, title, webkit(t)))
                ids[url] = cur.lastrowid
            db.execute("UPDATE urls SET visit_count=visit_count+1, typed_count=typed_count+?, last_visit_time=? WHERE id=?", (1 if typed else 0, webkit(t), ids[url]))
            db.execute("INSERT INTO visits(url,visit_time,from_visit,transition) VALUES (?,?,0,?)", (ids[url], webkit(t), 0x30000001 if typed else 0x30000000))
        for i, (t, term, url) in enumerate(searches):
            if url not in ids:
                cur = db.execute("INSERT INTO urls(url,title,visit_count,typed_count,last_visit_time,hidden) VALUES (?,?,1,0,?,0)", (url, term + " - Search", webkit(t)))
                ids[url] = cur.lastrowid
                db.execute("INSERT INTO visits(url,visit_time,from_visit,transition) VALUES (?,?,0,?)", (ids[url], webkit(t), 0x30000005))
            db.execute("INSERT INTO keyword_search_terms VALUES (2,?,?,?)", (ids[url], term, term.lower()))
        for i, (t, url, target, size, mime) in enumerate(downloads, 1):
            db.execute("INSERT INTO downloads VALUES (?,?,?,?,?,?,?,1,0,0,x'',?,0,?,0,'','','','','','GET','','','','','',?,?)",
                       (i, f"{i:08x}-0000-4000-8000-000000000000", target, target, webkit(t), size, size, webkit(t + 3), webkit(t + 3), mime, mime))
            db.execute("INSERT INTO downloads_url_chains VALUES (?,0,?)", (i, url))
        db.commit()
        db.close()
        with open(path, "rb") as f:
            return f.read()
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def parse_chrome(data):
    fd, path = tempfile.mkstemp(suffix=".sqlite")
    os.close(fd)
    out = {"visits": [], "downloads": [], "searches": []}
    try:
        with open(path, "wb") as f:
            f.write(data)
        db = sqlite3.connect(path)
        try:
            for url, title, vt, tr in db.execute("SELECT urls.url, urls.title, visits.visit_time, visits.transition FROM visits JOIN urls ON urls.id = visits.url ORDER BY visit_time"):
                out["visits"].append({"time": from_webkit(vt), "url": url, "title": title, "typed": (tr & 0xFF) == 1})
            for target, st, size, mime, url in db.execute("SELECT d.target_path, d.start_time, d.received_bytes, d.mime_type, c.url FROM downloads d "
                                                          "LEFT JOIN downloads_url_chains c ON c.id = d.id AND c.chain_index = 0"):
                out["downloads"].append({"time": from_webkit(st), "path": target, "size": size, "mime": mime, "url": url})
            for term, url, vt in db.execute("SELECT k.term, u.url, u.last_visit_time FROM keyword_search_terms k JOIN urls u ON u.id = k.url_id"):
                out["searches"].append({"term": term, "url": url, "time": from_webkit(vt)})
        finally:
            db.close()
    except sqlite3.DatabaseError:
        return None
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    return out


# =============================================================================================== email
def make_email(frm, to, subject, body, t, ip="203.0.113.10", helo="mail.example", mailer=None, attachments=(), msgid=None, reply_to=None):
    m = EmailMessage(policy=email.policy.SMTP)
    m["Received"] = f"from {helo} ([{ip}]) by mx.bayside.example with ESMTPS; {format_datetime(datetime.fromtimestamp(t, timezone.utc))}"
    m["From"] = frm
    m["To"] = to
    if reply_to:
        m["Reply-To"] = reply_to
    m["Subject"] = subject
    m["Date"] = format_datetime(datetime.fromtimestamp(t, timezone.utc))
    m["Message-ID"] = msgid or f"<{hashlib.md5((frm + subject + str(t)).encode()).hexdigest()[:16]}@{frm.split('@')[-1].strip('>')}>"
    if mailer:
        m["X-Mailer"] = mailer
    m.set_content(body)
    for name, data, mime in attachments:
        maintype, subtype = mime.split("/", 1)
        m.add_attachment(data, maintype=maintype, subtype=subtype, filename=name)
    return m.as_bytes()


def mbox(messages):
    out = b""
    for raw in messages:
        msg = email.message_from_bytes(raw)
        frm = re.search(r"[\w.+-]+@[\w.-]+", msg.get("From", "x@x")).group(0)
        try:
            d = parsedate_to_datetime(msg["Date"]).strftime("%a %b %d %H:%M:%S %Y")
        except (TypeError, ValueError):
            d = "Thu Jan  1 00:00:00 1970"
        body = re.sub(rb"(?m)^(>*From )", rb">\1", raw.replace(b"\r\n", b"\n"))
        out += f"From {frm} {d}\n".encode() + body + b"\n"
    return out


def parse_emails(data, is_mbox):
    raws = []
    if is_mbox:
        parts = re.split(rb"(?m)^From \S+ .*\n", data)
        raws = [p for p in parts if p.strip()]
    else:
        raws = [data]
    out = []
    for raw in raws:
        msg = email.message_from_bytes(raw, policy=email.policy.default)
        try:
            t = parsedate_to_datetime(msg["Date"]).timestamp()
        except (TypeError, ValueError):
            t = None
        body = ""
        atts = []
        for part in msg.walk():
            if part.get_content_disposition() == "attachment":
                payload = part.get_payload(decode=True) or b""
                atts.append({"name": part.get_filename(), "size": len(payload), "md5": hashlib.md5(payload).hexdigest()})
            elif part.get_content_type() == "text/plain" and not body:
                try:
                    body = part.get_content()
                except (LookupError, ValueError):
                    body = ""
        rec = msg.get("Received", "")
        ip = re.search(r"\[(\d+\.\d+\.\d+\.\d+)\]", rec)
        out.append({"from": str(msg.get("From", "")), "to": str(msg.get("To", "")), "subject": str(msg.get("Subject", "")), "time": t,
                    "body": body.strip(), "attachments": atts, "ip": ip.group(1) if ip else "", "reply_to": str(msg.get("Reply-To", "") or ""),
                    "mailer": str(msg.get("X-Mailer", "") or ""), "msgid": str(msg.get("Message-ID", ""))})
    return out


# =============================================================================================== Office Open XML + PDF
def _iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def _core(title, creator, last_by, created, modified, revision=1):
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            f'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:dcmitype="http://purl.org/dc/dcmitype/" '
            f'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>{_x(title)}</dc:title><dc:creator>{_x(creator)}</dc:creator>'
            f'<cp:lastModifiedBy>{_x(last_by)}</cp:lastModifiedBy><cp:revision>{revision}</cp:revision>'
            f'<dcterms:created xsi:type="dcterms:W3CDTF">{_iso(created)}</dcterms:created><dcterms:modified xsi:type="dcterms:W3CDTF">{_iso(modified)}</dcterms:modified>'
            f'</cp:coreProperties>')


def _x(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _app(company, appname="Microsoft Office Word"):
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
            f'<Application>{appname}</Application><Company>{_x(company)}</Company></Properties>')


def _zip(files, t):
    b = io.BytesIO()
    dt = time.gmtime(t)[:6]
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for name, content in files:
            zi = zipfile.ZipInfo(name, dt)
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, content)
    return b.getvalue()


def docx(paragraphs, title, creator, last_by, created, modified, company="", revision=3):
    body = "".join(f"<w:p><w:r><w:t xml:space=\"preserve\">{_x(p)}</w:t></w:r></w:p>" for p in paragraphs)
    files = [
        ("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
         '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
         '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
         '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
         '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/></Types>'),
        ("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
         '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
         '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
         '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/></Relationships>'),
        ("word/document.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
         f'<w:body>{body}</w:body></w:document>'),
        ("docProps/core.xml", _core(title, creator, last_by, created, modified, revision)),
        ("docProps/app.xml", _app(company)),
    ]
    return _zip(files, modified)


def xlsx(rows, title, creator, last_by, created, modified, company=""):
    def col(i):
        s = ""
        i += 1
        while i:
            i, r = divmod(i - 1, 26)
            s = chr(65 + r) + s
        return s
    sheet = "".join(f'<row r="{r + 1}">' + "".join(
        (f'<c r="{col(c)}{r + 1}"><v>{v}</v></c>' if isinstance(v, (int, float)) else f'<c r="{col(c)}{r + 1}" t="inlineStr"><is><t>{_x(v)}</t></is></c>')
        for c, v in enumerate(row)) + "</row>" for r, row in enumerate(rows))
    files = [
        ("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
         '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
         '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
         '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
         '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
         '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/></Types>'),
        ("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
         '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
         '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
         '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/></Relationships>'),
        ("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
         'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>'),
        ("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
         '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>'),
        ("xl/worksheets/sheet1.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
         f'<sheetData>{sheet}</sheetData></worksheet>'),
        ("docProps/core.xml", _core(title, creator, last_by, created, modified)),
        ("docProps/app.xml", _app(company, "Microsoft Excel")),
    ]
    return _zip(files, modified)


def pdf(lines, title, author, creator, created):
    content = "BT /F1 12 Tf 50 750 Td 14 TL " + " ".join(f"({l.replace('(', '[').replace(')', ']')}) '" for l in lines) + " ET"
    d = time.strftime("D:%Y%m%d%H%M%SZ", time.gmtime(created))
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            f"<< /Length {len(content)} >>\nstream\n{content}\nendstream", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            f"<< /Title ({title}) /Author ({author}) /Creator ({creator}) /Producer (Microsoft: Print To PDF) /CreationDate ({d}) /ModDate ({d}) >>"]
    out = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"
    offs = []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + "".join(f"{o:010d} 00000 n \n" for o in offs).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R /Info 6 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return out


def office_meta(data):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        core = z.read("docProps/core.xml").decode("utf-8", "replace")
    except (zipfile.BadZipFile, KeyError, ValueError):
        return {}
    g = lambda tag: (re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", core, re.S) or [None, ""])[1]
    out = {"title": g("dc:title"), "author": g("dc:creator"), "last_modified_by": g("cp:lastModifiedBy"), "revision": g("cp:revision"),
           "created": g("dcterms:created"), "modified": g("dcterms:modified")}
    try:
        app = z.read("docProps/app.xml").decode("utf-8", "replace")
        out["company"] = (re.search(r"<Company>(.*?)</Company>", app) or [None, ""])[1]
        out["application"] = (re.search(r"<Application>(.*?)</Application>", app) or [None, ""])[1]
    except KeyError:
        pass
    return out


def office_text(data):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        parts = [n for n in z.namelist() if n in ("word/document.xml",) or n.startswith("xl/worksheets/")]
        xml = " ".join(z.read(n).decode("utf-8", "replace") for n in parts)
    except (zipfile.BadZipFile, ValueError):
        return ""
    xml = re.sub(r"</w:p>|</row>", "\n", xml)
    xml = re.sub(r"</c>", "\t", xml)
    return re.sub(r"<[^>]+>", "", xml).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")


def pdf_meta(data):
    out = {}
    for k in ("Title", "Author", "Creator", "Producer", "CreationDate"):
        m = re.search(rb"/" + k.encode() + rb" \(([^)]*)\)", data)
        if m:
            out[k.lower()] = m.group(1).decode("latin-1")
    return out


def pdf_text(data):
    return "\n".join(x.decode("latin-1") for x in re.findall(rb"\(([^)]*)\) '", data))


# =============================================================================================== file signatures
SIGS = [(b"\xff\xd8\xff", "image/jpeg", "JPEG image", ("jpg", "jpeg")), (b"\x89PNG\r\n\x1a\n", "image/png", "PNG image", ("png",)),
        (b"%PDF", "application/pdf", "PDF document", ("pdf",)), (b"PK\x03\x04", "application/zip", "ZIP / Office document", ("zip", "docx", "xlsx", "pptx", "jar", "apk")),
        (b"SQLite format 3\x00", "application/x-sqlite3", "SQLite database", ("db", "sqlite", "sqlite3", "")), (b"MZ", "application/x-dosexec", "Windows executable", ("exe", "dll", "scr", "sys")),
        (b"\x7fELF", "application/x-executable", "Linux executable", ("",)), (b"GIF8", "image/gif", "GIF image", ("gif",)), (b"Rar!", "application/x-rar", "RAR archive", ("rar",)),
        (b"7z\xbc\xaf\x27\x1c", "application/x-7z-compressed", "7-Zip archive", ("7z",)), (b"\xd0\xcf\x11\xe0", "application/x-ole-storage", "Old Office (OLE2)", ("doc", "xls", "ppt", "msg"))]


def identify(data, name=""):
    for magic, mime, label, exts in SIGS:
        if data.startswith(magic):
            if mime == "application/zip":
                if b"word/document.xml" in data[:4000] or b"word/" in data[:2000]:
                    return "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "Word document", ("docx",)
                if b"xl/workbook.xml" in data or b"xl/" in data[:3000]:
                    return "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "Excel workbook", ("xlsx",)
            return mime, label, exts
    if data[:5].lower().startswith((b"from ", b"recei", b"retur", b"mime-", b"messa")) and b"\nSubject:" in data[:3000]:
        return "message/rfc822", "Email", ("eml", "mbox", "")
    sample = data[:2000]
    if sample and all(32 <= b < 127 or b in (9, 10, 13) for b in sample):
        return "text/plain", "Text", ("txt", "csv", "log", "md", "html", "htm", "xml", "json", "ini", "cfg", "bat", "ps1", "py", "eml", "mbox", "")
    return "application/octet-stream", "Unknown binary", None


def mismatch(name, data):
    """Autopsy-style extension mismatch: a recognized binary signature whose usual extensions don't include this one."""
    mime, _label, exts = identify(data, name)
    ext = name.rsplit(".", 1)[1].lower() if "." in name else ""
    if exts is None or mime in ("application/octet-stream", "text/plain", "message/rfc822") or not ext:
        return False
    return ext not in exts


def carve(blob):
    """Find JPEG / PDF / ZIP files in a run of unallocated bytes. Returns [(offset, kind, bytes)]."""
    out = []
    for m in re.finditer(rb"\xff\xd8\xff[\xe0-\xef]", blob):
        end = blob.find(b"\xff\xd9", m.start() + 4)
        if end > 0:
            out.append((m.start(), "jpg", blob[m.start():end + 2]))
    for m in re.finditer(rb"%PDF-1\.", blob):
        end = blob.find(b"%%EOF", m.start())
        if end > 0:
            out.append((m.start(), "pdf", blob[m.start():end + 6]))
    for m in re.finditer(rb"PK\x03\x04", blob):
        end = blob.find(b"PK\x05\x06", m.start())
        if end > 0 and not any(o <= m.start() < o + len(b) for o, _k, b in out):
            out.append((m.start(), "zip", blob[m.start():end + 22]))
    return sorted(out)


def text_of(name, data):
    """Text a keyword search can see (what Autopsy's text extraction would index)."""
    mime, _l, _e = identify(data, name)
    if mime.startswith("text/") or mime == "message/rfc822":
        return data.decode("latin-1")
    if "officedocument" in mime:
        return office_text(data)
    if mime == "application/pdf":
        return pdf_text(data) + "\n" + " ".join(pdf_meta(data).values())
    strings = re.findall(rb"[\x20-\x7e]{6,}", data[:400000])
    return "\n".join(s.decode() for s in strings)
