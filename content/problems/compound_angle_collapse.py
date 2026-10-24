"""
Trigonometry — ``compound_angle_collapse`` (2026 May/June P2 5.1): one
compound-angle expansion is given; derive its partner, then use it to collapse an
equation whose right-hand side is that expansion over angles in which x cancels.

    5.1.1  given f(A ∓ B), derive f(A ± B)                       (hand-marked)
    5.1.2  hence solve k·g(x) = f(α + x)·… ± …  on [0°; 360°]

**The collapse.** The right-hand side is the derived expansion with A = α ± x and
B = β ∓ x (a sum form) or B = β ± x (a difference form), so A ± B is a constant
angle θ and x drops out: k·g(x) = f(θ). θ is a special angle, so f(θ) is exact,
and k is drawn so that g(x) = f(θ)/k is a special value of g. What is left is the
reference angle and the quadrants, on [0°; 360°] with both ends included.

**The forms.** The four derivations, each the given formula with −B for B:

    sin(A − B) → sin(A + B)       sin(A + B) → sin(A − B)
    cos(A − B) → cos(A + B)       cos(A + B) → cos(A − B)

The source's is the first, with √3·cos x and θ = 60°.

**The draw.** A form, then a (θ, g, k) from the ones whose g(x) = f(θ)/k is a
special value of g, then α and β (multiples of 5° up to 85°) adding or subtracting
to θ, then which of A and B carries +x. Every case is well-posed, so the cases are
the closed tables below rather than a filter at scope time; f(θ) = 0 (cos 90°) and
g(x) = ±1 stay at their natural rate (k does nothing in the first, and the second
has one solution or both ends of the interval).

Engine-graded: the solution set (2 of 5.1.2's 4 marks). The derivation, the
collapse and the value of f(θ) are hand-marked lines in the memo.

Anchor: 2026 May/June P2 Q5.1 (2 + 4).
"""

from __future__ import annotations

import random
from dataclasses import dataclass

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem


@dataclass(frozen=True)
class _Form:
    key: str
    outer: str  # sin or cos: the function of the derived expansion
    sign: int  # +1: the derived formula is f(A + B); −1: f(A − B)
    given_latex: str  # the formula the stem gives
    derived_latex: str  # the formula 5.1.1 derives
    derive_steps: tuple[str, ...]  # the memo's derivation lines


def _derive_steps(outer: str, sign: int) -> tuple[str, ...]:
    """f(A ± B) = f(A ∓ (−B)), the given expansion with −B, then the even/odd step."""
    op, back = ("+", "-") if sign > 0 else ("-", "+")
    if outer == "sin":
        first = rf"\sin A\cos(-B){back}\cos A\sin(-B)"
        last = rf"\sin A\cos B{op}\cos A\sin B"
    else:
        first = rf"\cos A\cos(-B){'+' if back == '-' else '-'}\sin A\sin(-B)"
        last = rf"\cos A\cos B{'-' if sign > 0 else '+'}\sin A\sin B"
    return (
        rf"\{outer}(A{op}B)=\{outer}\big(A{back}(-B)\big)={first}",
        rf"={last}",
    )


def _form(key: str, outer: str, sign: int) -> _Form:
    op, back = ("+", "-") if sign > 0 else ("-", "+")
    if outer == "sin":
        given = rf"\sin(A{back}B)=\sin A\cos B{back}\cos A\sin B"
        derived = rf"\sin(A{op}B)=\sin A\cos B{op}\cos A\sin B"
    else:
        cos_op = "-" if sign > 0 else "+"
        cos_back = "+" if sign > 0 else "-"
        given = rf"\cos(A{back}B)=\cos A\cos B{cos_back}\sin A\sin B"
        derived = rf"\cos(A{op}B)=\cos A\cos B{cos_op}\sin A\sin B"
    return _Form(key, outer, sign, given, derived, _derive_steps(outer, sign))


_FORMS = (
    _form("sin_sum", "sin", 1),
    _form("sin_diff", "sin", -1),
    _form("cos_sum", "cos", 1),
    _form("cos_diff", "cos", -1),
)

_FN = {"sin": sympy.sin, "cos": sympy.cos, "tan": sympy.tan}
_SPECIAL = (0, 30, 45, 60, 90)  # reference angles with exact ratios
_K = (sympy.Integer(1), sympy.Integer(2), sympy.sqrt(2), sympy.sqrt(3))
_STEP = 5  # α and β are multiples of 5°, up to 85°
_ANGLES = range(_STEP, 90, _STEP)


def _ratio(fn: str, deg: int) -> sympy.Expr:
    return sympy.nsimplify(_FN[fn](sympy.pi * deg / 180))


def _reference(fn: str, w: sympy.Expr) -> int | None:
    """The reference angle r in 0°..90° with fn(r) = |w|, or None."""
    for r in _SPECIAL:
        if fn == "tan" and r == 90:
            continue
        if sympy.simplify(_ratio(fn, r) - abs(w)) == 0:
            return r
    return None


def _solutions(fn: str, w: sympy.Expr) -> tuple[int, ...]:
    """Every x in [0°; 360°] with fn(x) = w, by the reference angle and CAST."""
    r = _reference(fn, w)
    if r is None:  # pragma: no cover — the tables only hold special values
        raise ValueError(f"{fn}(x) = {w} is not a special value")
    if fn == "sin":
        found = {r, 180 - r} if w >= 0 else {180 + r, 360 - r}
    elif fn == "cos":
        found = {r, 360 - r} if w >= 0 else {180 - r, 180 + r}
    else:
        found = {r, 180 + r} if w >= 0 else {180 - r, 360 - r}
    if w == 0 and fn in ("sin", "tan"):
        found = {0, 180, 360}
    if r == 0 and fn == "cos":
        found = {0, 360}
    return tuple(sorted(x for x in found if 0 <= x <= 360))


@dataclass(frozen=True)
class _Case:
    theta: int  # A ± B, the constant angle
    g: str  # the function of x on the left
    k: sympy.Expr
    w: sympy.Expr  # g(x) = f(θ)/k


def _thetas(form: _Form) -> tuple[int, ...]:
    """The special angles α ± β reaches with α, β in _ANGLES."""
    if form.sign > 0:
        return (30, 45, 60, 90, 120, 135, 150)
    return (-60, -45, -30, 30, 45, 60)


def _cases(form: _Form) -> tuple[_Case, ...]:
    cases = []
    for theta in _thetas(form):
        v = _ratio(form.outer, theta)
        for g in ("sin", "cos", "tan"):
            for k in _K:
                w = sympy.nsimplify(v / k)
                if _reference(g, w) is not None:
                    cases.append(_Case(theta, g, k, w))
    return tuple(cases)


_CASES = {form.key: _cases(form) for form in _FORMS}


def _pairs(form: _Form, theta: int) -> list[tuple[int, int]]:
    """(α, β) in _ANGLES with α ± β = θ, α ≠ β."""
    return [
        (a, b)
        for a in _ANGLES
        for b in _ANGLES
        if a != b and a + form.sign * b == theta
    ]


def _angle(deg: int, x_sign: int) -> str:
    return rf"({deg}^\circ{'+' if x_sign > 0 else '-'}x)"


def _rhs_latex(form: _Form, alpha: int, beta: int, sa: int, sb: int) -> str:
    """The derived expansion printed over A = α ± x and B = β ± x."""
    a, b = _angle(alpha, sa), _angle(beta, sb)
    if form.outer == "sin":
        op = "+" if form.sign > 0 else "-"
        return rf"\sin{a}\cos{b}{op}\cos{a}\sin{b}"
    op = "-" if form.sign > 0 else "+"
    return rf"\cos{a}\cos{b}{op}\sin{a}\sin{b}"


def _coef_latex(k: sympy.Expr) -> str:
    return "" if k == 1 else sympy.latex(k)


def _gen(rng: random.Random) -> dict:
    form = rng.choice(_FORMS)
    case = rng.choice(_CASES[form.key])
    alpha, beta = rng.choice(_pairs(form, case.theta))
    sa = rng.choice((1, -1))
    # a sum form needs opposite signs on x, a difference form the same sign
    sb = -sa if form.sign > 0 else sa
    v = _ratio(form.outer, case.theta)
    sols = _solutions(case.g, case.w)
    op = "+" if form.sign > 0 else "-"
    return {
        "form": form.key,
        "outer": form.outer,
        "form_sign": form.sign,
        "given_latex": form.given_latex,
        "derived_latex": form.derived_latex,
        "derive_steps": form.derive_steps,
        "alpha": alpha,
        "beta": beta,
        "a_x_sign": sa,
        "b_x_sign": sb,
        "theta": case.theta,
        "g": case.g,
        "k": case.k,
        "k_latex": _coef_latex(case.k),
        "value": v,
        "value_latex": sympy.latex(v),
        "w": case.w,
        "w_latex": sympy.latex(case.w),
        "reference": _reference(case.g, case.w),
        "lhs_latex": rf"{_coef_latex(case.k)}\{case.g} x",
        "rhs_latex": _rhs_latex(form, alpha, beta, sa, sb),
        "collapse_latex": (
            rf"\{form.outer}\big({_angle(alpha, sa)}{op}{_angle(beta, sb)}\big)"
            rf"=\{form.outer}({case.theta}^\circ)"
        ),
        "answer_solutions": frozenset(sympy.Integer(s) for s in sols),
        "solutions_sorted": sols,
        "variant": f"cac:{form.key}:{case.theta}:{case.g}:{case.k}",
    }


compound_angle_collapse = Problem(
    id="compound_angle_collapse",
    type_id="compound_angle_collapse",
    name="Derive a compound-angle expansion, hence solve the equation it collapses",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "set_equality",
            "marks_possible": 2,
            "param_key": "answer_solutions",
            "part": "solve",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2026 May/June P2", question="5.1", marks=6),
)


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry

    print({k: len(v) for k, v in _CASES.items()})
    engine = Engine(
        registry=InMemoryRegistry({compound_angle_collapse.id: compound_angle_collapse})
    )
    for seed in range(8):
        p = engine.instantiate(compound_angle_collapse.id, seed=seed).params
        print(
            f"seed {seed}: {p['lhs_latex']} = {p['rhs_latex']}"
            f"  → {p['g']} x = {p['w']}  → {p['solutions_sorted']}"
        )
