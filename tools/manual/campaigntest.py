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
import json  # noqa: E402
from modes.campaign.beats import a1, a3, a4, a5, a6, a7, a8, b1, b2, b3, b4, b5, b6, b7, b8, b9, c1, c2, c3, c4, c5, c6, c7, c8, c9, d1, d2, d3, d4, d5, d6, d7, d8, d9, e1, e2, e3  # noqa: E402
from modes.campaign.solve import MODEL_A4, MODEL_B2, MODEL_C4, MODEL_D5  # noqa: E402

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
    scores |= act2(pg, fails)
    scores |= act3(pg, fails)
    scores |= act4(pg, fails)
    scores |= epilogue(pg, fails)
    restart_act(pg, fails)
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
    pg.click(".cp-nav .nav-it[data-p=home]")
    return sc


def flags():
    """What the beats so far decided - read from the save the server writes after every beat (used only to know which answers are right)."""
    return json.load(open(os.path.join(SAVE, "campaign", "progress.json"), encoding="utf-8"))["flags"]


def tab(pg, t):
    pg.click(f".tb > .sc-tabs button[data-tab={t}]")


def tabs_report(pg, values):
    tab(pg, "__report")
    pg.wait_for_selector("#tb-go")
    pg.evaluate(FILL, [values])
    pg.wait_for_timeout(700)
    pg.click("#tb-go")
    confirm(pg)


def obj(pg, name, action):
    i = pg.evaluate("""(n) => [...document.querySelectorAll('.tb-obj tr[data-i]')].find((tr) => tr.cells[0].innerText.trim() === n).dataset.i""", name)
    pg.click(f".tb-obj tr[data-i='{i}']")
    pg.click(f".tb-detail [data-act={action}]")
    confirm(pg)
    pg.wait_for_selector(f".tb-detail .hd-act.done [data-act={action}]")


def act2(pg, fails):
    sc = {}
    # beat 11 - the hunt
    F = flags()
    next_beat(pg)
    if not soc_beat(pg, b1.REQUIRED, {"client": W.FIN022[1], "roasted": list(W.ROASTED), "used": "svc_backup", "tasks": b1.infected(F), "rogue": W.ROGUE,
                                      "creator": "svc_backup", "c2": W.C2B_DOMAIN, "why": b1.REPORT[7]["options"][0],
                                      "summary": f"Kerberoasting (RC4) from KST-FIN-022, svc_backup cracked, TideSync scheduled tasks, {W.ROGUE} created."},
                    "index=wineventlog EventCode=4769 Ticket_Encryption_Type=0x17 | stats count dc(Service_Name) by Client_Address", W.FIN022[1]):
        fails.append("beat 11: the Kerberoasting search didn't show KST-FIN-022's address")
    sc["b1"] = debrief(pg, "beat 11", fails)
    # beat 12 - the sweep script
    next_beat(pg)
    pg.fill("#sd-code", MODEL_B2)
    pg.click("#sd-run")
    pg.wait_for_selector(".sd-st:has-text('matches exactly')", timeout=20000)
    pg.evaluate(FILL, [{"q1": b2.Q1[0], "q2": b2.Q2[0]}])
    pg.wait_for_timeout(700)
    pg.click("#sd-go")
    confirm(pg)
    sc["b2"] = debrief(pg, "beat 12", fails)
    if "found every infected host" not in pg.inner_text(".cp-story-ch"):
        fails.append("beat 12: the debrief didn't say how the sweep changed the story")
    # beat 13 - the directory
    F = flags()
    next_beat(pg)
    pg.wait_for_selector(".tb-obj")
    for o, acts, _l, _w in b3.need(F):
        obj(pg, o, acts.split("|")[0])
    obj(pg, "jsmith", "disable")
    tab(pg, "audit")
    pg.wait_for_selector(".tb-rec")
    if W.ROGUE not in pg.inner_text(".tb-list"):
        fails.append("beat 13: the audit log doesn't show the rogue account being created")
    tabs_report(pg, {"how": b3.REPORT[0]["options"][1], "principle": "Least privilege", "mitig": ["long", "aes", "gmsa", "mon"], "delete": b3.REPORT[3]["options"][0],
                     "notes": f"Disabled {W.ROGUE}, removed the delegation, new passwords and AES only for the roasted accounts."})
    sc["b3"] = debrief(pg, "beat 13", fails)
    # beat 14 - the portal, through the request editor
    next_beat(pg)
    pg.wait_for_selector("#rp-raw")
    pg.click("[data-tpl='0']")
    with pg.expect_response(lambda r: "/api/campaign/act" in r.url):
        pg.click("#rp-send")
    pg.wait_for_selector(".rp-resp:has-text('token')")
    other = next(i for i in range(51800, 51990) if b4.shipment(i)["customer_id"] != "CUST-9001")
    pg.fill("#rp-raw", f"GET /api/shipments/{other} HTTP/1.1\nHost: {W.PORTAL}\nAuthorization: Bearer {b4.TOKEN}")
    with pg.expect_response(lambda r: "/api/campaign/act" in r.url):
        pg.click("#rp-send")
    pg.wait_for_timeout(300)
    if "CUST-9001" in pg.inner_text(".rp-resp") or "200" not in pg.locator(".rp-h").nth(1).inner_text():
        fails.append("beat 14: changing the shipment ID didn't return another customer's shipment")
    R = b4.REPORT
    tabs_report(pg, {"vuln": R[0]["options"][0], "owasp": R[1]["options"][0], "cwe": R[2]["options"][0], "evidence": str(other), "fix": R[4]["options"][0],
                     "abused": R[5]["options"][0], "who": "CUST-9314", "impact": ["scam", "theft", "priv"],
                     "summary": f"IDOR - broken access control. CUST-9314 scraped from {W.SCRAPER_IP}. Fix: check the owner server-side."})
    sc["b4"] = debrief(pg, "beat 14", fails)
    # beat 15 - prioritization
    next_beat(pg)
    pg.evaluate(FILL, [{"top": sorted(b5.TOP), "app01": b5.APP01_OPTS[0], "prn": b5.PRN_OPTS[0], "owner": b5.OWNERS[0], "expiry": b5.EXPIRY[0],
                        "comp": ["vlan", "acl", "telnet", "mon"], "bmt": b5.BMT_OPTS[0], "cvss": "Environmental", "metric": b5.METRIC[0],
                        "notes": "BKP01 backups first, then the portal IDOR, then Kerberos on DC01."}])
    pg.wait_for_timeout(700)
    pg.click("#fd-go")
    confirm(pg)
    sc["b5"] = debrief(pg, "beat 15", fails)
    # beat 16 - the timeline
    F = flags()
    next_beat(pg)
    pg.wait_for_selector(".tb-rec")
    pg.fill("#tb-q", "OUTLOOK")
    pg.wait_for_timeout(600)
    if "Invoice_INV-20417.iso" not in pg.inner_text(".tb-list"):
        fails.append("beat 16: filtering the timeline for OUTLOOK didn't show the ISO being saved")
    R = b6.REPORT
    tabs_report(pg, {"hash": R[0]["options"][0], "arrived": "2026-10-05 15:12:51", "saved_by": "OUTLOOK.EXE", "first": "cmd.exe", "persist": ["run", "task"],
                     "roast": R[5]["options"][0], "staged": R[6]["options"][0 if F.get("a3_exfil") else 1], "volatile": R[7]["options"][0],
                     "story": "Outlook attachment, ISO and LNK, cmd then rundll32; Run key and scheduled task; PowerShell Kerberoasting for tickets."})
    sc["b6"] = debrief(pg, "beat 16", fails)
    # beat 17 - the tabletop: always the best option, found by its text (the screen shuffles them)
    F = flags()
    next_beat(pg)
    for inj in b7.injects(F):
        best = inj["opts"][0][0]
        pg.wait_for_selector(f".tt-inj.open [data-id={inj['id']}]")
        pg.locator(f".tt-inj.open [data-id={inj['id']}]").filter(has_text=best[:60]).click()
        confirm(pg)
        pg.wait_for_selector(f".tt-out.g-ok >> nth={b7.injects(F).index(inj)}")
    pg.wait_for_selector("#tt-go")
    pg.evaluate(FILL, [{"summary": "One window tonight: C2 blocked first, then accounts, then rebuilds. krbtgt reset twice. Legal tells customers; the insurer is notified."}])
    pg.wait_for_timeout(700)
    pg.click("#tt-go")
    confirm(pg)
    sc["b7"] = debrief(pg, "beat 17", fails)
    # beat 18 - validation
    F = flags()
    R8 = b8.residuals(F)
    next_beat(pg)
    if not soc_beat(pg, b8._needed(R8), {"hosts": R8["beaconing"] or ["none"], "newc2": b8.C2C_DOMAIN if R8["tipped"] else "none", "open": b8._open_truth(R8),
                                         "verdict": b8.VERDICT[1] if b8._clean(R8) else b8.VERDICT[0], "why_monitor": b8.REPORT[4]["options"][0],
                                         "summary": "Checked everything since 23:40 for C2 beacons; heightened monitoring for 30 days."},
                    "index=proxy dest_host=*telemetry* | stats count max(_time) by host", "FS01"):
        fails.append("beat 18: the C2 search didn't show FS01's check-ins before the eviction")
    sc["b8"] = debrief(pg, "beat 18", fails)
    # beat 19 - Checkpoint 2
    next_beat(pg)
    vals = {}
    for i, lab in enumerate(pg.locator(".cf-q").all_inner_texts()):
        q = next(q for q in b9.POOL if lab.split(". ", 1)[1].startswith(q[1][:40]))
        vals[f"q{i}"] = q[2][0]
    pg.evaluate(FILL, [vals])
    pg.wait_for_timeout(700)
    pg.click("#fd-go")
    confirm(pg)
    sc["b9"] = debrief(pg, "beat 19", fails)
    pg.click("#db-map")
    pg.wait_for_selector(".cp-home")
    if pg.locator(".cp-beat.st-done").count() != 19:
        fails.append(f"the map shows {pg.locator('.cp-beat.st-done').count()} finished beats, not 19")
    return sc


def form_beat(pg, vals, go="#fd-go"):
    pg.evaluate(FILL, [vals])
    pg.wait_for_timeout(700)
    pg.click(go)
    confirm(pg)


def tabletop(pg, injects, summary):
    for k, inj in enumerate(injects):
        best = max(inj["opts"], key=lambda o: o[1])[0]
        pg.wait_for_selector(f".tt-inj.open [data-id={inj['id']}]")
        pg.locator(f".tt-inj.open [data-id={inj['id']}]").filter(has_text=best[:60]).click()
        confirm(pg)
        pg.wait_for_selector(f".tt-out.g-ok >> nth={k}")
    pg.wait_for_selector("#tt-go")
    form_beat(pg, {"summary": summary}, "#tt-go")


def act3(pg, fails):
    sc = {}
    # beat 20 - the leak
    next_beat(pg)
    pg.wait_for_selector(".tb-docs")
    if "seal no." not in pg.inner_text(".tb-docs").lower():
        fails.append("beat 20: the leaked sample isn't shown")
    R = c1.REPORT
    tabs_report(pg, {"source": c1.SOURCE[0], "why": ["seal", "dates", "drop"], "kind": "An insider with legitimate access", "need": ["dana", "legal", "hr"],
                     "next": R[4]["options"][0], "summary": "RouteMaster Full detail export (seal numbers, dock doors) after the fixes - an insider."})
    sc["c1"] = debrief(pg, "beat 20", fails)
    # beat 21 - who exported (its briefing must warn that choices here change the story)
    pg.click(".cp-nav .nav-it[data-p=home]")
    pg.wait_for_selector("#hm-next")
    pg.click("#hm-next")
    pg.wait_for_selector("#br-go")
    if not pg.is_visible(".cp-branch"):
        fails.append("beat 21: the briefing didn't warn that its choices change the story")
    pg.click("#br-go")
    pg.wait_for_selector("#cp-work > *")
    if "CHANGES THE STORY" not in pg.inner_text("#cp-ctx"):
        fails.append("beat 21: the context bar doesn't flag a story-changing beat")
    R = c2.REPORT
    if not soc_beat(pg, c2.REQUIRED + ["block"], {"who": W.INSIDER, "report": "Full detail", "how": ["web", "usb"], "nights": "4", "serial": W.USB_SERIAL,
                                                  "billing": R[5]["options"][0], "why_quiet": R[6]["options"][0],
                                                  "summary": f"{W.INSIDER}: Full detail at night, to {W.FILEDROP} and USB. Hold and image preserved."},
                    'index=routemaster report="Full detail" | stats count sum(rows) by user', W.INSIDER):
        fails.append("beat 21: the export search didn't show the insider")
    sc["c2"] = debrief(pg, "beat 21", fails)
    # beat 22 - the case meeting
    next_beat(pg)
    tabletop(pg, c3.injects(flags()), "Monitoring under policy with Legal; need-to-know, code name; HR-led interview; police referral is Legal's call.")
    sc["c3"] = debrief(pg, "beat 22", fails)
    # beat 23 - off hours
    next_beat(pg)
    pg.fill("#sd-code", MODEL_C4)
    pg.click("#sd-run")
    pg.wait_for_selector(".sd-st:has-text('matches exactly')", timeout=20000)
    form_beat(pg, {"q1": c4.Q1[0], "q2": c4.Q2[0]}, "#sd-go")
    sc["c4"] = debrief(pg, "beat 23", fails)
    # beat 24 - forensics
    F = flags()
    next_beat(pg)
    pg.wait_for_selector(".tb-rec")
    pg.fill("#tb-q", "USBSTOR")
    pg.wait_for_timeout(600)
    if W.USB_SERIAL not in pg.inner_text(".tb-list"):
        fails.append("beat 24: filtering the timeline for USBSTOR didn't show the stick")
    R = c5.REPORT
    tabs_report(pg, {"rely": R[0]["options"][0], "first": c5.FIRST[0], "proof": ["usbstor", "lnk", "setupapi"], "cleaned": R[3]["options"][0 if F.get("c2_tipped") else 1],
                     "buyer": R[4]["options"][0], "then": R[5]["options"][0], "story": f"SanDisk USB, LNK files from Downloads, uploads to {W.FILEDROP}, backups asked about."})
    sc["c5"] = debrief(pg, "beat 24", fails)
    # beat 25 - the meeting
    F = flags()
    next_beat(pg)
    R = c6.REPORT
    if not soc_beat(pg, c6.needed(F), {"acct": W.INSIDER_APP_ACCT, "dest": W.INSIDER_EXT_MAIL, "runs": "5", "why_missed": R[3]["options"][0], "phone": R[4]["options"][0],
                                       "lessons": ["sso", "review", "sched", "dlpblock"], "summary": f"Disabled {W.INSIDER_APP_ACCT}, the scheduled job, selective Intune wipe."},
                    "index=routemaster action=scheduled_export | stats count by owner job destination", W.INSIDER_EXT_MAIL):
        fails.append("beat 25: the scheduled export search didn't show the outside address")
    sc["c6"] = debrief(pg, "beat 25", fails)
    # beats 26 and 27 - forms
    next_beat(pg)
    form_beat(pg, {"dwell": "17", "contain": "3"} | {k: p for k, _t, p in c7.STEPS} | {"causes": ["rights", "local", "dlp", "sched"],
              "fixes": ["rbac", "sso", "block", "alert", "ueba"], "notify": c7.NOTIFY[0], "summary": "An insider exported RouteMaster data; contained; DLP and SSO fixes."})
    sc["c7"] = debrief(pg, "beat 26", fails)
    next_beat(pg)
    form_beat(pg, {"kind": c8.KIND[0], "conf": c8.CONF[0], "links": ["isac", "wallet", "backup"], "next": c8.NEXT[0], "prep": ["offline", "admins", "restore", "watch"],
                   "share": c8.SHARE[0], "summary": f"{W.BUYER} linked to BRACKISH TIDE, moderate confidence; ransomware next; harden the backups."})
    sc["c8"] = debrief(pg, "beat 27", fails)
    # beat 28 - Checkpoint 3
    next_beat(pg)
    vals = {}
    for i, lab in enumerate(pg.locator(".cf-q").all_inner_texts()):
        q = next(q for q in c9.POOL if lab.split(". ", 1)[1].startswith(q[1][:40]))
        vals[f"q{i}"] = q[2][0]
    form_beat(pg, vals)
    sc["c9"] = debrief(pg, "beat 28", fails)
    pg.click("#db-map")
    pg.wait_for_selector(".cp-home")
    if pg.locator(".cp-beat.st-done").count() != 28:
        fails.append(f"the map shows {pg.locator('.cp-beat.st-done').count()} finished beats, not 28")
    return sc


def act4(pg, fails):
    sc = {}
    next_beat(pg)
    form_beat(pg, {"plans": ["bcp", "drp", "comms"], "safety": d1.SAFETY[0], "first": d1.FIRST[0], "rto": d1.RTO_DEF[0], "comms": d1.COMMS[0], "tape": d1.TAPE[0],
                   "contractor": d1.CONTRACTOR[0], "summary": "BCP and DRP active; call tree and group text; safety first; evacuate when told."})
    sc["d1"] = debrief(pg, "beat 29", fails)
    F = flags()
    next_beat(pg)
    R = d2.REPORT
    hosts = d2.hit(F)
    if not soc_beat(pg, d2.need(F), {"acct": d2.account(F), "family": R[1]["options"][0], "first": hosts[0], "count": str(len(hosts)),
                                     "backups": R[4]["options"][0 if F.get("c8_prep") else 1], "tech": R[5]["options"][0], "why_on": R[6]["options"][0],
                                     "summary": f"TideLock ransomware from 00:52 as {d2.account(F)}; hosts isolated; contained."},
                    "index=edr action=mass_rename | stats min(_time) as started count by host | sort started", hosts[0]):
        fails.append("beat 30: the encryption search didn't show the first host")
    sc["d2"] = debrief(pg, "beat 30", fails)
    F = flags()
    next_beat(pg)
    tab(pg, "fw")
    pg.wait_for_selector(".tb-rec")
    pg.fill("#tb-q", "rclone")
    pg.wait_for_timeout(600)
    if "203.0.113.214" not in pg.inner_text(".tb-list"):
        fails.append("beat 31: filtering the egress log for rclone found nothing")
    R = d3._report(F)
    tabs_report(pg, {"claim": R[0]["options"][0], "decide": d3.DECIDE[0], "checks": ["ofac", "insurer", "le", "restore", "verify"], "guarantee": d3.FACTS[0],
                     "extortion": "Double extortion", "brief": f"TideLock ransomware; about {d3.stolen_gb(F)} GB taken; recovery from backup; the board must decide."})
    sc["d3"] = debrief(pg, "beat 31", fails)
    next_beat(pg)
    form_beat(pg, {"channel": d4.CHANNEL[0]} | dict(d4.RIGHT) | {"hold": d4.HOLD[0], "never": ["ransom", "who", "attrib", "promise"], "cadence": d4.CADENCE[0],
                   "plan": "Out-of-band phones; one spokesperson, Lena; account managers for customers; updates at 09:00 and 17:00."})
    sc["d4"] = debrief(pg, "beat 32", fails)
    F = flags()
    next_beat(pg)
    pg.fill("#sd-code", MODEL_D5)
    pg.click("#sd-run")
    pg.wait_for_selector(".sd-st:has-text('matches exactly')", timeout=20000)
    form_beat(pg, {"q1": d5._questions(F)[0]["options"][0], "q2": d5.Q2[0]}, "#sd-go")
    sc["d5"] = debrief(pg, "beat 33", fails)
    next_beat(pg)
    form_beat(pg, dict(d6.RIGHT) | {"checks": ["isolated", "sweep", "patch", "creds", "edr"], "ntds": d6.NTDS[0],
                                    "summary": "Active Directory first in the isolated clean network; sweep for persistence; krbtgt twice and every password."})
    sc["d6"] = debrief(pg, "beat 34", fails)
    next_beat(pg)
    form_beat(pg, {"mttd": "2:54", "mttc": "49", "down": "45"} | {k: r for k, _t, r in d7.METRICS} | {"board": ["impact", "status", "cause", "ask"], "order": d7.ORDER_[0],
                   "summary": "Ransomware during the hurricane was contained and stopped; systems restored; we need investment decisions."})
    sc["d7"] = debrief(pg, "beat 35", fails)
    next_beat(pg)
    tabletop(pg, d8.injects(flags()), "What went well and what worked; MFA everywhere; immutable backup copies; each change has an owner.")
    sc["d8"] = debrief(pg, "beat 36", fails)
    next_beat(pg)
    vals = {}
    for i, lab in enumerate(pg.locator(".cf-q").all_inner_texts()):
        q = next(q for q in d9.POOL if lab.split(". ", 1)[1].startswith(q[1][:40]))
        vals[f"q{i}"] = q[2][0]
    form_beat(pg, vals)
    sc["d9"] = debrief(pg, "beat 37", fails)
    pg.click("#db-map")
    pg.wait_for_selector(".cp-home")
    if pg.locator(".cp-beat.st-done").count() != 37:
        fails.append(f"the map shows {pg.locator('.cp-beat.st-done').count()} finished beats, not 37")
    return sc


def epilogue(pg, fails):
    sc = {}
    next_beat(pg)
    form_beat(pg, {k: r for k, _t, r in e1.STEPS} | {"external": ["summary", "data", "actions", "contact"], "retain": e1.RETAIN[0], "share": e1.SHARE[0], "std": e1.STD[0],
                   "summary": "Phishing, Kerberoasting and credential theft, an insider, then TideLock ransomware; MFA and immutable backup fixes."})
    sc["e1"] = debrief(pg, "beat 38", fails)
    next_beat(pg)
    tabletop(pg, e2.injects(flags()), "MFA everywhere, immutable backup copies, a test every quarter, and third-party contractor controls.")
    sc["e2"] = debrief(pg, "beat 39", fails)
    if "CLEAR WATER" not in pg.inner_text(".cp-cons"):
        fails.append("beat 39: a near-perfect campaign should end in Clear Water")
    next_beat(pg)
    vals = {k: r for k, _t, r in e3.LAB1} | {k: r for k, _t, r in e3.LAB2} | {"l3": sorted(e3.LAB3_RIGHT)}
    pools = [q for pool, _n, _d in e3.POOLS for q in pool]
    for i, lab in enumerate(pg.locator(".cf-q").all_inner_texts()):
        q = next(q for q in pools if lab.split(". ", 1)[1].startswith(q[1][:40]))
        vals[f"q{i}"] = q[2][0]
    if len(vals) != 5 + 5 + 1 + 48:
        fails.append(f"beat 40: expected 3 labs and 48 questions, found {len(vals)} answers")
    form_beat(pg, vals)
    sc["e3"] = debrief(pg, "beat 40", fails)
    pg.click("#db-map")
    pg.wait_for_selector(".cp-home")
    if pg.locator(".cp-beat.st-done").count() != 40 or not pg.is_visible("#hm-done"):
        fails.append(f"the map shows {pg.locator('.cp-beat.st-done').count()} finished beats and no 'campaign complete' - want all 40")
    return sc


def restart_act(pg, fails):
    """Settings: restart the epilogue - back to 37 finished beats, with beat 38 open again."""
    pg.click("#tb-settings")
    pg.wait_for_selector(".st-reset[data-m=campaign] [data-mact=reset_act]")
    if "Epilogue" not in pg.inner_text(".st-reset[data-m=campaign] [data-mact=reset_act]"):
        fails.append("Settings: the campaign's restart button doesn't name the epilogue")
    pg.click(".st-reset[data-m=campaign] [data-mact=reset_act]")
    pg.fill("#tc-t", "RESET")
    with pg.expect_response(lambda r: "/api/core/mode_action" in r.url):
        pg.click("#tc-yes")
    pg.wait_for_timeout(400)
    pg.click("#modetabs .mtab[data-m=campaign]")
    pg.click(".cp-nav .nav-it[data-p=home]")
    pg.wait_for_selector(".cp-home")
    pg.wait_for_timeout(400)
    if pg.locator(".cp-beat.st-done").count() != 37 or not pg.is_visible(".cp-beat.st-open[data-b=e1]"):
        fails.append(f"after restarting the epilogue the map shows {pg.locator('.cp-beat.st-done').count()} finished beats (want 37, with beat 38 open)")


def main():
    cfile = os.path.join(SAVE, "campaign", "progress.json")
    backup = cfile + ".test-backup"
    if os.path.exists(cfile):
        shutil.copy(cfile, backup)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.goto(BASE)
        pg.wait_for_selector("#modetabs .mtab")
        pg.click("#modetabs .mtab[data-m=campaign]")      # the shell reopens the last mode you used - make that the campaign, so loading
        pg.wait_for_timeout(1500)                           # the page during the test doesn't open (and save) some other mode
        b.close()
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
            print("  Acts 1-4 and the epilogue played: " + ", ".join(f"{k} {v}%" for k, v in sc.items()))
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
