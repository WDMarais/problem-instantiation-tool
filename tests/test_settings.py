"""``content.settings``: grids, settings and the pick between them."""

import random
from fractions import Fraction

import pytest
import sympy

from content.settings import Grid, Setting, SettingError, pick


def test_a_whole_number_grid_draws_as_a_choice_over_its_range():
    for seed in range(50):
        a, b = random.Random(seed), random.Random(seed)
        assert Grid(150, 600).draw(a) == b.choice(range(150, 601))


def test_a_decimal_grid_draws_exact_values_on_the_grid():
    grid = Grid("0.25", "0.40", "0.01")
    rng = random.Random(3)
    draws = {grid.draw(rng) for _ in range(400)}
    assert all(isinstance(x, sympy.Rational) for x in draws)
    assert draws == {sympy.Rational(25 + i, 100) for i in range(16)}


def test_a_whole_number_grid_draws_ints():
    assert isinstance(Grid(8000, 20_000, 100).draw(random.Random(1)), int)


def test_membership_is_exact():
    grid = Grid("0.10", "0.50", "0.01")
    assert Fraction(1, 10) in grid and sympy.Rational(1, 2) in grid
    assert Fraction(105, 1000) not in grid and Fraction(51, 100) not in grid


@pytest.mark.parametrize(
    ("lo", "hi", "step"), [(10, 1, 1), (0, 10, 3), (0, 1, 0), ("0.1", "0.25", "0.1")]
)
def test_a_bad_grid_raises(lo, hi, step):
    with pytest.raises(SettingError):
        Grid(lo, hi, step)


def test_a_setting_needs_a_unit_for_every_grid():
    with pytest.raises(SettingError):
        Setting("x", {"a": Grid(1, 2)}, {"b": "N"})


def test_one_setting_takes_nothing_from_the_rng():
    only = Setting("x", {"a": Grid(1, 2)}, {"a": "N"})
    rng, fresh = random.Random(7), random.Random(7)
    assert pick([only], rng) is only
    assert rng.random() == fresh.random()


def test_settings_pick_uniformly():
    settings = [Setting(n, {"a": Grid(1, 2)}, {"a": "N"}) for n in "abc"]
    rng = random.Random(0)
    names = [pick(settings, rng).name for _ in range(3000)]
    assert all(900 < names.count(n) < 1100 for n in "abc")


@pytest.mark.parametrize("names", [[], ["a", "a"]])
def test_no_settings_or_a_repeated_name_raises(names):
    settings = [Setting(n, {"a": Grid(1, 2)}, {"a": "N"}) for n in names]
    with pytest.raises(SettingError):
        pick(settings, random.Random(0))


@pytest.mark.parametrize(
    "grid, places",
    [
        (Grid(150, 600), 0),
        (Grid("0.30", "0.70", "0.05"), 2),
        (Grid("0.080", "0.250", "0.010"), 3),
        (Grid("2.0", "12.0", "0.5"), 1),
        (Grid("0.5", "4.0", "0.5"), 1),
    ],
)
def test_places_is_the_most_any_bound_is_written_with(grid, places):
    assert grid.places == places
