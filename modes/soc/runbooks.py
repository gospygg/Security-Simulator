"""Runbooks: the detailed, step-by-step procedures that sit UNDER the playbooks.

A playbook says WHAT has to happen and WHO decides (high level, by phase).
A runbook says exactly HOW to do one piece of it: where to click, what to type, what you should see,
what to decide, and what to write down.

Step fields
  t       short title
  do      exact instructions
  where   the tool / window (game name, with the real-world equivalent where it differs)
  cmds    {"spl"|"bash"|"powershell"|"python": command}
  expect  what normal / bad output looks like
  gate    (question, if_yes, if_no)  - a decision point, drawn as a diamond in the flow
  record  what to write in your case notes
"""

# ---------------------------------------------------------------- where things happen
SIEM = "Search"
INTEL = "Threat Intel page (Leo Park's feed)"
CAL = "Change Calendar page"
TERM = "Analyst workstation terminal (real SOC; in this mode use the SIEM search)"
PG = "Analyst workstation scripting (real SOC; the Decoder tool covers decoding here)"
MAIL = "Email / ticket to the right team"
TICKET = "The alert or case (Incident Review / Investigations)"
REPORT = "Case ▸ Report (Investigations)"
EDR = "EDR console (Defender / CrowdStrike in a real SOC) - practise it in 🔥 Incident Drills"
FW = "Firewall FW01 / DNS filter - change made by IR or the network team"
IDP = "Identity provider (Entra ID / Active Directory) - done by IR or the helpdesk"
PHONE = "Phone or Teams (out-of-band - never the possibly-compromised mailbox)"
NOTES = "Your notes (Notes panel) and the case timeline (Investigations)"
MAILGW = "Email gateway / Microsoft 365 message trace"

RUNBOOKS = {}


def S(t, do, where="", cmds=None, expect="", gate=None, record=""):
    return {"t": t, "do": do, "where": where, "cmds": cmds or {}, "expect": expect,
            "gate": list(gate) if gate else None, "record": record}


def RB(id, title, purpose, when, needs, steps, done):
    RUNBOOKS[id] = {"id": id, "title": title, "purpose": purpose, "when": when, "needs": needs, "steps": steps, "done": done}


# ================================================================ SHARED RUNBOOKS (used by many playbooks)
RB("RB-01", "Take ownership of an alert or ticket",
   "Make sure exactly one person owns the work and the SLA clock is visible.",
   "The first minute of every alert or ticket.",
   ["The alert / ticket ID", "The severity matrix (Playbooks ▸ Severity & SLA matrix)"],
   [S("Claim it", "Accept the ticket (Mail ▸ Accept) or set the alert to In progress in the SIEM queue. If someone else already owns it, stop and talk to them instead.",
      MAIL + " / SIEM ▸ Queue", expect="Your name is on it; nobody else is working it.", record="Time you took ownership (UTC)."),
    S("Note the SLA", "Look up the default severity for this alert type and its acknowledge / resolve times.",
      "Playbooks ▸ Severity & SLA matrix", expect="P1 = 15 min ack, P2 = 30 min, P3 = 4 h, P4 = next business day.",
      record="Default severity and the time you must have an answer by."),
    S("Read everything you were given", "Read the full alert or email: rule name, rule logic, host, user, source, time, any attached files. Write down every name, IP and time you see.",
      TICKET, expect="You can say in one sentence what the alert claims happened.", record="The one-sentence claim, in your words."),
    S("Open your notes", "Start notes now, not at the end: who/what/when, and a running list of what you check.",
      NOTES, record="Header: ticket ID, owner, start time, claim.")],
   "You own it, you know the deadline, and your notes have a header.")

RB("RB-02", "Validate the alert against the raw events",
   "Prove the alert is real by finding the actual log lines behind it - never trust the alert title alone.",
   "Before deciding anything about an alert.",
   ["Host, user, source IP and time from the alert"],
   [S("Search a window around the alert", "Search 15 minutes before to 15 minutes after the alert time, filtered on the host or source in the alert.",
      SIEM, {"spl": "index=* host=WEB01 earliest=-30m | table _time index sourcetype host user src_ip action _raw",
             "bash": "grep -n '203.0.113.7' *.log | head -50",
             "powershell": "Select-String -Path *.log -Pattern '203.0.113.7' | Select-Object -First 50"},
      expect="The events the rule describes are there, with matching times.",
      gate=("Do the raw events match what the alert claims?", "Continue to scoping.", "Possible false positive - check the rule logic and document why it misfired.")),
    S("Read the rule logic", "Open the alert detail and read the rule's logic line. Ask: does the evidence actually meet the threshold, or did a field get mis-parsed?",
      "SIEM ▸ alert ▸ Details", expect="E.g. rule = 'more than 20 failures in 5 minutes' and you count 340 failures in 4 minutes."),
    S("Check the clock", "Confirm the time zone of each log (UTC, server local, or no zone at all for syslog). Convert to UTC before comparing logs.",
      TERM, expect="All times in your notes are UTC.", record="Time zone of each source."),
    S("Look before and after", "Widen to 24 hours for the same host/source: when did it start, is it still going, what happened right after?",
      SIEM, {"spl": "index=* src_ip=203.0.113.7 earliest=-24h | timechart span=1h count by index"},
      expect="First seen, last seen, and whether activity is ongoing.", record="First seen / last seen (UTC), ongoing yes/no.")],
   "You can point to the exact log lines that prove (or disprove) the alert, with UTC times.")

RB("RB-03", "Enrich an indicator (IP, domain, hash, account)",
   "Add context so you know whether an indicator is normal, internal, known-bad or unknown.",
   "Every IP, domain, file hash or account that appears in an alert.",
   ["The indicator", "Asset list / host roles (Network Map)"],
   [S("Internal or external?", "IPs: 10.x, 172.16-31.x and 192.168.x are internal (RFC 1918). 192.0.2.x, 198.51.100.x and 203.0.113.x are the game's 'internet'.",
      TERM, {"python": "import ipaddress\nfor ip in ['10.0.4.12', '203.0.113.7']:\n    print(ip, 'internal' if ipaddress.ip_address(ip).is_private else 'external')"},
      expect="Each IP labelled internal or external.",
      gate=("Is the source internal?", "An internal machine is doing this - treat that host as possibly compromised.", "External - check reputation next.")),
    S("Threat-intel lookup", "Look up the indicator in the intel feed: reputation, first seen, related campaigns, hosting provider/ASN.",
      INTEL, expect="Known-bad (malicious), suspicious (new / hosting provider / Tor), or clean / known service.",
      record="Intel verdict and source for each indicator."),
    S("Asset and account context", "What is the host (server, workstation, DC)? Who owns it? Is the account a person, an admin or a service account?",
      "Network Map / Playbooks ▸ asset notes", expect="DC01, DB01, WEB01, BKP01 and admin accounts raise the severity."),
    S("Seen before?", "Search 30 days for the indicator. Has it fired before, and what was decided?",
      SIEM, {"spl": "index=* (src_ip=203.0.113.7 OR dest_ip=203.0.113.7) earliest=-30d | stats count min(_time) as first max(_time) as last by index"},
      expect="Either a known history (and a past verdict) or 'never seen before'.", record="History: count, first/last seen, past verdicts.")],
   "Every indicator in the case is labelled internal/external, has an intel verdict and a history.")

RB("RB-04", "Decide the verdict and severity",
   "Turn your evidence into a decision you can defend in one sentence.",
   "After validating and enriching, before acting.",
   ["Your evidence", "Playbooks ▸ Triage procedure", "Playbooks ▸ Severity & SLA matrix"],
   [S("Pick the verdict", "True positive (malicious), benign true positive (real but authorised), or false positive (rule misfired).",
      NOTES, expect="One verdict plus the evidence that proves it.",
      gate=("Can you prove it's harmless (change ticket, owner confirmation, log line)?", "Benign TP / FP - document the proof and close (RB-12).", "Treat it as a true positive.")),
    S("Check for success", "Did the attack WORK? A successful login, a 200 with data, a process that ran, a connection that got out.",
      SIEM + " / " + TERM, expect="Yes with evidence, or no with what you checked.",
      gate=("Did it succeed?", "Raise severity one level (usually P2+) and escalate.", "Keep the default severity.")),
    S("Set severity", "Start at the playbook default. Raise it for: success, critical assets (DC01/DB01/WEB01/BKP01), admin accounts, spread, data leaving. When unsure, pick the higher one.",
      "Playbooks ▸ Severity & SLA matrix", expect="P1-P4 with a reason.", record="Verdict + severity + one-sentence reason.")],
   "Verdict and severity written down with the evidence behind them.")

RB("RB-05", "Escalate to Incident Response",
   "Hand a real incident to IR so they can act immediately without asking you questions.",
   "Any P1/P2, confirmed compromise, or action you aren't authorised to take.",
   ["Verdict, severity, evidence, indicators (defanged)"],
   [S("Write the escalation", "Use the 7-part format: one-line summary, severity + why, what/where/when (UTC), evidence, IOCs (defanged), what you already did, what you need from them.",
      TICKET + " / " + MAIL, expect="Someone who has never seen the case can act on it.",
      record="The escalation text itself."),
    S("Send it to the right people", "IR (Sam) gets every confirmed compromise and every P1/P2. Copy the SOC Lead (Maya). Indicators also go to Threat Intel (Leo).",
      MAIL, expect="IR acknowledges."),
    S("Ping for P1/P2", "For P1/P2, also call or message IR directly - a ticket alone can sit unread.", PHONE,
      gate=("Did IR acknowledge within the SLA?", "Keep supporting them - you stay on the case until they say otherwise.", "Escalate to the SOC Lead (Maya) - never let a P1/P2 sit.")),
    S("Keep working", "Escalating doesn't end your job: keep collecting evidence, answer IR's questions, update the ticket.", NOTES,
      record="Time escalated, who acknowledged, time acknowledged.")],
   "IR has acknowledged and has everything they need.")

RB("RB-06", "Isolate a host (network containment)",
   "Cut an infected machine off the network while keeping it powered on for evidence.",
   "Malware ran, the host beacons to C2, ransomware, or the attacker has a shell on it.",
   ["IR approval for servers (WEB01, DB01, DC01, BKP01)", "The host name"],
   [S("Check the business impact first", "Isolating a server takes a service down (e.g. WEB01 = the public site). Workstations: isolate, then tell the user's manager. Servers: get IR / SOC Lead approval first.",
      "Network Map (hover a host for its impact)",
      gate=("Is it a critical server?", "Get approval from IR / SOC Lead before isolating.", "Isolate now - speed matters more.")),
    S("Isolate with the EDR", "Use the EDR's 'Isolate device' / 'Network contain' action. It blocks all traffic except to the EDR console, so you can still investigate.",
      EDR, expect="Host shows 'Isolated'; its connections stop in proxy / firewall logs."),
    S("Do NOT power it off", "Memory holds running malware, network connections and sometimes encryption keys. Shutting down destroys that evidence.", EDR),
    S("Verify", "Search for any new traffic from the host after the isolation time.", SIEM,
      {"spl": "index=proxy OR index=firewall host=WS01 earliest=-15m | stats count by index"},
      expect="Zero new outbound events after isolation.", record="Host, isolation time (UTC), who approved, verification result.")],
   "The host is isolated, verified, powered on, and the time is recorded.")

RB("RB-07", "Block an indicator (IP, domain, URL, hash)",
   "Stop new connections to or from attacker infrastructure.",
   "A confirmed-bad external IP, domain, URL or file hash.",
   ["The indicator", "Proof it's malicious", "Confirmation it isn't ours or a shared service"],
   [S("Make sure it's safe to block", "Never block internal ranges, your own domains, or huge shared services (a whole cloud provider, google.com). A wrong block is an outage.",
      INTEL, gate=("Is it internal, ours, or a shared service?", "Don't block - escalate to IR for a narrower control.", "Safe to block.")),
    S("Find ALL related indicators first", "Attackers have more than one IP/domain. Block the whole set together, or they simply switch.",
      SIEM, {"spl": "index=dns OR index=proxy host=WS01 earliest=-24h | stats count by dest_domain | sort -count"},
      expect="A list of every domain/IP the attacker used.", record="Full indicator list."),
    S("Request the block", "Send the defanged list, with evidence, to IR / network team (they make the FW01 / DNS / proxy change). Hashes go to the EDR blocklist.",
      FW, expect="Change confirmed with a time."),
    S("Verify the block works", "Look for blocked / denied events for the indicator after the change.", SIEM,
      {"spl": "index=firewall dest_ip=203.0.113.7 earliest=-15m | stats count by action"},
      expect="action=blocked (or deny) after the change time; no more 'allowed'.",
      record="Indicators blocked, where, change time, verification.")],
   "Every related indicator is blocked, verified, and recorded.")

RB("RB-08", "Respond to a compromised account",
   "Kick the attacker out of an account and keep them out.",
   "A login the user didn't make, stolen credentials, or an account an attacker created/used.",
   ["Account name", "IR approval for admin / service accounts"],
   [S("Confirm with the user out-of-band", "Call or message the user (not by email - the mailbox may be compromised): was that you?",
      PHONE, gate=("Did the user make that login?", "Document their confirmation and close as benign.", "Treat the account as compromised.")),
    S("Reset the password AND revoke sessions", "A password reset alone doesn't end existing sessions or tokens. Revoke all sessions/refresh tokens too.",
      IDP, expect="All active sessions ended; next sign-in requires the new password."),
    S("Check MFA and mailbox", "Remove MFA methods the user didn't add; remove inbox rules that forward or delete mail.", IDP,
      expect="Only the user's own MFA devices remain; no hidden forwarding rules."),
    S("Disable instead, if needed", "Service accounts or attacker-created accounts: disable (don't delete - deleting destroys evidence).", IDP),
    S("Review what the account did", "Everything the account did since the first malicious login: logons, files, emails, admin changes.",
      SIEM, {"spl": "index=* user=alice earliest=-7d | stats count by index action host | sort -count"},
      record="Account, first malicious use, actions taken (reset/revoke/disable) with times, what it accessed.")],
   "The attacker has no working credentials, sessions or MFA method, and the account's activity is documented.")

RB("RB-09", "Collect and preserve evidence",
   "Collect evidence in a way that proves it wasn't changed.",
   "Any P1/P2 case, or anything that could become an HR or legal matter.",
   ["Somewhere to store evidence (read-only)", "Chain of custody form (Playbooks ▸ Evidence handling)"],
   [S("Collect in order of volatility", "Most fragile first: memory → network connections & running processes → temp files → disk → logs → backups.",
      EDR, expect="Memory image and process/connection lists taken BEFORE any reboot or reimage."),
    S("Hash every item", "SHA-256 each evidence file the moment you collect it.", TERM,
      {"bash": "sha256sum evidence/* | tee evidence_hashes.txt",
       "powershell": "Get-FileHash .\\evidence\\* -Algorithm SHA256 | Export-Csv evidence_hashes.csv -NoTypeInformation",
       "python": "import hashlib, pathlib\nfor p in sorted(pathlib.Path('evidence').iterdir()):\n    print(hashlib.sha256(p.read_bytes()).hexdigest(), p.name)"},
      expect="One 64-character hash per file.", record="File name, SHA-256, collection time."),
    S("Start the chain of custody", "For each item: what it is, where it came from, who collected it, when, where it's stored. Every hand-off gets a new line.",
      NOTES, record="Chain of custody entries."),
    S("Work on copies only", "Analyse a copy. Store the original read-only. Re-hash before handing over to prove it's unchanged.", TERM,
      gate=("Does the re-hash match the original?", "Evidence is intact.", "Stop - document the mismatch and tell IR.")),
    S("Preserve the logs", "Export the relevant log time range from the SIEM before retention deletes it.", SIEM + " ▸ Export",
      record="Exported files and their hashes.")],
   "Every evidence item is hashed, logged in the chain of custody, and stored safely.")

RB("RB-10", "Remove attacker persistence",
   "Find and remove every way the attacker set up to get back in.",
   "Eradication phase, after containment, with IR.",
   ["The host is contained", "Evidence already collected (RB-09)"],
   [S("Scheduled tasks and services", "Windows: new scheduled tasks (Event 4698) and services (7045 / 4697). Linux: cron entries and systemd units.",
      SIEM + " / " + EDR, {"spl": "index=wineventlog (EventCode=4698 OR EventCode=7045 OR EventCode=4697) host=WS01 | table _time EventCode user _raw",
                           "powershell": "Get-ScheduledTask | Where-Object { $_.Date -gt (Get-Date).AddDays(-7) } | Select TaskName,TaskPath,Date",
                           "bash": "crontab -l; ls -la /etc/cron.* /var/spool/cron 2>/dev/null; systemctl list-unit-files --state=enabled"},
      expect="A list of anything created during the incident window."),
    S("Run keys and startup", "Registry Run / RunOnce keys and Startup folders.", EDR,
      {"powershell": "Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Run','HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Run'"}),
    S("Accounts and keys", "New local/domain accounts, added group members, new SSH keys in ~/.ssh/authorized_keys.", TERM,
      {"bash": "cat ~/.ssh/authorized_keys; grep -E 'useradd|new user' /var/log/auth.log",
       "spl": "index=wineventlog (EventCode=4720 OR EventCode=4728 OR EventCode=4732) | table _time user target_user group"}),
    S("Web shells", "New .php/.aspx/.jsp files in the web root, especially uploads folders.", TERM,
      {"bash": "find /var/www -newer /var/www/index.html -name '*.php' -ls"}),
    S("Remove and verify", "Remove each item (with IR), then re-check. Anything left means the attacker can come back.", EDR,
      gate=("Is anything still there after re-checking?", "Remove it and check again - or reimage instead (RB-11).", "Persistence cleared."),
      record="Each persistence item: what, where, removed when, by whom.")],
   "Every persistence mechanism found is removed and a re-check comes back clean.")

RB("RB-11", "Reimage, restore and return to service",
   "Rebuild affected systems to a known-good state and bring them back safely.",
   "Recovery phase - only after containment, evidence and eradication.",
   ["Evidence collected", "A clean backup or golden image", "The entry point is fixed (patched / password reset)"],
   [S("Choose rebuild vs clean", "If malware ran with admin rights, rebuilding is safer than cleaning - you can't be sure you found everything.", "IR decision",
      gate=("Did the attacker have admin/root on it?", "Reimage from a known-good image.", "Cleaning may be enough - IR decides.")),
    S("Pick a clean backup", "Choose a backup from BEFORE the first malicious activity (your timeline gives the time).", "Backup console (BKP01)",
      expect="Backup timestamp earlier than first-seen."),
    S("Fix the way in first", "Patch the hole, reset the stolen passwords, close the exposed port - or the attacker walks straight back in.", "IR / system owner"),
    S("Restore and release", "Restore, then release from isolation. Tell the user / owner.", EDR),
    S("Watch closely", "Monitor the host and accounts for at least a few days for the same indicators.", SIEM,
      {"spl": "index=* host=WS01 (dest_domain=*badsite* OR src_ip=203.0.113.7) earliest=-24h"},
      expect="No return of the attacker's indicators.", record="Restore point, release time, monitoring period and result.")],
   "The system is back in service from a clean state, the entry point is fixed, and monitoring is in place.")

RB("RB-12", "Write the report and close the case",
   "Leave a record someone can understand in six months with no other context.",
   "Every case - true positive, benign or false positive.",
   ["Your notes", "Playbooks ▸ Incident report guide"],
   [S("Build the timeline", "Oldest first, UTC, one fact per line: first malicious event, detection, each action you took.", NOTES,
      expect="A timeline with no gaps you can't explain."),
    S("Write scope and IOCs", "Hosts, accounts and data affected - and what you checked that was CLEAN. IOCs defanged.", REPORT),
    S("Answer the case questions", "Answer what the requester asked, using numbers not adjectives ('412 failures in 9 minutes').", REPORT),
    S("Write the summary last", "2-3 sentences: what happened, how bad, current status.", REPORT),
    S("Close with the right verdict", "True positive / benign TP / false positive + final severity. Add tuning or recommendation notes.", REPORT,
      record="Report submitted; verdict; final severity.")],
   "Report submitted with timeline, scope, IOCs, actions, verdict and recommendations.")

RB("RB-13", "Lessons learned and detection tuning",
   "Make the next one faster, or stop a noisy rule wasting everyone's time.",
   "After every P1/P2, and whenever a rule produced a false positive.",
   ["The closed report"],
   [S("What went well / badly", "One line each: detection, response speed, communication, tools.", NOTES),
    S("Find the root cause", "Why could it happen? (weak password, missing patch, no MFA, user clicked)", NOTES),
    S("Request detection changes", "Noisy rule → tuning request with the exact benign pattern. Missed attack → new detection idea with the log source and logic.",
      "Ticket to detection engineering", record="Tuning / detection request text."),
    S("Update the playbook", "If a step was missing or wrong, propose the change to the SOC Lead.", "SOC Lead (Maya)")],
   "At least one concrete improvement is written and sent.")

# ================================================================ PLAYBOOK-SPECIFIC RUNBOOKS
RB("RB-BRUTE-1", "Analyse failed logins and find any success",
   "Find who is attacking, how hard, against which accounts - and whether any attempt worked.",
   "Brute-force / password-spraying alerts or tickets (SSH auth.log, Windows 4625).",
   ["auth.log or the SIEM auth index"],
   [S("Count failures per source", "Count 'Failed password' lines per source IP, highest first.", TERM + " / " + SIEM,
      {"bash": "grep 'Failed password' auth.log | grep -oE 'from [0-9.]+' | awk '{print $2}' | sort | uniq -c | sort -rn | head",
       "powershell": "Select-String auth.log -Pattern 'Failed password.* from ([\\d.]+)' | ForEach-Object { $_.Matches[0].Groups[1].Value } | Group-Object | Sort-Object Count -Descending | Select -First 10 Count,Name",
       "python": "import re\nfrom collections import Counter\nc = Counter(m.group(1) for l in open('auth.log') if (m := re.search(r'Failed password.* from ([\\d.]+)', l)))\nfor ip, n in c.most_common(10):\n    print(n, ip)",
       "spl": "index=auth action=failure | stats count by src_ip | sort -count"},
      expect="A few IPs with dozens or hundreds of failures = attackers.", record="Attacker IPs with counts."),
    S("Guessing or spraying?", "Count distinct accounts per attacker. Many tries on one account = guessing (T1110.001). A few tries on many accounts = spraying (T1110.003).",
      SIEM, {"spl": "index=auth action=failure | stats count dc(user) as accounts values(user) as users by src_ip | sort -count",
             "bash": "grep 'Failed password' auth.log | grep '203.0.113.7' | grep -oE 'for (invalid user )?[^ ]+' | awk '{print $NF}' | sort | uniq -c | sort -rn"},
      expect="'invalid user' + junk names (admin, test, oracle) = wordlist; real names (alice, deploy) = targeted."),
    S("Look for a success FROM THE ATTACKERS", "Search for 'Accepted' lines (or Windows 4624) from the attacking IPs only. Normal users succeed all day - only the attackers' successes matter.",
      TERM + " / " + SIEM, {"bash": "grep 'Accepted' auth.log | grep -E '203\\.0\\.113\\.7|198\\.51\\.100\\.9'",
                            "powershell": "Select-String auth.log -Pattern 'Accepted.*(203\\.0\\.113\\.7|198\\.51\\.100\\.9)'",
                            "python": "attackers = {'203.0.113.7', '198.51.100.9'}\nfor l in open('auth.log'):\n    if 'Accepted' in l and any(ip in l for ip in attackers):\n        print(l, end='')",
                            "spl": "index=auth action=success [search index=auth action=failure | stats count by src_ip | where count > 20 | fields src_ip]"},
      expect="Usually nothing. One line = the attacker is IN.",
      gate=("Did any attacking IP get an 'Accepted' line?", "Compromise: note the account + time, raise to P2, escalate (RB-05) and respond to the account (RB-08).", "Attempt failed: stays P3."),
      record="Success yes/no, with the exact line if yes."),
    S("Time window", "First and last attempt per attacker; is it still happening?", TERM,
      {"bash": "grep '203.0.113.7' auth.log | sed -n '1p;$p'", "spl": "index=auth src_ip=203.0.113.7 | stats min(_time) as first max(_time) as last count"},
      record="First / last attempt (UTC), ongoing yes/no."),
    S("If it worked: what next?", "Everything the account did after the successful login: commands, sudo, new users, new SSH keys, outbound connections.",
      SIEM, {"spl": "index=auth user=deploy earliest=-24h | table _time host action src_ip _raw",
             "bash": "grep -E 'deploy|sudo|useradd' auth.log | awk '$0 >= \"Nov 20 10:04\"'"})],
   "You have attacker IPs + counts, the accounts targeted, the time window, and a proven yes/no on success.")

RB("RB-PHISH-1", "Analyse a reported email",
   "Decide whether a reported email is phishing and pull out its indicators - without clicking anything.",
   "A user reports an email, or the gateway flags one.",
   ["The original email as .eml (with full headers)"],
   [S("Get the original", "Ask for the email as an attachment (.eml / 'Report phishing' button), not a forward or screenshot - forwards lose the headers.", MAIL),
    S("Read the key headers", "Compare From, Reply-To and Return-Path. Read Authentication-Results for spf=, dkim=, dmarc=. Find the first external 'Received:' hop.",
      TERM, {"bash": "grep -iE '^(from|reply-to|return-path|received|authentication-results|subject):' message.eml",
             "powershell": "Select-String message.eml -Pattern '^(From|Reply-To|Return-Path|Received|Authentication-Results|Subject):'"},
      expect="Mismatched Reply-To or spf/dmarc=fail are strong phishing signs. A 'pass' only proves the domain is real, not safe."),
    S("Check the sender domain", "Look-alike? (kestre1logistics.example, kestrel-logistics.co, rn instead of m). Recently registered?", INTEL,
      gate=("Look-alike or newly registered domain?", "Strong phishing indicator.", "Keep checking the content.")),
    S("Extract and defang links and attachments", "Pull every URL and attachment name/hash. Defang before pasting anywhere.", TERM,
      {"bash": "grep -oE 'https?://[^\" <>]+' message.eml | sort -u | sed 's/http/hxxp/; s/\\./[.]/g'",
       "python": "import re\nfor u in sorted(set(re.findall(r'https?://[^\\s\"<>]+', open('message.eml').read()))):\n    print(u.replace('http', 'hxxp').replace('.', '[.]'))"},
      record="Defanged URLs, domains, attachment names + SHA-256."),
    S("Check them safely", "Reputation lookup and sandbox detonation. NEVER open them on your workstation.", INTEL + " / sandbox",
      gate=("Malicious or credential-harvesting?", "Phishing confirmed - scope it (RB-PHISH-2).", "If clearly legitimate marketing/notification, close as benign and tell the user thanks.")),
    S("Decide", "Verdict + one sentence why (e.g. 'Look-alike domain, DMARC fail, link to fake M365 login').", NOTES)],
   "Verdict decided, indicators extracted and defanged.")

RB("RB-PHISH-2", "Scope a phishing campaign",
   "Find everyone who received it, who clicked, and who gave away credentials.",
   "Phishing confirmed.",
   ["Sender, subject, URLs/domains"],
   [S("Find all recipients", "Search the mail logs for the sender, subject or URL.", MAILGW,
      expect="A list of recipients and delivery status.", record="Recipient count and names."),
    S("Find who clicked", "Search proxy and DNS logs for the phishing domain.", SIEM,
      {"spl": "index=proxy OR index=dns (dest_domain=*login-micros0ft* OR query=*login-micros0ft*) | stats count min(_time) as first by host user",
       "bash": "grep -c 'login-micros0ft' proxy.log dns.log"},
      gate=("Did anyone visit the link?", "Contact each one out-of-band now.", "Purge and block; no user follow-up needed.")),
    S("Find who entered credentials", "After a click, check sign-in logs for that user: new IP, new location, MFA prompts.", SIEM,
      {"spl": "index=signin user=alice earliest=-24h | table _time src_ip city country result mfa"},
      gate=("Credentials likely entered?", "Compromised account: RB-08, and escalate P2 (RB-05).", "User clicked only - check the host for downloads.")),
    S("Purge and block", "Remove the email from all mailboxes; block sender, domain and URLs (RB-07).", MAILGW,
      record="Purge time, blocks, users contacted.")],
   "Every recipient, clicker and credential-loss is known and handled.")

RB("RB-MAL-1", "Investigate a malware detection",
   "Find out whether malware ran, what it did, and whether it's anywhere else.",
   "AV/EDR alert or a hash that matches threat intel.",
   ["Host, user, file path, SHA-256 from the alert"],
   [S("Blocked or ran?", "Read the action in the alert: quarantined/blocked vs detected/allowed.", "SIEM ▸ alert / " + EDR,
      {"spl": "index=edr host=WS01 earliest=-24h | table _time process parent cmd sha256 action signature"},
      gate=("Did it execute (allowed / detected only)?", "Treat the host as infected: isolate (RB-06) and escalate P2.", "Blocked: confirm nothing else ran, then lower severity.")),
    S("Confirm the hash", "Hash the file yourself (from quarantine or a copy).", TERM,
      {"bash": "sha256sum suspicious.exe", "powershell": "Get-FileHash suspicious.exe -Algorithm SHA256",
       "python": "import hashlib\nprint(hashlib.sha256(open('suspicious.exe', 'rb').read()).hexdigest())"},
      expect="Matches the alert's SHA-256."),
    S("What is it?", "Intel lookup on the hash: family and capability (stealer, loader, RAT, ransomware).", INTEL,
      record="Family, capability, intel source."),
    S("How did it arrive?", "Parent process and file path: Outlook/browser + Downloads = email/web; explorer + E:\\ = USB.", EDR),
    S("What ran after?", "Child processes, new services/tasks, outbound connections in the minutes after execution.", SIEM,
      {"spl": "index=edr host=WS01 earliest=-2h | table _time process parent cmd\nindex=proxy host=WS01 earliest=-2h | stats count by dest_domain"}),
    S("Is it anywhere else?", "Hunt the hash and its C2 domains across every host.", SIEM,
      {"spl": "index=edr sha256=<HASH> | stats count by host\nindex=dns query=*<c2-domain>* | stats count by host"},
      gate=("Found on other hosts?", "Spread - raise to P1 and escalate now.", "Single host."), record="Hosts with the hash / C2 contact.")],
   "You know if it ran, what it is, how it arrived, what it did and where else it is.")

RB("RB-PS-1", "Decode and assess suspicious PowerShell",
   "Turn an encoded command into readable text and decide what it does.",
   "Encoded / hidden PowerShell alert (EDR, 4688, 4104).",
   ["The full command line"],
   [S("Get the full command line", "From the EDR event or Event 4688/4104 - not the truncated alert title.", SIEM,
      {"spl": "index=edr process=powershell.exe host=WS01 | table _time user parent cmd"}),
    S("Decode -EncodedCommand", "The text after -enc / -EncodedCommand is Base64 of UTF-16LE.", PG,
      {"python": "import base64\nprint(base64.b64decode('BASE64HERE').decode('utf-16-le'))",
       "powershell": "[Text.Encoding]::Unicode.GetString([Convert]::FromBase64String('BASE64HERE'))",
       "bash": "echo 'BASE64HERE' | base64 -d | iconv -f UTF-16LE -t UTF-8"},
      expect="Readable PowerShell. Look for IEX, DownloadString, Invoke-WebRequest, URLs, -w hidden."),
    S("Read what it does", "Download cradle (IEX (New-Object Net.WebClient).DownloadString(...)) = fetches and runs code from the internet. Add-MpPreference -ExclusionPath = disables Defender for a folder.", NOTES,
      gate=("Does it download or run code / weaken defences?", "Malicious: isolate (RB-06), block URL (RB-07), escalate P2.", "Check whether it's IT's known admin script (change calendar).")),
    S("Check the parent process", "WINWORD/EXCEL/OUTLOOK → powershell = macro/phishing (very bad). explorer = the user ran it. services/svchost = persistence or IT tooling.", SIEM),
    S("Extract IOCs", "URLs, IPs, file names from the decoded script - defanged.", NOTES, record="Full command, decoded command, parent, IOCs.")],
   "Decoded, understood, parent known, IOCs extracted, decision made.")

RB("RB-ADMIN-1", "Verify a new privileged account or group change",
   "Decide whether an admin change was approved IT work or an attacker giving themselves power.",
   "Events 4720, 4728/4732/4756, 4672 on sensitive groups.",
   ["The event (actor, target, group, time)"],
   [S("Read the event", "Subject = who made the change. Target = the account. Group = which group (Domain Admins? Administrators?).", SIEM,
      {"spl": "index=wineventlog (EventCode=4720 OR EventCode=4728 OR EventCode=4732 OR EventCode=4756) | table _time host user target_user group"}),
    S("Find the approved change", "Look for a change ticket or calendar entry matching the account, group and time.", CAL,
      gate=("Is there an approved change that matches?", "Benign TP - document the ticket and close.", "Suspicious - continue.")),
    S("Check the actor", "Where did the actor log in from, and when? RDP (logon type 10) from an unusual host or at 3 AM is suspicious.", SIEM,
      {"spl": "index=wineventlog EventCode=4624 user=<actor> earliest=-24h | table _time host src_ip logon_type"}),
    S("What has the new account done?", "Its logons and actions since creation.", SIEM,
      {"spl": "index=* (user=svc_update OR target_user=svc_update) | sort _time | table _time index host action _raw"},
      record="Actor, target, group, time, change-ticket match (or none), activity since.")],
   "You know who changed what, whether it was approved, and what happened since.")

RB("RB-TRAVEL-1", "Investigate an impossible-travel / risky sign-in",
   "Work out whether a strange sign-in was the real user or someone with their password.",
   "Two sign-ins too far apart for the time between, or a sign-in from a new country/ASN.",
   ["Account name and the two sign-ins"],
   [S("List 7 days of sign-ins", "Time, IP, city/country, ISP, MFA result.", SIEM,
      {"spl": "index=signin user=alice earliest=-7d | table _time src_ip city country isp result mfa | sort _time"}),
    S("Explain the locations", "Is one of them the corporate VPN exit, a mobile carrier, or a cloud provider? VPN users often 'appear' in another city.", INTEL + " / VPN logs",
      {"spl": "index=vpn user=alice earliest=-24h | table _time src_ip city assigned_ip"},
      gate=("Is there an innocent explanation (VPN, travel, mobile)?", "Confirm with the user and close as benign.", "Continue - it may be stolen credentials.")),
    S("Check MFA", "Passed, failed, or not required? 'Passed' from a hosting IP can mean an MFA-fatigue or token-theft attack.", SIEM),
    S("Ask the user out-of-band", "Phone/Teams: 'Did you sign in from X at Y?'", PHONE,
      gate=("Does the user recognise it?", "Close as benign with their confirmation.", "Compromised: RB-08 and escalate P2.")),
    S("Check what happened after", "New inbox rules, forwarding, MFA method added, password change, mass downloads.", SIEM,
      record="Both sign-ins, explanation or lack of one, user's answer, post-login actions.")],
   "You can say who made the sign-in and what was done with it.")

RB("RB-WEB-1", "Analyse a web attack and prove success or failure",
   "Find the attack requests in web logs and decide whether any of them worked.",
   "WAF alert, scanner user-agents, SQLi/XSS/traversal strings.",
   ["access.log or the SIEM web index"],
   [S("Find attack patterns", "Search for payload keywords and tool user-agents.", TERM + " / " + SIEM,
      {"bash": "grep -iE \"union|select|%27|<script|%3cscript|\\.\\./|sqlmap|nikto|gobuster\" access.log | head -30",
       "powershell": "Select-String access.log -Pattern 'union|select|%27|<script|%3cscript|\\.\\./|sqlmap|nikto|gobuster' | Select -First 30",
       "spl": "index=web (uri=*union* OR uri=*%27* OR uri=*../* OR useragent=*sqlmap* OR useragent=*nikto*) | stats count by src_ip useragent"},
      record="Attacker IPs, tools, payload types."),
    S("What did the server answer?", "Status codes for the attacker's requests.", TERM,
      {"bash": "grep '198.51.100.7' access.log | awk '{print $9}' | sort | uniq -c | sort -rn",
       "spl": "index=web src_ip=198.51.100.7 | stats count by status"},
      expect="Mostly 404/403 = probing that failed. 200s on payload URLs need a closer look."),
    S("Compare response sizes", "A 200 to a UNION/traversal request with a much bigger response than normal means data came back.", TERM,
      {"bash": "grep '198.51.100.7' access.log | grep -i union | awk '{print $9, $10, $7}'"},
      gate=("Payload request with 200 + unusually large size?", "Exploitation likely succeeded - P2, escalate (RB-05).", "Probably failed - keep checking for a web shell.")),
    S("Look for a web shell or follow-up", "Requests to a newly appeared script file (e.g. /uploads/x.php?cmd=) after the attack.", TERM,
      {"bash": "grep -E '\\.(php|aspx|jsp)\\?(cmd|c|exec)=' access.log",
       "spl": "index=web uri=*.php?cmd=* OR uri=*.php?c=* | table _time src_ip uri status"},
      gate=("Web shell activity found?", "Server compromised: escalate P2/P1, contain WEB01 with IR approval.", "No foothold found.")),
    S("Check the server's own behaviour", "Is WEB01 making outbound connections it never made before?", SIEM,
      {"spl": "index=firewall src_ip=<WEB01 IP> action=allowed earliest=-24h | stats count by dest_ip dest_port"},
      record="Success evidence (or what you checked), web shell yes/no, outbound activity.")],
   "Attack requests found, and a proven answer on whether they worked.")

RB("RB-SCAN-1", "Assess a port scan",
   "Decide whether a scan is internet background noise or a real threat.",
   "Firewall shows one source touching many ports or hosts.",
   ["Firewall logs"],
   [S("Distinct ports and hosts per source", "", TERM + " / " + SIEM,
      {"spl": "index=firewall | stats dc(dest_port) as ports dc(dest_ip) as hosts count by src_ip | sort -ports",
       "bash": "awk '{print $4, $6}' fw.log | sort -u | awk '{print $1}' | uniq -c | sort -rn | head"},
      expect="One source with dozens of distinct ports = scanner."),
    S("Internal or external source?", "See RB-03 step 1.", TERM,
      gate=("Is the scanner internal?", "An internal host is doing recon - possible compromise: escalate P2 and investigate that host.", "External: usually background noise.")),
    S("Did anything get through?", "Look for ALLOWED connections from the scanner, especially to unusual ports.", SIEM,
      {"spl": "index=firewall src_ip=203.0.113.50 action=allowed | stats count by dest_ip dest_port"},
      gate=("Any allowed connection to an unexpected port?", "Investigate that service for exploitation attempts.", "Document and close (block if persistent).")),
    S("Check the calendar", "Authorised scans (vulnerability scanner, pentest) are on the change calendar.", CAL,
      record="Source, ports/hosts, allows, internal/external, calendar match.")],
   "Scan classified as noise, authorised, or a real threat.")

RB("RB-BEACON-1", "Confirm C2 beaconing",
   "Prove that a host is calling home to an attacker on a schedule.",
   "Regular, repeated connections from one host to one external destination.",
   ["Proxy / DNS / connection logs"],
   [S("Repeated destinations per host", "", SIEM,
      {"spl": "index=proxy | stats count by host dest_domain | sort -count",
       "bash": "awk '{print $2, $5}' conn.log | sort | uniq -c | sort -rn | head"}),
    S("Measure the interval", "Calculate the time between connections. Malware is clockwork (small jitter); humans are random.", PG,
      {"python": "import statistics as s\nt = [float(l.split()[0]) for l in open('conn.log') if 'evil.example' in l]\nd = [b - a for a, b in zip(t, t[1:])]\nprint('mean', round(s.mean(d), 1), 'stdev', round(s.pstdev(d), 1))"},
      expect="Mean ~60 s / 300 s with a stdev of a few seconds = beacon.",
      gate=("Low-jitter regular interval to an unknown destination?", "Probable C2 - continue.", "Likely legitimate (update checker, monitoring) - verify the destination.")),
    S("Enrich the destination", "Domain age, reputation, hosting.", INTEL),
    S("Find the process", "Which process makes the connection? Unsigned, in AppData/Temp = bad.", EDR,
      {"spl": "index=edr host=WS01 | table _time process parent cmd signed"},
      record="Host, destination, interval/jitter, first seen, process.")],
   "Beacon confirmed or ruled out, with the process responsible.")

RB("RB-DNS-1", "Investigate DNS tunneling / DGA",
   "Spot data hidden in DNS queries or malware searching for its C2.",
   "Long random subdomains, many unique subdomains, many NXDOMAIN or TXT queries.",
   ["DNS logs"],
   [S("Unique subdomains per base domain", "", SIEM,
      {"spl": "index=dns | eval base=mvindex(split(query,\".\"),-2).\".\".mvindex(split(query,\".\"),-1) | stats dc(query) as uniq count by base | sort -uniq",
       "bash": "awk '{print $3}' dns.log | awk -F. '{print $(NF-1)\".\"$NF}' | sort | uniq -c | sort -rn | head"},
      expect="Hundreds of unique subdomains under one rare domain = tunneling."),
    S("Longest query names", "Tunnels pack data into labels: 40+ random characters.", SIEM,
      {"spl": "index=dns | eval len=len(query) | sort -len | head 20 | table _time host query len",
       "bash": "awk '{print length($3), $3}' dns.log | sort -rn | head"}),
    S("NXDOMAIN per host", "DGA malware tries many random domains that don't exist.", SIEM,
      {"spl": "index=dns rcode=NXDOMAIN | stats count dc(query) by host | sort -count"},
      gate=("Tunneling or DGA pattern confirmed?", "Isolate the host (RB-06), sinkhole/block the domain (RB-07), escalate P2.", "Check known services (CDN, AV cloud lookups) and close.")),
    S("Estimate data volume", "Sum of query lengths to the tunnel domain ≈ data sent.", SIEM,
      {"spl": "index=dns query=*.tunnel-domain.top | stats sum(query_len) as bytes count by host"},
      record="Host, domain, query count, examples (defanged), estimated bytes.")],
   "Pattern confirmed or ruled out, host identified, data volume estimated.")

RB("RB-EXFIL-1", "Investigate a possible data exfiltration",
   "Measure what left, where it went, and whether it's still leaving.",
   "Large outbound transfer, uploads to file sharing, archives created then sent.",
   ["Proxy / firewall logs"],
   [S("Top outbound talkers", "Sum bytes out per host and destination.", SIEM,
      {"spl": "index=proxy | stats sum(bytes_out) as out by host user dest_domain | eval MB=round(out/1024/1024,1) | sort -out",
       "bash": "awk '{bytes[$2\" -> \"$5]+=$7} END {for (k in bytes) print bytes[k], k}' fw.log | sort -rn | head"}),
    S("Compare to normal", "Same host's outbound volume over the last 7 days, same hour.", SIEM,
      {"spl": "index=proxy host=WS05 earliest=-7d | timechart span=1d sum(bytes_out)"},
      gate=("Far above normal, to an unsanctioned destination?", "Treat as exfiltration - continue fast.", "Probably a backup/sync job - confirm with the owner.")),
    S("What was staged?", "Archive creation (.zip/.7z/.rar) and reads of sensitive shares right before the upload.", EDR,
      {"spl": "index=edr host=WS05 (cmd=*7z* OR cmd=*rar* OR cmd=*Compress-Archive*) | table _time user cmd"}),
    S("Is it still going?", "Check the last 15 minutes.", SIEM,
      gate=("Still transferring?", "Block the destination NOW (RB-07) and escalate P1.", "Escalate with the full picture.")),
    S("Don't tip off an insider", "If a user might be doing it deliberately, do not contact them - IR/HR decide.", "IR",
      record="Bytes, destination, window, host/user, data type, ongoing yes/no.")],
   "You know how much, where, from which host/user, and whether it's ongoing.")

RB("RB-RANSOM-1", "First 15 minutes of ransomware",
   "Stop the spread and protect the backups before anything else.",
   "Ransom note, mass renames, shadow-copy deletion, encrypted files.",
   ["None - act immediately"],
   [S("Declare a P1 now", "Phone IR (Sam) and the SOC Lead (Maya) before investigating further. Minutes matter.", PHONE,
      record="Time declared, who was called."),
    S("Isolate affected hosts", "EDR network isolation for every host showing encryption or the ransom note. Do NOT power off.", EDR),
    S("Protect the backups", "Disconnect / lock down backup storage (BKP01) and the backup service account.", "IR / backup admin",
      gate=("Are backups reachable from the infected hosts?", "Cut that access now.", "Confirm backups are offline/immutable.")),
    S("Find how far it spread", "Which hosts have the note, the new extension, or vssadmin/wbadmin commands?", SIEM,
      {"spl": "index=edr (cmd=*vssadmin*delete* OR cmd=*wbadmin* OR cmd=*bcdedit*) | stats count by host\nindex=edr signature=*ransom* | stats min(_time) by host"},
      record="Affected hosts and first-seen per host."),
    S("Find patient zero", "The earliest host and how it got in (phishing? exposed RDP? stolen VPN creds?).", SIEM),
    S("Block lateral movement", "Block SMB/RDP between workstation segments; disable accounts used to spread.", FW)],
   "Spread stopped, backups protected, P1 running with IR.")

RB("RB-FIM-1", "Investigate a file-integrity change",
   "Prove which files changed, when, and whether it was an approved deployment.",
   "FIM alert, defacement, unexpected change on a server.",
   ["Known-good baseline hash list", "The site/folder"],
   [S("Hash the current files", "Hash every file now.", TERM,
      {"bash": "cd site && find . -type f -exec sha256sum {} + | sort -k2 > /tmp/now.txt",
       "powershell": "Get-ChildItem site -Recurse -File | Get-FileHash -Algorithm SHA256 | Sort-Object Path | Select Hash,Path",
       "python": "import hashlib, pathlib\nfor p in sorted(pathlib.Path('site').rglob('*')):\n    if p.is_file(): print(hashlib.sha256(p.read_bytes()).hexdigest(), p)"}),
    S("Diff against the baseline", "Modified (hash differs), new (not in baseline), missing (in baseline only).", TERM,
      {"bash": "diff <(sort -k2 baseline.txt) /tmp/now.txt"},
      expect="A short list of modified / new / missing files.", record="Each changed file with old and new hash."),
    S("New script files?", "A new .php/.aspx/.jsp in the web root = likely web shell.", TERM,
      gate=("New executable script in the web root?", "Treat as a web shell: escalate P2, preserve it (RB-09).", "Continue.")),
    S("Match the change window", "Compare file times with the deployment log / change calendar.", CAL,
      gate=("Approved deployment at that time?", "Benign - document and close.", "Unapproved change - escalate P2 (P1 if public defacement).")),
   ],
   "Every change is identified and explained, or escalated.")

RB("RB-LOST-1", "Handle a lost or stolen device",
   "Protect the data and accounts on a missing laptop or phone.",
   "A user reports a device lost or stolen.",
   ["Device name / owner"],
   [S("Get the facts", "When and where was it last seen? Was it locked? What data was on it?", PHONE),
    S("Check encryption and last check-in", "Device management console: BitLocker/FileVault status, last online time.", "MDM console (Intune / Jamf)",
      gate=("Was the disk encrypted?", "Lower risk - data is protected.", "Possible data breach - escalate P2 to IR.")),
    S("Lock or wipe", "Per policy, usually with the manager's OK.", "MDM console"),
    S("Revoke access", "Sign the user out everywhere, reset password, remove the device from MFA, revoke its certificates.", IDP),
    S("Watch for use", "Any sign-in from the device after the loss time.", SIEM,
      {"spl": "index=signin user=alice earliest=-3d | table _time src_ip city result"},
      record="Device, user, encryption, last seen, actions + times.")],
   "Device locked/wiped, access revoked, risk assessed.")

RB("RB-VULN-1", "Triage a critical vulnerability",
   "Work out if a new CVE affects you, how urgently, and whether it's already been exploited.",
   "Vendor advisory, CISA KEV entry, or scanner finding.",
   ["CVE ID / advisory", "Asset inventory"],
   [S("Do we run it?", "Find every asset with the affected product AND version.", "Asset inventory / vulnerability scanner",
      gate=("Any affected asset?", "Continue.", "Document 'not affected' and close.")),
    S("How exposed?", "Internet-facing? Reachable from user networks only? Behind a WAF?", "Network Map"),
    S("Exploited in the wild?", "Check the CISA Known Exploited Vulnerabilities (KEV) catalog and the vendor advisory.", INTEL,
      expect="KEV listed + internet-facing beats a higher CVSS score that is internal-only."),
    S("Look for exploitation already", "Search logs for the published exploit patterns / IOCs BEFORE patching.", SIEM,
      gate=("Signs of exploitation?", "Escalate P2 to IR - this is now an incident.", "Vulnerability-management ticket.")),
    S("Ticket the owner", "Patch or mitigation, with a due date that matches the risk.", TICKET,
      record="CVE, CVSS, KEV, affected hosts, exposure, exploitation check, owner, due date.")],
   "Affected assets known, risk prioritised, exploitation ruled out or escalated.")

RB("RB-DDOS-1", "Respond to a service flood",
   "Confirm a DDoS, find what's being hit, and get mitigation in place.",
   "Site slow/down with a traffic spike.",
   ["Web / firewall logs"],
   [S("Is the service actually down?", "Check from outside; ask the service owner.", PHONE),
    S("Requests per source and per URL", "", TERM,
      {"bash": "awk '{print $1}' access.log | sort | uniq -c | sort -rn | head; awk '{print $7}' access.log | sort | uniq -c | sort -rn | head",
       "spl": "index=web earliest=-30m | stats count by src_ip | sort -count | head 20"},
      expect="Thousands of sources on one URL = application-layer flood; one source = simpler block."),
    S("Engage the provider", "ISP / CDN scrubbing, rate limits, geo/ASN blocks.", "Network team / provider"),
    S("Watch for a distraction", "DDoS can cover an intrusion - keep watching other alerts.", "SIEM ▸ Queue",
      record="Start/end, peak rate, sources, URLs, mitigations and effect.")],
   "Mitigation in place and the incident documented.")

RB("RB-INSIDER-1", "Gather facts on a possible insider",
   "Collect facts quietly for HR/IR - without tipping the person off or judging intent.",
   "USB copying, access outside someone's job, mass downloads before leaving.",
   ["Need-to-know only"],
   [S("Tell the SOC Lead + IR first", "Insider cases are handled with HR/legal. Do not discuss outside need-to-know.", PHONE),
    S("Collect facts quietly", "Access logs, file lists, USB events, times. Do NOT contact the user.", SIEM,
      {"spl": "index=edr user=bob (cmd=*copy* OR signature=*USB*) earliest=-7d | table _time host cmd"}),
    S("Check whether it's their job", "Is the access part of an assigned project? (ask their manager only via IR/HR)", "IR / HR"),
    S("Write facts, not intent", "Who, what, when, how much - no conclusions about motive.", NOTES, record="Facts only.")],
   "A factual record handed to IR/HR.")

RB("RB-WEBPERF-1", "Status-code breakdown for a slow or erroring site",
   "Use the web logs to say whether the problem is the server, the clients, or neither.",
   "Someone reports the site is slow or erroring.",
   ["access.log"],
   [S("Count status codes", "The single most useful first number.", TERM,
      {"bash": "awk '{print $9}' access.log | sort -n | uniq -c",
       "powershell": "Get-Content access.log | ForEach-Object { ($_ -split '\"')[2].Trim().Split(' ')[0] } | Group-Object | Sort-Object { [int]$_.Name } | Select Count,Name",
       "python": "from collections import Counter\nc = Counter(l.split('\"')[2].split()[0] for l in open('access.log'))\nfor k in sorted(c, key=int):\n    print(k, c[k])",
       "spl": "index=web | stats count by status | sort status"}),
    S("Read them as percentages", "5xx above a few % = the app is failing. Big 4xx share = bad requests/bots/failed logins. Mostly 2xx/3xx = server is healthy.", NOTES,
      gate=("Mostly 5xx?", "Hand to the web/app team (it's availability, not security - unless an attack caused it).", "Check the 4xx sources.")),
    S("Who causes the errors?", "Top sources of 4xx/5xx.", TERM,
      {"bash": "awk '$9 >= 400 {print $1}' access.log | sort | uniq -c | sort -rn | head",
       "spl": "index=web status>=400 | stats count by src_ip | sort -count"},
      gate=("Does one source cause most errors with attack-looking requests?", "Switch to the web-attack or brute-force playbook.", "Hand to the owning team.")),
    S("Report the numbers", "The breakdown, what it means in one sentence, who should act.", REPORT)],
   "A numbers-based answer and the right owner.")

RB("RB-IOC-1", "Prepare indicators for sharing or blocking",
   "Turn raw indicators into a clean, safe, labelled list.",
   "Sending IOCs to a blocklist, another team, a report or a partner.",
   ["The raw indicators"],
   [S("Deduplicate and sort", "Unique values; IPs sorted numerically.", TERM,
      {"bash": "grep -oE '([0-9]{1,3}\\.){3}[0-9]{1,3}' file.log | sort -u -t. -k1,1n -k2,2n -k3,3n -k4,4n",
       "python": "import ipaddress, re\nips = set(re.findall(r'\\b(?:\\d{1,3}\\.){3}\\d{1,3}\\b', open('file.log').read()))\nfor ip in sorted(ips, key=ipaddress.ip_address):\n    print(ip)"}),
    S("Remove anything that's ours", "Internal RFC 1918 addresses, our domains, shared services.", TERM,
      {"python": "import ipaddress\nkeep = [ip for ip in ips if not ipaddress.ip_address(ip).is_private]"},
      gate=("Any internal / company indicators in the list?", "Remove them - blocking them would cause an outage.", "List is clean.")),
    S("Defang", "http → hxxp, . → [.] so nothing is clickable.", TERM,
      {"python": "print(line.replace('http', 'hxxp').replace('.', '[.]'))",
       "bash": "sed 's/http/hxxp/; s/\\./[.]/g' iocs.txt"}),
    S("Label with TLP", "TLP:RED named people only · AMBER+STRICT your org only · AMBER your org + clients · GREEN community · CLEAR public.", NOTES),
    S("Add context", "What each indicator is, where seen, first/last seen, confidence.", NOTES, record="Final list, TLP, exclusions and why.")],
   "A defanged, deduplicated, labelled list with context.")


# ================================================================ validation helpers
def check():
    """Problems in the runbook library (used by the selftest)."""
    out = []
    for rid, rb in RUNBOOKS.items():
        if len(rb["steps"]) < 3:
            out.append(f"{rid}: fewer than 3 steps")
        for i, s in enumerate(rb["steps"]):
            if not s["do"] and not s["cmds"]:
                out.append(f"{rid} step {i + 1}: no instructions")
            if s["gate"] and len(s["gate"]) != 3:
                out.append(f"{rid} step {i + 1}: bad gate")
    return out
