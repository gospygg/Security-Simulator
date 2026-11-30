### 127.0.0.1
aliases: localhost, loopback address
The address every computer uses to talk to itself. Security Simulator listens only on 127.0.0.1, so no other device on your network can reach it.

### Active Directory
aliases: AD
case: yes
Microsoft's directory service for Windows networks. It stores user accounts, computers and groups, and controls who can sign in where. The Help Desk mode's Directory page imitates it.

### AI model
aliases: model, models
The file of learned knowledge that an AI program uses to write answers. Bigger models usually answer better but need more graphics memory and time. Security Simulator's mentors use a model run by [[Ollama]].

### AI mentor
aliases: mentor, mentors
The coaching character in each mode, answered by the [[Built-in AI]], by [[Ollama]] or by the [[Offline guide]] - all on your PC. It sees what's on your screen and teaches you the process step by step instead of handing out answers. See [The AI mentor](#gs-mentor).

### Built-in AI
aliases: built-in mentor, built in AI
A small [[AI model]] the game downloads once into its own folder and runs with [[llama.cpp]], with no Ollama and no internet afterwards. See [The built-in AI](#gs-builtin-ai).

### Autopsy
A free digital forensics program for examining disk images. The Digital Forensics mode imitates its layout and can open its evidence in the real Autopsy.

### Bash
The command shell used on Linux and macOS, and the scripting language that goes with it. Script Lab runs Bash scripts.

### Batch file
aliases: .bat, batch files
A Windows file ending in `.bat` that runs a list of commands when you double-click it. `start.bat`, `selftest.bat` and `Push to GitHub.bat` are batch files.

### Challenge
case: yes
aliases: challenges
The timed part of each mode, split into [[Tier|tiers]] that unlock in order. See [How every mode is organized](#gs-modes).

### CompTIA CySA+
aliases: CySA+, Cybersecurity Analyst
CompTIA's intermediate Cybersecurity Analyst certification. The current version is exam CS0-004. The Exam Prep mode is built around it.

### CS0-004
case: yes
The exam code for the current version of CompTIA CySA+. It has four domains: Security Operations, Vulnerability Management, Incident Response and Management, and Reporting and Communication.

### CSV
case: yes
Comma-separated values: a plain-text table where each line is a row and commas separate the columns. Spreadsheets can open it, and scripts can read it easily.

### Disk image
aliases: disk images, forensic image
An exact, bit-for-bit copy of a storage device, saved as a file. Investigators examine the image instead of the original so the evidence never changes.

### Drill
aliases: drills
A short quick-fire practice round that doesn't need a mission or session open.

### Exploit
aliases: exploits, exploited
Code or a technique that takes advantage of a vulnerability to make a system do something it shouldn't.

### Free Roam
case: yes
The endless, randomly generated part of each mode. It has no timer and adjusts its difficulty to your [[Rating|rating]].

### Git
case: yes
A program that tracks changes to files over time. `Push to GitHub.bat` uses it to upload the game to GitHub.

### GitHub
case: yes
A website that stores Git repositories online. Security Simulator's code can be backed up to your repository there.

### .gitignore
aliases: gitignore
A file listing what Git must never upload. Security Simulator's lists the `save`, `ollama` and `apps` folders.

### GPU
case: yes
aliases: graphics memory, graphics card
The graphics card. AI models run fastest on it, and the size of its memory decides which [[AI model]] you can use.

### Hint
aliases: hints
A clue you can ask for on a graded question. Each hint costs a few points.

### Incident response
aliases: IR
The organized way a team handles a security incident: prepare, detect and analyze, contain, eradicate, recover, and learn lessons afterwards.

### JSON
case: yes
JavaScript Object Notation: a plain-text format for structured data, with names and values in curly braces. Many logs and tools use it.

### Kestrel Logistics
aliases: Kestrel
The fictional Gulf Coast trucking and warehousing company where most of the game takes place.

### Log file
aliases: log files, logs
A file where a program or device records what happened and when. Security work is largely reading logs.

### Malware
Malicious software: viruses, ransomware, remote-access trojans and so on. The game's "malware" is harmless training text.

### Microsoft 365
aliases: M365
case: yes
Microsoft's cloud e-mail, Teams and Office service. The Help Desk mode has an imitation admin center for it.

### Mock exam
aliases: mock exams
A full practice exam under real exam conditions. Exam Prep's has 85 items in 165 minutes.

### Mode
aliases: modes
One of Security Simulator's training areas, each with its own tab, progress, mentor and notes.

### Night Shift
case: yes
An earlier CySA+ practice app. It can run at the same time as Security Simulator because they use different ports.

### Notes
case: yes
Each mode's own notepad, saved automatically as you type. See [Notes](#gs-notes).

### Ollama
A free program that runs AI models on your own PC. Security Simulator uses it for the [[AI mentor]]. See [Setting up Ollama](#gs-ollama).

### PBQ
case: yes
aliases: PBQs, performance-based question, performance-based questions
A performance-based question: a hands-on exam task such as dragging items into place, reading a log, or typing a command, scored part by part.

### Phishing
A fake message, usually e-mail, that tricks people into clicking a link, opening an attachment or giving away a password.

### Port
aliases: ports
A numbered door on a computer that a network program listens on. Security Simulator uses port 8766.

### PowerShell
case: yes
Microsoft's command shell and scripting language for Windows. Script Lab runs PowerShell scripts.

### Python
case: yes
The programming language Security Simulator is written in. You need Python 3.9 or newer to run the game. [Python Academy](#academy) teaches it from zero, and Script Lab puts it to work.

### Rank
aliases: ranks
Your title in a mode, which rises as you earn XP there.

### Rating
aliases: ratings
Your Free Roam level in a mode. It rises when you do well and falls when you struggle, and decides how hard the next piece of work is.

### Real tool mode
aliases: Real tool, Real tools
Options in Packet Lab and Digital Forensics that open the mission's evidence in the real Wireshark or Autopsy. See [Real tools](#gs-realtools).

### Repository
aliases: repo
A project folder tracked by Git, including its full history. GitHub stores repositories online.

### Reveal
case: yes
Shows the answer to a question for no points. Not available in Challenge.

### Self-test
aliases: selftest
A check of every mode and the manual, run with `selftest.bat`. It should end with ALL PASSED. See [The self-test](#gs-selftest).

### SIEM
case: yes
Security Information and Event Management: a system that collects logs from everywhere, lets analysts search them, and raises alerts. The SOC mode's main screen is a SIEM.

### SOC
case: yes
aliases: Security Operations Center
A Security Operations Center: the team that watches an organization's systems around the clock, triages alerts and responds to attacks.

### Story
case: yes
aliases: Story mode
The missions in each mode that take you from beginner to expert, in order. See [How every mode is organized](#gs-modes).

### Tabletop exercise
aliases: tabletop, tabletop exercises
A discussion-based practice run of an incident, where the team talks through what they would do. The Incident Response mode simulates one.

### Tier
aliases: tiers
One level of a mode's Challenge. Each tier unlocks the next when you score well enough.

### Vulnerability
aliases: vulnerabilities
A weakness in software, configuration or process that an attacker could use.

### Wireshark
The best-known free program for capturing and reading network traffic. The Packet Lab imitates it and can open its captures in the real Wireshark.

### XP
case: yes
Experience points, earned by finishing work in a mode. XP raises your rank and adds to your total on the Stats page.

### Alert
aliases: alerts
A notice created when a detection rule matches something in the logs. An alert is a question ("is this bad?"), not an answer. In the SOC they arrive in Incident Review.

### ARP spoofing
aliases: ARP poisoning
A local-network attack where a machine falsely claims to own another machine's IP address (often the gateway's), so traffic is sent to it instead.

### Asset
aliases: assets
A computer, server or device the company owns and protects. Each has an owner, a role and a criticality.

### Base64
A way of writing any data using only letters, digits, `+` and `/`. It is encoding, not encryption: anyone can decode it. Attackers use it to hide commands.

### Beaconing
aliases: beacon, beacons
Malware "calling home" to its command-and-control server at regular intervals. In logs it shows up as connections to the same place, evenly spaced in time.

### Benign true positive
aliases: benign true positives, BTP
An alert about something that really happened but was expected or authorized, such as a planned vulnerability scan.

### Brute force
aliases: brute-force
Guessing passwords for one account by trying many of them, quickly. Shows up as a burst of failed logins for the same user.

### C2
aliases: command and control, command-and-control, C2 server
Command and control: the attacker's server that infected machines contact to receive orders and send stolen data.

### Case
aliases: cases
In the SOC, one investigation that groups related alerts with a timeline and notes. See [Investigations](#soc-cases).

### Change Calendar
aliases: change calendar
The list of approved, planned work - changes, scans, travel. Activity that's on it is usually a benign true positive.

### Containment
aliases: contain, contained
Stopping an attack from spreading or doing more damage - isolating a host, blocking an address, disabling an account - before it is fully removed.

### Criticality
How bad it would be for the business if an asset were compromised or went offline.

### CyberChef
A free web tool for decoding, decrypting and analyzing data. The SOC's Decoder page does the most common CyberChef jobs.

### Defang
aliases: defanged, defanging, refang
Changing an indicator so it can't be clicked or run by accident - `http://evil.top` becomes `hxxp://evil[.]top`.

### Detection rule
aliases: detection rules, detection, detections, rule, rules
A saved search that creates an alert whenever it matches. Writing and tuning them is detection engineering.

### Display filter
aliases: display filters
A Wireshark filter that chooses which captured packets are shown, such as `http.request` or `ip.addr == 10.0.0.5`. Different from a capture filter, which decides what is recorded in the first place.

### Disposition
aliases: dispositions
Your decision about what an alert really is: true positive (escalated or handled), benign true positive, or false positive.

### DNS
case: yes
The Domain Name System: the internet's phone book that turns names like `example.com` into IP addresses. Attackers can also hide data inside DNS questions (DNS tunneling).

### Drilldown
aliases: drilldown search
A search that shows the raw events behind an alert. Always look at them before you decide.

### dumpcap
case: yes
Wireshark's command-line capture engine. Packet Lab's "Capture for me" uses it.

### EDR
case: yes
Endpoint Detection and Response: security software on each computer that records process starts, file changes and network connections, and can isolate the machine.

### Entity
aliases: entities
Any one thing an alert is about: an IP address, host, user, domain or file. Investigations move by pivoting from entity to entity.

### Eradication
aliases: eradicate
Removing the attacker completely: deleting persistence, cleaning or rebuilding hosts, and closing the way they got in.

### Escalate
aliases: escalation, escalating, escalated
Handing an alert to the next level - in Kestrel's SOC, to Incident Response - because it is real and needs more than Tier 1 can do.

### Event
aliases: events
One record in a log: one login, one web request, one process start. A search returns events.

### Exfiltration
aliases: exfil
Stealing data by sending it out of the network.

### False positive
aliases: false positives, FP
An alert where the rule fired on something it shouldn't have. The rule needs tuning.

### Field
aliases: fields
A named piece of an event, like `user`, `src_ip` or `action`. Searching by field (`action=failure`) is how you narrow results down.

### Firewall
aliases: firewalls
A device that allows or blocks network connections according to rules. Kestrel's is FW01; its log is `index=firewall`.

### Handoff
aliases: shift handoff
The note one analyst leaves the next at the end of a shift: every open alert, its status, and what to do next.

### Hypothesis
In threat hunting, the specific idea you set out to prove or disprove - for example "a workstation is beaconing to a new domain every 60 seconds".

### Identity
aliases: identities
A user or service account, with who it belongs to and what it's allowed to do.

### Impossible travel
A sign-in from two places too far apart to travel between in the time between them. Often a stolen password - but sometimes a VPN or a real trip.

### Incident report
aliases: incident reports
The written record of an incident: what happened, the scope, the indicators, the actions taken and recommendations.

### Index
aliases: indexes
In the SIEM, the collection a log source is stored in. `index=linux` searches the Linux logs.

### IOC
case: yes
aliases: IOCs, indicator of compromise, indicators of compromise, indicator, indicators
A piece of evidence that points to an attack: an attacker's IP address, domain, file hash or account.

### Isolate
aliases: isolation, isolated
Cutting a computer off the network (usually with EDR) so an attacker can't use it, while keeping it running for evidence.

### Kerberoasting
Requesting Kerberos service tickets for service accounts so their passwords can be cracked offline.

### Kill Chain
aliases: Cyber Kill Chain
Lockheed Martin's seven stages of an attack, from reconnaissance to actions on objectives. Breaking any link stops the attack.

### Lateral movement
Moving from one compromised computer to others inside the network.

### MFA
case: yes
Multi-factor authentication: a second proof of identity, like a code or a phone prompt, on top of a password.

### MITRE ATT&CK
aliases: ATT&CK
A public catalog of how real attackers operate, organized as tactics (the goal) and techniques (how). Each technique has an ID like T1059.

### Npcap
The Windows packet capture driver installed with Wireshark. Needed to capture live traffic.

### pcap
case: yes
aliases: .pcap, pcapng, .pcapng, capture file, capture
A file of recorded network packets, as saved by Wireshark.

### Packet
aliases: packets
One small chunk of data sent over a network, with headers saying where it's from, where it's going and what kind it is.

### Password spraying
aliases: spray, spraying
Trying one or two common passwords against many accounts, slowly, to avoid lockouts.

### Persistence
How an attacker makes sure their access survives a reboot: a scheduled task, a new service, a startup entry or a web shell.

### Pivot
aliases: pivoting, pivots
Moving an investigation from one entity to the next - from an IP to the user it logged in as, to that user's other hosts.

### Playbook
aliases: playbooks
A written plan for handling one kind of incident: who does what, in what order. A runbook gives the detailed steps.

### Proxy
aliases: web proxy, intercepting proxy
A program that sits between a browser and the web and passes traffic along. A company **web proxy** logs staff browsing (`index=proxy` in the SOC). A tester's **intercepting proxy**, like Burp Suite or AppSec's Proxy, lets you see, pause and change every request.

### Pyramid of Pain
David Bianco's model of indicators ranked by how much it hurts an attacker when you block them: hashes are easy to change, TTPs are not.

### Reimage
aliases: reimaging
Wiping a computer and reinstalling it from a clean image.

### Runbook
aliases: runbooks
The detailed, step-by-step instructions for one phase of a playbook.

### Severity
The urgency of an alert: low, medium, high or critical (P4 to P1).

### SLA
case: yes
Service level agreement: the time allowed to acknowledge or resolve something. In SOC Challenges every alert has an SLA clock.

### Sourcetype
The format of a log, which tells the SIEM how to split it into fields.

### SPL
case: yes
Search Processing Language: the search language of Splunk. The SOC's Search page uses a simplified version.

### Splunk
A widely used commercial SIEM. The SOC mode's SIEM is modeled on it.

### Threat hunting
aliases: hunting, hunt, hunts
Searching proactively for attackers that no alert has caught, starting from a hypothesis.

### Threat intelligence
aliases: threat intel, intel
Information about attackers - their infrastructure, tools and methods - used to detect and stop them.

### TLP
case: yes
Traffic Light Protocol: labels (RED, AMBER, GREEN, CLEAR) that say how widely a piece of threat intelligence may be shared.

### Triage
aliases: triaged, triaging
Deciding what an alert really is and how urgent it is, so it gets the right response.

### True positive
aliases: true positives, TP
An alert about something malicious that really happened.

### TTP
case: yes
aliases: TTPs
Tactics, techniques and procedures: how an attacker works. Hard for them to change, so valuable to detect.

### UTC
case: yes
Coordinated Universal Time: the single clock time zone used in logs so events from everywhere line up.

### Web shell
aliases: web shells
A malicious script uploaded to a web server that lets an attacker run commands through a web browser.

### WHOIS
case: yes
aliases: reverse WHOIS
The public registration record of a domain: who registered it, when and through which registrar.

### YARA
case: yes
A rule language for recognizing files - especially malware families - by the strings and bytes in them.

### Command-line argument
aliases: command-line arguments, arguments, argument
A value typed after a script's name when you run it, such as `python count.py auth.log 10`. The script reads it instead of having the value written into the code.

### Exit code
aliases: exit codes
The number a program hands back when it finishes. 0 means success; anything else usually means an error.

### Git Bash
The Bash shell that comes with Git for Windows. Script Lab uses it to run Bash scripts on Windows.

### Hash
aliases: hashes, hashing, file hash, SHA-256
A fixed-length fingerprint of a file, worked out from its contents. Change one byte and the hash changes completely, so hashes identify files and prove evidence hasn't been altered. SHA-256 is the most common kind.

### Hidden test
aliases: hidden tests
In Script Lab, a test that runs your script on different data from the sample you can see, so a script that only prints the sample's answer fails.

### Kali Linux
aliases: Kali
A Linux distribution built for security testing, full of security tools. Script Lab can run your scripts on your own Kali virtual machine over SSH.

### Regular expression
aliases: regular expressions, regex, regexes
A pattern for matching text, such as `\d+\.\d+\.\d+\.\d+` for something shaped like an IP address. Used to find and pull values out of log lines.

### SSH
case: yes
Secure Shell: an encrypted way to log in to another computer and run commands on it. Also a favorite target of brute-force attacks.

### Standard output
aliases: stdout, standard error, stderr, error stream
Where a program's normal output goes (standard output) and where its error messages go (standard error). Script Lab checks standard output and shows standard error in the Errors tab.

### Traceback
aliases: tracebacks
Python's error report: the chain of lines that led to the error, with the error itself on the last line. Read it from the bottom up.

### WSL
case: yes
Windows Subsystem for Linux: a way to run Linux inside Windows. Script Lab doesn't use it - it uses Git Bash.

### Allowlist
aliases: allowlists, allow-list
Input validation that accepts only values known to be good (for example "digits only, 1-6 long") and rejects everything else. Safer than trying to list every bad value.

### Burp Suite
The most widely used web application testing proxy. AppSec's Proxy works the same way.

### Command injection
aliases: OS command injection
An attack where input is passed to a system command, letting the attacker add commands of their own (for example `127.0.0.1; whoami`).

### Cookie
aliases: cookies
A small value a website stores in your browser and sends back with every request - often the session ID that keeps you signed in.

### CSRF
case: yes
aliases: cross-site request forgery
Cross-site request forgery: a page on another site makes your browser send a request to a site you're signed in to, using your cookies, without you knowing.

### CWE
case: yes
Common Weakness Enumeration: a numbered catalog of kinds of software weakness, such as CWE-89 for SQL injection.

### DAST
case: yes
Dynamic application security testing: testing a running application by sending it requests, as a scanner does.

### Flag
aliases: flags
In security training, a secret value (here `FLAG{...}`) hidden in a system. Finding it proves you got in.

### HTTP
case: yes
aliases: HTTPS
The language browsers and web servers use: a request (method, path, headers, body) and a response (status code, headers, body). HTTPS is the same thing encrypted.

### HTTP status code
aliases: status code, status codes
The number at the start of a web response: 200 OK, 302 redirect, 403 forbidden, 404 not found, 500 server error.

### IDOR
case: yes
aliases: insecure direct object reference, BOLA, broken object level authorization
Insecure direct object reference: changing an ID in a request (like `?id=12` to `?id=13`) shows someone else's data because the server never checks it's yours.

### JWT
case: yes
aliases: JWTs, JSON Web Token
JSON Web Token: a signed token that carries who you are, often used by APIs. If the signature isn't checked properly - or the secret is weak - it can be forged.

### Open redirect
A page that sends visitors on to any address given in a parameter, so attackers can make a trusted link lead to their own site.

### Output encoding
Changing characters like `<` and `"` into safe forms (`&lt;`, `&quot;`) when data is put into a page, so the browser shows them instead of running them. The fix for XSS.

### OWASP Top 10
aliases: OWASP
The Open Worldwide Application Security Project's list of the ten most important web application security risks.

### Parameterized query
aliases: parameterized queries, prepared statement, prepared statements
A database query where user input is passed separately from the SQL, so it can never change the query. The fix for SQL injection.

### Path traversal
aliases: directory traversal
Using `../` in a file name to climb out of the intended folder and read other files on the server.

### Payload
aliases: payloads
The input an attacker sends to trigger a weakness, such as `' OR 1=1--`.

### SAST
case: yes
Static application security testing: finding weaknesses by reading source code, by hand or with a tool.

### Session
aliases: sessions, session ID
The server's memory that you're signed in, usually tied to a random ID in a cookie. A predictable or stolen session ID lets someone else be you.

### SQL injection
aliases: SQLi
An attack where input is pasted into a database query, letting the attacker change the query - to log in without a password or read other people's data.

### SSRF
case: yes
aliases: server-side request forgery
Server-side request forgery: tricking a server into fetching a URL the attacker chooses, often an internal address the attacker couldn't reach directly.

### XSS
case: yes
aliases: cross-site scripting
Cross-site scripting: getting a website to include the attacker's script in a page, where it runs in other visitors' browsers.

### APIPA
case: yes
aliases: 169.254
Automatic Private IP Addressing: when a Windows PC gets no answer from DHCP it gives itself a 169.254.x.x address. It can't reach anything with it - the sign of a DHCP or cable problem.

### BEC
case: yes
aliases: business email compromise, business e-mail compromise
Business email compromise: an attacker takes over a real mailbox and uses it - often with hidden inbox rules or forwarding - to send fake invoices or payment changes.

### BitLocker
Windows drive encryption. If a PC can't confirm it's safe at start-up it asks for a 48-digit recovery key, which the desk looks up in Active Directory after verifying the user and the key ID.

### DHCP
case: yes
Dynamic Host Configuration Protocol: the service that hands each device an IP address, gateway and DNS servers when it joins the network. A scope is the range of addresses it can give out.

### Default gateway
aliases: gateway
The router a device sends traffic to when the destination isn't on its own network. If you can't ping the gateway, nothing beyond it will work.

### Entra ID
aliases: Azure AD, Azure Active Directory
Microsoft's cloud identity service behind Microsoft 365: accounts, sign-ins, MFA and licenses.

### Group Policy
aliases: GPO, GPOs, Group Policy Object
Settings that Active Directory pushes to computers and users - mapped drives, printers, security settings - according to the OU they're in. `gpupdate /force` applies them now.

### Identity verification
aliases: verify identity, verifying identity
Proving a caller is who they say they are before changing their access - for example a callback on the number on file. Never by asking for their password.


### Incident
aliases: incidents
Something that has gone wrong and needs a response. In ITIL (the service desk), something broken or degraded - "I can't print" - as opposed to a service request. In security, an attack or breach being handled.

### ipconfig
case: yes
The Windows command that shows a computer's IP address, gateway and DNS servers. `/all` shows everything, `/release` and `/renew` get a new DHCP address, `/flushdns` clears the DNS cache.

### ITIL
case: yes
A widely used framework of IT service management practices: incidents, requests, priority, change and more.

### Kerberos
The sign-in system Windows domains use. It hands out time-stamped tickets, so a PC whose clock is more than about five minutes out can't get them.

### Least privilege
Giving people only the access they need for their job, and nothing more.

### Lockout
aliases: locked out, account lockout
An account automatically locked after too many wrong passwords, to stop guessing. An old password saved on a phone can keep locking it.

### OU
case: yes
aliases: OUs, organizational unit
Organizational unit: a folder in Active Directory that holds users or computers. Group Policy is applied by OU.

### Priority
P1 (most urgent) to P4. On the service desk it's worked out from **impact** (how many people or how much of the business is affected) and **urgency** (how soon it must be fixed). It decides what gets worked first and how fast.

### Print Spooler
aliases: spooler
The Windows service that queues and sends print jobs. When it stops or jams, nothing prints.

### Ransomware
Malware that encrypts files and demands payment. First response: isolate the machine immediately.

### Remote support
aliases: remote control
Connecting to a user's PC to see and control it - always with their permission.

### Service desk
aliases: help desk
The single point of contact for IT problems and requests: answer, record, fix or escalate.

### Service request
aliases: service requests
In ITIL, a request for something new or standard - access, software, equipment - as opposed to an incident.

### Shared mailbox
aliases: shared mailboxes
A mailbox several people use, such as billing@. It has no license and no password; people get access through a group.

### Social engineering
Manipulating people - by phone, e-mail or in person - into giving access or information.

### Ticket
aliases: tickets
The record of one incident or request: who, what, what was done, and the outcome.


### Vishing
Voice phishing: social engineering over the phone, such as a caller pretending to be an executive who needs a password reset now.

### Attack surface
Everything an attacker could try to reach: every internet-facing system, open port, account and application.

### Back-port
aliases: back-ported, backported, back-ports
When a vendor (like Red Hat) fixes a security flaw in an older version instead of moving to the new version. The version number looks vulnerable to a scanner, but it isn't - a classic false positive.

### CAB
case: yes
aliases: Change Advisory Board
Change Advisory Board: the group that reviews and approves planned changes before they're made.

### Change management
aliases: change request, change requests
The process for making changes safely: request, risk and rollback plan, approval, a scheduled window, and verification afterwards.

### Compensating control
aliases: compensating controls
A different safeguard that reduces a risk you can't fix directly - a firewall rule, network isolation, extra monitoring.

### CPE
case: yes
Common Platform Enumeration: a standard name for a product and version, used to match vulnerabilities to software.

### Credentialed scan
aliases: credentialed scans, authenticated scan
A vulnerability scan that logs in to each host and reads what's installed. Far more accurate than a network scan, and finds local flaws.

### CVE
case: yes
aliases: CVEs
Common Vulnerabilities and Exposures: the public ID for a specific vulnerability, like CVE-2021-44228 (Log4Shell).

### CVSS
case: yes
Common Vulnerability Scoring System: a 0-10 score for how severe a vulnerability is, worked out from metrics such as attack vector and impact. Version 3.1 is the one most scanners use.

### EPSS
case: yes
Exploit Prediction Scoring System: the estimated chance that a vulnerability will be exploited in the next 30 days.

### False negative
aliases: false negatives
A real problem that a tool fails to report - for example, a scan that couldn't log in and so never checked a host's installed software.

### KEV
case: yes
aliases: CISA KEV, Known Exploited Vulnerabilities
CISA's Known Exploited Vulnerabilities catalog: vulnerabilities attackers are actively using. Anything on it jumps the queue.

### Maintenance window
The agreed time when changes that might disrupt service are allowed. Tidemark's is Saturday 02:00-06:00.

### MTTR
case: yes
Mean time to remediate: the average time from finding a vulnerability to fixing it.

### OT
case: yes
aliases: ICS, OT/ICS, operational technology
Operational technology: the computers that run physical equipment - conveyors, cranes, building systems. Often old and fragile, so patching and scanning need special care.

### Patch
aliases: patches, patching
A software update that fixes bugs or security flaws.

### PLC
case: yes
Programmable logic controller: a small industrial computer that runs machinery. Many crash if scanned aggressively.

### Risk exception
aliases: risk exceptions, risk acceptance
A documented, time-limited decision by the business owner to accept a risk that can't be fixed now, with compensating controls and a plan.

### Shadow IT
A system set up without IT's knowledge, so it isn't in the inventory, isn't patched and isn't monitored.

### SSVC
case: yes
Stakeholder-Specific Vulnerability Categorization: a decision tree for what to do about a vulnerability, from "track" to "act".

### Vulnerability scanner
aliases: scanner, scanners, Nessus, OpenVAS
A tool that checks systems for known vulnerabilities and misconfigurations.

### WAF
case: yes
Web application firewall: a filter in front of a web application that blocks common attack patterns.

### Carving
aliases: file carving, carved, carve
Recovering files from raw disk space by recognizing their first and last bytes, without help from the file system. Finds files even after the file system forgot them.

### Chain of custody
The written record of who had a piece of evidence, when, and what they did with it. A gap in it can get evidence thrown out of court.

### Cluster
aliases: clusters
The smallest block of disk space a file system hands out. A file uses whole clusters, even if it's only one byte.

### dd
case: yes
A command-line tool that copies a disk bit for bit into an image file (`.dd`). The name has stuck as a name for raw images.

### Entropy
How random data looks, from 0 to 8 bits per byte. Encrypted or compressed data is close to 8; text is much lower.

### EXIF
case: yes
Metadata stored inside photos: camera make and model, date taken, settings - and often GPS coordinates.

### Extension mismatch
A file whose name ending doesn't match what it really is, such as a ZIP renamed to `.jpg` to hide it.

### FAT
case: yes
aliases: FAT16, FAT32
File Allocation Table: a simple file system used on USB sticks and SD cards. Deleting a file only marks its entry - the data stays until it's overwritten.

### File signature
aliases: magic bytes, file signatures
The first few bytes that identify a file's real type, such as `FF D8 FF` for JPEG or `50 4B` (PK) for ZIP and Office files.

### FTK Imager
A free tool for making forensic images of drives and checking their hashes.

### Hash set
aliases: hash sets
A list of file hashes to check evidence against - known-bad files to find, or known-good files (like Windows itself) to ignore.

### MAC times
aliases: timestamps
A file's Modified, Accessed and Created (or Changed) times - the raw material of a forensic timeline.

### Metadata
Data about data: a document's author and revision count, a photo's camera and location, a file's timestamps.

### Order of volatility
The order to collect evidence in, most fragile first: CPU and memory, then network state, then disk, then backups and archives.

### Unallocated space
Disk space the file system considers free. It often still holds the contents of deleted files.

### Write blocker
aliases: write blockers
A device or setting that lets you read a drive without any chance of changing it, so the evidence stays exactly as seized.

### After-action report
aliases: AAR, after-action reports
The write-up after an incident or exercise: what happened, the decisions made, what went well and what to improve.

### DFIR
case: yes
Digital forensics and incident response. A DFIR retainer is a contract with an outside firm that will help on short notice.

### DLP
case: yes
Data loss prevention: tools that watch for sensitive data leaving the company - by e-mail, upload or USB.

### Dwell time
How long an attacker was inside before being discovered.

### Inject
aliases: injects
In a tabletop exercise, one new message or event that the team has to respond to.

### Legal hold
aliases: legal holds
An instruction to preserve all data that might be relevant to a legal matter, overriding normal deletion.

### Lessons learned
The post-incident review: what worked, what didn't, and what will change.

### MTD
case: yes
Maximum tolerable downtime: the longest a business function can be down before the damage is unacceptable.

### NIST incident response lifecycle
aliases: incident response lifecycle, IR lifecycle
NIST SP 800-61's phases: Preparation; Detection & Analysis; Containment, Eradication & Recovery; and Post-Incident Activity.

### RPO
case: yes
Recovery point objective: how much data, measured in time, the business can afford to lose - which decides how often backups run.

### RTO
case: yes
Recovery time objective: how quickly a system must be back after an outage.

### Exam lab
aliases: exam labs, labs
A lab-style exam question: you use a working simulated tool, then answer questions from what you found. Exam Prep has two. See [Labs](#examprep-lab).

### Spaced repetition
A study method where each item you get right waits longer before you see it again, so reviews land just before you'd forget. Exam Prep's [Weak spots](#examprep-weak) uses 1, 3, 7, 14 and 30 days.

### Scaled score
case: yes
aliases: scaled scores, estimated scaled score
A score converted to a fixed scale. CySA+ uses 100 to 900, and 750 passes. CompTIA doesn't publish the conversion, so Exam Prep's is an estimate.

### Exam objective
aliases: exam objectives
One of the 15 numbered topics the CySA+ exam covers, such as 2.1 or 3.3, grouped into four domains.

### CertMaster
case: yes
CompTIA's online training platform. Its practice questions can be imported into Exam Prep for your own study.

### Distractor
aliases: distractors
A wrong answer written to look right. Good exam questions have several.

### Ingest module
aliases: ingest modules
An Autopsy plug-in that runs over a data source when you add it, such as Keyword Search or EXIF Parser. A result only appears if its module was run.

### Name server
aliases: name servers
A DNS server that holds the official records for a domain. WHOIS shows which name servers a domain uses.

### nslookup
case: yes
A command that looks up DNS records: a name's address, its name servers, its mail servers, or the name behind an IP address.

### Nmap
aliases: nmap
A network scanner that finds which hosts are up and which ports are open. `--top-ports 50` scans the 50 most common ports, and `-p-` scans all 65,535.

### Active scan
aliases: active scanning, active scans
A scan that sends traffic to the target, such as an Nmap port scan. A passive scan only listens or reads what's already available.

### MFA fatigue
aliases: push bombing, MFA bombing
An attack that floods someone with MFA push prompts, using a stolen password, until they approve one just to make them stop. ATT&CK T1621.

### Inbox rule
aliases: inbox rules
A mailbox rule that acts on new mail automatically. Attackers use them to forward invoice and payment mail to themselves and hide it from the owner.

### Look-alike domain
aliases: look-alike domains
A domain registered to look like a real one at a glance, such as kestrel-remit.example for kestrel.example. Used for phishing and invoice fraud.

### Conditional Access
case: yes
Entra ID's sign-in policy engine. It can block or allow sign-ins by user, location, IP address, device and risk.

### Number matching
aliases: number matching
An MFA setting where the sign-in screen shows a number that the user has to type into the Authenticator app. It defeats MFA fatigue, because approving blindly no longer works.

### ISAC
case: yes
aliases: ISACs
An Information Sharing and Analysis Center: a group where companies in one industry share threat intelligence with each other.

### Mark-of-the-Web
aliases: MOTW
A tag Windows adds to files that came from the internet, which makes Office and SmartScreen warn before opening them. Files inside a mounted ISO don't get it - which is why attackers use ISOs.

### Diamond Model
A way to describe an intrusion with four linked points: adversary, capability, infrastructure and victim.

### STIX
case: yes
Structured Threat Information Expression: a standard format for describing threat intelligence such as indicators, malware and threat actors.

### TAXII
case: yes
Trusted Automated Exchange of Intelligence Information: the protocol for sharing STIX intelligence between organizations, such as with an ISAC.

### ECAB
case: yes
aliases: emergency CAB
Emergency Change Advisory Board: the small group (usually security, IT operations and the business owner) that can approve an urgent change at any time.

### SPN
case: yes
aliases: service principal name, service principal names
Service principal name: the name a service registers in Active Directory (like `MSSQLSvc/sql01:1433`) so Kerberos knows which account runs it. Any domain user can ask for a ticket to any SPN - which is what Kerberoasting abuses.

### gMSA
case: yes
aliases: group managed service account, group managed service accounts
Group managed service account: a service account whose long, random password Active Directory creates and rotates by itself. Nothing to guess, nothing to crack.

### krbtgt
case: yes
The hidden Active Directory account whose key signs every Kerberos ticket. Reset it twice, some hours apart, to invalidate forged (golden) tickets.

### Golden ticket
aliases: golden tickets
A forged Kerberos ticket made with the krbtgt account's key. It works for any account, for as long as that key stays the same.

### Scheduled task
aliases: scheduled tasks
A Windows job that runs a program on a timer or at logon. Attackers name theirs to look like Windows maintenance, as a way to keep running after a reboot.

### Autoruns
Everything set to start automatically on a Windows computer: Run keys, scheduled tasks, services and more. Sweeping every host's autoruns finds persistence the logs missed.

### Prefetch
Windows files that record when a program first and last ran, and what it loaded. A forensic analyst uses them to prove something executed.

### Super-timeline
aliases: super timeline
One time-ordered list built from many sources on a disk image - file system, registry, event logs, prefetch, browser history - so you can read what happened minute by minute.

### Eviction
Removing an attacker from the network everywhere at once, in one planned window, after scoping everything they control. Removing things one at a time tips them off.

### Request editor
aliases: repeater
A tool (like Burp Suite's Repeater) for writing a raw HTTP request, sending it and reading the raw response, then changing one thing and sending it again.


### Insider threat
aliases: insider, insiders, recruited insider
Someone with legitimate access - an employee, contractor or partner - who misuses it, on purpose or by accident. A recruited insider is one an outside group approaches and pays.

### Acceptable use policy
aliases: AUP
The rules staff agree to for using company systems, usually including that those systems may be monitored. It's what makes monitoring an employee's work accounts lawful and fair.

### UEBA
case: yes
aliases: user and entity behavior analytics, user behavior analytics
User and entity behavior analytics: learning each person's or system's normal activity and alerting when it changes - a night-shift worker's 23:00 is normal, a day worker's isn't.

### USBSTOR
case: yes
The Windows registry key that records every USB storage device ever connected, with its make, model and serial number.

### LNK file
aliases: LNK files, shortcut file
A Windows shortcut file. Windows makes one when a file is opened, recording the file's path and the drive's volume serial - even after the drive is unplugged.

### Anti-forensics
aliases: anti-forensic
Destroying or hiding evidence: wiping browser history, emptying the Recycle Bin, running a "privacy cleaner". It often leaves traces of its own, such as in the $UsnJrnl.

### SSO
case: yes
aliases: single sign-on
Single sign-on: one identity (such as Entra ID) logs you in to many apps. Disable that identity and every SSO app goes with it; an app's own local accounts don't.

### BYOD
case: yes
aliases: bring your own device
Bring your own device: staff use their personal phones or laptops for work, with company apps managed but the device itself still theirs.

### Selective wipe
aliases: selective wipes
Removing only the company's managed apps and data from a device, leaving the owner's own photos, apps and files alone. The right tool for a personal (BYOD) phone.

### BCP
case: yes
aliases: business continuity plan
Business continuity plan: how the business keeps its critical work going during a disruption - alternate sites, manual workarounds, staff safety.

### DRP
case: yes
aliases: disaster recovery plan
Disaster recovery plan: how IT systems and data are restored after they're lost - backups, rebuild order, recovery sites.

### Immutable backup
aliases: immutable backups, immutable copy
A backup copy that can't be changed or deleted until its retention period ends - not even by an administrator. Ransomware crews delete backups first; this is the copy they can't.

### Double extortion
Encrypting a victim's data and also stealing it, then threatening to publish it unless the ransom is paid.

### OFAC
case: yes
The US Treasury's Office of Foreign Assets Control. Paying a ransom to a sanctioned person or group can break US law, so a sanctions check comes before any payment.

### KPI
case: yes
aliases: KPIs, key performance indicator
Key performance indicator: a measure of how well a process works - like time to detect or patches applied within the SLA.

### KRI
case: yes
aliases: KRIs, key risk indicator
Key risk indicator: a measure of how much risk you carry - like accounts with remote access but no MFA.

### Holding statement
aliases: holding statements
A short, factual statement issued early in an incident, before the full facts are known: something is happening, it's being handled, more will follow.

### Out-of-band communication
aliases: out-of-band
Talking through channels separate from the systems under attack - phones, an outside messaging group - so the attacker can't read the response.

### GGUF
case: yes
The file format of the AI models that [[llama.cpp]] and Ollama run. The built-in AI's model is one `.gguf` file in `apps\mentor\models`.

### llama.cpp
A free, open-source program that runs AI models on an ordinary PC, using the graphics card if it can and the processor if not. The [[Built-in AI]] uses its `llama-server`.

### Mentor library
aliases: library, shelves, shelf
The mentor's shelves in each mode's notes: Notes, Saved chats, Scripts, Formulas & queries, and Processes & checklists. See [Saving to your notes](#gs-mentor-library).

### Offline guide
The mentor that answers when no AI model is installed: built-in rules plus the game's manual, glossary and lessons. It walks you through tasks step by step and runs the library commands, but can't hold an open conversation. See [Who answers](#gs-mentor-brains).

### Qwen3
case: yes
A family of free, open AI models (Apache 2.0 license). The built-in AI uses Qwen3 4B (Standard) or Qwen3 1.7B (Light).

### Nessus
A vulnerability scanner made by Tenable. It finds hosts and open ports and checks them against tens of thousands of plugins. Nessus Essentials is free for up to 16 IP addresses. The Vuln Management mode's Scanner imitates it.

### Active Directory Users and Computers
aliases: ADUC
case: yes
Microsoft's Windows console for managing a domain's users, groups, computers and OUs: reset passwords, unlock or disable accounts, change group membership. The Help Desk mode's Directory page imitates it.

### Microsoft Intune
aliases: Intune
Microsoft's cloud tool for managing company laptops and phones: compliance, app installs, remote wipe and BitLocker recovery keys. The Help Desk mode's Admin ▸ Devices tab imitates it.

### Quick Assist
A remote support tool built into Windows: a helper can see and control another person's PC once they agree. Help desks also use paid tools like ConnectWise ScreenConnect and TeamViewer. The Help Desk mode's Remote Support page works like one.

### ITSM
aliases: ticketing system, service desk software
case: yes
IT service management software, where every request and incident is logged as a ticket, worked and closed. ServiceNow and Jira Service Management are common examples. The Help Desk mode's Tickets page works like one.

### Socket
aliases: sockets
One end of a network connection that a program opens to send and receive data. Python's socket module is how scripts talk to network services. Taught in [Python Academy](#academy) Unit 13.

### Port scan
aliases: port scanner, port scanning, port scans
Checking a host's ports one by one to see which accept a connection, and so which services it runs. Nmap is the usual tool; Python Academy has you write a simple one against its practice network.

### Banner grabbing
aliases: banner grab
Connecting to a service and reading the first text it sends back, which often names the software and its version.
