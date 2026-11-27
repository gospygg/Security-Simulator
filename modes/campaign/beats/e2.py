"""Epilogue, beat 39 - Clear Water (governance, tabletop). The board's last session on BRACKISH TIDE: next year's priorities, testing,
third parties, the insurance renewal - and an offer. The story's ending is told from everything the player did (ending())."""
from ..util import F_area, g_keywords
from . import tt

META = {"id": "e2", "n": 39, "title": "Clear Water", "desk": "tabletop", "where": "The board", "clock": "Thu 19 Nov · 10:00 CST",
        "from": "Dana Okafor, CISO", "role": "Security analyst, invited to the board",
        "brief": "The board has asked for you by name. Dana says it's a good sign. The directors want to talk about next year - and about what kind of company "
                 "Kestrel should be the next time someone like BRACKISH TIDE comes knocking.",
        "objectives": ["Help the board set next year's priorities", "Answer honestly about the insurance renewal", "Decide how Kestrel keeps testing itself",
                       "Close the story"]}
GOOD = [("a1_isolated", "the first infected laptop was isolated within the hour"), ("!a2_vished", "the vishing caller was turned away"),
        ("!a3_exfil", "no data left the first laptop"), ("!b8_left", "the October eviction left nothing behind"),
        ("!c2_tipped", "the insider was found without tipping him off"), ("c8_prep", "the backups were hardened before anyone needed them"),
        ("d1_contractor_ok", "the storm contractor's account had MFA and limited rights"), ("d2_backups_safe", "the immutable backup survived the ransomware"),
        ("d6_clean", "every restored system was checked before it was reconnected"), ("d8_blameless", "the lessons-learned review stayed blameless")]


def _has(F, k):
    return not F.get(k[1:]) if k.startswith("!") else bool(F.get(k))


def ending(F):
    got = [t for k, t in GOOD if _has(F, k)]
    n = len(got)
    tier = "clear" if n >= 8 else "calm" if n >= 5 else "choppy"
    return tier, got, [t for k, t in GOOD if not _has(F, k)]


def injects(F):
    return [
        {"id": "priority", "at": "10:05", "who": "Marion Hale, Board Chair",
         "text": "We can fund three big things next year. What are they?",
         "opts": [("MFA everywhere, immutable backups, and an identity review of every account", 2, "Approved unanimously. Each gets an owner and a date."),
                  ("A new SIEM, a new firewall and a new EDR, all from one vendor", 0, "Expensive, and it replaces tools that worked; the gaps were elsewhere."),
                  ("An awareness campaign, a new logo for IT, and a security newsletter", 1, "Cheap and friendly, but it leaves the real gaps open.")],
         "why": "Fund what closes the gaps the incidents went through."},
        {"id": "insurance", "at": "10:25", "who": "Tom Weller, CFO",
         "text": "The renewal form asks about incidents in the last twelve months. If we say 'none', the premium stays the same...",
         "opts": [("Disclose them all, with what we've fixed - it's required", 2, "The premium rises less than feared: the fixes count in Kestrel's favour."),
                  ("Say 'none' - the claim's been paid, so the insurer already knows enough", 0, "Misstating a renewal can void the whole policy when it's needed most."),
                  ("Mention only the ransomware, and leave the insider and the phishing out", 0, "A partial answer is still a misstatement on the renewal form.")],
         "why": "Insurance applications must be truthful."},
        {"id": "testing", "at": "10:45", "who": "Dana Okafor, CISO",
         "text": "How do we make sure we're ready next time, not just this time?",
         "opts": [("Quarterly tabletops and restore tests, and a yearly pen test", 2, "On the calendar for 2027, with the board as an audience."),
                  ("One penetration test now, then trust its result for a few years", 1, "A snapshot; the company changes faster than that."),
                  ("Nothing new - we've just lived through the real thing, so we're tested", 0, "Lessons fade. Next year's staff weren't here.")],
         "why": "Readiness is practised, on a schedule."},
        {"id": "vendors", "at": "11:00", "who": "Marion Hale, Board Chair",
         "text": "Two of this year's problems came through outsiders - a contractor, a customer portal account. What about third parties?",
         "opts": [("Security terms in contracts, MFA, end dates, a yearly review", 2, "Bayline IT signs first; their accounts now expire on their own."),
                  ("Stop using any contractors or third parties at all, starting today", 0, "Kestrel can't run without its carriers and contractors."),
                  ("Ask each vendor to fill in a questionnaire once, then file it away safely", 1, "A start, but a questionnaire in a drawer doesn't change any access.")],
         "why": "Third-party risk is managed through contracts, access and review."},
        {"id": "offer", "at": "11:20", "who": "Dana Okafor, CISO",
         "text": "One more thing. The board has approved a new role: Security Analyst II, leading the SOC's threat hunting. I'd like it to be you. Your first move?",
         "opts": [("Turn this year's attacks into hunts and detections, and teach them", 2, "By January the SOC has fourteen new detections, all from this year's attacks."),
                  ("Ask for a bigger budget before agreeing to take on the new role at all", 1, "Dana smiles. 'Fair. We'll talk numbers.' The detections can wait a month."),
                  ("Turn it down - after this year, it's time for something quieter", 0, "Dana understands. The SOC loses the person who knows the most about BRACKISH TIDE.")],
         "why": "The best defence is the last attack turned into the next detection."},
    ]


INTRO = "Thursday 19 November, 10:00. The boardroom. The water in Galveston has gone down. The directors have read both versions of the report."
REPORT = [F_area("summary", "Your closing note to the board", "What Kestrel learned, in a few sentences.", 4)]


def view(st, F, d):
    return {"tt": tt.view(st, injects(F), INTRO), "report": {"fields": REPORT, "values": st.get("answers") or {}, "submit": "Close the session"}}


def act(st, op, body, F, d):
    if op == "choose":
        tt.choose(st, body, injects(F))
        return None
    if op == "answers":
        st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k == "summary"}
        return {"ok": True}
    raise ValueError("Unknown action.")


def ready(st, F):
    if len(st.get("chosen", {})) < len(injects(F)):
        return "There are still decisions to make."


def grade(st, F):
    inj = injects(F)
    items = tt.grade(st, inj)
    items.append(g_keywords("Closing note", (st.get("answers") or {}).get("summary"), [["mfa"], ["backup"], ["test", "exercise"], ["insider", "third part", "contractor"]], 10, ""))
    ch = st.get("chosen", {})
    offer = next(i for i in inj if i["id"] == "offer")
    return items, {"e2_hired": "offer" in ch and offer["opts"][ch["offer"]][1] >= 1}


def consequences(F):
    tier, got, missed = ending(F)
    head = {"clear": "CLEAR WATER. BRACKISH TIDE hit Kestrel again and again - and every time, Kestrel was a little harder to hurt.",
            "calm": "CALM, MOSTLY. Kestrel came through - bruised in places, but standing, and wiser.",
            "choppy": "CHOPPY WATER. Kestrel survived, but it paid for every gap the attackers found."}[tier]
    out = [head]
    if got:
        out.append("What made the difference: " + "; ".join(got) + ".")
    if missed:
        out.append("What it cost: " + "; ".join(missed[:4]) + ("." if len(missed) <= 4 else "; and more."))
    out.append("One test left: the final certification.")
    return out


def story(F):
    return ["The board set next year's course. " + {"clear": "Clear water.", "calm": "Calm, mostly.", "choppy": "Choppy water."}[ending(F)[0]]]
