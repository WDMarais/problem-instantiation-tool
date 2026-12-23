"""
``isotope_nuclei_tap`` (0625 2026 May/June P42 9(a)(i)): complete what the nuclei
of two isotopes share and what differs.

The generator's answers are never trusted: each printed row is read for "same"
or "different" and answered from two isotopes written out here, carbon-12 and
carbon-14 (6 protons each; 6 and 8 neutrons). The one mark needs both, as the
engine marks it. The F1 predicate is exercised both ways. Numbers only: the
words are ours.
"""

import itertools
import re

import pytest

from content.problems.isotope_nuclei_tap import isotope_nuclei_tap
from content.scope.isotope_nuclei_tap import isotope_nuclei_tap_in_scope
from problem_instantiation_tool.choices import ChoiceSpecError
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(60)
P = isotope_nuclei_tap
# carbon-12 and carbon-14: (protons, neutrons)
_C12, _C14 = {"protons": 6, "neutrons": 6}, {"protons": 6, "neutrons": 8}


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _solve(card) -> list[str]:
    """Each row's particle: the one the two carbon isotopes share, or differ in."""
    html = card.response.question_html("9(a)(i)")
    picks = []
    for words in re.findall(r'class="tap-words">(.*?)</div>', html):
        same = "the same number of" in words
        (pick,) = [k for k in _C12 if (_C12[k] == _C14[k]) == same]
        picks.append(pick)
    return picks


def _marks(inst, picks):
    attempt = SolutionAttempt(steps=[SubmittedStep(value=picks)])
    return inst.verifier.rate(attempt).marks_awarded


@pytest.mark.parametrize("seed", _SEEDS)
def test_the_mark_needs_both_particles_right(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    card = _card(inst.params)
    want = _solve(card)
    for picks in itertools.product(["protons", "neutrons", "electrons"], repeat=2):
        assert _marks(inst, list(picks)) == (list(picks) == want), (seed, picks)
    for line, particle in zip(card.worked_steps, want):
        assert f"<b>{particle}</b>" in line


def test_both_orders_are_drawn():
    keys = {_eng().instantiate(P.id, seed=s).params["order"] for s in _SEEDS}
    assert keys == {"same_first", "different_first"}


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    assert isotope_nuclei_tap_in_scope(_eng().instantiate(P.id, seed=seed)) == []


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {**params, "blanks": [dict(b) for b in params["blanks"]]}
    change(params, params["blanks"])
    return _eng().instantiate(P.id, params=params)


def _flip_order(p, b):
    # the accepted particles stay in the old order
    p.update(order="same_first" if p["order"] != "same_first" else "different_first")


@pytest.mark.parametrize(
    "change",
    [
        lambda p, b: p.update(order="mixed"),
        _flip_order,
        lambda p, b: b[0].update(options=[*b[0]["options"], "nucleons"]),
        lambda p, b: b[1].update(accepted=["electrons"]),
        lambda p, b: b[0].update(multi=True),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert isotope_nuclei_tap_in_scope(_broken(change)) != []


def test_a_missing_gap_is_refused_by_the_engine():
    with pytest.raises(ChoiceSpecError):
        _broken(lambda p, b: p.update(blanks=b[:1]))
