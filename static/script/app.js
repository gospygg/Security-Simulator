// Script Lab mode - frame, navigation, home hub, drawer (mentor + notes) and settings. Owns nothing outside #root.
import { $, $$, esc, toast, modal, closeModal, confirmBox, mentorPanel, notesPanel, missionBack, doneMission, takeHandoff } from "/static/core.js";
import { toolStrip } from "/static/tools.js";
import { S, lab, LANGS, refreshSession, stars, nav } from "./ctx.js";
import * as work from "./work.js";
import * as lrn from "./learn.js";

const NAV = [
  ["", [["home", "🏠", "Lab Home"], ["work", "🧪", "Workbench"]]],
  ["Practice", [["playground", "📝", "Playground"]]],
  ["Learn", [["course", "🎓", "Course"], ["guides", "🧭", "Task guides"], ["cheats", "📋", "Cheat sheet"]]],
  ["", [["settings", "⚙️", "Lab settings"]]],
];
const PAGES = { home: drawHome, work: work.draw, playground: lrn.playground, course: lrn.course, guides: lrn.guides, cheats: lrn.cheats, settings: drawSettings };
let tickTimer = null, clockTimer = null, mentor = null;

export async function mount(root) {
  if (!document.getElementById("css-script")) {
    const l = document.createElement("link");
    l.id = "css-script"; l.rel = "stylesheet"; l.href = "/static/script/script.css";
    document.head.appendChild(l);
    await new Promise((r) => { l.onload = r; l.onerror = r; });
  }
  S.root = root;
  S.go = go;
  root.innerHTML = `<div class="lab ${S.drawerOpen ? "" : "no-drawer"}">
    <aside class="lab-nav"><div class="lab-brand">&gt;_ <b>Script Lab</b></div>${NAV.map(([sec, items]) => `${sec ? `<div class="nav-sec">${sec}</div>` : `<div class="nav-gap"></div>`}${items.map(([id, ic, label]) =>
      `<button class="nav-it" data-p="${id}"><span class="ni">${ic}</span><span>${label}</span><span class="nb" id="nb-${id}"></span></button>`).join("")}`).join("")}
      <div class="nav-foot muted small">Copperline Energy<br>Security Automation</div></aside>
    <section class="lab-main"><div class="lab-ctx" id="lab-ctx"></div><div class="lab-page" id="lab-page"></div></section>
    <aside class="lab-drawer" id="lab-drawer"></aside></div>`;
  $$(".nav-it", root).forEach((b) => b.onclick = () => go(b.dataset.p));
  const t = await lab("tools");
  S.prefs = t.editor || S.prefs;
  await refreshSession();
  drawDrawer();
  drawCtx();
  const back = takeHandoff("script");                       // coming back from Python Academy: reopen the same task
  if (back && S.sess?.session) go("work", back.job ? { key: back.job } : null);
  else go(S.sess?.session ? "work" : (S.page === "work" ? "home" : S.page), S.arg);
  tickTimer = setInterval(tick, 15000);
  clockTimer = setInterval(clock, 1000);
}

export function unmount() {
  clearInterval(tickTimer);
  clearInterval(clockTimer);
  work.unmount();
  document.getElementById("css-script")?.remove();
  S.root = null;
}

export async function go(page, arg = null) {
  if (!PAGES[page]) page = "home";
  if (page === "work" && !S.sess?.session) {
    toast("Nothing running", "Start a mission, Free Roam or a Challenge on Lab Home.", "warn");
    page = "home";
  }
  if (S.page === "work" && page !== "work") work.leavePage();
  S.page = page;
  S.arg = arg;
  drawCtx();                // the context bar's buttons depend on the page (no stale "Back to..." on the Workbench itself)
  document.body.dataset.help = "script-" + page;      // ❓ Help opens this page's manual chapter
  $$(".lab-nav .nav-it", S.root).forEach((b) => b.classList.toggle("on", b.dataset.p === page));
  $$(".lab-nav .nav-it", S.root).forEach((b) => b.classList.toggle("dim", b.dataset.p === "work" && !S.sess?.session));
  const el = $("#lab-page", S.root);
  el.scrollTop = 0;
  el.innerHTML = `<div class="loading">Loading…</div>`;
  try {
    await PAGES[page](el, arg);
  } catch (e) {
    console.error(e);
    el.innerHTML = `<div class="pad"><h2>Something went wrong</h2><p class="bad">${esc(e.message)}</p></div>`;
  }
  toolStrip(el, page === "work" || page === "playground" ? "scripting" : null);
  const LEARN_PAGES = new Set(["course", "guides", "cheats"]);
  if (!LEARN_PAGES.has(page) && page !== "home") S.lastWork = page;
  const _s = S.sess?.session;
  missionBack(el, _s && LEARN_PAGES.has(page) ? (_s.kind === "story" ? "Back to the mission" : _s.kind === "drill" ? "Back to the drill" : _s.kind === "practice" ? "Back to the practice task" : "Back to work") : null, () => go("work"));
}

// ------------------------------------------------------------------ top context bar
export function drawCtx() {
  const box = $("#lab-ctx", S.root);
  if (!box) return;
  const s = S.sess?.session;
  const kind = { story: "STORY", free: "FREE ROAM", challenge: "CHALLENGE", practice: "PRACTICE", drill: "DRILL" };
  box.innerHTML = `${s ? `<span class="ctx-kind k-${s.kind}">${kind[s.kind]}</span><b class="ctx-title">${esc(s.title)}</b>
      ${s.kind === "challenge" ? `<span class="ctx-clock" id="ctx-clock"></span>` : ""}
      ${s.kind === "free" && S.sess.free ? `<span class="muted small">Level ${S.sess.free.rating} · ${esc(S.sess.free.level)} · streak ${S.sess.free.streak}</span>` : ""}`
    : `<span class="muted">Nothing running - pick a mission, Free Roam or a Challenge on Lab Home. Learn and the Playground work any time.</span>`}
    <span class="grow"></span>
    ${s && S.page !== "work" ? `<button class="mini" id="ctx-work">🧪 ${s.kind === "drill" ? "Back to the drill" : s.kind === "practice" ? "Back to the practice task" : "Back to the Workbench"}</button>` : ""}
    <button class="mini ghost ${S.drawerOpen && S.drawer === "mentor" ? "on" : ""}" data-d="mentor">🧑‍🏫 Mentor</button>
    <button class="mini ghost ${S.drawerOpen && S.drawer === "notes" ? "on" : ""}" data-d="notes">🗒️ Notes</button>
    ${s ? `<button class="mini ${S.sess?.paused ? "primary" : "danger ghost"}" id="ctx-leave" ${S.sess?.paused ? `title="Leave this ${s.kind === "drill" ? "drill" : "practice task"} and carry on with ${esc(S.sess.paused)} where you left off"` : ""}>${s.kind === "challenge" ? "Finish run" : s.kind === "free" ? "End session" : S.sess?.paused ? "↩ Back to the mission" : s.kind === "drill" ? "End drill" : "Leave"}</button>` : ""}`;
  $$("[data-d]", box).forEach((b) => b.onclick = () => toggleDrawer(b.dataset.d));
  $("#ctx-work", box)?.addEventListener("click", () => go("work"));
  $("#ctx-leave", box)?.addEventListener("click", leave);
  clock();
}

async function leave() {
  const s = S.sess?.session;
  const msg = s.kind === "story" ? "Leave this mission? Your progress inside it is lost (you can restart it any time)."
    : s.kind === "challenge" ? "Finish this run now? Unsolved tasks score zero." : s.kind === "free" ? "End this Free Roam session? Your level and stats are kept."
    : S.sess?.paused ? null
    : s.kind === "drill" ? "End this drill? Your drill level for this mission is kept."
    : "Stop practicing this task?";
  if (msg && !(await confirmBox(msg, s.kind === "challenge" ? "Finish" : "Leave"))) return;
  const r = await lab("leave");
  await sessionChanged();
  if (r.result) work.challengeResult(r.result);
  if (r.resumed) { toast("Back to the mission", r.resumed, "good"); return go("work"); }
  go("home");
}

export async function sessionChanged() {
  await refreshSession();
  drawCtx();
  if (S.drawer === "notes" && S.drawerOpen) drawDrawer();
}

async function tick() {
  if (!S.sess?.session) return;
  try {
    const r = await lab("tick");
    if (r.remaining != null) S.clockEnd = Date.now() + r.remaining * 1000;
    if (r.challenge_over) {
      await sessionChanged();
      work.challengeResult(r.challenge_over);
      go("home");
    }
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
  if (left === 0) tick();
}

// ------------------------------------------------------------------ drawer: mentor + notes
function toggleDrawer(tab) {
  if (S.drawerOpen && S.drawer === tab) S.drawerOpen = false;
  else { S.drawerOpen = true; S.drawer = tab; }
  localStorage.setItem("lab.drawer", S.drawer);
  localStorage.setItem("lab.drawerOpen", S.drawerOpen ? "1" : "0");
  S.root.querySelector(".lab").classList.toggle("no-drawer", !S.drawerOpen);
  drawDrawer();
  drawCtx();
  setTimeout(() => S.editor?.refresh(), 50);
}

function drawDrawer() {
  const box = $("#lab-drawer", S.root);
  if (!box) return;
  box.innerHTML = `<div class="dr-tabs">${[["mentor", "🧑‍🏫 Mentor"], ["notes", "🗒️ Notes"]].map(([k, l]) => `<button class="${k === S.drawer ? "on" : ""}" data-t="${k}">${l}</button>`).join("")}
    <button class="dr-x" title="Hide panel">✕</button></div><div class="dr-body" id="dr-body"></div>`;
  $$("[data-t]", box).forEach((b) => b.onclick = () => { S.drawer = b.dataset.t; localStorage.setItem("lab.drawer", S.drawer); drawDrawer(); drawCtx(); });
  $(".dr-x", box).onclick = () => toggleDrawer(S.drawer);
  const body = $("#dr-body", box);
  if (S.drawer === "notes") {
    const s = S.sess?.session;
    notesPanel(body, "script", { key: s ? (s.kind === "story" || s.kind === "drill" ? "mission-" + s.ref : s.kind) : "general" });
  } else {
    mentor = mentorPanel(body, "script", () => ({ screen: S.page, job: S.jobKey, code: S.editor && S.page === "work" ? S.editor.getValue() : "", selection: S.editor?.getSelection() || String(getSelection() || "") }),
      { name: "Devi (Automation Lead)", greeting: "Hi, I'm Devi. Stuck on a script or an error message? Paste it or just ask - I'll explain what's going on and point you to the next step.",
        quick: ["What does this error mean?", "Why doesn't my output match?", "Explain my code line by line", "What's the next small step?"] });
  }
}

export function mentorAsk(q) {
  if (!S.drawerOpen || S.drawer !== "mentor") toggleDrawer("mentor");
  setTimeout(() => mentor?.ask(q), 350);
}

// ------------------------------------------------------------------ Lab Home
async function drawHome(el) {
  const h = await lab("hub");
  S.hub = h;
  const s = h.session;
  const T = h.tools;
  const nextLim = h.rank.next;
  const missing = ["bash", "powershell"].filter((l) => !T[l].ok);
  el.innerHTML = `<div class="pad lab-home">
    <div class="lh-head"><div><h1>⌨️ Script Lab</h1><div class="muted">Python, Bash and PowerShell for real security jobs. Every answer is checked by running your script.</div></div>
      <div class="lh-rank"><b>${esc(h.rank.name)}</b><div class="muted">${h.xp} XP${nextLim ? ` · next rank at ${nextLim}` : ""}</div>
        <span class="bar"><i style="width:${nextLim ? Math.min(100, Math.round(100 * h.xp / nextLim)) : 100}%"></i></span></div></div>
    ${missing.length ? `<div class="warnbox">⚠ ${missing.map((l) => esc(T[l].why || LANGS[l] + " not found")).join(" ")} <a href="#" id="lh-set">Lab settings</a></div>` : ""}
    ${s ? `<div class="lh-resume"><span>▶ In progress: <b>${esc(s.title)}</b>${h.paused ? ` <span class="muted small">(paused: ${esc(h.paused)})</span>` : ""}</span><button class="primary" id="lh-resume">Continue</button></div>` : ""}
    <div class="lh-lang">Your main language: ${Object.entries(LANGS).map(([k, v]) => `<button class="chip ${h.lang === k ? "on" : ""}" data-lang="${k}" ${T[k].ok ? "" : "disabled title='Not found on this PC'"}>${v}</button>`).join("")}
      <span class="muted small">Story tasks start in this language - you can switch on any task.</span></div>
    <div class="lh-grid">
      <div class="lh-card story"><h2>📖 Story</h2><p class="muted">Copperline Energy's Security Automation team. Eight chapters from "print the first lines" to finding a beacon. No timers; every task has a step-by-step guide. <b>🔁</b> next to a mission = <b>Drill</b>: that mission's skills on repeat, with fresh data every rep.</p>
        <div class="chapters">${h.chapters.map((c) => `<details class="chap" ${c.missions.some((m) => m.status === "open") ? "open" : ""}>
          <summary><b>Chapter ${c.n}: ${esc(c.title)}</b> <span class="muted">${c.missions.filter((m) => m.status === "done").length}/${c.missions.length}</span>${c.complete ? " ✅" : ""}</summary>
          <div class="muted small cblurb">${esc(c.blurb)}</div>
          <div class="missions">${c.missions.map((m) => `<div class="mis-row"><button class="mis ${m.status}" data-mid="${m.id}" ${m.status === "locked" ? "disabled" : ""}>
            <span class="mid">${m.id}</span><span class="mt">${esc(m.title)}</span><span class="ms">${m.status === "done" ? stars(m.stars) : m.status === "open" ? "▶ Start" : "🔒"}</span></button>${m.practice && m.status !== "locked"
            ? `<button class="mis-pr ${m.drill ? "lv" + m.drill.level : ""}" data-pr="${m.id}" title="Drill this mission: its skills on repeat, fresh data every time${m.drill ? ` (drill level: ${esc(m.drill.name)}, ${m.drill.reps} reps)` : ""}">🔁${m.drill ? `<i>${m.drill.level}</i>` : ""}</button>` : ""}</div>`).join("")}</div></details>`).join("")}</div></div>
      <div class="lh-side">
        <div class="lh-card free"><h2>🌐 Free Roam</h2><p class="muted">Endless scripting jobs that adapt to you: solve cleanly and they get harder, struggle and they ease off. No timers.</p>
          <div class="kpis small"><div class="kpi"><b>${h.free.rating}</b><span>Level · ${esc(h.free.level)}</span></div><div class="kpi"><b>${h.free.solved}</b><span>Solved</span></div>
            <div class="kpi"><b>${h.free.best_streak}</b><span>Best streak</span></div></div>
          <div class="row wrap">Languages: ${Object.entries(LANGS).map(([k, v]) => `<label class="check inline"><input type="checkbox" class="fr-lang" value="${k}" ${k === h.lang ? "checked" : ""} ${T[k].ok ? "" : "disabled"}> ${v}</label>`).join("")}</div>
          <button class="primary" id="lh-free">${s?.kind === "free" ? "Continue" : "Start Free Roam"}</button></div>
        <div class="lh-card chal"><h2>⏱ Challenge</h2><p class="muted">The only place with a clock - and no hints. Solve a set of tasks before time runs out. B or better unlocks the next tier.</p>
          <div class="row">Language: <select id="ch-lang">${Object.entries(LANGS).map(([k, v]) => `<option value="${k}" ${k === h.lang ? "selected" : ""} ${T[k].ok ? "" : "disabled"}>${v}</option>`).join("")}</select></div>
          <div class="tiers">${h.challenge.tiers.map((t) => {
            const best = h.challenge.best[String(t.n)];
            const locked = t.n > h.challenge.unlocked;
            return `<button class="tier ${locked ? "locked" : ""}" data-tier="${t.n}" ${locked ? "disabled" : ""} title="${t.jobs} tasks · ${t.minutes} min · levels ${t.levels[0]}-${t.levels[1]}">
              <b>${t.n}</b><span>${esc(t.name)}</span><i>${locked ? "🔒" : best ? best.grade + " · " + best.score : "-"}</i></button>`;
          }).join("")}</div></div>
        <div class="lh-card lrn"><h2>🎓 Learn</h2><p class="muted">A 15-lesson course in all three languages, a cheat sheet, and a full step-by-step guide for every one of the ${h.tasks} task types.</p>
          <div class="row wrap"><button id="lh-course">Course</button><button id="lh-guides">Task guides</button><button id="lh-play">Playground</button></div></div>
      </div></div></div>`;
  $("#lh-set", el)?.addEventListener("click", (e) => { e.preventDefault(); go("settings"); });
  $("#lh-resume", el)?.addEventListener("click", () => go("work"));
  $$("[data-lang]", el).forEach((b) => b.onclick = async () => { await lab("tools_set", { lang: b.dataset.lang }); drawHome(el); });
  $$("[data-pr]", el).forEach((b) => b.onclick = () => startDrill(b.dataset.pr));
  $$(".mis", el).forEach((b) => b.onclick = () => b.classList.contains("done") ? doneMission("script", b.dataset.mid, b.querySelector("b, .mt, .t")?.textContent || b.textContent.trim().split("\n")[0], () => startMission(b.dataset.mid)) : startMission(b.dataset.mid));
  $("#lh-free", el).onclick = async () => {
    if (s?.kind === "free") return go("work");
    if (s && !(await confirmBox(`Leave "${s.title}" and start Free Roam?`, "Start"))) return;
    const langs = $$(".fr-lang:checked", el).map((x) => x.value);
    if (!langs.length) return toast("Free Roam", "Tick at least one language.", "warn");
    await lab("free_start", { langs });
    await sessionChanged();
    go("work");
  };
  $$(".tier", el).forEach((b) => b.onclick = async () => {
    const t = h.challenge.tiers[b.dataset.tier - 1];
    if (s && !(await confirmBox(`Leave "${s.title}" and start a Challenge?`, "Start"))) return;
    if (!(await confirmBox(`${t.name}: ${t.jobs} tasks in ${t.minutes} minutes, in ${LANGS[$("#ch-lang", el).value]}. No hints. Ready?`, "Go!"))) return;
    await lab("challenge_start", { tier: t.n, lang: $("#ch-lang", el).value });
    S.clockEnd = null;
    await sessionChanged();
    go("work");
  });
  $("#lh-course", el).onclick = () => go("course");
  $("#lh-guides", el).onclick = () => go("guides");
  $("#lh-play", el).onclick = () => go("playground");
}

export async function startMission(mid) {
  const s = S.sess?.session;
  if (s && !(await confirmBox(`Leave "${s.title}" and start mission ${mid}?`, "Start"))) return;
  const r = await lab("story_start", { id: mid });
  await sessionChanged();
  const m = r.mission;
  const b = modal(`<div class="brief"><div class="muted">Chapter ${m.chapter} · Mission ${m.id}</div><h2>${esc(m.title)}</h2>
    <div class="brief-from">💬 ${esc(m.who)}</div><p>${esc(m.brief)}</p>
    <div class="label">Objectives</div><ol>${r.jobs.map((j) => `<li>${j.type === "quiz" ? "❓ Quick question" : j.type === "fix" ? "🔧 " + esc(j.title) : "✍️ " + esc(j.title)}</li>`).join("")}</ol>
    ${m.learn.length ? `<div class="muted small">Related lessons: ${m.learn.map((l) => esc(l.title)).join(", ")} (Learn ▸ Course)</div>` : ""}
    <div class="row end"><button class="primary" id="br-go">Start</button></div></div>`);
  $("#br-go", b).onclick = () => { closeModal(); go("work"); };
}

export async function startDrill(mid) {
  const s = S.sess?.session;
  const h = S.hub || await lab("hub");
  const T = h.tools;
  const m = h.chapters.flatMap((c) => c.missions).find((x) => x.id === mid);
  const pausing = s?.kind === "story";
  const warn = !s ? "" : pausing ? `<div class="fixnote">⏸ Your mission <b>${esc(s.title)}</b> is paused, not lost. "↩ Back to the mission" (top right) returns you to it exactly where you left off.</div>`
    : s.kind === "challenge" ? `<div class="warnbox">A Challenge is running - finish it first.</div>`
    : (s.kind === "drill" || s.kind === "practice") && S.sess?.paused ? `<div class="fixnote">⏸ <b>${esc(S.sess.drill.paused)}</b> stays paused.</div>`
    : `<div class="warnbox">This ends <b>${esc(s.title)}</b>${s.kind === "free" ? " (your Free Roam level is kept)" : ""}.</div>`;
  const b = modal(`<div class="brief"><div class="muted">Drill · Mission ${esc(mid)}</div><h2>🔁 ${esc(m?.title || "")}</h2>
    <p>A <b>Drill</b> repeats this mission's skills as many times as you like. Every rep is the <b>same idea with new data and new numbers</b>, so you practice the method, not a memorized answer.</p>
    <div class="label">How the reps get harder</div>
    <ol class="small drill-ladder"><li><b>Worked example</b> - study a solved version with different numbers, then write yours.</li>
      <li><b>Fill the gaps</b> - the answer with its key lines (or words) blanked out.</li>
      <li><b>Fix the bug</b> - a script that's almost right.</li>
      <li><b>Write it</b> - from a blank editor, hints allowed.</li>
      <li><b>From memory</b> - blank editor, no hints.</li></ol>
    <p class="small muted">Two clean reps in a row (no hints, no answer, at most 2 submits) move you up a step. Showing the answer moves you back one. Your drill level is kept per mission. A drill never changes your stars, Free Roam level or Challenge tiers - it only adds a little XP.${m?.drill ? ` You're at <b>${esc(m.drill.name)}</b> after ${m.drill.reps} reps.` : ""}</p>
    <div class="row wrap">Languages: ${Object.entries(LANGS).map(([k, v]) => `<label class="check inline"><input type="checkbox" class="pr-lang" value="${k}" ${k === h.lang ? "checked" : ""} ${T[k].ok ? "" : "disabled"}> ${v}</label>`).join("")}
      <span class="muted small">Tick more than one to mix them.</span></div>
    ${warn}
    <div class="row end"><button class="ghost" id="pr-no">Cancel</button><button class="primary" id="pr-go" ${s?.kind === "challenge" ? "disabled" : ""}>Start the drill</button></div></div>`);
  $("#pr-no", b).onclick = closeModal;
  $("#pr-go", b).onclick = async () => {
    const langs = $$(".pr-lang:checked", b).map((x) => x.value);
    if (!langs.length) return toast("Drill", "Tick at least one language.", "warn");
    try { await lab("drill_start", { id: mid, langs }); } catch (e) { return toast("Drill", e.message, "bad"); }
    closeModal();
    await sessionChanged();
    go("work");
  };
}

// ------------------------------------------------------------------ Lab settings
async function drawSettings(el, arg) {
  const t = await lab("tools", { test: !!arg?.test });
  const A = t.available;
  const row = (k, label) => `<tr><td>${label}</td><td>${A[k].ok ? `<span class="tag ok">ready</span> <span class="mono small">${esc(A[k].path)}</span>` : `<span class="tag bad">not available</span> <span class="small muted">${esc(A[k].why || "")}</span>`}</td></tr>`;
  el.innerHTML = `<div class="pad settings-lab"><h1>⚙️ Lab settings</h1><p class="muted">These settings belong to Script Lab only.</p>
    <section><h2>Languages on this PC</h2><table class="tbl">${row("python", "Python")}${row("bash", "Bash (Git Bash)")}${row("powershell", "PowerShell")}</table>
      <p class="small muted">Bash uses Git Bash (part of Git for Windows) - never WSL. If it's installed somewhere unusual, set the path below.</p>
      <label>Git Bash path (optional) <input id="st-bash" value="${esc(t.tools.bash_path)}" placeholder="${esc(t.found.bash || "C:\\Program Files\\Git\\bin\\bash.exe")}"></label>
      <label>PowerShell path (optional) <input id="st-ps" value="${esc(t.tools.powershell_path)}" placeholder="${esc(t.found.powershell || "powershell.exe")}"></label></section>
    <section><h2>Kali (optional)</h2><p class="small muted">With Kali set up you can tick "Run on Kali" in the Workbench and your script runs on your Kali VM over SSH (it needs to be powered on).</p>
      <table class="tbl">${row("kali", "Bash on Kali")}${row("kali_py", "Python on Kali")}${row("kali_ps", "PowerShell on Kali")}</table>
      <label>Kali IP or host name <input id="st-kh" value="${esc(t.tools.kali_host)}" placeholder="e.g. 192.168.150.128"></label>
      <label>User <input id="st-ku" value="${esc(t.tools.kali_user)}" placeholder="kali"></label>
      <label>SSH key file <input id="st-kk" value="${esc(t.tools.kali_key)}" placeholder="~/.ssh/nightshift_kali"></label>
      <div class="small ${t.kali.key_exists ? "good" : "muted"}">Key file ${t.kali.key_exists ? "found" : "not found"}: <span class="mono">${esc(t.kali.key)}</span></div>
      <div class="row">${t.night_shift ? `<button id="st-ns">Copy the Kali settings from Night Shift</button>` : ""}<button id="st-test">Test the connection</button></div></section>
    <section><h2>Editor</h2>
      <label>Font size <input type="number" id="st-font" min="10" max="24" value="${t.editor.font}" style="width:80px"></label>
      <label>Indent <select id="st-tab"><option value="4" ${t.editor.tab === 4 ? "selected" : ""}>4 spaces</option><option value="2" ${t.editor.tab === 2 ? "selected" : ""}>2 spaces</option></select></label></section>
    <div class="row"><button class="primary" id="st-save">Save</button></div></div>`;
  const vals = () => ({ bash_path: $("#st-bash", el).value, powershell_path: $("#st-ps", el).value, kali_host: $("#st-kh", el).value, kali_user: $("#st-ku", el).value,
    kali_key: $("#st-kk", el).value, editor: { font: +$("#st-font", el).value, tab: +$("#st-tab", el).value } });
  $("#st-save", el).onclick = async () => { const r = await lab("tools_set", vals()); S.prefs = r.editor; toast("Saved", "Lab settings saved.", "good"); drawSettings(el); };
  $("#st-test", el).onclick = async () => { await lab("tools_set", { ...vals(), test: true }); toast("Kali", "Tested - see the status above.", ""); drawSettings(el); };
  $("#st-ns", el)?.addEventListener("click", async () => {
    try { await lab("tools_import"); toast("Kali", "Copied from Night Shift.", "good"); } catch (e) { toast("Kali", e.message, "bad"); }
    drawSettings(el);
  });
}

export { nav };
