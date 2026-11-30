"""Unit 9 - Errors and robust code: try/except, validating input, surviving bad data."""
from .course import Ex, Lesson, Unit, q
from . import data as D

# ------------------------------------------------------------------ 9.1 try / except
L1 = Lesson("9.1", "try and except", """
Real data is messy. A port field says `"N/A"`, a line is cut off, a file is missing. Without handling, one bad value crashes the whole
script. `try`/`except` catches the error and lets you decide what to do:

```python run
for value in ["443", "N/A", "8080"]:
    try:
        port = int(value)
        print("port", port)
    except ValueError:
        print("skipping bad port:", value)
```

Python runs the `try` block. If a `ValueError` happens anywhere in it, it jumps straight to the `except` block, then carries on after it.
If nothing goes wrong, the `except` block is skipped.

**Always name the error** you expect (`except ValueError:`). A bare `except:` also swallows typos and bugs in your own code, and you'll never
know why the script quietly did nothing.
""", [
    Ex("9.1a", "write", "Safe port conversion", "`raw` is a list of port values read from a CSV - some aren't numbers. Print each valid port as a number; for each bad one print `bad: <value>`.",
       make=lambda r: {"p": [r.choice([str(D.port(r)), "N/A", "", "eighty", str(D.port(r)), "22a"]) for _ in range(r.randrange(4, 8))]}, given=lambda v: f"raw = {q(v['p'])}",
       solution='for value in raw:\n    try:\n        print(int(value))\n    except ValueError:\n        print(f"bad: {value}")',
       hints=["Put the int() conversion inside try.", 'except ValueError: print(f"bad: {value}")'], cases=[{"p": ["22", "x", ""]}]),
    Ex("9.1b", "write", "Total what you can", "`sizes` holds byte counts as strings, some broken. Print the total of the valid ones, then (on the next line) how many were skipped.",
       make=lambda r: {"s": [r.choice([str(r.randrange(100, 9999)), "-", "err", str(r.randrange(100, 9999))]) for _ in range(r.randrange(4, 9))]}, given=lambda v: f"sizes = {q(v['s'])}",
       solution="total = 0\nskipped = 0\nfor s in sizes:\n    try:\n        total += int(s)\n    except ValueError:\n        skipped += 1\nprint(total)\nprint(skipped)",
       hints=["Two counters: total and skipped.", "try: total += int(s) / except ValueError: skipped += 1"]),
    Ex("9.1c", "fix", "Don't swallow everything", "This should skip non-numeric values, but a typo inside the `try` makes it skip **everything** silently. Fix it: catch only `ValueError`, then fix the typo the real error reveals.",
       make=lambda r: {"p": [str(D.port(r)) for _ in range(3)] + ["x"]}, given=lambda v: f"values = {q(v['p'])}",
       solution="for v in values:\n    try:\n        print(int(v) + 1)\n    except ValueError:\n        print(\"skip\")",
       bug="for v in values:\n    try:\n        print(itn(v) + 1)\n    except:\n        print(\"skip\")\n",
       hints=["Change except: to except ValueError: and run it - now you'll see the real error.", "It's a NameError: itn should be int."]),
    Ex("9.1d", "predict", "Where does it jump?", "Type exactly what this prints.",
       make=lambda r: {"v": r.choice(["12", "x1", "7"])},
       code=lambda v: f"value = {q(v['v'])}\ntry:\n    n = int(value)\n    print(\"got\", n)\nexcept ValueError:\n    print(\"not a number\")\nprint(\"done\")"),
], key=["try: risky code / except SomeError: what to do instead", "Name the error - never a bare except:", "After except, the script carries on"])

# ------------------------------------------------------------------ 9.2 several exceptions, else, finally
L2 = Lesson("9.2", "Different errors, else and finally", """
Different problems raise different errors. Catch each one you expect, separately or together:

```python run
data = {"port": "443"}
for key in ["port", "host"]:
    try:
        print(int(data[key]))
    except KeyError:
        print("missing field:", key)
    except ValueError:
        print("not a number:", data[key])
```

`except (KeyError, IndexError):` catches either. `except ValueError as e:` gives you the error itself, so you can print its message:

```python run
try:
    int("eighty")
except ValueError as e:
    print("Problem:", e)
```

`else:` runs only if **no** error happened; `finally:` runs **always** - error or not. `finally` is where cleanup goes (closing a
connection, writing "scan finished" to a log).

| Error | Typical cause |
|---|---|
| `ValueError` | right type, wrong value: `int("abc")` |
| `KeyError` | dict key isn't there |
| `IndexError` | list/split position doesn't exist |
| `TypeError` | wrong type: `"a" + 1` |
| `FileNotFoundError` | file doesn't exist |
| `ZeroDivisionError` | dividing by 0 |
""", [
    Ex("9.2a", "write", "Missing or broken?", "`events` is a list of dicts. Print each event's `count` field as a number. If the field is missing print `missing`; if it isn't a number print `bad`.",
       make=lambda r: {"e": [r.choice([{"count": str(r.randrange(1, 50))}, {"host": D.host(r)}, {"count": "n/a"}, {"count": str(r.randrange(1, 50))}]) for _ in range(r.randrange(3, 7))]},
       given=lambda v: f"events = {q(v['e'])}",
       solution='for e in events:\n    try:\n        print(int(e["count"]))\n    except KeyError:\n        print("missing")\n    except ValueError:\n        print("bad")',
       hints=["Two except blocks: KeyError and ValueError.", 'try: print(int(e["count"]))'], cases=[{"e": [{"count": "3"}, {"x": 1}, {"count": "?"}]}]),
    Ex("9.2b", "write", "Rate with no crash", "Print failures per minute rounded to 1 place: `failed / minutes`. If `minutes` is 0, print `no time window` instead.",
       make=lambda r: {"f": r.randrange(0, 200), "m": r.choice([0, r.randrange(1, 30), r.randrange(1, 30)])}, given=lambda v: f"failed = {v['f']}\nminutes = {v['m']}",
       solution='try:\n    print(round(failed / minutes, 1))\nexcept ZeroDivisionError:\n    print("no time window")', hints=["Dividing by 0 raises ZeroDivisionError.", "Wrap the division in try/except ZeroDivisionError."],
       cases=[{"f": 10, "m": 0}, {"f": 10, "m": 4}]),
    Ex("9.2c", "write", "Always log the end", "For each value in `vals`, print the number doubled - or `skip` if it isn't a number - and **always** print `checked <value>` after it, using `finally`.",
       make=lambda r: {"v": [r.choice([str(r.randrange(1, 9)), "x", "3"]) for _ in range(3)]}, given=lambda v: f"vals = {q(v['v'])}",
       solution='for v in vals:\n    try:\n        print(int(v) * 2)\n    except ValueError:\n        print("skip")\n    finally:\n        print(f"checked {v}")',
       hints=["try / except ValueError / finally, all at the same indent.", 'finally: print(f"checked {v}")']),
    Ex("9.2d", "mcq", "Which error?", 'Which error does `"203.0.113.9 port".split()[5]` raise?',
       options=["IndexError", "KeyError", "ValueError", "TypeError"], answer=0, why="split() gives a list of 2 items; asking for position 5 is an IndexError. KeyError is for dict keys."),
], key=["Several except blocks, or except (A, B):", "except ValueError as e: gives the message", "else: only if no error; finally: always"])

# ------------------------------------------------------------------ 9.3 files that aren't there
L3 = Lesson("9.3", "Handling missing files", """
Scripts that read files must expect the file to be missing, misnamed or unreadable:

```python
try:
    with open("auth.log", encoding="utf-8") as f:
        text = f.read()
except FileNotFoundError:
    print("auth.log not found - did the log rotate?")
    text = ""
```

Or check first with `Path(...).exists()`. Both are fine; `try` also covers the file vanishing between the check and the open.

When you process **many** files, catch per file so one bad file doesn't stop the rest:

```python
for name in ["a.log", "missing.log", "b.log"]:
    try:
        with open(name, encoding="utf-8") as f:
            print(name, len(f.read().splitlines()))
    except FileNotFoundError:
        print(name, "MISSING")
```
""", [
    Ex("9.3a", "write", "Line counts, missing or not", "For each name in `names`, print `<name> <number of lines>`, or `<name> MISSING` if the file doesn't exist.",
       make=lambda r: {"have": {n: "x\n" * r.randrange(1, 9) for n in r.sample(["auth.log", "web.log", "dns.log", "vpn.log"], 2)}, "names": r.sample(["auth.log", "web.log", "dns.log", "vpn.log"], 3)},
       given=lambda v: f"names = {q(v['names'])}", files=lambda v: v["have"],
       solution='for name in names:\n    try:\n        with open(name, encoding="utf-8") as f:\n            print(name, len(f.read().splitlines()))\n    except FileNotFoundError:\n        print(name, "MISSING")',
       hints=["Wrap the with open(...) in try.", 'except FileNotFoundError: print(name, "MISSING")']),
    Ex("9.3b", "write", "Config with a fallback", "Read the number in `limit.txt` and print it. If the file is missing **or** doesn't hold a number, print the default `5`.",
       make=lambda r: {"c": r.choice([str(r.randrange(2, 20)), "ten", None, str(r.randrange(2, 20))])},
       files=lambda v: {"limit.txt": v["c"] + "\n"} if v["c"] is not None else {},
       solution='try:\n    with open("limit.txt", encoding="utf-8") as f:\n        print(int(f.read().strip()))\nexcept (FileNotFoundError, ValueError):\n    print(5)',
       hints=["One try, catching two kinds of error.", "except (FileNotFoundError, ValueError): print(5)"], cases=[{"c": None}, {"c": "abc"}, {"c": "12"}]),
], key=["except FileNotFoundError: when opening files", "Catch per file in a loop so one bad file doesn't stop the rest", "except (A, B): catches either"])

# ------------------------------------------------------------------ 9.4 raising errors and validating input
L4 = Lesson("9.4", "Raising errors and validating input", """
Your own functions should **refuse** bad input loudly instead of returning nonsense. `raise` creates an error:

```python run
def parse_port(text):
    port = int(text)                 # may raise ValueError by itself
    if not 0 < port < 65536:
        raise ValueError(f"port out of range: {port}")
    return port

for t in ["443", "70000", "x"]:
    try:
        print(parse_port(t))
    except ValueError as e:
        print("rejected:", e)
```

This splits the job cleanly: the function **detects** the problem; the caller **decides** what to do about it (skip it, log it, stop).

Validating input is a security control in itself: injection attacks, path traversal and buffer overflows all start with a program that
trusted its input.
""", [
    Ex("9.4a", "write", "parse_port()", "Write `parse_port(text)` that returns the port as an int, and raises `ValueError` if it isn't a number or isn't between 1 and 65535. (The game calls it and prints the result or the error.)",
       make=lambda r: {"t": [str(D.port(r)), "0", "65536", "abc", "65535", "-5", str(r.randrange(1, 65535))]}, starter="def parse_port(text):\n    pass\n",
       solution='def parse_port(text):\n    port = int(text)\n    if port < 1 or port > 65535:\n        raise ValueError("out of range")\n    return port',
       probe=lambda v: "\n".join(f"try:\n    print(parse_port({t!r}))\nexcept ValueError:\n    print('ValueError')" for t in v["t"]),
       hints=["int(text) already raises ValueError for non-numbers.", 'if port < 1 or port > 65535: raise ValueError("out of range")', "Otherwise return port."]),
    Ex("9.4b", "write", "Safe file names", "Write `safe_name(name)` that returns the name unchanged, but raises `ValueError` if it contains `..` or `/` or `\\` (a path-traversal attempt).",
       make=lambda r: {"t": ["report.pdf", "../../etc/passwd", "notes.txt", "a/b.txt", "..\\\\boot.ini", f"{D.user(r)}.png"]}, starter="def safe_name(name):\n    pass\n",
       solution='def safe_name(name):\n    if ".." in name or "/" in name or "\\\\" in name:\n        raise ValueError("unsafe file name")\n    return name',
       probe=lambda v: "\n".join(f"try:\n    print(safe_name({t!r}))\nexcept ValueError:\n    print('ValueError')" for t in v["t"]),
       hints=["Check each bad pattern with in.", 'A backslash in a Python string is written "\\\\".']),
    Ex("9.4c", "mcq", "Who handles it?", "A function `parse_event(line)` finds a malformed line. What's usually the best thing for it to do?",
       options=["Raise an error, and let the caller decide to skip, log or stop", "Print a warning and return an empty string", "Quietly return None", "Call exit() to stop the program"], answer=0,
       why="Raising keeps the function honest and reusable: a batch job can skip the line, a strict validator can stop, and nothing looks like valid data by accident."),
], key=["raise ValueError(\"why\") to refuse bad input", "The function detects; the caller decides", "Validate input - it's a security control"])

# ------------------------------------------------------------------ 9.5 tolerant parsing
L5 = Lesson("9.5", "Parsers that survive bad lines", """
Put it together: a parser that handles every line it can, skips the ones it can't, and **counts** what it skipped (so a silently broken
log doesn't look like "no attacks").

```python run
lines = ["alice,3", "bob,x", "", "carol", "dave,7"]
total = 0
bad = 0
for n, line in enumerate(lines, start=1):
    if not line.strip():
        continue
    try:
        user, count = line.split(",")
        total += int(count)
    except ValueError:
        bad += 1
        print(f"line {n}: can't parse {line!r}")
print("total", total, "| skipped", bad)
```

Note `user, count = line.split(",")` raises `ValueError` too when there aren't exactly two parts - one `except` covers both problems.
`{line!r}` prints the value with quotes, so invisible problems (spaces, empty strings) show up.
""", [
    Ex("9.5a", "write", "Sum the good rows", "`rows` holds `user,count` strings, some malformed. Add up the counts of the good rows and print `total N, skipped M`. Blank rows don't count as skipped.",
       make=lambda r: {"x": [r.choice([f"{D.user(r)},{r.randrange(1, 30)}", f"{D.user(r)},x", "", D.user(r), f"{D.user(r)},{r.randrange(1, 30)},9", f"{D.user(r)},{r.randrange(1, 30)}"]) for _ in range(r.randrange(5, 10))]},
       given=lambda v: f"rows = {q(v['x'])}",
       solution='total = 0\nskipped = 0\nfor row in rows:\n    if not row.strip():\n        continue\n    try:\n        user, count = row.split(",")\n        total += int(count)\n    except ValueError:\n        skipped += 1\nprint(f"total {total}, skipped {skipped}")',
       hints=["Skip blank rows first with continue.", 'user, count = row.split(",") raises ValueError unless there are exactly 2 parts.', "int(count) raises ValueError too - one except handles both."],
       cases=[{"x": ["a,1", "b,x", "", "c", "d,2,3", "e,4"]}]),
    Ex("9.5b", "write", "Report the bad lines", "`log` has SSH lines, some cut short. For every line with **fewer than 9 fields**, print `line <n>: malformed` (n counted from 1). At the end print `ok: <count of good lines>`.",
       make=lambda r: {"l": [(D.auth_line(r) if r.random() < 0.7 else " ".join(D.auth_line(r).split()[:r.randrange(2, 8)])) for _ in range(r.randrange(5, 10))]},
       given=lambda v: "log = " + q("\n".join(v["l"])),
       solution='ok = 0\nfor n, line in enumerate(log.splitlines(), start=1):\n    if len(line.split()) < 9:\n        print(f"line {n}: malformed")\n    else:\n        ok += 1\nprint(f"ok: {ok}")',
       hints=["enumerate(..., start=1) gives line numbers.", "len(line.split()) < 9 means it's cut short."]),
], key=["Skip blanks, try each line, count what you skip", "a, b = s.split(\",\") raises ValueError if the parts don't match", "{x!r} shows the value with quotes"])

# ------------------------------------------------------------------ Unit 9 project
def _p9_make(r):
    lines = []
    for _ in range(r.randrange(10, 18)):
        k = r.random()
        if k < 0.6:
            lines.append(f"{D.date_str(r)} {D.time_str(r)},{D.public_ip(r)},{r.randrange(1, 65536)},{r.choice(['ALLOW', 'DENY'])}")
        elif k < 0.7:
            lines.append("")
        elif k < 0.8:
            lines.append(f"{D.date_str(r)} {D.time_str(r)},{D.public_ip(r)},{r.choice(['http', '', '70000', '-1'])},DENY")
        elif k < 0.9:
            lines.append(f"{D.date_str(r)} {D.time_str(r)},{D.public_ip(r)}")
        else:
            lines.append(f"{D.date_str(r)} {D.time_str(r)},{D.public_ip(r)},{r.randrange(1, 65536)},{r.choice(['DROP', 'allow?'])}")
    return {"l": lines}


P9 = Ex("p9", "write", "Project: Firewall log parser that survives bad data", """
`fw.log` is a firewall export: each line is `timestamp,src_ip,dst_port,action`. Some lines are broken: blank, too few fields,
a port that isn't a number or isn't 1-65535, or an action that isn't `ALLOW` or `DENY`.

1. Write `parse(line)` that returns `(ip, port, action)` with `port` as an int, and **raises `ValueError`** for any broken line
   (wrong number of fields, bad port, bad action).
2. Read `fw.log`. Skip blank lines. Parse every other line; for each broken one print `bad line <n>` (n = its line number in the file,
   counting from 1, blank lines included).
3. Then print:
   - `parsed: N` and `rejected: M`
   - `denied: D` (how many parsed lines were DENY)
   - `top denied port: P` - the port with the most DENY lines (ties: the lowest port), or `top denied port: none`
""", make=_p9_make, files=lambda v: {"fw.log": "\n".join(v["l"]) + "\n"},
       solution='def parse(line):\n    parts = line.split(",")\n    if len(parts) != 4:\n        raise ValueError("wrong number of fields")\n    ts, ip, port, action = parts\n'
                '    port = int(port)\n    if port < 1 or port > 65535:\n        raise ValueError("port out of range")\n    if action not in ("ALLOW", "DENY"):\n        raise ValueError("bad action")\n'
                '    return ip, port, action\n\n\nparsed = 0\nrejected = 0\ndenied = {}\nwith open("fw.log", encoding="utf-8") as f:\n    for n, line in enumerate(f, start=1):\n'
                '        line = line.strip()\n        if not line:\n            continue\n        try:\n            ip, port, action = parse(line)\n        except ValueError:\n'
                '            print(f"bad line {n}")\n            rejected += 1\n            continue\n        parsed += 1\n        if action == "DENY":\n            denied[port] = denied.get(port, 0) + 1\n'
                'print(f"parsed: {parsed}")\nprint(f"rejected: {rejected}")\nprint(f"denied: {sum(denied.values())}")\nif denied:\n'
                '    top = sorted(denied.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]\n    print(f"top denied port: {top}")\nelse:\n    print("top denied port: none")',
       steps=["parse(): split on commas, check there are 4 fields", "Convert the port with int() (that raises ValueError by itself) and check its range", "Check the action",
              "Loop over the file with enumerate(..., start=1); skip blanks; try parse(); count the rejects", "Count DENY per port in a dict, then rank (count down, port up)"],
       hints=["ts, ip, port, action = parts unpacks the four fields.", 'raise ValueError("...") for each bad case inside parse().',
              "sorted(denied.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] is the top port."], project=True,
       cases=[{"l": ["t,1.1.1.1,22,ALLOW", "", "t,1.1.1.1,x,DENY", "t,2.2.2.2,22,DENY", "t,3.3.3.3,80,DENY", "t,4.4.4.4"]}, {"l": ["t,1.1.1.1,22,ALLOW"]}])

UNIT = Unit(9, "Errors and robust code", "try/except, raising your own errors, validating input and parsers that survive real-world messy data.",
            [L1, L2, L3, L4, L5], P9)
