# Dynamic Numbers and Stateful Operators (v1.1) — Verification Report

| ID | Test | Samples | Status | Details |
|---|---|---|---|---|
| T1 | Example 1 — ◊_seq (3-phase engine) | 2 | **PASS** | S''₁=(1,0,[+,-],1,m=4); Φ/W=(2,+3),(4,−2); B=9 |
| T2 | Example 2 — Joker + Atakan Reaction (3 phases) | 1 | **PASS** | Tfinal=(−120,0,[·x1,×],2,m=124); ΣΦ=40, ΣW=156; B=13 |
| T3 | Example 3 — R(0N) / R(0M), ≡v vs = | 4 | **PASS** | R(0N) ΔM=0; suspend∘revive = id; R(0M)=0M; S+0N ≡v S (but ≠) |
| T4 | Example 4 — ⊕K + bipolar closure (W_clone) | 3 | **PASS** | ⊕K: m=12, ΔM=0; S×P: W_clone=3, Class II; B=15 |
| T5 | Polymorphic ι guards — operator actually invoked | 2403 | **PASS** | unlabeled polymorphic ι: right identity on all 4 ops, left on +/*, left −/◊ → TypeError; ι+a−b → ι*(a*b) = a*b |
| T6 | Joker contact counter (contact tags only) | 2 | **PASS** | k counts contact tags only; odd/even alternation verified |
| T7 | Determinism (300 random expressions × 3) | 300 | **PASS** | each expression run 3× (one with reversed env insertion order) → identical state + trace |
| T8 | Non-confluence + cross-operator memory coupling | 4 | **PASS** | order: 1 vs 5; grouping: 1 vs 9; third has same value (5) but distinct H; a+b◊c = a◊b◊c (coupling) |
| T9 | Class I Σm conservation (randomized expressions) | 2929 | **PASS** | 2929 expressions; Class I entries: ⊕K=1346, R=1986, ι-guard=3269, react=553; all m_before = m_after; skipped: {'NotImplementedError': 71} |
| T10 | Class II net mass growth bound (+, −, ◊) | 8860 | **PASS** | Δm_net ≤ bound (+, −, ◊-add: 1; ◊-phase-shift: 2); observed max: {'-': 1.0, '+': 1.0, '◊': 2.0} |
| T11 | Official net mass growth bound (tightness check) | 8690 | **PASS** | official rule: Δm_net ≤ 1 (+, −, ◊-add), ≤ 2 (◊-phase-shift); bounds are tight (attained): +[≤1]: max 1, -[≤1]: max 1, ◊[≤1]: max 1, ◊[≤2]: max 2 |
| T12 | Global budget B invariance (accounting plumbing check) | 2941 | **PASS** | B = Σm(live) + ΣΦ − ΣW constant (accounting plumbing check: no mass change goes unlogged) |
| T13 | Official threshold boundary: m(T) ≥ ρ | 2 | **PASS** | ρ=10, m(T)=10: ≥ rule triggers (−120); strict '>' would not (−7 branch). ρ=10.5 → −7 |
| T14 | Error/scope behaviors + ι under Atakan fusion | 3 | **PASS** | symbol reuse → LinearityError; bipolar∘bipolar → NotImplementedError (Known Open Scope); ι + a − b fuses to ι*(a*b) and returns (a*b) cleanly |

**Summary:** 14 PASS, 0 FINDING, 0 FAIL

## Example 1 — Engine Trace (S1 ◊ S2 ◊ S3)

| # | Phase | Op | Class | Φ | W | Δm_net | Result |
|---|-------|----|-------|---|---|--------|--------|
| 1 | P3 | ◊ | II | 2 | 3 | 1 | (5, 0, [+], 0, m=6) |
| 2 | P3 | ◊ | II | 4 | -2 | -6 | (1, 0, [+, -], 1, m=4) |
| | | **Result** | | | | | (1, 0, [+, -], 1, m=4) ; B₀=9, B₁=9 |

## Example 2 — Engine Trace (a*x + b*x − c, ρ=8)

| # | Phase | Op | Class | Φ | W | Δm_net | Result |
|---|-------|----|-------|---|---|--------|--------|
| 1 | P1 | c·x | II | 0 | 4 | 4 | (4, 0, [·x1], 0, m=5) ; x'=(2, 0, [c:a], 1, m=4) |
| 2 | P1 | c·x | II | 0 | 8 | 8 | (-6, 0, [inv, ·x2], 2, m=10) ; x'=(2, 0, [c:a, c:b], 1, m=5) |
| 3 | P2 | react | I | 0 | 0 | 0 | T_i × (T_i+1 × T_i+2) |
| 4 | P3 | * | II | 5 | 25 | 20 | (-30, 0, [inv, ·x2, ×], 2, m=35) |
| 5 | P3 | * | II | 35 | 119 | 84 | (-120, 0, [·x1, ×], 2, m=124) |
| | | **Result** | | | | | (-120, 0, [·x1, ×], 2, m=124) ; B₀=13, B₁=13 |

## Example 4 — Engine Trace (S × (SA + SB))

| # | Phase | Op | Class | Φ | W | Δm_net | Result |
|---|-------|----|-------|---|---|--------|--------|
| 1 | P3 | ⊕K | I | 0 | 0 | 0 | ⟨(2, 0, [+], 3, m=6) ∥ (-2, 0, [-], 3, m=6)⟩ m=12 |
| 2 | P1 | clone | II | 0 | 3 | 3 | W_clone = m(S) |
| 3 | P1 | * | II | 6 | 7 | 1 | (6, 0, [×], 3, m=10) |
| 4 | P1 | * | II | 6 | 7 | 1 | (-6, 0, [×], 3, m=10) |
| | | **Result** | | | | | ⟨(6, 0, [×], 3, m=10) ∥ (-6, 0, [×], 3, m=10)⟩ m=20 ; B₀=15, B₁=15 |

## Non-Confluence Proof (a=3, b=2, c=4)

| Expression 1 | Result 1 | Expression 2 | Result 2 | ≡v | = |
|---|---|---|---|---|---|
| `a ◊ b ◊ c` | (1, 0, [+, -], 1, m=4) | `a ◊ c ◊ b` | (5, 0, [+, -], 1, m=8) | False | False |
| `(a ◊ b) ◊ c` | (1, 0, [+, -], 1, m=4) | `a ◊ (b ◊ c)` | (9, 0, [+], 0, m=10) | False | False |
| `a - b + c` | (5, 0, [-, +], 0, m=7) | `a + c - b` | (5, 0, [+, -], 0, m=7) | True | False |
