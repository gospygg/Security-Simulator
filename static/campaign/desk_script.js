// Campaign - the script workspace: the task, the input files, a Python editor with Run, the output, and the beat's questions.
// Runs through the campaign's own runner (/api/campaign) - never Script Lab's.
import { $, $$, esc, md, toast, confirmBox, debounce } from "/static/core.js";
import { formHtml, wireForm } from "/static/campaign/form.js";

export function drawScript(host, ctx) {
  const V = ctx.view.desk;
  const L = { file: 0, busy: false, last: V.last };
  const ans = { ...V.report.values };
  const saveAns = debounce(() => ctx.cp("act", { op: "answers", values: ans }).catch(() => {}), 500);
  host.innerHTML = `<div class="sd">
    <section class="sd-left card"><div class="sd-tabs"><button data-l="task" class="on">📋 Task</button>${V.files.map((f, i) => `<button data-l="${i}">📄 ${esc(f.name)}</button>`).join("")}</div>
      <div class="sd-lbody" id="sd-lbody"></div></section>
    <section class="sd-right"><div class="card sd-ed"><div class="sd-edh"><b>solution.py</b><span class="muted small">Python · runs in a fresh folder with the two files · 10 s limit</span>
        <span class="grow"></span><button class="ghost mini" id="sd-reset">Reset to starter</button><button class="primary" id="sd-run">▶ Run</button></div>
        <textarea id="sd-code" class="mono" spellcheck="false" autocomplete="off"></textarea></div>
      <div class="card sd-out" id="sd-out"></div>
      <div class="card sd-q">${formHtml(V.report.fields, ans)}<button class="primary wide" id="sd-go">${esc(V.report.submit)}</button></div></section></div>`;
  const code = $("#sd-code", host);
  code.value = V.code;
  const saveCode = debounce(() => ctx.cp("act", { op: "save", code: code.value }).catch(() => {}), 800);
  code.oninput = saveCode;
  code.onkeydown = (e) => {
    if (e.key === "Tab") {
      e.preventDefault();
      const s = code.selectionStart;
      code.value = code.value.slice(0, s) + "    " + code.value.slice(code.selectionEnd);
      code.selectionStart = code.selectionEnd = s + 4;
      saveCode();
    } else if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); run(); }
  };
  const left = (which) => {
    $$(".sd-tabs button", host).forEach((b) => b.classList.toggle("on", b.dataset.l === String(which)));
    const el = $("#sd-lbody", host);
    el.innerHTML = which === "task" ? `<div class="pad sd-task">${md(V.task)}</div>` : `<pre class="sd-file mono">${esc(V.files[which].text)}</pre>`;
  };
  $$(".sd-tabs button", host).forEach((b) => b.onclick = () => left(b.dataset.l === "task" ? "task" : +b.dataset.l));
  const out = () => {
    const r = L.last;
    const el = $("#sd-out", host);
    if (!r) { el.innerHTML = `<div class="muted small">Press ▶ Run (or Ctrl+Enter) to run your script on the two files.</div>`; return; }
    const status = r.timeout ? `<span class="bad">⏱ Timed out after 10 seconds</span>` : r.ok ? `<span class="good">✔ Output matches exactly (${r.got_n} lines)</span>`
      : r.order ? `<span class="warn">The right indicators, but not in sorted order (or with duplicates)</span>`
      : `<span class="bad">✖ Not yet: ${r.got_n} line${r.got_n === 1 ? "" : "s"} printed, ${r.want_n} expected · ${r.missing} missing · ${r.extra} that shouldn't be there</span>`;
    el.innerHTML = `<div class="sd-st">${status}</div><pre class="sd-o mono">${esc(r.stdout || "(no output)")}</pre>${r.stderr ? `<pre class="sd-o sd-err mono">${esc(r.stderr)}</pre>` : ""}`;
  };
  async function run() {
    if (L.busy) return;
    L.busy = true;
    $("#sd-run", host).disabled = true;
    try { L.last = (await ctx.cp("act", { op: "run", code: code.value })).last; out(); }
    catch (e) { toast("Couldn't run", e.message, "bad"); }
    L.busy = false;
    $("#sd-run", host).disabled = false;
  }
  $("#sd-run", host).onclick = run;
  $("#sd-reset", host).onclick = async () => {
    if (!(await confirmBox("Replace your code with the starter code?", "Reset"))) return;
    code.value = V.starter || V.code;
    saveCode();
  };
  wireForm($(".sd-q", host), ans, saveAns);
  $("#sd-go", host).onclick = async () => {
    if (!(await confirmBox("Submit your script? It's run again on these files and on a hidden pair - that ends the beat.", "Submit"))) return;
    await ctx.cp("act", { op: "save", code: code.value });
    await ctx.cp("act", { op: "answers", values: ans });
    ctx.finish();
  };
  left("task"); out();
}
