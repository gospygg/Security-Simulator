"""Act 3, beat 21 - Who Exported? (SOC, insider investigation). RouteMaster's export audit log, endpoint DLP and the proxy, over 7 days:
one dispatch lead runs the 'Full detail' export at night and the file goes to a personal file-sharing site and a USB stick. Distractors: the
weekly billing export, a day-shift lead's normal exports. The response must be covert - acting against the person now tips them off.
Sets c2_found, c2_tipped."""
import random

from .. import world as W
from ..util import F_text, F_checks, F_select, F_radio, F_area, raw, g_eq, g_checks, g_keywords
from . import soc

META = {"id": "c2", "n": 21, "title": "Who Exported?", "desk": "soc", "where": "SOC - insider investigation", "clock": "Mon 19 Oct · 13:00 CDT",
        "from": "Dana Okafor, CISO", "role": "Investigating analyst (case INS-2026-01)",
        "brief": "Twelve people can run RouteMaster's 'Full detail' export. Dana has given you read access to its audit log, the endpoint DLP alerts and the "
                 "proxy log, for this case only. Find who is taking the data and how it leaves. Then preserve the evidence - quietly. Nobody outside the case "
                 "group knows yet.",
        "objectives": ["Find who runs the 'Full detail' export at odd times", "Find how the file leaves Kestrel", "Rule out the legitimate exports",
                       "Preserve the evidence without tipping anyone off", "Write it up for the case group"]}
NOW = W.cdt(W.MON3, "13:00")
LEADS = {"tkeller": ("KST-DSP-101", "10.10.20.1", "night"), "jnguyen": ("KST-DSP-104", "10.10.20.4", "day"), "rdelgado": ("KST-DSP-114", "10.10.20.14", "day"),
         "aharris": ("KST-DSP-107", "10.10.20.7", "day"), "lortega": ("KST-DSP-112", "10.10.20.12", "night")}
DISPATCHERS = ["mtorres", "bfoster", "cmills", "kpham", "sgarcia", "pcole", "dlee", "hkhan"]
NIGHTS = [(W.FRI3 - 7 * 86400, "21:47"), (W.FRI3 - 6 * 86400, "22:05"), (W.MON3 - 86400, "21:52"), (W.MON3, "00:14")]   # Fri 16, Sat 17, Sun 18, Mon 19 (early)


def events(F):
    rng = random.Random(1019)
    t0 = NOW - 7 * 86400
    ev = []

    def add(**kw):
        ev.append(kw)
    # everyday 'Today's loads' exports by dispatchers, day and night shift
    for dd in range(7):
        base = W.MON3 - (7 - dd) * 86400
        for u in DISPATCHERS + list(LEADS):
            for _ in range(rng.randint(1, 3)):
                h = rng.choice([7, 8, 9, 10, 12, 13]) if u not in ("tkeller", "lortega") else rng.choice([18, 19, 20, 21, 23])
                add(_time=W.cdt(base, f"{h:02d}:{rng.randint(0, 59):02d}"), index="routemaster", sourcetype="routemaster:audit", user=u, action="export",
                    report="Today's loads", rows=rng.randint(30, 140), format="xlsx", src_host=LEADS.get(u, ("KST-DSP-1%02d" % rng.randint(20, 60),))[0])
    # legitimate 'Full detail' exports: day leads at the start of shift, small
    for u in ("jnguyen", "rdelgado", "aharris"):
        for dd in range(7):
            if rng.random() < 0.6:
                add(_time=W.cdt(W.MON3 - (7 - dd) * 86400, f"06:{rng.randint(10, 50)}"), index="routemaster", sourcetype="routemaster:audit", user=u,
                    action="export", report="Full detail", rows=rng.randint(40, 90), format="xlsx", src_host=LEADS[u][0], filter="My region - today")
    # the weekly billing export (Finance, Friday) - big, but scheduled and internal
    add(_time=W.cdt(W.FRI3 - 7 * 86400, "06:00"), index="routemaster", sourcetype="routemaster:audit", user="svc_routemaster", action="scheduled_export",
        report="Weekly billing", rows=4180, format="csv", src_host="APP01", destination="\\\\FS01\\Finance\\Billing\\")
    # the insider: 'Full detail', all regions, all open loads, after midnight or late evening, then out via filedrop and USB
    for k, (dday, hhmm) in enumerate(NIGHTS):
        t = W.cdt(dday, hhmm, 7)
        n = rng.randint(1900, 2300)
        fn = f"loads_{k + 1}.csv"
        add(_time=t, index="routemaster", sourcetype="routemaster:audit", user=W.INSIDER, action="export", report="Full detail", rows=n, format="csv",
            src_host=W.INSIDER_HOST[0], filter="All regions - all open loads")
        add(_time=t + 95, index="dlp", sourcetype="endpoint:dlp", user=W.INSIDER, host=W.INSIDER_HOST[0], action="upload", channel="browser",
            destination=W.FILEDROP, file=fn, bytes=n * 410, policy="Customer data - monitor only", verdict="allowed")
        add(_time=t + 92, index="proxy", sourcetype="proxy", user=W.INSIDER, src_ip=W.INSIDER_HOST[1], method="POST", url=f"https://{W.FILEDROP}/api/v1/upload",
            dest_host=W.FILEDROP, dest_ip=W.FILEDROP_IP, bytes_out=n * 410, status=200, category="Personal file storage", action="allowed")
        if k in (1, 3):
            add(_time=t + 300, index="dlp", sourcetype="endpoint:dlp", user=W.INSIDER, host=W.INSIDER_HOST[0], action="usb_copy", channel="removable",
                destination=f"E:\\ (SanDisk Ultra, serial {W.USB_SERIAL})", file=fn, bytes=n * 410, policy="Customer data - monitor only", verdict="allowed")
    # noise: other uploads and USB copies
    for _ in range(14):
        u = rng.choice(DISPATCHERS)
        add(_time=t0 + rng.randint(0, 7 * 86400), index="dlp", sourcetype="endpoint:dlp", user=u, host="KST-DSP-1%02d" % rng.randint(20, 60), action="upload",
            channel="browser", destination="kestrel.sharepoint.example", file=rng.choice(["rate_sheet.xlsx", "driver_roster.pdf", "BOL_scan.pdf"]),
            bytes=rng.randint(20000, 900000), policy="Customer data - monitor only", verdict="allowed")
    add(_time=W.cdt(W.MON3 - 2 * 86400, "10:12"), index="dlp", sourcetype="endpoint:dlp", user="aharris", host="KST-DSP-107", action="usb_copy", channel="removable",
        destination="E:\\ (Kingston DataTraveler, IT-issued, encrypted)", file="dock_photos.zip", bytes=48_000_000, policy="Customer data - monitor only", verdict="allowed")
    for _ in range(320):
        u = rng.choice(DISPATCHERS + list(LEADS))
        add(_time=t0 + rng.randint(0, 7 * 86400), index="proxy", sourcetype="proxy", user=u, src_ip=f"10.10.20.{rng.randint(1, 60)}", method=rng.choice(["GET", "GET", "POST"]),
            url="https://" + rng.choice(["outlook.office.example/mail/", "maps.example/route", "weather.example/gulf", f"{W.TMS}/loads", "dat-loadboard.example/search"]),
            dest_host="", dest_ip=f"198.51.100.{rng.randint(150, 199)}", bytes_out=rng.randint(300, 9000), status=200, category="Business", action="allowed")
    for e in ev:
        if not e.get("dest_host") and e.get("url"):
            e["dest_host"] = e["url"].split("/")[2]
        raw(e)
    ev.sort(key=lambda e: e["_time"])
    return ev


_EV = []


def ev_cached(F):
    if not _EV:
        _EV.append(events(F))
    return _EV[0]


INTEL = {W.FILEDROP: ("-", "TLP:CLEAR", "Kestrel web filter", "Personal file-sharing service. Free accounts, files kept 30 days. Not used by Kestrel for business."),
         W.FILEDROP_IP: ("-", "TLP:CLEAR", "Kestrel web filter", f"Hosts {W.FILEDROP}.")}
ACTIONS = [
    ("hold", f"Ask Legal to put {W.INSIDER}'s mailbox and OneDrive on litigation hold (silent)", "Nothing is deleted from them from now on - and he isn't notified."),
    ("image", f"Ask IT to take a forensic image of {W.INSIDER_HOST[0]} tonight, framed as a routine hardware swap", "Ironbark images the disk after his shift; he gets an identical PC."),
    ("block", f"Block {W.FILEDROP} for everyone at the proxy, as a routine category change", "Personal file storage joins the blocked categories for the whole company."),
    ("case", "Hand your findings to the case group (Dana, Legal, HR) only", "Logged in INS-2026-01; nobody else sees it."),
    ("disable", f"Disable {W.INSIDER}'s account now", "He can't log in tonight."),
    ("ask", f"E-mail {W.INSIDER} to ask why he exports 'Full detail' at night", "He gets your e-mail at 13:20."),
    ("lortega", "Open the same case on lortega, the other night-shift lead", "lortega's activity is added to the case."),
]
REQUIRED = ["hold", "image", "case"]
REPORT = [
    F_text("who", "Who is taking the data? (user name)", "user name"),
    F_select("report", "Which RouteMaster report?", ["Full detail", "Today's loads", "Weekly billing", "Driver roster"]),
    F_checks("how", "How does it leave Kestrel? (Select all that apply)", [("web", f"Uploaded to {W.FILEDROP}"), ("usb", "Copied to a USB stick"),
                                                                           ("mail", "E-mailed to a personal address"), ("print", "Printed")]),
    F_text("nights", "On how many nights did he run it?", "number"),
    F_text("serial", "The USB stick's serial number", "serial"),
    F_radio("billing", "The 'Weekly billing' export has 4,180 rows. Why isn't it part of the case?",
            ["It's a scheduled job writing to Finance's file share, not a person sending data out",
             "It has more rows, so it would have been spotted long before now",
             "Finance staff are exempt from the export rules, so it can't be investigated",
             "CSV files can't hold seal numbers or dock doors, so it can't be the source"]),
    F_radio("why_quiet", "Why not just disable his account now?",
            ["He'd know he's been caught - and could destroy evidence before it's preserved",
             "Disabling an account needs a court order in Texas, so it would take weeks",
             "His account is needed to keep RouteMaster's scheduled jobs running at night",
             "Only HR can disable an account, and HR hasn't been told about the case yet"]),
    F_area("summary", "Findings for the case group", "Who, what, when, how it left, and what you preserved.", 5),
]
KEYS = {f["id"] for f in REPORT}


def view(st, F, d):
    a = {"id": "INS-2026-01", "title": "Insider investigation: RouteMaster 'Full detail' data for sale", "severity": "High", "time": NOW, "rule": "Case (confidential)",
         "user": "-", "detail": "Kestrel manifests with seal numbers and dock doors are being sold in a paid channel since Saturday 17 October. Only the "
                                "'Full detail' export holds those fields. Twelve people can run it."}
    idx = "index=routemaster (RouteMaster audit: exports) · index=dlp (endpoint DLP: uploads, USB copies) · index=proxy (web)"
    return soc.desk(st, a, [["Case", "INS-2026-01 - confidential: Dana, Priya (Legal), HR director, you"], ["Window", "Last 7 days"], ["Log sources", idx]],
                    {"title": "Who can run 'Full detail'", "text": "Dispatch leads and managers. Shifts from the roster:", "rows": [
                        ["jnguyen, rdelgado, aharris", "Day leads, 06:00-14:00"], ["tkeller, lortega", "Night leads, 18:00-02:00"],
                        ["7 managers", "Office hours, rarely export"]]},
                    idx, "index=routemaster report=\"Full detail\"", ACTIONS, REPORT,
                    hint="index=routemaster report=\"Full detail\" | stats count sum(rows) by user", days=7)


def _outcome(a):
    return {"hold": "Legal confirms the hold at 13:40. Microsoft 365 keeps everything from now on.", "image": "Ironbark will image KST-DSP-101 at 02:30 tonight.",
            "block": f"{W.FILEDROP} is blocked company-wide from 14:00, along with the rest of the category.", "case": "Findings logged in INS-2026-01.",
            "disable": f"{W.INSIDER}'s account is disabled at 13:15. At 13:22 his manager asks IT why.",
            "ask": "He replies at 13:31: 'Planning for the week - why?' At 13:34 his OneDrive starts deleting files.",
            "lortega": "lortega's exports are all 'Today's loads', in her region, during her shift."}[a]


def act(st, op, body, F, d):
    return soc.act(st, op, body, lambda: ev_cached(F), NOW, INTEL, ACTIONS, _outcome, KEYS, days=7)


def grade(st, F):
    a = st.get("answers") or {}
    acts = set(st.get("actions") or [])
    items = [g_eq("Who", a.get("who"), W.INSIDER, 12, f"{W.INSIDER} ({W.INSIDER_NAME}): 'Full detail', all regions, about 2,000 rows a time - nobody else exports all regions."),
             g_eq("Which report", a.get("report"), "Full detail", 5, ""),
             g_checks("How it left", a.get("how"), ["web", "usb"], ["web", "usb", "mail", "print"], 10, f"Proxy and DLP: POSTs to {W.FILEDROP} every time, and a USB copy twice."),
             g_eq("Nights", a.get("nights"), "4", 6, "Fri 16, Sat 17, Sun 18 and just after midnight Mon 19 - matching the channel's posts."),
             g_eq("USB serial", a.get("serial"), W.USB_SERIAL, 6, "Forensics will look for this serial on his PC."),
             g_eq("The billing export", a.get("billing"), REPORT[5]["options"][0], 7, ""),
             g_eq("Why stay quiet", a.get("why_quiet"), REPORT[6]["options"][0], 8, "")]
    per = round(30 / len(REQUIRED), 1)
    why = {"hold": "Preserve the mailbox and OneDrive before anyone knows.", "image": "The PC holds the USB and browser history.", "case": "Findings go to the case group only."}
    for k in REQUIRED:
        items.append((next(x[1] for x in ACTIONS if x[0] == k), per if k in acts else 0, per, why[k]))
    tipped = bool({"disable", "ask"} & acts)
    items.append(("Stayed covert", 0 if tipped else 8, 8, "Disabling him or asking him directly warned him before the evidence was safe." if tipped else
                  "Blocking the site company-wide as a routine change doesn't single anyone out." if "block" in acts else ""))
    items.append(g_keywords("Findings", a.get("summary"), [[W.INSIDER], ["full detail"], [W.FILEDROP, "usb"], ["hold", "image", "preserve"]], 8, ""))
    return items, {"c2_found": a.get("who", "").strip().lower() == W.INSIDER, "c2_tipped": tipped, "c2_blocked": "block" in acts}


def consequences(F):
    if F.get("c2_tipped"):
        return [f"{W.INSIDER} knows. His OneDrive emptied within minutes - the litigation hold, if it was set, keeps copies; anything not held is gone."]
    return [f"Evidence preserved quietly. {W.INSIDER} works his shift tonight as usual - and Ironbark images his PC at 02:30."]


def story(F):
    return [f"The exports were traced to {W.INSIDER_NAME}, night-shift dispatch lead" + (" - but he was tipped off." if F.get("c2_tipped") else ", without tipping him off.")]


def mentor(st, F):
    return ("Searches run: " + (" || ".join(st.get("history", [])[-5:]) or "none") + "\nResponse actions taken: " + (", ".join(st.get("actions", [])) or "none"))
