"""Act 3, beat 20 - Leak (threat intelligence + scoping, tabs desk). Kestrel manifests are being sold in a paid channel. The portal hole is
closed, so where are they coming from? The fields and the dates in the sample say: RouteMaster exports, after the portal fix - someone inside.
Sets c1_scoped."""
from .. import world as W
from ..util import F_radio, F_checks, F_select, F_area, g_eq, g_checks, g_keywords
from . import tabs as T

META = {"id": "c1", "n": 20, "title": "Leak", "desk": "tabs", "where": "Threat intelligence", "clock": "Mon 19 Oct · 09:00 CDT",
        "from": "Dana Okafor, CISO", "role": "Threat intelligence analyst",
        "brief": f"Calcasieu Freight's security team sent a screenshot this morning: a paid channel called '{W.CHANNEL}' is selling 'fresh Kestrel manifests, "
                 "daily'. The portal hole was closed last week. Dana wants to know where these are coming from before anyone says the word 'breach' "
                 "outside this room.",
        "objectives": ["Compare the leaked sample with what each Kestrel system holds", "Check the dates against what you already know",
                       "Decide where the data most likely came from", "Decide who needs to know - and who doesn't"]}
SAMPLE = [
    ["KL-2026-118804", "2026-10-16", "Calcasieu Freight", "Lake Charles, LA", "Electronics (22 pallets)", "$412,000", "7741203", "Door 14", "(337) 555-0148"],
    ["KL-2026-118817", "2026-10-16", "Bayou Pharma Dist.", "Beaumont, TX", "Pharmaceuticals - temp. controlled", "$1,180,000", "7741219", "Door 3", "(409) 555-0162"],
    ["KL-2026-118861", "2026-10-17", "Gulfline Retail", "Houston, TX", "Apparel (31 pallets)", "$96,500", "7741288", "Door 9", "(713) 555-0107"],
    ["KL-2026-118902", "2026-10-17", "Calcasieu Freight", "Lake Charles, LA", "Tyres (18 pallets)", "$58,200", "7741301", "Door 11", "(337) 555-0191"],
    ["KL-2026-118955", "2026-10-18", "Sabine Marine Supply", "Port Arthur, TX", "Outboard engines (6 crates)", "$274,000", "7741356", "Door 2", "(409) 555-0123"],
]
LEAK = {"title": "The channel's sample (screenshot from Calcasieu Freight, 19 Oct 07:40)", "kind": "table",
        "cols": ["Load ID", "Ship date", "Consignee", "Destination", "Contents", "Declared value", "Seal no.", "Dock door", "Driver mobile"], "rows": SAMPLE}
POST = {"title": "The channel's post", "kind": "text", "text":
        f"'{W.CHANNEL}' - paid channel, about 140 members.\n\n\"Fresh Kestrel Logistics loads, daily drop. Full detail: value, seal, dock, driver. "
        f"High-value and pharma flagged. 0.004 BTC a week. DM {W.BUYER} for bulk.\"\n\nFirst Kestrel post: Saturday 17 October. Posts since: 17, 18 and 19 October."}
SYSTEMS = {"title": "What each system holds (from Kestrel IT)", "kind": "table", "cols": ["System", "Load ID", "Contents", "Declared value", "Seal no.", "Dock door",
                                                                                             "Driver mobile", "Who can reach it"],
           "rows": [[f"Customer portal ({W.PORTAL})", "Yes", "Yes", "No", "No", "No", "Yes", "Customers - IDOR fixed Tue 13 Oct"],
                    [f"RouteMaster TMS ({W.TMS}) - 'Full detail' export", "Yes", "Yes", "Yes", "Yes", "Yes", "Yes", "Dispatch leads and managers (12 people)"],
                    ["RouteMaster - 'Today's loads' export", "Yes", "Yes", "No", "No", "Yes", "No", "All dispatchers (64 people)"],
                    ["Nightly backup on BKP01", "Yes", "Yes", "Yes", "Yes", "Yes", "Yes", "IT Operations (backup admins)"],
                    ["E-mailed bills of lading (to customers)", "Yes", "Yes", "Yes", "No", "No", "No", "Customers and their staff"]]}
FACTS = {"title": "What we already know", "kind": "text", "text":
         "- The portal's IDOR was fixed on Tuesday 13 October. The scraper's account was closed the same day.\n"
         "- BRACKISH TIDE was evicted on Thursday 15 October. The validation on Friday 16 October found no C2 traffic from BKP01.\n"
         "- The leaked loads shipped on 16-18 October - after both."}
SOURCE = ["RouteMaster's 'Full detail' export - the only source with seals and dock doors",
          "The customer portal - the scraper must have found another way back in after the fix",
          "The nightly backup on BKP01 - BRACKISH TIDE must still have access to the backups",
          "A customer's mailbox - the bills of lading they receive carry the same details"]
WHY = [("seal", "Seal numbers and dock doors - only the 'Full detail' export has them"),
       ("dates", "The loads shipped after the portal fix and after the eviction"),
       ("value", "The declared values show a customer must have leaked them"), ("phones", "The driver mobile numbers show it came from the portal"),
       ("drop", "The channel posts daily, so someone pulls new data every day")]
NEED = [("dana", "Dana Okafor (CISO)"), ("legal", "Priya Shah (General Counsel)"), ("hr", "The HR director"),
        ("dispatch", "The whole Dispatch team, so they can watch out for it"), ("soc", "The whole SOC, in the team chat"), ("calc", "Calcasieu Freight's CISO, with the names of suspects")]
REPORT = [F_radio("source", "Where did the leaked data most likely come from?", SOURCE),
          F_checks("why", "What supports that? (Select all that apply)", WHY),
          F_select("kind", "What kind of threat does that point to?", ["An insider with legitimate access", "An external attacker still on the network",
                                                                       "A compromised customer account", "A misconfigured cloud storage bucket"]),
          F_checks("need", "Who should be told at this stage? (Select all that apply)", NEED),
          F_radio("next", "What's the next step?",
                  ["Quietly pull RouteMaster's export audit log, and keep the group small",
                   "Announce to Dispatch that someone is leaking data, so whoever it is stops",
                   "Ask the channel's admin to remove the posts, then close the case",
                   "Reset every dispatcher's password and enforce MFA on RouteMaster"]),
          F_area("summary", "Your assessment for Dana", "Where it's from, how sure you are, and why.", 4)]
KEYS = {f["id"] for f in REPORT}


def view(st, F, d):
    return {"tabs": [T.docs("leak", "📸 The leak", [POST, LEAK]), T.docs("sys", "🗄️ Kestrel systems", [SYSTEMS, FACTS])],
            "report": T.report(st, REPORT, "Send the assessment") | {"title": "Leak assessment"}}


def act(st, op, body, F, d):
    if op == "answers":
        return T.answers(st, body, KEYS)
    raise ValueError("Unknown action.")


def grade(st, F):
    a = st.get("answers") or {}
    items = [g_eq("Where it came from", a.get("source"), SOURCE[0], 20, "Seal numbers and dock doors exist only in the 'Full detail' export."),
             g_checks("The evidence", a.get("why"), ["seal", "dates", "drop"], [w[0] for w in WHY], 18,
                      "The fields narrow it to one export, the dates rule out the old routes, and the daily drop means it's ongoing. Values and phones appear in several systems."),
             g_eq("The kind of threat", a.get("kind"), "An insider with legitimate access", 14, ""),
             g_checks("Need to know", a.get("need"), ["dana", "legal", "hr"], [n[0] for n in NEED], 18,
                      "Possible insider cases stay with a small group: security leadership, Legal and HR. Telling Dispatch tips the person off; naming suspects to a customer is a legal risk."),
             g_eq("Next step", a.get("next"), REPORT[4]["options"][0], 15, "Quiet, evidence-first. Announcing it or resetting passwords warns the leaker and changes nothing about their access."),
             g_keywords("Assessment", a.get("summary"), [["routemaster", "full detail", "export"], ["seal", "dock"], ["insider"]], 15, "")]
    return items, {"c1_scoped": a.get("source") == SOURCE[0]}


def consequences(F):
    return ["Dana opens a confidential case - INS-2026-01 - with Priya from Legal and the HR director. Nobody else is told.",
            "Next: RouteMaster's export audit log."]


def story(F):
    return ["The leak was traced to RouteMaster's 'Full detail' export: an insider, not the portal."]
