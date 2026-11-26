"""Vuln Management story: you join Tidemark Logistics' security team (freight + port logistics, Houston / Galveston) as its
first vulnerability analyst. Nine chapters, following the vulnerability management lifecycle:
identify assets -> scan -> validate -> prioritise -> remediate -> verify -> report.

Objective kinds (see __init__.py for how each is checked)
  SCAN(text, type, groups, safe)    run a scan of that type covering those ranges (safe = without crashing fragile OT)
  ANS(text, answers, explain)       type an answer (answers may be 'dyn:<name>' - worked out from the live world)
  PICK(text, truth)                 select the affected assets ('vuln:<id>' = every asset truly vulnerable to it)
  TRI(text, groups)                 set a priority (or False positive) on every open finding in those ranges
  VAL(text, key)                    validate one finding and set the right status
  REM(text, targets)                get those (asset, vuln) pairs fixed AND verified by a rescan
  EXC(text, key)                    compensating control + a complete, time-limited risk exception
  REP(text, need)                   write the executive summary
  QZ(text, options, answer, explain)  ·  CV(vector)  score a CVSS vector
"""

PEOPLE = {"rafael": "Rafael Ortiz, Vulnerability Management Lead", "monica": "Monica Hayes, CISO", "andre": "Andre Wallace, Infrastructure Manager",
          "kim": "Kim Nguyen, Operations Applications", "bill": "Bill Tran, Warehouse Systems"}

CHAPTERS = [
    (1, "Know what you have", "You can't protect what you don't know exists. Asset inventory, discovery, and the device nobody owns."),
    (2, "Your first scan", "Scan the internet-facing DMZ, read a finding properly, and fix your first critical."),
    (3, "Credentials matter", "Network vs credentialed scans, false positives from back-ported patches, and the dangerous false negative."),
    (4, "Prioritise like a pro", "CVSS by hand, CISA KEV, exposure and asset criticality - the policy that decides what gets fixed first."),
    (5, "Fix it right", "Patches, configuration changes, change management - and verifying the fix actually worked."),
    (6, "When you can't patch", "Legacy and vendor-locked systems, OT safety, compensating controls and risk exceptions."),
    (7, "Fire drills", "A new actively-exploited flaw drops. Find every affected asset, contain, patch, verify - fast."),
    (8, "Reporting", "Metrics leaders understand: SLA compliance, MTTR, KEV exposure - and a one-page executive summary."),
    (9, "Audit week", "The full lifecycle, end to end, with the auditors watching."),
]


def SCAN(text, typ, groups, safe=False, guide=()):
    return {"type": "scan", "text": text, "need": {"type": typ, "groups": groups, "safe": safe}, "guide": list(guide)}


def ANS(text, answers, explain, guide=()):
    return {"type": "answer", "text": text, "answers": answers if isinstance(answers, (list, str)) else [answers], "explain": explain, "guide": list(guide)}


def PICK(text, truth, guide=()):
    return {"type": "pick", "text": text, "truth": truth, "guide": list(guide)}


def TRI(text, groups, guide=()):
    return {"type": "triage", "text": text, "groups": groups, "guide": list(guide)}


def VAL(text, key, guide=()):
    return {"type": "validate", "text": text, "key": key, "guide": list(guide)}


def REM(text, targets, guide=()):
    return {"type": "remediate", "text": text, "targets": targets if isinstance(targets, str) else [list(t) for t in targets], "guide": list(guide)}


def EXC(text, key, guide=()):
    return {"type": "exception", "text": text, "key": key, "guide": list(guide)}


def REP(text, guide=()):
    return {"type": "report", "text": text, "guide": list(guide)}


def QZ(text, options, answer, explain):
    return {"type": "quiz", "text": text, "options": options, "answer": answer, "explain": explain}


def CV(vector, note=""):
    return {"type": "cvss", "vector": vector, "note": note}


MISSIONS = []


def M(mid, ch, title, who, brief, objectives, debrief, learn=(), inject=(), shadow=False, prescan=False):
    MISSIONS.append({"id": mid, "chapter": ch, "title": title, "who": who, "brief": brief, "objectives": objectives, "debrief": debrief, "learn": list(learn),
                     "inject": [tuple(x) for x in inject], "shadow": shadow, "prescan": prescan, "seed": sum(ord(c) for c in mid) * 7907})


G_SCAN = ["Scanner ▸ New scan.", "Pick the scan type and tick the target ranges the objective names.", "Start it - results appear in seconds (a real scan takes hours)."]

# ------------------------------------------------------------------ 1
M("1-1", 1, "Welcome to Tidemark", "rafael",
  "Rafael here - welcome. Tidemark moves freight through the Port of Houston and Galveston, and until today nobody did vulnerability management full-time. "
  "Before we scan anything: read 'The vulnerability management lifecycle' and 'Asset inventory' in Learn, then look at Assets.",
  [QZ("What's the FIRST step of the vulnerability management lifecycle?", ["Identify / inventory assets", "Run a scan", "Patch everything", "Write a report"],
      "Identify / inventory assets", "You can't scan, prioritise or protect what you don't know exists."),
   ANS("Assets page: how many assets are in Tidemark's inventory?", "dyn:inventory_count", "Every scan, priority and report starts from this list - keep it accurate.",
       ["Open Assets - the count is at the top."]),
   ANS("Which asset has the highest business criticality AND faces the internet, and handles customer shipment tracking? (asset name)", ["TML-TRACK01"],
       "Criticality 5 + internet-facing = the asset where a flaw hurts most.", ["Assets: sort/scan the list for exposure 'internet' and criticality 5."]),
   QZ("Asset criticality is mainly about…", ["How much the business depends on the asset", "How old it is", "How many vulnerabilities it has", "Its CVSS score"],
      "How much the business depends on the asset", "Criticality = business impact if it's compromised or goes down. It feeds the risk-based priority.")],
  "Good - you know the estate. Next, let's find out whether the inventory is telling the truth.", learn=["lifecycle", "assets"])
M("1-2", 1, "What else is out there?", "rafael",
  "Inventories go stale. A discovery scan sweeps the ranges and lists every host that answers. Compare it with the inventory.",
  [SCAN("Run a discovery scan across ALL five ranges.", "discovery", ["DMZ", "Servers", "Users", "Network", "OT"], guide=G_SCAN),
   ANS("One host answered that isn't in the inventory. What's its IP address?", ["10.10.50.199"], "Unknown hosts are shadow IT - unmanaged, unpatched, unmonitored.",
       ["Open the scan results: hosts without a name/inventory tag stand out."])],
  "An unmanaged box on the user network. Let's see what it's running.", learn=["assets", "scanning"], shadow=True)
M("1-3", 1, "The box nobody owns", "rafael",
  "Scan the user range properly and find out what that unknown host is. Then deal with it.",
  [SCAN("Run a network (uncredentialed) scan of the Users range.", "network", ["Users"], guide=G_SCAN),
   ANS("What's running on 10.10.50.199 that makes it critical? (one word)", ["jenkins"], "An unauthenticated Jenkins script console = anyone on the network runs code on it.",
       ["Findings: filter by asset 10.10.50.199."]),
   REM("Fix it: nobody claims the box, so enable Jenkins authentication or decommission it - then rescan to verify.", [("10.10.50.199", "jenkins")],
       ["Remediation ▸ New change on 10.10.50.199: 'Enable Jenkins authentication' or 'Decommission'.", "It's a critical, trivially exploitable flaw - emergency change is justified.",
        "Rescan the Users range (network scan) to verify."])],
  "Turned out a developer spun it up for a demo last year. Shadow IT is everywhere - discovery scans are how you find it.", learn=["remediation"], shadow=True)

# ------------------------------------------------------------------ 2
M("2-1", 2, "Scan the DMZ", "rafael",
  "The DMZ is what the internet can touch. Run a network scan of it - an outside attacker sees roughly what an unauthenticated scan sees.",
  [SCAN("Run a network scan of the DMZ range.", "network", ["DMZ"], guide=G_SCAN),
   ANS("How many CRITICAL findings did your DMZ scan report? (a number)", "dyn:dmz_criticals", "Counting is the start - not every critical is equally urgent, and some may be false positives.",
       ["Scanner ▸ your scan ▸ the severity counts at the top."]),
   ANS("Which DMZ asset has a flaw that's on CISA's Known Exploited Vulnerabilities list? (asset name)", ["TML-VPN01"], "KEV = attackers are using it right now.",
       ["Findings: the KEV column / badge."])],
  "The VPN. That's the one attackers scan the whole internet for.", learn=["scanning", "cve_cvss"], inject=[("TML-VPN01", "sw=fortios:6.0.4")])
M("2-2", 2, "Read the finding", "rafael",
  "Open the FortiOS finding and read it like a pro: CVE, CVSS vector, evidence, solution. Learn ▸ 'CVE, CVSS, CWE' first.",
  [QZ("CVE-2018-13379 is…", ["A unique ID for one specific public vulnerability", "A severity score", "A type of weakness", "A Fortinet product version"],
      "A unique ID for one specific public vulnerability", "CVE = the name. CVSS = how severe. CWE = what kind of mistake (here CWE-22 path traversal)."),
   CV("AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H", "The FortiOS flaw's vector."),
   QZ("In that vector, what does PR:N mean?", ["No privileges/login needed to attack", "Needs a privileged user", "Physical access", "No network needed"],
      "No privileges/login needed to attack", "PR = Privileges Required. N = none: the attacker doesn't need an account."),
   QZ("The finding's 'evidence' section is there so you can…", ["See exactly why the scanner thinks it's vulnerable - and judge if it's right", "Copy it to the CVE database", "Calculate EPSS", "Skip validation"],
      "See exactly why the scanner thinks it's vulnerable - and judge if it's right", "Always read the evidence: version banner? actual installed file? config response?")],
  "Now you can read any scanner output. Time to fix it.", learn=["cve_cvss"], inject=[("TML-VPN01", "sw=fortios:6.0.4")])
M("2-3", 2, "Fix the VPN", "andre",
  "Andre, infrastructure. Rafael says my VPN is on fire. It's a P1 under our policy - 48 hours - so this can't wait for Saturday's window.",
  [REM("Upgrade FortiOS on TML-VPN01 with the right change type, then verify with a rescan.", [("TML-VPN01", "fortios_vpn")],
       ["Remediation ▸ New change ▸ TML-VPN01 ▸ 'Upgrade fortios'.", "Type: emergency - it's P1 (KEV + internet-facing + critical asset) and the window is 3 days away.",
        "Write a short justification (KEV, internet-facing, credential theft).", "Rescan the DMZ - the finding should show Resolved."]),
   QZ("The vendor patch is in. What ELSE does this specific flaw require?", ["Reset all VPN users' passwords - they may already be stolen", "Nothing", "Disable the VPN forever", "Reboot the DC"],
      "Reset all VPN users' passwords - they may already be stolen", "CVE-2018-13379 leaked credentials. Patching closes the hole; it doesn't un-steal passwords.")],
  "Patched and verified - and the help desk is handling the forced password resets. That's a full fix.", learn=["remediation", "change"], inject=[("TML-VPN01", "sw=fortios:6.0.4")])
M("2-4", 2, "Severity isn't priority", "rafael", "A quick check before we go deeper.",
  [QZ("Two findings: CVSS 9.8 on an isolated lab PC, and CVSS 7.5 on the internet-facing site that's on CISA KEV. Fix first?", ["The 7.5 KEV internet-facing one", "The 9.8", "Whichever was found first", "Both at once"],
      "The 7.5 KEV internet-facing one", "CVSS is severity in a vacuum. Priority adds exploitation (KEV), exposure and business criticality."),
   QZ("CVSS base score 7.5 is rated…", ["High", "Critical", "Medium", "Low"], "High", "0.1-3.9 Low · 4.0-6.9 Medium · 7.0-8.9 High · 9.0-10.0 Critical.")],
  "Hold onto that - chapter 4 is all about it.", learn=["prioritization"])

# ------------------------------------------------------------------ 3
M("3-1", 3, "What the network scan missed", "rafael",
  "An unauthenticated scan only sees what a service reveals over the network. A credentialed scan logs in and reads what's actually installed. Compare them on the servers.",
  [SCAN("Run a network scan of the Servers range.", "network", ["Servers"], guide=G_SCAN),
   SCAN("Now run a credentialed scan of the Servers range.", "credentialed", ["Servers"], guide=G_SCAN),
   ANS("Which High/KEV vulnerability did ONLY the credentialed scan find on TML-FS01? (name or CVE)", ["printnightmare", "cve-2021-34527", "print spooler", "print nightmare"],
       "PrintNightmare is a local check (patch level + Print Spooler) - invisible to an uncredentialed scan. That's a false NEGATIVE in the network scan.",
       ["Findings: filter to TML-FS01 and look at which scan found what ('Found by')."])],
  "Uncredentialed-only programs miss most of the real risk inside. Credentialed scans are the standard for internal assets.", learn=["scanning", "fp_fn"],
  inject=[("TML-FS01", "patch=2021-05")])
M("3-2", 3, "The false positive", "rafael",
  "The DMZ scan flags TML-MAIL01 for an Apache 'critical'. Red Hat keeps old version numbers and back-ports fixes. Prove whether it's real before anyone wastes a weekend.",
  [SCAN("Run a network scan of the DMZ.", "network", ["DMZ"], guide=G_SCAN),
   VAL("Validate the Apache finding on TML-MAIL01 and set the correct status.", "TML-MAIL01|apache_old",
       ["Findings ▸ TML-MAIL01 ▸ the Apache finding ▸ read the evidence: it's a version-banner check.", "Click Validate - it checks the installed package with credentials.",
        "The changelog shows the CVE was back-ported → mark it False positive (with a note)."]),
   VAL("Validate the OpenSSH (regreSSHion) finding on TML-WEB01 too.", "TML-WEB01|regresshion",
       ["Same pattern: banner says 8.9p1, Ubuntu back-ported the fix.", "Validate, then mark False positive."])],
  "Two 'criticals' that weren't. Document why - next quarter's scan will flag them again and the note saves the next person an afternoon.", learn=["fp_fn"])
M("3-3", 3, "Hidden in plain sight", "rafael", "Browsers update themselves... except when they don't. Check the workstations properly.",
  [SCAN("Run a credentialed scan of the Users range.", "credentialed", ["Users"], guide=G_SCAN),
   PICK("Select every workstation running an outdated Chrome.", "vuln:chrome", ["Findings: filter by 'Chrome' - or Assets ▸ search the software column."]),
   QZ("A credentialed scan reports nothing on a host because the login FAILED. That's a…", ["False negative risk - check 'credentials used' on every host", "False positive", "True negative", "Clean result"],
      "False negative risk - check 'credentials used' on every host", "Always check the scan's authentication status - a failed login quietly turns it into a network scan.")],
  "Two machines that hadn't restarted Chrome in weeks. Small, but this is how you get exploited on a Tuesday.", learn=["fp_fn"],
  inject=[("TML-WS-003", "sw=chrome:128"), ("TML-WS-006", "sw=chrome:129")])

# ------------------------------------------------------------------ 4
M("4-1", 4, "CVSS by hand", "rafael", "Read 'CVSS v3.1 explained'. Then score these the way the calculator does.",
  [CV("AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H", "Log4Shell."), CV("AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H", "HiveNightmare - local."),
   CV("AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N", "A typical XSS."),
   QZ("Scope: Changed (S:C) means…", ["Exploiting it affects things beyond the vulnerable component's own security authority", "The vendor changed the code", "It needs a reboot", "It only affects scope documents"],
      "Exploiting it affects things beyond the vulnerable component's own security authority", "e.g. escaping a sandbox/VM, or a DC flaw that hands over the whole domain.")],
  "You'll never need to do this by hand at work - but understanding the vector is how you sanity-check a score.", learn=["cvss"])
M("4-2", 4, "KEV, EPSS and friends", "rafael", "Read 'Exploitation: KEV, EPSS and SSVC'.",
  [QZ("CISA's KEV catalog lists vulnerabilities that…", ["Have reliable evidence of active exploitation", "Have CVSS 10", "Are older than a year", "Affect government only"],
      "Have reliable evidence of active exploitation", "Federal agencies must fix KEVs by a due date - everyone else should treat them as top priority."),
   QZ("EPSS gives…", ["The probability a CVE will be exploited in the next 30 days", "A severity score", "The patch release date", "The CWE class"],
      "The probability a CVE will be exploited in the next 30 days", "EPSS (FIRST) is a likelihood model. KEV = already exploited. CVSS = how bad if exploited."),
   QZ("Which is the BEST single signal that something must be fixed this week?", ["It's on CISA KEV and internet-facing", "CVSS above 7", "The scanner says Critical", "It's new"],
      "It's on CISA KEV and internet-facing", "Exploited + reachable is about as real as risk gets.")],
  "Now let's use all of it together on our own estate.", learn=["exploitation"])
M("4-3", 4, "Triage the servers", "rafael",
  "Last Sunday's scheduled credentialed scan is in. Use Tidemark's risk policy (Learn ▸ 'Risk-based prioritisation') to set a priority on every open server finding.",
  [TRI("Set the right priority (P1-P4) on every open finding in the Servers range - or mark it False positive.", ["Servers"],
       ["Findings ▸ filter Range = Servers, Status = open.", "For each: severity points (Crit 4, High 3, Med 2, Low 1) + KEV (+2) or public exploit (+1) + exposure (internet +2, internal 0, restricted -1, isolated -2) + criticality (4-5 +1, 1-2 -1).",
        "≥7 = P1 · 5-6 = P2 · 3-4 = P3 · ≤2 = P4. The 'Why this priority' panel shows the policy maths once you've set yours.", "Submit the triage from Tasks."])],
  "Zerologon on a DC came out P1 - correctly. Medium config findings on internal servers landed in P3 where they belong.", learn=["prioritization"], prescan=True,
  inject=[("TML-DC01", "patch=2020-06"), ("TML-FS01", "patch=2021-05")])
M("4-4", 4, "Triage the DMZ", "rafael", "Same policy, internet-facing assets. Watch how exposure changes things. If you run your own network scan too, validate any version-banner findings before trusting them.",
  [TRI("Set priorities (or False positive) on every open finding in the DMZ.", ["DMZ"],
       ["Same method - internet exposure is +2.", "Validate anything that's a version-banner check before trusting it."])],
  "Exposure moved a 7.5 path traversal ahead of most 9.8s. That's risk-based VM.", learn=["prioritization", "fp_fn"], prescan=True,
  inject=[("TML-WEB01", "sw=apache:2.4.49"), ("TML-MFT01", "flag=cert_expired"), ("TML-MAIL01", "flag=tls10")])

# ------------------------------------------------------------------ 5
M("5-1", 5, "Zerologon", "andre", "Both DCs missed the 2020 updates during a migration. P1 - domain takeover. Patch, then prove it.",
  [REM("Patch both domain controllers with the right change type and verify with a credentialed rescan.", [("TML-DC01", "zerologon"), ("TML-DC02", "zerologon")],
       ["Remediation ▸ TML-DC01 ▸ Install OS updates ▸ emergency (P1).", "Same for TML-DC02 (stagger DCs in real life so one is always up).", "Credentialed scan of Servers to verify."]),
   QZ("While you're on the DCs: what's the hardening step for PrintNightmare-style risk on a domain controller?", ["Disable the Print Spooler service", "Install a printer", "Open port 445", "Nothing"],
      "Disable the Print Spooler service", "DCs don't print. Removing the attack surface beats patching it.")],
  "Domain controllers patched and verified. The audit trail shows emergency changes with justification - exactly what the CAB wants.", learn=["remediation", "change"],
  inject=[("TML-DC01", "patch=2020-06"), ("TML-DC02", "patch=2020-06")])
M("5-2", 5, "Configuration debt", "andre", "Not everything is a patch. These are settings - normal changes in Saturday's window.",
  [REM("Fix SMB signing on TML-FS01 and TML-SQL01, and TLS 1.0 on TML-SQL01. Verify with a rescan.", [("TML-FS01", "smb_signing"), ("TML-SQL01", "smb_signing"), ("TML-SQL01", "tls_old")],
       ["Remediation ▸ each asset ▸ 'Require SMB signing' / 'Disable TLS 1.0/1.1'.", "Type: normal - these are P3, they wait for the maintenance window.",
        "Rescan Servers (credentialed or network both see these)."])],
  "Config findings are most of a real backlog. Normal changes, batched into the window - no drama.", learn=["remediation", "change"])
M("5-3", 5, "Verify or it didn't happen", "rafael",
  "The web team says they 'patched Apache' on TML-WEB01 via Ubuntu updates. Their network scan still shows the KEV finding. Who's right?",
  [REM("Get CVE-2021-41773 on TML-WEB01 fixed and VERIFIED (it's P1).", [("TML-WEB01", "apache_41773")],
       ["Remediation ▸ TML-WEB01 ▸ OS updates (distro back-port) or upgrade Apache - emergency.", "A network rescan may STILL flag it - it reads the version banner.",
        "Verify with a credentialed scan (DMZ), and mark the banner finding False positive after validating."]),
   QZ("After patching, the network scan still reports the finding. The credentialed scan doesn't. Trust…", ["The credentialed result - then validate and document", "The network result", "Neither - reinstall", "Whichever is newer"],
      "The credentialed result - then validate and document", "Credentialed = installed package truth. Banner checks can't see back-ports.")],
  "Verification isn't 'someone said it's done'. It's evidence from a rescan that can actually see the fix.", learn=["fp_fn", "remediation"],
  inject=[("TML-WEB01", "sw=apache:2.4.49")])
M("5-4", 5, "Change management", "andre", "Quick one - how changes work here.",
  [QZ("A P3 finding on a production server should be fixed…", ["As a normal change in the next maintenance window", "As an emergency change today", "Whenever the admin feels like it", "Never"],
      "As a normal change in the next maintenance window", "Emergency changes bypass normal review - save them for real emergencies (P1)."),
   QZ("Every change request should include…", ["What, why, risk, a rollback plan, and how you'll verify", "Only the patch name", "The CVSS score only", "Nothing - just do it"],
      "What, why, risk, a rollback plan, and how you'll verify", "The CAB (change advisory board) approves based on risk and the back-out plan."),
   QZ("A patch breaks the application after install. You should have had…", ["A tested rollback plan (and ideally tested it in staging first)", "More patches", "A bigger server", "A new CVE"],
      "A tested rollback plan (and ideally tested it in staging first)", "Test in non-prod, have a back-out plan, then deploy.")],
  "That's change management. Next: the systems you can't patch at all.", learn=["change"])

# ------------------------------------------------------------------ 6
M("6-1", 6, "The yard server", "kim",
  "Kim, Ops Applications. YardMaster only runs on Server 2012 R2 - the vendor's new version ships in Q2. I know the scanner screams about it. What can we do?",
  [EXC("Reduce the risk on TML-APP01's unsupported OS with a compensating control, then file a complete, time-limited risk exception.", "TML-APP01|win_eol",
       ["Try patching: the change fails - vendor-locked. That's your evidence for the exception.", "Remediation ▸ TML-APP01 ▸ Firewall ACL (only the yard terminals) or isolate - normal change.",
        "Findings ▸ the 'Unsupported Windows' finding ▸ Request risk exception: owner (the system owner, Kim Nguyen), justification, compensating controls, expiry ≤ 90 days, replacement plan."])],
  "That's how grown-up programs handle legacy: reduce the risk, document it, put a date on it, and track the replacement.", learn=["exceptions", "inhibitors"], prescan=True)
M("6-2", 6, "Scanning the warehouse", "bill",
  "Bill, warehouse systems. Fair warning: the conveyor PLC falls over if you look at it funny. Last time IT scanned it the sorting line stopped for 40 minutes.",
  [SCAN("Run a network scan of the OT range WITHOUT taking down the conveyor (exclude WH-PLC-01 or use safe checks).", "network", ["OT"], safe=True,
        guide=["Scanner ▸ New scan ▸ Network ▸ OT.", "Tick 'Safe checks only' AND/OR add WH-PLC-01 to Exclusions.", "Never run an aggressive scan against fragile OT."]),
   ANS("Which OT device still has factory default credentials? (asset name)", ["WH-CAM-01"], "Default creds on cameras are how botnets like Mirai built themselves."),
   REM("Fix the default credentials on that camera and verify.", [("WH-CAM-01", "default_creds")], ["Remediation ▸ WH-CAM-01 ▸ Change the default admin password.", "Rescan the OT range (safely!)."])],
  "No outage, one fix. OT is where 'availability first' stops being a slogan.", learn=["ot", "scanning"])
M("6-3", 6, "Segment the line", "bill", "The HMI runs Windows 7 Embedded and the PLC speaks unauthenticated Modbus. Neither can be 'patched'. Contain them.",
  [EXC("WH-HMI-01's unsupported OS: isolate it and file a risk exception.", "WH-HMI-01|win_eol",
       ["Remediation ▸ WH-HMI-01 ▸ Move to an isolated network segment.", "Exception: owner Bill Tran, controls = isolation, expiry ≤ 90 days, plan = vendor upgrade/replacement."]),
   EXC("WH-PLC-01's unauthenticated Modbus: isolate it and file a risk exception.", "WH-PLC-01|modbus",
       ["Same pattern. Modbus has no authentication by design - segmentation IS the control.", "The weekly scan used safe checks, so the PLC was scanned without crashing - the Modbus finding is in Findings."])],
  "Isolated OT network, documented exceptions with dates. That's what an ICS auditor wants to see.", learn=["ot", "exceptions"], prescan=True,
  inject=[("WH-PLC-01", "flag=modbus")])
M("6-4", 6, "Inhibitors to remediation", "rafael", "CySA+ loves this topic. Read 'Inhibitors to remediation' first.",
  [QZ("A vendor contract says the system is unsupported if anyone patches it. That's an inhibitor called…", ["Proprietary / vendor-locked system", "Degrading functionality", "Business process interruption", "Governance"],
      "Proprietary / vendor-locked system", "Legacy and proprietary systems are the classic inhibitors - answer: compensating controls + exception + replacement plan."),
   QZ("Patching the billing server means 4 hours of downtime during month-end close. That's…", ["Business process interruption", "Legacy system", "MOU", "False positive"],
      "Business process interruption", "Schedule around the business (the window after close), or apply a mitigation until then."),
   QZ("A managed service provider will only patch per the agreement's timelines. The document that sets those terms is…", ["The SLA / MOU with the provider", "The CVE", "The CVSS vector", "The KEV list"],
      "The SLA / MOU with the provider", "Contracts (SLAs, MOUs) can slow remediation - VM programs negotiate patch timelines into them.")],
  "Knowing WHY things don't get patched is half of getting them patched.", learn=["inhibitors"])

# ------------------------------------------------------------------ 7
M("7-1", 7, "Log4Shell morning", "monica",
  "Monica, CISO. Overnight advisory: a Log4j flaw is being mass-exploited (Intel ▸ advisories). I want to know every place we run it within the hour, and the internet-facing ones fixed today.",
  [PICK("Find EVERY asset with a vulnerable Log4j - scanned or not.", "vuln:log4shell",
        ["Intel ▸ the advisory tells you what to look for (log4j < 2.17.1).", "Assets ▸ search 'log4j' in the software column - inventory finds things scans haven't covered yet.",
         "Or run a credentialed scan of all ranges."]),
   REM("Fix and verify Log4Shell on every affected asset.", "vuln:log4shell",
       ["Internet-facing first. A WAF virtual patch can buy hours - but upgrade log4j (emergency change) is the fix.", "Verify with a credentialed scan."])],
  "Inventory answered in minutes what scanning would have taken hours to. That's why chapter 1 mattered.", learn=["exploitation", "remediation"],
  inject=[("TML-TRACK01", "sw=log4j:2.14.1"), ("TML-BKP01", "sw=log4j:2.14.1")])
M("7-2", 7, "MOVEit", "kim", "The MOVEit vulnerability is everywhere in the news - and we run MOVEit. Customers are asking.",
  [REM("Fix and verify MOVEit on TML-MFT01.", [("TML-MFT01", "moveit")], ["Emergency change (P1).", "Verify with a rescan."]),
   QZ("After patching an actively exploited web app like MOVEit, you also need to…", ["Hunt for signs of compromise (web shells, new admin accounts, unusual downloads)", "Nothing", "Delete all files", "Change the CVSS"],
      "Hunt for signs of compromise (web shells, new admin accounts, unusual downloads)", "If it was exploitable for weeks, assume someone may have got in first - hand it to the SOC.")],
  "Patched, verified, and the SOC is hunting for human2.aspx. Customers get a clear answer.", learn=["exploitation"], inject=[("TML-MFT01", "sw=moveit:2023.0.0")])
M("7-3", 7, "ProxyLogon", "andre", "Outlook on the web is published to the internet. The Exchange box is two updates behind.",
  [REM("Fix and verify ProxyLogon on TML-EXCH01.", [("TML-EXCH01", "proxylogon")], ["Upgrade Exchange (security update) - emergency.", "Verify with a rescan."]),
   ANS("Under the policy, what priority is ProxyLogon on TML-EXCH01? (P1-P4)", ["P1", "1"], "Critical (4) + KEV (2) + internet (2) + criticality 4 (+1) = 9 → P1.")],
  "Third KEV this week, third verified fix. You're getting fast.", learn=["prioritization"], inject=[("TML-EXCH01", "sw=exchange:2021.1")])

# ------------------------------------------------------------------ 8
M("8-1", 8, "Metrics that matter", "monica", "Leadership doesn't want 400 rows. They want to know if risk is going down. Reports ▸ have a look, and read 'VM metrics and reporting'.",
  [ANS("Reports: how many open findings are on CISA KEV right now? (a number)", "dyn:open_kev", "KEV exposure is one of the best single board-level risk numbers."),
   ANS("Reports: what was SLA compliance over the last 90 days? (a percentage number)", "dyn:sla_pct", "SLA compliance = fixed within the policy deadline ÷ fixed."),
   QZ("MTTR means…", ["Mean time to remediate - average days from discovery to fix", "Maximum time to report", "Minimum time to reboot", "Mean time to rescan"],
      "Mean time to remediate - average days from discovery to fix", "Track it per priority - P1 MTTR is the one leaders care about.")],
  "Numbers with context. Now put them in a page Monica can take to the board.", learn=["reporting"], prescan=True,
  inject=[("TML-DC01", "patch=2020-06"), ("TML-WEB01", "sw=apache:2.4.49"), ("TML-WS-004", "sw=chrome:128")])
M("8-2", 8, "The executive summary", "monica", "One page. Plain English. What's our exposure, are we meeting SLAs, what do you need from me.",
  [REP("Write the executive summary (Reports ▸ Executive summary).",
       ["Lead with the headline: overall risk trend in one sentence.", "Include the real numbers from Reports: open KEV findings, open criticals, SLA compliance %.",
        "Name the top risks in business terms (which systems, what could happen).", "Finish with clear asks/recommendations (decisions or resources you need)."])],
  "That's a summary a CISO can use. No jargon soup, just risk, trend and asks.", learn=["reporting"], prescan=True,
  inject=[("TML-DC01", "patch=2020-06"), ("TML-WEB01", "sw=apache:2.4.49"), ("TML-WS-004", "sw=chrome:128")])
M("8-3", 8, "Exception review", "monica", "Quarterly exception review. Read 'Risk exceptions' again.",
  [QZ("An exception reaches its expiry date and the system still isn't replaced. Correct response?", ["Re-review: renew only with fresh justification and sign-off, or escalate", "Auto-renew it", "Delete the finding", "Ignore it"],
      "Re-review: renew only with fresh justification and sign-off, or escalate", "Exceptions that silently roll over become permanent risk."),
   QZ("Who should sign a risk exception?", ["The business owner of the system (risk owner), with security's review", "The scanner", "Any analyst", "The vendor"],
      "The business owner of the system (risk owner), with security's review", "Security advises; the business owns and accepts the risk.")],
  "Good. Exceptions are a tool, not a hiding place.", learn=["exceptions"])

# ------------------------------------------------------------------ 9
M("9-1", 9, "Audit week", "monica",
  "External auditors are here all week. Show them the whole lifecycle working - safely, with evidence.",
  [SCAN("Run a credentialed scan of every range - without taking down the conveyor.", "credentialed", ["DMZ", "Servers", "Users", "Network", "OT"], safe=True,
        guide=["Exclude WH-PLC-01 and/or safe checks.", "Credentialed - the auditors will ask why if it isn't."]),
   TRI("Triage the DMZ.", ["DMZ"], ["Policy maths, validate banner findings."]),
   REM("Fix and verify both P1s in the DMZ.", [("TML-VPN01", "fortios_vpn"), ("TML-TRACK01", "log4shell")], ["Emergency changes, then a credentialed rescan."]),
   EXC("TML-SCALE01 (truck scale, Server 2008, vendor-locked): compensating control + exception.", "TML-SCALE01|win_eol",
       ["ACL or isolate, then a complete exception: owner Bill Tran, ≤ 90 days, replacement plan."]),
   REP("Write the executive summary of the week.", ["Real numbers from Reports, top risks, what you fixed, what you need."])],
  "The auditors' note says 'mature, risk-based vulnerability management with evidence'. You built that. Well done.", learn=["lifecycle", "reporting"],
  inject=[("TML-VPN01", "sw=fortios:6.0.4"), ("TML-TRACK01", "sw=log4j:2.14.1"), ("TML-MAIL01", "flag=tls10")])
M("9-2", 9, "Final review", "rafael", "Last questions before your review with Monica.",
  [QZ("A scanner reports 1,200 findings. What do you do FIRST?", ["Prioritise by risk (KEV, exposure, criticality) and validate the top ones", "Fix them in the order listed", "Fix all Criticals by CVSS", "Ask for a bigger team"],
      "Prioritise by risk (KEV, exposure, criticality) and validate the top ones", "Risk-based prioritisation is the whole job."),
   QZ("Best evidence a vulnerability is fixed?", ["A rescan that can see the fix (credentialed) no longer reports it", "The admin's email", "The change ticket is closed", "The CVSS went down"],
      "A rescan that can see the fix (credentialed) no longer reports it", "Verify with evidence."),
   QZ("You can't patch a system. The right sequence is…", ["Compensating controls → documented, time-limited exception → replacement plan", "Ignore it", "Mark it False positive", "Turn off the scanner"],
      "Compensating controls → documented, time-limited exception → replacement plan", "Reduce, document, date, track."),
   QZ("Scanning OT/ICS devices, the top concern is…", ["Availability - don't crash the process (safe/passive scanning, exclusions, coordinate with operations)", "Speed", "Finding the most CVEs", "Cost"],
      "Availability - don't crash the process (safe/passive scanning, exclusions, coordinate with operations)", "In OT, availability and safety come first.")],
  "From an inventory that lied to an audit-ready program. That's a career's worth of fundamentals - and most of CySA+ domain 2.", learn=["lifecycle"])

BY_ID = {m["id"]: m for m in MISSIONS}
