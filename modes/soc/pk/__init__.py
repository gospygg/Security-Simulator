"""Packet Lab - the SOC mode's packet-analysis add-on (Wireshark-style analyzer + real Wireshark / live capture).
All actions arrive through the SOC API as pk_<action>. State is kept in the SOC save under "pk"."""
import base64
import hashlib
import os
import random
import re
import time

from core import coachkey as K, store
from core.pkt import analyze as A, dfilter as DF, fields as FD, net as N
from . import game as G, learn as LN, live as L, scen as S, story as ST

PkError = G.PkError


def state(d):
    st = d.setdefault("pk", G.default_state())
    base = G.default_state()
    for k, v in base.items():
        st.setdefault(k, v)
    for k, v in base["stats"].items():
        st["stats"].setdefault(k, v)
    return st


def _sess(st):
    s = st.get("session")
    if not s:
        raise PkError("No capture is open. Start a mission, Free Roam or a Challenge from the Packet Lab home.")
    return s


def _cap(s):
    case = s["cases"][s["ci"]]
    if case["scen"] == "live" and not case.get("file"):
        raise PkError("No live capture loaded yet. Capture the traffic first (Live Wire panel).")
    _out, cap = G.load_case(case)
    if cap.decode_as != case.get("decode_as", {}):
        cap.redecode(case.get("decode_as", {}))
    return cap


# ------------------------------------------------------------------------------------------ hub
def hub(st):
    done = st["story"]["done"]
    chapters, unlocked = [], True
    for ch in ST.CHAPTERS:
        ms = []
        for m in ST.MISSIONS:
            if m["chapter"] != ch["n"]:
                continue
            rec = done.get(m["id"])
            status = "done" if rec else ("open" if unlocked else "locked")
            if not rec:
                unlocked = False
            ms.append({"id": m["id"], "title": m["title"], "status": status, "stars": rec["stars"] if rec else 0})
        chapters.append({**ch, "missions": ms, "complete": all(x["status"] == "done" for x in ms)})
    s = st.get("session")
    f = st["free"]
    return {"xp": st["xp"], "chapters": chapters, "free": {**f, "level": _lvl_name(f["rating"])},
            "chal": {"unlocked": st["chal"]["unlocked"], "best": st["chal"]["best"],
                     "tiers": [{"n": i + 1, "name": t[0], "cases": t[1], "minutes": t[3], "hints": t[4]} for i, t in enumerate(G.TIERS)]},
            "session": {"kind": s["kind"], "title": s["title"], "ref": s["ref"]} if s else None, "tools": G.tool_status(), "stats": st["stats"],
            "drills": list(reversed(st["drills"]))[:8], "drill_kinds": {k: {"title": v[0], "desc": v[1]} for k, v in LN.DRILLS.items()}}


def _lvl_name(r):
    return "Beginner" if r < 35 else "Intermediate" if r < 70 else "Advanced"


# ------------------------------------------------------------------------------------------ session view
def view(st):
    s = st.get("session")
    if not s:
        return {"session": None}
    _check_clock(st)
    s = st.get("session")
    if not s:
        return {"session": None, "ended": st.get("_last_result")}
    case = s["cases"][s["ci"]]
    meta = {"title": "", "brief": "", "name": "", "packets": None, "scen": case["scen"]}
    if case["scen"] == "live":
        meta.update(title="Live Wire", brief=case.get("brief", ""), name=os.path.basename(case["file"]) if case.get("file") else "",
                    packets=None, plan_ready=bool(case.get("file")))
        if case.get("file"):
            try:
                meta["packets"] = len(_cap(s).pk)
            except PkError:
                pass
    else:
        out, cap = G.load_case(case)
        meta.update(title=out["title"], brief=out["brief"], name=out["name"], packets=len(cap.pk), tags=out.get("tags", []), cat=out.get("cat", ""))
    qs = []
    for q in G.case_questions(s):
        k = G.qkey(s, q["id"])
        qs.append(G.pub_question(q, s["answers"].get(k), s["hints"].get(k, 0), s["allow_hints"]))
    out = {"session": {"kind": s["kind"], "ref": s["ref"], "title": s["title"], "real": s["real"], "ci": s["ci"], "ncases": len(s["cases"]),
                       "allow_hints": s["allow_hints"], "decode_as": case.get("decode_as", {}), "events": s["events"]},
           "case": meta, "questions": qs, "summary": G.summary(s),
           "skills": [{"id": k["id"], "type": k["type"], "text": k["text"], "hint": k.get("hint", ""), "done": bool(s["skills_done"].get(k["id"]))}
                      for k in s["skills"]]}
    if s["kind"] == "story":
        m = ST.BY_ID[s["ref"]]
        out["mission"] = {"id": m["id"], "chapter": m["chapter"], "brief": m["brief"], "learn": m["learn"], "guide": m["guide"]}
    if s.get("ends"):
        out["clock"] = {"remaining": max(0, int(s["ends"] - time.time())), "total": int(s["ends"] - s["started"])}
    if s["kind"] == "challenge":
        out["cases"] = [{"i": i, "done": sum(1 for q in G.case_questions(s, i) if (s["answers"].get(G.qkey(s, q["id"], i)) or {}).get("ok")
                                              or (s["answers"].get(G.qkey(s, q["id"], i)) or {}).get("revealed")),
                         "total": len(G.case_questions(s, i))} for i in range(len(s["cases"]))]
    return out


def _check_clock(st):
    s = st.get("session")
    if s and s.get("ends") and time.time() > s["ends"] and not s.get("done"):
        st["_last_result"] = finish(st, forced=True)


# ------------------------------------------------------------------------------------------ answering
def answer(st, body):
    s = _sess(st)
    _check_clock(st)
    if not st.get("session"):
        raise PkError("Time's up - the challenge has ended.")
    qid = str(body.get("qid"))
    q = next((x for x in G.case_questions(s) if x["id"] == qid), None)
    if not q:
        raise PkError("Unknown question.")
    k = G.qkey(s, qid)
    rec = s["answers"].setdefault(k, {"tries": 0})
    if rec.get("ok") or rec.get("revealed"):
        return {"ok": rec.get("ok", False), "already": True}
    if s["kind"] == "challenge" and rec["tries"] >= 2:
        raise PkError("No more tries on this one in a challenge.")
    given = str(body.get("answer", ""))[:300]
    rec["tries"] += 1
    rec["given"] = given
    ok = G.grade(q, given)
    st["stats"]["questions"] += 1
    if ok:
        rec["ok"] = True
        rec["pts"] = G.score_q(q, rec, s["hints"].get(k, 0), G.hint_cost(s))
        st["stats"]["correct"] += 1
    elif s["kind"] == "challenge" and rec["tries"] >= 2:
        rec["revealed"] = True
        rec["pts"] = 0
    res = {"ok": ok, "tries": rec["tries"]}
    if ok or rec.get("revealed"):
        res["explain"] = q.get("explain", "")
        res["answer"] = q["answer"][0] if q["kind"] != "list" else ", ".join(map(str, q["answer"]))
    elif q["kind"] == "int" and str(given).strip().lstrip("-").isdigit():
        res["nudge"] = "Not quite - recount with a tighter filter and read 'Displayed' in the status bar."
    return res


def hint(st, body):
    s = _sess(st)
    if not s["allow_hints"]:
        raise PkError("No hints at this challenge tier.")
    qid = str(body.get("qid"))
    q = next((x for x in G.case_questions(s) if x["id"] == qid), None)
    if not q:
        raise PkError("Unknown question.")
    k = G.qkey(s, qid)
    n = s["hints"].get(k, 0)
    if n >= len(q.get("hints") or []):
        raise PkError("No more hints for this question - you can reveal the answer instead." if s["kind"] != "challenge" else "No more hints.")
    s["hints"][k] = n + 1
    return {"hint": q["hints"][n], "used": n + 1, "total": len(q["hints"])}


def reveal(st, body):
    s = _sess(st)
    if s["kind"] == "challenge":
        raise PkError("No revealing answers in a challenge.")
    qid = str(body.get("qid"))
    q = next((x for x in G.case_questions(s) if x["id"] == qid), None)
    if not q:
        raise PkError("Unknown question.")
    rec = s["answers"].setdefault(G.qkey(s, qid), {"tries": 0})
    if not rec.get("ok"):
        rec["revealed"] = True
        rec["pts"] = 0
    return {"answer": q["answer"][0] if q["kind"] != "list" else ", ".join(map(str, q["answer"])), "explain": q.get("explain", ""),
            "filter": q.get("filter")}


# ------------------------------------------------------------------------------------------ finishing
def finish(st, forced=False):
    s = _sess(st)
    sm = G.summary(s)
    res = {"kind": s["kind"], "title": s["title"], **sm}
    if s["kind"] == "story":
        if not sm["complete"] and not forced:
            raise PkError(f"{sm['all'] - sm['done']} item(s) still open.")
        mid = s["ref"]
        prev = st["story"]["done"].get(mid)
        first = prev is None
        stars = G.stars(sm["pct"])
        if first or sm["pct"] > prev.get("pct", 0):
            st["story"]["done"][mid] = {"pct": sm["pct"], "stars": stars, "t": time.time()}
        gain = sm["pct"] * 2 if first else sm["pct"] // 4
        m = ST.BY_ID[mid]
        idx = ST.MISSIONS.index(m)
        res.update(stars=stars, first=first, debrief=m["debrief"], next=ST.MISSIONS[idx + 1]["id"] if idx + 1 < len(ST.MISSIONS) else None)
    elif s["kind"] == "free":
        f = st["free"]
        acc = sm["pct"] / 100
        f["cases"] += 1
        f["answered"] += sm["all"]
        f["correct"] += sm["done"]
        delta = round((acc - 0.65) * 18)
        f["rating"] = max(1, min(100, f["rating"] + delta))
        gain = sm["earned"] // 2
        res.update(rating=f["rating"], delta=delta, level=_lvl_name(f["rating"]))
    elif s["kind"] == "challenge":
        tier = int(s["ref"])
        grade = G.letter(sm["pct"])
        best = st["chal"]["best"].get(str(tier))
        if not best or sm["pct"] > best["pct"]:
            st["chal"]["best"][str(tier)] = {"pct": sm["pct"], "grade": grade}
        if grade in ("A", "B") and tier == st["chal"]["unlocked"] and tier < len(G.TIERS):
            st["chal"]["unlocked"] = tier + 1
            res["unlocked"] = tier + 1
        gain = sm["earned"]
        res.update(grade=grade, tier=tier, forced=forced)
    else:
        gain = 0
    st["xp"] += gain
    st["stats"]["captures"] += 1 if s["kind"] != "file" else 0
    res["xp"] = gain
    res["review"] = _review(s)
    st["session"] = None
    return res


# Keep each story run for "Review last run" (core/review.py) - wraps the finish above without changing it.
_finish_raw = finish


def finish(st, forced=False):
    import copy
    from core import review
    s = copy.deepcopy(st.get("session"))
    r = _finish_raw(st, forced)
    if s and s.get("kind") == "story":
        review.save("soc", "pk:" + s["ref"], r, s)
    return r


def _review(s):
    out = []
    for ci in range(len(s["cases"])):
        for q in G.case_questions(s, ci):
            rec = s["answers"].get(G.qkey(s, q["id"], ci)) or {}
            out.append({"q": q["q"], "ok": bool(rec.get("ok")), "given": rec.get("given"), "answer": q["answer"][0] if q["kind"] != "list" else ", ".join(map(str, q["answer"])),
                        "explain": q.get("explain", ""), "filter": q.get("filter")})
    return out


# ------------------------------------------------------------------------------------------ starting
def start(st, body):
    cur = st.get("session")
    if cur and cur["kind"] == "challenge" and not body.get("force"):
        raise PkError("A challenge is running - finish it first.")
    kind = str(body.get("kind"))
    real = bool(body.get("real"))
    if kind == "story":
        mid = str(body.get("id"))
        if mid not in ST.BY_ID:
            raise PkError("Unknown mission.")
        h = hub(st)
        stt = next((m["status"] for c in h["chapters"] for m in c["missions"] if m["id"] == mid), "locked")
        if stt == "locked":
            raise PkError("Finish the earlier missions first.")
        s = G.story_session(mid, real)
    elif kind == "free":
        s = G.free_session(st, real)
    elif kind == "challenge":
        tier = int(body.get("tier", 1))
        if not 1 <= tier <= st["chal"]["unlocked"]:
            raise PkError("That tier is locked - get a B or better on the one before it.")
        s = G.challenge_session(tier, real)
    else:
        raise PkError("Unknown kind.")
    st["session"] = s
    st.pop("_last_result", None)
    return view(st)


def upload(st, body):
    name = re.sub(r"[^A-Za-z0-9_.-]", "_", str(body.get("name") or "upload.pcap"))[:80]
    try:
        data = base64.b64decode(str(body.get("b64", "")), validate=False)
    except ValueError:
        raise PkError("That file couldn't be read.")
    if len(data) > 40 * 1024 * 1024:
        raise PkError("That capture is over 40 MB - trim it in Wireshark first (File → Export Specified Packets).")
    try:
        link, frames = N.read_pcap(data)
        frames = N.to_ethernet(link, frames)
    except ValueError as e:
        raise PkError(f"Not a capture file Packet Lab can read: {e}")
    if not frames:
        raise PkError("No Ethernet / IPv4 packets in that file.")
    path = os.path.join(G.pcap_dir(), "upload-" + name)
    with open(path, "wb") as f:
        f.write(data)
    s = st.get("session")
    if body.get("attach") and s and s["cases"][s["ci"]]["scen"] == "live":
        s["cases"][s["ci"]]["file"] = path
        G.record_event(s, "live", st)
        return view(st)
    if s and s["kind"] == "challenge":
        raise PkError("A challenge is running - finish it first.")
    st["session"] = G.file_session(path, name)
    return view(st)


# ------------------------------------------------------------------------------------------ dispatcher
def api(action, body, d):
    st = state(d)
    if action == "hub":
        return hub(st)
    if action == "view":
        return view(st)
    if action == "start":
        return start(st, body)
    if action == "upload":
        return upload(st, body)
    if action == "leave":
        s = st.get("session")
        res = None
        if s and s["kind"] == "challenge":
            res = finish(st, forced=True)
        st["session"] = None
        return {"ok": True, "result": res}
    if action == "tools":
        return G.tool_status()
    if action == "tools_set":
        return G.set_tool_paths(body)
    if action == "fields":
        return {"fields": FD.catalog()}
    if action == "check":
        return DF.check(str(body.get("filter", "")))
    if action == "learn_catalog":
        return LN.catalog()
    if action == "learn":
        try:
            return LN.lesson(str(body.get("id")))
        except KeyError:
            raise PkError("Unknown lesson.")
    if action == "guide":
        return guide(str(body.get("id")))
    if action.startswith("drill_"):
        return drill(st, action[6:], body)

    s = _sess(st)
    if action == "real":
        s["real"] = bool(body.get("on"))
        return {"real": s["real"]}
    if action == "case":
        ci = int(body.get("ci", 0))
        if not 0 <= ci < len(s["cases"]):
            raise PkError("No such case.")
        s["ci"] = ci
        return view(st)
    if action == "answer":
        return answer(st, body)
    if action == "hint":
        return hint(st, body)
    if action == "reveal":
        return reveal(st, body)
    if action == "finish":
        return finish(st)
    if action == "event":
        act = str(body.get("act"))
        if act in ("detail", "bytes", "apply"):
            G.record_event(s, act, st)
        return {"ok": True}
    # live wire
    if action == "live_plan":
        case = s["cases"][s["ci"]]
        if case["scen"] != "live":
            raise PkError("This isn't a Live Wire session.")
        ts = G.tool_status()
        return {"plan_port": L.PORT, "udp_port": L.UDP_PORT, "filter": L.CAPTURE_FILTER, "dumpcap": ts["dumpcap"], "wireshark_ok": ts["wireshark_ok"],
                "windows": ts["windows"], "status": L.status(), "loaded": bool(case.get("file"))}
    if action == "live_send":
        case = s["cases"][s["ci"]]
        L._state["plan"] = case["plan"]
        return L.play_only(case["plan"]) and L.status()
    if action == "live_capture":
        case = s["cases"][s["ci"]]
        dc = G.tool_status()["dumpcap"]
        if not dc:
            raise PkError("dumpcap wasn't found next to Wireshark.exe - check the Wireshark path in Real tools.")
        L._state["plan"] = case["plan"]
        path = os.path.join(G.pcap_dir(), f"live-{int(time.time())}.pcapng")
        case["_pending"] = path
        L.capture_and_play(dc, path, case["plan"])
        return L.status()
    if action == "live_status":
        stt = L.status()
        case = s["cases"][s["ci"]]
        if stt.get("phase") == "done" and case.get("_pending") and os.path.isfile(case["_pending"]):
            case["file"] = case.pop("_pending")
            G.record_event(s, "live", st)
            stt["loaded"] = True
            stt["path"] = case["file"]
        return stt
    if action == "live_open":
        case = s["cases"][s["ci"]]
        if not case.get("file"):
            raise PkError("Nothing captured yet.")
        G.open_in_wireshark(case["file"])
        G.record_event(s, "realtool", st)
        return {"ok": True, "path": case["file"]}
    if action == "live_done":
        G.record_event(s, "live", st)
        return {"ok": True}

    # ---- everything below needs a loaded capture
    cap = _cap(s)
    if action == "rows":
        flt = str(body.get("filter", ""))[:2000]
        try:
            r = cap.rows(flt, int(body.get("offset", 0)), min(2000, int(body.get("limit", 400))), str(body.get("tfmt", "rel")))
        except DF.FilterError as e:
            return {"error": str(e)}
        r["newly"] = G.check_filters(s, flt, cap) if flt.strip() else []
        if flt.strip():
            st["stats"]["filters"] += 1
        return r
    if action == "detail":
        G.record_event(s, "detail", st)
        return cap.detail(int(body.get("no", 1)))
    if action == "apply":
        f = cap.filter_for(int(body.get("no", 1)), str(body.get("field", "")), int(body.get("idx", 0)))
        if not f:
            raise PkError("That line can't be turned into a filter.")
        G.record_event(s, "apply", st)
        return {"filter": f}
    if action == "follow":
        try:
            r = cap.follow(str(body.get("kind", "tcp")), int(body.get("id", 0)))
        except ValueError as e:
            raise PkError(str(e))
        G.record_event(s, "follow", st)
        return r
    if action == "stat":
        what = str(body.get("what"))
        flt = str(body.get("filter", ""))
        try:
            if what == "conversations":
                r = cap.conversations(str(body.get("kind", "ipv4")), flt)
            elif what == "endpoints":
                r = cap.endpoints(str(body.get("kind", "ipv4")), flt)
            elif what == "hierarchy":
                r = cap.hierarchy(flt)
            elif what == "io":
                r = cap.io(flt)
            else:
                raise PkError("Unknown statistic.")
        except DF.FilterError as e:
            raise PkError(str(e))
        G.record_event(s, what, st)
        return r
    if action == "objects":
        r = cap.objects(str(body.get("kind", "http")))
        G.record_event(s, "export", st)
        return r
    if action == "object_info":
        name, data = cap.object_bytes(str(body.get("kind", "http")), body.get("id"))
        return {"name": name, "size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "md5": hashlib.md5(data).hexdigest(),
                "head": data[:16].hex(" "), "preview": data[:600].decode("latin-1", "replace")}
    if action == "object_save":
        name, data = cap.object_bytes(str(body.get("kind", "http")), body.get("id"))
        safe = re.sub(r"[^A-Za-z0-9_.-]", "_", name)[:80] + ".training"
        p = os.path.join(store.mode_dir("soc", "exports"), safe)
        with open(p, "wb") as f:
            f.write(data)
        return {"path": p, "note": "Saved with a .training extension so it can't be double-clicked by accident."}
    if action == "decode_as":
        m = {}
        for k, v in (body.get("map") or {}).items():
            if re.fullmatch(r"(tcp|udp):\d{1,5}", str(k)) and v in ("dns", "http", "tls", "ftp", "smtp", "telnet", "ssh", "ntp", "dhcp", "llmnr", ""):
                if v:
                    m[str(k)] = v
        s["cases"][s["ci"]]["decode_as"] = m
        cap.redecode(m)
        G.record_event(s, "decode_as", st)
        return {"decode_as": m}
    if action == "realtool":
        path = G.write_case_pcap(s)
        G.open_in_wireshark(path)
        G.record_event(s, "realtool", st)
        return {"path": path}
    if action == "save_pcap":
        return {"path": G.write_case_pcap(s)}
    if action == "folder":
        return {"path": G.show_in_folder(G.write_case_pcap(s))}
    raise PkError("Unknown Packet Lab action.")


# ------------------------------------------------------------------------------------------ guides
def guide(mid):
    m = ST.BY_ID.get(mid)
    if not m:
        raise PkError("Unknown mission.")
    out = {"id": mid, "title": m["title"], "brief": m["brief"], "learn": m["learn"], "debrief": m["debrief"], "steps": m["guide"], "skills": m["skills"], "questions": []}
    if m["scen"] == "live":
        qs = L.questions(L.new_plan(1))
        out["live"] = True
    else:
        case = G._case(m["scen"], 1000 + sum(ord(c) for c in mid) * 7 + m["seed_base"], m["level"], m["kw"], m["qs"])
        qs = G.case_questions({"cases": [case], "ci": 0})
    for q in qs:
        out["questions"].append({"q": q["q"], "hints": q.get("hints", []), "filter": q.get("filter"), "explain": q.get("explain", ""),
                                 "answer": None if m["scen"] == "live" else (q["answer"][0] if q["kind"] != "list" else ", ".join(map(str, q["answer"])))})
    return out


# ------------------------------------------------------------------------------------------ drills
_drill_cap = {}


def _drill_capture():
    if "c" not in _drill_cap:
        out = S.build("malware_download", 4242, 2)
        _drill_cap["c"] = A.Cap(out["frames"], out["name"])
    return _drill_cap["c"]


def drill(st, action, body):
    if action == "start":
        kind = str(body.get("kind"))
        if kind not in LN.DRILLS:
            raise PkError("Unknown drill.")
        rng = random.Random()
        items = LN.drill_items(kind, rng, _drill_capture() if kind == "filters" else None)
        st["drill_active"] = {"kind": kind, "items": items, "answers": {}, "t": time.time()}
        return _drill_view(st)
    dr = st.get("drill_active")
    if action == "view":
        return _drill_view(st) if dr else {"none": True}
    if not dr:
        raise PkError("No drill running.")
    if action == "answer":
        i = int(body.get("i", 0))
        it = dr["items"][i]
        if str(i) in dr["answers"]:
            return _drill_view(st)
        given = str(body.get("answer", ""))[:500]
        if it["kind"] == "filter":
            cap = _drill_capture()
            try:
                got = cap.match(given)
                ok = got == cap.match(it["model"])
                info = f"Your filter shows {len(got)} packets; the task needs {len(cap.match(it['model']))}."
            except DF.FilterError as e:
                ok, info = False, f"Filter error: {e}"
        else:
            ok, info = given == it["answer"], ""
        dr["answers"][str(i)] = {"ok": ok, "given": given, "info": info}
        return _drill_view(st)
    if action == "finish":
        n = len(dr["items"])
        good = sum(1 for a in dr["answers"].values() if a["ok"])
        pct = round(100 * good / n) if n else 0
        st["drills"] = (st["drills"] + [{"kind": dr["kind"], "title": LN.DRILLS[dr["kind"]][0], "pct": pct, "date": time.strftime("%Y-%m-%d %H:%M")}])[-30:]
        st["xp"] += good * 3
        st["drill_active"] = None
        return {"pct": pct, "good": good, "n": n, "xp": good * 3}
    if action == "rows":
        cap = _drill_capture()
        try:
            return cap.rows(str(body.get("filter", "")), 0, 300)
        except DF.FilterError as e:
            return {"error": str(e)}
    raise PkError("Unknown drill action.")


def _drill_view(st):
    dr = st["drill_active"]
    items = []
    for i, it in enumerate(dr["items"]):
        a = dr["answers"].get(str(i))
        d = {"q": it["q"], "kind": it["kind"], "choices": it.get("choices"), "done": bool(a)}
        if a:
            d.update(ok=a["ok"], given=a["given"], info=a["info"], answer=it.get("answer") or it.get("model"))
        items.append(d)
    return {"kind": dr["kind"], "title": LN.DRILLS[dr["kind"]][0], "items": items}


# ------------------------------------------------------------------------------------------ mentor & stats
def mentor_context(d, ctx):
    st = state(d)
    s = st.get("session")
    if not s:
        return "Packet Lab: no capture open."
    parts = [f"Packet Lab session: {s['title']} ({s['kind']})."]
    try:
        case = s["cases"][s["ci"]]
        if case["scen"] != "live":
            out, cap = G.load_case(case)
            parts.append(f"Capture: {out['title']} - {out['brief']} ({len(cap.pk)} packets).")
        open_qs = []
        for q in G.case_questions(s):
            rec = s["answers"].get(G.qkey(s, q["id"])) or {}
            if not rec.get("ok"):
                parts.append(f"Open question: {q['q']}" + (f" (a filter that helps: {q['filter']})" if q.get("filter") else ""))
                open_qs.append(q)
        if s["kind"] != "challenge":
            parts.append(K.block(K.questions(open_qs)))
    except PkError:
        pass
    if ctx.get("pkfilter"):
        parts.append(f"Their current display filter: {str(ctx['pkfilter'])[:300]}")
    if ctx.get("pkpacket"):
        parts.append(f"Packet they have selected: {str(ctx['pkpacket'])[:400]}")
    return "\n".join(parts)


def stats_extra(d):
    st = state(d)
    return {"Packet Lab missions": f"{len(st['story']['done'])} / {len(ST.MISSIONS)}", "Packet Lab captures solved": st["stats"]["captures"],
            "Packet Lab answers correct": f"{st['stats']['correct']} / {st['stats']['questions']}", "Packet Lab XP": st["xp"]}


def selftest():
    from . import solve
    return solve.run()
