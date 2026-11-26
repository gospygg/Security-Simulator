"""Shared logic for service-desk beats (the generic helpdesk desk): the call, account actions and the ticket."""


def call_view(st, calls, opener, caller):
    """calls: [(id, you, them, kind)]. Returns the call part of the desk."""
    said = st.get("said", [])
    by = {c[0]: c for c in calls}
    return {"caller": caller, "open": opener,
            "transcript": [{"you": by[k][1], "them": by[k][2]} for k in said],
            "lines": [{"id": c[0], "text": c[1], "kind": c[3], "used": c[0] in said,
                       "off": c[0] in said or (c[3] == "advise" and any(by[x][3] == "advise" for x in said))} for c in calls]}


def say(st, calls, body, after=None):
    by = {c[0]: c for c in calls}
    k = body.get("id")
    said = st.setdefault("said", [])
    if k not in by:
        raise ValueError("Unknown line.")
    if k in said:
        raise ValueError("You've already said that.")
    if by[k][3] == "advise" and any(by[x][3] == "advise" for x in said):
        raise ValueError("You've already given your advice.")
    said.append(k)
    if after:
        after(k)


def account(st, actions, body, allowed, why):
    a = body.get("action")
    if a not in [x[0] for x in actions]:
        raise ValueError("Unknown action.")
    if not allowed:
        raise ValueError(why)
    acts = st.setdefault("actions", [])
    if a in acts:
        raise ValueError("Already done.")
    acts.append(a)


def ticket(st, body, keys):
    t = st.setdefault("ticket", {})
    for k, v in (body.get("values") or {}).items():
        if k in keys:
            t[k] = str(v)[:3000]
    return {"ok": True}
