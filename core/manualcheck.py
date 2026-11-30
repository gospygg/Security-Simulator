"""Self-test for the manual (Manual/index.html): every internal link, glossary link, picture and in-game Help target
must point at something that exists. Standard library only."""
import json
import os
import re

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = os.path.join(APP, "Manual")
# Modes whose manual section is written. For these, every page in the mode's navigation must have its own chapter
# (anchor "<mode>-<page>") so the ❓ Help button lands on the right place. Add a mode here when its section is written.
DOCUMENTED = ["campaign", "soc", "script", "academy", "appsec", "helpdesk", "vuln", "forensics", "ir", "examprep"]


def sub_tabs(path, prefix):
    """Add-on pages with their own tab bar (e.g. Packet Lab): '<prefix>-<tab>' for each tab id in its `tabs` list."""
    full = os.path.join(APP, path)
    if not os.path.exists(full):
        return []
    m = re.search(r"const (?:tabs|TABS) = \[(.*?)\];", open(full, encoding="utf-8").read(), re.S)
    return [f"{prefix}-{t}" for t in re.findall(r'\["([a-z_]+)",\s*"', m.group(1))] if m else []


# Add-ons inside a mode page that set their own Help target per tab: (mode, js file, anchor prefix)
SUBTABS = [("soc", "static/soc/pk.js", "soc-pk"), ("soc", "static/soc/th.js", "soc-th"), ("appsec", "static/appsec/proxy.js", "appsec-proxy")]


def nav_pages(mode):
    """Page ids from a mode's NAV list in static/<mode>/app.js."""
    path = os.path.join(APP, "static", mode, "app.js")
    if not os.path.exists(path):
        return []
    src = open(path, encoding="utf-8").read()
    m = re.search(r"const NAV = \[(.*?)\];", src, re.S)
    if not m:
        return []
    return re.findall(r'\["([a-z_]+)",\s*"[^"]*",\s*"[^"]*"\]', m.group(1))


def run():
    fails = []
    idx = os.path.join(MAN, "index.html")
    if not os.path.exists(idx):
        print("  FAIL Manual/index.html is missing")
        return 1
    page = re.sub(r"<script>.*?</script>", "", open(idx, encoding="utf-8").read(), flags=re.S)
    ids = set(re.findall(r'\sid="([^"]+)"', page))
    for href in sorted(set(re.findall(r'href="#([^"]*)"', page))):
        if href and href not in ids:
            fails.append(f"link to #{href} goes nowhere")
    for src in sorted(set(re.findall(r'(?:src|href)="(img/[^"]+)"', page))):
        if not os.path.exists(os.path.join(MAN, src)):
            fails.append(f"picture {src} is missing")
    try:
        anchors = set(json.load(open(os.path.join(MAN, "anchors.json"), encoding="utf-8"))["anchors"])
    except (OSError, ValueError, KeyError):
        anchors = set()
        fails.append("anchors.json is missing or unreadable")
    if anchors - ids:
        fails.append(f"anchors.json lists ids the page doesn't have: {sorted(anchors - ids)[:5]}")
    # in-game Help targets: the shell's fixed screens, and every page of every documented mode
    for a in ["gs", "gs-home", "gs-stats", "gs-settings"]:
        if a not in ids:
            fails.append(f"Help target #{a} is missing")
    for mode in DOCUMENTED:
        if mode not in ids:
            fails.append(f"section #{mode} is missing")
        for p in nav_pages(mode):
            if f"{mode}-{p}" not in ids:
                fails.append(f"Help target #{mode}-{p} (the {p} page) has no chapter")
    for mode, path, prefix in SUBTABS:
        if mode in DOCUMENTED:
            for a in sub_tabs(path, prefix):
                if a not in ids:
                    fails.append(f"Help target #{a} (a tab inside {prefix}) has no heading")
    # glossary: every term link goes to a term, every term has a Back to reading button
    terms = re.findall(r'<div class="gterm" id="(g-[^"]+)">(.*?)</div>', page)
    if not terms:
        fails.append("glossary is empty")
    if page.count('class="back" data-back') < len(terms):
        fails.append("a glossary entry is missing its Back to reading button")
    for f in fails[:15]:
        print("  FAIL", f)
    n_links = len(re.findall(r'href="#', page))
    n_pics = len(set(re.findall(r'src="(img/[^"]+)"', page)))
    print(f"  Manual: {len(ids)} anchors, {n_links} links, {n_pics} pictures, {len(terms)} glossary terms - "
          + ("OK" if not fails else f"{len(fails)} FAIL"))
    return len(fails)
