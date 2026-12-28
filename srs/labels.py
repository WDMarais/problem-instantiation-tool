"""
Plain words for each skill in the programme, for a reader who doesn't know the op
catalogues: what the step is, as a teacher would name it. Plain text (no maths
markup), so a label can go anywhere on a page.

``label`` is loud: a skill the programme reaches without a label here is a
``MissingSkillLabelError``, never its raw id shown in its place.
"""

from __future__ import annotations

from problem_instantiation_tool.exceptions import ProblemEngineError


class MissingSkillLabelError(ProblemEngineError):
    """A skill has no plain-words label, so the page would show its raw id."""


LABELS: dict[str, str] = {
    # sequences
    "sequences.common_difference": "find the common difference d",
    "sequences.arith_general_term": "write Tₙ = a + (n − 1)d",
    "sequences.arith_term": "work out a term of an arithmetic sequence",
    "sequences.which_term": "solve for n: which term has a given value",
    "sequences.ratio_of": "find the common ratio r",
    "sequences.geo_general_term": "write Tₙ = a·rⁿ⁻¹",
    "sequences.geo_term": "work out a term of a geometric sequence",
    # points and lines
    "lines.length": "distance between two points",
    "lines.gradient": "gradient between two points",
    "lines.inclination": "angle of inclination from a gradient",
    "lines.angle_between_inclinations": "angle between two lines, from inclinations",
    "lines.angle_at_centre": "angle at the centre = 2 × angle at the circle",
    "lines.intercept": "y-intercept from a point and a gradient",
    "lines.line": "write the line y = mx + c",
    "lines.perpendicular": "perpendicular gradient (m₁ × m₂ = −1)",
    "lines.right_triangle_area": "area of a right-angled triangle",
    "lines.midpoint_coords": "midpoint of two points",
    # hyperbola
    "hyperbola.read_asymptotes": "read the asymptotes off the equation",
    "hyperbola.intersect": "where the asymptotes cross",
    "hyperbola.substitute": "substitute x into f",
    "hyperbola.line_through": "line through a point with a given gradient",
    "hyperbola.solve_zero": "solve f(x) = 0",
    "hyperbola.sign_region": "where f(x) is positive or negative",
    "hyperbola.minimise_distance": "nearest point to the centre: offset √a",
    "hyperbola.point_on_branch": "coordinates of that point",
    "hyperbola.identify_transformation": "name the transformation from f to h",
    "hyperbola.image": "a point's image under the transformation",
    "hyperbola.distance": "distance between a point and its image",
    "hyperbola.p_from_excluded_x": "p from the x-value the domain leaves out",
    "hyperbola.centre_on_axis": "q from the axis of symmetry",
    "hyperbola.a_from_point": "a from a point on the graph",
    "hyperbola.write_f": "write out f",
    # parabola
    "parabola.a_from_vertex_and_point": "a from the turning point and another point",
    "parabola.write_vertex_form": "write f(x) = a(x − p)² + q",
    "parabola.expand_vertex_form": "expand to f(x) = ax² + bx + c",
    "parabola.turning_x": "x-value of the turning point",
    "parabola.extreme_value": "minimum or maximum value",
    "parabola.shift_no_real_roots": "shift so there are no real roots",
    "parabola.reflect_in_horizontal": "reflect in a horizontal line",
    # one-variable statistics
    "stats.mode": "mode",
    "stats.median": "median",
    "stats.lower_half": "lower quartile",
    "stats.upper_half": "upper quartile",
    "stats.data_range": "range",
    "stats.pct_above": "percentage above a value",
}


def label(skill: str) -> str:
    """The skill in plain words."""
    try:
        return LABELS[skill]
    except KeyError:
        raise MissingSkillLabelError(f"no plain-words label for {skill!r}") from None
