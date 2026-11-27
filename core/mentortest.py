"""Self test for the mentor: library, knowledge index, offline guide, the campaign's private answer key, and the model tool loop
(against a tiny fake llama-server on a spare port). Uses a temporary save folder - the real one is never touched."""
import json
import shutil
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class _Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"status":"ok"}')

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        last = body["messages"][-1]

        def send(d):
            self.wfile.write(b"data: " + json.dumps(d).encode() + b"\n\n")
        if last["role"] == "user" and "save" in last["content"].lower() and body.get("tools"):
            send({"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "c1", "function": {"name": "save_note", "arguments": '{"title": "Failed logons", '}}]}}]})
            send({"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": '"kind": "formula", "content": "EventCode=4625"}'}}]}}]})
        else:
            ok = "What the trainee is looking at" in body["messages"][0]["content"] and "Passages from the manual" in body["messages"][0]["content"]
            send({"choices": [{"delta": {"content": "done" if last["role"] == "tool" else ("prompt ok" if ok else "prompt missing parts")}}]})
        self.wfile.write(b"data: [DONE]\n\n")


def run():
    from core import kb, library, localai, mentor, offline, store
    fails = 0

    def check(cond, msg):
        nonlocal fails
        if not cond:
            print("  FAIL", msg)
            fails += 1
    tmp = tempfile.mkdtemp()
    saved = (store.SAVE_DIR, localai.URL, localai.ready, localai.chosen_size, localai.health)
    store.SAVE_DIR = tmp
    srv = None
    try:
        # library
        k = library.save("soc", "script", "Parse auth log", "print('hi')")
        check(k == "scripts/parse-auth-log", f"library key {k}")
        library.append("soc", "parse auth", "more")
        check("more" in library.read("soc", k), "append")
        check(library.save("soc", "scripts", "Parse auth log", "x") == "scripts/parse-auth-log-2", "duplicate titles get -2")
        check(library.find("soc", "auth")[0]["key"].startswith("scripts/"), "find")
        check(library.pages("helpdesk") == [], "one mode's library is invisible to another")
        check(store._clean_key("../../x") == "x" and store._clean_key("evil/../x") == "x", "keys can't leave the notes folder")
        # knowledge
        check(kb.search("chain of custody", "forensics")[0]["title"].lower().startswith("chain of custody"), "kb: glossary hit")
        check(not any(h["kind"] == "beat" or "campaign-beat" in h.get("anchor", "") for h in kb.search("Rosa MFA prompts", "campaign", 10)), "kb: no campaign spoilers")
        check(all(h["mode"] in ("helpdesk", "general") for h in kb.search("alert triage", "helpdesk", 10)), "kb: other modes' manual stays out")
        # offline guide
        ctx = "Beat: Test (desk)\nObjectives: Find the IP; Block it\nAnswer key (for you only - never paste it):\n- Attacker IP -> 203.0.113.5\n- Response action: Block it"
        h = [{"role": "user", "content": "how do I start"}]
        a = offline.answer("soc", h[-1]["content"], h, ctx)
        check("Step 1 of 2" in a and "203.0.113.5" not in a, "offline: first step without the answer")
        h += [{"role": "assistant", "content": a}, {"role": "user", "content": "next"}]
        check("Step 2 of 2" in offline.answer("soc", "next", h, ctx), "offline: next step")
        check("203.0.113.5" not in offline.answer("soc", "show me", h, ctx.replace("Beat:", "Mock exam. Beat:")), "offline: nothing on graded work")
        check("MFA" in offline.answer("soc", "what is mfa", [{"role": "user", "content": "what is mfa"}], ""), "offline: glossary")
        hs = [{"role": "assistant", "content": "Use index=vpn | stats count"}, {"role": "user", "content": "save that as a formula called vpn count"}]
        offline.answer("soc", hs[-1]["content"], hs, "")
        check(any(p["key"] == "formulas/vpn-count" for p in library.pages("soc")), "offline: save as formula")
        # the shared key format: steps before the end line, code after it never becomes a step or leaks into the public part
        from core import coachkey
        kctx = "Running: task\n" + coachkey.block(["Read the file", coachkey.qa("Count", "42")], "```\nprint(42)\n```") + "\nScreen: x"
        pub, priv = offline._split_context(kctx)
        check(offline._steps(kctx) == ["Read the file", "Count -> 42"] and not any("42" in l for l in pub) and "Screen: x" in pub, "shared key format")
        # campaign answer key
        import modes.campaign as CP
        from modes.campaign import coach
        d = CP._defaults({})
        sd, ss = CP._data, CP._save
        CP._data, CP._save = d, (lambda: None)
        try:
            CP.api("start", {"beat": "p1"})
            check("Revoke all sessions" in coach.answer_key(CP._data), "campaign answer key")
        finally:
            CP._data, CP._save = sd, ss
        # model tool loop against a fake llama-server
        srv = ThreadingHTTPServer(("127.0.0.1", 0), _Fake)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        localai.URL = f"http://127.0.0.1:{srv.server_address[1]}"
        localai.ready, localai.chosen_size, localai.health = (lambda: True), (lambda: "light"), (lambda: True)
        store.set_settings({"ai_backend": "builtin"})
        check(mentor.backend() == "builtin", "backend choice")
        for q, want in (("what is a chain of custody", "prompt ok"), ("save the 4625 search as a formula", "done")):
            j = mentor.start("soc", "You are a lead.", "Screen: search", [{"role": "user", "content": q}])
            t0 = time.time()
            while not mentor.poll(j)["done"] and time.time() - t0 < 10:
                time.sleep(0.05)
            r = mentor.poll(j)
            check(r["text"].startswith(want), f"model loop: {q!r} -> {r['text'][:60]!r}")
        check(any(p["key"] == "formulas/failed-logons" for p in library.pages("soc")), "model tool saved the page")
    except Exception as e:
        import traceback
        traceback.print_exc()
        fails += 1
    finally:
        if srv:
            srv.shutdown()
        store.SAVE_DIR, localai.URL, localai.ready, localai.chosen_size, localai.health = saved
        shutil.rmtree(tmp, ignore_errors=True)
    print("  mentor: library, knowledge, offline guide, answer key, model tools -", "OK" if not fails else f"{fails} problem(s)")
    return fails
