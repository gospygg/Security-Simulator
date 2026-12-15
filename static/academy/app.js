// Python Academy - Python from zero, aimed at security scripting. Units of lessons (read, run the examples, then exercises the game
// checks by running your code), a project per unit, Drills for repetition, test-outs, and a cheat sheet that grows as you learn.
// Owns nothing outside #root and talks only to /api/academy/.
import { $, $$, esc, toast, modal, closeModal, confirmBox, md, mentorPanel, notesPanel, modeApi, showRun, debounce, jump, takeHandoff } from "/static/core.js";
import { toolStrip } from "/static/tools.js";
import { tabComplete, listNames, quoteKeys } from "/static/complete.js";

const ac = modeApi("academy");
const S = {
  page: "home", arg: null, root: null, hub: null, lesson: null, cur: null, ed: null, view: null,
  drawer: localStorage.getItem("ac.drawer") || "mentor", drawerOpen: localStorage.getItem("ac.drawerOpen") !== "0",
  navMin: localStorage.getItem("ac.navMin") === "1", readMin: localStorage.getItem("ac.readMin") === "1",
  briefMin: localStorage.getItem("ac.briefMin") === "1", outH: +(localStorage.getItem("ac.outH") || 220), btab: "task",
  font: +(localStorage.getItem("ac.font") || 14),
};
const NAV = [["home", "🏠", "Home"], ["lesson", "📖", "Lesson"], ["project", "🛠️", "Project"], ["drill", "🔁", "Drill"], ["quiz", "🎯", "Test-out"],
  ["reference", "📋", "Cheat sheet"]];
const KIND = { write: ["✍️", "Write it"], fix: ["🔧", "Fix the bug"], predict: ["🔮", "Predict the output"], mcq: ["🧠", "Read & explain"] };

export async function mount(root) {
  if (!document.getElementById("css-academy")) {
    const l = document.createElement("link");
    l.id = "css-academy"; l.rel = "stylesheet"; l.href = "/static/academy/academy.css";
    document.head.appendChild(l);
    await new Promise((r) => { l.onload = r; l.onerror = r; });
  }
  S.root = root;
  root.innerHTML = `<div class="ac ${S.drawerOpen ? "" : "no-drawer"} ${S.navMin ? "nav-min" : ""}">
    <aside class="ac-nav"><div class="ac-brand"><button class="mini ghost ac-navtog" id="ac-navtog"></button>🐍 <b>Python Academy</b><span>Copperline Energy<br>Security Engineering</span></div>
      ${NAV.map(([id, ic, l]) => `<button class="nav-it" data-p="${id}" title="${l}"><span class="ni">${ic}</span><span class="nl">${l}</span></button>`).join("")}
      <div class="nav-foot small muted">Read it. Run it. Break it. Fix it. Repeat it.</div></aside>
    <section class="ac-main"><div class="ac-ctx" id="ac-ctx"></div><div class="ac-page" id="ac-page"></div></section>
    <aside class="ac-drawer" id="ac-drawer"></aside></div>`;
  $$(".ac-nav .nav-it", root).forEach((b) => b.onclick = () => go(b.dataset.p));
  const navTog = $("#ac-navtog", root);
  const navLabel = () => { navTog.textContent = S.navMin ? "»" : "«"; navTog.title = S.navMin ? "Expand the side bar" : "Collapse the side bar"; };
  navLabel();
  navTog.onclick = () => {
    S.navMin = !S.navMin;
    localStorage.setItem("ac.navMin", S.navMin ? "1" : "0");
    $(".ac", root).classList.toggle("nav-min", S.navMin);
    navLabel(); refreshEditors();
  };
  S.hub = await ac("hub");
  drawDrawer();
  const h = takeHandoff("academy");                         // sent here from another section (Script Lab's 🐍 button)
  S.back = h?.back || null;                               // a leftover "back" button never outlives the visit
  if (h?.lesson) go("lesson", h.lesson);
  else go("home");
}

// Put the typing cursor where the answer goes, without scrolling the page away from the task you're reading
function focusAnswer(target) {
  if (!target) return;
  setTimeout(() => {
    if (target.getInputField) {                                   // a code editor: cursor at the end of the starting code
      target.setCursor(target.lineCount(), 0);
      target.getInputField().focus({ preventScroll: true });
    } else target.focus({ preventScroll: true });
  }, 60);
}

// CodeMirror needs a nudge after its box changes size
function refreshEditors() {
  setTimeout(() => $$(".CodeMirror", S.root).forEach((c) => c.CodeMirror?.refresh()), 30);
}

export function unmount() {
  saveDraftNow();
  document.getElementById("css-academy")?.remove();
  S.root = null;
}

export async function go(page, arg) {
  if (!S.root) return;
  saveDraftNow();
  // contextual pages fall back to what you were last doing
  if (page === "lesson" && !arg) arg = S.lesson?.id || (S.hub?.last?.page === "lesson" ? S.hub.last.id : S.hub?.next?.page === "lesson" ? S.hub.next.id : "1.1");
  if (page === "project" && !arg) arg = S.projectUnit || (S.hub?.next?.page === "project" ? S.hub.next.id : null);
  if (page === "project" && !arg) { toast("No project open", "A unit's project opens once you've finished all its lessons.", "warn"); page = "home"; }
  if (page === "drill" && S.hub?.session?.kind !== "drill") { toast("No drill running", "Start one with 🔁 Drill on any exercise.", "warn"); page = "home"; }
  if (page === "quiz" && S.hub?.session?.kind !== "quiz") { toast("No test-out running", "Start one from a unit on Home.", "warn"); page = "home"; }
  S.page = page; S.arg = arg; S.cur = null; S.ed = null;
  document.body.dataset.help = "academy-" + page;          // ❓ Help opens this page's manual chapter
  $$(".ac-nav .nav-it", S.root).forEach((b) => {
    b.classList.toggle("on", b.dataset.p === page);
    const avail = { drill: S.hub?.session?.kind === "drill", quiz: S.hub?.session?.kind === "quiz", project: !!(S.projectUnit || S.hub?.next?.page === "project") }[b.dataset.p];
    b.classList.toggle("dim", avail === false);
  });
  const el = $("#ac-page", S.root);
  el.innerHTML = `<div class="loading">Loading…</div>`;
  try {
    await ({ home: drawHome, lesson: drawLesson, project: drawProject, drill: drawDrill, quiz: drawQuiz, reference: drawRef }[page])(el, arg);
  } catch (e) {
    console.error(e);
    el.innerHTML = `<div class="pad"><p class="bad">${esc(e.message)}</p><button id="ac-home">← Home</button></div>`;
    $("#ac-home", el).onclick = () => go("home");
  }
  toolStrip(el, ["lesson", "project", "drill"].includes(page) ? "academy" : null);
  drawCtx();
}

async function refreshHub() { S.hub = await ac("hub"); }

function drawCtx() {
  const box = $("#ac-ctx", S.root);
  if (!box) return;
  const h = S.hub;
  const s = h?.session;
  const pct = h ? Math.round(100 * h.progress.done / Math.max(1, h.progress.total)) : 0;
  box.innerHTML = `<span class="ac-rank">🐍 <b>${esc(h?.rank.name || "")}</b> <span class="muted small">${h?.xp || 0} XP</span></span>
    <span class="ac-prog" title="${h?.progress.done}/${h?.progress.total} exercises passed"><i style="width:${pct}%"></i></span><span class="muted small">${pct}%</span>
    ${s ? `<span class="ctx-kind">${s.kind === "drill" ? "DRILL" : "TEST-OUT"}</span><b class="small ctx-title" title="${esc(s.title)}">${esc(s.title)}</b>
      ${S.page !== s.kind ? `<button class="mini" id="ctx-back">↩ Back to the ${s.kind === "drill" ? "drill" : "test-out"}</button>` : ""}
      <button class="mini danger ghost" id="ctx-leave">${s.kind === "drill" ? "End drill" : "Leave test-out"}</button>` : ""}
    ${S.back ? `<button class="mini primary" id="ctx-return" title="Your work there is kept exactly where you left it">${esc(S.back.label)}</button>
      <button class="mini ghost" id="ctx-return-x" title="Stay in the Academy and hide this button">✕</button>` : ""}
    <span class="grow"></span>
    <button class="mini ghost" id="ctx-font" title="Code text size (${S.font}px) - click to change">Aa ${S.font}</button>
    <button class="mini ${S.drawerOpen ? "on" : ""}" id="ctx-drawer" title="Show or hide the mentor and notes">🧑‍🏫</button>`;
  $("#ctx-back", box)?.addEventListener("click", () => go(s.kind));
  $("#ctx-return", box)?.addEventListener("click", () => { const b = S.back; S.back = null; saveDraftNow(); jump(b.mode, b.handoff); });
  $("#ctx-return-x", box)?.addEventListener("click", () => { S.back = null; drawCtx(); });
  $("#ctx-leave", box)?.addEventListener("click", async () => {
    if (s.kind === "quiz" && !(await confirmBox("Leave the test-out? Your answers so far won't count.", "Leave"))) return;
    await ac("leave");
    await refreshHub();
    go(S.lastPage && S.lastPage !== s.kind ? S.lastPage : "home", S.lastArg);
  });
  $("#ctx-drawer", box).onclick = () => {
    S.drawerOpen = !S.drawerOpen;
    localStorage.setItem("ac.drawerOpen", S.drawerOpen ? "1" : "0");
    $(".ac", S.root).classList.toggle("no-drawer", !S.drawerOpen);
    drawCtx();
    S.ed?.refresh();
  };
  $("#ctx-font", box).onclick = () => {
    S.font = S.font >= 18 ? 12 : S.font + 1;
    localStorage.setItem("ac.font", S.font);
    $$(".CodeMirror", S.root).forEach((c) => { c.style.fontSize = S.font + "px"; c.CodeMirror?.refresh(); });
    drawCtx();
  };
}

function drawDrawer() {
  const box = $("#ac-drawer", S.root);
  box.innerHTML = `<div class="dr-tabs">${[["mentor", "🧑‍🏫 Mentor"], ["notes", "🗒️ Notes"]].map(([k, l]) => `<button class="${k === S.drawer ? "on" : ""}" data-t="${k}">${l}</button>`).join("")}</div>
    <div class="dr-body" id="ac-dr-body"></div>`;
  $$("[data-t]", box).forEach((b) => b.onclick = () => { S.drawer = b.dataset.t; localStorage.setItem("ac.drawer", S.drawer); drawDrawer(); });
  const body = $("#ac-dr-body", box);
  if (S.drawer === "notes") notesPanel(body, "academy", { key: S.lesson ? "lesson-" + S.lesson.id : "python" });
  else mentorPanel(body, "academy", () => ({ screen: S.page, ex: S.cur?.id || null, lesson: S.page === "lesson" ? S.lesson?.id : null }),
    { name: "Dr. Ada Reyes (Python mentor)", greeting: "Hi, I'm Ada. Ask me anything about Python - what a line does, why your code crashed, or how a piece of syntax works. I'll help you get there yourself.",
      quick: ["Why doesn't my code work?", "Explain this error", "Give me a hint", "Explain this line by line"] });
}

// =================================================================== editor (CodeMirror, bundled offline)
let cmLoading = null;
function loadCM() {
  if (window.CodeMirror) return Promise.resolve();
  if (cmLoading) return cmLoading;
  cmLoading = new Promise((res, rej) => {
    if (!document.getElementById("cm-css")) {
      const l = document.createElement("link");
      l.id = "cm-css"; l.rel = "stylesheet"; l.href = "/static/vendor/codemirror/cm.css";
      document.head.appendChild(l);
    }
    const s = document.createElement("script");
    s.src = "/static/vendor/codemirror/cm.js";
    s.onload = res;
    s.onerror = () => rej(new Error("Couldn't load the code editor."));
    document.head.appendChild(s);
  });
  return cmLoading;
}

async function editor(el, value, opts = {}) {
  await loadCM();
  const keys = {
    Tab: (cm) => tabComplete(cm, (c) => c.somethingSelected() ? c.indentSelection("add") : c.replaceSelection("    ", "end", "+input")),
    "Ctrl-Space": (cm) => listNames(cm),
    "Shift-Tab": (cm) => cm.indentSelection("subtract"),
    "Ctrl-/": "toggleComment",
    Backspace: (cm) => {
      if (cm.somethingSelected()) return window.CodeMirror.Pass;
      const c = cm.getCursor(), before = cm.getLine(c.line).slice(0, c.ch);
      if (before.length && /^ +$/.test(before)) { cm.replaceRange("", { line: c.line, ch: c.ch - (before.length % 4 || 4) }, c, "+delete"); return; }
      return window.CodeMirror.Pass;
    },
  };
  if (opts.onRun) keys["Ctrl-Enter"] = () => opts.onRun();
  if (opts.onCheck) keys["Shift-Ctrl-Enter"] = () => opts.onCheck();
  const cm = window.CodeMirror(el, {
    value: value || "", mode: "python", theme: "ac", lineNumbers: true, indentUnit: 4, tabSize: 4, indentWithTabs: false, matchBrackets: true,
    autoCloseBrackets: true, electricChars: false, styleActiveLine: !opts.readOnly, keyMap: "sublime", extraKeys: keys, readOnly: opts.readOnly ? "nocursor" : false,
    viewportMargin: Infinity, firstLineNumber: opts.firstLine || 1, lineWrapping: !!opts.wrap,
  });
  cm.getWrapperElement().style.fontSize = S.font + "px";
  cm.addKeyMap(quoteKeys);                                 // quotes: checked before the editor's own bracket-closing rules
  cm.ssExtraNames = opts.extraNames || "";                 // the gray box's names complete too
  if (opts.onChange) cm.on("change", () => opts.onChange(cm.getValue()));
  setTimeout(() => cm.refresh(), 0);
  return cm;
}

// error tracebacks count lines of the whole file (gray box + your code): show them as lines of YOUR code
function fixLines(text, given) {
  if (!given) return text;
  return String(text || "").replace(/File "main\.py", line (\d+)/g, (m, n) => `line ${n} (${+n > given ? "your code" : "the gray box"})`);
}

function outputHtml(r, label = "Output") {
  const probe = r.probe ? `<details class="ac-probe"><summary class="small">🧪 After your code, the game ran this to check it</summary><pre class="code">${esc(r.probe)}</pre></details>` : "";
  const err = r.stderr ? `<pre class="ac-err">${esc(fixLines(r.stderr, r.given_lines))}</pre>` : "";
  const files = r.written && Object.keys(r.written).length ? `<div class="label">Files your code wrote</div>${Object.entries(r.written).map(([n, t]) =>
    `<details><summary class="mono">${esc(n)}</summary><pre class="ac-out">${esc(t)}</pre></details>`).join("")}` : "";
  return `${probe}<div class="label">${label}</div><pre class="ac-out">${r.stdout ? esc(r.stdout) : `<span class="muted">(nothing printed)</span>`}</pre>${err}${files}
    ${r.timeout ? `<div class="bad small">Stopped after 10 seconds - is there a loop that never ends?</div>` : ""}`;
}

function diffHtml(d) {
  if (!d) return "";
  const show = (x) => x === null || x === undefined ? `<span class="muted">(no line)</span>` : x === "" ? `<span class="muted">(blank line)</span>` : esc(x);
  return `<div class="ac-diff"><div class="small">First difference, line ${d.line} of the output:</div>
    <div class="dl"><span class="muted">expected</span><code>${show(d.expected)}</code></div><div class="dl"><span class="muted">yours</span><code>${show(d.got)}</code></div></div>`;
}

let draftTimer = null;
function saveDraftNow() {
  if (draftTimer && S.cur && S.ed) {
    clearTimeout(draftTimer);
    draftTimer = null;
    if (S.cur.drill) ac("drill_draft", { code: S.ed.getValue() }).catch(() => {});
    else ac("draft", { ex: S.cur.id, code: S.ed.getValue() }).catch(() => {});
  }
}

// =================================================================== HOME
async function drawHome(el) {
  await refreshHub();
  const h = S.hub;
  const st = (s) => s === "done" ? "✅" : s === "open" ? "▶" : "🔒";
  el.innerHTML = `<div class="pad ac-home">
    <div class="ac-hero"><div><h1>🐍 Python Academy</h1>
      <div class="muted">Python from zero, aimed at security work. Every lesson is a short read with examples you can run, then exercises the game checks by
      running your code - on the data you see <b>and</b> on hidden data, so it has to really work. Each unit ends with a small tool you build.</div></div>
      <div class="ac-rankbox"><b>${esc(h.rank.name)}</b><div class="muted small">${h.xp} XP${h.rank.next ? ` · next rank at ${h.rank.next}` : ""}</div>
        <div class="muted small">${h.progress.done} / ${h.progress.total} exercises passed</div></div></div>
    ${h.session ? `<div class="ac-resume"><span>▶ In progress: <b>${esc(h.session.title)}</b></span><button class="primary" id="ah-sess">Continue</button></div>` : ""}
    ${h.all_done ? `<div class="ac-resume done">🎓 <span><b>You've finished Python Academy.</b> Every unit is done. Keep your skills sharp with 🔁 Drills on any exercise -
      and put them to work in Script Lab's missions, which build on everything here.</span></div>` : ""}
    ${h.next ? `<div class="ac-resume nx"><span>Next up: <b>${esc(h.next.label)}</b></span><button class="primary" id="ah-next">${h.progress.done ? "Continue" : "Start learning"} ▶</button></div>` : ""}
    <div class="ac-units">${h.units.map((u) => `<div class="ac-unit ${u.open ? "" : "locked"} ${u.done ? "done" : ""}">
      <div class="uh"><span class="un">${u.n}</span><div><h2>${esc(u.title)} ${u.done ? `<span class="badge good">${u.tested_out && u.project.status !== "done" ? "Tested out" : "Complete"}</span>` : ""}</h2>
        <div class="muted small">${esc(u.blurb)}</div></div></div>
      <div class="ul">${u.lessons.map((l) => `<button class="ac-les ${l.status}" data-les="${l.id}" ${l.status === "locked" ? "disabled" : ""}>
        <span class="li">${st(l.status)}</span><span class="lid">${l.id}</span><span class="lt">${esc(l.title)}${l.new ? ` <span class="ac-new" title="New exercises - do them whenever you like; nothing is locked by them">✨ new</span>` : ""}</span><span class="lc muted small">${l.done}/${l.total}</span></button>`).join("")}
        <button class="ac-les proj ${u.project.status}" data-proj="${u.id}" ${u.project.status === "locked" ? "disabled" : ""}>
          <span class="li">${u.project.status === "done" ? "🏆" : u.project.status === "open" ? "🛠️" : "🔒"}</span><span class="lid">★</span><span class="lt">${esc(u.project.title)}</span>
          <span class="lc muted small">${u.project.status === "done" ? "built" : ""}</span></button></div>
      ${u.open && !u.done ? `<div class="row"><button class="ghost small" data-quiz="${u.id}" title="Already know this? Pass the test-out (${5} of 6) to skip the unit">🎯 Test out of Unit ${u.n}</button>
        ${u.quiz_best != null ? `<span class="muted small">best ${u.quiz_best}/6</span>` : ""}</div>` : ""}</div>`).join("")}
      ${h.coming.map((c) => `<div class="ac-unit soon"><div class="uh"><span class="un">${c.n}</span><div><h2>${esc(c.title)}</h2><div class="muted small">Coming soon</div></div></div></div>`).join("")}
    </div></div>`;
  $("#ah-sess", el)?.addEventListener("click", () => go(h.session.kind));
  $("#ah-next", el)?.addEventListener("click", () => go(h.next.page, h.next.id));
  $$("[data-les]", el).forEach((b) => b.onclick = () => go("lesson", b.dataset.les));
  // a built project opens on its page with your passing code (↺ Reset code there starts it over)
  $$("[data-proj]", el).forEach((b) => b.onclick = () => go("project", b.dataset.proj));
  $$("[data-quiz]", el).forEach((b) => b.onclick = () => startQuiz(b.dataset.quiz));
}

// =================================================================== LESSON
// lesson prose is written with line breaks inside paragraphs: join those lines so each paragraph is one <p>
function unwrap(text) {
  const out = [];
  let fence = false;
  const special = (l) => !l.trim() || /^\s*([-*]\s|[>|#]|\d+\.\s|```|<)/.test(l);
  const item = (l) => /^\s*([-*]\s|\d+\.\s)/.test(l);
  for (const line of text.split("\n")) {
    if (/^\s*```/.test(line)) { fence = !fence; out.push(line); continue; }
    const prev = out.length ? out[out.length - 1] : null;
    const fenceLine = prev !== null && /^\s*```/.test(prev);
    if (!fence && prev !== null && !fenceLine && !special(line) && (!special(prev) || (item(prev) && /^\s{2,}\S/.test(line))))
      out[out.length - 1] = prev + " " + line.trim();          // a wrapped line of a paragraph or of a list item
    else out.push(line);
  }
  return out.join("\n");
}

function lessonBody(text) {
  // split the lesson into prose (Markdown) and runnable examples (```python run fences)
  const parts = [];
  const re = /```python run\n([\s\S]*?)```/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    parts.push({ md: unwrap(text.slice(last, m.index)) });
    parts.push({ code: m[1].replace(/\n$/, "") });
    last = re.lastIndex;
  }
  parts.push({ md: unwrap(text.slice(last)) });
  return parts;
}

async function drawLesson(el, id) {
  const L = await ac("lesson", { id, preview: true });     // a lesson you haven't reached opens as a read-only preview
  S.lesson = L;
  S.lastPage = "lesson"; S.lastArg = L.id;
  const parts = lessonBody(L.body);
  const first = L.exercises.findIndex((x) => !x.done);
  S.exIdx = S.exPick?.[L.id] ?? (first === -1 ? 0 : first);
  el.innerHTML = `<div class="ac-split ${S.readMin && !L.preview ? "read-min" : ""}">
    <button class="ac-readopen" id="ac-readopen" title="Show the lesson">📖<span>Show lesson ▶</span></button>
    <div class="ac-read"><div class="row ac-readhead"><div class="muted small grow">Unit ${L.unit.n} · ${esc(L.unit.title)}</div>${L.preview ? "" : `<button class="mini ghost" id="ac-readmin" title="Hide the lesson so the exercise gets the whole width">◀ Hide lesson</button>`}</div><h1>${L.id} ${esc(L.title)}</h1>
      ${L.preview ? `<div class="ac-preview">👀 <b>Preview.</b> You haven't reached this lesson in the Academy yet. Read it and run the examples as much as you like; its exercises open when you get here in order. Nothing here changes your Academy progress.</div>` : ""}
      ${parts.map((p, i) => p.md !== undefined ? `<div class="md">${md(p.md)}</div>` : `<div class="ac-ex-run" data-i="${i}"><div class="ex-ed"></div>
        <div class="row"><button class="mini primary ex-run">▶ Run</button><button class="mini ghost ex-reset">↺ Reset</button><span class="muted small">Change it and run it again - try things.</span></div><div class="ex-out"></div></div>`).join("")}
      ${L.key.length ? `<div class="ac-key"><div class="label">🔑 Key points</div><ul>${L.key.map((k) => `<li>${esc(k)}</li>`).join("")}</ul></div>` : ""}
      <div class="row ac-lnav">${L.prev ? `<button class="ghost" id="ln-prev">← ${esc(L.prev)}</button>` : ""}<span class="grow"></span>
        ${L.next ? `<button class="${L.next_open ? "primary" : "ghost"}" id="ln-next" ${L.next_open ? "" : "disabled"} title="${L.next_open ? "" : "Pass every exercise in this lesson to open the next one"}">Lesson ${esc(L.next)} →</button>`
          : `<button class="${L.project_open ? "primary" : "ghost"}" id="ln-proj" ${L.project_open ? "" : "disabled"}>🛠️ Unit ${L.unit.n} project →</button>`}</div></div>
    <div class="ac-work"><div class="ac-extabs">${L.exercises.map((x, i) => `<button class="${i === S.exIdx ? "on" : ""} ${x.done ? "done" : ""}" data-x="${i}" title="${esc(KIND[x.kind][1])}">
        ${x.done ? "✅" : L.preview ? "🔒" : KIND[x.kind][0]} ${i + 1}${x.new && !L.preview ? "✨" : ""}</button>`).join("")}<span class="grow"></span><span class="muted small">${L.exercises.filter((x) => x.done).length}/${L.exercises.length} passed</span></div>
      <div class="ac-exbox" id="ac-exbox"></div></div></div>`;
  const readTog = (min) => {
    S.readMin = min;
    localStorage.setItem("ac.readMin", min ? "1" : "0");
    $(".ac-split", el).classList.toggle("read-min", min);
    refreshEditors();
  };
  $("#ac-readmin", el)?.addEventListener("click", () => readTog(true));
  $("#ac-readopen", el).onclick = () => readTog(false);
  // runnable examples
  for (const box of $$(".ac-ex-run", el)) {
    const code = parts[+box.dataset.i].code;
    const cm = await editor($(".ex-ed", box), code, { onRun: () => run(), wrap: true });
    const run = async () => {
      const r = await ac("example", { code: cm.getValue() });
      $(".ex-out", box).innerHTML = outputHtml(r);
    };
    $(".ex-run", box).onclick = run;
    $(".ex-reset", box).onclick = () => { cm.setValue(code); $(".ex-out", box).innerHTML = ""; };
  }
  $("#ln-prev", el)?.addEventListener("click", () => go("lesson", L.prev));
  $("#ln-next", el)?.addEventListener("click", () => go("lesson", L.next));
  $("#ln-proj", el)?.addEventListener("click", () => go("project", L.unit.id));
  $$("[data-x]", el).forEach((b) => b.onclick = () => { saveDraftNow(); S.exIdx = +b.dataset.x; (S.exPick ||= {})[L.id] = S.exIdx; drawExTabs(el); showEx($("#ac-exbox", el), S.lesson.exercises[S.exIdx]); });
  if (L.preview) {
    const lockMsg = () => { $("#ac-exbox", el).innerHTML = `<div class="ac-locked"><div class="big">🔒</div><p><b>These exercises open when you reach lesson ${esc(L.id)}.</b></p>
      <p class="muted">Lessons open one after another, so each exercise only uses what came before it. Read the lesson and run its examples now; you'll do the exercises when you get here.</p></div>`; };
    $$("[data-x]", el).forEach((b) => b.onclick = lockMsg);
    lockMsg();
    return;
  }
  showEx($("#ac-exbox", el), L.exercises[S.exIdx]);
  drawNextBtn(el, L);
}

// once every exercise in the lesson is passed, a "next" button sits beside the exercise tabs
function nextTarget(L) {
  if (!L.exercises.every((x) => x.done)) return null;
  if (L.next && L.next_open) return { label: `Lesson ${L.next} →`, go: () => go("lesson", L.next) };
  if (!L.next && L.project_open) return { label: `🛠️ Unit ${L.unit.n} project →`, go: () => go("project", L.unit.id) };
  return null;
}

function drawNextBtn(el, L) {
  $("#ex-nextles", el)?.remove();
  const t = nextTarget(L);
  if (!t) return;
  const b = document.createElement("button");
  b.id = "ex-nextles"; b.className = "mini primary"; b.textContent = t.label;
  b.title = "Every exercise here is passed - on to the next one";
  b.onclick = t.go;
  $(".ac-extabs", el).appendChild(b);
}

function drawExTabs(el) {
  $$("[data-x]", el).forEach((b) => b.classList.toggle("on", +b.dataset.x === S.exIdx));
}

async function afterPass(r, x) {
  if (r.xp) toast(r.unit_done ? "Project complete 🏆" : "Passed ✅", `+${r.xp} XP${r.lesson_done ? " · lesson complete!" : ""}`, "good");
  else toast("Passed ✅", "", "good");
  const prevHub = S.hub;
  await refreshHub();
  drawCtx();
  if (S.page === "lesson") {
    const L = await ac("lesson", { id: S.lesson.id });
    S.lesson = L;
    const el = $("#ac-page", S.root);
    L.exercises.forEach((e, i) => {
      const b = $(`[data-x="${i}"]`, el);
      if (b) { b.classList.toggle("done", e.done); b.innerHTML = `${e.done ? "✅" : KIND[e.kind][0]} ${i + 1}`; }
    });
    $(".ac-extabs .muted", el).textContent = `${L.exercises.filter((e) => e.done).length}/${L.exercises.length} passed`;
    if (L.next_open) { const n = $("#ln-next", el); if (n) { n.disabled = false; n.className = "primary"; n.title = ""; } }
    if (L.project_open) { const n = $("#ln-proj", el); if (n) { n.disabled = false; n.className = "primary"; } }
    drawNextBtn(el, L);
    const t = nextTarget(L);
    if (t && $("#x-res", el) && !$("#x-nextbig", el)) {
      const d = document.createElement("div");
      d.id = "x-nextbig"; d.className = "ac-nextbig";
      d.innerHTML = `<span>🎉 Every exercise in this lesson is passed.</span><button class="primary">${esc(t.label)}</button>`;
      $("button", d).onclick = t.go;
      $("#x-res", el).appendChild(d);
    }
    if (r.lesson_done) {
      const nx = L.next ? `Lesson ${L.next} is open.` : `The Unit ${L.unit.n} project is open.`;
      setTimeout(() => toast("Lesson complete 🎉", nx, "good"), 300);
    }
  }
  if (r.unit_done && prevHub && S.hub.units.filter((u) => u.done).length > prevHub.units.filter((u) => u.done).length) {
    const i = S.hub.units.findIndex((u) => u.id === S.projectUnit);
    const nu = S.hub.units[i + 1];
    modal(`<div class="cf"><h2>🏆 Unit complete!</h2><p>You built it. ${nu ? `Unit ${nu.n}, <b>${esc(nu.title)}</b>, is now open.` : "More units are coming."}</p>
      <div class="row end"><button class="ghost" id="uc-x">Stay here</button>${nu ? `<button class="primary" id="uc-go">Start Unit ${nu.n} ▶</button>` : ""}</div></div>`);
    $("#uc-x").onclick = closeModal;
    $("#uc-go")?.addEventListener("click", () => { closeModal(); go("lesson", S.hub.next?.page === "lesson" ? S.hub.next.id : undefined); });
  }
}

// one exercise: write / fix (editor), predict (type the output), mcq (pick one)
async function showEx(box, x, opts = {}) {
  S.cur = x;
  const head = `<div class="ac-exh"><span class="ac-kind k-${x.kind}">${KIND[x.kind][0]} ${KIND[x.kind][1]}</span><h2>${esc(x.title)}</h2>
    ${x.done ? `<span class="badge good">Passed</span>` : ""}${x.drill_level ? `<span class="badge" title="${x.drill_level.reps} drill reps">🔁 ${esc(x.drill_level.name)}</span>` : ""}</div>
    <div class="md ac-prompt">${md(unwrap(x.prompt))}</div>`;
  if (x.kind === "mcq") {
    box.innerHTML = `${head}<div class="ac-opts">${x.options.map((o, i) => `<label class="ac-opt ${x.answer === i ? "right" : ""}"><input type="radio" name="mcq" value="${i}"> <span>${md(o).replace(/^<p>|<\/p>$/g, "")}</span></label>`).join("")}</div>
      <div class="row"><button class="primary" id="x-check">Check</button></div><div id="x-res"></div>
      ${x.why && x.answer != null ? `<div class="ac-why">${md(x.why)}</div>` : ""}`;
    $("#x-check", box).onclick = async () => {
      const pick = $("input[name=mcq]:checked", box);
      if (!pick) return toast("Pick an answer", "", "warn");
      const r = await ac("check", { ex: x.id, answer: +pick.value });
      $$(".ac-opt", box).forEach((o, i) => { o.classList.toggle("right", r.answer === i); o.classList.toggle("wrong", +pick.value === i && !r.passed); });
      $("#x-res", box).innerHTML = r.passed ? `<div class="ac-ok">✅ Right.</div><div class="ac-why">${md(r.why)}</div>`
        : `<div class="ac-no">Not that one.${r.answer != null ? "" : " Have another look and try again."}</div>${r.answer != null ? `<div class="ac-why">${md(r.why)}</div>` : ""}`;
      if (r.passed) afterPass(r, x);
    };
    return;
  }
  if (x.kind === "predict") {
    box.innerHTML = `${head}<div class="label">The code</div><div class="ac-ro" id="x-code"></div>
      <div class="label">What does it print? (one line per line of output)</div>
      <textarea id="x-ans" class="mono ac-ans" rows="5" spellcheck="false" placeholder="Type the output here"></textarea>
      <div class="row"><button class="primary" id="x-check">Check</button><button class="ghost" id="x-hint">💡 Hint</button>
        <button class="ghost" id="x-show">👁 Show the answer</button></div><div id="x-res"></div>
      ${x.solution ? `<div class="label">Answer</div><pre class="ac-out">${esc(x.solution)}</pre>` : ""}`;
    await editor($("#x-code", box), x.code, { readOnly: true });
    focusAnswer($("#x-ans", box));
    $("#x-check", box).onclick = async () => {
      const r = await ac("check", { ex: x.id, answer: $("#x-ans", box).value });
      $("#x-res", box).innerHTML = r.passed ? `<div class="ac-ok">✅ Exactly right.</div>` : `<div class="ac-no">${esc(r.why)}</div>${diffHtml(r.diff)}`;
      if (r.passed) afterPass(r, x);
    };
    $("#x-hint", box).onclick = () => toast("Hint", "Go line by line. For each print(), work out its value first, then write it down. A print() with commas puts one space between items.", "", 9000);
    $("#x-show", box).onclick = async () => {
      if (!(await confirmBox("Show the answer? You'll still need to type it in to pass, and you'll get less XP.", "Show it"))) return;
      showEx(box, await ac("reveal", { ex: x.id }));
    };
    return;
  }
  // write / fix
  const given = x.given ? `<div class="label">Already set for you (runs before your code)</div><div class="ac-ro ac-given" id="x-given"></div>` : "";
  const files = x.files && Object.keys(x.files).length ? `<details class="ac-files"><summary>📁 Files in your script's folder (${Object.keys(x.files).length})</summary>
    ${Object.entries(x.files).map(([n, t]) => `<div class="mono small">${esc(n)}</div><pre class="ac-out">${esc(t.length > 3000 ? t.slice(0, 3000) + "\n…" : t)}</pre>`).join("")}</details>` : "";
  const steps = x.steps?.length ? `<div class="ac-steps"><div class="label">Steps</div><ol>${x.steps.map((s) => `<li>${esc(s)}</li>`).join("")}</ol></div>` : "";
  const runAs = (x.argv ? `<div class="ac-runas">▶ The game runs your script as: <code>python main.py ${esc(x.argv.join(" "))}</code></div>` : "")
    + (x.lab ? `<div class="ac-runas">🧪 A practice network is running on <code>127.0.0.1</code> for this exercise (only while your script runs).</div>` : "");
  const bar = `<div class="row ac-bar"><button class="primary" id="x-run" title="Ctrl+Enter">▶ Run</button><button class="primary go" id="x-check" title="Ctrl+Shift+Enter">✓ Check</button>
      <button class="ghost" id="x-hint" ${x.hints_used >= x.hints_total ? "disabled" : ""}>💡 Hint (${x.hints_total - x.hints_used} left)</button>
      ${x.new_data ? `<button class="ghost" id="x-new" title="Same task, different data">🎲 New data</button>` : ""}
      <button class="ghost" id="x-reset">${opts.project && x.done ? "↺ Start over" : "↺ Reset code"}</button><button class="ghost" id="x-show">👁 Show answer</button>
      ${x.drill ? `<button class="ghost" id="x-drill" title="Practice this concept on repeat with fresh data">🔁 Drill this</button>` : ""}</div>`;
  const below = `<div id="x-hints">${x.hints.length ? `<div class="ac-hints">${x.hints.map((h, i) => `<div>💡 ${i + 1}. ${md(h).replace(/^<p>|<\/p>$/g, "")}</div>`).join("")}</div>` : ""}</div>
    <div id="x-res"></div>
    ${x.solution ? `<details class="ac-sol" ${x.revealed && !x.done ? "open" : ""}><summary>👁 Model answer</summary><div class="ac-ro" id="x-sol"></div></details>` : ""}`;
  if (opts.project) {
    // a project: the brief on the left in tabs (task, steps to tick, data, cheat sheet), the editor on the right at full height
    const done = stepsDone(x);
    box.innerHTML = `<div class="ac-psplit ${S.briefMin ? "brief-min" : ""}">
      <button class="ac-readopen" id="pj-open" title="Show the task">📋<span>Show task ▶</span></button>
      <div class="ac-brief">
        <div class="row ac-readhead"><div class="muted small grow">${esc(opts.project)}</div>
          <button class="mini ghost" id="pj-min" title="Hide the task so the editor gets the whole width">◀ Hide task</button></div>
        ${head.replace(/<div class="md ac-prompt">[\s\S]*$/, "")}
        <div class="ac-btabs">
          <button data-bt="task">📋 Task</button>
          ${x.steps?.length ? `<button data-bt="steps">✅ Steps <span id="pj-stepn">${done.length}/${x.steps.length}</span></button>` : ""}
          ${files || runAs ? `<button data-bt="data">📁 Files</button>` : ""}
          <button data-bt="ref">🔑 Cheat sheet</button></div>
        <div class="ac-bpane" data-bp="task"><div class="md ac-prompt">${md(unwrap(x.prompt))}</div></div>
        <div class="ac-bpane" data-bp="steps"><p class="muted small">Tick each step as you finish it. Ticks are only for you: the check looks at your code's output.</p>
          ${(x.steps || []).map((st, i) => `<label class="ac-step ${done.includes(i) ? "on" : ""}"><input type="checkbox" data-st="${i}" ${done.includes(i) ? "checked" : ""}><span><b>${i + 1}.</b> ${esc(st)}</span></label>`).join("")}</div>
        <div class="ac-bpane" data-bp="data">${runAs}${files}</div>
        <div class="ac-bpane" data-bp="ref"><div class="muted small">Loading…</div></div>
      </div>
      <div class="ac-pwork">
        ${given}
        <div class="label">Your code</div><div class="ac-ed ac-ped" id="x-ed"></div>
        ${bar}
        <div class="ac-pgrip" id="pj-grip" title="Drag to give the output more or less room"></div>
        <div class="ac-pout" id="pj-out" style="height:${S.outH}px">${below}</div>
      </div></div>`;
  } else
  box.innerHTML = `${head}${steps}${files}${runAs}${given}
    <div class="label">Your code ${x.kind === "fix" ? "(it has a bug - fix it)" : ""}</div><div class="ac-ed" id="x-ed"></div>
    <div class="row ac-bar"><button class="primary" id="x-run" title="Ctrl+Enter">▶ Run</button><button class="primary go" id="x-check" title="Ctrl+Shift+Enter">✓ Check</button>
      <button class="ghost" id="x-hint" ${x.hints_used >= x.hints_total ? "disabled" : ""}>💡 Hint (${x.hints_total - x.hints_used} left)</button>
      ${x.new_data ? `<button class="ghost" id="x-new" title="Same task, different data">🎲 New data</button>` : ""}
      <button class="ghost" id="x-reset">↺ Reset code</button><button class="ghost" id="x-show">👁 Show answer</button>
      ${x.drill ? `<button class="ghost" id="x-drill" title="Practice this concept on repeat with fresh data">🔁 Drill this</button>` : ""}</div>
    <div id="x-hints">${x.hints.length ? `<div class="ac-hints">${x.hints.map((h, i) => `<div>💡 ${i + 1}. ${md(h).replace(/^<p>|<\/p>$/g, "")}</div>`).join("")}</div>` : ""}</div>
    <div id="x-res"></div>
    ${x.solution ? `<details class="ac-sol" ${x.revealed && !x.done ? "open" : ""}><summary>👁 Model answer</summary><div class="ac-ro" id="x-sol"></div></details>` : ""}`;
  if (opts.project) wireProject(box, x);
  const givenLines = x.given ? x.given.split("\n").length - 1 : 0;
  if (x.given) await editor($("#x-given", box), x.given.replace(/\n$/, ""), { readOnly: true, wrap: true });
  const ed = await editor($("#x-ed", box), x.code, {
    firstLine: givenLines + 1, extraNames: x.given || "", onRun: () => run(), onCheck: () => check(),
    onChange: () => { clearTimeout(draftTimer); draftTimer = setTimeout(() => { draftTimer = null; ac("draft", { ex: x.id, code: ed.getValue() }).catch(() => {}); }, 800); },
  });
  S.ed = ed;
  if (opts.project) ed.setSize(null, "100%");
  focusAnswer(ed);
  if (x.solution) await editor($("#x-sol", box), x.solution.replace(/\n$/, ""), { readOnly: true });
  const res = $("#x-res", box);
  const run = async () => {
    res.innerHTML = `<div class="muted small">Running…</div>`;
    const r = await ac("run", { ex: x.id, code: ed.getValue() });
    res.innerHTML = outputHtml(r);
  };
  const check = async () => {
    res.innerHTML = `<div class="muted small">Checking…</div>`;
    let r;
    try { r = await ac("check", { ex: x.id, code: ed.getValue() }); } catch (e) { res.innerHTML = `<div class="bad">${esc(e.message)}</div>`; return; }
    if (r.passed) {
      res.innerHTML = `<div class="ac-ok">✅ Passed${x.new_data ? " - on your data and on hidden data" : ""}.</div>${outputHtml(r, "Your output")}
        ${r.solution ? `<details class="ac-sol"><summary>Compare with the model answer</summary><pre class="code">${esc(r.solution)}</pre></details>` : ""}`;
      afterPass(r, x);
    } else {
      res.innerHTML = `<div class="ac-no">${esc(r.why || "Not yet.")}</div>${diffHtml(r.diff)}${r.hidden_fail ? "" : outputHtml(r, "Your output")}
        ${!r.hidden_fail && r.expected && !r.stderr ? `<details><summary class="small">Show the expected output</summary><pre class="ac-out">${esc(r.expected)}</pre></details>` : ""}`;
    }
  };
  $("#x-run", box).onclick = run;
  $("#x-check", box).onclick = check;
  $("#x-hint", box).onclick = async () => {
    try {
      const r = await ac("hint", { ex: x.id });
      $("#x-hints", box).innerHTML = `<div class="ac-hints">${r.hints.map((h, i) => `<div>💡 ${i + 1}. ${md(h).replace(/^<p>|<\/p>$/g, "")}</div>`).join("")}</div>`;
      $("#x-hint", box).textContent = `💡 Hint (${r.left} left)`;
      $("#x-hint", box).disabled = !r.left;
    } catch (e) { toast("Hint", e.message, "warn"); }
  };
  $("#x-new", box)?.addEventListener("click", async () => {
    saveDraftNow();
    const nx = await ac("new_data", { ex: x.id });
    showEx(box, nx, opts);
  });
  $("#x-reset", box).onclick = async () => {
    const again = opts.project && x.done;
    if (!(await confirmBox(again ? "Start this project over from a blank editor? Your finished code is replaced, and your step ticks are cleared. The project stays built."
      : "Put the starting code back? Your code in the editor is replaced.", again ? "Start over" : "Reset"))) return;
    if (again) try { localStorage.removeItem("ac.steps." + x.id); } catch (e) { /* storage off */ }
    showEx(box, await ac("reset_code", { ex: x.id }), opts);
  };
  $("#x-show", box).onclick = async () => {
    if (!(await confirmBox("Show the model answer? Try a hint first - you learn more by getting there yourself. You'll get less XP for this exercise.", "Show it"))) return;
    saveDraftNow();
    showEx(box, await ac("reveal", { ex: x.id }), opts);
  };
  $("#x-drill", box)?.addEventListener("click", () => startDrill(x.id));
}

// =================================================================== PROJECT
async function drawProject(el, uid) {
  const P = await ac("project", { id: uid });
  if (S.projectUnit !== P.unit.id) S.btab = "task";       // a different project opens on its task
  S.projectUnit = P.unit.id;
  S.lastPage = "project"; S.lastArg = P.unit.id;
  el.innerHTML = `<div class="ac-proj" id="ac-exbox"></div>`;
  await showEx($("#ac-exbox", el), P.ex, { project: `Unit ${P.unit.n} · ${P.unit.title} · Project`, unit: P.unit.n });
}

// ---- project layout helpers
function stepsDone(x) {
  try { return JSON.parse(localStorage.getItem("ac.steps." + x.id) || "[]"); } catch (e) { return []; }
}

function wireProject(box, x) {
  const res = $("#x-res", box);
  if (!res.innerHTML) res.innerHTML = `<div class="muted small">▶ Run or ✓ Check, and your output shows here.</div>`;
  const tabs = $$("[data-bt]", box);
  const show = (t) => {
    if (!tabs.some((b) => b.dataset.bt === t)) t = "task";
    S.btab = t;
    tabs.forEach((b) => b.classList.toggle("on", b.dataset.bt === t));
    $$("[data-bp]", box).forEach((p) => p.hidden = p.dataset.bp !== t);
    if (t === "ref") loadProjectRef(box, x);
    refreshEditors();
  };
  tabs.forEach((b) => b.onclick = () => show(b.dataset.bt));
  show(S.btab || "task");
  // steps you tick off (kept in this browser, per project)
  $$("[data-st]", box).forEach((c) => c.onchange = () => {
    const on = $$("[data-st]", box).filter((k) => k.checked).map((k) => +k.dataset.st);
    try { localStorage.setItem("ac.steps." + x.id, JSON.stringify(on)); } catch (e) { /* storage off */ }
    c.closest(".ac-step").classList.toggle("on", c.checked);
    $("#pj-stepn", box).textContent = `${on.length}/${x.steps.length}`;
  });
  // hide / show the brief
  const briefTog = (min) => {
    S.briefMin = min;
    try { localStorage.setItem("ac.briefMin", min ? "1" : "0"); } catch (e) { /* storage off */ }
    $(".ac-psplit", box).classList.toggle("brief-min", min);
    refreshEditors();
  };
  $("#pj-min", box).onclick = () => briefTog(true);
  $("#pj-open", box).onclick = () => briefTog(false);
  // drag the bar above the output to resize it
  const grip = $("#pj-grip", box), out = $("#pj-out", box);
  grip.onpointerdown = (e) => {
    e.preventDefault();
    const y0 = e.clientY, h0 = out.offsetHeight, max = $(".ac-pwork", box).clientHeight - 200;
    const mv = (ev) => { S.outH = Math.max(60, Math.min(max, h0 - (ev.clientY - y0))); out.style.height = S.outH + "px"; };
    const up = () => { removeEventListener("pointermove", mv); removeEventListener("pointerup", up); try { localStorage.setItem("ac.outH", String(S.outH)); } catch (er) { /* off */ } refreshEditors(); };
    addEventListener("pointermove", mv); addEventListener("pointerup", up);
  };
}

async function loadProjectRef(box, x) {
  const pane = $('[data-bp="ref"]', box);
  if (pane.dataset.loaded) return;
  pane.dataset.loaded = "1";
  const R = await ac("reference");
  const unit = +x.id.replace(/^p/, "");
  const us = [...R.units].sort((a, b) => (b.n === unit) - (a.n === unit) || b.n - a.n);   // this unit first, then the most recent
  pane.innerHTML = `<p class="muted small">The key points of the lessons so far. Click a lesson's name to open it (your code here is kept).</p>
    ${us.map((u) => `<details class="ac-pref" ${u.n === unit ? "open" : ""}><summary><b>Unit ${u.n}: ${esc(u.title)}</b></summary>${u.lessons.map((l) => `<div class="ac-refl"><a href="#" data-les="${l.id}"><b>${l.id} ${esc(l.title)}</b></a>
      <ul>${l.key.map((k) => `<li>${esc(k)}</li>`).join("")}</ul></div>`).join("")}</details>`).join("")}`;
  $$("[data-les]", pane).forEach((a) => a.onclick = (e) => { e.preventDefault(); saveDraftNow(); go("lesson", a.dataset.les); });
}

// =================================================================== DRILL
async function startDrill(exId) {
  saveDraftNow();
  try { await ac("drill_start", { ex: exId }); } catch (e) { return toast("Drill", e.message, "warn"); }
  await refreshHub();
  go("drill");
}

async function drawDrill(el) {
  const { drill: d } = await ac("drill_view");
  if (!d) { go("home"); return; }
  S.cur = { id: d.ex, drill: true };
  el.innerHTML = `<div class="ac-drill pad">
    <div class="ac-dh"><div><div class="muted small">🔁 Drill${d.lesson ? ` · lesson ${esc(d.lesson)}` : ""}</div><h1>${esc(d.title)}</h1>
      <div class="muted small">Same idea every rep, new data every time. Two clean reps in a row (no hints, no answer, at most 2 checks) move you up a level.</div></div>
      <div class="ac-dlv"><div class="steps">${d.levels.map((n, i) => `<span class="${i < d.level ? "past" : i === d.level ? "now" : ""}" title="${esc(n)}">${i}</span>`).join("")}</div>
        <div class="kpis small"><div class="kpi"><b>${esc(d.level_name)}</b><span>Level</span></div><div class="kpi"><b>${d.streak}/2</b><span>Clean in a row</span></div><div class="kpi"><b>${d.reps}</b><span>Reps</span></div></div></div></div>
    <div class="ac-fmt"><b>${esc(d.fmt_label)}</b> - ${esc(d.fmt_help)}</div>
    ${d.fmt === "read" ? "" : `<div class="md ac-prompt">${md(unwrap(d.prompt))}</div>`}
    <div id="dr-body"></div>
    <div class="row ac-bar" id="dr-bar"></div><div id="dr-hints"></div><div id="dr-res"></div></div>`;
  const body = $("#dr-body", el), bar = $("#dr-bar", el), res = $("#dr-res", el);
  const hintsHtml = (hs) => hs.length ? `<div class="ac-hints">${hs.map((h, i) => `<div>💡 ${i + 1}. ${md(h).replace(/^<p>|<\/p>$/g, "")}</div>`).join("")}</div>` : "";
  $("#dr-hints", el).innerHTML = hintsHtml(d.hints);
  const nextBtn = `<button class="${d.done ? "primary" : "ghost"}" id="dr-next">${d.done ? "Next rep ▶" : "Skip this rep ▶"}</button>`;
  let ed = null;
  if (d.fmt === "read") {
    body.innerHTML = `<div class="label">The code</div><div class="ac-ro" id="dr-code"></div><div class="label">What does it print?</div>
      <textarea id="dr-ans" class="mono ac-ans" rows="5" spellcheck="false" placeholder="Type the output here"></textarea>
      ${d.solution ? `<div class="label">Answer</div><pre class="ac-out">${esc(d.solution)}</pre>` : ""}`;
    await editor($("#dr-code", body), d.code.replace(/\n$/, ""), { readOnly: true });
    focusAnswer($("#dr-ans", body));
    bar.innerHTML = `<button class="primary go" id="dr-check">✓ Check</button><button class="ghost" id="dr-show">👁 Show answer</button>${nextBtn}`;
  } else {
    const gl = d.given ? d.given.split("\n").length - 1 : 0;
    body.innerHTML = `${d.argv ? `<div class="ac-runas">▶ Runs as: <code>python main.py ${esc(d.argv.join(" "))}</code></div>` : ""}${d.lab ? `<div class="ac-runas">🧪 A practice network is running on <code>127.0.0.1</code>.</div>` : ""}${d.given ? `<div class="label">Already set for you</div><div class="ac-ro ac-given" id="dr-given"></div>` : ""}<div class="label">Your code</div><div class="ac-ed" id="dr-ed"></div>
      ${d.solution ? `<details class="ac-sol" open><summary>👁 Model answer</summary><pre class="code">${esc(d.solution)}</pre></details>` : ""}`;
    if (d.given) await editor($("#dr-given", body), d.given.replace(/\n$/, ""), { readOnly: true, wrap: true });
    ed = await editor($("#dr-ed", body), d.code, {
      firstLine: gl + 1, extraNames: d.given || "", onRun: () => $("#dr-run", el).click(), onCheck: () => $("#dr-check", el).click(),
      onChange: () => { clearTimeout(draftTimer); draftTimer = setTimeout(() => { draftTimer = null; ac("drill_draft", { code: ed.getValue() }).catch(() => {}); }, 800); },
    });
    S.ed = ed;
    focusAnswer(ed);
    bar.innerHTML = `<button class="primary" id="dr-run">▶ Run</button><button class="primary go" id="dr-check">✓ Check</button>
      ${d.fmt !== "recall" ? `<button class="ghost" id="dr-hint" ${d.hints.length >= d.hints_total ? "disabled" : ""}>💡 Hint</button><button class="ghost" id="dr-show">👁 Show answer</button>` : ""}
      ${nextBtn}`;
    $("#dr-run", el).onclick = async () => { res.innerHTML = outputHtml(await ac("drill_run", { code: ed.getValue() })); };
  }
  $("#dr-check", el).onclick = async () => {
    const r = await ac("drill_check", d.fmt === "read" ? { answer: $("#dr-ans", el).value } : { code: ed.getValue() });
    if (r.passed) {
      res.innerHTML = `<div class="ac-ok">✅ ${r.clean ? "Clean rep!" : "Passed (not a clean rep - hints, the answer, or 3+ checks)."}</div>
        ${r.solution && d.fmt !== "read" ? `<details class="ac-sol"><summary>Compare with the model answer</summary><pre class="code">${esc(r.solution)}</pre></details>` : ""}`;
      if (r.drill_level) toast(r.drill_level.to > r.drill_level.from ? "Level up 🔁" : "Easing off", `Drill level: ${r.drill_level.name}`, r.drill_level.to > r.drill_level.from ? "good" : "warn");
      else if (r.xp) toast(r.clean ? "Clean rep ✅" : "Rep done", `+${r.xp} XP`, "good");
      await refreshHub(); drawCtx();
      const nb = $("#dr-next", el);
      nb.className = "primary"; nb.textContent = "Next rep ▶"; nb.focus();
    } else {
      res.innerHTML = `<div class="ac-no">${esc(r.why || "Not yet.")}</div>${diffHtml(r.diff)}${d.fmt === "read" || r.hidden_fail ? "" : outputHtml(r, "Your output")}`;
    }
  };
  $("#dr-hint", el)?.addEventListener("click", async () => {
    try { const r = await ac("drill_hint"); $("#dr-hints", el).innerHTML = hintsHtml(r.hints); } catch (e) { toast("Hint", e.message, "warn"); }
  });
  $("#dr-show", el)?.addEventListener("click", async () => {
    if (!(await confirmBox("Show the answer? This rep won't count as clean, and your drill level drops one step.", "Show it"))) return;
    await ac("drill_reveal"); drawDrill(el);
  });
  $("#dr-next", el).onclick = async () => {
    const cur = await ac("drill_view");
    if (!cur.drill.done && !(await confirmBox(d.fmt === "recall" ? "Skip this rep? Skipping a From memory rep moves your level back one step." : "Skip this rep? Your clean-in-a-row count resets.", "Skip"))) return;
    saveDraftNow();
    await ac("drill_next"); await refreshHub(); drawCtx(); drawDrill(el);
  };
}

// =================================================================== TEST-OUT
async function startQuiz(uid) {
  if (!(await confirmBox(`Take the test-out? It's 6 questions - mostly "what does this code print?" - with no hints. Get 5 right and the unit counts as done, so the next unit opens. You can take it as often as you like.`, "Start"))) return;
  saveDraftNow();
  try { await ac("quiz_start", { unit: uid }); } catch (e) { return toast("Test-out", e.message, "warn"); }
  await refreshHub();
  go("quiz");
}

async function drawQuiz(el) {
  const { quiz: q } = await ac("quiz_view");
  if (!q) { go("home"); return; }
  if (q.finished) {
    el.innerHTML = `<div class="pad ac-quiz"><h1>🎯 Unit ${q.unit.n} test-out: ${q.right}/${q.n}</h1>
      <div class="${q.passed ? "ac-ok" : "ac-no"}">${q.passed ? `Passed! Unit ${q.unit.n} counts as done, and the next unit is open. (The lessons and project stay available whenever you want them.)`
        : `You need ${q.need} of ${q.n}. Work through the lessons - or try again; every test-out has new questions.`}</div>
      ${q.answers.map((a, i) => `<div class="ac-qa ${a.ok ? "ok" : "no"}"><b>${a.ok ? "✅" : "❌"} Question ${i + 1}</b>
        ${a.q.code ? `<pre class="code">${esc(a.q.code)}</pre>` : `<div class="md">${md(a.q.prompt)}</div>`}
        <div class="small">Answer:</div><pre class="ac-out">${esc(a.right)}</pre>${a.why ? `<div class="ac-why small">${md(a.why)}</div>` : ""}</div>`).join("")}
      <div class="row end"><button class="ghost" id="qz-done">Done</button>${q.passed ? "" : `<button class="primary" id="qz-again">Try again</button>`}</div></div>`;
    $("#qz-done", el).onclick = async () => { await ac("leave"); await refreshHub(); go("home"); };
    $("#qz-again", el)?.addEventListener("click", async () => { await ac("quiz_start", { unit: q.unit.id }); await refreshHub(); drawQuiz(el); drawCtx(); });
    return;
  }
  const it = q.item;
  el.innerHTML = `<div class="pad ac-quiz"><div class="muted small">🎯 Unit ${q.unit.n} test-out · question ${q.i + 1} of ${q.n} · ${q.right} right so far · need ${q.need}</div>
    <div class="md ac-prompt">${md(it.prompt)}</div>
    ${it.type === "pick" ? `<div class="ac-ro" id="qz-code"></div>
      <div class="ac-opts ac-picks">${it.options.map((o, i) => `<label class="ac-opt"><input type="radio" name="qz" value="${i}"> <pre class="ac-out">${esc(o)}</pre></label>`).join("")}</div>`
      : `<div class="ac-opts">${it.options.map((o, i) => `<label class="ac-opt"><input type="radio" name="qz" value="${i}"> <span>${md(o).replace(/^<p>|<\/p>$/g, "")}</span></label>`).join("")}</div>`}
    <div class="row"><button class="primary" id="qz-go">Answer</button></div><div id="qz-res"></div></div>`;
  if (it.type === "pick") await editor($("#qz-code", el), it.code.replace(/\n$/, ""), { readOnly: true });
  $("#qz-go", el).onclick = async () => {
    const p = $("input[name=qz]:checked", el);
    if (!p) return toast("Pick an answer", "", "warn");
    const answer = +p.value;
    const r = await ac("quiz_answer", { answer });
    $("#qz-go", el).disabled = true;
    $("#qz-res", el).innerHTML = `<div class="${r.ok ? "ac-ok" : "ac-no"}">${r.ok ? "✅ Right" : "❌ Not quite"}</div>
      ${r.ok ? "" : `<div class="small">Answer:</div><pre class="ac-out">${esc(r.right)}</pre>`}${r.why ? `<div class="ac-why small">${md(r.why)}</div>` : ""}
      <div class="row"><button class="primary" id="qz-next">${r.finished ? "See the result" : "Next question ▶"}</button></div>`;
    if (r.xp) toast("Unit tested out 🎯", `+${r.xp} XP`, "good");
    $("#qz-next", el).onclick = async () => { await refreshHub(); drawCtx(); drawQuiz(el); };
  };
}

// =================================================================== CHEAT SHEET
async function drawRef(el) {
  const R = await ac("reference");
  el.innerHTML = `<div class="pad ac-ref"><h1>📋 Cheat sheet</h1><p class="muted">The key points of every lesson you've opened, in one place. It grows as you learn.</p>
    ${R.units.map((u) => `<div class="card"><h2>Unit ${u.n}: ${esc(u.title)}</h2>${u.lessons.map((l) => `<div class="ac-refl"><a href="#" data-les="${l.id}"><b>${l.id} ${esc(l.title)}</b></a>
      <ul>${l.key.map((k) => `<li>${esc(k)}</li>`).join("")}</ul></div>`).join("")}</div>`).join("") || `<p>Open your first lesson to start the cheat sheet.</p>`}</div>`;
  $$("[data-les]", el).forEach((a) => a.onclick = (e) => { e.preventDefault(); go("lesson", a.dataset.les); });
}
