"""Act 4, beat 33 - Restore Points (Python). The backup catalogue, after the attack: pick, for each server, the newest restore point taken before
the attackers arrived that is still usable. What's in the catalogue depends on c8_prep (an immutable copy) and d1_offline (Tuesday's tape).
Marked on the real catalogue and a hidden one. Sets d5_ok, d5_rpo_hours (how much data RouteMaster's SQL server loses)."""
import csv
import io
from datetime import datetime

from .. import pyrun
from ..util import F_radio, g_eq

META = {"id": "d5", "n": 33, "title": "Restore Points", "desk": "script", "where": "Disaster recovery - automation", "clock": "Thu 5 Nov · 16:00 CST",
        "from": "Mike Tran, IT Operations", "role": "Analyst (recovery team)",
        "brief": "Mike has exported everything the backup system still knows about: every restore point, where it lives, and whether it's usable. Restoring "
                 "from a point taken after the attackers got in would restore them too. He needs a script that picks, for each server, the newest point that's "
                 "safe to use - and says plainly which servers have none.",
        "objectives": ["Read the task and the catalogue", "Write a Python script that picks each server's restore point", "Run it until the output is right",
                       "Answer two questions about the recovery"]}
CUTOFF = "2026-11-04T21:58:00"

TASK = f"""The backup catalogue is in **catalog.csv**, with the columns `server`, `time`, `location` and `status`.

`time` looks like `2026-11-03T05:00:00` (Houston time). `status` is `ok`, `failed` or `deleted`.

The attackers' first activity was at **{CUTOFF}**. Write a Python script that, for each server, finds the **newest** restore point that:

- was taken **before** {CUTOFF} (strictly before - a point taken at that exact second isn't safe), and
- has the status `ok`.

If two usable points for a server have the same time, take the one whose `location` comes first alphabetically.

**Output**

- One line per server that has a usable point, in alphabetical order of server: the server, the time and the location, separated by single spaces - for example `SQL01 2026-11-04T01:00:00 immutable`
- Then one line per server with **no** usable point, in alphabetical order: `MISSING: ` and the server - for example `MISSING: APP01`
- Then a last line: `TOTAL: ` and how many servers have a usable point

Every server in the file appears in the output exactly once. Comparing the time strings directly works, because they're all in the same format - or use `datetime.fromisoformat()`.

Your script is run on this catalogue, then on a hidden one in the same format."""

STARTER = '''import csv

CUTOFF = "2026-11-04T21:58:00"
best = {}        # server -> (time, location) of the best point so far
servers = set()

with open("catalog.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        servers.add(row["server"])
        # TODO: skip rows that aren't usable (see the task)
        # TODO: keep the newest usable point per server (ties: location alphabetically first)

# TODO: print the servers with a point, then the MISSING lines, then the TOTAL line
'''
SERVERS = ["APP01", "DC01", "DC02", "FS01", "SQL01"]


def _csv(rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["server", "time", "location", "status"])
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def visible(F):
    rows = []
    safe, tape = bool(F.get("c8_prep")), bool(F.get("d1_offline"))
    for s in SERVERS:
        for day in range(28, 32):
            m, d = (10, day) if day <= 31 else (11, day - 31)
            rows.append((s, f"2026-{m:02d}-{d:02d}T01:00:00", "disk", "deleted"))
        for d in (1, 2, 3, 4, 5):
            rows.append((s, f"2026-11-{d:02d}T01:00:00", "disk", "deleted" if d < 5 else "failed"))
        rows.append((s, "2026-10-23T02:00:00", "tape-vault", "ok" if s != "APP01" else "failed"))
        if tape:
            rows.append((s, "2026-11-03T05:00:00", "tape-dallas", "ok"))
        if safe:
            for d in (2, 3, 4):
                rows.append((s, f"2026-11-{d:02d}T01:00:00", "immutable", "ok"))
            rows.append((s, "2026-11-04T23:00:00", "immutable", "ok"))          # after the attackers arrived: not safe
    if safe:
        rows.append(("SQL01", "2026-11-04T21:00:00", "immutable", "ok"))         # SQL01 also has hourly log copies
        rows.append(("SQL01", "2026-11-04T22:00:00", "immutable", "ok"))
    rows.append(("KST-RTE-01", "2026-11-04T01:00:00", "disk", "deleted"))        # the route optimiser: only ever backed up to disk
    rows.sort()
    return {"catalog.csv": _csv(rows)}


def hidden():
    rows = [("SRV-A", "2026-11-04T21:58:00", "immutable", "ok"),       # exactly at the cutoff: not safe
            ("SRV-A", "2026-11-04T21:57:59", "tape", "failed"),
            ("SRV-A", "2026-11-04T20:00:00", "tape", "ok"),
            ("SRV-A", "2026-11-04T20:00:00", "immutable", "ok"),       # tie -> 'immutable' before 'tape'
            ("SRV-B", "2026-11-01T00:00:00", "disk", "deleted"),
            ("SRV-C", "2026-10-31T23:59:59", "vault", "ok"),
            ("SRV-C", "2026-11-05T09:00:00", "vault", "ok"),
            ("AAA-1", "2026-11-04T21:57:59", "disk", "ok")]
    return {"catalog.csv": _csv(rows)}


HIDDEN = hidden()


def reference(files):
    best, servers = {}, set()
    for r in csv.DictReader(io.StringIO(files["catalog.csv"])):
        servers.add(r["server"])
        if r["status"] != "ok" or r["time"] >= CUTOFF:
            continue
        cand = (r["time"], r["location"])
        cur = best.get(r["server"])
        if cur is None or cand[0] > cur[0] or (cand[0] == cur[0] and cand[1] < cur[1]):
            best[r["server"]] = cand
    out = [f"{s} {best[s][0]} {best[s][1]}" for s in sorted(best)]
    out += [f"MISSING: {s}" for s in sorted(servers - set(best))]
    return out + [f"TOTAL: {len(best)}"]


def rpo_hours(F):
    """How much RouteMaster's data (SQL01) loses: the gap between its restore point and the attack."""
    line = next(x for x in reference(visible(F)) if x.startswith("SQL01 "))
    t = datetime.fromisoformat(line.split()[1])
    return round((datetime.fromisoformat(CUTOFF) - t).total_seconds() / 3600, 1)


Q1 = ["No - the newest safe point is more than an hour before the attack, so the 1-hour RPO wasn't met",
      "Yes - the RPO only counts once systems are back online again, not before",
      "Yes - RPO measures how fast the systems come back, and that's still on track",
      "No - the RPO is measured from the moment the storm made landfall at 23:10"]
Q1_MET = ["Yes - the newest safe point is within an hour of the attack, so the 1-hour RPO was met",
          "No - the RPO only counts once systems are back online again, not before",
          "No - RPO measures how fast the systems come back, and that's behind schedule",
          "Yes - but only because the RPO is measured from the storm's landfall at 23:10"]
Q2 = ["Computes the file's SHA-256 so it can be compared with the hash recorded at backup",
      "Encrypts the restore file with SHA-256 so that nobody else can read it",
      "Checks the restore file for malware using Windows Defender's signatures",
      "Copies the restore file to a new folder and verifies the copy has finished"]


def _questions(F):
    q1 = Q1_MET if rpo_hours(F) <= 1 else Q1
    return [F_radio("q1", "RouteMaster's RPO is 1 hour. Looking at SQL01's restore point, was it met?", q1),
            F_radio("q2", "Before restoring, Mike runs this on each restore file. What does it do?\nGet-FileHash -Algorithm SHA256 .\\SQL01_restore.vbk", Q2)]


def view(st, F, d):
    return {"task": TASK, "files": [{"name": k, "text": v} for k, v in visible(F).items()], "code": st.get("code") or STARTER, "starter": STARTER, "last": st.get("last"),
            "report": {"fields": _questions(F), "values": st.get("answers") or {}, "submit": "Submit the script"}}


def _check(code, files):
    r = pyrun.run(code, files)
    want = reference(files)
    got = pyrun.lines(r["stdout"])
    return r, got, want, got == want


def act(st, op, body, F, d):
    if op == "save":
        st["code"] = str(body.get("code", ""))[:20000]
        return {"ok": True}
    if op == "run":
        st["code"] = str(body.get("code", ""))[:20000]
        r, got, want, ok = _check(st["code"], visible(F))
        missing = [x for x in want if x not in got]
        extra = [x for x in got if x not in want]
        st["last"] = {"stdout": r["stdout"], "stderr": r["stderr"], "timeout": r["timeout"], "ok": ok, "missing": len(missing), "extra": len(extra),
                      "order": not ok and not missing and not extra, "want_n": len(want), "got_n": len(got)}
        return {"last": st["last"]}
    if op == "answers":
        st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k in ("q1", "q2")}
        return {"ok": True}
    raise ValueError("Unknown action.")


def ready(st, F):
    if not st.get("code") or st.get("code") == STARTER:
        return "Write and run your script first."


def grade(st, F):
    code = st.get("code") or ""
    _r, got, want, ok1 = _check(code, visible(F))
    _r2, got2, want2, ok2 = _check(code, HIDDEN)
    a = st.get("answers") or {}
    q1 = _questions(F)[0]["options"][0]
    items = [("Correct output on the real catalogue", 35 if ok1 else 0, 35, "Every server once: its restore point, or MISSING, then the total." if ok1
              else f"Expected: {', '.join(want)}. Got: {', '.join(got)[:250] or 'nothing'}."),
             ("Correct output on the hidden catalogue", 35 if ok2 else 0, 35, "The cutoff second, a tie, failed and deleted points, a server with nothing - handled." if ok2
              else "The hidden catalogue has a point at exactly the cutoff, a tie on time, failed and deleted points, a server with none and one after the attack. Expected: "
                   + ", ".join(want2)),
             g_eq("The RPO", a.get("q1"), q1, 15, f"SQL01's safe point is {rpo_hours(F)} hours before the attack."),
             g_eq("Reading the PowerShell", a.get("q2"), Q2[0], 15, "A hash proves the restore file is the one that was backed up - not altered, not corrupted.")]
    return items, {"d5_ok": ok1 and ok2, "d5_rpo_hours": rpo_hours(F)}


def consequences(F):
    h = F.get("d5_rpo_hours", 0)
    days = h / 24
    return [f"RouteMaster's database comes back {h} hours behind" + (f" - about {days:.0f} days of loads to re-enter by hand." if h > 24 else ".")]


def story(F):
    return [f"Restore points chosen: RouteMaster's data restored to {F.get('d5_rpo_hours')} hours before the attack."]


def mentor(st, F):
    last = st.get("last") or {}
    return ("The player is writing a Python script.\nTask:\n" + TASK + "\nTheir current code:\n" + (st.get("code") or "")[:3000]
            + f"\nLast run: ok={last.get('ok')}, missing={last.get('missing')}, extra={last.get('extra')}, stderr={str(last.get('stderr'))[:400]}"
            + "\nHelp them debug - explain what their code does and point at the problem, but don't write the finished script for them.")
