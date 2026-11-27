"""Act 1, beat 8 - Emergency Change (vulnerability and change management). A KEV-listed hole in Kestrel's SSL VPN, BRACKISH TIDE probing VPNs,
and a change process that meets on Thursdays. Sets: a6_fast (patched today), a6_mitigated (workaround first), a6_hunt (checks the logs afterwards)."""
from .. import world as W
from ..util import F_head, F_select, F_checks, F_area, F_radio, g_eq, g_checks, g_keywords

META = {"id": "a6", "n": 8, "title": "Emergency Change", "desk": "form", "where": "Vulnerability management", "clock": "Wed 7 Oct · 08:30 CDT",
        "from": "Mike Tran, IT Operations Manager", "role": "Vulnerability analyst",
        "brief": "Overnight, CISA added a Tessera SecureGate VPN flaw to its Known Exploited Vulnerabilities catalog - and the ISAC says BRACKISH TIDE scans for "
                 "exposed VPNs. Kestrel runs SecureGate. Mike Tran wants a change request on his desk this morning: what to patch, how fast, how safely.",
        "objectives": ["Work out which appliances are affected", "Decide how urgent this is - and why", "Protect the VPN until it's patched", "Pick the change type and window",
                       "Get the right approvals", "Plan the rollback and the checks afterwards"]}
CVE = "CVE-2026-41188"
APPL = [("hou", "SG-HOU-01 - Houston HQ, internet-facing, SecureGate 9.2.3, ~340 users"),
        ("gal", "SG-GAL-01 - Galveston warehouse, internet-facing, SecureGate 9.2.5"),
        ("bmt", "SG-BMT-01 - Beaumont depot, internal only (site-to-site), SecureGate 9.2.1, web portal disabled"),
        ("lab", "SG-LAB-01 - IT test lab, not reachable from the internet, SecureGate 9.1.0")]
WHY = [("kev", "It's on CISA's KEV list - it's being exploited in the wild"), ("epss", "EPSS 0.94: very likely to be exploited in the next 30 days"),
       ("cvss", "CVSS 9.8: network, no authentication, no user interaction"), ("exposed", "SG-HOU-01 is on the internet"),
       ("actor", "The ISAC says BRACKISH TIDE scans for exposed VPNs"), ("vendor_opt", "The vendor marks the 9.2.4 update as optional, not required"),
       ("users", "Only 340 of Kestrel's staff use the VPN on a normal day")]
WHY_OK = {"kev", "epss", "cvss", "exposed", "actor"}
MITIG = ["Disable the Clientless Access web portal now (the vendor's workaround)", "Turn the whole VPN off for all 340 users until it's patched",
         "Block TCP 443 to the appliance at the firewall, from everywhere", "Nothing yet - the patch is going in soon, so wait for it"]
TYPES = ["Standard change (pre-approved)", "Normal change - next CAB on Thursday", "Emergency change - emergency CAB (ECAB)"]
WINDOWS = ["Today 12:00-12:30 CDT, at the lunchtime dip, users told by 10:00", "Right now, this minute, without telling the users first",
           "Thursday evening 19:00-21:00, after the normal CAB approves it", "Any time before 27 October - CISA's due date for agencies"]
APPROVERS = [("ciso", "Dana Okafor - CISO"), ("itops", "Mike Tran - IT Operations Manager"), ("owner", "Dale Kim - Director of Operations (owns remote access)"),
             ("cfo", "Tom Weller - Chief Financial Officer (signs off budgets)"), ("hr", "Carla Mills - HR Director (staff communications)"),
             ("vendor", "Tessera Networks support (the VPN vendor's helpdesk)")]
APPR_OK = {"ciso", "itops", "owner"}
AFTER = [("ver", "Confirm SG-HOU-01 reports version 9.2.5"), ("login", "Test a VPN login from outside the network"),
         ("scan", f"Re-scan SG-HOU-01 for {CVE}"), ("logs", "Check the VPN's logs for signs it was attacked before the patch"),
         ("close", "Close the change as soon as the install finishes")]
AFTER_OK = {"ver", "login", "scan", "logs"}
FIELDS = [F_head("1. Scope"), F_checks("appl", "Which appliances need the update? (Select all that apply)", APPL),
          F_head("2. Urgency"), F_checks("why", "Which facts justify treating this as urgent? (Select all that apply)", WHY),
          F_radio("mitig", "What do you do with SG-HOU-01 right now, before the patch goes in?", MITIG),
          F_head("3. The change"), F_select("type", "Change type", TYPES), F_select("window", "When", WINDOWS),
          F_checks("approvers", "Who approves it? (Select all that apply)", APPROVERS),
          F_area("backout", "Backout plan - if the update breaks the VPN, how do you get back?", "", 4),
          F_checks("after", "After the update, before you close the change (Select all that apply)", AFTER)]
KEYS = {f["id"] for f in FIELDS if f.get("id")}
DOCS = [
    {"title": f"CISA Known Exploited Vulnerabilities - added 2026-10-06", "kind": "table", "cols": ["Field", "Value"], "rows": [
        ["CVE", CVE], ["Vendor / product", "Tessera Networks SecureGate SSL VPN"], ["Name", "SecureGate path traversal leading to remote code execution"],
        ["Required action", "Apply the vendor update, or discontinue the product if updates are unavailable"], ["Due date (federal agencies)", "2026-10-27"],
        ["Known ransomware use", "Known"]]},
    {"title": "Tessera Networks advisory TSA-2026-017", "kind": "text", "text":
        f"{CVE}: a path traversal in SecureGate's Clientless Access web portal lets an unauthenticated attacker read configuration files and run commands "
        "on the appliance.\n\nCVSS v3.1: 9.8 Critical (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H). EPSS: 0.94 (99th percentile).\n\n"
        "Affected: SecureGate 9.0.0 to 9.2.4 with the Clientless Access portal enabled. Fixed in 9.2.5. Versions before 9.0 are not affected.\n\n"
        "Workaround until you can update: disable Clientless Access (System > Portal > Clientless: Off). Tunnel-mode VPN keeps working.\n\n"
        "The update takes about 15 minutes, including a reboot. Take a configuration backup first."},
    {"title": "Kestrel remote-access inventory", "kind": "table", "cols": ["Appliance", "Where", "Exposure", "Version", "Clientless portal"], "rows": [
        ["SG-HOU-01", "Houston HQ", "Internet", "9.2.3", "On"], ["SG-GAL-01", "Galveston", "Internet", "9.2.5", "On"],
        ["SG-BMT-01", "Beaumont", "Internal (site-to-site)", "9.2.1", "Off"], ["SG-LAB-01", "IT lab", "Internal", "9.1.0", "On"]]},
    {"title": "Kestrel change policy (extract)", "kind": "text", "text":
        "Normal changes go to the Change Advisory Board, which meets on Thursdays. Emergency changes - for active security threats or outages - go to the "
        "Emergency CAB: the CISO, the IT Operations Manager and the business owner of the affected service, who can approve by Teams at any time. Every change "
        "needs a backout plan and post-change verification.\n\nPatch SLA: critical vulnerabilities on internet-facing systems that are known to be exploited "
        "(KEV) - 48 hours. Other critical - 15 days."},
]


def view(st, F, d):
    return {"docs": DOCS, "report": {"fields": FIELDS, "values": st.get("answers") or {}, "submit": "Submit the change request"}}


def act(st, op, body, F, d):
    if op == "answers":
        st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k in KEYS}
        return {"ok": True}
    raise ValueError("Unknown action.")


def grade(st, F):
    a = st.get("answers") or {}
    items = [g_checks("Appliances in scope", a.get("appl"), {"hou", "lab"}, [x[0] for x in APPL], 12,
                      "SG-HOU-01 (9.2.3, portal on) and SG-LAB-01 (9.1.0, portal on) are affected. SG-GAL-01 is already on 9.2.5; SG-BMT-01 has the portal off and "
                      "is internal. The lab box isn't exposed, so it can follow the next normal change."),
             g_checks("Why it's urgent", a.get("why"), WHY_OK, [x[0] for x in WHY], 12, "KEV + high EPSS + critical CVSS + internet exposure + an actor who scans for it. "
                      "Vendor labels and user counts don't change the risk."),
             g_eq("Until the patch is in", a.get("mitig"), MITIG[0], 12, "The vendor's workaround closes the hole and keeps tunnel-mode VPN running."),
             g_eq("Change type", a.get("type"), TYPES[2], 12, "An actively exploited, internet-facing hole is exactly what the emergency process is for."),
             g_eq("Window", a.get("window"), WINDOWS[0], 12, "Inside the 48-hour SLA, during the lowest use, with users warned."),
             g_checks("Approvers", a.get("approvers"), APPR_OK, [x[0] for x in APPROVERS], 10, "The ECAB: CISO, IT Operations Manager and the service's business owner."),
             g_keywords("Backout plan", a.get("backout"), [["backup", "export", "snapshot"], ["roll back", "rollback", "revert", "restore", "previous", "9.2.3"]], 10,
                        "Back up the configuration first; if the update fails, restore 9.2.3 and the saved configuration (with the workaround still on)."),
             g_checks("Checks after the update", a.get("after"), AFTER_OK, [x[0] for x in AFTER], 20,
                      "Verify the version, test it works, re-scan, and look back at the logs - patching closes the door but doesn't tell you if someone came in first.")]
    fast = a.get("type") == TYPES[2] and a.get("window") in (WINDOWS[0], WINDOWS[1])
    return items, {"a6_fast": fast, "a6_mitigated": a.get("mitig") == MITIG[0], "a6_hunt": "logs" in (a.get("after") or []),
                   "a6_outage": a.get("mitig") == MITIG[1] or a.get("window") == WINDOWS[1]}


def consequences(F):
    out = []
    if F.get("a6_mitigated"):
        out.append("Clientless Access went off at 08:52. The exploit path was closed within half an hour of your request.")
    if F.get("a6_fast"):
        out.append("SG-HOU-01 was on 9.2.5 by 12:30.")
    elif not F.get("a6_mitigated"):
        out.append("SG-HOU-01 stays on 9.2.3, portal on, until Thursday evening. That's a long time for a KEV-listed hole on the internet.")
    if F.get("a6_outage"):
        out.append("Remote dispatchers and drivers lost the VPN without warning. Dale Kim is not happy.")
    if F.get("a6_hunt"):
        out.append("The change includes a look back through the VPN's logs. The SOC picks that up tomorrow morning.")
    return out


def story(F):
    s = "The VPN hole was " + ("worked around within the hour and " if F.get("a6_mitigated") else "") + ("patched the same day." if F.get("a6_fast") else "left until Thursday.")
    return [s]
