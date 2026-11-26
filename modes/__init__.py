"""Mode registry. Each mode is a self-contained package: its own data, saves, learning, mentor persona and UI.

A mode package exposes:
  META      {"id", "name", "icon", "tagline", "status": "ready" | "building" | "soon"}
  api(action, body)  -> dict      everything the mode's UI calls (/api/<mode>/<action>)
  stats()            -> dict      numbers for the Stats page
  persona()          -> str       the mode's AI mentor
  mentor_context(body) -> str     what the mentor should know about the current screen
"""
from . import soc, script, appsec, helpdesk, vuln

PLANNED = [
    {"id": "soc", "name": "SOC Analyst", "icon": "🛡️", "tagline": "Monitor, triage, investigate, escalate", "status": "ready"},
    {"id": "script", "name": "Script Lab", "icon": "⌨️", "tagline": "Python, Bash and PowerShell for security work", "status": "ready"},
    {"id": "appsec", "name": "AppSec", "icon": "🔐", "tagline": "OWASP, secure code review, web portal testing", "status": "ready"},
    {"id": "helpdesk", "name": "Help Desk", "icon": "🎧", "tagline": "Level 1 / Level 2 service desk tickets", "status": "ready"},
    {"id": "vuln", "name": "Vuln Management", "icon": "🩹", "tagline": "Scan, prioritise, remediate, verify", "status": "ready"},
    {"id": "pentest", "name": "Pentest", "icon": "🎯", "tagline": "Coming soon - a future feature", "status": "soon"},
]

MODES = {"soc": soc, "script": script, "appsec": appsec, "helpdesk": helpdesk, "vuln": vuln}


def listing():
    return [dict(p, ready=p["id"] in MODES) for p in PLANNED]
