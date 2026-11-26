// Campaign - the packet analysis workspace: a Wireshark-style packet list with display filters, packet details and bytes, Follow TCP Stream,
// IPv4 conversations, and the analysis form. The capture is built by the campaign (core/pkt engine) - talks only to /api/campaign.
import { $, $$, esc, toast, confirmBox, debounce } from "/static/core.js";
import { formHtml, wireForm, blanks } from "/static/campaign/form.js";

export function drawPacket(host, ctx) {
  const V = ctx.view.desk;
  const L = { tab: "cap", flt: "", rows: [], shown: 0, total: V.cap.packets, sel: null, det: null, hl: null, busy: false, err: "" };
  const ans = { ...V.report.values };
  const saveAns = debounce(() => ctx.cp("act", { op: "answers", values: ans }).catch(() => {}), 500);

  host.innerHTML = `<div class="pk"><nav class="sc-tabs"><button data-tab="cap">📦 Capture</button><button data-tab="conv">📊 Conversations</button><button data-tab="report">📝 Analysis</button>
      <span class="grow"></span><span class="muted small">${esc(V.cap.name)} · ${V.cap.packets} packets · ${esc(V.cap.host)}</span></nav>
    <div class="pk-body card" id="pk-body"></div></div>`;
  $$(".pk .sc-tabs button", host).forEach((b) => b.onclick = () => { L.tab = b.dataset.tab; draw(); });

  function draw() {
    $$(".pk .sc-tabs button", host).forEach((b) => b.classList.toggle("on", b.dataset.tab === L.tab));
    const el = $("#pk-body", host);
    if (L.tab === "cap") capTab(el);
    else if (L.tab === "conv") convTab(el);
    else reportTab(el);
  }

  async function load(offset = 0) {
    L.busy = true;
    try {
      const r = await ctx.cp("act", { op: "rows", flt: L.flt, offset });
      L.rows = offset ? L.rows.concat(r.rows) : r.rows;
      L.shown = r.shown; L.total = r.total; L.err = "";
    } catch (e) { L.err = e.message; }
    L.busy = false;
  }

  function capTab(el) {
    el.innerHTML = `<div class="pk-cap"><div class="pk-note muted small">${esc(V.cap.note)}</div>
      <div class="pk-fbar ${L.err ? "bad-f" : L.flt ? "ok-f" : ""}"><span class="mono">🔎</span><input id="pk-f" class="mono" spellcheck="false" autocomplete="off" placeholder="Apply a display filter … e.g. dns, http.request, ip.addr == 10.10.30.22" value="${esc(L.flt)}">
        <button class="primary mini" id="pk-go">Apply</button><button class="ghost mini" id="pk-clear">Clear</button></div>
      ${L.err ? `<div class="bad small pk-err">${esc(L.err)}</div>` : ""}
      <div class="pk-list" id="pk-list"><table class="pk-t"><tr><th>No.</th><th>Time</th><th>Source</th><th>Destination</th><th>Protocol</th><th>Length</th><th>Info</th></tr>
        ${L.rows.map((r) => `<tr data-no="${r[0]}" class="pc-${esc(r[7] || "")} ${r[0] === L.sel ? "on" : ""}"><td>${r[0]}</td><td>${r[1].toFixed(6)}</td><td>${esc(r[2])}</td><td>${esc(r[3])}</td>
          <td>${esc(r[4])}</td><td>${r[5]}</td><td>${esc(r[6])}</td></tr>`).join("")}</table>
        ${L.rows.length < L.shown ? `<button class="ghost mini pk-more" id="pk-more">Show more (${L.rows.length} of ${L.shown})</button>` : ""}</div>
      <div class="pk-status muted small">Displayed: ${L.shown} of ${L.total} packets</div>
      <div class="pk-lower"><div class="pk-tree" id="pk-tree">${treeHtml()}</div><div class="pk-hex" id="pk-hex">${hexHtml()}</div></div></div>`;
    const apply = async () => { L.flt = $("#pk-f", el).value.trim(); L.sel = null; L.det = null; await load(0); capTab(el); };
    $("#pk-go", el).onclick = apply;
    $("#pk-f", el).onkeydown = (e) => { if (e.key === "Enter") apply(); };
    $("#pk-clear", el).onclick = async () => { L.flt = ""; await load(0); capTab(el); };
    $("#pk-more", el)?.addEventListener("click", async () => { const s = $("#pk-list", el).scrollTop; await load(L.rows.length); capTab(el); $("#pk-list", el).scrollTop = s; });
    $$("#pk-list tr[data-no]", el).forEach((tr) => tr.onclick = async () => {
      L.sel = +tr.dataset.no; L.hl = null;
      L.det = await ctx.cp("act", { op: "detail", no: L.sel });
      $$("#pk-list tr", el).forEach((x) => x.classList.toggle("on", x === tr));
      $("#pk-tree", el).innerHTML = treeHtml(); $("#pk-hex", el).innerHTML = hexHtml(); wireTree(el);
    });
    wireTree(el);
  }

  function treeHtml() {
    const d = L.det;
    if (!d) return `<div class="muted small pad">Select a packet to see its details.</div>`;
    let id = 0;
    const rec = (n, depth) => { const k = id++; const kids = n.k || [];
      return `<div class="pt-n" data-s="${n.s ?? ""}" data-n="${n.n ?? ""}" style="padding-left:${depth * 14}px" title="${esc(n.f || "")}">${kids.length ? `<span class="pt-tw" data-k="${k}">▸</span>` : `<span class="pt-tw"> </span>`}${esc(n.t)}</div>
        ${kids.length ? `<div class="pt-kids hidden" data-kk="${k}">${kids.map((c) => rec(c, depth + 1)).join("")}</div>` : ""}`; };
    return `${d.stream ? `<div class="row"><button class="mini ghost" id="pk-follow">Follow ${esc(d.stream[0].toUpperCase())} stream ${d.stream[1]}</button></div>` : ""}` + d.tree.map((n) => rec(n, 0)).join("");
  }

  function wireTree(el) {
    $$(".pt-tw[data-k]", el).forEach((t) => t.onclick = (e) => { e.stopPropagation(); const box = $(`[data-kk="${t.dataset.k}"]`, el); box.classList.toggle("hidden"); t.textContent = box.classList.contains("hidden") ? "▸" : "▾"; });
    $$(".pt-n", el).forEach((n) => n.onclick = () => { if (n.dataset.s === "") return; L.hl = [+n.dataset.s, +n.dataset.n]; $$(".pt-n", el).forEach((x) => x.classList.toggle("on", x === n)); $("#pk-hex", el).innerHTML = hexHtml(); });
    $("#pk-follow", el)?.addEventListener("click", () => follow(L.det.stream[0], L.det.stream[1]));
  }

  function hexHtml() {
    const d = L.det;
    if (!d) return "";
    const b = d.hex.match(/../g) || [];
    const [hs, hn] = L.hl || [-1, 0];
    const lines = [];
    for (let o = 0; o < b.length; o += 16) {
      const seg = b.slice(o, o + 16);
      const cls = (i) => (o + i >= hs && o + i < hs + hn ? "hl" : "");
      lines.push(`<span class="hx-o">${o.toString(16).padStart(4, "0")}</span>  ${seg.map((x, i) => `<span class="${cls(i)}">${x}</span>`).join(" ")}${"   ".repeat(16 - seg.length)}  ${seg.map((x, i) => {
        const c = parseInt(x, 16); return `<span class="${cls(i)}">${c >= 32 && c < 127 ? esc(String.fromCharCode(c)) : "."}</span>`; }).join("")}`);
    }
    return `<pre class="mono">${lines.join("\n")}</pre>`;
  }

  async function follow(kind, sid) {
    let r;
    try { r = await ctx.cp("act", { op: "follow", kind, sid }); } catch (e) { toast("Can't follow", e.message, "warn"); return; }
    const ov = document.createElement("div");
    ov.className = "pk-follow";
    ov.innerHTML = `<div class="card pk-fbox"><div class="row"><b>Follow ${esc(kind.toUpperCase())} stream ${sid}</b><span class="muted small">${esc(r.client)} → ${esc(r.server)} ·
      ${r.bytes[0]} bytes sent, ${r.bytes[1]} received</span><span class="grow"></span><button class="mini" id="pf-flt">Filter on this stream</button><button class="mini" id="pf-x">Close</button></div>
      <pre class="mono pf-body">${r.chunks.map((c) => `<span class="${c.d ? "pf-s" : "pf-c"}">${esc(c.text.length > 6000 ? c.text.slice(0, 6000) + `\n… (${c.len} bytes in total)` : c.text)}</span>`).join("")}</pre></div>`;
    host.appendChild(ov);
    $("#pf-x", ov).onclick = () => ov.remove();
    $("#pf-flt", ov).onclick = async () => { ov.remove(); L.flt = r.filter; await load(0); L.tab = "cap"; draw(); };
  }

  async function convTab(el) {
    el.innerHTML = `<div class="muted pad">Counting…</div>`;
    const r = await ctx.cp("act", { op: "conv", kind: "ipv4", flt: "" });
    el.innerHTML = `<div class="pad"><h3>Conversations - IPv4</h3><p class="muted small">Every pair of addresses that talked, busiest first. One external address with lots of small,
      regular conversations is worth a closer look.</p><div class="fd-tw"><table class="tbl"><tr><th>Address A</th><th>Address B</th><th>Packets</th><th>Bytes</th><th>A → B bytes</th><th>B → A bytes</th><th>Duration (s)</th><th></th></tr>
      ${r.rows.map((c) => `<tr><td class="mono">${esc(c.a)}</td><td class="mono">${esc(c.b)}</td><td>${c.packets}</td><td>${c.bytes.toLocaleString()}</td><td>${c.ab_bytes.toLocaleString()}</td>
        <td>${c.ba_bytes.toLocaleString()}</td><td>${c.duration}</td><td><button class="ghost mini" data-cf="ip.addr == ${esc(c.a)} && ip.addr == ${esc(c.b)}">Filter</button></td></tr>`).join("")}</table></div></div>`;
    $$("[data-cf]", el).forEach((b) => b.onclick = async () => { L.flt = b.dataset.cf; await load(0); L.tab = "cap"; draw(); });
  }

  function reportTab(el) {
    const R = V.report;
    el.innerHTML = `<div class="pad sc-rep"><h3>Analysis - KST-FIN-022</h3><p class="muted small">Your answers save as you go. Submit when you're done - that ends the beat.</p>
      ${formHtml(R.fields, ans)}<button class="primary wide" id="pr-go">${esc(R.submit)}</button></div>`;
    wireForm(el, ans, saveAns);
    $("#pr-go", el).onclick = async () => {
      const n = blanks(R.fields, ans);
      if (!(await confirmBox(`${n ? `${n} field${n > 1 ? "s are" : " is"} still empty. ` : ""}Submit the analysis? This ends the beat.`, "Submit"))) return;
      await ctx.cp("act", { op: "answers", values: ans });
      ctx.finish();
    };
  }

  load(0).then(draw);
}
