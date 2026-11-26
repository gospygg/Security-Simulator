// Help Desk - the ticket workspace: queue, caller conversation, identity verification, resolution form, review.
import { $, $$, esc, toast, confirmBox, debounce } from "/static/core.js";
import { S, hd, PRI, priTag, when, mmss } from "./ctx.js";
import { go, sessionChanged, drawCtx, drawDrawer, finishMission, mentorAsk, toggleDrawer } from "./app.js";

const FORM = {};          // ticket id -> form values (kept while you talk / switch pages)
const IMPACT = [[1, "1 - High: many people or patient care"], [2, "2 - Medium: a department / one important function"], [3, "3 - Low: one person"]];
const URGENCY = [[1, "1 - High: can't work at all right now"], [2, "2 - Medium: degraded, or has a workaround"], [3, "3 - Low: can wait"]];

export async function page(el, arg) {
  const s = S.sess?.session;
  if (!s) return;
  if (s.kind === "practice") {
    el.innerHTML = `<div class="pad"><h1>🧰 Practice sandbox</h1><p class="muted">No tickets here - a healthy copy of Harbor Point Health with full Level 2 rights. Explore freely:</p>
      <div class="row wrap"><button class="primary" data-g="remote">🖥️ Remote Support</button><button data-g="directory">👥 Directory</button><button data-g="m365">☁️ Microsoft 365</button><button data-g="admin">🏢 Admin</button></div>
      <p class="muted small">Ideas: run ipconfig /all, nslookup intranet, gpresult /r and klist on a PC; look up a user's sign-ins; check the DHCP scopes; restart a server's service. Nothing you do here is graded.</p></div>`;
    $$("[data-g]", el).forEach((b) => b.onclick = () => go(b.dataset.g));
    return;
  }
  const tk = S.sess.tickets || [];
  const qz = S.sess.quizzes || [];
  let showQuiz = arg?.quiz || (!tk.length && qz.length);
  let tid = arg?.id || s.active || tk[0]?.id;
  if (!tk.find((t) => t.id === tid)) tid = tk[0]?.id;
  el.innerHTML = `<div class="tk"><aside class="tk-queue"><div class="tq-head"><b>${s.kind === "challenge" ? "Shift queue" : "My queue"}</b><span class="muted small">${tk.filter((t) => !t.result).length} open</span></div>
      ${tk.map((t) => `<div class="tq ${t.id === tid && !showQuiz ? "on" : ""} ${t.result ? "closed" : ""}" data-id="${t.id}">
        <div class="tq-1"><b>${esc(t.id)}</b><span class="tq-st st-${t.state.replace(/ /g, "")}">${esc(t.state)}</span></div>
        <div class="tq-2">${esc(t.short)}</div><div class="tq-3 muted small">${esc(t.channel)} · ${esc(t.caller.split(" (")[0])}${t.tier === "L2" ? ` · <span class="role-badge r-L2">L2</span>` : ""}</div>
        <div class="tq-4">${t.result ? `<b>${t.score}/100</b>` : t.due ? `<span data-sla="${t.id}" class="sla"></span>` : ""}</div></div>`).join("")}
      ${qz.length ? `<div class="tq ${showQuiz ? "on" : ""}" data-quiz="1"><div class="tq-1"><b>❓ Knowledge check</b><span class="tq-st">${qz.filter((q) => q.done).length}/${qz.length}</span></div><div class="tq-2 muted small">Answer in the main panel</div></div>` : ""}
      ${s.kind === "free" ? `<button class="wide tq-next" id="tq-next">Next ticket ▶</button>` : ""}</aside>
    <section class="tk-work" id="tk-work"></section></div>`;
  $$(".tq[data-id]", el).forEach((x) => x.onclick = () => page(el, { id: x.dataset.id }));
  $(".tq[data-quiz]", el)?.addEventListener("click", () => page(el, { quiz: true }));
  $("#tq-next", el)?.addEventListener("click", nextFree);
  const work = $("#tk-work", el);
  if (showQuiz) return quizzes(work);
  if (!tid) { work.innerHTML = `<div class="pad muted">No tickets.</div>`; return; }
  const t = await hd("ticket", { id: tid });
  S.ticket = t;
  if (S.sess.session.active !== t.id) { S.sess.session.active = t.id; drawCtx(); }
  ticketView(work, t);
}

export async function nextFree() {
  const cur = S.sess?.tickets?.find((t) => t.id === S.sess.session.active);
  if (cur && !cur.result && !(await confirmBox("Skip this ticket? It counts as unsolved (your level drops a little).", "Skip"))) return;
  await hd("free_next");
  await sessionChanged();
  go("tickets");
}

// ------------------------------------------------------------------ one ticket
function ticketView(work, t) {
  const f = FORM[t.id] || (FORM[t.id] = { worknotes: t.worknotes || "" });
  const ch = S.sess.session.kind === "challenge";
  work.innerHTML = `<div class="tk-head">
      <div class="th-1"><span class="th-id">${esc(t.id)}</span><span class="tq-st st-${t.state.replace(/ /g, "")}">${esc(t.state)}</span><span class="chan">${{ Phone: "📞", Chat: "💬", Portal: "🌐", Email: "✉️" }[t.channel] || ""} ${esc(t.channel)}</span>
        ${t.tier === "L2" ? `<span class="role-badge r-L2">L2 ticket</span>` : ""}${t.due ? `<span data-sla="${t.id}" class="sla"></span>` : ""}<span class="grow"></span>
        <span class="muted small">Opened ${when(t.opened)}</span></div>
      <h2>${esc(t.short)}</h2>
      <div class="th-2"><span>👤 ${esc(t.caller)}</span>${t.computer ? `<span>🖥️ ${esc(t.computer)}</span>` : ""}<span class="grow"></span>
        ${t.caller_sam ? `<button class="mini" id="th-dir">👥 Look up caller</button>` : ""}${t.target ? `<button class="mini" id="th-target">👥 Look up ${esc(t.target)}</button>` : ""}
        ${t.remote_ok ? `<button class="mini" id="th-remote">🖥️ Remote Support</button>` : ""}<button class="mini ghost" id="th-kb">📘 Search KB</button></div></div>
    <div class="tk-cols"><div class="tk-conv" id="tk-conv"></div><div class="tk-side" id="tk-side"></div></div>`;
  $("#th-dir", work)?.addEventListener("click", () => go("directory", { sam: t.caller_sam }));
  $("#th-target", work)?.addEventListener("click", () => go("directory", { sam: t.target }));
  $("#th-remote", work)?.addEventListener("click", () => go("remote"));
  $("#th-kb", work).onclick = () => { if (!S.drawerOpen || S.drawer !== "kbq") toggleDrawer("kbq"); };
  drawConv(t);
  if (t.result) drawResult($("#tk-side", work), t);
  else drawForm($("#tk-side", work), t, f, ch);
}

function drawConv(t) {
  const box = $("#tk-conv", S.root);
  if (!box) return;
  const ch = S.sess.session.kind === "challenge";
  const closed = !!t.result;
  const talk = t.topics;
  box.innerHTML = `<div class="conv-log" id="conv-log">${t.chat.map((m) => `<div class="cm ${m.who}">${m.who === "caller" ? `<span class="cw">${esc(t.caller.split(" (")[0])}</span>` : m.who === "you" ? `<span class="cw">You</span>` : ""}${esc(m.text)}</div>`).join("")}</div>
    <div class="conv-status">
      <span class="pill ${t.verified ? "ok" : t.revealed ? "bad" : t.needs_verify ? "warn" : ""}">${t.verified ? "🔐 Identity verified" : t.revealed ? "🚩 Caller is NOT who they claim" : "🔐 Not verified"}</span>
      ${t.needs_approval ? `<span class="pill ${t.approved ? "ok" : "warn"}">${t.approved ? "✔ Approved" : "Approval needed"}</span>` : ""}
      ${t.remote_ok ? `<span class="pill ${t.consent ? "ok" : ""}">${t.consent ? "✔ OK to connect" : "Remote: not asked yet"}</span>` : ""}</div>
    ${closed ? "" : `<div class="conv-acts"><div class="label">Talk to the caller</div><div class="chips">${talk.map((x) => `<button class="mini chip ${x.used ? "used" : ""} ${x.key.startsWith("x:") ? "xtra" : ""}" data-k="${esc(x.key)}">${esc(x.label)}</button>`).join("")}</div>
      <div class="label">🔐 Verify identity</div><div class="chips">${t.verify_methods.map((v) => `<button class="mini chip ${v.done ? "used" : ""} ${v.key === "ask_password" || v.key === "callback_given" ? "risky" : ""}" data-v="${v.key}">${esc(v.label)}</button>`).join("")}</div>
      ${ch ? "" : `<div class="hint-row"><button class="mini ghost" id="cv-hint">💡 Hint (${t.hints.length}/${t.hint_total}, -3 pts each)</button><button class="mini ghost" id="cv-ask">🧑‍🏫 Ask Tasha</button></div>
        ${t.hints.length ? `<ol class="guide">${t.hints.map((h) => `<li>${esc(h)}</li>`).join("")}</ol>` : ""}`}</div>`}`;
  const log = $("#conv-log", box);
  log.scrollTop = log.scrollHeight;
  $$("[data-k]", box).forEach((b) => b.onclick = async () => {
    try { const nt = await hd("talk", { id: t.id, key: b.dataset.k }); Object.assign(t, nt); S.ticket = t; drawConv(t); refreshQueueItem(t); }
    catch (e) { toast("Caller", e.message, "warn"); }
  });
  $$("[data-v]", box).forEach((b) => b.onclick = async () => {
    try { const nt = await hd("verify", { id: t.id, method: b.dataset.v }); Object.assign(t, nt); drawConv(t); }
    catch (e) { toast("Verify", e.message, "warn"); }
  });
  $("#cv-hint", box)?.addEventListener("click", async () => {
    try { const r = await hd("hint", { id: t.id }); t.hints = r.hints; drawConv(t); }
    catch (e) { toast("Hint", e.message, "warn"); }
  });
  $("#cv-ask", box)?.addEventListener("click", () => mentorAsk("What should I do next on this ticket, and why?"));
}

function refreshQueueItem(t) {
  const q = $(`.tq[data-id="${t.id}"] .tq-st`, S.root);
  if (q) { q.textContent = t.state; q.className = `tq-st st-${t.state.replace(/ /g, "")}`; }
}

function drawForm(box, t, f, ch) {
  const o = t.options;
  const sel = (name, opts, val) => `<select data-f="${name}"><option value="">- choose -</option>${opts.map(([v, l]) => `<option value="${esc(v)}" ${String(val) === String(v) ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>`;
  box.innerHTML = `<div class="rf"><h3>Resolution</h3>
    <div class="rf-grid">
      <label>Category ${sel("category", o.categories.map((c) => [c, c]), f.category)}</label>
      <label>Type <span class="seg">${["Incident", "Request"].map((x) => `<button class="mini ${f.type === x ? "on" : ""}" data-type="${x}">${x}</button>`).join("")}</span></label>
      <label>Impact ${sel("impact", IMPACT, f.impact)}</label>
      <label>Urgency ${sel("urgency", URGENCY, f.urgency)}</label></div>
    <div class="rf-pri">Priority: <span id="rf-pri">${priTag(PRI[`${f.impact},${f.urgency}`])}</span> <span class="muted small">(impact × urgency)</span></div>
    <div class="label">Root cause</div>
    <div class="rf-causes">${t.causes.map((c, i) => `<label class="opt-row"><input type="radio" name="rf-cause" value="${i}" ${f.cause === c ? "checked" : ""}> ${esc(c)}</label>`).join("")}</div>
    <div class="label">Action</div>
    <div class="row wrap"><span class="seg">${[["resolve", "✔ Resolve"], ["escalate", "⤴ Escalate"]].map(([k, l]) => `<button class="mini ${f.action === k ? "on" : ""}" data-act="${k}">${l}</button>`).join("")}</span>
      <span id="rf-team" class="${f.action === "escalate" ? "" : "hidden"}">to ${sel("group", o.teams.map((x) => [x, x]), f.group)}</span></div>
    <label class="rf-code">Resolution code ${sel("code", o.codes.map((x) => [x, x]), f.code)}</label>
    <label class="rf-ta">Work notes <span class="muted small">(internal - what you found, what you did, how you verified)</span>
      <textarea data-f="worknotes" rows="5" placeholder="e.g. Verified via callback to number on file. Account locked (5 bad attempts). Unlocked in AD. User confirmed sign-in works.">${esc(f.worknotes || "")}</textarea></label>
    <label class="rf-ta">Close notes <span class="muted small">(what the user reads - plain English)</span>
      <textarea data-f="close_notes" rows="3" placeholder="e.g. Your account was locked after a few mistyped passwords. I've unlocked it and you're signed back in.">${esc(f.close_notes || "")}</textarea></label>
    <div class="row end"><span class="muted small grow">${ch ? "No hints in a shift - the review afterwards shows everything." : "Submitting closes the ticket and shows your review."}</span><button class="primary" id="rf-go">Submit ticket</button></div></div>`;
  const savenotes = debounce(() => hd("notes", { id: t.id, text: f.worknotes || "" }).catch(() => {}), 700);
  $$("[data-f]", box).forEach((x) => x.oninput = x.onchange = () => {
    f[x.dataset.f] = x.value;
    if (x.dataset.f === "worknotes") savenotes();
    $("#rf-pri", box).innerHTML = priTag(PRI[`${f.impact},${f.urgency}`]);
  });
  $$("[data-type]", box).forEach((b) => b.onclick = () => { f.type = b.dataset.type; $$("[data-type]", box).forEach((x) => x.classList.toggle("on", x === b)); });
  $$("[data-act]", box).forEach((b) => b.onclick = () => {
    f.action = b.dataset.act;
    $$("[data-act]", box).forEach((x) => x.classList.toggle("on", x === b));
    $("#rf-team", box).classList.toggle("hidden", f.action !== "escalate");
  });
  $$("input[name=rf-cause]", box).forEach((r) => r.onchange = () => { f.cause = t.causes[+r.value]; });
  $("#rf-go", box).onclick = async () => {
    const miss = ["category", "type", "impact", "urgency", "cause", "action", "code"].filter((k) => !f[k]);
    if (miss.length) return toast("Resolution form", "Still to fill in: " + miss.join(", "), "warn");
    if (f.action === "escalate" && !f.group) return toast("Resolution form", "Pick the team you're escalating to.", "warn");
    if ((f.worknotes || "").trim().length < 20 && !(await confirmBox("Your work notes are almost empty - the next tech won't know what you did. Submit anyway?", "Submit"))) return;
    if (!(await confirmBox(`${f.action === "escalate" ? `Escalate to ${f.group}` : "Resolve"} and close ${t.id}?`, "Submit"))) return;
    try {
      const r = await hd("submit", { id: t.id, form: { ...f, impact: +f.impact, urgency: +f.urgency } });
      delete FORM[t.id];
      await sessionChanged();
      if (r.mission_complete) toast("Mission objectives done ✅", "Finish the mission from the top bar.", "good");
      if (r.shift_complete) toast("Queue cleared ✅", "End the shift from the top bar.", "good");
      await page($("#hd-page", S.root), { id: t.id });
    } catch (e) { toast("Couldn't submit", e.message, "bad"); }
  };
}

function drawResult(box, t) {
  const r = t.result;
  const s = S.sess.session;
  box.innerHTML = `<div class="rv"><div class="rv-head ${r.score >= 80 ? "ok" : r.score >= 60 ? "mid" : "no"}"><b>${r.score}</b><span>/100</span>
      <div class="rv-sub">${r.score >= 90 ? "Excellent ticket." : r.score >= 75 ? "Good ticket." : r.score >= 55 ? "Some gaps - read the review." : "Read the review carefully."}
      ${r.rating_change != null ? `<br><span class="small">Free Roam level ${r.rating_change >= 0 ? "+" : ""}${r.rating_change}${r.xp ? ` · +${r.xp} XP` : ""}</span>` : ""}</div></div>
    <table class="rv-rows">${r.rows.map((x) => `<tr class="${x.pts >= x.max ? "full" : x.pts < 0 || x.pts === 0 ? "zero" : "part"}"><td>${esc(x.part)}</td><td class="pts">${x.pts}${x.max ? "/" + x.max : ""}</td></tr>
      <tr class="rv-note"><td colspan="2">${esc(x.note).replace(/\n/g, "<br>")}</td></tr>`).join("")}</table>
    <div class="label">Root cause</div><p>${esc(r.cause)}</p>
    <div class="label">Correct handling</div><p>${esc(r.category)} · ${esc(r.kind)} · P${r.priority}${r.escalate ? ` · escalate to <b>${esc(r.escalate)}</b>` : " · resolve at the desk"}</p>
    <div class="why">${esc(r.explain)}</div>
    <details open><summary><b>What a senior tech would do</b></summary><ol class="guide">${r.guide.map((g) => `<li>${esc(g)}</li>`).join("")}</ol></details>
    <div class="row end wrap">${s.kind === "free" ? `<button class="primary" id="rv-next">Next ticket ▶</button>` : ""}
      ${s.kind === "story" && S.sess.mission?.mission_complete ? `<button class="primary" id="rv-fin">✅ Finish mission</button>` : ""}
      <button class="ghost" id="rv-ask">🧑‍🏫 Ask Tasha about this ticket</button></div></div>`;
  $("#rv-next", box)?.addEventListener("click", nextFree);
  $("#rv-fin", box)?.addEventListener("click", finishMission);
  $("#rv-ask", box).onclick = () => mentorAsk(`I just closed ticket "${t.short}" and scored ${r.score}. Explain what I missed and how to do it better next time.`);
}

// ------------------------------------------------------------------ knowledge checks (story)
function quizzes(work) {
  const qz = S.sess.quizzes || [];
  work.innerHTML = `<div class="pad qz"><h2>❓ Knowledge check</h2><p class="muted">Two wrong answers shows the answer. Use Learn ▸ Library if you're unsure.</p>
    ${qz.map((q) => `<div class="qcard ${q.done ? "done" : ""}" data-i="${q.i}"><p><b>${q.i + 1}.</b> ${esc(q.text)}</p>
      <div class="qopts">${q.options.map((o) => `<button class="${q.done && o === q.answer ? "right" : ""}" data-o="${esc(o)}" ${q.done ? "disabled" : ""}>${esc(o)}</button>`).join("")}</div>
      <div class="qfb">${q.done && q.explain ? `<div class="why">${esc(q.explain)}</div>` : q.answer ? `<div class="warn small">Answer: ${esc(q.answer)}</div>` : ""}</div></div>`).join("")}</div>`;
  $$(".qcard", work).forEach((c) => $$("[data-o]", c).forEach((b) => b.onclick = async () => {
    const r = await hd("quiz", { i: +c.dataset.i, answer: b.dataset.o });
    if (r.correct) toast("Correct ✅", "", "good"); else toast("Not quite", r.answer ? `Answer: ${r.answer}` : "Try again.", "warn");
    await sessionChanged();
    quizzes(work);
    const page_ = $("#hd-page", S.root);
    const qi = $(".tq[data-quiz] .tq-st", page_);
    if (qi) qi.textContent = `${S.sess.quizzes.filter((q) => q.done).length}/${S.sess.quizzes.length}`;
    if (r.mission_complete) toast("Mission objectives done ✅", "Finish the mission from the top bar.", "good");
  }));
}
