"""Unit 12 - CSV and JSON: the formats every security tool exports and every API speaks."""
import json

from .course import Ex, Lesson, Unit, q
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

UNIT = Unit(12, "CSV and JSON", "Read and write the formats every security tool exports and every API speaks.", [L1, L2, L3, L4], P12)
