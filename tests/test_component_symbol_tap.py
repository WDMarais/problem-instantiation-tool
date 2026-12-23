"""
``component_symbol_tap`` (0625 2026 May/June P42 8(b)(i)): name the component a
circuit symbol stands for.

The generator's answer is never trusted: the printed symbol is read here from its
own drawing (boxes, circles and their letters, triangles, arrows, plates, contact
dots), by the rules a student uses, and every option is marked by the engine.
The F1 predicate is exercised both ways. Numbers only: the words are ours.
"""

import re

import pytest

from content.problems.component_symbol_tap import COMPONENTS, component_symbol_tap
from content.scope.component_symbol_tap import component_symbol_tap_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from render.circuit_symbols import UnknownSymbolError, symbol_svg

_SEEDS = range(120)
P = component_symbol_tap


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _marks(inst, pick):
    attempt = SolutionAttempt(steps=[SubmittedStep(value=[pick])])
    return inst.verifier.rate(attempt).marks_awarded


def _attrs(tag: str) -> dict[str, str]:
    return dict(re.findall(r'([\w-]+)="([^"]*)"', tag))


def _read(svg: str) -> str:
    """The component a symbol shows, from what is drawn."""
    lines = [_attrs(t) for t in re.findall(r"<line [^>]*>", svg)]
    rects = [_attrs(t) for t in re.findall(r"<rect [^>]*>", svg)]
    circles = [_attrs(t) for t in re.findall(r"<circle [^>]*>", svg)]
    polygons = [_attrs(t) for t in re.findall(r"<polygon [^>]*>", svg)]
    letters = re.findall(r"<text [^>]*>([^<]*)</text>", svg)
    dots = [c for c in circles if float(c["r"]) < 5]
    rings = [c for c in circles if float(c["r"]) >= 5]
    arrowheads = [p for p in polygons if p["fill"] != "none"]
    triangles = [p for p in polygons if p["fill"] == "none"]
    plates = [ln for ln in lines if ln["x1"] == ln["x2"]]
    thick = [ln for ln in plates if float(ln["stroke-width"]) > 3]

    if len(dots) == 2:
        return "switch"
    if thick and not rects:
        return "cell" if len(thick) == 1 else "battery"
    if triangles:
        return "diode" if not arrowheads else "light-emitting diode"
    if rings and not rects:
        names = {"M": "motor", "G": "generator", "A": "ammeter", "V": "voltmeter"}
        if letters:
            return names[letters[0]]
        crossing = [ln for ln in lines if ln["x1"] != ln["x2"] and ln["y1"] != ln["y2"]]
        assert len(crossing) == 2
        return "lamp"
    (box,) = rects
    x0, w = float(box["x"]), float(box["width"])
    if rings:
        return "light-dependent resistor"
    inside = [ln for ln in plates if x0 < float(ln["x1"]) < x0 + w]
    if inside:
        return "heater"
    through = [
        ln
        for ln in lines
        if ln["y1"] == ln["y2"]
        and float(min(ln["x1"], ln["x2"], key=float)) < x0
        and float(max(ln["x1"], ln["x2"], key=float)) > x0 + w
    ]
    if through:
        return "fuse"
    if arrowheads:
        return "variable resistor"
    slants = [ln for ln in lines if ln["x1"] != ln["x2"] and ln["y1"] != ln["y2"]]
    return "thermistor" if slants else "fixed resistor"


@pytest.mark.parametrize("name", COMPONENTS)
def test_each_symbol_reads_as_its_component(name):
    assert _read(symbol_svg(name)) == name


def test_an_undrawn_symbol_is_refused():
    with pytest.raises(UnknownSymbolError):
        symbol_svg("relay coil")


@pytest.mark.parametrize("seed", _SEEDS)
def test_only_the_drawn_component_earns_the_mark(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    card = _card(inst.params)
    shown = _read(card.graph_svg)
    html = card.response.question_html("8(b)(i)")
    options = re.findall(r'class="tap-opt"[^>]*>([^<]*)</button>', html)
    assert len(options) == len(set(options)) == 4
    assert shown in options
    for o in options:
        assert _marks(inst, o) == (o == shown), (seed, o)
    assert card.worked_steps[0] == f"<b>{shown}</b>"


def test_every_component_is_drawn_at_some_seed():
    drawn = {_eng().instantiate(P.id, seed=s).params["component"] for s in range(400)}
    assert drawn == set(COMPONENTS)
    assert "fuse" in drawn  # the source's case


def test_a_box_symbol_is_offered_among_box_names():
    """A resistor-like symbol's distractors are the other resistor-like names."""
    boxes = {
        "fixed resistor",
        "variable resistor",
        "thermistor",
        "light-dependent resistor",
        "fuse",
        "heater",
    }
    for s in _SEEDS:
        blank = _eng().instantiate(P.id, seed=s).params["blanks"][0]
        if blank["accepted"][0] in boxes:
            assert set(blank["options"]) <= boxes, (s, blank)


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    assert component_symbol_tap_in_scope(_eng().instantiate(P.id, seed=seed)) == []


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {**params, "blanks": [dict(params["blanks"][0])]}
    change(params, params["blanks"][0])
    return _eng().instantiate(P.id, params=params)


def _draw_another(p, b):
    """The symbol changed to one that is offered but not accepted."""
    p["component"] = next(o for o in b["options"] if o not in b["accepted"])


@pytest.mark.parametrize(
    "change",
    [
        _draw_another,
        lambda p, b: b.update(
            options=[*b["accepted"], "relay coil", "fuse", "lamp"]
            if b["accepted"] != ["fuse"]
            else [*b["accepted"], "relay coil", "cell", "lamp"]
        ),
        lambda p, b: b.update(
            options=[
                *b["accepted"],
                *(o for o in b["options"] if o not in b["accepted"]),
            ][:3]
        ),
        lambda p, b: p.update(component="relay coil"),
        lambda p, b: b.update(multi=True),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert component_symbol_tap_in_scope(_broken(change)) != []


def test_a_name_not_offered_is_refused_by_the_engine():
    from problem_instantiation_tool.choices import ChoiceSpecError

    with pytest.raises(ChoiceSpecError):
        _broken(lambda p, b: b.update(options=["cell", "lamp", "motor", "diode"]))
