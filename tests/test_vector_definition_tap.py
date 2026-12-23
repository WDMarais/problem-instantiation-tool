"""
``vector_definition_tap`` (0625 2026 May/June P42 1(b)(i)): complete what a
vector has, or a scalar lacks.

The generator's answer is never trusted: the sentence is read off the printed
question and the word is picked from the printed options by what a vector is (a
magnitude and a direction). Every pick is marked by the engine. The F1 predicate
is exercised both ways. Numbers only: the words are ours.
"""

import re

import pytest

from content.problems.vector_definition_tap import vector_definition_tap
from content.scope.vector_definition_tap import vector_definition_tap_in_scope
from problem_instantiation_tool.choices import ChoiceSpecError
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(100)
P = vector_definition_tap


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _printed(card) -> tuple[str, list[str]]:
    html = card.response.question_html("1")
    words = re.search(r'class="tap-words">(.*?)<span', html)[1].strip()
    return words, re.findall(r'class="tap-opt"[^>]*>([^<]*)</button>', html)


def _marks(inst, pick):
    attempt = SolutionAttempt(steps=[SubmittedStep(value=[pick])])
    return inst.verifier.rate(attempt).marks_awarded


@pytest.mark.parametrize("seed", _SEEDS)
def test_the_word_is_what_a_vector_has_and_a_scalar_lacks(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    card = _card(inst.params)
    words, options = _printed(card)
    # a vector: magnitude and direction; a scalar: magnitude, no direction
    assert words.endswith(("quantity has magnitude (size) and", "(size) but no"))
    assert ("vector" in words) == words.endswith(" and")
    assert len(options) == 4
    for o in options:
        assert _marks(inst, o) == (o == "direction"), (seed, o)
    assert card.worked_steps[0].endswith("<b>direction</b>.")


def test_both_sentences_are_drawn():
    keys = {_eng().instantiate(P.id, seed=s).params["sentence"] for s in _SEEDS}
    assert keys == {"vector", "scalar"}


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    assert vector_definition_tap_in_scope(_eng().instantiate(P.id, seed=seed)) == []


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {**params, "blanks": [dict(params["blanks"][0])]}
    change(params, params["blanks"][0])
    return _eng().instantiate(P.id, params=params)


@pytest.mark.parametrize(
    "change",
    [
        lambda p, b: p.update(sentence="tensor"),
        lambda p, b: b.update(accepted=["unit"]),
        lambda p, b: b.update(options=b["options"][:3] + ["size"], accepted=["size"]),
        lambda p, b: b.update(options=[*b["options"], "time"]),
        lambda p, b: b.update(multi=True),
        lambda p, b: p.update(blanks=[b, b]),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert vector_definition_tap_in_scope(_broken(change)) != []


def test_an_answer_it_does_not_offer_is_refused_by_the_engine():
    with pytest.raises(ChoiceSpecError):
        _broken(lambda p, b: b.update(accepted=["size"]))
