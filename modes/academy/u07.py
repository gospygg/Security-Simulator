"""Unit 7 - Functions: package logic into reusable, testable pieces (validators, parsers, classifiers)."""
from .course import Ex, Lesson, Unit, q, extend
from . import data as D


def _calls(fn, args):
    """Hidden test code: call the player's function with each value and print what it returns."""
    return "\n".join(f"print(repr({fn}({', '.join(repr(a) for a in (x if isinstance(x, tuple) else (x,)))})))" for x in args)


# ------------------------------------------------------------------ 7.1 def and return
L1 = Lesson("7.1", "Defining functions", """
A **function** is a named block of code you can run whenever you want, as often as you want. You've been *calling* functions all along
(`print()`, `len()`, `sorted()`). Now you'll write your own with `def`:

```python run
def banner():
    print("=" * 20)
    print("SECURITY REPORT")
    print("=" * 20)

banner()
banner()
```

Defining a function doesn't run it - calling it (`banner()`) does.

Most functions take **parameters** (inputs) and **return** a result:

```python run
def defang(url):
    return url.replace("http", "hxxp").replace(".", "[.]")

safe = defang("https://evil.test/login")
print(safe)
print(defang("http://x.test"))
```

**return vs print:** `print` shows something on the screen; `return` hands a value back to the code that called the function, so it can
store it, compare it or print it. A function without `return` gives back `None`. Functions that compute things should almost always
**return**, not print - then they're reusable.

In the exercises, the game calls **your function** with test values and prints what it returns - so name it exactly as asked.
""", [
    Ex("7.1a", "write", "A defang function", "Write a function `defang(text)` that returns `text` with every `.` replaced by `[.]`. (Don't print inside it - return.)",
       make=lambda r: {"t": [D.public_ip(r), D.domain(r), D.url(r)]}, starter="def defang(text):\n    # return the defanged text\n    pass\n",
       solution='def defang(text):\n    return text.replace(".", "[.]")', probe=lambda v: _calls("defang", v["t"]),
       hints=["Inside the function: return text.replace(...).", "return text.replace(\".\", \"[.]\")"]),
    Ex("7.1b", "write", "Kilobytes", "Write `to_kb(n)` that returns `n` bytes as kilobytes (divide by 1024), rounded to 2 decimal places.",
       make=lambda r: {"t": [r.randrange(1, 9_000_000) for _ in range(3)]}, starter="def to_kb(n):\n    pass\n",
       solution="def to_kb(n):\n    return round(n / 1024, 2)", probe=lambda v: _calls("to_kb", v["t"]), hints=["return round(..., 2)", "return round(n / 1024, 2)"]),
    Ex("7.1c", "fix", "Print isn't return", "`shout(word)` should return the word in capitals with `!` on the end, but the test shows `None`. Fix it.",
       make=lambda r: {"t": D.users(r, 3)}, solution='def shout(word):\n    return word.upper() + "!"', bug='def shout(word):\n    print(word.upper() + "!")\n',
       probe=lambda v: _calls("shout", v["t"]), hints=["print() shows the value but the function still gives back None.", "Use return instead of print."]),
    Ex("7.1d", "predict", "Call it", "Type exactly what this prints.",
       make=lambda r: {"a": r.randrange(2, 9), "b": r.randrange(2, 9)},
       code=lambda v: f"def double(x):\n    return x * 2\n\ndef show(x):\n    print(\"value\", x)\n\nprint(double({v['a']}))\nr = show({v['b']})\nprint(r)"),
], key=["def name(params): then an indented body", "return hands a value back; print only shows it", "No return = the function gives back None"])

# ------------------------------------------------------------------ 7.2 parameters and defaults
L2 = Lesson("7.2", "Parameters and default values", """
A function can take several parameters, separated by commas. When you call it, the values (**arguments**) fill them in order:

```python run
def alert(host, count):
    return f"{host}: {count} alerts"

print(alert("WS-0142", 7))
```

You can also pass them **by name**, in any order - clearer when there are several:

```python run
def alert(host, count):
    return f"{host}: {count} alerts"

print(alert(count=3, host="SRV-DC01"))
```

A **default value** makes a parameter optional:

```python run
def is_brute_force(failures, threshold=10):
    return failures >= threshold

print(is_brute_force(12))       # uses threshold=10
print(is_brute_force(12, 20))   # threshold=20
```

Parameters with defaults go after the ones without.
""", [
    Ex("7.2a", "write", "Format an alert", "Write `fmt_alert(host, user, n)` that returns the string `[<host>] <user> - <n> events`.",
       make=lambda r: {"t": [(D.host(r), D.user(r), r.randrange(1, 99)) for _ in range(3)]}, starter="def fmt_alert(host, user, n):\n    pass\n",
       solution='def fmt_alert(host, user, n):\n    return f"[{host}] {user} - {n} events"', probe=lambda v: _calls("fmt_alert", v["t"]),
       hints=["Return an f-string.", 'return f"[{host}] {user} - {n} events"']),
    Ex("7.2b", "write", "Threshold with a default", "Write `too_many(count, limit=5)` that returns True if `count` is more than `limit`, otherwise False.",
       make=lambda r: {"t": [r.randrange(0, 12), (r.randrange(0, 30), r.randrange(5, 20)), 5, 6]}, starter="def too_many(count, limit=5):\n    pass\n",
       solution="def too_many(count, limit=5):\n    return count > limit", probe=lambda v: _calls("too_many", v["t"]),
       hints=["A comparison already gives True/False - return it directly.", "return count > limit"]),
    Ex("7.2c", "write", "Mask a secret", "Write `mask(secret, keep=4)` that returns the secret with everything except the last `keep` characters replaced by `*`.\n\n(`mask(\"hunter2pass\")` → `*******pass`)",
       make=lambda r: {"t": ["".join(r.choice("abcdefgh2345XYZ") for _ in range(r.randrange(8, 16))), ("".join(r.choice("abcdef0123") for _ in range(12)), 2), ("tok_" + D.md5(r)[:10], 6)]},
       starter="def mask(secret, keep=4):\n    pass\n", solution='def mask(secret, keep=4):\n    return "*" * (len(secret) - keep) + secret[-keep:]',
       probe=lambda v: _calls("mask", v["t"]), hints=["How many stars? len(secret) - keep.", 'return "*" * (len(secret) - keep) + secret[-keep:]']),
], key=["def f(a, b): - arguments fill parameters in order", "Call by name: f(b=2, a=1)", "Defaults: def f(x, limit=5): - defaults go last"])

# ------------------------------------------------------------------ 7.3 functions that decide
L3 = Lesson("7.3", "Functions that answer yes/no", """
Lots of security code is **checks**: is this IP private? is this file risky? is this password strong? Write each check as a function
that returns True or False, named like a question (`is_...`, `has_...`):

```python run
def is_risky_ext(filename):
    return filename.lower().endswith((".exe", ".js", ".vbs", ".scr"))

for f in ["invoice.pdf", "update.EXE", "run.js"]:
    if is_risky_ext(f):
        print("BLOCK", f)
```

(`endswith` and `startswith` accept a tuple of options.)

You can `return` early as soon as you know the answer - the function stops right there:

```python run
def is_strong(pw):
    if len(pw) < 12:
        return False
    if pw.lower() == pw:          # no capital letters
        return False
    return True

print(is_strong("short"), is_strong("longbutlowercase"), is_strong("Longer&Better99"))
```
""", [
    Ex("7.3a", "write", "is_private()", "Write `is_private(ip)` that returns True if `ip` starts with `10.` or `192.168.`, otherwise False. (The full rule includes 172.16-31 - that's the project.)",
       make=lambda r: {"t": [D.private_ip(r), D.public_ip(r), "192.168.1.1", "10.9.8.7", "100.10.1.1"]}, starter="def is_private(ip):\n    pass\n",
       solution='def is_private(ip):\n    return ip.startswith(("10.", "192.168."))', probe=lambda v: _calls("is_private", v["t"]),
       hints=["startswith can take a tuple of options.", 'return ip.startswith(("10.", "192.168."))']),
    Ex("7.3b", "write", "is_strong()", "Write `is_strong(pw)` that returns True only if the password is at least 12 characters **and** contains at least one digit. Use early returns.",
       make=lambda r: {"t": ["short1", "longpasswordwithnodigits", "longpassword9xx", "".join(r.choice("abcXYZ123") for _ in range(r.randrange(6, 16)))]},
       starter="def is_strong(pw):\n    pass\n",
       solution="def is_strong(pw):\n    if len(pw) < 12:\n        return False\n    for ch in pw:\n        if ch.isdigit():\n            return True\n    return False",
       probe=lambda v: _calls("is_strong", v["t"]), hints=["Too short? return False straight away.", "Loop over the characters: ch.isdigit() is True for 0-9. Found one? return True.",
                                                        "After the loop, no digit was found: return False."]),
    Ex("7.3c", "write", "Use your check", "`is_suspicious(user)` is already written (gray box). Print each user from `users` that it says is suspicious.",
       make=lambda r: {"u": r.sample(["admin", "root", "alice", "bob", "svc_backup", "guest", "test", "maya"], 5)},
       given=lambda v: 'def is_suspicious(user):\n    return user in ["admin", "root", "guest", "test"]\n\n' + f"users = {q(v['u'])}",
       solution="for u in users:\n    if is_suspicious(u):\n        print(u)", hints=["Call the function inside an if.", "for u in users: if is_suspicious(u): print(u)"]),
    Ex("7.3d", "mcq", "Early return", "What does `check(3)` return?\n\n```python\ndef check(n):\n    if n > 2:\n        return \"big\"\n    if n > 1:\n        return \"medium\"\n    return \"small\"\n```",
       options=['"big"', '"medium"', '"big" then "medium"', '"small"'], answer=0, why="return ends the function immediately - the first matching return wins, so nothing after it runs."),
], key=["Name checks like questions: is_private(), has_digit()", "return as soon as you know the answer", "startswith/endswith accept a tuple of options"])

# ------------------------------------------------------------------ 7.4 returning several values, functions calling functions
L4 = Lesson("7.4", "Returning several values, and building on functions", """
Return a **tuple** to give back more than one value, and unpack it at the call:

```python run
def parse_auth(line):
    parts = line.split()
    return parts[3], parts[6], parts[8]      # result, user, ip

result, user, ip = parse_auth("2026-03-14 02:11:09 sshd: Failed password for root from 203.0.113.9 port 51022")
print(result, user, ip)
```

Small functions that call each other keep big scripts readable. Each one does **one job** and can be tested on its own:

```python run
def parse_auth(line):
    parts = line.split()
    return parts[3], parts[6], parts[8]

def is_failure(line):
    result, user, ip = parse_auth(line)
    return result == "Failed"

lines = ["d t sshd: Failed password for root from 1.2.3.4 port 1", "d t sshd: Accepted password for bob from 5.6.7.8 port 2"]
print([is_failure(l) for l in lines])
```

### Docstrings and scope

A string right under the `def` line is a **docstring**: it says what the function does. Variables created inside a function are
**local**: they exist only while it runs, and don't clash with variables outside it.
""", [
    Ex("7.4a", "write", "Parse a CSV event", "Write `parse(row)` that takes a `\"date,host,user,event\"` string and returns a tuple `(host, user, event)`.",
       make=lambda r: {"t": [f"{D.date_str(r)},{D.host(r)},{D.user(r)},{r.choice(D.EVENTS)}" for _ in range(3)]}, starter="def parse(row):\n    pass\n",
       solution='def parse(row):\n    f = row.split(",")\n    return f[1], f[2], f[3]', probe=lambda v: _calls("parse", v["t"]),
       hints=['Split on ",".', "return f[1], f[2], f[3] - a comma between values makes a tuple."]),
    Ex("7.4b", "write", "min and max at once", "Write `span(values)` that returns a tuple `(smallest, largest)` of a list of numbers.",
       make=lambda r: {"t": [[r.randrange(1, 999) for _ in range(r.randrange(2, 7))] for _ in range(3)]}, starter="def span(values):\n    pass\n",
       solution="def span(values):\n    return min(values), max(values)", probe=lambda v: _calls("span", v["t"]), hints=["min() and max() are built in.", "return min(values), max(values)"]),
    Ex("7.4c", "write", "Build on a function", "`parse_auth(line)` is given (it returns `(result, user, ip)`). Write `failed_ips(log)` that returns a **sorted list of unique** IPs with a Failed login in `log` (a string of lines). Use `parse_auth`.",
       make=lambda r: {"t": ["\n".join(D.auth_line(r, ok=r.random() > 0.5, src=r.choice([D.public_ip(r) for _ in range(3)])) for _ in range(r.randrange(4, 9))) for _ in range(2)]},
       given='def parse_auth(line):\n    parts = line.split()\n    return parts[3], parts[6], parts[8]', starter="def failed_ips(log):\n    pass\n",
       solution='def failed_ips(log):\n    ips = set()\n    for line in log.splitlines():\n        result, user, ip = parse_auth(line)\n        if result == "Failed":\n            ips.add(ip)\n    return sorted(ips)',
       probe=lambda v: _calls("failed_ips", v["t"]), hints=["Loop over log.splitlines() and unpack parse_auth(line).", "Collect the IPs in a set, return sorted(ips)."]),
    Ex("7.4d", "predict", "Local variables", "Type exactly what this prints.",
       make=lambda r: {"a": r.randrange(1, 9)},
       code=lambda v: f"count = {v['a']}\n\ndef bump():\n    count = 100\n    return count + 1\n\nprint(bump())\nprint(count)"),
], key=["return a, b gives a tuple; x, y = f() unpacks it", "Small functions that do one job, calling each other", "Docstring under def; variables inside a function are local"])

# ================================================================== more practice (content version 3)
def _flog(r, n=None):
    pool = [D.public_ip(r) for _ in range(3)]
    us = ["root", "admin"] + D.users(r, 2)
    return "\n".join(D.auth_line(r, ok=r.random() > 0.6, who=r.choice(us), src=r.choice(pool)) for _ in range(n or r.randrange(5, 10)))


extend(L1, [
    Ex("7.1e", "write", "Port label", "Write `label(port)` that returns a string like `port 443/tcp`.",
       make=lambda r: {"t": r.sample(list(D.PORTS), 3)}, starter="def label(port):\n    pass\n",
       solution='def label(port):\n    return f"port {port}/tcp"', probe=lambda v: _calls("label", v["t"]),
       hints=["Return an f-string.", 'return f"port {port}/tcp"'], v=3),
    Ex("7.1f", "write", "Percentage", "Write `pct(part, whole)` that returns `part` as a percentage of `whole`, rounded to 1 decimal place.",
       make=lambda r: {"t": [(r.randrange(0, 50), r.randrange(50, 200)) for _ in range(3)]}, starter="def pct(part, whole):\n    pass\n",
       solution="def pct(part, whole):\n    return round(part / whole * 100, 1)", probe=lambda v: _calls("pct", v["t"]),
       hints=["part / whole * 100 is the percentage.", "return round(part / whole * 100, 1)"], v=3),
    Ex("7.1g", "write", "Count the failures", "Write `count_failed(lines)` that takes a list of log lines and returns how many contain `Failed`.",
       make=lambda r: {"t": [_flog(r).split("\n") for _ in range(2)] + [[]]}, starter="def count_failed(lines):\n    pass\n",
       solution='def count_failed(lines):\n    n = 0\n    for line in lines:\n        if "Failed" in line:\n            n += 1\n    return n',
       probe=lambda v: _calls("count_failed", [(x,) for x in v["t"]]),
       hints=["A counter inside the function, returned at the end.", "Return after the loop, not inside it."], v=3),
])

extend(L2, [
    Ex("7.2d", "write", "Shorten long text", "Write `short(text, n=10)` that returns the first `n` characters followed by `...` when `text` is longer than `n`, otherwise `text` unchanged.",
       make=lambda r: {"t": [D.sha256(r)[:r.randrange(4, 20)], (D.url(r), 12), ("abc", 3), "exactly10!"]}, starter="def short(text, n=10):\n    pass\n",
       solution='def short(text, n=10):\n    if len(text) > n:\n        return text[:n] + "..."\n    return text', probe=lambda v: _calls("short", v["t"]),
       hints=["Only shorten when len(text) > n.", 'return text[:n] + "..."'], v=3),
    Ex("7.2e", "write", "Risk with a default line", "Write `risk(score, high=7.0)` that returns `\"high\"` if `score` is at least `high`, otherwise `\"low\"`.",
       make=lambda r: {"t": [r.randrange(0, 100) / 10, 7.0, 6.9, (5.0, 4.0), (8.0, 9.0)]}, starter="def risk(score, high=7.0):\n    pass\n",
       solution='def risk(score, high=7.0):\n    if score >= high:\n        return "high"\n    return "low"', probe=lambda v: _calls("risk", v["t"]),
       hints=["At least means >=.", 'if score >= high: return "high"'], v=3),
    Ex("7.2f", "write", "Call it by name", "`make_rule(port, action=\"deny\", proto=\"tcp\")` is given. Print a rule for `port` using **udp** but the default action, then on the next line an **allow** rule for `port` with the default protocol. Use keyword arguments.",
       make=lambda r: {"p": D.port(r)},
       given=lambda v: f'def make_rule(port, action="deny", proto="tcp"):\n    return f"{{action}} {{proto}}/{{port}}"\n\nport = {v["p"]}',
       solution='print(make_rule(port, proto="udp"))\nprint(make_rule(port, action="allow"))',
       hints=["Name the argument you want to change; the others keep their defaults.", 'make_rule(port, proto="udp")'], v=3),
])

extend(L3, [
    Ex("7.3e", "write", "Risky attachment?", "Write `is_risky(name)` that returns True if the file name ends with `.exe`, `.ps1`, `.bat` or `.js` - in any mix of capitals.",
       make=lambda r: {"t": ["invoice.pdf", "update.EXE", "run.ps1", "notes.txt", "setup.Bat", "app.json", "x.js"]}, starter="def is_risky(name):\n    pass\n",
       solution='def is_risky(name):\n    return name.lower().endswith((".exe", ".ps1", ".bat", ".js"))', probe=lambda v: _calls("is_risky", v["t"]),
       hints=["Lowercase first so .EXE matches too.", "endswith() takes a tuple of options."], v=3),
    Ex("7.3f", "write", "Has a capital?", "Write `has_upper(pw)` that returns True as soon as it finds an uppercase letter, otherwise False.",
       make=lambda r: {"t": ["password", "Password", "pass1WORD", "", "123456"]}, starter="def has_upper(pw):\n    pass\n",
       solution="def has_upper(pw):\n    for ch in pw:\n        if ch.isupper():\n            return True\n    return False", probe=lambda v: _calls("has_upper", v["t"]),
       hints=["ch.isupper() is True for A-Z.", "return False only after the loop finishes."], v=3),
    Ex("7.3g", "write", "After hours?", "Write `after_hours(t)` for a time like `\"21:04:13\"`. Return True if the hour is before 7 or at 19 or later.",
       make=lambda r: {"t": [D.time_str(r), "06:59:59", "07:00:00", "18:59:59", "19:00:00"]}, starter="def after_hours(t):\n    pass\n",
       solution='def after_hours(t):\n    hour = int(t.split(":")[0])\n    return hour < 7 or hour >= 19', probe=lambda v: _calls("after_hours", v["t"]),
       hints=['int(t.split(":")[0]) is the hour.', "return hour < 7 or hour >= 19"], v=3),
])

extend(L4, [
    Ex("7.4e", "write", "Split host and port", "Write `split_addr(addr)` that takes `\"host:port\"` and returns a tuple `(host, port)` with the port as a number.",
       make=lambda r: {"t": [f"{D.host(r)}:{D.port(r)}", f"{D.ip(r)}:{D.port(r)}"]}, starter="def split_addr(addr):\n    pass\n",
       solution='def split_addr(addr):\n    host, port = addr.split(":")\n    return host, int(port)', probe=lambda v: _calls("split_addr", v["t"]),
       hints=['host, port = addr.split(":")', "return host, int(port)"], v=3),
    Ex("7.4f", "write", "Three stats at once", "Write `stats(values)` that returns a tuple `(count, total, average)` for a list of numbers, with the average rounded to 1 place.",
       make=lambda r: {"t": [[r.randrange(1, 100) for _ in range(r.randrange(2, 7))] for _ in range(3)]}, starter="def stats(values):\n    pass\n",
       solution="def stats(values):\n    total = sum(values)\n    return len(values), total, round(total / len(values), 1)", probe=lambda v: _calls("stats", [(x,) for x in v["t"]]),
       hints=["len(), sum(), then divide.", "return len(values), total, round(total / len(values), 1)"], v=3),
    Ex("7.4g", "write", "Failures for one user", "`parse_auth(line)` is given (it returns `(result, user, ip)`). Write `fails_for(log, who)` that returns how many Failed lines in `log` belong to `who`. Use `parse_auth`.",
       make=lambda r: (lambda l: {"t": [(l, "root"), (l, "admin"), (l, "nobody")]})(_flog(r, 10)),
       given='def parse_auth(line):\n    parts = line.split()\n    return parts[3], parts[6], parts[8]', starter="def fails_for(log, who):\n    pass\n",
       solution='def fails_for(log, who):\n    n = 0\n    for line in log.splitlines():\n        result, user, ip = parse_auth(line)\n        if result == "Failed" and user == who:\n            n += 1\n    return n',
       probe=lambda v: _calls("fails_for", v["t"]), hints=["Unpack parse_auth(line) inside the loop.", 'if result == "Failed" and user == who: n += 1'], v=3),
])

# ------------------------------------------------------------------ 7.5 scope (new lesson)
L5 = Lesson("7.5", "Scope: local and global variables", """
Where a variable is created decides where it can be used - its **scope**.

- A variable made **inside** a function is **local**: it exists only while that call runs, and it's a different variable from any
  outside one with the same name.
- A variable made at the top level of the script is **global**: functions can **read** it.

```python run
LIMIT = 5                       # global - a setting the whole script shares

def too_many(n):
    result = n > LIMIT          # result is local; LIMIT is read from outside
    return result

print(too_many(7))
# print(result)  <- NameError: result only existed inside the call
```

Assigning to a name inside a function makes a **new local** one - it doesn't touch the global:

```python run
count = 0

def bump():
    count = 99                  # a new local count
    return count

print(bump(), count)            # 99 0
```

If a function really must change a global, it has to say so with `global`:

```python run
seen = 0

def see():
    global seen
    seen += 1
    return seen

see()
see()
print(seen)
```

Most of the time, avoid `global`: **pass values in as parameters and return the result**. Those functions are easier to test and reuse.

### Lists and dicts passed in

A list or dict passed to a function is the **same object**, not a copy. `append()`, `d[k] = v` and friends change the caller's
object. But `items = []` inside the function just points the local name at a brand-new list - the caller's list is left alone.
""", [
    Ex("7.5a", "write", "Read a global setting", "`THRESHOLD` is set in the gray box. Write `noisy(count)` that returns True if `count` is at least `THRESHOLD`.",
       make=lambda r: {"th": r.randrange(3, 10), "t": [r.randrange(0, 15), 0, 20]},
       given=lambda v: f"THRESHOLD = {v['th']}", starter="def noisy(count):\n    pass\n",
       solution="def noisy(count):\n    return count >= THRESHOLD", probe=lambda v: _calls("noisy", v["t"] + [v["th"], v["th"] - 1]),
       hints=["A function can read a global without doing anything special.", "return count >= THRESHOLD"], v=3),
    Ex("7.5b", "write", "A global counter", "`alerts_seen` starts at 0 (gray box). Write `see()` that adds 1 to the **global** `alerts_seen` and returns the new value.",
       make=lambda r: {"n": r.randrange(2, 5)}, given="alerts_seen = 0", starter="def see():\n    pass\n",
       solution="def see():\n    global alerts_seen\n    alerts_seen += 1\n    return alerts_seen",
       probe=lambda v: "\n".join(["print(see())"] * v["n"]) + "\nprint('alerts_seen =', alerts_seen)",
       hints=["Without global, alerts_seen += 1 raises UnboundLocalError.", "First line of the body: global alerts_seen"], v=3),
    Ex("7.5c", "fix", "Fix the lost list", "`add_alert(alerts, host)` should add `host` to the caller's list and return it, but the caller's list never changes. Fix it.",
       make=lambda r: {"a": r.sample(D.HOSTS, 2), "h": D.host(r)},
       bug="def add_alert(alerts, host):\n    alerts = []\n    alerts.append(host)\n    return alerts\n",
       solution="def add_alert(alerts, host):\n    alerts.append(host)\n    return alerts",
       probe=lambda v: f"mine = {q(v['a'])}\nprint(add_alert(mine, {q(v['h'])}))\nprint(mine)",
       hints=["alerts = [] makes a brand-new local list.", "Delete that line so append() changes the list that was passed in."], v=3),
    Ex("7.5d", "write", "Tally into the caller's dict", "Write `tally(counts, key)` that adds 1 to `counts[key]` (starting from 0). It changes the dict passed in and returns nothing.",
       make=lambda r: {"k": [r.choice(D.SEVERITIES) for _ in range(r.randrange(3, 7))]}, starter="def tally(counts, key):\n    pass\n",
       solution="def tally(counts, key):\n    counts[key] = counts.get(key, 0) + 1",
       probe=lambda v: "c = {}\n" + "\n".join(f"tally(c, {q(k)})" for k in v["k"]) + "\nprint(c)",
       hints=["The dict passed in is the caller's dict - change it directly.", "counts[key] = counts.get(key, 0) + 1"], v=3),
    Ex("7.5e", "write", "Return a new list", "Write `with_ip(blocklist, ip)` that returns a **new** list: the blocklist plus `ip` at the end if it isn't already on it. The original list must not change.",
       make=lambda r: (lambda b: {"b": b, "i": [D.public_ip(r), b[0]]})([D.public_ip(r) for _ in range(2)]), starter="def with_ip(blocklist, ip):\n    pass\n",
       solution="def with_ip(blocklist, ip):\n    new = list(blocklist)\n    if ip not in new:\n        new.append(ip)\n    return new",
       probe=lambda v: f"orig = {q(v['b'])}\n" + "\n".join(f"print(with_ip(orig, {q(i)}))" for i in v["i"]) + "\nprint(orig)",
       hints=["list(blocklist) makes a copy.", "Append to the copy and return it."], v=3),
    Ex("7.5f", "write", "Same name, no clash", "Write `clean(user)` that strips spaces, lowercases, and returns the result. Inside, store it back in a variable called `user` - the caller's `user` must stay as it was.",
       make=lambda r: {"u": r.choice(["  Admin ", "ROOT", " Alice", "bob  "])}, starter="def clean(user):\n    pass\n",
       solution="def clean(user):\n    user = user.strip().lower()\n    return user",
       probe=lambda v: f"user = {q(v['u'])}\nprint(clean(user))\nprint(repr(user))",
       hints=["The parameter is a local name - reassigning it doesn't reach outside.", "user = user.strip().lower() then return user"], v=3),
], key=["Made inside a function = local; gone after the call", "Functions can read globals; assigning makes a new local", "global name lets a function change a global - rarely needed",
        "Lists/dicts passed in are the same object; x = [] inside just rebinds the local name"], v=3)

# ------------------------------------------------------------------ 7.6 functions as values (new lesson)
L6 = Lesson("7.6", "Functions as values: key= and lambda", """
A function is a value like any other: you can pass it **into** another function without calling it (no brackets). That's exactly what
`key=` does in `sorted()`, `min()` and `max()` - it calls your function on every item and sorts by what it returns:

```python run
RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}

def by_severity(alert):
    host, sev = alert
    return RANK[sev]

alerts = [("WS-0142", "low"), ("SRV-DC01", "critical"), ("LT-2210", "high")]
print(sorted(alerts, key=by_severity))
```

A **lambda** is a tiny one-expression function with no name - handy when the key is short:

```python run
hosts = ["WS-9", "WS-100", "WS-25"]
print(sorted(hosts))                                       # text order: WS-100 first
print(sorted(hosts, key=lambda h: int(h.split("-")[1])))   # number order
```

Built-in functions and methods work as keys too: `key=len`, `key=str.lower`.

When the key returns a **tuple**, Python sorts by the first part, then the second to break ties - which is how you get "most first,
then alphabetical": `key=lambda kv: (-kv[1], kv[0])`.
""", [
    Ex("7.6a", "write", "Your own key", "`alerts` is a list of `(host, severity)` tuples and `RANK` maps severities to numbers (critical = 0). Write a function `by_severity(alert)` that returns the rank, then print `alerts` sorted with it (critical first).",
       make=lambda r: {"a": [(h, r.choice(D.SEVERITIES)) for h in r.sample(D.HOSTS, r.randrange(3, 6))]},
       given=lambda v: 'RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}\n' + f"alerts = {q(v['a'])}",
       solution="def by_severity(alert):\n    return RANK[alert[1]]\n\n\nprint(sorted(alerts, key=by_severity))",
       hints=["alert[1] is the severity.", "Pass the function name without brackets: key=by_severity"], v=3),
    Ex("7.6b", "write", "Number order", "`hosts` are names like `WS-9` and `WS-100`. Print them sorted by their **number**, one per line.",
       make=lambda r: {"h": [f"WS-{n}" for n in r.sample(range(1, 400), r.randrange(3, 7))]}, given=lambda v: f"hosts = {q(v['h'])}",
       solution='for h in sorted(hosts, key=lambda h: int(h.split("-")[1])):\n    print(h)',
       hints=["Text order puts WS-100 before WS-9. Sort by the number instead.", 'key=lambda h: int(h.split("-")[1])'], cases=[{"h": ["WS-9", "WS-100", "WS-25"]}], v=3),
    Ex("7.6c", "write", "Sort IPs properly", "Print the IPs in `ips` sorted numerically (so `10.0.0.9` comes before `10.0.0.10`), one per line.",
       make=lambda r: {"i": [f"10.0.{r.randrange(0, 3)}.{r.randrange(1, 200)}" for _ in range(r.randrange(4, 8))]}, given=lambda v: f"ips = {q(v['i'])}",
       solution='for ip in sorted(ips, key=lambda ip: [int(p) for p in ip.split(".")]):\n    print(ip)',
       hints=["Sort by a list of the four numbers.", 'key=lambda ip: [int(p) for p in ip.split(".")]'], cases=[{"i": ["10.0.0.10", "10.0.0.9", "9.0.0.1"]}], v=3),
    Ex("7.6d", "write", "Case doesn't matter", "Print the usernames in `users` sorted alphabetically **ignoring capitals**, as a list. Use a method as the key.",
       make=lambda r: {"u": [r.choice([str.upper, str.title, str.lower])(u) for u in D.users(r, r.randrange(3, 6))]}, given=lambda v: f"users = {q(v['u'])}",
       solution="print(sorted(users, key=str.lower))", hints=["str.lower is the method itself, without calling it.", "sorted(users, key=str.lower)"],
       cases=[{"u": ["bob", "Alice", "CAROL"]}], v=3),
    Ex("7.6e", "write", "Longest domain", "Print the longest domain in `domains` (if two tie, the first one).",
       make=lambda r: {"d": r.sample(D.DOMAINS, r.randrange(3, 6))}, given=lambda v: f"domains = {q(v['d'])}",
       solution="print(max(domains, key=len))", hints=["max() takes key= too.", "max(domains, key=len)"], v=3),
    Ex("7.6f", "write", "Group by extension", "Print the files in `files` sorted by extension, and by name within the same extension, one per line.",
       make=lambda r: {"f": r.sample(["run.exe", "a.txt", "setup.exe", "notes.txt", "invoice.pdf", "cv.pdf", "b.txt", "z.exe"], r.randrange(4, 8))},
       given=lambda v: f"files = {q(v['f'])}",
       solution='for f in sorted(files, key=lambda f: (f.split(".")[-1], f)):\n    print(f)',
       hints=["A tuple key: extension first, then the whole name.", 'key=lambda f: (f.split(".")[-1], f)'], v=3),
], key=["Pass a function without calling it: key=by_severity", "lambda x: expression = a tiny nameless function", "key=len, key=str.lower work too",
        "Tuple keys break ties: key=lambda kv: (-kv[1], kv[0])"], v=3)

# ------------------------------------------------------------------ 7.7 review (new lesson)
L7 = Lesson("7.7", "Unit review: build a toolbox", """
No new reading - just reps. Each one is a small function you'd happily keep in a toolbox file and reuse in every script.
""", [
    Ex("7.7a", "write", "Defang a list", "Write `defang_all(items)` that returns a new list with every item defanged: `http` becomes `hxxp` and `.` becomes `[.]`.",
       make=lambda r: {"t": [[D.url(r), D.public_ip(r)], [D.domain(r)], []]}, starter="def defang_all(items):\n    pass\n",
       solution='def defang_all(items):\n    return [i.replace("http", "hxxp").replace(".", "[.]") for i in items]',
       probe=lambda v: _calls("defang_all", [(x,) for x in v["t"]]), hints=["A list comprehension returns the new list in one line.", "Chain the two replace() calls."], v=3),
    Ex("7.7b", "write", "Top N keys", "Write `top_n(counts, n=3)` that returns a list of the `n` keys with the biggest values, biggest first, ties alphabetical.",
       make=lambda r: {"t": [{u: r.choice([1, 2, 2, 5, 9]) for u in D.users(r, 5)}, ({h: r.randrange(1, 9) for h in r.sample(D.HOSTS, 4)}, 2)]},
       starter="def top_n(counts, n=3):\n    pass\n",
       solution="def top_n(counts, n=3):\n    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))\n    return [k for k, v in ranked[:n]]",
       probe=lambda v: _calls("top_n", [x if isinstance(x, tuple) else (x,) for x in v["t"]] + [({"b": 1, "a": 1, "c": 3}, 2)]),
       hints=["Rank the items with a tuple key.", "Keep just the keys of the first n: [k for k, v in ranked[:n]]"], v=3),
    Ex("7.7c", "write", "key=value parser", "Write `parse_kv(line)` that turns `\"user=alice ip=10.0.0.5 action=login\"` into a dict like `{'user': 'alice', 'ip': '10.0.0.5', 'action': 'login'}`.",
       make=lambda r: {"t": [f"user={D.user(r)} ip={D.ip(r)} action={r.choice(D.EVENTS)}", f"host={D.host(r)} port={D.port(r)}"]}, starter="def parse_kv(line):\n    pass\n",
       solution='def parse_kv(line):\n    d = {}\n    for pair in line.split():\n        k, v = pair.split("=")\n        d[k] = v\n    return d',
       probe=lambda v: _calls("parse_kv", v["t"]), hints=["split() gives the key=value pairs.", 'k, v = pair.split("=") then d[k] = v'], v=3),
    Ex("7.7d", "write", "Valid port?", "Write `is_port(s)` that returns True if the string `s` is a whole number from 1 to 65535.",
       make=lambda r: {"t": [str(D.port(r)), "0", "65535", "65536", "80a", "", "-1"]}, starter="def is_port(s):\n    pass\n",
       solution="def is_port(s):\n    if not s.isdigit():\n        return False\n    return 1 <= int(s) <= 65535", probe=lambda v: _calls("is_port", v["t"]),
       hints=["Check isdigit() before int(), or int() will crash on letters.", "return 1 <= int(s) <= 65535"], v=3),
    Ex("7.7e", "write", "CVSS rating", "Write `rating(score)` that returns `none` (0.0), `low` (0.1-3.9), `medium` (4.0-6.9), `high` (7.0-8.9) or `critical` (9.0-10.0).",
       make=lambda r: {"t": [r.randrange(0, 101) / 10, 0.0, 0.1, 3.9, 4.0, 6.9, 7.0, 8.9, 9.0, 10.0]}, starter="def rating(score):\n    pass\n",
       solution='def rating(score):\n    if score == 0:\n        return "none"\n    if score < 4.0:\n        return "low"\n    if score < 7.0:\n        return "medium"\n    if score < 9.0:\n        return "high"\n    return "critical"',
       probe=lambda v: _calls("rating", v["t"]), hints=["Early returns, checked from the bottom up.", "Each if only needs the upper limit, because the lower ones already returned."], v=3),
    Ex("7.7f", "write", "Summary with a guard", "Write `summary(scores)` that returns `(count, highest, average)` with the average rounded to 1 place - or `(0, None, None)` for an empty list.",
       make=lambda r: {"t": [[r.randrange(0, 100) for _ in range(r.randrange(1, 6))], []]}, starter="def summary(scores):\n    pass\n",
       solution="def summary(scores):\n    if not scores:\n        return 0, None, None\n    return len(scores), max(scores), round(sum(scores) / len(scores), 1)",
       probe=lambda v: _calls("summary", [(x,) for x in v["t"]]), hints=["Guard first: if not scores: return 0, None, None", "max() on an empty list would crash - that's why the guard comes first."], v=3),
], v=3)


# ------------------------------------------------------------------ Unit 7 project
def _p7_make(r):
    t = [D.private_ip(r), D.public_ip(r), "172.16.0.1", "172.31.255.254", "172.32.0.1", "172.15.9.9", "10.0.0.256", "192.168.1", "abc.def.ghi.jkl",
         "8.8.8.8", "0.0.0.0", "1.2.3.4.5", ""]
    r.shuffle(t)
    return {"t": t}


P7 = Ex("p7", "write", "Project: IP validator toolkit", """
Write three functions. The game calls each of them with many test values (good IPs, bad IPs and tricky ones).

1. `is_valid_ip(s)` - True if `s` is a valid IPv4 address: exactly 4 parts separated by dots, every part only digits, and every part from 0 to 255.
2. `is_private(ip)` - True if a **valid** IP is in a private range: starts with `10.`, or `192.168.`, or is `172.16.x.x` to `172.31.x.x`
   (second number from 16 to 31).
3. `classify(s)` - returns `"invalid"`, `"private"` or `"public"`. Use your other two functions.

(Python has an `ipaddress` module that does this - Unit 10 - but building it yourself is the point here.)
""", make=_p7_make, starter="def is_valid_ip(s):\n    pass\n\n\ndef is_private(ip):\n    pass\n\n\ndef classify(s):\n    pass\n",
       solution='def is_valid_ip(s):\n    parts = s.split(".")\n    if len(parts) != 4:\n        return False\n    for p in parts:\n        if not p.isdigit():\n            return False\n'
                '        if int(p) > 255:\n            return False\n    return True\n\n\ndef is_private(ip):\n    parts = ip.split(".")\n    if parts[0] == "10":\n        return True\n'
                '    if parts[0] == "192" and parts[1] == "168":\n        return True\n    if parts[0] == "172" and 16 <= int(parts[1]) <= 31:\n        return True\n    return False\n\n\n'
                'def classify(s):\n    if not is_valid_ip(s):\n        return "invalid"\n    if is_private(s):\n        return "private"\n    return "public"',
       probe=lambda v: _calls("is_valid_ip", v["t"]) + "\n" + _calls("is_private", [x for x in v["t"] if x.count(".") == 3 and all(p.isdigit() and int(p) < 256 for p in x.split("."))]) + "\n" + _calls("classify", v["t"]),
       steps=["is_valid_ip: split on dots, check there are 4 parts", "Each part must be digits only (.isdigit()) and at most 255", "is_private: check the first one or two numbers",
              "172 needs the second number converted with int() and checked 16-31", "classify: invalid first, then private, else public"],
       hints=['"".isdigit() is False, so empty parts are caught too.', "Return False as soon as one part is wrong; return True after the loop.", "classify should call is_valid_ip and is_private - don't repeat their code."],
       project=True)

UNIT = Unit(7, "Functions", "Package your logic into small, reusable, testable functions - the way real tools are built.", [L1, L2, L3, L4, L5, L6, L7], P7)
