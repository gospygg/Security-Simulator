// AppSec - tasks: the drawer list and the Tasks page (one renderer per task type), plus result screens.
import { $, $$, esc, toast, modal, closeModal, md, confirmBox } from "/static/core.js";
import { S, sec, stars, refreshSession } from "./ctx.js";
import { sessionChanged, mentorAsk, startMission, drawCtx, drawDrawer, go } from "./app.js";
import { findingsHtml } from "./proxy.js";

const ICON = { exploit: "💥", flag: "🚩", answer: "✏️", quiz: "❓", review: "🔍", sast: "🧾", dast: "🛰️", encode: "🧩", regex: "✅", headers: "📨", report: "📝" };
const INLINE = new Set(["exploit", "flag", "answer", "quiz"]);

// ------------------------------------------------------------------ drawer list
export function drawerList(body) {
  const sv = S.sess || {};
  const s = sv.session;
  if (!s) {
    body.innerHTML = `<div class="dr-pad"><h3>Nothing running</h3><p class="muted">Start a mission, Free Roam, a sprint or the sandbox on <a href="#" id="dl-home">AppSec Home</a>.</p></div>`;
    $("#dl-home", body).onclick = (e) => { e.preventDefault(); go("home"); };
    return;
  }
  const m = sv.mission;
  const jobs = sv.jobs || [];
  body.innerHTML = `<div class="dr-pad">${m ? `<div class="muted small">Chapter ${m.chapter} · Mission ${m.id}</div><h3>${esc(m.title)}</h3>
      <details class="brief-d"><summary>💬 ${esc(m.who)}</summary><p>${esc(m.brief)}</p></details>` : `<h3>${esc(s.title)}</h3>`}
    ${s.kind === "practice" ? `<p class="muted small">The sandbox has no tasks - use the Proxy freely, change levels in ⚙️ Levels, and run the Scanner.</p>` : ""}
    ${s.kind === "free" && sv.free ? `<div class="kpis small"><div class="kpi"><b>${sv.free.rating}</b><span>${esc(sv.free.level)}</span></div><div class="kpi"><b>${sv.free.streak}</b><span>Streak</span></div></div>` : ""}
    <div class="dl">${(s.kind === "free" ? jobs.slice(-1) : jobs).map((j) => taskCard(j)).join("")}</div>
    ${s.kind === "story" ? `<button class="primary wide" id="dl-finish" ${m.complete ? "" : "disabled"}>🏁 Finish mission</button>` : ""}
    ${s.kind === "free" ? `<button class="wide ${jobs[jobs.length - 1]?.done ? "primary" : ""}" id="dl-next">${jobs[jobs.length - 1]?.done ? "Next task ▶" : "Skip this task ▶"}</button>` : ""}</div>`;
  wireCards(body);
  $("#dl-finish", body)?.addEventListener("click", finishMission);
  $("#dl-next", body)?.addEventListener("click", nextFree);
}

function taskCard(j) {
  let inner = "";
  if (j.type === "exploit") {
    inner = `${j.need > 1 ? `<div class="small">Found ${j.found.length} / ${j.need}: ${j.found.map(esc).join(", ") || "none yet"}</div>` : ""}
      ${j.done ? "" : `<div class="muted small">Checked automatically - do it in the Proxy. A 💥 toast appears when it works.</div>`}`;
  } else if (j.type === "flag" || j.type === "answer") {
    inner = j.done ? (j.explain ? `<div class="why small">${esc(j.explain)}</div>` : "")
      : `<div class="row"><input data-ans="${j.key}" placeholder="${j.type === "flag" ? "FLAG{...}" : "your answer"}" class="grow"><button class="mini primary" data-sub="${j.key}">Check</button></div>`;
  } else if (j.type === "quiz") {
    inner = j.done ? `<div class="why small">${esc(j.explain || "")}</div>` : j.options ? `<div class="opts small">${j.options.map(([k, v]) => `<button class="opt mini" data-q="${j.key}" data-a="${esc(k)}"><b>${esc(k)}</b> ${esc(v)}</button>`).join("")}</div>`
      : `<div class="row"><input data-ans="${j.key}" placeholder="your answer" class="grow"><button class="mini primary" data-sub="${j.key}">Check</button></div>`;
    if (!j.done && j.explain) inner += `<div class="why small">${esc(j.explain)}</div>`;
  } else {
    inner = `<button class="mini ${j.done ? "ghost" : "primary"}" data-open="${j.key}">${j.done ? "Review result" : "Open ▶"}</button>`;
  }
  const guide = INLINE.has(j.type) && j.guide_total ? `${j.guide.length ? `<ol class="guide">${j.guide.map((g) => `<li>${esc(g)}</li>`).join("")}</ol>` : ""}
    ${!j.done && j.guide.length < j.guide_total ? `<button class="mini ghost" data-hint="${j.key}">💡 Hint ${j.guide.length + 1} of ${j.guide_total}</button>` : ""}` : "";
  return `<div class="tcard ${j.done ? "done" : ""}"><div class="tc-h"><span>${j.done ? "✅" : ICON[j.type] || "•"}</span><span>${esc(j.title)}</span>${j.done && j.score != null ? `<span class="sc">${j.score}</span>` : ""}</div>${inner}${guide}</div>`;
}

function wireCards(body) {
  $$("[data-sub]", body).forEach((b) => b.onclick = () => submitAnswer(b.dataset.sub, $(`[data-ans="${b.dataset.sub}"]`, body).value));
  $$("[data-ans]", body).forEach((i) => i.onkeydown = (e) => { if (e.key === "Enter") submitAnswer(i.dataset.ans, i.value); });
  $$("[data-q]", body).forEach((b) => b.onclick = () => submitAnswer(b.dataset.q, b.dataset.a));
  $$("[data-hint]", body).forEach((b) => b.onclick = async () => { try { await sec("hint", { key: b.dataset.hint }); await refreshSession(); drawDrawer(); } catch (e) { toast("Hint", e.message, "warn"); } });
  $$("[data-open]", body).forEach((b) => b.onclick = () => go("tasks", { key: b.dataset.open }));
}

async function submitAnswer(key, answer) {
  if (!String(answer).trim()) return;
  try {
    const r = await sec("submit", { key, answer });
    toast(r.correct ? "Correct ✅" : "Not quite", r.correct ? "" : "Check the hint or ask the mentor.", r.correct ? "good" : "warn");
    await sessionChanged();
    if (S.page === "tasks") page($("#as-page", S.root), { key: S.jobKey });
  } catch (e) { toast("Answer", e.message, "bad"); }
}

// ------------------------------------------------------------------ Tasks page
export async function page(el, arg) {
  await refreshSession();
  const sv = S.sess;
  if (!sv.session) { go("home"); return; }
  const jobs = sv.jobs || [];
  if (arg?.key) S.jobKey = arg.key;
  const visible = sv.session.kind === "free" ? jobs.slice(-1) : jobs;
  if (!visible.some((j) => j.key === S.jobKey)) S.jobKey = (visible.find((j) => !j.done && !INLINE.has(j.type)) || visible.find((j) => !j.done) || visible[0])?.key;
  const j = jobs.find((x) => x.key === S.jobKey);
  el.innerHTML = `<div class="tk"><div class="tk-list">${visible.map((x) => `<button class="tk-it ${x.key === S.jobKey ? "on" : ""} ${x.done ? "done" : ""}" data-k="${x.key}">
      <span>${x.done ? "✅" : ICON[x.type]}</span><span class="grow">${esc(x.title.length > 70 ? x.title.slice(0, 68) + "…" : x.title)}</span>${x.score != null ? `<b class="sc">${x.score}</b>` : ""}</button>`).join("") || `<p class="muted pad-s">No tasks in the sandbox.</p>`}
      ${sv.session.kind === "free" ? `<button class="${visible[0]?.done ? "primary" : ""} wide" id="tk-next">${visible[0]?.done ? "Next task ▶" : "Skip ▶"}</button>` : ""}
      ${sv.session.kind === "story" ? `<button class="primary wide" id="tk-finish" ${sv.mission.complete ? "" : "disabled"}>🏁 Finish mission</button>` : ""}</div>
    <div class="tk-main" id="tk-main"></div></div>`;
  $$(".tk-it", el).forEach((b) => b.onclick = () => page(el, { key: b.dataset.k }));
  $("#tk-next", el)?.addEventListener("click", nextFree);
  $("#tk-finish", el)?.addEventListener("click", finishMission);
  if (j) await renderJob($("#tk-main", el), j);
}

async function renderJob(box, j) {
  const head = `<div class="tk-head"><span class="tag">${ICON[j.type]} ${j.type}</span>${j.done ? `<span class="tag ok">done · ${j.score}</span>` : ""}</div>`;
  const R = { review, sast: triage, dast: triage, encode, regex, headers, report }[j.type];
  if (!R) {
    box.innerHTML = head + `<h2>${esc(j.title)}</h2><div class="tcard-big">${taskCard(j)}</div>
      ${j.type === "exploit" || j.type === "flag" ? `<button class="primary" id="tk-px">🛰️ Open the Proxy</button>` : ""}`;
    wireCards(box);
    $("#tk-px", box)?.addEventListener("click", () => go("proxy"));
    return;
  }
  await R(box, j, head);
}

const rerender = async (box, key) => { await sessionChanged(); const j = (S.sess.jobs || []).find((x) => x.key === key); if (j) renderJob(box, j); };

// ---- code review
async function review(box, j, head) {
  const r = j.review;
  const sel = new Set();
  const lines = r.code.split("\n");
  box.innerHTML = head + `<h2>🔍 ${esc(r.title)} <span class="muted small">(${esc(r.lang)})</span></h2>
    <p class="muted">Click the vulnerable line(s) - or none if the code is safe. Then pick the class and the right fix.</p>
    <div class="code-rev">${lines.map((l, i) => `<div class="cl" data-l="${i + 1}"><span class="ln">${i + 1}</span><code>${esc(l) || " "}</code></div>`).join("")}</div>
    <div class="two"><div><div class="label">Vulnerability class</div><select id="rv-cls"><option value="">- choose -</option>${r.classes.map((c) => `<option>${esc(c)}</option>`).join("")}</select></div>
      <div><div class="label">Best fix</div>${r.fixes.map((f, i) => `<label class="opt-row"><input type="radio" name="rv-fix" value="${i}"> ${esc(f)}</label>`).join("")}</div></div>
    <div class="row"><button class="primary" id="rv-go" ${j.done ? "disabled" : ""}>Submit review</button><button class="mini ghost" id="rv-ask">🧑‍🏫 Talk it through with Elena</button></div><div id="rv-res"></div>`;
  $$(".cl", box).forEach((c) => c.onclick = () => { if (j.done) return; const n = +c.dataset.l; sel.has(n) ? sel.delete(n) : sel.add(n); c.classList.toggle("sel", sel.has(n)); });
  $("#rv-ask", box).onclick = () => mentorAsk("Help me review this code. What questions should I ask about each line? Don't tell me the answer yet.");
  if (j.result) return showReview(box, j.result);
  $("#rv-go", box).onclick = async () => {
    const fix = box.querySelector("input[name=rv-fix]:checked");
    if (!$("#rv-cls", box).value || !fix) return toast("Review", "Choose a class and a fix.", "warn");
    const g = await sec("submit", { key: j.key, lines: [...sel], cls: $("#rv-cls", box).value, fix: +fix.value });
    toast(g.passed ? "Good review ✅" : "Reviewed", `${g.score}/100`, g.passed ? "good" : "warn");
    await afterSubmit(g);
    rerender(box, j.key);
  };
}

function showReview(box, g) {
  $$(".cl", box).forEach((c) => c.classList.toggle("bad-line", g.answer.lines.includes(+c.dataset.l)));
  $("#rv-res", box).innerHTML = `<div class="grade ${g.passed ? "ok" : "no"}"><div class="g-h"><b>${g.passed ? "✅ Good review" : "Not quite"}</b><span class="g-s">${g.score}/100</span></div>
    <table class="kv">${g.items.map(([n, p, m, t]) => `<tr><td>${esc(n)}</td><td>${p}/${m}</td><td class="small">${esc(t)}</td></tr>`).join("")}</table>
    <div class="label">Answer</div><p><b>${esc(g.answer.cls)}</b> ${g.answer.cwe !== "-" ? `· ${esc(g.answer.cwe)} · ${esc(g.answer.owasp)}` : ""}</p><p>${esc(g.explain)}</p>
    <div class="label">The fix</div><p>${esc(g.answer.fix)}</p><pre class="code">${esc(g.secure)}</pre></div>`;
}

// ---- SAST / DAST triage
async function triage(box, j, head) {
  const marks = {};
  const isDast = j.type === "dast";
  const draw_ = () => {
    box.innerHTML = head + `<h2>${isDast ? "🛰️ Scan the portal and triage" : "🧾 Triage the SAST findings"}</h2>
      <p class="muted">${isDast ? "Run the scanner, then decide for each finding: real, or a false positive? Verify anything unsure in Repeater." :
        "The tool flagged these lines. Read each piece of code: is the finding real, or a false positive?"}</p>
      ${isDast && !j.findings ? `<button class="primary" id="tr-scan">Run the scan</button>` : ""}
      <div id="tr-list"></div>${j.findings && !j.done ? `<button class="primary" id="tr-go">Submit triage</button>` : ""}<div id="tr-res"></div>`;
    if (j.findings) {
      $("#tr-list", box).innerHTML = isDast ? findingsHtml(j.findings, j.done ? null : marks) : j.findings.map((f) => `<div class="sast"><div class="row"><b>#${f.n}</b><span class="mono small">${esc(f.file)}:${f.line}</span>
          <span class="tag">${esc(f.cls)}</span><span class="muted small">${esc(f.rule)}</span><span class="grow"></span>
          ${j.done ? "" : `<label class="check inline"><input type="radio" name="m${f.n}" value="tp"> Real</label><label class="check inline"><input type="radio" name="m${f.n}" value="fp"> False positive</label>`}</div>
          <div class="code-rev small">${f.code.split("\n").map((l, i) => `<div class="cl ${i + 1 === f.line ? "flag" : ""}"><span class="ln">${i + 1}</span><code>${esc(l) || " "}</code></div>`).join("")}</div></div>`).join("");
      $$("input[type=radio]", box).forEach((r) => r.onchange = () => { marks[r.name.slice(1)] = r.value; });
    }
    $("#tr-scan", box)?.addEventListener("click", async () => { $("#tr-list", box).innerHTML = `<div class="loading">Scanning…</div>`; j = await sec("scan_job", { key: j.key }); draw_(); });
    $("#tr-go", box)?.addEventListener("click", async () => {
      if (Object.keys(marks).length < j.findings.length) return toast("Triage", "Decide on every finding first.", "warn");
      const r = await sec("submit", { key: j.key, marks });
      toast("Triage scored", `${r.score}/100`, r.score >= 80 ? "good" : "warn");
      await afterSubmit(r);
      rerender(box, j.key);
    });
    if (j.result) $("#tr-res", box).innerHTML = `<div class="grade ${j.result.score >= 80 ? "ok" : "no"}"><div class="g-h"><b>Triage</b><span class="g-s">${j.result.score}/100</span></div>
      <table class="tbl small">${j.result.rows.map((r) => `<tr><td>${r.ok ? "✅" : "❌"}</td><td>#${r.n} ${esc(r.title)}</td><td>you: ${r.you === "tp" ? "real" : r.you === "fp" ? "FP" : "-"}</td>
        <td>answer: <b>${r.truth === "tp" ? "real" : "false positive"}</b></td><td class="small">${esc(r.why)}</td></tr>`).join("")}</table></div>`;
  };
  draw_();
}

// ---- encoding drills
async function encode(box, j, head) {
  box.innerHTML = head + `<h2>🧩 Decoder drills</h2><p class="muted">Use the Proxy's Decoder if you like. Two misses on one item shows the answer.</p>
    ${j.items.map((it, i) => `<div class="enc ${it.done ? "done" : ""}"><pre class="prompt">${esc(it.q)}</pre>
      ${it.done ? `<div class="good small">✅ ${esc(it.answer || "")}</div>` : it.options ? `<div class="row wrap">${it.options.map((o) => `<button class="mini" data-i="${i}" data-a="${esc(o)}">${esc(o)}</button>`).join("")}</div>`
        : `<div class="row"><input data-in="${i}" class="grow mono"><button class="mini primary" data-go="${i}">Check</button></div>`}
      ${!it.done && it.answer ? `<div class="warn small">Answer: <span class="mono">${esc(it.answer)}</span> - type it in to finish.</div>` : ""}
      ${it.explain ? `<div class="why small">${esc(it.explain)}</div>` : ""}</div>`).join("")}`;
  const send = async (i, a) => {
    const r = await sec("submit", { key: j.key, item: i, answer: a });
    toast(r.correct ? "Correct ✅" : "Not quite", "", r.correct ? "good" : "warn");
    await afterSubmit(r);
    rerender(box, j.key);
  };
  $$("[data-go]", box).forEach((b) => b.onclick = () => send(+b.dataset.go, $(`[data-in="${b.dataset.go}"]`, box).value));
  $$("[data-in]", box).forEach((i) => i.onkeydown = (e) => { if (e.key === "Enter") send(+i.dataset.in, i.value); });
  $$("[data-a]", box).forEach((b) => b.onclick = () => send(+b.dataset.i, b.dataset.a));
}

// ---- validation regex
export function regexUI(box, v, last, onTest, sample, done) {
  box.innerHTML = `<h2>✅ ${esc(v.title)}</h2><div class="prompt">${esc(v.rule)}</div>
    <div class="two"><div><div class="label">Must be accepted (examples)</div>${v.accept.map((a) => `<div class="mono small good">✔ ${esc(a)}</div>`).join("")}</div>
      <div><div class="label">Must be rejected (examples)</div>${v.reject.map((a) => `<div class="mono small bad">✘ ${esc(a)}</div>`).join("")}</div></div>
    <p class="muted small">Your pattern must match the WHOLE value (it's tested with fullmatch). More hidden test values are checked too.</p>
    <div class="row"><input id="rx-p" class="grow mono" placeholder="[a-z0-9_]{3,16}" value="${esc(last?.pattern || "")}"><button class="primary" id="rx-go" ${done ? "disabled" : ""}>Test</button></div>
    <div id="rx-out">${last ? rxResult(last) : ""}</div>${sample ? `<div class="label">One good answer</div><pre class="code">${esc(sample)}</pre>` : ""}`;
  $("#rx-go", box).onclick = () => onTest($("#rx-p", box).value);
  $("#rx-p", box).onkeydown = (e) => { if (e.key === "Enter") onTest(e.target.value); };
}

export function rxResult(r) {
  if (r.error) return `<p class="bad">${esc(r.error)}</p>`;
  return `<div class="${r.passed ? "good-note" : "warn"}">${r.passed ? "✅ All tests pass" : `${r.rows.filter((x) => !x.ok).length} test(s) failing`}</div>
    <table class="tbl small">${r.rows.map((x) => `<tr class="${x.ok ? "" : "hl"}"><td>${x.ok ? "✅" : "❌"}</td><td class="mono">${esc(JSON.stringify(x.input))}</td><td>should ${x.should ? "accept" : "reject"}</td><td>you ${x.got ? "accepted" : "rejected"}</td></tr>`).join("")}</table>`;
}

async function regex(box, j, head) {
  const inner = document.createElement("div");
  box.innerHTML = head;
  box.appendChild(inner);
  regexUI(inner, j.validator, j.last, async (p) => {
    const r = await sec("submit", { key: j.key, pattern: p });
    if (r.passed) toast("Validator works ✅", "", "good");
    await afterSubmit(r);
    rerender(box, j.key);
  }, j.sample, j.done);
}

// ---- headers
async function headers(box, j, head) {
  const c = j.case;
  box.innerHTML = head + `<h2>📨 Review these response headers</h2><p class="muted">Page: ${esc(c.page)}. Tick every problem you see.</p>
    <pre class="raw">${esc(c.raw)}</pre>
    <div class="hdr-opts">${Object.entries(c.options).map(([k, v]) => `<label class="opt-row ${j.result ? (j.result.right.includes(k) ? "good" : j.result.wrong.includes(k) ? "bad" : j.result.missed.includes(k) ? "warn" : "") : ""}">
      <input type="checkbox" value="${k}" ${j.done ? "disabled" : ""} ${j.result && (j.result.right.includes(k) || j.result.wrong.includes(k)) ? "checked" : ""}> ${esc(v)}</label>`).join("")}</div>
    ${j.done ? `<div class="grade ${j.result.passed ? "ok" : "no"}"><div class="g-h"><b>Header review</b><span class="g-s">${j.result.score}/100</span></div>
      <div class="small">Green = found · red = not actually a problem here · yellow = you missed it.</div></div>` : `<button class="primary" id="hd-go">Submit</button>`}`;
  $("#hd-go", box)?.addEventListener("click", async () => {
    const r = await sec("submit", { key: j.key, picked: $$("input[type=checkbox]:checked", box).map((x) => x.value) });
    toast("Scored", `${r.score}/100`, r.passed ? "good" : "warn");
    await afterSubmit(r);
    rerender(box, j.key);
  });
}

// ---- finding report
async function report(box, j, head) {
  const prev = JSON.parse(localStorage.getItem("as.report." + j.key) || "{}");
  const F = [["title", "Title - vulnerability and where", 1], ["severity", "Severity (Critical / High / Medium / Low)", 1], ["url", "Affected URL and parameter", 1],
             ["steps", "Steps to reproduce (numbered, exact requests or payloads)", 5], ["impact", "Impact - what an attacker can do, in business words", 3],
             ["fix", "Remediation - specific changes the developers should make", 3]];
  box.innerHTML = head + `<h2>📝 Write the finding</h2><p class="muted">Learn ▸ Library ▸ "Writing a good finding" shows what each part needs.</p>
    ${F.map(([k, l, r]) => `<label class="blk">${l}${r === 1 ? `<input data-f="${k}" value="${esc(prev[k] || "")}">` : `<textarea data-f="${k}" rows="${r}">${esc(prev[k] || "")}</textarea>`}</label>`).join("")}
    <div class="row"><button class="primary" id="rp-go">Submit finding</button><span class="muted small">You can improve and resubmit.</span></div><div id="rp-res"></div>`;
  const vals = () => Object.fromEntries($$("[data-f]", box).map((x) => [x.dataset.f, x.value]));
  $$("[data-f]", box).forEach((x) => x.oninput = () => localStorage.setItem("as.report." + j.key, JSON.stringify(vals())));
  const show = (g) => {
    $("#rp-res", box).innerHTML = `<div class="grade ${g.passed ? "ok" : "no"}"><div class="g-h"><b>Finding graded</b><span class="g-s">${g.score}/100</span></div>
      <table class="kv">${g.items.map(([n, p, m, t]) => `<tr><td>${esc(n)}</td><td>${p}/${m}</td><td class="small">${esc(t)}</td></tr>`).join("")}</table></div>`;
  };
  if (j.result) show(j.result);
  $("#rp-go", box).onclick = async () => { const r = await sec("submit", { key: j.key, form: vals() }); show(r); await afterSubmit(r); };
}

async function afterSubmit(r) {
  await sessionChanged();
  if (r.mission_complete) toast("Mission objectives done", "Press 🏁 Finish mission.", "good");
  if (r.job?.rating_change) toast("Free Roam", `Level ${r.job.rating_change > 0 ? "up" : "change"}: ${r.job.rating_change}`, "");
}

// ------------------------------------------------------------------ flow
async function nextFree() {
  const jobs = S.sess.jobs;
  if (!jobs[jobs.length - 1].done && !(await confirmBox("Skip this task? Your level drops a little.", "Skip"))) return;
  S.sess = await sec("free_next");
  S.jobKey = S.sess.jobs[S.sess.jobs.length - 1].key;
  await sessionChanged();
  const j = S.sess.jobs[S.sess.jobs.length - 1];
  go(INLINE.has(j.type) ? "proxy" : "tasks", { key: j.key });
}

async function finishMission() {
  try {
    const r = await sec("story_finish");
    await sessionChanged();
    go("home");
    const b = modal(`<div class="debrief"><div class="stars">${stars(r.stars)}</div><h2>Mission complete: ${esc(r.title)}</h2>
      <div class="kpis small"><div class="kpi"><b>${r.score}</b><span>Score</span></div><div class="kpi"><b>+${r.xp}</b><span>XP${r.first ? "" : " (replay)"}</span></div></div>
      <div class="label">💬 ${esc(r.who)}</div><p>${esc(r.debrief)}</p>${r.chapter_done ? `<div class="good-note">📘 Chapter complete!</div>` : ""}
      <div class="row end"><button class="ghost" id="db-home">AppSec Home</button>${r.next ? `<button class="primary" id="db-next">Next mission ▶</button>` : ""}</div></div>`);
    $("#db-home", b).onclick = closeModal;
    if (r.next) $("#db-next", b).onclick = () => { closeModal(); startMission(r.next); };
  } catch (e) { toast("Mission", e.message, "warn"); }
}

export function challengeResult(R) {
  const b = modal(`<div class="debrief"><div class="bigrade g-${R.grade}">${R.grade}<small> ${R.score}/100</small></div><h2>${esc(R.tier_name)} - sprint over</h2>
    <div class="muted">${R.found.length}/${R.need} vulnerability types${R.reviews != null ? ` · code reviews ${R.reviews}/100` : ""} · +${R.xp} XP</div>
    ${R.grade === "A" || R.grade === "B" ? `<div class="good-note">${R.unlocked > R.tier ? "🔓 Next tier unlocked!" : "Great sprint."}</div>` : `<div class="muted">Get a B (80+) to unlock the next tier.</div>`}
    <div class="label">You found</div><p>${R.found.map(esc).join(", ") || "nothing this time"}</p>
    <p class="small muted">Learn ▸ Lab guides covers every vulnerability at every level.</p><div class="row end"><button class="primary" id="cr-ok">OK</button></div></div>`);
  $("#cr-ok", b).onclick = closeModal;
}
