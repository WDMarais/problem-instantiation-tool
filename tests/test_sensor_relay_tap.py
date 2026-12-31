"""
``sensor_relay_tap`` (0625 2026 May/June P42 8(b)(i) and (ii)): name component X in
a sensor and relay circuit, then complete why the lamp comes on.

The generator's answers are never trusted. X is read off the printed diagram by its
shape. The chain is worked numerically from the circuit as drawn: a 6 V supply, X, a
100 Ω coil and the sensor in series, with the sensor's resistance before and after
the printed change (an NTC thermistor 2 kΩ cold, 500 Ω warm; an LDR 10 kΩ dim, 1 kΩ
bright). The coil's field goes with its current. Every pick is marked by the engine.
The F1 predicate is exercised both ways. Numbers only: the words are ours.
"""

import itertools
import re

import pytest

from content.problems.sensor_relay_tap import sensor_relay_tap
from content.scope.sensor_relay_tap import sensor_relay_tap_in_scope
from problem_instantiation_tool.choices import ChoiceSpecError
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from render.circuit import sensor_relay_svg
from render.circuit_symbols import UnknownSymbolError

_SEEDS = range(60)
P = sensor_relay_tap
_V, _COIL = 6.0, 100.0
# the sensor → its resistance before and after the printed change, in ohms
_BEFORE_AFTER = {"thermistor": (2000.0, 500.0), "LDR": (10_000.0, 1000.0)}
_X_OHMS = {"fuse": 0.1, "fixed resistor": 50.0, "variable resistor": 50.0}


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _attrs(tag: str) -> dict[str, str]:
    return dict(re.findall(r'([\w-]+)="([^"]*)"', tag))


def _at(svg: str, place: str) -> str:
    """What is drawn at one place of the circuit."""
    return re.search(rf'<g data-at="{place}"[^>]*>(.*?)</g>', svg)[1]


def _read_box(drawn: str) -> str:
    """The component a boxed symbol shows, by the rules a student uses."""
    (box,) = [_attrs(t) for t in re.findall(r"<rect [^>]*>", drawn)]
    lines = [_attrs(t) for t in re.findall(r"<line [^>]*>", drawn)]
    if "<circle" in drawn:
        return "light-dependent resistor"
    x0, x1 = float(box["x"]), float(box["x"]) + float(box["width"])
    for ln in lines:
        flat = ln["y1"] == ln["y2"]
        if flat and float(ln["x1"]) < x0 and float(ln["x2"]) > x1:
            return "fuse"
    if "<polygon" in drawn:
        return "variable resistor"
    slants = [ln for ln in lines if ln["x1"] != ln["x2"] and ln["y1"] != ln["y2"]]
    return "thermistor" if slants else "fixed resistor"


def _options(subpart) -> list[list[str]]:
    html = subpart.response.question_html("8(b)")
    rows = re.findall(r'class="tap-row".*?</div></div>', html)
    return [re.findall(r'class="tap-opt"[^>]*>([^<]*)</button>', r) for r in rows]


def _solve(card) -> tuple[str, list[str]]:
    """X's name off the diagram, and the five words from the circuit's numbers."""
    x = _read_box(_at(card.graph_svg, "X"))
    html = card.subparts[1].response.question_html("8(b)(ii)")
    sensor = re.search(r"of the (thermistor|LDR)", html)[1]
    before, after = _BEFORE_AFTER[sensor]
    pd = []  # across each component, before and after
    for ohms in (before, after):
        i = _V / (ohms + _COIL + _X_OHMS[x])
        pd.append({"relay coil": i * _COIL, sensor: i * ohms, "supply": _V})
    offered = _options(card.subparts[1])[2]
    (gains,) = [name for name in offered if pd[1][name] > pd[0][name] + 1e-9]
    change = "decreases" if after < before else "increases"
    field = "gets stronger" if pd[1]["relay coil"] > pd[0]["relay coil"] else "weaker"
    # a stronger coil pulls the relay's switch closed, completing the lamp's circuit
    return x, ["resistance", change, gains, field, "switch"]


def _marks(inst, name, words):
    steps = [SubmittedStep(value=[name]), SubmittedStep(value=words)]
    rating = inst.verifier.rate(SolutionAttempt(steps=steps))
    return tuple(s.marks_awarded for s in rating.steps)


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_pick_is_marked_as_an_independent_solve_marks_it(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    card = _card(inst.params)
    x, want = _solve(card)
    (names,) = _options(card.subparts[0])
    assert len(set(names)) == 4 and x in names
    for name in names:
        assert _marks(inst, name, want) == (int(name == x), 3), (seed, name)
    # the source's marks: resistance with its change, the coil with its field, the
    # switch; half a pair earns nothing
    for picks in itertools.product(*_options(card.subparts[1])):
        ok = [p == w for p, w in zip(picks, want)]
        marks = (ok[0] and ok[1]) + (ok[2] and ok[3]) + ok[4]
        assert _marks(inst, x, list(picks)) == (1, marks), (seed, picks)


@pytest.mark.parametrize("seed", _SEEDS)
def test_the_diagram_shows_the_sensor_the_card_names(seed):
    card = _card(_eng().instantiate(P.id, seed=seed).params)
    shown = _read_box(_at(card.graph_svg, "sensor"))
    assert shown in card.instruction
    (names,) = _options(card.subparts[0])
    assert shown not in names
    assert ("temperature" if shown == "thermistor" else "light") in card.subparts[
        1
    ].instruction


def test_the_memo_has_a_line_and_a_tick_for_each_mark():
    card = _card(_eng().instantiate(P.id, seed=1).params)
    name, why = (sp.memo_steps for sp in card.subparts)
    assert [line.engine for line in name] == [1]
    assert [line.engine for line in why] == [1, 1, 1, 0]
    assert "<b>resistance</b>" in why[0] and "<b>decreases</b>." in why[0]


def test_both_sensors_and_every_x_are_drawn():
    drawn = {
        (p["sensor"], p["x"])
        for p in (_eng().instantiate(P.id, seed=s).params for s in range(120))
    }
    assert drawn == set(itertools.product(("thermistor", "ldr"), _X_OHMS))


def test_the_diagram_does_not_say_what_x_is():
    svg = sensor_relay_svg("thermistor", "fuse")
    assert "fuse" not in svg and "thermistor" not in svg


def test_a_component_with_no_symbol_is_refused():
    with pytest.raises(UnknownSymbolError):
        sensor_relay_svg("thermistor", "flux capacitor")


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    assert sensor_relay_tap_in_scope(_eng().instantiate(P.id, seed=seed)) == []


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {k: [dict(b) for b in v] if k in _PARTS else v for k, v in params.items()}
    change(params)
    return _eng().instantiate(P.id, params=params)


_PARTS = ("component", "why")


def _offer_the_sensor(p):
    named = {"thermistor": "thermistor", "ldr": "light-dependent resistor"}
    p["component"][0]["options"] = [
        p["x"],
        named[p["sensor"]],
        *[o for o in p["component"][0]["options"] if o != p["x"]][:2],
    ]


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p.update(sensor="diode"),
        lambda p: p.update(x="switch"),  # drawn open, it keeps the lamp off
        lambda p: p["why"][1].update(accepted=["increases"]),
        lambda p: p["why"][3].update(accepted=["gets weaker"]),
        lambda p: p["why"][4].update(options=[*p["why"][4]["options"], "coil"]),
        _offer_the_sensor,
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert sensor_relay_tap_in_scope(_broken(change)) != []


def test_a_missing_gap_is_refused_by_the_engine():
    with pytest.raises(ChoiceSpecError):
        _broken(lambda p: p.update(why=p["why"][1:]))
