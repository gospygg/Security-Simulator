"""Act 2, beat 19 - Checkpoint 2: Vulnerability Management (CySA+ domain 2). Twelve exam-style questions drawn from this pool, set in the
campaign's world. 75% to pass and unlock Act 3; every try draws a fresh set. The campaign's own questions - Exam Prep's bank is never used here."""
import random
import time

from ..util import F_radio

META = {"id": "b9", "n": 19, "title": "Checkpoint 2: Vulnerability Management", "desk": "form", "where": "Certification checkpoint", "clock": "Sat 17 Oct",
        "from": "Dana Okafor, CISO", "role": "Analyst - end of week review", "gate": 75,
        "brief": "Two weeks in, and you've hunted, swept, patched, prioritised and evicted. Dana wants the vulnerability side to be second nature before "
                 "Kestrel's new programme starts on Monday: twelve questions on vulnerability management, the way the CySA+ exam asks them. 75% to move on - "
                 "and you can try again as often as you need.",
        "objectives": ["Answer all twelve questions", "Score 75% or more to unlock Act 3"]}
N_Q = 12
POOL = [  # (objective, question, [options], correct index, explanation)
    ("2.1", "Kestrel's scanner logs in to each Windows server with a service account before checking it. What kind of scan is this?",
     ["A credentialed scan", "A non-credentialed scan", "A passive scan", "A penetration test"], 0,
     "Credentialed scans log in and read installed software and settings directly, so they find more and raise fewer false positives."),
    ("2.1", "Which approach finds vulnerable devices without sending any traffic to them - useful on the warehouse's fragile label printers?",
     ["Passive scanning - watching the traffic", "An aggressive full-port active scan", "A credentialed scan with an agent", "A web application scan of the printers"], 0,
     "Passive scanning only listens. It can't break fragile devices, but it sees less."),
    ("2.1", "The scanner sits on the internet and scans Kestrel's public IP addresses. What does this view show best?",
     ["What an outside attacker can reach", "Every missing patch on every laptop", "Misconfigured group policies", "Weak service-account passwords"], 0,
     "An external scan shows the attack surface from outside; internal scans show what an attacker who's already in could use."),
    ("2.1", "Why would the security team install agents on the drivers' laptops instead of scanning them over the network?",
     ["They're often off the network, so a network scan misses them", "Agents always cost less than network scanning licences", "Network scans can't detect Windows 11 laptops at all", "Agents never need updating once they're installed"], 0,
     "Agents report in from wherever the device is - ideal for roaming laptops."),
    ("2.2", "A finding has a CVSS base score of 9.8 and an EPSS score of 0.02. What does the EPSS score tell you?",
     ["About a 2% chance of exploitation in the next 30 days", "It's only 2% as severe as the CVSS base score says", "Only 2% of systems worldwide run the vulnerable code", "The vendor's patch only fixes 2% of the problem"], 0,
     "EPSS estimates the probability of exploitation in the wild. CVSS measures severity, not likelihood."),
    ("2.2", "In the vector CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H, what does AV:N mean?",
     ["It can be exploited over the network", "It needs no authentication", "It has no impact on availability", "It needs physical access"], 0,
     "AV is Attack Vector: N = network, A = adjacent, L = local, P = physical. PR:N is the one meaning no privileges are needed."),
    ("2.2", "A scanner reports Apache 2.4.37 is vulnerable, but the server runs Red Hat's package with the fix back-ported. What is this finding?",
     ["A false positive", "A false negative", "A true positive", "A zero-day"], 0,
     "The scanner judged by the version number; the fix is there. Verify with the package changelog and document it."),
    ("2.2", "Last month's scan missed a vulnerable VPN appliance because the scanner had no plugin for it. What is this called?",
     ["A false negative", "A false positive", "A true negative", "Scope creep"], 0,
     "A real vulnerability the scan didn't report is a false negative - the more dangerous kind of mistake."),
    ("2.2", "Which list tells you a vulnerability is being exploited in real attacks right now?",
     ["CISA's Known Exploited Vulnerabilities list", "The CVSS base score and its attack vector", "The vendor's release notes and advisory", "MITRE's Common Weakness Enumeration list"], 0,
     "KEV lists vulnerabilities with evidence of active exploitation - a strong reason to move them to the top."),
    ("2.2", "Which CVSS metric group lets Kestrel lower a score because the vulnerable feature is turned off on its device?",
     ["Environmental", "Base", "Threat (temporal)", "Exploitability"], 0,
     "Environmental metrics adjust the score for the organisation's own systems, controls and requirements."),
    ("2.3", "The customer portal let any logged-in customer read any shipment by changing the number in the URL. What kind of flaw is this?",
     ["Insecure direct object reference (IDOR)", "SQL injection in the URL parameter", "Reflected cross-site scripting", "Server-side request forgery (SSRF)"], 0,
     "The server checked who you were but not whether the object was yours - OWASP's top risk, broken access control."),
    ("2.3", "A search box returns every customer when given ' OR '1'='1. What control fixes this properly?",
     ["Parameterised queries", "A longer password policy", "Encrypting the database", "Hiding the search box"], 0,
     "Parameterised (prepared) statements keep input as data, never as SQL code."),
    ("2.3", "A comment field on the portal runs JavaScript in other customers' browsers when they view it. Which control helps most?",
     ["Output encoding for the context, plus a CSP", "Rate limiting the comment form per customer", "Disabling HTTPS so the WAF can inspect traffic", "Shorter session timeouts for every customer"], 0,
     "Stored XSS is stopped by output encoding; CSP limits what injected script can do."),
    ("2.3", "Service accounts with weak passwords were Kerberoasted. Which fix removes the problem for good on servers that support it?",
     ["Group managed service accounts (gMSA)", "Changing their passwords to 'Kestrel2026!' now", "Removing their SPNs, then re-adding them later",
      "Turning off Kerberos and using NTLM only"], 0, "gMSAs have long random passwords the domain rotates for you - nothing to crack."),
    ("2.4", "The label printer's firmware can't be patched and the warehouse can't do without it. What is the right way to handle the risk?",
     ["A risk exception with controls, an owner and an expiry", "Ignore it until the warehouse replaces the printer", "Remove it from the scanner's scope so it stops alerting",
      "Mark it as remediated in the tracking system"], 0, "When you can't fix it, reduce the risk, record who accepted it, and review it."),
    ("2.4", "Buying cyber insurance for ransomware losses is an example of which risk response?", ["Transfer", "Accept", "Avoid", "Mitigate"], 0,
     "Insurance moves (some of) the financial impact to another party."),
    ("2.4", "Kestrel decides to shut down the old FTP server instead of securing it. Which risk response is this?", ["Avoid", "Transfer", "Accept", "Mitigate"], 0,
     "Removing the activity that creates the risk avoids it."),
    ("2.4", "Patching BKP01 needs a reboot during the nightly backup window. What process makes sure the patch doesn't surprise anyone?",
     ["Change management - approval, a window, a rollback plan", "Patch it whenever the analyst has time, then tell IT", "Incident response, since it's a critical vulnerability",
      "Asset inventory, so the server is recorded first"], 0, "Change management balances fixing quickly with not breaking the business."),
    ("2.5", "Which metric best shows leadership whether vulnerability management is working?", ["Mean time to fix critical findings, against the SLA",
     "The number of scans run every month", "The total number of open findings this month", "The highest CVSS score found this month"], 0, "Speed against the target, and the trend, show whether risk is going down."),
    ("2.5", "Two findings both score CVSS 9.8. One is on the internet-facing portal and on KEV; the other is on an isolated test VM. How should they be ranked?",
     ["The portal - exposure and exploitation matter, not just score", "Equally - they have the same CVSS, so the same priority", "The test VM first - it's quicker and easier to patch",
      "Whichever finding the scanner reported first"], 0, "Risk-based prioritisation combines severity with exploitability, exposure and asset criticality."),
    ("2.5", "Why do mature programmes set remediation SLAs by severity, like 48 hours for KEV and 15 days for critical?",
     ["So deadlines are clear and progress can be measured", "Because the CVSS specification requires them", "So low findings never need patching at all", "So the scanner can run less often"], 0,
     "SLAs make expectations clear and give you something to measure and report."),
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
                      "Twelve multiple-choice questions on CySA+ domain 2, Vulnerability Management. Pick the best answer to each.\n\nYou need 75% to pass. If you "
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
    return items, {"cp2_passed": True}


def consequences(F):
    return ["Checkpoint 2 passed. Act 3: Riptide - someone inside Kestrel is selling manifests - is next."]


def story(F):
    return ["You passed Checkpoint 2 (Vulnerability Management)."]


def mentor(st, F):
    return "Certification checkpoint in progress (CySA+ domain 2). Explain concepts; never say which option is correct."
