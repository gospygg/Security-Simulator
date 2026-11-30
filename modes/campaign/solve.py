"""Campaign self test.

1. Separation: the campaign must never touch another mode. No campaign file (server or browser) may import another mode's package or call
   another mode's API. This is a hard rule, so it's checked on every self test.
2. The whole campaign can be played to 100% through every branch: each beat's choices change later beats, and whatever an earlier beat left
   behind, a later beat can still be done perfectly.
3. The evidence each answer needs is really findable (SPL searches, packet filters, the script's hidden test).
4. Checkpoints gate the next act: fail and the next beat stays locked; pass and it opens.
Runs on an in-memory save - the real save/campaign/progress.json is never read or written.
"""
import os
import re

from core import spl
from . import prologue as P, world as W
from .beats import ORDER, a1, a2, a3, a4, a5, a6, a7, a8, b1, b2, b3, b4, b5, b6, b7, b8, b9, c1, c2, c3, c4, c5, c6, c7, c8, c9, d1, d2, d3, d4, d5, d6, d7, d8, d9, e1, e2, e3, tt

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(os.path.dirname(HERE))
OTHER = ["soc", "script", "academy", "appsec", "helpdesk", "vuln", "forensics", "ir", "examprep", "pentest"]
MODEL_A4 = r'''import re
text = open("headers.txt", encoding="utf-8").read() + "\n" + open("proxy.log", encoding="utf-8").read()
out = set()
for ip in re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", text):
    if not ip.startswith(("10.", "127.")):
        out.add(ip)
for d in re.findall(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)", text) + re.findall(r"https?://([^/\s:]+)", text):
    d = d.lower()
    if d == "kestrel.example" or d.endswith(".kestrel.example") or re.fullmatch(r"[\d.]+", d):
        continue
    out.add(d)
for x in sorted(out):
    print(x)
'''


def separation():
    bad = []
    files = [os.path.join(r, f) for r, _d, fs in os.walk(HERE) if "__pycache__" not in r for f in fs if f.endswith(".py")]
    sd = os.path.join(APP, "static", "campaign")
    files += [os.path.join(sd, f) for f in os.listdir(sd) if f.endswith((".js", ".css"))] if os.path.isdir(sd) else []
    for fp in files:
        src = open(fp, encoding="utf-8").read()
        name = os.path.relpath(fp, APP)
        for m in OTHER:
            pats = [rf"from\s+modes\.{m}\b", rf"import\s+modes\.{m}\b", rf"from\s+\.\.\.?{m}\b", rf"modeApi\(\s*[\"']{m}[\"']", rf"/api/{m}/",
                    rf"/static/{m}/", rf"store\.(load|save|reset|mode_dir)\(\s*[\"']{m}[\"']"]
            for pat in pats:
                if re.search(pat, src):
                    bad.append(f"{name} touches mode '{m}' ({pat})")
    return bad


# ------------------------------------------------------------------------------------------------ model play, beat by beat
MODEL_C4 = r"""import csv
from datetime import datetime
tot = {}
with open("removable.csv", newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        t = datetime.fromisoformat(r["time"])
        if t.weekday() >= 5 or t.hour < 7 or t.hour >= 19:
            tot[r["user"]] = tot.get(r["user"], 0) + int(r["bytes"])
big = sorted([(u, b) for u, b in tot.items() if b >= 50_000_000], key=lambda x: (-x[1], x[0]))
for u, b in big:
    print(f"{u} {b / 1_000_000:.1f}")
print(f"TOTAL: {len(big)}")
"""
MODEL_D5 = r"""import csv
CUTOFF = "2026-11-04T21:58:00"
best, servers = {}, set()
with open("catalog.csv", newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        servers.add(r["server"])
        if r["status"] != "ok" or r["time"] >= CUTOFF:
            continue
        cand = (r["time"], r["location"])
        cur = best.get(r["server"])
        if cur is None or cand[0] > cur[0] or (cand[0] == cur[0] and cand[1] < cur[1]):
            best[r["server"]] = cand
for s in sorted(best):
    print(s, best[s][0], best[s][1])
for s in sorted(servers - set(best)):
    print("MISSING:", s)
print("TOTAL:", len(best))
"""
MODEL_B2 = r"""import csv
hosts = set()
with open("autoruns.csv", newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        blob = (r["name"] + " " + r["path"] + " " + r["command"]).lower()
        if "tidesync" in blob or "tide.dll" in r["command"].lower():
            hosts.add(r["host"])
for h in sorted(hosts):
    print(h)
print(f"TOTAL: {len(hosts)}")
"""


def _ans(C, values):
    C.api("act", {"op": "answers", "values": values})


def play_p1(C, ch):
    for k in ch.get("say", ["v_callback", "q_approved", "q_unusual", "q_signing", "a_deny"]):
        C.api("act", {"op": "say", "id": k})
    for a in ch.get("p1_actions", ["revoke", "reset", "mfa"]):
        C.api("act", {"op": "account", "action": a})
    C.api("act", {"op": "ticket", "values": {"category": "Security incident", "priority": "P2 - High", "route": "Escalate to the SOC", "ip": P.ATTACKER_IP,
                                             "notes": f"Rosa approved one push at 06:52 from {P.ATTACKER_IP}. Revoked sessions, reset password."}})


def play_p2(C, ch):
    need, _ = P.p2_need(C._data["flags"])
    for a in sorted(need):
        C.api("act", {"op": "respond", "action": a})
    _ans(C, {"ip": P.ATTACKER_IP, "did": ["rule", "download", "search"], "rule": P.RULE, "fwd": P.FWD, "targeted": P.TARGETED, "actor": "BRACKISH TIDE",
             "disp": P.DISPOSITIONS[0], "sev": "High", "tech": P.TECHNIQUES[0],
             "summary": f"MFA fatigue from {P.ATTACKER_IP}; inbox rule forwarding invoice mail to {P.FWD}; actor BRACKISH TIDE."})


def play_a1(C, ch):
    for a in ch.get("a1_actions", a1.REQUIRED + ["nrd"]):
        C.api("act", {"op": "respond", "action": a})
    _ans(C, {"sender": W.PHISH_FROM, "delivered": "20", "clicked": a1.CLICKED, "submitted": a1.SUBMITTED, "host": "KST-FIN-022", "technique": a1.REPORT[5]["options"][1],
             "summary": f"Phishing from {W.PHISH_DOMAIN}. Three passwords given away; KST-FIN-022 (kpham) ran the loader. Isolated it and contained the rest."})


def play_a2(C, ch):
    for k in ch.get("a2_say", ["q_where", "q_number", "v_callback", "a_refuse"]):
        C.api("act", {"op": "say", "id": k})
    for a in ch.get("a2_actions", ["flag"]):
        C.api("act", {"op": "account", "action": a})
    C.api("act", {"op": "ticket", "values": {"category": "Security incident", "priority": "P2 - High", "route": "Escalate to the SOC", "phone": W.VISH_PHONE,
                                             "notes": "Caller impersonating Greg Hollis from (409) 555-0173. Callback to the number on file reached the real Greg."}})


def play_a3(C, ch):
    F = C._data["flags"]
    _ans(C, {"domain": W.C2_DOMAIN, "ip": W.C2_IP, "interval": "About every 60 seconds", "uri": "/api/v2/sync", "what": a3.WHAT[0], "data": a3.DATA_ANS[a3.branch(F)],
             "filter": "http.request && ip.dst == 203.0.113.88", "next": a3.NEXT[0], "summary": "cdn-sync.example every 60 seconds, Base64 host registration from KST-FIN-022."})


def play_a4(C, ch):
    C.api("act", {"op": "run", "code": ch.get("a4_code", MODEL_A4)})
    _ans(C, {"q1": a4.Q1[2], "q2": a4.Q2[1]})


def play_a5(C, ch):
    v = {bid: tech for bid, _t, tech in a5.BEHAV} | {"d_" + k: val for k, val in a5.DIAMOND.items()}
    v |= {"share": sorted(a5.SHARE_OK), "tlp_out": a5.TLP[1], "note": "A financially motivated group running invoice fraud through phishing and MFA push "
                                                                        "fatigue. The ISAC says it returns for data theft and ransomware."}
    _ans(C, v)


def play_a6(C, ch):
    fast = ch.get("a6_fast", True)
    _ans(C, {"appl": ["hou", "lab"], "why": sorted(a6.WHY_OK), "mitig": a6.MITIG[0] if fast else a6.MITIG[3], "type": a6.TYPES[2] if fast else a6.TYPES[1],
             "window": a6.WINDOWS[0] if fast else a6.WINDOWS[2], "approvers": sorted(a6.APPR_OK),
             "backout": "Take a configuration backup first; if it fails, roll back to 9.2.3 and restore the backup.", "after": sorted(a6.AFTER_OK)})


def play_a7(C, ch):
    F = C._data["flags"]
    B = a7.branch(F)
    for a in sorted(a7.need(F)):
        C.api("act", {"op": "respond", "action": a})
    _ans(C, {"ips": "41", "who": a7.OPTS_OK[0] if B["foothold"] else a7.OPTS_OK[3], "why": a7.WHYS[0], "probe": a7.PROBE[3] if B["webshell"] else a7.PROBE[1],
             "scanner": a7.PROBE_IP, "summary": "Password spray from 203.0.113.100-140; Fleet-Legacy has no MFA. Exploit of 41188 read sys.conf from 192.0.2.150."})


def play_a8(C, ch):
    st = C._data["session"]["state"]
    wrong = ch.get("a8_wrong", 0)
    v = {}
    for k, q in enumerate(st["qs"]):
        opts = a8.POOL[q["i"]][2]
        v[f"q{k}"] = opts[1 if k < wrong else 0]
    _ans(C, v)


def play_b1(C, ch):
    F = C._data["flags"]
    for a in b1.REQUIRED:
        C.api("act", {"op": "respond", "action": a})
    _ans(C, {"client": W.FIN022[1], "roasted": list(W.ROASTED), "used": "svc_backup", "tasks": b1.infected(F), "rogue": W.ROGUE, "creator": "svc_backup",
             "c2": W.C2B_DOMAIN, "why": b1.REPORT[7]["options"][0],
             "summary": f"Kerberoasting (RC4 4769) from KST-FIN-022; svc_backup cracked; TideSync scheduled tasks; rogue account {W.ROGUE}."})


def play_b2(C, ch):
    C.api("act", {"op": "run", "code": ch.get("b2_code", MODEL_B2)})
    _ans(C, {"q1": b2.Q1[0], "q2": b2.Q2[0]})


def play_b3(C, ch):
    F = C._data["flags"]
    skip = set(ch.get("b3_skip", []))
    for obj, acts, _l, _w in b3.need(F):
        if obj not in skip:
            C.api("act", {"op": "obj_act", "obj": obj, "action": acts.split("|")[0]})
    C.api("act", {"op": "obj_act", "obj": "jsmith", "action": "disable"})
    _ans(C, {"how": b3.REPORT[0]["options"][1], "principle": "Least privilege", "mitig": ["long", "aes", "gmsa", "mon"], "delete": b3.REPORT[3]["options"][0],
             "notes": f"Disabled {W.ROGUE}, removed svc_backup's delegation, new passwords and AES only for the roasted accounts."})


def play_b4(C, ch):
    C.api("act", {"op": "send", "raw": b4.TEMPLATES[0]["raw"]})
    other = next(i for i in range(51800, 51990) if b4.shipment(i)["customer_id"] != "CUST-9001")
    C.api("act", {"op": "send", "raw": f"GET /api/shipments/{other} HTTP/1.1\nHost: {W.PORTAL}\nAuthorization: Bearer {b4.TOKEN}"})
    R = b4.REPORT
    _ans(C, {"vuln": R[0]["options"][0], "owasp": R[1]["options"][0], "cwe": R[2]["options"][0], "evidence": str(other), "fix": R[4]["options"][0],
             "abused": R[5]["options"][0], "who": "CUST-9314", "impact": ["scam", "theft", "priv"],
             "summary": f"IDOR (broken access control): any token reads any shipment. CUST-9314 scraped from {W.SCRAPER_IP}. Fix: check the owner server-side."})


def play_b5(C, ch):
    _ans(C, {"top": sorted(b5.TOP), "app01": b5.APP01_OPTS[0], "prn": b5.PRN_OPTS[0], "owner": b5.OWNERS[0], "expiry": b5.EXPIRY[0], "comp": ["vlan", "acl", "telnet", "mon"],
             "bmt": b5.BMT_OPTS[0], "cvss": "Environmental", "metric": b5.METRIC[0], "notes": "BKP01 backup first, then the portal IDOR, then Kerberos on DC01."})


def play_b6(C, ch):
    F = C._data["flags"]
    R = b6.REPORT
    _ans(C, {"hash": R[0]["options"][0], "arrived": "2026-10-05 15:12:51", "saved_by": "OUTLOOK.EXE", "first": "cmd.exe", "persist": ["run", "task"], "roast": R[5]["options"][0],
             "staged": R[6]["options"][0 if F.get("a3_exfil") else 1], "volatile": R[7]["options"][0],
             "story": "Outlook attachment saved, ISO mounted, LNK ran cmd and rundll32; Run key and scheduled task for persistence; PowerShell Kerberoasting."})


def play_b7(C, ch):
    F = C._data["flags"]
    for inj in b7.injects(F):
        want = ch.get("b7_pick", {}).get(inj["id"], 0)
        C.api("act", {"op": "choose", "id": inj["id"], "opt": tt._perm(inj).index(want)})
    _ans(C, {"summary": "One window tonight: block C2 first, then accounts, then rebuild. krbtgt reset twice. Legal tells customers; insurer notified."})


def play_b8(C, ch):
    F = C._data["flags"]
    R = b8.residuals(F)
    for a in b8._needed(R):
        C.api("act", {"op": "respond", "action": a})
    _ans(C, {"hosts": R["beaconing"] or ["none"], "newc2": b8.C2C_DOMAIN if R["tipped"] else "none", "open": b8._open_truth(R),
             "verdict": b8.VERDICT[1] if b8._clean(R) else b8.VERDICT[0], "why_monitor": b8.REPORT[4]["options"][0],
             "summary": "Checked everything since 23:40 for C2 beacons; heightened monitoring for 30 days."})


def play_b9(C, ch):
    st = C._data["session"]["state"]
    wrong = ch.get("b9_wrong", 0)
    _ans(C, {f"q{k}": b9.POOL[q["i"]][2][1 if k < wrong else 0] for k, q in enumerate(st["qs"])})


def play_c1(C, ch):
    R = c1.REPORT
    _ans(C, {"source": c1.SOURCE[0], "why": ["seal", "dates", "drop"], "kind": "An insider with legitimate access", "need": ["dana", "legal", "hr"],
             "next": R[4]["options"][0], "summary": "RouteMaster's Full detail export - seal numbers and dock doors - after the fixes: an insider."})


def play_c2(C, ch):
    for a in ch.get("c2_actions", c2.REQUIRED + ["block"]):
        C.api("act", {"op": "respond", "action": a})
    R = c2.REPORT
    _ans(C, {"who": W.INSIDER, "report": "Full detail", "how": ["web", "usb"], "nights": "4", "serial": W.USB_SERIAL, "billing": R[5]["options"][0],
             "why_quiet": R[6]["options"][0], "summary": f"{W.INSIDER} ran Full detail at night, uploaded to {W.FILEDROP} and USB; hold and image preserved."})


def play_c3(C, ch):
    F = C._data["flags"]
    for inj in c3.injects(F):
        want = ch.get("c3_pick", {}).get(inj["id"], 0)
        C.api("act", {"op": "choose", "id": inj["id"], "opt": tt._perm(inj).index(want)})
    _ans(C, {"summary": "Monitoring under policy with Legal; need-to-know under a code name; HR-led interview Thursday; police referral is Legal's call."})


def play_c4(C, ch):
    C.api("act", {"op": "run", "code": ch.get("c4_code", MODEL_C4)})
    _ans(C, {"q1": c4.Q1[0], "q2": c4.Q2[0]})


def play_c5(C, ch):
    F = C._data["flags"]
    R = c5.REPORT
    _ans(C, {"rely": R[0]["options"][0], "first": c5.FIRST[0], "proof": ["usbstor", "lnk", "setupapi"], "cleaned": R[3]["options"][0 if F.get("c2_tipped") else 1],
             "buyer": R[4]["options"][0], "then": R[5]["options"][0],
             "story": f"SanDisk USB since 3 Oct, LNK files from Downloads, uploads to {W.FILEDROP}, buyer asked about backups."})


def play_c6(C, ch):
    F = C._data["flags"]
    for a in c6.needed(F):
        C.api("act", {"op": "respond", "action": a})
    R = c6.REPORT
    _ans(C, {"acct": W.INSIDER_APP_ACCT, "dest": W.INSIDER_EXT_MAIL, "runs": "5", "why_missed": R[3]["options"][0], "phone": R[4]["options"][0],
             "lessons": ["sso", "review", "sched", "dlpblock"], "summary": f"Disabled {W.INSIDER_APP_ACCT}, the scheduled job, and a selective Intune wipe."})


def play_c7(C, ch):
    _ans(C, {"dwell": "17", "contain": "3"} | {k: p for k, _t, p in c7.STEPS} | {"causes": ["rights", "local", "dlp", "sched"],
             "fixes": ["rbac", "sso", "block", "alert", "ueba"], "notify": c7.NOTIFY[0],
             "summary": "An insider exported RouteMaster data; contained with access removed; fixes to DLP and SSO."})


def play_c8(C, ch):
    _ans(C, {"kind": c8.KIND[0], "conf": c8.CONF[0], "links": ["isac", "wallet", "backup"], "next": c8.NEXT[0], "prep": ["restore", "watch"] if ch.get("c8_noprep") else ["offline", "admins", "restore", "watch"],
             "share": c8.SHARE[0], "summary": f"{W.BUYER} linked to BRACKISH TIDE with moderate confidence; ransomware next; backup hardening."})


def play_c9(C, ch):
    st = C._data["session"]["state"]
    _ans(C, {f"q{k}": c9.POOL[q["i"]][2][0] for k, q in enumerate(st["qs"])})


def play_d1(C, ch):
    _ans(C, {"plans": ["bcp", "drp", "comms"], "safety": d1.SAFETY[0], "first": d1.FIRST[0], "rto": d1.RTO_DEF[0],
             "comms": d1.COMMS[0], "tape": d1.TAPE[0 if ch.get("d1_tape", True) else 1], "contractor": d1.CONTRACTOR[0 if ch.get("d1_contractor", True) else 1],
             "summary": "BCP and DRP active; call tree and group text; staff safety first; evacuate when told."})


def play_d2(C, ch):
    F = C._data["flags"]
    for a in d2.need(F):
        C.api("act", {"op": "respond", "action": a})
    R = d2.REPORT
    hosts = d2.hit(F)
    _ans(C, {"acct": d2.account(F), "family": R[1]["options"][0], "first": hosts[0], "count": str(len(hosts)), "backups": R[4]["options"][0 if F.get("c8_prep") else 1],
             "tech": R[5]["options"][0], "why_on": R[6]["options"][0], "summary": f"TideLock ransomware from 00:52 as {d2.account(F)}; hosts isolated, contained."})


def play_d3(C, ch):
    F = C._data["flags"]
    R = d3._report(F)
    _ans(C, {"claim": R[0]["options"][0], "decide": d3.DECIDE[0], "checks": ["ofac", "insurer", "le", "restore", "verify"], "guarantee": d3.FACTS[0], "extortion": "Double extortion",
             "brief": f"TideLock ransomware; about {d3.stolen_gb(F)} GB taken; recovery from backup; the board must decide."})


def play_d4(C, ch):
    _ans(C, {"channel": d4.CHANNEL[0]} | dict(d4.RIGHT) | {"hold": d4.HOLD[0], "never": ["ransom", "who", "attrib", "promise"], "cadence": d4.CADENCE[0],
             "plan": "Out-of-band phones; one spokesperson, Lena; account managers for customers; updates at 09:00 and 17:00."})


def play_d5(C, ch):
    C.api("act", {"op": "run", "code": ch.get("d5_code", MODEL_D5)})
    F = C._data["flags"]
    _ans(C, {"q1": d5._questions(F)[0]["options"][0], "q2": d5.Q2[0]})


def play_d6(C, ch):
    _ans(C, dict(d6.RIGHT) | {"checks": ["isolated", "sweep", "patch", "creds", "edr"], "ntds": d6.NTDS[0],
                              "summary": "Active Directory first in the isolated clean network; sweep for persistence; reset krbtgt twice and every password."})


def play_d7(C, ch):
    _ans(C, {"mttd": "2:54", "mttc": "49", "down": "45"} | {k: r for k, _t, r in d7.METRICS} | {"board": ["impact", "status", "cause", "ask"], "order": d7.ORDER_[0],
             "summary": "Ransomware during the hurricane was contained and stopped; systems restored; we need investment decisions."})


def play_d8(C, ch):
    F = C._data["flags"]
    for inj in d8.injects(F):
        C.api("act", {"op": "choose", "id": inj["id"], "opt": tt._perm(inj).index(0)})
    _ans(C, {"summary": "What went well and what worked; MFA everywhere; immutable backup copies; each change has an owner."})


def play_d9(C, ch):
    st = C._data["session"]["state"]
    _ans(C, {f"q{k}": d9.POOL[q["i"]][2][0] for k, q in enumerate(st["qs"])})


def play_e1(C, ch):
    _ans(C, {k: r for k, _t, r in e1.STEPS} | {"external": ["summary", "data", "actions", "contact"], "retain": e1.RETAIN[0], "share": e1.SHARE[0], "std": e1.STD[0],
             "summary": "Phishing, Kerberoasting and credential theft, an insider, then TideLock ransomware; MFA and immutable backup fixes."})


def play_e2(C, ch):
    F = C._data["flags"]
    for inj in e2.injects(F):
        C.api("act", {"op": "choose", "id": inj["id"], "opt": tt._perm(inj).index(0)})
    _ans(C, {"summary": "MFA everywhere, immutable backup copies, a test every quarter, and third-party contractor controls."})


def play_e3(C, ch):
    st = C._data["session"]["state"]
    wrong = ch.get("e3_wrong", 0)
    v = {k: r for k, _t, r in e3.LAB1} | {k: r for k, _t, r in e3.LAB2} | {"l3": sorted(e3.LAB3_RIGHT)}
    v |= {f"q{k}": e3._pool(q["d"])[q["i"]][2][1 if k < wrong else 0] for k, q in enumerate(st["qs"])}
    _ans(C, v)


PLAY = {"p1": play_p1, "p2": play_p2, "a1": play_a1, "a2": play_a2, "a3": play_a3, "a4": play_a4, "a5": play_a5, "a6": play_a6, "a7": play_a7, "a8": play_a8, "b1": play_b1, "b2": play_b2, "b3": play_b3, "b4": play_b4, "b5": play_b5, "b6": play_b6, "b7": play_b7,
        "b8": play_b8, "b9": play_b9, "c1": play_c1, "c2": play_c2, "c3": play_c3, "c4": play_c4, "c5": play_c5, "c6": play_c6, "c7": play_c7,
        "c8": play_c8, "c9": play_c9, "d1": play_d1, "d2": play_d2, "d3": play_d3, "d4": play_d4, "d5": play_d5, "d6": play_d6, "d7": play_d7, "d8": play_d8,
        "d9": play_d9, "e1": play_e1, "e2": play_e2, "e3": play_e3}


TELL = 1.15      # the right answer may be at most 15% longer than the longest wrong one


def _fields(node, out):
    if isinstance(node, dict):
        if node.get("type") in ("radio", "select", "checks") and node.get("id"):
            out[node["id"]] = node["options"]
        else:
            for v in node.values():
                _fields(v, out)
    elif isinstance(node, list):
        for v in node:
            _fields(v, out)
    return out


def _tell(right, others):
    longest = max(len(o) for o in others)
    return len(right) > TELL * longest and len(right) - longest >= 8


def _tell_set(right, wrong):
    mr, mw = sum(map(len, right)) / len(right), sum(map(len, wrong)) / len(wrong)
    return mr > 1.25 * mw and mr - mw >= 10


def length_tells(C, b):
    """Questions where the right answer gives itself away by being the longest option. Checked on the model answers just submitted."""
    from .beats import BY_ID
    st, F = C._data["session"]["state"], C._data["flags"]
    fields = _fields(BY_ID[b].view(st, F, C._data), {})
    bad = [f for f, v in (st.get("answers") or {}).items() if f in fields and isinstance(v, str) and v in fields[f] and len(fields[f]) > 2
           and not BY_ID[b].META.get("gate") and _tell(v, [o for o in fields[f] if o != v])]
    for f, v in (st.get("answers") or {}).items():          # 'select all that apply': the right ones mustn't be the long ones
        if f in fields and isinstance(v, list) and fields[f] and isinstance(fields[f][0], dict):
            right = [o["text"] for o in fields[f] if o["id"] in v]
            wrong = [o["text"] for o in fields[f] if o["id"] not in v]
            if right and wrong and _tell_set(right, wrong):
                bad.append(f)
    mod = BY_ID[b]
    if hasattr(mod, "injects"):
        for inj in mod.injects(F):
            best = max(inj["opts"], key=lambda o: o[1])
            if _tell(best[0], [o[0] for o in inj["opts"] if o is not best]):
                bad.append(inj["id"])
    if hasattr(mod, "POOL"):
        bad += [f"pool {k}" for k, (_o, _q, opts, c, _e) in enumerate(mod.POOL) if _tell(opts[c], [o for j, o in enumerate(opts) if j != c])]
    return bad


def campaign(C, ch=None, until=None, tells=None):
    ch = ch or {}
    C._data = C._defaults({})
    out = {}
    for b in ORDER:
        C.api("start", {"beat": b})
        PLAY[b](C, ch)
        if tells is not None:
            tells += [f"{b}: {x}" for x in length_tells(C, b)]
        out[b] = C.api("finish", {})
        if b == until:
            break
    return out


def run():
    import modes.campaign as C
    fails = 0

    def fail(msg):
        nonlocal fails
        print("  FAIL", msg)
        fails += 1
    for b in separation():
        fail("separation: " + b)
    saved_data, saved_save = C._data, C._save
    C._save = lambda: None
    branches = [
        ("best path", {}, {"a3": "iso", "foothold": False, "webshell": False}),
        ("no isolation, C2 blocked, nothing reset", {"a1_actions": ["purge", "block_sender", "block_iso", "block_harvest", "block_c2"]}, {"a3": "blocked", "foothold": True}),
        ("nothing contained in beat 3, slow VPN change", {"a1_actions": ["purge"], "a6_fast": False}, {"a3": "live", "foothold": True, "webshell": True}),
        ("weak prologue, vished, script hard-coded", {"say": ["v_kba", "a_approve"], "p1_actions": [], "a2_say": ["v_kba", "a_reset"], "a2_actions": ["reset"],
                                                     "a4_code": "print('x')"}, {"vished": True}),
        ("sweep misses a host, piecemeal eviction, Greg left alone", {"b2_code": "print('FS01')\nprint('KST-FIN-022')\nprint('TOTAL: 2')", "b7_pick": {"timing": 1},
                                                                   "a2_say": ["v_kba", "a_reset"], "a2_actions": ["reset"], "b3_skip": ["ghollis"]},
         {"vished": True, "tipped": True, "left": True}),
        ("no backup hardening, no storm tape, contractor as asked", {"d1_tape": False, "d1_contractor": False, "c8_noprep": True}, {"rpo_days": True}),
        ("insider tipped off, case leaked", {"c2_actions": ["hold", "image", "case", "ask"], "c3_pick": {"circle": 1}}, {"insider_tipped": True}),
    ]
    try:
        tells = []
        campaign(C, {}, tells=tells)
        if tells:
            fail(f"{len(tells)} questions where the right answer is the longest option by far: " + ", ".join(tells))
        for name, ch, expect in branches:
            res = campaign(C, ch)
            F = C._data["flags"]
            for b, deb in res.items():
                perfect_expected = not ((b == "p1" and ch.get("say")) or (b == "a1" and ch.get("a1_actions")) or (b == "a2" and ch.get("a2_say"))
                                        or (b == "a4" and ch.get("a4_code")) or (b == "a6" and ch.get("a6_fast") is False)
                                        or (b == "b2" and ch.get("b2_code")) or (b == "b3" and ch.get("b3_skip")) or (b == "b7" and ch.get("b7_pick"))
                                        or (b == "c2" and ch.get("c2_actions")) or (b == "d1" and "d1_tape" in ch) or (b == "c8" and ch.get("c8_noprep")) or (b == "c3" and ch.get("c3_pick")))
                if perfect_expected and deb["pct"] != 100:
                    fail(f"'{name}': beat {b} scored {deb['pct']}% with model answers - " + "; ".join(i["label"][:50] for i in deb["items"] if i["got"] < i["of"])[:300])
                if not perfect_expected and deb["pct"] >= 100:
                    fail(f"'{name}': beat {b} should lose marks for the weaker play")
            if "a3" in expect and a3.branch(F) != expect["a3"]:
                fail(f"'{name}': capture branch {a3.branch(F)}, expected {expect['a3']}")
            if "foothold" in expect and F.get("a7_foothold") != expect["foothold"]:
                fail(f"'{name}': VPN foothold {F.get('a7_foothold')}, expected {expect['foothold']}")
            if "webshell" in expect and F.get("a7_webshell") != expect["webshell"]:
                fail(f"'{name}': web shell {F.get('a7_webshell')}, expected {expect['webshell']}")
            if expect.get("tipped") and not F.get("b7_tipped"):
                fail(f"'{name}': the piecemeal clean-up should have tipped the attacker off")
            R8 = b8.residuals(F)
            if expect.get("left") and not ("BKP01" in R8["missed"] and R8["tipped"] and R8["ghollis"]):
                fail(f"'{name}': the eviction should have left BKP01, a new C2 and Greg's account behind: {R8}")
            if not expect.get("left") and (R8["beaconing"] or R8["ghollis"] or R8["rogue"]):
                fail(f"'{name}': model play left loose ends after the eviction: {R8}")
            if not F.get("b8_clear"):
                fail(f"'{name}': model play left loose ends after the eviction: {F.get('b8_left')}")
            if expect.get("rpo_days") and not (F.get("d5_rpo_hours", 0) > 24 and F.get("d2_scope") == "wide"):
                fail(f"'{name}': with no hardening the attack should be wide and the data days old ({F.get('d2_scope')}, {F.get('d5_rpo_hours')} h)")
            if name == "best path" and not (F.get("d5_rpo_hours", 99) <= 1 and F.get("d2_scope") == "limited"):
                fail(f"best path: expected a limited attack and RPO met ({F.get('d2_scope')}, {F.get('d5_rpo_hours')} h)")
            if expect.get("insider_tipped") and not (F.get("c2_tipped") and F.get("c3_leaked")):
                fail(f"'{name}': the insider should have been tipped off and the case leaked")
            if expect.get("vished") and not F.get("a2_vished"):
                fail(f"'{name}': the vishing call should have succeeded")
        # checkpoints gate the next act
        campaign(C, {"a8_wrong": 4}, until="a8")
        if C._data["beats"]["a8"].get("passed") or C._status("a8") != "open":
            fail("a failed checkpoint should stay open and not count as passed")
        C.api("start", {"beat": "a8"})
        play_a8(C, {})
        r = C.api("finish", {})
        if not r["passed"] or C._data["beats"]["a8"].get("tries") != 2 or not r["first"]:
            fail("passing a checkpoint on the second try should count, as a first completion")
        campaign(C, {"b9_wrong": 4}, until="b9")
        if C._data["beats"]["b9"].get("passed") or C._data["flags"].get("cp2_passed"):
            fail("a failed Checkpoint 2 shouldn't count as passed")
        # the final certification gates the campaign's end
        campaign(C, {"e3_wrong": 20}, until="e3")
        if C._data["beats"]["e3"].get("passed") or C._data["flags"].get("cp_final"):
            fail("a failed final certification shouldn't count as passed")
        if C.hub()["next"] != "e3":
            fail("after failing the final certification, it should still be the next beat")
        # every SOC beat's example searches run
        C._data = C._defaults({})
        for b in ORDER:
            mod = C.BY_ID[b]
            if mod.META["desk"] != "soc":
                continue
            st = {}
            v = mod.view(st, C._data["flags"], C._data)
            for qq in (v.get("hint"), v.get("default_q")):
                if qq:
                    try:
                        mod.act(st, "search", {"q": qq}, C._data["flags"], C._data)
                    except Exception as e:        # noqa: BLE001
                        fail(f"{b}: the example search '{qq}' fails: {e}")
        # story-changing choices are reported in the debrief
        res = campaign(C, {"c2_actions": ["hold", "image", "case", "ask"]}, until="c2")
        if not any(x["kind"] == "warn" and W.INSIDER_NAME in x["text"] for x in res["c2"].get("story", [])):
            fail("c2: tipping the insider off wasn't reported as changing the story")
        if res["c1"].get("story"):
            fail("c1 has no story-changing choices but its debrief reported some")
        # 'restart this act': mid-act, and between acts
        campaign(C, {}, until="b9")
        snap_flags, snap_xp = dict(C._data["flags"]), C._data["xp"]
        for b in ("c1", "c2", "c3"):
            C.api("start", {"beat": b})
            PLAY[b](C, {})
            C.api("finish", {})
        C.api("start", {"beat": "c4"})
        if C._current_act()["id"] != "act3":
            fail("mid-Act 3, 'restart this act' should mean Act 3")
        C.reset_act({"confirm": "RESET"})
        if C._data["flags"] != snap_flags or C._data["xp"] != snap_xp or any(b in C._data["beats"] for b in ("c1", "c2", "c3")) or C._data["session"]:
            fail("restarting Act 3 didn't put everything back to the end of Act 2")
        if not C._done("b9") or C._status("c1") != "open":
            fail("restarting Act 3 touched Act 2, or didn't reopen Act 3's first beat")
        if C._current_act()["id"] != "act2":
            fail("between acts, 'restart this act' should mean the act just finished")
        C.reset_act({"confirm": "RESET"})
        if any(b in C._data["beats"] for b in ("b1", "b9")) or not C._done("a8") or C._status("b1") != "open":
            fail("restarting Act 2 didn't clear Act 2 and keep Act 1")
        # replays are practice: no XP, no flag changes
        xp0, fl0 = C._data["xp"], dict(C._data["flags"])
        C.api("start", {"beat": "p1"})
        C.api("act", {"op": "ticket", "values": {"route": "Resolve at the service desk"}})
        r = C.api("finish", {})
        if r["first"] or C._data["xp"] != xp0 or C._data["flags"] != fl0:
            fail("a replay changed XP or flags")
        C._data = C._defaults({})
        try:
            C.api("start", {"beat": "p2"})
            fail("beat 2 started before beat 1")
        except C.ModeError:
            pass
    finally:
        C._data, C._save = saved_data, saved_save
    # evidence is findable
    f = {"revoked": True, "reset": True}
    ev = P.events_p2(f)
    q = lambda s, e=ev, now=P.NOW_P2, days=1: spl.run(s, lambda e0, e1: e, now=now, earliest=now - days * 86400, latest=now)        # noqa: E731
    if q("index=o365 operation=New-InboxRule")["total"] != 1:
        fail("p2: inbox rule not findable")
    if {r[0] for r in q(f'index=azuread src_ip={P.ATTACKER_IP} detail="MFA denied*" | stats count by user')["rows"]} != {"rdelgado", "mtorres", "dwashington"}:
        fail("p2: targeted users not findable")
    e1 = a1.events({})
    if {r[0] for r in q(f"index=proxy domain={W.HARVEST_DOMAIN} method=POST | stats count by user", e1, a1.NOW, 7)["rows"]} != set(a1.SUBMITTED):
        fail("a1: credential submitters not findable")
    if q(f'index=email from="{W.PHISH_FROM}" action=delivered | stats count', e1, a1.NOW, 7)["rows"][0][0] != "20":
        fail("a1: delivered count isn't 20")
    if "KST-FIN-022" not in str(q("index=edr process=rundll32.exe | stats count by host", e1, a1.NOW, 7)["rows"]):
        fail("a1: infected host not findable")
    for F in ({"a1_reset": False}, {"a1_reset": True}):
        e7 = a7.events(F)
        if q(f"index=vpn result=failure src_ip={W.VPN_SPRAY_NET}* | stats dc(src_ip)", e7, a7.NOW, 3)["rows"][0][0] != "41":
            fail("a7: spray source count isn't 41")
        ok = q(f"index=vpn result=success src_ip={W.VPN_SPRAY_NET}* | stats count by user", e7, a7.NOW, 3)["rows"]
        if bool(ok) == F["a1_reset"] or (ok and ok[0][0] != "dwashington"):
            fail(f"a7: spray success wrong for {F}")
    for F in ({"a1_isolated": True}, {"a1_c2_blocked": True}, {}):
        cp = a3.cap(F)
        if not a3._filter_ok(cp, 'http.host == "cdn-sync.example"') or a3._filter_ok(cp, "ip.addr == 203.0.113.88"):
            fail(f"a3 ({a3.branch(F)}): filter marking is wrong")
        if cp.rows(f'dns.qry.name == "{W.C2_DOMAIN}"')["shown"] == 0:
            fail(f"a3 ({a3.branch(F)}): no C2 DNS lookup in the capture")
    if a4._check("print('x')", a4.VISIBLE)[3] or not a4._check(MODEL_A4, a4.HIDDEN)[3]:
        fail("a4: the script marking isn't working")
    for cp in (a8, b9, c9, d9):
        for k, (_o, _q, opts, c, _e) in enumerate(cp.POOL):
            if c != 0 or len(set(opts)) != 4:
                fail(f"{cp.META['id']}: question {k} is malformed")
        if len(cp.POOL) < 20:
            fail(f"{cp.META['id']}: the pool needs at least 20 questions")
    # Act 2 evidence
    for F in ({}, {"a7_foothold": True}):
        e1 = b1.ev_cached(F)
        rows = q("index=wineventlog EventCode=4769 Ticket_Encryption_Type=0x17 | stats dc(Service_Name) as n by Client_Address", e1, b1.NOW, 10)["rows"]
        if [W.FIN022[1], "3"] not in [list(r) for r in rows]:
            fail(f"b1: the Kerberoasting burst isn't findable ({rows})")
        hosts = {r[0] for r in q("index=wineventlog EventCode=4698 Task_Name=*TideSync* | stats count by host", e1, b1.NOW, 10)["rows"]}
        if hosts != set(b1.infected(F)):
            fail(f"b1: TideSync task hosts {hosts}, expected {b1.infected(F)}")
    F8 = {"b2_found": ["FS01", "KST-FIN-022"], "b7_tipped": True, "a2_vished": True, "b1_c2_blocked": True}
    e8 = b8.ev_cached(F8)
    late = {r[0] for r in q("index=proxy dest_host=*telemetry* | stats latest(_time) as t by host | where t > " + str(b8.DONE), e8, b8.NOW, 1)["rows"]}
    if late != {"BKP01", b8.NEW_HOST[0]}:
        fail(f"b8: hosts calling home after the eviction should be BKP01 and {b8.NEW_HOST[0]}, got {late}")
    e2 = c2.ev_cached({})
    rows = q('index=routemaster report="Full detail" | stats count by user', e2, c2.NOW, 7)["rows"]
    if [W.INSIDER, "4"] not in [list(r) for r in rows]:
        fail(f"c2: the insider's four exports aren't findable ({rows})")
    if {r[0] for r in q(f"index=dlp user={W.INSIDER} | stats count by action", e2, c2.NOW, 7)["rows"]} != {"upload", "usb_copy"}:
        fail("c2: the uploads and USB copies aren't findable")
    for F in ({}, {"c3_leaked": True}):
        e6 = c6.ev_cached(F)
        rows = q(f"index=routemaster action=scheduled_export owner={W.INSIDER_APP_ACCT} | stats count by destination", e6, c6.NOW, 7)["rows"]
        if rows != [[W.INSIDER_EXT_MAIL, "5"]]:
            fail(f"c6: the scheduled export isn't findable ({rows})")
        if bool(q("index=o365 operation=New-InboxRule", e6, c6.NOW, 7)["total"]) != bool(F):
            fail("c6: the inbox rule should exist only if the case leaked")
    for F in ({"b2_found": ["BKP01", "FS01", "KST-FIN-022"], "b1_rogue_disabled": True, "d1_contractor_ok": True, "c8_prep": True},
              {"b2_found": ["BKP01", "FS01", "KST-FIN-022"], "b1_rogue_disabled": True}, {"b2_found": ["FS01"]}, {"a2_vished": True, "b1_rogue_disabled": True,
              "b2_found": ["BKP01", "FS01", "KST-FIN-022"]}):
        e = d2.ev_cached(F)
        hosts = [r[0] for r in q("index=edr action=mass_rename | stats min(_time) as t0 by host | sort t0", e, d2.NOW, 1)["rows"]]
        if hosts != d2.hit(F):
            fail(f"d2 ({W.entry(F)[0]}): encrypted hosts {hosts} don't match {d2.hit(F)}")
        if not q(f"index=edr user={d2.account(F)}", e, d2.NOW, 1)["total"]:
            fail(f"d2 ({W.entry(F)[0]}): the attackers' account isn't findable")
        res = {r[0] for r in q("index=backup action=delete_job | stats count by result", e, d2.NOW, 1)["rows"]}
        if ("denied" in res) != bool(F.get("c8_prep")):
            fail(f"d2: the immutable copy should refuse deletion only if the backups were hardened ({res})")
    if d5.reference(d5.HIDDEN) != ["AAA-1 2026-11-04T21:57:59 disk", "SRV-A 2026-11-04T20:00:00 immutable", "SRV-C 2026-10-31T23:59:59 vault", "MISSING: SRV-B", "TOTAL: 3"]:
        fail("d5: the hidden catalog's expected output changed")
    if c4.reference(c4.HIDDEN) != ["eve 123.5", "ann 50.0", "bob 50.0", "TOTAL: 3"]:
        fail("c4: the hidden log's expected output changed")
    h = b4.handle(b4.TEMPLATES[0]["raw"])
    if h[0] != 200 or b4.handle(f"GET /api/shipments/51843 HTTP/1.1\nHost: {W.PORTAL}\nAuthorization: Bearer {b4.TOKEN}")[0] != 200:
        fail("b4: the portal simulation doesn't answer")
    if "TOTAL: " not in "\n".join(b2.reference(b2.HIDDEN)):
        fail("b2: no reference output")
    print(f"  Campaign: {len(ORDER)} beats (prologue, Acts 1-4, epilogue), {len(branches)} story branches played to the end, checkpoint gate, "
          f"separation " + ("OK" if not separation() else "BROKEN") + (" - OK" if not fails else f" - {fails} FAIL"))
    return fails
