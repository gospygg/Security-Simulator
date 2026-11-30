"""Unit 7 - Functions: package logic into reusable, testable pieces (validators, parsers, classifiers)."""
from .course import Ex, Lesson, Unit, q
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

UNIT = Unit(7, "Functions", "Package your logic into small, reusable, testable functions - the way real tools are built.", [L1, L2, L3, L4], P7)
