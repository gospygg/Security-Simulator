r"""Unit 11 - Regular expressions: finding and pulling out patterns (IPs, emails, hashes, URLs, fields) from messy text."""
from .course import Ex, Lesson, Unit, q
from . import data as D


def _blob(r):
    """A messy chunk of text with indicators in it - an email body, a ticket, a paste."""
    parts = [f"Hi team, user {D.user(r)} reported a weird email from {D.user(r)}@{D.domain(r, True)}.",
             f"The link went to {D.url(r, True)} and the sender IP was {D.public_ip(r)}.",
             f"Attachment hash: {D.sha256(r)} (also seen from {D.public_ip(r)}).",
             f"Internal host {D.host(r)} at {D.private_ip(r)} contacted {D.domain(r, True)} on port {D.port(r)}.",
             f"Escalated by {D.user(r)}@contoso.local at {D.time_str(r)}."]
    r.shuffle(parts)
    return " ".join(parts)


# ------------------------------------------------------------------ 11.1 re.search and basic patterns
L1 = Lesson("11.1", "Regex basics: re.search()", r"""
A **regular expression** (regex) is a pattern that describes text. `split()` and `find()` need the text to be laid out exactly as you
expect; a regex can find "an IP address" or "a word followed by digits" anywhere.

```python run
import re

line = "Blocked connection from 203.0.113.9 to port 4444"
m = re.search(r"port \d+", line)
if m:
    print("found:", m.group())
```

`re.search(pattern, text)` returns a **match** (or `None` if there's no match); `m.group()` is the text that matched. Always write patterns
as **raw strings** - `r"..."` - so Python doesn't treat the backslashes as escapes.

The building blocks:

| Pattern | Matches |
|---|---|
| `\d` | one digit 0-9 |
| `\w` | one letter, digit or `_` |
| `\s` | one space, tab or newline |
| `.` | any one character (except newline) |
| `+` | one or more of the thing before it |
| `*` | zero or more of the thing before it |
| `?` | zero or one (optional) |
| `\.` | a real dot (a plain `.` means "any character") |

So `\d+` is "a run of digits", `\w+` "a word", and `\d+\.\d+` "a number with a decimal point".
""", [
    Ex("11.1a", "write", "Find the port", "`line` contains `port` followed by a number somewhere. Use `re.search` to print the number only. (Hint: search for `port \\d+`, then split the match.)",
       make=lambda r: {"l": f"{D.date_str(r)} DENY src={D.public_ip(r)} dst={D.private_ip(r)} port {D.port(r)} proto={r.choice(['tcp', 'udp'])}"}, given=lambda v: f"line = {q(v['l'])}",
       solution='import re\n\nm = re.search(r"port \\d+", line)\nprint(m.group().split()[1])', hints=['re.search(r"port \\d+", line) finds "port 445".', "m.group() is the matched text - split it and take the number."]),
    Ex("11.1b", "write", "Has a version number?", "For each string in `banners`, print `yes` if it contains a version like `2.4` or `8.9` (digits, a dot, digits), otherwise `no`.",
       make=lambda r: {"b": [r.choice(["Apache/2.4.41 (Ubuntu)", "OpenSSH_8.9p1", "nginx", "Microsoft-IIS/10.0", "ProFTPD Server", "Exim smtpd"]) for _ in range(4)]}, given=lambda v: f"banners = {q(v['b'])}",
       solution='import re\n\nfor b in banners:\n    if re.search(r"\\d+\\.\\d+", b):\n        print("yes")\n    else:\n        print("no")',
       hints=[r"\d+ is digits; \. is a real dot.", r're.search(r"\d+\.\d+", b) is a match or None.'], cases=[{"b": ["nginx", "Apache/2.4"]}]),
    Ex("11.1c", "mcq", "Why the backslash?", r'You want to match the literal text `1.5`. Which pattern only matches a real dot?',
       options=[r"`1\.5`", "`1.5`", r"`1\d5`", "`1+5`"], answer=0, why=r"A plain . means any character, so 1.5 also matches 1x5 or 125. \. matches only a dot."),
    Ex("11.1d", "predict", "What matched?", "Type exactly what this prints.",
       make=lambda r: {"u": D.user(r), "n": r.randrange(2, 99)},
       code=lambda v: f"import re\n\ns = \"user={v['u']} tries={v['n']}\"\nprint(re.search(r\"\\d+\", s).group())\nprint(re.search(r\"user=\\w+\", s).group())\nprint(re.search(r\"admin\", s))"),
], key=[r"re.search(r\"pattern\", text) -> match or None; m.group()", r"\d digit, \w word char, \s space, . any char", r"+ one or more, * zero or more, ? optional; \. a real dot", "Always use raw strings r\"...\""])

# ------------------------------------------------------------------ 11.2 findall
L2 = Lesson("11.2", "Finding every match: re.findall()", r"""
`re.findall(pattern, text)` returns a **list of every match** - this is how you pull all the indicators out of a block of text:

```python run
import re

text = "Seen 203.0.113.9 and 198.51.100.4, plus 10.0.0.5 internally."
ips = re.findall(r"\d+\.\d+\.\d+\.\d+", text)
print(ips)
```

**Repetition counts** make patterns tighter:

| Pattern | Means |
|---|---|
| `\d{3}` | exactly 3 digits |
| `\d{1,3}` | 1 to 3 digits |
| `[a-f0-9]{64}` | exactly 64 hex characters (a SHA-256 hash) |

`[...]` is a **character class**: any one of the characters inside. `[a-z]` is a range, `[A-Za-z0-9._-]` a set of allowed characters.

```python run
import re

text = "md5 5d41402abc4b2a76b9719d911017c592 and nothing else 12345"
print(re.findall(r"[a-f0-9]{32}", text))
print(re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "ip 10.1.2.3 version 1.2.3.4.5"))
```

`\b` is a **word boundary** - the edge between a word character and anything else - so a pattern doesn't match half of a longer thing.
(`(?:...)` groups without capturing - more in the next lesson.)
""", [
    Ex("11.2a", "write", "Every IP in the text", r"Print every IPv4 address in `text`, as a list, in the order they appear. Use `\d{1,3}` for each number.",
       make=lambda r: {"t": _blob(r)}, given=lambda v: f"text = {q(v['t'])}",
       solution='import re\n\nprint(re.findall(r"\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}", text))', hints=[r"Four groups of \d{1,3} with \. between them.", "re.findall returns a list."]),
    Ex("11.2b", "write", "SHA-256 hashes", "Print every SHA-256 hash (64 hex characters) in `text`, as a list.",
       make=lambda r: {"t": f"{_blob(r)} Second sample: {D.sha256(r)}. Not a hash: {D.md5(r)}."}, given=lambda v: f"text = {q(v['t'])}",
       solution='import re\n\nprint(re.findall(r"\\b[a-f0-9]{64}\\b", text))', hints=["[a-f0-9]{64} is 64 hex characters.", r"Add \b on both ends so a longer string doesn't half-match."]),
    Ex("11.2c", "write", "Email addresses", r"Print the unique email addresses in `text`, sorted, as a list. Use a pattern like `[\w.-]+@[\w.-]+\.\w+`.",
       make=lambda r: {"t": _blob(r) + " " + _blob(r)}, given=lambda v: f"text = {q(v['t'])}",
       solution='import re\n\nprint(sorted(set(re.findall(r"[\\w.-]+@[\\w.-]+\\.\\w+", text))))', hints=["findall, then set() for unique, then sorted().", r'r"[\w.-]+@[\w.-]+\.\w+"']),
    Ex("11.2d", "predict", "How many?", "Type exactly what this prints.",
       make=lambda r: {"a": r.randrange(1, 9), "b": r.randrange(10, 99), "c": r.randrange(100, 999)},
       code=lambda v: f"import re\n\ns = \"a{v['a']} b{v['b']} c{v['c']}\"\nprint(re.findall(r\"\\d+\", s))\nprint(re.findall(r\"\\d{{2}}\", s))\nprint(len(re.findall(r\"[a-c]\", s)))"),
], key=[r"re.findall(pattern, text) -> list of every match", r"{n} exactly n, {a,b} between a and b", r"[...] one of these characters; [a-f0-9] a range", r"\b word boundary"])

# ------------------------------------------------------------------ 11.3 groups
L3 = Lesson("11.3", "Capturing parts with groups", r"""
Round brackets in a pattern **capture** part of the match, so you can pull out several fields at once:

```python run
import re

line = "2026-03-14 02:11:09 sshd: Failed password for root from 203.0.113.9 port 51022"
m = re.search(r"(Failed|Accepted) password for (\S+) from (\S+)", line)
if m:
    result, user, ip = m.groups()
    print(result, user, ip)
    print(m.group(2))
```

- `m.group(1)`, `m.group(2)`... are the captured parts; `m.groups()` gives them all as a tuple.
- `a|b` means "a or b".
- `\S` is anything that **isn't** a space, so `\S+` is "a chunk of non-space characters" - great for fields.

With groups, `findall` returns a list of **tuples**:

```python run
import re

text = "user=alice ip=10.0.0.5; user=bob ip=203.0.113.9"
print(re.findall(r"user=(\w+) ip=(\S+?)(?:;|$)", text))
```

**Named groups** - `(?P<name>...)` - make long patterns readable: `m.group("user")`.
""", [
    Ex("11.3a", "write", "Parse an SSH line", "For every line in `log`, print `<result> <user> <ip>` using one regex with three groups.",
       make=lambda r: {"l": [D.auth_line(r) for _ in range(r.randrange(3, 7))]}, given=lambda v: "log = " + q("\n".join(v["l"])),
       solution='import re\n\nfor line in log.splitlines():\n    m = re.search(r"(Failed|Accepted) password for (\\S+) from (\\S+)", line)\n    if m:\n        print(*m.groups())',
       hints=[r'r"(Failed|Accepted) password for (\S+) from (\S+)"', "print(*m.groups()) prints the three parts with spaces between."]),
    Ex("11.3b", "write", "key=value pairs", "`line` holds `key=value` pairs separated by spaces. Use `re.findall` with two groups to print each pair as `key -> value`.",
       make=lambda r: {"l": f"user={D.user(r)} src={D.ip(r)} action={r.choice(['login', 'delete', 'upload'])} bytes={r.randrange(10, 99999)}"}, given=lambda v: f"line = {q(v['l'])}",
       solution='import re\n\nfor key, value in re.findall(r"(\\w+)=(\\S+)", line):\n    print(f"{key} -> {value}")', hints=[r'r"(\w+)=(\S+)" - two groups.', "findall gives (key, value) tuples - unpack them in the loop."]),
    Ex("11.3c", "write", "Named groups", r"Each line in `requests` is a web log like `203.0.113.9 GET /login 401`. Using a pattern with named groups `ip`, `method`, `path` and `status`, print the path of every request with status `401` or `403`.",
       make=lambda r: {"q": [f"{D.ip(r)} {r.choice(['GET', 'POST'])} {r.choice(D.PATHS)} {r.choice([200, 200, 401, 403, 404, 500])}" for _ in range(r.randrange(4, 9))] + [f"{D.ip(r)} POST /login {r.choice([401, 403])}"]},
       given=lambda v: f"requests = {q(v['q'])}",
       solution='import re\n\npat = r"(?P<ip>\\S+) (?P<method>\\S+) (?P<path>\\S+) (?P<status>\\d+)"\nfor line in requests:\n    m = re.search(pat, line)\n    if m and m.group("status") in ("401", "403"):\n        print(m.group("path"))',
       hints=[r"(?P<name>...) names a group.", 'm.group("status") is text - compare with "401", "403".'], cases=[{"q": ["1.1.1.1 GET /a 401", "1.1.1.1 GET /b 200", "2.2.2.2 POST /c 403"]}]),
], key=["(...) captures; m.group(1), m.groups()", "a|b either; \\S+ a non-space chunk", "findall with groups -> list of tuples", "(?P<name>...) and m.group(\"name\")"])

# ------------------------------------------------------------------ 11.4 sub, flags, anchors
L4 = Lesson("11.4", "Replacing, ignoring case, and anchors", r"""
`re.sub(pattern, replacement, text)` replaces every match - perfect for **redacting** sensitive data before sharing a log:

```python run
import re

line = "login alice from 203.0.113.9 card 4111 1111 1111 1111"
print(re.sub(r"\d{1,3}(\.\d{1,3}){3}", "[IP]", line))
print(re.sub(r"(\d{4} ){3}(\d{4})", r"**** **** **** \2", line))
```

In the replacement, `\1`, `\2` put back captured groups.

**Flags** change how matching works. `re.IGNORECASE` (or `re.I`) ignores capitals:

```python run
import re

print(bool(re.search(r"powershell", "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\POWERSHELL.EXE -enc", re.I)))
```

**Anchors** pin a pattern to a position: `^` = start of the text, `$` = end. `re.fullmatch()` means the **whole** string must match -
the right tool for validating input:

```python run
import re

for u in ["alice", "bob; rm -rf /", "j.doe"]:
    print(u, bool(re.fullmatch(r"[a-z][a-z0-9._]{2,19}", u)))
```
""", [
    Ex("11.4a", "write", "Redact the IPs", r"Print `text` with every IPv4 address replaced by `[REDACTED]`.",
       make=lambda r: {"t": _blob(r)}, given=lambda v: f"text = {q(v['t'])}",
       solution='import re\n\nprint(re.sub(r"\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}", "[REDACTED]", text))', hints=["re.sub(pattern, replacement, text)", "Use the IP pattern from lesson 11.2."]),
    Ex("11.4b", "write", "Suspicious commands, any case", "Print each command in `cmds` that mentions `mimikatz`, `-enc` or `invoke-expression`, in **any** capitals. One regex with `|` and `re.I`.",
       make=lambda r: {"c": r.sample(["powershell.exe -ENC SQBFAFgA", "notepad.exe report.txt", "Invoke-Expression (New-Object Net.WebClient)", "MIMIKATZ.exe privilege::debug",
                                      "ping 8.8.8.8", "explorer.exe", "powershell -NoProfile -File backup.ps1"], 5)}, given=lambda v: f"cmds = {q(v['c'])}",
       solution='import re\n\nfor c in cmds:\n    if re.search(r"mimikatz|-enc|invoke-expression", c, re.I):\n        print(c)', hints=["Join the words with | in one pattern.", "Pass re.I as the third argument."]),
    Ex("11.4c", "write", "Validate usernames", r"A valid username is 3-16 characters: lowercase letters, digits or `_`, starting with a letter. For each name in `names`, print `<name> ok` or `<name> rejected`. Use `re.fullmatch`.",
       make=lambda r: {"n": [r.choice([D.user(r), "ab", "admin'--", "Bob", "x_1", "svc_backup", "9lives", "a" * 20, "o'brien"]) for _ in range(5)]}, given=lambda v: f"names = {q(v['n'])}",
       solution='import re\n\nfor n in names:\n    if re.fullmatch(r"[a-z][a-z0-9_]{2,15}", n):\n        print(n, "ok")\n    else:\n        print(n, "rejected")',
       hints=["One letter, then 2-15 more allowed characters = 3-16 in total.", r'r"[a-z][a-z0-9_]{2,15}" with re.fullmatch.'], cases=[{"n": ["ab", "abc", "a" * 16, "a" * 17, "1ab", "Abc"]}]),
    Ex("11.4d", "mcq", "search or fullmatch?", r'Validating a port field with `re.search(r"\d+", value)` accepts `"443; DROP TABLE"`. Why?',
       options=["search finds a match anywhere, so the leading digits are enough", r"\d+ also matches letters, spaces and symbols", "search skips over spaces and punctuation",
                "Regex can't tell numbers apart from other text"], answer=0,
       why="re.search succeeds if the pattern appears anywhere. For validation use re.fullmatch (or ^...$), so the whole value must match."),
], key=["re.sub(pattern, repl, text); \\1 puts a group back", "re.I ignores case", "^ start, $ end; re.fullmatch() for validating whole values"])

# ------------------------------------------------------------------ Unit 11 project
P11 = Ex("p11", "write", "Project: IOC extractor", r"""
An analyst pasted a phishing report into `report.txt`. Pull every indicator out of it, de-duplicate, and print a defanged IOC list.

Print these sections, in this order, each with its items **sorted** and **unique**, one per line with two spaces in front:

```
IPs (3):
  198[.]51[.]100[.]4
  ...
Domains (2):
  login-verify[.]test
  ...
Emails (2):
  ...
SHA256 (1):
  ...
```

- **IPs**: every IPv4 address (use `\b` boundaries), defanged (`.` → `[.]`)
- **Domains**: the host part of every URL (`http://` or `https://` up to the next `/`), defanged
- **Emails**: every email address, with the `@` kept and dots defanged (`bob@evil[.]test`)
- **SHA256**: every 64-hex-character hash (not defanged)
- A section with nothing in it still prints its title with `(0)`
""", make=lambda r: {"t": "\n".join(_blob(r) for _ in range(r.randrange(2, 4)))}, files=lambda v: {"report.txt": v["t"] + "\n"},
       solution='import re\n\nwith open("report.txt", encoding="utf-8") as f:\n    text = f.read()\n\n\ndef defang(s):\n    return s.replace(".", "[.]")\n\n\n'
                'sections = [\n    ("IPs", re.findall(r"\\b\\d{1,3}(?:\\.\\d{1,3}){3}\\b", text)),\n    ("Domains", re.findall(r"https?://([^/\\s]+)", text)),\n'
                '    ("Emails", re.findall(r"[\\w.-]+@[\\w.-]+\\.\\w+", text)),\n    ("SHA256", re.findall(r"\\b[a-f0-9]{64}\\b", text)),\n]\n'
                'for title, found in sections:\n    items = sorted(set(found))\n    print(f"{title} ({len(items)}):")\n    for item in items:\n'
                '        print("  " + (item if title == "SHA256" else defang(item)))',
       steps=["Read the whole file into one string", "One findall per indicator type", "For URLs, capture just the host: https?://([^/\\s]+)",
              "sorted(set(...)) for each list", "Defang everything except the hashes; print titles with counts"],
       hints=[r"https? matches http or https; [^/\s]+ is 'anything up to a slash or space'.", "A list of (title, matches) pairs lets one loop print every section.",
              "Remember the (0) case: the title prints even when the list is empty."], project=True,
       cases=[{"t": "nothing to see here"}])

UNIT = Unit(11, "Regular expressions", "Find and pull out patterns anywhere in messy text: IPs, hashes, emails, URLs and log fields.", [L1, L2, L3, L4], P11)
