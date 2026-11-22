"""
Total probability solved backwards — ``tree_total_backwards`` (2025 November P1
11.2, 4 marks).

Printed: N people a day buy one of two things; the first stage's chance r (rain);
one conditional is t times the other (coffee on a rainy day is t times as likely as
on a dry one); and the total chance q of the thing (coffee on any day). Asked: how
many of the thing are sold on one kind of day.

**The method.** Let x be the smaller conditional, so the other is t·x. The total
probability over the two branches is r·t·x + (1 − r)·x = q, one linear equation:
x = q / (r·t + 1 − r). The count is x·N on the dry day, t·x·N on the rainy one.
The tree is the forward ``tree_total_probability`` read from its far end.

**The draw (backward, from the printed total).** r a multiple of 5% from 20% to
80%, t from 2 to 4, and q = a/b with b from 2 to 12, so the total is a fraction a
paper prints. That fixes x; rejected when t·x > 1 (the larger conditional is no
probability). N is then a multiple of x's denominator from 40 to 300, so the count
is whole; a draw with no such multiple is rejected. Which day is asked is drawn
50/50. The source: 120 people, 75%, three times, 7/12; x = 7/30, 28 cups on a
non-rainy day.

Engine-graded: the count (1), the memo's last tick. Hand-marked: the two branch
products and setting their sum to q (3).
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_N_RANGE = (40, 300)

# Display only. Each: the first stage's event (as a day), its opposite, the thing
# counted (singular, plural units), the alternative.
CONTEXTS: tuple[dict[str, str], ...] = (
    {
        "stage": "rain on any given day",
        "yes": "a rainy day",
        "no": "a non-rainy day",
        "buy": "buying a cup of coffee",
        "units": "cups of coffee",
        "either": "a cup of coffee or a bottle of water",
        "place": "a kiosk",
        "event": "coffee",
    },
    {
        "stage": "a hot day",
        "yes": "a hot day",
        "no": "a day that is not hot",
        "buy": "buying an ice cream",
        "units": "ice creams",
        "either": "an ice cream or a muffin",
        "place": "a beach café",
        "event": "ice cream",
    },
)


def _gen(rng: random.Random) -> dict:
    while True:
        r = sympy.Rational(rng.randrange(20, 85, 5), 100)
        t = rng.randint(2, 4)
        b = rng.randint(2, 12)
        q = sympy.Rational(rng.randint(1, b - 1), b)
        x = q / (r * t + 1 - r)
        if t * x > 1:
            continue  # the larger conditional is no probability
        d = x.q
        totals = [n for n in range(d, _N_RANGE[1] + 1, d) if n >= _N_RANGE[0]]
        if not totals:
            continue
        break
    n = rng.choice(totals)
    day = rng.choice(("yes", "no"))
    count = (t * x if day == "yes" else x) * n
    return {
        "context": rng.randrange(len(CONTEXTS)),
        "n_people": n,
        "r": r,
        "t": t,
        "q": q,
        "day": day,
        "x": x,
        "count": count,
    }


tree_total_backwards = Problem(
    id="tree_total_backwards",
    type_id="tree_probability",
    name="Total probability solved backwards: a conditional ratio, the total given, "
    "to a count",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {"kind": "symbolic_equality", "marks_possible": 1, "param_key": "count"},
    ],
    corpus_anchor=CorpusAnchor(
        paper="2025 November P1",
        question="11.2",
        marks=4,  # r·t·x, (1 − r)·x, = q (hand); the count
    ),
)
