"""Python Academy course framework: units, lessons, exercises.

An exercise (Ex) is one of:
  write    write code from a prompt (optionally from starter code)
  fix      starter code with a bug in it; make it work
  predict  read code and work out what it prints (test-out only: shown as pick-the-output)
  mcq      read & explain: pick the right answer (how CySA+ asks about code)

Data is fresh every time: make(rng) builds the exercise's data (a dict), given(v) turns it into the read-only lines that define the
variables the player works with. The player's code never sees the data written into the task text, so hard-coding answers fails:
every check also runs two hidden variants with different data. Expected output always comes from running the reference solution,
so it can never drift from what Python really prints.
"""
import random
import re


class Ex:
    def __init__(self, id, kind, title, prompt, *, make=None, given=None, solution="", starter=None, bug=None, hints=(), probe=None,
                 files=None, stdin=None, options=None, answer=None, why="", code=None, steps=None, project=False, drill=True, cases=(), setup=None, argv=None,
                 v=1):
        self.id, self.kind, self.title, self.prompt = id, kind, title, prompt
        self.make, self.given_fn, self.solution, self.starter, self.bug = make, given, solution.strip("\n") + "\n" if solution else "", starter, bug
        self.hints, self.probe, self.files_fn, self.stdin_fn = list(hints), probe, files, stdin
        self.options, self.answer, self.why, self.code_fn = options, answer, why, code
        self.steps, self.project = steps or [], project
        self.cases = [dict(c) for c in cases]     # fixed hidden variants that cover every branch
        self.setup_fn, self.argv_fn = setup, argv   # hidden lab code run first; command-line arguments
        self.drill = drill and kind in ("write", "fix") and not project
        self.lesson = None
        self.v = v                                  # content version it arrived in (1 = the first build); older saves keep finished lessons finished

    # ---- data
    def vars(self, seed):
        return self.make(random.Random(seed)) if self.make else {}

    def given(self, v):
        g = self.given_fn(v) if callable(self.given_fn) else (self.given_fn or "")
        return g.strip("\n") + "\n" if g else ""

    def files(self, v):
        return self.files_fn(v) if self.files_fn else {}

    def setup(self, v):
        return (self.setup_fn(v) if callable(self.setup_fn) else self.setup_fn) or None

    def argv(self, v):
        return (self.argv_fn(v) if callable(self.argv_fn) else self.argv_fn) or None

    def stdin(self, v):
        return self.stdin_fn(v) if self.stdin_fn else None

    def probe_code(self, v):
        p = self.probe(v) if callable(self.probe) else (self.probe or "")
        return ("\n" + p.strip("\n") + "\n") if p else ""

    def text(self, v):
        return self.prompt(v) if callable(self.prompt) else self.prompt

    def predict_code(self, v):
        """The code shown for a predict question."""
        if self.code_fn:
            c = self.code_fn(v) if callable(self.code_fn) else self.code_fn
            return c.strip("\n") + "\n"
        return self.given(v) + self.solution + self.probe_code(v)

    def start_code(self, v):
        if self.kind == "fix":
            return self.bug if isinstance(self.bug, str) else self.bug(v)
        if self.starter is None:
            return "# Your code here (the gray box runs first)\n" if self.given(v) else "# Your code here\n"
        return self.starter if isinstance(self.starter, str) else self.starter(v)

    def hidden_vars(self, seed):
        """The data of the hidden checks: two random variants plus the fixed branch-covering cases."""
        if not self.make:
            return []
        base = self.vars(seed)
        return [self.vars(seed + 101), self.vars(seed + 202)] + [dict(base, **c) for c in self.cases]

    @property
    def hidden(self):
        return bool(self.make)


class Lesson:
    def __init__(self, id, title, body, exercises, key=(), v=1):
        self.id, self.title, self.body, self.key, self.v = id, title, body.strip("\n"), list(key), v
        # "What does it print?" questions aren't lesson exercises any more (you learn by writing code); they live on as
        # test-out material, where you pick the right output instead of typing it
        self.exercises = [x for x in exercises if x.kind != "predict"]
        self.readers = [x for x in exercises if x.kind == "predict"]
        for x in exercises:
            x.lesson = self


def extend(lesson, exercises):
    """Add exercises to a lesson after it's defined (used for content added in a later version)."""
    for x in exercises:
        x.lesson = lesson
        (lesson.readers if x.kind == "predict" else lesson.exercises).append(x)


class Unit:
    def __init__(self, n, title, blurb, lessons, project, quiz=()):
        self.n, self.title, self.blurb, self.lessons, self.project = n, title, blurb, lessons, project
        self.quiz = list(quiz)          # extra mcq Ex objects for the test-out, besides auto predict questions
        project.lesson = None
        self.id = f"u{n}"


GAP_SKIP = {"else:", "try:", "except:", "finally:", "pass", "break", "continue"}


def gap_code(code, rng, n=1):
    """The code with n key lines blanked (or, for a one-liner, one word)."""
    lines = code.rstrip("\n").split("\n")
    cands = [i for i, l in enumerate(lines) if l.strip() and not l.strip().startswith("#") and l.strip() not in GAP_SKIP and len(l.strip()) > 3]
    head = "# Fill the gaps: replace each ___ with the code that belongs there. Everything else is already right.\n"
    if len(cands) <= 1:
        i = cands[0] if cands else 0
        toks = [m for m in re.finditer(r'"[^"]*"|\'[^\']*\'|[A-Za-z_][\w.]*|\d+', lines[i])][1:] or list(re.finditer(r"\S+", lines[i]))
        for m in sorted(rng.sample(toks, min(n, len(toks))), key=lambda m: -m.start()):
            lines[i] = lines[i][:m.start()] + "___" + lines[i][m.end():]
        return head + "\n".join(lines) + "\n"
    rng.shuffle(cands)
    picked = []
    for i in cands:
        if len(picked) < n and all(abs(i - k) > 1 for k in picked):
            picked.append(i)
    for i in picked:
        ind = lines[i][:len(lines[i]) - len(lines[i].lstrip())]
        lines[i] = ind + "# ___ fill in this line ___"
    return head + "\n".join(lines) + "\n"


def q(v):
    """Python literal for a value, for given() code."""
    return repr(v)
