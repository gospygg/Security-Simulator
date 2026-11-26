// Campaign - the form workspace (threat intel, change requests, checkpoints): reference documents on the left, the form on the right.
// Talks only to /api/campaign.
import { $, $$, esc, confirmBox, debounce } from "/static/core.js";
import { formHtml, wireForm, blanks } from "/static/campaign/form.js";

export function docHtml(d) {
  if (d.kind === "table") return `<div class="card fd-doc"><h3>${esc(d.title)}</h3><div class="fd-tw"><table class="tbl">${d.cols ? `<tr>${d.cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr>` : ""}
    ${d.rows.map((r) => `<tr>${r.map((c) => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</table></div></div>`;
  return `<div class="card fd-doc"><h3>${esc(d.title)}</h3>${d.text.split("\n\n").map((p) => `<p>${esc(p).replace(/\n/g, "<br>")}</p>`).join("")}</div>`;
}

export function drawForm(host, ctx) {
  const V = ctx.view.desk;
  const R = V.report;
  const ans = { ...R.values };
  const save = debounce(() => ctx.cp("act", { op: "answers", values: ans }).catch(() => {}), 500);
  const gate = ctx.view.session.meta.gate;
  host.innerHTML = `<div class="fd ${gate ? "fd-exam" : ""}"><section class="fd-docs">${V.docs.map(docHtml).join("")}</section>
    <section class="fd-form card"><div class="fd-fbody">${formHtml(R.fields, ans)}<button class="primary wide" id="fd-go">${esc(R.submit)}</button></div></section></div>`;
  wireForm(host, ans, save);
  $("#fd-go", host).onclick = async () => {
    const n = blanks(R.fields, ans);
    if (!(await confirmBox(`${n ? `${n} question${n > 1 ? "s are" : " is"} still unanswered. ` : ""}${R.submit}? This ends the beat.`, "Submit"))) return;
    await ctx.cp("act", { op: "answers", values: ans });
    ctx.finish();
  };
  void $$;
}
