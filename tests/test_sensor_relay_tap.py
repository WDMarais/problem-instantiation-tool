"""
``sensor_relay_tap`` (0625 2026 May/June P42 8(b)(ii)): complete why a sensor and
a relay switch a lamp on.

The generator's answers are never trusted: the chain is worked numerically from
the printed circuit, a 6 V battery, a 100 Ω coil and the sensor's resistance
before and after the printed change (an NTC thermistor 2 kΩ cold, 500 Ω warm;
an LDR 10 kΩ dim, 1 kΩ bright). The coil's field goes with its current, I = V / R.
Every pick is marked by the engine, a mark a gap. The F1 predicate is exercised
both ways. Numbers only: the words are ours.
"""

import itertools
import re

import pytest

from content.problems.sensor_relay_tap import sensor_relay_tap
from content.scope.sensor_relay_tap import sensor_relay_tap_in_scope
from problem_instantiation_tool.choices import ChoiceSpecError
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(60)
P = sensor_relay_tap
_V, _COIL = 6.0, 100.0
# the sensor → its resistance before and after the printed change, in ohms
_BEFORE_AFTER = {"thermistor": (2000.0, 500.0), "LDR": (10_000.0, 1000.0)}


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _solve(card) -> tuple[list[list[str]], list[str]]:
    html = card.response.question_html("8(b)(ii)")
    rows = re.findall(r'class="tap-row".*?</div></div>', html)
    options = [re.findall(r'class="tap-opt"[^>]*>([^<]*)</button>', r) for r in rows]
    sensor = re.search(r"The resistance of the (\w+)", html)[1]
    before, after = _BEFORE_AFTER[sensor]
    i0, i1 = _V / (before + _COIL), _V / (after + _COIL)
    resistance = "decreases" if after < before else "increases"
    field = "stronger" if i1 > i0 else "weaker"
    # a stronger coil pulls the relay's switch closed, completing the lamp's circuit
    return options, [resistance, field, "switch"]


def _marks(inst, picks):
    attempt = SolutionAttempt(steps=[SubmittedStep(value=picks)])
    return inst.verifier.rate(attempt).marks_awarded


@pytest.mark.parametrize("seed", _SEEDS)
def test_a_mark_for_each_gap_matching_an_independent_solve(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    card = _card(inst.params)
    assert "the lamp comes on" in card.instruction
    options, want = _solve(card)
    for picks in itertools.product(*options):
        right = sum(p == w for p, w in zip(picks, want))
        assert _marks(inst, list(picks)) == right, (seed, picks)


def test_both_sensors_are_drawn():
    keys = {_eng().instantiate(P.id, seed=s).params["sensor"] for s in _SEEDS}
    assert keys == {"thermistor", "ldr"}


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    assert sensor_relay_tap_in_scope(_eng().instantiate(P.id, seed=seed)) == []


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {**params, "blanks": [dict(b) for b in params["blanks"]]}
    change(params, params["blanks"])
    return _eng().instantiate(P.id, params=params)


@pytest.mark.parametrize(
    "change",
    [
        lambda p, b: p.update(sensor="diode"),
        lambda p, b: b[0].update(accepted=["increases"]),
        lambda p, b: b[1].update(accepted=["weaker"]),
        lambda p, b: b[2].update(options=[*b[2]["options"], "coil"]),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert sensor_relay_tap_in_scope(_broken(change)) != []


def test_a_missing_gap_is_refused_by_the_engine():
    with pytest.raises(ChoiceSpecError):
        _broken(lambda p, b: p.update(blanks=b[1:]))
