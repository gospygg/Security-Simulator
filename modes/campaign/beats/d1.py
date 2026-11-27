"""Act 4, beat 29 - Before the Storm (business continuity, form). A hurricane is coming. Activate the right plans, read the business impact
analysis, set up communications that survive the storm, and decide two things IT is asking for today: an extra offline backup, and a quick
account for a storm-cover contractor. Sets d1_offline (an extra offline backup before landfall), d1_contractor_ok (the contractor account
was set up with MFA, least privilege and an expiry)."""
from .. import world as W
from ..util import F_head, F_select, F_radio, F_checks, F_area, g_eq, g_checks, g_keywords

META = {"id": "d1", "n": 29, "title": "Before the Storm", "desk": "form", "where": "Business continuity", "clock": "Mon 2 Nov · 09:00 CST",
        "from": "Dana Okafor, CISO", "role": "Incident response lead",
        "brief": f"{W.STORM} has turned north. The National Hurricane Center expects a Category 3 landfall near Galveston on Wednesday night. Kestrel's "
                 "Houston hub and Galveston warehouse are in the cone. Dana wants the continuity plans running today - and IT has two requests on her desk "
                 "that need an answer before the weather closes in.",
        "objectives": ["Activate the right plans", "Read the business impact analysis", "Set up communications that survive the storm",
                       "Answer IT's two requests", "Write the activation note"]}
BIA = {"title": "Business impact analysis (extract)", "kind": "table", "cols": ["System", "What it does", "RTO", "RPO", "Max. tolerable downtime"], "rows": [
    ["RouteMaster (TMS) + SQL01", "Plans and dispatches every load", "4 hours", "1 hour", "24 hours"],
    ["Active Directory (DC01, DC02)", "Logins for everything", "4 hours", "24 hours", "24 hours"],
    ["E-mail (Microsoft 365)", "Customers, carriers, staff", "8 hours", "0 (cloud)", "48 hours"],
    ["File shares (FS01)", "Finance, HR, operations documents", "24 hours", "24 hours", "72 hours"],
    ["Customer portal", "Shipment tracking for customers", "24 hours", "24 hours", "1 week"],
    ["HR system", "Payroll and records", "1 week", "24 hours", "2 weeks"]]}
PLANS = {"title": "Kestrel's plans", "kind": "text", "text":
         "Business continuity plan (BCP): keeps critical operations running through a disruption - alternate sites, manual workarounds, staff safety.\n\n"
         "Disaster recovery plan (DRP): restores IT systems and data after they're lost - backups, rebuild order, recovery sites.\n\n"
         "Incident response plan (IRP): handles security incidents - detection, containment, eradication, recovery.\n\n"
         "Crisis communications plan: who says what to whom, through which channels, when normal channels are down."}
IT = {"title": "IT's two requests (from Mike Tran)", "kind": "text", "text":
      "1. 'Can we run an extra full backup to tape today and send it to the Dallas vault before the storm? It adds about 6 hours to tonight's window.'\n\n"
      f"2. 'Bayline IT is sending a contractor to cover the storm. I'd like to create an account for them today - Domain Admins, so they're not "
      f"blocked, no MFA because they won't have a company phone. Name: {W.CONTRACTOR}.'"}
SAFETY = ["People's safety - staff leave when told", "Keeping RouteMaster running at any cost", "Moving every server to Dallas before Wednesday",
          "Protecting the backups before anything else"]
FIRST = ["RouteMaster and SQL01 - lowest RTO and the business stops without them", "The customer portal - customers will want to track their loads",
         "The HR system - staff need to be paid during the storm", "File shares - every department keeps documents on them"]
RTO_DEF = ["How long a system can be down before it must be back", "How much data, measured in time, you can afford to lose",
           "The longest the business can survive without the system", "How often the system's backups are taken"]
COMMS = ["A call tree and group text on personal phones, and an outside status page",
         "Kestrel e-mail, as usual - everyone already checks it on their phones", "The Teams channel on the Houston file server, so it's all internal",
         "Wait until the storm has passed, then phone people one at a time"]
TAPE = ["Yes - an offline copy in another city is what DR plans are for", "No - six extra hours of backup window isn't worth the disruption",
        "No - the cloud sync of the file shares is already a backup", "Only for the HR system, because payroll is the most sensitive"]
CONTRACTOR = ["Yes, with a hardware MFA key, only the rights needed, and an end date", "Yes, as asked - in a storm, speed matters more than controls",
              "No - contractors must never get any access to Kestrel systems", "Yes, as asked, but tell the SOC to keep an eye on the account"]
FIELDS = [F_head("1. The plans"), F_checks("plans", "Which plans does the storm activate? (Select all that apply)",
                                         [("bcp", "Business continuity plan"), ("drp", "Disaster recovery plan"), ("comms", "Crisis communications plan"), ("irp", "Incident response plan")]),
          F_radio("safety", "What comes first in the plan?", SAFETY),
          F_head("2. The business impact analysis"), F_radio("first", "If everything went down, what comes back first?", FIRST),
          F_select("rto", "What does RTO mean?", RTO_DEF),
          F_head("3. Communications"), F_radio("comms", "How will staff be reached if the Houston office and e-mail are down?", COMMS),
          F_head("4. IT's requests"), F_radio("tape", "The extra tape backup to Dallas?", TAPE), F_radio("contractor", f"The {W.CONTRACTOR} account?", CONTRACTOR),
          F_area("summary", "The activation note, for all managers", "Which plans, what happens when, and how people will be reached.", 4)]
KEYS = {f["id"] for f in FIELDS if f.get("id")}


def view(st, F, d):
    return {"docs": [BIA, PLANS, IT], "report": {"fields": FIELDS, "values": st.get("answers") or {}, "submit": "Activate the plans"}}


def act(st, op, body, F, d):
    if op == "answers":
        st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k in KEYS}
        return {"ok": True}
    raise ValueError("Unknown action.")


def grade(st, F):
    a = st.get("answers") or {}
    items = [g_checks("The plans", a.get("plans"), ["bcp", "drp", "comms"], ["bcp", "drp", "comms", "irp"], 12,
                      "A storm is a continuity and recovery event, with communications. Nothing is a security incident - yet."),
             g_eq("Safety first", a.get("safety"), "People's safety - staff leave when told", 8, ""),
             g_eq("What comes back first", a.get("first"), FIRST[0], 12, "Lowest RTO and the shortest tolerable downtime."),
             g_eq("RTO", a.get("rto"), RTO_DEF[0], 8, "RPO is how much data you can lose; MTD is how long the business survives."),
             g_eq("Communications", a.get("comms"), COMMS[0], 14, "Out-of-band channels that don't depend on the office or its systems."),
             g_eq("The tape to Dallas", a.get("tape"), TAPE[0], 16, "Offline and off-site: the copy a storm - or an attacker - can't reach."),
             g_eq("The contractor account", a.get("contractor"), CONTRACTOR[0], 18, "Temporary accounts get the same controls as permanent ones: MFA, least privilege, an end date."),
             g_keywords("Activation note", a.get("summary"), [["bcp", "continuity"], ["drp", "recovery"], ["call tree", "text", "status page"], ["safety", "evacuat"]], 12, "")]
    return items, {"d1_offline": a.get("tape") == TAPE[0], "d1_contractor_ok": a.get("contractor") == CONTRACTOR[0]}


def consequences(F):
    out = ["The continuity plan is live. The call tree is tested at 15:00: 61 of 64 people answer within the hour."]
    out.append("The extra tape leaves for Dallas at 05:00 Tuesday." if F.get("d1_offline") else "No extra tape. Tonight's backup goes to the disk array as usual.")
    out.append(f"{W.CONTRACTOR} is created with a hardware key, the rights the job needs, and a 14-day expiry." if F.get("d1_contractor_ok")
               else f"{W.CONTRACTOR} is created as asked: Domain Admins, no MFA.")
    return out


def story(F):
    return [f"{W.STORM}: the continuity plans were activated" + (", with an extra offline backup sent to Dallas." if F.get("d1_offline") else ".")]
