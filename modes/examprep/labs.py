"""Lab-style performance-based questions.

CompTIA's practice exams include "labs": you launch a simulated machine, use a real-looking tool, then answer questions from what you found.
These two are original scenarios built on the same idea (all names, domains and addresses are fictional - .example domains and
documentation IP ranges). Each seed generates new data, so a retake is a new investigation.

  recon_lab    2.1  external recon of a partner company: whois -> nslookup -> nmap --top-ports 50     (tool: console)
  autopsy_lab  3.3  open a forensic case in an Autopsy-style browser and answer six questions           (tool: autopsy)

The browser side (static/examprep/lab.js) runs the tools from the `world` data; "auto" fields record what the player did.
"""
import re

from .pbq import S, T, C, A, lab

LABS = []

# nmap's most common TCP ports, most common first (nmap-services frequency order, top 100)
TOP_PORTS = [80, 23, 443, 21, 22, 25, 3389, 110, 445, 139, 143, 53, 135, 3306, 8080, 1723, 111, 995, 993, 5900,
             1025, 587, 8888, 199, 1720, 465, 548, 113, 81, 6001, 10000, 514, 5060, 179, 1026, 2000, 8443, 8000, 32768, 554,
             26, 1433, 49152, 2001, 515, 8008, 49154, 1027, 5666, 646, 5000, 5631, 631, 49153, 8081, 2049, 88, 79, 5800, 106,
             2121, 1110, 49155, 6000, 513, 990, 5357, 427, 49156, 543, 544, 5101, 144, 7, 389, 8009, 3128, 444, 9999, 5009,
             7070, 5190, 3000, 5432, 1900, 3986, 13, 1029, 9, 5051, 6646, 49157, 1028, 873, 1755, 2717, 4899, 9100, 119, 37]
SERVICES = {21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "domain", 80: "http", 110: "pop3", 135: "msrpc", 139: "netbios-ssn",
            143: "imap", 443: "https", 445: "microsoft-ds", 587: "submission", 993: "imaps", 995: "pop3s", 1433: "ms-sql-s", 3306: "mysql",
            3389: "ms-wbt-server", 5432: "postgresql", 5900: "vnc", 8080: "http-proxy", 8081: "blackice-icecap", 8443: "https-alt",
            9200: "wap-wsp"}


def _lab(**kw):
    kw["lab"] = True
    LABS.append(kw)
    return kw


# ================================================================================================ 2.1 external recon
def _recon(rng):
    co, dom = rng.choice([("Harborline Freight", "harborline-freight.example"), ("Northgate Supply", "northgate-supply.example"),
                          ("Bluewater Parts", "bluewater-parts.example"), ("Ridgeway Couriers", "ridgeway-couriers.example")])
    providers = [("ns1.cloudhost-dns.example", "ns2.cloudhost-dns.example"), ("dns1.registrar-one.example", "dns2.registrar-one.example"),
                 ("a.ns.fastzone.example", "b.ns.fastzone.example"), ("ns-17.edgedns.example", "ns-84.edgedns.example")]
    ns = rng.choice(providers)
    net = rng.choice(["198.51.100", "203.0.113"])
    hosts_n = rng.sample(range(10, 90), 5)
    web, mail, vpn, legacy, db = (f"{net}.{h}" for h in hosts_n)
    risky = rng.choice([(23, "Telnet", "telnet"), (21, "FTP", "ftp"), (3389, "RDP", "ms-wbt-server"), (445, "SMB", "microsoft-ds")])
    hosts = {
        web: {"name": f"www.{dom}", "ports": {80: "Apache httpd 2.4.62", 443: "Apache httpd 2.4.62 (TLS)"}},
        mail: {"name": f"mail.{dom}", "ports": {25: "Postfix smtpd", 587: "Postfix smtpd", 993: "Dovecot imapd"}},
        vpn: {"name": f"vpn.{dom}", "ports": {443: "OpenVPN-AS web UI", 22: "OpenSSH 9.6"}},
        legacy: {"name": f"files.{dom}", "ports": {risky[0]: {21: "vsftpd 2.3.4", 23: "Linux telnetd", 3389: "Microsoft Terminal Services",
                                                                445: "Samba smbd 3.0.20"}[risky[0]], 80: "Microsoft IIS httpd 7.5"}},
        # only answers on ports outside the top 50 - a top-50 scan reports it as up with nothing open
        db: {"name": "", "ports": {5432: "PostgreSQL DB 9.6", 9200: "Elasticsearch REST API 7.10"}},
    }
    for h in hosts.values():
        h["ports"] = {str(p): [SERVICES.get(p, "unknown"), v] for p, v in h["ports"].items()}
    top50 = set(TOP_PORTS[:50])
    open50 = sorted({int(p) for h in hosts.values() for p in h["ports"] if int(p) in top50})
    created = f"20{rng.randint(12, 21)}-0{rng.randint(1, 9)}-{rng.randint(10, 28)}"
    whois = {dom: (f"Domain Name: {dom.upper()}\nRegistry Domain ID: D{rng.randint(10**8, 10**9)}-EXAMPLE\nRegistrar: Example Registrar, LLC\n"
                   f"Registrar Abuse Contact Email: abuse@registrar.example\nCreation Date: {created}T14:{rng.randint(10, 59)}:07Z\n"
                   f"Registry Expiry Date: 2029-{created[5:10]}T14:00:00Z\nRegistrant Organization: {co}\nRegistrant State/Province: TX\n"
                   f"Registrant Country: US\nName Server: {ns[0].upper()}\nName Server: {ns[1].upper()}\nDNSSEC: unsigned\n"
                   ">>> Last update of WHOIS database: 2026-11-20T08:00:00Z <<<")}
    dns = {f"www.{dom}": {"A": [web]}, dom: {"A": [web], "NS": list(ns), "MX": [f"10 mail.{dom}"]}, f"mail.{dom}": {"A": [mail]},
           f"vpn.{dom}": {"A": [vpn]}, f"files.{dom}": {"A": [legacy]}}
    for n in ns:
        dns[n] = {"A": [f"192.0.2.{rng.randint(10, 250)}"]}
    world = {"host": "analyst-ws", "user": "analyst", "resolver": "192.0.2.53", "me": "192.0.2.77", "whois": whois, "dns": dns,
             "hosts": hosts, "nets": [net], "top_ports": TOP_PORTS, "services": {str(k): v for k, v in SERVICES.items()},
             "motd": "Kestrel Logistics SOC - analyst workstation (simulated lab). Type 'help' for the commands this lab supports."}
    others = [p for p in providers if p != ns]
    ns_opt = lambda p: f"{p[0]} and {p[1]}"                                     # noqa: E731
    check_ports = [21, 22, 23, 25, 80, 443, 445, 587, 993, 3389, 5432, 9200]
    tgt = rf"{re.escape(net)}\.(?:0/24|\*|0-255|1-254|0/24\S*)"
    nmap_ok = rf"(?=.*--top-ports(?:\s+|=)50(?:\s|$))(?=.*(?:^|\s){tgt}(?:\s|$))(?:sudo\s+)?nmap\b.*"
    risky_opt = f"TCP {risky[0]} ({risky[1]}) on {legacy}"
    return {
        "scenario": f"Kestrel Logistics is about to connect its network to a new partner, {co}. Before anything is approved, your manager wants an external "
                    f"check of the partner's internet-facing servers for potentially vulnerable open ports. {co} hosts its public website at www.{dom}. "
                    "The partner has signed off on the scan (it's in the agreement's rules of engagement).",
        "instructions": f"Use the console on the analyst workstation. (1) Look up the domain registration for {dom} to find its name servers. "
                        f"(2) Use nslookup to find the address of the web server www.{dom}. (3) Run nmap against the whole /24 network that address is in, "
                        "scanning the 50 most common ports. Then answer the questions. The lab records the scan command you run.",
        "sections": [lab("Analyst workstation", "console", world, [
            (f"Q1. Which name servers does {dom} use?", S("q1", [ns_opt(ns)] + [ns_opt(p) for p in others[:3]], ns_opt(ns),
                                                          "The whois record lists them under 'Name Server'. (nslookup -type=ns shows them too.)")),
            (f"Q2. What is the IP address of the web server www.{dom}?", T("q2", [re.escape(web)], web, "nslookup returns it in the 'Address' line of "
                                                                                                        "the non-authoritative answer.", placeholder="e.g. 192.0.2.1")),
            ("Your scan (recorded from the console)", A("rec_nmap", "nmap", [nmap_ok], f"nmap --top-ports 50 {net}.0/24",
                                                       "--top-ports 50 scans nmap's 50 most common ports; the /24 covers the whole network.",
                                                       hint="Run nmap in the console - the last nmap command you run is recorded here.")),
            ("Q3. Which of these ports did a top-50 scan of the network find OPEN on at least one host? (Select all that apply)",
             C("q3", [(str(p), p in open50) for p in check_ports], f"Open in the top 50: {', '.join(map(str, open50))}. 5432 and 9200 are open "
                                                                   f"on {db}, but they're outside the top 50, so this scan doesn't report them.")),
            ("Q4. Which open service is the most concerning to find exposed to the internet?",
             S("q4", [risky_opt, f"TCP 443 (HTTPS) on {web}", f"TCP 25 (SMTP) on {mail}", f"TCP 993 (IMAPS) on {mail}"], risky_opt,
               {23: "Telnet sends everything, passwords included, in cleartext.", 21: "FTP sends credentials in cleartext - and vsftpd 2.3.4 is a known "
                    "backdoored version.", 3389: "Exposed RDP is a top ransomware entry point (brute force, credential stuffing).",
                445: "SMB should never face the internet - it's how WannaCry spread, and Samba 3.0.20 has a known remote code execution flaw."}[risky[0]])),
            (f"Q5. {db} looked up but showed no open ports in your scan. What is the best next step to check it properly?",
             S("q5", ["Rescan that host with a wider port range, e.g. -p- for all 65,535 ports", "Mark it as safe - no open ports were found",
                      "Run whois on the IP address", "Ping it to see if it's really up"], "Rescan that host with a wider port range, e.g. -p- for all 65,535 ports",
               "A top-N scan only checks the most common ports. Services on unusual ports (here 5432 and 9200) need a full or targeted scan.")),
            ("Q6. How would you classify the scan you ran?", S("q6", ["Active, external, unauthenticated", "Passive, external, unauthenticated",
                                                                    "Active, internal, credentialed", "Passive, internal, agent-based"],
                                                             "Active, external, unauthenticated",
                                                             "It sends probes (active), from outside their network (external), without logging in (unauthenticated)."))])],
    }


_lab(id="recon_lab", title="Lab: Recon a Partner's External Servers", obj="2.1", minutes=12, make=_recon)


# ================================================================================================ 3.3 Autopsy case
MODULES = ["Recent Activity", "Hash Lookup", "File Type Identification", "Extension Mismatch Detector", "Embedded File Extractor", "EXIF Parser",
           "Keyword Search", "Email Parser", "Encryption Detection", "Interesting Files Identifier", "Central Repository", "PhotoRec Carver",
           "Virtual Machine Extractor", "Data Source Integrity"]
NEED = ["Recent Activity", "Hash Lookup", "File Type Identification", "EXIF Parser", "Keyword Search"]


def modules_key(mods):
    """Canonical form of a module selection (the lab records this; grading compares it)."""
    return ", ".join(m for m in MODULES if m in mods)


def _autopsy(rng):
    num = rng.randint(120, 399)
    case = f"kestrel-case{num}"
    suspect, sname = rng.choice([("mreyes", "Marco Reyes"), ("tlocke", "Tanya Locke"), ("dpatel", "Dev Patel"), ("jwhitford", "Jo Whitford")])
    pool = ["svc_backup", "kadmin", "lchen", "rortiz", "scanner", "akim"]
    others = rng.sample(pool, 2)
    profiles = sorted([suspect] + others)
    absent = [x for x in pool if x not in others][:3]
    big = rng.choice(["sysdata.bin", "drvcache.dat", "winupd.tmp", "thumbs_old.db"])
    big_size = rng.choice([2147483648, 3221225472, 4294967296])
    cam_make, cam_model = rng.choice([("Apple", "iPhone 14 Pro"), ("Google", "Pixel 8"), ("samsung", "SM-S918U"), ("Motorola", "moto g stylus 5G")])
    lat, lon = round(29.3 + rng.random() * 0.4, 5), round(-95.0 - rng.random() * 0.4, 5)
    search = rng.choice(["how to permanently delete files so they can't be recovered", "sell shipping manifest data anonymously",
                         "veracrypt hidden volume tutorial", "send large files without an account"])
    searches = [search] + rng.sample([q for q in ["kestrel logistics holiday schedule", "forklift certification renewal texas", "best pizza near league city",
                                                   "pallet jack repair manual", "weather galveston this weekend"]], 3)
    buyer = rng.choice(["freightdata.buyer@anonmail.example", "cargo.deals77@securemsg.example", "manifests4u@tutamail.example"])
    n_img = rng.randint(9, 16)
    U = f"/vol2/Users/{suspect}"
    dock = f"IMG_{rng.randint(1000, 9999)}.jpg"
    files = []                                                       # [path, size, modified, kind, content]

    def add(path, size, kind, content="", mod=None):
        files.append({"path": path, "size": size, "mod": mod or f"2026-10-{rng.randint(1, 28):02d} {rng.randint(7, 22):02d}:{rng.randint(0, 59):02d}",
                      "kind": kind, "text": content})
    add(f"{U}/Documents/notes.txt", 612, "text",
        f"pickup thurs - bring the usb\n{buyer} wants the oct manifests, all lanes\nprice agreed. dont use work email for this\n"
        "delete the export after its sent")
    add(f"{U}/Documents/manifest_export_1014.csv", 1843200, "text",
        "shipment_id,customer,origin,destination,contents,declared_value\nKL-884201,Coastal Medical Supply,Houston TX,Denver CO,surgical kits,48200\n"
        "KL-884202,Gulf Electronics,Galveston TX,Phoenix AZ,laptops (pallet x4),126000\n...")
    add(f"{U}/Documents/Q4 route plan.docx", 48211, "doc", "Q4 regional route plan - internal - Houston/Galveston lanes")
    add(f"{U}/Documents/backup/{big}", big_size, "binary", "")
    add(f"{U}/Downloads/VeraCrypt Setup 1.26.7.exe", 38620312, "exe", "")
    add(f"{U}/Downloads/forklift_cert_2026.pdf", 228410, "pdf", "Forklift operator certification - renewal form")
    add(f"{U}/Pictures/{dock}", 3240118, "image", f"Photo: the Kestrel loading dock at night, a pallet of boxes labelled KL-88 by the bay door.")
    imgs = [dock]
    for i in range(n_img - 1):
        if i < 3:
            nm = f"IMG_{rng.randint(1000, 9999)}.jpg"
            add(f"{U}/Pictures/{nm}", rng.randint(900000, 4000000), "image", rng.choice(["Photo: a dog in a back yard.", "Photo: a birthday cake.",
                                                                                       "Photo: a beach at sunset.", "Photo: a pickup truck."]))
        else:
            nm = f"img{i}.jpg"
            add(f"/vol2/Windows/Web/Wallpaper/Windows/{nm}", rng.randint(200000, 900000), "image", "Windows default wallpaper image.")
        imgs.append(nm)
    add(f"{U}/Videos/dock_walkthrough.mp4", 88473600, "video", "")
    add(f"{U}/AppData/Local/Google/Chrome/User Data/Default/History", 1572864, "binary", "")
    add(f"{U}/NTUSER.DAT", 3145728, "binary", "")
    for o in others:
        add(f"/vol2/Users/{o}/NTUSER.DAT", 2621440, "binary", "")
        add(f"/vol2/Users/{o}/Documents/readme.txt", 120, "text", "nothing to see here - default profile file")
    add("/vol2/Users/Default/NTUSER.DAT", 262144, "binary", "")
    add("/vol2/Users/Public/Desktop/desktop.ini", 174, "text", "[.ShellClassInfo]")
    add("/vol2/Windows/System32/notepad.exe", 360448, "exe", "")
    add("/vol2/Windows/System32/cmd.exe", 323584, "exe", "")
    add("/vol2/Windows/explorer.exe", 5263360, "exe", "")
    add("/vol2/pagefile.sys", 1610612736 if big_size > 2147483648 else 805306368, "binary", "")
    add("/vol2/Program Files/VeraCrypt/VeraCrypt.exe", 9542144, "exe", "")
    add("/vol2/Program Files/Kestrel/RouteMaster/routemaster.exe", 14680064, "exe", "")
    exif = [{"file": dock, "make": cam_make, "model": cam_model, "taken": "2026-10-16 23:41:09", "lat": lat, "lon": lon}]
    for f in files:
        if f["kind"] == "image" and f["path"].startswith(U) and not f["path"].endswith(dock):
            exif.append({"file": f["path"].rsplit("/", 1)[1], "make": cam_make, "model": cam_model,
                         "taken": f"2026-{rng.randint(6, 9):02d}-{rng.randint(1, 28):02d} 1{rng.randint(0, 9)}:{rng.randint(10, 59)}:00", "lat": "", "lon": ""})
    world = {
        "image": "E:\\evidence\\wh2-ws04.vhd", "modules": MODULES, "files": files, "profiles": ["Default", "Public"] + profiles,
        "web_history": [{"url": "https://www.google.example/search?q=" + q.replace(" ", "+"), "title": f"{q} - Google Search",
                         "date": f"2026-10-{rng.randint(1, 28):02d}"} for q in searches] +
                       [{"url": "https://www.veracrypt.example/en/Downloads.html", "title": "VeraCrypt - Downloads", "date": "2026-10-09"},
                        {"url": "https://mail.anonmail.example/inbox", "title": "Inbox - AnonMail", "date": "2026-10-15"}],
        "web_search": [{"text": q, "engine": "Google", "date": f"2026-10-{rng.randint(1, 28):02d}"} for q in searches],
        "web_downloads": [{"path": f"{U}/Downloads/VeraCrypt Setup 1.26.7.exe", "url": "https://www.veracrypt.example/dl/VeraCrypt_Setup_x64_1.26.7.exe"},
                          {"path": f"{U}/Downloads/forklift_cert_2026.pdf", "url": "https://hr.kestrel.example/forms/forklift_cert_2026.pdf"}],
        "web_bookmarks": [{"title": "Kestrel Timesheets", "url": "https://hr.kestrel.example/time"}, {"title": "AnonMail", "url": "https://mail.anonmail.example/"}],
        "recent_docs": [f"{U}/Documents/notes.txt", f"{U}/Documents/manifest_export_1014.csv", f"{U}/Documents/backup/{big}"],
        "programs": ["Google Chrome 131.0", "Microsoft Office 2021", "VeraCrypt 1.26.7", "Kestrel RouteMaster 4.2", "7-Zip 24.08"],
        "exif": exif,
        "keywords": {"Email Addresses": [{"hit": buyer, "file": f"{U}/Documents/notes.txt"},
                                         {"hit": f"{suspect}@kestrel.example", "file": f"{U}/NTUSER.DAT"},
                                         {"hit": "dispatch@kestrel.example", "file": f"{U}/Documents/Q4 route plan.docx"}],
                     "URLs": [{"hit": "https://mail.anonmail.example/inbox", "file": f"{U}/AppData/Local/Google/Chrome/User Data/Default/History"},
                              {"hit": "https://www.veracrypt.example/en/Downloads.html", "file": f"{U}/AppData/Local/Google/Chrome/User Data/Default/History"}],
                     "Phone Numbers": [{"hit": f"(409) 555-0{rng.randint(100, 199)}", "file": f"{U}/Documents/manifest_export_1014.csv"}]},
        "hashset": [],
    }
    big_opts = [f"{big}", "pagefile.sys", "dock_walkthrough.mp4", "VeraCrypt Setup 1.26.7.exe"]
    cnt_opts = sorted({n_img, n_img - 2, n_img + 3, n_img - 5})
    return {
        "scenario": f"Kestrel Logistics suspects that a warehouse supervisor, {sname} (user {suspect}), has been selling customer shipment manifests to an outside "
                    f"buyer. Legal has approved the investigation and you've made a forensic image of {sname}'s workstation. Analyse it with Autopsy.",
        "instructions": f"Create a case: name {case} (no spaces), base directory D:\\Cases, case number {num}, examiner = your name. Add the data source "
                        f"{world['image']} with only these ingest modules: {', '.join(NEED)}. Then: Data Sources -> vol2 -> Users (Q1); Views -> File Types "
                        "and File Size (Q2-Q3); Results -> Extracted Content and Keyword Hits (Q4-Q6). Click a file to view it on the Text, Hex or "
                        "Application tab. The lab records your case settings.",
        "sections": [lab("Autopsy (simulated)", "autopsy", world, [
            ("Case name (recorded)", A("rec_case", "case_name", [re.escape(case)], case, "Case names in this lab must match the instruction exactly.",
                                       hint="Recorded when you create the case.")),
            ("Case number (recorded)", A("rec_num", "case_num", [str(num)], str(num), hint="Recorded when you create the case.")),
            ("Base directory (recorded)", A("rec_dir", "base_dir", [r"d:\\cases\\?"], "D:\\Cases", hint="Recorded when you create the case.")),
            ("Data source (recorded)", A("rec_img", "image", [re.escape(world["image"])], world["image"], hint="Recorded when you add the data source.")),
            ("Ingest modules (recorded)", A("rec_mod", "modules", [re.escape(modules_key(NEED))], modules_key(NEED),
                                            "Run only the modules the task needs - extra modules waste time on a big image, missing ones hide results "
                                            "(no Keyword Search = no Keyword Hits).", hint="Recorded when you add the data source.")),
            ("Q1. Besides Default and Public, which user profile folders are on vol2? (Select all that apply)",
             C("q1", [(x, x in profiles) for x in sorted(profiles + absent)], "Data Sources -> the image -> vol2 -> Users lists one folder per profile.")),
            ("Q2. How many image files did File Type Identification find?", S("q2", [str(c) for c in cnt_opts], str(n_img),
                                                                           "Views -> File Types -> By Extension -> Images. Count includes the Windows "
                                                                           "wallpapers as well as the user's photos.")),
            ("Q3. Which file is larger than 2 GB?" if big_size > 2147483648 else "Q3. Which file is 2 GB or larger?",
             S("q3", big_opts, big, f"Views -> File Size -> 1GB+. {big} has no recognised file type and sits next to a VeraCrypt install - it's most likely "
                                    "an encrypted container.")),
            ("Q4. What did the suspect search for that suggests covering tracks or selling data?",
             S("q4", searches, search, "Results -> Extracted Content -> Web Search (from the Recent Activity module).")),
            (f"Q5. Which device took the photo {dock}?", S("q5", [f"{m} {d}" for m, d in [(cam_make, cam_model), ("Canon", "EOS R6"), ("Nikon", "D7500"),
                                                                                       ("Apple", "iPhone 12") if cam_model != "iPhone 12" else ("Sony", "ILCE-7M4")]],
                                                           f"{cam_make} {cam_model}", "Results -> Extracted Content -> EXIF Metadata (from the EXIF Parser "
                                                                                      "module). The GPS fields place it at the dock.")),
            ("Q6. Which external email address appears in the Keyword Hits?",
             S("q6", [buyer] + [b for b in ["freightdata.buyer@anonmail.example", "cargo.deals77@securemsg.example", "manifests4u@tutamail.example",
                                            "dispatch@kestrel.example"] if b != buyer][:3], buyer,
               "Results -> Keyword Hits -> Email Addresses. It's also in notes.txt - the buyer the notes mention."))])],
    }


_lab(id="autopsy_lab", title="Lab: Analyse a Disk Image with Autopsy", obj="3.3", minutes=15, make=_autopsy)
