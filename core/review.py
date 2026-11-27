"""The last run of every story mission, kept so a finished mission can be reviewed without replaying it.

save/<mode>/runs.json  {mission key: {"t", "result", "items"}}  - one mode's file, inside that mode's own save folder.
  result: what the mode's finish returned (score/stars/debrief, and its own review or after-action report where it has one)
  items:  a Markdown write-up of each objective, built from the finished session: what was asked, how it went, the right answer and why.
Only the latest run of each mission is kept. Resetting the mode deletes the file with the rest of its progress.
"""
import json
import os
import time

from core import store


def _path(mode):
    return os.path.join(store.mode_dir(mode), "runs.json")


def get(mode, key):
    try:
        with open(_path(mode), encoding="utf-8") as f:
            return json.load(f).get(str(key))
    except (OSError, ValueError):
        return None


DISABLED = False          # the self-test plays missions; their runs must never land in the player's save folder


def save(mode, key, result, session=None):
    """Never raises: a review that couldn't be written must not break finishing a mission."""
    if DISABLED:
        return
    try:
        items = [] if (result or {}).get("review") or (result or {}).get("aar") else describe(session or {})
        p = _path(mode)
        try:
            with open(p, encoding="utf-8") as f:
                runs = json.load(f)
        except (OSError, ValueError):
            runs = {}
        runs[str(key)] = {"t": time.time(), "result": result, "items": items}
        store._write_json(p, runs)
    except Exception:
        pass


def clear(mode):
    try:
        os.remove(_path(mode))
    except OSError:
        pass


# ------------------------------------------------------------------ turning a finished session into a review
def _txt(x):
    return str(x if x is not None else "").strip()


def _ans(x):
    if isinstance(x, (list, tuple)):
        return "; ".join(map(str, x[:1] if len(x) > 1 and all(isinstance(a, str) for a in x) else x))
    return _txt(x)


def _how(it):
    bits = []
    if it.get("score") is not None:
        bits.append(f"**{it['score']}/100**")
    tries = it.get("attempts", it.get("tries"))
    if tries:
        bits.append(f"{tries} attempt{'s' if tries != 1 else ''}")
    if it.get("wrong"):
        bits.append(f"{it['wrong']} wrong")
    if it.get("hints"):
        bits.append(f"{it['hints']} hint{'s' if it['hints'] != 1 else ''}")
    if it.get("revealed"):
        bits.append("answer revealed")
    return " · ".join(bits)


def _ticket(t):
    r = t.get("result") or {}
    out = [f"### 🎫 {_txt(t.get('short') or t.get('id'))}", f"**{r.get('score', '?')}/100**"]
    for row in r.get("rows") or []:
        out.append(f"- **{row.get('part')}** - {row.get('pts')}{'/' + str(row['max']) if row.get('max') else ''}: {_txt(row.get('note'))}")
    if r.get("cause"):
        out.append(f"\n**Root cause:** {r['cause']}")
    if r.get("guide"):
        out.append("\n**What a senior tech would do:**\n" + "\n".join(f"{i + 1}. {g}" for i, g in enumerate(r["guide"])))
    if r.get("explain"):
        out.append(f"\n> {r['explain']}")
    return "\n".join(out)


def _job(j):
    title = _txt(j.get("text") or j.get("title") or j.get("q") or j.get("label") or j.get("type", "Task").title())
    out = [f"### {'✅' if j.get('done') else '⬜'} {title}"]
    how = _how(j)
    if how:
        out.append(how)
    ans = j.get("answer") if j.get("answer") is not None else (j.get("answers") or [None])[0] if j.get("answers") else j.get("cls")
    if ans not in (None, ""):
        out.append(f"\n**Answer:** {_ans(ans)}")
    if j.get("explain") or j.get("why"):
        out.append(f"\n> {_txt(j.get('explain') or j.get('why'))}")
    drafts = j.get("drafts") or {}
    code = drafts.get(j.get("lang")) if isinstance(drafts, dict) else None
    if code and code.strip():
        out.append(f"\n**Your code ({j.get('lang')}):**\n```\n{code.strip()[:6000]}\n```")
    if j.get("guide"):
        g = j["guide"]
        out.append("\n**Steps:**\n" + "\n".join(f"{i + 1}. {x.get('say') if isinstance(x, dict) else x}" for i, x in enumerate(g)))
    return "\n".join(out)


def describe(s):
    """Markdown sections for a finished session, whatever the mode's shape."""
    items = []
    for t in s.get("tickets") or []:
        if isinstance(t, dict) and t.get("result"):
            items.append(_ticket(t))
    for key in ("quizzes", "jobs"):
        for j in s.get(key) or []:
            if isinstance(j, dict):
                items.append(_job(j))
    meta = s.get("meta") or {}
    prog = meta.get("progress") or {}
    for o in meta.get("objectives") or []:
        p = prog.get(o.get("id"), {})
        items.append(_job({**o, **{k: v for k, v in p.items() if k in ("done", "tries", "hints", "score", "revealed")},
                           "guide": o.get("guide") if o.get("type") != "answer" else None}))
    return items
