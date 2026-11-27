"""The campaign's acts and beats, in order. Each beat is a module (see ../__init__.py for the interface)."""
from . import p1, p2, a1, a2, a3, a4, a5, a6, a7, a8, b1, b2, b3, b4, b5, b6, b7, b8, b9, c1, c2, c3, c4, c5, c6, c7, c8, c9, d1, d2, d3, d4, d5, d6, d7, d8, d9, e1, e2, e3

ACTS = [
    {"id": "prologue", "title": "Prologue", "name": "Slack Water", "blurb": "Monday, 5 October. A dispatcher's phone won't stop buzzing.", "beats": ["p1", "p2"]},
    {"id": "act1", "title": "Act 1", "name": "Low Tide", "blurb": "Tuesday to Friday. The phishing wave, the vishing call, the loader and the VPN.",
     "beats": ["a1", "a2", "a3", "a4", "a5", "a6", "a7", "a8"]},
    {"id": "act2", "title": "Act 2", "name": "Undertow", "blurb": "Monday to Saturday. The hunt, the sweep, the clean-up, the portal, the eviction.",
     "beats": ["b1", "b2", "b3", "b4", "b5", "b6", "b7", "b8", "b9"]},
    {"id": "act3", "title": "Act 3", "name": "Riptide", "blurb": "Monday to Saturday. Manifests for sale, an insider, an interview, and a buyer with plans.",
     "beats": ["c1", "c2", "c3", "c4", "c5", "c6", "c7", "c8", "c9"]},
    {"id": "act4", "title": "Act 4", "name": "Storm Surge", "blurb": "A hurricane, and ransomware in its shadow. Recovery, communication, the board.",
     "beats": ["d1", "d2", "d3", "d4", "d5", "d6", "d7", "d8", "d9"]},
    {"id": "epilogue", "title": "Epilogue", "name": "Clear Water", "blurb": "The whole story written up, the board's last session, and the final certification.",
     "beats": ["e1", "e2", "e3"]},
]
MODULES = [p1, p2, a1, a2, a3, a4, a5, a6, a7, a8, b1, b2, b3, b4, b5, b6, b7, b8, b9, c1, c2, c3, c4, c5, c6, c7, c8, c9, d1, d2, d3, d4, d5, d6, d7, d8, d9, e1, e2, e3]
BY_ID = {m.META["id"]: m for m in MODULES}
ORDER = [b for a in ACTS for b in a["beats"]]
assert sorted(ORDER) == sorted(BY_ID), "every beat module must be in an act, and every act's beat must have a module"
