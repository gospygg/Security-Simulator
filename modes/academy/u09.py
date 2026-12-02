"""Unit 9 - Errors and robust code: try/except, validating input, surviving bad data."""
from .course import Ex, Lesson, Unit, q, extend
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

# ================================================================== more practice (content version 3)
def _try_calls(fn, args, err="ValueError", show=False):
    """Hidden test code: call the player's function with each value; print the result, or the error's name (and message)."""
    tail = f"print('{err}:', e)" if show else f"print('{err}')"
    return "\n".join(f"try:\n    print(repr({fn}({', '.join(repr(a) for a in (x if isinstance(x, tuple) else (x,)))})))\nexcept {err} as e:\n    {tail}" for x in args)


def _messy_log(r, n=None):
    pool = [D.public_ip(r) for _ in range(3)]
    out = []
    for _ in range(n or r.randrange(6, 11)):
        line = D.auth_line(r, ok=r.random() > 0.6, who=r.choice(["root", "admin", D.user(r)]), src=r.choice(pool))
        out.append(line if r.random() < 0.75 else " ".join(line.split()[:r.randrange(1, 8)]))
    out.insert(r.randrange(len(out) + 1), D.auth_line(r, ok=False, src=pool[0]))
    return "\n".join(out)


extend(L1, [
    Ex("9.1e", "write", "Average of the readable ones", "`readings` holds CPU percentages as strings, some broken. Print the average of the valid ones, rounded to 1 place.",
       make=lambda r: {"x": [r.choice([str(r.randrange(1, 100)), "--", "n/a", str(r.randrange(1, 100))]) for _ in range(r.randrange(4, 8))] + [str(r.randrange(1, 100))]},
       given=lambda v: f"readings = {q(v['x'])}",
       solution="good = []\nfor x in readings:\n    try:\n        good.append(int(x))\n    except ValueError:\n        pass\nprint(round(sum(good) / len(good), 1))",
       hints=["Collect the good numbers in a list.", "except ValueError: pass skips the bad ones on purpose."], v=3),
    Ex("9.1f", "write", "Number or zero", "For each value in `vals`, print it as a number, or `0` if it can't be converted.",
       make=lambda r: {"v": [r.choice([str(r.randrange(1, 500)), "", "null", "4o4", str(r.randrange(1, 500))]) for _ in range(r.randrange(3, 7))]},
       given=lambda v: f"vals = {q(v['v'])}",
       solution="for v in vals:\n    try:\n        print(int(v))\n    except ValueError:\n        print(0)",
       hints=["try: print(int(v))", "except ValueError: print(0)"], cases=[{"v": ["1", ""]}], v=3),
    Ex("9.1g", "write", "Highest valid score", "`scores` holds CVSS scores as strings like `\"7.5\"`, some broken. Print the highest valid score as a float.",
       make=lambda r: {"s": [r.choice([str(r.randrange(0, 101) / 10), "TBD", "high", str(r.randrange(0, 101) / 10)]) for _ in range(r.randrange(3, 7))] + [str(r.randrange(0, 101) / 10)]},
       given=lambda v: f"scores = {q(v['s'])}",
       solution="best = None\nfor s in scores:\n    try:\n        x = float(s)\n    except ValueError:\n        continue\n    if best is None or x > best:\n        best = x\nprint(best)",
       hints=["float() raises ValueError for text too.", "continue in the except skips to the next score."], v=3),
])

extend(L2, [
    Ex("9.2e", "write", "Short lines", "`lines` holds log lines, some cut short. Print word 8 (the IP) of each line, or `short line` when it isn't there. Catch the right error.",
       make=lambda r: {"l": _messy_log(r).split("\n")}, given=lambda v: f"lines = {q(v['l'])}",
       solution='for line in lines:\n    try:\n        print(line.split()[8])\n    except IndexError:\n        print("short line")',
       hints=["A position past the end of a list raises IndexError.", "except IndexError:"], v=3),
    Ex("9.2f", "write", "Show the message", "For each value in `vals`, print it doubled; if it isn't a number, print `error: ` followed by Python's own message (use `as e`).",
       make=lambda r: {"v": [r.choice([str(r.randrange(1, 50)), "abc", "1.5", str(r.randrange(1, 50))]) for _ in range(r.randrange(3, 6))]},
       given=lambda v: f"vals = {q(v['v'])}",
       solution='for v in vals:\n    try:\n        print(int(v) * 2)\n    except ValueError as e:\n        print("error:", e)',
       hints=["except ValueError as e: gives you the error.", 'print("error:", e) shows its message.'], cases=[{"v": ["2", "x"]}], v=3),
    Ex("9.2g", "write", "else for the good path", "For each value in `vals`: try `int()` on it. If that fails print `bad <value>`; **otherwise** (in an `else:`) print `port <n> ok`.",
       make=lambda r: {"v": [r.choice([str(D.port(r)), "http", str(D.port(r))]) for _ in range(r.randrange(3, 6))]},
       given=lambda v: f"vals = {q(v['v'])}",
       solution='for v in vals:\n    try:\n        n = int(v)\n    except ValueError:\n        print("bad", v)\n    else:\n        print(f"port {n} ok")',
       hints=["Keep only the risky line inside try.", "else: runs only when the try worked."], cases=[{"v": ["22", "x"]}], v=3),
])

extend(L3, [
    Ex("9.3c", "write", "Total what's there", "For the files in `names`, print the total number of lines across the ones that exist, then on the next line how many were missing.",
       make=lambda r: {"have": {n: "x\n" * r.randrange(1, 9) for n in r.sample(["a.log", "b.log", "c.log", "d.log"], 2)}, "names": r.sample(["a.log", "b.log", "c.log", "d.log"], 3)},
       given=lambda v: f"names = {q(v['names'])}", files=lambda v: v["have"],
       solution='total = 0\nmissing = 0\nfor name in names:\n    try:\n        with open(name, encoding="utf-8") as f:\n            total += len(f.read().splitlines())\n    except FileNotFoundError:\n        missing += 1\nprint(total)\nprint(missing)',
       hints=["A try per file, inside the loop.", "Two counters: lines and missing files."], v=3),
    Ex("9.3d", "write", "First one that exists", "`candidates` is a list of places the config might be. Print the first line of the first one that can be opened, or `no config`.",
       make=lambda r: (lambda c: {"c": c, "have": {n: f"server={D.host(r)}\nport={D.port(r)}\n" for n in r.sample(c, r.randrange(0, 3))}})(["agent.conf", "conf/agent.conf", "old/agent.conf"]),
       given=lambda v: f"candidates = {q(v['c'])}", files=lambda v: v["have"],
       solution='found = False\nfor name in candidates:\n    try:\n        with open(name, encoding="utf-8") as f:\n            print(f.readline().strip())\n        found = True\n        break\n    except FileNotFoundError:\n        continue\nif not found:\n    print("no config")',
       hints=["Try each one; break as soon as one opens.", "A found flag tells you afterwards whether to print no config."],
       cases=[{"have": {}}, {"have": {"old/agent.conf": "x=1\n"}}], v=3),
    Ex("9.3e", "write", "Missing file or bad lines", "Add up the numbers in `counts.txt` (one per line). Skip lines that aren't numbers. If the file doesn't exist, print `no file` instead.",
       make=lambda r: {"t": r.choice([None, "\n".join(r.choice([str(r.randrange(1, 40)), "", "x", str(r.randrange(1, 40))]) for _ in range(r.randrange(3, 7))) + "\n"])},
       files=lambda v: {"counts.txt": v["t"]} if v["t"] is not None else {},
       solution='try:\n    with open("counts.txt", encoding="utf-8") as f:\n        total = 0\n        for line in f:\n            try:\n                total += int(line)\n            except ValueError:\n                pass\n    print(total)\nexcept FileNotFoundError:\n    print("no file")',
       hints=["An outer try for the file, an inner try for each line.", "int() ignores the newline and spaces around a number."],
       cases=[{"t": None}, {"t": "3\nx\n4\n"}], v=3),
])

extend(L4, [
    Ex("9.4d", "write", "check_severity()", "Write `check_severity(s)` that returns `s` in lowercase if it's one of `low`, `medium`, `high`, `critical` (any capitals), and raises `ValueError` otherwise.",
       make=lambda r: {"t": ["High", "CRITICAL", "urgent", "low", "", "Medium "]}, starter="def check_severity(s):\n    pass\n",
       solution='def check_severity(s):\n    s = s.lower()\n    if s not in ["low", "medium", "high", "critical"]:\n        raise ValueError("unknown severity")\n    return s',
       probe=lambda v: _try_calls("check_severity", v["t"]), hints=["Lowercase first, then check with not in.", 'raise ValueError("unknown severity")'], v=3),
    Ex("9.4e", "write", "Use the validator", "`parse_port()` is given (it raises `ValueError` for bad ports). Build a list of the valid ports in `raw`, then print the list and, on the next line, how many were rejected.",
       make=lambda r: {"p": [r.choice([str(D.port(r)), "0", "99999", "ssh", str(D.port(r))]) for _ in range(r.randrange(4, 8))]},
       given=lambda v: 'def parse_port(text):\n    port = int(text)\n    if port < 1 or port > 65535:\n        raise ValueError("out of range")\n    return port\n\n' + f"raw = {q(v['p'])}",
       solution="ports = []\nrejected = 0\nfor x in raw:\n    try:\n        ports.append(parse_port(x))\n    except ValueError:\n        rejected += 1\nprint(ports)\nprint(rejected)",
       hints=["The caller decides what to do: catch the error around the call.", "try: ports.append(parse_port(x)) / except ValueError: rejected += 1"], v=3),
    Ex("9.4f", "write", "Say what's missing", "Write `require(event, fields)` that returns True if the dict `event` has every key in `fields`; otherwise it raises `ValueError` with the message `missing <field>` for the first one missing.",
       make=lambda r: {"t": [({"host": D.host(r), "user": D.user(r)}, ["host", "user"]), ({"host": D.host(r)}, ["host", "user", "ip"]), ({"ip": D.ip(r)}, ["host"])]},
       starter="def require(event, fields):\n    pass\n",
       solution='def require(event, fields):\n    for f in fields:\n        if f not in event:\n            raise ValueError(f"missing {f}")\n    return True',
       probe=lambda v: _try_calls("require", v["t"], show=True), hints=["Loop over fields; check each with in.", 'raise ValueError(f"missing {f}")'], v=3),
])

extend(L5, [
    Ex("9.5c", "write", "Settings that parse", "`lines` holds `key=value` settings, some broken (no `=`, or more than one). Build a dict from the good ones, then print the dict and the number of bad lines.",
       make=lambda r: {"l": [r.choice([f"host={D.host(r)}", "debug", f"port={D.port(r)}", "a=b=c", f"user={D.user(r)}", "=x"]) for _ in range(r.randrange(4, 8))]},
       given=lambda v: f"lines = {q(v['l'])}",
       solution='settings = {}\nbad = 0\nfor line in lines:\n    try:\n        key, value = line.split("=")\n    except ValueError:\n        bad += 1\n        continue\n    settings[key] = value\nprint(settings)\nprint(bad)',
       hints=['key, value = line.split("=") fails unless there are exactly 2 parts.', "Count it and continue in the except."], cases=[{"l": ["a=1", "b", "c=1=2"]}], v=3),
    Ex("9.5d", "write", "Average session time", "`rows` holds `host,seconds` strings, some broken. Print the average seconds of the good rows rounded to 1 place, then `skipped N`.",
       make=lambda r: {"x": [r.choice([f"{D.host(r)},{r.randrange(5, 900)}", f"{D.host(r)},?", D.host(r), f"{D.host(r)},{r.randrange(5, 900)}"]) for _ in range(r.randrange(4, 8))] + [f"{D.host(r)},{r.randrange(5, 900)}"]},
       given=lambda v: f"rows = {q(v['x'])}",
       solution='good = []\nskipped = 0\nfor row in rows:\n    try:\n        host, secs = row.split(",")\n        good.append(int(secs))\n    except ValueError:\n        skipped += 1\nprint(round(sum(good) / len(good), 1))\nprint("skipped", skipped)',
       hints=["Both the unpack and int() can raise ValueError - one except.", "Average = sum(good) / len(good)."], v=3),
    Ex("9.5e", "write", "Which lines are bad?", "`scan` holds `host:port` strings. Print the line number (from 1) of every line whose port is missing, not a number, or outside 1-65535.",
       make=lambda r: {"s": [r.choice([f"{D.host(r)}:{D.port(r)}", f"{D.host(r)}:", f"{D.host(r)}:70000", D.host(r), f"{D.host(r)}:{D.port(r)}"]) for _ in range(r.randrange(4, 8))]},
       given=lambda v: f"scan = {q(v['s'])}",
       solution='for n, item in enumerate(scan, start=1):\n    try:\n        host, port = item.split(":")\n        port = int(port)\n        if port < 1 or port > 65535:\n            raise ValueError("range")\n    except ValueError:\n        print(n)',
       hints=["Raise ValueError yourself for an out-of-range port, so one except catches every problem.", "enumerate(scan, start=1) gives the line numbers."],
       cases=[{"s": ["a:22", "b:x", "c:0", "d"]}], v=3),
    Ex("9.5f", "write", "Failures per IP, messy log", "`log` holds SSH lines, some cut short. Skip lines with fewer than 9 words. Count **Failed** logins per IP (word 8) and print each IP and count, IPs sorted.",
       make=lambda r: {"l": _messy_log(r)}, given=lambda v: f"log = {q(v['l'])}",
       solution='fails = {}\nfor line in log.splitlines():\n    parts = line.split()\n    if len(parts) < 9:\n        continue\n    if parts[3] == "Failed":\n        fails[parts[8]] = fails.get(parts[8], 0) + 1\nfor ip in sorted(fails):\n    print(ip, fails[ip])',
       hints=["A guard first: if len(parts) < 9: continue", "Then count as usual with .get()."], v=3),
])

# ------------------------------------------------------------------ 9.6 logging (new lesson)
L6 = Lesson("9.6", "Logging what your script does", """
`print()` is fine while you build a script. A tool that runs on its own (every night, on a server) should **log** instead, with the
`logging` module: every message gets a **level**, and you choose which levels are shown or saved.

```python run
import logging
import sys

logging.basicConfig(stream=sys.stdout, level=logging.INFO, format="%(levelname)s %(message)s")

logging.debug("raw line: ...")              # hidden - below INFO
logging.info("scan started")
logging.warning("port 23 open on WS-0142")
logging.error("could not read web.log")
```

| Level | Use it for |
|---|---|
| `DEBUG` | detail you only want while fixing the script |
| `INFO` | normal progress: started, finished, N lines read |
| `WARNING` | something worth a look, but the script carries on |
| `ERROR` | something failed (a file, a host) |
| `CRITICAL` | the script can't go on |

`basicConfig()` sets things up once, at the top:

- `level=` - the lowest level that gets through (`logging.WARNING` shows WARNING, ERROR and CRITICAL only).
- `format=` - what each line looks like. `%(levelname)s` and `%(message)s` are the level and your text; `%(asctime)s` adds the time and
  `%(name)s` the logger's name.
- `filename="scan.log"` writes to a file instead of the screen; `stream=sys.stdout` sends it to normal output.

Named loggers - `log = logging.getLogger("scanner")` then `log.info(...)` - tell you which part of a bigger tool wrote each line.

In these exercises leave `%(asctime)s` out of the format: the time changes every run, so the game couldn't compare your output.
""", [
    Ex("9.6a", "write", "Start and finish", "Set up logging to `sys.stdout` at level INFO with the format `%(levelname)s %(message)s`. Log `scan started` (info), then `<n> hosts checked` (info), then `scan finished` (info).",
       make=lambda r: {"n": r.randrange(2, 200)}, given=lambda v: f"n = {v['n']}",
       solution='import logging\nimport sys\n\nlogging.basicConfig(stream=sys.stdout, level=logging.INFO, format="%(levelname)s %(message)s")\nlogging.info("scan started")\nlogging.info(f"{n} hosts checked")\nlogging.info("scan finished")',
       hints=["basicConfig(stream=sys.stdout, level=logging.INFO, format=...) once, at the top.", "Then three logging.info(...) calls."], v=3),
    Ex("9.6b", "write", "Warn on risky ports", "Log to `sys.stdout` (level INFO, format `%(levelname)s %(message)s`). For each port in `ports`: if it's in `risky`, log a **warning** `risky port <p> open`; otherwise an **info** `port <p> open`.",
       make=lambda r: {"p": r.sample([21, 22, 23, 80, 443, 445, 3389, 8080], r.randrange(3, 6))}, given=lambda v: f"ports = {q(v['p'])}\nrisky = [21, 23, 445, 3389]",
       solution='import logging\nimport sys\n\nlogging.basicConfig(stream=sys.stdout, level=logging.INFO, format="%(levelname)s %(message)s")\nfor p in ports:\n    if p in risky:\n        logging.warning(f"risky port {p} open")\n    else:\n        logging.info(f"port {p} open")',
       hints=["logging.warning(...) and logging.info(...) in an if/else.", "The level name is added by the format."], v=3),
    Ex("9.6c", "write", "Only what matters", "Each item in `events` is a `(level, text)` tuple, level being `debug`, `info`, `warning` or `error`. Log each with its level, but set up logging (stdout, format `%(levelname)s %(message)s`) so only **WARNING and above** appear.",
       make=lambda r: {"e": [(lv, f"{r.choice(D.EVENTS)} on {D.host(r)}") for lv in [r.choice(["debug", "info", "warning", "error"]) for _ in range(r.randrange(4, 8))]]},
       given=lambda v: f"events = {q(v['e'])}",
       solution='import logging\nimport sys\n\nlogging.basicConfig(stream=sys.stdout, level=logging.WARNING, format="%(levelname)s %(message)s")\nfor level, text in events:\n    if level == "debug":\n        logging.debug(text)\n    elif level == "info":\n        logging.info(text)\n    elif level == "warning":\n        logging.warning(text)\n    else:\n        logging.error(text)',
       hints=["level=logging.WARNING hides debug and info for you.", "Call the matching function for each level - the filter does the rest."], v=3),
    Ex("9.6d", "write", "Log to a file", "Set up logging to the file `scan.log` (level INFO, format `%(levelname)s %(message)s`). Log `checking <host>` (info) for each host in `hosts`, and `<host> unreachable` as an **error** for the ones in `down`.",
       make=lambda r: (lambda h: {"h": h, "d": r.sample(h, r.randrange(0, 2))})(r.sample(D.HOSTS, r.randrange(2, 5))),
       given=lambda v: f"hosts = {q(v['h'])}\ndown = {q(v['d'])}",
       solution='import logging\n\nlogging.basicConfig(filename="scan.log", level=logging.INFO, format="%(levelname)s %(message)s")\nfor h in hosts:\n    logging.info(f"checking {h}")\n    if h in down:\n        logging.error(f"{h} unreachable")',
       probe='import logging\nlogging.shutdown()\nprint(open("scan.log", encoding="utf-8").read(), end="")',
       hints=['filename="scan.log" instead of stream=.', "Both calls go inside the loop; the error only in an if."], v=3),
    Ex("9.6e", "write", "Log the bad values", "Log to stdout (level INFO, format `%(levelname)s %(message)s`). Add up the numbers in `raw`; log an **error** `bad value: <v>` for each one that isn't a number. At the end log an info `total <t>`.",
       make=lambda r: {"x": [r.choice([str(r.randrange(1, 99)), "x", "", str(r.randrange(1, 99))]) for _ in range(r.randrange(3, 7))]},
       given=lambda v: f"raw = {q(v['x'])}",
       solution='import logging\nimport sys\n\nlogging.basicConfig(stream=sys.stdout, level=logging.INFO, format="%(levelname)s %(message)s")\ntotal = 0\nfor v in raw:\n    try:\n        total += int(v)\n    except ValueError:\n        logging.error(f"bad value: {v}")\nlogging.info(f"total {total}")',
       hints=["logging.error() goes in the except.", 'logging.info(f"total {total}") after the loop.'], v=3),
    Ex("9.6f", "write", "A named logger", "Set up logging to stdout (level INFO, format `%(name)s %(levelname)s %(message)s`). Make a logger called `scanner` and use it to log an info `start`, a warning `<n> failures`, then an info `done`.",
       make=lambda r: {"n": r.randrange(1, 40)}, given=lambda v: f"n = {v['n']}",
       solution='import logging\nimport sys\n\nlogging.basicConfig(stream=sys.stdout, level=logging.INFO, format="%(name)s %(levelname)s %(message)s")\nlog = logging.getLogger("scanner")\nlog.info("start")\nlog.warning(f"{n} failures")\nlog.info("done")',
       hints=['log = logging.getLogger("scanner")', "Use log.info / log.warning instead of logging.info."], v=3),
], key=["import logging; basicConfig(level=..., format=..., stream=sys.stdout or filename=...)", "DEBUG < INFO < WARNING < ERROR < CRITICAL",
        "level= hides everything below it", "getLogger(\"name\") for a named logger"], v=3)

# ------------------------------------------------------------------ 9.7 review (new lesson)
L7 = Lesson("9.7", "Unit review: robust code drills", """
No new reading - just reps. Messy values, missing files, cut-off lines and functions that refuse bad input: make every one of these
scripts keep going and tell you what it skipped.
""", [
    Ex("9.7a", "write", "Safe division table", "`stats` is a list of `(host, failures, minutes)` tuples. Print `<host> <failures per minute, 1 place>` for each, or `<host> n/a` when minutes is 0.",
       make=lambda r: {"s": [(h, r.randrange(0, 90), r.choice([0, r.randrange(1, 30)])) for h in r.sample(D.HOSTS, r.randrange(2, 5))]},
       given=lambda v: f"stats = {q(v['s'])}",
       solution='for host, f, m in stats:\n    try:\n        print(host, round(f / m, 1))\n    except ZeroDivisionError:\n        print(host, "n/a")',
       hints=["ZeroDivisionError for the 0 minutes.", "Unpack the three parts in the for line."], cases=[{"s": [("A", 5, 0), ("B", 9, 3)]}], v=3),
    Ex("9.7b", "write", "Dict fields that might be missing", "`events` is a list of dicts. Print `<user> <ip>` for each; if either key is missing print `incomplete`.",
       make=lambda r: {"e": [r.choice([{"user": D.user(r), "ip": D.ip(r)}, {"user": D.user(r)}, {"ip": D.ip(r)}, {"user": D.user(r), "ip": D.ip(r)}]) for _ in range(r.randrange(3, 6))]},
       given=lambda v: f"events = {q(v['e'])}",
       solution='for e in events:\n    try:\n        print(e["user"], e["ip"])\n    except KeyError:\n        print("incomplete")',
       hints=["A missing dict key raises KeyError.", 'try: print(e["user"], e["ip"])'], cases=[{"e": [{"user": "a", "ip": "1"}, {"user": "b"}]}], v=3),
    Ex("9.7c", "write", "parse_line()", "Write `parse_line(line)` for SSH log lines: return `(result, user, ip)` (words 3, 6 and 8). If the line has fewer than 9 words, raise `ValueError`.",
       make=lambda r: {"t": [D.auth_line(r), " ".join(D.auth_line(r).split()[:5]), "", D.auth_line(r, ok=False)]}, starter="def parse_line(line):\n    pass\n",
       solution='def parse_line(line):\n    parts = line.split()\n    if len(parts) < 9:\n        raise ValueError("short line")\n    return parts[3], parts[6], parts[8]',
       probe=lambda v: _try_calls("parse_line", v["t"]), hints=["Check the length before you index.", "return parts[3], parts[6], parts[8]"], v=3),
    Ex("9.7d", "write", "Read every file you can", "For each name in `names`, count the lines containing ` Failed `. Print `<name> <count>`, or `<name> missing`. Finish with `total <n>`.",
       make=lambda r: (lambda ns: {"names": ns, "have": {n: "\n".join(D.auth_line(r) for _ in range(r.randrange(2, 6))) + "\n" for n in r.sample(ns, 2)}})(r.sample(["a.log", "b.log", "c.log", "d.log"], 3)),
       given=lambda v: f"names = {q(v['names'])}", files=lambda v: v["have"],
       solution='total = 0\nfor name in names:\n    try:\n        with open(name, encoding="utf-8") as f:\n            n = 0\n            for line in f:\n                if " Failed " in line:\n                    n += 1\n    except FileNotFoundError:\n        print(name, "missing")\n        continue\n    print(name, n)\n    total += n\nprint("total", total)',
       hints=["A try per file; continue after printing missing.", "Add each file's count to the total."], v=3),
    Ex("9.7e", "write", "Strict CSV", "`rows` holds `user,score` lines. Stop at the **first** bad row (wrong number of parts or a non-number score): print `bad row <n>: <row>` (n from 1) and nothing else. If every row is good print the total score.",
       make=lambda r: {"x": [f"{D.user(r)},{r.randrange(1, 10)}" for _ in range(r.randrange(2, 5))] + r.choice([[], [f"{D.user(r)},x"], [D.user(r)]]) + [f"{D.user(r)},{r.randrange(1, 10)}"]},
       given=lambda v: f"rows = {q(v['x'])}",
       solution='total = 0\nfor n, row in enumerate(rows, start=1):\n    try:\n        user, score = row.split(",")\n        total += int(score)\n    except ValueError:\n        print(f"bad row {n}: {row}")\n        break\nelse:\n    print(total)',
       hints=["break out of the loop at the first bad row.", "A for loop's else: runs only when the loop wasn't broken - perfect for the total. (A found flag works too.)"],
       cases=[{"x": ["a,1", "b,2"]}, {"x": ["a,1", "b", "c,3"]}], v=3),
    Ex("9.7f", "write", "Validate then log", "Log to stdout (level INFO, format `%(levelname)s %(message)s`). `parse_port()` is given. For each value in `raw`, log info `ok <port>` for valid ports and a warning `rejected <value>` for bad ones.",
       make=lambda r: {"p": [r.choice([str(D.port(r)), "0", "telnet", str(D.port(r))]) for _ in range(r.randrange(3, 6))]},
       given=lambda v: 'def parse_port(text):\n    port = int(text)\n    if port < 1 or port > 65535:\n        raise ValueError("out of range")\n    return port\n\n' + f"raw = {q(v['p'])}",
       solution='import logging\nimport sys\n\nlogging.basicConfig(stream=sys.stdout, level=logging.INFO, format="%(levelname)s %(message)s")\nfor v in raw:\n    try:\n        p = parse_port(v)\n    except ValueError:\n        logging.warning(f"rejected {v}")\n    else:\n        logging.info(f"ok {p}")',
       hints=["try / except ValueError / else.", "logging.warning in the except, logging.info in the else."], cases=[{"p": ["22", "x"]}], v=3),
], v=3)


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
            [L1, L2, L3, L4, L5, L6, L7], P9)
