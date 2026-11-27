# Getting Started {#gs}

This section covers everything that isn't one particular mode: installing and starting the game, the home screen and top bar, the AI mentor, notes, stats, settings, where your progress is saved, the self-test, backing up to GitHub, and what to do when something goes wrong. Read it once before you play; after that, use it as a reference.

## What Security Simulator is {#gs-about}

Security Simulator is a training game that runs entirely on your own PC. It teaches the day-to-day work of entry-level security and IT jobs by putting you in them: you work alerts in a SOC, write scripts against real log files, attack a practice web app, run a help desk, manage vulnerabilities, examine seized disk images, lead incident response, and prepare for the CompTIA CySA+ exam.

Every job is a separate **mode** with its own tab. Modes never share progress, files or chat history, so you can practise one without affecting another. Most of the game takes place at **Kestrel Logistics**, a fictional trucking and warehousing company on the Gulf Coast. Every company, person, IP address and domain in the game is made up.

| Mode | What you do |
|---|---|
| 🛡️ SOC Analyst | Triage alerts and investigate them in a Splunk-style SIEM, plus the Packet Lab (Wireshark-style) and Intel & Hunting add-ons |
| ⌨️ Script Lab | Write Python, Bash and PowerShell that is actually run against real log, CSV and JSON files |
| 🔐 AppSec | Test a deliberately vulnerable web application through an intercepting proxy |
| 🎧 Help Desk | Work tickets, Active Directory, Microsoft 365 and remote support for a healthcare client |
| 🩹 Vuln Management | Run a vulnerability management program: assets, scans, findings, remediation and reports |
| 🔍 Digital Forensics | Examine seized disk images in an Autopsy-style workspace |
| 🚨 Incident Response | Lead tabletop exercises through multi-day breaches |
| 📝 Exam Prep | Practise for CySA+ (CS0-004): practice sets, a full mock exam, weak-spot review, PBQs and hands-on labs |
| 🎯 Pentest | Planned for the future - the tab shows "SOON". See [Pentest (coming soon)](#pentest) |

> [!note] Security Simulator is a practice tool. It never attacks real systems, and the "malware", phishing e-mails and exploits in it are harmless training material.

## What you need {#gs-needs}

| Item | Needed? | Notes |
|---|---|---|
| Windows 10 or 11 | Yes | The batch files (`.bat`) are for Windows. |
| Python 3.9 or newer | Yes | The game uses only Python's standard library - nothing else to install. The `py` launcher that comes with Python is used if it's present. |
| Microsoft Edge or Google Chrome | Recommended | Used to open the game in its own app-style window. Without either, the game opens in your normal web browser. |
| Ollama | Optional | Runs the AI mentor on your PC. Everything except the mentor chat works without it. See [Setting up Ollama](#gs-ollama). |
| Wireshark and Autopsy | Optional | Only for the "Real tool" options in Packet Lab and Digital Forensics. See [Real tools](#gs-realtools). |
| Git | Optional | Only for backing up to GitHub. See [Backing up to GitHub](#gs-github). |

The game needs no internet connection. It listens only on your own computer (address [[127.0.0.1]], port **8766**), so nothing on your network can reach it.

## The game folder {#gs-folder}

Everything lives in one folder, `G:\Security Simulator`. You can move the whole folder; nothing points outside it except the optional Ollama, Wireshark and Autopsy installs.

| File or folder | What it is |
|---|---|
| `start.bat` | Starts the game and opens it in your browser. Keeps a black console window open while the game runs. |
| `Create Desktop Shortcut.bat` | Puts a **Security Simulator** shortcut on your desktop that opens the game in its own window with no console. |
| `selftest.bat` | Checks every mode and this manual. See [The self-test](#gs-selftest). |
| `Push to GitHub.bat` | Backs the game up to your GitHub repository. See [Backing up to GitHub](#gs-github). |
| `Manual\` | This manual. Open `Manual\index.html` in any browser, or use **📖 Manual** in the game. |
| `save\` | All your progress, notes, settings and mentor chats. See [Saves and progress](#gs-saves). |
| `ollama\models\` | The AI models the game uses when it starts Ollama itself. |
| `apps\` | Optional real tools (Wireshark, Autopsy) used by Real tool mode. |
| `app.py`, `core\`, `modes\`, `static\`, `tools\` | The game itself. You never need to open these. |

## Starting and closing the game {#gs-start}

### Starting

There are two ways to start, and they open the same game:

1. **The desktop shortcut (recommended).** Run `Create Desktop Shortcut.bat` once. It creates **Security Simulator** on your desktop. Double-click it: the game opens in its own window, like a normal program, with no console window.
2. **`start.bat`.** Double-click it. A console window opens (leave it open) and the game opens in your browser.

The game window remembers its size and position, and whether it was maximised, and reopens the same way next time. It also reopens the mode you used last.

If the game is already running, starting it again just brings up a window for the running game. If you've updated the game's files since it started, the old copy is closed and the new one starts automatically.

Security Simulator uses port 8766 and the older Night Shift app uses 8765, so both can run at the same time.

### Closing

- **⏻ (top right)** saves and closes everything. You'll be asked to confirm.
- **Closing the window** also works. The game notices the window is gone and shuts itself down about 25 seconds later. Your progress is saved continuously, so nothing is lost.
- If you started with `start.bat`, press **Ctrl+C** in its console window, or just close the console.

When the game closes it also tells Ollama to unload the AI model, which frees your graphics card's memory.

## The loading screen {#gs-loading}

When you start the game, it checks whether Ollama (the program that runs the AI mentor) is running. If it is, the game opens straight away. If it isn't, the game starts Ollama for you and shows a loading screen while it waits.

::: figure gs-loading
shot: starting
caption: The loading screen while the game starts Ollama for you.
1 | #msg | What's happening right now
2 | .bar | Progress - Ollama usually answers within 20 seconds
3 | #secs | Seconds waited so far
:::

What happens next depends on what the game finds:

| What you see | What it means | What to do |
|---|---|---|
| The loading screen, then the game | Ollama started normally. | Nothing. |
| A yellow message, then the game after 5 seconds | Ollama was found but didn't answer in time. | Nothing - the game continues without the mentor. Open **⚙️ Settings** later to check on it. |
| "Ollama isn't installed" with two buttons | Ollama isn't on this PC. | **Open the setup guide** to install it, or **Continue to the game** to play without the mentor. |

::: figure gs-loading-missing
shot: starting-missing
caption: The screen you see if Ollama isn't installed.
1 | #guide | Opens the step-by-step setup guide
2 | #go | Carries on without the AI mentor
:::

When the game starts Ollama itself, it tells Ollama to use the models in the game's own `ollama\models` folder, so the game and its models stay together. If you start Ollama yourself first (for example from its tray icon), Ollama uses its normal model folder instead.

## Setting up Ollama {#gs-ollama}

Ollama is a free program that runs AI models on your own PC. The game uses it for the AI mentor in every mode. Nothing you type is sent to the internet.

The game includes a full setup guide. Open it from the loading screen, from **⚙️ Settings ▸ AI Mentor**, or directly at `static\ollama-setup.html` in the game folder.

::: figure gs-ollama-guide
shot: ollama-setup
caption: The Ollama setup guide built into the game.
1 | #status | Live check: is Ollama running right now?
2 | #st-btn | Checks again after you install or start Ollama
:::

The guide walks you through six steps:

1. **Check your PC.** Open Task Manager ▸ Performance ▸ GPU to see how much graphics memory you have. That decides which model to pick.
2. **Install Ollama.** Either download `OllamaSetup.exe` from ollama.com, or run the one-line PowerShell command shown in the guide.
3. **Keep it private.** In Ollama's settings, leave **Cloud** off and **Expose Ollama to the network** off.
4. **Pick a model.** The guide's table recommends a model for your graphics memory:

| Graphics memory | Model | Download size |
|---|---|---|
| Under 6 GB | `qwen3:4b` | 2.5 GB |
| 6–8 GB (recommended) | `qwen3:8b` | 5.2 GB |
| 10–12 GB | `qwen3:14b` | 9.3 GB |
| 16 GB or more | `gpt-oss:20b` | 14 GB |
| 24 GB or more | `qwen3:30b` | 19 GB |

5. **Download the model**, for example `ollama pull qwen3:8b`. `ollama list` shows what's installed.
6. **Connect it to the game.** In **⚙️ Settings ▸ AI Mentor**, pick the model from the list. See [Settings](#gs-settings).

> [!tip] Bigger models give better answers but are slower and need more graphics memory. If answers take a long time, choose a smaller model.

## The home screen {#gs-home}

The home screen shows every mode as a card. Click the **SS** logo at the top left to come back here from anywhere.

::: figure gs-home
shot: shell-home
caption: The home screen.
1 | #brand | The SS logo - returns to this screen
2 | .home-card[data-m=soc] | A mode card - click it to open the mode
3 | .home-card[data-m=soc] .tag | Status: Ready means the mode is complete
4 | .home-card[data-m=pentest] | A planned mode, marked "Coming soon"
5 | .home-foot | What every mode contains
:::

Each card shows the mode's icon, name, a one-line description and its status:

- **Ready** - the mode is complete and playable.
- **In development** - being built. You can't open it yet.
- **Coming soon** - planned for the future.

## The top bar {#gs-topbar}

The top bar is always visible, whatever you're doing. On narrower windows the buttons on the right show only their icons (📖 📊 ⚙️) to make room for every mode tab - hover over one to see its name.

::: figure gs-topbar
shot: shell-home
crop: #topbar
caption: The top bar.
1 | #brand | Home
2 | #modetabs .mtab[data-m=soc] | A mode tab
3 | #modetabs .mtab[data-m=pentest] | A planned mode (marked SOON)
4 | #tb-help | Help for the screen you're on
5 | #tb-manual | The full manual
6 | #tb-stats | Stats for every mode
7 | #tb-settings | Settings
8 | #tb-quit | Save and close
:::

| Button | What it does |
|---|---|
| **SS** logo | Goes to the home screen. |
| Mode tabs | Opens that mode. The current mode's tab is highlighted. Hover over a tab to see its description. |
| **❓ Help** | Opens this manual at the chapter for the screen you're on. Shortcut: **F1**. See [Using this manual in the game](#gs-manual). |
| **📖 Manual** | Opens this manual at the contents. |
| **📊 Stats** | Your progress in every mode, side by side. See [Stats](#gs-stats). |
| **⚙️ Settings** | The AI mentor, resetting a mode, and where saves live. See [Settings](#gs-settings). |
| **⏻** | Saves and closes the game. See [Starting and closing the game](#gs-start). |

Switching to another mode never loses work: each mode saves continuously, and when you come back it reopens where you were.

## How every mode is organised {#gs-modes}

Each mode has its own layout, but they share the same building blocks. Once you know them in one mode, you'll find your way in the others.

### Story

**Story** is a series of missions that goes from complete beginner to expert. Missions are grouped into chapters and unlock in order: finish one to open the next. Each mission starts with a briefing from a character, teaches what you need, and ends with a debrief. Most modes score missions with **stars** (one to three), and you can replay a finished mission to improve your score.

### Free Roam

**Free Roam** gives you endless randomly generated work: new alerts, tickets, cases or exercises every time. It has no timer. It keeps a **rating** that goes up when you do well and down when you struggle, and it picks harder work as your rating rises.

### Challenge

**Challenge** is where the timers are. Each mode has several challenge **tiers**. You start with tier 1, and a good enough grade unlocks the next one - each mode's section gives its exact rule. Challenges limit retries and the higher tiers turn off hints, so they show what you can do without help. Each tier keeps your best grade.

### Learn and Drills

**Learn** holds the lessons for the mode: plain-English explanations, tables, examples and, in most modes, a step-by-step guide for every story mission. **Drills** are short quick-fire practice rounds that don't need a mission or session.

### Hints, reveals and scoring

Most graded questions offer **hints** (each one costs a few points) and, outside Challenge, a **Reveal** that shows the answer for no points. Wrong attempts also cost a little. The aim is to make guessing worse than thinking, not to punish you for asking.

### XP and ranks

Finishing work earns **XP** in that mode. XP raises your **rank** in that mode, and adds to the combined total on the Stats page.

### Exam Prep is different

Exam Prep doesn't have Story, Free Roam or Challenge. Instead it has practice sets, a full mock exam, weak-spot review and PBQ practice, built around the real exam's objectives. See its own section.

### Mentor and notes

Every mode has its own **AI mentor**, a character who knows what's on your screen, and its own **notes**. See [The AI mentor](#gs-mentor) and [Notes](#gs-notes).

### Real tool mode

Packet Lab and Digital Forensics can hand their evidence to the real professional tools (Wireshark and Autopsy) so you can practise in them too. See [Real tools](#gs-realtools).

## The AI mentor {#gs-mentor}

Every mode has an AI mentor: a character who coaches you through what's on your screen. The SOC has a senior analyst, Incident Response has Marcus Bell from the outside response firm, Exam Prep has an exam coach, and so on. The mentor is given the details of the screen you're on each time you ask, so you can ask about "this alert" or "this question" without copying anything.

::: figure gs-mentor
shot: mentor
caption: The mentor panel (here in Incident Response).
1 | #mn-dot | Green: the AI is ready. Red: Ollama isn't running or no model is chosen
2 | #mn-model | Who you're talking to and which model is answering
3 | #mn-clear | Starts a new conversation
4 | .mentor-log | The conversation
5 | .mentor-quick | Quick questions - click to ask
6 | #mn-q | Type your own question
7 | #mn-send | Sends it
:::

How to use it:

1. Type a question in the box at the bottom and press **Ask**, or click one of the quick questions above the box.
2. The answer appears as it's written. Longer answers can take a few seconds - the panel shows "thinking… Ns" while it works.
3. Click **New chat** to clear the conversation and start fresh.

Things to know:

- Mentors are told **not to give you answers** to questions you haven't answered yet. They teach the method and point at the evidence instead. Once a question is answered, they'll happily explain it.
- During a **mock exam** in Exam Prep, the coach only gives general exam-technique tips.
- Each mode keeps its own conversation (the last 60 messages), so the SOC mentor never sees your Help Desk chats.
- If the AI is offline, the panel says so. Everything else in the game - lessons, guides, hints - still works.

> [!warn] AI mentors can be wrong. Treat what they say like advice from a colleague: useful, but check it against the lessons and your own evidence.

## Notes {#gs-notes}

Every mode has a notes panel for anything you want to keep: IPs, times, counts, things to check, questions for later. Notes save automatically as you type.

::: figure gs-notes
shot: notes
caption: The notes panel (here in Incident Response).
1 | #nt-page | Which notes page you're on
2 | #nt-new | Adds a new page
3 | #nt-text | Your notes - saved as you type
:::

- Each mode has its own notes. Inside a mode you can keep several **pages**: a `general` page, plus pages that open automatically for the mission or exercise you're in.
- **+ Page** adds a page. Names can use letters, numbers, `-` and `_`.
- "saving…" then "saved" appears while your notes are written to disk.
- Notes are plain text files in `save\<mode>\notes\` - you can open them in any text editor.
- Resetting a mode's progress never deletes its notes.

## Stats {#gs-stats}

**📊 Stats** shows your progress in every mode side by side. It only reads each mode's progress - it never changes anything.

::: figure gs-stats
shot: shell-stats
caption: The Stats page.
1 | .st-combined | Combined totals for the whole game
2 | .bars | XP earned in each mode
3 | .st-mode | One mode's details
:::

| Item | Meaning |
|---|---|
| Total XP | All XP from every mode added together. |
| Time training | Time spent working in the modes, added together. |
| Story items completed | Story missions (or exercises) finished, across every mode. |
| Accuracy | The share of graded answers you got right, across every mode. |
| Per-mode card | That mode's rank, XP, time, accuracy, story progress bar and extra details (for example drills done, challenge tiers unlocked, best scores). |

## Settings {#gs-settings}

**⚙️ Settings** has three parts.

::: figure gs-settings
shot: shell-settings
caption: The Settings page with Ollama running.
1 | #ai-box .dot | Ollama status
2 | #ai-model | The model every mentor uses
3 | #ai-think | Think harder
4 | #ai-warm | Load the model now
5 | #ai-unload | Unload the model
6 | .st-reset[data-m=campaign] | One mode's reset options
:::

### AI Mentor

| Control | What it does |
|---|---|
| Status | Shows whether Ollama is installed and running, and its version. If it isn't, there's a link to the setup guide. |
| **Model** | The AI model every mentor uses. The list shows each installed model and its size. Your choice is saved immediately. |
| **Think harder** | Makes the model reason more before answering. Answers are slower but more careful. |
| **Load it now** | Loads the model into memory in the background so your first question is answered quickly. |
| **Unload (free GPU memory)** | Removes the model from memory, for example before playing a game that needs your graphics card. It reloads automatically the next time you ask. |

### Progress

One row per mode, each with its own **Reset all … progress** button. There's no button that resets everything at once. Resetting erases that mode's progress - missions, XP, ratings, challenge grades and history. It **keeps** that mode's notes and files, and never touches any other mode. You type `RESET` to confirm, and it can't be undone.

Some modes have extra options in their row. The campaign has **Restart Act …**, which takes the campaign back to the start of the act you're in - see [Restarting an act](#campaign-restart-act).

### About

Reminds you where saves live. See [Saves and progress](#gs-saves).

## Saves and progress {#gs-saves}

The game saves continuously - there's no Save button. Everything is in the `save` folder inside the game folder:

| Path | What's in it |
|---|---|
| `save\settings.json` | Your settings: AI model, Think harder, last mode used, window size and position. |
| `save\<mode>\progress.json` | That mode's progress (one folder per mode, for example `save\soc\`). |
| `save\<mode>\notes\` | That mode's notes, one text file per page. |
| `save\<mode>\mentor.json` | That mode's mentor conversation (last 60 messages). |
| `save\<mode>\...` | Some modes keep extra files here, for example evidence images in `save\forensics\evidence\` and your CertMaster question bank in `save\examprep\`. |
| `save\browser-profile\` | The game window's own browser profile. Separate from your normal browser. |
| `save\app.log` | A log written when the game runs from the desktop shortcut. Useful if something goes wrong. |

To **back up** your progress, copy the `save` folder somewhere safe. To **restore**, close the game and copy it back.

> [!note] The `save` folder is never uploaded by `Push to GitHub.bat`. Your progress and your private CertMaster questions stay on your PC.

## Using this manual in the game {#gs-manual}

The manual is built into the game, and it's also a normal web page you can open on its own.

::: figure gs-help
shot: help-overlay
caption: The manual open inside the game.
1 | #mo-frame | The manual - the same one as Manual\index.html
2 | #mo-browser | Opens it in your normal web browser
3 | #mo-close | Closes it (or press Esc)
:::

- **❓ Help** (or **F1**) opens the manual at the chapter for the screen you're on. On the home screen that's [The home screen](#gs-home); inside a mode it's that mode's chapter for the page you have open.
- **📖 Manual** opens it at the contents.
- **Open in browser ↗** opens the same page in a separate window.
- **✕ Close** or **Esc** closes it. The game behind it hasn't changed.

Inside the manual:

- The **contents** on the left lists every section and chapter, and highlights where you are.
- **Search** (press **/**) looks through every chapter and the glossary. Use the arrow keys and **Enter**, or click a result. The word you searched for is highlighted on the page.
- Dashed-underlined words are terms from the [glossary](#glossary). Clicking one jumps to its definition, and **↩ Back to reading** brings you back to the exact place you left.
- After any jump, **↩ Back to where you were** appears at the top right. It remembers several jumps, so you can follow a chain of links and come all the way back.
- Click any picture to see it full size. The numbered markers match the list under the picture.
- At the end of every chapter there are links to the previous chapter, the start of the section, and the next chapter.

Outside the game, open `Manual\index.html` in Edge or Chrome. Everything works the same way, and you can print it.

## The self-test {#gs-selftest}

`selftest.bat` checks the whole game without opening it. Run it after any update.

1. Double-click `selftest.bat` in the game folder.
2. A console window shows each mode being checked, then this manual.
3. The last line should say **ALL PASSED**. If it says **PROBLEM(S) FOUND**, the lines above it say what failed.
4. Press any key to close the window.

What it checks:

- Every mode's missions, exercises and questions can be completed with the right answers, and wrong answers don't score.
- The manual: every link, every **❓ Help** target, every glossary link and every picture points at something that exists.

## Backing up to GitHub {#gs-github}

`Push to GitHub.bat` uploads the game's code and this manual to your repository at `github.com/gospygg/Security-Simulator`.

1. Make sure **Git** is installed (from git-scm.com). If it isn't, the script tells you and stops.
2. Double-click `Push to GitHub.bat`.
3. **The first time only**, it sets the folder up for Git and connects it to the repository. If Git doesn't know your name yet, it asks for your name and the e-mail address of your GitHub account.
4. It records all changes, fetches anything already on GitHub, and uploads. GitHub may ask you to sign in the first time.
5. Press any key to close the window when it finishes.

What is **never** uploaded (listed in the [[.gitignore]] file):

| Not uploaded | Why |
|---|---|
| `save\` | Your progress, notes, mentor chats and private CertMaster questions. |
| `ollama\` | The AI models - several GB each. |
| `apps\` | Wireshark and Autopsy installs. |
| `__pycache__\`, `*.pyc` | Python's temporary files. |

## Real tools: Wireshark and Autopsy {#gs-realtools}

Two modes can also use the real professional tools:

| Tool | Used by | What it does there |
|---|---|---|
| Wireshark | SOC ▸ Packet Lab | Opens the scenario's capture file in real Wireshark, and captures live traffic for the live-capture missions. |
| Autopsy | Digital Forensics | Opens the case's disk image in real Autopsy. |

Install them into the game's `apps` folder (for example `apps\Autopsy\bin\autopsy64.exe`) or anywhere else, then tell the mode where they are on its **Real tools** page. Each mode's section explains its Real tool options in detail. The game works fully without them - the built-in Wireshark-style and Autopsy-style screens cover every mission.

## Troubleshooting {#gs-trouble}

| Problem | Try this |
|---|---|
| Double-clicking `start.bat` flashes and closes | Python isn't installed, or is older than 3.9. Install Python from python.org and tick "Add python.exe to PATH". |
| "Python 3.9 or newer is required" | Install a newer Python. |
| The desktop shortcut does nothing | Run `Create Desktop Shortcut.bat` again. It needs `pyw.exe` or `pythonw.exe`, which come with Python. |
| The game opens in a normal browser tab instead of its own window | Edge or Chrome wasn't found. The game still works the same way. |
| The mentor says "AI is offline" | Start Ollama (or restart the game, which starts it for you), then check **⚙️ Settings ▸ AI Mentor**. |
| The mentor says "Pick a model in Settings" | Choose a model in **⚙️ Settings ▸ AI Mentor**. If the list is empty, download one - see [Setting up Ollama](#gs-ollama). |
| Mentor answers are very slow | Choose a smaller model, turn off **Think harder**, or use **Load it now** before you start. |
| A screen shows "Couldn't load …" | Run `selftest.bat` and note what it reports. The details are also in `save\app.log` when you use the desktop shortcut. |
| You want to start a mode over | **⚙️ Settings ▸ Progress ▸ Reset**. Notes and files are kept. |
| You want to move the game to another drive | Close it, move the whole `Security Simulator` folder, then run `Create Desktop Shortcut.bat` again. |

## Pentest (coming soon) {#pentest}

The 🎯 Pentest tab is a placeholder. It's planned as a future mode for penetration testing practice (the CompTIA PenTest+ side of the house: scoping, reconnaissance, exploitation and reporting), but nothing in it works yet, and it isn't part of the CySA+ material.

Clicking the tab shows a "coming soon" page. When the mode is built, it will get its own section in this manual, like the other modes.

> [!tip] For hands-on recon practice today, try the external recon lab in Exam Prep - see [Lab 1: Recon a partner's external servers](#examprep-lab-recon).

