"""Script Lab - the task library engine.

A TASK TEMPLATE is one kind of scripting job (e.g. "count failed SSH logins"). It has:
  params(rng)     -> dict of values that change the job (a keyword, a threshold...). Shown as «KEY» in text and code.
  gen(rng, p)     -> (files, expected_output) - fresh random data every seed
  steps[lang]     -> the step-by-step guide: [(say, code_so_far), ...]; the last step's code is a full working answer
  bugs[lang]      -> optional (broken_code, what_is_wrong) used by 'fix the script' objectives

An INSTANCE is (template id, params, seed). Run uses the sample case (seed); Submit also runs 3 hidden cases
(seed+1..3, same params) so hard-coding the sample's answer never passes.
"""
import random

TASKS = {}
LANGS = ("python", "bash", "powershell")
TOPICS = ["Basics", "Filtering & counting", "Fields & tallies", "Regex & parsing", "Structured data", "Hashing & encoding",
          "Files & folders", "Detection logic", "Tools & reports"]


def S(say, code):
    return (say, code.strip("\n") + "\n")


def task(tid, level, title, topic, skills, prompt, gen, steps, params=None, why="", bugs=None, files=""):
    assert tid not in TASKS, tid
    for lang in LANGS:
        assert steps.get(lang), (tid, lang)
    TASKS[tid] = {"id": tid, "level": level, "title": title, "topic": topic, "skills": skills, "prompt": prompt.strip(),
                  "gen": gen, "steps": steps, "params": params or (lambda rng: {}), "why": why, "bugs": bugs or {}, "files": files}


def sub(text, p):
    for k, v in p.items():
        text = text.replace(f"«{k}»", str(v))
    return text


def new_params(tid, rng):
    return {k: str(v) for k, v in TASKS[tid]["params"](rng).items()}


def case(tid, p, seed):
    out = TASKS[tid]["gen"](random.Random(seed), p)
    c = {"files": out[0], "expected": out[1]}
    if len(out) > 2:
        c["args"] = out[2]          # command-line arguments for 'build a tool' tasks
    return c


def steps(tid, lang, p):
    return [{"say": sub(s, p), "code": sub(c, p)} for s, c in TASKS[tid]["steps"][lang]]


def solution(tid, lang, p):
    return sub(TASKS[tid]["steps"][lang][-1][1], p)


def bug(tid, lang, p):
    b = TASKS[tid]["bugs"].get(lang)
    return (sub(b[0], p), sub(b[1], p)) if b else None


def public(tid, p):
    t = TASKS[tid]
    return {"id": tid, "title": sub(t["title"], p), "level": t["level"], "topic": t["topic"], "skills": t["skills"],
            "prompt": sub(t["prompt"], p), "why": t["why"], "params": p, "has_bug": sorted(t["bugs"])}


def generic_title(tid):
    return sub(TASKS[tid]["title"], new_params(tid, random.Random(0)))


def catalog():
    return [{"id": t["id"], "title": generic_title(t["id"]), "level": t["level"], "topic": t["topic"], "skills": t["skills"]}
            for t in sorted(TASKS.values(), key=lambda t: (t["level"], t["title"]))]


def by_level(lo, hi):
    return [t for t in TASKS.values() if lo <= t["level"] <= hi]


def file_view(files, limit=60000):
    """Files as the UI shows them: text (or a note for binary)."""
    out = {}
    for name, content in sorted(files.items()):
        if isinstance(content, bytes):
            try:
                out[name] = {"text": content.decode("utf-8"), "binary": False}
            except UnicodeDecodeError:
                out[name] = {"text": f"(binary file, {len(content)} bytes - open it in your script, not by eye)", "binary": True}
        else:
            out[name] = {"text": content[:limit], "binary": False}
    return out


def verify(tid, langs=LANGS, seeds=(1, 2, 3), runner=None, all_steps=True):
    """Selftest: every final step passes, every earlier step runs without crashing, every bug fails. Returns problems."""
    probs, bug_pass = [], {}
    for seed in seeds:
        p = new_params(tid, random.Random(seed * 7))
        c = case(tid, p, seed)
        for lang in langs:
            st = steps(tid, lang, p)
            r = runner.check(lang, st[-1]["code"], c)
            if r.get("missing"):
                continue
            if not r["passed"]:
                probs.append(f"{tid}/{lang} seed {seed}: final step fails (line {r['first_diff']}) {r['stderr'][:200]}")
            if all_steps and seed == seeds[0]:
                for i, s_ in enumerate(st[:-1]):
                    rr = runner.run(lang, s_["code"], c["files"], c.get("args"))
                    if rr["timed_out"] or (rr["exit_code"] != 0 and rr["stderr"].strip()):
                        probs.append(f"{tid}/{lang} step {i + 1} crashes: {rr['stderr'][:200]}")
            b = bug(tid, lang, p)
            if b and runner.check(lang, b[0], c)["passed"]:
                bug_pass.setdefault(lang, 0)
                bug_pass[lang] += 1
    for lang, n in bug_pass.items():
        if n == len(seeds):
            probs.append(f"{tid}/{lang}: the bug version passes every test")
    return probs
