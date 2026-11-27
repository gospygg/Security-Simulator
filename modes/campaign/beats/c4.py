"""Act 3, beat 23 - Off Hours (Python). DLP's removable-media log for all of Dispatch: total what each person copied to USB outside office
hours and list the big ones. The trap: the night shift works 'off hours' - the script finds candidates, a baseline decides. Marked on the
real log and a hidden one (edge times, weekends, the threshold exactly). Sets c4_ok."""
import csv
import io
import random
from datetime import datetime

from .. import pyrun, world as W
from ..util import F_radio, g_eq

META = {"id": "c4", "n": 23, "title": "Off Hours", "desk": "script", "where": "SOC - automation", "clock": "Tue 20 Oct · 14:00 CDT",
        "from": "Dana Okafor, CISO", "role": "Investigating analyst (case INS-2026-01)",
        "brief": "Priya wants to know whether Travis Keller is the only one. DLP has logged every copy to a USB stick in Dispatch for a month. Write a script "
                 "that totals what each person copied outside office hours, so the case group can see who stands out - and whether anyone else should be "
                 "looked at.",
        "objectives": ["Read the task and the log", "Write a Python script that totals off-hours USB copies per person", "Run it until the output is right",
                       "Answer two questions about what the numbers mean"]}

TASK = """DLP logged every file copied to a USB stick in Dispatch to **removable.csv**, with the columns `time`, `user`, `host`, `device`, `serial`, `file` and `bytes`.

`time` looks like `2026-10-17T22:05:41` (Houston time). `bytes` is a whole number.

Write a Python script that totals, **for each user**, the bytes they copied **outside office hours**, and prints the users whose total is **50 MB or more**.

**Outside office hours** means:

- any time on a **Saturday or Sunday**, or
- on a weekday, **before 07:00** or **at 19:00 or later** (so 19:00:00 counts, 07:00:00 doesn't)

**Output**

- One line per user at or over the limit: the user name, a space, and the total in MB with one decimal place - for example `jdoe 61.3`. A MB here is 1,000,000 bytes.
- Biggest total first. If two totals are equal, alphabetical order of user name.
- Then a last line: `TOTAL: ` followed by how many users were listed - for example `TOTAL: 2`

Python's `datetime.fromisoformat()` reads the time, and `.weekday()` gives 5 for Saturday and 6 for Sunday.

Your script is run on this log, then on a hidden one in the same format."""

STARTER = '''import csv
from datetime import datetime

totals = {}

with open("removable.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        t = datetime.fromisoformat(row["time"])
        # TODO: work out whether t is outside office hours (see the task)
        # TODO: if it is, add int(row["bytes"]) to totals[row["user"]]
        pass

# TODO: keep the users with 50 MB (50,000,000 bytes) or more, sort them, print them - then the TOTAL line
'''


def _csv(rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["time", "user", "host", "device", "serial", "file", "bytes"])
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def visible():
    rng = random.Random(2010)
    rows = []
    hosts = {"tkeller": "KST-DSP-101", "lortega": "KST-DSP-112", "jnguyen": "KST-DSP-104", "aharris": "KST-DSP-107", "rdelgado": "KST-DSP-114",
             "mtorres": "KST-DSP-109", "bfoster": "KST-DSP-121", "cmills": "KST-DSP-122"}
    it_stick = ("Kingston DataTraveler (IT-issued)", "KT-IT-00{}")
    for day in range(1, 20):
        d = datetime(2026, 10, day)
        for u in ("jnguyen", "aharris", "rdelgado", "mtorres", "bfoster", "cmills"):
            if rng.random() < 0.35:
                hh = rng.randint(7, 18)
                rows.append((d.replace(hour=hh, minute=rng.randint(0, 59), second=rng.randint(0, 59)).isoformat(), u, hosts[u], it_stick[0],
                             it_stick[1].format(rng.randint(1, 9)), rng.choice(["dock_photos.zip", "rate_sheet.xlsx", "BOL_scans.pdf"]), rng.randint(2_000_000, 30_000_000)))
        if d.weekday() < 5 and rng.random() < 0.5:     # the night lead's legitimate training videos for new drivers
            rows.append((d.replace(hour=rng.choice([19, 20, 22]), minute=rng.randint(0, 59)).isoformat(), "lortega", hosts["lortega"], it_stick[0], "KT-IT-004",
                         f"driver_training_{day}.mp4", rng.randint(9_000_000, 14_000_000)))
    rows.append(("2026-10-10T11:20:00", "mtorres", hosts["mtorres"], it_stick[0], "KT-IT-002", "weekend_cover_rota.xlsx", 4_100_000))
    rows.append(("2026-10-14T18:59:58", "aharris", hosts["aharris"], it_stick[0], "KT-IT-007", "dock_photos.zip", 61_000_000))
    for t, f, b in [("2026-10-02T23:41:10", "loads_backup.zip", 18_400_000), ("2026-10-09T22:58:03", "all_open_loads.csv", 21_700_000),
                    ("2026-10-17T22:10:44", "loads_2.csv", 18_900_000), ("2026-10-19T00:19:31", "loads_4.csv", 19_300_000)]:
        rows.append((t, W.INSIDER, hosts[W.INSIDER], "SanDisk Ultra USB 3.0", W.USB_SERIAL, f, b))
    rows.sort()
    return {"removable.csv": _csv(rows)}


def hidden():
    rows = [("2026-11-02T07:00:00", "ann", "WS-1", "Stick", "S1", "a.zip", 90_000_000),          # 07:00 on a weekday: office hours
            ("2026-11-02T06:59:59", "ann", "WS-1", "Stick", "S1", "b.zip", 20_000_000),
            ("2026-11-03T19:00:00", "ann", "WS-1", "Stick", "S1", "c.zip", 30_000_000),          # 19:00: off hours -> ann 50.0 exactly
            ("2026-11-07T12:00:00", "bob", "WS-2", "Stick", "S2", "d.zip", 25_000_000),          # Saturday
            ("2026-11-08T12:00:00", "bob", "WS-2", "Stick", "S2", "e.zip", 25_000_000),          # Sunday -> bob 50.0, ties with ann
            ("2026-11-04T13:00:00", "cat", "WS-3", "Stick", "S3", "f.zip", 400_000_000),         # daytime only: not listed
            ("2026-11-05T23:30:00", "dan", "WS-4", "Stick", "S4", "g.zip", 49_999_999),          # just under
            ("2026-11-06T02:15:00", "eve", "WS-5", "Stick", "S5", "h.zip", 123_456_789)]
    return {"removable.csv": _csv(rows)}


HIDDEN = hidden()


def reference(files):
    tot = {}
    for r in csv.DictReader(io.StringIO(files["removable.csv"])):
        t = datetime.fromisoformat(r["time"])
        if t.weekday() >= 5 or t.hour < 7 or t.hour >= 19:
            tot[r["user"]] = tot.get(r["user"], 0) + int(r["bytes"])
    big = sorted(((u, b) for u, b in tot.items() if b >= 50_000_000), key=lambda x: (-x[1], x[0]))
    return [f"{u} {b / 1_000_000:.1f}" for u, b in big] + [f"TOTAL: {len(big)}"]


Q1 = ["Counts the requests to the file-sharing site per address, busiest first, and shows the top ten",
      "Deletes every line mentioning the file-sharing site from proxy.log and saves the rest",
      "Counts how many lines proxy.log has in total, then prints the first ten of them",
      "Blocks the file-sharing site for the ten addresses that used it most often"]
Q2 = ["lortega works nights: her copies are off-hours for the office but normal for her shift",
      "lortega copied less than tkeller did, so anything under his total can be ignored",
      "Training videos are video files, and DLP can't see inside videos, so they don't count",
      "lortega is a manager, and managers are allowed to copy files whenever they like"]
QUESTIONS = [F_radio("q1", "Before the script, someone ran this on the proxy log. What does it do?\n"
                           "grep -i \"filedrop\" proxy.log | awk '{print $3}' | sort | uniq -c | sort -rn | head", Q1),
             F_radio("q2", "Your output lists lortega as well as tkeller. Why isn't she a suspect on this evidence alone?", Q2)]


def view(st, F, d):
    return {"task": TASK, "files": [{"name": k, "text": v} for k, v in visible().items()], "code": st.get("code") or STARTER, "starter": STARTER, "last": st.get("last"),
            "report": {"fields": QUESTIONS, "values": st.get("answers") or {}, "submit": "Submit the script"}}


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
        r, got, want, ok = _check(st["code"], visible())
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
    _r, got, want, ok1 = _check(code, visible())
    _r2, got2, want2, ok2 = _check(code, HIDDEN)
    a = st.get("answers") or {}
    items = [("Correct output on the real log", 35 if ok1 else 0, 35, "Each user over the limit, biggest first, then the total." if ok1
              else f"Expected: {', '.join(want)}. Got: {', '.join(got)[:200] or 'nothing'}."),
             ("Correct output on the hidden log", 35 if ok2 else 0, 35, "07:00 exactly, 19:00 exactly, weekends, a tie and the limit exactly - handled." if ok2
              else "The hidden log tests 06:59:59, 07:00:00 and 19:00:00, Saturday and Sunday, two users tied on exactly 50.0 MB, and one just under. Expected: "
                   + ", ".join(want2)),
             g_eq("Reading the pipeline", a.get("q1"), Q1[0], 15, "grep keeps matching lines, awk takes the third field, sort | uniq -c counts each, sort -rn puts "
                                                                  "the biggest first, head shows ten."),
             g_eq("A baseline, not a rule", a.get("q2"), Q2[0], 15, "'Off hours' only means something against each person's normal. That's what user behaviour "
                                                                     "analytics (UEBA) baselines are for.")]
    return items, {"c4_ok": ok1 and ok2}


def consequences(F):
    return ["Your numbers go to the case group: Travis Keller stands out; lortega's copies match her shift and her training job."]


def story(F):
    return ["A script totalled off-hours USB copies: Keller stood out, and the night shift's normal work didn't count against anyone."]


def mentor(st, F):
    last = st.get("last") or {}
    return ("The player is writing a Python script.\nTask:\n" + TASK + "\nTheir current code:\n" + (st.get("code") or "")[:3000]
            + f"\nLast run: ok={last.get('ok')}, missing={last.get('missing')}, extra={last.get('extra')}, stderr={str(last.get('stderr'))[:400]}"
            + "\nHelp them debug - explain what their code does and point at the problem, but don't write the finished script for them.")
