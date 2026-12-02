# Dynamic Numbers and Stateful Operators (v1.1)

[![Version](https://img.shields.io/badge/version-1.1.0-blue.svg)](#)
[![Verification](https://img.shields.io/badge/tests-14%20PASS%20%7C%200%20FAIL-brightgreen.svg)](v11_test_report.md)
[![Python](https://img.shields.io/badge/python-3.8%2B%20(stdlib%20only)-3776AB.svg)](#quick-start)
[![DOI](https://img.shields.io/badge/Zenodo-10.5281%2Fzenodo.24763054-blue.svg)](https://doi.org/10.5281/zenodo.24763054)
[![License: MIT / CC BY 4.0](https://img.shields.io/badge/license-MIT%20(code)%20%7C%20CC%20BY%204.0%20(paper)-lightgrey.svg)](#license)

A formal, executable algebraic core in which numbers carry internal state—active value, latent value, operation history, and accumulated tension—and operators respond dynamically to operand history, mass thresholds, and evaluation order.

Unlike classical static arithmetic, the system is strictly **deterministic** yet **path-dependent (non-confluent)**, unifying stateful transitions, linear resource accounting, and paraconsistent-inspired contradiction handling in a minimal, machine-verified specification.

---

## Core Formal Primitives

- **5-Tuple Dynamic State:** Every number is represented as $S = (v, v_{\text{lat}}, H, g, \text{abs\_null})$ with mass $m(S) = \vert{}v\vert{} + \vert{}v_{\text{lat}}\vert{} + \vert{}H\vert{} + g$, distinguishing exact tuple equality ($=$) from scalar value equivalence ($\equiv_v$).
- **Three-Phase Deterministic Engine:** Expressions are evaluated via:
  1. **Phase 1:** Left-to-right multiplication and active **Joker ($x$)** asymmetric contact (indexed by contact tags $c:\text{label}$ only).
  2. **Phase 2:** Non-overlapping left-to-right **Atakan Reaction** scan—when an intermediate term satisfies $m(T) \ge \rho$, opposing adjacent operators $(+, -)$ or $(-, +)$ fuse into multiplication.
  3. **Phase 3:** Strict left-to-right reduction.
- **Cross-Operator Memory Coupling:** Plain $+$, $-$, $\times$, and the sequential Atakan operator ($\diamond_{\text{seq}}$) share operand history. A trailing `+` record shifts a subsequent $\diamond_{\text{seq}}$ into its contraction phase (`-`) with $+1$ phase-reversal tension.
- **Legal Nullity & Polymorphic Identity:** Distinguishes inert absolute nullity ($0_M$) from latent relative nullity ($0_N$) via a mass-conserving `revive`/`suspend` round trip, alongside an unlabeled polymorphic meta-identity ($\iota$, $m = 0$) guarded inside every binary operator.
- **Kesselring-Inspired Synthesis & Linear Accounting:** Opposing values meeting tension threshold $\theta_K$ synthesize into a bipolar pair $\langle A \parallel B \rangle$ ($\oplus_K$, $\Delta M = 0$). Free duplication of non-Joker symbols raises `LinearityError`, while bipolar closure logs explicit cloning work ($W_{\text{clone}} = m(S)$), aligning with Girard's Linear Logic (1987).
- **Verified Invariants vs. Open Ledger:** Separates **Class I strict conservation** ($\Delta M = 0$) and **Class II tight net mass growth bounds** ($\Delta m_{\text{net}} \le 1$ for $+, -, \diamond^+$; $\le 2$ for $\diamond^-$ phase reversal) from the global budget accounting check ($B$).

---

## Repository Contents

| File | Description |
| :--- | :--- |
| `dynamic_numbers_v11_en.pdf` | Full v1.1 formal specification, worked examples, literature positioning, and roadmap. |
| `dynamic_numbers_v11.py` | Standalone tokenizer, parser, and three-phase reference evaluator (zero external dependencies). |
| `run_tests_v11.py` | Automated verification suite (14 tests covering worked examples, determinism, non-confluence, and invariants). |
| `v11_test_report.md` | Generated verification report (**14 PASS, 0 FINDING, 0 FAIL**). |

---

## Quick Start

No third-party packages are required (Python 3.8+ standard library only).

### Run the full verification suite
```bash
git clone [https://github.com/Sidistr/dynamic-numbers.git](https://github.com/Sidistr/dynamic-numbers.git)
cd dynamic-numbers
python3 run_tests_v11.py
```

### Evaluate an expression directly
```python
from dynamic_numbers_v11 import DynamicNumber, evaluate, entry_table

env = {
    "a": DynamicNumber(2),
    "b": DynamicNumber(3),
    "c": DynamicNumber(5),
    "x": DynamicNumber(2, g=1),
}

res = evaluate("a*x + b*x - c", env, jokers=["x"], rho=8.0)
print(entry_table(res))
```

---

## Verification Highlights

Running `python3 run_tests_v11.py` reproduces the full results in [`v11_test_report.md`](v11_test_report.md):

- **Worked Examples (T1–T4):** All four specification traces verified end-to-end by the 3-phase engine.
- **Determinism (T7):** 300 randomized expressions executed 3× each (including reversed environment insertion order) yield identical states and traces.
- **Non-Confluence & Coupling (T8):** Explicitly separates order and grouping effects—for $a=3, b=2, c=4$:
  - `a ◊ b ◊ c` $\to v=1$ vs. `a ◊ c ◊ b` $\to v=5$
  - `(a ◊ b) ◊ c` $\to v=1$ vs. `a ◊ (b ◊ c)` $\to v=9$
  - `a - b + c` and `a + c - b` share $v=5$ ($\equiv_v$) but differ in history ($H = [-,+]$ vs. $[+,-]$)
  - `a + b ◊ c` equals `a ◊ b ◊ c` identically via cross-operator memory coupling.
- **Class I Conservation (T9):** 2,929 randomized expressions covering 7,154 Class I transitions ($\oplus_K=1346$, $R=1986$, $\iota\text{-guard}=3269$, $\text{react}=553$) with zero violations of $m_{\text{before}} = m_{\text{after}}$.
- **Tight Net Mass Growth Bounds (T10–T11):** 8,690+ transitions confirm $\Delta m_{\text{net}} \le 1$ ($+, -, \diamond^+$) and $\Delta m_{\text{net}} \le 2$ ($\diamond^-$), with both upper bounds attained on randomized inputs.
- **Polymorphic $\iota$ & Fusion (T5, T14):** 2,403 direct operator guard checks confirm zero `TypeError` failures under Atakan fusion (`ι + a - b` $\to$ `ι * (a * b)` $\to$ `a * b`).

---

## Known Open Scope & Roadmap

To keep v1.1 minimal and completely machine-verified, the following extensions are explicitly scoped to upcoming releases:

- **v1.2:** Bipolar–bipolar interactions, explicit `clone()` operator, contradiction-carrying oscillatory states ($\chi$), layered Atakan mode ($\diamond_{\text{lay}}$), and bounded history windows.
- **v2.0+:** Structural domain mappings (linguistics, music theory/makam hysteresis, biological/nuclear decay analogies, and Kesselring–Hegel quantity-to-quality transitions).

---

## Citation

If you reference this specification or evaluator, please cite the Zenodo preprint:

```bibtex
@misc{atakan2026dynamic,
  author       = {Mert Atakan},
  title        = {Dynamic Numbers and Stateful Operators: A Formal Core and Reference Evaluator (v1.1)},
  year         = {2026},
  version      = {1.1.0},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.24763054},
  url          = {[https://doi.org/10.5281/zenodo.24763054](https://doi.org/10.5281/zenodo.24763054)}
}
```

## License

- **Code (`*.py`):** Released under the [MIT License](LICENSE).
- **Paper & Documentation (`*.pdf`, `*.md`):** Released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
