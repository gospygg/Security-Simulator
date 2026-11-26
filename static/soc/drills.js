// SOC Analyst - Challenge ▸ Incident Drills (contain a live attack) and the Challenge run result screen.
import { $, $$, esc, toast, modal, closeModal, confirmBox } from "/static/core.js";
import { S, soc, nav } from "./ctx.js";
import * as drawer from "./drawer.js";

const DR = { v: null, sel: "WS01", showCoach: true, busy: false, el: null, timer: null };
const clockStr = (t) => `T+${Math.floor(t)}:${String(Math.round((t % 1) * 60)).padStart(2, "0")}`;

export async function draw(el) {
  DR.el = el;
  DR.v = await soc("drill_view");
  if (!DR.timer) DR.timer = setInterval(tick, 5000);
  render();
}

function render() {
  if (!DR.el || !DR.el.isConnected) { clearInterval(DR.timer); DR.timer = null; return; }
  if (!DR.v.active) drawStart(DR.el);
  else drawLive(DR.el);
}

async function tick() {
  const A = DR.v?.active;
  if (!DR.el?.isConnected) { clearInterval(DR.timer); DR.timer = null; return; }
  if (!A || A.level === "training" || A.state !== "active") return;
  try {
    const r = await soc("drill_tick");
    if (r.changed && r.active) { DR.v.active = r.active; render(); }
    else { A.t = r.t; const c = $("#ir-clock", DR.el); if (c) c.textContent = clockStr(r.t); }
  } catch (e) { /* ignore */ }
}

function drawStart(el) {
  const V = DR.v;
  el.innerHTML = `<div class="pad ir-start"><div class="page-h"><h1>🔥 Incident Drills</h1></div>
    <p>A live attack on the Kestrel network. You investigate hosts, contain the attacker, clean up and recover - every action changes what happens next.
      Nothing runs until you start, and nothing else in the app is affected.</p>
    <div class="label">1. Pick a scenario</div>
    <div class="cards">${Object.entries(V.scenarios).map(([k, s], i) => `<label class="card pick"><input type="radio" name="ir-sc" value="${k}" ${i === 0 ? "checked" : ""}>
      <b>${esc(s.title)}</b><div class="muted">${esc(s.desc)}</div></label>`).join("")}</div>
    <div class="label">2. Pick a level</div>
    <div class="cards">
      <label class="card pick"><input type="radio" name="ir-lv" value="training" checked><b>🎓 Training</b><div class="muted">Turn-based: time only moves when you act or press Wait. Sam coaches every step. <b>Start here.</b></div></label>
      <label class="card pick"><input type="radio" name="ir-lv" value="standard"><b>⏱ Standard</b><div class="muted">The clock runs slowly in real time (1 sim-minute every 30 s). You can pause; coaching is optional.</div></label>
      <label class="card pick"><input type="radio" name="ir-lv" value="hard"><b>🔥 Hard</b><div class="muted">Fast clock (1 sim-minute every 10 s). No pause, no hints.</div></label></div>
    <div class="row"><button class="primary" id="ir-go">Start the drill</button><button id="ir-pb">📒 Read the incident response playbooks first</button></div>
    <div class="panel"><b>How incident response works (the order matters):</b> 1) <b>Identify</b> - investigate, find the indicators. 2) <b>Contain</b> - isolate infected hosts,
      block C2, reset stolen accounts. 3) <b>Collect evidence</b>. 4) <b>Eradicate</b> - remove persistence or reimage. 5) <b>Recover</b> - restore, then release.
      Declare the incident early and keep management informed.</div>
    ${V.history.length ? `<h3>Past drills</h3><table class="tbl"><tr><th>When</th><th>Scenario</th><th>Level</th><th>Score</th></tr>${V.history.map((h) =>
      `<tr><td>${esc(h.date)}</td><td>${esc(h.title)}</td><td>${esc(h.level)}</td><td><b>${h.grade}</b> (${h.score})</td></tr>`).join("")}</table>
      <p class="muted small">Each scenario's latest debrief is saved in your SOC files under drills/.</p>` : ""}</div>`;
  $("#ir-pb", el).onclick = () => nav("playbooks");
  $("#ir-go", el).onclick = async () => {
    try {
      const r = await soc("drill_start", { scenario: el.querySelector("input[name=ir-sc]:checked").value, level: el.querySelector("input[name=ir-lv]:checked").value });
      DR.v.active = r.active;
      DR.sel = r.active.scenario === "web" ? "WEB01" : "WS01";
      render();
    } catch (e) { toast("Drill", e.message, "bad"); }
  };
}

const NODES = { FW01: [380, 80], WEB01: [150, 170], DC01: [360, 230], DB01: [520, 230], BKP01: [680, 230],
                WS01: [130, 370], WS03: [270, 370], WS05: [410, 370], WS09: [550, 370], WS12: [690, 370] };
const ST_COLOR = { unknown: "var(--muted)", alert: "var(--warn)", compromised: "var(--bad)", clean: "var(--good)", encrypted: "#b06cff" };

function map(A) {
  const L = (a, b) => `<line x1="${NODES[a][0]}" y1="${NODES[a][1]}" x2="${NODES[b][0]}" y2="${NODES[b][1]}" class="ir-link"/>`;
  let g = `<text x="380" y="22" class="ir-zone" text-anchor="middle">INTERNET</text><ellipse cx="380" cy="36" rx="80" ry="14" class="ir-cloud"/>
    <line x1="380" y1="50" x2="380" y2="62" class="ir-link"/>${L("FW01", "WEB01")}${L("FW01", "DC01")}${L("DC01", "DB01")}${L("DB01", "BKP01")}${L("WEB01", "DB01")}
    ${["WS01", "WS03", "WS05", "WS09", "WS12"].map((n) => L("DC01", n)).join("")}
    <text x="150" y="130" class="ir-zone" text-anchor="middle">DMZ</text><text x="520" y="192" class="ir-zone" text-anchor="middle">SERVERS</text>
    <text x="410" y="415" class="ir-zone" text-anchor="middle">WORKSTATIONS</text>
    <g class="ir-node fw"><rect x="335" y="64" width="90" height="32" rx="6"/><text x="380" y="85" text-anchor="middle">FW01</text>
    ${A.blocked.length ? `<text x="435" y="85" class="ir-blk">⛔ ${A.blocked.length} blocked</text>` : ""}</g>`;
  for (const [n, [x, y]] of Object.entries(NODES)) {
    if (n === "FW01" || !A.hosts[n]) continue;
    const h = A.hosts[n], c = ST_COLOR[h.status] || "var(--muted)";
    g += `<g class="ir-node ${n === DR.sel ? "sel" : ""} ${h.isolated ? "iso" : ""}" data-h="${n}"><rect x="${x - 58}" y="${y - 24}" width="116" height="48" rx="8" style="stroke:${c}"/>
      <text x="${x}" y="${y - 4}" text-anchor="middle" class="nm">${n}</text>
      <text x="${x}" y="${y + 13}" text-anchor="middle" style="fill:${c}" class="stt">${h.offline ? "OFFLINE" : h.status.toUpperCase()}${h.isolated ? " · ISOLATED" : ""}</text>
      ${h.alerted && h.status !== "clean" ? `<text x="${x + 50}" y="${y - 14}">🚨</text>` : ""}${h.evidence ? `<text x="${x - 52}" y="${y - 14}">🧾</text>` : ""}
      <title>${esc(h.role)} - if offline: ${esc(h.impact)}</title></g>`;
  }
  return `<svg viewBox="0 0 820 430" class="ir-svg">${g}</svg>`;
}

function drawLive(el) {
  const A = DR.v.active;
  if (!A.hosts[DR.sel]) DR.sel = Object.keys(A.hosts)[0];
  const H = A.hosts[DR.sel], d = H.details;
  const hostActs = ["investigate", H.isolated ? "release" : "isolate", "evidence", "kill", "persist", "reimage", "restore"];
  const contained = A.contained_at != null;
  el.innerHTML = `<div class="drill"><div class="ir-top"><b>🔥 ${esc(A.title)}</b><span class="chip" id="ir-clock">${clockStr(A.t)}</span><span class="muted">${esc(A.level_info.label)}</span>
      <span class="chip ${contained ? "good" : "bad"}">${contained ? `🛡 Contained (min ${A.contained_at})` : "⚠ Attacker active"}</span>${A.state === "paused" ? `<span class="chip">⏸ PAUSED</span>` : ""}
      <span class="grow"></span>${A.level_info.hints ? `<label class="small"><input type="checkbox" id="ir-coach" ${DR.showCoach ? "checked" : ""}> Coach</label>` : ""}
      ${A.level_info.pause && A.level !== "training" ? `<button class="mini" id="ir-pause">${A.state === "paused" ? "▶ Resume" : "⏸ Pause"}</button>` : ""}
      <button class="mini primary" id="ir-finish">✅ Close the incident</button><button class="mini ghost" id="ir-abandon">Abandon</button></div>
    <div class="ir-grid"><div class="ir-left">${map(A)}<div class="ir-feed" id="ir-feed">${A.feed.map((f) => `<div class="ir-f ${f.kind}"><span class="muted">${clockStr(f.t)}</span> ${esc(f.text)}</div>`).join("")}</div></div>
      <div class="ir-right">
        ${DR.showCoach && A.coach.length ? `<div class="ir-coach"><b>🧑‍💼 Sam suggests</b><ul>${A.coach.map((c) => `<li>${esc(c)}</li>`).join("")}</ul></div>` : ""}
        <div class="panel"><div class="row"><b>${esc(DR.sel)}</b><span class="muted">${esc(H.role)}</span><span style="color:${ST_COLOR[H.status]}">● ${esc(H.status)}${H.isolated ? " · isolated" : ""}</span></div>
          <div class="muted small">If taken offline: ${esc(H.impact)}</div>
          ${d ? `<div class="ir-det">${[["Network connections", d.conns], ["Processes", d.procs], ["Scheduled tasks / services", d.tasks], ["Files", d.files], ["Logons", d.logons]]
            .filter(([, v]) => v && v.length).map(([l, v]) => `<div class="label">${l}</div>${v.map((x) => `<div class="ir-line mono">${esc(x)}</div>`).join("")}`).join("") || `<div class="muted">Nothing suspicious found.</div>`}</div>`
            : `<div class="muted small">Not investigated yet - you only know what alerts told you. Click a host on the map to select it.</div>`}
          <div class="row wrap">${hostActs.map((a) => `<button class="mini" data-act="${a}" data-tgt="${esc(DR.sel)}" title="${esc(A.actions[a].label)} (${A.actions[a].cost} sim-min)">${esc(A.actions[a].label.split(" (")[0])}</button>`).join("")}</div></div>
        <div class="panel"><div class="label">Block an indicator (firewall + DNS)</div>
          <div class="row wrap">${A.known_iocs.map((i) => `<button class="mini ${A.blocked.includes(i) ? "on" : ""}" data-act="block" data-tgt="${esc(i)}">${A.blocked.includes(i) ? "⛔ " : ""}${esc(i.length > 30 ? i.slice(0, 28) + "…" : i)}</button>`).join("") || `<span class="muted small">No indicators found yet - investigate hosts.</span>`}</div>
          <div class="row"><input id="ir-ioc" placeholder="or type an IP / domain / hash" class="grow"><button class="mini" id="ir-blk">Block</button></div></div>
        <div class="panel"><div class="label">Accounts</div><div class="row wrap"><select id="ir-acc">${Object.entries(A.accounts).map(([k, v]) => `<option value="${k}">${k} - ${esc(v.desc)}${v.reset ? " (reset)" : ""}${v.disabled ? " (disabled)" : ""}</option>`).join("")}</select>
          <button class="mini" data-acc="reset">Reset password + revoke sessions</button><button class="mini" data-acc="disable">Disable</button></div></div>
        <div class="panel"><div class="label">People & time</div><div class="row wrap">
          <button class="mini ${A.notified.ir != null ? "on" : ""}" data-act="notify_ir">📣 Notify IR (Sam)</button><button class="mini ${A.notified.mgmt != null ? "on" : ""}" data-act="notify_mgmt">📊 Brief management</button>
          <button class="mini" data-act="wait">⏳ Wait 1 min</button></div></div></div></div></div>`;
  const fe = $("#ir-feed", el); fe.scrollTop = fe.scrollHeight;
  $$(".ir-node[data-h]", el).forEach((n) => n.onclick = () => { DR.sel = n.dataset.h; render(); });
  const act = async (action, target = "") => {
    if (DR.busy) return;
    DR.busy = true;
    try { const r = await soc("drill_act", { action, target }); DR.v.active = r.active; render(); }
    catch (e) { toast("Drill", e.message, "bad"); }
    finally { DR.busy = false; }
  };
  $$("[data-act]", el).forEach((b) => b.onclick = () => act(b.dataset.act, b.dataset.tgt || ""));
  $$("[data-acc]", el).forEach((b) => b.onclick = () => act(b.dataset.acc, $("#ir-acc", el).value));
  $("#ir-blk", el).onclick = () => { const v = $("#ir-ioc", el).value.trim(); if (v) act("block", v); };
  $("#ir-coach", el)?.addEventListener("change", (e) => { DR.showCoach = e.target.checked; render(); });
  $("#ir-pause", el)?.addEventListener("click", async () => { try { const r = await soc("drill_pause"); DR.v.active = r.active; render(); } catch (e) { toast("Drill", e.message, "bad"); } });
  $("#ir-finish", el).onclick = async () => {
    if (await confirmBox(contained ? "Close the incident? Make sure you've eradicated (persistence removed / reimaged), reset stolen accounts and recovered what you can."
      : "The attacker is still active. Close the incident anyway? You'll be graded on the current state.", "Close incident")) end("finish");
  };
  $("#ir-abandon", el).onclick = async () => { if (await confirmBox("Abandon this drill? It won't be scored.", "Abandon")) end("abandon"); };
}

async function end(how) {
  try {
    const r = await soc("drill_" + how);
    DR.v = await soc("drill_view");
    render();
    if (how === "finish") debrief(r.result);
  } catch (e) { toast("Drill", e.message, "bad"); }
}

function debrief(R) {
  const b = modal(`<div class="debrief"><div class="bigrade g-${R.grade}">${R.grade}<small> ${R.score}/100</small></div><h2>Debrief - ${esc(R.title)}</h2>
    <div class="muted">${esc(R.level)} · ${R.minutes} simulated minutes · +${R.xp} XP · saved to your SOC files (drills/)</div>
    <table class="kv">${R.items.map((i) => `<tr><td><b>${esc(i.name)}</b></td><td>${i.pts}/${i.max}</td><td class="small">${esc(i.text)}</td></tr>`).join("")}</table>
    <div class="two"><div><div class="label">What the attacker did</div>${R.attacker.length ? R.attacker.map((a) => `<div class="ir-line"><span class="muted">min ${a.t}</span> ${esc(a.text)}</div>`).join("") : `<div class="muted">Nothing - you stopped them before their first move.</div>`}</div>
      <div><div class="label">What you did</div>${R.actions.map((a) => `<div class="ir-line"><span class="muted">min ${a.t}</span> ${esc(a.action)} ${esc(a.target)} - ${esc(a.result)}</div>`).join("") || `<div class="muted">No actions.</div>`}</div></div>
    <div class="panel"><b>Lessons from this scenario</b><ul>${R.lessons.map((l) => `<li>${esc(l)}</li>`).join("")}</ul></div>
    <div class="row end"><button id="db-ai">🧑‍🏫 Ask Maya to review my response</button><button class="primary" id="db-ok">Done</button></div></div>`, { wide: true });
  $("#db-ok", b).onclick = closeModal;
  $("#db-ai", b).onclick = () => {
    closeModal();
    drawer.mentorAsk(`Review my incident response in a training drill ("${R.title}", ${R.level}). Score ${R.score}/100. What did I do well, what was my biggest mistake, and what should I do differently? Max 180 words.

Attacker timeline:
${R.attacker.map((a) => `- min ${a.t}: ${a.text}`).join("\n") || "- nothing (stopped early)"}

My actions:
${R.actions.map((a) => `- min ${a.t}: ${a.action} ${a.target} -> ${a.result}`).join("\n")}

Grading: ${R.items.map((i) => `${i.name} ${i.pts}/${i.max} (${i.text})`).join("; ")}`);
  };
}

// ------------------------------------------------------------------ Challenge run result
export function challengeResult(R) {
  const b = modal(`<div class="debrief"><div class="bigrade g-${R.grade}">${R.grade}<small> ${R.score}/100</small></div><h2>${esc(R.tier_name)} - run complete</h2>
    <div class="muted">${R.correct}/${R.alerts} correct · ${R.breaches} SLA breach${R.breaches === 1 ? "" : "es"}${R.xp ? ` · +${R.xp} XP` : ""}</div>
    ${R.grade === "A" || R.grade === "B" ? `<div class="good-note">${R.unlocked > R.tier ? "🔓 Next tier unlocked!" : "Great run."}</div>` : `<div class="muted">Get a B or better (80+) to unlock the next tier.</div>`}
    <table class="tbl"><tr><th>Alert</th><th>Your score</th><th>Answer</th><th>What it really was</th></tr>${R.rows.map((r) => `<tr><td><span class="mono">${r.id}</span> ${esc(r.title)}</td>
      <td>${r.untriaged ? `<span class="bad">missed</span>` : `${r.correct ? "✅" : "❌"} ${r.score}${r.late ? ` <span class="bad">late</span>` : ""}`}</td><td>${esc(r.answer)}</td><td class="small">${esc(r.why)}</td></tr>`).join("")}</table>
    <div class="row end"><button class="primary" id="cr-ok">Back to SOC Home</button></div></div>`, { wide: true });
  $("#cr-ok", b).onclick = () => { closeModal(); nav("home"); };
}
