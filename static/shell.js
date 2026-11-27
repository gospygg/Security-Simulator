// Security Simulator shell: mode tabs, home, stats, settings. It hosts the modes but holds none of their content.
import { $, $$, api, esc, toast, modal, closeModal, confirmBox, typedConfirm } from "/static/core.js";

const SHELL = { modes: [], settings: {}, current: null, mounted: null };

async function boot() {
  const r = await api("/api/core/modes");
  SHELL.modes = r.modes;
  SHELL.settings = r.settings || {};
  drawTabs();
  $("#brand").onclick = () => go("home");
  $("#tb-stats").onclick = () => go("stats");
  $("#tb-settings").onclick = () => go("settings");
  $("#tb-help").onclick = () => openManual(helpAnchor());
  $("#tb-manual").onclick = () => openManual("");
  $("#mo-close").onclick = closeManual;
  $("#mo-browser").onclick = () => window.open("/manual/index.html" + (MAN.at ? "#" + MAN.at : ""), "_blank");
  document.addEventListener("keydown", (e) => {
    if (e.key === "F1") { e.preventDefault(); openManual(helpAnchor()); }
    else if (e.key === "Escape" && !$("#manual-ov").hidden) closeManual();
  });
  window.addEventListener("message", (e) => { if (e.data && e.data.manualClose && e.origin === location.origin) closeManual(); });
  $("#tb-quit").onclick = async () => {
    if (!(await confirmBox("Save and close Security Simulator?", "Close"))) return;
    const q = await api("/api/core/quit").catch(() => ({}));
    document.body.innerHTML = `<div class="bye"><span class="logo big">SS</span><h2>Saved. See you next shift.</h2>${q.closing ? "" : "<p>You can close this tab.</p>"}</div>`;
  };
  setInterval(() => api("/api/core/ping").catch(() => {}), 5000);
  api("/api/core/ping").catch(() => {});
  setInterval(saveOuter, 4000);
  const last = SHELL.settings.last_mode;
  go(last && SHELL.modes.some((m) => m.id === last && m.ready) ? last : "home");
}

let lastOuter = "";
function saveOuter() {
  const o = { x: screenX, y: screenY, w: outerWidth, h: outerHeight, max: outerWidth >= screen.availWidth - 2 && outerHeight >= screen.availHeight - 2 };
  const k = JSON.stringify(o);
  if (k !== lastOuter && o.w > 0) { lastOuter = k; api("/api/core/outer", { outer: o }).catch(() => {}); }
}

function drawTabs() {
  $("#modetabs").innerHTML = SHELL.modes.map((m) => `<button class="mtab ${m.status}" data-m="${m.id}" title="${esc(m.tagline)}">
      <span class="mi">${m.icon}</span><span class="mn">${esc(m.name)}</span>${m.status === "soon" ? `<span class="soon">SOON</span>` : m.ready ? "" : `<span class="soon dev">IN DEV</span>`}</button>`).join("");
  $$("#modetabs .mtab").forEach((b) => b.onclick = () => go(b.dataset.m));
}

async function go(page) {
  if (SHELL.mounted?.unmount) { try { SHELL.mounted.unmount(); } catch (e) { console.error(e); } }
  SHELL.mounted = null;
  SHELL.current = page;
  $$("#modetabs .mtab").forEach((b) => b.classList.toggle("on", b.dataset.m === page));
  $("#tb-stats").classList.toggle("on", page === "stats");
  $("#tb-settings").classList.toggle("on", page === "settings");
  const root = $("#root");
  root.innerHTML = "";
  const m = SHELL.modes.find((x) => x.id === page);
  document.body.dataset.help = { home: "gs-home", stats: "gs-stats", settings: "gs-settings" }[page] || page;
  document.body.className = "theme-" + (m && m.ready ? page : "shell");
  if (page === "home") return drawHome(root);
  if (page === "stats") return drawStats(root);
  if (page === "settings") return drawSettings(root);
  if (!m) return drawHome(root);
  if (!m.ready) return drawPlaceholder(root, m);
  api("/api/core/settings", { set: { last_mode: page } }).catch(() => {});
  try {
    const mod = await import(`/static/${page}/app.js`);
    SHELL.mounted = mod;
    await mod.mount(root, { go });
  } catch (e) {
    console.error(e);
    root.innerHTML = `<div class="pad"><h2>Couldn't load ${esc(m.name)}</h2><pre>${esc(e.stack || e.message)}</pre></div>`;
  }
}

// ---------------- manual and context help
// Every screen sets document.body.dataset.help to its manual anchor (modes do it on each page change).
// The manual publishes the list of anchors it really has; if a screen's exact chapter doesn't exist we fall back to its
// section, then to Getting Started - so Help always lands somewhere real.
const MAN = { anchors: null, loaded: false, at: "" };
async function manualAnchors() {
  if (!MAN.anchors) {
    try { MAN.anchors = new Set((await (await fetch("/manual/anchors.json", { cache: "no-store" })).json()).anchors); }
    catch (e) { MAN.anchors = new Set(); }
  }
  return MAN.anchors;
}
function helpAnchor() { return document.body.dataset.help || "gs-home"; }
async function resolveAnchor(want) {
  const have = await manualAnchors();
  if (!want) return "";
  const parts = want.split("-");                       // soc-pk-work → soc-pk → soc → Getting Started
  while (parts.length) { const id = parts.join("-"); if (have.has(id)) return id; parts.pop(); }
  return have.has("gs") ? "gs" : "";
}
async function openManual(want) {
  const id = await resolveAnchor(want);
  MAN.at = id;
  const ov = $("#manual-ov"), fr = $("#mo-frame");
  const where = () => { try { const d = $("#mo-frame").contentDocument, el = id && d.getElementById(id);
    const h = el && (el.matches("h1, h2, h3, h4") ? el : el.querySelector("h1, h2, h3, h4, .gt b"));
    $("#mo-where").textContent = el ? "› " + (h?.firstChild?.textContent || "") : "› Contents"; } catch (e) { $("#mo-where").textContent = ""; } };
  ov.hidden = false;
  if (!MAN.loaded) {
    fr.onload = () => { MAN.loaded = true; where(); };
    fr.src = "/manual/index.html" + (id ? "#" + id : "#top");
  } else {
    fr.contentWindow.postMessage({ manualGoto: id || "top" }, "*");
    where();
  }
  setTimeout(() => fr.focus(), 50);
}
function closeManual() { $("#manual-ov").hidden = true; }
window.SSHelp = { open: openManual, anchor: helpAnchor, resolve: resolveAnchor };

// ---------------- home
function drawHome(root) {
  root.innerHTML = `<div class="home">
    <div class="home-hero"><span class="logo big">SS</span><div><h1>Security Simulator</h1>
      <p class="muted">Separate training modes. Each has its own story, free roam, challenge, learning library, AI mentor and files - nothing blends.</p></div></div>
    <div class="home-grid">${SHELL.modes.map((m) => `<div class="home-card ${m.status} ${m.ready ? "ready" : ""}" data-m="${m.id}">
      <div class="hc-icon">${m.icon}</div><h3>${esc(m.name)}</h3><p>${esc(m.tagline)}</p>
      <div class="hc-foot">${m.status === "soon" ? `<span class="tag">Coming soon - future feature</span>` : m.ready ? `<span class="tag ok">Ready</span>` : `<span class="tag dev">In development</span>`}</div></div>`).join("")}</div>
    <div class="home-foot muted">Every mode has: <b>Story</b> (beginner → expert) · <b>Free Roam</b> (endless, adapts to you) · <b>Challenge</b> (the only place with timers) · <b>Learn</b> (lessons + a step-by-step guide for every problem) · its own <b>AI mentor</b> and <b>notes</b>.</div>
  </div>`;
  $$(".home-card", root).forEach((c) => c.onclick = () => go(c.dataset.m));
}

function drawPlaceholder(root, m) {
  root.innerHTML = `<div class="placeholder"><div class="ph-icon">${m.icon}</div><h2>${esc(m.name)}</h2><p class="muted">${esc(m.tagline)}</p>
    <p>${m.status === "soon" ? "This mode is planned as a future feature." : "This mode is being built. Each mode is finished completely before the next one starts, so it gets full attention instead of starting out shallow."}</p></div>`;
}

// ---------------- stats: per mode + combined
async function drawStats(root) {
  root.innerHTML = `<div class="pad"><h1>📊 Stats</h1><p class="muted">Each mode keeps its own progress. This page only reads them side by side.</p><div id="st-body">Loading…</div></div>`;
  const r = await api("/api/core/stats");
  const ready = r.modes.filter((m) => r.per[m.id]);
  const maxXp = Math.max(1, ...ready.map((m) => r.per[m.id].xp || 0));
  const hrs = (min) => min >= 60 ? `${Math.floor(min / 60)}h ${min % 60}m` : `${min}m`;
  $("#st-body", root).innerHTML = `
    <div class="st-combined"><h2>Combined</h2><div class="kpis">
      <div class="kpi"><b>${r.combined.xp}</b><span>Total XP</span></div>
      <div class="kpi"><b>${hrs(r.combined.minutes)}</b><span>Time training</span></div>
      <div class="kpi"><b>${r.combined.completed}</b><span>Story items completed</span></div>
      <div class="kpi"><b>${r.combined.accuracy}%</b><span>Accuracy (graded work)</span></div></div>
      <h3>XP by mode</h3><div class="bars">${ready.map((m) => `<div class="bar-row"><span class="bl">${m.icon} ${esc(m.name)}</span>
        <span class="bar"><i style="width:${Math.round(100 * (r.per[m.id].xp || 0) / maxXp)}%"></i></span><span class="bv">${r.per[m.id].xp || 0}</span></div>`).join("")}</div></div>
    <div class="st-modes">${r.modes.map((m) => {
      const p = r.per[m.id];
      if (!p) return `<div class="st-mode off"><h3>${m.icon} ${esc(m.name)}</h3><p class="muted">${m.status === "soon" ? "Coming soon" : "In development"}</p></div>`;
      const pct = p.total_missions ? Math.round(100 * p.completed / p.total_missions) : 0;
      return `<div class="st-mode"><h3>${m.icon} ${esc(m.name)}</h3><div class="muted">${esc(p.rank || "")}</div>
        <div class="kpis small"><div class="kpi"><b>${p.xp}</b><span>XP</span></div><div class="kpi"><b>${hrs(p.minutes)}</b><span>Time</span></div>
          <div class="kpi"><b>${p.accuracy}%</b><span>Accuracy</span></div></div>
        <div class="prog"><span>Story: ${p.completed}/${p.total_missions} ${esc(p.completed_label || "")}</span><span class="bar"><i style="width:${pct}%"></i></span></div>
        <table class="kv">${Object.entries(p.extra || {}).map(([k, v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join("")}</table></div>`;
    }).join("")}</div>`;
}

// ---------------- settings
async function drawModeActions(root) {      // extra per-mode buttons, e.g. the campaign's "Restart Act 2"
  const r = await api("/api/core/mode_settings");
  $$(".st-reset", root).forEach((row) => {
    const acts = r.actions[row.dataset.m] || [];
    $(".st-rx", row).innerHTML = acts.map((a) => `<button class="ghost danger" data-mact="${esc(a.id)}">${esc(a.label)}</button>`).join("");
    $$("[data-mact]", row).forEach((b) => b.onclick = async () => {
      const a = acts.find((x) => x.id === b.dataset.mact);
      if (!(await typedConfirm(a.label + "?", a.confirm, a.typed || "RESET", "Restart"))) return;
      try {
        await api("/api/core/mode_action", { mode: row.dataset.m, action: a.id, confirm: a.typed || "RESET" });
        toast("Done", `${a.label}: done.`, "good");
      } catch (e) { toast("Couldn't do that", e.message, "warn"); }
      drawModeActions(root);
    });
  });
}

async function drawSettings(root) {
  root.innerHTML = `<div class="pad settings"><h1>⚙️ Settings</h1>
    <section><h2>AI Mentor</h2><p class="muted">Every mode has its own mentor persona and chat history. They all run on your PC through Ollama - nothing leaves this computer.</p>
      <div id="ai-box">Checking Ollama…</div></section>
    <section><h2>Progress</h2><p class="muted">Each mode resets on its own. Its notes and files are kept, and no other mode is touched.</p>
      <div class="st-resets" id="st-resets">${SHELL.modes.filter((m) => m.ready).map((m) => `<div class="st-reset" data-m="${m.id}"><span class="st-rn">${m.icon} ${esc(m.name)}</span>
        <span class="st-rx"></span><button class="ghost danger" data-reset="${m.id}">Reset all ${esc(m.name)} progress</button></div>`).join("")}</div></section>
    <section><h2>About</h2><p>Security Simulator - local, offline training. Saves live in the <code>save</code> folder next to the app, one folder per mode.</p></section></div>`;
  $$("[data-reset]", root).forEach((b) => b.onclick = async () => {
    const m = SHELL.modes.find((x) => x.id === b.dataset.reset);
    if (!(await typedConfirm(`Reset ${m.name}?`, `All ${m.name} progress is wiped. Its notes and files stay, and no other mode is touched. This can't be undone.`, "RESET", "Reset"))) return;
    await api("/api/core/reset", { mode: m.id });
    toast("Reset", `${m.name} progress was reset.`, "good");
    drawModeActions(root);
  });
  drawModeActions(root);
  const st = await api("/api/ai/status");
  const box = $("#ai-box", root);
  if (!st.running) {
    box.innerHTML = st.installed === false
      ? `<p><span class="dot bad"></span> Ollama isn't installed. Everything except the AI chat works without it.</p><p><a href="/static/ollama-setup.html">Open the setup guide</a> - step-by-step install and which model to pick for your PC.</p>`
      : `<p><span class="dot bad"></span> Ollama isn't running. Start the Ollama app, then come back here. Everything except the AI chat works without it.</p><p><a href="/static/ollama-setup.html">Setup guide</a></p>`;
    return;
  }
  box.innerHTML = `<p><span class="dot ok"></span> Ollama ${esc(st.version)} is running.${st.models.length ? "" : ` No models installed yet - <a href="/static/ollama-setup.html">see step 4 of the setup guide</a> to pick one.`} <a href="/static/ollama-setup.html">Model guide</a></p>
    <label>Model <select id="ai-model"><option value="">- pick a model -</option>${st.models.map((m) => `<option value="${esc(m.name)}" ${m.name === st.model ? "selected" : ""}>${esc(m.name)} (${m.size_gb} GB)</option>`).join("")}</select></label>
    <label class="check"><input type="checkbox" id="ai-think" ${st.think ? "checked" : ""}> Think harder (slower, more careful answers)</label>
    <div class="row"><button id="ai-warm">Load it now</button><button class="ghost" id="ai-unload">Unload (free GPU memory)</button></div>`;
  $("#ai-model", root).onchange = (e) => api("/api/core/settings", { set: { ai_model: e.target.value } }).then(() => toast("AI Mentor", "Model saved.", "good"));
  $("#ai-think", root).onchange = (e) => api("/api/core/settings", { set: { ai_think: e.target.checked } });
  $("#ai-warm", root).onclick = () => api("/api/ai/warm").then(() => toast("AI Mentor", "Loading the model in the background…"));
  $("#ai-unload", root).onclick = () => api("/api/ai/unload").then(() => toast("AI Mentor", "Model unloaded."));
}

boot().catch((e) => { document.body.innerHTML = `<pre style="padding:20px">${esc(e.stack || e.message)}</pre>`; });
