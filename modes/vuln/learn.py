"""Vuln Management - Learn: lessons (CySA+ domain 2 focus), threat-intel advisories, and drill question banks."""
import random

from . import vulndb as VD

ARTICLES = []


def A(aid, cat, title, why, body):
    ARTICLES.append({"id": aid, "cat": cat, "title": title, "why": why, "body": body.strip()})


A("lifecycle", "Start here", "The vulnerability management lifecycle", "Everything in this mode follows these steps - and so does every VM job.", """
Vulnerability management (VM) is a **continuous cycle**, not a scan:

1. **Identify assets** - know what exists, who owns it, how critical it is, where it's exposed.
2. **Scan / assess** - find vulnerabilities (network, credentialed, agent, web scans).
3. **Validate** - weed out false positives; confirm what's real.
4. **Prioritise** - by RISK, not just severity: exploitation (KEV/EPSS), exposure, business criticality.
5. **Remediate** - patch, reconfigure, upgrade... or mitigate with compensating controls and document an exception.
6. **Verify** - rescan with a scan that can actually see the fix.
7. **Report** - metrics that show whether risk is going down.

Then back to 1 - new assets, new CVEs every day (~100+ a day are published).

**Your tools here:** 🗺️ Assets · 🔎 Scanner · 🧾 Findings (the register) · 🛠️ Remediation (changes + exceptions) · 📰 Intel (advisories) · 📊 Reports.

> CySA+ CS0-004 Domain 2 (Vulnerability Management) is about a third of the exam - this mode covers it end to end.""")

A("assets", "Start here", "Asset inventory and attack surface", "You can't protect - or scan, or prioritise - what you don't know about.", """
An **asset inventory** records every system with: owner, business **criticality** (how much the business depends on it), **exposure** (internet-facing / internal / isolated), OS and software, location.
- **Criticality** here: 1 (nice to have) - 5 (the business stops without it).
- **Exposure**: internet-facing assets are attacked constantly; internal ones need an attacker inside first; isolated ones are hardest to reach.

**Discovery scans** (ping sweeps, port scans - think nmap) find hosts the inventory doesn't know: **shadow IT** - test servers, forgotten appliances, a developer's demo box. Unknown = unpatched and unmonitored.

**Attack surface management** = continuously finding everything exposed (especially to the internet) - domains, IPs, cloud services, forgotten subdomains.""")

A("scanning", "Scanning", "Scan types: network, credentialed, agent, web, passive", "Choosing the wrong scan type is the #1 reason programs miss real risk.", """
- **Discovery** - which hosts and ports are alive. No vulnerability checks.
- **Network / uncredentialed** - what an outside attacker sees. Reads service banners and probes remotely. Misses local issues (installed patches, desktop apps) and can raise **false positives** from version banners.
- **Credentialed / authenticated** - logs in (Windows domain account, SSH key) and reads installed packages, patches, registry and config. Far more accurate and complete. The standard for internal assets. Always check the scan actually authenticated.
- **Agent-based** - a small agent on each machine reports in; great for laptops that are rarely on the network.
- **Web application (DAST)** - crawls web apps for app-level flaws (XSS, outdated JS libraries, headers). Tools: Burp, OWASP ZAP, Nikto.
- **Passive** - watches network traffic to identify assets and versions without sending probes. Ideal for fragile OT.
- **Internal vs external** - scanning from inside vs from the internet (what attackers see first).
- **Compliance scans** - check configuration against a benchmark (CIS, DISA STIG) or a standard (PCI DSS requires quarterly external scans by an Approved Scanning Vendor).

**Scan safely:** schedule around business hours, use **safe checks**, **exclude** fragile devices, coordinate with owners. Tools: Nessus, OpenVAS/Greenbone, Qualys, Rapid7 InsightVM, nmap.""")

A("cve_cvss", "Scanning", "CVE, CVSS, CWE, CPE - reading a finding", "Every finding speaks this language.", """
- **CVE** (Common Vulnerabilities and Exposures) - the ID of one public vulnerability: *CVE-2021-44228*.
- **CVSS** (Common Vulnerability Scoring System) - a 0-10 **severity** score + a **vector** describing it: *CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H* = 10.0.
- **CWE** (Common Weakness Enumeration) - the TYPE of mistake: CWE-89 SQL injection, CWE-22 path traversal.
- **CPE** - a standard name for the affected product/version.
- **NVD** - NIST's database that enriches CVEs with CVSS and CPE.

**Read every finding in this order:** title → CVE → CVSS + vector → **evidence** (WHY the scanner thinks so: version banner? installed file? config response?) → affected asset → solution.

Severity bands (CVSS v3): 0.1-3.9 **Low** · 4.0-6.9 **Medium** · 7.0-8.9 **High** · 9.0-10.0 **Critical** · 0 = Info.""")

A("cvss", "Prioritisation", "CVSS v3.1 explained", "CySA+ expects you to read a vector and know what each part means.", """
**Base metrics** (the vector):
- **AV** Attack Vector - N network (remote) · A adjacent (same LAN/Bluetooth) · L local (needs a session on the box) · P physical.
- **AC** Attack Complexity - L low (reliable) · H high (needs special conditions, races, timing).
- **PR** Privileges Required - N none · L basic user · H admin.
- **UI** User Interaction - N none · R a user must do something (open a file, click).
- **S** Scope - U unchanged · C changed: impact reaches beyond the vulnerable component (sandbox escape, VM escape, DC → whole domain).
- **C / I / A** - impact on Confidentiality, Integrity, Availability: H high · L low · N none.

The worst combination: AV:N/AC:L/PR:N/UI:N - remote, easy, no login, no user. Add S:C/C:H/I:H/A:H and it's 10.0.

**Temporal** metrics (exploit maturity, fix available) and **Environmental** metrics (your asset's importance, mitigations) adjust the base score for YOUR situation - that's the bridge to risk-based priority.

CVSS 4.0 (2023) adds attack requirements and splits impact into the vulnerable vs subsequent systems - same idea, finer grain. Use the CVSS calculator drill in Learn ▸ Drills.""")

A("exploitation", "Prioritisation", "Exploitation: KEV, EPSS, SSVC", "Severity says how bad. These say how LIKELY - which matters more.", """
- **CISA KEV** (Known Exploited Vulnerabilities) - CVEs with reliable evidence of exploitation in the wild. US federal agencies must fix them by a due date (BOD 22-01). For everyone: KEV = top of the list.
- **EPSS** (Exploit Prediction Scoring System, by FIRST) - probability (0-1) that a CVE will be exploited in the next 30 days. Only a few % of CVEs are ever exploited; EPSS helps find them early.
- **SSVC** (Stakeholder-Specific Vulnerability Categorization, CISA) - a decision tree: exploitation status → exposure → automatable → mission/well-being impact → Track / Track* / Attend / Act.
- **Threat intel** - vendor advisories, CERTs, ISACs, your SOC. "Is anyone attacking this?" beats "how bad could it be?"

Rule of thumb: **exploited (KEV) + reachable (internet) + important (criticality)** = act now.""")

A("prioritization", "Prioritisation", "Risk-based prioritisation (Tidemark policy)", "The policy every triage task in this mode is graded on - and close to how real programs work.", """
**Risk = likelihood × impact.** Tidemark turns that into points:

| Factor | Points |
|---|---|
| Severity: Critical / High / Medium / Low | 4 / 3 / 2 / 1 |
| On CISA KEV (actively exploited) | +2 |
| Public exploit / trivially exploitable (not KEV) | +1 |
| Exposure: internet / internet behind WAF / internal / restricted (ACL) / isolated | +2 / +1 / 0 / -1 / -2 |
| Asset criticality 4-5 / 3 / 1-2 | +1 / 0 / -1 |

**Priority & SLA** (time to remediate):

| Points | Priority | Fix within |
|---|---|---|
| 7 or more | **P1** | 48 hours (emergency change allowed) |
| 5-6 | **P2** | 14 days |
| 3-4 | **P3** | 30 days |
| 2 or less | **P4** | 90 days |

Info findings are P4. Compensating controls change **exposure**, which lowers the priority - but the finding stays open until it's fixed or covered by an exception.""")

A("fp_fn", "Scanning", "False positives, false negatives, validation", "Trust, but verify - in both directions.", """
- **False positive** - reported but not actually vulnerable. Classic cause: **back-ported patches**. Red Hat, Ubuntu and others fix CVEs in their own package builds but keep the old version number (httpd 2.4.6 on RHEL 7 has years of fixes). A banner-based check ("Server: Apache/2.4.6") flags it anyway.
- **False negative** - vulnerable but NOT reported. Causes: uncredentialed scan (can't see patches/apps), failed authentication, host excluded or offline, missing plugin, firewall blocking the scanner. Far more dangerous - nobody looks.
- **True positive / true negative** - correct results.

**Validate before you act (and before you dismiss):** read the evidence; check installed package version and changelog (`rpm -q --changelog httpd | grep CVE`); compare with the vendor advisory; confirm the scan authenticated. Document every false positive with the reason - the scanner will flag it again next week.""")

A("remediation", "Remediation", "Remediation options", "Patching is one tool of several - picking the right one is the skill.", """
- **Patch / update** - install the vendor fix (OS cumulative update, application security update).
- **Upgrade** - move to a fixed version of the product (Log4j 2.17.1, FortiOS 6.4.x).
- **Configuration change** - disable SMBv1, require SMB signing, disable TLS 1.0, change default passwords, turn off unused services.
- **Compensating controls** (mitigation - risk goes down, vulnerability stays): firewall ACLs, network segmentation/isolation, WAF virtual patching, disabling a feature, extra monitoring.
- **Risk acceptance / exception** - documented, owner-signed, time-limited.
- **Decommission / replace** - remove the asset (unused, unowned) or replace unsupported systems.
- **Transfer** - insurance or a vendor contract (risk management option, rarely the VM answer).

After every remediation: **verify by rescan**. For credential-theft bugs (FortiOS, MOVEit, ProxyLogon), patching isn't enough - reset credentials and hunt for compromise.""")

A("change", "Remediation", "Patch and change management", "Most outages are caused by changes - process keeps fixes from becoming incidents.", """
- **Normal change** - planned, reviewed by the CAB (change advisory board), deployed in a **maintenance window** (here: Saturday 02:00-06:00). Most remediation.
- **Emergency change** - expedited approval for urgent risk (P1: actively exploited, exposed). Still documented, reviewed afterwards. Using it for low-risk work erodes trust in the process.
- **Standard change** - pre-approved routine (e.g. monthly workstation patches).

Every change request: **what, why, risk, test results, rollback (back-out) plan, verification plan**. Test patches in non-production first where you can. Patch management cadence: Microsoft's Patch Tuesday (2nd Tuesday monthly), out-of-band fixes for emergencies.""")

A("exceptions", "Remediation", "Risk exceptions (acceptance)", "Sometimes the right answer is 'not yet' - done properly.", """
A **risk exception** documents a decision to leave a vulnerability unfixed for now. A complete one has:
- **Risk owner** - the business owner of the system (they accept the risk; security advises).
- **Justification** - why it can't be fixed now (vendor lock, business process, replacement scheduled).
- **Compensating controls** - what reduces the risk meanwhile (segmentation, ACLs, monitoring).
- **Expiry** - a date (here: max 90 days), then re-review.
- **Remediation plan** - how and when it will really be fixed (upgrade, replacement).

Exceptions that auto-renew forever become invisible permanent risk. Review them quarterly.""")

A("inhibitors", "Remediation", "Inhibitors to remediation", "A CySA+ favourite: why real organisations don't 'just patch'.", """
- **Legacy systems** - out of support, no patches exist (Windows 7/2008/2012).
- **Proprietary / vendor-locked systems** - the vendor certifies one build; patching voids support (medical devices, scale systems, ICS).
- **Business process interruption** - downtime during critical periods (month-end close, peak season).
- **Degrading functionality** - the fix breaks something (disabling TLS 1.0 breaks an old client; SMBv1 off breaks an old scanner).
- **Organisational governance** - approvals, CAB schedules, unclear ownership.
- **MOUs / SLAs** - contracts with providers that set (slow) patch timelines.

Answer pattern: **compensating controls + documented exception + plan** - and negotiate better terms next time.""")

A("ot", "Remediation", "OT/ICS and fragile devices", "In operational technology, a scan can stop a production line - or worse.", """
OT (operational technology) / ICS = PLCs, HMIs, SCADA - systems that move physical things. Priorities flip: **availability and safety first**.
- Legacy protocols like **Modbus** and DNP3 often have **no authentication**. You can't patch that in - you segment it.
- Many devices crash under aggressive scanning. Use **passive** monitoring, **safe checks**, **exclusions**, scan windows agreed with operations.
- Purdue model: keep OT in its own zones, with tightly controlled conduits to IT.
- Patching OT is slow (vendor certification, downtime) - compensating controls and exceptions are normal.""")

A("reporting", "Reporting", "VM metrics and reporting", "If leaders can't see progress, the program loses funding.", """
**Useful metrics**
- Open findings by priority and severity - and the **trend** over time.
- **KEV exposure** - how many actively-exploited vulns are open (target: 0).
- **SLA compliance** - % fixed within the policy deadline.
- **MTTR** - mean time to remediate, per priority.
- **Coverage** - % of assets scanned (credentialed) recently.
- Exceptions open and expiring.

**Executive summary** (one page): headline (is risk going up or down?), key numbers, the top risks in business terms (what system, what could happen), what was fixed, and clear **asks** (decisions, resources). Technical detail goes in an appendix for the teams that fix things.""")

ORDER = [a["id"] for a in ARTICLES]
BY_ID = {a["id"]: a for a in ARTICLES}

# ------------------------------------------------------------------ threat intel advisories
ADVISORIES = {
    "log4shell": ("Apache Log4j 'Log4Shell' mass exploitation", "Attackers are spraying ${jndi:ldap://...} strings at every internet-facing service. Any Java application using log4j-core 2.0-beta9 to 2.17.0 is at risk - including inside third-party products.",
                  "Find every log4j-core < 2.17.1 (inventory + credentialed scans). Upgrade; WAF rules as a stop-gap. Prioritise internet-facing."),
    "fortios_vpn": ("Fortinet SSL-VPN credential dump published", "A list of ~87,000 FortiGate SSL-VPN credentials harvested via CVE-2018-13379 has been posted on a criminal forum.",
                    "Upgrade FortiOS; reset ALL VPN users' passwords; enforce MFA."),
    "moveit": ("MOVEit Transfer zero-day exploited by Cl0p", "Mass exploitation of MOVEit Transfer (CVE-2023-34362) to steal stored files. Web shell 'human2.aspx' observed.",
               "Patch immediately; restrict HTTP/HTTPS access until patched; hunt for IOCs."),
    "proxylogon": ("Exchange Server ProxyLogon exploitation", "Multiple groups exploiting on-prem Exchange (CVE-2021-26855 chain) to drop web shells.",
                   "Install the March 2021 security update; check OWA/ECP folders for web shells."),
    "confluence": ("Confluence OGNL injection exploited", "Unauthenticated RCE in Confluence Server/Data Center (CVE-2022-26134) exploited within days.",
                   "Upgrade to a fixed version or block access until patched."),
    "zerologon": ("Zerologon exploitation against domain controllers", "Ransomware operators use CVE-2020-1472 to take over domains within minutes of getting inside.",
                  "Patch every DC (Aug 2020+), enable enforcement mode."),
    "ios_xe_webui": ("Cisco IOS XE web UI implants", "Tens of thousands of IOS XE devices implanted via CVE-2023-20198.", "Disable the HTTP server feature; upgrade; check for unknown accounts."),
    "apache_41773": ("Apache 2.4.49 path traversal exploited", "Scanning and exploitation of CVE-2021-41773 began within hours of disclosure.", "Upgrade httpd to 2.4.51+."),
}


def advisory(vid):
    v = VD.BY_ID[vid]
    t, s, a = ADVISORIES.get(vid, (v["title"], v["desc"], v["solution"]))
    return {"vid": vid, "title": t, "cves": v["cves"], "summary": s, "action": a, "product": v["product"], "kev": v["kev"], "cvss": v["cvss"],
            "look_for": "; ".join(f"{c[1]} {c[2]} {c[3]}" if c[0] == "sw" else f"{c[1]} == {c[2]}" if c[0] == "sw==" else "" for c in v["when"] if c[0] in ("sw", "sw==")) or v["solution"]}


# ------------------------------------------------------------------ drills
def _q(q, options, answer, explain):
    return {"q": q, "options": options, "answer": answer, "explain": explain}


def drill(kind, rng=None):
    rng = rng or random.Random()
    if kind == "score":
        v = rng.choice([x for x in VD.VULNS if x["vector"]])
        opts = sorted({v["cvss"], *[x["cvss"] for x in rng.sample(VD.VULNS, 6) if x["cvss"] != v["cvss"]]})[:4]
        if v["cvss"] not in opts:
            opts[-1] = v["cvss"]
        return _q(f"Score this vector: {v['vector']}", [str(o) for o in sorted(opts)], str(v["cvss"]), f"{v['title']} - {v['cvss']} ({v['sev']}).")
    if kind == "metric":
        k = rng.choice(list(VD.METRICS))
        name, vals = VD.METRICS[k]
        val = rng.choice(list(vals))
        others = [f"{name}: {vals[x]}" for x in vals if x != val]
        wrong_pool = others + [f"{VD.METRICS[o][0]}: {list(VD.METRICS[o][1].values())[0]}" for o in VD.METRICS if o != k]
        opts = [f"{name}: {vals[val]}"] + rng.sample(wrong_pool, 3)
        rng.shuffle(opts)
        return _q(f"In a CVSS v3.1 vector, what does {k}:{val} mean?", opts, f"{name}: {vals[val]}", f"{k} = {name}; {val} = {vals[val]}.")
    if kind == "priority":
        sev = rng.choice(["Critical", "High", "Medium"])
        kev = rng.random() < 0.4
        expl = (not kev) and rng.random() < 0.4
        ex = rng.choice(["internet", "internal", "restricted", "isolated"])
        crit = rng.randint(1, 5)
        pts = {"Critical": 4, "High": 3, "Medium": 2}[sev] + (2 if kev else 1 if expl else 0) + {"internet": 2, "internal": 0, "restricted": -1, "isolated": -2}[ex] + (1 if crit >= 4 else -1 if crit <= 2 else 0)
        p = 1 if pts >= 7 else 2 if pts >= 5 else 3 if pts >= 3 else 4
        return _q(f"Tidemark policy: {sev} finding, {'on CISA KEV' if kev else 'public exploit' if expl else 'no known exploitation'}, {ex} exposure, asset criticality {crit}. Priority?",
                  ["P1", "P2", "P3", "P4"], f"P{p}", f"{pts} points → P{p} (≥7 P1 · 5-6 P2 · 3-4 P3 · ≤2 P4).")
    if kind == "scantype":
        cases = [("You need to know which patches are missing on internal Windows servers.", "Credentialed scan"),
                 ("You want to see what an outside attacker sees on your public IPs.", "External network (uncredentialed) scan"),
                 ("Find hosts on a subnet that aren't in the inventory.", "Discovery scan"),
                 ("Check a customer portal for XSS and outdated JavaScript libraries.", "Web application scan"),
                 ("Assess fragile PLCs without sending probes.", "Passive monitoring"),
                 ("Laptops are rarely on the office network.", "Agent-based scanning")]
        text, ans = rng.choice(cases)
        opts = [ans] + rng.sample([c[1] for c in cases if c[1] != ans], 3)
        rng.shuffle(opts)
        return _q(f"Which scan type? {text}", opts, ans, f"{ans}.")
    if kind == "fix":
        cases = [("Windows Server missing last month's cumulative update.", "Patch (install the update)"),
                 ("SMBv1 enabled on a file server.", "Configuration change"),
                 ("Windows 2008 server running vendor-locked scale software.", "Compensating controls + risk exception"),
                 ("A forgotten test server nobody owns, with a critical flaw.", "Decommission"),
                 ("Log4j 2.14.1 bundled in an internet-facing Java app - vendor fix ships tomorrow.", "WAF virtual patch now, upgrade tomorrow"),
                 ("Expired TLS certificate.", "Configuration change")]
        text, ans = rng.choice(cases)
        opts = list(dict.fromkeys([ans] + [c[1] for c in rng.sample(cases, 4) if c[1] != ans]))[:4]
        rng.shuffle(opts)
        return _q(f"Best remediation? {text}", opts, ans, f"{ans}.")
    if kind == "fp":
        cases = [("Network scan: 'Apache < 2.4.52' on RHEL 7 httpd 2.4.6; package changelog lists the CVE as fixed.", "False positive"),
                 ("Credentialed scan: log4j-core-2.14.1.jar found in /opt/app/lib.", "True positive"),
                 ("Credentialed scan: no findings - but 'Credentialed checks: No (login failed)'.", "Possible false negative"),
                 ("Network scan: TLS 1.0 accepted on port 443 (handshake succeeded).", "True positive"),
                 ("Banner 'OpenSSH_8.9p1 Ubuntu-3ubuntu0.10' flagged for CVE-2024-6387; Ubuntu's notice says 0.10 includes the fix.", "False positive")]
        text, ans = rng.choice(cases)
        return _q(text, ["True positive", "False positive", "Possible false negative"], ans, {"False positive": "The fix was back-ported - version number alone misled the scanner.",
                                                                                              "True positive": "Direct evidence of the vulnerable thing.",
                                                                                              "Possible false negative": "No findings because it never logged in - fix credentials and rescan."}[ans])
    raise ValueError("Unknown drill.")


DRILLS = [("score", "Score the CVSS vector"), ("metric", "CVSS metrics"), ("priority", "Priority from the policy"), ("scantype", "Which scan type?"),
          ("fix", "Best remediation"), ("fp", "True or false positive?")]


def catalog():
    cats = []
    for a in ARTICLES:
        if a["cat"] not in cats:
            cats.append(a["cat"])
    return {"cats": cats, "articles": [{"id": a["id"], "cat": a["cat"], "title": a["title"]} for a in ARTICLES], "drills": DRILLS}


def article(aid):
    if aid not in BY_ID:
        raise KeyError(aid)
    return BY_ID[aid]
