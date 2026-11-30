// AppSec mode - frame, navigation, home hub, drawer (tasks / mentor / notes). Owns nothing outside #root.
import { $, $$, esc, toast, modal, closeModal, confirmBox, mentorPanel, notesPanel, missionBack, doneMission } from "/static/core.js";
import { toolStrip } from "/static/tools.js";
import { S, sec, refreshSession, stars, nav } from "./ctx.js";
import * as proxy from "./proxy.js";
import * as tasks from "./tasks.js";
import * as lrn from "./learn.js";

const NAV = [
  ["", [["home", "🏠", "AppSec Home"], ["proxy", "🛰️", "Proxy"], ["tasks", "📋", "Tasks"]]],
  ["Learn", [["articles", "📚", "Library"], ["labs", "🧪", "Lab guides"], ["drills", "🏋️", "Drills"]]],
];
const PAGES = { home: drawHome, proxy: proxy.draw, tasks: tasks.page, articles: lrn.articles, labs: lrn.labs, drills: lrn.drills };
let tickTimer = null, clockTimer = null, mentor = null;

export async function mount(root) {
  if (!document.getElementById("css-appsec")) {
    const l = document.createElement("link");
    l.id = "css-appsec"; l.rel = "stylesheet"; l.href = "/static/appsec/appsec.css";
    document.head.appendChild(l);
    await new Promise((r) => { l.onload = r; l.onerror = r; });
  }
  S.root = root;
  S.go = go;
  root.innerHTML = `<div class="as ${S.drawerOpen ? "" : "no-drawer"}">
    <aside class="as-nav"><div class="as-brand">🔐 <b>AppSec</b><span>Brightwater Utilities</span></div>${NAV.map(([sec_, items]) => `${sec_ ? `<div class="nav-sec">${sec_}</div>` : ""}${items.map(([id, ic, label]) =>
      `<button class="nav-it" data-p="${id}"><span class="ni">${ic}</span><span>${label}</span><span class="nb" id="nb-${id}"></span></button>`).join("")}`).join("")}
      <div class="nav-foot small muted">Practice portal:<br><span class="mono">127.0.0.1:8767</span><br>Only test what you're allowed to test.</div></aside>
    <section class="as-main"><div class="as-ctx" id="as-ctx"></div><div class="as-page" id="as-page"></div></section>
    <aside class="as-drawer" id="as-drawer"></aside></div>`;
  $$(".nav-it", root).forEach((b) => b.onclick = () => go(b.dataset.p));
  await refreshSession();
  drawDrawer();
  drawCtx();
  go(S.sess?.session ? (S.page === "home" ? "proxy" : S.page) : (S.page === "tasks" ? "home" : S.page), S.arg);
  tickTimer = setInterval(tick, 3000);
  clockTimer = setInterval(clock, 1000);
}

export function unmount() {
  clearInterval(tickTimer);
  clearInterval(clockTimer);
  proxy.unmount();
  document.getElementById("css-appsec")?.remove();
  S.root = null;
}

export async function go(page, arg = null) {
  if (!PAGES[page]) page = "home";
  if (page === "tasks" && !S.sess?.session) { toast("Nothing running", "Start a mission, Free Roam, a Challenge or the Practice sandbox.", "warn"); page = "home"; }
  if (S.page === "proxy" && page !== "proxy") proxy.leave();
  S.page = page;
  S.arg = arg;
  document.body.dataset.help = "appsec-" + page;      // ❓ Help opens this page's manual chapter
  $$(".as-nav .nav-it", S.root).forEach((b) => b.classList.toggle("on", b.dataset.p === page));
  const el = $("#as-page", S.root);
  el.scrollTop = 0;
  el.innerHTML = `<div class="loading">Loading…</div>`;
  try { await PAGES[page](el, arg); }
  catch (e) { console.error(e); el.innerHTML = `<div class="pad"><h2>Something went wrong</h2><p class="bad">${esc(e.message)}</p></div>`; }
  if (page !== "proxy") toolStrip(el, null);       // the Proxy names its own tool (Burp Suite) and the tab in use
  const LEARN_PAGES = new Set(["articles", "labs", "drills"]);
  if (!LEARN_PAGES.has(page) && page !== "home") S.lastWork = page;
  const _s = S.sess?.session;
  missionBack(el, _s && LEARN_PAGES.has(page) ? (_s.kind === "story" ? "Back to the mission" : "Back to work") : null, () => go(S.lastWork || "tasks"));
}

// ------------------------------------------------------------------ context bar
export function drawCtx() {
  const box = $("#as-ctx", S.root);
  if (!box) return;
  const s = S.sess?.session;
  const kind = { story: "STORY", free: "FREE ROAM", challenge: "CHALLENGE", practice: "SANDBOX" };
  const lv = S.sess?.portal?.levels || {};
  const uniq = [...new Set(Object.values(lv))];
  box.innerHTML = `${s ? `<span class="ctx-kind k-${s.kind}">${kind[s.kind]}</span><b class="ctx-title">${esc(s.title)}</b>
      ${s.kind === "challenge" ? `<span class="ctx-clock" id="ctx-clock"></span>` : ""}
      ${s.kind === "free" && S.sess.free ? `<span class="muted small">Level ${S.sess.free.rating} · ${esc(S.sess.free.level)} · streak ${S.sess.free.streak}</span>` : ""}
      <span class="muted small">Portal: ${uniq.length === 1 ? uniq[0] : "mixed levels"}</span>`
    : `<span class="muted">Nothing running - pick something on AppSec Home. Learn and Drills work any time.</span>`}
    <span class="grow"></span>
    <span class="ev-chip" id="ev-chip" title="Attacks that succeeded in the portal">${(S.sess?.portal?.events || []).length ? `💥 ${S.sess.portal.events.length}` : ""}</span>
    <button class="mini ghost ${S.drawerOpen && S.drawer === "tasks" ? "on" : ""}" data-d="tasks">📋 Tasks</button>
    <button class="mini ghost ${S.drawerOpen && S.drawer === "mentor" ? "on" : ""}" data-d="mentor">🧑‍🏫 Mentor</button>
    <button class="mini ghost ${S.drawerOpen && S.drawer === "notes" ? "on" : ""}" data-d="notes">🗒️ Notes</button>
    ${s ? `<button class="mini danger ghost" id="ctx-leave">${s.kind === "challenge" ? "Finish sprint" : "Leave"}</button>` : ""}`;
  $$("[data-d]", box).forEach((b) => b.onclick = () => toggleDrawer(b.dataset.d));
  $("#ctx-leave", box)?.addEventListener("click", leave);
  clock();
}

async function leave() {
  const s = S.sess?.session;
  const msg = s.kind === "story" ? "Leave this mission? Progress inside it is lost (you can restart it)." : s.kind === "challenge" ? "Finish the sprint now?"
    : s.kind === "free" ? "End Free Roam? Your level and stats are kept." : "Close the sandbox?";
  if (!(await confirmBox(msg, s.kind === "challenge" ? "Finish" : "Leave"))) return;
  const r = await sec("leave");
  await sessionChanged();
  if (r.result) tasks.challengeResult(r.result);
  go("home");
}

export async function sessionChanged() {
  await refreshSession();
  drawCtx();
  if (S.drawerOpen) drawDrawer();
}

async function tick() {
  try {
    const r = await sec("tick");
    if (r.remaining != null) S.clockEnd = Date.now() + r.remaining * 1000;
    const nb = $("#nb-proxy", S.root);
    if (nb) nb.textContent = r.intercepted ? "✋" + r.intercepted : "";
    const newEv = r.events.filter((e) => !S.lastEvents.includes(e));
    S.lastEvents = r.events;
    if (newEv.length && S.sess?.session) {
      for (const e of newEv) toast("💥 Attack succeeded", e.replace(/_/g, " "), "good");
      const before = (S.sess.jobs || []).filter((j) => j.done).length;
      await refreshSession();
      drawCtx();
      if ((S.sess.jobs || []).filter((j) => j.done).length > before) {
        toast("Objective complete ✅", "", "good");
        if (S.drawer === "tasks" && S.drawerOpen) drawDrawer();
        if (S.page === "tasks") tasks.page($("#as-page", S.root), { key: S.jobKey });
      }
    }
    if (r.challenge_over) { await sessionChanged(); tasks.challengeResult(r.challenge_over); go("home"); }
  } catch (e) { /* ignore */ }
}

function clock() {
  const s = S.sess?.session;
  const c = S.root && $("#ctx-clock", S.root);
  if (!s || s.kind !== "challenge" || !c) return;
  if (!S.clockEnd && S.sess.challenge) S.clockEnd = Date.now() + S.sess.challenge.remaining * 1000;
  const left = Math.max(0, Math.round((S.clockEnd - Date.now()) / 1000));
  c.textContent = `⏱ ${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")} left`;
  c.classList.toggle("bad", left < 60);
}

// ------------------------------------------------------------------ drawer
function toggleDrawer(tab) {
  if (S.drawerOpen && S.drawer === tab) S.drawerOpen = false;
  else { S.drawerOpen = true; S.drawer = tab; }
  localStorage.setItem("as.drawer", S.drawer);
  localStorage.setItem("as.drawerOpen", S.drawerOpen ? "1" : "0");
  S.root.querySelector(".as").classList.toggle("no-drawer", !S.drawerOpen);
  drawDrawer();
  drawCtx();
}

export function drawDrawer() {
  const box = $("#as-drawer", S.root);
  if (!box) return;
  box.innerHTML = `<div class="dr-tabs">${[["tasks", "📋 Tasks"], ["mentor", "🧑‍🏫 Mentor"], ["notes", "🗒️ Notes"]].map(([k, l]) => `<button class="${k === S.drawer ? "on" : ""}" data-t="${k}">${l}</button>`).join("")}
    <button class="dr-x" title="Hide panel">✕</button></div><div class="dr-body" id="dr-body"></div>`;
  $$("[data-t]", box).forEach((b) => b.onclick = () => { S.drawer = b.dataset.t; localStorage.setItem("as.drawer", S.drawer); drawDrawer(); drawCtx(); });
  $(".dr-x", box).onclick = () => toggleDrawer(S.drawer);
  const body = $("#dr-body", box);
  if (S.drawer === "notes") {
    const s = S.sess?.session;
    notesPanel(body, "appsec", { key: s ? (s.kind === "story" ? "mission-" + s.ref : s.kind) : "general" });
  } else if (S.drawer === "mentor") {
    mentor = mentorPanel(body, "appsec", () => ({ screen: S.page + (S.page === "proxy" ? "/" + S.ptab : ""), request: S.selected?.req_raw, response: S.selected?.resp_raw?.slice(0, 3000),
      selection: String(getSelection() || "") }),
      { name: "Elena (AppSec Lead)", greeting: "Hi, I'm Elena. Ask me about any request, response or line of code - I'll explain what's happening, how to test it and how to fix it.",
        quick: ["What should I try next?", "Explain this request/response", "Why didn't my payload work?", "How would a developer fix this?"] });
  } else {
    tasks.drawerList(body);
  }
}

export function mentorAsk(q) {
  if (!S.drawerOpen || S.drawer !== "mentor") toggleDrawer("mentor");
  setTimeout(() => mentor?.ask(q), 350);
}

// ------------------------------------------------------------------ home
async function drawHome(el) {
  const h = await sec("hub");
  const s = h.session;
  const nextLim = h.rank.next;
  el.innerHTML = `<div class="pad as-home">
    <div class="ah-head"><div><h1>🔐 Application Security</h1><div class="muted">Attack a deliberately vulnerable portal through your own proxy, review code, scan, and learn to fix what you break.</div></div>
      <div class="ah-rank"><b>${esc(h.rank.name)}</b><div class="muted">${h.xp} XP${nextLim ? ` · next rank at ${nextLim}` : ""}</div>
        <span class="bar"><i style="width:${nextLim ? Math.min(100, Math.round(100 * h.xp / nextLim)) : 100}%"></i></span></div></div>
    ${h.portal_ok ? "" : `<div class="warnbox">⚠ The practice portal couldn't start - ports 8767/8768 are in use by another program. Close it and reopen AppSec.</div>`}
    <div class="legal">⚖️ The techniques here are for testing systems you own or are explicitly authorized to test. Everything you attack in this mode runs on your own PC.</div>
    ${s ? `<div class="ah-resume"><span>▶ In progress: <b>${esc(s.title)}</b></span><button class="primary" id="ah-resume">Continue</button></div>` : ""}
    <div class="ah-grid">
      <div class="ah-card story"><h2>📖 Story</h2><p class="muted">Brightwater Utilities' AppSec team. Nine chapters from reading an HTTP request to a full assessment and written finding. No timers - every task has step-by-step hints.</p>
        <div class="chapters">${h.chapters.map((c) => `<details class="chap" ${c.missions.some((m) => m.status === "open") ? "open" : ""}>
          <summary><b>Chapter ${c.n}: ${esc(c.title)}</b> <span class="muted">${c.missions.filter((m) => m.status === "done").length}/${c.missions.length}</span>${c.complete ? " ✅" : ""}</summary>
          <div class="muted small cblurb">${esc(c.blurb)}</div>
          <div class="missions">${c.missions.map((m) => `<button class="mis ${m.status}" data-mid="${m.id}" ${m.status === "locked" ? "disabled" : ""}>
            <span class="mid">${m.id}</span><span class="mt">${esc(m.title)}</span><span class="ms">${m.status === "done" ? stars(m.stars) : m.status === "open" ? "▶ Start" : "🔒"}</span></button>`).join("")}</div></details>`).join("")}</div></div>
      <div class="ah-side">
        <div class="ah-card free"><h2>🌐 Free Roam</h2><p class="muted">Endless: exploit a random weakness, review code, triage findings, decode, validate. Adapts to you. No timers.</p>
          <div class="kpis small"><div class="kpi"><b>${h.free.rating}</b><span>Level · ${esc(h.free.level)}</span></div><div class="kpi"><b>${h.free.solved}</b><span>Solved</span></div>
            <div class="kpi"><b>${h.free.best_streak}</b><span>Best streak</span></div></div>
          <button class="primary" id="ah-free">${s?.kind === "free" ? "Continue" : "Start Free Roam"}</button></div>
        <div class="ah-card chal"><h2>⏱ Bug bounty sprint</h2><p class="muted">The only timed mode, no hints. Find enough different vulnerability types before the clock runs out. B or better unlocks the next tier.</p>
          <div class="tiers">${h.challenge.tiers.map((t) => {
            const best = h.challenge.best[String(t.n)], locked = t.n > h.challenge.unlocked;
            return `<button class="tier ${locked ? "locked" : ""}" data-tier="${t.n}" ${locked ? "disabled" : ""} title="${t.minutes} min · ${t.need} vulnerability types · ${t.mix} levels${t.reviews ? ` · ${t.reviews} code reviews` : ""}">
              <b>${t.n}</b><span>${esc(t.name)}</span><i>${locked ? "🔒" : best ? best.grade + " · " + best.score : "-"}</i></button>`;
          }).join("")}</div></div>
        <div class="ah-card sand"><h2>🧰 Practice sandbox</h2><p class="muted">The portal with every tool, the scanner, and a level switch for each vulnerability. Nothing graded - try anything.</p>
          <button id="ah-sand">${s?.kind === "practice" ? "Continue" : "Open the sandbox"}</button></div>
        <div class="ah-card lrn"><h2>🎓 Learn</h2><p class="muted">OWASP Top 10 in plain words, topic guides, the proxy manual, a lab guide for every vulnerability at every level, and drills.</p>
          <div class="row wrap"><button id="ah-lib">Library</button><button id="ah-labs">Lab guides</button><button id="ah-drills">Drills</button></div></div>
      </div></div></div>`;
  $("#ah-resume", el)?.addEventListener("click", () => go("proxy"));
  $$(".mis", el).forEach((b) => b.onclick = () => b.classList.contains("done") ? doneMission("appsec", b.dataset.mid, b.querySelector("b, .mt, .t")?.textContent || b.textContent.trim().split("\n")[0], () => startMission(b.dataset.mid)) : startMission(b.dataset.mid));
  const switchTo = async (msg) => !s || await confirmBox(`Leave "${s.title}" ${msg}?`, "Yes");
  $("#ah-free", el).onclick = async () => {
    if (s?.kind === "free") return go("tasks");
    if (!(await switchTo("and start Free Roam"))) return;
    await sec("free_start");
    await sessionChanged();
    go("tasks");
  };
  $$(".tier", el).forEach((b) => b.onclick = async () => {
    const t = h.challenge.tiers[b.dataset.tier - 1];
    if (!(await switchTo("and start a sprint"))) return;
    if (!(await confirmBox(`${t.name}: find ${t.need} different vulnerability types${t.reviews ? ` and do ${t.reviews} code review(s)` : ""} in ${t.minutes} minutes. Portal levels: ${t.mix}. No hints. Ready?`, "Go!"))) return;
    await sec("challenge_start", { tier: t.n });
    S.clockEnd = null;
    await sessionChanged();
    go("proxy");
  });
  $("#ah-sand", el).onclick = async () => {
    if (s?.kind === "practice") return go("proxy");
    if (!(await switchTo("and open the sandbox"))) return;
    await sec("practice_start");
    await sessionChanged();
    S.ptab = "levels";
    go("proxy");
  };
  $("#ah-lib", el).onclick = () => go("articles");
  $("#ah-labs", el).onclick = () => go("labs");
  $("#ah-drills", el).onclick = () => go("drills");
}

export async function startMission(mid) {
  const s = S.sess?.session;
  if (s && !(await confirmBox(`Leave "${s.title}" and start mission ${mid}?`, "Start"))) return;
  const r = await sec("story_start", { id: mid });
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
    const needsProxy = r.jobs.some((j) => ["exploit", "flag", "answer"].includes(j.type));
    go(needsProxy ? "proxy" : "tasks");
  };
}

export { nav };
