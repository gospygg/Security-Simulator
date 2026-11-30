// Which tool am I using? Every tool screen in the game shows a strip naming the real-world tool it is (or imitates),
// whether it's the REAL program or a SIMULATED copy, and an "About this tool" card. We're learning through gaming:
// the player should always know the name of the tool they'd use on the job.
//
//   toolStrip(pageEl, key, sub, inside)   put/refresh the strip just above pageEl (between the mode's context bar and its
//                                 page - every mode's main column is a flex column, so nothing below moves out of view).
//                                 inside=true puts it inside el instead, at the top (for tools that live inside a page).
//                                 key = a TOOLS id; sub = the part in use (a TOOLS[key].parts id, e.g. "repeater"); key null removes it.
//   toolInfo(key, sub)            the "About this tool" card on its own.
import { esc, modal, closeModal } from "/static/core.js";

export const TOOLS = {
  // ---------------------------------------------------------------- AppSec
  burp: {
    name: "Burp Suite", maker: "PortSwigger", kind: "sim", icon: "🛰️",
    what: "An intercepting web proxy. It sits between your browser and the web app so you can see every request and response, change them, and replay or automate them. It's the standard tool for testing web applications.",
    job: "Penetration testers, bug bounty hunters and AppSec engineers use it every day. CySA+ and PenTest+ both expect you to know what it does.",
    real: "Burp Suite Community Edition is free (Professional adds the automated Scanner). OWASP ZAP is a free, open-source alternative that works the same way.",
    parts: {
      browser: ["Browser", "Burp's built-in browser: its traffic goes through the proxy automatically."],
      history: ["Proxy ▸ HTTP history", "Every request the browser made and the response it got. Where most testing starts."],
      intercept: ["Proxy ▸ Intercept", "Holds each request before it's sent so you can change it, then Forward or Drop it."],
      repeater: ["Repeater", "Send one request again and again, changing it by hand each time, and compare the responses."],
      intruder: ["Intruder", "Automates requests: marks positions in a request and fills them from a payload list (brute force, fuzzing, enumeration)."],
      decoder: ["Decoder", "Encodes and decodes URL, Base64, HTML, hex and more."],
      scanner: ["Scanner", "Automatically crawls and checks for common vulnerabilities (a Professional feature in the real Burp)."],
      exploit: ["Exploit server", "A page you control on the internet, for attacks that need a victim to visit your site (CSRF, clickjacking, XSS delivery). PortSwigger's Web Security Academy labs give you one."],
      levels: ["Lab levels", "Game setting, not part of Burp: how strong the practice app's defenses are."],
    },
  },
  // ---------------------------------------------------------------- SOC
  splunk: {
    name: "Splunk Enterprise Security", maker: "Splunk (Cisco)", kind: "sim", icon: "📈",
    what: "A SIEM (security information and event management) platform. It collects logs from every system, lets you search them with SPL (Search Processing Language), and raises alerts (notables) that analysts triage.",
    job: "The main screen of most SOC analysts. Incident Review, Investigations and Assets & Identities are Splunk ES names.",
    real: "Splunk has a free trial and free training (Splunk Fundamentals). Other SIEMs work the same way: Microsoft Sentinel (KQL), Elastic Security, IBM QRadar.",
    parts: {
      overview: ["Security Posture", "The SOC dashboard: alert counts, top sources, trends."],
      incidents: ["Incident Review", "The queue of notable events (alerts) to triage."],
      search: ["Search & Reporting", "Search raw events with SPL: filter, count with stats, build tables."],
      cases: ["Investigations", "Group related alerts and evidence into one case."],
      intel: ["Threat Intelligence", "Lookups against known-bad IPs, domains and hashes (in real SOCs often VirusTotal, AbuseIPDB or a threat intel platform like MISP)."],
      calendar: ["Change calendar", "Planned changes - in real life from the ITSM tool (ServiceNow). Explains 'suspicious' activity that was approved."],
      assets: ["Assets & Identities", "Who owns each host and account, and how critical it is."],
      detections: ["Content Management (correlation searches)", "The detection rules that create alerts."],
    },
  },
  cyberchef: {
    name: "CyberChef", maker: "GCHQ", kind: "sim", icon: "🧩",
    what: "The 'Cyber Swiss Army Knife': chain 'recipes' to decode Base64, URL encoding, hex, XOR, gzip and hundreds more.",
    job: "Analysts use it to read encoded PowerShell, obfuscated URLs and malware strings.",
    real: "Free and runs in your browser (gchq.github.io/CyberChef) - it even works offline.",
  },
  wireshark: {
    name: "Wireshark", maker: "Wireshark Foundation", kind: "sim", icon: "🦈", realKey: "wireshark",
    what: "A network protocol analyzer: it captures packets and shows every field of every protocol, with display filters, Follow Stream, statistics and Export Objects.",
    job: "Used by SOC analysts, incident responders and network engineers to see exactly what crossed the wire.",
    real: "Free and open source. This game can also open its captures in the real Wireshark - turn on Real tool mode, or use 🦈 Open in Wireshark.",
  },
  attack: {
    name: "MITRE ATT&CK", maker: "MITRE", kind: "sim", icon: "🗺️",
    what: "A public knowledge base of attacker tactics (the why) and techniques (the how), each with an ID like T1059. The ATT&CK Navigator colors in the techniques you've seen or can detect.",
    job: "Threat intel and detection teams map alerts, hunts and reports to ATT&CK so everyone speaks the same language.",
    real: "Free at attack.mitre.org; the Navigator is a free web app.",
  },
  hunting: {
    name: "Threat hunting workbench (SIEM + ATT&CK + YARA)", maker: "", kind: "sim", icon: "🧭",
    what: "Hypothesis-driven hunting: pivot on IOCs, search the logs for techniques, then turn what you find into detection rules and YARA rules.",
    job: "Threat hunters work in the SIEM (Splunk, Sentinel, Elastic) and write rules in Sigma (log detections) and YARA (file patterns).",
    real: "YARA and Sigma are free and open source. Threat intel platforms like MISP and OpenCTI are free too.",
  },
  edr: {
    name: "EDR console (like Microsoft Defender for Endpoint / CrowdStrike Falcon)", maker: "", kind: "sim", icon: "🛡️",
    what: "Endpoint detection and response: sees processes, files and connections on every computer and lets you act - isolate a host, kill a process, block a file, reset an account.",
    job: "SOC analysts and incident responders contain attacks from the EDR console.",
    real: "Commercial products (Defender for Endpoint, CrowdStrike Falcon, SentinelOne). Free alternatives to learn on: Wazuh, Velociraptor.",
  },
  // ---------------------------------------------------------------- Help Desk
  itsm: {
    name: "IT service desk ticketing (like ServiceNow / Jira Service Management)", maker: "", kind: "sim", icon: "🎫",
    what: "Where every request and incident is logged, worked and closed: the caller, priority, notes, resolution and SLA clock.",
    job: "The help desk's home screen. ServiceNow, Jira Service Management, Freshservice and ManageEngine are common.",
    real: "Freshservice and Jira Service Management have free tiers to explore.",
  },
  aduc: {
    name: "Active Directory Users and Computers (ADUC)", maker: "Microsoft", kind: "sim", icon: "👥",
    what: "Windows' console for managing a domain: users, groups, computers and OUs - reset passwords, unlock and disable accounts, change group membership.",
    job: "Help desk and sysadmins use it daily. PowerShell's ActiveDirectory module does the same jobs from the command line.",
    real: "Part of RSAT (Remote Server Administration Tools) on Windows. Practice in a free Windows Server evaluation VM.",
  },
  m365: {
    name: "Microsoft 365 admin center (+ Microsoft Entra admin center)", maker: "Microsoft", kind: "sim", icon: "☁️",
    what: "Manage cloud accounts: licenses, MFA methods, sign-in logs, sessions and shared mailboxes. Entra ID (formerly Azure AD) is the identity side.",
    job: "Any help desk that supports Microsoft 365 lives in these two portals.",
    real: "The Microsoft 365 Developer Program sometimes offers a free test tenant; otherwise a trial tenant.",
  },
  remote: {
    name: "Remote support (like Quick Assist / ConnectWise ScreenConnect / TeamViewer)", maker: "", kind: "sim", icon: "🖥️",
    what: "Takes over the user's PC with their permission, so you can use its own Windows tools: Command Prompt, Task Manager, Services, Event Viewer, Device and Printer settings.",
    job: "How the help desk fixes PCs without walking to them.",
    real: "Quick Assist is built into Windows. The tabs inside are real Windows tools - you can open every one of them on your own PC.",
    parts: {
      overview: ["System information", "Like msinfo32 / Settings ▸ System ▸ About."],
      cmd: ["Command Prompt", "cmd.exe: ipconfig, ping, nslookup, gpupdate, net use and more."],
      tasks: ["Task Manager", "Running processes, CPU and memory (taskmgr)."],
      services: ["Services", "services.msc: start, stop and restart Windows services."],
      printers: ["Printers & scanners", "Settings ▸ Bluetooth & devices ▸ Printers, and the print queue."],
      storage: ["Disk Management / Storage", "Free space and drives (diskmgmt.msc)."],
      apps: ["Installed apps", "Settings ▸ Apps / Programs and Features (appwiz.cpl)."],
      network: ["Network settings", "Adapters, IP configuration, Wi-Fi (ncpa.cpl)."],
      events: ["Event Viewer", "eventvwr.msc: the Windows logs (System, Application, Security)."],
      browser: ["Browser settings", "Extensions, proxy, cache - like Edge's settings pages."],
      files: ["File Explorer", "The user's files and folders."],
      security: ["Windows Security", "Microsoft Defender Antivirus, firewall and protection history."],
    },
  },
  hdadmin: {
    name: "Admin consoles", maker: "Microsoft", kind: "sim", icon: "🏢",
    what: "The back-end consoles a help desk (and Level 2) uses.",
    job: "Level 1 uses Devices and Security; Level 2 also manages the servers.",
    real: "Each tab is a real Microsoft console - see its line below.",
    parts: {
      devices: ["Microsoft Intune admin center", "Manage company laptops and phones: compliance, sync, wipe, BitLocker keys."],
      security: ["Microsoft Defender for Endpoint (EDR)", "Alerts and response actions on endpoints: isolate, scan, quarantine."],
      dns: ["DNS Manager", "dnsmgmt.msc: the domain's DNS records."],
      dhcp: ["DHCP console", "dhcpmgmt.msc: scopes, leases and reservations."],
      servers: ["Server Manager / Services", "Server roles, service status and restarts."],
      print: ["Print Management", "printmanagement.msc: the print server's printers, drivers and queues."],
    },
  },
  // ---------------------------------------------------------------- Vuln Management
  vmplatform: {
    name: "Vulnerability management platform (like Tenable Vulnerability Management / Qualys VMDR)", maker: "", kind: "sim", icon: "🗺️",
    what: "Keeps the asset inventory, stores scan results as findings, tracks remediation and exceptions, and produces reports.",
    job: "Vulnerability analysts work here all day: prioritize findings, assign fixes, verify with rescans, report to management.",
    real: "Tenable, Qualys and Rapid7 InsightVM are the big three. Greenbone (OpenVAS) is the free option.",
    parts: {
      assets: ["Asset inventory", "Every host, its owner and how critical it is."],
      findings: ["Findings / Vulnerabilities", "Each vulnerability found on each host, with severity, CVSS, EPSS and KEV status."],
      remediation: ["Remediation tracking", "Change requests, compensating controls and risk exceptions (in real life often tickets in ServiceNow / Jira)."],
      intel: ["Threat intel feed", "CISA KEV, vendor advisories and exploit news."],
      reports: ["Reports & dashboards", "Trends and status for management and auditors."],
    },
  },
  nessus: {
    name: "Nessus", maker: "Tenable", kind: "sim", icon: "🔎",
    what: "A vulnerability scanner: finds hosts and open ports, then checks them against tens of thousands of plugins. Credentialed scans log in for far better results.",
    job: "The scanner behind most vulnerability management programs (CySA+ names Nessus, OpenVAS, Qualys and Nikto).",
    real: "Nessus Essentials is free for up to 16 IPs - great for a home lab. OpenVAS (Greenbone) is free and open source.",
  },
  cvss: {
    name: "CVSS v3.1 calculator", maker: "FIRST", kind: "sim", icon: "🧮",
    what: "Scores how severe a vulnerability is (0-10) from its base metrics: attack vector, complexity, privileges, user interaction, scope and impact.",
    job: "Vulnerability analysts read and adjust CVSS vectors when prioritizing.",
    real: "The official calculator is free at first.org/cvss/calculator/3.1 (NVD has one too).",
  },
  // ---------------------------------------------------------------- Forensics / IR / Script / Exam Prep
  autopsy: {
    name: "Autopsy", maker: "Basis Technology (The Sleuth Kit)", kind: "sim", icon: "🔍", realKey: "autopsy",
    what: "A digital forensics platform: adds a disk image as a data source, runs ingest modules (hashes, EXIF, keyword search, deleted files), and shows a file tree, timeline and results.",
    job: "Law enforcement and corporate investigators use it to examine seized drives. It's the free counterpart to FTK and EnCase.",
    real: "Free and open source. This game can open its evidence in the real Autopsy - turn on Real tool mode, or use 🧰 Autopsy.",
  },
  tabletop: {
    name: "Tabletop exercise (no software tool)", maker: "", kind: "none", icon: "🚨",
    what: "A discussion-based exercise: the team walks through an incident scenario as injects arrive and decides what to do at each step, following the incident response plan.",
    job: "Every IR team runs these to test its plan and people. CySA+ covers them under incident response.",
    real: "CISA publishes free Tabletop Exercise Packages (CTEPs) you can run with a team.",
  },
  scripting: {
    name: "Python 3, Git Bash and Windows PowerShell", maker: "", kind: "real", icon: "⌨️",
    what: "Your code really runs in these interpreters, on your PC, against the task's files. The editor is a code editor like a small VS Code.",
    job: "Analysts automate log parsing, IOC extraction and reports with all three. CySA+ expects you to read and understand short scripts in each.",
    real: "This is the real thing. Python from python.org, Git Bash from Git for Windows, PowerShell is built into Windows. Lab settings ▸ Kali runs scripts on your Kali VM instead.",
  },
  python: {
    name: "Python 3", maker: "Python Software Foundation", kind: "real", icon: "🐍",
    what: "Your script really runs in Python 3 on your PC, in a folder holding only this beat's files.",
    job: "The scripting language analysts reach for first: parsing logs, pulling IOCs, calling APIs.",
    real: "This is the real thing (the same Python that runs the game). Free from python.org.",
  },
  academy: {
    name: "Python 3", maker: "Python Software Foundation", kind: "real", icon: "🐍",
    what: "Your code really runs in Python 3 on your PC - the same Python that runs this game - in a fresh folder holding only the exercise's files.",
    job: "The scripting language analysts reach for first: parsing logs, pulling out IOCs, calling APIs, automating reports.",
    real: "This is the real thing. Free from python.org. The editor here is a small code editor, like a mini VS Code.",
  },
  terminal: {
    name: "Analyst workstation terminal (whois, nslookup, dig, ping, nmap)", maker: "", kind: "sim", icon: "🖥️",
    what: "A command line with the recon tools CySA+ asks about. nmap scans hosts and ports; whois, nslookup and dig look up domain and DNS information.",
    job: "Analysts use these to investigate suspicious domains and check what's exposed.",
    real: "All of them are free: nmap from nmap.org (or Kali), dig and whois on Linux, nslookup and ping built into Windows.",
  },
  form: {
    name: "Report / form (no tool)", maker: "", kind: "none", icon: "📝",
    what: "A written deliverable - a threat intel report, a change request or a checkpoint form - filled in from the reference documents beside it.",
    job: "Much of the job is writing things down clearly for other people.",
    real: "In real life these live in the ticketing system, a wiki or a document.",
  },
  logviewer: {
    name: "Log / timeline viewer", maker: "", kind: "sim", icon: "📜",
    what: "A filterable table of log or timeline entries - the same idea as a SIEM search result, or Autopsy's timeline.",
    job: "Reading events in order is how you reconstruct what happened.",
    real: "Splunk, Elastic or Sentinel for logs; Autopsy's Timeline or Plaso/log2timeline for forensic timelines.",
  },
};

const KIND = { sim: ["SIMULATED", "A training copy of the real tool, built into the game. Same ideas and layout, nothing to install."],
               real: ["REAL", "The real program, running on your PC."], none: ["NO TOOL", "This part of the job isn't done in a software tool."] };

export function toolStrip(el, key, sub, inside = false, real = false) {
  if (!el) return;
  let bar = inside ? el.querySelector(":scope > .toolstrip") : (el.previousElementSibling?.classList.contains("toolstrip") ? el.previousElementSibling : null);
  const t = key && TOOLS[key];
  if (!t) { bar?.remove(); return; }
  if (!bar) {
    bar = document.createElement("div");
    bar.className = "toolstrip";
    if (inside) el.prepend(bar);
    else el.parentElement.insertBefore(bar, el);
  }
  const part = sub && t.parts?.[sub];
  const kind = real ? "real" : t.kind;
  bar.innerHTML = `<span class="ts-ic">${t.icon || "🧰"}</span><span class="ts-l">${t.kind === "none" ? "Activity" : "Tool"}:</span>
    <b class="ts-n">${esc(t.name)}</b>${part ? `<span class="ts-p">▸ ${esc(part[0])}</span>` : ""}
    ${real ? `<span class="ts-p">▸ Real tool mode: you work in the real ${esc(t.name)}, and answer here</span>` : ""}
    <span class="ts-k k-${kind}" title="${esc(KIND[kind][1])}">${KIND[kind][0]}</span>
    <button class="ts-i" title="What this tool is and where it's used on the job">ⓘ About this tool</button>`;
  bar.querySelector(".ts-i").onclick = () => toolInfo(key, sub);
}

export function toolInfo(key, sub) {
  const t = TOOLS[key];
  if (!t) return;
  const parts = t.parts ? Object.entries(t.parts) : [];
  const b = modal(`<div class="toolinfo"><div class="ti-h"><span class="ti-ic">${t.icon || "🧰"}</span><div><h2>${esc(t.name)}</h2>
      ${t.maker ? `<div class="muted small">Made by ${esc(t.maker)}</div>` : ""}</div><span class="ts-k k-${t.kind}">${KIND[t.kind][0]}</span></div>
    <p class="small muted">${esc(KIND[t.kind][1])}</p>
    <div class="label">What it is</div><p>${esc(t.what)}</p>
    <div class="label">On the job</div><p>${esc(t.job)}</p>
    <div class="label">${t.kind === "real" ? "Where it comes from" : "Getting the real thing"}</div><p>${esc(t.real)}</p>
    ${parts.length ? `<div class="label">Its parts in this game</div><table class="tbl small">${parts.map(([k, [n, d]]) =>
      `<tr class="${k === sub ? "on" : ""}"><td><b>${esc(n)}</b>${k === sub ? " ◀ you're here" : ""}</td><td>${esc(d)}</td></tr>`).join("")}</table>` : ""}
    <div class="row end"><button class="primary" id="ti-ok">Got it</button></div></div>`, { wide: parts.length > 0 });
  b.querySelector("#ti-ok").onclick = closeModal;
}
