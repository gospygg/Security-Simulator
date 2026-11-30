"""Unit 5 - Lists and tuples: collecting, filtering, sorting and ranking."""
from .course import Ex, Lesson, Unit, q
from . import data as D

# ------------------------------------------------------------------ 5.1 list basics
L1 = Lesson("5.1", "Lists: the basics", """
A **list** holds several values in order. Square brackets, commas between:

```python run
blocked = ["203.0.113.9", "198.51.100.4"]
print(blocked[0])        # first item - indexes work like strings
print(len(blocked))      # how many items
blocked.append("192.0.2.77")    # add to the end
print(blocked)
print("198.51.100.4" in blocked)
```

Lists can hold anything: strings, numbers, even other lists. Unlike strings, lists can be **changed** in place:

```python run
ports = [22, 80, 443]
ports[1] = 8080          # replace the item at index 1
ports.remove(22)         # remove the first matching value
print(ports)
```

| Operation | Does |
|---|---|
| `lst.append(x)` | add `x` to the end |
| `lst.insert(i, x)` | put `x` at position `i` |
| `lst.remove(x)` | remove the first `x` (error if missing) |
| `lst.pop()` | remove and give back the last item |
| `x in lst` | True/False |
| `lst.index(x)` | position of `x` |
| `lst.count(x)` | how many times `x` appears |
""", [
    Ex("5.1a", "write", "Add to the blocklist", "`blocklist` is a list of IPs and `new_ip` an IP to block. Add `new_ip` to the end of the list, then print how many IPs are now on it.",
       make=lambda r: {"b": [D.public_ip(r) for _ in range(r.randrange(1, 6))], "n": D.public_ip(r)}, given=lambda v: f"blocklist = {q(v['b'])}\nnew_ip = {q(v['n'])}",
       solution="blocklist.append(new_ip)\nprint(len(blocklist))", hints=["append() adds to the end.", "Then print(len(blocklist))."]),
    Ex("5.1b", "write", "Already blocked?", "Print `already blocked` if `ip` is in `blocklist`, otherwise add it and print `added`.",
       make=lambda r: (lambda b: {"b": b, "i": r.choice(b + [D.public_ip(r)])})([D.public_ip(r) for _ in range(r.randrange(2, 5))]),
       given=lambda v: f"blocklist = {q(v['b'])}\nip = {q(v['i'])}",
       solution='if ip in blocklist:\n    print("already blocked")\nelse:\n    blocklist.append(ip)\n    print("added")',
       hints=["Check with in first.", "else: append, then print."], probe="print(len(blocklist))",
       cases=[{"b": ["1.1.1.1", "2.2.2.2"], "i": "2.2.2.2"}, {"b": ["1.1.1.1"], "i": "3.3.3.3"}]),
    Ex("5.1c", "write", "How many times?", "`alerts` is a list of host names, one per alert. Print how many alerts `host` had, using a list method.",
       make=lambda r: (lambda hs: {"a": [r.choice(hs) for _ in range(r.randrange(5, 14))], "h": hs[0]})(r.sample(D.HOSTS, 3)),
       given=lambda v: f"alerts = {q(v['a'])}\nhost = {q(v['h'])}", solution="print(alerts.count(host))", hints=["Lists have a count() method too.", "print(alerts.count(host))"]),
    Ex("5.1d", "predict", "Change the list", "Type exactly what this prints.",
       make=lambda r: {"p": r.sample([21, 22, 23, 80, 443, 3389], 3)},
       code=lambda v: f"ports = {q(v['p'])}\nports.append(8080)\nports[0] = 1\nprint(ports)\nprint(ports.pop())\nprint(len(ports))"),
], key=["lst[i], len(lst), x in lst", "append(x), insert(i, x), remove(x), pop()", "Lists can be changed in place (strings can't)"])

# ------------------------------------------------------------------ 5.2 building lists in a loop
L2 = Lesson("5.2", "Building lists in a loop", """
A very common pattern: start with an **empty list**, loop over something, and `append` the items you want to keep.

```python run
codes = [200, 404, 500, 200, 403, 502]
errors = []
for c in codes:
    if c >= 400:
        errors.append(c)
print(errors)
```

You can also build **new values** as you go:

```python run
domains = ["Example.COM", "evil.test", "Contoso.Local"]
clean = []
for d in domains:
    clean.append(d.lower())
print(clean)
```

And keep only the **first time** you see something (de-duplicating while keeping the order):

```python run
ips = ["10.0.0.5", "8.8.8.8", "10.0.0.5", "1.1.1.1", "8.8.8.8"]
unique = []
for ip in ips:
    if ip not in unique:
        unique.append(ip)
print(unique)
```
""", [
    Ex("5.2a", "write", "Collect the failures", "`results` is a list of login results like `\"fail:alice\"` or `\"ok:bob\"`. Build a list of just the users whose result was `fail`, then print the list.",
       make=lambda r: {"x": [f"{r.choice(['ok', 'fail'])}:{D.user(r)}" for _ in range(r.randrange(4, 10))]}, given=lambda v: f"results = {q(v['x'])}",
       solution='failed = []\nfor x in results:\n    parts = x.split(":")\n    if parts[0] == "fail":\n        failed.append(parts[1])\nprint(failed)',
       hints=["Start with failed = [].", 'Split each item on ":" - index 0 is the status, index 1 the user.', 'If the status is "fail", append the user.']),
    Ex("5.2b", "write", "Unique IPs, in order", "`ips` is a list with repeats. Print a list of each IP once, in the order they first appear.",
       make=lambda r: (lambda pool: {"i": [r.choice(pool) for _ in range(r.randrange(5, 12))]})([D.ip(r) for _ in range(4)]), given=lambda v: f"ips = {q(v['i'])}",
       solution="unique = []\nfor ip in ips:\n    if ip not in unique:\n        unique.append(ip)\nprint(unique)", hints=["Start with an empty list.", "Only append an IP if it's not in the list yet."]),
    Ex("5.2c", "write", "Defang them all", "Build a new list with every URL in `urls` defanged (`http` → `hxxp`, `.` → `[.]`), then print each one on its own line.",
       make=lambda r: {"u": [D.url(r, True) for _ in range(r.randrange(2, 5))]}, given=lambda v: f"urls = {q(v['u'])}",
       solution='safe = []\nfor u in urls:\n    safe.append(u.replace("http", "hxxp").replace(".", "[.]"))\nfor s in safe:\n    print(s)',
       hints=["Loop, defang with replace(), append to a new list.", "Then loop over the new list to print."]),
    Ex("5.2d", "fix", "Fix the shared list", "This should give a list of the long passwords (12+ characters), but the list only ever has one item. Fix it.",
       make=lambda r: {"p": ["".join(r.choice("abcdefXYZ123!@") for _ in range(r.randrange(6, 18))) for _ in range(r.randrange(4, 8))]}, given=lambda v: f"passwords = {q(v['p'])}",
       solution="long_ones = []\nfor p in passwords:\n    if len(p) >= 12:\n        long_ones.append(p)\nprint(long_ones)",
       bug="for p in passwords:\n    long_ones = []\n    if len(p) >= 12:\n        long_ones.append(p)\nprint(long_ones)\n",
       hints=["How many times does long_ones = [] run?", "Create the empty list once, before the loop."], cases=[{"p": ["aaaaaaaaaaaaa", "bbbbbbbbbbbbbbb", "x"]}]),
], key=["Start empty: items = []", "Loop + if + append = filter", "if x not in items: items.append(x) = unique, in order"])

# ------------------------------------------------------------------ 5.3 sorting, sum, min, max
L3 = Lesson("5.3", "Sorting, sum(), min() and max()", """
Python has built-ins that do the loop patterns from Unit 4 for you:

```python run
sizes = [1200, 560, 98000, 4300]
print(sum(sizes), min(sizes), max(sizes))
print(sum(sizes) / len(sizes))     # the average
```

`sorted()` gives a **new** sorted list; `.sort()` sorts the list **in place** (and gives back nothing):

```python run
ips = ["10.0.0.9", "10.0.0.10", "10.0.0.2"]
print(sorted(ips))                 # text sorts character by character!
scores = [7.5, 9.8, 4.3]
print(sorted(scores, reverse=True))
```

Notice `"10.0.0.10"` sorts before `"10.0.0.2"`: strings compare character by character, and `"1" < "2"`. Numbers sort as numbers.

`key=` tells `sorted()` what to sort **by**. `key=len` sorts by length:

```python run
names = ["administrator", "root", "svc_backup", "bob"]
print(sorted(names, key=len))
```
""", [
    Ex("5.3a", "write", "Transfer stats", "`sizes` is a list of transfer sizes. Print the total, the smallest and the largest on one line, separated by spaces (use `sum`, `min`, `max`).",
       make=lambda r: {"s": [r.randrange(10, 99999) for _ in range(r.randrange(3, 10))]}, given=lambda v: f"sizes = {q(v['s'])}",
       solution="print(sum(sizes), min(sizes), max(sizes))", hints=["All three are built in.", "print(sum(sizes), min(sizes), max(sizes))"]),
    Ex("5.3b", "write", "Average CVSS", "`scores` is a list of CVSS scores. Print the average, rounded to 1 decimal place.",
       make=lambda r: {"s": [round(r.uniform(1, 10), 1) for _ in range(r.randrange(3, 9))]}, given=lambda v: f"scores = {q(v['s'])}",
       solution="print(round(sum(scores) / len(scores), 1))", hints=["Average = sum / count.", "round(sum(scores) / len(scores), 1)"]),
    Ex("5.3c", "write", "Worst first", "Print the list `scores` sorted from highest to lowest.",
       make=lambda r: {"s": [round(r.uniform(1, 10), 1) for _ in range(r.randrange(3, 9))]}, given=lambda v: f"scores = {q(v['s'])}",
       solution="print(sorted(scores, reverse=True))", hints=["sorted() gives a sorted copy.", "reverse=True for highest first."]),
    Ex("5.3d", "write", "Longest usernames", "Print the usernames in `users` sorted by length, shortest first.",
       make=lambda r: {"u": r.sample(D.FIRST + D.SVC, r.randrange(3, 7))}, given=lambda v: f"users = {q(v['u'])}",
       solution="print(sorted(users, key=len))", hints=["sorted() can sort by something else with key=.", "sorted(users, key=len)"]),
    Ex("5.3e", "mcq", "sort() vs sorted()", "What does this print?\n\n```python\nports = [443, 22, 80]\nresult = ports.sort()\nprint(result)\n```",
       options=["None", "[22, 80, 443]", "[443, 22, 80]", "An error"], answer=0,
       why=".sort() sorts the list in place and returns None. Use sorted(ports) when you want the sorted list back."),
], key=["sum(), min(), max(), len()", "sorted(lst) = new list; lst.sort() = in place, returns None", "reverse=True for descending; key=len (or a function) to sort by something else"])

# ------------------------------------------------------------------ 5.4 slicing and top N
L4 = Lesson("5.4", "Slicing lists and the top N", """
Lists slice exactly like strings: `lst[start:end]`, end not included.

```python run
events = ["e1", "e2", "e3", "e4", "e5", "e6"]
print(events[:3])     # first 3
print(events[-2:])    # last 2
print(events[1:4])
```

Sorting plus slicing gives you **top N** lists, the backbone of every "top talkers" or "worst offenders" report:

```python run
bytes_out = [5200, 130, 98000, 4300, 77000, 610]
top3 = sorted(bytes_out, reverse=True)[:3]
print(top3)
```

`lst[::-1]` is the whole list backwards (a slice with a step of -1) - handy for "newest first" when a log is oldest first.
""", [
    Ex("5.4a", "write", "Top 3 transfers", "Print the 3 largest values in `transfers`, largest first, as a list.",
       make=lambda r: {"t": [r.randrange(100, 900000) for _ in range(r.randrange(4, 10))]}, given=lambda v: f"transfers = {q(v['t'])}",
       solution="print(sorted(transfers, reverse=True)[:3])", hints=["Sort high to low, then slice the first 3.", "sorted(transfers, reverse=True)[:3]"]),
    Ex("5.4b", "write", "Newest first", "`events` is in time order, oldest first. Print the last 3 events, newest first, one per line.",
       make=lambda r: {"e": [f"{D.time_str(r, h)} {r.choice(D.EVENTS)}" for h in sorted(r.sample(range(24), r.randrange(4, 9)))]}, given=lambda v: f"events = {q(v['e'])}",
       solution="for e in events[-3:][::-1]:\n    print(e)", hints=["events[-3:] is the last 3.", "[::-1] reverses a list. Loop over the result to print."]),
    Ex("5.4c", "predict", "Slices of a list", "Type exactly what this prints.",
       make=lambda r: {"n": r.sample(range(1, 30), 6)},
       code=lambda v: f"n = {q(v['n'])}\nprint(n[:2])\nprint(n[-1])\nprint(sorted(n)[-2:])"),
], key=["lst[:n] first n, lst[-n:] last n", "Top N: sorted(lst, reverse=True)[:n]", "lst[::-1] reverses"])

# ------------------------------------------------------------------ 5.5 tuples, unpacking, enumerate, zip
L5 = Lesson("5.5", "Tuples, unpacking, enumerate() and zip()", """
A **tuple** is like a list that can't be changed, written with round brackets. Use it for a fixed group of values that belong together:

```python run
conn = ("203.0.113.9", 4444, "tcp")
print(conn[0], conn[1])
```

**Unpacking** puts each part into its own variable, which makes loops over pairs very readable:

```python run
flows = [("10.0.0.5", 443), ("10.0.0.7", 4444), ("10.0.0.5", 22)]
for ip, port in flows:
    if port == 4444:
        print("Suspicious port from", ip)
```

`enumerate()` gives you a counter with each item; `zip()` walks two lists side by side:

```python run
for i, host in enumerate(["WS-01", "WS-02"], start=1):
    print(i, host)

users = ["alice", "bob"]
fails = [3, 12]
for u, f in zip(users, fails):
    print(f"{u}: {f}")
```

Sorting tuples with `key=` lets you rank by any part. `lambda` makes a tiny one-line function for the key:

```python run
flows = [("a", 300), ("b", 9000), ("c", 45)]
print(sorted(flows, key=lambda f: f[1], reverse=True))
```
""", [
    Ex("5.5a", "write", "Unpack the flows", "`flows` is a list of `(ip, port)` tuples. Print `ip:port` for each one, e.g. `10.0.0.5:443`.",
       make=lambda r: {"f": [(D.private_ip(r), D.port(r)) for _ in range(r.randrange(2, 6))]}, given=lambda v: f"flows = {q(v['f'])}",
       solution='for ip, port in flows:\n    print(f"{ip}:{port}")', hints=["for ip, port in flows: unpacks each tuple.", 'print(f"{ip}:{port}")']),
    Ex("5.5b", "write", "Numbered findings", "Print each finding in `findings` numbered from 1, like `1. <finding>`. Use `enumerate`.",
       make=lambda r: {"f": r.sample(["Telnet enabled", "SMBv1 enabled", "Default credentials", "Expired TLS certificate", "Open RDP to internet", "Missing patches"], r.randrange(2, 5))},
       given=lambda v: f"findings = {q(v['f'])}", solution='for i, f in enumerate(findings, start=1):\n    print(f"{i}. {f}")',
       hints=["enumerate(findings, start=1) gives (number, item) pairs.", 'print(f"{i}. {f}")']),
    Ex("5.5c", "write", "Pair them up", "`hosts` and `owners` are lists of the same length. Print `<host> -> <owner>` for each pair. Use `zip`.",
       make=lambda r: (lambda n: {"h": r.sample(D.HOSTS, n), "o": D.users(r, n)})(r.randrange(2, 5)), given=lambda v: f"hosts = {q(v['h'])}\nowners = {q(v['o'])}",
       solution='for h, o in zip(hosts, owners):\n    print(f"{h} -> {o}")', hints=["zip(hosts, owners) walks both lists together.", 'for h, o in zip(...): print(f"{h} -> {o}")']),
    Ex("5.5d", "write", "Biggest flow", "`flows` is a list of `(ip, bytes)` tuples. Print the IP with the most bytes. Use `max()` with `key=`.",
       make=lambda r: {"f": [(D.ip(r), r.randrange(100, 900000)) for _ in range(r.randrange(3, 7))]}, given=lambda v: f"flows = {q(v['f'])}",
       solution="print(max(flows, key=lambda f: f[1])[0])", hints=["max() takes key= too.", "max(flows, key=lambda f: f[1]) gives the whole tuple; [0] is its IP."]),
], key=["Tuples: (a, b) - fixed, can't change", "Unpack: for ip, port in pairs:", "enumerate(lst, start=1) counts; zip(a, b) pairs up",
        "Sort/max by a part: key=lambda t: t[1]"])

# ------------------------------------------------------------------ 5.6 list comprehensions
L6 = Lesson("5.6", "List comprehensions", """
A **list comprehension** builds a list in one line. It's the loop-append pattern, written backwards:

```python
result = []
for x in items:
    if condition:
        result.append(expression)
```

becomes

```python
result = [expression for x in items if condition]
```

```python run
codes = [200, 404, 500, 200, 403]
errors = [c for c in codes if c >= 400]
print(errors)

users = ["Alice", "BOB", "Carol"]
print([u.lower() for u in users])
```

The `if` part is optional. Comprehensions are great for short, simple transformations. When the logic gets longer than one easy-to-read line,
go back to a normal loop - readable beats clever.
""", [
    Ex("5.6a", "write", "Only the admins", "Using a list comprehension, print a list of the names in `users` that start with `adm`.",
       make=lambda r: {"u": r.sample(["admin", "adm_bob", "alice", "administrator", "bob", "adm_svc", "carol", "dave"], r.randrange(3, 7))}, given=lambda v: f"users = {q(v['u'])}",
       solution='print([u for u in users if u.startswith("adm")])', hints=["[u for u in users if ...]", 'The condition is u.startswith("adm").']),
    Ex("5.6b", "write", "Ports as text", "`ports` is a list of numbers. Print them joined into one string with commas (like `22,80,443`). A comprehension turns each into a string first.",
       make=lambda r: {"p": r.sample(list(D.PORTS), r.randrange(2, 7))}, given=lambda v: f"ports = {q(v['p'])}",
       solution='print(",".join([str(p) for p in ports]))', hints=["join() needs strings: [str(p) for p in ports]", '",".join(...) glues them with commas.']),
    Ex("5.6c", "write", "Big transfers in KB", "Print a list of every value in `sizes` over 10000 bytes, converted to KB (divide by 1024, round to 1 place).",
       make=lambda r: {"s": [r.randrange(500, 90000) for _ in range(r.randrange(4, 9))]}, given=lambda v: f"sizes = {q(v['s'])}",
       solution="print([round(s / 1024, 1) for s in sizes if s > 10000])", hints=["Expression first, then the for, then the if.", "[round(s / 1024, 1) for s in sizes if s > 10000]"]),
    Ex("5.6d", "predict", "Read the comprehension", "Type exactly what this prints.",
       make=lambda r: {"n": r.sample(range(1, 12), 5)}, code=lambda v: f"n = {q(v['n'])}\nprint([x * 2 for x in n if x % 2 == 1])"),
], key=["[expr for x in items if cond]", "Same as loop + if + append, in one line", "If it gets hard to read, use a normal loop"])

# ------------------------------------------------------------------ Unit 5 project
def _p5_make(r):
    return {"f": [(D.ip(r), r.randrange(200, 3_000_000)) for _ in range(r.randrange(6, 12))], "lim": r.choice([500_000, 1_000_000, 750_000])}


P5 = Ex("p5", "write", "Project: Top talkers", """
`flows` is a list of `(ip, bytes)` tuples from the firewall - one per connection, so the same IP can appear more than once. `limit` is the
alert threshold in bytes.

Print:

1. `Connections: N` - how many flows there are
2. `Total: N bytes` - with thousands separators (`{n:,}`)
3. `Top 3:` then the 3 biggest flows, biggest first, each as `  <ip> <bytes>` (two spaces in front, bytes with separators)
4. `Unique IPs: N` - how many different IPs appear
5. `Over limit:` then every IP that has a single flow over `limit`, each once, in the order first seen, joined with `, `
   (or `none` if there aren't any)
""", make=_p5_make, given=lambda v: f"flows = {q(v['f'])}\nlimit = {v['lim']}",
       solution='print(f"Connections: {len(flows)}")\ntotal = sum([b for ip, b in flows])\nprint(f"Total: {total:,} bytes")\nprint("Top 3:")\n'
                'for ip, b in sorted(flows, key=lambda f: f[1], reverse=True)[:3]:\n    print(f"  {ip} {b:,}")\nips = []\nfor ip, b in flows:\n'
                '    if ip not in ips:\n        ips.append(ip)\nprint(f"Unique IPs: {len(ips)}")\nbig = []\nfor ip, b in flows:\n    if b > limit and ip not in big:\n'
                '        big.append(ip)\nif big:\n    print("Over limit: " + ", ".join(big))\nelse:\n    print("Over limit: none")',
       steps=["Count and total the flows", "Sort by bytes (key=lambda...) and slice the top 3", "Build a list of unique IPs", "Build the over-limit list (each IP once)",
              "Print none when the over-limit list is empty"],
       hints=["sum([b for ip, b in flows]) totals the bytes.", "sorted(flows, key=lambda f: f[1], reverse=True)[:3]", 'An empty list is falsy: if big: ... else: print("Over limit: none")'],
       project=True, cases=[{"f": [("1.1.1.1", 10), ("2.2.2.2", 20)], "lim": 1000}, {"f": [("1.1.1.1", 5000), ("1.1.1.1", 9000), ("2.2.2.2", 20)], "lim": 1000}])

UNIT = Unit(5, "Lists and tuples", "Collect, filter, sort and rank: the tools behind every 'top 10' and every list of indicators.",
            [L1, L2, L3, L4, L5, L6], P5)
