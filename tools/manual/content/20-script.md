# Script Lab {#script}

In Script Lab you join the Security Automation team at **Copperline Energy** and write real scripts in **Python**, **Bash** and **PowerShell**. Every answer is checked by actually running your script against real log, CSV and JSON files - and then against hidden test files it has never seen, so the script has to really work.

| Part | What it is | Pressure |
|---|---|---|
| 📖 Story | 41 missions in 8 chapters, from "print the first lines" to finding a beacon. | None |
| 🌐 Free Roam | Endless scripting jobs that get harder as you get better. | None |
| ⏱ Challenge | Ten timed tiers. No hints. | High |
| 🎓 Learn | A 15-lesson course in all three languages, a guide for every task, a cheat sheet. | None |
| 📝 Playground | Your own scripts, run on sample data. | None |

The people you'll hear from:

| Person | Role |
|---|---|
| Devi Rao | Automation Lead. Your mentor in this mode and the voice of most missions. |
| Marco Bellini | SOC Manager |
| Tess Nakamura | Systems Admin |
| Raj Patel | Incident Response |
| Nina Okafor | Threat Intel |

> [!tip] Never written a script before? Start with [Learn ▸ Course](#script-course) lesson 1, then Story chapter 1. Every story task has a hint that builds the answer one small step at a time.

## What Script Lab needs {#script-needs}

Script Lab runs your code with the real languages installed on your PC.

| Language | What it uses | If it's missing |
|---|---|---|
| Python | The same Python that runs the game | Always available. |
| Bash | **Git Bash**, which comes with Git for Windows. Never WSL. | Install Git for Windows, or set its path in [Lab settings](#script-settings). |
| PowerShell | Windows PowerShell (`powershell.exe`) | Built into Windows. |

If Bash or PowerShell can't be found, Lab Home shows a yellow warning with a link to Lab settings, and that language is grayed out everywhere.

Each run has a time limit - 10 seconds for Python, 15 for Bash, 25 for PowerShell (which is slow to start). A script that runs longer is stopped and reported as "Timed out" - usually an endless loop, or a script waiting for keyboard input that will never come.

## Lab Home {#script-home}

::: figure script-home
shot: script-home
caption: Lab Home with a few chapters finished.
1 | .lh-rank | Your rank and XP
2 | .lh-lang | Your main language
3 | .lh-card.story | Story chapters and missions
4 | .lh-card.free | Free Roam: level, solved, best streak, languages
5 | .lh-card.chal | Challenge: language and tiers
6 | .lh-card.lrn | Shortcuts to Learn and the Playground
7 | [data-pr='4-1'] | 🔁 Drill this mission's skills
:::

**Your main language** decides which language story tasks start in. You can still switch language on any task.

The **🔁** button next to a mission opens a [Drill](#script-drill) for that mission. Once you've drilled a mission, the button shows your drill level (0-5).

The Story, Free Roam and Challenge cards work like the SOC's: story missions unlock in order (▶ Start, ★ stars when done, 🔒 locked), a resume bar appears when something is in progress, and only one thing runs at a time.

### Ranks {#script-ranks}

| Rank | XP needed |
|---|---|
| Trainee | 0 |
| Junior Scripter | 250 |
| Scripter | 900 |
| Automation Analyst | 2,200 |
| Automation Engineer | 4,500 |
| Senior Automation Engineer | 8,000 |
| Automation Lead | 13,000 |

## The Script Lab screen {#script-layout}

::: figure script-layout
shot: script-work
caption: The Workbench during a story mission.
1 | .lab-nav | Page list
2 | #lab-ctx .ctx-kind | What's running
3 | .wb-side .ws-jobs | The tasks in this mission
4 | .wp-tabs | Task, Files and Hints
5 | .ed-bar | Language, Run on Kali, Run, Submit and More
6 | #ed-wrap | The code editor
7 | #out-panel | Output and checking
8 | .lab-drawer | Mentor and Notes
:::

**The page list** (left):

| Group | Pages |
|---|---|
| (top) | [Lab Home](#script-home), [Workbench](#script-work) |
| Practice | [Playground](#script-playground) |
| Learn | [Course](#script-course), [Task guides](#script-guides), [Cheat sheet](#script-cheats) |
| (bottom) | [Lab settings](#script-settings) |

The Workbench is dimmed until a mission, Free Roam session, Challenge, Drill or practice task is running. Everything else works any time.

**The context bar** shows what's running. In Free Roam it also shows your level and streak; in a Challenge, the time left. When you're on another page, **🧪 Back to the Workbench** takes you back. **Leave** (or **End session** / **Finish run** / **End drill**) stops what's running. While a mission is paused for a [Drill](#script-drill) or a [practice task](#script-guides), the button reads **↩ Back to the mission**: it ends the drill or practice task and puts you back in the mission where you left off. **🧪 Back to the drill** / **Back to the practice task** only returns to the Workbench.

**The side panel** has two tabs, opened from the context bar: **🧑‍🏫 Mentor** - Devi, who can see your code and your selection - and **🗒️ Notes**. Notes are kept per mission, so each mission has its own page. ✕ hides the panel.

## Story missions {#script-story}

| Chapter | Title | What happens |
|---|---|---|
| 1 | First day at the terminal | Read a log, print what matters, count it. |
| 2 | The brute-force morning | A real SSH attack on WEB01: count it, find who's behind it, write your first detection. |
| 3 | Tallies and tables | Turn piles of lines into small tables: per level, per user, per status. |
| 4 | Phish day | Pull addresses, defang links, decode payloads, hash attachments. |
| 5 | Data on the move | CSV and JSON exports, folders full of logs, time buckets. |
| 6 | Web under attack | SQL injection, DNS tunneling, a tampered web server, a password spray. |
| 7 | Hunting | Decode what attackers hide, spot new admins, build a reusable tool, time-window detections. |
| 8 | Senior automation | Process trees, baselines, normalizing formats, a signature scanner, the incident summary - and the beacon. |

When you start a mission, a briefing shows who's asking, what they need, the list of objectives and the related lessons. Click **Start** to go to the Workbench.

Each mission has two to five objectives of three kinds:

| Icon | Kind | What you do |
|---|---|---|
| ✍️ | Write | Write a script that produces the expected output. |
| 🔧 | Fix | A script is already in the editor but gives the wrong answer. Run it, compare, find the bug and fix it. A fix task stays in the language it was written in. |
| ❓ | Quick question | Pick or type the answer. No code. |

When every objective is done, **🏁 Finish mission** lights up at the bottom of the task list.

### Scores, stars and XP {#script-scoring}

Each task is scored out of 100 when it passes:

| What you did | Effect on the score |
|---|---|
| Each hint step | −10 (at most −50) |
| Each extra Submit after the first | −5 (at most −30) |
| Used **Show me the full answer** | Score capped at 30 |
| Lowest possible score for a passed task | 10 |
| Quick question: each wrong answer | −25 (lowest 25) |

**Run** is free - only **Submit** counts as an attempt. Run as often as you like.

The mission score is the average of its tasks. 90+ is ★★★, 70+ is ★★☆, below 70 is ★☆☆. The first time you finish a mission you get **twice its score** in XP; replays give a quarter, and your best score is kept.

## The Workbench {#script-work}

The Workbench is where you write and test scripts. The task list is on the left, the editor and output on the right.

### The task list and panel {#script-task}

The list shows each task with its icon (✍️ write, 🔧 fix, ❓ question, ✅ done), its title, its level (L1-L10), and its score once solved. Click a task to open it; your code in each task is saved automatically as a draft.

Under the list, three tabs describe the open task:

| Tab | What it shows |
|---|---|
| 📄 Task | The level, topic and skills; what to do; why it matters at work; any command-line arguments; and the **expected output for the sample files**. |
| 📁 Files | Every file in the folder your script runs in, with line numbers. Open them by name, e.g. `auth.log`. |
| 💡 Hints | The step-by-step walkthrough, one step at a time. |

::: figure script-files
shot: script-files
caption: The Files tab shows exactly what your script will read.
1 | .wp-tabs | The three tabs
2 | .ftabs | One button per file
3 | .filev | The file, with line numbers
:::

### Hints {#script-hints}

Each click of **💡 Show step N of M** reveals the next small step: what to do and the **whole script so far**, so you can run it and watch it grow. **Put this in the editor** copies a step's code into the editor. The last step is a complete answer.

Each step costs 10 points in Story; in Free Roam it slows how fast your level rises; in [practice](#script-guides) hints are free. Challenges have no hints at all. **🧑‍🏫 Ask Devi instead** asks the mentor for a nudge without the full answer.

::: figure script-hints
shot: script-hints
caption: The first hint step revealed.
1 | .steps | Each step: what to do, and the script so far
2 | [data-copy] | Copy that step into the editor
3 | #wp-hint | Reveal the next step
:::

### Learn it in Python Academy {#script-academy}

**🐍 Learn this in Python Academy**, under the task list, opens the [Python Academy](#academy) lesson that teaches the Python behind the task you've selected. When more than one lesson applies, you pick from a short list; the first is the main one. On a quick question, it lists the lessons behind the whole mission. Every task in Script Lab has at least one lesson.

- **Your work here is kept.** Your code, hints and score stay exactly as they were, and the mission (or drill, Free Roam or practice task) keeps running.
- **↩ Back to Script Lab**, at the top of the Academy, brings you straight back to the same task. It stays there while you move around the Academy; **✕** next to it hides it.
- If you haven't reached that lesson in the Academy yet, it opens as a **preview** ([Lesson previews](#academy-preview)).
- Working in Bash or PowerShell? The idea is the same; the lessons teach it in Python.

Nothing else crosses between the two sections: each keeps its own progress, XP and saves. The button isn't shown during a Challenge.

### The editor {#script-editor}

| Control | What it does |
|---|---|
| Language | Switch between Python, Bash and PowerShell. Your code for each language is kept separately. Languages that aren't installed are marked "(not found)". |
| Run on Kali | Run on your Kali VM over SSH instead of on Windows. Only available once Kali is set up in [Lab settings](#script-settings). |
| ▶ Run (Ctrl+Enter) | Runs your script on the sample files and compares the output. Free. |
| ✔ Submit (Ctrl+Shift+Enter) | Runs the sample **plus 3 hidden tests** with different data. Counts as an attempt. |
| ⋯ More | Reset to the starting code; ask Devi to explain your code; **🏳 Show me the full answer** (not in Challenges); put the revealed answer in the editor; open this task's full guide. |

Other editor keys: **Ctrl+/** comments or uncomments a line, **Ctrl+S** saves (in the Playground), and brackets and quotes close themselves. Indent size and font size are in [Lab settings](#script-settings).

**Tab completion** ([Tab completion](#gs-complete)): type the start of a name that's already in your code (a variable, a function, an import, a PowerShell `$variable`) and press **Tab** to finish it. Anywhere else, Tab indents.

### Output and checking {#script-output}

::: figure script-output
shot: script-output
caption: A run that doesn't match yet.
1 | .out-tabs | Output, Compare and Errors
2 | .out-tabs .small | Matches or not, and the first line that's different
3 | .cmp | Your output beside the expected output - differences are highlighted
:::

After a **Run**:

| Tab | What it shows |
|---|---|
| Output | Exactly what your script printed. |
| Compare | Your output and the expected output side by side, line by line. Lines that differ are highlighted; "(missing)" and "(extra line)" mark lines you're short of or have too many of. |
| Errors | Anything your script wrote to the error stream - a Python traceback, a Bash "command not found". **🧑‍🏫 What does this error mean?** sends it to Devi. A dot on the tab means there's something there. |

The status says "✔ Output matches the expected output", "✖ Doesn't match yet - first difference on line N", or "⏱ Timed out". It also shows how long the script took and its exit code.

Trailing spaces at the ends of lines and blank lines at the very end are ignored when comparing. Everything else - spelling, capitals, spacing between words, the order of lines - must match.

After a **Submit**, a **Tests** tab lists the sample and the three hidden tests, each passed or failed. For the first failure it shows the error, the comparison, and that test's files.

> [!note] If the sample passes but a hidden test fails, your script depends on something specific to the sample - a hard-coded number, a name, a line count. Read that hidden test's files (under "Show this test's files") and make the script work for any data.

When all four tests pass, the task is marked ✅ Solved with its score.

## Free Roam {#script-freeroam}

Free Roam is an endless stream of scripting jobs. Tick the languages you want on [Lab Home](#script-home) and click **Start Free Roam**.

Your **level** runs from 1 to 10 and picks the difficulty of the next task:

| What happened | Level change |
|---|---|
| Passed first time, no hints | +0.45 |
| Passed with no hints, after a few tries | +0.25 |
| Passed with hints | +0.1 |
| Passed after **Show me the full answer** | 0 (and −0.3 when you revealed it) |
| **Skip this task** without solving | −0.1 |

Tasks well below your level count for half. The level names are Warm-up, Basics, Getting going, Comfortable, Solid, Capable, Strong, Advanced, Expert and Master.

When a task is solved, **Next task ▶** brings the next one. The list shows your last six tasks. XP for each task depends on its level and your score.

## Drills {#script-drill}

A **Drill** repeats one mission's skills, as many times as you like. It's for locking a method into memory: every rep is the **same idea with new data and new numbers**, so you repeat the method, not a memorized answer. It's different from [Free Roam](#script-freeroam), which moves you on to harder tasks, and from a [practice task](#script-guides), which is one ungraded try of one task.

Start it two ways:

- On [Lab Home](#script-home), click **🔁** next to any mission you've reached.
- During a story mission, click **🔁 Drill these skills** under the objectives. Your mission is **paused, not lost**: **↩ Back to the mission** (top right, and under the reps) returns you to it exactly where you left off. Starting anything else (another mission, Free Roam, a Challenge) ends the paused mission.

::: figure script-drill-start
shot: script-drill-start
caption: Starting a Drill for a mission.
1 | .drill-ladder | The five formats, easiest first
2 | .pr-lang | Pick one language, or tick several to mix them
3 | #pr-go | Start the drill
:::

### How the reps get harder {#script-drill-levels}

Each rep uses one of five formats. Which one depends on your **drill level** for that mission:

| Level | Name | Formats you get |
|---|---|---|
| 0 | New | **Worked example**: a solved version of the same job with different numbers, step by step. Read it, then write yours. |
| 1 | Guided | **Fill the gaps**: the answer with one key line (or word) replaced by `___` |
| 2 | Getting it | Fill the gaps (two blanks), or **Fix the bug** |
| 3 | Solid | **Write it** from a blank editor (hints allowed), sometimes Fix the bug |
| 4 | Strong | Write it, or **From memory** (blank editor, no hints, no answer) |
| 5 | Locked in | Mostly From memory |

About one rep in seven uses the format one level easier, for variety.

| What happened | Drill level |
|---|---|
| Two **clean** reps in a row: no hints, no answer, at most 2 submits | Up one |
| Passed, but with 1-2 hints or 3+ submits | Stays; the clean count resets |
| Used 3+ hints, or **Show me the full answer** | Down one |
| Skipped a From memory rep | Down one |

::: figure script-drill
shot: script-drill
caption: A Drill rep at level 0: the worked example on the left, your editor on the right.
1 | .drill-steps | Drill level: 0 (New) to 5 (Locked in)
2 | .ws-head .kpis | Level name, clean reps in a row (2 moves you up) and total reps
3 | .drill-ex | The worked example (different numbers from your task)
4 | #ws-dnext | Next rep, or skip this one
:::

When a rep passes, **Next rep ▶** brings a new one. A mission with several tasks rotates between them. The list keeps your last six reps.

> [!tip] When a format feels easy, that's the point: two clean reps and it gets harder. When From memory feels impossible, skip it. You drop back to guided reps and climb again.

A drill never changes your stars, your Free Roam level or your Challenge tiers. A clean rep gives a little XP (more at higher levels); any other pass gives 1 XP. Your drill level for each mission is saved, and **Reset this mode** clears it. The [mentor](#gs-mentor) knows which format you're on, and on a From memory rep it only asks questions and nudges. It won't write the code for you.

## Challenge {#script-challenge}

A Challenge is a set of tasks against the clock, in one language you choose, with **no hints and no answers**.

| Tier | Name | Tasks | Minutes | Task levels |
|---|---|---|---|---|
| 1 | Beginner I | 3 | 10 | 1 |
| 2 | Beginner II | 3 | 12 | 1-2 |
| 3 | Novice | 4 | 15 | 2-3 |
| 4 | Apprentice | 4 | 18 | 3-4 |
| 5 | Analyst | 4 | 22 | 4-5 |
| 6 | Seasoned | 5 | 26 | 4-6 |
| 7 | Veteran | 5 | 30 | 5-7 |
| 8 | Senior | 5 | 34 | 6-8 |
| 9 | Elite | 5 | 38 | 7-9 |
| 10 | Expert | 6 | 45 | 8-10 |

Your run score is the average of your task scores; unsolved tasks score zero. If you solve **every** task with a score of 60 or more, you get a **time bonus** of up to 10 points for the time left. Grades: A 90+, B 80+, C 65+, D 50+, F below. A **B or better unlocks the next tier**. XP is the score times the tier, halved.

**Finish the run** (or **Finish run** in the context bar) ends early. When time runs out, the run ends by itself. Afterwards, [Task guides](#script-guides) has the walkthrough of every task.

## Playground {#script-playground}

**Practice ▸ Playground** is a scratch pad for your own scripts, with nothing graded.

::: figure script-playground
shot: script-playground
caption: The Playground.
1 | #pg-new | Start a new script
2 | .pg-files | Your saved scripts
3 | #pg-lang | Language
4 | #pg-sample | Which sample data your script runs on
5 | #pg-args | Command-line arguments
6 | #pg-save | Save
:::

1. Choose the language and the **Data** your script runs on: an application log, a Linux SSH log with a brute-force attack, an Apache web log, a proxy CSV export, SIEM alerts as JSON, Base64 strings, a folder of server logs, or no files.
2. Type arguments if your script takes any.
3. **▶ Run** (Ctrl+Enter).
4. **💾 Save** (Ctrl+S) asks for a name the first time. Scripts are saved as `.py`, `.sh` or `.ps1` files in `save\script\files`, so you can also open them in any editor.

Click a saved script to open it; **Delete** removes it.

## Course {#script-course}

**Learn ▸ Course** is 15 lessons, each written for all three languages - pick the language with the tabs at the top of the lesson.

::: figure script-course
shot: script-course
caption: A Course lesson.
1 | .lrn-side | The 15 lessons
2 | .lang-tabs | Python, Bash or PowerShell
3 | #ex-ed | The example - edit it freely
4 | #ex-run | Run it
:::

The lessons:

1. Run a script, print something
2. Variables: numbers and text
3. Decisions: if / else
4. Loops
5. Reading files line by line
6. Working with text
7. Lists and arrays
8. Dictionaries and hashtables
9. Counting and totals
10. Sorting and top-N
11. Regular expressions
12. CSV and JSON
13. Base64 and hashing
14. Functions and arguments
15. Reading errors and debugging

Each lesson explains the idea, gives a working example you can edit and **▶ Run**, and shows the sample file the example reads. **Reset example** puts the original back; **🧑‍🏫 Explain this example** asks Devi to walk through it.

## Task guides {#script-guides}

**Learn ▸ Task guides** has every one of the 41 task types in Script Lab, grouped by level, with a full walkthrough in each language. Use the filter box to find one.

::: figure script-guides
shot: script-guides
caption: A task guide.
1 | #gd-practice | Practice this task on fresh data
2 | .lang-tabs | Language
3 | .steps | The walkthrough, one step at a time
4 | [data-run] | Run any step
:::

Each guide shows the task, which story missions use it, its sample files and expected output, then the walkthrough: each step is the **whole script so far** with **▶ Run this step** and **🧑‍🏫 Explain**. The last step is the complete answer and says so. **Common mistakes** at the end shows a typical wrong version in each language and why it's wrong.

**✍️ Practice this task** opens it in the Workbench on fresh data as a **PRACTICE** session: hints and answers are free and nothing is graded. Started during a mission, it pauses the mission: **↩ Back to the mission** returns you to it where you left off.

## Cheat sheet {#script-cheats}

**Learn ▸ Cheat sheet** shows 25 common jobs side by side in Python, Bash and PowerShell - printing, reading files, first and last lines, searching, counting, splitting fields, tallying, sorting, top N, unique values, regular expressions, replacing text, dictionaries, CSV, JSON, Base64, SHA-256, listing files, command-line arguments and comparisons. Type in the filter box to find one.

## Lab settings {#script-settings}

**Lab settings** belong to Script Lab only.

::: figure script-settings
shot: script-settings
caption: Lab settings.
1 | .settings-lab section:nth-of-type(1) .tbl | Which languages were found, and where
2 | #st-bash | Git Bash path, if it's somewhere unusual
3 | .settings-lab section:nth-of-type(2) | Kali over SSH (optional)
4 | .settings-lab section:nth-of-type(3) | Editor font size and indent
:::

| Setting | What it's for |
|---|---|
| Languages on this PC | Shows "ready" with the path, or "not available" with the reason. |
| Git Bash path / PowerShell path | Only needed if they're installed somewhere the game doesn't look. Leave blank otherwise. |
| Kali IP, user, SSH key file | To run scripts on your own Kali Linux VM. The VM must be powered on and reachable. **Test the connection** checks it; **Copy the Kali settings from Night Shift** appears if Night Shift is installed next to the game. |
| Editor font size and indent | 10-24 point; 4 or 2 spaces. |

Click **Save** when you're done.

## Script Lab progress and saves {#script-progress}

Script Lab saves to `save\script\progress.json`: XP, finished missions and stars, Free Roam level and history, Challenge unlocks and best grades, your Drill level for each mission (and a mission paused while you drill or practice), your main language, settings, and the session in progress - including your draft code in every task. Playground scripts are separate files in `save\script\files`.

The [Stats](#gs-stats) screen shows Script Lab's rank, missions completed, Free Roam level, scripts submitted and more.
