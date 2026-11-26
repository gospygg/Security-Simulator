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
from .beats import ORDER, a1, a2, a3, a4, a5, a6, a7, a8

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(os.path.dirname(HERE))
OTHER = ["soc", "script", "appsec", "helpdesk", "vuln", "forensics", "ir", "examprep", "pentest"]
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


PLAY = {"p1": play_p1, "p2": play_p2, "a1": play_a1, "a2": play_a2, "a3": play_a3, "a4": play_a4, "a5": play_a5, "a6": play_a6, "a7": play_a7, "a8": play_a8}


def campaign(C, ch=None, until=None):
    ch = ch or {}
    C._data = C._defaults({})
    out = {}
    for b in ORDER:
        C.api("start", {"beat": b})
        PLAY[b](C, ch)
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
    ]
    try:
        for name, ch, expect in branches:
            res = campaign(C, ch)
            F = C._data["flags"]
            for b, deb in res.items():
                perfect_expected = not ((b == "p1" and ch.get("say")) or (b == "a1" and ch.get("a1_actions")) or (b == "a2" and ch.get("a2_say"))
                                        or (b == "a4" and ch.get("a4_code")) or (b == "a6" and ch.get("a6_fast") is False))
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
    for k, (_o, _q, opts, c, _e) in enumerate(a8.POOL):
        if c != 0 or len(set(opts)) != 4:
            fail(f"a8: question {k} is malformed")
    print(f"  Campaign: {len(ORDER)} beats (prologue + Act 1), {len(branches)} story branches played to the end, checkpoint gate, "
          f"separation " + ("OK" if not separation() else "BROKEN") + (" - OK" if not fails else f" - {fails} FAIL"))
    return fails
