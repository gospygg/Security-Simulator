"""Digital Forensics story: 7 chapters at the Bayside County Sheriff's Office Digital Evidence Unit."""

CHAPTERS = [
    {"n": 1, "title": "Evidence handling", "blurb": "Chain of custody, hashing and verification - before anyone looks at a single file."},
    {"n": 2, "title": "Deleted is not gone", "blurb": "Recover deleted files and carve data out of unallocated space."},
    {"n": 3, "title": "Metadata tells on people", "blurb": "EXIF and GPS in photos, authors in documents, and building a timeline."},
    {"n": 4, "title": "Hiding and finding", "blurb": "Renamed files, keyword and regex searches, and hash sets."},
    {"n": 5, "title": "Internet and communications", "blurb": "Browser history, downloads, searches - and e-mail headers."},
    {"n": 6, "title": "Incidents", "blurb": "Ransomware on a backup drive, and a formatted card that wasn't empty."},
    {"n": 7, "title": "The real tool", "blurb": "Same cases, real Autopsy. Then the capstone."},
]


def M(mid, ch, title, case, level, qs, skills=(), brief="", learn="", debrief="", guide=(), seed_base=0, kw=None):
    return {"id": mid, "chapter": ch, "title": title, "case": case, "level": level, "qs": list(qs), "skills": list(skills), "brief": brief,
            "learn": learn, "debrief": debrief, "guide": list(guide), "seed_base": seed_base, "kw": kw or {}}


def ACT(oid, text, act, hint=""):
    return {"id": oid, "type": "ACT", "text": text, "act": act, "hint": hint}


def TAG(oid, text, hint="Select a file → Tag as Notable. Tag only what matters to the case."):
    return {"id": oid, "type": "TAG", "text": text, "hint": hint}


MISSIONS = [
    M("1-1", 1, "Lost and found", "orientation", 1, ["label", "fs", "files", "owner", "md5"],
      [ACT("vol", "Open the data source and read the volume details", "volume", "Click the image at the top of the tree."),
       ACT("hex", "Open any file in the Hex view", "hex")],
      brief="Sgt. Alvarez: 'Welcome to the Digital Evidence Unit. Patrol found a USB stick at the library - find the owner. Easy one, so learn the tool while you're at it.'",
      learn="tool", debrief="Tree on the left, file list in the middle, content viewer at the bottom - same layout as Autopsy. "
                            "Hash first, analyze second, and write down everything you do.",
      guide=["Click the image in the tree: it shows the label, file system and hash values.", "Open each folder, or use Views → File Types.",
             "Select Resume_2026.docx → Metadata tab shows the Author."]),
    M("1-2", 1, "Hash it before you touch it", "integrity", 1, ["md5", "match", "next", "wb", "note"],
      [ACT("verify", "Verify the image hash against the acquisition log", "verify", "Data source → Verify hash.")],
      brief="Evidence intake. The acquisition log has the MD5 taken in the field. Verify before you analyze.", learn="handling", kw={"tampered": False},
      debrief="Hash matches → the copy is identical to what was acquired. Record the verification (date, tool, hash) in your notes - that's part of the chain of custody."),
    M("1-3", 1, "When the hash doesn't match", "integrity", 1, ["md5", "match", "next", "wb"],
      [ACT("verify", "Verify the image hash", "verify")], brief="Another intake. Same procedure - read the result carefully.", learn="handling",
      seed_base=13, kw={"tampered": True},
      debrief="A mismatch means you can't prove the copy is what was seized. Stop, document, escalate - never 'fix' a hash."),
    M("2-1", 2, "The client list walked out", "deleted", 1, ["name", "rows", "total", "by", "why", "motive"],
      [ACT("del", "Open Views → Deleted Files", "deleted"), TAG("tag", "Tag the deleted client list and the document that shows a motive")],
      brief="A departing employee may have taken the client list. Their USB stick came from HR.", learn="deleted",
      debrief="On FAT, deleting marks the directory entry (first byte 0xE5) and frees the clusters. The data sits there until something overwrites it."),
    M("2-2", 2, "Two deletions", "deleted", 2, ["name", "rows", "by", "why"], [ACT("del", "Check the deleted files view", "deleted")],
      brief="Same kind of case, a different employee - and more than one deleted file.", learn="deleted", seed_base=7,
      debrief="Check every deleted entry. Not all of them matter - your report should say which ones do and why."),
    M("2-3", 2, "Always empty", "carving", 1, ["files", "jpgs", "pdf", "serial", "names"], [ACT("carve", "Open the carved files", "carved")],
      brief="The suspect swears this SD card was always empty.", learn="carving",
      debrief="Carving ignores the file system and looks for file signatures (headers/footers) in unallocated space. Names and dates are lost; content isn't."),
    M("3-1", 3, "Pictures don't lie", "photos", 1, ["count", "model", "date", "where", "unit", "nogps", "ticket", "odd"],
      [ACT("exif", "Open Results → EXIF Metadata", "exif"), ACT("gps", "Open Results → GPS / Geolocation", "gps"), TAG("tag", "Tag the three photos that matter to the burglary")],
      brief="A burglary suspect's SD card. The victim's TV is missing.", learn="exif",
      debrief="EXIF ties photos to a device, a time and often a place. It can be stripped or edited - corroborate with other evidence (pawn records, cell data)."),
    M("3-2", 3, "An anonymous letter", "docmeta", 1, ["author", "company", "editor", "rev", "pdf", "lesson"], [ACT("meta", "Open Results → Metadata", "metadata")],
      brief="An unsigned threat letter arrived with a USB stick in the envelope.", learn="metadata",
      debrief="Office files keep author, last-modified-by, company and revision count. Many people forget they're there."),
    M("3-3", 3, "Before and after", "timeline", 2, ["first", "after", "on", "mac", "acc"], [ACT("tl", "Open the Timeline", "timeline")],
      brief="A marina storage yard was broken into. Were the plans written before - or after?", learn="timeline",
      debrief="Timelines put every timestamp in order. Know your file system: FAT stores local time, 2-second resolution, and only a date for 'accessed'."),
    M("4-1", 4, "Not a beach picture", "mismatch", 1, ["file", "type", "buyers", "top", "why"], [ACT("mm", "Open Results → Extension Mismatch", "mismatch"), ACT("hex", "Look at the file's first bytes in Hex", "hex")],
      brief="A converter-theft ring's USB. The ledger has to be somewhere.", learn="signatures",
      debrief="Renaming a file doesn't change its content. File signatures (magic bytes) reveal the real type."),
    M("4-2", 4, "Follow the account numbers", "keywords", 2, ["count", "shell", "files", "regex"], [ACT("kw", "Run a regular-expression keyword search", "regex"),
                                                                                                     TAG("tag", "Tag every file that mentions the shell company")],
      brief="Embezzlement at the credit union. The auditors gave you the account-number format.", learn="keywords",
      debrief="Keyword search reads inside documents, not just names. Regular expressions find patterns: account numbers, phone numbers, e-mail addresses."),
    M("4-3", 4, "Known files", "hashset", 2, ["hits", "renamed", "orig", "why", "plan"], [ACT("hs", "Import the hash set", "hashset")],
      brief="Gulfway Pumps gave us hashes of their stolen drawings, not file names.", learn="hashsets",
      debrief="Hash sets work both ways: known-bad (stolen files, malware, contraband) to find, known-good (NSRL) to ignore."),
    M("5-1", 5, "What were you looking for?", "browser", 2, ["term", "pawn", "dl", "db", "time"], [ACT("web", "Open Results → Web History", "web")],
      brief="A deputy copied the suspect's Chrome profile with a triage tool.", learn="browser",
      debrief="Browser history shows intent: searches, visits, downloads. Chrome keeps it in an SQLite file named History, times in WebKit format."),
    M("5-2", 5, "Pay up or else", "email", 2, ["addr", "count", "ip", "att", "reply", "next"], [ACT("em", "Open Results → E-Mail Messages", "email")],
      brief="An extortion victim exported their mailbox for us.", learn="email",
      debrief="Received headers, Reply-To and Message-ID are where the leads are. The provider has the subscriber - get legal process."),
    M("6-1", 6, "Your files are encrypted", "ransom", 2, ["ext", "count", "note", "contact", "when", "entropy"], [TAG("tag", "Tag the ransom note")],
      brief="A dental office got hit. The backup stick was plugged in.", learn="ransomware",
      debrief="Document scope (how many files, which extension), the note, the contact details and the time - and why offline backups matter."),
    M("6-2", 6, "Formatted, again", "carving", 2, ["jpgs", "pdf", "serial", "names"], [ACT("carve", "Open the carved files", "carved")],
      brief="Another 'empty' card. More left behind this time.", learn="carving", seed_base=21,
      debrief="Quick format = new empty directory, old data still there. Only overwriting (or a full wipe) destroys it."),
    M("7-1", 7, "In Autopsy", "photos", 1, ["model", "date", "where", "ticket"],
      [ACT("real", "Open the case in the real Autopsy (button in the toolbar)", "realtool",
           "If the button can't find Autopsy, set the path in Real tools.")],
      brief="Same skills, real tool. Create an Autopsy case, add the image as a data source, run ingest - answer here.", learn="autopsy", seed_base=99,
      debrief="Autopsy does what you've practiced: file system, deleted files, EXIF/GPS, keyword search, hash sets, timeline - at scale."),
    M("7-2", 7, "Capstone: the insider", "insider", 3, ["hits", "deleted", "comp", "search", "site"],
      [ACT("hs", "Import the hash set", "hashset"), TAG("tag", "Tag every NIGHTJAR drawing and the job offer")],
      brief="Deleted files, a hash set, documents and browser history - one case.", learn="report",
      debrief="Put it together: what happened, when, by whom, and how you know - every finding traceable to a hash-verified source."),
]
BY_ID = {m["id"]: m for m in MISSIONS}
