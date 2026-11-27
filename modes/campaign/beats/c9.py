"""Act 3, beat 28 - Checkpoint 3: Incident Response and Management (CySA+ domain 3). Twelve exam-style questions drawn from this pool, set in
the campaign's world. 75% to pass and unlock Act 4; every try draws a fresh set. The campaign's own questions - Exam Prep's bank is never used here."""
import random
import time

from ..util import F_radio

META = {"id": "c9", "n": 28, "title": "Checkpoint 3: Incident Response", "desk": "form", "where": "Certification checkpoint", "clock": "Sat 24 Oct",
        "from": "Dana Okafor, CISO", "role": "Analyst - end of week review", "gate": 75,
        "brief": "An outside attacker, then one of Kestrel's own. Before hurricane season's last weeks, Dana wants incident response to be second nature: twelve "
                 "questions on incident response and management, the way the CySA+ exam asks them. 75% to move on - and you can try again as often as you need.",
        "objectives": ["Answer all twelve questions", "Score 75% or more to unlock Act 4"]}
N_Q = 12
POOL = [  # (objective, question, [options], correct index, explanation) - keep the right answer no longer than the others
    ("3.2", "In NIST SP 800-61, which phase does taking a forensic image of a compromised laptop belong to?",
     ["Containment, eradication and recovery", "Preparation, before any incident occurs", "Post-incident activity and lessons", "Detection only, never later phases"], 0,
     "Evidence gathering runs alongside containment; preparation is what you do before an incident."),
    ("3.2", "Why capture memory before pulling a suspected laptop's power?",
     ["Memory is lost at power-off, and it holds keys and processes", "Memory images are much smaller, so they finish faster",
      "A disk can't be imaged at all until memory is captured", "The disk is encrypted until the memory dump is taken"], 0,
     "Order of volatility: the most short-lived evidence first."),
    ("3.2", "What does a chain of custody record prove?",
     ["Who held the evidence, when, and that it wasn't altered", "That the evidence proves the suspect is guilty",
      "That the evidence was found by a certified examiner", "That the evidence was encrypted at every moment"], 0,
     "Custody plus matching hashes shows the evidence is what it was when collected."),
    ("3.2", "A working copy's SHA-256 differs from the hash taken at acquisition. What do you do?",
     ["Stop using it and make a new working copy from the original", "Carry on - small differences are normal in large files",
      "Re-hash with MD5, which is more forgiving of changes", "Delete the original, since the copy is now the evidence"], 0,
     "A changed hash means changed data. Go back to the verified original."),
    ("3.2", "An attacker has persistence on five hosts. Why remove it from all five in one planned window?",
     ["Removing it piecemeal warns them, and they move or dig in", "Change control only allows one change window per month",
      "Each host takes exactly the same time to clean, so it's tidier", "EDR can only isolate several hosts at the same time"], 0,
     "Coordinated eviction denies the attacker time to react."),
    ("3.2", "Why reset the krbtgt account twice, some hours apart, after a domain compromise?",
     ["It keeps its previous key, so one reset leaves forged tickets valid", "The first reset only takes effect after a domain controller reboot",
      "Microsoft requires two resets for any service account at all", "The second reset re-enables the accounts the first one locked out"], 0,
     "Two resets invalidate golden tickets made with either key."),
    ("3.2", "Which is an example of eradication rather than containment?",
     ["Removing the malware's scheduled tasks and rebuilding the hosts", "Isolating the infected hosts from the network with EDR",
      "Blocking the C2 domain at the proxy and the firewall", "Disabling the compromised account until it's investigated"], 0,
     "Containment stops the spread; eradication removes the attacker's presence."),
    ("3.2", "A legal hold is placed on an employee's mailbox. What does it do?",
     ["Keeps everything in it, even items the user deletes", "Stops the user from sending or receiving any more mail",
      "Moves the whole mailbox to Legal's own Microsoft account", "Encrypts the mailbox so only Legal can ever read it"], 0,
     "A hold preserves content without telling or blocking the user."),
    ("3.3", "What is the main purpose of a tabletop exercise?",
     ["To walk through the plan and find its gaps before a real incident", "To test whether the backup tapes can be read by the drives",
      "To measure how fast the SOC closes alerts in a typical week", "To replace the written incident response plan entirely"], 0,
     "Tabletops test decisions and roles in discussion, without touching systems."),
    ("3.3", "A lessons-learned meeting should happen:", ["Soon after the incident, while details are fresh", "Only if the incident caused a financial loss",
     "At the end of the year, with all the other incidents", "Before containment, so the lessons can be applied"], 0,
     "Hold it within days or a couple of weeks, with everyone involved."),
    ("3.3", "Which root cause is written the way an after-action report should write it?",
     ["Local accounts bypassed SSO and were never reviewed", "The night shift can't be trusted with customer data",
      "Travis Keller was a bad hire who should have been caught", "The SOC analysts weren't paying enough attention"], 0,
     "Root causes describe conditions that can be fixed, not people to blame."),
    ("3.3", "What should every recommendation in an incident report have?", ["An owner and a due date", "A CVSS score and a vector string",
     "A cost estimate in US dollars", "Sign-off from every single employee"], 0, "Owners and dates turn recommendations into actions."),
    ("3.3", "Who normally decides whether a breach must be reported to customers or regulators?",
     ["Legal counsel, using the security team's facts", "The SOC analyst who first spotted the incident",
      "The IT helpdesk, since it talks to customers most", "The attacker, by publishing the data or not"], 0,
     "Security provides the facts; Legal applies the law and the contracts."),
    ("3.3", "What does the business continuity plan cover that the incident response plan doesn't?",
     ["Keeping the business running during and after the disruption", "Collecting evidence and preserving its chain of custody",
      "Searching the SIEM for indicators of compromise", "Classifying alerts as true or false positives"], 0,
     "BCP keeps critical operations going; IR handles the incident itself."),
    ("3.1", "In the Cyber Kill Chain, a phishing e-mail with a malicious ISO attached is which stage?",
     ["Delivery", "Exploitation", "Reconnaissance", "Installation"], 0, "Weaponization builds it; delivery sends it."),
    ("3.1", "On the Diamond Model, what connects an adversary to a victim?",
     ["Capability and infrastructure", "Only the victim's IP address", "The time zone of the attack", "The ransom amount demanded"], 0,
     "The adversary uses capability over infrastructure against a victim."),
    ("3.1", "Which framework catalogues attacker tactics and techniques with IDs like T1566?",
     ["MITRE ATT&CK", "OWASP Top 10", "NIST CSF 2.0", "ISO 27001"], 0, "ATT&CK's techniques have T-numbers; T1566 is Phishing."),
    ("3.1", "Why is a 'recruited insider' especially hard to detect?",
     ["They use their own legitimate access, so nothing breaks", "They always work from outside the company network",
      "They encrypt every file before they take it anywhere", "They only ever act during normal office hours, unseen"], 0,
     "Legitimate access means you need behaviour baselines, not just break-in alerts."),
    ("3.2", "Dwell time measures:", ["How long the attacker was active before detection", "How long the incident took to close completely",
     "How long a forensic image takes to verify", "How long an alert waits before triage"], 0, "First malicious activity to detection."),
    ("3.2", "During an insider investigation, why keep the case to a small group?",
     ["To protect the evidence and a person who may be innocent", "Because HR rules forbid any security team involvement",
      "Because insiders always have accomplices on every team", "So the SOC doesn't have to log any of the case's work"], 0,
     "Need-to-know prevents tipping off and protects fairness."),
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
                      "Twelve multiple-choice questions on CySA+ domain 3, Incident Response and Management. Pick the best answer to each.\n\nYou need 75% to pass. If you "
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
    return items, {"cp3_passed": True}


def consequences(F):
    return ["Checkpoint 3 passed. Act 4: Storm Surge - ransomware in hurricane season - is next."]


def story(F):
    return ["You passed Checkpoint 3 (Incident Response and Management)."]


def mentor(st, F):
    return "Certification checkpoint in progress (CySA+ domain 3). Explain concepts; never say which option is correct."
