// Vuln Management - Learn: Library, Mission guides, Vuln reference, Drills + interactive CVSS v3.1 calculator.
import { $, $$, esc, md, debounce } from "/static/core.js";
import { S, vm, sevTag, kevTag } from "./ctx.js";
import { mentorAsk, go } from "./app.js";

const L = { art: null, mis: null, vid: null, drill: "score", q: "" };
let CAT = null;
const cat = async () => CAT || (CAT = await vm("learn_catalog"));
const METRICS = [["AV", "Attack Vector", [["N", "Network"], ["A", "Adjacent"], ["L", "Local"], ["P", "Physical"]]], ["AC", "Attack Complexity", [["L", "Low"], ["H", "High"]]],
  ["PR", "Privileges Required", [["N", "None"], ["L", "Low"], ["H", "High"]]], ["UI", "User Interaction", [["N", "None"], ["R", "Required"]]], ["S", "Scope", [["U", "Unchanged"], ["C", "Changed"]]],
  ["C", "Confidentiality", [["H", "High"], ["L", "Low"], ["N", "None"]]], ["I", "Integrity", [["H", "High"], ["L", "Low"], ["N", "None"]]], ["A", "Availability", [["H", "High"], ["L", "Low"], ["N", "None"]]]];

export async function library(el, arg) {
  const c = await cat();
  if (arg?.id) L.art = arg.id;
  L.art = L.art || c.articles[0].id;
  el.innerHTML = `<div class="lrn"><div class="lrn-side"><h2>📚 Library</h2>${c.cats.map((ct) => `<div class="lcat">${esc(ct)}</div>` +
      c.articles.filter((a) => a.cat === ct).map((a) => `<div class="li ${a.id === L.art ? "on" : ""}" data-id="${a.id}">${esc(a.title)}</div>`).join("")).join("")}</div>
    <div class="lrn-main" id="lr-main"></div></div>`;
  $$(".li", el).forEach((x) => x.onclick = () => { L.art = x.dataset.id; library(el); });
  const a = await vm("learn_article", { id: L.art });
  const i = c.articles.findIndex((x) => x.id === L.art);
  $("#lr-main", el).innerHTML = `<div class="pad"><div class="muted">${esc(a.cat)}</div><h1>${esc(a.title)}</h1><div class="why">${esc(a.why)}</div><div class="md">${md(a.body)}</div>
    <div class="row lrn-nav">${i > 0 ? `<button data-go="${c.articles[i - 1].id}">← ${esc(c.articles[i - 1].title)}</button>` : ""}<span class="grow"></span>
      <button id="ar-quiz">🧑‍🏫 Quiz me on this</button>${i < c.articles.length - 1 ? `<button class="primary" data-go="${c.articles[i + 1].id}">${esc(c.articles[i + 1].title)} →</button>` : ""}</div></div>`;
  $$("[data-go]", el).forEach((b) => b.onclick = () => { L.art = b.dataset.go; library(el); });
  $("#ar-quiz", el).onclick = () => mentorAsk(`Ask me one short question to check I understood "${a.title}", then explain the answer after I reply.`);
}

export async function guides(el) {
  const c = await cat();
  L.mis = L.mis || c.missions[0].id;
  el.innerHTML = `<div class="lrn"><div class="lrn-side"><h2>🧭 Mission guides</h2><p class="muted small">Every story mission, step by step - the same guidance the hints give.</p>
      ${c.missions.map((m) => `<div class="li ${m.id === L.mis ? "on" : ""}" data-id="${m.id}"><span class="mono small">${m.id}</span> ${esc(m.title)}</div>`).join("")}</div><div class="lrn-main" id="gd-main"></div></div>`;
  $$(".li", el).forEach((x) => x.onclick = () => { L.mis = x.dataset.id; guides(el); });
  const m = await vm("learn_mission", { id: L.mis });
  $("#gd-main", el).innerHTML = `<div class="pad"><div class="muted">Mission ${esc(m.id)} · ${esc(m.who)}</div><h1>${esc(m.title)}</h1><p>${esc(m.brief)}</p>
    ${m.objectives.map((o, i) => `<div class="gobj"><h3>${i + 1}. ${esc(o.text || o.type)}</h3>${o.guide.length ? `<ol class="guide big">${o.guide.map((g) => `<li>${esc(g)}</li>`).join("")}</ol>` : o.answer ? `<p class="small">Answer: <b>${esc(o.answer)}</b></p>` : `<p class="muted small">Use what the lessons cover.</p>`}</div>`).join("")}</div>`;
}

export async function vulndb(el) {
  const r = await vm("vulndb");
  el.innerHTML = `<div class="lrn"><div class="lrn-side"><h2>📖 Vuln reference</h2><input id="vr-q" placeholder="Search CVE, product…" value="${esc(L.q)}" class="wide"><div id="vr-list"></div></div><div class="lrn-main" id="vr-main"></div></div>`;
  const list = () => {
    const q = L.q.toLowerCase();
    $("#vr-list", el).innerHTML = r.vulns.filter((v) => !q || [v.title, v.product, ...v.cves].join(" ").toLowerCase().includes(q)).map((v) => `<div class="li ${v.id === L.vid ? "on" : ""}" data-id="${v.id}">${sevTag(v.sev)} ${kevTag(v.kev)} ${esc(v.title)}</div>`).join("");
    $$(".li", el).forEach((x) => x.onclick = () => { L.vid = x.dataset.id; list(); show(); });
  };
  const show = async () => {
    const v = r.vulns.find((x) => x.id === L.vid);
    if (!v) { $("#vr-main", el).innerHTML = `<div class="pad muted">Pick a vulnerability.</div>`; return; }
    const bd = v.vector ? (await vm("cvss_calc", { vector: v.vector })).breakdown : [];
    $("#vr-main", el).innerHTML = `<div class="pad"><div class="row">${sevTag(v.sev)} ${kevTag(v.kev)}<span class="muted small">${esc(v.product)}</span></div><h1>${esc(v.title)}</h1>
      <p class="mono">${esc(v.cves.join(", ") || "Configuration finding (no CVE)")}${v.cwe ? ` · ${esc(v.cwe)}` : ""}</p>
      ${v.vector ? `<table class="tbl small">${bd.map((b) => `<tr><td>${esc(b.metric)}</td><td>${esc(b.value)}</td><td class="mono">${esc(b.code)}</td></tr>`).join("")}</table>` : ""}
      <p><b>Exploitation:</b> ${esc(v.exploit)}</p><p><b>Detection:</b> ${v.remote ? "remote (network scan)" : "local - needs a credentialed scan"}${v.web ? " · web scan" : ""}${v.banner ? " · version-banner based (watch for back-port false positives)" : ""}</p>
      <div class="label">What it is</div><p>${esc(v.desc)}</p><div class="label">Fix</div><p>${esc(v.solution)}</p></div>`;
  };
  $("#vr-q", el).oninput = debounce((e) => { L.q = e.target.value; list(); }, 200);
  list();
  show();
}

export async function drills(el, arg) {
  const c = await cat();
  if (arg?.calc) L.drill = "calc";
  el.innerHTML = `<div class="lrn"><div class="lrn-side"><h2>🏋️ Drills</h2><p class="muted small">Ungraded practice - as many as you like.</p>
      <div class="li ${L.drill === "calc" ? "on" : ""}" data-k="calc">🧮 CVSS v3.1 calculator</div>
      ${c.drills.map(([k, l]) => `<div class="li ${k === L.drill ? "on" : ""}" data-k="${k}">${esc(l)}</div>`).join("")}<div class="muted small" id="dr-score"></div></div>
    <div class="lrn-main"><div class="pad" id="dr-q"></div></div></div>`;
  $$(".li", el).forEach((x) => x.onclick = () => { L.drill = x.dataset.k; drills(el); });
  const box = $("#dr-q", el);
  if (L.drill === "calc") return calculator(box, arg?.calc);
  let right = 0, total = 0;
  const next = async () => {
    const q = await vm("drill", { kind: L.drill });
    box.innerHTML = `<h2>${esc(c.drills.find((d) => d[0] === L.drill)[1])}</h2><p class="dq">${esc(q.q)}</p><div class="qopts">${q.options.map((o) => `<button data-o="${esc(o)}">${esc(o)}</button>`).join("")}</div><div id="dq-fb"></div>`;
    $$("[data-o]", box).forEach((b) => b.onclick = () => {
      const ok = b.dataset.o === q.token;
      total += 1; right += ok;
      vm("drill_result", { ok }).catch(() => {});
      $$("[data-o]", box).forEach((x) => { x.disabled = true; if (x.dataset.o === q.token) x.classList.add("right"); else if (x === b) x.classList.add("wrong"); });
      $("#dq-fb", box).innerHTML = `<div class="why">${ok ? "✅ " : "❌ "}${esc(q.explain)}</div><button class="primary" id="dq-n">Next →</button>`;
      $("#dr-score", el).textContent = `This session: ${right}/${total}`;
      $("#dq-n", box).onclick = next;
    });
  };
  next();
}

function calculator(box, start) {
  const cur = { AV: "N", AC: "L", PR: "N", UI: "N", S: "U", C: "H", I: "H", A: "H" };
  if (start) for (const p of String(start).replace(/^CVSS:3\.[01]\//, "").split("/")) { const [k, v] = p.split(":"); if (k in cur) cur[k] = v; }
  const draw = async () => {
    const vec = "CVSS:3.1/" + Object.entries(cur).map(([k, v]) => `${k}:${v}`).join("/");
    const r = await vm("cvss_calc", { vector: vec });
    box.innerHTML = `<h2>🧮 CVSS v3.1 base score calculator</h2><p class="muted">Click the metric values. The score uses the exact FIRST v3.1 formula.</p>
      <div class="calc">${METRICS.map(([k, name, vals]) => `<div class="cm-row"><span class="cm-n">${esc(name)} <span class="mono muted">${k}</span></span><span class="seg">${vals.map(([v, l]) => `<button class="mini ${cur[k] === v ? "on" : ""}" data-k="${k}" data-v="${v}">${esc(l)}</button>`).join("")}</span></div>`).join("")}</div>
      <div class="calc-out"><span class="big-score">${r.score}</span>${sevTag(r.sev)}<div class="mono small">${esc(vec)}</div></div>
      <div class="why small">Try it: change Attack Vector from Network to Local and watch the score drop. Set Scope to Changed on a remote, no-login flaw to reach 10.0.</div>`;
    $$("[data-k]", box).forEach((b) => b.onclick = () => { cur[b.dataset.k] = b.dataset.v; draw(); });
  };
  draw();
}
