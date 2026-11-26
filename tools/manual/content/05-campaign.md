# Campaign {#campaign}

The campaign is one long story that runs through every kind of work in Security Simulator. A threat group called **BRACKISH TIDE** is working its way along the Gulf Coast's freight companies, and Kestrel Logistics is next. You follow the attack from the first buzzing phone to the final report: on the service desk, in the SOC and, in later acts, in threat hunting, forensics, AppSec, vulnerability management and incident response.

The campaign is split into acts, and each act into **beats**. A beat is one piece of work at one desk: a phone call, an alert, a disk image. Beats unlock in order.

| Part | Setting | Status |
|---|---|---|
| Prologue: Slack Water | Monday 5 October: a dispatcher's phone won't stop buzzing | Ready (2 beats) |
| Act 1: Low Tide | Initial access: the phishing wave, the vishing call, the VPN | Coming soon |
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

The acts after the prologue will take BRACKISH TIDE through the rest of Kestrel: the phishing campaign that started it, a vishing call to the service desk, a vulnerable VPN, persistence on the domain, an insider selling shipment manifests, and ransomware during hurricane season. Each act ends with a **certification checkpoint**: a set of exam-style questions on that act's CySA+ domain. You need 75% to unlock the next act, and you can retry a checkpoint as often as you like. The campaign finishes with the full mock exam, labs included.
