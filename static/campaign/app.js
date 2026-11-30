// Campaign mode - BRACKISH TIDE. Its own screens for everything: the campaign map, briefings, the beat workspaces
// (desk_hd.js, desk_soc.js), debriefs and the case file. It only ever talks to /api/campaign/* and owns nothing outside #root -
// other modes' free play, sessions and saves are never touched from here (the self test checks this).
import { $, $$, esc, toast, modal, closeModal, confirmBox, mentorPanel, notesPanel, modeApi, ctxProvider } from "/static/core.js";
import { toolStrip } from "/static/tools.js";
import { drawHelpdesk } from "/static/campaign/desk_hd.js";
import { drawSoc } from "/static/campaign/desk_soc.js";
import { drawPacket } from "/static/campaign/desk_pkt.js";
import { drawScript } from "/static/campaign/desk_script.js";
import { drawForm } from "/static/campaign/desk_form.js";
import { drawTabs } from "/static/campaign/desk_tabs.js";
import { drawTabletop } from "/static/campaign/desk_tt.js";

const cp = modeApi("campaign");
const S = { root: null, page: "home", hub: null, view: null, deb: null, drawer: localStorage.getItem("cp.drawer") || "mentor",
  drawerOpen: localStorage.getItem("cp.drawerOpen") === "1", objOpen: localStorage.getItem("cp.objOpen") !== "0" };
const NAV = [["home", "🗺️", "Campaign map"], ["beat", "🎯", "Current beat"], ["case", "🗂️", "Case file"]];

// Right-click on the campaign's own screens
ctxProvider((t) => {
  if (!t.closest(".cp") || !S.root?.contains(t)) return null;
  const beat = t.closest(".cp-beat");
  if (beat) {
    const id = beat.dataset.b, st = [...beat.classList].find((c) => c.startsWith("st-"))?.slice(3);
    if (st === "locked") return [{ label: "🔒 Locked - finish the beats before it first", disabled: true, run: () => {} }];
    const out = [{ label: st === "done" ? "↻ Replay for practice" : "▶ Play this beat", run: () => beat.click() }];
    if (st === "done") out.push({ label: "📄 Read its debrief", run: async () => { try { S.deb = await cp("debrief", { beat: id }); go("debrief"); } catch (e) { toast("Hmm", e.message, "warn"); } } });
    return out;
  }
  return null;
});

export async function mount(root) {
  if (!document.getElementById("css-campaign")) {
    const l = document.createElement("link");
    l.id = "css-campaign"; l.rel = "stylesheet"; l.href = "/static/campaign/campaign.css";
    document.head.appendChild(l);
    await new Promise((r) => { l.onload = r; l.onerror = r; });
  }
  Object.assign(S, { root, page: "home", hub: null, view: null, deb: null });
  root.innerHTML = `<div class="cp ${S.drawerOpen ? "" : "no-drawer"}">
    <aside class="cp-nav"><div class="cp-brand">🌊 <b>Campaign</b><span>BRACKISH TIDE</span></div>
      ${NAV.map(([id, ic, l]) => `<button class="nav-it" data-p="${id}"><span class="ni">${ic}</span><span>${l}</span></button>`).join("")}
      <div class="nav-foot small muted">One story. Every desk. Your choices carry forward.</div></aside>
    <section class="cp-main"><div class="cp-ctx" id="cp-ctx"></div><div class="cp-page" id="cp-page"></div></section>
    <aside class="cp-drawer" id="cp-drawer"></aside></div>`;
  $$(".cp-nav .nav-it", root).forEach((b) => b.onclick = () => go(b.dataset.p));
  drawDrawer();
  S.view = await cp("view");
  go(S.view.session ? "beat" : "home");
}

export function unmount() {
  document.getElementById("css-campaign")?.remove();
  S.root = null;
}

async function go(page) {
  if (!S.root) return;
  if (page === "beat" && !S.view?.session) { S.view = await cp("view"); if (!S.view.session) { toast("No beat in progress", "Pick one on the campaign map.", "warn"); page = "home"; } }
  S.page = page;
  $$(".cp-nav .nav-it", S.root).forEach((b) => { b.classList.toggle("on", b.dataset.p === page || (page === "debrief" && b.dataset.p === "home"));
    if (b.dataset.p === "beat") b.classList.toggle("dim", !S.view?.session); });
  const beat = S.view?.session;
  // Help targets: campaign-home, campaign-case, campaign-debrief, and on the beat page the briefing or that beat's own chapter
  document.body.dataset.help = "campaign-" + ({ home: "home", case: "case", debrief: "debrief" }[page] || (beat ? "beat-" + (beat.seen_brief ? beat.beat : "brief") : "home"));
  const el = $("#cp-page", S.root);
  toolStrip(el, null);          // a beat's desk names its tool once it opens (below)
  try {
    if (page === "home") await drawHome(el);
    else if (page === "case") await drawCase(el);
    else if (page === "debrief") drawDebrief(el);
    else await drawBeat(el);
  } catch (e) { console.error(e); el.innerHTML = `<div class="pad bad">${esc(e.message)}</div>`; }
  drawCtx();
}

function drawCtx() {
  const el = $("#cp-ctx", S.root);
  if (!el) return;
  const s = S.view?.session;
  el.innerHTML = s ? `<span class="cp-act">${esc(s.meta.act)}</span><b>${s.meta.n}. ${esc(s.meta.title)}</b><span class="muted small">${esc(s.meta.where)} · ${esc(s.meta.clock)}</span>
      ${s.replay ? `<span class="cp-tag">REPLAY - practice only</span>` : s.meta.branches ? `<span class="cp-tag warn" title="What you do in this beat changes later beats">🌊 CHANGES THE STORY</span>` : ""}<span class="grow"></span>
      ${S.page !== "beat" ? `<button class="primary mini" id="cx-back">Back to the beat</button>` : ""}
      ${S.page === "beat" && s.seen_brief ? `<button class="ghost mini" id="cx-obj">${S.objOpen ? "Hide" : "Show"} objectives</button>` : ""}
      <button class="ghost mini" id="cx-dr">${S.drawerOpen ? "Hide" : "Show"} Nadia & notes</button>`
    : `<span class="muted">BRACKISH TIDE - a campaign at Kestrel Logistics</span><span class="grow"></span><button class="ghost mini" id="cx-dr">${S.drawerOpen ? "Hide" : "Show"} Nadia & notes</button>`;
  $("#cx-back", el)?.addEventListener("click", () => go("beat"));
  $("#cx-obj", el)?.addEventListener("click", () => { S.objOpen = !S.objOpen; localStorage.setItem("cp.objOpen", S.objOpen ? "1" : "0"); $(".cp-desk")?.classList.toggle("no-obj", !S.objOpen); drawCtx(); });
  $("#cx-dr", el).onclick = () => {
    S.drawerOpen = !S.drawerOpen;
    localStorage.setItem("cp.drawerOpen", S.drawerOpen ? "1" : "0");
    $(".cp", S.root).classList.toggle("no-drawer", !S.drawerOpen);
    drawDrawer(); drawCtx();
  };
}

function drawDrawer() {
  const box = $("#cp-drawer", S.root);
  if (!box || !S.drawerOpen) return;
  box.innerHTML = `<div class="dr-tabs">${[["mentor", "🧭 Nadia"], ["notes", "🗒️ Notes"]].map(([k, l]) => `<button class="${k === S.drawer ? "on" : ""}" data-t="${k}">${l}</button>`).join("")}</div>
    <div class="dr-body" id="cp-dr-body"></div>`;
  $$("[data-t]", box).forEach((b) => b.onclick = () => { S.drawer = b.dataset.t; localStorage.setItem("cp.drawer", S.drawer); drawDrawer(); });
  const body = $("#cp-dr-body", box);
  if (S.drawer === "notes") notesPanel(body, "campaign", { key: "campaign" });
  else mentorPanel(body, "campaign", () => ({ screen: S.page }), { name: "Nadia Brennan", greeting: "Nadia here - I run Security Operations and the BRACKISH TIDE task force. Tell me what you're seeing and I'll help you think it through.",
    quick: ["What should I look at first?", "What does this log entry mean?", "Am I missing anything?", "Explain MFA fatigue"] });
}

// =================================================================== campaign map
async function drawHome(el) {
  const h = S.hub = await cp("hub");
  const cur = h.session;
  el.innerHTML = `<div class="pad cp-home">
    <div class="cp-hero"><div><div class="cp-kicker">A campaign at Kestrel Logistics</div><h1>BRACKISH TIDE</h1>
      <p class="muted">A financially motivated group is working its way along the Gulf Coast's freight companies. Kestrel is next. Follow them from the first
      buzzing phone to the final report - on the service desk, in the SOC, and beyond. What you do in one beat changes what happens in the next.</p></div>
      <div class="cp-hero-side"><div class="cp-prog"><b>${h.done}</b> / ${h.total} beats<span class="muted small">${h.xp} XP</span></div>
        ${cur ? `<button class="primary" id="hm-cont">▶ Continue: ${esc(cur.title)}</button>` : h.next ? `<button class="primary" id="hm-next">▶ ${h.done ? "Next beat" : "Start the campaign"}</button>` : h.done === h.total ? `<span class="cp-tag ok" id="hm-done">🏁 CAMPAIGN COMPLETE</span>` : ""}
        <button class="ghost" id="hm-case">🗂️ Case file <span class="cp-pill">${h.case.pins}</span></button></div></div>
    <div class="cp-acts">${h.acts.map((a) => `<div class="cp-actc ${a.soon ? "soon" : ""}">
      <div class="cp-acth"><span class="cp-actn">${esc(a.title)}</span><b>${esc(a.name)}</b>${a.soon ? `<span class="cp-tag">Coming soon</span>` : ""}</div>
      <p class="muted small">${esc(a.blurb)}</p>
      ${a.beats.map((b) => `<button class="cp-beat st-${b.status}" data-b="${b.id}" ${b.status === "locked" ? "disabled" : ""}>
        <span class="cp-bn">${b.n}</span><span class="cp-bt"><b>${esc(b.title)}</b><span class="muted small">${esc(b.where)}${b.gate ? ` · ${b.gate}% to pass` : ""}</span></span>
        <span class="cp-bs">${b.status === "done" ? `✔ ${b.pct}%${b.runs > 1 ? `<span class="muted small">best ${b.best}%</span>` : ""}`
          : b.status === "open" ? (b.tries ? `↻ Retry<span class="muted small">best ${b.best}% · need ${b.gate}%</span>` : "▶ Play") : "🔒"}</span></button>`).join("")}
      </div>`).join("")}</div>
    <div class="row"><span class="grow"></span><button class="ghost mini" id="hm-reset">Restart the campaign…</button></div></div>`;
  $("#hm-cont", el)?.addEventListener("click", () => go("beat"));
  $("#hm-next", el)?.addEventListener("click", () => startBeat(h.next));
  $("#hm-case", el).onclick = () => go("case");
  $$(".cp-beat", el).forEach((b) => b.onclick = async () => {
    const st = b.classList.contains("st-done");
    if (st && !(await confirmBox("Replay this beat? A replay is practice: your score is recorded as a best, but the story keeps the choices you made the first time.", "Replay"))) return;
    startBeat(b.dataset.b);
  });
  $("#hm-reset", el).onclick = () => {
    modal(`<h2>Restart the campaign?</h2><p>Your campaign progress, choices and case file are wiped. Nothing in any other mode is affected.</p>
      <p>Type <b class="mono">RESET</b> to confirm.</p><input id="rs-t" class="mono" autocomplete="off" spellcheck="false">
      <div class="row end"><button class="primary" id="rs-go" disabled>Restart</button><button id="rs-x">Cancel</button></div>`);
    $("#rs-t").oninput = () => { $("#rs-go").disabled = $("#rs-t").value !== "RESET"; };
    $("#rs-x").onclick = closeModal;
    $("#rs-go").onclick = async () => {
      closeModal();
      await cp("reset", { confirm: "RESET" });
      S.view = await cp("view");
      toast("Campaign restarted", "Back to the beginning.", "good");
      go("home");
    };
  };
}

async function startBeat(id) {
  try {
    const cur = S.hub?.session;
    if (cur && cur.beat !== id && !(await confirmBox(`'${cur.title}' is in progress. Abandon it and start this beat?`, "Abandon"))) return;
    S.view = await cp("start", { beat: id, force: true });
    go("beat");
  } catch (e) { toast("Can't start", e.message, "warn"); }
}

// =================================================================== beat: briefing, then the desk
async function drawBeat(el) {
  S.view = await cp("view");
  const s = S.view.session;
  if (!s) { go("home"); return; }
  const m = s.meta;
  if (!s.seen_brief) {
    el.innerHTML = `<div class="pad cp-brief"><div class="cp-kicker">${esc(m.act)} · Beat ${m.n}</div><h1>${esc(m.title)}</h1>
      <div class="cp-meta"><span>📍 ${esc(m.where)}</span><span>🕖 ${esc(m.clock)}</span><span>👤 ${esc(m.role)}</span><span>✉️ ${esc(m.from)}</span></div>
      <p class="cp-story">${esc(m.brief)}</p>
      <div class="label">Your objectives</div><ol class="cp-objl">${m.objectives.map((o) => `<li>${esc(o)}</li>`).join("")}</ol>
      ${s.replay ? `<p class="muted small">This is a replay: it's practice. The story keeps the choices you made the first time.</p>`
        : m.branches ? `<div class="cp-branch"><b>🌊 Choices in this beat change the story.</b> What you do here decides what later beats find. You'll see exactly what changed in the debrief.</div>` : ""}
      <div class="row"><button class="primary" id="br-go">Begin</button><button class="ghost" id="br-back">Back to the map</button></div></div>`;
    $("#br-go", el).onclick = async () => { S.view = await cp("act", { op: "seen_brief" }); go("beat"); };
    $("#br-back", el).onclick = () => go("home");
    return;
  }
  el.innerHTML = `<div class="cp-desk ${S.objOpen ? "" : "no-obj"}"><div class="cp-work" id="cp-work"></div>
    <aside class="cp-obj"><div class="label">Objectives</div><ol class="cp-objl">${m.objectives.map((o) => `<li>${esc(o)}</li>`).join("")}</ol>
      <div class="cp-objbtns"><button class="ghost mini" id="ob-quit">Abandon beat</button></div></aside></div>`;
  $("#ob-quit", el).onclick = async () => {
    if (!(await confirmBox("Abandon this beat? Nothing you did in it is kept.", "Abandon"))) return;
    await cp("leave"); S.view = await cp("view"); go("home");
  };
  const ctx = { cp, view: S.view, refresh: async () => { S.view = await cp("view"); return S.view; }, finish: finishBeat, pin };
  const work = $("#cp-work", el);
  toolStrip(el, { helpdesk: "itsm", soc: "splunk", packet: "wireshark", script: "python", form: "form", tabletop: "tabletop" }[m.desk] || null);   // tabs desks name it per tab
  ({ helpdesk: drawHelpdesk, soc: drawSoc, packet: drawPacket, script: drawScript, form: drawForm, tabs: drawTabs, tabletop: drawTabletop }[m.desk] || drawSoc)(work, ctx);
}

async function pin(text) {
  const r = await cp("act", { op: "pin", text });
  toast("Pinned to the case file", text.slice(0, 90), "good", 2500);
  return r.pinned;
}

async function finishBeat() {
  try {
    S.deb = await cp("finish");
    S.view = await cp("view");
    go("debrief");
  } catch (e) { toast("Not yet", e.message, "warn"); }
}

// =================================================================== debrief
function drawDebrief(el) {
  const d = S.deb;
  if (!d) { go("home"); return; }
  const tone = d.pct >= 85 ? "good" : d.pct >= 70 ? "ok" : d.pct >= 50 ? "warn" : "bad";
  el.innerHTML = `<div class="pad cp-deb"><div class="cp-kicker">Debrief${d.first ? "" : " · replay (practice)"}</div>
    <div class="cp-debtop"><div class="cp-debh"><h1>${esc(d.title)}</h1><div class="cp-big t-${tone}">${d.pct}%</div><div class="muted">${+(+d.got).toFixed(1)} / ${d.of} points${d.xp ? ` · +${d.xp} XP` : ""}</div>
      ${d.gate ? `<span class="cp-tag ${d.passed ? "ok" : "warn"}">${d.passed ? `PASSED (${d.gate}% needed)` : `NOT YET - ${d.gate}% needed`}</span>` : ""}</div>
    ${d.story?.length ? `<div class="card cp-story-ch"><h2>🌊 This changed the story</h2>${d.story.map((c) => `<p class="sc-${c.kind}">${c.kind === "warn" ? "⚠" : "✔"} ${esc(c.text)}</p>`).join("")}</div>` : ""}
    ${d.consequences?.length ? `<div class="card cp-cons"><h2>🌊 What happens next</h2>${d.consequences.map((c) => `<p>${esc(c)}</p>`).join("")}</div>` : ""}</div>
    ${d.extra?.iocs ? `<div class="card cp-cons"><h2>📌 Indicators added to the case</h2><p class="mono small">${d.extra.iocs.map(esc).join(" · ")}</p></div>` : ""}
    <div class="label">How you did</div>
    <table class="tbl cp-items">${d.items.map((i) => `<tr class="${i.got >= i.of ? "ok" : i.got > 0 ? "part" : "no"}"><td>${i.got >= i.of ? "✔" : i.got > 0 ? "◐" : "✖"}</td>
      <td><b>${esc(i.label)}</b>${i.note ? `<div class="muted small">${esc(i.note)}</div>` : ""}</td><td class="mono">${+i.got.toFixed(1)}/${i.of}</td></tr>`).join("")}</table>
    <div class="row">${d.gate && !d.passed ? `<button class="primary" id="db-retry">↻ Try again</button>` : ""}<button class="${d.gate && !d.passed ? "ghost" : "primary"}" id="db-map">Campaign map</button><button class="ghost" id="db-case">Case file</button></div></div>`;
  $("#db-retry", el)?.addEventListener("click", () => startBeat(d.beat));
  $("#db-map", el).onclick = () => go("home");
  $("#db-case", el).onclick = () => go("case");
}

// =================================================================== case file
async function drawCase(el) {
  const c = await cp("case");
  el.innerHTML = `<div class="pad cp-case"><h2>🗂️ Case file</h2>
    <p class="muted">Evidence you pin in any beat lands here, along with the campaign log and what your choices have set in motion. Later beats build on it.</p>
    <div class="cp-casegrid">
      <div class="card"><h2>📌 Pinned evidence</h2>${c.pins.length ? `<ul class="cp-pins">${c.pins.map((p) => `<li><span class="mono small">${esc(p.text)}</span><span class="muted small">${esc(p.beat.toUpperCase())}</span></li>`).join("")}</ul>`
        : `<p class="muted">Nothing pinned yet. Use 📌 on a log line to keep it.</p>`}</div>
      <div class="card"><h2>🌊 The story so far</h2>${c.flags_public.length ? c.flags_public.map((t) => `<p>${esc(t)}</p>`).join("") : `<p class="muted">The campaign hasn't started yet.</p>`}
        <h2 class="mt">📜 Campaign log</h2>${c.log.length ? `<table class="tbl">${c.log.slice().reverse().map((l) => `<tr><td class="muted small">${new Date(l.t * 1000).toLocaleString()}</td><td>${esc(l.text)}</td></tr>`).join("")}</table>` : `<p class="muted">Empty.</p>`}</div>
    </div></div>`;
}
