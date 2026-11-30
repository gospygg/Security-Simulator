"""Act 4, beat 35 - Board Room (reporting, form). The board meets Saturday. Work the incident's numbers out of the timeline, separate the
metrics that show performance from the ones that show risk, and write for directors, not analysts. CySA+ domain 4.1 and 4.2."""
from .. import world as W
from ..util import F_head, F_select, F_text, F_radio, F_checks, F_area, g_eq, g_checks, g_keywords

META = {"id": "d7", "n": 35, "title": "Board Room", "desk": "form", "where": "Reporting", "clock": "Fri 6 Nov · 16:00 CST",
        "from": "Dana Okafor, CISO", "role": "Incident response lead",
        "brief": "The board meets tomorrow at 10:00, by video - two directors are still evacuated. Dana will present; you're writing the report she presents "
                 "from. They'll want to know what happened, what it cost, whether it's over, and what it will take to stop it happening again - in that order, "
                 "and in their language.",
        "objectives": ["Work out the incident's key numbers", "Tell performance metrics from risk indicators", "Choose what goes in front of the board",
                       "Write the executive summary"]}
TIMELINE = {"title": "Incident IR-2026-011 - timeline (CST)", "kind": "table", "cols": ["When", "What"], "rows": [
    ["Wed 4 Nov 21:58", "Attackers' first activity"], ["Thu 5 Nov 00:52", "EDR alerts: mass renames begin (detection)"],
    ["Thu 5 Nov 01:41", "Spread stopped (containment)"], ["Fri 6 Nov 14:00", "Active Directory restored"],
    ["Fri 6 Nov 21:30", "RouteMaster back for dispatch (business recovery)"]]}
METRICS = [("m_mttd", "Time from the attackers' first activity to detection", "KPI - how well we perform"),
           ("m_mttc", "Time from detection to containment", "KPI - how well we perform"),
           ("m_crit", "Number of internet-facing systems with critical vulnerabilities", "KRI - how much risk we carry"),
           ("m_nomfa", "Accounts with remote access but no MFA", "KRI - how much risk we carry"),
           ("m_patch", "Share of critical patches applied within the SLA", "KPI - how well we perform"),
           ("m_immut", "Critical systems without an immutable backup", "KRI - how much risk we carry")]
KIND = ["KPI - how well we perform", "KRI - how much risk we carry"]
BOARD = [("impact", "Business impact: downtime, loads delayed, estimated cost"), ("status", "Where things stand: contained, restored, what's left"),
         ("cause", "Root causes, in plain language"), ("ask", "Decisions and investment needed, with what each buys"),
         ("ioc", "The full list of IP addresses, hashes and domains"), ("spl", "The SPL searches used in the investigation"),
         ("names", "The names of the staff who made mistakes")]
ORDER_ = ["Summary and impact first, then status, causes and the decisions needed - details in an appendix",
          "Chronological, from the first log entry to the last, with every technical step explained",
          "Technical findings first, then the business impact at the end for anyone still reading",
          "Only the good news, so the board doesn't lose confidence in the security team"]
FIELDS = ([F_head("1. The numbers"), F_text("mttd", "Time to detect, in hours and minutes (h:mm)", "h:mm"), F_text("mttc", "Time to contain after detection, in minutes", "minutes"),
           F_text("down", "How long dispatch was without RouteMaster, in whole hours (from 00:52 Thursday)", "hours"),
           F_head("2. KPI or KRI?")] + [F_select(k, t, KIND) for k, t, _x in METRICS] +
          [F_head("3. In front of the board"), F_checks("board", "What goes in the board report itself? (Select all that apply)", BOARD),
           F_radio("order", "How is it organized?", ORDER_),
           F_area("summary", "Executive summary (four or five sentences, no jargon)", "", 6)])
KEYS = {f["id"] for f in FIELDS if f.get("id")}


def view(st, F, d):
    facts = {"title": "Other facts", "kind": "table", "cols": ["Item", "Detail"], "rows": [
        ["Way in", W.entry(F)[2]], ["Hosts encrypted", "Contained before reaching the domain controllers" if F.get("d2_scope") == "limited" else "File, database and app servers, one DC, dispatch PCs"],
        ["Backups", "Immutable copy survived" if F.get("d2_backups_safe") else "Disk backups destroyed"], ["Data loss", f"RouteMaster restored to {F.get('d5_rpo_hours', '?')} hours before the attack"],
        ["Ransom", "Not paid"]]}
    return {"docs": [TIMELINE, facts], "report": {"fields": FIELDS, "values": st.get("answers") or {}, "submit": "Send to Dana"}}


def act(st, op, body, F, d):
    if op == "answers":
        st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k in KEYS}
        return {"ok": True}
    raise ValueError("Unknown action.")


def grade(st, F):
    a = st.get("answers") or {}
    ok = sum(1 for k, _t, r in METRICS if a.get(k) == r)
    return [g_eq("Time to detect", (a.get("mttd") or "").strip(), "2:54", 10, "21:58 to 00:52.", alts=["2h54", "2h 54m", "2:54:00", "174 min", "174"]),
            g_eq("Time to contain", (a.get("mttc") or "").strip(), "49", 10, "00:52 to 01:41."),
            g_eq("Dispatch downtime", (a.get("down") or "").strip(), "45", 10, "00:52 Thursday to 21:30 Friday is 44 hours 38 minutes - about 45."),
            ("KPI or KRI", round(18 * ok / len(METRICS), 1), 18, "KPIs measure how well a process performs; KRIs measure exposure that could hurt you."),
            g_checks("The board report", a.get("board"), ["impact", "status", "cause", "ask"], [b[0] for b in BOARD], 18,
                     "Directors decide on business risk and money. Indicators and searches go in the technical appendix; blame goes nowhere."),
            g_eq("The order", a.get("order"), ORDER_[0], 12, "Lead with what they need to decide."),
            g_keywords("Executive summary", a.get("summary"), [["ransomware"], ["hurricane", "storm"], ["contained", "stopped"], ["restored", "recover"], ["invest", "decision", "need"]], 22, "")], {}


def consequences(F):
    return ["Dana presents at 10:00 Saturday. The board approves the investments in under an hour - and asks for the same report every quarter."]


def story(F):
    return ["The board heard the incident in its own language: impact, status, causes, decisions."]
