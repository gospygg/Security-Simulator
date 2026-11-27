"""Act 3, beat 27 - The Buyer (threat intelligence, form). Who was buying? The handle, the wallet and the ISAC's reporting tie the buyer to
BRACKISH TIDE - with how much confidence? And what does their interest in Kestrel's backups say about what comes next? Sets c8_prep (the
backup hardening that Act 4 will test), c8_shared."""
from .. import world as W
from ..util import F_head, F_select, F_checks, F_radio, F_area, g_eq, g_checks, g_keywords

META = {"id": "c8", "n": 27, "title": "The Buyer", "desk": "form", "where": "Threat intelligence", "clock": "Fri 23 Oct · 14:00 CDT",
        "from": "Nadia Brennan, Security Operations Manager", "role": "Threat intelligence analyst",
        "brief": f"Travis Keller sold to someone called '{W.BUYER}'. Nadia wants to know who that really is, how sure we can be, and what they were working "
                 "towards. The ISAC has been asking members about insider recruitment all month.",
        "objectives": ["Link the buyer to what Kestrel already knows", "Say how confident that link is - and why", "Work out what the buyer was preparing for",
                       "Decide what to harden before it happens", "Decide what to share, and how"]}
DOCS = [{"title": "From the interview and his phone (via Legal)", "kind": "text", "text":
         f"Keller was approached on 1 October by '{W.BUYER}' in a freight drivers' group on ChatApp: 'easy money for load lists'. Paid per drop in bitcoin "
         f"to {W.WALLET}. The buyer asked twice about Kestrel's backups and who administers them."},
        {"title": "ISAC bulletin GCML-2026-140 (TLP:AMBER)", "kind": "text", "text":
         f"Two other members report employees approached by '{W.BUYER}' since September, both in dispatch or IT roles. In one case, ransomware followed "
         "five weeks later; the attackers deleted the backups first.\n\nAssessed with MODERATE confidence to be linked to BRACKISH TIDE."},
        {"title": "Blockchain analysis (Ironbark)", "kind": "table", "cols": ["Finding", "Detail"], "rows": [
            [f"Payments to {W.WALLET}", "Came from a wallet that was funded through the same exchange account that paid for..."],
            ["... domain registration", f"{W.C2B_DOMAIN} - BRACKISH TIDE's second C2 domain from Act 2 (registered 28 Sep)"],
            ["Caveat", "Exchange accounts are often shared or resold; this is one link, not proof"]]},
        {"title": "Kestrel's backups today", "kind": "table", "cols": ["Item", "Status"], "rows": [
            ["BKP01 (VaultKeeper 11.2)", "Patched 15 Oct (Act 2). Backups to a disk array on the same network"],
            ["Backup admin accounts", "Domain accounts in 'Backup Admins' - the same ones admins use every day"],
            ["Offline / immutable copy", "None"], ["Last restore test", "February 2026 - partial"]]}]
CONF = ["Moderate - several independent links point the same way, but none is proof",
        "High - the wallet trail alone proves beyond doubt that the buyer is BRACKISH TIDE",
        "Low - a chat handle can't be linked to anyone, so the link should be dropped",
        "Certain - the ISAC has said so, and bulletins are always treated as confirmed fact"]
KIND = ["A recruited insider - approached and paid by an outside group", "An accidental insider - he leaked data by mistake",
        "A negligent insider - he ignored policy but meant no harm", "An outside attacker using his stolen account"]
NEXT = ["Ransomware - find and destroy the backups first, then encrypt everything",
        "More data theft - sell every customer's manifests to more channels",
        "Fraud - redirect Kestrel's customer payments to accounts they control",
        "Nothing more - with Keller gone, they've lost their way in for good"]
PREP = [("offline", "An offline or immutable backup copy that admin accounts can't delete"), ("admins", "Separate backup admin accounts with MFA, not everyday logins"),
        ("restore", "A full restore test, timed, this month"), ("watch", "Alert on backup jobs being deleted or changed"),
        ("rename", "Rename BKP01 so attackers can't find it"), ("pay", "Buy bitcoin now in case a ransom has to be paid")]
SHARE = ["With the ISAC at TLP:AMBER: handle, wallet, approach - not the employee's name",
         "Publicly, naming Travis Keller, as a warning to other freight companies",
         "With nobody - it's an internal HR matter and shouldn't leave Kestrel",
         "With the ISAC at TLP:CLEAR, including his full name and home town"]
FIELDS = [F_head("1. Who and how sure"), F_select("kind", "What kind of insider was Keller?", KIND), F_radio("conf", "How confident is the link to BRACKISH TIDE?", CONF),
          F_checks("links", "What links the buyer to BRACKISH TIDE? (Select all that apply)", [
              ("isac", "The ISAC's reporting on the same handle"), ("wallet", f"The wallet's exchange account paid for {W.C2B_DOMAIN}"),
              ("backup", "The same interest in backups seen before a ransomware attack"), ("tz", "Keller's night-shift pattern matches the buyer's hours"), ("lang", "The buyer wrote in English with American spelling")]),
          F_head("2. What next"), F_radio("next", "What were they most likely preparing for?", NEXT),
          F_checks("prep", "What should Kestrel harden first? (Select all that apply)", PREP),
          F_head("3. Sharing"), F_radio("share", "What do we share, and how?", SHARE),
          F_area("summary", "Intelligence summary for Dana", "Who, how sure, what next, what we're doing.", 4)]
KEYS = {f["id"] for f in FIELDS if f.get("id")}


def view(st, F, d):
    return {"docs": DOCS, "report": {"fields": FIELDS, "values": st.get("answers") or {}, "submit": "Submit the assessment"}}


def act(st, op, body, F, d):
    if op == "answers":
        st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k in KEYS}
        return {"ok": True}
    raise ValueError("Unknown action.")


def grade(st, F):
    a = st.get("answers") or {}
    prep = set(a.get("prep") or [])
    items = [g_eq("Kind of insider", a.get("kind"), KIND[0], 10, ""),
             g_eq("Confidence", a.get("conf"), CONF[0], 15, "Several independent indicators make a moderate assessment. One shared exchange account isn't proof, and bulletins are assessments, not facts."),
             g_checks("The links", a.get("links"), ["isac", "wallet", "backup"], ["isac", "wallet", "backup", "tz", "lang"], 15, ""),
             g_eq("What next", a.get("next"), NEXT[0], 15, "Asking about backups and their admins is ransomware preparation."),
             g_checks("Hardening", a.get("prep"), ["offline", "admins", "restore", "watch"], [p[0] for p in PREP], 20,
                      "Make the backups survive an attacker with admin rights, and prove you can restore. Renaming hides nothing; buying bitcoin plans to lose."),
             g_eq("Sharing", a.get("share"), SHARE[0], 12, "Share what helps others defend; keep the person's identity out of it."),
             g_keywords("Summary", a.get("summary"), [[W.BUYER, "buyer"], ["moderate"], ["ransomware"], ["backup"]], 13, "")]
    return items, {"c8_prep": {"offline", "admins"} <= prep, "c8_shared": a.get("share") == SHARE[0]}


def consequences(F):
    if F.get("c8_prep"):
        return ["Mike Tran's team starts building an immutable backup copy and separate backup admin accounts next week. Hurricane season isn't over yet."]
    return ["The backups stay as they are: on the same network, run by everyday admin accounts."]


def story(F):
    return [f"The buyer '{W.BUYER}' was linked to BRACKISH TIDE with moderate confidence - and their interest in Kestrel's backups was taken seriously."
            if F.get("c8_prep") else f"The buyer '{W.BUYER}' was linked to BRACKISH TIDE, but the backups weren't hardened."]
