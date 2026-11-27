"""The mentor's brain: one conversation per mode, answered by the built-in model, by Ollama, or - with neither - by the offline engine.

For every question it gathers:
  - the mode's persona and what's on the player's screen (the mode's own mentor_context: page, mission, objectives, private solution notes),
  - the most relevant passages from the manual, glossary and Learn lessons (core/kb.py),
  - what's in this mode's library (core/library.py),
and lets the model use tools to search the manual and to list, find, read, save and add to library pages.
Replies stream: start() runs in a thread; poll() returns the text so far.
"""
import json
import threading
import time
import urllib.error
import urllib.request
import uuid

from core import ai, kb, library, localai, store

MAX_TOOL_ROUNDS = 4
HISTORY = 14

RULES = """
How you work with the trainee:
- Talk like a real colleague: natural, friendly, brief. A few sentences or a short list. No filler, no praise padding.
- The trainee is a beginner. Explain a term the first time you use it.
- Follow the conversation: "it", "that", "the next step" refer to what you were just discussing.
- When they ask how to do or solve something, TEACH THE PROCESS ONE STEP AT A TIME: say briefly what the overall approach is, then give
  only the first step and what to look for, and ask them to try it and tell you what they see. Give the next step when they come back.
  Give the full worked answer only when they've tried and are still stuck, or ask plainly for it - and never for a graded checkpoint,
  a mock exam or a timed challenge.
- Notes marked "for you only" are private: use them to steer, never paste them.
- Never invent facts about the data on their screen. If you can't see it, say where to look.
- You can answer any question - about this training, cybersecurity, IT, the CySA+ exam, or anything else - in your character's voice.
- You are offline. For things that change (new CVEs, news, current versions) say your knowledge may be out of date.

Your library (this mode's saved pages) and tools:
- Only save or change pages when the trainee asks ("save this", "add that to my notes", "keep this script"). Then do it with the tools
  and say where it went. Pick the right kind: note, script, formula (queries, filters, calculations), process (steps, checklists).
- Saved content must be complete and useful on its own later: a clear title, the full script or steps, a line on when to use it.
- When they ask about something they saved, or say "my notes", look in the library first (find_notes / read_note) and use what's there.
- Use search_manual when you need exact facts about how this game works.
"""

TOOLS = [
    {"name": "search_manual", "description": "Search this game's manual, glossary and lessons. Use for exact facts about screens, rules and terms.",
     "params": {"query": "What to look for, a few keywords"}, "required": ["query"]},
    {"name": "find_notes", "description": "Search the trainee's saved pages (their own notes and everything saved before) for some words.",
     "params": {"query": "Words to look for"}, "required": ["query"]},
    {"name": "read_note", "description": "Read one saved page in full.", "params": {"page": "The page's key or title"}, "required": ["page"]},
    {"name": "save_note", "description": "Save a NEW page to the library. Only when the trainee asks to save or keep something.",
     "params": {"title": "Short clear title", "kind": "One of: note, script, formula, process", "content": "The full content in Markdown"},
     "required": ["title", "kind", "content"]},
    {"name": "append_note", "description": "Add text to the end of an existing page. Only when the trainee asks to add to a page.",
     "params": {"page": "The page's key or title", "text": "What to add, in Markdown"}, "required": ["page", "text"]},
    {"name": "save_chat", "description": "Save this whole conversation as a page. Only when the trainee asks to save the chat.",
     "params": {"title": "Short title for the saved chat"}, "required": ["title"]},
]


def _openai_tools():
    return [{"type": "function", "function": {"name": t["name"], "description": t["description"],
             "parameters": {"type": "object", "properties": {k: {"type": "string", "description": v} for k, v in t["params"].items()},
                            "required": t["required"]}}} for t in TOOLS]


# ------------------------------------------------------------------ which brain answers
def backend():
    """'builtin', 'ollama' or 'offline' - what will answer the next question. The player's choice in Settings always wins and is
    remembered across restarts; only when they've never chosen is one picked for them (and then saved, so it stays put)."""
    st = store.settings()
    want = st.get("ai_backend") or ""
    if want in ("builtin", "ollama", "offline"):
        return want
    if localai.ready():
        pick = "builtin"
    elif st.get("ai_model") and ai._ollama_exes():
        pick = "ollama"
    else:
        return "offline"            # nothing installed yet: not saved, so a later download or Ollama setup is picked up
    store.set_settings({"ai_backend": pick})
    return pick


def status():
    b = backend()
    st = store.settings()
    if b == "builtin":
        srv = localai.SERVER
        if not localai.ready():
            return {"backend": b, "ready": False, "starting": False, "label": "Built-in AI (not downloaded)",
                    "msg": "Download it in Settings ▸ AI Mentor. Until then the offline guide answers."}
        up = localai.health()
        label = localai.MODELS[localai.chosen_size()]["label"] + " (built in)"
        return {"backend": b, "ready": up, "starting": srv["state"] == "starting", "label": label, "msg": srv["msg"]}
    if b == "ollama":
        up = ai.status()["running"]
        return {"backend": b, "ready": up, "starting": False, "label": f"{st.get('ai_model')} (Ollama)", "msg": "" if up else "Ollama isn't running."}
    return {"backend": "offline", "ready": True, "starting": False, "label": "Offline guide (no AI model installed)", "msg": ""}


# ------------------------------------------------------------------ tools
def _run_tool(mode, name, args, job):
    a = {k: str(v) for k, v in (args or {}).items()}
    try:
        if name == "search_manual":
            hits = kb.search(a.get("query", ""), mode, limit=3)
            return kb.passages_text(hits, 2200) or "Nothing in the manual matched."
        if name == "find_notes":
            hits = library.find(mode, a.get("query", ""))
            return "\n".join(f"- {h['title']} (key: {h['key']}, {h['shelf']}): {h['snippet']}" for h in hits) or "No saved pages match."
        if name == "read_note":
            key = library.resolve(mode, a.get("page", ""))
            return (f"Page {key}:\n" + library.read(mode, key)[:6000]) if key else "There's no page by that name. Use find_notes."
        if name == "save_note":
            shelf = library.shelf_for(a.get("kind", "note"))
            key = library.save(mode, shelf, a.get("title", "Untitled"), a.get("content", ""))
            job["actions"].append(f"📝 Saved **{a.get('title', 'Untitled')}** to {library.SHELF_LABEL[shelf]}")
            job["changed"] = True
            return f"Saved as page {key} on the {library.SHELF_LABEL[shelf]} shelf."
        if name == "append_note":
            key = library.resolve(mode, a.get("page", "")) or a.get("page", "")
            key = library.append(mode, key, a.get("text", ""))
            job["actions"].append(f"📝 Added to **{key}**")
            job["changed"] = True
            return f"Added to page {key}."
        if name == "save_chat":
            key = library.save_chat(mode, a.get("title", ""), store.mentor_history(mode))
            job["actions"].append(f"💬 Saved this chat as **{a.get('title') or key}**")
            job["changed"] = True
            return f"Saved the conversation as page {key}."
    except Exception as e:
        return f"That didn't work ({e.__class__.__name__}: {e})."
    return "Unknown tool."


# ------------------------------------------------------------------ prompt
def _system(mode, persona, context, question, history):
    recent = " ".join(m["content"] for m in history[-4:] if m["role"] == "user")
    hits = kb.search(question + " " + recent[-300:], mode, limit=4)
    return (persona.strip() + "\n" + RULES +
            "\nThe library right now:\n" + library.overview(mode, 30) +
            "\n\nWhat the trainee is looking at right now:\n" + (context or "(nothing in particular)") +
            ("\n\nPassages from the manual that may help (use them if relevant):\n" + kb.passages_text(hits) if hits else ""))


# ------------------------------------------------------------------ jobs
_jobs = {}
_lock = threading.Lock()


def start(mode, persona, context, history, think=False):
    """history ends with the new user message. Returns a job id."""
    q = history[-1]["content"] if history else ""
    jid = uuid.uuid4().hex[:12]
    job = {"text": "", "thinking": "", "done": False, "error": None, "t0": time.time(), "cancel": False, "actions": [], "changed": False,
           "note": "", "backend": backend()}
    with _lock:
        _jobs[jid] = job
        for k in [k for k, v in _jobs.items() if v["done"] and time.time() - v["t0"] > 600]:
            del _jobs[k]
    threading.Thread(target=_run, args=(job, mode, persona, context, history[-HISTORY:], q, think), daemon=True).start()
    return jid


def _finish(job):
    if job["actions"] and not job["error"]:
        job["text"] = (job["text"].rstrip() + "\n\n" + "\n".join(f"_{a}_" for a in job["actions"])).strip()
    job["note"] = ""
    job["done"] = True


def _run(job, mode, persona, context, history, q, think):
    try:
        if job["backend"] == "offline":
            from core import offline
            job["text"] = offline.answer(mode, q, history, context, job)
        else:
            system = _system(mode, persona, context, q, history)
            messages = [{"role": "system", "content": system}] + [{"role": m["role"], "content": m["content"]} for m in history]
            if job["backend"] == "builtin" and not localai.ready():
                raise RuntimeError("the built-in AI isn't downloaded yet")
            if job["backend"] == "ollama" and not ai.status()["running"]:
                job["note"] = "Starting Ollama…"
                if not ai.ensure_running(log=lambda m: None):
                    raise RuntimeError("Ollama isn't running")
            if job["backend"] == "builtin":
                if not localai.health():
                    job["note"] = "Starting the built-in mentor (first answer after launch takes a little longer)…"
                    if not localai.start():
                        raise RuntimeError(localai.SERVER["msg"] or "The built-in mentor didn't start.")
                _loop(job, mode, messages, _chat_openai)
            else:
                _loop(job, mode, messages, lambda j, msgs, tools: _chat_ollama(j, msgs, tools, think))
    except Exception as e:
        if not job["text"]:
            from core import offline
            try:
                job["text"] = offline.answer(mode, q, history, context, job)
                job["text"] += f"\n\n_(The AI model couldn't answer - {e} - so this came from the offline guide.)_"
            except Exception:
                job["error"] = str(e)
    _finish(job)


def _loop(job, mode, messages, chat):
    tools = _openai_tools()
    for rnd in range(MAX_TOOL_ROUNDS + 1):
        text, calls = chat(job, messages, tools if rnd < MAX_TOOL_ROUNDS else None)
        if job["cancel"] or job["error"] or not calls:
            return
        messages.append({"role": "assistant", "content": text or "", "tool_calls": calls})
        for c in calls:
            f = c.get("function") or {}
            args = f.get("arguments") or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args or "{}")
                except ValueError:
                    args = {}
            job["note"] = {"search_manual": "📖 Checking the manual…", "find_notes": "🗂 Looking through your notes…", "read_note": "🗂 Reading a page…",
                           "save_note": "📝 Saving…", "append_note": "📝 Adding to the page…", "save_chat": "💬 Saving the chat…"}.get(f.get("name"), "…")
            result = _run_tool(mode, f.get("name", ""), args, job)
            msg = {"role": "tool", "content": result}
            if c.get("id"):
                msg["tool_call_id"] = c["id"]
            else:
                msg["tool_name"] = f.get("name", "")
            messages.append(msg)
        job["text"] = ""


# ------------------------------------------------------------------ backends
def _chat_openai(job, messages, tools):
    """llama-server's OpenAI-compatible endpoint, streamed. Returns (text, tool_calls)."""
    body = {"messages": messages, "stream": True, "temperature": 0.4, "top_p": 0.9, "max_tokens": 1200,
            "chat_template_kwargs": {"enable_thinking": False}}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(localai.URL + "/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    text, calls = "", {}
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            for raw in r:
                if job["cancel"]:
                    break
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                msg = json.loads(data)
                if msg.get("error"):
                    job["error"] = str(msg["error"].get("message") if isinstance(msg["error"], dict) else msg["error"])
                    break
                for ch in msg.get("choices") or []:
                    d = ch.get("delta") or {}
                    job["thinking"] += d.get("reasoning_content") or ""
                    if d.get("content"):
                        text += d["content"]
                        job["text"] = _strip_think(text)
                    for tc in d.get("tool_calls") or []:
                        slot = calls.setdefault(tc.get("index", 0), {"id": "", "type": "function", "function": {"name": "", "arguments": ""}})
                        if tc.get("id"):
                            slot["id"] = tc["id"]
                        fn = tc.get("function") or {}
                        slot["function"]["name"] += fn.get("name") or ""
                        slot["function"]["arguments"] += fn.get("arguments") or ""
    except urllib.error.HTTPError as e:
        job["error"] = _http_err(e)
    except Exception as e:
        job["error"] = f"Couldn't reach the built-in mentor ({e.__class__.__name__})."
    return _strip_think(text), [calls[k] for k in sorted(calls)]


def _chat_ollama(job, messages, tools, think):
    """Ollama's own chat endpoint, streamed. Returns (text, tool_calls). Falls back to no tools / no thinking if the model can't."""
    msgs = [{k: v for k, v in m.items() if k != "tool_call_id"} for m in messages]
    body = {"model": store.settings().get("ai_model", ""), "messages": msgs, "stream": True, "think": bool(think),
            "keep_alive": ai.KEEP_ALIVE, "options": {"num_ctx": ai.NUM_CTX, "temperature": 0.4}}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(ai.OLLAMA + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    text, calls = "", []
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            for raw in r:
                if job["cancel"]:
                    break
                if not raw.strip():
                    continue
                msg = json.loads(raw.decode())
                if msg.get("error"):
                    job["error"] = msg["error"]
                    break
                m = msg.get("message") or {}
                job["thinking"] += m.get("thinking") or ""
                text += m.get("content") or ""
                job["text"] = text
                calls += m.get("tool_calls") or []
                if msg.get("done"):
                    break
    except urllib.error.HTTPError as e:
        err = _http_err(e)
        if tools and "tool" in err.lower():
            return _chat_ollama(job, messages, None, think)
        if think and "think" in err.lower():
            return _chat_ollama(job, messages, tools, False)
        job["error"] = err
    except Exception as e:
        job["error"] = f"Couldn't reach Ollama ({e.__class__.__name__}). Is it running?"
    return text, calls


def _http_err(e):
    try:
        d = json.loads(e.read().decode())
        err = d.get("error", str(e))
        return str(err.get("message") if isinstance(err, dict) else err)
    except Exception:
        return str(e)


def _strip_think(t):
    if "<think>" in t:
        head, _, rest = t.partition("<think>")
        if "</think>" in rest:
            return (head + rest.split("</think>", 1)[1]).lstrip()
        return head
    return t


def poll(jid):
    job = _jobs.get(jid)
    if not job:
        return {"done": True, "error": "Unknown request.", "text": ""}
    return {"text": job["text"], "done": job["done"], "error": job["error"], "note": job["note"], "changed": job["changed"],
            "secs": round(time.time() - job["t0"], 1)}


def cancel(jid):
    if jid in _jobs:
        _jobs[jid]["cancel"] = True
