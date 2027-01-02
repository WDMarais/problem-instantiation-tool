"""
Independent-oracle tests for ``regression_line``.

The generator fits the line with the deviation formulas (Sxy/Sxx, ȳ − Bx̄) in
exact SymPy rationals. The oracle here recomputes the same quantities with
Python's stdlib ``statistics`` module — a completely separate implementation — so
agreement is a real cross-check, not the same arithmetic run twice. The
standard-deviation part is checked the same way: change every y, recompute the
standard deviation, and compare.
"""

from __future__ import annotations

import math
import random
import statistics
from fractions import Fraction

import sympy

from content.problems.regression_line import _fit, _gen, regression_line
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep


def _params(seed):
    return _gen(random.Random(seed))


def _engine():
    return Engine(registry=InMemoryRegistry({regression_line.id: regression_line}))


# --- the oracle: stdlib statistics reproduces the stored coefficients --------


def test_stdlib_regression_matches_stored_coefficients():
    for seed in range(200):
        p = _params(seed)
        slope, intercept = statistics.linear_regression(p["xs"], p["ys"])
        r = statistics.correlation(p["xs"], p["ys"])
        assert abs(float(p["gradient"]) - slope) < 1e-9, seed
        assert abs(float(p["intercept"]) - intercept) < 1e-9, seed
        assert abs(p["correlation"] - r) < 1e-4, seed  # stored rounded to 4 dp


def test_prediction_is_the_line_evaluated_at_x_pred():
    for seed in range(200):
        p = _params(seed)
        slope, intercept = statistics.linear_regression(p["xs"], p["ys"])
        assert abs(float(p["prediction"]) - (intercept + slope * p["x_pred"])) < 1e-9


def test_mean_y_matches_stdlib():
    for seed in range(200):
        p = _params(seed)
        assert abs(float(p["mean_y"]) - statistics.fmean(p["ys"])) < 1e-9, seed


_CHANGE = {
    "add": lambda y, k: y + k,
    "subtract": lambda y, k: y - k,
    "multiply": lambda y, k: y * k,
    "divide": lambda y, k: y / k,
}


def test_sd_effect_matches_the_changed_data():
    for seed in range(300):
        p = _params(seed)
        changed = [_CHANGE[p["y_shift_kind"]](y, p["y_shift_by"]) for y in p["ys"]]
        before, after = statistics.pstdev(p["ys"]), statistics.pstdev(changed)
        if math.isclose(before, after):
            want = "stay the same"
        else:
            want = "increase" if after > before else "decrease"
        assert p["sd_effect"] == want, seed
        assert min(changed) > 0, seed  # a packing time stays positive


# --- the two least-squares formulas agree (deviation vs raw-sum) -------------


def test_deviation_and_raw_sum_formulas_agree():
    # A second internal check: the raw-sum (calculator) formula equals the
    # deviation formula the generator uses — same B, symbolically.
    for seed in range(100):
        p = _params(seed)
        xs, ys, n = p["xs"], p["ys"], p["n"]
        sx, sy = sum(xs), sum(ys)
        sxy = sum(x * y for x, y in zip(xs, ys))
        sxx = sum(x * x for x in xs)
        b_raw = sympy.Rational(n * sxy - sx * sy, n * sxx - sx * sx)
        assert b_raw == p["gradient"], seed


# --- construction is well-formed --------------------------------------------


def test_data_is_non_degenerate():
    for seed in range(300):
        p = _params(seed)
        assert len(set(p["xs"])) == p["n"], seed  # distinct x
        assert len(set(p["ys"])) > 1, seed  # y varies
        assert -1 < p["correlation"] < 1, seed  # not a perfect line
        assert p["x_pred"] not in p["xs"], seed  # genuine off-grid prediction


def test_positive_association_by_construction():
    # The scenario is a positive association, so r and the gradient are positive.
    for seed in range(200):
        p = _params(seed)
        assert p["correlation"] > 0, seed
        assert float(p["gradient"]) > 0, seed


# --- distribution honesty ----------------------------------------------------


def test_coefficients_are_not_stuck():
    grads, rs, ns = set(), set(), set()
    for seed in range(300):
        p = _params(seed)
        grads.add(round(float(p["gradient"]), 1))
        rs.add(p["correlation"])
        ns.add(p["n"])
    assert len(grads) > 10  # a real spread of fitted gradients
    assert len(rs) > 50  # correlation genuinely varies
    assert ns == {7, 8, 9, 10}  # all dataset sizes appear


def test_sd_effect_takes_every_answer_and_every_change():
    ps = [_params(seed) for seed in range(100)]
    assert {p["sd_effect"] for p in ps} == {"increase", "decrease", "stay the same"}
    assert {p["y_shift_kind"] for p in ps} == set(_CHANGE)


# --- verifier round-trips ----------------------------------------------------


def _rate(inst, *answers):
    attempt = SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    return inst.verifier.rate(attempt)


def _calc_2dp(p):
    return [
        round(float(p["gradient"]), 2),
        round(float(p["intercept"]), 2),
        p["correlation"],
        round(float(p["prediction"]), 2),
        round(float(p["mean_y"]), 2),
        p["sd_effect"],
    ]


def test_two_dp_calculator_answers_score_full():
    engine = _engine()
    for seed in range(40):
        inst = engine.instantiate(regression_line.id, seed=seed)
        res = _rate(inst, *_calc_2dp(inst.params))
        assert res.marks_awarded == 6 and res.is_correct, seed


def test_wrong_correlation_loses_only_its_mark():
    engine = _engine()
    for seed in range(30):
        inst = engine.instantiate(regression_line.id, seed=seed)
        answers = _calc_2dp(inst.params)
        answers[2] -= 0.4  # r off by 0.4
        res = _rate(inst, *answers)
        assert res.marks_awarded == 5 and not res.is_correct, seed


def test_x_on_y_gradient_confusion_misses_the_gradient_mark():
    # Regressing x on y gives Sxy/Syy, not Sxy/Sxx — a different, wrong slope.
    engine = _engine()
    caught = 0
    for seed in range(60):
        inst = engine.instantiate(regression_line.id, seed=seed)
        p = inst.params
        fit = _fit(p["xs"], p["ys"])
        answers = _calc_2dp(p)
        answers[0] = float(fit["sxy"] / fit["syy"])
        res = _rate(inst, *answers)
        # the swapped gradient is far outside the 0.05 band ⇒ at most 5/6
        if res.marks_awarded < 6:
            caught += 1
    assert caught == 60


def test_sd_effect_answer_ignores_case_and_spacing():
    engine = _engine()
    for seed in range(20):
        inst = engine.instantiate(regression_line.id, seed=seed)
        answers = _calc_2dp(inst.params)
        answers[-1] = " " + answers[-1].upper().replace(" ", "  ") + " "
        assert _rate(inst, *answers).marks_awarded == 6, seed


def test_a_wrong_sd_effect_loses_only_its_mark():
    engine = _engine()
    for seed in range(20):
        inst = engine.instantiate(regression_line.id, seed=seed)
        answers = _calc_2dp(inst.params)
        answers[-1] = "increase" if answers[-1] != "increase" else "decrease"
        res = _rate(inst, *answers)
        assert res.marks_awarded == 5 and not res.is_correct, seed


# --- the compound template ----------------------------------------------------


def test_template_is_shared_stem_compound():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.statistics import template_regression_line

    p = _params(1)
    for detail in ("full", "short"):
        card = template_regression_line(p, detail=detail)
        # scatter, line, r, predict, reason, mean of y, effect on the SD
        assert len(card.subparts) == 7
        assert sum(sp.marks for sp in card.subparts) == 12
        assert sum(sp.auto_marks for sp in card.subparts) == 6
        assert card.display_math  # the data table lives on the stem
        assert not card.worked_steps  # a compound stem carries no worked steps
        assert all(sp.memo_steps for sp in card.subparts)
    assert regression_line.id in PROBLEMS


def test_sd_shift_part_names_the_change_and_ends_on_the_effect():
    from worksheets.templates.statistics import template_regression_line

    for seed in range(40):
        p = _params(seed)
        part = template_regression_line(p).subparts[-1]
        assert part.part == "sd_shift"
        assert part.instruction.startswith("Suppose every order had taken the packer")
        assert part.memo_steps[-1].endswith(rf"would {p['sd_effect']}}}"), seed


def _terminates(q: Fraction) -> bool:
    d = q.denominator
    for p in (2, 5):
        while d % p == 0:
            d //= p
    return d == 1


def test_mean_y_memo_is_exact_when_the_mean_terminates():
    # a terminating mean like 497/8 printed to 2 dp shows Python's half-to-even
    # 62.12, which reads as a rounding slip; exact, it can't be misread
    from worksheets.templates.statistics import template_regression_line

    seen = set()
    for seed in range(200):
        p = _params(seed)
        memo = next(
            sp for sp in template_regression_line(p).subparts if sp.part == "mean_y"
        ).memo_steps[-1]
        assert "." not in memo, seed  # an NSC memo prints 55{,}6
        memo = memo.replace("{,}", ".")
        mean = Fraction(sum(p["ys"]), p["n"])
        if _terminates(mean):
            assert Fraction(memo.rsplit("= ", 1)[1]) == mean, seed
        else:
            shown = Fraction(memo.rsplit(r"\approx ", 1)[1])
            assert abs(shown - mean) <= Fraction(1, 200), seed  # right to 2 dp
        seen.add(_terminates(mean))
    assert seen == {True, False}


def test_the_line_rounds_a_half_up():
    # B = 179/40 = 4.475 is 4.48 to 2 dp; Python's round(4.475, 2) gives 4.47, which
    # reads as a rounding slip. Seeds 6 and 899 hit a half in B and A.
    from worksheets.templates.statistics import _regression_values

    def half_up(q):  # positive values: floor(100q + 1/2) / 100, in exact fractions
        return math.floor(Fraction(int(q.p), int(q.q)) * 100 + Fraction(1, 2)) / 100

    for seed in (6, 899, *range(100)):
        p = _params(seed)
        v = _regression_values(p)
        assert (v.b, v.a) == (half_up(p["gradient"]), half_up(p["intercept"])), seed


def test_the_prediction_memo_works_out_the_line_it_substitutes():
    # ŷ(7) = 45.05 + 4.48(7) must equal what it prints (76.41), not the unrounded
    # line's 76.38, which reads as an arithmetic slip; both are within the band
    import re

    from worksheets.templates.statistics import template_regression_line

    for seed in range(200):
        p = _params(seed)
        (memo,) = next(
            sp for sp in template_regression_line(p).subparts if sp.part == "predict"
        ).memo_steps
        # numbers print with a decimal comma, braced for KaTeX: 45{,}05
        num = r"(-?\d+(?:\{,\}\d+)?)"
        a, sign, b, x, shown = (
            g.replace("{,}", ".")
            for g in re.fullmatch(
                rf"\\hat\{{y\}}\(\d+\) = {num} ([+-]) {num}\((\d+)\) = {num}", memo
            ).groups()
        )
        b = Fraction(b) if sign == "+" else -Fraction(b)
        assert Fraction(a) + b * int(x) == Fraction(shown), (seed, memo)
        assert abs(Fraction(shown) - Fraction(str(p["prediction"]))) < 1, seed


# --- a dataset with nowhere to predict ---------------------------------------


def test_consecutive_x_values_are_redrawn_rather_than_hanging():
    """Random(11478) first draws x values with no gap between them, so there is no
    off-grid x to predict at; the search for one used to spin forever (the live
    site's P2 at seed 1414). The dataset is redrawn instead. SIGALRM makes a
    regression fail here rather than hang the suite."""
    import signal

    def stuck(*_):
        raise TimeoutError("regression_line._gen did not return")

    signal.signal(signal.SIGALRM, stuck)
    signal.alarm(10)
    try:
        p = _params(11478)
    finally:
        signal.alarm(0)
    xs = p["xs"]
    assert max(xs) - min(xs) + 1 > len(xs)
    assert min(xs) < p["x_pred"] < max(xs) and p["x_pred"] not in xs
