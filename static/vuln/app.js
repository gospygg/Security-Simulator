// Vuln Management mode - frame, navigation, home hub, drawer (tasks / mentor / notes). Owns nothing outside #root.
import { $, $$, esc, toast, modal, closeModal, confirmBox, mentorPanel, notesPanel, missionBack, doneMission } from "/static/core.js";
import { toolStrip } from "/static/tools.js";
import { S, vm, refreshSession, stars, mmss } from "./ctx.js";
import * as tasks from "./tasks.js";
import * as P from "./program.js";
import * as lrn from "./learn.js";

const NAV = [
  ["", [["home", "🏠", "VM Home"], ["tasks", "📋", "Tasks"]]],
  ["Program", [["assets", "🗺️", "Assets"], ["scanner", "🔎", "Scanner"], ["findings", "🧾", "Findings"], ["remediation", "🛠️", "Remediation"], ["intel", "📰", "Intel"], ["reports", "📊", "Reports"]]],
  ["Learn", [["library", "📚", "Library"], ["guides", "🧭", "Mission guides"], ["vulndb", "📖", "Vuln reference"], ["drills", "🏋️", "Drills & CVSS calculator"]]],
];
const PAGES = { home: drawHome, tasks: tasks.page, assets: P.assets, scanner: P.scanner, findings: P.findings, remediation: P.remediation, intel: P.intel, reports: P.reports,
  library: lrn.library, guides: lrn.guides, vulndb: lrn.vulndb, drills: lrn.drills };
const NEEDS = new Set(["tasks", "assets", "scanner", "findings", "remediation", "intel", "reports"]);
let tickTimer = null, clockTimer = null, mentor = null;

export async function mount(root) {
  if (!document.getElementById("css-vuln")) {
    const l = document.createElement("link");
    l.id = "css-vuln"; l.rel = "stylesheet"; l.href = "/static/vuln/vuln.css";
    document.head.appendChild(l);
    await new Promise((r) => { l.onload = r; l.onerror = r; });
  }
  S.root = root;
  S.go = go;
  root.innerHTML = `<div class="vm ${S.drawerOpen ? "" : "no-drawer"}">
    <aside class="vm-nav"><div class="vm-brand">🩹 <b>Vuln Management</b><span>Tidemark Logistics</span></div>${NAV.map(([sec, items]) => `${sec ? `<div class="nav-sec">${sec}</div>` : ""}${items.map(([id, ic, label]) =>
      `<button class="nav-it" data-p="${id}"><span class="ni">${ic}</span><span>${label}</span><span class="nb" id="nb-${id}"></span></button>`).join("")}`).join("")}
      <div class="nav-foot small muted">Maintenance window:<br><b>Saturday 02:00-06:00</b><br>P1 = 48 h · P2 = 14 d · P3 = 30 d · P4 = 90 d</div></aside>
    <section class="vm-main"><div class="vm-ctx" id="vm-ctx"></div><div class="vm-page" id="vm-page"></div></section>
    <aside class="vm-drawer" id="vm-drawer"></aside></div>`;
  $$(".nav-it", root).forEach((b) => b.onclick = () => go(b.dataset.p));
  await refreshSession();
  drawDrawer();
  drawCtx();
  go(S.sess?.session ? (S.page === "home" ? "tasks" : S.page) : (NEEDS.has(S.page) ? "home" : S.page), S.arg);
  tickTimer = setInterval(tick, 3000);
  clockTimer = setInterval(clock, 1000);
}

export function unmount() {
  clearInterval(tickTimer);
  clearInterval(clockTimer);
  document.getElementById("css-vuln")?.remove();
  S.root = null;
}

export async function go(page, arg = null) {
  if (!PAGES[page]) page = "home";
  if (NEEDS.has(page) && !S.sess?.session) { toast("Nothing running", "Start a mission, Free Roam, a Patch Sprint or the sandbox first.", "warn"); page = "home"; }
  S.page = page;
  S.arg = arg;
  document.body.dataset.help = "vuln-" + page;        // ❓ Help opens this page's manual chapter
  $$(".vm-nav .nav-it", S.root).forEach((b) => b.classList.toggle("on", b.dataset.p === page));
  const el = $("#vm-page", S.root);
  el.scrollTop = 0;
  el.innerHTML = `<div class="loading">Loading…</div>`;
  try { await PAGES[page](el, arg); }
  catch (e) { console.error(e); el.innerHTML = `<div class="pad"><h2>Something went wrong</h2><p class="bad">${esc(e.message)}</p></div>`; }
  const VMP = new Set(["assets", "findings", "remediation", "intel", "reports"]);
  toolStrip(el, VMP.has(page) ? "vmplatform" : page === "scanner" ? "nessus" : null, VMP.has(page) ? page : null);
  const LEARN_PAGES = new Set(["library", "guides", "vulndb", "drills"]);
  if (!LEARN_PAGES.has(page) && page !== "home") S.lastWork = page;
  const _s = S.sess?.session;
  missionBack(el, _s && LEARN_PAGES.has(page) ? (_s.kind === "story" ? "Back to the mission" : "Back to work") : null, () => go(S.lastWork || "tasks"));
}

export function drawCtx() {
  const box = $("#vm-ctx", S.root);
  if (!box) return;
  const s = S.sess?.session;
  const kind = { story: "STORY", free: "FREE ROAM", challenge: "SPRINT", practice: "SANDBOX" };
  const done = s?.kind === "story" && S.sess.mission?.complete;
  const jobs = S.sess?.jobs || [];
  box.innerHTML = `${s ? `<span class="ctx-kind k-${s.kind}">${kind[s.kind]}</span><b class="ctx-title">${esc(s.title)}</b>
      ${s.kind === "challenge" ? `<span class="ctx-clock" id="ctx-clock"></span>` : ""}
      ${s.kind === "free" && S.sess.free ? `<span class="muted small">Level ${S.sess.free.rating} · ${esc(S.sess.free.level)} · streak ${S.sess.free.streak}</span>` : ""}
      ${jobs.length ? `<span class="muted small">${jobs.filter((j) => j.done).length}/${jobs.length} tasks</span>` : ""}`
    : `<span class="muted">Nothing running - pick something on VM Home. Learn works any time.</span>`}
    <span class="grow"></span>
    ${done ? `<button class="primary mini" id="ctx-finish">✅ Finish mission</button>` : ""}
    ${[["tasks", "📋 Tasks"], ["mentor", "🧑‍🏫 Mentor"], ["notes", "🗒️ Notes"]].map(([k, l]) => `<button class="mini ghost ${S.drawerOpen && S.drawer === k ? "on" : ""}" data-d="${k}">${l}</button>`).join("")}
    ${s ? `<button class="mini danger ghost" id="ctx-leave">${s.kind === "challenge" ? "End sprint" : "Leave"}</button>` : ""}`;
  $$("[data-d]", box).forEach((b) => b.onclick = () => toggleDrawer(b.dataset.d));
  $("#ctx-leave", box)?.addEventListener("click", leave);
  $("#ctx-finish", box)?.addEventListener("click", finishMission);
  const nb = $("#nb-tasks", S.root);
  if (nb) nb.textContent = jobs.length ? `${jobs.filter((j) => !j.done).length || "✓"}` : "";
  clock();
}

async function leave() {
  const s = S.sess?.session;
  const msg = s.kind === "story" ? "Leave this mission? Progress inside it is lost (you can restart it)." : s.kind === "challenge" ? "End the sprint now and get graded?"
    : s.kind === "free" ? "End Free Roam? Your level and stats are kept." : "Close the sandbox?";
  if (!(await confirmBox(msg, s.kind === "challenge" ? "End sprint" : "Leave"))) return;
  const r = await vm("leave");
  await sessionChanged();
  if (r.result) sprintResult(r.result);
  go("home");
}

export async function sessionChanged() {
  await refreshSession();
  drawCtx();
  if (S.drawerOpen) drawDrawer();
}

async function tick() {
  try {
    const r = await vm("tick");
    if (r.remaining != null) S.clockEnd = Date.now() + r.remaining * 1000;
    if (r.completed?.length) {
      for (const c of r.completed) toast("Task complete ✅", c, "good");
      await sessionChanged();
    }
    if (r.challenge_over) { await sessionChanged(); sprintResult(r.challenge_over); go("home"); }
  } catch (e) { /* ignore */ }
}

export function completed(list) {
  if (list?.length) { for (const c of list) toast("Task complete ✅", c, "good"); sessionChanged(); }
}

function clock() {
  const s = S.sess?.session;
  const c = S.root && $("#ctx-clock", S.root);
  if (!s || s.kind !== "challenge" || !c) return;
  if (!S.clockEnd && S.sess.challenge) S.clockEnd = Date.now() + S.sess.challenge.remaining * 1000;
  const left = Math.max(0, Math.round((S.clockEnd - Date.now()) / 1000));
  c.textContent = `⏱ ${mmss(left)} left`;
  c.classList.toggle("bad", left < 120);
}

export function toggleDrawer(tab) {
  if (S.drawerOpen && S.drawer === tab) S.drawerOpen = false;
  else { S.drawerOpen = true; S.drawer = tab; }
  localStorage.setItem("vm.drawer", S.drawer);
  localStorage.setItem("vm.drawerOpen", S.drawerOpen ? "1" : "0");
  S.root.querySelector(".vm").classList.toggle("no-drawer", !S.drawerOpen);
  drawDrawer();
  drawCtx();
}

export function drawDrawer() {
  const box = $("#vm-drawer", S.root);
  if (!box) return;
  box.innerHTML = `<div class="dr-tabs">${[["tasks", "📋 Tasks"], ["mentor", "🧑‍🏫 Mentor"], ["notes", "🗒️ Notes"]].map(([k, l]) => `<button class="${k === S.drawer ? "on" : ""}" data-t="${k}">${l}</button>`).join("")}
    <button class="dr-x" title="Hide panel">✕</button></div><div class="dr-body" id="dr-body"></div>`;
  $$("[data-t]", box).forEach((b) => b.onclick = () => { S.drawer = b.dataset.t; localStorage.setItem("vm.drawer", S.drawer); drawDrawer(); drawCtx(); });
  $(".dr-x", box).onclick = () => toggleDrawer(S.drawer);
  const body = $("#dr-body", box);
  if (S.drawer === "notes") {
    const s = S.sess?.session;
    notesPanel(body, "vuln", { key: s ? (s.kind === "story" ? "mission-" + s.ref : s.kind) : "general" });
  } else if (S.drawer === "mentor") {
    mentor = mentorPanel(body, "vuln", () => ({ screen: S.page, finding: S.finding ? JSON.stringify(S.finding).slice(0, 3000) : "", selection: String(getSelection() || "") }),
      { name: "Rafael (VM Lead)", greeting: "Hi, I'm Rafael. Ask me about any finding, score, scan result or remediation choice - I'll explain the why and point you to the next step.",
        quick: ["What should I do next?", "Explain this finding", "What priority should this be?", "Is this a false positive?"] });
  } else {
    tasks.drawerList(body);
  }
}

export function mentorAsk(q) {
  if (!S.drawerOpen || S.drawer !== "mentor") toggleDrawer("mentor");
  setTimeout(() => mentor?.ask(q), 350);
}

async function drawHome(el) {
  const h = await vm("hub");
  const s = h.session;
  const nextLim = h.rank.next;
  el.innerHTML = `<div class="pad vm-home">
    <div class="vh-head"><div><h1>🩹 Vulnerability Management</h1><div class="muted">Tidemark Logistics - freight and port logistics. Inventory, scan, validate, prioritize by risk, fix (or mitigate and document), verify, report.</div></div>
      <div class="vh-rank"><b>${esc(h.rank.name)}</b><div class="muted">${h.xp} XP${nextLim ? ` · next rank at ${nextLim}` : ""}</div>
        <span class="bar"><i style="width:${nextLim ? Math.min(100, Math.round(100 * h.xp / nextLim)) : 100}%"></i></span></div></div>
    ${s ? `<div class="vh-resume"><span>▶ In progress: <b>${esc(s.title)}</b></span><button class="primary" id="vh-resume">Continue</button></div>` : ""}
    <div class="vh-grid">
      <div class="vh-card story"><h2>📖 Story</h2><p class="muted">Build Tidemark's VM program from an inventory that lies to an audit-ready, risk-based program. Nine chapters, no timers, hints on every task.</p>
        <div class="chapters">${h.chapters.map((c) => `<details class="chap" ${c.missions.some((m) => m.status === "open") ? "open" : ""}>
          <summary><b>Chapter ${c.n}: ${esc(c.title)}</b> <span class="muted">${c.missions.filter((m) => m.status === "done").length}/${c.missions.length}</span>${c.complete ? " ✅" : ""}</summary>
          <div class="muted small cblurb">${esc(c.blurb)}</div>
          <div class="missions">${c.missions.map((m) => `<button class="mis ${m.status}" data-mid="${m.id}" ${m.status === "locked" ? "disabled" : ""}>
            <span class="mid">${m.id}</span><span class="mt">${esc(m.title)}</span><span class="ms">${m.status === "done" ? stars(m.stars) : m.status === "open" ? "▶ Start" : "🔒"}</span></button>`).join("")}</div></details>`).join("")}</div></div>
      <div class="vh-side">
        <div class="vh-card free"><h2>🌐 Free Roam</h2><p class="muted">Endless tasks: fix and verify, triage, validate, find affected assets, exceptions, CVSS. Adapts to your level. No timers.</p>
          <div class="kpis small"><div class="kpi"><b>${h.free.rating}</b><span>Level · ${esc(h.free.level)}</span></div><div class="kpi"><b>${h.free.solved}</b><span>Solved</span></div>
            <div class="kpi"><b>${h.free.best_streak}</b><span>Best streak</span></div></div>
          <button class="primary" id="vh-free">${s?.kind === "free" ? "Continue" : "Start Free Roam"}</button></div>
        <div class="vh-card chal"><h2>⏱ Patch sprints</h2><p class="muted">The only timed mode, no hints. Burn down this week's riskiest findings - verified, with the right change types, no outages. B or better unlocks the next.</p>
          <div class="tiers">${h.challenge.tiers.map((t) => {
            const best = h.challenge.best[String(t.n)], locked = t.n > h.challenge.unlocked;
            return `<button class="tier ${locked ? "locked" : ""}" data-tier="${t.n}" ${locked ? "disabled" : ""} title="${t.minutes} min · ${t.findings} findings">
              <b>${t.n}</b><span>${esc(t.name)}</span><i>${locked ? "🔒" : best ? best.grade + " · " + best.score : "-"}</i></button>`;
          }).join("")}</div></div>
        <div class="vh-card sand"><h2>🧰 Practice sandbox</h2><p class="muted">The whole network with a random set of problems (and a shadow-IT box). Every tool, nothing graded.</p>
          <button id="vh-sand">${s?.kind === "practice" ? "Continue" : "Open the sandbox"}</button></div>
        <div class="vh-card lrn"><h2>🎓 Learn</h2><p class="muted">The VM lifecycle, scan types, CVSS, KEV/EPSS, prioritization, remediation, exceptions, OT, reporting - plus a CVSS calculator.</p>
          <div class="row wrap"><button id="vh-lib">Library</button><button id="vh-drills">Drills & calculator</button><button id="vh-ref">Vuln reference</button></div></div>
      </div></div></div>`;
  $("#vh-resume", el)?.addEventListener("click", () => go("tasks"));
  $$(".mis", el).forEach((b) => b.onclick = () => b.classList.contains("done") ? doneMission("vuln", b.dataset.mid, b.querySelector("b, .mt, .t")?.textContent || b.textContent.trim().split("\n")[0], () => startMission(b.dataset.mid)) : startMission(b.dataset.mid));
  const switchTo = async (msg) => !s || await confirmBox(`Leave "${s.title}" ${msg}?`, "Yes");
  $("#vh-free", el).onclick = async () => {
    if (s?.kind === "free") return go("tasks");
    if (!(await switchTo("and start Free Roam"))) return;
    await vm("free_start");
    await sessionChanged();
    go("tasks");
  };
  $$(".tier", el).forEach((b) => b.onclick = async () => {
    const t = h.challenge.tiers[b.dataset.tier - 1];
    if (!(await switchTo("and start a sprint"))) return;
    if (!(await confirmBox(`${t.name}: ${t.findings} new findings, ${t.minutes} minutes. Verify fixes worth 70% of the risk, highest first, no outages, right change types. No hints. Ready?`, "Go!"))) return;
    await vm("challenge_start", { tier: t.n });
    S.clockEnd = null;
    await sessionChanged();
    go("tasks");
  });
  $("#vh-sand", el).onclick = async () => {
    if (s?.kind === "practice") return go("scanner");
    if (!(await switchTo("and open the sandbox"))) return;
    await vm("practice_start");
    await sessionChanged();
    go("scanner");
  };
  $("#vh-lib", el).onclick = () => go("library");
  $("#vh-drills", el).onclick = () => go("drills");
  $("#vh-ref", el).onclick = () => go("vulndb");
}

export async function startMission(mid) {
  const s = S.sess?.session;
  if (s && !(await confirmBox(`Leave "${s.title}" and start mission ${mid}?`, "Start"))) return;
  const r = await vm("story_start", { id: mid });
  await sessionChanged();
  const m = r.mission;
  const b = modal(`<div class="brief"><div class="muted">Chapter ${m.chapter} · Mission ${m.id}</div><h2>${esc(m.title)}</h2>
    <div class="brief-from">💬 ${esc(m.who)}</div><p>${esc(m.brief)}</p>
    <div class="label">Objectives</div><ol>${r.jobs.map((j) => `<li>${esc(j.title)}</li>`).join("")}</ol>
    ${m.learn.length ? `<div class="muted small">Read first (Learn ▸ Library): ${m.learn.map((l) => esc(l.title)).join(", ")}</div>` : ""}
    <div class="row end"><button class="primary" id="br-go">Start</button></div></div>`);
  $("#br-go", b).onclick = () => {
    closeModal();
    if (!S.drawerOpen || S.drawer !== "tasks") toggleDrawer("tasks");
    go("tasks");
  };
}

export async function finishMission() {
  const r = await vm("story_finish");
  await sessionChanged();
  const b = modal(`<div class="brief result"><div class="muted">Mission complete</div><h2>${esc(r.title)}</h2>
    <div class="big-stars">${stars(r.stars)}</div><div class="kpis"><div class="kpi"><b>${r.score}</b><span>Score</span></div><div class="kpi"><b>+${r.xp}</b><span>XP</span></div></div>
    <div class="brief-from">💬 ${esc(r.who)}</div><p>${esc(r.debrief)}</p>${r.chapter_done ? `<div class="good-note">🏁 Chapter complete!</div>` : ""}
    <div class="row end"><button class="ghost" id="rs-home">Home</button>${r.next ? `<button class="primary" id="rs-next">Next mission ${esc(r.next)} ▶</button>` : ""}</div></div>`);
  $("#rs-home", b).onclick = () => { closeModal(); go("home"); };
  $("#rs-next", b)?.addEventListener("click", () => { closeModal(); startMission(r.next); });
}

export function sprintResult(r) {
  const b = modal(`<div class="brief result"><div class="muted">Patch sprint - ${esc(r.tier_name)}</div><h2>Grade ${esc(r.grade)} · ${r.score}/100</h2>
    <div class="kpis"><div class="kpi"><b>${r.points}/${r.target}</b><span>Risk points verified / target</span></div><div class="kpi"><b>${r.flags.length}</b><span>Policy flags</span></div><div class="kpi"><b>+${r.xp}</b><span>XP</span></div></div>
    <table class="tbl"><tr><th>Asset</th><th>Finding</th><th>Priority</th><th>Points</th><th>Verified</th></tr>${r.rows.map((x) => `<tr><td>${esc(x.asset)}</td><td>${esc(x.title)}</td><td>P${x.priority}</td><td>${x.points}</td><td>${x.verified ? "✅" : "❌"}</td></tr>`).join("")}</table>
    ${r.flags.length ? `<div class="label">Policy flags (-10 each)</div><ul>${r.flags.map((f) => `<li>${esc(f)}</li>`).join("")}</ul>` : ""}
    <p class="muted small">${r.unlocked > r.tier ? "Next sprint unlocked!" : "B or better unlocks the next sprint."}</p><div class="row end"><button class="primary" id="sr-ok">OK</button></div></div>`, { wide: true });
  $("#sr-ok", b).onclick = closeModal;
}
