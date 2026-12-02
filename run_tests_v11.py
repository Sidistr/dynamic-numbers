"""
v1.1 automated verification suite for dynamic_numbers_v11.py
Run:  python3 run_tests_v11.py      -> prints tables and writes v11_test_report.md
"""
import random
from collections import Counter

from dynamic_numbers_v11 import (
    DynamicNumber, BipolarPair, Iota, LinearityError,
    add, sub, std_mul, atakan_seq, joker_contact, contact_count,
    iota, make_zero_M, make_zero_N, revive, suspend, equiv_v,
    evaluate, render, entry_table, fs, _n,
)

EXTRAS = []   # extra tables appended to the report


def D(v, H=(), g=0.0, v_lat=0.0):
    return DynamicNumber(float(v), float(v_lat), tuple(H), float(g))


def rand_hist(rng):
    return tuple(rng.choice(["+", "-", "×"]) for _ in range(rng.randint(0, 3)))


def rand_state(rng):
    v_lat = float(rng.randint(-3, 3)) if rng.random() < 0.15 else 0.0
    return D(rng.randint(-6, 6), rand_hist(rng), rng.randint(0, 3), v_lat)


def gen_case(rng):
    env = {f"n{i}": rand_state(rng) for i in range(6)}
    v = rng.choice([1, 2, 3, 4, 5, -1, -2, -3, -4])
    env["pa"] = D(v, rand_hist(rng), rng.randint(2, 4))
    env["pb"] = D(-v, rand_hist(rng), rng.randint(3, 4))
    env["z0"] = make_zero_N(float(rng.randint(1, 9)), float(rng.randint(1, 3)))
    env["zm"] = make_zero_M()
    env["jx"] = D(rng.choice([1, 2, 3]), g=rng.randint(0, 2))
    env["ip"] = iota("+")
    env["im"] = iota("*")
    pool = [f"n{i}" for i in range(6)]
    rng.shuffle(pool)
    terms = []
    for _ in range(rng.randint(2, 4)):
        t = pool.pop()
        if rng.random() < 0.25:
            t = f"{t}*jx"
        terms.append(t)
    if rng.random() < 0.45:
        terms.insert(rng.randint(0, len(terms)), "(pa + pb)")
    if rng.random() < 0.40:
        terms.insert(rng.randint(0, len(terms)), "R(z0)")
    if rng.random() < 0.25:
        terms.insert(rng.randint(0, len(terms)), "R(zm)")
    expr = ""
    if rng.random() < 0.10:
        expr = rng.choice(["ip + ", "im * "])
    allowed = ["+", "-", "*", "◊"]
    for i, t in enumerate(terms):
        if i > 0:
            expr += f" {rng.choice(allowed)} "
        expr += t
        allowed = ["+", "-", "*", "◊"]
        if rng.random() < 0.25:
            if rng.random() < 0.5:
                expr += f" {rng.choice(['+', '-', '◊'])} ip"
                allowed = ["+", "-", "◊"]
            else:
                expr += " * im"
    rho = float(rng.choice([2, 4, 6, 8, 12, 1000]))
    return env, expr, ["jx"], rho


def run_random(n, seed0):
    """Yield (expr, EvalResult or None, skip_reason) for n random cases."""
    for s in range(n):
        rng = random.Random(seed0 + s)
        env, expr, jok, rho = gen_case(rng)
        try:
            yield expr, evaluate(expr, env, jok, rho), None
        except (NotImplementedError, TypeError) as ex:
            yield expr, None, f"{type(ex).__name__}"


# ----------------------------------------------------------------------------
def t_example1():
    env = {"S1": D(3), "S2": D(2), "S3": D(4)}
    r = evaluate("S1 ◊ S2 ◊ S3", env)
    assert r.result == D(1, ["+", "-"], 1) and r.result.m == 4
    assert [(e.phi, e.w) for e in r.entries] == [(2, 3), (4, -2)]
    assert r.B_initial == 9 and r.B_final == 9
    lit = evaluate("3 ◊ 2 ◊ 4", {})          # literals are injected states
    assert lit.result == r.result and lit.B_initial == lit.B_final == 9
    EXTRAS.append(("Example 1 — Engine Trace (S1 ◊ S2 ◊ S3)", entry_table(r)))
    return 2, "S''₁=(1,0,[+,-],1,m=4); Φ/W=(2,+3),(4,−2); B=9"


def t_example2():
    env = {"a": D(2), "b": D(3), "c": D(5), "x": D(2, g=1)}
    r = evaluate("a*x + b*x - c", env, ["x"], 8.0)
    assert r.result == D(-120, ["·x1", "×"], 2) and r.result.m == 124
    assert [e.op for e in r.entries] == ["c·x", "c·x", "react", "*", "*"]
    assert [(e.phi, e.w) for e in r.entries] == [(0, 4), (0, 8), (0, 0), (5, 25), (35, 119)]
    assert r.B_initial == 13 and r.B_final == 13
    assert r.ctx.joker_state["x"] == D(2, ["c:a", "c:b"], 1)
    EXTRAS.append(("Example 2 — Engine Trace (a*x + b*x − c, ρ=8)", entry_table(r)))
    return 1, "Tfinal=(−120,0,[·x1,×],2,m=124); ΣΦ=40, ΣW=156; B=13"


def t_example3():
    env = {"n": make_zero_N(7, 1), "z": make_zero_M()}
    r = evaluate("R(n)", env)
    assert r.result == D(7, ["susp", "rev"], 0) and r.result.m == env["n"].m == 9
    e = r.entries[0]
    assert e.cls == "I" and e.m_before == e.m_after == 9
    assert suspend(r.result) == env["n"]                      # exact round trip
    r2 = evaluate("R(z)", env)
    assert r2.result == env["z"] and r2.result.m == 1         # 0M inert
    s = D(5)
    r3 = evaluate("S + n", {"S": s, "n": env["n"]})
    assert equiv_v(r3.result, s) and r3.result != s           # ≡v holds, exact = does not
    return 4, "R(0N) ΔM=0; suspend∘revive = id; R(0M)=0M; S+0N ≡v S (but ≠)"


def t_example4():
    SA, SB = D(2, ["+"], 3), D(-2, ["-"], 3)
    r = evaluate("SA + SB", {"SA": SA, "SB": SB})
    assert isinstance(r.result, BipolarPair) and r.result.m == 12
    assert r.entries[0].cls == "I" and r.entries[0].m_before == r.entries[0].m_after == 12
    S = D(3)
    r = evaluate("S * (SA + SB)", {"S": S, "SA": SA, "SB": SB})
    P = r.result
    assert P.left == D(6, ["×"], 3) and P.right == D(-6, ["×"], 3) and P.left.m == 10
    clones = [e for e in r.entries if e.op == "clone"]
    assert len(clones) == 1 and clones[0].w == 3 and clones[0].cls == "II"
    assert r.B_initial == r.B_final == 15
    r2 = evaluate("(SA + SB) * S", {"S": S, "SA": SA, "SB": SB})   # symmetric closure
    assert r2.result.left.v == 6 and r2.result.right.v == -6
    EXTRAS.append(("Example 4 — Engine Trace (S × (SA + SB))", entry_table(r)))
    return 3, "⊕K: m=12, ΔM=0; S×P: W_clone=3, Class II; B=15"


def t_iota():
    rng = random.Random(1)
    n = 0
    I = iota()
    assert I.m == 0 and fs(I) == "ι"
    for _ in range(400):
        S = rand_state(rng)
        for fn in (std_mul, add, sub, atakan_seq):      # right ι: all four operators
            assert fn(S, I) == S
            n += 1
        assert std_mul(I, S) == S                        # left ι: two-sided identity for + and *
        assert add(I, S) == S
        n += 2
    for fn in (sub, atakan_seq):                         # left ι: '-' and '◊' still TypeError
        try:
            fn(I, D(1))
        except TypeError:
            n += 1
        else:
            raise AssertionError("left ι with non-commutative op did not raise")
    # fusion case: ι + a - b  →  ι * (a * b) → (a * b), no error, Class I guard entry
    r = evaluate("ip + a - b", {"ip": I, "a": D(5), "b": D(1)}, rho=2.0)
    assert r.result == D(5, ["×"]) and any(e.op == "ι" and e.cls == "I" for e in r.entries)
    n += 1
    return n, "unlabeled polymorphic ι: right identity on all 4 ops, left on +/*, left −/◊ → TypeError; ι+a−b → ι*(a*b) = a*b"


def t_joker():
    x = DynamicNumber(2.0, 0.0, ("foo", "c:a", "bar"), 1.0)
    assert contact_count(x) == 1
    t, xn = joker_contact(D(3), x, "b")                       # k = 2 (even)
    assert t == DynamicNumber(-6.0, 0.0, ("inv", "·x2"), 2.0)
    assert xn.H == ("foo", "c:a", "bar", "c:b")
    x = D(2, g=1)
    seen = []
    for lab in "abcd":
        t, x = joker_contact(D(3), x, lab)
        seen.append((t.v, t.g))
    assert seen == [(6, 0), (-6, 2), (6, 0), (-6, 2)]
    return 2, "k counts contact tags only; odd/even alternation verified"


def t_determinism():
    cnt = 0
    for seed in range(300):
        outs = []
        for variant in range(3):
            rng = random.Random(seed)
            env, expr, jok, rho = gen_case(rng)
            if variant == 1:
                env = dict(reversed(list(env.items())))
            try:
                outs.append(render(evaluate(expr, env, jok, rho)))
            except (NotImplementedError, TypeError) as ex:
                outs.append("ERR " + type(ex).__name__)
        assert outs[0] == outs[1] == outs[2], expr
        cnt += 1
    return cnt, "each expression run 3× (one with reversed env insertion order) → identical state + trace"


def t_nonconfluence():
    def env():
        return {"a": D(3), "b": D(2), "c": D(4)}
    cases = [("a ◊ b ◊ c", "a ◊ c ◊ b"), ("(a ◊ b) ◊ c", "a ◊ (b ◊ c)"), ("a - b + c", "a + c - b")]
    rows = ["| Expression 1 | Result 1 | Expression 2 | Result 2 | ≡v | = |", "|---|---|---|---|---|---|"]
    for e1, e2 in cases:
        r1, r2 = evaluate(e1, env()).result, evaluate(e2, env()).result
        assert r1 != r2
        rows.append(f"| `{e1}` | {fs(r1)} | `{e2}` | {fs(r2)} | {equiv_v(r1, r2)} | {r1 == r2} |")
    c1, c2 = evaluate("a ◊ b ◊ c", env()).result, evaluate("a ◊ c ◊ b", env()).result
    g1, g2 = evaluate("(a ◊ b) ◊ c", env()).result, evaluate("a ◊ (b ◊ c)", env()).result
    assert c1.v != c2.v and g1.v != g2.v
    assert evaluate("a - b + c", env()).result.v == evaluate("a + c - b", env()).result.v   # value same, history differs
    EXTRAS.append(("Non-Confluence Proof (a=3, b=2, c=4)", "\n".join(rows)))
    # cross-operator coupling: plain '+' then ◊ == ◊ then ◊
    assert evaluate("a + b ◊ c", env()).result == evaluate("a ◊ b ◊ c", env()).result
    return 4, "order: 1 vs 5; grouping: 1 vs 9; third has same value (5) but distinct H; a+b◊c = a◊b◊c (coupling)"


def t_class_I():
    stats, skips = Counter(), Counter()
    ok = 0
    for expr, r, why in run_random(3000, 10_000):
        if r is None:
            skips[why] += 1
            continue
        for e in r.entries:
            if e.cls == "I":
                assert e.m_before == e.m_after, (expr, e)
                stats[e.op] += 1
            else:
                stats["II"] += 1
        ok += 1
    assert stats["⊕K"] >= 100 and stats["R"] >= 100 and stats["ι"] >= 100, stats
    assert skips["TypeError"] == 0, skips            # polymorphic ι: no more iota-related skips
    detail = (f"{ok} expressions; Class I entries: ⊕K={stats['⊕K']}, R={stats['R']}, ι-guard={stats['ι']}, "
              f"react={stats['react']}; all m_before = m_after; skipped: {dict(skips)}")
    return ok, detail


def t_net_growth():
    maxnet = Counter()
    lit_in, lit_all = 0, 0
    n = 0
    for expr, r, why in run_random(3000, 20_000):
        if r is None:
            continue
        for e in r.entries:
            if e.bound is not None:
                net = e.m_after - e.m_before
                assert net <= e.bound, (expr, e)
                maxnet[e.op] = max(maxnet[e.op], net)
                lit_all += 1
                lit_in += e.w in (1.0, 2.0)
                n += 1
    return n, (f"Δm_net ≤ bound (+, −, ◊-add: 1; ◊-phase-shift: 2); observed max: {dict(maxnet)}")


def t_literal_W_claim():
    # Official rule: net mass growth Δm_net <= 1 (+, -, ◊-add), <= 2 (◊-phase-shift)
    env = {"S1": D(3), "S2": D(2), "S3": D(4)}
    r = evaluate("S1 ◊ S2 ◊ S3", env)
    assert [e.m_after - e.m_before for e in r.entries] == [1, -6]
    assert [e.bound for e in r.entries] == [1.0, 2.0]
    maxnet, n = {}, 0
    for expr, rr, why in run_random(3000, 30_000):
        if rr is None:
            continue
        for e in rr.entries:
            if e.bound is not None:
                k = (e.op, e.bound)
                net = e.m_after - e.m_before
                assert net <= e.bound, (expr, e)
                maxnet[k] = max(maxnet.get(k, -99.0), net)
                n += 1
    assert all(v == k[1] for k, v in maxnet.items()), maxnet      # bounds are tight (attained)
    desc = ", ".join(f"{op}[≤{_n(b)}]: max {_n(v)}" for (op, b), v in sorted(maxnet.items()))
    return n, f"official rule: Δm_net ≤ 1 (+, −, ◊-add), ≤ 2 (◊-phase-shift); bounds are tight (attained): {desc}"


def t_global_budget():
    n = 0
    for expr, r, why in run_random(3000, 40_000):
        if r is None:
            continue
        assert r.B_initial == r.B_final, (expr, r.B_initial, r.B_final)
        n += 1
    return n, "B = Σm(live) + ΣΦ − ΣW constant (accounting plumbing check: no mass change goes unlogged)"


def t_rho_boundary():
    env = {"a": D(2), "b": D(3), "c": D(5), "x": D(2, g=1)}
    r10 = evaluate("a*x + b*x - c", env, ["x"], 10.0)    # m(T2) = 10 → spec (>=) triggers
    assert any(e.op == "react" for e in r10.entries) and r10.result.v == -120
    r105 = evaluate("a*x + b*x - c", env, ["x"], 10.5)
    assert not any(e.op == "react" for e in r105.entries) and r105.result.v == -7
    return 2, "ρ=10, m(T)=10: ≥ rule triggers (−120); strict '>' would not (−7 branch). ρ=10.5 → −7"


def t_errors():
    n = 0
    try:
        evaluate("a + a", {"a": D(1)})
    except LinearityError:
        n += 1
    else:
        raise AssertionError
    env = {"pa": D(2, g=3), "pb": D(-2, g=3), "qa": D(1, g=3), "qb": D(-1, g=3)}
    try:
        evaluate("(pa + pb) * (qa + qb)", env)
    except NotImplementedError:
        n += 1
    else:
        raise AssertionError
    r = evaluate("ip + a - b", {"ip": iota(), "a": D(5), "b": D(1)}, rho=2.0)   # fusion: ι * (a * b)
    assert [e.op for e in r.entries] == ["react", "*", "ι"] and r.result == D(5, ["×"])
    n += 1
    return n, "symbol reuse → LinearityError; bipolar∘bipolar → NotImplementedError (Known Open Scope); ι + a − b fuses to ι*(a*b) and returns (a*b) cleanly"


TESTS = [
    ("T1", "Example 1 — ◊_seq (3-phase engine)", t_example1),
    ("T2", "Example 2 — Joker + Atakan Reaction (3 phases)", t_example2),
    ("T3", "Example 3 — R(0N) / R(0M), ≡v vs =", t_example3),
    ("T4", "Example 4 — ⊕K + bipolar closure (W_clone)", t_example4),
    ("T5", "Polymorphic ι guards — operator actually invoked", t_iota),
    ("T6", "Joker contact counter (contact tags only)", t_joker),
    ("T7", "Determinism (300 random expressions × 3)", t_determinism),
    ("T8", "Non-confluence + cross-operator memory coupling", t_nonconfluence),
    ("T9", "Class I Σm conservation (randomized expressions)", t_class_I),
    ("T10", "Class II net mass growth bound (+, −, ◊)", t_net_growth),
    ("T11", "Official net mass growth bound (tightness check)", t_literal_W_claim),
    ("T12", "Global budget B invariance (accounting plumbing check)", t_global_budget),
    ("T13", "Official threshold boundary: m(T) ≥ ρ", t_rho_boundary),
    ("T14", "Error/scope behaviors + ι under Atakan fusion", t_errors),
]


def main():
    rows = []
    for tid, name, fn in TESTS:
        try:
            out = fn()
            samples, detail = out[0], out[1]
            status = out[2] if len(out) > 2 else "PASS"
        except Exception as ex:           # noqa: BLE001
            samples, detail, status = 0, f"{type(ex).__name__}: {ex}", "FAIL"
        rows.append((tid, name, samples, status, detail))

    lines = ["# Dynamic Numbers and Stateful Operators (v1.1) — Verification Report", "",
             "| ID | Test | Samples | Status | Details |", "|---|---|---|---|---|"]
    for tid, name, samples, status, detail in rows:
        lines.append(f"| {tid} | {name} | {samples} | **{status}** | {detail} |")
    n_pass = sum(1 for r in rows if r[3] == "PASS")
    n_find = sum(1 for r in rows if r[3] == "FINDING")
    n_fail = sum(1 for r in rows if r[3] == "FAIL")
    lines += ["", f"**Summary:** {n_pass} PASS, {n_find} FINDING, {n_fail} FAIL", ""]
    for title, body in EXTRAS:
        lines += [f"## {title}", "", body, ""]
    report = "\n".join(lines)
    with open("v11_test_report.md", "w", encoding="utf-8") as f:
        f.write(report)
    print(report)


if __name__ == "__main__":
    main()
