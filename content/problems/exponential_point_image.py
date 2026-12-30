"""
An exponential through a point — ``exponential_point_image`` (2024 Nov P1 Q4, 9
marks).

Printed: f(x) = a^x + q with q given and a > 0 unknown, a point B(k; y_B) on f,
and later a point C on f at a given height y_C. The parts:

- **base** (4.1, 2): B substituted, a^k = y_B − q, so a is the positive k-th
  root;
- **range** (4.2, 1): y > q;
- **sketch** (4.3, 3): f drawn with its y-intercept (0; 1 + q), its asymptote
  y = q, its x-intercept where it has one, and its shape (rising when a > 1);
- **image** (4.4, 3): C's x from a^x = y_C − q, written with base a on both
  sides, then C reflected in y = x: C' = (y_C; x_C).

**The draw.** a is 2 to 5, a unit fraction 1/2 to 1/5, or one of 2/3, 3/2, 3/4,
4/3, 2/5, 5/2 (the source's 2/3), so f rises or falls and a fraction is as likely
as a whole base. B sits at k = 2, 3 or −2, so finding a is a root, not a read-off.
Three quarters of the time q is minus a whole power of a (−1 always among them,
the source's), so the x-intercept is a whole number, as in the 2023 paper's
exponential; otherwise q is 1, 2 or 3 and f has no x-intercept. C is at a whole
x_C from −3 to 3; landing on B or the y-intercept is kept at its natural rate.
The source: f(x) = a^x − 1, B(2; −5/9), so a = 2/3; C at y = 19/8, x = −3, and
C' = (19/8; −3).

Engine-graded: a, the range, x_C and C' (1 each). The substitutions and the
sketch are hand-marked.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.steps import exponential, parabola
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

X = sympy.Symbol("x")
R = sympy.Rational

WHOLE = (2, 3, 4, 5)
BASES = (
    *(sympy.Integer(n) for n in WHOLE),
    *(R(1, n) for n in WHOLE),
    *(R(p, r) for p, r in ((2, 3), (3, 2), (3, 4), (4, 3), (2, 5), (5, 2))),
)
B_AT = (2, 3, -2)
C_AT = (-3, -2, -1, 0, 1, 2, 3)
ABOVE = (1, 2, 3)
POWER_LIMIT = 32  # −q = a^n at most this, so the asymptote stays near the curve


def powers(a) -> tuple[int, ...]:
    """The whole numbers a^n (n from −5 to 5) up to POWER_LIMIT: 1 always."""
    return tuple(
        sorted(
            {
                int(a**n)
                for n in range(-5, 6)
                if (a**n).is_Integer and a**n <= POWER_LIMIT
            }
        )
    )


OPS = {
    "base_from_point": exponential.OPS["base_from_point"],
    "exp_range": exponential.OPS["exp_range"],
    "asymptote_of": exponential.OPS["asymptote_of"],
    # the one real x where f = 0, its logs collapsed (log 8/log 2 is 3)
    "real_root": lambda f: (sympy.simplify(exponential.real_root(f)),),
    "combine": exponential.OPS["combine"],
    "evaluate": parabola.OPS["evaluate"],
    # f(x) = a^x + q once a is known
    "write_exponential": lambda a, q: (a**X + q,),
    # (x; y) reflected in y = x
    "reflect_in_y_eq_x": lambda x, y: ((y, x),),
}


def _asks(r) -> tuple[Ask, ...]:
    """The four asks, each move's results read from ``r`` by name (``None`` while
    the generator replays them). The sketch finds an x-intercept only when f has
    one (q < 0)."""
    sketch = [
        Move("evaluate", {"expr": "f", "x": 0}, {"y_intercept": r["y_intercept"]}),
        Move("asymptote_of", {"f": "f"}, {"asymptote": r["asymptote"]}),
    ]
    if r["q"] < 0:
        sketch.append(Move("real_root", {"f": "f"}, {"x_intercept": r["x_intercept"]}))
    return (
        Ask(
            "base",
            (
                Move(
                    "base_from_point",
                    {"sign": 1, "q": "q", "point": "B"},
                    {"a": r["a"]},
                ),
                Move("write_exponential", {"a": "a", "q": "q"}, {"f": r["f"]}),
            ),
            answers=("a",),
        ),
        Ask(
            "range",
            (Move("exp_range", {"sign": 1, "asymptote": "q"}, {"range": r["range"]}),),
            answers=("range",),
        ),
        Ask("sketch", tuple(sketch), answers=()),
        Ask(
            "image",
            (
                Move(
                    "combine",
                    {"f": "f", "scale": 1, "shift": r["minus_y_c"]},
                    {"level": r["level"]},
                ),
                Move("real_root", {"f": "level"}, {"x_c": r["x_c"]}),
                Move(
                    "reflect_in_y_eq_x",
                    {"x": "x_c", "y": "y_c"},
                    {"image": r["image"]},
                ),
            ),
            answers=("x_c", "image"),
        ),
    )


def _givens(p: dict) -> dict:
    return {"q": p["q"], "B": p["B"], "y_c": p["y_c"]}


def model(params: dict) -> ProblemModel:
    """The printed f, B and C's height as a problem model."""
    return ProblemModel("exponential_point_image", _givens(params), _asks(params))


def solve(drawn: dict) -> dict:
    """The drawn numbers with every move's result."""
    blank_results = defaultdict(lambda: None, q=drawn["q"], minus_y_c=-drawn["y_c"])
    blank = ProblemModel(
        "exponential_point_image", _givens(drawn), _asks(blank_results)
    )
    return {**drawn, "minus_y_c": -drawn["y_c"], **replay(blank, OPS)}


def draw(a, q: int, k: int, x_c: int) -> dict:
    """The printed numbers for base a, shift q, B at x = k and C at x = x_c."""
    a = sympy.nsimplify(a)
    return solve(
        {
            "q": q,
            "B": (k, a**k + q),
            "y_c": a**x_c + q,
            "true_a": a,
            "true_x_c": x_c,
        }
    )


def _gen(rng: random.Random) -> dict:
    a = rng.choice(BASES)
    if rng.random() < 0.75:
        q = -rng.choice(powers(a))
    else:
        q = rng.choice(ABOVE)
    return draw(a, q, rng.choice(B_AT), rng.choice(C_AT))


def source_params() -> dict:
    """The source's numbers (2024 Nov P1 Q4): f(x) = a^x − 1 through B(2; −5/9),
    C at y = 19/8."""
    return draw(R(2, 3), -1, 2, -3)


# one draw per run of moves the model can have (content.model_catalogue.Family)
SCENARIOS = {
    "an x-intercept": source_params(),
    "no x-intercept": draw(2, 3, 2, -1),
}


def _step(kind: str, key: str, part: str, **pad: str) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part, **pad}


exponential_point_image = Problem(
    id="exponential_point_image",
    type_id="exponential_point_image",
    name="An exponential through a point: base, range, sketch, image in y = x",
    artifact_type="practice",
    problem_spec=_gen,
    # four answer marks of the 9; the substitutions and the sketch by hand
    verifier_spec=[
        _step("symbolic_equality", "a", "base", pad="number"),
        _step("set_solution", "range", "range", pad="interval", letters="y"),
        _step(
            "symbolic_equality",
            "x_c",
            "image",
            pad="number",
            asks="the $x$-coordinate of $C$",
        ),
        _step("symbolic_equality", "image", "image", pad="point", asks="$C'$"),
    ],
    corpus_anchor=CorpusAnchor(paper="2024 Nov P1", question="4", marks=9),
)
