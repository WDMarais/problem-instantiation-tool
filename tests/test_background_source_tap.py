"""
``background_source_tap`` (0625 2026 May/June P42 9(c)): pick the significant
source of background radiation.

The generator's answer is never trusted: each printed option is sorted by what
it gives out, written out here (a radioactive source, cosmic rays, or only
non-ionising waves), and every pick is marked by the engine. The F1 predicate is
exercised both ways. Numbers only: the words are ours.
"""

import re

import pytest

from content.problems.background_source_tap import background_source_tap
from content.scope.background_source_tap import background_source_tap_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(100)
P = background_source_tap

# what each thing gives out
_GIVES_OUT = {
    "radon gas in the air": "alpha particles",
    "rocks and buildings": "gamma rays",
    "food and drink": "beta particles",
    "cosmic rays": "high-energy particles",
    "mobile phones": "microwaves",
    "microwave ovens": "microwaves",
    "Wi-Fi routers": "microwaves",
    "radio masts": "radio waves",
    "infrared heaters": "infrared",
    "overhead power lines": "low-frequency fields",
}
_IONISING = {"alpha particles", "beta particles", "gamma rays", "high-energy particles"}


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _marks(inst, pick):
    attempt = SolutionAttempt(steps=[SubmittedStep(value=[pick])])
    return inst.verifier.rate(attempt).marks_awarded


@pytest.mark.parametrize("seed", _SEEDS)
def test_only_the_ionising_source_earns_the_mark(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    card = _card(inst.params)
    html = card.response.question_html("9(c)")
    options = re.findall(r'class="tap-opt"[^>]*>([^<]*)</button>', html)
    (source,) = [o for o in options if _GIVES_OUT[o] in _IONISING]
    assert len(options) == 4
    for o in options:
        assert _marks(inst, o) == (o == source), (seed, o)
    assert card.worked_steps[0] == f"<b>{source}</b>"


def test_every_source_is_offered_at_some_seed():
    offered = {
        _eng().instantiate(P.id, seed=s).params["blanks"][0]["accepted"][0]
        for s in _SEEDS
    }
    assert len(offered) == 4


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    assert background_source_tap_in_scope(_eng().instantiate(P.id, seed=seed)) == []


def _distractors(b) -> list[str]:
    """The answer first, then the options it doesn't accept."""
    return [*b["accepted"], *(o for o in b["options"] if o not in b["accepted"])]


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {**params, "blanks": [dict(params["blanks"][0])]}
    change(params, params["blanks"][0])
    return _eng().instantiate(P.id, params=params)


@pytest.mark.parametrize(
    "change",
    [
        lambda p, b: b.update(
            options=["cosmic rays", "food and drink", "radio masts", "mobile phones"],
            accepted=["cosmic rays"],
        ),
        lambda p, b: b.update(
            options=[
                "mobile phones",
                "radio masts",
                "infrared heaters",
                "Wi-Fi routers",
            ],
            accepted=["mobile phones"],
        ),
        lambda p, b: b.update(options=[*_distractors(b)[:3], "X-ray machines"]),
        lambda p, b: (
            b.update(options=b["options"][:3], accepted=b["accepted"])
            if b["accepted"][0] in b["options"][:3]
            else b.update(options=b["options"][1:])
        ),
        lambda p, b: b.update(multi=True),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert background_source_tap_in_scope(_broken(change)) != []
