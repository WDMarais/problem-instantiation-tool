"""prime_powers.exact_power: a power of the prime gives its exponent; anything else,
0 included (which once divided by the prime for ever), raises NotAPowerError."""

import pytest

from content.steps.prime_powers import NotAPowerError, exact_power
from worksheets.model_check import checked


@pytest.mark.parametrize("prime", [2, 3, 5, 7])
def test_powers_give_their_exponent(prime):
    for j in range(8):
        assert exact_power(prime**j, prime) == j


@pytest.mark.parametrize("value", [0, -1, -8, 6, 12])
def test_other_values_are_refused(value):
    with pytest.raises(NotAPowerError):
        exact_power(value, 2)


def test_a_bracket_of_zero_is_checked_not_hung():
    # a student's 0 for a bracket: wrong, and nothing follows from it
    pid = "exponential_equation_two_unknowns"
    got = checked(pid, 2, {"bracket_n": "0"}, reveal=False)
    status = {v["name"]: v["status"] for v in got["verdicts"]}
    assert status["bracket_n"] == "wrong"
    assert status["i"] == "missing"
