"""A small, honest YARA: the subset used in practice by analysts writing their first rules.

rule Name [: tags] {
  meta:      key = "value"
  strings:   $a = "text" [nocase] [wide] [ascii] [fullword]
             $h = { 4D 5A ?? 00 [2-4] 50 }      (hex with ?? wildcards and [n-m] jumps)
             $r = /regex/ [nocase]
  condition: any of them | all of them | 2 of them | any of ($a*) | 2 of ($a, $b) | $a and not $b
             | #a > 3 | $a at 0 | filesize < 20KB | uint16(0) == 0x5A4D | uint32(0) == 0x... | ( ... ) or / and / not
}

Samples are harmless generated text files; their 'indicators' are invented for this game.
"""
import re


class YaraError(ValueError):
    pass


def _hex_to_regex(body):
    toks = body.replace("\n", " ").split()
    out = b""
    for t in toks:
        if t == "??":
            out += b"."
        elif re.fullmatch(r"\[\d+(-\d+)?\]", t):
            a, _, b = t[1:-1].partition("-")
            out += b".{" + a.encode() + b"," + (b or a).encode() + b"}"
        elif re.fullmatch(r"[0-9A-Fa-f]{2}", t):
            out += re.escape(bytes([int(t, 16)]))
        elif re.fullmatch(r"[0-9A-Fa-f]\?|\?[0-9A-Fa-f]", t):
            raise YaraError("Half-byte wildcards (like 4?) aren't supported here - use ?? for a whole byte.")
        else:
            raise YaraError(f"Bad hex token '{t}'. Use pairs like 4D 5A, ?? and jumps like [2-4].")
    return re.compile(out, re.S)


def parse(text):
    src = re.sub(r"//[^\n]*", "", text or "")
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    m = re.search(r"rule\s+([A-Za-z_]\w*)\s*(?::\s*([\w ]+))?\s*\{(.*)\}\s*$", src.strip(), re.S)
    if not m:
        raise YaraError("A rule looks like:  rule Name { strings: ... condition: ... }")
    name, body = m.group(1), m.group(3)
    sec = re.split(r"\b(meta|strings|condition)\s*:", body)
    parts = {}
    for i in range(1, len(sec) - 1, 2):
        parts[sec[i]] = sec[i + 1]
    if "condition" not in parts:
        raise YaraError("Every rule needs a condition: section.")
    strings = {}
    for line in re.finditer(r"(\$\w*)\s*=\s*(\"(?:[^\"\\]|\\.)*\"|\{[^}]*\}|/(?:[^/\\]|\\.)+/)\s*([a-z ]*)", parts.get("strings", "")):
        sid, val, mods = line.group(1), line.group(2), set(line.group(3).split())
        if sid == "$":
            raise YaraError("Give every string a name, like $a or $mutex.")
        bad = mods - {"nocase", "wide", "ascii", "fullword"}
        if bad:
            raise YaraError(f"Unknown modifier(s): {', '.join(bad)}")
        if val.startswith('"'):
            lit = bytes(val[1:-1], "utf-8").decode("unicode_escape").encode("latin-1")
            pats = []
            variants = []
            if "wide" in mods:
                variants.append(b"".join(bytes([c, 0]) for c in lit))
            if "ascii" in mods or "wide" not in mods:
                variants.append(lit)
            for v in variants:
                p = re.escape(v)
                if "fullword" in mods:
                    p = rb"(?<![A-Za-z0-9])" + p + rb"(?![A-Za-z0-9])"
                pats.append(p)
            rx = re.compile(b"|".join(pats), re.I if "nocase" in mods else 0)
        elif val.startswith("{"):
            rx = _hex_to_regex(val[1:-1])
        else:
            try:
                rx = re.compile(val[1:-1].encode(), re.I if "nocase" in mods else 0)
            except re.error as e:
                raise YaraError(f"Regex {sid} is broken: {e}")
        if sid in strings:
            raise YaraError(f"{sid} is defined twice.")
        strings[sid] = rx
    cond = parts["condition"].strip()
    for ref in re.findall(r"[\$#@!](\w+)", cond):
        if not any(k[1:].startswith(ref) or k[1:] == ref for k in strings) and "*" not in cond:
            if f"${ref}" not in strings:
                raise YaraError(f"The condition uses ${ref}, which isn't defined in strings:.")
    return {"name": name, "strings": strings, "cond": cond}


SIZE = {"KB": 1024, "MB": 1024 * 1024}


def _eval(cond, data, strings):
    hits = {k: [m.start() for m in rx.finditer(data)] for k, rx in strings.items()}
    toks = re.findall(r"\d+\s*(?:KB|MB)\b|0x[0-9A-Fa-f]+|\d+|uint(?:8|16|32)(?:be)?\s*\(\s*\d+\s*\)|[\$#][\w*]*|\(|\)|==|!=|<=|>=|<|>|\w+|,", cond)
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def take():
        t = peek()
        pos[0] += 1
        return t

    def setref():
        t = peek()
        if t == "them":
            take()
            return list(strings)
        if t == "(":
            take()
            names = []
            while peek() not in (")", None):
                n = take()
                if n == ",":
                    continue
                if n.endswith("*"):
                    names += [k for k in strings if k.startswith(n[:-1])]
                else:
                    names.append(n)
            take()
            for n in names:
                if n not in strings:
                    raise YaraError(f"{n} isn't defined.")
            return names
        raise YaraError("After 'of' write 'them' or a list like ($a, $b) or ($a*).")

    def value():
        t = take()
        if t is None:
            raise YaraError("The condition ends too early.")
        if t.startswith("#"):
            return len(hits.get("$" + t[1:], []))
        if t == "filesize":
            return len(data)
        if t.startswith("uint"):
            m = re.match(r"uint(8|16|32)(be)?\s*\(\s*(\d+)\s*\)", t)
            n, be, off = int(m.group(1)) // 8, bool(m.group(2)), int(m.group(3))
            chunk = data[off:off + n]
            return int.from_bytes(chunk, "big" if be else "little") if len(chunk) == n else 0
        m = re.fullmatch(r"(\d+)\s*(KB|MB)", t)
        if m:
            return int(m.group(1)) * SIZE[m.group(2)]
        if t.startswith("0x"):
            return int(t, 16)
        if t.isdigit():
            return int(t)
        raise YaraError(f"'{t}' was unexpected here.")

    def primary():
        t = peek()
        if t == "(":
            take()
            v = expr_or()
            if take() != ")":
                raise YaraError("Missing ).")
            return v
        if t == "not":
            take()
            return not primary()
        if t in ("true", "false"):
            take()
            return t == "true"
        if t and t.startswith("$"):
            take()
            if t not in strings:
                raise YaraError(f"{t} isn't defined.")
            if peek() == "at":
                take()
                off = value()
                return off in hits[t]
            return bool(hits[t])
        if t in ("any", "all") or (t and t.isdigit() and toks[pos[0] + 1:pos[0] + 2] == ["of"]):
            take()
            if take() != "of":
                raise YaraError("Write 'any of them', 'all of them' or '2 of them'.")
            names = setref()
            n = sum(1 for k in names if hits[k])
            return n >= 1 if t == "any" else n == len(names) if t == "all" else n >= int(t)
        a = value()
        op = take()
        if op not in ("==", "!=", "<", ">", "<=", ">="):
            raise YaraError(f"Expected a comparison (==, <, >...) after the number, got '{op}'.")
        b = value()
        return {"==": a == b, "!=": a != b, "<": a < b, ">": a > b, "<=": a <= b, ">=": a >= b}[op]

    def expr_and():
        v = primary()
        while peek() == "and":
            take()
            r = primary()
            v = v and r
        return v

    def expr_or():
        v = expr_and()
        while peek() == "or":
            take()
            r = expr_and()
            v = v or r
        return v
    out = expr_or()
    if peek() is not None:
        raise YaraError(f"'{peek()}' was unexpected at the end of the condition.")
    return bool(out), {k: len(v) for k, v in hits.items()}


def run(rule_text, samples):
    r = parse(rule_text)
    out = []
    for s in samples:
        ok, counts = _eval(r["cond"], s["data"], r["strings"])
        out.append({"name": s["name"], "match": ok, "counts": counts})
    return {"rule": r["name"], "results": out}


# ------------------------------------------------------------------------------------------------ samples
def samples(seed, fam="GullRAT"):
    import random
    rng = random.Random(seed)
    mutex = f"Global\\{fam.lower()}_mtx_{rng.randint(1000, 9999)}"
    ua = f"{fam}/{rng.randint(1, 4)}.{rng.randint(0, 9)}"
    marker = f"<<CFG:{rng.choice(['TIDE', 'SILT', 'HERON'])}>>"
    bad, good = [], []
    for i in range(4):
        body = [b"MZ" + bytes(30), b"TRAINING SAMPLE - harmless text file generated by Security Simulator\n"]
        body.append(f"user_agent={ua}\n".encode())
        if i != 2:
            body.append(f"mutex={mutex}\n".encode())
        else:
            body.append("m=".encode() + mutex.encode("utf-16-le") + b"\n")          # stored as UTF-16 in one variant
        body.append(f"{marker}\n".encode() if i != 3 else marker.lower().encode() + b"\n")
        body.append(f"gate=/{rng.choice(['gate', 'panel', 'api'])}.php?id={rng.randint(100, 999)}\n".encode())
        body.append(b"pad=" + bytes(rng.randint(0, 255) for _ in range(rng.randint(200, 900))))
        bad.append({"name": f"sample_{chr(97 + i)}.bin", "data": b"".join(body), "bad": True})
    good_bodies = [
        [b"MZ" + bytes(30), b"TRAINING SAMPLE - legitimate updater\n", b"user_agent=Mozilla/5.0 (Windows NT 10.0)\n", b"gate=/gate.php?id=200\n"],
        [b"TRAINING SAMPLE - help file\n", f"Troubleshooting: if you see {fam} in a report, call the SOC.\n".encode()],
        [b"MZ" + bytes(30), b"TRAINING SAMPLE - backup agent\n", b"mutex=Global\\backup_agent_mtx\n", b"<<CFG:DEFAULT>>\n"],
        [b"TRAINING SAMPLE - analyst notes\n", f"Indicators: {fam} family, uses a mutex and a config marker\n".encode()],
        [b"MZ" + bytes(30), b"TRAINING SAMPLE - signed tool\n", b"user_agent=ShipTrack/2.0\n", b"pad=" + bytes(range(256)) * 3],
    ]
    for i, parts in enumerate(good_bodies):
        good.append({"name": f"clean_{i + 1}.bin", "data": b"".join(parts), "bad": False})
    allx = bad + good
    rng.shuffle(allx)
    model = (f"rule {fam}_Training {{\n  strings:\n    $mutex = \"{mutex.replace(chr(92), chr(92) * 2)}\" ascii wide\n    $ua = \"{ua}\"\n"
             f"    $cfg = \"{marker}\" nocase\n  condition:\n    2 of them\n}}")
    return allx, {"mutex": mutex, "ua": ua, "marker": marker, "model": model}
