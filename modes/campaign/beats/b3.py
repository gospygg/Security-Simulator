"""Act 2, beat 13 - Directory Cleanup (Active Directory desk). Fix what BRACKISH TIDE did to the directory, and the weaknesses that let them:
the rogue account, svc_backup's delegated right to create users, roastable service accounts with old passwords and RC4, and whatever Act 1 left
(Greg's hijacked account if the vishing worked, the password-only VPN group, Darius's account). Evidence is kept: disable, don't delete.
Sets: b3_rogue_off, b3_deleg_removed, b3_roast_fixed, b3_ghollis_fixed, b3_legacy_fixed."""
from .. import world as W
from ..util import F_select, F_checks, F_radio, F_area, g_eq, g_checks, g_keywords, g_flag
from . import tabs as T

META = {"id": "b3", "n": 13, "title": "Directory Cleanup", "desk": "tabs", "where": "Identity - Active Directory", "clock": "Tue 13 Oct · 09:30 CDT",
        "from": "Mike Tran, IT Operations Manager", "role": "Identity analyst (on loan to IR)",
        "brief": "IR wants the directory cleaned up before the eviction: everything BRACKISH TIDE created or changed, and the weaknesses that let them. "
                 "Mike Tran has given you the keys to Active Directory and Entra ID for the morning. Fix what needs fixing - and keep the evidence.",
        "objectives": ["Deal with the rogue account - without destroying evidence", "Find how svc_backup could create accounts, and remove that right",
                       "Make the roasted service accounts uncrackable", "Clean up anything Act 1 left behind", "Leave legitimate users working",
                       "Answer the report questions"]}


def _rows(F):
    vished, legacy_open = F.get("a2_vished"), not F.get("a7_legacy_fixed")
    dw_open = F.get("a7_foothold") and not F.get("a7_contained")
    rows = [
        {"id": W.ROGUE, "cells": [W.ROGUE, "User (service)", "Disabled" if F.get("b1_rogue_disabled") else "Enabled", "2026-10-06 03:20", "VPN-Users, Remote Desktop Users"],
         "detail": [["Description", "Print spooler service"], ["Created", "2026-10-06 03:20:11 by svc_backup"], ["OU", "OU=Service Accounts"],
                    ["Member of", "VPN-Users, Remote Desktop Users"], ["Password", "Never expires"], ["Last logon", "never"], ["SPN", "none"]],
         "actions": [("disable", "Disable account", "Can't log on; stays in the directory with its history."),
                     ("delete", "Delete account", "Gone from the directory, along with its SID and history."),
                     ("groups", "Remove from all groups", "Takes it out of VPN-Users and Remote Desktop Users.")]},
        {"id": "svc_backup", "cells": ["svc_backup", "User (service)", "Enabled", "2021-03-02", "Backup Operators"],
         "detail": [["Description", "VaultKeeper backup service"], ["Member of", "Backup Operators"], ["SPN", "backup/bkp01.kestrel.example"],
                    ["Kerberos encryption", "RC4, AES"], ["Password last set", "2026-10-12 (reset by the hunt)" if F.get("b1_svc_reset") else "2021-03-02"],
                    ["Delegated rights", "Create/delete user objects on OU=Service Accounts (see the OU)"]],
         "actions": [("harden", "Set a 30-character random password and allow AES only", "Backup jobs are updated with the new password."),
                     ("disable", "Disable account", "Nightly backups stop.")]},
        {"id": "svc_routemaster", "cells": ["svc_routemaster", "User (service)", "Enabled", "2019-05-14", "-"],
         "detail": [["Description", "RouteMaster application pool"], ["SPN", "HTTP/routemaster.kestrel.example"], ["Kerberos encryption", "RC4, AES"],
                    ["Password last set", "2019-05-14"]],
         "actions": [("harden", "Set a 30-character random password and allow AES only", "The app pool is updated with the new password."),
                     ("gmsa", "Replace with a group managed service account (gMSA)", "Windows rotates its 120-character password automatically.")]},
        {"id": "svc_sqlrpt", "cells": ["svc_sqlrpt", "User (service)", "Enabled", "2022-01-20", "-"],
         "detail": [["Description", "SQL Reporting Services"], ["SPN", "MSSQLSvc/sql01.kestrel.example:1433"], ["Kerberos encryption", "RC4, AES"],
                    ["Password last set", "2022-01-20"]],
         "actions": [("harden", "Set a 30-character random password and allow AES only", "Reporting services are updated with the new password."),
                     ("gmsa", "Replace with a group managed service account (gMSA)", "Windows rotates its 120-character password automatically.")]},
        {"id": "svc_print", "cells": ["svc_print", "User (service)", "Enabled", "2018-11-02", "-"],
         "detail": [["Description", "Warehouse label printer (PRN-WH-01) - firmware only supports RC4"], ["SPN", "PRINT/prn-wh-01.kestrel.example"],
                    ["Kerberos encryption", "RC4"], ["Password last set", "2025-11-02 (28 characters)"]],
         "actions": [("aes", "Allow AES only", "The label printer can no longer authenticate - warehouse labels stop.")]},
        {"id": "OU=Service Accounts", "cells": ["OU=Service Accounts", "Organizational unit", "-", "2015-06-01", "-"],
         "detail": [["Delegations", "svc_backup: Create/delete user objects (added 2023-02-11, ticket CHG-1182: 'temporary - backup restore testing')"],
                    ["", "IT-Admins: Full control"]],
         "actions": [("undelegate", "Remove svc_backup's delegation", "svc_backup can no longer create or delete users here.")]},
        {"id": "VPN-Fleet-Legacy", "cells": ["VPN-Fleet-Legacy", "Group", "-", "2017-08-09", "-"],
         "detail": [["Description", "VPN profile without MFA (old fleet tablets)"], ["Members", "dwashington, hkhan, pcole" if legacy_open else "none (retired last week)"]],
         "actions": [("empty", "Remove all members and retire the group", "Fleet users move to the standard VPN profile with MFA.")] if legacy_open else []},
        {"id": "ghollis", "cells": ["ghollis", "User", "Enabled", "2014-02-17", "Operations-Managers"],
         "detail": [["Name", "Greg Hollis - Regional Operations Manager (Beaumont)"],
                    ["MFA methods", ("Authenticator - iPhone 15 (registered 2026-10-06 11:02 from 203.0.113.129) · Authenticator - Pixel 7 (registered 2024-05-02)"
                                     if vished else "Authenticator - Pixel 7 (registered 2024-05-02)")],
                    ["Password last set", "2026-10-06 10:14 (service desk reset)" if vished else "2026-09-14"],
                    ["Recent sign-ins", (f"2026-10-06 11:01 from {W.GHOLLIS_IP} (Lake Charles, LA) · 2026-10-08 09:40 from {W.GHOLLIS_IP} · daily from Beaumont"
                                         if vished else "daily from Beaumont")]],
         "actions": [("reset", "Reset password and revoke all sessions", "Greg gets a new password by phone on his number on file."),
                     ("mfa_purge", "Remove the iPhone 15 Authenticator registration", "Only Greg's own Pixel 7 stays registered."),
                     ("disable", "Disable account", "Greg can't work.")] if vished else []},
        {"id": "dwashington", "cells": ["dwashington", "User", "Enabled", "2016-04-11", "Fleet, VPN-Fleet-Legacy" if legacy_open else "Fleet"],
         "detail": [["Name", "Darius Washington - Fleet Supervisor"], ["Password last set", "2026-10-06 (reset after the phishing)" if F.get("a1_reset") else
                                                                       ("2026-10-08 (reset after the VPN spray)" if F.get("a7_contained") and F.get("a7_foothold") else "2025-12-01")]],
         "actions": [("reset", "Reset password and revoke all sessions", "Darius gets a new password by phone.")] if dw_open else []},
        {"id": "jsmith", "cells": ["jsmith", "User", "Enabled", "2012-09-03", "Sales"],
         "detail": [["Name", "Jason Smith - Account Executive"], ["Note", "HR record: left Kestrel 2024-03-29"], ["Last logon", "2024-03-28"]],
         "actions": [("disable", "Disable account", "A leaver's account no longer works.")]},
        {"id": "Administrator", "cells": ["Administrator", "User (built-in)", "Enabled", "2015-06-01", "Domain Admins"],
         "detail": [["Description", "Built-in account for administering the domain"], ["Last logon", "2026-09-30 (IT-Admins, from KST-IT-005)"]], "actions": []},
    ]
    return rows


def _valid(F):
    return {f"{r['id']}:{a[0]}" for r in _rows(F) for a in r["actions"]}


AUDIT = [
    ["2023-02-11 14:02", "DC01", "5136", "Directory object modified", "OU=Service Accounts: ACE added - svc_backup: Create/Delete User objects (by it-admin2)"],
    ["2026-10-06 03:20", "DC01", "4720", "User account created", f"{W.ROGUE} created by svc_backup in OU=Service Accounts"],
    ["2026-10-06 03:21", "DC01", "4728", "Member added to group", f"{W.ROGUE} added to VPN-Users by svc_backup"],
    ["2026-10-06 03:21", "DC01", "4732", "Member added to group", f"{W.ROGUE} added to Remote Desktop Users by svc_backup"],
    ["2026-10-12 09:58", "DC01", "4724", "Password reset", "svc_backup password reset by nbrennan"],
]


def view(st, F, d):
    audit = list(AUDIT)
    if F.get("a2_vished"):
        audit += [["2026-10-06 10:14", "Entra ID", "Audit", "Reset password", "ghollis - by service desk (INC-0048377)"],
                  ["2026-10-06 11:02", "Entra ID", "Audit", "User registered security info", f"ghollis - Authenticator app (iPhone 15) from {W.GHOLLIS_IP}"]]
    if not F.get("b1_svc_reset"):
        audit = [r for r in audit if "4724" not in r[2]]
    audit.sort(key=lambda r: r[0])
    rows = [{"cells": r, "pin": "AD audit " + " | ".join(r)} for r in audit]
    return {"tabs": [T.objects("dir", "🗂️ Directory", "Accounts, groups and OUs", ["Name", "Type", "State", "Created", "Groups"], _rows(F), st,
                               note="Click an object for its details and actions"),
                     T.records("audit", "📜 Audit log", "Directory audit log (AD and Entra ID)", ["Time (CDT)", "Source", "Event", "What", "Detail"], rows),
                     T.docs("ref", "📘 Reference", [{"title": "What the hunt found (BT-002)", "kind": "table", "cols": ["Finding", "Detail"], "rows": [
                         ["Kerberoasted", ", ".join(W.ROASTED)], ["Cracked and used", "svc_backup (FS01, Tue 6 Oct 03:12)"],
                         ["Created", f"{W.ROGUE} - added to VPN-Users and Remote Desktop Users"]]},
                                                    {"title": "Kestrel account policy (extract)", "kind": "text", "text":
                                                        "Service accounts: 25+ character random passwords, AES-only Kerberos, no interactive logon. Prefer group managed "
                                                        "service accounts (gMSA) wherever the application supports them.\n\nDuring an investigation, compromised or "
                                                        "attacker-created accounts are DISABLED, not deleted, until IR closes the case - the account and its history are evidence.\n\n"
                                                        "Leavers' accounts are disabled on their last day."}])],
            "report": T.report(st, REPORT, "Submit the cleanup report") | {"title": "Directory cleanup report"}}


REPORT = [
    F_select("how", f"How could svc_backup create {W.ROGUE}?", ["It's a member of Domain Admins, added when it was set up", "A 2023 'temporary' delegation on the OU was never removed",
                                                                "Backup Operators can create users anywhere in the domain", "The attacker exploited a Windows vulnerability on DC01"]),
    F_select("principle", "Which principle did that leftover delegation break?", ["Least privilege", "Separation of duties", "Defense in depth", "Need to know"]),
    F_checks("mitig", "Which of these protect service accounts against Kerberoasting? (Select all that apply)", [
        ("long", "Long, random passwords (25+ characters)"), ("aes", "Allowing AES only, not RC4"), ("gmsa", "Group managed service accounts (gMSA)"),
        ("mon", "Alerting on bursts of RC4 ticket requests (4769)"), ("k88", "Blocking Kerberos (TCP/UDP 88) at every network firewall"), ("nokrb", "Turning off Kerberos and falling back to NTLM")]),
    F_radio("delete", f"Why disable {W.ROGUE} rather than delete it?", [
        "Deleting it destroys evidence - its SID and history - that the case may need",
        "A deleted account's name can never be used again in the domain",
        "Disabling takes effect straight away; a delete takes hours to replicate",
        "Deleting any service account breaks Kerberos for the whole domain"]),
    F_area("notes", "Change notes for Mike Tran", "What you changed, and why."),
]
KEYS = {f["id"] for f in REPORT}


def act(st, op, body, F, d):
    if op == "obj_act":
        T.obj_act(st, body, _valid(F))
        return None
    if op == "answers":
        return T.answers(st, body, KEYS)
    raise ValueError("Unknown action.")


def need(F):
    n = [(W.ROGUE, "disable", f"Disable {W.ROGUE}", "Attacker-created, with VPN access." + (" (The hunt already disabled it - removing its groups finishes the job.)" if F.get("b1_rogue_disabled") else "")),
         (W.ROGUE, "groups", f"Take {W.ROGUE} out of its groups", "Disabled accounts can be re-enabled; group membership is what gives access."),
         ("OU=Service Accounts", "undelegate", "Remove svc_backup's delegation", "The 'temporary' 2023 right is how the attacker created an account."),
         ("svc_backup", "harden", "Harden svc_backup", "Cracked once - new long password, AES only."),
         ("svc_routemaster", "harden|gmsa", "Fix svc_routemaster", "Roasted; 2019 password and RC4."),
         ("svc_sqlrpt", "harden|gmsa", "Fix svc_sqlrpt", "Roasted; RC4 allowed.")]
    if F.get("b1_rogue_disabled"):
        n = n[1:]
    if not F.get("a7_legacy_fixed"):
        n.append(("VPN-Fleet-Legacy", "empty", "Retire VPN-Fleet-Legacy", "Password-only VPN access is how the spray could get in."))
    if F.get("a2_vished"):
        n += [("ghollis", "reset", "Reset and revoke Greg Hollis", "The attacker has had Greg's account since the vishing call."),
              ("ghollis", "mfa_purge", "Remove the attacker's Authenticator", "Registered from 203.0.113.129 an hour after the call - it's theirs.")]
    if F.get("a7_foothold") and not F.get("a7_contained"):
        n.append(("dwashington", "reset", "Reset and revoke Darius Washington", "His VPN access was never cut off."))
    return n


def grade(st, F):
    a = st.get("answers") or {}
    nd = need(F)
    per = round(50 / len(nd), 1)
    items = []
    for obj, acts, label, why in nd:
        ok = any(T.did(st, obj, x) for x in acts.split("|"))
        items.append((label, per if ok else 0, per, why))
    harm = []
    if T.did(st, W.ROGUE, "delete"):
        harm.append(f"deleted {W.ROGUE} (evidence)")
    if T.did(st, "svc_backup", "disable"):
        harm.append("disabled svc_backup (backups stopped)")
    if T.did(st, "svc_print", "aes"):
        harm.append("forced AES on svc_print (the label printer only speaks RC4)")
    if T.did(st, "ghollis", "disable"):
        harm.append("disabled Greg Hollis (he did nothing wrong)")
    items.append(("Nothing broken or destroyed", 0 if harm else 10, 10, "You " + "; ".join(harm) + "." if harm else ""))
    items.append(g_flag("Leaver's account disabled (good hygiene)", T.did(st, "jsmith", "disable"), 4, "jsmith left in March 2024 - his account should have gone then.",
                        "jsmith left Kestrel in March 2024 and his account still works. Not part of this attack - but exactly the kind of thing attackers find."))
    items += [g_eq("How svc_backup created the account", a.get("how"), REPORT[0]["options"][1], 8, "Ticket CHG-1182: 'temporary', 2023. Never removed."),
              g_eq("Principle", a.get("principle"), "Least privilege", 6, "A backup account had rights it didn't need."),
              g_checks("Kerberoasting defenses", a.get("mitig"), ["long", "aes", "gmsa", "mon"], ["long", "aes", "gmsa", "mon", "k88", "nokrb"], 10,
                       "Make the tickets uncrackable (long passwords, AES, gMSA) and watch for the burst. Kerberos itself is how Windows logs in."),
              g_eq("Disable, don't delete", a.get("delete"), REPORT[3]["options"][0], 6, ""),
              g_keywords("Change notes", a.get("notes"), [[W.ROGUE], ["deleg"], ["aes", "password", "gmsa"]], 6, "")]
    flags = {"b3_rogue_off": T.did(st, W.ROGUE, "disable") or T.did(st, W.ROGUE, "delete") or F.get("b1_rogue_disabled"),
             "b3_rogue_groups": T.did(st, W.ROGUE, "groups"), "b3_deleg_removed": T.did(st, "OU=Service Accounts", "undelegate"),
             "b3_roast_fixed": all(any(T.did(st, s, x) for x in ("harden", "gmsa")) for s in W.ROASTED),
             "b3_ghollis_fixed": (not F.get("a2_vished")) or (T.did(st, "ghollis", "reset") and T.did(st, "ghollis", "mfa_purge")),
             "b3_legacy_fixed": F.get("a7_legacy_fixed") or T.did(st, "VPN-Fleet-Legacy", "empty"),
             "b3_dw_fixed": not (F.get("a7_foothold") and not F.get("a7_contained")) or T.did(st, "dwashington", "reset")}
    return items, flags


def consequences(F):
    out = []
    if not F.get("b3_ghollis_fixed"):
        out.append("Greg Hollis's account still has the attacker's Authenticator registered. BRACKISH TIDE can still sign in as a regional manager.")
    elif F.get("a2_vished"):
        out.append("Greg Hollis's account is back in Greg's hands - the attacker's iPhone registration is gone.")
    if not F.get("b3_deleg_removed"):
        out.append("svc_backup can still create accounts.")
    if not F.get("b3_roast_fixed"):
        out.append("At least one roasted service account still has an old password and RC4.")
    return out or ["The directory is clean: no attacker accounts, no leftover rights, nothing left to roast."]


def story(F):
    return ["The directory was cleaned up" + ("." if F.get("b3_ghollis_fixed") and F.get("b3_deleg_removed") else " - with gaps left.")]
