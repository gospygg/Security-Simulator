"""The mentor's private answer key for the beat in progress.

It replays the self-test's model play for the current beat against a copy of the save (nothing is submitted), and turns what that play
would enter into "question -> answer" lines. The mentor uses them to steer the trainee step by step and to check their reasoning; the
rules tell it never to paste them. Checkpoints (gated beats) get no key at all.
"""
import copy

from core import coachkey as K

from .beats import BY_ID


class _Recorder:
    def __init__(self, data):
        self._data = data
        self.calls = []

    def api(self, action, body):
        self.calls.append((action, body))
        return {}


def _fields(node, out):
    if isinstance(node, dict):
        if node.get("id") and node.get("type") in ("text", "textarea", "radio", "select", "checks", "code"):
            out[node["id"]] = node
        for v in node.values():
            _fields(v, out)
    elif isinstance(node, list):
        for v in node:
            _fields(v, out)
    return out


def _ids(node, out):
    """Every node with an id and something readable, e.g. reply buttons and response actions."""
    if isinstance(node, dict):
        txt = node.get("label") or node.get("text") or node.get("title")
        if isinstance(node.get("id"), str) and isinstance(txt, str):
            out.setdefault(node["id"], txt)
        for v in node.values():
            _ids(v, out)
    elif isinstance(node, list):
        for v in node:
            _ids(v, out)
    return out


def _show(field, v):
    if isinstance(v, list):
        opts = {o["id"]: o["text"] for o in field.get("options", []) if isinstance(o, dict)} if field else {}
        return "; ".join(opts.get(x, str(x)) for x in v)
    return str(v)


def answer_key(data):
    """Lines for the beat in progress, or '' (no beat, a checkpoint, or the replay failed)."""
    s = data.get("session")
    if not s:
        return ""
    mod = BY_ID[s["beat"]]
    if mod.META.get("gate"):
        return ""
    from . import solve
    rec = _Recorder(copy.deepcopy(data))
    try:
        solve.PLAY[s["beat"]](rec, {})
        view = mod.view(s["state"], data["flags"], data)
        fields, names = _fields(view, {}), _ids(view, {})
    except Exception:
        return ""
    out, code = [], ""
    for action, body in rec.calls:
        op = body.get("op")
        if op == "answers":
            for k, v in body["values"].items():
                f = fields.get(k)
                label = (f or {}).get("label", k)
                if (f or {}).get("type") == "textarea":
                    out.append(f"{label}: free text - a good answer covers: {_show(f, v)}")
                else:
                    out.append(f"{label} -> {_show(f, v)}")
        elif op == "run":
            out.append("Write the script one move at a time: read the input files, find the values, collect them, print them exactly as asked")
            code = "A working script for the script desk:\n```python\n" + body.get("code", "").strip() + "\n```"
        elif op in ("respond", "account", "say", "obj_act"):
            what = body.get("action") or body.get("id") or ""
            what = names.get(what, what)
            verb = {"say": "Say", "respond": "Response action", "account": "Account action", "obj_act": "Action"}[op]
            out.append(f"{verb}: {body.get('obj', '') + ' - ' if body.get('obj') else ''}{what}")
        elif op == "ticket":
            out.append("Ticket: " + "; ".join(f"{k}={v}" for k, v in body.get("values", {}).items()))
        elif op not in (None,):
            out.append(f"{op}: " + ", ".join(f"{k}={v}" for k, v in body.items() if k != "op"))
    return K.block(out, code)
