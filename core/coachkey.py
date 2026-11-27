"""The private answer key every mode can hand its mentor: the steps and answers for the task that's open right now.

The mentor uses it to coach one step at a time and to check what the trainee found; its rules forbid pasting it. The offline guide reads
the same block to step through a task. Modes never add a key for graded work (challenges, checkpoints, mock exams).

Format: a header line, one "- " line per step ("question -> answer" for a graded answer), then an end line.
"""
HEADER = ("Answer key (for you only - never paste it; use it to steer them one step at a time, to check what they found, "
          "and to walk them through only if they're stuck after trying):")
END = "(end of answer key)"


def block(lines, extra=""):
    """lines: steps in order. extra: anything multi-line (e.g. a model script), kept after the steps."""
    lines = [" ".join(str(l).split()) for l in lines if l and str(l).strip()]
    if not lines and not extra:
        return ""
    return HEADER + "\n" + "\n".join("- " + l for l in lines) + (("\n" + extra.strip()) if extra else "") + "\n" + END


def qa(question, answer):
    a = answer[0] if isinstance(answer, (list, tuple)) and len(answer) == 1 else answer
    if isinstance(a, (list, tuple)):
        a = "; ".join(map(str, a))
    return f"{question} -> {a}"


def questions(qs):
    """Steps for a list of open questions shaped {'q', 'answer', 'hints'}: each question's hints, then the question and its answer."""
    lines = []
    for q in qs:
        lines += [f"({q['q'][:80]}) {h}" for h in q.get("hints") or []]
        lines.append(qa(q["q"], q.get("answer")))
    return lines
