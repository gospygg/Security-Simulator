// Incident Response mode - tabletop exercises: a war room with injects, one-shot decisions, incident metrics, a systems board,
// the incident log and an after-action report at the end. Owns nothing outside #root.
import { $, $$, esc, toast, modal, closeModal, confirmBox, md, mentorPanel, notesPanel, modeApi, missionBack, doneMission } from "/static/core.js";
import { toolStrip } from "/static/tools.js";

const ir = modeApi("ir");
const S = { page: "home", view: null, root: null, drawer: localStorage.getItem("ir.drawer") || "mentor", drawerOpen: localStorage.getItem("ir.drawerOpen") !== "0",
  outcome: null, pick: null, timers: [], lesson: null, drill: null, aar: null };
const NAV = [["home", "🏠", "Home"], ["room", "🚨", "War Room"], ["reports", "📄", "Reports"], ["learn", "🎓", "Learn"], ["drills", "🔥", "Drills"]];
const GRADE = { 2: ["best", "✅ Best practice"], 1: ["ok", "⚠ Acceptable"], 0: ["poor", "❌ Harmful"] };
const STATE = { ok: "OK", suspect: "Suspect", compromised: "Compromised", contained: "Contained", isolated: "Isolated", offline: "Offline", restored: "Restored" };

export async function mount(root) {
  if (!document.getElementById("css-ir")) {
    const l = document.createElement("link");
    l.id = "css-ir"; l.rel = "stylesheet"; l.href = "/static/ir/ir.css";
    document.head.appendChild(l);
    await new Promise((r) => { l.onload = r; l.onerror = r; });
  }
  S.root = root;
  root.innerHTML = `<div class="ir ${S.drawerOpen ? "" : "no-drawer"}">
    <aside class="ir-nav"><div class="ir-brand">🚨 <b>Incident Response</b><span>Kestrel Logistics<br>Incident Response Team</span></div>
      ${NAV.map(([id, ic, l]) => `<button class="nav-it" data-p="${id}"><span class="ni">${ic}</span><span>${l}</span></button>`).join("")}
      <div class="nav-foot small muted">Contain. Preserve. Communicate. Write it all down.</div></aside>
    <section class="ir-main"><div class="ir-ctx" id="ir-ctx"></div><div class="ir-page" id="ir-page"></div></section>
    <aside class="ir-drawer" id="ir-drawer"></aside></div>`;
  $$(".ir-nav .nav-it", root).forEach((b) => b.onclick = () => go(b.dataset.p));
  S.view = await ir("view");
  if (S.view.ended) showResult(S.view.ended);
  drawCtx();
  drawDrawer();
  go(S.view.session ? "room" : "home");
}

export function unmount() {
  stopTimers();
  document.getElementById("css-ir")?.remove();
  S.root = null;
}

function stopTimers() { S.timers.forEach(clearInterval); S.timers = []; }

async function go(page) {
  if (page === "room" && !S.view?.session) { toast("Nothing running", "Start an exercise from Home first.", "warn"); page = "home"; }
  S.page = page;
  document.body.dataset.help = "ir-" + page;          // ❓ Help opens this page's manual chapter
  stopTimers();
  $$(".ir-nav .nav-it", S.root).forEach((b) => b.classList.toggle("on", b.dataset.p === page));
  $$(".ir-nav .nav-it", S.root).forEach((b) => b.classList.toggle("dim", b.dataset.p === "room" && !S.view?.session));
  const el = $("#ir-page", S.root);
  el.innerHTML = `<div class="loading">Loading…</div>`;
  try {
    await ({ home: drawHome, room: drawRoom, reports: drawReports, learn: drawLearn, drills: drawDrills }[page])(el);
  } catch (e) {
    console.error(e);
    el.innerHTML = `<div class="pad"><p class="bad">${esc(e.message)}</p></div>`;
  }
  drawCtx();
  const LEARN_PAGES = new Set(["learn", "drills"]);
  if (!LEARN_PAGES.has(page) && page !== "home") S.lastWork = page;
  toolStrip(el, page === "room" ? "tabletop" : null);
  const _s = S.view?.session;
  missionBack(el, _s && LEARN_PAGES.has(page) ? (_s.kind === "story" ? "Back to the mission" : "Back to work") : null, () => go("room"));
}

function drawCtx() {
  const el = $("#ir-ctx", S.root);
  if (!el) return;
  const s = S.view?.session;
  el.innerHTML = s ? `<span class="ctx-kind k-${s.kind}">${s.kind.toUpperCase()}</span><b>${esc(s.title)}</b>
      <span class="muted small">${S.view.summary.done}/${S.view.summary.all} injects · ${S.view.summary.earned} pts</span><span class="grow"></span>
      ${S.page !== "room" ? `<button class="primary mini" id="ctx-room">Back to the war room</button>` : ""}
      <button class="ghost mini" id="ctx-dr">${S.drawerOpen ? "Hide" : "Show"} mentor & notes</button>`
    : `<span class="muted">No exercise running - pick one on Home.</span><span class="grow"></span><button class="ghost mini" id="ctx-dr">${S.drawerOpen ? "Hide" : "Show"} mentor & notes</button>`;
  $("#ctx-room", el)?.addEventListener("click", () => go("room"));
  $("#ctx-dr", el).onclick = () => {
    S.drawerOpen = !S.drawerOpen;
    localStorage.setItem("ir.drawerOpen", S.drawerOpen ? "1" : "0");
    $(".ir", S.root).classList.toggle("no-drawer", !S.drawerOpen);
    drawDrawer(); drawCtx();
  };
}

function drawDrawer() {
  const box = $("#ir-drawer", S.root);
  if (!box || !S.drawerOpen) return;
  const s = S.view?.session;
  box.innerHTML = `<div class="dr-tabs">${[["mentor", "🧑‍🏫 Mentor"], ["notes", "🗒️ Notes"]].map(([k, l]) => `<button class="${k === S.drawer ? "on" : ""}" data-t="${k}">${l}</button>`).join("")}</div>
    <div class="dr-body" id="ir-dr-body"></div>`;
  $$("[data-t]", box).forEach((b) => b.onclick = () => { S.drawer = b.dataset.t; localStorage.setItem("ir.drawer", S.drawer); drawDrawer(); });
  const body = $("#ir-dr-body", box);
  if (S.drawer === "notes") notesPanel(body, "ir", { key: s ? (s.kind === "story" ? "exercise-" + s.ref : s.kind) : "general" });
  else mentorPanel(body, "ir", () => ({ screen: S.page }),
    { name: "Marcus Bell (Ironbark DFIR)", greeting: "Marcus Bell, Ironbark Response - your DFIR retainer. Talk me through what you're seeing and I'll help you think it through.",
      quick: ["What are the trade-offs here?", "Who should own this decision?", "What would you do first?", "Explain this IR term"] });
}

// =================================================================== HOME
async function drawHome(el) {
  const h = await ir("hub");
  const s = h.session;
  const st = h.stats;
  el.innerHTML = `<div class="pad ir-home">
    <div class="ir-hero"><div><h1>🚨 Incident Response</h1><div class="muted">You lead Kestrel's incident response team. Each tabletop exercise is a breach that unfolds over days - messages land on your desk and
      you decide. Decisions are one-shot, like the real thing. Every exercise ends with an after-action report.</div></div>
      <div class="ir-rank"><b>${esc(h.rank.name)}</b><div class="muted small">${h.xp} XP${h.rank.next ? ` · next rank at ${h.rank.next}` : ""}</div></div></div>
    ${s ? `<div class="ir-resume"><span>▶ Running: <b>${esc(s.title)}</b></span><button class="primary" id="ih-resume">Back to the war room</button></div>` : ""}
    <div class="ir-grid">
      <div class="card"><h2>📖 Story - six exercises</h2><p class="muted">From your first tabletop with the CISO to a four-day ransomware crisis.</p>
        <div class="ex-list">${h.missions.map((m) => `<button class="ex ${m.status}" data-mid="${m.id}" ${m.status === "locked" ? "disabled" : ""}>
          <span class="ex-ic">${m.icon}</span><span class="ex-b"><b>${m.id}. ${esc(m.title)}</b><span class="muted small">${esc(m.blurb)}</span>
          <span class="muted small">${m.days} day${m.days > 1 ? "s" : ""} · ${m.injects} injects</span></span>
          <span class="ex-s">${m.status === "done" ? "★".repeat(m.stars) + "☆".repeat(3 - m.stars) : m.status === "open" ? "▶ Start" : "🔒"}</span></button>`).join("")}</div></div>
      <div class="side">
        <div class="card"><h2>🌐 Free Roam</h2><p class="muted">A random exercise at your level, with new names, systems and option order each time. No timer.</p>
          <div class="kpis"><div class="kpi"><b>${h.free.rating}</b><span>${esc(h.free.level)}</span></div><div class="kpi"><b>${h.free.runs}</b><span>Exercises</span></div>
          <div class="kpi"><b>${h.free.answered ? Math.round(100 * h.free.correct / h.free.answered) : 0}%</b><span>Best calls</span></div></div>
          <button class="primary" id="ih-free">Start an exercise</button></div>
        <div class="card"><h2>⏱ Challenge</h2><p class="muted">The clock is on - for the whole exercise AND each decision. Run out of time on an inject and the incident gets worse. Get a B to unlock the next tier.</p>
          <div class="tiers">${h.chal.tiers.map((t) => {
            const best = h.chal.best[String(t.n)];
            const lock = t.n > h.chal.unlocked;
            return `<button class="ir-tier ${lock ? "locked" : ""}" data-tier="${t.n}" ${lock ? "disabled" : ""}><span class="tl2"><b>${t.n}. ${esc(t.name)}</b>
              <span class="muted small">${esc(t.scen)} · ${t.minutes} min · ${t.per}s per decision${t.hints ? "" : " · no tips"}</span></span>
              <span>${best ? `Best ${best.grade} (${best.pct}%)` : lock ? "🔒" : "▶"}</span></button>`;
          }).join("")}</div></div>
        <div class="card"><h2>📊 Record</h2><div class="kpis">
          <div class="kpi"><b>${st.exercises}</b><span>Exercises</span></div><div class="kpi"><b>${st.best}/${st.injects}</b><span>Best decisions</span></div>
          <div class="kpi"><b>${st.harmful}</b><span>Harmful calls</span></div><div class="kpi"><b>${st.checks_ok}/${st.checks}</b><span>Knowledge checks</span></div>
          <div class="kpi"><b>${st.hints}</b><span>Tips used</span></div><div class="kpi"><b>${st.timeouts}</b><span>Timed out</span></div></div></div>
      </div></div></div>`;
  $("#ih-resume", el)?.addEventListener("click", () => go("room"));
  $$(".ex", el).forEach((b) => b.onclick = () => b.classList.contains("done") ? doneMission("ir", b.dataset.mid, b.querySelector("b, .mt, .t")?.textContent || b.textContent.trim().split("\n")[0], () => start({ kind: "story", id: b.dataset.mid })) : start({ kind: "story", id: b.dataset.mid }));
  $("#ih-free", el).onclick = () => start({ kind: "free" });
  $$(".ir-tier", el).forEach((b) => b.onclick = async () => {
    if (!(await confirmBox(`Start Challenge tier ${b.dataset.tier}? Both clocks start as soon as you read the first briefing.`, "Start"))) return;
    start({ kind: "challenge", tier: +b.dataset.tier });
  });
}

async function start(body) {
  const cur = S.view?.session;
  if (cur) {
    if (cur.kind === "challenge") { toast("Challenge running", "Finish or leave it first.", "warn"); return; }
    if (!(await confirmBox(`Abandon "${cur.title}"? Its progress is lost.`, "Abandon it"))) return;
  }
  try {
    S.view = await ir("start", body);
    S.outcome = null; S.pick = null;
    go("room");
  } catch (e) { toast("Can't start", e.message, "bad"); }
}

// =================================================================== WAR ROOM
async function drawRoom(el) {
  S.view = await ir("view");
  const v = S.view;
  if (!v.session) { if (v.ended) showResult(v.ended); go("home"); return; }
  el.innerHTML = `<div class="room">
    <div class="room-top"><span class="room-ic">${v.session.icon}</span><b>${esc(v.session.title)}</b>
      <div class="days">${v.days.map((d, i) => `<span class="dayt ${i === v.day ? "on" : ""} ${d.done === d.n ? "ok" : ""}">${esc(d.label)} <span class="muted">${d.done}/${d.n}</span></span>`).join("")}</div>
      <span class="grow"></span>${v.inject_clock ? `<span class="iclock" id="ir-iclock" title="Time left for this decision"></span>` : ""}
      ${v.clock ? `<span class="tclock" id="ir-tclock" title="Time left in the exercise"></span>` : ""}
      <span class="muted small">${v.summary.earned}/${v.summary.possible} pts</span>
      ${v.summary.complete ? `<button class="primary" id="ir-fin">Finish - get the report</button>` : ""}<button class="ghost" id="ir-leave">Leave</button></div>
    <div class="room-body">
      <div class="room-feed" id="ir-feed">${v.feed.map((f, i) => feedHtml(f, S.outcome && i === v.feed.length - 1)).join("")}<div id="ir-now"></div></div>
      <aside class="room-side">
        <div class="label">Lifecycle phase</div><div class="phases">${v.phases.map((p) => `<span class="ph ${phaseMatch(p, v.phase) ? "on" : ""}">${esc(p)}</span>`).join("")}</div>
        <div class="label">Incident metrics</div>${v.metrics.map((m) => `<div class="met" title="${esc(m.desc)}"><span>${esc(m.name)}</span>
          <div class="bar"><div class="fill ${m.v < 40 ? "bad" : m.v < 60 ? "warn" : "good"}" style="width:${m.v}%"></div></div><b>${m.v}</b></div>`).join("")}
        ${v.hosts.length ? `<div class="label">Systems board</div><div class="hosts">${v.hosts.map((h) => `<div class="host st-${h.state}"><span class="hn">${esc(h.name)}</span>
          <span class="muted small">${esc(h.role)}</span><span class="hs">${STATE[h.state] || h.state}</span></div>`).join("")}</div>` : ""}
        <div class="label">Incident log</div><div class="ilog">${v.log.length ? v.log.slice().reverse().map((e) => `<div class="le g${e.g}">
          <span class="muted small">${esc(e.day)} ${esc(e.at)}</span> ${esc(e.text)}</div>`).join("") : `<p class="muted small">Your decisions are logged here - they become the timeline in the after-action report.</p>`}</div>
      </aside></div></div>`;
  $("#ir-leave", el).onclick = leave;
  $("#ir-fin", el)?.addEventListener("click", finish);
  drawNow();
  if (v.clock) tick("#ir-tclock", v.clock.remaining, "⏱ ", () => go("room"));
  if (v.show_intro && !S.outcome) showIntro();
  else if (v.inject_clock && !S.outcome) tick("#ir-iclock", v.inject_clock.remaining, "⌛ ", timeUp, true);
}

function timeUp() {
  toast("Out of time", "No decision was made - the incident moves on without you.", "warn");
  setTimeout(() => submit({ timeout: true }), 2500);
}

function phaseMatch(p, cur) { return p === cur || (cur.startsWith("Containment") && p === "Containment") || (cur.startsWith("Eradication") && p === "Eradication & Recovery"); }

function tick(sel, remaining, prefix, onZero, warn = false) {
  const end = Date.now() + remaining * 1000;
  const f = () => {
    const c = document.querySelector(sel);
    if (!c) return;
    const left = Math.max(0, Math.round((end - Date.now()) / 1000));
    c.textContent = `${prefix}${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
    c.classList.toggle("bad", left < (warn ? 20 : 60));
    if (left <= 0) { clearInterval(t); onZero(); }
  };
  const t = setInterval(f, 1000);
  S.timers.push(t);
  f();
}

function showIntro() {
  const v = S.view;
  modal(`<div class="ir-intro"><div class="muted small">${esc(v.session.title)}</div><h1>${esc(v.days[v.day].label)}</h1><p>${esc(v.intro)}</p>
    ${v.mission && v.day === 0 ? `<p class="muted">${esc(v.mission.blurb)}</p>` : ""}
    ${v.inject_clock ? `<p class="warn small">Challenge: once you start, you have ${v.inject_clock.total} seconds for each decision.</p>` : ""}
    <div class="row end"><button class="primary" id="in-go">Begin ${esc(v.days[v.day].label)}</button></div></div>`);
  $("#in-go").onclick = async () => {
    closeModal();
    await ir("seen_day");
    S.view = await ir("view");
    if (S.view.inject_clock) tick("#ir-iclock", S.view.inject_clock.remaining, "⌛ ", timeUp, true);
  };
}

function feedHtml(f, bare = false) {
  if (bare) return `<div class="msg done"><div class="mh"><span class="who">${esc(f.who)}</span><span class="muted small">${esc(f.day)} ${esc(f.at)}</span></div><div class="mt">${esc(f.text)}</div></div>`;
  const g = f.timeout ? ["poor", "⌛ Out of time"] : GRADE[f.g] || ["", ""];
  return `<div class="msg done"><div class="mh"><span class="who">${esc(f.who)}</span><span class="muted small">${esc(f.day)} ${esc(f.at)}</span>
      <span class="gb ${g[0]}">${g[1]}</span><span class="muted small">+${f.pts}</span></div>
    <div class="mt">${esc(f.text)}</div>
    ${f.chosen ? `<div class="you"><b>You:</b> ${esc(f.chosen)}</div><div class="why small">${esc(f.why)}</div>` : ""}
    ${f.explain ? `<div class="why small">${esc(f.explain)}</div>` : ""}
    ${f.best ? `<div class="bestx small"><b>Best answer:</b> ${esc(f.best)}</div>` : ""}</div>`;
}

function drawNow() {
  const box = $("#ir-now");
  if (!box) return;
  const v = S.view;
  if (S.outcome) { box.innerHTML = outcomeHtml(S.outcome); wireOutcome(box); scrollFeed(); return; }
  const inj = v.inject;
  if (!inj) {
    box.innerHTML = `<div class="msg now end"><h3>All injects handled.</h3><p>Finish the exercise to see your score and after-action report.</p>
      <button class="primary" id="now-fin">Finish - get the report</button></div>`;
    $("#now-fin", box).onclick = finish;
    scrollFeed();
    return;
  }
  const kindLabel = { decide: "DECISION", ask: "KNOWLEDGE CHECK", order: "PUT IN ORDER", match: "MATCH" }[inj.type];
  let body = "";
  if (inj.type === "decide") {
    body = `<div class="opts">${inj.options.map((o, i) => `<button class="opt ${S.pick === i ? "on" : ""}" data-i="${i}"><span class="ol">${"ABCD"[i]}</span><span>${esc(o)}</span></button>`).join("")}</div>
      <div class="row"><button class="primary" id="now-commit" ${S.pick == null ? "disabled" : ""}>Commit decision</button><span class="muted small">One shot - like the real thing.</span></div>`;
  } else if (inj.type === "ask") {
    body = `<div class="opts">${inj.choices.map((c) => `<button class="opt ch" data-v="${esc(c)}"><span>${esc(c)}</span></button>`).join("")}</div>`;
  } else if (inj.type === "order") {
    body = `<ol class="ord">${inj.items.map((c) => `<li data-v="${esc(c)}"><span>${esc(c)}</span><span class="nowrap"><button class="mini ghost up">▲</button><button class="mini ghost dn">▼</button></span></li>`).join("")}</ol>
      <button class="primary" id="now-order">Submit order</button>`;
  } else {
    body = `<table class="mtab">${inj.rows.map((r, i) => `<tr><td>${esc(r)}</td><td><select data-i="${i}"><option value="">- choose -</option>${inj.choices.map((c) => `<option>${esc(c)}</option>`).join("")}</select></td></tr>`).join("")}</table>
      <button class="primary" id="now-match">Submit</button>`;
  }
  box.innerHTML = `<div class="msg now"><div class="mh"><span class="who">${esc(inj.who)}</span><span class="muted small">${esc(v.days[v.day].label)} ${esc(inj.at)}</span>
      <span class="kind">${kindLabel}</span><span class="muted small">${esc(inj.phase)}</span></div>
    <div class="mt">${esc(inj.text)}</div>${inj.extra.map((x) => `<div class="extra">${esc(x)}</div>`).join("")}
    ${body}<div class="nowmsg small" id="now-msg"></div>
    ${inj.hint ? `<div class="tip">💡 Marcus: ${esc(inj.hint)}</div>` : inj.has_hint ? `<button class="ghost mini" id="now-hint">💡 Ask Marcus for a tip (−3 pts)</button>` : ""}</div>`;
  $$(".opt[data-i]", box).forEach((b) => b.onclick = () => { S.pick = +b.dataset.i; drawNow(); });
  $("#now-commit", box)?.addEventListener("click", () => submit({ choice: S.pick }));
  $$(".opt.ch", box).forEach((b) => b.onclick = () => submit({ answer: b.dataset.v }));
  $$(".ord li", box).forEach((li) => {
    $(".up", li).onclick = () => { if (li.previousElementSibling) li.parentNode.insertBefore(li, li.previousElementSibling); };
    $(".dn", li).onclick = () => { if (li.nextElementSibling) li.parentNode.insertBefore(li.nextElementSibling, li); };
  });
  $("#now-order", box)?.addEventListener("click", () => submit({ order: $$(".ord li", box).map((li) => li.dataset.v) }));
  $("#now-match", box)?.addEventListener("click", () => submit({ rows: $$(".mtab select", box).map((s) => s.value) }));
  $("#now-hint", box)?.addEventListener("click", async () => {
    try { await ir("hint"); S.view = await ir("view"); drawNow(); } catch (e) { toast("Tip", e.message, "warn"); }
  });
  scrollFeed();
}

function scrollFeed() { const f = $("#ir-feed"); if (f) f.scrollTop = f.scrollHeight; }

async function submit(body) {
  try {
    const r = await ir("act", body);
    if (r.ended) { if (r.result) showResult(r.result); S.view = await ir("view"); go("home"); return; }
    if (!r.done) { $("#now-msg").innerHTML = `<span class="bad">${esc(r.msg)}</span>`; return; }
    S.outcome = r;
    S.pick = null;
    stopTimers();
    const v = await ir("view");
    S.view = v;
    drawRoom($("#ir-page", S.root));
  } catch (e) { toast("Couldn't submit", e.message, "bad"); }
}

function outcomeHtml(r) {
  const g = r.timeout ? ["poor", "⌛ Out of time"] : GRADE[r.g];
  const names = Object.fromEntries(S.view.metrics.map((m) => [m.k, m.name]));
  return `<div class="msg outcome ${g[0]}"><div class="mh"><span class="gb ${g[0]}">${g[1]}</span><b>+${r.pts} pts</b></div>
    ${r.chosen ? `<div class="you"><b>You:</b> ${esc(r.chosen)}</div>` : ""}
    ${r.why ? `<p>${esc(r.why)}</p>` : ""}${r.explain ? `<p>${esc(r.explain)}</p>` : ""}
    ${r.best ? `<div class="bestx"><b>Best answer:</b> ${esc(r.best)}</div>` : ""}
    ${r.row_ok ? `<div class="small muted">${r.row_ok.filter(Boolean).length}/${r.row_ok.length} rows right.</div>` : ""}
    ${r.delta && Object.keys(r.delta).length ? `<div class="deltas">${Object.entries(r.delta).map(([k, d]) => `<span class="chip ${d > 0 ? "good" : "bad"}">${esc(names[k] || k)} ${d > 0 ? "+" : ""}${d}</span>`).join("")}</div>` : ""}
    <div class="row">${r.complete ? `<button class="primary" id="oc-fin">Finish - get the report</button>` : `<button class="primary" id="oc-next">${r.new_day ? "End of the day ▶" : "Next inject ▶"}</button>`}</div></div>`;
}

function wireOutcome(box) {
  $("#oc-next", box)?.addEventListener("click", async () => {
    const newDay = S.outcome.new_day;
    S.outcome = null;
    if (!newDay) await ir("seen_day");          // the next decision's clock starts now, not while you read the outcome
    drawRoom($("#ir-page", S.root));
  });
  $("#oc-fin", box)?.addEventListener("click", () => { S.outcome = null; finish(); });
}

async function leave() {
  const s = S.view.session;
  if (!(await confirmBox(s.kind === "challenge" ? "Leave the challenge? It will be scored as it stands." : "Leave this exercise? Progress is lost.", "Leave"))) return;
  const r = await ir("leave");
  S.outcome = null;
  S.view = await ir("view");
  if (r.result) showResult(r.result);
  drawDrawer();
  go("home");
}

async function finish() {
  try {
    const r = await ir("finish");
    S.view = await ir("view");
    S.outcome = null;
    showResult(r);
    go("home");
  } catch (e) { toast("Not yet", e.message, "warn"); }
}

function showResult(r) {
  const head = r.kind === "story" ? `${"★".repeat(r.stars)}${"☆".repeat(3 - r.stars)} · ${r.pct}%` :
    r.kind === "challenge" ? `Grade ${r.grade} · ${r.pct}%${r.unlocked ? ` · Tier ${r.unlocked} unlocked!` : ""}` : `${r.pct}% · Level ${r.rating} (${r.delta >= 0 ? "+" : ""}${r.delta})`;
  modal(`<h2>${esc(r.title)}</h2><p class="big">${head}</p><p class="muted">+${r.xp} XP · ${r.earned}/${r.possible} points</p>
    <div class="res-mets">${r.metrics.map((m) => `<div><span>${esc(m.name)}</span><b class="${m.v < 40 ? "bad" : m.v < 60 ? "warn" : "good"}">${m.v}</b></div>`).join("")}</div>
    <div class="panel"><b>Debrief</b><p>${esc(r.debrief)}</p></div>
    <div class="row end"><button id="rs-aar">📄 Read the after-action report</button>${r.next ? `<button class="primary" id="rs-next">Next exercise ▶</button>` : ""}<button class="ghost" id="rs-x">Close</button></div>`, { wide: true });
  $("#rs-x").onclick = closeModal;
  $("#rs-aar").onclick = () => { closeModal(); showAar({ title: r.title, md: r.aar }); };
  $("#rs-next")?.addEventListener("click", () => { closeModal(); start({ kind: "story", id: r.next }); });
}

function showAar(a) {
  modal(`<div class="md ir-aar">${md(a.md)}</div><div class="row end"><button id="aar-dl">⬇ Download (.md)</button><button class="ghost" id="aar-x">Close</button></div>`, { wide: true });
  $("#aar-x").onclick = closeModal;
  $("#aar-dl").onclick = () => {
    const blob = new Blob([a.md], { type: "text/markdown" });
    const u = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = u; link.download = `AAR - ${a.title.replace(/[^\w -]/g, "")}.md`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(u), 2000);
  };
}

// =================================================================== REPORTS
async function drawReports(el) {
  const h = await ir("hub");
  el.innerHTML = `<div class="pad"><h2>📄 After-action reports</h2><p class="muted">Every finished exercise writes one: final metrics, the decision timeline, what went well and what to improve.
    Download them as Markdown to keep with your study notes.</p>
    ${h.aars.length ? `<table class="tbl"><tr><th>Exercise</th><th>Score</th><th>Date</th><th></th></tr>${h.aars.map((a) => `<tr><td>${esc(a.title)}</td><td>${a.pct}%${a.grade ? ` (${a.grade})` : ""}</td>
      <td class="muted small">${new Date(a.t * 1000).toLocaleString()}</td><td><button class="mini" data-i="${a.i}">Open</button></td></tr>`).join("")}</table>` : `<p class="muted">No reports yet - finish an exercise.</p>`}</div>`;
  $$("[data-i]", el).forEach((b) => b.onclick = async () => showAar(await ir("aar_get", { i: +b.dataset.i })));
}

// =================================================================== LEARN
async function drawLearn(el) {
  const cat = await ir("learn_catalog");
  if (!S.lesson) S.lesson = cat.course[0].id;
  const l = await ir("learn", { id: S.lesson });
  el.innerHTML = `<div class="ir-learn"><div class="tl-list">${cat.course.map((c, i) => `<button class="${c.id === S.lesson ? "on" : ""}" data-id="${c.id}">${i + 1}. ${esc(c.title)}</button>`).join("")}</div>
    <div class="pad md tl-body"><h1>${esc(l.title)}</h1>${md(l.body)}</div></div>`;
  $$(".tl-list button", el).forEach((b) => b.onclick = () => { S.lesson = b.dataset.id; drawLearn(el); });
}

// =================================================================== DRILLS
async function drawDrills(el) {
  if (S.drill) return drillRun(el);
  const h = await ir("hub");
  el.innerHTML = `<div class="pad"><h2>🔥 Drills</h2><p class="muted">Quick-fire practice on the facts every IR lead needs. No exercise needed.</p>
    <div class="ir-drills">${Object.entries(h.drill_kinds).map(([k, d]) => `<div class="card"><h3>${esc(d.title)}</h3><p class="muted small">${esc(d.desc)}</p><button class="primary dk" data-k="${k}">Start</button></div>`).join("")}</div>
    ${h.drills.length ? `<div class="label">Recent</div><table class="tbl">${h.drills.map((x) => `<tr><td>${esc(x.title)}</td><td>${x.right}/${x.total}</td><td class="muted small">${new Date(x.t * 1000).toLocaleString()}</td></tr>`).join("")}</table>` : ""}</div>`;
  $$(".dk", el).forEach((b) => b.onclick = async () => {
    const d = await ir("drill_items", { kind: b.dataset.k });
    S.drill = { ...d, i: 0, right: 0, picked: null };
    drillRun(el);
  });
}

function drillRun(el) {
  const d = S.drill;
  if (d.i >= d.items.length) {
    ir("drill_done", { kind: d.kind, right: d.right, total: d.items.length }).then((r) => toast("Drill done", `${d.right}/${d.items.length} · +${r.xp} XP`, "good"));
    S.drill = null;
    drawDrills(el);
    return;
  }
  const it = d.items[d.i];
  el.innerHTML = `<div class="pad ir-drill"><div class="muted small">${esc(d.title)} · ${d.i + 1}/${d.items.length} · ${d.right} right</div>
    <h3>${esc(it.q)}</h3><div class="opts">${it.choices.map((c) => `<button class="opt ${d.picked ? (c === it.answer ? "right" : c === d.picked ? "wrong" : "") : ""}" data-v="${esc(c)}" ${d.picked ? "disabled" : ""}><span>${esc(c)}</span></button>`).join("")}</div>
    <div class="row">${d.picked ? `<button class="primary" id="dr-next">Next ▶</button>` : ""}<button class="ghost" id="dr-quit">Quit</button></div></div>`;
  $$(".opt", el).forEach((b) => b.onclick = () => { d.picked = b.dataset.v; if (d.picked === it.answer) d.right++; drillRun(el); });
  $("#dr-next", el)?.addEventListener("click", () => { d.i++; d.picked = null; drillRun(el); });
  $("#dr-quit", el).onclick = () => { S.drill = null; drawDrills(el); };
}
