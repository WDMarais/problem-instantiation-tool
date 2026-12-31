"""
Physics drawing templates: items answered by drawing on a setup figure and marked
against the memo's points (``worksheets.items.Drawn``), for Cambridge IGCSE
Physics 0625 Paper 4. The points are ours; the student ticks the ones their
drawing makes.
"""

from __future__ import annotations

from content.problems.decay_curve_draw import (
    decay_curve_draw,
    halvings,
    number_tex,
)
from content.problems.decay_curve_sketch import DECAYS, decay_curve_sketch
from content.problems.field_lines_draw import LINES, field_lines_draw
from content.problems.ray_diagram_draw import ray_diagram_draw
from render.decay_curve import decay_axes_svg, decay_curve_svg
from render.field_lines import charged_plates_answer_svg, charged_plates_setup_svg
from render.ray_diagram import ray_diagram_answer_svg, ray_diagram_setup_svg
from worksheets.cards import MemoLine, ProblemCard
from worksheets.conventions import NSC, Conventions
from worksheets.items import Drawn
from worksheets.registration import registers

_DECAY_BY_NAME = {d.setting.name: d for d in DECAYS}

# each setting's opening sentence, its isotope, and what the graph is of
_DECAY_WORDS = {
    "tree": (
        "A tree holds {amount} of carbon-14 at the moment it dies, and takes in no "
        "more.",
        "carbon-14",
        "the mass of carbon-14 in the tree",
    ),
    "volcanic ash": (
        "Volcanic ash buries a dinosaur. A sample of the ash holds {amount} of "
        "potassium-40 when it settles, and takes in no more.",
        "potassium-40",
        "the mass of potassium-40 in the sample",
    ),
    "basement air": (
        "A sample of air from the basement of a building is sealed in a tank. It "
        "holds {amount} of radon-222, and no more can get in.",
        "radon-222",
        "the number of radon-222 atoms in the tank",
    ),
    "meteorite": (
        "A meteorite holds {amount} of uranium-238 when it forms, and takes in no "
        "more.",
        "uranium-238",
        "the mass of uranium-238 in the meteorite",
    ),
    "supernova": (
        "The cloud of debris from an exploded star holds {amount} of cobalt-56, and "
        "no more is being made.",
        "cobalt-56",
        "the mass of cobalt-56 in the cloud",
    ),
    "space probe": (
        "A space probe is launched with {amount} of plutonium-238 in its power source.",
        "plutonium-238",
        "the mass of plutonium-238 in the power source",
    ),
    "hospital": (
        "A hospital receives a sealed bottle of medicine that holds {amount} of "
        "iodine-131.",
        "iodine-131",
        "the mass of iodine-131 in the bottle",
    ),
    "smoke detector": (
        "A new smoke detector holds {amount} of americium-241.",
        "americium-241",
        "the mass of americium-241 in the detector",
    ),
}

# the amount's axis where its unit isn't one to put in brackets as it stands
_AMOUNT_AXIS = {
    "basement air": "atoms (millions)",
    "supernova": "mass (thousands of Earth masses)",
}


_UNBROKEN = '<span style="white-space:nowrap">{}</span>'


def _decay_axes(params: dict) -> tuple:
    """What both of a decay curve's figures are drawn from: the start, the
    half-life, the end of the time axis, and the axes' names."""
    units = _DECAY_BY_NAME[params["setting"]].setting.units
    amount = _AMOUNT_AXIS.get(params["setting"], f"mass ({units['amount']})")
    names = (f"time ({units['span']})", amount)
    given = (float(params[k]) for k in ("amount", "half_life", "span"))
    return (*given, names)


def _decay_card(problem, params: dict) -> ProblemCard:
    drawn = Drawn.of(
        params,
        problem.verifier_spec,
        setup=lambda p: decay_axes_svg(*_decay_axes(p)),
        model=lambda p: decay_curve_svg(*_decay_axes(p)),
        working_mm=16,
    )
    decay = _DECAY_BY_NAME[params["setting"]]
    opening, isotope, graphed = _DECAY_WORDS[params["setting"]]
    unit, time = decay.setting.units["amount"], decay.setting.units["span"]

    def amount(x) -> str:
        return f"${number_tex(x)}$ {unit}"

    def after(t) -> str:
        return f"${number_tex(t)}$ {time}"

    start, life = params["amount"], params["half_life"]
    steps = "".join(
        f", then {amount(left)} after {after(t)}" for t, left in halvings(start, life)
    )
    noun = "number of atoms" if decay.axis == "atoms" else decay.axis
    question = (
        f"{opening.format(amount=amount(start))} The half-life of {isotope} is "
        f"{after(life)}. On the axes, sketch the graph of {graphed} over the next "
        f"{after(params['span'])}. Show your working, and for one point on your "
        "graph write its values on both axes."
    )
    return ProblemCard(
        # a browser may break a line at the hyphen, leaving "potassium-" alone
        instruction=question.replace(isotope, _UNBROKEN.format(isotope)),
        display_math="",
        worked_steps=[
            MemoLine(
                f"The {noun} halves every {after(life)}: {amount(start)}{steps}.",
                prose=True,
            ),
            *drawn.memo_lines(),
        ],
        graph_svg=drawn.setup_svg,
        memo_svg=drawn.model_svg,
        response=drawn,
    )


@registers(decay_curve_draw)
def template_decay_curve_draw(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Sketch how the mass of carbon-14 in a dead tree falls (0625 2026 May/June
    P42 9(a)(ii)). The memo halves the mass twice, then gives the three points, a
    mark each, beside the model curve."""
    return _decay_card(decay_curve_draw, params)


@registers(decay_curve_sketch)
def template_decay_curve_sketch(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The same card over every setting of
    ``content/problems/decay_curve_sketch.py``."""
    return _decay_card(decay_curve_sketch, params)


def _ray_setup(params: dict) -> str:
    return ray_diagram_setup_svg(params["u"], params["f"], params["height"])


def _ray_model(params: dict) -> str:
    return ray_diagram_answer_svg(params["u"], params["f"], params["height"])


@registers(ray_diagram_draw)
def template_ray_diagram_draw(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Draw two rays through a converging lens to find an image (0625 2026
    May/June P42 6(b)). The memo gives the three rays, of which two count, the
    image, and what a wrong extra ray costs, beside the model drawing."""
    drawn = Drawn.of(
        params, ray_diagram_draw.verifier_spec, setup=_ray_setup, model=_ray_model
    )
    return ProblemCard(
        instruction=(
            "An object O stands in front of a converging lens, with a focal point F "
            "marked on each side. Use two rays from the top of O to find its image, "
            "then draw the image and label it I."
        ),
        display_math="",
        worked_steps=[
            *drawn.memo_lines(),
            MemoLine(
                "<i>If you drew an extra ray and it is wrong, take off one of the ray "
                "marks.</i>",
                prose=True,
            ),
        ],
        graph_svg=drawn.setup_svg,
        memo_svg=drawn.model_svg,
        response=drawn,
    )


def _plates_setup(params: dict) -> str:
    return charged_plates_setup_svg(params["positive"])


def _plates_model(params: dict) -> str:
    return charged_plates_answer_svg(params["positive"], LINES)


@registers(field_lines_draw)
def template_field_lines_draw(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Draw the electric field between two charged plates (0625 2026 May/June P42
    8(a)(ii)). The memo gives the pattern and the direction, a mark each, beside
    the model drawing."""
    drawn = Drawn.of(
        params,
        field_lines_draw.verifier_spec,
        setup=_plates_setup,
        model=_plates_model,
    )
    return ProblemCard(
        instruction=(
            "Two parallel metal plates carry opposite charges. Draw four lines in the "
            "gap to represent the electric field there, and mark which way it points."
        ),
        display_math="",
        worked_steps=drawn.memo_lines(),
        graph_svg=drawn.setup_svg,
        memo_svg=drawn.model_svg,
        response=drawn,
    )
