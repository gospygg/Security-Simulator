# Campaign {#campaign}

The campaign is one long story that runs through every kind of work in Security Simulator. A threat group called **BRACKISH TIDE** is working its way along the Gulf Coast's freight companies, and Kestrel Logistics is next. You follow the attack from the first buzzing phone to the final report: on the service desk, in the SOC and, in later acts, in threat hunting, forensics, AppSec, vulnerability management and incident response.

The campaign is split into acts, and each act into **beats**. A beat is one piece of work at one desk: a phone call, an alert, a disk image. Beats unlock in order.

| Part | Setting | Status |
|---|---|---|
| Prologue: Slack Water | Monday 5 October: a dispatcher's phone won't stop buzzing | Ready (2 beats) |
| Act 1: Low Tide | Tuesday to Friday: the phishing wave, the vishing call, the loader and the VPN | Ready (8 beats, ending in Checkpoint 1) |
| Act 2: Undertow | Monday to Saturday: the hunt, the sweep, the clean-up, the portal and the eviction | Ready (9 beats, ending in Checkpoint 2) |
| Act 3: Riptide | Monday to Saturday: manifests for sale, an insider, an interview and a buyer with plans | Ready (9 beats, ending in Checkpoint 3) |
| Act 4: Storm Surge | Monday to Saturday: a hurricane, ransomware in its shadow, recovery and the board | Ready (9 beats, ending in Checkpoint 4) |
| Epilogue: Clear Water | The whole story written up, the board's last session and the final certification | Ready (3 beats) |

> [!note] **The campaign is a mode of its own.** Its beats happen on the campaign's own screens: its own service desk, its own SOC console and so on, with its own data and its own save file (`save\campaign`). It never opens, changes or saves anything that belongs to another mode. If you're halfway through a mission in SOC Analyst or an exercise in Incident Response, it's exactly where you left it, whatever you do in the campaign. The game's self-test checks this every time.

Your guide is **Nadia Brennan**, Kestrel's Security Operations Manager, who runs the BRACKISH TIDE task force. She's the campaign's [[AI mentor]].

## Campaign map {#campaign-home}

The campaign map is the campaign's home page.

::: figure campaign-home
shot: campaign-home
caption: The campaign map, with the prologue's first beat finished.
1 | .cp-hero-side | Your progress, and the button to carry on
2 | .cp-beat.st-done >> nth=0 | A finished beat, with your score
3 | .cp-beat.st-open >> nth=0 | The next beat to play
4 | .cp-beat.st-locked >> nth=0 | A locked beat
:::

| Beat button | Meaning |
|---|---|
| ▶ Play (highlighted) | The next beat. Click it to start. |
| ✔ and a score | Finished. Click it to replay it as practice. |
| 🔒 | Locked until you finish the beat before it |

- **Start the campaign** / **Next beat** / **Continue** opens whichever beat comes next, or the one you're in the middle of.
- **Case file** opens the [case file](#campaign-case). The number shows how much evidence you've pinned.
- **Restart the campaign…** wipes your campaign progress, choices and case file, so you can play the story again from the start. You type `RESET` to confirm. Nothing in any other mode is affected.

## Playing a beat {#campaign-beat}

Every beat starts with a briefing and ends with a debrief. In between is the beat's workspace: the desk you're working at for this part of the story.

### The briefing {#campaign-beat-brief}

The briefing sets the scene: where you are, the time, your role, who sent you the work, and the story so far. It lists the beat's **objectives**. Press **Begin** to start work, or **Back to the map** to leave it for later. The beat stays open either way.

### The workspace {#campaign-beat-desk}

- **The bar along the top** shows the act, the beat, the desk and the in-story time. **Hide objectives** / **Show objectives** toggles the objectives list on the right. **Show Nadia & notes** opens the side panel.
- **Objectives** (on the right) are what Nadia expects from you. They're not ticked off as you go: like the real job, nobody tells you when you've done enough. Your work is marked when you finish the beat.
- **📌 Pin** on a log line copies it into the case file. Pinning isn't marked, but later beats build on the case, and it's how you keep track of evidence.
- **Abandon beat** throws away everything you did in this beat. It's still there to play again from the start.
- Your work saves as you go. You can leave for another mode, or close the game, and pick up where you left off with **Continue** or **Current beat**.

> [!tip] Actions in the campaign are like the real thing: **one-shot**. Once you've revoked a session, disabled an account or submitted a ticket, it's done. Read before you click.

## Choices carry forward {#campaign-choices}

The first time you play a beat, what you do becomes part of the story. Later beats read it.

For example, what you do on the service desk in beat 1 decides how much access the attacker still has when the SOC picks up the case in beat 2. The logs in beat 2 show the results of your choices, good or bad. So does what you need to do there.

- **Beats whose choices change the story say so.** Their briefing has a **🌊 Choices in this beat change the story** box, and the bar at the top shows **🌊 CHANGES THE STORY** while you play. It doesn't say which choices - that's for you to judge.
- **The debrief tells you what changed.** After a story-changing beat, **🌊 This changed the story** lists each effect: ⚠ for something that will make later beats harder, ✔ for something that will help. The same lines are added to the [case file](#campaign-case)'s log.
- **Replays are practice.** Replaying a finished beat records your best score, but the story keeps the choices from your first run. Replays don't earn XP.
- **To change the story**, restart the act you're in (below), or restart the whole campaign from the map.

### Restarting an act {#campaign-restart-act}

**⚙️ Settings ▸ Progress** has a **Restart Act …** button in the campaign's row, named for the act it will restart. It takes the campaign back to the moment before that act's first beat:

- every beat in that act, and any after it, is unplayed again;
- your story choices, XP, stats, pinned evidence and log go back to how they were when the act began;
- earlier acts, and every other mode, are untouched.

The act it restarts is the one you're playing. Between acts - when you've finished one and haven't started the next - it's the act you just finished. You type `RESET` to confirm, and it can't be undone.

## Prologue: Slack Water {#campaign-prologue}

Monday, 5 October, at Kestrel's Houston headquarters. Two beats.

### Beat 1: Too Many Prompts {#campaign-beat-p1}

**Service desk, 07:20 CDT.** You're the analyst on Kestrel's service desk. Rosa Delgado from Dispatch calls: her phone has been buzzing with sign-in approvals since six this morning.

::: figure campaign-p1
shot: campaign-p1
caption: The service desk: the call, Rosa's account and the ticket.
1 | #hd-call | The call: what's been said, and what you can say
2 | .hd-tabs | Rosa's directory entry and account actions, her sign-in log, and the verification policy
3 | .hd-logw | The sign-in log
4 | #hd-tk | The ticket
:::

- **The call.** What you say is grouped into **Verify**, **Ask** and **Advise**. Click a line to say it, and Rosa answers. Each line can only be said once, and you only get to give her advice once.
- **👤 Directory.** Rosa's account: contact details on file, manager, MFA methods. The **Account actions** under it act on her account immediately. They're locked until you've verified who you're talking to.
- **🔐 Sign-in log.** Every sign-in to Rosa's account, from Entra ID. Filter by result or by any text. Times are in **UTC**: Houston is five hours behind in October (CDT, UTC-5), so 11:52 UTC is 06:52 in Houston.
- **📘 Policy.** Kestrel's identity verification policy, SD-04. Read it before you act.
- **🎫 Ticket.** Category, priority, where the ticket goes, the suspicious source address and your work notes. **Close the call and submit the ticket** ends the beat. You have to choose where the ticket goes first.

> [!tip] Know what you're looking at: [[MFA fatigue]] works by flooding someone with push prompts until they approve one to make them stop.

### Beat 2: Push and Shove {#campaign-beat-p2}

**SOC, 09:40 CDT.** The service desk's escalation (if you sent one) has landed in the SOC queue, next to an alert that fired at 06:52. Nadia wants the full picture before lunch.

::: figure campaign-p2
shot: campaign-p2
caption: The SOC console: a search across the campaign's logs.
1 | .sc-tabs | The alert, search, threat intel, response and report
2 | .sc-qbar | The search bar - SPL, as in Splunk
3 | .sc-e >> nth=0 | A log event, with its pin button
:::

| Tab | What it's for |
|---|---|
| 🚨 Alert | The alert, and what the service desk sent you: their ticket and the actions they say they took |
| 🔎 Search | A SIEM over the morning's logs. `index=azuread` has sign-ins and directory changes; `index=o365` has the mailbox and SharePoint audit log. The search covers the last 24 hours. |
| 🛰️ Threat intel | Look up an IP address, a domain or an e-mail address against Kestrel's threat intelligence feeds and the industry's [[ISAC]] |
| 🛡️ Response | Containment actions. Each one happens at once and can't be undone. |
| 📝 Report | Your findings, the classification and the case summary. **Submit the case report** ends the beat. |

The search uses the same [[SPL]] as SOC Analyst: field filters such as `user=rdelgado` or `result=Failure`, then a pipe into `stats`, `table`, `sort` and the rest. See [The search language](#soc-spl) for the full syntax.

> [!tip] The service desk's ticket says what they did. The logs show what actually happened. Check the logs.

Things worth knowing for this beat: what an [[inbox rule]] can do in the wrong hands, why a [[look-alike domain]] is a warning sign, and how [[Conditional Access]] and [[number matching]] protect sign-ins.

## Act 1: Low Tide {#campaign-act1}

Tuesday 6 to Friday 9 October. Friday's "missed delivery" e-mail went to more people than Rosa. Act 1 follows BRACKISH TIDE's first week inside Kestrel across eight beats and four kinds of desk, and ends with the first certification checkpoint.

| # | Beat | Desk | What it's about |
|---|---|---|---|
| 3 | Missed Delivery | SOC | Scoping the phishing wave and containing it |
| 4 | The Regional Manager | Service desk | A caller who says he's a senior manager |
| 5 | Heartbeat | [Packet analyser](#campaign-desk-packet) | The loader's traffic |
| 6 | Pattern Matching | [Script desk](#campaign-desk-script) | Automating indicator extraction in Python |
| 7 | Know Your Enemy | [Form](#campaign-desk-form) | Turning findings into threat intelligence |
| 8 | Emergency Change | [Form](#campaign-desk-form) | A KEV-listed hole in the VPN |
| 9 | Knock Knock | SOC | Two nights of VPN logs |
| 10 | Checkpoint 1: Security Operations | [Checkpoint](#campaign-checkpoints) | CySA+ domain 1 |

What you did in the prologue, and in each beat of this act, changes the beats after it.

### Beat 3: Missed Delivery {#campaign-beat-a1}

**SOC, Tuesday 08:15.** Jenny Nguyen reported the "missed delivery" e-mail. Work out who received it, who clicked, who typed their password into the fake page, and whether anyone opened the attachment. Then contain it.

The SOC console works as in [beat 2](#campaign-beat-p2), with three log sources: `index=email` (the mail gateway), `index=proxy` (the web proxy) and `index=edr` (endpoint detections). This beat searches the **last 7 days**, because the phishing went out the Friday before.

> [!tip] On a proxy log, a **GET** to a phishing page means someone looked at it. A **POST** to its login form means they typed something in.

Some response actions here are bigger than they need to be. Containment should match what actually happened.

### Beat 4: The Regional Manager {#campaign-beat-a2}

**Service desk, Tuesday 10:05.** A caller says he's Greg Hollis, a regional operations manager, stuck at a customer site with a board call in twenty minutes. He wants a password reset and MFA removed.

The service desk works as in [beat 1](#campaign-beat-p1). Your replies are grouped into **Verify**, **Ask** and **Respond**. Read the policy tab: it covers what to do when the pressure is on.

> [!tip] [[Vishing]] works on urgency and rank. The directory and the sign-in log can tell you things the caller can't fake.

### Beat 5: Heartbeat {#campaign-beat-a3}

**Packet analysis, Tuesday 13:30.** A capture from KST-FIN-022, the laptop that opened the ISO (a classic way around [[Mark-of-the-Web]]). Find the loader's [[C2]] domain and address, how often it checks in, what it sends (it's [[Base64]]), and whether any data left. Then write a display filter that shows its requests and nothing else.

What the capture covers depends on what you contained in beat 3. See [The packet analyser](#campaign-desk-packet) for how the desk works.

### Beat 6: Pattern Matching {#campaign-beat-a4}

**Automation, Tuesday 16:00.** Write a Python script that pulls every indicator out of a phishing e-mail's headers and a proxy log, in the exact format the task describes. Your script is marked on the two files you can see **and** on a hidden pair in the same format, so it has to work on input it hasn't seen. Two questions follow, on the [[Pyramid of Pain]] and on sharing indicators with [[STIX]] and [[TAXII]].

See [The script desk](#campaign-desk-script) for the editor and running your code.

### Beat 7: Know Your Enemy {#campaign-beat-a5}

**Threat intelligence, Wednesday 09:00.** Turn the week's findings into intelligence: map each behaviour to [[MITRE ATT&CK]], fill in the [[Diamond Model]], decide who can see the ISAC's [[TLP]]:AMBER bulletin, and choose how Kestrel shares its own indicators back. The ISAC bulletin and the case's findings are on the left.

### Beat 8: Emergency Change {#campaign-beat-a6}

**Vulnerability management, Wednesday 08:30.** CISA has added a hole in Kestrel's SSL VPN to its [[KEV]] list. Read the KEV entry, the vendor's advisory, Kestrel's inventory and its change policy, then write the change request:
- what's affected, and why it's urgent;
- what to do before the patch;
- the change type and window;
- who approves it (the [[ECAB]] for an emergency);
- the backout plan, and the checks afterwards.

How fast you move here decides what the SOC finds in beat 9.

### Beat 9: Knock Knock {#campaign-beat-a7}

**SOC, Thursday 09:00.** A [[password spraying]] alert against the VPN from early Wednesday that nobody has worked yet, plus yesterday's request to look back through the VPN's logs. The log sources are `index=vpn` (logins and sessions) and `index=sgweb` (the VPN's web portal), over the last 3 days.

> [!tip] Look at every field on a login event, not just the result. The VPN records which profile each account uses.

### Beat 10: Checkpoint 1: Security Operations {#campaign-beat-a8}

**Friday.** Twelve exam-style questions on CySA+ domain 1. You need 75% to unlock Act 2. See [Checkpoints](#campaign-checkpoints).

## Act 2: Undertow {#campaign-act2}

Monday 12 to Saturday 17 October. The loader is gone from the first laptop, but BRACKISH TIDE got further than that. Act 2 is about finding everything they left behind, throwing them out in one go, and proving it worked. It adds two new desks, the [tabbed workspace](#campaign-desk-tabs) and the [tabletop](#campaign-desk-tabletop), and ends with the second checkpoint.

| # | Beat | Desk | What it's about |
|---|---|---|---|
| 11 | Roasting | SOC | A hypothesis-driven threat hunt |
| 12 | Sweep | [Script desk](#campaign-desk-script) | Checking every host for persistence |
| 13 | Directory Cleanup | [Tabbed workspace](#campaign-desk-tabs) | Active Directory, after an attacker |
| 14 | Track and Trace | [Tabbed workspace](#campaign-desk-tabs) | Testing the customer portal's API |
| 15 | Legacy | [Form](#campaign-desk-form) | Prioritising a vulnerability scan |
| 16 | First Contact | [Tabbed workspace](#campaign-desk-tabs) | A forensic timeline of the first laptop |
| 17 | Watch or Evict | [Tabletop](#campaign-desk-tabletop) | Planning the eviction |
| 18 | All Clear? | SOC | Checking the eviction worked |
| 19 | Checkpoint 2: Vulnerability Management | [Checkpoint](#campaign-checkpoints) | CySA+ domain 2 |

What Act 1 left behind follows you in: a VPN account that was never cut off, a web shell nobody rebuilt, a manager's account in someone else's hands. Each one turns up somewhere in this act.

### Beat 11: Roasting {#campaign-beat-b1}

**SOC, Monday 12 October 09:00.** No alert this time. The ISAC says TideSync's operators [[Kerberoasting|Kerberoast]] service accounts, crack the weak ones and plant [[scheduled tasks]]. Nadia's hypothesis is that they did it here. Prove it or rule it out.

The log sources are `index=wineventlog` (Windows Security events) and `index=sysmon` (network connections), over the **last 10 days**. The alert panel lists the event codes you'll need.

> [!tip] Any domain user can ask for a ticket to any [[SPN]]. A service ticket's encryption type is in every 4769 event. Most of Kestrel's are AES. Look for the ones that aren't, and then for who asked for several at once.

Not every odd-looking ticket is an attack. Some old devices need old encryption.

### Beat 12: Sweep {#campaign-beat-b2}

**Automation, Monday 14:00.** The hunt only sees hosts that send their logs to the SIEM. EDR has exported every host's [[autoruns]] to a CSV file. Write a Python script that lists every host with BRACKISH TIDE's persistence on it, in the format the task describes. As in [beat 6](#campaign-beat-a4), it's marked on a hidden export too, so it has to cope with input it hasn't seen.

Two questions follow, including what a PowerShell one-liner does. You don't run PowerShell here - you read it, as the exam asks you to.

Which hosts your script finds decides which hosts get cleaned in beat 17.

### Beat 13: Directory Cleanup {#campaign-beat-b3}

**Identity, Tuesday 09:30.** The hunt found an account the attacker created and a service account they cracked. Clean up Active Directory:
- deal with the attacker's account without destroying evidence;
- find how a backup account was able to create users at all;
- make the roasted accounts uncrackable (long random passwords, AES only, or a [[gMSA]]);
- fix anything Act 1 left behind.

The **🗂️ Directory** tab lists the accounts, groups and OUs. Click one for its details and the actions you can take on it. The **📜 Audit log** shows who changed what. Read Kestrel's account policy in **📘 Reference** before you act. Some actions do more harm than good.

### Beat 14: Track and Trace {#campaign-beat-b4}

**AppSec, Tuesday 13:00.** A customer says someone phoned their consignees with details only Kestrel should have. Test the customer portal's API with a test account: log in, see what you can reach, and check whether you can reach what isn't yours. Then check the access log for signs that someone already did.

The **🧪 Request editor** sends raw HTTP requests to a simulated portal. Nothing leaves the game. See [The tabbed workspace](#campaign-desk-tabs).

### Beat 15: Legacy {#campaign-beat-b5}

**Vulnerability management, Wednesday 10:00.** The first full [[credentialed scan]] since the breach. Using the scan summary, a credentialed check's output and Kestrel's policy:
- pick the three findings to fix first;
- decide what to do about a finding that might not be real;
- write a [[risk exception]] for a device that can't be patched;
- choose what leadership should see each month.

> [!tip] [[CVSS]] tells you how bad a vulnerability could be. [[EPSS]], [[KEV]], exposure and the asset's importance tell you how likely it is to hurt you.

### Beat 16: First Contact {#campaign-beat-b6}

**Digital forensics, Wednesday 14:00.** Ironbark, Kestrel's incident response retainer, imaged the first infected laptop and built a [[super-timeline]] from it. Check the image can be trusted, then read the timeline to answer how the ISO arrived, what ran first, how the attacker stayed, how the service tickets were requested and whether any data was staged to leave.

The **🕒 Timeline** mixes the file system, the registry, event logs, [[prefetch]] and browser history. It's in UTC. Houston is five hours behind. Type in the filter box to narrow it down, and click a row to see all of it.

### Beat 17: Watch or Evict {#campaign-beat-b7}

**Incident response, Thursday 09:00.** The planning meeting for the [[eviction]]. Messages arrive one at a time from IT, Ironbark, Legal and Finance, and each needs a decision - including what to do about [[krbtgt]], the account whose key a [[golden ticket]] is forged with. Decisions are one-shot. When the last is made, write a short summary of the plan.

What comes up in the meeting depends on what's happened so far. See [The tabletop](#campaign-desk-tabletop).

### Beat 18: All Clear? {#campaign-beat-b8}

**SOC, Friday 16 October 09:00.** The eviction ran last night and finished at 23:40. Before Dana tells the board it's over, check everything since then: anything still calling home, any new [[C2]], the attacker's accounts, the VPN appliance. Fix what's left, and tell Dana whether she can say "all clear".

The log sources are `index=proxy`, `index=wineventlog`, `index=vpn` and `index=sgweb`, over the last 24 hours. The **run sheet** in the alert panel says what the eviction did.

> [!tip] Some activity after an eviction is the eviction itself. Check who did it and whether there's a change record.

What's left here depends on every choice you made in Acts 1 and 2. Anything you don't fix stays with BRACKISH TIDE.

### Beat 19: Checkpoint 2: Vulnerability Management {#campaign-beat-b9}

**Saturday.** Twelve exam-style questions on CySA+ domain 2. You need 75% to unlock Act 3. See [Checkpoints](#campaign-checkpoints).

## Act 3: Riptide {#campaign-act3}

Monday 19 to Saturday 24 October. BRACKISH TIDE is out, but Kestrel's manifests are still for sale. This time the data is leaving through someone with every right to see it. Act 3 is an insider case from the first tip-off to the after-action review, and it ends with the third checkpoint. It uses the desks you already know.

| # | Beat | Desk | What it's about |
|---|---|---|---|
| 20 | Leak | [Tabbed workspace](#campaign-desk-tabs) | Working out where leaked data came from |
| 21 | Who Exported? | SOC | Finding the insider - quietly |
| 22 | Need to Know | [Tabletop](#campaign-desk-tabletop) | Running an insider case properly |
| 23 | Off Hours | [Script desk](#campaign-desk-script) | Totalling USB copies in Python |
| 24 | Desk Drawer | [Tabbed workspace](#campaign-desk-tabs) | Forensics on the insider's PC |
| 25 | The Meeting | SOC | Removing every bit of access at once |
| 26 | After Action | [Form](#campaign-desk-form) | The after-action review |
| 27 | The Buyer | [Form](#campaign-desk-form) | Who was buying, and what they want next |
| 28 | Checkpoint 3: Incident Response | [Checkpoint](#campaign-checkpoints) | CySA+ domain 3 |

An [[insider threat]] case is different from an outside attack. The person may be innocent, the evidence has to stand up, and tipping them off can destroy it. How quietly you work in beats 21 and 22 decides what's left to find in beats 24 and 25.

### Beat 20: Leak {#campaign-beat-c1}

**Threat intelligence, Monday 19 October 09:00.** A customer has found Kestrel's manifests for sale in a paid channel. Compare the leaked sample with what each Kestrel system holds, check the dates against what you already know, and decide where the data most likely came from - and who needs to know.

> [!tip] The fields in a leak are a fingerprint. Find the one system that holds every field in the sample.

### Beat 21: Who Exported? {#campaign-beat-c2}

**SOC, Monday 13:00.** Twelve people can run the export the leak came from. Search `index=routemaster` (RouteMaster's audit log), `index=dlp` (endpoint [[DLP]]) and `index=proxy` over the last 7 days to find who is taking the data and how it leaves. Then preserve the evidence.

Some response actions here would warn the person before the evidence is safe. A [[legal hold]] and a forensic image don't.

### Beat 22: Need to Know {#campaign-beat-c3}

**Incident response, Tuesday 09:00.** The case meeting: the CISO, Legal, HR and the insider's own manager. Decide on what authority monitoring continues (the [[acceptable use policy]]), who is told, how the interview day runs, and whether law enforcement gets involved. See [The tabletop](#campaign-desk-tabletop).

### Beat 23: Off Hours {#campaign-beat-c4}

**Automation, Tuesday 14:00.** DLP logged every copy to a USB stick in Dispatch for a month. Write a Python script that totals what each person copied outside office hours and lists the big ones, in the format the task describes. As always, it's marked on a hidden log too, with times right on the edges.

Two questions follow: reading a Bash pipeline, and what "off hours" really means for people who work nights. That's what a [[UEBA]] baseline is for.

### Beat 24: Desk Drawer {#campaign-beat-c5}

**Digital forensics, Wednesday 09:00.** The timeline of the insider's PC. Decide which of two collections the case can rely on, prove the USB stick was used and since when (the [[USBSTOR]] key and [[LNK file]]s), check for [[anti-forensics]], and read what the buyer asked for besides manifests.

### Beat 25: The Meeting {#campaign-beat-c6}

**SOC, Thursday 09:50.** HR's interview starts at 10:00, and every bit of access goes when it does. Not everything goes through Active Directory: find anything he can use that [[SSO]] doesn't control, and anything he set up to keep running without him. The log sources are `index=routemaster`, `index=mail`, `index=mdm` (Intune), `index=vpn` and `index=o365`.

> [!tip] His phone is his own ([[BYOD]]). Kestrel can remove its own apps and data from it with a [[selective wipe]] - nothing more.

### Beat 26: After Action {#campaign-beat-c7}

**Incident management, Friday 10:00.** The after-action review: [[dwell time]] and time to contain, which phase of the NIST incident response lifecycle each piece of work belongs to, the root causes, the fixes and their owners, and who decides about notifying customers.

### Beat 27: The Buyer {#campaign-beat-c8}

**Threat intelligence, Friday 14:00.** Who was buying, and how sure can Kestrel be? Weigh the ISAC's reporting, Ironbark's blockchain analysis and what the buyer asked for, choose a confidence level, decide what to harden before it's needed, and decide what to share.

What you harden here matters in Act 4.

### Beat 28: Checkpoint 3: Incident Response {#campaign-beat-c9}

**Saturday.** Twelve exam-style questions on CySA+ domain 3, incident response and management. You need 75% to unlock Act 4. See [Checkpoints](#campaign-checkpoints).

## Act 4: Storm Surge {#campaign-act4}

Monday 2 to Monday 9 November. Hurricane Odette is heading for Galveston, and BRACKISH TIDE has been waiting for a night like this. Act 4 is ransomware during a natural disaster: preparing for the storm, the attack, the extortion, communication, recovery, reporting to the board, and the lessons. It ends with the fourth checkpoint.

| # | Beat | Desk | What it's about |
|---|---|---|---|
| 29 | Before the Storm | [Form](#campaign-desk-form) | Business continuity before a hurricane |
| 30 | Landfall | SOC | Ransomware, in the middle of the night |
| 31 | The Note | [Tabbed workspace](#campaign-desk-tabs) | The ransom demand - and the facts behind it |
| 32 | Who Hears What | [Form](#campaign-desk-form) | Communicating during an incident |
| 33 | Restore Points | [Script desk](#campaign-desk-script) | Choosing safe restore points in Python |
| 34 | Clean Room | [Form](#campaign-desk-form) | Rebuilding without restoring the attacker |
| 35 | Board Room | [Form](#campaign-desk-form) | Metrics and the board report |
| 36 | Calm After | [Tabletop](#campaign-desk-tabletop) | The lessons-learned meeting |
| 37 | Checkpoint 4: Reporting and Communication | [Checkpoint](#campaign-checkpoints) | CySA+ domain 4 |

This is where the whole campaign comes due. How the attackers get in depends on what was left after the October eviction (beat 18), on Greg Hollis's account, and on how you set up a contractor account in beat 29. Whether Kestrel's backups survive depends on beat 27, and how much data comes back depends on beats 27 and 29.

### Beat 29: Before the Storm {#campaign-beat-d1}

**Business continuity, Monday 2 November 09:00.** A Category 3 hurricane is expected on Wednesday night. Activate the right plans (the [[BCP]] and the [[DRP]]), read the business impact analysis ([[RTO]], [[RPO]] and maximum tolerable downtime), set up communications that survive the storm, and answer IT's two requests: an extra offline backup, and an account for a storm contractor.

### Beat 30: Landfall {#campaign-beat-d2}

**SOC, Thursday 5 November 01:30.** Ransomware started encrypting servers as the hurricane came ashore. Find how they got in, what's encrypted and since when, and what happened to the backups - then contain it. The log sources are `index=edr`, `index=backup` (the backup system's audit log), `index=vpn`, `index=sgweb` and `index=wineventlog`, over the last 24 hours.

> [!tip] Contain without destroying evidence. Isolating a host keeps its memory; powering it off doesn't.

### Beat 31: The Note {#campaign-beat-d3}

**Incident response, Thursday 09:00.** The ransom note and the post on the group's leak site. Check what they claim they took against the firewall's egress log, and lay out what the executives must decide and who decides it: the insurer, a sanctions check ([[OFAC]]), law enforcement, and whether Kestrel can recover without paying. This is [[double extortion]].

### Beat 32: Who Hears What {#campaign-beat-d4}

**Incident communication, Thursday 13:00.** Staff, customers, drivers, the media, regulators: each audience hears from a different messenger. Choose a channel the attackers can't read ([[out-of-band communication]]), the [[holding statement]], what must never be said, and how often updates go out.

### Beat 33: Restore Points {#campaign-beat-d5}

**Recovery automation, Thursday 16:00.** Write a Python script that picks each server's newest restore point taken before the attackers arrived, and lists the servers with none, in the format the task describes. It's marked on a hidden catalogue too. What's in the catalogue depends on earlier choices - an [[immutable backup]], a tape in Dallas, or neither.

### Beat 34: Clean Room {#campaign-beat-d6}

**Disaster recovery, Friday 08:00.** The order systems come back in, the checks each must pass before it's reconnected, and what to do about the stolen domain database. Restoring an image that still carries the attacker's foothold puts them straight back in.

### Beat 35: Board Room {#campaign-beat-d7}

**Reporting, Friday 16:00.** Work out the incident's numbers from the timeline (time to detect, time to contain, downtime), sort metrics into [[KPI]]s and [[KRI]]s, choose what goes in the board report, and write an executive summary for directors, not analysts.

### Beat 36: Calm After {#campaign-beat-d8}

**Lessons learned, Monday 9 November.** The post-incident review, with messages from the CFO, the insurer, a customer and IT. Keep it about causes, not culprits, and spend on the root causes first. See [The tabletop](#campaign-desk-tabletop).

### Beat 37: Checkpoint 4: Reporting and Communication {#campaign-beat-d9}

**Saturday.** Twelve exam-style questions on CySA+ domain 4. You need 75% to unlock the epilogue. See [Checkpoints](#campaign-checkpoints).

## Epilogue: Clear Water {#campaign-epilogue}

Monday 16 to Friday 20 November. The story is over; what's left is to tell it, to decide what Kestrel becomes, and to prove what you've learned.

| # | Beat | Desk | What it's about |
|---|---|---|---|
| 38 | The Whole Story | [Form](#campaign-desk-form) | The final report, internal and external |
| 39 | Clear Water | [Tabletop](#campaign-desk-tabletop) | The board's last session - and the ending |
| 40 | Final Certification | [Checkpoint](#campaign-checkpoints) | All four CySA+ domains, with labs |

### Beat 38: The Whole Story {#campaign-beat-e1}

**Reporting, Monday 16 November.** Write up the whole campaign as one report: map each stage of BRACKISH TIDE's attack to its [[MITRE ATT&CK]] tactic, decide what goes in the version customers and regulators read, and settle how the evidence is kept and the indicators shared.

### Beat 39: Clear Water {#campaign-beat-e2}

**The board, Thursday 19 November.** The directors want to talk about next year: priorities, the insurance renewal, testing, third parties - and they have an offer for you.

The debrief tells the story's ending. It's built from everything you did across the campaign: what made the difference, and what it cost. There are three endings: **Clear Water**, **Calm, mostly** and **Choppy water**.

### Beat 40: Final Certification {#campaign-beat-e3}

**Friday 20 November.** The campaign's own mock exam:

- **Three labs**, worth 16 points: match five log patterns to the attack each shows, put an eviction's steps in order, and pick the three findings to fix first;
- **48 multiple-choice questions**, one point each, in the CySA+ exam's domain balance: 16 on security operations, 14 on vulnerability management, 10 on incident response and 8 on reporting and communication.

You need 75% to pass, and every try draws a fresh exam. Pass it and the map shows **🏁 CAMPAIGN COMPLETE**.

> [!note] The questions come from the campaign's four checkpoint pools - Exam Prep's question bank is never used, and your Exam Prep progress isn't affected. For the full-length mock exam with timed labs, use [Exam Prep](#examprep).

## The desks {#campaign-desks}

Each beat happens at a desk built for that kind of work. The service desk and the SOC console are described with the prologue's beats. Acts 1 and 2 add five more.

### The packet analyser {#campaign-desk-packet}

A Wireshark-style analyser for one capture, with real, well-formed packets.

::: figure campaign-packet
shot: campaign-packet
caption: The packet analyser, filtered to TLS, with one packet's details open.
1 | #pk-f | The display filter
2 | #pk-list | The packet list
3 | #pk-tree | The selected packet's details - click ▸ to open a layer
4 | #pk-hex | Its bytes - clicking a detail line highlights them
:::

- **📦 Capture.** Type a [[display filter]] and press **Apply** (or Enter). The bar turns green when the filter is valid and red when it isn't. The filters are Wireshark's own: `dns`, `http.request`, `ip.addr == 10.10.30.22`, `tcp.stream eq 3`, `frame contains "sync"` and so on. See [The analyzer](#soc-pk-work) in SOC's Packet Lab for more on filters and the panes. **Clear** shows every packet again. Long lists load in pages: **Show more** loads the next 400.
- Click a packet to see its **details** (bottom left) and **bytes** (bottom right). **Follow TCP stream** shows the whole conversation as text: what the client sent in red, what the server sent in blue. **Filter on this stream** narrows the list to it.
- **📊 Conversations.** Every pair of addresses that talked, busiest first, with **Filter** buttons.
- **📝 Analysis.** Your answers. They save as you type, and **Submit** ends the beat.

### The script desk {#campaign-desk-script}

::: figure campaign-script
shot: campaign-script
caption: The script desk after a first run of the starter code.
1 | .sd-tabs | The task, and the input files
2 | #sd-code | Your script
3 | #sd-run | Run it on the input files
4 | #sd-out | What it printed, and how close it is
:::

- **The left side** has the task and each input file, exactly as your script will read them.
- **The editor** starts with starter code and TODO comments. Tab indents four spaces. Your code saves as you type.
- **▶ Run** (or Ctrl+Enter) runs the script with Python in a fresh folder that holds only the input files, with a 10-second limit. The status line says whether the output matches exactly. If it doesn't, it says how many lines were printed, how many were expected, and how many are missing or extra. It doesn't say which ones.
- **Reset to starter** puts the starter code back.
- **Submit** runs your script once more on the files you can see and on a hidden pair, then ends the beat.

The campaign runs scripts with its own runner. It never uses Script Lab's settings or folders. As in Script Lab, your code runs as you, on your PC.

### Forms {#campaign-desk-form}

::: figure campaign-form
shot: campaign-form
caption: A form beat: the documents on the left, the questions on the right.
1 | .fd-docs | The reference documents
2 | .fd-form | The form
:::

Intelligence reports, change requests and checkpoints are forms. The documents on the left are everything you need: advisories, inventories, policies and the case's findings. Read them carefully, because the details in them decide the answers. The form saves as you go, and the button at the bottom submits it.

### The tabbed workspace {#campaign-desk-tabs}

Beats that need several tools at once use tabs along the top. Which tabs you get depends on the beat. The last tab is always **📝 Report**.

::: figure campaign-tabs
shot: campaign-tabs
caption: The directory in beat 13, with one account's details open.
1 | .tb > .sc-tabs | The beat's tabs
2 | .tb-list | The objects
3 | .tb-detail | The selected object's details and actions
:::

- **Directory** (🗂️). Every account, group and OU in the beat. Click one to see its details on the right, and the actions you can take on it. Each action asks you to confirm first, and can't be undone.
- **Log and timeline tabs** (📜, 🕒). A table of entries. Type in the box at the top to show only rows that contain that text, and click a row to see all of it on the right. **📌** pins a row to the [case file](#campaign-case).
- **Reference** (📘) and **Acquisition** (🧾). Policies, findings and records to read.
- **📝 Report.** Your answers. They save as you go, and the button at the bottom submits them and ends the beat.

#### The request editor {#campaign-desk-tabs-repeater}

::: figure campaign-repeater
shot: campaign-repeater
caption: The request editor after logging in to the portal's API.
1 | .rp-top | Start from a template
2 | #rp-raw | The raw request - edit anything
3 | .rp-resp | The raw response
4 | .rp-hist | Everything you've sent
:::

The request editor works like [[Burp Suite]]'s Repeater, against a simulated copy of the portal. Requests never leave the game.

- **Start from** fills the request with a template: logging in, your shipments, one shipment.
- Edit the request as text. The first line is the method, path and `HTTP/1.1`. Then come the headers, one per line. A blank line separates the headers from the body.
- **Send ▶** sends it. The response shows its [[HTTP status code]] and the raw headers and body.
- **History** lists everything you've sent. Click one to load it and its response again.

> [!tip] Copy the token from the login response into an `Authorization: Bearer <token>` header. The templates show where it goes.

::: figure campaign-timeline
shot: campaign-timeline
caption: The forensic timeline in beat 16, filtered to browser history.
1 | #tb-q | Filter: shows rows containing this text
2 | .tb-list | The timeline
3 | .tb-detail | The selected row
:::

### The tabletop {#campaign-desk-tabletop}

::: figure campaign-tabletop
shot: campaign-tabletop
caption: The tabletop in beat 17, with the first decision open.
1 | .tt-intro | The situation
2 | .tt-inj.open | The message that needs a decision now
3 | .tt-side | How it works, and the wrap-up at the end
:::

A [[tabletop exercise]] in a meeting room. Messages (injects) arrive one at a time, each from a person in the room or on the phone.

- Read the message and pick a response. You're asked to confirm, and then the decision is final.
- You see straight away what your decision led to, marked **✅ Best practice**, **⚠ Acceptable** or **❌ Harmful**. The next message then arrives.
- The options are in a different order from the way they're scored, so the first one isn't always right.
- When every decision is made, a short wrap-up appears on the right. Submitting it ends the beat.

### Checkpoints {#campaign-checkpoints}

Each act ends with a certification checkpoint: twelve multiple-choice questions on that act's CySA+ domain, set in the campaign's world and written like the exam's.

- You need **75%** to pass and unlock the next act.
- If you don't pass, the debrief explains every question and offers **↻ Try again**. Every try draws a fresh set of twelve from a larger pool, with the options shuffled.
- The map shows the checkpoint's pass mark and your best score so far.
- Your mentor will explain concepts during a checkpoint, but won't tell you which option is right.

The questions are the campaign's own. Exam Prep's question bank is never used here, so your Exam Prep progress isn't affected either way.

## Debrief {#campaign-debrief}

Finishing a beat takes you to its debrief.

::: figure campaign-debrief
shot: campaign-debrief
crop: .cp-debtop
caption: The top of a beat's debrief. (The marked items below it are left out of this picture, so it doesn't give the answers away.)
1 | .cp-big | Your score
2 | .cp-cons | What your choices set in motion
:::

- **Your score**, the points behind it and the XP earned. XP is only given the first time you finish a beat.
- **What happens next:** what your choices have set in motion for the beats to come.
- **How you did:** every marked item with ✔ (full marks), ◐ (part marks) or ✖ (missed), and a note on why. This is where you learn the most, so read the notes on the ones you missed.

## Case file {#campaign-case}

The case file follows you through the whole campaign.

- **📌 Pinned evidence:** every log line you've pinned, labelled with the beat it came from.
- **🌊 The story so far:** the choices you've made that later beats will remember, in plain words.
- **📜 Campaign log:** each beat you've finished, and each case opened, with the date.

## After the campaign {#campaign-next}

When the final certification is passed, the campaign is complete. Everything stays playable:

- **Replay any beat** from the map, for practice. Replays don't change the story.
- **Restart an act** from ⚙️ Settings to play it again with different choices - see [Restarting an act](#campaign-restart-act). Later acts will follow the new choices.
- **Restart the campaign** from the map to play the whole story again from the first buzzing phone.
