"""Campaign mode: BRACKISH TIDE - one story across every kind of security work at Kestrel Logistics (fictional).

This mode is completely separate from the other modes. Its beats happen in the campaign's OWN workspaces (a service desk, a SOC
console, a packet analyser, a script desk, forms), built from the campaign's own data. It never reads, starts, changes or saves
anything that belongs to another mode - their free play, sessions and progress are untouchable from here. It shares only stateless
engines from core/ (the SPL search engine, the packet engine) and the look. solve.py checks this on every self test.

Each beat is a module in beats/ with:
  META        id, act, n, title, desk, where, clock, from, role, brief, objectives  (+ "gate": pass mark for checkpoints)
  init(st, F, d)            optional - set up the beat's state
  view(st, F, d)  -> dict   what the desk shows
  act(st, op, body, F, d)   the desk's actions; return a dict, or None to send back the whole view
  ready(st, F)    -> str    optional - why the beat can't be finished yet
  grade(st, F)    -> (items, flags)   items: (label, got, of, note); flags feed later beats
  consequences(F) -> [str]  what the player's choices set in motion (shown on the debrief)

Save: save/campaign/progress.json
  beats   beat id -> {"pct", "best", "runs", "t", "debrief"}; checkpoints also keep "tries" and only count as done once passed
  flags   what the player's choices decided - only first runs set them; replays are practice
  case    the case file: pinned evidence and the campaign log
  session the beat in progress
"""
import copy
import random
import threading
import time

from core import store
from .beats import ACTS, ORDER, BY_ID
from . import branches

META = {"id": "campaign", "name": "Campaign", "icon": "🌊"}
_lock = threading.RLock()
_data = None


class ModeError(Exception):
    pass


# ================================================================================================ save
def _defaults(d):
    d.setdefault("xp", 0)
    d.setdefault("minutes", 0.0)
    d.setdefault("last_seen", time.time())
    d.setdefault("beats", {})
    d.setdefault("flags", {})
    d.setdefault("case", {"pins": [], "log": []})
    d.setdefault("session", None)
    d.setdefault("stats", {"beats": 0, "searches": 0, "pins": 0, "replays": 0})
    d.setdefault("act_start", {})        # act id -> everything as it was just before the act's first beat was first started
    return d


def _load():
    global _data
    if _data is None:
        _data = _defaults(store.load("campaign"))
    return _data


def _save():
    store.save("campaign", _data)


def _count_time():
    d = _load()
    now = time.time()
    gap = now - d.get("last_seen", now)
    if d.get("session") and 0 < gap < 120:
        d["minutes"] += gap / 60
    d["last_seen"] = now


def _done(bid):
    r = _load()["beats"].get(bid)
    return bool(r) and r.get("passed", True)


def _status(bid):
    if _done(bid):
        return "done"
    i = ORDER.index(bid)
    return "open" if i == 0 or _done(ORDER[i - 1]) else "locked"


# ================================================================================================ hub, case file
def hub():
    d = _load()
    acts = []
    for a in ACTS:
        acts.append({k: a[k] for k in ("id", "title", "name", "blurb")} | {"soon": bool(a.get("soon")), "beats": [
            {"id": b, "n": BY_ID[b].META["n"], "title": BY_ID[b].META["title"], "where": BY_ID[b].META["where"], "status": _status(b),
             "gate": BY_ID[b].META.get("gate"), "pct": d["beats"].get(b, {}).get("pct"), "best": d["beats"].get(b, {}).get("best"),
             "runs": d["beats"].get(b, {}).get("runs", 0), "tries": d["beats"].get(b, {}).get("tries", 0)} for b in a["beats"]]})
    s = d.get("session")
    nxt = next((b for b in ORDER if _status(b) == "open"), None)
    done = sum(1 for b in ORDER if _done(b))
    return {"acts": acts, "xp": d["xp"], "session": {"beat": s["beat"], "title": BY_ID[s["beat"]].META["title"], "replay": s["replay"]} if s else None,
            "next": nxt, "case": {"pins": len(d["case"]["pins"]), "log": len(d["case"]["log"])}, "done": done, "total": len(ORDER)}


def case_view():
    d = _load()
    story = []
    for b in ORDER:
        if _done(b) and hasattr(BY_ID[b], "story"):
            story += BY_ID[b].story(d["flags"])
    return {"pins": d["case"]["pins"], "log": d["case"]["log"], "flags_public": story}


def _log(text):
    _load()["case"]["log"].append({"t": time.time(), "text": text})


# ================================================================================================ sessions
def start(body):
    d = _load()
    bid = body.get("beat")
    if bid not in BY_ID:
        raise ModeError("No such beat.")
    st = _status(bid)
    if st == "locked":
        raise ModeError("Finish the earlier beats first.")
    if d.get("session") and d["session"]["beat"] != bid and not body.get("force"):
        raise ModeError(f"'{BY_ID[d['session']['beat']].META['title']}' is in progress. Finish or abandon it first.")
    s = {"beat": bid, "replay": st == "done", "started": time.time(), "state": {}}
    act = _act_of(bid)
    if st == "open" and bid == act["beats"][0] and act["id"] not in d["act_start"]:
        d["act_start"][act["id"]] = _snapshot(d)
    mod = BY_ID[bid]
    if hasattr(mod, "init"):
        mod.init(s["state"], d["flags"], d)
    d["session"] = s
    return view()


def _act_of(bid):
    return next(a for a in ACTS if bid in a["beats"])


def _snapshot(d):
    return {"flags": copy.deepcopy(d["flags"]), "xp": d["xp"], "stats": dict(d["stats"]), "pins": len(d["case"]["pins"]), "log": len(d["case"]["log"]),
            "t": time.time()}


def _current_act():
    """The act 'Reset this act' applies to: the one you're playing in; or, between acts, the one you last finished. None before you've started."""
    d = _load()
    if d.get("session"):
        return _act_of(d["session"]["beat"])
    playable = [a for a in ACTS if a["beats"]]
    nxt = next((b for b in ORDER if not _done(b)), None)
    if nxt:
        a = _act_of(nxt)
        if any(_done(b) for b in a["beats"]) or d["beats"].get(a["beats"][0]):
            return a
        i = playable.index(a)
        return playable[i - 1] if i > 0 else None
    return playable[-1]


def reset_act(body):
    """Put the campaign back to the start of the current act: its beats, and any later ones, unplayed; the story's choices, XP, stats, case
    pins and log as they were before the act began. Earlier acts are untouched."""
    d = _load()
    a = _current_act()
    if a is None:
        raise ModeError("There's nothing to reset yet - you haven't started the campaign.")
    if body.get("confirm") != "RESET":
        raise ModeError("Type RESET to confirm.")
    snap = d["act_start"].get(a["id"]) or (_snapshot(_defaults({})) if a is ACTS[0] else None)
    if snap is None:
        raise ModeError(f"{a['title']} was started before this option existed, so there's no saved starting point for it. Restart the campaign instead.")
    later = ORDER[ORDER.index(a["beats"][0]):]
    for b in later:
        d["beats"].pop(b, None)
    for x in ACTS[ACTS.index(a) + 1:]:
        d["act_start"].pop(x["id"], None)
    d["flags"] = copy.deepcopy(snap["flags"])
    d["xp"] = snap["xp"]
    d["stats"] = dict(snap["stats"])
    d["case"]["pins"] = d["case"]["pins"][:snap["pins"]]
    d["case"]["log"] = d["case"]["log"][:snap["log"]]
    d["session"] = None
    _log(f"{a['title']}: {a['name']} restarted from the beginning.")
    return {"ok": True, "act": f"{a['title']}: {a['name']}"}


def settings_actions():
    """Extra buttons for this mode in the game's Settings page."""
    with _lock:
        a = _current_act()
    if a is None:
        return []
    return [{"id": "reset_act", "label": f"Restart {a['title']}: {a['name']}",
             "confirm": f"Restart {a['title']}: {a['name']} from its first beat? Every beat in it (and any later) is cleared, and your story choices, XP, "
                        "pinned evidence and log go back to how they were before the act began. Earlier acts and other modes aren't touched.",
             "typed": "RESET"}]


def settings_action(action, body):
    with _lock:
        _load()
        if action != "reset_act":
            raise ModeError("Unknown action.")
        r = reset_act(body)
        _save()
        return r


def _sess():
    s = _load().get("session")
    if not s:
        raise ModeError("No beat in progress.")
    return s


def _meta_public(m):
    act = next(a for a in ACTS if m["id"] in a["beats"])
    return {k: m[k] for k in ("id", "n", "title", "desk", "where", "clock", "from", "role", "brief", "objectives")} | {
        "act": f"{act['title']}: {act['name']}", "gate": m.get("gate"), "branches": m["id"] in branches.BRANCHES}


def _mix(node, beat):
    """Shuffle every multiple-choice field's options, the same way every time for a given beat and field. Beats are written with the best answer
    first (easy to read and grade by text); the player must never be able to learn 'it's always the first one'. keep_order: True opts out."""
    if isinstance(node, dict):
        if node.get("type") in ("radio", "select") and isinstance(node.get("options"), list) and node.get("id") and not node.get("keep_order"):
            node = dict(node)
            opts = list(node["options"])
            random.Random(f"{beat}:{node['id']}").shuffle(opts)
            node["options"] = opts
            return node
        return {k: _mix(v, beat) for k, v in node.items()}
    if isinstance(node, list):
        return [_mix(v, beat) for v in node]
    return node


def view():
    d = _load()
    s = d.get("session")
    if not s:
        return {"session": None}
    mod = BY_ID[s["beat"]]
    st = s["state"]
    desk = _mix(mod.view(st, d["flags"], d), s["beat"])
    desk["pinned"] = [p["text"] for p in d["case"]["pins"]]
    return {"session": {"beat": s["beat"], "replay": s["replay"], "meta": _meta_public(mod.META), "seen_brief": st.get("seen_brief", False)}, "desk": desk}


def act(body):
    d = _load()
    s = _sess()
    st = s["state"]
    op = body.get("op")
    if op == "seen_brief":
        st["seen_brief"] = True
        return view()
    if op == "pin":
        txt = str(body.get("text", ""))[:500]
        if txt and txt not in [p["text"] for p in d["case"]["pins"]]:
            d["case"]["pins"].append({"t": time.time(), "beat": s["beat"], "text": txt})
            d["stats"]["pins"] += 1
        return {"ok": True, "pinned": [p["text"] for p in d["case"]["pins"]]}
    try:
        r = BY_ID[s["beat"]].act(st, op, body, d["flags"], d)
    except ValueError as e:
        raise ModeError(str(e))
    if op == "search":
        d["stats"]["searches"] += 1
    if isinstance(r, dict) and r.pop("with_view", False):
        r["view"] = view()
    return view() if r is None else r


def finish():
    d = _load()
    s = _sess()
    b = s["beat"]
    mod = BY_ID[b]
    st = s["state"]
    if hasattr(mod, "ready"):
        why = mod.ready(st, d["flags"])
        if why:
            raise ModeError(why)
    items, flags = mod.grade(st, d["flags"])
    got = round(sum(i[1] for i in items), 1)
    of = sum(i[2] for i in items)
    pct = round(100 * got / of) if of else 0
    gate = mod.META.get("gate")
    passed = gate is None or pct >= gate
    rec = d["beats"].get(b)
    first = rec is None or not rec.get("passed", True)          # a failed checkpoint isn't "done" - the next try still counts
    xp = 0
    consequences = []
    story = []
    if first and passed:
        d["flags"].update(flags)
        xp = pct * 3
        d["xp"] += xp
        d["stats"]["beats"] += 1
        consequences = mod.consequences(d["flags"]) if hasattr(mod, "consequences") else []
        story = branches.changes(b, d["flags"])
        for c in story:
            _log(("⚠ " if c["kind"] == "warn" else "✔ ") + c["text"])
        _log(f"{mod.META['title']} finished - {pct}%.")
        for line in (mod.log_lines(d["flags"]) if hasattr(mod, "log_lines") else []):
            _log(line)
    elif not passed:
        consequences = [f"You need {gate}% to pass this checkpoint and unlock the next act. Review the explanations below and try again - "
                        "each try draws a fresh set of questions."]
    else:
        d["stats"]["replays"] += 1
    deb = {"beat": b, "title": mod.META["title"], "pct": pct, "got": got, "of": of, "xp": xp, "first": first, "gate": gate, "passed": passed,
           "items": [{"label": i[0], "got": i[1], "of": i[2], "note": i[3]} for i in items], "consequences": consequences, "story": story, "t": time.time(),
           "extra": mod.debrief_extra(st, d["flags"]) if hasattr(mod, "debrief_extra") else {}}
    if rec is None:
        rec = d["beats"][b] = {"pct": pct, "best": pct, "runs": 1, "t": time.time(), "debrief": deb}
        if gate is not None:
            rec.update(passed=passed, tries=1)
    elif first:                                                  # retrying a checkpoint you haven't passed yet
        rec.update(pct=pct, best=max(rec.get("best", 0), pct), runs=rec.get("runs", 1) + 1, tries=rec.get("tries", 1) + 1, passed=passed,
                   debrief=deb, t=time.time())
    else:
        rec["runs"] = rec.get("runs", 1) + 1
        rec["best"] = max(rec.get("best", 0), pct)
        rec["last_replay"] = deb
    d["session"] = None
    return deb


def debrief_get(body):
    d = _load()
    rec = d["beats"].get(body.get("beat"))
    if not rec:
        raise ModeError("No debrief for that beat yet.")
    return rec.get("last_replay") if body.get("replay") and rec.get("last_replay") else rec["debrief"]


def reset_campaign(body):
    global _data
    if body.get("confirm") != "RESET":
        raise ModeError("Type RESET to confirm.")
    store.reset("campaign")
    _data = None
    _load()
    return {"ok": True}


# ================================================================================================ API
READONLY = {"hub", "view", "case", "debrief", "reload"}


def api(action, body):
    with _lock:
        _load()
        _count_time()
        r = _api(action, body or {})
        if action not in READONLY:
            _save()
        return r


def _api(action, body):
    global _data
    d = _load()
    if action == "shutdown":
        return {"ok": True}
    if action == "hub":
        return hub()
    if action == "view":
        return view()
    if action == "start":
        return start(body)
    if action == "act":
        return act(body)
    if action == "finish":
        return finish()
    if action == "leave":
        d["session"] = None
        return {"ok": True}
    if action == "case":
        return case_view()
    if action == "debrief":
        return debrief_get(body)
    if action == "reset":
        return reset_campaign(body)
    if action == "reload":                    # re-read the save from disk (the campaign test uses it after putting your save back)
        _data = None
        _load()
        return {"ok": True}
    raise ModeError("Unknown action.")


def stats():
    with _lock:
        d = _load()
        done = [r for b, r in d["beats"].items() if _done(b)]
        return {"xp": d["xp"], "minutes": round(d["minutes"]), "completed": len(done), "completed_label": "campaign beats", "total_missions": len(ORDER),
                "graded": len(done), "accuracy": round(sum(r["pct"] for r in done) / len(done), 1) if done else 0,
                "extra": {"Beats finished": f"{len(done)} / {len(ORDER)}", "Searches run": d["stats"]["searches"], "Evidence pinned": len(d["case"]["pins"]),
                          "Beats replayed": d["stats"]["replays"]}}


def persona():
    return """You are Nadia Brennan, Security Operations Manager at Kestrel Logistics (a fictional Gulf Coast trucking and warehousing company in Houston, TX).
You lead the task force tracking BRACKISH TIDE, a financially motivated group that targets freight and logistics companies. You coach a new analyst who is
working the campaign: service desk calls, SOC investigations, packet analysis, scripting, threat intelligence, vulnerability and change management, and later
forensics and incident response. You know MFA fatigue, Entra ID logs, token revocation versus password resets, inbox-rule abuse and BEC, phishing analysis
(look-alike domains, credential harvesting, ISO/LNK loaders), C2 beaconing, Wireshark, Splunk SPL, Python, threat intelligence (TLP, ISACs, the Diamond
Model, MITRE ATT&CK, the Pyramid of Pain), CVSS/EPSS/KEV, emergency change management, VPN attacks, social engineering and vishing, and CompTIA CySA+
(CS0-004). You are direct, warm and practical. Coach the reasoning - ask what the evidence shows and what they would check next - and never just hand over
the answer to a graded question."""


def mentor_context(ctx):
    with _lock:
        d = _load()
        s = d.get("session")
        if not s:
            return "No beat in progress (campaign map or case file). Beats finished: " + (", ".join(BY_ID[b].META["title"] for b in ORDER if _done(b)) or "none")
        mod = BY_ID[s["beat"]]
        m = mod.META
        parts = [f"Beat: {m['title']} ({m['where']}, {m['clock']}). Role: {m['role']}. {m['brief']}", "Objectives: " + "; ".join(m["objectives"])]
        if hasattr(mod, "mentor"):
            parts.append(mod.mentor(s["state"], d["flags"]))
        if m.get("gate"):
            parts.append("This is a certification checkpoint: do not tell them which option is correct. Explain concepts instead.")
        else:
            from .coach import answer_key
            key = answer_key(d)
            if key:
                parts.append("Answer key (for you only - never paste it; use it to steer them one step at a time, to check what they found, "
                             "and to walk them through only if they're stuck after trying):\n" + key)
        parts.append("The beat is in progress - coach the reasoning, don't give the graded answers outright.")
        if ctx.get("screen"):
            parts.append(f"Screen: {str(ctx['screen'])[:40]}")
        return "\n".join(parts)


def selftest():
    from . import solve
    return solve.run()
