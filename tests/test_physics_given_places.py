"""A practice card prints each given with the decimal places its setting's grid is
written with, so a trailing zero stays a significant figure, and a given converted
to SI keeps the figures it showed. Numbers only."""

import re

import pytest
from sympy import Rational

from worksheets.conventions import CAMBRIDGE, NSC
from worksheets.templates.physics import (
    template_charge_from_current,
    template_force_from_momentum,
    template_pressure_on_area,
    template_resultant_force_acceleration,
    template_wavelength_from_wave_speed,
)


def _text(card) -> str:
    steps = " ".join(str(getattr(x, "tex", x)) for x in card.worked_steps)
    return card.instruction + " " + steps


def test_a_hammer_head_of_half_a_kilogram_prints_as_0_50():
    params = {"setting": "hammer", "m": Rational(1, 2), "v": 7, "t": 4}
    params["force"] = params["m"] * params["v"] / (Rational(params["t"]) / 1000)
    card = template_force_from_momentum(params, conv=CAMBRIDGE)
    assert "$0.50$ kg" in card.instruction
    assert "$7.0$ m/s" in card.instruction
    assert r"\frac{0.50 \times 7.0}" in _text(card)


def test_a_frequency_of_4_0_mhz_keeps_its_zero_in_si():
    params = {"setting": "ultrasound", "f": 4, "v": 1540}
    params["wavelength"] = Rational(1540, 4 * 10**6)
    card = template_wavelength_from_wave_speed(params, conv=CAMBRIDGE)
    assert "$4.0$ MHz" in card.instruction
    assert r"4.0 \times 10^{6}\ \text{Hz}" in _text(card)
    assert not re.search(r"(?<![.\d])4 \\times 10\^\{6\}", _text(card))


def test_a_pin_point_of_0_010_mm2_keeps_two_figures_in_square_metres():
    params = {"setting": "drawing pin", "area": Rational(1, 100), "weight": 20}
    params["area_m2"] = Rational(1, 10**8)
    params["pressure"] = 20 * 10**8
    card = template_pressure_on_area(params, conv=CAMBRIDGE)
    assert "$0.010$ mm²" in card.instruction
    assert r"= 1.0 \times 10^{-8}\ \text{m}^2" in _text(card)


@pytest.mark.parametrize("conv, shown", [(CAMBRIDGE, "1.0"), (NSC, "1{,}0")])
def test_a_charge_of_one_hour_prints_as_1_0_h(conv, shown):
    params = {"setting": "phone charging", "current": 2, "t": 1}
    params["charge"] = 7200
    card = template_charge_from_current(params, conv=conv)
    assert f"${shown}$ h" in card.instruction


def test_a_model_rocket_keeps_its_written_places():
    params = {"setting": "model rocket", "m": Rational(1, 10), "force": 7}
    params["resultant"] = 7 - Rational(1, 10) * Rational(98, 10)
    params["a"] = params["resultant"] / params["m"]
    card = template_resultant_force_acceleration(params, conv=CAMBRIDGE)
    assert "$0.100$ kg" in card.instruction
    assert "$7.0$ N" in card.instruction
