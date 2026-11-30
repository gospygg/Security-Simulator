// Help Desk - Admin: Devices (Intune-style), Security (EDR), and the Level 2 consoles: DNS, DHCP, Servers, Print server.
import { $, $$, esc, confirmBox } from "/static/core.js";
import { toolStrip } from "/static/tools.js";
import { S, hd, ago, when } from "./ctx.js";
import { admin } from "./directory.js";

const TABS = [["devices", "📱 Devices"], ["security", "🛡️ Security (EDR)"], ["dns", "🔤 DNS"], ["dhcp", "🔢 DHCP"], ["servers", "🗄️ Servers"], ["print", "🖨️ Print server"]];
const L2TABS = new Set(["dns", "dhcp", "servers", "print"]);

export async function page(el) {
  const v = await hd("infra");
  el.innerHTML = `<div class="tool"><div class="tool-head"><h2>🏢 Admin consoles</h2><span class="muted small">You are ${v.role === "L2" ? "Level 2 - all consoles" : "Level 1 - DNS, DHCP, servers and the print server need Level 2"}</span><span class="grow"></span>
      <div class="seg">${TABS.map(([k, l]) => `<button class="mini ${S.atab === k ? "on" : ""} ${L2TABS.has(k) && v.role !== "L2" ? "lock" : ""}" data-tab="${k}">${l}${L2TABS.has(k) && v.role !== "L2" ? " 🔒" : ""}</button>`).join("")}</div></div>
    <div class="tool-body" id="ad-tb"></div></div>`;
  toolStrip(el, "hdadmin", S.atab);
  $$("[data-tab]", el).forEach((b) => b.onclick = () => { S.atab = b.dataset.tab; page(el); });
  const body = $("#ad-tb", el);
  const re = () => page(el);
  if (L2TABS.has(S.atab) && v.role !== "L2") {
    body.innerHTML = `<div class="locked-panel"><h3>🔒 Access denied</h3><p>Your Level 1 account can't open this console. That's normal - at L1, infrastructure problems (a whole site with no network, a DNS record, a crashed server service) are <b>escalated</b> with good notes:</p>
      <ul><li>DHCP / site network down → <b>Network Team</b></li><li>DNS record wrong → <b>Network Team</b> or <b>Server Team</b></li><li>Server service crashed → <b>Server Team</b></li></ul>
      <p class="muted small">Set the right priority (many users = impact 1), escalate in the ticket's resolution form, and tell the caller what happens next.</p></div>`;
    return;
  }
  ({ devices, security, dns, dhcp, servers, print })[S.atab](body, v, re);
}

function devices(b, v, re) {
  b.innerHTML = `<table class="tbl"><tr><th>Device</th><th>Owner</th><th>Type</th><th>OS</th><th>Compliance</th><th>Last check-in</th><th>Pending action</th><th></th></tr>${v.devices.map((d) => `<tr>
      <td class="mono">${esc(d.name)}</td><td>${esc(d.owner)}</td><td>${esc(d.type)}</td><td>${esc(d.os)}</td><td>${esc(d.compliance)}${d.encrypted ? " · 🔒" : ""}</td><td>${ago(d.last_checkin)}</td>
      <td>${esc(d.action || "-")}</td><td class="nowrap"><button class="mini" data-a="device_lock" data-d="${esc(d.name)}">Lock</button><button class="mini" data-a="device_retire" data-d="${esc(d.name)}">Retire</button>
      <button class="mini danger" data-a="device_wipe" data-d="${esc(d.name)}">Wipe</button></td></tr>`).join("")}</table>
    <p class="muted small">Lock: forces the PIN/password (reversible). Retire: removes company data and email only. Wipe: factory reset (Level 2; stolen or unrecoverable devices). 🔒 = encrypted.</p>`;
  $$("[data-a]", b).forEach((x) => x.onclick = async () => {
    const what = { device_lock: "Lock", device_retire: "Retire", device_wipe: "WIPE (factory reset)" }[x.dataset.a];
    if (await confirmBox(`${what} ${x.dataset.d}?`, what)) { await admin(x.dataset.a, { device: x.dataset.d }); re(); }
  });
}

async function security(b, v, re) {
  const dir = await hd("dir", { q: "" });
  b.innerHTML = `<h3>Alerts</h3>${v.edr.alerts.length ? `<table class="tbl"><tr><th>When</th><th>Severity</th><th>Device</th><th>Alert</th><th>Process</th></tr>${v.edr.alerts.map((a) => `<tr class="lv-Error"><td>${when(a.t)}</td><td><b>${esc(a.sev)}</b></td><td class="mono">${esc(a.device)}</td><td>${esc(a.title)}</td><td class="mono">${esc(a.process)}</td></tr>`).join("")}</table>` : `<p class="muted">No open alerts.</p>`}
    <h3>Isolate / scan a device</h3><div class="row wrap"><select id="sec-pc">${dir.computers.map((c) => `<option value="${c.name}">${c.name} - ${esc(c.user)}</option>`).join("")}</select>
      <button class="danger" id="sec-iso">⛔ Isolate</button><button id="sec-rel">Release</button><button id="sec-scan">Scan</button></div>
    <p class="small">Isolated now: ${v.edr.isolated.map((x) => `<span class="gchip">${esc(x)}</span>`).join(" ") || "none"}</p>
    <p class="muted small">Any desk tech may isolate a device during an active threat (KB0032). Only Security releases it.</p>`;
  const pc = () => $("#sec-pc", b).value;
  $("#sec-iso", b).onclick = async () => { if (await confirmBox(`Isolate ${pc()} from the network?`, "Isolate")) { await admin("edr_isolate", { computer: pc(), on: true }); re(); } };
  $("#sec-rel", b).onclick = async () => { if (await confirmBox(`Release ${pc()} from isolation? (Security's decision during an incident.)`, "Release")) { await admin("edr_isolate", { computer: pc(), on: false }); re(); } };
  $("#sec-scan", b).onclick = async () => { await admin("edr_scan", { computer: pc() }); re(); };
}

function dns(b, v, re) {
  b.innerHTML = `<h3>Forward lookup zone: harborpoint.local</h3><table class="tbl"><tr><th>Name</th><th>Type</th><th>Data (IP)</th><th></th></tr>${v.dns.map(([h, ip]) => `<tr><td class="mono">${esc(h)}</td><td>A</td>
      <td><input class="mono ip-in" data-h="${esc(h)}" value="${esc(ip)}"></td><td class="nowrap"><button class="mini" data-save="${esc(h)}">Save</button><button class="mini ghost danger" data-del="${esc(h)}">Delete</button></td></tr>`).join("")}</table>
    <div class="row"><input id="dn-h" placeholder="new host name"><input id="dn-ip" placeholder="10.20.1.x" class="mono"><button id="dn-add">Add A record</button></div>
    <p class="muted small">Changes apply to new lookups at once; PCs that cached the old answer keep it until the TTL runs out (or ipconfig /flushdns).</p>`;
  $$("[data-save]", b).forEach((x) => x.onclick = async () => { await admin("dns_set", { host: x.dataset.save, ip: $(`[data-h="${x.dataset.save}"]`, b).value }); re(); });
  $$("[data-del]", b).forEach((x) => x.onclick = async () => { if (await confirmBox(`Delete the DNS record ${x.dataset.del}? Anything using that name stops working.`, "Delete")) { await admin("dns_delete", { host: x.dataset.del }); re(); } });
  $("#dn-add", b).onclick = async () => { await admin("dns_add", { host: $("#dn-h", b).value, ip: $("#dn-ip", b).value }); re(); };
}

function dhcp(b, v, re) {
  b.innerHTML = Object.entries(v.dhcp).map(([site, s]) => {
    const pct = Math.round(100 * s.leases / s.size);
    return `<div class="scope"><div class="row"><h3>${esc(site)}</h3><span class="muted small">${esc(s.server)} · scope ${esc(s.scope)} · range ${esc(s.range)}</span></div>
      <div class="row"><span>${s.leases} / ${s.size} addresses leased (${pct}%)</span><span class="bar ${pct >= 100 ? "bad" : pct > 85 ? "warnb" : ""}"><i style="width:${Math.min(100, pct)}%"></i></span></div>
      <table class="kv small"><tr><td>Lease duration</td><td>${s.lease_hours} hours${s.lease_hours > 24 ? ` <b class="warn">(${Math.round(s.lease_hours / 24)} days)</b>` : ""}</td></tr><tr><td>Expired / stale leases</td><td>${s.stale}</td></tr>
        <tr><td>Router / DNS handed out</td><td class="mono">${esc(s.router)} · ${esc(s.dns.join(", "))}</td></tr></table>
      <div class="row wrap"><input type="number" min="1" max="720" value="${s.lease_hours}" data-lh="${esc(site)}" class="num"><button class="mini" data-lease="${esc(site)}">Set lease hours</button>
        <button class="mini" data-recl="${esc(site)}">Delete stale leases</button><input type="number" min="${s.size}" max="240" value="${s.size}" data-sz="${esc(site)}" class="num"><button class="mini" data-range="${esc(site)}">Set range size</button></div></div>`;
  }).join("");
  $$("[data-lease]", b).forEach((x) => x.onclick = async () => { await admin("dhcp_lease", { site: x.dataset.lease, hours: +$(`[data-lh="${x.dataset.lease}"]`, b).value }); re(); });
  $$("[data-recl]", b).forEach((x) => x.onclick = async () => { await admin("dhcp_reclaim", { site: x.dataset.recl }); re(); });
  $$("[data-range]", b).forEach((x) => x.onclick = async () => { await admin("dhcp_range", { site: x.dataset.range, size: +$(`[data-sz="${x.dataset.range}"]`, b).value }); re(); });
}

function servers(b, v, re) {
  b.innerHTML = Object.values(v.servers).map((s) => `<div class="srv"><div class="row"><h3>🗄️ ${esc(s.name)}</h3><span class="mono small">${esc(s.ip)}</span><span class="muted small">${esc(s.role)}</span></div>
    <table class="tbl small"><tr><th>Service</th><th>Status</th><th></th></tr>${Object.entries(s.services).map(([k, x]) => `<tr class="${x.status !== "Running" ? "warnrow" : ""}"><td>${esc(x.display)} <span class="muted mono">(${esc(k)})</span></td><td>${esc(x.status)}</td>
      <td class="nowrap">${x.status === "Running" ? `<button class="mini" data-s="${esc(s.name)}" data-v="${esc(k)}" data-op="restart">Restart</button><button class="mini ghost danger" data-s="${esc(s.name)}" data-v="${esc(k)}" data-op="stop">Stop</button>`
        : `<button class="mini" data-s="${esc(s.name)}" data-v="${esc(k)}" data-op="start">Start</button>`}</td></tr>`).join("")}</table>
    ${s.events.length ? `<div class="label">Recent events</div><table class="tbl small">${s.events.map((e) => `<tr class="lv-${e.level}"><td class="nowrap">${when(e.t)}</td><td>${esc(e.level)}</td><td>${esc(e.source)} ${e.id}</td><td>${esc(e.msg)}</td></tr>`).join("")}</table>` : ""}</div>`).join("");
  $$("[data-op]", b).forEach((x) => x.onclick = async () => {
    if (x.dataset.op === "stop" && !(await confirmBox(`Stop ${x.dataset.v} on ${x.dataset.s}? Everyone using it loses service.`, "Stop"))) return;
    await admin("server_svc", { server: x.dataset.s, service: x.dataset.v, op: x.dataset.op === "stop" ? "stop" : "start" });
    re();
  });
}

function print(b, v) {
  b.innerHTML = `<h3>\\\\PRINT01 - shared printers</h3><table class="tbl"><tr><th>Printer</th><th>Site</th><th>Model</th><th>Location</th><th>Status</th><th>Toner</th></tr>${Object.entries(v.printq).map(([n, p]) => `<tr class="${p.status !== "Ready" ? "warnrow" : ""}">
    <td class="mono">${esc(n)}</td><td>${esc(p.site)}</td><td>${esc(p.model)}</td><td>${esc(p.location)}</td><td>${esc(p.status)}</td><td>${p.toner}%</td></tr>`).join("")}</table>
    <p class="muted small">Every printer offline at once → check the Print Spooler on PRINT01 (Servers tab).</p>`;
}
