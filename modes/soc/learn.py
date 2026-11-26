"""SOC Analyst - Learn: everything a beginner needs, inside SOC mode only.

  Library        SOC fundamentals articles (basics.py)
  SIEM course    step-by-step lessons on searching, each with 'Try it' searches against the Practice Range
  Log sources    what every index contains, its fields and a real example line
  Playbooks      high-level playbooks with embedded runbooks (playbooks.py / runbooks.py)
  Mission guides the full step-by-step guide for every story mission (story.py)
  Decoder        Base64 / PowerShell -EncodedCommand / URL / hex decoding, defang & refang
"""
import base64
import binascii
import re
import urllib.parse

from . import basics, playbooks, runbooks, story, world

COURSE = []


def lesson(lid, title, why, body, tries):
    COURSE.append({"id": lid, "title": title, "why": why, "body": body.strip("\n"), "tries": tries})


lesson("c1", "What a SIEM is", "Every SOC lives in one. Know what it does before you use it.", """
A **SIEM** (Security Information and Event Management) collects logs from every system - servers, laptops, firewalls,
cloud services - into one place, makes them searchable, and runs **detection rules** that raise **alerts**.

At Kestrel the SIEM receives about 2,000 events an hour on a normal day. Nobody reads them all. You **search** them.

- **Event** - one log line, with a time stamp.
- **Index** - a bucket of logs from one kind of source (`linux`, `firewall`, `dns`...).
- **Field** - a named piece of an event (`src_ip`, `user`, `action`...).
- **Detection rule** - a saved search that runs on a schedule and creates an alert when it finds something.
- **Alert / notable event** - what lands in Incident Review for an analyst to triage.

Real products: Splunk, Microsoft Sentinel, Elastic, IBM QRadar. This app's search language works like Splunk's SPL,
the most common one in job postings.
""", ["index=*", "index=* | stats count by index"])

lesson("c2", "Indexes, hosts and sourcetypes", "Choosing where to look is the first word of every search.", """
Every search starts by choosing **where**: `index=linux`, `index=firewall`, or `index=*` for everything.

- **host** - the machine that produced the log (`WEB01`, `DC01`, `FW01`).
- **sourcetype** - the log *format* (`linux_secure`, `pan:traffic`, `WinEventLog:Security`).

Searching a specific index is faster and gives cleaner results than `index=*`.
See **Log sources** for what every index holds.
""", ["index=linux", "index=firewall | stats count by sourcetype", "index=wineventlog | stats count by host"])

lesson("c3", "Filtering: terms, fields, AND / OR / NOT", "A search is a filter - each condition narrows it.", """
- **Bare words** match anywhere in the raw text: `index=linux Failed`
- **field=value** matches a field exactly: `action=failure`, `user=root`
- Conditions next to each other are **AND**ed: `index=linux action=failure user=root`
- **OR** must be written (and binds tighter than the implicit AND): `user=root OR user=admin`
- **NOT** excludes: `NOT user=root`
- **Wildcards**: `dest_ip=10.10.*`, `uri="*cmd=*"` (values containing = or spaces need quotes)
- **Quotes** for values with spaces: `subject="Your payslip is ready"`
- **Comparisons**: `status>=400`, `bytes_out>100000000`, `dest_port!=443`
""", ["index=linux action=failure user=root", "index=linux action=failure NOT user=root", "index=firewall dest_port=3389 OR dest_port=22",
      "index=web status>=400"])

lesson("c4", "Time", "When something happened is half of every investigation.", """
The **time picker** next to the search box sets the range. You can also write it in the search:
`earliest=-60m`, `earliest=-24h latest=-1h`.

The **timeline** (bar chart above the events) shows how many events fell in each time slice. Spikes jump out.

All times in this SIEM are **UTC**. Kestrel is in US Central time (UTC-6), so 14:00 UTC is 8 AM in Houston.
Real SOCs use UTC so logs from different places line up.
""", ["index=linux action=failure", "index=linux action=failure earliest=-30m", "index=firewall action=blocked | timechart span=10m count"])

lesson("c5", "Counting with stats", "Numbers answer questions; lists of events don't.", """
The pipe `|` sends results into a command. **stats** is the one you'll use most:

- `| stats count` - how many events
- `| stats count by src_ip` - one row per source, with its count
- `| stats dc(user) as users by src_ip` - **distinct count**: how many different users per source
- `| stats sum(bytes_out) as total by src` - add numbers up
- `| stats min(_time) as first max(_time) as last by src_ip` - first and last seen
- `| stats values(user) by src_ip` - list the different values

Then sort: `| sort -count` (minus = biggest first) and `| head 10`.
""", ["index=linux action=failure | stats count by src_ip | sort -count | head 10",
      "index=linux action=failure | stats dc(user) as users count by src_ip | sort -count",
      "index=proxy | stats sum(bytes_out) as sent by src | sort -sent"])

lesson("c6", "Shaping results: table, dedup, rename, top", "Make results readable for you - and for the report.", """
- `| table _time src_ip user action` - only these columns, in this order
- `| dedup src_ip` - keep the first event per source
- `| rename src_ip as attacker` - nicer column names
- `| top user` / `| rare user` - most / least common values with percentages
- `| head 5` / `| tail 5`
""", ["index=linux action=success | table _time host user src_ip", "index=dns | top src", "index=web | rare uri_path"])

lesson("c7", "where and eval", "Calculate new values and filter on them.", """
- `| eval mb = round(bytes_out / 1000000, 1)` - make a new field
- `| where count > 20` - filter AFTER a stats (you can't use field=value on a calculated column)
- `| eval suspicious = if(count > 20, "yes", "no")`

Detection rules are often just: **count something, then where it's above a threshold.**
""", ["index=linux action=failure | stats count by src_ip | where count > 20",
      "index=proxy | stats sum(bytes_out) as b by src | eval mb = round(b/1000000, 1) | sort -mb"])

lesson("c8", "Pivoting: how investigations actually move", "One clue leads to the next search.", """
Investigations are a chain of searches. Each answer gives you the next thing to look for:

1. Alert says **WS03** contacted a weird domain → search proxy for WS03.
2. Find the domain → search **dns** and **proxy** for *every* host that contacted it (is it spreading?).
3. Find the user on WS03 → search **signin** and **wineventlog** for that user.
4. Find a file hash → search **edr** for that hash everywhere.

In the results, **click any field value** to add it to your search - that's a pivot.
""", ["index=dns domain=*.top | stats count by src, domain", "index=edr | stats dc(host) as hosts by sha256 | sort -hosts | head 5"])

lesson("c9", "rex: pull fields out of raw text", "When the field you need isn't extracted.", """
`rex` uses a regular expression with a **named group** to create a field:

`| rex field=_raw "from (?<ip>\\d+\\.\\d+\\.\\d+\\.\\d+)"`

Then you can `stats count by ip`. Regular expressions are a skill of their own - Script Lab teaches them in depth.
""", ["index=linux | rex field=_raw \"for (invalid user )?(?<who>\\S+) from\" | stats count by who | sort -count"])


def log_sources(sample_session=None):
    out = []
    for idx, desc in world.INDEXES.items():
        out.append({"index": idx, "desc": desc})
    return out


# ------------------------------------------------------------------ decoder
def decode(kind, text):
    t = str(text).strip()
    try:
        if kind == "b64":
            return base64.b64decode(t + "=" * (-len(t) % 4)).decode("utf-8", "replace")
        if kind == "ps":
            m = re.search(r"-e(?:nc(?:odedcommand)?)?\s+([A-Za-z0-9+/=]+)", t, re.I)
            b = m.group(1) if m else t
            return base64.b64decode(b + "=" * (-len(b) % 4)).decode("utf-16-le", "replace")
        if kind == "url":
            return urllib.parse.unquote_plus(t)
        if kind == "hex":
            return binascii.unhexlify(re.sub(r"[^0-9a-fA-F]", "", t)).decode("utf-8", "replace")
        if kind == "defang":
            return t.replace("https://", "hxxps://").replace("http://", "hxxp://").replace(".", "[.]").replace("@", "[@]")
        if kind == "refang":
            return t.replace("hxxp", "http").replace("[.]", ".").replace("[@]", "@").replace("(.)", ".")
        if kind == "b64enc":
            return base64.b64encode(t.encode()).decode()
    except (binascii.Error, ValueError) as e:
        return f"(couldn't decode: {e})"
    return "(unknown decoder)"


def catalog():
    return {
        "articles": [{"id": a["id"], "cat": a["cat"], "title": a["title"]} for a in basics.ARTICLES],
        "article_cats": basics.CATS,
        "course": [{"id": c["id"], "title": c["title"]} for c in COURSE],
        "playbooks": playbooks.catalog(),
        "procedures": [{"id": k, "title": v["title"]} for k, v in playbooks.PROCEDURES.items()],
        "missions": [{"id": m["id"], "chapter": m["chapter"], "title": m["title"]} for m in story.MISSIONS],
        "chapters": story.CHAPTERS,
        "sources": log_sources(),
    }


def article(aid):
    return basics.BY_ID[aid]


def course(cid):
    return next(c for c in COURSE if c["id"] == cid)


def playbook(pid):
    if pid in playbooks.PROCEDURES:
        return {"procedure": True, "id": pid, **playbooks.PROCEDURES[pid]}
    p = playbooks.BY_ID[pid]
    return {"playbook": p, "runbooks": {r: runbooks.RUNBOOKS[r] for ph in p["phases"] for r in ph["runbooks"]}}


def severity():
    return {"levels": playbooks.SEVERITY, "rules": playbooks.SEVERITY_RULES}
