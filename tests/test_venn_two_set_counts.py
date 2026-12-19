"""
``venn_two_set_counts`` (Cambridge 0580 2025 Specimen P4 11). Numbers only.

The generator's answers are never trusted: the four counts the card prints are read
back from its text and the regions solved from them there. Every mark is
round-tripped through the verifier, the two-set diagram is checked to put each count
in its region, and the F1 predicate is exercised both ways.
"""

import re
from math import dist

import pytest

from content.problems.venn_two_set_counts import venn_two_set_counts
from content.scope.venn_two_set_counts import venn_two_set_counts_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from render.venn import _CENTRES2, _R2, REGION_SPOTS2, VennCountsError, venn2
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.probability import template_venn_two_set_counts

_SEEDS = range(200)


def _eng():
    return Engine(
        registry=InMemoryRegistry({venn_two_set_counts.id: venn_two_set_counts})
    )


def _card(p):
    return template_venn_two_set_counts(p, conv=CAMBRIDGE)


def _solve(p):
    """(a) and (b) recomputed from the counts the card prints, not from the draw."""
    card = _card(p)
    n, out, na, nb = (int(v) for v in re.findall(r"= (\d+)\$", card.instruction))
    union = n - out
    both = na + nb - union
    asked = card.subparts[1].instruction
    only = nb - both if "A' \\cap B)" in asked else na - both
    return union, both, only


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(venn_two_set_counts.id, seed=seed).params
        assert _solve(p) == (p["union"], p["answer_both"], p["answer_only"]), seed


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q11: n(ℰ) = 20, outside 3, n(A) = 10,
    # n(B) = 13 → n(A ∩ B) = 6, n(A′ ∩ B) = 7
    p = {
        "a_only": 4,
        "b_only": 7,
        "both": 6,
        "none": 3,
        "n_total": 20,
        "n_a": 10,
        "n_b": 13,
        "only": "b",
        "union": 17,
        "answer_both": 6,
        "answer_only": 7,
    }
    assert _solve(p) == (17, 6, 7)
    a, b = _card(p).subparts
    assert a.memo_steps[0] == r"n(A \cup B) = 20 - 3 = 17"
    assert a.memo_steps[1].startswith(r"n(A \cap B) = 10 + 13 - 17 = 6")
    assert b.memo_steps == [r"n(A' \cap B) = 13 - 6 = 7"]


def test_the_card_prints_only_the_outside_count_and_the_memo_fills_the_rest():
    p = _eng().instantiate(venn_two_set_counts.id, seed=3).params
    card = _card(p)
    assert card.graph_svg.count("<circle") == 2
    assert card.graph_svg.count("</text>") == 2 + 1  # two labels, one count
    assert f">{p['none']}</text>" in card.graph_svg
    memo = card.subparts[0].memo_svg
    assert memo.count("</text>") == 2 + 4
    for r in ("a_only", "b_only", "both", "none"):
        assert f">{p[r]}</text>" in memo


def test_the_diagram_puts_each_count_in_its_region():
    inside = {"a_only": "A", "b_only": "B", "ab": "AB", "none": ""}
    for region, spot in REGION_SPOTS2.items():
        hit = "".join(n for n, c in zip("AB", _CENTRES2) if dist(spot, c) < _R2)
        assert hit == inside[region], region
        # room for a two-digit count either side of the spot
        assert all(abs(dist(spot, c) - _R2) > 15 for c in _CENTRES2), region
    with pytest.raises(VennCountsError):
        venn2({"abc": 1})


def test_both_asks_and_empty_regions_occur():
    eng = _eng()
    onlys, empty = set(), False
    for seed in _SEEDS:
        p = eng.instantiate(venn_two_set_counts.id, seed=seed).params
        onlys.add(p["only"])
        empty |= 0 in (p["a_only"], p["b_only"], p["both"], p["none"])
    assert onlys == {"a", "b"}
    assert empty


def _rate(inst, *answers):
    steps = [SubmittedStep(str(a)) for a in answers]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


def test_marks_round_trip_through_the_verifier():
    inst = _eng().instantiate(venn_two_set_counts.id, seed=2)
    p = inst.params
    assert _rate(inst, p["union"], p["both"], p["answer_only"]).marks_awarded == 3
    # a correct overlap implies the M1 for the union (Cambridge: full marks)
    assert _rate(inst, -1, p["both"], -1).marks_awarded == 2
    # the union alone earns its M1 when the overlap goes wrong
    assert _rate(inst, p["union"], -1, -1).marks_awarded == 1
    assert _rate(inst, -1, -1, p["answer_only"]).marks_awarded == 1


def test_the_parts_split_their_marks_as_the_source_does():
    p = _eng().instantiate(venn_two_set_counts.id, seed=1).params
    a, b = _card(p).subparts
    assert (a.marks, a.auto_marks) == (2, 2)
    assert (b.marks, b.auto_marks) == (1, 1)


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(venn_two_set_counts.id, seed=seed)
        assert venn_two_set_counts_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"n_total": 200}, "does not fit"),
        ({"none": 10, "n_total": 999}, "does not fit"),
        ({"n_a": 30, "n_total": 50, "none": 0, "n_b": 20}, "A only = 30"),
        ({"only": "c"}, "names neither set"),
        ({"n_a": 2.5}, "not all integers"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(venn_two_set_counts.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in venn_two_set_counts_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[venn_two_set_counts.id].template is template_venn_two_set_counts
