"""Incident Response tabletop scenarios at Kestrel Logistics (fictional). Each scenario runs over one or more days as a
series of injects - messages that land on the IR lead's desk. Every inject is a decision, a knowledge check, an ordering
task or a matching task. Decisions are one-shot, like real life: each option has a grade (2 best, 1 acceptable, 0 harmful),
an explanation and effects on the five incident metrics and the systems board."""

PHASES = ["Preparation", "Detection & Analysis", "Containment", "Eradication & Recovery", "Post-Incident Activity"]
METRICS = [("contain", "Containment", "How well the threat is stopped from spreading"),
           ("evidence", "Evidence", "Whether you can still prove what happened"),
           ("ops", "Operations", "Keeping the business running"),
           ("trust", "Trust", "Staff, customer, partner and leadership confidence"),
           ("legal", "Compliance", "Legal, regulatory, insurance and contract obligations")]

CAST = {
    "ciso": "Dana Okafor (CISO)", "it": "Mike Tran (IT Ops Manager)", "legal": "Priya Shah (General Counsel)",
    "comms": "Lena Brooks (Communications)", "cfo": "Tom Weller (CFO)", "ceo": "Grace Lin (CEO)", "soc": "SOC Tier 2 (Jordan)",
    "hr": "Alicia Moreno (HR Director)", "dfir": "Marcus Bell (Ironbark Response - DFIR retainer)", "ins": "Coastline Mutual (cyber insurer)",
    "help": "Service Desk (Sam)", "dev": "Ravi Nair (Dev Lead)", "dpo": "Priya Shah (General Counsel)",
}


def O(t, g, why, fx=None, hosts=None, flag=None):
    return {"t": t, "g": g, "why": why, "fx": fx or {}, "hosts": hosts or {}, "flag": flag}


def D(iid, who, at, text, phase, opts, hint="", sets=None, ifflag=None):
    return {"type": "decide", "id": iid, "who": who, "at": at, "text": text, "phase": phase, "opts": opts, "hint": hint,
            "sets": sets or {}, "ifflag": ifflag or {}}


def A(iid, who, at, text, phase, answer, choices, explain, hint="", sets=None, ifflag=None):
    return {"type": "ask", "id": iid, "who": who, "at": at, "text": text, "phase": phase, "answer": answer, "choices": choices,
            "explain": explain, "hint": hint, "sets": sets or {}, "ifflag": ifflag or {}}


def R(iid, who, at, text, phase, items, explain, hint=""):
    return {"type": "order", "id": iid, "who": who, "at": at, "text": text, "phase": phase, "items": items, "explain": explain,
            "hint": hint, "sets": {}, "ifflag": {}}


def M(iid, who, at, text, phase, rows, choices, explain, hint=""):
    return {"type": "match", "id": iid, "who": who, "at": at, "text": text, "phase": phase, "rows": rows, "choices": choices,
            "explain": explain, "hint": hint, "sets": {}, "ifflag": {}}


SCENARIOS = {}

# =========================================================================================== 1. orientation
SCENARIOS["orientation"] = {
    "title": "Tabletop 101", "level": 1, "icon": "📋",
    "blurb": "Your first morning as Kestrel's IR lead. Dana walks you through the plan before anything goes wrong.",
    "vars": {},
    "hosts": [],
    "days": [{"label": "Monday", "intro": "Kestrel Logistics runs trucking and warehousing along the Gulf Coast. You've just been named Incident Response lead. "
                                          "Dana Okafor, the CISO, has booked an hour to walk the team through the IR plan - as a tabletop exercise.",
              "injects": [
        A("o1", "ciso", "09:00", "First, vocabulary. Our SIEM logged 40,000 failed logins overnight, all blocked. Is that an incident?", "Detection & Analysis",
          "It's a security event - it becomes an incident only if it violates policy or threatens our systems or data",
          ["It's a security event - it becomes an incident only if it violates policy or threatens our systems or data",
           "Yes - every failed login is an incident", "No - only ransomware counts as an incident", "Yes, because it was logged by the SIEM"],
          "An event is any observable occurrence. An incident is an event (or set of events) that actually violates security policy or threatens "
          "confidentiality, integrity or availability. Triage turns events into incidents - or closes them."),
        R("o2", "ciso", "09:10", "Put the four phases of the incident response lifecycle in order.", "Preparation",
          ["Preparation", "Detection & Analysis", "Containment, Eradication & Recovery", "Post-Incident Activity"],
          "This is the classic NIST SP 800-61 (Rev. 2) lifecycle the CySA+ exam uses. It's a loop: lessons learned feed back into Preparation. "
          "(NIST's Rev. 3, published April 2025, maps incident response onto the six CSF 2.0 Functions instead - Govern, Identify, Protect, Detect, Respond, Recover.)"),
        M("o3", "ciso", "09:20", "Who does what on our Computer Security Incident Response Team (CSIRT)? Match each task to its owner.", "Preparation",
          [("Decides whether to notify customers or regulators", "Legal counsel"), ("Writes the statement for the press", "Communications / PR"),
           ("Handles an employee who caused the incident", "Human Resources"), ("Isolates servers and restores systems", "IT operations"),
           ("Approves taking a revenue system offline", "Executive leadership"), ("Coordinates the response and keeps the timeline", "IR lead")],
          ["IR lead", "IT operations", "Legal counsel", "Communications / PR", "Human Resources", "Executive leadership"],
          "Incident response is a team sport. Technical staff contain and recover; Legal owns notification decisions; Comms owns external messaging; "
          "HR owns personnel actions; executives own business risk decisions; the IR lead coordinates."),
        D("o4", "ciso", "09:35", "Scenario: at 02:00 tonight the SOC sees ransomware on one file server. The on-call analyst can't reach anyone on the contact list - "
                                 "it's out of date. What should the IR plan have prevented?", "Preparation",
          [O("An up-to-date call tree with backups for every role, tested in exercises", 2,
             "Preparation is where incidents are won. Contact lists go stale - test them on a schedule and include out-of-band numbers.", {"trust": 5, "ops": 5}),
           O("Nothing - incidents at 02:00 can wait until the morning", 0, "Ransomware spreads in minutes. A plan that only works in business hours isn't a plan.",
             {"contain": -10, "ops": -10}),
           O("A rule that the on-call analyst must fix everything alone", 0, "One person can't make business decisions (shutting down systems, paying vendors). Escalation paths exist for this.",
             {"trust": -5}),
           O("Buying a better antivirus product", 1, "Tools help, but this failure was people and process: nobody could be reached.", {})],
          hint="Which IR phase covers contact lists, playbooks and training?"),
        A("o5", "ciso", "09:45", "We're doing this exercise in a conference room, talking through a scenario with no systems touched. What kind of exercise is it?", "Preparation",
          "Tabletop exercise", ["Tabletop exercise", "Full-scale (live) exercise", "Penetration test", "Functional exercise"],
          "Tabletop = discussion-based walkthrough. Functional = teams actually perform some actions in a controlled setting. Full-scale = a live simulation "
          "with real systems and people. A penetration test is an attack simulation, not an IR exercise."),
        D("o6", "ciso", "10:00", "Severity matters. Which of these should be treated as the HIGHEST priority?", "Detection & Analysis",
          [O("Confirmed ransomware encrypting the dispatch server that routes every truck", 2,
             "Prioritize by functional impact (dispatch down = business stops), information impact and recoverability. This one hits all three.", {"ops": 5}),
           O("A phishing e-mail that was reported and never clicked", 0, "Good catch by the user, but nothing happened - low severity.", {}),
           O("A port scan from the internet against the firewall, all blocked", 0, "Internet background noise. Log it, don't wake the CEO.", {}),
           O("A user who installed an unapproved music app", 1, "A policy violation worth handling, but not an emergency.", {})]),
        A("o7", "ciso", "10:10", "Last one. Why do we keep a pre-arranged out-of-band communication channel (personal phones, a separate chat) in the plan?", "Preparation",
          "Because the attacker may be reading our e-mail and chat, or they may be down", ["Because the attacker may be reading our e-mail and chat, or they may be down",
           "Because it's cheaper", "Because regulators require text messages", "So that Legal can't see the conversation"],
          "If the domain or e-mail is compromised, using them to coordinate tips off the attacker. If systems are encrypted, they may not work at all."),
    ]}],
    "debrief": "You've walked the lifecycle, the team, exercise types and severity. Real incidents test all of it under pressure.",
}

# =========================================================================================== 2. BEC
SCENARIOS["bec"] = {
    "title": "The Invoice That Changed", "level": 1, "icon": "💸",
    "blurb": "A finance mailbox is taken over and a vendor's bank details quietly change. Money is already moving.",
    "vars": {"user": ["Maria Lopez", "Kevin Price", "Tasha Reed"], "vendor": ["Gulf Fuel Supply", "Bayou Tire & Brake", "Coastal Pallet Co."],
             "amount": ["$48,600", "$71,250", "$93,400"], "ip": ["203.0.113.47", "198.51.100.23", "192.0.2.88"]},
    "hosts": [("M365 tenant", "e-mail and files"), ("AP mailbox", "{user}'s mailbox"), ("Finance share", "invoices and vendor records")],
    "days": [
        {"label": "Monday", "intro": "08:12. A quiet Monday - until the SOC pings you.", "injects": [
            D("b1", "soc", "08:12", "Alert: {user} (Accounts Payable) signed in to Microsoft 365 from {ip} - a hosting provider overseas - 20 minutes after a sign-in "
                                    "from Houston. Their mailbox has a new inbox rule: anything containing 'invoice' or 'payment' is moved to the RSS Feeds folder. "
                                    "What's your first move?", "Containment",
              [O("Revoke all of {user}'s sessions, reset the password, require MFA re-registration - and export the inbox rule and sign-in logs before removing the rule", 2,
                 "Kill the attacker's access (sessions AND password - a reset alone leaves stolen session tokens working), and preserve evidence first.",
                 {"contain": 15, "evidence": 10}, {"AP mailbox": "contained"}, "preserved"),
               O("Delete the inbox rule right away", 1, "Stops the hiding, but the attacker still has a valid session and you've destroyed evidence of what the rule did.",
                 {"contain": 3, "evidence": -10}, {"AP mailbox": "compromised"}),
               O("Reset the password only", 1, "Better than nothing - but existing session tokens can stay valid. Revoke sessions too.", {"contain": 6}, {"AP mailbox": "suspect"}),
               O("Wipe and reimage {user}'s laptop", 0, "The compromise is in the cloud mailbox, not the laptop. Reimaging destroys evidence and doesn't touch the attacker's access.",
                 {"contain": -5, "evidence": -15, "ops": -5}, {"AP mailbox": "compromised"})],
              hint="The attacker's access lives in the cloud account. What keeps them logged in even after a password change?"),
            A("b2", "ciso", "08:30", "Quick check while we work: what kind of attack does this look like?", "Detection & Analysis",
              "Business Email Compromise (BEC)", ["Business Email Compromise (BEC)", "Ransomware", "Distributed denial of service", "SQL injection"],
              "BEC: an attacker controls or impersonates a business mailbox to redirect payments or steal data. Inbox rules that hide replies are a classic sign."),
            D("b3", "cfo", "08:45", "Tom Weller (CFO), on the phone, tense: '{vendor} e-mailed new bank details on Friday - from {user}'s thread. AP wired {amount} to the new "
                                    "account at 07:55 this morning. What do we do?'", "Containment",
              [O("Call our bank's fraud team now to request a recall, and file a report with the FBI's IC3 - speed matters for recovering wires", 2,
                 "Wire recalls only work in the first hours. Banks and the FBI's Recovery Asset Team can sometimes freeze funds - but only if you move fast.",
                 {"ops": 10, "legal": 10, "trust": 5}, flag="recall"),
               O("Reply on the same e-mail thread asking {vendor} to confirm the change", 0, "That thread is controlled by the attacker - they'll happily confirm.",
                 {"ops": -10, "trust": -5}),
               O("Wait until the investigation is finished, then decide", 0, "By then the money is gone. Some actions can't wait for perfect information.", {"ops": -15}),
               O("Call {vendor} on the phone number from our vendor master file to confirm", 1,
                 "Right idea for verification (a known-good number, not one from the e-mail) - but the bank recall is the urgent step.", {"ops": 3})],
              hint="Which action has a deadline measured in hours?"),
            D("b4", "soc", "10:20", "The mailbox is contained. Now the scope. Where do you look?", "Detection & Analysis",
              [O("Tenant-wide: sign-ins from {ip}, other mailboxes with similar inbox rules or forwarding, and every e-mail sent from {user}'s mailbox since the first bad sign-in", 2,
                 "Attackers rarely stop at one mailbox - and the sent items show who they tried to fool.", {"contain": 10, "evidence": 5}),
               O("Only {user}'s mailbox", 1, "Necessary, but if the attacker phished colleagues from it, you'll miss them.", {"contain": 2}),
               O("Ask {user} if they clicked anything", 1, "Useful context, but people misremember - logs are the source of truth.", {}),
               O("Nothing - the password was reset, so it's over", 0, "Containing one account isn't scoping the incident.", {"contain": -10})]),
            A("b5", "soc", "11:00", "Which log best shows WHAT the attacker read or sent while inside the mailbox?", "Detection & Analysis",
              "The mailbox / cloud audit log", ["The mailbox / cloud audit log", "The firewall log", "The DHCP log", "The antivirus log"],
              "Cloud mail platforms keep audit records of mailbox actions (items accessed, sent, rules created). That's how you scope a BEC - "
              "and why audit logging must be enabled BEFORE you need it."),
        ]},
        {"label": "Tuesday", "intro": "Day 2. The audit log shows the attacker opened 212 messages, including invoices with customer contact details.", "injects": [
            D("b6", "legal", "09:00", "Priya Shah (General Counsel): 'Some of those invoices list customer names, addresses and phone numbers. Do we have to tell anyone?'", "Post-Incident Activity",
              [O("Give Legal the facts (what data, how many people, which states/countries) so counsel can decide notification duties and deadlines", 2,
                 "Breach-notification laws differ by state, country and industry. IR supplies facts; Legal makes the call.", {"legal": 15, "trust": 5}),
               O("E-mail every customer right now that they've been hacked", 0, "Notifying before you know the facts spreads wrong information and can create legal problems.",
                 {"legal": -10, "trust": -10}),
               O("Say nothing - it was only contact details", 0, "That's not an IR decision to make, and some laws do cover this data.", {"legal": -15}),
               O("Ask the SOC analyst to decide", 0, "Notification is a legal decision.", {"legal": -5})]),
            D("b7", "comms", "11:30", "Lena Brooks (Comms) drafts a note to {vendor}. Which version do you approve?", "Post-Incident Activity",
              [O("'We identified unauthorized access to one of our mailboxes. Please do not act on any bank-detail changes from us; we'll only confirm changes by phone. We'll share more as we confirm it.'", 2,
                 "Factual, actionable, no speculation, no blame - and it tells them how to stay safe.", {"trust": 15}),
               O("'A sophisticated nation-state attack hit us. It wasn't our fault.'", 0, "Speculation and blame-shifting. You don't know who did it, and it damages trust.", {"trust": -10, "legal": -5}),
               O("'Everything is fine, please ignore any odd e-mails.'", 0, "Minimizing leaves them exposed to the same fraud.", {"trust": -10}),
               O("A 4-page technical report with IPs and log extracts", 1, "Accurate but wrong audience - partners need clear actions, not raw logs.", {"trust": 2})]),
            A("b8", "dfir", "14:00", "Root cause: the attacker phished {user}'s password and logged in through an old mail protocol (IMAP) that skipped MFA. Best fix?", "Post-Incident Activity",
              "Block legacy authentication protocols and enforce MFA for every sign-in", ["Block legacy authentication protocols and enforce MFA for every sign-in",
               "Make passwords longer", "Fire the employee", "Turn off e-mail on Fridays"],
              "Legacy protocols can't do modern MFA - attackers love them. Blocking them closes the gap for everyone."),
            M("b9", "ciso", "16:00", "Lessons learned. Sort each improvement into people, process or technology.", "Post-Incident Activity",
              [("Call the vendor on a known number before changing bank details", "Process"), ("Phishing-awareness training for finance staff", "People"),
               ("Block legacy authentication", "Technology"), ("Two-person approval for wires over $10,000", "Process"),
               ("Alert on new inbox rules that move or delete mail", "Technology")],
              ["People", "Process", "Technology"],
              "Good after-action plans fix all three. BEC is mostly a PROCESS failure - verification would have stopped the payment even with a compromised mailbox."),
        ]}],
    "debrief": "BEC is fast and quiet. The winners: revoke sessions, preserve evidence, recall the wire within hours, scope tenant-wide, and fix the payment process.",
}

# =========================================================================================== 3. ransomware
SCENARIOS["ransomware"] = {
    "title": "PelicanLock", "level": 3, "icon": "🔒",
    "blurb": "02:40 Monday. Files on the file server end in .pelican. Four days that decide whether Kestrel keeps trucking.",
    "vars": {"fs": ["FS01", "FS02"], "btc": ["38", "45", "52"], "gb": ["41", "63", "88"], "days": ["19", "21", "24"]},
    "hosts": [("DC01", "domain controller"), ("DC02", "domain controller"), ("{fs}", "file server"), ("APP01", "dispatch app"), ("DB01", "dispatch database"),
              ("BKP01", "backup server"), ("Workstations", "~140 PCs")],
    "days": [
        {"label": "Monday", "intro": "02:40. Your phone buzzes. The overnight service desk is on the line.", "injects": [
            D("r1", "help", "02:40", "Sam (Service Desk): 'Dispatch can't open route files. Everything on {fs} ends in .pelican and there's a README_RESTORE.txt in every folder. "
                                     "It's still happening - new files are changing as we watch.' What do you do first?", "Containment",
              [O("Isolate {fs} from the network (EDR network containment or pull the network cable) but leave it powered on", 2,
                 "Stops the spread and keeps memory (encryption keys, attacker processes) for the investigators.", {"contain": 15, "evidence": 10},
                 {"{fs}": "isolated"}, "isolated_on"),
               O("Power off every server in the building", 1, "It stops the encryption - but you lose volatile evidence and take down things that were fine.",
                 {"contain": 10, "evidence": -15, "ops": -10}, {"{fs}": "offline", "APP01": "offline", "DB01": "offline"}, "powered_off"),
               O("Reboot {fs} to see if that clears it", 0, "Reboots destroy memory evidence and the malware usually resumes at startup.", {"contain": -10, "evidence": -15},
                 {"{fs}": "compromised"}),
               O("Wait for the morning team", 0, "Ransomware spreads in minutes. Waiting turns one server into all of them.", {"contain": -20, "ops": -15},
                 {"{fs}": "compromised", "APP01": "compromised"})],
              hint="You want to stop the spread without destroying what's in memory.", sets={"{fs}": "compromised"}),
            D("r2", "ciso", "03:05", "Dana is up. 'Your call - how do we run this?'", "Detection & Analysis",
              [O("Declare a Severity-1 incident, activate the IR plan, call our DFIR retainer and notify the cyber insurer now", 2,
                 "Insurers often require prompt notice and pre-approved vendors - calling late can jeopardize coverage. A retainer means experts in hours, not days.",
                 {"legal": 15, "contain": 5, "trust": 5}, flag="insurer_early"),
               O("Handle it internally first and tell the insurer once we know more", 1, "Common - and risky. Late notice can cause coverage disputes, and you lose expert help in the first hours.",
                 {"legal": -10}),
               O("Post in the company-wide Teams channel so everyone knows", 0, "If the attacker is in the network, they may be reading Teams too. And it causes panic.",
                 {"trust": -10, "contain": -5}),
               O("Ask IT to start restoring from backups immediately", 0, "Restoring before you know how they got in means they get back in - and may encrypt the restores.",
                 {"contain": -10, "evidence": -5})]),
            R("r3", "dfir", "04:30", "Marcus Bell (Ironbark DFIR) is on the bridge: 'Before anyone touches {fs}, collect evidence in order of volatility - most volatile first.'", "Detection & Analysis",
              ["CPU registers and cache", "RAM - running processes and network connections", "Temporary files and swap / page file", "Disk image",
               "Remote logs (SIEM, firewall)", "Backups and archived media"],
              "Order of volatility (RFC 3227): collect what disappears fastest first. A power-off loses everything above the disk.",
              hint="What disappears the moment power is lost?"),
            D("r4", "dfir", "05:10", "Marcus: 'The attacker had domain admin. Assume they can read your e-mail and Teams.' How does the response team talk?", "Containment",
              [O("Move to the pre-arranged out-of-band channel - personal phones and a separate secure chat set up in the IR plan", 2,
                 "Keep the attacker out of your war room. This is exactly what out-of-band channels are for.", {"contain": 10, "trust": 5}, flag="oob"),
               O("Keep using corporate Teams, but don't mention the word 'ransomware'", 0, "Code words don't stop someone who can read your messages.", {"contain": -10}),
               O("Create a new Teams channel with a different name", 0, "Same compromised tenant.", {"contain": -5}),
               O("Use corporate e-mail with encryption", 1, "Better, but if the attacker has admin in the tenant they may still get access.", {"contain": 2})]),
        ]},
        {"label": "Tuesday", "intro": "Day 2. Ironbark has worked through the night.", "injects": [
            A("r5", "dfir", "08:00", "Marcus: 'They got in through the VPN with svc_backup - no MFA - {days} days ago. PsExec to the servers, then {gb} GB uploaded to a file-sharing "
                                     "site before the encryption.' Encryption plus stolen data means…", "Detection & Analysis",
              "Double extortion - pay to decrypt AND to stop them leaking the data", ["Double extortion - pay to decrypt AND to stop them leaking the data",
               "A false positive", "Only a denial-of-service attack", "The backups are definitely safe"],
              "Modern ransomware crews steal data first so that good backups aren't enough - they threaten to publish it.",
              sets={"DC01": "compromised", "DC02": "compromised", "BKP01": "suspect"}),
            D("r6", "dfir", "09:30", "The attacker has (or had) domain admin. What's the containment plan?", "Containment",
              [O("Disable svc_backup, block the attacker's IPs and domains, reset all privileged passwords, and reset the krbtgt account twice (spaced apart)", 2,
                 "With domain admin, they could forge Kerberos tickets ('golden tickets'). Resetting krbtgt twice invalidates them. All admin creds must rotate.",
                 {"contain": 20, "ops": -5}, {"DC01": "contained", "DC02": "contained"}, "creds"),
               O("Disable svc_backup only", 1, "The entry point is closed, but every other credential they stole still works.", {"contain": 5}),
               O("Change the VPN pre-shared key", 0, "They used a valid account, not the VPN key.", {"contain": -5}),
               O("Leave accounts alone so we can watch the attacker", 0, "Monitoring an attacker is sometimes done - but not when they hold domain admin during active ransomware.",
                 {"contain": -20})]),
            D("r7", "ceo", "13:00", "Grace Lin (CEO): 'Trucks are idle. Dispatch has to be back today. Restore it NOW.'", "Eradication & Recovery",
              [O("Restore dispatch (APP01/DB01) first from offline backups verified clean, into an isolated network segment, then test before reconnecting", 2,
                 "Prioritize by business impact, restore from known-good backups, and verify in isolation - otherwise you restore the attacker too.",
                 {"ops": 15, "contain": 5}, {"APP01": "restored", "DB01": "restored"}, "clean_restore"),
               O("Restore everything from last night's backup onto the production network", 0, "Last night's backup may already contain the attacker's tools, and the network isn't clean.",
                 {"ops": 5, "contain": -20}, {"APP01": "compromised"}),
               O("Refuse until the investigation is 100% complete", 1, "Safe, but the business needs a path. Restoring critical systems in isolation is how you balance both.",
                 {"ops": -15, "trust": -10}),
               O("Pay the ransom to get the decryptor fastest", 0, "Decryptors are slow and buggy, payment doesn't guarantee anything, and it's a leadership/legal decision.",
                 {"legal": -10, "trust": -5})],
              ifflag={"powered_off": "(Because every server was powered off on Monday, IT also has to cold-start systems that were never affected.)"}),
            A("r8", "it", "15:00", "Mike Tran: 'The business continuity plan says dispatch must be back within 8 hours of an outage, and we can lose no more than 4 hours of data.' "
                                   "What is the 8-hour figure called?", "Eradication & Recovery",
              "Recovery Time Objective (RTO)", ["Recovery Time Objective (RTO)", "Recovery Point Objective (RPO)", "Mean Time To Detect (MTTD)", "Maximum Tolerable Downtime (MTD)"],
              "RTO = how fast a system must be restored. RPO = how much data you can afford to lose (the 4 hours, which drives backup frequency). "
              "MTD = the absolute longest the business can survive without it."),
        ]},
        {"label": "Wednesday", "intro": "Day 3. Dispatch is limping back. Then the attackers make their move.", "injects": [
            D("r9", "ciso", "09:00", "Kestrel appears on the PelicanLock leak site: '{gb} GB of Kestrel data. {btc} BTC or it's published in 5 days.' The CEO asks you: 'Do we pay?'", "Containment",
              [O("That's a leadership decision: brief executives, Legal and the insurer; have counsel check sanctions rules (US Treasury OFAC); recommend not paying while restoration from backups is working", 2,
                 "The IR lead advises; leadership decides with Legal and the insurer. Paying a sanctioned group can be illegal, payment doesn't guarantee deletion, and it funds the next attack.",
                 {"legal": 15, "trust": 10}),
               O("Pay right away to make it go away", 0, "No guarantee of deletion, possible sanctions violations, and you become a known payer.", {"legal": -20, "trust": -5}),
               O("Negotiate with them yourself on their chat portal", 0, "Not your call, and untrained negotiation can make things worse. Insurers provide specialists if it comes to that.",
                 {"legal": -10}),
               O("Ignore it - it's just a bluff", 1, "Often not a bluff. Leadership needs a briefing to prepare for publication.", {"trust": -5})]),
            D("r10", "legal", "10:30", "Priya: 'Should we involve law enforcement?'", "Post-Incident Activity",
              [O("Yes - report to the FBI (field office / IC3). They don't take over the network, and they may have decryptors or intel on this group", 2,
                 "Reporting helps everyone, may unlock help, and is often expected by insurers and regulators.", {"legal": 10, "trust": 5}),
               O("No - they'll seize all our servers", 0, "A common myth. Law enforcement works with victims; they don't shut companies down.", {"legal": -5}),
               O("Only if the data is published", 1, "Waiting gains nothing.", {"legal": -2}),
               O("Post about it on social media and tag the FBI", 0, "That's not reporting, and it's a communications disaster.", {"trust": -15})]),
            D("r11", "comms", "13:00", "A local TV reporter calls the front desk: 'We hear Kestrel was hacked. Comment?'", "Post-Incident Activity",
              [O("Route it to Lena (Comms) with an approved holding statement: we're investigating a cybersecurity incident with outside experts and law enforcement, and operations are being restored", 2,
                 "One voice, pre-approved, factual. Front-desk staff shouldn't improvise.", {"trust": 15}),
               O("The receptionist says 'No comment' and hangs up", 1, "Not wrong, but it fuels speculation. A holding statement is better.", {"trust": -3}),
               O("Tell the reporter it's PelicanLock and the ransom is {btc} BTC", 0, "Uncontrolled disclosure of sensitive details.", {"trust": -15, "legal": -10}),
               O("Deny anything happened", 0, "When the leak site is public, a denial destroys credibility.", {"trust": -20})]),
            D("r12", "legal", "15:30", "Ironbark confirms the stolen data includes HR files with employee names and Social Security numbers.", "Post-Incident Activity",
              [O("Place a legal hold on relevant evidence and records, and give Legal the exact data types and counts so counsel can handle breach notification and credit monitoring", 2,
                 "A legal hold stops routine deletion of anything relevant. SSNs usually trigger notification duties - Legal determines which and when.",
                 {"legal": 20}, flag="legal_hold"),
               O("Delete the old HR files so there's less to worry about", 0, "Destroying evidence during an incident can be a crime and makes everything worse.", {"legal": -25, "evidence": -15}),
               O("Notify employees via the company-wide e-mail tonight", 1, "Employees deserve to know - but Legal and HR should coordinate content and timing, and e-mail may be compromised.",
                 {"trust": 3, "legal": -5}),
               O("Wait to see if the data is actually published", 0, "Notification duties usually start when you learn of the breach, not when data is published.", {"legal": -15})]),
        ]},
        {"label": "Thursday", "intro": "Day 4. The attacker's access is cut. Time to finish the job properly.", "injects": [
            R("r13", "dfir", "09:00", "Put the remaining recovery steps in the right order.", "Eradication & Recovery",
              ["Confirm the full scope and remove all persistence (scheduled tasks, services, GPOs, new accounts)", "Patch the VPN and enforce MFA on all remote access",
               "Rebuild or restore remaining systems from clean images and backups", "Validate the systems and monitor closely for any return of the attacker",
               "Return systems to normal production"],
              "Eradicate before you recover, close the entry point before you reconnect, and watch carefully afterwards - attackers often try to come back.",
              hint="You can't recover safely while the way in is still open."),
            A("r14", "ciso", "13:00", "Dana: 'We'll hold the lessons-learned meeting. When, and in what spirit?'", "Post-Incident Activity",
              "Within about two weeks, blameless, with everyone involved", ["Within about two weeks, blameless, with everyone involved", "In six months, once things calm down",
               "Only with the IT team, to find out who made the mistake", "There's no need - the incident is over"],
              "Hold it while memories are fresh. A blameless review gets honest answers. The output updates the IR plan, playbooks and controls."),
            A("r15", "ciso", "14:00", "For the board report: the attacker first logged in {days} days before the encryption was detected. What is that number called?", "Post-Incident Activity",
              "Dwell time", ["Dwell time", "Recovery Time Objective", "Mean time to repair", "Time to live"],
              "Dwell time = how long an attacker was inside before detection. Shrinking it (better detection, hunting) is one of the best ways to reduce impact."),
        ]}],
    "debrief": "Isolate without destroying evidence, communicate out-of-band, rotate everything the attacker touched, restore critical systems from clean backups in isolation, "
               "and let leadership, Legal and the insurer own the extortion decision.",
}

# =========================================================================================== 4. insider
SCENARIOS["insider"] = {
    "title": "The Last Two Weeks", "level": 2, "icon": "🧳",
    "blurb": "A top salesperson resigned on Friday. On Monday the DLP system starts lighting up.",
    "vars": {"user": ["Derek Holt", "Vanessa Cole", "Brian Ayers"], "files": ["1,840", "2,310", "3,075"], "comp": ["Harborline Freight", "TriCoast Haulage", "Seaway Logistics"]},
    "hosts": [("{user}'s laptop", "sales laptop"), ("CRM", "customer database"), ("{user}'s mailbox", "e-mail"), ("Badge system", "building access")],
    "days": [
        {"label": "Monday", "intro": "09:15. {user}, Kestrel's top account manager, resigned Friday to join {comp}. Their last day is in two weeks.", "injects": [
            D("i1", "soc", "09:15", "DLP alert: {user} exported the full customer list from the CRM ({files} records) and uploaded it to a personal cloud-storage account. "
                                    "What's your first step?", "Detection & Analysis",
              [O("Quietly preserve evidence (DLP, proxy and CRM logs) and bring in HR and Legal before anyone talks to the employee", 2,
                 "Insider cases are legal and HR matters as much as technical ones. Don't tip them off before evidence is secured.", {"evidence": 15, "legal": 10}, flag="hr_early"),
               O("Walk to their desk and confront them in front of the team", 0, "Tips them off, risks evidence destruction, and can expose the company legally.",
                 {"evidence": -15, "legal": -10, "trust": -10}),
               O("Disable their account immediately without telling anyone", 1, "Stops further loss, but going around HR/Legal can backfire in an employment dispute.",
                 {"contain": 10, "legal": -5}),
               O("Ignore it - salespeople take contacts all the time", 0, "Customer lists are company confidential data, and this is policy violation.", {"legal": -15})],
              hint="Who should be in the room before anyone speaks to the employee?", sets={"{user}'s laptop": "suspect", "CRM": "suspect"}),
            A("i2", "legal", "10:00", "Priya: 'If this goes to court, the defense will attack how we handled the evidence. What must the chain of custody record?'", "Detection & Analysis",
              "Who handled each item, when, where, and why - every transfer, from collection to court", [
                  "Who handled each item, when, where, and why - every transfer, from collection to court", "Only the date the laptop was bought",
                  "The employee's performance reviews", "Just the final report"],
              "Chain of custody proves the evidence wasn't altered. Gaps make evidence easy to challenge."),
            D("i3", "hr", "11:30", "Alicia Moreno (HR): 'We've scheduled an exit meeting for 15:00 today. What happens to the laptop?'", "Containment",
              [O("Collect it at the meeting, then image it with a write blocker, hash the image, and record it on a chain-of-custody form", 2,
                 "Forensic imaging preserves everything; the hash proves the copy matches; the form documents handling.", {"evidence": 20, "contain": 10},
                 {"{user}'s laptop": "contained"}),
               O("Let IT wipe it and give it to the next new hire", 0, "Destroys the evidence you need.", {"evidence": -25}),
               O("Ask the employee to delete the files themselves", 0, "You can't verify it, and it may destroy evidence.", {"evidence": -10}),
               O("Have IT browse the laptop to look for files", 1, "Browsing changes timestamps and metadata. Image first, then examine the copy.", {"evidence": -5})]),
            A("i4", "legal", "13:00", "Can Kestrel legally monitor what employees upload from company laptops?", "Preparation",
              "Generally yes, when a policy employees agreed to (an acceptable use policy) says company systems are monitored", [
                  "Generally yes, when a policy employees agreed to (an acceptable use policy) says company systems are monitored",
                  "Never - all monitoring is illegal", "Only if the employee is a manager", "Only on weekends"],
              "An acceptable use policy and login banners set the expectation of monitoring. Laws vary by location - Legal confirms - but preparation is what makes "
              "this evidence usable."),
        ]},
        {"label": "Tuesday", "intro": "The employee denies everything in the exit meeting. Legal wants to send a demand letter.", "injects": [
            D("i5", "legal", "09:00", "Priya: 'Give me a timeline I can rely on.' How do you build it?", "Detection & Analysis",
              [O("Correlate DLP, CRM export logs, proxy logs, EDR file activity and badge records, all normalized to one time zone, citing each source", 2,
                 "Multiple independent sources that agree are hard to dispute. Normalizing time zones avoids embarrassing errors.", {"evidence": 15, "legal": 10}),
               O("Write down what colleagues remember", 1, "Witness statements help, but logs are stronger evidence.", {"evidence": 2}),
               O("Use only the DLP alert", 1, "One source is a start, but it's easier to challenge.", {}),
               O("Estimate times from memory to save time", 0, "Inaccurate timelines destroy credibility in legal proceedings.", {"evidence": -10, "legal": -10})]),
            M("i6", "ciso", "11:00", "Assign the open tasks to the right owner.", "Post-Incident Activity",
              [("Interview the employee", "Human Resources"), ("Send the demand letter to the employee", "Legal counsel"), ("Forensically examine the laptop image", "IR team"),
               ("Decide whether to tell affected customers", "Legal counsel"), ("Revoke remaining access and collect badges", "IT operations")],
              ["IR team", "IT operations", "Legal counsel", "Human Resources"],
              "IR provides facts. HR handles the person. Legal handles letters, lawsuits and notification decisions. IT executes access changes."),
        ]},
        {"label": "Wednesday", "intro": "The demand letter worked - the cloud files are deleted, confirmed by the provider. Time to prevent the next one.", "injects": [
            A("i7", "ciso", "10:00", "Which change would have stopped this BEFORE the data left?", "Post-Incident Activity",
              "Have DLP block (not just alert on) uploads of customer data to personal cloud storage, and tighten access when someone resigns",
              ["Have DLP block (not just alert on) uploads of customer data to personal cloud storage, and tighten access when someone resigns",
               "Ban all employees from resigning", "Buy faster laptops", "Turn off the CRM"],
              "Detective controls tell you after the fact; preventive controls stop it. Resignations are a known risk window - offboarding should start at notice."),
            D("i8", "ciso", "11:00", "Dana: 'Should we tell the whole company what happened?'", "Post-Incident Activity",
              [O("Share a short, anonymized reminder about data handling and the acceptable use policy - no names", 2,
                 "Reinforces policy without exposing the individual or creating legal risk.", {"trust": 10, "legal": 5}),
               O("Send an all-staff e-mail naming the employee", 0, "Possible defamation and privacy issues.", {"legal": -15, "trust": -5}),
               O("Say nothing ever", 1, "Safe, but misses a training opportunity.", {}),
               O("Post the DLP logs on the intranet", 0, "Exposes investigation details and personal data.", {"legal": -15})]),
        ]}],
    "debrief": "Insider cases need HR and Legal from minute one, quiet evidence preservation, forensic imaging with chain of custody, and preventive controls at the resignation window.",
}

# =========================================================================================== 5. web app breach
SCENARIOS["webapp"] = {
    "title": "Tracking Number Zero", "level": 2, "icon": "🌐",
    "blurb": "Kestrel's customer shipment-tracking portal starts throwing database errors at 3 a.m.",
    "vars": {"ip": ["203.0.113.66", "198.51.100.140", "192.0.2.201"], "rows": ["48,212", "61,907", "75,330"]},
    "hosts": [("track portal", "public web app"), ("WEB01", "web server"), ("DB02", "customer database"), ("WAF", "web application firewall")],
    "days": [
        {"label": "Monday", "intro": "03:20. The WAF and the database are both complaining.", "injects": [
            D("w1", "soc", "03:20", "The tracking portal logged 9,000 SQL errors from {ip} in an hour, with requests like /track?id=1' UNION SELECT name,email,phone FROM customers--. "
                                    "The database shows huge SELECT queries. What now?", "Containment",
              [O("Block {ip} at the WAF, add a virtual-patch rule for the vulnerable parameter (or take just the /track endpoint offline), and preserve web, WAF and database logs", 2,
                 "Stops the attack with minimal business impact and keeps the evidence. Blocking one IP alone is weak - attackers switch IPs.",
                 {"contain": 15, "evidence": 10, "ops": 5}, {"WAF": "contained", "track portal": "contained"}, "virtual_patch"),
               O("Take the entire company website offline", 1, "Effective, but takes down far more than needed.", {"contain": 12, "ops": -15}, {"track portal": "offline"}),
               O("Block {ip} and go back to sleep", 1, "They'll be back from another IP within minutes.", {"contain": 3}),
               O("Hot-fix the code directly on production and clear the logs to free up disk space", 0, "Untested production changes and destroying evidence - two mistakes at once.",
                 {"evidence": -20, "ops": -5})],
              sets={"WEB01": "compromised", "DB02": "suspect"}),
            A("w2", "soc", "03:45", "Which MITRE ATT&CK technique describes how they got in?", "Detection & Analysis",
              "T1190 Exploit Public-Facing Application", ["T1190 Exploit Public-Facing Application", "T1566 Phishing", "T1110 Brute Force", "T1486 Data Encrypted for Impact"],
              "Attacking a vulnerability in an internet-facing application is T1190 (Initial Access)."),
            D("w3", "dev", "09:00", "Ravi Nair (Dev Lead): 'How do we work out what they actually took?'", "Detection & Analysis",
              [O("Replay the attacker's requests from the web/WAF logs against the database query logs to list exactly which tables, columns and rows were returned", 2,
                 "Scoping with evidence tells Legal precisely what was exposed - often less (or more) than feared.", {"evidence": 10, "legal": 10}),
               O("Assume they took the entire database", 1, "Safe worst-case for planning, but it may trigger far bigger notification duties than needed.", {"legal": -2}),
               O("Assume they took nothing because the WAF was on", 0, "The logs show they got data back. Wishful thinking isn't analysis.", {"legal": -15}),
               O("Ask the attacker by e-mail", 0, "No.", {"trust": -10})]),
            A("w4", "legal", "11:00", "The logs show {rows} rows were returned: names, e-mail addresses, phone numbers and delivery addresses. Is that PII?", "Detection & Analysis",
              "Yes - it identifies individual people", ["Yes - it identifies individual people", "No - there are no Social Security numbers", "Only the phone numbers are",
               "No - it's business data"],
              "Personally identifiable information is anything that can identify a person - alone or combined. Whether it triggers notification depends on the laws involved; "
              "Legal decides."),
        ]},
        {"label": "Tuesday", "intro": "Day 2. Legal is reviewing obligations. The developers want the portal back.", "injects": [
            A("w5", "dev", "09:00", "Root cause: the /track code builds SQL by gluing user input into the query string. What's the real fix?", "Eradication & Recovery",
              "Use parameterized queries (prepared statements) and validate input", ["Use parameterized queries (prepared statements) and validate input",
               "Keep the WAF rule forever and change nothing else", "Hide error messages", "Rename the database table"],
              "The WAF rule is a stopgap (compensating control). Parameterized queries remove the vulnerability itself."),
            D("w6", "dev", "14:00", "The fix is ready. When does the portal go back online?", "Eradication & Recovery",
              [O("After code review, testing in staging, a re-test of the vulnerability (scan or manual), checking for web shells or other changes on WEB01, and with extra monitoring after launch", 2,
                 "Verify the fix AND that the attacker left nothing behind before you restore.", {"contain": 10, "ops": 5}, {"track portal": "restored", "WEB01": "restored"}),
               O("Right now - the developer says it works on their machine", 0, "Untested fixes fail, and you haven't checked WEB01 for persistence.", {"contain": -10}),
               O("Never - customers can call for updates", 1, "Secure, but the business needs the portal. That's not a sustainable choice.", {"ops": -15}),
               O("After a week of no attacks", 1, "Time doesn't prove anything - testing does.", {"ops": -5})]),
            D("w7", "legal", "16:00", "Priya has confirmed Kestrel must notify affected customers and the state. Comms asks what the notice should include.", "Post-Incident Activity",
              [O("What happened, when, what data was involved, what Kestrel is doing, what customers can do (watch for phishing), and who to contact", 2,
                 "Clear, honest and actionable. Most breach laws require similar content.", {"trust": 15, "legal": 10}),
               O("A vague 'we take security seriously' message with no details", 0, "Regulators and customers see through it.", {"trust": -10, "legal": -5}),
               O("The full technical SQL injection details", 1, "Too much for customers, and it may help copycats.", {"trust": -2}),
               O("Blame the developer by name", 0, "Unprofessional and legally risky.", {"trust": -15})]),
        ]},
        {"label": "Wednesday", "intro": "Day 3. Wrap-up.", "injects": [
            A("w8", "ciso", "10:00", "The board wants a report. What belongs in the executive summary?", "Post-Incident Activity",
              "Business impact, what was exposed, cost, actions taken and planned - in plain language", ["Business impact, what was exposed, cost, actions taken and planned - in plain language",
               "Every WAF log line", "The SQL payloads used", "Developer names and blame"],
              "Executives need impact, risk and decisions. Technical details go in the appendix or technical report."),
            M("w9", "ciso", "11:00", "Match each improvement to the CSF 2.0 Function it mainly supports.", "Post-Incident Activity",
              [("Secure code review before each release", "Protect"), ("Alert on spikes of SQL errors", "Detect"), ("Keep an inventory of internet-facing apps", "Identify"),
               ("A tested playbook for web breaches", "Respond"), ("Restore procedure for the portal from known-good builds", "Recover"),
               ("Executive ownership of application-security risk", "Govern")],
              ["Govern", "Identify", "Protect", "Detect", "Respond", "Recover"],
              "NIST SP 800-61 Rev. 3 frames incident response across all six CSF 2.0 Functions - IR isn't just 'Respond'."),
        ]}],
    "debrief": "Contain with the smallest blast radius, scope from logs, fix the root cause (not just the symptom), verify before restoring, and let Legal drive notification.",
}

# =========================================================================================== 6. cloud keys
SCENARIOS["cloud"] = {
    "title": "Keys in the Repo", "level": 2, "icon": "☁️",
    "blurb": "Overnight, Kestrel's cloud bill jumps by thousands of dollars. Someone found a key.",
    "vars": {"spend": ["$9,400", "$12,800", "$15,100"], "n": ["60", "84", "96"], "repo": ["kestrel-route-tools", "dispatch-helpers", "fleet-scripts"]},
    "hosts": [("Cloud account", "Kestrel's cloud tenant"), ("IAM user 'deploy-bot'", "service identity"), ("GPU instances", "unknown"), ("Code repo", "public on GitHub")],
    "days": [
        {"label": "Tuesday", "intro": "06:30. Two e-mails arrive at once.", "injects": [
            D("c1", "dev", "06:30", "A billing alert: {spend} of spend overnight - {n} GPU instances running in a region Kestrel never uses. And GitHub secret scanning: an access key for the "
                                    "'deploy-bot' cloud user was committed to the PUBLIC repo {repo} three days ago. What first?", "Containment",
              [O("Deactivate deploy-bot's access key now, snapshot and tag a sample of the rogue instances for evidence, then terminate them", 2,
                 "Cut the attacker's access first, keep enough evidence to investigate, then stop the cost.", {"contain": 15, "evidence": 10, "ops": 5},
                 {"IAM user 'deploy-bot'": "contained", "GPU instances": "offline"}, "key_off"),
               O("Make the repository private", 0, "The key was public for three days - it's already been copied. Rotate it.", {"contain": -10}),
               O("Terminate the instances only", 1, "Stops the bill for now, but the attacker still has the key and will launch more.", {"contain": 3, "evidence": -5},
                 {"GPU instances": "offline"}),
               O("Delete the whole cloud account", 0, "Destroys evidence and Kestrel's legitimate workloads.", {"ops": -25, "evidence": -20})],
              sets={"IAM user 'deploy-bot'": "compromised", "GPU instances": "compromised", "Code repo": "suspect"}),
            A("c2", "dev", "07:15", "Which log shows every API call the attacker made with that key?", "Detection & Analysis",
              "The cloud provider's API audit log (e.g. AWS CloudTrail)", ["The cloud provider's API audit log (e.g. AWS CloudTrail)", "The Windows Security log on a PC",
               "The office firewall log", "The GitHub billing page"],
              "Cloud control-plane activity lives in the provider's audit trail (AWS CloudTrail, Azure Activity Log, Google Cloud Audit Logs)."),
            D("c3", "soc", "09:00", "The audit log shows the attacker used the key to create a NEW user 'support-admin' with an access key of its own. Now what?", "Containment",
              [O("Disable 'support-admin' and its keys, then search the audit log for every other identity, key, role or policy the attacker created or changed", 2,
                 "Attackers add persistence so they survive a single key rotation. Hunt for all of it.", {"contain": 15}, flag="persistence"),
               O("Leave it - deploy-bot's key is off, so we're safe", 0, "The attacker's backdoor account still works.", {"contain": -20}),
               O("Reset the root account password only", 1, "Good hygiene, but it doesn't touch the attacker's IAM user.", {"contain": 2}),
               O("Ask GitHub to remove the commit", 1, "Worth doing, but the key is already out there - and it's not the current threat.", {})]),
            A("c4", "ciso", "11:00", "Under the cloud shared responsibility model, who is responsible for protecting deploy-bot's access key?", "Preparation",
              "Kestrel (the customer)", ["Kestrel (the customer)", "The cloud provider", "GitHub", "Nobody"],
              "The provider secures the cloud's infrastructure; the customer secures what they put in it - identities, keys, configurations and data."),
        ]},
        {"label": "Wednesday", "intro": "Day 2. The account is clean. The bill is negotiable with the provider. Now prevention.", "injects": [
            A("c5", "dev", "10:00", "Which change best prevents a repeat?", "Post-Incident Activity",
              "Scan code for secrets before it's pushed, and replace long-lived keys with short-lived role credentials", [
                  "Scan code for secrets before it's pushed, and replace long-lived keys with short-lived role credentials",
                  "Ask developers to be more careful", "Make all repos private and keep the keys", "Use a longer key"],
              "Prevent secrets reaching the repo (pre-commit / CI scanning), and remove long-lived keys entirely where possible."),
            R("c6", "ciso", "11:00", "Order the response steps the way they should have happened, for the playbook.", "Post-Incident Activity",
              ["Detect - billing alert and secret-scanning notice", "Contain - disable the leaked key", "Analyze - review the audit log for attacker actions",
               "Eradicate - remove attacker-created identities and resources", "Recover - restore normal operations and budgets", "Lessons learned - update the playbook and controls"],
              "The lifecycle in action. Note that analysis continues throughout - but cutting access comes before deep analysis when the key is actively abused."),
        ]}],
    "debrief": "Leaked keys are copied within minutes. Revoke first, collect evidence, hunt for persistence, and remove long-lived keys from code entirely.",
}

ORDER = ["orientation", "bec", "insider", "cloud", "webapp", "ransomware"]
