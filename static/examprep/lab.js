// Exam Prep labs - the simulated tools inside lab-style PBQs (modes/examprep/labs.py builds the data).
//   console  - an analyst workstation shell: whois, nslookup, dig, host, ping, nmap (+ a few basics)
//   autopsy  - an Autopsy-style forensic browser: New Case wizard, Add Data Source + ingest modules, tree, result table, content viewer
// mountLab(host, sec, ctx): ctx.state is this lab's saved state (mutated in place), ctx.save() persists it,
// ctx.record(rec, value) fills the "auto" fields, ctx.readOnly is true when reviewing a submitted lab.
import { $, $$, esc } from "/static/core.js";
import { toolStrip } from "/static/tools.js";

export function mountLab(host, sec, ctx) {
  if (sec.tool === "console") consoleLab(host, sec.world, ctx);
  else autopsyLab(host, sec.world, ctx);
  toolStrip(host, sec.tool === "console" ? "terminal" : "autopsy");   // named just above the lab (host itself is redrawn by the lab)
}

// =================================================================== CONSOLE
function consoleLab(host, W, ctx) {
  const st = ctx.state;
  st.lines = st.lines || [{ t: "out", s: W.motd }];
  st.hist = st.hist || [];
  const prompt = `${W.user}@${W.host}:~$`;
  host.innerHTML = `<div class="lab-con"><div class="lab-bar"><span class="dot r"></span><span class="dot y"></span><span class="dot g"></span>
      <b>${esc(W.user)}@${esc(W.host)}</b><span class="muted small">simulated lab console</span></div>
    <div class="con-out" id="con-out"></div>
    <div class="con-in"><span class="con-p">${esc(prompt)}</span><input id="con-cmd" autocomplete="off" spellcheck="false" ${ctx.readOnly ? 'disabled placeholder="(lab submitted)"' : 'placeholder="type a command, e.g. help"'}></div></div>`;
  const out = $("#con-out", host), inp = $("#con-cmd", host);
  const paint = () => {
    out.innerHTML = st.lines.map((l) => l.t === "in" ? `<div class="ci"><span class="con-p">${esc(prompt)}</span> ${esc(l.s)}</div>` : `<pre class="co">${esc(l.s)}</pre>`).join("");
    out.scrollTop = out.scrollHeight;
  };
  paint();
  let hi = st.hist.length;
  inp.addEventListener("keydown", (e) => {
    if (e.key === "ArrowUp") { if (hi > 0) { hi--; inp.value = st.hist[hi]; } e.preventDefault(); return; }
    if (e.key === "ArrowDown") { if (hi < st.hist.length) { hi++; inp.value = st.hist[hi] || ""; } e.preventDefault(); return; }
    if (e.key !== "Enter") return;
    const cmd = inp.value.trim();
    inp.value = "";
    if (!cmd) { st.lines.push({ t: "in", s: "" }); paint(); return; }
    st.hist.push(cmd); hi = st.hist.length;
    if (cmd === "clear") st.lines = [];
    else {
      st.lines.push({ t: "in", s: cmd });
      const r = runCmd(cmd, W, st);
      if (r) st.lines.push({ t: "out", s: r });
    }
    if (/^(sudo\s+)?nmap\b/.test(cmd)) ctx.record("nmap", cmd.replace(/\s+/g, " "));
    if (st.lines.length > 400) st.lines = st.lines.slice(-400);
    paint();
    ctx.save();
  });
  out.addEventListener("click", () => inp.focus());
}

const ipRe = /^\d{1,3}(\.\d{1,3}){3}$/;

function resolve(W, name) {
  name = name.toLowerCase().replace(/\.$/, "");
  if (ipRe.test(name)) return name;
  return W.dns[name]?.A?.[0] || null;
}

function runCmd(cmd, W, st) {
  const tok = cmd.split(/\s+/);
  let c = tok[0].toLowerCase();
  if (c === "sudo") { tok.shift(); c = (tok[0] || "").toLowerCase(); if (!c) return "usage: sudo command"; }
  const args = tok.slice(1);
  switch (c) {
    case "help": return "Commands in this lab:\n  whois <domain>                 domain registration record\n  nslookup [-type=A|NS|MX] <name>  DNS lookup (also reverse lookups of an IP)\n" +
      "  dig [+short] <name> [A|NS|MX]  DNS lookup, dig style\n  host <name>                    short DNS lookup\n  ping [-c n] <host>             reachability check\n" +
      "  nmap [options] <target>        port scanner - supports -sS -sT -sV -sn -Pn -F -p <ports> --top-ports <n> -T0-5 -v --open\n" +
      "  ip a / ifconfig, whoami, hostname, history, clear";
    case "whoami": return W.user;
    case "hostname": return W.host;
    case "pwd": return `/home/${W.user}`;
    case "ls": return "Desktop  Documents  Downloads  scans";
    case "history": return st.hist.map((h, i) => `${String(i + 1).padStart(4)}  ${h}`).join("\n");
    case "ip": case "ifconfig": return `eth0: flags=4163<UP,BROADCAST,RUNNING,MULTICAST>  mtu 1500\n        inet ${W.me}  netmask 255.255.255.0  broadcast 192.0.2.255\n        ether 00:15:5d:4a:22:7e  txqueuelen 1000  (Ethernet)`;
    case "cat": return args[0] === "/etc/resolv.conf" ? `nameserver ${W.resolver}` : `cat: ${args[0] || ""}: No such file or directory`;
    case "echo": return args.join(" ");
    case "exit": case "logout": return "This is the lab console - close it with Submit when you're done.";
    case "zenmap": return "Zenmap isn't installed on this workstation. Zenmap is just a graphical front end for nmap - run nmap here with the same options.";
    case "whois": return whois(W, args);
    case "nslookup": return nslookup(W, args);
    case "dig": return dig(W, args);
    case "host": { const n = args[0]; if (!n) return "Usage: host <name>"; const ip = resolve(W, n);
      if (ipRe.test(n)) { const h = W.hosts[n]; return h?.name ? `${n.split(".").reverse().join(".")}.in-addr.arpa domain name pointer ${h.name}.` : `Host ${n.split(".").reverse().join(".")}.in-addr.arpa. not found: 3(NXDOMAIN)`; }
      if (!ip) return `Host ${n} not found: 3(NXDOMAIN)`;
      const rec = W.dns[n.toLowerCase()] || {};
      return `${n} has address ${ip}` + (rec.MX ? `\n${n} mail is handled by ${rec.MX.join(`\n${n} mail is handled by `)}` : ""); }
    case "ping": return ping(W, args);
    case "nmap": return nmap(W, args);
    default: return `${c}: command not found`;
  }
}

function whois(W, args) {
  const d = (args[0] || "").toLowerCase();
  if (!d) return "Usage: whois <domain>";
  if (ipRe.test(d)) return `NetRange:       ${d.split(".").slice(0, 3).join(".")}.0 - ${d.split(".").slice(0, 3).join(".")}.255\nNetName:        DOC-NET (documentation range)\nOrgName:        Example Hosting Co\nComment:        Simulated lab address space`;
  const parts = d.split(".");
  for (let i = 0; i < parts.length - 1; i++) {
    const k = parts.slice(i).join(".");
    if (W.whois[k]) return W.whois[k];
  }
  return `No match for "${d.toUpperCase()}".`;
}

function nslookup(W, args) {
  let type = "A";
  const rest = [];
  for (const a of args) { const m = a.match(/^-(?:type|query|q)=(\w+)$/i); if (m) type = m[1].toUpperCase(); else rest.push(a); }
  const name = (rest[0] || "").toLowerCase().replace(/\.$/, "");
  if (!name) return "Interactive mode isn't supported in this lab. Usage: nslookup [-type=A|NS|MX] <name>";
  const srv = rest[1] ? (resolve(W, rest[1]) || rest[1]) : W.resolver;
  const head = `Server:\t\t${srv}\nAddress:\t${srv}#53\n\n`;
  if (ipRe.test(name)) {
    const h = W.hosts[name];
    const arpa = name.split(".").reverse().join(".") + ".in-addr.arpa";
    return h?.name ? head + `Non-authoritative answer:\n${arpa}\tname = ${h.name}.` : head + `** server can't find ${arpa}: NXDOMAIN`;
  }
  const rec = W.dns[name];
  if (!rec) return head + `** server can't find ${name}: NXDOMAIN`;
  if (type === "NS") return rec.NS ? head + "Non-authoritative answer:\n" + rec.NS.map((n) => `${name}\tnameserver = ${n}.`).join("\n") : head + `*** Can't find ${name}: No answer`;
  if (type === "MX") return rec.MX ? head + "Non-authoritative answer:\n" + rec.MX.map((n) => `${name}\tmail exchanger = ${n}.`).join("\n") : head + `*** Can't find ${name}: No answer`;
  if (type === "A" || type === "ANY") return rec.A ? head + "Non-authoritative answer:\n" + rec.A.map((a) => `Name:\t${name}\nAddress: ${a}`).join("\n") : head + `*** Can't find ${name}: No answer`;
  return head + `*** Can't find ${name}: No answer`;
}

function dig(W, args) {
  const short = args.includes("+short");
  const rest = args.filter((a) => !a.startsWith("+") && !a.startsWith("@"));
  const name = (rest[0] || "").toLowerCase().replace(/\.$/, "");
  const type = (rest[1] || "A").toUpperCase();
  if (!name) return "Usage: dig [+short] <name> [A|NS|MX]";
  const rec = W.dns[name] || {};
  const vals = (rec[type] || []).map((v) => type === "A" ? v : v + ".");
  if (short) return vals.join("\n");
  const status = W.dns[name] ? "NOERROR" : "NXDOMAIN";
  return `; <<>> DiG 9.18.28 <<>> ${args.join(" ")}\n;; ->>HEADER<<- opcode: QUERY, status: ${status}\n\n;; QUESTION SECTION:\n;${name}.\t\t\tIN\t${type}\n` +
    (vals.length ? `\n;; ANSWER SECTION:\n${vals.map((v) => `${name}.\t\t300\tIN\t${type}\t${v}`).join("\n")}\n` : "") + `\n;; SERVER: ${W.resolver}#53(${W.resolver}) (UDP)`;
}

function ping(W, args) {
  const n = args.filter((a) => !a.startsWith("-") && !/^\d+$/.test(a))[0];
  if (!n) return "Usage: ping [-c count] <host>";
  const ip = resolve(W, n);
  if (!ip) return `ping: ${n}: Name or service not known`;
  const h = W.hosts[ip];
  if (!h) return `PING ${n} (${ip}) 56(84) bytes of data.\n\n--- ${n} ping statistics ---\n4 packets transmitted, 0 received, 100% packet loss, time 3062ms`;
  const t = () => (18 + Math.random() * 9).toFixed(1);
  return `PING ${n} (${ip}) 56(84) bytes of data.\n` + [1, 2, 3, 4].map((i) => `64 bytes from ${ip}: icmp_seq=${i} ttl=52 time=${t()} ms`).join("\n") +
    `\n\n--- ${n} ping statistics ---\n4 packets transmitted, 4 received, 0% packet loss, time 3004ms`;
}

function portSpec(spec) {
  if (spec === "-") return "all";
  const out = new Set();
  for (const part of spec.split(",")) {
    const p = part.replace(/^[TU]:/i, "");
    const m = p.match(/^(\d*)-(\d*)$/);
    if (m) { const a = +(m[1] || 1), b = +(m[2] || 65535); if (b - a > 70000) return null; for (let i = a; i <= b; i++) out.add(i); }
    else if (/^\d+$/.test(p)) out.add(+p);
    else return null;
  }
  return out;
}

function targets(W, t) {
  // returns { ips: [...], count: n } or { err }
  let m;
  if ((m = t.match(/^(\d{1,3}\.\d{1,3}\.\d{1,3})\.(?:0\/24|\*|0-255|1-254)$/))) {
    return { ips: Array.from({ length: 256 }, (_, i) => `${m[1]}.${i}`), count: 256 };
  }
  if ((m = t.match(/^(\d{1,3}(?:\.\d{1,3}){3})\/(\d+)$/))) {
    if (+m[2] === 32) return { ips: [m[1]], count: 1 };
    return { err: `This lab's nmap supports single hosts and /24 networks (got /${m[2]}).` };
  }
  if (ipRe.test(t)) return { ips: [t], count: 1 };
  const ip = resolve(W, t);
  if (!ip) return { err: `Failed to resolve "${t}".` };
  return { ips: [ip], count: 1, named: t };
}

function nmap(W, args) {
  if (!args.length) return "Nmap 7.95 ( https://nmap.org )\nUsage: nmap [Scan Type(s)] [Options] {target specification}\nType 'help' for the options this lab supports.";
  let ports = null, top = null, sv = false, sn = false, openOnly = false, verbose = false;
  const tgts = [];
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === "-p") { ports = portSpec(args[++i] || ""); if (ports === null) return "Error: bad port specification"; }
    else if (a.startsWith("-p") && a.length > 2) { ports = portSpec(a.slice(2)); if (ports === null) return "Error: bad port specification"; }
    else if (a === "--top-ports") { top = +args[++i]; if (!(top > 0)) return "Error: --top-ports needs a number greater than 0"; }
    else if (a.startsWith("--top-ports=")) { top = +a.split("=")[1]; if (!(top > 0)) return "Error: --top-ports needs a number greater than 0"; }
    else if (a === "-F") top = 100;
    else if (a === "-sV" || a === "-A") sv = true;
    else if (a === "-sn") sn = true;
    else if (a === "--open") openOnly = true;
    else if (/^-v+$/.test(a)) verbose = true;
    else if (/^-(sS|sT|Pn|n|O|T[0-5])$/.test(a) || a === "--reason") { /* accepted, no effect in the lab */ }
    else if (a === "-oN" || a === "-oX" || a === "-oG" || a === "-oA") i++;
    else if (a.startsWith("-")) return `nmap: unrecognized option '${a}' (this lab supports -sS -sT -sV -sn -Pn -F -p --top-ports -T0-5 -v --open)`;
    else tgts.push(a);
  }
  if (!tgts.length) return "WARNING: No targets were specified, so 0 hosts scanned.\nNmap done: 0 IP addresses (0 hosts up) scanned in 0.04 seconds";
  let set, label;
  if (ports === "all") { set = null; label = 65535; }
  else if (ports) { set = ports; label = ports.size; }
  else {
    const n = top || 1000;
    const known = new Set(W.top_ports.slice(0, Math.min(n, W.top_ports.length)));
    if (n > W.top_ports.length) Object.values(W.hosts).forEach((h) => Object.keys(h.ports).forEach((p) => known.add(+p)));
    set = known; label = n;
  }
  const now = new Date();
  let out = `Starting Nmap 7.95 ( https://nmap.org ) at ${now.toISOString().slice(0, 10)} ${now.toTimeString().slice(0, 5)} CST\n`;
  let total = 0, up = 0;
  for (const t of tgts) {
    const r = targets(W, t);
    if (r.err) { out += r.err + "\n"; continue; }
    total += r.count;
    for (const ip of r.ips) {
      const h = W.hosts[ip];
      if (!h) { if (r.count === 1) out += `Note: Host seems down. If it is really up, but blocking our ping probes, try -Pn\n`; continue; }
      up++;
      const name = h.name || (r.named && resolve(W, r.named) === ip ? r.named : "");
      out += `Nmap scan report for ${name ? `${name} (${ip})` : ip}\nHost is up (0.0${20 + (ip.length * 7) % 60}s latency).\n`;
      if (sn) continue;
      const open = Object.entries(h.ports).filter(([p]) => set === null || set.has(+p)).sort((a, b) => +a[0] - +b[0]);
      const shown = label - open.length;
      if (!open.length) { out += `All ${label} scanned ports on ${name || ip} are in ignored states.\nNot shown: ${label} filtered tcp ports (no-response)\n\n`; continue; }
      if (!openOnly || verbose) out += `Not shown: ${shown} filtered tcp ports (no-response)\n`;
      const rows = open.map(([p, [svc, ver]]) => [`${p}/tcp`, "open", svc, sv ? ver : ""]);
      const w0 = Math.max(8, ...rows.map((r) => r[0].length + 1)), w2 = Math.max(8, ...rows.map((r) => r[2].length + 1));
      out += `${"PORT".padEnd(w0)}STATE ${"SERVICE".padEnd(w2)}${sv ? "VERSION" : ""}\n` + rows.map((r) => `${r[0].padEnd(w0)}${r[1].padEnd(6)}${r[2].padEnd(w2)}${r[3]}`.trimEnd()).join("\n") + "\n\n";
    }
  }
  if (sv && up) out += "Service detection performed. Please report any incorrect results at https://nmap.org/submit/ .\n";
  return out + `Nmap done: ${total} IP address${total === 1 ? "" : "es"} (${up} host${up === 1 ? "" : "s"} up) scanned in ${(2 + total * 0.05 + (set ? set.size : 600) * 0.01).toFixed(2)} seconds`;
}

// =================================================================== AUTOPSY
const GB = 1024 ** 3, MB = 1024 ** 2;
const human = (n) => n >= GB ? `${(n / GB).toFixed(1)} GB` : n >= MB ? `${(n / MB).toFixed(1)} MB` : n >= 1024 ? `${(n / 1024).toFixed(1)} KB` : `${n} B`;
const EXT = { Images: ["jpg", "jpeg", "png", "gif", "bmp"], Videos: ["mp4", "mov", "avi", "wmv"], Audio: ["mp3", "wav", "m4a"], Archives: ["zip", "7z", "rar", "cab"],
  "Documents": ["docx", "doc", "pdf", "txt", "csv", "xlsx", "rtf"], Executable: ["exe", "dll", "msi"] };

function autopsyLab(host, W, ctx) {
  const st = ctx.state;
  st.open = st.open || { ds: true, views: true, results: true };
  const files = W.files.map((f, i) => ({ ...f, i, name: f.path.split("/").pop(), ext: (f.path.split(".").pop() || "").toLowerCase() }));
  const has = (m) => !!st.ds && st.ds.modules.includes(m);

  const draw = () => {
    host.innerHTML = `<div class="lab-ap">
      <div class="ap-title">🔎 Autopsy 4.21.0${st.case ? ` - ${esc(st.case.name)}` : ""}<span class="muted small">simulated lab</span></div>
      <div class="ap-tools">
        <button class="mini" data-a="newcase" ${ctx.readOnly ? "disabled" : ""}>📁 New Case</button>
        <button class="mini" data-a="addds" ${!st.case || ctx.readOnly ? "disabled" : ""}>➕ Add Data Source</button>
        <button class="mini" data-a="close" ${!st.case || ctx.readOnly ? "disabled" : ""}>✖ Close Case</button>
        <span class="grow"></span>${st.case ? `<span class="muted small">Case ${esc(st.case.num || "-")} · ${esc(st.case.examiner || "no examiner")} · ${esc(st.case.dir)}</span>` : ""}</div>
      ${!st.case ? `<div class="ap-welcome"><h3>Welcome to Autopsy</h3><p class="muted">No case is open.</p>
          <button class="primary" data-a="newcase" ${ctx.readOnly ? "disabled" : ""}>📁 New Case</button><button disabled>📂 Open Recent Case</button></div>`
        : `<div class="ap-main"><div class="ap-tree" id="ap-tree">${treeHtml()}</div>
          <div class="ap-right"><div class="ap-table" id="ap-table">${tableHtml()}</div><div class="ap-view" id="ap-view">${viewerHtml()}</div></div></div>`}
      ${st.wiz ? wizHtml() : ""}</div>`;
    wire();
  };

  // ---------------------------------------------------------------- tree
  const node = (id, label, kids, count) => ({ id, label, kids, count });
  function tree() {
    if (!st.ds) return [node("ds", "Data Sources", [], null), node("views", "Views", [], null), node("results", "Results", [], null)];
    const dirs = {};
    files.filter((f) => f.path.startsWith("/vol2/")).forEach((f) => {
      const parts = f.path.split("/").slice(2, -1);
      for (let i = 1; i <= parts.length; i++) dirs["/vol2/" + parts.slice(0, i).join("/")] = true;
    });
    const dirKids = (base) => Object.keys(dirs).filter((d) => d.startsWith(base + "/") && !d.slice(base.length + 1).includes("/")).sort()
      .map((d) => node("dir:" + d, d.split("/").pop(), dirKids(d)));
    const imgName = W.image.split("\\").pop();
    const ftOK = has("File Type Identification");
    const byExt = Object.keys(EXT).map((k) => node("ext:" + k, k, [], ftOK ? files.filter((f) => EXT[k].includes(f.ext)).length : 0));
    const sizes = [["50 - 200MB", 50 * MB, 200 * MB], ["200MB - 1GB", 200 * MB, GB], ["1GB+", GB, Infinity]];
    const ra = has("Recent Activity");
    const ex = [["exif", "EXIF Metadata", has("EXIF Parser") ? W.exif.length : null], ["programs", "Installed Programs", ra ? W.programs.length : null],
      ["recent", "Recent Documents", ra ? W.recent_docs.length : null], ["bookmarks", "Web Bookmarks", ra ? W.web_bookmarks.length : null],
      ["downloads", "Web Downloads", ra ? W.web_downloads.length : null], ["history", "Web History", ra ? W.web_history.length : null],
      ["search", "Web Search", ra ? W.web_search.length : null]].filter((x) => x[2] != null).map(([k, l, n]) => node("art:" + k, l, [], n));
    const kw = has("Keyword Search") ? Object.entries(W.keywords).map(([k, v]) => node("kw:" + k, k, [], v.length)) : [];
    return [
      node("ds", "Data Sources", [node("img", imgName, [node("vol1", "vol1 (Unallocated: 0-2047)", []), node("dir:/vol2", "vol2 (NTFS / exFAT (0x07): 2048-209715199)", dirKids("/vol2"))])]),
      node("views", "Views", [node("ft", "File Types", [node("ftext", "By Extension", byExt)]), node("del", "Deleted Files", [], 0),
        node("fsize", "File Size", sizes.map(([l, a, b]) => node(`size:${a}:${b}`, l, [], files.filter((f) => f.size >= a && f.size < b).length)))]),
      node("results", "Results", [node("ec", "Extracted Content", ex), ...(kw.length ? [node("kwh", "Keyword Hits", kw)] : []),
        ...(has("Hash Lookup") ? [node("hash", "Hashset Hits", [], W.hashset.length)] : [])]),
    ];
  }
  function treeHtml() {
    const rec = (n, d) => {
      const kids = n.kids || [];
      const op = !!st.open[n.id];
      return `<div class="tn ${st.sel === n.id ? "on" : ""}" data-n="${esc(n.id)}" style="padding-left:${6 + d * 14}px">
        <span class="tw" data-t="${esc(n.id)}">${kids.length ? (op ? "▾" : "▸") : "·"}</span>${esc(n.label)}${n.count != null ? ` <span class="muted">(${n.count})</span>` : ""}</div>
        ${op ? kids.map((k) => rec(k, d + 1)).join("") : ""}`;
    };
    return tree().map((n) => rec(n, 0)).join("") + (st.ds ? "" : `<div class="muted small pad">No data source yet - use ➕ Add Data Source.</div>`);
  }

  // ---------------------------------------------------------------- result table
  function rowsFor(id) {
    if (!id) return null;
    const ftbl = (list) => ({ cols: ["Name", "Size", "Modified Time", "Location"], rows: list.map((f) => ({ file: f.i, cells: [f.name, human(f.size), f.mod, f.path.slice(1)] })) });
    if (id.startsWith("dir:")) {
      const base = id.slice(4);
      const sub = new Set(), here = [];
      files.forEach((f) => { if (!f.path.startsWith(base + "/")) return; const rest = f.path.slice(base.length + 1); if (rest.includes("/")) sub.add(rest.split("/")[0]); else here.push(f); });
      const t = ftbl(here);
      t.rows = [...[...sub].sort().map((s) => ({ dir: base + "/" + s, cells: ["📁 " + s, "", "", (base + "/" + s).slice(1)] })), ...t.rows];
      return t;
    }
    if (id.startsWith("ext:")) {
      if (!has("File Type Identification")) return { msg: "No results. File types come from the File Type Identification ingest module, which wasn't run on this data source." };
      return ftbl(files.filter((f) => EXT[id.slice(4)].includes(f.ext)));
    }
    if (id.startsWith("size:")) { const [, a, b] = id.split(":"); return ftbl(files.filter((f) => f.size >= +a && f.size < (b === "Infinity" ? Infinity : +b)).sort((x, y) => y.size - x.size)); }
    if (id === "del") return { msg: "No deleted files were found on this data source." };
    if (id === "hash") return { msg: "No hash set hits. (No file matched a known-bad hash set.)" };
    if (id.startsWith("kw:")) return { cols: ["Keyword hit", "Source file"], rows: W.keywords[id.slice(3)].map((k) => ({ file: files.find((f) => f.path === k.file)?.i, cells: [k.hit, k.file.slice(1)] })) };
    const art = {
      exif: { cols: ["Source File", "Device Make", "Device Model", "Date Taken", "Latitude", "Longitude"], rows: W.exif.map((e) => ({ file: files.find((f) => f.name === e.file)?.i, cells: [e.file, e.make, e.model, e.taken, String(e.lat), String(e.lon)] })) },
      programs: { cols: ["Program Name"], rows: W.programs.map((p) => ({ cells: [p] })) },
      recent: { cols: ["Path"], rows: W.recent_docs.map((p) => ({ file: files.find((f) => f.path === p)?.i, cells: [p.slice(1)] })) },
      bookmarks: { cols: ["Title", "URL"], rows: W.web_bookmarks.map((b) => ({ cells: [b.title, b.url] })) },
      downloads: { cols: ["Path", "URL"], rows: W.web_downloads.map((d) => ({ file: files.find((f) => f.path === d.path)?.i, cells: [d.path.slice(1), d.url] })) },
      history: { cols: ["URL", "Title", "Date Accessed"], rows: W.web_history.map((h) => ({ cells: [h.url, h.title, h.date] })) },
      search: { cols: ["Text", "Program Name", "Date Accessed"], rows: W.web_search.map((s) => ({ cells: [s.text, s.engine, s.date] })) },
    }[id.slice(4)];
    if (art) return art;
    return { msg: "Select a folder, view or result in the tree to list its contents here." };
  }
  function tableHtml() {
    const t = rowsFor(st.sel);
    if (!t) return `<div class="muted pad small">Select an item in the tree on the left.</div>`;
    if (t.msg) return `<div class="muted pad small">${esc(t.msg)}</div>`;
    if (!t.rows.length) return `<div class="muted pad small">No items.</div>`;
    return `<table class="ap-t"><tr>${t.cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr>${t.rows.map((r, k) =>
      `<tr class="${r.file != null && r.file === st.file ? "on" : ""}" data-r="${k}">${r.cells.map((c) => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</table>`;
  }

  // ---------------------------------------------------------------- content viewer
  function hexdump(f) {
    let bytes;
    if (f.kind === "text") bytes = [...new TextEncoder().encode(f.text)].slice(0, 256);
    else {
      const head = { image: [0xff, 0xd8, 0xff, 0xe1, 0x00, 0x18, 0x45, 0x78, 0x69, 0x66, 0x00, 0x00], exe: [0x4d, 0x5a, 0x90, 0x00, 0x03, 0x00, 0x00, 0x00, 0x04, 0x00],
        pdf: [0x25, 0x50, 0x44, 0x46, 0x2d, 0x31, 0x2e, 0x37], doc: [0x50, 0x4b, 0x03, 0x04, 0x14, 0x00, 0x06, 0x00], video: [0x00, 0x00, 0x00, 0x20, 0x66, 0x74, 0x79, 0x70, 0x69, 0x73, 0x6f, 0x6d] }[f.kind] || [];
      let x = f.size % 9973 + 7;
      bytes = head.concat(Array.from({ length: 256 - head.length }, () => (x = (x * 1103515245 + 12345) % 2147483648) % 256));
    }
    const lines = [];
    for (let o = 0; o < bytes.length; o += 16) {
      const b = bytes.slice(o, o + 16);
      lines.push(`0x${o.toString(16).padStart(8, "0")}: ${b.map((v) => v.toString(16).padStart(2, "0")).join(" ").padEnd(48)}  ${b.map((v) => v >= 32 && v < 127 ? String.fromCharCode(v) : ".").join("")}`);
    }
    return lines.join("\n");
  }
  function viewerHtml() {
    const f = st.file != null ? files[st.file] : null;
    const tabs = ["Hex", "Text", "Application", "File Metadata"];
    const tab = st.tab || "Text";
    let body = `<div class="muted small pad">Select a file in the table above to view it here.</div>`;
    if (f) {
      if (tab === "Hex") body = `<pre class="ap-pre">${esc(hexdump(f))}</pre>`;
      else if (tab === "Text") body = f.kind === "text" ? `<pre class="ap-pre">${esc(f.text)}</pre>` : f.kind === "doc" || f.kind === "pdf" ? `<pre class="ap-pre">${esc(f.text)}</pre>`
        : `<div class="muted small pad">No readable text in this ${f.kind === "binary" ? "file - it looks like random data (high entropy)" : f.kind + " file"}. Try the Hex or Application tab.</div>`;
      else if (tab === "Application") body = f.kind === "image" ? `<div class="ap-img"><div class="ap-photo">🖼️</div><div>${esc(f.text)}</div></div>`
        : f.kind === "video" ? `<div class="ap-img"><div class="ap-photo">🎞️</div><div>Video file - no preview in this lab.</div></div>`
        : `<div class="muted small pad">No application viewer for this file type. ${f.kind === "binary" ? "Autopsy couldn't identify the format." : ""}</div>`;
      else body = `<table class="ap-t meta">${[["Name", f.path.slice(1)], ["Type", "File System"], ["Size", `${f.size.toLocaleString()} bytes (${human(f.size)})`], ["Modified", f.mod],
        ["MIME Type", { image: "image/jpeg", text: f.ext === "csv" ? "text/csv" : "text/plain", exe: "application/x-dosexec", pdf: "application/pdf", doc: "application/vnd.openxmlformats-officedocument.wordprocessingml.document", video: "video/mp4" }[f.kind] || "application/octet-stream"]]
        .map(([k, v]) => `<tr><th>${k}</th><td>${esc(v)}</td></tr>`).join("")}</table>`;
    }
    return `<div class="ap-tabs">${tabs.map((t) => `<button class="${t === tab ? "on" : ""}" data-tab="${t}">${t}</button>`).join("")}${f ? `<span class="muted small">${esc(f.name)}</span>` : ""}</div><div class="ap-vbody">${body}</div>`;
  }

  // ---------------------------------------------------------------- wizards
  function wizHtml() {
    const w = st.wiz, F = w.form;
    const inp = (k, label, ph = "") => `<label class="ap-f"><span>${label}</span><input data-w="${k}" value="${esc(F[k] || "")}" placeholder="${esc(ph)}" spellcheck="false" autocomplete="off"></label>`;
    let title, body, nextL = "Next >";
    if (w.kind === "case" && w.step === 1) { title = "New Case Information"; body = `${inp("name", "Case Name:")}${inp("dir", "Base Directory:", "e.g. C:\\Cases")}
        <label class="ap-f"><span>Case Type:</span><span><label><input type="radio" checked> Single-User</label> <label class="muted"><input type="radio" disabled> Multi-User</label></span></label>
        <div class="muted small">Case data will be stored in: ${esc((F.dir || "").replace(/\\$/, ""))}${F.dir ? "\\" : ""}${esc(F.name || "")}</div>`; }
    else if (w.kind === "case") { title = "Optional Information"; nextL = "Finish"; body = `${inp("num", "Case Number:")}${inp("examiner", "Examiner Name:")}${inp("phone", "Phone:")}${inp("email", "Email:")}`; }
    else if (w.step === 1) { title = "Select Data Source Type"; body = ["Disk Image or VM File", "Local Disk", "Logical Files", "Unallocated Space Image File"].map((t, i) =>
        `<label class="ap-radio"><input type="radio" name="dst" value="${i}" ${(F.type ?? 0) == i ? "checked" : ""}> ${t}</label>`).join(""); }
    else if (w.step === 2) { title = "Select Data Source"; body = `${inp("path", "Path:", "e.g. E:\\evidence\\image.vhd")}<button class="mini" data-a="browse">Browse…</button>
        ${w.browse ? `<div class="ap-browse"><div class="muted small">E:\\evidence</div>${["wh2-ws04.vhd", "chain_of_custody.pdf", "hashes.txt"].map((n) => `<div class="ap-bf" data-p="E:\\evidence\\${n}">📄 ${n}</div>`).join("")}</div>` : ""}
        <label class="ap-f"><span>Time zone:</span><select disabled><option>(GMT-6:00) America/Chicago</option></select></label>`; }
    else if (w.step === 3) { title = "Configure Ingest"; body = `<div class="row"><button class="mini" data-a="selall">Select All</button><button class="mini" data-a="deselall">Deselect All</button></div>
        <div class="ap-mods">${W.modules.map((m) => `<label><input type="checkbox" data-m="${esc(m)}" ${F.mods.includes(m) ? "checked" : ""}> ${esc(m)}</label>`).join("")}</div>`; }
    else { title = "Add Data Source"; nextL = "Finish"; body = `<p>Data source added. Ingest ${w.done ? "finished" : "is running…"}</p><div class="ap-prog"><span style="width:${w.done ? 100 : 35}%"></span></div>
        <div class="muted small">Modules: ${esc(F.mods.join(", ") || "none")}</div>`; }
    return `<div class="ap-wiz"><div class="ap-wbox"><div class="ap-wt">${esc(title)}</div><div class="ap-wb">${body}</div>
      ${w.err ? `<div class="bad small">${esc(w.err)}</div>` : ""}
      <div class="row end">${w.step > 1 && !(w.kind === "ds" && w.step === 4) ? `<button data-a="back">< Back</button>` : ""}<button class="primary" data-a="next" ${w.kind === "ds" && w.step === 4 && !w.done ? "disabled" : ""}>${nextL}</button>
      ${w.kind === "ds" && w.step === 4 ? "" : `<button data-a="cancel">Cancel</button>`}</div></div></div>`;
  }
  function wizNext() {
    const w = st.wiz, F = w.form;
    w.err = "";
    if (w.kind === "case" && w.step === 1) {
      if (!F.name) { w.err = "Enter a case name."; return; }
      if (/[\\/:*?"<>|]/.test(F.name)) { w.err = "The case name can't contain \\ / : * ? \" < > |"; return; }
      if (!/^[a-zA-Z]:\\/.test(F.dir || "")) { w.err = "Enter a base directory, e.g. D:\\Cases"; return; }
      w.step = 2; return;
    }
    if (w.kind === "case") {
      st.case = { name: F.name.trim(), dir: F.dir.trim(), num: (F.num || "").trim(), examiner: (F.examiner || "").trim() };
      st.ds = null; st.sel = null; st.file = null;
      ctx.record("case_name", st.case.name); ctx.record("case_num", st.case.num); ctx.record("base_dir", st.case.dir);
      st.wiz = { kind: "ds", step: 1, form: { type: 0, path: "", mods: [...W.modules] } };          // Autopsy opens Add Data Source right after
      return;
    }
    if (w.step === 1) { if (+F.type !== 0) { w.err = "This lab's evidence is a disk image - choose 'Disk Image or VM File'."; return; } w.step = 2; return; }
    if (w.step === 2) {
      const p = (F.path || "").trim();
      if (p.toLowerCase() !== W.image.toLowerCase()) { w.err = p.toLowerCase().endsWith(".vhd") || !p ? `File not found: ${p || "(empty)"}` : "That isn't a disk image - pick the .vhd file."; return; }
      w.step = 3; return;
    }
    if (w.step === 3) {
      st.ds = { image: F.path.trim(), modules: [...F.mods] };
      ctx.record("image", st.ds.image);
      ctx.record("modules", W.modules.filter((m) => F.mods.includes(m)).join(", "));
      w.step = 4; w.done = false;
      setTimeout(() => { if (st.wiz && st.wiz.step === 4) { st.wiz.done = true; draw(); } }, 1400);
      return;
    }
    st.wiz = null; st.open.ds = st.open.img = st.open["dir:/vol2"] = true;
  }

  // ---------------------------------------------------------------- events
  function wire() {
    $$("[data-a]", host).forEach((b) => b.onclick = () => {
      const a = b.dataset.a;
      if (a === "newcase") {
        st.wiz = { kind: "case", step: 1, form: { name: "", dir: "", num: "", examiner: "" } };
      } else if (a === "addds") st.wiz = { kind: "ds", step: 1, form: { type: 0, path: "", mods: [...W.modules] } };
      else if (a === "close") { st.case = null; st.ds = null; st.sel = null; st.file = null; }
      else if (a === "cancel") st.wiz = null;
      else if (a === "back") { st.wiz.step--; st.wiz.err = ""; }
      else if (a === "next") wizNext();
      else if (a === "browse") st.wiz.browse = !st.wiz.browse;
      else if (a === "selall") st.wiz.form.mods = [...W.modules];
      else if (a === "deselall") st.wiz.form.mods = [];
      ctx.save(); draw();
    });
    $$("[data-w]", host).forEach((i) => i.oninput = () => { st.wiz.form[i.dataset.w] = i.value; const hint = i.closest(".ap-wb")?.querySelector(".muted.small");
      if (hint && st.wiz.kind === "case" && st.wiz.step === 1) hint.textContent = `Case data will be stored in: ${(st.wiz.form.dir || "").replace(/\\$/, "")}${st.wiz.form.dir ? "\\" : ""}${st.wiz.form.name || ""}`; });
    $$("input[name=dst]", host).forEach((r) => r.onchange = () => { st.wiz.form.type = +r.value; });
    $$(".ap-bf", host).forEach((x) => x.onclick = () => { st.wiz.form.path = x.dataset.p; st.wiz.browse = false; draw(); });
    $$("input[data-m]", host).forEach((c) => c.onchange = () => { const m = c.dataset.m, F = st.wiz.form; F.mods = c.checked ? [...new Set([...F.mods, m])] : F.mods.filter((x) => x !== m); });
    $$(".tn", host).forEach((n) => n.onclick = (e) => {
      const id = n.dataset.n;
      if (e.target.classList.contains("tw")) st.open[id] = !st.open[id];
      else { st.sel = id; st.file = null; if (!st.open[id]) st.open[id] = true; }
      ctx.save(); draw();
    });
    const t = rowsFor(st.sel);
    $$(".ap-t tr[data-r]", host).forEach((tr) => tr.onclick = () => {
      const r = t.rows[+tr.dataset.r];
      if (r.dir) { st.sel = "dir:" + r.dir; st.open[st.sel] = true; let p = r.dir; while (p.includes("/vol2/")) { p = p.slice(0, p.lastIndexOf("/")); st.open["dir:" + p] = true; } st.file = null; }
      else if (r.file != null) { st.file = r.file; if (!st.tab) st.tab = files[r.file].kind === "image" ? "Application" : "Text"; }
      ctx.save(); draw();
    });
    $$("[data-tab]", host).forEach((b) => b.onclick = () => { st.tab = b.dataset.tab; ctx.save(); draw(); });
  }

  draw();
}
