"""Unit 4 - Loops: doing the same thing to every line, every IP, every event."""
from .course import Ex, Lesson, Unit, q
from . import data as D


def _lines(r, n=None, fail_bias=0.55):
    n = n or r.randrange(5, 10)
    ips = [D.public_ip(r) for _ in range(3)]
    return [D.auth_line(r, ok=r.random() > fail_bias, who=r.choice(["root", "admin", D.user(r)]), src=r.choice(ips)) for _ in range(n)]


# ------------------------------------------------------------------ 4.1 for loops
L1 = Lesson("4.1", "for loops", """
A **loop** repeats code. A `for` loop runs its block once for **each item** in a sequence, with a variable holding the current item:

```python run
hosts = ["WS-0142", "SRV-DC01", "VPN-GW1"]
for host in hosts:
    print("Scanning", host)
print("All done")
```

`hosts` is a **list**: values in square brackets, separated by commas (Unit 5 covers lists properly). The loop variable (`host`) is
just a name you choose; each time round, it holds the next item. The indented block is the loop **body**.

A string is a sequence too, so you can loop over its characters:

```python run
for ch in "10.0.0.1":
    if ch == ".":
        print("dot")
```

Anything that's True/False inside the loop works like Unit 3: the `if` above runs once per character. This - a loop with an `if` inside -
is the shape of most log-processing code.
""", [
    Ex("4.1a", "write", "Ping every host", "`hosts` is a list of host names. Print `ping <host>` for each one, one per line.",
       make=lambda r: {"h": r.sample(D.HOSTS, r.randrange(3, 7))}, given=lambda v: f"hosts = {q(v['h'])}",
       solution='for host in hosts:\n    print("ping", host)', hints=["for host in hosts: then an indented print.", 'print("ping", host) inside the loop.']),
    Ex("4.1b", "write", "Only the risky ports", "`ports` is a list of open ports. Print only the ones that are 23 or 3389, each on its own line.",
       make=lambda r: {"p": r.sample(list(D.PORTS), r.randrange(4, 9))}, given=lambda v: f"ports = {q(v['p'])}",
       solution='for p in ports:\n    if p == 23 or p == 3389:\n        print(p)', hints=["Loop over the ports, with an if inside.", "if p == 23 or p == 3389: print(p) - indented twice."],
       cases=[{"p": [22, 23, 80]}, {"p": [3389, 443]}, {"p": [80, 443]}]),
    Ex("4.1c", "fix", "Fix the loop", "This should print `checked` once after checking every user, but prints it after every user. Fix it.",
       make=lambda r: {"u": D.users(r, r.randrange(2, 5))}, given=lambda v: f"users = {q(v['u'])}",
       solution='for u in users:\n    print("checking", u)\nprint("checked")', bug='for u in users:\n    print("checking", u)\n    print("checked")\n',
       hints=["Anything indented under the for runs every time round.", 'Un-indent print("checked") so it runs once, after the loop.']),
    Ex("4.1d", "predict", "Trace the loop", "Type exactly what this prints.",
       make=lambda r: {"u": D.users(r, 3)}, code=lambda v: f"users = {q(v['u'])}\nfor u in users:\n    print(u.upper())\nprint(len(users))"),
], key=["for item in sequence: runs the body once per item", "The loop variable holds the current item", "Indented = inside the loop; unindented = after it"])

# ------------------------------------------------------------------ 4.2 range
L2 = Lesson("4.2", "range(): counting loops", """
`range()` gives a sequence of numbers to loop over:

| Call | Numbers |
|---|---|
| `range(5)` | 0, 1, 2, 3, 4 (five numbers, starting at 0) |
| `range(1, 6)` | 1, 2, 3, 4, 5 (stops **before** 6) |
| `range(0, 20, 5)` | 0, 5, 10, 15 (step of 5) |

```python run
for i in range(1, 4):
    print(f"Attempt {i}")
```

It's how you build ranges of things like IP addresses or ports:

```python run
for last in range(1, 6):
    print(f"192.168.1.{last}")
```

```python run
for port in range(20, 26):
    print(port)
```

Like slicing, the end number is **not** included - `range(1, 255)` stops at 254.
""", [
    Ex("4.2a", "write", "A small IP sweep", "Print the IP addresses `10.0.0.<n>` for every `n` from `start` to `end` **inclusive**.",
       make=lambda r: (lambda a: {"a": a, "b": a + r.randrange(2, 6)})(r.randrange(1, 240)), given=lambda v: f"start = {v['a']}\nend = {v['b']}",
       solution='for n in range(start, end + 1):\n    print(f"10.0.0.{n}")', hints=["range(start, end) stops BEFORE end, so use end + 1.", 'print(f"10.0.0.{n}") inside the loop.']),
    Ex("4.2b", "write", "Retry counter", "Print `Retry 1 of N`, `Retry 2 of N` ... up to `Retry N of N`, where N is `retries`.",
       make=lambda r: {"n": r.randrange(2, 7)}, given=lambda v: f"retries = {v['n']}",
       solution='for i in range(1, retries + 1):\n    print(f"Retry {i} of {retries}")', hints=["Count from 1: range(1, retries + 1).", 'print(f"Retry {i} of {retries}")']),
    Ex("4.2c", "write", "Every 10th port", "Print every 10th port from `low` up to (not including) `high` - that is, `low`, `low+10`, `low+20`...",
       make=lambda r: (lambda lo: {"lo": lo, "hi": lo + r.randrange(25, 70)})(r.randrange(1000, 9000)), given=lambda v: f"low = {v['lo']}\nhigh = {v['hi']}",
       solution="for p in range(low, high, 10):\n    print(p)", hints=["range takes a third number: the step.", "range(low, high, 10)"]),
    Ex("4.2d", "predict", "What does range give?", "Type exactly what this prints.",
       make=lambda r: {"a": r.randrange(1, 5), "b": r.randrange(6, 9)}, code=lambda v: f"for i in range({v['a']}, {v['b']}, 2):\n    print(i)"),
], key=["range(n) = 0..n-1", "range(a, b) = a..b-1 (end not included)", "range(a, b, step) counts in steps"])

# ------------------------------------------------------------------ 4.3 counters and totals
L3 = Lesson("4.3", "Counting, totals and the biggest", """
Three patterns you'll write over and over. Each starts with a variable **before** the loop and updates it **inside** the loop.

**Counting** things that match:

```python run
codes = [200, 404, 200, 500, 404, 404]
errors = 0
for c in codes:
    if c >= 400:
        errors += 1
print("Errors:", errors)
```

`errors += 1` is short for `errors = errors + 1`. (`-=`, `*=` work the same way.)

**Totals**:

```python run
sizes = [1200, 560, 98000, 4300]
total = 0
for s in sizes:
    total += s
print("Total bytes:", total)
```

**The biggest so far**:

```python run
sizes = [1200, 560, 98000, 4300]
biggest = sizes[0]
for s in sizes:
    if s > biggest:
        biggest = s
print("Largest transfer:", biggest)
```

(Python has `sum()` and `max()` built in - Unit 5 - but writing them yourself is how you learn the pattern.)
""", [
    Ex("4.3a", "write", "Count the failures", "`results` is a list of `\"ok\"` / `\"fail\"` login results. Print how many are `\"fail\"`. Use a loop and a counter.",
       make=lambda r: {"x": [r.choice(["ok", "fail"]) for _ in range(r.randrange(5, 15))]}, given=lambda v: f"results = {q(v['x'])}",
       solution='fails = 0\nfor x in results:\n    if x == "fail":\n        fails += 1\nprint(fails)', hints=["Start a counter at 0 before the loop.", 'Inside: if x == "fail": fails += 1. Print after the loop.']),
    Ex("4.3b", "write", "Total bytes out", "`transfers` is a list of byte counts. Print the total. Use a loop (not sum()).",
       make=lambda r: {"t": [r.randrange(100, 500000) for _ in range(r.randrange(3, 9))]}, given=lambda v: f"transfers = {q(v['t'])}",
       solution="total = 0\nfor t in transfers:\n    total += t\nprint(total)", hints=["total = 0 before the loop.", "total += t inside it; print after."]),
    Ex("4.3c", "write", "Longest session", "`durations` is a list of VPN session lengths in minutes. Print the longest one. Use a loop (not max()).",
       make=lambda r: {"d": [r.randrange(1, 600) for _ in range(r.randrange(3, 9))]}, given=lambda v: f"durations = {q(v['d'])}",
       solution="longest = durations[0]\nfor d in durations:\n    if d > longest:\n        longest = d\nprint(longest)", hints=["Start with the first item as the biggest so far.", "If an item is bigger, it becomes the new biggest."]),
    Ex("4.3d", "fix", "Fix the counter", "This should count the 5xx errors (500-599) but always prints 0 or 1. Fix it.",
       make=lambda r: {"c": [r.choice([200, 201, 301, 404, 500, 502, 503]) for _ in range(r.randrange(6, 12))]}, given=lambda v: f"codes = {q(v['c'])}",
       solution="count = 0\nfor c in codes:\n    if 500 <= c <= 599:\n        count += 1\nprint(count)",
       bug="for c in codes:\n    count = 0\n    if 500 <= c <= 599:\n        count += 1\nprint(count)\n",
       hints=["Where is count set to 0? How often does that line run?", "Start the counter ONCE, before the loop."], cases=[{"c": [500, 502, 200]}]),
    Ex("4.3e", "predict", "Trace the total", "Type exactly what this prints.",
       make=lambda r: {"n": [r.randrange(1, 9) for _ in range(4)]},
       code=lambda v: f"nums = {q(v['n'])}\ntotal = 0\nfor n in nums:\n    total += n\n    print(total)"),
], key=["Counter: x = 0 before, x += 1 inside (with an if)", "Total: total = 0 before, total += item inside", "Biggest: start with the first item, replace when bigger"])

# ------------------------------------------------------------------ 4.4 while, break, continue
L4 = Lesson("4.4", "while, break and continue", """
A `while` loop repeats **as long as** its condition is True. Use it when you don't know in advance how many times:

```python run
attempts = 0
while attempts < 3:
    attempts += 1
    print("Login attempt", attempts)
print("Account locked")
```

Make sure something inside the loop eventually makes the condition False - otherwise it runs forever (the game stops your code after 10
seconds).

`break` leaves a loop immediately. `continue` skips the rest of this round and goes on to the next item:

```python run
events = ["login", "login", "malware", "logout"]
for e in events:
    if e == "malware":
        print("Malware found - stopping")
        break
    print("ok:", e)
```

```python run
lines = ["# comment", "allow 22", "", "deny 23"]
for line in lines:
    if not line or line.startswith("#"):
        continue
    print("rule:", line)
```

`continue` is great for skipping blank lines and comments in config files and logs.
""", [
    Ex("4.4a", "write", "Find the first alert", "`events` is a list of event names. Loop through it and print each event until you reach `\"malware_detected\"`: print `STOP at N` (N = its position, counting from 0) and stop. If there's none, every event gets printed.",
       make=lambda r: {"e": [r.choice(["login_success", "vpn_connect", "file_deleted", "malware_detected", "usb_inserted"]) for _ in range(r.randrange(4, 9))]},
       given=lambda v: f"events = {q(v['e'])}",
       solution='pos = 0\nfor e in events:\n    if e == "malware_detected":\n        print(f"STOP at {pos}")\n        break\n    print(e)\n    pos += 1',
       hints=["Keep a position counter that goes up by 1 each round.", "When you find it: print, then break."],
       cases=[{"e": ["vpn_connect", "malware_detected", "login_success"]}, {"e": ["vpn_connect", "login_success"]}]),
    Ex("4.4b", "write", "Skip the noise", "`lines` holds lines from a config file. Print every line except blank ones and ones starting with `#`. Use `continue`.",
       make=lambda r: {"l": [r.choice(["", "# managed by IT", f"allow {r.choice([22, 443, 80])}", f"deny {r.choice([23, 445, 3389])}", "#old rule", "log all"]) for _ in range(r.randrange(5, 10))]},
       given=lambda v: f"lines = {q(v['l'])}",
       solution='for line in lines:\n    if not line or line.startswith("#"):\n        continue\n    print(line)', hints=["An empty string counts as False.", 'if not line or line.startswith("#"): continue']),
    Ex("4.4c", "write", "Doubling backoff", "A client retries with a wait that starts at 1 second and doubles each time. Using `while`, print each wait (1, 2, 4, ...) while it's less than `limit`.",
       make=lambda r: {"l": r.choice([5, 10, 30, 60, 100, 200])}, given=lambda v: f"limit = {v['l']}",
       solution="wait = 1\nwhile wait < limit:\n    print(wait)\n    wait *= 2", hints=["Start wait at 1.", "while wait < limit: print it, then wait *= 2."]),
    Ex("4.4d", "predict", "break or continue?", "Type exactly what this prints.",
       make=lambda r: {"n": r.randrange(3, 6)},
       code=lambda v: f"for i in range(1, 8):\n    if i % 2 == 0:\n        continue\n    if i > {v['n']}:\n        break\n    print(i)"),
], key=["while condition: repeats while it's True - make it end!", "break leaves the loop now", "continue skips to the next round"])

# ------------------------------------------------------------------ 4.5 looping over log text
L5 = Lesson("4.5", "Looping over log lines", """
Logs arrive as one big string. `splitlines()` turns it into a list of lines; then loop, split each line into fields, and decide:

```python run
log = \"\"\"2026-03-14 02:11:09 sshd: Failed password for root from 203.0.113.9 port 51022
2026-03-14 02:11:12 sshd: Accepted password for alice from 10.0.0.5 port 51030
2026-03-14 02:11:15 sshd: Failed password for admin from 203.0.113.9 port 51041\"\"\"

for line in log.splitlines():
    parts = line.split()
    if parts[3] == "Failed":
        print("FAIL", parts[6], "from", parts[8])
```

This is the core of almost every log-parsing script: **split into lines → split each line into fields → check → print or count**.

Watch out for blank lines (`splitlines()` keeps them as `""`): skip them with `if not line: continue` before splitting, or `parts[3]` will
raise an `IndexError`.
""", [
    Ex("4.5a", "write", "Who failed?", "`log` holds SSH log lines (one per line). For every **Failed** line, print the user (the 7th word, index 6).",
       make=lambda r: {"l": _lines(r)}, given=lambda v: "log = " + q("\n".join(v["l"])),
       solution='for line in log.splitlines():\n    parts = line.split()\n    if parts[3] == "Failed":\n        print(parts[6])',
       hints=["log.splitlines() gives a list of lines.", "Split each line; parts[3] is Failed/Accepted, parts[6] the user."]),
    Ex("4.5b", "write", "Count by source", "`log` holds SSH log lines and `target` is an IP. Print how many lines are **Failed** logins **from** `target`.",
       make=lambda r: (lambda ls: {"l": ls, "t": ls[0].split()[8]})(_lines(r)), given=lambda v: "log = " + q("\n".join(v["l"])) + f"\ntarget = {q(v['t'])}",
       solution='n = 0\nfor line in log.splitlines():\n    parts = line.split()\n    if parts[3] == "Failed" and parts[8] == target:\n        n += 1\nprint(n)',
       hints=["Counter before the loop.", 'Both must be true: parts[3] == "Failed" and parts[8] == target.']),
    Ex("4.5c", "fix", "Fix the IndexError", "This crashes on the blank line in the log. Fix it so blank lines are skipped.",
       make=lambda r: (lambda ls: {"l": ls[:2] + [""] + ls[2:]})(_lines(r, 5)), given=lambda v: "log = " + q("\n".join(v["l"])),
       solution='for line in log.splitlines():\n    if not line:\n        continue\n    parts = line.split()\n    print(parts[3], parts[6])',
       bug="for line in log.splitlines():\n    parts = line.split()\n    print(parts[3], parts[6])\n",
       hints=['A blank line splits into an empty list, so parts[3] doesn\'t exist.', "Skip it first: if not line: continue"]),
    Ex("4.5d", "mcq", "Why splitlines()?", "A script does `for x in log:` where `log` is one big string of log lines. What does `x` hold each time round?",
       options=["One character", "One line", "One word", "The whole log"], answer=0,
       why="Looping over a string gives its characters, one at a time. Use log.splitlines() to loop over lines."),
], key=["text.splitlines() = list of lines", "Lines -> split() -> check fields -> count/print", "Skip blank lines before indexing: if not line: continue"])

# ------------------------------------------------------------------ Unit 4 project
def _p4_make(r):
    ips = [D.public_ip(r) for _ in range(3)]
    lines = [D.auth_line(r, ok=r.random() > 0.6, who=r.choice(["root", "admin", D.user(r), D.user(r)]), src=r.choice(ips)) for _ in range(r.randrange(8, 16))]
    return {"l": lines, "th": r.randrange(3, 8)}


P4 = Ex("p4", "write", "Project: Brute-force detector", """
`log` holds SSH auth log lines; `threshold` is how many failures count as an attack.

Print:

1. One line per **Failed** login: `FAIL <user> from <ip>`
2. `Total failures: N`
3. `Root failures: N` (failures where the user is `root`)
4. `Longest run: N` - the most **Failed** lines in a row, with no Accepted line between them
5. Last line: `BRUTE FORCE` if the total failures are at or above `threshold`, otherwise `OK`

Remember the fields: `parts[3]` is Failed/Accepted, `parts[6]` the user, `parts[8]` the IP.
""", make=_p4_make, given=lambda v: "log = " + q("\n".join(v["l"])) + f"\nthreshold = {v['th']}",
       solution='total = 0\nroot = 0\nrun = 0\nlongest = 0\nfor line in log.splitlines():\n    parts = line.split()\n    if parts[3] == "Failed":\n'
                '        print(f"FAIL {parts[6]} from {parts[8]}")\n        total += 1\n        if parts[6] == "root":\n            root += 1\n        run += 1\n'
                '        if run > longest:\n            longest = run\n    else:\n        run = 0\nprint(f"Total failures: {total}")\nprint(f"Root failures: {root}")\n'
                'print(f"Longest run: {longest}")\nif total >= threshold:\n    print("BRUTE FORCE")\nelse:\n    print("OK")',
       steps=["Set up your counters before the loop", "Loop over the lines and split each one", "For a Failed line: print it, count it, count root",
              "Track the current run of failures (reset it on an Accepted line) and the longest run", "After the loop: the three totals, then the verdict"],
       hints=["You need four variables before the loop: total, root, run, longest.", "On Failed: run += 1, and update longest if run is bigger. On Accepted: run = 0.",
              "The verdict is an if/else after the loop."], project=True,
       cases=[{"l": ["2026-01-01 00:00:01 sshd: Failed password for root from 1.2.3.4 port 1", "2026-01-01 00:00:02 sshd: Failed password for bob from 1.2.3.4 port 1",
                     "2026-01-01 00:00:03 sshd: Accepted password for bob from 1.2.3.4 port 1", "2026-01-01 00:00:04 sshd: Failed password for root from 5.6.7.8 port 1"], "th": 3},
              {"l": ["2026-01-01 00:00:03 sshd: Accepted password for bob from 1.2.3.4 port 1"], "th": 1}])

UNIT = Unit(4, "Loops", "for, range, while, break and continue - do the same check on every line, IP and event, and count what you find.",
            [L1, L2, L3, L4, L5], P4)
