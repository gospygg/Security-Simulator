"""Mode registry. Each mode is a self-contained package: its own data, saves, learning, mentor persona and UI.

A mode package exposes:
  META      {"id", "name", "icon", "tagline", "status": "ready" | "building" | "soon"}
  api(action, body)  -> dict      everything the mode's UI calls (/api/<mode>/<action>)
  stats()            -> dict      numbers for the Stats page
  persona()          -> str       the mode's AI mentor
  mentor_context(body) -> str     what the mentor should know about the current screen
"""
from . import campaign, soc, script, academy, appsec, helpdesk, vuln, forensics, ir, examprep

PLANNED = [
    {"id": "campaign", "name": "Campaign", "icon": "🌊", "tagline": "BRACKISH TIDE - one story across every desk; your choices carry forward", "status": "ready"},
    {"id": "soc", "name": "SOC Analyst", "icon": "🛡️", "tagline": "Monitor, triage, investigate, escalate - plus Packet Lab (Wireshark)", "status": "ready"},
    {"id": "script", "name": "Script Lab", "icon": "⌨️", "tagline": "Python, Bash and PowerShell for security work", "status": "ready"},
    {"id": "academy", "name": "Python Academy", "icon": "🐍", "tagline": "Python from zero, aimed at security scripting - lessons, drills and projects", "status": "ready"},
    {"id": "appsec", "name": "AppSec", "icon": "🔐", "tagline": "OWASP, secure code review, web portal testing", "status": "ready"},
    {"id": "helpdesk", "name": "Help Desk", "icon": "🎧", "tagline": "Level 1 / Level 2 service desk tickets", "status": "ready"},
    {"id": "vuln", "name": "Vuln Management", "icon": "🩹", "tagline": "Scan, prioritize, remediate, verify", "status": "ready"},
    {"id": "forensics", "name": "Digital Forensics", "icon": "🔍", "tagline": "Seized devices, deleted files, metadata - Autopsy-style", "status": "ready"},
    {"id": "ir", "name": "Incident Response", "icon": "🚨", "tagline": "Tabletop exercises - lead the response to a multi-day breach", "status": "ready"},
    {"id": "examprep", "name": "Exam Prep", "icon": "📝", "tagline": "CySA+ CS0-004 - PBQs, practice sets and a mock exam", "status": "ready"},
    {"id": "pentest", "name": "Pentest", "icon": "🎯", "tagline": "Coming soon - a future feature", "status": "soon"},
]

MODES = {"campaign": campaign, "soc": soc, "script": script, "academy": academy, "appsec": appsec, "helpdesk": helpdesk, "vuln": vuln, "forensics": forensics, "ir": ir, "examprep": examprep}


def listing():
    return [dict(p, ready=p["id"] in MODES) for p in PLANNED]
