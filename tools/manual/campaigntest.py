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
from recipes import api  # noqa: E402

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
    pg.select_option("[data-tk=category]", "Security incident")
    pg.select_option("[data-tk=priority]", "P2 - High")
    pg.select_option("[data-tk=route]", "Escalate to the SOC")
    pg.fill("[data-tk=ip]", ip)
    pg.fill("[data-tk=notes]", f"Rosa approved one Authenticator push at 06:52 CDT from {ip}. Revoked sessions, reset password, MFA re-registration. Escalating.")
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
    pg.fill("[data-a=ip]", ip)
    did = {"rule": "New-InboxRule" in ops, "download": "FileDownloaded" in ops, "search": "SearchQueryPerformed" in ops, "send": "Send" in ops}
    for k, v in did.items():
        if v:
            pg.check(f"[data-c=did][value={k}]")
    pg.fill("[data-a=rule]", rname)
    pg.fill("[data-a=fwd]", fwd)
    for u in others:
        pg.check(f"[data-c=targeted][value={u}]")
    pg.select_option("[data-a=actor]", actor)
    pg.select_option("[data-a=disp]", "True positive - malicious")
    pg.select_option("[data-a=sev]", "High")
    pg.select_option("[data-a=tech]", index=1 + [o.startswith("T1621") for o in pg.eval_on_selector("[data-a=tech]", "s => [...s.options].slice(1).map(o => o.text)")].index(True))
    pg.fill("[data-a=summary]", f"MFA fatigue from {ip}. The attacker set inbox rule {rname} to forward invoice mail to {fwd} and downloaded Dispatch files. Actor: {actor}.")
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
    return fails, p1, p2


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
            fails, p1, p2 = play(pg)
            bad += fails
            print(f"  prologue played: beat 1 {p1}, beat 2 {p2}")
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
