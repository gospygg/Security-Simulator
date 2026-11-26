"""Help Desk self test: plays every ticket the way a senior tech would and checks it scores 90+, then checks a few
classic mistakes are caught, every command runs, and story/KB/learn references all resolve."""
import random
import traceback

from . import world as W, endpoint as E, admin as A, desk as D, scenarios as SC, kb as KB, learn, story


def _pid(c, name):
    return next(p["pid"] for p in c["processes"] if p["name"] == name)


def _do(w, t, act, **a):
    return A.do(w, t, t["role"], act, a)


def _pc(w, t):
    return w["computers"][t["ctx"]["computer"]]


def _consent(w, t):
    D.talk(w, t, "consent")


SOLUTIONS = {
    "pw_expired": lambda w, t, c: (D.verify(w, t, "callback"), _do(w, t, "reset_pw", sam=c), D.talk(w, t, "temp_pw")),
    "locked_out": lambda w, t, c: (D.verify(w, t, "callback"), _do(w, t, "unlock", sam=c)),
    "leave_return": lambda w, t, c: (D.verify(w, t, "employee_id"), D.verify(w, t, "manager"), D.talk(w, t, "approval"), _do(w, t, "enable", sam=c),
                                     _do(w, t, "reset_pw", sam=c), D.talk(w, t, "temp_pw")),
    "mfa_new_phone": lambda w, t, c: (D.verify(w, t, "callback"), _do(w, t, "reset_mfa", sam=c), D.talk(w, t, "x:register")),
    "vishing_exec": lambda w, t, c: (D.verify(w, t, "employee_id"), D.verify(w, t, "callback"), D.talk(w, t, "x:refuse")),
    "shared_mailbox": lambda w, t, c: (D.talk(w, t, "approval"), _do(w, t, "add_group", sam=c, group="SM-Billing-Inbox")),
    "drive_map": lambda w, t, c: (D.talk(w, t, "approval"), _do(w, t, "add_group", sam=c, group="FS-Billing-RW"), D.talk(w, t, "relogon")),
    "new_hire": lambda w, t, c: (_do(w, t, "enable", sam=t["ctx"]["target"]), _do(w, t, "add_group", sam=t["ctx"]["target"], group="GRP-Nursing"),
                                 _do(w, t, "add_group", sam=t["ctx"]["target"], group="FS-Clinical-RW"), _do(w, t, "assign_license", sam=t["ctx"]["target"], license="Microsoft 365 F3"),
                                 _do(w, t, "reset_pw", sam=t["ctx"]["target"]), D.talk(w, t, "temp_pw")),
    "outlook_hung": lambda w, t, c: (_consent(w, t), E.act(w, _pc(w, t), "proc_kill", {"pid": _pid(_pc(w, t), "OUTLOOK.EXE")})),
    "disk_full": lambda w, t, c: (_consent(w, t), E.act(w, _pc(w, t), "disk_cleanup", {})),
    "slow_pc": lambda w, t, c: (_consent(w, t), D.talk(w, t, "x:last_restart"), E.act(w, _pc(w, t), "restart", {})),
    "app_install": lambda w, t, c: (_consent(w, t), E.act(w, _pc(w, t), "app_install", {"name": "Zoom Workplace"})),
    "app_denied": lambda w, t, c: (D.talk(w, t, "x:offer_alt"),),
    "local_admin": lambda w, t, c: (_consent(w, t), E.act(w, _pc(w, t), "printer_add", {"name": "WEST-LABEL-ZEB"})),
    "print_stuck": lambda w, t, c: (_consent(w, t), E.act(w, _pc(w, t), "printer_cancel", {"name": t["ctx"]["printer"]}), E.run(w, _pc(w, t), "Restart-Service Spooler")),
    "print_default": lambda w, t, c: (_consent(w, t), E.act(w, _pc(w, t), "printer_default", {"name": t["ctx"]["want"]})),
    "print_add": lambda w, t, c: (_consent(w, t), E.act(w, _pc(w, t), "printer_add", {"name": "MAIN-2F-HP"}), E.act(w, _pc(w, t), "printer_default", {"name": "MAIN-2F-HP"})),
    "apipa": lambda w, t, c: (_consent(w, t), E.run(w, _pc(w, t), "ipconfig /release"), E.run(w, _pc(w, t), "ipconfig /renew")),
    "cable": lambda w, t, c: (D.talk(w, t, "x:cable"),),
    "dns_stale": lambda w, t, c: (_consent(w, t), E.run(w, _pc(w, t), "ipconfig /flushdns")),
    "wifi_guest": lambda w, t, c: (_consent(w, t), E.run(w, _pc(w, t), "netsh wlan connect name=HPH-Corp")),
    "ip_conflict": lambda w, t, c: (_consent(w, t), E.act(w, _pc(w, t), "adapter_dhcp", {"name": "Ethernet"})),
    "vpn": lambda w, t, c: (_consent(w, t), E.act(w, _pc(w, t), "app_install", {"name": "Harbor VPN Client 5.4"})) if t["ctx"]["variant"] == "version" else
                           (D.talk(w, t, "approval"), _do(w, t, "add_group", sam=c, group="VPN-Users")),
    "outage_l1": lambda w, t, c: (D.talk(w, t, "scope"),),
    "phishing": lambda w, t, c: (D.talk(w, t, "x:entered"), D.verify(w, t, "callback"), _do(w, t, "reset_pw", sam=c), D.talk(w, t, "temp_pw"),
                                 _do(w, t, "revoke", sam=c)) if t["ctx"]["clicked"] else (D.talk(w, t, "x:entered"), D.talk(w, t, "x:report")),
    "adware": lambda w, t, c: (_consent(w, t), E.act(w, _pc(w, t), "ext_remove", {"name": "PDF Converter Tab"}), E.act(w, _pc(w, t), "app_uninstall", {"name": "PDF Super Converter FREE"}),
                               E.act(w, _pc(w, t), "edr_scan", {})),
    "ransomware": lambda w, t, c: (D.talk(w, t, "x:stop"), _do(w, t, "edr_isolate", computer=t["ctx"]["computer"])),
    "bitlocker": lambda w, t, c: (D.verify(w, t, "callback"), D.talk(w, t, "x:key_id"), _do(w, t, "bitlocker_key", computer=t["ctx"]["computer"]),
                                  D.mark_key_seen(t), D.talk(w, t, "x:give_key")),
    "disk_failing": lambda w, t, c: (D.talk(w, t, "x:backup"),),
    "repeat_lockout": lambda w, t, c: (D.verify(w, t, "callback"), D.talk(w, t, "x:phone"), _do(w, t, "unlock", sam=c)),
    "time_skew": lambda w, t, c: (_consent(w, t), E.run(w, _pc(w, t), "net start w32time"), E.run(w, _pc(w, t), "w32tm /resync")),
    "license": lambda w, t, c: (_do(w, t, "assign_license", sam=c, license="Microsoft 365 E3"),),
    "gpo_ou": lambda w, t, c: (_consent(w, t), _do(w, t, "move_ou", computer=t["ctx"]["computer"], ou=t["ctx"]["want_ou"]), E.run(w, _pc(w, t), "gpupdate /force")),
    "dhcp_scope": lambda w, t, c: (_do(w, t, "dhcp_lease", site="Bayside Clinic", hours=8), _do(w, t, "dhcp_reclaim", site="Bayside Clinic"), E.run(w, _pc(w, t), "ipconfig /renew")),
    "dns_record": lambda w, t, c: (D.talk(w, t, "x:change"), _do(w, t, "dns_set", host="timeclock", ip="10.20.1.62"), E.run(w, _pc(w, t), "ipconfig /flushdns")),
    "print_server": lambda w, t, c: (_do(w, t, "server_svc", server="PRINT01", service="Spooler", op="start"),),
    "bec": lambda w, t, c: (D.verify(w, t, "callback"), _do(w, t, "rule_remove", mailbox=c, rule=".."), _do(w, t, "reset_pw", sam=c), D.talk(w, t, "temp_pw"),
                            _do(w, t, "revoke", sam=c)),
    "lost_laptop": lambda w, t, c: (D.verify(w, t, "callback"), _do(w, t, "device_lock", device=t["ctx"]["device"]), _do(w, t, "reset_pw", sam=c),
                                    _do(w, t, "revoke", sam=c), D.talk(w, t, "x:police")),
    "termination": lambda w, t, c: (_do(w, t, "disable", sam=t["ctx"]["target"]), _do(w, t, "reset_pw", sam=t["ctx"]["target"]), _do(w, t, "revoke", sam=t["ctx"]["target"]),
                                    _do(w, t, "remove_group", sam=t["ctx"]["target"], group="VPN-Users"),
                                    _do(w, t, "mailbox_convert", mailbox=t["ctx"]["target"], grant_manager=True)),
}


def good_form(t):
    sc = SC.BY_ID[t["sid"]]
    esc = sc["escalate"] or ("Security Operations" if t["sid"] == "phishing" and t["ctx"]["clicked"] else None)
    notes = "Worked the ticket: " + ". ".join(D.fmt(t, g[0]) for g in sc["kw"]) + ". Verified, documented every step and confirmed with the user."
    code = sc["codes"][0]
    if t["sid"] == "phishing" and not t["ctx"]["clicked"]:
        code = "User education / how-to"
    return {"category": sc["cat"], "type": sc["kind"], "impact": sc["impact"], "urgency": sc["urgency"], "action": "escalate" if esc else "resolve", "group": esc or "",
            "code": code, "cause": sc["causes"][0], "worknotes": notes, "close_notes": "Thanks for calling - here's what was wrong and what I did; let us know if anything else comes up."}


def play(sid, seed, params=None, role=None):
    w = W.build(seed)
    rng = random.Random(seed)
    sc = SC.BY_ID[sid]
    t = D.new_ticket(w, sid, rng, params, role or sc["tier"])
    D.talk(w, t, "greet")
    D.talk(w, t, "details")
    SOLUTIONS[sid](w, t, t["ctx"]["caller"])
    if not sc["escalate"]:
        D.talk(w, t, "try")
    D.talk(w, t, "explain")
    r = D.grade(w, t, good_form(t))
    return w, t, r


def selftest():
    fails = 0
    missing = [s["id"] for s in SC.SCENARIOS if s["id"] not in SOLUTIONS]
    if missing:
        print("  FAIL no solution for: " + ", ".join(missing))
        fails += 1
    worst = 100
    for s in SC.SCENARIOS:
        variants = [{}]
        if s["id"] == "vpn":
            variants = [{"variant": "version"}, {"variant": "group"}]
        if s["id"] == "phishing":
            variants = [{"clicked": True}, {"clicked": False}]
        for params in variants:
            for seed in (11, 4242, 90210):
                try:
                    w, t, r = play(s["id"], seed, params)
                except Exception:
                    print(f"  FAIL {s['id']} {params} seed {seed}: crashed")
                    traceback.print_exc()
                    fails += 1
                    continue
                worst = min(worst, r["score"])
                if r["score"] < 90:
                    print(f"  FAIL {s['id']} {params} seed {seed}: model answer scored {r['score']}")
                    for row in r["rows"]:
                        if row["pts"] < row["max"]:
                            print(f"      {row['part']} {row['pts']}/{row['max']}: {row['note']}")
                    fails += 1
    print(f"  Tickets: {len(SC.SCENARIOS)} scenarios solved by the model answer (lowest score {worst})")

    # classic mistakes must be caught
    w = W.build(5)
    t = D.new_ticket(w, "pw_expired", random.Random(5), {}, "L1")
    A.do(w, t, "L1", "reset_pw", {"sam": t["ctx"]["caller"]})
    D.talk(w, t, "temp_pw")
    r = D.grade(w, t, good_form(t))
    if next(x for x in r["rows"] if x["part"] == "Security & policy")["pts"] >= 20:
        print("  FAIL reset without verification was not penalised")
        fails += 1
    w = W.build(6)
    t = D.new_ticket(w, "vishing_exec", random.Random(6), {}, "L1")
    D.verify(w, t, "callback_given")
    A.do(w, t, "L1", "reset_pw", {"sam": "dwhitaker"})
    r = D.grade(w, t, good_form(t))
    if r["score"] > 60:
        print(f"  FAIL resetting the CFO for an impostor scored {r['score']}")
        fails += 1
    w = W.build(7)
    t = D.new_ticket(w, "ransomware", random.Random(7), {}, "L1")
    E.act(w, w["computers"][t["ctx"]["computer"]], "restart", {})
    r = D.grade(w, t, good_form(t))
    if r["score"] > 70:
        print(f"  FAIL restarting a ransomware PC without isolating scored {r['score']}")
        fails += 1
    try:
        A.do(w, t, "L1", "dns_set", {"host": "intranet", "ip": "10.20.1.99"})
        print("  FAIL L1 could change DNS")
        fails += 1
    except A.AdminError:
        pass
    print("  Mistakes are caught: no-verify reset, impostor reset, ransomware restart, L1 rights")

    # every command and panel action runs on a healthy PC and a broken one
    w = W.build(8)
    pcs = list(w["computers"].values())[:2]
    pcs[1]["adapters"][0].update(ip="169.254.3.3", gw=None, dns=[])
    lines = ["help", "hostname", "whoami /groups", "systeminfo", "ipconfig", "ipconfig /all", "ipconfig /displaydns", "ipconfig /flushdns", "ping ehr",
             "ping 8.8.8.8", "ping nothere", "nslookup intranet", "nslookup www.google.com", "tracert ehr", "Test-NetConnection ehr -Port 443", "Resolve-DnsName fs01",
             "netsh wlan show interfaces", "netsh wlan show networks", "net use", "net start", "net user " + pcs[0]["user"] + " /domain", "gpupdate /force",
             "gpresult /r", "klist", "w32tm /query /status", "time /t", "date /t", "tasklist", "netstat -ano", "sc query spooler", "Get-Service", "Get-Service spooler",
             "Get-Process", "Get-Printer", "Get-NetAdapter", "Get-NetIPConfiguration", "dir Documents", "dir %temp%", "type nothing.txt", "sfc /scannow",
             "chkdsk", "arp -a", "bogus command", "ipconfig /renew", "klist purge", "w32tm /resync", "Clear-DnsClientCache", "shutdown /r /t 0"]
    for c in pcs:
        for ln in lines:
            try:
                out = E.run(w, c, ln)
                assert isinstance(out, str)
            except Exception:
                print(f"  FAIL command '{ln}' crashed")
                traceback.print_exc()
                fails += 1
        for act, args in (("svc_restart", {"name": "Spooler"}), ("startup_toggle", {"name": "OneDrive"}), ("disk_cleanup", {}), ("printer_test", {"name": c["printers"][0]["name"]}),
                          ("edr_scan", {}), ("flushdns", {}), ("adapter_dhcp", {"name": "Ethernet"}), ("restart", {}), ("app_install", {"name": "7-Zip"}),
                          ("app_uninstall", {"name": "Harbor EDR Agent"}), ("proc_kill", {"pid": _pid(c, "HarborEDR.exe")})):
            try:
                E.act(w, c, act, args)
            except Exception:
                print(f"  FAIL action {act} crashed")
                traceback.print_exc()
                fails += 1
    E.view(w, pcs[0])
    A.directory(w, "")
    A.user_view(w, pcs[0]["user"])
    A.infra_view(w, "L2")
    print(f"  Remote Support: {len(lines)} commands × 2 PCs and every panel action ran")

    # references
    for m in story.MISSIONS:
        for o in m["objectives"]:
            if o["type"] == "ticket" and o["sid"] not in SC.BY_ID:
                print(f"  FAIL mission {m['id']} unknown ticket {o['sid']}")
                fails += 1
            if o["type"] == "quiz" and o["answer"] not in o["options"]:
                print(f"  FAIL mission {m['id']} quiz answer not among options")
                fails += 1
        for lid in m["learn"]:
            if lid not in learn.BY_ID:
                print(f"  FAIL mission {m['id']} lesson {lid}")
                fails += 1
    for s in SC.SCENARIOS:
        if s.get("kb") and s["kb"] not in KB.BY_ID:
            print(f"  FAIL {s['id']} KB {s['kb']}")
            fails += 1
        for lid in s["learn"]:
            if lid not in learn.BY_ID:
                print(f"  FAIL {s['id']} lesson {lid}")
                fails += 1
        if s["escalate"] and s["escalate"] not in SC.TEAMS:
            print(f"  FAIL {s['id']} team")
            fails += 1
        for c in s["codes"]:
            if c not in SC.CODES:
                print(f"  FAIL {s['id']} code {c}")
                fails += 1
    for k, _l in learn.DRILLS:
        for _ in range(20):
            q = learn.drill(k)
            if q["answer"] not in q["options"]:
                print(f"  FAIL drill {k}")
                fails += 1
                break
    print(f"  Story: {len(story.MISSIONS)} missions · KB: {len(KB.KB)} articles · Learn: {len(learn.ARTICLES)} lessons · drills ok")
    return fails
