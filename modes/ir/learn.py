"""Incident Response lessons and drills."""
import random

LESSONS = {
    "lifecycle": ("The incident response lifecycle", """
**NIST SP 800-61 Rev. 2** (2012) defines the lifecycle most IR plans - and the CySA+ exam - use:

1. **Preparation** - IR policy and plan, playbooks, the team (CSIRT) and contact lists, tools and a "jump bag", training and exercises, logging turned on *before* you need it.
2. **Detection & Analysis** - spot indicators, triage events into incidents, determine scope and severity, document everything.
3. **Containment, Eradication & Recovery** - stop the spread, remove the attacker and their persistence, restore systems safely.
4. **Post-Incident Activity** - lessons learned, root cause, after-action report, update the plan.

It's a **loop**: lessons learned feed Preparation. Detection and containment also loop - new findings widen the scope.

**NIST SP 800-61 Rev. 3** (final April 2025) replaced Rev. 2. It describes incident response as part of cybersecurity risk management using the six
**CSF 2.0 Functions**: **Govern, Identify, Protect** (preparation), **Detect, Respond, Recover** (the incident itself) - with continuous improvement throughout.
Know both: the four phases for the exam's lifecycle questions, the CSF mapping for modern frameworks.

**Event vs incident:** an *event* is any observable occurrence (a login, a blocked scan). An *incident* violates security policy or threatens confidentiality,
integrity or availability.
"""),
    "prep": ("Preparation: plans, people and practice", """
| Item | Why |
|---|---|
| IR policy & plan | Authority, scope, definitions, severity levels, escalation |
| Playbooks / runbooks | Step-by-step for common incidents (ransomware, BEC, lost laptop) |
| CSIRT roster & call tree | Primary + backup for each role, out-of-band numbers, tested regularly |
| Out-of-band communications | The attacker may read e-mail/chat, or it may be down |
| Retainers | DFIR firm, outside counsel, PR firm - on contract *before* you need them |
| Cyber insurance | Know the notice requirements and approved vendors |
| Logging & time sync | You can't investigate what you didn't log; NTP keeps timelines accurate |
| Jump bag | Write blockers, drives, cables, forms, laptop with tools |

**Exercises:**
- **Tabletop** - discussion-based walkthrough of a scenario (what this mode simulates).
- **Walkthrough** - step through the plan with the people who'd perform it.
- **Functional / simulation** - teams carry out some actions in a controlled setting.
- **Full-scale** - live, multi-team, real systems and people.

**Team roles:** IR lead (coordination), technical responders, IT operations, Legal, Communications/PR, HR, executive leadership, and external partners
(DFIR firm, insurer, law enforcement).
"""),
    "detect": ("Detection, analysis and severity", """
**Sources of indicators:** SIEM alerts, EDR, IDS/IPS, DLP, user reports, threat intel, third parties (customers, researchers, law enforcement).

**Triage questions:** Is it real (true positive)? What's affected? Is it still happening? How bad is it?

**Severity / prioritisation** (NIST's classic factors):
- **Functional impact** - effect on business operations (none → low → medium → high).
- **Information impact** - was data exposed, changed or destroyed? (privacy, proprietary, integrity loss).
- **Recoverability** - how hard, and how long, to recover (regular → supplemented resources → not recoverable).

**Scoping:** find every affected host, account and data set. Pivot on indicators: same IP, same account, same hash, same technique.

**Document from the first minute:** who, what, when (with time zone), actions taken and why. The incident log becomes evidence and the basis of the report.
"""),
    "contain": ("Containment strategies", """
Goals: stop the damage, keep evidence, keep the business running as much as possible.

| Strategy | Example |
|---|---|
| **Isolation** | EDR network containment, unplug the network cable, move to a quarantine VLAN |
| **Segmentation** | Firewall rules between zones so the attacker can't move laterally |
| **Removal / disabling** | Disable compromised accounts, revoke sessions and tokens, revoke keys |
| **Blocking** | Block IPs, domains, hashes at firewall / proxy / EDR / WAF |
| **Virtual patching** | A WAF / IPS rule that blocks an exploit until the code is fixed |

**Choosing a strategy** depends on: potential damage, need to preserve evidence, service availability, time and resources, duration (temporary vs permanent).

**Keep it powered on** where possible - memory holds running processes, network connections and sometimes encryption keys. Power off only if destruction is imminent
and isolation is impossible.

**Credentials:** a password reset doesn't kill existing sessions - revoke sessions/tokens too. If domain admin was compromised, reset all privileged accounts and the
**krbtgt** account twice to invalidate forged Kerberos tickets.
"""),
    "evidence": ("Evidence handling", """
**Order of volatility** (RFC 3227) - collect the most fleeting first:
1. CPU registers, cache
2. Memory: routing/ARP tables, process table, network connections, RAM
3. Temporary file systems, swap / page file
4. Disk
5. Remote logging and monitoring data
6. Physical configuration, network topology
7. Archival media (backups)

**Chain of custody** - a record of who handled each item, when, where and why, for every transfer. Gaps let the other side challenge the evidence.

**Forensic copies:** image with a **write blocker**, hash the original and the image (SHA-256), work only on copies.

**Legal hold** - an instruction to preserve all relevant records (and suspend routine deletion) because litigation or investigation is expected.

**Admissibility basics:** documented, unaltered (hashes), collected lawfully, handled by trained people.
"""),
    "recover": ("Eradication and recovery", """
**Eradication** - remove the attacker completely:
- Find and remove persistence: new accounts, scheduled tasks, services, run keys, GPOs, web shells, cloud identities/keys.
- Close the entry point: patch the vulnerability, enforce MFA, fix the misconfiguration.
- Rotate every credential the attacker could have seen.
- Reimage (rebuild) rather than "clean" when in doubt.

**Recovery** - return to normal safely:
- Restore from **known-good** backups (offline / immutable, verified clean) in an isolated segment first.
- Prioritise by **business impact analysis** (BIA).
- Validate, then reconnect, then **monitor closely** - attackers often try to return.

**Continuity terms:**
| Term | Meaning |
|---|---|
| **RTO** - Recovery Time Objective | How quickly a system must be back |
| **RPO** - Recovery Point Objective | How much data loss (time) is acceptable - drives backup frequency |
| **MTD** - Maximum Tolerable Downtime | The longest the business can survive without it |
| **MTTD / MTTR** | Mean time to detect / to respond (or recover) - IR performance metrics |

**Backups:** 3-2-1 rule - 3 copies, 2 media types, 1 offsite (ideally offline or immutable).
"""),
    "comms": ("Communication and escalation", """
**Need to know** - share incident details only with people who need them. Use **out-of-band** channels if systems may be compromised.

| Stakeholder | Typical owner |
|---|---|
| Executives / board | CISO / IR lead - impact, risk, decisions needed |
| Legal counsel | Notification decisions, privilege, legal hold, contracts |
| Regulators | Legal - deadlines vary by law (e.g. GDPR: 72 hours to the authority after becoming aware of a qualifying breach) |
| Customers / affected people | Legal + Communications |
| Media | Communications only - one voice, approved holding statements |
| Law enforcement | Legal / leadership - e.g. FBI field office or IC3 in the US |
| Cyber insurer | Notify early - policies often require prompt notice and approved vendors |
| Employees | HR + Communications |

**Good external statements** are factual, avoid speculation and blame, say what you're doing and what the reader should do.

**Escalation** follows the severity levels in the IR plan: who gets called, how fast, and who can authorise business-impacting actions (taking a system offline).
"""),
    "post": ("Post-incident activity", """
**Lessons learned meeting** - soon (within about two weeks), **blameless**, with everyone involved. Questions: What happened and when? How well did staff and
management perform? Were procedures followed and adequate? What would we do differently? What indicators should we watch for?

**Root cause analysis** - the underlying cause, not just the trigger (e.g. "no MFA on VPN service account", not "an attacker logged in").

**Reports:**
- **Executive summary** - plain language: impact, data exposed, cost, actions taken and planned.
- **Technical report** - timeline, indicators, evidence, systems affected, remediation details.

**Metrics:** dwell time (attacker in → detected), MTTD, MTTR, cost, number of systems/records affected.

**Follow-through:** update the IR plan and playbooks, fix controls (people / process / technology), share IoCs (with the right TLP), retest.
"""),
    "ransom": ("Ransomware and extortion", """
- **Double extortion** - encrypt the data AND threaten to leak stolen copies. **Triple** adds DDoS or contacting victims' customers.
- Typical path: initial access (phishing, VPN without MFA, exposed RDP) → credential theft → lateral movement (PsExec, RDP) → exfiltration → backup deletion → encryption.
- **Paying** is a leadership decision with Legal and the insurer. Considerations: no guarantee of a working decryptor or data deletion, funding crime, and US Treasury
  **OFAC** sanctions - paying a sanctioned group can be illegal. Law enforcement generally advises against paying.
- **Report** to law enforcement - they may have decryptors or intelligence, and reporting is often expected.
- **Best defence:** offline/immutable backups that are tested, MFA everywhere (especially remote access), EDR, network segmentation, fast detection.
"""),
}
COURSE = ["lifecycle", "prep", "detect", "contain", "evidence", "recover", "comms", "post", "ransom"]

PHASE_ITEMS = [
    ("Writing a ransomware playbook", "Preparation"), ("Running a tabletop exercise", "Preparation"), ("Buying write blockers for the jump bag", "Preparation"),
    ("Testing the call tree", "Preparation"), ("Triage of a SIEM alert", "Detection & Analysis"), ("Deciding the incident's severity", "Detection & Analysis"),
    ("Finding every host that talked to the C2 domain", "Detection & Analysis"), ("Isolating an infected laptop with EDR", "Containment"),
    ("Disabling a compromised account", "Containment"), ("Blocking the attacker's IP at the firewall", "Containment"),
    ("Removing a malicious scheduled task", "Eradication & Recovery"), ("Restoring a server from a clean backup", "Eradication & Recovery"),
    ("Patching the exploited VPN", "Eradication & Recovery"), ("Holding the lessons-learned meeting", "Post-Incident Activity"),
    ("Writing the after-action report", "Post-Incident Activity"), ("Root cause analysis", "Post-Incident Activity"),
]
PHASES = ["Preparation", "Detection & Analysis", "Containment", "Eradication & Recovery", "Post-Incident Activity"]
VOL = ["CPU registers and cache", "RAM and running processes", "Network connections", "Swap / page file", "Disk image", "Remote logs (SIEM)", "Backup tapes"]
VOL_RANK = {"CPU registers and cache": 0, "RAM and running processes": 1, "Network connections": 1, "Swap / page file": 2, "Disk image": 3, "Remote logs (SIEM)": 4,
            "Backup tapes": 5}
OWNERS = [("Deciding whether to notify regulators", "Legal counsel"), ("Talking to a journalist", "Communications / PR"),
          ("Disciplining the employee who clicked", "Human Resources"), ("Approving a ransom payment decision", "Executive leadership"),
          ("Imaging a hard drive", "IR team"), ("Restoring servers from backup", "IT operations"), ("Placing a legal hold", "Legal counsel"),
          ("Coordinating the response and the timeline", "IR team"), ("Telling the board about business impact", "Executive leadership")]
ROLES = ["IR team", "IT operations", "Legal counsel", "Communications / PR", "Human Resources", "Executive leadership"]
TERMS = [("How quickly a system must be restored after an outage", "RTO"), ("How much data (in time) the business can afford to lose", "RPO"),
         ("How long the attacker was inside before anyone noticed", "Dwell time"), ("The longest the business can survive without a process", "MTD"),
         ("Average time to notice incidents", "MTTD"), ("Average time to respond to / recover from incidents", "MTTR"),
         ("An instruction to preserve records because litigation is expected", "Legal hold"),
         ("A record of every person who handled a piece of evidence", "Chain of custody")]
TERM_CHOICES = ["RTO", "RPO", "MTD", "MTTD", "MTTR", "Dwell time", "Legal hold", "Chain of custody"]

DRILLS = {"phase": ("Which phase?", "Put IR activities into the right lifecycle phase."),
          "volatility": ("Order of volatility", "Which evidence disappears first?"),
          "owner": ("Who owns it?", "Match the task to the right person on the team."),
          "terms": ("IR vocabulary", "RTO, RPO, MTD, dwell time, legal hold…")}


def drill_items(kind, rng=None):
    rng = rng or random.Random()
    out = []
    if kind == "phase":
        for t, p in rng.sample(PHASE_ITEMS, 8):
            out.append({"q": t, "choices": PHASES, "answer": p})
    elif kind == "volatility":
        for _ in range(6):
            a, b = rng.sample(VOL, 2)
            while VOL_RANK[a] == VOL_RANK[b]:
                a, b = rng.sample(VOL, 2)
            first = a if VOL_RANK[a] < VOL_RANK[b] else b
            ch = [a, b]
            rng.shuffle(ch)
            out.append({"q": "Which should you collect FIRST?", "choices": ch, "answer": first})
    elif kind == "owner":
        for t, r in rng.sample(OWNERS, 7):
            out.append({"q": t, "choices": ROLES, "answer": r})
    else:
        for t, a in rng.sample(TERMS, 7):
            ch = [a] + rng.sample([x for x in TERM_CHOICES if x != a], 3)
            rng.shuffle(ch)
            out.append({"q": t, "choices": ch, "answer": a})
    return out
