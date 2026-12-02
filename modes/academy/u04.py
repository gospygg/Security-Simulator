"""Unit 4 - Loops: doing the same thing to every line, every IP, every event."""
from .course import Ex, Lesson, Unit, q, extend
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

# ================================================================== more practice (content version 2)
def _log(r, n=None, target=None):
    n = n or r.randrange(6, 11)
    who = D.users(r, 4)
    lines = []
    for _ in range(n):
        lines.append(D.auth_line(r, who=r.choice(who), src=target if target and r.random() < 0.4 else None))
    return "\n".join(lines)


def _who_failed(r):
    """A log where the chosen user has at least one failure (so there's always something to find)."""
    lines = _log(r, 8).split("\n")
    who = lines[0].split()[6]
    lines.insert(r.randrange(1, len(lines)), D.auth_line(r, ok=False, who=who))
    return {"l": "\n".join(lines), "w": who}


extend(L1, [
    Ex("4.1e", "write", "Shout the names", "`users` is a list of usernames. Print each one in capitals, one per line.",
       make=lambda r: {"u": D.users(r, r.randrange(2, 6))}, given=lambda v: f"users = {q(v['u'])}",
       solution="for u in users:\n    print(u.upper())",
       hints=["for u in users: runs once per name.", "print(u.upper()) inside the loop."], v=2),
    Ex("4.1f", "write", "Block list", "`ips` is a list of IP addresses. For each one print a line like `203.0.113.9 -> blocked`.",
       make=lambda r: {"i": [D.public_ip(r) for _ in range(r.randrange(2, 6))]}, given=lambda v: f"ips = {q(v['i'])}",
       solution='for ip in ips:\n    print(ip, "-> blocked")',
       hints=["One print per IP, inside the loop.", 'print(ip, "-> blocked")'], v=2),
    Ex("4.1g", "write", "Short hashes", "`hashes` is a list of SHA-256 hashes. Print the first 8 characters of each, one per line.",
       make=lambda r: {"h": [D.sha256(r) for _ in range(r.randrange(2, 5))]}, given=lambda v: f"hashes = {q(v['h'])}",
       solution="for h in hashes:\n    print(h[:8])",
       hints=["Slice each one inside the loop.", "print(h[:8])"], v=2),
])

extend(L2, [
    Ex("4.2e", "write", "A block of ports", "Print `count` port numbers in a row, starting at `start` (so `start`, `start+1`, ...), one per line.",
       make=lambda r: {"s": r.choice([8000, 8080, 9000, 4440]), "c": r.randrange(3, 7)}, given=lambda v: f"start = {v['s']}\ncount = {v['c']}",
       solution="for p in range(start, start + count):\n    print(p)",
       hints=["range(a, b) stops before b.", "range(start, start + count)"], v=2),
    Ex("4.2f", "write", "Countdown to containment", "Print a countdown from `n` down to 1, one number per line, then `Isolate!`.",
       make=lambda r: {"n": r.randrange(3, 9)}, given=lambda v: f"n = {v['n']}",
       solution='for i in range(n, 0, -1):\n    print(i)\nprint("Isolate!")',
       hints=["A negative step counts down: range(n, 0, -1) gives n ... 1.", 'The last print goes after the loop, not inside it.'], v=2),
    Ex("4.2g", "write", "Numbered list", "`hosts` is a list. Print each host with its number in front, starting from 1, like `1. WS-0142`. Use `range(len(hosts))`.",
       make=lambda r: {"h": r.sample(D.HOSTS, r.randrange(2, 6))}, given=lambda v: f"hosts = {q(v['h'])}",
       solution='for i in range(len(hosts)):\n    print(f"{i + 1}. {hosts[i]}")',
       hints=["range(len(hosts)) gives the positions 0, 1, 2 ...", 'Print i + 1 and hosts[i]: f"{i + 1}. {hosts[i]}"'], v=2),
])

extend(L3, [
    Ex("4.3f", "write", "Big transfers", "`sizes` is a list of transfer sizes in bytes. Print how many are over 1,000,000.",
       make=lambda r: {"s": [r.choice([r.randrange(1_000, 900_000), r.randrange(1_000_001, 90_000_000)]) for _ in range(r.randrange(4, 10))]},
       given=lambda v: f"sizes = {q(v['s'])}",
       solution="count = 0\nfor s in sizes:\n    if s > 1000000:\n        count += 1\nprint(count)",
       hints=["A counter: 0 before the loop, += 1 inside an if.", "if s > 1000000: count += 1"],
       cases=[{"s": [1000000, 1000001]}], v=2),
    Ex("4.3g", "write", "Shortest session", "`durations` is a list of session lengths. Print the shortest one, using a loop (not `min()`).",
       make=lambda r: {"d": [r.randrange(1, 500) for _ in range(r.randrange(3, 9))]}, given=lambda v: f"durations = {q(v['d'])}",
       solution="low = durations[0]\nfor d in durations:\n    if d < low:\n        low = d\nprint(low)",
       hints=["Start with the first item; replace it whenever you find a smaller one.", "low = durations[0], then if d < low: low = d"],
       cases=[{"d": [5, 9, 7]}, {"d": [9, 7, 5]}], v=2),
    Ex("4.3h", "write", "Average risk", "`scores` is a list of risk scores. Print the average, rounded to 1 decimal place. Use a loop for the total (not `sum()`).",
       make=lambda r: {"s": [r.randrange(0, 11) for _ in range(r.randrange(3, 9))]}, given=lambda v: f"scores = {q(v['s'])}",
       solution="total = 0\nfor s in scores:\n    total += s\nprint(round(total / len(scores), 1))",
       hints=["Total first, then divide by how many there are: len(scores).", "print(round(total / len(scores), 1))"], v=2),
])

extend(L4, [
    Ex("4.4e", "write", "Password audit", "`guesses` is a wordlist and `password` is the real one. Try each guess in order. When you find it, print `found at attempt N` (counting from 1) and stop. If it's never found, print `not found`.",
       make=lambda r: (lambda w: {"g": w, "p": r.choice(w) if r.random() < 0.7 else "Tr0ub4dor&3"})(r.sample(["123456", "password", "qwerty", "letmein", "admin", "welcome", "monkey", "dragon", "Summer2026!"], 6)),
       given=lambda v: f"guesses = {q(v['g'])}\npassword = {q(v['p'])}",
       solution='attempt = 0\nfound = False\nfor g in guesses:\n    attempt += 1\n    if g == password:\n        print("found at attempt", attempt)\n        found = True\n        break\nif not found:\n    print("not found")',
       hints=["Count attempts as you go; break when it matches.", "Use a found = False flag to know afterwards whether to print not found."],
       cases=[{"g": ["a", "b", "c"], "p": "a"}, {"g": ["a", "b", "c"], "p": "c"}, {"g": ["a", "b"], "p": "z"}], v=2),
    Ex("4.4f", "write", "Count the real lines", "`lines` is a config file as a list of lines. Count the lines that are **not** blank and **don't** start with `#`, using `continue` to skip the others. Print the count.",
       make=lambda r: {"l": r.sample(["# firewall config", "", "allow 22", "allow 443", "# temp rule", "deny all", "", "log on", "#allow 23"], r.randrange(5, 9))},
       given=lambda v: f"lines = {q(v['l'])}",
       solution='count = 0\nfor line in lines:\n    if line == "" or line.startswith("#"):\n        continue\n    count += 1\nprint(count)',
       hints=["continue jumps straight to the next line.", 'if line == "" or line.startswith("#"): continue'], v=2),
    Ex("4.4g", "write", "Retries before giving up", "A client waits 1 second, then doubles the wait each retry. It gives up when the next wait would be over `max_wait`. Using `while`, print how many waits it does.",
       make=lambda r: {"m": r.choice([10, 30, 60, 100, 500, 1000])}, given=lambda v: f"max_wait = {v['m']}",
       solution="wait = 1\ncount = 0\nwhile wait <= max_wait:\n    count += 1\n    wait = wait * 2\nprint(count)",
       hints=["wait starts at 1; each round count += 1 and wait doubles.", "while wait <= max_wait:"],
       cases=[{"m": 1}, {"m": 8}, {"m": 9}], v=2),
])

extend(L5, [
    Ex("4.5e", "write", "Successful sources", "`log` holds SSH log lines. For every **Accepted** login, print the source IP (index 8 of the words).",
       make=lambda r: {"l": _log(r)}, given=lambda v: f"log = {q(v['l'])}",
       solution='for line in log.splitlines():\n    parts = line.split()\n    if parts[3] == "Accepted":\n        print(parts[8])',
       hints=["splitlines() gives the lines; split() each line into words.", 'The word "Accepted" is at index 3.'],
       cases=[{"l": "2026-01-02 03:04:05 sshd: Accepted password for maya from 10.0.0.5 port 50000\n2026-01-02 03:04:06 sshd: Failed password for bob from 10.0.0.6 port 50001"}], v=2),
    Ex("4.5f", "write", "Times of one user's failures", "`log` holds SSH log lines and `who` is a username. Print the time (index 1) of every **Failed** login for that user.",
       make=lambda r: _who_failed(r), given=lambda v: f"log = {q(v['l'])}\nwho = {q(v['w'])}",
       solution='for line in log.splitlines():\n    parts = line.split()\n    if parts[3] == "Failed" and parts[6] == who:\n        print(parts[1])',
       hints=["Two conditions: the result word and the user word.", 'if parts[3] == "Failed" and parts[6] == who:'], v=2),
    Ex("4.5g", "write", "Count by user", "`log` holds SSH log lines and `who` is a username. Print how many lines mention that user, then how many of those are failures, like `7 total, 4 failed`.",
       make=lambda r: (lambda l: {"l": l, "w": l.split("\n")[-1].split()[6]})(_log(r, 10)), given=lambda v: f"log = {q(v['l'])}\nwho = {q(v['w'])}",
       solution='total = 0\nfailed = 0\nfor line in log.splitlines():\n    parts = line.split()\n    if parts[6] == who:\n        total += 1\n        if parts[3] == "Failed":\n            failed += 1\nprint(f"{total} total, {failed} failed")',
       hints=["Two counters. The second one only counts inside the first check.", 'print(f"{total} total, {failed} failed")'], v=2),
])

# ------------------------------------------------------------------ 4.6 nested loops (new lesson)
L6 = Lesson("4.6", "Nested loops: every combination", """
A loop can sit inside another loop. The inner loop runs **all the way through** for every single round of the outer loop - so you get
every combination:

```python run
hosts = ["WS-0142", "SRV-WEB01"]
ports = [22, 443, 3389]
for host in hosts:
    for port in ports:
        print("check", host, port)
```

2 hosts x 3 ports = 6 checks. That's exactly what a port scanner or a password sprayer does: every target with every port, or every
account with every password.

`break` only leaves the loop it's in - the **inner** one. The outer loop carries on with its next item:

```python run
logs = ["login ok", "MALWARE found", "upload ok"]
words = ["malware", "ransom"]
for line in logs:
    for w in words:
        if w in line.lower():
            print("ALERT:", line)
            break
```

Watch where you put counters. A counter set to 0 **inside** the outer loop restarts for every outer item; set **before** both loops it
counts everything.
""", [
    Ex("4.6a", "write", "Every host, every port", "`hosts` and `ports` are lists. Print every combination as `host:port`, one per line - all of the first host's ports, then the next host's.",
       make=lambda r: {"h": r.sample(D.HOSTS, r.randrange(2, 4)), "p": r.sample([22, 80, 443, 445, 3389], r.randrange(2, 4))},
       given=lambda v: f"hosts = {q(v['h'])}\nports = {q(v['p'])}",
       solution='for h in hosts:\n    for p in ports:\n        print(f"{h}:{p}")',
       hints=["The ports loop goes inside the hosts loop.", 'print(f"{h}:{p}") in the inner loop.'], v=2),
    Ex("4.6b", "write", "Subnet sweep", "Print every address `10.0.<third>.<fourth>` for `third` from `a` to `b` inclusive and `fourth` from 1 to 3.",
       make=lambda r: (lambda a: {"a": a, "b": a + r.randrange(1, 3)})(r.randrange(0, 250)), given=lambda v: f"a = {v['a']}\nb = {v['b']}",
       solution='for third in range(a, b + 1):\n    for fourth in range(1, 4):\n        print(f"10.0.{third}.{fourth}")',
       hints=["Two range() loops, one inside the other. Inclusive means + 1 on the end.", "range(a, b + 1) outside, range(1, 4) inside."], v=2),
    Ex("4.6c", "write", "Blocklist match", "`ips` is a list of connections' source IPs and `blocklist` is a list of known-bad IPs. Using a loop inside a loop (not `in`), print each IP from `ips` that is on the blocklist.",
       make=lambda r: (lambda bad: {"bl": bad, "i": r.sample(bad, r.randrange(1, 3)) + [D.public_ip(r) for _ in range(r.randrange(2, 4))]})([D.public_ip(r) for _ in range(4)]),
       given=lambda v: f"ips = {q(v['i'])}\nblocklist = {q(v['bl'])}",
       solution="for ip in ips:\n    for bad in blocklist:\n        if ip == bad:\n            print(ip)",
       hints=["Compare every ip with every bad one.", "if ip == bad: print(ip) in the inner loop."], v=2),
    Ex("4.6d", "write", "Lines with any keyword", "`lines` is a list of log lines and `keywords` a list of words. Count the lines that contain **at least one** keyword (any capitals). Each line counts once, even if it has two keywords. Print the count.",
       make=lambda r: {"l": r.sample(["User maya ran mimikatz", "Backup finished", "RANSOM note dropped", "mimikatz and ransom tools seen", "Printer jam", "Login ok"], r.randrange(3, 6)),
                       "k": ["mimikatz", "ransom"]},
       given=lambda v: f"lines = {q(v['l'])}\nkeywords = {q(v['k'])}",
       solution="count = 0\nfor line in lines:\n    for k in keywords:\n        if k in line.lower():\n            count += 1\n            break\nprint(count)",
       hints=["break after the first keyword you find, so a line can't be counted twice.", "count += 1 then break, inside the if."],
       cases=[{"l": ["mimikatz and ransom tools seen"], "k": ["mimikatz", "ransom"]}], v=2),
    Ex("4.6e", "fix", "Fix the reset counter", "This should print how many failed logins there were in total across all the `days`, but it prints only the last day's count. Fix it.",
       make=lambda r: {"d": [[r.choice(["ok", "fail"]) for _ in range(r.randrange(2, 5))] for _ in range(r.randrange(2, 4))]},
       given=lambda v: f"days = {q(v['d'])}",
       solution='failed = 0\nfor day in days:\n    for result in day:\n        if result == "fail":\n            failed += 1\nprint(failed)',
       bug='for day in days:\n    failed = 0\n    for result in day:\n        if result == "fail":\n            failed += 1\nprint(failed)\n',
       hints=["Where does failed get set back to 0?", "Move failed = 0 above both loops."],
       cases=[{"d": [["fail"], ["ok"]]}], v=2),
], key=["A loop inside a loop runs the inner one fully for each outer item", "break only leaves the inner loop", "Counter before both loops = total; inside the outer loop = per item"], v=2)

# ------------------------------------------------------------------ 4.7 unit review
L7 = Lesson("4.7", "Unit review: loop drills", """
No new reading - just reps. Every one is a loop you'll write again and again in real scripts: go through a list or a log, check each
item, and count, total, find or print what matters.
""", [
    Ex("4.7a", "write", "Risky ports", "`ports` is a list of open ports. Print each one that's in `[21, 23, 445, 3389]`, one per line, then the number found as `risky: N`.",
       make=lambda r: {"p": r.sample([21, 22, 23, 80, 443, 445, 3389, 8080], r.randrange(3, 7))}, given=lambda v: f"ports = {q(v['p'])}",
       solution='count = 0\nfor p in ports:\n    if p in [21, 23, 445, 3389]:\n        print(p)\n        count += 1\nprint("risky:", count)',
       hints=["Print and count inside the same if.", 'print("risky:", count) after the loop.'], v=2),
    Ex("4.7b", "write", "Total megabytes", "`transfers` is a list of byte counts. Print the total in megabytes (1024 x 1024 bytes), rounded to 2 decimal places. Use a loop for the total.",
       make=lambda r: {"t": [r.randrange(10_000, 50_000_000) for _ in range(r.randrange(3, 8))]}, given=lambda v: f"transfers = {q(v['t'])}",
       solution="total = 0\nfor t in transfers:\n    total += t\nprint(round(total / 1024 / 1024, 2))",
       hints=["Add them up first, convert once at the end.", "print(round(total / 1024 / 1024, 2))"], v=2),
    Ex("4.7c", "write", "First critical", "`alerts` is a list of severities in the order they arrived. Print the position (counting from 1) of the first `critical`, then stop. If there isn't one, print `none`.",
       make=lambda r: {"a": [r.choice(D.SEVERITIES) for _ in range(r.randrange(3, 8))]}, given=lambda v: f"alerts = {q(v['a'])}",
       solution='found = False\nfor i in range(len(alerts)):\n    if alerts[i] == "critical":\n        print(i + 1)\n        found = True\n        break\nif not found:\n    print("none")',
       hints=["range(len(alerts)) gives positions; i + 1 counts from 1.", "break after printing; a found flag tells you whether to print none."],
       cases=[{"a": ["critical", "low"]}, {"a": ["low", "high"]}, {"a": ["low", "critical", "critical"]}], v=2),
    Ex("4.7d", "write", "Longest username", "`users` is a list of usernames. Print the longest one. If two tie, print the one that comes first. Use a loop (not `max()`).",
       make=lambda r: {"u": D.users(r, r.randrange(3, 7))}, given=lambda v: f"users = {q(v['u'])}",
       solution="best = users[0]\nfor u in users:\n    if len(u) > len(best):\n        best = u\nprint(best)",
       hints=["Compare lengths with len(). Only replace when strictly longer, so ties keep the first.", "if len(u) > len(best): best = u"],
       cases=[{"u": ["ana", "bob", "cara"]}, {"u": ["dave", "erin", "al"]}], v=2),
    Ex("4.7e", "write", "Sources per result", "`log` holds SSH log lines. Count the **Failed** and the **Accepted** lines and print them as `failed: N accepted: M`.",
       make=lambda r: {"l": _log(r)}, given=lambda v: f"log = {q(v['l'])}",
       solution='failed = 0\naccepted = 0\nfor line in log.splitlines():\n    if " Failed " in line:\n        failed += 1\n    elif " Accepted " in line:\n        accepted += 1\nprint("failed:", failed, "accepted:", accepted)',
       hints=["Two counters, one if/elif.", 'print("failed:", failed, "accepted:", accepted)'], v=2),
    Ex("4.7f", "write", "Lockout simulation", "An account locks after `limit` failures in a row; a success resets the count. `results` is a list of `ok`/`fail`. Print `locked at attempt N` (counting from 1) when it locks and stop; if it never locks, print `never locked`.",
       make=lambda r: {"r": [r.choice(["fail", "fail", "ok"]) for _ in range(r.randrange(5, 12))], "n": r.choice([3, 4])},
       given=lambda v: f"results = {q(v['r'])}\nlimit = {v['n']}",
       solution='streak = 0\nlocked = False\nfor i in range(len(results)):\n    if results[i] == "fail":\n        streak += 1\n    else:\n        streak = 0\n    if streak == limit:\n        print("locked at attempt", i + 1)\n        locked = True\n        break\nif not locked:\n    print("never locked")',
       hints=["Keep a streak counter: +1 on fail, back to 0 on ok.", "When the streak reaches limit, print and break."],
       cases=[{"r": ["fail", "fail", "ok", "fail"], "n": 2}, {"r": ["fail", "fail", "fail"], "n": 3}, {"r": ["fail", "ok", "fail", "ok"], "n": 2}], v=2),
], key=["Every lesson in Unit 4 together: loop, check, count, total, find, stop"], v=2)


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
            [L1, L2, L3, L4, L5, L6, L7], P4)
