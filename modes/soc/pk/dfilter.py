"""Wireshark display filters (the 4.x syntax): fields and protocols, ==  !=  ===  ~=  >  <  >=  <=  contains  matches/~,
and/or/not (&& || !), parentheses, membership sets  in {80 443 8000..8080}, CIDR (ip.addr == 10.0.0.0/8),
functions len() lower() upper() count(), and field-to-field comparisons. Multi-value fields follow Wireshark's rules:
"==" matches if ANY value matches, "!=" only if ALL values differ (so ip.addr != X really hides X).
"""
import ipaddress
import re

from . import fields as FD


class FilterError(ValueError):
    pass


# ------------------------------------------------------------------------------------------------ tokenizer
TOKEN_RE = re.compile(r"""
    (?P<ws>\s+)
  | (?P<str>"(?:[^"\\]|\\.)*")
  | (?P<op>===|==|!=|~=|>=|<=|&&|\|\||\.\.|[><!~(){}\[\],:&])
  | (?P<word>[A-Za-z0-9_.\-/:]+)
""", re.X)

WORD_OPS = {"eq": "==", "ne": "!=", "gt": ">", "lt": "<", "ge": ">=", "le": "<=", "and": "&&", "or": "||", "not": "!",
            "contains": "contains", "matches": "~", "in": "in", "all_eq": "===", "any_ne": "~="}


def tokenize(text):
    toks, i = [], 0
    while i < len(text):
        m = TOKEN_RE.match(text, i)
        if not m:
            raise FilterError(f'"{text[i]}" was unexpected in this context.')
        i = m.end()
        kind = m.lastgroup
        v = m.group()
        if kind == "ws":
            continue
        if kind == "word":
            lw = v.lower()
            if lw in WORD_OPS:
                toks.append(("op", WORD_OPS[lw]))
                continue
            # "a..b" inside a set arrives as one word - split it
            if ".." in v and not re.fullmatch(r"\d+\.\d+\.\d+\.\d+", v):
                a, b = v.split("..", 1)
                toks += [("word", a), ("op", ".."), ("word", b)]
                continue
        if kind == "op" and v == ":" and toks and toks[-1][0] == "word":
            toks[-1] = ("word", toks[-1][1] + ":")      # glue odd MAC/bytes forms back together
            continue
        toks.append((kind, v))
    return toks


# ------------------------------------------------------------------------------------------------ parser -> AST
class Parser:
    def __init__(self, text):
        self.text = text
        self.t = tokenize(text)
        self.i = 0

    def peek(self, k=0):
        return self.t[self.i + k] if self.i + k < len(self.t) else (None, None)

    def take(self):
        tok = self.peek()
        self.i += 1
        return tok

    def expect(self, v):
        k, x = self.take()
        if x != v:
            raise FilterError(f'Expected "{v}" here.' if x is None else f'"{x}" was unexpected in this context (expected "{v}").')

    def parse(self):
        if not self.t:
            return None
        node = self.p_or()
        if self.i < len(self.t):
            raise FilterError(f'"{self.peek()[1]}" was unexpected in this context.')
        return node

    def p_or(self):
        n = self.p_and()
        while self.peek() == ("op", "||"):
            self.take()
            n = ("or", n, self.p_and())
        return n

    def p_and(self):
        n = self.p_not()
        while self.peek() == ("op", "&&"):
            self.take()
            n = ("and", n, self.p_not())
        return n

    def p_not(self):
        if self.peek() == ("op", "!"):
            self.take()
            return ("not", self.p_not())
        return self.p_test()

    def p_test(self):
        if self.peek() == ("op", "("):
            self.take()
            n = self.p_or()
            self.expect(")")
            return n
        left = self.p_value()
        k, v = self.peek()
        if k == "op" and v == "&":
            self.take()
            right = self.p_value()
            return ("bitand", left, right)
        if k == "op" and v in ("==", "!=", "===", "~=", ">", "<", ">=", "<=", "contains", "~"):
            self.take()
            right = self.p_value()
            return ("cmp", v, left, right)
        if k == "op" and v == "!" and self.peek(1) == ("op", "in"):
            self.take()
            self.take()
            return ("not", ("in", left, self.p_set()))
        if k == "op" and v == "in":
            self.take()
            return ("in", left, self.p_set())
        if left[0] != "field":
            raise FilterError(f'"{left[1]}" is neither a field nor a protocol name.' if left[0] == "lit" else "A function needs a comparison here.")
        return ("exists", left)

    def p_set(self):
        self.expect("{")
        items = []
        while True:
            k, v = self.peek()
            if v == "}":
                self.take()
                break
            if items:
                if v != ",":
                    raise FilterError(f'"{v}" was unexpected in this context. (Separate set items with commas: {{80, 443}})' if v else 'Missing "}" at the end of the set.')
                self.take()
                k, v = self.peek()
            if k is None:
                raise FilterError('Missing "}" at the end of the set.')
            a = self.p_value()
            if self.peek() == ("op", ".."):
                self.take()
                items.append(("range", a, self.p_value()))
            else:
                items.append(a)
        if not items:
            raise FilterError("Empty set.")
        return items

    def p_value(self):
        k, v = self.take()
        if k is None:
            raise FilterError("The filter ends too early - something is missing after the last word.")
        if k == "str":
            return ("lit", bytes(v[1:-1], "utf-8").decode("unicode_escape"), True)
        if k == "op":
            raise FilterError(f'"{v}" was unexpected in this context.')
        if self.peek() == ("op", "(") and v.lower() in ("len", "lower", "upper", "count"):
            self.take()
            arg = self.p_value()
            self.expect(")")
            if arg[0] != "field":
                raise FilterError(f"{v}() needs a field inside the brackets.")
            return ("func", v.lower(), arg)
        name = v.rstrip(":")
        if FD.known(name):
            return ("field", name)
        return ("lit", v, False)


# ------------------------------------------------------------------------------------------------ literal conversion
def _int(s, field):
    s = s.strip()
    try:
        if s.lower().startswith("0x"):
            return int(s, 16)
        if re.fullmatch(r"-?\d+", s):
            return int(s)
        if re.fullmatch(r"-?\d*\.\d+", s):
            return float(s)
    except ValueError:
        pass
    if s.lower() in ("true", "false"):
        return 1 if s.lower() == "true" else 0
    raise FilterError(f'"{s}" is not a valid number for {field}.')


def _mac(s, field):
    h = re.sub(r"[:.\-]", "", s).lower()
    if not re.fullmatch(r"[0-9a-f]{12}", h):
        raise FilterError(f'"{s}" is not a valid Ethernet (MAC) address for {field}.')
    return ":".join(h[i:i + 2] for i in range(0, 12, 2))


def _ip(s, field):
    try:
        if "/" in s:
            return ipaddress.ip_network(s, strict=False)
        return ipaddress.ip_address(s)
    except ValueError:
        raise FilterError(f'"{s}" is not a valid hostname or IPv4 address for {field}.')


def _bytes(s, quoted):
    if quoted:
        return s.encode("latin-1", "replace")
    h = s.replace(":", "").replace("-", "").replace(".", "")
    if re.fullmatch(r"([0-9a-fA-F]{2})+", h) and (":" in s or "-" in s or len(h) <= 2):
        return bytes.fromhex(h)
    return s.encode()


def convert(lit, ftype, field):
    _k, s, quoted = lit
    if ftype in ("uint", "int", "time", "float"):
        if quoted:
            raise FilterError(f'{field} is a number - "{s}" is a string. Drop the quotes.')
        return _int(s, field)
    if ftype == "bool":
        if quoted:
            raise FilterError(f"{field} is a flag: compare it with 1 or 0 (or True / False).")
        v = s.lower()
        if v in ("1", "true"):
            return True
        if v in ("0", "false"):
            return False
        raise FilterError(f'"{s}" is not valid for {field} - use 1 or 0.')
    if ftype == "ipv4":
        return _ip(s, field)
    if ftype == "ether":
        return _mac(s, field)
    if ftype in ("string",):
        return s
    if ftype in ("bytes", "proto"):
        return _bytes(s, quoted)
    return s


# ------------------------------------------------------------------------------------------------ evaluation
def _values(p, node):
    """All values a value-node has in packet p, plus the type they are."""
    if node[0] == "field":
        name = node[1]
        t = FD.ftype(name)
        if t == "proto":
            return ([_proto_bytes(p, name)] if name in p.fields else []), "bytes"
        return list(p.fields.get(name, [])), t
    if node[0] == "func":
        fn, arg = node[1], node[2]
        vals, t = _values(p, arg)
        if fn == "count":
            return [len(vals)], "uint"
        if fn == "len":
            return [len(v) if isinstance(v, (str, bytes)) else len(str(v)) for v in vals], "uint"
        if t not in ("string",):
            raise FilterError(f"{fn}() only works on text fields.")
        return [v.lower() if fn == "lower" else v.upper() for v in vals], "string"
    raise FilterError("Unexpected literal.")


def _proto_bytes(p, name):
    if name in ("frame", "eth"):
        return p.data
    if name in ("ip", "tcp", "udp", "icmp"):
        return p.payload if name != "ip" else p.data[14:]
    return p.payload


def _ftype_of(node):
    if node[0] == "field":
        t = FD.ftype(node[1])
        return "bytes" if t == "proto" else t
    if node[0] == "func":
        return "uint" if node[1] in ("len", "count") else "string"
    return None


def _cmp_one(op, a, b, t):
    if t == "ipv4":
        a = ipaddress.ip_address(a)
        if isinstance(b, ipaddress.IPv4Network):
            inside = a in b
            if op in ("==", "===", "~=", "!="):
                return inside if op in ("==", "===") else not inside
            raise FilterError("Use == or != with a network range (CIDR).")
        if isinstance(b, str):
            b = ipaddress.ip_address(b)
    if t == "bool":
        a, b = bool(a), bool(b)
    if t == "bytes" and isinstance(a, str):
        a = a.encode("latin-1", "replace")
    if op == "contains":
        if t in ("string",):
            return str(b) in str(a)
        if t == "bytes":
            return (b if isinstance(b, bytes) else str(b).encode()) in a
        raise FilterError("contains only works on text, bytes and protocols.")
    if op == "~":
        if t not in ("string", "bytes"):
            raise FilterError("matches only works on text, bytes and protocols.")
        try:
            hay = a.decode("latin-1") if isinstance(a, bytes) else str(a)
            return re.search(str(b if not isinstance(b, bytes) else b.decode("latin-1")), hay, re.I | re.S) is not None
        except re.error as e:
            raise FilterError(f"That regular expression is broken: {e}")
    if op in ("==", "===", "!=", "~="):
        eq = a == b
        return eq if op in ("==", "===") else not eq
    try:
        if t == "ether" or t == "bool":
            raise FilterError(f"{op} can't be used with this kind of field.")
        return {">": a > b, "<": a < b, ">=": a >= b, "<=": a <= b}[op]
    except TypeError:
        raise FilterError(f"Can't compare those with {op}.")


def evaluate(node, p):
    k = node[0]
    if k == "and":
        return evaluate(node[1], p) and evaluate(node[2], p)
    if k == "or":
        return evaluate(node[1], p) or evaluate(node[2], p)
    if k == "not":
        return not evaluate(node[1], p)
    if k == "exists":
        return node[1][1] in p.fields
    if k == "bitand":
        lv, _t = _values(p, node[1])
        return any(int(a) & node[2][3] for a in lv)
    if k == "cmp":
        _, op, left, right = node
        lv, lt = _values(p, left)
        if right[0] in ("field", "func"):
            rvals, _rt = _values(p, right)
        else:
            rvals = [right[3]]                      # pre-converted literal
        if not lv or not rvals:
            return False
        if op in ("!=",):
            return all(_cmp_one("!=", a, b, lt) for a in lv for b in rvals)
        if op == "===":
            return all(any(_cmp_one("==", a, b, lt) for b in rvals) for a in lv)
        return any(_cmp_one(op, a, b, lt) for a in lv for b in rvals)
    if k == "in":
        _, left, items = node
        lv, lt = _values(p, left)
        for a in lv:
            for it in items:
                if it[0] == "range":
                    if lt in ("ipv4",):
                        if ipaddress.ip_address(it[1][3]) <= ipaddress.ip_address(a) <= ipaddress.ip_address(it[2][3]):
                            return True
                    elif it[1][3] <= a <= it[2][3]:
                        return True
                elif _cmp_one("==", a, it[3], lt):
                    return True
        return False
    raise FilterError("Bad filter.")


def _prepare(node):
    """Type-check the tree and convert every literal to the type of the field it is compared with (once, not per packet)."""
    k = node[0]
    if k in ("and", "or"):
        return (k, _prepare(node[1]), _prepare(node[2]))
    if k == "not":
        return ("not", _prepare(node[1]))
    if k == "exists":
        return node
    if k == "bitand":
        left, right = node[1], node[2]
        if left[0] != "field" or _ftype_of(left) not in ("uint", "int"):
            raise FilterError("& (bitwise AND) needs a number field on the left, e.g. tcp.flags & 0x02")
        if right[0] != "lit":
            raise FilterError("& needs a number on the right.")
        return ("bitand", left, ("lit", right[1], right[2], int(convert(right, "uint", left[1]))))
    if k == "cmp":
        _, op, left, right = node
        if left[0] == "lit" and right[0] in ("field", "func"):
            left, right = right, left
            op = {">": "<", "<": ">", ">=": "<=", "<=": ">="}.get(op, op)
        if left[0] == "lit":
            raise FilterError(f'"{left[1]}" is neither a field nor a protocol name.')
        lt = _ftype_of(left)
        if lt == "proto" or (left[0] == "field" and FD.ftype(left[1]) == "proto" and op not in ("contains", "~", "==", "!=")):
            raise FilterError(f'"{left[1]}" is a protocol: you can only use contains or matches with it.')
        if op == "contains" and lt in ("uint", "int", "bool", "ipv4", "ether", "time"):
            raise FilterError(f'{left[1] if left[0] == "field" else "That"} is not text - "contains" needs a text or bytes field.')
        if right[0] == "lit":
            right = ("lit", right[1], right[2], convert(right, lt, left[1] if left[0] == "field" else left[1] + "()") if op != "~" else right[1])
        return ("cmp", op, left, right)
    if k == "in":
        _, left, items = node
        lt = _ftype_of(left)
        out = []
        for it in items:
            if it[0] == "range":
                out.append(("range", ("lit", it[1][1], it[1][2], convert(it[1], lt, left[1])), ("lit", it[2][1], it[2][2], convert(it[2], lt, left[1]))))
            elif it[0] == "lit":
                out.append(("lit", it[1], it[2], convert(it, lt, left[1])))
            else:
                raise FilterError("Sets can only hold values.")
        return ("in", left, out)
    raise FilterError("Bad filter.")


def compile_filter(text):
    """Returns (fn or None, error or None). An empty filter shows everything."""
    text = (text or "").strip()
    if not text:
        return None, None
    try:
        ast = Parser(text).parse()
        if ast is None:
            return None, None
        ast = _prepare(ast)
    except FilterError as e:
        return None, str(e)
    except RecursionError:
        return None, "That filter is nested too deeply."
    return (lambda p: evaluate(ast, p)), None


def apply(text, packets):
    fn, err = compile_filter(text)
    if err:
        raise FilterError(err)
    if fn is None:
        return [p.no for p in packets]
    out = []
    for p in packets:
        try:
            if fn(p):
                out.append(p.no)
        except FilterError:
            raise
        except (TypeError, ValueError):
            continue
    return out


def check(text):
    fn, err = compile_filter(text)
    return {"ok": err is None, "error": err, "empty": fn is None and err is None}
