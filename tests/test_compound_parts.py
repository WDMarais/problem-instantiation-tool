"""
Compound sub-parts own their verifier steps — step 1 of the composable-compounds
refactor (docs/composable-compounds-design.md).

Every verifier step of a compound generator carries the key of the sub-part it
grades (``"part"``), and every compound ``SubPart`` names its key. These tests hold
the tags to today's hand-declared split: over many seeds, a sub-part's tagged steps
must carry exactly its ``auto_marks``, and the flat verifier chain must run in
sub-part order (so a picked subset can later be graded as a filtered chain).
"""

import re

import pytest
from test_compound_characterization import COMPOUND_IDS

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from worksheets.generate import PROBLEMS, REGISTRY

SEEDS = range(30)


def _steps(pid: str) -> list[dict]:
    spec = PROBLEMS[pid].problem.verifier_spec
    return spec if isinstance(spec, list) else [spec]


def _cards(pid: str):
    engine = Engine(registry=InMemoryRegistry(REGISTRY))
    for seed in SEEDS:
        yield seed, PROBLEMS[pid].template(engine.instantiate(pid, seed=seed).params)


@pytest.mark.parametrize("pid", COMPOUND_IDS)
def test_every_step_names_its_part(pid):
    untagged = [i for i, s in enumerate(_steps(pid)) if not s.get("part")]
    assert not untagged, f"{pid}: verifier steps {untagged} have no part"


@pytest.mark.parametrize("pid", COMPOUND_IDS)
def test_tags_carry_the_declared_auto_marks(pid):
    steps = _steps(pid)
    for seed, card in _cards(pid):
        keys = [sp.part for sp in card.subparts]
        assert all(keys), f"{pid} seed {seed}: a sub-part has no part key: {keys}"
        assert len(set(keys)) == len(keys), f"{pid}: duplicate part keys {keys}"
        orphans = {s["part"] for s in steps} - set(keys)
        assert not orphans, f"{pid}: steps tagged with no sub-part: {orphans}"
        for sp in card.subparts:
            derived = sum(
                int(s.get("marks_possible", 1)) for s in steps if s["part"] == sp.part
            )
            assert derived == sp.auto_marks, (
                f"{pid} seed {seed} {sp.suffix} ({sp.part}): tagged steps carry "
                f"{derived} marks, the sub-part declares auto_marks {sp.auto_marks}"
            )


_SHOW_THAT = re.compile(r"\bshow that\b", re.IGNORECASE)

# A "show that" prints its result in the question, so grading that result only
# checks the student copied it. Such a part may grade a genuine intermediate the
# question does not give — listed here by (compound, part) → the allowed keys.
_SHOW_THAT_INTERMEDIATES = {("parabola_properties", "f_formula"): {"a_coeff"}}


@pytest.mark.parametrize("pid", COMPOUND_IDS)
def test_show_that_parts_grade_no_stated_result(pid):
    steps = _steps(pid)
    _, card = next(_cards(pid))
    for sp in card.subparts:
        if not _SHOW_THAT.search(sp.instruction):
            continue
        graded = {
            s.get("param_key") or s.get("value_key")
            for s in steps
            if s["part"] == sp.part
        }
        allowed = _SHOW_THAT_INTERMEDIATES.get((pid, sp.part), set())
        assert graded <= allowed, (
            f"{pid} {sp.suffix} ({sp.part}) is a show-that but grades "
            f"{graded - allowed} — the question gives that result"
        )


@pytest.mark.parametrize("pid", COMPOUND_IDS)
def test_steps_run_in_sub_part_order(pid):
    _, card = next(_cards(pid))
    keys = [sp.part for sp in card.subparts]
    order = [keys.index(s["part"]) for s in _steps(pid)]
    assert order == sorted(order), f"{pid}: step parts out of sub-part order"
