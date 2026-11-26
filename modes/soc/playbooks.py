"""SOC Playbooks (with runbooks), severity matrix, escalation and reporting procedures.

Modelled on how real SOCs write runbooks: trigger -> triage questions -> investigation steps
(with commands) -> decide (true/false positive) -> contain -> escalate -> document.
MITRE ATT&CK IDs and Windows Event IDs are real.
"""

# ------------------------------------------------------------------ severity / SLA
SEVERITY = [
    {"p": "P1", "name": "Critical", "ack": "15 min", "resolve": "4 h",
     "examples": "Active ransomware; confirmed data exfiltration; domain admin compromised; public site defaced",
     "who": "Page Incident Response (Sam) AND SOC Lead (Maya) immediately, by phone. IR notifies the CISO."},
    {"p": "P2", "name": "High", "ack": "30 min", "resolve": "8 h",
     "examples": "Confirmed malware on one host; successful brute force; C2 beaconing; new unauthorized admin account",
     "who": "Escalate to Incident Response (Sam) through a ticket + chat message. Copy Maya."},
    {"p": "P3", "name": "Medium", "ack": "4 h", "resolve": "3 days",
     "examples": "Failed brute force (no success); blocked phishing with clicks but no credential entry; scanner activity",
     "who": "Tier 1 handles it. Escalate only if the investigation finds more."},
    {"p": "P4", "name": "Low", "ack": "1 business day", "resolve": "1 week",
     "examples": "Policy violations; informational alerts; confirmed false positives needing tuning",
     "who": "Tier 1 handles it. Send tuning requests to the SOC Lead."},
]

SEVERITY_RULES = """How to pick severity - ask in this order:
1. Is it ACTIVE and SPREADING or destroying data right now?      -> P1
2. Is a host, account or data CONFIRMED compromised?              -> P2 (P1 if it's a crown jewel: DC01, DB01, an admin)
3. Is it an ATTEMPT that failed / was blocked, but real?          -> P3
4. Is it noise, policy, or a false positive?                      -> P4
Raise one level if: an admin/service account, DC01 or DB01, customer data, or the public website is involved.
When unsure between two levels, pick the HIGHER one and say why. Downgrading later is normal; missing a P1 is not."""

# ------------------------------------------------------------------ procedures (escalation, reporting, handoff)
PROCEDURES = {
    "escalation": {
        "title": "Escalation procedure",
        "text": """WHEN to escalate (any one is enough):
  * Anything confirmed compromised (host, account, data)                 -> Incident Response (Sam Okoro)
  * Anything P1/P2 (see Severity matrix)                                 -> IR, copy SOC Lead (Maya Torres)
  * You need to block/contain something you're not authorised to touch   -> IR
  * New indicator worth tracking (IP, domain, hash) / attribution        -> Threat Intel (Leo Park)
  * Business impact question (can we shut WEB01 down?)                   -> SOC Lead -> business owner
  * You're stuck past half the SLA                                       -> SOC Lead. Escalating early is not failure.

WHAT an escalation must contain (Tier 2 should never have to ask you a question):
  1. One-line summary          "Successful SSH brute force against WEB01 from 203.0.113.7"
  2. Severity + why            "P2 - confirmed successful login after 340 failures"
  3. What / where / when       Hosts, accounts, first seen / last seen (with time zone)
  4. Evidence                  The log lines, counts, hashes - and where the files are
  5. IOCs (defanged)           203.0.113[.]7, evil-cdn[.]com, SHA256 ...
  6. What you already did      "Checked 30 days of logs, no other hosts hit. Did NOT block yet."
  7. What you need from them   "Approve blocking the IP at FW01 and disabling account 'deploy'."

HOW: ticket first (it's the record), then a chat/phone ping for P1/P2. Never escalate only by chat.""",
    },
    "reporting": {
        "title": "Incident report",
        "text": """Every closed case gets a report. Write it for someone reading it in 6 months with no context.

  SUMMARY        2-3 sentences. What happened, how bad, current status. Write this LAST.
  CLASSIFICATION True positive / False positive / Benign true positive. Severity (P1-P4).
  TIMELINE       Timestamped facts, oldest first. "2026-06-07 01:23:26 UTC - first failed login from 203.0.113.7"
  SCOPE          Hosts, accounts, data affected. Say what you checked and found CLEAN too.
  IOCs           Defanged: hxxp://, [.] - so nobody clicks them by accident.
  ROOT CAUSE     How it got in / why it fired. "Unknown" is allowed - say what's missing to know.
  ACTIONS TAKEN  What you (and others) did, with times.
  RECOMMENDATIONS Concrete: "Disable password auth on WEB01 SSH; add fail2ban" - not "improve security".
  MITRE ATT&CK   Technique IDs, e.g. T1110.001 Password Guessing.

Rules: facts vs. assumptions are labelled. No blame language. UTC timestamps. Numbers, not adjectives
("412 failed logins in 9 minutes", not "a lot of failed logins").""",
    },
    "spl": {
        "title": "SPL cheat sheet (SIEM search)",
        "text": """SEARCH FIRST, THEN PIPE.   base search | command | command ...
Start broad, look at a few events, then narrow down. Always pick the smallest time range that answers the question.

BASE SEARCH
  index=auth                          one data source (auth, wineventlog, edr, dns, proxy, firewall, web, signin, vpn)
  index=auth action=failure           field=value  (case-insensitive values)
  src_ip=203.0.113.*                  * wildcard
  status!=200   bytes>1000000         != > < >= <=  (numbers)
  "Failed password"   powershell      free text matches the raw event
  user=root OR user=admin             OR binds tighter than the implied AND:
  index=edr parent=WINWORD.EXE OR parent=EXCEL.EXE   means  index=edr AND (parent=... OR parent=...)
  NOT action=success   (a OR b)       NOT, parentheses
  earliest=-15m  earliest=-24h        time range inside the search (overrides the picker)

TRANSFORMING (turn events into a table)
  | stats count by src_ip                         count per value
  | stats count dc(user) as accounts by src_ip    several aggregations; dc = distinct count
  | stats sum(bytes_out) as out avg(bytes) values(user) by host
  | top limit=5 user        | rare process        most / least common values (+ percent)
  | timechart span=10m count by action            counts over time
  | table _time host user cmd                     pick columns

FILTER / SHAPE
  | where count > 20        | where like(cmd, "%-enc%")      | where cidrmatch("10.0.0.0/8", src_ip)
  | search user=alice       (filter again with search syntax)
  | sort -count             (- = descending)   | head 10   | tail 5   | dedup src_ip
  | eval MB = round(bytes_out/1024/1024, 1)    | eval long = len(query) > 40
  | rename src_ip as attacker                  | fields host user cmd
  | rex field=_raw "user=(?<who>\\w+)"        extract new fields with a regex (named groups)

EVAL / WHERE FUNCTIONS
  len lower upper round tonumber tostring like match isnull isnotnull if case coalesce substr split mvindex cidrmatch now strftime

PATTERNS THAT ANSWER REAL QUESTIONS
  Brute force that worked:   index=auth src_ip=X action=success
  Password spray:            index=wineventlog EventCode=4625 | stats dc(user) as accounts count by src_ip | where accounts > 5
  Beaconing:                 index=proxy | stats count by host, dest_domain | where count > 20
  Big uploads:               index=proxy | stats sum(bytes_out) as out by host, dest_domain | sort -out
  New admins:                index=wineventlog EventCode=4728 OR EventCode=4732 | table _time user target_user group
  Odd parents:               index=edr process=powershell.exe | stats count by parent

INTERVIEW TIP: be able to explain stats vs table, why you filter in the base search (speed), and what dc() is.""",
    },
    "handoff": {
        "title": "Shift handoff",
        "text": """At the end of every shift, leave a note the next analyst can act on in 2 minutes:

  OPEN CASES     Ticket, severity, status, next action, who's waiting on what.
  WATCH LIST     Things that aren't incidents yet: "203.0.113.7 scanning WEB01 - re-check at 06:00".
  ESCALATED      What went to IR / Intel, and whether they acknowledged.
  CHANGES        Blocks put in place, rules tuned, systems down for maintenance.
  NOTES          Anything weird. "SIEM ingestion from DB01 lagged ~20 min around 02:00".""",
    },
    "triage": {
        "title": "Triage: true positive or false positive?",
        "text": """TRUE POSITIVE         The alert is right and it's malicious.             -> contain / escalate
BENIGN TRUE POSITIVE  The alert is right, but it's authorised/expected.  -> close, document, maybe tune
                      (the pentest team, IT's scheduled admin script, the backup job)
FALSE POSITIVE        The rule fired on something that isn't what it looks for. -> close, request tuning
FALSE NEGATIVE        Something malicious the rules MISSED - you find these while hunting.

Before closing anything as false/benign, you must be able to say WHY in one sentence, backed by evidence
(a change ticket, the asset owner's confirmation, the log line that proves it). "Looks fine" is not a reason.""",
    },
}

# ------------------------------------------------------------------ playbooks
from .playbook_defs import PLAYBOOKS          # high-level playbooks (phases, roles, decisions)
from .runbooks import RUNBOOKS                # the detailed step-by-step runbooks each phase points to

for _p in PLAYBOOKS:                          # compatibility fields used elsewhere
    _p.setdefault("triage", [])
    _p.setdefault("escalate", "")
    _p.setdefault("contain", "")


def check():
    """Every playbook phase must point at runbooks that exist (selftest)."""
    out = []
    for p in PLAYBOOKS:
        if len(p["phases"]) < 3:
            out.append(f"{p['id']}: fewer than 3 phases")
        for ph in p["phases"]:
            for r in ph["runbooks"]:
                if r not in RUNBOOKS:
                    out.append(f"{p['id']} / {ph['name']}: unknown runbook {r}")
    return out


BY_ID = {p["id"]: p for p in PLAYBOOKS}
CATEGORIES = []
for _p in PLAYBOOKS:
    if _p["cat"] not in CATEGORIES:
        CATEGORIES.append(_p["cat"])

# which playbook goes with which ticket type
def catalog():
    return [{"id": p["id"], "title": p["title"], "cat": p["cat"], "sev": p["sev"]} for p in PLAYBOOKS]
