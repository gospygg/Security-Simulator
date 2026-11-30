"""Unit 2 - Strings: text is most of what security scripts handle (log lines, URLs, usernames, hashes)."""
from .course import Ex, Lesson, Unit, q
from . import data as D

# ------------------------------------------------------------------ 2.1 strings, len, escapes
L1 = Lesson("2.1", "Strings, quotes and len()", """
A **string** is text in quotes. Single or double quotes both work; pick the one that isn't inside your text:

```python run
print("It's a phishing email")
print('The subject said "Urgent: verify your account"')
```

`len()` counts the characters in a string, spaces included. Useful for checking things like hash or password length:

```python run
md5 = "5d41402abc4b2a76b9719d911017c592"
print(len(md5))
print(len("P@ss 1"))
```

**Escape sequences** start with a backslash and mean a special character: `\\n` is a new line, `\\t` is a tab.

```python run
print("Host:\\tWS-0142\\nUser:\\talice")
```

To join strings, use `+`. To repeat one, use `*`:

```python run
print("=" * 20)
print("user" + "@" + "example.com")
print("=" * 20)
```

Triple quotes (`\"\"\"...\"\"\"`) make a string that spans several lines, handy for report templates.
""", [
    Ex("2.1a", "write", "Hash length check", "`h` holds a file hash. Print how many characters it has.",
       make=lambda r: {"h": D.sha256(r) if r.random() < 0.5 else D.md5(r)}, given=lambda v: f"h = {q(v['h'])}",
       solution="print(len(h))", hints=["len() counts characters.", "print(len(h))"]),
    Ex("2.1b", "write", "Banner line", "Print a line of 30 `-` characters, then `INCIDENT REPORT`, then another line of 30 `-`. Use `*` - don't type 30 dashes.",
       solution='print("-" * 30)\nprint("INCIDENT REPORT")\nprint("-" * 30)',
       hints=['"-" * 30 makes a string of 30 dashes.', 'print("-" * 30), then the title, then the dashes again.']),
    Ex("2.1c", "write", "Build an email address", "`user` and `domain` are set. Print the email address `user@domain` using `+`.",
       make=lambda r: {"u": D.user(r), "d": D.domain(r)}, given=lambda v: f"user = {q(v['u'])}\ndomain = {q(v['d'])}",
       solution='print(user + "@" + domain)', hints=["Glue three strings with +: the user, an @, the domain.", 'print(user + "@" + domain)']),
    Ex("2.1d", "predict", "Escapes", "Type exactly what this prints.",
       code='print("A\\nB")\nprint(len("ab c"))\nprint("-" * 3 + "|")'),
], key=["Strings go in quotes: '...' or \"...\"", "len(s) counts characters", "\\n = new line, \\t = tab", "+ joins strings, * repeats one"])

# ------------------------------------------------------------------ 2.2 indexing and slicing
L2 = Lesson("2.2", "Indexing and slicing", """
Every character in a string has a position, its **index**, counting from **0**:

```
 s  =  " W  S  -  0  1  4  2 "
index:   0  1  2  3  4  5  6
from end:-7 -6 -5 -4 -3 -2 -1
```

```python run
host = "WS-0142"
print(host[0])     # first character
print(host[-1])    # last character
```

A **slice** `s[start:end]` takes the characters from `start` up to **but not including** `end`. Leave a side out to go to the edge:

```python run
host = "WS-0142"
print(host[0:2])   # "WS"
print(host[3:])    # "0142" - from 3 to the end
print(host[:2])    # "WS" - from the start
print(host[-4:])   # "0142" - the last 4
```

Slicing is how you pull fixed-position fields out of text, like the date at the start of a log line:

```python run
line = "2026-03-14 02:11:09 sshd: Failed password for root"
print(line[:10])     # the date
print(line[11:19])   # the time
```

Asking for an index past the end (`host[50]`) is an `IndexError`. A slice past the end is fine: it just stops at the end.
""", [
    Ex("2.2a", "write", "First and last", "`code` is an incident code. Print its first character, then (on the next line) its last character.",
       make=lambda r: {"c": f"{r.choice('ABCDEFGHJKLMNPRSTUVWXYZ')}{r.randrange(1000, 9999)}{r.choice('XYZQ')}"}, given=lambda v: f"code = {q(v['c'])}",
       solution="print(code[0])\nprint(code[-1])", hints=["Index 0 is the first character.", "Index -1 is the last one."]),
    Ex("2.2b", "write", "Date from a log line", "`line` is a log line that starts with a date like `2026-03-14`. Print just the date (the first 10 characters).",
       make=lambda r: {"l": D.auth_line(r)}, given=lambda v: f"line = {q(v['l'])}", solution="print(line[:10])",
       hints=["The date is characters 0 to 9.", "line[:10] stops before index 10."]),
    Ex("2.2c", "write", "Last four of a hash", "Analysts often quote just the end of a hash. Print the last 8 characters of `h`.",
       make=lambda r: {"h": D.sha256(r)}, given=lambda v: f"h = {q(v['h'])}", solution="print(h[-8:])",
       hints=["Negative indexes count from the end.", "h[-8:] takes from 8 from the end, to the end."]),
    Ex("2.2d", "fix", "Fix the slice", "This should print the time from the log line (like `02:11:09`) but prints the wrong part. Fix the slice.",
       make=lambda r: {"l": D.auth_line(r)}, given=lambda v: f"line = {q(v['l'])}", solution="print(line[11:19])",
       bug="print(line[10:18])\n", hints=["Count the positions: the date is 0-9, then a space at 10.", "The time starts at 11 and is 8 characters long: line[11:19]."]),
    Ex("2.2e", "predict", "Predict the slices", "Type exactly what this prints.",
       make=lambda r: {"h": r.choice(D.HOSTS)}, code=lambda v: f"h = {q(v['h'])}\nprint(h[0])\nprint(h[-2:])\nprint(h[:3])"),
], key=["Indexes start at 0; -1 is the last character", "s[a:b] goes from a up to (not including) b", "s[:n] = first n, s[-n:] = last n"])

# ------------------------------------------------------------------ 2.3 string methods
L3 = Lesson("2.3", "String methods", """
A **method** is a function that belongs to a value. You call it with a dot: `text.lower()`. String methods never change the original
string; they give you a new one.

| Method | Does |
|---|---|
| `s.lower()` / `s.upper()` | all lowercase / uppercase |
| `s.strip()` | removes spaces and newlines from both ends |
| `s.replace(a, b)` | every `a` becomes `b` |
| `s.startswith(x)` / `s.endswith(x)` | True or False |
| `s.count(x)` | how many times `x` appears |
| `s.find(x)` | the index where `x` first appears (-1 if it doesn't) |

```python run
user = "  Administrator \\n"
print(user.strip().lower())
print("ERROR ERROR WARN".count("ERROR"))
print("invoice.pdf.exe".endswith(".exe"))
```

**Normalizing** (strip + lower) matters in security: `Admin`, `ADMIN` and ` admin ` are the same account, and an attacker hopes your
script won't notice.

You can **chain** methods, left to right:

```python run
raw = "  WS-0142.Corp.Local  "
print(raw.strip().lower().replace(".corp.local", ""))
```
""", [
    Ex("2.3a", "write", "Normalize a username", "`raw` is a username typed into a form, with stray spaces and capitals. Print it stripped and lowercase.",
       make=lambda r: {"u": " " * r.randrange(0, 3) + "".join(c.upper() if r.random() < 0.4 else c for c in D.user(r)) + " " * r.randrange(1, 4)},
       given=lambda v: f"raw = {q(v['u'])}", solution="print(raw.strip().lower())",
       hints=["strip() removes the spaces at both ends.", "Chain them: raw.strip().lower()"]),
    Ex("2.3b", "write", "Defang a URL", "To share a malicious URL safely, analysts **defang** it: `http` becomes `hxxp` and every `.` becomes `[.]`. Print `url` defanged.",
       make=lambda r: {"u": D.url(r, True)}, given=lambda v: f"url = {q(v['u'])}", solution='print(url.replace("http", "hxxp").replace(".", "[.]"))',
       hints=["Use replace() twice.", 'url.replace("http", "hxxp").replace(".", "[.]")']),
    Ex("2.3c", "write", "Is it an executable?", "`name` is an email attachment's file name. Print `True` if it ends with `.exe` (in any capitals), otherwise `False`.",
       make=lambda r: {"n": r.choice(["invoice", "report", "scan_0412", "payroll", "resume"]) + r.choice([".pdf", ".PDF.exe", ".docx", ".exe", ".EXE", ".zip", ".pdf.exe"])},
       given=lambda v: f"name = {q(v['n'])}", solution='print(name.lower().endswith(".exe"))',
       hints=["Lowercase it first so .EXE counts too.", 'print(name.lower().endswith(".exe"))'],
       cases=[{'n': 'a.EXE'}, {'n': 'a.pdf'}, {'n': 'b.pdf.exe'}]),
    Ex("2.3d", "write", "Count the failures", "`log` holds several log lines in one string. Print how many times `Failed` appears in it.",
       make=lambda r: {"lines": [D.auth_line(r) for _ in range(r.randrange(3, 9))]}, given=lambda v: "log = " + q("\n".join(v["lines"])),
       solution='print(log.count("Failed"))', hints=["count() counts how many times a piece of text appears.", 'print(log.count("Failed"))']),
    Ex("2.3e", "predict", "Methods in a row", "Type exactly what this prints.",
       code='s = " Root "\nprint(s.strip().upper())\nprint("a.b.c".replace(".", "-"))\nprint("phish".find("i"))'),
], key=["Methods: s.lower(), s.upper(), s.strip(), s.replace(a, b)", "s.startswith(x) / s.endswith(x) give True/False",
        "s.count(x) and s.find(x)", "Methods return a new string - chain them left to right"])

# ------------------------------------------------------------------ 2.4 split and join
L4 = Lesson("2.4", "split() and join()", """
`split()` breaks a string into a **list** of pieces. With no argument it splits on any run of spaces; give it a separator to split on that
instead. You get the pieces by index, just like characters:

```python run
line = "Failed password for root from 203.0.113.9 port 51022"
parts = line.split()
print(parts)
print(parts[3])     # the user
print(parts[5])     # the source IP
```

```python run
csv_row = "2026-03-14,WS-0142,alice,login_failed"
fields = csv_row.split(",")
print(fields[1], fields[3])
```

`len()` works on the list too: `len(parts)` is how many pieces there are.

`join()` goes the other way: it glues a list of strings together, with the string you call it on between each one:

```python run
fields = ["WS-0142", "alice", "blocked"]
print(" | ".join(fields))
print(",".join(fields))
```

`split()` and `join()` are the bread and butter of log parsing. You'll use them in almost every script from here on.
""", [
    Ex("2.4a", "write", "Pull out the source IP", "`line` is an SSH log line like:\n\n`2026-03-14 02:11:09 sshd: Failed password for root from 203.0.113.9 port 51022`\n\nPrint just the source IP (the word after `from`).",
       make=lambda r: {"l": D.auth_line(r)}, given=lambda v: f"line = {q(v['l'])}", solution="print(line.split()[8])",
       hints=["split() turns the line into a list of words. Count which word the IP is, starting from 0.",
              "Words: 0 date, 1 time, 2 'sshd:', 3 Failed/Accepted, 4 password, 5 for, 6 user, 7 from, 8 IP.", "print(line.split()[8])"]),
    Ex("2.4b", "write", "CSV field", "`row` is one line of a CSV export: `date,host,user,event`. Print the user (the third field).",
       make=lambda r: {"row": f"{D.date_str(r)},{D.host(r)},{D.user(r)},{r.choice(D.EVENTS)}"}, given=lambda v: f"row = {q(v['row'])}",
       solution='print(row.split(",")[2])', hints=['Split on the comma: row.split(",")', "The third field is index 2."]),
    Ex("2.4c", "write", "Join an alert", "`host`, `user` and `event` are set. Print them joined with ` | ` between, like `WS-0142 | alice | login_failed`.",
       make=lambda r: {"h": D.host(r), "u": D.user(r), "e": r.choice(D.EVENTS)},
       given=lambda v: f"host = {q(v['h'])}\nuser = {q(v['u'])}\nevent = {q(v['e'])}", solution='print(" | ".join([host, user, event]))',
       hints=["Put them in a list: [host, user, event]", '" | ".join([...]) glues them with " | " between.']),
    Ex("2.4d", "write", "How many fields?", "`row` is a line from a pipe-separated log (fields separated by `|`). Print how many fields it has.",
       make=lambda r: {"f": [D.host(r), D.user(r), r.choice(D.EVENTS), D.ip(r)][:r.randrange(2, 5)] + [str(r.randrange(1, 99))]},
       given=lambda v: f"row = {q('|'.join(v['f']))}", solution='print(len(row.split("|")))',
       hints=['Split on "|" to get a list.', "len() of that list is the number of fields."]),
    Ex("2.4e", "predict", "Split and pick", "Type exactly what this prints.",
       make=lambda r: {"u": D.user(r), "h": D.host(r)},
       code=lambda v: f"s = \"{v['h']} {v['u']} 3\"\nparts = s.split()\nprint(parts[1])\nprint(len(parts))\nprint(\"-\".join(parts))"),
], key=["s.split() splits on spaces; s.split(\",\") on commas", "Pick a piece with its index: parts[0]", "\" | \".join(list) glues a list into one string"])

# ------------------------------------------------------------------ 2.5 f-strings
L5 = Lesson("2.5", "f-strings: formatting output", """
Gluing strings with `+` and `str()` gets messy. An **f-string** is a string with an `f` before the quote; anything inside `{ }` is
worked out and dropped into the text:

```python run
user = "alice"
failed = 14
print(f"{user} failed to log in {failed} times")
print(f"That's {failed * 2} by tomorrow at this rate")
```

After a colon inside the braces you can **format** the value:

| Format | Means | Example | Gives |
|---|---|---|---|
| `{x:.1f}` | 1 decimal place | `f"{2/3:.1f}"` | `0.7` |
| `{x:>8}` | right-align in 8 characters | `f"[{'ok':>8}]"` | `[      ok]` |
| `{x:<8}` | left-align in 8 characters | `f"[{'ok':<8}]"` | `[ok      ]` |
| `{x:,}` | thousands separators | `f"{1234567:,}"` | `1,234,567` |
| `{x:05}` | pad with zeros to 5 | `f"{42:05}"` | `00042` |

Alignment is how you make neat columns in a report:

```python run
print(f"{'HOST':<10}{'ALERTS':>7}")
print(f"{'WS-0142':<10}{12:>7}")
print(f"{'SRV-DC01':<10}{3:>7}")
```

From here on, f-strings are the normal way to build output.
""", [
    Ex("2.5a", "write", "An f-string alert", "`user`, `host` and `n` are set. Print:\n\n`ALERT: alice on WS-0142 - 7 failed logins`\n\nusing one f-string.",
       make=lambda r: {"u": D.user(r), "h": D.host(r), "n": r.randrange(3, 60)}, given=lambda v: f"user = {q(v['u'])}\nhost = {q(v['h'])}\nn = {v['n']}",
       solution='print(f"ALERT: {user} on {host} - {n} failed logins")',
       hints=['Start with f" and put each variable in braces.', 'print(f"ALERT: {user} on {host} - {n} failed logins")']),
    Ex("2.5b", "write", "Percent blocked", "`blocked` and `total` are counts of connections. Print `Blocked: 12.5%` - the percentage to 1 decimal place.",
       make=lambda r: (lambda t: {"b": r.randrange(1, t), "t": t})(r.randrange(20, 5000)), given=lambda v: f"blocked = {v['b']}\ntotal = {v['t']}",
       solution='print(f"Blocked: {blocked / total * 100:.1f}%")',
       hints=["The percentage is blocked / total * 100.", "Format it with :.1f inside the braces, then put % after the closing brace."]),
    Ex("2.5c", "write", "Neat columns", "`host` and `count` are set. Print the host left-aligned in 12 characters followed by the count right-aligned in 5, in one f-string (like `WS-0142        14`).",
       make=lambda r: {"h": D.host(r), "c": r.randrange(1, 999)}, given=lambda v: f"host = {q(v['h'])}\ncount = {v['c']}",
       solution='print(f"{host:<12}{count:>5}")', hints=["{host:<12} left-aligns in 12 characters.", "{count:>5} right-aligns in 5. Put them side by side in one f-string."]),
    Ex("2.5d", "write", "Big numbers", "`bytes_out` is a large number. Print `Exfil size: 1,234,567 bytes` with thousands separators.",
       make=lambda r: {"b": r.randrange(100_000, 900_000_000)}, given=lambda v: f"bytes_out = {v['b']}",
       solution='print(f"Exfil size: {bytes_out:,} bytes")', hints=["The , format adds thousands separators.", 'print(f"Exfil size: {bytes_out:,} bytes")']),
    Ex("2.5e", "predict", "Predict the formatting", "Type exactly what this prints.",
       make=lambda r: {"a": r.randrange(2, 9), "b": r.choice([3, 6, 7])},
       code=lambda v: f"a = {v['a']}\nb = {v['b']}\nprint(f\"{{a}}/{{b}} = {{a / b:.2f}}\")\nprint(f\"[{{a:03}}]\")"),
], key=["f\"...{x}...\" drops values into text", "{x:.1f} decimals, {x:>8} right-align, {x:<8} left-align", "{x:,} thousands separators, {x:05} zero-pad"])

# ------------------------------------------------------------------ 2.6 in and searching
L6 = Lesson("2.6", "Searching text with in", """
`in` asks "is this text inside that text?" and gives `True` or `False`. It's the simplest detection rule there is:

```python run
line = "2026-03-14 02:11:09 sshd: Failed password for root from 203.0.113.9"
print("Failed" in line)
print("Accepted" in line)
print("root" in line)
```

`not in` is the opposite. `in` is case-sensitive, so normalize first if case shouldn't matter:

```python run
subject = "URGENT: Verify Your Account Now"
print("verify" in subject)
print("verify" in subject.lower())
```

Combine it with `find()` and slicing to pull out what comes after a keyword:

```python run
line = "user=alice action=delete file=payroll.xlsx"
start = line.find("file=") + len("file=")
print(line[start:])
```

That pattern (find the label, skip past it, slice the rest) works on lots of key=value log formats.
""", [
    Ex("2.6a", "write", "Does it mention root?", "`line` is a log line. Print `True` if `root` appears in it, otherwise `False`.",
       make=lambda r: {"l": D.auth_line(r, who="root" if r.random() < 0.5 else None)}, given=lambda v: f"line = {q(v['l'])}",
       solution='print("root" in line)', hints=["in gives True or False.", 'print("root" in line)'],
       cases=[{'l': 'x Failed password for root from 1.2.3.4'}, {'l': 'x Failed password for bob from 1.2.3.4'}]),
    Ex("2.6b", "write", "Phishing words", "`subject` is an email subject line. Print `True` if it contains `password` in any capitals, otherwise `False`.",
       make=lambda r: {"s": r.choice(["Your PASSWORD expires today", "Lunch on Friday?", "Reset your Password now", "Q3 report attached", "password reset request"])},
       given=lambda v: f"subject = {q(v['s'])}", solution='print("password" in subject.lower())',
       hints=["Lowercase the subject first.", 'print("password" in subject.lower())'],
       cases=[{'s': 'Your PASSWORD expires'}, {'s': 'Lunch?'}]),
    Ex("2.6c", "write", "Value after a label", "`line` looks like `user=alice action=login src=203.0.113.9`. The `src=` part is always last. Print the value after `src=`.",
       make=lambda r: {"l": f"user={D.user(r)} action={r.choice(['login', 'logout', 'delete', 'upload'])} src={D.ip(r)}"},
       given=lambda v: f"line = {q(v['l'])}", solution='start = line.find("src=") + len("src=")\nprint(line[start:])',
       hints=['find("src=") gives where the label starts.', 'Add len("src=") to skip past it, then slice from there to the end.']),
    Ex("2.6d", "mcq", "Why normalize?", 'A rule flags emails when `"invoice" in subject` is True. An attacker sends the subject `INVOICE overdue`. What happens?',
       options=['It isn\'t flagged - "in" is case-sensitive, so the rule should check subject.lower()', "It's flagged, because in ignores case",
                "Python raises an error on capital letters", "It's flagged, but only if the email has an attachment"], answer=0,
       why='"invoice" in "INVOICE overdue" is False. Normalizing with .lower() first closes the gap.'),
], key=["\"x\" in s gives True/False; not in is the opposite", "in is case-sensitive - normalize with .lower() first",
        "Pull a value: start = s.find(label) + len(label); s[start:]"])

# ------------------------------------------------------------------ Unit 2 project
def _p2_make(r):
    return {"url": D.url(r, True), "ip": D.public_ip(r), "sha": D.sha256(r), "user": D.user(r)}


P2 = Ex("p2", "write", "Project: IOC defanger", """
You're writing the IOC section of a phishing report. The gray box has the indicators: `url`, `ip`, `sha` (a SHA-256 hash) and `user`
(who clicked).

Print exactly this layout (with the real values):

```
INDICATORS OF COMPROMISE
URL:    hxxps://login-verify[.]test/reset
Domain: login-verify[.]test
IP:     203[.]0[.]113[.]9
SHA256: 9f86d0...b0f00a08 (64 chars)
Victim: ALICE
```

- **URL** and **IP**: defanged (`http` → `hxxp`, every `.` → `[.]`)
- **Domain**: the part of the URL between `//` and the next `/`, defanged
- **SHA256**: the first 6 characters, `...`, the last 8, then the length in brackets
- **Victim**: the user in capitals
- The labels are padded so the values line up: use `{'URL:':<8}` style f-strings
""", make=_p2_make,
       given=lambda v: f"url = {q(v['url'])}\nip = {q(v['ip'])}\nsha = {q(v['sha'])}\nuser = {q(v['user'])}",
       solution='domain = url.split("/")[2]\n'
                'print("INDICATORS OF COMPROMISE")\n'
                'print(f"{\'URL:\':<8}{url.replace(\'http\', \'hxxp\').replace(\'.\', \'[.]\')}")\n'
                'print(f"{\'Domain:\':<8}{domain.replace(\'.\', \'[.]\')}")\n'
                'print(f"{\'IP:\':<8}{ip.replace(\'.\', \'[.]\')}")\n'
                'print(f"{\'SHA256:\':<8}{sha[:6]}...{sha[-8:]} ({len(sha)} chars)")\n'
                'print(f"{\'Victim:\':<8}{user.upper()}")',
       steps=["Print the title", "Defang the URL", "Get the domain (split the URL on /) and defang it", "Defang the IP",
              "Shorten the hash: first 6, ..., last 8, and its length", "The victim in capitals", "Pad every label to 8 characters so the values line up"],
       hints=['url.split("/") gives ["https:", "", "domain", "path"...] - the domain is index 2.', "Inside an f-string, use the other kind of quotes: f\"{'URL:':<8}\"",
              "sha[:6] and sha[-8:] give the two ends; len(sha) its length."], project=True)

UNIT = Unit(2, "Strings", "Text is most of what security scripts handle. Slice it, clean it, split it, search it and format it.",
            [L1, L2, L3, L4, L5, L6], P2)
