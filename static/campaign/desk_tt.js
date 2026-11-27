// Campaign - the tabletop workspace: messages (injects) arrive one at a time; each decision is one-shot and you see what it led to.
// Talks only to /api/campaign.
import { $, $$, esc, toast, confirmBox, debounce } from "/static/core.js";
import { formHtml, wireForm } from "/static/campaign/form.js";

const G = { 2: ["ok", "✅ Best practice"], 1: ["part", "⚠ Acceptable"], 0: ["no", "❌ Harmful"] };

export function drawTabletop(host, ctx) {
  let V = ctx.view.desk;
  const ans = { ...V.report.values };
  const saveAns = debounce(() => ctx.cp("act", { op: "answers", values: ans }).catch(() => {}), 500);
  const draw = () => {
    const T = V.tt;
    host.innerHTML = `<div class="tt"><section class="tt-feed card"><div class="tt-intro">${esc(T.intro)}</div>
        ${T.injects.map((j) => `<div class="tt-inj ${j.chosen == null ? "open" : ""}"><div class="tt-h"><span class="mono">${esc(j.at)}</span><b>${esc(j.who)}</b></div><p>${esc(j.text)}</p>
          ${j.chosen == null ? `<div class="tt-opts">${j.options.map((o, k) => `<button class="tt-opt" data-opt="${k}" data-id="${j.id}"><b>${"ABCDE"[k]}.</b> ${esc(o)}</button>`).join("")}</div>`
            : `<div class="tt-you"><span class="muted small">You decided:</span> ${esc(j.options[j.chosen])}</div><div class="tt-out g-${G[j.grade][0]}"><b>${G[j.grade][1]}</b> ${esc(j.outcome)}</div>`}</div>`).join("")}
        <div class="muted small">${T.injects.filter((j) => j.chosen != null).length} of ${T.total} decisions made</div></section>
      <section class="tt-side card">${T.done ? `<h3>Wrap-up</h3>${formHtml(V.report.fields, ans)}<button class="primary wide" id="tt-go">${esc(V.report.submit)}</button>`
        : `<h3>How this works</h3><p class="muted small">Each message needs a decision. Decisions are one-shot, like the real thing - read carefully before you commit. When every decision is made, a short wrap-up appears here.</p>`}</section></div>`;
    $$("[data-opt]", host).forEach((b) => b.onclick = async () => {
      if (!(await confirmBox(`Decide: "${b.textContent.trim().slice(3)}"? You can't change it afterwards.`, "Decide"))) return;
      try { V = (await ctx.cp("act", { op: "choose", id: b.dataset.id, opt: +b.dataset.opt })).desk; draw(); $(".tt-feed", host).scrollTop = 1e6; }
      catch (e) { toast("Hmm", e.message, "warn"); }
    });
    if (T.done) {
      wireForm($(".tt-side", host), ans, saveAns);
      $("#tt-go", host).onclick = async () => {
        if (!(await confirmBox(`${V.report.submit}? This ends the beat.`, "Submit"))) return;
        await ctx.cp("act", { op: "answers", values: ans });
        ctx.finish();
      };
    }
    $(".tt-feed", host).scrollTop = 1e6;
  };
  draw();
}
