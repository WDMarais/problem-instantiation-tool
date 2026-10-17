"""
Trigonometry — ``trig_sum_to_product`` (the shared-stem P2 Q6.2).

The exam's *prove → hence simplify → hence solve* chain, as one instance rather
than three unrelated cards. One identity is drawn; everything below it is that
identity applied:

    6.2.1  prove  sin(A−B) − sin(A+B) = −2 cos A sin B      (hand-marked)
    6.2.2  hence simplify  sin 4x − sin 10x                 (→ −2 cos 7x sin 3x)
    6.2.3  hence solve     sin 4x − sin 10x = sin 3x  for x in a given interval

The "hence" is the whole point, and it is why this is a compound rather than three
slots: 6.2.2 is unanswerable without the identity 6.2.1 states, and 6.2.3 collapses
only because 6.2.2 produced a product with the right-hand side as one of its
factors. Three independent generators cannot express that, which is what the
paper-skeleton block over Q6 was recording.

**The four identities.** Writing p = a − b and q = a + b, every sum-to-product form
is ``f(px) ± f(qx) = c · g(ax) · h(bx)``:

    sin(A−B) − sin(A+B) = −2 cos A sin B        cos(A−B) − cos(A+B) = 2 sin A sin B
    sin(A+B) + sin(A−B) =  2 sin A cos B        cos(A+B) + cos(A−B) = 2 cos A cos B

so one record per form carries (outer function, sum/difference, coefficient, the
function of A, the function of B) and the rest is shared code.

**Why the equation factorises.** The right-hand side is deliberately the product's
own B-factor, ``h(bx)``. Then

    c·g(ax)·h(bx) = h(bx)   ⇒   h(bx)·(c·g(ax) − 1) = 0

so the solutions are ``h(bx) = 0`` or ``g(ax) = 1/c``, and 1/c = ±½ is a special
angle by construction. Both families are required to be non-empty in the drawn
interval (see ``_CASES``) — otherwise the factorisation is half decoration.

**Answers.** 6.2.2's is an expression, graded by ``symbolic_equality`` with
``answer_form="product"``. The form gate is load-bearing here and not decoration:
``sin 4x − sin 10x`` and ``−2 cos 7x sin 3x`` differ by zero, so without it a
student could copy the question off the page and be marked correct.

Worse than that, actually, and this is the part worth remembering. Symbolic
equality asks SymPy to drive the difference to zero, and SymPy manages it for the
two sine forms and gives up on the two cosine forms (it stops at
``2cos²2x − cos4x − 1``, which is zero but not visibly so). So without the gate,
copying the question back scores full marks on half the draws and nothing on the
other half — the mark would depend on which identity the seed happened to pick.
A grader that is *arbitrary* is worse than one that is wrong, because nothing in
the output shows it. 6.2.3's answer is a finite set of exact degrees, graded by
``set_equality``.

The symbol x stands for degrees on the page; the SymPy expression is a *form*, not
a value, so the radian reading of ``cos(7x)`` never comes up.

Well-posed for every draw — ``_CASES`` is filtered at import, not at scope time —
so no F1 predicate. Engine-graded 2 + 2 = 4 of the 9 headline marks; the proof, the
expansion lines and the general-solution work are hand-marked.

Anchor: 2025 May/June P2 Q6.2 (2 + 2 + 5).
"""

from __future__ import annotations

import random
from dataclasses import dataclass

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_X = sympy.Symbol("x")
_FN = {"sin": sympy.sin, "cos": sympy.cos}


@dataclass(frozen=True)
class _Form:
    """One sum-to-product identity: the pieces that change from form to form."""

    key: str
    outer: str  # the function on the left-hand side, sin or cos
    combine: str  # "diff" → f(px) − f(qx); "sum" → f(px) + f(qx)
    coef: int  # the product's leading coefficient
    fa: str  # the function of A in the product
    fb: str  # the function of B in the product
    identity_latex: str  # the statement 6.2.1 asks the student to prove
    expand_latex: str  # its two expansions, the working line of the proof


_FORMS = (
    _Form(
        "sin_diff",
        "sin",
        "diff",
        -2,
        "cos",
        "sin",
        r"\sin(A-B)-\sin(A+B)=-2\cos A\sin B",
        r"(\sin A\cos B-\cos A\sin B)-(\sin A\cos B+\cos A\sin B)",
    ),
    _Form(
        "sin_sum",
        "sin",
        "sum",
        2,
        "sin",
        "cos",
        r"\sin(A-B)+\sin(A+B)=2\sin A\cos B",
        r"(\sin A\cos B-\cos A\sin B)+(\sin A\cos B+\cos A\sin B)",
    ),
    _Form(
        "cos_diff",
        "cos",
        "diff",
        2,
        "sin",
        "sin",
        r"\cos(A-B)-\cos(A+B)=2\sin A\sin B",
        r"(\cos A\cos B+\sin A\sin B)-(\cos A\cos B-\sin A\sin B)",
    ),
    _Form(
        "cos_sum",
        "cos",
        "sum",
        2,
        "cos",
        "cos",
        r"\cos(A-B)+\cos(A+B)=2\cos A\cos B",
        r"(\cos A\cos B+\sin A\sin B)+(\cos A\cos B-\sin A\sin B)",
    ),
)

# Where each factor vanishes or hits ±½, in degrees. sin/cos are zero once per
# 180°, and take a given half-value twice per 360°.
_ZERO_AT = {"sin": (0,), "cos": (90,)}
_HALF_AT = {
    ("sin", 1): (30, 150),
    ("sin", -1): (210, 330),
    ("cos", 1): (60, 300),
    ("cos", -1): (120, 240),
}

# a and b are the multipliers of x inside the product; the printed equation uses
# p = a − b and q = a + b. b < a keeps p positive, and a ≥ 3 keeps q from being so
# small that the "simplify" step is inspectable.
_A_CHOICES = tuple(range(3, 13))
_B_CHOICES = (1, 2, 3, 4, 5)
_UPPER = (30, 45, 60, 90)  # the interval is [0°; this]


def _family(base_angles: tuple[int, ...], period: int, divisor: int, hi: int) -> set:
    """Solutions of one factor: (base + k·period)/divisor degrees, within [0; hi]."""
    found = set()
    for base in base_angles:
        k = 0
        while True:
            x = sympy.Rational(base + period * k, divisor)
            if x > hi:
                break
            found.add(x)
            k += 1
    return found


def _solution_families(form: _Form, a: int, b: int, hi: int) -> tuple[set, set]:
    """The two factors' solution sets: h(bx) = 0, and g(ax) = 1/coef."""
    zeros = _family(_ZERO_AT[form.fb], 180, b, hi)
    sign = 1 if form.coef > 0 else -1
    halves = _family(_HALF_AT[(form.fa, sign)], 360, a, hi)
    return zeros, halves


@dataclass(frozen=True)
class _Case:
    form: _Form
    a: int
    b: int
    hi: int
    solutions: tuple[sympy.Rational, ...]


def _build_cases() -> tuple[_Case, ...]:
    """Every draw that is worth setting, decided once at import.

    Three filters, each for a reason: both factors must contribute a solution (or
    the factorisation is decoration); every solution must be a whole number of
    degrees (an exact answer a student can write down, rather than 120/7°); and
    there must be two to four of them (one is suspicious, five is an exercise in
    listing rather than in solving).
    """
    cases = []
    for form in _FORMS:
        for a in _A_CHOICES:
            for b in _B_CHOICES:
                if b >= a:
                    continue
                for hi in _UPPER:
                    zeros, halves = _solution_families(form, a, b, hi)
                    if not zeros or not halves:
                        continue
                    sols = zeros | halves
                    if not all(s.is_Integer for s in sols):
                        continue
                    if not 2 <= len(sols) <= 4:
                        continue
                    cases.append(_Case(form, a, b, hi, tuple(sorted(sols))))
    if not cases:  # pragma: no cover — a menu change that leaves nothing to draw
        raise ValueError("trig_sum_to_product: no case survives the filters")
    return tuple(cases)


_CASES = _build_cases()


def _arg(n: int) -> str:
    return "x" if n == 1 else f"{n}x"


def _lhs_latex(form: _Form, p: int, q: int) -> str:
    op = "-" if form.combine == "diff" else "+"
    return rf"\{form.outer} {_arg(p)} {op} \{form.outer} {_arg(q)}"


def _product_latex(form: _Form, a: int, b: int) -> str:
    lead = "-2" if form.coef < 0 else "2"
    return rf"{lead}\{form.fa} {_arg(a)}\,\{form.fb} {_arg(b)}"


def _gen(rng: random.Random) -> dict:
    case = rng.choice(_CASES)
    form, a, b, hi = case.form, case.a, case.b, case.hi
    p, q = a - b, a + b

    product = case.form.coef * _FN[form.fa](a * _X) * _FN[form.fb](b * _X)
    rhs_latex = rf"\{form.fb} {_arg(b)}"
    half = sympy.Rational(1, form.coef)

    return {
        "form": form.key,
        "a": a,
        "b": b,
        "p": p,
        "q": q,
        "upper_deg": hi,
        "identity_latex": form.identity_latex,
        "expand_latex": form.expand_latex,
        "lhs_latex": _lhs_latex(form, p, q),
        "product_latex": _product_latex(form, a, b),
        "rhs_latex": rhs_latex,
        "factor_latex": (
            rf"{rhs_latex}\big({'-2' if form.coef < 0 else '2'}"
            rf"\{form.fa} {_arg(a)} - 1\big) = 0"
        ),
        "half_latex": sympy.latex(half),
        "answer_simplify": product,
        "answer_solutions": frozenset(case.solutions),
        "solutions_sorted": case.solutions,  # printing order, for the memo
        "variant": f"s2p:{form.key}:{a}:{b}:{hi}",
    }


trig_sum_to_product = Problem(
    id="trig_sum_to_product",
    type_id="trig_sum_to_product",
    name="Prove a sum-to-product identity, hence simplify, hence solve",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 2,
            "param_key": "answer_simplify",
            "answer_form": "product",
            "part": "simplify",
        },
        {
            "kind": "set_equality",
            "marks_possible": 2,
            "param_key": "answer_solutions",
            "part": "solve",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="2025 May/June P2",
        question="6.2",
        marks=9,
    ),
)


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry

    print(f"{len(_CASES)} cases")
    engine = Engine(
        registry=InMemoryRegistry({trig_sum_to_product.id: trig_sum_to_product})
    )
    for seed in range(6):
        p = engine.instantiate(trig_sum_to_product.id, seed=seed).params
        sols = ", ".join(f"{s}°" for s in p["solutions_sorted"])
        print(
            f"seed {seed}: {p['lhs_latex']}  =  {p['product_latex']}"
            f"   | solve on [0;{p['upper_deg']}] → {sols}"
        )
