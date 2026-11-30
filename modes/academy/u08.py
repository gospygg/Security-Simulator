"""Unit 8 - Files: reading logs, writing reports, finding files in folders."""
from .course import Ex, Lesson, Unit, q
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

UNIT = Unit(8, "Files", "Read log files line by line, write reports and blocklists, and find files in folders with pathlib.", [L1, L2, L3, L4], P8)
