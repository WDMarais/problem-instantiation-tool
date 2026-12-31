"""
Functions & Graphs — ``hyperbola_sketch``: from the equation of a hyperbola to its graph
(2021 Nov P1 Q5, with 4.3 and 4.4 of 2024 May/June P1).

Printed: f(x) = a/(x − m) + q, and no figure, since drawing it is the point.

    asymptotes   x = m and y = q                                               (2)
    domain       every real x but m                                            (1)
    x_intercept  a/(x − m) = −q                                                (2)
    y_intercept  f(0)                                                          (2)
    sketch       the asymptotes, the intercepts and the shape                  (3)
    inequality   the x for which f(x) ≥ 0, or f(x) ≤ 0, off the sketch         (2)
    axis         y = −x + c through the point where the asymptotes cross       (2)

``hyperbola_properties`` and ``hyperbola_and_line`` print the graph and ask for the axis
with a positive gradient. Every move here is one of theirs
(``content.steps.hyperbola``).

**The draw.** m and q are not 0, or f has no y- or no x-intercept to ask for. An
intercept may be a fraction, as the source's are. When a = mq both intercepts are the
origin: a coincidence that is kept, and the memo names it. The asymptotes and the
intercepts stay within 3√|a| of where the asymptotes cross, as in
``hyperbola_properties``: further out the sketch squeezes an asymptote onto an axis.

Engine-graded: the asymptotes (1 each), the domain, each intercept, the inequality (2)
and the axis. The sketch and the rest of the working are hand-marked.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.steps import hyperbola
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = hyperbola.OPS
_ID = "hyperbola_sketch"
_REACH = 3


def _in_view(a: int, m: int, q: int) -> bool:
    far = max(abs(m), abs(q), abs(sympy.Rational(a, m)), abs(sympy.Rational(a, q)))
    return far**2 <= _REACH**2 * abs(a)


_ENDS = tuple(k for k in range(-4, 5) if k)
DRAWS = tuple(
    (a, m, q)
    for a in range(-12, 13)
    if a
    for m in _ENDS
    for q in _ENDS
    if _in_view(a, m, q)
)


def _gen(rng: random.Random) -> dict:
    return drawn(*rng.choice(DRAWS), rng.choice(("ge", "le")))


def drawn(a: int, m: int, q: int, relation: str) -> dict:
    """The params for f(x) = a/(x − m) + q and the inequality asked. Only what is
    printed is kept, and the answers are worked out from it by the model."""
    p = {"a": a, "m": m, "q": q, "relation": relation}
    return {**p, **replay(_built(p, defaultdict(lambda: None)), OPS)}


def _built(p: dict, r) -> ProblemModel:
    def move(op: str, *names: str, **inputs) -> Move:
        return Move(op, inputs, {n: r[n] for n in names})

    asks = (
        Ask(
            "asymptotes",
            (move("read_asymptotes", "x_asymptote", "y_asymptote", f="f"),),
            ("x_asymptote", "y_asymptote"),
        ),
        Ask("domain", (move("domain_of", "domain", f="f"),), ("domain",)),
        Ask("x_intercept", (move("solve_zero", "x_int", f="f"),), ("x_int",)),
        Ask("y_intercept", (move("substitute", "y_int", f="f", x=0),), ("y_int",)),
        Ask("sketch", (), ()),  # drawn from the four parts above, hand-marked
        # f against the x-axis, which is the line y = 0
        Ask(
            "inequality",
            (
                move(
                    "sign_table",
                    "xs",
                    f="f",
                    line=0,
                    meets=("x_int",),
                    relation="relation",
                ),
            ),
            ("xs",),
            {"relation": p["relation"]},
        ),
        Ask(
            "axis",
            (
                move("intersect", "m_x", "m_y", x="x_asymptote", y="y_asymptote"),
                move("line_through", "c", point=("m_x", "m_y"), gradient=-1),
                move("write_line", "axis", gradient=-1, const="c"),
            ),
            ("axis",),
        ),
    )
    return ProblemModel(_ID, {"f": {"a": p["a"], "m": p["m"], "q": p["q"]}}, asks)


def model(p: dict) -> ProblemModel:
    """The printed f, then the seven asks, worked forwards from it."""
    return _built(p, p)


def source_params() -> dict:
    """The numbers of 2021 Nov P1 Q5, with f(x) ≥ 0 asked."""
    return drawn(-1, 3, 2, "ge")


def _step(key: str, part: str, pad: str, **more) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": 1,
        "param_key": key,
        "part": part,
        "pad": pad,
        **more,
    }


hyperbola_sketch = Problem(
    id=_ID,
    type_id=_ID,
    name="Sketch a hyperbola from its equation",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("x_asymptote", "asymptotes", "number", asks="$x$, the vertical one"),
        _step("y_asymptote", "asymptotes", "number", asks="$y$, the horizontal one"),
        _step("domain", "domain", "interval", kind="set_solution", letters="x"),
        _step("x_int", "x_intercept", "number", asks="the $x$-coordinate"),
        _step("y_int", "y_intercept", "number", asks="the $y$-coordinate"),
        _step(
            "xs",
            "inequality",
            "interval",
            kind="set_solution",
            marks_possible=2,
            letters="x",
            items=40,
        ),
        _step("axis", "axis", "expression", asks="$y$", letters="x"),
    ],
    corpus_anchor=CorpusAnchor(paper="2021 November P1", question="5"),
)
