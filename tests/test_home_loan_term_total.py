"""
Finance — ``home_loan_term_total`` (the shared-stem compound, NSC P1 finance: a
house bought with a deposit and a home loan).

The generator's answers are never trusted: from each instance's presented price,
deposit, rate and instalment, the loan is run month by month — interest added,
the instalment taken off — until it is cleared, and the count must sit within
the solved term; the total paid is the instalments of the first Y years counted
out plus the deposit. All five marks are round-tripped through the verifier, and
the F1 predicate is exercised both ways.
"""

import types

from content.problems.home_loan_term_total import home_loan_term_total
from content.scope.home_loan_term_total import home_loan_term_total_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = ["loan", "months", "years", "paid", "total"]
_SEEDS = range(200)


def _eng():
    return Engine(
        registry=InMemoryRegistry({home_loan_term_total.id: home_loan_term_total})
    )


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    if overrides:
        vals.update(overrides)
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def _run(p) -> dict:
    """The loan month by month: the instalments it takes, the last one partial,
    and what is paid in by the end of year Y."""
    balance, i = p["price"] - p["deposit"], p["rate"] / 1200
    count, paid = 0, 0
    while balance > 1e-6:
        balance *= 1 + i
        payment = min(p["payment"], balance)
        balance -= payment
        count += 1
        if count <= 12 * p["years_on"]:
            paid += payment
    return {"count": count, "paid": paid, "total": paid + p["deposit"]}


def test_every_answer_matches_a_month_by_month_run_of_the_loan():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(home_loan_term_total.id, seed=seed).params
        got = _run(p)
        assert p["loan"] == p["price"] - p["deposit"], seed
        # the solved term is a part month short of the instalments counted out
        assert got["count"] - 1 < p["months"] < got["count"], seed
        assert abs(p["years"] - p["months"] / 12) < 1e-9, seed
        assert (p["paid"], p["total"]) == (got["paid"], got["total"]), seed


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P1 Q6.2.2: R1 100 000 less R120 000, R11 000 a month at
    # 11,5%: 201,59 months, 16,80 years; by 16 years R2 232 000 (numbers only)
    p = {
        "price": 1_100_000,
        "deposit": 120_000,
        "rate": 11.5,
        "payment": 11_000,
        "years_on": 16,
    }
    assert _run(p) == {"count": 202, "paid": 2_112_000, "total": 2_232_000}
    from content.problems.home_loan_term_total import months_to_clear

    months = months_to_clear(980_000, 11_000, 11.5)
    assert (round(months, 2), round(months / 12, 2)) == (201.59, 16.80)


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(home_loan_term_total.id, seed=s).params for s in _SEEDS]
    assert len({p["total"] for p in ps}) > 180
    assert len({p["payment"] for p in ps}) > 30
    assert len({int(p["years"]) for p in ps}) > 12
    # Y is the last whole year (as the source's) or one or two before it
    assert {int(p["years"]) - p["years_on"] for p in ps} == {0, 1, 2}


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(home_loan_term_total.id, seed=seed))
        assert r.marks_awarded == 5 == r.marks_possible, seed
    inst = eng.instantiate(home_loan_term_total.id, seed=3)
    p = inst.params
    # the classic slips: the price taken as the loan, the deposit left out
    assert _rate(inst, {"loan": p["price"]}).marks_awarded == 4
    assert _rate(inst, {"total": p["paid"]}).marks_awarded == 4
    # a calculator's two decimal places are right
    assert _rate(inst, {"years": round(p["years"], 2)}).marks_awarded == 5
    # whole rands from exact working: R1 out is wrong, however large the total
    for key in ("loan", "paid", "total"):
        assert _rate(inst, {key: p[key] + 1}).marks_awarded == 4, key


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(home_loan_term_total.id, seed=seed)
        assert home_loan_term_total_in_scope(inst) == [], seed


def _source(**changes):
    p = {
        "price": 1_100_000,
        "deposit": 120_000,
        "rate": 11.5,
        "payment": 11_000,
        "years_on": 16,
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_accepts_the_source_construction():
    assert home_loan_term_total_in_scope(_source()) == []


def test_predicate_rejects_a_deposit_that_leaves_no_loan():
    (why,) = home_loan_term_total_in_scope(_source(deposit=1_100_000))
    assert "no loan" in why


def test_predicate_rejects_an_instalment_below_the_interest():
    # R980 000 at 11,5%/12 is R9 391,67 of interest in the first month
    (why,) = home_loan_term_total_in_scope(_source(payment=9_000))
    assert "never clears" in why


def test_predicate_rejects_a_year_past_the_term():
    (why,) = home_loan_term_total_in_scope(_source(years_on=17))
    assert "within the" in why


# --- template + registration ------------------------------------------------


def test_template_builds_two_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.finance import template_home_loan_term_total

    p = _eng().instantiate(home_loan_term_total.id, seed=2).params
    for detail in ("full", "short"):
        card = template_home_loan_term_total(p, detail=detail)
        assert [sp.marks for sp in card.subparts] == [5, 3]
        assert [sp.auto_marks for sp in card.subparts] == [3, 2]
        assert all(sp.memo_steps for sp in card.subparts)
        assert not any("$" in step for sp in card.subparts for step in sp.memo_steps)
    card = template_home_loan_term_total(p)
    assert f"{p['years_on']} years" in card.subparts[1].instruction
    assert PROBLEMS[home_loan_term_total.id].template is template_home_loan_term_total


def test_the_paper_slot_takes_a_and_b():
    from worksheets.paper import PAPERS, build_paper

    rendered = build_paper(PAPERS["2026_mj_p1"], seed=4)
    rows = [rs for rs in rendered if rs.slot.number.startswith("6.2.2")]
    assert [rs.slot.number for rs in rows] == ["6.2.2", "6.2.2(a)", "6.2.2(b)"]
    assert [rs.slot.marks for rs in rows[1:]] == [5, 3]
    assert not any(rs.warnings or rs.mark_warning for rs in rows)


def test_a_lettered_part_can_be_picked_with_its_stem():
    from worksheets.paper import PAPERS, build_paper, part_number, select_parts

    assert part_number("6.2.2", "(a)") == "6.2.2(a)"
    assert part_number("4", "1") == "4.1"
    rendered = build_paper(PAPERS["2026_mj_p1"], seed=4)
    kept = select_parts(rendered, ["6.2.2(b)"])
    assert [rs.slot.number for rs in kept] == ["6.2.2", "6.2.2(b)"]
