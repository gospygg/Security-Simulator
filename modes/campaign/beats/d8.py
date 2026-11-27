"""Act 4, beat 36 - Calm After (lessons learned, tabletop). The post-incident review with the people who lived through it: blame, the
insurer's claim, a customer's audit, the regulator, and where the money goes. Branch injects: the backups survived (d2_backups_safe) or
didn't; the attackers came in through something left from October (entry route). Sets d8_blameless, d8_invest."""
from .. import world as W
from ..util import F_area, g_keywords
from . import tt

META = {"id": "d8", "n": 36, "title": "Calm After", "desk": "tabletop", "where": "Lessons learned", "clock": "Mon 9 Nov · 10:00 CST",
        "from": "Dana Okafor, CISO", "role": "Incident response lead",
        "brief": "The water's gone down and RouteMaster is running. Dana has booked the lessons-learned meeting while it's fresh: IT, the SOC, Legal, Finance, "
                 "Dispatch and the contractor firm. Some of them are angry. Messages will keep arriving during the meeting.",
        "objectives": ["Keep the review about causes, not culprits", "Handle the insurer and the customer audit", "Decide where the money goes",
                       "Write the lessons-learned summary"]}


def injects(F):
    kind = W.entry(F)[0]
    out = [
        {"id": "blame", "at": "10:05", "who": "Tom Weller, CFO",
         "text": "Whoever set up that VPN access should be fired. Who was it?" if kind != "residual" else
                 "Whoever ran last month's 'eviction' should be fired. The attackers never left. Who was it?",
         "opts": [("We look at how the process allowed it, not who - then fix it", 2, "Mike admits the gap himself an hour later, and helps design the fix."),
                  ("Fair enough - we'll name the person responsible in the report", 0, "The room goes quiet. Nobody volunteers anything for the rest of the meeting."),
                  ("Let's skip that question and move on to the budget instead", 1, "The question doesn't go away; it comes back at the end of the meeting.")],
         "why": "Blameless reviews find causes. Blame finds silence."},
        {"id": "insurer", "at": "10:30", "who": "Coastline Mutual (by e-mail)",
         "text": "For the claim we need the incident timeline, the forensic report, proof of the controls in place, and invoices. When can we have them?",
         "opts": [("This week - from the case records and forensic report we kept", 2, "The claim is accepted in principle on 20 November."),
                  ("When everything's back to normal - probably in a couple of months", 0, "The policy's 60-day proof-of-loss deadline nearly passes."),
                  ("We'll write a timeline from memory today and send that over", 1, "It has three wrong times in it; Ironbark has to correct it.")],
         "why": "Good records during the incident make the claim, and the report, easy."},
        {"id": "audit", "at": "11:00", "who": "Calcasieu Freight's CISO",
         "text": "Our contract lets us audit you after a breach. We want your incident report and the evidence that it's fixed.",
         "opts": [("Legal shares a customer version of the report, under the contract's terms", 2, "Calcasieu renews its contract in December."),
                  ("Send them the full internal report, indicators and staff names included", 0, "The report includes a named contractor; Legal has to recall it."),
                  ("Refuse - our incident reports are internal and never leave the company", 0, "Calcasieu's lawyers point at the contract clause. It escalates.")],
         "why": "Contracts can require disclosure; Legal decides what and how."},
        {"id": "money", "at": "11:30", "who": "Dana Okafor, CISO",
         "text": "The board approved a budget. Where does the first dollar go?",
         "opts": [("MFA on all remote access, and immutable backups for critical systems", 2, "Both done by Christmas. The quarterly KRIs drop to zero."),
                  ("A new next-generation firewall to replace the one we already have", 0, "It's a fine firewall. The attackers didn't come through the firewall."),
                  ("Security awareness posters in every office, warehouse and breakroom", 1, "Cheap, and a start - but it doesn't fix how they got in.")],
         "why": "Spend on the root causes first."},
    ]
    if F.get("d2_backups_safe"):
        out.append({"id": "backups", "at": "11:45", "who": "Mike Tran, IT Operations",
                    "text": "The immutable copy saved us. Can we cancel the restore tests now that we know it works?",
                    "opts": [("No - one good restore proves it worked once; keep testing on a schedule", 2, "Restore tests go in the calendar, quarterly."),
                             ("Yes - it worked under real pressure, which is the best test there is", 0, "Six months later a firmware change breaks restores; nobody notices."),
                             ("Test only once a year, at the end of hurricane season each November", 1, "Better than never, but a year is a long time to be wrong.")],
                    "why": "Backups are only as good as the last restore test."})
    else:
        out.append({"id": "backups", "at": "11:45", "who": "Mike Tran, IT Operations",
                    "text": "The attackers deleted the backups with our own admin account. How do we stop that next time?",
                    "opts": [("Immutable copies, separate backup admins with MFA, an offline copy", 2, "All three are in place by mid-December."),
                             ("Change the backup admin password more often, say every month", 0, "They'd have stolen the new one the same way."),
                             ("Hide the backup server's name, so the attackers can't find it", 0, "AdFind lists every server, whatever it's called.")],
                    "why": "Backups have to survive an attacker who has admin rights."})
    return out


INTRO = "Monday 9 November, 10:00. Kestrel's boardroom, with half the people on video. Everyone has a story about last week."
REPORT = [F_area("summary", "Lessons-learned summary", "What went well, what didn't, what changes - with owners.", 5)]


def view(st, F, d):
    return {"tt": tt.view(st, injects(F), INTRO), "report": {"fields": REPORT, "values": st.get("answers") or {}, "submit": "Close the review"}}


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
    items.append(g_keywords("Lessons-learned summary", (st.get("answers") or {}).get("summary"),
                            [["went well", "worked"], ["mfa"], ["backup", "immutable"], ["owner"]], 10, ""))
    ch = st.get("chosen", {})
    g = {i["id"]: i["opts"][ch[i["id"]]][1] for i in inj if i["id"] in ch}
    return items, {"d8_blameless": g.get("blame") == 2, "d8_invest": g.get("money") == 2}


def consequences(F):
    return ["The lessons-learned report lists eleven changes, each with an owner and a date. The first three are done before Thanksgiving."]


def story(F):
    return ["The ransomware review was " + ("blameless - and the fixes went to the root causes." if F.get("d8_blameless") else "a hunt for someone to blame.")]
