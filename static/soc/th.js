// SOC mode - Threat Intel & Hunting: ATT&CK mapping, IOC pivoting, hypothesis-driven hunts, detection rules and YARA.
// Lives inside the SOC tab only. All calls go to the SOC API as th_<action>.
import { toolStrip } from "/static/tools.js";
import { $, $$, esc, toast, modal, closeModal, confirmBox, md, missionBack, doneMission } from "/static/core.js";
import { S, soc, nav } from "./ctx.js";

const th = (a, b = {}) => soc("th_" + a, b);
const T = { tab: "home", view: null, el: null, clock: null, siemQ: "", siemRes: null, lookup: null, yaraRule: "", yaraRes: null, sample: null,
            attack: null, lesson: null, drill: null, answered: {} };
export const PAGES = { th: draw };

function css() {
  if (document.getElementById("css-th")) return Promise.resolve();
  const l = document.createElement("link");
  l.id = "css-th"; l.rel = "stylesheet"; l.href = "/static/soc/th.css";
  document.head.appendChild(l);
  return new Promise((r) => { l.onload = r; l.onerror = r; });
}

export async function draw(el, arg) {
  await css();
  T.el = el;
  clearInterval(T.clock);
  if (arg?.tab) T.tab = arg.tab;
  T.view = await th("view");
  if (T.view.ended) showResult(T.view.ended);
  if (T.tab === "work" && !T.view.session) T.tab = "home";
  document.body.dataset.help = "soc-th-" + T.tab;
  const tabs = [["home", "🏠 Intel & Hunting"], ["work", "🧭 Workbench"], ["attack", "🗺️ ATT&CK"], ["learn", "🎓 Learn"], ["drills", "🔥 Drills"]];
  el.innerHTML = `<div class="th">
    <div class="th-tabs">${tabs.map(([id, l]) => `<button class="th-tab ${T.tab === id ? "on" : ""} ${id === "work" && !T.view.session ? "dim" : ""}" data-t="${id}">${l}</button>`).join("")}
      <span class="grow"></span>${T.view.session ? `<span class="muted small">Open: <b>${esc(T.view.session.title)}</b></span>` : ""}</div>
    <div class="th-page" id="th-page"></div></div>`;
  $$(".th-tab", el).forEach((b) => b.onclick = () => {
    if (b.dataset.t === "work" && !T.view.session) { toast("Nothing open", "Start a mission, Free Roam or a Challenge first.", "warn"); return; }
    T.tab = b.dataset.t; draw(el);
  });
  toolStrip(el, { work: "hunting", attack: "attack" }[T.tab] || null);
  const page = $("#th-page", el);
  try {
    await ({ home: drawHome, work: drawWork, attack: drawAttack, learn: drawLearn, drills: drawDrills }[T.tab])(page, arg);
  } catch (e) {
    console.error(e);
    page.innerHTML = `<div class="pad"><p class="bad">${esc(e.message)}</p></div>`;
  }
  const _s = T.view.session;
  missionBack(page, _s && ["learn", "attack"].includes(T.tab) ? (_s.kind === "story" ? "Back to the mission" : "Back to work") : null, () => { T.tab = "work"; draw(el); });
}

// =================================================================== HOME
async function drawHome(el) {
  const h = await th("hub");
  const s = h.session;
  const st = h.stats;
  el.innerHTML = `<div class="pad th-home">
    <div class="th-hero"><div><h1>🛰️ Threat Intel &amp; Hunting</h1><div class="muted">Turn intelligence into action: map attacks to MITRE ATT&CK, pivot from one indicator to the attacker's
      infrastructure, hunt for what your alerts missed, and write the detections that catch it next time.</div></div>
      <div class="th-xp"><b>${h.xp}</b><span>Intel & Hunting XP</span></div></div>
    ${s ? `<div class="th-resume"><span>▶ Open: <b>${esc(s.title)}</b></span><button class="primary" id="th-resume">Continue</button></div>` : ""}
    <div class="th-grid">
      <div class="th-card"><h2>📖 Story</h2><p class="muted">Seven chapters with Leo Park from Threat Intel: the vocabulary, ATT&CK, pivoting, six hunts, detection engineering, YARA and a capstone.</p>
        <div class="chapters">${h.chapters.map((c) => `<details class="chap" ${c.missions.some((m) => m.status === "open") ? "open" : ""}>
          <summary><b>Chapter ${c.n}: ${esc(c.title)}</b> <span class="muted">${c.missions.filter((m) => m.status === "done").length}/${c.missions.length}</span>${c.complete ? " ✅" : ""}</summary>
          <div class="muted small cblurb">${esc(c.blurb)}</div>
          <div class="missions">${c.missions.map((m) => `<button class="mis ${m.status}" data-mid="${m.id}" ${m.status === "locked" ? "disabled" : ""}>
            <span class="mid">${m.id}</span><span class="mt">${esc(m.title)}</span>
            <span class="ms">${m.status === "done" ? "★".repeat(m.stars) + "☆".repeat(3 - m.stars) : m.status === "open" ? "▶ Start" : "🔒"}</span></button>`).join("")}</div></details>`).join("")}</div></div>
      <div class="th-side">
        <div class="th-card"><h2>🌐 Free Roam</h2><p class="muted">A random task each time - a pivoting case, a hunt, a detection to tune or a YARA rule - plus a short ATT&CK check. No timer.</p>
          <div class="kpis small"><div class="kpi"><b>${h.free.rating}</b><span>Level (${esc(h.free.level)})</span></div><div class="kpi"><b>${h.free.runs}</b><span>Runs</span></div>
          <div class="kpi"><b>${h.free.answered ? Math.round(100 * h.free.correct / h.free.answered) : 0}%</b><span>Solved</span></div></div>
          <button class="primary" id="th-free">Start a task</button></div>
        <div class="th-card"><h2>⏱ Challenge</h2><p class="muted">Timed sets. Two tries per question, three per rule. Get a B to unlock the next tier.</p>
          <div class="tiers">${h.chal.tiers.map((t) => {
            const best = h.chal.best[String(t.n)];
            const lock = t.n > h.chal.unlocked;
            return `<button class="th-tier ${lock ? "locked" : ""}" data-tier="${t.n}" ${lock ? "disabled" : ""}><span class="tl2"><b>${t.n}. ${esc(t.name)}</b>
              <span class="muted small">${[...new Set(t.parts.map((x) => PART_NAME[x]))].join(" · ")} · ${t.minutes} min${t.hints ? "" : " · no hints"}</span></span><span>${best ? `Best ${best.grade} (${best.pct}%)` : lock ? "🔒" : "▶"}</span></button>`;
          }).join("")}</div></div>
        <div class="th-card"><h2>📊 Your record</h2><div class="kpis small">
          <div class="kpi"><b>${st.pivots}</b><span>Pivots</span></div><div class="kpi"><b>${st.hunts}</b><span>Hunts</span></div><div class="kpi"><b>${st.searches}</b><span>Searches</span></div>
          <div class="kpi"><b>${st.rules_ok}/${st.rules}</b><span>Detections passed</span></div><div class="kpi"><b>${st.yara_ok}/${st.yara}</b><span>YARA passed</span></div>
          <div class="kpi"><b>${st.questions ? Math.round(100 * st.correct / st.questions) : 0}%</b><span>Answers right</span></div></div></div>
      </div></div></div>`;
  $("#th-resume", el)?.addEventListener("click", () => { T.tab = "work"; draw(T.el); });
  $$(".mis", el).forEach((b) => b.onclick = () => b.classList.contains("done") ? doneMission("soc", "th:" + b.dataset.mid, b.querySelector("b, .mt, .t")?.textContent || b.textContent.trim().split("\n")[0], () => start({ kind: "story", id: b.dataset.mid })) : start({ kind: "story", id: b.dataset.mid }));
  $("#th-free", el).onclick = () => start({ kind: "free" });
  $$(".th-tier", el).forEach((b) => b.onclick = async () => {
    if (!(await confirmBox(`Start Challenge tier ${b.dataset.tier}? The clock starts straight away.`, "Start"))) return;
    start({ kind: "challenge", tier: +b.dataset.tier });
  });
}

async function start(body) {
  const cur = T.view?.session;
  if (cur) {
    if (cur.kind === "challenge") { toast("Challenge running", "Finish or leave it first.", "warn"); return; }
    if (!(await confirmBox(`Close "${cur.title}"? Answers in it are lost.`, "Close it"))) return;
  }
  try {
    await th("start", body);
    resetWork();
    T.tab = "work";
    draw(T.el);
  } catch (e) { toast("Can't start", e.message, "bad"); }
}

function resetWork() { T.siemQ = ""; T.siemRes = null; T.lookup = null; T.yaraRule = ""; T.yaraRes = null; T.sample = null; T.answered = {}; }

// =================================================================== WORKBENCH
const PART_ICON = { quiz: "📝", intel: "🔗", hunt: "🎯", detect: "📐", yara: "🧬" };
const PART_NAME = { quiz: "Questions", intel: "Pivoting", hunt: "Hunt", detect: "Detection", yara: "YARA" };

async function drawWork(el) {
  const v = T.view;
  const s = v.session;
  const p = v.part;
  const sm = v.summary;
  el.innerHTML = `<div class="th-work">
    <div class="th-top"><b>${esc(s.title)}</b>
      <div class="th-steps">${v.parts.map((x) => `<button class="step ${x.i === s.pi ? "on" : ""} ${x.done === x.total ? "ok" : ""}" data-i="${x.i}">${PART_ICON[x.type]} ${x.i + 1}. ${PART_NAME[x.type]} <span class="muted">${x.done}/${x.total}</span></button>`).join("")}</div>
      <span class="grow"></span>
      ${v.clock ? `<span class="th-clock" id="th-clock"></span>` : ""}
      <span class="muted small">${sm.earned}/${sm.possible} pts</span>
      <button class="${sm.complete ? "primary" : "ghost"}" id="th-finish">${s.kind === "story" ? "Finish mission" : "Finish"}</button>
      <button class="ghost" id="th-leave">Leave</button></div>
    <div class="th-body">
      <div class="th-tool" id="th-tool"></div>
      <div class="th-qs" id="th-qs"></div></div></div>`;
  $$(".step", el).forEach((b) => b.onclick = async () => {
    T.view = await th("goto", { i: +b.dataset.i });
    T.siemRes = null; T.lookup = null; T.yaraRes = null; T.sample = null;
    drawWork(el);
  });
  $("#th-finish", el).onclick = finish;
  $("#th-leave", el).onclick = async () => {
    if (!(await confirmBox(s.kind === "challenge" ? "Leave the challenge? It will be scored as it stands." : "Leave? Progress in this session is lost.", "Leave"))) return;
    const r = await th("leave");
    if (r.result) showResult(r.result);
    T.tab = "home"; draw(T.el);
  };
  if (v.clock) startClock(v.clock.remaining);
  const tool = $("#th-tool", el);
  const brief = `${v.mission && s.pi === 0 ? `<div class="th-mission"><div class="muted small">Mission ${esc(v.mission.id)}</div>${esc(v.mission.brief)}</div>` : ""}
    <h2>${PART_ICON[p.type]} ${esc(p.title)}</h2><div class="th-brief">${esc(p.brief || "")}</div>`;
  if (p.type === "quiz") await drawQuizTool(tool, brief, v);
  else if (p.type === "intel") drawIntel(tool, brief, p);
  else if (p.type === "hunt" || p.type === "detect") drawSiem(tool, brief, p);
  else if (p.type === "yara") drawYara(tool, brief, p);
  drawQuestions($("#th-qs", el));
}

function startClock(remaining) {
  const end = Date.now() + remaining * 1000;
  const tickc = () => {
    const c = document.getElementById("th-clock");
    if (!c) { clearInterval(T.clock); return; }
    const left = Math.max(0, Math.round((end - Date.now()) / 1000));
    c.textContent = `⏱ ${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
    c.classList.toggle("bad", left < 60);
    if (left <= 0) { clearInterval(T.clock); draw(T.el); }
  };
  tickc();
  T.clock = setInterval(tickc, 1000);
}

async function finish() {
  const sm = T.view.summary;
  if (!sm.complete && T.view.session.kind === "story") { toast("Not yet", `${sm.all - sm.done} question(s) still open.`, "warn"); return; }
  if (!sm.complete && !(await confirmBox(`${sm.all - sm.done} question(s) are still open. Finish anyway?`, "Finish"))) return;
  try {
    const r = await th("finish");
    showResult(r);
    T.tab = "home"; draw(T.el);
  } catch (e) { toast("Can't finish", e.message, "bad"); }
}

function showResult(r) {
  const head = r.kind === "story" ? `${"★".repeat(r.stars)}${"☆".repeat(3 - r.stars)} · ${r.pct}%` :
    r.kind === "challenge" ? `Grade ${r.grade} · ${r.pct}%${r.unlocked ? ` · Tier ${r.unlocked} unlocked!` : ""}` : `${r.pct}% · Level ${r.rating} (${r.delta >= 0 ? "+" : ""}${r.delta})`;
  modal(`<h2>${esc(r.title)}</h2><p class="big">${head}</p><p class="muted">+${r.xp} XP</p>
    ${r.debrief ? `<div class="panel"><b>Debrief</b><p>${esc(r.debrief)}</p></div>` : ""}
    <div class="th-review">${r.review.map((x) => `<div class="rv"><div>${x.ok ? "✅" : "❌"} ${esc(x.q)}</div>
      ${x.ok ? "" : `<div class="small">Answer: <span class="mono">${esc(x.answer)}</span></div>`}${x.explain ? `<div class="muted small pre">${esc(x.explain)}</div>` : ""}</div>`).join("")}</div>
    <div class="row end">${r.next ? `<button class="primary" id="th-next">Next mission ▶</button>` : ""}<button class="ghost" id="th-close">Close</button></div>`, { wide: true });
  $("#th-close").onclick = closeModal;
  $("#th-next")?.addEventListener("click", () => { closeModal(); start({ kind: "story", id: r.next }); });
}

// ---------------------------------------------------------------- quiz tool: the mission's lesson beside the questions
async function drawQuizTool(el, brief, v) {
  let lesson = "";
  if (v.mission) {
    const l = await th("learn", { id: v.mission.learn });
    lesson = `<details class="th-lesson" open><summary><b>📘 ${esc(l.title)}</b> <span class="muted small">(study notes)</span></summary><div class="md">${md(l.body)}</div></details>`;
  } else {
    lesson = `<p class="muted">Stuck? The <b>ATT&CK</b> and <b>Learn</b> tabs have every technique and lesson - your answers here are kept while you look.</p>`;
  }
  el.innerHTML = `<div class="pad">${brief}${lesson}</div>`;
}

// ---------------------------------------------------------------- intel workbench
function drawIntel(el, brief, p) {
  const piv = T.view.pivots || [];
  el.innerHTML = `<div class="pad">${brief}
    <div class="th-search"><input id="ti-q" class="mono" placeholder="hash, domain, IP, e-mail, certificate SHA-1, family or actor" value="${esc(T.lookup?.q || p.start)}">
      <button class="primary" id="ti-go">🔎 Look up</button></div>
    ${piv.length ? `<div class="th-pivots"><span class="muted small">Pivot trail:</span> ${piv.map((x) => `<button class="chip pv" data-q="${esc(x)}">${esc(x.length > 28 ? x.slice(0, 26) + "…" : x)}</button>`).join(" → ")}</div>` : ""}
    <div id="ti-res">${T.lookup ? intelHtml(T.lookup) : `<p class="muted">Start with the hash from the brief. Every value in the results is clickable - click to pivot.</p>`}</div></div>`;
  const go = async (q) => {
    try {
      T.lookup = await th("lookup", { q });
      T.view = await th("view");
      drawIntel(el, brief, p);
    } catch (e) { toast("Lookup failed", e.message, "bad"); }
  };
  $("#ti-go", el).onclick = () => go($("#ti-q", el).value);
  $("#ti-q", el).onkeydown = (e) => { if (e.key === "Enter") go(e.target.value); };
  $$(".pv, .iv", el).forEach((b) => b.onclick = () => go(b.dataset.q));
}

const iv = (x) => `<button class="iv mono" data-q="${esc(x)}">${esc(x)}</button>`;

function intelHtml(r) {
  if (!r.found) return `<div class="panel"><b>No records for</b> <span class="mono">${esc(r.q)}</span>. <span class="muted">Not every indicator leads anywhere - that's normal. Try another.</span></div>`;
  const box = (title, body, src) => `<div class="ti-box"><div class="ti-h">${title}<span class="muted small">${src}</span></div>${body}</div>`;
  let out = `<div class="muted small">Results for <b class="mono">${esc(r.q)}</b>${r.kind ? ` (${esc(r.kind)})` : ""}</div>`;
  for (const sb of r.sandbox) out += box("🧪 Sandbox report", `<table class="kv"><tr><td>SHA-256</td><td>${iv(sb.sha256)}</td></tr><tr><td>Verdict</td><td class="bad">${esc(sb.verdict)}</td></tr>
    <tr><td>Family</td><td>${iv(sb.family)} <span class="muted">(${esc(sb.type)})</span></td></tr><tr><td>File name</td><td class="mono">${esc(sb.filename)}</td></tr>
    <tr><td>First seen</td><td>${esc(sb.first_seen)}</td></tr><tr><td>C2</td><td>${sb.c2.map(iv).join(" ")}</td></tr><tr><td>Mutex</td><td>${iv(sb.mutex)}</td></tr>
    ${sb.dropped.length ? `<tr><td>Dropped</td><td class="mono">${sb.dropped.map(esc).join("<br>")}</td></tr>` : ""}</table>`, "like Any.Run / Hybrid Analysis");
  if (r.whois) out += box("📇 WHOIS", `<table class="kv"><tr><td>Domain</td><td class="mono">${esc(r.whois.domain)}</td></tr><tr><td>Registrar</td><td>${esc(r.whois.registrar)}</td></tr>
    <tr><td>Created</td><td>${esc(r.whois.created)}</td></tr><tr><td>Registrant e-mail</td><td>${iv(r.whois.registrant_email)}</td></tr><tr><td>Registrant</td><td>${esc(r.whois.registrant_org)}</td></tr><tr><td>Name servers</td><td class="mono">${(r.whois.name_servers || []).map(esc).join("<br>")}</td></tr></table>`, "registration record");
  if (r.reverse_whois.length) out += box("🔁 Reverse WHOIS", `<table class="tbl"><tr><th>Domain</th><th>Created</th><th>Registrar</th></tr>${r.reverse_whois.map((x) =>
    `<tr><td>${iv(x.domain)}</td><td>${esc(x.created)}</td><td>${esc(x.registrar)}</td></tr>`).join("")}</table>`, `${r.reverse_whois.length} domain(s) with this registrant`);
  if (r.pdns.length) out += box("🌐 Passive DNS", `<table class="tbl"><tr><th>Resolved to</th><th>First seen</th><th>Last seen</th></tr>${r.pdns.map((x) =>
    `<tr><td>${iv(x.ip)}</td><td>${esc(x.first_seen)}</td><td>${esc(x.last_seen)}</td></tr>`).join("")}</table>`, "historic DNS answers");
  if (r.reverse_pdns.length) out += box("🌐 Reverse passive DNS", `<table class="tbl"><tr><th>Domain</th><th>First seen</th><th>Last seen</th></tr>${r.reverse_pdns.map((x) =>
    `<tr><td>${iv(x.domain)}</td><td>${esc(x.first_seen)}</td><td>${esc(x.last_seen)}</td></tr>`).join("")}</table>`, "domains seen on this IP");
  if (r.ipinfo) out += box("📍 IP info", `<table class="kv">${Object.entries(r.ipinfo).map(([k, v]) => `<tr><td>${esc(k)}</td><td class="mono">${esc(v)}</td></tr>`).join("")}</table>`, "ASN / geolocation");
  for (const c of r.certs) out += box("🔐 TLS certificate", `<table class="kv"><tr><td>SHA-1</td><td>${iv(c.sha1)}</td></tr><tr><td>Subject</td><td class="mono">${esc(c.subject_cn || "")}</td></tr>
    <tr><td>Issuer</td><td>${esc(c.issuer || "")}</td></tr><tr><td>Names (SANs)</td><td>${(c.sans || []).map(iv).join(" ")}</td></tr>
    ${c.ips?.length ? `<tr><td>Seen on</td><td>${c.ips.map(iv).join(" ")}</td></tr>` : ""}<tr><td>Valid from</td><td>${esc(c.not_before || "")}</td></tr></table>`, "certificate transparency");
  for (const rp of r.reports) out += box(`📰 ${esc(rp.title)}`, `<div><span class="chip">${esc(rp.tlp)}</span> <span class="muted small">${esc(rp.source)}</span></div>
    <p>${esc(rp.summary)}</p><div class="small">Family: ${iv(rp.family)} · Actor: ${iv(rp.actor)}</div>
    ${rp.ttps?.length ? `<div class="small">TTPs: ${rp.ttps.map((t) => `<span class="tag">${esc(t)}</span>`).join(" ")}</div>` : ""}`, "intel report");
  return out;
}

// ---------------------------------------------------------------- SIEM (hunts + detections)
function drawSiem(el, brief, p) {
  const isDet = p.type === "detect";
  el.innerHTML = `<div class="pad">${brief}
    ${p.mitre ? `<div class="small">ATT&CK: ${p.mitre.map((m) => `<span class="tag" title="${esc(m.desc)}">${esc(m.id)} ${esc(m.name)}</span>`).join(" ")}</div>` : ""}
    <div class="muted small">No alerts fired - only the raw logs (indexes: edr, dns, proxy, firewall, wineventlog, linux, web, email). Time range: the last 4 hours.
      <button class="ghost mini" id="ts-assets">Assets &amp; Identities ↗</button> <button class="ghost mini" id="ts-dec">Decoder ↗</button></div>
    <div class="th-search"><textarea id="ts-q" class="mono" rows="2" placeholder="index=edr process=powershell.exe">${esc(T.siemQ)}</textarea>
      <div class="col"><button class="primary" id="ts-go">▶ Search</button>${isDet ? `<button id="ts-sub">📐 Submit as rule</button>` : ""}</div></div>
    ${p.hint_query ? `<details class="small"><summary class="muted">Need a starting point?</summary><button class="mono iv" id="ts-hint">${esc(p.hint_query)}</button></details>` : ""}
    <div id="ts-res">${T.siemRes ? siemHtml(T.siemRes) : `<p class="muted">Search the logs. Use <span class="mono">| stats count by field</span> to stack values and spot the rare ones.</p>`}</div></div>`;
  const run = async () => {
    T.siemQ = $("#ts-q", el).value;
    try {
      T.siemRes = await th("search", { q: T.siemQ });
      S.lastQuery = T.siemQ;
    } catch (e) { T.siemRes = { error: e.message }; }
    $("#ts-res", el).innerHTML = siemHtml(T.siemRes);
    wireSiem(el);
  };
  $("#ts-go", el).onclick = run;
  $("#ts-q", el).onkeydown = (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); run(); } };
  $("#ts-q", el).oninput = (e) => { T.siemQ = e.target.value; };
  $("#ts-hint", el)?.addEventListener("click", () => { $("#ts-q", el).value = p.hint_query; run(); });
  $("#ts-assets", el).onclick = () => nav("assets");
  $("#ts-dec", el).onclick = () => nav("decoder");
  $("#ts-sub", el)?.addEventListener("click", () => submitAnswer("rule", $("#ts-q", el).value));
  wireSiem(el);
}

function siemHtml(r) {
  if (r.error) return `<div class="panel bad">${esc(r.error)}</div>`;
  const head = `<div class="sr-head"><b>${r.total.toLocaleString()} ${r.type === "table" ? "results" : "events"}</b> <span class="muted small">(${r.took}s)</span></div>`;
  if (r.type === "table") return head + `<div class="th-scroll"><table class="tbl"><tr>${r.columns.map((c) => `<th>${esc(c)}</th>`).join("")}</tr>
    ${r.rows.slice(0, 200).map((row) => `<tr>${row.map((x, i) => `<td class="mono cell" data-k="${esc(r.columns[i])}" data-v="${esc(x)}">${esc(x)}</td>`).join("")}</tr>`).join("")}</table></div>`;
  return head + `<div class="th-siem"><div class="th-fields">${r.fields.slice(0, 18).map((f) => `<details><summary>${esc(f.field)} <span class="muted">${f.distinct}</span></summary>
    ${f.top.map(([v, n]) => `<div class="fv"><button class="mini ghost addf" data-k="${esc(f.field)}" data-v="${esc(v)}" title="add to search">+</button><span class="mono">${esc(v)}</span><span class="muted">${n}</span></div>`).join("")}</details>`).join("")}</div>
    <div class="th-events">${r.events.slice(0, 60).map((e) => `<div class="ev"><span class="muted mono small">${esc(e.time)}</span><div class="mono small">${esc(e.raw)}</div></div>`).join("")}
    ${r.events.length > 60 ? `<p class="muted small">Showing the first 60 - narrow the search.</p>` : ""}</div></div>`;
}

function wireSiem(el) {
  const add = (k, v) => {
    const q = $("#ts-q", el);
    q.value = `${q.value.trim()} ${k}=${/\s/.test(v) ? `"${v}"` : v}`.trim();
    T.siemQ = q.value;
    q.focus();
  };
  $$(".addf", el).forEach((b) => b.onclick = () => add(b.dataset.k, b.dataset.v));
  $$(".cell", el).forEach((c) => c.ondblclick = () => add(c.dataset.k, c.dataset.v));
}

// ---------------------------------------------------------------- YARA
function drawYara(el, brief, p) {
  if (!T.yaraRule) T.yaraRule = p.template;
  el.innerHTML = `<div class="pad">${brief}
    <div class="th-yara">
      <div class="ty-samples"><div class="label">Samples</div>${p.samples.map((x) => `<button class="ty-s ${T.sample?.name === x.name ? "on" : ""}" data-n="${esc(x.name)}">
        <span class="mono">${esc(x.name)}</span><span class="chip ${x.bad ? "bad" : "good"}">${x.bad ? "family" : "clean"}</span></button>`).join("")}</div>
      <div class="ty-view" id="ty-view">${T.sample ? sampleHtml(T.sample) : `<p class="muted">Open a sample to see its strings and bytes.</p>`}</div></div>
    <div class="label">Your rule</div>
    <textarea id="ty-rule" class="mono" rows="11" spellcheck="false">${esc(T.yaraRule)}</textarea>
    <div class="row"><button id="ty-test">🧪 Test against samples</button><button class="primary" id="ty-sub">Submit rule</button></div>
    <div id="ty-res">${T.yaraRes ? yaraResHtml(T.yaraRes) : ""}</div></div>`;
  $$(".ty-s", el).forEach((b) => b.onclick = async () => {
    try { T.sample = await th("sample", { name: b.dataset.n }); } catch (e) { toast("Can't open", e.message, "bad"); return; }
    T.yaraRule = $("#ty-rule", el).value;
    drawYara(el, brief, p);
  });
  $("#ty-rule", el).oninput = (e) => { T.yaraRule = e.target.value; };
  $("#ty-test", el).onclick = async () => {
    try { T.yaraRes = await th("yara_test", { rule: $("#ty-rule", el).value }); } catch (e) { T.yaraRes = { error: e.message }; }
    $("#ty-res", el).innerHTML = yaraResHtml(T.yaraRes);
  };
  $("#ty-sub", el).onclick = () => submitAnswer("rule", $("#ty-rule", el).value);
}

function sampleHtml(x) {
  return `<div><b class="mono">${esc(x.name)}</b> <span class="muted small">${x.size} bytes</span></div>
    <div class="label">Readable strings (ASCII)</div><div class="mono small ty-str">${x.strings.map(esc).join("<br>") || "<span class='muted'>none</span>"}</div>
    <div class="label">UTF-16 ("wide") strings</div><div class="mono small ty-str">${x.wide.map(esc).join("<br>") || "<span class='muted'>none</span>"}</div>
    <details><summary class="label">Hex view</summary><div class="mono small ty-hex">${x.rows.map((r) => `<div><span class="muted">${r.off}</span>  ${esc(r.hex.padEnd(47))}  ${esc(r.asc)}</div>`).join("")}</div></details>`;
}

function yaraResHtml(r) {
  if (r.error) return `<div class="panel bad">Rule error: ${esc(r.error)}</div>`;
  return `<div class="panel ${r.ok ? "good" : ""}"><b>${esc(r.msg)}</b>
    <table class="tbl small"><tr><th>Sample</th><th>Really</th><th>Your rule</th><th>String hits</th></tr>${r.rows.map((x) => `<tr class="${x.match === x.bad ? "" : "badrow"}">
      <td class="mono">${esc(x.name)}</td><td>${x.bad ? "family" : "clean"}</td><td>${x.match ? "MATCH" : "-"}</td>
      <td class="mono">${Object.entries(x.counts).map(([k, n]) => `${esc(k)}:${n}`).join(" ")}</td></tr>`).join("")}</table></div>`;
}

// ---------------------------------------------------------------- questions
function drawQuestions(el) {
  const v = T.view;
  el.innerHTML = `<div class="label">Questions</div>${v.questions.map((q) => qHtml(q, v.session)).join("")}
    ${v.summary.complete ? `<button class="primary wide" id="th-fin2">All done - finish ▶</button>` :
      v.questions.every((q) => q.done) && v.parts.length > 1 ? `<button class="primary wide" id="th-nextp">Next step ▶</button>` : ""}`;
  $$(".q", el).forEach((box) => wireQ(box, v.questions.find((q) => q.id === box.dataset.q)));
  $("#th-fin2", el)?.addEventListener("click", finish);
  $("#th-nextp", el)?.addEventListener("click", async () => {
    const nxt = v.parts.find((x) => x.done < x.total);
    if (!nxt) return;
    T.view = await th("goto", { i: nxt.i });
    T.siemRes = null; T.lookup = null; T.yaraRes = null; T.sample = null; T.siemQ = ""; T.yaraRule = "";
    drawWork($("#th-page"));
  });
}

function qHtml(q, s) {
  let input = "";
  if (q.done) {
    input = `<div class="qa ${q.ok ? "good" : "bad"}">${q.ok ? "✔" : "✖"} ${esc(q.answer)}${q.ok ? ` <span class="muted small">+${q.earned}</span>` : ""}</div>
      ${q.explain ? `<div class="muted small pre">${esc(q.explain)}</div>` : ""}`;
  } else if (q.kind === "choice") {
    input = `<div class="qch">${q.choices.map((c) => `<button class="ch" data-v="${esc(c)}">${esc(c)}</button>`).join("")}</div>`;
  } else if (q.kind === "order") {
    input = `<ol class="qord">${q.choices.map((c) => `<li data-v="${esc(c)}"><span>${esc(c)}</span><span class="nowrap"><button class="mini ghost up">▲</button><button class="mini ghost dn">▼</button></span></li>`).join("")}</ol>
      <button class="mini primary qsend">Check order</button>`;
  } else if (q.kind === "spl_rule") {
    input = `<div class="muted small">Write and test your search in the SIEM on the left, then press <b>📐 Submit as rule</b>.</div>`;
  } else if (q.kind === "yara_rule") {
    input = `<div class="muted small">Write and test your rule on the left, then press <b>Submit rule</b>.</div>`;
  } else {
    input = `<div class="qin"><input class="mono qv" placeholder="${q.kind === "int" ? "number" : "answer"}"><button class="mini primary qsend">Check</button></div>`;
  }
  const res = T.answered[q.id];
  return `<div class="q ${q.done ? (q.ok ? "ok" : "no") : ""}" data-q="${esc(q.id)}">
    <div class="qq pre">${esc(q.q)} <span class="muted small">(${q.pts} pts)</span></div>${input}
    <div class="qmsg small">${res && !q.done ? res : ""}</div>
    ${q.hints.map((h) => `<div class="hint small">💡 ${esc(h)}</div>`).join("")}
    ${q.done ? "" : `<div class="qbtns">${q.hints_total > q.hints.length ? `<button class="mini ghost qhint">Hint (${q.hints.length}/${q.hints_total})</button>` : ""}
      ${s.kind !== "challenge" ? `<button class="mini ghost qrev">Reveal</button>` : ""}${q.tries ? `<span class="muted small">${q.tries} tr${q.tries === 1 ? "y" : "ies"}</span>` : ""}</div>`}</div>`;
}

function wireQ(box, q) {
  if (!q || q.done) return;
  $$(".ch", box).forEach((b) => b.onclick = () => submitAnswer(q.id, b.dataset.v));
  const inp = $(".qv", box);
  if (inp) inp.onkeydown = (e) => { if (e.key === "Enter") submitAnswer(q.id, inp.value); };
  $$(".qord li", box).forEach((li) => {
    $(".up", li).onclick = () => { if (li.previousElementSibling) li.parentNode.insertBefore(li, li.previousElementSibling); };
    $(".dn", li).onclick = () => { if (li.nextElementSibling) li.parentNode.insertBefore(li.nextElementSibling, li); };
  });
  $(".qsend", box)?.addEventListener("click", () => {
    if (q.kind === "order") submitAnswer(q.id, JSON.stringify($$(".qord li", box).map((li) => li.dataset.v)));
    else submitAnswer(q.id, inp.value);
  });
  $(".qhint", box)?.addEventListener("click", async () => {
    try { await th("hint", { qid: q.id }); refreshWork(); } catch (e) { toast("Hint", e.message, "warn"); }
  });
  $(".qrev", box)?.addEventListener("click", async () => {
    if (!(await confirmBox("Reveal the answer? You get no points for this one.", "Reveal"))) return;
    await th("reveal", { qid: q.id });
    refreshWork();
  });
}

async function submitAnswer(qid, value) {
  if (!String(value || "").trim()) { toast("Empty", "Type an answer first.", "warn"); return; }
  try {
    const r = await th("answer", { qid, answer: value });
    if (r.error) { T.answered[qid] = `<span class="bad">${esc(r.error)}</span>`; toast("Check the syntax", r.error, "warn"); }
    else if (r.ok) toast("Correct", r.detail?.msg || "Nice work.", "good");
    else {
      T.answered[qid] = `<span class="bad">${esc(r.detail?.msg || "Not quite - try again.")}</span>`;
      if (r.detail?.rows) T.yaraRes = r.detail;
      toast("Not quite", r.detail?.msg || "Try again.", "warn");
    }
    refreshWork();
  } catch (e) { toast("Couldn't check", e.message, "bad"); }
}

async function refreshWork() {
  T.view = await th("view");
  if (!T.view.session) { draw(T.el); return; }
  drawQuestions($("#th-qs"));
  const top = $(".th-steps");
  if (top) $$(".step", top).forEach((b) => { const x = T.view.parts[+b.dataset.i]; b.classList.toggle("ok", x.done === x.total); b.querySelector(".muted").textContent = `${x.done}/${x.total}`; });
  const fin = $("#th-finish");
  if (fin) fin.className = T.view.summary.complete ? "primary" : "ghost";
}

// =================================================================== ATT&CK
async function drawAttack(el) {
  if (!T.attack) T.attack = await th("attack");
  const a = T.attack;
  el.innerHTML = `<div class="pad"><h2>🗺️ MITRE ATT&CK - Enterprise (training subset)</h2>
    <p class="muted">Columns are tactics (the attacker's goal), cells are techniques (how). Real IDs - search them on attack.mitre.org. Click a technique for a plain-English description.</p>
    <input id="ta-f" class="mono" placeholder="filter: T1059, powershell, kerberos…" style="width:320px">
    <div class="th-matrix">${a.tactics.map((t) => `<div class="tm-col"><div class="tm-h" title="${esc(t.desc)}"><b>${esc(t.name)}</b><span class="mono small">${esc(t.id)}</span></div>
      ${a.techniques.filter((x) => x.tactic === t.name).map((x) => `<button class="tm-t" data-id="${esc(x.id)}" data-s="${esc((x.id + " " + x.name + " " + x.desc).toLowerCase())}">
        <span class="mono small">${esc(x.id)}</span> ${esc(x.name)}</button>`).join("")}</div>`).join("")}</div></div>`;
  $("#ta-f", el).oninput = (e) => {
    const f = e.target.value.toLowerCase().trim();
    $$(".tm-t", el).forEach((b) => b.classList.toggle("hide", !!f && !b.dataset.s.includes(f)));
  };
  $$(".tm-t", el).forEach((b) => b.onclick = () => {
    const x = a.techniques.find((t) => t.id === b.dataset.id);
    modal(`<h2><span class="mono">${esc(x.id)}</span> ${esc(x.name)}</h2><p><b>Tactic:</b> ${esc(x.tactic)}</p><p>${esc(x.desc)}</p>
      <p class="muted small">Sub-techniques have a dot: T1059.001 is PowerShell under T1059 Command and Scripting Interpreter.</p><div class="row end"><button id="tm-x">Close</button></div>`);
    $("#tm-x").onclick = closeModal;
  });
}

// =================================================================== LEARN
async function drawLearn(el) {
  const cat = await th("learn_catalog");
  if (!T.lesson) T.lesson = cat.course[0].id;
  const l = await th("learn", { id: T.lesson });
  el.innerHTML = `<div class="th-learn"><div class="tl-list">${cat.course.map((c, i) => `<button class="${c.id === T.lesson ? "on" : ""}" data-id="${c.id}">${i + 1}. ${esc(c.title)}</button>`).join("")}</div>
    <div class="pad md tl-body"><h1>${esc(l.title)}</h1>${md(l.body)}</div></div>`;
  $$(".tl-list button", el).forEach((b) => b.onclick = () => { T.lesson = b.dataset.id; drawLearn(el); });
}

// =================================================================== DRILLS
async function drawDrills(el) {
  if (T.drill) return drillRun(el);
  const h = await th("hub");
  el.innerHTML = `<div class="pad"><h2>🔥 Drills</h2><p class="muted">Quick-fire practice. No session needed.</p>
    <div class="th-drills">${Object.entries(h.drill_kinds).map(([k, d]) => `<div class="th-card"><h3>${esc(d.title)}</h3><p class="muted small">${esc(d.desc)}</p><button class="primary dk" data-k="${k}">Start</button></div>`).join("")}</div>
    ${h.drills.length ? `<div class="label">Recent</div><table class="tbl">${h.drills.map((x) => `<tr><td>${esc(x.title)}</td><td>${x.right}/${x.total}</td><td class="muted small">${new Date(x.t * 1000).toLocaleString()}</td></tr>`).join("")}</table>` : ""}</div>`;
  $$(".dk", el).forEach((b) => b.onclick = async () => {
    const d = await th("drill_items", { kind: b.dataset.k });
    T.drill = { ...d, i: 0, right: 0, picked: null };
    drillRun(el);
  });
}

function drillRun(el) {
  const d = T.drill;
  if (d.i >= d.items.length) {
    th("drill_done", { kind: d.kind, right: d.right, total: d.items.length }).then((r) => toast("Drill done", `${d.right}/${d.items.length} · +${r.xp} XP`, "good"));
    T.drill = null;
    drawDrills(el);
    return;
  }
  const it = d.items[d.i];
  el.innerHTML = `<div class="pad th-drill"><div class="muted small">${esc(d.title)} · ${d.i + 1}/${d.items.length} · ${d.right} right</div>
    <h3 class="pre">${esc(it.q)}</h3><div class="qch">${it.choices.map((c) => `<button class="ch ${d.picked ? (c === it.answer ? "good" : c === d.picked ? "bad" : "") : ""}" data-v="${esc(c)}" ${d.picked ? "disabled" : ""}>${esc(c)}</button>`).join("")}</div>
    <div class="row">${d.picked ? `<button class="primary" id="dr-next">Next ▶</button>` : ""}<button class="ghost" id="dr-quit">Quit</button></div></div>`;
  $$(".ch", el).forEach((b) => b.onclick = () => { d.picked = b.dataset.v; if (d.picked === it.answer) d.right++; drillRun(el); });
  $("#dr-next", el)?.addEventListener("click", () => { d.i++; d.picked = null; drillRun(el); });
  $("#dr-quit", el).onclick = () => { T.drill = null; drawDrills(el); };
}
