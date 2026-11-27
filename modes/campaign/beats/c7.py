"""Act 3, beat 26 - After Action (incident management, form). The insider case's after-action review: the timeline's numbers (dwell time,
time to contain), mapping the work to the incident response lifecycle, the root causes, the fixes and who owns them, and the notification
question. Reads c5_backups for the facts sheet."""
from ..util import F_head, F_select, F_checks, F_text, F_area, g_eq, g_checks, g_keywords

META = {"id": "c7", "n": 26, "title": "After Action", "desk": "form", "where": "Incident management", "clock": "Fri 23 Oct · 10:00 CDT",
        "from": "Dana Okafor, CISO", "role": "Incident response lead",
        "brief": "The case is contained. Before memories fade, Dana wants the after-action review written: what happened when, how long it took Kestrel to "
                 "notice and to stop it, why it was possible, and what changes - with an owner and a date for each. Priya needs one answer from it too: who "
                 "has to be told.",
        "objectives": ["Work out the case's key times", "Map the work to the incident response lifecycle", "Find the root causes", "Choose the fixes",
                       "Answer Legal's notification question"]}
PHASES = ["Preparation (before an incident)", "Detection and analysis (finding it)", "Containment, eradication and recovery",
          "Post-incident activity (lessons learned)"]
STEPS = [("p_cal", "Calcasieu reports the channel; you compare the leak with Kestrel's systems", PHASES[1]),
         ("p_audit", "Searching RouteMaster's audit log and the DLP alerts", PHASES[1]),
         ("p_hold", "Litigation hold and the forensic image", PHASES[2]),
         ("p_cut", "Disabling his accounts, the job and the badge at the interview", PHASES[2]),
         ("p_aar", "This review", PHASES[3]),
         ("p_dlp", "Having DLP on the endpoints before any of this started", PHASES[0])]
CAUSES = [("rights", "12 people could export every region's full detail, not just their own"),
          ("local", "RouteMaster allowed local accounts that bypass SSO and were never reviewed"),
          ("dlp", "DLP only monitored customer data leaving - it never blocked it"),
          ("sched", "Nobody was alerted when a report was scheduled to an outside address"),
          ("people", "Night-shift staff can't be trusted to handle customer data unsupervised"),
          ("mfa", "RouteMaster didn't require MFA when dispatch leads signed in")]
FIXES = [("rbac", "Limit 'Full detail' to each lead's region; all-region exports need approval", "Dispatch + IT"),
         ("sso", "Remove RouteMaster local accounts; SSO only", "IT Operations"),
         ("block", "Switch DLP to block customer data going to personal storage", "Security"),
         ("alert", "Alert on scheduled reports to non-Kestrel addresses", "SOC"),
         ("ueba", "Baseline each user's export volume and alert on outliers (UEBA)", "SOC"),
         ("night", "Move every RouteMaster export to the day shift, with night leads locked out", "Dispatch")]
FACTS = [{"title": "Case INS-2026-01 - timeline (CDT)", "kind": "table", "cols": ["When", "What"], "rows": [
    ["Fri 2 Oct 23:38", "First use of the SanDisk stick on KST-DSP-101 (forensics)"], ["Fri 16 Oct 21:47", "First 'Full detail' export to the file-sharing site"],
    ["Sat 17 Oct", "First post in the paid channel"], ["Mon 19 Oct 07:40", "Calcasieu Freight reports the channel to Kestrel"],
    ["Mon 19 Oct 13:00", "Insider identified from the audit log"], ["Thu 22 Oct 10:00", "All access removed at the HR interview"],
    ["Fri 23 Oct", "This review"]]},
         {"title": "Kestrel incident report template (extract)", "kind": "text", "text":
          "Dwell time: from the first malicious activity to detection.\n\nTime to contain: from detection to containment.\n\nEvery recommendation needs an "
          "owner and a due date. Root causes describe conditions that allowed the incident, not people."},
         {"title": "Legal's question", "kind": "text", "text":
          "About 8,500 load records with consignee names, contents, declared values, seal numbers and drivers' mobile numbers were sold. Some consignees are "
          "individuals. Priya needs the security team's facts to decide on notification - she, not the security team, makes the legal call."}]
NOTIFY = ["Give Legal the facts - what, whose, how many - and Legal decides who must be told",
          "Tell nobody - the data was 'only' shipping details, so there's nothing to report to anyone",
          "The security team e-mails every affected customer today, before Legal has finished its review",
          "Post a statement on the website and let the affected customers find it there themselves"]
FIELDS = ([F_head("1. The numbers"), F_text("dwell", "Dwell time, in whole days (first malicious activity to detection)", "days"),
           F_text("contain", "Time to contain, in whole days (detection to containment)", "days"),
           F_head("2. The lifecycle (NIST SP 800-61)")] + [F_select(k, t, PHASES) for k, t, _p in STEPS] +
          [F_head("3. Root causes"), F_checks("causes", "Which are root causes? (Select all that apply)", CAUSES),
           F_head("4. Fixes"), F_checks("fixes", "Which fixes go in the report? (Select all that apply)", [(k, f"{t} - owner: {o}") for k, t, o in FIXES]),
           F_head("5. Legal's question"), F_select("notify", "Who decides on notification, and how?", NOTIFY),
           F_area("summary", "Executive summary, for the board", "Three or four sentences.", 4)])
KEYS = {f["id"] for f in FIELDS if f.get("id")}


def view(st, F, d):
    facts = list(FACTS)
    if F.get("c5_backups"):
        facts.insert(1, {"title": "Related action", "kind": "text", "text": "Backup admin accounts re-secured and an offline backup copy scheduled (21 Oct), "
                                                                              "after forensics found the buyer asking about Kestrel's backups."})
    return {"docs": facts, "report": {"fields": FIELDS, "values": st.get("answers") or {}, "submit": "Submit the review"}}


def act(st, op, body, F, d):
    if op == "answers":
        st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k in KEYS}
        return {"ok": True}
    raise ValueError("Unknown action.")


def grade(st, F):
    a = st.get("answers") or {}
    ok_steps = sum(1 for k, _t, p in STEPS if a.get(k) == p)
    items = [g_eq("Dwell time", a.get("dwell"), "17", 10, "2 October (the USB stick) to 19 October - 17 days. The channel only started on the 17th; the activity started earlier."),
             g_eq("Time to contain", a.get("contain"), "3", 8, "19 October to 22 October."),
             ("The lifecycle", round(24 * ok_steps / len(STEPS), 1), 24, "Having DLP beforehand is Preparation; holds and images are part of containment; this review is post-incident."),
             g_checks("Root causes", a.get("causes"), ["rights", "local", "dlp", "sched"], [c[0] for c in CAUSES], 16,
                      "Conditions, not people: too-broad rights, unmanaged accounts, monitor-only DLP, no alert on outside schedules. MFA wouldn't stop a legitimate user."),
             g_checks("Fixes", a.get("fixes"), ["rbac", "sso", "block", "alert", "ueba"], [f[0] for f in FIXES], 16,
                      "Each root cause gets a fix and an owner. Moving all exports to day shift punishes a shift, not a risk."),
             g_eq("Notification", a.get("notify"), NOTIFY[0], 14, "Security provides facts; Legal decides."),
             g_keywords("Executive summary", a.get("summary"), [["insider", "employee"], ["export", "routemaster"], ["contained", "access removed"], ["fix", "control", "dlp", "sso"]], 12, "")]
    return items, {}


def consequences(F):
    return ["The review goes to the board with five fixes, five owners and five dates. Priya starts the notification review the same afternoon."]


def story(F):
    return ["The insider case's after-action review was written: 17 days' dwell time, 3 days to contain, five fixes with owners."]
