"""The ``quantity`` verifier kind and its units (problem_instantiation_tool.
quantities): a number with a unit picked from a list, right in any unit that
measures the same thing, the rounding judged in the unit picked. The conversions are
checked against factors written out here. Numbers only."""

from __future__ import annotations

from fractions import Fraction

import pytest

from problem_instantiation_tool.exceptions import (
    AttemptValidationError,
    RoundingRuleError,
)
from problem_instantiation_tool.quantities import (
    UNITS,
    QuantitySpecError,
    UnknownUnitError,
    ratio,
)
from problem_instantiation_tool.schemas import (
    MistakeType,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain

_SPEC = {
    "kind": "quantity",
    "accept": "rounds_to",
    "marks_possible": 2,
    "figures_marks": 1,
    "param_key": "p",
    "unit": "Pa",
    "units": ("Pa", "kPa", "N/m²", "N/cm²", "N", "N/cm"),
    "sf": 2,
}
_P = Fraction(530 * 10_000, 380)  # 13 947.4 Pa: 1.39 N/cm²


def _rate(number, unit, p=_P, **spec):
    chain = build_verifier_chain([{**_SPEC, **spec}], {"p": p})
    step = SubmittedStep(value={"number": number, "unit": unit})
    rating = chain.rate(SolutionAttempt(steps=[step]))
    return rating.marks_awarded, rating.steps[0].mistake_type


def test_a_unit_is_worth_its_factor_in_pascals():
    want = {"Pa": 1, "kPa": 1000, "N/m²": 1, "N/cm²": 10_000, "N": None, "N/cm": None}
    assert {u: ratio(u, "Pa") for u in want} == want
    want = {"m": 1, "cm": Fraction(1, 100), "mm": Fraction(1, 1000)}
    assert {u: ratio(u, "m") for u in UNITS if ratio(u, "m") is not None} == want
    assert ratio("Hz", "s") is None and ratio("m/s", "m") is None
    assert ratio("Pa", "N/cm²") == Fraction(1, 10_000)
    with pytest.raises(UnknownUnitError):
        ratio("psi", "Pa")


@pytest.mark.parametrize(
    ("number", "unit"),
    [
        ("1.4", "N/cm²"),  # the mark scheme's three
        ("14000", "Pa"),
        ("1.4e4", "N/m²"),
        ("14", "kPa"),
        ("13947", "Pa"),  # more figures, that round to it
        ("1.39", "N/cm²"),
        ("1.35", "N/cm²"),
        (1.4, "N/cm²"),
    ],
)
def test_the_right_number_in_any_unit_of_pressure_earns_both(number, unit):
    assert _rate(number, unit) == (2, MistakeType.correct)


@pytest.mark.parametrize(
    ("number", "unit"),
    [
        ("1.4", "Pa"),  # the number of another unit
        ("14000", "N/cm²"),
        ("1.4", None),  # no unit
        ("1.4", "N"),  # not a pressure
        ("1.4", "N/cm"),
        ("140", "Pa"),  # the area out by a power of ten
    ],
)
def test_the_right_figures_alone_earn_the_method_mark(number, unit):
    assert _rate(number, unit) == (1, MistakeType.semantic_error)


@pytest.mark.parametrize(
    ("number", "unit"),
    [("1.3", "N/cm²"), ("1.45", "N/cm²"), (None, "Pa"), ("abc", "Pa"), ("0", "Pa")],
)
def test_a_wrong_number_earns_nothing_whatever_its_unit(number, unit):
    assert _rate(number, unit) == (0, MistakeType.computation_error)


def test_figures_that_round_across_a_power_of_ten_still_count():
    # 9.97 N/cm² is 10 to 2 sf: 9.96 rounds to it and 9.94 doesn't
    p = Fraction(99_700)
    assert _rate("10", "N/cm²", p)[0] == 2
    assert _rate("9.96", "N/cm²", p)[0] == 2
    assert _rate("99.6", "N/cm²", p)[0] == 1
    assert _rate("9.4", "N/cm²", p)[0] == 0


@pytest.mark.parametrize("value", ["1.4", {"number": "1.4"}, None])
def test_an_answer_that_is_not_a_number_and_a_unit_is_refused(value):
    chain = build_verifier_chain([_SPEC], {"p": _P})
    with pytest.raises(AttemptValidationError):
        chain.rate(SolutionAttempt(steps=[SubmittedStep(value=value)]))


def test_a_unit_that_was_not_offered_is_refused():
    with pytest.raises(AttemptValidationError):
        _rate("1.4", "psi")


@pytest.mark.parametrize(
    ("change", "error"),
    [
        ({"units": ("kPa", "N")}, QuantitySpecError),  # its own unit not offered
        ({"figures_marks": 2}, QuantitySpecError),
        ({"accept": "range"}, QuantitySpecError),
        ({"depends_on": []}, QuantitySpecError),
        ({"units": ("Pa", "psi")}, UnknownUnitError),
        ({"dp": 1}, RoundingRuleError),
    ],
)
def test_a_malformed_spec_is_refused_when_built(change, error):
    with pytest.raises(error):
        _rate("1.4", "Pa", **change)


def test_a_number_that_is_not_positive_is_refused_when_built():
    with pytest.raises(QuantitySpecError):
        _rate("1.4", "Pa", p=Fraction(0))
