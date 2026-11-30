// Help Desk - Remote Support: take over the user's PC. Command prompt + Windows-style tool tabs.
import { $, $$, esc, toast, confirmBox } from "/static/core.js";
import { toolStrip } from "/static/tools.js";
import { S, hd, when } from "./ctx.js";
import { go, sessionChanged, drawCtx } from "./app.js";

const TABS = [["overview", "🖥️ Overview"], ["cmd", "⌨️ Command"], ["tasks", "📊 Task Manager"], ["services", "⚙️ Services"], ["printers", "🖨️ Printers"],
  ["storage", "💾 Storage"], ["apps", "📦 Apps"], ["network", "🌐 Network"], ["events", "📜 Events"], ["browser", "🧩 Browser"], ["files", "📁 Files"], ["security", "🛡️ Security"]];
let PC = null, REMOTE = null;

export async function page(el, arg) {
  const s = S.sess.session;
  if (!s.remote || (arg?.computer && arg.computer !== s.remote.computer)) return connectScreen(el, arg);
  try {
    const r = await hd("remote_view");
    PC = r.pc; REMOTE = r.remote;
  } catch (e) { s.remote = null; return connectScreen(el, arg); }
  draw(el);
}

async function connectScreen(el, arg) {
  toolStrip(el, "remote");
  const s = S.sess.session;
  let pcs = [];
  if (s.kind === "practice") pcs = (await hd("dir", { q: "" })).computers;
  const t = s.kind === "practice" ? null : S.sess.tickets.find((x) => x.id === s.active);
  const target = arg?.computer || t?.computer;
  el.innerHTML = `<div class="pad rs-connect"><h1>🖥️ Remote Support</h1>
    <p class="muted">Take control of a user's PC to troubleshoot it. Always ask permission first - their screen may show patient data. If the PC has no network, the session runs in <b>guided mode</b>: the user types what you tell them and reads back the output.</p>
    ${s.kind === "practice" ? `<div class="row"><select id="rs-pc">${pcs.map((c) => `<option value="${c.name}" ${c.name === target ? "selected" : ""}>${c.name} - ${esc(c.user)} (${esc(c.site)})</option>`).join("")}</select><button class="primary" id="rs-go">Connect</button></div>`
      : t ? (t.result ? `<p>This ticket is closed.</p>` : target ? `<div class="rs-card"><div><b>${esc(target)}</b><div class="muted small">${esc(t.caller)} · ticket ${esc(t.id)}</div></div><button class="primary" id="rs-go">Connect</button></div>` : `<p>This ticket has no PC to connect to.</p>`)
      : `<p>Open a ticket first.</p>`}</div>`;
  $("#rs-go", el)?.addEventListener("click", async () => {
    const name = s.kind === "practice" ? $("#rs-pc", el).value : target;
    try {
      let r = await hd("remote_connect", { computer: name });
      if (r.need_consent) {
        if (!(await confirmBox("You haven't asked the user for permission to connect (Tickets ▸ Talk ▸ 'Ask permission to connect remotely'). Connect anyway? It will be noted on the ticket.", "Connect anyway", "Go back and ask"))) return go("tickets");
        r = await hd("remote_connect", { computer: name, force: true });
      }
      PC = r.pc; REMOTE = r.remote;
      S.terminal = "";
      await sessionChanged();
      draw(el);
    } catch (e) { toast("Remote Support", e.message, "bad", 8000); }
  });
}

function draw(el) {
  el.innerHTML = `<div class="rs"><div class="rs-bar"><span class="rs-pc">🖥️ <b>${esc(PC.name)}</b></span><span class="muted small">${esc(PC.user_name)} · ${esc(PC.site)} · ${esc(PC.model)}</span>
      <span class="net net-${PC.net}">${{ ok: "● Corporate network", guest: "● Internet only", down: "● No network", apipa: "● No DHCP address", isolated: "● Isolated", conflict: "● IP conflict" }[PC.net] || PC.net}</span>
      ${REMOTE.guided ? `<span class="pill warn" title="No network - the user is typing what you tell them">📞 Guided mode</span>` : `<span class="pill ok">Remote control</span>`}
      <span class="grow"></span><button class="mini" id="rs-rst">⟳ Restart PC</button><button class="mini danger ghost" id="rs-dc">Disconnect</button></div>
    <div class="rs-tabs">${TABS.map(([k, l]) => `<button class="${S.rtab === k ? "on" : ""}" data-rt="${k}">${l}</button>`).join("")}</div>
    <div class="rs-body" id="rs-body"></div></div>`;
  toolStrip(el, "remote", S.rtab);
  $$("[data-rt]", el).forEach((b) => b.onclick = () => { S.rtab = b.dataset.rt; localStorage.setItem("hd.rtab", S.rtab); draw(el); });
  $("#rs-dc", el).onclick = async () => { await hd("remote_disconnect"); await sessionChanged(); PC = null; page(el); };
  $("#rs-rst", el).onclick = async () => { if (await confirmBox(`Restart ${PC.name}? Tell the user first - unsaved work is lost.`, "Restart")) act(el, "restart", {}); };
  const body = $("#rs-body", el);
  (VIEWS[S.rtab] || VIEWS.overview)(body, el);
}

async function act(el, a, args) {
  try {
    const r = await hd("remote_act", { act: a, args });
    toast(r.res.ok ? "Done" : "Problem", r.res.msg, r.res.ok ? "good" : "warn", 7000);
    if (r.pc) { PC = r.pc; REMOTE = r.remote; draw(el); }
    else { await sessionChanged(); page(el); }
  } catch (e) { toast("Remote Support", e.message, "bad"); }
}

const VIEWS = {
  overview(b) {
    const ad = PC.adapters.find((a) => a.enabled && a.connected);
    b.innerHTML = `<div class="two"><table class="kv"><tr><td>Computer</td><td class="mono">${esc(PC.name)}</td></tr><tr><td>User</td><td>${esc(PC.user_name)} (${esc(PC.user)})</td></tr>
        <tr><td>OS</td><td>${esc(PC.os)}</td></tr><tr><td>Model / serial</td><td>${esc(PC.model)} · <span class="mono">${esc(PC.serial)}</span></td></tr>
        <tr><td>Uptime</td><td>${PC.uptime_h >= 48 ? `<b class="warn">${Math.round(PC.uptime_h / 24)} days</b>` : `${PC.uptime_h} hours`}</td></tr>
        <tr><td>OU</td><td class="mono small">${esc(PC.ou)}</td></tr><tr><td>IP address</td><td class="mono">${esc(ad?.ip || "none")}</td></tr>
        <tr><td>Disk C:</td><td>${PC.disk.free} GB free of ${PC.disk.size} GB</td></tr><tr><td>Clock</td><td>${new Date(Date.now() + PC.time_offset * 1000).toLocaleTimeString()} <span class="muted small">(your clock: ${new Date().toLocaleTimeString()})</span></td></tr>
        <tr><td>VPN client</td><td>${esc(PC.vpn.version)}${PC.vpn.last_error ? ` · <span class="bad small">${esc(PC.vpn.last_error)}</span>` : ""}</td></tr></table>
      <div class="muted small"><p><b>Tip:</b> start with the facts - uptime, disk, IP address - then go to the tab that matches the problem. The <b>Command</b> tab accepts cmd and PowerShell commands (type <code>help</code>).</p></div></div>`;
  },
  cmd(b) {
    b.innerHTML = `<div class="term"><pre class="term-out" id="t-out">${esc(S.terminal || `Microsoft Windows [Version 10.0.22631]\n(c) Microsoft Corporation. All rights reserved.\n${REMOTE.guided ? "\n[Guided mode - the user is typing these for you and reading back the output]\n" : ""}\nType help for the supported commands.\n`)}</pre>
      <div class="term-in"><span class="mono">C:\\Users\\${esc(PC.user)}&gt;</span><input id="t-in" autocomplete="off" spellcheck="false" placeholder="ipconfig /all"></div></div>`;
    const out = $("#t-out", b), inp = $("#t-in", b);
    out.scrollTop = out.scrollHeight;
    let hi = S.termHist.length;
    inp.focus();
    inp.onkeydown = async (e) => {
      if (e.key === "ArrowUp") { hi = Math.max(0, hi - 1); inp.value = S.termHist[hi] || ""; e.preventDefault(); return; }
      if (e.key === "ArrowDown") { hi = Math.min(S.termHist.length, hi + 1); inp.value = S.termHist[hi] || ""; e.preventDefault(); return; }
      if (e.key !== "Enter") return;
      const line = inp.value.trim();
      inp.value = "";
      if (!line) return;
      S.termHist.push(line); hi = S.termHist.length;
      if (line.toLowerCase() === "cls" || line.toLowerCase() === "clear") { S.terminal = ""; out.textContent = ""; return; }
      if (!S.terminal) S.terminal = out.textContent;
      S.terminal += `\nC:\\Users\\${PC.user}>${line}\n`;
      out.textContent = S.terminal + "…";
      try {
        const r = await hd("remote_cmd", { line });
        S.terminal += r.out + "\n";
        if (!r.remote) { S.terminal += "\n[Session ended]\n"; await sessionChanged(); }
        else if (r.guided !== REMOTE.guided) { REMOTE.guided = r.guided; drawCtx(); }
      } catch (err) { S.terminal += err.message + "\n"; }
      S.terminal = S.terminal.slice(-60000);
      out.textContent = S.terminal;
      out.scrollTop = out.scrollHeight;
    };
  },
  tasks(b, el) {
    b.innerHTML = `<div class="label">Processes</div><table class="tbl"><tr><th>Name</th><th>PID</th><th>Status</th><th>CPU</th><th>Memory</th><th></th></tr>${PC.processes.map((p) => `<tr class="${p.cpu > 50 ? "hot" : ""} ${p.status !== "Running" ? "warnrow" : ""}">
        <td class="mono">${esc(p.name)}${p.path ? `<div class="muted small">${esc(p.path)}</div>` : ""}</td><td>${p.pid}</td><td>${esc(p.status)}</td><td>${p.cpu}%</td><td>${p.mem >= 1000 ? (p.mem / 1000).toFixed(1) + " GB" : p.mem + " MB"}</td>
        <td><button class="mini" data-kill="${p.pid}">End task</button></td></tr>`).join("")}</table>
      <div class="label">Startup apps</div><table class="tbl"><tr><th>Name</th><th>Publisher</th><th>Impact</th><th>Status</th><th></th></tr>${PC.startup.map((s) => `<tr><td>${esc(s.name)}</td><td>${esc(s.publisher)}</td><td>${esc(s.impact)}</td><td>${s.enabled ? "Enabled" : "Disabled"}</td>
        <td><button class="mini" data-st="${esc(s.name)}">${s.enabled ? "Disable" : "Enable"}</button></td></tr>`).join("")}</table>`;
    $$("[data-kill]", b).forEach((x) => x.onclick = () => act(el, "proc_kill", { pid: +x.dataset.kill }));
    $$("[data-st]", b).forEach((x) => x.onclick = () => act(el, "startup_toggle", { name: x.dataset.st }));
  },
  services(b, el) {
    b.innerHTML = `<table class="tbl"><tr><th>Name</th><th>Display name</th><th>Status</th><th>Startup type</th><th></th></tr>${PC.services.map((s) => `<tr class="${s.status !== "Running" && s.start === "Automatic" ? "warnrow" : ""}">
      <td class="mono">${esc(s.name)}</td><td>${esc(s.display)}</td><td>${s.status === "Running" ? "Running" : `<b>${esc(s.status)}</b>`}</td>
      <td><select data-stype="${esc(s.name)}">${["Automatic", "Manual", "Disabled"].map((x) => `<option ${x === s.start ? "selected" : ""}>${x}</option>`).join("")}</select></td>
      <td class="nowrap">${s.status === "Running" ? `<button class="mini" data-svc="svc_restart" data-n="${esc(s.name)}">Restart</button><button class="mini" data-svc="svc_stop" data-n="${esc(s.name)}">Stop</button>`
        : `<button class="mini" data-svc="svc_start" data-n="${esc(s.name)}">Start</button>`}</td></tr>`).join("")}</table>`;
    $$("[data-svc]", b).forEach((x) => x.onclick = () => act(el, x.dataset.svc, { name: x.dataset.n }));
    $$("[data-stype]", b).forEach((x) => x.onchange = () => act(el, "svc_starttype", { name: x.dataset.stype, start: x.value }));
  },
  printers(b, el) {
    if (!PC.spooler) { b.innerHTML = `<div class="warnbox">The Print Spooler service isn't running, so Windows can't show or use any printers. Start it in the Services tab.</div>`; return; }
    b.innerHTML = `${PC.printers.map((p) => `<div class="prn"><div class="row"><b>🖨️ ${esc(p.server ? "\\\\print01\\" + p.name : p.name)}</b>${p.default ? `<span class="tag ok">Default</span>` : ""}<span class="muted small">${esc(p.location)}</span><span class="grow"></span>
        ${p.default ? "" : `<button class="mini" data-def="${esc(p.name)}">Set as default</button>`}<button class="mini" data-test="${esc(p.name)}">Print test page</button>
        <button class="mini" data-can="${esc(p.name)}">Cancel all documents</button>${p.server ? `<button class="mini ghost" data-rm="${esc(p.name)}">Remove</button>` : ""}</div>
        ${p.queue.length ? `<table class="tbl small"><tr><th>Document</th><th>Owner</th><th>Pages</th><th>Submitted</th><th>Status</th></tr>${p.queue.map((j) => `<tr class="${/Error/.test(j.status) ? "warnrow" : ""}"><td>${esc(j.doc)}</td><td>${esc(j.owner)}</td><td>${j.pages}</td><td>${when(j.t)}</td><td>${esc(j.status)}</td></tr>`).join("")}</table>` : `<div class="muted small">Queue empty.</div>`}</div>`).join("")}
      <div class="label">Add a printer from \\\\print01</div><div class="row"><select id="pr-add">${PC.server_printers.filter((x) => !PC.printers.some((p) => p.name === x.name)).map((x) => `<option value="${esc(x.name)}">${esc(x.name)} - ${esc(x.location)} (${esc(x.model)})</option>`).join("")}</select><button id="pr-addb">Add printer</button></div>`;
    $$("[data-def]", b).forEach((x) => x.onclick = () => act(el, "printer_default", { name: x.dataset.def }));
    $$("[data-test]", b).forEach((x) => x.onclick = () => act(el, "printer_test", { name: x.dataset.test }));
    $$("[data-can]", b).forEach((x) => x.onclick = () => act(el, "printer_cancel", { name: x.dataset.can }));
    $$("[data-rm]", b).forEach((x) => x.onclick = () => act(el, "printer_remove", { name: x.dataset.rm }));
    $("#pr-addb", b)?.addEventListener("click", () => act(el, "printer_add", { name: $("#pr-add", b).value }));
  },
  storage(b, el) {
    const d = PC.disk;
    const used = d.size - d.free;
    b.innerHTML = `<div class="disk"><b>C: (OS)</b> ${d.free} GB free of ${d.size} GB<span class="bar ${d.free < 10 ? "bad" : ""}"><i style="width:${Math.round(100 * used / d.size)}%"></i></span></div>
      <table class="tbl"><tr><th>What</th><th>Size</th><th>Safe to remove?</th></tr><tr><td>Temporary files</td><td>${d.temp} GB</td><td>Yes</td></tr><tr><td>Recycle Bin</td><td>${d.recycle} GB</td><td>Yes (already deleted by the user)</td></tr>
        <tr><td>Downloads folder</td><td>${d.downloads} GB</td><td><b>Only with the user's OK</b> - it's their data</td></tr></table>
      <div class="row"><button class="primary" id="st-clean">🧹 Run Disk Cleanup</button><button class="ghost" id="st-dl">Empty Downloads (user agreed)</button></div>`;
    $("#st-clean", b).onclick = () => act(el, "disk_cleanup", {});
    $("#st-dl", b).onclick = () => act(el, "downloads_clear", {});
  },
  apps(b, el) {
    b.innerHTML = `<div class="two"><div><div class="label">Installed</div><table class="tbl small"><tr><th>App</th><th>Version</th><th></th></tr>${PC.apps.map((a) => `<tr><td>${esc(a.name)}</td><td>${esc(a.version)}</td><td><button class="mini ghost" data-un="${esc(a.name)}">Uninstall</button></td></tr>`).join("")}</table></div>
      <div><div class="label">Software Center (approved catalog)</div><table class="tbl small"><tr><th>App</th><th>Version</th><th></th></tr>${PC.catalog.map((a) => `<tr><td>${esc(a.name)}</td><td>${esc(a.version)}</td><td><button class="mini" data-in="${esc(a.name)}">Install</button></td></tr>`).join("")}</table>
        <p class="muted small">Anything not listed here isn't approved - it needs a software request, not a remote install.</p></div></div>`;
    $$("[data-un]", b).forEach((x) => x.onclick = async () => { if (await confirmBox(`Uninstall ${x.dataset.un}?`, "Uninstall")) act(el, "app_uninstall", { name: x.dataset.un }); });
    $$("[data-in]", b).forEach((x) => x.onclick = () => act(el, "app_install", { name: x.dataset.in }));
  },
  network(b, el) {
    b.innerHTML = `${PC.adapters.map((a) => `<div class="adp"><div class="row"><b>${a.type === "wifi" ? "📶" : "🔌"} ${esc(a.name)}</b><span class="muted small">${esc(a.desc)}</span><span class="grow"></span>
        <span class="tag ${a.enabled && a.connected ? "ok" : ""}">${!a.enabled ? "Disabled" : a.connected ? "Connected" + (a.ssid ? " - " + esc(a.ssid) : "") : "Disconnected"}</span>
        <button class="mini" data-tog="${esc(a.name)}" data-on="${a.enabled ? 1 : 0}">${a.enabled ? "Disable" : "Enable"}</button></div>
      <table class="kv small"><tr><td>IP assignment</td><td>${a.dhcp ? "Automatic (DHCP)" : "<b>Manual (static)</b>"}</td></tr><tr><td>IPv4</td><td class="mono">${esc(a.ip || "-")}</td></tr>
        <tr><td>Gateway</td><td class="mono">${esc(a.gw || "-")}</td></tr><tr><td>DNS servers</td><td class="mono">${esc((a.dns || []).join(", ") || "-")}</td></tr><tr><td>MAC</td><td class="mono">${esc(a.mac)}</td></tr></table>
      <div class="row wrap">${a.dhcp ? "" : `<button class="mini" data-dhcp="${esc(a.name)}">Set to automatic (DHCP)</button>`}<button class="mini ghost" data-static="${esc(a.name)}">Set a static IP…</button></div></div>`).join("")}
      ${PC.adapters.some((a) => a.type === "wifi") ? `<div class="label">Wi-Fi networks in range</div><div class="row wrap">${PC.ssids.map((s) => `<button class="mini" data-ssid="${esc(s)}">Connect to ${esc(s)}</button>`).join("")}</div>` : ""}
      <div class="row acts"><button class="mini" id="nw-flush">Flush DNS cache</button></div>`;
    $$("[data-tog]", b).forEach((x) => x.onclick = async () => {
      if (x.dataset.on === "1" && !(await confirmBox(`Disable ${x.dataset.tog}? If it's the PC's only connection your session drops.`, "Disable"))) return;
      act(el, x.dataset.on === "1" ? "adapter_disable" : "adapter_enable", { name: x.dataset.tog });
    });
    $$("[data-dhcp]", b).forEach((x) => x.onclick = () => act(el, "adapter_dhcp", { name: x.dataset.dhcp }));
    $$("[data-static]", b).forEach((x) => x.onclick = () => {
      const ip = prompt("Static IPv4 address (client PCs should normally use DHCP):", "");
      if (ip) act(el, "adapter_static", { name: x.dataset.static, ip });
    });
    $$("[data-ssid]", b).forEach((x) => x.onclick = () => act(el, "wifi_connect", { ssid: x.dataset.ssid }));
    $("#nw-flush", b).onclick = () => act(el, "flushdns", {});
  },
  events(b) {
    let f = "All";
    const drawE = () => {
      const ev = PC.events.filter((e) => f === "All" || e.log === f || e.level === f);
      $("#ev-t", b).innerHTML = `<tr><th>Level</th><th>When</th><th>Log</th><th>Source</th><th>ID</th><th>Message</th></tr>${ev.map((e) => `<tr class="lv-${e.level}"><td>${esc(e.level)}</td><td class="nowrap">${when(e.t)}</td><td>${esc(e.log)}</td><td>${esc(e.source)}</td><td>${e.id}</td><td>${esc(e.msg)}</td></tr>`).join("")}`;
    };
    b.innerHTML = `<div class="row"><span class="seg">${["All", "System", "Application", "Error", "Warning"].map((x) => `<button class="mini ${x === f ? "on" : ""}" data-f="${x}">${x}</button>`).join("")}</span>
      <span class="muted small">${PC.events.length ? "" : "No notable events - a quiet log is good news."}</span></div><table class="tbl small" id="ev-t"></table>`;
    $$("[data-f]", b).forEach((x) => x.onclick = () => { f = x.dataset.f; $$("[data-f]", b).forEach((y) => y.classList.toggle("on", y === x)); drawE(); });
    drawE();
  },
  browser(b, el) {
    b.innerHTML = `<div class="label">Microsoft Edge - extensions</div>${PC.extensions.map((x) => `<div class="ext ${x.bad ? "badx" : ""}"><b>🧩 ${esc(x.name)}</b><div class="small">Permissions: ${esc(x.perms)}</div>
        <button class="mini danger" data-ext="${esc(x.name)}">Remove</button></div>`).join("") || `<p class="muted">No extensions.</p>`}
      <p class="muted small">Watch for extensions that can "read and change all your data on all websites" that the user didn't knowingly install.</p>`;
    $$("[data-ext]", b).forEach((x) => x.onclick = () => act(el, "ext_remove", { name: x.dataset.ext }));
  },
  files(b) {
    b.innerHTML = Object.entries(PC.files).map(([k, fs]) => `<div class="label">📁 ${esc(k)}</div>${fs.length ? `<table class="tbl small">${fs.map((f) => `<tr class="${/\.locked$|README_RESTORE/.test(f.name) ? "warnrow" : ""}"><td class="mono">${esc(f.name)}</td><td>${f.size} KB</td>
      <td>${f.text ? `<button class="mini ghost" data-read="${esc(f.name)}">Open</button>` : ""}</td></tr>`).join("")}</table>` : `<div class="muted small">Empty</div>`}`).join("") +
      `<pre class="code hidden" id="f-view"></pre><p class="muted small">You're looking at someone's files - only open what the ticket needs.</p>`;
    $$("[data-read]", b).forEach((x) => x.onclick = () => {
      const f = Object.values(PC.files).flat().find((y) => y.name === x.dataset.read);
      const v = $("#f-view", b); v.textContent = f.text; v.classList.remove("hidden");
    });
  },
  security(b, el) {
    const sc = PC.edr_scan;
    b.innerHTML = `<div class="sec"><h3>🛡️ Harbor EDR</h3><p>Status: ${PC.isolated ? "<b class='bad'>Isolated</b>" : "Protected"} · Last scan: ${sc ? `${when(sc.t)} - ${sc.found.length ? `<b class="bad">found ${esc(sc.found.join(", "))}</b>` : "clean"}` : "not run this session"}</p>
      <div class="row wrap"><button id="sc-scan">Run a quick scan</button><button class="danger" id="sc-iso">⛔ Isolate this device</button></div>
      <p class="muted small">Isolation cuts the PC off from everything except the EDR cloud, so Security can still investigate it. Use it for active threats (ransomware). Pulling the cable works too, but loses that remote visibility.</p>
      <div class="label">BitLocker</div><p class="small">Drive encryption: ${PC.bitlocker.on ? "On" : "Off"}</p></div>`;
    $("#sc-scan", b).onclick = () => act(el, "edr_scan", {});
    $("#sc-iso", b).onclick = async () => { if (await confirmBox(`Network-isolate ${PC.name}? It will only be able to talk to the EDR cloud until Security releases it.`, "Isolate")) act(el, "edr_isolate", {}); };
  },
};
