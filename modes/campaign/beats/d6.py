"""Act 4, beat 34 - Clean Room (disaster recovery, form). The order systems come back in, and what has to be true before each one is
reconnected. Restoring the attackers along with the data is the classic mistake: if their foothold predates the restore point (an Act 2
leftover), the images carry it. Reads d2_scope, the entry route, d5_rpo_hours. Sets d6_clean."""
from .. import world as W
from ..util import F_head, F_select, F_checks, F_radio, F_area, g_eq, g_checks, g_keywords

META = {"id": "d6", "n": 34, "title": "Clean Room", "desk": "form", "where": "Disaster recovery", "clock": "Fri 6 Nov · 08:00 CST",
        "from": "Mike Tran, IT Operations", "role": "Recovery lead",
        "brief": "The restore points are chosen. The Dallas recovery site has power and an isolated network ready. Mike needs the order systems come back in, "
                 "and the checks each one must pass before it touches anything else - because putting the attackers back on the network with the data "
                 "would be the worst way to end the week.",
        "objectives": ["Put the systems in the order they come back", "Decide what's checked before anything is reconnected",
                       "Deal with the stolen domain database", "Write the recovery runbook summary"]}
SYSTEMS = [("o_ad", "Active Directory (DC01, DC02) with DNS"), ("o_sql", "SQL01 - RouteMaster's database"), ("o_app", "APP01 - RouteMaster itself"),
           ("o_fs", "FS01 - file shares"), ("o_portal", "The customer portal"), ("o_hr", "The HR system")]
POS = ["1st", "2nd", "3rd", "4th", "5th", "6th"]
RIGHT = {"o_ad": "1st", "o_sql": "2nd", "o_app": "3rd", "o_fs": "4th", "o_portal": "5th", "o_hr": "6th"}
CHECKS = [("isolated", "Restore into the isolated recovery network first, not production"),
          ("sweep", "Sweep every restored image for persistence (tasks, Run keys, accounts)"),
          ("patch", "Patch restored systems before they're reconnected"), ("creds", "Reset every privileged password, and krbtgt twice, before trusting the domain"),
          ("edr", "Have EDR running on each one before it joins the network"), ("fast", "Reconnect each one the moment it boots, to get dispatch back sooner"),
          ("trust", "Trust the restored images - they were all taken before the attack started")]
NTDS = ["Every account's password must be treated as stolen: reset them all, privileged first, and krbtgt twice",
        "Only Domain Admins need new passwords, because only their hashes are worth anything",
        "Nothing - the domain controllers are restored from before the attack, so the hashes are old",
        "Delete every account and recreate them all, so that none of the stolen hashes match"]


def facts(F):
    kind, who, text = W.entry(F)
    rows = [["Restore points", f"Chosen (RouteMaster's data {F.get('d5_rpo_hours', '?')} hours behind)"],
            ["Way in", text], ["Domain database", "Copied by the attackers (ntdsutil on DC02)" if F.get("d2_scope") == "wide" else "Not touched"]]
    if kind == "residual":
        rows.append(["Ironbark's note", f"The TideSync loader has been on {who} since October - long before any restore point."])
    return {"title": "What the recovery has to account for", "kind": "table", "cols": ["Item", "Detail"], "rows": rows}


DEPS = {"title": "Dependencies (from the DR plan)", "kind": "table", "cols": ["System", "Needs"], "rows": [
    ["Active Directory + DNS", "Nothing - everything else needs it"], ["SQL01", "Active Directory (service accounts, DNS)"], ["APP01 (RouteMaster)", "SQL01, Active Directory"],
    ["FS01", "Active Directory"], ["Customer portal", "APP01 (shipment data), Active Directory"], ["HR system", "Active Directory; RTO 1 week"]]}
FIELDS = ([F_head("1. The order")] + [F_select(k, t, POS, keep_order=True) for k, t in SYSTEMS] +
          [F_head("2. Before anything is reconnected"), F_checks("checks", "Which checks are part of the runbook? (Select all that apply)", CHECKS),
           F_head("3. The domain"), F_radio("ntds", "What about the passwords?", NTDS),
           F_area("summary", "Runbook summary for the recovery team", "Order, checks, passwords.", 4)])
KEYS = {f["id"] for f in FIELDS if f.get("id")}


def view(st, F, d):
    return {"docs": [facts(F), DEPS], "report": {"fields": FIELDS, "values": st.get("answers") or {}, "submit": "Approve the runbook"}}


def act(st, op, body, F, d):
    if op == "answers":
        st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k in KEYS}
        return {"ok": True}
    raise ValueError("Unknown action.")


def grade(st, F):
    a = st.get("answers") or {}
    ok = sum(1 for k, _t in SYSTEMS if a.get(k) == RIGHT[k])
    ch = set(a.get("checks") or [])
    items = [("The order", round(30 * ok / len(SYSTEMS), 1), 30, "Dependencies first: AD, then the database, then the app on it; then by RTO."),
             g_checks("The checks", a.get("checks"), ["isolated", "sweep", "patch", "creds", "edr"], [c[0] for c in CHECKS], 30,
                      "Restored images can carry the attacker's foothold - " + ("and here they do: the loader predates every restore point."
                                                                               if W.entry(F)[0] == "residual" else "check before trusting them.")),
             g_eq("The passwords", a.get("ntds"), NTDS[0], 20, "With the domain database stolen, every hash is in the attackers' hands." if F.get("d2_scope") == "wide"
                  else "Even without the database copied, they worked as a domain account - assume credentials are known."),
             g_keywords("Runbook summary", a.get("summary"), [["active directory", "ad ", "dc"], ["isolat", "clean"], ["sweep", "persist"], ["krbtgt", "password"]], 20, "")]
    return items, {"d6_clean": {"isolated", "sweep", "creds"} <= ch}


def consequences(F):
    if not F.get("d6_clean") and W.entry(F)[0] == "residual":
        return ["The restored servers came back with the TideSync task still on them. It called home at 04:00 Saturday."]
    return ["Active Directory is back at 14:00 Friday, RouteMaster at 21:30. Every restored image was swept before it touched the network."]


def story(F):
    return ["Kestrel rebuilt in a clean room" + (", checking every image first." if F.get("d6_clean") else " - but skipped checks.")]
