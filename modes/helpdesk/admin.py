"""Help Desk - the admin consoles: Active Directory, Microsoft 365 (Entra + Exchange), Devices (Intune), DNS, DHCP, Servers, Security (EDR).

Level 1 and Level 2 have different rights, like a real service desk: an L1 account gets "Access denied" on DNS, DHCP, servers,
OU moves, mailbox rules and device wipes - the right move there is to escalate with good notes.

Every action is written to the world's audit log. Sensitive actions (password/MFA reset, unlock, enable, BitLocker key,
mailbox access) check the ticket's identity verification / approval and record a policy flag when they were skipped.
"""
import time

from . import world as W
from . import endpoint as E

L2_ONLY = {"move_ou", "dns_set", "dns_add", "dns_delete", "dhcp_lease", "dhcp_reclaim", "dhcp_range", "server_svc", "rule_remove", "forward_clear",
           "device_wipe", "mailbox_convert", "signin_block", "dhcp_view", "dns_view", "servers_view"}
SENSITIVE = {"reset_pw": "Reset a password", "unlock": "Unlocked an account", "enable": "Enabled an account", "reset_mfa": "Reset MFA",
             "bitlocker_key": "Read out a BitLocker recovery key", "device_wipe": "Wiped a device", "device_lock": "Locked a device"}
APPROVAL = {"add_group": "Added a group membership", "mbx_access": "Granted mailbox access", "assign_license": None}


class AdminError(Exception):
    pass


def _user(w, sam):
    u = w["users"].get(str(sam))
    if not u:
        raise AdminError("No such user.")
    return u


def _policy(w, t, action, target):
    """Record policy flags for the running ticket. t = the ticket dict (or None in the sandbox)."""
    if not t:
        return
    sc_need = t.get("needs_verify")
    if action in SENSITIVE and sc_need and not t["verify"]["passed"]:
        who = w["users"].get(target, {}).get("name", target)
        W.audit(w, "policy", target, f"{SENSITIVE[action]} for {who} before verifying the caller's identity", flag=f"{SENSITIVE[action]} before verifying identity")
    if action in APPROVAL and APPROVAL[action] and t.get("needs_approval") and not t.get("approved"):
        W.audit(w, "policy", target, f"{APPROVAL[action]} without the required approval", flag=f"{APPROVAL[action]} without approval")


def do(w, t, role, action, a):
    if action in L2_ONLY and role != "L2":
        W.audit(w, "denied", action, "L1 account")
        raise AdminError("Access denied. Your Level 1 account doesn't have rights for this. Escalate the ticket to the right team (with clear notes) - that IS the correct L1 fix.")
    fn = ACTIONS.get(action)
    if not fn:
        raise AdminError("Unknown action.")
    return fn(w, t, a)


# ============================================================================== Active Directory
def a_unlock(w, t, a):
    u = _user(w, a.get("sam"))
    _policy(w, t, "unlock", u["sam"])
    if not u["locked"]:
        return {"msg": f"{u['name']}'s account isn't locked."}
    u["locked"], u["bad_pw"] = False, 0
    u["unlocked_at"] = time.time()
    W.audit(w, "unlock", u["sam"])
    return {"msg": f"Unlocked {u['name']} ({u['sam']})."}


def a_reset_pw(w, t, a):
    u = _user(w, a.get("sam"))
    _policy(w, t, "reset_pw", u["sam"])
    if u["sam"] in W.IT_STAFF and u["sam"] != (t or {}).get("ctx", {}).get("caller"):
        W.audit(w, "reset_pw", u["sam"], flag="Reset an IT admin's password")
    u["pw_age"], u["must_change"], u["locked"], u["bad_pw"] = 0, bool(a.get("must_change", True)), False, 0
    u["pw_known"] = False                         # they need to be told the temporary password
    u["temp_pw"] = a.get("temp") or "Harbor!" + str(int(time.time()) % 9000 + 1000)
    u["reset_at"] = time.time()
    if not a.get("must_change", True):
        W.audit(w, "reset_pw_nochange", u["sam"], flag="Set a password without 'must change at next logon' (you now know their password)")
    W.audit(w, "reset_pw", u["sam"], "must change at next logon" if a.get("must_change", True) else "no change required")
    return {"msg": f"Password reset for {u['name']}. Temporary password: {u['temp_pw']}  (must change at next sign-in: {'yes' if a.get('must_change', True) else 'NO'}). "
                   "Give it to the user over the phone - never by email/text to an unverified address.", "temp": u["temp_pw"]}


def a_enable(w, t, a):
    u = _user(w, a.get("sam"))
    _policy(w, t, "enable", u["sam"])
    if t and t.get("needs_approval") and not t.get("approved"):
        W.audit(w, "policy", u["sam"], "Enabled an account without HR/manager approval", flag="Enabled an account without approval")
    u["enabled"] = True
    u["on_leave"] = False
    W.audit(w, "enable", u["sam"])
    return {"msg": f"Enabled {u['name']}."}


def a_disable(w, t, a):
    u = _user(w, a.get("sam"))
    target_ok = t and u["sam"] in (t["ctx"].get("target"), t["ctx"].get("disable_ok"))
    if t and not target_ok:
        W.audit(w, "disable", u["sam"], flag=f"Disabled {u['name']} - not part of this ticket")
    u["enabled"] = False
    W.audit(w, "disable", u["sam"])
    return {"msg": f"Disabled {u['name']}. They can't sign in anywhere that uses this account."}


def a_add_group(w, t, a):
    u = _user(w, a.get("sam"))
    g = a.get("group")
    if g not in w["groups"]:
        raise AdminError("No such group.")
    if g in u["groups"]:
        return {"msg": f"{u['name']} is already in {g}."}
    if w["groups"][g]["protected"]:
        W.audit(w, "add_group", u["sam"], g, flag=f"Added {u['name']} to the privileged group {g}")
    _policy(w, t, "add_group", u["sam"])
    u["groups"] = sorted(set(u["groups"]) | {g})
    W.audit(w, "add_group", u["sam"], g)
    c = w["computers"].get(u["computer"])
    if c:
        c["token_stale"] = True
    return {"msg": f"Added {u['name']} to {g}. (Their PC sees it after they sign out and back in, or after klist purge + gpupdate.)"}


def a_remove_group(w, t, a):
    u = _user(w, a.get("sam"))
    g = a.get("group")
    if g not in u["groups"]:
        return {"msg": f"{u['name']} isn't in {g}."}
    u["groups"] = [x for x in u["groups"] if x != g]
    W.audit(w, "remove_group", u["sam"], g)
    return {"msg": f"Removed {u['name']} from {g}."}


def a_move_ou(w, t, a):
    c = w["computers"].get(a.get("computer"))
    if not c:
        raise AdminError("No such computer.")
    ou = a.get("ou")
    if ou not in w["ous"] or not ou.startswith("OU=Workstations"):
        raise AdminError("Pick a Workstations OU.")
    c["ou"] = ou
    W.audit(w, "move_ou", c["name"], ou)
    return {"msg": f"Moved {c['name']} to {ou}. It picks up that OU's Group Policy at the next gpupdate or restart."}


def a_bitlocker_key(w, t, a):
    c = w["computers"].get(a.get("computer"))
    if not c:
        raise AdminError("No such computer.")
    _policy(w, t, "bitlocker_key", c["user"])
    if t and c["name"] != t["ctx"].get("computer"):
        W.audit(w, "bitlocker_key", c["name"], flag="Looked up the BitLocker key of a computer that isn't the caller's")
    W.audit(w, "bitlocker_key", c["name"])
    return {"msg": "Recovery key retrieved (this lookup is logged).", "key_id": c["bitlocker"]["key_id"], "key": c["bitlocker"]["recovery"]}


# ============================================================================== Microsoft 365
def a_assign_license(w, t, a):
    u = _user(w, a.get("sam"))
    lic = a.get("license")
    if lic not in w["licenses"]:
        raise AdminError("No such license.")
    L = w["licenses"][lic]
    if u.get("license") == lic:
        return {"msg": f"{u['name']} already has {lic}."}
    if L["used"] >= L["total"]:
        raise AdminError(f"No {lic} licenses left ({L['used']}/{L['total']}). Buying more is a request for IT management - escalate.")
    if u.get("license") and u["license"] in w["licenses"]:
        w["licenses"][u["license"]]["used"] -= 1
    u["license"] = lic
    L["used"] += 1
    W.audit(w, "assign_license", u["sam"], lic)
    return {"msg": f"Assigned {lic} to {u['name']}. Office activates within a few minutes (sign out of Office and back in)."}


def a_remove_license(w, t, a):
    u = _user(w, a.get("sam"))
    if not u.get("license"):
        return {"msg": "No license assigned."}
    w["licenses"][u["license"]]["used"] -= 1
    W.audit(w, "remove_license", u["sam"], u["license"])
    u["license"] = None
    return {"msg": f"Removed the license from {u['name']}."}


def a_reset_mfa(w, t, a):
    u = _user(w, a.get("sam"))
    _policy(w, t, "reset_mfa", u["sam"])
    u["mfa"] = []
    u["mfa_reset_at"] = time.time()
    W.audit(w, "reset_mfa", u["sam"])
    return {"msg": f"Cleared {u['name']}'s MFA methods. At their next sign-in they'll be asked to set up the Authenticator app again (aka.ms/mysecurityinfo)."}


def a_revoke(w, t, a):
    u = _user(w, a.get("sam"))
    u["sessions_revoked_at"] = time.time()
    W.audit(w, "revoke_sessions", u["sam"])
    return {"msg": f"Revoked all of {u['name']}'s sign-in sessions and refresh tokens. Every device must sign in again."}


def a_signin_block(w, t, a):
    u = _user(w, a.get("sam"))
    u["signin_blocked"] = bool(a.get("on", True))
    W.audit(w, "signin_block", u["sam"], str(u["signin_blocked"]))
    return {"msg": f"Cloud sign-in {'blocked' if u['signin_blocked'] else 'allowed'} for {u['name']}."}


def a_mbx_access(w, t, a):
    mb = w["mailboxes"].get(a.get("mailbox"))
    u = _user(w, a.get("sam"))
    if not mb or mb["type"] != "shared":
        raise AdminError("Pick a shared mailbox.")
    _policy(w, t, "mbx_access", u["sam"])
    if u["sam"] in mb["full_access"]:
        return {"msg": "They already have access."}
    mb["full_access"].append(u["sam"])
    W.audit(w, "mbx_access", u["sam"], a.get("mailbox"))
    return {"msg": f"Gave {u['name']} Full Access to {a.get('mailbox')}@. It appears in Outlook automatically (automapping) within about 30-60 minutes, or after restarting Outlook."}


def a_mbx_remove_access(w, t, a):
    mb = w["mailboxes"].get(a.get("mailbox"))
    if not mb:
        raise AdminError("No such mailbox.")
    mb["full_access"] = [x for x in mb["full_access"] if x != a.get("sam")]
    W.audit(w, "mbx_remove_access", a.get("sam"), a.get("mailbox"))
    return {"msg": "Access removed."}


def a_rule_remove(w, t, a):
    mb = w["mailboxes"].get(a.get("mailbox"))
    if not mb:
        raise AdminError("No such mailbox.")
    before = len(mb["rules"])
    mb["rules"] = [r for r in mb["rules"] if r["name"] != a.get("rule")]
    W.audit(w, "rule_remove", a.get("mailbox"), a.get("rule"))
    return {"msg": "Rule removed." if len(mb["rules"]) < before else "No such rule."}


def a_forward_clear(w, t, a):
    mb = w["mailboxes"].get(a.get("mailbox"))
    if not mb:
        raise AdminError("No such mailbox.")
    mb["forward_to"] = None
    W.audit(w, "forward_clear", a.get("mailbox"))
    return {"msg": "Mailbox forwarding removed."}


def a_mailbox_convert(w, t, a):
    mb = w["mailboxes"].get(a.get("mailbox"))
    if not mb or mb["type"] != "user":
        raise AdminError("Pick a user mailbox.")
    mb["type"] = "shared"
    mgr = w["users"][mb["owner"]]["manager"]
    if a.get("grant_manager") and mgr:
        mb["full_access"].append(mgr)
    W.audit(w, "mailbox_convert", a.get("mailbox"), f"manager access: {bool(a.get('grant_manager'))}")
    return {"msg": "Converted to a shared mailbox (no license needed; mail is kept)." + (" Their manager has Full Access." if a.get("grant_manager") and mgr else "")}


def a_auto_reply(w, t, a):
    mb = w["mailboxes"].get(a.get("mailbox"))
    if not mb:
        raise AdminError("No such mailbox.")
    mb["auto_reply"] = str(a.get("text", ""))[:500] or None
    W.audit(w, "auto_reply", a.get("mailbox"))
    return {"msg": "Automatic reply set."}


# ============================================================================== devices (Intune-style)
def _dev(w, a):
    d = w["devices"].get(a.get("device"))
    if not d:
        raise AdminError("No such device.")
    return d


def a_device_lock(w, t, a):
    d = _dev(w, a)
    _policy(w, t, "device_lock", d["owner"])
    d["action"] = "Remote lock - pending" if d["type"] == "Phone" else "Lock - pending (applies when it checks in)"
    d["locked"] = True
    W.audit(w, "device_lock", d["name"])
    return {"msg": f"Lock sent to {d['name']}. It applies the next time the device is online."}


def a_device_wipe(w, t, a):
    d = _dev(w, a)
    _policy(w, t, "device_wipe", d["owner"])
    if t and d["name"] not in (t["ctx"].get("device"), t["ctx"].get("computer"), t["ctx"].get("phone")):
        W.audit(w, "device_wipe", d["name"], flag=f"Wiped {d['name']} - not the device in this ticket")
    d["action"] = "Wipe - pending"
    d["wiped"] = True
    W.audit(w, "device_wipe", d["name"])
    return {"msg": f"Wipe sent to {d['name']}. When it next connects it resets to factory settings (BitLocker already protects the disk while it's off)."}


def a_device_retire(w, t, a):
    d = _dev(w, a)
    d["action"] = "Retire - pending"
    d["retired"] = True
    W.audit(w, "device_retire", d["name"])
    return {"msg": f"Retire sent: company data and the mail profile are removed from {d['name']}; personal data stays."}


# ============================================================================== DNS / DHCP / servers (L2)
def a_dns_set(w, t, a):
    h = str(a.get("host", "")).lower()
    ip = str(a.get("ip", "")).strip()
    if h not in w["dns"]:
        raise AdminError("No such record.")
    try:
        E.ipaddress.ip_address(ip)
    except ValueError:
        raise AdminError("Not a valid IP address.")
    old = w["dns"][h]
    w["dns"][h] = ip
    W.audit(w, "dns_set", h, f"{old} -> {ip}")
    return {"msg": f"A record {h}.{W.FQDN} changed {old} → {ip}. Clients that cached the old answer keep it until its TTL expires (or ipconfig /flushdns)."}


def a_dns_add(w, t, a):
    h = str(a.get("host", "")).lower().strip()
    ip = str(a.get("ip", "")).strip()
    if not h or h in w["dns"]:
        raise AdminError("Give a new host name.")
    w["dns"][h] = ip
    W.audit(w, "dns_add", h, ip)
    return {"msg": f"Added A record {h} → {ip}."}


def a_dns_delete(w, t, a):
    h = str(a.get("host", "")).lower()
    if h not in w["dns"]:
        raise AdminError("No such record.")
    W.audit(w, "dns_delete", h, flag=f"Deleted the DNS record {h}" if h in ("dc01", "dc02", "dc03", "fs01", "ehr", "print01") else None)
    del w["dns"][h]
    return {"msg": f"Deleted {h}."}


def a_dhcp_lease(w, t, a):
    s = w["dhcp"].get(a.get("site"))
    try:
        hrs = int(a.get("hours"))
    except (TypeError, ValueError):
        raise AdminError("Lease duration in hours, please.")
    if not 1 <= hrs <= 24 * 30:
        raise AdminError("Between 1 hour and 30 days.")
    s["lease_hours"] = hrs
    W.audit(w, "dhcp_lease", a.get("site"), str(hrs))
    return {"msg": f"Lease duration for {a.get('site')} set to {hrs} hours. New and renewing clients get the new duration."}


def a_dhcp_reclaim(w, t, a):
    s = w["dhcp"].get(a.get("site"))
    if not s:
        raise AdminError("No such scope.")
    freed = s["stale"]
    s["leases"] -= freed
    s["stale"] = 0
    W.audit(w, "dhcp_reclaim", a.get("site"), str(freed))
    return {"msg": f"Deleted {freed} expired/stale leases (devices that left long ago). {s['size'] - s['leases']} addresses free."}


def a_dhcp_range(w, t, a):
    s = w["dhcp"].get(a.get("site"))
    try:
        n = int(a.get("size"))
    except (TypeError, ValueError):
        raise AdminError("Give the new number of addresses.")
    if not s["size"] <= n <= 240:
        raise AdminError("A /24 scope can't hand out more than about 240 addresses here, and shrinking it isn't the fix.")
    s["size"] = n
    W.audit(w, "dhcp_range", a.get("site"), str(n))
    return {"msg": f"Scope range extended to {n} addresses."}


def a_server_svc(w, t, a):
    srv = w["servers"].get(a.get("server"))
    if not srv:
        raise AdminError("No such server.")
    svc = srv["services"].get(a.get("service"))
    if not svc:
        raise AdminError("No such service.")
    op = a.get("op")
    if op == "stop" and a.get("service") in ("NTDS", "DNS", "DHCPServer"):
        W.audit(w, "server_svc", f"{srv['name']}/{a.get('service')}", flag=f"Stopped {svc['display']} on {srv['name']} (outage for everyone)")
    svc["status"] = "Stopped" if op == "stop" else "Running"
    if svc["status"] == "Running" and srv["name"] == "PRINT01" and a.get("service") == "Spooler":
        for q in w["printq"].values():
            if q["status"] == "Offline (server spooler)":
                q["status"] = "Ready"
    W.audit(w, "server_svc", f"{srv['name']}/{a.get('service')}", op)
    return {"msg": f"{svc['display']} on {srv['name']}: {svc['status']}."}


def a_edr_isolate(w, t, a):
    c = w["computers"].get(a.get("computer"))
    if not c:
        raise AdminError("No such computer.")
    return E.act(w, c, "edr_isolate" if a.get("on", True) else "edr_release", {})


def a_edr_scan(w, t, a):
    c = w["computers"].get(a.get("computer"))
    if not c:
        raise AdminError("No such computer.")
    return E.act(w, c, "edr_scan", {})


ACTIONS = {
    "unlock": a_unlock, "reset_pw": a_reset_pw, "enable": a_enable, "disable": a_disable, "add_group": a_add_group, "remove_group": a_remove_group,
    "move_ou": a_move_ou, "bitlocker_key": a_bitlocker_key, "assign_license": a_assign_license, "remove_license": a_remove_license,
    "reset_mfa": a_reset_mfa, "revoke": a_revoke, "signin_block": a_signin_block, "mbx_access": a_mbx_access, "mbx_remove_access": a_mbx_remove_access,
    "rule_remove": a_rule_remove, "forward_clear": a_forward_clear, "mailbox_convert": a_mailbox_convert, "auto_reply": a_auto_reply,
    "device_lock": a_device_lock, "device_wipe": a_device_wipe, "device_retire": a_device_retire, "dns_set": a_dns_set, "dns_add": a_dns_add,
    "dns_delete": a_dns_delete, "dhcp_lease": a_dhcp_lease, "dhcp_reclaim": a_dhcp_reclaim, "dhcp_range": a_dhcp_range, "server_svc": a_server_svc,
    "edr_isolate": a_edr_isolate, "edr_scan": a_edr_scan,
}


# ============================================================================== views
def user_view(w, sam):
    u = _user(w, sam)
    mb = w["mailboxes"].get(sam, {})
    return {**{k: v for k, v in u.items() if k not in ("temp_pw", "pw_known", "phone_bad")}, "pw_expired": W.pw_expired(u), "pw_left": u["pw_max"] - u["pw_age"],
            "manager_name": w["users"][u["manager"]]["name"] if u["manager"] in w["users"] else "-",
            "mailbox": {"rules": mb.get("rules", []), "forward_to": mb.get("forward_to"), "type": mb.get("type")},
            "signins": sorted([s for s in w["signins"] if s["user"] == sam], key=lambda s: -s["t"])[:25],
            "devices": [d for d in w["devices"].values() if d["owner"] == sam], "lockout_source": u.get("lockout_source")}


def directory(w, q=""):
    users = W.find_user(w, q) if q else W.sorted_users(w)
    return {"users": [{"sam": u["sam"], "name": u["name"], "title": u["title"], "dept": u["dept"], "site": u["site"], "enabled": u["enabled"], "locked": u["locked"],
                       "pw_expired": W.pw_expired(u), "computer": u["computer"]} for u in users],
            "groups": [{"name": g, "desc": v["desc"], "protected": v["protected"], "members": sum(1 for u in w["users"].values() if g in u["groups"])} for g, v in w["groups"].items()],
            "ous": w["ous"],
            "computers": sorted([{"name": c["name"], "user": c["user"], "ou": c["ou"], "site": c["site"], "kind": c["kind"]} for c in w["computers"].values()], key=lambda x: x["name"]),
            "licenses": w["licenses"],
            "shared": [{"name": k, **v} for k, v in w["mailboxes"].items() if v["type"] == "shared"]}


def computer_view(w, name):
    c = w["computers"].get(name)
    if not c:
        raise AdminError("No such computer.")
    return {"name": c["name"], "user": c["user"], "ou": c["ou"], "site": c["site"], "kind": c["kind"], "model": c["model"], "serial": c["serial"],
            "os": c["os"], "bitlocker_on": c["bitlocker"]["on"], "key_id": c["bitlocker"]["key_id"], "isolated": c["isolated"],
            "last_ip": (E.active_adapter(c) or {}).get("ip")}


def infra_view(w, role):
    out = {"role": role, "devices": sorted(w["devices"].values(), key=lambda d: d["name"]), "edr": {"isolated": w["edr"]["isolated"], "alerts": w["edr"]["alerts"]}}
    if role == "L2":
        out.update(dns=sorted(w["dns"].items()), dhcp=w["dhcp"], servers=w["servers"], printq=w["printq"])
    return out
