# Digital Forensics {#forensics}

In Digital Forensics you've just joined the **Digital Evidence Unit of the Bayside County Sheriff's Office**. Seized USB sticks and SD cards come in; you verify them, examine them in an Autopsy-style workspace, and report what's really on them - including what someone tried to delete or hide.

Every case is a **real FAT disk image** built by the game. The answers come from the image itself, so the tools behave the way they would on real evidence - and you can hand the same image to the real [[Autopsy]].

| Part | What it is | Pressure |
|---|---|---|
| 📖 Story | 18 missions in 7 chapters, from evidence handling to a capstone in the real Autopsy. | None |
| 🌐 Free Roam | Endless cases at your level - deleted data, metadata, hash sets, browsers, mail, ransomware. | None |
| ⏱ Challenge | Five tiers: several cases against the clock, two tries per answer. | High |
| 📂 Open your own image | Load a raw FAT image of your own and use the tools on it. | None |

Your mentor is **Sgt. Renee Alvarez** of the Digital Evidence Unit. The motto at the bottom of the page list is the job in one line: **Hash first. Work on copies. Write everything down.**

## Home {#forensics-home}

::: figure forensics-home
shot: forensics-home
caption: Digital Forensics Home.
1 | .fx-rank | Rank and XP
2 | #fh-real | Start story missions in Real tool mode
3 | .fx-grid > .card | Story chapters
4 | .side .card >> nth=0 | Free Roam
5 | .side .card >> nth=1 | Challenge tiers
6 | #fh-file | Open your own image
:::

### Ranks {#forensics-ranks}

| Rank | XP needed |
|---|---|
| Evidence Technician Trainee | 0 |
| Evidence Technician | 300 |
| Digital Forensic Examiner I | 1,000 |
| Digital Forensic Examiner II | 2,500 |
| Senior Examiner | 4,500 |
| Lab Lead | 7,500 |
| Unit Supervisor | 12,000 |

### Story {#forensics-story}

| Chapter | Title | What it covers |
|---|---|---|
| 1 | Evidence handling | Chain of custody, hashing and verification - before anyone looks at a single file |
| 2 | Deleted is not gone | Recovering deleted files and carving data out of unallocated space |
| 3 | Metadata tells on people | EXIF and GPS in photos, authors in documents, and building a timeline |
| 4 | Hiding and finding | Renamed files, keyword and regex searches, and hash sets |
| 5 | Internet and communications | Browser history, downloads, searches - and e-mail headers |
| 6 | Incidents | Ransomware on a backup drive, and a formatted card that wasn't empty |
| 7 | The real tool | The same kind of case in the real Autopsy, then the capstone |

Missions unlock in order. Each has a brief, a lesson, a step-by-step guide, sometimes **skills** to perform (such as verifying the hash or tagging the right files), and questions.

### Free Roam {#forensics-freeroam}

**Take the next case** opens a random case at your level. Your Free Roam rating runs from 1 to 100 (Beginner below 35, Intermediate below 70, then Advanced). After each case it moves by roughly **(your score − 65%) × 18** points - so scoring above 65% raises it and below lowers it. Tick **Real tool mode** to examine it in Autopsy instead.

### Challenge {#forensics-challenge}

The docket's full and court is waiting: several cases against the clock. You get **two tries per answer**, and hints cost more.

| Tier | Name | Cases | Minutes | Hints |
|---|---|---|---|---|
| 1 | Intake shift | 2 | 16 | Yes |
| 2 | Busy docket | 2 | 18 | Yes |
| 3 | Search warrant day | 3 | 25 | Yes |
| 4 | Court deadline | 3 | 22 | No |
| 5 | Major case | 3 | 26 | No |

Grades: A 90%+, B 80%+, C 70%+, D 60%+, F below. **B or better unlocks the next tier.** **Finish run** in the context bar ends early; unanswered questions score zero.

### Open your own image {#forensics-own}

**📂 Open your own image** loads a raw FAT image (`.dd`, `.img`, `.raw`, `.001` or `.bin`, up to 300 MB) - for example one you made of a spare USB stick with FTK Imager or the dd command. There are no questions; you just get the tools. The context bar shows **IMAGE**.

## The case workspace {#forensics-case}

**Case** is where you examine evidence. It's laid out like Autopsy: the tree on the left, a table of files or results on the top right, and a content viewer below it.

::: figure forensics-case
shot: forensics-case
caption: The case workspace with a deleted file selected.
1 | .ws-tree | The tree: Data Sources, Views, Results, Tags
2 | .ws-bar | Keyword search, Timeline and Hash sets
3 | #ws-table | Files or results
4 | #ws-viewer | The content viewer
5 | .fx-drawer | Questions, Mentor and Notes
:::

**The context bar** shows the case (STORY, FREE ROAM, CHALLENGE or IMAGE), its title and case number, buttons to switch between cases in a multi-case session, the Challenge clock, **📄 Notes** (the case notes), **Real tool**, **🧰 Autopsy**, and **Close** / **Finish run**.

### Case notes {#forensics-notes}

**📄 Notes** opens the case paperwork: case number, the item seized, the offense, the suspect, when it was seized, who asked for the examination, and the examiner. It also lists any **hash set** or **search terms** supplied with the case. Read it first - it tells you what you're looking for.

### The tree {#forensics-tree}

| Section | Items |
|---|---|
| **Data Sources** | The image (click for its volume details), then the volume and its folders. Deleted folders are marked. **$CarvedFiles** holds files recovered by carving. |
| **Views** | Files grouped by type - Images, Documents, Executables, Archives, Email, Databases - plus **🗑️ Deleted Files** and **📋 All files**. |
| **Results** | What the analysis found: 🏷️ Metadata, 📷 EXIF Metadata, 📍 GPS / Geolocation, ⚠️ Extension Mismatch, 🌐 Web History, ⬇️ Web Downloads, 🔎 Web Search, ✉️ E-Mail Messages, 🔒 Encryption Suspected, plus a #️⃣ entry for each hash set and 🔤 entry for each keyword list you've run. |
| **Tags** | ⭐ Notable items - the files you've tagged. |

Each item shows a count; dimmed items have nothing in them. Click ▸ to open a folder.

### The volume and verifying the hash {#forensics-verify}

::: figure forensics-volume
shot: forensics-volume
caption: The image's volume details, with the hash verified.
1 | .kvt | Image, partition and file system details
2 | #vf-go | Verify the hash against the acquisition record
:::

Clicking the image shows its size, sector size, partition, file system, OEM name, label, serial, cluster size, how many files are deleted and carved, unallocated space, and its **MD5** and **SHA-256**.

**✔ Verify hash** compares the image's MD5 with the one recorded when it was acquired. A match proves the evidence hasn't changed since; a **MISMATCH** means it has, and the chain of custody is broken. Chapter 1 is built around this.

### The file table {#forensics-files}

Every file with its name, modified / created / accessed times, size, type and MD5. Markers in the first column: ✖ deleted, ⚠️ extension mismatch, ⭐ tagged, 📁 folder. Click a folder to open it; click a file to view it.

> [!note] FAT stores times as local time, exactly as Autopsy shows them. The dates in questions use the same values.

### The content viewer {#forensics-viewer}

| Tab | What it shows |
|---|---|
| Application | The file as it would open: a picture, readable text, or a summary of a browser database. |
| Text | The file as text. |
| Strings | Readable strings pulled out of any file - useful for binaries. |
| Hex | The raw bytes, 4 KB at a time (◀ / ▶ to move). The first bytes are the file's signature. |
| File Metadata | Name, path, type, size, times, whether it's deleted (and if its content is recoverable or may be overwritten), whether it was carved and from which offset, extension mismatch, **entropy**, MD5, SHA-256, and any document metadata or EXIF fields. |

**☆ Tag as Notable** tags the file (⭐). Some missions have a skill to tag exactly the files that matter; the Questions panel shows how many you've got right and whether any don't belong.

### Results {#forensics-results}

Each Results view is a table:

| Result | Columns |
|---|---|
| Metadata | Author, last modified by, company, revision, title, creator, producer - from Office documents and PDFs. |
| EXIF Metadata | Camera make and model, date taken, software, artist, latitude and longitude. |
| GPS / Geolocation | Photo locations, also plotted on a training map of the case area. |
| Extension Mismatch | Files whose extension doesn't match their real type (a `.jpg` that's really a ZIP). |
| Web History | Visit time, URL, title, whether it was typed, browser. |
| Web Downloads | Start time, source URL, where it was saved, size, type. |
| Web Search | Search text, time and URL. |
| E-Mail Messages | Date, from, to, subject, sender IP, Reply-To, attachments. Click a row for the message body, Message-ID and X-Mailer. |
| Encryption Suspected | Files with very high entropy (close to 8 bits per byte) - encrypted or packed. |

Click a row to open its file in the viewer.

### Keyword search {#forensics-keywords}

Type in the box above the table and choose **Substring**, **Exact match** or **Regular expression**, then **🔎 Search**. Every file is searched - including deleted and carved ones. Results show each file with its hit count and a preview, and with a regular expression, every **unique value** it matched (for example every account number). Click a file to see it in the Text tab.

### Timeline {#forensics-timeline}

**🕒 Timeline** shows every dated event on the image - file-system times, when photos were taken (EXIF), web visits and downloads, and e-mails - as a bar per day and a table. Click a day's bar to see just that day; **All days** goes back.

### Hash sets {#forensics-hashsets}

**#️⃣ Hash sets…** checks every file (deleted and carved included) against a list of MD5 hashes. Import the set that came with the case, or paste your own list. Matches appear under Results as **Hashset: *name***.

## Questions {#forensics-questions}

The 🎯 **Questions** panel on the right holds the brief, links to the **📄 Case notes**, **📘 Lesson** and **🧭 Guide**, any **skills**, and the questions.

| Item | How it's scored |
|---|---|
| Question | Its points (shown on the right). −3 for each wrong try after the first, and −3 for each hint (−5 in a Challenge). Never below 30% of its points if you get there. **👁 Answer** shows the answer and scores 0. |
| Skill | 10 points when done - verifying the hash, viewing metadata, tagging the right files, and so on. |

Answer boxes say what format they want: a number, a date as `YYYY-MM-DD`, or "first 8+ hex characters" for hashes. In a Challenge you get two tries per question and no 👁 Answer.

**🏁 Finish mission** (or **Score it** / **Finish run**) ends the case and shows a review of every question with its answer and explanation. Mission stars: 90%+ ★★★, 70%+ ★★☆, otherwise ★☆☆. The first completion gives twice the percentage in XP; replays give a quarter.

## Real tool mode {#forensics-real}

Tick **Real tool mode** (on Home, or **Real tool** in the context bar) to examine the case in the real Autopsy and answer in the game. The workspace is replaced by a panel with:

- **Open in Autopsy** - writes an **evidence folder** under `save\forensics\evidence` (the `.dd` image, its `.md5` and `.sha256` files, `case_notes.txt`, and any hash set and keyword list), then starts Autopsy and opens the folder.
- **Show the evidence folder**.
- **Use the in-game tool instead**.
- Step-by-step instructions for this case: create the case, add the image as a **Disk Image or VM File** data source, paste the MD5 so Autopsy's Data Source Integrity module verifies it, which ingest modules to tick (PhotoRec Carver, Data Source Integrity, Extension Mismatch Detector, Picture Analyzer, Email Parser, Recent Activity), how to import the hash set, and which keywords to search.

Autopsy can't be told to open an image from the command line, so you create the case and add the image yourself. The lesson **Working a case in real Autopsy** walks through it.

## Learn {#forensics-learn}

**Learn** has 16 lessons and every mission guide.

| Lessons |
|---|
| The Autopsy window · Evidence handling: hashes, write blockers, chain of custody · Order of volatility · Deleted files on FAT · File carving · Photos: EXIF and GPS · Document metadata · Timelines and MAC times · File signatures and extension mismatch · Keyword and regex search · Hash sets · Browser artifacts · E-mail evidence · Ransomware on disk · Working a case in real Autopsy · Writing it up |

**Mission guides** show each mission's brief, steps, skills, and every question with its hints - the answers are hidden until you open them.

## Drills {#forensics-drills}

**Drills** are short multiple-choice sets. Answer each item, then **Finish** for your score and XP.

| Drill | What you practice |
|---|---|
| File signatures | Identify file types from their first bytes. |
| Order of volatility | Which evidence disappears first. |
| Evidence handling | Chain of custody, hashes, write blockers, legal holds. |
| File systems and artifacts | FAT, timestamps, carving, metadata. |

## Real tools {#forensics-tools}

**Real tools** sets where `autopsy64.exe` is installed. **Use the default (apps folder)** points it at the game's own `apps` folder. See also [Real tools](#gs-realtools). The Wireshark path for Packet Lab is in [SOC ▸ Packet Lab ▸ Real tools](#soc-pk-tools).

## Digital Forensics progress and saves {#forensics-progress}

Digital Forensics saves to `save\forensics\progress.json`: XP, finished missions and stars, Free Roam rating, Challenge unlocks and best grades, drill history, and the case in progress. Evidence folders for Real tool mode are written to `save\forensics\evidence`. The [Stats](#gs-stats) screen shows this mode's totals.
