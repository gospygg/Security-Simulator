# AppSec {#appsec}

In AppSec you join the application security team at **Brightwater Utilities** and attack a deliberately vulnerable web application - the **Brightwater Customer Portal** - through your own Burp-style intercepting proxy. You also review source code, run a scanner, separate real findings from false alarms, and write findings the way a professional tester does.

| Part | What it is | Pressure |
|---|---|---|
| 📖 Story | 41 missions in 9 chapters, from reading an HTTP request to a full assessment. | None |
| 🌐 Free Roam | Endless tasks - exploit, review, triage, decode, validate - that adapt to you. | None |
| ⏱ Bug bounty sprint | Ten timed tiers: find enough different vulnerability types before time runs out. No hints. | High |
| 🧰 Practice sandbox | The portal with every tool and a level switch for each vulnerability. Nothing graded. | None |
| 🎓 Learn | The OWASP Top 10 in plain words, a lab guide for every vulnerability, and drills. | None |

Your mentor in this mode is **Elena, the AppSec Lead**. She can see the request and response you have selected.

> [!warn] The techniques in this mode are for testing systems you own or are explicitly authorised to test. Everything you attack here runs on your own PC.

## The practice portal {#appsec-portal}

The portal is a small, fake customer website for a utility company, with accounts, a search page, a support form, an admin area, an API and more. It runs only on your own computer:

| Address | What it is |
|---|---|
| `127.0.0.1:8767` | The Brightwater Customer Portal - the target. |
| `127.0.0.1:8768` | Your "attacker website" - the [Exploit server](#appsec-proxy-exploit), used for CSRF. |

Both run on a different port from the game itself, so nothing you inject into the portal can touch Security Simulator. Nothing in the portal makes a real network request or runs a real system command: its "ping tool", URL fetcher and file system are all simulated.

The portal has 13 vulnerabilities, and **each one has a level**:

| Level | Means |
|---|---|
| **low** | Wide open. |
| **medium** | A naive fix - a filter or partial check - that you can get past. |
| **high** | Fixed properly. This is the secure-coding reference. |

| Vulnerability | Short name |
|---|---|
| SQL injection | `sqli` |
| Cross-site scripting | `xss` |
| IDOR (object access) | `idor` |
| Admin access control | `access` |
| Path traversal | `traversal` |
| Open redirect | `redirect` |
| Command injection | `cmdi` |
| SSRF | `ssrf` |
| Session IDs & cookies | `session` |
| JWT API auth | `jwt` |
| CSRF | `csrf` |
| Login brute force | `brute` |
| Misconfiguration & info leaks | `misconfig` |

Missions set the levels for you. In the [Practice sandbox](#appsec-sandbox) you set them yourself.

When an attack works, the portal records it. A green **💥 Attack succeeded** pop-up appears, the 💥 counter in the context bar goes up, and any task waiting for that attack is ticked off automatically.

If the portal can't start because another program is using ports 8767 or 8768, AppSec Home shows a yellow warning. Close that program and reopen AppSec.

## AppSec Home {#appsec-home}

::: figure appsec-home
shot: appsec-home
caption: AppSec Home.
1 | .ah-rank | Rank and XP
2 | .legal | The rules of engagement
3 | .ah-card.story | Story chapters
4 | .ah-card.free | Free Roam
5 | .ah-card.chal .tiers | Bug bounty sprint tiers
6 | #ah-sand | Practice sandbox
:::

Story missions unlock in order. ▶ Start, ★ stars and 🔒 work as in the other modes, a resume bar appears when something is running, and only one thing runs at a time.

### Ranks {#appsec-ranks}

| Rank | XP needed |
|---|---|
| Trainee | 0 |
| Junior AppSec Analyst | 300 |
| AppSec Analyst | 1,000 |
| Security Tester | 2,500 |
| Application Security Engineer | 5,000 |
| Senior AppSec Engineer | 9,000 |
| AppSec Lead | 14,000 |

## The AppSec screen {#appsec-layout}

::: figure appsec-layout
shot: appsec-layout
caption: A story mission in progress, with the Tasks panel open.
1 | .as-nav | Page list
2 | #as-ctx .ctx-kind | What's running, and the portal's level
3 | .px-tabs | The proxy's tools
4 | .as-drawer | Tasks, Mentor and Notes
:::

| Page | What it's for |
|---|---|
| [AppSec Home](#appsec-home) | Start things. |
| [Proxy](#appsec-proxy) | Attack the portal: browser, history, intercept, repeater, intruder, decoder, scanner, exploit server, levels. |
| [Tasks](#appsec-tasks) | The full-page view of every task, including code review, triage, regex, headers and report tasks. Needs something running. |
| [Library](#appsec-articles) | Articles. |
| [Lab guides](#appsec-labs) | Every vulnerability, step by step, at every level. |
| [Drills](#appsec-drills) | Ungraded code review and validation regex practice. |

**The context bar** shows what's running (STORY, FREE ROAM, CHALLENGE or SANDBOX), the portal level (or "mixed levels"), your Free Roam level or the sprint clock, and the 💥 count of attacks that have succeeded. ✋ next to **Proxy** in the page list means requests are waiting in [Intercept](#appsec-proxy-intercept).

**The side panel** has three tabs:

| Tab | What it shows |
|---|---|
| 📋 Tasks | The mission's briefing and task cards. Short tasks (exploit, flag, answer, question) are done right here; bigger ones have an **Open ▶** button to the Tasks page. **🏁 Finish mission** is at the bottom. |
| 🧑‍🏫 Mentor | Elena. She sees the request and response you selected, and any text you've highlighted. |
| 🗒️ Notes | Your notes, one page per mission. |

## Story missions {#appsec-story}

| Chapter | Title | What it covers |
|---|---|---|
| 1 | HTTP under the hood | Requests, responses, headers and cookies, seen through your proxy |
| 2 | Encoding and input | How data changes shape between browser, server and database - and how to only let good data in |
| 3 | Injection | SQL injection from login bypass to data extraction, and the one fix that works |
| 4 | Cross-site scripting | Reflected, stored and filter-bypassing XSS, and why output encoding is the answer |
| 5 | Access control | Other people's data, admin pages, and files you were never meant to reach |
| 6 | Sessions and authentication | Predictable sessions, forged JWTs, brute force and CSRF |
| 7 | Server-side attacks | Command injection, SSRF and open redirects |
| 8 | Secure code review (SAST) | Find the bug in the source - and spot the false alarms |
| 9 | Scanning and reporting (DAST) | Run a scanner, separate real findings from noise, and write it up properly |

The briefing lists the mission's objectives and the Library articles to read first. **Start** opens the Proxy (or the Tasks page if the mission has no attacking) and the 📋 Tasks panel.

### Task types {#appsec-task-types}

| Icon | Task | How it's completed |
|---|---|---|
| 💥 | Exploit | Do the attack in the portal. Checked automatically - a 💥 pop-up appears when it works. Some ask for several different vulnerability types and show "Found N / M". |
| 🚩 | Flag | Find a secret `FLAG{...}` value in the portal and type it in. |
| ✏️ | Answer | Find a fact (a password, a user name, a header value) and type it in. |
| ❓ | Question | Pick or type the answer. |
| 🔍 | Code review | Click the vulnerable line(s), choose the vulnerability class and the best fix. Some snippets are safe. |
| 🧾 | SAST triage | Mark each static-analysis finding Real or False positive. |
| 🛰️ | DAST triage | Run the scanner, then mark each of its findings Real or False positive. |
| 🧩 | Decoder drills | Decode or encode a few values. After two misses on one, the answer is shown. |
| ✅ | Validation regex | Write a regular expression that accepts all the good examples and rejects all the bad ones. |
| 📨 | Security headers | Tick every problem in a page's response headers. |
| 📝 | Report | Write the vulnerability finding. |

### Hints and scores {#appsec-scoring}

Exploit, flag and answer tasks have **💡 Hint** buttons. Each click reveals one more step of the walkthrough.

| Task | Score |
|---|---|
| Exploit | 100, −10 per hint (lowest 30) |
| Flag | 100, −10 per hint, −5 per wrong flag (lowest 30) |
| Answer | 100, −10 per hint, −10 per wrong answer (lowest 30) |
| Question | 100, −25 per wrong answer (lowest 25) |
| Code review | Vulnerable line 40 + class 30 + fix 30. Marking extra lines as well as the right one gets 25 for the line. On a safe snippet, marking no lines gets the 40. |
| SAST / DAST triage | The percentage of findings you marked correctly. |
| Decoder drills | 100, −15 for each wrong answer per item on average (lowest 30) |
| Validation regex | 100, −10 per extra try (lowest 40) |
| Report | See [Writing the finding](#appsec-report). |

The mission score is the average of its tasks: 90+ is ★★★, 70+ ★★☆, otherwise ★☆☆. The first completion gives twice the score in XP; replays give a quarter.

## The Proxy {#appsec-proxy}

The Proxy works like Burp Suite, the tool professional testers use. Every request the built-in browser, Repeater, Intruder or the Scanner sends to the portal goes through it and is recorded. It has nine tabs; the one you last used is remembered.

### Browser {#appsec-proxy-browser}

A browser showing the portal. Type a path (like `/search?q=test`) in the address bar and press Enter or **Go**; **⌂** goes to the portal's home page and **↻** reloads. The address bar follows the pages you click through.

If [Intercept](#appsec-proxy-intercept) is on, a warning says so - pages wait until you forward them.

### HTTP history {#appsec-proxy-history}

::: figure appsec-history
shot: appsec-history
caption: HTTP history with one request opened.
1 | .hist-top .row | Filter by source and URL
2 | #hist-list | Every request, newest first
3 | .hist-detail .row | Send to Repeater, Send to Intruder, Decode selection, Explain
4 | .rr | The raw request and response
:::

Every request with its number, method, URL, status code, length, content type and source (browser, repeater, intruder or scanner). Click one to see the full raw request and response, with status, size and time.

- **🔁 Send to Repeater** / **🎯 Send to Intruder** copies the request there.
- **🧩 Decode selection** sends the text you've highlighted to the Decoder.
- **🧑‍🏫 Explain** asks Elena what's interesting about it.

"Hide intruder/scanner noise" hides the hundreds of requests those tools send when the source filter is "All". **Clear history** empties the list.

### Intercept {#appsec-proxy-intercept}

Click the button to turn **Intercept ON**. From then on, every request the Browser sends waits here. Select one to edit it - cookies, parameters, the body - then **Forward ▶** to send it (with your changes) or **Drop** to throw it away. **Copy to Repeater** copies it. Turn Intercept off when you're done, or every page will keep waiting.

### Repeater {#appsec-proxy-repeater}

::: figure appsec-repeater
shot: appsec-repeater
caption: Repeater with a request sent.
1 | #rp-tpl | Request templates
2 | #rp-raw | The raw request - edit anything
3 | #rp-send | Send (Ctrl+Enter)
4 | .rp-res | The response
:::

Repeater sends one request, exactly as you wrote it, and shows the response. Write the request line, the headers, a blank line, then the body; `Content-Length` is added for you. **Templates…** gives ready-made requests: `GET /`, a login form POST, the API's `/api/me`, and a JSON API login.

- **URL-encode selection** encodes the highlighted text, for example a payload with quotes and spaces.
- **Render** shows the response body as a page instead of raw text.
- **🧑‍🏫 Explain** asks Elena what the response tells you.

### Intruder {#appsec-proxy-intruder}

::: figure appsec-intruder
shot: appsec-intruder
caption: An Intruder attack sorted by status - the one password that worked stands out.
1 | #in-raw | The request, with §positions§
2 | #in-pay | Payloads, one per line
3 | #in-grep | Flag responses containing this text
4 | #in-res | Results - click a column to sort
:::

Intruder sends the same request many times, swapping in a different payload each time.

1. **Positions.** Highlight the part of the request to replace and click **Add § around selection**. Every `§…§` is replaced by the same payload on each request. **Clear §** removes them.
2. **Payloads.** Type one per line, or **Load a list…**: the top 40 passwords, user names, IDs 1-20, SQL injection probes, XSS probes, path traversal, or common JWT secrets.
3. **Grep** (optional). Responses containing this text are ticked and highlighted.
4. **Start attack ▶.**

Click a column heading to sort by it. The response that's different - a different status, a different length - is usually the interesting one. Click a row to see its response.

### Decoder {#appsec-proxy-decoder}

Paste text in **Input** and click an operation: Smart decode (it guesses), URL decode/encode, URL encode all characters, HTML decode/encode, Base64 decode/encode, Hex decode/encode, and MD5, SHA-1 and SHA-256 hashes. **⇄ Output → Input** chains operations.

**JWT tools** below it:

| Tool | What it does |
|---|---|
| Decode | Shows a token's header and payload. |
| Crack HS256 secret (wordlist) | Tries a list of common secrets against the token's signature. |
| Sign a token | Edit the header and payload as JSON, give a secret (ignored for `"alg": "none"`), and **Sign**. |
| Use in Repeater | Puts the signed token into an `Authorization: Bearer` request to `/api/me`. |

### Scanner {#appsec-proxy-scanner}

The Scanner crawls the portal and sends attack payloads, then lists what it thinks it found: severity, confidence, title, URL, and the evidence with its CWE and OWASP category. Scanners are fast and noisy - **you** confirm each finding in Repeater.

You can run it freely in the [Practice sandbox](#appsec-sandbox). In missions and Free Roam, scanning is part of a DAST task, run from the [Tasks page](#appsec-tasks).

### Exploit server {#appsec-proxy-exploit}

Your own "attacker website" on `127.0.0.1:8768`, a different origin from the portal - which is the point of CSRF. Write HTML in the box and **Save**. **Save & open as the victim ▶** opens it in the Browser tab, where you're still signed in to the portal, so the portal's cookie is sent along. **Insert a CSRF form template** gives you a starting form that changes the victim's e-mail address.

### Levels {#appsec-proxy-levels}

The level of each vulnerability (low, medium or high), with a link to its [lab guide](#appsec-labs). Below the table, **Attacks that succeeded** lists everything you've pulled off in this session.

In missions the levels are fixed. In the [Practice sandbox](#appsec-sandbox) you can change each one, set them all at once (**All low / All medium / All high**), and **Reset the portal**, which recreates its accounts, messages and flags.

## Tasks page {#appsec-tasks}

**Tasks** shows every task in what's running, with the selected one full size on the right. Exploit, flag, answer and question tasks look the same as in the side panel. The others have their own screens:

::: figure appsec-review
shot: appsec-review
caption: A code review task.
1 | .code-rev | Click the vulnerable line(s)
2 | #rv-cls | The vulnerability class
3 | .opt-row | The best fix
:::

| Task | What you do |
|---|---|
| 🔍 Code review | Click each vulnerable line (click again to unmark), choose the class and the fix, and submit. The result shows the right lines, the class with its CWE and OWASP category, why, and the secure version of the code. |
| 🧾 SAST triage | A static-analysis report of findings in source code. Mark each **Real** or **False positive** and submit. Each answer is explained. |
| 🛰️ DAST triage | Run the scanner first, then mark its findings the same way. |
| 🧩 Decoder drills | Decode or encode each value. The Proxy's Decoder is allowed. |
| ✅ Validation regex | Examples that must be accepted and examples that must be rejected. Write a [[regular expression]] and test it; it passes when every example is handled correctly. |
| 📨 Security headers | A page's response headers. Tick every problem you see - missing headers, weak cookie flags, information leaks. |
| 📝 Report | See below. |

### Writing the finding {#appsec-report}

The report task asks for a vulnerability finding with six parts:

| Part | Points | What earns them |
|---|---|---|
| Title | 15 | The vulnerability and where it is. |
| Severity | 10 | A sensible rating: Critical, High, Medium or Low. |
| Affected URL / parameter | 10 | The exact page and parameter. |
| Steps to reproduce | 25 | Numbered steps with the exact requests or payloads. |
| Impact | 20 | What an attacker can actually do, in business words. |
| Remediation | 20 | Specific changes the developers should make. |

Each part needs a real sentence and the specific details of this vulnerability. It counts as done at 60 or more (or after three tries), and you can resubmit to improve it. What you type is kept while you work. [Library ▸ Writing a good finding](#appsec-articles) shows what each part needs.

## Free Roam {#appsec-freeroam}

Free Roam gives you one task at a time, picked at random: exploit a weakness, review code, triage findings, decode, write a validator. **Next task ▶** appears when it's done; **Skip ▶** moves on without it.

| What happened | Level change |
|---|---|
| Task scored 90 or more | +0.4 |
| 70 to 89 | +0.2 |
| 50 to 69 | 0 |
| below 50 | −0.2 |
| Skipped | −0.1 |

The level runs from 1 (Warm-up) to 10 (Master). As it rises, code reviews get harder and exploit tasks are more often set at **medium** - the naive fix you have to get past - instead of low. In an exploit task every other vulnerability is set to high, so you know which one to look for; the task also says where to look.

## Bug bounty sprint {#appsec-challenge}

The sprint is AppSec's Challenge: find enough **different vulnerability types** in the portal before time runs out, with no hints. Some tiers also include code reviews.

| Tier | Name | Minutes | Types to find | Portal levels | Code reviews |
|---|---|---|---|---|---|
| 1 | Beginner I | 12 | 2 | low | 0 |
| 2 | Beginner II | 15 | 3 | low | 0 |
| 3 | Novice | 18 | 3 | low | 1 |
| 4 | Apprentice | 20 | 4 | mixed | 1 |
| 5 | Hunter | 24 | 4 | mixed | 1 |
| 6 | Seasoned | 26 | 5 | mixed | 2 |
| 7 | Veteran | 30 | 5 | medium | 1 |
| 8 | Senior | 34 | 6 | medium | 2 |
| 9 | Elite | 38 | 6 | medium | 2 |
| 10 | Expert | 45 | 7 | medium | 3 |

**Scoring:** the exploit part is the share of the required types you found. With code reviews, the score is 70% exploits and 30% reviews. Finding every type (and averaging 70+ on reviews) earns a **time bonus** of up to 10 points. Grades: A 90+, B 80+, C 65+, D 50+, F below. **B or better unlocks the next tier.** **Finish sprint** ends early.

## Practice sandbox {#appsec-sandbox}

**🧰 Open the sandbox** on AppSec Home gives you the portal with every tool, the free-running Scanner, and the level switches in [Levels](#appsec-proxy-levels). There are no tasks and nothing is graded - try anything, as often as you like. [Lab guides](#appsec-labs) has a **Try it in the Practice sandbox** button for each vulnerability.

## Library {#appsec-articles}

**Learn ▸ Library** has 17 articles in seven groups:

| Group | Articles |
|---|---|
| Start here | The OWASP Top 10 (2021) in plain words |
| Foundations | HTTP: requests and responses · Your proxy toolkit · Encoding: URL, HTML, Base64 - and context · Input validation: allowlists |
| Injection | SQL injection · Cross-site scripting (XSS) · OS command injection |
| Access control | Broken access control: IDOR, admin pages, files, redirects |
| Sessions & auth | Sessions, cookies and JWTs · Authentication: brute force and lockouts · Cross-site request forgery (CSRF) |
| Server-side | Server-side request forgery (SSRF) · Misconfiguration and information leaks |
| Testing | SAST: secure code review · DAST: scanning a running app · Writing a good finding |

Each article ends with **🧑‍🏫 Quiz me on this**, which asks Elena to check you understood it.

## Lab guides {#appsec-labs}

**Learn ▸ Lab guides** has one guide for each of the 13 vulnerabilities in the portal.

::: figure appsec-labs
shot: appsec-labs
caption: The lab guide for SQL injection.
1 | .lrn-side | The 13 vulnerabilities
2 | .lvl-box >> nth=0 | Low: step by step
3 | .lvl-box >> nth=1 | Medium: the naive fix and how to get past it
4 | #lb-try | Try it in the sandbox
:::

Each guide says where the vulnerability is in the portal, then walks through it at each level: **low** (wide open), **medium** (the naive fix and how to get past it) and **high** (fixed properly, with the secure code pattern - for SQL injection, parameterised queries). **🧑‍🏫 Explain why the fix works** asks Elena.

## Drills {#appsec-drills}

**Learn ▸ Drills** is ungraded practice, as many times as you like:

- **🔍 Code review** - pick a snippet (each shows its language and level), find the vulnerable lines, name the class and choose the fix. Some snippets are safe.
- **✅ Validation regex** - pick a validator and write a regular expression that accepts the good examples and rejects the bad ones.

## AppSec progress and saves {#appsec-progress}

AppSec saves to `save\appsec\progress.json`: XP, finished missions and stars, Free Roam level, sprint unlocks and best grades, and the session in progress. The portal's own data (accounts, messages, flags) is recreated for each mission. The [Stats](#gs-stats) screen shows exploits landed, flags found, code reviews, findings triaged, regexes written, findings written and how many vulnerability types you've exploited.
