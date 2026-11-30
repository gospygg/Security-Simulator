// Security Simulator shell: mode tabs, home, stats, settings. It hosts the modes but holds none of their content.
import { $, $$, api, esc, toast, modal, closeModal, confirmBox, typedConfirm, installAppFeel } from "/static/core.js";
import { PRESETS, MODE_DEFAULTS, EDITABLE, varsFor, applyThemes, swatch, complete } from "/static/themes.js";

const SHELL = { modes: [], settings: {}, current: null, mounted: null };
// ?preview=<section>: the game shown inside Settings' theme preview. It only looks: it saves nothing (no last-mode, window size or pings),
// it can't be clicked, and it takes theme changes from Settings by message.
const PREVIEW = new URLSearchParams(location.search).get("preview");

async function boot() {
  installAppFeel(document);
  const r = await api("/api/core/modes");
  SHELL.modes = r.modes;
  SHELL.settings = r.settings || {};
  applyThemes(SHELL.settings.themes);
  if (PREVIEW) {
    document.documentElement.classList.add("ss-preview");
    window.addEventListener("message", (e) => { if (e.origin === location.origin && e.data?.ssThemes) applyThemes(e.data.ssThemes); });
    drawTabs();
    return go(PREVIEW === "shell" ? "home" : PREVIEW);
  }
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

window.addEventListener("ss-jump", (e) => go(e.detail.mode));   // a section sends the player to another one (core.jump)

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
  if (!PREVIEW) api("/api/core/settings", { set: { last_mode: page } }).catch(() => {});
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
    fr.onload = () => { MAN.loaded = true; where(); try { installAppFeel(fr.contentDocument); } catch (e) { /* the manual still works without it */ } };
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

function themeSections() {
  return [{ id: "shell", icon: "🏠", name: "Home, stats and settings" }, ...SHELL.modes.filter((m) => m.ready)];
}

async function saveThemes(themes) {
  SHELL.settings.themes = themes;
  applyThemes(themes);
  await api("/api/core/settings", { set: { themes } });
}

// The preview on the right: the real section, loaded in a small, unclickable copy of the game (?preview=<section>), scaled to fit.
const PV = { section: "shell", frame: null };
function previewSection(root, m, themes) {
  const sec = themeSections().find((x) => x.id === m);
  PV.section = m;
  $$(".th-tab", root).forEach((r) => r.classList.toggle("on", r.dataset.m === m));
  $("#stp-title", root).textContent = `Preview: ${sec.icon} ${sec.name}`;
  $("#stp-note", root).textContent = "Live - changes to this section's theme show here straight away.";
  const box = $("#stp-frame", root);
  box.innerHTML = `<iframe title="Theme preview" src="/?preview=${encodeURIComponent(m)}" tabindex="-1"></iframe><div class="stp-shield"></div>`;
  PV.frame = $("iframe", box);
  PV.frame.onload = () => sendPreview(themes);
  fitPreview(root);
}
function sendPreview(themes) { try { PV.frame?.contentWindow.postMessage({ ssThemes: themes }, location.origin); } catch (e) { /* preview not ready yet */ } }
function fitPreview(root) {
  const box = $("#stp-frame", root), f = box && $("iframe", box);
  if (!f) return;
  const s = box.clientWidth / 1600;
  f.style.transform = `scale(${s})`;
  box.style.height = Math.round(940 * s) + "px";
}

function drawThemes(root) {
  const themes = { ...(SHELL.settings.themes || {}) };
  if (!root.__pvResize) { root.__pvResize = true; new ResizeObserver(() => fitPreview(root)).observe($("#st-preview", root)); }
  const secs = themeSections();
  if (!secs.some((x) => x.id === PV.section)) PV.section = "shell";
  const vars = (id) => varsFor(id, themes[id] || {}) || MODE_DEFAULTS[id] || MODE_DEFAULTS.shell;
  const tabs = $("#th-tabs", root);
  tabs.innerHTML = secs.map((m) => `<button class="th-tab ${PV.section === m.id ? "on" : ""}" data-m="${m.id}" title="Preview and theme ${esc(m.name)}">
      <span>${m.icon} ${esc(m.name)}</span><i style="background:${vars(m.id).accent}"></i></button>`).join("");
  const m = PV.section, sec = secs.find((x) => x.id === m), c = themes[m] || {};
  const cur = c.custom ? "custom" : c.preset || "default";
  $("#th-ctl", root).innerHTML = `<b class="th-cur">${sec.icon} ${esc(sec.name)}</b>${swatch(vars(m))}
    <select id="th-sel" aria-label="Theme for ${esc(sec.name)}"><option value="default" ${cur === "default" ? "selected" : ""}>Default (${esc((MODE_DEFAULTS[m] || MODE_DEFAULTS.shell).name)})</option>
      ${PRESETS.map((p) => `<option value="${p.id}" ${cur === p.id ? "selected" : ""}>${esc(p.name)}</option>`).join("")}
      <option value="custom" ${cur === "custom" ? "selected" : ""}>Custom colors</option></select>
    <button class="ghost mini" id="th-custom">🎨 Customize…</button>`;
  $$(".th-tab", tabs).forEach((b) => b.onclick = () => { previewSection(root, b.dataset.m, themes); drawThemes(root); });
  $("#th-sel", root).onchange = async (e) => {
    if (e.target.value === "custom") return customTheme(root, m);
    if (e.target.value === "default") delete themes[m]; else themes[m] = { preset: e.target.value };
    await saveThemes(themes);
    if (!PV.frame) previewSection(root, m, themes); else sendPreview(themes);
    drawThemes(root);
  };
  $("#th-custom", root).onclick = () => customTheme(root, m);
}

function customTheme(root, m) {
  const themes = { ...(SHELL.settings.themes || {}) };
  const sec = themeSections().find((x) => x.id === m);
  const start = varsFor(m, themes[m]) || MODE_DEFAULTS[m] || MODE_DEFAULTS.shell;
  const cur = Object.fromEntries(EDITABLE.map(([k]) => [k, start[k]]));
  const b = modal(`<h2>🎨 ${esc(sec.icon)} ${esc(sec.name)} - custom colors</h2>
    <label class="th-start">Start from <select id="th-from"><option value="">- keep these colors -</option>
      <option value="default">Default (${esc((MODE_DEFAULTS[m] || MODE_DEFAULTS.shell).name)})</option>${PRESETS.map((p) => `<option value="${p.id}">${esc(p.name)}</option>`).join("")}</select></label>
    <div class="th-edit"><div class="th-picks">${EDITABLE.map(([k, l]) => `<label><input type="color" data-k="${k}" value="${cur[k]}"> ${esc(l)}</label>`).join("")}</div>
      <div class="th-prev" id="th-prev"></div></div>
    <div class="row end"><button class="ghost" id="th-x">Cancel</button><button class="primary" id="th-save">Use these colors</button></div>`, { wide: true });
  const prev = () => {
    const v = complete({ ...cur });
    $("#th-prev", b).innerHTML = `<div class="th-demo" style="background:${v.bg};color:${v.text};border-color:${v.border}">
      <div class="th-demo-card" style="background:${v.panel};border-color:${v.border}"><b>Alert #4812</b><span style="color:${v.muted}">Mass file renames on FS01</span>
        <div class="th-demo-row" style="background:${v.hover}">Selected row</div>
        <div><button style="background:${v.accent};color:${v.bg};border:0">Primary</button> <button style="background:transparent;color:${v.accent2};border:1px solid ${v.border}">Secondary</button></div>
        <div><span style="color:${v.good}">✔ good</span> · <span style="color:${v.warn}">⚠ warning</span> · <span style="color:${v.bad}">✖ danger</span></div></div></div>`;
  };
  prev();
  if (PV.section !== m || !PV.frame) previewSection(root, m, themes);
  const live = () => sendPreview({ ...themes, [m]: { custom: { ...cur } } });
  $$("[data-k]", b).forEach((i) => i.oninput = () => { cur[i.dataset.k] = i.value; prev(); live(); });
  $("#th-from", b).onchange = (e) => {
    const id = e.target.value;
    if (!id) return;
    const v = id === "default" ? (MODE_DEFAULTS[m] || MODE_DEFAULTS.shell) : PRESETS.find((p) => p.id === id).vars;
    EDITABLE.forEach(([k]) => { cur[k] = v[k]; $(`[data-k=${k}]`, b).value = v[k]; });
    prev();
    live();
  };
  $("#th-x", b).onclick = () => { closeModal(); sendPreview(themes); drawThemes(root); };
  $("#th-save", b).onclick = async () => {
    themes[m] = { custom: { ...cur } };
    closeModal();
    await saveThemes(themes);
    sendPreview(themes);
    drawThemes(root);
    toast("Theme saved", `${sec.name} now uses your colors.`, "good", 2500);
  };
}

async function drawSettings(root) {
  root.innerHTML = `<div class="pad settings-wrap"><div class="settings"><h1>⚙️ Settings</h1>
    <section><h2>AI Mentor</h2><p class="muted">Every mode has its own mentor persona, chat history and notes library. Everything runs on this PC - nothing leaves this computer.</p>
      <div id="ai-box">Checking…</div></section>
    <section><h2>Progress</h2><p class="muted">Each mode resets on its own. Its notes and files are kept, and no other mode is touched.</p>
      <div class="st-resets" id="st-resets">${SHELL.modes.filter((m) => m.ready).map((m) => `<div class="st-reset" data-m="${m.id}"><span class="st-rn">${m.icon} ${esc(m.name)}</span>
        <span class="st-rx"></span><button class="ghost danger" data-reset="${m.id}">Reset all ${esc(m.name)} progress</button></div>`).join("")}</div></section>
    <section><h2>About</h2><p>Security Simulator - local, offline training. Saves live in the <code>save</code> folder next to the app, one folder per mode.</p></section></div>
    <aside class="st-preview" id="st-preview"><h2>Themes</h2>
      <p class="muted small">Every section has its own look. Pick a section, then choose its theme - or make your own colors. Changes apply straight away.</p>
      <div class="th-tabs" id="th-tabs"></div>
      <div class="th-ctl" id="th-ctl"></div>
      <div class="stp-head"><b id="stp-title">Preview</b><span class="muted small" id="stp-note"></span></div>
      <div class="stp-frame" id="stp-frame"></div></aside></div>`;
  $$("[data-reset]", root).forEach((b) => b.onclick = async () => {
    const m = SHELL.modes.find((x) => x.id === b.dataset.reset);
    if (!(await typedConfirm(`Reset ${m.name}?`, `All ${m.name} progress is wiped. Its notes and files stay, and no other mode is touched. This can't be undone.`, "RESET", "Reset"))) return;
    await api("/api/core/reset", { mode: m.id });
    toast("Reset", `${m.name} progress was reset.`, "good");
    drawModeActions(root);
  });
  drawModeActions(root);
  PV.frame = null;
  drawThemes(root);
  previewSection(root, PV.section || "shell", { ...(SHELL.settings.themes || {}) });
  drawAI(root);
}

// ---------------- AI Mentor settings: who answers (built-in model, Ollama, or the offline guide) and the built-in model's download
const gb = (n) => `${(n / 1e9).toFixed(1)} GB`;
async function drawAI(root) {
  const box = $("#ai-box", root);
  if (!box) return;
  const st = await api("/api/ai/status");
  const L = st.local, who = st.backend_choice || st.mentor.backend, dl = L.download;
  const busy = ["downloading", "verifying", "installing"].includes(dl.state);
  const srv = L.server;
  const srvLine = !L.ready ? "" : srv.state === "ready" ? `<span class="dot ok"></span> Running: ${esc(L.sizes[L.size].label)}${srv.build === "cpu" ? " (on the processor)" : ""}.`
    : srv.state === "starting" ? `<span class="dot"></span> ${esc(srv.msg || "Loading…")}`
    : srv.state === "failed" ? `<span class="dot bad"></span> ${esc(srv.msg)}` : `<span class="dot"></span> Installed. It loads when the game starts, or when you press Load it now.`;
  const sizeRow = (k) => {
    const z = L.sizes[k], have = L.installed.models[k];
    const btns = have ? (L.size === k ? `<span class="tag good">in use</span>` : `<button class="mini" data-use="${k}">Use this</button>`) + ` <button class="mini ghost danger" data-rm="${k}">Remove</button>`
      : `<button class="mini ${k === L.suggested ? "primary" : ""}" data-dl="${k}" ${busy ? "disabled" : ""}>Download (${gb(z.gb * 1e9)})</button>`;
    return `<div class="mt-size ${k === L.suggested ? "rec" : ""}"><div><b>${esc(z.label)}</b>${k === L.suggested ? ` <span class="tag">best for this PC</span>` : ""}
      <div class="muted small">${esc(z.about)} Needs about ${z.ram_gb} GB of memory.</div></div><div class="mt-btns">${btns}</div></div>`;
  };
  const pct = dl.total ? Math.floor(100 * dl.got / dl.total) : 0;
  drawAI.open = drawAI.open || {};      // remembers which cards the player opened or closed, so the 1-second refresh doesn't undo it
  const openCard = (k, dflt) => ((k in drawAI.open ? drawAI.open[k] : dflt) ? "open" : "");
  const oLoaded = st.model && (st.loaded || []).includes(st.model);
  const oWaiting = drawAI.waitOllama && Date.now() - drawAI.waitOllama < 120000 && !oLoaded;
  if (oLoaded) drawAI.waitOllama = 0;
  const ollLine = !st.model ? `<span class="dot"></span> Pick a model below.`
    : oLoaded ? `<span class="dot ok"></span> Loaded: ${esc(st.model)} is in memory and ready.`
    : oWaiting ? `<span class="dot"></span> Loading ${esc(st.model)}…`
    : `<span class="dot"></span> Not loaded. ${esc(st.model)} loads when you ask a question, or press Load it now.`;
  box.innerHTML = `<div class="mt-who">
      <label class="check"><input type="radio" name="mt-who" value="builtin" ${who === "builtin" ? "checked" : ""} ${L.ready || who === "builtin" ? "" : "disabled"}> <b>Built-in AI</b> - runs inside the game folder. No Ollama, no account, no internet.${L.ready ? "" : ` <span class="muted">(download it below first)</span>`}</label>
      <label class="check"><input type="radio" name="mt-who" value="ollama" ${who === "ollama" ? "checked" : ""} ${(st.installed && st.model) || who === "ollama" ? "" : "disabled"}> <b>Ollama</b> - use a model you've installed in Ollama.${st.model ? (st.running ? "" : ` <span class="muted">(starts when needed)</span>`) : ` <span class="muted">(${st.running ? "pick a model below" : st.installed ? "start Ollama and pick a model" : "not installed"})</span>`}</label>
      <label class="check"><input type="radio" name="mt-who" value="offline" ${who === "offline" ? "checked" : ""}> <b>Offline guide only</b> - no AI model. Explains terms, walks you through tasks step by step, saves notes - but can't hold an open conversation.</label></div>
    <details class="mt-card" data-card="builtin" ${openCard("builtin", who === "builtin" || !L.ready || busy)}><summary><h3 style="display:inline">Built-in AI</h3>
      <span class="small mt-oll">${!L.ready ? (busy ? `<span class="dot"></span> downloading… ${pct}%` : `<span class="muted">not downloaded</span>`)
        : srv.state === "ready" ? `<span class="dot ok"></span> ${esc(L.sizes[L.size].label)} loaded` : srv.state === "starting" ? `<span class="dot"></span> loading…`
        : srv.state === "failed" ? `<span class="dot bad"></span> failed to start` : `<span class="dot"></span> not loaded`}</span></summary>
      <p class="muted small">A small AI model (Qwen3, free and open) run by llama.cpp, downloaded once into <code>apps\\mentor</code> - about 1-2.5 GB. After that it works with the internet off.
        It uses your graphics card if it can, and your processor if not. This PC has ${L.ram_gb || "?"} GB of memory.</p>
      ${sizeRow("standard")}${sizeRow("light")}
      ${busy || dl.state === "error" || (dl.state === "idle" && dl.msg) ? `<div class="mt-dl ${dl.state === "error" ? "bad" : ""}">
        ${busy ? `<div class="mt-bar"><i style="width:${pct}%"></i></div><div class="small">${esc(dl.state === "downloading" ? `Downloading ${dl.what}: ${gb(dl.got)} of ${gb(dl.total)} (${pct}%)` : dl.msg)}
          <button class="mini ghost" id="mt-pause">Pause</button></div>` : `<div class="small">${esc(dl.msg)}</div>`}</div>` : ""}
      ${dl.state === "done" ? `<p class="small good">${esc(dl.msg)}</p>` : ""}
      ${L.ready ? `<p class="small">${srvLine}</p><div class="row"><button id="mt-load">Load it now</button><button class="ghost" id="mt-stop">Unload (free memory)</button></div>` : ""}</details>
    <details class="mt-card" data-card="ollama" ${openCard("ollama", who === "ollama")}><summary><h3 style="display:inline">Ollama</h3> <span class="muted small">${st.running ? `running, version ${esc(st.version)}` : st.installed ? "installed, not running" : "not installed"}</span>
      ${st.running && st.model ? `<span class="small mt-oll">${oLoaded ? `<span class="dot ok"></span> ${esc(st.model)} loaded` : oWaiting ? `<span class="dot"></span> loading…` : `<span class="dot"></span> not loaded`}</span>` : ""}</summary>
      ${st.running ? `<p class="small">${ollLine}</p>` : ""}
      ${st.running ? `<label>Model <select id="ai-model"><option value="">- pick a model -</option>${st.models.map((m) => `<option value="${esc(m.name)}" ${m.name === st.model ? "selected" : ""}>${esc(m.name)} (${m.size_gb} GB)</option>`).join("")}</select></label>
      <label class="check"><input type="checkbox" id="ai-think" ${st.think ? "checked" : ""}> Think harder (slower, more careful answers)</label>
      <div class="row"><button id="ai-warm">Load it now</button><button class="ghost" id="ai-unload">Unload (free GPU memory)</button></div>`
      : `<p class="small">${st.installed ? "Start the Ollama app to use it here." : "You don't need Ollama if you use the Built-in AI."} <a href="/static/ollama-setup.html">Ollama setup guide</a></p>`}</details>`;
  $$("details[data-card]", box).forEach((d) => d.ontoggle = () => { drawAI.open[d.dataset.card] = d.open; });
  $$("[name=mt-who]", box).forEach((r) => r.onchange = async () => {
    await api("/api/mentor/backend", { backend: r.value });
    toast("AI Mentor", { builtin: "The built-in AI answers from now on.", ollama: "Ollama answers from now on.", offline: "The offline guide answers from now on." }[r.value], "good");
    drawAI(root);
  });
  $$("[data-dl]", box).forEach((b) => b.onclick = async () => {
    const z = L.sizes[b.dataset.dl];
    if (!(await confirmBox(`Download the built-in AI? This downloads ${z.label} (${gb(z.gb * 1e9)}) from Hugging Face and llama.cpp (about 60 MB) from GitHub - their official pages - into the game's apps\\mentor folder. Every file is checked against its published fingerprint before it's used. You can keep playing while it downloads, and pause or resume it any time.`, "Download"))) return;
    try { await api("/api/mentor/download", { size: b.dataset.dl }); } catch (e) { toast("Download", e.message, "bad"); }
    drawAI(root);
  });
  $$("[data-use]", box).forEach((b) => b.onclick = async () => { await api("/api/mentor/size", { size: b.dataset.use }); toast("AI Mentor", "Switching model…", "good"); drawAI(root); });
  $$("[data-rm]", box).forEach((b) => b.onclick = async () => {
    if (!(await confirmBox("Remove this model? It's deleted from the apps\\mentor folder. You can download it again later.", "Remove"))) return;
    await api("/api/mentor/remove", { size: b.dataset.rm });
    drawAI(root);
  });
  if ($("#mt-pause", box)) $("#mt-pause", box).onclick = () => api("/api/mentor/cancel_download").then(() => setTimeout(() => drawAI(root), 800));
  if ($("#mt-load", box)) $("#mt-load", box).onclick = () => api("/api/ai/warm", { target: "builtin" }).then(() => { toast("AI Mentor", "Loading the built-in AI…"); setTimeout(() => drawAI(root), 600); });
  if ($("#mt-stop", box)) $("#mt-stop", box).onclick = () => api("/api/ai/unload", { target: "builtin" }).then(() => { toast("AI Mentor", "Unloaded."); drawAI(root); });
  if ($("#ai-model", box)) {
    $("#ai-model", box).onchange = (e) => api("/api/core/settings", { set: { ai_model: e.target.value } }).then(() => { toast("AI Mentor", "Model saved.", "good"); drawAI(root); });
    $("#ai-think", box).onchange = (e) => api("/api/core/settings", { set: { ai_think: e.target.checked } });
    $("#ai-warm", box).onclick = () => api("/api/ai/warm", { target: "ollama" }).then(() => { toast("AI Mentor", "Loading the model in the background…"); drawAI.waitOllama = Date.now(); drawAI(root); });
    $("#ai-unload", box).onclick = () => api("/api/ai/unload", { target: "ollama" }).then(() => { toast("AI Mentor", "Model unloaded."); drawAI.waitOllama = 0; drawAI(root); });
  }
  clearTimeout(drawAI.t);
  if (busy || srv.state === "starting" || oWaiting) drawAI.t = setTimeout(() => { if (document.body.contains(box)) drawAI(root); }, 1000);
}

boot().catch((e) => { document.body.innerHTML = `<pre style="padding:20px">${esc(e.stack || e.message)}</pre>`; });
