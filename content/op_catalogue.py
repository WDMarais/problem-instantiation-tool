"""
The op catalogue: every operation a problem model's moves can name, with what it does
in one line. Served at ``GET /api/ops``.

An op lives in a table. A step cluster's table is ``content.steps.<cluster>.OPS``; a
problem with ops of its own has a table in ``content.problems.<module>.OPS``, which may
also copy or merge cluster ops. An op's id is ``<table>.<name>`` (``lines.gradient``),
because a name alone is not unique: ``expand``, ``derivative`` and fifteen others are
in more than one cluster, each meaning its own cluster's object. An op a problem copies
from a cluster keeps the cluster's id (found by identity, not by name).

**Op ids and the prerequisite graph (content/graph/) are separate vocabularies.** The
graph's node ids are the corpus tags' op names (``solve.zero_product``, dotted and
general across topics) or ids of our own for moves the corpus never tags; an op is one
computation inside a model, named in its cluster's terms. No op id is a node id (a test
pins that). The only link today is indirect: a node's ``probes`` name problem ids, and
a problem's model names its ops. Unifying the two is a decision of its own, not made
here.

The meanings are written out below, not read off comments or docstrings: they are what
we tell an outside reader an op does, so they are held to one plain line, and an op
without one is an error (``OpCatalogueError``), not a gap.
"""

from __future__ import annotations

import importlib
import pkgutil
from dataclasses import dataclass
from functools import lru_cache

import content.problems
import content.steps
from problem_instantiation_tool.exceptions import ProblemEngineError


class OpCatalogueError(ProblemEngineError):
    """The catalogue and the op tables disagree: an op with no meaning, a meaning for
    an op that does not exist, or a meaning that is not one short line."""


MAX_MEANING_CHARS = 160

# what /api/ops says about the graph; the module docstring has the reasoning
GRAPH_RELATION = (
    "Op ids and the prerequisite graph's node ids are separate vocabularies: no op "
    "id is a node id. A node names a move in the corpus tags' terms "
    "(solve.zero_product); an op is one computation inside a problem model. The "
    "link today is indirect: a node lists problem ids that probe it, and each "
    "problem's model names its ops."
)

MEANINGS: dict[str, str] = {
    # ── circle ────────────────────────────────────────────────────────────────
    "circle.meets_line": "the x-values where a line y = mx + c cuts the circle",
    "circle.pick_x": "the left or right one of two x-values, as the figure names it",
    "circle.other_x": "of two x-values, the one that is not the given one",
    "circle.diameter_end": (
        "the far end of the diameter through a point: the centre is its midpoint"
    ),
    "circle.common_chord": (
        "the line through the two points where the circle meets the circle on AC as "
        "diameter"
    ),
    "circle.constant_effect": (
        "what adding or taking k from (x − a)² + (y − b)² does to r²"
    ),
    "circle.tangent_radius_angle": (
        "a tangent is perpendicular to the radius at its point of contact"
    ),
    "circle.grow_radius": "a radius made larger by a given amount",
    "circle.inside_or_outside": (
        "whether a point lies inside, on or outside a circle, by its distance from "
        "the centre"
    ),
    "circle.isosceles_base_angle": (
        "two radii make an isosceles triangle: its base angle from the apex angle"
    ),
    "circle.complete_square": (
        "the centre and r² from the general form, by completing the square in x and "
        "in y"
    ),
    "circle.radius": "the radius from r²",
    "circle.touch_internally": (
        "where a circle slid along the x-axis comes to touch a larger one from inside"
    ),
    "circle.write_circle": (
        "the circle with a given centre and r², written as its = 0 side"
    ),
    "circle.centre_height": (
        "the centre's height from the lowest point's y and the half-chord"
    ),
    "circle.shift_gap": (
        "the gap between the y-axis and a circle once its centre has moved along the "
        "x-axis"
    ),
    "circle.apex_angle": (
        "the angle where two tangents below the circle meet, from their inclinations"
    ),
    # ── codes ─────────────────────────────────────────────────────────────────
    "codes.without": "a pool's size once the listed symbols are taken out",
    "codes.one_fewer": (
        "a slot that may not repeat the symbol already used from its pool"
    ),
    "codes.digits_that": (
        "how many digits a rule allows: odd, even, prime or more than k"
    ),
    "codes.slot_count": "the counting principle: one choice per slot, multiplied",
    "codes.pct_increase": "by what percentage a new count exceeds an old one, exact",
    # ── compounding ───────────────────────────────────────────────────────────
    "compounding.growth": "A/P: what each rand grew to",
    "compounding.monthly": "the rate per month, i = (A/P)^(1/n) − 1",
    "compounding.nominal": (
        "the nominal annual rate r = 1200·i as a percentage, exact and to 1 dp"
    ),
    "compounding.effective": (
        "the effective annual rate (1 + r/1200)¹² − 1 from a nominal rate r"
    ),
    # ── counting ──────────────────────────────────────────────────────────────
    "counting.arrangements": "n distinct objects in a line: n!",
    "counting.pair_positions": (
        "how many ways a pair with a given gap between them can sit in a line of n"
    ),
    "counting.favourable": (
        "arrangements with the pair so placed: positions × 2 for its order × (n − 2)!"
    ),
    "counting.probability": "n(E)/n(S), exact",
    "counting.ordered_block": (
        "two of n kept side by side in a fixed order: one unit, so (n − 1)!"
    ),
    "counting.ordered_gap_positions": (
        "the places for an ordered pair with at least a given number of others between"
    ),
    "counting.ordered_favourable": (
        "arrangements with the ordered pair so placed: places × (n − 2)!"
    ),
    # ── cubic (and any polynomial) ────────────────────────────────────────────
    "cubic.derivative": "f′, expanded",
    "cubic.expand": "a cubic multiplied out: its four coefficients",
    "cubic.evaluate": "f at a given value of its letter",
    "cubic.zeros": "every real zero of f",
    "cubic.only_zero": "the one real zero of f",
    "cubic.zero_between": "the one zero of f strictly between two values",
    "cubic.solve_equal": "where f takes a given value",
    "cubic.other_zero": "of a list of roots, the one that is not the known one",
    "cubic.in_order": "two turning points' x-values, left first",
    "cubic.only_positive": "the one positive root",
    "cubic.undo_derivative": "the polynomial whose derivative is f and which is 0 at 0",
    "cubic.points_on": "the points (x; f(x)) at each of a list of x-values",
    "cubic.classify": (
        "the second-derivative test at each stationary x: local maximum or minimum"
    ),
    "cubic.concavity_at": "concave up or down at a point, by the sign of f″",
    "cubic.concavity_right": "the concavity right of the point of inflection",
    "cubic.line_through": "the line y = mx + c through a point, as its right-hand side",
    "cubic.coefficient": "the coefficient of a given power in f expanded",
    "cubic.absolute": "a value's size, without its sign",
    "cubic.write_double_root": (
        "the cubic a(x − d)²(x − s) from its double root d and single root s"
    ),
    "cubic.scale": "f multiplied by a constant, expanded",
    "cubic.difference": "f − g, expanded",
    "cubic.root_on_side": (
        "the one root the card's words point to: left of, right of, or between named "
        "points"
    ),
    "cubic.f_prime_shape": (
        "f′ as the graph of f shows it: its zeros and its sign outside them"
    ),
    "cubic.midway": "the value midway between two others",
    "cubic.sign_set": "where f < 0 or f > 0, as the relation asks",
    "cubic.positive_set": "where f > 0",
    "cubic.negative_set": "where f < 0",
    "cubic.concave_set": "where f is concave up (f″ > 0) or down (f″ < 0)",
    "cubic.k_three_roots": (
        "the k for which f(x) = k (or f(x) + k = 0) has three distinct roots"
    ),
    "cubic.k_positive_roots": (
        "the k for which y = f(x) + k has three positive x-intercepts"
    ),
    "cubic.shift_right": "f(x − h): f moved h to the right",
    "cubic.product": "f·g, expanded",
    # ── exponents ─────────────────────────────────────────────────────────────
    "exponents.as_power": "a number as a power of the smallest whole number: 8 = 2³",
    "exponents.common_base": "two numbers written as powers of one base",
    "exponents.equate": "x from rᵐˣ = rⁿ: equal bases, so mx = n",
    "exponents.power": "bᶜ worked out",
    "exponents.power_of_power": "(rᵐ)ᶜ = rᵐᶜ worked out",
    "exponents.undo": "the power that undoes xᶜ, which is 1/c",
    "exponents.power_alone": "bˣ from c·bˣ = N: both sides divided by c",
    "exponents.split": "the number in front of bˣ when ±bˣ⁺ᵏ is split as ±bᵏ·bˣ",
    "exponents.in_u": "the quadratic in u that u = kˣ makes of a·k²ˣ + b·kˣ + c",
    "exponents.u_roots": "the quadratic's rational roots in u, by any method",
    "exponents.positive_only": "the u-values kept: kˣ > 0, so u ≤ 0 is rejected",
    "exponents.equate_each": (
        "x from kˣ = u for each u: u as a power of k, then equal exponents"
    ),
    "exponents.cancelled": "a ratio once bˣ cancels top and bottom, in lowest terms",
    "exponents.one_power": "the exponent when (bᵖ)ⁿ · bᵏ is written as one power of b",
    "exponents.weighted_bracket": (
        "the bracket's value once the lower power is taken out of k·b^i − m·b^j"
    ),
    "exponents.quotient": "a power of b over another, exponents subtracted: its value",
    "exponents.times": "two numbers multiplied",
    "exponents.monomial_power": "the number and index of (c·xⁱ)ᵖ",
    "exponents.monomial_product": "the number and index of c·xⁱ · d·xʲ",
    "exponents.less_a_power": "c·xⁱ − xⁱ as one term",
    # ── logs ──────────────────────────────────────────────────────────────────
    "logs.exponential_form": "log to the base b of k = c read as bᶜ = k",
    "logs.base_of": "the base x from xᶜ = k: its one positive root",
    "logs.to_log": "y = bˣ written with x the subject, as a log to the base b",
    "logs.to_power": "y = log to the base b of x written with x the subject: x = bʸ",
    # ── exponential ───────────────────────────────────────────────────────────
    "exponential.exp_range": "the range of ±bˣ + q: above or below its asymptote",
    "exponential.asymptote_through": (
        "a horizontal asymptote through a point: the line at that point's y"
    ),
    "exponential.off_asymptote": (
        "the y a given distance from the asymptote, on the side f is on"
    ),
    "exponential.base_from_point": "the base b of ±bˣ + q from one point on the curve",
    "exponential.combine": "f scaled and shifted up, expanded",
    "exponential.inverse": "f⁻¹, by swapping x and y and solving for y",
    "exponential.swap": "a point with its coordinates swapped: its image in y = x",
    "exponential.asymptote_of": "the horizontal asymptote of ±bˣ + q: y = q",
    "exponential.image_of": "the values a monotone f takes on an interval",
    "exponential.real_root": "the one real x where f = 0",
    "exponential.log_inverse": "the inverse of y = bˣ as y = log_b x",
    "exponential.vertical_distance": (
        "the gap between two graphs at one x, whichever is on top"
    ),
    # ── factorising ───────────────────────────────────────────────────────────
    "factorising.monic_trinomial": (
        "x² + bx + c, no term missing, as its linear brackets (constant 1)"
    ),
    "factorising.scaled_trinomial": (
        "ax² + bx + c where a divides b and c, as a and the monic one's brackets"
    ),
    "factorising.trinomial": (
        "ax² + bx + c, a > 1 and no common factor, as its two brackets"
    ),
    "factorising.common_factor": (
        "ax² + bx with its common factor taken out: a constant, x and a bracket"
    ),
    "factorising.difference_of_squares": (
        "ax² + c as a constant and the brackets (x − r) and (x + r)"
    ),
    "factorising.sum_and_product": (
        "m + n = −b and mn = c, read off x² + bx + c = (x − m)(x − n)"
    ),
    "factorising.factor_pairs": (
        "every pair of whole numbers with a given product, signs left off"
    ),
    "factorising.signs_of_product": (
        "whether m and n have the same sign or opposite signs, from the sign of mn"
    ),
    "factorising.sign_case": (
        "both positive, both negative or opposite signs: the same sign is the sum's"
    ),
    "factorising.m_and_n": "the two whole numbers with a given product and sum",
    "factorising.brackets": "the brackets (x − m) and (x − n) from m and n",
    # ── hyperbola (y = a/(x − m) + q) ──────────────────────────────────────────
    "hyperbola.read_asymptotes": "the two asymptotes, x = m and y = q, read off f",
    "hyperbola.intersect": "where the asymptotes cross, as a point",
    "hyperbola.substitute": "f at a given x",
    "hyperbola.line_through": (
        "c in y = mx + c for the line with a given gradient through a point"
    ),
    "hyperbola.solve_zero": "the x-intercept: where f = 0",
    "hyperbola.sign_region": (
        "the x-values between the x-intercept and the vertical asymptote"
    ),
    "hyperbola.minimise_distance": (
        "the horizontal offset from the centre of the branch point nearest it: √a"
    ),
    "hyperbola.point_on_branch": "the point offset equally in x and y from the centre",
    "hyperbola.identify_transformation": "which transformation takes f to h",
    "hyperbola.image": "a point's image under a named transformation",
    "hyperbola.distance": "the distance between two points, exact",
    "hyperbola.p_from_excluded_x": (
        "p in a/(x + p) + q from the x the domain leaves out"
    ),
    "hyperbola.q_from_asymptote": "q from the horizontal asymptote",
    "hyperbola.centre_on_axis": (
        "q from an axis of symmetry y = ±x + c through the centre"
    ),
    "hyperbola.a_from_point": "a from one point on the curve, once p and q are known",
    "hyperbola.write_f": "f put together from a, p and q",
    "hyperbola.write_equation": "f written as an expression in x",
    "hyperbola.domain_of": "the domain: every real x but the vertical asymptote",
    "hyperbola.write_line": "the line mx + c from its gradient and constant",
    "hyperbola.solve_equal": "the one x where two expressions are equal",
    "hyperbola.evaluate": "an expression at a given x",
    "hyperbola.negate": "a line's expression with its sign changed",
    "hyperbola.sign_table": (
        "where f is above or below a line, from where they meet and the asymptote"
    ),
    "hyperbola.gradient_of": "a line's gradient",
    "hyperbola.triangle_base": (
        "a right triangle's leg on the x-axis, from the other's gradient and the area"
    ),
    "hyperbola.either_side": "the two values a given distance either side of x",
    # ── inverse ───────────────────────────────────────────────────────────────
    "inverse.difference_quotient": "(f(x + h) − f(x))/h with the h cancelled",
    "inverse.limit_h0": "the difference quotient's limit as h → 0",
    "inverse.halves": (
        "the two sides of the turning point, on each of which f is one-to-one"
    ),
    "inverse.swap_xy": "x = f(y): the right-hand side once x and y are swapped",
    "inverse.y_subject": "y made the subject of x = my + c",
    "inverse.y_squared": "y² made the subject of x = ay²",
    "inverse.both_roots": "y = ±√(y²)",
    "inverse.pick_branch": "the root with f⁻¹ ≤ 0 or f⁻¹ ≥ 0, as asked",
    # ── relation (a graph as the arcs it splits into) ──────────────────────────
    "relation.vertical_line_test": "the most often a vertical line meets a graph",
    "relation.horizontal_line_test": ("the most often a horizontal line meets a graph"),
    "relation.kind_of": (
        "one-to-one, many-to-one or not a function, from the two line tests"
    ),
    "relation.inverse_kind": (
        "whether the inverse is a function, from the horizontal line test"
    ),
    "relation.direction": "increasing, decreasing or neither, from left to right",
    # ── linear ────────────────────────────────────────────────────────────────
    "linear.solve": "the x that makes the two sides of a linear equation equal",
    "linear.expand": (
        "a number times a bracket mx + n, multiplied out: the x coefficient and the "
        "constant"
    ),
    "linear.add_constants": "two constants on one side of an equation added",
    "linear.gather": (
        "the x terms brought to the left and the rest to the right: one x coefficient "
        "and one right-hand side"
    ),
    "linear.divide": "x from kx = m, by dividing both sides by k",
    "linear.make_subject": "x from kx = m where m holds another letter, in terms of it",
    "linear.excluded": "the x-values that make a denominator 0",
    "linear.clear_fractions": (
        "two fractions times the product of their denominators: each numerator times "
        "the other denominator"
    ),
    "linear.expand_quadratic": (
        "multiples of x times brackets, multiplied out and gathered: the x² and x "
        "coefficients"
    ),
    "linear.cancel_squares": (
        "the same x² term taken from both sides, which leaves kx = m: k and m"
    ),
    "linear.subtract_from_parts": (
        "the same number taken from both outer parts of p < ax + b < q"
    ),
    "linear.divide_parts": (
        "p < ax < q divided by a: the two ends in place, and whether the signs are "
        "kept or reversed"
    ),
    "linear.between": "the two ends written smaller first: lower < x < upper",
    # ── lines (analytical geometry) ───────────────────────────────────────────
    "lines.gradient": "the gradient of the line through two points",
    "lines.perpendicular": "the gradient perpendicular to a given one",
    "lines.intercept": "c in y = mx + c for the line with gradient m through a point",
    "lines.line": "the line mx + c from m and c",
    "lines.distance_sq": "the squared distance between two points",
    "lines.midpoint": "the midpoint of two points",
    "lines.length": (
        "the distance between two points, exact (as a surd where it is one)"
    ),
    "lines.x_intercept": "where y = mx + c cuts the x-axis, as a point",
    "lines.y_at": "y on y = mx + c at a given x",
    "lines.meets_x_axis": (
        "where the line with gradient m through a point meets the x-axis: its x, and "
        "the point"
    ),
    "lines.other_end": (
        "the other end of a segment from its midpoint and one end: 2·mid − end"
    ),
    "lines.opposite_vertex": "a parallelogram's fourth vertex, opposite a given corner",
    "lines.inclination": (
        "a line's angle of inclination from its gradient, in degrees to 2 dp"
    ),
    "lines.angle_between_inclinations": (
        "the acute angle between two lines, from their inclinations"
    ),
    "lines.midpoint_coords": "the midpoint as its two coordinates, each its own result",
    "lines.right_triangle_area": (
        "a right-angled triangle's area from its two legs: ½ × leg × leg"
    ),
    "lines.triangle_area": "a triangle's area from a side and the height onto it",
    "lines.angle_at_centre": (
        "the angle at the centre: twice the angle at the circumference on the same arc"
    ),
    "lines.meet_coords": "where two lines meet, as its two coordinates",
    "lines.point": "two coordinates as one point",
    "lines.coords": "a point's two coordinates, each its own result",
    "lines.on_line_at": "the point on y = mx + c at a given x, as its two coordinates",
    "lines.base_times_height": (
        "a parallelogram's area: a side times the perpendicular height onto it"
    ),
    # ── margins ───────────────────────────────────────────────────────────────
    "margins.other_side": "a rectangle's other side from its area and one side",
    "margins.padded": "a side with a margin added at each end",
    # ── parabola (and quadratics) ─────────────────────────────────────────────
    "parabola.a_from_roots_and_point": (
        "a in a(x − x₁)(x − x₂) from the roots and one more point"
    ),
    "parabola.a_from_vertex_and_point": (
        "a in a(x − p)² + q from the turning point and one more point"
    ),
    "parabola.write_factored": "f written as a(x − x₁)(x − x₂)",
    "parabola.write_vertex_form": "f written as a(x − p)² + q",
    "parabola.expand_factored": "a(x − x₁)(x − x₂) multiplied out: its coefficients",
    "parabola.expand_vertex_form": "a(x − p)² + q multiplied out: its coefficients",
    "parabola.turning_x": "the x of the turning point, read off f in any form",
    "parabola.extreme_value": "the maximum or minimum value: f at its turning point",
    "parabola.shift_no_real_roots": (
        "the vertical shifts that leave f with no real roots"
    ),
    "parabola.reflect_in_horizontal": "f reflected in the line y = c: 2c − f",
    "parabola.solve_zero": "the roots of f",
    "parabola.evaluate": "an expression at a given x",
    "parabola.range_from_extreme": (
        "the range of f from its turning value and which way it opens"
    ),
    "parabola.pick_root": "the left or right root, as the figure names it",
    "parabola.gradient_between": "the gradient between two points",
    "parabola.write_line": "the line mx + c from its gradient and constant",
    "parabola.where": "where one expression is ≥ or ≤ another",
    "parabola.gap": "the difference between two graphs, the upper less the lower",
    "parabola.derivative": "f′",
    "parabola.solve_equal": "the one x where two expressions are equal",
    "parabola.intercept_through": (
        "c in y = mx + c for the line with a given gradient through a point"
    ),
    "parabola.k_meets_twice": "the k for which y = mx + k cuts f twice",
    "parabola.monotone_set": (
        "where f is increasing or decreasing: one side of its axis"
    ),
    "parabola.open_between": "the open interval between two values",
    # ── prime powers ──────────────────────────────────────────────────────────
    "prime_powers.bracket": (
        "the bracket's value once the common power is taken out of b^m ± b^n"
    ),
    "prime_powers.exact_power": "the j with prime^j equal to a value",
    "prime_powers.exponent": (
        "an exponent from matching the powers of one prime on both sides"
    ),
    "prime_powers.pair": "two values as one pair",
    "prime_powers.add": "two values added",
    # ── quadratics (equations, inequalities, surds) ───────────────────────────
    "quadratics.standard_form": (
        "an equation brought to one side as a quadratic, square term positive"
    ),
    "quadratics.discriminant": "b² − 4ac of a quadratic with number coefficients",
    "quadratics.formula_roots": "both roots by the quadratic formula, exact",
    "quadratics.rounded": "a root to two decimal places",
    "quadratics.factorised": "a quadratic's constant and its linear factors",
    "quadratics.critical_values": "the values that make a factor 0",
    "quadratics.where_holds": (
        "where a quadratic is < 0, ≤ 0, > 0 or ≥ 0, from its critical values"
    ),
    "quadratics.isolate_radical": "what the surd equals once it is alone on its side",
    "quadratics.square_sides": "both sides of √A = B squared: A and B²",
    "quadratics.roots": "the quadratic's real roots",
    "quadratics.survivors": "the candidate roots that satisfy √A = B itself",
    # ── reciprocal (y = d/x) ──────────────────────────────────────────────────
    "reciprocal.k_through": "k in y = k/x from one point: x·y",
    "reciprocal.reciprocal_of": "d/x",
    "reciprocal.reciprocal_range": "the range of d/x: every real number but 0",
    "reciprocal.product": "two expressions multiplied",
    "reciprocal.where_nonpositive": "the x for which an expression is ≤ 0",
    "reciprocal.meet_quadratic": "mx + k = d/x times x: the quadratic mx² + kx − d",
    "reciprocal.discriminant": "a quadratic's discriminant b² − 4ac",
    "reciprocal.negative_in_k": "the k for which an expression in k is negative",
    "reciprocal.tangent_k": (
        "the k at which the line touches the branch on the given side"
    ),
    "reciprocal.double_root": "the one root of the quadratic at a given k",
    "reciprocal.difference": "a value taken from a target",
    # ── sequences and series ──────────────────────────────────────────────────
    "sequences.common_difference": "d from consecutive terms, every gap the same",
    "sequences.arith_term": "Tₖ = a + (k − 1)d",
    "sequences.arith_general_term": "Tₙ = a + (n − 1)d, expanded",
    "sequences.arith_sum": "Sₖ = k/2 [2a + (k − 1)d]",
    "sequences.which_term": "the n with Tₙ equal to a value, for a linear Tₙ",
    "sequences.arith_mean": "the term between two others: their mean",
    "sequences.add_difference": "the next term: add d",
    "sequences.difference_from_two_terms": (
        "d from two terms' equations, by subtracting one from the other"
    ),
    "sequences.first_from_term": "a from Tₖ = a + (k − 1)d",
    "sequences.subtract": "what is left of one sum when another is taken from it",
    "sequences.difference_into": (
        "the first difference that leads into Tₖ of a quadratic pattern"
    ),
    "sequences.quad_a": "a from 2a = the second difference",
    "sequences.quad_b": "b from 3a + b = T₂ − T₁",
    "sequences.quad_c": "c from one known term of an² + bn + c",
    "sequences.quad_general_term": "Tₙ = an² + bn + c",
    "sequences.quad_c_from_first": "c from T₁ = a + b + c",
    "sequences.second_difference": "a quadratic pattern's constant second difference",
    "sequences.term_at": "Tₖ: n = k put into the general term",
    "sequences.quad_which_term": (
        "the n with Tₙ equal to a value for a quadratic Tₙ, the other root rejected"
    ),
    "sequences.consecutive_difference": "Tₙ₊₁ − Tₙ, expanded",
    "sequences.term_after": "Tₖ₊₁, the larger of a rising pair",
    "sequences.shift_window": (
        "the m that, added to every term, keeps one term ≥ 0 and sends another below 0"
    ),
    "sequences.term_by_differences": (
        "Tₖ as T₁ plus the first differences, added one at a time"
    ),
    "sequences.derivative_n": "Tₙ′, treating n as continuous",
    "sequences.boundary_n": "the n where a linear Tₙ′ is zero",
    "sequences.inner_radius": (
        "the radius of a circle drawn through another's centre, touching it inside"
    ),
    "sequences.radius_from_diameter": "r = d/2",
    "sequences.ratio_of": "r = T₂/T₁",
    "sequences.circle_area": "A = πr²",
    "sequences.geo_term": "Tₖ = a·r^(k − 1)",
    "sequences.geo_sum": "Sₖ = a(rᵏ − 1)/(r − 1)",
    "sequences.geo_inf": "S∞ = a/(1 − r), for |r| < 1",
    "sequences.arith_sum_general": "Sₙ = n/2 [2a + (n − 1)d] in terms of n, expanded",
    "sequences.sigma_by_sums": "Σ from m to N as S_N − S_(m − 1)",
    "sequences.x_from_second_differences": (
        "x from a pattern's terms in x: its two second differences are equal"
    ),
    "sequences.substitute_x": "the terms with x put in",
    "sequences.first_term": "T₁",
    "sequences.first_difference": "T₂ − T₁",
    "sequences.first_n_past": "the smallest whole n whose sum is past a target",
    "sequences.minutes_between": "the minutes from one clock reading to a later one",
    "sequences.count_intervals": (
        "how many intervals of a given length fit in a duration"
    ),
    "sequences.first_interval": "the first interval: a given fraction of the step",
    "sequences.as_ratio": "r: each interval a given fraction of the one before",
    "sequences.clock_after": (
        "the clock reading a sum of minutes after the start, to the minute"
    ),
    "sequences.reaches": (
        "whether sums that only get closer to a limit ever pass a value"
    ),
    "sequences.terms_for_sum": (
        "the n with Sₙ equal to a total: the positive root of a quadratic"
    ),
    "sequences.linear_sigma": "Σ(p·i + q) for i = 1 to k, split: p·k(k + 1)/2 + q·k",
    "sequences.geo_power": "r^(n − 1) = Tₙ/a",
    "sequences.geo_which_term": "the n with r^(n − 1) equal to a power",
    "sequences.geo_general_term": "Tₙ = a·r^(n − 1)",
    "sequences.geo_mean": "the positive term between two others: x² = before × after",
    "sequences.times_ratio": "the next term: multiply by r",
    "sequences.ratio_from_power": "r from r^(q − p) = a power: take the root",
    "sequences.first_from_geo_term": "a from Tₖ = a·r^(k − 1)",
    "sequences.sigma_term": "one term of Σ c·baseᵖ",
    "sequences.gaps_in_x": "T₂ − T₁ and T₃ − T₂ for three terms in x, simplified",
    "sequences.x_from_equal": "x from two differences in x set equal",
    "sequences.equal_ratios": (
        "T₂² − T₁T₃ expanded, with no common factor: 0 where T₂/T₁ = T₃/T₂"
    ),
    "sequences.roots_in_x": "the real values of the letter that make an expression 0",
    "sequences.keep_geometric": "the values of x that leave no term 0",
    "sequences.converges_for": "the x with −1 < r < 1, for a ratio r in x",
    "sequences.split_places": (
        "two sequences taken in turn: the odd places, the even places, the first terms"
    ),
    "sequences.place_among_even": "place 2j is the j-th even place",
    "sequences.count_places": "how many of the first N places are odd, how many even",
    "sequences.x_from_total": (
        "x, to 1 decimal place, from a sum in x plus a number equal to a rounded total"
    ),
    "sequences.put_in": "the terms with their letter's value put in",
    "sequences.first_two": "T₁ and T₂, read off the terms",
    "sequences.terms_apart": "Tⱼ − Tᵢ = (j − i)d",
    "sequences.linear_at": "a summand αp + β at one value of p",
    "sequences.lower_limit": (
        "the whole k > 0 with n/2 (first + last) = S, n and the first term in k"
    ),
    "sequences.turning_n": "n = −b/(2a), where a quadratic pattern turns",
    "sequences.mirror_n": "the other n with the same value: as far past the turn",
    "sequences.differences_of": "the differences between consecutive terms",
    "sequences.ratios": "the ratios of consecutive terms; none if a term is 0",
    "sequences.sequence_type": (
        "arithmetic, geometric, quadratic or neither, from which test is constant"
    ),
    "sequences.types_that_fit": "every type the terms shown could still be",
    "sequences.type_of": "which type a sequence is, told from its terms",
    "sequences.pair_sum": "one term of Sₙ plus its partner in Sₙ written backwards",
    "sequences.all_pairs": "2Sₙ: n pairs, each with the same sum",
    "sequences.half_of": "Sₙ from 2Sₙ",
    "sequences.shifted_difference": "what is left when Sₙ and rSₙ are subtracted",
    "sequences.divide_out": "Sₙ from (r − 1)Sₙ or (1 − r)Sₙ",
    "sequences.sigma_count": "how many terms Σ from low to high adds: high − low + 1",
    "sequences.geo_sum_power": "rᵏ from Sₖ equal to a total",
    "sequences.exponent_of": "the k with rᵏ equal to a power",
    "sequences.arith_sum_of_first": "Sₖ with the first term unknown, expanded",
    "sequences.geo_inf_of_first": "S∞ with the first term unknown",
    "sequences.solve_first_term": (
        "the first term that makes one sum equal another plus a gap"
    ),
    # ── simultaneous equations ────────────────────────────────────────────────
    "simultaneous.isolated": "one letter made the subject of the linear equation",
    "simultaneous.made_subject": "x or y in terms of the other, from ax + by = c",
    "simultaneous.put_in": (
        "an expression in x and y with one letter replaced, brackets kept"
    ),
    "simultaneous.more_or_less": (
        "an amount more or less than something, in words, as an expression"
    ),
    "simultaneous.put_in_sides": (
        "both sides of an equation in x and y with one letter replaced, brackets kept"
    ),
    "simultaneous.expanded_sides": (
        "both sides multiplied out, as coefficients; there may be no like terms"
    ),
    "simultaneous.equated": "a curve y = f(x) with y replaced by the line's expression",
    "simultaneous.substituted": "p/x + q/y with one letter replaced, from the line",
    "simultaneous.cleared": "both sides times xy: no fractions, brackets kept",
    "simultaneous.expanded": (
        "both sides multiplied out and like terms added, as coefficients"
    ),
    "simultaneous.one_side": "two expanded sides as one quadratic equal to 0",
    "simultaneous.roots": "the quadratic's rational roots",
    "simultaneous.pairs": "each root put back into the line: the solutions as pairs",
    "simultaneous.coordinates": "the solutions' x-values and y-values, apart",
    # ── statistics ────────────────────────────────────────────────────────────
    "stats.mean": "x̄ = Σx/n, exact",
    "stats.variance": "the population variance Σ(x − x̄)²/n, exact",
    "stats.calculator_sd": "σ as the calculator gives it, to 4 dp",
    "stats.count_within": "how many values lie within one σ of the mean",
    "stats.median": "the middle value, or the mean of the middle two",
    "stats.lower_half": (
        "the lower half of sorted data, the median left out when n is odd"
    ),
    "stats.upper_half": (
        "the upper half of sorted data, the median left out when n is odd"
    ),
    "stats.mode": "the one most frequent value",
    "stats.data_range": "largest − smallest",
    "stats.pct_above": "the percentage of values above a bound",
    "stats.count_beyond": (
        "how many values lie more than one σ above or below the mean, or within it"
    ),
    "stats.least_squares": "the least-squares line ŷ = A + Bx, exact",
    "stats.correlation": (
        "the correlation coefficient r as the calculator gives it, to 4 dp"
    ),
    "stats.predict": "ŷ = A + Bx at a given x",
    "stats.sd_effect": "what changing every value in a given way does to σ",
    "stats.describe_r": "the strength and direction r describes, in words",
    "stats.prediction_validity": "whether a prediction can be trusted, read off r",
    "stats.decrease_per_unit": "the decrease per unit of x, −B, to 2 dp",
    "stats.to_2dp": "a value to 2 dp, a half rounded away from zero",
    "stats.round_up": "the least whole number at or above a value",
    "stats.furthest_below": "the point furthest below the regression line",
    "stats.modal_class": "the class with the largest frequency",
    "stats.least_frequent_class": "the class with the smallest frequency",
    "stats.largest": "the largest value",
    "stats.cumulative": "the cumulative frequency column: running totals",
    "stats.halves": "a column split into its first half and the rest",
    "stats.percentile_class": "the class holding a given percentile",
    "stats.pie_angle": "a class's sector in a pie chart, to the nearest degree",
    "stats.ogive_points": (
        "the ogive's points: the lowest boundary, then each upper boundary with its "
        "total"
    ),
    "stats.ogive_median": "the median read off the ogive, to 1 dp",
    "stats.ogive_read": (
        "the x where the ogive reaches a given share of n (Q₁, median, Q₃), to 1 dp"
    ),
    "stats.ogive_read_y": (
        "the cumulative frequency the ogive gives at a given x, to 1 dp"
    ),
    "stats.percent": "a part as a percentage of a total, exact",
    "stats.known_sum_f": "Σf over the classes whose frequency is given",
    "stats.known_sum_fx": (
        "Σf·x over the classes whose frequency is given, x the class midpoint"
    ),
    "stats.unknown_midpoint": "the midpoint of the class whose frequency is unknown",
    "stats.frequency_from_mean": "an unknown frequency from the stated mean",
    "stats.split_midpoint": (
        "where an unknown frequency split evenly between two classes counts in Σfx"
    ),
    "stats.count_below": "how many fall below a class boundary",
    "stats.frequencies": "the class frequencies back out of a cumulative column",
    "stats.count_between": "how many lie between two class boundaries",
    "stats.grouped_skew": (
        "the skewness grouped data show, from the mean against the median"
    ),
    "stats.missing_value": "the value left out of a list with a stated mean",
    "stats.include": "a list with one more value",
    "stats.below": "the values under a threshold",
    "stats.at_or_above": "the values at or over a threshold",
    "stats.count": "how many values there are",
    "stats.total": "the values added up",
    "stats.increase": "an amount after a percentage increase, exact",
    "stats.to_cents": "an amount of money to the cent",
    "stats.unknown_increase": (
        "the percentage increase on one value that brings the mean to a new value"
    ),
    "stats.whole": "a value rounded to the nearest whole number",
    "stats.solve_for_x": "the one x with left side = right side",
    "stats.evaluate": "an expression in x at a given x",
    "stats.difference": "one value less another",
    # ── probability trees ─────────────────────────────────────────────────────
    "trees.complement": "the other branch at a fork: 1 − p",
    "trees.path": "along a path, the branches multiply",
    "trees.either": "two paths to the same outcome add",
    "trees.expected": "the expected count over n trials: n·p",
    # ── trigonometry in 2D and 3D ─────────────────────────────────────────────
    "trig_3d.base_from_elevation": (
        "the ground distance to the foot: height / tan(elevation), to 2 dp"
    ),
    "trig_3d.cosine_quadratic": (
        "the cosine rule written as a quadratic in the unknown side"
    ),
    "trig_3d.positive_root": "the one positive root of a quadratic, to 2 dp",
    "trig_3d.angle_in_right_triangle": (
        "the angle in the vertical right triangle at the named point"
    ),
    "trig_3d.rise_to_point": "a point's height above the foot, to 2 dp",
    "trig_3d.below_top": "a point's distance below the top",
    "trig_3d.area_side": "a side from the area: area = ½·side·other·sin angle",
    "trig_3d.mast_height": "a height from the ground side and an angle of elevation",
    "trig_3d.sin_from_height": "sin α from a height written as k / sin α",
    "trig_3d.angle_from_sin": "an angle from its sine, acute or obtuse, to 2 dp",
    # ── trig graphs ───────────────────────────────────────────────────────────
    "trig_graphs.amplitude": "the amplitude of a·fn(…): |a|",
    "trig_graphs.range_bounds": "the least and greatest values of a·fn(…) + q",
    "trig_graphs.closed_interval": "the closed interval between two values",
    "trig_graphs.period": "the period of sin(nx) or cos(nx): 360°/n",
    "trig_graphs.cos_derivative": (
        "the coefficient of sin in the derivative of a·cos x: −a"
    ),
    "trig_graphs.decreasing_interval": "the first interval on which fn(nx) decreases",
    "trig_graphs.r_form": "a sin θ − b cos θ as R sin(θ − φ)",
    "trig_graphs.reference_angle": "the angle α with sin α = k/R",
    "trig_graphs.rform_solutions": (
        "the solutions of a sin(nx) − b cos(nx) = k in one period"
    ),
    "trig_graphs.sine_product_positive": (
        "where a product of sines is positive on the domain"
    ),
    "trig_graphs.cos_level": (
        "the level −q/a that cos x is compared to in a cos x + q ≤ 0"
    ),
    "trig_graphs.special_angle": (
        "the whole-degree angle in [0°; 180°] with a given cosine"
    ),
    "trig_graphs.cos_at_most_zero": "where a cos x + q ≤ 0 on the domain",
    "trig_graphs.shifted_sine": "sin(bx) moved right, simplified",
    "trig_graphs.turning_points": "a wave's turning points in the domain",
    "trig_graphs.deriv_intervals": "where f′(x) ≥ 0 or ≤ 0 on [−180°; 180°]",
    "trig_graphs.closed_union": "the union of closed intervals",
    "trig_graphs.tan_value": "k·tan x at a given x, exact",
    "trig_graphs.exact_sinusoid": "a·fn(x − p) at a given x, exact",
    "trig_graphs.difference": "one value less another, exact",
    "trig_graphs.crossings": (
        "every x in [−180°; 180°] where a tan graph meets a sine or cosine graph"
    ),
    "trig_graphs.tan_asymptotes": "the two asymptotes of tan(x − s) in [−180°; 180°]",
    "trig_graphs.window_points": (
        "where a wave's least and greatest values on an interval can be"
    ),
    "trig_graphs.least_greatest": "the least and greatest of some points' values",
    "trig_graphs.wave_zeros": "every x in an interval where the wave is 0",
    "trig_graphs.product_sign": (
        "where a product of waves is positive or negative on an interval"
    ),
    "trig_graphs.move_across": "a term moved to the other side: its sign changed",
    "trig_graphs.level_solutions": (
        "every x in an interval where the wave equals a level"
    ),
    "trig_graphs.wave_at_most": "where wave + shift ≤ 0 or ≥ 0 on an interval",
    "trig_graphs.negate_wave": "the wave reflected in the x-axis",
    "trig_graphs.shifted_cosine": "a cosine moved left or right, simplified",
    "trig_graphs.tan_asymptote": "the one asymptote of tan x in an interval",
    "trig_graphs.tan_sign": "where t·tan x ≤ 0 or ≥ 0 on an interval",
    # ── trig ratios and identities ────────────────────────────────────────────
    "trig_ratios.quadrant": (
        "the quadrant in an interval where sin or cos has a given sign"
    ),
    "trig_ratios.other_ratio": (
        "sin from cos or cos from sin: ±√(1 − value²), signed by the quadrant"
    ),
    "trig_ratios.sin_double": "sin 2θ = 2 sin θ cos θ",
    "trig_ratios.cos_double": "cos 2θ = cos²θ − sin²θ",
    "trig_ratios.drop_turns": "an angle less whole turns, in [0°; 360°)",
    "trig_ratios.radius": "r = √(x² + y²) for a point on the terminal arm",
    "trig_ratios.point_ratio": "sin = y/r or cos = x/r for a point on the terminal arm",
    "trig_ratios.compound": "sin(A ± B) or cos(A ± B), expanded",
    "trig_ratios.reduce_quarter": (
        "a ratio of (a multiple of 90°) ± θ reduced to a ratio of θ"
    ),
    "trig_ratios.double_angle_form": (
        "a double angle printed in disguise, as an amplitude and a ratio of 2x"
    ),
    "trig_ratios.twice": "the shift of 2θ when θ is shifted",
    "trig_ratios.in_terms_of": "a ratio written in terms of a given letter",
    "trig_ratios.pythagoras_sub": (
        "one squared ratio written as 1 − the other's square, expanded"
    ),
    "trig_ratios.cancel_quotient": "a quotient with its common factor cancelled",
    "trig_ratios.ratio_zero": "the value of the ratio where the denominator is 0",
    "trig_ratios.unit_angles": "every x in an interval with sin x or cos x equal to ±1",
    "trig_ratios.least_on_range": (
        "the least value of an expression linear in a ratio that runs over [−1; 1]"
    ),
    "trig_ratios.add": "a value moved up by q",
    "trig_ratios.sine_of_compound": (
        "the angle whose sine an expansion of sin(A ± B) is"
    ),
    "trig_ratios.co_ratio_arg": "cos nx = sin(90° − nx): the angle whose sine it is",
    "trig_ratios.sine_cases": "sin u = sin v: the two cases, each as an equation in x",
    "trig_ratios.solve_case": "one case solved for x: a base angle and a period",
    "trig_ratios.about_2x": (
        "3x and x written about 2x and expanded, leaving one product"
    ),
    "trig_ratios.cos_double_const": "cos 2x written so the constant cancels",
    "trig_ratios.divide": "a quotient with its common factors cancelled",
    "trig_ratios.expand_sin_double": "sin 2x written as 2 sin x cos x where it helps",
    "trig_ratios.as_ratio": "an expression as k times a single ratio of x",
    "trig_ratios.squared_quadratic": "a square-root equation squared and set to 0",
    "trig_ratios.quadratic_roots": "the two rational roots of a quadratic, least first",
    "trig_ratios.ratio_range": "the roots a sine or cosine can take: those in [−1; 1]",
    "trig_ratios.ratio_angles": (
        "every x in an interval where the ratio is one of the values"
    ),
    "trig_ratios.extreme_value": "the maximum or minimum of a·sin 2x or a·cos 2x",
    "trig_ratios.extreme_x": (
        "the smallest x in a range where a·fn(2x) is at its maximum or minimum"
    ),
    # ── Venn diagrams ─────────────────────────────────────────────────────────
    "venn.rest_of_set": "the unknown region of a set: its total less the other regions",
    "venn.count": "regions taken together add",
    "venn.probability": "a count as a probability of the whole",
    "venn.product": "P(X)·P(Y): what P(X and Y) would be if X and Y were independent",
    "venn.verdict": "independent or not: whether P(X and Y) = P(X)·P(Y)",
    # ── zero product ──────────────────────────────────────────────────────────
    "zero_product.nonzero": (
        "the constant factor, checked non-zero, so it cannot make the product 0"
    ),
    "zero_product.zero_of": "the x that makes a linear factor zero",
    "zero_product.each_zero": "each linear factor set to 0 and solved: the roots",
    "zero_product.either": "x = first or x = second: the roots as a set",
    # ── ops of one problem ────────────────────────────────────────────────────
    "ap_trig_general_solution.ap_quadratic": (
        "2·middle − first − last over cos²x: a quadratic in tan x"
    ),
    "ap_trig_general_solution.tan_roots": "the quadratic's roots in tan x, least first",
    "ap_trig_general_solution.reject_equal": (
        "the roots split into the one kept and the one rejected (d = 0)"
    ),
    "ap_trig_general_solution.both_tans": (
        "the kept and rejected values of tan x, least first"
    ),
    "ap_trig_general_solution.base_angle": (
        "the x in (0°; 180°) with tan x = t, to 2 dp"
    ),
    "double_angle_tan_graph.shift_wave": "a·fn(2x) moved left or right, simplified",
    "double_angle_tan_graph.tan_zeros": "every x in an interval with tan 2x + q = 0",
    "double_angle_tan_graph.tan_product_sign": (
        "where (tan 2x + q)·a·fn(2x) ≥ 0 or ≤ 0 on an interval"
    ),
    "exponential_point_image.real_root": (
        "the one real x where f = 0, its logs collapsed"
    ),
    "exponential_point_image.write_exponential": "f(x) = aˣ + q once a is known",
    "exponential_point_image.reflect_in_y_eq_x": "a point reflected in y = x",
    "puppet_stage.side_from_area": (
        "a side from a rectangle's area and the ratio of its sides"
    ),
    "puppet_stage.scale": "a side times a ratio",
    "puppet_stage.hypotenuse": "√(a² + b²), exact",
    "puppet_stage.sine_rule_side": "a side by the sine rule, to 2 dp",
    "puppet_stage.cosine_rule_angle": "an angle by the cosine rule, in degrees to 2 dp",
    "reduce_sqrt_real.reduce": (
        "a ratio of (a multiple of 90°) ± θ reduced to a ratio of θ"
    ),
    "reduce_sqrt_real.collapse": "three reduced ratios combined into one ±sin or ±cos",
    "reduce_sqrt_real.in_x": "the reduced ratio written in x",
    "reduce_sqrt_real.nonneg_region": "where ±sin x or ±cos x is ≥ 0 in [0°; 360°]",
    "reduce_sqrt_real.zeros": "where ±sin x or ±cos x is 0 in [0°; 360°]",
    "reduce_sqrt_real.less": "a region with some points taken out",
    "tan_given_in_k.hypotenuse": (
        "the hypotenuse of the triangle for tan θ = k: opposite k, adjacent 1"
    ),
    "tan_given_in_k.sides": "sin θ and cos θ from that triangle",
    "tan_given_in_k.cofunction": "a ratio of 90° − θ as the co-ratio of θ",
    "tan_given_in_k.double_quotient": "sin θ over a multiple of cos θ, simplified",
    "tan_given_in_k.compound_difference": "sin |2θ − 90°| as ±(sin²θ − cos²θ)",
    "venn_totals_independence.listed": (
        "the three 'only' regions, in set order, as one answer"
    ),
}


@dataclass(frozen=True)
class OpEntry:
    """One op: its id (``table.name``), the table it lives in, and what it does."""

    id: str
    table: str
    name: str
    means: str


def _tables() -> dict[str, dict]:
    """Every op table by name: the step clusters', then each problem's own."""
    tables = {}
    for m in pkgutil.iter_modules(content.steps.__path__):
        ops = getattr(importlib.import_module(f"content.steps.{m.name}"), "OPS", None)
        if isinstance(ops, dict):
            tables[m.name] = ops
    for m in pkgutil.iter_modules(content.problems.__path__):
        ops = getattr(
            importlib.import_module(f"content.problems.{m.name}"), "OPS", None
        )
        if isinstance(ops, dict):
            if m.name in tables:
                raise OpCatalogueError(f"{m.name!r} is both a cluster and a problem")
            tables[m.name] = ops
    return tables


@lru_cache(maxsize=1)
def op_ids() -> dict[int, str]:
    """Each op function's id, by identity: a cluster's op keeps its cluster's id in
    every problem table that copies or merges it."""
    ids: dict[int, str] = {}
    tables = _tables()
    for table, ops in tables.items():
        for name, fn in ops.items():
            ids.setdefault(id(fn), f"{table}.{name}")
    return ids


@lru_cache(maxsize=1)
def catalogue() -> tuple[OpEntry, ...]:
    """Every op once, by id, with its meaning. Raises ``OpCatalogueError`` where the
    tables and ``MEANINGS`` disagree."""
    found = sorted(set(op_ids().values()))
    missing = [i for i in found if i not in MEANINGS]
    stray = sorted(set(MEANINGS) - set(found))
    if missing or stray:
        raise OpCatalogueError(
            f"ops with no meaning: {missing}; meanings for no op: {stray}"
        )
    entries = []
    for op_id in found:
        means = MEANINGS[op_id]
        if not means or "\n" in means or len(means) > MAX_MEANING_CHARS:
            raise OpCatalogueError(
                f"{op_id}: a meaning is one line of at most {MAX_MEANING_CHARS} chars"
            )
        table, _, name = op_id.partition(".")
        entries.append(OpEntry(op_id, table, name, means))
    return tuple(entries)
