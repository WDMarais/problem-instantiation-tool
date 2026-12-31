"""
``power_station_tap`` (0625 2026 May/June P42 10(a)(ii)): complete how a thermal
power station makes electricity.

The generator's answers are never trusted: each printed gap is answered from
the station's chain, written out here (the heat turns water into steam; steam at
high pressure spins the turbine that turns the generator). Every pick is marked by
the engine: one mark for water and steam together, one for the turbine.
The F1 predicate is exercised both ways. Numbers only: the words are ours.
"""

import itertools
import re

import pytest

from content.problems.power_station_tap import power_station_tap
from content.scope.power_station_tap import power_station_tap_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(60)
P = power_station_tap
_CLUES = {
    "heats up": "water",
    "which becomes": "steam",
    "drives the generator": "turbine",
}


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _solve(card) -> tuple[list[list[str]], list[str]]:
    html = card.response.question_html("10(a)(ii)")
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
def test_water_with_steam_and_the_turbine_earn_a_mark_each(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    options, want = _solve(_card(inst.params))
    for picks in itertools.product(*options):
        ok = [p == w for p, w in zip(picks, want)]
        right = (ok[0] and ok[1]) + ok[2]
        assert _marks(inst, list(picks)) == right, (seed, picks)


def test_every_station_is_drawn():
    keys = {_eng().instantiate(P.id, seed=s).params["station"] for s in _SEEDS}
    assert keys == {"nuclear", "coal", "gas"}


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    assert power_station_tap_in_scope(_eng().instantiate(P.id, seed=seed)) == []


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {**params, "blanks": [dict(b) for b in params["blanks"]]}
    change(params, params["blanks"])
    return _eng().instantiate(P.id, params=params)


@pytest.mark.parametrize(
    "change",
    [
        lambda p, b: p.update(station="solar"),
        lambda p, b: p.update(blanks=list(reversed(b))),
        lambda p, b: b[0].update(accepted=["oil"]),
        lambda p, b: b[1].update(options=[*b[1]["options"], "generator"]),
        lambda p, b: b[2].update(
            options=b[2]["options"][:3], accepted=b[2]["options"][:1]
        ),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert power_station_tap_in_scope(_broken(change)) != []
