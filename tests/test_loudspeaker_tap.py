"""
``loudspeaker_tap`` (0625 2026 May/June P42 7(a)(i)): complete how a loudspeaker
makes sound.

The generator's answers are never trusted: each printed gap is answered from
the loudspeaker's chain, written out here by what each sentence is about (what
flows in the coil, whose field it pushes against, what carries sound to the
ear). Every pick is marked by the engine, a mark a gap. The F1 predicate is
exercised both ways. Numbers only: the words are ours.
"""

import itertools
import re

import pytest

from content.problems.loudspeaker_tap import loudspeaker_tap
from content.scope.loudspeaker_tap import loudspeaker_tap_in_scope
from problem_instantiation_tool.choices import ChoiceSpecError
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(40)
P = loudspeaker_tap

# a clue in each printed sentence → the word its gap needs
_CLUES = {"in the coil": "current", "field of the": "magnet", "cone makes the": "air"}


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _solve(card) -> tuple[list[list[str]], list[str]]:
    html = card.response.question_html("7(a)(i)")
    rows = re.findall(r'class="tap-row".*?</div></div>', html)
    options = [re.findall(r'class="tap-opt"[^>]*>([^<]*)</button>', r) for r in rows]
    want = []
    for row in rows:
        (word,) = [w for clue, w in _CLUES.items() if clue in row]
        want.append(word)
    return options, want


def _marks(inst, picks):
    attempt = SolutionAttempt(steps=[SubmittedStep(value=picks)])
    return inst.verifier.rate(attempt).marks_awarded


@pytest.mark.parametrize("seed", _SEEDS)
def test_a_mark_for_each_gap_matching_an_independent_solve(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    options, want = _solve(_card(inst.params))
    assert len(want) == 3
    for picks in itertools.product(*options):
        right = sum(p == w for p, w in zip(picks, want))
        assert _marks(inst, list(picks)) == right, (seed, picks)


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    assert loudspeaker_tap_in_scope(_eng().instantiate(P.id, seed=seed)) == []


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {**params, "blanks": [dict(b) for b in params["blanks"]]}
    change(params, params["blanks"])
    return _eng().instantiate(P.id, params=params)


@pytest.mark.parametrize(
    "change",
    [
        lambda p, b: p.update(blanks=list(reversed(b))),
        lambda p, b: b[0].update(accepted=["charge"]),
        lambda p, b: (
            b[2].update(options=b[2]["options"][:3], accepted=b[2]["accepted"])
            if b[2]["accepted"][0] in b[2]["options"][:3]
            else b[2].update(options=b[2]["options"][1:])
        ),
        lambda p, b: b[1].update(multi=True),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert loudspeaker_tap_in_scope(_broken(change)) != []


def test_a_missing_gap_is_refused_by_the_engine():
    with pytest.raises(ChoiceSpecError):
        _broken(lambda p, b: p.update(blanks=b[:2]))
