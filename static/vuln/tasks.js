// Vuln Management - the Tasks page (every objective with its form) and the compact drawer list.
import { $, $$, esc, toast, confirmBox } from "/static/core.js";
import { S, vm, sevTag } from "./ctx.js";
import { go, sessionChanged, mentorAsk, finishMission } from "./app.js";

const ICON = { scan: "🔎", answer: "✍️", quiz: "❓", cvss: "🧮", pick: "🎯", triage: "🧾", validate: "🔬", remediate: "🛠️", exception: "📝", report: "📊", sprint: "⏱" };

export function drawerList(body) {
  const s = S.sess?.session;
  if (!s) { body.innerHTML = `<div class="dr-pad muted">Nothing running. Start a mission, Free Roam, a sprint or the sandbox from VM Home.</div>`; return; }
  const m = S.sess.mission;
  const jobs = S.sess.jobs || [];
  body.innerHTML = `<div class="dr-pad">${m ? `<div class="muted small">Chapter ${m.chapter} · Mission ${m.id}</div><h3>${esc(m.title)}</h3>
      <details class="brief-d"><summary>Briefing - ${esc(m.who)}</summary><p>${esc(m.brief)}</p></details>
      ${m.learn.length ? `<div class="small muted">Read first: ${m.learn.map((l) => `<a href="#" data-art="${l.id}">${esc(l.title)}</a>`).join(", ")}</div>` : ""}` : `<h3>${esc(s.title)}</h3>`}
    ${s.kind === "practice" ? `<p class="muted small">Sandbox: every tool, a random set of problems, nothing graded.</p>` : `<div class="label">Tasks</div>`}
    <div class="obj-list">${jobs.map((j, i) => `<div class="obj ${j.done ? "done" : ""}" data-i="${i}"><span class="oi">${j.done ? "✅" : ICON[j.type] || "•"}</span>
      <span class="ot">${esc(j.title)}</span><span class="os">${j.done ? j.score : ""}</span></div>`).join("")}</div>
    ${S.sess.sprint ? `<div class="label">Sprint findings</div>${S.sess.sprint.map((x) => `<div class="small">${x.verified ? "✅" : "⬜"} ${esc(x.asset)} - ${esc(x.title)}</div>`).join("")}` : ""}
    ${m?.complete ? `<button class="primary wide" id="dr-fin">✅ Finish mission</button>` : ""}${s.kind === "free" ? `<button class="wide" id="dr-next">Next task ▶</button>` : ""}</div>`;
  $$("[data-i]", body).forEach((x) => x.onclick = () => go("tasks", { i: +x.dataset.i }));
  $$("[data-art]", body).forEach((a) => a.onclick = (e) => { e.preventDefault(); go("library", { id: a.dataset.art }); });
  $("#dr-fin", body)?.addEventListener("click", finishMission);
  $("#dr-next", body)?.addEventListener("click", nextFree);
}

export async function nextFree() {
  const cur = (S.sess?.jobs || [])[0];
  if (cur && !cur.done && !(await confirmBox("Skip this task? It counts as unsolved (your level drops a little).", "Skip"))) return;
  await vm("free_next");
  await sessionChanged();
  go("tasks");
}

export async function page(el, arg) {
  const s = S.sess?.session;
  if (!s) return;
  await sessionChanged();
  const jobs = S.sess.jobs || [];
  if (s.kind === "practice") {
    el.innerHTML = `<div class="pad"><h1>🧰 Practice sandbox</h1><p class="muted">No tasks - Tidemark's network with six random problems and an unknown host somewhere. Try the full lifecycle:</p>
      <ol class="guide big"><li>Discovery scan of all ranges - spot the host that isn't in the inventory.</li><li>Credentialed scan (exclude the PLC or use safe checks!).</li>
      <li>Findings: validate, prioritise with the policy.</li><li>Remediation: changes / compensating controls / exceptions.</li><li>Rescan to verify. Reports to see the numbers move.</li></ol>
      <div class="row"><button class="primary" id="sb-go">🔎 Open the scanner</button></div></div>`;
    $("#sb-go", el).onclick = () => go("scanner");
    return;
  }
  const ch = s.kind === "challenge";
  el.innerHTML = `<div class="pad tasks"><div class="row"><h1>📋 Tasks</h1><span class="grow"></span>${s.kind === "free" ? `<button id="tk-next">Next task ▶</button>` : ""}
      ${S.sess.mission?.complete ? `<button class="primary" id="tk-fin">✅ Finish mission</button>` : ""}</div>
    ${S.sess.mission ? `<div class="brief-box"><b>${esc(S.sess.mission.who)}:</b> ${esc(S.sess.mission.brief)}</div>` : ""}
    <div id="tk-list">${jobs.map((j, i) => `<div class="tcard ${j.done ? "done" : ""}" id="tc-${i}"></div>`).join("")}</div></div>`;
  $("#tk-next", el)?.addEventListener("click", nextFree);
  $("#tk-fin", el)?.addEventListener("click", finishMission);
  jobs.forEach((j, i) => card($(`#tc-${i}`, el), j, ch));
  if (arg?.i != null) $(`#tc-${arg.i}`, el)?.scrollIntoView({ block: "start" });
}

async function submit(box, j, body) {
  try {
    const r = await vm("submit", { key: j.key, ...body });
    await sessionChanged();
    if (r.mission_complete) toast("All objectives done ✅", "Finish the mission from the top bar.", "good");
    const nj = (S.sess.jobs || []).find((x) => x.key === j.key) || r.job;
    card(box, nj, S.sess.session.kind === "challenge", r);
    return r;
  } catch (e) { toast("Task", e.message, "warn"); return null; }
}

function card(box, j, ch, last = null) {
  box.className = `tcard ${j.done ? "done" : ""}`;
  const head = `<div class="tc-h"><span class="oi">${j.done ? "✅" : ICON[j.type] || "•"}</span><b>${esc(j.title)}</b><span class="grow"></span>${j.done ? `<span class="tc-score">${j.score}/100</span>` : ""}</div>`;
  const hints = ch || !j.guide_total ? "" : `<div class="tc-hints">${j.guide.length ? `<ol class="guide">${j.guide.map((g) => `<li>${esc(g)}</li>`).join("")}</ol>` : ""}
    ${!j.done && j.hints < j.guide_total ? `<button class="mini ghost" data-hint>💡 Hint (${j.hints}/${j.guide_total}, -10 pts)</button>` : ""}<button class="mini ghost" data-ask>🧑‍🏫 Ask Rafael</button></div>`;
  let body = "";
  const t = j.type;
  if (t === "answer") {
    body = j.done ? `<div class="why">${esc(j.explain || "")}</div>` : `<div class="row"><input class="wide" data-in placeholder="Your answer"><button class="primary" data-go>Check</button></div>`;
  } else if (t === "quiz") {
    body = `<div class="qopts">${j.options.map((o) => `<button data-o="${esc(o)}" ${j.done ? "disabled" : ""} class="${j.answer === o ? "right" : ""}">${esc(o)}</button>`).join("")}</div>${j.explain ? `<div class="why">${esc(j.explain)}</div>` : ""}`;
  } else if (t === "cvss") {
    body = `<div class="mono vec">${esc(j.vector)}</div>${j.note ? `<div class="muted small">${esc(j.note)}</div>` : ""}
      ${j.done ? "" : `<div class="row"><input data-in placeholder="e.g. 7.5" class="num"><button class="primary" data-go>Check</button><button class="ghost" data-calc>Open the calculator</button></div>`}
      ${j.answer != null ? `<div class="good-note">Base score: ${j.answer}</div>` : ""}`;
  } else if (t === "pick") {
    body = `<div class="pick" data-pick>Loading assets…</div>${j.done ? `<div class="why">Affected: ${esc((j.truth || []).join(", ")) || "none"}</div>` : `<button class="primary" data-go>Submit selection</button>`}
      ${j.last ? `<div class="small">Score ${j.last.score}. ${j.last.missed.length ? `Missed: ${esc(j.last.missed.join(", "))}. ` : ""}${j.last.extra.length ? `Not affected: ${esc(j.last.extra.join(", "))}.` : ""}</div>` : ""}`;
  } else if (t === "triage") {
    body = `<p class="small muted">Set a priority on every open finding in scope in Findings (or mark validated false positives). Then submit here.</p>
      <div class="row"><button data-open-f>🧾 Open Findings</button>${j.done ? "" : `<button class="primary" data-go>Submit triage</button>`}</div>${j.result ? triageTable(j.result) : ""}`;
  } else if (t === "validate") {
    body = `<div class="row"><span class="mono">${esc(j.target)}</span><span class="grow"></span><button data-open-key="${esc(j.target)}">🧾 Open the finding</button>${j.done ? "" : `<button class="primary" data-go>Check</button>`}</div>
      ${last?.explain ? `<div class="why">${esc(last.explain)}</div>` : ""}`;
  } else if (t === "remediate") {
    body = `<table class="tbl small">${(j.targets || []).map(([a, v, ok]) => `<tr><td>${ok ? "✅ verified" : "⬜"}</td><td class="mono">${esc(a)}</td><td>${esc(v)}</td>
      <td><button class="mini" data-open-key="${esc(a + "|" + v)}">Finding</button><button class="mini" data-plan="${esc(a)}">Plan change</button></td></tr>`).join("")}</table>
      <p class="muted small">Done automatically once a rescan that can see the fix no longer reports it.</p>${j.flags?.length ? `<div class="small bad">Policy flags: ${esc(j.flags.join("; "))}</div>` : ""}`;
  } else if (t === "exception") {
    body = `<div class="row"><span class="mono">${esc(j.target)}</span><span class="grow"></span><button data-plan="${esc(j.target.split("|")[0])}">🛠️ Compensating control</button><button data-open-key="${esc(j.target)}">📝 Finding ▸ Request exception</button></div>
      ${j.result ? `<table class="tbl small">${j.result.rows.map((r) => `<tr><td>${esc(r[0])}</td><td>${r[1]}/${r[2]}</td><td class="muted">${esc(r[3])}</td></tr>`).join("")}</table>` : ""}`;
  } else if (t === "report") {
    body = `<div class="rep"><textarea data-in rows="10" placeholder="Headline (trend) · key numbers from Reports (open KEV, open criticals, SLA %) · top risks in business terms · what was fixed · asks / recommendations">${esc(j.text_saved || "")}</textarea>
      <div class="row"><button data-reports>📊 Open Reports</button><span class="grow"></span><button class="primary" data-go>Submit summary</button></div></div>
      ${j.result ? `<table class="tbl small">${j.result.rows.map((r) => `<tr><td>${esc(r[0])}</td><td>${r[1]}/${r[2]}</td><td class="muted">${esc(r[3])}</td></tr>`).join("")}</table><div class="good-note">${j.result.score}/100</div>` : ""}`;
  } else if (t === "scan") {
    body = `<div class="row"><span class="small">Needs: <b>${esc(j.need.type)}</b> scan of <b>${esc(j.need.groups.join(", "))}</b>${j.need.safe ? " - without crashing fragile OT" : ""}</span><span class="grow"></span>
      <button data-scanner>🔎 Open the scanner</button></div>${j.crashes ? `<div class="bad small">⚠ ${j.crashes} scan(s) crashed a fragile device (-25 each).</div>` : ""}`;
  } else if (t === "sprint") {
    body = `<p class="small">Work the findings below highest priority first: right change type (P1 emergency, others normal), no outages, verify with rescans.</p>
      <table class="tbl small">${(S.sess.sprint || []).map((x) => `<tr><td>${x.verified ? "✅" : "⬜"}</td><td class="mono">${esc(x.asset)}</td><td>${esc(x.title)}</td></tr>`).join("")}</table>
      <div class="row"><button data-open-f>🧾 Findings</button><button data-remed>🛠️ Remediation</button></div>`;
  }
  box.innerHTML = head + `<div class="tc-b">${body}</div>` + hints;
  $("[data-hint]", box)?.addEventListener("click", async () => {
    try { await vm("hint", { key: j.key }); await sessionChanged(); card(box, S.sess.jobs.find((x) => x.key === j.key), ch); } catch (e) { toast("Hint", e.message, "warn"); }
  });
  $("[data-ask]", box)?.addEventListener("click", () => mentorAsk(`Help me with this task, step by step but without just giving me the answer: "${j.title}"`));
  $("[data-open-f]", box)?.addEventListener("click", () => go("findings"));
  $("[data-remed]", box)?.addEventListener("click", () => go("remediation"));
  $("[data-scanner]", box)?.addEventListener("click", () => go("scanner"));
  $("[data-reports]", box)?.addEventListener("click", () => go("reports"));
  $("[data-calc]", box)?.addEventListener("click", () => go("drills", { calc: j.vector }));
  $$("[data-open-key]", box).forEach((b) => b.onclick = () => go("findings", { key: b.dataset.openKey }));
  $$("[data-plan]", box).forEach((b) => b.onclick = () => go("remediation", { asset: b.dataset.plan }));
  $$("[data-o]", box).forEach((b) => b.onclick = async () => {
    const r = await submit(box, j, { answer: b.dataset.o });
    if (r) toast(r.correct ? "Correct ✅" : "Not quite", r.correct ? "" : r.answer ? `Answer: ${r.answer}` : "Try again.", r.correct ? "good" : "warn");
  });
  const go_ = $("[data-go]", box);
  if (go_) go_.onclick = async () => {
    if (t === "answer" || t === "cvss") {
      const v = $("[data-in]", box).value;
      if (!v.trim()) return;
      const r = await submit(box, j, { answer: v });
      if (r) toast(r.correct ? "Correct ✅" : "Not quite", r.correct ? "" : r.answer != null ? `Answer: ${r.answer}` : "Check and try again.", r.correct ? "good" : "warn");
    } else if (t === "pick") {
      const picked = $$("input[data-asset]:checked", box).map((x) => x.dataset.asset);
      const r = await submit(box, j, { assets: picked });
      if (r) toast(r.score === 100 ? "Spot on ✅" : `Score ${r.score}`, r.score === 100 ? "" : "Check what you missed below.", r.score === 100 ? "good" : "warn");
    } else if (t === "triage") {
      if (!(await confirmBox("Submit the triage? Every open finding in scope is graded against the policy.", "Submit"))) return;
      await submit(box, j, {});
    } else if (t === "validate") {
      const r = await submit(box, j, {});
      if (r) toast(r.correct ? "Correct ✅" : "Not yet", r.explain || "", r.correct ? "good" : "warn");
    } else if (t === "report") {
      await submit(box, j, { text: $("[data-in]", box).value });
    }
  };
  if (t === "pick") fillPick(box, j);
}

async function fillPick(box, j) {
  const r = await vm("assets");
  const sel = new Set(j.last?.picked || []);
  const groups = [...new Set(r.assets.map((a) => a.group))];
  $("[data-pick]", box).innerHTML = groups.map((g) => `<div class="pk-g"><div class="label">${esc(g)}</div>${r.assets.filter((a) => a.group === g).map((a) => `<label class="check inline pk">
    <input type="checkbox" data-asset="${esc(a.name)}" ${sel.has(a.name) ? "checked" : ""} ${j.done ? "disabled" : ""}> <span class="mono">${esc(a.name)}</span></label>`).join("")}</div>`).join("");
}

function triageTable(r) {
  return `<div class="good-note">Triage score: ${r.score}/100</div><table class="tbl small"><tr><th>Asset</th><th>Finding</th><th>You</th><th>Policy</th><th></th></tr>${r.rows.map((x) => `<tr class="${x.pts === 100 ? "ok" : x.pts ? "mid" : "no"}">
    <td class="mono">${esc(x.asset)}</td><td>${esc(x.title)}<div class="muted small">${esc(x.why)}</div></td><td>${x.you ? esc(String(x.you === "FP" ? "FP" : "P" + x.you)) : "-"}</td><td><b>${esc(x.truth)}</b></td><td>${esc(x.note)}</td></tr>`).join("")}</table>`;
}
