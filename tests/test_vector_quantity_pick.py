"""
``vector_quantity_pick`` (0625 2026 May/June P42 1(b)(ii)): pick every vector.

The generator's answers are never trusted: the vectors are read again off the
printed options, from the definition (a vector has a direction), and every pick
pattern is marked by the engine against the list rule. The F1 predicate is
exercised both ways. Numbers only: the words are ours.
"""

import random
import re

import pytest

from content.problems.vector_quantity_pick import vector_quantity_pick
from content.scope.vector_quantity_pick import vector_quantity_pick_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)

# what each quantity is, from its definition: does it say which way?
_DIRECTED = {
    "force": "a push or pull in a direction",
    "weight": "the gravitational force, downwards",
    "velocity": "speed in a given direction",
    "acceleration": "rate of change of velocity",
    "momentum": "mass times velocity",
    "electric field strength": "force per unit charge, along the field",
    "gravitational field strength": "force per unit mass, towards the mass",
}


def _eng():
    return Engine(
        registry=InMemoryRegistry({vector_quantity_pick.id: vector_quantity_pick})
    )


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[vector_quantity_pick.id].template(params)


def _printed_options(card) -> list[str]:
    html = card.response.question_html("1")
    return re.findall(r'class="tap-opt"[^>]*>([^<]*)</button>', html)


def _solve(card):
    """The vectors, read off the options the card prints."""
    return sorted(o for o in _printed_options(card) if o in _DIRECTED)


def _marks(inst, picks):
    attempt = SolutionAttempt(steps=[SubmittedStep(value=[picks])])
    return inst.verifier.rate(attempt).marks_awarded


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(vector_quantity_pick.id, seed=seed)
        card = _card(inst.params)
        vectors = _solve(card)
        assert len(_printed_options(card)) == 6, seed
        assert len(vectors) == 3, seed
        assert _marks(inst, vectors) == 2, seed
        # the memo names exactly these
        assert all(v in card.worked_steps[0] for v in vectors), seed


def test_the_list_rule_on_every_pattern_of_picks():
    eng = _eng()
    rng = random.Random(0)
    for seed in range(20):
        inst = eng.instantiate(vector_quantity_pick.id, seed=seed)
        options = _printed_options(_card(inst.params))
        vectors = set(_solve(_card(inst.params)))
        for _ in range(20):
            picks = [o for o in options if rng.random() < 0.5]
            net = len(vectors & set(picks)) - len(set(picks) - vectors)
            want = 2 if net >= 3 else 1 if net >= 2 else 0
            assert _marks(inst, picks) == want, (seed, picks)


def test_the_source_shape_reproduces_its_marks():
    # 0625 2026 May/June P42 Q1(b)(ii): six quantities, three vectors, B2 / B1 for 2
    params = {
        "blanks": [
            {
                "options": [
                    "acceleration",
                    "electric field strength",
                    "energy",
                    "mass",
                    "time",
                    "weight",
                ],
                "accepted": ["acceleration", "electric field strength", "weight"],
                "multi": True,
            }
        ]
    }
    inst = _eng().instantiate(vector_quantity_pick.id, params=params)
    assert vector_quantity_pick_in_scope(inst) == []
    assert _marks(inst, ["acceleration", "electric field strength", "weight"]) == 2
    assert _marks(inst, ["acceleration", "weight"]) == 1
    assert (
        _marks(inst, ["acceleration", "weight", "electric field strength", "mass"]) == 1
    )


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(vector_quantity_pick.id, seed=seed)
        assert vector_quantity_pick_in_scope(inst) == [], seed


def _swap_scalar(blank, to, accept=False):
    """Put ``to`` in place of the first scalar on the list."""
    i = next(i for i, o in enumerate(blank["options"]) if o not in blank["accepted"])
    blank["options"][i] = to
    if accept:
        blank["accepted"] = [*blank["accepted"], to]


@pytest.mark.parametrize(
    "change, complaint",
    [
        # a scalar accepted in place of a vector
        (
            lambda b: b.update(
                accepted=[
                    *b["accepted"][:2],
                    next(o for o in b["options"] if o not in b["accepted"]),
                ]
            ),
            "accepts",
        ),
        (lambda b: _swap_scalar(b, "pressure"), "not on the syllabus"),
        (lambda b: b["options"].append("pressure"), "six distinct"),
    ],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, complaint):
    params = _eng().instantiate(vector_quantity_pick.id, seed=1).params
    blank = {**params["blanks"][0]}
    blank["options"] = list(blank["options"])
    change(blank)
    inst = _eng().instantiate(vector_quantity_pick.id, params={"blanks": [blank]})
    assert any(complaint in p for p in vector_quantity_pick_in_scope(inst))


def test_four_vectors_are_out_of_the_source_shape():
    params = _eng().instantiate(vector_quantity_pick.id, seed=1).params
    blank = {**params["blanks"][0], "options": list(params["blanks"][0]["options"])}
    spare = next(v for v in _DIRECTED if v not in blank["options"])
    _swap_scalar(blank, spare, accept=True)
    inst = _eng().instantiate(vector_quantity_pick.id, params={"blanks": [blank]})
    assert any("three vectors" in p for p in vector_quantity_pick_in_scope(inst))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.physics_recall import template_vector_quantity_pick

    assert PROBLEMS[vector_quantity_pick.id].template is template_vector_quantity_pick
