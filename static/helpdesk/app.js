// Help Desk mode - frame, navigation, home hub, drawer (mission / mentor / notes / KB). Owns nothing outside #root.
import { $, $$, esc, md, toast, modal, closeModal, confirmBox, mentorPanel, notesPanel, missionBack, doneMission } from "/static/core.js";
import { toolStrip } from "/static/tools.js";
import { S, hd, refreshSession, stars, mmss, nav } from "./ctx.js";
import * as tickets from "./tickets.js";
import * as dir from "./directory.js";
import * as remote from "./remote.js";
import * as adm from "./admin.js";
import * as lrn from "./learn.js";

const NAV = [
  ["", [["home", "🏠", "Help Desk Home"], ["tickets", "🎫", "Tickets"]]],
  ["Tools", [["directory", "👥", "Directory (AD)"], ["m365", "☁️", "Microsoft 365"], ["remote", "🖥️", "Remote Support"], ["admin", "🏢", "Admin"]]],
  ["Learn", [["library", "📚", "Library"], ["guides", "🧭", "Ticket guides"], ["kb", "📘", "Knowledge Base"], ["drills", "🏋️", "Drills"], ["commands", "⌨️", "Commands"]]],
];
const PAGES = { home: drawHome, tickets: tickets.page, directory: dir.directory, m365: dir.m365, remote: remote.page, admin: adm.page,
  library: lrn.library, guides: lrn.guides, kb: lrn.kbPage, drills: lrn.drills, commands: lrn.commands };
const NEEDS_SESSION = new Set(["tickets", "directory", "m365", "remote", "admin"]);
let tickTimer = null, clockTimer = null, mentor = null;

export async function mount(root) {
  if (!document.getElementById("css-helpdesk")) {
    const l = document.createElement("link");
    l.id = "css-helpdesk"; l.rel = "stylesheet"; l.href = "/static/helpdesk/helpdesk.css";
    document.head.appendChild(l);
    await new Promise((r) => { l.onload = r; l.onerror = r; });
  }
  S.root = root;
  S.go = go;
  root.innerHTML = `<div class="hd ${S.drawerOpen ? "" : "no-drawer"}">
    <aside class="hd-nav"><div class="hd-brand">🎧 <b>Service Desk</b><span>Harbor Point Health IT</span></div>${NAV.map(([sec, items]) => `${sec ? `<div class="nav-sec">${sec}</div>` : ""}${items.map(([id, ic, label]) =>
      `<button class="nav-it" data-p="${id}"><span class="ni">${ic}</span><span>${label}</span><span class="nb" id="nb-${id}"></span></button>`).join("")}`).join("")}
      <div class="nav-foot small muted" id="hd-role"></div></aside>
    <section class="hd-main"><div class="hd-ctx" id="hd-ctx"></div><div class="hd-page" id="hd-page"></div></section>
    <aside class="hd-drawer" id="hd-drawer"></aside></div>`;
  $$(".nav-it", root).forEach((b) => b.onclick = () => go(b.dataset.p));
  await refreshSession();
  drawDrawer();
  drawCtx();
  go(S.sess?.session ? (S.page === "home" ? "tickets" : S.page) : (NEEDS_SESSION.has(S.page) ? "home" : S.page), S.arg);
  tickTimer = setInterval(tick, 3000);
  clockTimer = setInterval(clock, 1000);
}

export function unmount() {
  clearInterval(tickTimer);
  clearInterval(clockTimer);
  document.getElementById("css-helpdesk")?.remove();
  S.root = null;
}

export async function go(page, arg = null) {
  if (!PAGES[page]) page = "home";
  if (NEEDS_SESSION.has(page) && !S.sess?.session) { toast("Nothing running", "Start a mission, Free Roam, a shift or the Practice sandbox first.", "warn"); page = "home"; }
  S.page = page;
  S.arg = arg;
  document.body.dataset.help = "helpdesk-" + page;    // ❓ Help opens this page's manual chapter
  $$(".hd-nav .nav-it", S.root).forEach((b) => b.classList.toggle("on", b.dataset.p === page));
  const el = $("#hd-page", S.root);
  el.scrollTop = 0;
  el.innerHTML = `<div class="loading">Loading…</div>`;
  try { await PAGES[page](el, arg); }
  catch (e) { console.error(e); el.innerHTML = `<div class="pad"><h2>Something went wrong</h2><p class="bad">${esc(e.message)}</p></div>`; }
  if (page !== "remote" && page !== "admin") toolStrip(el, { tickets: "itsm", directory: "aduc", m365: "m365" }[page] || null);   // Remote & Admin name their own tab
  const LEARN_PAGES = new Set(["library", "guides", "kb", "drills", "commands"]);
  if (!LEARN_PAGES.has(page) && page !== "home") S.lastWork = page;
  const _s = S.sess?.session;
  missionBack(el, _s && LEARN_PAGES.has(page) ? (_s.kind === "story" ? "Back to the mission" : "Back to work") : null, () => go(S.lastWork || "tickets"));
}

// ------------------------------------------------------------------ context bar
export function drawCtx() {
  const box = $("#hd-ctx", S.root);
  if (!box) return;
  const s = S.sess?.session;
  const kind = { story: "STORY", free: "FREE ROAM", challenge: "SHIFT", practice: "SANDBOX" };
  const mission = S.sess?.mission;
  const done = s?.kind === "story" && mission?.mission_complete;
  const shiftDone = s?.kind === "challenge" && S.sess?.challenge?.shift_complete;
  box.innerHTML = `${s ? `<span class="ctx-kind k-${s.kind}">${kind[s.kind]}</span><b class="ctx-title">${esc(s.title)}</b>
      <span class="role-badge r-${s.role}" title="${s.role === "L2" ? "Level 2 rights: DNS, DHCP, servers, OUs, mailbox rules, device wipe" : "Level 1 rights: standard desk tools - escalate infrastructure problems"}">${s.role}</span>
      ${s.kind === "challenge" ? `<span class="ctx-clock" id="ctx-clock"></span>` : ""}
      ${s.kind === "free" && S.sess.free ? `<span class="muted small">Level ${S.sess.free.rating} · ${esc(S.sess.free.level)} · streak ${S.sess.free.streak}</span>` : ""}
      ${s.remote ? `<span class="rc-chip" title="Remote Support session">🖥️ ${esc(s.remote.computer)}${s.remote.guided ? " (guided)" : ""}</span>` : ""}`
    : `<span class="muted">Nothing running - pick something on Help Desk Home. Learn works any time.</span>`}
    <span class="grow"></span>
    ${done ? `<button class="primary mini" id="ctx-finish">✅ Finish mission</button>` : ""}
    ${shiftDone ? `<button class="primary mini" id="ctx-finish-shift">✅ End shift</button>` : ""}
    ${[["mission", "📋 Mission"], ["mentor", "🧑‍🏫 Mentor"], ["notes", "🗒️ Notes"], ["kbq", "📘 KB"]].map(([k, l]) => `<button class="mini ghost ${S.drawerOpen && S.drawer === k ? "on" : ""}" data-d="${k}">${l}</button>`).join("")}
    ${s ? `<button class="mini danger ghost" id="ctx-leave">${s.kind === "challenge" ? "End shift" : "Leave"}</button>` : ""}`;
  $$("[data-d]", box).forEach((b) => b.onclick = () => toggleDrawer(b.dataset.d));
  $("#ctx-leave", box)?.addEventListener("click", leave);
  $("#ctx-finish", box)?.addEventListener("click", finishMission);
  $("#ctx-finish-shift", box)?.addEventListener("click", async () => { const r = await hd("challenge_finish"); await sessionChanged(); shiftResult(r.result); go("home"); });
  const role = $("#hd-role", S.root);
  if (role) role.innerHTML = s ? `Signed in as <b>${s.role === "L2" ? "L2 technician" : "L1 analyst"}</b><br>${s.role === "L2" ? "Full desk + infrastructure rights." : "Standard desk rights. DNS, DHCP, servers and OU moves are Level 2."}` : "Harbor Point Health · 3 clinics · ~70 staff";
  clock();
}

async function leave() {
  const s = S.sess?.session;
  const msg = s.kind === "story" ? "Leave this mission? Progress inside it is lost (you can restart it)." : s.kind === "challenge" ? "End the shift now? Unfinished tickets score 0."
    : s.kind === "free" ? "End Free Roam? Your level and stats are kept." : "Close the sandbox?";
  if (!(await confirmBox(msg, s.kind === "challenge" ? "End shift" : "Leave"))) return;
  const r = await hd("leave");
  await sessionChanged();
  if (r.result) shiftResult(r.result);
  go("home");
}

export async function sessionChanged() {
  await refreshSession();
  drawCtx();
  if (S.drawerOpen) drawDrawer();
}

async function tick() {
  try {
    const r = await hd("tick");
    if (r.remaining != null) S.clockEnd = Date.now() + r.remaining * 1000;
    if (r.sla) { S.sla = {}; for (const [k, v] of Object.entries(r.sla)) S.sla[k] = Date.now() + v * 1000; }
    if (r.challenge_over) { await sessionChanged(); shiftResult(r.challenge_over); go("home"); }
  } catch (e) { /* ignore */ }
}

function clock() {
  const s = S.sess?.session;
  if (!S.root) return;
  if (s?.kind === "challenge") {
    const c = $("#ctx-clock", S.root);
    if (!S.clockEnd && S.sess.challenge) S.clockEnd = Date.now() + S.sess.challenge.remaining * 1000;
    const left = Math.max(0, Math.round((S.clockEnd - Date.now()) / 1000));
    if (c) { c.textContent = `⏱ ${mmss(left)} left`; c.classList.toggle("bad", left < 120); }
    $$("[data-sla]", S.root).forEach((el) => {
      const end = S.sla[el.dataset.sla];
      if (!end) { el.textContent = ""; return; }
      const l = Math.round((end - Date.now()) / 1000);
      el.textContent = l >= 0 ? `SLA ${mmss(l)}` : `SLA breached ${mmss(-l)}`;
      el.className = "sla " + (l < 0 ? "breach" : l < 90 ? "warn" : "");
    });
  }
}

// ------------------------------------------------------------------ drawer
export function toggleDrawer(tab) {
  if (S.drawerOpen && S.drawer === tab) S.drawerOpen = false;
  else { S.drawerOpen = true; S.drawer = tab; }
  localStorage.setItem("hd.drawer", S.drawer);
  localStorage.setItem("hd.drawerOpen", S.drawerOpen ? "1" : "0");
  S.root.querySelector(".hd").classList.toggle("no-drawer", !S.drawerOpen);
  drawDrawer();
  drawCtx();
}

export function drawDrawer() {
  const box = $("#hd-drawer", S.root);
  if (!box) return;
  box.innerHTML = `<div class="dr-tabs">${[["mission", "📋 Mission"], ["mentor", "🧑‍🏫 Mentor"], ["notes", "🗒️ Notes"], ["kbq", "📘 KB"]].map(([k, l]) => `<button class="${k === S.drawer ? "on" : ""}" data-t="${k}">${l}</button>`).join("")}
    <button class="dr-x" title="Hide panel">✕</button></div><div class="dr-body" id="dr-body"></div>`;
  $$("[data-t]", box).forEach((b) => b.onclick = () => { S.drawer = b.dataset.t; localStorage.setItem("hd.drawer", S.drawer); drawDrawer(); drawCtx(); });
  $(".dr-x", box).onclick = () => toggleDrawer(S.drawer);
  const body = $("#dr-body", box);
  if (S.drawer === "notes") {
    const s = S.sess?.session;
    notesPanel(body, "helpdesk", { key: s ? (s.kind === "story" ? "mission-" + s.ref : s.kind) : "general" });
  } else if (S.drawer === "mentor") {
    mentor = mentorPanel(body, "helpdesk", () => ({ screen: S.page + (S.page === "remote" ? "/" + S.rtab : ""), terminal: S.page === "remote" ? S.terminal.slice(-3000) : "",
      selection: String(getSelection() || "") }),
      { name: "Tasha (Desk Lead)", greeting: "Hi, I'm Tasha - I run the service desk. Ask me about any ticket, command or tool. I'll point you to the next step and explain why.",
        quick: ["What should I check next?", "Explain this ipconfig / output", "Do I need to verify identity here?", "Should I escalate this - and to who?"] });
  } else if (S.drawer === "kbq") {
    lrn.kbDrawer(body);
  } else {
    missionPanel(body);
  }
}

export function mentorAsk(q) {
  if (!S.drawerOpen || S.drawer !== "mentor") toggleDrawer("mentor");
  setTimeout(() => mentor?.ask(q), 350);
}

function missionPanel(body) {
  const s = S.sess?.session;
  if (!s) { body.innerHTML = `<div class="dr-pad muted">Nothing running. Start a story mission, Free Roam, a shift or the sandbox from Help Desk Home.</div>`; return; }
  const m = S.sess.mission;
  const tk = S.sess.tickets || [];
  body.innerHTML = `<div class="dr-pad">
    ${m ? `<div class="muted small">Chapter ${m.chapter} · Mission ${m.id}</div><h3>${esc(m.title)}</h3><details class="brief-d"><summary>Briefing - ${esc(m.who)}</summary><p>${esc(m.brief)}</p></details>
      ${m.learn.length ? `<div class="small muted">Read first: ${m.learn.map((l) => `<a href="#" data-art="${l.id}">${esc(l.title)}</a>`).join(", ")}</div>` : ""}` : `<h3>${esc(s.title)}</h3>`}
    ${s.kind === "practice" ? `<p class="muted small">Sandbox: a healthy copy of the company with Level 2 rights. Nothing is broken and nothing is graded - try any command or console.</p>` : ""}
    ${s.kind === "practice" ? "" : `<div class="label">Objectives</div>`}
    <div class="obj-list">${tk.map((t) => `<div class="obj ${t.result ? "done" : ""} ${t.id === s.active ? "act" : ""}" data-tk="${t.id}">
        <span class="oi">${t.result ? "✅" : "🎫"}</span><span class="ot"><b>${esc(t.id)}</b> ${esc(t.short)}<br><span class="muted small">${esc(t.caller)}</span></span>
        <span class="os">${t.result ? `${t.score}/100` : t.due ? `<span data-sla="${t.id}" class="sla"></span>` : "open"}</span></div>`).join("")}
      ${(S.sess.quizzes || []).map((q) => `<div class="obj ${q.done ? "done" : ""}" data-quiz="1"><span class="oi">${q.done ? "✅" : "❓"}</span><span class="ot">${esc(q.text)}</span></div>`).join("")}</div>
    ${s.kind === "story" && m?.mission_complete ? `<button class="primary wide" id="dr-finish">✅ Finish mission</button>` : ""}
    ${s.kind === "free" ? `<button class="wide" id="dr-next">Next ticket ▶</button>` : ""}</div>`;
  $$("[data-tk]", body).forEach((x) => x.onclick = () => go("tickets", { id: x.dataset.tk }));
  $$("[data-quiz]", body).forEach((x) => x.onclick = () => go("tickets", { quiz: true }));
  $$("[data-art]", body).forEach((a) => a.onclick = (e) => { e.preventDefault(); go("library", { id: a.dataset.art }); });
  $("#dr-finish", body)?.addEventListener("click", finishMission);
  $("#dr-next", body)?.addEventListener("click", () => tickets.nextFree());
}

// ------------------------------------------------------------------ home
async function drawHome(el) {
  const h = await hd("hub");
  const s = h.session;
  const nextLim = h.rank.next;
  el.innerHTML = `<div class="pad hd-home">
    <div class="hh-head"><div><h1>🎧 IT Service Desk</h1><div class="muted">Harbor Point Health - three clinics, ~70 staff. Answer calls, verify callers, fix what you can, escalate what you can't, and write it all down.</div></div>
      <div class="hh-rank"><b>${esc(h.rank.name)}</b><div class="muted">${h.xp} XP${nextLim ? ` · next rank at ${nextLim}` : ""}</div>
        <span class="bar"><i style="width:${nextLim ? Math.min(100, Math.round(100 * h.xp / nextLim)) : 100}%"></i></span></div></div>
    ${s ? `<div class="hh-resume"><span>▶ In progress: <b>${esc(s.title)}</b></span><button class="primary" id="hh-resume">Continue</button></div>` : ""}
    <div class="hh-grid">
      <div class="hh-card story"><h2>📖 Story</h2><p class="muted">From your first lockout call to Level 2 incidents. Nine chapters, no timers - every ticket has a step-by-step hint guide and a full review.</p>
        <div class="chapters">${h.chapters.map((c) => `<details class="chap" ${c.missions.some((m) => m.status === "open") ? "open" : ""}>
          <summary><b>Chapter ${c.n}: ${esc(c.title)}</b> <span class="muted">${c.missions.filter((m) => m.status === "done").length}/${c.missions.length}</span>${c.complete ? " ✅" : ""}${c.missions[0].role === "L2" ? ` <span class="role-badge r-L2">L2</span>` : ""}</summary>
          <div class="muted small cblurb">${esc(c.blurb)}</div>
          <div class="missions">${c.missions.map((m) => `<button class="mis ${m.status}" data-mid="${m.id}" ${m.status === "locked" ? "disabled" : ""}>
            <span class="mid">${m.id}</span><span class="mt">${esc(m.title)}</span><span class="ms">${m.status === "done" ? stars(m.stars) : m.status === "open" ? "▶ Start" : "🔒"}</span></button>`).join("")}</div></details>`).join("")}</div></div>
      <div class="hh-side">
        <div class="hh-card free"><h2>🌐 Free Roam</h2><p class="muted">Endless random tickets from every category, matched to your level. Level 2 tickets unlock as you improve. No timers.</p>
          <div class="kpis small"><div class="kpi"><b>${h.free.rating}</b><span>Level · ${esc(h.free.level)}</span></div><div class="kpi"><b>${h.free.solved}</b><span>Solved</span></div>
            <div class="kpi"><b>${h.free.best_streak}</b><span>Best streak</span></div></div>
          <button class="primary" id="hh-free">${s?.kind === "free" ? "Continue" : "Start Free Roam"}</button></div>
        <div class="hh-card chal"><h2>⏱ Shifts</h2><p class="muted">The only timed mode. A queue of tickets with SLA timers, no hints. Work them in priority order. B or better unlocks the next shift.</p>
          <div class="tiers">${h.challenge.tiers.map((t) => {
            const best = h.challenge.best[String(t.n)], locked = t.n > h.challenge.unlocked;
            return `<button class="tier ${locked ? "locked" : ""}" data-tier="${t.n}" ${locked ? "disabled" : ""} title="${t.minutes} min · ${t.tickets} tickets · up to level ${t.maxlvl}${t.n >= 6 ? " · Level 2" : ""}">
              <b>${t.n}</b><span>${esc(t.name)}</span><i>${locked ? "🔒" : best ? best.grade + " · " + best.score : "-"}</i></button>`;
          }).join("")}</div></div>
        <div class="hh-card sand"><h2>🧰 Practice sandbox</h2><p class="muted">A healthy copy of the company with full Level 2 rights. Try every command and console - nothing is broken, nothing is graded.</p>
          <button id="hh-sand">${s?.kind === "practice" ? "Continue" : "Open the sandbox"}</button></div>
        <div class="hh-card lrn"><h2>🎓 Learn</h2><p class="muted">Lessons from 'what is a ticket' to Kerberos, a step-by-step guide for every ticket type, the company KB, drills and a command cheat sheet.</p>
          <div class="row wrap"><button id="hh-lib">Library</button><button id="hh-guides">Ticket guides</button><button id="hh-drills">Drills</button></div></div>
      </div></div></div>`;
  $("#hh-resume", el)?.addEventListener("click", () => go(s.kind === "practice" ? "remote" : "tickets"));
  $$(".mis", el).forEach((b) => b.onclick = () => b.classList.contains("done") ? doneMission("helpdesk", b.dataset.mid, b.querySelector("b, .mt, .t")?.textContent || b.textContent.trim().split("\n")[0], () => startMission(b.dataset.mid)) : startMission(b.dataset.mid));
  const switchTo = async (msg) => !s || await confirmBox(`Leave "${s.title}" ${msg}?`, "Yes");
  $("#hh-free", el).onclick = async () => {
    if (s?.kind === "free") return go("tickets");
    if (!(await switchTo("and start Free Roam"))) return;
    await hd("free_start");
    await sessionChanged();
    go("tickets");
  };
  $$(".tier", el).forEach((b) => b.onclick = async () => {
    const t = h.challenge.tiers[b.dataset.tier - 1];
    if (!(await switchTo("and start a shift"))) return;
    if (!(await confirmBox(`${t.name}: ${t.tickets} tickets in ${t.minutes} minutes, each with an SLA timer from its priority. No hints. Ready?`, "Start shift"))) return;
    await hd("challenge_start", { tier: t.n });
    S.clockEnd = null;
    await sessionChanged();
    go("tickets");
  });
  $("#hh-sand", el).onclick = async () => {
    if (s?.kind === "practice") return go("remote");
    if (!(await switchTo("and open the sandbox"))) return;
    await hd("practice_start");
    await sessionChanged();
    go("remote");
  };
  $("#hh-lib", el).onclick = () => go("library");
  $("#hh-guides", el).onclick = () => go("guides");
  $("#hh-drills", el).onclick = () => go("drills");
}

export async function startMission(mid) {
  const s = S.sess?.session;
  if (s && !(await confirmBox(`Leave "${s.title}" and start mission ${mid}?`, "Start"))) return;
  const r = await hd("story_start", { id: mid });
  await sessionChanged();
  const m = r.mission;
  const b = modal(`<div class="brief"><div class="muted">Chapter ${m.chapter} · Mission ${m.id}</div><h2>${esc(m.title)}</h2>
    <div class="brief-from">💬 ${esc(m.who)}</div><p>${esc(m.brief)}</p>
    <div class="label">Objectives</div><ol>${r.tickets.map((t) => `<li>🎫 ${esc(t.short)}</li>`).join("")}${r.quizzes.length ? `<li>❓ Knowledge check (${r.quizzes.length} questions)</li>` : ""}</ol>
    ${m.learn.length ? `<div class="muted small">Read first (Learn ▸ Library): ${m.learn.map((l) => esc(l.title)).join(", ")}</div>` : ""}
    <div class="row end"><button class="primary" id="br-go">Start</button></div></div>`);
  $("#br-go", b).onclick = () => {
    closeModal();
    if (!S.drawerOpen || S.drawer !== "mission") toggleDrawer("mission");
    go("tickets", r.tickets.length ? { id: r.tickets[0].id } : { quiz: true });
  };
}

export async function finishMission() {
  const r = await hd("story_finish");
  await sessionChanged();
  const b = modal(`<div class="brief result"><div class="muted">Mission complete</div><h2>${esc(r.title)}</h2>
    <div class="big-stars">${stars(r.stars)}</div><div class="kpis"><div class="kpi"><b>${r.score}</b><span>Score</span></div><div class="kpi"><b>+${r.xp}</b><span>XP</span></div></div>
    <div class="brief-from">💬 ${esc(r.who)}</div><p>${esc(r.debrief)}</p>
    ${r.chapter_done ? `<div class="good-note">🏁 Chapter complete!</div>` : ""}
    <div class="row end"><button class="ghost" id="rs-home">Home</button>${r.next ? `<button class="primary" id="rs-next">Next mission ${esc(r.next)} ▶</button>` : ""}</div></div>`);
  $("#rs-home", b).onclick = () => { closeModal(); go("home"); };
  $("#rs-next", b)?.addEventListener("click", () => { closeModal(); startMission(r.next); });
}

export function shiftResult(r) {
  const b = modal(`<div class="brief result"><div class="muted">Shift over - ${esc(r.tier_name)}</div><h2>Grade ${esc(r.grade)} · ${r.score}/100</h2>
    <div class="kpis"><div class="kpi"><b>${r.avg}</b><span>Avg ticket score</span></div><div class="kpi"><b>${r.sla}%</b><span>SLAs met</span></div><div class="kpi"><b>+${r.xp}</b><span>XP</span></div></div>
    <table class="tbl"><tr><th>Ticket</th><th>Priority</th><th>Score</th><th>SLA</th></tr>${r.rows.map((x) => `<tr><td>${esc(x.title)}</td><td>P${x.priority}</td><td>${x.done ? x.score : "not done"}</td><td>${x.sla ? "✅" : "❌"}</td></tr>`).join("")}</table>
    <p class="muted small">Score = 80% average ticket score + 20% SLAs met. ${r.unlocked > r.tier ? "Next shift unlocked!" : "B or better unlocks the next shift."}</p>
    <div class="row end"><button class="primary" id="sr-ok">OK</button></div></div>`, { wide: true });
  $("#sr-ok", b).onclick = closeModal;
}

export { nav };
