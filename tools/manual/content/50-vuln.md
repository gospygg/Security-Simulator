# Vuln Management {#vuln}

In Vuln Management you run the vulnerability management program for **Tidemark Logistics**, a freight and port logistics company. The job is the whole lifecycle: know what you have, scan it, validate what the scanner says, prioritise by real risk, fix it (or mitigate it and document why you can't), verify the fix, and report the numbers to leadership.

| Part | What it is | Pressure |
|---|---|---|
| 📖 Story | 30 missions in 9 chapters, from an inventory that lies to an audit-ready program. | None |
| 🌐 Free Roam | Endless tasks: fix and verify, triage, validate, find affected assets, exceptions, CVSS. | None |
| ⏱ Patch sprints | Six timed tiers: burn down the week's riskiest findings. No hints. | High |
| 🧰 Practice sandbox | The whole network with random problems and an unknown host. Nothing graded. | None |
| 🎓 Learn | 14 lessons, a guide for every mission, a 35-entry vulnerability reference, drills and a CVSS v3.1 calculator. | None |

Your mentor here is **Rafael, the VM Lead**. He can see the finding you have open.

The bottom of the page list always shows Tidemark's two key rules: the **maintenance window is Saturday 02:00-06:00**, and the remediation deadlines (SLAs) are **P1 = 48 hours, P2 = 14 days, P3 = 30 days, P4 = 90 days**.

## The network {#vuln-network}

Tidemark's assets are in five ranges:

| Range | Network | What's there |
|---|---|---|
| DMZ | `172.20.1.0/24` | Internet-facing systems: VPN, web, file transfer, mail |
| Servers | `10.10.10.0/24` | Domain controllers, databases, internal applications |
| Users | `10.10.50.0/24` | Workstations |
| Network | `10.10.0.0/24` | Switches and network gear |
| OT | `10.30.5.0/24` | Warehouse operational technology, including a conveyor PLC |

> [!warn] Some OT devices are **fragile**: a network or credentialed scan without safe checks crashes them, and the warehouse sorting line stops. Exclude them or tick **Safe checks only**. Story chapter 6 is about this.

## VM Home {#vuln-home}

::: figure vuln-home
shot: vuln-home
caption: VM Home.
1 | .vh-rank | Rank and XP
2 | .vh-card.story | Story chapters
3 | .vh-card.free | Free Roam
4 | .vh-card.chal .tiers | Patch sprints
5 | #vh-sand | Practice sandbox
6 | .vh-card.lrn | Library, drills and the vulnerability reference
:::

Missions unlock in order; a resume bar appears when something is running; only one thing runs at a time.

### Ranks {#vuln-ranks}

| Rank | XP needed |
|---|---|
| VM Trainee | 0 |
| Junior Vulnerability Analyst | 300 |
| Vulnerability Analyst | 1,000 |
| Senior Vulnerability Analyst | 2,500 |
| Vulnerability Management Engineer | 4,500 |
| VM Program Lead | 7,500 |
| Head of Exposure Management | 12,000 |

## The Vuln Management screen {#vuln-layout}

| Group | Pages |
|---|---|
| (top) | [VM Home](#vuln-home), [Tasks](#vuln-tasks) |
| Program | [Assets](#vuln-assets), [Scanner](#vuln-scanner), [Findings](#vuln-findings), [Remediation](#vuln-remediation), [Intel](#vuln-intel), [Reports](#vuln-reports) |
| Learn | [Library](#vuln-library), [Mission guides](#vuln-guides), [Vuln reference](#vuln-vulndb), [Drills & CVSS calculator](#vuln-drills) |

Tasks and the Program pages need something running; Learn works any time. The number next to **Tasks** is how many tasks are left (✓ when all are done).

**The context bar** shows what's running (STORY, FREE ROAM, SPRINT or SANDBOX), how many tasks are done, the sprint clock or your Free Roam level, and **✅ Finish mission** when everything is complete. **The side panel** has 📋 Tasks (the briefing and task list; in a sprint, the findings to fix), 🧑‍🏫 Mentor and 🗒️ Notes.

## Story missions {#vuln-story}

| Chapter | Title | What happens |
|---|---|---|
| 1 | Know what you have | Asset inventory, discovery, and the device nobody owns |
| 2 | Your first scan | Scan the internet-facing DMZ, read a finding properly, fix your first critical |
| 3 | Credentials matter | Network vs. credentialed scans, false positives from back-ported patches, and the dangerous false negative |
| 4 | Prioritise like a pro | CVSS by hand, CISA KEV, exposure and asset criticality |
| 5 | Fix it right | Patches, configuration changes, change management - and verifying the fix worked |
| 6 | When you can't patch | Legacy and vendor-locked systems, OT safety, compensating controls, risk exceptions |
| 7 | Fire drills | Log4Shell, MOVEit, ProxyLogon: find every affected asset, contain, patch, verify - fast |
| 8 | Reporting | SLA compliance, MTTR, KEV exposure - and a one-page executive summary |
| 9 | Audit week | The full lifecycle, end to end, with the auditors watching |

The mission score is the average of its task scores: 90+ ★★★, 70+ ★★☆, otherwise ★☆☆. The first completion gives twice the score in XP; replays give a quarter.

## Tasks {#vuln-tasks}

**Tasks** shows every task in what's running as a card. Many are completed automatically when the game sees the work done in the Program pages (a pop-up says "Task complete ✅").

::: figure vuln-tasks
shot: vuln-tasks
caption: The Tasks page during a mission.
1 | .brief-box | The briefing
2 | .tcard >> nth=0 | A task card
3 | .tc-hints >> nth=0 | Hints and Ask Rafael
:::

| Icon | Task | How you complete it |
|---|---|---|
| 🔎 | Scan | Run the kind of scan it names, on the ranges it names - without crashing fragile OT. Each crash costs 25. |
| ✍️ | Answer | Type the answer and **Check**. |
| ❓ | Question | Pick an answer. |
| 🧮 | CVSS | Work out the base score of the vector shown. **Open the calculator** helps. |
| 🎯 | Pick | Tick every asset that is affected (by a new advisory, say). Missed and wrongly ticked assets are listed. |
| 🧾 | Triage | Set a priority on every open finding in scope in [Findings](#vuln-findings) (or mark validated false positives), then **Submit triage**. The result compares your priorities with the policy's. |
| 🔬 | Validate | Open the finding, **Validate** it, set the right status, then **Check**. |
| 🛠️ | Remediate | Fix the listed findings. Done automatically once a rescan that can see the fix no longer reports them. Policy flags lower the score. |
| 📝 | Exception | Apply a compensating control, then file a [risk exception](#vuln-exceptions) from the finding. |
| 📊 | Report | Write the [executive summary](#vuln-report). |

Every card (except in sprints) has **💡 Hint**, which reveals the next step and costs 10 points, and **🧑‍🏫 Ask Rafael**. Wrong answers also cost points: 15 each for answers, 30 for CVSS scores.

## Assets {#vuln-assets}

**Program ▸ Assets** is the inventory.

::: figure vuln-assets
shot: vuln-assets
caption: The asset inventory with one asset selected.
1 | #as-q | Search name, IP, OS, owner or software
2 | #as-t | Every asset
3 | .ud .kv | Owner, criticality, exposure, ports, controls
4 | .ud .tbl | Installed software and versions
:::

Each asset shows its range, OS, **criticality** (●●●●● = 5, the most important), **exposure** and number of open findings, plus tags: **not in inventory** (found by a scan but nobody listed it), **legacy**, **fragile**, **DOWN** and **decommissioned**.

| Exposure | Means |
|---|---|
| 🌐 internet | Reachable from the internet. |
| 🌐 internet + WAF | Internet-facing, behind a web application firewall. |
| 🏢 internal | Only from inside the network. |
| 🔒 restricted (ACL) | Only from a few allowed addresses. |
| 🧱 isolated | Cut off from the rest of the network. |

Click an asset to see its owner, ports, compensating controls and the **installed software** the inventory agent reports - searching for a product name (for example `log4j`) is how you find every affected asset when a new vulnerability drops. **🧾 Findings for this asset** and **🛠️ Plan a change** jump to the other pages.

## Scanner {#vuln-scanner}

**Program ▸ Scanner** runs scans, like Nessus or OpenVAS.

::: figure vuln-scanner
shot: vuln-scanner
caption: The scanner with a finished scan.
1 | .scan-new | Set up a new scan: name, type, targets (exclusions and safe checks are further down)
2 | #sh-list | Scan history
3 | #sh-det | Results: hosts and findings
:::

| Scan type | What it does |
|---|---|
| Discovery | Ping sweep and port scan. Finds hosts - no vulnerability checks. |
| Network (uncredentialed) | What an attacker sees remotely. Version-banner checks can give **false positives**. |
| Credentialed | Logs in (domain account for Windows, SSH key for Linux) and reads what's installed. Accurate, and finds local issues a network scan can't see. |
| Web application | Crawls web apps: JavaScript libraries, headers, web-exposed flaws. |

Choose a type, tick the target ranges, optionally exclude assets (Ctrl-click for several), and tick **Safe checks only** if the scan includes anything fragile. If a fragile device is in range and not protected, the game warns you first. **▶ Start scan**.

The history lists every scan with its type, targets, exclusions and findings by severity - and **⚠ crashed** if it took something down. Click a scan for its results:

- **Hosts** - IP, name, OS, open ports, and (for credentialed scans) whether the login worked. "✘ no - remote checks only" means the scanner couldn't log in, so local vulnerabilities on that host are **not** being checked: a false negative waiting to happen. A host marked **no DNS / not in inventory** is something nobody knew about.
- **Findings** - severity, CVSS and KEV tags, title and host. Click one to open it in Findings.

## Findings {#vuln-findings}

**Program ▸ Findings** is the findings register: everything every scan has found.

::: figure vuln-findings
shot: vuln-findings
caption: A finding opened in the register.
1 | .tool-head | Search and filter
2 | #ff-t | The register
3 | .fd .kv | Asset, exposure, CVSS, exploitation, status
4 | #fd-val | Validate
5 | .fd .seg | Set the priority (status, notes, fix options and Plan a change are below)
:::

Filter by text (asset, CVE, title), range, severity, and Open / All / Closed. Click a finding to see:

| Part | What it tells you |
|---|---|
| Asset, owner, criticality, exposure, controls | Where it is and how much it matters. |
| CVSS v3.1 | The base score and full vector. |
| Exploitation | Whether it's on CISA KEV, has a public exploit, or no known exploitation. |
| Found by / first seen / status | Which scan types reported it, and where it stands. |
| Description, evidence, solution | What it is, the scanner's plugin output, and the vendor's fix. |

**🔬 Validate** checks whether it's real - for example by comparing the installed package with the vendor's back-ported fix. It reports **Confirmed - real** or **False positive** with how it was checked.

**Triage:** set the priority (P1-P4) and the status (Open, In remediation, False positive). Once you've set a priority, the **Policy** line shows how Tidemark's policy scores it, so you can check your reasoning. Marking a false positive without validating first asks you to confirm - that's how real vulnerabilities get ignored. **Notes** are saved as you type.

**Fix options** lists what fixes it and what compensating controls reduce its risk. **🛠️ Plan a change** opens Remediation for that asset; **📝 Request risk exception** files an [exception](#vuln-exceptions).

### Tidemark's prioritisation policy {#vuln-policy}

Priority comes from **risk points**, not severity alone:

| Factor | Points |
|---|---|
| Severity | Critical 4 · High 3 · Medium 2 · Low 1 |
| Exploitation | On CISA KEV +2 · public exploit +1 · none known +0 |
| Exposure | internet +2 · internet behind a WAF (for web flaws the WAF covers) +1 · internal 0 · restricted −1 · isolated −2 |
| Asset criticality | 4-5: +1 · 3: 0 · 1-2: −1 |

| Risk points | Priority | Fix within |
|---|---|---|
| 7 or more | P1 | 48 hours |
| 5-6 | P2 | 14 days |
| 3-4 | P3 | 30 days |
| 2 or less (and all Info) | P4 | 90 days |

> [!tip] This is why "severity isn't priority": a critical on an isolated, low-criticality box can be P3, while a high on an internet-facing system that's on KEV is P1.

## Remediation {#vuln-remediation}

**Program ▸ Remediation** is where fixes happen, through change requests.

::: figure vuln-remediation
shot: vuln-remediation
caption: Planning a change.
1 | #cr-a | The asset
2 | #cr-acts | What to do - and what it fixes or only mitigates
3 | .chg-new .opt-row >> nth=-2 | Normal change
4 | .chg-new .opt-row >> nth=-1 | Emergency change
5 | #cr-why | Justification, risk, rollback, verification
:::

1. Pick the **asset**.
2. Pick the **action**. Each one says what it **fixes** (green) or only **reduces the risk of** (amber). Legacy or vendor-locked systems carry a warning.
3. Pick the **change type**: **Normal** (approved by the CAB, done in the Saturday window - for P2-P4) or **Emergency** (expedited, done now - only for P1).
4. Write the justification: what and why, the risk, the rollback plan, and how you'll verify.
5. **Submit & implement**.

Afterwards, **verify**: rescan with a scan type that can actually see the fix. A finding is only fixed when a rescan stops reporting it. Mitigations reduce risk but leave the finding open - file an exception for it.

The right side lists every change (with its result) and every risk exception on file. Using an emergency change for something that isn't P1, or a normal change for a P1, is a policy flag.

### Risk exceptions {#vuln-exceptions}

When a finding can't be fixed now - a vendor-locked system, a legacy device - you apply a compensating control and file a **risk exception** from the finding. It's graded:

| Part | Points | What earns them |
|---|---|---|
| Compensating control applied | 30 | One of the controls listed for this finding is actually in place on the asset. |
| Risk owner | 15 | The system's **business owner** - security doesn't accept business risk on their behalf. |
| Time-limited | 15 | 90 days or less, then re-reviewed. |
| Justification | 15 | Why it can't be fixed now. |
| Compensating controls described | 15 | The actual controls (ACL, isolation/VLAN, monitoring…). |
| Remediation / replacement plan | 10 | How and when it will really be fixed. |

## Intel {#vuln-intel}

**Program ▸ Intel** lists advisories relevant to what Tidemark runs - each with KEV status, CVEs, CVSS, a summary, the affected product and version to look for, and the recommended action. **🗺️ Search the inventory** finds every asset running it. Below is the list of CISA KEV entries in the scanner's database.

## Reports {#vuln-reports}

**Program ▸ Reports** is the program's numbers.

::: figure vuln-reports
shot: vuln-reports
caption: The Reports page.
1 | .kpis | Headline numbers
2 | .two > div:first-child | Open findings by severity and priority
3 | .two > div:last-child | MTTR against SLA, and the riskiest assets
:::

| Number | What it is |
|---|---|
| Open findings | Everything not fixed or dismissed. |
| Open on CISA KEV | The ones attackers are known to be using. Leadership's first question. |
| Open criticals | Critical-severity findings still open. |
| Past their SLA | Overdue for their priority. |
| SLA compliance | Share of fixes in the last 90 days done within their SLA. |
| Risk points | Total risk, by the policy. |
| MTTR | Mean time to remediate, per priority, over 90 days - against the SLA. |
| Riskiest assets | Where the risk is concentrated. |

### The executive summary {#vuln-report}

Report tasks ask for a one-page summary for leadership, graded out of 100:

| Part | Points | What earns them |
|---|---|---|
| Open KEV findings | 15 | The real number from Reports. |
| Open critical findings | 15 | The real number from Reports. |
| SLA compliance % | 15 | The real number from Reports. |
| Top risks in business terms | 15 | What could happen to the business: customer data, operations, shipments, ransomware. |
| Clear asks / recommendations | 15 | What you need from leadership: a decision, approval, budget, resources. |
| Headline / trend | 10 | Open with whether risk is going up or down. |
| Length | 15 | A short page - about 150-500 words. |

## Free Roam {#vuln-freeroam}

Free Roam gives one task at a time - fix and verify, triage, validate, find affected assets, file an exception, score a CVSS vector - matched to your level.

| Task score | Level change |
|---|---|
| 90 or more | +0.45 |
| 75 to 89 | +0.25 |
| 55 to 74 | 0 |
| below 55 | −0.25 |
| Skipped with **Next task ▶** | −0.15 |

The level names run from Warm-up (1) to Master (10). Scoring 70+ keeps your streak going.

## Patch sprints {#vuln-sprints}

A patch sprint is this mode's Challenge. You get a set of new findings and a clock, with no hints. **Verify fixes worth at least 70% of the total risk points** - highest risk first, with the right change types and no outages.

| Tier | Name | Minutes | Findings |
|---|---|---|---|
| 1 | Quiet week | 15 | 3 |
| 2 | Patch Tuesday | 18 | 4 |
| 3 | Busy month | 22 | 5 |
| 4 | KEV storm | 25 | 6 |
| 5 | Audit prep | 28 | 7 |
| 6 | Everything at once | 32 | 8 |

Each finding is worth risk points by its priority: **P1 = 8, P2 = 4, P3 = 2, P4 = 1**. A finding only counts once a rescan has verified the fix. Your score is the share of the target you reached (up to 100), **minus 10 for each policy flag** (a crashed device, the wrong change type, and so on). Reaching the target with no flags earns a time bonus. Grades: A 90+, B 80+, C 65+, D 50+, F below. **B or better unlocks the next tier.** **End sprint** finishes early.

## Practice sandbox {#vuln-sandbox}

**🧰 Open the sandbox** gives you Tidemark's network with six random problems and an unknown host hidden somewhere - shadow IT that nobody put in the inventory. Every tool works and nothing is graded. A good way to practise the whole lifecycle:

1. A discovery scan of all ranges - spot the host that isn't in the inventory.
2. A credentialed scan (exclude the PLC, or use safe checks).
3. In Findings: validate, and prioritise with the policy.
4. In Remediation: changes, compensating controls, exceptions.
5. Rescan to verify, and watch the numbers move in Reports.

## Library {#vuln-library}

**Learn ▸ Library** has 14 lessons in five groups: **Start here** (the VM lifecycle; asset inventory and attack surface), **Scanning** (scan types; CVE, CVSS, CWE and CPE - reading a finding; false positives, false negatives and validation), **Prioritisation** (CVSS v3.1 explained; KEV, EPSS and SSVC; Tidemark's risk-based policy), **Remediation** (remediation options; patch and change management; risk exceptions; inhibitors to remediation; OT/ICS and fragile devices) and **Reporting** (VM metrics and reporting). **🧑‍🏫 Quiz me on this** asks Rafael to check your understanding.

## Mission guides {#vuln-guides}

**Learn ▸ Mission guides** shows every story mission's briefing and the step-by-step guidance for each of its objectives - the same guidance the hints give, all at once.

## Vuln reference {#vuln-vulndb}

**Learn ▸ Vuln reference** describes all 35 vulnerabilities in the scanner's database. Search by CVE or product. Each entry shows its severity and KEV status, product, CVEs and CWE, the CVSS vector broken down metric by metric, how it's exploited, **how it's detected** (remotely, only by a credentialed scan, by a web scan, or by version banner - where back-port false positives happen), what it is, and the fix.

## Drills & CVSS calculator {#vuln-drills}

**Learn ▸ Drills & CVSS calculator**:

::: figure vuln-calc
shot: vuln-calc
caption: The CVSS v3.1 calculator.
1 | .lrn-side .li >> nth=0 | The calculator
2 | .lrn-main .pad | Pick each metric; the score and vector update as you go
:::

- **🧮 CVSS v3.1 calculator** - pick a value for each of the eight base metrics (Attack Vector, Attack Complexity, Privileges Required, User Interaction, Scope, Confidentiality, Integrity, Availability) and see the score, severity and vector string. It uses the exact FIRST CVSS v3.1 formula, so it gives the same scores as the official calculator.
- Six quick-fire drills, ungraded: **Score the CVSS vector**, **CVSS metrics**, **Priority from the policy**, **Which scan type?**, **Best remediation**, and **True or false positive?**

## Vuln Management progress and saves {#vuln-progress}

Vuln Management saves to `save\vuln\progress.json`: XP, finished missions and stars, Free Roam level, sprint unlocks and best grades, and the session in progress. The [Stats](#gs-stats) screen shows scans run, outages caused by scans, findings triaged, fixes verified, false positives caught, exceptions filed, policy flags, CVSS vectors scored correctly and executive summaries written.
