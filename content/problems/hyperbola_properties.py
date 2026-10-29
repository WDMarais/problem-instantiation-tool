"""
Functions & Graphs — ``hyperbola_properties`` (the shared-stem compound).

Given the *equation* of a rectangular hyperbola ``f(x) = a/(x - m) + q`` (with the
vertical asymptote at ``x = m = -p`` in the internal ``y = a/(x+p)+q`` convention),
read/compute six coupled properties off it — the whole of a real NSC Q4:

    4.1  M  = asymptote intersection  = (-p, q)
    4.2  D  = y-intercept             = (0, a/p + q)
    4.3  t  : line of symmetry y = x + t through M → t = p + q
    4.4  f(x) ≤ 0 on [C, -p) (q > 0), or f(x) ≥ 0 on (-p, C] (q < 0); C = x-intercept
    4.5  A  = point on f closest to M = (-p + √a, q + √a)   (upper-right branch)
    4.6  AA′ under a reflection in the y-axis (h(x) = f(-x)) = 2·|Aₓ|

This is the tool's first *compound* problem: ONE instantiation feeds all six
sub-parts, so 4.6 genuinely reads 4.5's A and 4.3 reads 4.1's M — a coupling the
independent-slot paper layer could not express. The verifier grades the eight
answer *values* (M and A coordinate-wise, like ``circumcentre``; the interval via
``set_solution``); the method/setup lines each sub-part also carries are marked by
hand (declared per sub-part in the template, reconciled by the paper layer).

**F1-gated** (``hyperbola_properties_in_scope``): the closest-point A must be a
lattice point (``a`` a perfect square) and must not collapse onto the y-axis
(``-p + √a ≠ 0``, else A = D and AA′ = 0), A must not sit on the x-axis
(``q + √a ≠ 0``, else A = C), and the 4.4 region must be one clean non-empty
half-open interval (``a > 0``, ``q ≠ 0``, ``q | a`` for an integer x-intercept).
The predicate re-derives all of this from the presented ``a, p, q`` — see
``content/scope_predicates.py``.

**Either sign of q.** With ``a > 0`` the region ``f ≤ 0`` is the bounded ``[C, -p)``
only when ``q > 0``; for ``q < 0`` it is two rays. So 4.4 asks the mirror image
instead, ``f ≥ 0`` on ``(-p, C]``: closed at the intercept, open at the asymptote,
on whichever side the intercept is (docs/hyperbola-q-sign-enhancement.md).
"""

from __future__ import annotations

import math
import random

import sympy

from problem_instantiation_tool.model import Ask, Move, Op, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x = sympy.Symbol("x")

_A_SQUARES = (1, 4, 9, 16, 25, 36)  # a square ⇒ A = (-p+√a, q+√a) is a lattice point
_P_RANGE = range(-4, 5)
# The diagram's window holds M, C, D and A, so a point far from M shrinks the curve
# to a corner of the figure. Every named point stays within this many "knee"
# lengths (√a) of M: the reach of the original a ∈ {1, 4, 9}, q > 0 draws, which
# all fit it (C is a/q from M, D is a/p above it; p and q place M off the origin).
_REACH = 3


def _well_posed(a: int, q: int, p: int) -> bool:
    r = math.isqrt(a)
    return (
        a % q == 0  # integer x-intercept C = -a/q - p
        and p != 0  # M off the y-axis
        and p != r  # A off the y-axis ⇒ AA′ ≠ 0, A ≠ D
        and q != -r  # A off the x-axis ⇒ A ≠ C
        and sympy.Rational(-a, q) != p  # C off the y-axis, distinct from D
    )


def _in_view(a: int, q: int, p: int) -> bool:
    r = math.isqrt(a)
    spread = (abs(p), abs(q), abs(sympy.Rational(a, q)), abs(sympy.Rational(a, p)))
    return max(spread) <= _REACH * r


# drawn uniformly over the whole set, so no one asymptote or answer dominates
_DRAWS = tuple(
    (a, q, p)
    for a in _A_SQUARES
    for q in range(-a, a + 1)
    if q
    for p in _P_RANGE
    if p and _well_posed(a, q, p) and _in_view(a, q, p)
)


def _gen(rng: random.Random) -> dict:
    a, q, p = rng.choice(_DRAWS)
    r = math.isqrt(a)

    mx, my = -p, q  # 4.1 M
    cx = sympy.Rational(-a, q) - p  # x-intercept C (f = 0)
    dy = sympy.Rational(a, p) + q  # 4.2 D (y-intercept, may be a fraction)
    t = p + q  # 4.3 line-of-symmetry offset
    # 4.4 closed at the intercept, open at the asymptote: f ≤ 0 on [C, M_x) when
    # q > 0, and the mirror image f ≥ 0 on (M_x, C] when q < 0
    if q > 0:
        solution_set = sympy.Interval(cx, mx, left_open=False, right_open=True)
    else:
        solution_set = sympy.Interval(mx, cx, left_open=True, right_open=False)
    ax, ay = mx + r, my + r  # 4.5 A on the upper-right branch
    aa_prime = 2 * abs(ax)  # 4.6 reflection in y-axis: A′ = (-Aₓ, A_y)

    denom = f"x - {mx}" if mx >= 0 else f"x + {-mx}"
    return {
        "a": a,
        "p": p,
        "q": q,
        "sqrt_a": r,
        "f_latex": rf"f(x) = \frac{{{a}}}{{{denom}}} {'+' if q > 0 else '-'} {abs(q)}",
        # 4.4 asks f ≤ 0 or, for q < 0, f ≥ 0
        "ineq": r"\le" if q > 0 else r"\ge",
        # 4.1 M — graded coordinate-wise
        "m_x": mx,
        "m_y": my,
        # 4.2 D
        "d_y": dy,
        # 4.3 t
        "t": t,
        # 4.4 f ≤ 0 / f ≥ 0
        "c_x": cx,
        "solution_set": solution_set,
        # 4.5 A — graded coordinate-wise
        "a_x": ax,
        "a_y": ay,
        # 4.6 AA′
        "aa_prime": aa_prime,
    }


class UnknownTransformationError(ValueError):
    """``identify_transformation`` was given an h that is not a transformation of
    f this problem knows (only h(x) = f(−x), the reflection in the y-axis)."""


def _f_at(f: dict, x) -> sympy.Expr:
    return sympy.Rational(f["a"]) / (x - f["m"]) + f["q"]


def _sign_region(intercept, asymptote, relation: str) -> sympy.Set:
    # the bounded region between the intercept and the asymptote, closed at the
    # intercept and open at the asymptote; ``relation`` (f ≤ 0 or f ≥ 0) picked
    # which region that is, so it does not change where the region's ends are
    if intercept < asymptote:
        return sympy.Interval(intercept, asymptote, right_open=True)
    return sympy.Interval(asymptote, intercept, left_open=True)


def _identify(f: dict, h: dict) -> str:
    if h == {"a": -f["a"], "m": -f["m"], "q": f["q"]}:
        return "reflect_in_y_axis"
    raise UnknownTransformationError(f"h = {h} is not f(-x) for f = {f}")


def _image(point: tuple, by: str) -> tuple:
    if by != "reflect_in_y_axis":
        raise UnknownTransformationError(by)
    return (-point[0], point[1])


def _distance(**ends) -> tuple:
    (x1, y1), (x2, y2) = ends["from"], ends["to"]
    return (sympy.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2),)


# What each move's op computes, so a move can be re-run on a student's own earlier
# values (follow-through) and the stored results checked against the maths. f is
# a/(x − m) + q; the closest point to the centre of a/(x − m) + q sits √a along
# both axes, whatever the centre.
OPS: dict[str, Op] = {
    "read_asymptotes": lambda f: (f["m"], f["q"]),
    "intersect": lambda x, y: (x, y),
    "substitute": lambda f, x: (_f_at(f, x),),
    "line_through": lambda point, gradient: (point[1] - gradient * point[0],),
    "solve_zero": lambda f: (f["m"] - sympy.Rational(f["a"], f["q"]),),
    "sign_region": lambda intercept, asymptote, relation: (
        _sign_region(intercept, asymptote, relation),
    ),
    "minimise_distance": lambda f, to: (sympy.sqrt(f["a"]),),
    "point_on_branch": lambda centre, u: (centre[0] + u, centre[1] + u),
    "identify_transformation": lambda f, h: (_identify(f, h),),
    "image": lambda point, by: (_image(point, by),),
    "distance": _distance,
}


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model: f and the four named points as
    givens, and for each part the method as moves. Representations (the paper card
    first) read this rather than the params."""
    a, q, r = params["a"], params["q"], params["sqrt_a"]
    mx, my = params["m_x"], params["m_y"]
    ax, ay = params["a_x"], params["a_y"]
    f = {"a": a, "m": mx, "q": q}  # f(x) = a/(x − m) + q
    return ProblemModel(
        problem_id="hyperbola_properties",
        givens={
            "f": f,
            "domain": sympy.S.Reals - sympy.FiniteSet(mx),
            # named on the figure by letter; their coordinates are asked
            "points": {
                "M": "asymptotes_meet",
                "C": "x_intercept",
                "D": "y_intercept",
                "A": "closest_to_M",
            },
        },
        asks=(
            Ask(
                "M",
                (
                    Move(
                        "read_asymptotes",
                        {"f": "f"},
                        {"x_asymptote": mx, "y_asymptote": my},
                    ),
                    Move(
                        "intersect",
                        {"x": "x_asymptote", "y": "y_asymptote"},
                        {"m_x": mx, "m_y": my},
                    ),
                ),
                answers=("m_x", "m_y"),
            ),
            Ask(
                "D",
                (Move("substitute", {"f": "f", "x": 0}, {"d_y": params["d_y"]}),),
                answers=("d_y",),
            ),
            Ask(
                "t",
                (
                    Move(
                        "line_through",
                        {"point": ("m_x", "m_y"), "gradient": 1},
                        {"t": params["t"]},
                    ),
                ),
                answers=("t",),
            ),
            Ask(
                "f_le_0",
                (
                    Move("solve_zero", {"f": "f"}, {"c_x": params["c_x"]}),
                    Move(
                        "sign_region",
                        {"intercept": "c_x", "asymptote": "m_x", "relation": "rel"},
                        {"solution_set": params["solution_set"]},
                    ),
                ),
                answers=("solution_set",),
                # f ≤ 0 when q > 0; the mirror image f ≥ 0 when q < 0
                givens={"rel": "le" if q > 0 else "ge"},
            ),
            Ask(
                "A",
                (
                    Move(
                        "minimise_distance",
                        {"f": "f", "to": ("m_x", "m_y")},
                        {"u": r},
                    ),
                    Move(
                        "point_on_branch",
                        {"centre": ("m_x", "m_y"), "u": "u"},
                        {"a_x": ax, "a_y": ay},
                    ),
                ),
                answers=("a_x", "a_y"),
            ),
            Ask(
                "AA'",
                (
                    Move(
                        "identify_transformation",
                        {"f": "f", "h": "h"},
                        {"transformation": "reflect_in_y_axis"},
                    ),
                    Move(
                        "image",
                        {"point": ("a_x", "a_y"), "by": "transformation"},
                        {"a_prime": (-ax, ay)},
                    ),
                    Move(
                        "distance",
                        {"from": ("a_x", "a_y"), "to": "a_prime"},
                        {"aa_prime": params["aa_prime"]},
                    ),
                ),
                answers=("aa_prime",),
                givens={"h": {"a": -a, "m": -mx, "q": q}},  # h(x) = f(−x)
            ),
        ),
    )


hyperbola_properties = Problem(
    id="hyperbola_properties",
    type_id="hyperbola_properties",
    name="Read six coupled properties off a hyperbola's equation (NSC Q4)",
    artifact_type="practice",
    problem_spec=_gen,
    # Eight answer-value steps (canonical scheme = 9). M and A coordinate-wise;
    # the f≤0 interval via set_solution. The paper layer splits each sub-part's
    # headline marks into these auto steps + hand-marked method lines.
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "m_x",
            "part": "M",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "m_y",
            "part": "M",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "d_y",
            "part": "D",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "t",
            "part": "t",
        },
        {
            "kind": "set_solution",
            "marks_possible": 2,
            "param_key": "solution_set",
            "part": "f_le_0",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "a_x",
            "part": "A",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "a_y",
            "part": "A",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "aa_prime",
            "part": "AA'",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="2025 May/June P1",
        question="4",  # the whole hyperbola question (shared stem, 4.1–4.6)
        marks=15,
    ),
)


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry
    from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

    engine = Engine(
        registry=InMemoryRegistry({hyperbola_properties.id: hyperbola_properties})
    )
    for seed in (1, 7, 13):
        p = engine.instantiate(hyperbola_properties.id, seed=seed).params
        print(f"=== seed {seed}: a={p['a']} p={p['p']} q={p['q']} ===")
        print(
            f"  M={p['m_x'], p['m_y']}  D=(0,{p['d_y']})  t={p['t']}  "
            f"f<=0 on {p['solution_set']}  A={p['a_x'], p['a_y']}  AA'={p['aa_prime']}"
        )
        inst = engine.instantiate(hyperbola_properties.id, seed=seed)
        keys = ["m_x", "m_y", "d_y", "t", "solution_set", "a_x", "a_y", "aa_prime"]
        attempt = SolutionAttempt(steps=[SubmittedStep(p[k]) for k in keys])
        r = inst.verifier.rate(attempt)
        print(f"  all-correct → {r.marks_awarded}/{r.marks_possible} ok={r.is_correct}")
