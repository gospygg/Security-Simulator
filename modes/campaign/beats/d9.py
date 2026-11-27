"""Act 4, beat 37 - Checkpoint 4: Reporting and Communication (CySA+ domain 4). Twelve exam-style questions drawn from this pool, set in the
campaign's world. 75% to pass and unlock the epilogue; every try draws a fresh set. The campaign's own questions - Exam Prep's bank is never used."""
import random
import time

from ..util import F_radio

META = {"id": "d9", "n": 37, "title": "Checkpoint 4: Reporting and Communication", "desk": "form", "where": "Certification checkpoint", "clock": "Sat 7 Nov",
        "from": "Dana Okafor, CISO", "role": "Analyst - end of week review", "gate": 75,
        "brief": "A storm, a ransomware attack, and a board that wants answers in plain English. Before the campaign's last chapter, Dana wants reporting and "
                 "communication to be second nature: twelve questions, the way the CySA+ exam asks them. 75% to move on - and you can try again as often as you need.",
        "objectives": ["Answer all twelve questions", "Score 75% or more to unlock the epilogue"]}
N_Q = 12
POOL = [  # (objective, question, [options], correct index, explanation) - keep the right answer no longer than the others
    ("4.1", "Which metric is a key risk indicator (KRI) rather than a key performance indicator (KPI)?",
     ["Accounts with remote access but no MFA", "Average time to triage a SOC alert", "Patches applied within the SLA, as a share", "Tickets closed per analyst each week"], 0,
     "KRIs show exposure that could hurt you; KPIs show how well a process performs."),
    ("4.1", "A vulnerability report for the board should lead with:",
     ["Business risk and the decisions needed", "Every CVE found, sorted by its CVSS", "The scanner's raw output, as an appendix", "The tools the scanning team used"], 0,
     "Directors decide on risk and money; technical detail goes in an appendix."),
    ("4.1", "Which shows leadership whether vulnerability remediation is improving over time?",
     ["Mean time to remediate, trended monthly", "The total number of findings in one scan", "The highest CVSS score found this month", "How many scanners the team runs"], 0,
     "A trend in speed against the SLA shows direction; single counts don't."),
    ("4.1", "A critical finding can't be patched until a vendor releases a fix. What does the report show?",
     ["The risk, compensating controls and a review date", "Nothing until the vendor's patch actually arrives", "The finding marked as fixed, to keep the trend clean",
      "Only the CVSS base score, without any other context"], 0, "Open risks are reported honestly, with what's being done about them."),
    ("4.1", "What is a service level agreement (SLA) for vulnerability remediation?",
     ["The agreed deadline to fix findings, by severity", "A contract that guarantees no breaches will happen", "The scanner vendor's promise on scan speed",
      "The time it takes to write the monthly report"], 0, "For example: KEV in 48 hours, critical in 15 days."),
    ("4.1", "Who should normally own the decision to accept a vulnerability risk?",
     ["The business owner of the affected system", "The analyst who found the vulnerability", "The vendor of the vulnerable software", "The scanner, based on the CVSS score"], 0,
     "Risk is accepted by whoever owns the business consequence."),
    ("4.2", "During a ransomware incident, the attackers may be reading staff e-mail. How should the IR team communicate?",
     ["Through a channel outside the affected systems", "Through e-mail, but marked as confidential", "Through the IR Teams channel, as usual", "Only face to face, in the office"], 0,
     "Out-of-band communication keeps the response hidden from the attacker."),
    ("4.2", "Who should speak to the media during an incident?",
     ["One designated spokesperson, with approved words", "Whichever manager the reporter reaches first", "The CISO, in technical detail, to show expertise",
      "Nobody - 'no comment' to every question, always"], 0, "One voice, consistent, factual."),
    ("4.2", "What belongs in a holding statement issued early in an incident?",
     ["That there's an incident being handled", "The ransomware family and how it got in", "A promise that no data was taken at all", "The name of the employee involved"], 0,
     "Facts you're sure of, nothing that helps attackers or might prove wrong."),
    ("4.2", "Who decides whether a data breach must be reported to regulators?",
     ["Legal counsel, using the incident's facts", "The SOC analyst who found the breach", "The IT helpdesk, which talks to users most", "The attackers, by publishing or not"], 0,
     "Security supplies the facts; Legal applies the law and contracts."),
    ("4.2", "Why give stakeholders updates at fixed times, even with no news?",
     ["A predictable rhythm stops rumours spreading", "Regulators require an update every two hours", "It keeps the incident in the news cycle", "It proves the SOC is working overtime"], 0,
     "'No change' is an update - silence breeds speculation."),
    ("4.2", "An incident report's root cause section should describe:",
     ["Conditions that allowed it, which can be fixed", "The people who made the mistakes, by name", "The attacker's likely motives and nationality", "Every log line that was examined"], 0,
     "Root causes are about process and controls, not people."),
    ("4.2", "Which is the best measure of how quickly the SOC noticed an attack?",
     ["Time from first malicious activity to detection", "Time from detection to the final report", "Time from the alert to the ticket's closure", "Time from containment to full recovery"], 0,
     "That's mean time to detect (MTTD)."),
    ("4.2", "What is the main purpose of a lessons-learned meeting?",
     ["To improve the process so it doesn't recur", "To decide who should be disciplined for it", "To close the ticket in the case system", "To brief the media on what happened"], 0,
     "Post-incident activity feeds back into preparation."),
    ("4.2", "A customer's contract lets them audit Kestrel after a breach. What do they receive?",
     ["What the contract requires, as Legal approves", "Everything, including staff names and logs", "Nothing - incident reports never leave", "Only the press release, like everyone else"], 0,
     "Contracts can require disclosure; Legal shapes it."),
    ("4.2", "The leak site claims 220 GB was stolen; egress logs show 38 GB. What does the report say?",
     ["What the evidence shows, noting the claim", "220 GB, since the attackers ought to know", "Nothing, until the data actually appears", "Both figures, without saying which is right"], 0,
     "Report facts from evidence; note unverified claims as claims."),
    ("4.1", "What does a vulnerability management dashboard for system owners mainly need?",
     ["Their own open findings, due dates and fixes", "The organisation's overall security rating", "Every finding company-wide, unfiltered", "The CVSS formula and how it's calculated"], 0,
     "Owners need what's actionable for them."),
    ("4.1", "Why include compliance status (e.g. PCI DSS scan results) in vulnerability reports?",
     ["Failing them has legal or contract consequences", "Compliance and security are the same thing", "Auditors only accept reports with charts", "It replaces the need for internal scans"], 0,
     "Compliance obligations carry their own risk - but compliant isn't the same as secure."),
    ("4.2", "Which stakeholder must hear about the incident before any contact with the attackers?",
     ["The cyber insurer, under the policy terms", "The company's social media followers", "Every supplier Kestrel has ever used", "The ransomware group's negotiator"], 0,
     "Most policies require notice and approved negotiators before contact."),
    ("4.2", "Mean time to respond (MTTR) is usually measured:",
     ["From detection to containment or recovery", "From the attack's start to its detection", "From the board meeting to the budget", "From the patch release to its install"], 0,
     "MTTD is start-to-detection; MTTR is what happens after."),
]


def init(st, F, d):
    rng = random.Random(time.time())
    pick = rng.sample(range(len(POOL)), N_Q)
    st["qs"] = []
    for i in pick:
        o = list(range(4))
        rng.shuffle(o)
        st["qs"].append({"i": i, "order": o})


def _fields(st):
    out = []
    for k, q in enumerate(st["qs"]):
        obj, text, opts, _c, _e = POOL[q["i"]]
        out.append(F_radio(f"q{k}", f"{k + 1}. {text}  (objective {obj})", [opts[j] for j in q["order"]]))
    return out


def view(st, F, d):
    return {"docs": [{"title": "How the checkpoint works", "kind": "text", "text":
                      "Twelve multiple-choice questions on CySA+ domain 4, Reporting and Communication. Pick the best answer to each.\n\nYou need 75% to pass. If you "
                      "don't make it, the debrief explains every question, and the next try draws a fresh set from the pool.\n\nDana won't give you the answers, "
                      "but she'll happily explain a concept."}],
            "report": {"fields": _fields(st), "values": st.get("answers") or {}, "submit": "Submit the checkpoint"}}


def act(st, op, body, F, d):
    if op == "answers":
        st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k.startswith("q")}
        return {"ok": True}
    raise ValueError("Unknown action.")


def grade(st, F):
    a = st.get("answers") or {}
    items = []
    for k, q in enumerate(st["qs"]):
        obj, text, opts, c, e = POOL[q["i"]]
        ok = a.get(f"q{k}") == opts[c]
        items.append((f"{k + 1}. {text}", 1 if ok else 0, 1, ("" if ok else f"Answer: {opts[c]}. ") + e))
    return items, {"cp4_passed": True}


def consequences(F):
    return ["Checkpoint 4 passed. The epilogue, Clear Water, is next."]


def story(F):
    return ["You passed Checkpoint 4 (Reporting and Communication)."]


def mentor(st, F):
    return "Certification checkpoint in progress (CySA+ domain 4). Explain concepts; never say which option is correct."
