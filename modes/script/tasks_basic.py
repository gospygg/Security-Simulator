"""Script Lab tasks - levels 1-3: reading, filtering, counting, columns, tallies."""
from collections import Counter

from . import data as D
from .tasks_core import S, task


# ================================================================== helpers
def _auth_distinct(rng, **kw):
    """auth.log where every attacker IP has a different number of failures (no ties in 'top' or sorted answers)."""
    while True:
        lines, fails = D.auth_log(rng, **kw)
        c = Counter(f["ip"] for f in fails)
        if len(set(c.values())) == len(c):
            return lines, fails, c


def _app(rng):
    return D.app_log(rng)


# ================================================================== LEVEL 1
task("head_n", 1, "Peek at a log", "Basics", ["open a file", "loop over lines", "stop early"],
     """app.log is an application log. Before you analyse any log you look at a few lines to learn its format.

Print the first «N» lines of app.log, exactly as they are.""",
     lambda rng, p: (lambda L: ({"app.log": D.text(L)}, D.text(L[:int(p["N"])])))(_app(rng)),
     {"python": [
         S("Open the file with a 'with' block (it closes the file for you) and print every line. Each line already ends "
           "with a newline, so use end=\"\" to stop print adding a second one.",
           'with open("app.log") as f:\n    for line in f:\n        print(line, end="")'),
         S("enumerate() gives you a counter (0, 1, 2...) next to each line. Stop the loop with 'break' when the counter "
           "reaches «N» - counting from 0, that's after «N» lines.",
           'with open("app.log") as f:\n    for i, line in enumerate(f):\n        if i == «N»:\n            break\n        print(line, end="")'),
     ], "bash": [
         S("cat prints a whole file. Try it to see the log's format.", "cat app.log"),
         S("head prints only the first lines of a file; -n sets how many.", "head -n «N» app.log"),
     ], "powershell": [
         S("Get-Content reads a file and outputs it line by line.", "Get-Content app.log"),
         S("-TotalCount stops after that many lines (like head in Bash).", "Get-Content app.log -TotalCount «N»"),
     ]},
     params=lambda rng: {"N": rng.choice([3, 5, 8])},
     why="The first thing you do with any new log: look at its format before writing anything.",
     bugs={"python": ('with open("app.log") as f:\n    for i, line in enumerate(f):\n        if i > «N»:\n            break\n        print(line, end="")\n',
                      "Off by one: counting starts at 0, so 'i > «N»' lets one line too many through. Stop when i == «N»."),
           "bash": ("head -n «N» app.log | tail -n +2\n", "tail -n +2 throws away the first line. Remove the second command."),
           "powershell": ("Get-Content app.log -Tail «N»\n", "-Tail gives the LAST lines. You need the first ones: -TotalCount.")})

task("tail_n", 1, "The latest events", "Basics", ["read all lines", "list slicing"],
     """New events are added at the bottom of a log. Print the LAST «N» lines of app.log, in their original order.""",
     lambda rng, p: (lambda L: ({"app.log": D.text(L)}, D.text(L[-int(p["N"]):])))(_app(rng)),
     {"python": [
         S("readlines() reads the whole file into a list - one item per line. Print how many lines there are.",
           'with open("app.log") as f:\n    lines = f.readlines()\nprint(len(lines))'),
         S("A negative slice counts from the end: lines[-«N»:] is the last «N» items. Loop over it and print each line.",
           'with open("app.log") as f:\n    lines = f.readlines()\nfor line in lines[-«N»:]:\n    print(line, end="")'),
     ], "bash": [
         S("tail is head's twin: it prints the last lines of a file.", "tail -n «N» app.log"),
     ], "powershell": [
         S("Get-Content -Tail reads only the last lines of a file.", "Get-Content app.log -Tail «N»"),
     ]},
     params=lambda rng: {"N": rng.choice([2, 4, 6])},
     why="When an incident is happening now, the newest lines matter most.",
     bugs={"python": ('with open("app.log") as f:\n    lines = f.readlines()\nfor line in lines[«N»:]:\n    print(line, end="")\n',
                      "lines[«N»:] skips the first «N» lines. A NEGATIVE start, lines[-«N»:], takes the last «N».")})

def _app_trap(rng):
    """app.log plus two INFO lines whose MESSAGE mentions 'error' / 'warn' in lower case - a case-insensitive filter wrongly keeps them."""
    L = _app(rng)
    for msg in ("INFO {h} Upload retried after a network error on attempt 2", "INFO {h} Disk warn threshold set to 80 percent"):
        k = rng.randrange(1, len(L))
        d = L[k].split()
        L.insert(k, f"{d[0]} {d[1]} " + msg.format(h=d[3]))
    return L


task("filter_level", 1, "Find the «LEVEL» lines", "Filtering & counting", ["if", "the 'in' test", "case-sensitive matching"],
     """Each line of app.log looks like:  DATE TIME LEVEL HOST MESSAGE...

Print only the lines whose LEVEL is «LEVEL», in their original order.""",
     lambda rng, p: (lambda L: ({"app.log": D.text(L)}, D.text([l for l in L if l.split()[2] == p["LEVEL"]])))(_app_trap(rng)),
     {"python": [
         S("Print every line first so you can see the format.", 'with open("app.log") as f:\n    for line in f:\n        print(line, end="")'),
         S("Only print a line if it contains \" «LEVEL» \" (with spaces, so you match the whole word). 'in' checks if one "
           "string is inside another, and it is case-sensitive.",
           'with open("app.log") as f:\n    for line in f:\n        if " «LEVEL» " in line:\n            print(line, end="")'),
     ], "bash": [
         S("grep prints the lines that contain a piece of text. It is case-sensitive by default.", 'grep " «LEVEL» " app.log'),
     ], "powershell": [
         S("Get-Content sends each line down the pipeline. Where-Object keeps the ones that pass a test; $_ is the current line.",
           "Get-Content app.log | Where-Object { $_ -cmatch ' «LEVEL» ' }"),
     ]},
     params=lambda rng: {"LEVEL": rng.choice(["ERROR", "WARN"])},
     why="Filtering is most of log work: cut thousands of lines down to the few that matter.",
     bugs={"python": ('with open("app.log") as f:\n    for line in f:\n        if " «LEVEL» " in line:\n            print(line)\n',
                      "print() adds its own newline, and each line already has one - so you get blank lines. Use print(line, end=\"\")."),
           "powershell": ("Get-Content app.log | Where-Object { $_ -match ' «LEVEL» ' }\n",
                          "-match ignores case, so the INFO line whose message says 'network error' (or 'warn threshold') sneaks in. Use -cmatch (case-sensitive).")})

task("count_level", 1, "How many «LEVEL»s?", "Filtering & counting", ["counter variable", "grep -c", ".Count"],
     """Print how many lines of app.log have the level «LEVEL». Just the number.""",
     lambda rng, p: (lambda L: ({"app.log": D.text(L)}, f"{sum(1 for l in L if l.split()[2] == p['LEVEL'])}\n"))(_app(rng)),
     {"python": [
         S("Start from a filter that prints the matching lines.",
           'with open("app.log") as f:\n    for line in f:\n        if " «LEVEL» " in line:\n            print(line, end="")'),
         S("Instead of printing, count: set count = 0 before the loop and add 1 for each match.",
           'count = 0\nwith open("app.log") as f:\n    for line in f:\n        if " «LEVEL» " in line:\n            count += 1'),
         S("Print the counter once, after the loop (no indent).",
           'count = 0\nwith open("app.log") as f:\n    for line in f:\n        if " «LEVEL» " in line:\n            count += 1\nprint(count)'),
     ], "bash": [
         S("Filter the lines first.", 'grep " «LEVEL» " app.log'),
         S("grep -c counts matching lines instead of printing them.", 'grep -c " «LEVEL» " app.log'),
     ], "powershell": [
         S("Filter the lines first.", "Get-Content app.log | Where-Object { $_ -cmatch ' «LEVEL» ' }"),
         S("Wrap the pipeline in @( ) to make it an array, then read .Count. The @ matters: with exactly one match you'd "
           "otherwise get a single string, and a string's length is not what you want.",
           "@(Get-Content app.log | Where-Object { $_ -cmatch ' «LEVEL» ' }).Count"),
     ]},
     params=lambda rng: {"LEVEL": rng.choice(["ERROR", "WARN", "INFO"])},
     why="Tickets need numbers: '37 errors in ten minutes' gets attention, 'lots of errors' doesn't.",
     bugs={"python": ('count = 0\nwith open("app.log") as f:\n    for line in f:\n        if " «LEVEL» " in line:\n            count += 1\n        print(count)\n',
                      "print(count) is indented inside the loop, so it prints after EVERY line. Move it out (no indent)."),
           "bash": ('grep " «LEVEL» " app.log | wc -c\n', "wc -c counts characters (bytes). Count lines with wc -l - or just grep -c.")})

COLS = {"time": (2, 1), "level": (3, 2), "host": (4, 3)}
task("column", 1, "Pull out the «NAME» column", "Fields & tallies", ["split", "fields", "awk"],
     """Each line of app.log is:  DATE TIME LEVEL HOST MESSAGE...   (separated by single spaces)

Print the «NAME» (field number «COL») of every line, in order - one per line.""",
     lambda rng, p: (lambda L: ({"app.log": D.text(L)}, D.text([l.split()[int(p["IDX"])] for l in L])))(_app(rng)),
     {"python": [
         S("line.split() cuts a line into a list of words wherever there are spaces. Print the list for each line to see it.",
           'with open("app.log") as f:\n    for line in f:\n        print(line.split())'),
         S("Lists count from 0, so field number «COL» is index «IDX». Print just that item.",
           'with open("app.log") as f:\n    for line in f:\n        print(line.split()[«IDX»])'),
     ], "bash": [
         S("awk splits every line into fields $1, $2, $3... on spaces. Print field «COL».", "awk '{print $«COL»}' app.log"),
     ], "powershell": [
         S("-split ' ' cuts a string into an array on spaces. Arrays count from 0, so field «COL» is [«IDX»].",
           "Get-Content app.log | ForEach-Object { ($_ -split ' ')[«IDX»] }"),
     ]},
     params=lambda rng: (lambda k: {"NAME": k, "COL": COLS[k][0], "IDX": COLS[k][1]})(rng.choice(list(COLS))),
     why="Logs are columns. Pulling out one field (a host, an IP, a user) is how you pivot during an investigation.",
     bugs={"python": ('with open("app.log") as f:\n    for line in f:\n        print(line.split()[«COL»])\n',
                      "Lists start at 0: field «COL» is index «IDX», not «COL»."),
           "powershell": ("Get-Content app.log | ForEach-Object { ($_ -split ' ')[«COL»] }\n", "Arrays start at 0: field «COL» is [«IDX»].")})

WORDS = {"denied": "denied", "failed": "failed", "timeout": "timeout", "connection": "connection"}
task("keyword_ci", 1, "Any case: «WORD»", "Filtering & counting", ["case-insensitive search", "lower()", "grep -i"],
     """Messages in app.log aren't consistent about capital letters ("Access denied", "login denied"...).

Count the lines that contain the word «WORD» in ANY mix of upper and lower case. Print just the number.""",
     lambda rng, p: (lambda L: ({"app.log": D.text(L)}, f"{sum(1 for l in L if p['WORD'] in l.lower())}\n"))(_app(rng)),
     {"python": [
         S("line.lower() returns the line in lowercase. Compare THAT with the lowercase word, and case no longer matters. "
           "Print the matching lines first.",
           'with open("app.log") as f:\n    for line in f:\n        if "«WORD»" in line.lower():\n            print(line, end="")'),
         S("Now count instead of print.",
           'count = 0\nwith open("app.log") as f:\n    for line in f:\n        if "«WORD»" in line.lower():\n            count += 1\nprint(count)'),
     ], "bash": [
         S("grep -i ignores case.", 'grep -i "«WORD»" app.log'),
         S("Add -c to count.", 'grep -ci "«WORD»" app.log'),
     ], "powershell": [
         S("Select-String is PowerShell's grep, and it ignores case by default. -SimpleMatch means plain text, not a pattern.",
           "Select-String -Path app.log -Pattern '«WORD»' -SimpleMatch"),
         S("Count the matches with @( ).Count.", "@(Select-String -Path app.log -Pattern '«WORD»' -SimpleMatch).Count"),
     ]},
     params=lambda rng: {"WORD": rng.choice(list(WORDS))},
     why="Attackers and apps don't care about your capital letters. Case-insensitive search stops you missing hits.")

# ================================================================== LEVEL 2
task("count_failed_ssh", 2, "Count failed SSH logins", "Filtering & counting", ["auth.log", "grep -c", "exact phrases"],
     """auth.log is a Linux SSH server log. Count how many lines contain a failed password attempt (the text
"Failed password") and print only that number.

Careful: lines that say "Invalid user" without "Failed password" do NOT count.""",
     lambda rng, p: (lambda r: ({"auth.log": D.text(r[0])}, f"{len(r[1])}\n"))(D.auth_log(rng)),
     {"python": [
         S("Print the lines that contain \"Failed password\".",
           'with open("auth.log") as f:\n    for line in f:\n        if "Failed password" in line:\n            print(line, end="")'),
         S("Count them instead, and print the total after the loop.",
           'count = 0\nwith open("auth.log") as f:\n    for line in f:\n        if "Failed password" in line:\n            count += 1\nprint(count)'),
     ], "bash": [
         S("Filter first.", 'grep "Failed password" auth.log'),
         S("-c counts.", 'grep -c "Failed password" auth.log'),
     ], "powershell": [
         S("Select-String finds the lines. -SimpleMatch = plain text.", "Select-String -Path auth.log -Pattern 'Failed password' -SimpleMatch"),
         S("Count them.", "@(Select-String -Path auth.log -Pattern 'Failed password' -SimpleMatch).Count"),
     ]},
     why="'How many failed logins?' is the first question on every brute-force alert.",
     bugs={"bash": ('grep -c "Invalid user" auth.log\n', "This counts 'Invalid user' lines. The task is lines with 'Failed password'."),
           "python": ('count = 0\nwith open("auth.log") as f:\n    for line in f:\n        if "failed password" in line:\n            count += 1\nprint(count)\n',
                      "'in' is case-sensitive: the log says 'Failed password' with a capital F.")})

IP_RX = r"from (\d+\.\d+\.\d+\.\d+)"
task("unique_ips", 2, "Who was knocking?", "Fields & tallies", ["regex group", "remove duplicates", "keep first-seen order"],
     """List every source IP that appears in a "Failed password" line of auth.log - each IP once, in the order it
FIRST appears in the log.""",
     lambda rng, p: (lambda r: ({"auth.log": D.text(r[0])}, D.text(list(dict.fromkeys(f["ip"] for f in r[1])))))(D.auth_log(rng)),
     {"python": [
         S("Filter the failed lines, then use a regular expression to grab the IP after 'from'. \\d+ means 'one or more digits'; "
           "the ( ) make a group, and m.group(1) is what the group matched.",
           'import re\n\nwith open("auth.log") as f:\n    for line in f:\n        if "Failed password" in line:\n'
           '            m = re.search(r"from (\\d+\\.\\d+\\.\\d+\\.\\d+)", line)\n            print(m.group(1))'),
         S("Now remove duplicates but keep order: remember the IPs you've already printed in a set and skip them.",
           'import re\n\nseen = set()\nwith open("auth.log") as f:\n    for line in f:\n        if "Failed password" in line:\n'
           '            ip = re.search(r"from (\\d+\\.\\d+\\.\\d+\\.\\d+)", line).group(1)\n            if ip not in seen:\n'
           '                seen.add(ip)\n                print(ip)'),
     ], "bash": [
         S("Filter the failed lines.", 'grep "Failed password" auth.log'),
         S("The IP is always 4th from the end (from IP port N ssh2). In awk, NF is the number of fields, so $(NF-3) is the IP.",
           "grep \"Failed password\" auth.log | awk '{print $(NF-3)}'"),
         S("awk '!seen[$0]++' prints a line only the first time it sees it - de-duplicating while keeping order. "
           "(sort -u would also remove duplicates, but it re-orders.)",
           "grep \"Failed password\" auth.log | awk '{print $(NF-3)}' | awk '!seen[$0]++'"),
     ], "powershell": [
         S("Select-String with a regex pattern. Each match object has .Matches; Groups[1] is the part in brackets.",
           "Select-String -Path auth.log -Pattern 'Failed password.* from (\\S+) port' |\n    ForEach-Object { $_.Matches[0].Groups[1].Value }"),
         S("Select-Object -Unique drops repeats and keeps the first-seen order.",
           "Select-String -Path auth.log -Pattern 'Failed password.* from (\\S+) port' |\n    ForEach-Object { $_.Matches[0].Groups[1].Value } |\n    Select-Object -Unique"),
     ]},
     why="Your block list, your threat-intel lookups and your report all start with 'which IPs?'",
     bugs={"bash": ("grep \"Failed password\" auth.log | awk '{print $(NF-3)}' | uniq\n",
                    "uniq only removes duplicates that are NEXT to each other. Use awk '!seen[$0]++' to remove all repeats and keep order.")})

task("tally_level", 2, "Tally by level", "Fields & tallies", ["dictionary / hashtable", "Counter", "sort | uniq -c"],
     """Count the lines of app.log per LEVEL (the 3rd field). Print one line per level:  LEVEL count
sorted by LEVEL A-Z. Example:  DEBUG 4""",
     lambda rng, p: (lambda L: ({"app.log": D.text(L)}, D.text([f"{k} {v}" for k, v in sorted(Counter(l.split()[2] for l in L).items())])))(_app(rng)),
     {"python": [
         S("Print the level of each line (field index 2).", 'with open("app.log") as f:\n    for line in f:\n        print(line.split()[2])'),
         S("collections.Counter counts things for you: counts[key] += 1 starts every new key at 0. Print the Counter to check it.",
           'from collections import Counter\n\ncounts = Counter()\nwith open("app.log") as f:\n    for line in f:\n        counts[line.split()[2]] += 1\nprint(counts)'),
         S("Loop over sorted(counts) - the keys A-Z - and print 'LEVEL count'.",
           'from collections import Counter\n\ncounts = Counter()\nwith open("app.log") as f:\n    for line in f:\n        counts[line.split()[2]] += 1\n'
           'for level in sorted(counts):\n    print(level, counts[level])'),
     ], "bash": [
         S("Print the 3rd field.", "awk '{print $3}' app.log"),
         S("The classic counting pipeline: sort puts equal values together, uniq -c counts each run. (uniq only merges "
           "neighbours - that's why you sort first.)", "awk '{print $3}' app.log | sort | uniq -c"),
         S("uniq -c prints 'count value'. Use awk to swap them into 'value count'.", "awk '{print $3}' app.log | sort | uniq -c | awk '{print $2, $1}'"),
     ], "powershell": [
         S("Pull out the 3rd field.", "Get-Content app.log | ForEach-Object { ($_ -split ' ')[2] }"),
         S("Group-Object groups equal values; each group has .Name and .Count.",
           "Get-Content app.log | ForEach-Object { ($_ -split ' ')[2] } | Group-Object"),
         S("Sort by Name and print \"Name Count\". Inside double quotes, $( ) runs an expression.",
           "Get-Content app.log | ForEach-Object { ($_ -split ' ')[2] } |\n    Group-Object | Sort-Object Name |\n    ForEach-Object { \"$($_.Name) $($_.Count)\" }"),
     ]},
     why="Counting by category shows you what normal looks like - and what isn't.",
     bugs={"bash": ("awk '{print $3}' app.log | uniq -c | awk '{print $2, $1}'\n", "Without sort, uniq only merges neighbours. Put sort before uniq -c.")})

PORTS = {21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "dns", 80: "http", 443: "https", 445: "smb", 3389: "rdp"}
task("port_names", 2, "Name that port", "Basics", ["dictionary / hashtable lookups", "default values"],
     """ports.txt has one port number per line (from a firewall export). For each line print:  PORT SERVICE

Use this table: 21 ftp, 22 ssh, 23 telnet, 25 smtp, 53 dns, 80 http, 443 https, 445 smb, 3389 rdp
Any other port: SERVICE is unknown""",
     lambda rng, p: (lambda P: ({"ports.txt": D.text(map(str, P))}, D.text(f"{x} {PORTS.get(x, 'unknown')}" for x in P)))(
         [rng.choice(list(PORTS) + [8080, 4444, 1337, 5900]) for _ in range(rng.randint(8, 15))]),
     {"python": [
         S("A dictionary maps keys to values. Build one from the table (keys are numbers).",
           'names = {21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "dns", 80: "http", 443: "https", 445: "smb", 3389: "rdp"}\nprint(names[22])'),
         S("Read each line, turn it into a number with int(), and look it up with .get(key, default) - the default is used "
           "when the key isn't there.",
           'names = {21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "dns", 80: "http", 443: "https", 445: "smb", 3389: "rdp"}\n'
           'with open("ports.txt") as f:\n    for line in f:\n        port = int(line)\n        print(port, names.get(port, "unknown"))'),
     ], "bash": [
         S("Read the file line by line with a while loop.", 'while read -r port; do\n  echo "$port"\ndone < ports.txt'),
         S("case picks a branch by value; *) catches everything else.",
           'while read -r port; do\n  case "$port" in\n    21) s=ftp ;; 22) s=ssh ;; 23) s=telnet ;; 25) s=smtp ;; 53) s=dns ;;\n'
           '    80) s=http ;; 443) s=https ;; 445) s=smb ;; 3389) s=rdp ;;\n    *) s=unknown ;;\n  esac\n  echo "$port $s"\ndone < ports.txt'),
     ], "powershell": [
         S("A hashtable @{ } maps keys to values. Read ports as [int] so the keys match.",
           "$names = @{21='ftp'; 22='ssh'; 23='telnet'; 25='smtp'; 53='dns'; 80='http'; 443='https'; 445='smb'; 3389='rdp'}\n$names[22]"),
         S("For each line: look it up; if there's no entry, use 'unknown'.",
           "$names = @{21='ftp'; 22='ssh'; 23='telnet'; 25='smtp'; 53='dns'; 80='http'; 443='https'; 445='smb'; 3389='rdp'}\n"
           "Get-Content ports.txt | ForEach-Object {\n    $p = [int]$_\n    $s = $names[$p]\n    if (-not $s) { $s = 'unknown' }\n    \"$p $s\"\n}"),
     ]},
     why="Firewall exports often list bare port numbers. Knowing 445 is SMB and 3389 is RDP tells you what was exposed.",
     bugs={"python": ('names = {21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "dns", 80: "http", 443: "https", 445: "smb", 3389: "rdp"}\n'
                      'with open("ports.txt") as f:\n    for line in f:\n        port = line.strip()\n        print(port, names.get(port, "unknown"))\n',
                      "port is text ('22') but the dictionary keys are numbers (22) - so nothing matches. Convert with int(line).")})

# ================================================================== LEVEL 3
task("top_offender", 3, "Top offender", "Fields & tallies", ["count per value", "find the maximum"],
     """Which IP has the most "Failed password" lines in auth.log? Print:  IP COUNT
(There is always exactly one top IP.)""",
     lambda rng, p: (lambda r: ({"auth.log": D.text(r[0])}, "%s %d\n" % r[2].most_common(1)[0]))(_auth_distinct(rng)),
     {"python": [
         S("Pull the IP out of every failed line.",
           'import re\n\nwith open("auth.log") as f:\n    for line in f:\n        if "Failed password" in line:\n'
           '            print(re.search(r"from (\\S+) port", line).group(1))'),
         S("Count each IP in a Counter. Print it to check.",
           'import re\nfrom collections import Counter\n\ncounts = Counter()\nwith open("auth.log") as f:\n    for line in f:\n        if "Failed password" in line:\n'
           '            counts[re.search(r"from (\\S+) port", line).group(1)] += 1\nprint(counts)'),
         S("most_common(1) returns a list holding the single biggest (ip, count) pair.",
           'import re\nfrom collections import Counter\n\ncounts = Counter()\nwith open("auth.log") as f:\n    for line in f:\n        if "Failed password" in line:\n'
           '            counts[re.search(r"from (\\S+) port", line).group(1)] += 1\nip, n = counts.most_common(1)[0]\nprint(ip, n)'),
     ], "bash": [
         S("Pull the IP out of every failed line.", "grep \"Failed password\" auth.log | awk '{print $(NF-3)}'"),
         S("Count them: sort | uniq -c.", "grep \"Failed password\" auth.log | awk '{print $(NF-3)}' | sort | uniq -c"),
         S("sort -rn sorts numerically, biggest first; head -1 keeps the top line; awk swaps to 'IP COUNT'.",
           "grep \"Failed password\" auth.log | awk '{print $(NF-3)}' | sort | uniq -c | sort -rn | head -1 | awk '{print $2, $1}'"),
     ], "powershell": [
         S("Pull the IP out of every failed line.",
           "Select-String -Path auth.log -Pattern 'Failed password.* from (\\S+) port' |\n    ForEach-Object { $_.Matches[0].Groups[1].Value }"),
         S("Group-Object counts them.", "Select-String -Path auth.log -Pattern 'Failed password.* from (\\S+) port' |\n"
           "    ForEach-Object { $_.Matches[0].Groups[1].Value } | Group-Object"),
         S("Sort by Count, biggest first, keep the first one and print it.",
           "Select-String -Path auth.log -Pattern 'Failed password.* from (\\S+) port' |\n    ForEach-Object { $_.Matches[0].Groups[1].Value } |\n"
           "    Group-Object | Sort-Object Count -Descending | Select-Object -First 1 |\n    ForEach-Object { \"$($_.Name) $($_.Count)\" }"),
     ]},
     why="The top offender goes on the block list first - and gets checked for a successful login.",
     bugs={"bash": ("grep \"Failed password\" auth.log | awk '{print $(NF-3)}' | sort | uniq -c | sort -n | head -1 | awk '{print $2, $1}'\n",
                    "sort -n puts the SMALLEST first. Use sort -rn (reverse) to get the biggest at the top.")})

USER_RX = r"Failed password for (?:invalid user )?(\S+) from"
task("failed_by_user", 3, "Which accounts are targeted?", "Fields & tallies", ["optional regex parts", "sort by count, then name"],
     """Count "Failed password" lines per USERNAME. A line looks like either
  ... Failed password for root from 203.0.113.9 port ...
  ... Failed password for invalid user oracle from 203.0.113.9 port ...
(the username is root / oracle). Print  USER COUNT  per line, most failures first; ties sorted by user A-Z.""",
     lambda rng, p: (lambda r: ({"auth.log": D.text(r[0])}, D.text(f"{u} {n}" for u, n in sorted(Counter(f["user"] for f in r[1]).items(), key=lambda x: (-x[1], x[0])))))(D.auth_log(rng)),
     {"python": [
         S("A regex with an OPTIONAL part: (?:invalid user )? matches that text zero or one time. (?: ) groups without capturing, "
           "so group(1) is still the username.",
           'import re\n\nwith open("auth.log") as f:\n    for line in f:\n        m = re.search(r"Failed password for (?:invalid user )?(\\S+) from", line)\n'
           '        if m:\n            print(m.group(1))'),
         S("Count with a Counter.",
           'import re\nfrom collections import Counter\n\ncounts = Counter()\nwith open("auth.log") as f:\n    for line in f:\n'
           '        m = re.search(r"Failed password for (?:invalid user )?(\\S+) from", line)\n        if m:\n            counts[m.group(1)] += 1\nprint(counts)'),
         S("Sort with a key: (-count, user) sorts by count descending (negative numbers flip the order), then name A-Z.",
           'import re\nfrom collections import Counter\n\ncounts = Counter()\nwith open("auth.log") as f:\n    for line in f:\n'
           '        m = re.search(r"Failed password for (?:invalid user )?(\\S+) from", line)\n        if m:\n            counts[m.group(1)] += 1\n'
           'for user, n in sorted(counts.items(), key=lambda x: (-x[1], x[0])):\n    print(user, n)'),
     ], "bash": [
         S("Keep the failed lines, then use sed to replace each whole line with just the username. -E turns on modern regex; "
           "\\1 is what the first ( ) group matched.",
           "grep \"Failed password\" auth.log | sed -E 's/.*Failed password for (invalid user )?([^ ]+) from.*/\\2/'"),
         S("Count them.", "grep \"Failed password\" auth.log | sed -E 's/.*Failed password for (invalid user )?([^ ]+) from.*/\\2/' | sort | uniq -c"),
         S("Sort by column 1 numerically reversed (-k1,1nr), then column 2 A-Z (-k2,2). Swap the columns with awk.",
           "grep \"Failed password\" auth.log | sed -E 's/.*Failed password for (invalid user )?([^ ]+) from.*/\\2/' |\n"
           "  sort | uniq -c | sort -k1,1nr -k2,2 | awk '{print $2, $1}'"),
     ], "powershell": [
         S("Select-String with the regex; Groups[1] is the username.",
           "Select-String -Path auth.log -Pattern 'Failed password for (?:invalid user )?(\\S+) from' |\n    ForEach-Object { $_.Matches[0].Groups[1].Value }"),
         S("Group, then sort by two keys: Count descending, then Name.",
           "Select-String -Path auth.log -Pattern 'Failed password for (?:invalid user )?(\\S+) from' |\n    ForEach-Object { $_.Matches[0].Groups[1].Value } |\n"
           "    Group-Object | Sort-Object @{Expression='Count'; Descending=$true}, Name |\n    ForEach-Object { \"$($_.Name) $($_.Count)\" }"),
     ]},
     why="Real usernames under attack (not just 'admin' or 'oracle') mean the attacker knows who works here.")

task("brute_threshold", 3, "Brute-force rule: «N»+ failures", "Detection logic", ["thresholds", "filter after counting"],
     """Write a tiny detection rule. Find every IP with at least «N» "Failed password" lines in auth.log.
Print  IP COUNT  for each one, most failures first. If no IP reaches «N», print nothing.""",
     lambda rng, p: (lambda r: ({"auth.log": D.text(r[0])}, D.text(f"{ip} {n}" for ip, n in r[2].most_common() if n >= int(p["N"]))))(_auth_distinct(rng)),
     {"python": [
         S("Count failures per IP (you've done this before).",
           'import re\nfrom collections import Counter\n\ncounts = Counter()\nwith open("auth.log") as f:\n    for line in f:\n        if "Failed password" in line:\n'
           '            counts[re.search(r"from (\\S+) port", line).group(1)] += 1\nprint(counts)'),
         S("most_common() with no number lists every (ip, count), biggest first. Print only those with n >= «N».",
           'import re\nfrom collections import Counter\n\ncounts = Counter()\nwith open("auth.log") as f:\n    for line in f:\n        if "Failed password" in line:\n'
           '            counts[re.search(r"from (\\S+) port", line).group(1)] += 1\nfor ip, n in counts.most_common():\n    if n >= «N»:\n        print(ip, n)'),
     ], "bash": [
         S("Count per IP, biggest first.", "grep \"Failed password\" auth.log | awk '{print $(NF-3)}' | sort | uniq -c | sort -rn"),
         S("awk can filter too: $1 >= «N» keeps lines whose first field (the count) is at least «N».",
           "grep \"Failed password\" auth.log | awk '{print $(NF-3)}' | sort | uniq -c | sort -rn | awk '$1 >= «N» {print $2, $1}'"),
     ], "powershell": [
         S("Group per IP, biggest first.", "Select-String -Path auth.log -Pattern 'Failed password.* from (\\S+) port' |\n"
           "    ForEach-Object { $_.Matches[0].Groups[1].Value } | Group-Object | Sort-Object Count -Descending"),
         S("Where-Object keeps groups with Count -ge «N» (-ge = greater or equal).",
           "Select-String -Path auth.log -Pattern 'Failed password.* from (\\S+) port' |\n    ForEach-Object { $_.Matches[0].Groups[1].Value } |\n"
           "    Group-Object | Sort-Object Count -Descending | Where-Object { $_.Count -ge «N» } |\n    ForEach-Object { \"$($_.Name) $($_.Count)\" }"),
     ]},
     params=lambda rng: {"N": rng.choice([5, 8, 10, 12])},
     why="This is exactly how a SIEM brute-force rule works: count per source, alert over a threshold.",
     bugs={"python": ('import re\nfrom collections import Counter\n\ncounts = Counter()\nwith open("auth.log") as f:\n    for line in f:\n        if "Failed password" in line:\n'
                      '            counts[re.search(r"from (\\S+) port", line).group(1)] += 1\nfor ip, n in counts.most_common():\n    if n >= «N»:\n        print(n, ip)\n',
                      "The output is the wrong way round: the task wants IP first, then COUNT - print(ip, n)."),
           "bash": ("grep \"Failed password\" auth.log | awk '{print $(NF-3)}' | sort | uniq -c | sort -rn | awk '$2 >= «N» {print $2, $1}'\n",
                    "After uniq -c the COUNT is field $1 (the IP is $2). Test $1 >= «N».")})

task("http_status", 3, "Web status codes", "Fields & tallies", ["access.log format", "count per field"],
     """access.log is an Apache web server log. The HTTP status code is the 9th space-separated field:
  203.0.113.9 - - [12/Mar/2026:10:01:02 -0600] "GET /login HTTP/1.1" 200 5120 "-" "Mozilla/5.0 ..."
Print  STATUS COUNT  for every status code, sorted by status code (lowest first).""",
     lambda rng, p: (lambda r: ({"access.log": D.text(r[0])}, D.text(f"{s} {n}" for s, n in sorted(Counter(x["status"] for x in r[1]).items()))))(D.access_log(rng)),
     {"python": [
         S("Split each line and print field index 8 (the 9th field).", 'with open("access.log") as f:\n    for line in f:\n        print(line.split()[8])'),
         S("Count them and print sorted by code. (All codes have 3 digits, so sorting the text sorts the numbers too.)",
           'from collections import Counter\n\ncounts = Counter()\nwith open("access.log") as f:\n    for line in f:\n        counts[line.split()[8]] += 1\n'
           'for code in sorted(counts):\n    print(code, counts[code])'),
     ], "bash": [
         S("awk field 9.", "awk '{print $9}' access.log"),
         S("Count and swap columns. sort already puts 3-digit codes in order.", "awk '{print $9}' access.log | sort | uniq -c | awk '{print $2, $1}'"),
     ], "powershell": [
         S("Split on spaces; index 8 is the 9th field.", "Get-Content access.log | ForEach-Object { ($_ -split ' ')[8] }"),
         S("Group, sort by Name, print.", "Get-Content access.log | ForEach-Object { ($_ -split ' ')[8] } |\n"
           "    Group-Object | Sort-Object Name | ForEach-Object { \"$($_.Name) $($_.Count)\" }"),
     ]},
     why="A wall of 401/403/404s from one source is usually a scanner or brute force; 5xx means the app itself is hurting.")

task("error_classes", 3, "4xx vs 5xx", "Filtering & counting", ["startswith", "two counters", "awk END"],
     """From access.log, count client errors (status 400-499) and server errors (500-599). Print exactly two lines:
  4xx COUNT
  5xx COUNT
(print 0 if there are none)""",
     lambda rng, p: (lambda r: ({"access.log": D.text(r[0])}, f"4xx {sum(400 <= x['status'] < 500 for x in r[1])}\n5xx {sum(x['status'] >= 500 for x in r[1])}\n"))(D.access_log(rng)),
     {"python": [
         S("Two counters. The status is field index 8; status.startswith('4') is True for 4xx codes.",
           'c4 = c5 = 0\nwith open("access.log") as f:\n    for line in f:\n        status = line.split()[8]\n        if status.startswith("4"):\n            c4 += 1\n'
           '        elif status.startswith("5"):\n            c5 += 1\nprint("4xx", c4)\nprint("5xx", c5)'),
     ], "bash": [
         S("awk can keep counters. $9 ~ /^4/ means 'field 9 starts with 4'. The END block runs after the last line. a+0 prints 0 "
           "when a was never set.",
           "awk '$9 ~ /^4/ {a++} $9 ~ /^5/ {b++} END {print \"4xx\", a+0; print \"5xx\", b+0}' access.log"),
     ], "powershell": [
         S("Loop with two counters. -like '4*' is a wildcard match: starts with 4.",
           "$c4 = 0; $c5 = 0\nGet-Content access.log | ForEach-Object {\n    $s = ($_ -split ' ')[8]\n    if ($s -like '4*') { $c4++ }\n"
           "    elseif ($s -like '5*') { $c5++ }\n}\n\"4xx $c4\"\n\"5xx $c5\""),
     ]},
     why="'Is it them or us?' 4xx = bad requests from clients (scanners, broken links); 5xx = our server is failing.")

EMAIL_USERS = ["billing", "jsmith", "alice", "payroll", "noreply", "ceo", "support", "hr", "bob2", "it"]
EMAIL_DOMAINS = ["copperline.com", "paypa1secure.net", "invoices.biz", "outlook.com", "gmail.com", "fedexdelivery.info"]
SENT = ["Please review the attached invoice from {e} before Friday.", "Reply to {e} with your updated banking details.",
        "Forwarded message from {e} - URGENT wire transfer.", "cc: {e}, {e2}", "Your mailbox is full. Contact {e} to restore access.",
        "This message was sent by {e} on behalf of {e2}."]


def _emails(rng, p):
    found, out = [], []
    for _ in range(rng.randint(8, 14)):
        e, e2 = f"{rng.choice(EMAIL_USERS)}@{rng.choice(EMAIL_DOMAINS)}", f"{rng.choice(EMAIL_USERS)}@{rng.choice(EMAIL_DOMAINS)}"
        s = rng.choice(SENT)
        out.append(s.format(e=e, e2=e2))
        found += [e, e2] if "{e2}" in s else [e]
    return {"emails.txt": D.text(out)}, D.text(dict.fromkeys(found))


task("emails", 3, "Harvest email addresses", "Regex & parsing", ["regex findall", "character classes"],
     """emails.txt is text copied out of a phishing report. Extract every email address (lowercase letters/digits, @,
a domain like paypa1secure.net). Print each address once, in the order it first appears.""",
     _emails,
     {"python": [
         S("re.findall returns EVERY match of a pattern as a list. [a-z0-9]+ = one or more lowercase letters or digits. "
           "Print what it finds in the whole file.",
           'import re\n\nwith open("emails.txt") as f:\n    found = re.findall(r"[a-z0-9]+@[a-z0-9]+\\.[a-z]+", f.read())\nprint(found)'),
         S("dict.fromkeys(list) removes duplicates and keeps the first-seen order. Print one per line.",
           'import re\n\nwith open("emails.txt") as f:\n    found = re.findall(r"[a-z0-9]+@[a-z0-9]+\\.[a-z]+", f.read())\nfor e in dict.fromkeys(found):\n    print(e)'),
     ], "bash": [
         S("grep -o prints only the matching part, one match per line; -E enables modern regex.", "grep -oE '[a-z0-9]+@[a-z0-9]+\\.[a-z]+' emails.txt"),
         S("Remove repeats, keep order.", "grep -oE '[a-z0-9]+@[a-z0-9]+\\.[a-z]+' emails.txt | awk '!seen[$0]++'"),
     ], "powershell": [
         S("Select-String -AllMatches finds every match on each line; .Matches.Value lists them. -CaseSensitive keeps it to lowercase.",
           "Select-String -Path emails.txt -Pattern '[a-z0-9]+@[a-z0-9]+\\.[a-z]+' -AllMatches -CaseSensitive |\n    ForEach-Object { $_.Matches.Value }"),
         S("Select-Object -Unique drops repeats in order.",
           "Select-String -Path emails.txt -Pattern '[a-z0-9]+@[a-z0-9]+\\.[a-z]+' -AllMatches -CaseSensitive |\n    ForEach-Object { $_.Matches.Value } | Select-Object -Unique"),
     ]},
     why="Phishing triage: pull every sender and reply-to address so you can search mail logs for who else got it.",
     bugs={"bash": ("grep -E '[a-z0-9]+@[a-z0-9]+\\.[a-z]+' emails.txt | awk '!seen[$0]++'\n",
                    "Without -o, grep prints the WHOLE line. Add -o to print only the address.")})
