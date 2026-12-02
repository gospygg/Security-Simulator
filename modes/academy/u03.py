"""Unit 3 - Decisions: comparisons, if/elif/else, and/or/not - the logic of every detection rule."""
from .course import Ex, Lesson, Unit, q, extend
from . import data as D

# ------------------------------------------------------------------ 3.1 comparisons and booleans
L1 = Lesson("3.1", "Comparisons and True/False", """
A **comparison** asks a yes/no question and gives a **bool**: `True` or `False`.

| Operator | Asks |
|---|---|
| `==` | equal? (two `=`; one `=` is assignment) |
| `!=` | not equal? |
| `<` `>` `<=` `>=` | less / greater (or equal)? |

```python run
failed = 12
print(failed > 10)
print(failed == 12)
print("admin" != "Admin")
```

You can store the answer in a variable, and give it a name that reads like a question:

```python run
port = 3389
is_rdp = port == 3389
print(is_rdp)
```

Comparisons can be **chained**, like in math: `0 <= hour < 6` means "hour is from 0 up to (not including) 6":

```python run
hour = 3
print(0 <= hour < 6)
```

Careful with types: `"10" == 10` is `False`, because text is never equal to a number. Convert first.
""", [
    Ex("3.1a", "write", "Over the threshold?", "`failed` is a count of failed logins. Print `True` if it's 5 or more, otherwise `False`.",
       make=lambda r: {"f": r.randrange(0, 12)}, given=lambda v: f"failed = {v['f']}", solution="print(failed >= 5)",
       hints=[">= means greater than or equal.", "print(failed >= 5)"],
       cases=[{'f': 4}, {'f': 5}]),
    Ex("3.1b", "write", "Off-hours login", "`hour` is the hour of a login (0-23). Night shift starts at midnight. Print `True` if the hour is from 0 to 5 inclusive, otherwise `False` - using one chained comparison.",
       make=lambda r: {"h": r.randrange(0, 24)}, given=lambda v: f"hour = {v['h']}", solution="print(0 <= hour <= 5)",
       hints=["A chained comparison checks both ends at once.", "print(0 <= hour <= 5)"],
       cases=[{'h': 0}, {'h': 5}, {'h': 6}, {'h': 23}]),
    Ex("3.1c", "fix", "Fix the comparison", "`port` came from a config file as text. This should print `True` when it's the SSH port (22), but it always prints False. Fix it.",
       make=lambda r: {"p": r.choice(["22", "80", "22", "443"])}, given=lambda v: f"port = {q(v['p'])}", solution="print(int(port) == 22)",
       bug="print(port == 22)\n", hints=['"22" (text) is never equal to 22 (a number).', "Convert first: int(port) == 22"],
       cases=[{'p': '22'}, {'p': '80'}]),
    Ex("3.1d", "predict", "True or False?", "Type exactly what this prints.",
       make=lambda r: {"a": r.randrange(1, 20), "b": r.randrange(1, 20)},
       code=lambda v: f"a = {v['a']}\nb = {v['b']}\nprint(a > b)\nprint(a == b)\nprint(a != b)\nprint(\"5\" == 5)"),
], key=["== equal, != not equal, < > <= >=", "Comparisons give True or False (a bool)", "Chain them: 0 <= x < 6", "Text is never == a number - convert first"])

# ------------------------------------------------------------------ 3.2 if / else
L2 = Lesson("3.2", "if and else", """
`if` runs a block of code only when a condition is True. The block is the **indented** lines under it (4 spaces); the `if` line ends with
a colon:

```python run
failed = 9
if failed >= 5:
    print("ALERT: possible brute force")
    print("Escalating to tier 2")
print("Check finished")
```

The last line isn't indented, so it always runs. Indentation is how Python knows what belongs to the `if`: get it wrong and you get an
`IndentationError`, or worse, code that runs when it shouldn't.

`else` runs when the condition is False:

```python run
ext = ".exe"
if ext == ".exe":
    print("Block attachment")
else:
    print("Deliver")
```

Exactly one of the two blocks runs, never both, never neither.
""", [
    Ex("3.2a", "write", "Brute-force alert", "`failed` is set. If it's 10 or more, print `ALERT`. Then (always, not indented) print `done`.",
       make=lambda r: {"f": r.randrange(0, 20)}, given=lambda v: f"failed = {v['f']}", solution='if failed >= 10:\n    print("ALERT")\nprint("done")',
       hints=["if failed >= 10: then the print indented by 4 spaces.", 'The print("done") line has no indent, so it always runs.'],
       cases=[{'f': 9}, {'f': 10}]),
    Ex("3.2b", "write", "Allow or block", "`port` is set. If it's 23 (Telnet), print `BLOCK`, otherwise print `ALLOW`.",
       make=lambda r: {"p": r.choice([23, 22, 443, 23, 80])}, given=lambda v: f"port = {v['p']}",
       solution='if port == 23:\n    print("BLOCK")\nelse:\n    print("ALLOW")', hints=["if port == 23: ... else: ...", "Both prints are indented under their line."],
       cases=[{'p': 23}, {'p': 22}]),
    Ex("3.2c", "fix", "Fix the indentation", "This should print `Account locked` only when `attempts` is over 5, then always print `Logged`. Something's off - fix it.",
       make=lambda r: {"a": r.randrange(0, 10)}, given=lambda v: f"attempts = {v['a']}",
       solution='if attempts > 5:\n    print("Account locked")\nprint("Logged")', bug='if attempts > 5:\n    print("Account locked")\n    print("Logged")\n',
       hints=['"Logged" should always print, so it must not be inside the if block.', "Remove the indent from the last line."],
       cases=[{'a': 3}, {'a': 8}]),
    Ex("3.2d", "predict", "Which branch?", "Type exactly what this prints.",
       make=lambda r: {"s": r.randrange(0, 11)},
       code=lambda v: f"score = {v['s']}\nif score > 7:\n    print(\"high\")\nelse:\n    print(\"low\")\nprint(\"score\", score)"),
], key=["if condition: then an indented block", "else: runs when the condition is False", "Indent the block 4 spaces; unindented lines always run"])

# ------------------------------------------------------------------ 3.3 elif
L3 = Lesson("3.3", "elif: more than two choices", """
`elif` ("else if") adds more conditions. Python checks them **top to bottom** and runs the **first** one that's True, then skips the rest:

```python run
cvss = 7.8
if cvss >= 9.0:
    print("critical")
elif cvss >= 7.0:
    print("high")
elif cvss >= 4.0:
    print("medium")
else:
    print("low")
```

Order matters. Check the biggest threshold first: if `cvss >= 4.0` came first, a 9.8 would be called "medium", because that test is
True and Python never looks further.

The final `else` is optional; it catches everything nothing else matched.
""", [
    Ex("3.3a", "write", "CVSS to severity", "`cvss` is a score from 0 to 10. Print `critical` (9.0+), `high` (7.0+), `medium` (4.0+) or `low`.",
       make=lambda r: {"c": round(r.uniform(0, 10), 1)}, given=lambda v: f"cvss = {v['c']}",
       solution='if cvss >= 9.0:\n    print("critical")\nelif cvss >= 7.0:\n    print("high")\nelif cvss >= 4.0:\n    print("medium")\nelse:\n    print("low")',
       hints=["Start with the highest threshold.", "if ... elif ... elif ... else - each print indented."],
       cases=[{'c': 9.0}, {'c': 7.0}, {'c': 4.0}, {'c': 3.9}, {'c': 8.9}]),
    Ex("3.3b", "write", "Port to service", "`port` is set. Print `ssh` for 22, `rdp` for 3389, `smb` for 445, otherwise `other`.",
       make=lambda r: {"p": r.choice([22, 3389, 445, 80, 8080, 22])}, given=lambda v: f"port = {v['p']}",
       solution='if port == 22:\n    print("ssh")\nelif port == 3389:\n    print("rdp")\nelif port == 445:\n    print("smb")\nelse:\n    print("other")',
       hints=["One if, two elifs and an else.", "Compare with ==, not =."],
       cases=[{'p': 22}, {'p': 3389}, {'p': 445}, {'p': 80}]),
    Ex("3.3c", "fix", "Fix the order", "This should label login counts: `normal` (under 5), `suspicious` (5-19), `attack` (20+). Big numbers come out wrong. Fix it.",
       make=lambda r: {"n": r.randrange(0, 40)}, given=lambda v: f"n = {v['n']}",
       solution='if n >= 20:\n    print("attack")\nelif n >= 5:\n    print("suspicious")\nelse:\n    print("normal")',
       bug='if n >= 5:\n    print("suspicious")\nelif n >= 20:\n    print("attack")\nelse:\n    print("normal")\n',
       hints=["Python runs the FIRST true branch. Is n >= 20 ever reached?", "Check the bigger threshold first."],
       cases=[{'n': 25}, {'n': 10}, {'n': 2}, {'n': 20}, {'n': 5}]),
    Ex("3.3d", "mcq", "First match wins", "With `x = 15`, what does this print?\n\n```python\nif x > 5:\n    print(\"A\")\nelif x > 10:\n    print(\"B\")\nelse:\n    print(\"C\")\n```",
       options=["A", "B", "A and B", "C"], answer=0, why="x > 5 is True, so A prints and Python skips every elif and else after it - even though x > 10 is also True."),
], key=["elif adds more conditions; else catches the rest", "Python runs only the FIRST true branch", "Check the biggest threshold first"])

# ------------------------------------------------------------------ 3.4 and / or / not
L4 = Lesson("3.4", "and, or, not", """
Real detection rules combine conditions:

| Operator | True when |
|---|---|
| `a and b` | both are True |
| `a or b` | at least one is True |
| `not a` | `a` is False |

```python run
user = "admin"
hour = 2
if user == "admin" and hour < 6:
    print("Admin login at night - investigate")
```

```python run
ext = ".js"
if ext == ".exe" or ext == ".js" or ext == ".vbs":
    print("Risky attachment")
```

`not` flips True and False:

```python run
mfa = False
if not mfa:
    print("Account without MFA")
```

When mixing them, `not` goes first, then `and`, then `or`. Use brackets so you (and the next reader) don't have to remember:
`(a or b) and c`.

A common bug: `if ext == ".exe" or ".js":` is **always** True, because `".js"` on its own counts as True. Write the full comparison on
both sides of `or`.
""", [
    Ex("3.4a", "write", "Admin at night", "`user` and `hour` are set. Print `investigate` if the user is `admin` **and** the hour is before 6, otherwise `ok`.",
       make=lambda r: {"u": r.choice(["admin", D.user(r)]), "h": r.randrange(0, 24)}, given=lambda v: f"user = {q(v['u'])}\nhour = {v['h']}",
       solution='if user == "admin" and hour < 6:\n    print("investigate")\nelse:\n    print("ok")',
       hints=["Both must be true: use and.", 'if user == "admin" and hour < 6:'],
       cases=[{'u': 'admin', 'h': 2}, {'u': 'admin', 'h': 14}, {'u': 'bob', 'h': 2}]),
    Ex("3.4b", "write", "Remote access ports", "`port` is set. Print `remote access` if it's 22, 3389 **or** 5900, otherwise `other`.",
       make=lambda r: {"p": r.choice([22, 3389, 5900, 80, 443, 25])}, given=lambda v: f"port = {v['p']}",
       solution='if port == 22 or port == 3389 or port == 5900:\n    print("remote access")\nelse:\n    print("other")',
       hints=["Any one of them is enough: use or.", "Write the full comparison each time: port == 22 or port == 3389 or ..."],
       cases=[{'p': 22}, {'p': 3389}, {'p': 5900}, {'p': 443}]),
    Ex("3.4c", "fix", "Always true?", "This should print `risky` only for `.exe` or `.js` files, but it says `risky` for everything. Fix it.",
       make=lambda r: {"e": r.choice([".exe", ".pdf", ".js", ".txt", ".docx"])}, given=lambda v: f"ext = {q(v['e'])}",
       solution='if ext == ".exe" or ext == ".js":\n    print("risky")\nelse:\n    print("fine")',
       bug='if ext == ".exe" or ".js":\n    print("risky")\nelse:\n    print("fine")\n',
       hints=['".js" on its own always counts as True.', 'Write the comparison on both sides: ext == ".exe" or ext == ".js"'],
       cases=[{'e': '.exe'}, {'e': '.js'}, {'e': '.pdf'}]),
    Ex("3.4d", "write", "No MFA, has admin", "`mfa` and `is_admin` are True/False. Print `HIGH RISK` if the account is an admin **without** MFA, otherwise `ok`.",
       make=lambda r: {"m": r.random() < 0.5, "a": r.random() < 0.5}, given=lambda v: f"mfa = {v['m']}\nis_admin = {v['a']}",
       solution='if is_admin and not mfa:\n    print("HIGH RISK")\nelse:\n    print("ok")',
       hints=["not mfa is True when MFA is off.", 'if is_admin and not mfa:'],
       cases=[{'m': True, 'a': True}, {'m': False, 'a': True}, {'m': False, 'a': False}, {'m': True, 'a': False}]),
    Ex("3.4e", "predict", "Combine them", "Type exactly what this prints.",
       make=lambda r: {"a": r.random() < 0.5, "b": r.random() < 0.5},
       code=lambda v: f"a = {v['a']}\nb = {v['b']}\nprint(a and b)\nprint(a or b)\nprint(not a)"),
], key=["and = both, or = at least one, not = flip", "Write the full comparison on each side of or", "Use brackets when mixing and/or"])

# ------------------------------------------------------------------ 3.5 membership and truthiness
L5 = Lesson("3.5", "in, lists of values, and truthiness", """
Checking a value against a long list of `or`s gets old fast. Put the values in a **list** (square brackets, commas between) and use `in`:

```python run
port = 3389
if port in [22, 3389, 5900]:
    print("remote access port")
```

Lists get their own unit later; for now, `x in [a, b, c]` is a neat way to say "x is one of these".

### Truthiness

In an `if`, every value counts as True or False, not just bools. **Empty** things and **zero** count as False; everything else is True:

| Counts as False | Counts as True |
|---|---|
| `""` (empty string) | `"x"`, `" "` |
| `0`, `0.0` | any other number |
| `[]` (empty list) | `[1, 2]` |
| `None` | almost everything else |

```python run
username = ""
if not username:
    print("Missing username - reject the event")
```

`None` means "no value at all". Check for it with `is`: `if result is None:`.
""", [
    Ex("3.5a", "write", "Known-bad country", "`country` is a two-letter code. Print `flag` if it's one of `RU`, `KP`, `IR`, otherwise `ok`. Use `in` with a list.",
       make=lambda r: {"c": r.choice(D.COUNTRIES)}, given=lambda v: f"country = {q(v['c'])}",
       solution='if country in ["RU", "KP", "IR"]:\n    print("flag")\nelse:\n    print("ok")', hints=['A list: ["RU", "KP", "IR"]', "if country in [...]:"],
       cases=[{'c': 'RU'}, {'c': 'KP'}, {'c': 'IR'}, {'c': 'US'}]),
    Ex("3.5b", "write", "Reject empty fields", "`user` came from a log field and might be empty. Print `missing` if it's empty, otherwise print the user. Use truthiness (no `== \"\"`).",
       make=lambda r: {"u": r.choice(["", D.user(r), "", D.user(r)])}, given=lambda v: f"user = {q(v['u'])}",
       solution='if not user:\n    print("missing")\nelse:\n    print(user)', hints=["An empty string counts as False.", "if not user: ..."],
       cases=[{'u': ''}, {'u': 'bob'}]),
    Ex("3.5c", "write", "Admin accounts", "`user` is set. Print `privileged` if it's `admin`, `root` or `administrator` (any capitals), otherwise `standard`.",
       make=lambda r: {"u": r.choice(["Admin", "root", "ADMINISTRATOR", D.user(r), D.user(r).title()])}, given=lambda v: f"user = {q(v['u'])}",
       solution='if user.lower() in ["admin", "root", "administrator"]:\n    print("privileged")\nelse:\n    print("standard")',
       hints=["Normalize with .lower() first.", 'if user.lower() in ["admin", "root", "administrator"]:'],
       cases=[{'u': 'ROOT'}, {'u': 'Administrator'}, {'u': 'admin'}, {'u': 'maya'}]),
    Ex("3.5d", "mcq", "Truthy or falsy?", "Which of these makes `if value:` skip its block (counts as False)?",
       options=["0", '"0"', '" "', '"False"'], answer=0,
       why='0 is falsy. "0", " " and "False" are non-empty strings, so they all count as True - a classic surprise when reading data from text files.'),
], key=["x in [a, b, c] checks a value against a list", "Empty strings, 0, [] and None count as False", "Check None with is: if x is None"])

# ------------------------------------------------------------------ 3.6 nested decisions
L6 = Lesson("3.6", "Nested decisions and guard checks", """
An `if` can go inside another `if` (indent again). Use it when the second question only makes sense once the first is answered:

```python run
event = "login_failed"
count = 25
if event == "login_failed":
    if count >= 20:
        print("brute force")
    else:
        print("noise")
```

Deep nesting gets hard to read. Often you can flatten it with `and`, or with **guard checks**: handle the special cases first, then the
normal case:

```python run
user = ""
count = 30
if not user:
    print("skip: no user")
elif count >= 20:
    print(f"brute force against {user}")
else:
    print("normal")
```

This is the shape of most real detection logic: throw out bad input, check the strongest signals first, fall through to "normal".
""", [
    Ex("3.6a", "write", "Nested check", "`event` and `count` are set. If the event is `login_failed`: print `brute force` when count is 20 or more, otherwise `noise`. For any other event print `ignore`.",
       make=lambda r: {"e": r.choice(["login_failed", "login_success", "login_failed", "file_deleted"]), "c": r.randrange(0, 40)},
       given=lambda v: f"event = {q(v['e'])}\ncount = {v['c']}",
       solution='if event == "login_failed":\n    if count >= 20:\n        print("brute force")\n    else:\n        print("noise")\nelse:\n    print("ignore")',
       hints=["Outer if on the event, inner if on the count.", "The inner block is indented 8 spaces."],
       cases=[{'e': 'login_failed', 'c': 25}, {'e': 'login_failed', 'c': 3}, {'e': 'file_deleted', 'c': 30}]),
    Ex("3.6b", "write", "Guard first", "`src` is a source IP that may be empty, and `blocked` is True/False. Print `bad input` if `src` is empty; otherwise `already blocked` if blocked; otherwise `block {src}`.",
       make=lambda r: {"s": r.choice(["", D.public_ip(r), D.public_ip(r)]), "b": r.random() < 0.4}, given=lambda v: f"src = {q(v['s'])}\nblocked = {v['b']}",
       solution='if not src:\n    print("bad input")\nelif blocked:\n    print("already blocked")\nelse:\n    print(f"block {src}")',
       hints=["Check the empty input first.", "Then elif blocked, then else with an f-string."],
       cases=[{'s': '', 'b': True}, {'s': '203.0.113.9', 'b': True}, {'s': '203.0.113.9', 'b': False}]),
    Ex("3.6c", "predict", "Follow the nesting", "Type exactly what this prints.",
       make=lambda r: {"a": r.random() < 0.5, "n": r.randrange(0, 10)},
       code=lambda v: f"admin = {v['a']}\nn = {v['n']}\nif admin:\n    if n > 3:\n        print(\"alert\")\n    print(\"admin checked\")\nelse:\n    print(\"user\")\nprint(\"end\")"),
], key=["An if inside an if: indent again", "Guard checks: handle bad input first", "Flatten with and/elif when nesting gets deep"])

# ================================================================== more practice (content version 2)
extend(L1, [
    Ex("3.1e", "write", "Too big to scan?", "`size` is a file size in bytes and `limit_mb` is the scanner's limit in megabytes. Print `True` if the file is bigger than the limit, otherwise `False`.",
       make=lambda r: {"s": r.randrange(100_000, 80_000_000), "l": r.choice([10, 25, 50])}, given=lambda v: f"size = {v['s']}\nlimit_mb = {v['l']}",
       solution="print(size > limit_mb * 1024 * 1024)",
       hints=["Turn the limit into bytes first: limit_mb * 1024 * 1024.", "print(size > limit_mb * 1024 * 1024)"],
       cases=[{"s": 1000, "l": 10}, {"s": 60_000_000, "l": 25}], v=2),
    Ex("3.1f", "write", "Hash match", "`expected` is the hash the vendor published and `actual` is the hash of the file you downloaded. Print `True` if they match, otherwise `False`.",
       make=lambda r: (lambda h: {"e": h, "a": h if r.random() < 0.5 else D.sha256(r)})(D.sha256(r)),
       given=lambda v: f"expected = {q(v['e'])}\nactual = {q(v['a'])}",
       solution="print(expected == actual)",
       hints=["== compares two strings character by character.", "print(expected == actual)"],
       cases=[{"e": "ab" * 32, "a": "ab" * 32}, {"e": "ab" * 32, "a": "cd" * 32}], v=2),
    Ex("3.1g", "write", "Unusual TTL", "`ttl` is a packet's TTL. Most Linux hosts send 64. Print `True` if this TTL is anything other than 64, otherwise `False`.",
       make=lambda r: {"t": r.choice([64, 128, 64, 255, 63])}, given=lambda v: f"ttl = {v['t']}",
       solution="print(ttl != 64)",
       hints=["!= means not equal.", "print(ttl != 64)"], cases=[{"t": 64}, {"t": 128}], v=2),
])

extend(L2, [
    Ex("3.2e", "write", "Too big to email", "`size_mb` is an attachment size. If it's over 25, print `too big to email`, otherwise print `ok to send`.",
       make=lambda r: {"s": r.randrange(1, 60)}, given=lambda v: f"size_mb = {v['s']}",
       solution='if size_mb > 25:\n    print("too big to email")\nelse:\n    print("ok to send")',
       hints=["if ... : then else: - each print indented.", "Over 25 means > 25."], cases=[{"s": 25}, {"s": 26}], v=2),
    Ex("3.2f", "write", "Status line", "`status` is an HTTP status code. Print `error` if it's 400 or more, otherwise `ok`. Then, always, print `status: <code>`.",
       make=lambda r: {"s": r.choice([200, 301, 404, 500, 403, 204])}, given=lambda v: f"status = {v['s']}",
       solution='if status >= 400:\n    print("error")\nelse:\n    print("ok")\nprint("status:", status)',
       hints=["The last print isn't indented, so it runs every time.", 'print("status:", status) after the if/else.'],
       cases=[{"s": 399}, {"s": 400}], v=2),
    Ex("3.2g", "write", "Clean or not", "`failed` is a count of failed logins. If it's 0, print `clean`. Otherwise print a line like `7 failures`.",
       make=lambda r: {"f": r.choice([0, 0, 3, 7, 12])}, given=lambda v: f"failed = {v['f']}",
       solution='if failed == 0:\n    print("clean")\nelse:\n    print(failed, "failures")',
       hints=["Compare with ==.", 'print(failed, "failures") in the else.'], cases=[{"f": 0}, {"f": 1}], v=2),
])

extend(L3, [
    Ex("3.3e", "write", "Time of day", "`hour` is 0-23. Print `night` for 0-5, `day` for 6-17, and `evening` for 18-23.",
       make=lambda r: {"h": r.randrange(0, 24)}, given=lambda v: f"hour = {v['h']}",
       solution='if hour < 6:\n    print("night")\nelif hour < 18:\n    print("day")\nelse:\n    print("evening")',
       hints=["Check from the bottom up: under 6, then under 18, then everything else.", "if hour < 6: ... elif hour < 18: ... else: ..."],
       cases=[{"h": 5}, {"h": 6}, {"h": 17}, {"h": 18}], v=2),
    Ex("3.3f", "write", "HTTP status classes", "`status` is an HTTP status code. Print `success` for 200-299, `redirect` for 300-399, `client error` for 400-499 and `server error` for 500 and up.",
       make=lambda r: {"s": r.choice([200, 204, 301, 302, 401, 403, 404, 500, 503])}, given=lambda v: f"status = {v['s']}",
       solution='if status >= 500:\n    print("server error")\nelif status >= 400:\n    print("client error")\nelif status >= 300:\n    print("redirect")\nelse:\n    print("success")',
       hints=["Biggest threshold first.", "if status >= 500 ... elif status >= 400 ... elif status >= 300 ... else"],
       cases=[{"s": 200}, {"s": 300}, {"s": 400}, {"s": 500}, {"s": 299}, {"s": 499}], v=2),
    Ex("3.3g", "fix", "Fix the double label", "This should print exactly one label for a risk `score` - `high` (7+), `medium` (4+) or `low` - but high scores get two labels. Fix it.",
       make=lambda r: {"s": r.randrange(0, 11)}, given=lambda v: f"score = {v['s']}",
       solution='if score >= 7:\n    print("high")\nelif score >= 4:\n    print("medium")\nelse:\n    print("low")',
       bug='if score >= 7:\n    print("high")\nif score >= 4:\n    print("medium")\nelse:\n    print("low")\n',
       hints=["Two separate ifs are two separate decisions - both can run.", "Make the second if an elif so only one branch runs."],
       cases=[{"s": 9}, {"s": 5}, {"s": 1}], v=2),
])

extend(L4, [
    Ex("3.4f", "write", "Foreign login without MFA", "`country` is a two-letter code and `mfa` is True/False. Print `block` if the country isn't `US` **and** MFA wasn't used, otherwise `allow`.",
       make=lambda r: {"c": r.choice(["US", "US", "DE", "RU", "BR"]), "m": r.random() < 0.5}, given=lambda v: f"country = {q(v['c'])}\nmfa = {v['m']}",
       solution='if country != "US" and not mfa:\n    print("block")\nelse:\n    print("allow")',
       hints=["not mfa is True when mfa is False.", 'if country != "US" and not mfa:'],
       cases=[{"c": "US", "m": False}, {"c": "RU", "m": False}, {"c": "RU", "m": True}], v=2),
    Ex("3.4g", "write", "After hours", "`hour` is 0-23 and `weekend` is True/False. Print `after hours` if it's the weekend, or before 8, or 18 and later. Otherwise print `business hours`.",
       make=lambda r: {"h": r.randrange(0, 24), "w": r.random() < 0.3}, given=lambda v: f"hour = {v['h']}\nweekend = {v['w']}",
       solution='if weekend or hour < 8 or hour >= 18:\n    print("after hours")\nelse:\n    print("business hours")',
       hints=["Three conditions joined with or - any one makes it after hours.", "if weekend or hour < 8 or hour >= 18:"],
       cases=[{"h": 12, "w": False}, {"h": 12, "w": True}, {"h": 7, "w": False}, {"h": 18, "w": False}, {"h": 8, "w": False}], v=2),
])

extend(L5, [
    Ex("3.5e", "write", "Quarantine by extension", "`ext` is an attachment's extension like `.EXE` or `.pdf`. Print `quarantine` if it's one of `.exe`, `.js`, `.vbs`, `.ps1` (any capitals), otherwise `deliver`.",
       make=lambda r: {"e": r.choice([".exe", ".EXE", ".pdf", ".js", ".docx", ".Ps1", ".vbs", ".png"])}, given=lambda v: f"ext = {q(v['e'])}",
       solution='if ext.lower() in [".exe", ".js", ".vbs", ".ps1"]:\n    print("quarantine")\nelse:\n    print("deliver")',
       hints=["Lowercase it, then check it against a list with in.", 'if ext.lower() in [".exe", ".js", ".vbs", ".ps1"]:'],
       cases=[{"e": ".EXE"}, {"e": ".pdf"}, {"e": ".Ps1"}], v=2),
    Ex("3.5f", "write", "Notes or none", "`notes` is the analyst-notes field of a ticket and might be empty. Print `no notes` if it's empty, otherwise print the notes. Use truthiness (no `==`).",
       make=lambda r: {"n": r.choice(["", "", "Reset password, user confirmed by phone", "False positive - backup job", ""])}, given=lambda v: f"notes = {q(v['n'])}",
       solution='if not notes:\n    print("no notes")\nelse:\n    print(notes)',
       hints=["An empty string counts as False.", "if not notes:"], cases=[{"n": ""}, {"n": "checked"}], v=2),
    Ex("3.5g", "write", "Service family", "`port` is set. Print `web` for 80, 443 or 8080; `remote` for 22, 3389 or 5900; otherwise `other`. Use `in` with lists.",
       make=lambda r: {"p": r.choice([80, 443, 8080, 22, 3389, 5900, 53, 25])}, given=lambda v: f"port = {v['p']}",
       solution='if port in [80, 443, 8080]:\n    print("web")\nelif port in [22, 3389, 5900]:\n    print("remote")\nelse:\n    print("other")',
       hints=["Two lists, two checks: if ... in [...] / elif ... in [...] / else.", "if port in [80, 443, 8080]:"],
       cases=[{"p": 8080}, {"p": 5900}, {"p": 53}], v=2),
])

extend(L6, [
    Ex("3.6d", "write", "Guard the record", "`user` might be empty and `failed` is a count. Print `bad record` if the user is empty. Otherwise print `lock` when failed is 10 or more, else `ok`.",
       make=lambda r: {"u": r.choice(["", D.user(r), D.user(r)]), "f": r.randrange(0, 20)}, given=lambda v: f"user = {q(v['u'])}\nfailed = {v['f']}",
       solution='if not user:\n    print("bad record")\nelif failed >= 10:\n    print("lock")\nelse:\n    print("ok")',
       hints=["Handle the bad input first.", "if not user: ... elif failed >= 10: ... else: ..."],
       cases=[{"u": "", "f": 15}, {"u": "maya", "f": 10}, {"u": "maya", "f": 9}], v=2),
    Ex("3.6e", "write", "Protocol, then port", "`proto` is `tcp` or `udp` and `port` is set. For tcp: print `ssh` if the port is 22, otherwise `tcp other`. For anything else print `not tcp`. Use an if inside an if.",
       make=lambda r: {"p": r.choice(["tcp", "tcp", "udp"]), "n": r.choice([22, 22, 53, 443])}, given=lambda v: f"proto = {q(v['p'])}\nport = {v['n']}",
       solution='if proto == "tcp":\n    if port == 22:\n        print("ssh")\n    else:\n        print("tcp other")\nelse:\n    print("not tcp")',
       hints=["The inner if/else is indented one more level.", 'if proto == "tcp": then inside it, if port == 22: ... else: ...'],
       cases=[{"p": "tcp", "n": 22}, {"p": "tcp", "n": 443}, {"p": "udp", "n": 22}], v=2),
    Ex("3.6f", "write", "Patch priority", "`exposed` is True/False (reachable from the internet) and `cvss` is a score. If exposed: print `patch now` for a CVSS of 7.0 or more, otherwise `patch this week`. If not exposed: print `next cycle`.",
       make=lambda r: {"e": r.random() < 0.5, "c": round(r.uniform(2, 10), 1)}, given=lambda v: f"exposed = {v['e']}\ncvss = {v['c']}",
       solution='if exposed:\n    if cvss >= 7.0:\n        print("patch now")\n    else:\n        print("patch this week")\nelse:\n    print("next cycle")',
       hints=["Outer if on exposed, inner if on the score.", "if exposed: / if cvss >= 7.0: indented under it"],
       cases=[{"e": True, "c": 7.0}, {"e": True, "c": 6.9}, {"e": False, "c": 9.8}], v=2),
    Ex("3.6g", "fix", "Fix the misplaced else", "For a `tcp` connection on port 23 this should print `telnet!`; for other tcp ports, `tcp`; for anything else, `skip`. The `else` is attached to the wrong `if`. Fix it.",
       make=lambda r: {"p": r.choice(["tcp", "udp"]), "n": r.choice([23, 80])}, given=lambda v: f"proto = {q(v['p'])}\nport = {v['n']}",
       solution='if proto == "tcp":\n    if port == 23:\n        print("telnet!")\n    else:\n        print("tcp")\nelse:\n    print("skip")',
       bug='if proto == "tcp":\n    if port == 23:\n        print("telnet!")\nelse:\n    print("tcp")\n',
       hints=["Indentation decides which if an else belongs to.", "You need an else for each if - one indented, one not."],
       cases=[{"p": "tcp", "n": 23}, {"p": "tcp", "n": 80}, {"p": "udp", "n": 23}], v=2),
])

# ------------------------------------------------------------------ 3.7 unit review
L7 = Lesson("3.7", "Unit review: triage rules", """
No new reading - just reps. Each one is a small triage rule like the ones in a SIEM: compare, combine with `and` / `or`, check a list,
guard against bad input, and pick exactly one outcome.
""", [
    Ex("3.7a", "write", "Internal or external", "`ip` is an IPv4 address as text. Print `internal` if it starts with `10.` or `192.168.`, otherwise `external`.",
       make=lambda r: {"i": D.ip(r)}, given=lambda v: f"ip = {q(v['i'])}",
       solution='if ip.startswith("10.") or ip.startswith("192.168."):\n    print("internal")\nelse:\n    print("external")',
       hints=["startswith() gives True/False.", 'if ip.startswith("10.") or ip.startswith("192.168."):'],
       cases=[{"i": "10.1.2.3"}, {"i": "192.168.0.9"}, {"i": "203.0.113.7"}], v=2),
    Ex("3.7b", "write", "Document or not", "`name` is a file name that may be empty. Print `no file` if it's empty; `document` if it ends with `.pdf` or `.docx` (any capitals); otherwise `other`.",
       make=lambda r: {"n": r.choice(["", "Report.PDF", "notes.docx", "setup.exe", "photo.png"])}, given=lambda v: f"name = {q(v['n'])}",
       solution='if not name:\n    print("no file")\nelif name.lower().endswith(".pdf") or name.lower().endswith(".docx"):\n    print("document")\nelse:\n    print("other")',
       hints=["Guard first, then the real check.", "Lowercase before endswith()."],
       cases=[{"n": ""}, {"n": "Report.PDF"}, {"n": "notes.docx"}, {"n": "setup.exe"}], v=2),
    Ex("3.7c", "write", "Spray or compromise", "`failed` and `success` are login counts for one account. Print `possible compromise` if failed is over 5 **and** there was a success; `brute force attempt` if failed is over 5 with no success; otherwise `normal`.",
       make=lambda r: {"f": r.randrange(0, 15), "s": r.choice([0, 0, 1, 2])}, given=lambda v: f"failed = {v['f']}\nsuccess = {v['s']}",
       solution='if failed > 5 and success > 0:\n    print("possible compromise")\nelif failed > 5:\n    print("brute force attempt")\nelse:\n    print("normal")',
       hints=["The most specific rule goes first.", "if failed > 5 and success > 0: ... elif failed > 5: ... else: ..."],
       cases=[{"f": 6, "s": 1}, {"f": 6, "s": 0}, {"f": 5, "s": 1}], v=2),
    Ex("3.7d", "write", "Status from text", "`status` was read from a log, so it's text like `\"404\"`. Print `error` if the code is 400 or more, otherwise `ok`.",
       make=lambda r: {"s": str(r.choice([200, 302, 404, 500, 403]))}, given=lambda v: f"status = {q(v['s'])}",
       solution='if int(status) >= 400:\n    print("error")\nelse:\n    print("ok")',
       hints=["Text never compares properly with a number - convert first.", "if int(status) >= 400:"],
       cases=[{"s": "399"}, {"s": "400"}], v=2),
    Ex("3.7e", "write", "Privileged group", "`groups` is a comma-separated list of a user's groups, like `users,vpn,admins`. Print `privileged` if `admins` is one of them, otherwise `standard`.",
       make=lambda r: {"g": ",".join(r.sample(["users", "vpn", "admins", "printers", "finance", "helpdesk"], r.randrange(1, 4)))}, given=lambda v: f"groups = {q(v['g'])}",
       solution='if "admins" in groups.split(","):\n    print("privileged")\nelse:\n    print("standard")',
       hints=["Split on commas to get a list, then check the list with in.", 'if "admins" in groups.split(","):'],
       cases=[{"g": "users,admins"}, {"g": "users,vpn"}, {"g": "sysadmins"}], v=2),
    Ex("3.7f", "write", "SLA check", "`minutes` is how long a critical alert took to get a response. Print `met` if under 15, `late` if under 60, otherwise `breached`.",
       make=lambda r: {"m": r.randrange(1, 120)}, given=lambda v: f"minutes = {v['m']}",
       solution='if minutes < 15:\n    print("met")\nelif minutes < 60:\n    print("late")\nelse:\n    print("breached")',
       hints=["Smallest threshold first this time - think about which order is right.", "if minutes < 15: ... elif minutes < 60: ... else: ..."],
       cases=[{"m": 14}, {"m": 15}, {"m": 59}, {"m": 60}], v=2),
], key=["Every lesson in Unit 3 together: compare, combine, check lists, guard, pick one outcome"], v=2)


# ------------------------------------------------------------------ Unit 3 project
def _p3_make(r):
    return {"event": r.choice(["login_failed", "admin_added", "malware_detected", "login_success", "usb_inserted"]),
            "user": r.choice(["", D.user(r), "admin", D.user(r)]), "count": r.randrange(0, 60), "hour": r.randrange(0, 24),
            "country": r.choice(D.COUNTRIES)}


P3 = Ex("p3", "write", "Project: Severity classifier", """
Write the triage rule for one security event. The gray box sets `event`, `user`, `count` (how many times it happened), `hour` (0-23) and
`country` (two letters).

Decide the severity with these rules, **in this order** (the first one that matches wins):

1. `user` is empty → `INVALID`, reason `missing user`
2. `event` is `malware_detected` → `CRITICAL`, reason `malware`
3. `event` is `admin_added` and the hour is before 7 or after 19 → `HIGH`, reason `admin change off-hours`
4. `event` is `login_failed` and `count` is 20 or more → `HIGH`, reason `brute force`
5. `country` is `RU`, `KP` or `IR` → `MEDIUM`, reason `risky country`
6. anything else → `LOW`, reason `normal`

Then print exactly two lines:

```
Severity: HIGH
Reason: brute force (login_failed by alice)
```

(For INVALID, the second line still shows the event and an empty user: `Reason: missing user (login_failed by )`.)
""", make=_p3_make,
       given=lambda v: f"event = {q(v['event'])}\nuser = {q(v['user'])}\ncount = {v['count']}\nhour = {v['hour']}\ncountry = {q(v['country'])}",
       solution='if not user:\n    sev, why = "INVALID", "missing user"\nelif event == "malware_detected":\n    sev, why = "CRITICAL", "malware"\n'
                'elif event == "admin_added" and (hour < 7 or hour > 19):\n    sev, why = "HIGH", "admin change off-hours"\n'
                'elif event == "login_failed" and count >= 20:\n    sev, why = "HIGH", "brute force"\n'
                'elif country in ["RU", "KP", "IR"]:\n    sev, why = "MEDIUM", "risky country"\nelse:\n    sev, why = "LOW", "normal"\n'
                'print(f"Severity: {sev}")\nprint(f"Reason: {why} ({event} by {user})")',
       steps=["Start with the guard: empty user", "One elif per rule, in the order given", "Rule 3 needs and plus brackets around the or",
              "Store the severity and reason in variables in each branch", "Print the two lines once, at the end, with f-strings"],
       hints=["Set two variables in each branch, e.g. sev = \"HIGH\" and why = \"brute force\", then print once at the end.",
              "Rule 3: event == \"admin_added\" and (hour < 7 or hour > 19)", "Rule 5: country in [\"RU\", \"KP\", \"IR\"]"], project=True, cases=[{'user': '', 'event': 'malware_detected'}, {'user': 'bob', 'event': 'malware_detected'}, {'user': 'bob', 'event': 'admin_added', 'hour': 3, 'country': 'US'}, {'user': 'bob', 'event': 'admin_added', 'hour': 12, 'country': 'US'}, {'user': 'bob', 'event': 'admin_added', 'hour': 21, 'country': 'RU'}, {'user': 'bob', 'event': 'login_failed', 'count': 25, 'country': 'US'}, {'user': 'bob', 'event': 'login_failed', 'count': 3, 'country': 'KP'}, {'user': 'bob', 'event': 'login_success', 'count': 3, 'country': 'US'}])

QUIZ = [
    Ex("q3a", "mcq", "Spot the bug", 'A rule should fire for `.exe` and `.scr` files. Which line is wrong?',
       options=['if ext == ".exe" or ".scr":', 'if ext == ".exe" or ext == ".scr":', 'if ext in [".exe", ".scr"]:', 'if ext in (".exe", ".scr"):'], answer=0,
       why='".scr" on its own is a non-empty string, so it always counts as True - the rule fires for every file.'),
]

UNIT = Unit(3, "Decisions", "Comparisons, if / elif / else, and / or / not - the logic behind every detection rule and triage decision.",
            [L1, L2, L3, L4, L5, L6, L7], P3, QUIZ)
