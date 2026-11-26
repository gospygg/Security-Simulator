// SOC Analyst - the right-hand drawer: 🎯 Mission / Shift / Clock, 🧑‍🏫 Mentor (SOC persona), 🗒️ Notes (SOC notes only).
import { $, $$, esc, toast, modal, closeModal, md, mentorPanel, notesPanel, api } from "/static/core.js";
import { S, soc, nav, runSearch, refreshSession, DISP } from "./ctx.js";
import { drawCtx, sessionChanged, startMission } from "./app.js";

let box = null, mentor = null, notes = null;

export function init(el) {
  box = el;
  draw();
}
export function unmount() { box = null; mentor = null; notes = null; }

export function toggle(tab) {
  if (S.drawerOpen && S.drawer === tab) S.drawerOpen = false;
  else { S.drawerOpen = true; S.drawer = tab; }
  persist();
  draw();
}
export function show(tab) {
  S.drawerOpen = true;
  S.drawer = tab;
  persist();
  draw();
}
function persist() {
  localStorage.setItem("soc.drawer", S.drawer);
  localStorage.setItem("soc.drawerOpen", S.drawerOpen ? "1" : "0");
  S.root?.querySelector(".soc")?.classList.toggle("no-drawer", !S.drawerOpen);
  drawCtx();
}

export function refresh() {
  if (!box) return;
  if (S.drawer === "mission") draw();
}

function draw() {
  if (!box) return;
  box.innerHTML = `<div class="dr-tabs">${[["mission", "🎯 " + (S.sess?.session?.kind === "challenge" ? "Clock" : S.sess?.session?.kind === "free" ? "Shift" : "Mission")],
    ["mentor", "🧑‍🏫 Mentor"], ["notes", "🗒️ Notes"]].map(([k, l]) => `<button class="${k === S.drawer ? "on" : ""}" data-t="${k}">${l}</button>`).join("")}
    <button class="dr-x" title="Hide panel">✕</button></div><div class="dr-body" id="dr-body"></div>`;
  $$("[data-t]", box).forEach((b) => b.onclick = () => show(b.dataset.t));
  $(".dr-x", box).onclick = () => { S.drawerOpen = false; persist(); };
  const body = $("#dr-body", box);
  if (S.drawer === "mentor") {
    mentor = mentorPanel(body, "soc", () => ({ screen: S.page, alert: S.alertSel, search: S.lastQuery, selection: String(getSelection() || ""), pkfilter: S.page === "pk" ? S.pkFilter : "", pkpacket: S.page === "pk" ? S.pkPacket : "" }),
      { name: "Maya (SOC Lead)", greeting: "Hi, I'm Maya - your SOC lead. Stuck on an alert or a search? Ask me. I'll point you to the evidence and explain the why.",
        quick: ["Where do I start with this alert?", "What search should I run next?", "Explain this event to me", "Is this normal for Kestrel?"] });
  } else if (S.drawer === "notes") {
    const s = S.sess?.session;
    notes = notesPanel(body, "soc", { key: s ? (s.kind === "story" ? "mission-" + s.ref : s.kind === "free" ? "free-roam" : "challenge") : "general",
                                       extraKeys: () => s ? [s.kind === "story" ? "mission-" + s.ref : s.kind === "free" ? "free-roam" : "challenge"] : [] });
  } else {
    drawMission(body);
  }
}

export function mentorAsk(q) {
  if (S.drawer !== "mentor") show("mentor");
  setTimeout(() => mentor?.ask(q), 300);
}

export async function appendNote(text) {
  const s = S.sess?.session;
  const key = s ? (s.kind === "story" ? "mission-" + s.ref : s.kind === "free" ? "free-roam" : "challenge") : "general";
  const cur = await api("/api/notes/get", { mode: "soc", key });
  await api("/api/notes/save", { mode: "soc", key, text: (cur.text ? cur.text.trimEnd() + "\n\n" : "") + text });
  toast("Added to notes", `Page: ${key}`, "good");
  if (S.drawer === "notes") draw();
}

// ------------------------------------------------------------------ mission / shift / clock
function drawMission(body) {
  const sv = S.sess || {};
  const s = sv.session;
  if (!s) {
    body.innerHTML = `<div class="dr-pad"><h3>No mission running</h3><p class="muted">Go to <a href="#" id="dm-home">SOC Home</a> and start a story mission, a Free Roam shift or a Challenge.</p>
      <p class="muted">You can still use Learn, Playbooks, Assets, Detections and the Decoder any time.</p></div>`;
    $("#dm-home", body).onclick = (e) => { e.preventDefault(); nav("home"); };
    return;
  }
  if (s.kind === "free") return drawFree(body, sv.free);
  if (s.kind === "challenge") return drawClock(body, sv.challenge);
  const m = sv.mission;
  const sm = m.summary;
  body.innerHTML = `<div class="dr-pad mission">
    <div class="muted small">Chapter ${m.chapter} · Mission ${m.id}</div><h3>${esc(m.title)}</h3>
    <details class="brief-d"><summary>📨 Briefing from Maya</summary><p>${esc(m.brief)}</p></details>
    <div class="prog"><span>${sm.done}/${sm.total} objectives · score so far ${sm.score}</span><span class="bar"><i style="width:${Math.round(100 * sm.done / sm.total)}%"></i></span></div>
    <div class="objs">${m.objectives.map((o, i) => objHtml(o, i)).join("")}</div>
    <div class="row wrap"><button class="mini ghost" id="dm-guide">📖 Full step-by-step guide</button><span class="grow"></span>
      <button class="primary" id="dm-finish" ${sm.complete ? "" : "disabled"}>🏁 Finish mission</button></div></div>`;
  wireObjectives(body, m);
  $("#dm-guide", body).onclick = () => nav("learn", { tab: "guides", id: m.id });
  $("#dm-finish", body).onclick = finish;
}

function objHtml(o, i) {
  const icon = o.done ? "✅" : { answer: "❓", triage: "⚖️", case: "🗂️", report: "📝", handoff: "🤝" }[o.type];
  let ctl = "";
  if (!o.done) {
    if (o.type === "answer") {
      const input = o.options ? `<select data-ans="${o.id}"><option value="">- choose -</option>${o.options.map((x) => `<option>${esc(x)}</option>`).join("")}</select>`
        : o.kind === "yesno" ? `<select data-ans="${o.id}"><option value="">- choose -</option><option>yes</option><option>no</option></select>`
        : `<input data-ans="${o.id}" placeholder="${o.kind === "number" ? "a number" : o.kind === "ip" ? "an IP address" : o.kind === "time" ? "HH:MM (UTC)" : "your answer"}">`;
      ctl = `<div class="row">${input}<button class="mini primary" data-chk="${o.id}">Check</button></div>`;
    } else if (o.type === "triage") ctl = `<button class="mini" data-al="${o.alert_id}">Open alert ${o.alert_id}</button>`;
    else if (o.type === "case") ctl = `<button class="mini" data-go="cases">Open Investigations</button>`;
    else if (o.type === "report") ctl = `<button class="mini primary" data-rep="1">📝 Write the report</button>`;
    else if (o.type === "handoff") ctl = `<button class="mini primary" data-hand="1">🤝 Write the handoff</button>`;
  }
  const guide = o.guide?.length ? `<ol class="guide">${o.guide.map((g) => `<li>${esc(g.say)}${g.spl ? `<div class="g-spl"><code>${esc(g.spl)}</code> <button class="mini" data-run="${esc(g.spl)}">▶ Run</button></div>` : ""}</li>`).join("")}</ol>` : "";
  const more = !o.done && (o.hints < o.guide_total || (o.type === "answer" && !o.answer));
  return `<div class="obj ${o.done ? "done" : ""}"><div class="o-h"><span>${icon}</span><span>${esc(o.text)}</span></div>
    ${o.done && o.type === "answer" ? `<div class="o-ans">Answer: <b>${esc(Array.isArray(o.answer) ? o.answer.join(" / ") : o.answer)}</b></div>` : ""}
    ${o.done && o.explain ? `<div class="o-exp">💡 ${esc(o.explain)}</div>` : ""}
    ${!o.done && o.answer && o.type === "answer" ? `<div class="o-ans warn">Revealed answer: <b>${esc(Array.isArray(o.answer) ? o.answer[0] : o.answer)}</b> - type it in to continue.</div>` : ""}
    ${ctl}${guide}
    ${more ? `<button class="mini ghost hintb" data-hint="${o.id}">💡 ${o.hints < o.guide_total ? `Hint - show step ${o.hints + 1} of ${o.guide_total}` : "Show me the answer"}</button>` : ""}</div>`;
}

function wireObjectives(body, m) {
  $$("[data-chk]", body).forEach((b) => b.onclick = async () => {
    const id = b.dataset.chk;
    const v = $(`[data-ans="${id}"]`, body).value;
    if (!v.trim()) return;
    const r = await soc("story_answer", { id, answer: v });
    toast(r.correct ? "Correct ✅" : "Not quite", r.correct ? (r.explain || "") : "Check the hint for the next step - no penalty for trying again beyond a small score change.", r.correct ? "good" : "warn");
    await refreshSession();
    draw();
  });
  $$("[data-ans]", body).forEach((i) => i.onkeydown = (e) => { if (e.key === "Enter") $(`[data-chk="${i.dataset.ans}"]`, body)?.click(); });
  $$("[data-hint]", body).forEach((b) => b.onclick = async () => { await soc("story_hint", { id: b.dataset.hint }); await refreshSession(); draw(); });
  $$("[data-run]", body).forEach((b) => b.onclick = () => runSearch(b.dataset.run, ""));
  $$("[data-al]", body).forEach((b) => b.onclick = () => nav("incidents", { select: b.dataset.al }));
  $$("[data-go]", body).forEach((b) => b.onclick = () => nav(b.dataset.go));
  $$("[data-rep]", body).forEach((b) => b.onclick = reportForm);
  $$("[data-hand]", body).forEach((b) => b.onclick = handoffForm);
}

export function reportForm() {
  const prev = S.sess?.mission?.report?.form || {};
  const b = modal(`<div class="rep"><h2>📝 Incident report</h2><p class="muted">Written for Incident Response. Facts, UTC times, defanged indicators. Playbooks ▸ Procedures ▸ Incident report has a template.</p>
    ${[["summary", "Summary - what happened, how bad, status now (2-3 sentences)", 3], ["scope", "Scope - hosts, users and data affected, and what you checked that was clean", 3],
       ["iocs", "Indicators (IOCs) - IPs, domains, hashes, accounts (one per line, defanged is fine)", 4], ["actions", "Actions taken - what, who, when", 3],
       ["recommendations", "Recommendations - how to stop it happening again", 3]].map(([k, l, r]) => `<label class="blk">${l}<textarea data-f="${k}" rows="${r}">${esc(prev[k] || "")}</textarea></label>`).join("")}
    <div class="row end"><button class="ghost" id="rp-c">Cancel</button><button class="primary" id="rp-s">Submit report</button></div><div id="rp-g"></div></div>`, { wide: true });
  $("#rp-c", b).onclick = closeModal;
  $("#rp-s", b).onclick = async () => {
    const form = {};
    $$("[data-f]", b).forEach((t) => form[t.dataset.f] = t.value);
    const g = await soc("story_report", { form });
    $("#rp-g", b).innerHTML = `<div class="grade ${g.score >= 70 ? "ok" : "no"}"><div class="g-h"><b>Report graded</b><span class="g-s">${g.score}/100</span></div>
      <table class="kv">${g.items.map(([n, p, m, tip]) => `<tr><td>${esc(n)}</td><td>${p}/${m}</td><td class="small">${esc(tip)}</td></tr>`).join("")}</table>
      <div class="muted small">You can edit and resubmit to improve it.</div></div>`;
    await refreshSession();
    draw();
  };
}

function handoffForm() {
  const b = modal(`<div class="rep"><h2>🤝 Shift handoff</h2><p class="muted">For the next shift: every alert still open (by ID), its status, and exactly what they should do next. Mention anything waiting on IR.</p>
    <textarea id="hf-t" rows="12" style="width:100%" placeholder="N-0003 - Impossible travel for lbrooks - not triaged yet. Check the calendar for travel and the VPN logs, likely benign.&#10;N-0004 - …">${esc(S.sess?.mission?.handoff || "")}</textarea>
    <div class="row end"><button class="ghost" id="hf-c">Cancel</button><button class="primary" id="hf-s">Submit handoff</button></div><div id="hf-g"></div></div>`, { wide: true });
  $("#hf-c", b).onclick = closeModal;
  $("#hf-s", b).onclick = async () => {
    const g = await soc("story_handoff", { text: $("#hf-t", b).value });
    $("#hf-g", b).innerHTML = `<div class="grade ${g.score >= 70 ? "ok" : "no"}"><div class="g-h"><b>Handoff graded</b><span class="g-s">${g.score}/100</span></div>
      <table class="kv">${g.items.map(([n, p, m, tip]) => `<tr><td>${esc(n)}</td><td>${p}/${m}</td><td class="small">${esc(tip)}</td></tr>`).join("")}</table></div>`;
    await refreshSession();
    draw();
  };
}

async function finish() {
  const r = await soc("story_finish");
  await sessionChanged();
  nav("home");
  const b = modal(`<div class="debrief"><div class="stars">${"★".repeat(r.stars)}${"☆".repeat(3 - r.stars)}</div><h2>Mission complete: ${esc(r.title)}</h2>
    <div class="kpis small"><div class="kpi"><b>${r.score}</b><span>Score</span></div><div class="kpi"><b>+${r.xp}</b><span>XP${r.first ? "" : " (replay)"}</span></div></div>
    <div class="label">Debrief from Maya</div><p>${esc(r.debrief)}</p>
    <div class="row end"><button class="ghost" id="db-home">SOC Home</button>${r.next ? `<button class="primary" id="db-next">Next mission ▶</button>` : ""}</div></div>`);
  $("#db-home", b).onclick = () => { closeModal(); nav("home"); };
  if (r.next) $("#db-next", b).onclick = () => { closeModal(); startMission(r.next); };
}

function drawFree(body, f) {
  body.innerHTML = `<div class="dr-pad"><h3>🌐 Free Roam shift</h3>
    <p class="muted">No timers. Alerts arrive every few minutes, mixed into constant normal activity. Take as long as you need on each one.</p>
    <div class="kpis small"><div class="kpi"><b>${f.rating}</b><span>Level - ${esc(f.level)}</span></div><div class="kpi"><b>${f.streak}</b><span>Correct in a row</span></div>
      <div class="kpi"><b>${f.triaged}</b><span>Triaged</span></div><div class="kpi"><b>${f.triaged ? Math.round(100 * f.correct / f.triaged) : 0}%</b><span>Correct</span></div></div>
    <div class="label">How the level works</div>
    <p class="small">Good triage raises it: busier logs, subtler evidence, harder alert types. Misses lower it so it never gets out of hand. Level 1-3 sticks to the basics.</p>
    <div class="label">Every alert, the same routine</div>
    <ol class="small"><li>Read the rule and its logic.</li><li>Drilldown - read the raw events.</li><li>Did it work? Look for a success / a 200 / a process that ran.</li>
      <li>Is it expected? Change Calendar, Assets, Threat Intel.</li><li>Triage with a note.</li></ol>
    <div class="row"><button class="mini" id="fr-ir">🚨 Incident Review</button><button class="mini" id="fr-pb">📒 Playbooks</button></div></div>`;
  $("#fr-ir", body).onclick = () => nav("incidents");
  $("#fr-pb", body).onclick = () => nav("playbooks");
}

function drawClock(body, c) {
  body.innerHTML = `<div class="dr-pad"><h3>⏱ ${esc(c.tier_name)}</h3><div class="bigclock" id="bigclock">-:--</div>
    <p class="muted small">Every alert has an SLA clock (critical 3 min, high 5, medium 8, low 12). Late triage costs points; untriaged alerts score zero.</p>
    <div class="row"><button class="mini" id="ck-ir">🚨 Incident Review</button><span class="grow"></span><button class="mini danger" id="ck-end">Finish now</button></div></div>`;
  $("#ck-ir", body).onclick = () => nav("incidents");
  $("#ck-end", body).onclick = () => S.root.querySelector("#ctx-leave")?.click();
}

export function clockTick(left) {
  const c = box?.querySelector("#bigclock");
  if (c) { c.textContent = `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`; c.classList.toggle("bad", left < 60); }
}
