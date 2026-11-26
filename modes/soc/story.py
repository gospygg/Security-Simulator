"""SOC Analyst - Story mode. Eight chapters that start at 'what is a SIEM' and end at running a shift.

A mission = a fixed window of company logs (a seeded 'day'), the scenarios hidden in it, and objectives.
Objective answers are computed by running real searches against that mission's data, so they always match
what the player can find. Every objective has a step-by-step guide (no-code clicks + the exact search).
"""
import random
import re
import time

from . import engine as E
from . import scenarios as SC
from .world import USERS, HOSTS, hip

CHAPTERS = [
    {"n": 1, "title": "Orientation", "blurb": "Your first days. Learn the SIEM: searching, reading events, fields, time and counting."},
    {"n": 2, "title": "Knowing normal", "blurb": "Most of what looks scary is normal. Learn the company's baseline and the tools that prove it."},
    {"n": 3, "title": "Identity attacks", "blurb": "Brute force, password spraying, impossible travel, MFA spam and rogue admins."},
    {"n": 4, "title": "Endpoint threats", "blurb": "Malware, hidden PowerShell, persistence and defence tampering on Windows machines."},
    {"n": 5, "title": "Network threats", "blurb": "Scans, beaconing, DNS tunnelling, data theft and exposed services."},
    {"n": 6, "title": "Web & email", "blurb": "Attacks on the customer portal and phishing against staff."},
    {"n": 7, "title": "Putting it together", "blurb": "Multi-stage attacks: connect alerts into one story, build a case and write the report."},
    {"n": 8, "title": "Senior Tier 1", "blurb": "Run the queue like a pro: handoffs, tuning noisy rules, and the final shift."},
]

NOISE = {
    1: {"level": 0.35, "weird": False, "email": False, "signin": False, "vpn": False},
    2: {"level": 0.8},
    3: {"level": 1.0}, 4: {"level": 1.0}, 5: {"level": 1.1}, 6: {"level": 1.1}, 7: {"level": 1.3}, 8: {"level": 1.6},
}

MISSIONS = []
BY_ID = {}


def G(say, spl=None, where=None):
    return {"say": say, "spl": spl, "where": where}


def Q(oid, text, answer, kind="text", guide=(), explain="", options=None, tol=0):
    return {"id": oid, "type": "answer", "text": text, "answer": answer, "kind": kind, "guide": list(guide),
            "explain": explain, "options": options, "tol": tol}


def TRI(oid, alert, guide=(), text=None):
    return {"id": oid, "type": "triage", "alert": alert, "text": text or "Triage the alert: choose a disposition and severity, and leave a note.",
            "guide": list(guide)}


def CASE(oid, alerts, text, guide=()):
    return {"id": oid, "type": "case", "alerts": alerts, "text": text, "guide": list(guide)}


def REPORT(oid, text, iocs, verdict, guide=()):
    return {"id": oid, "type": "report", "text": text, "iocs": iocs, "verdict": verdict, "guide": list(guide)}


def HANDOFF(oid, text, guide=()):
    return {"id": oid, "type": "handoff", "text": text, "guide": list(guide)}


def mission(mid, ch, title, brief, learn, scen, objectives, debrief, window=120, noise=None):
    m = {"id": mid, "chapter": ch, "title": title, "brief": brief, "learn": learn, "scen": scen, "objectives": objectives,
         "debrief": debrief, "window": window, "noise": noise or NOISE[ch]}
    MISSIONS.append(m)
    BY_ID[mid] = m


def S(name, variant, at=900, alert=True, subtle=0, force=None):
    return {"name": name, "variant": variant, "at": at, "alert": alert, "subtle": subtle, "force": force or {}}


# ---- common guide fragments
G_SEARCH = G("Open the Search page (left menu ▸ Search). Type the search in the box and press Enter or the green Search button.", where="Search")
G_FIELDS = G("Look at the FIELDS panel on the left of the results. Click a field name to see its most common values and how often each appears.", where="Search ▸ Fields")
G_INCIDENT = G("Open Incident Review (left menu). Click the alert to open its details on the right.", where="Incident Review")
G_DRILL = G("In the alert details, press '🔎 Drilldown search'. It opens Search with the events that triggered the alert.", where="Incident Review ▸ alert")
G_TRIAGE = G("When you're sure, press 'Triage' in the alert details: choose the disposition, the severity, write a short note (what you checked, what you found, why), and submit.", where="Incident Review ▸ alert ▸ Triage")
G_CAL = G("Check the Change Calendar (left menu). Approved, planned work explains a lot of scary-looking alerts.", where="Change Calendar")
G_INTEL = G("Look the indicator up in Threat Intel (left menu): paste the IP, domain or hash and press Look up.", where="Threat Intel")
G_ASSET = G("Check who/what the entity is in Assets & Identities (left menu). Is it a workstation, a server, an admin, a service account?", where="Assets & Identities")


def tri_guide(*extra):
    return [G_INCIDENT, G_DRILL, *extra, G_TRIAGE]


# =========================================================================================== CHAPTER 1
mission("1-1", 1, "First login",
        "Welcome to the Kestrel SOC. I'm Maya Torres, the SOC lead. Before you touch a single alert, you need to be comfortable in the SIEM. "
        "A SIEM collects logs from everything in the company into one place you can search. Today: run your first searches and learn what an index, a host and a sourcetype are.",
        ["What a SIEM is and why every SOC lives in one", "Indexes: buckets of logs from one kind of source", "Hosts and sourcetypes"],
        [], lambda c: [
            Q("count", "Search the Linux logs: how many events are in index=linux for the mission time window?",
              c.one("index=linux | stats count"), "number",
              [G_SEARCH, G("Type exactly: index=linux  and press Search. The time picker is already set to the mission window ('Session').", "index=linux"),
               G("Above the events you'll see 'N events'. That number is the answer.")],
              "index=linux tells the SIEM to look only in the Linux log bucket. Every search starts by choosing where to look."),
            Q("host", "Which host sends the MOST Linux events? (type the host name)",
              c.top("index=linux | stats count by host | sort -count"), "text",
              [G("Run index=linux again.", "index=linux"), G_FIELDS, G("Click 'host' in the FIELDS list - the first value in the list is the busiest host.")],
              "The 'host' field is the machine that produced the log. Knowing which hosts send which logs is step one in every investigation."),
            Q("st", "What is the sourcetype of the firewall logs? (search index=firewall)",
              c.top("index=firewall | stats count by sourcetype | sort -count"), "text",
              [G("Search index=firewall", "index=firewall"), G("Click 'sourcetype' in the FIELDS list.")],
              "A sourcetype tells the SIEM how to read a log format. pan:traffic = Palo Alto firewall traffic logs."),
            Q("idx", "How many different indexes have data in this window? (hint: index=* | stats count by index)",
              c.one("index=* | stats dc(index) as n"), "number",
              [G("Search: index=* | stats count by index", "index=* | stats count by index"),
               G("The | (pipe) sends the results into a command. 'stats count by index' makes one row per index. Count the rows.")],
              "index=* means 'every index'. The pipe | is how you chain commands - you'll use it constantly."),
        ], "You ran your first searches. Remember: index = where, host = which machine, sourcetype = what format. The Learn tab has a full SIEM & search course.")

mission("1-2", 1, "Reading an event",
        "Every alert boils down to log lines - events. Today you'll open single events and read them field by field. "
        "Raw text is what the machine wrote; fields are the pieces the SIEM pulled out of it.",
        ["The raw event vs extracted fields", "Reading an SSH log line", "Time stamps are UTC"],
        [], lambda c: [
            Q("src", "Find the MOST RECENT failed SSH login (index=linux action=failure). What IP did it come from?",
              c.field("index=linux action=failure | head 1", "src_ip"), "ip",
              [G("Search: index=linux action=failure", "index=linux action=failure"),
               G("Results are newest first. Click the first event to expand it - you'll see its fields in a table."),
               G("The src_ip field is the source address. You can also read it in the raw text after the word 'from'.")],
              "Events are listed newest first. src_ip = where the connection came from."),
            Q("user", "Which username did that same event try to log in as?",
              c.field("index=linux action=failure | head 1", "user"), "text",
              [G("Same event as before. Look at the 'user' field (or the word after 'for' / 'invalid user' in the raw text).")],
              "'invalid user X' means the account doesn't even exist on the server - typical of automated guessing."),
            Q("ok", "How many SUCCESSFUL SSH logins are in the window? (action=success)",
              c.one("index=linux action=success | stats count"), "number",
              [G("Search: index=linux action=success | stats count", "index=linux action=success | stats count")],
              "Successful logins matter more than failures. You'll check for them in every login-related alert."),
            Q("who", "Which account made those successful logins most often?",
              c.top("index=linux action=success | stats count by user | sort -count"), "text",
              [G("Search: index=linux action=success | stats count by user", "index=linux action=success | stats count by user")],
              "Here it's the deploy pipeline (an automated account using an SSH key) - normal, expected activity."),
        ], "You can read an event now. Raw text = truth; fields = the SIEM's labels on it. Always check the raw line when something looks odd.")

mission("1-3", 1, "Filters and fields",
        "A search is a filter. Each word or field=value you add narrows it down. Today: combine filters to answer precise questions.",
        ["field=value filters", "AND (implicit), OR, NOT", "Quoting values with spaces"],
        [], lambda c: [
            Q("root", "How many failed SSH logins tried the user 'root'?",
              c.one("index=linux action=failure user=root | stats count"), "number",
              [G("Search: index=linux action=failure user=root", "index=linux action=failure user=root"),
               G("Each condition you add is ANDed - all must be true.")]),
            Q("notroot", "How many failed SSH logins were NOT for root?",
              c.one("index=linux action=failure NOT user=root | stats count"), "number",
              [G("Search: index=linux action=failure NOT user=root", "index=linux action=failure NOT user=root")],
              "NOT excludes matches. Useful for removing known noise."),
            Q("blocked", "How many firewall events were BLOCKED (action=blocked)?",
              c.one("index=firewall action=blocked | stats count"), "number",
              [G("Search: index=firewall action=blocked | stats count", "index=firewall action=blocked | stats count")]),
            Q("p", "Of those blocked events, which destination port was hit most often?",
              c.top("index=firewall action=blocked | stats count by dest_port | sort -count"), "number",
              [G("Search: index=firewall action=blocked | stats count by dest_port | sort -count", "index=firewall action=blocked | stats count by dest_port | sort -count")],
              "The internet constantly knocks on common ports (22 SSH, 3389 RDP, 445 SMB...). Blocked knocks are background noise."),
        ], "Filters stack. Start broad, then add field=value until only what you need is left.")

mission("1-4", 1, "Time is everything",
        "Something happened on WEB01 this morning. The timeline above the search results shows WHEN things happen. Find the spike, then zoom in.",
        ["The timeline (event histogram)", "Narrowing time", "Finding when something started"],
        [S("ssh_brute", "fail", at=2400, alert=False)], lambda c: [
            Q("ip", "Search index=linux action=failure and look at the timeline. One IP caused the big spike. Which IP?",
              c.sc[0]["facts"]["attacker_ip"], "ip",
              [G("Search: index=linux action=failure", "index=linux action=failure"),
               G("Look at the bar chart above the events: one tall cluster of bars is the spike."),
               G("Click 'src_ip' in FIELDS - the top value is the spike's source.")]),
            Q("n", "How many failures did that IP make?",
              c.one(f"index=linux action=failure src_ip={c.sc[0]['facts']['attacker_ip']} | stats count"), "number",
              [G("Add the IP to the search: index=linux action=failure src_ip=<the IP> | stats count")]),
            Q("first", "At what time (UTC, HH:MM) did that IP's first failure happen?",
              c.field(f"index=linux action=failure src_ip={c.sc[0]['facts']['attacker_ip']} | sort _time | head 1 | table _time", "_time", table=True)[11:16], "time",
              [G("Search: index=linux action=failure src_ip=<IP> | sort _time | head 1",
                 None), G("sort _time puts the OLDEST first; head 1 keeps one event. Read its time (HH:MM).")],
              "Start time matters: it's where your timeline of the incident begins."),
        ], "When something starts and stops is one of the first things IR will ask you. The timeline shows it at a glance.", window=180)

mission("1-5", 1, "Counting with stats",
        "Lists of thousands of events don't answer questions - numbers do. 'stats' turns events into a table of counts. This is the most-used command in a SOC.",
        ["stats count by field", "sort -count and head", "dc() = distinct count"],
        [S("ssh_brute", "fail", at=3000, alert=False), S("ssh_brute", "fail", at=1200, alert=False)], lambda c: [
            Q("top", "Which IP has the most failed SSH logins in the window?",
              c.top("index=linux action=failure | stats count by src_ip | sort -count"), "ip",
              [G("Search: index=linux action=failure | stats count by src_ip | sort -count", "index=linux action=failure | stats count by src_ip | sort -count"),
               G("sort -count puts the biggest number first (the minus means descending).")]),
            Q("dc", "How many DIFFERENT IPs failed to log in?",
              c.one("index=linux action=failure | stats dc(src_ip) as ips"), "number",
              [G("Search: index=linux action=failure | stats dc(src_ip) as ips", "index=linux action=failure | stats dc(src_ip) as ips"),
               G("dc() = distinct count: how many different values.")]),
            Q("users", "How many different usernames were tried?",
              c.one("index=linux action=failure | stats dc(user) as users"), "number",
              [G("Same idea: index=linux action=failure | stats dc(user) as users", "index=linux action=failure | stats dc(user) as users")]),
            Q("second", "Which IP is SECOND on the list?",
              c.nth("index=linux action=failure | stats count by src_ip | sort -count", 1), "ip",
              [G("Look at the second row of: index=linux action=failure | stats count by src_ip | sort -count", "index=linux action=failure | stats count by src_ip | sort -count")]),
        ], "stats count by X | sort -count answers 'who/what is doing the most of this?' - you'll use it in nearly every investigation.", window=180)

mission("1-6", 1, "Your first alert",
        "You're on the queue. Detection rules watch the logs and create ALERTS (notable events) in Incident Review. "
        "Your job on every alert: work out what really happened, then triage it. Start with an SSH brute force.",
        ["Incident Review", "Drilldown searches", "Attempt vs success", "Dispositions and severity"],
        [S("ssh_brute", "fail", at=900)], lambda c: [
            Q("src", "Open the alert. What is the attacking IP?", c.sc[0]["facts"]["attacker_ip"], "ip", [G_INCIDENT, G("The 'Source' line in the alert details.")]),
            Q("succ", "Did the attacking IP ever log in successfully? (yes/no)", "no", "yesno",
              [G_DRILL, G("Change the drilldown to look for successes from that IP: index=linux action=success src_ip=<IP>"),
               G("Zero results = it never got in.")],
              "This is the most important question for any login alert. Failures are attempts; a success means a breach."),
            TRI("tri", 0, tri_guide(G("Real attack, but it failed and nothing got in → 'True positive - handled at Tier 1'. Severity: medium (the rule's default; nothing worse happened).")))
        ], "First alert done. Every login alert gets the same two questions: who is it, and did it work?")

# =========================================================================================== CHAPTER 2
mission("2-1", 2, "A normal day",
        "To spot the abnormal you must know the normal. Today there are no alerts - just a busy normal day. Learn Kestrel's baseline.",
        ["Baselines", "Top talkers", "Which logs are busiest"],
        [], lambda c: [
            Q("idx", "Which index has the most events today?", c.top("index=* | stats count by index | sort -count"), "text",
              [G("Search: index=* | stats count by index | sort -count", "index=* | stats count by index | sort -count")]),
            Q("dns", "Which workstation made the most DNS lookups? (field 'src' in index=dns)", c.top("index=dns | stats count by src | sort -count"), "text",
              [G("Search: index=dns | stats count by src | sort -count", "index=dns | stats count by src | sort -count")]),
            Q("dom", "What is the most visited domain in the proxy logs? (dest_domain)", c.top("index=proxy | stats count by dest_domain | sort -count"), "text",
              [G("Search: index=proxy | stats count by dest_domain | sort -count", "index=proxy | stats count by dest_domain | sort -count")]),
            Q("nx", "How many DNS lookups failed with NXDOMAIN (name doesn't exist)?", c.one("index=dns rcode=NXDOMAIN | stats count"), "number",
              [G("Search: index=dns rcode=NXDOMAIN", "index=dns rcode=NXDOMAIN"), G("Look at the results: typos like 'gooogle.com'. A few a day is normal; hundreds from one host is not.")]),
        ], "This is Kestrel's normal. When a number is far off this baseline, that's when you look closer.")

mission("2-2", 2, "The change calendar",
        "An alert fired for a port scan inside the network. Before you panic: the Change Calendar records approved work. Learn to check it on every alert.",
        ["Change management", "Benign true positives", "Asset inventory"],
        [S("port_scan", "scanner", at=1200)], lambda c: [
            Q("src", "Which HOST is the scan coming from? (look up the source IP in Assets)", "VULN01", "text",
              [G_INCIDENT, G_ASSET, G("Find the IP 10.10.5.20 in the asset list.")]),
            Q("cal", "Is there an approved change that explains it? (yes/no)", "yes", "yesno", [G_CAL]),
            TRI("tri", 0, tri_guide(G("A real scan (the rule was right) but authorised → 'Benign true positive', severity low.")))
        ], "A benign true positive: the rule correctly saw a scan, but it was approved. Always check the calendar and the asset list.")

mission("2-3", 2, "Big numbers at night",
        "Hundreds of megabytes left the network at 2 AM. Exfiltration? Or something boring? Prove it either way.",
        ["Threat intel lookups", "Firewall rules as evidence", "Normal scheduled jobs"],
        [S("exfil", "benign", at=1800)], lambda c: [
            Q("dst", "What destination IP received the data?", "192.0.2.200", "ip", [G_INCIDENT, G_DRILL]),
            Q("intel", "What does Threat Intel say about it?", "clean", "choice", [G_INTEL], options=["malicious", "suspicious", "clean", "unknown"]),
            Q("rule", "Which firewall rule allowed it? (field 'rule')", "allow-backup-offsite", "text", [G_DRILL, G_FIELDS]),
            TRI("tri", 0, tri_guide()),
        ], "The off-site backup runs every night. Its own firewall rule, a known destination, from the backup server. Normal.")

mission("2-4", 2, "Typos versus attacks",
        "Two account lockouts came in. Lockouts happen every day when people mistype passwords. But one of these is different. Find out which.",
        ["Event IDs 4625, 4740, 4724", "Source of failures vs the user's own workstation"],
        [S("lockout", "benign", at=2400), S("lockout", "malicious", at=900)], lambda c: [
            Q("which", "Which alert's failed logons came from a machine that is NOT the user's own workstation?", c.alerts[1]["id"], "choice",
              [G_INCIDENT, G_DRILL, G("Compare the src_ip of the 4625 events with the user's workstation IP (Assets & Identities ▸ Identities)."), G_ASSET],
              options=[c.alerts[0]["id"], c.alerts[1]["id"]]),
            TRI("t1", 0, tri_guide(G("Own workstation, then a Help Desk reset (4724) and a successful logon → benign."))),
            TRI("t2", 1, tri_guide(G("Failures from someone else's machine = someone guessing their password from inside → escalate."))),
        ], "Same alert, opposite answers. The difference was in one field: where the failures came from.")

mission("2-5", 2, "Blocked is not breached",
        "Two noisy alerts: a port scan and inbound RDP. The internet attacks everyone all day. Learn when a real attack still needs no escalation.",
        ["action=blocked vs allowed", "False positives and tuning"],
        [S("port_scan", "external", at=1500), S("rdp_inbound", "blocked", at=800)], lambda c: [
            Q("allowed", "How many of the scanner's connections were ALLOWED?", "0", "number",
              [G_DRILL, G("Add action=allowed to the drilldown search, or click 'action' in FIELDS.")]),
            TRI("t1", 0, tri_guide(G("Real scan, all blocked → handled at Tier 1, low."))),
            TRI("t2", 1, tri_guide(G("Read the rule logic in the alert (Detections): it should only fire on ALLOWED RDP. These were all blocked → the rule misfired → false positive."))),
        ], "Blocked attacks are noise. A rule that fires on them is a false positive and needs tuning - you'll write tuning requests in Chapter 8.")

mission("2-6", 2, "Mixed queue",
        "Three alerts, no hints in the briefing. Use everything from this chapter: drilldown, calendar, intel, assets.",
        ["Working a queue"],
        [S("exfil", "benign", at=3000), S("ssh_brute", "fail", at=1800), S("port_scan", "scanner", at=600)], lambda c: [
            TRI("t1", 0, tri_guide(G_CAL, G_INTEL)), TRI("t2", 1, tri_guide()), TRI("t3", 2, tri_guide(G_ASSET, G_CAL)),
        ], "That's a real queue: two benign, one real-but-failed. Most of a Tier 1's day looks like this.")

# =========================================================================================== CHAPTER 3
mission("3-1", 3, "It worked",
        "Another SSH brute force on WEB01. Brute force alerts are so common people stop looking. Don't.",
        ["Attempt vs success", "Post-compromise activity (sudo)"],
        [S("ssh_brute", "success", at=1200)], lambda c: [
            Q("acct", "Which account did the attacker log in as?", c.sc[0]["facts"]["success_user"], "text",
              [G_DRILL, G("Search for successes from the attacking IP: index=linux action=success src_ip=<IP>")]),
            Q("sudo", "After logging in, did they run commands as root (sudo)? (yes/no)", "yes", "yesno",
              [G("Search: index=linux sudo", "index=linux sudo"), G("A 'COMMAND=/bin/bash' line as USER=root means they got a root shell.")]),
            TRI("tri", 0, tri_guide(G("A successful login + root shell = confirmed compromise → escalate to IR, severity high."))),
        ], "One 'Accepted' line turned a routine alert into an incident. This is why you check every time.")

mission("3-2", 3, "Spray",
        "Cloud sign-in failures across many accounts from one address. This is password spraying: one common password tried against everyone.",
        ["Password spraying vs brute force", "dc() to count accounts"],
        [S("spray", "fail", at=1200)], lambda c: [
            Q("acc", "How many different accounts did the attacking IP try?",
              c.one(f"index=signin src_ip={c.sc[0]['facts']['attacker_ip']} | stats dc(src_user) as n"), "number",
              [G_DRILL, G("Count distinct accounts: index=signin src_ip=<IP> | stats dc(src_user)")]),
            Q("succ", "Did any sign-in from that IP succeed? (yes/no)", "no", "yesno", [G("index=signin src_ip=<IP> result=success")]),
            TRI("tri", 0, tri_guide()),
        ], "Spraying stays under lockout limits by trying each account only once or twice. dc(account) per source is how you see it.")

mission("3-3", 3, "Spray that landed",
        "Same pattern, different ending. Find who was compromised and how the attacker got past MFA.",
        ["Legacy authentication", "Why MFA must cover every protocol"],
        [S("spray", "success", at=1200)], lambda c: [
            Q("who", "Which user's account was successfully signed in to?", c.sc[0]["facts"]["success_user"], "text",
              [G_DRILL, G("index=signin src_ip=<IP> result=success")]),
            Q("app", "Through which app/protocol did it get in?", "Exchange Online (IMAP)", "text",
              [G("Open the success event and read the 'app' field.")], "Old protocols like IMAP can't do MFA - attackers love them."),
            TRI("tri", 0, tri_guide()),
        ], "MFA protects nothing if an old protocol can bypass it. Your report would recommend disabling legacy authentication.")

mission("3-4", 3, "Impossible? Or just travel?",
        "A sign-in from Houston, then another city soon after. Impossible-travel alerts are usually innocent - prove it.",
        ["Impossible travel", "VPN and mobile networks", "Calendar evidence"],
        [S("travel", "benign", at=1500)], lambda c: [
            Q("city", "Which city did the second sign-in come from?", c.sc[0]["facts"]["city"], "text", [G_DRILL]),
            Q("mfa", "Did the second sign-in pass MFA? (yes/no)", "yes", "yesno", [G("Read the 'mfa' field of the second sign-in.")]),
            TRI("tri", 0, tri_guide(G_CAL, G_ASSET)),
        ], "A known traveller, a planned trip, a VPN connection and passed MFA. Benign.")

mission("3-5", 3, "Takeover",
        "Two identity alerts tonight. At least one is a real account takeover. Work out which, and what the attacker did next.",
        ["Account takeover", "MFA fatigue", "Inbox rules as persistence"],
        [S("travel", "malicious", at=2400), S("mfa_spam", "malicious", at=900)], lambda c: [
            Q("rule", "In the impossible-travel alert, what did the attacker do right after signing in? (read the 'app' field)",
              "Exchange Online - New-InboxRule", "text", [G_DRILL]),
            Q("mfa", "In the MFA alert, how many prompts were denied or timed out before one was approved?",
              c.one(f"index=signin src_user={c.sc[1]['facts']['user']} result=failure | stats count"), "number",
              [G_DRILL, G("index=signin src_user=<user> result=failure | stats count")]),
            TRI("t1", 0, tri_guide()), TRI("t2", 1, tri_guide()),
        ], "MFA fatigue: keep pushing until the tired user taps Approve. Both were takeovers → reset, revoke sessions, remove the inbox rule.")

mission("3-6", 3, "New admin in town",
        "Two accounts were added to Domain Admins today - the most powerful group in the company. One was planned.",
        ["Event IDs 4720 / 4728", "Privileged access", "Who did it, from where"],
        [S("new_admin", "benign", at=3000), S("new_admin", "malicious", at=1200)], lambda c: [
            Q("actor", "In the UNPLANNED one, which account made the change?", c.sc[1]["facts"]["actor"], "text",
              [G_INCIDENT, G_DRILL, G_CAL]),
            Q("used", "Was the new account used to log on afterwards? (yes/no)", "yes", "yesno",
              [G(f"index=wineventlog EventCode=4624 user={c.sc[1]['facts']['account']}")]),
            TRI("t1", 0, tri_guide(G_CAL)), TRI("t2", 1, tri_guide()),
        ], "Domain Admin changes without a change ticket are always critical.")

# =========================================================================================== CHAPTER 4
mission("4-1", 4, "Caught in time",
        "The EDR (endpoint detection and response agent) flagged malware. Did it run, or did the EDR stop it?",
        ["EDR actions: quarantined vs detected", "File hashes"],
        [S("malware", "blocked", at=1200)], lambda c: [
            Q("act", "What action did the EDR take?", "quarantined", "text", [G_DRILL, G("Read the 'action' field of the detection.")]),
            Q("hash", "Look up the file's SHA-256 in Threat Intel. What malware family is it?", c.sc[0]["facts"]["family"], "text", [G_INTEL]),
            TRI("tri", 0, tri_guide(G("Quarantined, nothing ran afterwards → handled at Tier 1, medium."))),
        ], "Quarantined = stopped. Still check: did anything else run from that file? (Here: no.)")

mission("4-2", 4, "Not caught in time",
        "Another malware alert. This time the EDR only detected it. Find out what happened next.",
        ["Detected ≠ blocked", "Malware calling home"],
        [S("malware", "ran", at=1500)], lambda c: [
            Q("ran", "Did the file actually start? (yes/no - look for a process_start of the file)", "yes", "yesno", [G_DRILL]),
            Q("c2", "Which domain did the host start contacting right after?",
              c.top(f"index=proxy src={c.sc[0]['facts']['host']} category=Uncategorized | stats count by dest_domain | sort -count"), "text",
              [G("index=proxy src=<host> | stats count by dest_domain | sort -count")]),
            TRI("tri", 0, tri_guide()),
        ], "Detected-but-not-blocked malware that phones home = an infected host. Isolate, escalate.")

mission("4-3", 4, "Encoded doesn't mean evil",
        "Encoded PowerShell on a server. Attackers hide commands this way - but so does IT automation. Decode it.",
        ["Base64 / -EncodedCommand", "Parent processes", "Decoding with the built-in decoder"],
        [S("enc_ps", "benign", at=1200)], lambda c: [
            Q("parent", "What is the parent process?", "CcmExec.exe", "text", [G_DRILL]),
            Q("svc", "Decode the command (Tools ▸ Decoder, 'Base64 → UTF-16LE'). Which Windows service does it restart?", "wuauserv", "text",
              [G("Copy the long text after -EncodedCommand."), G("Open the Decoder (left menu ▸ Decoder), paste it, choose 'PowerShell -EncodedCommand' and decode.")]),
            TRI("tri", 0, tri_guide(G_CAL)),
        ], "Decode first, judge second. This one was SCCM restarting Windows Update - on the calendar.")

mission("4-4", 4, "Word opened PowerShell",
        "Encoded PowerShell on a user's workstation. Check the parent process before anything else.",
        ["Office macros", "Download cradles (IEX ... DownloadString)"],
        [S("enc_ps", "malicious", at=1200)], lambda c: [
            Q("parent", "What launched PowerShell?", "WINWORD.EXE", "text", [G_DRILL]),
            Q("dom", "Decode the command. Which domain does it download from?", c.sc[0]["facts"]["domain"], "text",
              [G("Decoder ▸ PowerShell -EncodedCommand.")]),
            TRI("tri", 0, tri_guide()),
        ], "Word → hidden PowerShell → download = a malicious document. Classic initial access.")

mission("4-5", 4, "Persistence",
        "Two scheduled-task alerts. Attackers create tasks so their malware restarts at every logon. Software updaters do it too.",
        ["Scheduled tasks (4698)", "Look-alike names", "Signed vs unsigned"],
        [S("sched_task", "benign", at=2400), S("sched_task", "malicious", at=900)], lambda c: [
            Q("bin", "In the malicious one, what is the file name the task runs?", "svch0st.exe", "text",
              [G_DRILL, G("Read task_command. Look closely at the spelling.")]),
            TRI("t1", 0, tri_guide(G_CAL)), TRI("t2", 1, tri_guide()),
        ], "svch0st with a zero. Look-alike names in AppData are a favourite disguise.")

mission("4-6", 4, "Covering tracks",
        "Defender got switched off on one machine and a security log was cleared on a server. Attackers tamper with defences right before and after acting.",
        ["Defence evasion", "1102 log cleared", "5001 Defender disabled"],
        [S("defender_off", "malicious", at=2000), S("log_cleared", "malicious", at=700)], lambda c: [
            Q("excl", "Which folder was excluded from Defender scanning?", "C:\\ProgramData\\svc", "text", [G_DRILL]),
            Q("svc", "Before the log was cleared, a service was installed. From which folder did it run?", "C:\\Windows\\Temp", "text",
              [G_DRILL, G("Look at the 7045 event's image_path.")]),
            TRI("t1", 0, tri_guide()), TRI("t2", 1, tri_guide()),
        ], "Turning off defences and wiping logs are loud signals. Both escalate.")

# =========================================================================================== CHAPTER 5
mission("5-1", 5, "Who's scanning inside?",
        "A port scan from inside the network. Workstations don't scan servers.",
        ["Internal reconnaissance", "Lateral movement precursors"],
        [S("port_scan", "internal", at=900)], lambda c: [
            Q("host", "Which workstation is scanning? (look up the source IP)", c.sc[0]["facts"]["host"], "text", [G_INCIDENT, G_ASSET]),
            Q("allowed", "The firewall ALLOWED some of the scan through to servers. Name one destination port that was allowed.",
              [str(r[0]) for r in c._run(f"index=firewall src_ip={c.sc[0]['facts']['src']} dest_ip=10.10.* action=allowed | stats count by dest_port")["rows"]], "number",
              [G("Only the INTERNAL targets matter: index=firewall src_ip=<IP> dest_ip=10.10.* action=allowed | stats count by dest_port")],
              "Those are the doors the attacker found open - SMB, RDP and RPC are exactly what they use to move between machines."),
            TRI("tri", 0, tri_guide()),
        ], "An internal scan usually means a compromised machine mapping the network for its next move.")

mission("5-2", 5, "Heartbeats",
        "Two hosts are making very regular connections. One is malware beaconing to its controller, one is legitimate software.",
        ["Beaconing", "Intervals and jitter", "Vendor software"],
        [S("beacon", "benign", at=600), S("beacon", "malicious", at=300)], lambda c: [
            Q("iv", "In the malicious one, roughly how many seconds apart are the connections?", c.sc[1]["facts"]["interval"], "number",
              [G_DRILL, G("Look at the times of consecutive events - or use: ... | stats count by _time"), G("Accepts ±10 seconds.")], tol=10),
            TRI("t1", 0, tri_guide(G_INTEL, G_CAL)), TRI("t2", 1, tri_guide(G_INTEL)),
        ], "Clockwork + unknown domain + uncategorized = beacon. Clockwork + known vendor + calendar = software.", window=180)

mission("5-3", 5, "Talking through DNS",
        "Long, random-looking DNS names. Some security products look like this. So does data theft over DNS.",
        ["DNS tunnelling", "TXT records", "Tuning false positives"],
        [S("dns_tunnel", "benign", at=1500), S("dns_tunnel", "malicious", at=600)], lambda c: [
            Q("qt", "What DNS record type does the malicious one use?", "TXT", "text", [G_DRILL, G_FIELDS]),
            Q("n", "How many queries did the malicious host send to that domain?",
              c.one(f"index=dns domain={c.sc[1]['facts']['domain']} | stats count"), "number",
              [G("index=dns domain=<domain> | stats count")]),
            TRI("t1", 0, tri_guide(G_INTEL)), TRI("t2", 1, tri_guide(G_INTEL)),
        ], "The AV vendor's lookups were a false positive to tune out. The TXT burst to a 2-day-old domain was tunnelling.")

mission("5-4", 5, "Data walking out",
        "A finance workstation sent a lot of data to the internet. Measure it, and find what was taken.",
        ["Exfiltration", "Staging (zipping before sending)", "Quantifying impact"],
        [S("exfil", "malicious", at=900)], lambda c: [
            Q("mb", "How many MB (megabytes) were uploaded in total? (±5)",
              str(int(float(c.one(f"index=proxy src={c.sc[0]['facts']['host']} http_method=POST | stats sum(bytes_out) as b")) // 1_000_000)), "number",
              [G("index=proxy src=<host> http_method=POST | stats sum(bytes_out)"), G("Divide the bytes by 1,000,000.")], tol=5),
            Q("src", "Which file share was zipped before the upload?", "\\\\FS01\\Finance", "text", [G("index=edr host=<host> 7z")]),
            TRI("tri", 0, tri_guide()),
        ], "Quantify: how much, what, where to. Those three numbers drive the whole response.")

mission("5-5", 5, "The door left open",
        "RDP traffic from the internet was ALLOWED to an internal server. Find out why, and whether anyone got in.",
        ["Exposed services", "Temporary firewall rules", "RDP brute force (4625 type 10)"],
        [S("rdp_inbound", "allowed", at=900)], lambda c: [
            Q("rule", "Which firewall rule allowed it?", "TEMP-vendor-rdp", "text", [G_DRILL, G_FIELDS]),
            Q("fail", "How many failed RDP logons did the attacker make?",
              c.one(f"index=wineventlog EventCode=4625 src_ip={c.sc[0]['facts']['src']} | stats count"), "number",
              [G("index=wineventlog EventCode=4625 src_ip=<IP> | stats count")]),
            TRI("tri", 0, tri_guide()),
        ], "A 'temporary' rule that never got removed. Exposed RDP gets attacked within minutes.")

# =========================================================================================== CHAPTER 6
mission("6-1", 6, "Knocking on the portal",
        "SQL injection attempts against the customer portal. Did any work?",
        ["SQL injection", "HTTP status codes", "Response size"],
        [S("sqli", "fail", at=1200)], lambda c: [
            Q("tool", "Which attack tool's name appears in the user agent? (or 'none')",
              "sqlmap" if "sqlmap" in c.sc[0]["events"][0]["useragent"] else "none", "text", [G_DRILL, G_FIELDS]),
            Q("ok", "How many of the attacker's requests got status 200?",
              c.one(f"index=web src_ip={c.sc[0]['facts']['attacker_ip']} status=200 | stats count"), "number",
              [G("index=web src_ip=<IP> | stats count by status")]),
            TRI("tri", 0, tri_guide()),
        ], "403/404/500 = refused or broken. No 200s = no success.")

mission("6-2", 6, "Data came back",
        "More SQL injection - but this time look at the response sizes.",
        ["Successful SQLi", "Data exposure"],
        [S("sqli", "success", at=1200)], lambda c: [
            Q("bytes", "How many bytes did the successful (200) response contain?",
              c.field(f"index=web src_ip={c.sc[0]['facts']['attacker_ip']} status=200 | head 1", "bytes"), "number",
              [G("index=web src_ip=<IP> status=200 | table _time uri status bytes")]),
            Q("tbl", "Which table did that request read from? (look at the uri: ...FROM <table>)", "users", "text", [G("Read the uri of that event.")]),
            TRI("tri", 0, tri_guide()),
        ], "A 200 with hundreds of KB on a UNION SELECT = the database answered the attacker. Critical.")

mission("6-3", 6, "Shell",
        "A script in the uploads folder is receiving commands. Find out what the attacker did with it.",
        ["Web shells", "Commands in URLs", "Outbound connections from servers"],
        [S("web_shell", "malicious", at=900)], lambda c: [
            Q("path", "What is the web shell's path?", c.sc[0]["facts"]["shell"], "text", [G_DRILL]),
            Q("n", "How many commands were sent to it?", str(c.sc[0]["facts"]["commands"]), "number", [G("Count them: index=web uri=\"*cmd=*\" | stats count  (a value containing = needs quotes)")]),
            Q("out", "WEB01 then connected out to which IP?", "198.51.100.23", "ip", [G("index=firewall src_ip=10.10.1.10 action=allowed")]),
            TRI("tri", 0, tri_guide()),
        ], "A web shell is full control of the server. Critical, escalate immediately.")

mission("6-4", 6, "Bait",
        "Phishing reached several mailboxes. Did anyone bite?",
        ["Email headers: SPF, DKIM, DMARC", "Reply-To mismatches", "Scoping recipients"],
        [S("phishing", "unclicked", at=1500)], lambda c: [
            Q("n", "How many staff received it?", str(c.sc[0]["facts"]["recipients"]), "number",
              [G("index=email subject=\"<subject>\" | stats dc(recipient)")]),
            Q("clicked", "Did anyone visit the phishing domain? (check proxy AND dns) (yes/no)", "no", "yesno",
              [G("index=proxy dest_domain=<domain>  and  index=dns query=<domain>")]),
            TRI("tri", 0, tri_guide()),
        ], "Nobody clicked: purge the emails, block the sender and domain, done at Tier 1.")

mission("6-5", 6, "Hooked",
        "Another phishing wave. This time someone clicked. Find out if they gave away their password.",
        ["Credential harvesting", "GET vs POST"],
        [S("phishing", "clicked", at=1500)], lambda c: [
            Q("who", "Who clicked?", c.sc[0]["facts"]["clicked"][0], "text", [G("index=proxy dest_domain=<domain> | table _time user url http_method")]),
            Q("post", "Did they submit the form (a POST request)? (yes/no)", "yes", "yesno", [G("Look at http_method.")]),
            TRI("tri", 0, tri_guide()),
        ], "A POST to the fake login page = credentials entered. Reset the password and revoke sessions now.")

# =========================================================================================== CHAPTER 7
def _chain_user(rng):
    return rng.choice(["amoreno", "cdiaz", "jromero", "btran", "sward"])


mission("7-1", 7, "One user, three alerts",
        "Three alerts on the same morning, different rules. Your job: show they're one attack, build a case and write the report.",
        ["Correlation", "Cases and timelines", "Incident reports"],
        [S("phishing", "clicked", at=3600, force={"user": "amoreno"}), S("enc_ps", "malicious", at=2400, force={"user": "amoreno"}),
         S("beacon", "malicious", at=600, force={"user": "amoreno"})], lambda c: [
            Q("who", "Which user ties all three alerts together?", "amoreno", "text", [G_INCIDENT, G("Compare the User / Host of each alert.")]),
            CASE("case", [0, 1, 2], "Create a case containing all three alerts and add at least 3 timeline entries (phish click, PowerShell, beacon start).",
                 [G("Investigations (left menu) ▸ New case. Tick the three alerts."), G("Open the case and add timeline entries: time + what happened.")]),
            TRI("t1", 0, tri_guide()), TRI("t2", 1, tri_guide()), TRI("t3", 2, tri_guide()),
            REPORT("rep", "Write the incident report in the case (summary, scope, IOCs, actions, recommendations).",
                   [c.sc[0]["facts"]["domain"], c.sc[1]["facts"]["domain"]], "tp_escalate",
                   [G("Open the case (Investigations) and click 📝 Write the incident report - or use the button in the 🎯 Mission panel. The Phishing and Malware playbooks list what to include.")]),
        ], "Phish → macro → PowerShell download → beacon. Three alerts, one incident. Correlation is the skill.", window=240,
        noise={"level": 1.2})

mission("7-2", 7, "From spray to mailbox",
        "A password spray, then an impossible-travel alert for one of the sprayed users. Connect them.",
        ["Attack chains in identity", "Pivoting on IP and user"],
        [S("spray", "success", at=3000), S("travel", "malicious", at=900)], lambda c: [
            Q("same", "Is the user compromised by the spray the same one in the travel alert? (yes/no)",
              "yes" if c.sc[0]["facts"]["success_user"] == c.sc[1]["facts"]["user"] else "no", "yesno", [G_INCIDENT]),
            TRI("t1", 0, tri_guide()), TRI("t2", 1, tri_guide()),
        ], "Not every pair of alerts is one story. Check the entities before you assume.", window=240)

mission("7-3", 7, "Keys to the kingdom",
        "Kerberoasting, then a service account installing PsExec across the network, then a log cleared. Someone is moving through the domain.",
        ["Kerberoasting", "Lateral movement", "Service account abuse"],
        [S("kerberoast", "malicious", at=3600, force={"user": "cdiaz"}), S("psexec", "malicious", at=1800, force={"user": "cdiaz"}),
         S("log_cleared", "malicious", at=600)], lambda c: [
            Q("src", "Which workstation is the attack coming from?", USERS["cdiaz"]["host"], "text", [G_INCIDENT, G_ASSET]),
            Q("svc", "Which service account was abused for lateral movement?", "svc_backup", "text", [G_DRILL]),
            CASE("case", [0, 1, 2], "Build a case with all three alerts and a timeline of at least 3 entries."),
            TRI("t1", 0, tri_guide()), TRI("t2", 1, tri_guide()), TRI("t3", 2, tri_guide()),
            REPORT("rep", "Write the report for IR.", ["svc_backup", USERS["cdiaz"]["host"]], "tp_escalate"),
        ], "Kerberoast → cracked svc_backup → PsExec everywhere → wipe logs. A domain-wide incident.", window=240, noise={"level": 1.3})

mission("7-4", 7, "The last week",
        "A USB mass-copy and a large upload. HR says someone resigned. Handle it like an insider case: facts, not accusations.",
        ["Insider threat", "Need-to-know", "Facts not intent"],
        [S("usb", "malicious", at=3000), S("exfil", "malicious", at=900)], lambda c: [
            Q("hr", "Who resigned according to the calendar?", c.sc[0]["facts"]["user"], "text", [G_CAL]),
            TRI("t1", 0, tri_guide()), TRI("t2", 1, tri_guide()),
            REPORT("rep", "Write a facts-only report (who, what, when, how much) for IR and HR.",
                   [c.sc[1]["facts"]["domain"]], "tp_escalate"),
        ], "Insider cases are handled quietly with HR and legal. Your job is accurate facts.", window=240)

# =========================================================================================== CHAPTER 8
mission("8-1", 8, "Handoff",
        "End of your shift with alerts still open. A good handoff means nothing is dropped. Triage what you can, then write the handoff.",
        ["Shift handoffs", "Prioritising a queue"],
        [S("ssh_brute", "fail", at=3600), S("travel", "benign", at=2700), S("malware", "ran", at=1800), S("dns_tunnel", "benign", at=1200),
         S("sqli", "success", at=600)], lambda c: [
            TRI("t1", 4, tri_guide(G("Start with the most dangerous: a successful SQL injection is critical."))),
            TRI("t2", 2, tri_guide()),
            HANDOFF("hand", "Write the handoff: every alert you did NOT triage (by ID), its status, and what the next shift should do.",
                    [G("In the 🎯 Mission panel click 🤝 Write the handoff. List each open alert ID with one line each."), G("Mention anything escalated and still pending with IR.")]),
        ], "Prioritise by impact, not by age. And never let an open alert fall between shifts.", window=240, noise={"level": 1.6})

mission("8-2", 8, "Tuning",
        "Two noisy rules keep wasting the team's time. Prove they're false positives and say how to fix them.",
        ["False-positive tuning", "Exclusions", "Rule logic"],
        [S("dns_tunnel", "benign", at=2400), S("rdp_inbound", "blocked", at=900)], lambda c: [
            TRI("t1", 0, tri_guide()), TRI("t2", 1, tri_guide()),
            Q("ex1", "For the DNS rule: which domain should be excluded?", c.sc[0]["facts"]["domain"], "text", [G_DRILL, G_INTEL]),
            Q("ex2", "For the RDP rule: which condition is it missing? (field=value)", "action=allowed", "text",
              [G("Open Detections (left menu) and read the rule logic. Then compare with the events.")]),
        ], "Tuning is how a SOC stays sane. Precise exclusions only - never switch a rule off.", window=180)

mission("8-3", 8, "Final shift",
        "Your final test: a busy day, eight alerts, heavy noise, no hints in the briefing. Triage everything. Pass mark: 80% average.",
        ["Everything"],
        [S("lockout", "malicious", at=6000), S("exfil", "benign", at=5200), S("mfa_spam", "benign", at=4500), S("new_admin", "malicious", at=3800),
         S("beacon", "benign", at=3000), S("web_shell", "malicious", at=2200), S("phishing", "marketing", at=1400), S("kerberoast", "malicious", at=600)],
        lambda c: [TRI(f"t{i}", i, tri_guide()) for i in range(8)],
        "You've worked a full Tier 1 shift. Free Roam is now an endless version of this; Challenge adds the clock.", window=360, noise={"level": 1.8})


# =========================================================================================== runtime
class Ctx:
    """Helpers for computing objective answers from the mission's own data."""

    def __init__(self, session, scens, alerts):
        self.s, self.sc, self.alerts = session, scens, alerts

    def _run(self, q):
        return E.search(self.s, q, earliest="session")

    def one(self, q):
        r = self._run(q)
        return str(r["rows"][0][-1]) if r["type"] == "table" and r["rows"] else "0"

    def top(self, q):
        return self.nth(q, 0)

    def nth(self, q, i):
        r = self._run(q)
        return str(r["rows"][i][0]) if r["type"] == "table" and len(r["rows"]) > i else ""

    def field(self, q, f, table=False):
        r = self._run(q)
        if r["type"] == "table":
            if not r["rows"]:
                return ""
            ci = r["columns"].index(f) if f in r["columns"] else 0
            return str(r["rows"][0][ci])
        return str(r["events"][0]["fields"].get(f, "")) if r["events"] else ""


def start(mid, rng_seed=None):
    m = BY_ID[mid]
    now = time.time()
    seed = rng_seed if rng_seed is not None else random.randrange(10**9)
    rng = random.Random(seed)
    s = E.new_session("story", mid, seed, now, m["window"], m["noise"], live=False, title=f"Mission {mid}: {m['title']}")
    scens, alerts = [], []
    for spec in m["scen"]:
        sc = SC.build(spec["name"], rng, now - spec["at"], spec["variant"], spec["subtle"], spec["force"])
        a = E.inject(s, sc, alert=spec["alert"])
        scens.append(sc)
        alerts.append(a)
    ctx = Ctx(s, scens, [a for a in alerts if a])
    objs = m["objectives"](ctx)
    hidden = []
    for o in objs:
        h = dict(o)
        if o["type"] == "triage":
            h["alert_id"] = ctx.alerts[o["alert"]]["id"]
        if o["type"] == "case":
            h["alert_ids"] = [ctx.alerts[i]["id"] for i in o["alerts"]]
        hidden.append(h)
    s["meta"] = {"mission": mid, "objectives": hidden, "progress": {o["id"]: {"done": False, "tries": 0, "hints": 0, "score": 0} for o in hidden},
                 "handoff": "", "report": None}
    return s


def public_objectives(s):
    out = []
    pr = s["meta"]["progress"]
    for o in s["meta"]["objectives"]:
        p = pr[o["id"]]
        d = {"id": o["id"], "type": o["type"], "text": o["text"], "done": p["done"], "tries": p["tries"], "hints": p["hints"],
             "kind": o.get("kind"), "options": o.get("options"), "score": p.get("score", 0),
             "guide": o["guide"][:p["hints"]] if not p["done"] else o["guide"], "guide_total": len(o["guide"])}
        if o["type"] == "triage":
            d["alert_id"] = o["alert_id"]
        if o["type"] == "case":
            d["alert_ids"] = o["alert_ids"]
        if p["done"] and o.get("explain"):
            d["explain"] = o["explain"]
        if p["done"] and o["type"] == "answer":
            d["answer"] = o["answer"]
        if p.get("revealed"):
            d["answer"] = o.get("answer")
        out.append(d)
    return out


def _norm(v):
    return re.sub(r"\s+", " ", str(v).strip().strip("\"'").lower())


def check(o, given):
    if isinstance(o["answer"], list):
        return any(check(dict(o, answer=a), given) for a in o["answer"])
    kind, ans = o.get("kind"), str(o["answer"])
    g = _norm(given)
    if kind == "number":
        try:
            return abs(float(g.replace(",", "")) - float(ans)) <= float(o.get("tol") or 0)
        except ValueError:
            return False
    if kind == "yesno":
        return g in ("yes", "y", "true") if ans == "yes" else g in ("no", "n", "false")
    if kind == "time":
        m1, m2 = re.match(r"(\d{1,2}):(\d{2})", g), re.match(r"(\d{1,2}):(\d{2})", ans)
        if not m1 or not m2:
            return False
        a, b = int(m1.group(1)) * 60 + int(m1.group(2)), int(m2.group(1)) * 60 + int(m2.group(2))
        return abs(a - b) <= 1
    if kind == "ip":
        return g == _norm(ans)
    return g == _norm(ans) or g.replace("\\\\", "\\") == _norm(ans).replace("\\\\", "\\")


def answer(s, oid, given):
    o = next((x for x in s["meta"]["objectives"] if x["id"] == oid), None)
    if not o or o["type"] != "answer":
        raise E.ModeError("No such question.")
    p = s["meta"]["progress"][oid]
    if p["done"]:
        return {"correct": True, "already": True}
    p["tries"] += 1
    ok = check(o, given)
    if ok:
        p["done"] = True
        p["score"] = max(40, 100 - 15 * (p["tries"] - 1) - 10 * p["hints"]) if not p.get("revealed") else 20
    return {"correct": ok, "explain": o.get("explain", "") if ok else "", "tries": p["tries"]}


def hint(s, oid):
    o = next((x for x in s["meta"]["objectives"] if x["id"] == oid), None)
    if not o:
        raise E.ModeError("No such objective.")
    p = s["meta"]["progress"][oid]
    if p["hints"] < len(o["guide"]):
        p["hints"] += 1
    elif o["type"] == "answer":
        p["revealed"] = True
    return {"guide": o["guide"][:p["hints"]], "revealed": o.get("answer") if p.get("revealed") else None}


def sync(s):
    """Mark triage / case / report objectives done from the session state."""
    pr = s["meta"]["progress"]
    for o in s["meta"]["objectives"]:
        p = pr[o["id"]]
        if p["done"]:
            continue
        if o["type"] == "triage":
            a = next((x for x in s["alerts"] if x["id"] == o["alert_id"]), None)
            if a and a.get("triage"):
                p["done"], p["score"] = True, max(0, a["triage"]["score"] - 5 * p["hints"])
        elif o["type"] == "case":
            for c in s["cases"]:
                if set(o["alert_ids"]) <= set(c["alerts"]) and len(c["timeline"]) >= 3:
                    p["done"], p["score"] = True, max(50, 100 - 10 * p["hints"])
        elif o["type"] == "report" and s["meta"].get("report"):
            p["done"], p["score"] = True, s["meta"]["report"]["score"]
        elif o["type"] == "handoff" and s["meta"].get("handoff_grade"):
            p["done"], p["score"] = True, s["meta"]["handoff_grade"]["score"]


def grade_report(s, form):
    o = next((x for x in s["meta"]["objectives"] if x["type"] == "report"), None)
    if not o:
        raise E.ModeError("This mission has no report.")
    items, pts = [], 0
    summ = str(form.get("summary", "")).strip()
    iocs = str(form.get("iocs", "")).lower().replace("[.]", ".")
    acts = str(form.get("actions", "")).strip()
    recs = str(form.get("recommendations", "")).strip()
    scope = str(form.get("scope", "")).strip()
    if len(summ) >= 80:
        pts += 25
        items.append(["Summary", 25, 25, "Clear summary."])
    else:
        items.append(["Summary", 10 if summ else 0, 25, "Two or three sentences: what happened, how bad, status now."])
        pts += 10 if summ else 0
    hit = [i for i in o["iocs"] if str(i).lower() in iocs]
    p = round(25 * len(hit) / max(1, len(o["iocs"])))
    pts += p
    items.append(["IOCs", p, 25, "All key indicators listed." if p == 25 else f"Missing: {', '.join(str(i) for i in o['iocs'] if i not in hit)}"])
    for name, val, mx, tip in (("Scope", scope, 15, "Which hosts/users/data were affected - and what you checked that was clean."),
                               ("Actions", acts, 20, "What was done, by whom, when."),
                               ("Recommendations", recs, 15, "How to stop it happening again.")):
        got = mx if len(val) >= 30 else (mx // 2 if val else 0)
        pts += got
        items.append([name, got, mx, "Good." if got == mx else tip])
    g = {"score": pts, "items": items}
    s["meta"]["report"] = {**g, "form": {k: str(v)[:4000] for k, v in form.items()}}
    sync(s)
    return g


def grade_handoff(s, text):
    open_ids = [a["id"] for a in E.visible_alerts(s) if not a.get("triage")]
    t = str(text)
    named = [i for i in open_ids if i in t]
    pts = 40 if len(t.strip()) >= 120 else 15 if t.strip() else 0
    pts += round(60 * len(named) / max(1, len(open_ids))) if open_ids else 60
    items = [["Detail", min(40, pts), 40, "Enough detail for the next shift." if len(t.strip()) >= 120 else "Add what each open item needs next."],
             ["Open alerts named", pts - min(40, pts), 60, "Every open alert is listed." if len(named) == len(open_ids) else
              f"Missing: {', '.join(i for i in open_ids if i not in named)}"]]
    s["meta"]["handoff"] = t[:6000]
    s["meta"]["handoff_grade"] = {"score": pts, "items": items}
    sync(s)
    return s["meta"]["handoff_grade"]


def summary(s):
    sync(s)
    pr = s["meta"]["progress"]
    objs = s["meta"]["objectives"]
    done = sum(1 for o in objs if pr[o["id"]]["done"])
    score = round(sum(pr[o["id"]].get("score", 0) for o in objs) / max(1, len(objs)))
    return {"done": done, "total": len(objs), "score": score, "complete": done == len(objs)}


def stars(score):
    return 3 if score >= 90 else 2 if score >= 70 else 1


def guide_all(mid):
    """The full step-by-step guide for a mission (Learn ▸ Mission guides). Built from a sample run."""
    s = start(mid, rng_seed=12345)
    out = []
    for o in s["meta"]["objectives"]:
        out.append({"text": o["text"], "type": o["type"], "guide": o["guide"], "explain": o.get("explain", "")})
    m = BY_ID[mid]
    return {"id": mid, "title": m["title"], "chapter": m["chapter"], "brief": m["brief"], "learn": m["learn"], "objectives": out, "debrief": m["debrief"]}
