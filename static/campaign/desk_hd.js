// Campaign - the service desk workspace. Data-driven: the call, tabs (directory + account actions, a log, a policy) and a ticket form,
// all described by the beat on the server. Talks only to /api/campaign.
import { $, $$, esc, toast, confirmBox, debounce } from "/static/core.js";
import { formHtml, wireForm } from "/static/campaign/form.js";

export function drawHelpdesk(host, ctx) {
  let V = ctx.view.desk;
  const L = { tab: V.tabs[0].id, filt: "all", q: "" };
  const tk = { ...V.ticket.values };
  const saveTicket = debounce(() => ctx.cp("act", { op: "ticket", values: tk }).catch(() => {}), 500);
  const flush = () => ctx.cp("act", { op: "ticket", values: tk });

  host.innerHTML = `<div class="hd">
    <section class="hd-call card" id="hd-call"></section>
    <section class="hd-mid card"><div class="hd-tabs">${V.tabs.map((t) => `<button data-tab="${t.id}">${esc(t.label)}</button>`).join("")}</div><div class="hd-tab" id="hd-tab"></div></section>
    <section class="hd-tk card" id="hd-tk"></section></div>`;

  const call = () => {
    const el = $("#hd-call", host);
    const grp = ([kind, label]) => { const ls = V.lines.filter((l) => l.kind === kind); return ls.length ? `<div class="label">${esc(label)}</div>${ls.map((l) =>
      `<button class="hd-line ${l.used ? "used" : ""}" data-say="${l.id}" ${l.off ? "disabled" : ""}>${l.used ? "✔ " : ""}${esc(l.text)}</button>`).join("")}` : ""; };
    const who = V.caller.name.split(" ")[0];
    el.innerHTML = `<div class="hd-callh"><span class="hd-ring">📞</span><div><b>${esc(V.caller.name)}</b><div class="muted small">${esc(V.caller.sub)}</div>
      ${V.verified ? `<span class="cp-tag ok">Identity checked</span>` : `<span class="cp-tag warn">Not verified</span>`}</div></div>
      <div class="hd-trans" id="hd-trans"><div class="msg them"><b>${esc(who)}</b>${esc(V.open)}</div>
        ${V.transcript.map((t) => `<div class="msg you"><b>You</b>${esc(t.you)}</div>${t.them ? `<div class="msg them"><b>${esc(t.who || who)}</b>${esc(t.them)}</div>` : ""}`).join("")}</div>
      <div class="hd-choices">${V.groups.map(grp).join("")}</div>`;
    $("#hd-trans", el).scrollTop = 1e6;
    $$("[data-say]", el).forEach((b) => b.onclick = async () => {
      try { await flush(); V = (await ctx.cp("act", { op: "say", id: b.dataset.say })).desk; call(); tab(); }
      catch (e) { toast("Hmm", e.message, "warn"); }
    });
  };

  const tab = () => {
    const el = $("#hd-tab", host);
    $$(".hd-tabs button", host).forEach((b) => b.classList.toggle("on", b.dataset.tab === L.tab));
    const t = V.tabs.find((x) => x.id === L.tab);
    if (t.kind === "text") { el.innerHTML = `<div class="pad"><h3>${esc(t.title)}</h3>${t.text.split("\n\n").map((p) => `<p>${esc(p)}</p>`).join("")}</div>`; return; }
    if (t.kind === "dir") {
      const c = t.card;
      el.innerHTML = `<div class="pad"><div class="hd-user"><div class="hd-av">${esc(c.name.split(" ").map((x) => x[0]).join(""))}</div>
        <div><h3>${esc(c.name)}</h3><div class="muted">${esc(c.sub)}</div></div></div>
        <table class="tbl kv">${c.rows.map(([k, v]) => `<tr><th>${esc(k)}</th><td>${esc(v)}</td></tr>`).join("")}</table>
        ${t.actions.length ? `<div class="label">Account actions</div>${t.locked ? `<p class="muted small">🔒 ${esc(t.lock_msg)}</p>` : ""}
        <div class="hd-acts">${t.actions.map((a) => `<div class="hd-act ${a.done ? "done" : ""}"><button class="${a.done ? "" : "primary"} mini" data-act="${a.id}" ${a.done ? "disabled" : ""}>${a.done ? "✔ " : ""}${esc(a.label)}</button>
          <span class="muted small">${esc(a.what)}</span></div>`).join("")}</div>` : ""}</div>`;
      $$("[data-act]", el).forEach((b) => b.onclick = async () => {
        const a = t.actions.find((x) => x.id === b.dataset.act);
        if (!(await confirmBox(`${a.label} for ${t.target}? ${a.what}`, a.label))) return;
        try { V = (await ctx.cp("act", { op: "account", action: a.id })).desk; tab(); toast("Done", `${a.label}: ${t.target}`, "good", 2500); }
        catch (e) { toast("Not allowed", e.message, "warn"); }
      });
      return;
    }
    const resCol = t.cols.findIndex((c) => c === "Result");
    const rows = t.rows.filter((r) => (L.filt === "all" || resCol < 0 || r.cells[resCol].toLowerCase() === L.filt) && (!L.q || r.cells.join(" ").toLowerCase().includes(L.q.toLowerCase())));
    el.innerHTML = `<div class="hd-logbar"><b>${esc(t.title)}</b><span class="muted small">${esc(t.note || "")}</span><span class="grow"></span>
        ${resCol >= 0 ? `<select id="lg-f">${["all", "success", "failure"].map((f) => `<option value="${f}" ${f === L.filt ? "selected" : ""}>${f === "all" ? "All results" : f[0].toUpperCase() + f.slice(1)}</option>`).join("")}</select>` : ""}
        <input id="lg-q" placeholder="filter…" value="${esc(L.q)}"></div>
      <div class="hd-logw"><table class="tbl hd-log"><tr><th></th>${t.cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr>
        ${rows.map((r) => `<tr class="${r.bad ? "fail" : ""}"><td><button class="ghost mini" data-pin="${esc(r.pin)}" title="Pin to the case file">${V.pinned.includes(r.pin) ? "📌✔" : "📌"}</button></td>
          ${r.cells.map((c, i) => `<td class="${i === 0 || /^\d+\.\d+\.\d+\.\d+$/.test(c) ? "mono" : i === r.cells.length - 1 ? "small" : ""}">${i === resCol ? `<span class="${c === "Success" ? "good" : "bad"}">${esc(c)}</span>` : esc(c)}</td>`).join("")}</tr>`).join("")}</table>
        ${rows.length ? "" : `<p class="muted pad">Nothing matches.</p>`}</div>`;
    $("#lg-f", el)?.addEventListener("change", (e) => { L.filt = e.target.value; tab(); });
    $("#lg-q", el).oninput = debounce((e) => { L.q = e.target.value; tab(); const i = $("#lg-q", host); if (i) { i.focus(); i.selectionStart = i.selectionEnd = i.value.length; } }, 300);
    $$("[data-pin]", el).forEach((b) => b.onclick = async () => { V.pinned = await ctx.pin(b.dataset.pin); tab(); });
  };

  const ticket = () => {
    const el = $("#hd-tk", host);
    const T = V.ticket;
    el.innerHTML = `<h3>${esc(T.title)}</h3><div class="muted small">${esc(T.sub)}</div>${formHtml(T.fields, tk)}
      <button class="primary wide" id="tk-go">${esc(T.submit)}</button>`;
    wireForm(el, tk, saveTicket);
    $("#tk-go", el).onclick = async () => {
      if (T.need && !tk[T.need]) { toast("Not yet", "Choose where the ticket goes first.", "warn"); return; }
      if (!(await confirmBox(`${T.submit}? You can't change anything after this.`, "Submit"))) return;
      await flush();
      ctx.finish();
    };
  };

  $$(".hd-tabs button", host).forEach((b) => b.onclick = () => { L.tab = b.dataset.tab; tab(); });
  call(); tab(); ticket();
}
