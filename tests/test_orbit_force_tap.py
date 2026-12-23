"""
``orbit_force_tap`` (0625 2026 May/June P42 2(a)(i)): pick the direction of the
force on something in a circular orbit.

The generator's answer is never trusted: the printed directions are tested
against the physics of a circle, numerically. Along a circular path the velocity
turns at a steady rate, and its change over a short time (the direction of the
acceleration, so of the force) points at the centre. Every pick is marked by the
engine. The F1 predicate is exercised both ways. Numbers only: the words are
ours.
"""

import math
import re

import pytest

from content.problems.orbit_force_tap import orbit_force_tap
from content.scope.orbit_force_tap import orbit_force_tap_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(100)
P = orbit_force_tap


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _marks(inst, pick):
    attempt = SolutionAttempt(steps=[SubmittedStep(value=[pick])])
    return inst.verifier.rate(attempt).marks_awarded


def _force_direction() -> str:
    """At (r, 0) moving anticlockwise, Δv over a short time, named as one of the
    four directions (outward radial, along the motion and their opposites)."""
    t, dt = 0.0, 1e-4
    v0 = (-math.sin(t), math.cos(t))
    v1 = (-math.sin(t + dt), math.cos(t + dt))
    dv = (v1[0] - v0[0], v1[1] - v0[1])
    radial, along = dv[0], dv[1]  # outward is +x, the motion is +y here
    if abs(radial) > abs(along):
        return "away from the centre" if radial > 0 else "towards the centre"
    return "in the direction" if along > 0 else "opposite to the direction"


@pytest.mark.parametrize("seed", _SEEDS)
def test_the_direction_matches_the_physics_of_a_circle(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    card = _card(inst.params)
    assert "circular orbit" in card.instruction
    html = card.response.question_html("2(a)(i)")
    options = re.findall(r'class="tap-opt"[^>]*>([^<]*)</button>', html)
    (answer,) = [o for o in options if o.startswith(_force_direction())]
    for o in options:
        assert _marks(inst, o) == (o == answer), (seed, o)
    assert card.worked_steps[0] == f"<b>{answer}</b>"


def test_every_orbit_is_drawn():
    keys = {_eng().instantiate(P.id, seed=s).params["orbit"] for s in _SEEDS}
    assert keys == {"satellite", "moon", "earth", "iss"}


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    assert orbit_force_tap_in_scope(_eng().instantiate(P.id, seed=seed)) == []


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
        lambda p, b: p.update(orbit="comet"),
        lambda p, b: b.update(accepted=["in the direction it is moving"]),
        lambda p, b: b.update(options=[*_distractors(b)[:3], "towards the Earth"]),
        lambda p, b: (
            b.update(options=b["options"][1:])
            if b["accepted"][0] in b["options"][1:]
            else b.update(options=b["options"][:3])
        ),
        lambda p, b: b.update(multi=True),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert orbit_force_tap_in_scope(_broken(change)) != []
