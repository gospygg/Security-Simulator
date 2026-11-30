// Script Lab - the Workbench: the task, its files, hints, the code editor and the output checker.
import { $, $$, esc, toast, modal, closeModal, md, debounce, confirmBox, jump } from "/static/core.js";
import { S, lab, LANGS, CM_MODE, stars, nav } from "./ctx.js";
import { makeEditor } from "./editor.js";
import { sessionChanged, mentorAsk, startMission, startDrill, drawCtx } from "./app.js";

const W = { el: null, tab: "task", out: "output", last: null, submit: null, busy: false, fileSel: null };
const saveDraft = debounce(() => { if (S.jobKey && S.editor && S.job && S.job.type !== "quiz") lab("draft", { key: S.jobKey, code: S.editor.getValue() }).catch(() => {}); }, 900);

export function unmount() { leavePage(); }
export function leavePage() {
  if (S.editor && S.job && S.job.type !== "quiz") lab("draft", { key: S.jobKey, code: S.editor.getValue() }).catch(() => {});
  S.editor = null;
}

export async function draw(el, arg) {
  W.el = el;
  await sessionChangedLocal();
  const jobs = S.sess.jobs;
  if (arg?.key) S.jobKey = arg.key;
  if (!jobs.some((j) => j.key === S.jobKey)) S.jobKey = (jobs.find((j) => !j.done) || jobs[jobs.length - 1]).key;
  el.innerHTML = `<div class="wb"><div class="wb-side" id="wb-side"></div><div class="wb-main" id="wb-main"></div></div>`;
  drawSide();
  await openJob(S.jobKey);
}

async function sessionChangedLocal() { S.sess = await lab("session"); }

// ------------------------------------------------------------------ left: session + task panel
function drawSide() {
  const box = $("#wb-side", W.el);
  const sv = S.sess, s = sv.session;
  let head = "";
  if (s.kind === "story") {
    const m = sv.mission;
    head = `<div class="ws-head"><div class="muted small">Chapter ${m.chapter} · Mission ${m.id}</div><h2>${esc(m.title)}</h2>
      <details class="ws-brief"><summary>💬 ${esc(m.who)}</summary><p>${esc(m.brief)}</p></details></div>`;
  } else if (s.kind === "free") {
    const f = sv.free;
    head = `<div class="ws-head"><h2>🌐 Free Roam</h2><div class="kpis small"><div class="kpi"><b>${f.rating}</b><span>${esc(f.level)}</span></div>
      <div class="kpi"><b>${f.streak}</b><span>Streak</span></div><div class="kpi"><b>${f.solved}</b><span>Solved</span></div></div>
      <div class="muted small">Clean solves raise your level; hints and skips lower it a little. Take your time.</div></div>`;
  } else if (s.kind === "drill") {
    const d = sv.drill;
    head = `<div class="ws-head"><div class="muted small">Drill · Mission ${esc(d.mission)}</div><h2>🔁 ${esc(d.title)}</h2>
      <div class="drill-steps">${d.levels.map((n, i) => `<span class="${i < d.level ? "past" : i === d.level ? "now" : ""}" title="${esc(n)}">${i}</span>`).join("")}</div>
      <div class="kpis small"><div class="kpi"><b>${esc(d.level_name)}</b><span>Drill level</span></div><div class="kpi"><b>${d.streak}/2</b><span>Clean in a row</span></div>
        <div class="kpi"><b>${d.reps}</b><span>Reps</span></div></div>
      <div class="muted small">Practicing: ${d.tasks.map(esc).join(" · ")}. New data and numbers every rep.</div>
      ${d.learn.length ? `<div class="muted small">Lessons: ${d.learn.map((l) => `<a href="#" data-les="${esc(l.id)}">${esc(l.title)}</a>`).join(", ")}</div>` : ""}</div>`;
  } else if (s.kind === "challenge") {
    head = `<div class="ws-head"><h2>⏱ ${esc(sv.challenge.tier_name)}</h2><div class="muted small">${LANGS[sv.challenge.lang]} · no hints · finish every task for a time bonus</div></div>`;
  } else {
    head = `<div class="ws-head"><h2>🧭 Practice task</h2><div class="muted small">One task from Learn ▸ Task guides, just to try it - hints and answers are free here and nothing is graded.${sv.paused ? ` Your mission is paused: <b>↩ Back to the mission</b> returns to it.` : ""}</div></div>`;
  }
  const visible = s.kind === "free" || s.kind === "drill" ? sv.jobs.slice(-6) : sv.jobs;
  const list = `<div class="ws-jobs">${visible.map((j, i) => `<button class="ws-job ${j.key === S.jobKey ? "on" : ""} ${j.done ? "done" : ""}" data-k="${j.key}">
      <span class="wj-i">${j.done ? "✅" : j.type === "quiz" ? "❓" : j.type === "fix" ? "🔧" : "✍️"}</span>
      <span class="wj-t">${j.type === "quiz" ? "Quick question" : esc(j.title)}${j.level ? ` <span class="lv">L${j.level}</span>` : ""}</span>
      <span class="wj-s">${j.done && j.score != null ? j.score : ""}</span></button>`).join("")}</div>`;
  let foot = "";
  if (s.kind === "story") foot = `<button class="primary wide" id="ws-finish" ${sv.mission.complete ? "" : "disabled"}>🏁 Finish mission</button>
    <button class="wide ghost" id="ws-practice" title="Pauses this mission - you come back to it exactly where you left off">🔁 Drill these skills</button>`;
  if (s.kind === "drill") {
    const cur = sv.jobs[sv.jobs.length - 1];
    foot = `<button class="${cur.done ? "primary" : ""} wide" id="ws-dnext">${cur.done ? "Next rep ▶" : "Skip this rep ▶"}</button>
      ${sv.paused ? `<button class="wide ghost" id="ws-dback">↩ Back to the mission</button>` : ""}`;
  }
  if (s.kind === "practice" && sv.paused) foot = `<button class="wide primary" id="ws-dback">↩ Back to the mission</button>`;
  if (s.kind === "free") {
    const cur = sv.jobs[sv.jobs.length - 1];
    foot = `<button class="${cur.done ? "primary" : ""} wide" id="ws-next">${cur.done ? "Next task ▶" : "Skip this task ▶"}</button>`;
  }
  if (s.kind === "challenge") foot = `<button class="wide" id="ws-chfin">Finish the run</button>`;
  else foot += `<button class="wide ghost" id="ws-academy" title="Open the Python Academy lesson that teaches this - a button there brings you straight back here">🐍 Learn this in Python Academy</button>`;
  box.innerHTML = head + list + `<div class="ws-foot">${foot}</div><div class="ws-panel" id="ws-panel"></div>`;
  $$(".ws-job", box).forEach((b) => b.onclick = () => openJob(b.dataset.k));
  $("#ws-finish", box)?.addEventListener("click", finishMission);
  $("#ws-next", box)?.addEventListener("click", nextFree);
  $("#ws-dnext", box)?.addEventListener("click", nextRep);
  $("#ws-dback", box)?.addEventListener("click", () => $("#ctx-leave", S.root)?.click());
  $("#ws-practice", box)?.addEventListener("click", () => startDrill(s.ref));
  $$("[data-les]", box).forEach((a) => a.onclick = (e) => { e.preventDefault(); nav("course", { id: a.dataset.les }); });
  $("#ws-chfin", box)?.addEventListener("click", () => $("#ctx-leave", S.root)?.click());
  $("#ws-academy", box)?.addEventListener("click", toAcademy);
}

// 🐍 the lesson(s) behind the selected task, in Python Academy. Only "which lesson" and "where to come back to" travel.
function toAcademy() {
  const les = S.job?.academy || [];
  if (!les.length) { toast("No lesson for this one", "Pick a task in the list first.", "warn"); return; }
  const s = S.sess.session;
  const where = s.kind === "story" ? `Mission ${s.ref}` : s.kind === "drill" ? "your drill" : s.kind === "free" ? "Free Roam" : "the practice task";
  const go = (id) => {
    closeModal();
    jump("academy", { lesson: id, back: { mode: "script", label: `↩ Back to Script Lab · ${where}`, handoff: { job: S.jobKey } } });
  };
  const task = S.job.type === "quiz" ? "this mission" : `“${S.job.title}”`;
  const b = modal(`<div class="cf"><h2>🐍 Learn this in Python Academy</h2>
    <p class="muted">The lessons that teach the Python behind ${esc(task)}. Your work here is kept: <b>↩ Back to Script Lab</b> at the top of the Academy brings you straight back.</p>
    ${S.job.lang && S.job.lang !== "python" ? `<p class="small muted">You're working in ${esc(LANGS[S.job.lang] || S.job.lang)}. The idea is the same; the lessons teach it in Python.</p>` : ""}
    <div class="acl">${les.map((l, i) => `<button class="${i === 0 ? "primary" : "ghost"} acl-it" data-l="${esc(l.id)}"><b>${esc(l.id)}</b> ${esc(l.title)}${i === 0 ? ` <span class="small">· main lesson</span>` : ""}</button>`).join("")}</div>
    <div class="row end"><button class="ghost" id="acl-x">Cancel</button></div></div>`);
  $$(".acl-it", b || document).forEach((x) => x.onclick = () => go(x.dataset.l));
  $("#acl-x").onclick = closeModal;
}

async function openJob(key) {
  if (S.editor && S.job && S.job.type !== "quiz" && S.jobKey !== key) await lab("draft", { key: S.jobKey, code: S.editor.getValue() }).catch(() => {});
  S.jobKey = key;
  S.job = await lab("job", { key });
  W.last = null;
  W.submit = null;
  W.fileSel = null;
  $$(".ws-job", W.el).forEach((b) => b.classList.toggle("on", b.dataset.k === key));
  drawPanel();
  await drawMain();
}

function drawPanel() {
  const box = $("#ws-panel", W.el);
  const j = S.job;
  if (j.type === "quiz") {
    box.innerHTML = `<div class="wp-body"><p class="muted">Answer on the right. No penalty for thinking it through - each wrong answer costs a little.</p></div>`;
    return;
  }
  const tabs = [["task", "📄 Task"], ["files", `📁 Files (${Object.keys(j.files).length})`], ["hints", `💡 Hints ${j.hints_shown.length}/${j.hints_total}`]];
  box.innerHTML = `<div class="wp-tabs">${tabs.map(([k, l]) => `<button class="${W.tab === k ? "on" : ""}" data-t="${k}">${l}</button>`).join("")}</div><div class="wp-body" id="wp-body"></div>`;
  $$(".wp-tabs button", box).forEach((b) => b.onclick = () => { W.tab = b.dataset.t; drawPanel(); });
  const body = $("#wp-body", box);
  const t = j.task;
  if (W.tab === "task") {
    body.innerHTML = `<h3>${esc(j.title)}</h3><div class="row wrap tags"><span class="tag">Level ${t.level}</span><span class="tag">${esc(t.topic)}</span>${t.skills.map((x) => `<span class="tag ghost">${esc(x)}</span>`).join("")}</div>
      ${j.fmt ? fmtNote(j) : ""}
      ${j.type === "fix" ? `<div class="fixnote">🔧 <b>Fix the bug.</b> The script in the editor (${LANGS[j.lang]}) is supposed to do the task below but gives the wrong answer. Run it, compare with the expected output, find the mistake and fix it.</div>` : ""}
      <pre class="prompt">${esc(t.prompt)}</pre>
      ${t.why ? `<div class="why">💼 ${esc(t.why)}</div>` : ""}
      ${j.args ? `<div class="small">Command-line arguments for the sample: <code>${esc(j.args.join(" "))}</code> (hidden tests use different ones)</div>` : ""}
      <div class="label">Expected output for the sample files</div><pre class="out exp">${esc(j.expected) || "(nothing - an empty result)"}</pre>
      <div class="muted small">Run checks your script against the sample. Submit also runs 3 hidden tests with different data, so the script must really work - not just print the sample's answer.</div>`;
  } else if (W.tab === "files") {
    const names = Object.keys(j.files);
    W.fileSel = W.fileSel && names.includes(W.fileSel) ? W.fileSel : names[0];
    body.innerHTML = `<div class="ftabs">${names.map((n) => `<button class="mini ${n === W.fileSel ? "on" : ""}" data-f="${esc(n)}">${esc(n)}</button>`).join("")}</div>
      <div class="muted small">These files are in the folder your script runs in. Open them by name, e.g. <code>${esc(W.fileSel)}</code>.</div>
      <pre class="filev">${numbered(j.files[W.fileSel].text)}</pre>`;
    $$("[data-f]", body).forEach((b) => b.onclick = () => { W.fileSel = b.dataset.f; drawPanel(); });
  } else {
    const allowed = j.hints_allowed;
    body.innerHTML = `${!allowed ? `<p class="muted">${j.fmt === "recall" ? "No hints on a From memory rep - that's the point. Skip if you're stuck; the next reps go back to guided formats." : "No hints in a Challenge. After the run, Learn ▸ Task guides has every walkthrough."}</p>` : ""}
      ${j.hints_shown.length ? `<ol class="steps">${j.hints_shown.map((h, i) => `<li><div>${esc(h.say)}</div>${h.code ? `<pre class="code">${esc(h.code)}</pre>
        <div class="row"><button class="mini" data-copy="${i}">Put this in the editor</button><span class="muted small">${i < j.hints_total - 1 ? "Run it to see what this step prints." : "This is a complete answer."}</span></div>` : ""}</li>`).join("")}</ol>`
        : allowed ? `<p class="muted">Stuck? Each hint shows the next small step - the code so far plus why. ${S.sess.session.kind === "practice" ? "" : S.sess.session.kind === "drill" ? "Using one means this rep doesn't count as clean." : "Each one costs 10 points (max 50)."}</p>` : ""}
      ${allowed && j.hints_shown.length < j.hints_total ? `<button class="primary" id="wp-hint">💡 Show step ${j.hints_shown.length + 1} of ${j.hints_total}</button>` : ""}
      ${allowed ? `<button class="mini ghost" id="wp-ask">🧑‍🏫 Ask Devi instead</button>` : ""}`;
    $("#wp-hint", body)?.addEventListener("click", hint);
    $("#wp-ask", body)?.addEventListener("click", () => mentorAsk("I'm stuck on this task. What should my next small step be? Don't give me the full answer yet."));
    $$("[data-copy]", body).forEach((b) => b.onclick = () => { S.editor.setValue(j.hints_shown[+b.dataset.copy].code); S.editor.focus(); });
  }
}

function fmtNote(j) {
  const n = {
    example: `📘 <b>Worked example.</b> Below is a solved version of this same job with different numbers. Read it step by step, then write yours in the editor - try it without copying.`,
    gap: `🧩 <b>Fill the gaps.</b> The editor holds the answer with its key part blanked out (<code>___</code>). Put back what belongs there.`,
    fix: ``,
    write: `✍️ <b>Write it.</b> Blank editor. Hints are there if you need them (they just don't count as a clean rep).`,
    recall: `🧠 <b>From memory.</b> Blank editor, no hints, no answer. Stuck? Skip - your next reps go back to a guided format.`,
  }[j.fmt];
  const ex = j.example;
  return `${n ? `<div class="fixnote">${n}</div>` : ""}${ex ? `<details class="drill-ex" open><summary>📘 Worked example${ex.same ? "" : " (different numbers)"}</summary>
    <pre class="prompt small">${esc(ex.prompt)}</pre><ol class="steps small">${ex.steps.map((x) => `<li>${esc(x)}</li>`).join("")}</ol><pre class="code">${esc(ex.code)}</pre></details>` : ""}`;
}

const numbered = (t) => esc(t).split("\n").map((l, i) => `<span class="ln">${i + 1}</span>${l}`).join("\n");

// ------------------------------------------------------------------ right: editor + output (or the quiz)
async function drawMain() {
  const box = $("#wb-main", W.el);
  const j = S.job;
  S.editor = null;
  if (j.type === "quiz") {
    box.innerHTML = `<div class="quiz"><h2>❓ ${esc(j.text)}</h2>
      ${j.done ? `<div class="good-note">✅ Correct${j.answered ? "" : ""}</div><div class="why">${esc(j.explain || "")}</div>`
        : j.options ? `<div class="opts">${j.options.map(([k, v]) => `<button class="opt" data-a="${esc(k)}"><b>${esc(k)}</b> ${esc(v)}</button>`).join("")}</div>`
        : `<div class="row"><input id="qz-a" placeholder="Your answer" style="width:260px"><button class="primary" id="qz-go">Check</button></div>`}
      <div id="qz-fb"></div></div>`;
    $$(".opt", box).forEach((b) => b.onclick = () => answer(b.dataset.a));
    $("#qz-go", box)?.addEventListener("click", () => answer($("#qz-a", box).value));
    $("#qz-a", box)?.addEventListener("keydown", (e) => { if (e.key === "Enter") answer(e.target.value); });
    return;
  }
  const kaliOk = { python: "kali_py", bash: "kali", powershell: "kali_ps" };
  const T = j.tools;
  box.innerHTML = `<div class="ed-bar">
      <select id="ed-lang" ${j.locked_lang ? "disabled title='Fix it in the language it was written in'" : ""}>${Object.entries(LANGS).map(([k, v]) => `<option value="${k}" ${k === j.lang ? "selected" : ""} ${T[k].ok ? "" : "disabled"}>${v}${T[k].ok ? "" : " (not found)"}</option>`).join("")}</select>
      <label class="check inline small" title="${esc(T[kaliOk[j.lang]].why || "Run on your Kali VM over SSH")}"><input type="checkbox" id="ed-kali" ${S.kali && T[kaliOk[j.lang]].ok ? "checked" : ""} ${T[kaliOk[j.lang]].ok ? "" : "disabled"}> Run on Kali</label>
      <span class="grow"></span>
      ${j.done ? `<span class="tag ok">✅ Solved${j.score != null ? " · " + j.score : ""}</span>` : ""}
      <button id="ed-run" title="Ctrl+Enter">▶ Run</button>
      <button class="primary" id="ed-submit" ${j.done ? "disabled" : ""} title="Ctrl+Shift+Enter">✔ Submit</button>
      <button class="mini ghost" id="ed-more" title="More">⋯</button></div>
    <div class="ed-wrap" id="ed-wrap"></div>
    <div class="out-panel" id="out-panel"></div>`;
  S.editor = await makeEditor($("#ed-wrap", box), { value: j.code, mode: CM_MODE[j.lang], onRun: run, onSubmit: submit, onChange: saveDraft });
  $("#ed-lang", box).onchange = async (e) => {
    S.job = await lab("lang", { key: j.key, lang: e.target.value, code: S.editor.getValue() });
    drawPanel();
    drawMain();
  };
  $("#ed-kali", box).onchange = (e) => { S.kali = e.target.checked; localStorage.setItem("lab.kali", S.kali ? "1" : "0"); };
  $("#ed-run", box).onclick = run;
  $("#ed-submit", box).onclick = submit;
  $("#ed-more", box).onclick = moreMenu;
  drawOut();
}

function moreMenu() {
  const j = S.job;
  const free = S.sess.session.kind !== "challenge";
  const b = modal(`<h3>More</h3><div class="col-btns">
    <button id="mm-reset">↺ Reset the editor to the starting code</button>
    <button id="mm-explain">🧑‍🏫 Ask Devi to explain my code</button>
    ${free && !j.revealed && j.fmt !== "recall" ? `<button id="mm-reveal" class="danger">🏳 Show me the full answer${S.sess.session.kind === "free" ? " (lowers your level a little)" : S.sess.session.kind === "story" ? " (score capped at 30)" : S.sess.session.kind === "drill" ? " (drill level drops one step)" : ""}</button>` : ""}
    ${j.revealed && j.solution ? `<button id="mm-sol">📄 Put the answer in the editor</button>` : ""}
    <button id="mm-guide">🧭 Open this task's full guide (Learn)</button></div>`);
  $("#mm-reset", b).onclick = async () => {
    closeModal();
    const cur = S.editor.getValue();
    S.editor.setValue("");
    await lab("draft", { key: j.key, code: "" });
    S.job = await lab("job", { key: j.key });
    S.editor.setValue(S.job.code);
    toast("Reset", "Editor reset. (Your previous code was:\n" + cur.split("\n").length + " lines - undo with Ctrl+Z.)");
  };
  $("#mm-explain", b).onclick = () => { closeModal(); mentorAsk("Explain my code line by line, and tell me if anything in it looks wrong for this task."); };
  $("#mm-reveal", b)?.addEventListener("click", async () => {
    closeModal();
    S.job = await lab("reveal", { key: j.key });
    W.tab = "hints";
    drawPanel();
  });
  $("#mm-sol", b)?.addEventListener("click", () => { closeModal(); S.editor.setValue(j.solution); });
  $("#mm-guide", b).onclick = () => { closeModal(); nav("guides", { tid: j.task.id, lang: j.lang }); };
}

// ------------------------------------------------------------------ output panel
function drawOut() {
  const box = $("#out-panel", W.el);
  if (!box) return;
  const r = W.last, sub = W.submit;
  if (!r && !sub) {
    box.innerHTML = `<div class="out-empty muted">Press <b>▶ Run</b> (Ctrl+Enter) to run your script on the sample files. Output and a comparison with the expected output appear here.</div>`;
    return;
  }
  const tabs = [["output", "Output"], ["compare", "Compare"], ["errors", `Errors${r && r.stderr?.trim() ? " ●" : ""}`]];
  if (sub) tabs.unshift(["tests", `Tests${sub.passed ? " ✅" : " ✖"}`]);
  if (!tabs.some(([k]) => k === W.out)) W.out = tabs[0][0];
  const status = r ? (r.missing ? `<span class="bad">✖ ${esc(r.stderr)}</span>` : r.timed_out ? `<span class="bad">⏱ Timed out - an endless loop, or waiting for input?</span>`
    : r.passed ? `<span class="good">✔ Output matches the expected output</span>` : `<span class="warn">✖ Doesn't match yet${r.first_diff ? ` - first difference on line ${r.first_diff}` : ""}</span>`) : "";
  box.innerHTML = `<div class="out-tabs">${tabs.map(([k, l]) => `<button class="${W.out === k ? "on" : ""}" data-o="${k}">${l}</button>`).join("")}<span class="grow"></span>
    <span class="small">${status}</span>${r?.seconds != null ? `<span class="muted small">${r.seconds}s${r.exit_code != null ? ` · exit ${r.exit_code}` : ""}</span>` : ""}</div><div class="out-body" id="out-body"></div>`;
  $$("[data-o]", box).forEach((b) => b.onclick = () => { W.out = b.dataset.o; drawOut(); });
  const body = $("#out-body", box);
  if (W.out === "tests") {
    body.innerHTML = `${sub.passed ? `<div class="good-note">✅ All tests passed${sub.score != null ? ` · score ${sub.score}` : ""}${sub.rating ? ` · Free Roam level ${sub.rating.rating} (+${sub.rating.change})` : ""}${sub.xp ? ` · +${sub.xp} XP` : ""}</div>` : ""}
      <table class="tbl small">${sub.results.map((t) => `<tr><td>${t.passed ? "✅" : "✖"}</td><td>${esc(t.name)}</td><td>${t.passed ? "passed" : `failed${t.first_diff ? " at line " + t.first_diff : ""}`}</td></tr>`).join("")}</table>
      ${sub.results.some((t) => !t.passed) ? failDetail(sub.results.find((t) => !t.passed)) : ""}`;
  } else if (W.out === "output") {
    body.innerHTML = `<pre class="out">${r?.stdout ? esc(r.stdout) : `<span class="muted">(no output)</span>`}</pre>`;
  } else if (W.out === "compare") {
    body.innerHTML = compare(r?.stdout || "", r?.expected ?? S.job.expected);
  } else {
    body.innerHTML = r?.stderr?.trim() ? `<pre class="out err">${esc(r.stderr)}</pre><button class="mini" id="ob-ask">🧑‍🏫 What does this error mean?</button>` : `<p class="muted">No errors.</p>`;
    $("#ob-ask", body)?.addEventListener("click", () => mentorAsk("What does this error mean and how do I fix it?\n\n" + r.stderr.slice(-1500)));
  }
}

function failDetail(t) {
  return `<div class="label">${esc(t.name)} - what went wrong</div>${t.name !== "sample" ? `<p class="small muted">A hidden test uses different data. If the sample passes but this fails, your script probably depends on something specific to the sample.</p>` : ""}
    ${t.stderr?.trim() ? `<pre class="out err">${esc(t.stderr)}</pre>` : ""}${compare(t.stdout, t.expected)}
    ${t.files ? `<details><summary class="small">Show this test's files</summary>${Object.entries(t.files).map(([n, f]) => `<div class="label">${esc(n)}</div><pre class="filev small">${esc(f.text)}</pre>`).join("")}</details>` : ""}`;
}

function compare(got, exp) {
  const norm = (s) => s.replace(/\r\n?/g, "\n").split("\n").map((l) => l.replace(/\s+$/, ""));
  const a = norm(got), b = norm(exp);
  while (a.length && a[a.length - 1] === "") a.pop();
  while (b.length && b[b.length - 1] === "") b.pop();
  const n = Math.max(a.length, b.length);
  let rows = "";
  for (let i = 0; i < Math.min(n, 400); i++) {
    const same = a[i] === b[i];
    rows += `<tr class="${same ? "" : "diff"}"><td class="ln">${i + 1}</td><td>${a[i] === undefined ? `<span class="muted">(missing)</span>` : esc(a[i]) || "&nbsp;"}</td><td>${b[i] === undefined ? `<span class="muted">(extra line)</span>` : esc(b[i]) || "&nbsp;"}</td></tr>`;
  }
  return `<table class="cmp"><tr><th></th><th>Your output</th><th>Expected</th></tr>${rows}</table>${n > 400 ? `<div class="muted small">Showing the first 400 lines.</div>` : ""}`;
}

// ------------------------------------------------------------------ actions
async function run() {
  if (W.busy || !S.editor) return;
  W.busy = true;
  const btn = $("#ed-run", W.el);
  btn.disabled = true; btn.textContent = "Running…";
  try {
    W.last = await lab("run", { key: S.jobKey, code: S.editor.getValue(), kali: S.kali && !$("#ed-kali", W.el)?.disabled });
    W.submit = null;
    W.out = W.last.stderr?.trim() && !W.last.stdout?.trim() ? "errors" : W.last.passed ? "output" : "compare";
    drawOut();
  } catch (e) { toast("Run", e.message, "bad"); }
  finally { W.busy = false; if (btn.isConnected) { btn.disabled = false; btn.textContent = "▶ Run"; } }
}

async function submit() {
  if (W.busy || !S.editor || S.job.done) return;
  W.busy = true;
  const btn = $("#ed-submit", W.el);
  btn.disabled = true; btn.textContent = "Testing…";
  try {
    const r = await lab("submit", { key: S.jobKey, code: S.editor.getValue(), kali: S.kali && !$("#ed-kali", W.el)?.disabled });
    if (r.missing) { toast("Submit", r.stderr, "bad"); return; }
    W.submit = r;
    const first = r.results[0];
    W.last = { ...first, passed: first.passed, stdout: first.stdout, stderr: first.stderr, expected: first.expected, first_diff: first.first_diff };
    W.out = "tests";
    drawOut();
    if (r.passed) {
      toast("Passed ✅", `All 4 tests passed${r.score != null ? ` - score ${r.score}` : ""}.`, "good");
      await afterPass(r);
    } else {
      toast("Not yet", `${r.results.find((t) => !t.passed).name} failed - see Tests below.`, "warn");
    }
  } catch (e) { toast("Submit", e.message, "bad"); }
  finally { W.busy = false; if (btn.isConnected && !S.job.done) { btn.disabled = false; btn.textContent = "✔ Submit"; } }
}

async function afterPass(r) {
  await sessionChangedLocal();
  drawCtx();
  S.job = await lab("job", { key: S.jobKey });
  const keep = { last: W.last, submit: W.submit, out: W.out };
  drawSide();
  drawPanel();
  await drawMain();
  Object.assign(W, keep);
  drawOut();
  const s = S.sess.session;
  if (s.kind === "drill") {
    if (r.drill_level) toast(r.drill_level.to > r.drill_level.from ? "Level up 🔁" : "Easing off", `Drill level: ${r.drill_level.name}`, r.drill_level.to > r.drill_level.from ? "good" : "warn");
    else toast(r.clean ? "Clean rep ✅" : "Rep done", r.clean ? `${S.sess.drill.streak}/2 clean in a row${S.sess.drill.level >= 5 ? "" : " toward the next step"}.` : "Not a clean rep (hints, the answer, or 3+ submits) - the next one can be.", r.clean ? "good" : "");
    setTimeout(() => $("#ws-dnext", W.el)?.focus(), 100);
    return;
  }
  if (s.kind === "story" && r.mission_complete) toast("Mission objectives done", "Press 🏁 Finish mission when you're ready.", "good");
  else if (s.kind === "story" || s.kind === "challenge") {
    const nxt = S.sess.jobs.find((j) => !j.done);
    if (nxt) setTimeout(() => toast("Next", "Opening the next objective…"), 300), setTimeout(() => openJob(nxt.key), 1600);
    else if (s.kind === "challenge") { const res = await lab("challenge_finish"); await sessionChanged(); challengeResult(res.result); nav("home"); }
  }
}

async function hint() {
  S.job = await lab("hint", { key: S.jobKey });
  drawPanel();
}

async function answer(a) {
  if (!String(a).trim()) return;
  const r = await lab("quiz", { key: S.jobKey, answer: a });
  const fb = $("#qz-fb", W.el);
  if (r.correct) {
    toast("Correct ✅", "", "good");
    await sessionChangedLocal();
    drawSide();
    S.job = await lab("job", { key: S.jobKey });
    drawMain();
    const nxt = S.sess.jobs.find((j) => !j.done);
    if (nxt) setTimeout(() => openJob(nxt.key), 1800);
  } else {
    fb.innerHTML = `<div class="warnbox">Not quite - try again.${r.explain ? `<div class="why">${esc(r.explain)}</div>` : ""}</div>`;
  }
}

async function nextFree() {
  const cur = S.sess.jobs[S.sess.jobs.length - 1];
  if (!cur.done && !(await confirmBox("Skip this task? Your level drops a tiny bit.", "Skip"))) return;
  if (S.editor) await lab("draft", { key: S.jobKey, code: S.editor.getValue() }).catch(() => {});
  S.sess = await lab("free_next");
  drawCtx();
  S.jobKey = S.sess.jobs[S.sess.jobs.length - 1].key;
  drawSide();
  await openJob(S.jobKey);
}

async function nextRep() {
  const cur = S.sess.jobs[S.sess.jobs.length - 1];
  if (!cur.done && !(await confirmBox(cur.fmt === "recall" ? "Skip this rep? From-memory skips move your drill level back one step." : "Skip this rep? Your clean-in-a-row count resets.", "Skip"))) return;
  if (S.editor) await lab("draft", { key: S.jobKey, code: S.editor.getValue() }).catch(() => {});
  S.sess = await lab("drill_next");
  drawCtx();
  S.jobKey = S.sess.jobs[S.sess.jobs.length - 1].key;
  W.tab = "task";
  drawSide();
  await openJob(S.jobKey);
}

async function finishMission() {
  const r = await lab("story_finish");
  await sessionChanged();
  nav("home");
  const b = modal(`<div class="debrief"><div class="stars">${stars(r.stars)}</div><h2>Mission complete: ${esc(r.title)}</h2>
    <div class="kpis small"><div class="kpi"><b>${r.score}</b><span>Score</span></div><div class="kpi"><b>+${r.xp}</b><span>XP${r.first ? "" : " (replay)"}</span></div></div>
    <div class="label">💬 ${esc(r.who)}</div><p>${esc(r.debrief)}</p>${r.chapter_done ? `<div class="good-note">📘 Chapter complete!</div>` : ""}
    <div class="row end"><button class="ghost" id="db-home">Lab Home</button>${r.next ? `<button class="primary" id="db-next">Next mission ▶</button>` : ""}</div></div>`);
  $("#db-home", b).onclick = closeModal;
  if (r.next) $("#db-next", b).onclick = () => { closeModal(); startMission(r.next); };
}

export function challengeResult(R) {
  const b = modal(`<div class="debrief"><div class="bigrade g-${R.grade}">${R.grade}<small> ${R.score}/100</small></div><h2>${esc(R.tier_name)} - run complete</h2>
    <div class="muted">${R.rows.filter((x) => x.done).length}/${R.rows.length} solved${R.time_left ? ` · ${Math.floor(R.time_left / 60)}:${String(R.time_left % 60).padStart(2, "0")} to spare` : ""} · +${R.xp} XP</div>
    ${R.grade === "A" || R.grade === "B" ? `<div class="good-note">${R.unlocked > R.tier ? "🔓 Next tier unlocked!" : "Great run."}</div>` : `<div class="muted">Get a B (80+) to unlock the next tier.</div>`}
    <table class="tbl">${R.rows.map((x) => `<tr><td>${x.done ? "✅" : "✖"}</td><td>${esc(x.title)}</td><td>${x.score}</td><td class="muted small">${x.attempts} submit${x.attempts === 1 ? "" : "s"}</td></tr>`).join("")}</table>
    <p class="small muted">Learn ▸ Task guides has the step-by-step walkthrough for every task here.</p>
    <div class="row end"><button class="primary" id="cr-ok">OK</button></div></div>`, { wide: true });
  $("#cr-ok", b).onclick = closeModal;
}
