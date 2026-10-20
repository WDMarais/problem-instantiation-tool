"""
Corpus-anchor sweep — the machine-checked half of "calibrated against real DBE
papers".

Every ``Problem`` that carries a ``corpus_anchor`` is checked here for:
  - citation hygiene (paper + question present),
  - mark consistency — the verifier may grade no more than the anchor's
    headline mark (the rest of it is marked by hand), and
  - memo reproduction — where the anchor records the exam's given ``inputs`` and
    published ``memo_value``, our formula, re-derived independently below, must
    still land on that number.

Anchors store only facts and a citation (never the question's wording); the
past-paper item is a sanity check on our independent engine, not a source
(project corpus-provenance rule).
"""

import math

import pytest

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from worksheets.generate import PROBLEMS, REGISTRY

# Every anchored problem in the registry. Derived, not hand-kept: a hand list
# fell 34 anchors behind the registry before anyone noticed.
ANCHORED = sorted(
    (e.problem for e in PROBLEMS.values() if e.problem.corpus_anchor is not None),
    key=lambda p: p.id,
)


def _paper_only_parts(problem) -> set[str]:
    """A compound's paper-only parts: another paper's marking of a part already
    on the card, so no one paper asks both."""
    params = Engine(registry=InMemoryRegistry(REGISTRY)).instantiate(problem.id).params
    return {sp.part for sp in PROBLEMS[problem.id].template(params).paper_parts}


def _verifier_marks(problem) -> int:
    spec = problem.verifier_spec
    specs = spec if isinstance(spec, list) else [spec]
    skip = _paper_only_parts(problem) if any("part" in s for s in specs) else set()
    return sum(s.get("marks_possible", 1) for s in specs if s.get("part") not in skip)


# Independent re-derivations of each anchor's memo figure, keyed by problem id.
# Duplicating the formula here is deliberate: it is the golden check — if the
# generator's arithmetic and this re-derivation ever disagree with the real
# memo, the anchor fails. Each reads only the anchor's ``inputs`` (the exam's
# given numbers); the rounding/floor/ceil convention the memo applies lives here
# in the re-derivation, since ``inputs`` can hold numbers only.


def _rc_compound_amount(d):
    i = d["rate"] / (100 * d["compounding"])
    return d["principal"] * (1 + i) ** (d["compounding"] * d["years"])


def _rc_compound_rate(d):
    growth = d["amount"] / d["principal"]
    return 100 * d["compounding"] * (growth ** (1 / d["periods"]) - 1)


def _rc_appreciation(d):
    return d["price"] * (1 + d["rate"] / 100) ** d["years"]


def _rc_fv_amount_due(d):
    i = d["rate"] / (100 * d["compounding"])
    ordinary = d["deposit"] * ((1 + i) ** (d["compounding"] * d["years"]) - 1) / i
    return ordinary * (1 + i)  # due: deposits at the start of each period


def _rc_fv_deposit(d):
    i = d["rate"] / (100 * d["compounding"])
    return d["target_amount"] / (((1 + i) ** d["periods"] - 1) / i)


def _rc_pv_n_withdrawals(d):
    i = d["rate"] / (100 * d["compounding"])
    solved = -math.log(1 - d["present_value"] * i / d["payment"]) / math.log(1 + i)
    return math.floor(solved)  # withdrawal fund: whole withdrawals only


def _rc_pv_total_interest(d):
    return d["instalment"] * d["periods"] - d["loan_amount"]


def _rc_lump_plus_annuity(d):
    i = d["rate"] / 1200  # monthly
    lump = d["principal"] * (1 + i) ** (12 * d["lump_years"])
    stream = d["deposit"] * ((1 + i) ** (12 * d["deposit_years"]) - 1) / i
    return lump + stream


def _rc_depreciation_rate(d):
    return 100 * (1 - d["book_value"] / d["book_price"]) / d["years"]


def _rc_depreciation_to_zero(d):
    return math.ceil(1 / (d["rate"] / 100))


_RECOMPUTE = {
    "finance_nominal_to_effective": lambda i: (
        ((1 + (i["nominal_rate"] / 100) / i["compounding"]) ** i["compounding"] - 1)
        * 100
    ),
    "finance_effective_rate": lambda i: (
        ((1 + (i["nominal_rate"] / 100) / i["compounding"]) ** i["compounding"] - 1)
        * 100
    ),
    "finance_lump_plus_annuity": _rc_lump_plus_annuity,
    "finance_compound_periodic_amount": _rc_compound_amount,
    "finance_compound_periodic_rate": _rc_compound_rate,
    "finance_appreciation": _rc_appreciation,
    "finance_fv_annuity_amount": _rc_fv_amount_due,
    "finance_fv_annuity_deposit": _rc_fv_deposit,
    "finance_pv_annuity_n": _rc_pv_n_withdrawals,
    "finance_pv_annuity_total_interest": _rc_pv_total_interest,
    "finance_depreciation_rate": _rc_depreciation_rate,
    "finance_depreciation_to_zero": _rc_depreciation_to_zero,
    "finance_depreciation_rate_ratio": lambda d: (
        100 * (1 - d["remaining_num"] / d["remaining_den"]) / d["years"]
    ),
}


def test_every_anchored_problem_actually_has_an_anchor():
    for prob in ANCHORED:
        assert prob.corpus_anchor is not None, prob.id


@pytest.mark.parametrize("prob", ANCHORED, ids=lambda p: p.id)
def test_citation_is_present(prob):
    anchor = prob.corpus_anchor
    assert anchor.paper.strip(), prob.id
    assert anchor.question.strip(), prob.id


@pytest.mark.parametrize("prob", ANCHORED, ids=lambda p: p.id)
def test_the_verifier_grades_no_more_than_the_paper_prints(prob):
    anchor = prob.corpus_anchor
    if anchor.marks is None:
        pytest.skip(f"{prob.id} anchor records no mark")
    assert _verifier_marks(prob) <= anchor.marks, (
        f"{prob.id}: verifier grades {_verifier_marks(prob)} but the paper "
        f"prints {anchor.marks}"
    )


@pytest.mark.parametrize("prob", ANCHORED, ids=lambda p: p.id)
def test_memo_value_is_reproduced_from_inputs(prob):
    anchor = prob.corpus_anchor
    if anchor.memo_value is None:
        pytest.skip(f"{prob.id} anchor records no verified memo value yet")
    assert anchor.inputs is not None, (
        f"{prob.id}: memo_value set but no inputs to reproduce it from"
    )
    recompute = _RECOMPUTE.get(prob.id)
    assert recompute is not None, (
        f"{prob.id}: memo_value set but no independent re-derivation registered"
    )
    assert round(recompute(anchor.inputs), 2) == anchor.memo_value, prob.id
