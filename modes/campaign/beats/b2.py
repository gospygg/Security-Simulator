"""Act 2, beat 12 - Sweep (Python). The hunt found TideSync tasks on the hosts that send logs to the SIEM. Not every host does. Sweep the EDR's
autoruns export for every host and list the infected ones. Marked on the real export and a hidden one (so hard-coding fails).
BKP01 doesn't forward its logs - the hunt couldn't see it, the sweep can. Reads a7_foothold. Sets b2_sweep_ok, b2_found (hosts the script finds)."""
import csv
import io
import random

from .. import pyrun
from ..util import F_radio, g_eq
from .b1 import infected

META = {"id": "b2", "n": 12, "title": "Sweep", "desk": "script", "where": "SOC - automation", "clock": "Mon 12 Oct · 14:00 CDT",
        "from": "Nadia Brennan, Security Operations Manager", "role": "SOC analyst",
        "brief": "The hunt found TideSync's scheduled task on the hosts that send their logs to the SIEM. Not all of them do. EDR has exported every host's "
                 "autorun entries - scheduled tasks, Run keys, services - into one CSV. Nadia wants a script that lists every infected host, so the eviction "
                 "doesn't miss one.",
        "objectives": ["Read the task and the export", "Write a Python script that lists every infected host", "Run it until the output is right",
                       "Answer two questions about the sweep"]}

TASK = """EDR exported every host's autorun entries to **autoruns.csv**: one row per entry, with the columns `host`, `type`, `name`, `path`, `command` and `signer`.

Write a Python script that reads **autoruns.csv** and prints the hosts infected with TideSync.

**An entry is TideSync if**, ignoring upper and lower case:

- its `name`, `path` or `command` contains `tidesync`, **or**
- its `command` contains `tide.dll`

**Output**

- Each infected host's name exactly as it appears in the file, **once**, **sorted** (Python's `sorted()`), one per line
- Then a last line: `TOTAL: ` followed by the number of infected hosts - for example `TOTAL: 3`

Watch out: some commands contain commas inside quotes, so splitting each line on `,` won't work. Python's `csv` module handles that - `csv.DictReader` gives you each row as a dictionary keyed by column name.

Your script is run on this export, then on a hidden one in the same format."""

STARTER = '''import csv

infected = set()

with open("autoruns.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        # TODO: decide whether this entry is TideSync (see the task), and if so,
        #       add row["host"] to infected
        pass

# TODO: print the infected hosts, sorted, one per line - then the TOTAL line
'''

LEGIT = [("task", "\\MicrosoftEdgeUpdateTaskMachineCore", "\\", '"C:\\Program Files (x86)\\Microsoft\\EdgeUpdate\\MicrosoftEdgeUpdate.exe" /c', "Microsoft Corporation"),
         ("task", "\\Microsoft\\Windows\\Defrag\\ScheduledDefrag", "\\Microsoft\\Windows\\Defrag\\", "%windir%\\system32\\defrag.exe -c -h -o -$", "Microsoft Windows"),
         ("run", "OneDrive", "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run", '"C:\\Program Files\\Microsoft OneDrive\\OneDrive.exe" /background', "Microsoft Corporation"),
         ("run", "Teams", "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run", '"C:\\Users\\Public\\Teams\\ms-teams.exe" --system-initiated, --minimized', "Microsoft Corporation"),
         ("service", "WinDefend", "HKLM\\SYSTEM\\CurrentControlSet\\Services\\WinDefend", '"C:\\ProgramData\\Microsoft\\Windows Defender\\MsMpEng.exe"', "Microsoft Windows"),
         ("task", "\\Adobe Acrobat Update Task", "\\", '"C:\\Program Files (x86)\\Common Files\\Adobe\\ARM\\1.0\\AdobeARM.exe"', "Adobe Inc."),
         ("service", "KestrelRouteAgent", "HKLM\\SYSTEM\\CurrentControlSet\\Services\\KestrelRouteAgent", '"C:\\Program Files\\Kestrel\\RouteMaster\\agent.exe" -mode service, -q', "Kestrel Logistics")]
DECOYS = {"KST-HR-008": ("task", "\\Tide Calendar Sync", "\\", '"C:\\Program Files\\TideCal\\tidecal.exe" --sync, --quiet', "TideCal Software"),
          "KST-SAL-019": ("run", "TidalWave Notes", "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run", '"C:\\Program Files\\TidalWave\\notes.exe"', "TidalWave Ltd")}
TIDE_TASK = ("task", "\\Microsoft\\Windows\\TideSync\\Update", "\\Microsoft\\Windows\\TideSync\\", "rundll32.exe C:\\ProgramData\\TideSync\\tide.dll,Start", "")
TIDE_RUN = ("run", "TideSync", "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run", "rundll32.exe C:\\Users\\kpham\\AppData\\Roaming\\TideSync\\tide.dll,Start", "")
HOSTS = ["DC01", "FS01", "BKP01", "SQL01", "APP01", "KST-DSP-101", "KST-DSP-109", "KST-DSP-114", "KST-FIN-022", "KST-FIN-031", "KST-CSR-047", "KST-WH-012",
         "KST-FLT-031", "KST-HR-008", "KST-SAL-019", "KST-EXE-002", "KST-LEG-001", "KST-IT-005", "KST-BMT-003", "KST-SEC-001"]


def sweep_truth(F):
    return sorted(set(infected(F)) | {"BKP01"})


def _csv(rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["host", "type", "name", "path", "command", "signer"])
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def visible(F):
    rng = random.Random(1213)
    bad = set(sweep_truth(F))
    rows = []
    for h in HOSTS:
        for e in rng.sample(LEGIT, rng.randint(3, 5)):
            rows.append((h,) + e)
        if h in DECOYS:
            rows.append((h,) + DECOYS[h])
        if h in bad:
            rows.append((h,) + TIDE_TASK)
        if h == "KST-FIN-022":
            rows.append((h,) + TIDE_RUN)
    rng.shuffle(rows)
    return {"autoruns.csv": _csv(rows)}


def hidden():
    rows = [("SRV-PAY-01", "task", "\\Microsoft\\Windows\\TIDESYNC\\Maint", "\\Microsoft\\Windows\\TIDESYNC\\", 'RUNDLL32.EXE "C:\\ProgramData\\TS\\x.dll",Run', ""),
            ("WS-0042", "service", "SyncHelper", "HKLM\\SYSTEM\\CurrentControlSet\\Services\\SyncHelper", "rundll32.exe C:\\Windows\\Temp\\Tide.DLL,Start, now", ""),
            ("WS-0042", "run", "OneDrive", "HKCU\\...\\Run", '"C:\\Program Files\\Microsoft OneDrive\\OneDrive.exe" /background', "Microsoft Corporation"),
            ("WS-0007", "task", "\\Tide Calendar Sync", "\\", '"C:\\Program Files\\TideCal\\tidecal.exe" --sync, --quiet', "TideCal Software"),
            ("WS-0007", "run", "Notes", "HKCU\\...\\Run", '"C:\\Program Files\\TidalWave\\notes.exe", tide', "TidalWave Ltd"),
            ("WS-0100", "run", "Updater", "C:\\Users\\a\\AppData\\Roaming\\TideSync", '"C:\\Users\\a\\AppData\\Roaming\\TideSync\\upd.exe"', ""),
            ("SRV-PAY-01", "task", "\\Microsoft\\Windows\\TIDESYNC\\Maint2", "\\Microsoft\\Windows\\TIDESYNC\\", "rundll32.exe x.dll,Run", ""),
            ("WS-0099", "service", "WinDefend", "HKLM\\...\\WinDefend", '"C:\\ProgramData\\Microsoft\\Windows Defender\\MsMpEng.exe"', "Microsoft Windows")]
    return {"autoruns.csv": _csv(rows)}


HIDDEN = hidden()


def reference(files):
    out = set()
    for r in csv.DictReader(io.StringIO(files["autoruns.csv"])):
        blob = " ".join([r["name"], r["path"], r["command"]]).lower()
        if "tidesync" in blob or "tide.dll" in r["command"].lower():
            out.add(r["host"])
    return sorted(out) + [f"TOTAL: {len(out)}"]


Q1 = ["Finds every task in a folder containing 'TideSync' and deletes it, without asking first",
      "Lists the tasks in TideSync folders on screen, but doesn't change any of them",
      "Disables the TideSync tasks, so they stop running but can be re-enabled later",
      "Deletes every scheduled task on the machine, because the filter matches them all"]
Q2 = ["Not every host sends logs to the SIEM - a sweep checks each host itself",
      "The SIEM's search results were wrong, so they have to be thrown away",
      "Sweeping the hosts is always faster than searching the SIEM",
      "Kestrel's policy says every hunt must be done twice, two ways"]


def view(st, F, d):
    return {"task": TASK, "files": [{"name": k, "text": v} for k, v in visible(F).items()], "code": st.get("code") or STARTER, "starter": STARTER, "last": st.get("last"),
            "report": {"fields": [F_radio("q1", 'After the sweep, IT will run this on each infected host. What does it do?\n'
                                                'Get-ScheduledTask | Where-Object { $_.TaskPath -like "*TideSync*" } | Unregister-ScheduledTask -Confirm:$false', Q1),
                                  F_radio("q2", "The hunt already searched the SIEM. Why sweep every host's autoruns as well?", Q2)],
                       "values": st.get("answers") or {}, "submit": "Submit the script"}}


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
    found = [x for x in got if not x.startswith("TOTAL")]
    items = [("Correct output on the real export", 35 if ok1 else 0, 35, "Every infected host, once, sorted, then the total." if ok1
              else f"Expected: {', '.join(want)}. Got: {', '.join(got)[:200] or 'nothing'}."),
             ("Correct output on the hidden export", 35 if ok2 else 0, 35, "Upper case, a DLL name in a different case, and commas inside quotes - handled." if ok2
              else "The hidden export has TIDESYNC in capitals, Tide.DLL, decoys with 'tide' in the name, and commas inside quoted commands. Expected: " + ", ".join(want2)),
             g_eq("Reading the PowerShell", a.get("q1"), Q1[0], 15, "Get-ScheduledTask lists, Where-Object filters on the task's folder, Unregister-ScheduledTask "
                                                                     "deletes, and -Confirm:$false skips the prompt."),
             g_eq("Why sweep", a.get("q2"), Q2[0], 15, "BKP01 doesn't forward its logs - it was invisible to the hunt.")]
    return items, {"b2_sweep_ok": ok1, "b2_found": sorted(set(found) & set(sweep_truth(F)))}


def debrief_extra(st, F):
    return {"iocs": sweep_truth(F)}


def consequences(F):
    truth = sweep_truth(F)
    found = F.get("b2_found") or []
    missed = [h for h in truth if h not in found]
    out = ["The sweep found TideSync on " + ", ".join(truth) + ". BKP01 never sent its logs to the SIEM - without the sweep, nobody would have known."
           if not missed else "Your script's list is going to IT for the eviction - but it misses " + ", ".join(missed) + "."]
    return out


def story(F):
    return ["The sweep listed the infected hosts: " + ", ".join(F.get("b2_found") or []) + "."]


def mentor(st, F):
    last = st.get("last") or {}
    return ("The player is writing a Python script.\nTask:\n" + TASK + "\nTheir current code:\n" + (st.get("code") or "")[:3000]
            + f"\nLast run: ok={last.get('ok')}, missing={last.get('missing')}, extra={last.get('extra')}, stderr={str(last.get('stderr'))[:400]}"
            + "\nHelp them debug - explain what their code does and point at the problem, but don't write the finished script for them.")
