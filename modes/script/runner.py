"""Script Lab - runs a script against one test case and checks the output.

Each run happens in a brand-new folder under save/script/run/ that holds only the task's files and the script.
The folder is deleted afterwards. This is NOT a security sandbox: code runs as you, on your PC.

Languages
  python      the Python that runs this app
  bash        Git Bash (found next to git.exe). WSL's bash.exe is never used.
  powershell  Windows PowerShell 5.1 (powershell.exe), or pwsh if that's all there is
  kali_*      the same languages on your Kali VM over SSH (optional, set up in Script Lab > Settings)

Tool paths and the Kali connection live in Script Lab's own save (save/script/progress.json -> "tools").
"""
import base64
import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from pathlib import Path

from core import store

MAX_OUTPUT = 100_000
IS_WINDOWS = os.name == "nt"
NO_WINDOW = 0x08000000 if IS_WINDOWS else 0
TOOLS = {}            # set by the mode from its save: bash_path, powershell_path, kali_host, kali_user, kali_key
_PATHS = {}
_KALI = {"t": 0.0, "ok": False, "pwsh": False, "running": False}

LANGUAGES = {
    "python": {"label": "Python", "filename": "solution.py", "timeout": 10, "base": "python"},
    "bash": {"label": "Bash", "filename": "solution.sh", "timeout": 15, "base": "bash"},
    "powershell": {"label": "PowerShell", "filename": "solution.ps1", "timeout": 25, "base": "powershell"},
    "kali_py": {"label": "Python (Kali)", "filename": "solution.py", "timeout": 25, "base": "python"},
    "kali": {"label": "Bash (Kali)", "filename": "solution.sh", "timeout": 25, "base": "bash"},
    "kali_ps": {"label": "PowerShell (Kali)", "filename": "solution.ps1", "timeout": 40, "base": "powershell"},
}
KALI_CMD = {"kali": "bash --noprofile --norc solution.sh", "kali_py": "python3 solution.py",
            "kali_ps": "pwsh -NoLogo -NoProfile -NonInteractive -File solution.ps1"}
PS_PRELUDE = "[Console]::OutputEncoding = [Text.Encoding]::UTF8; $OutputEncoding = [Text.Encoding]::UTF8; "


def configure(tools):
    TOOLS.clear()
    TOOLS.update(tools or {})
    _PATHS.clear()
    _KALI.update(t=0.0, ok=False)


def base(lang):
    return LANGUAGES[lang]["base"]


# ------------------------------------------------------------------ finding the tools
def find_bash():
    forced = TOOLS.get("bash_path")
    if forced and Path(forced).is_file():
        return str(forced)
    if not IS_WINDOWS:
        return shutil.which("bash")
    cands = []
    git = shutil.which("git")
    if git:
        root = Path(git).resolve().parent.parent
        cands += [root / "bin" / "bash.exe", root / "usr" / "bin" / "bash.exe"]
    for b in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"),
              os.environ.get("LOCALAPPDATA") and str(Path(os.environ["LOCALAPPDATA"]) / "Programs")):
        if b:
            cands.append(Path(b) / "Git" / "bin" / "bash.exe")
    for c in cands:
        if c.is_file() and "system32" not in str(c).lower():      # never WSL's bash
            return str(c)
    return None


def find_powershell():
    forced = TOOLS.get("powershell_path")
    if forced and Path(forced).is_file():
        return str(forced)
    if IS_WINDOWS:
        return shutil.which("powershell") or shutil.which("pwsh")
    return shutil.which("pwsh")


def find_ssh():
    if IS_WINDOWS:
        p = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "OpenSSH" / "ssh.exe"
        if p.is_file():
            return str(p)
    return shutil.which("ssh")


def kali_config():
    key = TOOLS.get("kali_key") or "~/.ssh/nightshift_kali"
    return {"host": TOOLS.get("kali_host", ""), "user": TOOLS.get("kali_user") or "kali",
            "key": os.path.expanduser(os.path.expandvars(key))}


def ssh_base():
    c = kali_config()
    return [find_ssh(), "-i", c["key"], "-o", "BatchMode=yes", "-o", "ConnectTimeout=4",
            "-o", "StrictHostKeyChecking=accept-new", "-o", "LogLevel=ERROR", f"{c['user']}@{c['host']}"]


def kali_ok(force=False):
    c = kali_config()
    if not c["host"] or not find_ssh() or not os.path.isfile(c["key"]):
        return False
    if force or _KALI["t"] == 0:
        _probe()
    elif time.time() - _KALI["t"] > 30 and not _KALI["running"]:
        _KALI["running"] = True
        threading.Thread(target=_probe, daemon=True).start()
    return _KALI["ok"]


def _probe():
    try:
        out, err, code, to = execute(ssh_base() + ["command -v pwsh >/dev/null && echo PWSH; true"], None, 8)
        _KALI.update(t=time.time(), ok=(code == 0 and not to), pwsh="PWSH" in (out or ""))
    finally:
        _KALI["running"] = False


def tool_path(lang):
    if lang in KALI_CMD:
        if not kali_ok() or (lang == "kali_ps" and not _KALI.get("pwsh")):
            return None
        c = kali_config()
        return f"{c['user']}@{c['host']}"
    if lang not in _PATHS:
        _PATHS[lang] = {"python": lambda: sys.executable, "bash": find_bash, "powershell": find_powershell}[lang]()
    return _PATHS[lang]


def available():
    out = {}
    for lang, spec in LANGUAGES.items():
        p = tool_path(lang)
        out[lang] = {"label": spec["label"], "path": p, "ok": bool(p), "remote": lang in KALI_CMD}
    if not kali_config()["host"]:
        for k in KALI_CMD:
            out[k]["why"] = "Kali is not set up (Script Lab > Settings)."
    elif not out["kali"]["ok"]:
        for k in KALI_CMD:
            out[k]["why"] = "Kali is not answering - is the VM on?"
    elif not out["kali_ps"]["ok"]:
        out["kali_ps"]["why"] = "PowerShell is not installed on Kali."
    if not out["bash"]["ok"]:
        out["bash"]["why"] = "Git Bash was not found. Install Git for Windows, or set its path in Settings."
    return out


# ------------------------------------------------------------------ running
def _env():
    return dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", LC_ALL="C", LANG="C", MSYS_NO_PATHCONV="1")


def _text(v):
    if v is None:
        return ""
    return v.decode("utf-8", errors="replace") if isinstance(v, bytes) else v


def execute(cmd, cwd, timeout, stdin=""):
    """Run a command. Returns (stdout, stderr, exit_code, timed_out)."""
    try:
        p = subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, env=_env(), creationflags=NO_WINDOW)
        return p.stdout, p.stderr, p.returncode, False
    except subprocess.TimeoutExpired as e:
        return _text(e.stdout), _text(e.stderr), None, True
    except OSError as e:
        return "", f"Could not start {cmd[0]}: {e}", None, False


def script_command(lang):
    exe = tool_path(lang)
    if lang == "python":
        return [exe, "solution.py"]
    if lang == "bash":
        return [exe, "--noprofile", "--norc", "solution.sh"]
    return [exe, "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", PS_PRELUDE + "& ./solution.ps1"]


def normalize(text):
    lines = [l.rstrip() for l in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def write_files(root, files):
    for rel, content in files.items():
        full = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(content.encode("utf-8") if isinstance(content, str) else content)


def pack(files, extra=None):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        items = dict(files)
        items.update(extra or {})
        for name, content in items.items():
            data = content.encode("utf-8") if isinstance(content, str) else content
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = 0o644
            tar.addfile(info, io.BytesIO(data))
    return base64.b64encode(buf.getvalue()).decode("ascii")


def run(lang, code, files, args=None, stdin=""):
    """Run code with files. Returns {stdout, stderr, exit_code, timed_out, seconds}."""
    spec = LANGUAGES[lang]
    t0 = time.time()
    if not tool_path(lang):
        why = available()[lang].get("why") or f"{spec['label']} was not found on this PC."
        return {"stdout": "", "stderr": why, "exit_code": None, "timed_out": False, "seconds": 0, "missing": True}
    code = code.replace("\r\n", "\n")
    if lang in KALI_CMD:
        cmd = KALI_CMD[lang] + "".join(" " + _sq(a) for a in (args or []))
        remote = ('export LC_ALL=C LANG=C PYTHONIOENCODING=utf-8; d=$(mktemp -d /tmp/sslab.XXXXXX) && cd "$d" '
                  f'&& base64 -d | tar xzf - && {cmd}; rc=$?; cd /; rm -rf "$d"; exit $rc')
        out, err, rc, to = execute(ssh_base() + [remote], None, spec["timeout"], pack(files, {spec["filename"]: code}))
    else:
        root = store.mode_dir("script", "run")
        tmp = tempfile.mkdtemp(prefix="run_", dir=root)
        try:
            write_files(tmp, files)
            enc = "utf-8-sig" if lang == "powershell" else "utf-8"      # PowerShell 5.1 needs a BOM for UTF-8
            with open(os.path.join(tmp, spec["filename"]), "w", encoding=enc, newline="\n") as f:
                f.write(code)
            cmd = script_command(lang)
            if args:
                if lang == "powershell":
                    cmd[-1] += "".join(" " + _psq(a) for a in args)
                else:
                    cmd += list(args)
            out, err, rc, to = execute(cmd, tmp, spec["timeout"], stdin)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return {"stdout": out[:MAX_OUTPUT], "stderr": err[:MAX_OUTPUT], "exit_code": rc, "timed_out": to, "seconds": round(time.time() - t0, 2)}


def check(lang, code, case):
    r = run(lang, code, case["files"], case.get("args"), case.get("stdin", ""))
    got, exp = normalize(r["stdout"]), normalize(case["expected"])
    r.update(expected=case["expected"], passed=(not r["timed_out"]) and got == exp, first_diff=first_diff(got, exp))
    return r


def first_diff(got, exp):
    a, b = got.split("\n"), exp.split("\n")
    for i in range(max(len(a), len(b))):
        if i >= len(a) or i >= len(b) or a[i] != b[i]:
            return i + 1
    return None


def _sq(s):
    return "'" + str(s).replace("'", "'\"'\"'") + "'"


def _psq(s):
    return "'" + str(s).replace("'", "''") + "'"
