"""Threat Intel & Hunting content: concept questions, lessons, story missions, drills."""
import random

from . import attack as AT

# ------------------------------------------------------------------------------------------------ concept bank
# id: (question, right answer, wrong answers, explanation)
CONCEPTS = {
    "tlp_amber": ("A report marked TLP:AMBER can be shared with…", "Your organisation and its clients, on a need-to-know basis",
                  ["Anyone, including the public", "Only the named people in the meeting", "Nobody - it's for the author only"],
                  "TLP 2.0: CLEAR = public · GREEN = your community · AMBER = your organisation (+ clients who need it) · AMBER+STRICT = your organisation only · RED = named recipients only."),
    "tlp_red": ("TLP:RED information may be shared with…", "Only the people it was given to directly", ["Your whole company", "Your sector ISAC", "Anyone"],
                "RED is for named recipients - usually the people in the meeting or call."),
    "tlp_clear": ("Which TLP label means the information can be published publicly?", "TLP:CLEAR", ["TLP:GREEN", "TLP:AMBER", "TLP:WHITE+"],
                  "TLP:CLEAR replaced TLP:WHITE in TLP 2.0 (2022)."),
    "strategic": ("A two-page brief for the board on which threat groups target logistics companies is…", "Strategic intelligence",
                  ["Tactical intelligence", "Technical intelligence", "An indicator feed"], "Strategic = big picture, for decision makers. Tactical = TTPs for defenders. Operational = campaigns/intent. Technical = IOCs."),
    "tactical": ("Details of HOW an actor operates (their TTPs) for your detection engineers is…", "Tactical intelligence",
                 ["Strategic intelligence", "Legal intelligence", "Financial intelligence"], "TTPs feed detections and hunts - tactical intelligence."),
    "isac": ("What is an ISAC?", "A sector-based Information Sharing and Analysis Center", ["An antivirus product", "A type of firewall", "A government law"],
             "ISACs (e.g. Maritime, Financial, Health) let members in one sector share threat information."),
    "osint": ("Threat information collected from public sources (blogs, social media, public reports) is…", "OSINT",
              ["HUMINT", "Closed-source intelligence", "SIGINT"], "Open-Source INTelligence. Closed/proprietary = paid feeds and private groups."),
    "stix": ("STIX is…", "A standard language/format for describing threat intelligence", ["A protocol for sending it", "A malware family", "A SIEM product"],
             "STIX describes (indicators, actors, campaigns, relationships); TAXII transports STIX over HTTPS."),
    "taxii": ("TAXII is…", "A protocol for exchanging threat intelligence (usually STIX) over HTTPS", ["A file format for IOCs", "An ATT&CK tactic", "A sandbox"],
              "Think: STIX = the letter, TAXII = the postal service."),
    "diamond": ("The four corners of the Diamond Model are…", "Adversary, Capability, Infrastructure, Victim",
                ["Recon, Delivery, Exploitation, Objectives", "Confidentiality, Integrity, Availability, Safety", "People, Process, Technology, Data"],
                "Every intrusion event links an adversary using a capability over infrastructure against a victim."),
    "pyramid_bottom": ("On the Pyramid of Pain, what is easiest for an attacker to change?", "File hash values",
                       ["TTPs", "Tools", "Network and host artifacts"], "Bottom to top: hashes, IPs, domains, network/host artifacts, tools, TTPs."),
    "pyramid_top": ("Detecting which of these causes the attacker the most pain?", "TTPs (behaviour)", ["IP addresses", "Domain names", "File hashes"],
                    "Behaviour-based detections survive when the attacker swaps infrastructure and files."),
    "ioa": ("What's the difference between an IoC and an IoA?", "IoCs are evidence something happened; IoAs are behaviour showing an attack in progress",
            ["They mean the same", "IoAs are only IP addresses", "IoCs are only used by governments"],
            "Indicator of Compromise (hash, IP, domain) vs Indicator of Attack (e.g. Office spawning PowerShell)."),
    "apt": ("A well-funded group with long-term, stealthy goals, often state-backed, is called…", "An Advanced Persistent Threat (APT) / nation-state actor",
            ["A script kiddie", "A hacktivist", "An insider"], "Motivations: nation-state = espionage/strategic; organised crime = money; hacktivist = ideology; insider = access."),
    "hacktivist": ("An actor who defaces sites to protest a company's policy is most likely a…", "Hacktivist", ["Nation-state", "Organised crime", "Supply-chain vendor"],
                   "Motive (ideology) is the clue."),
    "insider": ("An employee who copies the client list before resigning is an example of…", "An insider threat", ["An APT", "A hacktivist", "Shadow IT"],
                "Insiders can be malicious or unintentional (careless)."),
    "hunt": ("Threat hunting is best described as…", "Proactively searching for threats that evaded detection, starting from a hypothesis",
             ["Waiting for alerts and triaging them", "Running a vulnerability scan", "Penetration testing"],
             "Hunting assumes compromise. Every good hunt ends with a new or improved detection, even when it finds nothing."),
    "fn": ("An attack happened and no rule fired. That is a…", "False negative", ["False positive", "True positive", "True negative"],
           "False negatives are the most dangerous error - hunting exists to find them."),
    "fp": ("A rule fired on SCCM's nightly maintenance script. That is a…", "False positive (benign activity matched)", ["True positive", "False negative", "True negative"],
           "Tune the rule (an exception or a tighter condition) so it keeps catching the real thing."),
    "sigma": ("Sigma rules are…", "Generic log-detection rules that can be converted to many SIEM query languages",
              ["Antivirus signatures for files", "Network packet signatures only", "A threat actor naming scheme"],
              "Sigma = logs (SIEM). YARA = files/memory. Snort/Suricata = network traffic."),
    "yara": ("YARA is mainly used to…", "Match files (or memory) using strings and byte patterns", ["Search SIEM logs", "Encrypt files", "Scan open ports"],
             "Malware researchers and IR teams classify samples with YARA rules."),
    "lifecycle": ("Which comes first in the threat intelligence lifecycle?", "Planning and direction (requirements)",
                  ["Dissemination", "Analysis", "Feedback"], "Plan/direction → collection → processing → analysis → dissemination → feedback."),
    "confidence": ("A feed gives an IP with 'low confidence, last seen 18 months ago'. Best action?", "Use it to enrich, not to block automatically",
                   ["Block it everywhere immediately", "Ignore all feeds", "Publish it as TLP:CLEAR"],
                   "Indicators age fast. Judge intel by timeliness, relevance, accuracy and confidence."),
    "attack": ("MITRE ATT&CK is…", "A knowledge base of adversary tactics and techniques seen in real attacks",
               ["A vulnerability database (CVE)", "A firewall product", "A compliance framework"], "Tactics = the why (goal), techniques = the how."),
    "killchain_c2": ("In the Lockheed Martin Cyber Kill Chain, which phase comes right after Installation?", "Command and Control (C2)",
                     ["Delivery", "Actions on Objectives", "Weaponization"], "Recon → Weaponization → Delivery → Exploitation → Installation → C2 → Actions on Objectives."),
}

GROUPS = {
    "intel": ["tlp_amber", "tlp_red", "tlp_clear", "strategic", "tactical", "isac", "osint", "lifecycle", "confidence"],
    "models": ["diamond", "pyramid_bottom", "pyramid_top", "ioa", "attack", "killchain_c2", "stix", "taxii"],
    "actors": ["apt", "hacktivist", "insider", "hunt", "fn", "fp"],
    "rules": ["sigma", "yara", "fp", "pyramid_top"],
}


def concept_q(Q, cid, rng):
    q, right, wrong, why = CONCEPTS[cid]
    ch = [right] + list(wrong)
    rng.shuffle(ch)
    return Q(cid, q, "choice", right, choices=ch, explain=why)


def map_q(Q, i, rng, tactic=False):
    obs, tid = AT.OBS[i]
    t = AT.BY_ID[tid]
    if tactic:
        right = t[2]
        others = rng.sample([x[1] for x in AT.TACTICS if x[1] != right], 3)
        ch = [right] + others
        rng.shuffle(ch)
        return Q(f"tac{i}", f"Which ATT&CK TACTIC (the goal) fits this?\n{obs}", "choice", right, choices=ch, explain=f"{tid} {t[1]} → {t[2]}: {AT.TACTIC[t[2]][2]}.")
    pool = [x for x in AT.T if x[0] != tid and x[0].split(".")[0] != tid.split(".")[0]]
    others = rng.sample(pool, 3)
    ch = [f"{tid} {t[1]}"] + [f"{x[0]} {x[1]}" for x in others]
    rng.shuffle(ch)
    return Q(f"map{i}", f"Which ATT&CK technique is this?\n{obs}", "choice", f"{tid} {t[1]}", choices=ch, explain=f"{tid} {t[1]} ({t[2]}): {t[3]}.")


def order_q(Q, kind, rng):
    if kind == "killchain":
        items = [o for o, _p in AT.KC_OBS]
        right = items[:]
        rng.shuffle(items)
        return Q("order_kc", "Put these steps of one intrusion in Cyber Kill Chain order (first to last).", "order", right, choices=items,
                 explain="Recon → Weaponization → Delivery → Exploitation → Installation → C2 → Actions on Objectives.")
    picks = sorted(rng.sample(range(len(AT.TACTICS)), 6))
    right = [AT.TACTICS[i][1] for i in picks]
    items = right[:]
    rng.shuffle(items)
    return Q("order_tac", "Put these ATT&CK tactics in the order an intrusion usually goes through them.", "order", right, choices=items,
             explain="ATT&CK's columns run roughly in attack order: Recon, Resource Dev, Initial Access, Execution, Persistence, PrivEsc, Defense Evasion, "
                     "Credential Access, Discovery, Lateral Movement, Collection, C2, Exfiltration, Impact.")


# ------------------------------------------------------------------------------------------------ story
CHAPTERS = [
    {"n": 1, "title": "Intel foundations", "blurb": "Types of intelligence, sources, TLP, sharing standards and the classic models."},
    {"n": 2, "title": "MITRE ATT&CK", "blurb": "Tactics and techniques - map what you see to a shared language."},
    {"n": 3, "title": "Pivoting on indicators", "blurb": "From one hash to the attacker's whole infrastructure."},
    {"n": 4, "title": "Threat hunting", "blurb": "Hypothesis-driven hunts in the SIEM - no alerts to help you."},
    {"n": 5, "title": "Detection engineering", "blurb": "Turn a noisy rule into one that catches the attack and ignores the business."},
    {"n": 6, "title": "YARA", "blurb": "Rules that recognise a malware family in files."},
    {"n": 7, "title": "Capstone", "blurb": "Intel → hunt → detection, end to end."},
]


def M(mid, ch, title, parts, brief, learn, debrief, guide=()):
    return {"id": mid, "chapter": ch, "title": title, "parts": parts, "brief": brief, "learn": learn, "debrief": debrief, "guide": list(guide)}


# parts: ("concepts", [ids]) ("map", n) ("tactic", n) ("order", "killchain"|"tactics") ("intel", level, [qids]) ("hunt", name) ("detect", name) ("yara", "basic"|"full"|"quiz")
MISSIONS = [
    M("1-1", 1, "What is intelligence?", [("concepts", GROUPS["intel"][:6])], "Leo Park (Threat Intel): 'Data isn't intelligence until it answers a question someone has. Let's start with the vocabulary.'",
      "intel", "Intel is graded by who it's for (strategic/operational/tactical/technical) and handled by TLP. Always ask: timely? relevant? accurate? how confident?"),
    M("1-2", 1, "Models that make sense of attacks", [("concepts", GROUPS["models"][:5]), ("order", "killchain")], "Three models every analyst uses: the Kill Chain, the Diamond, the Pyramid of Pain.",
      "models", "Kill Chain = the stages. Diamond = the relationships. Pyramid = where blocking hurts the attacker most."),
    M("1-3", 1, "Who's attacking, and how we share", [("concepts", GROUPS["actors"][:3] + ["stix", "taxii", "confidence", "lifecycle"])], "Actors, motives, and how intel moves between organisations.",
      "actors", "Motive predicts behaviour. STIX/TAXII let machines share intel; TLP tells humans how far it may go."),
    M("2-1", 2, "Tactics: the why", [("order", "tactics"), ("tactic", 4)], "ATT&CK tactics are the attacker's goals at each stage.", "attack",
      "14 enterprise tactics from Reconnaissance to Impact. Techniques can serve more than one tactic."),
    M("2-2", 2, "Techniques: the how", [("map", 6)], "Map observations to technique IDs - the shared language of reports and detections.", "attack",
      "Use the most specific sub-technique you can prove (T1059.001 PowerShell, not just T1059)."),
    M("2-3", 2, "A whole intrusion", [("map", 5), ("tactic", 3)], "A full ransomware intrusion, one observation at a time.", "attack",
      "Mapping an intrusion end to end shows where you had detections - and where you didn't."),
    M("3-1", 3, "From hash to infrastructure", [("intel", 1, ["family", "c2", "email", "count"])], "An EDR alert gave you a hash. Find who's behind it.", "pivot",
      "Hash → sandbox → C2 domain → WHOIS → reverse WHOIS. Each pivot widens the picture."),
    M("3-2", 3, "Following the trail", [("intel", 2, ["ip_sib", "country", "cert", "neighbor", "actor", "pyramid"])], "Keep pivoting - and learn when a lead is a dead end.", "pivot",
      "Passive DNS, certificates and reports connect infrastructure. Shared hosting is the classic false link."),
    M("4-1", 4, "Office spawning PowerShell", [("hunt", "office_ps")], "Hypothesis: someone opened a weaponised invoice.", "hunting",
      "Parent-child process relationships are one of the best hunting signals: Office should not start shells."),
    M("4-2", 4, "Machines that call home", [("hunt", "beacon")], "Hypothesis: something checks in on a timer.", "hunting",
      "Regular intervals + rare destination = beacon. Always rule out the legitimate software that does the same."),
    M("4-3", 4, "Data hiding in DNS", [("hunt", "dns")], "Hypothesis: data is leaving through DNS.", "hunting",
      "Long names, many unique subdomains and TXT records point to tunnels. Vendor reputation lookups look similar - check."),
    M("4-4", 4, "Roasting service tickets", [("hunt", "kerberoast")], "Hypothesis: someone is Kerberoasting.", "hunting",
      "Many different service tickets with RC4 from one user in seconds is Kerberoasting."),
    M("4-5", 4, "Remote services spreading", [("hunt", "lateral")], "Hypothesis: a stolen service account is moving laterally.", "hunting",
      "Service accounts have predictable homes. The same account somewhere new is a strong lead."),
    M("4-6", 4, "Big uploads", [("hunt", "exfil")], "Hypothesis: data is being staged and uploaded.", "hunting",
      "Archive → upload is the classic exfiltration pattern. Sum bytes_out per destination."),
    M("5-1", 5, "Tune the PowerShell rule", [("detect", "enc_ps")], "The 'Encoded PowerShell' rule fires every night on SCCM. Fix it without losing the real thing.", "detection",
      "Add context (the parent process) rather than excluding the whole behaviour."),
    M("5-2", 5, "Domain Admin additions", [("detect", "new_admin")], "Only the right admin should add Domain Admins.", "detection",
      "Exceptions should be narrow (a named account or host), documented, and reviewed."),
    M("5-3", 5, "PsExec by the wrong account", [("detect", "psexec")], "Admin tool, wrong hands.", "detection",
      "Same tool, different actor - detections that know who's normal beat blanket rules."),
    M("5-4", 5, "Covering tracks", [("detect", "logclear"), ("detect", "defender")], "Two defense-evasion detections with known exceptions.", "detection",
      "Log clearing and AV tampering are rare - easy to alert on precisely once you know the exceptions."),
    M("6-1", 6, "Your first YARA rule", [("concepts", ["yara", "sigma"]), ("yara", "basic")], "Write a rule that finds every GullRAT sample in the set and none of the clean files.", "yara",
      "Pick strings unique to the family. Generic strings (gate.php, MZ) match clean files too."),
    M("6-2", 6, "Variants hide", [("yara", "full")], "Now the variants: one stores its mutex in UTF-16, one lower-cases the marker. One rule for all of them.", "yara",
      "wide = UTF-16 strings, nocase = any case. Combine strings with 'N of them' so one change doesn't break the rule."),
    M("7-1", 7, "Capstone: intel to detection", [("intel", 1, ["family", "c2", "count"]), ("hunt", "office_ps"), ("detect", "enc_ps"), ("map", 2)],
      "An ISAC report, an incoming hash, a quiet SIEM. Run the full cycle.", "cycle",
      "Intel told you what to look for, the hunt found it, the detection makes sure you'll see it next time. That's the loop."),
]
BY_ID = {m["id"]: m for m in MISSIONS}

LESSONS = {
    "intel": ("Threat intelligence basics", """
**Threat intelligence** is information about threats that has been analysed so someone can make a decision with it.

| Level | Audience | Example |
|---|---|---|
| Strategic | Executives, board | "Ransomware crews increasingly target logistics; expect extortion" |
| Operational | SOC/IR leads | "Campaign X is active this month against Gulf Coast ports" |
| Tactical | Analysts, detection engineers | "They use invoice .docm → PowerShell → scheduled task" (TTPs) |
| Technical | Tools | Hashes, IPs, domains (IOCs) |

**Sources:** OSINT (public), closed/proprietary (paid feeds, private groups), **ISACs** (sector sharing), government (CISA advisories), internal (your own incidents - often the best).

**Judging intel:** timeliness, relevance, accuracy, **confidence**. An IP seen 18 months ago at low confidence is enrichment, not a block list entry.

**TLP 2.0 (Traffic Light Protocol):**

| Label | May share with |
|---|---|
| TLP:CLEAR | Anyone (public) |
| TLP:GREEN | Your community (peers, sector) - not public |
| TLP:AMBER | Your organisation and clients, need-to-know |
| TLP:AMBER+STRICT | Your organisation only |
| TLP:RED | Only the named recipients |

**Lifecycle:** planning/direction (requirements) → collection → processing → analysis → dissemination → feedback.
"""),
    "models": ("Kill Chain, Diamond Model, Pyramid of Pain", """
**Lockheed Martin Cyber Kill Chain** - seven stages: Reconnaissance → Weaponization → Delivery → Exploitation → Installation → Command and Control → Actions on Objectives. Break any link and the attack fails.

**Diamond Model** - every intrusion event has four corners: **Adversary**, **Capability** (malware, exploits), **Infrastructure** (domains, IPs), **Victim**. Pivot from one corner to find the others.

**Pyramid of Pain** (David Bianco) - how much it hurts the attacker when you detect/block each indicator type, bottom to top:
1. Hash values (trivial to change)
2. IP addresses (easy)
3. Domain names (simple)
4. Network/host artifacts (annoying - user agents, mutexes, registry keys)
5. Tools (challenging)
6. **TTPs** (tough - they must change how they work)

**IoC vs IoA:** an Indicator of Compromise is evidence something happened (a hash, a C2 domain); an Indicator of Attack is behaviour that shows an attack in progress (Office starting PowerShell).
"""),
    "actors": ("Threat actors and sharing standards", """
| Actor | Motive | Typical behaviour |
|---|---|---|
| Nation-state / APT | Espionage, strategic advantage | Stealthy, patient, custom tools, long dwell time |
| Organised crime | Money | Ransomware, BEC, fraud, info stealers - fast and opportunistic |
| Hacktivist | Ideology, protest | Defacement, DDoS, leaks |
| Insider | Revenge, money, mistakes | Uses legitimate access - hard to spot |
| Script kiddie | Curiosity, fame | Public tools, low skill |

**Sharing:** **STIX** is the JSON language describing intel objects (indicator, malware, threat-actor, attack-pattern, relationship). **TAXII** is the HTTPS protocol that moves STIX between servers and clients. MISP and OpenCTI are common platforms.
"""),
    "attack": ("MITRE ATT&CK", """
ATT&CK is a public knowledge base of how real attackers behave.
- **Tactics** = the goal (the why): 14 in Enterprise, from Reconnaissance (TA0043) to Impact (TA0040).
- **Techniques** (T####) = how they reach it; **sub-techniques** (T####.###) = specific ways. Example: T1059 Command and Scripting Interpreter → T1059.001 PowerShell.
- **Procedures** = what a specific group actually did.

Uses: map alerts and incidents, find **detection gaps** (ATT&CK Navigator heatmaps), compare actors, write reports in a shared language.

Map to the most specific sub-technique you can prove. One action can fit two tactics (a scheduled task can be Execution and Persistence) - pick the one that matches the attacker's purpose at that moment.
"""),
    "pivot": ("Pivoting on indicators", """
Start from what you're sure of, then pivot one hop at a time:

| From | Pivot | To |
|---|---|---|
| File hash | Sandbox / malware report | Family, C2 domains, mutex, dropped files |
| Domain | WHOIS | Registrar, registrant e-mail, creation date |
| Registrant e-mail | Reverse WHOIS | Other domains they registered |
| Domain | Passive DNS | IPs it resolved to, and when |
| IP | Reverse passive DNS / ASN | Other domains on it, hosting provider, country |
| Domain / IP | TLS certificates | Other names (SANs) on the same certificate |

**Watch for false links:** shared hosting (hundreds of unrelated sites on one IP), privacy-protected WHOIS, CDNs, sinkholes. Check dates and history before calling something malicious.

Real tools: VirusTotal, Shodan/Censys, passive DNS services, crt.sh (certificate transparency), urlscan.io, MISP.
"""),
    "hunting": ("Threat hunting", """
**Hunting** = proactively searching for attackers that got past your detections. It **assumes compromise**.

1. **Hypothesis** - based on intel or ATT&CK: "If X were happening here, we'd see Y in Z logs."
2. **Investigate** - search, stack, compare against baseline (what's normal?).
3. **Uncover** patterns or rule them out.
4. **Inform and enrich** - every hunt ends with a new/improved detection or a documented gap, even if it finds nothing.

Useful techniques: **stacking** (count by value, look at the rare ones), **parent-child process** analysis, **frequency/regularity** (beacons), **baselining**, long-tail analysis.

Handy SPL: `| stats count by src, dest_domain | sort -count` · `| stats dc(x) as unique by y` · `| where count < 3` · `| rare process`.
"""),
    "detection": ("Detection engineering", """
A detection must catch the bad thing (**true positive**) and stay quiet on the normal business (**true negative**).

| | Rule fired | Rule didn't fire |
|---|---|---|
| Attack happened | True positive | **False negative** (missed) |
| No attack | **False positive** (noise) | True negative |

**Tuning** without blinding yourself:
- Add context: parent process, account, host role, time - instead of deleting the rule.
- Narrow exceptions: a named account or host, documented with a ticket, reviewed regularly.
- Test against both real attack data and normal data before deploying.

**Rule formats:** SIEM queries (SPL, KQL), **Sigma** (vendor-neutral log rules that convert to SIEM queries), **YARA** (files/memory), **Snort/Suricata** (network traffic).
"""),
    "yara": ("YARA rules", """
```
rule GullRAT_Config {
  meta:
    author = "Kestrel SOC"
  strings:
    $mutex = "Global\\\\gullrat_mtx_1234" ascii wide
    $ua    = "GullRAT/2.1"
    $cfg   = "<<CFG:TIDE>>" nocase
    $mz    = { 4D 5A }
  condition:
    $mz at 0 and 2 of ($mutex, $ua, $cfg)
}
```
- Text strings: modifiers **nocase** (any case), **wide** (UTF-16, common in Windows binaries), **ascii**, **fullword**.
- Hex strings: `{ 4D 5A ?? 00 [2-4] 50 }` - `??` any byte, `[2-4]` a jump.
- Regex: `/gate\\.php\\?id=\\d+/`.
- Conditions: `any of them`, `all of them`, `2 of them`, `any of ($a*)`, `$a and not $b`, `#a > 3` (count), `$a at 0`, `filesize < 200KB`, `uint16(0) == 0x5A4D` (starts with MZ).

Good rules use **several** family-specific strings with an "N of" condition, so one changed string doesn't break them, and avoid generic strings that clean files also contain.
"""),
    "cycle": ("Intel → hunt → detection", """
1. **Intel** says what's coming (an ISAC report, a hash, a campaign).
2. **Pivot** to expand the indicators and learn the TTPs.
3. **Hunt** in your own data for those TTPs - not just the IOCs.
4. **Detect**: turn what you found into a tuned rule.
5. **Share** back (with the right TLP), and measure coverage with ATT&CK.
"""),
}
COURSE = ["intel", "models", "actors", "attack", "pivot", "hunting", "detection", "yara", "cycle"]

DRILLS = {"tactic": ("Technique → tactic", "Which tactic does each technique serve?"),
          "map": ("Observation → technique", "Map what you see to ATT&CK."),
          "concepts": ("Intel concepts", "TLP, models, actors, sharing standards."),
          "pyramid": ("Pyramid of Pain", "Which indicator hurts the attacker more?")}
PYR = ["Hash values", "IP addresses", "Domain names", "Network/host artifacts", "Tools", "TTPs"]


def drill_items(kind, rng):
    items = []
    if kind == "tactic":
        for t in rng.sample(AT.T, 8):
            ch = [t[2]] + rng.sample([x[1] for x in AT.TACTICS if x[1] != t[2]], 3)
            rng.shuffle(ch)
            items.append({"q": f"{t[0]} {t[1]} - which tactic?", "choices": ch, "answer": t[2]})
    elif kind == "map":
        for i in rng.sample(range(len(AT.OBS)), 8):
            obs, tid = AT.OBS[i]
            t = AT.BY_ID[tid]
            ch = [f"{tid} {t[1]}"] + [f"{x[0]} {x[1]}" for x in rng.sample([x for x in AT.T if x[0].split(".")[0] != tid.split(".")[0]], 3)]
            rng.shuffle(ch)
            items.append({"q": obs, "choices": ch, "answer": f"{tid} {t[1]}"})
    elif kind == "concepts":
        for cid in rng.sample(list(CONCEPTS), 8):
            q, right, wrong, _w = CONCEPTS[cid]
            ch = [right] + list(wrong)
            rng.shuffle(ch)
            items.append({"q": q, "choices": ch, "answer": right})
    else:
        for _ in range(6):
            a, b = sorted(rng.sample(range(len(PYR)), 2))
            ch = [PYR[a], PYR[b]]
            rng.shuffle(ch)
            items.append({"q": "Which hurts the attacker MORE when you detect it?", "choices": ch, "answer": PYR[b]})
    return items
