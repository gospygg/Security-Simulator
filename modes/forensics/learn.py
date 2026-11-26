"""Digital Forensics learning: lessons and drills (CySA+ incident response / forensics objectives)."""
import random

LESSONS = {
    "tool": ("The Autopsy window", """
Autopsy (and this lab) shows a case in three areas:

| Area | What it shows |
|---|---|
| Tree (left) | **Data Sources** (the image → volume → folders), **Views** (File Types, Deleted Files, File Size), **Results** (EXIF, GPS, Web History, E-mail, Extension Mismatch, Hashset Hits, Keyword Hits), **Tags** |
| Result table (middle) | The files or artifacts for what you clicked |
| Content viewer (bottom) | Tabs for the selected file: **Hex**, **Text** / Strings, **Application** (picture / document preview), **File Metadata**, **Results** |

**Workflow in real Autopsy:** New Case → name, number, examiner → Add Data Source → *Disk Image or VM File* → pick the .dd → (optional) enter the MD5 so it verifies → choose **ingest modules** (Hash Lookup, File Type Identification, Extension Mismatch Detector, Embedded File Extractor, EXIF Parser, Keyword Search, Email Parser, Recent Activity, PhotoRec Carver, Data Source Integrity) → Finish. Results fill the tree as modules finish.

Deleted files show with a red X. Carved files appear under **$CarvedFiles**. Unallocated space is listed as **$Unalloc**.
"""),
    "handling": ("Evidence handling: hashes, write blockers, chain of custody", """
**Before you analyse anything:**
1. **Write blocker** - acquire the device through a hardware (or software) write blocker so nothing on the original changes.
2. **Image it** - make a bit-for-bit copy (dd / raw, E01). Work on the copy, never the original.
3. **Hash it** - MD5 and/or SHA-256 of the original and the image. Matching hashes prove the copy is exact.
4. **Chain of custody** - a written record of who had the evidence, when, where and why, from seizure to court. Every hand-off is logged.
5. **Verify again** before analysis and before reporting. A mismatch means stop, document and escalate.

| Hash | Length (hex) | Notes |
|---|---|---|
| MD5 | 32 | Fast, still used for evidence matching; collisions possible, so pair it with SHA-256 |
| SHA-1 | 40 | Legacy |
| SHA-256 | 64 | Current standard |

PowerShell: `Get-FileHash .\\evidence.dd -Algorithm SHA256` (or `MD5`). Linux: `sha256sum evidence.dd`.

**Legal hold** - an instruction to preserve data (stop deletion / rotation) because of litigation or investigation. **Order of volatility** - collect the most short-lived data first (see the next lesson).
"""),
    "volatility": ("Order of volatility", """
Collect evidence from the **most volatile** (gone soonest) to the **least** (RFC 3227):

1. CPU registers and cache
2. Routing table, ARP cache, process table, kernel statistics, **RAM**
3. Temporary file systems / swap
4. **Disk** (the hard drive or SSD)
5. Remote logging and monitoring data
6. Physical configuration, network topology
7. Archival media (backups, tape, optical)

Pulling the plug destroys RAM: running processes, network connections, encryption keys, malware that only lives in memory. Capture memory first when the system is running (and the case allows it).
"""),
    "deleted": ("Deleted files on FAT", """
When Windows deletes a file from a FAT USB stick or SD card:
- the first byte of its **directory entry** becomes **0xE5** (the name keeps the rest, and long file names usually survive),
- its clusters are marked **free** in the File Allocation Table,
- the **data stays** in those clusters until something new is written there.

Forensic tools list these entries (red X in Autopsy) and recover the content by reading the clusters from the start cluster onward. If new files have since used those clusters, the content is partly or fully **overwritten**.

The Recycle Bin is a separate thing: on a PC's NTFS drive, deleted files often sit in `$Recycle.Bin` first - removable FAT media usually doesn't have one.
"""),
    "carving": ("File carving", """
**Carving** finds files by their content, with no help from the file system: scan unallocated space for **headers and footers**.

| Type | Header | Footer |
|---|---|---|
| JPEG | FF D8 FF | FF D9 |
| PDF | %PDF | %%EOF |
| ZIP / Office | 50 4B 03 04 | 50 4B 05 06 (end of central directory) |
| PNG | 89 50 4E 47 | IEND |

Carved files get generated names (Autopsy: `f0012345.jpg`, the number is the sector). **Original names, folders and file-system dates are lost** - but embedded metadata (EXIF, PDF Author) survives inside the content.

A **quick format** writes a fresh empty FAT and directory but leaves the data area alone - prime carving territory. A full wipe (overwrite with zeros) defeats it.
"""),
    "exif": ("Photos: EXIF and GPS", """
Cameras and phones store **EXIF** metadata inside JPEGs: make and model, software version, date/time taken (DateTimeOriginal), sometimes the owner's name, and **GPS latitude/longitude** if location was on.

GPS is stored as degrees, minutes, seconds plus N/S and E/W. Example: 29° 18' 5" N, 94° 47' 52" W = 29.3014, -94.7978 (west and south are negative in decimal).

In Autopsy: **Results → EXIF Metadata** and **Geolocation** (a map). Remember: EXIF can be stripped (most social media does) or edited - treat it as a strong lead and corroborate.
"""),
    "metadata": ("Document metadata", """
**Office files (.docx/.xlsx/.pptx)** are ZIP files. `docProps/core.xml` holds **Author (creator), Last Modified By, Revision, Created, Modified**; `docProps/app.xml` holds **Company** and the application.

**PDFs** have an Info dictionary: Title, Author, Creator (the program that made the original), Producer (what made the PDF), CreationDate.

These often reveal real names, company names, usernames and timelines the author never meant to share. They can also be wrong (a template from someone else) or deliberately changed - corroborate.
"""),
    "timeline": ("Timelines and MAC times", """
A timeline puts every timestamp in order: file system times, photo EXIF times, browser visits, e-mails, logs.

**MAC times** = **M**odified, **A**ccessed, **C**reated (on NTFS also **E**ntry modified - "MACB"). Know your file system:

| | FAT | NTFS |
|---|---|---|
| Time zone | Local time (no zone stored) | UTC |
| Resolution | 2 s (modified), 10 ms (created) | 100 ns |
| Accessed | **Date only** | Date and time (often not updated) |

Copying a file usually gives it a **new created time** but keeps the modified time - so "created after modified" is a sign it was copied there.
"""),
    "signatures": ("File signatures and extension mismatch", """
The extension is just part of the name. The **file signature** (magic number) at the start of the content says what it really is.

| First bytes | Type |
|---|---|
| FF D8 FF | JPEG |
| 89 50 4E 47 | PNG |
| 25 50 44 46 (%PDF) | PDF |
| 50 4B 03 04 (PK) | ZIP - also .docx .xlsx .pptx .apk .jar |
| 4D 5A (MZ) | Windows executable |
| 7F 45 4C 46 | Linux ELF |
| D0 CF 11 E0 | Old Office (.doc .xls) / .msg |
| 53 51 4C 69 74 65 | SQLite database |

Autopsy's **File Type Identification** reads signatures; the **Extension Mismatch Detector** flags files whose extension doesn't fit - a classic way people "hide" files.
"""),
    "keywords": ("Keyword and regex search", """
Keyword search looks **inside** files (after extracting text from documents), not only at names.

- **Exact match** - whole words.
- **Substring** - anywhere inside other text.
- **Regular expression** - patterns:

| Pattern | Finds |
|---|---|
| `ACCT-\\d{7}` | ACCT- followed by 7 digits |
| `\\d{3}-\\d{3}-\\d{4}` | US phone numbers like 409-555-0182 |
| `[\\w.+-]+@[\\w-]+\\.[\\w.]+` | e-mail addresses |
| `\\b(?:\\d{1,3}\\.){3}\\d{1,3}\\b` | IPv4 addresses |

Count **unique** values when the question is "how many accounts", not total hits.
"""),
    "hashsets": ("Hash sets", """
A **hash set** is a list of hashes of known files.
- **Known bad / notable**: stolen documents, malware samples, contraband databases - any match is a finding, **even if renamed**.
- **Known good**: NSRL (operating-system and software files) - matches can be **ignored**, shrinking the haystack.

Renaming or moving a file doesn't change its hash. Changing **one byte** of content does.

Autopsy: Tools → Options → Hash Sets → Import (MD5 list) → run the **Hash Lookup** ingest module → Results → Hashset Hits.
"""),
    "browser": ("Browser artifacts", """
Chrome / Edge (Chromium) keep a profile folder: `C:\\Users\\<user>\\AppData\\Local\\Google\\Chrome\\User Data\\Default\\`
- **History** (SQLite): tables `urls`, `visits`, `downloads`, `downloads_url_chains`, `keyword_search_terms`.
- Times are **microseconds since 1 January 1601** (WebKit / Windows FILETIME epoch).
- Also Cookies, Login Data (saved credentials, encrypted), Web Data (autofill), Bookmarks (JSON), Cache.

Firefox uses `places.sqlite` (times in microseconds since 1970). Autopsy's **Recent Activity** module parses these into Web History, Web Downloads, Web Search, Web Cookies.
"""),
    "email": ("E-mail evidence", """
Read headers **bottom-up**: each server adds a **Received:** line on top, so the lowest one is closest to the sender. The connecting IP in brackets is the best lead.

| Header | Why it matters |
|---|---|
| From | Display name + address - easy to fake |
| Reply-To | Where replies really go - often the attacker's real mailbox |
| Return-Path | Envelope sender (bounces) |
| Message-ID | Unique ID, often includes the sending domain |
| X-Mailer / User-Agent | Sending program |

Mailboxes come as **mbox** (one file, many messages - Thunderbird), **.eml** (one message), **PST/OST** (Outlook). Next step for an account or IP: legal process (subpoena / court order) to the provider.
"""),
    "ransomware": ("Ransomware on disk", """
What to document:
- **Scope** - how many files, which folders, which extension was added.
- **The note** - its name, contact address, payment address (never pay from an investigator account), any victim ID.
- **When** - the earliest and latest encrypted file times bracket the attack.
- **Entropy** - encrypted data looks random (close to 8 bits per byte); the Text view shows nothing useful.

Then: identify the family (note text, extension, ID Ransomware), check for decryptors (No More Ransom), and restore from **offline** backups - an attached backup drive gets encrypted too, as this case shows.
"""),
    "autopsy": ("Working a case in real Autopsy", """
1. **Real tools** tab in the game: confirm the Autopsy path.
2. In the case's toolbar press **Open in Autopsy**: the game writes the evidence folder (image, hash, case notes, any hash set or keyword list) and starts Autopsy.
3. Autopsy: **New Case** → Case name = the case number from the notes → Next → your name as examiner → Finish.
4. **Add Data Source** → *Disk Image or VM File* → browse to the .dd in the evidence folder → time zone (US Central) → paste the **MD5** from the .md5 file → Next.
5. Ingest modules: keep the defaults, make sure **PhotoRec Carver**, **Data Source Integrity** and **Keyword Search** are ticked. For hash-set cases, import the set first (Tools → Options → Hash Sets).
6. Wait for ingest (bottom-right progress bar). Explore Views and Results, tag notable items, **Generate Report** (HTML) at the end.
"""),
    "report": ("Writing it up", """
A forensic report answers: **what was examined** (item, hashes, tools and versions), **what was found** (each finding with its path, hash, timestamps and why it matters), and **what it means** - without overstating.

- Facts and interpretation are separate.
- Every finding must be **reproducible** by another examiner from the hash-verified image.
- Tags in Autopsy become the report's notable items.
- Note what you could **not** determine (e.g. who typed on the device - attribution needs more than one artifact).
"""),
}
COURSE = ["tool", "handling", "volatility", "deleted", "carving", "exif", "metadata", "timeline", "signatures", "keywords", "hashsets", "browser", "email",
          "ransomware", "autopsy", "report"]

VOLATILITY = ["CPU registers and cache", "RAM (running processes, network connections)", "Swap / page file and temp files", "Disk (hard drive / SSD)",
              "Remote logs and monitoring data", "Backups and archive media"]
MAGIC = [("FF D8 FF", "JPEG image"), ("89 50 4E 47", "PNG image"), ("25 50 44 46", "PDF document"), ("50 4B 03 04", "ZIP / Office document"),
         ("4D 5A", "Windows executable"), ("7F 45 4C 46", "Linux executable"), ("D0 CF 11 E0", "Old Office (OLE2)"), ("53 51 4C 69 74 65", "SQLite database")]
PROCESS = [
    ("What proves an image is an exact copy of the original?", "Matching hash values", ["The same file size", "The same file names", "A screenshot of the folder"]),
    ("What is a chain of custody?", "A record of every person who handled the evidence, when and why", ["A list of suspects", "The order files were created", "A type of hash"]),
    ("What does a write blocker do?", "Lets you read a drive without any writes reaching it", ["Encrypts the drive", "Speeds up imaging", "Deletes malware"]),
    ("A legal hold means…", "Data must be preserved and not deleted because of litigation or an investigation", ["Evidence can be destroyed", "The suspect is arrested", "Only lawyers can open files"]),
    ("Which should you capture first from a running PC?", "Memory (RAM)", ["The hard drive", "Backups", "Printed documents"]),
    ("Where do you do your analysis?", "On a verified copy (image), never the original", ["On the original drive", "On the suspect's PC", "In the cloud"]),
    ("What should you do if the image hash doesn't match the log?", "Stop, document it and escalate", ["Change the log", "Ignore it", "Delete the image"]),
    ("Renaming a file changes its…", "Name only - not its hash", ["Hash", "Content", "File signature"]),
]
FS = [
    ("On FAT, what happens to a deleted file's directory entry?", "Its first byte becomes 0xE5", ["It is zeroed", "It is encrypted", "It moves to the Recycle Bin"]),
    ("FAT stores timestamps in…", "Local time", ["UTC", "Unix epoch", "WebKit time"]),
    ("Chrome history times count microseconds from…", "1 January 1601", ["1 January 1970", "1 January 1980", "1 January 2000"]),
    ("What survives in a carved file?", "The content, including embedded metadata", ["The original name", "The folder path", "The file-system dates"]),
    ("'Accessed' on FAT records…", "Only the date", ["Date and time", "Nothing", "The user who opened it"]),
    ("Which file holds Office document author info?", "docProps/core.xml", ["word/document.xml", "[Content_Types].xml", "_rels/.rels"]),
    ("GPS 94° 47' 52\" W in decimal is…", "-94.7978", ["94.7978", "-94.4752", "94.4752"]),
]
DRILLS = {"magic": ("File signatures", "Identify file types from their first bytes."),
          "volatility": ("Order of volatility", "Which evidence disappears first?"),
          "process": ("Evidence handling", "Chain of custody, hashes, write blockers, legal holds."),
          "fs": ("File systems and artifacts", "FAT, timestamps, carving, metadata.")}


def catalog():
    return {"lessons": [{"id": k, "title": LESSONS[k][0]} for k in COURSE]}


def lesson(lid):
    t, b = LESSONS[lid]
    return {"id": lid, "title": t, "body": b.strip()}


def drill_items(kind, rng):
    items = []
    if kind == "magic":
        for mb, typ in rng.sample(MAGIC, 6):
            ch = [typ] + rng.sample([t for _m, t in MAGIC if t != typ], 3)
            rng.shuffle(ch)
            items.append({"q": f"A file starts with {mb}. It is…", "choices": ch, "answer": typ})
    elif kind == "volatility":
        for _ in range(6):
            a, b = sorted(rng.sample(range(len(VOLATILITY)), 2))
            ch = [VOLATILITY[a], VOLATILITY[b]]
            rng.shuffle(ch)
            items.append({"q": "Which do you collect FIRST (more volatile)?", "choices": ch, "answer": VOLATILITY[a]})
    else:
        bank = PROCESS if kind == "process" else FS
        for q, good, bad in rng.sample(bank, min(6, len(bank))):
            ch = [good] + bad
            rng.shuffle(ch)
            items.append({"q": q, "choices": ch, "answer": good})
    return items
