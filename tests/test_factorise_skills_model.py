"""
``factorise_sign_case`` and ``factorise_enumerate`` on the problem model.

mn, m + n and the sign case are read back from what each card prints; the answers
are held to a search over every pair of whole numbers that fits them. Numbers only.
"""

from __future__ import annotations

import re
from functools import cache

import pytest

from content.problems import factorise_skills as fs
from content.steps import factorising as fz
from problem_instantiation_tool.model import check, replay, same
from worksheets.model_check import checked
from worksheets.templates.algebra import (
    template_factorise_enumerate,
    template_factorise_sign_case,
)
from worksheets.variants import variant

_SEEDS = range(1, 301)
_FAMILIES = {
    "factorise_sign_case": (template_factorise_sign_case, fs.sign_case_model),
    "factorise_enumerate": (template_factorise_enumerate, fs.enumerate_model),
}


@cache
def _drawn(pid: str, seed: int):
    """(the card, mn and m + n as printed, the model)."""
    template, model = _FAMILIES[pid]
    params = variant(pid, seed).params
    card = template(params)
    mn, total = map(int, re.findall(r"= (-?\d+)", card.display_math))
    return card, mn, total, model(params)


def _fits(mn: int, total: int) -> set[tuple[int, int]]:
    """Every m ≤ n in whole numbers with product mn and sum ``total``."""
    bound = abs(mn)
    return {
        (m, total - m)
        for m in range(-bound, bound + 1)
        if m <= total - m and m * (total - m) == mn
    }


def _case(m: int, n: int) -> str:
    if m > 0 and n > 0:
        return "both positive"
    return "both negative" if m < 0 and n < 0 else "opposite signs"


@pytest.mark.parametrize("pid", _FAMILIES)
def test_the_givens_are_what_the_card_prints(pid):
    for seed in _SEEDS:
        card, mn, total, m = _drawn(pid, seed)
        want = {"mn": mn, "m_plus_n": total}
        if pid == "factorise_enumerate":
            want["signs"] = re.search(r"sign case: (.+):", card.instruction)[1]
        assert m.givens == want, seed


@pytest.mark.parametrize("pid", _FAMILIES)
def test_replaying_the_ops_gives_every_stored_result(pid):
    for seed in _SEEDS:
        m = _drawn(pid, seed)[3]
        got = replay(m, fs.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_the_sign_case_is_the_one_the_fitting_pair_has():
    seen = set()
    for seed in _SEEDS:
        card, mn, total, m = _drawn("factorise_sign_case", seed)
        ((a, b),) = _fits(mn, total)
        got = m.results()
        assert got["case"] == _case(a, b), seed
        assert got["signs"] == ("same sign" if a * b > 0 else "opposite signs"), seed
        assert got["case"] in card.instruction, seed  # one of the printed choices
        seen.add(got["case"])
    assert seen == {"both positive", "both negative", "opposite signs"}


def test_the_pair_found_is_the_only_one_that_fits_and_has_the_printed_signs():
    for seed in _SEEDS:
        _, mn, total, m = _drawn("factorise_enumerate", seed)
        ((a, b),) = _fits(mn, total)
        assert m.answers()["pair"] == {a, b}, seed
        assert m.givens["signs"] == _case(a, b), seed


def test_the_listed_pairs_are_every_pair_with_the_product():
    for seed in _SEEDS:
        _, mn, _, m = _drawn("factorise_enumerate", seed)
        n = abs(mn)
        want = {frozenset({p, n // p}) for p in range(1, n + 1) if n % p == 0}
        assert m.results()["pairs"] == want, seed


def test_the_wrong_sign_rule_is_followed_through_to_the_case():
    # mn < 0 read as "same sign", then the sum's sign taken for both
    _, _, total, m = next(
        d
        for s in _SEEDS
        if (d := _drawn("factorise_sign_case", s))[1] < 0 and d[2] != 0
    )
    typed = {
        "signs": "same sign",
        "case": "both positive" if total > 0 else "both negative",
    }
    assert {v.name: v.status for v in check(m, fs.OPS, typed)} == {
        "signs": "wrong",
        "case": "follow_through",
    }


def test_typed_answers_are_read_and_correct():
    # through /api/check's reader: labels in any case, each pair "a ; b"
    m = _drawn("factorise_sign_case", 1)[3].results()
    got = checked("factorise_sign_case", 1, {k: v.upper() for k, v in m.items()})
    assert [v["status"] for v in got["verdicts"]] == ["correct"] * 2

    m = _drawn("factorise_enumerate", 1)[3].results()
    typed = {
        "pairs": [" ; ".join(map(str, sorted(p, reverse=True))) for p in m["pairs"]],
        "pair": " ; ".join(map(str, m["pair"])),
    }
    got = checked("factorise_enumerate", 1, typed)
    assert [v["status"] for v in got["verdicts"]] == ["correct"] * 2


def test_a_square_product_lists_its_root_as_a_pair():
    assert fz.factor_pairs(-9) == {frozenset({1, 9}), frozenset({3})}


@pytest.mark.parametrize(
    "op, args, error",
    [
        (fz.factor_pairs, (0,), fz.NoWholePairError),
        (fz.signs_of_product, (0,), fz.NoSignCaseError),
        (fz.sign_case, ("same sign", 0), fz.NoSignCaseError),
        (fz.sign_case, ("both", 5), fz.NoSignCaseError),
    ],
)
def test_an_op_with_no_answer_is_loud(op, args, error):
    with pytest.raises(error):
        op(*args)
