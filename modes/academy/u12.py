"""Unit 12 - CSV and JSON: the formats every security tool exports and every API speaks."""
import json

from .course import Ex, Lesson, Unit, q, extend
from . import data as D


def _alerts_csv(r, n=None):
    rows = ["time,host,user,src_ip,event,severity"]
    for _ in range(n or r.randrange(5, 10)):
        rows.append(f"{D.date_str(r)} {D.time_str(r)},{D.host(r)},{D.user(r)},{D.ip(r)},{r.choice(D.EVENTS)},{r.choice(D.SEVERITIES)}")
    return "\n".join(rows) + "\n"


def _alerts_json(r, n=None):
    return [{"id": 1000 + i, "host": D.host(r), "user": D.user(r), "src": D.ip(r), "rule": r.choice(["Brute force", "Malware", "Impossible travel", "New admin", "Port scan"]),
             "score": r.randrange(1, 100), "tags": r.sample(["vpn", "external", "admin", "after-hours", "tor", "server"], r.randrange(0, 3))}
            for i in range(n or r.randrange(3, 7))]


# ------------------------------------------------------------------ 12.1 reading CSV
L1 = Lesson("12.1", "Reading CSV files", """
**CSV** (comma-separated values) is what SIEMs, scanners and spreadsheets export. Splitting on commas works until a field contains a comma
inside quotes (`"Smith, John"`) - then it breaks. The `csv` module handles all of that:

```python
import csv

with open("alerts.csv", encoding="utf-8", newline="") as f:
    for row in csv.reader(f):          # each row is a list of strings
        print(row)
```

Better still, `csv.DictReader` uses the **header row** as keys, so each row is a dict - your code says `row["user"]` instead of `row[2]`,
and it keeps working if someone adds a column:

```python
with open("alerts.csv", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        if row["severity"] == "critical":
            print(row["host"], row["event"])
```

Open CSV files with `newline=""` (the csv module handles line endings itself). Every value comes out as **text** - convert numbers
with `int()`.
""", [
    Ex("12.1a", "write", "Critical alerts", "`alerts.csv` has a header row `time,host,user,src_ip,event,severity`. Using `csv.DictReader`, print `<host> <event>` for every row whose severity is `high` or `critical`.",
       make=lambda r: {"c": _alerts_csv(r)}, files=lambda v: {"alerts.csv": v["c"]},
       solution='import csv\n\nwith open("alerts.csv", encoding="utf-8", newline="") as f:\n    for row in csv.DictReader(f):\n        if row["severity"] in ("high", "critical"):\n            print(row["host"], row["event"])',
       hints=["csv.DictReader(f) gives each row as a dict.", 'row["severity"] in ("high", "critical")']),
    Ex("12.1b", "write", "Count per user", "Count the rows per user in `alerts.csv` and print each user and count, sorted by user, as `<user>: <n>`.",
       make=lambda r: {"c": _alerts_csv(r, r.randrange(6, 14))}, files=lambda v: {"alerts.csv": v["c"]},
       solution='import csv\n\ncounts = {}\nwith open("alerts.csv", encoding="utf-8", newline="") as f:\n    for row in csv.DictReader(f):\n        counts[row["user"]] = counts.get(row["user"], 0) + 1\nfor user in sorted(counts):\n    print(f"{user}: {counts[user]}")',
       hints=["The counting pattern from Unit 6, with row[\"user\"] as the key.", "sorted(counts) gives the users in order."]),
    Ex("12.1c", "fix", "Quoted commas", "`assets.csv` has a quoted field containing a comma, so `split(\",\")` gets the wrong column. Fix it with the csv module so it prints each asset's `owner`.",
       make=lambda r: {"rows": [(D.host(r), f"{D.user(r).title()}, {r.choice(['IT', 'Finance', 'HR'])}", r.choice(["high", "low"])) for _ in range(3)]},
       files=lambda v: {"assets.csv": "host,owner,criticality\n" + "".join(f'{h},"{o}",{c}\n' for h, o, c in v["rows"])},
       solution='import csv\n\nwith open("assets.csv", encoding="utf-8", newline="") as f:\n    for row in csv.DictReader(f):\n        print(row["owner"])',
       bug='with open("assets.csv", encoding="utf-8") as f:\n    lines = f.read().splitlines()\nfor line in lines[1:]:\n    print(line.split(",")[1])\n',
       hints=["split(\",\") doesn't know about quotes.", 'csv.DictReader handles quoted fields: print(row["owner"]).']),
], key=["csv.reader(f) -> lists; csv.DictReader(f) -> dicts keyed by the header", 'open(name, encoding="utf-8", newline="")', "Values are text - convert numbers"])

# ------------------------------------------------------------------ 12.2 writing CSV
L2 = Lesson("12.2", "Writing CSV files", """
`csv.writer` writes lists as rows (quoting fields that need it); `csv.DictWriter` writes dicts with a header:

```python
import csv

rows = [{"ip": "203.0.113.9", "hits": 42}, {"ip": "198.51.100.4", "hits": 7}]
with open("top_ips.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["ip", "hits"])
    w.writeheader()
    w.writerows(rows)
```

`fieldnames` sets the column order. Anything that later opens the file - Excel, a SIEM import, another script - gets clean, correctly
quoted CSV.
""", [
    Ex("12.2a", "write", "Export a blocklist", "Write `blocked.csv` with a header `ip,reason` and one row per `(ip, reason)` tuple in `blocked`. Use `csv.writer`.",
       make=lambda r: {"b": [(D.public_ip(r), r.choice(["brute force", "malware C2", "scanner, external", "tor exit"])) for _ in range(r.randrange(2, 5))]}, given=lambda v: f"blocked = {q(v['b'])}",
       solution='import csv\n\nwith open("blocked.csv", "w", encoding="utf-8", newline="") as f:\n    w = csv.writer(f)\n    w.writerow(["ip", "reason"])\n    for ip, reason in blocked:\n        w.writerow([ip, reason])',
       probe='print(open("blocked.csv", encoding="utf-8").read(), end="")', hints=["csv.writer(f) then w.writerow([...]) for each row.", "Write the header row first."]),
    Ex("12.2b", "write", "Dicts to CSV", "`findings` is a list of dicts with keys `host`, `cve` and `cvss`. Write them to `findings.csv` with `csv.DictWriter`, columns in the order `host,cve,cvss`, header included.",
       make=lambda r: {"f": [{"cve": f"CVE-2026-{r.randrange(1000, 99999)}", "host": D.host(r), "cvss": round(r.uniform(2, 10), 1)} for _ in range(r.randrange(2, 5))]},
       given=lambda v: f"findings = {q(v['f'])}",
       solution='import csv\n\nwith open("findings.csv", "w", encoding="utf-8", newline="") as f:\n    w = csv.DictWriter(f, fieldnames=["host", "cve", "cvss"])\n    w.writeheader()\n    w.writerows(findings)',
       probe='print(open("findings.csv", encoding="utf-8").read(), end="")', hints=['csv.DictWriter(f, fieldnames=["host", "cve", "cvss"])', "writeheader(), then writerows(findings)."]),
], key=['csv.writer(f).writerow([...])', 'csv.DictWriter(f, fieldnames=[...]); writeheader(); writerows(dicts)', 'Write with newline=""'])

# ------------------------------------------------------------------ 12.3 JSON basics
L3 = Lesson("12.3", "JSON: loads and dumps", """
**JSON** is the language of APIs and modern logs (cloud audit logs, EDR exports, threat-intel feeds). It maps straight onto Python:

| JSON | Python |
|---|---|
| object `{...}` | dict |
| array `[...]` | list |
| string, number | str, int/float |
| `true` / `false` / `null` | `True` / `False` / `None` |

```python run
import json

text = '{"ip": "203.0.113.9", "score": 87, "tags": ["tor", "scanner"], "active": true}'
data = json.loads(text)          # JSON text -> Python
print(data["score"], data["tags"][0], data["active"])

out = json.dumps({"host": "WS-0142", "isolated": True})   # Python -> JSON text
print(out)
print(json.dumps({"b": 2, "a": 1}, indent=2, sort_keys=True))
```

Nested data is just dicts and lists inside each other: `alert["user"]["name"]`, `event["tags"][0]`. Use `.get()` for keys that might be
missing - real feeds leave fields out all the time.
""", [
    Ex("12.3a", "write", "Read an API response", "`resp` is JSON text from a threat-intel lookup. Print the `verdict`, then the number of `tags`, then the first tag.",
       make=lambda r: {"j": json.dumps({"ip": D.public_ip(r), "verdict": r.choice(["malicious", "suspicious", "clean"]), "score": r.randrange(0, 100),
                                        "tags": r.sample(["tor", "scanner", "c2", "botnet", "vpn"], r.randrange(1, 4))})},
       given=lambda v: f"resp = {q(v['j'])}", solution='import json\n\ndata = json.loads(resp)\nprint(data["verdict"])\nprint(len(data["tags"]))\nprint(data["tags"][0])',
       hints=["json.loads(resp) gives a dict.", 'data["tags"] is a list.']),
    Ex("12.3b", "write", "Nested fields", "`event` is JSON text for a cloud sign-in. Print the user's `name`, the sign-in `country`, and `MFA` or `no MFA` (from `mfa`, which may be missing - treat missing as no MFA).",
       make=lambda r: {"j": json.dumps(dict({"user": {"name": D.user(r), "id": r.randrange(1000, 9999)}, "location": {"country": r.choice(D.COUNTRIES), "city": "x"}},
                                             **({"mfa": r.random() < 0.5} if r.random() < 0.7 else {})))},
       given=lambda v: f"event = {q(v['j'])}",
       solution='import json\n\ne = json.loads(event)\nprint(e["user"]["name"])\nprint(e["location"]["country"])\nprint("MFA" if e.get("mfa") else "no MFA")',
       hints=['Go down level by level: e["user"]["name"].', 'e.get("mfa") is None when the key is missing - and None counts as False.'],
       cases=[{"j": '{"user": {"name": "a"}, "location": {"country": "US"}}'}, {"j": '{"user": {"name": "a"}, "location": {"country": "US"}, "mfa": true}'}]),
    Ex("12.3c", "write", "Build JSON", "Print a JSON object with keys `host`, `action` and `ports` (the list `ports`), keys sorted, indented by 2.",
       make=lambda r: {"h": D.host(r), "a": r.choice(["isolate", "scan", "block"]), "p": r.sample(list(D.PORTS), 3)}, given=lambda v: f"host = {q(v['h'])}\naction = {q(v['a'])}\nports = {q(v['p'])}",
       solution='import json\n\nprint(json.dumps({"host": host, "action": action, "ports": ports}, indent=2, sort_keys=True))', hints=["Make a dict, then json.dumps it.", "indent=2, sort_keys=True"]),
    Ex("12.3d", "mcq", "true or True?", 'After `data = json.loads(\'{"active": true, "owner": null}\')`, what is `data["owner"]`?',
       options=["None", '"null"', "False", "0"], answer=0, why="JSON null becomes Python None; true/false become True/False."),
], key=["json.loads(text) -> Python; json.dumps(obj) -> text", "object=dict, array=list, null=None, true=True", "Go down level by level; .get() for optional keys", "dumps(..., indent=2, sort_keys=True)"])

# ------------------------------------------------------------------ 12.4 JSON files and lists of records
L4 = Lesson("12.4", "JSON files and lists of records", """
`json.load(f)` and `json.dump(obj, f)` (no `s`) read and write files directly:

```python
import json

with open("alerts.json", encoding="utf-8") as f:
    alerts = json.load(f)              # usually a list of dicts

for a in alerts:
    if a["score"] >= 80:
        print(a["id"], a["rule"])

with open("high.json", "w", encoding="utf-8") as f:
    json.dump([a for a in alerts if a["score"] >= 80], f, indent=2)
```

Many tools write **JSON Lines** instead: one JSON object per line (EVE, Zeek, many cloud logs). Read it line by line with
`json.loads(line)` - one bad line doesn't spoil the rest.
""", [
    Ex("12.4a", "write", "High-score alerts", "`alerts.json` is a list of alert objects with `id`, `rule` and `score`. Print `<id> <rule>` for every alert with score 70 or more, highest score first.",
       make=lambda r: {"a": _alerts_json(r, r.randrange(4, 9))}, files=lambda v: {"alerts.json": json.dumps(v["a"], indent=2)},
       solution='import json\n\nwith open("alerts.json", encoding="utf-8") as f:\n    alerts = json.load(f)\nfor a in sorted(alerts, key=lambda a: a["score"], reverse=True):\n    if a["score"] >= 70:\n        print(a["id"], a["rule"])',
       hints=["json.load(f) gives a list of dicts.", 'sorted(alerts, key=lambda a: a["score"], reverse=True), then filter.']),
    Ex("12.4b", "write", "JSON Lines", "`eve.jsonl` has one JSON event per line; some lines are broken. Count events per `event_type` (skip broken lines) and print the counts sorted by type as `<type> <n>`.",
       make=lambda r: {"l": [json.dumps({"event_type": r.choice(["alert", "dns", "http", "flow"]), "src_ip": D.ip(r)}) if r.random() < 0.85 else '{"event_type": "dns", "src' for _ in range(r.randrange(6, 14))]},
       files=lambda v: {"eve.jsonl": "\n".join(v["l"]) + "\n"},
       solution='import json\n\ncounts = {}\nwith open("eve.jsonl", encoding="utf-8") as f:\n    for line in f:\n        try:\n            e = json.loads(line)\n        except json.JSONDecodeError:\n            continue\n        counts[e["event_type"]] = counts.get(e["event_type"], 0) + 1\nfor t in sorted(counts):\n    print(t, counts[t])',
       hints=["json.loads each line inside try.", "A broken line raises json.JSONDecodeError (a kind of ValueError)."]),
    Ex("12.4c", "write", "Save the tagged ones", "Read `alerts.json` and write `tor.json` containing only the alerts whose `tags` include `tor`, as a JSON list (indent 2). If none, write an empty list.",
       make=lambda r: {"a": _alerts_json(r, r.randrange(4, 9))}, files=lambda v: {"alerts.json": json.dumps(v["a"])},
       solution='import json\n\nwith open("alerts.json", encoding="utf-8") as f:\n    alerts = json.load(f)\nwith open("tor.json", "w", encoding="utf-8") as f:\n    json.dump([a for a in alerts if "tor" in a["tags"]], f, indent=2)',
       probe='print(open("tor.json", encoding="utf-8").read())', hints=["A comprehension filters the list.", "json.dump(the_list, f, indent=2)"]),
], key=["json.load(f) / json.dump(obj, f, indent=2)", "JSON Lines: json.loads(line) per line", "json.JSONDecodeError for broken JSON"])

# ================================================================== more practice (content version 3)
SHOW = lambda n: f'print(open("{n}", encoding="utf-8").read(), end="")'
RD = 'with open("alerts.csv", encoding="utf-8", newline="") as f:'


def _xfer_csv(r):
    return "host,bytes\n" + "".join(f"{D.host(r)},{r.randrange(100, 900000)}\n" for _ in range(r.randrange(3, 8)))


def _admin_csv(r):
    rows = _alerts_csv(r, r.randrange(6, 12)).splitlines()
    for i in range(1, len(rows)):
        f = rows[i].split(",")
        if r.random() < 0.5:
            f[2] = r.choice(["root", "admin"])
        rows[i] = ",".join(f)
    return "\n".join(rows) + "\n"


def _vt(r):
    """A nested lookup response, shaped like a typical threat-intel API's."""
    m = r.randrange(0, 40)
    return {"data": {"id": D.sha256(r), "type": "file",
                     "attributes": {"names": r.sample(["invoice.exe", "update.exe", "scan.pdf.exe", "setup.msi"], r.randrange(1, 3)),
                                    "size": r.randrange(1000, 900000),
                                    "last_analysis_stats": {"malicious": m, "suspicious": r.randrange(0, 5), "harmless": 70 - m, "undetected": r.randrange(0, 9)}}}}


def _users_json(r):
    groups = ["Domain Users", "Domain Admins", "Helpdesk", "Backup Operators", "VPN Users"]
    return [{"name": u, "enabled": r.random() < 0.8, "groups": ["Domain Users"] + r.sample(groups[1:], r.randrange(0, 3))} for u in D.users(r, r.randrange(3, 6))]


def _incidents(r):
    out = []
    for i in range(r.randrange(2, 5)):
        ents = [{"type": "ip", "value": D.public_ip(r)}, {"type": "host", "value": D.host(r)}, {"type": "user", "value": D.user(r)}]
        out.append({"id": f"INC-{r.randrange(1000, 9999)}", "severity": r.choice(D.SEVERITIES),
                    "entities": r.sample(ents + [{"type": "ip", "value": D.ip(r)}], r.randrange(2, 5)),
                    "device": ({"name": D.host(r), "os": r.choice(["Windows 11", "Ubuntu 24.04", "macOS 15"])} if r.random() < 0.7 else {"name": D.host(r)})})
    return out


extend(L1, [
    Ex("12.1d", "write", "Plain csv.reader", "Using `csv.reader` (lists, not dicts), skip the header row of `alerts.csv` with `next()`, then print the host (column 1) of every row.",
       make=lambda r: {"c": _alerts_csv(r)}, files=lambda v: {"alerts.csv": v["c"]},
       solution=f'import csv\n\n{RD}\n    reader = csv.reader(f)\n    next(reader)\n    for row in reader:\n        print(row[1])',
       hints=["next(reader) reads (and throws away) one row - the header.", "Each row is a list; the host is row[1]."], v=3),
    Ex("12.1e", "write", "Total bytes", "`transfers.csv` has the header `host,bytes`. Print the total of the `bytes` column.",
       make=lambda r: {"c": _xfer_csv(r)}, files=lambda v: {"transfers.csv": v["c"]},
       solution='import csv\n\ntotal = 0\nwith open("transfers.csv", encoding="utf-8", newline="") as f:\n    for row in csv.DictReader(f):\n        total += int(row["bytes"])\nprint(total)',
       hints=["Every CSV value is text.", 'total += int(row["bytes"])'], v=3),
    Ex("12.1f", "write", "Admin trouble", "From `alerts.csv`, print the `time` of every row where the user is `root` or `admin` **and** the severity is `critical`; or `none` if there aren't any.",
       make=lambda r: {"c": _admin_csv(r)}, files=lambda v: {"alerts.csv": v["c"]},
       solution=f'import csv\n\nfound = False\n{RD}\n    for row in csv.DictReader(f):\n        if row["user"] in ("root", "admin") and row["severity"] == "critical":\n            print(row["time"])\n            found = True\nif not found:\n    print("none")',
       hints=["Two conditions joined with and.", "A found flag for the none case."],
       cases=[{"c": "time,host,user,src_ip,event,severity\nt1,h,root,1.1.1.1,x,critical\nt2,h,bob,1.1.1.1,x,critical\n"}, {"c": "time,host,user,src_ip,event,severity\nt1,h,root,1.1.1.1,x,low\n"}], v=3),
])

extend(L2, [
    Ex("12.2c", "write", "Counts to CSV", "`hits` maps IPs to request counts. Write `hits.csv` with a header `ip,hits` and one row per IP, most hits first (ties: IP order).",
       make=lambda r: {"h": {D.public_ip(r): r.choice([3, 7, 7, 12, 40]) for _ in range(4)}}, given=lambda v: f"hits = {q(v['h'])}",
       solution='import csv\n\nwith open("hits.csv", "w", encoding="utf-8", newline="") as f:\n    w = csv.writer(f)\n    w.writerow(["ip", "hits"])\n    for ip, n in sorted(hits.items(), key=lambda kv: (-kv[1], kv[0])):\n        w.writerow([ip, n])',
       probe=SHOW("hits.csv"), hints=["Rank the items first.", "w.writerow([ip, n]) - numbers are fine, csv turns them into text."], v=3),
    Ex("12.2d", "write", "Commas inside fields", "`assets` is a list of `(host, owner, note)` tuples - owners like `Smith, J` have commas in them. Write `assets.csv` with a header `host,owner,note` using `csv.writer`, which quotes those fields for you.",
       make=lambda r: {"a": [(D.host(r), f"{D.user(r).title()}, {r.choice('JKMR')}", r.choice(["laptop", "server, prod", "kiosk"])) for _ in range(r.randrange(2, 4))]},
       given=lambda v: f"assets = {q(v['a'])}",
       solution='import csv\n\nwith open("assets.csv", "w", encoding="utf-8", newline="") as f:\n    w = csv.writer(f)\n    w.writerow(["host", "owner", "note"])\n    w.writerows(assets)',
       probe=SHOW("assets.csv"), hints=["Don't add quotes yourself - csv.writer does it when a field needs them.", "w.writerows(assets) writes them all."], v=3),
    Ex("12.2e", "write", "Filter one CSV into another", "Read `alerts.csv` and write `critical.csv` with the **same header** and only the rows whose severity is `critical`. Use `DictReader` and `DictWriter` (`fieldnames=reader.fieldnames`).",
       make=lambda r: {"c": _alerts_csv(r, r.randrange(5, 10))}, files=lambda v: {"alerts.csv": v["c"]},
       solution=f'import csv\n\n{RD}\n    reader = csv.DictReader(f)\n    with open("critical.csv", "w", encoding="utf-8", newline="") as out:\n        w = csv.DictWriter(out, fieldnames=reader.fieldnames)\n        w.writeheader()\n        for row in reader:\n            if row["severity"] == "critical":\n                w.writerow(row)',
       probe=SHOW("critical.csv"), hints=["reader.fieldnames is the header as a list.", "writeheader() once, then writerow(row) for each match."], v=3),
    Ex("12.2f", "write", "Add rows to a CSV", "`seen.csv` already exists (with a header). **Append** a row `<ip>,<first_seen>` for each tuple in `new` - don't write the header again.",
       make=lambda r: {"old": "ip,first_seen\n" + "".join(f"{D.public_ip(r)},{D.date_str(r)}\n" for _ in range(2)), "n": [(D.public_ip(r), D.date_str(r)) for _ in range(r.randrange(1, 4))]},
       given=lambda v: f"new = {q(v['n'])}", files=lambda v: {"seen.csv": v["old"]},
       solution='import csv\n\nwith open("seen.csv", "a", encoding="utf-8", newline="") as f:\n    csv.writer(f).writerows(new)',
       probe=SHOW("seen.csv"), hints=['Mode "a" appends.', "csv.writer(f).writerows(new) - no header this time."], v=3),
])

extend(L3, [
    Ex("12.3e", "write", "What fields are there?", "`resp` is JSON text for one object. Print its keys, sorted, as a list, then how many there are.",
       make=lambda r: {"j": json.dumps(dict(r.sample(list({"ip": D.ip(r), "asn": r.randrange(100, 99999), "country": r.choice(D.COUNTRIES), "score": r.randrange(100), "first_seen": D.date_str(r), "tags": []}.items()), r.randrange(3, 6))))},
       given=lambda v: f"resp = {q(v['j'])}",
       solution='import json\n\ndata = json.loads(resp)\nprint(sorted(data))\nprint(len(data))',
       hints=["A dict's keys are what you get when you loop or sort it.", "sorted(data) and len(data)"], v=3),
    Ex("12.3f", "write", "Compact JSON", "Print `records` (a list of dicts) as one line of JSON with the keys sorted in each object.",
       make=lambda r: {"r": [{"user": D.user(r), "host": D.host(r), "ok": r.random() < 0.5} for _ in range(r.randrange(2, 4))]}, given=lambda v: f"records = {q(v['r'])}",
       solution="import json\n\nprint(json.dumps(records, sort_keys=True))",
       hints=["No indent= gives one line.", "Watch Python's True become JSON's true."], v=3),
    Ex("12.3g", "write", "Missing fields", "`events` is a list of JSON strings. For each, print `<host> <severity>`, using `unknown` for a missing severity.",
       make=lambda r: {"e": [json.dumps(dict({"host": D.host(r)}, **({"severity": r.choice(D.SEVERITIES)} if r.random() < 0.6 else {}))) for _ in range(r.randrange(3, 6))]},
       given=lambda v: f"events = {q(v['e'])}",
       solution='import json\n\nfor text in events:\n    e = json.loads(text)\n    print(e["host"], e.get("severity", "unknown"))',
       hints=["Parse each string with json.loads.", 'e.get("severity", "unknown")'], cases=[{"e": ['{"host": "A"}', '{"host": "B", "severity": "low"}']}], v=3),
])

extend(L4, [
    Ex("12.4d", "write", "Write a summary file", "Read `alerts.json`. Write `summary.json`: an object mapping each `rule` to how many alerts have it, keys sorted, `indent=2`.",
       make=lambda r: {"a": _alerts_json(r, r.randrange(4, 9))}, files=lambda v: {"alerts.json": json.dumps(v["a"])},
       solution='import json\n\nwith open("alerts.json", encoding="utf-8") as f:\n    alerts = json.load(f)\ncounts = {}\nfor a in alerts:\n    counts[a["rule"]] = counts.get(a["rule"], 0) + 1\nwith open("summary.json", "w", encoding="utf-8") as f:\n    json.dump(counts, f, indent=2, sort_keys=True)',
       probe='print(open("summary.json", encoding="utf-8").read())', hints=["Count into a dict as usual.", "json.dump(counts, f, indent=2, sort_keys=True)"], v=3),
    Ex("12.4e", "write", "Settings with defaults", "Load `config.json`. Print `timeout`, `retries` and `verbose` (one per line), using defaults `5`, `3` and `False` for any that are missing.",
       make=lambda r: {"c": dict(r.sample([("timeout", r.randrange(1, 30)), ("retries", r.randrange(0, 6)), ("verbose", r.random() < 0.5), ("target", D.host(r))], r.randrange(1, 4)))},
       files=lambda v: {"config.json": json.dumps(v["c"], indent=2)},
       solution='import json\n\nwith open("config.json", encoding="utf-8") as f:\n    cfg = json.load(f)\nprint(cfg.get("timeout", 5))\nprint(cfg.get("retries", 3))\nprint(cfg.get("verbose", False))',
       hints=["json.load(f) gives a dict.", ".get(key, default) for each one."], cases=[{"c": {}}, {"c": {"timeout": 9, "retries": 0, "verbose": True}}], v=3),
    Ex("12.4f", "write", "Write JSON Lines", "Read `alerts.json` (a list) and write `alerts.jsonl`: one alert per line, each as compact JSON with keys sorted.",
       make=lambda r: {"a": _alerts_json(r, r.randrange(2, 5))}, files=lambda v: {"alerts.json": json.dumps(v["a"], indent=2)},
       solution='import json\n\nwith open("alerts.json", encoding="utf-8") as f:\n    alerts = json.load(f)\nwith open("alerts.jsonl", "w", encoding="utf-8") as out:\n    for a in alerts:\n        out.write(json.dumps(a, sort_keys=True) + "\\n")',
       probe=SHOW("alerts.jsonl"), hints=["json.dumps each alert on its own.", 'Add "\\n" after each one.'], v=3),
])

# ------------------------------------------------------------------ 12.5 nested JSON (new lesson)
L5 = Lesson("12.5", "Nested JSON: digging into real API data", """
Real API responses are layers of dicts and lists. The trick is to go **one level at a time** and check what each level is:

```python run
resp = {"data": {"id": "abc", "attributes": {"names": ["invoice.exe"], "last_analysis_stats": {"malicious": 41, "harmless": 12}}}}

attrs = resp["data"]["attributes"]           # dict
print(attrs["last_analysis_stats"]["malicious"])
print(attrs["names"][0])                     # list -> index
print(type(attrs["names"]), list(attrs))     # unsure what's there? look
```

Lists of objects inside objects are everywhere - an incident with a list of **entities**, a user with a list of **groups**:

```python run
incident = {"id": "INC-7", "entities": [{"type": "ip", "value": "203.0.113.9"}, {"type": "host", "value": "WS-0142"}]}
for e in incident["entities"]:
    if e["type"] == "ip":
        print(e["value"])
```

When a whole branch might be missing, chain `.get()` with an empty dict as the default, so the next `.get()` still works:

```python run
event = {"device": {"name": "WS-0142"}}
print(event.get("device", {}).get("os", "unknown"))
print(event.get("network", {}).get("ip", "unknown"))
```
""", [
    Ex("12.5a", "write", "How many engines flagged it?", "`resp` is JSON text from a file-reputation lookup. Print the `malicious` count from `data -> attributes -> last_analysis_stats`, then the first name in `names`.",
       make=lambda r: {"j": json.dumps(_vt(r))}, given=lambda v: f"resp = {q(v['j'])}",
       solution='import json\n\nattrs = json.loads(resp)["data"]["attributes"]\nprint(attrs["last_analysis_stats"]["malicious"])\nprint(attrs["names"][0])',
       hints=["Keep a variable for the attributes level so the lines stay short.", 'attrs["names"] is a list - [0] is the first.'], v=3),
    Ex("12.5b", "write", "Who's a Domain Admin?", "`users.json` is a list of users, each with a `groups` list. Print the name of every **enabled** user in `Domain Admins`, or `none`.",
       make=lambda r: {"u": _users_json(r)}, files=lambda v: {"users.json": json.dumps(v["u"], indent=2)},
       solution='import json\n\nwith open("users.json", encoding="utf-8") as f:\n    users = json.load(f)\nadmins = [u["name"] for u in users if u["enabled"] and "Domain Admins" in u["groups"]]\nif admins:\n    for name in admins:\n        print(name)\nelse:\n    print("none")',
       hints=['"Domain Admins" in u["groups"] checks the inner list.', "Both conditions: enabled and in the group."],
       cases=[{"u": [{"name": "a", "enabled": False, "groups": ["Domain Admins"]}]}], v=3),
    Ex("12.5c", "write", "Every IP in the incidents", "`incidents` is a list of incident dicts, each with an `entities` list of `{\"type\": ..., \"value\": ...}`. Print every different IP value, sorted, one per line.",
       make=lambda r: {"i": _incidents(r)}, given=lambda v: f"incidents = {q(v['i'])}",
       solution='ips = set()\nfor inc in incidents:\n    for e in inc["entities"]:\n        if e["type"] == "ip":\n            ips.add(e["value"])\nfor ip in sorted(ips):\n    print(ip)',
       hints=["A loop inside a loop: incidents, then each one's entities.", 'Keep the ones where e["type"] == "ip".'], v=3),
    Ex("12.5d", "write", "OS or unknown", "For each incident in `incidents`, print `<id> <os>`, where the OS is at `device -> os` - and may be missing. Use chained `.get()`.",
       make=lambda r: {"i": _incidents(r)}, given=lambda v: f"incidents = {q(v['i'])}",
       solution='for inc in incidents:\n    print(inc["id"], inc.get("device", {}).get("os", "unknown"))',
       hints=["The device dict exists but its os key may not.", 'inc.get("device", {}).get("os", "unknown")'], cases=[{"i": [{"id": "A", "device": {}}, {"id": "B"}]}], v=3),
    Ex("12.5e", "write", "Flatten two levels", "`stats` is a dict whose values are dicts (like `{\"auth\": {\"failed\": 3}}`). Print every inner value as `outer.inner=value`, both levels sorted.",
       make=lambda r: {"s": {k: {kk: r.randrange(0, 50) for kk in r.sample(["failed", "ok", "locked", "reset"], r.randrange(1, 4))} for k in r.sample(["auth", "vpn", "web", "dns"], 2)}},
       given=lambda v: f"stats = {q(v['s'])}",
       solution='for outer in sorted(stats):\n    for inner in sorted(stats[outer]):\n        print(f"{outer}.{inner}={stats[outer][inner]}")',
       hints=["Loop over the outer keys, then the inner dict's keys.", 'f"{outer}.{inner}={stats[outer][inner]}"'], v=3),
    Ex("12.5f", "write", "Most common tags", "Load `alerts.json` (each alert has a `tags` list). Count every tag across all alerts and print the top 3 as `<tag> <n>` (use `Counter`).",
       make=lambda r: {"a": _alerts_json(r, r.randrange(5, 10))}, files=lambda v: {"alerts.json": json.dumps(v["a"])},
       solution='import json\nfrom collections import Counter\n\nwith open("alerts.json", encoding="utf-8") as f:\n    alerts = json.load(f)\nc = Counter(tag for a in alerts for tag in a["tags"])\nfor tag, n in c.most_common(3):\n    print(tag, n)',
       hints=["Two for clauses in one generator: for a in alerts for tag in a[\"tags\"].", "Or a nested loop calling c[tag] += 1."], v=3),
], key=["Go one level at a time: resp[\"data\"][\"attributes\"]", "Lists inside objects: loop over them", "d.get(\"branch\", {}).get(\"key\", default) for missing branches"], v=3)

# ------------------------------------------------------------------ 12.6 review (new lesson)
L6 = Lesson("12.6", "Unit review: data format drills", """
No new reading - just reps. Read CSV and JSON, filter and count, and write clean output files that other tools can import.
""", [
    Ex("12.6a", "write", "CSV to JSON", "Convert `alerts.csv` to `alerts.json`: a list of objects (one per row, keys from the header), `indent=2`.",
       make=lambda r: {"c": _alerts_csv(r, r.randrange(2, 4))}, files=lambda v: {"alerts.csv": v["c"]},
       solution=f'import csv\nimport json\n\n{RD}\n    rows = list(csv.DictReader(f))\nwith open("alerts.json", "w", encoding="utf-8") as f:\n    json.dump(rows, f, indent=2)',
       probe='print(open("alerts.json", encoding="utf-8").read())', hints=["list(csv.DictReader(f)) gives a list of dicts.", "json.dump it straight out."], v=3),
    Ex("12.6b", "write", "JSON to CSV", "Convert `alerts.json` to `alerts.csv` with the columns `id,host,rule,score` (in that order, header first). Ignore any other keys.",
       make=lambda r: {"a": _alerts_json(r, r.randrange(2, 5))}, files=lambda v: {"alerts.json": json.dumps(v["a"])},
       solution='import csv\nimport json\n\nwith open("alerts.json", encoding="utf-8") as f:\n    alerts = json.load(f)\nwith open("alerts.csv", "w", encoding="utf-8", newline="") as f:\n    w = csv.DictWriter(f, fieldnames=["id", "host", "rule", "score"], extrasaction="ignore")\n    w.writeheader()\n    w.writerows(alerts)',
       probe=SHOW("alerts.csv"), hints=["DictWriter with your four fieldnames.", 'extrasaction="ignore" skips keys that aren\'t columns (otherwise it raises an error).'], v=3),
    Ex("12.6c", "write", "Average score per rule", "Load `alerts.json`. For each `rule` (sorted), print the rule and its average score rounded to 1 place, like `Malware 63.5`.",
       make=lambda r: {"a": _alerts_json(r, r.randrange(4, 10))}, files=lambda v: {"alerts.json": json.dumps(v["a"])},
       solution='import json\n\nwith open("alerts.json", encoding="utf-8") as f:\n    alerts = json.load(f)\nscores = {}\nfor a in alerts:\n    scores.setdefault(a["rule"], []).append(a["score"])\nfor rule in sorted(scores):\n    print(rule, round(sum(scores[rule]) / len(scores[rule]), 1))',
       hints=["Group the scores into a dict of lists.", "Average each list."], v=3),
    Ex("12.6d", "write", "Biggest transfer per host", "`transfers.csv` has `host,bytes`. Print each host (sorted) with its **largest** single transfer.",
       make=lambda r: {"c": _xfer_csv(r) + "".join(f"{D.host(r)},{r.randrange(100, 900000)}\n" for _ in range(4))}, files=lambda v: {"transfers.csv": v["c"]},
       solution='import csv\n\nbiggest = {}\nwith open("transfers.csv", encoding="utf-8", newline="") as f:\n    for row in csv.DictReader(f):\n        b = int(row["bytes"])\n        if b > biggest.get(row["host"], -1):\n            biggest[row["host"]] = b\nfor host in sorted(biggest):\n    print(host, biggest[host])',
       hints=["Keep the biggest so far per host in a dict.", "Compare with biggest.get(host, -1) so a new host always counts."], v=3),
    Ex("12.6e", "write", "Broken JSON Lines report", "Read `events.jsonl`. Print `bad line <n>` (n from 1) for every line that isn't valid JSON, then `ok <count>` for the good ones.",
       make=lambda r: {"l": [json.dumps({"type": r.choice(["dns", "http"]), "src": D.ip(r)}) if r.random() < 0.75 else r.choice(['{"type": "dns"', "not json", '{"src": }']) for _ in range(r.randrange(4, 9))]},
       files=lambda v: {"events.jsonl": "\n".join(v["l"]) + "\n"},
       solution='import json\n\nok = 0\nwith open("events.jsonl", encoding="utf-8") as f:\n    for n, line in enumerate(f, start=1):\n        try:\n            json.loads(line)\n        except json.JSONDecodeError:\n            print("bad line", n)\n        else:\n            ok += 1\nprint("ok", ok)',
       hints=["enumerate(f, start=1) numbers the lines.", "try json.loads; except json.JSONDecodeError."], v=3),
    Ex("12.6f", "write", "Merge intel into alerts", "`alerts` is a list of dicts with an `ip`; `intel.json` maps IPs to scores. Print `<ip> <score>` for each alert, with `-` for IPs not in the intel file.",
       make=lambda r: (lambda ips: {"a": [{"ip": r.choice(ips), "host": D.host(r)} for _ in range(r.randrange(3, 6))], "i": {ip: r.randrange(0, 100) for ip in r.sample(ips, 2)}})([D.public_ip(r) for _ in range(4)]),
       given=lambda v: f"alerts = {q(v['a'])}", files=lambda v: {"intel.json": json.dumps(v["i"])},
       solution='import json\n\nwith open("intel.json", encoding="utf-8") as f:\n    intel = json.load(f)\nfor a in alerts:\n    print(a["ip"], intel.get(a["ip"], "-"))',
       hints=["Load the intel dict once, before the loop.", 'intel.get(a["ip"], "-")'], v=3),
], v=3)


# ------------------------------------------------------------------ Unit 12 project
def _p12_make(r):
    ips = [D.public_ip(r) for _ in range(5)]
    intel = {ip: {"score": r.randrange(0, 100), "country": r.choice(D.COUNTRIES), "tags": r.sample(["tor", "scanner", "c2", "vpn", "botnet"], r.randrange(0, 3))}
             for ip in r.sample(ips, 3)}
    rows = ["time,host,user,src_ip,event"] + [f"{D.date_str(r)} {D.time_str(r)},{D.host(r)},{D.user(r)},{r.choice(ips)},{r.choice(D.EVENTS)}" for _ in range(r.randrange(5, 10))]
    return {"intel": intel, "csv": "\n".join(rows) + "\n"}


P12 = Ex("p12", "write", "Project: Offline threat-intel enrichment", """
Enrich your alerts with threat intel - without calling any API.

- `alerts.csv`: `time,host,user,src_ip,event`
- `intel.json`: an object mapping IPs to `{"score": n, "country": "XX", "tags": [...]}`. IPs not in it are unknown.

1. Write `enriched.json`: a JSON list with one object per alert, in file order, with the keys `time`, `host`, `user`, `src_ip`, `event`,
   plus `score` (the intel score, or `null` if unknown), `country` (or `null`) and `tags` (or an empty list). Use `indent=2`.
2. Print a summary:
   - `Alerts: N`
   - `Known-bad sources: K` - alerts whose source has a score of 70 or more
   - `Worst: <src_ip> (<score>)` - the alert source with the highest score (first one on a tie), or `Worst: none` if no alert's source is known
""", make=_p12_make, files=lambda v: {"alerts.csv": v["csv"], "intel.json": json.dumps(v["intel"], indent=2)},
       solution='import csv\nimport json\n\nwith open("intel.json", encoding="utf-8") as f:\n    intel = json.load(f)\nout = []\nwith open("alerts.csv", encoding="utf-8", newline="") as f:\n'
                '    for row in csv.DictReader(f):\n        info = intel.get(row["src_ip"], {})\n        row["score"] = info.get("score")\n        row["country"] = info.get("country")\n'
                '        row["tags"] = info.get("tags", [])\n        out.append(row)\nwith open("enriched.json", "w", encoding="utf-8") as f:\n    json.dump(out, f, indent=2)\n'
                'print(f"Alerts: {len(out)}")\nprint(f"Known-bad sources: {len([a for a in out if a[\'score\'] is not None and a[\'score\'] >= 70])}")\n'
                'known = [a for a in out if a["score"] is not None]\nif known:\n    worst = max(known, key=lambda a: a["score"])\n    print(f"Worst: {worst[\'src_ip\']} ({worst[\'score\']})")\nelse:\n    print("Worst: none")',
       probe='print(open("enriched.json", encoding="utf-8").read())',
       steps=["Load intel.json into a dict", "Read alerts.csv with DictReader", "For each row, look up its source IP with .get(ip, {}) and add the three fields",
              "json.dump the list (indent=2)", "Print the summary - watch out for None scores"],
       hints=["intel.get(row[\"src_ip\"], {}) gives an empty dict for unknown IPs, so .get() on it returns None.", "DictReader rows are dicts - you can add keys to them.",
              "Filter out None scores before comparing with >= or max()."], project=True,
       cases=[{"intel": {}, "csv": "time,host,user,src_ip,event\nt,h,u,1.1.1.1,login_failed\n"}])

QUIZ12 = [
    Ex("12.q1", "mcq", "DictReader", "With `csv.DictReader`, what is each row?",
       options=["A dict keyed by the header row's column names", "A list of the fields in the order they appear", "One string holding the whole line, commas and all", "A tuple of the row number and the line's text"],
       answer=0, why="DictReader uses the first line as the keys, so you can write row[\"user\"] instead of counting positions."),
    Ex("12.q2", "mcq", "loads or load", "What's the difference between `json.loads(text)` and `json.load(f)`?",
       options=["loads reads a string; load reads from an open file", "loads makes a list; load makes a dict", "loads checks the JSON is valid; load doesn't", "loads works for JSON Lines; load for one object"],
       answer=0, why="The s in loads is for string. load (and dump) work with file objects; loads (and dumps) with strings."),
    Ex("12.q3", "mcq", "JSON Lines", "A tool exports JSON Lines (`.jsonl`). How do you read it?",
       options=["json.loads() each line - every line is its own JSON object", "json.load() the whole file - it's one big JSON array", "csv.reader() it - JSON Lines are comma-separated", "eval() each line - it's safe because it's from a tool"],
       answer=0, why="JSON Lines holds one complete JSON object per line, so you loop over the lines and json.loads() each. Never eval() data."),
]

UNIT = Unit(12, "CSV and JSON", "Read and write the formats every security tool exports and every API speaks.", [L1, L2, L3, L4, L5, L6], P12, quiz=QUIZ12)
