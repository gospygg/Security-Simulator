// Campaign - the service desk workspace (beat p1). The campaign's own screen: the call, the directory with account actions,
// the user's sign-in log and the ticket. Talks only to /api/campaign.
import { $, $$, esc, toast, confirmBox, debounce } from "/static/core.js";

export function drawHelpdesk(host, ctx) {
  const L = { tab: "dir", filt: "all", q: "" };
  let V = ctx.view.desk;
  const tk = { ...V.ticket };
  const saveTicket = debounce(() => ctx.cp("act", { op: "ticket", ...tk }).catch(() => {}), 500);
  const flush = () => ctx.cp("act", { op: "ticket", ...tk });

  host.innerHTML = `<div class="hd">
    <section class="hd-call card" id="hd-call"></section>
    <section class="hd-mid card"><div class="hd-tabs">${[["dir", "👤 Directory"], ["log", "🔐 Sign-in log"], ["pol", "📘 Policy"]].map(([k, l]) =>
      `<button data-tab="${k}" class="${k === L.tab ? "on" : ""}">${l}</button>`).join("")}</div><div class="hd-tab" id="hd-tab"></div></section>
    <section class="hd-tk card" id="hd-tk"></section></div>`;

  const call = () => {
    const el = $("#hd-call", host);
    const grp = (kind, label) => `<div class="label">${label}</div>${V.lines.filter((l) => l.kind === kind).map((l) =>
      `<button class="hd-line ${l.used ? "used" : ""}" data-say="${l.id}" ${l.off ? "disabled" : ""}>${l.used ? "✔ " : ""}${esc(l.text)}</button>`).join("")}`;
    el.innerHTML = `<div class="hd-callh"><span class="hd-ring">📞</span><div><b>${esc(V.user.name)}</b><div class="muted small">${esc(V.user.title)} · inbound call</div>
      ${V.verified ? `<span class="cp-tag ok">Identity checked</span>` : `<span class="cp-tag warn">Not verified</span>`}</div></div>
      <div class="hd-trans" id="hd-trans"><div class="msg them"><b>Rosa</b>${esc(V.open)}</div>
        ${V.transcript.map((t) => `<div class="msg you"><b>You</b>${esc(t.you)}</div><div class="msg them"><b>Rosa</b>${esc(t.them)}</div>`).join("")}</div>
      <div class="hd-choices">${grp("verify", "Verify")}${grp("ask", "Ask")}${grp("advise", "Advise")}</div>`;
    $("#hd-trans", el).scrollTop = 1e6;
    $$("[data-say]", el).forEach((b) => b.onclick = async () => {
      try { await flush(); V = (await ctx.cp("act", { op: "say", id: b.dataset.say })).desk; call(); tab(); }
      catch (e) { toast("Hmm", e.message, "warn"); }
    });
  };

  const tab = () => {
    const el = $("#hd-tab", host);
    $$(".hd-tabs button", host).forEach((b) => b.classList.toggle("on", b.dataset.tab === L.tab));
    if (L.tab === "pol") { el.innerHTML = `<div class="pad"><h3>Identity verification - policy SD-04</h3><p>${esc(V.policy)}</p></div>`; return; }
    if (L.tab === "dir") {
      const u = V.user;
      el.innerHTML = `<div class="pad"><div class="hd-user"><div class="hd-av">${esc(u.name.split(" ").map((x) => x[0]).join(""))}</div>
        <div><h3>${esc(u.name)}</h3><div class="muted">${esc(u.title)} · ${esc(u.dept)}</div></div></div>
        <table class="tbl kv">${[["Username", u.user], ["E-mail", u.email], ["Phone (on file)", u.phone], ["Office", u.office], ["Manager", u.manager],
          ["MFA methods", u.mfa], ["Account", u.status + (V.actions.find((a) => a.id === "disable" && a.done) ? " → Disabled" : "")], ["Password last set", u.last_pw]]
          .map(([k, v]) => `<tr><th>${k}</th><td>${esc(v)}</td></tr>`).join("")}</table>
        <div class="label">Account actions</div>
        ${V.verified ? "" : `<p class="muted small">🔒 Verify the caller first (policy SD-04).</p>`}
        <div class="hd-acts">${V.actions.map((a) => `<div class="hd-act ${a.done ? "done" : ""}"><button class="${a.done ? "" : "primary"} mini" data-act="${a.id}" ${a.done ? "disabled" : ""}>${a.done ? "✔ " : ""}${esc(a.label)}</button>
          <span class="muted small">${esc(a.what)}</span></div>`).join("")}</div></div>`;
      $$("[data-act]", el).forEach((b) => b.onclick = async () => {
        const a = V.actions.find((x) => x.id === b.dataset.act);
        if (!(await confirmBox(`${a.label} for ${V.user.user}? ${a.what}`, a.label))) return;
        try { V = (await ctx.cp("act", { op: "account", action: a.id })).desk; tab(); toast("Done", `${a.label}: ${V.user.user}`, "good", 2500); }
        catch (e) { toast("Not allowed", e.message, "warn"); }
      });
      return;
    }
    const rows = V.signins.filter((r) => (L.filt === "all" || r.result.toLowerCase() === L.filt) && (!L.q || JSON.stringify(r).toLowerCase().includes(L.q.toLowerCase())));
    el.innerHTML = `<div class="hd-logbar"><b>Sign-in log - ${esc(V.user.user)}</b><span class="muted small">Entra ID · times in UTC (Houston is UTC-5, so 11:52 UTC = 06:52 CDT)</span><span class="grow"></span>
        <select id="lg-f">${["all", "success", "failure"].map((f) => `<option value="${f}" ${f === L.filt ? "selected" : ""}>${f === "all" ? "All results" : f[0].toUpperCase() + f.slice(1)}</option>`).join("")}</select>
        <input id="lg-q" placeholder="filter: IP, app, text…" value="${esc(L.q)}"></div>
      <div class="hd-logw"><table class="tbl hd-log"><tr><th></th><th>Time (UTC, month-day)</th><th>Application</th><th>IP address</th><th>Location</th><th>Result</th><th>Detail</th></tr>
        ${rows.map((r) => { const txt = `${r._t} UTC ${r.user} ${r.app} ${r.src_ip} ${r.location} ${r.result}: ${r.detail}`;
          return `<tr class="${r.result === "Failure" ? "fail" : ""}"><td><button class="ghost mini" data-pin="${esc(txt)}" title="Pin to the case file">${V.pinned.includes(txt) ? "📌✔" : "📌"}</button></td><td class="mono">${esc(r._t.slice(5))}</td><td>${esc(r.app.replace("Office 365 ", ""))}</td><td class="mono">${esc(r.src_ip)}</td><td>${esc(r.location)}</td>
          <td>${r.result === "Success" ? `<span class="good">Success</span>` : `<span class="bad">Failure</span>`}</td><td class="small">${esc(r.detail)}</td></tr>`; }).join("")}</table>
        ${rows.length ? "" : `<p class="muted pad">No sign-ins match.</p>`}</div>`;
    $("#lg-f", el).onchange = (e) => { L.filt = e.target.value; tab(); };
    $("#lg-q", el).oninput = debounce((e) => { L.q = e.target.value; tab(); $("#lg-q", host)?.focus(); const i = $("#lg-q", host); if (i) i.selectionStart = i.selectionEnd = i.value.length; }, 300);
    $$("[data-pin]", el).forEach((b) => b.onclick = async () => { V.pinned = await ctx.pin(b.dataset.pin); tab(); });
  };

  const ticket = () => {
    const el = $("#hd-tk", host);
    const sel = (k, label) => `<label class="hd-f"><span>${label}</span><select data-tk="${k}"><option value="">- choose -</option>${V.opts[k].map((o) =>
      `<option ${tk[k] === o ? "selected" : ""}>${esc(o)}</option>`).join("")}</select></label>`;
    el.innerHTML = `<h3>🎫 Ticket INC-0048213</h3><div class="muted small">Caller: ${esc(V.user.name)} (${esc(V.user.user)}) · opened 07:20 CDT</div>
      ${sel("category", "Category")}${sel("priority", "Priority")}${sel("route", "Assignment")}
      <label class="hd-f"><span>Suspicious source IP</span><input data-tk="ip" class="mono" placeholder="from the sign-in log" value="${esc(tk.ip || "")}" spellcheck="false"></label>
      <label class="hd-f col"><span>Work notes</span><textarea data-tk="notes" rows="8" placeholder="What happened, what you found, what you did.">${esc(tk.notes || "")}</textarea></label>
      <button class="primary wide" id="tk-go">Close the call and submit the ticket</button>`;
    $$("[data-tk]", el).forEach((i) => { i.oninput = i.onchange = () => { tk[i.dataset.tk] = i.value; saveTicket(); }; });
    $("#tk-go", el).onclick = async () => {
      if (!tk.route) { toast("Where does it go?", "Choose the ticket's assignment first.", "warn"); return; }
      if (!(await confirmBox("Close the call and submit the ticket? You can't change anything after this.", "Submit"))) return;
      await flush();
      ctx.finish();
    };
  };

  $$(".hd-tabs button", host).forEach((b) => b.onclick = () => { L.tab = b.dataset.tab; tab(); });
  call(); tab(); ticket();
}
