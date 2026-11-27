"""Act 1, beat 10 - Checkpoint 1: Security Operations (CySA+ domain 1). Twelve exam-style questions drawn from this pool, set in the campaign's
world. 75% to pass and unlock Act 2; every try draws a fresh set. The campaign's own questions - Exam Prep's bank is never used here."""
import random
import time

from ..util import F_radio

META = {"id": "a8", "n": 10, "title": "Checkpoint 1: Security Operations", "desk": "form", "where": "Certification checkpoint", "clock": "Fri 9 Oct",
        "from": "Nadia Brennan, Security Operations Manager", "role": "Analyst - end of week review", "gate": 75,
        "brief": "A week ago you'd never heard of BRACKISH TIDE. Before Nadia puts you on the next phase, she wants to know the fundamentals stuck: twelve "
                 "questions on security operations, the way the CySA+ exam asks them. You need 75% to move on - and you can try again as often as you need.",
        "objectives": ["Answer all twelve questions", "Score 75% or more to unlock Act 2"]}
N_Q = 12
POOL = [  # (objective, question, [options], correct index, explanation)
    ("1.2", "A user reports dozens of MFA push prompts they didn't start, and then approves one. What is the attacker most likely to have already?",
     ["The user's password", "The user's laptop", "A session cookie", "Domain admin rights"], 0,
     "Push prompts only start after the first factor - the password - is accepted. MFA fatigue is what attackers do once they have the password."),
    ("1.2", "A workstation makes an HTTP POST to the same rare domain every 60 seconds, give or take 3. What is this most likely to be?",
     ["Command-and-control beaconing", "Software update checks", "A DNS amplification attack", "Normal web browsing"], 0,
     "Regular check-ins with small jitter to a rare destination are the classic signature of a C2 beacon."),
    ("1.2", "Which of these is the strongest indicator that a user's credentials were stolen through a phishing page?",
     ["A proxy log POST from their machine to the phishing login page", "The phishing e-mail sitting unread in their Outlook inbox", "The phishing e-mail moved to their Deleted Items folder",
      "A proxy log GET from their machine to the phishing page"], 0, "A POST means a form was submitted - receiving or even viewing the page doesn't give the password away."),
    ("1.2", "An inbox rule moves messages containing 'invoice' and 'payment' to RSS Subscriptions and forwards them outside the company. What is this setting up?",
     ["Business e-mail compromise / invoice fraud", "A user filing their own payment mail", "Data loss prevention set up by IT", "A mail-flow loop between two servers"], 0,
     "Hiding payment mail from the owner and copying it to the attacker lets them hijack real invoices."),
    ("1.3", "Which Wireshark display filter shows only HTTP requests sent to 203.0.113.88?",
     ["http.request && ip.dst == 203.0.113.88", "ip.addr == 203.0.113.88 && tcp.port == 80", "tcp.dstport == 80 && http.response", "http contains \"203.0.113.88\""], 0,
     "ip.addr matches both directions and every packet; you need requests only, to that destination."),
    ("1.3", "An analyst sees 'aG9zdD1LU1QtRklOLTAyMg==' in a C2 request body. What should they do first to read it?",
     ["Base64-decode it", "Run it through a hash cracker", "Decrypt it with AES", "Submit it to a sandbox"], 0,
     "The character set and the trailing '==' padding are Base64 - an encoding, not encryption."),
    ("1.3", "Which SPL search counts how many different source IPs had failed VPN logins?",
     ["index=vpn result=failure | stats dc(src_ip)", "index=vpn result=failure | stats count", "index=vpn | top src_ip", "index=vpn result=failure | dedup user"], 0,
     "dc() is distinct count. count counts events, not unique values."),
    ("1.3", "EDR shows explorer.exe mounting an ISO, then cmd.exe running rundll32.exe with a DLL from the mounted drive. What is the most likely technique?",
     ["A loader delivered in a disk image to avoid Mark-of-the-Web", "A legitimate software installer run from a mounted disk", "A browser drive-by exploit through a malicious ad", "USB-borne malware copied from a removable drive"], 0,
     "Files inside an ISO don't inherit Mark-of-the-Web, so SmartScreen and Office warnings don't fire. rundll32 then runs the payload."),
    ("1.4", "A bulletin is marked TLP:AMBER. Who may you share it with?",
     ["Your own organisation and its clients, need-to-know only", "Anyone at all, including posting it publicly", "Only the named recipients who were in the meeting", "Anyone in your industry or ISAC, but not publicly"], 0,
     "AMBER is need-to-know within your organisation and its clients. GREEN is community-wide; CLEAR is public; RED is named recipients only."),
    ("1.4", "According to the Pyramid of Pain, blocking which of these causes the attacker the most trouble?",
     ["Their tactics, techniques and procedures", "The IP addresses their servers use", "The domain names they register", "The hashes of their malware files"], 0,
     "Hashes, IPs and domains are cheap to change. Changing how you operate is expensive."),
    ("1.4", "On the Diamond Model, 'cdn-sync.example and 203.0.113.88' belong in which vertex?", ["Infrastructure", "Capability", "Adversary", "Victim"], 0,
     "Domains and IPs the attacker uses to deliver and control their capability are infrastructure."),
    ("1.4", "What is the standard way to share structured indicators with an ISAC automatically?", ["STIX over TAXII", "PDF over e-mail", "CSV over FTP", "SIEM screenshots"], 0,
     "STIX is the data format; TAXII is the transport protocol for exchanging it."),
    ("1.4", "Threat hunting differs from alert triage because the hunter:", ["Starts from a hypothesis and looks for activity no alert has caught",
     "Works through the high-severity alerts first, then the rest", "Relies only on threat intelligence feeds for every lead",
     "Waits for users to report problems, then investigates them"], 0,
     "Hunting is proactive: assume a compromise you haven't detected and go looking for its traces."),
    ("1.1", "Why do SOC logs usually record times in UTC?", ["So events from different time zones line up correctly", "Because UTC clocks are more accurate than local time",
     "To make the logs harder for an attacker to read", "Because SIEMs can't store a time zone with an event"], 0, "A single time standard lets you correlate events across sites and systems."),
    ("1.1", "A VPN profile accepts a password alone while every other profile requires MFA. Which principle does fixing this support?",
     ["Zero trust - verify every access explicitly", "Separation of duties between two admins", "Data minimisation for VPN users", "Security through obscurity of the profile"], 0,
     "Zero trust means no access is trusted by default - every login is strongly verified, including legacy ones."),
    ("1.1", "Which log source would best show that an attacker created an inbox rule in Microsoft 365?", ["The unified audit log (Exchange)", "The firewall log",
     "The DHCP log", "The Windows Security event log on the user's laptop"], 0, "Mailbox configuration changes happen in the cloud service and are recorded in its audit log."),
    ("1.5", "Which metric measures how long it takes, on average, to notice an incident?", ["MTTD - mean time to detect", "MTTR - mean time to respond",
     "RTO - recovery time objective", "MTBF - mean time between failures"], 0, "MTTD is detection; MTTR is response or recovery."),
    ("1.5", "A SOC wants every phishing report to be enriched, checked against intel and, if malicious, purged from all mailboxes automatically. What should it use?",
     ["A SOAR playbook", "A bigger SIEM", "More analysts", "A stricter acceptable use policy"], 0,
     "Security orchestration, automation and response runs repeatable playbooks across tools."),
    ("1.5", "Why write a script to extract indicators instead of copying them by hand?", ["It's faster and repeatable, and it never mistypes one",
     "The ISAC only accepts indicators produced by a script", "Copying indicators by hand breaks the TLP rules",
     "A script hides the indicators from the attacker's view"], 0,
     "Automation turns an hour of error-prone work into seconds - and gives the same result every time."),
    ("1.6", "An analyst wants to paste a suspicious e-mail, including customer names, into a public AI chatbot for analysis. What's the main risk?",
     ["Sensitive data leaving the organisation's control", "The chatbot infecting the laptop with malware", "The e-mail being deleted from the mailbox", "None - public chatbots don't keep what you paste"], 0,
     "Public AI services may store or learn from what you paste. Use an approved, private tool, or remove sensitive data first."),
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
                      "Twelve multiple-choice questions on CySA+ domain 1, Security Operations. Pick the best answer to each.\n\nYou need 75% to pass. If you "
                      "don't make it, the debrief explains every question, and the next try draws a fresh set from the pool.\n\nNadia won't give you the answers, "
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
    return items, {"cp1_passed": True}


def consequences(F):
    return ["Checkpoint 1 passed. Act 2: Undertow - BRACKISH TIDE's persistence and spread - is next."]


def story(F):
    return ["You passed Checkpoint 1 (Security Operations)."]


def mentor(st, F):
    return "Certification checkpoint in progress (CySA+ domain 1). Explain concepts; never say which option is correct."
