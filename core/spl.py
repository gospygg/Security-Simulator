"""A working subset of Splunk's Search Processing Language (SPL), over Python dict events.

    index=auth action=failure src_ip=203.0.113.* | stats count by user | sort -count | head 10

Search terms: field=value, field!=value, field>N (< >= <=), wildcards *, "quoted phrase", bare words (match _raw),
AND / OR / NOT / ( ). earliest=-15m latest=now.
Commands: search, where, eval, stats, table, fields, sort, head, tail, dedup, rename, top, rare, rex, timechart, bin.
"""
import math
import re
import time
from collections import Counter, OrderedDict


class SPLError(Exception):
    pass


COMMANDS = ("search", "where", "eval", "stats", "table", "fields", "sort", "head", "tail", "dedup", "rename", "top", "rare",
            "rex", "timechart", "bin", "bucket", "reverse")


# ------------------------------------------------------------------ splitting
def split_pipes(q):
    parts, cur, quote, esc = [], [], None, False
    for ch in q:
        if quote:
            cur.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            cur.append(ch)
        elif ch == "|":
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    if quote:
        raise SPLError("Unclosed quote in the search.")
    parts.append("".join(cur).strip())
    return parts


TOKEN_RX = re.compile(r'''\s*(?:(?P<str>"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')|(?P<lead>\*(?=[A-Za-z._\-])[^\s=<>!()"',|]+)|(?P<op>==|!=|>=|<=|[=<>()+\-*/,.%])|(?P<word>[^\s=<>!()"',|+*/%]+(?:\*[^\s=<>!()"',|]*)*|\*))''')


def tokenize(s):
    pos, out = 0, []
    s = s.strip()
    while pos < len(s):
        m = TOKEN_RX.match(s, pos)
        if not m or m.end() == pos:
            if s[pos].isspace():
                pos += 1
                continue
            raise SPLError(f"Can't read the search near: {s[pos:pos + 20]}")
        pos = m.end()
        if m.group("str") is not None:
            out.append(("str", bytes(m.group("str")[1:-1], "utf-8").decode("unicode_escape") if "\\" in m.group("str") else m.group("str")[1:-1]))
        elif m.group("lead") is not None:
            out.append(("word", m.group("lead")))
        elif m.group("op") is not None:
            out.append(("op", m.group("op")))
        else:
            out.append(("word", m.group("word")))
    return out


# ------------------------------------------------------------------ value helpers
def num(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v
    try:
        f = float(str(v))
        return int(f) if f.is_integer() and "." not in str(v) else f
    except (TypeError, ValueError):
        return None


def wild(pattern):
    return re.compile("^" + ".*".join(re.escape(p) for p in str(pattern).split("*")) + "$", re.I | re.S)


def get(e, f):
    if f in e:
        return e[f]
    lf = f.lower()
    for k in e:
        if k.lower() == lf:
            return e[k]
    return None


def cmp(a, op, b):
    na, nb = num(a), num(b)
    if na is not None and nb is not None:
        a, b = na, nb
    else:
        a, b = str(a).lower(), str(b).lower()
    return {"=": a == b, "==": a == b, "!=": a != b, ">": a > b, "<": a < b, ">=": a >= b, "<=": a <= b}[op]


def fmt_time(t):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(t))


# ------------------------------------------------------------------ search-term expressions
class SearchParser:
    """Base search: implicit AND, OR, NOT, (), field<op>value, bare terms."""

    def __init__(self, toks):
        self.t, self.i = toks, 0
        self.earliest = self.latest = None

    def peek(self, k=0):
        return self.t[self.i + k] if self.i + k < len(self.t) else None

    def take(self):
        tok = self.peek()
        self.i += 1
        return tok

    def parse(self):
        if not self.t:
            return lambda e: True
        node = self.or_()
        if self.peek():
            raise SPLError(f"Unexpected '{self.peek()[1]}' in the search.")
        return node

    # Splunk precedence: OR binds tighter than the implicit AND ("a b OR c" = a AND (b OR c))
    def or_(self):
        return self.and_()

    def and_(self):
        left = self.disj()
        while self.peek() and self.peek() != ("op", ")"):
            if self.peek() == ("word", "AND"):
                self.take()
            right = self.disj()
            left = (lambda a, b: lambda e: a(e) and b(e))(left, right)
        return left

    def disj(self):
        left = self.not_()
        while self.peek() == ("word", "OR"):
            self.take()
            right = self.not_()
            left = (lambda a, b: lambda e: a(e) or b(e))(left, right)
        return left

    def not_(self):
        if self.peek() == ("word", "NOT"):
            self.take()
            inner = self.not_()
            return lambda e: not inner(e)
        return self.atom()

    def atom(self):
        tok = self.take()
        if tok is None:
            raise SPLError("The search ended unexpectedly.")
        if tok == ("op", "("):
            node = self.or_()
            if self.take() != ("op", ")"):
                raise SPLError("Missing ')'.")
            return node
        nxt = self.peek()
        if tok[0] == "word" and nxt and nxt[0] == "op" and nxt[1] in ("=", "!=", ">", "<", ">=", "<="):
            self.take()
            val = self.take()
            if val is None:
                raise SPLError(f"Missing a value after {tok[1]}{nxt[1]}")
            field, op, value = tok[1], nxt[1], val[1]
            if val == ("op", "-") and self.peek():       # earliest=-15m
                value = "-" + self.take()[1]
            if field.lower() in ("earliest", "latest"):
                setattr(self, field.lower(), value)
                return lambda e: True
            if op in ("=", "!="):
                rx = wild(value)
                if op == "=":
                    return lambda e: (v := get(e, field)) is not None and bool(rx.match(str(v)))
                return lambda e: (v := get(e, field)) is None or not rx.match(str(v))
            return lambda e: (v := get(e, field)) is not None and num(v) is not None and num(value) is not None and cmp(v, op, value)
        if tok[0] in ("word", "str"):
            term = tok[1]
            if term == "*":
                return lambda e: True
            rx = re.compile(".*".join(re.escape(p) for p in term.split("*")), re.I)
            return lambda e: bool(rx.search(str(e.get("_raw", ""))))
        raise SPLError(f"Unexpected '{tok[1]}' in the search.")


def rel_time(s, now):
    """-15m / -24h / -7d / now / epoch -> epoch seconds."""
    s = str(s).strip().lower()
    if s in ("now", ""):
        return now
    m = re.fullmatch(r"-(\d+)\s*(s|m|min|h|d|w)(?:@\w+)?", s)
    if m:
        n, u = int(m.group(1)), m.group(2)
        return now - n * {"s": 1, "m": 60, "min": 60, "h": 3600, "d": 86400, "w": 604800}[u]
    if num(s) is not None:
        return float(s)
    raise SPLError(f"Don't understand the time '{s}'. Use e.g. earliest=-15m or earliest=-24h.")


# ------------------------------------------------------------------ eval / where expressions
class ExprParser:
    def __init__(self, toks):
        self.t, self.i = toks, 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self, want=None):
        tok = self.peek()
        if tok is None or (want and tok != want):
            raise SPLError(f"Expected {want[1] if want else 'more'} in the expression.")
        self.i += 1
        return tok

    def parse(self):
        node = self.or_()
        if self.peek():
            raise SPLError(f"Unexpected '{self.peek()[1]}' in the expression.")
        return node

    def or_(self):
        n = self.and_()
        while self.peek() in (("word", "OR"), ("word", "or")):
            self.take()
            r = self.and_()
            n = (lambda a, b: lambda e: bool(a(e)) or bool(b(e)))(n, r)
        return n

    def and_(self):
        n = self.not_()
        while self.peek() in (("word", "AND"), ("word", "and")):
            self.take()
            r = self.not_()
            n = (lambda a, b: lambda e: bool(a(e)) and bool(b(e)))(n, r)
        return n

    def not_(self):
        if self.peek() in (("word", "NOT"), ("word", "not")):
            self.take()
            n = self.not_()
            return lambda e: not n(e)
        return self.comp()

    def comp(self):
        n = self.add()
        tok = self.peek()
        if tok and tok[0] == "op" and tok[1] in ("=", "==", "!=", ">", "<", ">=", "<="):
            self.take()
            r = self.add()
            op = tok[1]
            return (lambda a, b, op: lambda e: (x := a(e)) is not None and (y := b(e)) is not None and cmp(x, op, y))(n, r, op)
        return n

    def add(self):
        n = self.mul()
        while self.peek() in (("op", "+"), ("op", "-"), ("op", ".")):
            op = self.take()[1]
            r = self.mul()
            if op == ".":
                n = (lambda a, b: lambda e: f"{_s(a(e))}{_s(b(e))}")(n, r)
            else:
                n = (lambda a, b, op: lambda e: _arith(a(e), b(e), op))(n, r, op)
        return n

    def mul(self):
        n = self.unary()
        while self.peek() in (("op", "*"), ("op", "/"), ("op", "%")):
            op = self.take()[1]
            r = self.unary()
            n = (lambda a, b, op: lambda e: _arith(a(e), b(e), op))(n, r, op)
        return n

    def unary(self):
        if self.peek() == ("op", "-"):
            self.take()
            n = self.unary()
            return lambda e: -num(n(e)) if num(n(e)) is not None else None
        return self.primary()

    def primary(self):
        tok = self.take()
        if tok == ("op", "("):
            n = self.or_()
            self.take(("op", ")"))
            return n
        if tok[0] == "str":
            v = tok[1]
            return lambda e: v
        word = tok[1]
        if self.peek() == ("op", "("):
            self.take()
            args = []
            if self.peek() != ("op", ")"):
                args.append(self.or_())
                while self.peek() == ("op", ","):
                    self.take()
                    args.append(self.or_())
            self.take(("op", ")"))
            return _func(word.lower(), args)
        if num(word) is not None:
            v = num(word)
            return lambda e: v
        if word.lower() in ("true", "false"):
            v = word.lower() == "true"
            return lambda e: v
        return lambda e: get(e, word)


def _s(v):
    return "" if v is None else (str(int(v)) if isinstance(v, float) and v.is_integer() else str(v))


def _arith(a, b, op):
    x, y = num(a), num(b)
    if x is None or y is None:
        return None
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    if op == "*":
        return x * y
    if op == "%":
        return x % y if y else None
    return x / y if y else None


def _func(name, args):
    A = args

    def need(n):
        if len(A) < n:
            raise SPLError(f"{name}() needs {n} argument(s).")
    if name == "len":
        need(1)
        return lambda e: len(_s(A[0](e)))
    if name == "lower":
        need(1)
        return lambda e: _s(A[0](e)).lower()
    if name == "upper":
        need(1)
        return lambda e: _s(A[0](e)).upper()
    if name == "round":
        need(1)
        return lambda e: round(num(A[0](e)) or 0, int(num(A[1](e)) or 0) if len(A) > 1 else 0)
    if name in ("tonumber", "abs"):
        need(1)
        return lambda e: (abs(num(A[0](e))) if name == "abs" else num(A[0](e))) if num(A[0](e)) is not None else None
    if name == "tostring":
        need(1)
        return lambda e: _s(A[0](e))
    if name == "like":
        need(2)
        return lambda e: bool(re.fullmatch(re.escape(_s(A[1](e))).replace("%", ".*").replace("_", "."), _s(A[0](e)), re.I | re.S))
    if name == "match":
        need(2)
        return lambda e: bool(re.search(_s(A[1](e)), _s(A[0](e))))
    if name == "isnull":
        need(1)
        return lambda e: A[0](e) in (None, "")
    if name == "isnotnull":
        need(1)
        return lambda e: A[0](e) not in (None, "")
    if name == "if":
        need(3)
        return lambda e: A[1](e) if A[0](e) else A[2](e)
    if name == "case":
        return lambda e: next((A[i + 1](e) for i in range(0, len(A) - 1, 2) if A[i](e)), None)
    if name == "coalesce":
        return lambda e: next((v for a in A if (v := a(e)) not in (None, "")), None)
    if name == "substr":
        need(2)
        return lambda e: _s(A[0](e))[int(num(A[1](e)) or 1) - 1:][:int(num(A[2](e))) if len(A) > 2 else None]
    if name == "split":
        need(2)
        return lambda e: _s(A[0](e)).split(_s(A[1](e)))
    if name == "mvindex":
        need(2)
        return lambda e: (lambda v, i: v[i] if isinstance(v, list) and -len(v) <= i < len(v) else None)(A[0](e), int(num(A[1](e)) or 0))
    if name == "now":
        return lambda e: time.time()
    if name == "strftime":
        need(2)
        return lambda e: time.strftime(_s(A[1](e)), time.gmtime(num(A[0](e)) or 0))
    if name == "cidrmatch":
        need(2)
        import ipaddress
        def f(e):
            try:
                return ipaddress.ip_address(_s(A[1](e))) in ipaddress.ip_network(_s(A[0](e)), strict=False)
            except ValueError:
                return False
        return f
    raise SPLError(f"Unknown function {name}(). Supported: len lower upper round tonumber tostring like match isnull isnotnull if case coalesce substr split mvindex now strftime cidrmatch abs")


def expr(s):
    # in eval/where, * is always multiplication: space it out (outside quotes) so it isn't read as a wildcard
    parts = re.split(r'("(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\')', s)
    s = "".join(p if i % 2 else p.replace("*", " * ") for i, p in enumerate(parts))
    return ExprParser(tokenize(s)).parse()


# ------------------------------------------------------------------ commands
def _fieldlist(s):
    return [f for f in re.split(r"[\s,]+", s.strip()) if f]


def _span(s):
    m = re.fullmatch(r"(\d+)\s*(s|m|min|h|d)", s.strip())
    if not m:
        raise SPLError(f"Bad span '{s}'. Use e.g. span=5m or span=1h.")
    return int(m.group(1)) * {"s": 1, "m": 60, "min": 60, "h": 3600, "d": 86400}[m.group(2)]


AGG_RX = re.compile(r"(count|dc|distinct_count|sum|avg|mean|min|max|values|list|earliest|latest|first|last|range|median)\s*(?:\(\s*([^)]*?)\s*\))?(?:\s+as\s+([\w.]+))?", re.I)


def _stats(rows, spec):
    m = re.match(r"(.*?)(?:\s+by\s+(.+))?$", spec.strip(), re.I | re.S)
    aggs_s, by_s = m.group(1), m.group(2)
    aggs = []
    for a in re.split(r",\s*(?![^()]*\))|\s+(?=(?:count|dc|distinct_count|sum|avg|mean|min|max|values|list|earliest|latest|first|last|range|median)\b)", aggs_s.strip()):
        a = a.strip()
        if not a:
            continue
        mm = AGG_RX.fullmatch(a)
        if not mm:
            raise SPLError(f"Don't understand '{a}' in stats. Try: count, count(field), dc(field), sum(field), avg(field), values(field) ... by field")
        fn, fld, alias = mm.group(1).lower(), mm.group(2), mm.group(3)
        if fn != "count" and not fld:
            raise SPLError(f"{fn} needs a field, e.g. {fn}(bytes).")
        name = alias or (f"{fn}({fld})" if fld else "count")
        aggs.append((fn, fld, name))
    if not aggs:
        raise SPLError("stats needs at least one function, e.g. stats count by src_ip")
    by = _fieldlist(by_s) if by_s else []
    groups = OrderedDict()
    for r in rows:
        key = tuple(_s(get(r, f)) if get(r, f) is not None else None for f in by)
        if by and any(k is None for k in key):
            continue
        groups.setdefault(key, []).append(r)
    out = []
    for key, items in groups.items():
        row = OrderedDict(zip(by, key))
        for fn, fld, name in aggs:
            vals = [get(i, fld) for i in items] if fld else []
            vals = [v for v in vals if v is not None]
            nums = [num(v) for v in vals if num(v) is not None]
            if fn == "count":
                v = len(items) if not fld else len(vals)
            elif fn in ("dc", "distinct_count"):
                v = len(set(map(_s, vals)))
            elif fn == "sum":
                v = sum(nums)
            elif fn in ("avg", "mean"):
                v = round(sum(nums) / len(nums), 2) if nums else None
            elif fn == "median":
                v = sorted(nums)[len(nums) // 2] if nums else None
            elif fn == "min":
                v = min(nums) if nums else (min(map(_s, vals)) if vals else None)
            elif fn == "max":
                v = max(nums) if nums else (max(map(_s, vals)) if vals else None)
            elif fn == "range":
                v = (max(nums) - min(nums)) if nums else None
            elif fn == "values":
                v = sorted(set(map(_s, vals)))[:100]
            elif fn == "list":
                v = list(map(_s, vals))[:100]
            elif fn in ("earliest", "latest"):     # by event time, whatever order the rows are in
                tv = [(i.get("_time", 0), get(i, fld)) for i in items if get(i, fld) is not None]
                v = (min(tv, key=lambda x: x[0]) if fn == "earliest" else max(tv, key=lambda x: x[0]))[1] if tv else None
            elif fn == "first":                    # first and last are in result order (newest first, as Splunk returns events)
                v = vals[0] if vals else None
            else:
                v = vals[-1] if vals else None
            row[name] = v
        out.append(row)
    if not by and not out:
        out = [OrderedDict((name, 0 if fn in ("count", "dc", "distinct_count", "sum") else None) for fn, _, name in aggs)]
    return out


def _sort(rows, spec):
    toks = _fieldlist(spec)
    limit = None
    if toks and toks[0].isdigit():
        limit = int(toks.pop(0))
    keys = []
    for t in toks:
        desc = t.startswith("-")
        f = t.lstrip("+-")
        m = re.fullmatch(r"(num|str)\((.+)\)", f)
        if m:
            f = m.group(2)
        keys.append((f, desc))
    for f, desc in reversed(keys):
        def k(r, f=f):
            v = get(r, f)
            n = num(v)
            return (0, n, "") if n is not None else (1 if v is None else 0, math.inf if v is None else 0, _s(v).lower())
        rows = sorted(rows, key=k, reverse=desc)
    return rows[:limit] if limit else rows


def _top(rows, spec, rare=False):
    opts = dict(re.findall(r"(\w+)=(\S+)", spec))
    rest = re.sub(r"\w+=\S+", "", spec)
    m = re.match(r"\s*(.+?)(?:\s+by\s+(.+))?\s*$", rest, re.I)
    if not m:
        raise SPLError("top needs a field, e.g. top limit=5 src_ip")
    fields, by = _fieldlist(m.group(1)), _fieldlist(m.group(2)) if m.group(2) else []
    limit = int(opts.get("limit", 10))
    groups = OrderedDict()
    for r in rows:
        groups.setdefault(tuple(_s(get(r, b)) for b in by), []).append(r)
    out = []
    for g, items in groups.items():
        c = Counter(tuple(_s(get(r, f)) for f in fields) for r in items if all(get(r, f) is not None for f in fields))
        total = sum(c.values()) or 1
        ranked = c.most_common()
        if rare:
            ranked = sorted(ranked, key=lambda kv: kv[1])
        for vals, n in ranked[:limit]:
            out.append(OrderedDict(list(zip(by, g)) + list(zip(fields, vals)) + [("count", n), ("percent", round(n * 100 / total, 2))]))
    return out


def _rex(rows, spec):
    m = re.match(r'\s*(?:field=(\S+)\s+)?(?:max_match=\d+\s+)?"((?:[^"\\]|\\.)*)"\s*$', spec)
    if not m:
        raise SPLError('rex needs a quoted regex, e.g. rex field=_raw "user=(?<user>\\w+)"')
    field = m.group(1) or "_raw"
    pat = m.group(2).replace('\\"', '"')
    pat = re.sub(r"\(\?<([A-Za-z_]\w*)>", r"(?P<\1>", pat)
    try:
        rx = re.compile(pat)
    except re.error as e:
        raise SPLError(f"Bad regex in rex: {e}")
    if not rx.groupindex:
        raise SPLError("rex needs at least one named group, e.g. (?<ip>\\d+\\.\\d+\\.\\d+\\.\\d+)")
    out = []
    for r in rows:
        mm = rx.search(_s(get(r, field)))
        if mm:
            r = dict(r)
            r.update({k: v for k, v in mm.groupdict().items() if v is not None})
        out.append(r)
    return out


def _timechart(rows, spec, earliest, latest):
    opts = dict(re.findall(r"(span)=(\S+)", spec))
    rest = re.sub(r"span=\S+", "", spec).strip() or "count"
    span = _span(opts["span"]) if "span" in opts else max(60, int((latest - earliest) / 60 // 60 * 60) or 60)
    m = re.match(r"(.*?)(?:\s+by\s+(\S+))?$", rest, re.I)
    agg, by = m.group(1).strip() or "count", m.group(2)
    buckets = OrderedDict()
    t0 = int(earliest // span * span)
    for t in range(t0, int(latest) + 1, span):
        buckets[t] = []
    for r in rows:
        b = int(r["_time"] // span * span)
        buckets.setdefault(b, []).append(r)
    out = []
    if by:
        keys = sorted({_s(get(r, by)) for r in rows if get(r, by) is not None})[:10]
        for b, items in sorted(buckets.items()):
            row = OrderedDict([("_time", b)])
            for k in keys:
                sub = [i for i in items if _s(get(i, by)) == k]
                row[k] = list(_stats(sub, agg)[0].values())[0] if sub else 0
            out.append(row)
    else:
        for b, items in sorted(buckets.items()):
            row = OrderedDict([("_time", b)])
            row.update(_stats(items, agg)[0])
            out.append(row)
    return out


def run(query, source, now=None, earliest=None, latest=None, max_events=500):
    """source(earliest, latest) -> list of events (sorted by time). Returns a result dict for the UI."""
    now = now or time.time()
    q = query.strip()
    if q.lower().startswith("search "):
        q = q[7:]
    parts = split_pipes(q)
    sp = SearchParser(tokenize(parts[0]))
    pred = sp.parse()
    e0 = rel_time(sp.earliest, now) if sp.earliest else (earliest if earliest is not None else now - 86400)
    e1 = rel_time(sp.latest, now) if sp.latest else (latest if latest is not None else now)
    rows = [e for e in source(e0, e1) if e0 <= e["_time"] <= e1 and pred(e)]
    rows.sort(key=lambda e: e["_time"], reverse=True)
    scanned = len(rows)
    table, columns = False, None
    for raw in parts[1:]:
        if not raw:
            raise SPLError("Empty command between pipes ( | | ).")
        name, _, arg = raw.partition(" ")
        name = name.lower()
        arg = arg.strip()
        if name not in COMMANDS:
            raise SPLError(f"Unknown command '{name}'. Supported: {', '.join(COMMANDS)}")
        if name == "search":
            p = SearchParser(tokenize(arg)).parse()
            rows = [r for r in rows if p(r)]
        elif name == "where":
            f = expr(arg)
            rows = [r for r in rows if f(r)]
        elif name == "eval":
            for a in re.split(r",\s*(?=[\w.]+\s*=(?!=))", arg):
                m = re.match(r"\s*([\w.]+)\s*=(?!=)\s*(.+)$", a, re.S)
                if not m:
                    raise SPLError("eval looks like: eval new_field = expression")
                fld, f = m.group(1), expr(m.group(2))
                rows = [dict(r, **{fld: f(r)}) for r in rows]
        elif name == "stats":
            rows, table = _stats(rows, arg), True
        elif name in ("top", "rare"):
            rows, table = _top(rows, arg, rare=name == "rare"), True
        elif name == "timechart":
            rows, table = _timechart(rows, arg, e0, e1), True
        elif name in ("bin", "bucket"):
            m = re.match(r"(\S+)\s+span=(\S+)", arg)
            if not m:
                raise SPLError("bin looks like: bin _time span=5m")
            s = _span(m.group(2))
            rows = [dict(r, **{m.group(1): int(num(get(r, m.group(1))) or 0) // s * s}) for r in rows]
        elif name == "table":
            columns, table = _fieldlist(arg), True
            if not columns:
                raise SPLError("table needs field names, e.g. table _time host user")
            rows = [OrderedDict((c, get(r, c)) for c in columns) for r in rows]
        elif name == "fields":
            if arg.startswith("-"):
                drop = set(_fieldlist(arg[1:]))
                rows = [{k: v for k, v in r.items() if k not in drop} for r in rows]
            else:
                keep = _fieldlist(arg.lstrip("+"))
                rows = [OrderedDict([(k, get(r, k)) for k in keep] + ([("_time", r["_time"])] if "_time" in r and "_time" not in keep and not table else [])
                                    + ([("_raw", r["_raw"])] if "_raw" in r and not table else [])) for r in rows]
        elif name == "sort":
            rows = _sort(rows, arg)
        elif name == "head":
            rows = rows[:int(arg or 10)]
        elif name == "tail":
            rows = rows[-int(arg or 10):]
        elif name == "reverse":
            rows = rows[::-1]
        elif name == "dedup":
            fl = [f for f in _fieldlist(arg) if not f.isdigit()]
            if not fl:
                raise SPLError("dedup needs a field, e.g. dedup src_ip")
            seen, out = set(), []
            for r in rows:
                k = tuple(_s(get(r, f)) for f in fl)
                if k not in seen:
                    seen.add(k)
                    out.append(r)
            rows = out
        elif name == "rename":
            pairs = re.findall(r"([\w.()*]+)\s+as\s+([\w.]+)", arg, re.I)
            if not pairs:
                raise SPLError("rename looks like: rename src_ip as attacker")
            def ren(r):
                r = OrderedDict(r)
                for a, b in pairs:
                    if a in r:
                        r = OrderedDict((b if k == a else k, v) for k, v in r.items())
                return r
            rows = [ren(r) for r in rows]
        elif name == "rex":
            rows = _rex(rows, arg)
    if table:
        cols = columns or (list(rows[0].keys()) if rows else [])
        for r in rows:
            for k in r:
                if k not in cols:
                    cols.append(k)
        return {"type": "table", "columns": cols, "rows": [[_cell(r.get(c), c) for c in cols] for r in rows[:2000]],
                "total": len(rows), "scanned": scanned, "earliest": e0, "latest": e1}
    return {"type": "events", "events": rows[:max_events], "total": len(rows), "scanned": scanned, "earliest": e0, "latest": e1,
            "_all": rows}


def _cell(v, col):
    if col == "_time" and num(v) is not None:
        return fmt_time(num(v))
    if isinstance(v, list):
        return "\n".join(map(_s, v))
    return _s(v) if v is not None else ""
