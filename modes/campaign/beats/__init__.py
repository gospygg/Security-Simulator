"""The campaign's acts and beats, in order. Each beat is a module (see ../__init__.py for the interface)."""
from . import p1, p2, a1, a2, a3, a4, a5, a6, a7, a8

ACTS = [
    {"id": "prologue", "title": "Prologue", "name": "Slack Water", "blurb": "Monday, 5 October. A dispatcher's phone won't stop buzzing.", "beats": ["p1", "p2"]},
    {"id": "act1", "title": "Act 1", "name": "Low Tide", "blurb": "Tuesday to Friday. The phishing wave, the vishing call, the loader and the VPN.",
     "beats": ["a1", "a2", "a3", "a4", "a5", "a6", "a7", "a8"]},
    {"id": "act2", "title": "Act 2", "name": "Undertow", "blurb": "Persistence and spread across the domain.", "beats": [], "soon": True},
    {"id": "act3", "title": "Act 3", "name": "Riptide", "blurb": "The insider selling manifests.", "beats": [], "soon": True},
    {"id": "act4", "title": "Act 4", "name": "Storm Surge", "blurb": "Ransomware in hurricane season.", "beats": [], "soon": True},
    {"id": "epilogue", "title": "Epilogue", "name": "Clear Water", "blurb": "The report, the board and the final certification.", "beats": [], "soon": True},
]
MODULES = [p1, p2, a1, a2, a3, a4, a5, a6, a7, a8]
BY_ID = {m.META["id"]: m for m in MODULES}
ORDER = [b for a in ACTS for b in a["beats"]]
assert sorted(ORDER) == sorted(BY_ID), "every beat module must be in an act, and every act's beat must have a module"
