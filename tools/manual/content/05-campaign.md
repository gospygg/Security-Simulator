# Campaign {#campaign}

The campaign is one long story that runs through every kind of work in Security Simulator. A threat group called **BRACKISH TIDE** is working its way along the Gulf Coast's freight companies, and Kestrel Logistics is next. You follow the attack from the first buzzing phone to the final report: on the service desk, in the SOC and, in later acts, in threat hunting, forensics, AppSec, vulnerability management and incident response.

The campaign is split into acts, and each act into **beats**. A beat is one piece of work at one desk: a phone call, an alert, a disk image. Beats unlock in order.

| Part | Setting | Status |
|---|---|---|
| Prologue: Slack Water | Monday 5 October: a dispatcher's phone won't stop buzzing | Ready (2 beats) |
| Act 1: Low Tide | Tuesday to Friday: the phishing wave, the vishing call, the loader and the VPN | Ready (8 beats, ending in Checkpoint 1) |
| Act 2: Undertow | Persistence and spread across the domain | Coming soon |
| Act 3: Riptide | The insider selling manifests | Coming soon |
| Act 4: Storm Surge | Ransomware in hurricane season | Coming soon |
| Epilogue: Clear Water | The report, the board and the final certification | Coming soon |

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
4 | .cp-actc.soon >> nth=0 | An act that isn't built yet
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

- **Replays are practice.** Replaying a finished beat records your best score, but the story keeps the choices from your first run. Replays don't earn XP.
- **To change the story**, restart the campaign from the map.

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

## The desks {#campaign-desks}

Each beat happens at a desk built for that kind of work. The service desk and the SOC console are described with the prologue's beats. Act 1 adds three more.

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

### Checkpoints {#campaign-checkpoints}

Each act ends with a certification checkpoint: twelve multiple-choice questions on that act's CySA+ domain, set in the campaign's world and written like the exam's.

- You need **75%** to pass and unlock the next act.
- If you don't pass, the debrief explains every question and offers **↻ Try again**. Every try draws a fresh set of twelve from a larger pool, with the options shuffled.
- The map shows the checkpoint's pass mark and your best score so far.
- Nadia will explain concepts during a checkpoint, but she won't tell you which option is right.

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

## What's coming {#campaign-next}

Act 2, Undertow, follows BRACKISH TIDE as it tries to stay inside and spread: hunting for persistence, sweeping hosts with PowerShell, cleaning up Active Directory, an AppSec finding on the customer portal, and the first forensic image. What Act 1 left behind - a VPN account, a web shell, a manager's account - decides where the hunt begins. Acts 3 and 4 and the epilogue follow, each ending with its checkpoint, and the campaign finishes with the full mock exam, labs included.
