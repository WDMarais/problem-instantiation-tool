"""
``sun_source_tap`` (0625 2026 May/June P42 10(b)): pick the energy resource that
does, or does not, have the Sun as its main source.

The generator's answer is never trusted: the question is read off the card and
each printed resource is traced to where its energy comes from, written out here
(the Sun's radiation drives the weather, the water cycle and plant growth; the
tides come from the Moon, geothermal energy from the Earth's interior, nuclear
energy from the nucleus). Every pick is marked by the engine. The F1 predicate
is exercised both ways. Numbers only: the words are ours.
"""

import re

import pytest

from content.problems.sun_source_tap import sun_source_tap
from content.scope.sun_source_tap import sun_source_tap_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(100)
P = sun_source_tap

# each resource → the chain back to its source of energy
_CHAIN = {
    "wind": "Sun heats air unevenly",
    "waves": "Sun heats air; wind raises waves",
    "hydroelectric (water behind a dam)": "Sun evaporates water; rain fills dam",
    "fossil fuels": "Sun grew ancient plants",
    "biofuels": "Sun grows plants",
    "solar cells": "Sun's light",
    "tides": "Moon's gravity",
    "geothermal": "hot rocks in the Earth",
    "nuclear fuel": "energy stored in nuclei",
}


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _marks(inst, pick):
    attempt = SolutionAttempt(steps=[SubmittedStep(value=[pick])])
    return inst.verifier.rate(attempt).marks_awarded


@pytest.mark.parametrize("seed", _SEEDS)
def test_the_resource_matches_an_independent_solve(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    card = _card(inst.params)
    want_sun = "does not" not in card.instruction
    html = card.response.question_html("10(b)")
    options = re.findall(r'class="tap-opt"[^>]*>([^<]*)</button>', html)
    (answer,) = [o for o in options if _CHAIN[o].startswith("Sun") == want_sun]
    for o in options:
        assert _marks(inst, o) == (o == answer), (seed, o)
    assert card.worked_steps[0] == f"<b>{answer}</b>"


def test_both_questions_and_every_answer_are_drawn():
    params = [_eng().instantiate(P.id, seed=s).params for s in range(400)]
    assert {p["ask"] for p in params} == {"sun", "not_sun"}
    assert {p["blanks"][0]["accepted"][0] for p in params} == set(_CHAIN)


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    assert sun_source_tap_in_scope(_eng().instantiate(P.id, seed=seed)) == []


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {**params, "blanks": [dict(params["blanks"][0])]}
    change(params, params["blanks"][0])
    return _eng().instantiate(P.id, params=params)


def _flip_ask(p, b):
    # the accepted resource still answers the old question
    p.update(ask="sun" if p["ask"] == "not_sun" else "not_sun")


@pytest.mark.parametrize(
    "change",
    [
        lambda p, b: p.update(ask="moon"),
        _flip_ask,
        lambda p, b: b.update(
            options=["wind", "tides", "geothermal", "waves"], accepted=["tides"]
        ),
        lambda p, b: b.update(options=[*b["options"][:3], "coal"]),
        lambda p, b: b.update(multi=True),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert sun_source_tap_in_scope(_broken(change)) != []
