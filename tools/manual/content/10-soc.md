# SOC Analyst {#soc}

In SOC Analyst you are a Tier 1 analyst in the Security Operations Center of Kestrel Logistics. Alerts arrive in a Splunk-style SIEM. Your job is to decide what each one really is, prove it from the logs, and either close it or hand it on to Incident Response with a clear note.

The mode has four ways to play and two add-ons:

| Part | What it is | Pressure |
|---|---|---|
| 📖 Story | 41 missions in 8 chapters, from "what is a SIEM" to running a whole shift. Every step has a hint. | None |
| 🌐 Free Roam | An endless live shift that adapts to how well you're doing. | None |
| ⏱ Challenge | Ten timed rush shifts with SLA clocks, Beginner I to Expert. | High |
| 🔥 Incident Drills | Contain a live attack on a network map. | Your choice of level |
| 🦈 Packet Lab (add-on) | A Wireshark-style packet analyzer with its own story, Free Roam and Challenge. | Your choice |
| 🛰️ Intel & Hunting (add-on) | MITRE ATT&CK, pivoting, threat hunts, detection rules and YARA. | Your choice |

The people you'll hear from:

| Person | Role |
|---|---|
| Maya Torres | SOC Lead. Sends your mission briefings and debriefs. |
| Sam Okoro | Incident Response lead. Receives your escalations and coaches you in Incident Drills. |
| Leo Park | Threat Intel. Runs the threat-intel feed and the Intel & Hunting missions. |

> [!tip] New to this? Play Story chapter 1 first. It teaches the SIEM from scratch, one click at a time, and nothing is timed.

## SOC Home {#soc-home}

SOC Home is the first page you see. It shows your rank and has one card for each way to play.

::: figure soc-home
shot: soc-home
caption: SOC Home with a few chapters finished.
1 | .sh-rank | Your rank, XP and progress to the next rank
2 | .sh-card.story | Story: chapters and missions
3 | .sh-card.free | Free Roam: your level and record
4 | .sh-card.chal .tiers | Challenge tiers - locked ones show 🔒
5 | #sh-drills | Incident Drills
6 | .sh-card.lrn | Shortcuts to Learn and Playbooks
:::

**Story card.** Each chapter opens to show its missions. A mission button shows:

- **▶ Start** - the next mission you can play.
- **★★☆** - finished, with the stars you earned. Click it to replay.
- **🔒** - locked. Missions unlock in order: finish one to open the next.

**Resume bar.** If a mission, shift or challenge is in progress, a bar at the top says "▶ In progress" with a **Continue** button.

Only one thing runs at a time. Starting something new while a mission is open asks you first, because leaving a mission loses the answers you gave in it.

### Ranks {#soc-ranks}

You earn [[XP]] from missions, Free Roam triage, Challenge runs and drills. Your rank in this mode depends only on SOC XP:

| Rank | XP needed |
|---|---|
| Trainee | 0 |
| Tier 1 Analyst I | 300 |
| Tier 1 Analyst II | 1,200 |
| Tier 1 Analyst III | 3,000 |
| Senior Tier 1 | 6,000 |
| Tier 2 Candidate | 10,000 |
| SOC Specialist | 16,000 |

Packet Lab and Intel & Hunting keep their own XP, shown on their own home pages.

## The SOC screen {#soc-layout}

Every SOC page has the same three parts.

::: figure soc-layout
shot: soc-mission
caption: Working mission 3-4 with the Mission panel open.
1 | .soc-nav | Page list - SIEM, Reference, Add-ons, Challenge
2 | #soc-ctx .ctx-kind | What's running: STORY, FREE ROAM or CHALLENGE
3 | #ctx-time | Simulated time in UTC
4 | #soc-ctx [data-d=mission] | Opens the Mission / Shift / Clock panel
5 | #soc-ctx [data-d=mentor] | Opens the AI mentor
6 | #ctx-leave | Leave the mission, end the shift or finish the run
7 | .soc-drawer | The side panel
:::

**The page list** (left) is grouped:

| Group | Pages |
|---|---|
| (top) | [SOC Home](#soc-home) |
| SIEM | [Overview](#soc-overview), [Incident Review](#soc-incidents), [Search](#soc-search), [Investigations](#soc-cases), [Threat Intel](#soc-intel), [Change Calendar](#soc-calendar) |
| Reference | [Assets & Identities](#soc-assets), [Detections](#soc-detections), [Decoder](#soc-decoder), [Playbooks](#soc-playbooks), [Learn](#soc-learn) |
| Add-ons | [Packet Lab](#soc-pk), [Intel & Hunting](#soc-th) |
| Challenge | [Incident Drills](#soc-drills) |

The six SIEM pages need something running, because they show that mission's or shift's logs. They are dimmed when nothing is running; clicking one sends you to SOC Home with the message "Nothing running". The Reference pages work any time. A red number next to **Incident Review** is the count of alerts you haven't triaged yet.

**The context bar** (top) shows what's running, its title and the simulated time. All times in the SOC are [[UTC]]. In Free Roam the clock is live and says "· live"; in a Challenge a countdown shows the time left.

**The side panel** (right) has three tabs. Click a tab's button in the context bar to open it; click the same button again to close the panel.

| Tab | What it shows |
|---|---|
| 🎯 Mission | In Story: the briefing, objectives, hints and the Finish button. In Free Roam it's called **Shift** and shows your level and the triage routine. In a Challenge it's called **Clock** and shows a big countdown. |
| 🧑‍🏫 Mentor | The [AI mentor](#gs-mentor). It can see the alert or search you're on. |
| 🗒️ Notes | Your [notes](#gs-notes) for this mode. Search results can be sent here with **📝 To notes**. |

## Story missions {#soc-story}

The story is 41 missions in eight chapters. Each mission is a small, self-contained shift: its own logs, its own alerts, and a list of objectives.

| Chapter | Title | What it teaches |
|---|---|---|
| 1 | Orientation | The SIEM: searching, reading events, fields, time and counting |
| 2 | Knowing normal | The company's baseline - most of what looks scary is normal |
| 3 | Identity attacks | Brute force, password spraying, impossible travel, MFA spam, rogue admins |
| 4 | Endpoint threats | Malware, hidden PowerShell, persistence, defence tampering |
| 5 | Network threats | Scans, beaconing, DNS tunnelling, data theft, exposed services |
| 6 | Web & email | Attacks on the customer portal and phishing against staff |
| 7 | Putting it together | Multi-stage attacks: connect alerts, build a case, write the report |
| 8 | Senior Tier 1 | Handoffs, tuning noisy rules, and the final shift |

### Starting a mission {#soc-story-start}

1. On [SOC Home](#soc-home), open a chapter and click a mission marked **▶ Start**.
2. A briefing from Maya opens: what's going on and what you'll learn. Click **Start**.
3. The 🎯 Mission panel opens on the right with your objectives, and you're taken to Incident Review (or to Search, if the mission has no alerts).

### Objectives {#soc-objectives}

Each objective has an icon that tells you what kind it is:

| Icon | Kind | How you complete it |
|---|---|---|
| ❓ | Question | Type or pick the answer and click **Check** (or press Enter). |
| ⚖️ | Triage | Click **Open alert …** and [triage](#soc-triage) that alert. |
| 🗂️ | Case | Build a case in [Investigations](#soc-cases) that links the listed alerts and has at least three timeline entries. |
| 📝 | Report | Click **📝 Write the report** and fill in the [incident report](#soc-report). |
| 🤝 | Handoff | Click **🤝 Write the handoff** and write the [shift handoff](#soc-handoff). |

Finished objectives turn green with ✅, and many show a 💡 explanation of why the answer is right.

### Hints {#soc-hints}

Every objective has a **💡 Hint** button. Each click shows one more step of the full walkthrough, for example "Search the Linux logs for failures from that IP". Steps that involve a search show the exact search with a **▶ Run** button that runs it for you.

When all steps are showing, a question's button changes to **Show me the answer**. The answer appears; type it in to continue.

Hints are never blocked, but they cost a little score:

| What you did | Score for that question |
|---|---|
| Right first time, no hints | 100 |
| Each wrong try | −15 |
| Each hint step | −10 |
| Lowest score if you got there yourself | 40 |
| Used **Show me the answer** | 20 |

For triage objectives each hint costs 5 points off the triage score.

> [!tip] The panel's **📖 Full step-by-step guide** opens the whole walkthrough in [Learn ▸ Mission guides](#soc-learn) without costing anything. It's there for when you want to read ahead or review a mission you've finished.

### Finishing and stars {#soc-stars}

When every objective is done, **🏁 Finish mission** lights up. Your mission score is the average of your objective scores:

| Score | Stars |
|---|---|
| 90 or more | ★★★ |
| 70 to 89 | ★★☆ |
| below 70 | ★☆☆ |

The first time you finish a mission you get **twice its score** in XP. Replays give a quarter of the score, and your best score is kept. The debrief from Maya explains what really happened; **Next mission ▶** starts the next one straight away.

### The incident report {#soc-report}

Missions in chapter 7 ask for an incident report, written for Incident Response. It has five boxes:

| Box | What to write |
|---|---|
| Summary | What happened, how bad, and the status now, in two or three sentences. |
| Scope | Hosts, users and data affected - and what you checked that was clean. |
| Indicators (IOCs) | IPs, domains, hashes and accounts, one per line. [Defanged](#soc-decoder) is fine. |
| Actions taken | What was done, by whom, and when (UTC). |
| Recommendations | How to stop it happening again. |

Click **Submit report** to have it graded out of 100, with a tip for each part. You can edit and resubmit as often as you like. The objective counts as done at 70 or more. [Learn ▸ Severity & procedures ▸ Incident report](#soc-learn) has a template.

### The shift handoff {#soc-handoff}

Chapter 8 asks for a shift handoff: a note for the analyst taking over. List every alert that is still open by its ID, its status, and exactly what the next person should do. Mention anything waiting on Incident Response. Like the report, it's graded out of 100 and you can resubmit.

## Free Roam {#soc-freeroam}

Free Roam is an endless shift. Constant normal activity flows into the logs, and every few minutes a real alert arrives with a pop-up ("🚨 New alert …"). There are no timers - take as long as you need on each alert.

To start, click **Start a shift** on [SOC Home](#soc-home). To stop, click **End shift** in the context bar. Your level and record are kept.

::: figure soc-free
shot: soc-drawer-free
caption: The Shift panel during Free Roam.
1 | .soc-drawer .kpis | Your level, streak and record
2 | .soc-drawer ol | The routine to follow on every alert
:::

**Your level** runs from 1 to 10 and changes after every triage:

| Triage score | Level change |
|---|---|
| 85 or more | +0.45 |
| 65 to 84 | +0.15 |
| below 65 | −0.5 |

Higher levels bring busier logs, subtler evidence and harder alert types. The level names are Gentle (1-2), Easy (3-4), Moderate (5-6), Busy (7-8) and Expert (9-10). Because a miss costs more than a good answer gains, the level settles where you are comfortable.

## Challenge {#soc-challenge}

Challenge is the only part of the SOC with real pressure. Each tier is a rush shift: a set of alerts already waiting, more arriving during the run, and a countdown.

| Tier | Name | Minutes | Alerts (about) |
|---|---|---|---|
| 1 | Beginner I | 8 | 5 |
| 2 | Beginner II | 8 | 6 |
| 3 | Novice | 10 | 7 |
| 4 | Apprentice | 10 | 8 |
| 5 | Analyst | 12 | 9 |
| 6 | Seasoned | 12 | 10 |
| 7 | Veteran | 14 | 11 |
| 8 | Senior | 14 | 12 |
| 9 | Elite | 15 | 13 |
| 10 | Expert | 15 | 15 |

Higher tiers also add more background noise and more alerts that are harder to read.

**SLA clocks.** Every alert has its own [[SLA]] clock, shown in the SLA column of Incident Review: critical 3 minutes, high 5, medium 8, low 12. A clock under one minute turns red; past zero it says BREACHED. Late triage costs points, and anything still untriaged when time runs out scores zero.

**Grade and unlocking.** At the end you get a grade - A (90+), B (80+), C (65+), D (50+) or F. A **B or better unlocks the next tier**. Your best grade and score for each tier are shown on the tier button.

To stop early, click **Finish run**. Untriaged alerts count as missed.

## Working an alert, start to finish {#soc-routine}

This is the routine the whole mode is built around. It works for every alert in Story, Free Roam and Challenge.

1. **Read the rule.** In [Incident Review](#soc-incidents), select the alert. Read "What it detects" and the rule logic: they tell you exactly what the rule saw, and what it didn't.
2. **Drill down.** Click **🔎 Drilldown search** to see the raw events behind the alert.
3. **Did it work?** Look for proof of success: a successful logon after the failures, an HTTP 200 after the attack, a process that actually ran, data that actually left. Blocked is not breached.
4. **Is it expected?** Check the [Change Calendar](#soc-calendar) for approved work, [Assets & Identities](#soc-assets) for who and what is involved, and [Threat Intel](#soc-intel) for the IPs and domains.
5. **Pivot.** Search for the other things involved - the same IP elsewhere, the same user on other hosts - to find the full scope.
6. **Triage with a note.** Pick the disposition and severity, and write down what you checked and why you decided.

The four dispositions:

| Disposition | Means | Example |
|---|---|---|
| True positive - escalate to Incident Response | Real, and it worked or is still going. | A spray that ended with a successful logon. |
| True positive - handled at Tier 1 | Real, but blocked or failed. No compromise. | 112 failed SSH logins, no success, IP blocked. |
| Benign true positive | Real activity, but expected or authorised. | A vulnerability scan that's on the Change Calendar. |
| False positive | The rule fired on something it shouldn't have. It needs tuning. | A "malware" alert on a file that's a known-good installer. |

> [!note] Severity follows impact. Raise it above the rule's default if the attack worked or hit something critical; lower it for blocked or benign activity.

## Overview {#soc-overview}

**SIEM ▸ Overview** is the dashboard for the current mission or shift.

::: figure soc-overview
shot: soc-overview
caption: The Security Overview dashboard.
1 | .kpis | Open alerts by severity, and the total in the window
2 | .dash-grid .panel:first-child | Events per log source - click one to search it
3 | .dash-grid .panel:last-child | Which detection rules fired, and how often
:::

The time window is the mission's window in Story, or the last 60 minutes in Free Roam. Click any log source bar to open [Search](#soc-search) with `index=` that source. **Open Incident Review** takes you to the alert queue.

## Incident Review {#soc-incidents}

**SIEM ▸ Incident Review** is the alert queue: the list on the left, the selected alert's details on the right.

::: figure soc-incidents
shot: soc-incidents
caption: Incident Review with an alert selected.
1 | #ir-st | Show open, all, or triaged alerts
2 | #ir-sev | Filter by severity
3 | #ir-q | Filter by any text: ID, host, IP, user
4 | #ir-table tr.sel | The selected alert
5 | .ad .kv | The rule, its logic, time, host, user and ATT&CK technique
6 | .ad-actions | Drilldown, Playbook and Ask the mentor
7 | .ents | Entities - search or look up each one
:::

**The list** shows each alert's time, ID, severity ("urgency"), title, the host/user/source involved and its status. Triaged alerts are greyed and tagged "triaged". In a Challenge an SLA column shows each alert's clock.

**The details panel** shows:

| Part | What it's for |
|---|---|
| Detection rule, What it detects, Rule logic | What fired, and exactly what it looks for. |
| Time | First event → last event, UTC. |
| Host / User / Source / Destination | The [[entities]] involved. |
| MITRE ATT&CK | The technique the rule maps to. See [Intel & Hunting ▸ ATT&CK](#soc-th-attack). |
| 🔎 Drilldown search | Opens Search with a search that shows the raw events behind this alert. |
| 📒 Playbook | Opens the [playbook](#soc-playbooks) for this kind of alert. |
| 🧑‍🏫 Ask the mentor | Opens the mentor with a starter question about this alert. |
| Entities - click to pivot | Every IP, host, user and file in the alert. 🔎 searches all logs for it; 🛰️ looks it up in [Threat Intel](#soc-intel). |
| Related alerts | Other alerts that share an entity - often the same attack. Click an ID to jump to it. |
| Status & owner | Workflow fields: new, in progress, pending, resolved, closed; and **Assign to me**. These don't affect your score. |
| Comments | Notes on the alert, timestamped. |

### Triage {#soc-triage}

Click **⚖️ Triage this alert** when you've finished investigating.

::: figure soc-triage-form
shot: soc-triage
caption: The triage form, filled in.
1 | .tri .opt:first-of-type | Disposition - what is it?
2 | .tri .row | Severity
3 | #tri-note | Your analyst note
4 | #tri-s | Submit
:::

Choose a disposition and a severity, write your note, and click **Submit triage**. The alert is graded at once:

| Part | Points | How to get them |
|---|---|---|
| Disposition | 60 | The right one. A near miss (escalate vs. handled, or benign vs. false positive) gets 25. |
| Severity | 25 | The right level. One level off gets 12. |
| Note | 15 | At least a couple of sentences that name the key host, IP or user. A short note gets 7. |

::: figure soc-graded
shot: soc-graded
caption: A graded triage.
1 | .grade .g-h | Correct or not, and the score out of 100
2 | .grade .kv | Points for each part, with a tip
3 | .grade p:last-of-type | The clue that proves the answer
:::

The grade also shows **What really happened** and **The clue that proves it**. Read them even when you're right - the clue is the thing to look for next time.

## Search {#soc-search}

**SIEM ▸ Search** is where investigations happen. It uses a simplified version of [[SPL]], the language of Splunk.

::: figure soc-search
shot: soc-search
caption: An event search with one event opened.
1 | #sr-q | The search box - Enter runs it, Shift+Enter adds a line
2 | #sr-time | Time range
3 | .sr-tl | Timeline - click a bar to zoom in to that slice of time
4 | .sr-fields | Fields found in the results - click one for its top values
5 | .ev-fields | An opened event: every field, with + add and − exclude
6 | #sr-note | Send the search and result to your notes
:::

### Reading results {#soc-search-results}

A search returns either **events** or a **table**.

**Events** are shown newest first, up to 300. Each event shows its time, its raw text, and its index, sourcetype and host. Click an event to open its fields; **+ add** adds `field=value` to your search and **− exclude** adds `NOT field=value`. Above the events, the **timeline** shows how many events fell in each slice of time - spikes and regular patterns jump out here. Click a bar to zoom in.

The **Fields** list on the left shows every field in the results and how many different values it has. Click a field to see its top values with counts. From there, **+ Add** or **− Exclude** a value, or click **📊 Count all values** to run `| stats count by` that field.

::: figure soc-search-field
shot: soc-search-field
caption: The top values of one field.
1 | .modal .tbl | Top values, counts and percentages
2 | #fp-stats | Count every value with stats
:::

A **table** appears when your search uses a command like `stats` or `table`. Click any value (except counts) for a menu: **New search for this value**, **Threat intel**, or **Copy**.

::: figure soc-search-stats
shot: soc-search-stats
caption: A stats search turns thousands of events into a short table.
1 | #sr-q | The search: failures, counted by source IP and user
2 | .sr-table | One row per source IP and user
:::

The bar above the results shows how many events or rows matched, the exact time range searched, and how long it took. **Copy query** copies your search. **History** (under the box) lists your last 40 searches.

### The search language {#soc-spl}

A search has two parts: the **filter** before the first `|`, and **commands** after it, each separated by `|`.

**The filter** chooses which events you get:

| You type | Finds |
|---|---|
| `index=linux` | Events from one log source. `index=*` searches them all. |
| `action=failure` | Events where a field has that value. |
| `"203.0.113.7"` | Events with that text anywhere. |
| `user=a*` | `*` matches anything. |
| `a b` or `a AND b` | Both. |
| `a OR b` | Either. |
| `NOT a` | Not that. |
| `bytes_out>1000000` | Comparisons: `= != < > <= >=` |
| `earliest=-4h` | Only from 4 hours ago onward. `latest=` sets the end. |

**Commands** shape the results:

| Command | What it does | Example |
|---|---|---|
| `stats` | Count and summarise, optionally by fields | `stats count by src_ip` |
| `sort` | Order rows; `-` for largest first | `sort -count` |
| `table` | Show only these fields as columns | `table _time user src_ip` |
| `fields` | Keep (or with `-`, drop) fields | `fields user src_ip` |
| `dedup` | One row per value | `dedup user` |
| `rename` | Rename a field | `rename src_ip as attacker` |
| `top` / `rare` | Most / least common values | `top dest_port` |
| `head` / `tail` | First / last N rows | `head 10` |
| `where` | Filter with an expression | `where count > 20` |
| `eval` | Make a new field | `eval mb = bytes_out / 1048576` |
| `rex` | Pull a field out of raw text | `rex "user=(?<who>\w+)"` |
| `timechart` | Count over time | `timechart span=5m count` |
| `bin` / `bucket` | Group times into slices | `bin _time span=1h` |
| `reverse` | Flip the order | `reverse` |
| `search` | Filter again after other commands | `search count>5` |

`stats` understands `count`, `dc` (distinct count), `sum`, `avg`, `min`, `max`, `median`, `range`, `values`, `list`, `earliest`, `latest`, `first` and `last`, each optionally followed by `as name`.

> [!tip] Not sure what to type? With an empty result area, Search shows five example searches you can click. [Learn ▸ SIEM & search course](#soc-learn) teaches every command with exercises, and [Learn ▸ Severity & procedures ▸ SPL cheat sheet](#soc-learn) is a one-page summary.

### The log sources {#soc-indexes}

| Index | What's in it |
|---|---|
| `linux` | Linux auth and system logs: SSH logins, sudo, cron |
| `wineventlog` | Windows Event Log: logons (4624/4625), account changes, services, log clearing |
| `edr` | Endpoint detection: process starts with command lines, parent processes, file writes |
| `dns` | DNS questions and answers |
| `proxy` | Outbound web traffic through the proxy: URLs, bytes sent and received |
| `firewall` | Allowed and blocked connections at FW01 |
| `web` | The customer shipping portal's web server logs |
| `signin` | Cloud / Microsoft 365 sign-ins, with location and MFA result |
| `vpn` | VPN connections |
| `email` | Mail gateway: senders, recipients, attachments, verdicts |

[Learn ▸ Log sources](#soc-learn) describes each one's fields and shows a live sample.

## Investigations {#soc-cases}

**SIEM ▸ Investigations** groups related alerts into a **case** with a timeline and notes - the way one attack that set off several alerts is handled as one investigation.

::: figure soc-cases
shot: soc-cases
caption: A case with linked alerts and a timeline.
1 | #cs-new | Start a new case
2 | .cs-it.on | The open case
3 | #cs-link | Choose which alerts belong to it
4 | .tl-list | The timeline, in time order
5 | #cs-time | Optional time for a new entry (UTC)
6 | #cs-notes | Case notes
:::

1. Click **+ New case**, give it a title, tick the alerts that belong to it, and click **Create case**.
2. Add timeline entries: type what happened, and optionally the time as `YYYY-MM-DD HH:MM` (UTC). Leave the time blank to use the current simulated time. Entries are kept in time order.
3. Use **Case notes** for scope, open questions and anything else; click **Save notes**.
4. **Link alerts…** changes which alerts are in the case at any time.

In missions that need a report, a **📝 Write the incident report** button appears here too.

> [!tip] A good timeline starts with the first malicious event, then the detection, then each action taken. A case objective needs the right alerts linked and at least three timeline entries.

## Threat Intel {#soc-intel}

**SIEM ▸ Threat Intel** looks up an IP address, domain or file hash in Leo Park's threat-intel feed and the asset inventory.

::: figure soc-intel
shot: soc-intel
caption: An IP looked up in the threat-intel feed.
1 | #ti-q | The indicator to look up
2 | .intel .verdict | The verdict
3 | .intel .kv | Source, first seen, and how many events in this session mention it
4 | #ti-s | Search the logs for it
:::

The verdict is one of:

| Verdict | Means |
|---|---|
| MALICIOUS | Known attacker infrastructure or malware. |
| SUSPICIOUS | Seen in bad activity before, but not proven. |
| CLEAN | A well-known, legitimate service. |
| INTERNAL | One of Kestrel's own addresses (the result names the host), or a private address that isn't on the internet. |
| UNKNOWN | Nothing on record. |
 The result also says how many events in the current mission or shift mention it, and **🔎 Search for it** searches every log source.

> [!warn] Unknown is not the same as safe. Most attacker infrastructure is brand new and in nobody's feed yet. Judge by what the logs show.

You can also reach Threat Intel from the 🛰️ button next to any entity in an alert, or from any value in a search table.

## Change Calendar {#soc-calendar}

**SIEM ▸ Change Calendar** lists approved, planned work for the period: changes, deployments, vulnerability scans, staff travel and HR notices, with when, who and what.

::: figure soc-calendar
shot: soc-calendar
caption: The Change Calendar for a mission.
1 | .soc-page .tbl | When, who and what
:::

Check it on every alert. A lot of frightening-looking activity - a scanner sweeping the network at night, an admin creating accounts, a login from another country - is on the calendar, which makes it a **benign true positive**. Story chapter 2 is built around this.

## Assets & Identities {#soc-assets}

**Reference ▸ Assets & Identities** tells you who and what everything is. It works with or without a mission running.

::: figure soc-assets
shot: soc-assets
caption: The asset and identity lists.
1 | #as-q | Filter both tables
2 | #as-a | Assets: name, IP, role, zone, criticality, owner, OS
3 | #as-i | Identities: account, name, department, title, workstation, flags
:::

**Criticality** tells you how bad a compromise would be: the domain controller and the customer database matter far more than one workstation. **Flags** on identities mark admins, VIPs, service accounts and staff who travel - each changes how you read an alert. A service account logging in interactively, or a non-admin running admin tools, is a red flag.

## Detections {#soc-detections}

**Reference ▸ Detections** lists every detection rule: its name, default severity, ATT&CK technique, a plain description, and its logic written as a search.

::: figure soc-detections
shot: soc-detections
caption: The detection rules.
1 | .rule >> nth=0 >> b | Rule name
2 | .rule >> nth=0 >> .sev | Default severity
3 | .rule >> nth=0 >> pre | The rule's logic
:::

Read a rule's logic before you triage its alert. A rule that counts failed logins says nothing about whether one succeeded - that's your job to check. Chapter 8's "Tuning" mission is about rules that fire too often.

## Decoder {#soc-decoder}

**Reference ▸ Decoder** decodes the tricks attackers use to hide commands and links. Real SOCs use CyberChef for this.

::: figure soc-decoder
shot: soc-decoder
caption: An encoded PowerShell command, decoded.
1 | #dc-in | Paste the encoded text - a whole command line is fine
2 | [data-k=ps] | Decode PowerShell -EncodedCommand
3 | #dc-out | The result
:::

| Button | What it does |
|---|---|
| PowerShell -EncodedCommand | Decodes `powershell -enc …`. You can paste the whole command line. |
| Base64 → text | Decodes plain [[Base64]]. |
| URL decode | Turns `%27` back into `'`, `%20` into a space, and so on. |
| Hex → text | Decodes hexadecimal. |
| Defang (safe to share) | Turns `http://evil.top` into `hxxp://evil[.]top` so nobody clicks it by accident. |
| Refang | Reverses defanging. |
| Text → Base64 | Encodes text. |

> [!note] PowerShell's `-EncodedCommand` is Base64 of UTF-16LE text. That's why decoding it as plain Base64 shows dots between the letters - use the PowerShell button instead.

## Playbooks {#soc-playbooks}

**Reference ▸ Playbooks** holds 21 playbooks: what to do for each kind of alert, from "Any alert - the first 10 minutes" to ransomware, phishing, data exfiltration and evidence handling.

::: figure soc-playbooks
shot: soc-playbooks
caption: A playbook with its runbooks showing.
1 | #pb-f | Filter the list
2 | .pb-rbtoggle | Show the step-by-step runbooks
3 | .pb-head h1 | The playbook
:::

Each playbook has:

| Part | What it tells you |
|---|---|
| Trigger | When this playbook starts. |
| Scope | What it covers. |
| Who does what | Tier 1, Tier 2, IR, IT and management roles. |
| The flow | The phases in order, with decision points. |
| Signs it's REAL / Common benign or false positives | What separates the two. |
| Phases | Each phase's goal and steps. |
| Your report must include | What to write when you're done. |

Tick **📘 Show runbooks** to add the detailed, step-by-step runbook under each phase. Runbook steps have checkboxes so you can tick them off as you work, and searches in them have a **▶ Run in Search** button.

You can open the right playbook straight from an alert with **📒 Playbook**.

## Learn {#soc-learn}

**Reference ▸ Learn** is the SOC's classroom. Pick a tab on the left, then an item.

::: figure soc-learn
shot: soc-learn
caption: The SIEM & search course.
1 | .lrn-tabs | The five tabs
2 | #lrn-list | Lessons or articles in the chosen tab
3 | #lrn-main | The lesson
:::

| Tab | What's in it |
|---|---|
| 🔎 SIEM & search course | Nine lessons from "What a SIEM is" to `rex`, each with exercises you run against practice data. |
| 📚 SOC fundamentals | 20 articles in four groups - Reading logs, Core concepts, Networking cheat sheet, The job. Topics include attempt vs. success, Windows Event IDs, true and false positives, the Pyramid of Pain, defanging and TLP, ATT&CK and the Kill Chain, evidence handling, escalation and common new-analyst mistakes. |
| 🗄️ Log sources | One page per index: what it records, its fields, and a live sample. |
| 🧭 Mission guides | The full step-by-step walkthrough of every story mission, with the searches. Reading guides costs nothing. |
| 🚦 Severity & procedures | The severity and SLA matrix (P1 = critical down to P4 = low), plus procedures: escalation, the incident report template, the SPL cheat sheet, the shift handoff, and how to decide true vs. false positive. |

## Packet Lab {#soc-pk}

**Add-ons ▸ Packet Lab** teaches you to read network traffic the way an analyst does, in a Wireshark-style analyzer with the same display filters and tools - and it can hand any capture to the real [[Wireshark]] on your PC.

Packet Lab has five tabs across the top. It keeps its own XP, missions and records, separate from the rest of the SOC.

### Packet Lab home {#soc-pk-home}

::: figure pk-home
shot: pk-home
caption: Packet Lab's home tab.
1 | .pk-tabs | The five tabs
2 | #pk-realstart | Start story missions in Real tool mode
3 | .pk-side .sh-card:first-child | Free Roam
4 | .pk-side .tiers | Challenge tiers
5 | #pk-file | Open your own capture file
:::

| Card | What it does |
|---|---|
| 📖 Story | 28 missions in eight chapters, from the three panes of Wireshark to capturing live traffic. Every mission has a lesson and a step-by-step guide. |
| 🌐 Free Roam | **Open a capture** gives you a random capture with questions - scans, brute force, beacons, exfiltration, layer-2 attacks. It adapts to you; no timer. |
| ⏱ Challenge | Five timed tiers, several captures each, two tries per answer. A B or better unlocks the next tier. |
| 📂 Open your own capture | Load any `.pcap` or `.pcapng` - your own, a TryHackMe download, a Wireshark sample - into the analyzer, with no questions. |
| 🦈 Real tools | Shows whether Wireshark was found. |

The story chapters:

| Chapter | Title |
|---|---|
| 1 | Your first capture |
| 2 | Reading protocols |
| 3 | Reconnaissance |
| 4 | Credentials in the clear |
| 5 | Encrypted but not invisible |
| 6 | Malware and phishing |
| 7 | Layer 2 and network attacks (ARP spoofing, rogue DHCP, LLMNR poisoning, SYN floods) |
| 8 | Exfiltration, web attacks and the real tool |

The Challenge tiers:

| Tier | Name | Captures | Minutes | Hints |
|---|---|---|---|---|
| 1 | Analyst I | 2 | 14 | Yes |
| 2 | Analyst II | 2 | 16 | Yes |
| 3 | Investigator | 3 | 22 | Yes |
| 4 | Hunter | 3 | 22 | No |
| 5 | Packet Ninja | 4 | 28 | No |

### The analyzer {#soc-pk-work}

The **📡 Analyzer** tab opens when a mission, Free Roam capture, Challenge or file is open. The capture is on the left; the questions are on the right.

::: figure pk-analyzer
shot: pk-analyzer
caption: The analyzer during a story mission.
1 | #ws-f | Display filter - green when valid, red with the error when not
2 | #ws-list | Packet list
3 | #ws-detail | Packet details: every layer and field
4 | #ws-hex | The raw bytes
5 | .ws-tool | Statistics, Export Objects, Follow stream, Decode As, time format
6 | #pk-qs .q-brief | The brief, lesson and guide; skills and questions below
7 | #pk-ws | Open this capture in the real Wireshark
:::

It works like Wireshark:

| Part | What it does |
|---|---|
| Display filter | Type a [[display filter]] such as `http.request`, `ip.addr == 10.20.1.105` or `tcp.flags.syn == 1 && tcp.flags.ack == 0` and press Enter. The box turns green when the filter is valid and red (with the reason) when it isn't. Suggestions appear as you type. |
| Packet list | Number, time, source, destination, protocol, length and info. Click a packet to select it. |
| Packet details | The selected packet's layers - frame, Ethernet, IP, TCP/UDP, application - with every field. |
| Bytes | The raw bytes in hex and text. |
| 📊 Statistics | Protocol Hierarchy, Conversations, Endpoints and an I/O Graph. |
| 📦 Export Objects | Pull files out of HTTP, IMF (e-mail) or FTP-DATA traffic, with their hashes and a preview. |
| 🔀 Follow stream | The whole TCP or UDP conversation of the selected packet, as text. |
| 🔧 Decode As… | Tell the analyzer that traffic on an odd port is really another protocol. |
| Time format | Seconds since the first packet, since the previous displayed packet, or UTC time of day. |
| 💾 .pcap | Save the capture as a file and show it in File Explorer. |

**The questions panel** shows the mission brief, links to the **📘 Lesson** and **🧭 Step-by-step guide**, any **Skills** (🔍 filter skills complete when you apply the right filter; 🛠️ tool skills when you use the right tool), and the **Questions**. Answer each and press Enter. Wrong answers can bring a nudge; hints cost a few points. **🏁 Finish mission** (or **Finish run** / **Done - score it**) scores it.

If a session has several captures, buttons at the top switch between them, each showing how many of its questions you've done.

### Real tool mode {#soc-pk-real}

Tick **Real tool mode** when you start (or in the analyzer's top bar) to investigate in the real Wireshark and answer in the game. The capture area is replaced by:

- **Open in Wireshark** - writes the capture as a `.pcap` and opens it in Wireshark.
- **Show the .pcap in File Explorer**.
- **Use the in-game analyzer instead** - switch back at any time.
- A cheat sheet of where each tool is in Wireshark's menus.
- **Check a filter before you use it** - type a filter and press Enter to check it, with the same syntax as Wireshark. Filter skills count when you test the right filter here.

### Live Wire {#soc-pk-live}

Story mission 8-5 captures **real packets on your PC**. The game runs a small pretend "legacy portal" on 127.0.0.1 (loopback only - nothing leaves your computer) and talks to it: logins, a download, beacons and DNS questions.

- **Option A - capture it yourself.** Open Wireshark, choose **Adapter for loopback traffic capture**, type the capture filter the page shows, start capturing, click **Send traffic now**, wait for "Done" (about 15 seconds), stop, and answer the questions. You can load your saved file back into the game.
- **Option B - capture for me.** The game runs dumpcap (Wireshark's capture engine) for about 25 seconds, sends the traffic, then loads the capture. This needs `dumpcap.exe` next to `Wireshark.exe`.

Live capture needs Npcap, which installs with Wireshark.

### Packet Lab learn {#soc-pk-learn}

The **🎓 Learn** tab has 21 lessons (The Wireshark window, Display filters, TCP, DNS, HTTP, the Statistics menu, scans, clear-text protocols, beacons, carving files, layer-2 attacks, exfiltration, using the real Wireshark, capturing live traffic and more), a **filter field reference** listing every field the analyzer knows (click a name to copy it), **Ports to know**, and **All mission guides** with the filters to use. Answers in the guides stay hidden until you open them.

### Packet drills {#soc-pk-drills}

The **🔥 Drills** tab has five short, untimed drills:

| Drill | What you practise |
|---|---|
| Write the filter | Write display filters against a real capture. Graded by the packets your filter shows. |
| Spot the right filter | Pick the filter that really works - the others are classic mistakes. |
| TCP flags | Read `tcp.flags` values as Wireshark shows them. |
| Ports | Match well-known ports and services. |
| Magic bytes | Identify a file type from its first bytes. |

### Real tools settings {#soc-pk-tools}

The **🦈 Real tools** tab sets where `Wireshark.exe` is installed (and shows whether `dumpcap` was found next to it for live capture), and where Autopsy is, for the [Digital Forensics](#gs-modes) mode. **Use the defaults (apps folder)** points both at the game's own `apps` folder. See also [Real tools](#gs-realtools).

## Intel & Hunting {#soc-th}

**Add-ons ▸ Intel & Hunting** turns intelligence into action: map attacks to MITRE ATT&CK, pivot from one indicator to the attacker's whole infrastructure, hunt for what your alerts missed, and write the detections - and YARA rules - that catch it next time. It has five tabs and its own XP.

### Intel & Hunting home {#soc-th-home}

::: figure th-home
shot: th-home
caption: Intel & Hunting's home tab.
1 | .th-tabs | The five tabs
2 | .th-grid .th-card:first-child | Story chapters with Leo Park
3 | #th-free | Free Roam
4 | .th-side .tiers | Challenge tiers
5 | .th-side .th-card:last-child | Your record
:::

The story has 21 missions in seven chapters:

| Chapter | Title | Missions |
|---|---|---|
| 1 | Intel foundations | What intelligence is; the Kill Chain, Diamond Model and Pyramid of Pain (why an attacker's TTPs matter more than their IPs); threat actors and sharing |
| 2 | MITRE ATT&CK | Tactics, techniques, mapping a whole intrusion |
| 3 | Pivoting on indicators | From one hash to the attacker's infrastructure |
| 4 | Threat hunting | Six hunts, each starting from a hypothesis: Office spawning PowerShell, beaconing, DNS tunnelling, Kerberoasting, lateral movement, big uploads |
| 5 | Detection engineering | Tune and write four detection rules |
| 6 | YARA | Write YARA rules, then make them catch variants |
| 7 | Capstone | Intel to hunt to detection, end to end |

**Free Roam** gives a random task each time - a pivoting case, a hunt, a detection to tune or a YARA rule - plus a short ATT&CK check. **Challenge** has four timed tiers, two tries per question and three per rule; a B unlocks the next:

| Tier | Name | Parts | Minutes | Hints |
|---|---|---|---|---|
| 1 | Intel Analyst | Questions, pivoting | 12 | Yes |
| 2 | ATT&CK Mapper | Questions, a hunt | 16 | Yes |
| 3 | Hunter | Pivoting, a hunt, a detection | 22 | Yes |
| 4 | Detection Engineer | A hunt, a detection, a YARA rule | 24 | No |

### The workbench {#soc-th-work}

The **🧭 Workbench** tab opens when a mission, task or challenge is running. A session is made of one or more **parts**, shown as steps across the top; the tool on the left changes with the part, and the questions are always on the right.

::: figure th-work
shot: th-work
caption: The workbench during a story mission.
1 | .th-body .th-tool | The tool for this part
2 | .th-body .th-qs | Questions
:::

| Part | Tool |
|---|---|
| 📝 Questions | Multiple-choice questions. The ATT&CK and Learn tabs stay open to you, and your answers are kept while you look. |
| 🔗 Pivoting | Look up a hash, domain, IP, e-mail, certificate, malware family or actor. Results come back as a sandbox report, WHOIS, reverse WHOIS, passive DNS, reverse passive DNS, IP info and TLS certificates. **Every value is clickable** - click to pivot. The **pivot trail** shows the path you've taken. "No records" is normal: not every indicator leads anywhere. |
| 🎯 Hunt | Search raw logs (no alerts fired) over the last 4 hours with the same search language as [Search](#soc-spl). Use `stats count by` to stack values and spot the rare ones. **Need a starting point?** shows a first search. |
| 📐 Detection | The same search box, plus **📐 Submit as rule**: your search becomes a detection rule and is graded on what it catches and what it wrongly catches. |
| 🧬 YARA | Open the samples (marked "family" or "clean") to see their strings and bytes, write a [[YARA]] rule, **🧪 Test against samples** to see which match, then **Submit rule**. A good rule matches every family sample and no clean one. |

**Finish mission** (or **Finish**) scores the session; **Leave** abandons it.

### ATT&CK tab {#soc-th-attack}

**🗺️ ATT&CK** shows a training subset of the MITRE ATT&CK Enterprise matrix. Columns are tactics (the attacker's goal); the cells under them are techniques (how). The IDs are real, so you can look them up on attack.mitre.org. Type in the filter box (for example `T1059`, `powershell` or `kerberos`) to narrow it down, and click a technique for a plain-English description. Sub-techniques have a dot: T1059.001 is PowerShell, under T1059 Command and Scripting Interpreter.

### Intel & Hunting learn {#soc-th-learn}

**🎓 Learn** has nine lessons: threat intelligence basics; the Kill Chain, Diamond Model and Pyramid of Pain; threat actors and sharing standards; MITRE ATT&CK; pivoting; threat hunting; detection engineering; YARA rules; and intel → hunt → detection.

### Intel & Hunting drills {#soc-th-drills}

**🔥 Drills** are quick-fire multiple choice, no session needed: **Technique → tactic**, **Observation → technique**, **Intel concepts** (TLP, models, actors, sharing standards) and **Pyramid of Pain**.

## Incident Drills {#soc-drills}

**Challenge ▸ Incident Drills** puts you in charge of containing a live attack on the Kestrel network. Every action takes simulated time, and the attacker keeps moving while you work. Nothing else in the game is affected.

### Starting a drill {#soc-drills-start}

::: figure soc-drills
shot: soc-drills
caption: Choosing a drill.
1 | .ir-start .cards >> nth=0 | Pick a scenario
2 | .ir-start .cards >> nth=1 | Pick a level
3 | #ir-go | Start the drill
:::

**Scenarios:**

| Scenario | What happens |
|---|---|
| Phishing to ransomware | Beginner-friendly: one infected workstation calling its C2 server, then it spreads. |
| Web shell on the shipping portal | Containment vs. business impact: the infected server is customer-facing. |

**Levels:**

| Level | Clock | Pause | Coaching |
|---|---|---|---|
| 🎓 Training | Turn-based: time only moves when you act or press Wait. | Not needed | Sam coaches every step. **Start here.** |
| ⏱ Standard | 1 simulated minute every 30 seconds | Yes | Optional |
| 🔥 Hard | 1 simulated minute every 10 seconds | No | None |

### The drill screen {#soc-drills-live}

::: figure soc-drill-live
shot: soc-drill-live
caption: A training drill after investigating the first host.
1 | .ir-top | Clock, level, and whether the attacker is contained
2 | .ir-svg | Network map - click a host to select it
3 | #ir-feed | What's happening, minute by minute
4 | .ir-coach | Sam's suggestions (Training and Standard)
5 | .ir-right .panel:nth-of-type(2) | The selected host and its actions
:::

**The map** shows every host and its state: unknown, alert, compromised, clean, or encrypted. 🚨 marks hosts with an alert; 🧾 marks hosts you've collected evidence from. Hover a host to see what the business loses if it goes offline.

**Actions** (each costs simulated time):

| Action | Time | What it does |
|---|---|---|
| Investigate host | 1 min | Shows its processes, connections, scheduled tasks, files and logons - and reveals indicators you can block. |
| Isolate / Release | 1 min | Cuts the host off the network with EDR, or reconnects it. |
| Collect evidence | 3 min | Memory and disk image. Do this before you wipe anything. |
| Kill malicious process | 30 s | Stops the running malware. |
| Remove persistence | 2 min | Deletes the scheduled task, service or web shell. |
| Reimage host | 5 min | Wipes and rebuilds it. |
| Restore host from backup | 4 min | Brings it back from backup. |
| Block an indicator | 1 min | Blocks an IP, domain or hash at the firewall and DNS. |
| Reset password + revoke sessions | 1 min | For stolen accounts. |
| Disable account | 1 min | Stops an account being used at all. |
| Notify IR | 30 s | Declares the incident to Sam. |
| Brief management | 30 s | Tells Maya and the CISO about business impact. |
| Wait 1 minute | 1 min | Watch what happens. |

When you think it's over, click **✅ Close the incident**. **Abandon** ends it without a score.

**How it's scored** (out of 100):

| Part | Points | What earns them |
|---|---|---|
| Damage prevented | 35 | Stopping the attacker before data is stolen or hosts are encrypted. |
| Containment speed | 20 | Contained within 8 minutes for full marks. |
| Eradication | 20 | No host still infected, no stolen password left unchanged, no web shell left behind. |
| Process & communication | 15 | Declaring the incident early, collecting evidence before reimaging, briefing management when servers go down. |
| Business disruption | 10 | Not taking down systems that weren't compromised. |

The debrief shows what the attacker did and what you did, side by side, minute by minute. Finished drills give half their score as XP and appear under **Past drills**.

> [!tip] The order matters: **identify** (investigate), **contain** (isolate, block, reset), **collect evidence**, **eradicate** (remove persistence or reimage), **recover** (restore, then release). Declare the incident early and keep management informed.

## SOC progress and saves {#soc-progress}

Everything in this mode is saved in `save\soc\progress.json`: your XP, finished missions and stars, Free Roam level and record, Challenge unlocks and best grades, drill history, and Packet Lab and Intel & Hunting progress. A mission, shift or challenge in progress is saved too, so you can close the game and continue later. Your last 40 searches are remembered by the game window.

The [Stats](#gs-stats) screen shows the SOC's totals: alerts triaged and how many were right, missions finished, searches run, cases built, reports written, the Challenge tier you've reached and the number of drills, plus the add-ons' own figures.
