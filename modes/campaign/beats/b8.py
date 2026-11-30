"""Act 2, beat 18 - All Clear? (SOC, post-eviction validation). The morning after the eviction: did it work? What's left depends on the whole
act - hosts the sweep missed, a tipped-off attacker's new C2, an un-rebuilt VPN appliance's web shell, Greg's account, the rogue account.
Distractors: IT's own clean-up script, the label printer's RC4 tickets. Sets b8_clear, b8_left (residuals not fixed)."""
import random

from .. import world as W
from ..util import F_text, F_checks, F_radio, F_area, raw, g_eq, g_checks, g_keywords, norm
from . import soc
from .b2 import sweep_truth
from .a7 import SHELL

META = {"id": "b8", "n": 18, "title": "All Clear?", "desk": "soc", "where": "SOC - eviction validation", "clock": "Fri 16 Oct · 09:00 CDT",
        "from": "Dana Okafor, CISO", "role": "SOC analyst",
        "brief": "The eviction ran last night: C2 blocked, accounts reset, the infected hosts rebuilt. The last one came back at 23:40. Dana wants to tell "
                 "the board it's over - but not until you've checked the last nine hours. Anything still talking, logging on or calling home?",
        "objectives": ["Check for C2 traffic after the eviction finished", "Look for any new command-and-control", "Check the attacker's accounts are dead",
                       "Check the VPN appliance", "Fix what's left", "Tell Dana whether she can say 'all clear'"]}
NOW = W.cdt(W.FRI2, "09:00")
DONE = W.cdt(W.THU2, "23:40")
C2C_DOMAIN, C2C_IP = "edge-telemetry.example", "203.0.113.97"
NEW_HOST = ("KST-FIN-031", "10.10.30.31")
IPS = {"FS01": "10.10.1.20", "KST-FIN-022": W.FIN022[1], "KST-FLT-031": "10.10.60.31", "BKP01": W.BKP[1], NEW_HOST[0]: NEW_HOST[1]}
HOST_OPTS = ["FS01", "KST-FIN-022", "KST-FLT-031", "BKP01", NEW_HOST[0]]


def residuals(F):
    """What the eviction left behind, from everything the player did in Acts 1-2."""
    found = set(F.get("b2_found") or [])
    r = {"missed": [h for h in sweep_truth(F) if h not in found], "tipped": bool(F.get("b7_tipped")),
         "webshell": bool(F.get("a7_webshell")) and not F.get("a7_rebuilt"),
         "ghollis": bool(F.get("a2_vished")) and not F.get("b3_ghollis_fixed"),
         "rogue": not F.get("b3_rogue_off") and not F.get("b1_rogue_disabled")}
    r["beaconing"] = r["missed"] + ([NEW_HOST[0]] if r["tipped"] else [])
    return r


def events(F):
    R = residuals(F)
    rng = random.Random(1016)
    t0 = NOW - 86400
    ev = []

    def add(**kw):
        ev.append(kw)
    # before and during the eviction, the known infected hosts still beacon (blocked since Monday if b1 blocked it)
    blocked = bool(F.get("b1_c2_blocked"))
    stop = {"FS01": W.cdt(W.THU2, "22:41"), "KST-FIN-022": W.cdt(W.THU2, "22:12"), "KST-FLT-031": W.cdt(W.THU2, "23:38")}
    for h in sweep_truth(F):
        end = NOW if h in R["missed"] else stop.get(h, W.cdt(W.THU2, "22:30"))
        t = t0 + rng.randint(0, 3 * 3600)
        while t < end:
            add(_time=t, index="proxy", sourcetype="proxy", host=h, src_ip=IPS[h], dest_host=W.C2B_DOMAIN, dest_ip=W.C2B_IP, dest_port=443, method="CONNECT",
                action="blocked" if blocked or t > W.cdt(W.THU2, "22:00") else "allowed", bytes_out=0 if blocked else 412, user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64)")
            t += 4 * 3600 + rng.randint(-60, 60)
    if R["tipped"]:     # they saw the piecemeal clean-up and moved to a new host and a new domain before the window
        add(_time=W.cdt(W.THU2, "11:02", 17), index="wineventlog", sourcetype="WinEventLog:Security", host=NEW_HOST[0], EventCode=4698, Account_Name="svc_backup",
            Task_Name="\\Microsoft\\Windows\\WDI\\SrumSync", Task_Command="rundll32.exe C:\\ProgramData\\Wdi\\srum.dll,Start", Trigger="every 2 hours")
        t = W.cdt(W.THU2, "11:05")
        while t < NOW:
            add(_time=t, index="proxy", sourcetype="proxy", host=NEW_HOST[0], src_ip=NEW_HOST[1], dest_host=C2C_DOMAIN, dest_ip=C2C_IP, dest_port=443, method="CONNECT",
                action="allowed", bytes_out=rng.randint(380, 520), user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64)")
            t += 2 * 3600 + rng.randint(-60, 60)
    if R["webshell"]:
        for k in range(8):
            add(_time=W.cdt(W.THU2, "13:20") + k * 7 * 3600 // 3, index="sgweb", sourcetype="securegate:web", appliance="SG-HOU-01", src_ip="203.0.113.150", method="POST",
                uri=SHELL, status=200, bytes=rng.randint(200, 3000), user_agent="Mozilla/5.0")
    if R["ghollis"]:
        add(_time=W.cdt(W.FRI2, "02:47", 3), index="vpn", sourcetype="securegate:auth", appliance="SG-HOU-01", user="ghollis", src_ip=W.GHOLLIS_IP, profile="Standard-MFA",
            result="success", reason="MFA approved (registered device)")
    if R["rogue"]:
        add(_time=W.cdt(W.FRI2, "03:05", 40), index="wineventlog", sourcetype="WinEventLog:Security", host="FS01", EventCode=4624, Account_Name=W.ROGUE, Logon_Type=10,
            Source_Network_Address="10.200.0.61", Workstation_Name="")
    # the eviction itself: IT's clean-up script on each host (a distractor - it mentions TideSync because it removes it)
    for k, h in enumerate(sorted(set(sweep_truth(F)) - set(R["missed"]))):
        add(_time=W.cdt(W.THU2, "22:05") + k * 300, index="wineventlog", sourcetype="WinEventLog:PowerShell", host=h, EventCode=4104, Account_Name="adm_mtran",
            ScriptBlock="Unregister-ScheduledTask -TaskName 'Update' -TaskPath '\\Microsoft\\Windows\\TideSync\\' -Confirm:$false; "
                        "Remove-Item C:\\ProgramData\\TideSync -Recurse -Force  # Remove-TideSync.ps1 (change CHG-2210)")
    for when in ("22:30", "08:30"):     # krbtgt resets, if the meeting decided on them
        if F.get("b7_krbtgt") and (when == "22:30" or NOW > W.cdt(W.FRI2, "08:30")):
            add(_time=W.cdt(W.THU2 if when == "22:30" else W.FRI2, when), index="wineventlog", sourcetype="WinEventLog:Security", host="DC01", EventCode=4724,
                Account_Name="adm_mtran", Target_Account="krbtgt")
    t = t0
    while t < NOW:     # the label printer's RC4 tickets, as always
        add(_time=t, index="wineventlog", sourcetype="WinEventLog:Security", host="DC01", EventCode=4769, Account_Name="svc_print", Service_Name="svc_print",
            Client_Address="10.10.50.9", Ticket_Encryption_Type="0x17", Result="0x0")
        t += 4 * 3600 + rng.randint(-200, 200)
    users = ["rdelgado", "mtorres", "jnguyen", "aharris", "cmills", "bfoster", "lortega", "dwashington", "tweller", "kpham"]
    for _ in range(380):
        u = rng.choice(users)
        add(_time=t0 + rng.randint(0, 86400), index="proxy", sourcetype="proxy", host=W.PEOPLE.get(u, ("", "", "", "KST-HR-008"))[3], src_ip=f"10.10.{rng.choice([20, 30, 40, 70, 80])}.{rng.randint(5, 90)}",
            dest_host=rng.choice(["outlook.office.example", "kestrel.sharepoint.example", "update.example", "maps.example", "weather.example"]),
            dest_ip=f"198.51.100.{rng.randint(150, 199)}", dest_port=443, method="CONNECT", action="allowed", bytes_out=rng.randint(300, 9000), user_agent="Mozilla/5.0")
    for _ in range(140):
        u = rng.choice(users)
        add(_time=t0 + rng.randint(0, 86400), index="vpn", sourcetype="securegate:auth", appliance="SG-HOU-01", user=u, src_ip=f"198.51.100.{rng.randint(30, 90)}",
            profile="Standard-MFA", result="success", reason="MFA approved (registered device)")
    for _ in range(200):
        u = rng.choice(users)
        add(_time=t0 + rng.randint(0, 86400), index="wineventlog", sourcetype="WinEventLog:Security", host=rng.choice(["FS01", "APP01", "SQL01"]), EventCode=4624,
            Account_Name=u, Logon_Type=3, Source_Network_Address=f"10.10.{rng.choice([20, 30, 40])}.{rng.randint(5, 90)}", Workstation_Name="")
    for _ in range(60):
        add(_time=t0 + rng.randint(0, 86400), index="sgweb", sourcetype="securegate:web", appliance="SG-HOU-01", src_ip=f"198.51.100.{rng.randint(30, 90)}", method="GET",
            uri=rng.choice(["/remote/login", "/remote/portal", "/remote/logout"]), status=200, bytes=rng.randint(900, 6000), user_agent="Mozilla/5.0")
    for e in ev:
        raw(e)
    ev.sort(key=lambda e: e["_time"])
    return ev


_EV = {}


def ev_cached(F):
    R = residuals(F)
    k = (tuple(R["missed"]), R["tipped"], R["webshell"], R["ghollis"], R["rogue"], bool(F.get("b1_c2_blocked")), bool(F.get("b7_krbtgt")),
         tuple(sweep_truth(F)))
    if k not in _EV:
        _EV[k] = events(F)
    return _EV[k]


INTEL = {W.C2B_DOMAIN: ("BRACKISH TIDE", "TLP:AMBER", f"{W.ISAC}, bulletin GCML-2026-123", "TideSync's fallback C2, used by its scheduled tasks."),
         C2C_DOMAIN: ("BRACKISH TIDE", "TLP:AMBER", f"{W.ISAC}, bulletin GCML-2026-131", "New TideSync C2, first seen 15 Oct at two other ISAC members - used when operators "
                                                                                       "suspect they've been found."),
         C2C_IP: ("BRACKISH TIDE", "TLP:AMBER", f"{W.ISAC}, bulletin GCML-2026-131", f"Hosts {C2C_DOMAIN}.")}
ACTIONS = [
    ("rebuild_missed", "Isolate and rebuild every host still calling home", "EDR isolates them now; IT re-images them this morning."),
    ("block_new", "Block any new C2 domain you found at the proxy and firewall", "The proxy and firewall drop the new domain and its IP."),
    ("rebuild_vpn", "Take SG-HOU-01 offline and rebuild it from clean firmware", "Remote staff use the Beaumont appliance for the day."),
    ("ghollis", "Reset ghollis again, revoke his sessions and re-register his MFA in person", "Greg comes to the office with ID."),
    ("rogue", f"Disable {W.ROGUE}", "The account stops working; it stays in the directory as evidence."),
    ("monitor", "Put the network on 30 days of heightened monitoring for BRACKISH TIDE's indicators and TTPs", "New detections go in; Nadia's team gets a daily hunt slot."),
    ("disable_print", "Disable svc_print - it's still getting RC4 tickets", "Warehouse labels stop printing."),
    ("clear", "Tell Dana it's all clear - close the incident", "Dana tells the board at 10:00."),
]
OPEN_OPTS = [("webshell", "The web shell on SG-HOU-01 is still being used"), ("ghollis", "ghollis is still being used by someone else"),
             ("rogue", f"{W.ROGUE} still works"), ("newc2", "A host is calling a NEW command-and-control domain"),
             ("script", "adm_mtran ran PowerShell mentioning TideSync on several hosts"), ("rc4", "svc_print is still getting RC4 tickets")]
VERDICT = ["Not yet - there's still attacker activity, so the incident stays open until it's fixed and checked again",
           "Yes - nothing after 23:40 is attacker activity; close it, with heightened monitoring"]
REPORT = [
    F_checks("hosts", "Which hosts were still trying to reach command-and-control after the eviction finished (23:40)? (Select all; none if none)",
             [(h, h) for h in HOST_OPTS] + [("none", "None")]),
    F_text("newc2", "A new command-and-control domain, if you found one", "domain, or 'none'"),
    F_checks("open", "What else is still open? (Select all that apply)", OPEN_OPTS + [("nothing", "Nothing")]),
    F_radio("verdict", "Can Dana say 'all clear' this morning?", VERDICT),
    F_radio("why_monitor", "Even when the checks are clean, why keep heightened monitoring for weeks?",
            ["Persistence nobody found, or stolen logins - watching catches a return",
             "Because the cyber insurer pays for it, so it costs Kestrel nothing extra",
             "To use up the SIEM license's spare capacity before the renewal date",
             "It isn't needed - once the eviction is checked, the incident is over"]),
    F_area("summary", "Your note to Dana", "What you checked, what's left, and whether she can call it.", 5),
]
KEYS = {f["id"] for f in REPORT}


def _open_truth(R):
    return [k for k, ok in (("webshell", R["webshell"]), ("ghollis", R["ghollis"]), ("rogue", R["rogue"]), ("newc2", R["tipped"])) if ok] or ["nothing"]


def _needed(R):
    n = ["monitor"] + (["rebuild_missed"] if R["beaconing"] else []) + (["block_new"] if R["tipped"] else []) + (["rebuild_vpn"] if R["webshell"] else [])
    return n + (["ghollis"] if R["ghollis"] else []) + (["rogue"] if R["rogue"] else []) + (["clear"] if _clean(R) else [])


def _clean(R):
    return not R["beaconing"] and _open_truth(R) == ["nothing"]


def view(st, F, d):
    a = {"id": "VAL-2026-002", "title": "Post-eviction validation - BRACKISH TIDE", "severity": "High", "time": NOW, "rule": "Validation (no alert)", "user": "-",
         "detail": "The eviction window ran Thursday 22:00-23:40. Everything after 23:40 should be clean. Check C2 traffic, the attacker's accounts, "
                   "the VPN appliance and anything new."}
    idx = "index=proxy (web egress) · index=wineventlog (Security + PowerShell) · index=vpn (VPN logons) · index=sgweb (VPN appliance web log)"
    return soc.desk(st, a, [["Eviction finished", "Thu 15 Oct 23:40 CDT"], ["Known C2", f"{W.C2_DOMAIN}, {W.C2B_DOMAIN} (both blocked)"], ["Log sources", idx]],
                    {"title": "Eviction run sheet (Thursday night)", "text": "What was done in the window:", "rows": [
                        ["22:00", "C2 domains and IPs blocked at proxy and firewall"], ["22:05", "Remove-TideSync.ps1 run on the hosts from the sweep (CHG-2210)"],
                        ["22:10-23:40", "Hosts from the sweep isolated and re-imaged"], ["22:30", "Accounts from the directory clean-up reset"
                                                                                          + (", krbtgt reset (1 of 2)" if F.get("b7_krbtgt") else "")]]},
                    idx, "index=proxy action=blocked", ACTIONS, REPORT, hint="index=proxy dest_host=*telemetry* | stats count latest(_time) by host dest_host action")


def _outcome(a):
    return {"rebuild_missed": "The hosts still calling home are isolated; IT re-images them by noon.", "block_new": f"{C2C_DOMAIN} and {C2C_IP} blocked.",
            "rebuild_vpn": "SG-HOU-01 is rebuilt from vendor firmware with a fresh configuration by 14:00.", "ghollis": "Greg's account is reset, sessions revoked, MFA re-registered at the desk.",
            "rogue": f"{W.ROGUE} disabled.", "monitor": "Heightened monitoring is on for 30 days.", "disable_print": "svc_print disabled. The warehouse can't print labels.",
            "clear": "Dana tells the board the incident is closed."}[a]


def act(st, op, body, F, d):
    return soc.act(st, op, body, lambda: ev_cached(F), NOW, INTEL, ACTIONS, _outcome, KEYS)


def grade(st, F):
    R = residuals(F)
    a = st.get("answers") or {}
    acts = set(st.get("actions") or [])
    beac = R["beaconing"] or ["none"]
    newc2 = norm(a.get("newc2"))
    items = [g_checks("Hosts still calling home", a.get("hosts"), beac, HOST_OPTS + ["none"], 18,
                      ("Still calling home after 23:40: " + ", ".join(R["beaconing"]) + ".") if R["beaconing"] else "No C2 traffic after 23:40."),
             g_eq("New C2", newc2 if newc2 else "", C2C_DOMAIN if R["tipped"] else "none", 8,
                  f"{C2C_DOMAIN} from {NEW_HOST[0]} every 2 hours since Thursday 11:05 - after the piecemeal clean-up tipped them off." if R["tipped"] else "No new C2.",
                  alts=[] if R["tipped"] else ["", "no", "n/a", "na"]),
             g_checks("What else is open", a.get("open"), _open_truth(R), [o[0] for o in OPEN_OPTS] + ["nothing"], 16,
                      "adm_mtran's PowerShell is the eviction itself (CHG-2210), and svc_print's RC4 tickets are the label printer - both expected."),
             g_eq("The verdict", a.get("verdict"), VERDICT[1] if _clean(R) else VERDICT[0], 14, ""),
             g_eq("Why keep monitoring", a.get("why_monitor"), REPORT[4]["options"][0], 6, ""),
             g_keywords("Note to Dana", a.get("summary"), [["23:40", "after the eviction", "since"], ["c2", "beacon", "calling"], ["monitor"]], 8, "")]
    need = _needed(R)
    per = round(24 / len(need), 1)
    why = {"rebuild_missed": "Hosts still beaconing are still compromised.", "block_new": "A new C2 domain needs blocking like the old ones.",
           "rebuild_vpn": "A web shell on the appliance survives password resets.", "ghollis": "Greg's account is still in someone else's hands.",
           "rogue": "The attacker's own account still works.", "monitor": "Heightened monitoring after an eviction.", "clear": "Clean checks: Dana can close it."}
    for k in need:
        items.append((next(x[1] for x in ACTIONS if x[0] == k), per if k in acts else 0, per, why[k]))
    early = "clear" in acts and "clear" not in need
    items.append(("Kept it in proportion", 0 if ("disable_print" in acts or early) else 6, 6,
                  "svc_print's RC4 tickets are the label printer - expected." if "disable_print" in acts else
                  ("Dana told the board it was over while the attacker was still in." if early else "")))
    fixed = {"rebuild_missed": not R["beaconing"], "block_new": not R["tipped"], "rebuild_vpn": not R["webshell"], "ghollis": not R["ghollis"], "rogue": not R["rogue"]}
    left = [k for k, ok in fixed.items() if not ok and k not in acts]
    return items, {"b8_clear": not left, "b8_left": left}


def consequences(F):
    if F.get("b8_left"):
        return ["Not everything was fixed. What's left of BRACKISH TIDE goes quiet - but it's still there, and it will matter later."]
    return ["By Friday evening the checks are clean. Dana tells the board: contained, evicted, monitored.",
            "Kestrel moves to 30 days of heightened monitoring."]


def story(F):
    return ["The eviction was checked: " + ("clean." if F.get("b8_clear") else "loose ends were left.")]


def mentor(st, F):
    return ("Searches run: " + (" || ".join(st.get("history", [])[-5:]) or "none") + "\nResponse actions taken: " + (", ".join(st.get("actions", [])) or "none"))
