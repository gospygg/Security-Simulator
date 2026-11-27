"""Act 3, beat 24 - Desk Drawer (digital forensics, timeline desk). The image of KST-DSP-101: the USB stick's history goes back further than DLP
saw, the files went to it from Downloads, a wallet app, the file-sharing uploads - and in a chat app's cache, the buyer asking about Kestrel's
backups. Branch: if he was tipped off (c2_tipped), a cleaner ran before the image - the browser history is gone, but the file system remembers.
Sets c5_backups (the backup question was found and passed on)."""
from .. import world as W
from ..util import F_select, F_checks, F_radio, F_area, g_eq, g_checks, g_keywords
from . import tabs as T

META = {"id": "c5", "n": 24, "title": "Desk Drawer", "desk": "tabs", "where": "Digital forensics", "clock": "Wed 21 Oct · 09:00 CDT",
        "from": "Marcus Bell, Ironbark Response", "role": "Forensic analyst",
        "brief": f"Ironbark imaged {W.INSIDER_HOST[0]} at 02:30 on Tuesday and built a timeline. Before the case started, a well-meaning IT technician had also "
                 "copied some of the PC's files to a share 'to help'. Marcus wants to know what the image proves about the USB stick, the files and the uploads - "
                 "and whether anything else on it should worry Kestrel.",
        "objectives": ["Decide which collection you can rely on", "Prove the USB stick was used, and since when", "Follow the files from RouteMaster to the stick",
                       "Look for signs of evidence being destroyed", "Find anything else the buyer wanted"]}
U = W.USB_SERIAL


def timeline(F):
    cleaned = bool(F.get("c2_tipped"))
    rows = [
        ("2026-10-03 04:38:12", "Registry", "USBSTOR", f"Disk&Ven_SanDisk&Prod_Ultra\\{U}&0 - first install"),
        ("2026-10-03 04:38:13", "setupapi.dev.log", "Device install", f"USBSTOR\\Disk&Ven_SanDisk&Prod_Ultra\\{U}&0 - drive letter E:"),
        ("2026-10-03 04:39:50", "$MFT", "File created", "C:\\Users\\tkeller\\Downloads\\loads_backup.zip (18.4 MB)"),
        ("2026-10-03 04:41:10", "LNK", "Shortcut created", "Recent\\loads_backup.lnk - target E:\\loads_backup.zip, volume serial 6A1F-22C0"),
        ("2026-10-10 03:56:40", "$MFT", "File created", "C:\\Users\\tkeller\\Downloads\\all_open_loads.csv (21.7 MB)"),
        ("2026-10-10 03:58:03", "LNK", "Shortcut created", "Recent\\all_open_loads.lnk - target E:\\all_open_loads.csv, volume serial 6A1F-22C0"),
        ("2026-10-12 04:20:11", "Prefetch", "First run", "SALTWALLET.EXE-8E21C4A0.pf"),
        ("2026-10-12 04:20:09", "Registry", "Uninstall key", "SaltWallet 2.3 (cryptocurrency wallet) installed for tkeller"),
        ("2026-10-13 03:12:55", "Prefetch", "First run", "CHATAPP.EXE-55B0A1F3.pf (ChatApp Desktop)"),
        ("2026-10-17 02:47:07", "$MFT", "File created", "C:\\Users\\tkeller\\Downloads\\loads_1.csv (0.9 MB)"),
        ("2026-10-18 03:10:44", "LNK", "Shortcut created", "Recent\\loads_2.lnk - target E:\\loads_2.csv, volume serial 6A1F-22C0"),
        ("2026-10-17 18:30:02", "ChatApp cache", "Message", f"{W.BUYER}: 'Good sample. Same time every night? Pay is per drop.'"),
        ("2026-10-18 03:22:15", "ChatApp cache", "Message", f"{W.BUYER}: 'Bonus if you can find out when Kestrel's backups run and who has admin on the backup server.'"),
        ("2026-10-18 03:40:31", "ChatApp cache", "Message", "tkeller: 'IT runs backups Sunday nights I think. Mike Tran's team has the admin. Will ask around.'"),
        ("2026-10-19 05:19:31", "LNK", "Shortcut created", "Recent\\loads_4.lnk - target E:\\loads_4.csv, volume serial 6A1F-22C0"),
        ("2026-10-19 05:21:02", "$Recycle.Bin", "File deleted", "$IR8K2Q1.csv - original C:\\Users\\tkeller\\Downloads\\loads_1.csv"),
    ]
    if cleaned:
        rows += [("2026-10-19 19:05:40", "Prefetch", "First run", "SWEEPCLEAN.EXE-0F11A9B2.pf - 'privacy cleaner'"),
                 ("2026-10-19 19:06:12", "$UsnJrnl", "File deleted", "...\\Edge\\User Data\\Default\\History (browser history database)"),
                 ("2026-10-19 19:06:14", "$UsnJrnl", "File deleted", "$Recycle.Bin\\S-1-5-21-...\\$IR8K2Q1.csv and 11 more"),
                 ("2026-10-19 19:06:20", "Registry", "Value deleted", "Explorer\\RecentDocs - cleared")]
    else:
        rows += [(f"2026-10-{d} {t}", "Browser", "Visit", f"https://{W.FILEDROP}/upload - '{fn}' uploaded")
                 for d, t, fn in [("17", "02:48:39", "loads_1.csv"), ("18", "03:07:13", "loads_2.csv"), ("19", "02:53:41", "loads_3.csv"), ("19", "05:16:09", "loads_4.csv")]]
        rows += [("2026-10-17 19:02:11", "Browser", "Visit", "https://swapcoin.example/sell/btc - 'Sell BTC for USD'")]
    rows += [("2026-10-20 07:01:12", "EVTX", "Security 4800", "Workstation locked (end of shift)"), ("2026-10-20 07:30:00", "Ironbark", "Acquisition", "Disk imaged (02:30 CDT)")]
    rows.sort()
    return [{"cells": list(r), "pin": f"{W.INSIDER_HOST[0]} " + " | ".join(r)} for r in rows]


ACQ = [{"title": "Collection 1 - Ironbark disk image (case INS-2026-01)", "kind": "table", "cols": ["Field", "Value"], "rows": [
           ["Device", f"{W.INSIDER_HOST[0]} - Dell OptiPlex 7010, 256 GB SSD"], ["Collected", "2026-10-20 02:30 CDT, by Marcus Bell; witness Priya Shah (Legal)"],
           ["Method", "Hardware write blocker, E01; PC swapped for an identical one"],
           ["SHA-256 at acquisition", "41d07c9a55e2f8b16c3a9e04d7f2b8c1a6e5d93f0b47c2e81a9d6f3b05c7e4a2"],
           ["SHA-256 verified today", "41d07c9a55e2f8b16c3a9e04d7f2b8c1a6e5d93f0b47c2e81a9d6f3b05c7e4a2"],
           ["Chain of custody", "Bag KST-EV-0044; Ironbark lab safe; every transfer signed"]]},
       {"title": "Collection 2 - IT technician's copy", "kind": "table", "cols": ["Field", "Value"], "rows": [
           ["What", "C:\\Users\\tkeller\\Downloads and Desktop, copied with File Explorer to \\\\FS01\\IT\\temp\\tk\\"],
           ["When", "2026-10-18 16:10 CDT - before the case existed - logged on as an IT admin 'to help find a missing file'"],
           ["Hash", "None taken"], ["Chain of custody", "None - the technician told Legal on Tuesday"]]}]
FIRST = ["2026-10-03 04:38:12", "2026-10-10 03:56:40", "2026-10-16 02:47:07", "2026-10-17 02:47:07"]
REPORT = [
    F_radio("rely", "Which collection can the case rely on?",
            ["Ironbark's image - matching hashes and documented custody",
             "The IT copy - it was taken first, so it shows the files exactly as they were",
             "Both equally - they contain the same files, so it doesn't matter which",
             "Neither - once an IT admin has logged on, the PC can't be used as evidence"]),
    F_select("first", "When was the SanDisk stick first plugged into this PC? (UTC)", FIRST, keep_order=True),
    F_checks("proof", "Which artifacts show files going to the stick? (Select all that apply)", [
        ("usbstor", "USBSTOR registry key with the stick's serial"), ("lnk", "LNK files pointing at E:\\ with the stick's volume serial"),
        ("setupapi", "setupapi.dev.log device install"), ("prefetch", "Prefetch showing SaltWallet.exe ran on 12 Oct"), ("chat", "ChatApp messages with the buyer, from its cache")]),
    F_radio("cleaned", "Is there evidence that someone tried to destroy evidence on this PC?",
            ["Yes - a privacy cleaner ran on 19 Oct, wiping browser history and the Recycle Bin; the $UsnJrnl still records it",
             "No - nothing in the timeline points to evidence being deleted or wiped"]),
    F_radio("buyer", "What else did the buyer want, besides manifests?",
            ["When Kestrel's backups run, and who has admin rights on the backup server",
             "Customer contact lists and the account managers' direct phone numbers",
             "Drivers' home addresses, so trucks could be followed from their depots",
             "Copies of the customer contracts and the rates Kestrel charges them"]),
    F_radio("then", "What do you do with that?",
            ["Tell the case group now, and have Dana warn IT to protect the backups",
             "Note it in the forensic report, which goes to Legal when the whole case is closed",
             "Ask Travis Keller about it in Thursday's interview before telling anyone else",
             "Nothing - it's only a question in a chat, and nobody has touched the backups"]),
    F_area("story", "What the image shows, for Marcus", "", 5),
]
KEYS = {f["id"] for f in REPORT}


def view(st, F, d):
    return {"tabs": [T.records("tl", "🕒 Timeline", f"Super-timeline - {W.INSIDER_HOST[0]} (times in UTC)", ["Time (UTC)", "Source", "Event", "Detail"], timeline(F),
                               note="Houston is UTC-5"),
                     T.docs("acq", "🧾 Collections", ACQ)],
            "report": T.report(st, REPORT, "Submit the analysis") | {"title": f"Forensic analysis - {W.INSIDER_HOST[0]}"}}


def act(st, op, body, F, d):
    if op == "answers":
        return T.answers(st, body, KEYS)
    raise ValueError("Unknown action.")


def grade(st, F):
    a = st.get("answers") or {}
    R = REPORT
    cleaned = R[3]["options"][0 if F.get("c2_tipped") else 1]
    items = [g_eq("Which collection", a.get("rely"), R[0]["options"][0], 12, "Hashes and custody make evidence usable. A drag-and-drop copy changed timestamps and proves nothing."),
             g_eq("First use of the stick", a.get("first"), FIRST[0], 12, "3 October - two weeks before the channel's first post. DLP only covered the last month's alerts it was asked about."),
             g_checks("Artifacts for the stick", a.get("proof"), ["usbstor", "lnk", "setupapi"], ["usbstor", "lnk", "setupapi", "prefetch", "chat"], 14,
                      "USBSTOR and setupapi prove the device; LNK files with its volume serial prove files on it were opened."),
             g_eq("Anti-forensics", a.get("cleaned"), cleaned, 12, "SweepClean at 19:05 UTC, an hour after he was contacted." if F.get("c2_tipped") else "None - he never knew."),
             g_eq("What the buyer wanted", a.get("buyer"), R[4]["options"][0], 15, "The buyer asked about backups and backup admins - that's how ransomware crews plan."),
             g_eq("What you do with it", a.get("then"), R[5]["options"][0], 15, "A threat to the backups can't wait for the end of the case."),
             g_keywords("The story", a.get("story"), [["usb", "sandisk", U], ["lnk", "downloads"], [W.FILEDROP, "upload"], ["backup"]], 20, "")]
    return items, {"c5_backups": a.get("then") == R[5]["options"][0] and a.get("buyer") == R[4]["options"][0]}


def consequences(F):
    if F.get("c5_backups"):
        return ["Dana tells Mike Tran's team today: the backups' admin accounts get new passwords and MFA, and an offline copy is scheduled."]
    return ["The buyer's interest in the backups stays in a forensic report nobody reads until the case closes."]


def story(F):
    return ["Forensics proved the USB stick and the uploads" + (" - and found the buyer asking about Kestrel's backups." if F.get("c5_backups") else ".")]
