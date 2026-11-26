# Exam Prep {#examprep}

Exam Prep is where you practise for the real **CompTIA CySA+** exam, CS0-004. Every other mode teaches the job by doing it. This one tests you on it the way CompTIA will: multiple-choice questions, performance-based questions (PBQs), hands-on labs and a full timed mock exam.

| Page | What it's for |
|---|---|
| 🏠 Readiness | How ready you are, objective by objective, at a glance |
| 🎯 Practice sets | Build a set of 10, 25 or 50 questions on the objectives you choose |
| ⏱ Mock exam | The full 85-item, 165-minute exam under exam conditions |
| 🔁 Weak spots | Questions you got wrong come back until they stick |
| 🧩 PBQ practice | The performance-based questions and the two labs, one at a time |
| 📈 History | Every set and mock exam you've finished |

The line along the top of every page is a reminder of the exam's shape: up to 85 questions, 165 minutes, and a pass mark of 750 on a scale of 100 to 900.

> [!note] Exam Prep is the only mode that leaves Kestrel Logistics' working day behind. Its scenarios are still set at Kestrel (and its partners), but the questions are written to the exam's objectives, not to a shift.

## Where the questions come from {#examprep-bank}

Exam Prep draws on two pools of multiple-choice questions:

| Pool | What it is | Where it lives |
|---|---|---|
| CertMaster | The questions from your CompTIA CertMaster course (lesson reviews, module quizzes, checkpoint reviews and the practice exam), imported from your D340 study notes | Only on your PC, in `save\examprep\certmaster_bank.json` |
| Game | Questions written for Security Simulator, covering the same objectives | Built into the game |

CertMaster questions come in two kinds, and Exam Prep keeps them apart:

- **Exam-coded** questions have a Support ID such as `q_cs0_004_2_3_001`. They're written like the real exam: several answers look right, and you have to pick the *best* one. These are the better test of readiness.
- **Lesson** questions have a topic-named ID such as `q_cyber_deception_05`. They check that you read the lesson and are usually easier.

> [!warn] The CertMaster bank is CompTIA's material, for your own study. It stays on your PC: the `save` folder is never pushed to GitHub, and none of the pictures in this manual show its questions.

The bank card on the Readiness page shows how many questions you have of each kind. If the bank is missing (on a fresh copy of the game, for example), Exam Prep still works with the game's own questions.

## Readiness {#examprep-home}

The Readiness page is Exam Prep's home. Each tile is one of the 15 exam objectives, grouped under the exam's four domains with their weights.

::: figure examprep-home
shot: examprep-home
caption: The Readiness page: one tile per exam objective.
1 | .hero-btns | Start a mock exam, a practice set or a weak-spot review
2 | .rt >> nth=0 | An objective tile - click it to practise just that objective
3 | .rt.t-none >> nth=0 | Grey: not practised yet
4 | .ep-grid .card >> nth=0 | Your question bank
5 | .ep-grid .card >> nth=1 | Your most recent results
:::

| Tile colour | Score |
|---|---|
| Green | 85% or more |
| Light green | 70-84% |
| Amber | 50-69% |
| Red | Under 50% |
| Grey | Not practised yet |

Under each score, the tile shows what it's made of: **MCQ** (your multiple-choice answers) and **PBQ** (your PBQ and lab results) for that objective.

Aim for green across the board before you book the exam. A red or amber tile is a good place to start a practice set: click the tile, and the [practice set builder](#examprep-practice) opens with only that objective ticked.

### How readiness is scored {#examprep-readiness}

- **Multiple choice:** your last three answers on each question you've seen for that objective. Old mistakes you've since fixed stop counting against you.
- **PBQs and labs:** your most recent score on each PBQ for that objective.
- The tile's score is the average of the two parts when you have both.

Readiness only counts what you've answered. An objective you've barely touched can look green after two lucky answers, so check how many questions sit behind a score before you trust it.

The objectives, with their weights on the exam:

| Domain | Weight | Objectives |
|---|---|---|
| 1.0 Security Operations | 34% | 1.1 architecture · 1.2 indicators of malicious activity · 1.3 tools · 1.4 threat intelligence and hunting · 1.5 efficiency and process improvement · 1.6 AI in security operations |
| 2.0 Vulnerability Management | 26% | 2.1 scanning methods · 2.2 analysing assessment output · 2.3 prioritising and mitigating · 2.4 controls, risks and vulnerability management |
| 3.0 Incident Response and Management | 24% | 3.1 attack frameworks · 3.2 the incident response process · 3.3 incident response techniques |
| 4.0 Reporting and Communication | 16% | 4.1 vulnerability management reporting · 4.2 security operations and incident response reporting |

## Practice sets {#examprep-practice}

A practice set is a batch of multiple-choice questions on the objectives you pick.

::: figure examprep-practice
shot: examprep-practice
caption: The practice set builder.
1 | .builder .card >> nth=0 | Objectives - tick a domain to tick all its objectives
2 | #pb-n | How many questions
3 | #pb-pool | Which questions
4 | #pb-fb | When you see the answers
5 | #pb-go | Start
:::

| Setting | Choices |
|---|---|
| Objectives | Any mix. The number beside each one is how many questions are available for it. **All** and **None** tick or clear them all. |
| Size | 10, 25 or 50 questions |
| Pool | **Exam-coded CertMaster only** (the hardest), **All CertMaster**, **CertMaster + game questions** (the default) or **Game questions only** |
| Feedback | **After each question** (you check each answer as you go) or **At the end** (like the exam) |
| Timed | Optional. Gives you exam pace: 165 minutes for 85 questions, about 1 minute 56 seconds a question. |

Questions you haven't seen come up first, then ones you got wrong, then the ones you've got right least often. So repeated sets keep moving through the bank instead of showing you the same questions.

### Answering questions {#examprep-set}

Practice sets, weak-spot reviews and the mock exam all use the same question screen.

- Click an answer, or tick the boxes when the question says "Select two" (or three).
- With feedback after each question, press **Check answer**. You'll see whether you were right, the explanation for every option, and the course lessons it relates to.
- **⚐ Flag for review** marks a question to come back to. Flagged questions show 🚩.
- **◀ Previous** and **Next ▶** move one question at a time. The dots along the bottom jump straight to a question: filled dots are answered, and in a practice set with feedback after each question, green and red show right and wrong.
- **☰ Review all** shows every question as a grid, with the unanswered and flagged ones marked. Click a number to go to it.
- **Finish** (or **End exam** in the mock exam) opens the same grid with a button to submit. Unanswered questions count as wrong, and you're asked to confirm if there are any.

Your answers save as you go, so you can leave Exam Prep, or close the game, and pick up where you left off.

> [!tip] On the real exam, every option often sounds possible. Read the question again and look for the word that decides it: *first*, *best*, *most likely*, *least*. Then rule out the distractors until one option is left.

## Mock exam {#examprep-mock}

The mock exam is a full dress rehearsal for CS0-004.

- **85 items.** The 7 performance-based items come first: **2 labs and 5 PBQs**, in the order lab, PBQ, lab, then the other four PBQs. Then 78 multiple-choice questions.
- **165 minutes on one clock.** It turns amber with 15 minutes left and red with 5. At 0:00 the exam submits itself, like the real one.
- **Weighted like the exam:** the multiple-choice questions are split across the four domains by their exam weights (34%, 26%, 24% and 16%).
- **About a third of the multiple-choice questions are exam-coded** CertMaster questions where you have them. The rest come from the lesson pool. Tick **Also include the game's own questions** to mix those in too.
- **No feedback until the end.** Flag questions and come back to them.
- **You can't step out.** While a mock exam is running, the other Exam Prep pages are locked. You can still switch to another mode and come back, and the clock keeps running.

At the end you get an **estimated scaled score** on the 100-900 scale, worked out as 100 plus 800 times your score. In the overall score, each PBQ or lab counts as much as three multiple-choice questions.

> [!warn] CompTIA doesn't publish how raw scores turn into scaled scores, or how much each PBQ is worth. Treat the estimate as a guide, not a promise. Scoring comfortably above 750 is a safer sign than just scraping past it.

Previous mock exams are listed under the start button, with your percentage, estimated scaled score and time taken.

### During the mock exam {#examprep-mock-run}

::: figure examprep-mock-run
shot: examprep-mock-run
caption: A mock exam in progress, on one of the performance-based items.
1 | .xtop .qno | Where you are in the exam
2 | #x-flag | Flag this item for review
3 | #x-clock | Time left
4 | #x-nav | See every item at once
5 | .ep-dots | Jump to any item
:::

PBQs and labs inside the mock exam work just like they do in [PBQ practice](#examprep-pbq-run), except that there's no Submit button: your answers save as you work, and everything is graded when you submit the exam. In **☰ Review all**, performance-based items are marked **PBQ** or **LAB** under their numbers.

> [!tip] Labs take the longest. On the real exam, many people skip the performance-based items at first, answer the multiple-choice questions, and come back with the time that's left. Flag each PBQ and lab as you pass it so it's easy to find again.

## Weak spots {#examprep-weak}

Weak spots is your review queue. It uses **spaced repetition**: each question you get right waits longer before it comes back.

- A question you get **wrong** joins the queue straight away.
- When you get it **right**, it comes back after 1 day, then 3, 7, 14 and finally 30 days. Get it wrong at any point and it starts again.
- CertMaster questions you **missed in the course** (including on the practice exam) start in the queue, even if you've never seen them in Exam Prep.

The page shows how many questions are due. **Review now** starts a set of up to 20 of them, with feedback after each question.

> [!tip] A few minutes of Weak spots every day does more than one long session a week. That's how spaced repetition works: the reviews are timed for just before you'd forget.

## PBQ practice {#examprep-pbq}

Performance-based questions are the hands-on part of the exam. Instead of picking A, B, C or D, you drag items into place, read a log or a capture, fill in a form or type a command. PBQ practice lets you work them one at a time, as often as you like.

::: figure examprep-pbq
shot: examprep-pbq
caption: PBQ practice: every PBQ and lab, grouped by domain.
1 | .pbq-it >> nth=0 | A PBQ - its objective, title and suggested time
2 | .pbq-it:has(.ep-lab) >> nth=0 | A lab
3 | .pbq-it .pbest.good >> nth=0 | Your best score and number of tries
:::

There are 22 performance-based items, at least one for every objective. Twenty are PBQs and two are [labs](#examprep-lab), marked **LAB**. Each run shuffles the options and tiles, and several of them generate new data every time, so you can't just memorise the answers.

Aim for 80% or better on each one.

### Working a PBQ {#examprep-pbq-run}

::: figure examprep-pbq-run
shot: examprep-pbq-run
caption: A PBQ: the scenario and instructions, the answer fields and the tile tray.
1 | .run-top .clock | Suggested time - the clock turns amber when you go over
2 | #rn-scen | Read the scenario again
3 | .slot.full >> nth=0 | A tile dropped into place
4 | .tray | Tiles still to place
5 | #rn-submit | Submit for marking
:::

| Answer type | How it works | Points |
|---|---|---|
| Dropdown | Pick one option | 1 |
| Write-in | Type the answer, often a command or a value. Spacing and capitals usually don't matter. | 1 |
| Checkboxes | Tick every box that applies | 1 per box, ticked or left clear correctly |
| Tile slot | Drag one tile onto it, or click a tile and then click the slot | 1 |
| Tile bucket | Takes several tiles, in any order | 1 per correct tile |

Some tiles aren't used, so don't try to place them all. To take a tile back, drag it to the tray or click it.

- **Reset** clears all your answers on this PBQ.
- **Leave** abandons it. Nothing is saved.
- **Submit** marks it. You see "You got X out of Y correct", a ✔ or ✖ on every answer, the right answer where you missed it, and why. **Try again** starts a fresh copy.

Your answers save as you go, so a PBQ in progress survives leaving the mode. **Back to the PBQ** in the top bar returns to it from any other Exam Prep page.

## Labs {#examprep-lab}

A lab is a performance-based question with a working tool in it. Instead of reading an exhibit, you use a simulated program, find things out for yourself, and then answer questions from what you found. CompTIA's CS0-004 practice exam includes two labs like this, so Exam Prep has two as well.

::: figure examprep-lab-recon
shot: examprep-lab-recon
caption: A lab: the tool on the left, the tasks and questions on the right.
1 | #labpane | The lab's tool - here, a console
2 | .scen | The scenario
3 | .frow.auto | Filled in by the lab from what you did
4 | .frow:has([data-f=q2]) | A question you answer yourself
:::

How labs work:

- **The tool is on the left** and the tasks and questions are on the right. Read the instructions bar at the top: it lists the steps in order.
- **Some answers are recorded, not typed.** Rows marked 🔒 are filled in by the lab from what you actually did: the scan command you ran, or the case name you entered. They're marked like any other answer, so doing the steps correctly earns points, not just answering the questions.
- **Each lab is a new investigation every time**, with different names, addresses, files and answers.
- **After you submit**, the tool is still there to look through (read-only) while you go over the marks.

> [!note] **Labs or PBQs on the real exam?** CompTIA describes CS0-004's hands-on items as performance-based questions. Its own practice exam, though, included two full labs. The two are the same skill: working from evidence. So Exam Prep trains both, and the mock exam always includes both labs.

### Lab 1: Recon a partner's external servers {#examprep-lab-recon}

**Objective 2.1.** Kestrel is about to connect to a partner company. Before anything is approved, you check the partner's internet-facing servers for vulnerable open ports. The partner has agreed to the scan.

The steps:

1. Use **WHOIS** to look up the partner's domain registration and find its name servers.
2. Use **nslookup** to find the address of the partner's web server.
3. Run **Nmap** against the whole /24 network that address is in, scanning the 50 most common ports: `nmap --top-ports 50 <network>.0/24`.
4. Answer the questions from what the console showed you.

| Command | What it does here |
|---|---|
| `whois <domain>` | The domain's registration record, including its name servers |
| `nslookup <name>` | The name's address. Add `-type=ns` or `-type=mx` for name servers or mail servers. Give it an IP address for a reverse lookup. |
| `dig`, `host` | The same DNS lookups, in different formats |
| `ping <host>` | Is it reachable? |
| `nmap` | Port scanning. Supports `-sS`, `-sT`, `-sV` (versions), `-sn` (hosts only), `-Pn`, `-F` (top 100), `-p` (ports, `-p-` for all), `--top-ports N`, `-T0` to `-T5`, `-v` and `--open` |
| `help`, `clear`, `history` | What they say. **↑** and **↓** step through earlier commands. |

> [!tip] The lab records the **last** Nmap command you run. If you experiment with other scans, run the instructed scan again at the end.

Things this lab checks that the exam likes to ask about:

- A **top-50 scan** only looks at the 50 most common ports. A host can look empty and still be running something on an unusual port. The fix is a wider scan, such as `-p-` for all 65,535 ports.
- Which exposed services are the real risk: cleartext logins (Telnet, FTP), remote desktop (RDP) and file sharing (SMB) shouldn't face the internet.
- How to classify the scan you ran: an active scan (it sends probes), from outside the partner's network (external), without logging in (unauthenticated).

### Lab 2: Analyse a disk image with Autopsy {#examprep-lab-autopsy}

**Objective 3.3.** A Kestrel warehouse supervisor is suspected of selling customer shipment manifests. You have a forensic image of their workstation, and you analyse it in an Autopsy-style browser.

::: figure examprep-lab-autopsy
shot: examprep-lab-autopsy
caption: The Autopsy lab with a case open.
1 | .ap-tools | New Case, Add Data Source, Close Case
2 | #ap-tree | The tree: Data Sources, Views and Results
3 | #ap-table | What's in the selected item
4 | #ap-view | The content viewer for the selected file
:::

**Set up the case exactly as the instructions say.** Every setting is recorded and marked:

1. **📁 New Case.** Enter the case name (no spaces), the base directory, then **Next**. Enter the case number and your name as examiner, then **Finish**.
2. **Add Data Source** opens by itself. Choose **Disk Image or VM File**, then browse to the image (or type its path).
3. **Configure Ingest.** Every module starts ticked, just like in Autopsy. Click **Deselect All**, then tick only the five modules the instructions list.
4. Wait for ingest to finish, then click **Finish**.

The ingest modules matter. A result only appears if the module that finds it was run:

| Module | What it adds |
|---|---|
| File Type Identification | Views → File Types |
| Recent Activity | Web history, searches, downloads, bookmarks, recent documents and installed programs, under Results → Extracted Content |
| EXIF Parser | Results → Extracted Content → EXIF Metadata (camera, date taken, GPS) |
| Keyword Search | Results → Keyword Hits (e-mail addresses, URLs, phone numbers) |
| Hash Lookup | Results → Hashset Hits |

Then work through the tree:

| Where | What you find there |
|---|---|
| Data Sources → the image → vol2 → Users | One folder per user profile |
| Views → File Types → By Extension | Files grouped by type, with counts |
| Views → File Size | The biggest files: 50-200 MB, 200 MB-1 GB and 1 GB+ |
| Results → Extracted Content | What the suspect did on the web, and photo metadata |
| Results → Keyword Hits | Addresses and links found anywhere on the disk |

Click a folder or a result in the tree to list it in the table. Click a file in the table to see it below on the **Text**, **Hex**, **Application** (pictures) or **File Metadata** tab. Click ▸ or ▾ to open or close a branch without selecting it.

> [!tip] A huge file with no recognised type, sitting next to an encryption tool's installer, is a classic sign of an encrypted container. Its Text tab shows nothing readable, and its Hex tab looks like random bytes: high entropy.

## Results {#examprep-result}

When you finish a set or a mock exam, you get the full breakdown.

::: figure examprep-result
shot: examprep-result
caption: Results for a finished practice set.
1 | .rbig | Your score
2 | .dom >> nth=0 | Score by domain
3 | .objgrid | Score by objective
4 | .rlist | Every question - click one to review it
:::

- **Score.** For a mock exam, the estimated scaled score is shown beside it, with an estimated pass or fail at 750.
- **By domain and by objective.** Where you lost points. The same colours as the Readiness tiles.
- **Every question**, marked ✔ or ✖, with its objective. Click a multiple-choice question to see your answer, the right one and the explanation. Click a PBQ or lab to open it with all its marks, just like after submitting in PBQ practice.

Finishing a set also updates your Readiness tiles and your [Weak spots](#examprep-weak) queue. The **Back to readiness** button takes you home.

## History {#examprep-history}

History lists every practice set, weak-spot review and mock exam you've finished, newest first, with the score, the estimated scaled score for mock exams, how long you took and when.

**Review the last result** reopens the results of the set you most recently finished, so you can go back over its questions.

## The exam coach and notes {#examprep-coach}

**Show coach & notes** in the top bar opens a side panel with two tabs:

- **🧑‍🏫 Coach.** Your [[AI mentor]] for exam prep. It knows which page and question you're on, and it helps you reason it out instead of handing you the answer. Ask it what a question is really asking, how to rule out options, or which objective a topic belongs to.
- **🗒️ Notes.** Your Exam Prep notepad. Handy for a list of topics to revisit, or the ports and commands you keep forgetting.

The coach needs Ollama running. See [Setting up Ollama](#gs-ollama).
