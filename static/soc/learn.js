// SOC Analyst - Learn (library, SIEM course, log sources, mission guides, severity) and Playbooks (with runbooks).
import { $, $$, esc, toast, md, modal, closeModal, fmtUTC } from "/static/core.js";
import { S, soc, nav, runSearch } from "./ctx.js";
import * as drawer from "./drawer.js";

export const PAGES = { learn, playbooks };
let CAT = null;
const catalog = async () => CAT || (CAT = await soc("learn_catalog"));

// ============================================================ Learn
const L = { tab: "course", id: null };

async function learn(el, arg) {
  const c = await catalog();
  if (arg?.tab) { L.tab = arg.tab; L.id = arg.id || null; }
  const tabs = [["course", "🔎 SIEM & search course"], ["library", "📚 SOC fundamentals"], ["sources", "🗄️ Log sources"], ["guides", "🧭 Mission guides"], ["severity", "🚦 Severity & procedures"]];
  el.innerHTML = `<div class="lrn"><div class="lrn-side"><h2>🎓 Learn</h2><div class="lrn-tabs">${tabs.map(([k, l]) => `<button class="${k === L.tab ? "on" : ""}" data-t="${k}">${l}</button>`).join("")}</div>
      <div id="lrn-list"></div></div><div class="lrn-main" id="lrn-main"></div></div>`;
  $$(".lrn-tabs button", el).forEach((b) => b.onclick = () => { L.tab = b.dataset.t; L.id = null; learn(el); });
  const list = $("#lrn-list", el), main = $("#lrn-main", el);
  const item = (id, label, sub = "") => `<div class="li ${id === L.id ? "on" : ""}" data-id="${esc(id)}">${esc(label)}${sub ? `<div class="muted small">${esc(sub)}</div>` : ""}</div>`;
  if (L.tab === "course") {
    L.id = L.id || c.course[0].id;
    list.innerHTML = c.course.map((x, i) => item(x.id, `${i + 1}. ${x.title}`)).join("");
    const les = await soc("learn_course", { id: L.id });
    const idx = c.course.findIndex((x) => x.id === L.id);
    main.innerHTML = `<div class="pad"><div class="muted">Lesson ${idx + 1} of ${c.course.length}</div><h1>${esc(les.title)}</h1><div class="why">${esc(les.why)}</div>
      <div class="md">${md(les.body)}</div>
      <h3>Try it on the Practice Range</h3><p class="muted small">The Practice Range is a sample day of Kestrel logs that's always available - no mission needed.</p>
      ${les.tries.map((q, i) => `<div class="try"><code>${esc(q)}</code><button class="mini primary" data-try="${i}">▶ Run</button><div class="try-out" id="try-${i}"></div></div>`).join("")}
      <div class="row lrn-nav">${idx > 0 ? `<button data-go="${c.course[idx - 1].id}">← Previous</button>` : ""}<span class="grow"></span>${idx < c.course.length - 1 ? `<button class="primary" data-go="${c.course[idx + 1].id}">Next lesson →</button>` : ""}</div></div>`;
    $$("[data-try]", main).forEach((b) => b.onclick = () => tryIt(les.tries[+b.dataset.try], $(`#try-${b.dataset.try}`, main)));
    $$("[data-go]", main).forEach((b) => b.onclick = () => { L.id = b.dataset.go; learn(el); });
  } else if (L.tab === "library") {
    L.id = L.id || c.articles[0].id;
    list.innerHTML = c.article_cats.map((cat) => `<div class="lcat">${esc(cat)}</div>` + c.articles.filter((a) => a.cat === cat).map((a) => item(a.id, a.title)).join("")).join("");
    const a = await soc("learn_article", { id: L.id });
    const i = c.articles.findIndex((x) => x.id === L.id);
    main.innerHTML = `<div class="pad"><div class="muted">${esc(a.cat)}</div><h1>${esc(a.title)}</h1><div class="why">${esc(a.why)}</div><div class="md">${md(a.body)}</div>
      <div class="row lrn-nav">${i > 0 ? `<button data-go="${c.articles[i - 1].id}">← ${esc(c.articles[i - 1].title)}</button>` : ""}<span class="grow"></span>
        <button id="lr-quiz">🧑‍🏫 Quiz me on this</button>${i < c.articles.length - 1 ? `<button class="primary" data-go="${c.articles[i + 1].id}">${esc(c.articles[i + 1].title)} →</button>` : ""}</div></div>`;
    $$("[data-go]", main).forEach((b) => b.onclick = () => { L.id = b.dataset.go; learn(el); });
    $("#lr-quiz", main).onclick = () => drawer.mentorAsk(`Quiz me with one short question about "${a.title}", then explain the answer after I reply.`);
  } else if (L.tab === "sources") {
    list.innerHTML = c.sources.map((s) => item(s.index, `index=${s.index}`)).join("");
    L.id = L.id || c.sources[0].index;
    const src = c.sources.find((s) => s.index === L.id);
    main.innerHTML = `<div class="pad"><h1><code>index=${esc(src.index)}</code></h1><p>${esc(src.desc)}</p>
      <h3>A real example from the Practice Range</h3><div id="src-ex" class="try-out"></div>
      <h3>Its fields</h3><div id="src-f"></div></div>`;
    const r = await soc("range_search", { query: `index=${src.index}` });
    $("#src-ex", main).innerHTML = r.events.slice(0, 5).map((e) => `<div class="ev-raw mono small">${esc(e.raw)}</div>`).join("") || `<p class="muted">No events on the range for this source.</p>`;
    $("#src-f", main).innerHTML = `<table class="tbl"><tr><th>Field</th><th>Distinct values</th><th>Common values</th></tr>${r.fields.map((f) =>
      `<tr><td class="mono">${esc(f.field)}</td><td>${f.distinct}</td><td class="small">${f.top.slice(0, 4).map(([v]) => esc(v)).join(" · ")}</td></tr>`).join("")}</table>`;
  } else if (L.tab === "guides") {
    list.innerHTML = c.chapters.map((ch) => `<div class="lcat">Ch ${ch.n}: ${esc(ch.title)}</div>` + c.missions.filter((m) => m.chapter === ch.n).map((m) => item(m.id, `${m.id} ${m.title}`)).join("")).join("");
    L.id = L.id || c.missions[0].id;
    const g = await soc("learn_mission", { id: L.id });
    main.innerHTML = `<div class="pad"><div class="muted">Chapter ${g.chapter} · Mission ${g.id} · full step-by-step guide</div><h1>${esc(g.title)}</h1>
      <p>${esc(g.brief)}</p><div class="label">You'll learn</div><ul>${g.learn.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
      <p class="muted small">This guide uses a sample run of the mission. Your own run has different IPs, users and numbers - follow the method, not the values.</p>
      ${g.objectives.map((o, i) => `<div class="gobj"><h3>${i + 1}. ${esc(o.text)}</h3>${o.guide.length ? `<ol class="guide">${o.guide.map((s) => `<li>${esc(s.say)}${s.spl ? `<div class="g-spl"><code>${esc(s.spl)}</code></div>` : ""}${s.where ? ` <span class="tag">${esc(s.where)}</span>` : ""}</li>`).join("")}</ol>` : `<p class="muted">No extra steps - use what you've learned.</p>`}
        ${o.explain ? `<div class="o-exp">💡 ${esc(o.explain)}</div>` : ""}</div>`).join("")}
      <div class="label">Debrief</div><p>${esc(g.debrief)}</p></div>`;
  } else {
    list.innerHTML = item("sev", "Severity & SLA matrix") + c.procedures.map((p) => item(p.id, p.title)).join("");
    L.id = L.id || "sev";
    if (L.id === "sev") {
      const sv = await soc("learn_severity");
      main.innerHTML = `<div class="pad"><h1>🚦 Severity & SLA</h1><table class="tbl"><tr><th>Level</th><th>Acknowledge</th><th>Resolve</th><th>Examples</th><th>Who</th></tr>
        ${sv.levels.map((l) => `<tr><td><b>${l.p}</b> ${esc(l.name)}</td><td>${esc(l.ack)}</td><td>${esc(l.resolve)}</td><td class="small">${esc(l.examples)}</td><td class="small">${esc(l.who)}</td></tr>`).join("")}</table>
        <pre class="code">${esc(sv.rules)}</pre><p class="muted small">In the SIEM, P1 = critical, P2 = high, P3 = medium, P4 = low.</p></div>`;
    } else {
      const p = await soc("learn_playbook", { id: L.id });
      main.innerHTML = `<div class="pad"><h1>${esc(p.title)}</h1><pre class="code proc">${esc(p.text)}</pre></div>`;
    }
  }
  $$(".li", list).forEach((x) => x.onclick = () => { L.id = x.dataset.id; learn(el); });
}

async function tryIt(q, out) {
  out.innerHTML = `<span class="muted">Running…</span>`;
  try {
    const r = await soc("range_search", { query: q });
    if (r.type === "table") {
      out.innerHTML = `<div class="muted small">${r.total} results</div><table class="tbl"><tr>${r.columns.map((c) => `<th>${esc(c)}</th>`).join("")}</tr>
        ${r.rows.slice(0, 12).map((row) => `<tr>${row.map((v) => `<td>${esc(v)}</td>`).join("")}</tr>`).join("")}</table>`;
    } else {
      out.innerHTML = `<div class="muted small">${r.total.toLocaleString()} events - newest 6:</div>${r.events.slice(0, 6).map((e) => `<div class="ev-raw mono small">${esc(e.raw)}</div>`).join("")}`;
    }
  } catch (e) { out.innerHTML = `<span class="bad">${esc(e.message)}</span>`; }
}

// ============================================================ Playbooks (with runbooks)
const PB = { id: null, showRB: localStorage.getItem("soc.rb") === "1", lang: "spl", checks: {} };
const RB_LANGS = ["spl", "bash", "powershell", "python"];
const RB_LABEL = { spl: "SIEM (SPL)", bash: "Bash", powershell: "PowerShell", python: "Python" };

async function playbooks(el, arg) {
  const c = await catalog();
  if (arg?.id) PB.id = arg.id;
  PB.id = PB.id || c.playbooks[0].id;
  const cats = [...new Set(c.playbooks.map((p) => p.cat))];
  el.innerHTML = `<div class="lrn"><div class="lrn-side"><h2>📒 Playbooks</h2><input id="pb-f" placeholder="Filter…" style="width:100%;margin-bottom:6px">
      <div id="pb-list">${cats.map((cat) => `<div class="lcat">${esc(cat)}</div>` + c.playbooks.filter((p) => p.cat === cat).map((p) =>
        `<div class="li ${p.id === PB.id ? "on" : ""}" data-id="${p.id}">${esc(p.title)}<div class="muted small">${esc(p.sev)}</div></div>`).join("")).join("")}
        <div class="lcat">Procedures</div>${c.procedures.map((p) => `<div class="li" data-proc="${p.id}">${esc(p.title)}</div>`).join("")}</div></div>
    <div class="lrn-main" id="pb-main"></div></div>`;
  $("#pb-f", el).oninput = (e) => { const q = e.target.value.toLowerCase(); $$("#pb-list .li", el).forEach((x) => x.style.display = x.textContent.toLowerCase().includes(q) ? "" : "none"); };
  $$("[data-id]", el).forEach((x) => x.onclick = () => { PB.id = x.dataset.id; playbooks(el); });
  $$("[data-proc]", el).forEach((x) => x.onclick = () => nav("learn", { tab: "severity", id: x.dataset.proc }));
  await drawPlaybook($("#pb-main", el));
}

async function drawPlaybook(main) {
  const { playbook: p, runbooks: RB } = await soc("learn_playbook", { id: PB.id });
  main.innerHTML = `<div class="pad pb">
    <div class="pb-head"><h1>${esc(p.title)}</h1><label class="pb-rbtoggle"><input type="checkbox" id="pb-rb" ${PB.showRB ? "checked" : ""}> 📘 Show runbooks</label></div>
    <div class="row wrap"><span class="tag">${esc(p.cat)}</span>${p.sev !== "-" ? `<span class="tag">Default severity: ${esc(p.sev)}</span>` : ""}${p.mitre.map((m) => `<span class="tag">${esc(m)}</span>`).join("")}</div>
    <p class="pb-purpose">${esc(p.purpose)}</p>
    <div class="two"><div class="panel"><div class="label">Trigger - when this playbook starts</div>${esc(p.trigger)}</div><div class="panel"><div class="label">Scope</div>${esc(p.scope)}</div></div>
    <div class="panel"><div class="label">Who does what</div><table class="tbl">${p.roles.map(([w, d]) => `<tr><td class="nowrap"><b>${esc(w)}</b></td><td>${esc(d)}</td></tr>`).join("")}</table></div>
    <div class="panel"><div class="label">The flow</div>${flow(p.phases.map((ph, i) => ({ text: `${i + 1}. ${ph.name} - ${ph.goal}`, gate: ph.gate })), "pb")}</div>
    ${p.tp_signs.length ? `<div class="two"><div class="panel tp"><div class="label">Signs it's REAL</div><ul>${p.tp_signs.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>
      <div class="panel fp"><div class="label">Common benign / false positives</div><ul>${p.fp_signs.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div></div>` : ""}
    <h2>Phases ${PB.showRB ? `<span class="muted small">- runbooks shown</span>` : `<span class="muted small">- tick "Show runbooks" for the step-by-step detail</span>`}</h2>
    ${p.phases.map((ph, i) => `<div class="phase"><div class="ph-h"><span class="ph-n">${i + 1}</span><b>${esc(ph.name)}</b><span class="tag">👤 ${esc(ph.owner)}</span></div>
      <div class="ph-goal">${esc(ph.goal)}</div><ul>${ph.objectives.map((o) => `<li>${esc(o)}</li>`).join("")}</ul>
      ${ph.gate ? `<div class="gate"><b>◇ Decision:</b> ${esc(ph.gate[0])}<div><span class="yes">Yes →</span> ${esc(ph.gate[1])}</div><div><span class="no">No →</span> ${esc(ph.gate[2])}</div></div>` : ""}
      ${ph.exit ? `<div class="muted small"><b>Phase is done when:</b> ${esc(ph.exit)}</div>` : ""}
      ${ph.runbooks.length ? `<div class="rbchips">Runbooks: ${ph.runbooks.map((r) => `<a href="#" data-rbj="${r}" data-ph="${i}">${esc(r)} ${esc(RB[r].title)}</a>`).join("")}</div>` : ""}
      ${PB.showRB ? ph.runbooks.map((r) => runbook(p.id, i, RB[r])).join("") : ""}</div>`).join("")}
    <div class="panel"><div class="label">Your report must include</div>${esc(p.report)}</div></div>`;
  $("#pb-rb", main).onchange = (e) => { PB.showRB = e.target.checked; localStorage.setItem("soc.rb", PB.showRB ? "1" : "0"); const y = main.scrollTop; drawPlaybook(main).then(() => main.scrollTop = y); };
  $$("[data-rbj]", main).forEach((a) => a.onclick = async (e) => {
    e.preventDefault();
    if (!PB.showRB) { PB.showRB = true; localStorage.setItem("soc.rb", "1"); await drawPlaybook(main); }
    const t = main.querySelector(`.rb[data-rb="${a.dataset.rbj}"][data-ph="${a.dataset.ph}"]`);
    if (t) { t.open = true; t.scrollIntoView({ behavior: "smooth", block: "start" }); }
  });
  $$(".rb-langs button", main).forEach((b) => b.onclick = () => { PB.lang = b.dataset.l; const y = main.scrollTop; drawPlaybook(main).then(() => main.scrollTop = y); });
  $$(".rb-steps input", main).forEach((x) => x.onchange = () => { PB.checks[x.dataset.k] = x.checked; x.closest("li").classList.toggle("done", x.checked); });
  $$("[data-copy]", main).forEach((b) => b.onclick = () => navigator.clipboard.writeText(b.dataset.copy).then(() => toast("Copied", "")));
  $$("[data-runq]", main).forEach((b) => b.onclick = () => S.sess?.session ? runSearch(b.dataset.runq) : toast("Search", "Start a mission or shift to search its logs - or try it in Learn ▸ SIEM course on the Practice Range.", "warn"));
  $$("[data-expl]", main).forEach((b) => b.onclick = () => drawer.mentorAsk(`Explain this ${b.dataset.l} command line by line for a beginner:\n${b.dataset.expl}`));
}

function runbook(pid, phase, rb) {
  return `<details class="rb" data-rb="${rb.id}" data-ph="${phase}" open><summary><span class="rbid">${esc(rb.id)}</span> ${esc(rb.title)} <span class="muted">- ${rb.steps.length} steps</span></summary>
    <div class="rb-body"><div class="small"><b>Purpose:</b> ${esc(rb.purpose)}<br><b>Use it when:</b> ${esc(rb.when)}<br><b>You need:</b> ${rb.needs.map(esc).join(" · ")}</div>
      <details class="rb-flow"><summary>🔀 Flow diagram</summary>${flow(rb.steps.map((st, i) => ({ text: `${i + 1}. ${st.t}`, gate: st.gate })), rb.id + phase)}</details>
      <ol class="rb-steps">${rb.steps.map((st, i) => {
        const k = `${pid}|${phase}|${rb.id}|${i}`;
        const langs = RB_LANGS.filter((l) => st.cmds[l]);
        const l = langs.includes(PB.lang) ? PB.lang : langs[0];
        return `<li class="${PB.checks[k] ? "done" : ""}"><label><input type="checkbox" data-k="${esc(k)}" ${PB.checks[k] ? "checked" : ""}> <b>${esc(st.t)}</b></label>
          ${st.where ? `<span class="where">📍 ${esc(st.where)}</span>` : ""}${st.do ? `<div>${esc(st.do)}</div>` : ""}
          ${l ? `<div class="rb-cmd"><span class="rb-langs">${langs.map((x) => `<button class="mini ${x === l ? "on" : ""}" data-l="${x}">${RB_LABEL[x]}</button>`).join("")}</span>
            <pre class="code">${esc(st.cmds[l])}</pre><div class="row">${l === "spl" ? `<button class="mini primary" data-runq="${esc(st.cmds[l])}">▶ Run in Search</button>` : ""}
            <button class="mini" data-copy="${esc(st.cmds[l])}">Copy</button><button class="mini" data-expl="${esc(st.cmds[l])}" data-l="${RB_LABEL[l]}">🧑‍🏫 Explain</button></div></div>` : ""}
          ${st.expect ? `<div class="expect">✔ <b>What you should see:</b> ${esc(st.expect)}</div>` : ""}
          ${st.gate ? `<div class="gate"><b>◇ ${esc(st.gate[0])}</b><div><span class="yes">Yes →</span> ${esc(st.gate[1])}</div><div><span class="no">No →</span> ${esc(st.gate[2])}</div></div>` : ""}
          ${st.record ? `<div class="record">📝 <b>Write down:</b> ${esc(st.record)}</div>` : ""}</li>`;
      }).join("")}</ol><div class="muted small"><b>Runbook is done when:</b> ${esc(rb.done)}</div></div></details>`;
}

// flow diagram: boxes top-to-bottom, decision diamonds branch "Yes" to the right, "No" continues down
function flow(nodes, key) {
  const W = 760, CX = 200, BW = 330, SX = 420, SW = 320, LH = 15;
  const wrap = (t, n) => { const out = []; let line = ""; for (const w of String(t).split(" ")) { if ((line + " " + w).trim().length > n) { if (line) out.push(line); line = w; } else line = (line + " " + w).trim(); } if (line) out.push(line); return out; };
  const txt = (lines, x, y, cls = "") => lines.map((l, i) => `<text x="${x}" y="${y + i * LH}" text-anchor="middle" class="${cls}">${esc(l)}</text>`).join("");
  const id = "fa" + String(key).replace(/\W/g, "");
  const arrow = (x1, y1, x2, y2) => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" class="fl-ln" marker-end="url(#${id})"/>`;
  let y = 10, g = `<rect x="${CX - 50}" y="${y}" width="100" height="26" rx="13" class="fl-term"/>${txt(["Start"], CX, y + 17)}`;
  y += 26;
  for (const n of nodes) {
    g += arrow(CX, y, CX, y + 22); y += 22;
    const Ls = wrap(n.text, 44), h = Ls.length * LH + 16;
    g += `<rect x="${CX - BW / 2}" y="${y}" width="${BW}" height="${h}" rx="6" class="fl-box"/>${txt(Ls, CX, y + 19)}`;
    y += h;
    if (n.gate) {
      g += arrow(CX, y, CX, y + 20); y += 20;
      const Q = wrap(n.gate[0], 30), dh = Math.max(64, Q.length * LH + 34), dw = 300;
      g += `<polygon points="${CX},${y} ${CX + dw / 2},${y + dh / 2} ${CX},${y + dh} ${CX - dw / 2},${y + dh / 2}" class="fl-dia"/>${txt(Q, CX, y + dh / 2 - (Q.length - 1) * LH / 2 + 4, "fl-q")}`;
      const Y = wrap(n.gate[1], 42), yh = Y.length * LH + 14, ym = y + dh / 2;
      g += arrow(CX + dw / 2, ym, SX, ym) + `<text x="${CX + dw / 2 + 12}" y="${ym - 6}" class="fl-yes">Yes</text>`;
      g += `<rect x="${SX}" y="${ym - yh / 2}" width="${SW}" height="${yh}" rx="6" class="fl-side"/>${txt(Y, SX + SW / 2, ym - yh / 2 + 18)}`;
      y += dh;
      g += `<text x="${CX + 8}" y="${y + 14}" class="fl-no">No</text>`;
      if (n.gate[2]) {
        const N = wrap("→ " + n.gate[2], 44);
        g += arrow(CX, y, CX, y + 20); y += 20;
        const nh = N.length * LH + 12;
        g += `<rect x="${CX - BW / 2}" y="${y}" width="${BW}" height="${nh}" rx="6" class="fl-note"/>${txt(N, CX, y + 17, "fl-small")}`;
        y += nh;
      }
    }
  }
  g += arrow(CX, y, CX, y + 22); y += 22;
  g += `<rect x="${CX - 50}" y="${y}" width="100" height="26" rx="13" class="fl-term"/>${txt(["Done"], CX, y + 17)}`;
  y += 36;
  return `<svg class="flow" viewBox="0 0 ${W} ${y}" style="max-width:${W}px"><defs><marker id="${id}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="fl-head"/></marker></defs>${g}</svg>`;
}
