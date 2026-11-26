"""Campaign self test.

1. Separation: the campaign must never touch another mode. No campaign file (server or browser) may import another mode's package or call
   another mode's API. This is a hard rule, so it's checked on every self test.
2. Every prologue branch can be played to 100%, and the beat-1 choices change what beat 2's logs show.
3. The evidence each beat-2 answer needs is really findable with SPL searches.
Runs on an in-memory save - the real save/campaign/progress.json is never read or written.
"""
import os
import re

from core import spl
from . import prologue as P

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(os.path.dirname(HERE))
OTHER = ["soc", "script", "appsec", "helpdesk", "vuln", "forensics", "ir", "examprep", "pentest"]


def separation():
    bad = []
    files = [os.path.join(HERE, f) for f in os.listdir(HERE) if f.endswith(".py")]
    sd = os.path.join(APP, "static", "campaign")
    files += [os.path.join(sd, f) for f in os.listdir(sd) if f.endswith((".js", ".css"))] if os.path.isdir(sd) else []
    for fp in files:
        src = open(fp, encoding="utf-8").read()
        name = os.path.relpath(fp, APP)
        for m in OTHER:
            pats = [rf"from\s+modes\.{m}\b", rf"import\s+modes\.{m}\b", rf"from\s+\.\.{m}\b", rf"modeApi\(\s*[\"']{m}[\"']", rf"/api/{m}/",
                    rf"/static/{m}/", rf"store\.(load|save|reset|mode_dir)\(\s*[\"']{m}[\"']"]
            for pat in pats:
                if re.search(pat, src):
                    bad.append(f"{name} touches mode '{m}' ({pat})")
    return bad


def _play(C, p1, p2_extra=None):
    """Play the prologue through the API on an in-memory save. p1: dict of choices. Returns (deb1, deb2, data)."""
    C._data = C._defaults({})
    api = C.api
    api("start", {"beat": "p1"})
    for k in p1["say"]:
        api("act", {"op": "say", "id": k})
    for a in p1["actions"]:
        api("act", {"op": "account", "action": a})
    api("act", {"op": "ticket", **p1["ticket"]})
    d1 = api("finish", {})
    api("start", {"beat": "p2"})
    f = C._data["flags"]
    need, _still = P.p2_need(f)
    for a in sorted(need | set(p2_extra or [])):
        api("act", {"op": "respond", "action": a})
    api("act", {"op": "answers", "answers": {"ip": P.ATTACKER_IP, "did": ["rule", "download", "search"], "rule": P.RULE, "fwd": P.FWD,
                                             "targeted": P.TARGETED, "actor": "BRACKISH TIDE", "disp": P.DISPOSITIONS[0], "sev": "High",
                                             "tech": P.TECHNIQUES[0],
                                             "summary": f"MFA fatigue from {P.ATTACKER_IP}; inbox rule forwarding invoice mail to {P.FWD}; actor BRACKISH TIDE."}})
    d2 = api("finish", {})
    return d1, d2, C._data


def run():
    import modes.campaign as C
    fails = 0
    for b in separation():
        print("  FAIL separation:", b)
        fails += 1
    saved_data, saved_save = C._data, C._save
    C._save = lambda: None
    try:
        good = {"say": ["v_callback", "q_approved", "q_unusual", "q_signing", "a_deny"], "actions": ["revoke", "reset", "mfa"],
                "ticket": {"category": "Security incident", "priority": "P2 - High", "route": "Escalate to the SOC", "ip": P.ATTACKER_IP,
                           "notes": f"Rosa approved one push at 06:52 from {P.ATTACKER_IP}. Revoked sessions, reset password."}}
        d1, d2, d = _play(C, good)
        if d1["pct"] != 100 or d2["pct"] != 100:
            print("  FAIL best path should score 100/100, got", d1["pct"], d2["pct"],
                  [i for i in d1["items"] + d2["items"] if i["got"] != i["of"]][:4])
            fails += 1
        if d["flags"].get("p2_still_active"):
            print("  FAIL attacker should be out after revoke + reset"); fails += 1
        # branches: every beat-1 choice set can still reach 100% in beat 2 by doing what's needed
        branches = [
            ("reset only", {**good, "actions": ["reset"]}, True, False),
            ("revoke only", {**good, "actions": ["revoke"]}, True, False),
            ("nothing, bad advice", {**good, "say": ["v_kba", "a_approve"], "actions": []}, True, True),
            ("revoke, bad advice", {**good, "say": ["v_callback", "a_approve"], "actions": ["revoke"]}, True, True),
        ]
        for name, p1, _ok, expect_active in branches:
            d1, d2, d = _play(C, p1)
            if d2["pct"] != 100:
                print(f"  FAIL branch '{name}': beat 2 can't reach 100% ({d2['pct']})", [i["label"] for i in d2["items"] if i["got"] != i["of"]]); fails += 1
            if bool(d["flags"].get("p2_still_active")) != expect_active:
                print(f"  FAIL branch '{name}': attacker still active should be {expect_active}"); fails += 1
            if d1["pct"] >= 100:
                print(f"  FAIL branch '{name}': a weaker beat 1 shouldn't score 100"); fails += 1
        # replays are practice: they don't change flags or give XP
        C._data["session"] = None
        xp0, fl0 = C._data["xp"], dict(C._data["flags"])
        C.api("start", {"beat": "p1"})
        C.api("act", {"op": "ticket", "route": "Resolve at the service desk"})
        r = C.api("finish", {})
        if r["first"] or C._data["xp"] != xp0 or C._data["flags"] != fl0:
            print("  FAIL a replay changed XP or flags"); fails += 1
        # locked beats can't be started
        C._data = C._defaults({})
        try:
            C.api("start", {"beat": "p2"})
            print("  FAIL beat 2 started before beat 1"); fails += 1
        except C.ModeError:
            pass
    finally:
        C._data, C._save = saved_data, saved_save
    # the evidence is findable
    f = {"revoked": True, "reset": True}
    ev = P.events_p2(f)
    src = lambda e0, e1: ev                                                     # noqa: E731
    q = lambda s: spl.run(s, src, now=P.NOW_P2)                                 # noqa: E731
    r = q("index=o365 operation=New-InboxRule")
    if r["total"] != 1 or P.FWD not in r["events"][0]["_raw"]:
        print("  FAIL inbox rule not findable"); fails += 1
    r = q(f"index=azuread src_ip={P.ATTACKER_IP} detail=\"MFA denied*\" | stats count by user")
    users = {row[0] for row in r["rows"]}
    if users != {"rdelgado", "mtorres", "dwashington"}:
        print("  FAIL targeted users search gives", users); fails += 1
    r = q(f"index=o365 src_ip={P.ATTACKER_IP} | stats count by operation")
    ops = {row[0] for row in r["rows"]}
    if not {"New-InboxRule", "FileDownloaded", "SearchQueryPerformed", "MailItemsAccessed"} <= ops or "Send" in ops:
        print("  FAIL attacker operations", ops); fails += 1
    r = q("index=azuread result=Success user=rdelgado | stats count by src_ip")
    if P.ATTACKER_IP not in {row[0] for row in r["rows"]}:
        print("  FAIL attacker's approved sign-in not findable"); fails += 1
    print(f"  Campaign: prologue (2 beats), {len(branches)} beat-1 branches checked, {len(ev)} log events, separation " +
          ("OK" if not separation() else "BROKEN") + (" - OK" if not fails else f" - {fails} FAIL"))
    return fails
