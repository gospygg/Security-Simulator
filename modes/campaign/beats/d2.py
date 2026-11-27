"""Act 4, beat 30 - Landfall (SOC, ransomware). Wednesday night, as Odette comes ashore, BRACKISH TIDE runs TideLock. How they got in, how far
it spread and whether the backups survived all depend on earlier acts: leftovers from the eviction, Greg's account, the contractor account
(d1_contractor_ok), and the backup hardening (c8_prep). Sets d2_scope ('wide' | 'limited'), d2_backups_safe, d2_contained, d2_powered_off."""
import random

from .. import world as W
from ..util import F_text, F_select, F_radio, F_area, raw, g_eq, g_keywords
from . import soc

META = {"id": "d2", "n": 30, "title": "Landfall", "desk": "soc", "where": "SOC - ransomware", "clock": "Thu 5 Nov · 01:30 CST",
        "from": "Nadia Brennan, Security Operations Manager", "role": "On-call SOC analyst (working from Dallas)",
        "brief": f"{W.STORM} came ashore at 23:10. Houston has lost power in places; Kestrel's data centre is on generator. At 00:52 EDR started "
                 "screaming: files being renamed on servers, shadow copies deleted. Nadia is on the phone from her car. Find out what's happening, how "
                 "they got in, how far it's gone - and stop it spreading.",
        "objectives": ["Find how they got in", "Find what's being encrypted, and since when", "Find out what happened to the backups",
                       "Contain it without destroying evidence", "Write the first incident report"]}
NOW = W.cst(W.THU4, "01:30")
SERVERS = {"DC01": "10.10.1.5", "DC02": "10.10.1.6", "FS01": "10.10.1.20", "SQL01": "10.10.1.40", "APP01": "10.10.1.50", "BKP01": "10.10.1.30"}
DISPATCH = {f"KST-DSP-1{n:02d}": f"10.10.20.{n}" for n in (1, 4, 7, 9, 12, 14, 21, 22)}


def scope(F):
    kind = W.entry(F)[0]
    return "limited" if kind == "contractor" and F.get("d1_contractor_ok") else "wide"


def account(F):
    kind, who, _ = W.entry(F)
    if kind == "contractor":
        return W.CONTRACTOR if not F.get("d1_contractor_ok") else "bfoster"
    return {"ghollis": "ghollis", "rogue": W.ROGUE}.get(kind, W.ADMIN)


def hit(F):
    return (["FS01"] + list(DISPATCH)[:5]) if scope(F) == "limited" else ["FS01", "SQL01", "APP01", "DC02"] + list(DISPATCH)


def events(F):
    rng = random.Random(1105)
    t0 = NOW - 86400
    ev = []
    kind, who, _ = W.entry(F)
    acct = account(F)
    safe = bool(F.get("c8_prep"))

    def add(**kw):
        ev.append(kw)
    # the way in
    if kind == "contractor":
        if F.get("d1_contractor_ok"):     # the contractor's hardware key stopped them - so they phished a dispatcher instead
            for k in range(3):
                add(_time=W.cst(W.WED4, "21:58", k * 40), index="vpn", sourcetype="securegate:auth", appliance="SG-HOU-01", user=W.CONTRACTOR, src_ip=W.CONTRACTOR_IP,
                    profile="Contractor-FIDO2", result="failure", reason="Security key not presented")
            add(_time=W.cst(W.WED4, "22:31", 5), index="vpn", sourcetype="securegate:auth", appliance="SG-HOU-01", user="bfoster", src_ip=W.CONTRACTOR_IP,
                profile="Standard-MFA", result="success", reason="MFA approved (registered device)")
        else:
            add(_time=W.cst(W.WED4, "21:58", 12), index="vpn", sourcetype="securegate:auth", appliance="SG-HOU-01", user=W.CONTRACTOR, src_ip=W.CONTRACTOR_IP,
                profile="Contractor", result="success", reason="Password only")
    elif kind == "ghollis":
        add(_time=W.cst(W.WED4, "21:58", 12), index="vpn", sourcetype="securegate:auth", appliance="SG-HOU-01", user="ghollis", src_ip=W.CONTRACTOR_IP,
            profile="Standard-MFA", result="success", reason="MFA approved (registered device)")
    elif kind == "rogue":
        add(_time=W.cst(W.WED4, "21:58", 12), index="vpn", sourcetype="securegate:auth", appliance="SG-HOU-01", user=W.ROGUE, src_ip=W.CONTRACTOR_IP,
            profile="Standard-MFA", result="success", reason="MFA approved (registered device)")
    elif kind == "webshell":
        add(_time=W.cst(W.WED4, "21:58", 12), index="sgweb", sourcetype="securegate:web", appliance="SG-HOU-01", src_ip=W.CONTRACTOR_IP, method="POST",
            uri="/remote/clientless/assets/sgcache.php", status=200, bytes=2210, user_agent="Mozilla/5.0")
    else:                                 # a host the sweep missed, still running the loader
        add(_time=W.cst(W.WED4, "21:58", 12), index="edr", sourcetype="edr:process", host=who, user="NT AUTHORITY\\SYSTEM", process="rundll32.exe",
            parent="taskeng.exe", cmdline="rundll32.exe C:\\ProgramData\\TideSync\\tide.dll,Start", severity="low", note="TideSync task - check-in")
    # hands on keyboard: discovery, credential theft, spread
    first = "KST-DSP-121" if scope(F) == "limited" else "FS01"
    add(_time=W.cst(W.WED4, "22:47", 3), index="edr", sourcetype="edr:process", host=first, user=acct, process="AdFind.exe", parent="cmd.exe",
        cmdline='AdFind.exe -f "objectcategory=computer" -csv name operatingSystem', severity="medium", note="AD reconnaissance tool")
    if scope(F) == "wide":
        add(_time=W.cst(W.WED4, "23:31", 41), index="edr", sourcetype="edr:process", host="DC02", user=acct, process="ntdsutil.exe", parent="cmd.exe",
            cmdline='ntdsutil "ac i ntds" "ifm" "create full C:\\Windows\\Temp\\x" q q', severity="high", note="Domain database copied")
    # the backups
    if safe:
        for j in ("Nightly-Servers", "Nightly-FS01", "Immutable-Copy"):
            add(_time=W.cst(W.THU4, "00:31", 9), index="backup", sourcetype="vaultkeeper:audit", host="BKP01", user=W.ADMIN if scope(F) == "wide" else acct,
                action="delete_job", job=j, result="denied" if j == "Immutable-Copy" else "success",
                detail="Retention lock: immutable until 2026-11-30 - deletion refused" if j == "Immutable-Copy" else "Job and its restore points deleted")
        add(_time=W.cst(W.THU4, "00:33", 2), index="backup", sourcetype="vaultkeeper:audit", host="BKP01", user="backupadm-sa", action="login", job="-", result="failure",
            detail="Separate backup admin account - MFA required, not presented")
    else:
        for j in ("Nightly-Servers", "Nightly-FS01", "Weekly-Full"):
            add(_time=W.cst(W.THU4, "00:31", 9), index="backup", sourcetype="vaultkeeper:audit", host="BKP01", user=W.ADMIN if scope(F) == "wide" else acct,
                action="delete_job", job=j, result="success", detail="Job and its restore points deleted")
        add(_time=W.cst(W.THU4, "00:34", 40), index="backup", sourcetype="vaultkeeper:audit", host="BKP01", user=W.ADMIN if scope(F) == "wide" else acct,
            action="delete_repository", job="-", result="success", detail="Disk repository REPO-01 formatted")
    # encryption
    for k, h in enumerate(hit(F)):
        t = W.cst(W.THU4, "00:52") + k * 70 + rng.randint(0, 30)
        add(_time=t - 20, index="edr", sourcetype="edr:process", host=h, user="NT AUTHORITY\\SYSTEM", process="vssadmin.exe", parent="tl.exe",
            cmdline="vssadmin.exe delete shadows /all /quiet", severity="high", note="Shadow copies deleted")
        add(_time=t, index="edr", sourcetype="edr:file", host=h, user="NT AUTHORITY\\SYSTEM", process="tl.exe", action="mass_rename",
            files=rng.randint(800, 40000), extension=W.EXT, note=f"Ransom note {W.NOTE} written to every folder", severity="critical")
    # noise
    for _ in range(150):
        h = rng.choice(list(SERVERS) + list(DISPATCH))
        add(_time=t0 + rng.randint(0, 86000), index="edr", sourcetype="edr:process", host=h, user=rng.choice(["SYSTEM", "kpham", "jnguyen", "lortega"]),
            process=rng.choice(["svchost.exe", "OUTLOOK.EXE", "msedge.exe", "RouteMaster.exe", "MsMpEng.exe"]), parent="services.exe", cmdline="-", severity="info", note="")
    for _ in range(80):
        add(_time=t0 + rng.randint(0, 86000), index="vpn", sourcetype="securegate:auth", appliance="SG-HOU-01", user=rng.choice(["jnguyen", "aharris", "lortega", "mtorres", "kpham"]),
            src_ip=f"198.51.100.{rng.randint(30, 90)}", profile="Standard-MFA", result="success", reason="MFA approved (registered device)")
    for e in ev:
        raw(e)
    ev.sort(key=lambda e: e["_time"])
    return ev


_EV = {}


def ev_cached(F):
    k = (W.entry(F)[:2], bool(F.get("d1_contractor_ok")), bool(F.get("c8_prep")))
    if k not in _EV:
        _EV[k] = events(F)
    return _EV[k]


INTEL = {W.CONTRACTOR_IP: ("BRACKISH TIDE", "TLP:AMBER", f"{W.ISAC}, bulletin GCML-2026-152", "TideLock operator infrastructure, November 2026."),
         "tl.exe": ("BRACKISH TIDE", "TLP:AMBER", f"{W.ISAC}, bulletin GCML-2026-152", f"TideLock ransomware. Appends {W.EXT}; deletes shadow copies and backup jobs first.")}
ACTIONS = [
    ("isolate", "Isolate every host showing encryption, with EDR (keep them powered on)", "They're cut off from the network but keep running, memory intact."),
    ("account", "Disable the account the attackers are using, and revoke its sessions", "Their way around the network stops working."),
    ("block", f"Block {W.CONTRACTOR_IP} and drop all VPN sessions from it", "The attackers' link in is cut."),
    ("backup", "Disconnect BKP01 and the backup storage from the network", "Whatever backups are left can't be reached."),
    ("irp", "Activate the incident response plan: call Ironbark and Dana, and log it", "The IR retainer and the CISO are on the bridge by 02:00."),
    ("poweroff", "Power off every server in the data centre now", "Everything stops - including memory, and anything not yet encrypted that was fine."),
    ("reimage", "Start reimaging the encrypted servers immediately", "Evidence on them is overwritten before anyone looks."),
    ("contact", "E-mail the address in the ransom note to ask what they want", "The attackers now know someone is awake - and who."),
]
def need(F):
    return ["isolate", "account"] + ([] if W.entry(F)[0] == "residual" else ["block"]) + ["backup", "irp"]
REPORT = [
    F_text("acct", "Which account did the attackers work as?", "account name"),
    F_select("family", "Which ransomware?", [f"{W.FAMILY} (appends {W.EXT})", "LockBit (appends .lockbit)", "Akira (appends .akira)", "Not ransomware - a wiper"]),
    F_text("first", "On which host did encryption start? (the earliest mass rename)", "host"),
    F_text("count", "How many hosts show mass renames?", "number"),
    F_radio("backups", "What happened to the backups?",
            ["The daily jobs were deleted; the immutable copy refused deletion", "Every backup job and the disk repository were deleted",
             "Nothing - the attackers never touched the backup server at all", "The backups were encrypted along with all the servers"]),
    F_select("tech", "Deleting shadow copies and backup jobs is which ATT&CK technique?",
             ["T1490 Inhibit System Recovery", "T1486 Data Encrypted for Impact", "T1003.003 OS Credential Dumping: NTDS", "T1021.002 SMB/Windows Admin Shares"]),
    F_radio("why_on", "Why isolate the hosts rather than power them off?",
            ["Memory may hold keys, processes and evidence that power-off destroys", "Powering off a Windows server takes far longer than isolating it",
             "Isolated hosts keep encrypting, which shows how the ransomware works", "Power-off voids the cyber insurance policy for those servers"]),
    F_area("summary", "First incident report, for the bridge", "What, since when, how far, how they got in, what you've done.", 5),
]
KEYS = {f["id"] for f in REPORT}


def view(st, F, d):
    a = {"id": "IR-2026-011", "title": f"Mass file renames ({W.EXT}) and shadow copy deletion on several hosts", "severity": "Critical", "time": W.cst(W.THU4, "00:52"),
         "rule": "EDR: ransomware behaviour", "user": "-",
         "detail": "Starting 00:52 CST, hosts are renaming thousands of files and deleting shadow copies. Kestrel's data centre is on generator power."}
    idx = "index=edr (processes, file activity) · index=backup (VaultKeeper audit) · index=vpn · index=sgweb · index=wineventlog"
    return soc.desk(st, a, [["Now", "Thu 5 Nov 01:30 CST - Hurricane Odette made landfall at 23:10"], ["Window", "Last 24 hours"], ["Log sources", idx]],
                    {"title": "From the ISAC (GCML-2026-152)", "text": "TideLock, in the order it usually happens:", "rows": [
                        ["Way in", "VPN accounts without MFA; footholds left from earlier intrusions"], ["Before encrypting", "AD discovery, domain database copied, backups deleted"],
                        ["Encryption", f"tl.exe; shadow copies deleted; {W.NOTE} in every folder; {W.EXT}"]]},
                    idx, "index=edr severity=critical", ACTIONS, REPORT, hint="index=edr action=mass_rename | stats min(_time) as started count by host | sort started")


def _outcome(a):
    return {"isolate": "EDR isolates every host showing encryption. The renames stop spreading at 01:41.", "account": "Disabled; every session revoked.",
            "block": f"{W.CONTRACTOR_IP} blocked; its VPN sessions dropped.", "backup": "BKP01 and the backup storage are off the network.",
            "irp": "IR-2026-011 opened. Ironbark's on-call joins the bridge at 01:58.", "poweroff": "Every server goes dark. Memory - and any keys in it - are gone.",
            "reimage": "Three servers are being wiped. Ironbark asks you to stop: that was the evidence.", "contact": "The reply comes in four minutes: 'Glad you're awake. Check the leak site.'"}[a]


def act(st, op, body, F, d):
    return soc.act(st, op, body, lambda: ev_cached(F), NOW, INTEL, ACTIONS, _outcome, KEYS)


def grade(st, F):
    a = st.get("answers") or {}
    acts = set(st.get("actions") or [])
    safe = bool(F.get("c8_prep"))
    R = REPORT
    hosts = hit(F)
    items = [g_eq("The account", a.get("acct"), account(F), 10, f"{account(F)} - every hands-on-keyboard step ran as it."),
             g_eq("The ransomware", a.get("family"), R[1]["options"][0], 5, ""),
             g_eq("Where it started", (a.get("first") or "").upper(), hosts[0].upper(), 8, f"{hosts[0]} at 00:52."),
             g_eq("How many hosts", a.get("count"), str(len(hosts)), 8, ", ".join(hosts) + "."),
             g_eq("The backups", a.get("backups"), R[4]["options"][0 if safe else 1], 12,
                  "The retention lock refused the deletion - October's hardening paid off." if safe else "Everything on the disk array is gone."),
             g_eq("The technique", a.get("tech"), R[5]["options"][0], 5, ""),
             g_eq("Isolate, don't power off", a.get("why_on"), R[6]["options"][0], 6, "")]
    req = need(F)
    per = round(36 / len(req), 1)
    why = {"isolate": "Stops the spread, keeps the evidence.", "account": "Their identity on the network.", "block": "Their way in.",
           "backup": "Protect what's left.", "irp": "A ransomware incident needs the whole IR team, now."}
    for k in req:
        items.append((next(x[1] for x in ACTIONS if x[0] == k), per if k in acts else 0, per, why[k]))
    bad = [k for k in ("poweroff", "reimage", "contact") if k in acts]
    items.append(("Nothing that destroys evidence or tips them off", 0 if bad else 6, 6,
                  "Powering off, reimaging and e-mailing the attackers each cost evidence or leverage." if bad else ""))
    items.append(g_keywords("First report", a.get("summary"), [[W.FAMILY, "ransomware"], ["00:52"], [account(F)], ["isolat", "contain"]], 4, ""))
    return items, {"d2_scope": scope(F), "d2_backups_safe": safe, "d2_contained": {"isolate", "account"} <= acts, "d2_powered_off": "poweroff" in acts}


def consequences(F):
    out = [f"TideLock reached {len(hit(F))} hosts before it was stopped." + (" The domain controllers held." if F.get("d2_scope") == "limited"
                                                                              else " DC02's domain database was copied first.")]
    out.append("The immutable backup copy survived." if F.get("d2_backups_safe") else "The backups on the disk array are gone.")
    if F.get("d2_powered_off"):
        out.append("Every server was powered off - Ironbark will have to work without memory images.")
    return out


def story(F):
    return [f"TideLock hit Kestrel during {W.STORM}'s landfall: {F.get('d2_scope')} damage, backups " + ("intact." if F.get("d2_backups_safe") else "destroyed.")]


def mentor(st, F):
    return ("Searches run: " + (" || ".join(st.get("history", [])[-5:]) or "none") + "\nResponse actions taken: " + (", ".join(st.get("actions", [])) or "none"))
