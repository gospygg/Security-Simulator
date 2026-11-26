"""Script Lab - Learn: a beginner course in Python, Bash and PowerShell (same lessons, three languages), a cheat sheet,
and sample data sets for 'Try it'. Every example runs for real on the sample files."""
from . import tasks_core as T

# name -> (task that generates it, params, seed, description)
SAMPLES = {
    "app": ("head_n", {"N": "5"}, 11, "app.log - application log: DATE TIME LEVEL HOST MESSAGE"),
    "auth": ("count_failed_ssh", {}, 12, "auth.log - Linux SSH server log with a brute-force attack"),
    "access": ("http_status", {}, 13, "access.log - Apache web server log"),
    "csv": ("csv_totals", {}, 14, "transfers.csv - proxy export: user,dest,bytes"),
    "json": ("json_sev", {"SEV": "high"}, 15, "alerts.json - SIEM alerts as JSON"),
    "b64": ("b64_decode", {}, 16, "encoded.txt - Base64 strings"),
    "logs": ("multi_files", {}, 17, "logs/ - a folder of server logs"),
}


def sample_files(name):
    tid, p, seed, _ = SAMPLES.get(name, SAMPLES["app"])
    return T.case(tid, p, seed)["files"]


def L(lid, title, why, sample, python, bash, powershell):
    LESSONS.append({"id": lid, "title": title, "why": why, "sample": sample,
                    "langs": {"python": {"text": python[0], "code": python[1].strip("\n") + "\n"},
                              "bash": {"text": bash[0], "code": bash[1].strip("\n") + "\n"},
                              "powershell": {"text": powershell[0], "code": powershell[1].strip("\n") + "\n"}}})


LESSONS = []

L("run", "Run a script, print something", "Every script ends with output someone reads. Start there.", "app",
  ("A Python script is a text file of instructions run top to bottom. `print()` writes a line of output. Text goes in quotes. "
   "Lines starting with `#` are comments - Python ignores them.\n\nPress **Run**: the output appears below.",
   '# my first script\nprint("Hello, Copperline")\nprint("2 + 3 =", 2 + 3)'),
  ("A Bash script is a list of commands - the same ones you'd type in a terminal. `echo` prints a line. `#` starts a comment.",
   '# my first script\necho "Hello, Copperline"\necho "2 + 3 = $((2 + 3))"'),
  ("In PowerShell, any value that isn't stored or piped somewhere is printed. A string on its own line prints itself. "
   "`Write-Output` does the same thing explicitly. `#` starts a comment.",
   '# my first script\n"Hello, Copperline"\nWrite-Output "2 + 3 = $(2 + 3)"'))

L("vars", "Variables: numbers and text", "Variables hold values so you can reuse and change them - counters, names, thresholds.", "app",
  ("`name = value` stores a value. Text is a **string** (`\"web01\"`), whole numbers are **int**. `int(\"42\")` turns text into a "
   "number; `str(42)` goes the other way. f-strings put variables inside text: `f\"{host} has {n} errors\"`.",
   'host = "web01"\nerrors = 3\nerrors = errors + 1\nprint(f"{host} has {errors} errors")\nprint(int("40") + 2)'),
  ("`name=value` - **no spaces** around `=` (a very common mistake). Read it back with `$name`. Bash variables are text; do maths "
   "inside `$(( ))`.",
   'host="web01"\nerrors=3\nerrors=$((errors + 1))\necho "$host has $errors errors"'),
  ("Variables start with `$`: `$host = 'web01'`. Inside **double** quotes variables are expanded; single quotes are taken literally. "
   "`[int]'40'` converts text to a number.",
   "$host = 'web01'\n$errors = 3\n$errors = $errors + 1\n\"$host has $errors errors\"\n[int]'40' + 2"))

L("if", "Decisions: if / else", "Detection is decisions: is this line a failure? Is the count over the threshold?", "app",
  ("`if condition:` runs the indented block only when the condition is True. Compare with `==`, `!=`, `<`, `>=`. Combine with "
   "`and` / `or`. Indentation (4 spaces) is how Python knows what's inside the if.",
   'count = 12\nif count >= 10:\n    print("ALERT: brute force")\nelif count > 0:\n    print("some failures")\nelse:\n    print("quiet")'),
  ("`if [[ ... ]]; then ... fi`. Numbers compare with `-ge -gt -lt -eq`; text with `==` and `!=`. Spaces inside `[[ ]]` are required.",
   'count=12\nif [[ $count -ge 10 ]]; then\n  echo "ALERT: brute force"\nelif [[ $count -gt 0 ]]; then\n  echo "some failures"\nelse\n  echo "quiet"\nfi'),
  ("`if (condition) { ... }`. Comparisons are words: `-eq -ne -gt -ge -lt -le`, plus `-like` (wildcards) and `-match` (regex). "
   "**`>` is NOT greater-than** in PowerShell - it writes to a file.",
   "$count = 12\nif ($count -ge 10) { 'ALERT: brute force' }\nelseif ($count -gt 0) { 'some failures' }\nelse { 'quiet' }"))

L("loops", "Loops", "Logs have thousands of lines. Loops do the same thing to each one.", "app",
  ("`for item in collection:` runs the block once per item. `range(3)` gives 0, 1, 2. `break` stops a loop early; `continue` skips "
   "to the next item.",
   'hosts = ["web01", "db01", "mail01"]\nfor h in hosts:\n    print("checking", h)\nfor i in range(3):\n    print("try", i)'),
  ("`for x in a b c; do ... done`. `while read -r line; do ... done < file` is the standard way to loop over a file's lines.",
   'for h in web01 db01 mail01; do\n  echo "checking $h"\ndone\nfor i in 0 1 2; do echo "try $i"; done'),
  ("`foreach ($x in $list) { }` loops over a list. In a pipeline, `ForEach-Object { }` runs once per item and `$_` is the current item.",
   "$hosts = 'web01', 'db01', 'mail01'\nforeach ($h in $hosts) { \"checking $h\" }\n0..2 | ForEach-Object { \"try $_\" }"))

L("files", "Reading files line by line", "Logs are files. Reading them safely, one line at a time, is the core skill.", "app",
  ("`with open(\"app.log\") as f:` opens a file and closes it automatically. Looping over `f` gives one line at a time - each still "
   "ends with a newline, so print with `end=\"\"` (or `line.strip()` it first).",
   'with open("app.log") as f:\n    for line in f:\n        print("LINE:", line.strip())'),
  ("Most commands take a file name directly (`cat`, `head`, `grep`, `awk`). To loop yourself: `while read -r line; do ...; done < app.log`. "
   "`-r` stops backslashes being mangled.",
   'head -n 3 app.log\nwhile read -r line; do\n  echo "LINE: $line"\ndone < app.log'),
  ("`Get-Content file` outputs one line at a time down the pipeline. `-TotalCount` / `-Tail` take the first / last N. "
   "`Get-Content file -Raw` gives the whole file as ONE string (needed for JSON).",
   "Get-Content app.log -TotalCount 3\nGet-Content app.log | ForEach-Object { \"LINE: $_\" }"))

L("strings", "Working with text", "Every field you pull out of a log is a piece of text: split it, test it, change it.", "app",
  ("`'a b c'.split()` -> list of words. `'x' in s` tests containment (case-sensitive). `s.lower()`, `s.strip()`, `s.replace(a, b)`, "
   "`s.startswith(x)`. Slicing: `s[:2]` first 2 characters, `s[-3:]` last 3.",
   'line = "2026-03-04 10:22:01 ERROR web01 Database timeout"\nparts = line.split()\nprint(parts[2], parts[3])\nprint("timeout" in line.lower())\nprint(parts[1][:2])'),
  ("`awk '{print $3}'` prints field 3. `cut -c1-2` cuts characters. `tr 'A-Z' 'a-z'` lowercases. `sed 's/old/new/g'` replaces. "
   "`${var:0:2}` slices a variable.",
   "awk '{print $3, $4}' app.log | head -n 3\nline=\"10:22:01\"\necho \"${line:0:2}\"\necho \"Database TIMEOUT\" | tr 'A-Z' 'a-z'"),
  ("`$s -split ' '` -> array. `.ToLower()`, `.Trim()`, `.Replace(a, b)`, `.Substring(0, 2)`, `.StartsWith(x)`. `-like '*x*'` "
   "is a wildcard test; `-match` is a regex test (case-insensitive; `-cmatch` is case-sensitive).",
   "$line = '2026-03-04 10:22:01 ERROR web01 Database timeout'\n$p = $line -split ' '\n\"$($p[2]) $($p[3])\"\n$line.ToLower() -like '*timeout*'\n$p[1].Substring(0, 2)"))

L("lists", "Lists and arrays", "Collect results first, then sort, count, slice or print them.", "app",
  ("A list: `[1, 2, 3]`. `.append(x)` adds. `len(lst)` counts. Index from 0; negative indexes count from the end: `lst[-1]` is the last. "
   "Slices: `lst[:3]`, `lst[-5:]`.",
   'with open("app.log") as f:\n    lines = f.readlines()\nprint(len(lines), "lines")\nprint("last:", lines[-1].strip())\nerrors = []\nfor l in lines:\n    if " ERROR " in l:\n        errors.append(l.split()[3])\nprint(errors)'),
  ("Bash arrays: `a=(x y z)`, `${a[0]}`, all items `${a[@]}`, count `${#a[@]}`. Most Bash work skips arrays and uses pipelines instead.",
   'hosts=(web01 db01 mail01)\necho "${hosts[0]} and ${#hosts[@]} hosts"\nmapfile -t lines < app.log\necho "${#lines[@]} lines"'),
  ("`@(1, 2, 3)` or `'a', 'b'`. `.Count`, `$a[0]`, `$a[-1]` (last). Add with `$a += $x`. `@( ... )` around a pipeline forces an array.",
   "$lines = @(Get-Content app.log)\n\"$($lines.Count) lines\"\n\"last: $($lines[-1])\"\n$errors = @($lines | Where-Object { $_ -cmatch ' ERROR ' })\n$errors.Count"))

L("dicts", "Dictionaries and hashtables", "Look things up and keep a value per key: counts per IP, totals per user, last time per host.", "auth",
  ("A dict maps keys to values: `{\"ssh\": 22}`. `d[key] = value` sets; `d.get(key, default)` reads safely; `key in d` tests. "
   "`collections.defaultdict(int)` and `Counter` start new keys at 0.",
   'from collections import Counter\nports = {"ssh": 22, "rdp": 3389}\nprint(ports.get("ssh"), ports.get("ftp", "unknown"))\n'
   'c = Counter()\nwith open("auth.log") as f:\n    for line in f:\n        c[line.split()[5]] += 1\nprint(c.most_common(3))'),
  ("Bash 4+: `declare -A d` then `d[key]=value`, `${d[key]}`, keys `${!d[@]}`. In practice `awk` arrays are used more: `count[$1]++`.",
   "declare -A ports\nports[ssh]=22\nports[rdp]=3389\necho \"ssh is ${ports[ssh]}\"\nawk '{c[$6]++} END {for (k in c) print k, c[k]}' auth.log | head -n 5"),
  ("A hashtable: `@{ ssh = 22; rdp = 3389 }`. `$h['ssh']` or `$h.ssh`. `$h.ContainsKey(k)`, `$h.Keys`. Missing keys give `$null`.",
   "$ports = @{ ssh = 22; rdp = 3389 }\n$ports['ssh']\n$c = @{}\nGet-Content auth.log | ForEach-Object { $k = ($_ -split '\\s+')[5]; $c[$k] = 1 + $c[$k] }\n$c.Keys.Count"))

L("counting", "Counting and totals", "Numbers make tickets: how many failures, how many bytes, how many hosts.", "auth",
  ("A counter variable (`n += 1`) or `sum()`: `sum(1 for line in f if 'x' in line)`. For per-key counts use `Counter`.",
   'n = 0\nwith open("auth.log") as f:\n    for line in f:\n        if "Failed password" in line:\n            n += 1\nprint("failures:", n)'),
  ("`grep -c` counts matching lines. `wc -l` counts lines. `sort | uniq -c` counts each distinct value. `awk '{t += $3} END {print t}'` sums.",
   'grep -c "Failed password" auth.log\ngrep "Failed password" auth.log | wc -l'),
  ("`@( ... ).Count` counts items. `Measure-Object` counts, sums, averages: `... | Measure-Object -Sum`. `Group-Object` counts per value.",
   "@(Select-String -Path auth.log -Pattern 'Failed password' -SimpleMatch).Count\n(1, 5, 10 | Measure-Object -Sum).Sum"))

L("sorting", "Sorting and top-N", "'Top 5 talkers', 'most-targeted accounts', 'by time' - sorting turns counts into answers.", "auth",
  ("`sorted(items)` sorts A-Z / smallest first. `reverse=True` flips it. `key=` picks what to sort by: `key=lambda x: (-x[1], x[0])` "
   "means count descending, then name A-Z. `Counter.most_common(n)` gives the top n.",
   'from collections import Counter\nc = Counter()\nwith open("auth.log") as f:\n    for line in f:\n        if "Failed password" in line:\n'
   '            c[line.split()[-4]] += 1\nfor ip, n in sorted(c.items(), key=lambda x: (-x[1], x[0]))[:3]:\n    print(ip, n)'),
  ("`sort` A-Z, `sort -n` numbers, `sort -rn` biggest first, `sort -k2,2` by field 2, `-t,` for commas. `head -n 3` keeps the top.",
   "grep \"Failed password\" auth.log | awk '{print $(NF-3)}' | sort | uniq -c | sort -rn | head -n 3"),
  ("`Sort-Object Property`, `-Descending`, several keys: `Sort-Object @{Expression='Count'; Descending=$true}, Name`. "
   "`Select-Object -First 3` keeps the top.",
   "Select-String -Path auth.log -Pattern 'Failed password.* from (\\S+) port' |\n  ForEach-Object { $_.Matches[0].Groups[1].Value } |\n"
   "  Group-Object | Sort-Object Count -Descending | Select-Object -First 3 | ForEach-Object { \"$($_.Name) $($_.Count)\" }"))

L("regex", "Regular expressions", "Regex pulls exact pieces - IPs, users, emails - out of messy text.", "auth",
  ("`import re`. `re.search(pattern, text)` finds the first match (or None); `m.group(1)` is the first `( )`. `re.findall` returns all "
   "matches. Always write patterns as raw strings: `r\"...\"`.\n\nBasics: `\\d` digit, `\\S` non-space, `+` one or more, `*` zero or more, "
   "`?` optional, `.` any character (escape a real dot: `\\.`), `( )` capture, `(?: )` group without capturing, `|` or, `^ $` start/end.",
   'import re\nline = "Failed password for invalid user oracle from 203.0.113.9 port 4022 ssh2"\n'
   'm = re.search(r"for (?:invalid user )?(\\S+) from (\\d+\\.\\d+\\.\\d+\\.\\d+)", line)\nprint(m.group(1), m.group(2))'),
  ("`grep -E 'pattern'` (extended regex), `grep -o` prints only the match, `sed -E 's/(group)/\\1/'` rewrites with groups. "
   "`awk '$3 ~ /regex/'` tests a field.",
   "grep -oE 'from [0-9.]+' auth.log | head -n 3\ngrep \"Failed password\" auth.log | sed -E 's/.*for (invalid user )?([^ ]+) from.*/\\2/' | head -n 3"),
  ("`-match` sets `$Matches` (`$Matches[1]` = first group). `Select-String -Pattern` returns match objects: `.Matches[0].Groups[1].Value`. "
   "`-AllMatches` finds every match on a line.",
   "$line = 'Failed password for invalid user oracle from 203.0.113.9 port 4022 ssh2'\n"
   "if ($line -match 'for (?:invalid user )?(\\S+) from (\\S+)') { \"$($Matches[1]) $($Matches[2])\" }"))

L("csvjson", "CSV and JSON", "Most security tools export CSV or JSON. Read them as data, not as text.", "csv",
  ("`csv.DictReader(f)` gives each row as a dict keyed by the header. Values are **strings** - convert with `int()`. "
   "`json.load(f)` reads a JSON file; `json.loads(text)` reads one string (e.g. one line of JSON-lines).",
   'import csv\nwith open("transfers.csv", newline="") as f:\n    for row in list(csv.DictReader(f))[:3]:\n        print(row["user"], int(row["bytes"]) // 1000000, "MB")'),
  ("`awk -F,` splits on commas (`NR>1` skips the header). Bash has no JSON parser; on real systems install `jq`. For simple "
   "one-object-per-line files, `grep` + `sed` work.",
   "awk -F, 'NR>1 && NR<=4 {print $1, int($3/1000000), \"MB\"}' transfers.csv"),
  ("`Import-Csv` makes objects with a property per column (still text - cast with `[long]`). `ConvertFrom-Json` turns JSON into "
   "objects; read the file with `-Raw` first.",
   "Import-Csv transfers.csv | Select-Object -First 3 | ForEach-Object { \"$($_.user) $([math]::Floor([long]$_.bytes / 1000000)) MB\" }"))

L("encoding", "Base64 and hashing", "Attackers encode to hide; analysts hash to identify. You'll do both weekly.", "b64",
  ("`base64.b64decode(text)` -> bytes; `.decode()` -> string (`'utf-16-le'` for PowerShell's -EncodedCommand). "
   "`hashlib.sha256(data).hexdigest()` hashes **bytes** - open files with `'rb'`.",
   'import base64, hashlib\nwith open("encoded.txt") as f:\n    first = f.readline().strip()\nprint(base64.b64decode(first).decode())\n'
   'print(hashlib.sha256(b"hello").hexdigest())'),
  ("`base64 -d` decodes, `base64` encodes. `sha256sum file` and `md5sum file` hash. `echo -n` avoids hashing a trailing newline.",
   'head -n 1 encoded.txt | base64 -d; echo\necho -n hello | sha256sum'),
  ("`[Convert]::FromBase64String($s)` -> bytes; `[Text.Encoding]::UTF8.GetString(...)` (or `::Unicode` for UTF-16LE) -> text. "
   "`Get-FileHash file -Algorithm SHA256` hashes files (uppercase hex - `.ToLower()` it).",
   "$first = Get-Content encoded.txt -TotalCount 1\n[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($first))"))

L("functions", "Functions and arguments", "Reusable pieces and tools that take input - that's how a script becomes something the team uses.", "auth",
  ("`def name(param):` defines a function; `return` sends a value back. `sys.argv` lists command-line arguments - `sys.argv[1]` "
   "is the first after the script name. (Try it: Run passes no arguments, so this example uses a default.)",
   'import sys\n\ndef count_for(user):\n    n = 0\n    with open("auth.log") as f:\n        for line in f:\n            if f" for {user} from" in line:\n                n += 1\n    return n\n\n'
   'user = sys.argv[1] if len(sys.argv) > 1 else "root"\nprint(user, count_for(user))'),
  ("`name() { ... }` defines a function; inside it `$1` is its first argument. In the script itself `$1` is the first command-line "
   "argument. `${1:-root}` means 'use root if no argument was given'.",
   'count_for() {\n  grep -c "for $1 from" auth.log\n}\nuser="${1:-root}"\necho "$user $(count_for "$user")"'),
  ("`function Name($param) { }`; the last output is the return value. Script arguments are in `$args` (or declare `param($User)` "
   "at the top).",
   "function Count-For($user) { @(Select-String -Path auth.log -Pattern \"for $user from\").Count }\n"
   "$user = if ($args.Count) { $args[0] } else { 'root' }\n\"$user $(Count-For $user)\""))

L("debug", "Reading errors and debugging", "Every script breaks. Reading the error message is the fastest fix.", "app",
  ("Python errors end with the important line: `NameError` (typo in a name), `IndexError` (list too short), `KeyError` (missing dict key), "
   "`ValueError` (e.g. `int('abc')`), `IndentationError`. The traceback shows the **line number**. Debug by printing values "
   "(`print(repr(x))` shows hidden spaces and newlines).",
   'line = "web01 ERROR timeout\\n"\nprint(repr(line))\nparts = line.split()\nprint(len(parts), parts)\n# print(parts[5])  # <- IndexError: list index out of range'),
  ("`bash -x script.sh` prints each command before it runs. Check `$?` (0 = success). `set -e` stops at the first failure. "
   "Quote your variables (`\"$f\"`) - unquoted ones break on spaces.",
   'f="app.log"\nwc -l "$f"\necho "exit code: $?"\ngrep -c "NOTHING-MATCHES" "$f"\necho "exit code: $? (grep returns 1 when nothing matched)"'),
  ("Red text names the problem and the line. `Write-Host` (or just output a value) to inspect. `$x.GetType().Name` shows the type - "
   "the classic bug is comparing TEXT with numbers. `$Error[0]` holds the last error.",
   "$n = '9'\n$n.GetType().Name\n'9' -gt '10'   # True! text comparison\n[int]'9' -gt 10   # False - number comparison"))

CHEATS = [
    ("Print a line", 'print("text")', 'echo "text"', "'text'   or   Write-Output 'text'"),
    ("Read a file line by line", 'with open("f") as f:\n    for line in f: ...', 'while read -r line; do ...; done < f', "Get-Content f | ForEach-Object { $_ }"),
    ("First / last N lines", "lines[:N]  /  lines[-N:]", "head -n N f  /  tail -n N f", "Get-Content f -TotalCount N  /  -Tail N"),
    ("Lines containing text", 'if "x" in line:', 'grep "x" f', "Select-String -Path f -Pattern 'x' -SimpleMatch"),
    ("Ignore case", 'if "x" in line.lower():', 'grep -i "x" f', "-match (case-insensitive)   -cmatch (sensitive)"),
    ("Count matching lines", "n += 1 in a loop", 'grep -c "x" f', "@(...).Count"),
    ("Nth field (space-separated)", "line.split()[N-1]", "awk '{print $N}' f", "($_ -split ' ')[N-1]"),
    ("Split on commas", 'line.split(",")', "awk -F, '{print $2}' f", "$_ -split ','   or   Import-Csv"),
    ("Count per value", "Counter()[key] += 1", "sort | uniq -c", "Group-Object"),
    ("Sort numbers, biggest first", "sorted(x, reverse=True)", "sort -rn", "Sort-Object -Descending"),
    ("Top N", "counter.most_common(N)", "sort -rn | head -n N", "Select-Object -First N"),
    ("Unique, keep order", "dict.fromkeys(items)", "awk '!seen[$0]++'", "Select-Object -Unique"),
    ("Unique, sorted", "sorted(set(items))", "sort -u", "Sort-Object -Unique"),
    ("Regex capture", "re.search(r\"from (\\S+)\", s).group(1)", "sed -E 's/.*from ([^ ]+).*/\\1/'", "if ($s -match 'from (\\S+)') { $Matches[1] }"),
    ("All regex matches", "re.findall(pattern, text)", "grep -oE 'pattern' f", "Select-String -AllMatches ... | % { $_.Matches.Value }"),
    ("Replace text", 's.replace("a", "b")', "sed 's/a/b/g'", "$s.Replace('a', 'b')   or   -replace (regex)"),
    ("Text to number", 'int("42")', "$((x + 0))   (Bash treats digits as numbers in $(( )))", "[int]'42'   [long]'42'"),
    ("Dictionary / hashtable", 'd = {}; d["k"] = 1', "declare -A d; d[k]=1   (or awk arrays)", "$d = @{}; $d['k'] = 1"),
    ("CSV", "csv.DictReader(f)", "awk -F, 'NR>1 {...}'", "Import-Csv f"),
    ("JSON", "json.load(f)   json.loads(line)", "jq (not built in)   grep/sed for simple files", "Get-Content f -Raw | ConvertFrom-Json"),
    ("Base64 decode", "base64.b64decode(s).decode()", "echo \"$s\" | base64 -d", "[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($s))"),
    ("SHA-256 of a file", 'hashlib.sha256(open(f,"rb").read()).hexdigest()', "sha256sum f", "(Get-FileHash f).Hash.ToLower()"),
    ("Files in a folder", 'glob.glob("logs/*.log")   os.walk(".")', "for f in logs/*.log; do ...; done   find . -type f", "Get-ChildItem logs -Filter *.log -Recurse"),
    ("Command-line argument", "sys.argv[1]", "$1", "$args[0]   or   param($Name)"),
    ("Not equal / greater-or-equal", "!=   >=", "!=  (text)   -ne -ge  (numbers in [[ ]])", "-ne   -ge"),
]


def course():
    return [{"id": l["id"], "title": l["title"]} for l in LESSONS]


def lesson(lid):
    for l in LESSONS:
        if l["id"] == lid:
            _, _, _, desc = SAMPLES[l["sample"]]
            return dict(l, sample_desc=desc, files=T.file_view(sample_files(l["sample"])))
    raise KeyError(lid)


def samples():
    return [{"id": k, "desc": v[3]} for k, v in SAMPLES.items()]
