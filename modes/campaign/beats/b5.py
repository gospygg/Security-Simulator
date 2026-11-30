"""Act 2, beat 15 - Legacy (vulnerability management, form). Kestrel's first full credentialed scan since the breach: prioritize by real risk
(KEV, EPSS, exposure, what's being exploited), spot a false positive caused by a back-ported fix, write a risk exception for a device that can't be
patched, and pick the metrics leadership should see. Domain 2 in one sitting."""
from ..util import F_head, F_checks, F_radio, F_select, F_area, g_eq, g_checks, g_keywords

META = {"id": "b5", "n": 15, "title": "Legacy", "desk": "form", "where": "Vulnerability management", "clock": "Wed 14 Oct · 10:00 CDT",
        "from": "Dana Okafor, CISO", "role": "Vulnerability analyst",
        "brief": "Dana ordered a full credentialed scan of everything after last week. The report is 400 findings long; the summary has the nine that matter "
                 "most. Before the eviction this week, she wants to know what to fix first, what's not real, and what Kestrel will have to live with - properly "
                 "documented.",
        "objectives": ["Pick the three findings to fix first", "Validate a finding before anyone acts on it", "Handle a device that can't be patched",
                       "Classify the rest", "Choose what leadership sees"]}
FINDINGS = [
    ("f1", "BKP01", "VaultKeeper Backup 11.2 - authentication bypass (CVE-2026-2231)", "9.8", "0.91", "Yes", "Internal", "Critical - holds every backup"),
    ("f2", "track.kestrel.example", "Customer portal API - shipment IDOR (manual finding, BT-002)", "7.5", "-", "Exploited here", "Internet", "High - customer data"),
    ("f3", "DC01", "Kerberos: service accounts with SPNs allow RC4; weak passwords (config)", "-", "-", "Exploited here", "Internal", "Critical - the domain"),
    ("f4", "FS01", "SMBv1 enabled", "5.9", "-", "No", "Internal", "High - Finance shares"),
    ("f5", "APP01", "Apache httpd 2.4.37 - mod_lua buffer overflow (CVE-2021-44790), from version banner", "9.8", "0.83", "No", "Internal", "Medium - intranet"),
    ("f6", "KST-WH-012", "Google Chrome 126 - 14 vulnerabilities (auto-update failing)", "8.8", "0.02", "No", "Internal", "Low - warehouse PC"),
    ("f7", "PRN-WH-01", "Label printer - Telnet enabled, vendor firmware end-of-life", "6.5", "-", "No", "Internal (warehouse VLAN)", "Medium - labels for every shipment"),
    ("f8", "SG-BMT-01", "SecureGate 9.2.1 - CVE-2026-41188 (portal disabled, internal only)", "9.8", "0.94", "Yes", "Internal", "Medium - Beaumont site link"),
    ("f9", "SQL01", "Microsoft SQL Server 2016 - extended support ends July 2026", "-", "-", "No", "Internal", "Medium - reporting"),
]
TOP = {"f1", "f2", "f3"}
APP01_OPTS = ["Check the package changelog for the CVE's back-ported fix, then close it as a false positive with that evidence",
              "Replace Red Hat's httpd with Apache 2.4.52 built from apache.org today, so the scanner's version check passes",
              "Ignore it - APP01 is internal only, so a remote-code-execution bug there can't be reached by attackers",
              "Close it as a false positive straight away, because a 9.8 on an intranet server can't be right"]
PRN_OPTS = ["Formally accept the risk with compensating controls, a named owner and a review date",
            "Unplug it today and have the warehouse write shipping labels by hand until it's replaced",
            "Ignore it - it's only a label printer, so there's nothing on it an attacker would want",
            "Mark the finding as remediated, because the warehouse VLAN already separates it"]
BMT_OPTS = ["Lower than the scanner says (portal off, not exposed) - update it next window",
            "Emergency - anything on KEV must be patched tonight, whatever its configuration",
            "False positive - the portal is disabled, so delete the finding from the report",
            "Accept the risk permanently, since the vulnerable feature is turned off anyway"]
OWNERS = ["The Warehouse Operations Manager, as business owner", "The vulnerability analyst who found it (you)", "The printer vendor's account manager",
          "The IT helpdesk lead who installed the printer"]
EXPIRY = ["6 months, then review", "Never - permanent", "Until the next incident", "1 week"]
COMP = [("vlan", "Isolate it on its own VLAN"), ("acl", "Allow only the print server to reach it"), ("telnet", "Turn off Telnet if the firmware allows"),
        ("mon", "Alert on any other host connecting to it"), ("hide", "Leave it out of future scans so it stops showing up"), ("pw", "Change its admin password to 'Kestrel2026'")]
METRIC = ["Mean time to remediate critical and KEV findings against the SLA, and its trend",
          "The total number of findings in each month's scan, compared with last month",
          "How many scans ran this month, and how many assets each one covered",
          "The highest CVSS score found anywhere in the estate this month"]
CVSS_G = ["Environmental", "Base", "Temporal (Threat)", "Supplemental"]
FIELDS = [F_head("1. What first"), F_checks("top", "Which THREE findings should be fixed first? (Select three)", [(f[0], f"{f[1]} - {f[2]}") for f in FINDINGS]),
          F_head("2. Validate before you act"), F_radio("app01", "APP01 runs Red Hat Enterprise Linux 8 with the vendor's httpd package. The scanner flagged it from the version banner. What do you do?", APP01_OPTS),
          F_head("3. The device that can't be patched"), F_radio("prn", "PRN-WH-01's vendor has stopped making firmware. What do you do?", PRN_OPTS),
          F_select("owner", "Who signs the risk exception?", OWNERS), F_select("expiry", "When does the exception expire?", EXPIRY),
          F_checks("comp", "Which compensating controls go in it? (Select all that apply)", COMP),
          F_head("4. The rest"), F_radio("bmt", "SG-BMT-01 is on KEV and scores 9.8. How do you treat it?", BMT_OPTS),
          F_select("cvss", "Which CVSS metric group lets you adjust a score for Kestrel's own environment - like a compensating control or an asset's importance?", CVSS_G),
          F_head("5. Reporting"), F_radio("metric", "What should Dana take to the board each month?", METRIC),
          F_area("notes", "Your prioritization in two or three sentences, for Dana", "", 4)]
KEYS = {f["id"] for f in FIELDS if f.get("id")}
DOCS = [{"title": "Credentialed scan - summary of the nine findings that matter most", "kind": "table",
         "cols": ["#", "Asset", "Finding", "CVSS", "EPSS", "KEV / exploited", "Exposure", "Asset criticality"], "rows": [[f[0][1:]] + list(f[1:]) for f in FINDINGS]},
        {"title": "APP01 - credentialed check output", "kind": "text", "text":
            "OS: Red Hat Enterprise Linux 8.9\nPackage: httpd-2.4.37-62.module+el8.9.0\nServer header: Apache/2.4.37 (Red Hat Enterprise Linux)\n\n"
            "Upstream Apache fixed CVE-2021-44790 in 2.4.52. Red Hat ships fixes in its own 2.4.37 package builds."},
        {"title": "Kestrel vulnerability policy (extract)", "kind": "text", "text":
            "Prioritize by risk, not by CVSS alone: known exploitation (KEV, or seen in our own incidents), exploit likelihood (EPSS), exposure, and the asset's "
            "importance.\n\nRemediation SLAs: KEV or actively exploited - 48 hours. Critical - 15 days. High - 30 days.\n\nWhen a finding can't be fixed, the "
            "business owner may accept the risk in a signed exception that lists compensating controls and an expiry date (at most 12 months). Findings are only "
            "closed as false positives with evidence."}]


def view(st, F, d):
    return {"docs": DOCS, "report": {"fields": FIELDS, "values": st.get("answers") or {}, "submit": "Submit the prioritization"}}


def act(st, op, body, F, d):
    if op == "answers":
        st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k in KEYS}
        return {"ok": True}
    raise ValueError("Unknown action.")


def grade(st, F):
    a = st.get("answers") or {}
    return [g_checks("Fix first", a.get("top"), TOP, [f[0] for f in FINDINGS], 20, "BKP01 (KEV, 9.8, and backups are what ransomware goes for), the portal IDOR "
                     "(exploited, internet-facing) and Kerberoastable service accounts (exploited here). Chrome's CVSS is high but EPSS is tiny; SMBv1 matters but isn't burning."),
            g_eq("Validating APP01", a.get("app01"), APP01_OPTS[0], 15, "Banner-based findings on vendor packages are a classic false positive. Prove it, document it."),
            g_eq("The printer", a.get("prn"), PRN_OPTS[0], 12, "Can't patch, can't remove: reduce the risk and make someone accountable for it."),
            g_eq("Exception owner", a.get("owner"), OWNERS[0], 5, "The business owner accepts business risk - not the analyst, not the vendor."),
            g_eq("Exception expiry", a.get("expiry"), EXPIRY[0], 5, "Exceptions expire and get reviewed."),
            g_checks("Compensating controls", a.get("comp"), ["vlan", "acl", "telnet", "mon"], [c[0] for c in COMP], 12,
                     "Isolate, restrict, harden, watch. Hiding it from scans isn't a control, and a guessable password isn't either."),
            g_eq("SG-BMT-01", a.get("bmt"), BMT_OPTS[0], 10, "Context lowers the priority (no exposed portal), but it still gets fixed."),
            g_eq("CVSS group", a.get("cvss"), "Environmental", 6, "Environmental metrics adjust the score for your own environment."),
            g_eq("Board metric", a.get("metric"), METRIC[0], 8, "Leadership needs speed against the SLA and the trend - not raw counts."),
            g_keywords("Prioritization note", a.get("notes"), [["bkp01", "backup"], ["portal", "idor"], ["kerberos", "rc4", "dc01", "service account"]], 7, "")], {}


def consequences(F):
    return ["BKP01 is patched by Thursday morning. The portal fix is already live, and the service accounts were hardened this week.",
            "PRN-WH-01 gets its own VLAN and a signed exception - Kestrel's first one that names an owner and an expiry date."]


def story(F):
    return ["The post-breach scan was prioritized: backups, the portal and Kerberos first."]
