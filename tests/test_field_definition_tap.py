"""
``field_definition_tap`` (0625 2026 May/June P42 8(a)(i)): complete the
definition of an electric or magnetic field.

The generator's answers are never trusted: the field is read off the printed
definition, and what feels it is found from what each printed thing carries,
written out here (a charge, a magnetic pole, only mass). Every pick is marked by
the engine, a mark a gap. The F1 predicate is exercised both ways. Numbers only:
the words are ours.
"""

import itertools
import re

import pytest

from content.problems.field_definition_tap import field_definition_tap
from content.scope.field_definition_tap import field_definition_tap_in_scope
from problem_instantiation_tool.choices import ChoiceSpecError
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(60)
P = field_definition_tap

# what each thing carries that a field can act on
_CARRIES = {
    "charge": {"charge"},
    "magnetic pole": {"pole"},
    "mass": {"mass"},
    "neutron": {"mass"},
    "piece of copper": {"mass"},  # copper is not magnetic
}
_ACTS_ON = {"electric": "charge", "magnetic": "pole"}


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _solve(card) -> tuple[list[list[str]], list[str]]:
    html = card.response.question_html("8(a)(i)")
    rows = re.findall(r'class="tap-row".*?</div></div>', html)
    options = [re.findall(r'class="tap-opt"[^>]*>([^<]*)</button>', r) for r in rows]
    field = re.search(r"An? (electric|magnetic) field is", html)[1]
    (feels,) = [o for o in options[0] if _ACTS_ON[field] in _CARRIES[o]]
    return options, [feels, "force"]


def _marks(inst, picks):
    attempt = SolutionAttempt(steps=[SubmittedStep(value=picks)])
    return inst.verifier.rate(attempt).marks_awarded


@pytest.mark.parametrize("seed", _SEEDS)
def test_a_mark_for_each_gap_matching_an_independent_solve(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    card = _card(inst.params)
    options, want = _solve(card)
    for picks in itertools.product(*options):
        right = sum(p == w for p, w in zip(picks, want))
        assert _marks(inst, list(picks)) == right, (seed, picks)


def test_both_fields_are_drawn():
    keys = {_eng().instantiate(P.id, seed=s).params["field"] for s in _SEEDS}
    assert keys == {"electric", "magnetic"}


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    assert field_definition_tap_in_scope(_eng().instantiate(P.id, seed=seed)) == []


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {**params, "blanks": [dict(b) for b in params["blanks"]]}
    change(params, params["blanks"])
    return _eng().instantiate(P.id, params=params)


def _swap_field(p, b):
    # what is accepted still feels the old field
    p.update(field="magnetic" if p["field"] == "electric" else "electric")


def _charge_in_a_magnetic_field(p, b):
    # a moving charge feels a magnetic field too: two right answers
    p.update(field="magnetic")
    b[0].update(
        options=["charge", "magnetic pole", "mass", "neutron"],
        accepted=["magnetic pole"],
    )


@pytest.mark.parametrize(
    "change",
    [
        lambda p, b: p.update(field="gravitational"),
        _swap_field,
        lambda p, b: b[1].update(accepted=["current"]),
        _charge_in_a_magnetic_field,
        lambda p, b: b[0].update(
            options=[*b[0]["accepted"], "proton", "mass", "neutron"]
        ),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert field_definition_tap_in_scope(_broken(change)) != []


def test_a_missing_gap_is_refused_by_the_engine():
    with pytest.raises(ChoiceSpecError):
        _broken(lambda p, b: p.update(blanks=b[:1]))
