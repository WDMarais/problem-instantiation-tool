"""
Physics drawing templates: items answered by drawing on a setup figure and marked
against the memo's points (``worksheets.items.Drawn``), for Cambridge IGCSE
Physics 0625 Paper 4. The points are ours; the student ticks the ones their
drawing makes.
"""

from __future__ import annotations

from fractions import Fraction

from content.problems.decay_curve_draw import decay_curve_draw, mass_text, year_tex
from content.problems.field_lines_draw import LINES, field_lines_draw
from content.problems.ray_diagram_draw import ray_diagram_draw
from render.decay_curve import decay_axes_svg, decay_curve_svg
from render.field_lines import charged_plates_answer_svg, charged_plates_setup_svg
from render.ray_diagram import ray_diagram_answer_svg, ray_diagram_setup_svg
from worksheets.cards import MemoLine, ProblemCard
from worksheets.conventions import NSC, Conventions
from worksheets.items import Drawn
from worksheets.registration import registers

_DECAY_AXES = ("time (years)", "mass (µg)")


def _decay_setup(params: dict) -> str:
    return decay_axes_svg(
        params["mass"], params["half_life"], params["span"], _DECAY_AXES
    )


def _decay_model(params: dict) -> str:
    return decay_curve_svg(
        params["mass"], params["half_life"], params["span"], _DECAY_AXES
    )


@registers(decay_curve_draw)
def template_decay_curve_draw(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Sketch how the mass of carbon-14 in a dead tree falls (0625 2026 May/June
    P42 9(a)(ii)). The memo halves the mass twice, then gives the three points, a
    mark each, beside the model curve."""
    drawn = Drawn.of(
        params,
        decay_curve_draw.verifier_spec,
        setup=_decay_setup,
        model=_decay_model,
        working_mm=16,
    )
    mass, life = params["mass"], params["half_life"]
    half, quarter = (mass_text(Fraction(mass, 2**n)) for n in (1, 2))
    return ProblemCard(
        instruction=(
            f"A tree holds ${mass}$ µg of carbon-14 at the moment it dies, and takes "
            f"in no more. The half-life of carbon-14 is ${year_tex(life)}$ years. On "
            "the axes, sketch the graph of the mass of carbon-14 in the tree over the "
            f"next ${year_tex(params['span'])}$ years. Show your working, and for one "
            "point on your graph write its values on both axes."
        ),
        display_math="",
        worked_steps=[
            MemoLine(
                f"The mass halves every ${year_tex(life)}$ years: ${mass}$ µg, then "
                f"${half}$ µg after ${year_tex(life)}$ years, then ${quarter}$ µg "
                f"after ${year_tex(2 * life)}$ years.",
                prose=True,
            ),
            *drawn.memo_lines(),
        ],
        graph_svg=drawn.setup_svg,
        memo_svg=drawn.model_svg,
        response=drawn,
    )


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
