"""Builds the Security Simulator manual: tools/manual/content/*.md  ->  Manual/index.html (+ Manual/img/).

One source, used two ways: open Manual/index.html in any browser, or read it inside the game (📖 Manual / ❓ Help).

Source format (a small Markdown dialect):
  # Section title {#id}            one per file (sections are the game's parts)
  ## Chapter title {#id}           chapters
  ### Heading {#id}                sub-headings (#### too); ids are optional below chapters
  paragraphs, - lists, 1. lists, | tables |, ```code```, `code`, **bold**, *italic*
  [text](#anchor)  [text](https://...)  [[Glossary term]]  [[Glossary term|shown text]]
  > [!tip] / > [!note] / > [!warn] callouts
  ::: figure <id>          a screenshot with numbered markers (made by shots.py)
  shot: <recipe>           ... how shots.py gets to that screen
  caption: <text>
  1 | <css selector> | <what it is>
  :::
The glossary is content/zz-glossary.md:  ### Term   then optional "aliases: a, b" and "case: yes" lines, then the definition.
The first time a glossary term appears in each chapter it links to its entry; every entry has "Back to reading".

Run:  python tools/manual/build.py          (fails loudly on any broken link, anchor, figure or glossary reference)
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(os.path.dirname(HERE))
CONTENT = os.path.join(HERE, "content")
OUT = os.path.join(APP, "Manual")
IMG = os.path.join(OUT, "img")


class BuildError(Exception):
    pass


def slug(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s or "x"


# ------------------------------------------------------------------------------------------------ glossary
def load_glossary():
    path = os.path.join(CONTENT, "zz-glossary.md")
    terms, cur = [], None
    for line in open(path, encoding="utf-8").read().splitlines():
        m = re.match(r"^###\s+(.+?)\s*$", line)
        if m:
            cur = {"term": m.group(1), "id": "g-" + slug(m.group(1)), "aliases": [], "case": False, "body": []}
            terms.append(cur)
            continue
        if cur is None:
            continue
        m = re.match(r"^aliases:\s*(.+)$", line)
        if m and not cur["body"]:
            cur["aliases"] = [a.strip() for a in m.group(1).split(",") if a.strip()]
            continue
        m = re.match(r"^case:\s*yes\s*$", line)
        if m and not cur["body"]:
            cur["case"] = True
            continue
        cur["body"].append(line)
    ids = {}
    for t in terms:
        if t["id"] in ids:
            raise BuildError(f"glossary: duplicate term {t['term']}")
        ids[t["id"]] = t
        t["body"] = "\n".join(t["body"]).strip()
        if not t["body"]:
            raise BuildError(f"glossary: '{t['term']}' has no definition")
    return terms


def term_lookup(terms):
    by = {}
    for t in terms:
        for name in [t["term"]] + t["aliases"]:
            by[name.lower()] = t
    return by


def term_regex(terms):
    """One regex over every term and alias, longest first. Acronyms / case:yes terms match case-sensitively."""
    pats = []
    names = sorted({(n, t["id"], t["case"] or (n.isupper() and len(n) <= 6)) for t in terms for n in [t["term"]] + t["aliases"]}, key=lambda x: -len(x[0]))
    for n, tid, cs in names:
        p = re.escape(html.escape(n, quote=False)).replace(r"\ ", r"[\s-]+")   # text is HTML-escaped: ATT&CK is ATT&amp;CK
        pats.append((p, tid, cs))
    return pats


# ------------------------------------------------------------------------------------------------ inline rendering
class Ctx:
    def __init__(self, terms):
        self.terms = terms
        self.lookup = term_lookup(terms)
        self.pats = term_regex(terms)
        self.linked = set()          # glossary terms already linked in the current chapter
        self.anchors = {}            # id -> where
        self.refs = []               # (target, where)
        self.n = 0                   # unique ids for links (for "back to reading")
        self.where = ""
        self.self_term = None        # inside a glossary entry: don't link the term to itself
        self.autolink = True

    def uid(self, prefix="r"):
        self.n += 1
        return f"{prefix}{self.n}"


def autolink(text, ctx):
    """text is already HTML-escaped plain text. Link the first unseen glossary term occurrences."""
    if not ctx.autolink:
        return text
    out, pos = [], 0
    # find all candidate matches, earliest first, longest at a position
    cands = []
    for p, tid, cs in ctx.pats:
        if tid in ctx.linked or tid == ctx.self_term:
            continue
        for m in re.finditer(r"(?<![\w-])" + p + r"(?![\w-])", text, 0 if cs else re.I):
            cands.append((m.start(), -(m.end() - m.start()), m.end(), tid))
            break
    cands.sort()
    taken_end = 0
    for start, _neg, end, tid in cands:
        if start < taken_end or tid in ctx.linked:
            continue
        rid = ctx.uid("gl")
        out.append(text[pos:start])
        out.append(f'<a class="gl" id="{rid}" href="#{tid}" title="Glossary">{text[start:end]}</a>')
        ctx.refs.append((tid, ctx.where))
        ctx.linked.add(tid)
        pos = taken_end = end
    out.append(text[pos:])
    return "".join(out)


def inline(s, ctx, link_terms=True):
    """Markdown inline -> HTML. Code spans and links are protected from glossary linking."""
    tokens = []

    def protect(htm):
        tokens.append(htm)
        return f"\x00{len(tokens) - 1}\x00"

    s = re.sub(r"`([^`]+)`", lambda m: protect(f"<code>{html.escape(m.group(1))}</code>"), s)

    def glink(m):
        name, shown = m.group(1), m.group(2) or m.group(1)
        t = ctx.lookup.get(name.lower())
        if not t:
            raise BuildError(f"{ctx.where}: [[{name}]] is not in the glossary")
        ctx.refs.append((t["id"], ctx.where))
        return protect(f'<a class="gl" id="{ctx.uid("gl")}" href="#{t["id"]}" title="Glossary">{html.escape(shown)}</a>')
    s = re.sub(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", glink, s)

    def link(m):
        text, href = m.group(1), m.group(2)
        if href.startswith("#"):
            ctx.refs.append((href[1:], ctx.where))
            return protect(f'<a class="xref" id="{ctx.uid()}" href="{html.escape(href)}">{inline_basic(text)}</a>')
        if not re.match(r"^(https?://|mailto:)", href):
            raise BuildError(f"{ctx.where}: link '{href}' must be #anchor or http(s)://")
        return protect(f'<a class="ext" href="{html.escape(href)}" target="_blank" rel="noopener">{inline_basic(text)} ↗</a>')
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, s)
    s = html.escape(s, quote=False)
    if link_terms:
        parts = re.split(r"(\x00\d+\x00)", s)
        s = "".join(p if p.startswith("\x00") else autolink(p, ctx) for p in parts)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", s)
    s = re.sub(r"\x00(\d+)\x00", lambda m: tokens[int(m.group(1))], s)
    return s


def inline_basic(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return s


# ------------------------------------------------------------------------------------------------ block rendering
def parse_figure(lines, i, ctx, figs):
    m = re.match(r"^:::\s*figure\s+([\w-]+)\s*$", lines[i])
    fid = m.group(1)
    spec = {"id": fid, "shot": None, "caption": "", "marks": [], "where": ctx.where}
    i += 1
    while i < len(lines) and lines[i].strip() != ":::":
        ln = lines[i].strip()
        if ln.startswith("shot:"):
            spec["shot"] = ln[5:].strip()
        elif ln.startswith("caption:"):
            spec["caption"] = ln[8:].strip()
        elif ln.startswith("crop:"):
            spec["crop"] = ln[5:].strip()
        elif re.match(r"^\d+\s*\|", ln):
            n, sel, label = [x.strip() for x in ln.split("|", 2)]
            spec["marks"].append({"n": int(n), "sel": sel, "label": label})
        elif ln:
            raise BuildError(f"{ctx.where}: bad line in figure {fid}: {ln}")
        i += 1
    if i >= len(lines):
        raise BuildError(f"{ctx.where}: figure {fid} has no closing :::")
    if fid in figs:
        raise BuildError(f"figure id {fid} used twice")
    figs[fid] = spec
    rel = f"img/{fid}.webp"
    if not os.path.exists(os.path.join(OUT, rel)) and not os.environ.get("MANUAL_DRAFT"):
        raise BuildError(f"{ctx.where}: picture for figure '{fid}' is missing (run shots.py)")
    if spec["shot"] is None:
        raise BuildError(f"{ctx.where}: figure {fid} needs a 'shot:' line")
    ctx.anchors["fig-" + fid] = ctx.where
    legend = "".join(f'<li><span class="num">{mk["n"]}</span>{inline(mk["label"], ctx, link_terms=False)}</li>' for mk in spec["marks"])
    out = (f'<figure class="fig" id="fig-{fid}"><a class="zoom" href="{rel}" target="_blank" title="Open full size"><img src="{rel}" alt="{html.escape(spec["caption"])}" loading="lazy"></a>'
           f'<figcaption>{inline(spec["caption"], ctx, link_terms=False)}</figcaption>{f"<ol class=legend>{legend}</ol>" if legend else ""}</figure>')
    return out, i + 1


def render_blocks(lines, ctx, figs):
    out, i = [], 0
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if not s:
            i += 1
            continue
        if s.startswith(":::"):
            h, i = parse_figure(lines, i, ctx, figs)
            out.append(h)
            continue
        if s.startswith("```"):
            j = i + 1
            buf = []
            while j < len(lines) and not lines[j].strip().startswith("```"):
                buf.append(lines[j])
                j += 1
            out.append(f"<pre><code>{html.escape(chr(10).join(buf))}</code></pre>")
            i = j + 1
            continue
        m = re.match(r"^(#{3,4})\s+(.+?)(?:\s+\{#([\w-]+)\})?\s*$", s)
        if m:
            lvl = len(m.group(1))
            hid = m.group(3) or None
            title = m.group(2)
            if hid:
                if hid in ctx.anchors:
                    raise BuildError(f"duplicate anchor #{hid}")
                ctx.anchors[hid] = ctx.where
            out.append(f'<h{lvl}{f" id={chr(34)}{hid}{chr(34)}" if hid else ""}>{inline(title, ctx, link_terms=False)}'
                       f'{f"<a class=perma href=#{hid} title=Link to this>§</a>" if hid else ""}</h{lvl}>')
            i += 1
            continue
        if s.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip()[1:].strip())
                i += 1
            kind = "note"
            mm = re.match(r"^\[!(tip|note|warn)\]\s*(.*)$", buf[0])
            if mm:
                kind = mm.group(1)
                buf[0] = mm.group(2)
            label = {"tip": "💡 Tip", "note": "ℹ️ Note", "warn": "⚠️ Watch out"}[kind]
            out.append(f'<div class="callout {kind}"><b class="cl">{label}</b>{"".join(f"<p>{inline(b, ctx)}</p>" for b in buf if b)}</div>')
            continue
        if s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not all(re.match(r"^:?-+:?$", c) for c in r)]
            out.append('<div class="tw"><table><thead><tr>' + "".join(f"<th>{inline(c, ctx, link_terms=False)}</th>" for c in head) + "</tr></thead><tbody>" +
                       "".join("<tr>" + "".join(f"<td>{inline(c, ctx)}</td>" for c in r) + "</tr>" for r in body) + "</tbody></table></div>")
            continue
        if re.match(r"^(- |\d+\. )", s):
            ordered = bool(re.match(r"^\d+\. ", s))
            items = []
            while i < len(lines) and (re.match(r"^\s*(- |\d+\. )", lines[i]) or (lines[i].startswith("  ") and lines[i].strip() and items)):
                L = lines[i]
                if re.match(r"^(- |\d+\. )", L.strip()) and not L.startswith("   "):
                    items.append([re.sub(r"^(- |\d+\. )", "", L.strip())])
                else:
                    items[-1].append(L.strip())
                i += 1
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{render_li(it, ctx)}</li>" for it in items) + f"</{tag}>")
            continue
        buf = [s]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{3,4} |```|>|\||- |\d+\. |:::)", lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        out.append(f"<p>{inline(' '.join(buf), ctx)}</p>")
    return "".join(out)


def render_li(parts, ctx):
    first = inline(parts[0], ctx)
    subs = [p for p in parts[1:]]
    if subs and all(re.match(r"^(- |\d+\. )", p) for p in subs):
        strip = re.compile(r"^(- |\d+\. )")
        return first + "<ul>" + "".join("<li>" + inline(strip.sub("", p), ctx) + "</li>" for p in subs) + "</ul>"
    return inline(" ".join(parts), ctx)


# ------------------------------------------------------------------------------------------------ document
def load_sections():
    files = sorted(f for f in os.listdir(CONTENT) if f.endswith(".md") and f != "zz-glossary.md")
    secs = []
    for f in files:
        txt = open(os.path.join(CONTENT, f), encoding="utf-8").read()
        lines = txt.splitlines()
        m = re.match(r"^#\s+(.+?)\s+\{#([\w-]+)\}\s*$", lines[0])
        if not m:
            raise BuildError(f"{f}: first line must be '# Section title {{#id}}'")
        sec = {"title": m.group(1), "id": m.group(2), "file": f, "intro": [], "chapters": []}
        cur = None
        for ln in lines[1:]:
            mm = re.match(r"^##\s+(.+?)\s+\{#([\w-]+)\}\s*$", ln)
            if mm:
                cur = {"title": mm.group(1), "id": mm.group(2), "lines": []}
                sec["chapters"].append(cur)
            elif ln.startswith("## "):
                raise BuildError(f"{f}: chapter heading needs an id: {ln}")
            else:
                (cur["lines"] if cur else sec["intro"]).append(ln)
        secs.append(sec)
    return secs


def build(check_only=False):
    terms = load_glossary()
    secs = load_sections()
    ctx = Ctx(terms)
    figs = {}
    body = []
    toc = []
    flat = []               # (section, chapter) in reading order for prev/next
    for sec in secs:
        if sec["id"] in ctx.anchors:
            raise BuildError(f"duplicate anchor #{sec['id']}")
        ctx.anchors[sec["id"]] = sec["file"]
        for ch in sec["chapters"]:
            flat.append((sec, ch))
    for k, sec in enumerate(secs):
        ctx.where = sec["file"]
        ctx.linked = set()
        intro = render_blocks(sec["intro"], ctx, figs)
        chs = []
        for ch in sec["chapters"]:
            if ch["id"] in ctx.anchors:
                raise BuildError(f"duplicate anchor #{ch['id']}")
            ctx.anchors[ch["id"]] = sec["file"]
            ctx.where = f"{sec['file']} › {ch['title']}"
            ctx.linked = set()
            inner = render_blocks(ch["lines"], ctx, figs)
            idx = flat.index((sec, ch))
            prev = flat[idx - 1] if idx else None
            nxt = flat[idx + 1] if idx + 1 < len(flat) else None
            nav = ('<div class="chnav">' + (f'<a class="xref" id="{ctx.uid()}" href="#{prev[1]["id"]}">◀ {html.escape(prev[1]["title"])}</a>' if prev else "<span></span>") +
                   f'<a class="xref" id="{ctx.uid()}" href="#{sec["id"]}">▲ {html.escape(sec["title"])}</a>' +
                   (f'<a class="xref" id="{ctx.uid()}" href="#{nxt[1]["id"]}">{html.escape(nxt[1]["title"])} ▶</a>' if nxt else "<span></span>") + "</div>")
            for target in ([prev[1]["id"]] if prev else []) + [sec["id"]] + ([nxt[1]["id"]] if nxt else []):
                ctx.refs.append((target, ctx.where))
            chs.append(f'<section class="chapter" id="{ch["id"]}" data-sec="{sec["id"]}"><h2>{inline_basic(ch["title"])}<a class="perma" href="#{ch["id"]}" title="Link to this">§</a></h2>'
                       f'{inner}{nav}</section>')
        chlist = "".join(f'<li><a class="xref" id="{ctx.uid()}" href="#{ch["id"]}">{html.escape(ch["title"])}</a></li>' for ch in sec["chapters"])
        for ch in sec["chapters"]:
            ctx.refs.append((ch["id"], sec["file"]))
        body.append(f'<section class="section" id="{sec["id"]}"><div class="sec-head"><div class="sec-no">Section {k + 1}</div><h1>{html.escape(sec["title"])}</h1></div>'
                    f'{intro}<div class="inthis"><b>In this section</b><ol>{chlist}</ol></div>{"".join(chs)}</section>')
        toc.append({"id": sec["id"], "title": sec["title"], "n": k + 1, "chapters": [{"id": c["id"], "title": c["title"]} for c in sec["chapters"]]})
    # glossary
    ctx.where = "glossary"
    letters = {}
    for t in sorted(terms, key=lambda t: t["term"].lower()):
        letters.setdefault(t["term"][0].upper() if t["term"][0].isalpha() else "#", []).append(t)
    gl = []
    for L in sorted(letters):
        items = []
        for t in letters[L]:
            ctx.anchors[t["id"]] = "glossary"
            ctx.self_term = t["id"]
            ctx.autolink = False
            ctx.linked = set()
            d = render_blocks(t["body"].splitlines(), ctx, figs)
            ctx.autolink = True
            al = f'<div class="aka">Also: {", ".join(html.escape(a) for a in t["aliases"])}</div>' if t["aliases"] else ""
            items.append(f'<div class="gterm" id="{t["id"]}"><div class="gt"><b>{html.escape(t["term"])}</b>'
                         f'<button class="back" data-back title="Return to the place you came from">↩ Back to reading</button></div>{al}{d}</div>')
        gl.append(f'<div class="gletter" id="gl-{L}"><h3>{L}</h3>{"".join(items)}</div>')
    ctx.self_term = None
    letters_bar = "".join(f'<a class="xref" id="{ctx.uid()}" href="#gl-{L}">{L}</a>' for L in sorted(letters))
    for L in letters:
        ctx.anchors[f"gl-{L}"] = "glossary"
        ctx.refs.append((f"gl-{L}", "glossary"))
    body.append(f'<section class="section glossary" id="glossary"><div class="sec-head"><div class="sec-no">Back matter</div><h1>Glossary</h1></div>'
                f'<p class="muted">{len(terms)} terms. Underlined words throughout the manual link here; use <b>↩ Back to reading</b> to return to where you were.</p>'
                f'<div class="letters">{letters_bar}</div>{"".join(gl)}</section>')
    ctx.anchors["glossary"] = "glossary"
    toc.append({"id": "glossary", "title": "Glossary", "n": None, "chapters": []})
    # --- validation: every #reference resolves
    missing = sorted({(t, w) for t, w in ctx.refs if t not in ctx.anchors})
    if missing:
        raise BuildError("broken links:\n" + "\n".join(f"  #{t}  (in {w})" for t, w in missing))
    unused = [t["term"] for t in terms if not any(r == t["id"] for r, _w in ctx.refs)]
    anchors = sorted(ctx.anchors)
    if check_only:
        return {"anchors": anchors, "figs": figs, "unused_terms": unused}
    parts = []
    for s_ in toc:
        num = f"{s_['n']}. " if s_["n"] else ""
        chs = "".join(f'<li><a class="tc" href="#{c["id"]}">{html.escape(c["title"])}</a></li>' for c in s_["chapters"])
        parts.append(f'<li class="tsec"><a class="ts" href="#{s_["id"]}">{num}{html.escape(s_["title"])}</a>' + (f"<ol>{chs}</ol>" if chs else "") + "</li>")
    toc_html = "".join(parts)
    tpl = open(os.path.join(HERE, "viewer.html"), encoding="utf-8").read()
    page = (tpl.replace("{{TOC}}", toc_html).replace("{{BODY}}", "".join(body))
            .replace("{{CSS}}", open(os.path.join(HERE, "viewer.css"), encoding="utf-8").read())
            .replace("{{JS}}", open(os.path.join(HERE, "viewer.js"), encoding="utf-8").read()))
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    with open(os.path.join(OUT, "anchors.json"), "w", encoding="utf-8") as fh:
        json.dump({"anchors": anchors}, fh)
    with open(os.path.join(HERE, "figures.json"), "w", encoding="utf-8") as fh:
        json.dump(figs, fh, indent=1)
    return {"anchors": anchors, "figs": figs, "unused_terms": unused, "terms": len(terms), "sections": len(secs),
            "chapters": sum(len(s["chapters"]) for s in secs)}


def figure_specs():
    """For shots.py: every figure block in the content, without needing the pictures to exist yet."""
    specs = {}
    for f in sorted(os.listdir(CONTENT)):
        if not f.endswith(".md"):
            continue
        lines = open(os.path.join(CONTENT, f), encoding="utf-8").read().splitlines()
        for i, ln in enumerate(lines):
            m = re.match(r"^:::\s*figure\s+([\w-]+)\s*$", ln.strip())
            if not m:
                continue
            spec = {"id": m.group(1), "shot": None, "marks": [], "file": f}
            j = i + 1
            while j < len(lines) and lines[j].strip() != ":::":
                s = lines[j].strip()
                if s.startswith("shot:"):
                    spec["shot"] = s[5:].strip()
                elif s.startswith("crop:"):
                    spec["crop"] = s[5:].strip()
                elif re.match(r"^\d+\s*\|", s):
                    n, sel, label = [x.strip() for x in s.split("|", 2)]
                    spec["marks"].append({"n": int(n), "sel": sel, "label": label})
                j += 1
            specs[spec["id"]] = spec
    return specs


if __name__ == "__main__":
    try:
        r = build()
    except BuildError as e:
        print("MANUAL BUILD FAILED:", e)
        sys.exit(1)
    print(f"Manual built: {r['sections']} sections, {r['chapters']} chapters, {len(r['figs'])} pictures, {r['terms']} glossary terms, {len(r['anchors'])} anchors")
    if r["unused_terms"]:
        print("  glossary terms never referenced:", ", ".join(r["unused_terms"]))
