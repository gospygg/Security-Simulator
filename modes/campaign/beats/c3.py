"""Act 3, beat 22 - Need to Know (incident response, tabletop). The insider case meeting: HR, Legal, the CISO and - for the first time - the
insider's manager. Monitoring, legal hold, who's told, law enforcement, and how the interview will run. Branch: c2_tipped (he already knows).
Sets c3_plan (a sound interview-day plan), c3_leaked (the case got out), c3_police (referral prepared)."""
from .. import world as W
from ..util import F_area, g_keywords
from . import tt

META = {"id": "c3", "n": 22, "title": "Need to Know", "desk": "tabletop", "where": "Incident response - insider case", "clock": "Tue 20 Oct · 09:00 CDT",
        "from": "Dana Okafor, CISO", "role": "Incident response lead",
        "brief": f"Case INS-2026-01 meets this morning: Dana, Priya Shah from Legal, Renee Alvarez from HR, and {W.INSIDER_MGR}, who has just been told "
                 f"about one of her own team. Insider cases go wrong in ways other incidents don't - for the evidence, for the company, and for "
                 f"{W.INSIDER_NAME}, who hasn't been heard yet.",
        "objectives": ["Decide how monitoring continues, and on what authority", "Keep the case to the people who need it", "Plan the interview day",
                       "Decide about law enforcement", "Write up the plan"]}


def injects(F):
    out = []
    if F.get("c2_tipped"):
        out.append({"id": "tipped", "at": "09:02", "who": "Priya Shah, General Counsel",
                    "text": "He emptied his OneDrive yesterday afternoon, minutes after he was contacted. What now?",
                    "opts": [("Image his PC today and confirm the litigation hold kept copies of what he deleted", 2, "The hold kept 214 of the 230 deleted files."),
                             ("Interview him this afternoon, before he can delete anything else on his PC", 1, "Rushed: there's no plan and no evidence pack ready."),
                             ("Let it go - the deleted files were his own personal copies anyway", 0, "Those copies were the evidence of what he took.")],
                    "why": "Preserve first, then talk."})
    out += [
        {"id": "manager", "at": "09:10", "who": W.INSIDER_MGR,
         "text": "Travis has been with us eleven years. Let me just pull him aside tonight and ask him straight - I'm sure there's an explanation.",
         "opts": [("Not yet: the evidence comes first, and HR leads any conversation, with a plan", 2, "Carla agrees, reluctantly - and asks to be kept informed."),
                  ("Yes - a quiet word from his own manager tonight is the kindest way to do it", 0, "He'd have hours to destroy evidence and contact the buyer."),
                  ("Fine - but have security stand nearby in case he reacts badly tonight", 0, "Still an unplanned confrontation, now with security looming.")],
         "why": "Unplanned confrontations destroy evidence and fairness alike."},
        {"id": "monitor", "at": "09:25", "who": "Priya Shah, General Counsel",
         "text": "Before anyone watches him more closely - on what basis can we monitor an employee?",
         "opts": [("The signed acceptable use policy: company systems only, approved by Legal", 2,
                   "Priya confirms: company systems, under the policy, approved and documented. Nothing personal."),
                  ("Anything goes once we suspect him - his personal phone and social media too", 0, "Accessing personal accounts and devices is a legal problem of its own."),
                  ("We need his written consent first, so ask him to sign a monitoring form today", 0, "Asking him to consent tells him he's being watched.")],
         "why": "Monitor company systems, under policy, with Legal's approval - and nothing more."},
        {"id": "circle", "at": "09:40", "who": "Renee Alvarez, HR Director",
         "text": "His night-shift colleagues have noticed something's up. Should we brief the Dispatch team so they don't speculate?",
         "opts": [("No - the case stays with this group, under a code name, until the interview", 2, "The case stays 'INS-2026-01' on every document."),
                  ("Yes - brief the night shift, so they can watch him and report anything unusual", 0,
                   "By midnight it's all over the night shift - including to Travis."),
                  ("Post a reminder about data handling to all staff, without naming anyone", 1, "Harmless enough, but he may read it as a warning.")],
         "why": "Need-to-know protects the evidence and the person - he might still be innocent."},
        {"id": "police", "at": "10:00", "who": "Dana Okafor, CISO",
         "text": "Selling customer data is likely a crime. Do we call the police?",
         "opts": [("Legal decides, with the evidence and chain of custody ready to hand over", 2,
                   "Priya will decide after the interview; Ironbark prepares the evidence for a possible referral."),
                  ("Call 911 now and have him arrested at the start of his shift tonight", 0, "Nothing is ready, and the decision isn't security's to make."),
                  ("Never - handle it internally, so the customers never find out about it", 0, "Customers' data is being sold; hiding it isn't an option.")],
         "why": "Law enforcement referral is Legal's call, and it only works with properly handled evidence."},
        {"id": "day", "at": "10:20", "who": "Renee Alvarez, HR Director",
         "text": "Say the evidence holds up. How should Thursday's interview go?",
         "opts": [("HR leads, security attends; his access is cut as the meeting starts; badge and devices collected", 2,
                   "Thursday 10:00, HR's office. Security will disable access at 10:00 on Renee's signal."),
                  ("Disable everything the night before, so he finds out when he can't log in for his shift", 0,
                   "He'd find out alone, at night, with hours to do anything he likes from home."),
                  ("Security runs the interview and asks him to confess before HR is brought in", 0, "Security isn't HR, and a forced confession is worthless.")],
         "why": "Coordinated: the conversation and the access removal happen together."},
    ]
    return out


INTRO = ("Tuesday 20 October, 09:00. Dana's office, door closed. On the table: RouteMaster's audit log, the DLP alerts, the channel's posts. "
         "Carla Ruiz, his manager, has just heard the name.")
REPORT = [F_area("summary", "The case plan, for the record", "Monitoring, who knows, the interview, and law enforcement.", 5)]


def view(st, F, d):
    return {"tt": tt.view(st, injects(F), INTRO), "report": {"fields": REPORT, "values": st.get("answers") or {}, "submit": "Close the meeting"}}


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
    items.append(g_keywords("The plan", (st.get("answers") or {}).get("summary"), [["policy", "legal"], ["need-to-know", "need to know", "code name", "small group"],
                                                                                   ["interview", "hr"], ["police", "law enforcement", "referral"]], 10, ""))
    ch = st.get("chosen", {})
    g = {i["id"]: i["opts"][ch[i["id"]]][1] for i in inj if i["id"] in ch}
    return items, {"c3_plan": g.get("day") == 2 and g.get("manager") == 2, "c3_leaked": g.get("circle") == 0 or g.get("manager") == 0,
                   "c3_police": g.get("police") == 2}


def consequences(F):
    if F.get("c3_leaked"):
        return ["Word got out. By Wednesday night, Travis Keller knows he's being looked at."]
    return ["The plan is set for Thursday 10:00. Until then, nothing changes - except that Ironbark has his PC's image."]


def story(F):
    return ["The insider case was planned " + ("carefully, on a need-to-know basis." if not F.get("c3_leaked") else "- but word got out.")]
