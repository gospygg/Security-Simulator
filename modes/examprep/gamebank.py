"""The game's own multiple-choice questions, pulled live from the other modes and tagged to CS0-004 objectives.
Pool name "game" - kept separate from the private CertMaster bank."""
import importlib
import random
import re

# (mode, text prefix) -> (objective, replacement text or None). Missing = not used (off-topic for CySA+ or needs mission context).
TAGS = {
    ("vuln", "What's the FIRST step of the vulnerability"): ("2.4", None),
    ("vuln", "Asset criticality is mainly about"): ("2.3", None),
    ("vuln", "CVE-2018-13379 is"): ("2.2", None),
    ("vuln", "In that vector, what does PR:N mean"): ("2.3", "In a CVSS vector, what does PR:N mean?"),
    ("vuln", "The finding's 'evidence' section"): ("2.2", "A vulnerability scanner finding's 'evidence' section is there so you can…"),
    ("vuln", "Two findings: CVSS 9.8"): ("2.3", None),
    ("vuln", "CVSS base score 7.5 is rated"): ("2.3", None),
    ("vuln", "A credentialed scan reports nothing"): ("2.1", None),
    ("vuln", "Scope: Changed (S:C) means"): ("2.3", "In CVSS, Scope: Changed (S:C) means…"),
    ("vuln", "CISA's KEV catalog lists"): ("2.3", None),
    ("vuln", "EPSS gives"): ("2.3", None),
    ("vuln", "Which is the BEST single signal"): ("2.3", None),
    ("vuln", "While you're on the DCs"): ("2.3", "What's the hardening step for PrintNightmare-style risk on a domain controller?"),
    ("vuln", "After patching, the network scan still"): ("2.2", None),
    ("vuln", "A P3 finding on a production server"): ("2.4", None),
    ("vuln", "Every change request should include"): ("2.4", None),
    ("vuln", "A patch breaks the application"): ("2.4", None),
    ("vuln", "A vendor contract says the system"): ("4.1", None),
    ("vuln", "Patching the billing server means"): ("4.1", None),
    ("vuln", "A managed service provider will only"): ("4.1", None),
    ("vuln", "After patching an actively exploited"): ("2.3", None),
    ("vuln", "MTTR means"): ("4.1", None),
    ("vuln", "An exception reaches its expiry"): ("4.1", None),
    ("vuln", "Who should sign a risk exception"): ("4.1", None),
    ("vuln", "A scanner reports 1,200 findings"): ("2.3", None),
    ("vuln", "Best evidence a vulnerability is fixed"): ("2.2", None),
    ("vuln", "You can't patch a system. The right"): ("2.3", None),
    ("vuln", "Scanning OT/ICS devices"): ("2.1", None),
    ("appsec", "In the request line"): ("2.2", None),
    ("appsec", "What does the HttpOnly flag"): ("2.3", None),
    ("appsec", "Why is a detailed SQL error"): ("2.2", None),
    ("appsec", "A user's name is placed inside"): ("2.3", None),
    ("appsec", "Why is trusting X-Forwarded-For"): ("2.3", None),
    ("script", "Your Python loop printed every line"): ("1.3", None),
    ("script", "Why search for \" ERROR \""): ("1.3", None),
    ("script", "A line reads 'Invalid user oracle"): ("1.3", None),
    ("script", "In the regex"): ("1.3", None),
    ("script", "Bash: why must 'sort'"): ("1.3", None),
    ("script", "PowerShell: @(Get-Content"): ("1.3", None),
    ("script", "Is Base64 encryption"): ("1.3", None),
    ("script", "What is %27 in a URL"): ("1.2", None),
    ("helpdesk", "What is the FIRST thing to do before resetting"): ("1.2", None),
    ("helpdesk", "Which is NEVER acceptable"): ("1.2", "On a password-reset call, which is NEVER acceptable?"),
    ("helpdesk", "A user entered their password on a phishing page"): ("3.3", None),
    ("helpdesk", "Ransomware on a PC. Which action is WRONG"): ("3.3", None),
    ("helpdesk", "The 'CFO' calls from an airport"): ("1.2", None),
}
IR_TAGS = {"o1": "3.2", "o5": "3.2", "o7": "3.2", "b2": "1.2", "b5": "3.3", "b8": "2.3", "r5": "1.2", "r8": "3.2", "r14": "4.2", "r15": "4.2", "i2": "3.3",
           "i4": "2.4", "i7": "2.4", "w2": "3.1", "w4": "4.2", "w5": "2.3", "w8": "4.2", "c2": "1.3", "c4": "1.1", "c5": "2.3"}
IR_TEXT = {"i7": "An employee uploaded the customer list to personal cloud storage after resigning; DLP only alerted. Which change would have stopped it BEFORE the data left?",
           "c5": "A cloud access key leaked because it was committed to a public code repository. Which change best prevents a repeat?",
           "b8": "Root cause of a mailbox takeover: the attacker phished a password and logged in through an old mail protocol (IMAP) that skipped MFA. Best fix?",
           "r5": "Investigators find the ransomware crew uploaded 40 GB of files before encrypting anything. Encryption plus stolen data means…"}
TH_TAGS = {"tlp_amber": "1.4", "tlp_red": "1.4", "tlp_clear": "1.4", "strategic": "1.4", "tactical": "1.4", "isac": "1.4", "osint": "1.4", "stix": "1.4", "taxii": "1.4",
           "diamond": "3.1", "pyramid_bottom": "1.4", "pyramid_top": "1.4", "ioa": "1.4", "apt": "1.4", "hacktivist": "1.4", "insider": "1.4", "hunt": "1.4",
           "fn": "1.2", "fp": "1.2", "sigma": "1.3", "yara": "1.3", "lifecycle": "1.4", "confidence": "1.4", "attack": "3.1", "killchain_c2": "3.1"}


def _fill(t, vars_):
    return re.sub(r"\{(\w+)\}", lambda m: (vars_.get(m.group(1)) or [m.group(0)])[0], t)


def build():
    out = []

    def add(sid, obj, q, opts, correct, explain, src):
        if not obj or len(opts) < 2:
            return
        out.append({"sid": sid, "pool": "game", "obj": obj, "dom": int(obj[0]), "q": q, "opts": list(opts), "correct": [opts.index(c) for c in correct],
                    "multi": len(correct) > 1, "explain": explain or "", "related": [src], "src": [src], "missed": False})

    names = {"vuln": "Vuln Management", "appsec": "AppSec", "script": "Script Lab", "helpdesk": "Help Desk"}
    for mode in names:
        st = importlib.import_module(f"modes.{mode}.story")
        for mi in st.MISSIONS:
            for n, o in enumerate(o for o in mi.get("objectives", []) if o.get("type") == "quiz" and o.get("options")):
                tag = next((v for (m, pre), v in TAGS.items() if m == mode and o["text"].startswith(pre)), None)
                if not tag:
                    continue
                opts = o["options"]
                if isinstance(opts[0], (list, tuple)):
                    d = dict(opts)
                    texts = [d[k] for k, _ in opts]
                    corr = [d[a] for a in (o["answer"] if isinstance(o["answer"], list) else [o["answer"]])]
                else:
                    texts = list(opts)
                    corr = o["answer"] if isinstance(o["answer"], list) else [o["answer"]]
                add(f"g_{mode}_{mi['id']}_{n}", tag[0], tag[1] or o["text"], texts, corr, o.get("explain", ""), f"{names[mode]} - mission {mi['id']}")
    from modes.ir import scen as IRS
    for k, sc in IRS.SCENARIOS.items():
        for day in sc["days"]:
            for i in day["injects"]:
                if i["type"] == "ask" and i["id"] in IR_TAGS:
                    v = sc["vars"]
                    txt = IR_TEXT.get(i["id"]) or _fill(i["text"], v)
                    if txt.startswith(("Marcus", "Mike", "Dana", "Priya")):
                        txt = re.sub(r"^(\w+( \w+)?|[A-Z][a-z]+ [A-Z][a-z]+ \([^)]*\)): '", "", txt)
                        txt = re.sub(r"'(\s)", r"\1", txt, count=1)
                    add(f"g_ir_{i['id']}", IR_TAGS[i["id"]], txt.strip("'"), [_fill(c, v) for c in i["choices"]], [_fill(i["answer"], v)], _fill(i["explain"], v),
                        f"Incident Response - {sc['title']}")
    from modes.soc.th import content as THC, attack as AT
    for cid, (q, right, wrong, why) in THC.CONCEPTS.items():
        add(f"g_th_{cid}", TH_TAGS.get(cid), q, [right] + list(wrong), [right], why, "SOC - Threat Intel & Hunting")
    rng = random.Random(4004)
    for n, (obs, tid) in enumerate(AT.OBS):
        t = AT.BY_ID[tid]
        others = rng.sample([x for x in AT.T if x[0].split(".")[0] != tid.split(".")[0]], 3)
        add(f"g_attack_{n}", "3.1", f"Which MITRE ATT&CK technique matches this observation?\n\n{obs}", [f"{tid} {t[1]}"] + [f"{x[0]} {x[1]}" for x in others],
            [f"{tid} {t[1]}"], f"{tid} {t[1]} ({t[2]}): {t[3]}.", "SOC - ATT&CK")
    from modes.ir import learn as IRL
    for n, (item, phase) in enumerate(IRL.PHASE_ITEMS):
        add(f"g_phase_{n}", "3.2", f"In the incident response lifecycle, which phase does this belong to?\n\n{item}", list(IRL.PHASES), [phase],
            "Preparation → Detection & Analysis → Containment → Eradication & Recovery → Post-Incident Activity.", "Incident Response - drills")
    term_obj = {"RTO": "3.2", "RPO": "3.2", "MTD": "3.2", "MTTD": "4.2", "MTTR": "4.2", "Dwell time": "4.2", "Legal hold": "3.3", "Chain of custody": "3.3"}
    for n, (desc, term) in enumerate(IRL.TERMS):
        add(f"g_term_{n}", term_obj[term], f"Which term matches this definition?\n\n{desc}", list(IRL.TERM_CHOICES), [term], "", "Incident Response - drills")
    return out


def selfcheck():
    qs = build()
    bad = [q["sid"] for q in qs if re.search(r"\{\w+\}", q["q"] + " ".join(q["opts"])) or not q["correct"]]
    return qs, bad
