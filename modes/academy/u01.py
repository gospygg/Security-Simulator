"""Unit 1 - First steps: print, comments, reading errors, variables, numbers, types."""
from .course import Ex, Lesson, Unit, q, extend
from . import data as D

# ------------------------------------------------------------------ 1.1 print()
L1 = Lesson("1.1", "Your first script: print()", """
A **script** is a text file of instructions that Python runs from top to bottom, one line at a time. Security analysts write scripts to do
boring, repetitive work for them: read thousands of log lines, count failed logins, pull out every IP address, write a report.

The first instruction everyone learns is `print()`. It writes text to the screen (the **output**).

```python run
print("ALERT: 5 failed logins for admin")
print("Host: WS-0142")
```

The text inside the quotes is a **string**: Python treats it as plain text and prints it exactly as written. Each `print()` writes one line.

You can give `print()` several things separated by commas. It puts a space between them:

```python run
print("Failed logins:", 5)
print("Source:", "203.0.113.7", "port", 22)
```

Notice `5` and `22` have no quotes. They're **numbers**, not text. More on that in lesson 1.4.

An empty `print()` prints a blank line, which is handy for spacing out a report:

```python run
print("=== Daily report ===")
print()
print("All systems normal")
```

Press **▶ Run** on any example to run it. You can change the code first and run it again: nothing breaks, it's your sandbox.
""", [
    Ex("1.1a", "write", "Print an alert", "Print exactly this line:\n\n`ALERT: Brute force detected`",
       solution='print("ALERT: Brute force detected")',
       hints=["Use print() with the text inside quotes.", 'print("...") - copy the text exactly, including the colon and capital letters.']),
    Ex("1.1b", "write", "Two-line ticket header", "Print these two lines, exactly:\n\n```\nTicket: INC-4471\nPriority: High\n```",
       solution='print("Ticket: INC-4471")\nprint("Priority: High")',
       hints=["Each print() writes one line, so you need two of them.", 'print("Ticket: INC-4471") then a second print() for the priority.']),
    Ex("1.1c", "write", "Print with commas", lambda v: f"The variables `host` and `count` are already set for you (in the gray box). Use **one** `print()` with commas to print:\n\n`{v['host']} had {v['count']} alerts`\n\n(Use the variables - don't type the host name or the number yourself. The game also checks your code with different data.)",
       make=lambda r: {"host": D.host(r), "count": r.randrange(2, 40)},
       given=lambda v: f"host = {q(v['host'])}\ncount = {v['count']}",
       solution='print(host, "had", count, "alerts")',
       hints=["print() can take several items separated by commas, and puts one space between each.", 'print(host, "had", count, "alerts")']),
    Ex("1.1d", "predict", "What does it print?", "Type exactly what this code prints, one line per line of output.",
       code='print("Scan started")\nprint()\nprint("Open ports:", 3)'),
], key=["print(\"text\") writes a line of output", "print(a, b, c) puts a space between items", "print() on its own writes a blank line"])

# ------------------------------------------------------------------ 1.2 comments and errors
L2 = Lesson("1.2", "Comments and reading errors", """
A **comment** starts with `#`. Python ignores everything from the `#` to the end of the line. Comments explain *why* the code does
something, for the next person who reads it (often you, six months later).

```python run
# Daily check of the VPN gateway
print("VPN-GW1: up")   # a comment can also go at the end of a line
```

### Errors are normal

Everyone's code breaks. What matters is reading the error message. Python stops at the first problem and prints a **traceback**: where it
went wrong and what kind of error it was. Read it from the **bottom up**:

```python run
print("Checking host")
print(hostname)
```

The last line says `NameError: name 'hostname' is not defined`: Python doesn't know any `hostname`. The line above it says which line of
the file failed (`line 2`).

Common errors you'll meet:

| Error | Usually means |
|---|---|
| `SyntaxError` | Python can't even read the line: a missing quote, bracket or colon |
| `NameError` | A name was misspelled, or used before it was created |
| `TypeError` | Two things that don't go together, like text + a number |
| `IndentationError` | The spaces at the start of a line are wrong |

```python run
print("Missing the closing quote)
```
""", [
    Ex("1.2a", "fix", "Fix the quote", "This script should print `Firewall rule added` but it crashes. Fix it.",
       solution='print("Firewall rule added")', bug='print("Firewall rule added)\n',
       hints=["Read the error: it's a SyntaxError, so something is missing.", "Every string needs a quote at the start AND at the end."]),
    Ex("1.2b", "fix", "Fix the NameError", "This should print the user being locked out, but crashes with a NameError. Fix it.",
       make=lambda r: {"user": D.user(r)}, given=lambda v: f"username = {q(v['user'])}",
       solution='print("Locking account:", username)', bug='print("Locking account:", usernme)\n',
       hints=["NameError means Python doesn't know that name. Compare it to the name in the gray box.", "It's a typo: usernme vs username."]),
    Ex("1.2c", "mcq", "Read the traceback", "A script crashes with this traceback. What went wrong?\n\n```\nTraceback (most recent call last):\n  File \"main.py\", line 3, in <module>\n    print(\"Port:\", prot)\nNameError: name 'prot' is not defined\n```",
       options=["Line 3 uses a name that was never created - probably a typo of `port`", "The print() on line 3 is missing a closing quote",
                "Python can't add text and a number on line 3", "Line 3 is indented wrongly"], answer=0,
       why="Read the last line first: NameError means an unknown name. 'prot' is almost certainly a typo for 'port'. The line number tells you where."),
    Ex("1.2d", "write", "Comment your code", "Write a script that prints `Backup complete`, with a comment line above it that explains what the script is for (any text you like).",
       solution='# Tells the team the nightly backup finished\nprint("Backup complete")',
       hints=["A comment starts with #.", '# your note here, then on the next line print("Backup complete")']),
], key=["# starts a comment - Python ignores it", "Read a traceback from the bottom: error type, then the line number",
        "SyntaxError = can't read the line; NameError = unknown name; TypeError = wrong kinds of thing together"])

# ------------------------------------------------------------------ 1.3 variables
L3 = Lesson("1.3", "Variables", """
A **variable** is a name that holds a value. You create one with `=`:

```python run
analyst = "maya"
failed_logins = 7
print(analyst, "is reviewing", failed_logins, "failed logins")
```

Read `=` as "store this value under this name", not "equals". The name goes on the left, the value on the right.

You can change a variable later; the new value replaces the old one:

```python run
status = "investigating"
print(status)
status = "contained"
print(status)
```

You can also build one variable from another, including itself:

```python run
alerts = 10
alerts = alerts + 3      # take the old value, add 3, store it back
print(alerts)
```

**Naming rules:** letters, digits and `_`, not starting with a digit, no spaces. Python cares about capitals (`Host` and `host` are
different). The convention is lowercase with underscores: `source_ip`, `failed_count`. Pick names that say what the value *is*.
""", [
    Ex("1.3a", "write", "Store and print", "Create a variable called `source_ip` holding the text `203.0.113.45`, then print it.",
       solution='source_ip = "203.0.113.45"\nprint(source_ip)',
       hints=['source_ip = "203.0.113.45" (with quotes - it\'s text)', "Then print(source_ip)."]),
    Ex("1.3b", "write", "Update a counter", "`count` is already set (gray box). Add 1 to it, store the result back in `count`, then print `count`.",
       make=lambda r: {"n": r.randrange(1, 50)}, given=lambda v: f"count = {v['n']}",
       solution="count = count + 1\nprint(count)",
       hints=["count = count + 1 takes the old value, adds 1 and stores it back.", "Then print(count)."]),
    Ex("1.3c", "write", "Swap the status", "`status` starts as `\"open\"`. Change it to `\"closed\"`, then print `Ticket is closed` using the variable (print(\"Ticket is\", status)).",
       given='status = "open"', solution='status = "closed"\nprint("Ticket is", status)',
       hints=['Assign a new value: status = "closed"', 'print("Ticket is", status)']),
    Ex("1.3d", "predict", "Follow the variable", "Type exactly what this prints.",
       make=lambda r: {"a": r.randrange(2, 9), "b": r.randrange(2, 9)},
       code=lambda v: f"blocked = {v['a']}\nblocked = blocked + {v['b']}\nprint(\"Blocked:\", blocked)"),
], key=["name = value stores a value", "Assigning again replaces the old value", "x = x + 1 updates x from its old value",
        "Names: lowercase_with_underscores, can't start with a digit"])
# ------------------------------------------------------------------ 1.4 numbers
L4 = Lesson("1.4", "Numbers and math", """
Python has two everyday kinds of number: **int** (whole numbers like `22` or `-3`) and **float** (numbers with a decimal point like `2.5`).

| Operator | Does | Example | Result |
|---|---|---|---|
| `+` `-` `*` | add, subtract, multiply | `4 * 60` | `240` |
| `/` | divide (always gives a float) | `7 / 2` | `3.5` |
| `//` | divide and drop the remainder | `7 // 2` | `3` |
| `%` | the remainder (modulo) | `7 % 2` | `1` |
| `**` | power | `2 ** 10` | `1024` |

```python run
failed = 180
minutes = 15
print("Failures per minute:", failed / minutes)
print("Full hours in 200 minutes:", 200 // 60, "and", 200 % 60, "minutes left")
```

`round(x, n)` rounds to n decimal places:

```python run
bytes_sent = 7340032
print("MB sent:", round(bytes_sent / 1024 / 1024, 2))
```

Python follows normal math order: `*` and `/` before `+` and `-`. Use brackets to make it obvious: `(a + b) / 2`.
""", [
    Ex("1.4a", "write", "Failures per minute", "`failed` and `minutes` are set. Print the failures per minute, rounded to 1 decimal place (just the number).",
       make=lambda r: {"f": r.randrange(20, 400), "m": r.randrange(3, 30)}, given=lambda v: f"failed = {v['f']}\nminutes = {v['m']}",
       solution="print(round(failed / minutes, 1))",
       hints=["Divide failed by minutes with /.", "Wrap it in round(..., 1), then print it."]),
    Ex("1.4b", "write", "Bytes to megabytes", "`size` is a file size in bytes. Print its size in megabytes (divide by 1024 twice), rounded to 2 decimal places.",
       make=lambda r: {"s": r.randrange(200_000, 90_000_000)}, given=lambda v: f"size = {v['s']}",
       solution="print(round(size / 1024 / 1024, 2))",
       hints=["1 MB = 1024 * 1024 bytes.", "print(round(size / 1024 / 1024, 2))"]),
    Ex("1.4c", "write", "Hours and minutes", "`total` is a number of minutes an incident lasted. Print it as hours and minutes like this:\n\n`3 h 25 min`",
       make=lambda r: {"t": r.randrange(61, 900)}, given=lambda v: f"total = {v['t']}",
       solution='print(total // 60, "h", total % 60, "min")',
       hints=["// gives the whole hours, % gives the minutes left over.", 'print(total // 60, "h", total % 60, "min")']),
    Ex("1.4d", "predict", "Predict the math", "Type exactly what this prints.",
       make=lambda r: {"a": r.randrange(10, 60), "b": r.choice([3, 4, 6, 7])},
       code=lambda v: f"a = {v['a']}\nb = {v['b']}\nprint(a // b)\nprint(a % b)\nprint(a / 2)"),
], key=["int = whole number, float = decimal", "/ always gives a float; // drops the remainder; % is the remainder", "round(x, n) rounds to n places"])

# ------------------------------------------------------------------ 1.5 types
L5 = Lesson("1.5", "Types and converting between them", """
Every value has a **type**. `type()` tells you which:

```python run
print(type("22"))
print(type(22))
print(type(22.0))
print(type(True))
```

`"22"` (in quotes) is a **str** (text), `22` is an **int**. They look alike but behave differently. Data you read from files, logs or
users always arrives as **text**, so converting is something you'll do constantly:

| Function | Turns into | Example |
|---|---|---|
| `int("443")` | int | `443` |
| `float("2.5")` | float | `2.5` |
| `str(8080)` | str | `"8080"` |

Mixing text and numbers with `+` is a `TypeError`:

```python run
port = "8080"
print(port + 1)
```

Convert first, then do the math:

```python run
port = "8080"
print(int(port) + 1)
```

The other way round: to glue a number onto text with `+`, convert the number with `str()`:

```python run
count = 3
print("Hosts affected: " + str(count))
```

**bool** is the fourth basic type: `True` or `False`. You'll use it a lot in Unit 3.
""", [
    Ex("1.5a", "fix", "Fix the TypeError", "`port` came out of a log line, so it's text. This should print the next port number up, but crashes. Fix it.",
       make=lambda r: {"p": r.choice([22, 80, 443, 3389, 8080])}, given=lambda v: f'port = "{v["p"]}"',
       solution="print(int(port) + 1)", bug="print(port + 1)\n",
       hints=["Text + number is a TypeError. Convert the text to a number first.", "int(port) + 1"]),
    Ex("1.5b", "write", "Add up text numbers", "`a` and `b` are counts read from two log files, so they're strings. Print their total as a number.",
       make=lambda r: {"a": r.randrange(1, 500), "b": r.randrange(1, 500)}, given=lambda v: f'a = "{v["a"]}"\nb = "{v["b"]}"',
       solution="print(int(a) + int(b))",
       hints=['"5" + "7" glues text together ("57"). Convert each one with int() first.', "print(int(a) + int(b))"]),
    Ex("1.5c", "write", "Build a message with +", "`n` is a number of quarantined files. Using `+` (not commas), print:\n\n`Quarantined: N files` (with the real number in place of N)",
       make=lambda r: {"n": r.randrange(1, 30)}, given=lambda v: f"n = {v['n']}",
       solution='print("Quarantined: " + str(n) + " files")',
       hints=["+ only joins text to text, so convert n with str().", 'Mind the spaces: "Quarantined: " + str(n) + " files"']),
    Ex("1.5d", "mcq", "Which type?", 'A script reads the line `port=443` from a config file and does `value = line.split("=")[1]`. What type is `value`?',
       options=["str", "int", "float", "bool"], answer=0,
       why="Data from files, logs and users always arrives as text (str), even when it looks like a number. You'd need int(value) to do math with it."),
], key=["type(x) shows the type", "str = text, int = whole number, float = decimal, bool = True/False",
        "int(), float(), str() convert", "Text + number with + is a TypeError - convert first"])

# ================================================================== more practice (content version 2): at least 5 coding exercises a lesson
extend(L1, [
    Ex("1.1e", "write", "Shift report banner", "Print these three lines exactly - the middle one is an empty line:\n\n```\n=== SOC SHIFT REPORT ===\n\nNo open incidents\n```",
       solution='print("=== SOC SHIFT REPORT ===")\nprint()\nprint("No open incidents")',
       hints=["An empty print() prints a blank line.", "Three print() calls: the banner, an empty one, then the last line."], v=2),
    Ex("1.1f", "write", "Who's on shift", "`analyst` and `shift` are set (gray box). With **one** `print()` and commas, print a line like:\n\n`Analyst: maya Shift: night`",
       make=lambda r: {"a": D.user(r), "s": r.choice(["day", "swing", "night"])}, given=lambda v: f"analyst = {q(v['a'])}\nshift = {q(v['s'])}",
       solution='print("Analyst:", analyst, "Shift:", shift)',
       hints=["print() puts a space between the things you separate with commas.", 'print("Analyst:", analyst, "Shift:", shift)'], v=2),
    Ex("1.1g", "write", "Host, gap, address", "`host` and `ip` are set. Print the host, then an empty line, then the IP address.",
       make=lambda r: {"h": D.host(r), "i": D.private_ip(r)}, given=lambda v: f"host = {q(v['h'])}\nip = {q(v['i'])}",
       solution="print(host)\nprint()\nprint(ip)",
       hints=["Three print() calls.", "The middle one is print() with nothing inside."], v=2),
])

extend(L2, [
    Ex("1.2e", "fix", "Fix the bracket", "This should print `Scan started` but Python won't even run it. Fix it.",
       solution='print("Scan started")', bug='print("Scan started"\n',
       hints=["Read the SyntaxError: what's missing at the end of the line?", "Every ( needs a matching )."], v=2),
    Ex("1.2f", "fix", "Fix the misspelling", "This should print the host being isolated, but crashes. Fix it.",
       make=lambda r: {"h": D.host(r)}, given=lambda v: f"host = {q(v['h'])}",
       solution='print("Isolating", host)', bug='prnt("Isolating", host)\n',
       hints=["A NameError means Python doesn't know that name. Look at the spelling.", "print, not prnt."], v=2),
    Ex("1.2g", "fix", "Silence the debug line", "This script leaks a secret token in a debug line. Turn that line into a **comment** (don't delete it - a teammate wants to see it), so the script prints only the other two lines.",
       solution='print("Starting scan")\n# print("DEBUG: token=abc123")\nprint("Scan finished")',
       bug='print("Starting scan")\nprint("DEBUG: token=abc123")\nprint("Scan finished")\n',
       hints=["Python ignores everything after a # on a line.", "Put # at the start of the DEBUG line."], v=2),
])

extend(L3, [
    Ex("1.3e", "write", "Who logged in where", "`user` and `host` are set. Print a line like `maya logged in to WS-0142`.",
       make=lambda r: {"u": D.user(r), "h": D.host(r)}, given=lambda v: f"user = {q(v['u'])}\nhost = {q(v['h'])}",
       solution='print(user, "logged in to", host)',
       hints=["Use the variables, not the values you can see.", 'print(user, "logged in to", host)'], v=2),
    Ex("1.3f", "write", "Track the move", "A server moved. `old_ip` is set. Create `new_ip` holding the text `10.0.5.20`, then print a line like:\n\n`Moved from 10.0.1.7 to 10.0.5.20`",
       make=lambda r: {"o": D.private_ip(r)}, given=lambda v: f"old_ip = {q(v['o'])}",
       solution='new_ip = "10.0.5.20"\nprint("Moved from", old_ip, "to", new_ip)',
       hints=['new_ip = "10.0.5.20" (in quotes, because it is text).', 'print("Moved from", old_ip, "to", new_ip)'], v=2),
    Ex("1.3g", "write", "Adjust the alert count", "`count` is set. 5 new alerts arrive: add them to `count`. Then 2 turn out to be false positives: take them away. Print `count`.",
       make=lambda r: {"c": r.randrange(0, 40)}, given=lambda v: f"count = {v['c']}",
       solution="count = count + 5\ncount = count - 2\nprint(count)",
       hints=["count = count + 5 updates the variable.", "Then count = count - 2, then print(count)."], v=2),
])

extend(L4, [
    Ex("1.4e", "write", "Share out the alerts", "`alerts` are split evenly between `analysts`. Print how many each analyst gets (whole alerts only), then on the next line how many are left over.",
       make=lambda r: {"a": r.randrange(20, 200), "n": r.choice([3, 4, 6, 7])}, given=lambda v: f"alerts = {v['a']}\nanalysts = {v['n']}",
       solution="print(alerts // analysts)\nprint(alerts % analysts)",
       hints=["// divides and drops the remainder; % gives the remainder.", "Two print() calls."], v=2),
    Ex("1.4f", "write", "Minutes and seconds", "`seconds` is how long a scan took. Print it like `4 min 17 s`.",
       make=lambda r: {"s": r.randrange(61, 3500)}, given=lambda v: f"seconds = {v['s']}",
       solution='print(seconds // 60, "min", seconds % 60, "s")',
       hints=["60 seconds in a minute: // for the minutes, % for the seconds left.", 'print(seconds // 60, "min", seconds % 60, "s")'], v=2),
    Ex("1.4g", "write", "Block rate", "`blocked` of `total` connections were blocked by the firewall. Print the percentage blocked, rounded to 1 decimal place (just the number).",
       make=lambda r: (lambda t: {"t": t, "b": r.randrange(1, t)})(r.randrange(50, 5000)), given=lambda v: f"blocked = {v['b']}\ntotal = {v['t']}",
       solution="print(round(blocked / total * 100, 1))",
       hints=["Percentage = part / whole * 100.", "print(round(blocked / total * 100, 1))"], v=2),
])

extend(L5, [
    Ex("1.5e", "write", "Double the TTL", "`ttl` came from a packet capture as text. Print it doubled, as a number.",
       make=lambda r: {"t": r.choice([32, 64, 128, 255])}, given=lambda v: f'ttl = "{v["t"]}"',
       solution="print(int(ttl) * 2)",
       hints=['"64" * 2 would repeat the text: "6464". Convert first.', "print(int(ttl) * 2)"], v=2),
    Ex("1.5f", "write", "Bump the risk score", "`score` was read from a report, so it's text like `\"6.5\"`. Add 1.5 to it and print the result.",
       make=lambda r: {"s": round(r.uniform(1, 8), 1)}, given=lambda v: f'score = "{v["s"]}"',
       solution="print(float(score) + 1.5)",
       hints=["It has a decimal point, so int() won't do - use float().", "print(float(score) + 1.5)"], v=2),
    Ex("1.5g", "write", "Host and port", "`host` is text and `port` is a number. Using `+`, print them joined by a colon, like `SRV-WEB01:8443`.",
       make=lambda r: {"h": D.host(r), "p": r.choice([22, 443, 3389, 8080, 8443])}, given=lambda v: f"host = {q(v['h'])}\nport = {v['p']}",
       solution='print(host + ":" + str(port))',
       hints=["+ joins text only, so the port needs str().", 'print(host + ":" + str(port))'], v=2),
])

# ------------------------------------------------------------------ 1.6 unit review: reps on everything in Unit 1
L6 = Lesson("1.6", "Unit review: put it all together", """
No new reading here - just reps. Each exercise mixes things from this unit: `print()`, variables, math and converting types.
If one stumps you, the lesson it comes from is in the cheat sheet, and the mentor can walk you through it.
""", [
    Ex("1.6a", "write", "Failure summary", "`user`, `failed` and `minutes` are set. Print a line like `maya had 42 failures in 6 minutes`.",
       make=lambda r: {"u": D.user(r), "f": r.randrange(5, 300), "m": r.randrange(2, 30)},
       given=lambda v: f"user = {q(v['u'])}\nfailed = {v['f']}\nminutes = {v['m']}",
       solution='print(user, "had", failed, "failures in", minutes, "minutes")',
       hints=["print() with commas puts the spaces in for you.", 'print(user, "had", failed, "failures in", minutes, "minutes")'], v=2),
    Ex("1.6b", "write", "Kilobytes", "`size` is a log file's size in bytes. Print its size in kilobytes (1024 bytes each), rounded to 1 decimal place.",
       make=lambda r: {"s": r.randrange(2_000, 9_000_000)}, given=lambda v: f"size = {v['s']}",
       solution="print(round(size / 1024, 1))",
       hints=["Divide by 1024.", "print(round(size / 1024, 1))"], v=2),
    Ex("1.6c", "write", "Old count plus new", "`old` was read from yesterday's report, so it's text. `new` is today's count (a number). Print the total.",
       make=lambda r: {"o": r.randrange(0, 900), "n": r.randrange(0, 900)}, given=lambda v: f'old = "{v["o"]}"\nnew = {v["n"]}',
       solution="print(int(old) + new)",
       hints=["Only one of them needs converting.", "print(int(old) + new)"], v=2),
    Ex("1.6d", "write", "Hit rate with a percent sign", "`hits` of `total` signatures matched. Using `+`, print the hit rate rounded to 1 decimal place with a `%` straight after it, like `12.5%`.",
       make=lambda r: (lambda t: {"t": t, "h": r.randrange(1, t)})(r.randrange(40, 2000)), given=lambda v: f"hits = {v['h']}\ntotal = {v['t']}",
       solution='print(str(round(hits / total * 100, 1)) + "%")',
       hints=["Work out the number, round it, then str() it so + can join the %.", 'print(str(round(hits / total * 100, 1)) + "%")'], v=2),
    Ex("1.6e", "write", "Incident length", "`seconds` is how long an incident lasted. Print it as hours, minutes and seconds, like `2 h 5 m 9 s`.",
       make=lambda r: {"s": r.randrange(3700, 40000)}, given=lambda v: f"seconds = {v['s']}",
       solution='print(seconds // 3600, "h", seconds % 3600 // 60, "m", seconds % 60, "s")',
       hints=["3600 seconds in an hour. What's left after the hours (% 3600) holds the minutes.", 'print(seconds // 3600, "h", seconds % 3600 // 60, "m", seconds % 60, "s")'], v=2),
    Ex("1.6f", "write", "Events per second", "`events` were logged in `seconds`. Print the events per second, rounded to 2 decimal places, after the label `EPS:`.",
       make=lambda r: {"e": r.randrange(1000, 900000), "s": r.randrange(60, 7200)}, given=lambda v: f"events = {v['e']}\nseconds = {v['s']}",
       solution='print("EPS:", round(events / seconds, 2))',
       hints=["Divide, round to 2 places.", 'print("EPS:", round(events / seconds, 2))'], v=2),
], key=["Every lesson in Unit 1 together: print, variables, math, types"], v=2)


# ------------------------------------------------------------------ Unit 1 project
def _p1_make(r):
    return {"host": D.host(r), "user": D.user(r), "failed": r.randrange(12, 300), "minutes": r.randrange(2, 20), "src": D.public_ip(r)}


P1 = Ex("p1", "write", "Project: Alert card printer", """
The SOC wants a quick alert card printed for each brute-force alert. The alert's data is in the gray box: `host`, `user`, `failed`
(failed logins), `minutes` (over how long) and `src` (the source IP).

Print the card **exactly** like this (with the real values):

```
=== ALERT CARD ===
Host: WS-0142
User: alice
Source: 203.0.113.9
Failed logins: 120 in 10 minutes
Rate: 12.0 per minute

Action: Investigate
```
""", make=_p1_make,
       given=lambda v: f"host = {q(v['host'])}\nuser = {q(v['user'])}\nfailed = {v['failed']}\nminutes = {v['minutes']}\nsrc = {q(v['src'])}",
       solution='print("=== ALERT CARD ===")\nprint("Host:", host)\nprint("User:", user)\nprint("Source:", src)\n'
                'print("Failed logins:", failed, "in", minutes, "minutes")\nprint("Rate:", round(failed / minutes, 1), "per minute")\nprint()\nprint("Action: Investigate")',
       steps=["Print the title line", "Print Host, User and Source using the variables", "Print the failed logins line", "Work out the rate, rounded to 1 decimal place",
              "A blank line, then the Action line"],
       hints=["Use one print() per line, with commas between labels and variables.", "Rate is failed / minutes, rounded with round(..., 1).",
              "An empty print() makes the blank line."], project=True)

UNIT = Unit(1, "First steps", "Print, comments, reading errors, variables, numbers and types - the building blocks of every script.",
            [L1, L2, L3, L4, L5, L6], P1)
