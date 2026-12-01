# Getting Started {#gs}

This section covers everything that isn't one particular mode: installing and starting the game, the home screen and top bar, the AI mentor, notes, stats, settings, where your progress is saved, the self-test, backing up to GitHub, and what to do when something goes wrong. Read it once before you play; after that, use it as a reference.

## What Security Simulator is {#gs-about}

Security Simulator is a training game that runs entirely on your own PC. It teaches the day-to-day work of entry-level security and IT jobs by putting you in them: you work alerts in a SOC, write scripts against real log files, attack a practice web app, run a help desk, manage vulnerabilities, examine seized disk images, lead incident response, and prepare for the CompTIA CySA+ exam.

Every job is a separate **mode** with its own tab. Modes never share progress, files or chat history, so you can practice one without affecting another. Most of the game takes place at **Kestrel Logistics**, a fictional trucking and warehousing company on the Gulf Coast. Every company, person, IP address and domain in the game is made up.

| Mode | What you do |
|---|---|
| 🛡️ SOC Analyst | Triage alerts and investigate them in a Splunk-style SIEM, plus the Packet Lab (Wireshark-style) and Intel & Hunting add-ons |
| ⌨️ Script Lab | Write Python, Bash and PowerShell that is actually run against real log, CSV and JSON files |
| 🐍 Python Academy | Learn Python from zero, aimed at security scripting: lessons, exercises your code really runs, projects and endless drills |
| 🔐 AppSec | Test a deliberately vulnerable web application through an intercepting proxy |
| 🎧 Help Desk | Work tickets, Active Directory, Microsoft 365 and remote support for a healthcare client |
| 🩹 Vuln Management | Run a vulnerability management program: assets, scans, findings, remediation and reports |
| 🔍 Digital Forensics | Examine seized disk images in an Autopsy-style workspace |
| 🚨 Incident Response | Lead tabletop exercises through multi-day breaches |
| 📝 Exam Prep | Practice for CySA+ (CS0-004): practice sets, a full mock exam, weak-spot review, PBQs and hands-on labs |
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

The game window remembers its size and position, and whether it was maximized, and reopens the same way next time. It also reopens the mode you used last.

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

When the game starts Ollama itself and the game's own `ollama\models` folder has models in it, Ollama uses that folder, so the game and its models stay together. Otherwise (or if you start Ollama yourself first, for example from its tray icon) Ollama uses its normal model folder.

## Setting up Ollama {#gs-ollama}

You don't need Ollama: the [built-in AI](#gs-builtin-ai) does the same job from inside the game folder. Use Ollama if you already have it, or want a bigger model than the built-in sizes.

Ollama is a free program that runs AI models on your own PC. Nothing you type is sent to the internet.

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

## Right-click menus {#gs-rightclick}

Right-click only does something where there's something useful to do with what you clicked. Everywhere else it does nothing - the browser's own menu never appears.

| Where you right-click | What the menu offers |
|---|---|
| A text box or the code editor | Undo, Redo, Cut, Copy, Paste, Select all; with text or code selected, also **🧑‍🏫 Ask your mentor about this** |
| Selected text | **🧑‍🏫 Ask your mentor about this**; **Copy**; **Look up in the glossary**, when the text is a glossary term |
| A table row, cell, log line or block of code | **Copy row**, **Copy cell** or **Copy text** - handy for pasting evidence into your notes |
| A link to a website | **Copy link address** |
| A beat on the campaign map | **Play**, **Replay for practice** or **Read its debrief** |

**🧑‍🏫 Ask your mentor about this** sends the selected text straight to the current section's [mentor](#gs-mentor) as a question ("Can you explain this: …"). Selected code is sent as "explain this code, line by line". If the mentor is hidden, or the drawer is on Notes, it opens first. It's offered in every section, not on Home, Stats or Settings, which have no mentor.

Press **Esc** or click anywhere else to close a menu.

The first time you use **Paste** from the menu, the game asks to read your clipboard. Allow it once and it won't ask again. **Ctrl+V** always works.

> [!note] Security Simulator runs in a browser window without the browser around it, and behaves like a desktop app: the mouse's back and forward buttons and **Alt+←/→** do nothing, and browser shortcuts such as saving or printing the page are switched off. You move around with the game's own buttons.

## How every mode is organized {#gs-modes}

Each mode has its own layout, but they share the same building blocks. Once you know them in one mode, you'll find your way in the others.

### Story

**Story** is a series of missions that goes from complete beginner to expert. Missions are grouped into chapters and unlock in order: finish one to open the next. Each mission starts with a briefing from a character, teaches what you need, and ends with a debrief. Most modes score missions with **stars** (one to three), and you can replay a finished mission to improve your score.

Clicking a mission you've already finished asks what you want to do:

- **📄 Review last run** shows how your last run went without playing it again: the score and stars, the debrief, and every objective or question with how you did, the right answer and why (plus your answers, the ticket reviews or the after-action report, where the mode keeps them). Only the latest run of each mission is kept, and resetting the mode clears them.
- **↻ Play again** starts the mission from the beginning.

While a mission is running, the reading pages - Learn, the library, guides, cheat sheets and drills - show a **↩ Back to the mission** button at the bottom right. It takes you straight back to where you were working, so you can stop to read a lesson the briefing recommends and carry on.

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

Packet Lab and Digital Forensics can hand their evidence to the real professional tools (Wireshark and Autopsy) so you can practice in them too. See [Real tools](#gs-realtools). Every other tool in the game is a simulated copy of a real one, and the strip above it names it. See [Which tool am I using?](#gs-tools).

## Which tool am I using? {#gs-tools}

Every tool screen has a strip at the top that names the **real-world tool** it is, or copies, so you learn the names you'll hear on the job. A tab inside the tool is named too, for example **Burp Suite ▸ Repeater**.

::: figure gs-tools
shot: gs-tools
caption: The tool strip above AppSec's Proxy.
1 | .toolstrip .ts-n | The real tool's name, and the part of it you're in
2 | .toolstrip .ts-k | SIMULATED, REAL or NO TOOL
3 | .toolstrip .ts-i | What the tool is, who uses it, and how to get the real one
:::

| Label | Meaning |
|---|---|
| **SIMULATED** | A training copy built into the game: the same ideas, layout and names as the real tool, with nothing to install. |
| **REAL** | The real program running on your PC (Script Lab's languages, Python Academy's Python, the campaign's Python, and Wireshark or Autopsy in [Real tool mode](#gs-realtools)). |
| **NO TOOL** | Work that isn't done in a software tool, like a tabletop exercise or a written report. |

**ⓘ About this tool** explains what the tool does, how it's used on the job, and how to get the real one, often for free. It also lists each part of the tool and marks the one you're in.

| Mode | Screen | Real-world tool |
|---|---|---|
| SOC Analyst | Overview, Incident Review, Search, Investigations, Threat Intel, Change Calendar, Assets & Identities, Detections | Splunk Enterprise Security (a SIEM) |
| SOC Analyst | Decoder | CyberChef |
| SOC Analyst | Packet Lab | Wireshark (simulated, or the real one in Real tool mode) |
| SOC Analyst | Intel & Hunting ▸ Workbench / ATT&CK | Threat hunting workbench (SIEM + ATT&CK + YARA) / MITRE ATT&CK |
| SOC Analyst | Incident Drills | An EDR console, like Microsoft Defender for Endpoint or CrowdStrike Falcon |
| Script Lab | Workbench, Playground | Python 3, Git Bash and Windows PowerShell (real) |
| Python Academy | Lessons, Projects, Drills | Python 3 (real) |
| AppSec | Proxy | Burp Suite: Browser, Proxy (HTTP history, Intercept), Repeater, Intruder, Decoder, Scanner, Exploit server |
| Help Desk | Tickets | IT service desk ticketing (an ITSM tool), like ServiceNow or Jira Service Management |
| Help Desk | Directory (AD) | Active Directory Users and Computers (ADUC) |
| Help Desk | Microsoft 365 | Microsoft 365 admin center and Microsoft Entra admin center |
| Help Desk | Remote Support | A remote support tool, like Quick Assist, with the user's own Windows tools inside (Command Prompt, Task Manager, Services, Event Viewer...) |
| Help Desk | Admin | Microsoft Intune, Defender for Endpoint, DNS Manager, DHCP, Server Manager, Print Management |
| Vuln Management | Assets, Findings, Remediation, Intel, Reports | A vulnerability management platform, like Tenable or Qualys VMDR |
| Vuln Management | Scanner | Nessus |
| Digital Forensics | Case | Autopsy (simulated, or the real one in Real tool mode) |
| Incident Response | War Room | A tabletop exercise (no tool) |
| Exam Prep | Lab PBQs | An analyst workstation terminal (whois, nslookup, dig, ping, nmap), or Autopsy |
| Campaign | Each beat's desk | The tool of that desk: ticketing, Splunk, Wireshark, Python, Burp Suite Repeater, ADUC... |

## Tab completion in the code editors {#gs-complete}

The code editors in [Script Lab](#script) and [Python Academy](#academy) finish names for you, the way a terminal does.

| Key | What it does |
|---|---|
| **Tab** after the start of a name | One match: the name is filled in. Several: the part they share is filled in, and **Tab** again lists them |
| **↑ / ↓**, then **Tab** or **Enter** | Pick a name from the list. **Esc** closes it |
| **Ctrl+Space** | List the matching names at any time (every name, if you haven't typed anything) |
| **Tab** anywhere else | Indents, as before |

It only offers names **already in your code**: your variables, functions, the modules you imported and the names you've already used, plus the names in the Academy's gray box. PowerShell `$variables` complete too, and in PowerShell the case doesn't have to match. It never suggests keywords, library functions you haven't used, or anything from the answer.

## The AI mentor {#gs-mentor}

Every mode has a mentor: a character who coaches you through what's on your screen. The SOC has a senior analyst, Incident Response has Marcus Bell from the outside response firm, Exam Prep has an exam coach, and so on. Each time you ask, the mentor is told which page you're on, which mission or task is open, what it asks for and what you've done so far - so you can ask about "this alert", "this question" or "the next step" without copying anything.

::: figure gs-mentor
shot: mentor
caption: The mentor panel (here in Incident Response).
1 | #mn-dot | Green: ready to answer. Gray: loading. Red: not available
2 | #mn-model | Who you're talking to and what's answering (built-in AI, Ollama or the offline guide)
3 | #mn-save | **Save**: keeps this conversation in your notes
4 | #mn-clear | **New**: starts a new conversation
5 | .mentor-log | The conversation
6 | #mn-grip | Drag up or down to resize the question box
7 | .mentor-quick | Quick questions - click to ask
8 | #mn-q | Type anything
9 | #mn-send | Sends it
:::

While an answer is still being written, the conversation follows it as long as you're at the bottom. Scroll up to read the start and it stays where you put it; scroll back to the bottom to follow again.

How to use it:

1. Type in the box at the bottom and press **Ask** (or Enter), or click a quick question. Shift+Enter starts a new line.
2. The answer appears as it's written. While the mentor works, the panel shows what it's doing - "thinking…", "Checking the manual…", "Looking through your notes…".
3. Need more room to type? Drag the small bar above the quick questions up to make the question box taller, or down to shrink it. Double-click the bar to reset it. The size is remembered for every mentor.
4. Keep talking: the mentor follows the conversation, so "why?", "what about the other one?" and "next" work.
5. **Save** keeps the whole conversation in your notes. **New** clears it and starts fresh. Hover over the name at the top to see exactly what is answering.

### Who answers {#gs-mentor-brains}

There are three ways the mentor can answer. Pick one in **⚙️ Settings ▸ AI Mentor**.

| Choice | What it is | Good for |
|---|---|---|
| **Built-in AI** | A small AI model inside the game folder. Download it once from Settings; after that it works with the internet off. No Ollama, no account. See [The built-in AI](#gs-builtin-ai). | Most players. Real conversation on almost any PC. |
| **Ollama** | A model you've installed in Ollama. See [Setting up Ollama](#gs-ollama). | Players who already use Ollama or want a bigger model. |
| **Offline guide** | No AI model - built-in rules and the game's own manual, glossary and lessons. Instant, and works on any PC. | PCs that can't run a model, or if you'd rather not use AI. |

The offline guide also steps in on its own if the AI model can't answer (for example, it failed to load), and says so under its answer. What it can do:

- tell you where you are and what the open task asks for ("what's the mission?"),
- walk you through the task one step at a time ("how do I start", "next", and "show me" if you're stuck after trying),
- explain terms from the glossary and manual ("what is kerberoasting", then "why does it matter?"),
- run every library command below.

It can't hold an open-ended conversation or answer questions the game doesn't cover - that's what the AI is for.

### How the mentor teaches {#gs-mentor-teaching}

- Ask how to solve something and the mentor **teaches the process one step at a time**: the overall approach, then the first step and what to look for. Try it, tell it what you see, and it gives the next step.
- It gives the full answer only when you've tried and are still stuck, or ask plainly - and **never** on graded work: campaign checkpoints, mock exams and timed challenges. There it explains concepts only.
- Once a question is answered, it will happily explain why the answer is right.
- It can answer anything - cybersecurity, IT, CySA+ study, or something else entirely - in its character's voice.
- Each mode keeps its own conversation (the last 60 messages) and its own notes, so the SOC mentor never sees your Help Desk chats.
- Mentors never go online. For things that change (new CVEs, recent news, current versions) they say their knowledge may be out of date.

> [!warn] Mentors can be wrong, and small models more often than big ones. Treat what they say like advice from a colleague: useful, but check it against the lessons and your own evidence.

### Saving to your notes {#gs-mentor-library}

The mentor can write to your notes, read them back and add to them. Just ask in plain words:

| Say something like | What happens |
|---|---|
| "Save that as a note" | The mentor's last answer becomes a page on the **Notes** shelf. |
| "Keep this script - call it parse auth log" | Saved on the **Scripts** shelf. |
| "Save that search as a formula" | Saved on the **Formulas & queries** shelf (SPL searches, filters, calculations). |
| "Write that up as a process" | Saved on the **Processes & checklists** shelf, as numbered steps. |
| "Add to my nmap notes: -sS is a SYN scan" | Added to the end of an existing page, with the date. |
| "Save this chat" | The whole conversation goes on the **Saved chats** shelf. |
| "Show my notes" / "list my scripts" | Lists what's saved. |
| "Read my notes on kerberoasting" | Shows the page and uses it in the answer. |
| "What did I save about VPN logs?" | Searches every page, your own included. |

The mentor only saves or changes pages when you ask. Under its answer it says what it saved and where (for example *📝 Saved "Count failed logons per IP" to Scripts*). Everything appears in the [Notes](#gs-notes) panel straight away, where you can read, edit or delete it.

## The built-in AI {#gs-builtin-ai}

The built-in AI is a small AI model that runs inside the game folder: no Ollama, no account, nothing to install. It's downloaded once from its official sources, and after that it works with the internet switched off.

To set it up:

1. Open **⚙️ Settings ▸ AI Mentor**.
2. Under **Built-in AI**, click **Download** next to the size marked **best for this PC** (the game picks it from your PC's memory).
3. Confirm. You can keep playing while it downloads; a progress bar shows how far it's got. **Pause** stops it, and **Download** again carries on from where it stopped.
4. When it's done, the game switches the mentor to **Built-in AI** and loads it. The dot in the mentor panel turns green when it's ready.

| Size | Download | Memory needed | Notes |
|---|---|---|---|
| **Standard** - Qwen3 4B | 2.5 GB | 8 GB+ | Recommended. Better conversation, follow-ups, logs and scripts. |
| **Light** - Qwen3 1.7B | 1.1 GB | 4 GB+ | For older or low-memory PCs. Quick, good at terms and steps, weaker on long tricky questions. |

Things to know:

- What's downloaded: the model file (one GGUF file, from Hugging Face) and llama.cpp, the free program that runs it (from GitHub, about 60 MB). Both are open source. Every file is checked against its published SHA-256 fingerprint before it's used; a file that doesn't match is deleted.
- If both sizes are downloaded, the game uses the one that suits the PC's memory until you pick one with **Use this**. So a copy of the game folder you share with both sizes in it picks the right one on each PC.
- Everything goes in the game's `apps\mentor` folder. **Remove** deletes a size; removing the last one deletes the folder.
- It uses your graphics card if it can, and your processor if not. On a processor, answers take longer - try **Light** if they're too slow.
- It starts with the game, in the background, and stops when you close the game. **Load it now** and **Unload (free memory)** are in Settings.
- It only listens on your own PC (127.0.0.1), and no window pops up while it runs.
- If it won't start, Settings shows why, and `apps\mentor\server.log` has the details. Meanwhile the offline guide answers.

## Notes {#gs-notes}

Every mode has a notes panel for anything you want to keep: IPs, times, counts, things to check, questions for later - plus everything the mentor saves for you. Notes save automatically as you type.

::: figure gs-notes
shot: notes
caption: The notes panel (here in Incident Response).
1 | #nt-page | Which page you're on - your own pages first, then the mentor's shelves
2 | #nt-new | Adds a new page of your own
3 | #nt-text | The page - saved as you type
:::

- Each mode has its own notes. Inside a mode you can keep several **pages**: a `general` page, plus pages that open automatically for the mission or exercise you're in.
- **+ Page** adds a page. Names can use letters, numbers, `-` and `_`.
- The page list is grouped: **My pages** (yours), then the mentor's shelves - **Notes**, **Saved chats**, **Scripts**, **Formulas & queries** and **Processes & checklists** - each page listed by its title. See [Saving to your notes](#gs-mentor-library).
- Shelf pages can be edited like your own. **Delete** removes the open shelf page.
- The mentor can read every page, your own included, and add to them when you ask.
- "saving…" then "saved" appears while your notes are written to disk.
- Notes are plain Markdown files in `save\<mode>\notes\` (shelves are sub-folders) - you can open them in any text editor.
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

**⚙️ Settings** has four parts.

::: figure gs-settings
shot: shell-settings
caption: The Settings page with the built-in AI installed.
1 | .mt-who | Who answers: built-in AI, Ollama or the offline guide
2 | .mt-size.rec | The size that suits this PC, with its download and remove buttons
3 | #mt-load | Load the built-in AI now
4 | #mt-stop | Unload it
5 | .st-reset[data-m=campaign] | One mode's reset options
:::

### AI Mentor

| Control | What it does |
|---|---|
| **Who answers** | **Built-in AI**, **Ollama** or **Offline guide only**. A choice is grayed out until it's ready (downloaded, or Ollama running with a model picked). See [Who answers](#gs-mentor-brains). |
| **Built-in AI** and **Ollama** headings | Click a heading (or its ▸ arrow) to fold that part away or open it. Each heading shows at a glance whether its model is loaded: a green dot means loaded and ready. |
| **Built-in AI ▸ Download** | Downloads that size of the built-in AI, with a progress bar. **Pause** stops it; **Download** resumes. See [The built-in AI](#gs-builtin-ai). |
| **Use this** / **Remove** | Switches the built-in AI to another downloaded size, or deletes one. |
| Status line | Whether the built-in AI is running, loading, or failed (with the reason). "(on the processor)" means it couldn't use the graphics card. |
| **Load it now** / **Unload (free memory)** | Loads the model in the background so your first question is quick, or frees its memory - for example before playing a game. It reloads by itself next time you ask. |
| **Ollama ▸ status line** | Green dot: the chosen model is loaded in memory and ready. No dot: it isn't loaded yet - it loads when you ask, or press **Load it now** (the line shows "Loading…" until it's in). |
| **Ollama ▸ Model** | The Ollama model the mentors use, when Ollama answers. |
| **Ollama ▸ Think harder** | Makes an Ollama model reason more before answering. Slower but more careful. |
| **Ollama ▸ Load it now / Unload** | The same, for the Ollama model. |

### Progress

One row per mode, each with its own **Reset all … progress** button. There's no button that resets everything at once. Resetting erases that mode's progress - missions, XP, ratings, challenge grades and history. It **keeps** that mode's notes and files, and never touches any other mode. You type `RESET` to confirm, and it can't be undone.

Some modes have extra options in their row. The campaign has **Restart Act …**, which takes the campaign back to the start of the act you're in - see [Restarting an act](#campaign-restart-act).

### Themes

Every section of the game has its own color theme: the home, stats and settings screens, and each mode. The Themes panel is on the right of Settings:

1. **Pick a section** from the row of section buttons at the top. Each button has a stripe in that section's current accent color. The one you picked is highlighted, and the preview below switches to it.
2. **Choose its theme** from the list under the buttons: **Default** (the section's own), the other sections' themes, and more - 26 in all. The strip next to the list shows the theme's colors.
3. Or click **🎨 Customize…** for a color picker: background, panels, borders, text, quiet text, two accents, and the good, warning and danger colors. **Start from** fills the pickers from any theme, and the preview shows the result as you go. **Use these colors** saves them as that section's **Custom colors**.

Changes apply straight away and are saved with your settings. Choosing **Default** puts a section back to its own look.

**The preview** under the theme list is the real section, shrunk to fit. Picking a theme, or changing colors in **🎨 Customize…**, shows in it immediately, so you can try themes without leaving Settings. The preview is only for looking: you can't click anything in it. On a narrow window the Themes panel moves below the other settings.

### About

Reminds you where saves live. See [Saves and progress](#gs-saves).

## Saves and progress {#gs-saves}

The game saves continuously - there's no Save button. Everything is in the `save` folder inside the game folder:

| Path | What's in it |
|---|---|
| `save\settings.json` | Your settings: who answers, the built-in AI size, the Ollama model, Think harder, themes, last mode used, window size and position. |
| `save\<mode>\progress.json` | That mode's progress (one folder per mode, for example `save\soc\`). |
| `save\<mode>\notes\` | That mode's notes, one Markdown file per page. The mentor's shelves are sub-folders: `notes`, `chats`, `scripts`, `formulas`, `processes`. |
| `save\<mode>\mentor.json` | That mode's mentor conversation (last 60 messages). |
| `save\<mode>\...` | Some modes keep extra files here, for example evidence images in `save\forensics\evidence\` and your CertMaster question bank in `save\examprep\`. |
| `save\browser-profile\` | The game window's own browser profile. Separate from your normal browser. |
| `apps\mentor\` | The built-in AI, if you downloaded it: the model, llama.cpp and `server.log`. Not in `save` - resetting never touches it. |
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

Two modes can also use the real professional tools. They're **optional**: the built-in Wireshark-style and Autopsy-style screens cover every mission, so you only need them to practice in the real programs.

| Tool | Used by | What it does there |
|---|---|---|
| Wireshark | SOC ▸ Packet Lab | Opens the scenario's capture file in real Wireshark, and captures live traffic for the live-capture missions. |
| Autopsy | Digital Forensics | Opens the case's evidence in real Autopsy. |

**You don't need to tell the game where they are.** It looks in this order and uses the first one it finds:

1. a path you saved on the mode's **Real tools** page;
2. the game's own `apps` folder (`apps\Wireshark\Wireshark.exe`, `apps\Autopsy\bin\autopsy64.exe`);
3. the normal Windows install folders: `C:\Program Files\Wireshark\Wireshark.exe`, and `C:\Program Files\Autopsy-`*version*`\bin\autopsy64.exe` (the newest version, if there are several).

The **Real tools** page (SOC ▸ Packet Lab ▸ 🦈 Real tools, and Digital Forensics ▸ 🧰 Real tools) shows **✔ found** and where, or **✘ not found** with these same install steps.

If you try something that needs one of them - **Open in Wireshark**, **🧰 Autopsy**, ticking **Real tool mode**, or the Live Wire capture mission - before it's installed, the game stops and tells you, with a **📖 Show me how to install it** button that opens the steps below. **Not now** cancels that one action; the rest of the game carries on as normal.

### Installing Wireshark {#gs-realtools-wireshark}

1. In your web browser, go to **wireshark.org/download.html** and download the **Windows x64 Installer**.
2. Run it. Click **Yes** if Windows asks for permission, then **Next** through the steps. Keep the install folder as it is (`C:\Program Files\Wireshark`).
3. When it offers to install **Npcap**, leave it ticked. Live capture needs it. In Npcap's own installer, tick **Support loopback traffic** - the Live Wire mission captures traffic on your own PC.
4. Click **Finish**. Back in the game, open **SOC ▸ Packet Lab ▸ 🦈 Real tools** and press **Check again**. It should say **✔ found in its normal install folder**.

### Installing Autopsy {#gs-realtools-autopsy}

1. In your web browser, go to **autopsy.com/download** and download the **64-bit MSI Installer**.
2. Run it. Click **Yes** if Windows asks for permission, then **Next** through the steps until **Finish**. Keep the install folder as it is (`C:\Program Files\Autopsy-`*version*). Autopsy needs about 2 GB on the C: drive and works best with 16 GB of memory.
3. Start Autopsy once from the Start menu and close it, so it finishes setting itself up.
4. Back in the game, open **Digital Forensics ▸ 🧰 Real tools** and press **Check again**. It should say **✔ found in its normal install folder**.

### Already installed somewhere else?

If you installed either program in a different folder, paste the full path to `Wireshark.exe` or `autopsy64.exe` into the box on the **Real tools** page and click **Save**. **Find it automatically** clears your saved path and goes back to looking in the places above.

Each mode's section explains its Real tool options in detail.

## Troubleshooting {#gs-trouble}

| Problem | Try this |
|---|---|
| Double-clicking `start.bat` flashes and closes | Python isn't installed, or is older than 3.9. Install Python from python.org and tick "Add python.exe to PATH". |
| "Python 3.9 or newer is required" | Install a newer Python. |
| The desktop shortcut does nothing | Run `Create Desktop Shortcut.bat` again. It needs `pyw.exe` or `pythonw.exe`, which come with Python. |
| The game opens in a normal browser tab instead of its own window | Edge or Chrome wasn't found. The game still works the same way. |
| The mentor says "offline guide" and can't hold a conversation | No AI model is set up. Download the [built-in AI](#gs-builtin-ai) in **⚙️ Settings ▸ AI Mentor**, or set up [Ollama](#gs-ollama). |
| The mentor shows "(not ready)" with Ollama | Start Ollama (or restart the game, which starts it for you), and pick a model in **⚙️ Settings ▸ AI Mentor**. |
| The built-in AI says it failed to start | **⚙️ Settings ▸ AI Mentor** shows why, and `apps\mentor\server.log` has the details. Try the **Light** size. |
| Mentor answers are very slow | Use the **Light** built-in size or a smaller Ollama model, turn off **Think harder**, or press **Load it now** before you start. |
| **Real tool** buttons say Wireshark or Autopsy wasn't found | Install them as shown in [Real tools](#gs-realtools), then press **Check again** on the mode's **Real tools** page. |
| A screen shows "Couldn't load …" | Run `selftest.bat` and note what it reports. The details are also in `save\app.log` when you use the desktop shortcut. |
| You want to start a mode over | **⚙️ Settings ▸ Progress ▸ Reset**. Notes and files are kept. |
| You want to move the game to another drive | Close it, move the whole `Security Simulator` folder, then run `Create Desktop Shortcut.bat` again. |

## Pentest (coming soon) {#pentest}

The 🎯 Pentest tab is a placeholder. It's planned as a future mode for penetration testing practice (the CompTIA PenTest+ side of the house: scoping, reconnaissance, exploitation and reporting), but nothing in it works yet, and it isn't part of the CySA+ material.

Clicking the tab shows a "coming soon" page. When the mode is built, it will get its own section in this manual, like the other modes.

> [!tip] For hands-on recon practice today, try the external recon lab in Exam Prep - see [Lab 1: Recon a partner's external servers](#examprep-lab-recon).

