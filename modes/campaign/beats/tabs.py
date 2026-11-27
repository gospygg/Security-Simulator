"""Shared logic for the tabbed desk (directory, web testing, forensic timeline): record tables, documents, directory objects with actions,
a request editor, and the report. The browser side is static/campaign/desk_tabs.js."""


def records(id, label, title, cols, rows, note=""):
    """rows: [{"cells": [...], "detail": str | [[k, v]], "pin": str, "bad": bool}]"""
    return {"id": id, "label": label, "kind": "records", "title": title, "note": note, "cols": cols, "rows": rows}


def docs(id, label, items):
    return {"id": id, "label": label, "kind": "docs", "docs": items}


def objects(id, label, title, cols, rows, st, note=""):
    """rows: [{"id", "cells", "detail": [[k, v]], "actions": [(aid, label, what)]}] - done actions come from st["obj_acts"]."""
    done = set(st.get("obj_acts", []))
    return {"id": id, "label": label, "kind": "objects", "title": title, "note": note, "cols": cols,
            "rows": [r | {"actions": [{"id": a, "label": l, "what": w, "done": f"{r['id']}:{a}" in done} for a, l, w in r.get("actions", [])]} for r in rows]}


def obj_act(st, body, valid):
    """valid: set of 'object:action' strings that exist."""
    k = f"{body.get('obj')}:{body.get('action')}"
    if k not in valid:
        raise ValueError("Unknown action.")
    acts = st.setdefault("obj_acts", [])
    if k in acts:
        raise ValueError("Already done.")
    acts.append(k)


def report(st, fields, submit):
    return {"fields": fields, "values": st.get("answers") or {}, "submit": submit}


def answers(st, body, keys):
    st["answers"] = {k: v for k, v in (body.get("values") or {}).items() if k in keys}
    return {"ok": True}


def did(st, obj, action):
    return f"{obj}:{action}" in (st.get("obj_acts") or [])
