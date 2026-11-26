// Help Desk - Learn: Library (lessons), Ticket guides (every scenario step by step), Knowledge Base, Drills, Commands cheat sheet.
import { $, $$, esc, md, toast, debounce } from "/static/core.js";
import { S, hd } from "./ctx.js";
import { mentorAsk, go } from "./app.js";

const L = { art: null, guide: null, kb: "KB0000", drill: "priority", kbq: "" };
let CAT = null;
const cat = async () => CAT || (CAT = await hd("learn_catalog"));

export async function library(el, arg) {
  const c = await cat();
  if (arg?.id) L.art = arg.id;
  L.art = L.art || c.articles[0].id;
  el.innerHTML = `<div class="lrn"><div class="lrn-side"><h2>📚 Library</h2>${c.cats.map((ct) => `<div class="lcat">${esc(ct)}</div>` +
      c.articles.filter((a) => a.cat === ct).map((a) => `<div class="li ${a.id === L.art ? "on" : ""}" data-id="${a.id}">${esc(a.title)}</div>`).join("")).join("")}</div>
    <div class="lrn-main" id="lr-main"></div></div>`;
  $$(".li", el).forEach((x) => x.onclick = () => { L.art = x.dataset.id; library(el); });
  const a = await hd("learn_article", { id: L.art });
  const i = c.articles.findIndex((x) => x.id === L.art);
  $("#lr-main", el).innerHTML = `<div class="pad"><div class="muted">${esc(a.cat)}</div><h1>${esc(a.title)}</h1><div class="why">${esc(a.why)}</div><div class="md">${md(a.body)}</div>
    <div class="row lrn-nav">${i > 0 ? `<button data-go="${c.articles[i - 1].id}">← ${esc(c.articles[i - 1].title)}</button>` : ""}<span class="grow"></span>
      <button id="ar-quiz">🧑‍🏫 Quiz me on this</button>${i < c.articles.length - 1 ? `<button class="primary" data-go="${c.articles[i + 1].id}">${esc(c.articles[i + 1].title)} →</button>` : ""}</div></div>`;
  $$("[data-go]", el).forEach((b) => b.onclick = () => { L.art = b.dataset.go; library(el); });
  $("#ar-quiz", el).onclick = () => mentorAsk(`Ask me one short question to check I understood "${a.title}", then explain the answer after I reply.`);
}

export async function guides(el, arg) {
  const c = await cat();
  if (arg?.id) L.guide = arg.id;
  L.guide = L.guide || c.guides[0].id;
  const cats = [...new Set(c.guides.map((g) => g.cat))];
  el.innerHTML = `<div class="lrn"><div class="lrn-side"><h2>🧭 Ticket guides</h2><p class="muted small">Every ticket type in this mode, solved step by step - the same walkthrough the hints use.</p>
      ${cats.map((ct) => `<div class="lcat">${esc(ct)}</div>` + c.guides.filter((g) => g.cat === ct).sort((a, b) => a.level - b.level).map((g) => `<div class="li ${g.id === L.guide ? "on" : ""}" data-id="${g.id}">${esc(g.title)}
        <div class="muted small">${g.tier} · level ${g.level} · ${esc(g.kind)}</div></div>`).join("")).join("")}</div><div class="lrn-main" id="gd-main"></div></div>`;
  $$(".li", el).forEach((x) => x.onclick = () => { L.guide = x.dataset.id; guides(el); });
  const g = await hd("learn_guide", { id: L.guide });
  $("#gd-main", el).innerHTML = `<div class="pad"><div class="muted">${esc(g.cat)} · ${esc(g.kind)} · ${g.tier} · difficulty ${g.level}/10</div><h1>${esc(g.title)}</h1>
    <table class="kv"><tr><td>Root cause</td><td>${esc(g.cause)}</td></tr><tr><td>Priority</td><td>P${g.priority} (impact ${g.impact} × urgency ${g.urgency})</td></tr>
      <tr><td>Outcome</td><td>${g.escalate ? `Escalate to <b>${esc(g.escalate)}</b> after first response` : "Resolve at the desk"}</td></tr><tr><td>Resolution code</td><td>${esc(g.codes.join(" or "))}</td></tr>
      ${g.kb ? `<tr><td>Procedure</td><td><a href="#" id="gd-kb">${esc(g.kb)}</a></td></tr>` : ""}</table>
    <div class="label">Step by step</div><ol class="guide big">${g.guide.map((s) => `<li>${esc(s)}</li>`).join("")}</ol>
    <div class="label">Why</div><div class="why">${esc(g.explain)}</div>
    <div class="row"><button id="gd-ask">🧑‍🏫 Walk me through this</button></div></div>`;
  $("#gd-kb", el)?.addEventListener("click", (e) => { e.preventDefault(); L.kb = g.kb; go("kb"); });
  $("#gd-ask", el).onclick = () => mentorAsk(`Walk me through handling this kind of ticket like I'm new: "${g.title}". Explain each step and why it matters.`);
}

export async function kbPage(el, arg) {
  if (arg?.id) L.kb = arg.id;
  el.innerHTML = `<div class="lrn"><div class="lrn-side"><h2>📘 Knowledge Base</h2><p class="muted small">Harbor Point Health's own procedures - what the desk is expected to follow.</p>
      <input id="kb-q" placeholder="Search: lockout, printer, vpn…" value="${esc(L.kbq)}" class="wide"><div id="kb-list"></div></div><div class="lrn-main" id="kb-main"></div></div>`;
  const list = $("#kb-list", el);
  const load = async () => {
    const r = await hd("kb_search", { q: L.kbq });
    list.innerHTML = r.items.map((k) => `<div class="li ${k.id === L.kb ? "on" : ""}" data-id="${k.id}"><span class="mono small">${k.id}</span> ${esc(k.title)}<div class="muted small">${esc(k.cat)}</div></div>`).join("") || `<p class="muted">No matches.</p>`;
    $$(".li", list).forEach((x) => x.onclick = () => { L.kb = x.dataset.id; kbPage(el); });
  };
  $("#kb-q", el).oninput = debounce((e) => { L.kbq = e.target.value; load(); }, 250);
  await load();
  const a = await hd("kb_get", { id: L.kb });
  $("#kb-main", el).innerHTML = `<div class="pad"><div class="muted">${esc(a.id)} · ${esc(a.cat)}</div><h1>${esc(a.title)}</h1><div class="md">${md(a.body)}</div></div>`;
}

export async function kbDrawer(body) {
  body.innerHTML = `<div class="dr-pad"><input id="kq" placeholder="Search the KB…" value="${esc(L.kbq)}" class="wide"><div id="kq-l"></div><div id="kq-a"></div></div>`;
  const show = async (id) => {
    const a = await hd("kb_get", { id });
    $("#kq-a", body).innerHTML = `<div class="kb-art"><div class="row"><b>${esc(a.id)} ${esc(a.title)}</b><span class="grow"></span><button class="mini ghost" id="kq-x">✕</button></div><div class="md small">${md(a.body)}</div></div>`;
    $("#kq-l", body).classList.add("hidden");
    $("#kq-x", body).onclick = () => { $("#kq-a", body).innerHTML = ""; $("#kq-l", body).classList.remove("hidden"); };
  };
  const load = async () => {
    const r = await hd("kb_search", { q: L.kbq });
    $("#kq-l", body).innerHTML = r.items.map((k) => `<div class="li" data-id="${k.id}"><span class="mono small">${k.id}</span> ${esc(k.title)}</div>`).join("");
    $$(".li", body).forEach((x) => x.onclick = () => show(x.dataset.id));
  };
  $("#kq", body).oninput = debounce((e) => { L.kbq = e.target.value; $("#kq-a", body).innerHTML = ""; $("#kq-l", body).classList.remove("hidden"); load(); }, 250);
  load();
}

export async function drills(el) {
  const c = await cat();
  el.innerHTML = `<div class="lrn"><div class="lrn-side"><h2>🏋️ Drills</h2><p class="muted small">Quick-fire practice, ungraded - as many as you like.</p>
      ${c.drills.map(([k, l]) => `<div class="li ${k === L.drill ? "on" : ""}" data-k="${k}">${esc(l)}</div>`).join("")}<div class="muted small" id="dr-score"></div></div>
    <div class="lrn-main"><div class="pad" id="dr-q"></div></div></div>`;
  $$(".li", el).forEach((x) => x.onclick = () => { L.drill = x.dataset.k; drills(el); });
  let right = 0, total = 0;
  const next = async () => {
    const q = await hd("drill", { kind: L.drill });
    const box = $("#dr-q", el);
    box.innerHTML = `<h2>${esc(c.drills.find((d) => d[0] === L.drill)[1])}</h2><p class="dq">${esc(q.q)}</p><div class="qopts">${q.options.map((o) => `<button data-o="${esc(o)}">${esc(o)}</button>`).join("")}</div><div id="dq-fb"></div>`;
    $$("[data-o]", box).forEach((b) => b.onclick = () => {
      const ok = b.dataset.o === q.token;
      total += 1; right += ok;
      hd("drill_result", { ok }).catch(() => {});
      $$("[data-o]", box).forEach((x) => { x.disabled = true; if (x.dataset.o === q.token) x.classList.add("right"); else if (x === b) x.classList.add("wrong"); });
      $("#dq-fb", box).innerHTML = `<div class="why">${ok ? "✅ " : "❌ "}${esc(q.explain)}</div><button class="primary" id="dq-n">Next →</button>`;
      $("#dr-score", el).textContent = `This session: ${right}/${total}`;
      $("#dq-n", box).onclick = next;
    });
  };
  next();
}

export async function commands(el) {
  const c = await cat();
  el.innerHTML = `<div class="pad"><h1>⌨️ Command cheat sheet</h1><p class="muted">Everything here works in Remote Support ▸ Command (and on a real Windows PC).</p>
    <table class="tbl"><tr><th>Command</th><th>What it does</th><th>Reach for it when…</th></tr>${c.commands.map(([cmd, w, u]) => `<tr><td class="mono nowrap"><b>${esc(cmd)}</b></td><td>${esc(w)}</td><td class="muted">${esc(u)}</td></tr>`).join("")}</table>
    <div class="why">Order for network tickets: <code>ipconfig</code> → <code>ping</code> the gateway → <code>ping 8.8.8.8</code> → <code>ping</code> a name → <code>nslookup</code> → <code>Test-NetConnection -Port</code>. Each step proves one layer works.</div></div>`;
}
