"""Act 4, beat 32 - Who Hears What (incident communication, form). Staff, customers, drivers, the media, regulators and law enforcement each
need something different, from someone different, through a channel the attackers can't read. CySA+ domain 4.2 in one sitting."""
from ..util import F_head, F_select, F_radio, F_checks, F_area, g_eq, g_checks, g_keywords

META = {"id": "d4", "n": 32, "title": "Who Hears What", "desk": "form", "where": "Incident communication", "clock": "Thu 5 Nov · 13:00 CST",
        "from": "Dana Okafor, CISO", "role": "Incident response lead",
        "brief": "Local TV has the story - a reporter is outside the Galveston warehouse, which is under two feet of water. Customers are calling dispatch. "
                 "Staff are scattered across three states after the evacuation. Dana wants a communication plan in the next hour: who hears what, from "
                 "whom, and how.",
        "objectives": ["Pick a channel the attackers can't read", "Match each audience to the right messenger", "Choose the holding statement",
                       "Decide what must never be said", "Set the update rhythm"]}
AUD = [("a_staff", "Staff (scattered after the evacuation)"), ("a_cust", "Customers"), ("a_media", "The media"), ("a_reg", "Regulators and law enforcement"),
       ("a_drivers", "Drivers and carriers on the road")]
WHO = ["The COO and HR, by call tree and status page", "Account managers, with a statement Legal has approved",
       "One named spokesperson, with a holding statement", "Legal counsel, with the security team's facts", "Dispatch, by phone and the drivers' app"]
RIGHT = dict(zip([a[0] for a in AUD], WHO))
CHANNEL = ["Phones and a messaging group outside Kestrel's systems", "Kestrel e-mail, as usual - it's in the cloud, not on the servers",
           "The IR Teams channel, since everyone on the team already uses it", "Whatever each person prefers, as long as they reply quickly"]
HOLD = ["'Kestrel is responding to a cyber incident affecting some systems. We're working with experts and law enforcement, and will update customers directly.'",
        "'Kestrel was hit by TideLock ransomware through a contractor account. 38 GB was stolen, and we are deciding whether to pay the ransom.'",
        "'There is no evidence any data was taken. Systems will be fully back tomorrow, and customers have nothing to worry about.'",
        "'No comment. Kestrel does not discuss security matters with the press, now or at any time in the future, whatever happens.'"]
NEVER = [("ransom", "Whether Kestrel will pay, or how much was demanded"), ("who", "The name of any employee or contractor involved"),
         ("attrib", "Guesses about who is behind it"), ("promise", "Promises that no data was taken, or a time systems will be back"),
         ("facts", "That an incident is happening and is being handled"), ("care", "That affected customers will be contacted directly")]
CADENCE = ["At fixed times, like 09:00 and 17:00, even with no news", "Only when there's some good news to share with people",
           "Only when somebody asks the team for an update", "Once, at the end, when the incident is completely over"]
FIELDS = [F_head("1. The channel"), F_radio("channel", "The domain database was copied. How does the IR team talk to each other?", CHANNEL),
          F_head("2. Who tells whom")] + [F_select(k, t, WHO) for k, t in AUD] + [
          F_head("3. The media"), F_radio("hold", "Which holding statement goes out?", HOLD),
          F_checks("never", "What must nobody say in public at this stage? (Select all that apply)", NEVER),
          F_head("4. Rhythm"), F_radio("cadence", "How often do staff and customers get updates?", CADENCE),
          F_area("plan", "The communication plan, in a few lines", "Channel, messengers, statement, rhythm.", 4)]
KEYS = {f["id"] for f in FIELDS if f.get("id")}
DOCS = [{"title": "Where things stand (13:00)", "kind": "table", "cols": ["Item", "Status"], "rows": [
            ["Spread", "Stopped at 01:41"], ["Domain database", "Copied by the attackers - every password must be treated as known"],
            ["E-mail", "Working (Microsoft 365), but the attackers may be able to sign in as staff"],
            ["Data", "Some files taken from FS01; the leak site claims much more"], ["Ransom", "Executives decided at noon; not for public discussion"]]},
        {"title": "Kestrel's crisis communications plan (extract)", "kind": "text", "text":
            "One spokesperson speaks for Kestrel: Lena Brooks, VP Communications. Nobody else talks to the media.\n\nCustomers hear from their account "
            "manager, with wording Legal has approved, before they read it in the news.\n\nRegulators and law enforcement: Legal leads.\n\nDuring an "
            "incident, the response team uses channels the attacker can't read."}]


def view(st, F, d):
    return {"docs": DOCS, "report": {"fields": FIELDS, "values": st.get("answers") or {}, "submit": "Send the plan"}}


def act(st, op, body, F, d):
    if op == "answers":
        st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k in KEYS}
        return {"ok": True}
    raise ValueError("Unknown action.")


def grade(st, F):
    a = st.get("answers") or {}
    ok = sum(1 for k, _t in AUD if a.get(k) == RIGHT[k])
    return [g_eq("A safe channel", a.get("channel"), CHANNEL[0], 16, "If the attackers can sign in as staff, they can read the response team's mail."),
            ("Who tells whom", round(25 * ok / len(AUD), 1), 25, "Staff from leadership, customers from account managers, media from one spokesperson, "
                                                                  "regulators through Legal, drivers through dispatch."),
            g_eq("Holding statement", a.get("hold"), HOLD[0], 16, "Factual, calm, no details that help attackers or that might turn out wrong."),
            g_checks("Never say", a.get("never"), ["ransom", "who", "attrib", "promise"], [n[0] for n in NEVER], 18, ""),
            g_eq("Update rhythm", a.get("cadence"), CADENCE[0], 10, "A predictable rhythm stops rumours - 'no change' is an update."),
            g_keywords("The plan", a.get("plan"), [["out-of-band", "outside", "phone", "messaging"], ["spokesperson", "lena"], ["account manager", "customer"], ["09:00", "17:00", "twice", "rhythm"]], 15, "")], {}


def consequences(F):
    return ["Lena Brooks reads the holding statement on the evening news. Customers heard it from their account managers an hour earlier."]


def story(F):
    return ["Kestrel communicated the attack through one spokesperson, account managers and an out-of-band channel."]
