"""Epilogue, beat 40 - Final Certification (all four CySA+ domains). The campaign's own mock exam: 48 multiple-choice questions drawn from the
four checkpoint pools in the exam's domain weighting (33/30/20/17%), plus three performance-based labs set in the campaign's world. 75% to pass.
Every try draws a fresh set. Exam Prep's bank is never used - the campaign stays its own mode."""
import random
import time

from ..util import F_head, F_radio, F_select, F_checks
from . import a8, b9, c9, d9

META = {"id": "e3", "n": 40, "title": "Final Certification", "desk": "form", "where": "Certification", "clock": "Fri 20 Nov",
        "from": "Dana Okafor, CISO", "role": "Security Analyst II (pending)", "gate": 75,
        "brief": "Everything you've done since the dispatcher's phone started buzzing, in one sitting: 48 questions across all four CySA+ domains, weighted "
                 "like the real exam, and three labs. Pass, and the campaign is complete. As always, you can try again - every try draws a fresh exam.",
        "objectives": ["Do the three labs", "Answer all 48 questions", "Score 75% or more to complete the campaign"]}
POOLS = [(a8.POOL, 16, "1"), (b9.POOL, 14, "2"), (c9.POOL, 10, "3"), (d9.POOL, 8, "4")]
LAB1 = [("l1_a", "41 source IPs, one failed password each per account, then one success", "Password spraying"),
        ("l1_b", "Three RC4 (0x17) service tickets for different SPNs in six seconds, from one laptop", "Kerberoasting"),
        ("l1_c", "GET /api/shipments/51843 returns another customer's shipment to a test account", "IDOR / broken access control"),
        ("l1_d", "vssadmin delete shadows /all /quiet, then backup jobs deleted", "Inhibit system recovery"),
        ("l1_e", "An HTTP POST to the same rare domain every 60 seconds, give or take 3", "C2 beaconing")]
LAB1_OPTS = ["Password spraying", "Kerberoasting", "IDOR / broken access control", "Inhibit system recovery", "C2 beaconing", "SQL injection in the API",
             "Pass-the-hash with NTLM hashes"]
LAB2 = [("l2_a", "Block the C2 domains", "1st"), ("l2_b", "Disable the attacker's accounts and reset stolen credentials", "2nd"),
        ("l2_c", "Remove the scheduled tasks and rebuild the infected hosts", "3rd"), ("l2_d", "Reset krbtgt twice, hours apart", "4th"),
        ("l2_e", "Monitor closely for signs of return", "5th")]
POS = ["1st", "2nd", "3rd", "4th", "5th"]
LAB3 = [("bkp", "Backup server: authentication bypass, on CISA KEV, CVSS 9.8, internal"), ("portal", "Customer portal: IDOR, exploited, internet-facing"),
        ("roast", "Service accounts with RC4 and weak passwords, exploited here"), ("chrome", "Warehouse PC: Chrome out of date, CVSS 8.8, EPSS 0.02"),
        ("apache", "Intranet server: Apache CVE flagged from the version banner on RHEL (back-ported)"), ("telnet", "Label printer: Telnet on, isolated VLAN, risk accepted")]
LAB3_RIGHT = {"bkp", "portal", "roast"}


def init(st, F, d):
    rng = random.Random(time.time())
    st["qs"] = []
    for pool, n, dom in POOLS:
        for i in rng.sample(range(len(pool)), n):
            o = list(range(4))
            rng.shuffle(o)
            st["qs"].append({"d": dom, "i": i, "order": o})
    rng.shuffle(st["qs"])


def _pool(dom):
    return {p[2]: p[0] for p in POOLS}[dom]


def _fields(st):
    out = [F_head("Lab 1 - What is each log showing? (5 points)")] + [F_select(k, t, LAB1_OPTS) for k, t, _r in LAB1]
    out += [F_head("Lab 2 - Put the eviction in order (5 points)")] + [F_select(k, t, POS, keep_order=True) for k, t, _r in LAB2]
    out += [F_head("Lab 3 - Prioritize (6 points)"), F_checks("l3", "Which THREE findings get fixed first? (Select three)", LAB3)]
    out += [F_head("Multiple choice (48 points)")]
    for k, q in enumerate(st["qs"]):
        obj, text, opts, _c, _e = _pool(q["d"])[q["i"]]
        out.append(F_radio(f"q{k}", f"{k + 1}. {text}  (domain {q['d']}, objective {obj})", [opts[j] for j in q["order"]]))
    return out


def view(st, F, d):
    return {"docs": [{"title": "How the final certification works", "kind": "text", "text":
                      "Three labs, then 48 multiple-choice questions: 16 on security operations, 14 on vulnerability management, 10 on incident response and "
                      "8 on reporting and communication - the same balance as the CySA+ exam.\n\nYou need 75% to pass. If you don't, the debrief explains "
                      "every question, and the next try draws a fresh exam.\n\nThe questions are the campaign's own. Exam Prep's bank, and your progress "
                      "there, aren't touched."}],
            "report": {"fields": _fields(st), "values": st.get("answers") or {}, "submit": "Submit the exam"}}


def act(st, op, body, F, d):
    if op == "answers":
        keys = {f["id"] for f in _fields(st) if f.get("id")}
        st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k in keys}
        return {"ok": True}
    raise ValueError("Unknown action.")


def grade(st, F):
    a = st.get("answers") or {}
    items = []
    for k, t, r in LAB1:
        ok = a.get(k) == r
        items.append((f"Lab 1: {t}", 1 if ok else 0, 1, "" if ok else f"Answer: {r}."))
    for k, t, r in LAB2:
        ok = a.get(k) == r
        items.append((f"Lab 2: {t}", 1 if ok else 0, 1, "" if ok else f"Answer: {r}. Cut command-and-control, then access, then footholds - then watch."))
    ch = set(a.get("l3") or [])
    right = sum(1 for i, _t in LAB3 if (i in ch) == (i in LAB3_RIGHT))
    items.append(("Lab 3: prioritization", right, len(LAB3), "Known exploited, exposed and critical first: the backup server, the portal and the service accounts."))
    for k, q in enumerate(st["qs"]):
        obj, text, opts, c, e = _pool(q["d"])[q["i"]]
        ok = a.get(f"q{k}") == opts[c]
        items.append((f"{k + 1}. {text}", 1 if ok else 0, 1, ("" if ok else f"Answer: {opts[c]}. ") + e))
    return items, {"cp_final": True}


def consequences(F):
    return ["Final certification passed. The BRACKISH TIDE campaign is complete.",
            "Every beat can be replayed for practice, and Settings can restart any act - the story will remember whatever you choose next time."]


def story(F):
    return ["You passed the final certification. The campaign is complete."]


def mentor(st, F):
    return "Final certification in progress (all CySA+ domains). Explain concepts; never say which option is correct."
