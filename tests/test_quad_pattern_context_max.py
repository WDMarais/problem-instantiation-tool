"""
``quad_pattern_context_max`` (2025 November P1 Q3): a quadratic pattern in
context; the next value, Tₙ shown, the maximum, and a value's second time.

The generator's answers are never trusted: the three values, the step asked and
the value asked again are read off the printed card. The pattern is carried on by
its differences alone (a constant second difference, no Tₙ), the maximum found by
walking the terms until they fall, and the second time by walking on until the
value comes back. Every mark is round-tripped through the verifier, and the F1
predicate is exercised both ways. Numbers only.
"""

import random
import re

import pytest

from content.problems.quad_pattern_context_max import (
    CONTEXTS,
    _gen,
    quad_pattern_context_max,
)
from content.scope.quad_pattern_context_max import quad_pattern_context_max_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.templates.sequences import template_quad_pattern_context_max

_SEEDS = range(200)
_ID = quad_pattern_context_max.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: quad_pattern_context_max}))


def _read(params):
    card = template_quad_pattern_context_max(params)
    row = card.display_math.split(r"\hline")[1]
    values = [int(v) for v in re.findall(r"& (\d+)", row)]
    step = int(re.search(r"(\d+)\.$", card.subparts[0].instruction).group(1))
    again = int(re.search(r" (\d+) ", card.subparts[3].instruction).group(1))
    return values, step, again


def _walk(values):
    """The pattern carried on by its differences: yields T₁, T₂, …"""
    t, d = values[0], values[1] - values[0]
    s = (values[2] - values[1]) - d
    while True:
        yield t
        t, d = t + d, d + s


def _solve(params):
    values, step, again = _read(params)
    terms = []
    for t in _walk(values):
        terms.append(t)
        if len(terms) > 3 and t < terms[-2] and t < again:
            break
    top = max(terms)
    n_max = terms.index(top) + 1
    first = terms.index(again) + 1
    second = next(n for n, t in enumerate(terms, start=1) if t == again and n > first)
    return terms[step - 1], n_max, top, second


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        assert _solve(p) == (p["next"], p["n_max"], p["max"], p["again"]), seed


def test_the_shown_formula_fits_the_table():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        ask = template_quad_pattern_context_max(p).subparts[1].instruction
        formula = re.search(r"T_n = (.+)\$\.$", ask).group(1)
        values, _, _ = _read(p)
        for n, v in enumerate(values, start=1):
            expr = re.sub(r"(\d) n", r"\1*n", formula.replace("^{2}", "**2"))
            assert eval(expr, {"n": n}) == v, (seed, formula)


class _Picker(random.Random):
    """Feeds the source's numbers: a = −1, v = 19, c = −1, p = 5, i = 3, the
    torpedo."""

    def choice(self, seq):
        return -1

    def randint(self, a, b):
        return {(4, 30): 19, (-20, 20): -1, (4, 6): 5, (1, 3): 3}[(a, b)]

    def randrange(self, *args):
        return 0


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P1 Q3 (numbers only): 36; 71; 104; T₅ = 164;
    # Tₙ = −n² + 38n − 1; maximum 360 at n = 19; 104 again at n = 35
    p = _gen(_Picker())
    assert p["terms"] == [36, 71, 104]
    assert (p["next"], p["n_max"], p["max"], p["again"]) == (164, 19, 360, 35)
    assert _solve(p) == (164, 19, 360, 35)


def test_every_context_slope_and_asked_value_is_drawn():
    eng = _eng()
    ps = [eng.instantiate(_ID, seed=s).params for s in _SEEDS]
    assert {p["context"] for p in ps} == set(range(len(CONTEXTS)))
    assert {p["a"] for p in ps} == {-1, -2, -3}
    assert {p["i"] for p in ps} == {1, 2, 3}


def _rate(inst, *answers):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    )


def test_full_marks_round_trip():
    eng = _eng()
    for seed in range(40):
        inst = eng.instantiate(_ID, seed=seed)
        p = inst.params
        r = _rate(inst, p["next"], p["n_max"], p["max"], p["again"])
        assert r.marks_awarded == r.marks_possible == 4, seed


def test_the_first_time_for_the_second_loses_that_mark():
    inst = _eng().instantiate(_ID, seed=0)
    p = inst.params
    r = _rate(inst, p["next"], p["n_max"], p["max"], p["i"])
    assert r.marks_awarded == 3


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert quad_pattern_context_max_in_scope(inst) == [], seed


def _with(inst, **changes):
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **changes}}
    )


@pytest.mark.parametrize(
    "changes, why",
    [
        ({"a": 1, "b": 0, "c": 0, "terms": [1, 4, 9]}, "no maximum"),
        # −n² + 5n + 10: 14; 16; 16 — the top is shared by n = 2 and 3
        ({"a": -1, "b": 5, "c": 10, "terms": [14, 16, 16]}, "not one"),
        ({"a": -1, "b": 38, "c": -40, "terms": [-3, 32, 65]}, "not positive"),
        ({"p": 3}, "printed in the table"),
    ],
)
def test_the_predicate_rejects_an_ill_posed_pattern(changes, why):
    inst = _eng().instantiate(_ID, seed=0)
    reasons = quad_pattern_context_max_in_scope(_with(inst, **changes))
    assert any(why in r for r in reasons), reasons


def test_the_predicate_catches_a_wrong_stored_answer():
    inst = _eng().instantiate(_ID, seed=0)
    reasons = quad_pattern_context_max_in_scope(_with(inst, max=1))
    assert any("stored max" in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_quad_pattern_context_max
