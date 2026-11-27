"""Choices that change the story. For each beat: the flags it sets that later beats read, and what to tell the player when their choice sent
the story one way or the other. Shown in the debrief (first completion only) under 'This changed the story', and the briefing of any beat
listed here warns - without saying which choices - that what you do here changes later beats.

Each entry: (test(flags) -> bool, "warn" | "good", message). Messages say what changed, never how to have played it."""
from . import world as W


def _sweep_missed(F):
    from .beats.b2 import sweep_truth
    return [h for h in sweep_truth(F) if h not in (F.get("b2_found") or [])]


BRANCHES = {
    "p1": [(lambda F: not (F.get("revoked") and F.get("reset")), "warn",
            "Rosa's session or password survived the call - the attacker kept a way into her mailbox. The next beat shows what they did with it.")],
    "a1": [(lambda F: not F.get("a1_isolated") and not F.get("a1_c2_blocked"), "warn",
            "The infected laptop stayed connected and its command-and-control wasn't blocked - the loader kept working."),
           (lambda F: not F.get("a1_reset"), "warn", "The phished passwords weren't reset. Someone will try them again."),
           (lambda F: bool(F.get("a1_isolated")), "good", "The infected laptop was cut off early - the attacker lost their first foothold.")],
    "a2": [(lambda F: bool(F.get("a2_vished")), "warn", "The caller got control of Greg Hollis's account. It will be used against Kestrel later.")],
    "a3": [(lambda F: bool(F.get("a3_exfil")), "warn", "Data left the laptop before it was contained. What was taken will come back.")],
    "a6": [(lambda F: not F.get("a6_fast") and not F.get("a6_mitigated"), "warn", "The VPN hole stayed open longer than it had to. The next SOC beat shows who noticed.")],
    "a7": [(lambda F: F.get("a7_foothold") and not F.get("a7_contained"), "warn", "The attacker still has a working VPN login."),
           (lambda F: F.get("a7_webshell") and not F.get("a7_rebuilt"), "warn", "The web shell on the VPN appliance is still there."),
           (lambda F: not F.get("a7_legacy_fixed"), "warn", "The VPN profile that accepts a password alone is still open.")],
    "b1": [(lambda F: not F.get("b1_rogue_disabled"), "warn", f"The attacker's account {W.ROGUE} still works."),
           (lambda F: not F.get("b1_c2_blocked"), "warn", "The scheduled tasks can still reach their command-and-control.")],
    "b2": [(lambda F: bool(_sweep_missed(F)), "warn", "Your sweep missed infected hosts. They won't be on the eviction list."),
           (lambda F: not _sweep_missed(F), "good", "The sweep found every infected host - including one the SIEM can't see.")],
    "b3": [(lambda F: not F.get("b3_ghollis_fixed"), "warn", "Greg Hollis's account still has the attacker's Authenticator registered."),
           (lambda F: not F.get("b3_deleg_removed"), "warn", "The backup account can still create users.")],
    "b7": [(lambda F: bool(F.get("b7_tipped")), "warn", "The piecemeal clean-up tipped the attacker off. They moved before the eviction."),
           (lambda F: not F.get("b7_krbtgt"), "warn", "krbtgt wasn't reset twice. Any forged Kerberos tickets still work.")],
    "b8": [(lambda F: bool(F.get("b8_left")), "warn", "Loose ends were left after the eviction. They'll matter in Act 4."),
           (lambda F: not F.get("b8_left"), "good", "The eviction held: nothing of BRACKISH TIDE is left on the network.")],
    "c2": [(lambda F: bool(F.get("c2_tipped")), "warn", f"{W.INSIDER_NAME} knows he's been found. Expect evidence to disappear.")],
    "c3": [(lambda F: bool(F.get("c3_leaked")), "warn", "Word of the case got out before the interview.")],
    "c5": [(lambda F: not F.get("c5_backups"), "warn", "The buyer's interest in Kestrel's backups wasn't passed on.")],
    "c6": [(lambda F: not F.get("c6_job_killed"), "warn", "The scheduled export still runs every night."),
           (lambda F: not F.get("c6_app_disabled"), "warn", f"{W.INSIDER_APP_ACCT} still works.")],
    "c8": [(lambda F: not F.get("c8_prep"), "warn", "Kestrel's backups weren't hardened. Act 4 will test them."),
           (lambda F: bool(F.get("c8_prep")), "good", "Kestrel's backups are being hardened. Act 4 will test them.")],
    "d1": [(lambda F: not F.get("d1_offline"), "warn", "No extra offline backup went to Dallas before the storm."),
           (lambda F: bool(F.get("d1_offline")), "good", "An extra offline backup is safe in Dallas."),
           (lambda F: not F.get("d1_contractor_ok"), "warn", "The storm contractor's account has admin rights and no MFA."),
           (lambda F: bool(F.get("d1_contractor_ok")), "good", "The storm contractor's account has MFA, limited rights and an end date.")],
    "d2": [(lambda F: F.get("d2_scope") == "limited", "good", "The attack was contained before it reached the domain controllers."),
           (lambda F: F.get("d2_scope") == "wide", "warn", "The attackers reached the domain controllers and copied every password hash."),
           (lambda F: bool(F.get("d2_powered_off")), "warn", "The servers were powered off - memory evidence is gone.")],
    "d3": [(lambda F: not F.get("d3_reported"), "warn", "Law enforcement wasn't told.")],
    "d5": [(lambda F: (F.get("d5_rpo_hours") or 0) > 24, "warn", "RouteMaster's data comes back days old - dispatch re-enters the gap by hand."),
           (lambda F: (F.get("d5_rpo_hours") or 99) <= 1, "good", "RouteMaster's data comes back within its 1-hour RPO.")],
    "d6": [(lambda F: not F.get("d6_clean"), "warn", "Restored systems went back on the network without every check.")],
    "d8": [(lambda F: not F.get("d8_blameless"), "warn", "The review looked for someone to blame. People will be slower to report mistakes.")],
}


def changes(beat, flags):
    return [{"kind": k, "text": t} for test, k, t in BRANCHES.get(beat, []) if test(flags)]
