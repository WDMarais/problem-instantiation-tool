"""
Physics: Cambridge IGCSE 0625 Paper 4's calculations, one card per family. Each
prints its givens as the paper does (standard form for the large and small),
works the memo exactly and rounds at the end to the mark scheme's 2 significant
figures, and prints units without checking them. The memo's C1 (the formula or
its substitution) and A2 (the answer) are ticks on its lines. Every rounded step
grades by 0625's rule (``"accept": "rounds_to"``): any answer that rounds to the
mark scheme's value earns the mark.
"""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

import sympy

from content.problems.celsius_from_kelvin import celsius_from_kelvin
from content.problems.charge_current_time import (
    TO_AMPS,
    TO_SECONDS,
    charge_current_time,
)
from content.problems.charge_from_current import SETTINGS as _CHARGE_SETTINGS
from content.problems.charge_from_current import charge_from_current
from content.problems.flow_heating import flow_heating
from content.problems.force_from_momentum import SETTINGS as _IMPULSE_SETTINGS
from content.problems.force_from_momentum import force_from_momentum
from content.problems.hubble_law_speed import hubble_law_speed
from content.problems.hubble_recession_speed import hubble_recession_speed
from content.problems.impulse_resultant_force import impulse_resultant_force
from content.problems.kelvin_to_celsius import kelvin_to_celsius
from content.problems.orbital_period_from_speed import (
    SETTINGS as _ORBIT_SETTINGS,
)
from content.problems.orbital_period_from_speed import orbital_period_from_speed
from content.problems.orbital_period_show import orbital_period_show
from content.problems.pressure_area_cm2 import pressure_area_cm2
from content.problems.pressure_on_area import SETTINGS as _PRESSURE_SETTINGS
from content.problems.pressure_on_area import pressure_on_area
from content.problems.resultant_force_acceleration import (
    SETTINGS as _LIFT_OFF_SETTINGS,
)
from content.problems.resultant_force_acceleration import resultant_force_acceleration
from content.problems.rocket_resultant_acceleration import rocket_resultant_acceleration
from content.problems.shower_heating import shower_heating
from content.problems.speed_time_distance import speed_time_distance
from content.problems.vt_graph_distance import vt_graph_distance
from content.problems.wave_wavelength import wave_wavelength
from content.problems.wavelength_from_wave_speed import SETTINGS as _WAVE_SETTINGS
from content.problems.wavelength_from_wave_speed import (
    wavelength_from_wave_speed,
)
from problem_instantiation_tool.verifier import rounded_text
from render.cartesian import CartesianScene, Polyline, render_scene
from render.cartesian import Point as ScenePoint
from worksheets.cards import MemoLine, ProblemCard
from worksheets.conventions import NSC, Conventions
from worksheets.items import Quantity
from worksheets.registration import registers
from worksheets.templates._compound import PartSpec, PartText, bind_conv, compose_parts
from worksheets.templates._format import NonTerminatingDecimalError, _dec_exact

# ── physics numbers: standard form, figures and units ─────────────────────────
#
# Cambridge 0625's mark schemes write an answer to 2 sf in positional notation
# below a million (270, 7100, 43 000, 104 000) and in standard form from there
# (1.7 × 10⁶, 3.3 × 10⁶); the papers print large and small givens in standard
# form (1.5 × 10⁴ kg, 2.2 × 10⁻¹⁸ per second).

_SCI_FROM = 10**6  # an answer this large or larger prints in standard form
_SCI_BELOW = sympy.Rational(1, 1000)  # and one this small


def _sci_tex(x, figures: int, conv: Conventions) -> str:
    """``x`` in standard form to ``figures`` significant figures, half up:
    ``1738800`` to 2 is ``1.7 \\times 10^{6}``, ``10^6`` to 2 is ``1.0 \\times
    10^{6}``."""
    d = Decimal(rounded_text(x, ("sf", figures)))
    mantissa = f"{d.scaleb(-d.adjusted()):.{figures - 1}f}"
    return rf"{conv.num_tex(mantissa)} \times 10^{{{d.adjusted()}}}"


def _grouped_tex(text: str, conv: Conventions) -> str:
    """A positional decimal ``text`` in math, its whole part grouped as the
    syllabus groups it (Cambridge from 10 000: ``43\\,000``)."""
    sign = "-" if text.startswith("-") else ""
    whole, _, frac = text.lstrip("-").partition(".")
    if int(whole) >= conv.group_from:
        whole = f"{int(whole):,}".replace(",", conv.group_tex)
    return sign + whole + (conv.decimal_tex + frac if frac else "")


def _in_sci(x) -> bool:
    return abs(x) >= _SCI_FROM or (x != 0 and abs(x) < _SCI_BELOW)


def _sf_tex(x, sf: int, conv: Conventions) -> str:
    """``x`` to ``sf`` figures as the mark scheme writes it: positional below a
    million, standard form from there (and below a thousandth)."""
    if _in_sci(x):
        return _sci_tex(x, sf, conv)
    return _grouped_tex(rounded_text(x, ("sf", sf)), conv)


def _exact_at(x, sf: int) -> bool:
    return sympy.N(x - sympy.Rational(rounded_text(x, ("sf", sf))), 30) == 0


def _phys_answer(x, sf: int, conv: Conventions, unit: str = "") -> str:
    """The memo's answer: the value two figures past the answer's (with an
    ellipsis unless that is exact), then rounded to ``sf``: ``266.32\\ldots =
    270\\ \\text{N}``; just once where ``x`` is exact at ``sf`` (``0.5``)."""
    u = rf"\ \text{{{unit}}}" if unit else ""
    rounded = _sf_tex(x, sf, conv)
    if _exact_at(x, sf):
        return rounded + u
    longer = sf + 2
    if _exact_at(x, longer):  # trim an exact value's trailing zeros: 126, not 126.0
        while longer > sf + 1 and _exact_at(x, longer - 1):
            longer -= 1
        dots = ""
    else:
        dots = r"\ldots"
    long_tex = _sf_tex(x, longer, conv)
    return rf"{long_tex}{dots} = {rounded}{u}"


def _sci_exact(x, conv: Conventions) -> str:
    """``x``, a terminating decimal, in standard form with every figure it has:
    ``1.52 \\times 10^{24}`` (a working value carried exactly)."""
    for figures in range(1, 30):
        if _exact_at(x, figures):
            return _sci_tex(x, figures, conv)
    raise NonTerminatingDecimalError(f"{x} has no exact decimal form")


def _plain_decimal(x, places: int | None = None) -> str:
    """``x``, a terminating decimal: with ``places`` decimal places when given
    (``0.50`` at 2, trailing zeros kept as significant figures), else with every
    figure it has and no more (``0.35``, ``45000``)."""
    q = sympy.Rational(x)
    exact = Decimal(int(q.p)) / Decimal(int(q.q))
    if places is not None:
        fixed = exact.quantize(Decimal(1).scaleb(-places))
        if fixed != exact:
            raise NonTerminatingDecimalError(f"{x} has more than {places} places")
        return format(fixed, "f")
    text = format(exact, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def _given_tex(x, conv: Conventions, places: int | None = None) -> str:
    """A given in math, grouped as the syllabus groups it: ``45\\,000``, ``0.35``;
    with ``places``, to that many decimal places (``0.50``)."""
    return _grouped_tex(_plain_decimal(x, places), conv)


def _given_text(x, conv: Conventions, places: int | None = None) -> str:
    """A given in prose: a whole number the syllabus leaves ungrouped as it is
    (``530``), anything else in math (``$45\\,000$``, ``$0.35$``, ``$2.0$``)."""
    whole = sympy.Rational(x).q == 1 and not places
    if whole and abs(x) < conv.group_from:
        return str(int(x))
    return f"${_given_tex(x, conv, places)}$"


def _places(setting, key: str) -> int:
    """The decimal places ``setting`` prints its ``key`` given with."""
    return setting.grids[key].places


def _figures_shown(plain: str) -> int | None:
    """The significant figures a given printed as ``plain`` shows, when its
    decimal point settles them (``4.0`` has 2, ``0.030`` has 2); ``None`` for a
    whole number, whose trailing zeros could go either way."""
    if "." not in plain:
        return None
    return len(plain.replace("-", "").replace(".", "").lstrip("0"))


def _converted_tex(si, plain: str, conv: Conventions) -> str:
    """A given converted to its SI unit, exact, with at least the figures the
    given showed: 4.0 MHz is ``4.0 \\times 10^{6}`` Hz, not ``4 \\times 10^{6}``."""
    shown = _figures_shown(plain)
    if _in_sci(si):
        figures = next(f for f in range(1, 30) if _exact_at(si, f))
        return _sci_tex(si, max(figures, shown or 0), conv)
    if shown and (_figures_shown(_plain_decimal(si)) or shown) < shown:
        return _sf_tex(si, shown, conv)
    return _given_tex(si, conv)


# ── 1(a)(ii): distance under a speed-time graph ───────────────────────────────


# what each setting prints: {vehicle} moves, rising to {v} m/s at {t} s; each
# keeps the numbers in the same order (v, then t, 0 and t again)
_VT_WORDS = {
    "road": (
        "The graph shows how the speed of a {vehicle} changes during a journey. It "
        "starts from rest and its speed rises steadily to {v} m/s at time = {t} s. "
        "Calculate the distance travelled between time = 0 and time = {t} s."
    ),
    "cyclist": (
        "The graph shows how the speed of a cyclist changes during a ride. The "
        "cyclist starts from rest and the speed rises steadily to {v} m/s at "
        "time = {t} s. Calculate the distance the cyclist travels between time = 0 "
        "and time = {t} s."
    ),
    "sprinter": (
        "The graph shows how the speed of a sprinter changes during a race. The "
        "sprinter starts from rest and the speed rises steadily to {v} m/s at "
        "time = {t} s. Calculate the distance the sprinter runs between time = 0 "
        "and time = {t} s."
    ),
    "cheetah": (
        "The graph shows how the speed of a cheetah changes during a chase. It "
        "starts from rest and its speed rises steadily to {v} m/s at time = {t} s. "
        "Calculate the distance the cheetah runs between time = 0 and "
        "time = {t} s."
    ),
    "aircraft": (
        "The graph shows how the speed of an aircraft changes during a flight. It "
        "starts from rest on the runway and its speed rises steadily to {v} m/s "
        "at time = {t} s. Calculate the distance the aircraft travels between "
        "time = 0 and time = {t} s."
    ),
}


@registers(vt_graph_distance)
def template_vt_graph_distance(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0625 2026 May/June P42 1(a)(ii): the area of the
    triangle under the graph's first part
    (``content/problems/vt_graph_distance.py``)."""
    return _vt_card(params, detail, conv)


@registers(speed_time_distance)
def template_speed_time_distance(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The same card over every setting of
    ``content/problems/speed_time_distance.py``."""
    return _vt_card(params, detail, conv)


def _vt_card(params: dict, detail: str, conv: Conventions) -> ProblemCard:
    t, v = params["t"], params["v"]
    full = [
        r"\text{distance} = \text{area under the graph}",
        MemoLine(rf"= \tfrac{{1}}{{2}} \times {t} \times {v}", engine=1),
        MemoLine("= " + _phys_answer(params["distance"], 2, conv, "m"), engine=1),
    ]
    return ProblemCard(
        instruction=_VT_WORDS[params["setting"]].format(
            vehicle=params["vehicle"], v=v, t=t
        ),
        display_math="",
        worked_steps=full if detail == "full" else full[-1:],
        graph_svg=vt_graph_svg(t, v, _vt_shape(params)),
    )


def _vt_shape(params: dict) -> tuple[int, int, int, int] | None:
    """The practice family's drawn journey (rise, top, hold, stop), or None for
    the paper's family, whose graph keeps the source's shape."""
    if "rise" not in params:
        return None
    return params["rise"], params["top"], params["hold"], params["stop"]


def vt_graph_svg(t: int, v: int, shape: tuple | None = None) -> str:
    """The speed-time graph: a straight line from the origin to (t, v), then a
    curve up to a greatest speed, a level stretch and a fall to rest, ever more
    steeply. Only t and v are numbered; the rest is the journey's shape: the
    source's, or ``shape`` (rise, top, hold, stop in percent, ``draw_shape``)."""
    if shape is not None:
        return _vt_shaped_svg(t, v, *shape)
    top = v * 1.3

    def rise(s: float) -> float:  # t → 1.6t: from v, easing to the top speed
        return v + (top - v) * (1 - (1 - s) ** 2)

    def fall(s: float) -> float:  # 2.3t → 3t: ever more steeply to rest
        return top * (1 - s**2)

    n = 12
    curve = (
        [(0.0, 0.0), (float(t), float(v))]
        + [(t + 0.6 * t * i / n, rise(i / n)) for i in range(1, n + 1)]
        + [(2.3 * t, top)]
        + [(2.3 * t + 0.7 * t * i / n, fall(i / n)) for i in range(1, n + 1)]
    )
    return render_scene(
        CartesianScene(
            x_min=0,
            x_max=t * 3.3,
            y_min=0,
            y_max=top * 1.2,
            items=(Polyline(tuple(curve)), ScenePoint(t, v, droplines=True)),
            x_ticks=(0, t),
            y_ticks=(0, v),
            x_label="time / s",
            y_label="speed / (m/s)",
        ),
        width=380,
        height=240,
    )


def _vt_shaped_svg(t: int, v: int, rise: int, top: int, hold: int, stop: int) -> str:
    """The graph over a drawn journey: the straight part to (t, v), a speed-up
    easing into ``top`` % of v over ``rise`` % of t, a level ``hold`` % of t and a
    stop to rest, ever more steeply, over ``stop`` % of t; with no stop the graph
    ends still moving, at its last point."""
    peak, n = v * top / 100, 12
    t_top = t * (1 + rise / 100)
    t_level = t_top + t * hold / 100
    curve = [(0.0, 0.0), (float(t), float(v))]
    curve += [
        (t + (t_top - t) * i / n, v + (peak - v) * (1 - (1 - i / n) ** 2))
        for i in range(1, n + 1)
    ]
    if hold:
        curve.append((t_level, peak))
    end = t_level + t * stop / 100
    if stop:
        curve += [
            (t_level + (end - t_level) * i / n, peak * (1 - (i / n) ** 2))
            for i in range(1, n + 1)
        ]
    return render_scene(
        CartesianScene(
            x_min=0,
            x_max=end * 1.1,
            y_min=0,
            y_max=peak * 1.2,
            items=(Polyline(tuple(curve)), ScenePoint(t, v, droplines=True)),
            x_ticks=(0, t),
            y_ticks=(0, v),
            x_label="time / s",
            y_label="speed / (m/s)",
        ),
        width=380,
        height=240,
    )


# ── 2(a)(ii): a rocket's acceleration ──────────────────────────────────────────


# what each setting prints: {m} kg and {force} N, then g, in that order
_LIFT_OFF_WORDS = {
    "rocket": (
        "A rocket carrying a satellite has a total mass of {m} kg. As it leaves "
        "the ground, the force on it from its engines is {force} N upwards. "
        "Calculate the initial acceleration of the rocket. ($g = {g}$ N/kg)"
    ),
    "model rocket": (
        "A model rocket has a mass of {m} kg. As it leaves its launch pad, the "
        "force on it from its motor is {force} N upwards. Calculate the initial "
        "acceleration of the model rocket. ($g = {g}$ N/kg)"
    ),
    "lift": (
        "A lift and the people in it have a total mass of {m} kg. As the lift "
        "starts to move up, the tension in its cable is {force} N. Calculate the "
        "initial acceleration of the lift. ($g = {g}$ N/kg)"
    ),
    "helicopter": (
        "A helicopter has a total mass of {m} kg. As it lifts off, the upward "
        "force on it from its rotor is {force} N. Calculate the initial "
        "acceleration of the helicopter. ($g = {g}$ N/kg)"
    ),
}

# the settings whose givens print in standard form, as the source's do
_LIFT_OFF_SCI = {"rocket"}
_LIFT_OFF_BY_NAME = {s.name: s for s in _LIFT_OFF_SETTINGS}


@registers(rocket_resultant_acceleration)
def template_rocket_resultant_acceleration(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0625 2026 May/June P42 2(a)(ii): the resultant
    force, then F = ma (``content/problems/rocket_resultant_acceleration.py``)."""
    return _lift_off_card(params, detail, conv)


@registers(resultant_force_acceleration)
def template_resultant_force_acceleration(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The same card over every setting of
    ``content/problems/resultant_force_acceleration.py``."""
    return _lift_off_card(params, detail, conv)


def _lift_off_card(params: dict, detail: str, conv: Conventions) -> ProblemCard:
    m, force = params["m"], params["force"]
    if params["setting"] in _LIFT_OFF_SCI:
        m_tex, f_tex = _sci_tex(m, 2, conv), _sci_tex(force, 2, conv)
        m_text, f_text = f"${m_tex}$", f"${f_tex}$"
    else:
        on = _LIFT_OFF_BY_NAME[params["setting"]]
        m_dp, f_dp = _places(on, "m"), _places(on, "force")
        m_tex, f_tex = _given_tex(m, conv, m_dp), _given_tex(force, conv, f_dp)
        m_text, f_text = _given_text(m, conv, m_dp), _given_text(force, conv, f_dp)
    g = conv.num_tex("9.8")
    resultant = _given_tex(params["resultant"], conv)
    full = [
        MemoLine(
            rf"\text{{resultant force}} = {f_tex} - {m_tex} \times {g}"
            rf" = {resultant}\ \text{{N}}",
            engine=1,
        ),
        MemoLine(rf"a = \frac{{F}}{{m}} = \frac{{{resultant}}}{{{m_tex}}}", engine=1),
        MemoLine("= " + _phys_answer(params["a"], 2, conv, "m/s²"), engine=1),
    ]
    return ProblemCard(
        instruction=_LIFT_OFF_WORDS[params["setting"]].format(
            m=m_text, force=f_text, g=g
        ),
        display_math="",
        worked_steps=full if detail == "full" else full[-1:],
    )


# ── 2(b)(ii): kelvin to degrees Celsius ────────────────────────────────────────


# what each setting prints: {k} is the temperature in kelvin
_KELVIN_WORDS = {
    "balloon": (
        "At a balloon's highest point, the air around it is at a temperature "
        "of {k} K. Calculate this temperature in °C."
    ),
    "freezer": (
        "The air inside a kitchen freezer is at a temperature of {k} K. "
        "Calculate this temperature in °C."
    ),
    "oven": (
        "A cook sets an oven so that the air inside it reaches a temperature of "
        "{k} K. Calculate this temperature in °C."
    ),
    "liquid nitrogen": (
        "A flask holds liquid nitrogen at a temperature of {k} K. Calculate this "
        "temperature in °C."
    ),
    "Mars": (
        "A lander on Mars measures the temperature of the ground beside it as "
        "{k} K. Calculate this temperature in °C."
    ),
}


@registers(kelvin_to_celsius)
def template_kelvin_to_celsius(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0625 2026 May/June P42 2(b)(ii): θ = T − 273."""
    return _kelvin_card(params)


@registers(celsius_from_kelvin)
def template_celsius_from_kelvin(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The same card over every setting of
    ``content/problems/celsius_from_kelvin.py``: θ = T − 273."""
    return _kelvin_card(params)


def _kelvin_card(params: dict) -> ProblemCard:
    k = params["kelvin"]
    full = [
        MemoLine(
            rf"\theta = {k} - 273 = {params['celsius']}\ ^\circ\text{{C}}", engine=1
        )
    ]
    return ProblemCard(
        instruction=_KELVIN_WORDS[params["setting"]].format(k=k),
        display_math="",
        worked_steps=full,
    )


# ── 3(a): water heated as it flows ─────────────────────────────────────────────


# what each setting prints: the stem ({t_in} and {t_out} the water's
# temperatures in and out) and the heater, as the parts name it
_FLOW_WORDS = {
    "shower": (
        "Water enters an electric shower at {t_in} °C and leaves it at {t_out} °C.",
        "the shower",
    ),
    "tap heater": (
        "An electric heater under a kitchen sink heats water on its way to the "
        "tap. The water enters the heater at {t_in} °C and leaves it at "
        "{t_out} °C.",
        "the heater",
    ),
    "combi boiler": (
        "A gas boiler heats the water for a home's hot taps as the water flows "
        "through it. The water enters the boiler at {t_in} °C and leaves it at "
        "{t_out} °C.",
        "the boiler",
    ),
    "pool heater": (
        "A pump sends water from a swimming pool through a heater and back to the "
        "pool. The water enters the heater at {t_in} °C and leaves it at "
        "{t_out} °C.",
        "the heater",
    ),
}


@registers(shower_heating)
def template_shower_heating(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for Cambridge 0625 2026 May/June P42 3(a):
    the water's mass (show), the energy, the power
    (``content/problems/shower_heating.py``)."""
    return _flow_card(shower_heating, params, detail, conv)


@registers(flow_heating)
def template_flow_heating(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The same compound card over every heater of
    ``content/problems/flow_heating.py``: the mass (show), the energy, the
    power."""
    return _flow_card(flow_heating, params, detail, conv)


def _flow_card(problem, params: dict, detail: str, conv: Conventions) -> ProblemCard:
    stem, _ = _FLOW_WORDS[params["setting"]]
    return ProblemCard(
        instruction=stem.format(t_in=params["t_in"], t_out=params["t_out"]),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(SHOWER_HEATING_PARTS, conv), problem, params, detail
        ),
    )


def _shower_minutes(p: dict, conv: Conventions) -> str:
    """The time to 2 sf, as the source prints its 4.0: ``4.0``, ``35``."""
    if p["minutes"] < 10:
        return conv.num_text(f"{p['minutes']}.0")
    return str(p["minutes"])


def _shower_heating_mass(p: dict, *, conv: Conventions) -> PartText:
    _, heater = _FLOW_WORDS[p["setting"]]
    rate = _sf_tex(p["rate"], 2, conv)
    minutes = _shower_minutes(p, conv)
    shown = _sf_tex(p["mass_shown"], 2, conv)
    last = rf"= {_dec_exact(p['mass'], conv)}\ \text{{kg}}"
    if p["mass"] != p["mass_shown"]:
        last += rf" \approx {shown}\ \text{{kg}}"
    return PartText(
        f"The density of water is 1000 kg/m³. Water flows through {heater} at "
        f"${rate}$ m³/min. Show that the mass of water that flows through it in "
        f"{minutes} minutes is ${shown}$ kg.",
        [
            MemoLine(r"m = \rho V = \rho \times \text{rate} \times t", hand=1),
            MemoLine(
                rf"= 1000 \times {rate} \times {conv.num_tex(minutes)} {last}", hand=1
            ),
        ],
    )


def _shower_heating_energy(p: dict, *, conv: Conventions) -> PartText:
    shown = _sf_tex(p["mass_shown"], 2, conv)
    rise = p["t_out"] - p["t_in"]
    return PartText(
        f"The specific heat capacity of water is 4200 J/(kg °C). Calculate the "
        f"energy needed to heat ${shown}$ kg of water from {p['t_in']} °C to "
        f"{p['t_out']} °C.",
        [
            MemoLine(
                rf"E = mc\Delta\theta = {shown} \times 4200 \times "
                rf"({p['t_out']} - {p['t_in']}) = {shown} \times 4200 \times {rise}",
                engine=1,
            ),
            MemoLine("= " + _phys_answer(p["energy"], 2, conv, "J"), engine=1),
        ],
    )


def _shower_heating_power(p: dict, *, conv: Conventions) -> PartText:
    _, heater = _FLOW_WORDS[p["setting"]]
    minutes = _shower_minutes(p, conv)
    energy = _grouped_tex(str(p["energy"]), conv)  # exact: round only at the end
    return PartText(
        f"The energy is transferred to the water in {minutes} minutes. Calculate "
        f"the power of {heater}.",
        [
            MemoLine(
                rf"P = \frac{{E}}{{t}} = \frac{{{energy}}}{{{minutes} \times 60}}"
                rf" = \frac{{{energy}}}{{{p['seconds']}}}",
                engine=1,
            ),
            MemoLine("= " + _phys_answer(p["power"], 2, conv, "W"), engine=1),
        ],
    )


SHOWER_HEATING_PARTS = (
    PartSpec("mass", _shower_heating_mass, default_marks=2),
    PartSpec("energy", _shower_heating_energy, default_marks=2),
    PartSpec("power", _shower_heating_power, default_marks=2),
)


# ── 4(b)(i): force from a change of momentum ───────────────────────────────────


# what each setting prints: {m}, {v} and {t} are the givens, in its units
# F = Δp / t is the force averaged over the stop, so every setting but the
# source's (whose card the paper keeps) asks for the average resultant force
_IMPULSE_WORDS = {
    "landing": (
        "A student of mass {m} kg jumps down and lands on the ground at a "
        "speed of ${v}$ m/s. The student comes to rest ${t}$ s after touching "
        "the ground. Calculate the resultant force on the student while "
        "stopping."
    ),
    "cricket catch": (
        "A fielder catches a cricket ball of mass {m} g moving at ${v}$ m/s. The "
        "ball comes to rest ${t}$ s after it first touches the fielder's hands. "
        "Calculate the average resultant force on the ball while it stops."
    ),
    "crash test": (
        "In a crash test, a car of mass {m} kg drives into a solid barrier at "
        "${v}$ m/s. The car comes to rest ${t}$ s after it first touches the "
        "barrier. Calculate the average resultant force on the car while it "
        "stops."
    ),
    "ship berthing": (
        "A ship of mass {m} tonnes comes alongside a quay at ${v}$ m/s. Rubber "
        "fenders on the quay bring it to rest ${t}$ s after it first touches "
        "them. Calculate the average resultant force on the ship while it "
        "stops."
    ),
    "hammer": (
        "A hammer head of mass {m} kg hits a nail at ${v}$ m/s. The hammer head "
        "comes to rest ${t}$ ms after it first touches the nail. Calculate the "
        "average resultant force on the hammer head while it stops."
    ),
}

_IMPULSE_BY_NAME = {s.name: s for s in _IMPULSE_SETTINGS}

# the power of ten that takes a mass to kg, or a time to s
_TO_KG_POWER = {"g": -3, "t": 3}
_TO_S_POWER = {"ms": -3}


@registers(impulse_resultant_force)
def template_impulse_resultant_force(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0625 2026 May/June P42 4(b)(i): F = mv / t."""
    return _impulse_card(params, detail, conv)


@registers(force_from_momentum)
def template_force_from_momentum(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The same card over every setting of
    ``content/problems/force_from_momentum.py``: the mass in kg or the time in s
    where the setting gives another unit, then F = mv / t."""
    return _impulse_card(params, detail, conv)


def _si_line(
    symbol: str, x, unit: str, si_unit: str, power: int, conv, places=None
) -> tuple:
    """The memo line taking a given to its SI unit, and the SI value's TeX (the
    given printed to ``places`` decimal places when given)."""
    x_tex = _given_tex(x, conv, places)
    si = sympy.Rational(x) * sympy.Integer(10) ** power
    si_tex = _converted_tex(si, _plain_decimal(x, places), conv)
    scaled = rf"{x_tex} \times 10^{{{power}}}"
    line = rf"{symbol} = {x_tex}\ \text{{{unit}}} = {scaled}\ \text{{{si_unit}}}"
    if si_tex != scaled:  # 4 MHz is 4 × 10⁶ Hz already: no third form
        line += rf" = {si_tex}\ \text{{{si_unit}}}"
    return line, si_tex


def _impulse_card(params: dict, detail: str, conv: Conventions) -> ProblemCard:
    setting = params["setting"]
    on = _IMPULSE_BY_NAME[setting]
    units, m_dp = on.units, _places(on, "m")
    m, v_tex = params["m"], _given_tex(params["v"], conv, _places(on, "v"))
    t_tex = _sf_tex(params["t"], 2, conv)
    full, m_si, t_si = [], _given_tex(m, conv, m_dp), t_tex
    if units["m"] in _TO_KG_POWER:
        p = _TO_KG_POWER[units["m"]]
        line, m_si = _si_line("m", m, units["m"], "kg", p, conv, m_dp)
        full.append(line)
    if units["t"] in _TO_S_POWER:
        p = _TO_S_POWER[units["t"]]
        line, t_si = _si_line("t", params["t"], units["t"], "s", p, conv)
        full.append(line)
    full += [
        MemoLine(
            rf"F = \frac{{\Delta p}}{{t}} = \frac{{mv}}{{t}}"
            rf" = \frac{{{m_si} \times {v_tex}}}{{{t_si}}}",
            engine=1,
        ),
        MemoLine("= " + _phys_answer(params["force"], 2, conv, "N"), engine=1),
    ]
    return ProblemCard(
        instruction=_IMPULSE_WORDS[setting].format(
            m=_given_text(m, conv, m_dp), v=v_tex, t=t_tex
        ),
        display_math="",
        worked_steps=full if detail == "full" else full[-1:],
    )


# ── 4(b)(iii): pressure on an area ────────────────────────────────────────────


# what each setting prints: {weight} and {area} are the givens, in its units
_PRESSURE_WORDS = {
    "shoes": (
        "A student of weight {weight} N stands on the ground. The area of the "
        "student's shoes in contact with the ground is {area} cm². Calculate "
        "the pressure on the ground, in pascals."
    ),
    "skis": (
        "A skier of weight {weight} N stands still on snow. The area of the skis "
        "in contact with the snow is {area} m². Calculate the pressure on the "
        "snow, in pascals."
    ),
    "car tyres": (
        "A car of weight {weight} N is parked on a road. The total area of its "
        "four tyres in contact with the road is {area} cm². Calculate the "
        "pressure on the road, in pascals."
    ),
    "elephant": (
        "An elephant of weight {weight} N stands on dry ground. The total area of "
        "its four feet in contact with the ground is {area} m². Calculate the "
        "pressure on the ground, in pascals."
    ),
    "drawing pin": (
        "A thumb pushes a drawing pin into a board with a force of {weight} N. "
        "The area of the pin's point in contact with the board is {area} mm². "
        "Calculate the pressure on the board, in pascals."
    ),
}

_PRESSURE_BY_NAME = {s.name: s for s in _PRESSURE_SETTINGS}

# the power of ten that takes an area in each unit to m²
_TO_M2_POWER = {"cm²": -4, "mm²": -6}


@registers(pressure_area_cm2)
def template_pressure_area_cm2(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0625 2026 May/June P42 4(b)(iii), the pressure and its
    unit: p = F / A in N/cm², with the same in pascals
    (``content/problems/pressure_area_cm2.py``)."""
    area, weight = _given_tex(params["area"], conv), _given_tex(params["weight"], conv)
    per_cm2 = _phys_answer(params["pressure"] / 10**4, 2, conv)
    pascals = _sci_tex(params["pressure"], 2, conv)
    full = [
        MemoLine(rf"p = \frac{{F}}{{A}} = \frac{{{weight}}}{{{area}}}", engine=1),
        MemoLine(
            rf"= {per_cm2}\ \text{{N/cm}}^2\ \text{{ or }}\ {pascals}\ \text{{Pa}}"
            r"\quad (1\ \text{N/cm}^2 = 10^4\ \text{Pa})",
            engine=1,
        ),
    ]
    return ProblemCard(
        instruction=(
            f"A student of weight {_given_text(params['weight'], conv)} N stands on "
            "the ground. The area of the student's shoes in contact with the ground "
            f"is {_given_text(params['area'], conv)} cm². Calculate the pressure on "
            "the ground. State the unit of your answer."
        ),
        display_math="",
        worked_steps=full if detail == "full" else full[-1:],
        response=Quantity.of(params, pressure_area_cm2.verifier_spec, "pressure"),
    )


@registers(pressure_on_area)
def template_pressure_on_area(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The same card over every setting of ``content/problems/pressure_on_area.py``:
    the area in m² where it is given in cm² or mm², then p = F / A."""
    return _pressure_card(params, detail, conv)


def _pressure_card(params: dict, detail: str, conv: Conventions) -> ProblemCard:
    setting = params["setting"]
    area, weight = params["area"], params["weight"]
    on = _PRESSURE_BY_NAME[setting]
    unit, a_dp, w_dp = on.units["area"], _places(on, "area"), _places(on, "weight")
    area_tex, weight_tex = _given_tex(area, conv, a_dp), _given_tex(weight, conv, w_dp)
    full = []
    if unit in _TO_M2_POWER:
        m2 = params["area_m2"]
        area_m2 = _converted_tex(m2, _plain_decimal(area, a_dp), conv)
        tex_unit = unit.replace("²", "")
        full.append(
            rf"A = {area_tex}\ \text{{{tex_unit}}}^2 = {area_tex} \times "
            rf"10^{{{_TO_M2_POWER[unit]}}}\ \text{{m}}^2 = {area_m2}\ \text{{m}}^2"
        )
    else:
        area_m2 = area_tex
    substitution = rf"p = \frac{{F}}{{A}} = \frac{{{weight_tex}}}{{{area_m2}}}"
    full += [
        MemoLine(substitution, engine=1),
        MemoLine("= " + _phys_answer(params["pressure"], 2, conv, "Pa"), engine=1),
    ]
    return ProblemCard(
        instruction=_PRESSURE_WORDS[setting].format(
            weight=_given_text(weight, conv, w_dp), area=_given_text(area, conv, a_dp)
        ),
        display_math="",
        worked_steps=full if detail == "full" else full[-1:],
    )


# ── 7(a)(ii): wavelength from the wave equation ────────────────────────────────


# what each setting prints: {f} and {v} are the givens, in its units
_WAVE_WORDS = {
    "sound in air": (
        "A loudspeaker produces a sound of frequency {f} Hz. The speed of sound "
        "in air is {v} m/s. Calculate the wavelength of the sound, in metres."
    ),
    "ripple tank": (
        "A vibrating bar makes ripples of frequency {f} Hz on the water in a "
        "ripple tank. The ripples travel at {v} cm/s. Calculate the wavelength "
        "of the ripples, in metres."
    ),
    "ultrasound": (
        "An ultrasound scanner sends waves of frequency {f} MHz into soft "
        "tissue, where they travel at {v} m/s. Calculate the wavelength of the "
        "ultrasound in the tissue, in metres."
    ),
    "echo-sounder": (
        "A ship's echo-sounder sends pulses of sound of frequency {f} kHz down "
        "through seawater, where sound travels at {v} m/s. Calculate the "
        "wavelength of the sound in the water, in metres."
    ),
    "FM radio": (
        "A radio station broadcasts at a frequency of {f} MHz. Radio waves "
        "travel at {v} m/s. Calculate the wavelength of the radio waves, in "
        "metres."
    ),
}

# the paper's card asks for the unit too, and marks it
_WAVE_WITH_UNIT_WORDS = (
    "A loudspeaker produces a sound of frequency {f} Hz. The speed of sound in air "
    "is {v} m/s. Calculate the wavelength of the sound. State the unit of your "
    "answer."
)

_WAVE_BY_NAME = {s.name: s for s in _WAVE_SETTINGS}

# the power of ten that takes a frequency to Hz, or a speed to m/s
_TO_HZ_POWER = {"kHz": 3, "MHz": 6}
_TO_M_PER_S_POWER = {"cm/s": -2}


@registers(wave_wavelength)
def template_wave_wavelength(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0625 2026 May/June P42 7(a)(ii), the wavelength and
    its unit: λ = v / f."""
    return replace(
        _wave_card(params, detail, conv, _WAVE_WITH_UNIT_WORDS),
        response=Quantity.of(params, wave_wavelength.verifier_spec, "wavelength"),
    )


@registers(wavelength_from_wave_speed)
def template_wavelength_from_wave_speed(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The same card over every setting of
    ``content/problems/wavelength_from_wave_speed.py``: the frequency in Hz or
    the speed in m/s where the setting gives another unit, then λ = v / f."""
    return _wave_card(params, detail, conv, _WAVE_WORDS[params["setting"]])


def _wave_card(params: dict, detail: str, conv: Conventions, words: str) -> ProblemCard:
    setting = params["setting"]
    on = _WAVE_BY_NAME[setting]
    units, f_dp, v_dp = on.units, _places(on, "f"), _places(on, "v")
    f, v = params["f"], params["v"]
    # a speed of light prints in standard form, as the papers give it
    v_tex = _sci_tex(v, 2, conv) if _in_sci(v) else _given_tex(v, conv, v_dp)
    v_text = f"${v_tex}$" if _in_sci(v) else _given_text(v, conv, v_dp)
    full, f_si, v_si = [], _given_tex(f, conv, f_dp), v_tex
    if units["f"] in _TO_HZ_POWER:
        p = _TO_HZ_POWER[units["f"]]
        line, f_si = _si_line("f", f, units["f"], "Hz", p, conv, f_dp)
        full.append(line)
    if units["v"] in _TO_M_PER_S_POWER:
        p = _TO_M_PER_S_POWER[units["v"]]
        line, v_si = _si_line("v", v, units["v"], "m/s", p, conv, v_dp)
        full.append(line)
    full += [
        MemoLine(rf"\lambda = \frac{{v}}{{f}} = \frac{{{v_si}}}{{{f_si}}}", engine=1),
        MemoLine("= " + _phys_answer(params["wavelength"], 2, conv, "m"), engine=1),
    ]
    return ProblemCard(
        instruction=words.format(f=_given_text(f, conv, f_dp), v=v_text),
        display_math="",
        worked_steps=full if detail == "full" else full[-1:],
    )


# ── 8(b)(iii): charge from current and time ────────────────────────────────────


# what each setting prints: {current} and {t} are the givens, in its units
_CHARGE_WORDS = {
    "lamp": (
        "The current in a lamp is {current} A. Calculate the charge that flows "
        "through the lamp in {t} s."
    ),
    "phone charging": (
        "A phone is charged with a steady current of {current} A for {t} h. "
        "Calculate the charge that flows into the phone's battery."
    ),
    "indicator LED": (
        "The current in a small indicator LED is {current} mA. Calculate the "
        "charge that flows through the LED in {t} s."
    ),
    "lightning stroke": (
        "In a lightning stroke, an average current of {current} A flows for "
        "{t} ms. Calculate the charge that the stroke carries to the ground."
    ),
    "fast charger": (
        "A fast charger drives a current of {current} A into an electric car's "
        "battery for {t} minutes. Calculate the charge that flows into the "
        "battery."
    ),
}

# how each setting prints its current: to 2 sf ("0.50", "3.2"), in standard form
# to 2 sf, or as the whole number it is
_CHARGE_CURRENT_FORM = {
    "lamp": "sf",
    "phone charging": "sf",
    "indicator LED": "whole",
    "lightning stroke": "sci",
    "fast charger": "whole",
}

_CHARGE_BY_NAME = {s.name: s for s in _CHARGE_SETTINGS}

# a unit's conversion to A or s, as the memo writes it: its factor in TeX
_CHARGE_FACTOR_TEX = {
    "mA": r"10^{-3}",
    "ms": r"10^{-3}",
    "min": "60",
    "h": "3600",
}
_CHARGE_UNIT_TEX = {"min": r"\text{min}", "h": r"\text{h}"}


@registers(charge_current_time)
def template_charge_current_time(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0625 2026 May/June P42 8(b)(iii): Q = It."""
    return _charge_card(params, detail, conv)


@registers(charge_from_current)
def template_charge_from_current(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The same card over every setting of
    ``content/problems/charge_from_current.py``: the given not in A or s
    converted, then Q = It."""
    return _charge_card(params, detail, conv)


def _unit_tex(unit: str) -> str:
    return _CHARGE_UNIT_TEX.get(unit, rf"\text{{{unit}}}")


def _charge_card(params: dict, detail: str, conv: Conventions) -> ProblemCard:
    setting = params["setting"]
    units = _CHARGE_BY_NAME[setting].units
    form = _CHARGE_CURRENT_FORM[setting]
    current, t = params["current"], params["t"]
    if form == "sf":
        current_tex = _sf_tex(current, 2, conv)
    elif form == "sci":
        current_tex = _sci_tex(current, 2, conv)
    else:
        current_tex = _given_tex(current, conv)
    t_dp = _places(_CHARGE_BY_NAME[setting], "t")
    t_tex = _given_tex(t, conv, t_dp)
    current_text = _given_text(current, conv) if form == "whole" else f"${current_tex}$"
    full = []
    factors = {"current": (TO_AMPS, "A"), "t": (TO_SECONDS, "s")}
    used = {"current": current_tex, "t": t_tex}
    for key, value_tex in (("current", current_tex), ("t", t_tex)):
        table, base = factors[key]
        unit = units[key]
        if unit == base:
            continue
        plain = _plain_decimal(params[key], t_dp if key == "t" else None)
        si = _converted_tex(params[key] * table[unit], plain, conv)
        symbol = "I" if key == "current" else "t"
        full.append(
            rf"{symbol} = {value_tex}\ {_unit_tex(unit)} = {value_tex} \times "
            rf"{_CHARGE_FACTOR_TEX[unit]}\ \text{{{base}}} = {si}\ \text{{{base}}}"
        )
        used[key] = si
    full += [
        MemoLine(rf"Q = It = {used['current']} \times {used['t']}", engine=1),
        MemoLine("= " + _phys_answer(params["charge"], 2, conv, "C"), engine=1),
    ]
    return ProblemCard(
        instruction=_CHARGE_WORDS[setting].format(
            current=current_text, t=_given_text(t, conv, t_dp)
        ),
        display_math="",
        worked_steps=full if detail == "full" else full[-1:],
    )


# ── 11(b): show a planet's orbital period ──────────────────────────────────────


# what each setting prints: {r}, {v} and {shown} are math, the rest prose
_ORBIT_WORDS = {
    "planet": (
        "A planet orbits the Sun. Its average orbital radius is ${r}$ km and "
        "its average orbital speed is ${v}$ km/h. Show that its orbital period "
        "is {shown} years."
    ),
    "moon of Jupiter": (
        "A moon moves in a circular orbit around Jupiter. The radius of its orbit "
        "is ${r}$ km and its orbital speed is ${v}$ km/h. Show that the moon "
        "takes {shown} days to go once around Jupiter."
    ),
    "satellite of the Earth": (
        "A satellite moves in a circular orbit around the Earth. The radius of "
        "its orbit, measured from the centre of the Earth, is ${r}$ km and its "
        "orbital speed is ${v}$ km/s. Show that its orbital period is "
        "{shown} minutes."
    ),
}

_ORBITS = {orbit.name: orbit for orbit in _ORBIT_SETTINGS}

# the second unit's divisor as the memo writes it
_PER_TEX = {24 * 365: r"24 \times 365", 24: "24", 60: "60"}


def _given_3sf(x, conv: Conventions) -> str:
    """A given to 3 sf in math: standard form from a thousand (``4.70 \\times
    10^{4}``, as the source prints its radius and speed), positional below
    (``7.78``)."""
    if abs(x) >= 1000:
        return _sci_tex(x, 3, conv)
    return _grouped_tex(rounded_text(x, ("sf", 3)), conv)


def _sf_text(x, sf: int, conv: Conventions) -> str:
    """``x`` to ``sf`` figures in prose, with the syllabus's decimal mark and
    grouping: ``11.9`` (Cambridge), ``10,8`` and ``1 140`` (NSC)."""
    whole, _, frac = rounded_text(x, ("sf", sf)).partition(".")
    if abs(int(whole)) >= conv.group_from:
        whole = f"{int(whole):,}".replace(",", conv.group_text)
    return whole + (conv.decimal_text + frac if frac else "")


@registers(orbital_period_show)
def template_orbital_period_show(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0625 2026 May/June P42 11(b): T = 2πr / v in hours,
    then in years (``content/problems/orbital_period_show.py``)."""
    return _orbit_card(params, conv)


@registers(orbital_period_from_speed)
def template_orbital_period_from_speed(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The same card over every setting of
    ``content/problems/orbital_period_from_speed.py``: T = 2πr / v in the unit
    that gives, then in the unit shown."""
    return _orbit_card(params, conv)


def _orbit_card(params: dict, conv: Conventions) -> ProblemCard:
    orbit = _ORBITS[params["setting"]]
    r, v = _given_3sf(params["r"], conv), _given_3sf(params["v"], conv)
    shown = _sf_tex(params["years_shown"], 3, conv)
    first = _phys_answer(params["hours"], 3, conv, orbit.first)
    second = _sf_tex(params["years"], 4, conv)
    full = [
        MemoLine(r"T = \frac{2\pi r}{v}", hand=1),
        MemoLine(rf"= \frac{{2\pi \times {r}}}{{{v}}} = {first}", engine=1),
        MemoLine(
            rf"= \frac{{{_sf_tex(params['hours'], 5, conv)}\ldots}}"
            rf"{{{_PER_TEX[orbit.per]}}}"
            rf" = {second}\ldots \approx {shown}\ \text{{{orbit.second}}}",
            engine=1,
        ),
    ]
    return ProblemCard(
        instruction=_ORBIT_WORDS[orbit.name].format(
            r=r, v=v, shown=_sf_text(params["years_shown"], 3, conv)
        ),
        display_math="",
        worked_steps=full,
    )


# ── 11(c)(ii): Hubble's law ─────────────────────────────────────────────────────


@registers(hubble_recession_speed)
def template_hubble_recession_speed(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0625 2026 May/June P42 11(c)(ii): the distance in
    metres, then v = H₀d (``content/problems/hubble_recession_speed.py``). The
    light-year in metres is the student's to know, as in the source; the memo
    gives it."""
    return _hubble_card(params, detail, conv, light_year_given=False)


@registers(hubble_law_speed)
def template_hubble_law_speed(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The same card in every unit of ``content/problems/hubble_law_speed.py``:
    light-years to metres first, or v = H₀d straight from metres or megaparsecs."""
    return _hubble_card(params, detail, conv)


def _hubble_card(
    params: dict, detail: str, conv: Conventions, *, light_year_given: bool = True
) -> ProblemCard:
    """The card for v = H₀d in the setting's unit. A distance in light-years
    prints the light-year in metres when ``light_year_given``."""
    setting = params["setting"]
    d_value = params["mantissa"] * 10 ** params["exponent"]
    h0 = rf"{conv.num_tex('2.2')} \times 10^{{-18}}"
    if setting == "megaparsecs":
        d, d_text = _given_tex(d_value, conv), _given_text(d_value, conv)
        full = [
            MemoLine(rf"v = H_0 d = 70 \times {d}", engine=1),
            MemoLine("= " + _phys_answer(params["speed"], 2, conv, "km/s"), engine=1),
        ]
        instruction = (
            f"Astronomers measure the distance to a galaxy as {d_text} megaparsecs "
            f"(Mpc). Taking the Hubble constant $H_0$ as 70 km/s per Mpc, "
            f"calculate the speed at which the galaxy is moving away from the "
            f"Earth, in km/s."
        )
    elif setting == "metres":
        d = _sci_tex(d_value, 2, conv)
        full = [
            MemoLine(rf"v = H_0 d = {h0} \times {d}", engine=1),
            MemoLine("= " + _phys_answer(params["speed"], 2, conv, "m/s"), engine=1),
        ]
        instruction = (
            f"A galaxy is ${d}$ m from the Earth. The Hubble constant $H_0$ is "
            f"${h0}$ per second. Calculate the speed at which the galaxy is moving "
            f"away from the Earth, in m/s."
        )
    else:  # light-years, the source's
        d = _sci_tex(d_value, 2, conv)
        ly = rf"{conv.num_tex('9.5')} \times 10^{{15}}"
        metres = _sci_exact(params["metres"], conv) + r"\ \text{m}"
        full = [
            rf"d = {d} \times {ly} = {metres}"
            r" \quad \text{(the exam expects 1 light-year from memory)}",
            MemoLine(rf"v = H_0 d = {h0} \times {d} \times {ly}", engine=1),
            MemoLine("= " + _phys_answer(params["speed"], 2, conv, "m/s"), engine=1),
        ]
        given = f", and 1 light-year is ${ly}$ m" if light_year_given else ""
        instruction = (
            f"A galaxy is ${d}$ light-years from the Earth. The Hubble constant "
            f"$H_0$ is ${h0}$ per second{given}. Calculate the speed at which the "
            f"galaxy is moving away from the Earth, in m/s."
        )
    return ProblemCard(
        instruction=instruction,
        display_math="",
        worked_steps=full if detail == "full" else full[-1:],
    )
