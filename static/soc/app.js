// SOC Analyst mode - frame, navigation, home hub and the live tick. Mounted by the shell; owns nothing outside #root.
import { $, $$, esc, toast, modal, closeModal, confirmBox, missionBack, doneMission } from "/static/core.js";
import { toolStrip } from "/static/tools.js";
import { S, soc, refreshSession } from "./ctx.js";
import * as siem from "./siem.js";
import * as learn from "./learn.js";
import * as drawer from "./drawer.js";
import * as drills from "./drills.js";
import * as packets from "./pk.js";
import * as hunting from "./th.js";

const NAV = [
  ["", [["home", "🏠", "SOC Home"]]],
  ["SIEM", [["overview", "📈", "Overview"], ["incidents", "🚨", "Incident Review"], ["search", "🔎", "Search"], ["cases", "🗂️", "Investigations"],
            ["intel", "🛰️", "Threat Intel"], ["calendar", "📅", "Change Calendar"]]],
  ["Reference", [["assets", "🖥️", "Assets & Identities"], ["detections", "📐", "Detections"], ["decoder", "🧩", "Decoder"],
                 ["playbooks", "📒", "Playbooks"], ["learn", "🎓", "Learn"]]],
  ["Add-ons", [["pk", "🦈", "Packet Lab"], ["th", "🛰️", "Intel & Hunting"]]],
  ["Challenge", [["drills", "🔥", "Incident Drills"]]],
];
const NEEDS_SESSION = new Set(["overview", "incidents", "search", "cases", "intel", "calendar"]);
const PAGES = { home: drawHome, ...siem.PAGES, ...learn.PAGES, drills: drills.draw, ...packets.PAGES, ...hunting.PAGES };

let link = null;
let tickTimer = null, clockTimer = null;

export async function mount(root, shellLink) {
  link = shellLink;
  if (!document.getElementById("css-soc")) {
    const l = document.createElement("link");
    l.id = "css-soc"; l.rel = "stylesheet"; l.href = "/static/soc/soc.css";
    document.head.appendChild(l);
    await new Promise((r) => { l.onload = r; l.onerror = r; });
  }
  S.root = root;
  S.go = go;
  root.innerHTML = `<div class="soc ${S.drawerOpen ? "" : "no-drawer"}">
    <aside class="soc-nav">${NAV.map(([sec, items]) => `${sec ? `<div class="nav-sec">${sec}</div>` : ""}${items.map(([id, ic, label]) =>
      `<button class="nav-it" data-p="${id}"><span class="ni">${ic}</span><span>${label}</span><span class="nb" id="nb-${id}"></span></button>`).join("")}`).join("")}
      <div class="nav-foot"><div class="brand-soc">KESTREL<span>SOC</span></div><div class="muted small">Kestrel Logistics · Security Operations</div></div></aside>
    <section class="soc-main">
      <div class="soc-ctx" id="soc-ctx"></div>
      <div class="soc-page" id="soc-page"></div>
    </section>
    <aside class="soc-drawer" id="soc-drawer"></aside></div>`;
  $$(".nav-it", root).forEach((b) => b.onclick = () => go(b.dataset.p));
  await refreshSession();
  drawer.init($("#soc-drawer", root));
  drawCtx();
  go(S.sess?.session ? (S.page === "home" ? "incidents" : S.page) : "home", S.arg);
  tickTimer = setInterval(tick, 12000);
  clockTimer = setInterval(clock, 1000);
}

export function unmount() {
  clearInterval(tickTimer);
  clearInterval(clockTimer);
  drawer.unmount();
  document.getElementById("css-soc")?.remove();
  document.getElementById("css-pk")?.remove();
  document.getElementById("css-th")?.remove();
}

export async function go(page, arg = null) {
  if (!PAGES[page]) page = "home";
  if (NEEDS_SESSION.has(page) && !S.sess?.session) {
    toast("Nothing running", "Start a story mission, a Free Roam shift or a Challenge first.", "warn");
    page = "home";
  }
  S.page = page;
  S.arg = arg;
  document.body.dataset.help = "soc-" + page;          // ❓ Help opens this page's manual chapter
  $$(".soc-nav .nav-it", S.root).forEach((b) => b.classList.toggle("on", b.dataset.p === page));
  $$(".soc-nav .nav-it", S.root).forEach((b) => b.classList.toggle("dim", NEEDS_SESSION.has(b.dataset.p) && !S.sess?.session));
  const el = $("#soc-page", S.root);
  el.scrollTop = 0;
  el.innerHTML = `<div class="loading">Loading…</div>`;
  try {
    await PAGES[page](el, arg);
  } catch (e) {
    console.error(e);
    el.innerHTML = `<div class="pad"><h2>Something went wrong</h2><p class="bad">${esc(e.message)}</p></div>`;
  }
  const SIEM = new Set(["overview", "incidents", "search", "cases", "intel", "calendar", "assets", "detections"]);
  if (page !== "th" && page !== "pk") toolStrip(el, SIEM.has(page) ? "splunk" : { decoder: "cyberchef", pk: "wireshark", drills: "edr" }[page] || null, SIEM.has(page) ? page : null);
  const LEARN_PAGES = new Set(["learn", "playbooks", "decoder", "detections"]);
  if (!LEARN_PAGES.has(page) && page !== "home") S.lastWork = page;
  const _s = S.sess?.session;
  missionBack(el, _s && LEARN_PAGES.has(page) ? (_s.kind === "story" ? "Back to the mission" : "Back to work") : null, () => go(S.lastWork || "incidents"));
}

export function drawCtx() {
  const box = $("#soc-ctx", S.root);
  if (!box) return;
  const s = S.sess?.session;
  const kindLabel = { story: "STORY", free: "FREE ROAM", challenge: "CHALLENGE" };
  box.innerHTML = `${s ? `<span class="ctx-kind k-${s.kind}">${kindLabel[s.kind] || s.kind}</span><b class="ctx-title">${esc(s.title)}</b>
      <span class="ctx-time" id="ctx-time" title="Simulated time (UTC)">🕒 ${esc(s.now_str)} UTC${s.live ? " · live" : ""}</span>
      ${s.kind === "challenge" ? `<span class="ctx-clock" id="ctx-clock"></span>` : ""}`
    : `<span class="muted">No mission or shift running - pick one on SOC Home.</span>`}
    <span class="grow"></span>
    <button class="mini ghost ${S.drawerOpen && S.drawer === "mission" ? "on" : ""}" data-d="mission">🎯 ${s?.kind === "story" ? "Mission" : s?.kind === "challenge" ? "Clock" : "Shift"}</button>
    <button class="mini ghost ${S.drawerOpen && S.drawer === "mentor" ? "on" : ""}" data-d="mentor">🧑‍🏫 Mentor</button>
    <button class="mini ghost ${S.drawerOpen && S.drawer === "notes" ? "on" : ""}" data-d="notes">🗒️ Notes</button>
    ${s ? `<button class="mini danger ghost" id="ctx-leave">${s.kind === "challenge" ? "Finish run" : s.kind === "free" ? "End shift" : "Leave mission"}</button>` : ""}`;
  $$("[data-d]", box).forEach((b) => b.onclick = () => drawer.toggle(b.dataset.d));
  const lv = $("#ctx-leave", box);
  if (lv) lv.onclick = leave;
}

async function leave() {
  const s = S.sess?.session;
  const msg = s.kind === "story" ? "Leave this mission? Your answers in it will be lost (you can restart it any time)."
    : s.kind === "challenge" ? "Finish this run now? Untriaged alerts count as missed." : "End this Free Roam shift? Your level and stats are kept.";
  if (!(await confirmBox(msg, s.kind === "challenge" ? "Finish" : "Leave"))) return;
  const r = await soc("leave");
  await refreshSession();
  drawCtx();
  drawer.refresh();
  badge();
  if (r.result) drills.challengeResult(r.result);
  go("home");
}

async function tick() {
  const s = S.sess?.session;
  if (!s || !s.live) return;
  try {
    const r = await soc("tick");
    if (r.challenge_over) {
      await refreshSession();
      drawCtx();
      drawer.refresh();
      badge();
      drills.challengeResult(r.challenge_over);
      go("home");
      return;
    }
    if (r.clock) S.clock = { ...r.clock, at: Date.now() };
    for (const a of r.new || []) {
      toast(`🚨 New alert ${a.id}`, `${a.title} (${a.severity})`, a.severity === "critical" || a.severity === "high" ? "bad" : "warn");
    }
    if (r.new?.length) {
      badge();
      if (S.page === "incidents") siem.PAGES.incidents($("#soc-page", S.root), { keep: true });
    }
  } catch (e) { /* ignore */ }
}

function clock() {
  const s = S.sess?.session;
  if (!s) return;
  if (s.live) {
    const t = $("#ctx-time", S.root);
    if (t) t.textContent = "🕒 " + new Date().toISOString().slice(0, 19).replace("T", " ") + " UTC · live";
  }
  if (s.kind === "challenge" && S.clock) {
    const left = Math.max(0, S.clock.remaining - Math.round((Date.now() - S.clock.at) / 1000));
    const c = $("#ctx-clock", S.root);
    if (c) { c.textContent = `⏱ ${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")} left`; c.classList.toggle("bad", left < 60); }
    drawer.clockTick(left);
  }
}

export async function badge() {
  const nb = $("#nb-incidents", S.root);
  if (!nb) return;
  if (!S.sess?.session) { nb.textContent = ""; return; }
  try {
    const r = await soc("alerts");
    const open = r.alerts.filter((a) => !a.triaged).length;
    nb.textContent = open || "";
  } catch (e) { nb.textContent = ""; }
}

export async function sessionChanged() {
  await refreshSession();
  drawCtx();
  drawer.refresh();
  badge();
  if (S.sess?.session?.kind === "challenge") {
    const r = await soc("tick");
    if (r.clock) S.clock = { ...r.clock, at: Date.now() };
  }
}

// ============================================================ SOC Home
async function drawHome(el) {
  const h = await soc("hub");
  S.hub = h;
  const s = h.session;
  const nextLim = h.rank.next;
  el.innerHTML = `<div class="pad soc-home">
    <div class="sh-head"><div><h1>🛡️ SOC Analyst</h1><div class="muted">Tier 1 analyst at Kestrel Logistics. Monitor, triage, investigate, escalate.</div></div>
      <div class="sh-rank"><b>${esc(h.rank.name)}</b><div class="muted">${h.xp} XP${nextLim ? ` · next rank at ${nextLim}` : ""}</div>
        <span class="bar"><i style="width:${nextLim ? Math.min(100, Math.round(100 * h.xp / nextLim)) : 100}%"></i></span></div></div>
    ${s ? `<div class="sh-resume"><span>▶ In progress: <b>${esc(s.title)}</b></span><button class="primary" id="sh-resume">Continue</button></div>` : ""}
    <div class="sh-grid">
      <div class="sh-card story"><h2>📖 Story</h2><p class="muted">Eight chapters from "what is a SIEM" to running a shift. No timers. Every mission has a full step-by-step guide.</p>
        <div class="chapters">${h.chapters.map((c) => `<details class="chap" ${c.missions.some((m) => m.status === "open") ? "open" : ""}>
          <summary><b>Chapter ${c.n}: ${esc(c.title)}</b> <span class="muted">${c.missions.filter((m) => m.status === "done").length}/${c.missions.length}</span>${c.complete ? " ✅" : ""}</summary>
          <div class="muted small cblurb">${esc(c.blurb)}</div>
          <div class="missions">${c.missions.map((m) => `<button class="mis ${m.status}" data-mid="${m.id}" ${m.status === "locked" ? "disabled" : ""}>
            <span class="mid">${m.id}</span><span class="mt">${esc(m.title)}</span>
            <span class="ms">${m.status === "done" ? "★".repeat(m.stars) + "☆".repeat(3 - m.stars) : m.status === "open" ? "▶ Start" : "🔒"}</span></button>`).join("")}</div></details>`).join("")}</div></div>
      <div class="sh-side">
        <div class="sh-card free"><h2>🌐 Free Roam</h2><p class="muted">An endless live shift: constant normal noise with real alerts mixed in. No timers. It adapts to how you're doing.</p>
          <div class="kpis small"><div class="kpi"><b>${h.free.rating}</b><span>Level (${esc(h.free.level)})</span></div><div class="kpi"><b>${h.free.triaged}</b><span>Alerts triaged</span></div>
            <div class="kpi"><b>${h.free.triaged ? Math.round(100 * h.free.correct / h.free.triaged) : 0}%</b><span>Correct</span></div></div>
          <button class="primary" id="sh-free">${s?.kind === "free" ? "Continue shift" : "Start a shift"}</button></div>
        <div class="sh-card chal"><h2>⏱ Challenge</h2><p class="muted">The only place with pressure. Timed rush shifts with SLA clocks, Beginner to Expert. Get a B to unlock the next tier.</p>
          <div class="tiers">${h.challenge.tiers.map((t) => {
            const best = h.challenge.best[String(t.n)];
            const locked = t.n > h.challenge.unlocked;
            return `<button class="tier ${locked ? "locked" : ""}" data-tier="${t.n}" ${locked ? "disabled" : ""} title="${t.minutes} min · ${t.alerts} alerts">
              <b>${t.n}</b><span>${esc(t.name)}</span><i>${locked ? "🔒" : best ? best.grade + " · " + best.score : "-"}</i></button>`;
          }).join("")}</div>
          <button id="sh-drills">🔥 Incident Drills (contain a live attack)</button></div>
        <div class="sh-card lrn"><h2>🎓 Learn</h2><p class="muted">SIEM & search course, SOC fundamentals, log sources, playbooks with runbooks, and the guide for every mission.</p>
          <div class="row wrap"><button id="sh-learn">Open Learn</button><button id="sh-pb">Playbooks</button></div></div>
      </div></div></div>`;
  const resume = $("#sh-resume", el);
  if (resume) resume.onclick = () => go(s.kind === "story" ? "incidents" : "incidents");
  $$(".mis", el).forEach((b) => b.onclick = () => b.classList.contains("done") ? doneMission("soc", b.dataset.mid, b.querySelector("b, .mt, .t")?.textContent || b.textContent.trim().split("\n")[0], () => startMission(b.dataset.mid)) : startMission(b.dataset.mid));
  $("#sh-free", el).onclick = async () => {
    if (s?.kind === "free") return go("incidents");
    if (s && !(await confirmBox(`Leave "${s.title}" and start a Free Roam shift?`, "Start shift"))) return;
    await soc("free_start");
    await sessionChanged();
    toast("Free Roam", "Shift started. Alerts will arrive at a relaxed pace - take your time.", "good");
    go("incidents");
  };
  $$(".tier", el).forEach((b) => b.onclick = async () => {
    if (s && !(await confirmBox(`Leave "${s.title}" and start a timed Challenge?`, "Start"))) return;
    const t = h.challenge.tiers[b.dataset.tier - 1];
    if (!(await confirmBox(`Rush shift - ${t.name}: ${t.minutes} minutes, about ${t.alerts} alerts, SLA clocks on every alert. Ready?`, "Go!"))) return;
    await soc("challenge_start", { tier: +b.dataset.tier });
    await sessionChanged();
    go("incidents");
  });
  $("#sh-drills", el).onclick = () => go("drills");
  $("#sh-learn", el).onclick = () => go("learn");
  $("#sh-pb", el).onclick = () => go("playbooks");
}

export async function startMission(mid) {
  const s = S.sess?.session;
  if (s && !(await confirmBox(`Leave "${s.title}" and start mission ${mid}?`, "Start"))) return;
  await soc("story_start", { id: mid });
  await sessionChanged();
  const m = S.sess.mission;
  const b = modal(`<div class="brief"><div class="muted">Chapter ${m.chapter} · Mission ${m.id}</div><h2>${esc(m.title)}</h2>
    <div class="brief-from">📨 From Maya Torres, SOC Lead</div><p>${esc(m.brief)}</p>
    <div class="label">What you'll learn</div><ul>${m.learn.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
    <p class="muted">Your objectives are in the 🎯 Mission panel on the right. Each has a 💡 Hint that walks you through it step by step - no timer, take your time.</p>
    <div class="row end"><button class="primary" id="br-go">Start</button></div></div>`);
  $("#br-go", b).onclick = () => { closeModal(); drawer.show("mission"); go(m.objectives.some((o) => o.type === "triage") ? "incidents" : "search"); };
}
