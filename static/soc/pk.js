// SOC mode - Packet Lab: a Wireshark-style analyzer, its story / free roam / challenge, learning, drills,
// and the bridge to the real Wireshark (open a capture, live loopback capture). Lives inside the SOC tab only.
import { $, $$, esc, toast, modal, closeModal, confirmBox, md, debounce, api, needTool, missionBack, doneMission } from "/static/core.js";
import { toolStrip } from "/static/tools.js";
import { S, soc } from "./ctx.js";

const pk = (a, b = {}) => soc("pk_" + a, b);
const ROW_H = 22;
const P = {
  tab: "home", view: null, filter: "", applied: "", rows: [], total: 0, shown: 0, sel: null, detail: null, tfmt: "rel",
  fields: null, recent: JSON.parse(localStorage.getItem("pk.recent") || "[]"), showLab: false, clock: null, el: null, liveTimer: null,
};
export const PAGES = { pk: draw };

function css() {
  if (document.getElementById("css-pk")) return Promise.resolve();
  const l = document.createElement("link");
  l.id = "css-pk"; l.rel = "stylesheet"; l.href = "/static/soc/pk.css";
  document.head.appendChild(l);
  return new Promise((r) => { l.onload = r; l.onerror = r; });
}

export async function draw(el, arg) {
  toolStrip(el, "wireshark");
  await css();
  P.el = el;
  clearInterval(P.clock);
  clearInterval(P.liveTimer);
  if (arg?.tab) P.tab = arg.tab;
  P.view = await pk("view");
  if (P.view.ended) showResult(P.view.ended);
  if (P.tab === "work" && !P.view.session) P.tab = "home";
  document.body.dataset.help = "soc-pk-" + P.tab;
  if (!P.fields) pk("fields").then((r) => { P.fields = r.fields; fillDatalist(); }).catch(() => {});
  const tabs = [["home", "🏠 Packet Lab"], ["work", "📡 Analyzer"], ["learn", "🎓 Learn"], ["drills", "🔥 Drills"], ["tools", "🦈 Real tools"]];
  el.innerHTML = `<div class="pk">
    <div class="pk-tabs">${tabs.map(([id, l]) => `<button class="pk-tab ${P.tab === id ? "on" : ""} ${id === "work" && !P.view.session ? "dim" : ""}" data-t="${id}">${l}</button>`).join("")}
      <span class="grow"></span>${P.view.session ? `<span class="muted small">Open: <b>${esc(P.view.session.title)}</b></span>` : ""}</div>
    <div class="pk-page" id="pk-page"></div></div>
    <datalist id="pk-dl"></datalist>`;
  $$(".pk-tab", el).forEach((b) => b.onclick = () => {
    if (b.dataset.t === "work" && !P.view.session) { toast("Nothing open", "Start a mission, Free Roam or a Challenge first.", "warn"); return; }
    P.tab = b.dataset.t; draw(el);
  });
  fillDatalist();
  const page = $("#pk-page", el);
  try {
    await ({ home: drawHome, work: drawWork, learn: drawLearn, drills: drawDrills, tools: drawTools }[P.tab])(page, arg);
  } catch (e) {
    console.error(e);
    page.innerHTML = `<div class="pad"><p class="bad">${esc(e.message)}</p></div>`;
  }
  const _s = P.view.session;
  missionBack(page, _s && ["learn"].includes(P.tab) ? (_s.kind === "story" ? "Back to the mission" : "Back to work") : null, () => { P.tab = "work"; draw(el); });
}

function fillDatalist() {
  const dl = $("#pk-dl");
  if (!dl) return;
  const opts = [...P.recent, ...(P.fields || []).map((f) => f.name)];
  dl.innerHTML = [...new Set(opts)].map((o) => `<option value="${esc(o)}">`).join("");
}

// =================================================================== HOME
async function drawHome(el) {
  const h = await pk("hub");
  const s = h.session;
  el.innerHTML = `<div class="pad pk-home">
    <div class="pk-hero"><div><h1>🦈 Packet Lab</h1><div class="muted">Read packets like an analyst. A Wireshark-style analyzer with the same filters and tools - and a bridge to the real Wireshark on your PC.</div></div>
      <div class="pk-xp"><b>${h.xp}</b><span>Packet Lab XP</span></div></div>
    ${s ? `<div class="sh-resume"><span>▶ Open: <b>${esc(s.title)}</b></span><button class="primary" id="pk-resume">Continue</button></div>` : ""}
    <div class="pk-grid">
      <div class="sh-card"><h2>📖 Story</h2><p class="muted">Eight chapters from "what's a packet" to capturing live traffic with the real Wireshark. Hints and a full guide for every mission.</p>
        <label class="check small"><input type="checkbox" id="pk-realstart"> Start missions in <b>Real tool mode</b> (answer here, investigate in Wireshark)</label>
        <div class="chapters">${h.chapters.map((c) => `<details class="chap" ${c.missions.some((m) => m.status === "open") ? "open" : ""}>
          <summary><b>Chapter ${c.n}: ${esc(c.title)}</b> <span class="muted">${c.missions.filter((m) => m.status === "done").length}/${c.missions.length}</span>${c.complete ? " ✅" : ""}</summary>
          <div class="muted small cblurb">${esc(c.blurb)}</div>
          <div class="missions">${c.missions.map((m) => `<button class="mis ${m.status}" data-mid="${m.id}" ${m.status === "locked" ? "disabled" : ""}>
            <span class="mid">${m.id}</span><span class="mt">${esc(m.title)}</span>
            <span class="ms">${m.status === "done" ? "★".repeat(m.stars) + "☆".repeat(3 - m.stars) : m.status === "open" ? "▶ Start" : "🔒"}</span></button>`).join("")}</div></details>`).join("")}</div></div>
      <div class="pk-side">
        <div class="sh-card"><h2>🌐 Free Roam</h2><p class="muted">Endless random captures - scans, brute force, beacons, exfil, layer-2 attacks. Adapts to you. No timer.</p>
          <div class="kpis small"><div class="kpi"><b>${h.free.rating}</b><span>Level (${esc(h.free.level)})</span></div><div class="kpi"><b>${h.free.cases}</b><span>Captures</span></div>
          <div class="kpi"><b>${h.free.answered ? Math.round(100 * h.free.correct / h.free.answered) : 0}%</b><span>Solved</span></div></div>
          <div class="row"><button class="primary" id="pk-free">Open a capture</button><label class="check small"><input type="checkbox" id="pk-freereal"> Real tool mode</label></div></div>
        <div class="sh-card"><h2>⏱ Challenge</h2><p class="muted">Timed packet hunts. Several captures against the clock; two tries per answer. Get a B to unlock the next tier.</p>
          <div class="tiers">${h.chal.tiers.map((t) => {
            const best = h.chal.best[String(t.n)];
            const lock = t.n > h.chal.unlocked;
            return `<button class="tier ${lock ? "locked" : ""}" data-tier="${t.n}" ${lock ? "disabled" : ""}><span class="tl2"><b>${t.n}. ${esc(t.name)}</b>
              <span class="muted small">${t.cases} captures · ${t.minutes} min${t.hints ? "" : " · no hints"}</span></span><span>${best ? `Best ${best.grade} (${best.pct}%)` : lock ? "🔒" : "▶"}</span></button>`;
          }).join("")}</div></div>
        <div class="sh-card"><h2>📂 Open your own capture</h2><p class="muted">Load any .pcap / .pcapng (yours, a TryHackMe download, a Wireshark sample) into the analyzer. No questions - just the tools.</p>
          <input type="file" id="pk-file" accept=".pcap,.pcapng,.cap"></div>
        <div class="sh-card"><h2>🦈 Real tools</h2>${h.tools.wireshark_ok ? `<p class="good small">✔ Wireshark found</p>` : `<p class="warn small">Wireshark not found at the saved path.</p>`}
          <div class="muted small mono">${esc(h.tools.wireshark)}</div><button class="ghost mini" id="pk-totools">Real tools settings</button></div>
      </div></div></div>`;
  $("#pk-resume", el)?.addEventListener("click", () => { P.tab = "work"; draw(P.el); });
  $$(".mis", el).forEach((b) => b.onclick = () => b.classList.contains("done") ? doneMission("soc", "pk:" + b.dataset.mid, b.querySelector("b, .mt, .t")?.textContent || b.textContent.trim().split("\n")[0], () => start({ kind: "story", id: b.dataset.mid, real: $("#pk-realstart", el).checked })) : start({ kind: "story", id: b.dataset.mid, real: $("#pk-realstart", el).checked }));
  $("#pk-free", el).onclick = () => start({ kind: "free", real: $("#pk-freereal", el).checked });
  $$(".tier", el).forEach((b) => b.onclick = async () => {
    if (!(await confirmBox(`Start Challenge tier ${b.dataset.tier}? The clock starts straight away.`, "Start"))) return;
    start({ kind: "challenge", tier: +b.dataset.tier });
  });
  $("#pk-totools", el).onclick = () => { P.tab = "tools"; draw(P.el); };
  $("#pk-file", el).onchange = (e) => uploadFile(e.target.files[0], false);
}

function toTools() { P.tab = "tools"; draw(P.el); }

async function start(body) {
  const cur = P.view?.session;
  if (cur) {
    if (cur.kind === "challenge") { toast("Challenge running", "Finish or leave it first.", "warn"); return; }
    if (cur.kind !== "file" && !(await confirmBox(`Close "${cur.title}"? Answers in it are lost.`, "Close it"))) return;
  }
  if (body.real && !(await needTool("wireshark", { why: "Real tool mode has you investigate in the real Wireshark.", toolsPage: toTools }))) return;
  try {
    await pk("start", body);
    resetWork();
    P.tab = "work";
    draw(P.el);
  } catch (e) { toast("Can't start", e.message, "bad"); }
}

function resetWork() { P.filter = ""; P.applied = ""; P.sel = null; P.detail = null; P.rows = []; P.showLab = false; }

async function uploadFile(f, attach) {
  if (!f) return;
  if (f.size > 40 * 1024 * 1024) { toast("Too big", "Keep it under 40 MB.", "warn"); return; }
  const buf = new Uint8Array(await f.arrayBuffer());
  let bin = "";
  for (let i = 0; i < buf.length; i += 0x8000) bin += String.fromCharCode.apply(null, buf.subarray(i, i + 0x8000));
  try {
    await pk("upload", { name: f.name, b64: btoa(bin), attach });
    resetWork();
    P.tab = "work";
    draw(P.el);
  } catch (e) { toast("Couldn't open it", e.message, "bad"); }
}

// =================================================================== ANALYZER + QUESTIONS
async function drawWork(el) {
  const v = P.view;
  const s = v.session;
  const isLive = v.case.scen === "live";
  toolStrip(P.el, "wireshark", null, false, !!s.real && !P.showLab);
  el.innerHTML = `<div class="pk-work ${s.real && !P.showLab ? "real" : ""}">
    <div class="pk-top">
      <span class="ctx-kind k-${s.kind === "file" ? "free" : s.kind}">${{ story: "STORY", free: "FREE ROAM", challenge: "CHALLENGE", file: "FILE" }[s.kind]}</span>
      <b>${esc(v.case.title || s.title)}</b>
      ${s.ncases > 1 ? `<span class="pk-cases">${v.cases.map((c) => `<button class="mini ${c.i === s.ci ? "on" : ""}" data-ci="${c.i}">Capture ${c.i + 1} <span class="muted">${c.done}/${c.total}</span></button>`).join("")}</span>` : ""}
      ${v.clock ? `<span class="ctx-clock" id="pk-clock"></span>` : ""}
      <span class="grow"></span>
      ${v.case.packets != null ? `<button class="mini" id="pk-ws" title="Write this capture as a .pcap and open it in the real Wireshark">🦈 Open in Wireshark</button>
        <button class="mini ghost" id="pk-save" title="Save the .pcap and show it in File Explorer">💾 .pcap</button>` : ""}
      ${s.kind !== "file" ? `<label class="check small" title="Investigate in the real Wireshark; answer here"><input type="checkbox" id="pk-real" ${s.real ? "checked" : ""}> Real tool mode</label>` : ""}
      <button class="mini danger ghost" id="pk-leave">${s.kind === "challenge" ? "Finish run" : "Close"}</button>
    </div>
    <div class="pk-body ${s.kind === "file" ? "noq" : ""}">
      <div class="pk-ws" id="pk-ws-area"></div>
      ${s.kind === "file" ? "" : `<div class="pk-qs" id="pk-qs"></div>`}
    </div></div>`;
  $$("[data-ci]", el).forEach((b) => b.onclick = async () => { await pk("case", { ci: +b.dataset.ci }); resetWork(); draw(P.el); });
  $("#pk-ws", el)?.addEventListener("click", async () => { if (await needTool("wireshark", { why: "This opens the capture in the real Wireshark.", toolsPage: toTools })) openReal(); });
  if (isLive && !P.liveChecked) { P.liveChecked = true; needTool("wireshark", { why: "This mission captures real traffic on your own PC with Wireshark and Npcap.", toolsPage: toTools }); }
  $("#pk-save", el)?.addEventListener("click", async () => {
    try { const r = await pk("folder"); toast("Saved", r.path, "good", 8000); } catch (e) { toast("Couldn't save", e.message, "bad"); }
  });
  $("#pk-real", el)?.addEventListener("change", async (e) => {
    if (e.target.checked && !(await needTool("wireshark", { why: "Real tool mode has you investigate in the real Wireshark.", toolsPage: toTools }))) { e.target.checked = false; return; }
    await pk("real", { on: e.target.checked }); P.view = await pk("view"); drawWork(el); });
  $("#pk-leave", el).onclick = leave;
  if (v.clock) {
    const until = Date.now() + v.clock.remaining * 1000;
    const tick = () => {
      const left = Math.max(0, Math.round((until - Date.now()) / 1000));
      const c = $("#pk-clock");
      if (!c) { clearInterval(P.clock); return; }
      c.textContent = `⏱ ${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
      c.classList.toggle("bad", left < 60);
      if (left <= 0) { clearInterval(P.clock); timeUp(); }
    };
    tick();
    P.clock = setInterval(tick, 1000);
  }
  const area = $("#pk-ws-area", el);
  if (isLive && !v.case.plan_ready) drawLive(area);
  else if (s.real && !P.showLab) drawRealPanel(area, isLive);
  else drawAnalyzer(area, isLive);
  if (s.kind !== "file") drawQuestions($("#pk-qs", el));
}

async function timeUp() {
  const r = await pk("view");
  P.view = r;
  if (r.ended) showResult(r.ended);
  P.tab = "home";
  draw(P.el);
}

async function leave() {
  const s = P.view.session;
  const msg = s.kind === "challenge" ? "Finish this run now? Unanswered questions score zero." : s.kind === "file" ? "Close this capture?" : "Close this capture? Your answers in it are lost.";
  if (!(await confirmBox(msg, s.kind === "challenge" ? "Finish" : "Close"))) return;
  const r = await pk("leave");
  if (r.result) showResult(r.result);
  P.tab = "home";
  draw(P.el);
}

async function openReal() {
  try {
    const r = await pk("realtool");
    toast("Opening Wireshark", r.path, "good", 7000);
    P.view = await pk("view");
    if ($("#pk-qs")) drawQuestions($("#pk-qs"));
  } catch (e) { toast("Couldn't open Wireshark", e.message, "bad", 9000); }
}

function drawRealPanel(area, isLive) {
  area.innerHTML = `<div class="pk-realbox">
    <h2>🦈 Real tool mode</h2>
    <p>Investigate this capture in the <b>real Wireshark</b>, then answer the questions on the right. Every filter, Follow Stream, Statistics and Export Objects step works exactly as in Packet Lab.</p>
    <div class="row"><button class="primary" id="rt-open">Open in Wireshark</button><button class="ghost" id="rt-folder">Show the .pcap in File Explorer</button>
      <button class="ghost" id="rt-lab">Use the in-game analyzer instead</button></div>
    <div class="pk-tips">
      <h3>Cheat sheet</h3>
      <table class="tbl small"><tr><th>To do this</th><th>In Wireshark</th></tr>
        <tr><td>Filter</td><td>Type in the green "Apply a display filter" bar, Enter</td></tr>
        <tr><td>Whole conversation</td><td>Right-click a packet → Follow → TCP Stream</td></tr>
        <tr><td>Who talks most</td><td>Statistics → Conversations / Endpoints</td></tr>
        <tr><td>What's in here</td><td>Statistics → Protocol Hierarchy</td></tr>
        <tr><td>Pull files out</td><td>File → Export Objects → HTTP / IMF / FTP-DATA</td></tr>
        <tr><td>Field to filter</td><td>Right-click a field → Apply as Filter → Selected</td></tr>
        <tr><td>Odd port</td><td>Analyze → Decode As…</td></tr>
        <tr><td>Time between packets</td><td>View → Time Display Format → Since Previous Displayed Packet</td></tr></table>
    </div>
    <div class="label">Check a filter before you use it</div>
    <div class="row"><input id="rt-f" class="mono" style="flex:1" list="pk-dl" placeholder="e.g. tcp.flags.syn == 1 && tcp.flags.ack == 0"><span id="rt-fs" class="small"></span></div>
    <p class="muted small">Filter objectives count when you test the right filter here (same syntax as Wireshark).</p>
  </div>`;
  $("#rt-open", area).onclick = openReal;
  $("#rt-folder", area).onclick = async () => { try { const r = await pk("folder"); toast("Saved", r.path, "good", 8000); } catch (e) { toast("Couldn't", e.message, "bad"); } };
  $("#rt-lab", area).onclick = () => { P.showLab = true; drawWork(P.el.querySelector("#pk-page")); };
  const inp = $("#rt-f", area);
  inp.onkeydown = async (e) => {
    if (e.key !== "Enter") return;
    const r = await pk("rows", { filter: inp.value, limit: 1 });
    const fs = $("#rt-fs", area);
    if (r.error) { inp.className = "mono bad-f"; fs.innerHTML = `<span class="bad">${esc(r.error)}</span>`; return; }
    inp.className = "mono ok-f";
    fs.innerHTML = `<span class="good">valid · ${r.shown} packets</span>`;
    if (r.newly?.length) { toast("Objective done", "Filter objective complete.", "good"); P.view = await pk("view"); drawQuestions($("#pk-qs")); }
  };
}

// ------------------------------------------------------------------- Live Wire
async function drawLive(area) {
  const lp = await pk("live_plan");
  area.innerHTML = `<div class="pk-realbox">
    <h2>📡 Live Wire - real packets on your PC</h2>
    <p>The game runs a small "legacy portal" on <code>127.0.0.1:${lp.plan_port}</code> (loopback only - nothing leaves this computer) and talks to it: logins, a download, beacons, and DNS questions on UDP ${lp.udp_port}.</p>
    <div class="two">
      <div class="panel"><h3>Option A - capture it yourself (best practice)</h3><ol class="small">
        <li>Open Wireshark. In the interface list pick <b>Adapter for loopback traffic capture</b>.</li>
        <li>In the capture filter box above the list type <code>${esc(lp.filter)}</code>, then start the capture (blue fin).</li>
        <li>Click <b>Send traffic now</b> below and wait for "Done" (about 15 seconds).</li>
        <li>Stop the capture (red square) and answer the questions. File → Save As if you want to keep it.</li>
        <li>Optional: load your saved file here to use the in-game tools too.</li></ol>
        <div class="row"><button class="ghost" id="lv-wsopen" ${lp.wireshark_ok ? "" : "disabled"}>Start Wireshark</button><button class="primary" id="lv-send">Send traffic now</button></div>
        <div class="row small"><span class="muted">Load my capture:</span><input type="file" id="lv-file" accept=".pcap,.pcapng"></div></div>
      <div class="panel"><h3>Option B - capture for me</h3><p class="small">The game runs <b>dumpcap</b> (Wireshark's capture engine) on the loopback adapter with the same filter for ~25 seconds, sends the traffic, then loads the capture here and can open it in Wireshark.</p>
        <button class="primary" id="lv-auto" ${lp.dumpcap ? "" : "disabled"}>Capture for me</button>
        ${lp.dumpcap ? "" : `<p class="warn small">dumpcap.exe wasn't found next to Wireshark.exe - check Real tools.</p>`}</div>
    </div>
    <div class="label">Progress</div><pre class="code" id="lv-log">${esc((lp.status.log || []).join("\n")) || "Waiting…"}</pre>
    <div class="row" id="lv-after"></div>
  </div>`;
  $("#lv-wsopen", area).onclick = async () => { try { await pk("live_open"); } catch (e) { toast("Note", "Start Wireshark from the Start menu or the apps folder, then pick the loopback adapter.", "warn", 8000); } };
  $("#lv-send", area).onclick = async () => { await pk("live_send"); pollLive(area, false); };
  $("#lv-auto", area).onclick = async () => {
    try { await pk("live_capture"); pollLive(area, true); } catch (e) { toast("Can't capture", e.message, "bad", 9000); }
  };
  $("#lv-file", area).onchange = (e) => uploadFile(e.target.files[0], true);
}

function pollLive(area, auto) {
  clearInterval(P.liveTimer);
  P.liveTimer = setInterval(async () => {
    const st = await pk("live_status");
    const log = $("#lv-log", area);
    if (!log) { clearInterval(P.liveTimer); return; }
    log.textContent = `[${st.phase}]${st.iface ? " on " + st.iface : ""}\n` + (st.log || []).join("\n") + (st.error ? "\nERROR: " + st.error : "");
    if (st.done) {
      clearInterval(P.liveTimer);
      if (st.error) { toast("Live capture problem", st.error, "bad", 10000); return; }
      if (!auto) {
        await pk("live_done");
        $("#lv-after", area).innerHTML = `<span class="good">Traffic sent. Stop your Wireshark capture and answer the questions →</span>`;
        P.view = await pk("view");
        drawQuestions($("#pk-qs"));
      } else {
        toast("Captured", "Loaded into the analyzer.", "good");
        P.view = await pk("view");
        drawWork(P.el.querySelector("#pk-page"));
      }
    }
  }, 1000);
}

// ------------------------------------------------------------------- the Wireshark-like analyzer
function drawAnalyzer(area, isLive) {
  const v = P.view;
  area.innerHTML = `
    <div class="ws-tool">
      <div class="ws-menu"><button class="mini" data-m="stats">📊 Statistics ▾</button>
        <div class="ws-drop" id="dd-stats"><button data-st="hierarchy">Protocol Hierarchy</button><button data-st="conversations">Conversations</button><button data-st="endpoints">Endpoints</button><button data-st="io">I/O Graph</button></div></div>
      <div class="ws-menu"><button class="mini" data-m="exp">📦 Export Objects ▾</button>
        <div class="ws-drop" id="dd-exp"><button data-ex="http">HTTP…</button><button data-ex="imf">IMF (email)…</button><button data-ex="ftp-data">FTP-DATA…</button></div></div>
      <button class="mini" id="ws-follow" title="Follow the selected packet's TCP/UDP stream">🔀 Follow stream</button>
      <button class="mini" id="ws-decode">🔧 Decode As…</button>
      <select id="ws-tfmt" class="mini" title="Time display format"><option value="rel">Seconds since first packet</option><option value="delta">Seconds since previous displayed</option><option value="abs">UTC time of day</option></select>
      ${P.showLab && v.session.real ? `<button class="mini ghost" id="ws-back">← Real tool panel</button>` : ""}
    </div>
    <div class="ws-filter"><span class="ws-fl">🔍</span><input id="ws-f" class="mono" list="pk-dl" autocomplete="off" spellcheck="false" placeholder="Apply a display filter … (e.g. http.request, ip.addr == 10.20.1.105, tcp.port == 443)" value="${esc(P.filter)}">
      <button class="mini" id="ws-apply">Apply</button><button class="mini ghost" id="ws-clear" title="Clear">✕</button><span id="ws-ferr" class="ws-ferr"></span></div>
    <div class="ws-panes">
      <div class="ws-list" id="ws-list"><div class="ws-head"><span class="c-no">No.</span><span class="c-t">Time</span><span class="c-s">Source</span><span class="c-d">Destination</span><span class="c-p">Protocol</span><span class="c-l">Length</span><span class="c-i">Info</span></div>
        <div class="ws-scroll" id="ws-scroll"><div class="ws-spacer" id="ws-spacer"></div></div></div>
      <div class="ws-split"><div class="ws-detail" id="ws-detail"><div class="muted pad-s">Select a packet to see its layers.</div></div>
        <div class="ws-hex" id="ws-hex"></div></div>
    </div>
    <div class="ws-status" id="ws-status"></div>`;
  $("#ws-tfmt", area).value = P.tfmt;
  $("#ws-tfmt", area).onchange = (e) => { P.tfmt = e.target.value; loadRows(); };
  const fi = $("#ws-f", area);
  const validate = debounce(async () => {
    const r = await pk("check", { filter: fi.value });
    fi.classList.toggle("ok-f", r.ok && !r.empty);
    fi.classList.toggle("bad-f", !r.ok);
    $("#ws-ferr", area).textContent = r.ok ? "" : r.error;
  }, 250);
  fi.oninput = validate;
  fi.onkeydown = (e) => { if (e.key === "Enter") applyFilter(fi.value); };
  $("#ws-apply", area).onclick = () => applyFilter(fi.value);
  $("#ws-clear", area).onclick = () => { fi.value = ""; applyFilter(""); };
  $$("[data-m]", area).forEach((b) => b.onclick = (e) => {
    e.stopPropagation();
    const dd = $("#dd-" + b.dataset.m, area);
    const open = dd.classList.contains("open");
    $$(".ws-drop", area).forEach((x) => x.classList.remove("open"));
    if (!open) dd.classList.add("open");
  });
  if (!window.__pkDropClose) { window.__pkDropClose = true; document.addEventListener("click", () => $$(".ws-drop").forEach((x) => x.classList.remove("open"))); }
  $$("[data-st]", area).forEach((b) => b.onclick = () => { $$(".ws-drop").forEach((x) => x.classList.remove("open")); showStat(b.dataset.st); });
  $$("[data-ex]", area).forEach((b) => b.onclick = () => { $$(".ws-drop").forEach((x) => x.classList.remove("open")); showObjects(b.dataset.ex); });
  $("#ws-follow", area).onclick = () => followSelected();
  $("#ws-decode", area).onclick = decodeAs;
  $("#ws-back", area)?.addEventListener("click", () => { P.showLab = false; drawWork(P.el.querySelector("#pk-page")); });
  const sc = $("#ws-scroll", area);
  sc.onscroll = () => renderRows();
  sc.tabIndex = 0;
  sc.onkeydown = (e) => {
    if (!P.rows.length || !["ArrowDown", "ArrowUp"].includes(e.key)) return;
    e.preventDefault();
    let i = P.rows.findIndex((r) => r[0] === P.sel);
    i = Math.max(0, Math.min(P.rows.length - 1, i + (e.key === "ArrowDown" ? 1 : -1)));
    selectPacket(P.rows[i][0], true);
  };
  if (P.filter) fi.classList.add("ok-f");
  loadRows().then(() => { if (P.sel) selectPacket(P.sel); });
}

async function applyFilter(f) {
  P.filter = f.trim();
  const r = await loadRows();
  if (!r) return;
  if (P.filter) {
    P.recent = [P.filter, ...P.recent.filter((x) => x !== P.filter)].slice(0, 15);
    localStorage.setItem("pk.recent", JSON.stringify(P.recent));
    fillDatalist();
  }
  S.pkFilter = P.filter;
  if (r.newly?.length) {
    toast("🎯 Objective complete", "That filter shows exactly the right packets.", "good");
    P.view = await pk("view");
    drawQuestions($("#pk-qs"));
  }
}

async function loadRows() {
  const fi = $("#ws-f");
  const r = await pk("rows", { filter: P.filter, limit: 6000, tfmt: P.tfmt === "abs" ? "abs" : "rel" });
  if (r.error) {
    fi?.classList.add("bad-f"); fi?.classList.remove("ok-f");
    $("#ws-ferr").textContent = r.error;
    return null;
  }
  fi?.classList.toggle("ok-f", !!P.filter);
  fi?.classList.remove("bad-f");
  if ($("#ws-ferr")) $("#ws-ferr").textContent = "";
  P.applied = P.filter;
  P.rows = r.rows;
  if (P.tfmt === "delta") {
    let prev = null;
    for (const row of P.rows) { const t = row[1]; row[1] = prev === null ? 0 : t - prev; prev = t; }
  }
  P.total = r.total;
  P.shown = r.shown;
  P.ms = r.ms;
  const sp = $("#ws-spacer");
  if (sp) sp.style.height = P.rows.length * ROW_H + "px";
  const sc = $("#ws-scroll");
  if (sc && !P.rows.some((x) => x[0] === P.sel)) sc.scrollTop = 0;
  renderRows();
  status();
  return r;
}

function fmtTime(t) {
  if (P.tfmt === "abs") return new Date(t * 1000).toISOString().slice(11, 26);
  return t.toFixed(6);
}

function renderRows() {
  const sc = $("#ws-scroll");
  if (!sc) return;
  const first = Math.max(0, Math.floor(sc.scrollTop / ROW_H) - 10);
  const last = Math.min(P.rows.length, first + Math.ceil(sc.clientHeight / ROW_H) + 20);
  $$(".ws-row", sc).forEach((x) => x.remove());
  const frag = document.createDocumentFragment();
  for (let i = first; i < last; i++) {
    const r = P.rows[i];
    const d = document.createElement("div");
    d.className = `ws-row col-${r[7]} ${r[0] === P.sel ? "sel" : ""}`;
    d.style.top = i * ROW_H + "px";
    d.dataset.no = r[0];
    d.innerHTML = `<span class="c-no">${r[0]}</span><span class="c-t">${fmtTime(r[1])}</span><span class="c-s">${esc(r[2])}</span><span class="c-d">${esc(r[3])}</span><span class="c-p">${esc(r[4])}</span><span class="c-l">${r[5]}</span><span class="c-i">${esc(r[6])}</span>`;
    d.onclick = () => selectPacket(r[0]);
    d.ondblclick = () => followSelected();
    frag.appendChild(d);
  }
  sc.appendChild(frag);
  if (!P.rows.length) {
    const d = document.createElement("div");
    d.className = "ws-row muted";
    d.textContent = P.applied ? "No packets match this filter." : "Empty capture.";
    sc.appendChild(d);
  }
}

function status() {
  const st = $("#ws-status");
  if (!st) return;
  st.innerHTML = `<span>Packets: <b>${P.total}</b></span><span>Displayed: <b>${P.shown}</b>${P.total ? ` (${(100 * P.shown / P.total).toFixed(1)}%)` : ""}</span>
    ${P.sel ? `<span>Selected: <b>#${P.sel}</b></span>` : ""}<span class="muted">${esc(P.view.case.name || "")}</span>${P.applied ? `<span class="muted">filter: ${esc(P.applied)}</span>` : ""}`;
}

async function selectPacket(no, scrollInto) {
  P.sel = no;
  $$(".ws-row").forEach((x) => x.classList.toggle("sel", +x.dataset.no === no));
  if (scrollInto) {
    const i = P.rows.findIndex((r) => r[0] === no);
    const sc = $("#ws-scroll");
    if (sc && i >= 0 && (i * ROW_H < sc.scrollTop || i * ROW_H > sc.scrollTop + sc.clientHeight - ROW_H * 2)) sc.scrollTop = i * ROW_H - sc.clientHeight / 2;
  }
  status();
  const d = await pk("detail", { no });
  P.detail = d;
  const row = P.rows.find((r) => r[0] === no);
  S.pkPacket = row ? `#${row[0]} ${row[2]} → ${row[3]} ${row[4]} ${row[6]}` : "";
  drawTree(d);
  drawHex(d.hex, null);
}

function drawTree(d) {
  const box = $("#ws-detail");
  if (!box) return;
  const open = P.openNodes || (P.openNodes = new Set(["Frame"]));
  const fieldIdx = {};
  const node = (n, path) => {
    const key = path + "/" + n.t.split(":")[0].split(",")[0];
    const kids = n.k || [];
    let fi = 0;
    if (n.f) { fieldIdx[n.f] = (fieldIdx[n.f] || 0); fi = fieldIdx[n.f]++; }
    const isOpen = open.has(key);
    return `<div class="tn ${kids.length ? "has" : ""} ${isOpen ? "open" : ""}" data-key="${esc(key)}">
      <div class="tl" ${n.s != null ? `data-s="${n.s}" data-n="${n.n}"` : ""} ${n.f ? `data-f="${esc(n.f)}" data-fi="${fi}"` : ""}>
        <span class="tw">${kids.length ? (isOpen ? "▾" : "▸") : ""}</span><span class="tt">${esc(n.t)}</span>
        ${n.f ? `<span class="tf"><code>${esc(n.f)}</code><button class="mini ghost tfb" title="Apply as Filter → Selected">⊕ Apply as filter</button><button class="mini ghost tfp" title="Prepare as filter (put it in the bar without applying)">✎</button></span>` : ""}</div>
      ${kids.length ? `<div class="tk">${kids.map((k) => node(k, key)).join("")}</div>` : ""}</div>`;
  };
  box.innerHTML = d.tree.map((n) => node(n, "")).join("");
  $$(".tl", box).forEach((l) => l.onclick = (e) => {
    if (e.target.closest(".tfb") || e.target.closest(".tfp")) return;
    const tn = l.parentElement;
    if (tn.classList.contains("has")) {
      tn.classList.toggle("open");
      const k = tn.dataset.key;
      if (tn.classList.contains("open")) open.add(k); else open.delete(k);
      l.querySelector(".tw").textContent = tn.classList.contains("open") ? "▾" : "▸";
    }
    $$(".tl.sel", box).forEach((x) => x.classList.remove("sel"));
    l.classList.add("sel");
    if (l.dataset.s != null) { drawHex(P.detail.hex, [+l.dataset.s, +l.dataset.n]); pk("event", { act: "bytes" }).then(maybeRefreshQs); }
  });
  $$(".tfb, .tfp", box).forEach((b) => b.onclick = async () => {
    const l = b.closest(".tl");
    try {
      const r = await pk("apply", { no: P.sel, field: l.dataset.f, idx: +l.dataset.fi });
      const fi = $("#ws-f");
      fi.value = r.filter;
      if (b.classList.contains("tfb")) applyFilter(r.filter); else fi.focus();
      maybeRefreshQs();
    } catch (e) { toast("Can't", e.message, "warn"); }
  });
}

let qsRefreshing = false;
async function maybeRefreshQs() {
  if (qsRefreshing || !$("#pk-qs")) return;
  qsRefreshing = true;
  const before = JSON.stringify(P.view.skills);
  P.view = await pk("view");
  if (JSON.stringify(P.view.skills) !== before) drawQuestions($("#pk-qs"));
  qsRefreshing = false;
}

function drawHex(hex, range) {
  const box = $("#ws-hex");
  if (!box) return;
  const bytes = hex.match(/../g) || [];
  const [s, n] = range || [-1, 0];
  let out = "";
  for (let off = 0; off < bytes.length; off += 16) {
    const line = bytes.slice(off, off + 16);
    const hx = line.map((b, i) => `<span class="${off + i >= s && off + i < s + n ? "hl" : ""}">${b}</span>`).join(" ");
    const asc = line.map((b, i) => {
      const c = parseInt(b, 16);
      const ch = c >= 32 && c < 127 ? esc(String.fromCharCode(c)) : ".";
      return `<span class="${off + i >= s && off + i < s + n ? "hl" : ""}">${ch}</span>`;
    }).join("");
    out += `<div><span class="ho">${off.toString(16).padStart(4, "0")}</span>  ${hx}${"   ".repeat(16 - line.length)}  <span class="ha">${asc}</span></div>`;
  }
  box.innerHTML = out;
  const h = box.querySelector(".hl");
  if (h) h.scrollIntoView({ block: "nearest" });
}

// ------------------------------------------------------------------- follow / stats / objects / decode-as
async function followSelected() {
  if (!P.detail?.stream) { toast("Pick a packet", "Select a TCP or UDP packet first.", "warn"); return; }
  const [kind, id] = P.detail.stream;
  try {
    const r = await pk("follow", { kind, id });
    let mode = "ascii";
    const render = () => r.chunks.map((c) => mode === "ascii" ? `<span class="fs-${c.d}">${esc(c.text)}</span>` :
      `<span class="fs-${c.d}">${esc((c.hex.match(/.{1,32}/g) || []).map((l) => l.match(/../g).join(" ")).join("\n"))}\n</span>`).join("");
    const box = modal(`<h2>Follow ${kind.toUpperCase()} Stream (${r.filter})</h2>
      <div class="muted small"><span class="fs-0">■ ${esc(r.client)} (client)</span> → <span class="fs-1">■ ${esc(r.server)} (server)</span> · ${r.bytes[0]} client bytes, ${r.bytes[1]} server bytes · ${r.chunks.length} turns</div>
      <pre class="fs-pre" id="fs-pre">${render()}</pre>
      <div class="row"><select id="fs-mode"><option value="ascii">ASCII</option><option value="hex">Hex</option></select><span class="grow"></span>
        <button class="ghost" id="fs-close">Back</button><button class="primary" id="fs-filter">Filter this stream</button></div>`, { wide: true });
    $("#fs-mode", box).onchange = (e) => { mode = e.target.value; $("#fs-pre", box).innerHTML = render(); };
    $("#fs-close", box).onclick = closeModal;
    $("#fs-filter", box).onclick = () => { closeModal(); $("#ws-f").value = r.filter; applyFilter(r.filter); };
    maybeRefreshQs();
  } catch (e) { toast("Can't follow", e.message, "warn"); }
}

async function showStat(what, kind = "ipv4", useFilter = false) {
  try {
    const r = await pk("stat", { what, kind, filter: useFilter ? P.applied : "" });
    const titles = { hierarchy: "Protocol Hierarchy", conversations: "Conversations", endpoints: "Endpoints", io: "I/O Graph" };
    let body = "";
    if (what === "hierarchy") {
      body = `<table class="tbl small"><tr><th>Protocol</th><th>% packets</th><th>Packets</th><th>Bytes</th></tr>${r.rows.map((x) =>
        `<tr><td style="padding-left:${10 + x.depth * 16}px">${esc(x.name)} <code>${esc(x.proto)}</code></td><td><span class="bar" style="width:120px;display:inline-block"><i style="width:${x.pct}%"></i></span> ${x.pct}%</td><td>${x.packets}</td><td>${x.bytes}</td></tr>`).join("")}</table>`;
    } else if (what === "io") {
      const max = Math.max(1, ...r.all);
      const W = 900, H = 220, bw = W / r.all.length;
      body = `<svg viewBox="0 0 ${W} ${H + 24}" class="io-svg">${r.all.map((c, i) => `<rect x="${i * bw}" y="${H - H * c / max}" width="${Math.max(1, bw - 1)}" height="${H * c / max}" class="io-all"><title>${(i * r.step).toFixed(2)}s: ${c} packets</title></rect>`).join("")}
        ${r.match.map((c, i) => `<rect x="${i * bw}" y="${H - H * c / max}" width="${Math.max(1, bw - 1)}" height="${H * c / max}" class="io-m"><title>${c} matching</title></rect>`).join("")}
        <text x="0" y="${H + 18}" class="io-t">0 s</text><text x="${W - 80}" y="${H + 18}" class="io-t">${(r.all.length * r.step).toFixed(0)} s</text><text x="${W / 2 - 60}" y="${H + 18}" class="io-t">max ${max} packets per ${r.step}s</text></svg>
        <p class="muted small">Gray = all packets per ${r.step}s. Green = packets matching your current filter${P.applied ? ` (<code>${esc(P.applied)}</code>)` : " (apply a filter to compare)"}.</p>`;
    } else {
      const cols = what === "conversations"
        ? [["a", "Address A"], ["b", "Address B"], ["packets", "Packets"], ["bytes", "Bytes"], ["ab_pk", "Pkts A→B"], ["ab_bytes", "Bytes A→B"], ["ba_pk", "Pkts B→A"], ["ba_bytes", "Bytes B→A"], ["start", "Rel start"], ["duration", "Duration"]]
        : [["addr", "Address"], ["packets", "Packets"], ["bytes", "Bytes"], ["tx_pk", "Tx pkts"], ["tx_bytes", "Tx bytes"], ["rx_pk", "Rx pkts"], ["rx_bytes", "Rx bytes"]];
      body = `<div class="row">${["eth", "ipv4", "tcp", "udp"].map((k) => `<button class="mini ${k === kind ? "on" : ""}" data-k="${k}">${{ eth: "Ethernet", ipv4: "IPv4", tcp: "TCP", udp: "UDP" }[k]}</button>`).join("")}
        <label class="check small"><input type="checkbox" id="st-lim" ${useFilter ? "checked" : ""}> Limit to display filter</label><span class="muted small">${r.count} rows · click a header to sort${what === "conversations" && kind !== "eth" && kind !== "ipv4" ? " · click a row to filter it" : ""}</span></div>
        <div class="st-wrap"><table class="tbl small sortable" id="st-t"><tr>${cols.map(([k, l]) => `<th data-c="${k}">${l}</th>`).join("")}</tr>${r.rows.map((x, i) => `<tr class="click" data-i="${i}">${cols.map(([k]) => `<td>${esc(x[k])}</td>`).join("")}</tr>`).join("")}</table></div>`;
    }
    const box = modal(`<h2>${titles[what]}</h2>${body}<div class="row end"><button class="ghost" id="st-close">Close</button></div>`, { wide: true });
    $("#st-close", box).onclick = closeModal;
    $$("[data-k]", box).forEach((b) => b.onclick = () => showStat(what, b.dataset.k, $("#st-lim", box)?.checked));
    $("#st-lim", box)?.addEventListener("change", (e) => showStat(what, kind, e.target.checked));
    const t = $("#st-t", box);
    if (t) {
      $$("th", t).forEach((th) => th.onclick = () => {
        const c = th.dataset.c;
        const desc = th.dataset.dir !== "desc";
        r.rows.sort((a, b) => (typeof a[c] === "number" ? a[c] - b[c] : String(a[c]).localeCompare(String(b[c]))) * (desc ? -1 : 1));
        showSorted(t, r.rows, c, desc);
      });
      bindConvRows(t, r.rows, what, kind);
    }
    maybeRefreshQs();
  } catch (e) { toast("Statistics", e.message, "warn"); }
}

function showSorted(t, rows, c, desc) {
  const cols = [...t.querySelectorAll("th")].map((th) => th.dataset.c);
  t.innerHTML = `<tr>${[...t.querySelectorAll("th")].map((th) => `<th data-c="${th.dataset.c}" ${th.dataset.c === c ? `data-dir="${desc ? "desc" : "asc"}"` : ""}>${th.textContent.replace(/ [▲▼]$/, "")}${th.dataset.c === c ? (desc ? " ▼" : " ▲") : ""}</th>`).join("")}</tr>` +
    rows.map((x, i) => `<tr class="click" data-i="${i}">${cols.map((k) => `<td>${esc(x[k])}</td>`).join("")}</tr>`).join("");
  $$("th", t).forEach((th) => th.onclick = () => {
    const cc = th.dataset.c;
    const d = th.dataset.dir !== "desc";
    rows.sort((a, b) => (typeof a[cc] === "number" ? a[cc] - b[cc] : String(a[cc]).localeCompare(String(b[cc]))) * (d ? -1 : 1));
    showSorted(t, rows, cc, d);
  });
  bindConvRows(t, rows);
}

function bindConvRows(t, rows, what, kind) {
  t.dataset.what = what || t.dataset.what || "";
  t.dataset.kind = kind || t.dataset.kind || "";
  const K = t.dataset.kind;
  $$("tr.click", t).forEach((tr) => tr.onclick = () => {
    const x = rows[+tr.dataset.i];
    let f = "";
    const ip = (s) => String(s).split(":")[0];
    const port = (s) => String(s).split(":")[1];
    if (x.a !== undefined) {
      if ((K === "tcp" || K === "udp") && x.stream != null) f = `${K}.stream eq ${x.stream}`;
      else if (K === "ipv4") f = `ip.addr == ${x.a} && ip.addr == ${x.b}`;
      else if (K === "eth") f = `eth.addr == ${x.a} && eth.addr == ${x.b}`;
    } else if (x.addr) {
      if (K === "ipv4") f = `ip.addr == ${x.addr}`;
      else if (K === "eth") f = `eth.addr == ${x.addr}`;
      else f = `ip.addr == ${ip(x.addr)} && ${K}.port == ${port(x.addr)}`;
    }
    if (!f) return;
    closeModal();
    $("#ws-f").value = f;
    applyFilter(f);
  });
}

async function showObjects(kind) {
  try {
    const r = await pk("objects", { kind });
    const box = modal(`<h2>Export Objects - ${kind.toUpperCase()}</h2><div id="ob-info"></div>
      ${r.rows.length ? `<div class="st-wrap" style="max-height:48vh"><table class="tbl small"><tr><th>Packet</th><th>Host / sender</th><th>Content type</th><th>Size</th><th>Filename</th><th></th></tr>${r.rows.map((o) =>
        `<tr><td>${o.no}</td><td>${esc(o.host)}</td><td>${esc(o.ctype)}</td><td>${o.size} bytes</td><td><b>${esc(o.name)}</b></td>
         <td class="nowrap"><button class="mini" data-info="${o.id}">🔎 Inspect / hash</button><button class="mini ghost" data-save="${o.id}">💾 Save</button></td></tr>`).join("")}</table></div>`
        : `<p class="muted">No ${kind.toUpperCase()} objects in this capture.</p>`}
      <p class="muted small">Never run files carved from traffic. Real Wireshark: File → Export Objects → ${kind.toUpperCase()} → Save, then <code>Get-FileHash .\\file -Algorithm SHA256</code> in PowerShell.</p>
      <div class="row end"><button class="ghost" id="ob-close">Close</button></div>`, { wide: true });
    $("#ob-close", box).onclick = closeModal;
    $$("[data-info]", box).forEach((b) => b.onclick = async () => {
      const o = await pk("object_info", { kind, id: b.dataset.info });
      $("#ob-info", box).innerHTML = `<div class="panel"><b>${esc(o.name)}</b> · ${o.size} bytes<br>
        <span class="muted">First bytes (magic number):</span> <code>${esc(o.head)}</code><br>
        <span class="muted">SHA-256:</span> <code class="sel-all">${o.sha256}</code><br><span class="muted">MD5:</span> <code class="sel-all">${o.md5}</code>
        <div class="label">Preview (as text)</div><pre class="code" style="max-height:180px">${esc(o.preview)}</pre></div>`;
    });
    $$("[data-save]", box).forEach((b) => b.onclick = async () => {
      const o = await pk("object_save", { kind, id: b.dataset.save });
      toast("Saved", `${o.path} - ${o.note}`, "good", 9000);
    });
    maybeRefreshQs();
  } catch (e) { toast("Export Objects", e.message, "warn"); }
}

function decodeAs() {
  const cur = P.view.session.decode_as || {};
  const rows = Object.entries(cur);
  const sel = P.detail;
  const box = modal(`<h2>Decode As…</h2>
    <p class="muted small">Tell the dissector what's really on a port - for protocols running on non-standard ports. Real Wireshark: Analyze → Decode As….</p>
    <table class="tbl small" id="da-t"><tr><th>Field</th><th>Port</th><th>Current</th><th></th></tr>
      ${rows.map(([k, v]) => `<tr><td>${k.split(":")[0]}.port</td><td>${k.split(":")[1]}</td><td>${v.toUpperCase()}</td><td><button class="mini ghost" data-del="${k}">✕</button></td></tr>`).join("")}</table>
    <div class="row"><select id="da-p"><option value="tcp">TCP port</option><option value="udp">UDP port</option></select><input id="da-n" type="number" min="1" max="65535" style="width:110px" placeholder="port">
      <select id="da-as">${["http", "tls", "dns", "ftp", "smtp", "telnet", "ssh", "ntp", "dhcp", "llmnr"].map((x) => `<option value="${x}">${x.toUpperCase()}</option>`).join("")}</select>
      <button class="primary" id="da-add">Add</button></div>
    <div class="row end"><button class="ghost" id="da-close">Close</button></div>`);
  if (sel?.stream) $("#da-p", box).value = sel.stream[0];
  const save = async (m) => { await pk("decode_as", { map: m }); P.view = await pk("view"); closeModal(); await loadRows(); if (P.sel) selectPacket(P.sel); maybeRefreshQs(); };
  $("#da-add", box).onclick = () => { const n = +$("#da-n", box).value; if (!n) return; save({ ...cur, [`${$("#da-p", box).value}:${n}`]: $("#da-as", box).value }); };
  $$("[data-del]", box).forEach((b) => b.onclick = () => { const m = { ...cur }; delete m[b.dataset.del]; save(m); });
  $("#da-close", box).onclick = closeModal;
}

// ------------------------------------------------------------------- questions panel
function drawQuestions(box) {
  if (!box) return;
  const v = P.view;
  const s = v.session;
  const sm = v.summary;
  const m = v.mission;
  box.innerHTML = `<div class="q-head"><div class="q-prog"><b>${sm.done}/${sm.all}</b> done · ${sm.earned}/${sm.total} pts<span class="bar"><i style="width:${sm.all ? 100 * sm.done / sm.all : 0}%"></i></span></div>
      <button class="primary" id="q-finish" ${s.kind === "story" && !sm.complete ? "disabled" : ""}>${s.kind === "story" ? "🏁 Finish mission" : s.kind === "challenge" ? "🏁 Finish run" : "🏁 Done - score it"}</button></div>
    ${m ? `<div class="q-brief"><b>${esc(m.id)} · ${esc(s.title)}</b><p>${esc(m.brief)}</p>${v.case.brief ? `<p class="muted small">${esc(v.case.brief)}</p>` : ""}
      <div class="row small"><a href="#" id="q-lesson">📘 Lesson</a><a href="#" id="q-guide">🧭 Step-by-step guide</a></div></div>`
      : `<div class="q-brief"><p>${esc(v.case.brief || "")}</p>${v.case.cat ? `<span class="tag">${esc(v.case.cat)}</span>` : ""}</div>`}
    ${v.skills.length ? `<div class="label">Skills</div>${v.skills.map((k) => `<div class="q-skill ${k.done ? "done" : ""}"><span>${k.done ? "✅" : k.type === "FLT" ? "🔍" : "🛠️"}</span><div>${esc(k.text)}${!k.done && k.hint ? `<div class="muted small">${esc(k.hint)}</div>` : ""}</div></div>`).join("")}` : ""}
    <div class="label">Questions</div>
    ${v.questions.map((q, i) => qCard(q, i)).join("") || `<p class="muted small">No questions yet.</p>`}`;
  $("#q-finish", box).onclick = finish;
  $("#q-lesson", box)?.addEventListener("click", (e) => { e.preventDefault(); openLesson(m.learn); });
  $("#q-guide", box)?.addEventListener("click", (e) => { e.preventDefault(); openGuide(m.id); });
  $$(".q-card", box).forEach((c) => {
    const id = c.dataset.q;
    const inp = $(".q-in", c);
    const submit = async () => {
      let val = inp ? inp.value : ($("input[type=radio]:checked", c)?.value || "");
      if (!val.trim()) return;
      try {
        const r = await pk("answer", { qid: id, answer: val });
        if (r.ok) toast("✔ Correct", "", "good", 2500);
        else toast("✘ Not right", r.nudge || (r.answer ? "Out of tries." : "Try again - hints cost a few points."), "bad", 3500);
        P.view = await pk("view");
        drawQuestions(box);
      } catch (e) { toast("Answer", e.message, "warn"); }
    };
    $(".q-go", c)?.addEventListener("click", submit);
    inp?.addEventListener("keydown", (e) => { if (e.key === "Enter") submit(); });
    $(".q-hint", c)?.addEventListener("click", async () => {
      try { await pk("hint", { qid: id }); P.view = await pk("view"); drawQuestions(box); } catch (e) { toast("Hint", e.message, "warn"); }
    });
    $(".q-reveal", c)?.addEventListener("click", async () => {
      if (!(await confirmBox("Show the answer? This question then scores 0.", "Show it"))) return;
      await pk("reveal", { qid: id });
      P.view = await pk("view");
      drawQuestions(box);
    });
    $(".q-usef", c)?.addEventListener("click", () => {
      const f = c.dataset.f;
      if ($("#ws-f")) { $("#ws-f").value = f; applyFilter(f); } else if ($("#rt-f")) $("#rt-f").value = f;
    });
  });
}

function qCard(q, i) {
  const input = q.kind === "choice"
    ? `<div class="q-ch">${q.choices.map((c) => `<label><input type="radio" name="qc-${q.id}" value="${esc(c)}" ${q.done ? "disabled" : ""} ${q.given === c ? "checked" : ""}> ${esc(c)}</label>`).join("")}</div>`
    : `<input class="q-in mono" ${q.done ? "disabled" : ""} placeholder="${{ ip: "IP address, e.g. 10.20.1.105", int: "a number", list: "e.g. 22, 80, 443", mac: "MAC, e.g. aa:bb:cc:dd:ee:ff", prefix: "first 12+ hex characters" }[q.kind] || "your answer"}" value="${esc(q.given || "")}">`;
  return `<div class="q-card ${q.ok ? "ok" : q.revealed ? "rev" : q.tries ? "tried" : ""}" data-q="${q.id}" ${q.filter ? `data-f="${esc(q.filter)}"` : ""}>
    <div class="q-t"><span class="q-n">${i + 1}</span><span>${esc(q.q)}</span><span class="q-pts muted small">${q.done ? `${q.earned}/${q.pts}` : `${q.pts} pts`}</span></div>
    ${input}
    ${q.hints.map((h) => `<div class="q-h">💡 ${esc(h)}</div>`).join("")}
    ${q.done ? `<div class="q-a">${q.ok ? "✔" : "👁"} <b>${esc(q.answer)}</b>${q.explain ? `<div class="small">${esc(q.explain)}</div>` : ""}
      ${q.filter ? `<div class="small">Filter: <code>${esc(q.filter)}</code> <button class="mini ghost q-usef">use it</button></div>` : ""}</div>`
    : `<div class="row q-btns"><button class="mini primary q-go">Submit</button>
        ${q.hints_total > q.hints.length ? `<button class="mini ghost q-hint">💡 Hint (${q.hints.length}/${q.hints_total})</button>` : ""}
        ${P.view.session.kind !== "challenge" ? `<button class="mini ghost q-reveal">👁 Show answer</button>` : ""}
        ${q.tries ? `<span class="small bad">${q.tries} wrong</span>` : ""}</div>`}
  </div>`;
}

async function finish() {
  const s = P.view.session;
  const sm = P.view.summary;
  if (!sm.complete && !(await confirmBox(`${sm.all - sm.done} item(s) still open. Score it anyway?`, "Score it"))) return;
  try {
    const r = await pk("finish");
    showResult(r);
    P.tab = "home";
    resetWork();
    draw(P.el);
  } catch (e) { toast("Not yet", e.message, "warn"); }
}

function showResult(r) {
  const head = r.kind === "story" ? `${"★".repeat(r.stars)}${"☆".repeat(3 - r.stars)} ${r.pct}%`
    : r.kind === "challenge" ? `Grade ${r.grade} · ${r.pct}%${r.forced ? " (time / finished early)" : ""}` : `${r.pct}%`;
  const box = modal(`<h2>${esc(r.title)} - ${head}</h2>
    <p>${r.earned}/${r.total} points · +${r.xp} XP${r.kind === "free" ? ` · level ${r.rating} (${r.delta >= 0 ? "+" : ""}${r.delta}) ${esc(r.level)}` : ""}${r.unlocked ? ` · 🔓 Tier ${r.unlocked} unlocked` : ""}</p>
    ${r.debrief ? `<blockquote>${esc(r.debrief)}</blockquote>` : ""}
    <details ${r.kind !== "story" ? "open" : ""}><summary>Review every question</summary>
      ${r.review.map((x) => `<div class="rv ${x.ok ? "ok" : "no"}"><b>${x.ok ? "✔" : "✘"} ${esc(x.q)}</b><div class="small">Answer: <b>${esc(x.answer)}</b>${x.given && !x.ok ? ` · you said: ${esc(x.given)}` : ""}</div>
        ${x.explain ? `<div class="small muted">${esc(x.explain)}</div>` : ""}${x.filter ? `<div class="small">Filter: <code>${esc(x.filter)}</code></div>` : ""}</div>`).join("")}</details>
    <div class="row end">${r.kind === "free" ? `<button class="primary" id="rs-next">Next capture ▶</button>` : ""}${r.next ? `<button class="primary" id="rs-next-m">Next mission ▶</button>` : ""}<button class="ghost" id="rs-close">Close</button></div>`, { wide: true });
  $("#rs-close", box).onclick = closeModal;
  $("#rs-next", box)?.addEventListener("click", () => { closeModal(); start({ kind: "free" }); });
  $("#rs-next-m", box)?.addEventListener("click", () => { closeModal(); start({ kind: "story", id: r.next }); });
}

// =================================================================== LEARN
async function drawLearn(el, arg) {
  const cat = await pk("learn_catalog");
  el.innerHTML = `<div class="pk-learn"><aside class="pk-lnav"><div class="label">Lessons</div>${cat.lessons.map((l) => `<button class="mini ghost ln" data-l="${l.id}">${esc(l.title)}</button>`).join("")}
      <div class="label">Reference</div><button class="mini ghost" id="ln-fields">Filter field reference</button><button class="mini ghost" id="ln-ports">Ports to know</button>
      <div class="label">Mission guides</div><button class="mini ghost" id="ln-guides">All mission guides</button></aside>
    <section class="pk-lbody pad" id="ln-body"></section></div>`;
  const body = $("#ln-body", el);
  const show = async (id) => {
    const l = await pk("learn", { id });
    $$(".ln", el).forEach((b) => b.classList.toggle("on", b.dataset.l === id));
    body.innerHTML = `<h1>${esc(l.title)}</h1><div class="md">${md(l.body)}</div>`;
  };
  $$(".ln", el).forEach((b) => b.onclick = () => show(b.dataset.l));
  $("#ln-fields", el).onclick = () => {
    body.innerHTML = `<h1>Display filter fields</h1><p class="muted">Every field Packet Lab knows - same names as Wireshark. Click a name to copy it.</p>
      <input id="ln-q" placeholder="search… (e.g. dns, port, user agent)" style="width:320px"><table class="tbl small" id="ln-ft"></table>`;
    const fill = () => {
      const q = $("#ln-q", body).value.toLowerCase();
      $("#ln-ft", body).innerHTML = `<tr><th>Field</th><th>Type</th><th>Meaning</th></tr>` + cat.fields.filter((f) => !q || (f.name + " " + f.desc).toLowerCase().includes(q))
        .map((f) => `<tr class="click" data-n="${esc(f.name)}"><td><code>${esc(f.name)}</code></td><td>${esc(f.type)}</td><td>${esc(f.desc)}</td></tr>`).join("");
      $$("tr.click", body).forEach((tr) => tr.onclick = () => { navigator.clipboard?.writeText(tr.dataset.n); toast("Copied", tr.dataset.n, "good", 1500); });
    };
    $("#ln-q", body).oninput = fill;
    fill();
  };
  $("#ln-ports", el).onclick = () => {
    body.innerHTML = `<h1>Ports to know</h1><table class="tbl small"><tr><th>Port</th><th>Service</th></tr>${cat.ports.map(([p, s]) => `<tr><td>${p}</td><td>${esc(s)}</td></tr>`).join("")}</table>`;
  };
  $("#ln-guides", el).onclick = async () => {
    const h = await pk("hub");
    body.innerHTML = `<h1>Mission guides</h1><p class="muted">Full walkthroughs with the filters to use. Answers are hidden until you open them.</p>` + h.chapters.map((c) =>
      `<h3>Chapter ${c.n}: ${esc(c.title)}</h3>${c.missions.map((m) => `<button class="mini ghost" data-g="${m.id}">${m.id} ${esc(m.title)}</button>`).join(" ")}`).join("");
    $$("[data-g]", body).forEach((b) => b.onclick = () => openGuide(b.dataset.g));
  };
  show(arg?.lesson || cat.lessons[0].id);
}

async function openLesson(id) {
  const l = await pk("learn", { id });
  const box = modal(`<h1>${esc(l.title)}</h1><div class="md">${md(l.body)}</div><div class="row end"><button class="ghost" id="ls-c">Close</button></div>`, { wide: true });
  $("#ls-c", box).onclick = closeModal;
}

async function openGuide(id) {
  const g = await pk("guide", { id });
  const box = modal(`<h1>Guide ${esc(g.id)}: ${esc(g.title)}</h1><p>${esc(g.brief)}</p>
    ${g.steps.length ? `<div class="label">Steps</div><ol>${g.steps.map((x) => `<li>${esc(x)}</li>`).join("")}</ol>` : ""}
    ${g.skills.length ? `<div class="label">Skill objectives</div><ul>${g.skills.map((k) => `<li>${esc(k.text)}${k.model ? ` - <details style="display:inline"><summary>filter</summary><code>${esc(k.model)}</code></details>` : ""}${k.hint ? ` <span class="muted">(${esc(k.hint)})</span>` : ""}</li>`).join("")}</ul>` : ""}
    <div class="label">Questions</div>${g.questions.map((q, i) => `<div class="panel small"><b>${i + 1}. ${esc(q.q)}</b>
      ${q.hints.map((h) => `<div>💡 ${esc(h)}</div>`).join("")}${q.filter ? `<div>Filter: <code>${esc(q.filter)}</code></div>` : ""}
      ${q.answer != null ? `<details><summary>Answer</summary><b>${esc(q.answer)}</b><div class="muted">${esc(q.explain)}</div></details>` : `<div class="muted">${esc(q.explain || "The answer comes from your own live capture.")}</div>`}</div>`).join("")}
    <blockquote>${esc(g.debrief)}</blockquote><div class="row end"><button class="ghost" id="gd-c">Close</button></div>`, { wide: true });
  $("#gd-c", box).onclick = closeModal;
}

// =================================================================== DRILLS
async function drawDrills(el) {
  const h = await pk("hub");
  let active = null;
  try { active = await pk("drill_view"); } catch (e) { active = null; }
  if (active && !active.none) return drawDrill(el, active);
  el.innerHTML = `<div class="pad"><h1>🔥 Packet drills</h1><p class="muted">Short, untimed reps. The filter drill is graded by the packets your filter shows - just like the real thing.</p>
    <div class="pk-drills">${Object.entries(h.drill_kinds).map(([k, d]) => `<div class="sh-card"><h3>${esc(d.title)}</h3><p class="muted small">${esc(d.desc)}</p><button class="primary" data-k="${k}">Start</button></div>`).join("")}</div>
    ${h.drills.length ? `<div class="label">Recent</div><table class="tbl small"><tr><th>Drill</th><th>Score</th><th>When</th></tr>${h.drills.map((x) => `<tr><td>${esc(x.title)}</td><td>${x.pct}%</td><td>${esc(x.date)}</td></tr>`).join("")}</table>` : ""}</div>`;
  $$("[data-k]", el).forEach((b) => b.onclick = async () => { drawDrill(el, await pk("drill_start", { kind: b.dataset.k })); });
}

function drawDrill(el, dv) {
  const done = dv.items.filter((x) => x.done).length;
  el.innerHTML = `<div class="pad"><div class="page-h"><h1>🔥 ${esc(dv.title)}</h1><span class="muted">${done}/${dv.items.length}</span><span class="grow"></span>
      <button class="primary" id="dr-fin">Finish</button></div>
    ${dv.kind === "filters" ? `<p class="muted small">Write each filter against the practice capture (a malware-download day at the office). Press Preview to see how many packets it shows.</p>` : ""}
    ${dv.items.map((it, i) => `<div class="q-card ${it.done ? (it.ok ? "ok" : "rev") : ""}" data-i="${i}"><div class="q-t"><span class="q-n">${i + 1}</span><span>${esc(it.q)}</span></div>
      ${it.kind === "filter" ? `<div class="row"><input class="mono dr-in" style="flex:1" list="pk-dl" ${it.done ? "disabled" : ""} value="${esc(it.given || "")}" placeholder="display filter">
        ${it.done ? "" : `<button class="mini ghost dr-prev">Preview</button><button class="mini primary dr-go">Submit</button>`}<span class="small dr-pv"></span></div>`
      : `<div class="q-ch">${it.choices.map((c) => `<label><input type="radio" name="dr-${i}" value="${esc(c)}" ${it.done ? "disabled" : ""} ${it.given === c ? "checked" : ""}> <code>${esc(c)}</code></label>`).join("")}</div>
        ${it.done ? "" : `<button class="mini primary dr-go">Submit</button>`}`}
      ${it.done ? `<div class="q-a">${it.ok ? "✔" : "✘"} ${it.ok ? "" : `Model: <code>${esc(it.answer)}</code>`} ${esc(it.info || "")}</div>` : ""}</div>`).join("")}</div>`;
  $("#dr-fin", el).onclick = async () => {
    const r = await pk("drill_finish");
    toast("Drill done", `${r.good}/${r.n} (${r.pct}%) · +${r.xp} XP`, r.pct >= 80 ? "good" : "warn");
    drawDrills(el);
  };
  $$(".q-card", el).forEach((c) => {
    const i = +c.dataset.i;
    $(".dr-prev", c)?.addEventListener("click", async () => {
      const r = await pk("drill_rows", { filter: $(".dr-in", c).value });
      $(".dr-pv", c).innerHTML = r.error ? `<span class="bad">${esc(r.error)}</span>` : `<span class="good">${r.shown} packets</span>`;
    });
    $(".dr-go", c)?.addEventListener("click", async () => {
      const val = $(".dr-in", c)?.value ?? ($("input[type=radio]:checked", c)?.value || "");
      if (!val) return;
      drawDrill(el, await pk("drill_answer", { i, answer: val }));
    });
  });
}

const whereTxt = (w) => ({ "saved path": "the path you saved", "game folder": "the game's apps folder", installed: "its normal install folder" }[w] || "");
// =================================================================== REAL TOOLS
async function drawTools(el) {
  const t = await pk("tools");
  el.innerHTML = `<div class="pad pk-tools"><h1>🦈 Real tools</h1>
    <p class="muted">Optional. Packet Lab can hand any capture to the real Wireshark, and capture live traffic with dumpcap. Everything else works without it.
      The game finds Wireshark by itself if it's installed in the normal place - you only need a path here if you put it somewhere else.</p>
    ${t.wireshark_ok ? "" : `<div class="panel"><h3>Get Wireshark (free)</h3><ol class="small">
      <li>Open <a href="#" data-open="${esc(t.downloads.wireshark)}">wireshark.org/download.html</a> in your web browser and download the <b>Windows x64 Installer</b>.</li>
      <li>Run it and click <b>Next</b> through the steps. Keep the install folder as it is (<code>C:\\Program Files\\Wireshark</code>).</li>
      <li>When it offers <b>Npcap</b>, leave it ticked and install it - live capture needs it. In Npcap's own installer, tick
        <b>Support loopback traffic</b> (for the Live Wire mission).</li>
      <li>Come back to this page: it should say <b>✔ found</b>. If not, press <b>Check again</b>.</li></ol></div>`}
    <div class="panel"><div class="label">Wireshark.exe</div>
      <div class="row"><input id="tl-ws" class="mono" style="flex:1" value="${esc(t.wireshark)}"><span>${t.wireshark_ok ? `<span class="good">✔ found${t.wireshark_where ? " in " + whereTxt(t.wireshark_where) : ""}</span>` : `<span class="bad">✘ not found</span>`}</span></div>
      <div class="small muted">dumpcap (for live capture): ${t.dumpcap ? `<span class="good">${esc(t.dumpcap)}</span>` : "<span class='warn'>not found next to Wireshark.exe</span>"}</div>
      <div class="label">Autopsy (used by the Digital Forensics mode)</div>
      <div class="row"><input id="tl-au" class="mono" style="flex:1" value="${esc(t.autopsy)}"><span>${t.autopsy_ok ? `<span class="good">✔ found${t.autopsy_where ? " in " + whereTxt(t.autopsy_where) : ""}</span>` : `<span class="muted">not found</span>`}</span></div>
      <div class="row"><button class="primary" id="tl-save">Save paths</button><button class="ghost" id="tl-reset">Find them automatically</button><button class="ghost" id="tl-check">Check again</button></div></div>
    <div class="panel"><h3>How it fits together</h3><ul class="small">
      <li><b>Open in Wireshark</b> (Analyzer toolbar) writes the current capture to <code>save\\soc\\pcaps</code> and starts Wireshark with it.</li>
      <li><b>Real tool mode</b> (tick it when you start, or in the Analyzer bar) hides the in-game analyzer: you investigate in Wireshark and answer in the game.</li>
      <li><b>Live Wire</b> (Story 8-5) captures real loopback traffic with Npcap's <i>Adapter for loopback traffic capture</i>.</li>
      <li>Your own captures: Packet Lab home → <i>Open your own capture</i>.</li></ul></div></div>`;
  $("#tl-save", el).onclick = async () => {
    try { await pk("tools_set", { wireshark_path: $("#tl-ws", el).value, autopsy_path: $("#tl-au", el).value }); toast("Saved", "", "good"); drawTools(el); }
    catch (e) { toast("Not saved", e.message, "bad"); }
  };
  $("#tl-reset", el).onclick = async () => { await pk("tools_set", { wireshark_path: "", autopsy_path: "" }); drawTools(el); };
  $("#tl-check", el).onclick = () => drawTools(el);
  $$("[data-open]", el).forEach((a) => a.onclick = (e) => { e.preventDefault(); api("/api/core/open", { url: a.dataset.open }).catch((x) => toast("Link", x.message, "bad")); });
}
