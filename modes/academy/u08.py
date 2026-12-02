"""Unit 8 - Files: reading logs, writing reports, finding files in folders."""
from .course import Ex, Lesson, Unit, q, extend
from . import data as D


def _authlog(r, n=None):
    ips = [D.public_ip(r) for _ in range(3)] + [D.private_ip(r)]
    users = ["root", "admin"] + D.users(r, 2)
    return "\n".join(D.auth_line(r, ok=r.random() > 0.55, who=r.choice(users), src=r.choice(ips)) for _ in range(n or r.randrange(6, 14))) + "\n"


# ------------------------------------------------------------------ 8.1 reading a file
L1 = Lesson("8.1", "Reading a file", """
Until now your data was already in a variable. Real data lives in **files**. In these exercises your script runs in a folder that holds the
exercise's files (listed under 📁 above the editor), so you open them by name.

```python
with open("auth.log", encoding="utf-8") as f:
    text = f.read()
print(len(text.splitlines()), "lines")
```

- `open(name)` opens the file; `encoding="utf-8"` says how its text is stored (always give it - Windows otherwise guesses).
- `with ... as f:` gives you the open file as `f` and **closes it automatically** when the block ends, even if something goes wrong.
- `f.read()` gives the whole file as one string. After that it's the string skills you already have.

`f.readlines()` gives a list of lines (each still ending in `\\n`); `f.read().splitlines()` gives the lines without the `\\n`.
""", [
    Ex("8.1a", "write", "How many lines?", "Open `auth.log` and print how many lines it has.",
       make=lambda r: {"log": _authlog(r)}, files=lambda v: {"auth.log": v["log"]},
       solution='with open("auth.log", encoding="utf-8") as f:\n    text = f.read()\nprint(len(text.splitlines()))',
       hints=['with open("auth.log", encoding="utf-8") as f: then text = f.read()', "len(text.splitlines()) counts the lines."]),
    Ex("8.1b", "write", "First line", "Print the first line of `config.txt` (without its newline).",
       make=lambda r: {"c": f"hostname={D.host(r)}\nlog_level={r.choice(['info', 'debug', 'warn'])}\nmax_failures={r.randrange(3, 10)}\n"},
       files=lambda v: {"config.txt": v["c"]}, solution='with open("config.txt", encoding="utf-8") as f:\n    lines = f.read().splitlines()\nprint(lines[0])',
       hints=["Read the file, then splitlines().", "lines[0] is the first line."]),
    Ex("8.1c", "write", "Count Failed", "Print how many times the word `Failed` appears in `auth.log`.",
       make=lambda r: {"log": _authlog(r)}, files=lambda v: {"auth.log": v["log"]},
       solution='with open("auth.log", encoding="utf-8") as f:\n    text = f.read()\nprint(text.count("Failed"))', hints=["Read it all into a string.", 'text.count("Failed")']),
    Ex("8.1d", "mcq", "Why with?", "Why do scripts open files with `with open(...) as f:` instead of just `f = open(...)`?",
       options=["It closes the file for you, even if an error happens", "It reads faster", "It's the only way to set encoding", "It stops other programs reading the file"],
       answer=0, why="The with block closes the file automatically when it ends - including when an exception is raised inside it. Unclosed files leak handles and can lose written data."),
], key=['with open("name", encoding="utf-8") as f:', "f.read() = whole file as a string; .splitlines() = list of lines", "with closes the file for you"])

# ------------------------------------------------------------------ 8.2 line by line
L2 = Lesson("8.2", "Reading line by line", """
For big files (log files can be gigabytes), don't read everything at once. Loop over the file itself: you get **one line at a time**:

```python
with open("auth.log", encoding="utf-8") as f:
    for line in f:
        line = line.strip()          # remove the \\n at the end (and stray spaces)
        if not line:
            continue
        if "Failed" in line:
            print(line.split()[8])
```

Each `line` ends with a newline character, so `strip()` it first - otherwise printing adds blank lines and comparisons fail
(`"root\\n" != "root"`).

This loop uses almost no memory no matter how big the file is: Python only holds one line at a time.
""", [
    Ex("8.2a", "write", "Failed lines only", "Loop over `auth.log` line by line and print every line that contains `Failed` (stripped).",
       make=lambda r: {"log": _authlog(r)}, files=lambda v: {"auth.log": v["log"]},
       solution='with open("auth.log", encoding="utf-8") as f:\n    for line in f:\n        line = line.strip()\n        if "Failed" in line:\n            print(line)',
       hints=["for line in f: inside the with.", "Strip each line before checking and printing it."]),
    Ex("8.2b", "write", "Users who logged in", "Print the user (field index 6) from every **Accepted** line in `auth.log`, one per line.",
       make=lambda r: {"log": _authlog(r)}, files=lambda v: {"auth.log": v["log"]},
       solution='with open("auth.log", encoding="utf-8") as f:\n    for line in f:\n        parts = line.split()\n        if parts and parts[3] == "Accepted":\n            print(parts[6])',
       hints=["Split each line into parts.", 'if parts[3] == "Accepted": print(parts[6])']),
    Ex("8.2c", "fix", "Fix the blank lines", "This prints a blank line after every user. Fix it.",
       make=lambda r: {"u": "\n".join(D.users(r, r.randrange(3, 6))) + "\n"}, files=lambda v: {"users.txt": v["u"]},
       solution='with open("users.txt", encoding="utf-8") as f:\n    for line in f:\n        print(line.strip())',
       bug='with open("users.txt", encoding="utf-8") as f:\n    for line in f:\n        print(line)\n',
       hints=["Each line already ends with a newline, and print() adds another.", "print(line.strip())"]),
    Ex("8.2d", "write", "Skip comments", "`rules.txt` has firewall rules, blank lines and comments (`#`). Print how many real rules there are.",
       make=lambda r: {"t": "\n".join(r.choice(["", "# edge rules", f"allow tcp {D.port(r)}", f"deny tcp {D.port(r)}", "  ", "#todo"]) for _ in range(r.randrange(6, 12))) + "\n"},
       files=lambda v: {"rules.txt": v["t"]},
       solution='n = 0\nwith open("rules.txt", encoding="utf-8") as f:\n    for line in f:\n        line = line.strip()\n        if not line or line.startswith("#"):\n            continue\n        n += 1\nprint(n)',
       hints=["Strip first - a line of spaces becomes empty.", 'Skip if not line or line.startswith("#"), otherwise count it.']),
], key=["for line in f: one line at a time (low memory)", "line.strip() removes the trailing \\n", "Skip blanks/comments with continue"])

# ------------------------------------------------------------------ 8.3 writing files
L3 = Lesson("8.3", "Writing files", """
Open with a **mode**: `"w"` writes a new file (**replacing** it if it exists), `"a"` appends to the end. `f.write()` writes text - it
does **not** add a newline, so add `\\n` yourself:

```python
blocked = ["203.0.113.9", "198.51.100.4"]
with open("blocklist.txt", "w", encoding="utf-8") as f:
    for ip in blocked:
        f.write(ip + "\\n")
```

`print()` can write to a file too, newline included:

```python
with open("report.txt", "w", encoding="utf-8") as f:
    print("Daily report", file=f)
    print("Failures:", 42, file=f)
```

Be careful with `"w"`: it wipes the file the moment it opens. Use `"a"` for logs you keep adding to.

In these exercises the game reads back the files your script writes, and shows them under **Files your code wrote**.
""", [
    Ex("8.3a", "write", "Write a blocklist", "Write every IP in `ips` to a file called `blocklist.txt`, one per line.",
       make=lambda r: {"i": [D.public_ip(r) for _ in range(r.randrange(2, 6))]}, given=lambda v: f"ips = {q(v['i'])}",
       solution='with open("blocklist.txt", "w", encoding="utf-8") as f:\n    for ip in ips:\n        f.write(ip + "\\n")',
       probe='print(open("blocklist.txt", encoding="utf-8").read(), end="")', hints=['Open with "w".', 'f.write(ip + "\\n") for each IP.']),
    Ex("8.3b", "write", "Report with print(file=)", "Write a file `summary.txt` with two lines: `Host: <host>` and `Alerts: <n>`. Use `print(..., file=f)`.",
       make=lambda r: {"h": D.host(r), "n": r.randrange(1, 60)}, given=lambda v: f"host = {q(v['h'])}\nn = {v['n']}",
       solution='with open("summary.txt", "w", encoding="utf-8") as f:\n    print(f"Host: {host}", file=f)\n    print(f"Alerts: {n}", file=f)',
       probe='print(open("summary.txt", encoding="utf-8").read(), end="")', hints=["print(..., file=f) writes a line into the file.", 'Two print calls inside the with block.']),
    Ex("8.3c", "write", "Append to a log", "`audit.log` already exists. **Append** the line `<user> reset password` to it (don't wipe what's there).",
       make=lambda r: {"u": D.user(r), "old": "\n".join(f"{D.user(r)} logged in" for _ in range(2)) + "\n"}, given=lambda v: f"user = {q(v['u'])}",
       files=lambda v: {"audit.log": v["old"]}, solution='with open("audit.log", "a", encoding="utf-8") as f:\n    f.write(f"{user} reset password\\n")',
       probe='print(open("audit.log", encoding="utf-8").read(), end="")', hints=['Mode "a" appends.', 'f.write(f"{user} reset password\\n")']),
    Ex("8.3d", "mcq", "w or a?", 'A script runs every hour and should **add** one line to `history.log` each time. It uses `open("history.log", "w")`. What happens?',
       options=["The file only ever holds the latest line", "Lines pile up as intended", "Python raises an error the second time", "The file is created read-only"],
       answer=0, why='"w" replaces the file every time it opens, so each run wipes the previous lines. "a" appends.'),
], key=['open(name, "w") replaces; "a" appends', 'f.write(text + "\\n") - write adds no newline', "print(..., file=f) writes a line"])

# ------------------------------------------------------------------ 8.4 paths and folders
L4 = Lesson("8.4", "Paths and folders with pathlib", """
`pathlib` (part of Python's standard library - more on `import` in Unit 10) handles file paths on any operating system:

```python
from pathlib import Path

logs = Path("logs")
for p in sorted(logs.glob("*.log")):     # every .log file in the logs folder
    print(p.name, p.stat().st_size, "bytes")
```

| Code | Gives |
|---|---|
| `Path("logs") / "auth.log"` | the path `logs/auth.log` (the `/` joins paths) |
| `p.name` / `p.stem` / `p.suffix` | `auth.log` / `auth` / `.log` |
| `p.exists()`, `p.is_file()`, `p.is_dir()` | True/False |
| `p.read_text(encoding="utf-8")` | the whole file, in one call |
| `folder.glob("*.txt")` | files in the folder matching a pattern |
| `folder.rglob("*.exe")` | the same, searching every sub-folder too |

`glob` doesn't promise any order, so wrap it in `sorted()` when the order matters (it does here: the game compares output).
""", [
    Ex("8.4a", "write", "List the logs", "The folder `logs` has several files. Print the **names** of the `.log` files in it, sorted, one per line.",
       make=lambda r: {"n": r.sample(["auth.log", "web.log", "dns.log", "vpn.log", "notes.txt", "readme.md", "fw.log"], 5)},
       files=lambda v: {f"logs/{n}": "x\n" for n in v["n"]},
       solution='from pathlib import Path\n\nfor p in sorted(Path("logs").glob("*.log")):\n    print(p.name)',
       hints=['Path("logs").glob("*.log") finds them.', "Wrap it in sorted() and print p.name."]),
    Ex("8.4b", "write", "Does it exist?", "Print `found` if the file `evidence/<name>` exists, otherwise `missing`.",
       make=lambda r: {"name": r.choice(["memory.dmp", "disk.img", "triage.zip"]), "have": r.sample(["memory.dmp", "disk.img", "triage.zip"], 2)},
       given=lambda v: f"name = {q(v['name'])}", files=lambda v: {f"evidence/{n}": "data\n" for n in v["have"]},
       solution='from pathlib import Path\n\nif (Path("evidence") / name).exists():\n    print("found")\nelse:\n    print("missing")',
       hints=['Path("evidence") / name builds the path.', ".exists() is True or False."],
       cases=[{"name": "disk.img", "have": ["disk.img"]}, {"name": "disk.img", "have": ["memory.dmp"]}]),
    Ex("8.4c", "write", "Biggest file", "Print the name of the biggest file (by size in bytes) in the `uploads` folder.",
       make=lambda r: {"f": dict(zip(r.sample(["a.pdf", "b.exe", "c.zip", "d.docx", "e.js"], 4), ["A" * n for n in r.sample(range(10, 5000), 4)]))},
       files=lambda v: {f"uploads/{n}": t for n, t in v["f"].items()},
       solution='from pathlib import Path\n\nbiggest = max(Path("uploads").glob("*"), key=lambda p: p.stat().st_size)\nprint(biggest.name)',
       hints=["p.stat().st_size is the size in bytes.", "max(..., key=lambda p: p.stat().st_size) picks the biggest."]),
    Ex("8.4d", "write", "Find executables anywhere", "The folder `share` has sub-folders. Print the path of every `.exe` file anywhere under it, sorted, using forward slashes (`p.as_posix()`).",
       make=lambda r: {"f": r.sample(["share/docs/a.pdf", "share/tools/update.exe", "share/hr/payroll.xlsx", "share/tmp/x/run.exe", "share/setup.exe", "share/hr/cv.docx"], 4)},
       files=lambda v: {n: "x\n" for n in v["f"]}, solution='from pathlib import Path\n\nfor p in sorted(Path("share").rglob("*.exe")):\n    print(p.as_posix())',
       hints=["rglob searches every sub-folder.", "print(p.as_posix()) shows the path with / on any OS."]),
], key=["from pathlib import Path", "folder / \"name\" joins paths; p.name, p.suffix, p.exists()", "glob(\"*.log\") / rglob(\"*.exe\") - wrap in sorted()", "p.stat().st_size = size in bytes"])

# ================================================================== more practice (content version 3)
SHOW = lambda n: f'print(open("{n}", encoding="utf-8").read(), end="")'


def _cfg(r):
    return (f"# agent config\nhostname={D.host(r)}\n\nlog_level={r.choice(['info', 'debug', 'warn'])}\n# lockout\n"
            f"max_failures={r.randrange(3, 10)}\nretention_days={r.choice([30, 90, 365])}\n")


def _logs(r):
    """A logs folder: a few .log files (one may have no failures) and a file that isn't a log."""
    names = r.sample(["auth.log", "vpn.log", "web.log", "dns.log", "fw.log"], r.randrange(2, 4))
    f = {f"logs/{n}": _authlog(r, r.randrange(2, 7)) for n in names}
    f["logs/readme.txt"] = "Failed lines in here don't count\n"
    return {"f": f}


extend(L1, [
    Ex("8.1e", "write", "Count a word", "Print how many times the word `Failed` appears in `auth.log`.",
       make=lambda r: {"log": _authlog(r)}, files=lambda v: {"auth.log": v["log"]},
       solution='with open("auth.log", encoding="utf-8") as f:\n    text = f.read()\nprint(text.count("Failed"))',
       hints=["Read the whole file into a string.", 'text.count("Failed")'], v=3),
    Ex("8.1f", "write", "Last line", "Print the last line of `auth.log`.",
       make=lambda r: {"log": _authlog(r)}, files=lambda v: {"auth.log": v["log"]},
       solution='with open("auth.log", encoding="utf-8") as f:\n    lines = f.read().splitlines()\nprint(lines[-1])',
       hints=["splitlines() gives a list.", "lines[-1] is the last one."], v=3),
    Ex("8.1g", "write", "Read one setting", "`config.txt` holds `key=value` lines. Print the value of `max_failures`.",
       make=lambda r: {"c": _cfg(r)}, files=lambda v: {"config.txt": v["c"]},
       solution='with open("config.txt", encoding="utf-8") as f:\n    for line in f.read().splitlines():\n        if line.startswith("max_failures="):\n            print(line.split("=")[1])',
       hints=["Loop over the lines and find the one that starts with max_failures=.", 'line.split("=")[1] is the value.'], v=3),
])

extend(L2, [
    Ex("8.2e", "write", "Failed and accepted", "Read `auth.log` line by line (it may have blank lines). Print `failed: N` then `accepted: M`.",
       make=lambda r: {"log": _authlog(r).replace("\n", "\n\n", 1)}, files=lambda v: {"auth.log": v["log"]},
       solution='failed = 0\naccepted = 0\nwith open("auth.log", encoding="utf-8") as f:\n    for line in f:\n        parts = line.split()\n        if not parts:\n            continue\n        if parts[3] == "Failed":\n            failed += 1\n        else:\n            accepted += 1\nprint("failed:", failed)\nprint("accepted:", accepted)',
       hints=["A blank line splits into an empty list - skip it.", "Two counters."], v=3),
    Ex("8.2f", "write", "Every source IP", "Print every different source IP (field 8) in `auth.log`, sorted, one per line.",
       make=lambda r: {"log": _authlog(r)}, files=lambda v: {"auth.log": v["log"]},
       solution='ips = set()\nwith open("auth.log", encoding="utf-8") as f:\n    for line in f:\n        parts = line.split()\n        if parts:\n            ips.add(parts[8])\nfor ip in sorted(ips):\n    print(ip)',
       hints=["Collect them in a set as you read.", "Print sorted(ips) after the with block."], v=3),
    Ex("8.2g", "write", "Look it up in hosts", "`hosts.txt` has lines like `10.0.0.5 ws-0142` plus comments and blank lines. Print the host name for `ip`, or `not found`.",
       make=lambda r: (lambda ips: {"t": "# local hosts\n\n" + "\n".join(f"{i} {h.lower()}" for i, h in zip(ips, r.sample(D.HOSTS, 3))) + "\n", "ip": r.choice(ips + [D.private_ip(r)])})([D.private_ip(r) for _ in range(3)]),
       given=lambda v: f"ip = {q(v['ip'])}", files=lambda v: {"hosts.txt": v["t"]},
       solution='name = "not found"\nwith open("hosts.txt", encoding="utf-8") as f:\n    for line in f:\n        line = line.strip()\n        if not line or line.startswith("#"):\n            continue\n        addr, host = line.split()\n        if addr == ip:\n            name = host\nprint(name)',
       hints=["Skip blanks and comments, then split each line into two parts.", 'Start with name = "not found" and replace it on a match.'],
       cases=[{"t": "10.0.0.1 a\n", "ip": "10.0.0.1"}, {"t": "10.0.0.1 a\n", "ip": "10.0.0.2"}], v=3),
])

extend(L3, [
    Ex("8.3e", "write", "Alert counts to a file", "`alerts` is a list of `(host, count)` tuples. Write them to `alerts.csv` as `host,count` lines, with a first line `host,count`.",
       make=lambda r: {"a": [(h, r.randrange(1, 50)) for h in r.sample(D.HOSTS, r.randrange(2, 5))]}, given=lambda v: f"alerts = {q(v['a'])}",
       solution='with open("alerts.csv", "w", encoding="utf-8") as f:\n    f.write("host,count\\n")\n    for host, n in alerts:\n        f.write(f"{host},{n}\\n")',
       probe=SHOW("alerts.csv"), hints=["Write the header line first.", 'f.write(f"{host},{n}\\n")'], v=3),
    Ex("8.3f", "write", "Filter into a new file", "Read `auth.log` and write only its **Failed** lines (unchanged) into `failed.log`.",
       make=lambda r: {"log": _authlog(r)}, files=lambda v: {"auth.log": v["log"]},
       solution='with open("auth.log", encoding="utf-8") as src, open("failed.log", "w", encoding="utf-8") as out:\n    for line in src:\n        if "Failed" in line:\n            out.write(line)',
       probe=SHOW("failed.log"), hints=["One with can open two files: with open(a) as src, open(b, \"w\") as out:", "Each line still has its \\n, so out.write(line) as-is."], v=3),
    Ex("8.3g", "write", "Header and a sorted list", "Write `hosts.txt`: a first line `# N hosts` (N = how many), then each host in `hosts` sorted A-Z, one per line. Use `print(..., file=f)`.",
       make=lambda r: {"h": r.sample(D.HOSTS, r.randrange(2, 6))}, given=lambda v: f"hosts = {q(v['h'])}",
       solution='with open("hosts.txt", "w", encoding="utf-8") as f:\n    print(f"# {len(hosts)} hosts", file=f)\n    for h in sorted(hosts):\n        print(h, file=f)',
       probe=SHOW("hosts.txt"), hints=["print(..., file=f) adds the newline for you.", "for h in sorted(hosts): print(h, file=f)"], v=3),
])

extend(L4, [
    Ex("8.4e", "write", "Folder size", "Print the total size in bytes of every file in the `uploads` folder.",
       make=lambda r: {"f": {n: "A" * r.randrange(10, 3000) for n in r.sample(["a.pdf", "b.exe", "c.zip", "d.docx", "e.js"], 3)}},
       files=lambda v: {f"uploads/{n}": t for n, t in v["f"].items()},
       solution='from pathlib import Path\n\ntotal = 0\nfor p in Path("uploads").glob("*"):\n    total += p.stat().st_size\nprint(total)',
       hints=["p.stat().st_size for each file.", "Add them up in a loop (or sum() with a comprehension)."], v=3),
    Ex("8.4f", "write", "read_text in one call", "Print how many lines the file `notes/<name>` has. Use `Path(...).read_text()`.",
       make=lambda r: (lambda ns: {"n": r.choice(ns), "t": {n: "\n".join(D.users(r, r.randrange(2, 7))) + "\n" for n in ns}})(r.sample(["case1.txt", "case2.txt", "todo.txt"], 2)),
       given=lambda v: f"name = {q(v['n'])}", files=lambda v: {f"notes/{n}": t for n, t in v["t"].items()},
       solution='from pathlib import Path\n\ntext = (Path("notes") / name).read_text(encoding="utf-8")\nprint(len(text.splitlines()))',
       hints=['Path("notes") / name is the path.', '.read_text(encoding="utf-8") gives the whole file.'], v=3),
    Ex("8.4g", "write", "A folder of reports", "Make a folder `reports` (with `Path(\"reports\").mkdir(exist_ok=True)`), then write a file `reports/<host>.txt` for each host in `hosts` containing the line `status: clean`.",
       make=lambda r: {"h": r.sample(D.HOSTS, r.randrange(2, 4))}, given=lambda v: f"hosts = {q(v['h'])}",
       solution='from pathlib import Path\n\nfolder = Path("reports")\nfolder.mkdir(exist_ok=True)\nfor h in hosts:\n    (folder / f"{h}.txt").write_text("status: clean\\n", encoding="utf-8")',
       probe='from pathlib import Path\nfor p in sorted(Path("reports").glob("*")):\n    print(p.name, "|", p.read_text(encoding="utf-8"), end="")',
       hints=["exist_ok=True means no error if it's already there.", '(folder / f"{h}.txt").write_text(...) writes a whole file in one call.'], v=3),
])

# ------------------------------------------------------------------ 8.5 many files (new lesson)
L5 = Lesson("8.5", "Working through a folder of files", """
Evidence rarely comes as one file. Combine the two skills - `glob()` to find the files, a `with open` loop to read each one - and keep
your totals **outside** the file loop so they add up across every file:

```python
from pathlib import Path

total_failed = 0
for p in sorted(Path("logs").glob("*.log")):
    failed = 0                                    # per file: reset for each one
    with open(p, encoding="utf-8") as f:          # open() takes a Path too
        for line in f:
            if " Failed " in line:
                failed += 1
    print(p.name, failed)
    total_failed += failed                        # across all files
print("total", total_failed)
```

Two counters, two scopes: `failed` restarts for every file, `total_failed` keeps growing. Mixing them up is the most common bug here.

Sort the files (`sorted(...)`) so your output always comes out in the same order, and use a pattern like `*.log` so stray files
(`readme.txt`) don't get counted.
""", [
    Ex("8.5a", "write", "Lines per file", "For each `.log` file in `logs` (sorted by name), print `<name>: <N> lines`.",
       make=_logs, files=lambda v: v["f"],
       solution='from pathlib import Path\n\nfor p in sorted(Path("logs").glob("*.log")):\n    with open(p, encoding="utf-8") as f:\n        n = len(f.read().splitlines())\n    print(f"{p.name}: {n} lines")',
       hints=['sorted(Path("logs").glob("*.log"))', "Open each one and count its lines."], v=3),
    Ex("8.5b", "write", "Failures across every log", "Print the total number of lines containing ` Failed ` across **all** the `.log` files in `logs`.",
       make=_logs, files=lambda v: v["f"],
       solution='from pathlib import Path\n\ntotal = 0\nfor p in Path("logs").glob("*.log"):\n    with open(p, encoding="utf-8") as f:\n        for line in f:\n            if " Failed " in line:\n                total += 1\nprint(total)',
       hints=["One total, set to 0 before the file loop.", "*.log skips readme.txt."], v=3),
    Ex("8.5c", "write", "Which files mention it?", "Print the names of the `.log` files in `logs` that contain `ip` anywhere, sorted, one per line - or `nowhere`.",
       make=lambda r: (lambda d: dict(d, ip=r.choice([t.split()[8] for t in [l for k, v in d["f"].items() if k.endswith(".log") for l in v.splitlines()]] + [D.public_ip(r)])))(_logs(r)),
       given=lambda v: f"ip = {q(v['ip'])}", files=lambda v: v["f"],
       solution='from pathlib import Path\n\nhits = []\nfor p in sorted(Path("logs").glob("*.log")):\n    if ip in p.read_text(encoding="utf-8"):\n        hits.append(p.name)\nif hits:\n    for name in hits:\n        print(name)\nelse:\n    print("nowhere")',
       hints=["read_text() and in make the check one line.", "Collect the names; print nowhere if the list stays empty."],
       cases=[{"ip": "0.0.0.0"}], v=3),
    Ex("8.5d", "write", "Merge the logs", "Write every line of every `.log` file in `logs` (files in name order, lines in their order) into one file `all.log`.",
       make=_logs, files=lambda v: v["f"],
       solution='from pathlib import Path\n\nwith open("all.log", "w", encoding="utf-8") as out:\n    for p in sorted(Path("logs").glob("*.log")):\n        with open(p, encoding="utf-8") as f:\n            for line in f:\n                out.write(line)',
       probe=SHOW("all.log"), hints=["Open all.log once, outside the file loop.", "Write each line as it is - it already ends with \\n."], v=3),
    Ex("8.5e", "write", "Failures per file", "For each `.log` file in `logs` (sorted), print `<name> <N>` where N is its number of ` Failed ` lines - but skip files with none.",
       make=_logs, files=lambda v: v["f"],
       solution='from pathlib import Path\n\nfor p in sorted(Path("logs").glob("*.log")):\n    n = 0\n    with open(p, encoding="utf-8") as f:\n        for line in f:\n            if " Failed " in line:\n                n += 1\n    if n:\n        print(p.name, n)',
       hints=["The counter resets inside the file loop.", "if n: skips zero."], cases=[{"f": {"logs/a.log": "x\n", "logs/b.log": "d t sshd: Failed password for a from 1 port 1\n"}}], v=3),
    Ex("8.5f", "write", "Busiest log", "Print the name of the `.log` file in `logs` with the most lines. If two tie, the one first by name.",
       make=_logs, files=lambda v: v["f"],
       solution='from pathlib import Path\n\nbest = None\nbest_n = -1\nfor p in sorted(Path("logs").glob("*.log")):\n    n = len(p.read_text(encoding="utf-8").splitlines())\n    if n > best_n:\n        best, best_n = p.name, n\nprint(best)',
       hints=["Keep the best name and count so far.", "Only replace on strictly more, so ties keep the first."], v=3),
], key=["for p in sorted(Path(folder).glob(\"*.log\")): then open(p)", "Totals for all files: before the file loop; per file: inside it",
        "A pattern like *.log keeps stray files out"], v=3)

# ------------------------------------------------------------------ 8.6 review (new lesson)
L6 = Lesson("8.6", "Unit review: file drills", """
No new reading - just reps. Read files, clean what's in them, and write results other people (or other scripts) can use.
""", [
    Ex("8.6a", "write", "On both lists", "`users.txt` and `admins.txt` each hold one username per line. Print the names on **both**, sorted, one per line.",
       make=lambda r: (lambda u: {"a": "\n".join(u[:5]) + "\n", "b": "\n".join(r.sample(u[:5], 2) + u[5:]) + "\n"})(D.users(r, 7)),
       files=lambda v: {"users.txt": v["a"], "admins.txt": v["b"]},
       solution='with open("users.txt", encoding="utf-8") as f:\n    users = set(f.read().splitlines())\nwith open("admins.txt", encoding="utf-8") as f:\n    admins = set(f.read().splitlines())\nfor name in sorted(users & admins):\n    print(name)',
       hints=["Read each file into a set of lines.", "& gives the names in both."], v=3),
    Ex("8.6b", "write", "Blocklist from a log", "Read `auth.log`. Write `blocklist.txt` with every IP that has at least `threshold` **Failed** logins, sorted, one per line.",
       make=lambda r: {"log": _authlog(r, 14), "th": r.randrange(2, 4)}, given=lambda v: f"threshold = {v['th']}", files=lambda v: {"auth.log": v["log"]},
       solution='fails = {}\nwith open("auth.log", encoding="utf-8") as f:\n    for line in f:\n        parts = line.split()\n        if parts and parts[3] == "Failed":\n            fails[parts[8]] = fails.get(parts[8], 0) + 1\nwith open("blocklist.txt", "w", encoding="utf-8") as out:\n    for ip in sorted(fails):\n        if fails[ip] >= threshold:\n            out.write(ip + "\\n")',
       probe=SHOW("blocklist.txt"), hints=["Count failures per IP in a dict first.", "Then write the ones at or over the threshold."],
       cases=[{"log": "d t sshd: Accepted password for a from 1.1.1.1 port 1\n", "th": 1}], v=3),
    Ex("8.6c", "write", "Config to a dict", "Read `config.txt` (`key=value` lines, plus comments and blank lines) into a dict and print the dict.",
       make=lambda r: {"c": _cfg(r)}, files=lambda v: {"config.txt": v["c"]},
       solution='settings = {}\nwith open("config.txt", encoding="utf-8") as f:\n    for line in f:\n        line = line.strip()\n        if not line or line.startswith("#"):\n            continue\n        key, value = line.split("=")\n        settings[key] = value\nprint(settings)',
       hints=["Skip blanks and comments.", 'key, value = line.split("=")'], v=3),
    Ex("8.6d", "write", "Append and count", "Append the line `<user> <action>` to `audit.log`, then read the file back and print how many lines it has.",
       make=lambda r: {"u": D.user(r), "a": r.choice(D.EVENTS), "old": "".join(f"{D.user(r)} {r.choice(D.EVENTS)}\n" for _ in range(r.randrange(1, 5)))},
       given=lambda v: f"user = {q(v['u'])}\naction = {q(v['a'])}", files=lambda v: {"audit.log": v["old"]},
       solution='with open("audit.log", "a", encoding="utf-8") as f:\n    f.write(f"{user} {action}\\n")\nwith open("audit.log", encoding="utf-8") as f:\n    print(len(f.read().splitlines()))',
       hints=['Mode "a" to add, then open it again to read.', "The first with must end (closing the file) before you read it back."], v=3),
    Ex("8.6e", "write", "Evidence inventory", "Print every `.txt` file anywhere under `case` as `<path> <size>` (forward slashes, sizes in bytes), sorted by path.",
       make=lambda r: {"f": {n: "x" * r.randrange(1, 400) for n in r.sample(["case/notes.txt", "case/a/ioc.txt", "case/a/b/chat.txt", "case/img.png", "case/b/memo.txt", "case/b/x.doc"], 4)}},
       files=lambda v: v["f"],
       solution='from pathlib import Path\n\nfor p in sorted(Path("case").rglob("*.txt")):\n    print(p.as_posix(), p.stat().st_size)',
       hints=["rglob searches sub-folders.", "p.as_posix() and p.stat().st_size"], v=3),
    Ex("8.6f", "write", "Clean an IOC list", "`iocs.txt` has one domain per line, with repeats, blank lines, stray spaces and mixed capitals. Write `clean.txt` with each domain once, lowercase, sorted.",
       make=lambda r: {"t": "\n".join(r.choice([f"  {d.upper()}", d, f"{d.title()} ", ""]) for d in [r.choice(D.TLDS_BAD) for _ in range(r.randrange(5, 10))]) + "\n"},
       files=lambda v: {"iocs.txt": v["t"]},
       solution='found = set()\nwith open("iocs.txt", encoding="utf-8") as f:\n    for line in f:\n        d = line.strip().lower()\n        if d:\n            found.add(d)\nwith open("clean.txt", "w", encoding="utf-8") as out:\n    for d in sorted(found):\n        out.write(d + "\\n")',
       probe=SHOW("clean.txt"), hints=["strip().lower() each line; skip empties; a set removes repeats.", "Write sorted(found), one per line."], v=3),
], v=3)


# ------------------------------------------------------------------ Unit 8 project
def _p8_make(r):
    return {"log": _authlog(r, r.randrange(10, 20)), "th": r.randrange(2, 5)}


P8 = Ex("p8", "write", "Project: Log-to-report writer", """
Turn a raw log into a report file the team can read.

Read `auth.log` (SSH lines, same format as before; it may contain blank lines). Write a file called `report.txt` containing exactly:

```
AUTH REPORT
Lines: 14
Failed: 9
Accepted: 5
Top failed users:
  root 4
  admin 3
  alice 2
Flagged IPs (threshold 3):
  203.0.113.9 6
```

- Lines = non-blank lines; Failed / Accepted = how many of each
- Top failed users: up to 3 users with the most failures, most first (ties alphabetical)
- Flagged IPs: every IP with at least `threshold` failures, most first (ties alphabetical) - or the single line `  none`

Your script must **write the file** - the game prints it back to check it.
""", make=_p8_make, given=lambda v: f"threshold = {v['th']}", files=lambda v: {"auth.log": v["log"]},
       solution='lines = 0\nfailed = 0\naccepted = 0\nby_user = {}\nby_ip = {}\nwith open("auth.log", encoding="utf-8") as f:\n    for line in f:\n        parts = line.split()\n'
                '        if not parts:\n            continue\n        lines += 1\n        if parts[3] == "Failed":\n            failed += 1\n            by_user[parts[6]] = by_user.get(parts[6], 0) + 1\n'
                '            by_ip[parts[8]] = by_ip.get(parts[8], 0) + 1\n        else:\n            accepted += 1\nrank = lambda d: sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))\n'
                'with open("report.txt", "w", encoding="utf-8") as out:\n    print("AUTH REPORT", file=out)\n    print(f"Lines: {lines}", file=out)\n    print(f"Failed: {failed}", file=out)\n'
                '    print(f"Accepted: {accepted}", file=out)\n    print("Top failed users:", file=out)\n    for user, n in rank(by_user)[:3]:\n        print(f"  {user} {n}", file=out)\n'
                '    print(f"Flagged IPs (threshold {threshold}):", file=out)\n    flagged = [(ip, n) for ip, n in rank(by_ip) if n >= threshold]\n    for ip, n in flagged:\n'
                '        print(f"  {ip} {n}", file=out)\n    if not flagged:\n        print("  none", file=out)',
       probe='print(open("report.txt", encoding="utf-8").read(), end="")',
       steps=["Read auth.log line by line, skipping blank lines", "Count lines, failed and accepted; count failures per user and per IP (dicts)",
              "Rank with sorted(..., key=lambda kv: (-kv[1], kv[0]))", "Open report.txt with \"w\" and print each line into it with file=",
              "Write the flagged IPs, or none"],
       hints=["Two dicts: failures per user and per IP.", "A helper for ranking saves repeating yourself: sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))",
              "Use print(..., file=out) for every report line."], project=True,
       cases=[{"log": "d t sshd: Accepted password for bob from 1.1.1.1 port 1\n\n", "th": 2}])

QUIZ8 = [
    Ex("8.q1", "mcq", "Lines with newlines", "`lines = open(\"hosts.txt\").readlines()` on a file of three host names. What's in `lines[0]`?",
       options=["The first host name with \"\\n\" on the end", "The first host name, already stripped", "All three host names joined into one string", "The number of lines in the file, as an int"],
       answer=0, why="readlines() keeps each line's newline. That's why scripts call .strip() (or use .splitlines() on read()) before comparing lines."),
    Ex("8.q2", "mcq", "Write mode", "A script opens `report.txt` with mode `\"w\"` and writes two lines. The file already held 50 lines. How many lines does it hold now?",
       options=["2 - \"w\" empties the file before writing", "52 - \"w\" adds to the end of the file", "50 - \"w\" can't change an existing file", "It fails - \"w\" needs the file not to exist"],
       answer=0, why="\"w\" truncates (empties) the file first. Use \"a\" to append to the end, and \"x\" when the file must not exist yet."),
    Ex("8.q3", "mcq", "with", "Why do scripts write `with open(path) as f:` instead of `f = open(path)`?",
       options=["with closes the file for you when the block ends, even after an error", "with reads the whole file into memory faster than open alone", "with makes the file read-only so the script can't damage it", "with is required when the file is in a different folder"],
       answer=0, why="The with block closes the file automatically when it ends - also when an exception is raised inside it - so no file handles are left open."),
]

UNIT = Unit(8, "Files", "Read log files line by line, write reports and blocklists, and find files in folders with pathlib.", [L1, L2, L3, L4, L5, L6], P8, quiz=QUIZ8)
