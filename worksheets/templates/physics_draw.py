"""
Physics drawing templates: items answered by drawing on a setup figure and marked
against the memo's points (``worksheets.items.Drawn``), for Cambridge IGCSE
Physics 0625 Paper 4. The points are ours; the student ticks the ones their
drawing makes.
"""

from __future__ import annotations

from fractions import Fraction

from content.problems.decay_curve_draw import decay_curve_draw, mass_text, year_tex
from render.decay_curve import decay_axes_svg, decay_curve_svg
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
