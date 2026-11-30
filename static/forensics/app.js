// Digital Forensics mode - an Autopsy-style workspace, cases (story / free roam / challenge), learning, drills and the
// bridge to the real Autopsy. Owns nothing outside #root.
import { $, $$, esc, toast, modal, closeModal, confirmBox, md, mentorPanel, notesPanel, modeApi, api, needTool, missionBack, doneMission } from "/static/core.js";
import { toolStrip } from "/static/tools.js";

const fx = modeApi("forensics");
const S = { page: "home", view: null, drawer: localStorage.getItem("fx.drawer") || "qs", drawerOpen: localStorage.getItem("fx.drawerOpen") !== "0",
  node: "volume", sel: null, tab: "app", rows: [], rowKind: "files", open: new Set(["/"]), root: null, clock: null, showLab: false };
const NAV = [["home", "🏠", "Home"], ["case", "🗂️", "Case"], ["learn", "🎓", "Learn"], ["drills", "🔥", "Drills"], ["tools", "🧰", "Real tools"]];
let mentor = null;

export async function mount(root) {
  if (!document.getElementById("css-fx")) {
    const l = document.createElement("link");
    l.id = "css-fx"; l.rel = "stylesheet"; l.href = "/static/forensics/forensics.css";
    document.head.appendChild(l);
    await new Promise((r) => { l.onload = r; l.onerror = r; });
  }
  S.root = root;
  root.innerHTML = `<div class="fx ${S.drawerOpen ? "" : "no-drawer"}">
    <aside class="fx-nav"><div class="fx-brand">🔍 <b>Digital Forensics</b><span>Bayside County Sheriff's Office<br>Digital Evidence Unit</span></div>
      ${NAV.map(([id, ic, l]) => `<button class="nav-it" data-p="${id}"><span class="ni">${ic}</span><span>${l}</span></button>`).join("")}
      <div class="nav-foot small muted">Hash first. Work on copies. Write everything down.</div></aside>
    <section class="fx-main"><div class="fx-ctx" id="fx-ctx"></div><div class="fx-page" id="fx-page"></div></section>
    <aside class="fx-drawer" id="fx-drawer"></aside></div>`;
  $$(".fx-nav .nav-it", root).forEach((b) => b.onclick = () => go(b.dataset.p));
  S.view = await fx("view");
  drawCtx();
  drawDrawer();
  go(S.view.session ? "case" : "home");
}

export function unmount() {
  clearInterval(S.clock);
  document.getElementById("css-fx")?.remove();
  S.root = null;
}

async function refresh() {
  S.view = await fx("view");
  if (S.view.ended) showResult(S.view.ended);
  drawCtx();
  if (S.drawer === "qs") drawDrawer();
  return S.view;
}

async function go(page, arg) {
  if (page === "case" && !S.view?.session) { toast("No case open", "Start a mission, Free Roam or a Challenge from Home.", "warn"); page = "home"; }
  S.page = page;
  document.body.dataset.help = "forensics-" + page;   // ❓ Help opens this page's manual chapter
  $$(".fx-nav .nav-it", S.root).forEach((b) => b.classList.toggle("on", b.dataset.p === page));
  const el = $("#fx-page", S.root);
  el.innerHTML = `<div class="loading">Loading…</div>`;
  try { await ({ home: drawHome, case: drawCase, learn: drawLearn, drills: drawDrills, tools: drawTools })[page](el, arg); }
  catch (e) { console.error(e); el.innerHTML = `<div class="pad"><p class="bad">${esc(e.message)}</p></div>`; }
  toolStrip(el, page === "case" ? "autopsy" : null, null, false, page === "case" && !!S.view?.session?.real);
  const LEARN_PAGES = new Set(["learn", "drills"]);
  if (!LEARN_PAGES.has(page) && page !== "home") S.lastWork = page;
  const _s = S.view?.session;
  missionBack(el, _s && LEARN_PAGES.has(page) ? (_s.kind === "story" ? "Back to the mission" : "Back to work") : null, () => go("case"));
}

// =================================================================== context bar + drawer
function drawCtx() {
  const box = $("#fx-ctx", S.root);
  if (!box) return;
  clearInterval(S.clock);
  const v = S.view;
  const s = v?.session;
  box.innerHTML = s ? `<span class="ctx-kind k-${s.kind}">${{ story: "STORY", free: "FREE ROAM", challenge: "CHALLENGE", file: "IMAGE" }[s.kind]}</span>
      <b>${esc(v.case.title)}</b>${v.case.notes?.case ? `<span class="muted mono small">${esc(v.case.notes.case)}</span>` : ""}
      ${s.ncases > 1 ? v.cases.map((c) => `<button class="mini ${c.i === s.ci ? "on" : ""}" data-ci="${c.i}">Case ${c.i + 1} <span class="muted">${c.done}/${c.total}</span></button>`).join("") : ""}
      ${v.clock ? `<span class="ctx-clock" id="fx-clock"></span>` : ""}<span class="grow"></span>
      ${v.case.notes?.case ? `<button class="mini ghost" id="cx-notes">📄 Notes</button>` : ""}
      ${s.kind !== "file" ? `<label class="check small" title="Examine in the real Autopsy, answer here"><input type="checkbox" id="cx-real" ${s.real ? "checked" : ""}> Real tool</label>` : ""}
      <button class="mini" id="cx-autopsy">🧰 Autopsy</button>
      ${S.drawerOpen ? "" : `<button class="mini ghost" data-d="qs">🎯 Questions</button>`}
      <button class="mini danger ghost" id="cx-leave">${s.kind === "challenge" ? "Finish run" : "Close"}</button>`
    : `<span class="muted">No case open - pick one on Home.</span><span class="grow"></span>
      ${S.drawerOpen ? "" : `<button class="mini ghost" data-d="mentor">🧑‍🏫 Mentor</button><button class="mini ghost" data-d="notes">🗒️ Notes</button>`}`;
  $$("[data-d]", box).forEach((b) => b.onclick = () => toggleDrawer(b.dataset.d));
  $$("[data-ci]", box).forEach((b) => b.onclick = async () => { await fx("case", { ci: +b.dataset.ci }); S.node = "volume"; S.sel = null; await refresh(); go("case"); });
  $("#cx-notes", box)?.addEventListener("click", showNotes);
  $("#cx-real", box)?.addEventListener("change", async (e) => {
    if (e.target.checked && !(await needTool("autopsy", { why: "Real tool mode has you examine the evidence in the real Autopsy.", toolsPage: () => go("tools") }))) { e.target.checked = false; return; }
    await fx("real", { on: e.target.checked }); S.showLab = false; await refresh(); if (S.page === "case") go("case"); });
  $("#cx-autopsy", box)?.addEventListener("click", openAutopsy);
  $("#cx-leave", box)?.addEventListener("click", leave);
  if (v?.clock) {
    const until = Date.now() + v.clock.remaining * 1000;
    const tick = async () => {
      const left = Math.max(0, Math.round((until - Date.now()) / 1000));
      const c = $("#fx-clock");
      if (c) { c.textContent = `⏱ ${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`; c.classList.toggle("bad", left < 60); }
      if (left <= 0) { clearInterval(S.clock); await refresh(); go("home"); }
    };
    tick();
    S.clock = setInterval(tick, 1000);
  }
}

function toggleDrawer(tab) {
  if (S.drawerOpen && S.drawer === tab) S.drawerOpen = false;
  else { S.drawerOpen = true; S.drawer = tab; }
  localStorage.setItem("fx.drawer", S.drawer);
  localStorage.setItem("fx.drawerOpen", S.drawerOpen ? "1" : "0");
  $(".fx", S.root).classList.toggle("no-drawer", !S.drawerOpen);
  drawCtx();
  drawDrawer();
}

function drawDrawer() {
  const box = $("#fx-drawer", S.root);
  if (!box || !S.drawerOpen) return;
  const s = S.view?.session;
  if (S.drawer === "qs" && !s) S.drawer = "mentor";
  box.innerHTML = `<div class="dr-tabs">${[["qs", "🎯 Questions"], ["mentor", "🧑‍🏫 Mentor"], ["notes", "🗒️ Notes"]].map(([k, l]) => `<button class="${k === S.drawer ? "on" : ""}" data-t="${k}" ${k === "qs" && !s ? "disabled" : ""}>${l}</button>`).join("")}
    <button class="dr-x" title="Hide">✕</button></div><div class="dr-body" id="dr-body"></div>`;
  $$("[data-t]", box).forEach((b) => b.onclick = () => { S.drawer = b.dataset.t; localStorage.setItem("fx.drawer", S.drawer); drawDrawer(); drawCtx(); });
  $(".dr-x", box).onclick = () => toggleDrawer(S.drawer);
  const body = $("#dr-body", box);
  if (S.drawer === "notes") notesPanel(body, "forensics", { key: s ? (s.kind === "story" ? "mission-" + s.ref : s.kind) : "general" });
  else if (S.drawer === "mentor") {
    mentor = mentorPanel(body, "forensics", () => ({ screen: S.page + ":" + S.node, file: S.sel?.id || "", selection: String(getSelection() || "") }),
      { name: "Sgt. Alvarez (DEU)", greeting: "Renee Alvarez, Digital Evidence Unit. Ask me about procedure, a file, an artifact or where to look next.",
        quick: ["Where should I look next?", "Explain this artifact", "Why does this matter in court?", "What does this field mean?"] });
  } else drawQuestions(body);
}

// =================================================================== HOME
async function drawHome(el) {
  const h = await fx("hub");
  const s = h.session;
  el.innerHTML = `<div class="pad fx-home">
    <div class="fx-hero"><div><h1>🔍 Digital Forensics</h1><div class="muted">You've just joined the Digital Evidence Unit. Seized USB sticks and SD cards come in; you verify, examine, and report what's really on them.</div></div>
      <div class="fx-rank"><b>${esc(h.rank.name)}</b><div class="muted small">${h.xp} XP${h.rank.next ? ` · next rank at ${h.rank.next}` : ""}</div></div></div>
    ${s ? `<div class="sh-resume"><span>▶ Open: <b>${esc(s.title)}</b></span><button class="primary" id="fh-resume">Continue</button></div>` : ""}
    <div class="fx-grid">
      <div class="card"><h2>📖 Story</h2><p class="muted">Seven chapters: evidence handling, deleted files and carving, metadata, hiding places, internet and e-mail, incidents - then the real Autopsy.</p>
        <label class="check small"><input type="checkbox" id="fh-real"> Start missions in <b>Real tool mode</b> (examine in Autopsy, answer here)</label>
        ${h.chapters.map((c) => `<details class="chap" ${c.missions.some((m) => m.status === "open") ? "open" : ""}><summary><b>Chapter ${c.n}: ${esc(c.title)}</b>
          <span class="muted">${c.missions.filter((m) => m.status === "done").length}/${c.missions.length}</span>${c.complete ? " ✅" : ""}</summary>
          <div class="muted small cb">${esc(c.blurb)}</div>${c.missions.map((m) => `<button class="mis ${m.status}" data-mid="${m.id}" ${m.status === "locked" ? "disabled" : ""}>
          <span class="mid">${m.id}</span><span class="mt">${esc(m.title)}</span><span class="ms">${m.status === "done" ? "★".repeat(m.stars) + "☆".repeat(3 - m.stars) : m.status === "open" ? "▶ Start" : "🔒"}</span></button>`).join("")}</details>`).join("")}</div>
      <div class="side">
        <div class="card"><h2>🌐 Free Roam</h2><p class="muted">Endless cases at your level - deleted data, metadata, hash sets, browsers, mail, ransomware. No timer.</p>
          <div class="kpis"><div class="kpi"><b>${h.free.rating}</b><span>${esc(h.free.level)}</span></div><div class="kpi"><b>${h.free.cases}</b><span>Cases</span></div>
          <div class="kpi"><b>${h.free.answered ? Math.round(100 * h.free.correct / h.free.answered) : 0}%</b><span>Solved</span></div></div>
          <div class="row"><button class="primary" id="fh-free">Take the next case</button><label class="check small"><input type="checkbox" id="fh-freereal"> Real tool mode</label></div></div>
        <div class="card"><h2>⏱ Challenge</h2><p class="muted">The docket's full and court is waiting: several cases against the clock, two tries per answer.</p>
          ${h.chal.tiers.map((t) => { const b = h.chal.best[String(t.n)]; const lock = t.n > h.chal.unlocked;
            return `<button class="tier ${lock ? "locked" : ""}" data-tier="${t.n}" ${lock ? "disabled" : ""}><span><b>${t.n}. ${esc(t.name)}</b><br><span class="muted small">${t.cases} cases · ${t.minutes} min${t.hints ? "" : " · no hints"}</span></span>
              <span>${b ? `Best ${b.grade} (${b.pct}%)` : lock ? "🔒" : "▶"}</span></button>`; }).join("")}</div>
        <div class="card"><h2>📂 Open your own image</h2><p class="muted">A raw FAT image (.dd / .img / .raw) - e.g. one you made of a spare USB stick with FTK Imager or dd. No questions, just the tools.</p>
          <input type="file" id="fh-file" accept=".dd,.img,.raw,.001,.bin"></div>
      </div></div></div>`;
  $("#fh-resume", el)?.addEventListener("click", () => go("case"));
  $$(".mis", el).forEach((b) => b.onclick = () => b.classList.contains("done") ? doneMission("forensics", b.dataset.mid, b.querySelector("b, .mt, .t")?.textContent || b.textContent.trim().split("\n")[0], () => start({ kind: "story", id: b.dataset.mid, real: $("#fh-real", el).checked })) : start({ kind: "story", id: b.dataset.mid, real: $("#fh-real", el).checked }));
  $("#fh-free", el).onclick = () => start({ kind: "free", real: $("#fh-freereal", el).checked });
  $$(".tier", el).forEach((b) => b.onclick = async () => { if (await confirmBox(`Start Challenge tier ${b.dataset.tier}? The clock starts now.`, "Start")) start({ kind: "challenge", tier: +b.dataset.tier }); });
  $("#fh-file", el).onchange = (e) => upload(e.target.files[0]);
}

async function start(body) {
  if (body.real && !(await needTool("autopsy", { why: "Real tool mode has you examine the evidence in the real Autopsy.", toolsPage: () => go("tools") }))) return;
  const cur = S.view?.session;
  if (cur) {
    if (cur.kind === "challenge") { toast("Challenge running", "Finish it first.", "warn"); return; }
    if (cur.kind !== "file" && !(await confirmBox(`Close "${cur.title}"? Answers in it are lost.`, "Close it"))) return;
  }
  try {
    await fx("start", body);
    S.node = "volume"; S.sel = null; S.open = new Set(["/"]); S.showLab = false;
    await refresh();
    if (!S.drawerOpen) toggleDrawer("qs"); else { S.drawer = "qs"; drawDrawer(); drawCtx(); }
    go("case");
  } catch (e) { toast("Can't start", e.message, "bad"); }
}

async function upload(f) {
  if (!f) return;
  if (f.size > 300 * 1024 * 1024) { toast("Too big", "Keep it under 300 MB.", "warn"); return; }
  const buf = new Uint8Array(await f.arrayBuffer());
  let bin = "";
  for (let i = 0; i < buf.length; i += 0x8000) bin += String.fromCharCode.apply(null, buf.subarray(i, i + 0x8000));
  try { await fx("upload", { name: f.name, b64: btoa(bin) }); S.node = "volume"; await refresh(); go("case"); }
  catch (e) { toast("Couldn't open it", e.message, "bad", 9000); }
}

async function leave() {
  const s = S.view.session;
  if (!(await confirmBox(s.kind === "challenge" ? "Finish this run now? Unanswered questions score zero." : "Close this case?", s.kind === "challenge" ? "Finish" : "Close"))) return;
  const r = await fx("leave");
  if (r.result) showResult(r.result);
  await refresh();
  drawDrawer();
  go("home");
}

async function openAutopsy() {
  if (!(await needTool("autopsy", { why: "This opens the case's evidence in the real Autopsy.", toolsPage: () => go("tools") }))) return;
  try {
    const r = await fx("realtool");
    toast("Opening Autopsy", `Evidence folder: ${r.folder}`, "good", 9000);
    await refresh();
  } catch (e) { toast("Autopsy", e.message, "bad", 9000); }
}

function showNotes() {
  const n = S.view.case.notes;
  const box = modal(`<h2>📄 Case notes - ${esc(n.case)}</h2><table class="tbl small kvt">
    ${[["Item", n.item], ["Offense", n.offence], ["Suspect", n.suspect], ["Seized", n.seized], ["Requested by", n.requesting], ["Examiner", n.examiner]].map(([k, v]) => `<tr><td>${k}</td><td>${esc(v)}</td></tr>`).join("")}</table>
    ${n.extra ? `<blockquote>${esc(n.extra)}</blockquote>` : ""}
    ${S.view.case.hashset ? `<p>Hash set supplied: <b>${esc(S.view.case.hashset.name)}</b> (${S.view.case.hashset.count} MD5 hashes)</p>` : ""}
    ${S.view.case.keywords.length ? `<p>Search terms supplied: ${S.view.case.keywords.map((k) => `<code>${esc(k)}</code>`).join(" ")}</p>` : ""}
    <div class="row end"><button class="ghost" id="nt-c">Close</button></div>`);
  $("#nt-c", box).onclick = closeModal;
}

// =================================================================== CASE WORKSPACE
async function drawCase(el) {
  const v = S.view;
  const s = v.session;
  if (s.real && !S.showLab) return drawReal(el);
  const t = await fx("tree");
  const cnt = t.counts;
  const res = cnt.results;
  const dirs = t.dirs;
  const kids = (p) => dirs.filter((d) => (d.path.slice(0, d.path.lastIndexOf("/")) || "/") === p);
  const dirNode = (d) => `<div class="tn"><button class="tl ${S.node === "dir:" + d.path ? "on" : ""} ${d.deleted ? "del" : ""}" data-n="dir:${esc(d.path)}">
      <span class="tw" data-tg="${esc(d.path)}">${kids(d.path).length ? (S.open.has(d.path) ? "▾" : "▸") : "·"}</span>📁 ${esc(d.name)}</button>
      ${S.open.has(d.path) ? `<div class="tk">${kids(d.path).map(dirNode).join("")}</div>` : ""}</div>`;
  const rn = (k, label, n) => `<button class="tl ${S.node === "res:" + k ? "on" : ""} ${n ? "" : "dim"}" data-n="res:${k}">${label} <span class="cnt">${n || 0}</span></button>`;
  el.innerHTML = `<div class="ws">
    <aside class="ws-tree">
      <div class="tsec">Data Sources</div>
      <button class="tl ${S.node === "volume" ? "on" : ""}" data-n="volume">💽 ${esc(t.volume.name)}</button>
      <div class="tk"><button class="tl ${S.node === "dir:/" ? "on" : ""}" data-n="dir:/">🗂️ vol (${esc(t.volume.label || "NO NAME")}, ${esc(t.volume.fs)})</button>
        <div class="tk">${kids("/").map(dirNode).join("")}${cnt.groups.Carved ? `<button class="tl ${S.node === "view:carved" ? "on" : ""}" data-n="view:carved">🧩 $CarvedFiles <span class="cnt">${cnt.groups.Carved}</span></button>` : ""}</div></div>
      <div class="tsec">Views</div>
      ${["Images", "Documents", "Executables", "Archives", "Email", "Databases"].map((g) => `<button class="tl ${S.node === "type:" + g ? "on" : ""} ${cnt.groups[g] ? "" : "dim"}" data-n="type:${g}">📑 ${g} <span class="cnt">${cnt.groups[g]}</span></button>`).join("")}
      <button class="tl ${S.node === "view:deleted" ? "on" : ""}" data-n="view:deleted">🗑️ Deleted Files <span class="cnt">${cnt.groups.Deleted}</span></button>
      <button class="tl ${S.node === "view:all" ? "on" : ""}" data-n="view:all">📋 All files</button>
      <div class="tsec">Results</div>
      ${rn("metadata", "🏷️ Metadata", res.metadata)}${rn("exif", "📷 EXIF Metadata", res.exif)}${rn("gps", "📍 GPS / Geolocation", res.gps)}
      ${rn("mismatch", "⚠️ Extension Mismatch", res.mismatch)}${rn("web_history", "🌐 Web History", res.web_history)}${rn("web_downloads", "⬇️ Web Downloads", res.web_downloads)}
      ${rn("web_search", "🔎 Web Search", res.web_search)}${rn("email", "✉️ E-Mail Messages", res.email)}${rn("encrypted", "🔒 Encryption Suspected", res.encrypted)}
      ${Object.entries(cnt.hashsets).map(([k, n]) => `<button class="tl ${S.node === "hits:" + k ? "on" : ""}" data-n="hits:${esc(k)}">${k.startsWith("Hashset") ? "#️⃣" : "🔤"} ${esc(k)} <span class="cnt">${n}</span></button>`).join("")}
      <div class="tsec">Tags</div><button class="tl ${S.node === "tags" ? "on" : ""}" data-n="tags">⭐ Notable items <span class="cnt">${v.case.tags.length}</span></button>
    </aside>
    <section class="ws-main">
      <div class="ws-bar"><input id="kw-q" class="mono" placeholder="Keyword search…" style="flex:1"><select id="kw-m"><option value="substring">Substring</option><option value="exact">Exact match</option><option value="regex">Regular expression</option></select>
        <button class="mini primary" id="kw-go">🔎 Search</button><button class="mini" id="tl-go">🕒 Timeline</button><button class="mini" id="hs-go">#️⃣ Hash sets…</button>
        ${s.real ? `<button class="mini ghost" id="ws-back">← Real tool panel</button>` : ""}</div>
      <div class="ws-table" id="ws-table"></div>
      <div class="ws-viewer" id="ws-viewer"><div class="muted pad-s">Select a file to see it here.</div></div>
    </section></div>`;
  $$("[data-n]", el).forEach((b) => b.onclick = (e) => {
    const tg = e.target.closest("[data-tg]");
    if (tg) { const p = tg.dataset.tg; if (S.open.has(p)) S.open.delete(p); else S.open.add(p); drawCase(el); return; }
    S.node = b.dataset.n;
    if (S.node.startsWith("dir:")) S.open.add(S.node.slice(4));
    drawCase(el);
  });
  $("#kw-go", el).onclick = () => keyword(el);
  $("#kw-q", el).onkeydown = (e) => { if (e.key === "Enter") keyword(el); };
  $("#tl-go", el).onclick = () => { S.node = "timeline"; drawCase(el); };
  $("#hs-go", el).onclick = () => hashsetDialog(el);
  $("#ws-back", el)?.addEventListener("click", () => { S.showLab = false; drawCase(el); });
  await drawNode(el);
  if (S.sel) drawViewer(S.sel.id);
}

async function drawNode(el) {
  const tb = $("#ws-table", el);
  const n = S.node;
  if (n === "volume") return drawVolume(tb);
  if (n === "timeline") return drawTimeline(tb);
  if (n === "tags") return fileTable(tb, S.view.case.tags.map((t) => ({ id: t.id, path: t.path, name: t.path.split("/").pop(), tagged: true, size: "", mtime: null })), "Notable items");
  if (n.startsWith("kw:")) return;
  let r;
  if (n.startsWith("dir:")) r = await fx("list", { path: n.slice(4) });
  else if (n.startsWith("type:")) r = await fx("list", { view: "type", sub: n.slice(5) });
  else if (n.startsWith("view:")) r = await fx("list", { view: n.slice(5) });
  else if (n.startsWith("hits:")) { const x = await fx("results", { kind: n }); return fileTable(tb, x.rows, n.slice(5)); }
  else if (n.startsWith("res:")) return resultTable(tb, n.slice(4));
  if (r) fileTable(tb, r.files, n.startsWith("dir:") ? n.slice(4) : n.split(":")[1]);
}

const fdt = (t) => t ? new Date(t * 1000).toISOString().slice(0, 19).replace("T", " ") : "";

function fileTable(tb, files, title) {
  S.rows = files;
  tb.innerHTML = `<div class="tt-h"><b>${esc(title || "")}</b><span class="muted small">${files.length} item(s)</span></div>
    <table class="tbl small ftab"><tr><th></th><th>Name</th><th>Modified</th><th>Created</th><th>Accessed</th><th>Size</th><th>Type</th><th>MD5</th></tr>
    ${files.map((f, i) => `<tr class="click ${S.sel?.id === f.id ? "sel" : ""} ${f.deleted ? "del" : ""}" data-i="${i}">
      <td>${f.tagged ? "⭐" : ""}${f.deleted ? `<span class="x" title="Deleted">✖</span>` : ""}${f.mismatch ? `<span title="Extension mismatch">⚠️</span>` : ""}${f.dir ? "📁" : ""}</td>
      <td class="nm">${esc(f.name)}</td><td>${fdt(f.mtime)}</td><td>${fdt(f.ctime)}</td><td>${f.atime ? fdt(f.atime).slice(0, 10) : ""}</td>
      <td>${f.dir ? "" : f.size}</td><td>${esc(f.type || "")}</td><td class="mono">${esc((f.md5 || "").slice(0, 12))}${f.md5 ? "…" : ""}</td></tr>`).join("")}</table>`;
  $$("tr.click", tb).forEach((tr) => {
    const f = files[+tr.dataset.i];
    tr.onclick = () => {
      if (f.dir) { S.node = "dir:" + f.path; S.open.add(f.path); drawCase($("#fx-page", S.root)); return; }
      S.sel = f;
      $$("tr.sel", tb).forEach((x) => x.classList.remove("sel"));
      tr.classList.add("sel");
      drawViewer(f.id);
    };
  });
}

async function resultTable(tb, kind) {
  const r = await fx("results", { kind });
  maybeRefreshQs();
  const rows = r.rows;
  const cols = {
    metadata: [["path", "File"], ["author", "Author"], ["last_modified_by", "Last modified by"], ["company", "Company"], ["revision", "Revision"], ["title", "Title"], ["creator", "Creator"], ["producer", "Producer"]],
    exif: [["path", "File"], ["make", "Make"], ["model", "Model"], ["taken", "Date taken"], ["software", "Software"], ["artist", "Artist"], ["lat", "Latitude"], ["lon", "Longitude"]],
    gps: [["path", "File"], ["lat", "Latitude"], ["lon", "Longitude"], ["taken", "Date taken"]],
    mismatch: [["path", "File"], ["ext", "Extension"], ["actual", "Detected type"]],
    web_history: [["time", "Visited"], ["url", "URL"], ["title", "Title"], ["typed", "Typed"], ["browser", "Browser"]],
    web_downloads: [["time", "Started"], ["url", "Source URL"], ["path", "Saved to"], ["size", "Bytes"], ["mime", "Type"]],
    web_search: [["time", "When"], ["term", "Search text"], ["url", "URL"]],
    email: [["time", "Date"], ["from", "From"], ["to", "To"], ["subject", "Subject"], ["ip", "Sender IP"], ["reply_to", "Reply-To"], ["attachments", "Attachments"]],
    encrypted: [["path", "File"], ["entropy", "Entropy (bits/byte)"]],
  }[kind] || [["path", "File"]];
  const cell = (x, k) => {
    const val = x[k];
    if (k === "time") return fdt(val);
    if (k === "attachments") return (val || []).map((a) => esc(a.name)).join(", ");
    if (k === "typed") return val ? "yes" : "";
    return esc(val ?? "");
  };
  tb.innerHTML = `<div class="tt-h"><b>${esc({ metadata: "Metadata", exif: "EXIF Metadata", gps: "GPS / Geolocation", mismatch: "Extension Mismatch Detected", web_history: "Web History",
    web_downloads: "Web Downloads", web_search: "Web Search", email: "E-Mail Messages", encrypted: "Encryption Suspected" }[kind] || kind)}</b><span class="muted small">${rows.length} result(s)</span></div>
    ${kind === "gps" && rows.length ? gpsMap(rows) : ""}
    <table class="tbl small"><tr>${cols.map(([, l]) => `<th>${l}</th>`).join("")}</tr>${rows.map((x, i) => `<tr class="click" data-i="${i}">${cols.map(([k]) => `<td>${cell(x, k)}</td>`).join("")}</tr>`).join("")}</table>
    ${kind === "email" ? `<div id="em-body"></div>` : ""}`;
  $$("tr.click", tb).forEach((tr) => tr.onclick = () => {
    const x = rows[+tr.dataset.i];
    $$("tr.sel", tb).forEach((y) => y.classList.remove("sel"));
    tr.classList.add("sel");
    if (kind === "email") $("#em-body", tb).innerHTML = `<div class="panel small"><b>${esc(x.subject)}</b><div class="muted">From ${esc(x.from)} · Message-ID ${esc(x.msgid)} · X-Mailer ${esc(x.mailer || "-")}</div><pre class="code">${esc(x.body || "")}</pre></div>`;
    if (x.file) { S.sel = { id: x.file }; drawViewer(x.file); }
  });
}

const PLACES = { "Kemah Boardwalk": [29.5469, -95.0197], "Texas City Dike": [29.385, -94.89], "Port Bolivar ferry landing": [29.365, -94.76],
  "Galveston Pleasure Pier": [29.2856, -94.7899], "Seabrook marina": [29.564, -95.017], "Dickinson (FM 517)": [29.4608, -95.0513] };

function gpsMap(rows) {
  const W = 680, H = 300, lat0 = 29.2, lat1 = 29.62, lon0 = -95.2, lon1 = -94.5;
  const X = (lon) => (lon - lon0) / (lon1 - lon0) * W, Y = (lat) => H - (lat - lat0) / (lat1 - lat0) * H;
  return `<div class="gps"><svg viewBox="0 0 ${W} ${H}" class="gps-svg"><rect width="${W}" height="${H}" class="sea"/>
    ${Object.entries(PLACES).map(([n, [la, lo]]) => `<circle cx="${X(lo)}" cy="${Y(la)}" r="5" class="pl"/><text x="${X(lo) + 8}" y="${Y(la) + 4}" class="plt">${esc(n)}</text>`).join("")}
    ${rows.map((r) => `<circle cx="${X(r.lon)}" cy="${Y(r.lat)}" r="7" class="pt"><title>${esc(r.path)} ${r.lat}, ${r.lon}</title></circle><text x="${X(r.lon) - 8}" y="${Y(r.lat) - 10}" class="ptt">${esc(r.path.split("/").pop())}</text>`).join("")}</svg>
    <div class="muted small">Training map (not to scale): gray dots are the case's reference places, red dots are photos. Real Autopsy shows these on its Geolocation map.</div></div>`;
}

async function drawVolume(tb) {
  const t = await fx("tree");
  const v = t.volume;
  fx("event", { act: "volume" }).then(maybeRefreshQs);
  const acq = S.view.case.notes?.extra?.match(/[0-9a-f]{32}/);
  tb.innerHTML = `<div class="pad-s"><h3>💽 ${esc(v.name)}</h3><table class="tbl small kvt">
    ${[["Image size", `${v.image_size.toLocaleString()} bytes (${(v.image_size / 1048576).toFixed(0)} MB)`], ["Sector size", v.sector_size], ["Partition", `MBR, starts at sector ${v.partition_start}, ${v.partition_sectors} sectors`],
       ["File system", v.fs], ["OEM name", v.oem], ["Volume label", v.label || "(none)"], ["Volume serial", v.serial], ["Cluster size", `${v.cluster_size} bytes`],
       ["Files / deleted / carved", `${v.files} / ${v.deleted} / ${v.carved}`], ["Unallocated", `${(v.unallocated / 1048576).toFixed(1)} MB`],
       ["MD5", `<code class="sel-all">${v.md5}</code>`], ["SHA-256", `<code class="sel-all">${v.sha256}</code>`]].map(([k, x]) => `<tr><td>${k}</td><td>${typeof x === "string" && x.startsWith("<") ? x : esc(x)}</td></tr>`).join("")}</table>
    ${acq ? `<p>Acquisition log MD5: <code>${acq[0]}</code></p>` : ""}
    <div class="row"><button class="primary" id="vf-go">✔ Verify hash</button><span id="vf-r"></span></div>
    <p class="muted small">Real Autopsy: give the MD5 when you add the data source - the Data Source Integrity module checks it. PowerShell: <code>Get-FileHash .\\image.dd -Algorithm MD5</code></p></div>`;
  $("#vf-go", tb).onclick = async () => {
    const r = await fx("verify");
    $("#vf-r", tb).innerHTML = r.match ? `<span class="good">✔ MD5 matches the acquisition record (${esc(r.expected)})</span>`
      : `<span class="bad">✘ MISMATCH - computed ${esc(r.md5)}, recorded ${esc(r.expected)}</span>`;
    maybeRefreshQs();
  };
}

async function drawTimeline(tb, day) {
  const r = await fx("timeline", { day: day || "" });
  maybeRefreshQs();
  const days = Object.entries(r.days);
  const max = Math.max(1, ...days.map((d) => d[1]));
  tb.innerHTML = `<div class="tt-h"><b>🕒 Timeline</b><span class="muted small">${day ? `events on ${day}` : "all events"} · ${r.events.length}</span>${day ? `<button class="mini ghost" id="tl-all">All days</button>` : ""}</div>
    <div class="tl-bars">${days.map(([d, n]) => `<button class="tlb ${d === day ? "on" : ""}" data-d="${d}" title="${d}: ${n} events"><i style="height:${Math.max(4, 60 * n / max)}px"></i><span>${d.slice(5)}</span></button>`).join("")}</div>
    <table class="tbl small"><tr><th>Time</th><th>Event</th><th>Source</th><th>Item</th></tr>${r.events.map((e, i) => `<tr class="click ${e.deleted ? "del" : ""}" data-i="${i}"><td class="mono">${e.ts}</td><td>${esc(e.what)}</td><td>${esc(e.src)}</td><td>${esc(e.desc)}</td></tr>`).join("")}</table>`;
  $$(".tlb", tb).forEach((b) => b.onclick = () => drawTimeline(tb, b.dataset.d));
  $("#tl-all", tb)?.addEventListener("click", () => drawTimeline(tb));
  $$("tr.click", tb).forEach((tr) => tr.onclick = () => { const e = r.events[+tr.dataset.i]; S.sel = { id: e.file }; drawViewer(e.file); });
}

async function keyword(el) {
  const q = $("#kw-q", el).value;
  const mode = $("#kw-m", el).value;
  try {
    const r = await fx("keyword", { q, mode });
    S.node = "kw:" + q;
    const tb = $("#ws-table", el);
    tb.innerHTML = `<div class="tt-h"><b>🔤 Keyword hits: <code>${esc(q)}</code> (${esc(mode)})</b><span class="muted small">${r.files.length} file(s) · ${r.total} hits · ${r.unique.length} unique value(s)</span></div>
      ${r.unique.length > 1 ? `<div class="small">Unique: ${r.unique.slice(0, 40).map((u) => `<code>${esc(u)}</code>`).join(" ")}</div>` : ""}
      <table class="tbl small"><tr><th>File</th><th>Hits</th><th>Preview</th></tr>${r.files.map((h, i) => `<tr class="click" data-i="${i}"><td>${esc(h.path)}</td><td>${h.count}</td><td class="small">${esc(h.preview)}</td></tr>`).join("")}</table>`;
    $$("tr.click", tb).forEach((tr) => tr.onclick = () => { const h = r.files[+tr.dataset.i]; S.sel = { id: h.file }; drawViewer(h.file, "text"); });
    maybeRefreshQs();
  } catch (e) { toast("Keyword search", e.message, "warn"); }
}

function hashsetDialog(el) {
  const hs = S.view.case.hashset;
  const box = modal(`<h2>#️⃣ Hash sets</h2>
    <p class="muted">Paste a list of MD5 hashes (one per line) - or import the set that came with the case. Every file (including deleted and carved ones) is checked.</p>
    ${hs ? `<p>Case-supplied set: <b>${esc(hs.name)}</b> (${hs.count} hashes) <button class="primary mini" id="hs-case">Import ${esc(hs.name)}</button></p>` : `<p class="muted">No hash set came with this case.</p>`}
    <input id="hs-n" placeholder="Set name" value="My set"><textarea id="hs-t" rows="6" style="width:100%" class="mono" placeholder="d41d8cd98f00b204e9800998ecf8427e"></textarea>
    <div class="row end"><button class="ghost" id="hs-c">Close</button><button class="primary" id="hs-imp">Import list</button></div>`);
  const go = async (body) => {
    try {
      const r = await fx("hashset", body);
      closeModal();
      toast("Hash set imported", `${r.hashes} hashes · ${r.hits.length} hit(s)`, r.hits.length ? "good" : "", 6000);
      S.node = "hits:Hashset: " + r.name;
      await refresh();
      drawCase(el);
    } catch (e) { toast("Hash set", e.message, "warn"); }
  };
  $("#hs-case", box)?.addEventListener("click", () => go({}));
  $("#hs-imp", box).onclick = () => go({ name: $("#hs-n", box).value, text: $("#hs-t", box).value });
  $("#hs-c", box).onclick = closeModal;
}

// ------------------------------------------------------------------- content viewer
async function drawViewer(fid, tab) {
  const box = $("#ws-viewer");
  if (!box || !fid) return;
  if (tab) S.tab = tab;
  const tabs = [["app", "Application"], ["text", "Text"], ["strings", "Strings"], ["hex", "Hex"], ["meta", "File Metadata"]];
  const r = await fx("content", { id: fid, mode: S.tab === "meta" ? "hex" : S.tab });
  const f = r.file;
  let body = "";
  if (S.tab === "hex") {
    const b = r.hex.match(/../g) || [];
    for (let o = 0; o < b.length; o += 16) {
      const line = b.slice(o, o + 16);
      body += `<div><span class="ho">${(r.offset + o).toString(16).padStart(8, "0")}</span>  ${line.join(" ")}${"   ".repeat(16 - line.length)}  <span class="ha">${esc(line.map((x) => { const c = parseInt(x, 16); return c >= 32 && c < 127 ? String.fromCharCode(c) : "."; }).join(""))}</span></div>`;
    }
    body = `<div class="hexv">${body || "(empty)"}</div>${f.size > 4096 ? `<div class="row small"><button class="mini ghost" id="hx-prev">◀ 4 KB</button><span class="muted">offset ${r.offset}</span><button class="mini ghost" id="hx-next">4 KB ▶</button></div>` : ""}`;
    maybeRefreshQs();
  } else if (S.tab === "meta") {
    const rows = [["Name", f.name], ["Path", f.path], ["Type", `${f.type} (${f.mime})`], ["Size", `${f.size} bytes`], ["Modified", fdt(f.mtime)], ["Created", fdt(f.ctime)],
      ["Accessed", f.atime ? fdt(f.atime).slice(0, 10) : ""], ["Deleted", f.deleted ? (f.recoverable ? "yes - content recoverable" : "yes - clusters reused, may be overwritten") : "no"],
      ["Carved", f.carved ? `yes, from offset ${f.offset}` : "no"], ["Extension mismatch", f.mismatch ? "YES" : "no"], ["Entropy", f.entropy], ["MD5", f.md5], ["SHA-256", f.sha256]];
    const extra = Object.entries(r.meta || {}).map(([k, x]) => [k.replace(/_/g, " "), x]).concat(Object.entries(r.exif || {}).map(([k, x]) => ["EXIF " + k, x]));
    body = `<table class="tbl small kvt">${rows.concat(extra).map(([k, x]) => `<tr><td>${esc(k)}</td><td class="${/MD5|SHA/.test(k) ? "mono sel-all" : ""}">${esc(x)}</td></tr>`).join("")}</table>`;
    fx("event", { act: "metadata" }).then(maybeRefreshQs);
  } else if (r.image) {
    body = `<div class="imgv"><img src="${r.image}" alt=""></div>`;
  } else if (r.sqlite) {
    body = `<div class="small">SQLite (Chrome History) - ${r.sqlite.visits?.length || 0} visits, ${r.sqlite.downloads?.length || 0} downloads, ${r.sqlite.searches?.length || 0} searches. See Results → Web History.</div>`;
  } else if (r.text != null) {
    body = `<pre class="txtv">${esc(r.text || "(no text)")}</pre>`;
  } else body = `<div class="muted">No preview for this type - try Hex or Strings.</div>`;
  box.innerHTML = `<div class="vw-tabs">${tabs.map(([k, l]) => `<button class="${S.tab === k ? "on" : ""}" data-v="${k}">${l}</button>`).join("")}<span class="grow"></span>
      <span class="muted small">${esc(f.path)}</span><button class="mini ${r.tagged ? "on" : ""}" id="vw-tag">${r.tagged ? "⭐ Tagged" : "☆ Tag as Notable"}</button></div><div class="vw-body">${body}</div>`;
  $$("[data-v]", box).forEach((b) => b.onclick = () => { S.tab = b.dataset.v; drawViewer(fid); });
  $("#vw-tag", box).onclick = async () => {
    const t = await fx("tag", { id: fid });
    S.view.case.tags = t.tags;
    drawViewer(fid);
    if (t.check) toast(t.check.ok ? "Tags complete" : "Tagged", t.check.ok ? "You tagged exactly the files that matter." : `${t.check.right}/${t.check.needed} needed${t.check.extra ? `, ${t.check.extra} extra` : ""}`, t.check.ok ? "good" : "", 3500);
    maybeRefreshQs(true);
  };
  const step = async (d) => { const rr = await fx("content", { id: fid, mode: "hex", offset: Math.max(0, r.offset + d) }); r.offset = rr.offset; r.hex = rr.hex; S.tab = "hex"; drawViewerHex(box, rr); };
  $("#hx-prev", box)?.addEventListener("click", () => step(-4096));
  $("#hx-next", box)?.addEventListener("click", () => step(4096));
}

function drawViewerHex(box, r) {
  const b = r.hex.match(/../g) || [];
  let body = "";
  for (let o = 0; o < b.length; o += 16) {
    const line = b.slice(o, o + 16);
    body += `<div><span class="ho">${(r.offset + o).toString(16).padStart(8, "0")}</span>  ${line.join(" ")}  <span class="ha">${esc(line.map((x) => { const c = parseInt(x, 16); return c >= 32 && c < 127 ? String.fromCharCode(c) : "."; }).join(""))}</span></div>`;
  }
  $(".hexv", box).innerHTML = body;
}

let qsBusy = false;
async function maybeRefreshQs(force) {
  if (qsBusy) return;
  qsBusy = true;
  const before = JSON.stringify([S.view.skills, S.view.tagcheck]);
  S.view = await fx("view");
  if (force || JSON.stringify([S.view.skills, S.view.tagcheck]) !== before) { if (S.drawer === "qs") drawDrawer(); }
  qsBusy = false;
}

// ------------------------------------------------------------------- real tool panel
function drawReal(el) {
  const n = S.view.case.notes || {};
  el.innerHTML = `<div class="pad fx-real"><h2>🧰 Real tool mode</h2>
    <p>Examine this evidence in the <b>real Autopsy</b>, then answer in the Questions panel. The game writes an evidence folder with the image, its hash files, the case notes${S.view.case.hashset ? ", the hash set" : ""}${S.view.case.keywords.length ? " and the search terms" : ""}.</p>
    <div class="row"><button class="primary" id="rl-open">Open in Autopsy</button><button class="ghost" id="rl-folder">Show the evidence folder</button><button class="ghost" id="rl-lab">Use the in-game tool instead</button></div>
    <ol class="steps">
      <li><b>New Case</b> → Case Name <code>${esc(n.case || "case")}</code> → Next → Examiner: your name → Finish.</li>
      <li><b>Add Data Source</b> → Specify new host name → <b>Disk Image or VM File</b> → browse to <code>${esc(S.view.case.name)}</code> in the evidence folder.</li>
      <li>Time zone: <b>(GMT-6:00) US/Central</b> is fine. Paste the MD5 from the <code>.md5.txt</code> file into the MD5 box (Autopsy will verify it).</li>
      <li>Ingest modules: keep the defaults; make sure <b>PhotoRec Carver</b>, <b>Data Source Integrity</b>, <b>Extension Mismatch Detector</b>, <b>Picture Analyzer (EXIF)</b>, <b>Email Parser</b> and <b>Recent Activity</b> are ticked.</li>
      ${S.view.case.hashset ? `<li>Hash set: Tools → Options → <b>Hash Sets</b> → Import → pick <code>${esc(S.view.case.hashset.name)}_hashset.txt</code> (type: Notable). Then right-click the data source → Run Ingest Modules → Hash Lookup.</li>` : ""}
      ${S.view.case.keywords.length ? `<li>Keyword Search (top right): try ${S.view.case.keywords.map((k) => `<code>${esc(k)}</code>`).join(", ")} (tick Regular Expression for patterns).</li>` : ""}
      <li>Explore <b>Views</b> and <b>Results</b> in the tree, tag notable items, answer here.</li></ol>
    <p class="muted small">Autopsy shows FAT times exactly as stored (local time). Dates in the questions use the same values.</p></div>`;
  $("#rl-open", el).onclick = openAutopsy;
  $("#rl-folder", el).onclick = async () => { const r = await fx("evidence"); toast("Evidence folder", r.folder, "good", 8000); };
  $("#rl-lab", el).onclick = () => { S.showLab = true; drawCase(el); };
}

// ------------------------------------------------------------------- questions
function drawQuestions(box) {
  const v = S.view;
  if (!v?.session) { box.innerHTML = `<p class="muted pad-s">No case open.</p>`; return; }
  const s = v.session;
  const sm = v.summary;
  const m = v.mission;
  box.innerHTML = `<div class="q-head"><div><b>${sm.done}/${sm.all}</b> done · ${sm.earned}/${sm.total} pts<span class="bar"><i style="width:${sm.all ? 100 * sm.done / sm.all : 0}%"></i></span></div>
    <button class="primary mini" id="q-fin" ${s.kind === "story" && !sm.complete ? "disabled" : ""}>🏁 ${s.kind === "story" ? "Finish mission" : s.kind === "challenge" ? "Finish run" : "Score it"}</button></div>
    <div class="q-brief">${m ? `<b>${esc(m.id)} · ${esc(s.title)}</b><p>${esc(m.brief)}</p>` : ""}<p class="muted small">${esc(v.case.brief)}</p>
      <div class="row small">${v.case.notes?.case ? `<a href="#" id="q-notes">📄 Case notes</a>` : ""}${m ? `<a href="#" id="q-lesson">📘 Lesson</a><a href="#" id="q-guide">🧭 Guide</a>` : ""}</div></div>
    ${v.skills.length ? `<div class="label">Skills</div>${v.skills.map((k) => `<div class="q-skill ${k.done ? "done" : ""}"><span>${k.done ? "✅" : k.type === "TAG" ? "⭐" : "🛠️"}</span><div>${esc(k.text)}
      ${k.type === "TAG" && v.tagcheck && !k.done ? `<div class="small muted">${v.tagcheck.right}/${v.tagcheck.needed} tagged${v.tagcheck.extra ? ` · ${v.tagcheck.extra} that don't belong` : ""}</div>` : ""}
      ${!k.done && k.hint ? `<div class="small muted">${esc(k.hint)}</div>` : ""}</div></div>`).join("")}` : ""}
    <div class="label">Questions</div>${v.questions.map(qCard).join("") || `<p class="muted small">No questions - explore freely.</p>`}`;
  $("#q-fin", box).onclick = finish;
  $("#q-notes", box)?.addEventListener("click", (e) => { e.preventDefault(); showNotes(); });
  $("#q-lesson", box)?.addEventListener("click", (e) => { e.preventDefault(); openLesson(m.learn); });
  $("#q-guide", box)?.addEventListener("click", (e) => { e.preventDefault(); openGuide(m.id); });
  $$(".q-card", box).forEach((c) => {
    const id = c.dataset.q;
    const inp = $(".q-in", c);
    const submit = async () => {
      const val = inp ? inp.value : ($("input[type=radio]:checked", c)?.value || "");
      if (!val.trim()) return;
      try {
        const r = await fx("answer", { qid: id, answer: val });
        toast(r.ok ? "✔ Correct" : "✘ Not right", r.ok ? "" : r.answer ? "Out of tries." : "Try again - hints cost a few points.", r.ok ? "good" : "bad", 2600);
        await refresh();
      } catch (e) { toast("Answer", e.message, "warn"); }
    };
    $(".q-go", c)?.addEventListener("click", submit);
    inp?.addEventListener("keydown", (e) => { if (e.key === "Enter") submit(); });
    $(".q-hint", c)?.addEventListener("click", async () => { try { await fx("hint", { qid: id }); await refresh(); } catch (e) { toast("Hint", e.message, "warn"); } });
    $(".q-rev", c)?.addEventListener("click", async () => { if (await confirmBox("Show the answer? This question then scores 0.", "Show it")) { await fx("reveal", { qid: id }); await refresh(); } });
  });
}

function qCard(q, i) {
  const ph = { int: "a number", date: "YYYY-MM-DD", prefix8: "first 8+ hex characters" }[q.kind] || "your answer";
  return `<div class="q-card ${q.ok ? "ok" : q.revealed ? "rev" : q.tries ? "tried" : ""}" data-q="${q.id}">
    <div class="q-t"><span class="q-n">${i + 1}</span><span>${esc(q.q)}</span><span class="muted small q-p">${q.done ? `${q.earned}/${q.pts}` : `${q.pts}`}</span></div>
    ${q.kind === "choice" ? `<div class="q-ch">${q.choices.map((c) => `<label><input type="radio" name="fq-${q.id}" value="${esc(c)}" ${q.done ? "disabled" : ""} ${q.given === c ? "checked" : ""}> ${esc(c)}</label>`).join("")}</div>`
      : `<input class="q-in mono" placeholder="${ph}" ${q.done ? "disabled" : ""} value="${esc(q.given || "")}">`}
    ${q.hints.map((h) => `<div class="q-h">💡 ${esc(h)}</div>`).join("")}
    ${q.done ? `<div class="q-a">${q.ok ? "✔" : "👁"} <b>${esc(q.answer)}</b>${q.explain ? `<div class="small">${esc(q.explain)}</div>` : ""}</div>`
      : `<div class="row"><button class="mini primary q-go">Submit</button>${q.hints_total > q.hints.length ? `<button class="mini ghost q-hint">💡 Hint (${q.hints.length}/${q.hints_total})</button>` : ""}
        ${S.view.session.kind !== "challenge" ? `<button class="mini ghost q-rev">👁 Answer</button>` : ""}${q.tries ? `<span class="small bad">${q.tries} wrong</span>` : ""}</div>`}</div>`;
}

async function finish() {
  const sm = S.view.summary;
  if (!sm.complete && !(await confirmBox(`${sm.all - sm.done} item(s) still open. Score it anyway?`, "Score it"))) return;
  try { const r = await fx("finish"); showResult(r); await refresh(); drawDrawer(); go("home"); }
  catch (e) { toast("Not yet", e.message, "warn"); }
}

function showResult(r) {
  const head = r.kind === "story" ? `${"★".repeat(r.stars)}${"☆".repeat(3 - r.stars)} ${r.pct}%` : r.kind === "challenge" ? `Grade ${r.grade} · ${r.pct}%` : `${r.pct}%`;
  const box = modal(`<h2>${esc(r.title)} - ${head}</h2><p>${r.earned}/${r.total} points · +${r.xp} XP${r.unlocked ? ` · 🔓 Tier ${r.unlocked} unlocked` : ""}${r.kind === "free" ? ` · level ${r.rating}` : ""}</p>
    ${r.debrief ? `<blockquote>${esc(r.debrief)}</blockquote>` : ""}
    <details ${r.kind !== "story" ? "open" : ""}><summary>Review every question</summary>${r.review.map((x) => `<div class="rv ${x.ok ? "ok" : "no"}"><b>${x.ok ? "✔" : "✘"} ${esc(x.q)}</b>
      <div class="small">Answer: <b>${esc(x.answer)}</b>${x.given && !x.ok ? ` · you said: ${esc(x.given)}` : ""}</div>${x.explain ? `<div class="small muted">${esc(x.explain)}</div>` : ""}</div>`).join("")}</details>
    <div class="row end">${r.next ? `<button class="primary" id="rs-n">Next mission ▶</button>` : ""}${r.kind === "free" ? `<button class="primary" id="rs-f">Next case ▶</button>` : ""}<button class="ghost" id="rs-c">Close</button></div>`, { wide: true });
  $("#rs-c", box).onclick = closeModal;
  $("#rs-n", box)?.addEventListener("click", () => { closeModal(); start({ kind: "story", id: r.next }); });
  $("#rs-f", box)?.addEventListener("click", () => { closeModal(); start({ kind: "free" }); });
}

// =================================================================== LEARN / DRILLS / TOOLS
async function drawLearn(el) {
  const cat = await fx("learn_catalog");
  const h = await fx("hub");
  el.innerHTML = `<div class="lrn"><aside class="lnav"><div class="label">Lessons</div>${cat.lessons.map((l) => `<button class="mini ghost" data-l="${l.id}">${esc(l.title)}</button>`).join("")}
    <div class="label">Mission guides</div>${h.chapters.map((c) => c.missions.map((m) => `<button class="mini ghost" data-g="${m.id}">${m.id} ${esc(m.title)}</button>`).join("")).join("")}</aside>
    <section class="lbody pad" id="lb"></section></div>`;
  const show = async (id) => { const l = await fx("learn", { id }); $$("[data-l]", el).forEach((b) => b.classList.toggle("on", b.dataset.l === id)); $("#lb", el).innerHTML = `<h1>${esc(l.title)}</h1><div class="md">${md(l.body)}</div>`; };
  $$("[data-l]", el).forEach((b) => b.onclick = () => show(b.dataset.l));
  $$("[data-g]", el).forEach((b) => b.onclick = () => openGuide(b.dataset.g));
  show(cat.lessons[0].id);
}

async function openLesson(id) {
  const l = await fx("learn", { id });
  const box = modal(`<h1>${esc(l.title)}</h1><div class="md">${md(l.body)}</div><div class="row end"><button class="ghost" id="lc">Close</button></div>`, { wide: true });
  $("#lc", box).onclick = closeModal;
}

async function openGuide(id) {
  const g = await fx("guide", { id });
  const box = modal(`<h1>Guide ${esc(g.id)}: ${esc(g.title)}</h1><p>${esc(g.brief)}</p>
    ${g.steps.length ? `<ol>${g.steps.map((x) => `<li>${esc(x)}</li>`).join("")}</ol>` : ""}
    ${g.skills.length ? `<div class="label">Skills</div><ul>${g.skills.map((k) => `<li>${esc(k.text)}${k.hint ? ` <span class="muted">(${esc(k.hint)})</span>` : ""}</li>`).join("")}</ul>` : ""}
    <div class="label">Questions</div>${g.questions.map((q, i) => `<div class="panel small"><b>${i + 1}. ${esc(q.q)}</b>${q.hints.map((x) => `<div>💡 ${esc(x)}</div>`).join("")}
      <details><summary>Answer</summary><b>${esc(q.answer)}</b><div class="muted">${esc(q.explain)}</div></details></div>`).join("")}
    <blockquote>${esc(g.debrief)}</blockquote><div class="row end"><button class="ghost" id="gc">Close</button></div>`, { wide: true });
  $("#gc", box).onclick = closeModal;
}

async function drawDrills(el) {
  const v = await fx("drill_view");
  if (!v.none) return drawDrill(el, v);
  const h = await fx("hub");
  el.innerHTML = `<div class="pad"><h1>🔥 Drills</h1><div class="dgrid">${Object.entries(h.drill_kinds).map(([k, d]) => `<div class="card"><h3>${esc(d.title)}</h3><p class="muted small">${esc(d.desc)}</p><button class="primary" data-k="${k}">Start</button></div>`).join("")}</div>
    ${h.drills.length ? `<div class="label">Recent</div><table class="tbl small"><tr><th>Drill</th><th>Score</th><th>When</th></tr>${h.drills.map((x) => `<tr><td>${esc(x.title)}</td><td>${x.pct}%</td><td>${esc(x.date)}</td></tr>`).join("")}</table>` : ""}</div>`;
  $$("[data-k]", el).forEach((b) => b.onclick = async () => drawDrill(el, await fx("drill_start", { kind: b.dataset.k })));
}

function drawDrill(el, v) {
  el.innerHTML = `<div class="pad"><div class="row"><h1>🔥 ${esc(v.title)}</h1><span class="grow"></span><button class="primary" id="dr-f">Finish</button></div>
    ${v.items.map((it, i) => `<div class="q-card ${it.done ? (it.ok ? "ok" : "rev") : ""}" data-i="${i}"><div class="q-t"><span class="q-n">${i + 1}</span><span>${esc(it.q)}</span></div>
      <div class="q-ch">${it.choices.map((c) => `<label><input type="radio" name="d-${i}" value="${esc(c)}" ${it.done ? "disabled" : ""} ${it.given === c ? "checked" : ""}> ${esc(c)}</label>`).join("")}</div>
      ${it.done ? `<div class="q-a">${it.ok ? "✔" : `✘ Answer: <b>${esc(it.answer)}</b>`}</div>` : `<button class="mini primary dr-go">Submit</button>`}</div>`).join("")}</div>`;
  $("#dr-f", el).onclick = async () => { const r = await fx("drill_finish"); toast("Drill done", `${r.good}/${r.n} (${r.pct}%) · +${r.xp} XP`, r.pct >= 80 ? "good" : "warn"); drawDrills(el); };
  $$(".dr-go", el).forEach((b) => b.onclick = async () => {
    const c = b.closest(".q-card");
    const val = $("input[type=radio]:checked", c)?.value;
    if (val) drawDrill(el, await fx("drill_answer", { i: +c.dataset.i, answer: val }));
  });
}

async function drawTools(el) {
  const t = await fx("tools");
  el.innerHTML = `<div class="pad"><h1>🧰 Real tools</h1>
    <p class="muted">Optional. Digital Forensics can open its evidence in the real Autopsy. Everything else works without it.
      The game finds Autopsy by itself if it's installed in the normal place - you only need a path here if you put it somewhere else.</p>
    ${t.autopsy_ok ? "" : `<div class="panel"><h3>Get Autopsy (free)</h3><ol class="small">
      <li>Open <a href="#" data-open="${esc(t.downloads.autopsy)}">autopsy.com/download</a> in your web browser and download the <b>64-bit MSI Installer</b>.</li>
      <li>Run it, click <b>Yes</b> if Windows asks, and click <b>Next</b> through the steps to <b>Finish</b>. Keep the install folder as it is
        (<code>C:\\Program Files\\Autopsy-</code><i>version</i>).</li>
      <li>Start Autopsy once from the Start menu and close it, so it finishes setting itself up.</li>
      <li>Come back to this page: it should say <b>✔ found</b>. If not, press <b>Check again</b>.</li></ol>
      <p class="small muted">Autopsy needs about 2 GB of disk space on C: and works best with 16 GB of memory.</p></div>`}
    <div class="panel"><div class="label">autopsy64.exe</div>
    <div class="row"><input id="ta" class="mono" style="flex:1" value="${esc(t.autopsy)}">${t.autopsy_ok ? `<span class="good">✔ found${t.autopsy_where === "installed" ? " in its normal install folder" : t.autopsy_where === "game folder" ? " in the game's apps folder" : ""}</span>` : `<span class="bad">✘ not found</span>`}</div>
    <div class="row"><button class="primary" id="ts">Save</button><button class="ghost" id="td">Find it automatically</button><button class="ghost" id="tc">Check again</button></div></div>
    <div class="panel small"><b>How Real tool mode works</b><ul><li><b>Open in Autopsy</b> writes the evidence folder under <code>save\\forensics\\evidence</code>: the .dd image, its .md5/.sha256 files, case_notes.txt, any hash set and keyword list - then starts Autopsy and opens the folder.</li>
      <li>Autopsy has no "open this image" command line, so create the case and add the image yourself (the Lesson <i>Working a case in real Autopsy</i> walks through it).</li>
      <li>The Wireshark path for Packet Lab lives in SOC → Packet Lab → Real tools.</li></ul></div></div>`;
  $("#ts", el).onclick = async () => { try { await fx("tools_set", { autopsy_path: $("#ta", el).value }); toast("Saved", "", "good"); drawTools(el); } catch (e) { toast("Not saved", e.message, "bad"); } };
  $("#td", el).onclick = async () => { await fx("tools_set", { autopsy_path: "" }); drawTools(el); };
  $("#tc", el).onclick = () => drawTools(el);
  $$("[data-open]", el).forEach((a) => a.onclick = (e) => { e.preventDefault(); api("/api/core/open", { url: a.dataset.open }).catch((x) => toast("Link", x.message, "bad")); });
}
