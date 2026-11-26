"""Vuln Management self test: plays every story mission, a batch of Free Roam tasks and a patch sprint through the real API the way a
senior analyst would, and checks they score 90+. Also checks classic mistakes are caught and the CVSS calculator matches known scores."""
import random
import traceback

from core import store
from . import vulndb as VD, world as W, story, learn
import modes.vuln as M

ALL = ["DMZ", "Servers", "Users", "Network", "OT"]


def _scan(typ, groups):
    return M.api("scan_run", {"cfg": {"type": typ, "groups": groups, "exclude": ["WH-PLC-01"] if typ != "discovery" else [], "safe": True}})


def _fix(asset, vid):
    w = M.WORLD["w"]
    a, v = w["assets"][asset], VD.BY_ID[vid]
    if not W.truly(a, v):
        return
    acts = W.actions_for(a)
    act = next(x for x in v["fix"] if x in acts)
    kind = "emergency" if W.priority(a, v) == 1 else "normal"
    M.api("change_new", {"asset": asset, "act": act, "kind": kind, "why": f"{v['title']} - P{W.priority(a, v)} per policy"})


def _verify(assets):
    w = M.WORLD["w"]
    groups = sorted({w["assets"][a]["group"] for a in assets})
    _scan("credentialed", groups)
    if any(not W.creds_ok(w["assets"][a]) for a in assets):
        _scan("network", groups)


def _except(key):
    w = M.WORLD["w"]
    asset, vid = key.split("|")
    a, v = w["assets"][asset], VD.BY_ID[vid]
    if key not in w["register"]:
        _scan("credentialed", [a["group"]])
    m = next(x for x in ("acl", "isolate") if x in v["mitig"])
    M.api("change_new", {"asset": asset, "act": f"mitigate:{m}", "kind": "normal", "why": "compensating control while the system can't be fixed"})
    M.api("exception_new", {"key": key, "form": {"owner": a["owner"], "justification": "Vendor-locked legacy system: the vendor certifies only this OS build and patching voids support.",
                                                 "controls": "Firewall ACL restricting access to required hosts only / isolated VLAN, plus SOC monitoring.",
                                                 "expiry_days": 60, "plan": "Replace with the vendor's supported version next quarter."}})


def solve_job(j):
    w = M.WORLD["w"]
    t = j["type"]
    key = j["key"]
    if t == "scan":
        n = j["need"]
        _scan(n["type"], n["groups"])
    elif t == "answer":
        ans = j["answers"]
        a = M._dyn(w, ans[4:]) if isinstance(ans, str) else ans[0]
        M.api("submit", {"key": key, "answer": a})
    elif t == "quiz":
        M.api("submit", {"key": key, "answer": j["answer"]})
    elif t == "cvss":
        M.api("submit", {"key": key, "answer": str(j["answer"])})
    elif t == "pick":
        M.api("submit", {"key": key, "assets": j["truth"]})
    elif t == "triage":
        for e in list(w["register"].values()):
            a = w["assets"][e["asset"]]
            if a["group"] not in j["groups"] or e["status"] in ("Resolved", "Not detected"):
                continue
            v = VD.BY_ID[e["vid"]]
            M.api("validate", {"key": e["key"]})
            if W.truly(a, v):
                M.api("finding_set", {"key": e["key"], "priority": W.priority(a, v)})
            else:
                M.api("finding_set", {"key": e["key"], "status": "False positive"})
        M.api("submit", {"key": key})
    elif t == "validate":
        if j["target"] not in w["register"]:
            _scan("network", [w["assets"][j["target"].split("|")[0]]["group"]])
        r = M.api("validate", {"key": j["target"]})
        if r["result"] == "false positive":
            M.api("finding_set", {"key": j["target"], "status": "False positive"})
        M.api("submit", {"key": key})
    elif t == "remediate":
        for a, vid in j["targets"]:
            _fix(a, vid)
        _verify([a for a, _v in j["targets"]])
    elif t == "exception":
        _except(j["target"])
    elif t == "report":
        m = W.metrics(w)
        text = (f"Headline: overall risk is trending down this quarter, but we still carry {m['kev']} open findings on CISA's actively-exploited (KEV) list "
                f"and {m['sev']['Critical']} open critical findings. SLA compliance over the last 90 days was {m['sla_met_90d']}%. The top risks are our internet-facing "
                "customer tracking portal and VPN, where a compromise would expose customer shipment data and could let ransomware operators into the business. "
                "This week we fixed and verified the actively exploited issues and documented time-limited exceptions for legacy systems with compensating controls. "
                "Recommendations / asks: approve budget to replace the legacy yard and scale systems, and require vendors to meet our patch SLAs in contracts.")
        M.api("submit", {"key": key, "text": text})
    elif t == "sprint":
        for a, vid, _p, _pts in sorted(j["targets"], key=lambda x: x[2]):
            _fix(a, vid)
        _verify([a for a, *_r in j["targets"]])


def play_session():
    for _ in range(12):
        s = M._load()["session"]
        open_ = [j for j in s["jobs"] if not j["done"]]
        if not open_:
            return
        solve_job(open_[0])
        M._refresh()


def selftest():
    import tempfile
    fails = 0
    old = store.SAVE_DIR
    store.SAVE_DIR = tempfile.mkdtemp()
    M._data = None
    M.WORLD["w"] = None
    try:
        # CVSS calculator against published scores
        for vec, want in (("AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H", 10.0), ("AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:H", 8.1), ("AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H", 8.8),
                          ("AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H", 7.8), ("AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N", 6.1), ("AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N", 7.5),
                          ("AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N", 5.3), ("AV:P/AC:H/PR:H/UI:R/S:U/C:L/I:N/A:N", 1.6)):
            if VD.cvss31(vec) != want:
                print(f"  FAIL CVSS {vec} = {VD.cvss31(vec)} expected {want}")
                fails += 1
        print(f"  CVSS v3.1 calculator matches published scores · {len(VD.VULNS)} vulnerabilities")

        # every story mission
        worst = 100
        for m in story.MISSIONS:
            try:
                M.api("story_start", {"id": m["id"]})
                play_session()
                s = M._load()["session"]
                bad = [(j["type"], j["score"]) for j in s["jobs"] if not j["done"] or (j["score"] or 0) < 90]
                r = M.api("story_finish", {})
                worst = min(worst, r["score"])
                if bad:
                    print(f"  FAIL mission {m['id']}: {bad} flags={[a['flag'] for a in M.WORLD['w']['audit'] if a.get('flag')]}")
                    fails += 1
            except Exception:
                print(f"  FAIL mission {m['id']} crashed")
                traceback.print_exc()
                fails += 1
                M._load()["session"] = None
        print(f"  Story: {len(story.MISSIONS)} missions played by the model answer (lowest {worst})")

        # free roam
        M.api("free_start", {})
        low = 100
        for i in range(24):
            try:
                play_session()
                j = M._load()["session"]["jobs"][0]
                if not j["done"] or (j["score"] or 0) < 90:
                    print(f"  FAIL free roam task {j['type']}: {j['score']} {j.get('result', '')}")
                    fails += 1
                low = min(low, j["score"] or 0)
            except Exception:
                print("  FAIL free roam crashed")
                traceback.print_exc()
                fails += 1
            M.api("free_next", {})
        M.api("leave", {})
        print(f"  Free Roam: 24 random tasks solved (lowest {low})")

        # patch sprints
        M._load()["challenge"]["unlocked"] = len(M.TIERS)
        for tier in (1, 4, 6):
            M.api("challenge_start", {"tier": tier})
            play_session()
            r = M.api("challenge_finish", {})["result"]
            if r["grade"] != "A":
                print(f"  FAIL sprint tier {tier}: {r['grade']} {r['score']} {r['flags']} {r['rows']}")
                fails += 1
        print("  Patch sprints: tiers 1/4/6 solved with an A")

        # mistakes are caught
        w = W.build(1)
        W.run_scan(w, {"type": "network", "groups": ["OT"], "safe": False})
        if not w["assets"]["WH-PLC-01"]["down"]:
            print("  FAIL aggressive OT scan didn't crash the PLC")
            fails += 1
        w = W.build(2, inject=[("TML-VPN01", "sw=fortios:6.0.4")])
        W.change(w, "TML-VPN01", "upgrade:fortios", "normal")
        if not any("48 h" in (a.get("flag") or "") for a in w["audit"]):
            print("  FAIL a P1 fix in the weekend window wasn't flagged")
            fails += 1
        W.change(w, "TML-SQL01", "config:tls10", "emergency")
        if not any("Emergency change" in (a.get("flag") or "") for a in w["audit"]):
            print("  FAIL an emergency change for P3 work wasn't flagged")
            fails += 1
        w = W.build(3, prescan=True, inject=[("TML-DC01", "patch=2020-06")])
        e = w["register"]["TML-DC01|zerologon"]
        e["status"] = "False positive"
        M.WORLD["w"] = w
        r = M.grade_triage(w, ["Servers"])
        if next(x for x in r["rows"] if x["key"] == "TML-DC01|zerologon")["pts"] != 0:
            print("  FAIL marking a real finding False positive wasn't caught")
            fails += 1
        ch = W.change(w, "TML-APP01", "os_update", "normal")
        if ch["status"] != "Failed":
            print("  FAIL patching a vendor-locked legacy server didn't fail")
            fails += 1
        w = W.build(4)
        W.run_scan(w, {"type": "network", "groups": ["DMZ"]})
        if not any(f["asset"] == "TML-MAIL01" and f["vid"] == "apache_old" and not f["real"] for f in w["scans"][-1]["findings"]):
            print("  FAIL the RHEL back-port false positive isn't produced by the network scan")
            fails += 1
        W.run_scan(w, {"type": "credentialed", "groups": ["DMZ"]})
        if any(f["asset"] == "TML-MAIL01" and f["vid"] == "apache_old" for f in w["scans"][-1]["findings"]):
            print("  FAIL the credentialed scan reported the back-ported Apache")
            fails += 1
        print("  Mistakes are caught: OT crash, P1 in the window, needless emergency, real-as-FP, legacy patch, banner FPs")

        for k, _l in learn.DRILLS:
            for _ in range(20):
                q = learn.drill(k)
                if q["answer"] not in q["options"]:
                    print(f"  FAIL drill {k}: {q}")
                    fails += 1
                    break
        for m in story.MISSIONS:
            for lid in m["learn"]:
                if lid not in learn.BY_ID:
                    print(f"  FAIL mission {m['id']} lesson {lid}")
                    fails += 1
        print(f"  Learn: {len(learn.ARTICLES)} lessons · {len(learn.DRILLS)} drills ok")
    finally:
        M._data = None
        M.WORLD["w"] = None
        store.SAVE_DIR = old
    return fails
