"""Act 4, beat 31 - The Note (ransomware decisions, tabs desk). The ransom note, the leak-site post and the firewall's egress log: check what the
attackers claim against what the evidence shows, and lay out the decisions the executives face - with who makes them. Reads d2_scope,
d2_backups_safe. Sets d3_reported (law enforcement told), d3_verified (the theft claim was checked against evidence)."""
import random

from .. import world as W
from ..util import F_select, F_radio, F_checks, F_area, g_eq, g_checks, g_keywords
from . import tabs as T

META = {"id": "d3", "n": 31, "title": "The Note", "desk": "tabs", "where": "Incident response - extortion", "clock": "Thu 5 Nov · 09:00 CST",
        "from": "Dana Okafor, CISO", "role": "Incident response lead",
        "brief": "The spread has stopped. Now the demand: a ransom note on every encrypted server, and a post on TideLock's leak site with Kestrel's name on "
                 "it and a countdown. The CEO wants to know by noon whether to pay. That isn't your decision - but the facts it rests on are your job.",
        "objectives": ["Read the note and the leak-site post", "Check what they say they took against what the logs show", "Lay out who decides what",
                       "Decide who has to be told", "Brief the executives"]}


def stolen_gb(F):
    return 38.4 if F.get("d2_scope") == "wide" else 4.1


def egress(F):
    rng = random.Random(1106)
    rows = []
    big = stolen_gb(F)
    host = "FS01"
    n = 14
    for k in range(n):
        t = f"2026-11-05 0{5 if k < 7 else 6}:{(k * 6) % 60:02d}:{rng.randint(10, 59)}"
        rows.append([t, host, "203.0.113.214:443", "rclone/1.68", f"{big / n:.2f} GB", "allowed"])
    for _ in range(40):
        rows.append([f"2026-11-05 0{rng.randint(3, 6)}:{rng.randint(0, 59):02d}:{rng.randint(10, 59)}", rng.choice(["KST-DSP-104", "APP01", "KST-FIN-031", "SQL01"]),
                     f"198.51.100.{rng.randint(150, 199)}:443", rng.choice(["Microsoft Office", "Windows Update", "Edge"]), f"{rng.randint(1, 90)} MB", "allowed"])
    rows.sort()
    return [{"cells": r, "pin": "Firewall egress " + " | ".join(r)} for r in rows]


def docs(F):
    return [{"title": f"{W.NOTE} (on every encrypted server)", "kind": "text", "text":
             f"Your network has been encrypted by {W.FAMILY}. We also downloaded 220 GB of your files: customer manifests, finance, HR.\n\n"
             f"Pay 85 BTC within 72 hours for the decryptor and our promise to delete your data. If you don't, everything goes on {W.LEAKSITE}.\n\n"
             "Do not contact the police. Do not hire 'experts'. They will only make this more expensive."},
            {"title": f"{W.LEAKSITE} - new post", "kind": "text", "text":
             "KESTREL LOGISTICS (Houston, TX) - 220 GB - 71:42:10 left.\nSample: three screenshots - a load list, an AP spreadsheet, an HR letter."},
            {"title": "From the ISAC and Ironbark", "kind": "table", "cols": ["Source", "What it says"], "rows": [
                ["ISAC GCML-2026-152", "TideLock's decryptor is slow and has corrupted large SQL files at two victims. Data has reappeared after payment once."],
                ["Ironbark", "No free decryptor exists. Leak-site claims are often inflated - check them against the egress logs."],
                ["Coastline Mutual (insurer)", "Notify us before any contact with the attackers. Use our approved negotiator. A sanctions check is required before any payment."],
                ["US Treasury (OFAC) advisory", "Paying a sanctioned person or group can be illegal, whatever the circumstances."],
                ["FBI / CISA", "Report ransomware to the FBI (local field office or IC3) and CISA. Reporting doesn't oblige you to anything."]]},
            {"title": "Where recovery stands", "kind": "text", "text":
             ("The immutable backup copy is intact - Kestrel can restore without the attackers' help." if F.get("d2_backups_safe")
              else "The disk backups are gone. " + ("An offline tape from Tuesday is in the Dallas vault." if F.get("d1_offline")
                                                    else "The newest copy anyone can find is a tape from 23 October."))}]


CLAIM = ["About {gb} GB left FS01 with rclone - far less than the 220 GB claimed", "220 GB, as the note says - the leak site's screenshots prove it",
         "Nothing - the firewall shows no unusual uploads at all", "About {gb} GB, but spread across every server, not just FS01"]
DECIDE = ["The executives and board, advised by Legal, the insurer and police",
          "The SOC analyst who found the ransom note, since they know the most about the attack",
          "Ironbark, because Kestrel's insurer pays for their incident response retainer",
          "The attackers' deadline decides it - whatever can be done within 72 hours"]
CHECKS = [("ofac", "A sanctions (OFAC) check on the group, before any payment"), ("insurer", "Tell the insurer before any contact with the attackers"),
          ("le", "Report to the FBI and CISA"), ("restore", "Find out whether Kestrel can recover without paying"),
          ("verify", "Check the theft claim against the egress logs"), ("reply", "Reply to the note now to buy time"), ("hide", "Keep the attack from the insurer until it's over")]
FACTS = ["No - the decryptor can corrupt data, and stolen data can still be leaked",
         "Yes - once the ransom is paid, the attackers always keep their promises",
         "Yes - the insurer guarantees the decryptor works if it approves payment",
         "No - but only because the FBI will recover the money once it's paid"]
REPORT_F = [F_radio("claim", "What does the evidence say they took?", []), F_radio("decide", "Who decides whether to pay?", DECIDE),
            F_checks("checks", "Which of these must happen? (Select all that apply)", CHECKS),
            F_radio("guarantee", "Does paying get Kestrel its data back safely?", FACTS),
            F_select("extortion", "Encrypting the data and threatening to publish it is called:", ["Double extortion", "Triple extortion", "Wiper attack", "Data poisoning"]),
            F_area("brief", "Your brief for the executives", "What happened, what was taken, what recovery looks like, and what they must decide.", 5)]
KEYS = {f["id"] for f in REPORT_F}


def _report(F):
    gb = stolen_gb(F)
    r = [dict(f) for f in REPORT_F]
    r[0]["options"] = [c.format(gb=gb) for c in CLAIM]
    return r


def view(st, F, d):
    return {"tabs": [T.docs("note", "📄 The note", docs(F)),
                     T.records("fw", "🔥 Egress log", "Firewall: outbound connections over 1 MB, Thu 5 Nov 03:00-07:00 UTC", ["Time (UTC)", "Host", "Destination", "Agent", "Sent", "Action"],
                               egress(F))],
            "report": T.report(st, _report(F), "Send the brief") | {"title": "Executive brief - extortion"}}


def act(st, op, body, F, d):
    if op == "answers":
        return T.answers(st, body, KEYS)
    raise ValueError("Unknown action.")


def grade(st, F):
    a = st.get("answers") or {}
    R = _report(F)
    items = [g_eq("What was taken", a.get("claim"), R[0]["options"][0], 16, f"rclone from FS01: about {stolen_gb(F)} GB. Leak-site numbers are a pressure tactic."),
             g_eq("Who decides", a.get("decide"), DECIDE[0], 14, ""),
             g_checks("What must happen", a.get("checks"), ["ofac", "insurer", "le", "restore", "verify"], [c[0] for c in CHECKS], 22,
                      "Sanctions, insurer, law enforcement, recovery options, the facts of the theft. Never contact them yourself, never hide it from the insurer."),
             g_eq("Paying guarantees nothing", a.get("guarantee"), FACTS[0], 12, ""),
             g_eq("The term", a.get("extortion"), "Double extortion", 6, "Triple adds a third pressure, such as attacking customers or a DDoS."),
             g_keywords("The brief", a.get("brief"), [[W.FAMILY, "ransomware"], [str(stolen_gb(F)), "gb"], ["backup", "restore", "recover"], ["decide", "decision", "board"]], 30, "")]
    ch = set(a.get("checks") or [])
    return items, {"d3_reported": "le" in ch, "d3_verified": a.get("claim") == R[0]["options"][0]}


def consequences(F):
    out = ["At noon the CEO decides, with Legal and Coastline Mutual on the call: Kestrel will " +
           ("not pay - it will restore from the immutable copy." if F.get("d2_backups_safe") else
            "not pay, and rebuild from what it has - a slower, costlier road." if F.get("d1_offline") else
            "open talks through the insurer's negotiator while IT tries to rebuild from a two-week-old tape.")]
    if F.get("d3_reported"):
        out.append("The FBI's Houston field office opens a case and asks for the indicators. CISA shares them, anonymised, with the sector.")
    return out


def story(F):
    return ["The ransom demand was weighed against the evidence: " + f"about {stolen_gb(F)} GB stolen, not the 220 GB claimed."]
