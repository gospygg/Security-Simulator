"""Clicks through the manual the way a reader would and checks every jump lands where it should.
Run with the app running:  python tools/manual/linktest.py
Checks, both opened from disk (file://) and inside the game:
  - every contents link and every link in the text lands with its target at the top of the reading pane
  - every glossary link opens its entry, and "Back to reading" returns to the exact link you clicked
  - "Back to where you were" returns after cross-references
  - search finds and highlights a word; pictures open full size
  - the game's Help button (and F1) opens the right chapter from every screen; the Manual button opens the contents
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(os.path.dirname(HERE))
FILE_URL = "file://" + os.path.join(APP, "Manual", "index.html")
BASE = "http://127.0.0.1:8766"
FAILS = []



def clear_dialog(page):
    # A dialog (e.g. the IR day briefing) covers the top bar; F1 still works, but the test clicks the button.
    page.evaluate("(() => { const m = document.querySelector('#modal'); if (m) m.classList.add('hidden'); })()")

def fail(msg):
    FAILS.append(msg)
    print("  FAIL", msg)


IN_VIEW = """(id) => { const m = document.getElementById('main'), el = document.getElementById(id); if (!el) return 'missing';
  const t = el.getBoundingClientRect().top - m.getBoundingClientRect().top; return t; }"""
VISIBLE = """(id) => { const m = document.getElementById('main'), el = document.getElementById(id); if (!el) return false;
  const r = el.getBoundingClientRect(), mr = m.getBoundingClientRect(); return r.top >= mr.top + 40 && r.bottom <= mr.bottom; }"""


def check_target(frame, target, what):
    top = frame.evaluate(IN_VIEW, target)
    if top == "missing":
        fail(f"{what}: #{target} doesn't exist")
        return False
    if not (-6 <= top <= 160):
        fail(f"{what}: #{target} is not at the top after the jump (top={top:.0f}px)")
        return False
    return True


def manual_tests(page, label, deep=True):
    frame = page
    frame.wait_for_selector("#doc .chapter")
    # 1) every contents link
    toc = frame.eval_on_selector_all("#toc a", "els => els.map(a => a.getAttribute('href').slice(1))")
    for t in toc:
        frame.evaluate("(t) => { const a = document.querySelector(`#toc a[href='#${t}']`); a.closest('.tsec').classList.add('open'); }", t)
        frame.click(f"#toc a[href='#{t}']")
        frame.wait_for_timeout(60)
        check_target(frame, t, f"[{label}] contents link")
        if frame.evaluate("location.hash") != "#" + t:
            fail(f"[{label}] contents link #{t}: address bar didn't update")
    # 2) every link inside the text, with the way back
    links = frame.eval_on_selector_all("#doc a.xref[id], #doc a.gl[id]", "els => els.map(a => [a.id, a.getAttribute('href').slice(1), a.classList.contains('gl')])")
    if not deep:
        links = links[:25] + [l for l in links if l[2]][:15]
    n_gl = n_x = 0
    for lid, target, is_gl in links:
        frame.evaluate("(id) => document.getElementById(id).scrollIntoView({block:'center'})", lid)
        frame.wait_for_timeout(30)
        frame.click(f"#{lid}")
        frame.wait_for_timeout(60)
        if is_gl:
            if not frame.evaluate(VISIBLE, target):
                fail(f"[{label}] glossary link {lid} -> #{target}: entry not visible")
                continue
            frame.click(f"#{target} .back")
            frame.wait_for_timeout(80)
            if not frame.evaluate(VISIBLE, lid):
                fail(f"[{label}] Back to reading from #{target} didn't return to link {lid}")
            n_gl += 1
        else:
            if not check_target(frame, target, f"[{label}] link {lid}"):
                continue
            if not frame.is_visible("#back"):
                fail(f"[{label}] after link {lid}: 'Back to where you were' isn't showing")
                continue
            frame.click("#back")
            frame.wait_for_timeout(80)
            if not frame.evaluate(VISIBLE, lid):
                fail(f"[{label}] 'Back to where you were' didn't return to link {lid}")
            n_x += 1
    # 3) a chain of jumps unwinds in order
    frame.reload()                         # start the chain check with an empty back history (it keeps the last 60 jumps)
    frame.wait_for_selector("#doc .chapter")
    chain = frame.eval_on_selector_all("#doc a.xref[id]", "els => els.slice(0, 3).map(a => a.id)")
    depth0 = frame.evaluate("SSManual.depth()")
    if len(chain) == 3:
        for lid in chain:
            frame.evaluate("(id) => document.getElementById(id).scrollIntoView({block:'center'})", lid)
            frame.click(f"#{lid}")
            frame.wait_for_timeout(60)
        for lid in reversed(chain):
            frame.click("#back")
            frame.wait_for_timeout(80)
            if not frame.evaluate(VISIBLE, lid):
                fail(f"[{label}] back-chain didn't return to {lid}")
        if frame.evaluate("SSManual.depth()") != depth0:
            fail(f"[{label}] back history didn't unwind to where it started")
    # 4) search
    frame.fill("#q", "ollama")
    frame.wait_for_timeout(150)
    if not frame.is_visible("#res a"):
        fail(f"[{label}] search for 'ollama' found nothing")
    else:
        frame.press("#q", "Enter")
        frame.wait_for_timeout(200)
        if not frame.evaluate("() => { const m = document.querySelector('mark.hit'); if (!m) return false; const r = m.getBoundingClientRect(); return r.top > 0 && r.bottom < innerHeight; }"):
            fail(f"[{label}] search result didn't scroll to a highlighted match")
    frame.fill("#q", "zzqqxx")
    frame.wait_for_timeout(100)
    if "No matches" not in frame.inner_text("#res"):
        fail(f"[{label}] search with no matches should say so")
    frame.fill("#q", "")
    # 5) picture zoom
    if frame.query_selector(".fig img"):
        frame.evaluate("() => document.querySelector('.fig img').scrollIntoView({block:'center'})")
        frame.click(".fig img")
        frame.wait_for_timeout(100)
        if not frame.is_visible("#lightbox"):
            fail(f"[{label}] clicking a picture didn't open it full size")
        frame.keyboard.press("Escape")
        frame.wait_for_timeout(100)
        if frame.is_visible("#lightbox"):
            fail(f"[{label}] Esc didn't close the full-size picture")
    # 6) every picture loaded
    broken = frame.eval_on_selector_all(".fig img", "els => els.filter(i => { i.loading = 'eager'; return false; }).length")
    frame.evaluate("() => Promise.all([...document.querySelectorAll('.fig img')].map(i => { i.loading='eager'; return i.complete ? 1 : new Promise(r => { i.onload = i.onerror = r; }); }))")
    bad = frame.eval_on_selector_all(".fig img", "els => els.filter(i => !i.naturalWidth).map(i => i.getAttribute('src'))")
    for b in bad:
        fail(f"[{label}] picture {b} didn't load")
    del broken
    print(f"  [{label}] {len(toc)} contents links, {n_x} cross-references, {n_gl} glossary links checked")


def game_tests(page):
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(BASE + "/")
    page.wait_for_selector("#modetabs .mtab")
    page.wait_for_timeout(400)
    anchors = set(page.evaluate("fetch('/manual/anchors.json').then(r => r.json()).then(j => j.anchors)"))

    def frame_check(expect, what):
        page.wait_for_selector("#manual-ov:not([hidden])")
        fr = page.frame_locator("#mo-frame")
        fr.locator("#doc .chapter").first.wait_for()
        page.wait_for_timeout(500)
        f = page.frames[1] if len(page.frames) > 1 else None
        f = next((x for x in page.frames if x.url.startswith(BASE + "/manual/")), None)
        if not f:
            fail(f"[game] {what}: manual didn't load in the Help window")
            return
        if expect == "top":
            top = f.evaluate("document.getElementById('main').scrollTop")
            if top > 5:
                fail(f"[game] {what}: Manual button should open at the contents (scrollTop={top})")
        else:
            t = f.evaluate(IN_VIEW, expect)
            if t == "missing" or not (-6 <= t <= 160):
                fail(f"[game] {what}: expected #{expect} at the top, got {t}")
        title = page.inner_text("#mo-where")
        if expect != "top" and not title.strip("› ").strip():
            fail(f"[game] {what}: the Help window's title is empty")

    screens = [("home", lambda: page.click("#brand"), "gs-home"), ("stats", lambda: page.click("#tb-stats"), "gs-stats"),
               ("settings", lambda: page.click("#tb-settings"), "gs-settings")]
    modes = page.eval_on_selector_all("#modetabs .mtab.ready", "els => els.map(e => e.dataset.m)")
    for m in modes:
        screens.append((m, lambda m=m: page.click(f"#modetabs .mtab[data-m={m}]"), None))
    for name, open_screen, expect in screens:
        open_screen()
        page.wait_for_timeout(900)
        want = page.evaluate("document.body.dataset.help")
        exp = expect or (want if want in anchors else (want.split("-")[0] if want.split("-")[0] in anchors else "gs"))
        clear_dialog(page)
        page.click("#tb-help")
        frame_check(exp, f"Help on {name} (wants #{want})")
        page.frame_locator("#mo-frame").locator("#doc").click(position={"x": 5, "y": 5})
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        if page.is_visible("#manual-ov"):
            fail(f"[game] Esc didn't close the manual on {name}")
            page.click("#mo-close")
        page.keyboard.press("F1")
        frame_check(exp, f"F1 on {name}")
        page.click("#mo-close")
        page.wait_for_timeout(150)
    # every page of every documented mode: Help must open that page's own chapter, not a fallback
    import importlib.util, os as _os
    spec = importlib.util.spec_from_file_location("mc", _os.path.join(APP, "core", "manualcheck.py"))
    mc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mc)
    n_pages = 0
    call = lambda mode, action, body=None: page.evaluate(
        "([m, a, b]) => import('/static/core.js').then((c) => c.modeApi(m)(a, b))", [mode, action, body or {}])

    def check_pages(mode, only=None):
        nonlocal n_pages
        page.click(f"#modetabs .mtab[data-m={mode}]")
        page.wait_for_timeout(900)
        need_session = []
        for p in mc.nav_pages(mode):
            if only is not None and p not in only:
                continue
            dimmed = page.evaluate(f"document.querySelector('[data-p=\"{p}\"]').classList.contains('dim')")
            if dimmed:
                need_session.append(p)
            page.evaluate(f"document.querySelector('[data-p=\"{p}\"]').click()")
            page.wait_for_timeout(700)
            tabs = [None]
            for m2, path, prefix in mc.SUBTABS:
                if m2 == mode and prefix == f"{mode}-{p}":
                    tabs = [t.split("-")[-1] for t in mc.sub_tabs(path, prefix)]
            for t in tabs:
                if t == "work":
                    continue                       # needs the add-on's own session; covered by the anchor check
                if t:
                    page.evaluate(f"[...document.querySelectorAll('[data-t=\"{t}\"]')].find((b) => b.offsetParent)?.click()")
                    page.wait_for_timeout(600)
                want = page.evaluate("document.body.dataset.help")
                if not dimmed and only is None and p != "home" and want == f"{mode}-home":
                    dimmed = True                  # the page needs a mission (it sent us Home) even though its menu item isn't dimmed
                    if p not in need_session:
                        need_session.append(p)
                exp = f"{mode}-home" if dimmed else f"{mode}-{p}" + (f"-{t}" if t else "")   # no mission: the game sends you Home
                if want != exp and not want.startswith(exp + "-"):     # a deeper chapter under the page's own is fine (campaign-beat-p1)
                    fail(f"[game] {mode}-{p}: the page set Help target '{want}', expected '{exp}'")
                if want not in anchors:
                    fail(f"[game] {exp}: Help target #{want} has no chapter")
                    continue
                clear_dialog(page)
                page.click("#tb-help")
                frame_check(want, f"Help on {exp}")
                if page.is_visible("#mo-close"):
                    page.click("#mo-close", timeout=5000)
                else:
                    fail(f"[game] Help on {exp}: the Help window wasn't showing when it should have been")
                    page.keyboard.press("Escape")
                page.wait_for_timeout(120)
                n_pages += 1
        return need_session

    for mode in mc.DOCUMENTED:
        need = check_pages(mode)
        if not need:
            continue
        # pages that need a mission running: start story mission 1-1, check them, then leave -
        # but only if nothing was running, so a real mission in progress is never thrown away
        if (call(mode, "hub").get("session")):
            print(f"  [game] {mode}: a mission is in progress - skipped re-checking {need} with a mission running")
            continue
        how = {"forensics": ("start", {"kind": "story", "id": "1-1"}), "ir": ("start", {"kind": "story", "id": "1"}),   # modes that start differently
               "campaign": ("start", {"beat": "p1"})}
        act, body = how.get(mode, ("story_start", {"id": "1-1"}))
        call(mode, act, body)
        page.click("#brand")
        page.wait_for_timeout(300)
        check_pages(mode, set(need))
        call(mode, "leave")
    print(f"  [game] Help checked on {n_pages} pages of documented modes")
    page.click("#tb-manual")
    frame_check("top", "Manual button")
    page.click("#mo-close")
    if errs:
        fail(f"[game] page errors: {errs[:2]}")
    print(f"  [game] Help, F1 and Esc checked on {len(screens)} screens")


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        for label, url, deep in (("file", FILE_URL, True), ("server", BASE + "/manual/index.html", False)):
            pg = br.new_page(viewport={"width": 1400, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(url)
            manual_tests(pg, label, deep)
            if errs:
                fail(f"[{label}] page errors: {errs[:2]}")
            pg.close()
        pg = br.new_page(viewport={"width": 1600, "height": 940})
        game_tests(pg)
        br.close()
    print("LINK TEST " + ("PASSED" if not FAILS else f"FAILED ({len(FAILS)})"))
    return len(FAILS)


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
