# Python Academy {#academy}

Python Academy teaches **Python from zero**, aimed at security scripting: reading logs, pulling out indicators, checking IPs and hashes, talking to network services and building small tools. You need no programming experience to start. Every example uses security data (usernames, IPs, log lines, hashes, ports), never "hello world" about cats.

The Academy is a section of its own. It has its own progress, XP, ranks, settings, notes, mentor and reset. Nothing in it reads or changes any other section, and nothing in another section reads or changes it. It's the natural first step before [Script Lab](#script), whose missions build on the same skills.

| Part | What it is |
|---|---|
| 📖 Lessons | A short read with examples you can run, then exercises the game checks by running your code |
| 🛠️ Projects | A small security tool at the end of each unit. Finishing it opens the next unit |
| 🔁 Drills | Endless reps of one exercise with fresh data, from reading code up to writing it from memory |
| 🎯 Test-outs | Six questions per unit. Pass and you can skip a unit you already know |
| 📋 Cheat sheet | The key points of every lesson you've opened, in one place |

Your mentor here is **Dr. Ada Reyes**, a senior security engineer at Copperline Energy's security academy. The line at the bottom of the page list: **Read it. Run it. Break it. Fix it. Repeat it.**

> [!tip] Your code **really runs** - in Python 3 on your PC (the same Python that runs the game), in a fresh folder that holds only the exercise's files. The strip above the page says **Tool: Python 3 · REAL** (see [Which tool am I using?](#gs-tools)).

## Home {#academy-home}

::: figure academy-home
shot: academy-home
caption: Python Academy Home.
1 | .ac-rankbox | Rank, XP and how many exercises you've passed
2 | .ac-resume.nx | Next up: one click takes you to the next lesson or project
3 | .ac-unit >> nth=0 | A unit: its lessons, its project and the test-out button
4 | .ac-ctx .ac-prog | Your progress through the whole course
5 | .ac-nav | The pages of the Academy
:::

Each unit card lists its lessons with a status and how many of their exercises you've passed:

| Mark | Means |
|---|---|
| ✅ | Lesson finished (every exercise passed) |
| ▶ | Open - this is where you are |
| 🔒 | Locked - finish what comes before it first |
| 🛠️ / 🏆 | The unit's project: open / built |

**«** at the top of the side bar collapses it to icons only, so the page gets more room; **»** expands it again. The game remembers your choice.

A finished unit shows **Complete** (or **Tested out** if you skipped it with a [test-out](#academy-quiz)). Clicking a project you've already built opens it with the task and your passing code, so you can look back at how you did it. **↺ Start over** there gives you a blank editor (and clears your step ticks) to build it again; the project stays built.

### How unlocking works {#academy-unlocking}

- The lessons of a unit open **in order**: pass every exercise in a lesson to open the next one.
- When every lesson of a unit is done, the unit's **project** opens.
- Building the project (or passing the unit's test-out) finishes the unit and opens the **next unit**.
- Lessons you've reached stay open for good, so you can go back and read or redo them any time.
- **New content never locks anything.** When the course grows, lessons you'd already finished stay finished and new lessons you'd already moved past count as done. Their new exercises show **✨** (on the lesson in Home and on the exercise's tab), to do whenever you like.

### Ranks {#academy-ranks}

| Rank | XP needed |
|---|---|
| Hello, World | 0 |
| Script Kiddie (the good kind) | 150 |
| Junior Scripter | 500 |
| Automation Analyst | 1,200 |
| Tool Builder | 2,500 |
| Security Developer | 4,500 |
| Detection Engineer | 7,500 |

### The course {#academy-course}

| Unit | Lessons | Project |
|---|---|---|
| 1. First steps | print(), comments and reading errors, variables, numbers and math, types and converting, unit review | Alert card printer |
| 2. Strings | quotes and len(), indexing and slicing, string methods, split() and join(), f-strings, searching with in, unit review | IOC defanger |
| 3. Decisions | comparisons, if and else, elif, and / or / not, truthiness and lists of values, nested decisions and guard checks, unit review | Severity classifier |
| 4. Loops | for loops, range(), counting and totals, while / break / continue, looping over log lines, nested loops, unit review | Brute-force detector |
| 5. Lists and tuples | list basics, building lists in a loop, sorting and sum/min/max, slicing and top N, tuples / enumerate / zip, list comprehensions, unit review | Top talkers |
| 6. Dictionaries and sets | dictionaries, .get() and counting, ranking by count, grouping, sets, set math on indicator lists, unit review | Login report with threat-feed check |
| 7. Functions | defining functions, parameters and defaults, yes/no checks, returning several values, scope (local and global), functions as values (key= and lambda), unit review | IP validator toolkit |
| 8. Files | reading a file, line by line, writing files, paths and folders with pathlib, working through a folder of files, unit review | Log-to-report writer |
| 9. Errors and robust code | try and except, different errors / else / finally, missing files, raising errors and validating input, parsers that survive bad lines, logging, unit review | Firewall log parser |
| 10. The standard library | modules and import, hashlib, datetime, ipaddress, base64 and Counter, unit review | File hash inventory |
| 11. Regular expressions | re.search(), re.findall(), groups, re.sub() / flags / anchors, compile / finditer / MULTILINE, unit review | IOC extractor |
| 12. CSV and JSON | reading CSV, writing CSV, JSON loads and dumps, JSON files and JSON Lines, nested JSON from APIs, unit review | Offline threat-intel enrichment |
| 13. Sockets | sockets and ports, a port scanner, banner grabbing, HTTP by hand, timeouts and UDP, unit review | Lab host recon report |
| 14. Building real tools | main() and structure, sys.argv and argparse, reading code like the exam asks, testing with assert, unit review | **Capstone:** a log-triage command-line tool |

When every unit is finished, Home says so and points you to Drills and Script Lab's missions.

## Lessons {#academy-lesson}

A lesson page has two halves: the **reading** on the left and the **exercises** on the right.

::: figure academy-lesson
shot: academy-lesson
caption: A lesson: the reading with runnable examples on the left, the exercises on the right.
1 | .ac-read h1 | The lesson
2 | .ac-ex-run >> nth=0 | A runnable example
3 | .ac-extabs | The lesson's exercises (✅ = passed)
4 | .ac-exbox .ac-exh | The exercise you're on
5 | .toolstrip | Your code runs in the real Python 3
:::

### More room for the exercise {#academy-room}

**◀ Hide lesson** (top right of the reading) folds the reading away, so the exercise gets the whole width. **📖 Show lesson ▶**, the narrow strip on the left, brings it back. Collapse the side bar (**«**) and hide the mentor (**🧑‍🏫**) too for the biggest editor. The game remembers each choice.

### Lesson previews {#academy-preview}

Script Lab's **🐍 Learn this in Python Academy** button ([Learn it in Python Academy](#script-academy)) can open a lesson you haven't reached yet. It opens as a **👀 Preview**: you can read it and run its examples, but its exercises show 🔒 until you get there in order, and nothing about your Academy progress changes. While you're visiting from Script Lab, the top bar shows **↩ Back to Script Lab · Mission N**, which returns you to the task you came from.

### Runnable examples {#academy-examples}

Every example in a lesson that has a **▶ Run** button is a small editor: change the code and run it again as often as you like. **↺ Reset** puts the original back. Nothing is graded and nothing can break - it's your sandbox. Examples that read files or talk to the network (Units 8 and 13) are shown as plain code instead, because they need an exercise's files or practice network.

At the end of each lesson, **🔑 Key points** sums it up; the same points go on your [Cheat sheet](#academy-reference). **← / →** at the bottom move between lessons. The next lesson's button lights up once you've passed every exercise here. At that point a **Lesson N →** button (or **🛠️ Unit N project →** at the end of a unit) also appears beside the exercise tabs and under the check you just passed, so you don't have to scroll back through the reading.

### Exercises {#academy-exercises}

| Kind | You... |
|---|---|
| ✍️ Write it | write code that does what the task says |
| 🔧 Fix the bug | get code that's almost right working |
| 🧠 Read & explain | pick what a piece of code does - the way CySA+ asks about scripts |

::: figure academy-check
shot: academy-check
caption: A Write it exercise after a check that didn't pass.
1 | #x-given | Already set for you: these lines run before your code (the line numbers carry on into your editor)
2 | #x-ed | Your code
3 | .ac-bar | Run, Check, Hint, New data, Reset code, Show answer, Drill this
4 | .ac-diff | The first line where your output differs from what's expected
5 | .ac-hints | Hints you've opened
:::

| Button | Does |
|---|---|
| **▶ Run** (Ctrl+Enter) | Runs your code and shows what it prints, any error, and any files it wrote. Not graded |
| **✓ Check** (Ctrl+Shift+Enter) | Grades your code (below) |
| **💡 Hint** | Opens the next hint. Most exercises have two or three, from a nudge to almost the answer |
| **🎲 New data** | The same task with different data - try your code on something new |
| **↺ Reset code** | Puts the starting code back |
| **👁 Show answer** | Shows the model answer. You still need to pass the check yourself, for less XP |
| **🔁 Drill this** | Starts a [Drill](#academy-drill) on this exercise |

When an exercise opens, the typing cursor is already in your editor (or the answer box), so you can read the task and start typing. Your code is saved as you type, so you can leave and come back. **Tab** finishes a name that's already in your code or in the gray box ([Tab completion](#gs-complete)); anywhere else it indents. After you pass, **Compare with the model answer** shows another way to write it.

### How your code is checked {#academy-checking}

The game runs the **model answer** and **your code** on the same data and compares what they print, line by line. Spaces at the end of a line and blank lines at the very end don't matter; everything else does, including capital letters.

- **Hidden data.** When the exercise has data in the gray box, your code also runs on **other data you can't see** (and on tricky cases that test every branch of an `if`). Code that types the visible values in by hand fails with "It works for the data you can see, but not for different data" - use the variables.
- **Functions.** When the task asks for a function, the game calls it afterwards with test values and prints what it returns. **🧪 After your code, the game ran this to check it** shows those calls.
- **Files.** In Unit 8 onward, exercises can come with files (📁 above the editor lists them, with their contents). Files your code writes are shown under **Files your code wrote**, and the game reads them back to check them.
- **Command lines.** In Unit 14 the game runs your script with arguments; the exact command is shown above the editor.
- **Practice network.** In Unit 13 a small practice network runs on `127.0.0.1` inside your script's own run, only while it runs: TCP services with banners, a web server, and UDP ports that answer `ACK ` plus whatever you send. Nothing touches your real network or any other machine.
- **Time limit.** A run is stopped after 10 seconds - usually a loop that never ends.

Error messages show line numbers that match your editor, labeled **(your code)** or **(the gray box)**.

### XP {#academy-xp}

| What | XP |
|---|---|
| Write it / Fix the bug passed | 10 |
| Read & explain passed | 5 |
| A project built | 60 |
| A unit test-out passed | 40 |
| Passed after **Show answer** | a fifth of the normal XP |
| A clean Drill rep | 2 + your drill level |
| Any other Drill rep | 1 |

XP is only given the first time you pass an exercise.

## Projects {#academy-project}

Each unit ends with a project: a small tool that uses everything the unit taught - an alert card printer, a brute-force detector, an IOC extractor, a port scanner, and so on. Projects are checked like Write it exercises, with a longer task and hidden checks that try many cases.

A project page is split so you never scroll between the task and your code: the **brief** on the left; on the right, the gray box (when the project has one) with your **editor** right below it, at full height.

::: figure academy-project
shot: academy-project
caption: A unit project: the brief in tabs on the left, the editor on the right.
1 | .ac-btabs | The brief's tabs: Task, Steps, Files, Cheat sheet
2 | .ac-brief .ac-prompt | The task, with the exact output to produce
3 | #pj-min | Hide the brief so the editor gets the whole width
4 | #x-given | Already set for you: the gray box runs right before your code
5 | #x-ed | Your code
6 | #pj-grip | Drag to give the output more or less room
:::

| Tab | What's in it |
|---|---|
| 📋 **Task** | What to build and the exact output to produce |
| ✅ **Steps** | The steps as tick boxes. Tick each one as you finish it; the tab shows how many are done (for example 2/5). Ticks are only for you: the check looks at your code's output |
| 📁 **Files** | The files in your script's folder and how the game runs your script (only on projects that have them) |
| 🔑 **Cheat sheet** | The key points of the lessons so far, this unit first. Click a lesson's name to open it; your code is kept |

**◀ Hide task** folds the brief away; **📋 Show task ▶**, the strip on the left, brings it back. The output of **▶ Run** and **✓ Check** appears under the editor; drag the bar above it to make it taller or shorter. The game remembers the hidden brief, the output's height and your ticks.

The mentor coaches you through a project with the steps and the ideas behind them, but won't write it for you. When you build it, the next unit opens.

## Drills {#academy-drill}

A **Drill** repeats one exercise's skill as many times as you like. Every rep is the **same idea with new data**, so you practice the method, not a memorized answer. Start one with **🔁 Drill this** on any Write it or Fix the bug exercise. While a drill runs, the top bar shows **DRILL**, with **↩ Back to the drill** when you're on another page and **End drill** to stop.

::: figure academy-drill
shot: academy-drill
caption: A Drill rep.
1 | .ac-dlv .steps | Your drill level for this exercise, 0 to 5
2 | .ac-dlv .kpis | Level name, clean reps in a row (2 moves you up), total reps
3 | .ac-fmt | This rep's format
4 | #dr-bar | Run, Check, Hint, Show answer, Skip this rep (Next rep once you pass)
:::

Each rep uses one of five formats; which one depends on your drill level for that exercise:

| Level | Name | Formats |
|---|---|---|
| 0 | New | **Fill the gaps**: the answer with one key line or word blanked out (`___`) |
| 1 | Guided | Fill the gaps |
| 2 | Getting it | Fill the gaps (two blanks), sometimes **Fix the bug** |
| 3 | Solid | **Write it** from a blank editor (hints allowed), sometimes Fix the bug |
| 4 | Strong | Write it, or **From memory** (blank editor, no hints, no answer) |
| 5 | Locked in | Mostly From memory |

About one rep in seven uses the format one level easier, for variety. **Fix the bug** only appears for exercises that have a bug version.

| What happened | Drill level |
|---|---|
| Two **clean** reps in a row (no hints, no answer, at most 2 checks) | Up one |
| Passed with 1-2 hints or after 3+ checks | Stays; the clean count resets |
| Passed after 3+ hints or **Show answer** | Down one |
| **Skip this rep** before passing | Stays; the clean count resets (a skipped From memory rep goes down one) |

Drills never change whether a lesson is finished; they only add a little XP. The exercise's tab shows its drill level once you've drilled it.

## Test-outs {#academy-quiz}

Already know a unit? **🎯 Test out of Unit N** on Home gives you six questions with no hints: two **Read & explain**, and four **pick the output** - read a piece of the unit's code and pick exactly what it prints. Get **5 of 6** right and the unit counts as done, so the next unit opens. The lessons and project stay available any time.

The wrong answers in a pick-the-output question are what the **same code with the same data** prints after one typical slip - `>` instead of `>=`, an index off by one, a forgotten `.strip()`, `and` instead of `or`. So you can't spot the right one by its numbers or its length: you have to read the code. (A unit whose code needs the practice network uses more Read & explain questions instead.)

::: figure academy-quiz
shot: academy-quiz
caption: A test-out question.
1 | .ac-quiz .muted.small | Question number, right so far, and how many you need
2 | #qz-code | The code to read
3 | .ac-picks | Pick the exact output
:::

Each answer shows the right one straight away. At the end you see every question with its answer. You can take a test-out as often as you like; each one draws new questions with new data. **Leave test-out** in the top bar abandons it. Your best score for each unit is kept, and the last run can be reviewed ([Review last run](#gs-modes)).

## Cheat sheet {#academy-reference}

The cheat sheet collects the **🔑 Key points** of every lesson you've opened, unit by unit. Click a lesson's name to jump back to it.

::: figure academy-reference
shot: academy-reference
caption: The cheat sheet.
1 | .ac-ref .card >> nth=0 | One unit's key points
2 | .ac-refl a >> nth=0 | Click a lesson to open it
:::

## Mentor and notes {#academy-mentor}

**🧑‍🏫** in the top bar shows or hides the drawer with the [mentor](#gs-mentor) and your [notes](#gs-notes).

**Dr. Ada Reyes** knows which lesson and exercise you're on, the task, the gray-box data and the code in your editor. She explains in plain language, one idea at a time, sticks to what the course has taught so far, and helps you read error messages. She won't hand over finished code unless you ask for the answer. On projects she coaches with the steps only. On a From memory drill rep she only asks questions and nudges. During a test-out she won't tell you answers.

Notes are kept per lesson, so what you write on lesson 4.3 is there next time you open it.

**Aa 14** in the top bar changes the size of the code text (12 to 18).

## Progress, saves and reset {#academy-saves}

Everything is saved in `save\academy\`: passed exercises, your code drafts, drill levels, test-out scores, XP and stats. **Settings ▸ Reset this mode** clears the Academy only, and nothing else in the game.

The Academy's stats (lessons finished, exercises passed, first-try passes, projects built, code runs, hints, drill reps) appear on the [Stats](#gs-stats) page.

## Troubleshooting {#academy-trouble}

| Problem | What to do |
|---|---|
| "It works for the data you can see, but not for different data" | You typed a value from the gray box into your code. Use the variable instead. **🎲 New data** shows the difference |
| My output looks the same but doesn't pass | Look at **First difference**: a capital letter, a missing space, an extra blank line in the middle, or a different number of decimals |
| "Stopped after 10 seconds" | A loop that never ends: check the `while` condition changes, or that you aren't adding to the list you're looping over |
| A function exercise says `None` | Your function prints instead of using `return` |
| A socket exercise is slow | On Windows a closed port takes the full timeout to answer. Keep the timeout at 0.5 seconds as the lessons do |
| The next lesson won't open | Every exercise in this lesson must be passed - look for a tab without ✅ |
