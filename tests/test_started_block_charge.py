"""
Independent-oracle tests for ``started_block_charge``.

The generator builds the stay from whole blocks plus a remainder and charges
rate · (whole + 1). The oracle instead walks the stay: a block starts at the end of
the free period and every ``block`` minutes after it, up to the minute the car
leaves, and each start costs ``rate``. Agreement is a real cross-check of the
"or part thereof" rule, not the same arithmetic run twice.
"""

from __future__ import annotations

import math
import random

from content.examples.started_block_charge import _gen, started_block_charge
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.statistics import template_started_block_charge


def _params(seed):
    return _gen(random.Random(seed))


def _eng():
    return Engine(
        registry=InMemoryRegistry({started_block_charge.id: started_block_charge})
    )


def _rate(inst, answer):
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(answer)]))


# --- the oracle: walk the stay block by block ---------------------------------


def test_charge_counts_every_started_block():
    for seed in range(300):
        p = _params(seed)
        starts = range(p["free"], p["minutes"], p["block"])
        assert p["charge"] == p["rate"] * len(starts), seed


def test_stay_never_ends_on_a_block_boundary():
    # on a boundary rounding up and down agree, and the rule goes untested
    for seed in range(300):
        p = _params(seed)
        assert (p["minutes"] - p["free"]) % p["block"] != 0, seed


# --- distribution honesty ------------------------------------------------------


def test_contexts_vary():
    ps = [_params(seed) for seed in range(300)]
    assert {p["free"] for p in ps} == {30, 45, 60, 90, 120}
    assert {p["block"] for p in ps} == {10, 15, 20, 30}
    assert len({p["rate"] for p in ps}) == 7
    assert len({p["charge"] for p in ps}) > 30


# --- verifier round-trips ------------------------------------------------------


def test_right_charge_scores_full():
    for seed in range(20):
        inst = _eng().instantiate(started_block_charge.id, seed=seed)
        r = _rate(inst, inst.params["charge"])
        assert r.is_correct and r.marks_awarded == 2, seed


def test_rounding_down_scores_zero():
    for seed in range(20):
        inst = _eng().instantiate(started_block_charge.id, seed=seed)
        p = inst.params
        assert _rate(inst, p["rate"] * p["whole"]).marks_awarded == 0, seed


def test_charging_the_free_period_too_scores_zero():
    for seed in range(20):
        inst = _eng().instantiate(started_block_charge.id, seed=seed)
        p = inst.params
        wrong = p["rate"] * math.ceil(p["minutes"] / p["block"])
        assert _rate(inst, wrong).marks_awarded == 0, seed


# --- card text -----------------------------------------------------------------


def test_card_states_the_givens_and_ends_on_the_charge():
    p = _params(3)
    card = template_started_block_charge(p)
    for given in (p["free"], p["block"], p["minutes"]):
        assert f"{given} minutes" in card.instruction
    assert f"R{p['rate']} for every" in card.instruction
    assert card.worked_steps[-1].endswith(rf"\text{{R}}\,{p['charge']}")
    short = template_started_block_charge(p, detail="short")
    assert short.worked_steps == card.worked_steps[-1:]
