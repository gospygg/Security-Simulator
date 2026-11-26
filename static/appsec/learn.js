// AppSec - Learn: Library (articles), Lab guides (every vulnerability at every level), Drills (code review + validation, ungraded).
import { $, $$, esc, md, toast, confirmBox } from "/static/core.js";
import { S, sec, LEVEL_TAG } from "./ctx.js";
import { mentorAsk, go } from "./app.js";
import { regexUI, rxResult } from "./tasks.js";

const L = { art: null, lab: null, drill: "review", item: null };

export async function articles(el, arg) {
  const c = await sec("learn_catalog");
  if (arg?.id) L.art = arg.id;
  L.art = L.art || c.articles[0].id;
  el.innerHTML = `<div class="lrn"><div class="lrn-side"><h2>📚 Library</h2>${c.cats.map((cat) => `<div class="lcat">${esc(cat)}</div>` +
      c.articles.filter((a) => a.cat === cat).map((a) => `<div class="li ${a.id === L.art ? "on" : ""}" data-id="${a.id}">${esc(a.title)}</div>`).join("")).join("")}</div>
    <div class="lrn-main" id="lr-main"></div></div>`;
  $$(".li", el).forEach((x) => x.onclick = () => { L.art = x.dataset.id; articles(el); });
  const a = await sec("learn_article", { id: L.art });
  const i = c.articles.findIndex((x) => x.id === L.art);
  $("#lr-main", el).innerHTML = `<div class="pad"><div class="muted">${esc(a.cat)}</div><h1>${esc(a.title)}</h1><div class="why">${esc(a.why)}</div><div class="md">${md(a.body)}</div>
    <div class="row lrn-nav">${i > 0 ? `<button data-go="${c.articles[i - 1].id}">← ${esc(c.articles[i - 1].title)}</button>` : ""}<span class="grow"></span>
      <button id="ar-quiz">🧑‍🏫 Quiz me on this</button>${i < c.articles.length - 1 ? `<button class="primary" data-go="${c.articles[i + 1].id}">${esc(c.articles[i + 1].title)} →</button>` : ""}</div></div>`;
  $$("[data-go]", el).forEach((b) => b.onclick = () => { L.art = b.dataset.go; articles(el); });
  $("#ar-quiz", el).onclick = () => mentorAsk(`Ask me one short question to check I understood "${a.title}", then explain the answer after I reply.`);
}

export async function labs(el, arg) {
  const c = await sec("learn_catalog");
  if (arg?.vuln) L.lab = arg.vuln;
  L.lab = L.lab || c.labs[0];
  el.innerHTML = `<div class="lrn"><div class="lrn-side"><h2>🧪 Lab guides</h2><p class="muted small">Every vulnerability in the practice portal, step by step at each level - and how it's fixed.</p>
      ${c.labs.map((v) => `<div class="li ${v === L.lab ? "on" : ""}" data-v="${v}">${esc(c.vuln_names[v])}</div>`).join("")}</div><div class="lrn-main" id="lb-main"></div></div>`;
  $$(".li", el).forEach((x) => x.onclick = () => { L.lab = x.dataset.v; labs(el); });
  const g = await sec("learn_lab", { vuln: L.lab });
  const steps = (s) => Array.isArray(s) ? `<ol class="guide big">${s.map((x) => `<li>${esc(x)}</li>`).join("")}</ol>` : `<p>${esc(s)}</p>`;
  $("#lb-main", el).innerHTML = `<div class="pad"><h1>${esc(g.name)}</h1><p><b>Where:</b> <span class="mono">${esc(g.where)}</span></p>
    <div class="lvl-box">${LEVEL_TAG("low")} <b>Low - wide open</b>${steps(g.low)}</div>
    <div class="lvl-box">${LEVEL_TAG("medium")} <b>Medium - a naive fix, and how to get past it</b>${steps(g.medium)}</div>
    <div class="lvl-box">${LEVEL_TAG("high")} <b>High - fixed properly</b>${steps(g.high)}<div class="label">Secure pattern</div><pre class="code">${esc(g.secure)}</pre></div>
    <div class="row"><button id="lb-try">🧰 Try it in the Practice sandbox</button><button class="ghost" id="lb-ask">🧑‍🏫 Explain why the fix works</button></div></div>`;
  $("#lb-try", el).onclick = async () => {
    if (S.sess?.session?.kind !== "practice") {
      if (S.sess?.session && !(await confirmBox(`Leave "${S.sess.session.title}" for the sandbox?`, "Leave"))) return;
      await sec("practice_start");
    }
    S.ptab = "levels";
    go("proxy");
  };
  $("#lb-ask", el).onclick = () => mentorAsk(`Explain, for a beginner, why this fix stops ${g.name}: ${g.secure}`);
}

export async function drills(el) {
  el.innerHTML = `<div class="lrn"><div class="lrn-side"><h2>🏋️ Drills</h2><p class="muted small">Ungraded practice - as many times as you like.</p>
      <div class="lrn-tabs"><button class="${L.drill === "review" ? "on" : ""}" data-d="review">🔍 Code review</button><button class="${L.drill === "regex" ? "on" : ""}" data-d="regex">✅ Validation regex</button></div>
      <div id="dr-list"></div></div><div class="lrn-main" id="dr-main"></div></div>`;
  $$("[data-d]", el).forEach((b) => b.onclick = () => { L.drill = b.dataset.d; L.item = null; drills(el); });
  const list = $("#dr-list", el), main = $("#dr-main", el);
  if (L.drill === "review") {
    const r = await sec("review_list");
    list.innerHTML = r.snippets.map((s) => `<div class="li ${s.id === L.item ? "on" : ""}" data-id="${s.id}">${esc(s.title)}<div class="muted small">${esc(s.lang)} · level ${s.level}</div></div>`).join("");
    $$(".li", list).forEach((x) => x.onclick = () => { L.item = x.dataset.id; drills(el); });
    if (!L.item) { main.innerHTML = `<div class="pad"><p class="muted">Pick a snippet. Find the vulnerable line(s), name the class, choose the fix. Some snippets are safe.</p></div>`; return; }
    const s = await sec("review_get", { id: L.item });
    const sel = new Set();
    main.innerHTML = `<div class="pad"><h2>🔍 ${esc(s.title)} <span class="muted small">(${esc(s.lang)})</span></h2>
      <div class="code-rev">${s.code.split("\n").map((l, i) => `<div class="cl" data-l="${i + 1}"><span class="ln">${i + 1}</span><code>${esc(l) || " "}</code></div>`).join("")}</div>
      <div class="two"><div><div class="label">Class</div><select id="dv-cls"><option value="">- choose -</option>${s.classes.map((c) => `<option>${esc(c)}</option>`).join("")}</select></div>
        <div><div class="label">Fix</div>${s.fixes.map((f, i) => `<label class="opt-row"><input type="radio" name="dv-fix" value="${i}"> ${esc(f)}</label>`).join("")}</div></div>
      <button class="primary" id="dv-go">Check</button><div id="dv-res"></div></div>`;
    $$(".cl", main).forEach((c) => c.onclick = () => { const n = +c.dataset.l; sel.has(n) ? sel.delete(n) : sel.add(n); c.classList.toggle("sel", sel.has(n)); });
    $("#dv-go", main).onclick = async () => {
      const fix = main.querySelector("input[name=dv-fix]:checked");
      if (!$("#dv-cls", main).value || !fix) return toast("Review", "Choose a class and a fix.", "warn");
      const g = await sec("review_check", { id: s.id, lines: [...sel], cls: $("#dv-cls", main).value, fix: +fix.value });
      $$(".cl", main).forEach((c) => c.classList.toggle("bad-line", g.answer.lines.includes(+c.dataset.l)));
      $("#dv-res", main).innerHTML = `<div class="grade ${g.passed ? "ok" : "no"}"><div class="g-h"><b>${g.passed ? "✅ Good review" : "Not quite"}</b><span class="g-s">${g.score}/100</span></div>
        <p><b>${esc(g.answer.cls)}</b> ${g.answer.cwe !== "-" ? `· ${esc(g.answer.cwe)}` : ""}</p><p>${esc(g.explain)}</p><div class="label">Fix</div><p>${esc(g.answer.fix)}</p><pre class="code">${esc(g.secure)}</pre></div>`;
    };
  } else {
    const r = await sec("regex_list");
    list.innerHTML = r.validators.map((v) => `<div class="li ${v.id === L.item ? "on" : ""}" data-id="${v.id}">${esc(v.title)}<div class="muted small">level ${v.level}</div></div>`).join("");
    $$(".li", list).forEach((x) => x.onclick = () => { L.item = x.dataset.id; drills(el); });
    const v = r.validators.find((x) => x.id === L.item);
    if (!v) { main.innerHTML = `<div class="pad"><p class="muted">Pick a validator to write.</p></div>`; return; }
    const pad = document.createElement("div");
    pad.className = "pad";
    main.innerHTML = "";
    main.appendChild(pad);
    regexUI(pad, v, null, async (p) => { $("#rx-out", pad).innerHTML = rxResult(await sec("regex_check", { id: v.id, pattern: p })); }, null, false);
  }
}
