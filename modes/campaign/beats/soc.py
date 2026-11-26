"""Shared logic for SOC beats (the generic SOC desk): search, threat-intel lookups, response actions and the report."""
from ..util import fmt, search


def desk(st, alert, facts, context, indexes, default_q, actions, report_fields, intel_note="", hint="", days=1):
    return {"alert": alert | {"_t": fmt(alert["time"])}, "facts": facts, "context": context, "indexes": indexes, "default_q": default_q, "hint": hint,
            "range": "Last 24 hours" if days == 1 else f"Last {days} days",
            "history": st.get("history", [])[-15:], "intel_log": st.get("intel", []), "intel_note": intel_note,
            "actions": [{"id": a, "label": l, "what": w, "done": a in st.get("actions", []), "out": st.get("action_out", {}).get(a)} for a, l, w in actions],
            "report": {"fields": report_fields, "values": st.get("answers") or {}, "submit": "Submit the case report"}}


def act(st, op, body, events_fn, now, intel, actions, outcome_fn, answer_keys, days=1):
    if op == "search":
        return search(events_fn(), body.get("q"), now, st, days)
    if op == "intel":
        q = str(body.get("ioc", "")).strip().lower()
        hit = intel.get(q)
        res = {"ioc": q, "hit": bool(hit)}
        if hit:
            res.update(actor=hit[0], tlp=hit[1], source=hit[2], text=hit[3])
        st.setdefault("intel", []).append(res)
        return res
    if op == "respond":
        a = body.get("action")
        if a not in [x[0] for x in actions]:
            raise ValueError("Unknown action.")
        acts = st.setdefault("actions", [])
        if a in acts:
            raise ValueError("Already done.")
        acts.append(a)
        st.setdefault("action_out", {})[a] = outcome_fn(a)
        return None
    if op == "answers":
        st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k in answer_keys}
        return {"ok": True}
    raise ValueError("Unknown action.")
