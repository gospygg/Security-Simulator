"""The offline guide: answers when no AI model is installed (or the model fails). Pure Python, no model, instant.

It can't truly understand language, so it works from patterns: it reads the mode's screen description to say where you are and what the
mission needs, steps through the private answer key one step at a time (without handing over answers), explains terms from the glossary
and manual, follows "it / that / next" from the last thing it talked about, and runs the library commands (save, add, find, read, list).
"""
import re
import time

from core import kb, library, store

_STATE = {}          # per mode: {"topic", "step", "steps_for", "last"}

# ------------------------------------------------------------------ reading the mode's context text
_PRIVATE = re.compile(r"for you only|don't reveal|do not tell|never paste|answer key", re.I)


def _split_context(ctx):
    """(public lines, private block) from a mode's mentor_context text. The private block is the answer key (core/coachkey.py)
    plus any older-style 'for you only' notes."""
    from core.coachkey import END
    public, private, in_key = [], [], False
    for line in (ctx or "").splitlines():
        if in_key:
            private.append(line)
            in_key = line.strip() != END
            continue
        if line.startswith("Answer key (for you only"):
            in_key = True
            private.append(line)
            continue
        if _PRIVATE.search(line):
            private.append(line)
            continue
        public.append(line)
    return [l for l in public if l.strip()], "\n".join(private)


def _steps(ctx):
    """Ordered steps for the task in progress: the private answer key / step list, else the open objectives."""
    _pub, priv = _split_context(ctx)
    steps, fence = [], False
    for l in priv.splitlines():
        if l.startswith("```"):
            fence = not fence
        elif l.startswith("- ") and not fence:
            steps.append(l[2:].strip())
    m = re.search(r"steps: (.+?)\)?$", priv, re.M)
    if m:
        steps += [s.strip() for s in m.group(1).split("|") if s.strip()]
    if not steps:
        for l in (ctx or "").splitlines():
            if l.startswith("Objectives:"):
                steps += [s.strip() for s in l[11:].split(";") if s.strip()]
            elif l.startswith("Open objective:"):
                steps.append(l[15:].strip())
    return steps


def _hint(step):
    """A step from the answer key, turned into a nudge that doesn't give the answer away."""
    if " -> " in step:
        q = step.split(" -> ")[0]
        return f"Work out **{q.rstrip('?')}**. Find the evidence that answers it on your screen first, then fill it in."
    if step.startswith("Say:"):
        return "Decide what to say next to the caller. Think about policy first: what must happen before you change anything?"
    if step.startswith(("Response action:", "Account action:", "Action:")):
        kind = step.split(":")[0].lower()
        return f"Choose the next {kind}. Ask yourself what stops the attacker *now* without destroying evidence or stopping the business."
    if step.startswith("Ticket:"):
        return "Log the ticket: pick the category, priority and where it goes, and write notes someone else could act on."
    if "free text" in step:
        return "Write your summary in your own words: what happened, what you found, what you did, and what's still open."
    if "script" in step.lower():
        return "Build the script one move at a time: read the files, find the values, collect them, then print them exactly as asked. Run after each move."
    return step


def _reveal(step):
    if " -> " in step:
        q, a = step.split(" -> ", 1)
        return f"**{q}** → {a}"
    return step


# ------------------------------------------------------------------ intents
def _has(low, *words):
    return any(re.search(r"\b" + re.escape(w) + r"\b", low) for w in words)


def _topic_from(q):
    m = re.search(r"(?:what(?:'s| is| are| does)|define|meaning of|explain|tell me about|who is|what's an?|what is an?)\s+(?:an?\s+|the\s+)?(.+?)[?.!]*$", q, re.I)
    if m:
        t = re.sub(r"\b(mean|means|stand for|do|work|used for)\b.*$", "", m.group(1), flags=re.I).strip()
        return t[:80]
    return ""


def answer(mode, question, history, context, job=None):
    q = question.strip()
    low = q.lower()
    st = _STATE.setdefault(mode, {"topic": "", "step": 0, "steps_for": "", "last": ""})
    pub, _priv = _split_context(context)
    task_id = pub[0] if pub else ""
    steps = _steps(context)
    if st["steps_for"] != task_id:
        st.update(step=0, steps_for=task_id)
    no_help = bool(re.search(r"no hints|mock exam|checkpoint|timed challenge|do not help", context or "", re.I))

    # library commands -------------------------------------------------------
    r = _library(mode, q, low, history, job)
    if r:
        return _remember(st, r)

    # small talk -------------------------------------------------------------
    if re.fullmatch(r"(hi|hello|hey|yo|good (morning|afternoon|evening))[!. ]*", low):
        return _remember(st, "Hi! I'm here. Ask me what this page is, what the task needs, or how to approach it - or ask about any term.")
    if re.fullmatch(r"(thanks|thank you|thx|ty|cheers|got it|ok(ay)?|cool|great)[!. ]*", low) and not steps:
        return _remember(st, "Any time. What's next?")

    # where am I / what's the task --------------------------------------------
    if _has(low, "where am i", "what page", "which page", "what screen", "what am i doing", "what's this page", "what is this page") or \
            re.search(r"what(?: is|'s| are) (?:the|this|my) (?:mission|task|beat|ticket|exercise|objective|goal)|what do i (?:need|have) to do|what does (?:it|this) (?:want|ask)", low):
        return _remember(st, _where(pub, steps, st))

    # step-by-step coaching -----------------------------------------------------
    stepping = re.search(r"\b(how (do|should|can) i (solve|do|start|approach|finish|complete)|where do i start|walk me through|"
                         r"step by step|what('s| is) (the )?next|next step|then what|what now|i'?m stuck|stuck|hint|help me (solve|with this)|"
                         r"done|did (it|that)|ok(ay)? next|got it)\b|^next\b", low)
    if stepping and steps:
        if no_help:
            return _remember(st, "This one's graded on your own, so I can't steer you to the answers. I can explain any concept you're unsure of - "
                                 "ask me what a term means, or how a technique works in general.")
        if re.search(r"next|then what|what now|done|did (it|that)|got it", low) and st.get("stepping"):
            st["step"] = min(st["step"] + 1, len(steps))
        if st["step"] >= len(steps):
            return _remember(st, "That's every step I have for this one. Check your answers against the objectives, then finish when you're happy.")
        n = st["step"]
        st["stepping"] = True
        lead = ("Here's the approach: work through the objectives in order, and find the evidence before you answer each one.\n\n" if n == 0 else "")
        return _remember(st, f"{lead}Step {n + 1} of {len(steps)}: {_hint(steps[n])}\n\nTry it and tell me what you see. Say **next** when you're ready, "
                             f"or **show me** if you're stuck after trying.")
    if re.search(r"\b(show me|just tell me|give me the answer|i give up|what('s| is) the answer)\b", low) and steps:
        if no_help:
            return _remember(st, "Not on a graded one - but tell me what you found and I'll tell you whether your reasoning holds up.")
        n = min(st["step"], len(steps) - 1)
        return _remember(st, f"OK - step {n + 1}: {_reveal(steps[n])}\n\nMake sure you can see *why* in the evidence before you move on. Say **next** for the next step.")

    # it / that -> last topic -----------------------------------------------------
    if re.search(r"\b(it|that|this|those)\b", low) and st["topic"] and len(low.split()) <= 8 and not _topic_from(q):
        q2 = f"{st['topic']} {q}"
    else:
        q2 = q

    st["stepping"] = False

    # what is X -------------------------------------------------------------------
    topic = _topic_from(q)
    if topic.lower() in ("it", "that", "this", "those", "they") or re.fullmatch(r"(it|that|this) \w+", topic.lower() or "x"):
        topic = st["topic"]
    if topic:
        g = kb.glossary(topic)
        if g:
            st["topic"] = g["title"]
            more = kb.search(g["title"], mode, limit=2, kinds=("manual", "lesson"))
            extra = f"\n\nMore in **{more[0]['title']}**: {_sentences(more[0]['text'], 2)}" if more else ""
            return _remember(st, f"**{g['title']}** - {g['text']}{extra}")

    # anything else: search what the game knows -------------------------------------
    hits = kb.search(q2, mode, limit=3)
    if hits and hits[0]["score"] > 4:
        h = hits[0]
        st["topic"] = h["title"].split("▸")[-1].strip()
        also = [x["title"] for x in hits[1:] if x["score"] > 3]
        tail = ("\n\nRelated: " + "; ".join(also)) if also else ""
        return _remember(st, f"From **{h['title']}**:\n\n{_sentences(h['text'], 5)}{tail}")
    return _remember(st, "I'm the offline guide, so I only know what's in this game - its manual, glossary and lessons - and I couldn't match that. "
                         "Try naming the term or the step you're on (\"what is a SYN scan\", \"how do I start\", \"what's next\"). "
                         "For open questions, install the built-in AI mentor in Settings ▸ AI Mentor.")


def _where(pub, steps, st):
    if not pub:
        return "You're not in a task right now. Pick a mission or exercise and I'll walk you through it."
    lines = [l for l in pub if not l.startswith(("Screen", "Search box"))][:6]
    out = "Here's where you are:\n\n" + "\n".join(f"- {l[:300]}" for l in lines)
    if steps:
        out += f"\n\nThere are {len(steps)} steps to it. Say **how do I start** and I'll take you through them one at a time."
    return out


def _sentences(text, n):
    text = re.sub(r"\s+", " ", re.sub(r"[#*`>|]", "", text)).strip()
    parts = re.split(r"(?<=[.!?])\s+", text)
    return " ".join(parts[:n])


def _remember(st, text):
    st["last"] = text
    return text


# ------------------------------------------------------------------ library commands
def _last_answer(history):
    for m in reversed(history[:-1]):
        if m["role"] == "assistant":
            return m["content"]
    return ""


def _library(mode, q, low, history, job):
    if re.search(r"\bsave (this|the) (chat|conversation)\b|\bsave (our|my) (chat|conversation)\b", low):
        title = re.sub(r".*\b(as|called|named)\s+", "", q) if re.search(r"\b(as|called|named)\s+\S", low) else f"Chat {time.strftime('%Y-%m-%d %H:%M')}"
        key = library.save_chat(mode, title.strip(" \"'"), history)
        _act(job, f"💬 Saved this chat as **{title}**")
        return f"Saved. It's on the Saved chats shelf in your Notes as **{title}** ({key})."
    m = re.match(r"^(?:please\s+)?(?:save|keep|store|note|remember)\s+(?:this|that|it)?\s*(?:as\s+(?:a|an)\s+)?(note|script|formula|query|process|checklist|steps)?"
                 r"(?:\s+(?:called|named|titled|as))?\s*[\"']?([^:\"']*)[\"']?\s*(?::\s*(.+))?$", q, re.I | re.S)
    if m and re.match(r"^(please\s+)?(save|keep|store|note|remember)\b", low):
        kind, title, body = m.group(1) or "note", (m.group(2) or "").strip(), (m.group(3) or "").strip()
        content = body or _last_answer(history)
        if not content:
            return "There's nothing to save yet. Tell me what to save after a colon, like: save as a script called parse auth: <the script>."
        title = title or _title_from(content)
        shelf = library.shelf_for(kind)
        key = library.save(mode, shelf, title, content)
        _act(job, f"📝 Saved **{title}** to {library.SHELF_LABEL[shelf]}")
        return f"Saved to **{library.SHELF_LABEL[shelf]} ▸ {title}**. Open Notes to see it, or ask me to read it back any time."
    m = re.match(r"^(?:please\s+)?(?:add|append|put)\s+(?:this|that|it)?\s*(?:to|into|onto)\s+(?:my\s+)?(?:note|page)?\s*[\"']?([^:\"']+?)[\"']?\s*(?::\s*(.+))?$", q, re.I | re.S)
    if m:
        key = library.resolve(mode, m.group(1)) or m.group(1).strip()
        text = (m.group(2) or "").strip() or _last_answer(history)
        if not text:
            return "Tell me what to add after a colon, like: add to my nmap notes: -sS is a SYN scan."
        key = library.append(mode, key, text)
        _act(job, f"📝 Added to **{key}**")
        return f"Added to **{key}**."
    if re.search(r"\b(list|show|what are|what's in|open)\b.*\b(my )?(notes|pages|library|scripts|formulas|processes|saved)\b", low) and not re.search(r"\babout\b", low):
        shelf = next((s for s in library.SHELVES if s in low or s.rstrip("es") in low), "")
        ps = [p for p in library.pages(mode) if not shelf or p["shelf"] == shelf]
        if not ps:
            return "Nothing saved there yet. Ask me to save a note, a script, a formula or a process and it'll show up here and in Notes."
        rows = [f"- {library.SHELF_LABEL.get(p['shelf'], p['shelf'])} ▸ **{p['title']}**" for p in sorted(ps, key=lambda x: -x["mtime"])[:20]]
        return "Here's what you have:\n\n" + "\n".join(rows) + "\n\nAsk me to read one, or to find something in them."
    m = re.search(r"\b(?:read|open|show me|recall)\s+(?:my\s+)?(?:note|page|script|formula|process)?\s*(?:called|named|on|about)?\s*[\"']?(.+?)[\"']?\s*$", q, re.I)
    if m and re.match(r"^(read|open|show me|recall)\b", low):
        key = library.resolve(mode, m.group(1))
        if key:
            return f"**{key}**\n\n" + library.read(mode, key)[:4000]
    m = re.search(r"\b(?:find|search|look (?:up|for)|what did i (?:save|write|note))\b.*?\b(?:about|for|on)?\s+(.+?)[?.]*$", low)
    if m and re.search(r"\b(notes?|saved|save|wrote|write|library|pages?)\b", low):
        hits = library.find(mode, m.group(1))
        if not hits:
            return f"I didn't find anything about **{m.group(1)}** in your notes."
        return "Here's what I found:\n\n" + "\n".join(f"- **{h['title']}** ({h['shelf']}): …{h['snippet']}…" for h in hits[:5])
    return ""


def _title_from(content):
    m = re.match(r"\s*(?:From )?\*\*([^*]{2,60})\*\*", content)
    if m:
        return m.group(1).split("▸")[-1].strip()
    first = next((l for l in content.splitlines() if l.strip()), "Note")
    first = re.sub(r"[#*`_>]", "", first).strip()
    return (first[:60].rsplit(" ", 1)[0] if len(first) > 60 else first) or "Note"


def _act(job, text):
    if job is not None:
        job["actions"].append(text)
        job["changed"] = True
