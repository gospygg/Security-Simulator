"""Finds the real Wireshark and Autopsy for "Real tool" mode, wherever they're installed.

Order: a path the player saved in a mode's Real tools page, then the game's own apps folder, then the normal Windows install folders
(Wireshark: Program Files\\Wireshark; Autopsy: Program Files\\Autopsy-<version>, newest version first). So a player who already has
them installed normally doesn't need to set anything.
Returns {"path", "found", "where"} - where is "saved path", "game folder", "installed" or "" (not found; path is then the apps-folder default).
"""
import glob
import os
import re

from core import store

DOWNLOADS = {"wireshark": "https://www.wireshark.org/download.html", "autopsy": "https://www.autopsy.com/download/"}


def _program_dirs():
    out = []
    for v in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)"):
        p = os.environ.get(v)
        if p and p not in out:
            out.append(p)
    if not out and os.name == "nt":
        out = [r"C:\Program Files", r"C:\Program Files (x86)"]
    return out


def _version_key(path):
    m = re.search(r"Autopsy-(\d+)\.(\d+)\.(\d+)", path)
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)


def _find(key, default, installed):
    saved = store.settings().get(key + "_path") or ""
    if saved:
        return {"path": saved, "found": os.path.isfile(saved), "where": "saved path"}
    if os.path.isfile(default):
        return {"path": default, "found": True, "where": "game folder"}
    for p in installed:
        if os.path.isfile(p):
            return {"path": p, "found": True, "where": "installed"}
    return {"path": default, "found": False, "where": ""}


def wireshark():
    default = os.path.join(store.APP_DIR, "apps", "Wireshark", "Wireshark.exe")
    return _find("wireshark", default, [os.path.join(d, "Wireshark", "Wireshark.exe") for d in _program_dirs()])


def autopsy():
    default = os.path.join(store.APP_DIR, "apps", "Autopsy", "bin", "autopsy64.exe")
    cands = []
    for d in _program_dirs():
        cands += glob.glob(os.path.join(d, "Autopsy-*", "bin", "autopsy64.exe"))
    return _find("autopsy", default, sorted(cands, key=_version_key, reverse=True))
