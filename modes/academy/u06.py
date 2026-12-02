"""Unit 6 - Dictionaries and sets: counting per user/IP, grouping, de-duplicating and comparing indicator lists."""
from .course import Ex, Lesson, Unit, q, extend
from . import data as D


def _auth(r, n=None):
    ips = [D.public_ip(r) for _ in range(3)]
    users = ["root", "admin"] + D.users(r, 2)
    return [D.auth_line(r, ok=r.random() > 0.6, who=r.choice(users), src=r.choice(ips)) for _ in range(n or r.randrange(6, 14))]


# ------------------------------------------------------------------ 6.1 dict basics
L1 = Lesson("6.1", "Dictionaries", """
A **dictionary** (dict) maps **keys** to **values**, like a phone book: look up a name, get a number. Curly braces, `key: value` pairs:

```python run
owners = {"WS-0142": "alice", "SRV-DC01": "it-ops", "LT-2210": "bob"}
print(owners["SRV-DC01"])      # look up by key
owners["KIOSK-07"] = "facilities"   # add (or replace) a key
print(len(owners))
print("LT-2210" in owners)     # in checks the KEYS
```

Keys must be unique (setting an existing key replaces its value) and are usually strings or numbers. Values can be anything - numbers,
strings, lists, even other dicts.

Looking up a key that isn't there is a `KeyError`. Check with `in` first, or use `.get()` (next lesson).

Dicts are perfect for lookups: port → service, host → owner, IOC → description.

```python run
services = {22: "ssh", 80: "http", 443: "https", 3389: "rdp"}
for port in [443, 22, 3389]:
    print(port, services[port])
```
""", [
    Ex("6.1a", "write", "Who owns it?", "`owners` maps host names to owners. Print the owner of `host`.",
       make=lambda r: (lambda hs: {"o": {h: D.user(r) for h in hs}, "h": r.choice(hs)})(r.sample(D.HOSTS, 4)),
       given=lambda v: f"owners = {q(v['o'])}\nhost = {q(v['h'])}", solution="print(owners[host])", hints=["Look up a value with dict[key].", "print(owners[host])"]),
    Ex("6.1b", "write", "Add a mapping", "`services` maps port numbers to names. Add port `port` with the name `name`, then print how many entries there are and then the dict.",
       make=lambda r: {"s": {22: "ssh", 80: "http"}, "p": r.choice([445, 3389, 5900, 1433]), "n": r.choice(["smb", "rdp", "vnc", "mssql"])},
       given=lambda v: f"services = {q(v['s'])}\nport = {v['p']}\nname = {q(v['n'])}", solution="services[port] = name\nprint(len(services))\nprint(services)",
       hints=["Assign to a new key: services[port] = name", "Then print len() and the dict."]),
    Ex("6.1c", "write", "Known or unknown?", "`known` maps IPs to descriptions. Print the description of `ip` if it's in `known`, otherwise `unknown`.",
       make=lambda r: (lambda ips: {"k": {ips[0]: "Office VPN", ips[1]: "Mail relay", ips[2]: "Scanner"}, "i": r.choice(ips + [D.public_ip(r)])})([D.ip(r) for _ in range(3)]),
       given=lambda v: f"known = {q(v['k'])}\nip = {q(v['i'])}", solution='if ip in known:\n    print(known[ip])\nelse:\n    print("unknown")',
       hints=["in checks the keys.", 'if ip in known: print(known[ip]) else: print("unknown")'],
       cases=[{"k": {"1.1.1.1": "x"}, "i": "1.1.1.1"}, {"k": {"1.1.1.1": "x"}, "i": "2.2.2.2"}]),
    Ex("6.1d", "predict", "Dict lookups", "Type exactly what this prints.",
       make=lambda r: {"a": r.randrange(1, 9), "b": r.randrange(1, 9)},
       code=lambda v: f"d = {{\"ssh\": {v['a']}, \"rdp\": {v['b']}}}\nd[\"ssh\"] = d[\"ssh\"] + 1\nd[\"smb\"] = 0\nprint(d)\nprint(len(d))"),
], key=["{key: value, ...}", "d[key] looks up (KeyError if missing); d[key] = value adds/replaces", "key in d checks the keys"])

# ------------------------------------------------------------------ 6.2 get and counting
L2 = Lesson("6.2", ".get() and counting with a dict", """
`d.get(key, default)` gives the value, or `default` if the key isn't there - no `KeyError`:

```python run
services = {22: "ssh", 443: "https"}
print(services.get(22, "unknown"))
print(services.get(4444, "unknown"))
```

That makes `.get()` perfect for **counting**: one count per key, no matter how many different keys there are.

```python run
events = ["alice", "bob", "alice", "root", "alice", "root"]
counts = {}
for user in events:
    counts[user] = counts.get(user, 0) + 1
print(counts)
```

Read the counting line as: "this user's count is whatever it was (or 0 the first time), plus one". It's one of the most useful lines in
security scripting: failures per user, hits per IP, alerts per host.
""", [
    Ex("6.2a", "write", "Hits per IP", "`hits` is a list of source IPs, one per request. Build a dict counting how many times each IP appears, then print it.",
       make=lambda r: (lambda pool: {"h": [r.choice(pool) for _ in range(r.randrange(5, 14))]})([D.ip(r) for _ in range(3)]), given=lambda v: f"hits = {q(v['h'])}",
       solution="counts = {}\nfor ip in hits:\n    counts[ip] = counts.get(ip, 0) + 1\nprint(counts)", hints=["Start with counts = {}.", "counts[ip] = counts.get(ip, 0) + 1"]),
    Ex("6.2b", "write", "Port names with a default", "`services` maps ports to names. For each port in `ports`, print `<port> <name>`, using `unknown` for ports not in the dict.",
       make=lambda r: {"p": r.sample([22, 80, 443, 445, 3389, 4444, 8443, 31337], r.randrange(3, 6))}, given=lambda v: "services = " + q({p: n for p, n in D.PORTS.items() if p in (22, 80, 443, 445, 3389)}) + f"\nports = {q(v['p'])}",
       solution='for p in ports:\n    print(p, services.get(p, "unknown"))', hints=['services.get(p, "unknown")', "Loop over ports and print each."]),
    Ex("6.2c", "write", "Failures per user", "`log` holds SSH log lines. Count the **Failed** logins per user (`parts[6]`) in a dict and print it.",
       make=lambda r: {"l": _auth(r)}, given=lambda v: "log = " + q("\n".join(v["l"])),
       solution='fails = {}\nfor line in log.splitlines():\n    parts = line.split()\n    if parts[3] == "Failed":\n        fails[parts[6]] = fails.get(parts[6], 0) + 1\nprint(fails)',
       hints=["Loop over the lines; only count Failed ones.", "fails[user] = fails.get(user, 0) + 1"]),
    Ex("6.2d", "fix", "Fix the KeyError", "This counts alerts per host but crashes with a KeyError. Fix it.",
       make=lambda r: {"a": [r.choice(D.HOSTS[:4]) for _ in range(r.randrange(4, 10))]}, given=lambda v: f"alerts = {q(v['a'])}",
       solution="counts = {}\nfor h in alerts:\n    counts[h] = counts.get(h, 0) + 1\nprint(counts)", bug="counts = {}\nfor h in alerts:\n    counts[h] = counts[h] + 1\nprint(counts)\n",
       hints=["The first time a host appears, counts[h] doesn't exist yet.", "Use counts.get(h, 0) instead of counts[h] on the right-hand side."]),
], key=["d.get(key, default) - no KeyError", "Counting: counts[k] = counts.get(k, 0) + 1", "Start with an empty dict: counts = {}"])

# ------------------------------------------------------------------ 6.3 looping and sorting dicts
L3 = Lesson("6.3", "Looping over dicts and ranking by count", """
Looping over a dict gives its **keys**. `.items()` gives `(key, value)` pairs, which you unpack:

```python run
fails = {"root": 14, "alice": 2, "admin": 9}
for user, n in fails.items():
    print(f"{user:<8}{n:>4}")
```

`.keys()` and `.values()` give just one side: `sum(fails.values())` is the total.

To **rank** by count, sort the items by their value (the second part of each pair):

```python run
fails = {"root": 14, "alice": 2, "admin": 9}
ranked = sorted(fails.items(), key=lambda kv: kv[1], reverse=True)
for user, n in ranked:
    print(user, n)
print("Worst:", ranked[0][0])
```

That one `sorted(..., key=lambda kv: kv[1], reverse=True)` line turns any counting dict into a top-N report.
""", [
    Ex("6.3a", "write", "Print the table", "`counts` maps hosts to alert counts. Print each as `<host>: <count>`, one per line, in the dict's order.",
       make=lambda r: {"c": {h: r.randrange(1, 40) for h in r.sample(D.HOSTS, r.randrange(2, 6))}}, given=lambda v: f"counts = {q(v['c'])}",
       solution='for host, n in counts.items():\n    print(f"{host}: {n}")', hints=[".items() gives (key, value) pairs.", 'for host, n in counts.items(): print(f"{host}: {n}")']),
    Ex("6.3b", "write", "Total and worst", "`fails` maps users to failure counts. Print the total of all failures, then on the next line the user with the most.",
       make=lambda r: {"f": dict(zip(D.users(r, 4), r.sample(range(1, 60), 4)))}, given=lambda v: f"fails = {q(v['f'])}",
       solution="print(sum(fails.values()))\nprint(max(fails.items(), key=lambda kv: kv[1])[0])",
       hints=["sum(fails.values()) totals them.", "max(fails.items(), key=lambda kv: kv[1]) gives the (user, count) pair with the biggest count."]),
    Ex("6.3c", "write", "Top 3 IPs", "`hits` maps IPs to request counts. Print the top 3 as `<ip> <count>`, biggest first.",
       make=lambda r: {"h": dict(zip([D.ip(r) for _ in range(6)], r.sample(range(1, 500), 6)))}, given=lambda v: f"hits = {q(v['h'])}",
       solution="for ip, n in sorted(hits.items(), key=lambda kv: kv[1], reverse=True)[:3]:\n    print(ip, n)",
       hints=["Sort the items by value, biggest first.", "sorted(hits.items(), key=lambda kv: kv[1], reverse=True)[:3]"]),
    Ex("6.3d", "predict", "Ranked", "Type exactly what this prints.",
       make=lambda r: {"v": r.sample(range(1, 20), 3)},
       code=lambda v: f"d = {{\"a\": {v['v'][0]}, \"b\": {v['v'][1]}, \"c\": {v['v'][2]}}}\nfor k, n in sorted(d.items(), key=lambda kv: kv[1]):\n    print(k, n)"),
], key=["for k in d: loops over keys", "for k, v in d.items(): pairs", "Rank: sorted(d.items(), key=lambda kv: kv[1], reverse=True)"])

# ------------------------------------------------------------------ 6.4 grouping: dict of lists
L4 = Lesson("6.4", "Grouping: a dict of lists", """
Sometimes you don't want a count per key, but **all the things** per key: every IP each user logged in from, every port each host had open.
Make each value a list:

```python run
logins = [("alice", "10.0.0.5"), ("bob", "10.0.0.9"), ("alice", "203.0.113.9")]
by_user = {}
for user, ip in logins:
    if user not in by_user:
        by_user[user] = []
    by_user[user].append(ip)
print(by_user)
for user, ips in by_user.items():
    print(user, "logged in from", len(ips), "places")
```

The pattern: if the key's new, give it an empty list; then append to its list. (`by_user.setdefault(user, []).append(ip)` does both in one
line, once you're comfortable.)

Nested data - dicts of lists, lists of dicts - is exactly what JSON looks like, which you'll meet in Unit 12.
""", [
    Ex("6.4a", "write", "IPs per user", "`logins` is a list of `(user, ip)` tuples. Group them into a dict of user → list of IPs (in order), then print the dict.",
       make=lambda r: (lambda us: {"l": [(r.choice(us), D.ip(r)) for _ in range(r.randrange(3, 8))]})(D.users(r, 3)), given=lambda v: f"logins = {q(v['l'])}",
       solution="by_user = {}\nfor user, ip in logins:\n    if user not in by_user:\n        by_user[user] = []\n    by_user[user].append(ip)\nprint(by_user)",
       hints=["New user? Give them an empty list first.", "Then by_user[user].append(ip)."]),
    Ex("6.4b", "write", "Users on many IPs", "`by_user` maps users to lists of IPs. Print the users with **3 or more** IPs, one per line, as `<user> (<n> IPs)`.",
       make=lambda r: {"b": {u: [D.ip(r) for _ in range(r.randrange(1, 6))] for u in D.users(r, 4)}}, given=lambda v: f"by_user = {q(v['b'])}",
       solution='for user, ips in by_user.items():\n    if len(ips) >= 3:\n        print(f"{user} ({len(ips)} IPs)")', hints=["Loop over .items().", "len(ips) is how many IPs each user has."],
       cases=[{"b": {"a": ["1", "2", "3"], "b": ["1"]}}]),
    Ex("6.4c", "write", "Open ports per host", "`scan` is a list of `\"host:port\"` strings. Group the ports (as numbers) by host, then print each host and its sorted ports like `WS-0142 [22, 443]`.",
       make=lambda r: {"s": [f"{r.choice(D.HOSTS[:4])}:{D.port(r)}" for _ in range(r.randrange(4, 10))]}, given=lambda v: f"scan = {q(v['s'])}",
       solution='ports = {}\nfor item in scan:\n    host, port = item.split(":")\n    if host not in ports:\n        ports[host] = []\n    ports[host].append(int(port))\nfor host, ps in ports.items():\n    print(host, sorted(ps))',
       hints=['host, port = item.split(":") unpacks the two parts.', "Convert the port with int() before appending.", "Print each host with sorted(its list)."]),
], key=["Group: if key not in d: d[key] = []; then d[key].append(x)", "setdefault(key, []).append(x) in one line", "Dicts of lists look just like JSON"])

# ------------------------------------------------------------------ 6.5 sets
L5 = Lesson("6.5", "Sets: unique values", """
A **set** holds unique values, with no order. Make one with curly braces, or with `set()` from a list - duplicates vanish:

```python run
ips = ["8.8.8.8", "10.0.0.5", "8.8.8.8", "1.1.1.1", "10.0.0.5"]
unique = set(ips)
print(len(unique))
print(sorted(unique))      # sets have no order, so sort to print neatly
```

`in` on a set is very fast, even with millions of items - perfect for blocklists:

```python run
blocklist = {"203.0.113.9", "198.51.100.4"}
blocklist.add("192.0.2.77")
print("203.0.113.9" in blocklist)
```

An empty set is `set()` - `{}` makes an empty **dict**.

When order matters (first seen, most recent), use a list. When you only care about "is it there / how many different", use a set.
""", [
    Ex("6.5a", "write", "How many different?", "`ips` is a list of source IPs with repeats. Print how many **different** IPs there are.",
       make=lambda r: (lambda pool: {"i": [r.choice(pool) for _ in range(r.randrange(5, 15))]})([D.ip(r) for _ in range(r.randrange(2, 6))]), given=lambda v: f"ips = {q(v['i'])}",
       solution="print(len(set(ips)))", hints=["set() removes duplicates.", "print(len(set(ips)))"]),
    Ex("6.5b", "write", "Sorted unique domains", "`domains` has repeats and mixed capitals. Print the unique domains, lowercased and sorted, as a list.",
       make=lambda r: {"d": [r.choice(D.DOMAINS[:5]).upper() if r.random() < 0.3 else r.choice(D.DOMAINS[:5]) for _ in range(r.randrange(4, 10))]}, given=lambda v: f"domains = {q(v['d'])}",
       solution="print(sorted(set([d.lower() for d in domains])))", hints=["Lowercase each first (a comprehension), then set(), then sorted().", "sorted(set([d.lower() for d in domains]))"]),
    Ex("6.5c", "write", "Check against the blocklist", "`blocklist` is a set. For each IP in `seen`, print `BLOCK <ip>` if it's on the blocklist.",
       make=lambda r: (lambda bad: {"b": bad, "s": [r.choice(bad + [D.ip(r), D.ip(r)]) for _ in range(r.randrange(3, 8))]})([D.public_ip(r) for _ in range(3)]),
       given=lambda v: f"blocklist = set({q(v['b'])})\nseen = {q(v['s'])}", solution='for ip in seen:\n    if ip in blocklist:\n        print(f"BLOCK {ip}")',
       hints=["in works on sets.", 'if ip in blocklist: print(f"BLOCK {ip}")'], cases=[{"b": ["1.1.1.1"], "s": ["1.1.1.1", "2.2.2.2"]}]),
    Ex("6.5d", "mcq", "{} or set()?", "What type is `x` after `x = {}`?",
       options=["dict", "set", "list", "tuple"], answer=0, why="Empty curly braces make an empty dict. Use set() for an empty set."),
], key=["set(list) removes duplicates", "s.add(x); x in s is fast", "Sets have no order: sorted(s) to print", "Empty set = set(), not {}"])

# ------------------------------------------------------------------ 6.6 set operations
L6 = Lesson("6.6", "Comparing lists of indicators with set math", """
Sets can be compared with operators - exactly what you need to compare IOC lists, allowlists and what you actually saw:

| Operation | Gives | Example use |
|---|---|---|
| `a & b` | in **both** | IPs we saw that are on the threat feed |
| `a - b` | in `a` but **not** `b` | logins from IPs NOT on the allowlist |
| `a ^ b` | in exactly one | what changed between two scans |

And `a | b` gives everything in **either** one - use it to merge two blocklists.

```python run
seen = {"8.8.8.8", "203.0.113.9", "10.0.0.5", "198.51.100.4"}
feed = {"203.0.113.9", "198.51.100.4", "192.0.2.1"}
print(sorted(seen & feed))      # hits on the threat feed
allow = {"10.0.0.5", "8.8.8.8"}
print(sorted(seen - allow))     # not on the allowlist
```

```python run
monday = {22, 80, 443}
friday = {22, 80, 443, 3389}
print(friday - monday)          # newly opened ports
```
""", [
    Ex("6.6a", "write", "Threat feed hits", "`seen` and `feed` are sets of IPs. Print the IPs in both, sorted, as a list.",
       make=lambda r: (lambda pool: {"s": r.sample(pool, 5), "f": r.sample(pool, 5)})([D.public_ip(r) for _ in range(8)]), given=lambda v: f"seen = set({q(v['s'])})\nfeed = set({q(v['f'])})",
       solution="print(sorted(seen & feed))", hints=["& gives what's in both.", "print(sorted(seen & feed))"]),
    Ex("6.6b", "write", "Not on the allowlist", "`logins` is a list of source IPs (with repeats); `allow` is a set. Print the unique IPs that are **not** allowed, sorted, as a list.",
       make=lambda r: (lambda pool: {"l": [r.choice(pool) for _ in range(r.randrange(5, 12))], "a": r.sample(pool, 3)})([D.ip(r) for _ in range(6)]),
       given=lambda v: f"logins = {q(v['l'])}\nallow = set({q(v['a'])})", solution="print(sorted(set(logins) - allow))", hints=["Turn logins into a set first.", "set(logins) - allow, then sorted()."]),
    Ex("6.6c", "write", "What changed?", "`before` and `after` are sets of open ports from two scans. Print `opened: [...]` (ports in after but not before) and `closed: [...]` (the reverse), each sorted.",
       make=lambda r: {"b": r.sample(list(D.PORTS), 5), "a": r.sample(list(D.PORTS), 5)}, given=lambda v: f"before = set({q(v['b'])})\nafter = set({q(v['a'])})",
       solution='print("opened:", sorted(after - before))\nprint("closed:", sorted(before - after))', hints=["after - before = newly opened.", "before - after = closed."]),
    Ex("6.6d", "predict", "Set math", "Type exactly what this prints.",
       make=lambda r: {"a": r.sample(range(1, 9), 4), "b": r.sample(range(1, 9), 4)},
       code=lambda v: f"a = set({q(v['a'])})\nb = set({q(v['b'])})\nprint(sorted(a & b))\nprint(sorted(a - b))\nprint(len(a | b))"),
], key=["a & b both, a | b either, a - b only in a, a ^ b exactly one", "Compare IOC lists, allowlists and scans with set math", "sorted(set) to print in order"])

# ------------------------------------------------------------------ Unit 6 project
def _p6_make(r):
    lines = _auth(r, r.randrange(10, 18))
    ips = sorted({l.split()[8] for l in lines})
    return {"l": lines, "feed": r.sample(ips, min(2, len(ips))) + [D.public_ip(r), D.public_ip(r)]}


P6 = Ex("p6", "write", "Project: Login report with threat-feed check", """
`log` holds SSH auth lines; `feed` is a set of known-bad IPs from threat intel.

Print exactly:

1. `Failures by user:` then one line per user who had any **Failed** login, as `  <user>: <n>`, most failures first
   (users with the same count: alphabetical - hint: sort by `(-count, user)`)
2. `Attacking IPs: N` - how many different IPs had at least one failure
3. `On threat feed: [...]` - the attacking IPs that are also in `feed`, sorted, as a list
4. `Succeeded after failing: [...]` - users who have at least one **Failed** AND at least one **Accepted** login, sorted, as a list
""", make=_p6_make, given=lambda v: "log = " + q("\n".join(v["l"])) + f"\nfeed = set({q(v['feed'])})",
       solution='fails = {}\nbad_ips = set()\nfailed_users = set()\nok_users = set()\nfor line in log.splitlines():\n    parts = line.split()\n    user, ip = parts[6], parts[8]\n'
                '    if parts[3] == "Failed":\n        fails[user] = fails.get(user, 0) + 1\n        bad_ips.add(ip)\n        failed_users.add(user)\n    else:\n        ok_users.add(user)\n'
                'print("Failures by user:")\nfor user, n in sorted(fails.items(), key=lambda kv: (-kv[1], kv[0])):\n    print(f"  {user}: {n}")\n'
                'print(f"Attacking IPs: {len(bad_ips)}")\nprint(f"On threat feed: {sorted(bad_ips & feed)}")\nprint(f"Succeeded after failing: {sorted(failed_users & ok_users)}")',
       steps=["One pass over the lines: count failures per user, collect failing IPs, and collect users who failed / succeeded",
              "Sort the counts: most first, ties alphabetical", "Use set math for the threat-feed and succeeded-after-failing lines"],
       hints=["You need a dict (fails) and three sets (bad_ips, failed_users, ok_users).", "key=lambda kv: (-kv[1], kv[0]) sorts by count descending, then name.",
              "failed_users & ok_users = users in both sets."], project=True,
       cases=[{"l": ["d t sshd: Failed password for root from 1.1.1.1 port 1", "d t sshd: Failed password for bob from 1.1.1.1 port 1",
                     "d t sshd: Accepted password for bob from 2.2.2.2 port 1", "d t sshd: Failed password for amy from 3.3.3.3 port 1"], "feed": ["3.3.3.3", "9.9.9.9"]}])

# ================================================================== more practice (content version 3)
def _hits(r, n=None):
    pool = [D.public_ip(r) for _ in range(4)]
    return [r.choice(pool) for _ in range(n or r.randrange(6, 12))]


extend(L1, [
    Ex("6.1e", "write", "Update a count", "`alerts` maps hosts to alert counts. `host` just had one more alert. Add 1 to its count, then print its new count.",
       make=lambda r: (lambda d: {"a": d, "h": r.choice(list(d))})({h: r.randrange(1, 30) for h in r.sample(D.HOSTS, 3)}),
       given=lambda v: f"alerts = {q(v['a'])}\nhost = {q(v['h'])}",
       solution="alerts[host] = alerts[host] + 1\nprint(alerts[host])", hints=["Read the old value, add 1, store it back.", "alerts[host] += 1 works too."], v=3),
    Ex("6.1f", "write", "Remove a host", "`owners` maps hosts to owners. `host` was decommissioned: remove it from the dict with `del`, then print the dict.",
       make=lambda r: (lambda d: {"o": d, "h": r.choice(list(d))})(dict(zip(r.sample(D.HOSTS, 3), D.users(r, 3)))),
       given=lambda v: f"owners = {q(v['o'])}\nhost = {q(v['h'])}",
       solution="del owners[host]\nprint(owners)", hints=["del removes a key and its value.", "del owners[host]"], v=3),
    Ex("6.1g", "write", "Build a lookup", "`ports` and `names` are lists of the same length. Build a dict mapping each port to its name with a loop over `zip`, then print the dict.",
       make=lambda r: (lambda p: {"p": p, "n": [D.PORTS[x] for x in p]})(r.sample(list(D.PORTS), r.randrange(2, 5))),
       given=lambda v: f"ports = {q(v['p'])}\nnames = {q(v['n'])}",
       solution="lookup = {}\nfor port, name in zip(ports, names):\n    lookup[port] = name\nprint(lookup)",
       hints=["Start with lookup = {}.", "for port, name in zip(ports, names): lookup[port] = name"], v=3),
])

extend(L2, [
    Ex("6.2e", "write", "Severity tally", "`alerts` is a list of severities. Count each one in a dict with `.get()`, then print the dict.",
       make=lambda r: {"a": [r.choice(D.SEVERITIES) for _ in range(r.randrange(5, 12))]}, given=lambda v: f"alerts = {q(v['a'])}",
       solution="counts = {}\nfor a in alerts:\n    counts[a] = counts.get(a, 0) + 1\nprint(counts)",
       hints=["counts = {} before the loop.", "counts[a] = counts.get(a, 0) + 1"], v=3),
    Ex("6.2f", "write", "Bytes per IP", "`flows` is a list of `(ip, bytes)` tuples. Total the bytes for each IP in a dict, then print the dict.",
       make=lambda r: (lambda pool: {"f": [(r.choice(pool), r.randrange(100, 50_000)) for _ in range(r.randrange(4, 9))]})([D.ip(r) for _ in range(3)]),
       given=lambda v: f"flows = {q(v['f'])}",
       solution="totals = {}\nfor ip, b in flows:\n    totals[ip] = totals.get(ip, 0) + b\nprint(totals)",
       hints=["Same as counting, but add b instead of 1.", "totals[ip] = totals.get(ip, 0) + b"], v=3),
    Ex("6.2g", "write", "Owner or unassigned", "`owners` maps hosts to owners. For each host in `hosts`, print `<host>: <owner>`, using `unassigned` when the host has no owner.",
       make=lambda r: (lambda h: {"o": dict(zip(h[:2], D.users(r, 2))), "h": r.sample(h, 3)})(r.sample(D.HOSTS, 4)),
       given=lambda v: f"owners = {q(v['o'])}\nhosts = {q(v['h'])}",
       solution='for h in hosts:\n    print(f"{h}: {owners.get(h, \'unassigned\')}")',
       hints=[".get() takes a default for missing keys.", 'owners.get(h, "unassigned")'], v=3),
])

extend(L3, [
    Ex("6.3e", "write", "Over the limit", "`fails` maps users to failure counts. Print every user with more than `limit` failures, as `<user> <count>`, in the dict's order.",
       make=lambda r: {"f": {u: r.randrange(0, 20) for u in D.users(r, 5)}, "l": r.randrange(3, 10)},
       given=lambda v: f"fails = {q(v['f'])}\nlimit = {v['l']}",
       solution="for user, n in fails.items():\n    if n > limit:\n        print(user, n)",
       hints=["for user, n in fails.items():", "if n > limit: print(user, n)"], cases=[{"f": {"a": 1}, "l": 5}], v=3),
    Ex("6.3f", "write", "Quietest host", "`counts` maps hosts to alert counts. Print the host with the **fewest** alerts.",
       make=lambda r: {"c": dict(zip(r.sample(D.HOSTS, 4), r.sample(range(0, 60), 4)))}, given=lambda v: f"counts = {q(v['c'])}",
       solution="print(min(counts.items(), key=lambda kv: kv[1])[0])",
       hints=["min() takes key= just like max().", "min(counts.items(), key=lambda kv: kv[1])[0]"], v=3),
    Ex("6.3g", "write", "Ranked, ties alphabetical", "`hits` maps IPs to request counts. Print every IP as `<ip> <count>`, biggest count first; when two counts tie, the IPs go in alphabetical order.",
       make=lambda r: {"h": {D.public_ip(r): r.choice([3, 5, 5, 8, 12]) for _ in range(5)}}, given=lambda v: f"hits = {q(v['h'])}",
       solution="for ip, n in sorted(hits.items(), key=lambda kv: (-kv[1], kv[0])):\n    print(ip, n)",
       hints=["A key can be a tuple: sort by the first part, then the second.", "key=lambda kv: (-kv[1], kv[0]) - the minus puts big counts first."],
       cases=[{"h": {"b": 2, "a": 2, "c": 9}}], v=3),
])

extend(L4, [
    Ex("6.4d", "write", "Hosts per severity", "`alerts` is a list of `(host, severity)` tuples. Group the hosts by severity (dict of lists, in order), then print the dict.",
       make=lambda r: {"a": [(r.choice(D.HOSTS), r.choice(D.SEVERITIES)) for _ in range(r.randrange(3, 8))]}, given=lambda v: f"alerts = {q(v['a'])}",
       solution="groups = {}\nfor host, sev in alerts:\n    if sev not in groups:\n        groups[sev] = []\n    groups[sev].append(host)\nprint(groups)",
       hints=["The severity is the key; the host gets appended.", "if sev not in groups: groups[sev] = []"], v=3),
    Ex("6.4e", "write", "Events per user with setdefault", "`events` is a list of `\"user:event\"` strings. Group the events by user using `setdefault`, then print each user and their events like `alice ['login_failed', 'vpn_connect']`.",
       make=lambda r: (lambda us: {"e": [f"{r.choice(us)}:{r.choice(D.EVENTS)}" for _ in range(r.randrange(3, 8))]})(D.users(r, 3)),
       given=lambda v: f"events = {q(v['e'])}",
       solution='by_user = {}\nfor item in events:\n    user, event = item.split(":")\n    by_user.setdefault(user, []).append(event)\nfor user, evs in by_user.items():\n    print(user, evs)',
       hints=['user, event = item.split(":")', "by_user.setdefault(user, []).append(event)"], v=3),
    Ex("6.4f", "write", "Most spread-out user", "`by_user` maps users to lists of IPs (with repeats). Print the user with the most **different** IPs, then that number. If two tie, the one that comes first in the dict wins.",
       make=lambda r: (lambda pool: {"b": {u: [r.choice(pool) for _ in range(k)] for u, k in zip(D.users(r, 3), r.sample(range(1, 7), 3))}})([D.ip(r) for _ in range(6)]),
       given=lambda v: f"by_user = {q(v['b'])}",
       solution="best = None\nbest_n = -1\nfor user, ips in by_user.items():\n    n = len(set(ips))\n    if n > best_n:\n        best, best_n = user, n\nprint(best)\nprint(best_n)",
       hints=["len(set(ips)) counts the different IPs in one list.", "Keep the best user and count so far as you loop."],
       cases=[{"b": {"a": ["1", "1", "1"], "b": ["1", "2"]}}], v=3),
])

extend(L5, [
    Ex("6.5e", "write", "Collect into a set", "`log` holds SSH log lines. Build a set of the source IPs (word 8) with `.add()` as you loop, then print how many there are.",
       make=lambda r: {"l": "\n".join(_auth(r))}, given=lambda v: f"log = {q(v['l'])}",
       solution="ips = set()\nfor line in log.splitlines():\n    ips.add(line.split()[8])\nprint(len(ips))",
       hints=["Start with ips = set() - not {}.", "ips.add(line.split()[8])"], v=3),
    Ex("6.5f", "write", "Seen before?", "`stream` is a list of file hashes in the order they arrived. Print `NEW <hash>` the first time a hash shows up and `REPEAT <hash>` every time after. Use a set of the ones seen.",
       make=lambda r: (lambda pool: {"s": [r.choice(pool) for _ in range(r.randrange(4, 8))]})([D.md5(r) for _ in range(3)]),
       given=lambda v: f"stream = {q(v['s'])}",
       solution='seen = set()\nfor h in stream:\n    if h in seen:\n        print("REPEAT", h)\n    else:\n        print("NEW", h)\n        seen.add(h)',
       hints=["Check the set first, then add.", 'if h in seen: print("REPEAT", h) else: print("NEW", h) and seen.add(h)'], v=3),
    Ex("6.5g", "write", "Repeat offenders", "`ips` is a list of source IPs. Print, sorted as a list, the IPs that appear **more than once**.",
       make=lambda r: {"i": _hits(r)}, given=lambda v: f"ips = {q(v['i'])}",
       solution="seen = set()\nrepeat = set()\nfor ip in ips:\n    if ip in seen:\n        repeat.add(ip)\n    seen.add(ip)\nprint(sorted(repeat))",
       hints=["Two sets: everything seen, and the ones seen again.", "If it's already in seen, add it to repeat."], cases=[{"i": ["a", "b"]}], v=3),
])

extend(L6, [
    Ex("6.6e", "write", "Either list", "`feed_a` and `feed_b` are sets of bad domains from two threat feeds. Print every domain on **either** feed, sorted, as a list.",
       make=lambda r: {"a": set(r.sample(D.TLDS_BAD, 3)), "b": set(r.sample(D.TLDS_BAD, 3))}, given=lambda v: f"feed_a = {q(sorted(v['a']))}\nfeed_b = {q(sorted(v['b']))}".replace("[", "{").replace("]", "}"),
       solution="print(sorted(feed_a | feed_b))", hints=["| is union: in either set.", "sorted(feed_a | feed_b)"], v=3),
    Ex("6.6f", "write", "Only one feed", "`feed_a` and `feed_b` are sets of bad IPs. Print the IPs that are on **exactly one** of the two feeds, sorted, as a list.",
       make=lambda r: (lambda pool: {"a": r.sample(pool, 3), "b": r.sample(pool, 3)})([D.public_ip(r) for _ in range(5)]),
       given=lambda v: f"feed_a = set({q(v['a'])})\nfeed_b = set({q(v['b'])})",
       solution="print(sorted(feed_a ^ feed_b))", hints=["^ is symmetric difference: in one but not both.", "sorted(feed_a ^ feed_b)"], v=3),
    Ex("6.6g", "write", "Accounts to review", "`ad_users` is a list of accounts in Active Directory and `hr_staff` a list of current employees. Print the accounts with no matching employee, sorted, one per line.",
       make=lambda r: (lambda u: {"a": u[:5] + ["svc_backup"], "h": r.sample(u[:5], 3) + u[5:]})(D.users(r, 7)),
       given=lambda v: f"ad_users = {q(v['a'])}\nhr_staff = {q(v['h'])}",
       solution="for user in sorted(set(ad_users) - set(hr_staff)):\n    print(user)",
       hints=["Turn both lists into sets, then subtract.", "sorted(set(ad_users) - set(hr_staff))"], v=3),
])

L7 = Lesson("6.7", "Unit review: count, group, compare", """
No new reading - just reps. Count per key, group into lists, rank by count, and compare lists with set math: the core of nearly every
log report you'll ever write.
""", [
    Ex("6.7a", "write", "Top user by failures", "`log` holds SSH log lines. Count the **Failed** logins per user (word 6), then print the user with the most and their count. Ties: alphabetical first.",
       make=lambda r: {"l": "\n".join(_auth(r) + [D.auth_line(r, ok=False, who="root")])}, given=lambda v: f"log = {q(v['l'])}",
       solution='fails = {}\nfor line in log.splitlines():\n    parts = line.split()\n    if parts[3] == "Failed":\n        fails[parts[6]] = fails.get(parts[6], 0) + 1\nuser, n = sorted(fails.items(), key=lambda kv: (-kv[1], kv[0]))[0]\nprint(user, n)',
       hints=["Count with .get(), then rank with key=lambda kv: (-kv[1], kv[0]).", "The first item of the ranked list is the winner."], v=3),
    Ex("6.7b", "write", "Ports per host, counted", "`scan` is a list of `\"host:port\"` strings (a host can repeat a port). Print each host with the number of **different** ports it has, like `WS-0142 3`, hosts sorted A-Z.",
       make=lambda r: {"s": [f"{r.choice(D.HOSTS[:4])}:{D.port(r)}" for _ in range(r.randrange(5, 12))]}, given=lambda v: f"scan = {q(v['s'])}",
       solution='ports = {}\nfor item in scan:\n    host, port = item.split(":")\n    ports.setdefault(host, set()).add(port)\nfor host in sorted(ports):\n    print(host, len(ports[host]))',
       hints=["A dict of sets: setdefault(host, set()).add(port).", "Loop over sorted(ports) and print len() of each set."], v=3),
    Ex("6.7c", "write", "New since yesterday", "`yesterday` and `today` are lists of domains visited. Print the domains seen today but **not** yesterday, sorted, one per line; or `nothing new`.",
       make=lambda r: {"y": r.sample(D.DOMAINS, 4), "t": r.sample(D.DOMAINS, 4)}, given=lambda v: f"yesterday = {q(v['y'])}\ntoday = {q(v['t'])}",
       solution='new = set(today) - set(yesterday)\nif new:\n    for d in sorted(new):\n        print(d)\nelse:\n    print("nothing new")',
       hints=["set(today) - set(yesterday)", "An empty set is falsy."], cases=[{"y": ["a", "b"], "t": ["b"]}], v=3),
    Ex("6.7d", "write", "Severity report", "`alerts` is a list of severities. Print the count for each of `critical`, `high`, `medium`, `low` - in that order, one per line like `critical: 2` - showing 0 for any that never appear.",
       make=lambda r: {"a": [r.choice(D.SEVERITIES[1:]) for _ in range(r.randrange(3, 9))]}, given=lambda v: f"alerts = {q(v['a'])}",
       solution='counts = {}\nfor a in alerts:\n    counts[a] = counts.get(a, 0) + 1\nfor sev in ["critical", "high", "medium", "low"]:\n    print(f"{sev}: {counts.get(sev, 0)}")',
       hints=["Count first, then loop over the four names in the order you want.", "counts.get(sev, 0) gives 0 for missing ones."], v=3),
    Ex("6.7e", "write", "Users per IP", "`log` holds SSH log lines. Group the **different** users (word 6) per source IP (word 8). Print each IP that was used by 2 or more users, sorted, with its users sorted, like `203.0.113.9 ['admin', 'root']`.",
       make=lambda r: {"l": "\n".join(_auth(r, 12))}, given=lambda v: f"log = {q(v['l'])}",
       solution="users = {}\nfor line in log.splitlines():\n    parts = line.split()\n    users.setdefault(parts[8], set()).add(parts[6])\nfor ip in sorted(users):\n    if len(users[ip]) >= 2:\n        print(ip, sorted(users[ip]))",
       hints=["A dict of sets, keyed by IP.", "Print only the ones with len() >= 2, with sorted() on both."],
       cases=[{"l": "d t sshd: Failed password for a from 1.1.1.1 port 1\nd t sshd: Failed password for b from 1.1.1.1 port 1"}], v=3),
    Ex("6.7f", "write", "Invert the map", "`owners` maps hosts to owners (one owner can have several hosts). Build a dict of owner → list of their hosts (in order), then print it.",
       make=lambda r: (lambda us: {"o": {h: r.choice(us) for h in r.sample(D.HOSTS, 5)}})(D.users(r, 3)), given=lambda v: f"owners = {q(v['o'])}",
       solution="by_owner = {}\nfor host, owner in owners.items():\n    by_owner.setdefault(owner, []).append(host)\nprint(by_owner)",
       hints=["Loop over owners.items(); the owner becomes the key.", "by_owner.setdefault(owner, []).append(host)"], v=3),
], v=3)


UNIT = Unit(6, "Dictionaries and sets", "Count per user and per IP, group events, de-duplicate indicators and compare lists with set math.",
            [L1, L2, L3, L4, L5, L6, L7], P6)
