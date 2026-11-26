"""End-to-end test of the campaign: plays the prologue in the browser like a person would, reading every answer off the screens,
and expects 100% on both beats. It also proves the campaign never touches another mode while you play it:
  - every request the page makes during the campaign must be to /api/campaign/ (or the shared /api/core/, /api/ai/ endpoints)
  - every other mode's save files must be byte-for-byte unchanged afterwards
It works on a copy of your campaign save and puts the original back when it's done.

Run with the game server running:  python3 tools/manual/campaigntest.py
"""
import hashlib
import os
import re
import shutil
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, "tools/manual")
sys.path.insert(0, ".")
from recipes import api  # noqa: E402
from modes.campaign import world as W  # noqa: E402  (the answers, for playing Act 1 - the test only uses them through the screens)
from modes.campaign.beats import a1, a3, a4, a5, a6, a7, a8  # noqa: E402
from modes.campaign.solve import MODEL_A4  # noqa: E402

FILL = """([vals]) => { for (const [id, v] of Object.entries(vals)) {
  const els = [...document.querySelectorAll(`[data-fid="${id}"], [data-cid="${id}"]`)];
  if (!els.length) throw new Error("no field " + id);
  for (const el of els) {
    if (el.type === "radio") { if (el.value === v) { el.checked = true; el.dispatchEvent(new Event("change", { bubbles: true })); } }
    else if (el.type === "checkbox") { const want = v.includes(el.value); if (el.checked !== want) { el.checked = want; el.dispatchEvent(new Event("change", { bubbles: true })); } }
    else { el.value = v; el.dispatchEvent(new Event("input", { bubbles: true })); el.dispatchEvent(new Event("change", { bubbles: true })); }
  } } }"""

BASE = "http://127.0.0.1:8766/"
APP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAVE = os.path.join(APP, "save")


def fingerprint():
    out = {}
    for root, _dirs, files in os.walk(SAVE):
        rel = os.path.relpath(root, SAVE)
        if rel.split(os.sep)[0] == "campaign":
            continue
        for f in files:
            if f == "settings.json":                    # the shell remembers the last tab you opened - that's the app's, not a mode's
                continue
            p = os.path.join(root, f)
            out[os.path.relpath(p, SAVE)] = hashlib.sha1(open(p, "rb").read()).hexdigest()
    return out


def play(pg):
    fails = []
    api(pg, "campaign", "reset", {"confirm": "RESET"})
    pg.click("#modetabs .mtab[data-m=campaign]")
    pg.wait_for_selector("#hm-next")
    pg.click("#hm-next")
    pg.wait_for_selector("#br-go")
    pg.click("#br-go")
    pg.wait_for_selector(".hd")
    # ---- beat 1: the call
    # actions are refused before verification
    pg.click(".hd-tabs [data-tab=dir]")
    pg.click("[data-act=revoke]")
    pg.click("#modal:not(.hidden) button.primary")
    pg.wait_for_timeout(300)
    if pg.locator(".hd-act.done").count():
        fails.append("beat 1: an account action went through before the caller was verified")

    def say(k):
        pg.click(f"[data-say={k}]")
        pg.wait_for_timeout(250)
    for k in ("v_callback", "q_approved", "q_signing", "q_unusual"):
        say(k)
    trans = pg.inner_text("#hd-trans")
    if "ten to seven" not in trans or "missed delivery invoice" not in trans:
        fails.append("beat 1: Rosa's answers didn't show")
    say("a_deny")
    if pg.locator("[data-say=a_approve]:not([disabled])").count():
        fails.append("beat 1: more advice was still offered after giving it")
    # the sign-in log: find the approved push from outside Kestrel
    pg.click(".hd-tabs [data-tab=log]")
    pg.select_option("#lg-f", "success")
    rows = [[td.inner_text() for td in tr.locator("td").all()] for tr in pg.locator(".hd-log tr:has(td)").all()]
    ip = [r[3] for r in rows if "approved" in r[6] and "Houston" not in r[4]][0]
    pg.click(".hd-log tr:has(td) >> nth=0 >> [data-pin]")
    pg.click(".hd-tabs [data-tab=dir]")
    for a in ("revoke", "reset", "mfa"):
        pg.click(f"[data-act={a}]")
        pg.click("#modal:not(.hidden) button.primary")
        pg.wait_for_selector(f".hd-act.done [data-act={a}]")
    pg.select_option("[data-fid=category]", "Security incident")
    pg.select_option("[data-fid=priority]", "P2 - High")
    pg.select_option("[data-fid=route]", "Escalate to the SOC")
    pg.fill("[data-fid=ip]", ip)
    pg.fill("[data-fid=notes]", f"Rosa approved one Authenticator push at 06:52 CDT from {ip}. Revoked sessions, reset password, MFA re-registration. Escalating.")
    pg.click("#tk-go")
    pg.click("#modal:not(.hidden) button.primary")
    pg.wait_for_selector(".cp-deb")
    p1 = pg.inner_text(".cp-big")
    if p1 != "100%":
        fails.append(f"beat 1 scored {p1}: " + "; ".join(t.inner_text()[:80] for t in pg.locator(".cp-items tr.no, .cp-items tr.part").all()))
    # ---- beat 2: the SOC
    pg.click("#db-map")
    pg.wait_for_selector("#hm-next")
    pg.click("#hm-next")
    pg.click("#br-go")
    pg.wait_for_selector(".sc")
    if ip not in pg.inner_text("#sc-body"):
        fails.append("beat 2: the alert doesn't show the IP")

    def search(q):
        pg.click(".sc-tabs [data-tab=search]")
        pg.fill("#sq", q)
        with pg.expect_response(lambda r: "/api/campaign/act" in r.url):
            pg.click("#sq-go")
        pg.wait_for_timeout(250)
        return pg.inner_text("#sq-res")
    ops = search(f"index=o365 src_ip={ip} | stats count by operation")
    rule = search("index=o365 operation=New-InboxRule")
    rname = re.search(r'rule_name="([^"]+)"', rule).group(1)
    fwd = re.search(r'forward_to="([^"]+)"', rule).group(1)
    pushed = search(f'index=azuread src_ip={ip} detail="MFA denied*" | stats count by user')
    others = [u for u in re.findall(r"^(\w+)\s+\d+$", pushed, re.M) if u != "rdelgado"]
    pg.click(".sc-tabs [data-tab=intel]")
    pg.fill("#ti-q", ip)
    pg.click("#ti-go")
    pg.wait_for_selector(".ti-hit")
    actor = pg.inner_text(".ti-hit .row b >> nth=1")
    pg.fill("#ti-q", "not-a-thing.example")
    pg.click("#ti-go")
    pg.wait_for_selector(".ti-miss")
    pg.click(".sc-tabs [data-tab=resp]")
    for a in ("rule", "ca_block", "warn"):
        pg.click(f"[data-act={a}]")
        pg.click("#modal:not(.hidden) button.primary")
        pg.wait_for_selector(f".sc-act.done [data-act={a}]")
    pg.click(".sc-tabs [data-tab=report]")
    pg.fill("[data-fid=ip]", ip)
    did = {"rule": "New-InboxRule" in ops, "download": "FileDownloaded" in ops, "search": "SearchQueryPerformed" in ops, "send": "Send" in ops}
    for k, v in did.items():
        if v:
            pg.check(f"[data-cid=did][value={k}]")
    pg.fill("[data-fid=rule]", rname)
    pg.fill("[data-fid=fwd]", fwd)
    for u in others:
        pg.check(f"[data-cid=targeted][value={u}]")
    pg.select_option("[data-fid=actor]", actor)
    pg.select_option("[data-fid=disp]", "True positive - malicious")
    pg.select_option("[data-fid=sev]", "High")
    pg.select_option("[data-fid=tech]", index=1 + [o.startswith("T1621") for o in pg.eval_on_selector("[data-fid=tech]", "s => [...s.options].slice(1).map(o => o.text)")].index(True))
    pg.fill("[data-fid=summary]", f"MFA fatigue from {ip}. The attacker set inbox rule {rname} to forward invoice mail to {fwd} and downloaded Dispatch files. Actor: {actor}.")
    pg.wait_for_timeout(700)
    pg.click("#rp-go")
    pg.click("#modal:not(.hidden) button.primary")
    pg.wait_for_selector(".cp-deb")
    p2 = pg.inner_text(".cp-big")
    if p2 != "100%":
        fails.append(f"beat 2 scored {p2}: " + "; ".join(t.inner_text()[:80] for t in pg.locator(".cp-items tr.no, .cp-items tr.part").all()))
    pg.click("#db-case")
    pg.wait_for_selector(".cp-case")
    case = pg.inner_text(".cp-case")
    if ip not in case or "BRACKISH TIDE" not in case:
        fails.append("the case file is missing the pinned evidence or the story")
    scores = act1(pg, fails)
    return fails, p1, p2, scores


def confirm(pg):
    pg.click("#modal:not(.hidden) button.primary")


def next_beat(pg):
    pg.click(".cp-nav .nav-it[data-p=home]")
    pg.wait_for_selector("#hm-next")
    pg.click("#hm-next")
    pg.wait_for_selector("#br-go")
    pg.click("#br-go")
    pg.wait_for_selector("#cp-work > *")


def debrief(pg, name, fails, want=100):
    pg.wait_for_selector(".cp-deb")
    pct = int(pg.inner_text(".cp-big").rstrip("%"))
    if pct < want:
        fails.append(f"{name} scored {pct}%: " + "; ".join(t.inner_text()[:70] for t in pg.locator(".cp-items tr.no, .cp-items tr.part").all())[:400])
    return pct


def soc_beat(pg, actions, values, q, expect):
    pg.click(".sc-tabs [data-tab=search]")
    pg.fill("#sq", q)
    with pg.expect_response(lambda r: "/api/campaign/act" in r.url):
        pg.click("#sq-go")
    pg.wait_for_timeout(250)
    seen = pg.inner_text("#sq-res")
    pg.click(".sc-tabs [data-tab=resp]")
    for a in actions:
        pg.click(f"[data-act={a}]")
        confirm(pg)
        pg.wait_for_selector(f".sc-act.done [data-act={a}]")
    pg.click(".sc-tabs [data-tab=report]")
    pg.evaluate(FILL, [values])
    pg.wait_for_timeout(700)
    pg.click("#rp-go")
    confirm(pg)
    return expect in seen


def act1(pg, fails):
    sc = {}
    # beat 3 - SOC: the phishing wave
    next_beat(pg)
    if not soc_beat(pg, a1.REQUIRED + ["nrd"], {"sender": W.PHISH_FROM, "delivered": "20", "clicked": a1.CLICKED, "submitted": a1.SUBMITTED, "host": "KST-FIN-022",
                                                "technique": a1.REPORT[5]["options"][1], "summary": f"{W.PHISH_DOMAIN}; KST-FIN-022 kpham; passwords reset; isolated."},
                    f"index=proxy domain={W.HARVEST_DOMAIN} method=POST | stats count by user", "dwashington"):
        fails.append("beat 3: the credential-submitter search didn't show dwashington")
    sc["a1"] = debrief(pg, "beat 3", fails)
    # beat 4 - service desk: vishing
    next_beat(pg)
    for k in ("q_where", "q_number", "v_callback", "a_refuse"):
        pg.click(f"[data-say={k}]")
        pg.wait_for_timeout(250)
    if "haven't called the service desk" not in pg.inner_text("#hd-trans"):
        fails.append("beat 4: the callback didn't reach the real Greg")
    pg.click(".hd-tabs [data-tab=dir]")
    pg.click("[data-act=flag]")
    confirm(pg)
    pg.wait_for_selector(".hd-act.done [data-act=flag]")
    pg.evaluate(FILL, [{"category": "Security incident", "priority": "P2 - High", "route": "Escalate to the SOC", "phone": W.VISH_PHONE,
                        "notes": "Impersonation of Greg Hollis from (409) 555-0173; callback to the number on file reached the real Greg."}])
    pg.wait_for_timeout(700)
    pg.click("#tk-go")
    confirm(pg)
    sc["a2"] = debrief(pg, "beat 4", fails)
    # beat 5 - packets
    next_beat(pg)
    pg.wait_for_selector("#pk-list tr[data-no]")
    pg.fill("#pk-f", 'dns.qry.name == "cdn-sync.example"')
    pg.click("#pk-go")
    pg.wait_for_timeout(500)
    if "cdn-sync.example" not in pg.inner_text("#pk-list"):
        fails.append("beat 5: the DNS filter didn't find the C2 lookup")
    pg.fill("#pk-f", "http.request")
    pg.click("#pk-go")
    pg.wait_for_timeout(500)
    pg.click("#pk-list tr[data-no] >> nth=0")
    pg.wait_for_selector("#pk-follow")
    pg.click("#pk-follow")
    pg.wait_for_selector(".pf-body")
    if "POST /api/v2/sync" not in pg.inner_text(".pf-body"):
        fails.append("beat 5: Follow Stream didn't show the check-in")
    pg.click("#pf-x")
    pg.click(".pk .sc-tabs [data-tab=conv]")
    pg.wait_for_selector("text=203.0.113.88")
    pg.click(".pk .sc-tabs [data-tab=report]")
    pg.evaluate(FILL, [{"domain": W.C2_DOMAIN, "ip": W.C2_IP, "interval": "About every 60 seconds", "uri": "/api/v2/sync", "what": a3.WHAT[0],
                        "data": a3.DATA_ANS["iso"], "filter": 'http.host == "cdn-sync.example"', "next": a3.NEXT[0], "summary": "cdn-sync.example every 60 s, base64 host"}])
    pg.wait_for_timeout(700)
    pg.click("#pr-go")
    confirm(pg)
    sc["a3"] = debrief(pg, "beat 5", fails)
    # beat 6 - the script
    next_beat(pg)
    pg.fill("#sd-code", "print('not yet')")
    pg.click("#sd-run")
    pg.wait_for_selector(".sd-st")
    if "Not yet" not in pg.inner_text(".sd-st"):
        fails.append("beat 6: a wrong script wasn't flagged")
    pg.fill("#sd-code", MODEL_A4)
    pg.click("#sd-run")
    pg.wait_for_selector(".sd-st:has-text('matches exactly')", timeout=20000)
    pg.evaluate(FILL, [{"q1": a4.Q1[2], "q2": a4.Q2[1]}])
    pg.wait_for_timeout(700)
    pg.click("#sd-go")
    confirm(pg)
    sc["a4"] = debrief(pg, "beat 6", fails)
    # beats 7 and 8 - forms
    for name, vals in (("beat 7", {bid: t for bid, _x, t in a5.BEHAV} | {"d_" + k: v for k, v in a5.DIAMOND.items()} |
                        {"share": sorted(a5.SHARE_OK), "tlp_out": a5.TLP[1], "note": "Financially motivated invoice fraud via phishing and MFA push; ransomware next."}),
                       ("beat 8", {"appl": ["hou", "lab"], "why": sorted(a6.WHY_OK), "mitig": a6.MITIG[0], "type": a6.TYPES[2], "window": a6.WINDOWS[0],
                                   "approvers": sorted(a6.APPR_OK), "backout": "Config backup first, then roll back to 9.2.3 if needed.", "after": sorted(a6.AFTER_OK)})):
        next_beat(pg)
        pg.evaluate(FILL, [vals])
        pg.wait_for_timeout(700)
        pg.click("#fd-go")
        confirm(pg)
        sc[name] = debrief(pg, name, fails)
    # beat 9 - VPN
    next_beat(pg)
    if not soc_beat(pg, sorted(a7.need({"a1_reset": True, "a6_fast": True, "a6_mitigated": True})),
                    {"ips": "41", "who": a7.OPTS_OK[3], "why": a7.WHYS[0], "probe": a7.PROBE[1], "scanner": a7.PROBE_IP,
                     "summary": "Spray from 203.0.113.100-140, Fleet-Legacy has no MFA, 41188 probes read sys.conf from 192.0.2.150."},
                    "index=vpn result=failure | stats dc(src_ip)", "41"):
        fails.append("beat 9: the spray count search didn't give 41")
    sc["a7"] = debrief(pg, "beat 9", fails)
    # beat 10 - the checkpoint: fail once on purpose, then pass
    next_beat(pg)

    def answer(wrong):
        vals = {}
        for i, lab in enumerate(pg.locator(".cf-q").all_inner_texts()):
            q = next(q for q in a8.POOL if lab.split(". ", 1)[1].startswith(q[1][:40]))
            vals[f"q{i}"] = q[2][1 if i < wrong else 0]
        pg.evaluate(FILL, [vals])
        pg.wait_for_timeout(700)
        pg.click("#fd-go")
        confirm(pg)
        pg.wait_for_selector(".cp-deb")
    answer(6)
    if "NOT YET" not in pg.inner_text(".cp-debh") or not pg.is_visible("#db-retry"):
        fails.append("beat 10: a failing checkpoint didn't offer a retry")
    pg.click("#db-retry")
    pg.wait_for_selector("#br-go")
    pg.click("#br-go")
    pg.wait_for_selector(".cf-q")
    answer(0)
    if "PASSED" not in pg.inner_text(".cp-debh"):
        fails.append("beat 10: passing the checkpoint wasn't recorded")
    sc["a8"] = debrief(pg, "beat 10", fails)
    pg.click("#db-map")
    pg.wait_for_selector(".cp-home")
    if pg.locator(".cp-beat.st-done").count() != 10:
        fails.append(f"the map shows {pg.locator('.cp-beat.st-done').count()} finished beats, not 10")
    return sc


def main():
    cfile = os.path.join(SAVE, "campaign", "progress.json")
    backup = cfile + ".test-backup"
    if os.path.exists(cfile):
        shutil.copy(cfile, backup)
    before = fingerprint()
    bad = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 1600, "height": 940})
            errs, reqs = [], []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(BASE)
            pg.wait_for_selector("#modetabs .mtab")
            pg.wait_for_timeout(800)
            pg.on("request", lambda r: reqs.append(r.url) if "/api/" in r.url else None)
            fails, p1, p2, sc = play(pg)
            bad += fails
            print(f"  prologue played: beat 1 {p1}, beat 2 {p2}")
            print("  Act 1 played: " + ", ".join(f"{k} {v}%" for k, v in sc.items()))
            stray = sorted({re.sub(r"https?://[^/]+", "", u) for u in reqs if not re.search(r"/api/(campaign|core|ai)/", u)})
            if stray:
                bad.append("the campaign called other modes: " + ", ".join(stray[:5]))
            else:
                print(f"  {len(reqs)} API requests during play - all to the campaign (or the shared core/AI endpoints)")
            if errs:
                bad.append("page errors: " + "; ".join(errs[:3]))
            b.close()
    finally:
        if os.path.exists(backup):
            shutil.move(backup, cfile)
        elif os.path.exists(cfile):
            os.remove(cfile)
        with sync_playwright() as p:                       # the server keeps the save in memory - make it read the restored file
            b = p.chromium.launch()
            pg = b.new_page()
            pg.goto(BASE)
            pg.wait_for_selector("#modetabs .mtab")
            api(pg, "campaign", "reload")
            b.close()
    after = fingerprint()
    changed = [k for k in set(before) | set(after) if before.get(k) != after.get(k)]
    if changed:
        bad.append("other modes' save files changed: " + ", ".join(sorted(changed)[:6]))
    else:
        print(f"  {len(before)} save files of the other modes checked - none changed")
    for f in bad:
        print("  FAIL", f)
    print("CAMPAIGN TEST", "PASSED" if not bad else f"FAILED ({len(bad)})")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
