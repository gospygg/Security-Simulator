"""Help Desk - Learn: lessons (beginner -> Level 2), a command cheat sheet, and drill question banks.
Every ticket scenario also has its own step-by-step guide (Learn ▸ Ticket guides), built from scenarios.py."""
import random

ARTICLES = []


def A(aid, cat, title, why, body):
    ARTICLES.append({"id": aid, "cat": cat, "title": title, "why": why, "body": body.strip()})


A("start", "Start here", "What a service desk does", "Help desk is the most common first job in IT and security - and the front door attackers knock on.", """
A **service desk** (help desk) is the single point of contact between staff and IT. At Harbor Point Health you'll:
- **Fix** common problems directly: passwords, lockouts, printers, Outlook, network basics, software.
- **Fulfil requests**: access, software, new hires, shared mailboxes.
- **Escalate** what's beyond your level - with notes good enough that nobody has to call the user again.
- **Protect** the company: every account change is a chance for an attacker to trick you.

**Level 1 vs Level 2**
- **L1** (Story chapters 1-6): the first call. Standard procedures, standard rights. Knows when to escalate.
- **L2** (chapters 7-9): deeper rights - DNS, DHCP, servers, Group Policy OUs, mailbox rules, device wipes. Finds root causes.

**Your tools in this mode**
- 🎫 **Tickets** - the queue, the ticket, the caller conversation and the resolution form.
- 👥 **Directory** - users, groups, computers, BitLocker keys (Active Directory).
- ☁️ **Microsoft 365** - licences, MFA, sign-in logs, sessions, mailboxes.
- 🖥️ **Remote Support** - take over the user's PC: command prompt, services, Task Manager, printers, storage, apps, network, Event Viewer, browser, security.
- 🏢 **Admin** - devices, security (EDR), and L2 consoles (DNS, DHCP, servers).
- 📘 **Knowledge Base** - the company's procedures. Search it from any ticket.

> Every ticket is graded on diagnosis, outcome, security, confirming with the user, ticket fields, documentation and customer care. The review after each ticket shows exactly what a senior tech would have done.""")

A("itil", "Start here", "Tickets: incidents, requests, priority (ITIL basics)", "Every company uses some version of this. Interviewers ask about it constantly.", """
**ITIL** is the common framework for IT service management. The words you'll use daily:
- **Incident** - something that worked is broken or degraded. *"Outlook is frozen."* Goal: restore service fast.
- **Service request** - something new is wanted, nothing is broken. *"I need access to the billing drive."* Goal: fulfil it correctly (with approval).
- **Problem** - the underlying cause of one or more incidents. *"The print server keeps crashing because of a bad driver."* Goal: stop it happening again.
- **Change** - a planned modification (a server migration). Badly done changes cause incidents - "what changed?" is the best question there is.

**Priority = Impact × Urgency**
- **Impact** - how much of the business: 1 = many people or patient care, 2 = a department, 3 = one person.
- **Urgency** - how fast it hurts: 1 = can't work now, 2 = degraded or has a workaround, 3 = can wait.
- Matrix: 1+1 = **P1** · 1+2 or 2+1 = **P2** · 1+3, 2+2, 3+1 = **P3** · everything else = **P4**.
- A VIP's title doesn't change impact on its own - what's affected does.

**SLA** (service level agreement) - how quickly each priority must be responded to and resolved. Here: P1 15 min / P2 1 h / P3 4 h / P4 next business day.

**Ticket lifecycle:** New → In Progress → Resolved (or Escalated to another team) → Closed after the user confirms.""")

A("method", "Start here", "The troubleshooting method", "CompTIA A+, Network+ and every job interview: 'walk me through how you'd troubleshoot...'", """
The CompTIA troubleshooting methodology - use it out loud on every ticket:
1. **Identify the problem** - exact error, when it started, what changed, who else is affected. Reproduce it if you can.
2. **Establish a theory** of probable cause - question the obvious (is it plugged in? did it restart?).
3. **Test the theory** - confirm or move to the next theory. Escalate if you run out.
4. **Plan and implement** the fix - consider side effects.
5. **Verify full functionality** - have the USER test. Prevent recurrence if you can.
6. **Document** findings, actions and outcome.

**The four questions that solve half of all tickets**
- *What exactly does the error say?* (Errors are evidence - read them.)
- *When did it start?* *What changed?* (Updates, moves, new hardware, password changes.)
- *Is anyone else affected?* (One PC vs a site vs everyone - it tells you where NOT to look.)
- *Has it been restarted?* (Uptime is in the Remote Support overview.)

**Work bottom-up for network problems:** cable/Wi-Fi → IP address → gateway → DNS → the application.""")

A("service", "Start here", "Customer care on the phone", "Users remember how you made them feel more than what you fixed.", """
- **Take ownership:** "I'll get this sorted for you." Then actually do it, or tell them exactly who will.
- **Listen fully** before diagnosing. Repeat the problem back in one sentence.
- **Plain English:** "your computer couldn't get an address from the network" beats "DHCP lease failure".
- **Never blame.** Clicked a phishing link? "Thank you for telling us so quickly - that really helps."
- **Set expectations:** what you're doing, how long, what happens next if you escalate.
- **Confirm before closing:** ask them to try it. "Does that work for you now?"
- **Close message:** one short paragraph: what was wrong, what you did, anything they should do.

Angry caller? Stay calm, acknowledge the impact ("I understand you've got patients waiting"), and focus on the next step. Pressure to skip security steps is the one thing you never give in to.""")

A("docs", "Start here", "Writing good ticket notes", "Your notes are read by the next tech, your manager, auditors - and Security after an incident.", """
**Work notes (internal)** - for IT. Write so someone else could pick the ticket up without calling the user:
- What the user reported (exact error text).
- What you checked and what you found (commands, results, event IDs).
- What you changed (and on what - user, PC, group).
- How you verified identity / who approved.
- Result / next steps.

**Example (good):** *Verified via callback to number on file. Account locked (5 bad attempts, Caps Lock). Unlocked in AD, no reset needed. User signed in OK.*
**Example (bad):** *fixed it.*

**Close notes (customer-facing)** - short, friendly, no jargon: *"Your account was locked after a few mistyped passwords (Caps Lock was on). I've unlocked it and you're signed back in."*""")

A("identity", "Accounts & access", "Identity verification", "Password-reset calls are the #1 social-engineering attack on companies. You are the control.", """
Anyone can call and say a name. Before you change anything on an account, prove the caller IS that person.

**Strong methods (Harbor Point policy - KB0005), any ONE of:**
- **Callback to the number on file** - hang up, call the number in the directory. Best method: an impostor can't answer the real person's phone.
- **MFA push approved** on the user's registered device.
- **Employee ID AND manager's name** both matching (one alone isn't enough - managers are on LinkedIn).

**Never:**
- Ask for their password (you never need it; it trains users to give it out).
- Call back a number the caller gives you - an attacker gives their own.
- Email/text a new password, or send it anywhere not on file.
- Skip it because they're senior, angry or rushed.

**Which actions need verification:** password reset, unlock, MFA reset, enabling an account, BitLocker keys, mailbox access changes.

Real-world note: the 2023 MGM Resorts breach reportedly started with a phone call to the help desk.""")

A("passwords", "Accounts & access", "Passwords, expiry and lockouts", "Half of all help desk calls are about passwords.", """
- **Expiry** - here passwords last 90 days. Expired + remembers the old one = they can change it themselves at the sign-in screen. Forgotten = reset.
- **Reset** - always with **'must change at next sign-in'**, so you never know their real password. Give the temporary password by phone.
- **Lockout** - 5 wrong attempts locks the account for 30 minutes (stops password guessing). If they know their password: **unlock only**.
- **Repeated lockouts** - something keeps trying an OLD password: a phone's mail app, a second PC, a saved drive mapping. Level 2 finds the **lockout source**.
- **Lockouts from strange IPs** - someone is guessing → Security.

Directory shows: enabled/disabled, locked, bad password count, password age and expiry.""")

A("mfa", "Accounts & access", "MFA (multi-factor authentication)", "MFA stops most account takeovers - and resetting it is as sensitive as resetting a password.", """
**Factors:** something you know (password), have (phone, token), are (fingerprint). MFA = two different kinds.
- Here: Microsoft Authenticator push (some older accounts still use SMS - weaker; SIM swaps and phishing can beat it).
- **New/lost phone:** verify identity strongly → reset MFA → user re-registers at aka.ms/mysecurityinfo.
- **MFA fatigue:** attackers with a stolen password spam push requests hoping the user taps Approve. A user saying "I got prompts I didn't trigger" = their password is compromised → reset + revoke sessions + Security.
- **Approving a prompt on a phishing page** gives the attacker a live session - that's why you also **revoke sessions**.""")

A("access", "Accounts & access", "Access requests and least privilege", "Who can see what is the heart of security - and access requests land on the help desk.", """
**Least privilege:** people get the access their job needs - nothing extra, nothing 'just in case'.
- **Approval** comes from the data owner or manager, not the requester. Record who approved.
- **Use groups** (FS-Billing-RW, SM-Billing-Inbox), not one-off permissions - easy to review and remove.
- **Role templates** for new hires; never "copy Ana's account" (you copy every extra permission Ana collected).
- **Transfers:** add the new access AND remove the old.
- **Admin rights:** standard users never get local admin; solve the underlying need instead.
- **Privileged groups** (Domain Admins, Local-Admins-Workstations) - never added by the desk.

**Why group changes 'don't work' right away:** Windows reads your group memberships into a **logon token** when you sign in. Until a fresh sign-in (or `klist purge`), the PC uses the old list.""")

A("offboarding", "Accounts & access", "Onboarding and offboarding", "Accounts of people who left are a favourite way in for attackers.", """
**Onboarding:** HR creates the account (disabled). On day one: enable → role template groups → licence → temporary password (must change) → confirm they can sign in.

**Offboarding (KB0049):** disable → reset password → **revoke sessions** (otherwise phones stay signed in) → remove VPN → convert the mailbox to shared for the manager → retire company phones. Don't delete - retention rules.
**Involuntary terminations** happen while the person is in the HR meeting - access must be gone before they leave the room.""")

A("m365", "Accounts & access", "Microsoft 365: licences, sessions, mailboxes", "Most companies' email, Teams and identity live here.", """
- **Licences** - Office stops editing ('Unlicensed Product') without one. E3 for office workers, F3 for frontline staff.
- **Sign-in logs** - every sign-in: time, app, IP, location, client, MFA result. Unfamiliar location + odd client (Linux/Python) right after a phish = attacker.
- **Revoke sessions** - kills refresh tokens everywhere. Needed after a compromise or termination; a password reset alone doesn't kick out an existing session.
- **Shared mailboxes** - no licence, accessed by groups (Full Access + Send As). Automapping adds them to Outlook within an hour.
- **Inbox rules** - users make them; attackers love them (forward + delete = hide replies). Odd names like '..' are a red flag.""")

A("remote", "Endpoints", "Remote Support etiquette and tools", "You're working on someone's computer while they watch.", """
- **Ask permission** before connecting - every time. They may have patient data on screen.
- Tell them what you're doing. Don't browse their files.
- **Guided mode:** if the PC has no network you can't connect; the user types what you say and reads the output back.

**Remote Support tabs:** Overview (uptime, OS) · Command (cmd + PowerShell) · Task Manager (processes, startup apps) · Services · Printers · Storage · Apps (installed + Software Center) · Network (adapters, Wi-Fi, DHCP/static) · Events (Event Viewer) · Browser (extensions) · Files · Security (EDR scan, isolate).""")

A("software", "Endpoints", "Software: installs, requests and why 'free' is dangerous", "Software requests are daily work - and the easiest way malware gets in.", """
- **Software Center** - the company catalog: approved, licensed, safe. Install from there (users can self-serve).
- **Not in the catalog:** don't install it. Find the actual need; usually an approved app already does it. Otherwise a software request (security review, licence, approval).
- **'Free' utilities** from search results often bundle adware/browser hijackers.
- Never uninstall or disable security software (the EDR agent) - it's tamper-protected and doing so is a serious policy breach.""")

A("printing", "Endpoints", "How printing works", "Printers generate an absurd share of tickets.", """
PC → **Print Spooler** service (queues the job) → **print server** (PRINT01: shares printers, hosts drivers) → printer.
- **Others print fine to the same printer?** → the problem is the PC's queue/spooler.
- **Stuck job** that won't cancel → restart the Print Spooler.
- **Wrong printer** → default printer setting.
- **Need a printer** → add it from \\\\print01 (driver installs automatically - no admin rights).
- **Everyone at a site can't print** → the print server (Level 2).""")

A("security_basics", "Endpoints", "Endpoint security basics", "The desk sees infections first.", """
- **EDR** (Endpoint Detection and Response - 'Harbor EDR') watches processes and can **scan** and **isolate** a PC.
- **Adware/PUPs** - annoying, but browser extensions with 'read and change all data on all websites' can steal what users type.
- **Suspicious process signs:** misspelled system names (svch0st.exe), running from %TEMP% or AppData, unsigned, connecting to unknown IPs (`netstat -ano`).
- **Isolation** cuts a PC off from everything except the EDR cloud - safer than pulling the cable, because Security can still investigate.""")

A("network", "Network", "Network troubleshooting for the desk", "Network+ in practice: one PC, one command at a time.", """
**Read ipconfig like a pro**
- `Media disconnected` → no cable / Wi-Fi link (physical).
- `169.254.x.x` (APIPA) → asked DHCP for an address, nobody answered.
- `10.x.x.x` + gateway + DNS servers → addressing is fine; look higher (DNS, the app).
- `172.16.x.x` + 8.8.8.8 DNS on a laptop → it's on the **Guest** Wi-Fi.
- `(Duplicate)` → IP conflict.

**Then test in layers**
1. `ping` the default gateway (local network OK?).
2. `ping 8.8.8.8` (internet by IP).
3. `ping www.google.com` / `ping ehr` (DNS working?).
4. `nslookup name` (what does the DNS server say?).
5. `Test-NetConnection host -Port 443` (is the app's port reachable?).

**Scope:** one PC = that PC. One site = site network/DHCP. Everyone, one app = the app/DNS/server.""")

A("dns", "Network", "DNS in depth", "'It's always DNS' is a joke because it's true.", """
DNS turns names (ehr.harborpoint.local) into IP addresses.
- PCs **cache** answers for their **TTL** (time to live) - see them with `ipconfig /displaydns`.
- `ping` / browsers use the cache. `nslookup` asks the DNS server directly - comparing them finds stale caches.
- `ipconfig /flushdns` clears the cache.
- If `nslookup` is wrong too → the **record** on the DNS server is wrong (Level 2: Admin ▸ DNS). Common after server migrations.
- Internal names (harborpoint.local) only resolve on the corporate network / VPN - not on Guest Wi-Fi.""")

A("dhcp", "Network", "DHCP and APIPA", "Why PCs get 169.254 addresses.", """
**DHCP** lends each device an IP address, gateway and DNS servers for a **lease** period (here 8 hours).
- A PC that gets no answer gives itself a **169.254.x.x (APIPA)** address - it can't talk to anything.
- `ipconfig /release` + `ipconfig /renew` asks again.
- **Scope exhaustion:** every address in the pool is leased. Only devices asking for a NEW lease fail - so PCs that restart break first. Causes: too many devices, leases too long, stale leases.
- Devices needing a fixed IP get a **reservation** - never a hand-typed static IP on a client (conflicts).""")

A("gpo", "Level 2", "Group Policy, OUs and logon tokens", "How Windows settings, drives and printers get to thousands of PCs.", """
- **Active Directory** organises users and computers into **OUs** (organizational units).
- **Group Policy Objects (GPOs)** are linked to OUs and apply to everything inside them: drive maps, printers, security settings.
- A computer in the wrong OU gets the wrong policies (e.g. new builds left in **Staging**).
- `gpresult /r` shows the computer's OU and the GPOs that applied. `gpupdate /force` re-applies now.
- **Security-group targeting** (drive B: only for FS-Billing-RW) uses the user's **logon token** - new group memberships need a fresh sign-in or `klist purge`.""")

A("kerberos", "Level 2", "Kerberos and time", "Why a wrong clock breaks sign-ins.", """
On-prem Windows sign-in uses **Kerberos**: the domain controller issues time-stamped **tickets** (`klist` shows them).
- If a PC's clock is more than **5 minutes** off the DC, tickets are rejected (KRB_AP_ERR_SKEW). Shares, printers and on-prem apps fail; cloud apps (Microsoft 365) keep working.
- PCs sync time from the domain via the **Windows Time** service (W32Time). Stopped service or a dying CMOS battery → drift.
- Fix: start W32Time, `w32tm /resync`, confirm with `w32tm /query /status`.""")

A("escalation", "Level 2", "Escalation done right", "Escalating isn't failing - escalating badly is.", """
**Escalate when:** it needs rights or skills you don't have, physical work (desk-side), it's a security incident, or it's bigger than one user.
**Don't escalate** things you can fix with standard procedures - it slows the user down.

**A good escalation:**
- Right team (Desktop Support · Network · Server · Security Operations · IAM · Messaging/M365 · Application Support).
- Right priority (raise impact when many people/patient care are affected).
- Notes that answer: what, who, where, since when, how many, exact errors, what you already tried and found.
- The user is told what happens next.

**Security incidents** (phishing with credentials entered, ransomware, impersonation calls, compromised mailboxes, stolen devices) always go to **Security Operations** - after you've done the first-response steps you're allowed to do.""")

A("social", "Security", "Social engineering and vishing", "Attackers call the help desk because it works.", """
**Vishing** = voice phishing. Typical script: "I'm the CFO, I'm travelling, I'm locked out, the deal closes in an hour, reset my password and text it to my personal phone."
**Red flags:** urgency · authority · flattery or anger · requests to skip process · personal phone numbers/emails · "don't tell anyone".
**Your response:** polite, calm, immovable. Follow verification; callback to the number on file exposes it instantly. Document everything and escalate to Security - the real person is a target.
Other tricks: pretending to be IT calling a user ("I need your MFA code"), 'new employee' with no ID, a 'vendor' asking for remote access.""")

A("phishing", "Security", "Phishing response for the desk", "A fast, calm response turns a phish into a non-event.", """
1. **Thank** the reporter (they'll report again).
2. Ask: clicked? typed anything (password, MFA approval)? opened an attachment?
3. **Credentials entered** → verify → reset password → **revoke sessions** → check sign-ins for unfamiliar locations → Security Operations.
4. **Attachment opened** → EDR scan / isolate if anything ran → Security.
5. **Nothing entered** → education + let Security purge it.

**Business email compromise (BEC):** attacker inside a mailbox uses **inbox rules** to hide replies and sends fake 'new bank details' invoices. Remove the rules, reset, revoke, escalate.""")

A("ransomware", "Security", "Ransomware: first response", "The most damaging incident most companies face. The desk's first minutes matter.", """
Signs: files renamed (.locked), ransom notes, EDR critical alert, mass file changes on shares.
1. Tell the user to stop, **not power off**, and stay on the line.
2. **Isolate** with EDR immediately.
3. **P1** to Security Operations.
4. **Don't** restart, clean, delete notes, or talk to the attackers.
Why not power off? Memory holds evidence (encryption keys, how it got in). Why isolate? It stops encryption spreading to shared drives.""")

A("bitlocker", "Security", "BitLocker and device encryption", "Why a stolen encrypted laptop is a bad day, not a disaster.", """
BitLocker encrypts the whole disk; without the PC's TPM unlocking it (or the recovery key), the data is unreadable.
- **Recovery prompt** after BIOS/firmware updates or hardware changes - by design. Verify → match the **key ID** → read the 48-digit key from AD.
- Recovery key lookups are logged; never give a key without verification.
- For a stolen laptop, "it was BitLocker-encrypted" is the most important line in the incident report.""")

A("mdm", "Security", "Device management (lock, wipe, retire)", "Phones and laptops leave the building - management tools follow them.", """
- **Lock** - forces the PIN/password; harmless and reversible.
- **Wipe** - factory reset; for stolen/unrecoverable devices.
- **Retire** - removes company data and the mail profile only; personal data stays (BYOD phones, leavers).
Actions apply the next time the device is online. Always pair with password reset + revoke sessions for theft.""")

ORDER = [a["id"] for a in ARTICLES]
BY_ID = {a["id"]: a for a in ARTICLES}

COMMANDS = [
    ("ipconfig", "Show IP address, gateway, DNS. /all for details", "First command on every network ticket"),
    ("ipconfig /release + /renew", "Give up and request a DHCP address", "169.254.x.x (APIPA)"),
    ("ipconfig /flushdns", "Clear the DNS cache", "ping and nslookup disagree"),
    ("ipconfig /displaydns", "Show cached DNS answers and TTLs", "Suspect a stale answer"),
    ("ping <host>", "Is it reachable? (uses the DNS cache)", "Layer-by-layer testing"),
    ("nslookup <name>", "Ask the DNS server directly (skips the cache)", "Name resolution problems"),
    ("tracert <host>", "Show the route hop by hop", "Where does it stop?"),
    ("Test-NetConnection <host> -Port 443", "Is a specific port reachable?", "App won't connect but ping works"),
    ("netsh wlan show interfaces", "Which Wi-Fi network am I on?", "Laptop: internet yes, internal no"),
    ("net use", "List / map network drives", "Missing drive letters"),
    ("gpupdate /force", "Re-apply Group Policy now", "After OU or policy changes"),
    ("gpresult /r", "Show OU, applied GPOs, user's groups", "Drives/printers missing"),
    ("klist / klist purge", "Show / clear Kerberos tickets", "Group changes not taking effect; time skew"),
    ("whoami /groups", "Groups in the current logon token", "Is the new group active yet?"),
    ("w32tm /query /status · /resync", "Check / fix time sync", "'time difference' errors"),
    ("tasklist · taskkill /im x /f", "List / end processes", "Frozen apps"),
    ("netstat -ano", "Network connections with process IDs", "What is this PC talking to?"),
    ("sc query <svc> · net start/stop <svc>", "Service status / start / stop", "Spooler, Windows Time"),
    ("Get-Service · Restart-Service <name>", "PowerShell service control", "Same, PowerShell style"),
    ("Get-Printer · Get-PrintJob", "Printers and their queues", "Printing problems"),
    ("systeminfo", "OS, boot time, domain, logon server", "Uptime, which DC"),
    ("sfc /scannow", "Check Windows system files", "Odd Windows behaviour"),
    ("chkdsk", "Check the disk (read-only without /f)", "Disk errors - careful on failing drives"),
    ("shutdown /r /t 0", "Restart now", "Pending updates, leaks"),
]


# ------------------------------------------------------------------ drills (ungraded quiz banks)
def _q(q, options, answer, explain):
    return {"q": q, "options": options, "answer": answer, "explain": explain}


def drill(kind, rng=None):
    rng = rng or random.Random()
    if kind == "priority":
        cases = [("CareChart is down at all three clinics - no patient records anywhere.", 1, 1), ("One nurse can't sign in and has patients waiting.", 3, 1),
                 ("The Billing department's shared drive is very slow but working.", 2, 2), ("A user wants a second monitor next month.", 3, 3),
                 ("Bayside's front desk PCs have no network - patients can't be checked in.", 1, 1), ("The CFO's mouse is a bit sticky.", 3, 3),
                 ("Printing is down for all of HR; they can email PDFs meanwhile.", 2, 2), ("Ransomware note on one PC in Finance.", 1, 1),
                 ("One user's Outlook is frozen; they can use Outlook on the web.", 3, 2), ("Wi-Fi is down on one floor; wired desks still work.", 2, 2),
                 ("A doctor's laptop was stolen from her car.", 2, 1), ("Intranet news page has a typo.", 3, 3)]
        text, i, u = rng.choice(cases)
        from .desk import PRIORITY
        p = PRIORITY[(i, u)]
        return _q(f"What priority? {text}", ["P1", "P2", "P3", "P4"], f"P{p}",
                  f"Impact {i} ({['', 'many people / patient care', 'a department', 'one person'][i]}) × urgency {u} ({['', 'can’t work now', 'degraded / workaround', 'can wait'][u]}) = P{p}.")
    if kind == "command":
        cmd, what, when = rng.choice(COMMANDS)
        others = rng.sample([c for c in COMMANDS if c[0] != cmd], 3)
        opts = [cmd] + [o[0] for o in others]
        rng.shuffle(opts)
        return _q(f"Which command? → {what}", opts, cmd, f"{cmd}: {what}. Typical use: {when}.")
    if kind == "team":
        cases = [("A PC makes clicking noises; Event Viewer shows disk bad blocks.", "Desktop Support (desk-side)"),
                 ("Ten PCs at Westgate get 169.254 addresses.", "Network Team"), ("The CareChart application shows a server error for everyone.", "Application Support (CareChart)"),
                 ("A caller pretending to be an executive asked for a password reset.", "Security Operations"), ("A user's mailbox has a rule forwarding invoices to Gmail.", "Security Operations"),
                 ("PRINT01's spooler keeps crashing (3 times today) because of a driver.", "Server Team"), ("A user needs a new security group created for a project.", "Identity & Access (IAM)"),
                 ("The Exchange Online transport rules need changing for a new domain.", "Messaging / M365 Team"), ("Ransomware note on a PC.", "Security Operations")]
        text, team = rng.choice(cases)
        from .scenarios import TEAMS
        opts = [team] + rng.sample([t for t in TEAMS if t != team], 3)
        rng.shuffle(opts)
        return _q(f"Escalate to which team? {text}", opts, team, f"{team} owns this.")
    if kind == "verify":
        cases = [("Calling back the number on file in the directory", "Valid"), ("Calling back the mobile number the caller just gave you", "Not valid"),
                 ("Employee ID AND manager's name, both matching", "Valid"), ("Manager's name only", "Not valid"), ("An MFA push the user approves on their registered phone", "Valid"),
                 ("Asking the user to read you their current password", "Not valid"), ("The caller knows their own email address", "Not valid"),
                 ("The caller sounds like the person and is very senior", "Not valid")]
        text, ans = rng.choice(cases)
        return _q(f"Is this enough to verify identity for a password reset? {text}", ["Valid", "Not valid"], ans,
                  "Valid: callback to the number on file, an approved MFA push, or employee ID + manager together. Anything the caller supplies themselves, or public info alone, proves nothing.")
    if kind == "type":
        cases = [("Outlook crashes when opening attachments.", "Incident"), ("Please give Sam access to the HR drive (approved).", "Request"),
                 ("New starter Monday - set up account.", "Request"), ("The printer prints blank pages.", "Incident"), ("Install Zoom please.", "Request"),
                 ("VPN error 806 since this morning.", "Incident"), ("I need a shared mailbox for the new project.", "Request"), ("Can't sign in - account locked.", "Incident")]
        text, ans = rng.choice(cases)
        return _q(f"Incident or service request? \"{text}\"", ["Incident", "Request"], ans,
                  "Incident = something that worked is broken. Request = something new is wanted, nothing is broken.")
    if kind == "ipconfig":
        cases = [("IPv4 Address: 169.254.31.7, no default gateway", "No DHCP answer (APIPA) - renew / check DHCP"),
                 ("Media State: Media disconnected", "No physical link - cable / Wi-Fi"),
                 ("IPv4 172.16.2.81, DNS 8.8.8.8, on a company laptop", "It's on the Guest Wi-Fi"),
                 ("IPv4 10.20.10.88 (Duplicate)", "IP address conflict"),
                 ("IPv4 10.20.10.88, gateway 10.20.10.1, DNS 10.20.1.10", "Addressing is fine - look at DNS / the app")]
        text, ans = rng.choice(cases)
        opts = [c[1] for c in cases]
        rng.shuffle(opts)
        return _q(f"What does this ipconfig tell you? {text}", opts, ans, ans + ".")
    raise ValueError("Unknown drill.")


DRILLS = [("priority", "Priority matrix"), ("type", "Incident or request?"), ("verify", "Identity verification"), ("command", "Which command?"),
          ("ipconfig", "Read the ipconfig"), ("team", "Who gets the escalation?")]


def catalog():
    cats = []
    for a in ARTICLES:
        if a["cat"] not in cats:
            cats.append(a["cat"])
    return {"cats": cats, "articles": [{"id": a["id"], "cat": a["cat"], "title": a["title"]} for a in ARTICLES], "drills": DRILLS}


def article(aid):
    a = BY_ID.get(aid)
    if not a:
        raise KeyError(aid)
    return a
