// Campaign - the SOC workspace. Data-driven: the alert, a SIEM search over the beat's own logs, a threat-intel lookup, response
// actions and the case report, all described by the beat on the server. Talks only to /api/campaign.
import { $, $$, esc, toast, confirmBox, debounce } from "/static/core.js";
import { formHtml, wireForm, blanks } from "/static/campaign/form.js";

const TABS = [["alert", "🚨 Alert"], ["search", "🔎 Search"], ["intel", "🛰️ Threat intel"], ["resp", "🛡️ Response"], ["report", "📝 Report"]];

export function drawSoc(host, ctx) {
  let V = ctx.view.desk;
  const L = { tab: "alert", q: V.history.length ? V.history[V.history.length - 1] : V.default_q, res: null, busy: false };
  const ans = { ...V.report.values };
  const saveAns = debounce(() => ctx.cp("act", { op: "answers", values: ans }).catch(() => {}), 500);

  host.innerHTML = `<div class="sc"><nav class="sc-tabs">${TABS.map(([k, l]) => `<button data-tab="${k}">${l}</button>`).join("")}</nav><div class="sc-body card" id="sc-body"></div></div>`;
  $$(".sc-tabs button", host).forEach((b) => b.onclick = () => { L.tab = b.dataset.tab; draw(); });

  function draw() {
    $$(".sc-tabs button", host).forEach((b) => b.classList.toggle("on", b.dataset.tab === L.tab));
    const el = $("#sc-body", host);
    ({ alert: alertTab, search: searchTab, intel: intelTab, resp: respTab, report: reportTab })[L.tab](el);
  }

  function alertTab(el) {
    const a = V.alert, c = V.context;
    el.innerHTML = `<div class="pad"><div class="sc-alert"><span class="sev sev-${a.severity.toLowerCase()}">${esc(a.severity)}</span><div><h3>${esc(a.title)}</h3>
      <div class="muted small mono">${esc(a.id)} · ${esc(a._t)} UTC · rule: ${esc(a.rule)}</div></div></div>
      <p>${esc(a.detail)}</p>
      <table class="tbl kv">${V.facts.map(([k, v]) => `<tr><th>${esc(k)}</th><td>${esc(v)}</td></tr>`).join("")}</table>
      ${c ? `<div class="label">${esc(c.title)}</div><div class="card sc-esc"><p>${esc(c.text)}</p>
        ${c.rows.length ? `<table class="tbl kv small">${c.rows.map(([k, v]) => `<tr><th>${esc(k)}</th><td>${esc(v || "-")}</td></tr>`).join("")}</table>` : ""}</div>
      <p class="muted small">What other teams say they did is in the logs too - check, don't assume.</p>` : ""}</div>`;
  }

  function searchTab(el) {
    el.innerHTML = `<div class="sc-search"><div class="sc-qbar"><span class="mono muted">🔎</span><input id="sq" class="mono" spellcheck="false" autocomplete="off" value="${esc(L.q)}">
        <span class="muted small">${esc(V.range || "Last 24 hours")}</span><button class="primary" id="sq-go">Search</button></div>
      <div class="muted small sc-hint">${esc(V.indexes)}${V.hint ? ` · e.g. <span class="mono">${esc(V.hint)}</span>` : ""}</div>
      ${V.history.length ? `<div class="sc-hist">${V.history.slice().reverse().slice(0, 6).map((h) => `<button class="mini ghost mono" data-h="${esc(h)}">${esc(h.length > 70 ? h.slice(0, 70) + "…" : h)}</button>`).join("")}</div>` : ""}
      <div class="sc-res" id="sq-res">${resHtml()}</div></div>`;
    const run = async () => {
      L.q = $("#sq", el).value.trim();
      if (!L.q || L.busy) return;
      L.busy = true;
      try { L.res = await ctx.cp("act", { op: "search", q: L.q }); V.history = [...V.history, L.q]; }
      catch (e) { L.res = { error: e.message }; }
      L.busy = false;
      searchTab(el);
    };
    $("#sq-go", el).onclick = run;
    $("#sq", el).onkeydown = (e) => { if (e.key === "Enter") run(); };
    $$("[data-h]", el).forEach((b) => b.onclick = () => { $("#sq", el).value = b.dataset.h; run(); });
    $$("[data-pin]", el).forEach((b) => b.onclick = async () => { V.pinned = await ctx.pin(b.dataset.pin); b.textContent = "📌✔"; });
  }

  function resHtml() {
    const r = L.res;
    if (!r) return `<p class="muted pad">Run a search. Start broad, then add field filters and pipe into <span class="mono">stats</span> or <span class="mono">table</span>.</p>`;
    if (r.error) return `<p class="bad pad">${esc(r.error)}</p>`;
    const head = `<div class="muted small sc-count">${r.total} result${r.total === 1 ? "" : "s"}${r.type === "events" ? ` (${r.scanned} events matched)` : ""}</div>`;
    if (r.type === "table") return head + `<div class="sc-tw"><table class="tbl"><tr>${r.columns.map((c) => `<th>${esc(c)}</th>`).join("")}</tr>
      ${r.rows.map((row) => `<tr>${row.map((c) => `<td class="mono small">${esc(c)}</td>`).join("")}</tr>`).join("")}</table></div>`;
    return head + `<div class="sc-ev">${r.events.map((e) => { const t = `${e._t} UTC ${e._raw}`;
      return `<div class="sc-e"><span class="mono small sc-t">${esc(e._t)}</span><span class="mono small sc-raw">${esc(e._raw)}</span>
        <button class="ghost mini" data-pin="${esc(t)}" title="Pin to the case file">${V.pinned.includes(t) ? "📌✔" : "📌"}</button></div>`; }).join("")}</div>`;
  }

  function intelTab(el) {
    el.innerHTML = `<div class="pad"><h3>Threat intelligence platform</h3><p class="muted small">Look up an indicator - an IP address, a domain, an e-mail address or a file hash - against
      Kestrel's feeds and the Gulf Coast Maritime & Logistics ISAC.</p>
      <div class="row"><input id="ti-q" class="mono" placeholder="indicator" spellcheck="false" style="flex:1"><button class="primary" id="ti-go">Look up</button></div>
      <div class="sc-intel">${V.intel_log.slice().reverse().map((i) => i.hit ? `<div class="card ti-hit"><div class="row"><b class="mono">${esc(i.ioc)}</b><span class="cp-tag warn">${esc(i.tlp)}</span>
        <span class="grow"></span><b>${esc(i.actor)}</b></div><p>${esc(i.text)}</p><div class="muted small">${esc(i.source)}</div></div>`
        : `<div class="card ti-miss"><b class="mono">${esc(i.ioc)}</b> <span class="muted">- no matches in any feed</span></div>`).join("")}</div>
      <p class="muted small">${esc(V.intel_note || "TLP:AMBER - share inside Kestrel (and with clients who need it to protect themselves), not publicly.")}</p></div>`;
    const go = async () => {
      const q = $("#ti-q", el).value.trim();
      if (!q) return;
      const r = await ctx.cp("act", { op: "intel", ioc: q });
      V.intel_log = [...V.intel_log, r];
      intelTab(el);
    };
    $("#ti-go", el).onclick = go;
    $("#ti-q", el).onkeydown = (e) => { if (e.key === "Enter") go(); };
  }

  function respTab(el) {
    el.innerHTML = `<div class="pad"><h3>Response actions</h3><p class="muted small">Each action happens immediately and can't be undone. Contain what needs containing - and only that.</p>
      <div class="sc-acts">${V.actions.map((a) => `<div class="sc-act ${a.done ? "done" : ""}"><div><b>${esc(a.label)}</b><div class="muted small">${esc(a.what)}</div>
        ${a.out ? `<div class="sc-out small">✔ ${esc(a.out)}</div>` : ""}</div>
        <button class="${a.done ? "" : "primary"} mini" data-act="${a.id}" ${a.done ? "disabled" : ""}>${a.done ? "Done" : "Do it"}</button></div>`).join("")}</div></div>`;
    $$("[data-act]", el).forEach((b) => b.onclick = async () => {
      const a = V.actions.find((x) => x.id === b.dataset.act);
      if (!(await confirmBox(`${a.label}? ${a.what}`, "Do it"))) return;
      try { V = (await ctx.cp("act", { op: "respond", action: a.id })).desk; respTab(el); } catch (e) { toast("Hmm", e.message, "warn"); }
    });
  }

  function reportTab(el) {
    const R = V.report;
    el.innerHTML = `<div class="pad sc-rep"><h3>Case report - ${esc(V.alert.id)}</h3><p class="muted small">Your answers save as you go. Submit when you're done - that ends the beat.</p>
      ${formHtml(R.fields, ans)}<button class="primary wide" id="rp-go">${esc(R.submit)}</button></div>`;
    wireForm(el, ans, saveAns);
    $("#rp-go", el).onclick = async () => {
      const n = blanks(R.fields, ans);
      if (!(await confirmBox(`${n ? `${n} field${n > 1 ? "s are" : " is"} still empty. ` : ""}Submit the report? This ends the beat.`, "Submit"))) return;
      await ctx.cp("act", { op: "answers", values: ans });
      ctx.finish();
    };
  }

  draw();
}
