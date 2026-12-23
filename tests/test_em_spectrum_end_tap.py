"""
``em_spectrum_end_tap`` (0625 2026 May/June P42 6(c)): name the region at one
end of the electromagnetic spectrum.

The generator's answer is never trusted: the end is read off the printed
question and the region is found from the regions' wavelengths, written out here
in metres (f = c / λ). Every pick is marked by the engine. The F1 predicate is
exercised both ways. Numbers only: the words are ours.
"""

import re

import pytest

from content.problems.em_spectrum_end_tap import em_spectrum_end_tap
from content.scope.em_spectrum_end_tap import em_spectrum_end_tap_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(100)
P = em_spectrum_end_tap

# a typical wavelength for each region, in metres
_WAVELENGTH = {
    "radio waves": 100.0,
    "microwaves": 0.01,
    "infrared": 1e-5,
    "visible light": 5e-7,
    "ultraviolet": 1e-8,
    "X-rays": 1e-10,
    "gamma rays": 1e-12,
}


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _solve(card) -> str:
    """The printed region at the printed end: f = c / λ, so the lowest frequency
    is the longest wavelength."""
    m = re.search(
        r"has the (lowest|highest|longest|shortest) (\w+)\?$", card.instruction
    )
    assert m, card.instruction
    most, what = m[1], m[2]
    longest = (what == "wavelength") == (most in ("longest", "highest"))
    html = card.response.question_html("6(c)")
    options = re.findall(r'class="tap-opt"[^>]*>([^<]*)</button>', html)
    assert sorted(options) == sorted(_WAVELENGTH)
    return (max if longest else min)(options, key=_WAVELENGTH.__getitem__)


def _marks(inst, pick):
    attempt = SolutionAttempt(steps=[SubmittedStep(value=[pick])])
    return inst.verifier.rate(attempt).marks_awarded


@pytest.mark.parametrize("seed", _SEEDS)
def test_the_region_matches_an_independent_solve(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    card = _card(inst.params)
    want = _solve(card)
    for region in _WAVELENGTH:
        assert _marks(inst, region) == (region == want), (seed, region)
    assert card.worked_steps[0] == f"<b>{want}</b>"


def test_every_end_is_drawn_and_the_options_are_shuffled():
    params = [_eng().instantiate(P.id, seed=s).params for s in _SEEDS]
    assert {p["end"] for p in params} == {"low_f", "high_f", "long_l", "short_l"}
    assert len({tuple(p["blanks"][0]["options"]) for p in params}) > 50


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    assert em_spectrum_end_tap_in_scope(_eng().instantiate(P.id, seed=seed)) == []


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {**params, "blanks": [dict(params["blanks"][0])]}
    change(params, params["blanks"][0])
    return _eng().instantiate(P.id, params=params)


def _flip_end(p, b):
    # the accepted region stays at the old end
    flip = {"low_f": "high_f", "high_f": "low_f", "long_l": "short_l"}
    p.update(end=flip.get(p["end"], "long_l"))


@pytest.mark.parametrize(
    "change",
    [
        lambda p, b: p.update(end="middle"),
        _flip_end,
        lambda p, b: b.update(options=b["options"][1:], accepted=[b["options"][1]]),
        lambda p, b: b.update(accepted=b["options"][:2]),
        lambda p, b: b.update(multi=True),
        lambda p, b: p.update(blanks=[b, b]),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert em_spectrum_end_tap_in_scope(_broken(change)) != []
