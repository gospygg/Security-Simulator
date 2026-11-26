"""Field Manual - SOC Basics: what a senior analyst wants every new Tier 1 analyst to know.

Each article is light Markdown (rendered in the app): headings, lists, `code`, **bold**,
code fences, > quotes, and <details><summary>...</summary> blocks for "check yourself" answers.
"""

ARTICLES = []


def article(id, cat, title, why, body):
    ARTICLES.append({"id": id, "cat": cat, "title": title, "why": why, "body": body.strip("\n")})


# ================================================================== reading logs
article("success_vs_attempt", "Reading logs", "Attempt vs success - the #1 question",
        "An alert usually tells you someone TRIED something. Your real job is finding out whether it WORKED.",
        """
## Why this matters
Detection rules fire on attempts: many failed logins, an exploit string in a URL, a blocked connection. Attempts happen all day
and most fail. What changes the severity is **success**: a login that worked, an exploit that returned data, a connection that got through.

Logs almost never use the word "successful". Every log type has its own words for it, and learning them is the job.

## What success looks like in each log
- **Linux SSH (auth.log):** `Accepted password for ...` or `Accepted publickey for ...`, usually followed by `session opened for user ...`
- **Windows Security log:** Event ID **4624** (an account logged on). A failure is **4625**.
- **Web server (access.log):** the status code. `200` means the server answered. After an attack string, a `200` with a large response size is a bad sign. `401`/`403` mean it was refused, `404` means the thing wasn't there.
- **Firewall:** `allow`/`accept`/`permit` versus `deny`/`drop`/`block`.
- **EDR / antivirus:** "quarantined" or "blocked" (stopped) versus "detected" or "allowed" (it may have run).
- **Proxy:** `TCP_TUNNEL`/`200` (connection made) versus `TCP_DENIED`/`403` (blocked).

## The method
- 1. Find the attacker: who is making the attempts? (IP, account, host)
- 2. Look for a success **from that same attacker**. Normal users succeed all day; only the attacker's successes matter.
- 3. If there is one, note the exact time. Everything after that moment is now part of the incident.

<details><summary>Check yourself: an IP has 300 "Failed password" lines and one "Accepted password" line. Another IP has only "Accepted publickey" lines. Which one worries you?</summary>
The first. 300 failures and then a success is the classic sign of a brute-force attack that guessed a password. The second looks like a normal user logging in with an SSH key (still worth a glance if the IP is unusual).
</details>
""")

article("log_linux", "Reading logs", "Log vocabulary: Linux & SSH",
        "Where Linux keeps login records and what each line means.",
        """
## Where the logs live
- Debian / Ubuntu / Kali: `/var/log/auth.log`
- Red Hat / CentOS / Fedora: `/var/log/secure`
- On systemd machines you can also read them with `journalctl -u ssh` (or `-u sshd`)

## SSH lines you will see
- `Failed password for root from 203.0.113.5 port 52314 ssh2` - wrong password for a real account
- `Failed password for invalid user admin from ...` - wrong password AND the account doesn't exist (typical of wordlist attacks)
- `Invalid user admin from 203.0.113.5` - someone tried a username that doesn't exist
- `Accepted password for bob from ...` - **successful login with a password**
- `Accepted publickey for alice from ...` - **successful login with an SSH key**
- `pam_unix(sshd:session): session opened for user bob` - a login session started (follows an Accepted line)
- `session closed for user bob` - they logged out
- `Connection closed by authenticating user root ... [preauth]` - gave up or got cut off before logging in
- `Disconnecting: Too many authentication failures` / `maximum authentication attempts exceeded` - the server kicked them after too many tries

## Other lines worth knowing
- `sudo: bob : TTY=pts/0 ; PWD=/home/bob ; USER=root ; COMMAND=/bin/bash` - bob ran a command as root
- `useradd[...]: new user: name=backup2` - an account was created (attackers do this for persistence)
- `su: (to root) bob on pts/0` - bob switched to root
- `CRON[...]: pam_unix(cron:session): session opened for user root` - a scheduled job ran (normally noise)

## Tips
- Syslog-style timestamps (`Nov 20 10:01:02`) have **no year and no time zone**. Find out what zone the server uses before comparing with other logs.
- The number in `sshd[811]` is the process ID. Lines with the same PID usually belong to the same connection attempt.

<details><summary>Check yourself: which line proves someone actually got in - "Invalid user", "Failed password" or "session opened"?</summary>
"session opened" (together with the "Accepted ..." line before it). The other two are failures.
</details>
""")

article("log_windows", "Reading logs", "Log vocabulary: Windows Event IDs",
        "Windows records events by number. A few dozen numbers cover most SOC work - these are the ones to memorize.",
        """
## Logons (Security log)
- **4624** - an account successfully logged on
- **4625** - an account failed to log on
- **4634** / **4647** - logoff
- **4648** - a logon using explicit credentials (someone typed other credentials, e.g. `runas`)
- **4672** - special privileges assigned to a new logon (an admin-level logon)
- **4740** - an account was locked out

## Logon types (inside 4624 / 4625)
- **2** - interactive (at the keyboard)
- **3** - network (file shares, many remote tools)
- **4** - batch (scheduled tasks) · **5** - service
- **7** - unlock
- **10** - RemoteInteractive (**RDP**)
- **11** - cached credentials

A 4624 with logon type 10 from an outside IP means someone RDP'd in from the internet.

## Accounts and groups
- **4720** - a user account was created
- **4722** - an account was enabled · **4725** - disabled · **4726** - deleted
- **4724** - an attempt to reset an account's password
- **4728** / **4732** / **4756** - a member was added to a global / local / universal security group (watch for "Domain Admins" and "Administrators")

## Kerberos and NTLM (on domain controllers)
- **4768** - Kerberos ticket (TGT) requested · **4769** - service ticket requested · **4771** - Kerberos pre-authentication failed
- **4776** - NTLM credential validation

## Persistence and tampering
- **4688** - a new process was created (needs auditing turned on)
- **4697** (Security) / **7045** (System) - a service was installed
- **4698** - a scheduled task was created
- **1102** - **the Security audit log was cleared** (almost always investigate this)
- **104** (System) - a log was cleared
- **4719** - the audit policy was changed

## Sysmon and PowerShell (if installed / enabled)
- Sysmon **1** process create · **3** network connection · **11** file created · **13** registry value set · **22** DNS query
- PowerShell **4104** - script block logging: shows the actual script that ran, even when it was sent encoded

<details><summary>Check yourself: 40 x 4625 for one account, then a 4624 logon type 10. What happened?</summary>
Someone guessed the password and then logged in over RDP. Treat the account as compromised.
</details>
""")

article("log_web", "Reading logs", "Log vocabulary: web server logs",
        "How to read an access.log line and spot web attacks in it.",
        """
## Reading one line (Apache / Nginx "combined" format)
```
203.0.113.5 - - [20/Nov/2026:10:01:02 -0600] "GET /login.php?id=1 HTTP/1.1" 200 5120 "-" "sqlmap/1.8"
```
- `203.0.113.5` - who asked (client IP)
- `[20/Nov/2026:10:01:02 -0600]` - when, with time zone offset
- `"GET /login.php?id=1 HTTP/1.1"` - method, path (plus query string), protocol
- `200` - the status code the server sent back
- `5120` - response size in bytes
- `"-"` - referrer · `"sqlmap/1.8"` - user agent (the client's name for itself - easy to fake)

## Status codes
- **2xx** success - `200` OK
- **3xx** redirect - `301`, `302` (often a login page sending you somewhere)
- **4xx** the client did something wrong - `400` bad request, `401` needs login, `403` forbidden, `404` not found, `429` too many requests
- **5xx** the server broke - `500` error, `502`/`503` server or upstream down

## Attack signs
- **Scanning:** one IP, hundreds of `404`s for paths like `/admin`, `/.env`, `/wp-login.php`, `/phpmyadmin`
- **Tool user agents:** `sqlmap`, `nikto`, `nmap`, `gobuster`, `dirbuster`, `wpscan`, `curl`/`python-requests` hitting a login page
- **SQL injection:** `' OR 1=1`, `UNION SELECT`, `--`, `%27` (an encoded `'`) in the query string
- **Path traversal:** `../` or `%2e%2e%2f`, often aiming at `/etc/passwd`
- **XSS:** `<script>`, `%3Cscript%3E`, `onerror=`
- **Web shell:** requests to a new `.php`/`.aspx`/`.jsp` file in an uploads or images folder, often with `?cmd=` or `?c=`
- **Brute force:** many `POST /login` from one IP, mostly `401` or the same small response size

## Did it work?
Compare the status code and size: an attack request answered with `200` and a much **bigger** response than normal probably returned data.
An attack answered with `403`/`404`/`500` usually didn't.

<details><summary>Check yourself: "GET /uploads/img_2231.php?cmd=whoami" returned 200. What is it?</summary>
Almost certainly a web shell: a script file sitting in an uploads folder, running a command (`whoami`) for the attacker. The 200 means it ran.
</details>
""")

article("log_network", "Reading logs", "Log vocabulary: firewall, DNS & proxy",
        "Network logs show who talked to whom. These are the patterns that matter.",
        """
## Firewall
- Each line: time, action (`allow`/`deny`), source IP:port, destination IP:port, protocol
- **Denied inbound** traffic from the internet is normal background noise. Don't chase every one.
- **Allowed outbound** traffic from an internal host to a bad IP is what matters.
- One source hitting many ports on one host = port scan. One source hitting one port on many hosts = sweep.

## DNS
- Every connection usually starts with a DNS lookup, so DNS shows **what a host tried to reach**, even if it was blocked later.
- **DNS tunneling:** very long, random-looking subdomains (`a9f3k2...x8.badsite.top`), lots of `TXT` queries to one domain.
- **DGA malware:** bursts of lookups for random domains that don't exist (`NXDOMAIN` answers).
- Newly registered or odd top-level domains (`.top`, `.xyz`, `.zip`) are not proof, but they raise suspicion.

## Proxy
- Shows the full URL, user, bytes in/out and category.
- **Beaconing:** the same host contacting the same domain at a steady rhythm (every 60 s, every 5 min) is classic malware "calling home" (C2).
- **Exfiltration:** bytes **out** much larger than bytes in, especially to cloud storage or file-sharing sites, especially at night.

<details><summary>Check yourself: a workstation contacts cdn-update-sync.top every 60 seconds, all night, while nobody is logged in. What is it likely to be?</summary>
Command-and-control beaconing. Find the process making the connection (EDR) and treat the host as infected.
</details>
""")

# ================================================================== core concepts
article("triage", "Core concepts", "How to triage an alert",
        "The same steps for every alert, so you don't skip one when you're tired.",
        """
## The steps
- **1. Read the alert.** What rule fired? What exactly does it detect? Read the rule description, not just the title.
- **2. Scope it - the 5 W's.** Who (user/account), what (host, process, file), where (IP, network zone), when (first and last time), how many.
- **3. Validate.** Look at the raw events behind the alert. Is it real, or did the rule misfire?
- **4. Add context.** Is this user supposed to do this? Is this host a server or a laptop? Is the IP internal, a known partner, or on a threat-intel list?
- **5. Check for success.** Did the attempt work? (see "Attempt vs success")
- **6. Decide.** Close it (false positive / benign), handle it, or escalate.
- **7. Document.** Write down what you checked, what you found and why you decided what you did.

## Rule of thumb
If you can't explain why it's harmless, it isn't closed - it's escalated or still open.

<details><summary>Check yourself: an alert says "PowerShell with encoded command" on a domain controller. Which step tells you it's serious before you even open the events?</summary>
Context (step 4): a domain controller is one of the most critical hosts in the network, and encoded PowerShell is a common way to hide malicious commands.
</details>
""")

article("verdicts", "Core concepts", "True positive, false positive and friends",
        "The words you'll use to close every alert.",
        """
## The four outcomes
- **True positive (TP):** the alert fired and something bad really happened. → Handle or escalate.
- **False positive (FP):** the alert fired but nothing bad happened - the rule matched something harmless. → Close, and tell the detection team if it keeps happening.
- **True negative (TN):** nothing fired and nothing happened. (You never see these.)
- **False negative (FN):** something bad happened and **nothing fired**. The most dangerous one - you only find these by hunting.

## Benign true positive
The rule worked exactly as designed, but the activity was allowed: an admin running a scanner, a pentest, a scheduled backup moving lots of data.
It's not a false positive (the detection was right), it's just authorized. Confirm the authorization (change ticket, the admin's lead) before closing it.

## Why the difference matters
Calling something a false positive says "the rule is wrong, tune it". Calling it a benign true positive says "the rule is right, this case was approved". Mixing them up leads to rules being switched off that should have stayed on.

<details><summary>Check yourself: the vulnerability-scanning server runs its weekly scan and trips "port scan detected". TP, FP or benign TP?</summary>
Benign true positive - it really was a port scan, and it was authorized.
</details>
""")

article("ioc_pyramid", "Core concepts", "IOCs, IOAs and the Pyramid of Pain",
        "What indicators are, which ones are worth blocking, and why attackers shrug off some of them.",
        """
## Definitions
- **IOC (indicator of compromise):** evidence that something already happened - a file hash, a malicious IP or domain, a registry key, a file name.
- **IOA (indicator of attack):** behavior that shows an attack in progress - Office spawning PowerShell, LSASS memory being read, mass file renames.

## The Pyramid of Pain (David Bianco)
From easiest for the attacker to change (bottom) to hardest (top):
- **Hash values** - trivial: change one byte and the hash is new
- **IP addresses** - easy: rent another server
- **Domain names** - simple: register another
- **Network / host artifacts** - annoying: URL patterns, user agents, registry keys, file paths
- **Tools** - challenging: they have to find or build new tools
- **TTPs** (tactics, techniques and procedures) - tough: they have to change how they work

## What this means for you
Block the hashes, IPs and domains - it's fast and it helps. But detections built on **behavior** (TTPs) keep working after the attacker changes infrastructure.

<details><summary>Check yourself: you blocked the attacker's IP and an hour later the same attack comes from a new IP. Which level of the pyramid explains that?</summary>
IP addresses - near the bottom, cheap for the attacker to change. A detection on the behavior itself would have caught both.
</details>
""")

article("defang_tlp", "Core concepts", "Defanging and TLP",
        "How to share indicators safely, and how to label who may see them.",
        """
## Defanging
Write indicators so nobody (and no chat app, email client or ticketing system) can click or auto-open them:
- `http://evil.com/a.exe` → `hxxp://evil[.]com/a.exe`
- `203.0.113.5` → `203.0.113[.]5`
- `bad@evil.com` → `bad[@]evil[.]com`

Always defang in reports, tickets, emails and chat. Refang (undo it) only inside the tool where you're searching or blocking.

## Traffic Light Protocol (TLP 2.0)
Labels on shared information that say how far it may travel:
- **TLP:RED** - only the people in the room/meeting. Nobody else.
- **TLP:AMBER+STRICT** - only your own organization.
- **TLP:AMBER** - your organization and its clients who need to know.
- **TLP:GREEN** - your community (e.g. other companies in your sector), not public.
- **TLP:CLEAR** - anyone (this used to be called TLP:WHITE).

<details><summary>Check yourself: defang https://login-micros0ft.com/reset</summary>
`hxxps://login-micros0ft[.]com/reset`
</details>
""")

article("mitre", "Core concepts", "MITRE ATT&CK and the Kill Chain",
        "The shared language for describing what an attacker did.",
        """
## MITRE ATT&CK
A catalog of real attacker behavior. **Tactics** are the goal (the "why"), **techniques** are how they reach it, each with an ID like `T1110`.

## The 14 Enterprise tactics, roughly in attack order
- Reconnaissance → Resource Development → **Initial Access** → **Execution** → **Persistence** → Privilege Escalation → Defense Evasion
- → **Credential Access** → Discovery → **Lateral Movement** → Collection → **Command and Control** → **Exfiltration** → **Impact**

## Techniques you'll see often
- `T1566` Phishing · `T1190` Exploit Public-Facing Application · `T1078` Valid Accounts
- `T1110` Brute Force (`.001` password guessing, `.003` password spraying)
- `T1059.001` PowerShell · `T1053.005` Scheduled Task · `T1505.003` Web Shell
- `T1003.001` LSASS Memory (credential dumping) · `T1021.001` Remote Desktop Protocol
- `T1071` Application Layer Protocol (C2 over HTTP/DNS) · `T1048` Exfiltration Over Alternative Protocol
- `T1070.001` Clear Windows Event Logs · `T1562.001` Disable or Modify Tools · `T1486` Data Encrypted for Impact (ransomware)

## Lockheed Martin Cyber Kill Chain (the older 7-step model)
Reconnaissance → Weaponization → Delivery → Exploitation → Installation → Command & Control → Actions on Objectives.
The earlier you break the chain, the less damage.

<details><summary>Check yourself: an attacker adds a scheduled task that runs their malware at every logon. Tactic and technique?</summary>
Tactic: Persistence. Technique: T1053.005 Scheduled Task.
</details>
""")

article("ir_lifecycle", "Core concepts", "The incident response lifecycle",
        "The order of operations when something real is happening.",
        """
## NIST SP 800-61 phases (the model CySA+ tests)
- **1. Preparation** - playbooks, tools, logging, contacts, training (what this game is)
- **2. Detection & Analysis** - alerts, triage, scoping, deciding it's an incident
- **3. Containment, Eradication & Recovery**
  - **Containment** - stop the spread: isolate hosts, block C2, disable/reset accounts
  - **Eradication** - remove the attacker: delete persistence, reimage, patch the hole they used
  - **Recovery** - restore systems and data, watch closely for the attacker coming back
- **4. Post-Incident Activity** - lessons learned, fix the gaps, update detections and playbooks

NIST published Revision 3 in 2025, which maps incident response onto the Cybersecurity Framework 2.0 functions (Govern, Identify, Protect, Detect, Respond, Recover). The four phases above are still the easiest way to think about the order of work.

## Rules a lead will drill into you
- **Contain before you clean.** Removing malware while the attacker still has access just tells them to try harder.
- **Collect evidence before you wipe.** Once a machine is reimaged, the evidence is gone.
- **Isolate rather than power off** when you can - memory (running processes, network connections, keys) disappears at shutdown.
- **Declare early.** Escalating something that turns out small is fine. Sitting on something big is not.

<details><summary>Check yourself: you find ransomware on a laptop. Reimage it right away?</summary>
Not first. Isolate it (contain), collect evidence (memory and disk image), find how it got in and whether it spread - then reimage and restore.
</details>
""")

article("evidence", "Core concepts", "Evidence: volatility, hashing, chain of custody",
        "How to collect evidence so it's still worth something later.",
        """
## Order of volatility (RFC 3227) - collect the most fragile first
- CPU registers and cache
- Memory: running processes, network connections, routing/ARP tables
- Temporary files and swap
- Disk
- Remote logs and monitoring data
- Physical configuration and network topology
- Archives and backups

In practice for a SOC: **memory before disk**, and don't reboot or shut down a machine you might need evidence from.

## Hashing
Hash every evidence file (SHA-256) the moment you collect it, and record the hash. Hashing it again later proves nothing changed.
MD5 and SHA-1 are still seen in tools, but use SHA-256 for anything that matters.

## Chain of custody
A record of **who** had the evidence, **when**, **where** it was kept and **what** they did with it, from collection until the end.
Every hand-off is written down. A gap in the chain can make evidence useless in court or an HR case.

## Work on copies
Analyze a copy, never the original. Keep the original sealed with its hash.

<details><summary>Check yourself: why collect memory before pulling the disk?</summary>
Memory is lost when the machine powers off; the disk isn't. Memory also holds things the disk never sees - running malware, network connections, decrypted data.
</details>
""")

# ================================================================== networking
article("ports", "Networking cheat sheet", "Ports every analyst should know",
        "When a log shows a port number, you should know what normally runs there.",
        """
## Common ports
- `20/21` FTP · `22` SSH / SFTP · `23` Telnet (unencrypted - should be rare)
- `25` SMTP (mail between servers) · `465`/`587` SMTP for sending mail · `110` POP3 · `143` IMAP · `993` IMAPS · `995` POP3S
- `53` DNS · `67/68` DHCP · `123` NTP · `161/162` SNMP
- `80` HTTP · `443` HTTPS · `8080`/`8443` alternate web
- `88` Kerberos · `389` LDAP · `636` LDAPS · `135` RPC · `137-139` NetBIOS · `445` SMB (Windows file sharing)
- `1433` Microsoft SQL · `3306` MySQL · `5432` PostgreSQL
- `3389` RDP · `5985`/`5986` WinRM (PowerShell remoting)

## Things that should make you look twice
- SMB (`445`) or RDP (`3389`) reachable from, or going to, the internet
- A workstation making outbound SSH (`22`) or RDP connections
- `23` Telnet anywhere on a modern network
- `4444` - the default port for Metasploit listeners
- Web traffic on a strange high port, or non-web traffic on `443`
- DNS (`53`) going to a server that isn't your company's DNS server

<details><summary>Check yourself: a laptop opens connections to port 445 on 30 other laptops in two minutes. What might it be?</summary>
Lateral movement or worm-like spread over SMB. Isolate it and investigate.
</details>
""")

article("ip_ranges", "Networking cheat sheet", "IP ranges: internal, external, special",
        "Telling internal from external at a glance saves you on every ticket.",
        """
## Private (internal) ranges - RFC 1918
- `10.0.0.0/8` - 10.x.x.x
- `172.16.0.0/12` - 172.16.x.x to 172.31.x.x
- `192.168.0.0/16` - 192.168.x.x

These are never routed on the internet. An attack "from" one of them came from inside your network (or through a VPN).

## Special ranges
- `127.0.0.0/8` - loopback (the machine itself)
- `169.254.0.0/16` - link-local / APIPA (the machine couldn't get a DHCP address)
- `100.64.0.0/10` - carrier-grade NAT (shared ISP addresses)
- `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24` - reserved for documentation and examples. **This game uses them for "internet" addresses** so no real IP is ever involved.

## CIDR in one line
The `/number` is how many bits are fixed. `/24` = 256 addresses (last number changes), `/16` = 65,536, `/8` = about 16.7 million.

<details><summary>Check yourself: is 172.20.4.9 internal or external? What about 172.40.4.9?</summary>
172.20.4.9 is internal (inside 172.16-172.31). 172.40.4.9 is outside that range, so it's a public address.
</details>
""")

# ================================================================== the job
article("roles", "The job", "SOC roles and tiers (and who's who at Kestrel)",
        "Who does what in a SOC, and where each person in Kestrel fits.",
        """
## The tier model
Every company draws the lines a little differently, but the common model is:
- **Tier 1 - triage / alert analyst.** Watches the queue, triages alerts, closes false positives, handles simple cases, escalates the rest with good notes. **This is you.**
- **Tier 2 - incident responder / investigator.** Takes escalations, digs deeper (scoping, timelines, containment), runs the incident.
- **Tier 3 - senior analyst / threat hunter / specialist.** Hunts for attacks no alert caught, reverse-engineers malware, does forensics, builds and tunes detections.
- **SOC lead / SOC manager.** Runs the team and the shifts, sets priorities, reviews work. Not usually a tier - the person the tiers report to.

## Teams that sit beside the tiers
- **Incident response (IR / CSIRT).** In some companies IR *is* Tier 2-3. In others it's a separate team the SOC hands confirmed incidents to.
- **Threat intelligence (CTI).** Researches attackers, tracks IOCs and campaigns, enriches alerts. Supports every tier rather than being "Tier 3".
- **Detection engineering.** Writes and tunes the rules that create the alerts.
- **CISO.** The executive responsible for security overall; gets briefed on serious incidents.

## Who's who at Kestrel
- **You** - Tier 1 analyst.
- **Maya Torres, SOC Lead** - your manager. Assigns tickets, reviews your work. Escalate to her for SOC decisions, questions, and anything you're unsure about.
- **Sam Okoro, Incident Response Manager** - IR. Kestrel is small, so her team plays the Tier 2/Tier 3 role: confirmed or likely compromises get escalated to her.
- **Leo Park, Threat Intelligence Analyst** - CTI. Send him indicators to research and share.
- **Diane Webb, CISO** - the executive. You rarely contact her directly; she gets executive briefs.

So: Tier 1 is you, escalations for real incidents go to IR (Sam), intel goes to CTI (Leo), and the SOC lead (Maya) runs the SOC itself.

<details><summary>Check yourself: you confirm a host is infected and talking to a C2 server. Who gets the escalation at Kestrel?</summary>
Sam (Incident Response) - it's a confirmed compromise. Send the indicators to Leo too, and Maya will see it in the queue.
</details>
""")

article("phishing", "The job", "Analyzing a phishing email",
        "Phishing is the most common ticket a new analyst gets. A repeatable checklist.",
        """
## Never
Don't click links or open attachments on your own machine. Use a sandbox, and copy URLs as defanged text.

## Headers
- **From** (what the user sees) vs **Reply-To** (where replies go) vs **Return-Path** (where bounces go). Mismatches are a red flag.
- **Display-name spoofing:** `"IT Helpdesk" <random123@gmail.com>`
- **Look-alike domains:** `micros0ft.com`, `rnicrosoft.com` (r+n looks like m), `paypal-security.com`
- **Authentication results:** `spf=fail`, `dkim=fail`, `dmarc=fail` mean the sender isn't who they claim to be (a `pass` doesn't prove it's safe - attackers send from their own domains)

## Body
- Urgency or fear: "account suspended", "invoice overdue", "CEO needs gift cards"
- Links: does the text match where it actually goes? Login pages on odd domains = credential harvesting
- Attachments to treat as dangerous: macro Office files (`.docm`, `.xlsm`), `.iso`, `.img`, `.lnk`, `.html`/`.htm`, `.js`, `.vbs`, password-protected `.zip`

## Scope it
- Who else received it? (search the mail gateway by sender, subject, link)
- Did anyone click? (proxy logs for the link) Did anyone enter a password? (sign-in logs after the click)
- If someone entered credentials: reset password, revoke sessions, check MFA and mailbox rules

<details><summary>Check yourself: the email passed SPF and DKIM. Is it safe?</summary>
Not necessarily. Passing only proves the email really came from the domain it says - and attackers register their own domains that pass perfectly.
</details>
""")

article("documentation", "The job", "Writing it down: notes, tickets, timelines",
        "If it isn't written down, it didn't happen. Good notes are what separates a good analyst.",
        """
## Write as you go, not at the end
Keep notes while you work. You'll forget the exact time you saw something, and the next shift needs to pick up where you left off.

## What a good note has
- **Timestamps**, with time zone (UTC is safest)
- **What you checked** - including what came back empty ("no logons from that IP after 10:04")
- **What you found**, with the evidence (log line, event ID, hash)
- **What you did** (isolated WS01 at 10:12) and **why**
- **Your decision** and the reasoning behind it

## Writing style
- Facts first, opinions labeled as opinions ("likely", "appears")
- Short sentences. Someone might read it at 3 AM, or in court
- Defang every indicator
- Write for a reader who wasn't there

> Bad: "Looked at logs, seems fine, closed."
> Good: "Reviewed auth.log 09:00-11:00 UTC. 412 failed logins from 203.0.113[.]5, no successful logins from that IP. Blocked at FW01 10:15 UTC. Closed as true positive, attempt failed."

<details><summary>Check yourself: why write down the checks that found nothing?</summary>
So nobody repeats them, and so your conclusion is backed up. "Nothing found" only means something if you say where you looked.
</details>
""")

article("escalation", "The job", "When and how to escalate",
        "Escalating isn't failing. Sitting on something you should have escalated is.",
        """
## Escalate when
- Compromise is **confirmed** (an attacker got in, malware ran)
- A **privileged** account or critical system is involved (domain admin, domain controller, servers holding customer data)
- There are signs of **spread** (lateral movement) or **data leaving** (exfiltration)
- The fix needs authority you don't have (taking a server offline, contacting a customer)
- You're unsure and it could be serious. "I'm not sure, here's what I have" is a good escalation

## A good escalation says
- **What** happened and how sure you are
- **When** it started and whether it's ongoing
- **Where**: which hosts, accounts, IPs
- **Evidence**: the key log lines or alerts
- **What you've already done** (and what you haven't)
- **What you need** from them

## Don't
- Escalate with only "something weird on WS01"
- Wait until you've got everything figured out - escalate early, keep investigating, send updates

<details><summary>Check yourself: you see a successful login to a domain admin account from an IP that has never been seen before, at 3 AM. Close, watch, or escalate?</summary>
Escalate now. Privileged account + unknown source + odd hour. It may turn out to be an admin on a trip, but that's for the next tier to confirm quickly.
</details>
""")

article("mistakes", "The job", "Common new-analyst mistakes",
        "What senior analysts see new hires do - so you can skip them.",
        """
## Investigation
- **Closing an alert by its title** without looking at the raw events
- **Stopping at the attempt** and never checking for a success
- **Trusting one source** - confirm in a second log when you can
- **Ignoring time zones** - two logs one hour apart may be the same moment
- **Tunnel vision** - finding one bad thing and not asking what else that attacker touched

## Handling
- **Reimaging or deleting** before evidence is collected
- **Powering off** a machine you could have isolated
- **Tipping off the attacker** - e.g. emailing a compromised mailbox about the investigation, or blocking one IP before you know their others
- **Running suspicious files** or opening links on your own workstation
- **Pasting live (un-defanged) IOCs** into chat and tickets

## Habits
- **Not writing things down** until the end
- **Not asking for help** - leads would much rather answer a question than clean up a guess
- **Alert fatigue** - the 50th identical alert can be the real one. If a rule is noisy, report it so it gets tuned, don't just click through

<details><summary>Check yourself: which of these is the most common reason a real attack gets missed?</summary>
Closing alerts by title without checking the details (often because of alert fatigue). The attempt looked like all the others - but that one succeeded.
</details>
""")

article("tools", "The job", "The SOC toolbox: what each tool is for",
        "The names you'll hear on day one, in one place.",
        """
- **SIEM** (e.g. Splunk, Microsoft Sentinel, Elastic, QRadar) - collects logs from everything, searches them, runs detection rules, raises alerts. The game's SIEM uses a simplified Splunk-style search.
- **EDR** (e.g. Microsoft Defender for Endpoint, CrowdStrike, SentinelOne) - agent on each computer: sees processes, files, connections; can isolate a host or kill a process.
- **SOAR** - automation: runs playbook steps (enrich an IP, block, open a ticket) without a human clicking each one.
- **Firewall / IDS / IPS** - allow/block traffic; IDS alerts on suspicious traffic, IPS also blocks it.
- **Proxy / secure web gateway** - sees and filters web traffic from users.
- **Email gateway** - filters incoming mail; where you search for who else got a phishing email.
- **Sandbox** - a safe machine to detonate a suspicious file or URL and watch what it does.
- **Threat intelligence** - reputation lookups for IPs, domains, hashes (for example VirusTotal, AbuseIPDB, URLhaus) and feeds from vendors and sharing groups.
- **Ticketing / case management** - where every alert and investigation is tracked and documented.
- **Vulnerability scanner** (e.g. Nessus, Qualys, OpenVAS) - finds missing patches and misconfigurations; a big part of CySA+.

<details><summary>Check yourself: you need to stop an infected laptop from talking to anything on the network but keep it running. Which tool?</summary>
EDR - its host isolation cuts the network (except to the EDR console) while the machine stays on for evidence.
</details>
""")

BY_ID = {a["id"]: a for a in ARTICLES}
CATS = []
for _a in ARTICLES:
    if _a["cat"] not in CATS:
        CATS.append(_a["cat"])
