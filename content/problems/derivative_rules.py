"""
Calculus, archetype 2 — ``derivative_rules``.

Differentiate a function whose terms must be **rewritten as powers before the
power rule applies** — a surd  a·√x → a·x^½, and a quotient  a/xⁿ → a·x⁻ⁿ. That
rewrite is the assessed skill: a student who leaves ``√x`` or ``a/x²`` in place
cannot apply  d/dx xⁿ = n·xⁿ⁻¹  at all.

The rewrite itself is *not* a separately checkable step — ``√x`` and ``x^½`` are
the **same** expression to sympy, so ``symbolic_equality`` cannot tell a rewritten
line from the original. What we can do, and do here, is (a) generate functions
that genuinely require the rewrite (every instance carries a surd term and a
reciprocal term), and (b) check the derivative f′(x) with ``symbolic_equality``,
which accepts any algebraically-equal form the student writes (``1/√x`` or
``x^{-1/2}``, ``-6x^{-3}`` or ``-6/x³``, …). A constant term is always present in
f and vanishes from f′, exercising "the constant differentiates away".

The rewrite-line *working* for the memo (showing each term as a power before
differentiating) is a rendering concern, deferred with the answer-key prose.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x = sympy.Symbol("x")


def _gen(rng: random.Random) -> dict:
    # a plain power term (already a power — no rewrite needed)
    a_plain = rng.choice([-5, -4, -3, -2, 2, 3, 4, 5])
    n_plain = rng.choice([2, 3, 4])
    # a surd term  a·√x  → rewrite a·x^{1/2}
    a_surd = rng.choice([-6, -4, -3, -2, 2, 3, 4, 6])
    # a reciprocal term  a/xⁿ  → rewrite a·x^{-n}
    a_recip = rng.choice([-6, -4, -3, -2, 2, 3, 4, 6])
    n_recip = rng.choice([1, 2, 3])
    const = rng.choice([-9, -7, -5, -3, 3, 5, 7, 9])  # nonzero; drops in f′

    f = a_plain * _x**n_plain + a_surd * sympy.sqrt(_x) + a_recip / _x**n_recip + const
    derivative = sympy.diff(f, _x)

    return {
        "a_plain": a_plain,
        "n_plain": n_plain,
        "a_surd": a_surd,
        "a_recip": a_recip,
        "n_recip": n_recip,
        "const": const,
        "function_latex": rf"f(x) = {sympy.latex(f)}",
        "derivative": derivative,
        "derivative_latex": sympy.latex(derivative),
    }


derivative_rules = Problem(
    id="derivative_rules",
    type_id="derivative_rules",
    name="Differentiate using the rules (rewrite surds/quotients as powers first)",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={
        "kind": "symbolic_equality",
        "marks_possible": 3,  # power term + surd term + reciprocal term
        "param_key": "derivative",
    },
    corpus_anchor=CorpusAnchor(
        paper="2025 May/June P1",
        question="8.2.1",  # part of the 8.2 derivative-rules pair
        # sub-part mark split not in our provenance notes → left unset
    ),
)


# ---------------------------------------------------------------------------
# 2. derivative_rules_rational_power — a quotient and a general root
# ---------------------------------------------------------------------------
#
# The papers also ask this as two terms, a quotient a/xⁿ and a root of a power
# ᵍ√(xᵖ) → x^(p/q) with p/q anything but ½ (2024 Nov P1 8.1.2 has 7/3). The
# derivative then carries a fractional coefficient and a fractional exponent —
# a different *kind* of number, and so a deliberate widening (asked and agreed
# 2026-09-25), not a range tweak. The root is printed as a radical so that both
# terms need the rewrite the instruction asks for.

_ROOT_POWERS = tuple(
    sympy.Rational(p, q)
    for q in (2, 3, 4)
    for p in range(1, 9)
    if sympy.gcd(p, q) == 1 and sympy.Rational(p, q) != sympy.Rational(1, 2)
)


def _radical_latex(power: sympy.Rational) -> str:
    inner = "x" if power.p == 1 else rf"x^{{{power.p}}}"
    index = "" if power.q == 2 else f"[{power.q}]"
    return rf"\sqrt{index}{{{inner}}}"


def _signed(coef: sympy.Rational, body: str, leading: bool) -> str:
    """``coef·body`` as a term of a sum: a leading term carries only a minus, a
    later one an explicit sign; a unit coefficient is left implicit."""
    sign = "-" if coef < 0 else ("" if leading else "+")
    mag = abs(coef)
    shown = "" if mag == 1 and body else sympy.latex(mag)
    return f"{sign} {shown}{body}".strip()


def _power_latex(exp: sympy.Rational) -> str:
    return "x" if exp == 1 else rf"x^{{{sympy.latex(exp)}}}"


def _powers_latex(terms: list[tuple[sympy.Rational, sympy.Rational]]) -> str:
    """A sum of ``coef·x^exp`` terms kept *as powers* — sympy would print a
    negative or fractional power back as a quotient or a radical, which is the
    form this line exists to leave behind."""
    return " ".join(
        _signed(c, _power_latex(e), leading=(i == 0)) for i, (c, e) in enumerate(terms)
    )


def _gen_rational_power(rng: random.Random) -> dict:
    a_recip = rng.choice([-6, -5, -4, -3, -2, 2, 3, 4, 5, 6])
    n_recip = rng.choice([1, 2, 3])
    a_root = rng.choice([-3, -2, -1, 1, 2, 3])
    power = rng.choice(_ROOT_POWERS)

    f = a_recip / _x**n_recip + a_root * _x**power
    derivative = sympy.diff(f, _x)
    denom = "x" if n_recip == 1 else rf"x^{{{n_recip}}}"
    recip_latex = rf"\frac{{{abs(a_recip)}}}{{{denom}}}"
    powers = [
        (sympy.Integer(a_recip), sympy.Integer(-n_recip)),
        (sympy.Integer(a_root), power),
    ]
    return {
        "a_recip": a_recip,
        "n_recip": n_recip,
        "a_root": a_root,
        "power": power,
        "function_latex": (
            rf"f(x) = {'-' if a_recip < 0 else ''}{recip_latex} "
            f"{_signed(sympy.Integer(a_root), _radical_latex(power), leading=False)}"
        ),
        "rewrite_latex": rf"f(x) = {_powers_latex(powers)}",
        "derivative": derivative,
        "derivative_latex": _powers_latex([(c * e, e - 1) for c, e in powers]),
        "variant": f"drp:{a_recip}:{n_recip}:{a_root}:{power}",
    }


derivative_rules_rational_power = Problem(
    id="derivative_rules_rational_power",
    type_id="derivative_rules",
    name="Differentiate a quotient and a root of a power, rewritten as powers",
    artifact_type="practice",
    problem_spec=_gen_rational_power,
    verifier_spec={
        "kind": "symbolic_equality",
        "marks_possible": 3,
        "param_key": "derivative",
    },
    corpus_anchor=CorpusAnchor(
        paper="2024 Nov P1",
        question="8.1.2",
        marks=4,
        # The 4th is the rewrite-as-powers line, which symbolic_equality cannot
        # see (the rewritten and printed forms are the same expression) — marked
        # by hand, as for the sibling above.
    ),
)


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry
    from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

    engine = Engine(registry=InMemoryRegistry({derivative_rules.id: derivative_rules}))

    def show(label, inst, *answers):
        attempt = SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
        r = inst.verifier.rate(attempt)
        print(
            f"  {label}: {r.marks_awarded}/{r.marks_possible}  "
            f"is_correct={r.is_correct}"
        )

    for seed in range(3):
        inst = engine.instantiate(derivative_rules.id, seed=seed)
        p = inst.params
        print(f"=== seed {seed} ===")
        print(f"  {p['function_latex']}")
        print(f"  f'(x) = {p['derivative']}")
        show("correct           ", inst, p["derivative"])
        show("forgot const drops", inst, p["derivative"] + p["const"])
