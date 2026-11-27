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
    <div class="mentor-bar"><span class="dot" id="mn-dot"></span><span id="mn-model" class="muted">checking AI…</span><span class="grow"></span>
      <button class="mini ghost" id="mn-clear" title="Start a new conversation">New chat</button></div>
    <div class="mentor-log" id="mn-log"></div>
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
    const st = await api("/api/ai/status").catch(() => ({ running: false }));
    $("#mn-dot", root).className = "dot " + (st.running && st.model ? "ok" : "bad");
    $("#mn-model", root).textContent = st.running ? (st.model ? `${name} · ${st.model}` : "Pick a model in Settings ▸ AI Mentor") : "AI is offline (start Ollama) - the guides and Learn still work";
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
        out.innerHTML = p.text ? md(p.text) : `<span class="muted">thinking… ${p.secs || 0}s</span>`;
        log.scrollTop = log.scrollHeight;
        if (p.done) { if (p.error) out.innerHTML = `<span class="bad">${esc(p.error)}</span>`; break; }
      }
    } catch (e) { out.innerHTML = `<span class="bad">${esc(e.message)}</span>`; }
    out.classList.remove("pending");
    busy = false; job = null;
  };
  $("#mn-send", root).onclick = () => { const t = $("#mn-q", root); ask(t.value); t.value = ""; };
  $("#mn-q", root).onkeydown = (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("#mn-send", root).click(); } };
  $("#mn-clear", root).onclick = async () => { await api("/api/ai/clear", { mode }); load(); };
  root.querySelectorAll("[data-q]").forEach((b) => b.onclick = () => ask(b.dataset.q));
  load();
  return { ask, reload: load };
}

// ---------------- notes: pages inside one mode's own folder
export function notesPanel(root, mode, opts = {}) {
  let key = opts.key || "general";
  const draw = async () => {
    const r = await api("/api/notes/get", { mode, key });
    const pages = [...new Set(["general", ...(opts.extraKeys ? opts.extraKeys() : []), ...r.pages.map((p) => p.key), key])];
    root.innerHTML = `<div class="notes"><div class="row"><select id="nt-page">${pages.map((p) => `<option ${p === key ? "selected" : ""}>${esc(p)}</option>`).join("")}</select>
        <button class="mini ghost" id="nt-new">+ Page</button><span class="grow"></span><span class="muted" id="nt-st"></span></div>
      <textarea id="nt-text" spellcheck="true" placeholder="Your notes - IPs, counts, times, what you checked. Saved automatically.">${esc(r.text)}</textarea></div>`;
    $("#nt-page", root).onchange = (e) => { key = e.target.value; draw(); };
    $("#nt-new", root).onclick = () => { const n = prompt("Name for the new page (letters, numbers, - and _):"); if (n) { key = n.replace(/[^\w-]/g, "").slice(0, 40) || "general"; draw(); } };
    const ta = $("#nt-text", root);
    const save = debounce(async () => { await api("/api/notes/save", { mode, key, text: ta.value }); $("#nt-st", root).textContent = "saved"; }, 500);
    ta.oninput = () => { $("#nt-st", root).textContent = "saving…"; save(); };
  };
  draw();
  return { setKey: (k) => { key = k; draw(); } };
}
