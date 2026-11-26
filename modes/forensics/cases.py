"""Digital Forensics cases. Each builds a real FAT16 image of a seized device plus the questions about it.

Bayside County Sheriff's Office - Digital Evidence Unit (fictional). People, companies, e-mail domains and phone
numbers are invented; internet addresses use documentation ranges; nothing in an image is a working program.
"""
import hashlib
import random
import string

from . import artifacts as A, fat as F, pics

T_BASE = 1793539800          # 2026-11-01 13:30 UTC
PLACES = {
    "Kemah Boardwalk": (29.5469, -95.0197), "Texas City Dike": (29.3850, -94.8900), "Port Bolivar ferry landing": (29.3650, -94.7600),
    "Galveston Pleasure Pier": (29.2856, -94.7899), "Seabrook marina": (29.5640, -95.0170), "Dickinson (FM 517)": (29.4608, -95.0513),
}
FIRST = ["Derek", "Travis", "Kayla", "Marcus", "Shana", "Cody", "Leah", "Ruben", "Tanya", "Wes", "Brooke", "Hector"]
LAST = ["Hale", "Pruitt", "Navarro", "Boone", "Delgado", "Reyes", "Whitaker", "Castillo", "Lowry", "Mendez", "Fontaine", "Graves"]
PHONES = [("Apple", "iPhone 13"), ("Apple", "iPhone 15 Pro"), ("samsung", "SM-S918U"), ("Google", "Pixel 8"), ("motorola", "moto g stylus 5G")]
CAMERAS = [("Canon", "Canon EOS Rebel T7"), ("NIKON CORPORATION", "NIKON D3500"), ("SONY", "ILCE-6100")]
USB = [("KINGSTON", "DT100G3"), ("SANDISK", "Cruzer Blade"), ("PNY", "Turbo"), ("LEXAR", "JumpDrive")]
TRAINING = "SECURITY SIMULATOR TRAINING EVIDENCE - invented data."


def person(rng):
    return f"{rng.choice(FIRST)} {rng.choice(LAST)}"


def Q(qid, text, kind, answer, hints=(), explain="", where=None, choices=None, tol=0, pts=10):
    return {"id": qid, "q": text, "kind": kind, "answer": answer if isinstance(answer, list) else [answer], "hints": list(hints),
            "explain": explain, "where": where, "choices": choices, "tol": tol, "pts": pts}


def day(t):
    import time
    return time.strftime("%Y-%m-%d", time.gmtime(t))


class Ctx:
    def __init__(self, seed, level=1, size_mb=32, label=None):
        self.rng = random.Random(seed)
        self.seed, self.level = seed, level
        rng = self.rng
        self.seized = T_BASE + rng.randint(0, 86400 * 20)
        lab, _model = rng.choice(USB)
        self.w = F.FatWriter(size_mb, label or lab, rng.randint(0x10000000, 0xFFFFFFF0))
        self.label = (label or lab)[:11]
        self.files = {}
        self.times = {}

    def t(self, days_before, jitter_h=8):
        return self.seized - days_before * 86400 - self.rng.randint(0, jitter_h * 3600)

    def add(self, path, data, t, mtime=None, atime=None, **kw):
        self.w.add(path, data, t, mtime, atime, **kw)
        self.files[path] = data
        self.times[path] = t
        return data

    def filler(self, n=6, folder=""):
        """Everyday files so the evidence isn't only the interesting bits."""
        rng = self.rng
        opts = [
            lambda: ("Recipes/gumbo.txt", b"Chicken & sausage gumbo\n- roux: 1 cup flour, 1 cup oil\n- holy trinity\n- 2 hrs simmer\n"),
            lambda: ("School/essay_draft.docx", A.docx(["The Texas coastline has changed a lot since 2008.", "Hurricane Ike flooded Bolivar."],
                                                       "Essay draft", person(rng), person(rng), self.t(60), self.t(55))),
            lambda: ("Music/playlist.m3u", b"#EXTM3U\n#EXTINF:215,Gulf Coast Radio\nsong01.mp3\n#EXTINF:198,Bay Breeze\nsong02.mp3\n"),
            lambda: ("Pictures/Max_the_dog.jpg", A.exif_jpeg("dog", *rng.choice(PHONES), taken=self.t(90))),
            lambda: ("Pictures/beach_day.jpg", A.exif_jpeg("beach", *rng.choice(PHONES), taken=self.t(120), lat=29.2856, lon=-94.7899)),
            lambda: ("Work/timesheet_oct.xlsx", A.xlsx([["Date", "Hours"]] + [[f"2026-10-{d:02d}", rng.choice([8, 8, 9, 7.5])] for d in range(1, 15)],
                                                       "Timesheet", person(rng), person(rng), self.t(30), self.t(25))),
            lambda: ("Manuals/router_quick_start.pdf", A.pdf(["Quick start guide", "1. Plug in the router", "2. Connect to SSID"], "Quick Start", "Netgear",
                                                             "Adobe InDesign", self.t(300))),
            lambda: ("todo.txt", b"- oil change\n- call mom\n- renew boat registration\n"),
        ]
        rng.shuffle(opts)
        out = []
        for fn in opts[:n]:
            p, data = fn()
            p = (folder + "/" + p) if folder else p
            if p in self.files:
                continue
            self.add(p, data, self.t(rng.randint(20, 200)))
            out.append(p)
        return out

    def finish(self, cid, title, brief, questions, cat, level, notes, truth=None, tags=(), keywords=(), hashset=None):
        img = self.w.finalize()
        md5 = hashlib.md5(img).hexdigest()
        sha = hashlib.sha256(img).hexdigest()
        return {"id": cid, "title": title, "brief": brief, "questions": questions, "cat": cat, "level": level, "image": img, "md5": md5,
                "sha256": sha, "notes": notes, "truth": truth or {}, "tags": list(tags), "keywords": list(keywords), "hashset": hashset,
                "name": f"{cid}-{self.seed}.dd", "label": self.label, "seized": self.seized}


def case_no(rng):
    return f"BCSO-26-{rng.randint(10000, 99999)}"


def notes(rng, ctx, item, offence, suspect, extra=""):
    return {"case": case_no(rng), "item": item, "offence": offence, "suspect": suspect, "seized": day(ctx.seized),
            "examiner": "You (Digital Evidence Unit)", "requesting": rng.choice(["Det. Cole", "Det. Ramirez", "Inv. Thibodeaux", "Sgt. Okafor"]),
            "extra": extra}


# ================================================================================================= cases
def c_orientation(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    owner = person(rng)
    c.filler(5)
    c.add("Resume_2026.docx", A.docx([owner, "Forklift operator, OSHA certified", "References available on request"], "Resume", owner, owner,
                                     c.t(40), c.t(38), company=""), c.t(40), c.t(38))
    files = [p for p in c.files]
    n = notes(rng, c, f"{c.label} USB flash drive, black", "Found property - identify the owner", "unknown")
    out = c.finish("orientation", "Lost and found", "Patrol turned in a USB stick found at the county library. Identify the owner so it can be returned - "
                   "and learn the tool on the way.", [], "Basics", level, n)
    import time
    out["questions"] = [
        Q("label", "What is the volume label of the file system?", "text", c.label, ["Click the data source in the tree → the volume shows its label.",
                                                                                     "Autopsy: Data Sources → the image → vol2 → File Metadata / fsstat."],
          "The label is set when the stick is formatted - often the brand name or something the owner typed.", where="volume"),
        Q("fs", "Which file system is on the stick?", "choice", "FAT16", choices=["FAT16", "NTFS", "exFAT", "ext4"], where="volume",
          explain="Small USB sticks and SD cards use FAT (FAT16/FAT32/exFAT). FAT keeps deleted file entries and their data until overwritten."),
        Q("files", "How many files (not folders) are on the stick, not counting deleted ones?", "int", len(files),
          ["Views → File Types shows counts, or open every folder.", "Folders don't count."], where="tree"),
        Q("owner", "Who wrote the résumé? (the Author in the document's metadata)", "text", owner,
          ["Select Resume_2026.docx → File Metadata / Application tab.", "Office files store the author inside docProps/core.xml."],
          "Office documents carry author, last-modified-by, company and revision count - often the fastest way to an owner.", where="Resume_2026.docx"),
        Q("md5", "What is the MD5 hash of the whole image? (first 8 characters are enough)", "prefix8", out["md5"],
          ["Data source → hash values, or run Get-FileHash -Algorithm MD5 on the .dd file."],
          "Hashing the image proves it hasn't changed since acquisition. Record it in the case notes before you analyse anything.", where="image"),
    ]
    out["truth"] = {"owner": owner}
    return out


def c_integrity(seed, level=1, tampered=None):
    c = Ctx(seed, level)
    rng = c.rng
    tampered = (rng.random() < 0.5) if tampered is None else tampered
    c.filler(6)
    suspect = person(rng)
    c.add("Notes/meeting.txt", f"Meet {suspect.split()[0]} at the dike Friday 9pm. Bring the cash.\n".encode(), c.t(5))
    n = notes(rng, c, f"{c.label} USB flash drive", "Theft investigation", suspect)
    out = c.finish("integrity", "Hash it before you touch it", "Evidence intake: the acquisition log lists the hash taken in the field. "
                   "Verify the image before anyone relies on it.", [], "Procedure", level, n)
    logged = out["md5"] if not tampered else hashlib.md5(out["image"][:-1] + b"\x01").hexdigest()
    out["notes"]["acq_md5"] = logged
    out["notes"]["extra"] = f"Acquisition log: dd image taken with a hardware write blocker. MD5 recorded in the field: {logged}"
    out["questions"] = [
        Q("md5", "Compute the image's MD5. What are its first 8 characters?", "prefix8", out["md5"], ["Use 'Verify hash' on the data source, or Get-FileHash -Algorithm MD5."],
          where="image"),
        Q("match", "Does it match the MD5 in the acquisition log?", "choice", "No - it does not match" if tampered else "Yes - it matches",
          choices=["Yes - it matches", "No - it does not match"]),
        Q("next", "What do you do next?", "choice",
          "Stop, document the mismatch, notify the case agent and re-acquire from the original if possible" if tampered else "Record the verification in the case notes and continue the analysis",
          choices=["Stop, document the mismatch, notify the case agent and re-acquire from the original if possible",
                   "Record the verification in the case notes and continue the analysis", "Fix the hash in the log so they match", "Delete the image and start over quietly"]),
        Q("wb", "Why was a write blocker used when the image was taken?", "choice", "So the original device can't be changed while it is read",
          choices=["So the original device can't be changed while it is read", "To make the copy faster", "To encrypt the evidence", "To remove malware"]),
        Q("note", f"What does the note on the stick say the cash is for? (who is the meeting with?)", "text", suspect.split()[0], where="Notes/meeting.txt"),
    ]
    out["truth"] = {"tampered": tampered}
    return out


def c_deleted(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    emp = person(rng)
    company = rng.choice(["Gulfway Pest Control", "Bayside Marine Supply", "Coastal Title & Escrow"])
    c.filler(4, "Personal")
    customers = [[f"{rng.choice(FIRST)} {rng.choice(LAST)}", f"(409) 555-{rng.randint(1000, 9999)}", rng.choice(["Kemah", "League City", "Dickinson", "La Marque"]),
                  rng.randint(80, 2400)] for _ in range(rng.randint(18, 40))]
    t0 = c.t(12)
    fname = rng.choice(["Client List 2026.xlsx", "customer_export_full.xlsx", "Accounts - DO NOT SHARE.xlsx"])
    c.add(f"Work/{fname}", A.xlsx([["Customer", "Phone", "City", "Annual $"]] + customers, "Client list", "Office Admin", emp, t0 - 86400 * 90, t0), t0, t0, c.t(2))
    c.add("Work/resignation_letter.docx", A.docx(["To whom it may concern,", f"I resign from {company} effective two weeks from today.", emp],
                                                  "Resignation", emp, emp, c.t(10), c.t(10)), c.t(10))
    c.add("Work/new_job_offer.pdf", A.pdf([f"Offer letter for {emp}", "Start date: Dec 1, 2026", "Signing bonus contingent on bringing your book of business"],
                                          "Offer", "HR - Shoreline Services", "Word", c.t(15)), c.t(15))
    c.w.delete(f"Work/{fname}")
    if level >= 2:
        c.add("Personal/vacation_list.txt", b"Cancun?\nNew Orleans\n", c.t(1))           # lands after the deleted file - no overwrite with next-fit
        c.w.delete("Personal/vacation_list.txt")
    n = notes(rng, c, f"{c.label} USB flash drive from {emp}'s desk", f"Theft of trade secrets from {company}", emp,
              f"{company} says {emp} quit and took the client list to a competitor. The stick was handed over by HR.")
    total = sum(r[3] for r in customers)
    qs = [
        Q("name", "A spreadsheet was deleted from the Work folder. What was its file name?", "text", fname,
          ["Views → Deleted Files → File System.", "Deleted entries show with a red X; FAT keeps the long file name."], where="deleted"),
        Q("rows", "Recover it. How many customers (data rows, not the header) are in it?", "int", len(customers),
          ["Open the file - the Application / Text view shows the rows.", "Count the lines after the header."], where=f"Work/{fname}"),
        Q("total", "What is the total of the 'Annual $' column?", "int", total, ["Add up the last column."], where=f"Work/{fname}", pts=15),
        Q("by", "Who last modified the spreadsheet (metadata)?", "text", emp, ["File Metadata → last modified by (from docProps/core.xml)."], where=f"Work/{fname}"),
        Q("why", "Why could you still recover it?", "choice", "Deleting on FAT only marks the directory entry and frees the clusters - the data stays until overwritten",
          choices=["Deleting on FAT only marks the directory entry and frees the clusters - the data stays until overwritten",
                   "USB sticks keep a recycle bin", "The file was backed up to the cloud", "Autopsy decrypts deleted files"]),
        Q("motive", "Which document suggests a motive?", "text", "new_job_offer.pdf", ["Read the other files in Work."], where="Work/new_job_offer.pdf"),
    ]
    return c.finish("deleted", "The client list walked out", f"{company} believes a departing employee took its client list. Find it - even if it was deleted.",
                    qs, "Recovery", level, n, {"file": fname, "emp": emp}, tags=[f"Work/{fname}", "Work/new_job_offer.pdf"])


def c_photos(seed, level=1):
    c = Ctx(seed, level, label="SD_CARD")
    rng = c.rng
    suspect = person(rng)
    make, model = rng.choice(PHONES)
    c.add("DCIM/.thumbnails/.nomedia", b"", c.t(100))
    place_tv = rng.choice(list(PLACES))
    place_unit = rng.choice([p for p in PLACES if p != place_tv])
    lat, lon = PLACES[place_tv]
    shots = []
    base = c.t(6)
    n = rng.randint(1100, 3900)
    for i, (pic, place, gps) in enumerate([("parking", place_tv, True), ("tv_trunk", place_tv, True), ("storage", place_unit, True), ("receipt", None, False)]):
        t = base + i * rng.randint(900, 5400)
        la, lo = (PLACES[place] if gps else (None, None))
        name = f"DCIM/100MEDIA/IMG_{n + i:04d}.JPG"
        c.add(name, A.exif_jpeg(pic, make, model, taken=t, lat=la, lon=lo), t)
        shots.append((name, pic, t, place))
    other_make, other_model = rng.choice([x for x in PHONES if x[1] != model])
    c.add(f"DCIM/100MEDIA/IMG_{n + 7:04d}.JPG", A.exif_jpeg("dog", other_make, other_model, taken=c.t(40), lat=29.5, lon=-95.1), c.t(40))
    tv = shots[1]
    unit = shots[2]
    rc = shots[3]
    n_ = notes(rng, c, f"SD card from {suspect}'s phone", "Burglary of a habitation - 65\" TV and tools taken", suspect,
               "The victim's TV was taken the night before the photos. A pawn shop reported buying a 65-inch TV.")
    qs = [
        Q("count", "How many photos are on the card?", "int", 5, ["Views → File Types → Images."], where="tree"),
        Q("model", f"Which phone model took {tv[0].split('/')[-1]}?", "text", [model], ["Results → EXIF Metadata, or File Metadata for the picture."],
          "EXIF records make, model, software version and date - it ties a photo to a device.", where=tv[0]),
        Q("date", f"On what date was {tv[0].split('/')[-1]} taken? (YYYY-MM-DD)", "date", day(tv[2]), ["EXIF 'Date Taken' (DateTimeOriginal)."], where=tv[0]),
        Q("where", f"Where was {tv[0].split('/')[-1]} taken?", "choice", place_tv, choices=list(PLACES),
          hints=["Results → GPS / Geolocation, or the EXIF latitude/longitude.", "Compare the coordinates with the case map list."], where=tv[0]),
        Q("unit", "One photo shows a storage unit. Where was it taken?", "choice", place_unit, choices=list(PLACES), where=unit[0]),
        Q("nogps", "Which photo of the case has NO GPS location?", "text", rc[0].split("/")[-1], ["Compare the EXIF of each picture."], where=rc[0]),
        Q("ticket", "That photo shows a pawn ticket. What's the ticket number?", "text", ["0457", "457"], ["Open the picture (Application view)."], where=rc[0]),
        Q("odd", "One photo was taken with a different device. Which model?", "text", other_model, where="exif"),
    ]
    return c.finish("photos", "Pictures don't lie", "A burglary suspect's phone SD card. Photos carry more than pixels - pull the metadata.",
                    qs, "Metadata", level, n_, {"tv": tv[0]}, tags=[tv[0], unit[0], rc[0]])


def c_docmeta(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    author = person(rng)
    editor = person(rng)
    company = rng.choice(["Hale Marine Repair", "Pruitt Roofing LLC", "Navarro Auto Glass"])
    c.filler(5)
    t = c.t(4)
    c.add("letter.docx", A.docx(["You think nobody knows what you did at the marina.", "Pay what you owe by Friday or everyone will.", "- A friend"],
                                "Untitled", author, editor, t - 7200, t, company, revision=7), t)
    c.add("letter.pdf", A.pdf(["You think nobody knows what you did at the marina.", "Pay what you owe by Friday or everyone will."], "letter", author,
                              "Microsoft Word", t + 600), t + 600)
    n = notes(rng, c, "USB stick found in a mailed envelope", "Extortion / threatening letter", "unknown",
              "The victim received a printed, unsigned letter. A USB stick fell out of the envelope.")
    qs = [
        Q("author", "Who is the Author of letter.docx?", "text", author, ["Select the file → File Metadata (from docProps/core.xml)."], where="letter.docx"),
        Q("company", "Which company name is stored in the document?", "text", company, ["The Company field lives in docProps/app.xml."], where="letter.docx"),
        Q("editor", "Who last modified it?", "text", editor, where="letter.docx"),
        Q("rev", "How many times was it saved (revision number)?", "int", 7, where="letter.docx"),
        Q("pdf", "The PDF version was made by which program (Creator)?", "text", ["Microsoft Word"], where="letter.pdf"),
        Q("lesson", "What should the investigator do with the names found?", "choice", "Treat them as leads to corroborate - metadata can be wrong or faked",
          choices=["Treat them as leads to corroborate - metadata can be wrong or faked", "Arrest the author immediately", "Ignore metadata - it's always fake"]),
    ]
    return c.finish("docmeta", "An anonymous letter", "An unsigned threat letter - but documents remember who made them.", qs, "Metadata", level, n,
                    tags=["letter.docx"])


def c_mismatch(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    seller = person(rng)
    c.filler(4)
    for i in range(3):
        c.add(f"Pictures/beach_{i + 1:02d}.jpg", A.exif_jpeg(rng.choice(["beach", "boat", "dog"]), *rng.choice(PHONES), taken=c.t(50 + i)), c.t(50 + i))
    buyers = [person(rng) for _ in range(rng.randint(5, 9))]
    rows = [["Date", "Buyer", "Item", "Paid"]] + [[day(c.t(30 - i)), b, rng.choice(["converter (Prius)", "converter (F-250)", "converter (Accord)"]),
                                                   rng.choice([150, 220, 300, 450])] for i, b in enumerate(buyers)]
    hidden = f"Pictures/beach_{rng.randint(4, 6):02d}.jpg"
    c.add(hidden, A.xlsx(rows, "sales", seller, seller, c.t(31), c.t(2)), c.t(31), c.t(2))
    top = max(rows[1:], key=lambda r: r[3])
    n = notes(rng, c, f"{c.label} USB from a vehicle", "Theft of catalytic converters (organised)", seller,
              "Deputies stopped a truck with cut converters. The USB was in the console.")
    qs = [
        Q("file", "One 'picture' isn't a picture. Which file?", "text", hidden.split("/")[-1],
          ["Results → Extension Mismatch Detected.", "The first bytes (magic number) don't match the .jpg extension."], where="mismatch"),
        Q("type", "What is it really?", "choice", "Excel workbook (xlsx)", choices=["Excel workbook (xlsx)", "PDF document", "Windows executable", "JPEG image"],
          hints=["The file starts with 50 4B 03 04 ('PK') - a ZIP container, used by Office files."], where=hidden),
        Q("buyers", "How many sales are recorded?", "int", len(buyers), where=hidden),
        Q("top", "Which buyer paid the most?", "text", [top[1]] if sum(1 for r in rows[1:] if r[3] == top[3]) == 1 else [r[1] for r in rows[1:] if r[3] == top[3]],
          ["Sort by the Paid column in your head (or a notepad)."], where=hidden),
        Q("why", "How does the tool spot this?", "choice", "It compares the file signature (magic bytes) with the extension",
          choices=["It compares the file signature (magic bytes) with the extension", "It looks at the file size", "It opens it in Excel", "It checks the file name length"]),
    ]
    return c.finish("mismatch", "Not a beach picture", "A converter-theft ring's USB stick. The ledger has to be somewhere.", qs, "Hiding data", level, n,
                    {"hidden": hidden}, tags=[hidden])


def c_carving(seed, level=1):
    c = Ctx(seed, level, label="NO NAME")
    rng = c.rng
    suspect = person(rng)
    c.add("readme.txt", b"\n", c.t(1))
    # leftovers of an earlier file system: no directory entries at all
    remnants = [("receipt", None), ("tv_trunk", None), ("storage", None)][: 2 + (level >= 2)]
    for pic, _ in remnants:
        c.w.raw_unallocated(A.exif_jpeg(pic, *rng.choice(PHONES), taken=c.t(rng.randint(3, 9))), skip=rng.randint(3, 40))
    c.w.raw_unallocated(A.pdf(["Bill of sale", f"Seller: {suspect}", "Item: 65in Samsung TV, serial 0X7Q5", "Price: $180 cash"], "Bill of sale", suspect,
                              "Word", c.t(4)), skip=rng.randint(5, 30))
    n = notes(rng, c, "SD card, freshly formatted", "Burglary - trafficking stolen goods", suspect, "The suspect said the card was 'always empty'.")
    qs = [
        Q("files", "How many files does the file system show (not counting folders)?", "int", 1, where="tree"),
        Q("jpgs", "Carve the unallocated space. How many JPEG pictures come back?", "int", len(remnants),
          ["Unallocated Space → carved files ($CarvedFiles). In Autopsy enable the PhotoRec Carver ingest module."],
          "Formatting (quick) rebuilds an empty directory but leaves old data in place. Carvers find files by their headers and footers.", where="carved"),
        Q("pdf", "A PDF was carved too. Who is the seller on it?", "text", suspect, where="carved"),
        Q("serial", "What TV serial number is on the bill of sale?", "text", "0X7Q5", where="carved"),
        Q("names", "Do carved files keep their original names and dates?", "choice", "No - names and dates lived in the directory entries, which are gone",
          choices=["No - names and dates lived in the directory entries, which are gone", "Yes, always", "Only the names"]),
    ]
    return c.finish("carving", "Always empty", "A suspect's 'empty' SD card. Empty file system, maybe - empty card, no.", qs, "Recovery", level, n)


def c_browser(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    user = rng.choice(["dhale", "tpruitt", "knavarro", "mboone"])
    suspect = person(rng)
    base = "Triage/C/Users/" + user + "/AppData/Local/Google/Chrome/User Data/Default"
    term = rng.choice(["how to remove tracking chip from tv", "sell tv no questions asked", "pawn shops near kemah that dont check serial"])
    visits = []
    t = c.t(9)
    sites = [("https://www.facebook.com/marketplace/", "Marketplace | Facebook"), ("https://www.youtube.com/", "YouTube"),
             ("https://weather.gov/hgx/", "Houston/Galveston weather"), ("https://www.espn.com/", "ESPN")]
    for i in range(30):
        u, ti = rng.choice(sites)
        visits.append((t + i * rng.randint(300, 4000), u, ti, rng.random() < 0.3))
    q = "https://www.google.com/search?q=" + term.replace(" ", "+")
    pawn = "https://quick-cash-pawn.example/sell"
    for k in range(rng.randint(3, 6)):
        visits.append((t + 86400 + k * 1800, pawn, "Quick Cash Pawn - Sell Electronics", k == 0))
    dl_name = rng.choice(["serial_number_changer.zip", "bill_of_sale_template.docx"])
    dls = [(t + 86400 * 2, "https://files-share.example/" + dl_name, f"C:\\Users\\{user}\\Downloads\\{dl_name}", rng.randint(20000, 90000),
            "application/zip" if dl_name.endswith("zip") else "application/vnd.openxmlformats-officedocument.wordprocessingml.document")]
    c.add(base + "/History", A.chrome_history(visits, dls, [(t + 3600, term, q)]), t + 86400 * 2)
    c.add("Triage/collection_log.txt", f"Triage collection by Deputy {rng.choice(LAST)} - KAPE-style copy of user profile '{user}'.\n".encode(), c.t(0))
    mc = {}
    for v in visits:
        mc[v[1]] = mc.get(v[1], 0) + 1
    most = max(mc.items(), key=lambda kv: kv[1])
    n = notes(rng, c, "Triage USB (copied user profile from the suspect's laptop)", "Burglary - trafficking stolen goods", suspect)
    qs = [
        Q("term", "What did the user search for on Google?", "text", term, ["Results → Web Search, or open the History database (keyword_search_terms)."], where="web_search"),
        Q("pawn", "How many times did the user visit the Quick Cash Pawn 'sell' page?", "int", mc[pawn], ["Results → Web History, filter for the domain."], where="web_history"),
        Q("dl", "What file did the user download?", "text", dl_name, ["Results → Web Downloads."], where="web_downloads"),
        Q("db", "Chrome keeps history in which kind of file?", "choice", "An SQLite database called History", choices=["An SQLite database called History", "A text log", "The registry", "An XML file"]),
        Q("time", "Chrome stores times as microseconds since what date?", "choice", "1 January 1601 (WebKit / Windows epoch)",
          choices=["1 January 1601 (WebKit / Windows epoch)", "1 January 1970 (Unix epoch)", "1 January 1980 (FAT epoch)"]),
    ]
    return c.finish("browser", "What were you looking for?", "A deputy copied the suspect's Chrome profile with a triage tool. Read the browsing history.",
                    qs, "Internet", level, n, {"term": term})


def c_email(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    victim = person(rng)
    sender_name = person(rng)
    vaddr = victim.split()[0].lower() + "@bayside-mail.example"
    evil = f"{rng.choice(['truth', 'watcher', 'justice'])}{rng.randint(10, 99)}@{rng.choice(['protonmail.example', 'anonmail.example'])}"
    ip = f"198.51.100.{rng.randint(10, 250)}"
    msgs = []
    t = c.t(14)
    for i in range(rng.randint(4, 7)):
        if i % 2 == 0:
            msgs.append(A.make_email(f"Unknown <{evil}>", vaddr, rng.choice(["I see you", "Last warning", "Pay up", "Tick tock"]),
                                     "You know what this is about. 2 bitcoin or the photos go to your boss.", t + i * 86400, ip=ip, helo="vps-77.example",
                                     reply_to=f"payments.{evil}" if i == 0 else None))
        else:
            msgs.append(A.make_email(f"Shop <deals@marine-supply.example>", vaddr, "Weekly deals", "15% off bilge pumps", t + i * 86400, ip="192.0.2.44",
                                     helo="mail.marine-supply.example"))
    att = rng.choice(["proof.jpg", "screenshot_0001.jpg"])
    msgs.append(A.make_email(f"Unknown <{evil}>", vaddr, "Proof", "Believe me now?", t + 8 * 86400, ip=ip, helo="vps-77.example",
                             attachments=[(att, A.exif_jpeg("parking", "Google", "Pixel 8", taken=t + 7 * 86400), "image/jpeg")]))
    c.add("Thunderbird/Profiles/x7k2.default/Mail/Local Folders/Inbox", A.mbox(msgs), t + 8 * 86400)
    c.filler(3)
    threats = sum(1 for m in msgs if evil.encode() in m.split(b"\n\n")[0] or evil.encode() in m[:600])
    n = notes(rng, c, f"Export of {victim}'s mailbox (victim consent)", "Extortion by e-mail", "unknown")
    qs = [
        Q("addr", "Which e-mail address sends the threats?", "text", evil, ["Results → E-Mail Messages.", "Look at the From of the threatening ones."], where="email"),
        Q("count", "How many messages came from that address?", "int", threats, where="email"),
        Q("ip", "Which IP address did the threats come from (Received header)?", "text", ip, ["Read the Received line of a threat."], where="email"),
        Q("att", "One threat has an attachment. What is it called?", "text", att, where="email"),
        Q("reply", "The first threat asks replies to go somewhere else. Which address (Reply-To)?", "text", f"payments.{evil}", where="email"),
        Q("next", "What legal process gets subscriber records for that IP / account?", "choice", "A subpoena or court order to the provider",
          choices=["A subpoena or court order to the provider", "Ask nicely on social media", "Hack the account", "Nothing can be done"]),
    ]
    return c.finish("email", "Pay up or else", "An extortion victim exported their mailbox for us. Work the threats.", qs, "Communications", level, n,
                    {"evil": evil, "ip": ip})


def c_hashset(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    eng = person(rng)
    designs = {}
    for i, part in enumerate(["rotor housing", "impeller", "shaft seal", "gearbox cover", "mount bracket", "control board"]):
        data = A.pdf([f"NIGHTJAR pump - {part}", f"Drawing NJ-{100 + i}", "CONFIDENTIAL - Gulfway Pumps", TRAINING], f"NJ-{100 + i}", "Gulfway Engineering",
                     "SolidWorks", c.t(200 + i))
        designs[f"NJ-{100 + i}_{part.replace(' ', '_')}.pdf"] = data
    known_bad = {hashlib.md5(d).hexdigest(): n for n, d in designs.items()}
    taken = rng.sample(list(designs), rng.randint(3, 5))
    renamed = rng.choice(taken)
    c.filler(5)
    for nm in taken:
        new = nm if nm != renamed else rng.choice(["fishing_trip.pdf", "boat_manual.pdf", "tax_2025.pdf"])
        c.add(f"Backup/{new}", designs[nm], c.t(8))
    c.add("Backup/notes.txt", b"send to the buyer in Monterrey after the 15th\n", c.t(6))
    hs = "\n".join(sorted(known_bad)) + "\n"
    n = notes(rng, c, f"{c.label} USB from {eng}'s laptop bag", "Theft of trade secrets (Gulfway Pumps NIGHTJAR design files)", eng,
              "Gulfway gave us an MD5 hash list of their confidential drawings (hash set 'NIGHTJAR'). Find any copies, even renamed.")
    renamed_new = next(p for p in c.files if c.files[p] == designs[renamed]).split("/")[-1]
    qs = [
        Q("hits", "Import the NIGHTJAR hash set. How many files match?", "int", len(taken),
          ["Hash sets → import the list from the case folder → run the hash lookup.", "Results → Hashset Hits."], where="hashset"),
        Q("renamed", "One match has an innocent-looking name. Which file?", "text", renamed_new, where="hashset"),
        Q("orig", "Which drawing number is it really? (NJ-###)", "text", renamed.split("_")[0], ["Open it - the content says which drawing it is."], where="hashset"),
        Q("why", "Why do hash sets find renamed files?", "choice", "The hash is calculated from the content, not the name",
          choices=["The hash is calculated from the content, not the name", "Autopsy guesses from the size", "Renaming doesn't really change the name"]),
        Q("plan", "Where did the suspect plan to send them?", "text", ["Monterrey"], where="Backup/notes.txt"),
    ]
    return c.finish("hashset", "Known files", "Gulfway Pumps says its NIGHTJAR drawings were stolen. They gave us hashes, not file names.", qs, "Known files",
                    level, n, {"taken": taken}, hashset={"name": "NIGHTJAR", "md5s": sorted(known_bad), "text": hs})


def c_keywords(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    clerk = person(rng)
    accts = sorted({f"ACCT-{rng.randint(1000000, 9999999)}" for _ in range(rng.randint(6, 11))})
    c.filler(5)
    lines = [f"{a} -> moved ${rng.randint(400, 9000)} to Pelican Holdings" for a in accts[:len(accts) - 2]]
    c.add("Desktop_copy/transfers_q3.txt", ("\n".join(lines) + "\n").encode(), c.t(20))
    c.add("Desktop_copy/fees.xlsx", A.xlsx([["Account", "Fee"]] + [[a, rng.randint(10, 90)] for a in accts[-3:]], "fees", clerk, clerk, c.t(25), c.t(22)), c.t(22))
    c.add("Desktop_copy/meeting.docx", A.docx(["Pelican Holdings - do not mention in email", "Use the side ledger"], "notes", clerk, clerk, c.t(18), c.t(18)), c.t(18))
    pel_files = ["Desktop_copy/transfers_q3.txt", "Desktop_copy/meeting.docx"]
    n = notes(rng, c, f"{c.label} USB from {clerk}'s desk drawer", "Embezzlement from Bayside Credit Union", clerk,
              "Auditors think money went to a shell company. Account numbers look like ACCT-1234567.")
    qs = [
        Q("count", "Search with a regular expression for account numbers (ACCT- followed by 7 digits). How many DIFFERENT account numbers are on the stick?", "int",
          len(accts), ["Keyword Search → Regular Expression: ACCT-\\d{7}", "Count unique values, not hits."], where="keyword"),
        Q("shell", "Which company receives the money?", "text", ["Pelican Holdings"], where="keyword"),
        Q("files", "How many files mention that company?", "int", len(pel_files), ["Keyword search for the company name (exact or substring)."], where="keyword"),
        Q("regex", "Which regex matches an ACCT number?", "choice", r"ACCT-\d{7}", choices=[r"ACCT-\d{7}", r"ACCT-\w", "ACCT*", r"\d{7}-ACCT"]),
    ]
    return c.finish("keywords", "Follow the account numbers", "An embezzlement case. Lists of account numbers hide in plain text - search for them.", qs,
                    "Search", level, n, keywords=["Pelican Holdings", r"ACCT-\d{7}"], tags=pel_files)


def c_timeline(seed, level=1):
    c = Ctx(seed, level)
    rng = c.rng
    suspect = person(rng)
    c.filler(6)
    crime = c.t(3, 1)
    seq = [("Plans/route.txt", b"Leave 1:30am. Back gate. Camera faces east.\n", crime - 86400 * 2),
           ("Plans/list.txt", b"- generator\n- 2 outboards\n- tool chest\n", crime - 3600 * 20),
           ("Plans/buyer.txt", b"Buyer meets at the dike Sunday.\n", crime + 3600 * 5)]
    for p, d, t in seq:
        c.add(p, d, t)
    n = notes(rng, c, f"{c.label} USB", "Burglary of a marina storage yard", suspect, f"The yard was broken into on {day(crime)} at about 01:45.")
    qs = [
        Q("first", "Which file in Plans was created first?", "text", "route.txt", ["Timeline view, or sort the folder by Created time."], where="timeline"),
        Q("after", "Which Plans file was created AFTER the break-in?", "text", "buyer.txt", where="timeline"),
        Q("on", f"How many files (anywhere) were created on {day(seq[1][2])}?", "int", sum(1 for p, t in c.times.items() if day(t) == day(seq[1][2])),
          ["Timeline → that date."], where="timeline"),
        Q("mac", "In 'MAC times', what do M, A and C stand for on a FAT file system?", "choice", "Modified, Accessed, Created",
          choices=["Modified, Accessed, Created", "Moved, Archived, Copied", "Main, Alternate, Cache"]),
        Q("acc", "FAT records the 'Accessed' time with what precision?", "choice", "Date only - no time of day",
          choices=["Date only - no time of day", "Seconds", "Milliseconds"]),
    ]
    return c.finish("timeline", "Before and after", "A marina break-in. When were the plans written - before or after?", qs, "Timeline", level, n,
                    tags=[p for p, _d, _t in seq])


def c_ransom(seed, level=1):
    c = Ctx(seed, level, label="OFFICE_BKP")
    rng = c.rng
    biz = rng.choice(["Seabrook Dental", "Kemah Kayak Rentals", "Bayou Title Co."])
    ext = rng.choice([".locked", ".crypt", ".bayside"])
    wallet = "bc1q" + "".join(rng.choice("023456789acdefghjklmnpqrstuvwxyz") for _ in range(30))
    contact = f"restore{rng.randint(100, 999)}@onionmail.example"
    hit = c.t(2, 1)
    n_enc = rng.randint(8, 15)
    for i in range(n_enc):
        nm = rng.choice(["invoice", "patient_ledger", "schedule", "payroll", "contract", "tax"]) + f"_{i:02d}" + rng.choice([".xlsx", ".docx", ".pdf"])
        c.add(f"Shared/{nm}{ext}", bytes(rng.randint(0, 255) for _ in range(rng.randint(3000, 9000))), hit + i * 7, hit + i * 7)
    note = f"YOUR FILES ARE ENCRYPTED\n\nAll files on this drive were encrypted with {ext} extension.\nSend 0.4 BTC to {wallet}\nContact: {contact}\n{TRAINING}\n"
    c.add("Shared/README_RESTORE_FILES.txt", note.encode(), hit + n_enc * 7 + 30)
    c.add("Shared/old_logo.png", b"\x89PNG\r\n\x1a\n" + bytes(200), c.t(200))
    n = notes(rng, c, f"{biz}'s backup USB drive", "Ransomware (computer intrusion)", "unknown",
              f"{biz} found its files renamed and a note. The backup stick was plugged in at the time.")
    qs = [
        Q("ext", "What extension was added to the encrypted files?", "text", [ext, ext[1:]], where="Shared"),
        Q("count", "How many files were encrypted?", "int", n_enc, ["Count files with that extension (Views → File Types → By Extension)."], where="Shared"),
        Q("note", "What is the ransom note called?", "text", "README_RESTORE_FILES.txt", where="Shared"),
        Q("contact", "Which contact address does the note give?", "text", contact, where="Shared/README_RESTORE_FILES.txt"),
        Q("when", "On what date did the encryption happen? (YYYY-MM-DD)", "date", day(hit), ["Modified times of the encrypted files."], where="timeline"),
        Q("entropy", "Why can't the Text view show anything useful in the encrypted files?", "choice", "Encrypted data looks random (high entropy)",
          choices=["Encrypted data looks random (high entropy)", "They are compressed images", "The stick is damaged"]),
    ]
    return c.finish("ransom", "Your files are encrypted", f"{biz} got hit. The backup stick was attached - document what happened.", qs, "Incident", level, n,
                    {"ext": ext}, tags=["Shared/README_RESTORE_FILES.txt"])


def c_insider(seed, level=2):
    c = Ctx(seed, level)
    rng = c.rng
    emp = person(rng)
    c.filler(5, "Personal")
    designs = {}
    for i, part in enumerate(["valve body", "flow sensor", "pump curve"]):
        designs[f"NJ-2{i:02d}.pdf"] = A.pdf([f"NIGHTJAR - {part}", "CONFIDENTIAL - Gulfway Pumps", TRAINING], f"NJ-2{i:02d}", "Gulfway Engineering", "SolidWorks", c.t(300))
    for nm, d in designs.items():
        c.add(f"Work/{nm}", d, c.t(10))
    c.w.delete(f"Work/{list(designs)[0]}")
    comp = rng.choice(["Shoreline Pumps", "Tidewater Fluidics"])
    c.add("Personal/offer.pdf", A.pdf([f"Offer of employment - {emp}", f"{comp}", "Bonus: $25,000 on delivery of 'reference materials'"], "Offer", f"HR {comp}",
                                      "Word", c.t(20)), c.t(20))
    user = emp.split()[0][0].lower() + emp.split()[1].lower()
    c.add(f"Triage/C/Users/{user}/AppData/Local/Google/Chrome/User Data/Default/History",
          A.chrome_history([(c.t(9), "https://mega-share.example/upload", "Upload files", True)], [],
                           [(c.t(9), "how to remove metadata from pdf", "https://www.google.com/search?q=remove+metadata+pdf")]), c.t(9))
    known = sorted(hashlib.md5(d).hexdigest() for d in designs.values())
    n = notes(rng, c, f"{c.label} USB from {emp}", "Theft of trade secrets", emp, "Gulfway's NIGHTJAR hash set applies.")
    qs = [
        Q("hits", "How many NIGHTJAR drawings are on the stick, counting deleted ones?", "int", 3, ["Import the hash set; deleted files are hashed too."], where="hashset"),
        Q("deleted", "Which one was deleted?", "text", list(designs)[0], where="deleted"),
        Q("comp", "Which company offered a bonus for 'reference materials'?", "text", comp, where="Personal/offer.pdf"),
        Q("search", "What did the user search for?", "text", "how to remove metadata from pdf", where="web_search"),
        Q("site", "Which site did they open to upload files?", "text", ["mega-share.example", "https://mega-share.example/upload"], where="web_history"),
    ]
    return c.finish("insider", "Capstone: the insider", "Everything at once: deleted files, a hash set, documents and browser history.", qs, "Capstone", level, n,
                    hashset={"name": "NIGHTJAR", "md5s": known, "text": "\n".join(known) + "\n"}, tags=[f"Work/{x}" for x in designs] + ["Personal/offer.pdf"])


CASES = {
    "orientation": (c_orientation, "Basics", 1), "integrity": (c_integrity, "Procedure", 1), "deleted": (c_deleted, "Recovery", 1),
    "carving": (c_carving, "Recovery", 2), "photos": (c_photos, "Metadata", 1), "docmeta": (c_docmeta, "Metadata", 1), "timeline": (c_timeline, "Timeline", 2),
    "mismatch": (c_mismatch, "Hiding data", 1), "keywords": (c_keywords, "Search", 2), "hashset": (c_hashset, "Known files", 2),
    "browser": (c_browser, "Internet", 2), "email": (c_email, "Communications", 2), "ransom": (c_ransom, "Incident", 2), "insider": (c_insider, "Capstone", 3),
}


def build(name, seed, level=1, **kw):
    fn = CASES[name][0]
    return fn(seed, level, **kw) if kw else fn(seed, level)
