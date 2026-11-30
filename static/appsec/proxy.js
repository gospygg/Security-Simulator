// AppSec - the Burp-style Proxy: Browser, HTTP history, Intercept, Repeater, Intruder, Decoder, Scanner, Exploit server, Levels.
import { toolStrip } from "/static/tools.js";
import { $, $$, esc, toast, confirmBox } from "/static/core.js";
import { S, sec, LEVEL_TAG } from "./ctx.js";
import { mentorAsk, sessionChanged, drawCtx } from "./app.js";

const TABS = [["browser", "🌐 Browser"], ["history", "📜 HTTP history"], ["intercept", "✋ Intercept"], ["repeater", "🔁 Repeater"], ["intruder", "🎯 Intruder"],
              ["decoder", "🧩 Decoder"], ["scanner", "🛰️ Scanner"], ["exploit", "💣 Exploit server"], ["levels", "⚙️ Levels"]];
const X = { el: null, poll: null, hist: [], filter: { src: "all", q: "", hideLab: true } };

export function unmount() { leave(); }
export function leave() { clearInterval(X.poll); X.poll = null; }

export async function draw(el, arg) {
  X.el = el;
  if (arg?.tab) S.ptab = arg.tab;
  document.body.dataset.help = "appsec-proxy-" + (TABS.some(([k]) => k === S.ptab) ? S.ptab : "browser");
  el.innerHTML = `<div class="px"><div class="px-tabs">${TABS.map(([k, l]) => `<button class="${k === S.ptab ? "on" : ""}" data-t="${k}">${l}<span class="tb-b" id="tb-${k}"></span></button>`).join("")}</div>
    <div class="px-body" id="px-body"></div></div>`;
  toolStrip(el, "burp", S.ptab);
  $$(".px-tabs button", el).forEach((b) => b.onclick = () => { S.ptab = b.dataset.t; localStorage.setItem("as.ptab", S.ptab); draw(el); });
  leave();
  const body = $("#px-body", el);
  await ({ browser, history, intercept, repeater, intruder, decoder, scanner, exploit, levels }[S.ptab] || browser)(body, arg);
}

// ============================================================ Browser
async function browser(body, arg) {
  if (arg?.url) S.browserPath = arg.url;
  const full = (p) => (p.startsWith("http") ? p : S.origin + (p.startsWith("/") ? p : "/" + p));
  body.innerHTML = `<div class="br"><div class="br-bar"><button class="mini" id="br-home" title="Home">⌂</button><button class="mini" id="br-reload" title="Reload">↻</button>
      <input id="br-url" class="mono" value="${esc(S.browserPath)}"><button class="primary mini" id="br-go">Go</button>
      <span class="muted small" id="br-note">All traffic goes through your proxy (see HTTP history).</span></div>
      <iframe id="br-frame" src="${esc(full(S.browserPath))}" sandbox="allow-forms allow-scripts allow-same-origin allow-modals allow-popups"></iframe></div>`;
  const fr = $("#br-frame", body);
  const load = (p) => { S.browserPath = p; $("#br-url", body).value = p; fr.src = full(p); };
  $("#br-go", body).onclick = () => load($("#br-url", body).value.trim() || "/");
  $("#br-url", body).onkeydown = (e) => { if (e.key === "Enter") $("#br-go", body).click(); };
  $("#br-home", body).onclick = () => load("/");
  $("#br-reload", body).onclick = () => { fr.src = fr.src; };
  // keep the address bar roughly in sync with what the frame navigated to (we can see it in our own history)
  let last = 0;
  X.poll = setInterval(async () => {
    try {
      const r = await sec("history", { since: last });
      if (!r.items.length) return;
      last = r.items[r.items.length - 1].id;
      const nav_ = r.items.filter((h) => h.source === "browser" && h.method === "GET" && h.mime === "text/html" && h.status === 200).pop();
      if (nav_ && document.activeElement !== $("#br-url", body)) { S.browserPath = nav_.url; $("#br-url", body).value = S.browserPath; }
    } catch (e) { /* ignore */ }
  }, 1500);
  const r = await sec("intercept");
  if (r.on) $("#br-note", body).innerHTML = `<span class="warn">✋ Intercept is ON - pages will wait until you forward them in the Intercept tab.</span>`;
}

// ============================================================ HTTP history
async function history(body) {
  body.innerHTML = `<div class="hist"><div class="hist-top"><div class="row wrap small">
      <select id="hf-src"><option value="all">All sources</option><option>browser</option><option>repeater</option><option>intruder</option><option>scanner</option></select>
      <input id="hf-q" placeholder="Filter URL…" style="width:200px"><label class="check inline"><input type="checkbox" id="hf-lab" ${X.filter.hideLab ? "checked" : ""}> hide intruder/scanner noise</label>
      <span class="grow"></span><button class="mini ghost" id="hf-clear">Clear history</button></div>
      <div class="hist-list" id="hist-list"></div></div><div class="hist-detail" id="hist-detail"><div class="empty muted">Click a request to see it.</div></div></div>`;
  $("#hf-src", body).value = X.filter.src;
  $("#hf-q", body).value = X.filter.q;
  $("#hf-src", body).onchange = (e) => { X.filter.src = e.target.value; list(); };
  $("#hf-q", body).oninput = (e) => { X.filter.q = e.target.value.toLowerCase(); list(); };
  $("#hf-lab", body).onchange = (e) => { X.filter.hideLab = e.target.checked; list(); };
  $("#hf-clear", body).onclick = async () => { await sec("history_clear"); X.hist = []; list(); };
  const fetchNew = async () => {
    const since = X.hist.length ? X.hist[X.hist.length - 1].id : 0;
    const r = await sec("history", { since });
    if (since && r.items.length && r.items[0].id <= since) X.hist = [];
    if (r.items.length) { X.hist = X.hist.concat(r.items).slice(-500); list(); }
  };
  const list = () => {
    const f = X.filter;
    const rows = X.hist.filter((h) => (f.src === "all" || h.source === f.src) && (!f.hideLab || !["intruder", "scanner"].includes(h.source) || f.src !== "all") &&
      (!f.q || h.url.toLowerCase().includes(f.q))).slice().reverse();
    $("#hist-list", body).innerHTML = `<table class="tbl small"><tr><th>#</th><th>Method</th><th>URL</th><th>Status</th><th>Length</th><th>Type</th><th>From</th></tr>
      ${rows.map((h) => `<tr class="click ${S.selected?.id === h.id ? "sel" : ""} st-${String(h.status)[0]}" data-id="${h.id}"><td>${h.id}</td><td>${h.method}</td>
        <td class="mono url">${esc(h.url)}</td><td>${h.status}</td><td>${h.length}</td><td>${esc(h.mime.replace("text/", "").replace("application/", ""))}</td><td>${h.source}</td></tr>`).join("")}</table>
      ${rows.length ? "" : `<div class="empty muted">No requests yet. Browse the portal in the Browser tab.</div>`}`;
    $$("#hist-list tr.click", body).forEach((tr) => tr.onclick = () => show(+tr.dataset.id));
  };
  const show = async (id) => {
    S.selected = await sec("history_item", { id });
    $$("#hist-list tr.click", body).forEach((tr) => tr.classList.toggle("sel", +tr.dataset.id === id));
    const d = S.selected;
    $("#hist-detail", body).innerHTML = `<div class="row wrap"><b>#${d.id}</b><span class="mono small">${esc(d.method)} ${esc(d.url)}</span><span class="grow"></span>
        <button class="mini" id="hd-rep">🔁 Send to Repeater</button><button class="mini" id="hd-int">🎯 Send to Intruder</button>
        <button class="mini" id="hd-dec">🧩 Decode selection</button><button class="mini ghost" id="hd-ask">🧑‍🏫 Explain</button></div>
      <div class="rr"><div><div class="label">Request</div><pre class="raw">${esc(d.req_raw)}</pre></div><div><div class="label">Response · ${d.status} · ${d.length} bytes · ${d.ms} ms</div>
        <pre class="raw">${esc(d.resp_raw.slice(0, 60000))}</pre></div></div>`;
    $("#hd-rep", body).onclick = () => { S.repeater = d.req_raw; S.ptab = "repeater"; draw(X.el); };
    $("#hd-int", body).onclick = () => { S.intruder = d.req_raw; S.ptab = "intruder"; draw(X.el); };
    $("#hd-dec", body).onclick = () => { const t = String(getSelection() || ""); if (!t) return toast("Decoder", "Select some text in the request or response first.", "warn"); S.decoderIn = t; S.ptab = "decoder"; draw(X.el); };
    $("#hd-ask", body).onclick = () => mentorAsk("Explain this request and response for a beginner. What's interesting about it from a security point of view?");
  };
  X.hist = [];
  await fetchNew();
  X.poll = setInterval(() => fetchNew().catch(() => {}), 2000);
}

// ============================================================ Intercept
async function intercept(body) {
  let sel = null;
  const render = async () => {
    const r = await sec("intercept");
    const q = r.queue;
    if (!q.some((x) => x.id === sel)) sel = q[0]?.id || null;
    const cur = q.find((x) => x.id === sel);
    const keep = $("#ic-raw", body)?.dataset.id === sel ? $("#ic-raw", body).value : null;
    body.innerHTML = `<div class="ic"><div class="row"><button class="${r.on ? "primary" : ""}" id="ic-tog">${r.on ? "✋ Intercept is ON" : "Intercept is off"}</button>
        <span class="muted small">${r.on ? "Browser requests wait here until you Forward (optionally edited) or Drop them. Turn it off when you're done." : "Turn it on, then do something in the Browser tab."}</span></div>
      <div class="ic-grid"><div class="ic-q">${q.map((x) => `<div class="li ${x.id === sel ? "on" : ""}" data-id="${x.id}"><span class="mono small">${esc(x.raw.split("\n")[0])}</span></div>`).join("") || `<div class="muted small pad-s">Nothing waiting.</div>`}</div>
        <div class="ic-ed">${cur ? `<textarea id="ic-raw" data-id="${cur.id}" class="raw-ed" spellcheck="false">${esc(keep ?? cur.raw)}</textarea>
          <div class="row"><button class="primary" id="ic-fwd">Forward ▶</button><button id="ic-drop">Drop</button><button class="mini ghost" id="ic-rep">Copy to Repeater</button>
          <span class="muted small">Edit cookies, parameters or the body before forwarding.</span></div>` : `<div class="empty muted">Requests appear here while Intercept is on.</div>`}</div></div></div>`;
    $("#ic-tog", body).onclick = async () => { await sec("intercept", { on: !r.on }); render(); };
    $$(".ic-q .li", body).forEach((x) => x.onclick = () => { sel = x.dataset.id; render(); });
    if (cur) {
      $("#ic-fwd", body).onclick = async () => { await sec("intercept_act", { id: cur.id, action: "forward", raw: $("#ic-raw", body).value }); sel = null; render(); };
      $("#ic-drop", body).onclick = async () => { await sec("intercept_act", { id: cur.id, action: "drop" }); sel = null; render(); };
      $("#ic-rep", body).onclick = () => { S.repeater = $("#ic-raw", body).value; S.ptab = "repeater"; draw(X.el); };
    }
  };
  await render();
  X.poll = setInterval(() => { if (document.activeElement?.id !== "ic-raw") render().catch(() => {}); }, 1500);
}

// ============================================================ Repeater
const TEMPLATES = {
  "GET /": "GET / HTTP/1.1\nHost: 127.0.0.1:8767\n\n",
  "Login (POST)": "POST /login HTTP/1.1\nHost: 127.0.0.1:8767\nContent-Type: application/x-www-form-urlencoded\n\nusername=you&password=Password1%21",
  "API /api/me": "GET /api/me HTTP/1.1\nHost: 127.0.0.1:8767\nAuthorization: Bearer PASTE.TOKEN.HERE\n\n",
  "API login (JSON)": "POST /api/login HTTP/1.1\nHost: 127.0.0.1:8767\nContent-Type: application/json\n\n{\"username\": \"you\", \"password\": \"Password1!\"}",
};

async function repeater(body) {
  const raw = S.repeater || TEMPLATES["GET /"];
  body.innerHTML = `<div class="rp"><div class="rp-req"><div class="row"><b>Request</b><span class="grow"></span><select id="rp-tpl"><option value="">Templates…</option>${Object.keys(TEMPLATES).map((k) => `<option>${esc(k)}</option>`).join("")}</select>
        <button class="mini" id="rp-enc" title="URL-encode the selected text">URL-encode selection</button><button class="primary" id="rp-send">Send ▶</button></div>
      <textarea id="rp-raw" class="raw-ed" spellcheck="false">${esc(raw)}</textarea>
      <div class="muted small">Format: request line, headers, a blank line, then the body. Content-Length is added for you. Ctrl+Enter sends.</div></div>
    <div class="rp-res"><div class="row"><b>Response</b><span class="muted small" id="rp-meta"></span><span class="grow"></span><label class="check inline small"><input type="checkbox" id="rp-render"> Render</label>
      <button class="mini ghost" id="rp-ask">🧑‍🏫 Explain</button></div><div id="rp-out"><div class="empty muted">Press Send.</div></div></div></div>`;
  const ta = $("#rp-raw", body);
  ta.oninput = () => { S.repeater = ta.value; };
  $("#rp-tpl", body).onchange = (e) => { if (e.target.value) { ta.value = TEMPLATES[e.target.value]; S.repeater = ta.value; } e.target.value = ""; };
  $("#rp-enc", body).onclick = () => {
    const a = ta.selectionStart, b = ta.selectionEnd;
    if (a === b) return toast("URL-encode", "Select the text to encode first.", "warn");
    ta.setRangeText(encodeURIComponent(ta.value.slice(a, b)).replace(/'/g, "%27"), a, b, "select");
    S.repeater = ta.value;
  };
  let lastRaw = null;
  const show = () => {
    if (!lastRaw) return;
    const bodyStart = lastRaw.raw.indexOf("\r\n\r\n");
    $("#rp-out", body).innerHTML = $("#rp-render", body).checked ? `<iframe class="rp-frame" sandbox="" srcdoc="${esc(lastRaw.raw.slice(bodyStart + 4))}"></iframe>` : `<pre class="raw">${esc(lastRaw.raw)}</pre>`;
  };
  $("#rp-render", body).onchange = show;
  $("#rp-send", body).onclick = async () => {
    try {
      lastRaw = await sec("repeat", { raw: ta.value });
      $("#rp-meta", body).textContent = ` · ${lastRaw.status} · ${lastRaw.length} bytes · ${lastRaw.ms} ms`;
      S.selected = { req_raw: ta.value, resp_raw: lastRaw.raw };
      show();
    } catch (e) { toast("Repeater", e.message, "bad"); }
  };
  ta.onkeydown = (e) => { if (e.key === "Enter" && e.ctrlKey) { e.preventDefault(); $("#rp-send", body).click(); } };
  $("#rp-ask", body).onclick = () => mentorAsk("Here's what I sent in Repeater and what came back. What does it tell me, and what should I try next?");
}

// ============================================================ Intruder
async function intruder(body) {
  const lists = (await sec("wordlists")).lists;
  const raw = S.intruder || "POST /login HTTP/1.1\nHost: 127.0.0.1:8767\nContent-Type: application/x-www-form-urlencoded\n\nusername=mlee&password=§guess§";
  body.innerHTML = `<div class="in"><div class="in-cfg"><div class="row"><b>1. Positions</b><span class="grow"></span><button class="mini" id="in-mark">Add § around selection</button><button class="mini ghost" id="in-clr">Clear §</button></div>
      <textarea id="in-raw" class="raw-ed short" spellcheck="false">${esc(raw)}</textarea>
      <div class="muted small">Every §…§ is replaced by the same payload on each request.</div>
      <div class="row"><b>2. Payloads</b><select id="in-list"><option value="">Load a list…</option>${Object.keys(lists).map((k) => `<option>${esc(k)}</option>`).join("")}</select></div>
      <textarea id="in-pay" class="raw-ed short" placeholder="one payload per line"></textarea>
      <div class="row"><b>3. Grep</b><input id="in-grep" placeholder="flag responses containing… (optional)" class="grow"><button class="primary" id="in-go">Start attack ▶</button></div></div>
    <div class="in-res" id="in-res"><div class="empty muted">Results appear here. Sort by Status or Length - the odd one out is usually the interesting one.</div></div></div>`;
  const ta = $("#in-raw", body);
  ta.oninput = () => { S.intruder = ta.value; };
  $("#in-mark", body).onclick = () => {
    const a = ta.selectionStart, b = ta.selectionEnd;
    ta.setRangeText("§" + ta.value.slice(a, b) + "§", a, b, "end");
    S.intruder = ta.value;
  };
  $("#in-clr", body).onclick = () => { ta.value = ta.value.replace(/§/g, ""); S.intruder = ta.value; };
  $("#in-list", body).onchange = (e) => { if (e.target.value) $("#in-pay", body).value = lists[e.target.value].join("\n"); e.target.value = ""; };
  $("#in-go", body).onclick = async () => {
    $("#in-res", body).innerHTML = `<div class="loading">Attacking…</div>`;
    try {
      const r = await sec("intruder", { raw: ta.value, payloads: $("#in-pay", body).value, grep: $("#in-grep", body).value });
      let rows = r.rows.map((x, i) => ({ ...x, i: i + 1 }));
      let sortKey = "i", dir = 1;
      const render = () => {
        const sorted = rows.slice().sort((a, b) => (a[sortKey] > b[sortKey] ? 1 : a[sortKey] < b[sortKey] ? -1 : 0) * dir);
        $("#in-res", body).innerHTML = `<table class="tbl small"><tr>${[["i", "#"], ["payload", "Payload"], ["status", "Status"], ["length", "Length"], ["ms", "ms"], ["match", "Grep"]].map(([k, l]) =>
          `<th class="click" data-k="${k}">${l}${sortKey === k ? (dir > 0 ? " ▲" : " ▼") : ""}</th>`).join("")}</tr>
          ${sorted.map((x) => `<tr class="click ${x.match ? "hl" : ""}" data-i="${x.i}"><td>${x.i}</td><td class="mono">${esc(x.payload)}</td><td>${x.status}</td><td>${x.length}</td><td>${x.ms}</td><td>${x.match ? "✔" : ""}</td></tr>`).join("")}</table>
          <pre class="raw" id="in-view">Click a row to see its response.</pre>`;
        $$("th[data-k]", body).forEach((th) => th.onclick = () => { if (sortKey === th.dataset.k) dir = -dir; else { sortKey = th.dataset.k; dir = 1; } render(); });
        $$("tr[data-i]", body).forEach((tr) => tr.onclick = () => { $("#in-view", body).textContent = rows[+tr.dataset.i - 1].resp; });
      };
      render();
    } catch (e) { $("#in-res", body).innerHTML = `<p class="bad">${esc(e.message)}</p>`; }
  };
}

// ============================================================ Decoder
async function decoder(body) {
  const ops = [["smart", "✨ Smart decode"], ["url_dec", "URL decode"], ["url_enc", "URL encode"], ["url_enc_all", "URL encode all"], ["html_dec", "HTML decode"],
               ["html_enc", "HTML encode"], ["b64_dec", "Base64 decode"], ["b64_enc", "Base64 encode"], ["hex_dec", "Hex decode"], ["hex_enc", "Hex encode"],
               ["md5", "MD5"], ["sha1", "SHA-1"], ["sha256", "SHA-256"]];
  body.innerHTML = `<div class="pad dec"><div class="two"><div><div class="label">Input</div><textarea id="dc-in" class="raw-ed short" spellcheck="false">${esc(S.decoderIn || "")}</textarea></div>
      <div><div class="label">Output</div><textarea id="dc-out" class="raw-ed short" spellcheck="false" readonly></textarea></div></div>
    <div class="row wrap">${ops.map(([k, l]) => `<button class="mini" data-op="${k}">${l}</button>`).join("")}<button class="mini ghost" id="dc-swap">⇄ Output → Input</button></div>
    <h3>JWT tools</h3><div class="two"><div><div class="label">Token</div><textarea id="jw-tok" class="raw-ed short" spellcheck="false" placeholder="eyJ..."></textarea>
        <div class="row"><button class="mini" id="jw-dec">Decode</button><button class="mini" id="jw-crack">Crack HS256 secret (wordlist)</button></div><pre class="raw small" id="jw-out"></pre></div>
      <div><div class="label">Sign a token</div><textarea id="jw-json" class="raw-ed short" spellcheck="false">{"header": {"alg": "HS256", "typ": "JWT"}, "payload": {"sub": "you", "role": "user"}}</textarea>
        <div class="row"><input id="jw-sec" placeholder="secret (ignored for alg none)" class="grow"><button class="mini primary" id="jw-sign">Sign</button></div>
        <textarea id="jw-signed" class="raw-ed tiny" readonly placeholder="signed token appears here"></textarea>
        <div class="row"><button class="mini ghost" id="jw-rep">Use in Repeater (Authorization header to /api/me)</button></div></div></div></div>`;
  $$("[data-op]", body).forEach((b) => b.onclick = async () => {
    try { $("#dc-out", body).value = (await sec("decode", { op: b.dataset.op, text: $("#dc-in", body).value })).out; }
    catch (e) { toast("Decoder", e.message, "bad"); }
  });
  $("#dc-in", body).oninput = (e) => { S.decoderIn = e.target.value; };
  $("#dc-swap", body).onclick = () => { $("#dc-in", body).value = $("#dc-out", body).value.replace(/\n\n\(steps:.*\)$|\n\n\(nothing to decode\)$/s, ""); S.decoderIn = $("#dc-in", body).value; };
  $("#jw-dec", body).onclick = async () => { try { $("#jw-out", body).textContent = (await sec("decode", { op: "jwt_dec", text: $("#jw-tok", body).value })).out; } catch (e) { toast("JWT", e.message, "bad"); } };
  $("#jw-crack", body).onclick = async () => {
    try {
      const r = await sec("jwt_crack", { token: $("#jw-tok", body).value });
      $("#jw-out", body).textContent = r.found ? `🔓 Secret found after ${r.tried} guesses: ${r.secret}` : `Not in the wordlist (${r.tried} tried).`;
      if (r.found) $("#jw-sec", body).value = r.secret;
    } catch (e) { toast("JWT", e.message, "bad"); }
  };
  $("#jw-sign", body).onclick = async () => { try { $("#jw-signed", body).value = (await sec("decode", { op: "jwt_sign", text: $("#jw-json", body).value, secret: $("#jw-sec", body).value })).out; } catch (e) { toast("JWT", e.message, "bad"); } };
  $("#jw-rep", body).onclick = () => {
    S.repeater = `GET /api/me HTTP/1.1\nHost: 127.0.0.1:8767\nAuthorization: Bearer ${$("#jw-signed", body).value.trim()}\n\n`;
    S.ptab = "repeater";
    draw(X.el);
  };
}

// ============================================================ Scanner (sandbox) / Exploit server / Levels
async function scanner(body) {
  const kind = S.sess?.session?.kind;
  body.innerHTML = `<div class="pad"><h2>🛰️ Scanner (DAST)</h2><p class="muted">Crawls the portal and sends attack payloads, then reports what it thinks it found. Scanners are fast and noisy - you confirm findings in Repeater.</p>
    ${kind === "practice" ? `<button class="primary" id="sc-go">Run a scan</button>` : `<p class="warn">In missions and Free Roam, scanning is part of a task (see 📋 Tasks). Open the Practice sandbox to scan freely.</p>`}
    <div id="sc-out"></div></div>`;
  $("#sc-go", body)?.addEventListener("click", async () => {
    $("#sc-out", body).innerHTML = `<div class="loading">Scanning…</div>`;
    const r = await sec("scan");
    $("#sc-out", body).innerHTML = findingsHtml(r.findings);
  });
}

export function findingsHtml(fs, marks = null) {
  return `<table class="tbl small find"><tr><th>#</th><th>Severity</th><th>Confidence</th><th>Finding</th>${marks ? "<th>Your call</th>" : ""}</tr>
    ${fs.map((f) => `<tr><td>${f.n}</td><td><span class="sev sev-${f.severity}">${f.severity}</span></td><td>${esc(f.confidence)}</td>
      <td><b>${esc(f.title)}</b><div class="mono small">${esc(f.url)}</div><details><summary class="small">Evidence · ${esc(f.cwe)} · ${esc(f.owasp)}</summary><pre class="raw small">${esc(f.evidence)}</pre></details></td>
      ${marks ? `<td class="nowrap"><label class="check inline"><input type="radio" name="m${f.n}" value="tp" ${marks[f.n] === "tp" ? "checked" : ""}> Real</label>
        <label class="check inline"><input type="radio" name="m${f.n}" value="fp" ${marks[f.n] === "fp" ? "checked" : ""}> False positive</label></td>` : ""}</tr>`).join("")}</table>`;
}

async function exploit(body) {
  const r = await sec("exploit_get");
  body.innerHTML = `<div class="pad"><h2>💣 Exploit server</h2><p class="muted">Your 'attacker website' at <span class="mono">${esc(r.url)}/</span> - a different origin from the portal. Write HTML here, save, then open it as the victim (in the Browser, while signed in to the portal).</p>
    <textarea id="ex-html" class="raw-ed" spellcheck="false">${esc(r.html)}</textarea>
    <div class="row"><button class="primary" id="ex-save">Save</button><button id="ex-open">Save & open as the victim ▶</button>
      <button class="mini ghost" id="ex-tpl">Insert a CSRF form template</button></div></div>`;
  $("#ex-save", body).onclick = async () => { await sec("exploit_set", { html: $("#ex-html", body).value }); toast("Saved", "Exploit page updated.", "good"); };
  $("#ex-open", body).onclick = async () => { await sec("exploit_set", { html: $("#ex-html", body).value }); S.ptab = "browser"; draw(X.el, { url: r.url + "/" }); };
  $("#ex-tpl", body).onclick = () => {
    $("#ex-html", body).value = `<!-- Runs in the victim's browser. The portal cookie is attached automatically. -->
<form method="POST" action="${S.origin}/account/email">
  <input type="hidden" name="email" value="pwned@evil.example">
</form>
<script>document.forms[0].submit();</script>
`;
  };
}

async function levels(body) {
  const st = (await sec("portal")) || {};
  const sandbox = S.sess?.session?.kind === "practice";
  const names = (await sec("learn_catalog")).vuln_names;
  body.innerHTML = `<div class="pad"><h2>⚙️ Vulnerability levels</h2>
    <p class="muted">low = wide open · medium = a naive fix you can bypass · high = fixed properly. ${sandbox ? "Change them freely here." : "Missions set these for you; open the Practice sandbox to change them."}</p>
    <table class="tbl lv-tbl">${Object.entries(st.levels).map(([v, l]) => `<tr><td><b>${esc(names[v] || v)}</b></td><td>${sandbox ? ["low", "medium", "high"].map((x) =>
      `<label class="check inline"><input type="radio" name="lv-${v}" value="${x}" ${x === l ? "checked" : ""}> ${x}</label>`).join("") : LEVEL_TAG(l)}</td>
      <td><a href="#" data-lab="${v}" class="small">lab guide</a></td></tr>`).join("")}</table>
    ${sandbox ? `<div class="row"><button class="primary" id="lv-save">Apply levels</button><button id="lv-all-low">All low</button><button id="lv-all-med">All medium</button><button id="lv-all-high">All high</button>
      <button class="ghost" id="lv-reset">Reset the portal (new data & flags)</button></div>` : ""}
    <h3>Attacks that succeeded</h3>${st.events.length ? `<ul>${st.events.map((e) => `<li><b>${esc(e.name)}</b> <span class="muted small">${esc(e.detail)}</span></li>`).join("")}</ul>` : `<p class="muted">None yet.</p>`}</div>`;
  $$("[data-lab]", body).forEach((a) => a.onclick = (e) => { e.preventDefault(); S.go("labs", { vuln: a.dataset.lab }); });
  if (!sandbox) return;
  const apply = async (all) => {
    const lv = {};
    for (const v of Object.keys(st.levels)) lv[v] = all || body.querySelector(`input[name=lv-${v}]:checked`).value;
    await sec("levels", { levels: lv });
    await sessionChanged();
    levels(body);
    toast("Levels", "Applied.", "good");
  };
  $("#lv-save", body).onclick = () => apply(null);
  $("#lv-all-low", body).onclick = () => apply("low");
  $("#lv-all-med", body).onclick = () => apply("medium");
  $("#lv-all-high", body).onclick = () => apply("high");
  $("#lv-reset", body).onclick = async () => { if (await confirmBox("Reset the portal? Accounts, messages and flags are recreated.", "Reset")) { await sec("portal_reset"); await sessionChanged(); levels(body); } };
}
