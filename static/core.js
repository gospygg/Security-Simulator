// Security Simulator - shared helpers used by the shell and every mode. Modes import from here; they never import each other.

export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
export const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

export async function api(path, body = {}) {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json", "X-SS": "1" }, body: JSON.stringify(body) });
  let data = {};
  try { data = await r.json(); } catch (e) { /* empty */ }
  if (!r.ok) throw new Error(data.error || `Request failed (${r.status})`);
  return data;
}
export const modeApi = (mode) => (action, body = {}) => api(`/api/${mode}/${action}`, body);

// ---------------- toasts & modals
export function toast(title, text = "", kind = "", ms = 5200) {
  const box = $("#toasts");
  if (!box) return;
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.innerHTML = `<b>${esc(title)}</b>${text ? `<div>${esc(text)}</div>` : ""}`;
  el.onclick = () => el.remove();
  box.appendChild(el);
  setTimeout(() => el.classList.add("out"), ms);
  setTimeout(() => el.remove(), ms + 400);
}

export function modal(html, opts = {}) {
  const m = $("#modal");
  m.className = `modal ${opts.wide ? "wide" : ""} ${opts.cls || ""}`;
  $("#modal-box").innerHTML = html;
  m.classList.remove("hidden");
  m.onclick = (e) => { if (e.target === m && !opts.sticky) closeModal(); };
  return $("#modal-box");
}
export function closeModal() { $("#modal").classList.add("hidden"); }

export function confirmBox(text, yes = "Yes", no = "Cancel") {
  return new Promise((res) => {
    const b = modal(`<div class="cf"><p>${esc(text)}</p><div class="row end"><button class="ghost" id="cf-no">${esc(no)}</button><button class="primary" id="cf-yes">${esc(yes)}</button></div></div>`, { sticky: true });
    $("#cf-yes", b).onclick = () => { closeModal(); res(true); };
    $("#cf-no", b).onclick = () => { closeModal(); res(false); };
  });
}

// Asks the player to type a word (e.g. RESET) before a destructive action. Resolves true only if they did.
export function typedConfirm(title, text, word, yes = "Confirm") {
  return new Promise((res) => {
    const b = modal(`<div class="cf"><h2>${esc(title)}</h2><p>${esc(text)}</p><p>Type <b class="mono">${esc(word)}</b> to confirm.</p>
      <input id="tc-t" class="mono" autocomplete="off" spellcheck="false"><div class="row end"><button class="ghost" id="tc-no">Cancel</button>
      <button class="primary" id="tc-yes" disabled>${esc(yes)}</button></div></div>`, { sticky: true });
    const t = $("#tc-t", b);
    t.oninput = () => { $("#tc-yes", b).disabled = t.value !== word; };
    t.focus();
    $("#tc-yes", b).onclick = () => { closeModal(); res(true); };
    $("#tc-no", b).onclick = () => { closeModal(); res(false); };
  });
}

// ---------------- light markdown (headings, lists, code, quotes, details, bold/italic)
export function md(text) {
  const inline = (t) => esc(t).replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>").replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<i>$2</i>");
  const out = [];
  let list = false, olist = false, quote = [], code = null, fence = "", pad = 0, table = [];
  const flushQ = () => { if (quote.length) { out.push(`<blockquote>${quote.map(inline).join("<br>")}</blockquote>`); quote = []; } };
  const flushT = () => {
    if (!table.length) return;
    const rows = table.filter((r) => !/^\|?\s*:?-{2,}/.test(r)).map((r) => r.replace(/^\||\|$/g, "").split("|").map((c) => c.trim()));
    out.push(`<table>${rows.map((r, i) => `<tr>${r.map((c) => i === 0 ? `<th>${inline(c)}</th>` : `<td>${inline(c)}</td>`).join("")}</tr>`).join("")}</table>`);
    table = [];
  };
  const endList = () => { if (list) { out.push("</ul>"); list = false; } if (olist) { out.push("</ol>"); olist = false; } };
  for (const raw of String(text || "").split("\n")) {
    if (code !== null) {
      if (raw.trim() === fence) { out.push(`<pre class="code">${esc(code.join("\n"))}</pre>`); code = null; }
      else code.push(raw.startsWith(" ".repeat(pad)) ? raw.slice(pad) : raw.trimStart());
      continue;
    }
    const t = raw.trim();
    if (/^\|.*\|$/.test(t)) { flushQ(); endList(); table.push(t); continue; }
    flushT();
    const fm = t.match(/^(`{3,})/);
    if (fm) { flushQ(); endList(); fence = fm[1]; pad = raw.length - raw.trimStart().length; code = []; continue; }
    if (t.startsWith("<details>")) { flushQ(); endList(); out.push("<details><summary>" + esc(t.replace(/<\/?details>|<\/?summary>/g, "")) + "</summary>"); continue; }
    if (t === "</details>") { endList(); out.push("</details>"); continue; }
    if (t.startsWith(">")) { quote.push(t.replace(/^>\s?/, "")); continue; }
    flushQ();
    if (!t) continue;
    const h = t.match(/^(#{1,3}) (.*)/);
    if (h) { endList(); out.push(`<h${h[1].length + 2}>${inline(h[2])}</h${h[1].length + 2}>`); continue; }
    if (t.startsWith("- ")) { if (!list) { endList(); out.push("<ul>"); list = true; } out.push(`<li>${inline(t.slice(2))}</li>`); continue; }
    const ol = t.match(/^(\d+)\. (.*)/);
    if (ol) { if (!olist) { endList(); out.push("<ol>"); olist = true; } out.push(`<li>${inline(ol[2])}</li>`); continue; }
    endList(); out.push(`<p>${inline(t)}</p>`);
  }
  flushT(); flushQ(); endList();
  return out.join("\n");
}

export const fmtUTC = (t) => new Date(t * 1000).toISOString().replace("T", " ").slice(0, 19);
export const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
export const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };

// ---------------- the AI mentor panel: one per mode, separate history & persona (server side)
export function mentorPanel(root, mode, getContext, opts = {}) {
  const name = opts.name || "Mentor";
  root.innerHTML = `<div class="mentor">
    <div class="mentor-bar"><span class="dot" id="mn-dot"></span><span id="mn-model" class="muted mn-model">checking…</span>
      <button class="mini ghost" id="mn-save" title="Save this conversation to your Notes (Saved chats)">Save</button>
      <button class="mini ghost" id="mn-clear" title="Start a new conversation">New</button></div>
    <div class="mentor-log" id="mn-log"></div>
    <div class="mentor-grip" id="mn-grip" title="Drag up or down to make the question box bigger or smaller (double-click to reset)"><i></i></div>
    <div class="mentor-quick">${(opts.quick || []).map((q) => `<button class="mini chip" data-q="${esc(q)}">${esc(q)}</button>`).join("")}</div>
    <div class="mentor-ask"><textarea id="mn-q" rows="2" placeholder="Ask ${esc(name)} anything about what you're doing…"></textarea>
      <button class="primary" id="mn-send">Ask</button></div></div>`;
  const log = $("#mn-log", root);
  let job = null, busy = false;
  const bubble = (role, text, cls = "") => {
    const d = document.createElement("div");
    d.className = `msg ${role} ${cls}`;
    d.innerHTML = role === "assistant" ? md(text) : esc(text);
    log.appendChild(d);
    log.scrollTop = log.scrollHeight;
    return d;
  };
  const load = async () => {
    log.innerHTML = "";
    const st = await api("/api/ai/status").catch(() => ({ mentor: { backend: "offline", ready: true, label: "Offline guide" } }));
    const mt = st.mentor;
    $("#mn-dot", root).className = "dot " + (mt.ready ? "ok" : mt.starting ? "" : "bad");
    const short = { builtin: "built-in AI", ollama: "Ollama", offline: "offline guide" }[mt.backend];
    $("#mn-model", root).textContent = `${name.split(" (")[0]} · ${short}` + (mt.ready || mt.backend === "builtin" ? "" : " (not ready)");
    $("#mn-model", root).title = `${name}\nAnswering: ${mt.label}${mt.msg ? "\n" + mt.msg : ""}` +
      (mt.backend === "offline" ? "\nNo AI model installed: the offline guide answers. Get the built-in AI in Settings ▸ AI Mentor." : "");
    const h = await api("/api/ai/history", { mode }).catch(() => ({ history: [] }));
    if (!h.history.length) bubble("assistant", opts.greeting || `Hi - I'm ${name}. Ask me anything about what's on your screen.`, "hello");
    for (const m of h.history) bubble(m.role, m.content);
  };
  const ask = async (q) => {
    if (busy || !q.trim()) return;
    busy = true;
    bubble("user", q);
    const out = bubble("assistant", "…", "pending");
    try {
      const r = await api("/api/ai/ask", { mode, question: q, context: getContext ? getContext() : {} });
      job = r.job;
      for (;;) {
        await new Promise((r2) => setTimeout(r2, 350));
        const p = await api("/api/ai/poll", { job, mode });
        // follow the answer only while you're at the bottom: scroll up to read the start and it stays put
        const following = log.scrollHeight - log.scrollTop - log.clientHeight < 48;
        out.innerHTML = p.text ? md(p.text) : `<span class="muted">${esc(p.note || "thinking…")} ${p.secs || 0}s</span>`;
        if (following) log.scrollTop = log.scrollHeight;
        if (p.done) {
          if (p.error) out.innerHTML = `<span class="bad">${esc(p.error)}</span>`;
          if (p.changed) window.dispatchEvent(new CustomEvent("ss-notes", { detail: { mode } }));
          break;
        }
      }
    } catch (e) { out.innerHTML = `<span class="bad">${esc(e.message)}</span>`; }
    out.classList.remove("pending");
    busy = false; job = null;
  };
  $("#mn-send", root).onclick = () => { const t = $("#mn-q", root); ask(t.value); t.value = ""; };
  // The grip between the conversation and the question box: drag to resize the box. The height is remembered for every mentor.
  const qBox = $("#mn-q", root), grip = $("#mn-grip", root);
  const setH = (h) => { qBox.style.height = h ? Math.round(h) + "px" : ""; };
  try { setH(+localStorage.getItem("ss.mentorInputH") || 0); } catch (e) { /* storage unavailable */ }
  grip.onpointerdown = (e) => {
    e.preventDefault();
    grip.setPointerCapture(e.pointerId);
    grip.classList.add("drag");
    const y0 = e.clientY, h0 = qBox.offsetHeight, max = Math.max(80, root.querySelector(".mentor").clientHeight * 0.65);
    grip.onpointermove = (m) => setH(Math.min(max, Math.max(38, h0 + (y0 - m.clientY))));
    grip.onpointerup = () => {
      grip.onpointermove = grip.onpointerup = null;
      grip.classList.remove("drag");
      try { localStorage.setItem("ss.mentorInputH", String(qBox.offsetHeight)); } catch (e2) { /* ignore */ }
    };
  };
  grip.ondblclick = () => { setH(0); try { localStorage.removeItem("ss.mentorInputH"); } catch (e) { /* ignore */ } };
  $("#mn-q", root).placeholder = `Ask ${name} anything - or say "save this as a note", "show my notes", "what's next"…`;
  $("#mn-q", root).onkeydown = (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("#mn-send", root).click(); } };
  $("#mn-clear", root).onclick = async () => { await api("/api/ai/clear", { mode }); load(); };
  $("#mn-save", root).onclick = async () => {
    try {
      const r = await api("/api/mentor/save_chat", { mode });
      toast("Saved", `This chat is in Notes ▸ Saved chats as "${r.title}".`, "good");
      window.dispatchEvent(new CustomEvent("ss-notes", { detail: { mode } }));
    } catch (e) { toast("Save chat", e.message, "bad"); }
  };
  root.querySelectorAll("[data-q]").forEach((b) => b.onclick = () => ask(b.dataset.q));
  load();
  CTX.mentor = { ask, root };                       // the newest panel: right-click "Ask your mentor" sends to it
  return { ask, reload: load };
}

// ---------------- finished missions: clicking one offers "Review last run" or "Play again"
const fmtWhen = (t) => new Date(t * 1000).toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
export async function doneMission(mode, key, title, replay) {
  let run = null;
  try { run = (await api("/api/core/run", { mode, id: key })).run; } catch (e) { /* no review available */ }
  const b = modal(`<div class="cf"><h2>✅ ${esc(title || "Mission complete")}</h2>
    <p>${run ? `You finished this on ${esc(fmtWhen(run.t))}. Review how that run went, or play it again from the start.`
      : "You've finished this one. Its run was finished before reviews were kept, so there's nothing to review yet - play it again and the next run is saved."}</p>
    <div class="row end"><button class="ghost" id="dm-x">Cancel</button>${run ? `<button id="dm-rev">📄 Review last run</button>` : ""}<button class="primary" id="dm-play">↻ Play again</button></div></div>`);
  $("#dm-x", b).onclick = closeModal;
  $("#dm-play", b).onclick = () => { closeModal(); replay(); };
  if (run) $("#dm-rev", b).onclick = () => showRun(run, title, replay);
}

export function showRun(run, title, replay) {
  const r = run.result || {};
  const score = r.score != null ? `${r.score}/100` : r.pct != null ? `${r.pct}%` : "";
  const stars = r.stars ? "★".repeat(r.stars) + "☆".repeat(Math.max(0, 3 - r.stars)) : "";
  const rev = (r.review || []).map((q) => `<div class="rr-q ${q.ok ? "ok" : "no"}"><div><b>${q.ok ? "✅" : "❌"} ${esc(q.q)}</b></div>
      ${q.given != null && q.given !== "" ? `<div class="small">Your answer: <span class="mono">${esc(Array.isArray(q.given) ? q.given.join(", ") : String(q.given))}</span></div>` : ""}
      <div class="small">Answer: <span class="mono">${esc(String(q.answer ?? ""))}</span>${q.filter ? ` · filter <span class="mono">${esc(q.filter)}</span>` : ""}</div>
      ${q.explain ? `<div class="muted small">${esc(q.explain)}</div>` : ""}</div>`).join("");
  const b = modal(`<div class="rr"><div class="muted">Last run · ${esc(fmtWhen(run.t))}</div><h2>${esc(r.title || title || "Mission")}</h2>
    <div class="rr-kpis">${stars ? `<span class="rr-stars">${stars}</span>` : ""}${score ? `<b>${esc(score)}</b>` : ""}${r.grade ? `<b>Grade ${esc(r.grade)}</b>` : ""}</div>
    ${r.debrief ? `<div class="why">${md(String(r.debrief))}</div>` : ""}
    ${rev ? `<h3>Questions</h3>${rev}` : ""}
    ${r.aar ? `<h3>After-action report</h3><div class="md">${md(String(r.aar))}</div>` : ""}
    ${(run.items || []).length ? `<h3>Objectives</h3><div class="md rr-items">${run.items.map((x) => md(x)).join("")}</div>` : ""}
    <div class="row end"><button class="ghost" id="rr-x">Close</button>${replay ? `<button class="primary" id="rr-play">↻ Play again</button>` : ""}</div></div>`, { wide: true });
  $("#rr-x", b).onclick = closeModal;
  if (replay) $("#rr-play", b).onclick = () => { closeModal(); replay(); };
}

// ---------------- "Back to the mission": while a mission is running, reading pages (Learn, guides, library...) get a button that goes
// straight back to the work. It floats at the bottom right of the page area, so it's there wherever you stop reading.
export function missionBack(pageEl, label, run) {
  const host = pageEl?.parentElement;
  if (!host) return;
  host.querySelectorAll(":scope > .mret").forEach((x) => x.remove());
  if (!label) return;
  host.classList.add("mret-host");
  const d = document.createElement("div");
  d.className = "mret";
  d.innerHTML = `<button class="primary" title="Go back to what you were working on">↩ ${esc(label)}</button>`;
  d.firstChild.onclick = run;
  host.appendChild(d);
}

// ---------------- real tools: before anything that needs the real Wireshark or Autopsy, check it's there - and if it isn't, say so and
// point at the manual's install steps. Resolves true when the tool was found (or the player chose to carry on anyway).
const TOOL_INFO = {
  wireshark: { name: "Wireshark", anchor: "gs-realtools-wireshark", what: "the free packet analyser" },
  autopsy: { name: "Autopsy", anchor: "gs-realtools-autopsy", what: "the free digital forensics program" },
};
export async function needTool(tool, opts = {}) {
  let st;
  try { st = await api("/api/core/realtools"); } catch (e) { return true; }
  if (st[tool]?.found) return true;
  const T = TOOL_INFO[tool];
  return new Promise((res) => {
    const b = modal(`<div class="cf"><h2>🧰 ${T.name} isn't installed yet</h2>
      <p>${esc(opts.why || `This needs the real ${T.name}, ${T.what}.`)} The game couldn't find it on this PC${st[tool]?.where === "saved path" ? " at the path saved on the Real tools page" : ""}.</p>
      <p class="muted small">It's optional: everything else in the game works without it. Installing it takes a few minutes, and once it's in its normal folder the game finds it by itself.</p>
      <div class="row end"><button class="ghost" id="nt-no">Not now</button>${opts.toolsPage ? `<button class="ghost" id="nt-page">Real tools page</button>` : ""}
        <button class="primary" id="nt-how">📖 Show me how to install it</button></div></div>`, { sticky: true });
    $("#nt-no", b).onclick = () => { closeModal(); res(false); };
    $("#nt-how", b).onclick = () => { closeModal(); res(false); const H = window.SSHelp || window.parent?.SSHelp; if (H) H.open(T.anchor); };
    if (opts.toolsPage) $("#nt-page", b).onclick = () => { closeModal(); res(false); opts.toolsPage(); };
  });
}

// ---------------- notes: pages inside one mode's own folder
export function notesPanel(root, mode, opts = {}) {
  let key = opts.key || "general";
  const SH = { "": "My pages", notes: "Notes", chats: "Saved chats", scripts: "Scripts", formulas: "Formulas & queries", processes: "Processes & checklists" };
  const draw = async () => {
    const r = await api("/api/notes/get", { mode, key });
    const own = [...new Set(["general", ...(opts.extraKeys ? opts.extraKeys() : []), ...r.pages.filter((p) => !p.shelf).map((p) => p.key), ...(key.includes("/") ? [] : [key])])];
    const groups = Object.keys(SH).filter((g) => g).map((g) => [g, r.pages.filter((p) => p.shelf === g)]).filter(([, ps]) => ps.length);
    root.innerHTML = `<div class="notes"><div class="row"><select id="nt-page">
        <optgroup label="${SH[""]}">${own.map((p) => `<option value="${esc(p)}" ${p === key ? "selected" : ""}>${esc(p)}</option>`).join("")}</optgroup>
        ${groups.map(([g, ps]) => `<optgroup label="${esc(SH[g])}">${ps.map((p) => `<option value="${esc(p.key)}" ${p.key === key ? "selected" : ""}>${esc(p.title)}</option>`).join("")}</optgroup>`).join("")}</select>
        <button class="mini ghost" id="nt-new">+ Page</button>${key.includes("/") ? `<button class="mini ghost danger" id="nt-del" title="Delete this page">Delete</button>` : ""}<span class="grow"></span><span class="muted" id="nt-st"></span></div>
      <textarea id="nt-text" spellcheck="true" placeholder="Your notes - IPs, counts, times, what you checked. Saved automatically. The mentor can read these too.">${esc(r.text)}</textarea></div>`;
    $("#nt-page", root).onchange = (e) => { key = e.target.value; draw(); };
    $("#nt-new", root).onclick = () => { const n = prompt("Name for the new page (letters, numbers, - and _):"); if (n) { key = n.replace(/[^\w-]/g, "").slice(0, 40) || "general"; draw(); } };
    if ($("#nt-del", root)) $("#nt-del", root).onclick = async () => {
      if (!(await confirmBox("Delete this page? This can't be undone.", "Delete"))) return;
      await api("/api/notes/save", { mode, key, text: "" });
      key = "general"; draw();
    };
    const ta = $("#nt-text", root);
    const save = debounce(async () => { await api("/api/notes/save", { mode, key, text: ta.value }); $("#nt-st", root).textContent = "saved"; }, 500);
    ta.oninput = () => { $("#nt-st", root).textContent = "saving…"; save(); };
  };
  const onChange = (e) => { if (!document.body.contains(root)) { window.removeEventListener("ss-notes", onChange); return; } if (e.detail.mode === mode && document.activeElement !== $("#nt-text", root)) draw(); };
  window.addEventListener("ss-notes", onChange);
  draw();
  return { setKey: (k) => { key = k; draw(); } };
}

// ---------------- app feel: no browser back/forward, and the game's own right-click menus
// The game runs in a Chrome app window. These make it behave like a desktop app: mouse back/forward buttons and Alt+arrows do nothing,
// browser shortcuts that would save, print or show the page source are switched off, dropping a file on the window doesn't open it,
// and right-click shows a menu built for what you clicked on instead of Chrome's.
const CTX = { providers: [], anchors: null, menu: null };

// A mode can add its own right-click items: fn(target, {sel, doc}) -> [{label, run, disabled?}] or nothing. Each provider checks that the target
// is on its own screens (e.g. target.closest(".cp")), so providers from modes you've left never fire.
export function ctxProvider(fn) { CTX.providers.push(fn); }

const CTX_CSS = `.ctxmenu { position: fixed; z-index: 9999; min-width: 200px; max-width: 360px; padding: 5px; background: var(--panel, #10202b); border: 1px solid var(--border, #24404f);
  border-radius: 10px; box-shadow: 0 10px 30px rgba(0, 0, 0, .45); display: flex; flex-direction: column; }
.ctxmenu button { display: flex; justify-content: space-between; gap: 18px; align-items: center; text-align: left; border: 0; background: transparent; padding: 7px 10px;
  border-radius: 6px; font-size: 13px; color: inherit; cursor: pointer; }
.ctxmenu button:hover:not([disabled]), .ctxmenu button:focus { background: var(--hover, #17324a); outline: none; }
.ctxmenu button[disabled] { opacity: .4; cursor: default; }
.ctxmenu kbd { font: 11px var(--mono, monospace); opacity: .6; background: none; border: 0; }
.ctx-sep { height: 1px; margin: 4px 6px; background: var(--border, #24404f); }`;

export function installAppFeel(doc = document) {
  if (doc.__ssFeel) return;
  doc.__ssFeel = true;
  if (doc === document && !document.getElementById("ctx-css")) {
    const st = document.createElement("style");
    st.id = "ctx-css";
    st.textContent = CTX_CSS;
    document.head.appendChild(st);
  }
  const win = doc.defaultView;
  const stopNav = (e) => { if (e.button === 3 || e.button === 4) { e.preventDefault(); e.stopPropagation(); } };
  ["mousedown", "mouseup", "pointerdown", "pointerup", "auxclick"].forEach((t) => doc.addEventListener(t, stopNav, true));
  doc.addEventListener("keydown", (e) => {
    const k = e.key.toLowerCase();
    if ((e.altKey && (k === "arrowleft" || k === "arrowright")) || k === "browserback" || k === "browserforward" ||
        ((e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && ["s", "p", "u", "o"].includes(k))) e.preventDefault();
  }, true);
  doc.addEventListener("dragover", (e) => { if (!e.defaultPrevented) { e.preventDefault(); e.dataTransfer.dropEffect = "none"; } });
  doc.addEventListener("drop", (e) => { if (!e.defaultPrevented) e.preventDefault(); });
  if (win === win.top) {      // and if a back navigation slips through anyway, step forward again
    let armed = false;
    const arm = () => { if (!armed) { armed = true; history.pushState({ ss: 1 }, ""); } };
    doc.addEventListener("pointerdown", arm, true);
    doc.addEventListener("keydown", arm, true);
    win.addEventListener("popstate", () => { history.pushState({ ss: 1 }, ""); });
  }
  doc.addEventListener("contextmenu", (e) => { e.preventDefault(); openCtx(e, doc); }, true);
  doc.addEventListener("mousedown", (e) => { if (CTX.menu && !CTX.menu.contains(e.target)) closeCtx(); }, true);
  win.addEventListener("blur", () => closeCtx());
  win.addEventListener("resize", () => closeCtx());
  doc.addEventListener("scroll", () => closeCtx(), true);
}

// ---------------- right-click "Ask your mentor about this": works in every section, whether its mentor is showing or not
const shown = (el) => !!el && el.offsetParent !== null;
function mentorVisible() { return CTX.mentor && document.contains(CTX.mentor.root) && shown(CTX.mentor.root.querySelector("#mn-q")); }
function mentorRoute() {
  if (mentorVisible()) return "visible";
  const tab = [...document.querySelectorAll('[data-t="mentor"]')].find(shown);              // drawer open on another tab
  if (tab) return tab;
  const tog = [...document.querySelectorAll('[data-d="mentor"]')].find(shown)               // a "🧑‍🏫 Mentor" button
    || [...document.querySelectorAll("#ctx-drawer, #ctx-dr, #cx-dr")].find(shown);           // a drawer toggle
  return tog || null;
}
export async function askMentorAbout(text, how = "explain") {
  const q = how === "code"
    ? `Can you explain this code, line by line?\n\n${text}`
    : `Can you explain this: "${text}"`;
  let r = mentorRoute();
  if (!r) { toast("No mentor here", "Open a section to ask its mentor.", "warn"); return; }
  if (r !== "visible") {
    r.click();
    for (let i = 0; i < 30 && !mentorVisible(); i++) {
      await new Promise((ok) => setTimeout(ok, 60));
      if (i === 8 && !mentorVisible()) [...document.querySelectorAll('[data-t="mentor"]')].find(shown)?.click();   // opened on the Notes tab
    }
  }
  if (!mentorVisible()) { toast("Couldn't open the mentor", "Open it with 🧑‍🏫 and try again.", "warn"); return; }
  CTX.mentor.ask(q);
}

function closeCtx() { if (CTX.menu) { CTX.menu.remove(); CTX.menu = null; } }

const EDIT_TYPES = new Set(["text", "search", "url", "email", "tel", "password", "number", ""]);
function editableOf(t) {
  const cm = t.closest?.(".CodeMirror");
  if (cm && cm.CodeMirror) return { cm: cm.CodeMirror };
  const el = t.closest?.("input, textarea, [contenteditable=''], [contenteditable='true']");
  if (!el || el.disabled || el.readOnly) return null;
  if (el.tagName === "INPUT" && !EDIT_TYPES.has((el.getAttribute("type") || "").toLowerCase())) return null;
  return { el };
}

async function clipText() {
  try { return await navigator.clipboard.readText(); } catch (e) { toast("Can't paste", "Allow clipboard access when the game asks, or use Ctrl+V.", "warn"); return null; }
}
const copyText = (t) => navigator.clipboard.writeText(t).then(() => toast("Copied", t.length > 80 ? t.slice(0, 80) + "…" : t, "good", 1600)).catch(() => {});

const askItem = (text, how) => (text && text.trim() && mentorRoute() ? [{ label: "🧑‍🏫 Ask your mentor about this", run: () => askMentorAbout(text.trim().slice(0, 2000), how) }, "-"] : []);

function editItems(ed, doc) {
  if (ed.cm) {
    const cm = ed.cm, has = cm.somethingSelected();
    return [...askItem(has ? cm.getSelection() : "", "code"),
      { label: "Undo", key: "Ctrl+Z", run: () => cm.undo() }, { label: "Redo", key: "Ctrl+Y", run: () => cm.redo() }, "-",
      { label: "Cut", key: "Ctrl+X", disabled: !has, run: () => { copyText(cm.getSelection()); cm.replaceSelection(""); } },
      { label: "Copy", key: "Ctrl+C", disabled: !has, run: () => copyText(cm.getSelection()) },
      { label: "Paste", key: "Ctrl+V", run: async () => { const t = await clipText(); if (t != null) { cm.replaceSelection(t); cm.focus(); } } }, "-",
      { label: "Select all", key: "Ctrl+A", run: () => { cm.execCommand("selectAll"); cm.focus(); } }];
  }
  const el = ed.el;
  const has = el.isContentEditable ? !!doc.getSelection().toString() : el.selectionStart !== el.selectionEnd;
  const cmd = (c) => () => { el.focus(); doc.execCommand(c); };
  const picked = el.isContentEditable ? doc.getSelection().toString() : (el.value || "").slice(el.selectionStart, el.selectionEnd);
  return [...(el.id === "mn-q" ? [] : askItem(picked, "explain")), { label: "Undo", key: "Ctrl+Z", run: cmd("undo") }, { label: "Redo", key: "Ctrl+Y", run: cmd("redo") }, "-",
    { label: "Cut", key: "Ctrl+X", disabled: !has, run: cmd("cut") }, { label: "Copy", key: "Ctrl+C", disabled: !has, run: cmd("copy") },
    { label: "Paste", key: "Ctrl+V", run: async () => { const t = await clipText(); if (t != null) { el.focus(); doc.execCommand("insertText", false, t); } } }, "-",
    { label: "Select all", key: "Ctrl+A", run: () => { el.focus(); el.select ? el.select() : doc.execCommand("selectAll"); } }];
}

const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
async function glossaryAnchor(sel) {
  if (!sel || sel.length > 60) return null;
  if (!CTX.anchors) CTX.anchors = new Set(await fetch("/manual/anchors.json").then((r) => r.json()).then((j) => j.anchors).catch(() => []));
  const s = slug(sel), alt = s.replace(/s$/, "");
  return CTX.anchors.has("g-" + s) ? "g-" + s : CTX.anchors.has("g-" + alt) ? "g-" + alt : null;
}

function rowText(tr) { return [...tr.cells].map((c) => c.innerText.trim()).filter(Boolean).join("\t"); }
function copyItems(t, doc) {
  const out = [];
  const tr = t.closest?.("tr");
  if (tr && tr.cells?.length > 1) out.push({ label: "Copy row", run: () => copyText(rowText(tr)) });
  const blk = t.closest?.("pre, code, .mono, td, .sc-raw, .tb-pre, .pf-body");
  if (blk) {
    const txt = blk.innerText.trim();
    if (txt && txt.length < 20000) out.push({ label: blk.tagName === "TD" ? "Copy cell" : "Copy text", run: () => copyText(txt) });
  }
  const a = t.closest?.("a[href]");
  if (a && /^https?:/.test(a.href) && new URL(a.href).origin !== location.origin) out.push({ label: "Copy link address", run: () => copyText(a.href) });
  return out;
}

async function openCtx(e, doc) {
  closeCtx();
  const t = e.target.nodeType === 1 ? e.target : e.target.parentElement;
  const sel = (doc.getSelection()?.toString() || "").trim();
  const groups = [];
  for (const fn of CTX.providers) {
    try { const r = fn(t, { sel, doc }); if (r && r.length) groups.push(r); } catch (err) { /* a provider's own problem never blocks the menu */ }
  }
  const ed = editableOf(t);
  if (ed) groups.push(editItems(ed, doc));
  else {
    if (sel) {
      const g = [{ label: "Copy", key: "Ctrl+C", run: () => copyText(sel) }];
      const top = window.top;
      const inCode = !!t.closest?.("pre, code, .mono");
      if (mentorRoute()) g.unshift({ label: "🧑‍🏫 Ask your mentor about this", run: () => askMentorAbout(sel.slice(0, 2000), inCode && sel.includes("\n") ? "code" : "explain") });
      const ga = await glossaryAnchor(sel);
      if (ga && top.SSHelp) g.push({ label: `Look up "${sel}" in the glossary`, run: () => top.SSHelp.open(ga) });
      groups.push(g);
    }
    const cp = sel ? [] : copyItems(t, doc);
    if (cp.length) groups.push(cp);
  }
  // Only things that act on what was right-clicked: selected text, a text box, a table row, code or a log line, a link - and a mode's own
  // items (e.g. a campaign beat). Anywhere else right-click does nothing: no menu that just repeats buttons already on screen.
  const items = groups.flatMap((g, i) => (i ? ["-", ...g] : g));
  if (!items.length) return;
  let x = e.clientX, y = e.clientY;
  const fe = doc.defaultView.frameElement;
  if (fe) { const r = fe.getBoundingClientRect(); x += r.left; y += r.top; }
  const m = document.createElement("div");
  m.className = "ctxmenu";
  m.setAttribute("role", "menu");
  m.innerHTML = items.map((it, i) => it === "-" ? `<div class="ctx-sep"></div>`
    : `<button role="menuitem" data-i="${i}" ${it.disabled ? "disabled" : ""}><span>${esc(it.label)}</span>${it.key ? `<kbd>${esc(it.key)}</kbd>` : ""}</button>`).join("");
  document.body.appendChild(m);
  const mw = m.offsetWidth, mh = m.offsetHeight;
  m.style.left = Math.max(4, Math.min(x, innerWidth - mw - 4)) + "px";
  m.style.top = Math.max(4, Math.min(y, innerHeight - mh - 4)) + "px";
  CTX.menu = m;
  m.querySelectorAll("button").forEach((b) => b.onclick = () => { const it = items[+b.dataset.i]; closeCtx(); it.run(); });
  const btns = [...m.querySelectorAll("button:not([disabled])")];
  let k = -1;
  const onKey = (ev) => {
    if (!CTX.menu) { document.removeEventListener("keydown", onKey, true); return; }
    if (ev.key === "Escape") { ev.preventDefault(); closeCtx(); }
    else if (ev.key === "ArrowDown" || ev.key === "ArrowUp") { ev.preventDefault(); k = (k + (ev.key === "ArrowDown" ? 1 : -1) + btns.length) % btns.length; btns[k].focus(); }
  };
  document.addEventListener("keydown", onKey, true);
}

// ---------------- jumping between sections: only "where to go" travels, never progress
// jump("academy", {lesson: "6.2", back: {...}}) switches section; the target reads it once with takeHandoff()
export function jump(mode, handoff = null) {
  try { if (handoff) sessionStorage.setItem("ss.handoff." + mode, JSON.stringify(handoff)); } catch (e) { /* storage off */ }
  window.dispatchEvent(new CustomEvent("ss-jump", { detail: { mode } }));
}
export function takeHandoff(mode) {
  try {
    const v = sessionStorage.getItem("ss.handoff." + mode);
    sessionStorage.removeItem("ss.handoff." + mode);
    return v ? JSON.parse(v) : null;
  } catch (e) { return null; }
}
