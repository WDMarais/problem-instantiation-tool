"""
``sound_frequency_tap`` (0625 2026 May/June P42 7(b)): complete a sentence on the
frequencies of hearing or ultrasound.

The generator's answer is never trusted: the sentence is read off the printed
question and the frequency is found from the range of hearing, written out here
in hertz, against the printed options. Every pick is marked by the engine. The F1
predicate is exercised both ways. Numbers only: the words are ours.
"""

import re

import pytest

from content.problems.sound_frequency_tap import sound_frequency_tap
from content.scope.sound_frequency_tap import sound_frequency_tap_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(60)
P = sound_frequency_tap
_HEARING = (20, 20_000)  # Hz


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _hz(text: str) -> float:
    n, unit = text.split(" ")
    return float(n) * (1000 if unit == "kHz" else 1)


def _solve(card) -> str:
    """The printed option the printed sentence needs."""
    html = card.response.question_html("7(b)")
    before, after = re.search(
        r'class="tap-words">(.*?)<span[^>]*></span>(.*?)</div>', html
    ).groups()
    options = re.findall(r'class="tap-opt"[^>]*>([^<]*)</button>', html)
    if before.startswith("Ultrasound"):
        want = _HEARING[1]  # sound above the top of hearing
    elif after.strip().startswith("up to"):
        want = _HEARING[0]
    else:
        want = _HEARING[1]
    (pick,) = [o for o in options if _hz(o) == want]
    return pick


def _marks(inst, pick):
    attempt = SolutionAttempt(steps=[SubmittedStep(value=[pick])])
    return inst.verifier.rate(attempt).marks_awarded


@pytest.mark.parametrize("seed", _SEEDS)
def test_the_frequency_matches_an_independent_solve(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    card = _card(inst.params)
    want = _solve(card)
    for o in inst.params["blanks"][0]["options"]:
        assert _marks(inst, o) == (o == want), (seed, o)
    assert f"<b>{want}</b>" in card.worked_steps[0]


def test_every_sentence_is_drawn():
    keys = {_eng().instantiate(P.id, seed=s).params["sentence"] for s in _SEEDS}
    assert keys == {"ultrasound", "top", "bottom"}


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    assert sound_frequency_tap_in_scope(_eng().instantiate(P.id, seed=seed)) == []


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {**params, "blanks": [dict(params["blanks"][0])]}
    change(params, params["blanks"][0])
    return _eng().instantiate(P.id, params=params)


def _swap_sentence(p, b):
    # the accepted frequency stays the old sentence's
    p.update(sentence="bottom" if p["sentence"] != "bottom" else "top")


@pytest.mark.parametrize(
    "change",
    [
        lambda p, b: p.update(sentence="infrasound"),
        _swap_sentence,
        lambda p, b: b.update(options=list(reversed(b["options"]))),
        lambda p, b: b.update(options=b["options"][1:]),
        lambda p, b: b.update(multi=True),
        lambda p, b: b.update(accepted=["200 kHz"]),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert sound_frequency_tap_in_scope(_broken(change)) != []
