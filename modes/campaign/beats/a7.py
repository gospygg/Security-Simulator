"""Act 1, beat 9 - Knock Knock (SOC). Two nights of VPN logs. A password spray overnight Tuesday - did it get in? (yes, as dwashington, if
beat 3 didn't reset the phished passwords). Exploit probes against CVE-2026-41188 - and, if beat 8 left the hole open, a web shell.
Sets: a7_foothold, a7_contained, a7_webshell, a7_rebuilt, a7_rotated, a7_legacy_fixed (read by Act 2)."""
import random

from .. import world as W
from ..util import F_select, F_radio, F_text, F_area, raw, g_eq, g_keywords
from . import soc

META = {"id": "a7", "n": 9, "title": "Knock Knock", "desk": "soc", "where": "SOC", "clock": "Thu 8 Oct · 09:00 CDT",
        "from": "Nadia Brennan, Security Operations Manager", "role": "SOC analyst (Tier 2)",
        "brief": "Yesterday's VPN change asked for a look back through SG-HOU-01's logs - and there's an alert from early Wednesday that nobody has worked: "
                 "a password spray against the VPN. Nadia wants to know if anyone got in, and whether the VPN hole was used before it was closed.",
        "objectives": ["Size up the password spray", "Find out whether any account got in - and why MFA didn't stop it", "Check for attacks on CVE-2026-41188",
                       "Contain whatever got in", "Write the case summary"]}
NOW = W.cdt(W.THU, "09:00")
SPRAY_IPS = [f"{W.VPN_SPRAY_NET}{i}" for i in range(100, 141)]
SPRAY_USERS = ["admin", "administrator", "vpn", "test", "scanner", "dwashington", "mtorres", "rdelgado", "kpham", "jnguyen"]
PROFILE = {"dwashington": "Fleet-Legacy (password only)", "hkhan": "Fleet-Legacy (password only)", "pcole": "Fleet-Legacy (password only)"}
PROBE_IP = "192.0.2.150"
SHELL = "/remote/clientless/assets/sgcache.php"


def branch(F):
    return {"foothold": not F.get("a1_reset"), "webshell": not F.get("a6_fast") and not F.get("a6_mitigated"),
            "portal_off": W.cdt(W.WED, "08:52") if F.get("a6_mitigated") else (W.cdt(W.WED, "12:30") if F.get("a6_fast") else None)}


def events(F):
    B = branch(F)
    rng = random.Random(1008)
    ev = []
    t = W.cdt(W.TUE, "23:02")
    order = [(ip, u) for ip in SPRAY_IPS for u in SPRAY_USERS]
    rng.shuffle(order)
    for k, (ip, u) in enumerate(order + [(SPRAY_IPS[3], "admin"), (SPRAY_IPS[17], "vpn")]):
        tt = t + k * 26 + rng.randint(0, 20)
        ok = B["foothold"] and u == "dwashington" and ip == W.VPN_WIN_IP
        prof = PROFILE.get(u, "Standard (password + MFA)")
        if ok:
            ev.append(dict(_time=W.cdt(W.WED, "02:14", 9), index="vpn", sourcetype="securegate:auth", appliance="SG-HOU-01", user=u, src_ip=ip, profile=prof,
                           result="success", reason="password accepted (profile has no MFA)", assigned_ip="10.200.0.57"))
            continue
        if u == "mtorres" and B["foothold"]:
            reason = "MFA timed out"                         # his phished password still works - MFA is what stops it
        elif u in W.PEOPLE or u in PROFILE:
            reason = "bad password"
        else:
            reason = "unknown user"
        ev.append(dict(_time=tt, index="vpn", sourcetype="securegate:auth", appliance="SG-HOU-01", user=u, src_ip=ip, profile=prof if reason != "unknown user" else "",
                       result="failure", reason=reason, assigned_ip=""))
    if B["foothold"]:
        ev.append(dict(_time=W.cdt(W.WED, "03:40", 51), index="vpn", sourcetype="securegate:session", appliance="SG-HOU-01", user="dwashington", src_ip=W.VPN_WIN_IP,
                       profile=PROFILE["dwashington"], result="session ended", reason="idle timeout", assigned_ip="10.200.0.57", duration_min=86,
                       bytes_out="2.1 MB", bytes_in="61.4 MB"))
        ev.append(dict(_time=W.cdt(W.WED, "23:31", 2), index="vpn", sourcetype="securegate:auth", appliance="SG-HOU-01", user="dwashington", src_ip=W.VPN_WIN_IP,
                       profile=PROFILE["dwashington"], result="success", reason="password accepted (profile has no MFA)", assigned_ip="10.200.0.61"))
    # the real dwashington, working days from the Galveston yard
    for dd in (W.TUE, W.WED):
        ev.append(dict(_time=W.cdt(dd, "06:31"), index="vpn", sourcetype="securegate:auth", appliance="SG-HOU-01", user="dwashington", src_ip="198.51.100.90",
                       profile=PROFILE["dwashington"], result="success", reason="password accepted (profile has no MFA)", assigned_ip="10.200.0.33"))
    # exploit attempts against the Clientless portal
    off = B["portal_off"]
    for k, (path, desc) in enumerate([("/remote/clientless/..%2f..%2f..%2fetc%2fpasswd", "traversal test"),
                                      ("/remote/clientless/..%2f..%2f..%2fconfig%2fsys.conf", "configuration read"),
                                      ("/remote/clientless/..%2f..%2f..%2fconfig%2fusers.db", "user database read")]):
        tt = W.cdt(W.WED, "04:10") + k * 40
        ev.append(dict(_time=tt, index="sgweb", sourcetype="securegate:web", appliance="SG-HOU-01", src_ip=PROBE_IP, method="GET", uri=path, status=200,
                       bytes=rng.randint(2000, 9000), user_agent="python-requests/2.31"))
    for k in range(6):                                                         # they come back every few hours
        tt = W.cdt(W.WED, "10:20") + k * 4 * 3600
        st_ = 404 if off and tt > off else 200
        ev.append(dict(_time=tt, index="sgweb", sourcetype="securegate:web", appliance="SG-HOU-01", src_ip=PROBE_IP, method="GET",
                       uri="/remote/clientless/..%2f..%2f..%2fconfig%2fsys.conf", status=st_, bytes=7713 if st_ == 200 else 312, user_agent="python-requests/2.31"))
    if B["webshell"]:
        ev.append(dict(_time=W.cdt(W.WED, "15:12"), index="sgweb", sourcetype="securegate:web", appliance="SG-HOU-01", src_ip=PROBE_IP, method="POST",
                       uri="/remote/clientless/..%2f..%2fbin%2fsh", status=200, bytes=88, user_agent="python-requests/2.31"))
        for k in range(9):
            ev.append(dict(_time=W.cdt(W.WED, "15:14") + k * 3700, index="sgweb", sourcetype="securegate:web", appliance="SG-HOU-01", src_ip=PROBE_IP,
                           method="POST", uri=SHELL, status=200, bytes=rng.randint(200, 4000), user_agent="Mozilla/5.0"))
    # ordinary traffic
    users = [u for u in W.PEOPLE if u not in ("nbrennan",)] + ["hkhan", "pcole", "sgarcia", "mreed"]
    for _ in range(260):
        u = rng.choice(users)
        tt = NOW - rng.randint(0, 3 * 86400)
        hour = int(((tt - 5 * 3600) % 86400) // 3600)
        if not 6 <= hour <= 20:
            continue
        ev.append(dict(_time=tt, index="vpn", sourcetype="securegate:auth", appliance="SG-HOU-01", user=u, src_ip=f"198.51.100.{rng.randint(80, 130)}",
                       profile=PROFILE.get(u, "Standard (password + MFA)"), result="success",
                       reason="password + MFA" if u not in PROFILE else "password accepted (profile has no MFA)", assigned_ip=f"10.200.0.{rng.randint(10, 250)}"))
    for _ in range(180):
        tt = NOW - rng.randint(0, 3 * 86400)
        ev.append(dict(_time=tt, index="sgweb", sourcetype="securegate:web", appliance="SG-HOU-01", src_ip=f"198.51.100.{rng.randint(80, 130)}", method="GET",
                       uri=rng.choice(["/remote/login", "/remote/logincheck", "/remote/clientless/home", "/favicon.ico"]), status=200, bytes=rng.randint(300, 5000),
                       user_agent="Mozilla/5.0"))
    for e in ev:
        raw(e)
    ev.sort(key=lambda e: e["_time"])
    return ev


_EV = {}


def ev_cached(F):
    B = branch(F)
    k = (B["foothold"], B["webshell"], B["portal_off"])
    if k not in _EV:
        _EV[k] = events(F)
    return _EV[k]


INTEL = {W.VPN_WIN_IP: ("BRACKISH TIDE", "TLP:AMBER", f"{W.ISAC}, bulletin GCML-2026-121", "Part of a residential-proxy range used for VPN password spraying."),
         f"{W.VPN_SPRAY_NET}0/24": ("BRACKISH TIDE", "TLP:AMBER", f"{W.ISAC}, bulletin GCML-2026-121", "Whole range used for VPN password spraying in October."),
         PROBE_IP: ("BRACKISH TIDE", "TLP:AMBER", f"{W.ISAC}, bulletin GCML-2026-121", f"Scanner exploiting {'CVE-2026-41188'} (SecureGate) since 6 October.")}
OPTS_OK = ["dwashington - Darius Washington, Fleet", "mtorres - Miguel Torres, Dispatch", "admin - the appliance's local admin",
           "None of them - every attempt failed"]
WHYS = ["Their VPN profile, Fleet-Legacy, accepts a password alone - no MFA", "The users approved the attacker's MFA push prompts at 2 a.m.",
        "MFA was switched off for the whole VPN during Wednesday's change", "The spray replayed stolen session cookies, which skip the MFA step"]
PROBE = ["No - nothing in the web log touches the vulnerable portal path at all",
         "Yes - they read its configuration and user files (HTTP 200) before the hole was closed",
         "Yes - but every attempt was refused (HTTP 404) because the portal was already off",
         "Yes - they read the configuration, then planted a web shell that's still being used"]
ACTIONS = [
    ("kill", "Kill dwashington's VPN sessions, reset his password and revoke his sessions", "Logs him out of the VPN and everything else, and forces a new password."),
    ("legacy", "Move every Fleet-Legacy account to the MFA profile", "Ends password-only VPN logins for dwashington, hkhan and pcole."),
    ("block", f"Block {W.VPN_SPRAY_NET}0/24 and {PROBE_IP} at the edge firewall", "Drops everything from the spray range and the exploit scanner."),
    ("rotate", "Rotate every secret stored in SG-HOU-01's configuration (LDAP bind account, local admin, RADIUS key)", "New credentials everywhere the appliance's config had one."),
    ("rebuild", "Take SG-HOU-01 offline, rebuild it from a clean 9.2.5 image and restore a known-good config", "About 2 hours without the Houston VPN; Galveston takes the load."),
    ("shutdown", "Shut the VPN down for everyone until next week", "Nobody works remotely for five days."),
    ("reset_all", "Force a password reset for every Kestrel account", "All ~400 people change their password today."),
]
REPORT = [F_select("ips", "How many different IP addresses did the password spray come from?", ["8", "41", "140", "412"]),
          F_radio("who", "Which account logged in successfully from a spray address?", OPTS_OK),
          F_radio("why", "Some VPN accounts can log in with a password alone. Why?", WHYS),
          F_radio("probe", "Did anyone attack CVE-2026-41188 on SG-HOU-01?", PROBE),
          F_text("scanner", "Source IP of the exploit attempts", "x.x.x.x"),
          F_area("summary", "Case summary - for Nadia", "The spray, what got in, the exploit attempts, what you contained.")]
KEYS = {f["id"] for f in REPORT}


def view(st, F, d):
    n_fail = sum(1 for e in ev_cached(F) if e["index"] == "vpn" and e["result"] == "failure" and e["src_ip"].startswith(W.VPN_SPRAY_NET))
    a = {"id": "ALR-20261007-0031", "title": f"VPN: password spray - {n_fail} failed logins from many addresses", "severity": "High", "time": W.cdt(W.WED, "03:05"),
         "rule": "SecureGate - 50+ failures across 5+ users in 30 min", "user": "multiple",
         "detail": "SG-HOU-01 logged a burst of failed logins against many accounts from a range of addresses between Tuesday 23:00 and Wednesday 03:00 CDT."}
    idx = "index=vpn (SecureGate logins and sessions) · index=sgweb (SecureGate web portal requests)"
    rows = [["Yesterday's change", ("Emergency - patched to 9.2.5 by 12:30 Wed" if F.get("a6_fast") else "Not patched yet (waiting for Thursday's CAB)")
             + ("; Clientless portal disabled at 08:52 Wed" if F.get("a6_mitigated") else "")],
            ["Phished passwords (Friday)", "rdelgado, mtorres, dwashington - " + ("reset on Tuesday" if F.get("a1_reset") else "never reset")]]
    return soc.desk(st, a, [["Appliance", "SG-HOU-01 (Houston HQ)"], ["Now", "2026-10-08 14:00:00 UTC (09:00 CDT)"], ["Log sources", idx]],
                    {"title": "Context from the case", "text": "What else you know:", "rows": rows}, idx, "index=vpn result=failure",
                    ACTIONS, REPORT, hint="index=vpn result=failure | stats dc(src_ip)", days=3)


def _outcome(F):
    B = branch(F)

    def out(a):
        return {"kill": "dwashington's VPN sessions killed, password reset, all sessions revoked." + (" (An attacker session from 203.0.113.122 drops.)" if B["foothold"] else ""),
                "legacy": "Fleet-Legacy retired. dwashington, hkhan and pcole now need MFA on the VPN.",
                "block": "Edge firewall rule added for 203.0.113.0/24 and 192.0.2.150.",
                "rotate": "LDAP bind account, local admin and RADIUS shared secret rotated. Two integrations needed their new secrets - IT Ops sorted it by 11:00.",
                "rebuild": "SG-HOU-01 rebuilt from a clean 9.2.5 image and a known-good configuration. Houston users were on Galveston's VPN for two hours."
                           + (f" The web shell ({SHELL}) is gone with it." if B["webshell"] else ""),
                "shutdown": "VPN shut down for everyone. Dispatch can't reach remote drivers' tablets; Dale Kim is on the phone.",
                "reset_all": "400 password resets. The service desk queue hits 260 tickets by lunch."}[a]
    return out


def act(st, op, body, F, d):
    return soc.act(st, op, body, lambda: ev_cached(F), NOW, INTEL, ACTIONS, _outcome(F), KEYS, days=3)


def need(F):
    B = branch(F)
    n = {"legacy", "block", "rotate"}
    if B["foothold"]:
        n.add("kill")
    if B["webshell"]:
        n.add("rebuild")
    return n


def grade(st, F):
    B = branch(F)
    a = st.get("answers") or {}
    acts = set(st.get("actions") or [])
    who = OPTS_OK[0] if B["foothold"] else OPTS_OK[3]
    probe = PROBE[3] if B["webshell"] else PROBE[1]
    items = [g_eq("Spray sources", a.get("ips"), "41", 8, "stats dc(src_ip) over the failures: 41 addresses, 203.0.113.100-140."),
             g_eq("Successful spray login", a.get("who"), who, 14, f"dwashington from {W.VPN_WIN_IP} at 02:14 Wednesday - the password he typed into Friday's fake page."
                  if B["foothold"] else "None - the phished passwords had been reset on Tuesday, so the spray found nothing that worked."),
             g_eq("Why password-only logins work", a.get("why"), WHYS[0], 10, "The 'profile' field: Fleet-Legacy has no MFA. mtorres's phished password worked too - "
                  "but his profile asked for MFA, and that's where it stopped." if B["foothold"] else "The 'profile' field: Fleet-Legacy has no MFA."),
             g_eq("Exploit attempts", a.get("probe"), probe, 14, ("They read sys.conf and users.db at 04:10 Wednesday, got a shell at 15:12 and have used "
                  f"{SHELL} every hour since." if B["webshell"] else "At 04:10 Wednesday the files came back with HTTP 200 - before anyone knew. "
                  "Later attempts " + ("got 404s once the portal was off." if B["portal_off"] else "stopped."))),
             g_eq("Exploit source", a.get("scanner"), PROBE_IP, 6, "")]
    nd = need(F)
    per = round(36 / len(nd), 1)
    why = {"kill": "The attacker has dwashington's VPN access and used it twice.", "legacy": "Password-only VPN access is how the spray could ever work.",
           "block": "Cut off the spray range and the scanner.", "rotate": "They read the appliance's config - every secret in it must be treated as stolen.",
           "rebuild": "A web shell on the VPN appliance: you can't trust that box until it's rebuilt."}
    for k in sorted(nd):
        items.append((next(x[1] for x in ACTIONS if x[0] == k), per if k in acts else 0, per, why[k]))
    bad = [k for k in ("shutdown", "reset_all") if k in acts] + (["rebuild"] if "rebuild" in acts and not B["webshell"] else [])
    items.append(("Kept the response in proportion", 0 if bad else 6, 6, ("Not needed: " + ", ".join(next(x[1] for x in ACTIONS if x[0] == k) for k in bad)) if bad else ""))
    items.append(g_keywords("Case summary", a.get("summary"), [["spray", "brute"], ["fleet-legacy", "mfa"], ["41188", "config", "sys.conf"], [PROBE_IP, "203.0.113"]], 6, ""))
    flags = {"a7_foothold": B["foothold"], "a7_contained": (not B["foothold"]) or "kill" in acts, "a7_webshell": B["webshell"],
             "a7_rebuilt": "rebuild" in acts, "a7_rotated": "rotate" in acts, "a7_legacy_fixed": "legacy" in acts}
    return items, flags


def consequences(F):
    out = []
    if F.get("a7_foothold"):
        out.append("dwashington's VPN access was BRACKISH TIDE's for two nights. 61 MB came into the network over those sessions - tools, not data. "
                   + ("It's shut now." if F.get("a7_contained") else "It's still open."))
    if F.get("a7_webshell"):
        out.append("There was a web shell on the Houston VPN appliance for 18 hours. " + ("It's been rebuilt." if F.get("a7_rebuilt") else "It's still there."))
    if not F.get("a7_rotated"):
        out.append("The secrets in SG-HOU-01's config - including the LDAP bind account - are still the ones BRACKISH TIDE read on Wednesday.")
    out.append("Nadia closes the week with one question nobody can answer yet: what did they do with the access they had? Act 2 begins after your checkpoint.")
    return out


def story(F):
    out = []
    if F.get("a7_foothold"):
        out.append("The VPN password spray got in as dwashington (Fleet-Legacy, no MFA).")
    if F.get("a7_webshell"):
        out.append("SG-HOU-01 had a web shell for 18 hours.")
    out.append("SG-HOU-01's configuration was read by the attacker; its secrets were " + ("rotated." if F.get("a7_rotated") else "not rotated."))
    return out


def mentor(st, F):
    return ("Searches run: " + (" || ".join(st.get("history", [])[-5:]) or "none") + "\nResponse actions taken: " + (", ".join(st.get("actions", [])) or "none"))
