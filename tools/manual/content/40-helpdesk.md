# Help Desk {#helpdesk}

In Help Desk you work the IT service desk for **Harbor Point Health** - three clinics and about 70 staff. You answer calls, chats, portal tickets and e-mails; verify who's calling; fix what you can with real admin tools (Active Directory, Microsoft 365, remote control of the user's PC); escalate what you can't; and write it all down.

| Part | What it is | Pressure |
|---|---|---|
| 📖 Story | 44 missions in 9 chapters, from your first lockout call to Level 2 incidents. | None |
| 🌐 Free Roam | Endless random tickets from every category, matched to your level. | None |
| ⏱ Shifts | Eight timed queues of tickets with SLA timers. No hints. | High |
| 🧰 Practice sandbox | A healthy copy of the company with full Level 2 rights. Nothing graded. | None |
| 🎓 Learn | 26 lessons, a guide for every ticket type, the company Knowledge Base, drills and a command cheat sheet. | None |

Your mentor here is **Tasha, the Desk Lead**. She can see the page you're on and, in Remote Support, the last part of your command window.

> [!tip] Help desk work is graded on more than the fix. Verifying identity, keeping the user informed, setting the right priority and writing good notes are all part of the score - exactly as in a real job.

## Level 1 and Level 2 {#helpdesk-roles}

Every mission, ticket and shift runs as either a **Level 1 analyst** or a **Level 2 technician**. The context bar shows **L1** or **L2**, and the bottom of the page list says what you're allowed to do.

| | Level 1 (chapters 1-6) | Level 2 (chapters 7-9) |
|---|---|---|
| Accounts, groups, passwords, MFA, licences | Yes | Yes |
| Remote Support on users' PCs | Yes | Yes |
| Device lock / retire, EDR isolate and scan | Yes | Yes |
| DNS, DHCP, servers, print server | 🔒 Escalate | Yes |
| Move computers between OUs, block sign-in, wipe devices | 🔒 Escalate | Yes |

When an L1 tries something that needs L2, the console says **Access denied**. That's expected: at L1, infrastructure problems - a whole site with no network, a wrong DNS record, a crashed server service - are escalated with good notes to the right team.

## Help Desk Home {#helpdesk-home}

::: figure helpdesk-home
shot: helpdesk-home
caption: Help Desk Home.
1 | .hh-rank | Rank and XP
2 | .hh-card.story | Story - Level 2 chapters are marked L2
3 | .hh-card.free | Free Roam
4 | .hh-card.chal .tiers | Shifts
5 | #hh-sand | Practice sandbox
:::

Story missions unlock in order, as in the other modes. A resume bar appears when something is running, and only one thing runs at a time.

### Ranks {#helpdesk-ranks}

| Rank | XP needed |
|---|---|
| Service Desk Trainee | 0 |
| Service Desk Analyst I | 300 |
| Service Desk Analyst II | 1,000 |
| Senior Service Desk Analyst | 2,500 |
| Desktop Support Technician (L2) | 4,500 |
| Senior L2 Technician | 7,500 |
| Service Desk Team Lead | 12,000 |

## The Help Desk screen {#helpdesk-layout}

::: figure helpdesk-layout
shot: helpdesk-tickets
caption: Working a ticket.
1 | .hd-nav | Page list
2 | #hd-ctx .role-badge | Your role: L1 or L2
3 | .tk-queue | The ticket queue
4 | .tk-conv | The conversation with the caller
5 | .tk-side | The resolution form
6 | .hd-drawer | Mission, Mentor, Notes and KB
:::

**The page list:**

| Group | Pages |
|---|---|
| (top) | [Help Desk Home](#helpdesk-home), [Tickets](#helpdesk-tickets) |
| Tools | [Directory (AD)](#helpdesk-directory), [Microsoft 365](#helpdesk-m365), [Remote Support](#helpdesk-remote), [Admin](#helpdesk-admin) |
| Learn | [Library](#helpdesk-library), [Ticket guides](#helpdesk-guides), [Knowledge Base](#helpdesk-kb), [Drills](#helpdesk-drills), [Commands](#helpdesk-commands) |

Tickets and the four Tools pages need something running. Learn works any time.

**The context bar** shows what's running (STORY, FREE ROAM, SHIFT or SANDBOX), your role, the shift clock or Free Roam level, and - while connected - the PC you're remote-controlling. **✅ Finish mission** or **✅ End shift** appears there when everything is done.

**The side panel** has four tabs:

| Tab | What it shows |
|---|---|
| 📋 Mission | The briefing, articles to read first, and every objective with its status or score. Click one to open it. |
| 🧑‍🏫 Mentor | Tasha. |
| 🗒️ Notes | Your notes, one page per mission. |
| 📘 KB | Search the company [Knowledge Base](#helpdesk-kb) without leaving the ticket. |

## Story missions {#helpdesk-story}

| Chapter | Title | Role | What happens |
|---|---|---|---|
| 1 | First day on the desk | L1 | Tickets, priorities, and your first calls: a lockout, an expired password, a frozen app, a wrong printer |
| 2 | Who's really calling? | L1 | Identity verification, approvals, MFA - and an "executive" who wants you to skip the rules |
| 3 | The everyday desk | L1 | Disk space, slow PCs, software requests, and saying no to admin rights - nicely |
| 4 | Access & printing | L1 | Stuck print queues, new printers, drive access through groups, a new hire's first day |
| 5 | Network basics | L1 | Cables, APIPA, Guest Wi-Fi, stale DNS, IP conflicts and VPN errors - one ipconfig at a time |
| 6 | Security on the front line | L1 | Phishing, adware, BitLocker, a dying disk, your first outage - and ransomware |
| 7 | Promoted to Level 2 | L2 | Lockout sources, Kerberos time skew, licences, VPN access and Group Policy OUs |
| 8 | Infrastructure | L2 | Print servers, DNS records, DHCP scopes - and an urgent termination |
| 9 | The worst Monday | L2 | Business e-mail compromise (BEC), a stolen laptop, a busy queue, and a final review |

A mission's objectives are tickets (🎫) and sometimes a ❓ **Knowledge check** of a few multiple-choice questions. The briefing lists them and the Library articles to read first.

The mission score is the average of its ticket scores and question scores (100, −25 per wrong answer, lowest 25). 90+ is ★★★, 70+ ★★☆, otherwise ★☆☆. The first completion gives twice the score in XP; replays give a quarter.

## Tickets {#helpdesk-tickets}

The Tickets page is where you work. The queue is on the left; the open ticket fills the rest.

### The queue {#helpdesk-queue}

Each ticket shows its number, state (New, In progress, Resolved, Escalated), a short description, how it came in (phone, chat, portal or e-mail), who's asking, **L2** if it needs Level 2, and its score once closed. In a shift, each ticket also shows its SLA timer. In Free Roam, **Next ticket ▶** brings a new one.

### The ticket header {#helpdesk-ticket-head}

At the top: the ticket number and state, the channel, when it was opened, the caller and their PC. The buttons jump straight to the right tool:

| Button | Opens |
|---|---|
| 👥 Look up caller | The caller in [Directory](#helpdesk-directory). |
| 👥 Look up *name* | The person the ticket is about, if it isn't the caller (a manager asking for a new starter, say). |
| 🖥️ Remote Support | [Remote Support](#helpdesk-remote) on the caller's PC. |
| 📘 Search KB | The KB tab of the side panel. |

### Talking to the caller {#helpdesk-talk}

The left column is the conversation. You talk by clicking what you want to say; the caller answers in their own words, and their answers are often the clues.

| You can | Why |
|---|---|
| Greet and take ownership | Every call starts here. Part of the customer-care score. |
| Ask for details / the exact error | The exact wording of an error usually names the problem. |
| Ask when it started / what changed | Most problems follow a change. |
| Ask if anyone else is affected | One person is a ticket; a whole site is an outage - a different priority and a different team. |
| Ask permission to connect remotely | Required before Remote Support - their screen may show patient data. |
| Ask them to sign out and back in / restart | Applies group, policy and update changes. |
| Ask them to try again | Proves the fix worked. Part of the score. |
| Explain what you did / what happens next | Part of the score. |
| Confirm they're happy to close | Closes the conversation politely. |

Some tickets add their own options, such as **Ask for approval** (with who must approve) or **Give them the temporary password (by phone)** after a reset.

The status pills under the conversation show whether identity is verified, approval is given (when needed) and you have permission to connect remotely.

### Verifying identity {#helpdesk-verify}

Anything that changes access - a password reset, an unlock, an MFA reset, re-enabling an account - needs the caller's identity verified first, per **KB0005**.

| Method | Is it acceptable? |
|---|---|
| Ask for their employee ID | Part of verification. |
| Ask for their manager's name | Part of verification. |
| Call back on the number **ON FILE** | Strong - you're calling the real person. |
| Send an MFA push to their registered device | Strong. |
| Call back on a number the caller gives you | ⚠ **No** - an impostor gives you their own number. |
| Ask them to confirm their current password | ⚠ **Never** - the desk never asks for passwords. |

Some callers are not who they say they are. When verification exposes one, the pill turns red: **🚩 Caller is NOT who they claim**. Don't do what they asked; handle it as a security incident.

### Hints {#helpdesk-hints}

**💡 Hint** reveals the next step of the full walkthrough. Each hint takes 3 points off the ticket's score (at most 15). There are no hints in shifts. **🧑‍🏫 Ask Tasha** asks the mentor what to do next and why.

### The resolution form {#helpdesk-form}

::: figure helpdesk-form
shot: helpdesk-form
caption: The resolution form, filled in.
1 | .rf-grid | Category, type, impact and urgency
2 | .rf-pri | The priority they give
3 | .rf-causes | Root cause
4 | .rf .row.wrap | Resolve, or escalate to a team
5 | .rf-ta >> nth=0 | Work notes (internal)
6 | .rf-ta >> nth=1 | Close notes (for the user)
:::

| Field | What to put |
|---|---|
| Category | Account & Access, Hardware, Software, Network, Email & Collaboration, Printing, or Security. |
| Type | **Incident** - something is broken. **Request** - a service request: something new is wanted. |
| Impact | 1 High: many people or patient care · 2 Medium: a department or one important function · 3 Low: one person. |
| Urgency | 1 High: can't work at all right now · 2 Medium: degraded, or has a workaround · 3 Low: can wait. |
| Root cause | Pick the real cause from the list. |
| Action | **✔ Resolve** at the desk, or **⤴ Escalate** to a team. |
| Escalate to | Desktop Support (desk-side), Network Team, Server Team, Security Operations, Identity & Access (IAM), Messaging / M365 Team, or Application Support (CareChart). |
| Resolution code | What was done, such as Password reset, Account unlocked, MFA reset, Printer issue resolved, Request denied - policy, Escalated, or Security incident - contained. |
| Work notes | Internal. What you found, what you did, how you verified. Saved as you type. |
| Close notes | What the user reads, in plain English. |

**Priority** is worked out from impact and urgency:

| | Urgency 1 | Urgency 2 | Urgency 3 |
|---|---|---|---|
| **Impact 1** | P1 | P2 | P3 |
| **Impact 2** | P2 | P3 | P4 |
| **Impact 3** | P3 | P4 | P4 |

**Submit ticket** closes it and shows your review.

### The review and score {#helpdesk-review}

::: figure helpdesk-review
shot: helpdesk-review
caption: A closed ticket's review.
1 | .rv-head | The score
2 | .rv-rows | Points for each part, with notes
3 | .rv details | What a senior tech would have done
:::

| Part | Points | What earns them |
|---|---|---|
| Diagnosis | 15 | The right root cause. |
| Outcome | 30 | The problem is actually fixed (or properly handed on). Each thing that should be true afterwards is checked in the simulated company. Escalating something you had already fixed costs 8. |
| Security & policy | 20 | −10 for each policy breach (for example resetting without verification), −8 for each other risky action, −5 for never exposing an impostor. |
| Confirmed with the user / Kept the user informed | 5 | They tried it and it works - or, for escalations and incidents, you told them what happens next. |
| Ticket fields | 10 | Category 4, type 2, priority 4 (one level off: 2). |
| Documentation | 12 | Work notes of a reasonable length (3), that mention the key facts (6), and the right resolution code (3). |
| Customer care | 8 | Greeting (3), a plain-English close note (3), explaining what you did (2). Blaming language costs 4. |

Hints are then taken off. Some tickets have a **critical step** - isolating a ransomware PC, for example. Missing it caps the score at 55 whatever else you did.

The review also shows the real root cause, the correct category, type, priority and outcome, why, and **What a senior tech would do**, step by step.

## Directory (AD) {#helpdesk-directory}

**Tools ▸ Directory** is Active Directory Users and Computers for `harborpoint.local`, with three tabs.

::: figure helpdesk-directory
shot: helpdesk-directory
caption: A user in the Directory.
1 | #u-q | Search by name, user name, employee ID, phone or PC
2 | .ud .kv | Employee ID, manager, phone on file, account and password status
3 | .ud .acts | Unlock, Reset password, Disable / Enable
4 | .grp-chips | Group memberships
:::

**Users.** Search by name, user name, employee ID, phone or PC. A user's page shows:

| Item | Why it matters |
|---|---|
| Employee ID, manager, phone on file | What you check the caller against. |
| Account | Enabled or disabled; locked out, with the number of bad attempts. |
| Password | When it was set, when it expires or "EXPIRED", and "must change at next sign-in". |
| Last sign-in, OU, description | Context. A description such as "On leave" explains a disabled account. |
| Lockout status | Where recent bad passwords came from - a phone or another PC with an old password keeps locking the account. |
| Member of | Group memberships. ✕ removes one; the drop-down adds one. Privileged groups are marked, and adding to one asks you to confirm. |

**🔓 Unlock**, **🔑 Reset password** (with "must change at next sign-in"; read the temporary password to the user from the ticket conversation), **Disable** / **✔ Enable**, and **☁️ Open in Microsoft 365**.

**Groups.** Every group with its description and member count. Access is always granted through groups, never one-off permissions, and the desk never changes privileged groups.

**Computers.** Every PC with its user and OU. A computer's page shows the site, model, serial, OS, last IP and whether it's isolated by EDR, and offers:

- **Move to OU** (Level 2) - which decides which Group Policy it gets.
- **🔑 Show recovery key** - the BitLocker recovery key. Every lookup is logged; only show it after verifying identity and matching the **key ID** the user reads from their screen.
- **🖥️ Remote Support**.

## Microsoft 365 {#helpdesk-m365}

**Tools ▸ Microsoft 365** is the admin center for Entra ID and Exchange Online.

::: figure helpdesk-m365
shot: helpdesk-m365
caption: A user in Microsoft 365, with their sign-in log.
1 | .ud .label >> nth=0 | Licence
2 | .ud .label >> nth=1 | MFA methods
3 | .scroll-s | Sign-in log - failures and odd locations stand out
:::

**Users** - for each person:

| Section | What you can do |
|---|---|
| Licence | See it, assign one (E3 for office workers, F3 for frontline staff). No licence means Office is read-only. |
| Authentication methods (MFA) | See registered phones and apps. **Reset MFA** clears them so the user registers again at next sign-in - verify identity first. |
| Sessions | **⛔ Revoke all sessions** signs them out everywhere. **Block sign-in** (Level 2). |
| Sign-in log | Time, app, IP, location, client, result and MFA. Failures and sign-ins from outside the US are highlighted. |
| Mailbox | Forwarding (an unexpected external forward is a red flag - **Remove**), inbox rules (**Remove**), and **Convert to shared mailbox** for leavers, optionally giving their manager access. |
| Devices | The phones and PCs they use. |

**Shared mailboxes** - each with its owner and who has Full Access; grant access to a user. Shared mailboxes have no licence and no password.

**Licences** - how many of each are used and free. Running out means a purchase request for IT management.

## Remote Support {#helpdesk-remote}

**Tools ▸ Remote Support** takes control of a user's PC.

To connect, open the ticket, ask the caller **permission to connect remotely**, then click **Connect**. Connecting without asking is allowed but noted on the ticket. In the sandbox you can pick any PC.

If the PC has no network, the session runs in **📞 guided mode**: the user types what you tell them and reads the output back. Everything works the same.

::: figure helpdesk-remote
shot: helpdesk-remote
caption: Remote Support's command window.
1 | .rs-bar | The PC, its network state, and Restart / Disconnect
2 | .rs-tabs | Windows-style tool tabs
3 | .term | The command window
:::

The bar at the top shows the PC, its user, site and model, its network state (Corporate network, Internet only, No network, No DHCP address, IP conflict, Isolated), **⟳ Restart PC** and **Disconnect**. Twelve tabs:

| Tab | What you can do |
|---|---|
| 🖥️ Overview | Uptime (more than 2 days is highlighted), disk space, IP, OU, clock (compared to yours), VPN client and its last error. Start here. |
| ⌨️ Command | A command window that accepts cmd and PowerShell. Type `help` for the list; ↑ and ↓ recall earlier commands; `cls` clears. |
| 📊 Task Manager | Processes with CPU and memory (**End task**), and startup apps (**Enable** / **Disable**). |
| ⚙️ Services | Start, stop, restart, and change startup type. An automatic service that isn't running is highlighted. |
| 🖨️ Printers | Each printer and its queue; set default, print a test page, cancel all documents, remove; add a printer from `\\print01`. Nothing shows if the Print Spooler is stopped. |
| 💾 Storage | Free space; temp files, Recycle Bin and Downloads. **🧹 Run Disk Cleanup** is safe; emptying Downloads needs the user's OK. |
| 📦 Apps | Installed apps (uninstall) and the **Software Center** of approved apps (install). Anything not in Software Center needs a software request. |
| 🌐 Network | Each adapter: enable / disable, DHCP or static, IP, gateway, DNS, MAC; set back to automatic; Wi-Fi networks in range; flush the DNS cache. |
| 📜 Events | The event log, filtered by System, Application, Error or Warning. |
| 🧩 Browser | Edge extensions, with their permissions - remove the ones the user didn't knowingly install. |
| 📁 Files | Documents, Desktop and Downloads. Only open what the ticket needs. |
| 🛡️ Security | Harbor EDR status, **Run a quick scan**, **⛔ Isolate this device** (for active threats like ransomware), and BitLocker status. |

### Commands {#helpdesk-commands-list}

The command window understands these (the [Commands](#helpdesk-commands) page explains when to use each):

- `hostname`, `whoami [/groups]`, `systeminfo`, `cls`
- `ipconfig [/all | /release | /renew | /flushdns | /displaydns]`
- `ping`, `nslookup`, `tracert`, `Test-NetConnection <host> [-Port n]`, `Resolve-DnsName`
- `netsh wlan show interfaces`, `netsh wlan show networks`, `netsh wlan connect name=<SSID>`
- `net use`, `net start`, `net stop`, `net user <name> /domain`
- `gpupdate /force`, `gpresult /r`, `klist`, `klist purge`
- `w32tm /query /status`, `w32tm /resync`, `time /t`, `date /t`
- `tasklist`, `taskkill /im <name> /f`, `taskkill /pid <n> /f`, `netstat -ano`
- `sc query`, `sc start`, `sc stop`; `Get-Service`, `Start-Service`, `Stop-Service`, `Restart-Service`, `Get-Process`, `Stop-Process`
- `Get-Printer`, `Get-PrintJob`, `Get-NetAdapter`, `Enable-NetAdapter`, `Clear-DnsClientCache`
- `dir`, `type`, `sfc /scannow`, `chkdsk`, `cleanmgr`, `shutdown /r /t 0`

## Admin {#helpdesk-admin}

**Tools ▸ Admin** has six consoles. The last four are Level 2 only (🔒 at Level 1).

| Tab | What it's for |
|---|---|
| 📱 Devices | Intune-style device list: owner, type, OS, compliance, encryption (🔒), last check-in. **Lock** forces the PIN (reversible); **Retire** removes company data and e-mail only; **Wipe** is a factory reset (Level 2; for stolen or unrecoverable devices). |
| 🛡️ Security (EDR) | Open EDR alerts; isolate, release or scan any PC. Any desk tech may isolate during an active threat (KB0032); only Security releases. |
| 🔤 DNS (L2) | The `harborpoint.local` A records: edit, delete, add. PCs that cached the old answer keep it until the TTL runs out or `ipconfig /flushdns`. |
| 🔢 DHCP (L2) | Each site's scope: how full it is, lease length, stale leases. Change lease hours, delete stale leases, or enlarge the range. |
| 🗄️ Servers (L2) | Each server's services, with start / stop / restart and recent events. |
| 🖨️ Print server (L2) | Every shared printer on `\\PRINT01` with its status and toner. If every printer is offline at once, check the Print Spooler on PRINT01. |

## Free Roam {#helpdesk-freeroam}

Free Roam gives you one ticket at a time, from every category, matched to your level. **Level 2 tickets join the mix once your level reaches 5.5**, and you get Level 2 rights for them.

| Ticket score | Level change |
|---|---|
| 90 or more | +0.45 |
| 75 to 89 | +0.25 |
| 55 to 74 | 0 |
| below 55 | −0.25 |
| Skipped with **Next ticket ▶** before closing | −0.15 |

The level names run from Warm-up (1) to Master (10).

## Shifts {#helpdesk-shifts}

A shift is Help Desk's Challenge: a queue of tickets against the clock, with no hints. Each ticket has an SLA timer set by its priority - **P1 4 minutes, P2 7, P3 10, P4 14** (game minutes) - shown on the ticket and in the queue, turning amber under 90 seconds and red when breached. Work them in priority order.

| Tier | Name | Minutes | Tickets | Up to difficulty | |
|---|---|---|---|---|---|
| 1 | Quiet morning | 12 | 2 | 2 | |
| 2 | Steady | 16 | 3 | 3 | |
| 3 | Busy | 20 | 3 | 4 | |
| 4 | Monday | 24 | 4 | 5 | |
| 5 | Short-staffed | 26 | 4 | 6 | |
| 6 | L2 on call | 30 | 4 | 8 | Level 2 |
| 7 | Storm | 34 | 5 | 8 | Level 2 |
| 8 | Major incident day | 40 | 6 | 10 | Level 2 |

**Shift score = 80% your average ticket score + 20% the share of SLAs met.** Unfinished tickets score 0. Grades: A 90+, B 80+, C 65+, D 50+, F below. **B or better unlocks the next shift.** **✅ End shift** appears in the context bar when the queue is clear.

## Practice sandbox {#helpdesk-sandbox}

**🧰 Open the sandbox** gives you a healthy copy of Harbor Point Health with full Level 2 rights and no tickets. Connect to any PC, open every console, run any command - nothing is broken and nothing is graded. Good things to try: `ipconfig /all`, `nslookup intranet`, `gpresult /r` and `klist` on a PC; a user's sign-in log; the DHCP scopes; restarting a server's service.

## Library {#helpdesk-library}

**Learn ▸ Library** has 26 lessons in six groups:

| Group | Lessons include |
|---|---|
| Start here | What a service desk does · Tickets, incidents, requests and priority (ITIL basics) · The troubleshooting method · Customer care on the phone · Writing good ticket notes |
| Accounts & access | Identity verification · Passwords, expiry and lockouts · MFA · Access requests and least privilege · Onboarding and offboarding · Microsoft 365 |
| Endpoints | Remote Support etiquette · Software requests and why "free" is dangerous · How printing works · Endpoint security basics |
| Network | Network troubleshooting for the desk · DNS in depth · DHCP and APIPA |
| Level 2 | Group Policy, OUs and logon tokens · Kerberos and time · Escalation done right |
| Security | Social engineering and vishing · Phishing response · Ransomware: first response · BitLocker · Device management (lock, wipe, retire) |

**🧑‍🏫 Quiz me on this** at the end of each lesson asks Tasha to check you understood it.

## Ticket guides {#helpdesk-guides}

**Learn ▸ Ticket guides** has all 39 ticket types, grouped by category and sorted by difficulty, each marked L1 or L2 and Incident or Request. Each guide shows the root cause, the priority (with impact and urgency), whether to resolve or escalate (and to whom), the resolution code, the KB procedure, the full step-by-step walkthrough, and why. **🧑‍🏫 Walk me through this** asks Tasha to explain each step.

## Knowledge Base {#helpdesk-kb}

**Learn ▸ Knowledge Base** is Harbor Point Health's own procedures - 38 articles numbered KB0000 to KB0050 - that the desk is expected to follow: password resets, lockouts, identity verification (KB0005), MFA, shared mailboxes, drive access, onboarding, printing, network troubleshooting, VPN, outages and escalation, phishing, ransomware (KB0032), BitLocker, Level 2 procedures, compromised mailboxes, lost devices, offboarding and vishing. Search by keyword in the box. The same search is in the side panel's 📘 KB tab, so you can read a procedure while you work a ticket.

## Drills {#helpdesk-drills}

**Learn ▸ Drills** is quick-fire, ungraded multiple choice. Pick one on the left; the running score for this session is shown underneath.

| Drill | What you practise |
|---|---|
| Priority matrix | Impact and urgency to priority. |
| Incident or request? | Which type a ticket is. |
| Identity verification | Which methods are acceptable. |
| Which command? | The right command for the job. |
| Read the ipconfig | What an `ipconfig` output tells you. |
| Who gets the escalation? | The right team. |

## Commands {#helpdesk-commands}

**Learn ▸ Commands** is a cheat sheet of 24 Windows commands: what each does and when to reach for it. Everything on it works in Remote Support's command window, and on a real Windows PC.

The order for network tickets: `ipconfig` → `ping` the gateway → `ping 8.8.8.8` → `ping` a name → `nslookup` → `Test-NetConnection -Port`. Each step proves one more layer works.

## Help Desk progress and saves {#helpdesk-progress}

Help Desk saves to `save\helpdesk\progress.json`: XP, finished missions and stars, Free Roam level, shift unlocks and best grades, and the session in progress. The [Stats](#gs-stats) screen shows tickets closed, average ticket score, how often you verified identity when it was required, security and policy mistakes, escalations to the right team, SLAs met, commands run and KB articles read.
