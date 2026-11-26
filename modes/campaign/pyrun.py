"""The campaign's own Python runner (for script beats). Runs the player's script in a fresh folder under save/campaign/run/ that holds only
the beat's input files, with a time limit, then deletes the folder. Not a security sandbox: like Script Lab, it runs your code as you, on your PC.
Separate from Script Lab's runner on purpose - the campaign never uses another mode's tools, settings or folders."""
import os
import shutil
import subprocess
import sys
import uuid

from core import store

MAX_OUT = 60_000
TIMEOUT = 10


def run(code, files):
    root = os.path.join(store.mode_dir("campaign", "run"), uuid.uuid4().hex[:12])
    os.makedirs(root)
    try:
        for name, text in files.items():
            with open(os.path.join(root, name), "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        with open(os.path.join(root, "solution.py"), "w", encoding="utf-8", newline="\n") as f:
            f.write(code)
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        try:
            p = subprocess.run([sys.executable, "-I", "solution.py"], cwd=root, capture_output=True, timeout=TIMEOUT, env=env, stdin=subprocess.DEVNULL,
                               creationflags=0x08000000 if os.name == "nt" else 0)
            out, err, rc, timed = p.stdout, p.stderr, p.returncode, False
        except subprocess.TimeoutExpired as e:
            out, err, rc, timed = e.stdout or b"", e.stderr or b"", None, True
        dec = lambda b: (b or b"").decode("utf-8", "replace")[:MAX_OUT]          # noqa: E731
        return {"stdout": dec(out), "stderr": dec(err), "code": rc, "timeout": timed}
    finally:
        shutil.rmtree(root, ignore_errors=True)


def lines(text):
    return [ln.rstrip() for ln in (text or "").replace("\r\n", "\n").strip().split("\n") if ln.strip()]
