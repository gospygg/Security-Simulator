r"""Unit 11 - Regular expressions: finding and pulling out patterns (IPs, emails, hashes, URLs, fields) from messy text."""
from .course import Ex, Lesson, Unit, q, extend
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

# ================================================================== more practice (content version 3)
def _fw(r):
    return f"{D.date_str(r)} {D.time_str(r)} {r.choice(['DENY', 'ALLOW'])} src={D.ip(r)} dst={D.ip(r)} port={D.port(r)}"


def _applog(r, n=None):
    return "\n".join(r.choice([f"ERROR db timeout on {D.host(r)}", f"INFO user {D.user(r)} logged in", f"WARN disk 9{r.randrange(10)}% on {D.host(r)}",
                               f"ERROR auth failed for {D.user(r)}", f"INFO backup done in {r.randrange(5, 99)}s", f"DEBUG cache hit {r.randrange(100)}"])
                     for _ in range(n or r.randrange(5, 9)))


extend(L1, [
    Ex("11.1e", "write", "Who is it?", "`line` contains `user=` followed by a username. Use `re.search` with `user=\\w+` and print only the username.",
       make=lambda r: {"l": f"{D.date_str(r)} action={r.choice(D.EVENTS)} user={D.user(r)} src={D.ip(r)}"}, given=lambda v: f"line = {q(v['l'])}",
       solution='import re\n\nm = re.search(r"user=\\w+", line)\nprint(m.group().split("=")[1])',
       hints=[r'm = re.search(r"user=\w+", line)', 'The match is "user=alice" - split it on "=".'], v=3),
    Ex("11.1f", "write", "Lines with an error code", "`lines` is a list of messages. Print how many contain an error code: `ERR` followed by one or more digits.",
       make=lambda r: {"l": [r.choice([f"ERR{r.randrange(1, 999)} disk full", "all good", "ERR: unknown", f"retry after ERR{r.randrange(10, 99)}", "error 5"]) for _ in range(r.randrange(4, 8))]},
       given=lambda v: f"lines = {q(v['l'])}",
       solution='import re\n\ncount = 0\nfor line in lines:\n    if re.search(r"ERR\\d+", line):\n        count += 1\nprint(count)',
       hints=[r'r"ERR\d+" - "ERR:" has no digit right after it, so it doesn\'t count.', "A match is truthy; None is falsy."], v=3),
    Ex("11.1g", "write", "http or https", "Print each item in `items` that contains a web link: `http://` or `https://`. One pattern, using `?` for the optional `s`.",
       make=lambda r: {"i": [r.choice([D.url(r), D.domain(r), f"ftp://{D.domain(r)}/x", D.url(r), "httpd.conf"]) for _ in range(r.randrange(4, 7))]},
       given=lambda v: f"items = {q(v['i'])}",
       solution='import re\n\nfor i in items:\n    if re.search(r"https?://", i):\n        print(i)',
       hints=["s? means an optional s.", r'r"https?://"'], cases=[{"i": ["http://a.test/", "https://b.test/", "httpd"]}], v=3),
])

extend(L2, [
    Ex("11.2e", "write", "MD5 hashes", "Print every MD5 hash (exactly 32 hex characters, not part of something longer) in `text`, as a list.",
       make=lambda r: {"t": f"{_blob(r)} md5 {D.md5(r)} and {D.md5(r)}."}, given=lambda v: f"text = {q(v['t'])}",
       solution='import re\n\nprint(re.findall(r"\\b[a-f0-9]{32}\\b", text))',
       hints=["[a-f0-9]{32}", r"\b on both ends stops it matching half of a SHA-256."], v=3),
    Ex("11.2f", "write", "CVE IDs", "Print the unique CVE IDs (like `CVE-2026-12345`: 4 digits, then 4 to 7 digits) in `text`, sorted, as a list.",
       make=lambda r: (lambda c: {"t": f"Patch for {c[0]} and {c[1]} is out; {c[0]} is exploited. Ignore CVE-26-1 and CVE-2026-12."})([f"CVE-{r.randrange(2019, 2027)}-{r.randrange(1000, 99999)}" for _ in range(2)]),
       given=lambda v: f"text = {q(v['t'])}",
       solution='import re\n\nprint(sorted(set(re.findall(r"CVE-\\d{4}-\\d{4,7}", text))))',
       hints=[r'r"CVE-\d{4}-\d{4,7}"', "sorted(set(...)) for unique and sorted."], v=3),
    Ex("11.2g", "write", "Every URL", "Print every URL in `text` (`http://` or `https://` followed by non-space characters), as a list.",
       make=lambda r: {"t": " ".join([_blob(r), f"Second link: {D.url(r)} ."])}, given=lambda v: f"text = {q(v['t'])}",
       solution='import re\n\nprint(re.findall(r"https?://\\S+", text))',
       hints=[r"\S+ runs up to the next space.", r'r"https?://\S+"'], v=3),
])

extend(L3, [
    Ex("11.3d", "write", "Reorder a date", "`stamp` starts with a date like `2026-03-14`. Capture the year, month and day with groups and print them as `14/03/2026`.",
       make=lambda r: {"s": f"{D.date_str(r)} {D.time_str(r)} sshd"}, given=lambda v: f"stamp = {q(v['s'])}",
       solution='import re\n\nm = re.search(r"(\\d{4})-(\\d{2})-(\\d{2})", stamp)\nyear, month, day = m.groups()\nprint(f"{day}/{month}/{year}")',
       hints=[r'Three groups: (\d{4})-(\d{2})-(\d{2})', "year, month, day = m.groups()"], v=3),
    Ex("11.3e", "write", "User and domain", "For every email address in `text`, print `<user> at <domain>` (one per line, in order), using `re.findall` with two groups.",
       make=lambda r: {"t": _blob(r)}, given=lambda v: f"text = {q(v['t'])}",
       solution='import re\n\nfor user, domain in re.findall(r"([\\w.-]+)@([\\w.-]+\\.\\w+)", text):\n    print(user, "at", domain)',
       hints=["Group the part before @ and the part after it.", "findall with two groups gives (user, domain) tuples."], v=3),
    Ex("11.3f", "write", "Denied destinations", "`log` holds firewall lines like `... DENY src=1.2.3.4 dst=10.0.0.5 port=445`. Print `<dst>:<port>` for every **DENY** line, using one regex with groups.",
       make=lambda r: {"l": "\n".join(_fw(r) for _ in range(r.randrange(4, 9)))}, given=lambda v: f"log = {q(v['l'])}",
       solution='import re\n\nfor line in log.splitlines():\n    m = re.search(r"DENY src=\\S+ dst=(\\S+) port=(\\d+)", line)\n    if m:\n        print(f"{m.group(1)}:{m.group(2)}")',
       hints=["Put DENY in the pattern, so ALLOW lines don't match at all.", r'r"DENY src=\S+ dst=(\S+) port=(\d+)"'], v=3),
])

extend(L4, [
    Ex("11.4e", "write", "Hide who sent it", "Print `text` with the user part of every email replaced by `***` (keep the `@` and the domain).",
       make=lambda r: {"t": _blob(r)}, given=lambda v: f"text = {q(v['t'])}",
       solution='import re\n\nprint(re.sub(r"[\\w.-]+@", "***@", text))',
       hints=["Match the user part together with the @.", r're.sub(r"[\w.-]+@", "***@", text)'], v=3),
    Ex("11.4f", "write", "Only lines that start with it", "`lines` holds app log lines. Print the ones that **start** with `ERROR` - not ones that just mention it. Use `^`.",
       make=lambda r: {"l": _applog(r).split("\n") + [f"INFO retried after ERROR on {D.host(r)}"]}, given=lambda v: f"lines = {q(v['l'])}",
       solution='import re\n\nfor line in lines:\n    if re.search(r"^ERROR", line):\n        print(line)',
       hints=["^ pins the pattern to the start of the text.", r're.search(r"^ERROR", line)'], v=3),
    Ex("11.4g", "write", "Swap the date format", "Print `text` with every date like `2026-03-14` rewritten as `14/03/2026`. Use groups and `\\1 \\2 \\3` in the replacement.",
       make=lambda r: {"t": f"Opened {D.date_str(r)}, closed {D.date_str(r)} by {D.user(r)}."}, given=lambda v: f"text = {q(v['t'])}",
       solution='import re\n\nprint(re.sub(r"(\\d{4})-(\\d{2})-(\\d{2})", r"\\3/\\2/\\1", text))',
       hints=["Capture year, month and day.", r'The replacement r"\3/\2/\1" puts them back in a new order.'], v=3),
])

# ------------------------------------------------------------------ 11.5 compile, finditer, multiline (new lesson)
L5 = Lesson("11.5", "Reusable patterns: compile, finditer and MULTILINE", r"""
When the same pattern runs over thousands of lines, **compile** it once and reuse it. A compiled pattern has the same methods as `re`,
without the pattern argument:

```python run
import re

FAILED = re.compile(r"Failed password for (?P<user>\S+) from (?P<ip>\S+)")
lines = ["d t sshd: Failed password for root from 203.0.113.9 port 1", "d t sshd: Accepted password for bob from 10.0.0.5 port 2"]
for line in lines:
    m = FAILED.search(line)
    if m:
        print(m.group("user"), m.group("ip"))
```

Flags go in `compile` too: `re.compile(r"password", re.I)`.

`finditer()` is like `findall()`, but gives **match objects** one at a time - so you get groups *and* where each match was:

```python run
import re
text = "ping 10.0.0.5 then 203.0.113.9"
for m in re.finditer(r"\d{1,3}(?:\.\d{1,3}){3}", text):
    print(m.group(), "at", m.start())
```

`^` and `$` normally mean the start and end of the **whole** text. With `re.MULTILINE` (`re.M`) they mean the start and end of **each
line** - handy when a whole file is in one string:

```python run
import re
config = "# agent\nhost=WS-0142\nport=8443\n"
print(re.findall(r"^(\w+)=(.*)$", config, re.M))
```
""", [
    Ex("11.5a", "write", "Compile once", "Compile an IPv4 pattern once, then for each line in `lines` print how many IPs it contains.",
       make=lambda r: {"l": [r.choice([_fw(r), f"no address here {D.user(r)}", f"{D.ip(r)} -> {D.ip(r)} -> {D.ip(r)}"]) for _ in range(r.randrange(3, 6))]},
       given=lambda v: f"lines = {q(v['l'])}",
       solution='import re\n\nIP = re.compile(r"\\b\\d{1,3}(?:\\.\\d{1,3}){3}\\b")\nfor line in lines:\n    print(len(IP.findall(line)))',
       hints=[r'IP = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")', "IP.findall(line) - no pattern argument any more."], v=3),
    Ex("11.5b", "write", "Where are the emails?", "Using `re.finditer`, print each email address in `text` and the position it starts at, like `bob@evil.test 42`.",
       make=lambda r: {"t": _blob(r)}, given=lambda v: f"text = {q(v['t'])}",
       solution='import re\n\nfor m in re.finditer(r"[\\w.-]+@[\\w.-]+\\.\\w+", text):\n    print(m.group(), m.start())',
       hints=["finditer gives a match object per email.", "m.group() and m.start()"], v=3),
    Ex("11.5c", "write", "Settings from a whole file", "`config` is a whole config file in one string. Using `re.findall` with `re.M`, build a dict from the `key=value` lines (ignore comments) and print it.",
       make=lambda r: {"c": f"# agent config\nhost={D.host(r)}\n\nport={D.port(r)}\n# owner=nobody\nlevel={r.choice(['info', 'debug'])}\n"},
       given=lambda v: f"config = {q(v['c'])}",
       solution='import re\n\nprint(dict(re.findall(r"^(\\w+)=(.*)$", config, re.M)))',
       hints=["^ and $ match at each line with re.M; a # line can't start with \\w.", "dict() turns a list of (key, value) tuples into a dict."], v=3),
    Ex("11.5d", "write", "Scan a file", "Read `auth.log`. With **one compiled pattern** with named groups, count the Failed logins per IP and print each IP and count, IPs sorted.",
       make=lambda r: (lambda pool: {"l": "\n".join(D.auth_line(r, ok=r.random() > 0.6, src=r.choice(pool)) for _ in range(r.randrange(5, 12))) + "\n"})([D.public_ip(r) for _ in range(3)]),
       files=lambda v: {"auth.log": v["l"]},
       solution='import re\n\nFAILED = re.compile(r"Failed password for (?P<user>\\S+) from (?P<ip>\\S+)")\ncounts = {}\nwith open("auth.log", encoding="utf-8") as f:\n    for line in f:\n        m = FAILED.search(line)\n        if m:\n            ip = m.group("ip")\n            counts[ip] = counts.get(ip, 0) + 1\nfor ip in sorted(counts):\n    print(ip, counts[ip])',
       hints=["Compile before the loop; FAILED.search(line) inside it.", 'm.group("ip") then count with .get().'], v=3),
    Ex("11.5e", "write", "Compiled with a flag", "Compile a pattern that finds `password` or `passwd` in any capitals, then print each line of `lines` that matches.",
       make=lambda r: {"l": r.sample(["PASSWORD=Summer2026", "user=bob", "cat /etc/passwd", "Password reset sent", "pass the salt", "PassWd: ****", "login ok"], 5)},
       given=lambda v: f"lines = {q(v['l'])}",
       solution='import re\n\nPW = re.compile(r"passw(or)?d", re.I)\nfor line in lines:\n    if PW.search(line):\n        print(line)',
       hints=["(or)? makes the or optional: password or passwd.", "re.compile(pattern, re.I)"], v=3),
    Ex("11.5f", "write", "Redact many", "Compile a pattern for 64-character hex hashes, then print each string in `notes` with every hash replaced by `<sha256>`.",
       make=lambda r: {"n": [f"sample {D.sha256(r)} from {D.host(r)}", f"no hash on {D.host(r)}", f"{D.sha256(r)} and {D.sha256(r)}"]}, given=lambda v: f"notes = {q(v['n'])}",
       solution='import re\n\nHASH = re.compile(r"\\b[a-f0-9]{64}\\b")\nfor n in notes:\n    print(HASH.sub("<sha256>", n))',
       hints=["Compiled patterns have .sub() too.", 'HASH.sub("<sha256>", n)'], v=3),
], key=["P = re.compile(pattern, flags) then P.search / P.findall / P.sub", "finditer -> match objects with .group() and .start()", "re.M: ^ and $ match at every line"], v=3)

# ------------------------------------------------------------------ 11.6 review (new lesson)
L6 = Lesson("11.6", "Unit review: regex drills", """
No new reading - just reps. Search, pull out, capture, replace and validate: every one is something you'll do to real logs and reports.
""", [
    Ex("11.6a", "write", "Unique IPs, sorted properly", "Print every different IPv4 address in `text`, sorted numerically, one per line.",
       make=lambda r: {"t": _blob(r) + " " + _blob(r)}, given=lambda v: f"text = {q(v['t'])}",
       solution='import re\n\nips = set(re.findall(r"\\b\\d{1,3}(?:\\.\\d{1,3}){3}\\b", text))\nfor ip in sorted(ips, key=lambda ip: [int(p) for p in ip.split(".")]):\n    print(ip)',
       hints=["findall, then set() for unique.", 'Sort by the four numbers: key=lambda ip: [int(p) for p in ip.split(".")]'], v=3),
    Ex("11.6b", "write", "Errors per host", "`log` holds app lines. Count lines like `ERROR ... on <host>` per host (the word after `on` at the end), and print each host and count, hosts sorted.",
       make=lambda r: {"l": _applog(r, 10) + f"\nERROR db timeout on {D.host(r)}"}, given=lambda v: f"log = {q(v['l'])}",
       solution='import re\n\ncounts = {}\nfor m in re.finditer(r"^ERROR .* on (\\S+)$", log, re.M):\n    host = m.group(1)\n    counts[host] = counts.get(host, 0) + 1\nfor host in sorted(counts):\n    print(host, counts[host])',
       hints=["With re.M you can match the whole log at once, line by line.", r'r"^ERROR .* on (\S+)$" - "ERROR auth failed for x" has no "on", so it doesn\'t match.'], v=3),
    Ex("11.6c", "write", "Valid MAC addresses", "A MAC address is six pairs of hex digits (any case) separated by `:`. For each value in `macs`, print `<value> ok` or `<value> bad`.",
       make=lambda r: {"m": [r.choice([":".join(f"{r.randrange(256):02x}" for _ in range(6)), ":".join(f"{r.randrange(256):02X}" for _ in range(6)), "00:1A:2B:3C:4D", "00-1a-2b-3c-4d-5e", "zz:11:22:33:44:55", "001a2b3c4d5e"]) for _ in range(5)]},
       given=lambda v: f"macs = {q(v['m'])}",
       solution='import re\n\nfor m in macs:\n    if re.fullmatch(r"[0-9a-f]{2}(:[0-9a-f]{2}){5}", m, re.I):\n        print(m, "ok")\n    else:\n        print(m, "bad")',
       hints=["One pair, then (:pair) exactly 5 more times.", "fullmatch so nothing extra sneaks in; re.I for capitals."],
       cases=[{"m": ["00:1a:2b:3c:4d:5e", "00:1A:2B:3C:4D", "00:1A:2B:3C:4D:5E:6F"]}], v=3),
    Ex("11.6d", "write", "Defang the report", "Print `text` with every URL's `http` turned into `hxxp`, and every `.` inside an IP address or a URL turned into `[.]`. (Hint: one `re.sub` with a function as the replacement, or do the URLs and IPs one after the other.)",
       make=lambda r: {"t": f"Visit {D.url(r, True)} or {D.public_ip(r)} today. Thanks."}, given=lambda v: f"text = {q(v['t'])}",
       solution='import re\n\ndef fix(m):\n    return m.group().replace("http", "hxxp").replace(".", "[.]")\n\nprint(re.sub(r"https?://\\S+|\\b\\d{1,3}(?:\\.\\d{1,3}){3}\\b", fix, text))',
       hints=["A function given to re.sub gets each match and returns the replacement.", "The sentence's own full stops must stay - only change dots inside the matches."], v=3),
    Ex("11.6e", "write", "Parse web requests", "Each line in `requests` looks like `203.0.113.9 - - [14/Mar/2026:02:11:09] \"GET /login HTTP/1.1\" 401`. Print `<ip> <method> <path> <status>` for each, using named groups.",
       make=lambda r: {"q": [f'{D.ip(r)} - - [{r.randrange(1, 29):02d}/Mar/2026:{D.time_str(r)}] "{r.choice(["GET", "POST"])} {r.choice(D.PATHS)} HTTP/1.1" {r.choice([200, 301, 401, 404, 500])}' for _ in range(r.randrange(3, 6))]},
       given=lambda v: f"requests = {q(v['q'])}",
       solution='import re\n\nREQ = re.compile(r\'(?P<ip>\\S+) .*?"(?P<method>\\w+) (?P<path>\\S+) [^"]*" (?P<status>\\d+)\')\nfor line in requests:\n    m = REQ.search(line)\n    print(m.group("ip"), m.group("method"), m.group("path"), m.group("status"))',
       hints=[r'.*? skips ahead as little as possible, up to the first ".', r'[^"]* is "anything but a quote" - the HTTP/1.1 part.'], v=3),
    Ex("11.6f", "write", "Strong enough?", "A password passes if it's at least 12 characters and has a lowercase letter, an uppercase letter and a digit. For each in `pws` print `<pw> pass` or `<pw> fail`, using `re.search` for each rule.",
       make=lambda r: {"p": r.sample(["Summer2026!", "correcthorsebattery", "Tr0ub4dor&3xyz", "ALLCAPS12345", "Short1a", "LongEnough2026", "nodigitsHereAtAll"], 5)},
       given=lambda v: f"pws = {q(v['p'])}",
       solution='import re\n\nfor pw in pws:\n    if len(pw) >= 12 and re.search(r"[a-z]", pw) and re.search(r"[A-Z]", pw) and re.search(r"\\d", pw):\n        print(pw, "pass")\n    else:\n        print(pw, "fail")',
       hints=["One search per rule, joined with and.", "[a-z], [A-Z] and \\d"], v=3),
], v=3)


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

QUIZ11 = [
    Ex("11.q1", "mcq", "search or match", "What does `re.match(r\"\\d+\", \"port 443\")` return?",
       options=["None - match only looks at the very start of the text", "A match for 443 - match searches the whole text", "A match for 4 - match stops after the first character", "An error - the pattern needs ^ in front of it to work"],
       answer=0, why="re.match only tries at the beginning, where \"port\" isn't a digit. re.search would find 443 anywhere in the text."),
    Ex("11.q2", "mcq", "Raw strings", "Why are regex patterns written as `r\"\\d+\\.\\d+\"` with an `r` in front?",
       options=["So Python leaves the backslashes alone and re receives them as written", "So the pattern ignores capital letters without needing re.IGNORECASE", "So the pattern is compiled once and runs faster in a loop", "So the pattern matches the whole line instead of part of it"],
       answer=0, why="In a raw string, \\d stays as backslash-d for the regex engine. Without r, Python would treat some backslash pairs as its own escapes first."),
]

UNIT = Unit(11, "Regular expressions", "Find and pull out patterns anywhere in messy text: IPs, hashes, emails, URLs and log fields.", [L1, L2, L3, L4, L5, L6], P11, quiz=QUIZ11)
