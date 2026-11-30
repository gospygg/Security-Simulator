// Campaign - the tabbed workspace (directory, web testing, forensic timeline). Each tab is one of:
//   records   a filterable table of log or timeline entries; click a row for its detail, 📌 to pin it
//   docs      reference documents
//   objects   directory objects (accounts, groups, OUs) with their details and actions
//   repeater  an HTTP request editor: edit, send, read the response; history of everything sent
//   report    the beat's form
// All described by the beat on the server. Talks only to /api/campaign.
import { $, $$, esc, toast, confirmBox, debounce } from "/static/core.js";
import { toolStrip } from "/static/tools.js";
import { formHtml, wireForm, blanks } from "/static/campaign/form.js";
import { docHtml } from "/static/campaign/desk_form.js";

export function drawTabs(host, ctx) {
  let V = ctx.view.desk;
  const L = { tab: V.tabs[0].id, q: {}, sel: {}, raw: null, resp: null, busy: false };
  const ans = { ...V.report.values };
  const saveAns = debounce(() => ctx.cp("act", { op: "answers", values: ans }).catch(() => {}), 500);
  host.innerHTML = `<div class="tb"><nav class="sc-tabs">${V.tabs.map((t) => `<button data-tab="${t.id}">${esc(t.label)}</button>`).join("")}<button data-tab="__report">📝 Report</button></nav>
    <div class="tb-body card" id="tb-body"></div></div>`;
  $$(".tb > .sc-tabs button", host).forEach((b) => b.onclick = () => { L.tab = b.dataset.tab; draw(); });

  function draw() {
    $$(".tb > .sc-tabs button", host).forEach((b) => b.classList.toggle("on", b.dataset.tab === L.tab));
    const el = $("#tb-body", host);
    const t = V.tabs.find((x) => x.id === L.tab);
    const page = document.getElementById("cp-page");
    if (L.tab === "__report") { toolStrip(page, "form"); return reportTab(el); }
    toolStrip(page, { records: "logviewer", objects: "aduc", repeater: "burp", docs: "form" }[t.kind], t.kind === "repeater" ? "repeater" : null);
    ({ records: recordsTab, docs: docsTab, objects: objectsTab, repeater: repeaterTab }[t.kind])(el, t);
  }

  function detailHtml(d) {
    if (!d) return "";
    if (typeof d === "string") return `<pre class="tb-pre mono">${esc(d)}</pre>`;
    return `<table class="tbl kv small">${d.map(([k, v]) => `<tr><th>${esc(k)}</th><td class="${String(v).length > 60 ? "small" : ""}">${esc(v)}</td></tr>`).join("")}</table>`;
  }

  function recordsTab(el, t) {
    const q = (L.q[t.id] || "").toLowerCase();
    const rows = t.rows.map((r, i) => ({ ...r, i })).filter((r) => !q || r.cells.join(" ").toLowerCase().includes(q));
    const sel = L.sel[t.id];
    el.innerHTML = `<div class="tb-rec"><div class="hd-logbar"><b>${esc(t.title)}</b><span class="muted small">${esc(t.note || "")}</span><span class="grow"></span>
        <input id="tb-q" placeholder="filter - any text" value="${esc(L.q[t.id] || "")}"><span class="muted small">${rows.length} of ${t.rows.length}</span></div>
      <div class="tb-split"><div class="tb-list"><table class="tbl tb-t"><tr><th></th>${t.cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr>
        ${rows.map((r) => `<tr data-i="${r.i}" class="${r.bad ? "fail" : ""} ${sel === r.i ? "on" : ""}"><td>${r.pin ? `<button class="ghost mini" data-pin="${esc(r.pin)}" title="Pin to the case file">${V.pinned.includes(r.pin) ? "📌✔" : "📌"}</button>` : ""}</td>
          ${r.cells.map((c, k) => `<td class="${k === 0 ? "mono nowrap" : ""}">${esc(c)}</td>`).join("")}</tr>`).join("")}</table>${rows.length ? "" : `<p class="muted pad">Nothing matches.</p>`}</div>
        <div class="tb-detail">${sel != null && t.rows[sel] ? detailHtml(t.rows[sel].detail || t.cols.map((c, k) => [c, t.rows[sel].cells[k]])) : `<p class="muted small pad">Click a row to see everything in it.</p>`}</div></div></div>`;
    $("#tb-q", el).oninput = debounce((e) => { L.q[t.id] = e.target.value; recordsTab(el, t); const i = $("#tb-q", el); i.focus(); i.selectionStart = i.selectionEnd = i.value.length; }, 250);
    $$("tr[data-i]", el).forEach((tr) => tr.onclick = (e) => { if (e.target.closest("[data-pin]")) return; L.sel[t.id] = +tr.dataset.i; recordsTab(el, t); });
    $$("[data-pin]", el).forEach((b) => b.onclick = async () => { V.pinned = await ctx.pin(b.dataset.pin); b.textContent = "📌✔"; });
  }

  function docsTab(el, t) { el.innerHTML = `<div class="tb-docs">${t.docs.map(docHtml).join("")}</div>`; }

  function objectsTab(el, t) {
    const sel = L.sel[t.id] ?? 0;
    const o = t.rows[sel];
    el.innerHTML = `<div class="tb-split tb-obj"><div class="tb-list"><div class="hd-logbar"><b>${esc(t.title)}</b><span class="muted small">${esc(t.note || "")}</span></div>
        <table class="tbl tb-t"><tr>${t.cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr>
        ${t.rows.map((r, i) => `<tr data-i="${i}" class="${i === sel ? "on" : ""}">${r.cells.map((c, k) => `<td class="${k === 0 ? "mono nowrap" : ""}">${esc(c)}</td>`).join("")}</tr>`).join("")}</table></div>
      <div class="tb-detail">${o ? `<h3 class="mono">${esc(o.cells[0])}</h3>${detailHtml(o.detail)}
        ${o.actions.length ? `<div class="label">Actions</div><div class="hd-acts">${o.actions.map((a) => `<div class="hd-act ${a.done ? "done" : ""}"><button class="${a.done ? "" : "primary"} mini" data-act="${a.id}" ${a.done ? "disabled" : ""}>${a.done ? "✔ " : ""}${esc(a.label)}</button>
          <span class="muted small">${esc(a.what)}</span></div>`).join("")}</div>` : `<p class="muted small">No actions for this object.</p>`}` : ""}</div></div>`;
    $$("tr[data-i]", el).forEach((tr) => tr.onclick = () => { L.sel[t.id] = +tr.dataset.i; objectsTab(el, t); });
    $$("[data-act]", el).forEach((b) => b.onclick = async () => {
      const a = o.actions.find((x) => x.id === b.dataset.act);
      if (!(await confirmBox(`${a.label} - ${o.cells[0]}? ${a.what}`, a.label))) return;
      try {
        V = (await ctx.cp("act", { op: "obj_act", obj: o.id, action: a.id })).desk;
        toast("Done", `${a.label}: ${o.cells[0]}`, "good", 2500);
        draw();
      } catch (e) { toast("Hmm", e.message, "warn"); }
    });
  }

  function repeaterTab(el, t) {
    if (L.raw == null) L.raw = t.templates[0].raw;
    el.innerHTML = `<div class="rp"><div class="rp-top"><span class="muted small">Start from:</span>${t.templates.map((x, i) => `<button class="mini ghost" data-tpl="${i}">${esc(x.label)}</button>`).join("")}
        <span class="grow"></span><span class="muted small">${esc(t.note || "")}</span></div>
      <div class="rp-split"><div class="rp-pane"><div class="rp-h"><b>Request</b><span class="grow"></span><button class="primary" id="rp-send">Send ▶</button></div>
          <textarea id="rp-raw" class="mono" spellcheck="false">${esc(L.raw)}</textarea></div>
        <div class="rp-pane"><div class="rp-h"><b>Response</b>${L.resp ? `<span class="cp-tag ${L.resp.status < 300 ? "ok" : "warn"}">${L.resp.status}</span><span class="muted small">${L.resp.len} bytes</span>` : ""}</div>
          <pre class="mono rp-resp">${L.resp ? esc(L.resp.raw) : `<span class="muted">Send a request to see the response.</span>`}</pre></div></div>
      <div class="label">History</div><div class="rp-hist">${(t.history || []).slice().reverse().map((h, i) => `<button class="rp-hi" data-h="${t.history.length - 1 - i}"><span class="mono">${esc(h.line)}</span><span class="cp-tag ${h.status < 300 ? "ok" : "warn"}">${h.status}</span></button>`).join("") || `<span class="muted small">Nothing sent yet.</span>`}</div></div>`;
    const raw = $("#rp-raw", el);
    raw.oninput = () => { L.raw = raw.value; };
    $$("[data-tpl]", el).forEach((b) => b.onclick = () => { L.raw = t.templates[+b.dataset.tpl].raw; repeaterTab(el, t); });
    $$("[data-h]", el).forEach((b) => b.onclick = () => { const h = t.history[+b.dataset.h]; L.raw = h.raw; L.resp = h.resp; repeaterTab(el, t); });
    $("#rp-send", el).onclick = async () => {
      if (L.busy) return;
      L.busy = true;
      try {
        const r = await ctx.cp("act", { op: "send", raw: L.raw });
        L.resp = r.resp;
        V = r.view.desk;
        draw();
      } catch (e) { toast("Couldn't send", e.message, "warn"); }
      L.busy = false;
    };
  }

  function reportTab(el) {
    const R = V.report;
    el.innerHTML = `<div class="pad sc-rep"><h3>${esc(R.title || "Report")}</h3><p class="muted small">Your answers save as you go. Submit when you're done - that ends the beat.</p>
      ${formHtml(R.fields, ans)}<button class="primary wide" id="tb-go">${esc(R.submit)}</button></div>`;
    wireForm(el, ans, saveAns);
    $("#tb-go", el).onclick = async () => {
      const n = blanks(R.fields, ans);
      if (!(await confirmBox(`${n ? `${n} field${n > 1 ? "s are" : " is"} still empty. ` : ""}${R.submit}? This ends the beat.`, "Submit"))) return;
      await ctx.cp("act", { op: "answers", values: ans });
      ctx.finish();
    };
  }

  draw();
}
