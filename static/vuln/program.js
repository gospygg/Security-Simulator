// Vuln Management - the program's tools: Assets, Scanner, Findings, Remediation, Intel, Reports.
import { $, $$, esc, toast, modal, closeModal, confirmBox, debounce } from "/static/core.js";
import { S, vm, sevTag, priTag, kevTag, when, OPEN } from "./ctx.js";
import { go, completed, mentorAsk } from "./app.js";

const RANGES = { DMZ: "172.20.1.0/24", Servers: "10.10.10.0/24", Users: "10.10.50.0/24", Network: "10.10.0.0/24", OT: "10.30.5.0/24" };
const EXPO = { internet: "🌐 internet", "internet (WAF)": "🌐 internet + WAF", internal: "🏢 internal", restricted: "🔒 restricted (ACL)", isolated: "🧱 isolated" };

// ================================================================== Assets
export async function assets(el) {
  const r = await vm("assets");
  el.innerHTML = `<div class="tool"><div class="tool-head"><h2>🗺️ Asset inventory</h2><span class="muted small">${r.assets.filter((a) => a.inventory).length} assets in the inventory</span><span class="grow"></span>
      <input id="as-q" placeholder="Search name, IP, OS, owner, software (e.g. log4j)…" value="${esc(S.aFilter)}"></div>
    <div class="tool-body"><div class="split"><div class="split-l"><table class="tbl" id="as-t"></table></div><div class="split-r" id="as-d"><div class="empty muted">Pick an asset.</div></div></div></div></div>`;
  const draw = () => {
    const q = S.aFilter.toLowerCase();
    const rows = r.assets.filter((a) => !q || [a.name, a.ip, a.os, a.owner, a.desc, a.group, ...Object.entries(a.sw).map(([k, v]) => `${k} ${v}`)].join(" ").toLowerCase().includes(q));
    $("#as-t", el).innerHTML = `<tr><th>Asset</th><th>Range</th><th>OS</th><th>Crit.</th><th>Exposure</th><th>Open</th><th></th></tr>${rows.map((a) => `<tr class="click" data-a="${esc(a.name)}">
      <td><b class="mono">${esc(a.name)}</b><div class="muted small">${esc(a.ip)}</div></td><td>${esc(a.group)}</td><td class="small">${esc(a.os)}</td><td>${"●".repeat(a.crit)}<span class="dim">${"●".repeat(5 - a.crit)}</span></td>
      <td class="small">${EXPO[a.exposure] || esc(a.exposure)}</td><td>${a.open || ""}</td>
      <td>${!a.inventory ? `<span class="tag bad">not in inventory</span>` : ""}${a.legacy ? `<span class="tag warn">legacy</span>` : ""}${a.fragile ? `<span class="tag warn">fragile</span>` : ""}${a.down ? `<span class="tag bad">DOWN</span>` : ""}${a.decom ? `<span class="tag">decommissioned</span>` : ""}</td></tr>`).join("")}`;
    $$("[data-a]", el).forEach((tr) => tr.onclick = () => detail(r.assets.find((a) => a.name === tr.dataset.a)));
  };
  const detail = (a) => {
    $("#as-d", el).innerHTML = `<div class="ud"><h3>${esc(a.name)}</h3><div class="muted">${esc(a.desc)}</div><table class="kv">
      <tr><td>IP / range</td><td class="mono">${esc(a.ip)} · ${esc(a.group)} (${esc(RANGES[a.group])})</td></tr><tr><td>OS</td><td>${esc(a.os)}</td></tr>
      <tr><td>Owner</td><td>${esc(a.owner)}</td></tr><tr><td>Criticality</td><td>${a.crit} / 5</td></tr><tr><td>Exposure</td><td>${EXPO[a.exposure] || esc(a.exposure)}</td></tr>
      <tr><td>Open ports</td><td class="mono">${esc(a.ports.join(", "))}</td></tr><tr><td>Compensating controls</td><td>${esc(a.mitig.join(", ") || "none")}</td></tr></table>
      <div class="label">Installed software (from the inventory agent)</div>${Object.keys(a.sw).length ? `<table class="tbl small">${Object.entries(a.sw).map(([k, v]) => `<tr><td class="mono">${esc(k)}</td><td class="mono">${esc(v)}</td></tr>`).join("")}</table>` : `<p class="muted small">Nothing tracked beyond the OS.</p>`}
      <div class="row acts"><button data-f>🧾 Findings for this asset</button><button data-c>🛠️ Plan a change</button></div></div>`;
    $("[data-f]", el).onclick = () => { S.fFilter = { q: a.name, group: "", sev: "", status: "all" }; go("findings"); };
    $("[data-c]", el).onclick = () => go("remediation", { asset: a.name });
  };
  $("#as-q", el).oninput = debounce((e) => { S.aFilter = e.target.value; draw(); }, 200);
  draw();
}

// ================================================================== Scanner
const TYPES = [["discovery", "Discovery", "Ping sweep + port scan. Finds hosts - no vulnerability checks."], ["network", "Network (uncredentialed)", "What an attacker sees remotely. Banner checks can give false positives."],
  ["credentialed", "Credentialed", "Logs in (domain account / SSH key) and reads what's installed. Accurate; finds local issues."], ["web", "Web application", "Crawls web apps: JS libraries, headers, web-exposed flaws."]];

export async function scanner(el) {
  const [sc, as] = await Promise.all([vm("scans"), vm("assets")]);
  el.innerHTML = `<div class="tool"><div class="tool-head"><h2>🔎 Scanner</h2><span class="muted small">Internal scan engine · credentials: TIDEMARK\\svc_scan (Windows), ssh key (Linux)</span></div>
    <div class="tool-body"><div class="scan-grid">
      <div class="scan-new"><h3>New scan</h3>
        <label class="fld">Name <input id="sn-name" placeholder="e.g. DMZ weekly"></label>
        <div class="label">Type</div>${TYPES.map(([k, l, d]) => `<label class="opt-row"><input type="radio" name="sn-type" value="${k}" ${k === "network" ? "checked" : ""}><span><b>${l}</b><br><span class="muted small">${d}</span></span></label>`).join("")}
        <div class="label">Targets</div>${Object.entries(RANGES).map(([g, n]) => `<label class="check inline"><input type="checkbox" data-g="${g}"> ${g} <span class="muted small mono">${n}</span></label>`).join("<br>")}
        <div class="label">Exclusions</div><select id="sn-ex" multiple size="4">${as.assets.map((a) => `<option value="${esc(a.name)}">${esc(a.name)}${a.fragile ? " ⚠ fragile" : ""}</option>`).join("")}</select>
        <div class="muted small">Ctrl/Cmd-click to pick several.</div>
        <label class="check"><input type="checkbox" id="sn-safe"> Safe checks only (skip checks that can crash fragile devices)</label>
        <button class="primary wide" id="sn-go">▶ Start scan</button></div>
      <div class="scan-hist"><h3>Scan history</h3><div id="sh-list">${sc.scans.length ? sc.scans.map((s) => histRow(s)).join("") : `<p class="muted">No scans yet.</p>`}</div><div id="sh-det"></div></div></div></div></div>`;
  $("#sn-go", el).onclick = async () => {
    const cfg = { name: $("#sn-name", el).value, type: el.querySelector("input[name=sn-type]:checked").value, groups: $$("[data-g]:checked", el).map((x) => x.dataset.g),
      exclude: [...$("#sn-ex", el).selectedOptions].map((o) => o.value), safe: $("#sn-safe", el).checked };
    if (!cfg.groups.length) return toast("Scanner", "Tick at least one target range.", "warn");
    const fragile = as.assets.filter((a) => a.fragile && cfg.groups.includes(a.group) && !cfg.exclude.includes(a.name));
    if (fragile.length && !cfg.safe && cfg.type !== "discovery" && cfg.type !== "web" &&
        !(await confirmBox(`${fragile.map((a) => a.name).join(", ")} ${fragile.length > 1 ? "are" : "is"} marked FRAGILE and isn't excluded, and safe checks are off. Scan anyway?`, "Scan anyway", "Go back"))) return;
    try {
      const r = await vm("scan_run", { cfg });
      toast(r.scan.crashed.length ? "Scan finished - ⚠ outage!" : "Scan finished", r.scan.crashed.length ? `${r.scan.crashed.join(", ")} stopped responding during the scan.` : `${r.scan.hosts_n} hosts · ${r.scan.n} findings`, r.scan.crashed.length ? "bad" : "good", 7000);
      completed(r.completed);
      S.scanSel = r.scan.id;
      scanner(el);
    } catch (e) { toast("Scanner", e.message, "bad"); }
  };
  $$("[data-scan]", el).forEach((x) => x.onclick = () => { S.scanSel = +x.dataset.scan; showScan(el, S.scanSel); });
  if (S.scanSel) showScan(el, S.scanSel);
}

function histRow(s) {
  return `<div class="sh ${S.scanSel === s.id ? "on" : ""}" data-scan="${s.id}"><div class="row"><b>#${s.id} ${esc(s.name)}</b><span class="grow"></span><span class="muted small">${when(s.t)}</span></div>
    <div class="small"><span class="tag">${esc(s.type)}</span> ${esc(s.groups.join(", "))}${s.exclude.length ? ` · excl. ${esc(s.exclude.join(", "))}` : ""}${s.safe ? " · safe" : ""} · ${s.hosts_n} hosts</div>
    <div class="sevbar">${["Critical", "High", "Medium", "Low", "Info"].map((k) => s.sev[k] ? `${sevTag(k)} ${s.sev[k]}` : "").join(" ")}${s.crashed.length ? ` <span class="tag bad">⚠ crashed ${esc(s.crashed.join(", "))}</span>` : ""}</div></div>`;
}

async function showScan(el, id) {
  $$("[data-scan]", el).forEach((x) => x.classList.toggle("on", +x.dataset.scan === id));
  const s = await vm("scan_get", { id });
  const box = $("#sh-det", el);
  box.innerHTML = `<h3>Results - #${s.id} ${esc(s.name)}</h3>${s.notes.length ? `<div class="warnbox small">${s.notes.map(esc).join("<br>")}</div>` : ""}
    <div class="label">Hosts (${s.hosts.length})</div><table class="tbl small"><tr><th>IP</th><th>Name</th><th>OS</th><th>Open ports</th><th>Authenticated</th></tr>${s.hosts.map((h) => `<tr>
      <td class="mono">${esc(h.ip)}</td><td>${h.dns ? esc(h.dns) : `<span class="tag bad">no DNS / not in inventory</span>`}</td><td>${esc(h.os)}</td><td class="mono">${esc(h.ports.join(", "))}</td>
      <td>${s.type === "credentialed" ? (h.creds ? "✔ yes" : `<span class="warn">✘ no - remote checks only</span>`) : "-"}</td></tr>`).join("")}</table>
    ${s.type === "discovery" ? "" : `<div class="label">Findings (${s.findings.length})</div><table class="tbl small"><tr><th>Severity</th><th>CVSS</th><th>Finding</th><th>Host</th></tr>${s.findings.sort((a, b) => b.cvss - a.cvss).map((f) => `<tr class="click" data-k="${esc(f.key)}">
      <td>${sevTag(f.sev)} ${kevTag(f.kev)}</td><td>${f.cvss || "-"}</td><td>${esc(f.title)}</td><td class="mono">${esc(f.asset)}</td></tr>`).join("")}</table>`}`;
  $$("[data-k]", box).forEach((tr) => tr.onclick = () => go("findings", { key: tr.dataset.k }));
}

// ================================================================== Findings
export async function findings(el, arg) {
  const r = await vm("findings");
  if (arg?.key) S.finding = { key: arg.key };
  const F = S.fFilter;
  el.innerHTML = `<div class="tool"><div class="tool-head"><h2>🧾 Findings register</h2><span class="muted small">${r.rows.filter((x) => OPEN.has(x.status)).length} open</span><span class="grow"></span>
      <input id="ff-q" placeholder="Search asset, CVE, title…" value="${esc(F.q)}">
      <select id="ff-g"><option value="">All ranges</option>${Object.keys(RANGES).map((g) => `<option ${F.group === g ? "selected" : ""}>${g}</option>`).join("")}</select>
      <select id="ff-s"><option value="">All severities</option>${["Critical", "High", "Medium", "Low", "Info"].map((s) => `<option ${F.sev === s ? "selected" : ""}>${s}</option>`).join("")}</select>
      <select id="ff-st">${[["open", "Open"], ["all", "All statuses"], ["closed", "Closed / dismissed"]].map(([k, l]) => `<option value="${k}" ${F.status === k ? "selected" : ""}>${l}</option>`).join("")}</select></div>
    <div class="tool-body"><div class="split wide-r"><div class="split-l" id="ff-t"></div><div class="split-r" id="ff-d"><div class="empty muted">Pick a finding.</div></div></div></div></div>`;
  const draw = () => {
    const q = F.q.toLowerCase();
    const rows = r.rows.filter((x) => (!q || [x.asset, x.title, x.ip, ...x.cves].join(" ").toLowerCase().includes(q)) && (!F.group || x.group === F.group) && (!F.sev || x.sev === F.sev)
      && (F.status === "all" || (F.status === "open" ? OPEN.has(x.status) : !OPEN.has(x.status))));
    $("#ff-t", el).innerHTML = rows.length ? `<table class="tbl"><tr><th>Sev</th><th>CVSS</th><th>Finding</th><th>Asset</th><th>Status</th><th>Pri</th></tr>${rows.map((x) => `<tr class="click ${S.finding?.key === x.key ? "sel" : ""}" data-k="${esc(x.key)}">
      <td>${sevTag(x.sev)} ${kevTag(x.kev)}</td><td>${x.cvss || "-"}</td><td>${esc(x.title)}<div class="muted small">${esc(x.cves.join(", "))}${x.validated ? ` · validated: ${esc(x.validated)}` : ""}</div></td>
      <td class="mono small">${esc(x.asset)}<div class="muted">${esc(x.exposure)}</div></td><td class="small">${esc(x.status)}</td><td>${priTag(x.priority)}</td></tr>`).join("")}</table>`
      : `<p class="muted">No findings match. ${r.rows.length ? "" : "Run a scan first."}</p>`;
    $$("[data-k]", el).forEach((tr) => tr.onclick = () => { S.finding = { key: tr.dataset.k }; $$("[data-k]", el).forEach((y) => y.classList.toggle("sel", y === tr)); detail(el, tr.dataset.k, refresh); });
  };
  const refresh = async () => { const n = await vm("findings"); r.rows = n.rows; draw(); };
  $("#ff-q", el).oninput = debounce((e) => { F.q = e.target.value; draw(); }, 200);
  $("#ff-g", el).onchange = (e) => { F.group = e.target.value; draw(); };
  $("#ff-s", el).onchange = (e) => { F.sev = e.target.value; draw(); };
  $("#ff-st", el).onchange = (e) => { F.status = e.target.value; draw(); };
  draw();
  if (S.finding?.key) detail(el, S.finding.key, refresh);
}

async function detail(el, key, refresh) {
  const box = $("#ff-d", el);
  let f;
  try { f = await vm("finding", { key }); } catch (e) { box.innerHTML = `<div class="empty muted">${esc(e.message)}</div>`; return; }
  S.finding = { key, title: f.vuln.title, asset: f.entry.asset, evidence: f.entry.evidence, status: f.entry.status, cvss: f.vuln.cvss, vector: f.vuln.vector };
  const e = f.entry, v = f.vuln, a = f.asset;
  box.innerHTML = `<div class="fd"><div class="row">${sevTag(v.sev)} ${kevTag(v.kev)}<span class="grow"></span><span class="muted small">plugin ${v.plugin}</span></div>
    <h3>${esc(v.title)}</h3><div class="mono small">${esc(v.cves.join(", ") || "no CVE - configuration finding")}${v.cwe ? ` · ${esc(v.cwe)}` : ""}</div>
    <table class="kv"><tr><td>Asset</td><td><b class="mono">${esc(e.asset)}</b> (${esc(a.ip)}) · ${esc(a.os)}</td></tr><tr><td>Owner</td><td>${esc(a.owner)}</td></tr>
      <tr><td>Criticality / exposure</td><td>${a.crit}/5 · ${EXPO[a.exposure] || esc(a.exposure)}${a.mitig.length ? ` · controls: ${esc(a.mitig.join(", "))}` : ""}</td></tr>
      <tr><td>CVSS v3.1</td><td><b>${v.cvss || "-"}</b> <span class="mono small">${esc(v.vector || "")}</span></td></tr><tr><td>Exploitation</td><td>${esc(v.exploit)}</td></tr>
      <tr><td>Found by</td><td>${esc(e.by.join(", "))} scan(s) · first seen ${when(e.first_t)}</td></tr><tr><td>Status</td><td><b>${esc(e.status)}</b>${e.validated ? ` · validated: ${esc(e.validated)}` : ""}</td></tr></table>
    <div class="label">Description</div><p class="small">${esc(v.desc)}</p>
    <div class="label">Evidence (plugin output)</div><pre class="code small">${esc(e.evidence)}</pre>
    <div class="label">Solution</div><p class="small">${esc(v.solution)}</p>
    <div class="row wrap"><button id="fd-val">🔬 Validate</button><button class="ghost" id="fd-ask">🧑‍🏫 Ask about this finding</button></div><div id="fd-valres"></div>
    <div class="label">Triage</div><div class="row wrap"><span>Priority</span><span class="seg">${[1, 2, 3, 4].map((p) => `<button class="mini ${e.priority === p ? "on" : ""}" data-p="${p}">P${p}</button>`).join("")}</span>
      <span>Status</span><select id="fd-st">${["Open", "In remediation", "False positive"].map((s) => `<option ${e.status === s ? "selected" : ""}>${s}</option>`).join("")}${!["Open", "In remediation", "False positive"].includes(e.status) ? `<option selected disabled>${esc(e.status)}</option>` : ""}</select></div>
    ${f.policy ? `<div class="why small"><b>Policy:</b> ${esc(f.policy)}</div>` : `<div class="muted small">Set your priority - the policy breakdown appears afterwards so you can check your reasoning.</div>`}
    <label class="fld">Notes <textarea id="fd-notes" rows="2" placeholder="e.g. Validated: RHEL back-port (RHSA-2022:0258).">${esc(e.notes)}</textarea></label>
    <div class="label">Fix options</div><div class="small">${f.fixes.map((x) => `✔ ${esc(x)}`).join("<br>")}${f.mitigations.length ? `<br><span class="muted">Compensating controls: ${esc(f.mitigations.join("; "))}</span>` : ""}</div>
    <div class="row wrap acts"><button class="primary" id="fd-plan">🛠️ Plan a change</button><button id="fd-exc">📝 Request risk exception</button></div>
    ${f.exceptions.length ? `<div class="label">Exceptions</div>${f.exceptions.map((x) => `<div class="small">${esc(x.id)} · owner ${esc(x.owner)} · ${x.expiry_days} days</div>`).join("")}` : ""}</div>`;
  $("#fd-val", box).onclick = async () => {
    const r = await vm("validate", { key });
    $("#fd-valres", box).innerHTML = `<div class="${r.result === "confirmed" ? "warnbox" : "why"} small"><b>${r.result === "confirmed" ? "Confirmed - real" : "False positive"}</b>: ${esc(r.how)}</div>`;
    refresh();
  };
  $$("[data-p]", box).forEach((b) => b.onclick = async () => { await vm("finding_set", { key, priority: +b.dataset.p }); refresh(); detail(el, key, refresh); });
  $("#fd-st", box).onchange = async (ev) => {
    if (ev.target.value === "False positive" && !e.validated && !(await confirmBox("Marking False positive without validating first is how real vulnerabilities get ignored. Mark it anyway?", "Mark it"))) { ev.target.value = e.status; return; }
    await vm("finding_set", { key, status: ev.target.value }); refresh(); detail(el, key, refresh);
  };
  $("#fd-notes", box).oninput = debounce((ev) => vm("finding_set", { key, notes: ev.target.value }), 600);
  $("#fd-plan", box).onclick = () => go("remediation", { asset: e.asset });
  $("#fd-ask", box).onclick = () => mentorAsk(`Explain this finding for me: what it means, whether the evidence proves it, and how you'd prioritize it: ${v.title} on ${e.asset}.`);
  $("#fd-exc", box).onclick = () => exceptionForm(key, a, v, () => { refresh(); detail(el, key, refresh); });
}

function exceptionForm(key, a, v, done) {
  const b = modal(`<div class="exf"><h3>📝 Risk exception - ${esc(v.title)}</h3><div class="muted small">${esc(a.name)} · owner on file: ${esc(a.owner)}</div>
    <label class="fld">Risk owner (who accepts this risk) <input id="ex-owner" placeholder="Business owner of the system"></label>
    <label class="fld">Justification - why can't it be fixed now? <textarea id="ex-just" rows="3"></textarea></label>
    <label class="fld">Compensating controls in place <textarea id="ex-ctl" rows="2" placeholder="e.g. Firewall ACL - only the yard terminals; SOC monitoring alerts"></textarea></label>
    <label class="fld">Expires in (days, max 90) <input id="ex-days" type="number" min="1" max="365" value="90" class="num"></label>
    <label class="fld">Remediation / replacement plan <textarea id="ex-plan" rows="2"></textarea></label>
    <div class="row end"><button class="ghost" id="ex-no">Cancel</button><button class="primary" id="ex-yes">File exception</button></div></div>`, { sticky: true });
  $("#ex-no", b).onclick = closeModal;
  $("#ex-yes", b).onclick = async () => {
    try {
      const r = await vm("exception_new", { key, form: { owner: $("#ex-owner", b).value, justification: $("#ex-just", b).value, controls: $("#ex-ctl", b).value,
        expiry_days: +$("#ex-days", b).value, plan: $("#ex-plan", b).value } });
      closeModal();
      toast(`Exception ${r.exception.id} filed`, `Quality check: ${r.grade.score}/100`, r.grade.score >= 80 ? "good" : "warn", 7000);
      completed(r.completed);
      done();
    } catch (e) { toast("Exception", e.message, "bad"); }
  };
}

// ================================================================== Remediation
export async function remediation(el, arg) {
  const [as, ch, ex] = await Promise.all([vm("assets"), vm("changes"), vm("exceptions")]);
  const cur = arg?.asset || as.assets[0]?.name;
  el.innerHTML = `<div class="tool"><div class="tool-head"><h2>🛠️ Remediation</h2><span class="muted small">Next maintenance window: ${esc(ch.window)}</span></div>
    <div class="tool-body"><div class="two">
      <div class="chg-new"><h3>New change request</h3><label class="fld">Asset <select id="cr-a">${as.assets.map((a) => `<option ${a.name === cur ? "selected" : ""}>${esc(a.name)}</option>`).join("")}</select></label>
        <div id="cr-acts"></div>
        <div class="label">Change type</div>
        <label class="opt-row"><input type="radio" name="cr-k" value="normal" checked><span><b>Normal</b> - CAB-approved, in the Saturday window. For P2-P4.</span></label>
        <label class="opt-row"><input type="radio" name="cr-k" value="emergency"><span><b>Emergency</b> - expedited approval, done now. Only for P1 (48 h SLA).</span></label>
        <label class="fld">Justification / risk / rollback <textarea id="cr-why" rows="3" placeholder="What and why · risk · rollback plan · how you'll verify (rescan)"></textarea></label>
        <button class="primary wide" id="cr-go">Submit & implement</button>
        <p class="muted small">After a change, verify with a rescan that can see the fix. Mitigations reduce risk but leave the finding open - file an exception.</p></div>
      <div><h3>Changes</h3>${ch.changes.length ? `<table class="tbl small"><tr><th>ID</th><th>Asset</th><th>Action</th><th>Type</th><th>Status</th></tr>${ch.changes.map((c) => `<tr title="${esc(c.result)}"><td class="mono">${esc(c.id)}</td><td class="mono">${esc(c.asset)}</td>
          <td>${esc(c.label)}<div class="muted">${esc(c.result)}</div></td><td>${c.kind === "emergency" ? `<span class="tag warn">emergency</span>` : "normal"}</td><td>${c.status === "Failed" ? `<span class="bad">Failed</span>` : "Implemented"}</td></tr>`).join("")}</table>` : `<p class="muted">No changes yet.</p>`}
        <h3>Risk exceptions</h3>${ex.exceptions.length ? `<table class="tbl small"><tr><th>ID</th><th>Finding</th><th>Owner</th><th>Expires</th></tr>${ex.exceptions.map((x) => `<tr><td class="mono">${esc(x.id)}</td><td class="mono">${esc(x.key)}</td><td>${esc(x.owner)}</td><td>${x.expiry_days} d</td></tr>`).join("")}</table>` : `<p class="muted">None.</p>`}</div></div></div></div>`;
  const loadActs = async () => {
    const r = await vm("actions", { asset: $("#cr-a", el).value });
    $("#cr-acts", el).innerHTML = `<div class="label">Action</div>${r.legacy ? `<div class="warnbox small">⚠ Legacy / vendor-locked system - updates may not be allowed.</div>` : ""}${r.actions.map((x, i) => `<label class="opt-row">
      <input type="radio" name="cr-act" value="${esc(x.act)}" ${i === 0 ? "checked" : ""}><span><b>${esc(x.label)}</b>${x.fixes.length ? `<br><span class="small good">fixes: ${esc(x.fixes.join("; "))}</span>` : ""}${x.mitigates.length ? `<br><span class="small warn">reduces risk of: ${esc(x.mitigates.join("; "))}</span>` : ""}</span></label>`).join("")}`;
  };
  $("#cr-a", el).onchange = loadActs;
  await loadActs();
  $("#cr-go", el).onclick = async () => {
    const act = el.querySelector("input[name=cr-act]:checked")?.value;
    const kind = el.querySelector("input[name=cr-k]:checked").value;
    if (!act) return;
    try {
      const r = await vm("change_new", { asset: $("#cr-a", el).value, act, kind, why: $("#cr-why", el).value });
      toast(`${r.change.id} ${r.change.status}`, r.change.result, r.change.status === "Failed" ? "bad" : "good", 8000);
      completed(r.completed);
      remediation(el, { asset: r.change.asset });
    } catch (e) { toast("Change", e.message, "bad"); }
  };
}

// ================================================================== Intel
export async function intel(el) {
  const r = await vm("intel");
  el.innerHTML = `<div class="pad"><h1>📰 Threat intel</h1><p class="muted">Advisories relevant to what Tidemark runs, plus the CISA KEV entries in the scanner's database.</p>
    ${r.advisories.length ? r.advisories.map((a) => `<div class="adv"><div class="row">${a.kev ? `<span class="kev">KEV</span>` : ""}<b>${esc(a.title)}</b><span class="grow"></span><span class="mono small">${esc(a.cves.join(", "))} · CVSS ${a.cvss}</span></div>
      <p>${esc(a.summary)}</p><div class="small"><b>Affected:</b> ${esc(a.product)} - <span class="mono">${esc(a.look_for)}</span></div><div class="small"><b>Action:</b> ${esc(a.action)}</div>
      <div class="row acts"><button class="mini" data-q="${esc(a.look_for.split(" ")[0])}">🗺️ Search the inventory</button></div></div>`).join("") : `<p class="muted">No active advisories for this environment.</p>`}
    <h3>CISA KEV entries (scanner database)</h3><table class="tbl small"><tr><th>CVE</th><th>Product</th><th>Title</th></tr>${r.kev.map((k) => `<tr><td class="mono">${esc(k.cves.join(", "))}</td><td>${esc(k.product)}</td><td>${esc(k.title)}</td></tr>`).join("")}</table></div>`;
  $$("[data-q]", el).forEach((b) => b.onclick = () => { S.aFilter = b.dataset.q; go("assets"); });
}

// ================================================================== Reports
export async function reports(el) {
  const r = await vm("reports");
  const m = r.metrics;
  const bar = (n, max, cls = "") => `<span class="bar ${cls}"><i style="width:${max ? Math.round(100 * n / max) : 0}%"></i></span>`;
  const sevMax = Math.max(1, ...Object.values(m.sev));
  el.innerHTML = `<div class="pad"><h1>📊 Reports</h1>
    <div class="kpis"><div class="kpi"><b>${m.open}</b><span>Open findings</span></div><div class="kpi ${m.kev ? "bad" : ""}"><b>${m.kev}</b><span>Open on CISA KEV</span></div>
      <div class="kpi"><b>${m.sev.Critical}</b><span>Open criticals</span></div><div class="kpi"><b>${m.overdue}</b><span>Past their SLA</span></div>
      <div class="kpi"><b>${m.sla_met_90d}%</b><span>SLA compliance (90 days, ${m.closed_90d} fixed)</span></div><div class="kpi"><b>${m.risk}</b><span>Risk points (policy)</span></div></div>
    <div class="two"><div><h3>Open by severity</h3>${["Critical", "High", "Medium", "Low", "Info"].map((s) => `<div class="bar-row">${sevTag(s)}${bar(m.sev[s], sevMax)}<b>${m.sev[s]}</b></div>`).join("")}
        <h3>Open by priority</h3>${[1, 2, 3, 4].map((p) => `<div class="bar-row">${priTag(p)}${bar(m.pri[p], Math.max(1, ...Object.values(m.pri)))}<b>${m.pri[p]}</b></div>`).join("")}</div>
      <div><h3>MTTR - mean days to remediate (last 90 days)</h3><table class="tbl small"><tr><th>Priority</th><th>MTTR</th><th>SLA</th></tr>${[1, 2, 3, 4].map((p) => `<tr><td>P${p}</td><td>${m.mttr[p]} d</td><td>${r.sla_days[p]} d</td></tr>`).join("")}</table>
        <h3>Riskiest assets</h3>${m.top.length ? `<table class="tbl small">${m.top.map(([n, pts]) => `<tr><td class="mono">${esc(n)}</td><td>${pts} pts</td></tr>`).join("")}</table>` : `<p class="muted">Nothing open.</p>`}
        <p class="muted small">Exceptions on file: ${m.exceptions}. Counts include only findings in the register (scan to populate it).</p></div></div>
    <div class="why">An executive summary turns these into: the trend, the few numbers that matter (KEV, criticals, SLA %), the top risks in business words, and clear asks. Write it from the Tasks page when a mission asks for one.</div></div>`;
}
