// SOC Analyst - the SIEM pages: Overview, Incident Review, Search, Investigations, Threat Intel, Change Calendar,
// Assets & Identities, Detections, Decoder.
import { $, $$, esc, toast, modal, closeModal, confirmBox, fmtUTC, plural } from "/static/core.js";
import { S, soc, nav, SEV, DISP, sevBadge, runSearch, refreshSession } from "./ctx.js";
import { badge, sessionChanged } from "./app.js";
import * as drawer from "./drawer.js";

export const PAGES = { overview, incidents, search, cases, intel, calendar, assets, detections, decoder };

// ============================================================ Overview
async function overview(el) {
  const d = await soc("dashboard");
  const maxIdx = Math.max(1, ...Object.values(d.events_by_index));
  el.innerHTML = `<div class="pad"><div class="page-h"><h1>📈 Security Overview</h1><span class="muted">${d.live ? "Last 60 minutes" : "Mission window"} · as of ${esc(d.now_str)} UTC</span></div>
    <div class="kpis">${SEV.slice().reverse().map((s) => `<div class="kpi sevk-${s}"><b>${d.open_by_severity[s]}</b><span>Open ${s}</span></div>`).join("")}
      <div class="kpi"><b>${d.total_alerts}</b><span>Alerts in window</span></div></div>
    <div class="dash-grid">
      <div class="panel"><h3>Events by log source</h3><div class="bars">${Object.entries(d.events_by_index).sort((a, b) => b[1] - a[1]).map(([k, v]) =>
        `<div class="bar-row click" data-idx="${esc(k)}"><span class="bl"><code>index=${esc(k)}</code></span><span class="bar"><i style="width:${Math.round(100 * v / maxIdx)}%"></i></span><span class="bv">${v.toLocaleString()}</span></div>`).join("")}</div>
        <div class="muted small">Click a source to search it.</div></div>
      <div class="panel"><h3>Alerts by detection rule</h3>${d.top_rules.length ? `<table class="tbl">${d.top_rules.map(([r, n]) => `<tr><td>${esc(r)}</td><td>${n}</td></tr>`).join("")}</table>` : `<p class="muted">No alerts yet.</p>`}
        <div class="row"><button class="mini" id="ov-ir">Open Incident Review</button></div></div>
    </div></div>`;
  $$("[data-idx]", el).forEach((r) => r.onclick = () => runSearch(`index=${r.dataset.idx}`));
  $("#ov-ir", el).onclick = () => nav("incidents");
}

// ============================================================ Incident Review
const IR = { filter: { status: "open", sev: "", q: "" } };

async function incidents(el, arg) {
  const r = await soc("alerts");
  if (arg?.select) S.alertSel = arg.select;
  if (!arg?.keep || !el.querySelector(".ir")) {
    el.innerHTML = `<div class="ir"><div class="ir-list"><div class="page-h"><h1>🚨 Incident Review</h1><span class="grow"></span>
        <select id="ir-st"><option value="open">Open</option><option value="all">All</option><option value="closed">Closed / triaged</option></select>
        <select id="ir-sev"><option value="">Any severity</option>${SEV.map((s) => `<option>${s}</option>`).join("")}</select>
        <input id="ir-q" placeholder="Filter by text, host, IP…" style="width:200px"></div>
        <div class="ir-table" id="ir-table"></div></div>
      <div class="ir-detail" id="ir-detail"><div class="empty muted">Select an alert to see its details.</div></div></div>`;
    $("#ir-st", el).value = IR.filter.status;
    $("#ir-sev", el).value = IR.filter.sev;
    $("#ir-q", el).value = IR.filter.q;
    $("#ir-st", el).onchange = (e) => { IR.filter.status = e.target.value; drawTable(el, r); };
    $("#ir-sev", el).onchange = (e) => { IR.filter.sev = e.target.value; drawTable(el, r); };
    $("#ir-q", el).oninput = (e) => { IR.filter.q = e.target.value.toLowerCase(); drawTable(el, r); };
  }
  drawTable(el, r);
  badge();
  if (S.alertSel && r.alerts.some((a) => a.id === S.alertSel)) detail(el, S.alertSel);
}

function drawTable(el, r) {
  const f = IR.filter;
  const rows = r.alerts.filter((a) => (f.status === "all" || (f.status === "open" ? !a.triaged : a.triaged)) && (!f.sev || a.severity === f.sev) &&
    (!f.q || `${a.id} ${a.title} ${a.host} ${a.user} ${a.src} ${a.rule}`.toLowerCase().includes(f.q)));
  const sla = r.sla || {};
  $("#ir-table", el).innerHTML = rows.length ? `<table class="tbl"><tr><th>Time (UTC)</th><th>ID</th><th>Urgency</th><th>Title</th><th>Host / user / source</th><th>Status</th>${Object.keys(sla).length ? "<th>SLA</th>" : ""}</tr>
    ${rows.map((a) => `<tr class="click ${a.id === S.alertSel ? "sel" : ""} ${a.triaged ? "done" : ""}" data-id="${a.id}"><td class="nowrap">${esc(a.time_str.slice(5))}</td><td class="mono">${a.id}</td>
      <td>${sevBadge(a.severity)}</td><td>${esc(a.title)}</td><td class="small">${[a.host, a.user, a.src].filter(Boolean).map(esc).join(" · ")}</td>
      <td>${a.triaged ? `<span class="tag ok">triaged</span>` : `<span class="tag">${esc(a.status)}</span>`}</td>
      ${Object.keys(sla).length ? `<td class="mono ${sla[a.id] < 60 ? "bad" : ""}">${a.triaged ? "" : sla[a.id] != null ? (sla[a.id] < 0 ? "BREACHED" : `${Math.floor(sla[a.id] / 60)}:${String(sla[a.id] % 60).padStart(2, "0")}`) : ""}</td>` : ""}</tr>`).join("")}</table>`
    : `<div class="empty muted">${r.alerts.length ? "No alerts match the filter." : "No alerts yet. In Free Roam they arrive every few minutes - meanwhile, explore Search to learn what normal looks like."}</div>`;
  $$("#ir-table tr.click", el).forEach((tr) => tr.onclick = () => detail(el, tr.dataset.id));
}

async function detail(el, id) {
  S.alertSel = id;
  $$("#ir-table tr.click", el).forEach((tr) => tr.classList.toggle("sel", tr.dataset.id === id));
  const a = await soc("alert", { id });
  const box = $("#ir-detail", el);
  const ri = a.rule_info || {};
  box.innerHTML = `<div class="ad">
    <div class="ad-h">${sevBadge(a.severity)}<span class="mono muted">${a.id}</span><span class="grow"></span>${a.triaged ? `<span class="tag ok">Triaged</span>` : ""}</div>
    <h2>${esc(a.title)}</h2>
    <table class="kv"><tr><td>Detection rule</td><td><b>${esc(a.rule)}</b></td></tr><tr><td>What it detects</td><td>${esc(ri.desc || "")}</td></tr>
      <tr><td>Rule logic</td><td><code>${esc(ri.logic || "")}</code></td></tr>
      <tr><td>Time</td><td>${esc(fmtUTC(a.first))} → ${esc(a.time_str)} UTC</td></tr>
      ${a.host ? `<tr><td>Host</td><td>${ent(a.host)}</td></tr>` : ""}${a.user ? `<tr><td>User</td><td>${ent(a.user)}</td></tr>` : ""}
      ${a.src ? `<tr><td>Source</td><td>${ent(a.src)}</td></tr>` : ""}${a.dest ? `<tr><td>Destination</td><td>${ent(a.dest)}</td></tr>` : ""}
      <tr><td>MITRE ATT&CK</td><td>${(a.mitre || []).map((m) => `<span class="tag">${esc(m)}</span>`).join(" ")}</td></tr></table>
    <div class="row wrap ad-actions"><button class="primary" id="ad-drill">🔎 Drilldown search</button>
      ${a.playbook ? `<button id="ad-pb">📒 Playbook</button>` : ""}<button id="ad-mentor">🧑‍🏫 Ask the mentor</button></div>
    <div class="label">Entities - click to pivot</div><div class="ents">${(a.entities || []).map((e) => `<span class="entity">${esc(e)}
      <button class="mini ghost" data-s="${esc(e)}" title="Search for it">🔎</button><button class="mini ghost" data-i="${esc(e)}" title="Threat intel">🛰️</button></span>`).join("")}</div>
    ${a.related?.length ? `<div class="label">Related alerts (share an entity)</div><ul class="rel">${a.related.map((r) => `<li><a href="#" data-rel="${r.id}">${r.id}</a> ${esc(r.title)} <span class="muted">${esc(r.time_str)}</span></li>`).join("")}</ul>` : ""}
    <div class="label">Status & owner</div>
    <div class="row wrap"><select id="ad-status">${["new", "in progress", "pending", "resolved", "closed"].map((s) => `<option ${s === a.status ? "selected" : ""}>${s}</option>`).join("")}</select>
      <button class="mini" id="ad-own">${a.owner ? "Owner: " + esc(a.owner) : "Assign to me"}</button></div>
    <div class="label">Comments</div><div class="cmts">${(a.comments || []).map((c) => `<div class="cmt"><span class="muted">${esc(fmtUTC(c.t))}</span> ${esc(c.text)}</div>`).join("") || `<div class="muted small">No comments.</div>`}</div>
    <div class="row"><input id="ad-cmt" placeholder="Add a comment (what you checked / found)" class="grow"><button class="mini" id="ad-cmt-b">Add</button></div>
    <div class="triage-box">${a.triaged ? gradeHtml(a.triage, a.grade) : `<button class="primary big" id="ad-tri">⚖️ Triage this alert</button>
      <div class="muted small">Investigate first: what happened, did it work, is it expected? Then choose a disposition and severity.</div>`}</div></div>`;
  $("#ad-drill", box).onclick = () => runSearch(a.drilldown);
  if ($("#ad-pb", box)) $("#ad-pb", box).onclick = () => nav("playbooks", { id: a.playbook });
  $("#ad-mentor", box).onclick = () => { drawer.show("mentor"); drawer.mentorAsk(`I'm looking at alert ${a.id} (${a.title}). Where should I start investigating?`); };
  $$("[data-s]", box).forEach((b) => b.onclick = () => runSearch(`index=* "${b.dataset.s}"`, "", ""));
  $$("[data-i]", box).forEach((b) => b.onclick = () => nav("intel", { ioc: b.dataset.i }));
  $$("[data-rel]", box).forEach((x) => x.onclick = (e) => { e.preventDefault(); detail(el, x.dataset.rel); });
  $("#ad-status", box).onchange = (e) => soc("alert_update", { id, status: e.target.value }).then(() => toast("Status updated", `${id} → ${e.target.value}`));
  $("#ad-own", box).onclick = () => soc("alert_update", { id, owner: "me", status: a.status === "new" ? "in progress" : a.status }).then(() => detail(el, id));
  $("#ad-cmt-b", box).onclick = async () => { const v = $("#ad-cmt", box).value.trim(); if (!v) return; await soc("alert_update", { id, comment: v }); detail(el, id); };
  const tb = $("#ad-tri", box);
  if (tb) tb.onclick = () => triageForm(el, a);
}

const ent = (v) => `<span class="mono">${esc(v)}</span>`;

function gradeHtml(t, g) {
  g = g || t;
  return `<div class="grade ${g.correct ? "ok" : "no"}"><div class="g-h"><b>${g.correct ? "✅ Correct disposition" : "❌ Not quite"}</b><span class="g-s">${g.score}/100</span></div>
    <div class="small">You chose: <b>${esc(DISP[t.disposition] || t.disposition)}</b>, severity <b>${esc(t.severity)}</b></div>
    <div class="small">Answer: <b>${esc(g.answer.disposition_label)}</b>, severity <b>${esc(g.answer.severity)}</b></div>
    <table class="kv">${g.items.map(([n, p, m, tip]) => `<tr><td>${esc(n)}</td><td>${p}/${m}</td><td class="small">${esc(tip)}</td></tr>`).join("")}</table>
    <div class="label">What really happened</div><p>${esc(g.why)}</p><div class="label">The clue that proves it</div><p>${esc(g.clue)}</p></div>`;
}

function triageForm(el, a) {
  const b = modal(`<div class="tri"><h2>⚖️ Triage ${esc(a.id)}</h2><div class="muted">${esc(a.title)}</div>
    <div class="label">Disposition - what is it?</div>
    ${Object.entries(DISP).map(([k, v]) => `<label class="opt"><input type="radio" name="disp" value="${k}"> ${esc(v)}</label>`).join("")}
    <div class="label">Severity</div><div class="row">${SEV.map((s) => `<label class="opt inline"><input type="radio" name="sev" value="${s}"> ${sevBadge(s)}</label>`).join("")}</div>
    <div class="muted small">Rule default: ${esc(a.severity)}. Raise it if the attack worked or hit something critical; lower it for blocked or benign activity.</div>
    <div class="label">Analyst note - what you checked, what you found, why you decided</div>
    <textarea id="tri-note" rows="5" style="width:100%" placeholder="e.g. 112 failed SSH logins from 203.0.113.7 against WEB01 in 9 minutes. Searched for successes from that IP: none. Blocked at FW01. True positive, failed."></textarea>
    <div class="row end"><button class="ghost" id="tri-c">Cancel</button><button class="primary" id="tri-s">Submit triage</button></div></div>`);
  $("#tri-c", b).onclick = closeModal;
  $("#tri-s", b).onclick = async () => {
    const disp = b.querySelector("input[name=disp]:checked")?.value;
    const sev = b.querySelector("input[name=sev]:checked")?.value;
    if (!disp || !sev) return toast("Triage", "Choose a disposition and a severity.", "warn");
    try {
      const r = await soc("triage", { id: a.id, disposition: disp, severity: sev, note: $("#tri-note", b).value });
      closeModal();
      const g = r.grade;
      toast(g.correct ? "Correct ✅" : "Not quite", `${a.id}: ${g.score}/100${r.rating ? ` · Free Roam level ${r.rating.rating} (${r.rating.change >= 0 ? "+" : ""}${r.rating.change})` : ""}`, g.correct ? "good" : "warn");
      await refreshSession();
      drawer.refresh();
      incidents(el, { keep: true, select: a.id });
    } catch (e) { toast("Triage", e.message, "bad"); }
  };
}

// ============================================================ Search
const SR = { last: null, fieldOpen: null, page: 0 };
const TIMES = [["", "Default (mission window / last 60 min)"], ["-15m", "Last 15 minutes"], ["-60m", "Last 60 minutes"], ["-4h", "Last 4 hours"],
               ["-24h", "Last 24 hours"], ["-7d", "Last 7 days"]];

async function search(el, arg) {
  el.innerHTML = `<div class="sr"><div class="sr-bar">
      <textarea id="sr-q" rows="1" spellcheck="false" placeholder='index=linux action=failure | stats count by src_ip | sort -count'>${esc(S.lastQuery)}</textarea>
      <select id="sr-time">${TIMES.map(([v, l]) => `<option value="${v}" ${v === S.earliest ? "selected" : ""}>${l}</option>`).join("")}</select>
      <button class="primary" id="sr-go">Search</button></div>
    <div class="sr-help muted small">Tips: <code>index=…</code> chooses the log source · <code>field=value</code> filters · <code>| stats count by field</code> counts ·
      click any value in the results to add it to the search · Learn ▸ SIEM course for the full guide.
      <a href="#" id="sr-hist">History</a></div>
    <div id="sr-out"></div></div>`;
  const q = $("#sr-q", el);
  const grow = () => { q.style.height = "auto"; q.style.height = Math.min(160, q.scrollHeight) + "px"; };
  q.oninput = grow;
  grow();
  q.onkeydown = (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); run(el); } };
  $("#sr-go", el).onclick = () => run(el);
  $("#sr-time", el).onchange = (e) => { S.earliest = e.target.value; };
  $("#sr-hist", el).onclick = (e) => { e.preventDefault(); history(el); };
  if (arg?.run && S.lastQuery) run(el);
  else if (SR.last && SR.last.query === S.lastQuery) drawResult(el, SR.last);
  else $("#sr-out", el).innerHTML = startHelp();
  q.focus();
}

function startHelp() {
  const ex = ["index=* | stats count by index", "index=linux action=failure", "index=firewall action=allowed | stats count by dest_port | sort -count",
              "index=proxy | stats sum(bytes_out) as sent by src | sort -sent", "index=wineventlog | stats count by EventCode, signature | sort -count"];
  return `<div class="pad"><h3>Start with a search</h3><p class="muted">Not sure what to type? Click one of these:</p>
    <div class="exs">${ex.map((q) => `<button class="ex" data-ex="${esc(q)}"><code>${esc(q)}</code></button>`).join("")}</div></div>`;
}

const SEARCH_HIST = JSON.parse(localStorage.getItem("soc.hist") || "[]");

function history(el) {
  const b = modal(`<h2>Search history</h2>${SEARCH_HIST.length ? `<div class="exs">${SEARCH_HIST.map((q) => `<button class="ex" data-h="${esc(q)}"><code>${esc(q)}</code></button>`).join("")}</div>` : `<p class="muted">No searches yet.</p>`}`);
  $$("[data-h]", b).forEach((x) => x.onclick = () => { closeModal(); runSearch(x.dataset.h, S.earliest); });
}

async function run(el) {
  const q = $("#sr-q", el).value.trim();
  if (!q) return;
  S.lastQuery = q;
  S.earliest = $("#sr-time", el).value;
  const i = SEARCH_HIST.indexOf(q);
  if (i >= 0) SEARCH_HIST.splice(i, 1);
  SEARCH_HIST.unshift(q);
  SEARCH_HIST.length = Math.min(SEARCH_HIST.length, 40);
  localStorage.setItem("soc.hist", JSON.stringify(SEARCH_HIST));
  $("#sr-out", el).innerHTML = `<div class="loading">Searching…</div>`;
  try {
    const r = await soc("search", { query: q, earliest: S.earliest || undefined, latest: S.latest || undefined });
    SR.last = r;
    SR.page = 0;
    drawResult(el, r);
  } catch (e) {
    $("#sr-out", el).innerHTML = `<div class="sr-err"><b>Search error:</b> ${esc(e.message)}<div class="muted small">Check the spelling of commands and fields. Learn ▸ SIEM course shows every command with examples.</div></div>`;
  }
}

function addTerm(term, negate = false) {
  let q = S.lastQuery.trim();
  const pipe = q.indexOf("|");
  const base = pipe >= 0 ? q.slice(0, pipe).trim() : q;
  const rest = pipe >= 0 ? " " + q.slice(pipe) : "";
  q = `${base} ${negate ? "NOT " : ""}${term}${rest}`;
  runSearch(q, S.earliest);
}
const fv = (k, v) => `${k}=${/[\s"=|]/.test(v) || v === "" ? `"${String(v).replace(/"/g, '\\"')}"` : v}`;

function drawResult(el, r) {
  const out = $("#sr-out", el);
  const head = `<div class="sr-head"><b>${r.total.toLocaleString()} ${r.type === "table" ? "results" : "events"}</b>
    <span class="muted">(${esc(fmtUTC(r.earliest))} → ${esc(fmtUTC(r.latest))} UTC · ${r.took}s)</span>
    <span class="grow"></span><button class="mini ghost" id="sr-copy">Copy query</button><button class="mini ghost" id="sr-note">📝 To notes</button></div>`;
  if (r.type === "table") {
    out.innerHTML = head + `<div class="sr-table"><table class="tbl"><tr>${r.columns.map((c) => `<th>${esc(c)}</th>`).join("")}</tr>
      ${r.rows.map((row) => `<tr>${row.map((v, i) => `<td class="cell" data-k="${esc(r.columns[i])}" data-v="${esc(v)}">${esc(v)}</td>`).join("")}</tr>`).join("")}</table>
      ${r.total > r.rows.length ? `<div class="muted small">Showing ${r.rows.length} of ${r.total} rows.</div>` : ""}</div>`;
    $$(".cell", out).forEach((c) => c.onclick = () => {
      if (["count", "dc", "sum", "avg"].some((x) => c.dataset.k.startsWith(x))) return;
      cellMenu(c, c.dataset.k, c.dataset.v);
    });
  } else {
    const tl = r.timeline;
    const max = Math.max(1, ...tl.counts);
    const W = 1000, H = 64, bw = W / tl.counts.length;
    out.innerHTML = head + `<div class="sr-tl" title="Events over time - click a bar to zoom into it"><svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
        ${tl.counts.map((c, i) => `<rect data-i="${i}" x="${i * bw + 0.5}" y="${H - (c / max) * (H - 4)}" width="${Math.max(1, bw - 1)}" height="${(c / max) * (H - 4)}"><title>${fmtUTC(tl.start + i * tl.span)} - ${c} events</title></rect>`).join("")}</svg>
        <div class="tl-axis muted small"><span>${esc(fmtUTC(tl.start).slice(5, 16))}</span><span>${tl.span >= 3600 ? tl.span / 3600 + " h" : tl.span >= 60 ? tl.span / 60 + " min" : tl.span + " s"} per bar</span><span>${esc(fmtUTC(tl.start + tl.counts.length * tl.span).slice(5, 16))}</span></div></div>
      <div class="sr-body"><div class="sr-fields"><div class="label">Fields</div>${r.fields.map((f) => `<div class="fld" data-f="${esc(f.field)}"><span>${esc(f.field)}</span><span class="muted">${f.distinct}</span></div>`).join("")}</div>
        <div class="sr-events" id="sr-events">${r.events.length ? r.events.map((e, i) => `<div class="ev" data-i="${i}"><div class="ev-t mono">${esc(e.time.slice(5))}</div>
          <div class="ev-b"><div class="ev-raw">${esc(e.raw)}</div><div class="ev-meta muted small">index=${esc(e.fields.index)} · sourcetype=${esc(e.fields.sourcetype)} · host=${esc(e.fields.host)}</div></div></div>`).join("")
        : `<div class="empty muted">No events matched. Check the time range and spelling - or the answer really is zero.</div>`}
        ${r.total > r.events.length ? `<div class="muted small pad-s">Showing the newest ${r.events.length} of ${r.total.toLocaleString()} events. Narrow the search or use <code>| stats</code> to see them all at once.</div>` : ""}</div></div>`;
    $$(".sr-tl rect", out).forEach((b) => b.onclick = () => {
      const t0 = tl.start + (+b.dataset.i) * tl.span;
      S.lastQuery = S.lastQuery.replace(/\s(earliest|latest)=\S+/g, "");
      runSearch(`${S.lastQuery.split("|")[0].trim()} earliest=${t0} latest=${t0 + tl.span}${S.lastQuery.includes("|") ? " |" + S.lastQuery.split("|").slice(1).join("|") : ""}`);
    });
    $$(".fld", out).forEach((f) => f.onclick = () => fieldPop(f, r.fields.find((x) => x.field === f.dataset.f)));
    $$(".ev", out).forEach((ev) => ev.onclick = (e) => {
      if (e.target.closest(".ev-fields")) return;
      const open = ev.querySelector(".ev-fields");
      if (open) { open.remove(); return; }
      const d = r.events[+ev.dataset.i];
      ev.querySelector(".ev-b").insertAdjacentHTML("beforeend", `<table class="ev-fields">${Object.entries(d.fields).map(([k, v]) =>
        `<tr><td class="muted">${esc(k)}</td><td class="mono">${esc(v)}</td><td><button class="mini ghost" data-add="${esc(fv(k, v))}">+ add</button><button class="mini ghost" data-not="${esc(fv(k, v))}">− exclude</button></td></tr>`).join("")}</table>`);
      $$("[data-add]", ev).forEach((b) => b.onclick = (x) => { x.stopPropagation(); addTerm(b.dataset.add); });
      $$("[data-not]", ev).forEach((b) => b.onclick = (x) => { x.stopPropagation(); addTerm(b.dataset.not, true); });
    });
  }
  $$("[data-ex]", out).forEach((b) => b.onclick = () => runSearch(b.dataset.ex));
  $("#sr-copy", out).onclick = () => navigator.clipboard.writeText(S.lastQuery).then(() => toast("Copied", S.lastQuery));
  $("#sr-note", out).onclick = () => drawer.appendNote(`Search: ${S.lastQuery}\nResult: ${r.total} ${r.type === "table" ? "rows" : "events"}` +
    (r.type === "table" ? "\n" + [r.columns.join(" | "), ...r.rows.slice(0, 10).map((x) => x.join(" | "))].join("\n") : ""));
}

function fieldPop(anchor, f) {
  const b = modal(`<h2>Field: <code>${esc(f.field)}</code></h2><div class="muted">${f.count.toLocaleString()} events (${f.pct}%) · ${f.distinct} distinct values</div>
    <table class="tbl"><tr><th>Top values</th><th>Count</th><th>%</th><th></th></tr>${f.top.map(([v, n, p]) => `<tr><td class="mono">${esc(v)}</td><td>${n}</td><td>${p}%</td>
      <td class="nowrap"><button class="mini" data-add="${esc(fv(f.field, v))}">+ Add</button><button class="mini ghost" data-not="${esc(fv(f.field, v))}">− Exclude</button></td></tr>`).join("")}</table>
    <div class="row"><button class="mini" id="fp-stats">📊 Count all values: | stats count by ${esc(f.field)}</button></div>`);
  $$("[data-add]", b).forEach((x) => x.onclick = () => { closeModal(); addTerm(x.dataset.add); });
  $$("[data-not]", b).forEach((x) => x.onclick = () => { closeModal(); addTerm(x.dataset.not, true); });
  $("#fp-stats", b).onclick = () => { closeModal(); runSearch(`${S.lastQuery.split("|")[0].trim()} | stats count by ${f.field} | sort -count`, S.earliest); };
}

function cellMenu(c, k, v) {
  const b = modal(`<h3><code>${esc(k)}=${esc(v)}</code></h3><div class="row wrap">
    <button class="primary" id="cm-new">🔎 New search for this value</button><button id="cm-intel">🛰️ Threat intel</button><button id="cm-copy">Copy</button></div>`);
  $("#cm-new", b).onclick = () => { closeModal(); runSearch(`index=* ${fv(k, v)}`, S.earliest); };
  $("#cm-intel", b).onclick = () => { closeModal(); nav("intel", { ioc: v }); };
  $("#cm-copy", b).onclick = () => { navigator.clipboard.writeText(v); closeModal(); };
}

// ============================================================ Investigations (cases)
async function cases(el, arg) {
  const r = await soc("cases");
  const sel = arg?.id || (r.cases.length ? r.cases[r.cases.length - 1].id : null);
  const c = r.cases.find((x) => x.id === sel);
  const report = S.sess?.mission?.has_report;
  el.innerHTML = `<div class="cs"><div class="cs-list"><div class="page-h"><h1>🗂️ Investigations</h1><span class="grow"></span><button class="primary" id="cs-new">+ New case</button></div>
      ${r.cases.length ? r.cases.map((x) => `<div class="cs-it ${x.id === sel ? "on" : ""}" data-id="${x.id}"><b>${esc(x.id)}</b> ${esc(x.title)}<div class="muted small">${plural(x.alerts.length, "alert")} · ${plural(x.timeline.length, "timeline entry")} · ${esc(x.status)}</div></div>`).join("")
        : `<p class="muted">No cases yet. A case groups related alerts into one investigation with a timeline and a report.</p>`}</div>
    <div class="cs-detail">${c ? `<h2>${esc(c.id)} · ${esc(c.title)}</h2>
      <div class="label">Linked alerts</div><div class="row wrap">${c.alerts.map((a) => `<span class="entity mono"><a href="#" data-al="${a}">${a}</a></span>`).join("") || `<span class="muted">none</span>`}
        <button class="mini" id="cs-link">Link alerts…</button></div>
      <div class="label">Timeline (UTC)</div><div class="tl-list">${c.timeline.map((t) => `<div class="tl-row"><span class="mono muted">${esc(fmtUTC(t.t))}</span><span>${esc(t.text)}</span></div>`).join("") || `<div class="muted small">Add entries in time order: first malicious event, detection, each action taken.</div>`}</div>
      <div class="row wrap"><input type="text" id="cs-time" placeholder="YYYY-MM-DD HH:MM (UTC) - blank = now" style="width:230px"><input id="cs-text" placeholder="What happened" class="grow"><button id="cs-add">Add entry</button></div>
      <div class="label">Case notes</div><textarea id="cs-notes" rows="5" style="width:100%">${esc(c.notes || "")}</textarea>
      <div class="row"><button class="mini" id="cs-save">Save notes</button>${report ? `<span class="grow"></span><button class="primary" id="cs-report">📝 Write the incident report</button>` : ""}</div>`
      : `<div class="empty muted">Create a case to start an investigation.</div>`}</div></div>`;
  $$(".cs-it", el).forEach((x) => x.onclick = () => cases(el, { id: x.dataset.id }));
  $("#cs-new", el).onclick = () => linkAlerts(el, r, null);
  if (!c) return;
  $$("[data-al]", el).forEach((x) => x.onclick = (e) => { e.preventDefault(); nav("incidents", { select: x.dataset.al }); });
  $("#cs-link", el).onclick = () => linkAlerts(el, r, c);
  $("#cs-add", el).onclick = async () => {
    const txt = $("#cs-text", el).value.trim();
    if (!txt) return;
    let t = null;
    const raw = $("#cs-time", el).value.trim();
    if (raw) { const p = Date.parse(raw.replace(" ", "T") + (raw.length <= 16 ? ":00Z" : "Z")); if (!isNaN(p)) t = p / 1000; else return toast("Timeline", "Time format: 2026-11-25 14:05", "warn"); }
    await soc("case_add", { id: c.id, text: txt, t });
    await refreshSession(); drawer.refresh();
    cases(el, { id: c.id });
  };
  $("#cs-save", el).onclick = () => soc("case_update", { id: c.id, notes: $("#cs-notes", el).value }).then(() => toast("Saved", "Case notes saved."));
  if ($("#cs-report", el)) $("#cs-report", el).onclick = () => drawer.reportForm();
}

function linkAlerts(el, r, c) {
  const b = modal(`<h2>${c ? "Link alerts to " + esc(c.id) : "New case"}</h2>${c ? "" : `<label>Title <input id="nc-title" style="width:100%" placeholder="e.g. Phishing → malware on WS01"></label>`}
    <div class="label">Alerts in this case</div>${r.alerts.map((a) => `<label class="opt"><input type="checkbox" value="${a.id}" ${c && c.alerts.includes(a.id) ? "checked" : ""}> <span class="mono">${a.id}</span> ${esc(a.title)}</label>`).join("") || `<p class="muted">No alerts yet.</p>`}
    <div class="row end"><button class="ghost" id="nc-c">Cancel</button><button class="primary" id="nc-ok">${c ? "Save" : "Create case"}</button></div>`);
  $("#nc-c", b).onclick = closeModal;
  $("#nc-ok", b).onclick = async () => {
    const ids = $$("input[type=checkbox]:checked", b).map((x) => x.value);
    const res = c ? await soc("case_update", { id: c.id, alerts: ids }) : await soc("case_new", { title: $("#nc-title", b).value, alerts: ids });
    closeModal();
    await refreshSession(); drawer.refresh();
    cases(el, { id: res.id });
  };
}

// ============================================================ Threat intel, calendar, assets, detections, decoder
async function intel(el, arg) {
  el.innerHTML = `<div class="pad"><div class="page-h"><h1>🛰️ Threat Intel</h1></div>
    <p class="muted">Look up an IP, domain or file hash in Leo Park's threat-intel feed and the asset inventory. <b>Unknown is not the same as safe.</b></p>
    <div class="row"><input id="ti-q" placeholder="203.0.113.7  ·  bad-domain.top  ·  sha256" style="width:420px" value="${esc(arg?.ioc || "")}"><button class="primary" id="ti-go">Look up</button></div>
    <div id="ti-out"></div></div>`;
  const go = async () => {
    const v = $("#ti-q", el).value.trim();
    if (!v) return;
    const r = await soc("intel", { ioc: v });
    $("#ti-out", el).innerHTML = `<div class="intel v-${r.verdict}"><div class="row"><b class="mono">${esc(r.ioc)}</b><span class="verdict">${esc(r.verdict.toUpperCase())}</span><span class="muted">${esc(r.type)}</span></div>
      <p>${esc(r.desc)}</p><table class="kv"><tr><td>Source</td><td>${esc(r.source)}</td></tr>${r.first_seen ? `<tr><td>First seen</td><td>${esc(r.first_seen)}</td></tr>` : ""}
      <tr><td>In this session's logs</td><td>${r.seen_in_session} event(s) mention it</td></tr></table>
      <div class="row"><button class="mini" id="ti-s">🔎 Search for it</button></div></div>`;
    $("#ti-s", el).onclick = () => runSearch(`index=* "${v}"`);
  };
  $("#ti-go", el).onclick = go;
  $("#ti-q", el).onkeydown = (e) => { if (e.key === "Enter") go(); };
  if (arg?.ioc) go();
}

async function calendar(el) {
  const r = await soc("calendar");
  el.innerHTML = `<div class="pad"><div class="page-h"><h1>📅 Change Calendar</h1></div>
    <p class="muted">Approved, planned work: changes, deployments, scans, travel, HR notices. Check it on every alert - a lot of scary-looking activity is on here.</p>
    ${r.calendar.length ? `<table class="tbl"><tr><th>When (UTC)</th><th>Who</th><th>What</th></tr>${r.calendar.slice().reverse().map((c) => `<tr><td class="nowrap">${esc(c.time_str)}</td><td>${esc(c.who)}</td><td>${esc(c.what)}</td></tr>`).join("")}</table>`
      : `<p class="muted">Nothing on the calendar for this period.</p>`}</div>`;
}

async function assets(el) {
  const [a, i] = await Promise.all([soc("assets"), soc("identities")]);
  el.innerHTML = `<div class="pad"><div class="page-h"><h1>🖥️ Assets & Identities</h1><span class="grow"></span><input id="as-q" placeholder="Filter…" style="width:220px"></div>
    <p class="muted">Who and what everything is. Criticality tells you how bad a compromise would be.</p>
    <h3>Assets</h3><table class="tbl" id="as-a"><tr><th>Name</th><th>IP</th><th>Role</th><th>Zone</th><th>Criticality</th><th>Owner</th><th>OS</th></tr>
      ${a.assets.map((x) => `<tr><td class="mono"><b>${esc(x.name)}</b></td><td class="mono">${esc(x.ip)}</td><td>${esc(x.role)}</td><td>${esc(x.zone)}</td><td class="crit-${esc(x.crit)}">${esc(x.crit)}</td><td>${esc(x.owner)}</td><td>${esc(x.os)}</td></tr>`).join("")}</table>
    <h3>Identities</h3><table class="tbl" id="as-i"><tr><th>Account</th><th>Name</th><th>Department</th><th>Title</th><th>Workstation</th><th>Flags</th></tr>
      ${i.identities.map((x) => `<tr><td class="mono"><b>${esc(x.user)}</b></td><td>${esc(x.name)}</td><td>${esc(x.dept)}</td><td>${esc(x.title)}</td><td class="mono">${esc(x.host || "")}</td>
        <td>${x.admin ? `<span class="tag dev">admin</span>` : ""}${x.vip ? `<span class="tag">VIP</span>` : ""}${x.service ? `<span class="tag">service</span>` : ""}${x.traveler ? `<span class="tag">travels</span>` : ""}</td></tr>`).join("")}</table></div>`;
  $("#as-q", el).oninput = (e) => {
    const q = e.target.value.toLowerCase();
    $$("#as-a tr, #as-i tr", el).forEach((tr, k) => { if (tr.querySelector("td")) tr.style.display = tr.textContent.toLowerCase().includes(q) ? "" : "none"; });
  };
}

async function detections(el) {
  const r = await soc("detections");
  el.innerHTML = `<div class="pad"><div class="page-h"><h1>📐 Detections</h1></div>
    <p class="muted">The rules that create alerts. Read a rule's logic before you triage its alert - it tells you exactly what the rule saw (and what it didn't).</p>
    ${r.rules.map((x) => `<div class="rule"><div class="row"><b>${esc(x.name)}</b>${sevBadge(x.severity)}${x.mitre.map((m) => `<span class="tag">${esc(m)}</span>`).join("")}</div>
      <div>${esc(x.desc)}</div><pre class="code">${esc(x.logic)}</pre></div>`).join("")}</div>`;
}

async function decoder(el) {
  el.innerHTML = `<div class="pad"><div class="page-h"><h1>🧩 Decoder</h1></div>
    <p class="muted">Attackers hide commands and links. Paste encoded text and pick how to decode it. (Real SOCs use CyberChef for this.)</p>
    <textarea id="dc-in" rows="6" style="width:100%" placeholder="Paste here - e.g. the whole 'powershell -enc ...' command line"></textarea>
    <div class="row wrap">${[["ps", "PowerShell -EncodedCommand"], ["b64", "Base64 → text"], ["url", "URL decode (%27 → ')"], ["hex", "Hex → text"],
                            ["defang", "Defang (safe to share)"], ["refang", "Refang"], ["b64enc", "Text → Base64"]].map(([k, l]) => `<button data-k="${k}">${l}</button>`).join("")}</div>
    <div class="label">Result</div><pre class="code" id="dc-out">-</pre>
    <div class="muted small">PowerShell's -EncodedCommand is Base64 of UTF-16LE text - that's why plain Base64 decoding shows dots between letters.</div></div>`;
  $$("[data-k]", el).forEach((b) => b.onclick = async () => {
    const r = await soc("decode", { kind: b.dataset.k, text: $("#dc-in", el).value });
    $("#dc-out", el).textContent = r.out;
  });
}
