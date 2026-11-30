// Script Lab - Learn (Course, Task guides, Cheat sheet) and the Playground.
import { $, $$, esc, toast, md, confirmBox } from "/static/core.js";
import { S, lab, LANGS, EXT, CM_MODE } from "./ctx.js";
import { makeEditor } from "./editor.js";
import { sessionChanged, mentorAsk, go } from "./app.js";

const L = { lesson: null, lang: null, guide: null };
const curLang = () => L.lang || S.hub?.lang || "python";
const langTabs = (cur, attr = "data-l") => `<div class="lang-tabs">${Object.entries(LANGS).map(([k, v]) => `<button class="${k === cur ? "on" : ""}" ${attr}="${k}">${v}</button>`).join("")}</div>`;

function outBox(r) {
  if (!r) return "";
  return `${r.stdout ? `<pre class="out">${esc(r.stdout)}</pre>` : `<div class="muted small">(no output)</div>`}${r.stderr?.trim() ? `<pre class="out err">${esc(r.stderr)}</pre>` : ""}
    <div class="muted small">${r.timed_out ? "Timed out. " : ""}${r.seconds != null ? r.seconds + "s" : ""}${r.exit_code != null ? " · exit " + r.exit_code : ""}</div>`;
}

// ============================================================ Course
export async function course(el, arg) {
  const c = await lab("learn_course");
  if (arg?.id) L.lesson = arg.id;
  L.lesson = L.lesson || c.lessons[0].id;
  el.innerHTML = `<div class="lrn"><div class="lrn-side"><h2>🎓 Course</h2><p class="muted small">Same lessons in all three languages. Read, run the example, change it, run again.</p>
      ${c.lessons.map((l, i) => `<div class="li ${l.id === L.lesson ? "on" : ""}" data-id="${l.id}">${i + 1}. ${esc(l.title)}</div>`).join("")}</div>
    <div class="lrn-main" id="lr-main"></div></div>`;
  $$(".li", el).forEach((x) => x.onclick = () => { L.lesson = x.dataset.id; course(el); });
  const les = await lab("learn_lesson", { id: L.lesson });
  const idx = c.lessons.findIndex((x) => x.id === L.lesson);
  const lang = curLang();
  const main = $("#lr-main", el);
  const fname = Object.keys(les.files)[0];
  main.innerHTML = `<div class="pad lesson"><div class="muted">Lesson ${idx + 1} of ${c.lessons.length}</div><h1>${esc(les.title)}</h1><div class="why">${esc(les.why)}</div>
    ${langTabs(lang)}<div class="md">${md(les.langs[lang].text)}</div>
    <div class="label">Try it - edit the code and press Run</div><div class="ex-ed" id="ex-ed"></div>
    <div class="row"><button class="primary" id="ex-run">▶ Run</button><button class="mini ghost" id="ex-reset">Reset example</button>
      <button class="mini ghost" id="ex-ask">🧑‍🏫 Explain this example</button><span class="muted small">Runs in a folder with: ${esc(les.sample_desc)}</span></div>
    <div id="ex-out"></div>
    <details class="sample"><summary class="small">Look at the sample file (${esc(fname)})</summary><pre class="filev small">${esc(les.files[fname].text.slice(0, 6000))}</pre></details>
    <div class="row lrn-nav">${idx > 0 ? `<button data-go="${c.lessons[idx - 1].id}">← ${esc(c.lessons[idx - 1].title)}</button>` : ""}<span class="grow"></span>
      ${idx < c.lessons.length - 1 ? `<button class="primary" data-go="${c.lessons[idx + 1].id}">${esc(c.lessons[idx + 1].title)} →</button>` : ""}</div></div>`;
  $$("[data-l]", main).forEach((b) => b.onclick = () => { L.lang = b.dataset.l; course(el); });
  $$("[data-go]", main).forEach((b) => b.onclick = () => { L.lesson = b.dataset.go; course(el); });
  const ed = await makeEditor($("#ex-ed", main), { value: les.langs[lang].code, mode: CM_MODE[lang], onRun: () => $("#ex-run", main).click() });
  $("#ex-run", main).onclick = async () => {
    $("#ex-out", main).innerHTML = `<span class="muted">Running…</span>`;
    try { $("#ex-out", main).innerHTML = outBox(await lab("run_snippet", { lang, code: ed.getValue(), sample: les.sample })); }
    catch (e) { $("#ex-out", main).innerHTML = `<span class="bad">${esc(e.message)}</span>`; }
  };
  $("#ex-reset", main).onclick = () => ed.setValue(les.langs[lang].code);
  $("#ex-ask", main).onclick = () => mentorAsk(`Explain this ${LANGS[lang]} example line by line for a beginner:\n\n${ed.getValue()}`);
}

// ============================================================ Task guides
export async function guides(el, arg) {
  const g = await lab("learn_guides");
  if (arg?.tid) { L.guide = arg.tid; if (arg.lang) L.lang = arg.lang; }
  el.innerHTML = `<div class="lrn"><div class="lrn-side"><h2>🧭 Task guides</h2><p class="muted small">Every task type in Script Lab, with a full step-by-step walkthrough in each language.</p>
      <input id="gd-f" placeholder="Filter…" style="width:100%;margin-bottom:6px">
      <div id="gd-list">${[...new Set(g.tasks.map((t) => t.level))].map((lv) => `<div class="lcat">Level ${lv}</div>` + g.tasks.filter((t) => t.level === lv).map((t) =>
        `<div class="li ${t.id === L.guide ? "on" : ""}" data-id="${t.id}">${esc(t.title)}<div class="muted small">${esc(t.topic)}</div></div>`).join("")).join("")}</div></div>
    <div class="lrn-main" id="gd-main"></div></div>`;
  $("#gd-f", el).oninput = (e) => { const q = e.target.value.toLowerCase(); $$("#gd-list .li", el).forEach((x) => x.style.display = x.textContent.toLowerCase().includes(q) ? "" : "none"); };
  $$("#gd-list .li", el).forEach((x) => x.onclick = () => { L.guide = x.dataset.id; guides(el); });
  const main = $("#gd-main", el);
  if (!L.guide) {
    main.innerHTML = `<div class="pad"><h1>How the guides work</h1><p>Pick a task on the left. Each guide shows the task, its sample files, and a walkthrough that builds the
      script <b>one small step at a time</b> - each step is the whole script so far, so you can run it and watch it grow.</p>
      <p>Then press <b>Practice this task</b> to try it yourself on fresh data (practice is never graded).</p></div>`;
    return;
  }
  const d = await lab("learn_guide", { tid: L.guide });
  const lang = curLang();
  const steps = d.steps[lang];
  const fnames = Object.keys(d.files);
  main.innerHTML = `<div class="pad guide-page"><div class="muted">Level ${d.task.level} · ${esc(d.task.topic)}${d.missions.length ? ` · used in mission ${d.missions.join(", ")}` : ""}</div>
    <h1>${esc(d.task.title)}</h1><pre class="prompt">${esc(d.task.prompt)}</pre>${d.task.why ? `<div class="why">💼 ${esc(d.task.why)}</div>` : ""}
    <div class="row wrap"><button class="primary" id="gd-practice">✍️ Practice this task</button><span class="muted small">Fresh data, hints free, not graded.</span></div>
    <details><summary class="small">Sample files (${fnames.map(esc).join(", ")})</summary>${fnames.map((n) => `<div class="label">${esc(n)}</div><pre class="filev small">${esc(d.files[n].text.slice(0, 5000))}</pre>`).join("")}</details>
    <div class="label">Expected output for this sample${d.args ? ` (run with: ${esc(d.args.join(" "))})` : ""}</div><pre class="out exp small">${esc(d.expected)}</pre>
    ${langTabs(lang)}
    <ol class="steps big">${steps.map((s, i) => `<li><div>${esc(s.say)}</div><pre class="code">${esc(s.code)}</pre>
      <div class="row"><button class="mini" data-run="${i}">▶ Run this step</button><button class="mini ghost" data-ex="${i}">🧑‍🏫 Explain</button>
        ${i === steps.length - 1 ? `<span class="tag ok">complete answer</span>` : ""}</div><div class="gd-out" id="gd-out-${i}"></div></li>`).join("")}</ol>
    ${Object.keys(d.bugs).length ? `<div class="label">Common mistakes</div>${Object.entries(d.bugs).map(([l, b]) => `<div class="mistake"><b>${LANGS[l]}:</b> ${esc(b[1])}<pre class="code small">${esc(b[0])}</pre></div>`).join("")}` : ""}</div>`;
  $$("[data-l]", main).forEach((b) => b.onclick = () => { L.lang = b.dataset.l; guides(el); });
  $$("[data-run]", main).forEach((b) => b.onclick = async () => {
    const i = +b.dataset.run, out = $(`#gd-out-${i}`, main);
    out.innerHTML = `<span class="muted">Running…</span>`;
    try {
      const r = await lab("guide_run", { tid: d.task.id, lang, code: steps[i].code });
      out.innerHTML = outBox(r) + (i === steps.length - 1 ? (r.passed ? `<div class="good small">✔ Matches the expected output.</div>` : `<div class="warn small">Doesn't match - check the language is installed (Lab settings).</div>`) : "");
    } catch (e) { out.innerHTML = `<span class="bad">${esc(e.message)}</span>`; }
  });
  $$("[data-ex]", main).forEach((b) => b.onclick = () => mentorAsk(`Explain this ${LANGS[lang]} code line by line for a beginner (it's step ${+b.dataset.ex + 1} of the "${d.task.title}" guide):\n\n${steps[+b.dataset.ex].code}`));
  $("#gd-practice", main).onclick = async () => {
    const s = S.sess?.session;
    if (s?.kind === "challenge") return toast("Practice", "Finish the Challenge first - it's timed.", "warn");
    const keep = s && (s.kind === "story" || ((s.kind === "drill" || s.kind === "practice") && S.sess?.paused));
    if (s && !(await confirmBox(keep ? `Practice this task? Your mission stays paused - "↩ Back to the mission" (top right) returns you to it where you left off.`
      : `Leave "${s.title}" to practice this task?`, "Practice"))) return;
    await lab("practice_start", { tid: d.task.id, lang });
    await sessionChanged();
    go("work");
  };
}

// ============================================================ Cheat sheet
export async function cheats(el) {
  const r = await lab("learn_cheats");
  el.innerHTML = `<div class="pad"><h1>📋 Cheat sheet</h1><p class="muted">The same job in all three languages. <input id="ch-f" placeholder="Filter…" style="width:240px"></p>
    <table class="tbl cheat"><tr><th>Job</th><th>Python</th><th>Bash</th><th>PowerShell</th></tr>
    ${r.rows.map(([job, p, b, s]) => `<tr><td><b>${esc(job)}</b></td><td><pre>${esc(p)}</pre></td><td><pre>${esc(b)}</pre></td><td><pre>${esc(s)}</pre></td></tr>`).join("")}</table></div>`;
  $("#ch-f", el).oninput = (e) => { const q = e.target.value.toLowerCase(); $$(".cheat tr", el).forEach((tr, i) => { if (i) tr.style.display = tr.textContent.toLowerCase().includes(q) ? "" : "none"; }); };
}

// ============================================================ Playground
const PG = { name: null, lang: "python", sample: "app", ed: null, dirty: false };
const langOf = (n) => (n.endsWith(".sh") ? "bash" : n.endsWith(".ps1") ? "powershell" : "python");

export async function playground(el) {
  const r = await lab("play_list");
  el.innerHTML = `<div class="pg"><div class="pg-side"><h2>📝 Playground</h2><p class="muted small">Your own scripts, saved in Script Lab's files. Try anything on sample data.</p>
      <button class="primary" id="pg-new">+ New script</button>
      <div class="pg-files">${r.files.map((f) => `<div class="li ${f.name === PG.name ? "on" : ""}" data-n="${esc(f.name)}">${esc(f.name)}</div>`).join("") || `<p class="muted small">No saved scripts yet.</p>`}</div></div>
    <div class="pg-main"><div class="ed-bar"><b id="pg-name">${esc(PG.name || "untitled")}</b>
        <select id="pg-lang">${Object.entries(LANGS).map(([k, v]) => `<option value="${k}" ${k === PG.lang ? "selected" : ""}>${v}</option>`).join("")}</select>
        Data: <select id="pg-sample">${r.samples.map((s) => `<option value="${s.id}" ${s.id === PG.sample ? "selected" : ""} title="${esc(s.desc)}">${esc(s.desc.split(" - ")[0])}</option>`).join("")}<option value="none" ${PG.sample === "none" ? "selected" : ""}>(no files)</option></select>
        <input id="pg-args" placeholder="arguments (optional)" style="width:150px">
        <span class="grow"></span><button id="pg-run">▶ Run</button><button id="pg-save">💾 Save</button>${PG.name ? `<button class="mini danger ghost" id="pg-del">Delete</button>` : ""}</div>
      <div class="ed-wrap" id="pg-ed"></div><div class="out-panel pg-out" id="pg-out"><div class="out-empty muted">Run your script to see its output.</div></div></div></div>`;
  let code = "";
  if (PG.name) { try { code = (await lab("play_get", { name: PG.name })).code; } catch (e) { PG.name = null; } }
  if (!PG.name) code = { python: '# Try anything here. Files from the chosen data set are in the current folder.\nwith open("app.log") as f:\n    print(f.readline())\n',
    bash: "# Try anything here.\nhead -n 3 app.log\n", powershell: "# Try anything here.\nGet-Content app.log -TotalCount 3\n" }[PG.lang];
  PG.ed = await makeEditor($("#pg-ed", el), { value: code, mode: CM_MODE[PG.lang], onRun: () => $("#pg-run", el).click(), onSave: () => $("#pg-save", el).click() });
  $$(".pg-files .li", el).forEach((x) => x.onclick = () => { PG.name = x.dataset.n; PG.lang = langOf(PG.name); playground(el); });
  $("#pg-new", el).onclick = () => { PG.name = null; playground(el); };
  $("#pg-lang", el).onchange = (e) => { PG.lang = e.target.value; PG.ed.setOption("mode", CM_MODE[PG.lang]); };
  $("#pg-sample", el).onchange = (e) => { PG.sample = e.target.value; };
  $("#pg-run", el).onclick = async () => {
    $("#pg-out", el).innerHTML = `<span class="muted">Running…</span>`;
    const args = $("#pg-args", el).value.trim() ? $("#pg-args", el).value.trim().split(/\s+/) : [];
    try { $("#pg-out", el).innerHTML = `<div class="out-body">${outBox(await lab("run_snippet", { lang: PG.lang, code: PG.ed.getValue(), sample: PG.sample, args }))}</div>`; }
    catch (e) { $("#pg-out", el).innerHTML = `<span class="bad">${esc(e.message)}</span>`; }
  };
  $("#pg-save", el).onclick = async () => {
    let name = PG.name;
    if (!name) {
      name = prompt("Name for this script (letters, numbers, - and _):", "my_script");
      if (!name) return;
      name = name.replace(/\.(py|sh|ps1)$/i, "") + EXT[PG.lang];
    }
    try { await lab("play_save", { name, code: PG.ed.getValue() }); PG.name = name; toast("Saved", name, "good"); playground(el); }
    catch (e) { toast("Save", e.message, "bad"); }
  };
  $("#pg-del", el)?.addEventListener("click", async () => {
    if (!(await confirmBox(`Delete ${PG.name}?`, "Delete"))) return;
    await lab("play_delete", { name: PG.name });
    PG.name = null;
    playground(el);
  });
}
