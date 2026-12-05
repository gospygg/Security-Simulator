// Exam Prep mode - CompTIA CySA+ CS0-004.
// Readiness dashboard · practice sets (instant or end-of-set feedback) · full mock exam (85 items, 165 min, PBQs first) ·
// weak-spot review (spaced repetition) · PBQ practice. Multiple-choice questions come from the private CertMaster bank
// (imported from the vault, kept in save/) and the game's own question pool. Owns nothing outside #root.
import { $, $$, esc, toast, modal, closeModal, confirmBox, mentorPanel, notesPanel, modeApi } from "/static/core.js";
import { mountLab } from "/static/examprep/lab.js";

const ep = modeApi("examprep");
const S = { root: null, page: "home", drawer: localStorage.getItem("ep.drawer") || "mentor", drawerOpen: localStorage.getItem("ep.drawerOpen") === "1",
  // PBQ state (shared by PBQ practice, PBQs inside a mock exam and PBQ review)
  q: null, ans: {}, place: {}, pick: null, review: null, ctx: "pbq", setIdx: null,
  // set state
  set: null, item: null, picked: [], timer: null, saveT: null, result: null, hub: null };
const NAV = [["home", "🏠", "Readiness"], ["practice", "🎯", "Practice sets"], ["mock", "⏱", "Mock exam"], ["weak", "🔁", "Weak spots"],
  ["pbq", "🧩", "PBQ practice"], ["history", "📈", "History"]];
const POOLS = { exam: "Exam-coded CertMaster only", certmaster: "All CertMaster", all: "CertMaster + game questions", game: "Game questions only" };

export async function mount(root) {
  if (!document.getElementById("css-examprep")) {
    const l = document.createElement("link");
    l.id = "css-examprep"; l.rel = "stylesheet"; l.href = "/static/examprep/examprep.css";
    document.head.appendChild(l);
    await new Promise((r) => { l.onload = r; l.onerror = r; });
  }
  S.root = root;
  root.innerHTML = `<div class="ep ${S.drawerOpen ? "" : "no-drawer"}">
    <aside class="ep-nav"><div class="ep-brand">📝 <b>Exam Prep</b><span>CompTIA CySA+ · CS0-004</span></div>
      ${NAV.map(([id, ic, l]) => `<button class="nav-it" data-p="${id}"><span class="ni">${ic}</span><span>${l}</span></button>`).join("")}
      <div class="nav-foot small muted">Read the question, then read it again.</div></aside>
    <section class="ep-main"><div class="ep-ctx" id="ep-ctx"></div><div class="ep-page" id="ep-page"></div></section>
    <aside class="ep-drawer" id="ep-drawer"></aside></div>`;
  $$(".ep-nav .nav-it", root).forEach((b) => b.onclick = () => navTo(b.dataset.p));
  drawDrawer();
  // start clean every time the mode opens: what's in progress comes from the save, not from a previous visit to the tab
  Object.assign(S, { page: "home", set: null, item: null, q: null, review: null, ans: {}, place: {}, pick: null, hub: null });
  const sv = await ep("set_view");
  if (sv.auto) showResult(sv.auto);
  if (sv.session) { S.set = sv.session; S.item = sv.item; go("set"); return; }
  const v = await ep("pbq_view");
  if (v.session) { loadQ(v.session, "pbq"); go("run"); } else go("home");
}

export function unmount() {
  clearInterval(S.timer);
  flushDraft();
  document.getElementById("css-examprep")?.remove();
  S.root = null;
}

async function navTo(p) {
  if (S.page === "set" && S.set) {
    if (S.set.mode === "mock") { toast("Exam in progress", "Finish or end the mock exam first - like the real thing, you can't step out.", "warn"); return; }
  }
  if (S.page === "run" && S.q && !S.review && p !== "pbq") flushDraft();
  go(p);
}

async function go(page) {
  clearInterval(S.timer);
  S.page = page;
  const navKey = { run: "pbq", set: S.set?.mode === "mock" ? "mock" : S.set?.mode === "weak" ? "weak" : "practice", result: "history" }[page] || page;
  $$(".ep-nav .nav-it", S.root).forEach((b) => b.classList.toggle("on", b.dataset.p === navKey));
  // Help target: the six pages are examprep-<page>; inside a set, a PBQ, a lab or the results, Help opens that chapter
  document.body.dataset.help = "examprep-" + ({ run: S.q?.lab ? "lab" : "pbq-run", set: S.set?.mode === "mock" ? "mock-run" : "set", result: "result" }[page] || page);
  const el = $("#ep-page", S.root);
  try {
    if (page === "home") await drawHome(el);
    else if (page === "practice") await drawPractice(el);
    else if (page === "mock") await drawMock(el);
    else if (page === "weak") await drawWeak(el);
    else if (page === "pbq") await drawList(el);
    else if (page === "history") await drawHistory(el);
    else if (page === "run") drawRun(el);
    else if (page === "set") drawSet(el);
    else if (page === "result") drawResult(el);
  } catch (e) { console.error(e); el.innerHTML = `<div class="pad bad">${esc(e.message)}</div>`; }
  drawCtx();
}

function drawCtx() {
  const el = $("#ep-ctx", S.root);
  if (!el) return;
  el.innerHTML = `<span class="muted">CompTIA CySA+ CS0-004 · up to 85 questions · 165 minutes · pass 750 / 900</span><span class="grow"></span>
    ${S.set && S.page !== "set" ? `<button class="primary mini" id="ctx-set">Back to ${esc(S.set.title)}</button>` : ""}
    ${S.q && !S.review && S.ctx === "pbq" && S.page !== "run" ? `<button class="primary mini" id="ctx-back">Back to the PBQ</button>` : ""}
    <button class="ghost mini" id="ctx-dr">${S.drawerOpen ? "Hide" : "Show"} coach & notes</button>`;
  $("#ctx-back", el)?.addEventListener("click", () => go("run"));
  $("#ctx-set", el)?.addEventListener("click", () => go("set"));
  $("#ctx-dr", el).onclick = () => {
    S.drawerOpen = !S.drawerOpen;
    localStorage.setItem("ep.drawerOpen", S.drawerOpen ? "1" : "0");
    $(".ep", S.root).classList.toggle("no-drawer", !S.drawerOpen);
    drawDrawer(); drawCtx();
  };
}

function drawDrawer() {
  const box = $("#ep-drawer", S.root);
  if (!box || !S.drawerOpen) return;
  box.innerHTML = `<div class="dr-tabs">${[["mentor", "🧑‍🏫 Coach"], ["notes", "🗒️ Notes"]].map(([k, l]) => `<button class="${k === S.drawer ? "on" : ""}" data-t="${k}">${l}</button>`).join("")}</div>
    <div class="dr-body" id="ep-dr-body"></div>`;
  $$("[data-t]", box).forEach((b) => b.onclick = () => { S.drawer = b.dataset.t; localStorage.setItem("ep.drawer", S.drawer); drawDrawer(); });
  const body = $("#ep-dr-body", box);
  if (S.drawer === "notes") notesPanel(body, "examprep", { key: "cysa" });
  else mentorPanel(body, "examprep", () => ({ screen: S.page }), { name: "Exam coach", greeting: "I'm your CySA+ exam coach. Stuck? Tell me what you're thinking and I'll help you reason it out - I won't just hand you answers.",
    quick: ["What is this question really asking?", "How do I eliminate wrong answers?", "Explain this concept simply", "Which objective is this?"] });
}

const fmt = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
const hm = (s) => s >= 3600 ? `${Math.floor(s / 3600)}:${String(Math.floor(s % 3600 / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}` : fmt(s);
const tone = (p) => p == null ? "none" : p >= 85 ? "good" : p >= 70 ? "ok" : p >= 50 ? "warn" : "bad";

// =================================================================== HOME - readiness
async function drawHome(el) {
  const h = S.hub = await ep("hub");
  const objs = Object.keys(h.objectives);
  el.innerHTML = `<div class="pad ep-home">
    <div class="hero"><div><h1>📝 CySA+ readiness</h1><p class="muted">Each tile is one exam objective. Its score blends your last answers on that objective's questions with your latest PBQ results.
      Gray = not practiced yet. Aim for green across the board before booking the exam.</p></div>
      <div class="hero-btns"><button class="primary" id="eh-mock">⏱ Mock exam</button><button id="eh-prac">🎯 Practice set</button>
      <button id="eh-weak">🔁 Weak spots <span class="ep-pill">${h.weak}</span></button></div></div>
    ${[1, 2, 3, 4].map((dn) => `<div class="label">${dn}.0 ${esc(h.domains[dn].name)} · ${h.domains[dn].weight}% of the exam</div>
      <div class="ep-ready">${objs.filter((o) => o[0] === String(dn)).map((o) => { const r = h.readiness[o]; const c = h.counts[o] || {};
        return `<button class="rt t-${tone(r.score)}" data-obj="${o}" title="Practice objective ${o}"><span class="ro">${o}</span><span class="rn">${esc(h.objectives[o])}</span>
        <span class="rs">${r.score == null ? "—" : r.score + "%"}</span><span class="rd muted small">${r.mcq != null ? `MCQ ${r.mcq}%` : ""}${r.mcq != null && r.pbq != null ? " · " : ""}${r.pbq != null ? `PBQ ${r.pbq}%` : ""}
        ${r.mcq == null && r.pbq == null ? `${(c.exam || 0) + (c.lesson || 0) + (c.game || 0)} questions available` : ""}</span></button>`; }).join("")}</div>`).join("")}
    <div class="ep-grid">
      <div class="card"><h2>📚 Question bank</h2><p><b>${h.bank_n}</b> CertMaster questions from your D340 vault (<b>${h.bank_exam}</b> exam-coded) + <b>${h.game_n}</b> game questions. ${h.answered} answers recorded.</p>
        <p class="muted small">The CertMaster bank lives only on this PC in <span class="mono">save\\examprep</span> - it is never pushed to GitHub.</p></div>
      <div class="card"><h2>📈 Recent results</h2>${h.results.length ? `<table class="tbl">${h.results.slice(0, 5).map((r) => `<tr><td>${esc(r.title)}</td><td><b>${r.pct}%</b>${r.scaled ? ` · ${r.scaled}` : ""}</td><td class="muted small">${new Date(r.t * 1000).toLocaleDateString()}</td></tr>`).join("")}</table>` : `<p class="muted">No sets finished yet.</p>`}</div>
    </div></div>`;
  $("#eh-mock", el).onclick = () => go("mock");
  $("#eh-prac", el).onclick = () => go("practice");
  $("#eh-weak", el).onclick = () => go("weak");
  $$(".rt", el).forEach((b) => b.onclick = () => { S.preObjs = [b.dataset.obj]; go("practice"); });
}

// =================================================================== PRACTICE SET builder
async function drawPractice(el) {
  const h = S.hub || (S.hub = await ep("hub"));
  const chosen = new Set(S.preObjs || Object.keys(h.objectives));
  S.preObjs = null;
  el.innerHTML = `<div class="pad"><h2>🎯 Practice set</h2><p class="muted">Pick the objectives, the size and the question pool. Questions you haven't seen, or got wrong, come up first.</p>
    <div class="builder">
      <div class="card"><div class="row"><b>Objectives</b><span class="grow"></span><button class="mini ghost" id="pb-all">All</button><button class="mini ghost" id="pb-none">None</button></div>
        ${[1, 2, 3, 4].map((dn) => `<div class="bdom"><label class="ck"><input type="checkbox" class="dom-ck" data-d="${dn}"><b>${dn}.0 ${esc(h.domains[dn].name)}</b></label>
          ${Object.keys(h.objectives).filter((o) => o[0] === String(dn)).map((o) => `<label class="ck"><input type="checkbox" class="obj-ck" value="${o}" ${chosen.has(o) ? "checked" : ""}>
          <span><span class="mono">${o}</span> ${esc(h.objectives[o])} <span class="muted small">(${Object.values(h.counts[o] || {}).reduce((a, b) => a + b, 0)})</span></span></label>`).join("")}</div>`).join("")}</div>
      <div class="card"><b>Size</b><div class="seg" id="pb-n">${[10, 25, 50].map((n) => `<button data-n="${n}" class="${n === 25 ? "on" : ""}">${n}</button>`).join("")}<button data-n="0" id="pb-alln" hidden title="Every exam-coded question in the objectives you picked">All</button></div>
        <b>Pool</b><select id="pb-pool">${Object.entries(POOLS).map(([k, l]) => `<option value="${k}" ${k === "all" ? "selected" : ""}>${l}</option>`).join("")}</select>
        <b>Feedback</b><div class="seg" id="pb-fb"><button data-v="1" class="on">After each question</button><button data-v="0">At the end</button></div>
        <label class="ck"><input type="checkbox" id="pb-timed"><span>Timed at exam pace (about 1:56 per question)</span></label>
        <button class="primary wide" id="pb-go">Start practice set</button></div></div></div>`;
  const seg = (id) => $$(`#${id} button`, el).forEach((b) => b.onclick = () => { $$(`#${id} button`, el).forEach((x) => x.classList.remove("on")); b.classList.add("on"); });
  seg("pb-n"); seg("pb-fb");
  const allN = $("#pb-alln", el);
  const syncAll = () => {                      // "All" only makes sense for the exam-coded pool
    allN.hidden = $("#pb-pool", el).value !== "exam";
    if (allN.hidden && allN.classList.contains("on")) { allN.classList.remove("on"); $('#pb-n button[data-n="25"]', el).classList.add("on"); }
  };
  $("#pb-pool", el).onchange = syncAll;
  $("#pb-all", el).onclick = () => $$(".obj-ck", el).forEach((c) => c.checked = true);
  $("#pb-none", el).onclick = () => $$(".obj-ck", el).forEach((c) => c.checked = false);
  $$(".dom-ck", el).forEach((c) => c.onchange = () => $$(".obj-ck", el).filter((o) => o.value[0] === c.dataset.d).forEach((o) => o.checked = c.checked));
  $("#pb-go", el).onclick = () => {
    const objs = $$(".obj-ck", el).filter((c) => c.checked).map((c) => c.value);
    if (!objs.length) { toast("Pick objectives", "Choose at least one objective.", "warn"); return; }
    startSet({ mode: "practice", objs, n: +$("#pb-n .on", el).dataset.n, pool: $("#pb-pool", el).value, instant: $("#pb-fb .on", el).dataset.v === "1", timed: $("#pb-timed", el).checked });
  };
}

async function drawMock(el) {
  const h = S.hub || (S.hub = await ep("hub"));
  const mocks = h.results.filter((r) => r.mode === "mock");
  el.innerHTML = `<div class="pad mock"><h2>⏱ Mock exam</h2>
    <div class="card"><ul class="facts"><li><b>85 items</b>: 7 performance-based items first - 2 hands-on <b>labs</b> and 5 PBQs - then 78 multiple-choice</li><li><b>165 minutes</b>, one clock - the exam submits itself at 0:00 (or untick the timer to take it at your own pace)</li>
      <li>Weighted like CS0-004: Security Operations 34% · Vulnerability Management 26% · Incident Response 24% · Reporting 16%</li>
      <li>The multiple-choice questions keep those weights exactly, whichever question pool you pick (27 · 20 · 19 · 12). With the CertMaster pools, about a third are <b>exam-coded</b></li>
      <li>No feedback until the end. Flag questions and come back to them, like the real exam</li>
      <li>Your result shows an <b>estimated</b> score on the 100–900 scale. CompTIA doesn't publish how raw scores convert, so treat 750 as a guide, not a promise</li></ul>
      <div class="mkopts"><b>Question pool</b><select id="mk-pool">${Object.entries(POOLS).map(([k, l]) => `<option value="${k}" ${k === "certmaster" ? "selected" : ""}>${l}</option>`).join("")}</select>
      <label class="ck"><input type="checkbox" id="mk-timed" checked><span>Timer on (165 minutes, submits itself at 0:00)</span></label>
      <label class="ck"><input type="checkbox" id="mk-instant"><span>Let me check answers as I go (each checked answer locks in)</span></label></div>
      <button class="primary" id="mk-go">Start the mock exam</button></div>
    ${mocks.length ? `<div class="label">Previous mock exams</div><table class="tbl">${mocks.map((r) => `<tr><td>${new Date(r.t * 1000).toLocaleString()}</td><td><b>${r.pct}%</b></td>
      <td class="${r.scaled >= 750 ? "good" : "bad"}">${r.scaled} / 900</td><td class="muted small">${hm(r.secs)}</td></tr>`).join("")}</table>` : ""}</div>`;
  $("#mk-go", el).onclick = async () => {
    const timed = $("#mk-timed", el).checked;
    if (!(await confirmBox(timed ? "Start the 165-minute mock exam now? The clock starts immediately." : "Start the mock exam now, without a timer?", "Start"))) return;
    startSet({ mode: "mock", pool: $("#mk-pool", el).value, timed, instant: $("#mk-instant", el).checked });
  };
}

async function drawWeak(el) {
  const h = S.hub = await ep("hub");
  el.innerHTML = `<div class="pad"><h2>🔁 Weak spots</h2><p class="muted">Questions you got wrong come back until you get them right - then again after 1, 3, 7, 14 and 30 days (spaced repetition).
    CertMaster questions you missed in the course start in this queue.</p>
    <div class="card weakc"><div class="big">${h.weak}</div><div>question${h.weak === 1 ? "" : "s"} due for review</div>
    <button class="primary" id="wk-go" ${h.weak ? "" : "disabled"}>Review ${Math.min(20, h.weak)} now</button></div></div>`;
  $("#wk-go", el).onclick = () => startSet({ mode: "weak", n: 20 });
}

async function startSet(body) {
  if (S.q && !S.review && S.ctx === "pbq" && !(await confirmBox(`Abandon the open PBQ "${S.q.title}"?`, "Abandon"))) return;
  try {
    const v = await ep("set_start", body);
    S.q = null; S.review = null;
    S.set = v.session; S.item = v.item; S.picked = [];
    go("set");
  } catch (e) { toast("Can't start", e.message, "warn"); }
}

// =================================================================== SET RUNNER (practice, weak, mock)
function drawSet(el) {
  const s = S.set;
  if (!s) { go("home"); return; }
  const it = S.item;
  const i = s.cur;
  el.innerHTML = `<div class="xrun">
    <div class="xtop"><b>${esc(s.title)}</b><span class="qno">Question ${i + 1} of ${s.n}</span>
      <button class="ghost ${s.nav[i].flag ? "flagged" : ""}" id="x-flag">${s.nav[i].flag ? "🚩 Flagged" : "⚐ Flag for review"}</button><span class="grow"></span>
      ${s.remaining != null ? `<span class="clock" id="x-clock"></span>` : ""}
      <button class="ghost" id="x-nav">☰ Review all</button><button class="${s.mode === "mock" ? "ghost" : "primary"}" id="x-end">${s.mode === "mock" ? "End exam" : "Finish"}</button></div>
    <div class="xbody" id="x-body"></div>
    <div class="xbot"><button id="x-prev" ${i ? "" : "disabled"}>◀ Previous</button><span class="grow"></span>
      <div class="ep-dots">${s.nav.map((n, k) => `<span class="ep-dot ${k === i ? "cur" : ""} ${n.ok === true ? "ok" : n.ok === false ? "no" : n.done ? "done" : ""} ${n.flag ? "fl" : ""}" data-k="${k}" title="${k + 1}"></span>`).join("")}</div>
      <span class="grow"></span><button class="primary" id="x-next">${i + 1 < s.n ? "Next ▶" : "Review & finish"}</button></div></div>`;
  const body = $("#x-body", el);
  if (it.t === "mcq") drawMcq(body, it, i);
  else { loadQ(it.pbq, "set", i); if (it.review) S.review = { result: it.review, secs: 0, inSet: true }; drawRun(body); }
  $("#x-prev", el).onclick = () => goItem(i - 1);
  $("#x-next", el).onclick = () => (i + 1 < s.n ? goItem(i + 1) : openNav(true));
  $("#x-nav", el).onclick = () => openNav(false);
  $("#x-end", el).onclick = () => openNav(true);
  $("#x-flag", el).onclick = async () => { await saveCur(); const r = await ep("set_flag", { i }); S.set.nav[i].flag = r.flags.includes(i); drawSet(el); };
  $$(".ep-dot", el).forEach((d) => d.onclick = () => goItem(+d.dataset.k));
  clearInterval(S.timer);                  // one clock only: each redraw replaces the last one instead of adding another
  if (s.remaining != null) {
    const end = Date.now() + s.remaining * 1000;
    const tick = () => { const c = $("#x-clock"); if (!c) return; const l = Math.max(0, Math.round((end - Date.now()) / 1000)); c.textContent = `⏱ ${hm(l)}`;
      c.classList.toggle("warn", l < 900); c.classList.toggle("bad", l < 300); if (l <= 0) { clearInterval(S.timer); timeUp(); } };
    tick(); S.timer = setInterval(tick, 1000);
  }                                        // untimed sets show no clock (time taken still appears in the results)
}

async function timeUp() {
  await saveCur();
  toast("Time's up", "The exam has been submitted.", "warn");
  const v = await ep("set_view");
  S.set = null;
  if (v.auto) showResult(v.auto); else go("home");
}

function drawMcq(body, it, i) {
  const rv = it.review;
  S.picked = (it.chosen || []).map(Number);
  body.innerHTML = `<div class="mcq">
    <div class="mq">${esc(it.q)}</div>
    ${it.multi ? `<div class="multi">Select ${it.need}.</div>` : ""}
    <div class="mopts">${it.opts.map((o, k) => { const sel = S.picked.includes(k);
      const cls = rv ? (rv.correct.includes(k) ? "right" : sel ? "wrong" : "") : sel ? "on" : "";
      return `<label class="mopt ${cls}"><input type="${it.multi ? "checkbox" : "radio"}" name="mo" value="${k}" ${sel ? "checked" : ""} ${rv ? "disabled" : ""}><span class="ml">${"ABCDEFGH"[k]}</span><span>${esc(o)}</span>
        ${rv && rv.correct.includes(k) ? `<span class="ep-tag ok">Correct</span>` : rv && sel ? `<span class="ep-tag no">Your answer</span>` : ""}</label>`; }).join("")}</div>
    ${!rv && S.set.instant ? `<button class="primary" id="m-check" ${S.picked.length ? "" : "disabled"}>Check answer</button>` : ""}
    ${rv ? `<div class="mexp ${rv.ok ? "good" : "bad"}"><b>${rv.ok ? "✔ Correct" : "✖ Incorrect"}</b><div class="pre">${esc(rv.explain || "")}</div>
      <div class="muted small">${rv.related?.length ? `Related: ${rv.related.map(esc).join(" · ")}<br>` : ""}${esc((rv.src || []).join(", "))} · <span class="mono">${esc(rv.sid)}</span></div></div>` : ""}
    <div class="mmeta muted small">Objective ${esc(it.obj)} · ${esc(S.set.mode === "mock" ? "" : (it.pool === "exam" ? "exam-coded" : it.pool === "lesson" ? "lesson question" : "game question"))}</div></div>`;
  $$("input[name=mo]", body).forEach((inp) => inp.onchange = () => {
    if (it.multi) S.picked = $$("input[name=mo]", body).filter((x) => x.checked).map((x) => +x.value);
    else S.picked = [+inp.value];
    $$(".mopt", body).forEach((l) => l.classList.toggle("on", l.querySelector("input").checked));
    it.chosen = S.picked;
    S.set.nav[i].done = S.picked.length > 0;
    $$(".ep-dot")[i]?.classList.toggle("done", S.set.nav[i].done);
    ep("set_answer", { i, value: S.picked });
    const c = $("#m-check", body); if (c) c.disabled = !S.picked.length;
  });
  $("#m-check", body)?.addEventListener("click", async () => {
    if (it.multi && S.picked.length !== it.need) { toast("Select " + it.need, `This question needs ${it.need} answers.`, "warn"); return; }
    await ep("set_answer", { i, value: S.picked });
    const r = await ep("set_check", { i });
    it.review = r.review;
    S.set.nav[i].ok = r.review.ok;
    drawSet($("#ep-page", S.root));
  });
}

async function saveCur() {
  if (!S.set) return;
  if (S.item?.t === "pbq" && S.ctx === "set") { syncAns(true); await ep("set_answer", { i: S.set.cur, value: { answers: S.ans, place: S.place } }); }
}

async function goItem(k) {
  if (k < 0 || k >= S.set.n) return;
  await saveCur();
  const v = await ep("set_view", { i: k });
  if (!v.session) { S.set = null; if (v.auto) showResult(v.auto); else go("home"); return; }
  S.set = v.session; S.item = v.item;
  drawSet($("#ep-page", S.root));
  $(".ep-page")?.scrollTo({ top: 0 });
}

async function openNav(finishing) {
  await saveCur();
  const v = await ep("set_view");
  if (!v.session) return;
  S.set = v.session;
  const nav = S.set.nav;
  const un = nav.filter((n) => !n.done).length, fl = nav.filter((n) => n.flag).length;
  modal(`<h2>${finishing ? "Review before you finish" : "All questions"}</h2>
    <p>${un ? `<b class="warn">${un} unanswered</b> · ` : "All answered · "}${fl} flagged</p>
    <div class="navgrid">${nav.map((n, k) => `<button class="ng ${n.done ? "done" : ""} ${n.flag ? "fl" : ""} ${n.ok === true ? "ok" : n.ok === false ? "no" : ""}" data-k="${k}">${k + 1}${n.t === "pbq" ? `<small>${n.lab ? "LAB" : "PBQ"}</small>` : ""}${n.flag ? "🚩" : ""}</button>`).join("")}</div>
    ${finishing && un ? `<p class="muted small"><b>End early</b> scores only what you answered, and leaves the unanswered ones out completely - they don't count against you and don't go to Weak spots.</p>` : ""}
    <div class="row end">${finishing && un ? `<button id="nv-early">End early</button>` : ""}${finishing ? `<button class="primary" id="nv-fin">${S.set.mode === "mock" ? "Submit the exam" : "Finish and see results"}</button>` : ""}<button class="ghost" id="nv-x">Back to the questions</button></div>`, { wide: true });
  $("#nv-x").onclick = closeModal;
  $$(".ng").forEach((b) => b.onclick = () => { closeModal(); goItem(+b.dataset.k); });
  const end = async (early) => {
    closeModal();
    clearInterval(S.timer);
    const r = await ep("set_finish", { early });
    S.set = null; S.item = null; S.q = null;
    showResult(r);
  };
  $("#nv-early")?.addEventListener("click", () => end(true));
  $("#nv-fin")?.addEventListener("click", async () => {
    if (un && !(await confirmBox(`${un} question${un > 1 ? "s are" : " is"} unanswered and will be scored as wrong (they still won't go to Weak spots). Submit anyway?`, "Submit"))) return;
    end(false);
  });
}

// =================================================================== RESULTS
function showResult(r) { S.result = r; S.hub = null; go("result"); }

function drawResult(el) {
  const r = S.result;
  if (!r) { go("history"); return; }
  const h = S.hub;
  el.innerHTML = `<div class="pad result">
    <div class="rhead"><div><h2>${esc(r.title)}</h2><div class="muted">${new Date(r.t * 1000).toLocaleString()} · ${hm(r.secs)}</div></div>
      <div class="rbig ${tone(r.pct)}">${r.pct}%</div>
      ${r.scaled != null ? `<div class="scaled ${r.pass ? "good" : "bad"}"><b>${r.scaled}</b> / 900<span>${r.pass ? "Estimated PASS (750+)" : "Estimated below 750"}</span><i class="small muted">estimate only</i></div>` : ""}</div>
    <div class="label">By domain</div>${Object.entries(r.by_dom).map(([dn, v]) => `<div class="dom"><span>${dn}.0 ${esc(DOM_NAMES[dn])}</span><div class="bar"><div class="${tone(v.pct)}" style="width:${v.pct}%"></div></div><b>${v.pct}%</b></div>`).join("")}
    <div class="label">By objective</div><div class="objgrid">${Object.entries(r.by_obj).map(([o, v]) => `<div class="og t-${tone(v.pct)}"><span class="mono">${o}</span><b>${v.pct}%</b><span class="muted small">${v.got}/${v.of}</span></div>`).join("")}</div>
    ${r.review ? `<div class="label">Questions - click one to review it</div><div class="rlist">${r.review.map((x) => `<button class="ri ${x.skipped ? "" : x.ok ? "ok" : "no"}" data-i="${x.i}"><span>${x.skipped ? "–" : x.ok ? "✔" : "✖"}</span><span class="mono">${x.i + 1}</span>
      <span class="mono small">${x.obj}</span><span class="rq">${esc(x.q)}</span>${x.t === "pbq" ? `<b>${x.pct}%</b>` : ""}${x.flag ? "🚩" : ""}${x.answered ? "" : `<span class="muted small">${x.skipped ? "skipped" : "unanswered"}</span>`}</button>`).join("")}</div>` : ""}
    <div class="row"><button class="primary" id="rs-home">Back to readiness</button></div></div>`;
  $("#rs-home", el).onclick = () => go("home");
  $$(".ri", el).forEach((b) => b.onclick = () => reviewItem(+b.dataset.i));
  void h;
}
const DOM_NAMES = { 1: "Security Operations", 2: "Vulnerability Management", 3: "Incident Response and Management", 4: "Reporting and Communication" };

async function reviewItem(i) {
  const it = await ep("review_item", { i });
  if (it.t === "pbq") {
    loadQ(it.pbq, "review");
    S.ans = it.answers || {}; S.place = it.pbq.draft?.place || {};
    S.review = { result: it.result, secs: 0 };
    go("run");
    return;
  }
  const rv = it.review;
  const chosen = (it.chosen || []).map(Number);
  modal(`<div class="mcq">${`<div class="mq">${esc(it.q)}</div>`}<div class="mopts">${it.opts.map((o, k) => `<div class="mopt ${rv.correct.includes(k) ? "right" : chosen.includes(k) ? "wrong" : ""}"><span class="ml">${"ABCDEFGH"[k]}</span><span>${esc(o)}</span>
    ${rv.correct.includes(k) ? `<span class="ep-tag ok">Correct</span>` : chosen.includes(k) ? `<span class="ep-tag no">Your answer</span>` : ""}</div>`).join("")}</div>
    <div class="mexp ${rv.ok ? "good" : "bad"}"><b>${rv.ok ? "✔ Correct" : chosen.length ? "✖ Incorrect" : "✖ Not answered"}</b><div class="pre">${esc(rv.explain || "")}</div>
    <div class="muted small">${rv.related?.length ? `Related: ${rv.related.map(esc).join(" · ")}<br>` : ""}<span class="mono">${esc(rv.sid)}</span> · objective ${esc(it.obj)}</div></div></div>
    <div class="row end"><button id="rv-x">Close</button></div>`, { wide: true });
  $("#rv-x").onclick = closeModal;
}

async function drawHistory(el) {
  const h = S.hub = await ep("hub");
  el.innerHTML = `<div class="pad"><h2>📈 History</h2>${h.results.length ? `<table class="tbl"><tr><th>Set</th><th>Score</th><th>Est. scaled</th><th>Time</th><th>Date</th></tr>
    ${h.results.map((r) => `<tr><td>${esc(r.title)}</td><td><b class="${tone(r.pct)}">${r.pct}%</b></td><td>${r.scaled ? `<span class="${r.scaled >= 750 ? "good" : "bad"}">${r.scaled}</span>` : "-"}</td>
    <td>${hm(r.secs)}</td><td class="muted small">${new Date(r.t * 1000).toLocaleString()}</td></tr>`).join("")}</table>` : `<p class="muted">Nothing finished yet.</p>`}
    ${S.result ? `<button class="primary" id="hi-last">Review the last result</button>` : ""}</div>`;
  $("#hi-last", el)?.addEventListener("click", () => go("result"));
}

// =================================================================== PBQ LIST (practice)
async function drawList(el) {
  const h = S.hub = await ep("hub");
  const byDom = {};
  h.pbqs.forEach((p) => (byDom[p.obj[0]] = byDom[p.obj[0]] || []).push(p));
  el.innerHTML = `<div class="pad"><h2>🧩 PBQ practice</h2><p class="muted">Each run reshuffles the options and tiles, and some PBQs generate new data every time. Aim for 80%+ on each.</p>
    ${Object.keys(byDom).sort().map((d) => `<div class="label">${d}.0 ${esc(h.domains[d].name)} (${h.domains[d].weight}%)</div>
      <div class="pbq-list">${byDom[d].sort((a, b) => a.obj.localeCompare(b.obj)).map((p) => `<button class="pbq-it" data-id="${p.id}">
        <span class="obj">${p.obj}</span><span class="pt"><b>${p.lab ? `<span class="ep-lab">LAB</span> ` : ""}${esc(p.title)}</b><span class="muted small">${esc(h.objectives[p.obj])} · ~${p.minutes} min</span></span>
        <span class="pbest ${p.best == null ? "" : p.best >= 80 ? "good" : p.best >= 60 ? "warn" : "bad"}">${p.best == null ? "New" : `Best ${p.best}%`}<span class="muted small">${p.attempts ? `${p.attempts} tr${p.attempts > 1 ? "ies" : "y"}` : ""}</span></span></button>`).join("")}</div>`).join("")}</div>`;
  $$(".pbq-it", el).forEach((b) => b.onclick = async () => {
    if (S.q && !S.review && S.ctx === "pbq" && !(await confirmBox(`Abandon "${S.q.title}"?`, "Abandon"))) return;
    try { const v = await ep("pbq_start", { id: b.dataset.id }); loadQ(v.session, "pbq"); go("run"); } catch (e) { toast("Can't start", e.message, "warn"); }
  });
}

function loadQ(q, ctx, setIdx = null) {
  S.q = q; S.review = null; S.pick = null; S.ctx = ctx; S.setIdx = setIdx;
  S.ans = q.draft?.answers || {};
  S.place = q.draft?.place || {};
}

// =================================================================== PBQ RUNNER (practice, inside an exam, and review)
function drawRun(el) {
  const q = S.q;
  if (!q) { go("pbq"); return; }
  const rv = S.review;
  const inSet = S.ctx === "set";
  el.innerHTML = `<div class="run ${inSet ? "inset" : ""}">
    <div class="run-top"><span class="obj">${esc(q.obj)}</span><b>${esc(q.title)}</b><span class="muted small">${esc(q.obj_title || "")}</span><span class="grow"></span>
      ${rv ? `<span class="score ${rv.result.pct >= 80 ? "good" : rv.result.pct >= 60 ? "warn" : "bad"}">You got ${rv.result.score} out of ${rv.result.total} correct (${rv.result.pct}%)${rv.secs ? ` · ${fmt(rv.secs)}` : ""}</span>
        ${inSet ? `<button class="ghost" id="rn-scen">📄 Scenario</button>` : S.ctx === "review" ? `<button class="primary" id="rn-back">Back to results</button>` : `<button class="primary" id="rn-again">Try again</button><button class="ghost" id="rn-list">All PBQs</button>`}`
      : inSet ? `<span class="muted small">Performance-based question · your answers save automatically</span><button class="ghost" id="rn-scen">📄 Scenario</button><button class="ghost" id="rn-reset">Reset</button>${S.set?.instant ? `<button class="primary" id="rn-check">Check answers</button>` : ""}`
      : `<span class="clock" id="rn-clock" title="Suggested time: ${q.minutes} min"></span><button class="ghost" id="rn-scen">📄 Scenario</button>
        <button class="ghost" id="rn-reset">Reset</button><button class="primary" id="rn-submit">Submit</button><button class="ghost" id="rn-leave">Leave</button>`}</div>
    <div class="instr"><b>Instructions:</b> ${esc(q.instructions)}</div>
    ${q.lab ? `<div class="run-body lab"><div class="labpane" id="labpane"></div><div class="secs"><div class="scen"><b>Scenario</b><p>${esc(q.scenario)}</p></div>
      ${q.sections.map(secHtml).join("")}</div></div></div>` : `<div class="run-body ${q.exhibits.length ? "" : "noex"}">
      ${q.exhibits.length ? `<div class="exhibits"><div class="scen"><b>Scenario</b><p>${esc(q.scenario)}</p></div>${q.exhibits.map(exHtml).join("")}</div>` : ""}
      <div class="secs">${q.exhibits.length ? "" : `<div class="scen"><b>Scenario</b><p>${esc(q.scenario)}</p></div>`}
        ${q.sections.map(secHtml).join("")}
        ${q.tiles.length && !rv ? `<div class="tray" id="rn-tray"><div class="label">Tiles - drag onto a target, or click a tile then click a target</div><div class="tiles">${trayHtml()}</div></div>` : ""}
      </div></div></div>`}`;
  wireRun(el);
  if (q.lab) {
    const sec = q.sections.find((x) => x.kind === "lab");
    S.ans._lab = S.ans._lab || {};
    mountLab($("#labpane", el), sec, { state: S.ans._lab, readOnly: !!rv, save: () => { if (!S.review) syncAns(); },
      record: (rec, value) => {
        if (S.review) return;
        sectionFields(sec).filter((f) => f.auto && f.rec === rec).forEach((f) => { S.ans[f.id] = value; const i = $(`input[data-f="${f.id}"]`, el); if (i) i.value = value; });
        syncAns();
      } });
  }
  if (!rv && !inSet) {
    const start = Date.now() - (q.elapsed || 0) * 1000;
    const tick = () => { const c = $("#rn-clock"); if (c) { const s = Math.round((Date.now() - start) / 1000); c.textContent = `⏱ ${fmt(s)} / ~${q.minutes}:00`; c.classList.toggle("warn", s > q.minutes * 60); } };
    tick();
    clearInterval(S.timer);
    S.timer = setInterval(tick, 1000);
  }
}

function exHtml(e) {
  if (e.kind === "code") return `<div class="ex"><div class="ext">${esc(e.title)}</div><pre>${esc(e.text)}</pre></div>`;
  if (e.kind === "table") return `<div class="ex"><div class="ext">${esc(e.title)}</div><div class="extw"><table class="xt"><tr>${e.cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr>
    ${e.rows.map((r) => `<tr>${r.map((c) => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</table></div></div>`;
  return `<div class="ex"><div class="ext">${esc(e.title)}</div><p>${esc(e.text)}</p></div>`;
}

function secHtml(s) {
  const head = s.title ? `<div class="sec-t">${esc(s.title)}</div>` : "";
  if (s.kind === "fields") return `<div class="sec">${head}${s.rows.map((r) => `<div class="frow ${r.field.t}"><div class="fl">${esc(r.label)}</div><div class="fc">${fieldHtml(r.field)}</div></div>`).join("")}</div>`;
  if (s.kind === "lab") return `<div class="sec">${head.replace(esc(s.title), "Tasks and questions")}${s.tasks.map((r) => `<div class="frow ${r.field.t}${r.field.auto ? " auto" : ""}"><div class="fl">${esc(r.label)}</div><div class="fc">${fieldHtml(r.field)}</div></div>`).join("")}</div>`;
  if (s.kind === "cards") return `<div class="sec">${head}<div class="cards">${s.items.map((i) => `<div class="pcard"><div>${esc(i.text)}</div>${fieldHtml(i.field)}</div>`).join("")}</div></div>`;
  if (s.kind === "flow") return `<div class="sec">${head}<div class="flow">${s.stages.map((st, i) => `${i ? `<div class="arrow">➜</div>` : ""}<div class="stage"><b>${esc(st.label)}</b>
    ${st.sub ? `<span class="muted small">${esc(st.sub)}</span>` : ""}${st.fields.map(fieldHtml).join("")}</div>`).join("")}</div></div>`;
  return `<div class="sec">${head}<table class="gt"><tr>${s.cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr>${s.rows.map((r) => `<tr>${r.map((c) =>
    `<td>${typeof c === "string" ? `<span class="cell-t">${esc(c)}</span>` : fieldHtml(c)}</td>`).join("")}</tr>`).join("")}</table></div>`;
}

function mark(fid) {
  const r = S.review?.result.fields[fid];
  if (!r) return "";
  return `<span class="mk ${r.ok ? "ok" : "no"}">${r.ok ? "✔" : "✖"}</span>`;
}

function why(fid, extra = "") {
  const r = S.review?.result.fields[fid];
  if (!r) return "";
  const parts = [];
  if (!r.ok && r.answer !== undefined && !Array.isArray(r.answer)) parts.push(`<b>Correct:</b> <span class="mono">${esc(r.answer)}</span>`);
  if (!r.ok && Array.isArray(r.answer)) parts.push(`<b>Belongs here:</b> ${r.answer.map(esc).join(" · ")}`);
  if (extra) parts.push(extra);
  if (r.why) parts.push(esc(r.why));
  return parts.length ? `<div class="why">${parts.join("<br>")}</div>` : "";
}

function fieldHtml(f) {
  const rv = !!S.review;
  const dis = rv ? "disabled" : "";
  const v = S.ans[f.id];
  if (f.t === "select") return `<div class="fw">${mark(f.id)}<select data-f="${f.id}" ${dis}><option value="">- select -</option>${f.options.map((o) => `<option ${v === o ? "selected" : ""}>${esc(o)}</option>`).join("")}</select></div>${why(f.id)}`;
  if (f.t === "text" && f.auto) return `<div class="fw">${mark(f.id)}<input data-f="${f.id}" class="mono auto" readonly tabindex="-1" placeholder="(not recorded yet)" value="${esc(v || "")}"></div>
    ${rv ? "" : `<div class="muted small">🔒 ${esc(f.hint || "Filled in by the lab.")}</div>`}${why(f.id)}`;
  if (f.t === "text") return `<div class="fw">${mark(f.id)}<input data-f="${f.id}" class="${f.mono ? "mono" : ""}" placeholder="${esc(f.placeholder || "type here")}" value="${esc(v || "")}" ${dis} autocomplete="off" spellcheck="false"></div>${why(f.id)}`;
  if (f.t === "check") {
    const r = S.review?.result.fields[f.id];
    const chosen = new Set((v || []).map(Number));
    return `<div class="checks">${f.boxes.map((b, i) => `<label class="ck ${r ? (r.boxes[i] ? "ok" : "no") : ""}">${r ? `<span class="mk ${r.boxes[i] ? "ok" : "no"}">${r.boxes[i] ? "✔" : "✖"}</span>` : ""}
      <input type="checkbox" data-f="${f.id}" data-i="${i}" ${chosen.has(i) ? "checked" : ""} ${dis}><span>${esc(b)}${r && !r.boxes[i] ? ` <i class="small">(should be ${r.truth[i] ? "checked" : "unchecked"})</i>` : ""}</span></label>`).join("")}</div>${why(f.id)}`;
  }
  if (f.t === "slot") {
    const ti = S.place[f.id];
    const t = ti != null ? S.q.tiles[ti] : (rv && v ? v : null);
    return `<div class="fw">${mark(f.id)}<div class="slot ${t ? "full" : ""}" data-slot="${f.id}">${t ? `<span class="tile placed" data-ti="${ti ?? ""}" ${rv ? "" : 'draggable="true"'}>${esc(t)}</span>` : `<span class="muted small">drop here</span>`}</div></div>${why(f.id)}`;
  }
  const arr = S.place[f.id] || [];
  const shown = arr.length ? arr.map((ti) => S.q.tiles[ti]) : (rv && Array.isArray(v) ? v : []);
  return `<div class="fw">${mark(f.id)}<div class="slot bucket ${shown.length >= f.size ? "full" : ""}" data-slot="${f.id}" data-size="${f.size}">
    ${shown.map((t, k) => `<span class="tile placed" data-ti="${arr[k] ?? ""}" ${rv ? "" : 'draggable="true"'}>${esc(t)}</span>`).join("")}
    ${shown.length < f.size ? `<span class="muted small">drop ${f.size - shown.length}${shown.length ? " more" : ""} here</span>` : ""}</div></div>${why(f.id, S.review ? `${S.review.result.fields[f.id].got}/${S.review.result.fields[f.id].of} right` : "")}`;
}

function usedTiles() {
  const u = new Set();
  Object.values(S.place).forEach((v) => (Array.isArray(v) ? v : [v]).forEach((x) => x != null && u.add(+x)));
  return u;
}

function trayHtml() {
  const used = usedTiles();
  return S.q.tiles.map((t, i) => used.has(i) ? "" : `<span class="tile ${S.pick === i ? "picked" : ""}" draggable="true" data-ti="${i}">${esc(t)}</span>`).join("") || `<span class="muted small">All tiles placed.</span>`;
}

function sectionFields(s) {
  if (s.kind === "fields") return s.rows.map((r) => r.field);
  if (s.kind === "cards") return s.items.map((i) => i.field);
  if (s.kind === "lab") return s.tasks.map((t) => t.field);
  if (s.kind === "flow") return s.stages.flatMap((st) => st.fields);
  return s.rows.flatMap((r) => r.filter((c) => typeof c !== "string"));
}

function syncAns(now = false) {
  S.q.sections.forEach((s) => sectionFields(s).forEach((f) => {
    if (f.t === "slot") S.ans[f.id] = S.place[f.id] != null ? S.q.tiles[S.place[f.id]] : null;
    if (f.t === "bucket") S.ans[f.id] = (S.place[f.id] || []).map((i) => S.q.tiles[i]);
  }));
  if (S.ctx === "set" && S.set) {
    const done = Object.values(S.ans).some((v) => v != null && v !== "" && !(Array.isArray(v) && !v.length));
    S.set.nav[S.set.cur].done = done;
    $$(".ep-dot")[S.set.cur]?.classList.toggle("done", done);
  }
  clearTimeout(S.saveT);
  if (!now) S.saveT = setTimeout(flushDraft, 1000);
}

function flushDraft() {
  if (!S.q || S.review) return;
  if (S.ctx === "pbq") ep("pbq_draft", { answers: { answers: S.ans, place: S.place } }).catch(() => {});
  else if (S.ctx === "set" && S.set) ep("set_answer", { i: S.setIdx, value: { answers: S.ans, place: S.place } }).catch(() => {});
}

function fieldById(fid) {
  for (const s of S.q.sections) { const f = sectionFields(s).find((x) => x.id === fid); if (f) return f; }
  return null;
}

function unplace(ti) {
  for (const [k, v] of Object.entries(S.place)) {
    if (Array.isArray(v)) S.place[k] = v.filter((x) => +x !== +ti);
    else if (+v === +ti) delete S.place[k];
  }
}

function placeTile(ti, fid) {
  const f = fieldById(fid);
  if (!f) return;
  unplace(ti);
  if (f.t === "slot") S.place[fid] = ti;
  else {
    const arr = S.place[fid] || [];
    if (arr.length >= f.size) { toast("Full", "That target already has all its tiles - drag one out first.", "warn"); return; }
    S.place[fid] = [...arr, ti];
  }
  S.pick = null;
  syncAns();
  redrawKeepScroll();
}

function runHost() { return S.ctx === "set" ? $("#x-body") : $("#ep-page", S.root); }

function redrawKeepScroll() {
  const sc = $(".secs"), ex = $(".exhibits");
  const a = sc?.scrollTop, b = ex?.scrollTop;
  drawRun(runHost());
  if ($(".secs")) $(".secs").scrollTop = a;
  if ($(".exhibits")) $(".exhibits").scrollTop = b;
}

function wireRun(el) {
  const rv = !!S.review;
  $("#rn-again", el)?.addEventListener("click", async () => { const v = await ep("pbq_start", { id: S.q.id }); loadQ(v.session, "pbq"); drawRun(runHost()); drawCtx(); });
  $("#rn-list", el)?.addEventListener("click", () => { S.q = null; S.review = null; go("pbq"); });
  $("#rn-back", el)?.addEventListener("click", () => { S.q = null; S.review = null; go("result"); });
  $("#rn-scen", el)?.addEventListener("click", () => { modal(`<h2>Scenario</h2><p>${esc(S.q.scenario)}</p><div class="row end"><button id="sc-x">Close</button></div>`); $("#sc-x").onclick = closeModal; });
  $("#rn-check", el)?.addEventListener("click", async () => {
    if (!(await confirmBox("Check this PBQ now? Your answers lock in once checked.", "Check"))) return;
    syncAns(true);
    await ep("set_answer", { i: S.setIdx, value: { answers: S.ans, place: S.place } });
    const r = await ep("set_check", { i: S.setIdx });
    S.review = { result: r.pbq_review, secs: 0, inSet: true };
    S.set.nav[S.setIdx].ok = r.pbq_review.pct >= 80;
    redrawKeepScroll();
  });
  $("#rn-reset", el)?.addEventListener("click", async () => { if (!(await confirmBox("Clear all your answers on this PBQ?", "Reset"))) return; S.ans = {}; S.place = {}; S.pick = null; syncAns(); redrawKeepScroll(); });
  $("#rn-leave", el)?.addEventListener("click", async () => { if (!(await confirmBox("Leave this PBQ? Your answers are discarded.", "Leave"))) return; await ep("pbq_leave"); S.q = null; go("pbq"); });
  $("#rn-submit", el)?.addEventListener("click", submitPbq);
  if (rv) return;
  $$("select[data-f]", el).forEach((s) => s.onchange = () => { S.ans[s.dataset.f] = s.value || null; syncAns(); });
  $$("input[data-f]:not([type=checkbox])", el).forEach((i) => i.oninput = () => { S.ans[i.dataset.f] = i.value; syncAns(); });
  $$("input[type=checkbox][data-f]", el).forEach((c) => c.onchange = () => {
    const f = c.dataset.f;
    const set = new Set((S.ans[f] || []).map(Number));
    if (c.checked) set.add(+c.dataset.i); else set.delete(+c.dataset.i);
    S.ans[f] = [...set].sort();
    syncAns();
  });
  $$(".tile", el).forEach((t) => {
    t.addEventListener("dragstart", (e) => { e.dataTransfer.setData("text/plain", t.dataset.ti); e.dataTransfer.effectAllowed = "move"; t.classList.add("dragging"); });
    t.addEventListener("dragend", () => t.classList.remove("dragging"));
    t.addEventListener("click", (e) => {
      e.stopPropagation();
      const ti = +t.dataset.ti;
      if (t.classList.contains("placed")) { unplace(ti); syncAns(); redrawKeepScroll(); return; }
      S.pick = S.pick === ti ? null : ti;
      $$(".tray .tile", el).forEach((x) => x.classList.toggle("picked", +x.dataset.ti === S.pick));
      $$(".slot", el).forEach((x) => x.classList.toggle("ready", S.pick != null));
    });
  });
  $$(".slot", el).forEach((s) => {
    s.addEventListener("dragover", (e) => { e.preventDefault(); s.classList.add("over"); });
    s.addEventListener("dragleave", () => s.classList.remove("over"));
    s.addEventListener("drop", (e) => { e.preventDefault(); s.classList.remove("over"); const ti = e.dataTransfer.getData("text/plain"); if (ti !== "") placeTile(+ti, s.dataset.slot); });
    s.addEventListener("click", () => { if (S.pick != null) placeTile(S.pick, s.dataset.slot); });
  });
  const tray = $("#rn-tray", el);
  if (tray) {
    tray.addEventListener("dragover", (e) => e.preventDefault());
    tray.addEventListener("drop", (e) => { e.preventDefault(); const ti = e.dataTransfer.getData("text/plain"); if (ti !== "") { unplace(+ti); syncAns(); redrawKeepScroll(); } });
  }
}

function countBlank() {
  let n = 0;
  S.q.sections.forEach((s) => sectionFields(s).forEach((f) => {
    const v = S.ans[f.id];
    if (f.t === "check") return;
    if (f.t === "bucket") { if (!v || v.length < f.size) n++; return; }
    if (v == null || v === "") n++;
  }));
  return n;
}

async function submitPbq() {
  syncAns(true);
  const blank = countBlank();
  if (blank && !(await confirmBox(`${blank} answer${blank > 1 ? "s are" : " is"} still empty. Submit anyway?`, "Submit"))) return;
  clearInterval(S.timer);
  try {
    const r = await ep("pbq_submit", { answers: S.ans });
    S.review = r;
    redrawKeepScroll();
    drawCtx();
    $(".secs")?.scrollTo({ top: 0 });
  } catch (e) { toast("Couldn't submit", e.message, "bad"); }
}
