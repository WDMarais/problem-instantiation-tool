"""
Trigonometry — ``exp_trig_quadratic`` (2026 May/June P2 6.2): an exponential
equation in one base whose exponents are a quadratic in sin x, with a sign
condition on sin x; determine the general solution.

    a^(A sin²x) / (c · a^(B sin x)) = 1      (B > 0)
    a^(A sin²x) · a^(|B| sin x) / c = 1      (B < 0)

with c = a^m. Given sin x < 0 (or > 0).

**The method.** Write c as a power of a and gather each side into one power;
equal powers of one base have equal exponents, so A sin²x − B sin x − m = 0. It
factorises over the integers, and since the roots' product is −m/A < 0 they have
opposite signs: the condition keeps one. The general solution of sin x = r is the
reference angle's two quadrants plus k·360°:

    r > 0:  x = ref + k·360°  or  x = 180° − ref + k·360°
    r < 0:  x = 180° + ref + k·360°  or  x = 360° − ref + k·360°
    r = ±1: x = 90° + k·360°  (or 270° + k·360°), one family

The reference angle is rounded to two decimals before the quadrants are taken, as
the memo does. The source's is 2^(3sin²x) / (4·2^(sin x)) = 1 with sin x < 0:
3s² − s − 2 = 0, s = −2/3, x = 221,81° + k·360° or 318,19° + k·360°.

**The draw.** a ∈ {2, 3, 5}, m ∈ {1, 2, 3}, A ∈ 1..6, B ∈ ±1..6 with no common
factor of A, B and m, and B² + 4Am a perfect square (the quadratic factorises):
36 cases.
B = 0 is left out: A sin²x = m has no middle term to factorise, a different
skill. The condition's sign is drawn, and a draw whose kept root lies outside
[−1; 1] (no solution) is never drawn. The kept root is drawn first, evenly over
its ten values each way, then a case that keeps it: by case, ±1 would be 12 of 29
and ±1/2 six. A kept root of ±1/2 (an exact 30°) or ±1 (one
family) stays at its natural rate, and the memo names it.

Engine-graded: the value of sin x the condition keeps (1 of 6). The exponential
law, the equation from the exponents, the factorising and the general solution
are hand-marked lines.

Anchor: 2026 May/June P2 Q6.2 (6).
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_BASES = (2, 3, 5)
_S = r"\sin x"


@dataclass(frozen=True)
class _Case:
    a_coef: int
    b_coef: int
    m: int
    roots: tuple[Fraction, Fraction]  # negative first


def _cases() -> tuple[_Case, ...]:
    out = []
    for A in range(1, 7):
        for B in [b for b in range(-6, 7) if b]:
            for m in (1, 2, 3):
                if math.gcd(A, B, m) != 1:
                    continue
                disc = B * B + 4 * A * m
                root = math.isqrt(disc)
                if root * root != disc:
                    continue
                r1 = Fraction(B - root, 2 * A)
                r2 = Fraction(B + root, 2 * A)
                out.append(_Case(A, B, m, (r1, r2)))
    return tuple(out)


_CASES = _cases()


def _by_kept(sign: int) -> dict[Fraction, list[_Case]]:
    """The cases whose root of that sign is a solvable sin x, by that root."""
    out: dict[Fraction, list[_Case]] = {}
    for c in _CASES:
        kept = c.roots[0] if sign < 0 else c.roots[1]
        if abs(kept) <= 1:
            out.setdefault(kept, []).append(c)
    return out


# ±1 is the kept root of 12 of the 29 cases each way and ±1/2 of 6, so the value
# is drawn first, evenly, and then a case that keeps it.
_BY_KEPT = {sign: _by_kept(sign) for sign in (-1, 1)}


def _coef(k: int) -> str:
    return "" if k == 1 else str(k)


def _factor_latex(r: Fraction) -> str:
    """(d sin x − n) for the root n/d."""
    d, n = r.denominator, r.numerator
    return rf"({_coef(d)}{_S}{'-' if n > 0 else '+'}{abs(n)})"


def _frac_latex(r: Fraction) -> str:
    if r.denominator == 1:
        return str(r.numerator)
    sign = "-" if r < 0 else ""
    return rf"{sign}\frac{{{abs(r.numerator)}}}{{{r.denominator}}}"


def _deg(x: Decimal) -> str:
    return f"{x:.2f}".replace(".", ",") + r"^\circ"


def _general(r: Fraction) -> tuple[list[str], tuple[Decimal, ...], str]:
    """The memo's reference-angle line (or none), the base angles, and the
    general-solution line."""
    tail = r"+k\cdot 360^\circ"
    if abs(r) == 1:
        base = 90 if r > 0 else 270
        return [], (Decimal(base),), rf"x={base}^\circ{tail},\ k\in\mathbb{{Z}}"
    ref = Decimal(math.degrees(math.asin(float(abs(r))))).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    if r > 0:
        xs = (ref, 180 - ref)
    else:
        xs = (180 + ref, 360 - ref)
    exact = ref == 30
    ref_text = r"30^\circ\quad(\sin 30^\circ=\tfrac12\text{, exact})"
    ref_line = r"\text{reference angle }" + (ref_text if exact else _deg(ref))
    angles = [f"{int(x)}^\\circ" if exact else _deg(x) for x in xs]
    line = rf"x={angles[0]}{tail}\ \text{{or}}\ x={angles[1]}{tail},\ k\in\mathbb{{Z}}"
    return [ref_line], xs, line


def _gen(rng: random.Random) -> dict:
    sign = rng.choice((-1, 1))  # the condition: sin x < 0 or sin x > 0
    by_kept = _BY_KEPT[sign]
    case = rng.choice(by_kept[rng.choice(sorted(by_kept))])
    a = rng.choice(_BASES)
    A, B, m = case.a_coef, case.b_coef, case.m
    c = a**m
    kept, other = case.roots if sign < 0 else case.roots[::-1]

    sq = rf"{a}^{{{_coef(A)}\sin^2 x}}"
    lin = rf"{a}^{{{_coef(abs(B))}{_S}}}"
    if B > 0:
        equation = rf"\dfrac{{{sq}}}{{{c}\cdot {lin}}}=1"
        gathered = [
            rf"{sq}={c}\cdot {lin}",
            rf"{sq}={a}^{{{_coef(B)}{_S}+{m}}}",
        ]
        exponents = rf"{_coef(A)}\sin^2 x={_coef(B)}{_S}+{m}"
    else:
        equation = rf"\dfrac{{{sq}\cdot {lin}}}{{{c}}}=1"
        gathered = [
            rf"{a}^{{{_coef(A)}\sin^2 x+{_coef(-B)}{_S}}}={c}",
            rf"{a}^{{{_coef(A)}\sin^2 x+{_coef(-B)}{_S}}}={a}^{{{m}}}",
        ]
        exponents = rf"{_coef(A)}\sin^2 x+{_coef(-B)}{_S}={m}"
    b_term = "" if B == 0 else (f"-{_coef(B)}" if B > 0 else f"+{_coef(-B)}")
    quadratic = rf"{_coef(A)}\sin^2 x{b_term}{_S}-{m}=0"
    factored = _factor_latex(case.roots[0]) + _factor_latex(case.roots[1]) + "=0"
    cond = "<" if sign < 0 else ">"
    why = (
        rf"\sin x{cond}0"
        if abs(other) <= 1
        else rf"\sin x{cond}0\text{{ and }}{_frac_latex(other)}\notin[-1;1]"
    )
    ref_lines, base_angles, general = _general(kept)
    steps = [
        *gathered,
        exponents,
        quadratic,
        factored,
        rf"\sin x={_frac_latex(kept)}\ \text{{or}}\ \sin x={_frac_latex(other)}"
        rf"\ \text{{(rejected, since }}{why}\text{{)}}",
        *ref_lines,
        general,
    ]
    return {
        "base": a,
        "a_coef": A,
        "b_coef": B,
        "m": m,
        "c": c,
        "sign": sign,
        "condition_latex": rf"\sin x{cond}0",
        "equation_latex": equation,
        "roots": case.roots,
        "kept": kept,
        "rejected": other,
        "base_angles": base_angles,
        "steps": tuple(steps),
        "answer_sin": sympy.Rational(kept.numerator, kept.denominator),
        "variant": f"etq:{sign}:{'pos' if B > 0 else 'neg'}:{a}",
    }


exp_trig_quadratic = Problem(
    id="exp_trig_quadratic",
    type_id="exp_trig_quadratic",
    name="An exponential equation in sin x: a quadratic, then the general solution",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {"kind": "symbolic_equality", "marks_possible": 1, "param_key": "answer_sin"},
    ],
    corpus_anchor=CorpusAnchor(paper="2026 May/June P2", question="6.2", marks=6),
)


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry

    print(len(_CASES), "cases")
    engine = Engine(
        registry=InMemoryRegistry({exp_trig_quadratic.id: exp_trig_quadratic})
    )
    for seed in range(8):
        p = engine.instantiate(exp_trig_quadratic.id, seed=seed).params
        print(f"seed {seed}: {p['equation_latex']}, {p['condition_latex']}")
        print("   ", p["steps"][-1])
