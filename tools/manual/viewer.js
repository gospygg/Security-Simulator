// Security Simulator manual viewer: contents, search, jump-back stack, glossary "Back to reading", picture zoom.
// Works the same opened from disk (file://), in a browser, or inside the game's Help window.
(() => {
  const main = document.getElementById("main");
  const doc = document.getElementById("doc");
  const backBtn = document.getElementById("back");
  const crumb = document.getElementById("crumb");
  const q = document.getElementById("q");
  const res = document.getElementById("res");
  const stack = [];                      // where you jumped FROM: {id} (a link) or {y} (a scroll position)
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const byId = (id) => { try { return document.getElementById(decodeURIComponent(id)); } catch (e) { return null; } };

  // ------------------------------------------------------------------ scrolling to a place
  function show(el, how = "start") {
    if (!el) return;
    const sec = el.closest(".section");
    openToc(sec ? sec.id : null);
    el.scrollIntoView({ block: how });
    flash(el.closest(".gterm") || el);
  }
  function flash(el) { el.classList.remove("flash"); void el.offsetWidth; el.classList.add("flash"); }
  function go(id, push = true) {
    const el = byId(id);
    if (!el) return false;
    if (push) history.pushState({ id }, "", "#" + id);
    show(el);
    return true;
  }
  function remember(fromLink) {
    if (fromLink && fromLink.id) stack.push({ id: fromLink.id });
    else stack.push({ y: main.scrollTop });
    if (stack.length > 60) stack.shift();
    updBack();
  }
  function goBack() {
    const s = stack.pop();
    updBack();
    if (!s) { if (history.length > 1) history.back(); return; }
    if (s.id) {
      const el = byId(s.id);
      if (el) { history.replaceState(null, "", "#" + (el.closest("[id].gterm, .chapter, .section")?.id || "")); el.scrollIntoView({ block: "center" }); flash(el); }
    } else { main.scrollTop = s.y; }
  }
  function updBack() {
    backBtn.hidden = !stack.length;
    $$(".gterm .back").forEach((b) => { b.disabled = !stack.length && history.length < 2; });
  }

  // every internal link goes through here so "back" always knows where you were
  document.addEventListener("click", (e) => {
    const a = e.target.closest("a[href^='#']");
    if (a) {
      const id = a.getAttribute("href").slice(1);
      if (!id) return;
      e.preventDefault();
      if (id === "top") { remember(a); main.scrollTop = 0; history.pushState(null, "", "#top"); return; }
      if (!byId(id)) return;
      remember(a.closest("#doc") ? a : null);
      if (a.closest("#res")) { searchHit(id, q.value); return; }
      go(id);
      return;
    }
    if (e.target.closest("[data-back]")) { e.preventDefault(); goBack(); return; }
    const img = e.target.closest(".fig img");
    if (img) { e.preventDefault(); lightbox(img); }
  });
  backBtn.onclick = goBack;
  document.getElementById("totop").onclick = () => { remember(null); main.scrollTop = 0; history.pushState(null, "", "#top"); };
  window.addEventListener("popstate", () => { const id = location.hash.slice(1); if (id) { const el = byId(id); if (el) show(el); } else main.scrollTop = 0; });
  window.addEventListener("hashchange", () => { const id = location.hash.slice(1); const el = byId(id); if (el) show(el); });

  // ------------------------------------------------------------------ contents: open the current section, highlight the chapter
  function openToc(secId) {
    $$("#toc .tsec").forEach((li) => li.classList.toggle("open", !!secId && li.querySelector(".ts").getAttribute("href") === "#" + secId));
  }
  let ticking = false;
  main.addEventListener("scroll", () => {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(() => {
      ticking = false;
      const y = main.getBoundingClientRect().top + 80;
      let cur = null;
      for (const ch of $$(".chapter, .section")) { if (ch.getBoundingClientRect().top <= y) cur = ch; }
      const sec = cur ? (cur.classList.contains("section") ? cur : cur.closest(".section")) : null;
      const chap = cur && cur.classList.contains("chapter") ? cur : null;
      $$("#toc a.cur").forEach((a) => a.classList.remove("cur"));
      if (sec) {
        openToc(sec.id);
        const link = document.querySelector(`#toc a[href="#${chap ? chap.id : sec.id}"]`);
        if (link) { link.classList.add("cur"); if (!isVisible(link)) link.scrollIntoView({ block: "nearest" }); }
        crumb.textContent = sec.querySelector(".sec-head h1").textContent + (chap ? " › " + chap.querySelector("h2").firstChild.textContent : "");
      } else crumb.textContent = "Contents";
    });
  });
  function isVisible(el) { const r = el.getBoundingClientRect(), t = document.getElementById("toc").getBoundingClientRect(); return r.top >= t.top && r.bottom <= t.bottom; }

  // ------------------------------------------------------------------ search
  const index = [];
  $$(".chapter").forEach((ch) => {
    const sec = ch.closest(".section");
    index.push({ id: ch.id, title: ch.querySelector("h2").firstChild.textContent, where: sec.querySelector(".sec-head h1").textContent, text: ch.textContent.replace(/\s+/g, " ") });
  });
  $$(".gterm").forEach((g) => index.push({ id: g.id, title: g.querySelector(".gt b").textContent, where: "Glossary", text: g.textContent.replace("↩ Back to reading", "").replace(/\s+/g, " ") }));
  const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  function search(term) {
    term = term.trim();
    if (term.length < 2) { res.hidden = true; res.innerHTML = ""; return; }
    const words = term.toLowerCase().split(/\s+/).filter(Boolean);
    const hits = [];
    for (const it of index) {
      const low = it.text.toLowerCase(), tl = it.title.toLowerCase();
      if (!words.every((w) => low.includes(w) || tl.includes(w))) continue;
      let score = words.reduce((s, w) => s + (tl.includes(w) ? 10 : 0) + Math.min(5, low.split(w).length - 1), 0);
      if (it.where === "Glossary" && tl === term.toLowerCase()) score += 50;
      const at = low.indexOf(words[0]);
      const snip = it.text.slice(Math.max(0, at - 50), at + 110);
      hits.push({ it, score, snip });
    }
    hits.sort((a, b) => b.score - a.score);
    res.hidden = false;
    const re = new RegExp("(" + words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")", "gi");
    res.innerHTML = hits.length ? hits.slice(0, 40).map((h, k) => `<a href="#${h.it.id}" class="${k ? "" : "sel"}"><b>${esc(h.it.where)} › ${esc(h.it.title)}</b>…${esc(h.snip).replace(re, "<mark>$1</mark>")}…</a>`).join("")
      : `<div class="none">No matches for “${esc(term)}”.</div>`;
  }
  function searchHit(id, term) {
    const box = byId(id);
    if (!box) return;
    history.pushState({ id }, "", "#" + id);
    openToc(box.closest(".section")?.id);
    const w = term.trim().toLowerCase().split(/\s+/)[0];
    const mark = w ? markFirst(box, w) : null;
    if (mark) { mark.scrollIntoView({ block: "center" }); setTimeout(() => unmark(mark), 6000); }
    else show(box);
  }
  function markFirst(root, w) {
    const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, { acceptNode: (n) => n.parentElement.closest("script,style,.back") ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT });
    for (let n = walk.nextNode(); n; n = walk.nextNode()) {
      const i = n.data.toLowerCase().indexOf(w);
      if (i < 0) continue;
      const r = document.createRange();
      r.setStart(n, i); r.setEnd(n, i + w.length);
      const m = document.createElement("mark");
      m.className = "hit";
      r.surroundContents(m);
      return m;
    }
    return null;
  }
  function unmark(m) { if (m.parentNode) { m.replaceWith(document.createTextNode(m.textContent)); } }
  q.addEventListener("input", () => search(q.value));
  q.addEventListener("keydown", (e) => {
    const items = $$("#res a");
    let k = items.findIndex((a) => a.classList.contains("sel"));
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!items.length) return;
      items[k]?.classList.remove("sel");
      k = (k + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length;
      items[k].classList.add("sel");
      items[k].scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter" && items[k]) { e.preventDefault(); items[k].click(); }
    else if (e.key === "Escape") { q.value = ""; search(""); }
  });
  const embedded = window.parent !== window;
  document.addEventListener("keydown", (e) => {
    if (e.key === "/" && document.activeElement !== q) { e.preventDefault(); q.focus(); q.select(); return; }
    if (e.key === "Escape") {
      if (!document.getElementById("lightbox").hidden) { closeLb(); return; }
      if (document.activeElement === q && q.value) return;          // the search box clears itself first
      if (embedded) window.parent.postMessage({ manualClose: true }, "*");   // inside the game: Esc closes the manual
    }
    if (e.key === "F1" && embedded) { e.preventDefault(); }
  });

  // ------------------------------------------------------------------ picture zoom
  const lb = document.getElementById("lightbox");
  function lightbox(img) { lb.querySelector("img").src = img.src; lb.querySelector(".lb-cap").textContent = img.alt; lb.hidden = false; }
  function closeLb() { lb.hidden = true; }
  lb.addEventListener("click", closeLb);

  // ------------------------------------------------------------------ start
  updBack();
  const start = location.hash.slice(1);
  if (start && start !== "top") { const el = byId(start); if (el) requestAnimationFrame(() => show(el)); }
  main.dispatchEvent(new Event("scroll"));
  // the game can ask for a place without reloading: iframe.contentWindow.postMessage({ manualGoto: "soc-search" }, "*")
  window.addEventListener("message", (e) => { if (e.data && e.data.manualGoto) { const el = byId(e.data.manualGoto); if (el) { remember(null); history.replaceState(null, "", "#" + e.data.manualGoto); show(el); } } });
  window.SSManual = { go, ids: () => $$("[id]").map((e) => e.id), depth: () => stack.length };
})();
