"""Act 2, beat 17 - Watch or Evict (incident response, tabletop). Thursday's planning meeting for the eviction: one-shot decisions as messages
arrive. Branch injects: AP data stolen (a3_exfil), Greg's account hijacked (a2_vished). Sets b7_coordinated, b7_krbtgt, b7_notified."""
from .. import world as W
from ..util import F_area, g_keywords
from . import tt

META = {"id": "b7", "n": 17, "title": "Watch or Evict", "desk": "tabletop", "where": "Incident response", "clock": "Thu 15 Oct · 09:00 CDT",
        "from": "Dana Okafor, CISO", "role": "Incident response lead",
        "brief": "Everyone who matters is in the room: Dana, Priya from Legal, Mike from IT, Tom from Finance, and Marcus from Ironbark on the phone. The hunt, "
                 "the sweep, the directory work and the forensics are done. Today you decide how BRACKISH TIDE gets thrown out - and what Kestrel owes "
                 "everyone else.",
        "objectives": ["Decide when and how to evict", "Plan the order of the eviction", "Handle the domain's master key", "Deal with Legal's questions",
                       "Bring in the right outside parties", "Write the eviction plan summary"]}


def injects(F):
    out = [
        {"id": "timing", "at": "09:05", "who": "Mike Tran, IT Operations",
         "text": "We know about the tasks on the infected hosts and the rogue account. My team can start deleting things right now, one at a time, as we find them. Shall we?",
         "opts": [("Not piecemeal: finish scoping, then remove it all in one window tonight", 2,
                   "Mike's team prepares a runbook for 22:00. Nothing changes on the network until then."),
                  ("Yes - start deleting them now, one at a time, as we find each one", 0, "Two tasks disappear at 09:40. At 10:15 the loader on FS01 tries a third C2 domain nobody had seen. They noticed."),
                  ("Leave it all in place for two more weeks and keep watching them", 1, "Watching longer finds a little more - but it also gives them two more weeks with svc_backup's access.")],
         "why": "Piecemeal removal tips the attacker off. Scope fully, then remove everything at once."},
        {"id": "order", "at": "09:30", "who": "Marcus Bell, Ironbark",
         "text": "For tonight's window - what order do we do things in?",
         "opts": [("Block C2 first, then accounts and credentials, then rebuild hosts, then watch",
                   2, "Cutting C2 first means the implants can't be told to do anything while the rest happens."),
                  ("Rebuild the infected hosts first, then block the C2 domains next week", 0, "While the hosts are being rebuilt, the others are still talking to C2 - and see it happening."),
                  ("Reset all 400 passwords in the company first, then decide the rest", 1, "It's not wrong, but 400 resets in one night swamp the service desk, and the implants are still running.")],
         "why": "Cut the attacker's command channel, then their access, then their footholds - and then watch."},
        {"id": "krbtgt", "at": "10:00", "who": "Marcus Bell, Ironbark",
         "text": "svc_backup is in Backup Operators. That group can back up a domain controller - including the database that holds every password hash, krbtgt's too. "
                 "We have no proof they did it, and no proof they didn't. What about krbtgt?",
         "opts": [("Reset krbtgt twice, about 10 hours apart, with IT warned first", 2,
                   "First reset at 22:30 tonight, second at 08:30 tomorrow. Any golden ticket they might have dies with it."),
                  ("Reset krbtgt once, tonight - a single reset is enough", 1, "One reset invalidates half the problem. The previous key still works until a second reset."),
                  ("Leave krbtgt alone - there's no evidence its hash was taken", 0, "If they did take the hashes, they can forge a ticket for any account, any time, for years.")],
         "why": "krbtgt keeps its previous key, so it takes two resets - spaced out so replication and live tickets settle - to invalidate forged tickets."},
        {"id": "portal", "at": "10:40", "who": "Priya Shah, General Counsel",
         "text": "The portal scraping exposed about 990 shipments belonging to five customers - consignees, contents, driver phone numbers. Calcasieu Freight is "
                 "already asking us if we're the source. What do we tell them?",
         "opts": [("Legal leads a prompt, factual disclosure to the five affected customers", 2,
                   "Calcasieu's CISO thanks Kestrel for being straight with them. Two other customers ask for the IOC list."),
                  ("Say nothing to anyone until each customer contacts us directly", 0, "Calcasieu finds out from the ISAC a week later that it was Kestrel. The account is lost."),
                  ("Post a public statement about the breach on Kestrel's website today", 1, "Public before the customers hear it privately - and before Legal has checked the facts.")],
         "why": "Affected customers should hear it from you, accurately, with Legal deciding what's said."},
        {"id": "insurer", "at": "11:15", "who": "Tom Weller, CFO",
         "text": "Do we need to tell Coastline Mutual - our cyber insurer - about any of this yet?",
         "opts": [("Yes - the policy needs prompt notice of a suspected incident: today", 2,
                   "Coastline opens a claim. Ironbark's fees from here on are covered."),
                  ("Not yet - only if this turns into ransomware or a ransom demand", 0, "Late notice is a classic reason for a claim to be denied."),
                  ("Let Ironbark notify them when Ironbark sends its first invoice", 1, "Ironbark can help, but the notice obligation is Kestrel's.")],
         "why": "Insurance policies have notice clauses - miss them and coverage can be refused."},
    ]
    if F.get("a3_exfil"):
        out.append({"id": "ap", "at": "11:40", "who": "Priya Shah, General Counsel",
                    "text": "Forensics confirms October's AP spreadsheets left the building - including our vendors' bank account details. What do we do?",
                    "opts": [("Legal assesses duties; Finance phones each vendor on a known number and freezes bank changes", 2,
                              "Two vendors had already received a convincing e-mail asking Kestrel's AP team to 'update' their details. Both were stopped."),
                             ("E-mail every vendor on the list a warning from the AP team's shared mailbox today", 1, "Better than nothing - but it's the channel the attacker has been reading."),
                             ("No action needed - it was Kestrel's data that was taken, not the vendors' accounts", 0, "Ten days later a vendor's payment of $84,000 goes to an account in someone else's name.")],
                    "why": "Stolen bank details mean invoice fraud next. Warn on a trusted channel and lock down changes."})
    if F.get("a2_vished"):
        out.append({"id": "greg", "at": "12:05", "who": "Dana Okafor, CISO",
                    "text": "Greg Hollis's account was used by the attacker for a week after the vishing call. The analyst who reset it is in tears. How do we handle it?",
                    "opts": [("No blame: review it together, build callback checks into the tooling, train on it", 2,
                              "The service desk gets a 'verify by callback' button that dials the directory number. Two more vishing calls are caught in November."),
                             ("Give the analyst a written warning so the team takes verification seriously", 0, "The service desk stops reporting near-misses."),
                             ("Leave it - the account is fixed now, so there's nothing more to do", 1, "Nothing changes, so the next caller has the same chance.")],
                    "why": "Blameless reviews fix the process; blame hides the next mistake."})
    return out


INTRO = ("Thursday 15 October, 09:00. The eviction planning meeting. Everything found so far is on the screen: Kerberoasting, svc_backup, the TideSync tasks, "
         f"{W.ROGUE}, the portal scraping. Messages will come in during the meeting. Each needs a decision.")
REPORT = [F_area("summary", "The eviction plan, in a few sentences, for the record", "When, in what order, what about krbtgt, who's being told.", 5)]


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
    items.append(g_keywords("The plan's summary", (st.get("answers") or {}).get("summary"),
                            [["window", "tonight", "one go", "at once"], ["c2", "block"], ["krbtgt"], ["customer", "insurer", "legal", "notif"]], 10, ""))
    ch = st.get("chosen", {})
    g = {i["id"]: i["opts"][ch[i["id"]]][1] for i in inj if i["id"] in ch}
    return items, {"b7_coordinated": g.get("timing") == 2 and g.get("order", 0) >= 1, "b7_krbtgt": g.get("krbtgt") == 2, "b7_notified": g.get("portal") == 2,
                   "b7_tipped": g.get("timing") == 0}


def consequences(F):
    if F.get("b7_tipped"):
        return ["The piecemeal clean-up tipped BRACKISH TIDE off. They switched C2 before the window - the SOC will have to look harder tomorrow."]
    return ["The eviction ran at 22:00 Thursday, in the order you set. At 23:40 the last infected host came back from its rebuild.",
            "Tomorrow the SOC checks whether it worked."]


def story(F):
    return ["The eviction was " + ("planned and run in one window." if F.get("b7_coordinated") else "started piecemeal - and the attacker noticed.")]
