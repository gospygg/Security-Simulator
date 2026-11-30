"""Python Academy's own runner. Runs the player's code in a fresh folder under save/academy/run/ holding only the exercise's files, with a
time limit, then deletes the folder. Not a security sandbox: like the rest of the game, it runs your code as you, on your PC.
Separate from Script Lab's and the campaign's runners on purpose - the Academy never uses another mode's tools, settings or folders."""
import os
import shutil
import subprocess
import sys
import uuid

from core import store

MAX_OUT = 60_000
TIMEOUT = 10


LAB_PRELUDE = ("import sys; sys.argv[0] = 'main.py'; exec(compile(open('_lab.py', encoding='utf-8').read(), '_lab.py', 'exec')); "
               "exec(compile(open('main.py', encoding='utf-8').read(), 'main.py', 'exec'))")


def run(code, files=None, stdin=None, timeout=TIMEOUT, setup=None, args=None):
    """setup: hidden code run first in the same process (e.g. a practice network on 127.0.0.1) - kept out of main.py so the line numbers
    in error messages still match the player's editor. args: command-line arguments (sys.argv[1:])."""
    root = os.path.join(store.mode_dir("academy", "run"), uuid.uuid4().hex[:12])
    os.makedirs(root)
    try:
        for name, text in (files or {}).items():
            path = os.path.join(root, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        with open(os.path.join(root, "main.py"), "w", encoding="utf-8", newline="\n") as f:
            f.write(code)
        if setup:
            with open(os.path.join(root, "_lab.py"), "w", encoding="utf-8", newline="\n") as f:
                f.write(setup)
        cmd = [sys.executable, "-I", "-c", LAB_PRELUDE] if setup else [sys.executable, "-I", "main.py"]
        cmd += [str(a) for a in (args or [])]
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0")
        try:
            p = subprocess.run(cmd, cwd=root, capture_output=True, timeout=timeout, env=env,
                               input=(stdin or "").encode("utf-8"), creationflags=0x08000000 if os.name == "nt" else 0)
            out, err, rc, timed = p.stdout, p.stderr, p.returncode, False
        except subprocess.TimeoutExpired as e:
            out, err, rc, timed = e.stdout or b"", e.stderr or b"", None, True
        dec = lambda b: (b or b"").decode("utf-8", "replace").replace("\r\n", "\n").replace(root + os.sep, "")[:MAX_OUT]   # noqa: E731
        hide = lambda t: "\n".join(ln for ln in t.split("\n") if 'File "<string>"' not in ln) if setup else t        # noqa: E731
        written = {}
        for dp, _dn, fn in os.walk(root):
            for n in fn:
                rel = os.path.relpath(os.path.join(dp, n), root).replace("\\", "/")
                if rel not in ("main.py", "_lab.py") and rel not in (files or {}):
                    try:
                        written[rel] = open(os.path.join(dp, n), encoding="utf-8", errors="replace").read()[:20000]
                    except OSError:
                        pass
        return {"stdout": dec(out), "stderr": hide(dec(err)), "code": rc, "timeout": timed, "written": written}
    finally:
        shutil.rmtree(root, ignore_errors=True)


def norm(text):
    """Output as compared: trailing spaces and trailing blank lines don't matter."""
    lines = [ln.rstrip() for ln in (text or "").replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return lines
