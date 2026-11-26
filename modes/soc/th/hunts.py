"""Threat hunts and detection engineering on the SOC's own SIEM data.

Hunt: a quiet 4-hour slice of Kestrel's logs with one or two attacks hidden in it and NO alerts - start from a
hypothesis and find them with SPL. Detection: the same data with a malicious AND a benign version of one behaviour -
write a search that catches every malicious event and nothing else."""
import random
import time

from core import spl
from .. import engine as E, scenarios as SC


def session(seed, scen_list, window=240):
    """scen_list: [(scenario, variant)]. Returns (session, built results)."""
    rng = random.Random(seed)
    now = 1795010400 + (seed % 400) * 3600
    s = E.new_session("hunt", "hunt", seed % 100000, now, window, {"level": 1.0}, live=False, title="Hunt")
    built = []
    for name, variant in scen_list:
        r = SC.build(name, rng, now - rng.uniform(600, window * 60 * 0.6), variant)
        E.inject(s, r, alert=False)
        built.append(r)
    return s, built


HUNTS = {
    "office_ps": {"title": "Office spawning PowerShell", "scen": [("enc_ps", "malicious")],
                  "hypothesis": "Invoice-themed phishing is hitting logistics firms this week. If a user opened a weaponised document, Word or Excel will have started PowerShell.",
                  "model": "index=edr parent=WINWORD.EXE OR parent=EXCEL.EXE process=powershell.exe", "mitre": ["T1566.001", "T1204.002", "T1059.001"]},
    "beacon": {"title": "Machines that call home", "scen": [("beacon", "malicious"), ("beacon", "benign")],
               "hypothesis": "A loader family checks in every one or two minutes. Look for hosts that contact one rare domain on a steady rhythm - and rule out legitimate software that does the same.",
               "model": "index=proxy | stats count by src, dest_domain | sort -count", "mitre": ["T1071.001"]},
    "dns": {"title": "Data hiding in DNS", "scen": [("dns_tunnel", "malicious"), ("dns_tunnel", "benign")],
            "hypothesis": "Attackers smuggle data out in DNS queries: very long names, lots of unique subdomains, odd record types.",
            "model": "index=dns query_len>45 | stats dc(query) as uniq values(qtype) as types by src, domain | sort -uniq", "mitre": ["T1071.004", "T1048"]},
    "kerberoast": {"title": "Roasting service tickets", "scen": [("kerberoast", "malicious")],
                   "hypothesis": "An attacker with any domain account can request service tickets (RC4) for many service accounts and crack them offline.",
                   "model": "index=wineventlog EventCode=4769 ticket_encryption=0x17 | stats dc(service_name) as services by user, src_ip", "mitre": ["T1558.003"]},
    "lateral": {"title": "Remote services spreading", "scen": [("psexec", "malicious")],
                "hypothesis": "Ransomware crews move with PsExec using a stolen service account. Look for PSEXESVC being installed (7045) across hosts.",
                "model": "index=wineventlog EventCode=7045 service_name=PSEXESVC | stats dc(host) as hosts values(src_ip) as from by user", "mitre": ["T1021.002", "T1569.002"]},
    "exfil": {"title": "Big uploads", "scen": [("exfil", "malicious")],
              "hypothesis": "Before ransomware, data gets staged and uploaded - often archived with a password and sent to a file-sharing site.",
              "model": "index=proxy http_method=POST | stats sum(bytes_out) as out by src, dest_domain | sort -out", "mitre": ["T1560", "T1567.002"]},
}


def hunt_questions(name, built, Q):
    f = built[0]["facts"]
    hs = HUNTS[name]
    hint1 = [f"Try: {hs['model']}"]
    if name == "office_ps":
        return [Q("host", "Which host ran PowerShell from Word?", "text", f["host"], hint1),
                Q("user", "Which user was logged on?", "text", f["user"], ["The user field of that EDR event."]),
                Q("domain", "Which domain did the PowerShell download from?", "text", f["domain"],
                  ["Decode the -enc Base64 (UTF-16LE) with the Decoder, or search index=proxy for that host right after."]),
                Q("mitre", "Which ATT&CK technique is 'PowerShell'?", "choice", "T1059.001", choices=["T1059.001", "T1204.002", "T1027", "T1547.001"])]
    if name == "beacon":
        return [Q("host", "Which host is beaconing to a malicious domain?", "text", f["host"], hint1),
                Q("domain", "To which domain?", "text", f["domain"], ["The benign one is a vendor licence check - look at the intel / category."]),
                Q("interval", "About how many seconds between check-ins?", "int", f["interval"], ["index=proxy dest_domain=<domain> | table _time - look at the gaps."], tol=10),
                Q("benign", "One host also checks in regularly but is fine. Which domain is the legitimate one?", "text", built[1]["facts"]["domain"])]
    if name == "dns":
        return [Q("host", "Which host is tunnelling data over DNS?", "text", f["host"], hint1),
                Q("domain", "Which domain receives it?", "text", f["domain"]),
                Q("qtype", "Which record type does the tunnel use?", "choice", "TXT", choices=["A", "AAAA", "TXT", "MX"]),
                Q("fp", "Another host also makes long, random-looking queries - but it's fine. Which domain does it query?", "text",
                  [built[1]["facts"]["domain"], ".".join(built[1]["facts"]["domain"].split(".")[-2:])],
                  ["It's an antivirus vendor's reputation lookup service."])]
    if name == "kerberoast":
        return [Q("user", "Which account requested the RC4 tickets?", "text", f["user"], hint1),
                Q("services", "For how many different services?", "int", f["services"]),
                Q("host", "From which workstation (src_ip → host)?", "text", f["host"], ["Assets & Identities maps the IP to a host."]),
                Q("enc", "What does ticket_encryption 0x17 mean?", "choice", "RC4-HMAC - weak, crackable offline",
                  choices=["RC4-HMAC - weak, crackable offline", "AES-256", "No encryption", "A failed request"])]
    if name == "lateral":
        return [Q("user", "Which account installed PsExec on other hosts?", "text", "svc_backup", hint1),
                Q("hosts", "On how many hosts?", "int", f["hosts"]),
                Q("src", "From which workstation did it come?", "text", f["src_host"], ["src_ip → Assets."]),
                Q("why", "Why is that suspicious?", "choice", "A backup service account should only run on the backup server, not a user's PC",
                  choices=["A backup service account should only run on the backup server, not a user's PC", "PsExec is always malware", "It happened at night"])]
    if name == "exfil":
        return [Q("host", "Which host uploaded the data?", "text", f["host"], hint1),
                Q("dest", "To which site?", "text", f["domain"]),
                Q("mb", "Roughly how many MB went out (bytes_out total ÷ 1,000,000)?", "int", f["mb"], tol=max(5, f["mb"] // 20)),
                Q("archive", "What tool archived the data first?", "text", ["7z.exe", "7z", "7-zip"], ["index=edr host=<host> process=7z.exe"])]
    return []


# ----------------------------------------------------------------------------------------------- detection engineering
DETECTIONS = {
    "enc_ps": {"title": "Encoded PowerShell from Office", "scen": [("enc_ps", "malicious"), ("enc_ps", "benign")],
               "target": lambda e: e.get("index") == "edr" and e.get("process") == "powershell.exe",
               "brief": "The current rule fires on SCCM's nightly maintenance too. Write a detection that catches PowerShell launched by Office, and NOT the SCCM job.",
               "model": "index=edr process=powershell.exe parent=WINWORD.EXE", "mitre": "T1059.001"},
    "new_admin": {"title": "Unauthorised Domain Admin", "scen": [("new_admin", "malicious"), ("new_admin", "benign")],
                  "target": lambda e: e.get("index") == "wineventlog" and e.get("EventCode") == 4728,
                  "brief": "Admins legitimately add accounts to Domain Admins from WS05 (jsmith). Detect additions to Domain Admins made by anyone else.",
                  "model": "index=wineventlog EventCode=4728 group=\"Domain Admins\" NOT user=jsmith", "mitre": "T1098"},
    "psexec": {"title": "PsExec by the wrong account", "scen": [("psexec", "malicious"), ("psexec", "benign")],
               "target": lambda e: e.get("index") == "wineventlog" and e.get("EventCode") == 7045,
               "brief": "jsmith pushes emergency patches with PsExec. Detect PSEXESVC installs by any OTHER account.",
               "model": "index=wineventlog EventCode=7045 service_name=PSEXESVC NOT user=jsmith", "mitre": "T1021.002"},
    "logclear": {"title": "Log clearing outside a rebuild", "scen": [("log_cleared", "malicious"), ("log_cleared", "benign")],
                 "target": lambda e: e.get("index") == "wineventlog" and e.get("EventCode") == 1102,
                 "brief": "rcole clears logs after server rebuilds (planned). Detect Security log clears (1102) by anyone else.",
                 "model": "index=wineventlog EventCode=1102 NOT user=rcole", "mitre": "T1070.001"},
    "defender": {"title": "Defender switched off by a user", "scen": [("defender_off", "malicious"), ("defender_off", "benign")],
                 "target": lambda e: e.get("index") == "wineventlog" and e.get("EventCode") == 5001,
                 "brief": "jsmith sometimes disables Defender under a change. Detect 5001 events caused by anyone else.",
                 "model": "index=wineventlog EventCode=5001 NOT user=jsmith", "mitre": "T1562.001"},
}


def _key(e):
    return (round(e["_time"], 3), e.get("_raw", ""))


def grade_detection(s, built, name, query):
    """Run the trainee's search over the whole window. Pass = every malicious target event and nothing else."""
    d = DETECTIONS[name]
    mal = [e for e in built[0]["events"] if d["target"](e)]
    ben = [e for e in built[1]["events"] if d["target"](e)]
    src = E.source_for(s)
    now = E.session_now(s)
    try:
        r = spl.run(query, src, now=now, earliest=s["window"][0], latest=now, max_events=100000)
    except spl.SPLError as e:
        return {"ok": False, "error": str(e)}
    if r["type"] != "events":
        return {"ok": False, "error": "A detection here must return events, not a table - drop the | stats / | table part."}
    got = {_key(e) for e in r["_all"]}
    mk = {_key(e) for e in mal}
    bk = {_key(e) for e in ben}
    caught = len(mk & got)
    fp_benign = len(bk & got)
    fp_other = len(got - mk - bk)
    ok = caught == len(mk) and fp_benign == 0 and fp_other == 0
    return {"ok": ok, "caught": caught, "needed": len(mk), "fp_benign": fp_benign, "fp_other": fp_other, "total": len(got),
            "msg": ("Perfect: every malicious event and nothing else." if ok else
                    f"Caught {caught}/{len(mk)} malicious event(s); {fp_benign} benign trap(s) and {fp_other} other event(s) also matched.")}
