"""Act 3, beat 25 - The Meeting (SOC, insider containment). Thursday 10:00: HR's interview starts, and access goes with it. But not all of his
access lives in Active Directory: RouteMaster has its own login, and he set up a scheduled export that e-mails the data out every night - which
kept working after the file-sharing block. Branch: c3_leaked (he logged in from home this morning and started tidying up).
Sets c6_job_killed, c6_app_disabled, c6_overreach."""
import random

from .. import world as W
from ..util import F_text, F_checks, F_radio, F_area, raw, g_eq, g_checks, g_keywords
from . import soc

META = {"id": "c6", "n": 25, "title": "The Meeting", "desk": "soc", "where": "SOC - insider containment", "clock": "Thu 22 Oct · 09:50 CDT",
        "from": "Renee Alvarez, HR Director", "role": "Incident response lead",
        "brief": f"At 10:00 Renee sits down with {W.INSIDER_NAME} in HR's office. When she gives the signal, every bit of his access goes - all of it, at once. "
                 "You have ten minutes to make sure 'all of it' really means all of it. Check what he can reach that the directory doesn't know about.",
        "objectives": ["Find every account he can use", "Find anything he set up to keep running without him", "Cut his access at the signal",
                       "Protect company data on his phone without touching his own", "Don't destroy anything the case needs"]}
NOW = W.cdt(W.THU3, "09:50")
JOB = "Nightly loads - full detail"


def events(F):
    rng = random.Random(1022)
    t0 = NOW - 7 * 86400
    ev = []

    def add(**kw):
        ev.append(kw)
    # his RouteMaster-only account: created years ago for a vendor migration, never removed
    for k in range(9):
        add(_time=t0 + k * 70000 + rng.randint(0, 9000), index="routemaster", sourcetype="routemaster:auth", user=W.INSIDER_APP_ACCT, auth="local", result="success",
            src_ip=W.INSIDER_HOST[1], note="RouteMaster local account (not SSO)")
    add(_time=W.cdt(W.SAT3 - 7 * 86400, "22:41", 9), index="routemaster", sourcetype="routemaster:audit", user=W.INSIDER_APP_ACCT, action="schedule_create",
        report="Full detail", job=JOB, schedule="daily 23:00", destination=W.INSIDER_EXT_MAIL, format="csv")
    for dd in (W.SAT3 - 7 * 86400, W.MON3 - 86400, W.MON3, W.TUE3, W.WED3):
        add(_time=W.cdt(dd, "23:00", 4), index="routemaster", sourcetype="routemaster:audit", user="svc_routemaster", action="scheduled_export", job=JOB,
            owner=W.INSIDER_APP_ACCT, report="Full detail", rows=rng.randint(1900, 2300), destination=W.INSIDER_EXT_MAIL, format="csv")
        add(_time=W.cdt(dd, "23:00", 9), index="mail", sourcetype="o365:messagetrace", sender="routemaster@kestrel.example", recipient=W.INSIDER_EXT_MAIL,
            subject=f"Scheduled report: {JOB}", attachment="full_detail.csv", status="Delivered")
    # his normal SSO logins
    for k in range(10):
        add(_time=t0 + k * 60000 + rng.randint(0, 5000), index="routemaster", sourcetype="routemaster:auth", user=W.INSIDER, auth="sso", result="success",
            src_ip=W.INSIDER_HOST[1], note="Entra ID single sign-on")
    # his phone, enrolled in Intune for Outlook and Teams
    add(_time=t0 + 3600, index="mdm", sourcetype="intune:device", user=W.INSIDER, device="iPhone 14 (personal)", ownership="Personal (BYOD)",
        managed_apps="Outlook, Teams, RouteMaster Mobile", compliance="Compliant", last_checkin=fmt_day(NOW - 1800))
    if F.get("c3_leaked"):
        add(_time=W.cdt(W.THU3, "06:41", 12), index="vpn", sourcetype="securegate:auth", appliance="SG-HOU-01", user=W.INSIDER, src_ip="198.51.100.88",
            profile="Standard-MFA", result="success", reason="MFA approved (registered device)")
        add(_time=W.cdt(W.THU3, "06:44", 30), index="o365", sourcetype="o365:audit", user=W.INSIDER, operation="New-InboxRule",
            detail=f"Forward all messages to {W.INSIDER_EXT_MAIL}")
        add(_time=W.cdt(W.THU3, "06:52", 2), index="routemaster", sourcetype="routemaster:audit", user=W.INSIDER, action="delete", report="Saved views",
            rows=14, note="Saved report views deleted")
    # noise: other people's scheduled reports, to internal addresses
    for u, job, dest in [("svc_routemaster", "Weekly billing", "\\\\FS01\\Finance\\Billing\\"), ("rm_jnguyen", "Morning lane summary", "dispatch-leads@kestrel.example"),
                         ("rm_aharris", "Dock schedule", "warehouse@kestrel.example")]:
        add(_time=t0 + rng.randint(0, 7 * 86400), index="routemaster", sourcetype="routemaster:audit", user="svc_routemaster", action="scheduled_export", job=job,
            owner=u, report="Today's loads", rows=rng.randint(80, 400), destination=dest, format="xlsx")
    for _ in range(200):
        u = rng.choice(["mtorres", "bfoster", "cmills", "jnguyen", "aharris", "rdelgado", "lortega"])
        add(_time=t0 + rng.randint(0, 7 * 86400), index="routemaster", sourcetype="routemaster:auth", user=u, auth="sso", result="success",
            src_ip=f"10.10.20.{rng.randint(2, 60)}", note="Entra ID single sign-on")
    for _ in range(120):
        add(_time=t0 + rng.randint(0, 7 * 86400), index="mail", sourcetype="o365:messagetrace", sender="routemaster@kestrel.example",
            recipient=rng.choice(["dispatch-leads@kestrel.example", "warehouse@kestrel.example", "billing@kestrel.example"]), subject="Scheduled report",
            attachment="report.xlsx", status="Delivered")
    for e in ev:
        raw(e)
    ev.sort(key=lambda e: e["_time"])
    return ev


def fmt_day(t):
    import time
    return time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(t))


_EV = {}


def ev_cached(F):
    k = bool(F.get("c3_leaked"))
    if k not in _EV:
        _EV[k] = events(F)
    return _EV[k]


INTEL = {W.INSIDER_EXT_MAIL.split("@")[1]: ("-", "TLP:CLEAR", "Kestrel mail filter", "Free webmail provider."),
         W.INSIDER_EXT_MAIL: ("-", "TLP:CLEAR", "Kestrel mail filter", "A free webmail address. Not on file as Travis Keller's personal e-mail.")}
ACTIONS = [
    ("ad", f"At the signal: disable {W.INSIDER} in AD and Entra ID, and revoke all sessions", "Ends Windows, VPN, Microsoft 365 and SSO apps."),
    ("rm", f"At the signal: disable the RouteMaster local account {W.INSIDER_APP_ACCT}", "RouteMaster's own login stops working."),
    ("job", f"Disable the scheduled export '{JOB}' - keep it for evidence", "Tonight's 23:00 run won't happen; the job and its history stay."),
    ("mdm", "Selectively wipe Kestrel's apps and data from his phone (Intune app protection)", "Outlook, Teams and RouteMaster Mobile data are removed; his photos and apps aren't."),
    ("badge", "Ask Facilities to deactivate his badge at the signal", "The door system rejects his badge from 10:00."),
    ("rule", "Remove any inbox rule forwarding his mail outside Kestrel - export it first", "The rule is exported to the case file, then deleted."),
    ("fullwipe", "Fully wipe his phone - factory reset", "Everything on his personal phone is erased."),
    ("delmbx", "Delete his mailbox now, so nothing more can leave", "The mailbox is deleted."),
    ("all_leads", "Disable every dispatch lead's RouteMaster account until the case closes", "Five dispatch leads can't work."),
]


def needed(F):
    return ["ad", "rm", "job", "mdm", "badge"] + (["rule"] if F.get("c3_leaked") else [])


REPORT = [
    F_text("acct", "Which account does he have that Active Directory doesn't control?", "account name"),
    F_text("dest", "Where has the scheduled export been sending the data?", "address"),
    F_text("runs", "How many times has it run?", "number"),
    F_radio("why_missed", "Why did blocking the file-sharing site on Monday not stop the data leaving?",
            ["The job e-mails the file from RouteMaster's server, so the proxy block never sees it",
             "The proxy block only applies to laptops, and his PC is a desktop in Dispatch",
             "He switched to his phone's mobile data to upload, bypassing the proxy",
             "The block didn't take effect until Friday because of change control"]),
    F_radio("phone", "Why a selective wipe and not a full one?",
            ["It's his personal phone: Kestrel can remove its own data, not his",
             "A full wipe takes too long to finish before the interview ends",
             "Intune can't do a full wipe of an iPhone, only of Android phones",
             "A full wipe would also remove the phone from Intune's device list"]),
    F_checks("lessons", "What would have caught this sooner? (Select all that apply)", [
        ("sso", "Every app login through SSO, so one disable ends everything"), ("review", "Regular access reviews of app-only accounts"),
        ("sched", "Alerting on scheduled reports sent to outside addresses"), ("dlpblock", "DLP blocking customer data uploads, not just monitoring"),
        ("monitor", "Monitoring employees' personal social media accounts")]),
    F_area("summary", "Containment note for the case file", "What you cut, when, and what you kept.", 4),
]
KEYS = {f["id"] for f in REPORT}


def view(st, F, d):
    a = {"id": "INS-2026-01", "title": f"Containment at the interview - {W.INSIDER_NAME}", "severity": "High", "time": NOW, "rule": "Case (confidential)", "user": W.INSIDER,
         "detail": "HR's interview starts at 10:00. On Renee's signal, all access ends at once. Before then, make sure you know everything he can use - "
                   "including anything that doesn't go through Active Directory."}
    idx = "index=routemaster (auth + audit) · index=mail (message trace) · index=mdm (Intune devices) · index=vpn · index=o365 (audit)"
    return soc.desk(st, a, [["Interview", "Thu 22 Oct 10:00, HR's office - Renee leads, Dana attends"], ["Window", "Last 7 days"], ["Log sources", idx]],
                    {"title": "What the directory knows", "text": f"{W.INSIDER} in Active Directory:", "rows": [
                        ["Groups", "Dispatch-Leads, VPN-Users, RouteMaster-Users (SSO)"], ["Devices", f"{W.INSIDER_HOST[0]} (swapped Tuesday)"],
                        ["Badge", "HQ doors, Dispatch floor"]]},
                    idx, f"index=routemaster {W.INSIDER}", ACTIONS, REPORT, hint="index=routemaster action=scheduled_export | stats count by owner job destination", days=7)


def _outcome(a):
    return {"ad": "At 10:00 his AD and Entra ID accounts are disabled and every session is revoked.", "rm": f"{W.INSIDER_APP_ACCT} is disabled at 10:00.",
            "job": f"'{JOB}' is disabled. Its run history is exported to the case file.", "mdm": "Kestrel's app data is removed from his iPhone at 10:01.",
            "badge": "Facilities deactivate his badge at 10:00.", "rule": "The forwarding rule is exported to the case file, then removed.",
            "fullwipe": "His phone is erased - family photos and all. Priya is on the phone to you within the hour.",
            "delmbx": "The mailbox is gone. So is the litigation hold's anchor - Legal has to ask Microsoft to recover it.",
            "all_leads": "Dispatch can't plan tonight's loads. Carla escalates to the COO."}[a]


def act(st, op, body, F, d):
    return soc.act(st, op, body, lambda: ev_cached(F), NOW, INTEL, ACTIONS, _outcome, KEYS, days=7)


def grade(st, F):
    a = st.get("answers") or {}
    acts = set(st.get("actions") or [])
    items = [g_eq("The other account", a.get("acct"), W.INSIDER_APP_ACCT, 10, "A RouteMaster local login - disabling him in AD doesn't touch it."),
             g_eq("Where it went", a.get("dest"), W.INSIDER_EXT_MAIL, 8, ""),
             g_eq("Runs", a.get("runs"), "5", 6, "Every night at 23:00 since Saturday 17 October, Monday's block or not."),
             g_eq("Why the block missed it", a.get("why_missed"), REPORT[3]["options"][0], 8, ""),
             g_eq("Selective wipe", a.get("phone"), REPORT[4]["options"][0], 8, ""),
             g_checks("Lessons", a.get("lessons"), ["sso", "review", "sched", "dlpblock"], ["sso", "review", "sched", "dlpblock", "monitor"], 10, "")]
    need = needed(F)
    per = round(36 / len(need), 1)
    why = {"ad": "His main identity.", "rm": "The account AD doesn't control.", "job": "It would have sent tonight's data out at 23:00.", "mdm": "Company data on his phone.",
           "badge": "Physical access.", "rule": "He set it up this morning, from home."}
    for k in need:
        items.append((next(x[1] for x in ACTIONS if x[0] == k), per if k in acts else 0, per, why[k]))
    over = [k for k in ("fullwipe", "delmbx", "all_leads") if k in acts]
    items.append(("Nothing more than needed", 0 if over else 8, 8, "Wiping his personal phone, deleting evidence or stopping Dispatch go beyond containment." if over else ""))
    items.append(g_keywords("Containment note", a.get("summary"), [[W.INSIDER_APP_ACCT], ["scheduled", "job"], ["selective", "intune", "phone"]], 6, ""))
    return items, {"c6_job_killed": "job" in acts, "c6_app_disabled": "rm" in acts, "c6_overreach": bool(over)}


def consequences(F):
    out = [f"At 10:00 Renee gives the signal. Within a minute, {W.INSIDER_NAME} has no access to anything Kestrel runs."]
    if not F.get("c6_job_killed"):
        out.append(f"At 23:00 tonight '{JOB}' runs anyway and e-mails another 2,100 loads to {W.INSIDER_EXT_MAIL}.")
    if not F.get("c6_app_disabled"):
        out.append(f"{W.INSIDER_APP_ACCT} still works - and on Friday morning it logs in from a home address.")
    out.append("In the interview he admits selling the exports, and says the buyer asked about backups too. He is suspended pending the investigation.")
    return out


def story(F):
    return ["Keller's access was cut at the interview" + ("" if F.get("c6_job_killed") and F.get("c6_app_disabled") else " - but something kept running without him.")]


def mentor(st, F):
    return ("Searches run: " + (" || ".join(st.get("history", [])[-5:]) or "none") + "\nResponse actions taken: " + (", ".join(st.get("actions", [])) or "none"))
