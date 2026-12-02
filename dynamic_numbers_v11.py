"""
Dynamic Numbers and Stateful Operators - v1.1 reference evaluator
Spec author: Mert Atakan

Implements (per the v1.1 spec):
  1. 5-tuple state S = (v, v_lat, H, g, abs_null), m(S) = |v| + |v_lat| + |H| + g
     exact equality (=) vs value equivalence (equiv_v)
  2. plain + and - (with Kesselring synthesis in +), cross-operator memory coupling with ◊_seq
  3. polymorphic, unlabeled meta-identity ι (m = 0) with explicit guards in every binary operator
  4. Joker contact counter k = count(contact tags in H_x) + 1
  5. Bipolar closure (Class II, W_clone = m(S))
  6. Class I (strict conservation) vs Class II (open ledger) bookkeeping
  7. real tokenizer/parser + 3-phase engine (P1 multiplication & Joker, P2 Atakan Reaction, P3 L-to-R)
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

THETA_K = 5.0          # Kesselring synthesis threshold
RHO = 8.0              # Atakan Reaction threshold (spec: m(T) >= rho)
CONTACT_PREFIX = "c:"  # tag marking Joker contact records in H_x


# ----------------------------------------------------------------------------
# States
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class DynamicNumber:
    v: float
    v_lat: float = 0.0
    H: Tuple[str, ...] = ()
    g: float = 0.0
    abs_null: bool = False

    @property
    def m(self) -> float:
        return abs(self.v) + abs(self.v_lat) + len(self.H) + self.g


@dataclass(frozen=True)
class Iota:
    """Polymorphic, unlabeled meta-level identity ι (m = 0); NOT a state, never in the mass budget."""

    @property
    def m(self) -> float:
        return 0.0


@dataclass(frozen=True)
class BipolarPair:
    left: object
    right: object

    @property
    def m(self) -> float:
        return self.left.m + self.right.m


def equiv_v(a, b) -> bool:
    """Value equivalence (≡_v): only the scalar value is compared."""
    return a.v == b.v


def iota(op=None) -> Iota:
    """Single polymorphic ι; the optional `op` argument is accepted for backward compatibility and ignored."""
    return Iota()


def make_zero_M() -> DynamicNumber:
    return DynamicNumber(0.0, 0.0, ("⊥",), 0.0, True)


def make_zero_N(v_lat: float, g: float = 1.0) -> DynamicNumber:
    if g < 1:
        raise ValueError("0_N requires g >= 1")
    return DynamicNumber(0.0, float(v_lat), ("susp",), float(g), False)


def revive(s: DynamicNumber) -> DynamicNumber:
    """Reviver R (Class I, ΔM = 0): converts 1 unit of tension into a [rev] history entry."""
    if s.abs_null:
        return s
    if s.v == 0 and s.v_lat != 0 and s.g >= 1:
        return DynamicNumber(s.v_lat, 0.0, s.H + ("rev",), s.g - 1.0, False)
    return s


def suspend(s: DynamicNumber) -> DynamicNumber:
    """Exact inverse of revive (Class I). Defined only for states produced by revive."""
    if (not s.abs_null) and s.v_lat == 0 and s.v != 0 and s.H and s.H[-1] == "rev":
        return DynamicNumber(0.0, s.v, s.H[:-1], s.g + 1.0, False)
    raise ValueError("suspend() is the exact inverse of revive(); general suspension changes mass")


# ----------------------------------------------------------------------------
# Number formatting
# ----------------------------------------------------------------------------
def _n(x) -> str:
    x = float(x)
    if x == 0:
        return "0"
    return str(int(x)) if x == int(x) else f"{x:g}"


def fs(s) -> str:
    if isinstance(s, Iota):
        return "ι"
    if isinstance(s, BipolarPair):
        return f"⟨{fs(s.left)} ∥ {fs(s.right)}⟩ m={_n(s.m)}"
    tag = " [0M]" if s.abs_null else ""
    return f"({_n(s.v)}, {_n(s.v_lat)}, [{', '.join(s.H)}], {_n(s.g)}, m={_n(s.m)}){tag}"


# ----------------------------------------------------------------------------
# Raw binary operators (plain states only; closure & ledger live in the engine)
# ----------------------------------------------------------------------------
def _guard(op: str, a, b):
    """Polymorphic ι guard (Class I, ΔM = 0).
    Right operand ι: identity for every operator (+, -, *, ◊).
    Left operand ι: two-sided identity only for '+' and '*'; '-' and '◊' are not commutative -> TypeError."""
    if isinstance(b, Iota):
        return True, a
    if isinstance(a, Iota):
        if op in ("+", "*"):
            return True, b
        raise TypeError(f"ι cannot be a left operand of '{op}'")
    return False, None


def add(s1, s2, theta_K: float = THETA_K):
    h, r = _guard("+", s1, s2)
    if h:
        return r
    if s1.v == -s2.v and s1.v != 0 and (s1.g + s2.g) >= theta_K:
        return BipolarPair(s1, s2)  # ⊕K, Class I
    return DynamicNumber(s1.v + s2.v, s1.v_lat + s2.v_lat, s1.H + ("+",), s1.g + s2.g)


def sub(s1, s2):
    h, r = _guard("-", s1, s2)
    if h:
        return r
    return DynamicNumber(s1.v - s2.v, s1.v_lat + s2.v_lat, s1.H + ("-",), s1.g + s2.g)


def std_mul(s1, s2):
    h, r = _guard("*", s1, s2)
    if h:
        return r
    return DynamicNumber(s1.v * s2.v, s1.v_lat + s2.v_lat, s1.H + ("×",), s1.g + s2.g)


def atakan_seq(s1, s2):
    """◊_seq: reads the LAST history entry of the left operand (cross-operator memory coupling)."""
    h, r = _guard("◊", s1, s2)
    if h:
        return r
    if s1.H and s1.H[-1] == "+":  # phase shift to subtraction, +1 phase-reversal tension
        return DynamicNumber(s1.v - s2.v, s1.v_lat + s2.v_lat, s1.H + ("-",), s1.g + 1.0)
    return DynamicNumber(s1.v + s2.v, s1.v_lat + s2.v_lat, s1.H + ("+",), s1.g)


def contact_count(x: DynamicNumber) -> int:
    return sum(1 for h in x.H if h.startswith(CONTACT_PREFIX))


def joker_contact(coeff: DynamicNumber, x: DynamicNumber, label: str):
    """c · x with k = (number of contact tags in H_x) + 1.
    odd k : T = c·v_x (direct binding)
    even k: coefficient sign inverted, g + 2, then bound."""
    k = contact_count(x) + 1
    x_next = DynamicNumber(x.v, x.v_lat, x.H + (CONTACT_PREFIX + label,), x.g)
    if k % 2 == 1:
        t = DynamicNumber(coeff.v * x.v, coeff.v_lat, coeff.H + (f"·x{k}",), coeff.g)
    else:
        t = DynamicNumber((0.0 - coeff.v) * x.v, coeff.v_lat, coeff.H + ("inv", f"·x{k}"), coeff.g + 2.0)
    return t, x_next


# ----------------------------------------------------------------------------
# Ledger entries and engine context
# ----------------------------------------------------------------------------
@dataclass
class Entry:
    phase: str
    op: str
    desc: str
    cls: str                 # 'I' strict conservation, 'II' open ledger
    m_before: float          # measured mass of the participating objects before
    m_after: float           # measured mass after
    phi: float               # consumed operand mass exported to environment
    w: float                 # operator work (survivor delta + clone cost)
    bound: Optional[float]   # rule-imposed upper bound on NET mass growth (m_after - m_before)
    result: str


class LinearityError(Exception):
    pass


class Ctx:
    def __init__(self, env: Dict[str, object], jokers, rho: float, theta_K: float):
        self.env = dict(env)
        self.jokers = set(jokers)
        for j in self.jokers:
            if j not in env:
                raise KeyError(f"joker {j!r} not in environment")
        self.joker_state = {j: env[j] for j in self.jokers}
        self.used = set()
        self.rho = rho
        self.theta_K = theta_K
        self.entries: List[Entry] = []
        self.lit_mass = 0.0
        self.nlit = 0

    def rec(self, e: Entry) -> None:
        self.entries.append(e)

    def fetch(self, name: str):
        if name not in self.env:
            raise KeyError(f"unknown symbol {name!r}")
        val = self.env[name]
        if isinstance(val, Iota):
            return val
        if name in self.used:
            raise LinearityError(f"symbol {name!r} used twice: would clone a state for free")
        self.used.add(name)
        return val

    def literal(self, x: float) -> DynamicNumber:
        name = f"_n{self.nlit}"
        self.nlit += 1
        s = DynamicNumber(float(x))
        self.env[name] = s
        self.used.add(name)
        self.lit_mass += s.m
        return s


@dataclass
class EvalResult:
    expr: str
    result: object
    entries: List[Entry]
    B_initial: float
    B_final: float
    ctx: Ctx


# ----------------------------------------------------------------------------
# apply(): guard -> closure -> plain operator, with ledger recording
# ----------------------------------------------------------------------------
def apply(ctx: Ctx, phase: str, op: str, a, b):
    if isinstance(a, Iota) or isinstance(b, Iota):
        _, res = _guard(op, a, b)
        ctx.rec(Entry(phase, "ι", f"guard '{op}'", "I", a.m + b.m, res.m, 0.0, 0.0, None, fs(res)))
        return res

    pa, pb = isinstance(a, BipolarPair), isinstance(b, BipolarPair)
    if pa and pb:
        raise NotImplementedError("bipolar op bipolar: Known Open Scope (i)")
    if pa or pb:
        S = b if pa else a
        P = a if pa else b
        ctx.rec(Entry(phase, "clone", f"S duplicated for '{op}' closure", "II",
                      S.m, 2 * S.m, 0.0, S.m, None, "W_clone = m(S)"))
        if pa:
            left = apply(ctx, phase, op, P.left, S)
            right = apply(ctx, phase, op, P.right, S)
        else:
            left = apply(ctx, phase, op, S, P.left)
            right = apply(ctx, phase, op, S, P.right)
        return BipolarPair(left, right)

    if op == "+":
        res = add(a, b, ctx.theta_K)
    elif op == "-":
        res = sub(a, b)
    elif op == "*":
        res = std_mul(a, b)
    elif op == "◊":
        res = atakan_seq(a, b)
    else:
        raise ValueError(f"unknown operator {op!r}")

    if isinstance(res, BipolarPair):
        ctx.rec(Entry(phase, "⊕K", "Kesselring synthesis", "I", a.m + b.m, res.m, 0.0, 0.0, None, fs(res)))
        return res

    bound = None
    if op in ("+", "-"):
        bound = 1.0
    elif op == "◊":
        bound = 2.0 if res.H[-1] == "-" else 1.0
    ctx.rec(Entry(phase, op, "", "II", a.m + b.m, res.m, b.m, res.m - a.m, bound, fs(res)))
    return res


# ----------------------------------------------------------------------------
# Tokenizer / parser
# ----------------------------------------------------------------------------
_TOKEN = re.compile(
    r"\s*(?:(?P<num>\d+(?:\.\d+)?)|(?P<id>[A-Za-z_]\w*)|(?P<op>◊|<>|[+\-*·])|(?P<lp>\()|(?P<rp>\)))"
)


def _tokenize(s: str):
    toks, i = [], 0
    while i < len(s):
        if s[i:].strip() == "":
            break
        m = _TOKEN.match(s, i)
        if not m:
            raise SyntaxError(f"bad token at {i}: {s[i:i + 10]!r}")
        kind = m.lastgroup
        toks.append((kind, m.group(kind)))
        i = m.end()
    return toks


def _parse(tokens):
    pos = 0

    def seq(depth):
        nonlocal pos
        items = []
        while pos < len(tokens):
            kind, text = tokens[pos]
            if kind == "rp":
                if depth == 0:
                    raise SyntaxError("unmatched ')'")
                return items
            if kind == "lp":
                pos += 1
                sub_items = seq(depth + 1)
                if pos >= len(tokens) or tokens[pos][0] != "rp":
                    raise SyntaxError("missing ')'")
                pos += 1
                items.append(("group", sub_items))
            elif kind == "id" and text == "R" and pos + 1 < len(tokens) and tokens[pos + 1][0] == "lp":
                pos += 2
                sub_items = seq(depth + 1)
                if pos >= len(tokens) or tokens[pos][0] != "rp":
                    raise SyntaxError("missing ')'")
                pos += 1
                items.append(("R", sub_items))
            elif kind == "num":
                items.append(("num", float(text)))
                pos += 1
            elif kind == "id":
                items.append(("id", text))
                pos += 1
            elif kind == "op":
                items.append(("op", {"·": "*", "<>": "◊"}.get(text, text)))
                pos += 1
        if depth > 0:
            raise SyntaxError("missing ')'")
        return items

    return seq(0)


# ----------------------------------------------------------------------------
# Three-phase evaluation
# ----------------------------------------------------------------------------
def _eval_items(ctx: Ctx, items, depth: int = 0):
    terms, ops = [], []
    expect_term = True
    for it in items:
        if expect_term:
            if it[0] == "op":
                raise SyntaxError("operator where a term was expected")
            terms.append(it)
            expect_term = False
        else:
            if it[0] != "op":
                raise SyntaxError("missing operator between terms")
            ops.append(it[1])
            expect_term = True
    if expect_term:
        raise SyntaxError("empty expression or trailing operator")

    # parenthesised groups are resolved first (innermost-first, left to right)
    vals = []
    for t in terms:
        k = t[0]
        if k == "group":
            vals.append(("v", _eval_items(ctx, t[1], depth + 1), "grp"))
        elif k == "R":
            inner = _eval_items(ctx, t[1], depth + 1)
            if not isinstance(inner, DynamicNumber):
                raise TypeError("R() needs a plain Dynamic Number")
            r = revive(inner)
            ctx.rec(Entry("R", "R", "reviver", "I", inner.m, r.m, 0.0, 0.0, None, fs(r)))
            vals.append(("v", r, "R"))
        elif k == "num":
            vals.append(("v", ctx.literal(t[1]), "lit"))
        else:
            name = t[1]
            if name in ctx.jokers:
                vals.append(("j", name, name))
            else:
                vals.append(("v", ctx.fetch(name), name))

    if vals[0][0] == "j":
        raise ValueError("Joker may only appear as the right operand of '*'")

    # ---- Phase 1: multiplication and Joker contacts, strictly left to right ----
    T = [vals[0]]
    O: List[str] = []
    for i, op in enumerate(ops):
        right = vals[i + 1]
        if op == "*":
            left = T[-1]
            if right[0] == "j":
                coeff = left[1]
                if isinstance(coeff, Iota):
                    raise TypeError("Joker coefficient cannot be ι")
                if not isinstance(coeff, DynamicNumber):
                    raise NotImplementedError("Joker contact with a bipolar coefficient: not in v1.1 scope")
                name = right[1]
                x = ctx.joker_state[name]
                t, xn = joker_contact(coeff, x, left[2])
                ctx.joker_state[name] = xn
                ctx.rec(Entry("P1", "c·x", f"{name}: k={contact_count(x) + 1}", "II",
                              coeff.m + x.m, t.m + xn.m, 0.0,
                              (t.m - coeff.m) + (xn.m - x.m), None,
                              f"{fs(t)} ; {name}'={fs(xn)}"))
                T[-1] = ("v", t, left[2])
            else:
                res = apply(ctx, "P1", "*", left[1], right[1])
                T[-1] = ("v", res, left[2])
        else:
            if right[0] == "j":
                raise ValueError("Joker may only appear as the right operand of '*'")
            O.append(op)
            T.append(right)

    # ---- Phase 2: Atakan Reaction scan (non-overlapping, left to right) ----
    fuse_starts = set()
    j = 1
    while j <= len(T) - 2:
        opposing = (O[j - 1], O[j]) in (("+", "-"), ("-", "+"))
        if opposing and T[j][1].m >= ctx.rho:
            fuse_starts.add(j - 1)
            mass3 = T[j - 1][1].m + T[j][1].m + T[j + 1][1].m
            ctx.rec(Entry("P2", "react",
                          f"({O[j - 1]},{O[j]}) around m(T)={_n(T[j][1].m)} >= rho={_n(ctx.rho)}",
                          "I", mass3, mass3, 0.0, 0.0, None, "T_i × (T_i+1 × T_i+2)"))
            j += 3
        else:
            j += 1

    nodes, nops = [], []
    i = 0
    while i < len(T):
        if i in fuse_starts:
            nodes.append(("f", T[i], T[i + 1], T[i + 2]))
            if i + 2 < len(O):
                nops.append(O[i + 2])
            i += 3
        else:
            nodes.append(("t", T[i]))
            if i < len(O):
                nops.append(O[i])
            i += 1

    # ---- Phase 3: strict left-to-right reduction ----
    def node_val(node):
        if node[0] == "t":
            return node[1][1]
        _, A, B, C = node
        inner = apply(ctx, "P3", "*", B[1], C[1])
        return apply(ctx, "P3", "*", A[1], inner)

    acc = node_val(nodes[0])
    for k, op in enumerate(nops):
        acc = apply(ctx, "P3", op, acc, node_val(nodes[k + 1]))
    return acc


def evaluate(expr: str, env: Dict[str, object], jokers=(), rho: float = RHO,
             theta_K: float = THETA_K) -> EvalResult:
    ctx = Ctx(env, jokers, rho, theta_K)
    res = _eval_items(ctx, _parse(_tokenize(expr)))
    b_init = sum(v.m for v in env.values() if not isinstance(v, Iota)) + ctx.lit_mass
    unused = sum(v.m for n, v in env.items()
                 if not isinstance(v, Iota) and n not in ctx.used and n not in ctx.jokers)
    live = res.m + unused + sum(s.m for s in ctx.joker_state.values())
    b_final = live + sum(e.phi for e in ctx.entries) - sum(e.w for e in ctx.entries)
    return EvalResult(expr, res, ctx.entries, b_init, b_final, ctx)


# ----------------------------------------------------------------------------
# Rendering helpers
# ----------------------------------------------------------------------------
def render(r: EvalResult) -> str:
    lines = [f"{e.phase}|{e.op}|{e.cls}|{_n(e.phi)}|{_n(e.w)}|{e.result}" for e in r.entries]
    lines.append(f"RESULT|{fs(r.result)}|B0={_n(r.B_initial)}|B1={_n(r.B_final)}")
    return "\n".join(lines)


def entry_table(r: EvalResult) -> str:
    out = ["| # | Phase | Op | Class | Φ | W | Δm_net | Result |",
           "|---|-------|----|-------|---|---|--------|--------|"]
    for i, e in enumerate(r.entries, 1):
        out.append(f"| {i} | {e.phase} | {e.op} | {e.cls} | {_n(e.phi)} | {_n(e.w)} | "
                   f"{_n(e.m_after - e.m_before)} | {e.result} |")
    out.append(f"| | | **Result** | | | | | {fs(r.result)} ; B₀={_n(r.B_initial)}, B₁={_n(r.B_final)} |")
    return "\n".join(out)
