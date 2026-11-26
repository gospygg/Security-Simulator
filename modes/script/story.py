"""Script Lab story: you join Copperline Energy's Security Automation team. Eight chapters, beginner to expert.

Objective kinds
  W(task, params, seed)   write a script that passes the task's checks
  F(task, params, seed)   a script exists but is broken - find and fix the bug
  Q(text, answer, explain, options=None)   a quick check of understanding (no code)
"""
import zlib

PEOPLE = {"devi": "Devi Rao, Automation Lead", "marco": "Marco Bellini, SOC Manager", "tess": "Tess Nakamura, Systems Admin",
          "raj": "Raj Patel, Incident Response", "nina": "Nina Okafor, Threat Intel"}


def W(tid, seed=None, **params):
    return {"type": "write", "tid": tid, "params": {k: str(v) for k, v in params.items()}, "seed": seed}


def F(tid, seed=None, **params):
    return {"type": "fix", "tid": tid, "params": {k: str(v) for k, v in params.items()}, "seed": seed}


def Q(text, answer, explain, options=None):
    return {"type": "quiz", "text": text, "answer": answer if isinstance(answer, list) else [answer], "explain": explain, "options": options}


CHAPTERS = [
    (1, "First day at the terminal", "Read a log, print what matters, count it. The three moves under everything else."),
    (2, "The brute-force morning", "A real SSH attack on WEB01. Count it, find who's behind it, write your first detection."),
    (3, "Tallies and tables", "Turn piles of lines into small tables people can read: per level, per user, per status."),
    (4, "Phish day", "A phishing wave hits. Pull addresses, defang links, decode payloads, hash attachments."),
    (5, "Data on the move", "CSV and JSON exports, folders full of logs, and time buckets."),
    (6, "Web under attack", "SQL injection, DNS tunnelling, a tampered web server and a password spray."),
    (7, "Hunting", "Decode what attackers hide, spot new admins, build your first reusable tool, time-window detections."),
    (8, "Senior automation", "Process trees, baselines, normalising formats, a signature scanner, the incident summary - and the beacon."),
]

MISSIONS = []


def mission(mid, ch, title, who, brief, objectives, debrief, learn=()):
    for i, o in enumerate(objectives):
        o["id"] = f"o{i + 1}"
        if o["type"] != "quiz" and o["seed"] is None:
            o["seed"] = zlib.crc32(f"{mid}/{i}".encode()) % 100000
    MISSIONS.append({"id": mid, "chapter": ch, "title": title, "who": who, "brief": brief, "objectives": objectives,
                     "debrief": debrief, "learn": list(learn)})


# ================================================================== CHAPTER 1
mission("1-1", 1, "Hello, logs", "devi",
        "Welcome to Copperline. I'm Devi - I run Security Automation. We write the small scripts that save the SOC hours every day. "
        "Before anything clever: can you open a log and look at it? The app team says app.log is noisy. Show me its first lines.",
        [W("head_n", N=5),
         Q("Your Python loop printed every line with a blank line after it. What's the most likely cause?",
           "b", "Each line read from a file still ends with a newline, and print() adds another. Use print(line, end=\"\").",
           [("a", "The file uses Windows line endings"), ("b", "print() adds a newline and the line already has one"), ("c", "The loop runs twice")])],
        "That's the habit: look before you write. Every log format is a little different.", ["run", "files"])
mission("1-2", 1, "What just happened?", "tess",
        "Tess here, sysadmin. The app server hiccupped a minute ago and I want the newest entries - the end of the log, not the start.",
        [W("tail_n", N=4), W("head_n", N=8)],
        "Head for the format, tail for 'what's happening now'. You'll use both every day.", ["lists"])
mission("1-3", 1, "Only the errors", "devi",
        "Nobody reads a whole log. Filter it. Give Tess just the ERROR lines - then the warnings, which often come first.",
        [W("filter_level", LEVEL="ERROR"), W("filter_level", LEVEL="WARN"),
         Q("Why search for \" ERROR \" with spaces around it instead of just ERROR?", "a",
           "The spaces make you match the whole LEVEL field, not the word appearing inside a message (like 'ERRORS' or 'MIRROR').",
           [("a", "So you only match the level field, not the word inside other text"), ("b", "Spaces make the search faster"), ("c", "grep needs spaces")])],
        "Filtering is most of the job. You just cut a log down to the lines that matter.", ["if", "strings"])
mission("1-4", 1, "Put a number on it", "marco",
        "Marco Bellini, SOC manager. 'Lots of errors' doesn't go in a ticket. I need numbers. And someone's counting script is broken - fix it.",
        [W("count_level", LEVEL="ERROR"), F("count_level", LEVEL="WARN")],
        "Numbers get action. And you've just debugged your first script - reading code is half of writing it.", ["loops", "counting"])
mission("1-5", 1, "Columns and capitals", "devi",
        "Two last basics. Logs are columns - pull one out. And people don't type consistently, so search without caring about capitals.",
        [W("column", NAME="host", COL=4, IDX=3), W("keyword_ci", WORD="denied"),
         Q("In Python, line.split()[3] gives which field of 'A B C D E'?", "D", "Lists count from 0: [0]=A, [1]=B, [2]=C, [3]=D.")],
        "Chapter 1 done. Read, filter, count, columns - everything later is built from these.", ["strings", "lists"])

# ================================================================== CHAPTER 2
mission("2-1", 2, "Something's knocking", "marco",
        "We've got an SSH brute-force alert on WEB01. Here's its auth.log. First question on every brute-force alert: how many failures?",
        [W("count_failed_ssh"),
         Q("A line reads 'Invalid user oracle from 203.0.113.9 port 4022'. Is it a failed password attempt?", "b",
           "No - 'Invalid user' is logged when the username doesn't exist; the failed password line is separate. Counting both double-counts.",
           [("a", "Yes, count it"), ("b", "No - only lines with 'Failed password' count")])],
        "Exact phrases matter. Counting the wrong lines gives the SOC the wrong story.", ["files", "counting"])
mission("2-2", 2, "Who's behind it?", "marco",
        "Good. Now I need the list of source IPs for the block request - each once, in the order they showed up.",
        [W("unique_ips")],
        "Block lists, threat-intel lookups and reports all start with 'which IPs?'.", ["regex"])
mission("2-3", 2, "The top offender", "raj",
        "Raj, Incident Response. Which IP hammered us hardest? That's the one I check for a successful login first.",
        [W("top_offender"), F("top_offender")],
        "Count, sort, take the top. You'll write that pipeline a thousand times.", ["dicts", "sorting"])
mission("2-4", 2, "Your first detection rule", "devi",
        "Let's turn this into a rule. Any IP with 8 or more failures gets flagged. That's literally how a SIEM rule works.",
        [W("brute_threshold", N=8), F("brute_threshold", N=5)],
        "Threshold rules are the backbone of detection. Next time you see a SIEM rule you'll know what it's doing.", ["if", "dicts"])
mission("2-5", 2, "Which accounts?", "raj",
        "Last thing for the report: which usernames were they trying? Real staff names mean they've done their homework.",
        [W("failed_by_user"),
         Q("In the regex  for (?:invalid user )?(\\S+) from  what does the ? after the bracket do?", "b",
           "It makes the group optional - it matches 'invalid user ' zero or one time, so both line styles work.",
           [("a", "Makes the match case-insensitive"), ("b", "Makes that part optional (zero or one time)"), ("c", "Captures the text")])],
        "Chapter 2 done - you scripted a whole brute-force investigation.", ["regex", "sorting"])

# ================================================================== CHAPTER 3
mission("3-1", 3, "What does normal look like?", "devi",
        "Before you can spot weird you need normal. Tally app.log by level so we know the usual mix.",
        [W("tally_level"), F("tally_level")],
        "A tally is a baseline in miniature.", ["dicts"])
mission("3-2", 3, "Port numbers to names", "tess",
        "The firewall export only has port numbers. Management can't read that. Give each one a service name.",
        [W("port_names"), F("port_names")],
        "Lookup tables turn codes into meaning - ports, event IDs, error codes.", ["dicts"])
mission("3-3", 3, "Web server health", "tess",
        "Customers say the portal is flaky. Break access.log down by status code, then split client errors from server errors.",
        [W("http_status"), W("error_classes")],
        "4xx is them, 5xx is us. That one distinction saves hours of finger-pointing.", ["counting"])
mission("3-4", 3, "Ranked targets", "marco",
        "Another brute force overnight. This time rank every targeted account - most attempts first.",
        [W("failed_by_user", seed=4242), W("brute_threshold", N=10, seed=777)],
        "Sorting by count then name is a pattern you'll reuse everywhere.", ["sorting"])
mission("3-5", 3, "Checkpoint", "devi",
        "Quick checkpoint before I let you near the phishing queue.",
        [Q("Bash: why must 'sort' come before 'uniq -c'?", "a", "uniq only merges ADJACENT duplicate lines; sort puts equal lines next to each other.",
           [("a", "uniq only merges duplicates that are next to each other"), ("b", "uniq needs numbers"), ("c", "It doesn't - order doesn't matter")]),
         Q("PowerShell: @(Get-Content app.log | Where-Object { $_ -cmatch 'ERROR' }).Count - what does the @( ) do?", "b",
           "It forces the result to be an array, so .Count works even with zero or one match.",
           [("a", "Runs it in the background"), ("b", "Forces an array so .Count is always right"), ("c", "Hides errors")]),
         W("count_failed_ssh", seed=9001)],
        "Chapter 3 done. You can turn raw logs into tables.", ["sorting"])

# ================================================================== CHAPTER 4
mission("4-1", 4, "Who sent this?", "nina",
        "Nina, Threat Intel. A phishing wave - here's text pulled from the reports. Get me every email address so we can search the mail logs.",
        [W("emails"), F("emails")],
        "Regex is your harvesting tool. Addresses, IPs, hashes, URLs - same idea.", ["regex"])
mission("4-2", 4, "Safe to share", "nina",
        "I need the indicators in our ticket, but defanged - nobody clicks a live link from a ticket on my watch.",
        [W("defang"), F("defang")],
        "Defanging is basic hygiene. You'll see [.] everywhere in threat reports now.", ["strings"])
mission("4-3", 4, "What's in the macro?", "raj",
        "The attachment's macro had Base64 strings in it. Decode them - I want to know what it was going to run.",
        [W("b64_decode"),
         Q("Is Base64 encryption?", "b", "No. It's an encoding - anyone can reverse it without a key. It hides things from a quick look, not from you.",
           [("a", "Yes"), ("b", "No - it's an encoding anyone can reverse")])],
        "whoami, net user /add, curl stage2 - that's a classic first-stage. Good work.", ["encoding"])
mission("4-4", 4, "Hash the evidence", "raj",
        "Hash the dropped file so Nina can search threat intel and I can log it as evidence.",
        [W("sha256_file"), F("sha256_file")],
        "Hashes are fingerprints. Same bytes, same hash - change one bit and it's completely different.", ["encoding"])
mission("4-5", 4, "Who's scanning the portal?", "marco",
        "While everyone was on the phish, the portal got scanned. Find the scanner IPs from the User-Agents.",
        [W("scanner_hunt")],
        "Chapter 4 done. You just supported a whole phishing response with scripts.", ["strings"])

# ================================================================== CHAPTER 5
mission("5-1", 5, "Who moved the data?", "raj",
        "DLP flagged unusual uploads. Total the bytes per user from the proxy export.",
        [W("csv_totals"), F("csv_totals")],
        "CSV values are text until you convert them. That bug catches everyone once.", ["csvjson"])
mission("5-2", 5, "The big ones", "raj",
        "Now just the individual uploads over 100 MB - those go in the report line by line.",
        [W("csv_big", MB=100), F("csv_big", MB=50)],
        "Thresholds on numbers: always convert first.", ["csvjson"])
mission("5-3", 5, "JSON from the SIEM", "marco",
        "The SIEM exports alerts as JSON. Give me the high-severity ones by ID - then the mediums for tomorrow.",
        [W("json_sev", SEV="high"), W("json_sev", SEV="medium")],
        "JSON is everywhere: SIEMs, EDRs, cloud logs, APIs.", ["csvjson"])
mission("5-4", 5, "When did it happen?", "devi",
        "Bucket app.log by hour. Spikes at odd hours are where investigations start.",
        [W("hourly"),
         Q("In Python, '14:05:09'[:2] gives?", "14", "Slicing [:2] keeps the first two characters.")],
        "Time buckets show rhythm - and anything that breaks it.", ["strings"])
mission("5-5", 5, "A folder of evidence", "tess",
        "I copied logs from every server into one folder. How many lines does each have? Skip my README.",
        [W("multi_files")],
        "Chapter 5 done. Real evidence comes as folders, CSVs and JSON - and you can handle all three.", ["files"])

# ================================================================== CHAPTER 6
mission("6-1", 6, "Injection attempts", "marco",
        "The WAF missed some requests. Hunt access.log for SQL injection attempts.",
        [W("sqli_hunt"),
         Q("What is %27 in a URL?", "a", "%27 is the URL-encoded single quote ('), the character most SQL injections start with.",
           [("a", "An encoded single quote '"), ("b", "An encoded space"), ("c", "Port 27")])],
        "Any of those with status 200 and a big response size goes straight to IR.", ["regex"])
mission("6-2", 6, "Strange DNS", "nina",
        "Some workstations are asking for very long, random-looking names. Classic DNS tunnelling. List them.",
        [W("dns_long", N=25), F("dns_long", N=20)],
        "Long random labels under one domain = data leaving through DNS.", ["strings"])
mission("6-3", 6, "Did someone touch the web server?", "tess",
        "I think someone changed files on the web server. We have a baseline of hashes - compare it with what's there now.",
        [W("fim")],
        "You just built file integrity monitoring. A NEW shell.php is never good news.", ["files", "encoding"])
mission("6-4", 6, "Sweep for IOCs", "nina",
        "New indicators from a partner. Did anyone here talk to them? Sweep the proxy log.",
        [W("ioc_sweep")],
        "An IOC sweep is the first question after every threat-intel report.", ["dicts"])
mission("6-5", 6, "The spray", "marco",
        "Lots of single failures across many accounts - no lockouts. I think it's a password spray. Prove it.",
        [W("spray_detect", N=5)],
        "Chapter 6 done. Distinct counts catch what per-account rules miss.", ["dicts"])

# ================================================================== CHAPTER 7
mission("7-1", 7, "Hidden commands", "raj",
        "EDR caught PowerShell with -EncodedCommand on several machines. Decode every one - I need to know what ran where.",
        [W("enc_powershell"), F("enc_powershell")],
        "UTF-16LE is the trap. Now you'll never fall in it again.", ["encoding", "regex"])
mission("7-2", 7, "New admins", "raj",
        "Did the attacker add themselves as a local admin anywhere? Check the Security events.",
        [W("new_admin"), F("new_admin")],
        "tmpadmin added by svc_deploy at 3 a.m.? That's a finding.", ["csvjson"])
mission("7-3", 7, "Your first tool", "devi",
        "Analysts keep asking me 'what did user X do?'. Build a tool they can run with any username.",
        [W("user_tool"),
         Q("In Python, if you run  python tool.py alice  what is sys.argv[1]?", "alice", "sys.argv[0] is the script name; [1] is the first argument.")],
        "Arguments turn a one-off script into a tool. That's the jump from analyst to automation engineer.", ["functions"])
mission("7-4", 7, "Bursts, not totals", "marco",
        "Our brute-force rule fires on slow, harmless retries all day. Rewrite it: failures inside 60 seconds.",
        [W("burst_window", N=6)],
        "Time windows cut false positives without missing real attacks.", ["sorting"])
mission("7-5", 7, "Impossible travel", "nina",
        "A user signed in from two countries in an hour. Find every case like that.",
        [W("impossible_travel", H=3)],
        "Chapter 7 done. You're writing real detection logic now.", ["dicts"])

# ================================================================== CHAPTER 8
mission("8-1", 8, "How did it start?", "raj",
        "We have a process list from an infected PC. Trace how rundll32 got started - I want the whole chain.",
        [W("proc_tree", TARGET="rundll32.exe")],
        "Outlook > Word > PowerShell > rundll32. The tree tells the story.", ["dicts"])
mission("8-2", 8, "Unusual for THEM", "devi",
        "Fixed thresholds are dumb. Compare each user to their own normal.",
        [W("baseline", X=3)],
        "Baselines are how UEBA tools work. You just built a tiny one.", ["dicts"])
mission("8-3", 8, "One format to rule them", "devi",
        "Linux and Windows log failures differently. Normalise both into one CSV so one search covers everything.",
        [W("normalize")],
        "That's what a SIEM does at ingest. Now you know why field names matter so much.", ["regex"])
mission("8-4", 8, "Mini antivirus", "nina",
        "Scan a folder of files for known-bad strings. Watch out - some signatures have characters that mean something in regex.",
        [W("sig_scan"), F("sig_scan")],
        "Literal vs regex matching - get it wrong and your scanner silently finds nothing.", ["files"])
mission("8-5", 8, "The summary", "marco",
        "Every brute-force ticket needs the same summary. Write the script that produces it, exactly in our format.",
        [W("report")],
        "Same facts, same place, every time. That's what automation is for.", ["functions"])
mission("8-6", 8, "The beacon", "raj",
        "Final one. Something on the network is calling home on a timer, hiding in normal HTTPS. Find it.",
        [W("beacon", K=8)],
        "You found the beacon. From 'print the first five lines' to this - welcome to Security Automation.", ["sorting"])

BY_ID = {m["id"]: m for m in MISSIONS}


def chapter_of(mid):
    return BY_ID[mid]["chapter"]
