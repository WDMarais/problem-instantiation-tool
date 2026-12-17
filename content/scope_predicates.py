"""
In-scope predicates (F1) for the currently trust-gated generators.

Each predicate reads the **presented** problem — the coefficients/terms the tutee
actually sees — and re-derives the in-scope conditions *independently of how the
generator constructed the instance*. That independence is the whole point: a predicate
that restates the construction (e.g. "roots are integers" for a generator that picked
integer roots) is vacuous. See `problem_instantiation_tool/scope.py`.

Predicates return a list of human-readable reasons the instance is OUT of scope; an
empty list means in scope. As generators are wired into worksheets, add a predicate
here decorated ``@in_scope_of(problem)``, which registers it in ``PREDICATES``.
"""

from __future__ import annotations

import math
import re
import statistics
import string
from fractions import Fraction

import sympy

from content.problems.algebraic_fraction_simplify import algebraic_fraction_simplify
from content.problems.ap_trig_general_solution import ap_trig_general_solution

# Generators under trust gate. Imported here so the sweep test has a registry to drive.
from content.problems.arith_series_term_sum_sigma import arith_series_term_sum_sigma
from content.problems.arith_sigma_lower_limit import arith_sigma_lower_limit
from content.problems.arithmetic_sequence import (
    find_missing as arith_seq_find_missing,
)
from content.problems.arithmetic_sequence import (
    find_n as arith_seq_find_n,
)
from content.problems.arithmetic_sequence import (
    from_two_terms as arith_seq_from_two_terms,
)
from content.problems.arithmetic_sequence import (
    nth_term_formula,
)
from content.problems.arithmetic_series import arithmetic_series
from content.problems.bounds_greatest_speed import bounds_greatest_speed
from content.problems.box_whisker_in_x import box_whisker_in_x
from content.problems.centre_cyclic_quad_in_x import centre_cyclic_quad_in_x
from content.problems.chord_through_small_circle import chord_through_small_circle
from content.problems.circle_common_tangent import circle_common_tangent
from content.problems.circle_diameter_tangent import circle_diameter_tangent
from content.problems.circle_equation import circle_equation
from content.problems.circle_perpendicular_tangents import circle_perpendicular_tangents
from content.problems.circle_tangent import circle_tangent
from content.problems.circle_tangents_apex import circle_tangents_apex
from content.problems.circumcentre import circumcentre
from content.problems.code_slot_counting import code_slot_counting
from content.problems.compound_angle_collapse import compound_angle_collapse
from content.problems.conditional_tree import conditional_tree
from content.problems.cubes_identity_proof import cubes_identity_proof
from content.problems.cubic_double_root import cubic_double_root
from content.problems.cubic_graph_analysis import LIMIT as _CG_LIMIT
from content.problems.cubic_graph_analysis import cubic_graph_analysis
from content.problems.cubic_graph_positive_roots import cubic_graph_positive_roots
from content.problems.cubic_inflection_tangent import cubic_inflection_tangent
from content.problems.cubic_level_model import cubic_level_model
from content.problems.cubic_positive_gradient import cubic_positive_gradient
from content.problems.cubic_product_sign_line import cubic_product_sign_line
from content.problems.cubic_shared_analysis import cubic_shared_analysis
from content.problems.cubic_stationary_points import cubic_stationary_points
from content.problems.cuboid_spheres_left import cuboid_spheres_left
from content.problems.cumulative_skew_missing import cumulative_skew_missing
from content.problems.cyclic_quad_equal_chords import cyclic_quad_equal_chords
from content.problems.cyclic_quad_half_angle import cyclic_quad_half_angle
from content.problems.cyclic_quad_perpendicular_chord import (
    NUMBERED as PERPENDICULAR_CHORD_NUMBERED,
)
from content.problems.cyclic_quad_perpendicular_chord import (
    cyclic_quad_perpendicular_chord,
)
from content.problems.cyclic_quad_tangent_proportion import (
    cyclic_quad_tangent_proportion,
)
from content.problems.cylinder_rolled_sheet import cylinder_rolled_sheet
from content.problems.derivative_first_principles_linear import (
    derivative_first_principles_linear,
)
from content.problems.derivative_split_quotient import derivative_split_quotient
from content.problems.diameter_chord_proportion import diameter_chord_proportion
from content.problems.diameter_tangent_angles import diameter_tangent_angles
from content.problems.discriminant_nature import discriminant_nature
from content.problems.double_angle_tan_graph import double_angle_tan_graph
from content.problems.exp_trig_quadratic import exp_trig_quadratic
from content.problems.exponential_and_line import GROW_LIMIT as _EL_GROW_LIMIT
from content.problems.exponential_and_line import exponential_and_line
from content.problems.exponential_equation import (
    exponential_equation,
    exponential_equation_split,
)
from content.problems.exponential_equation_lead import exponential_equation_lead
from content.problems.exponential_equation_two_unknowns import (
    exponential_equation_two_unknowns,
)
from content.problems.exponential_inverse import exponential_inverse
from content.problems.exponential_point_image import exponential_point_image
from content.problems.factorise_by_grouping import factorise_by_grouping
from content.problems.factorised_roots import factorised_roots
from content.problems.flagpole_sine_rule_show import flagpole_sine_rule_show
from content.problems.fraction_equation_cross_multiply import (
    fraction_equation_cross_multiply,
)
from content.problems.fraction_tree_complete import fraction_tree_complete
from content.problems.geo_series_in_t import geo_series_in_t
from content.problems.geo_sigma_upper_limit import geo_sigma_upper_limit
from content.problems.geometric_sequence import (
    find_missing as geo_seq_find_missing,
)
from content.problems.geometric_sequence import (
    find_n as geo_seq_find_n,
)
from content.problems.geometric_sequence import (
    from_two_terms as geo_seq_from_two_terms,
)
from content.problems.grouped_absent import grouped_absent
from content.problems.grouped_mean_estimate import grouped_mean_estimate
from content.problems.grouped_mean_solve import grouped_mean_solve
from content.problems.grouped_ogive import grouped_ogive
from content.problems.home_loan_term_total import home_loan_term_total
from content.problems.hyperbola_and_line import LIMIT as _HL_LIMIT
from content.problems.hyperbola_and_line import hyperbola_and_line
from content.problems.hyperbola_from_features import hyperbola_from_features
from content.problems.hyperbola_from_line_meetings import hyperbola_from_line_meetings
from content.problems.hyperbola_properties import hyperbola_properties
from content.problems.integers_in_double_inequality import integers_in_double_inequality
from content.problems.interest_simple_compound import interest_simple_compound
from content.problems.isosceles_cyclic_two_tangents import (
    NUMBERED as ISOSCELES_TANGENTS_NUMBERED,
)
from content.problems.isosceles_cyclic_two_tangents import (
    ROLES as ISOSCELES_TANGENTS_ROLES,
)
from content.problems.isosceles_cyclic_two_tangents import isosceles_cyclic_two_tangents
from content.problems.line_curve_meet_2dp import line_curve_meet_2dp
from content.problems.line_equation import line_equation
from content.problems.line_gap_arrangement import line_gap_arrangement
from content.problems.line_order_gap_arrangement import line_order_gap_arrangement
from content.problems.linear_equation import problem as linear_add_pos
from content.problems.linear_equations import (
    linear_double_inequality,
    linear_expand,
    linear_literal,
    linear_rational,
    simultaneous_2x2,
)
from content.problems.linear_function_range import linear_function_range
from content.problems.lines_region_draw import lines_region_draw
from content.problems.linked_series_first_term import linked_series_first_term
from content.problems.loan_deferred_final_payment import loan_deferred_final_payment
from content.problems.loan_extra_payment import loan_extra_payment
from content.problems.log_inverse_shifted_range import log_inverse_shifted_range
from content.problems.map_bearing_back import map_bearing_back
from content.problems.monic_factorise import problem as monic_factorise
from content.problems.monomial_quotient_indices import monomial_quotient_indices
from content.problems.monthly_growth_rate import monthly_growth_rate
from content.problems.motion_calculus import motion_calculus
from content.problems.nested_radical_equation import nested_radical_equation
from content.problems.nonlinear_simultaneous import (
    nonlinear_simultaneous,
    nonlinear_simultaneous_conic,
)
from content.problems.nonlinear_simultaneous_words import nonlinear_simultaneous_words
from content.problems.ogive_reading import ogive_reading
from content.problems.optimisation_solve import optimisation_solve
from content.problems.parabola_and_exponential import DT_LIMIT as _PE_DT_LIMIT
from content.problems.parabola_and_exponential import LIMIT as _PE_LIMIT
from content.problems.parabola_and_exponential import parabola_and_exponential
from content.problems.parabola_and_line import LIMIT as _PL_LIMIT
from content.problems.parabola_and_line import parabola_and_line
from content.problems.parabola_at_hyperbola_centre import parabola_at_hyperbola_centre
from content.problems.parabola_hyperbola import C_LIMIT as _PH_C_LIMIT
from content.problems.parabola_hyperbola import Q_LIMIT as _PH_Q_LIMIT
from content.problems.parabola_hyperbola import parabola_hyperbola
from content.problems.parabola_inverse import parabola_inverse
from content.problems.parabola_properties import parabola_properties
from content.problems.parallel_lines_circle import parallel_lines_circle
from content.problems.parallel_lines_ratio_area import parallel_lines_ratio_area
from content.problems.parallelogram_foot_area import parallelogram_foot_area
from content.problems.parallelogram_produced_side import parallelogram_produced_side
from content.problems.perpendicular_foot import perpendicular_foot
from content.problems.poster_margins import poster_margins
from content.problems.power_rule_unknowns import power_rule_unknowns
from content.problems.prism_equilateral_surface import prism_equilateral_surface
from content.problems.probability_venn import (
    prob_count_intersection,
    prob_venn_intersection,
)
from content.problems.puppet_stage import puppet_stage
from content.problems.quad_pattern_context_max import quad_pattern_context_max
from content.problems.quad_pattern_from_differences import quad_pattern_from_differences
from content.problems.quad_pattern_in_x import quad_pattern_in_x
from content.problems.quad_pattern_show import quad_pattern_show
from content.problems.quadratic_inequality import (
    quadratic_inequality,
    quadratic_inequality_rational,
)
from content.problems.quadratic_roots import problem as quadratic_factor
from content.problems.quadratic_sequence import find_n as quad_seq_find_n
from content.problems.quadrilateral_two_triangles import quadrilateral_two_triangles
from content.problems.reciprocal_simultaneous import reciprocal_simultaneous
from content.problems.reduce_sqrt_real import reduce_sqrt_real
from content.problems.reduce_to_compound_ratio import reduce_to_compound_ratio
from content.problems.regression_depreciation import regression_depreciation
from content.problems.regression_outlier import regression_outlier
from content.problems.regression_spread import regression_spread
from content.problems.regression_target import regression_target
from content.problems.rform_skills import rform_solve
from content.problems.right_triangle_circumcentre import right_triangle_circumcentre
from content.problems.root_formula_substitute_rearrange import (
    root_formula_substitute_rearrange,
)
from content.problems.segment_length_perpendicular import segment_length_perpendicular
from content.problems.semicircle_perp_chord import semicircle_perp_chord
from content.problems.series import find_n_from_sum as arith_series_find_n
from content.problems.shrinking_circles import shrinking_circles
from content.problems.sine_rule_proof import sine_rule_proof
from content.problems.sinusoid_and_tan import sinusoid_and_tan
from content.problems.slow_clock_series import slow_clock_series
from content.problems.speed_distance import speed_distance
from content.problems.speed_time_decelerate import speed_time_decelerate
from content.problems.surd_equation import surd_equation
from content.problems.surd_identity_coefficients import surd_identity_coefficients
from content.problems.tan_given_in_k import DENOMINATORS as _TGK_DENOMINATORS
from content.problems.tan_given_in_k import tan_given_in_k
from content.problems.telescoping_product import telescoping_product
from content.problems.three_event_venn import three_event_venn
from content.problems.touching_circles_similar import touching_circles_similar
from content.problems.touching_circles_tangent import touching_circles_tangent
from content.problems.tree_total_backwards import tree_total_backwards
from content.problems.triangle_area_sine import triangle_area_sine
from content.problems.triangle_construct_sss import triangle_construct_sss
from content.problems.triangle_vectors_collinear import triangle_vectors_collinear
from content.problems.trig import trig_special_angles
from content.problems.trig_graph_properties import trig_graph_solve
from content.problems.trig_half_angle_show import trig_half_angle_show
from content.problems.two_way_independent_cell import two_way_independent_cell
from content.problems.venn_totals_independence import venn_totals_independence
from content.problems.venn_two_set_counts import venn_two_set_counts
from problem_instantiation_tool.schemas import ProblemInstance


class DuplicatePredicateError(ValueError):
    """Two predicates claim the same problem id."""


# problem_id → its Problem object (drives the sweep registry), and → its predicate;
# both filled by @in_scope_of, beside each predicate.
PROBLEMS: dict = {}
PREDICATES: dict = {}


def in_scope_of(*problems):
    """Register the decorated predicate for each problem (and the problem for the
    sweep); returns the predicate unchanged."""

    def deco(predicate):
        for problem in problems:
            if problem.id in PREDICATES:
                raise DuplicatePredicateError(f"{problem.id} has two predicates")
            PREDICATES[problem.id] = predicate
            PROBLEMS[problem.id] = problem
        return predicate

    return deco


# Bounds mirror each generator's declared draw ranges. Kept here (not imported from the
# generator) on purpose: the predicate is an *independent* statement of intent, so a
# generator regression that widens a range is caught rather than silently followed.
_MONIC_ROOT_BOUND = 8  # monic_factorise draws roots in [-8, 8]
_ARITH_A_BOUND = 20  # arithmetic_sequence draws a in [-20, 20]
_ARITH_D_BOUND = 10  # ... and d in [-10, 10] \ {0}
_QUAD_ROOT_BOUND = 10  # quadratic_factor draws roots in [-10, 10]
_QUAD_COEFF_RANGE = (1, 3)  # ... leading_coeff in [1, 3]
_QUAD_SEQ_A_RANGE = (1, 2)  # quad_seq_find_n draws a in {1, 2} (a > 0: increasing)
_QUAD_SEQ_B_RANGE = (0, 6)  # ... b in [0, 6]  (b ≥ 0 keeps the vertex at n ≤ 0)
_QUAD_SEQ_C_RANGE = (-4, 6)  # ... c in [-4, 6]
_QUAD_SEQ_N_RANGE = (4, 9)  # ... the answer term index n in [4, 9]


@in_scope_of(monic_factorise)
def monic_factorise_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented problem: x² + bx + c. Read b, c only — NOT root1/root2.

    Re-derive the roots from the presented coefficients and demand they are real,
    rational, integer, distinct-or-repeated within band, with b, c non-degenerate.
    """
    p = instance.params
    b, c = p["b"], p["c"]
    reasons: list[str] = []

    if b == 0:
        reasons.append("b == 0: difference-of-squares case, excluded by this generator")
    if c == 0:
        reasons.append("c == 0: trivial zero root, excluded by this generator")

    disc = b * b - 4 * c
    if disc < 0:
        reasons.append(f"discriminant b²−4c = {disc} < 0: complex roots (out of scope)")
        return reasons  # can't reason about root band on complex roots

    root_disc = math.isqrt(disc)
    if root_disc * root_disc != disc:
        reasons.append(f"discriminant {disc} is not a perfect square: irrational roots")
        return reasons
    if (-b + root_disc) % 2 != 0:
        reasons.append(f"(-b ± √disc) is odd: roots are non-integer for b={b}, c={c}")
        return reasons

    r1 = (-b + root_disc) // 2
    r2 = (-b - root_disc) // 2
    for r in (r1, r2):
        if abs(r) > _MONIC_ROOT_BOUND:
            reasons.append(f"root {r} exceeds magnitude bound {_MONIC_ROOT_BOUND}")
    return reasons


@in_scope_of(quadratic_factor)
def quadratic_factor_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented problem: ax² + bx + c = 0, built from roots the student must
    recover by factorising. Check band and integrality of those roots and the
    leading coefficient — b and c follow from them, so bounding them bounds the
    printed coefficients too."""
    p = instance.params
    reasons: list[str] = []

    for key in ("root1", "root2"):
        r = p[key]
        if int(r) != r:
            reasons.append(f"{key}={r} is not an integer")
        elif abs(r) > _QUAD_ROOT_BOUND:
            reasons.append(f"{key}={r} exceeds magnitude bound {_QUAD_ROOT_BOUND}")

    a = p["leading_coeff"]
    lo, hi = _QUAD_COEFF_RANGE
    if not (lo <= a <= hi):
        reasons.append(f"leading_coeff={a} outside [{lo}, {hi}]")
    return reasons


@in_scope_of(nth_term_formula)
def arith_nth_term_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented problem: the first three terms t1, t2, t3. Recompute the common
    difference from the presented terms and demand a genuine arithmetic sequence with
    non-zero integer d, first term and d within band."""
    p = instance.params
    t1, t2, t3 = p["t1"], p["t2"], p["t3"]
    reasons: list[str] = []

    d = t2 - t1
    if t3 - t2 != d:
        reasons.append(
            f"terms {t1}, {t2}, {t3} are not arithmetic (gaps {d} vs {t3 - t2})"
        )
    if d == 0:
        reasons.append("common difference 0: constant sequence, excluded")
    if abs(d) > _ARITH_D_BOUND:
        reasons.append(f"|d|={abs(d)} exceeds bound {_ARITH_D_BOUND}")
    if abs(t1) > _ARITH_A_BOUND:
        reasons.append(f"|a|={abs(t1)} exceeds bound {_ARITH_A_BOUND}")
    return reasons


@in_scope_of(quad_seq_find_n)
def quad_seq_find_n_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented problem: three terms t1, t2, t3 of a quadratic sequence and a target
    value; the tutee is asked *which term* equals the target.

    The load-bearing property is that "which term" has ONE unambiguous answer that the
    tutee can reach by rational methods: the induced quadratic ``a n² + b n + c =
    target`` must have a perfect-square discriminant (rational roots, no surds) and
    exactly one positive-integer root (no ± ambiguity, no second valid term index).
    We recover a, b, c from the presented terms — NOT from the generator's stored
    coefficients — so a construction regression that leaks an ambiguous or irrational
    solve is caught here.
    """
    p = instance.params
    t1, t2, t3, target = p["t1"], p["t2"], p["t3"], p["target"]
    reasons: list[str] = []

    d1 = t2 - t1  # first first-difference = 3a + b
    second_diff = (t3 - t2) - d1  # = 2a for a genuine quadratic sequence
    if second_diff == 0:
        reasons.append(f"second difference 0: terms {t1}, {t2}, {t3} are not quadratic")
        return reasons
    if second_diff % 2 != 0:
        reasons.append(f"second difference {second_diff} is odd: a is non-integer")
        return reasons

    a = second_diff // 2
    b = d1 - 3 * a
    c = t1 - a - b

    a_lo, a_hi = _QUAD_SEQ_A_RANGE
    if not (a_lo <= a <= a_hi):
        reasons.append(f"a={a} outside [{a_lo}, {a_hi}] (needs a>0 for a unique term)")
    b_lo, b_hi = _QUAD_SEQ_B_RANGE
    if not (b_lo <= b <= b_hi):
        reasons.append(f"b={b} outside [{b_lo}, {b_hi}]")
    c_lo, c_hi = _QUAD_SEQ_C_RANGE
    if not (c_lo <= c <= c_hi):
        reasons.append(f"c={c} outside [{c_lo}, {c_hi}]")

    # Induced equation: a n² + b n + (c − target) = 0.
    disc = b * b - 4 * a * (c - target)
    if disc < 0:
        reasons.append(f"discriminant {disc} < 0: no real term solves T_n = {target}")
        return reasons
    root_disc = math.isqrt(disc)
    if root_disc * root_disc != disc:
        reasons.append(f"discriminant {disc} is not a perfect square: irrational n")
        return reasons

    positive_int_roots = []
    for sign in (root_disc, -root_disc):
        num = -b + sign
        if num % (2 * a) == 0:
            n = num // (2 * a)
            if n >= 1:
                positive_int_roots.append(n)
    positive_int_roots = sorted(set(positive_int_roots))
    if len(positive_int_roots) != 1:
        reasons.append(
            f"T_n = {target} has {len(positive_int_roots)} positive-integer "
            f"solutions {positive_int_roots}: 'which term' is ambiguous"
        )
        return reasons

    n_lo, n_hi = _QUAD_SEQ_N_RANGE
    n = positive_int_roots[0]
    if not (n_lo <= n <= n_hi):
        reasons.append(f"answer term n={n} outside [{n_lo}, {n_hi}]")
    return reasons


# ── sequence solve-mode family (ladder 3) ───────────────────────────────────────
#
# Each of these is a *solve-for-the-unknown* draw: the answer (a term index n, a
# missing middle term, a first term / ratio) is derived, and its cleanliness rests on
# a generator invariant (monotonicity, a positive geometric mean, an odd gap for a
# negative ratio). The predicate re-derives that answer from the *presented* terms and
# demands it is unique, integer, and in band — so a construction regression that widens
# a range and leaks a non-integer / ambiguous / sign-hidden solve is caught here.
_ARITH_FIND_N_RANGE = (5, 50)  # arith_seq_find_n: answer index n in [5, 50]
_ARITH_MISS_D_BOUND = 10  # find_missing / from_two_terms share the arith |d| ≤ 10 band
_ARITH_FROM2T_A_BOUND = 15  # arith_seq_from_two_terms: first term a in [−15, 15]
_GEO_FIND_N_RANGE = (4, 8)  # geo_seq_find_n: answer index n (4 on a shrinking draw)
_GEO_R_ABS = (2, 3)  # geometric ratio magnitude |r| in {2, 3}
_GEO_SHRINK_Q_MAX = 4  # ... or a reciprocal 1/q, q up to 4 (radii halve, areas quarter)
_ASERIES_A_RANGE = (1, 10)  # arith_series_find_n: first term a in [1, 10]
_ASERIES_D_RANGE = (1, 6)  # ... difference d in [1, 6]  (a>0, d>0 ⇒ unique positive n)
_ASERIES_N_RANGE = (5, 12)  # ... answer number-of-terms n in [5, 12]


@in_scope_of(arith_seq_find_n)
def arith_find_n_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: an arithmetic sequence (first term a, difference d) and a target;
    the tutee solves a + (n−1)d = target for the term index n. Read a, d, target — the
    answer must be a positive integer in band (non-integer ⇒ no term equals it)."""
    p = instance.params
    a, d, target = p["a"], p["d"], p["target"]
    reasons: list[str] = []
    if d == 0:
        reasons.append("common difference 0: 'which term' is undefined")
        return reasons
    if abs(d) > _ARITH_MISS_D_BOUND:
        reasons.append(f"|d|={abs(d)} exceeds bound {_ARITH_MISS_D_BOUND}")
    if abs(a) > _ARITH_A_BOUND:
        reasons.append(f"|a|={abs(a)} exceeds bound {_ARITH_A_BOUND}")
    num = target - a
    if num % d != 0:
        reasons.append(
            f"(target − a)/d = ({num})/({d}) is not an integer: no term equals {target}"
        )
        return reasons
    n = num // d + 1
    n_lo, n_hi = _ARITH_FIND_N_RANGE
    if n < 1:
        reasons.append(f"solved index n={n} is not a positive term")
    elif not (n_lo <= n <= n_hi):
        reasons.append(f"answer index n={n} outside [{n_lo}, {n_hi}]")
    return reasons


@in_scope_of(arith_seq_find_missing)
def arith_find_missing_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: three consecutive arithmetic terms with the middle blank — t_before,
    ?, t_after. The missing term is the average (t_before + t_after)/2; it must be an
    integer (the gap t_after − t_before is even = 2d), with a nonzero d in band."""
    p = instance.params
    tb, ta = p["t_before"], p["t_after"]
    reasons: list[str] = []
    gap = ta - tb
    if gap % 2 != 0:
        reasons.append(
            f"gap t_after − t_before = {gap} is odd: middle term (t_b+t_a)/2 is not "
            f"an integer"
        )
        return reasons
    d = gap // 2
    if d == 0:
        reasons.append("common difference 0: constant run, excluded")
    if abs(d) > _ARITH_MISS_D_BOUND:
        reasons.append(f"|d|={abs(d)} exceeds bound {_ARITH_MISS_D_BOUND}")
    return reasons


@in_scope_of(arith_seq_from_two_terms)
def arith_from_two_terms_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: two terms T_p and T_q of an arithmetic sequence (p < q). The tutee
    solves d = (T_q − T_p)/(q − p) then a = T_p − (p−1)d. In scope when d is a nonzero
    integer in band and a is in band — a naive draw leaks a non-integer d."""
    p = instance.params
    pp, qq, tp, tq = p["p"], p["q"], p["tp"], p["tq"]
    reasons: list[str] = []
    if qq <= pp:
        reasons.append(f"term positions not increasing: p={pp}, q={qq}")
        return reasons
    span = qq - pp
    if (tq - tp) % span != 0:
        reasons.append(
            f"d = (T_q − T_p)/(q − p) = ({tq - tp})/({span}) is not an integer"
        )
        return reasons
    d = (tq - tp) // span
    if d == 0:
        reasons.append("common difference 0: constant sequence, excluded")
    if abs(d) > _ARITH_MISS_D_BOUND:
        reasons.append(f"|d|={abs(d)} exceeds bound {_ARITH_MISS_D_BOUND}")
    a = tp - (pp - 1) * d
    if abs(a) > _ARITH_FROM2T_A_BOUND:
        reasons.append(f"first term a={a} exceeds bound {_ARITH_FROM2T_A_BOUND}")
    return reasons


@in_scope_of(geo_seq_find_n)
def geo_find_n_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a geometric sequence t1, t2, t3 and a target; the tutee solves
    a·r^(n−1) = target for the term index n. Recover r from the terms and divide the
    target down by r: it must bottom out at the first term for a unique integer n in
    band (a target that is not a·r^(n−1) means no term equals it)."""
    p = instance.params
    t1, t2, t3, target = p["t1"], p["t2"], p["t3"], p["target"]
    reasons: list[str] = []
    if t1 == 0 or t2 == 0:
        reasons.append("first term 0: not a geometric sequence")
        return reasons
    # Rational throughout: the ratio may be a reciprocal (a shrinking sequence),
    # where integer division silently reports r = 0 and every check passes.
    r = sympy.Rational(t2, t1)
    if sympy.Rational(t3, t2) != r:
        reasons.append(f"terms {t1}, {t2}, {t3} are not geometric")
        return reasons
    r_lo, r_hi = _GEO_R_ABS
    shrink_ok = r > 0 and (1 / r).is_Integer and 2 <= 1 / r <= _GEO_SHRINK_Q_MAX
    if not (r.is_Integer and r_lo <= abs(r) <= r_hi) and not shrink_ok:
        reasons.append(
            f"ratio r={r} is neither an integer with |r| in [{r_lo}, {r_hi}] nor "
            f"a reciprocal 1/q with q up to {_GEO_SHRINK_Q_MAX}"
        )
        return reasons
    quotient = sympy.Rational(target, t1)
    n_minus_1 = 0
    while quotient != 1 and n_minus_1 <= _GEO_FIND_N_RANGE[1]:
        quotient /= r
        n_minus_1 += 1
    if quotient != 1:
        reasons.append(
            f"target {target} is not a term a·r^(n−1): no integer n solves it"
        )
        return reasons
    n = n_minus_1 + 1
    n_lo, n_hi = _GEO_FIND_N_RANGE
    if not (n_lo <= n <= n_hi):
        reasons.append(f"answer index n={n} outside [{n_lo}, {n_hi}]")
    return reasons


@in_scope_of(geo_seq_find_missing)
def geo_find_missing_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: three consecutive geometric terms with the middle blank — t_before,
    ?, t_after (positive by construction). The missing term is the geometric mean
    √(t_before·t_after); in scope when that product is a perfect square (integer mean,
    no surd) and the induced ratio √(t_after/t_before) is a valid integer in band."""
    p = instance.params
    tb, ta = p["t_before"], p["t_after"]
    reasons: list[str] = []
    if tb <= 0 or ta <= 0:
        reasons.append(
            f"non-positive terms t_before={tb}, t_after={ta}: ± mean ambiguity"
        )
        return reasons
    prod = tb * ta
    root = math.isqrt(prod)
    if root * root != prod:
        reasons.append(
            f"t_before·t_after = {prod} is not a perfect square: geometric mean is "
            f"irrational"
        )
        return reasons
    if ta % tb != 0:
        reasons.append(f"t_after/t_before = {ta}/{tb} is not r²: non-integer ratio")
        return reasons
    r_sq = ta // tb
    r = math.isqrt(r_sq)
    if r * r != r_sq:
        reasons.append(
            f"t_after/t_before = {r_sq} is not a perfect square: r irrational"
        )
        return reasons
    r_lo, r_hi = _GEO_R_ABS
    if not (r_lo <= r <= r_hi):
        reasons.append(f"ratio r={r} outside [{r_lo}, {r_hi}]")
    return reasons


@in_scope_of(geo_seq_from_two_terms)
def geo_from_two_terms_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: two terms T_p and T_q of a geometric sequence (p < q). The tutee
    solves r^(q−p) = T_q/T_p for r, then a. In scope when r is a unique integer in
    band: the ratio must be an exact (q−p)-th power, and — crucially — an EVEN gap must
    not hide the sign of r (T_q/T_p > 0 leaves r = ±root indistinguishable). The stored
    answer r is cross-checked, so a draw whose r is not recoverable from the terms is
    caught."""
    p = instance.params
    pp, qq, tp, tq, stored_r = p["p"], p["q"], p["tp"], p["tq"], p["r"]
    reasons: list[str] = []
    if qq <= pp:
        reasons.append(f"term positions not increasing: p={pp}, q={qq}")
        return reasons
    if tp == 0:
        reasons.append("T_p = 0: not a geometric sequence")
        return reasons
    gap = qq - pp
    if tq % tp != 0:
        reasons.append(f"T_q/T_p = {tq}/{tp} is not integer: ratio is not r^(q−p)")
        return reasons
    ratio = tq // tp
    approx = round(abs(ratio) ** (1.0 / gap))
    r_abs = next(
        (c for c in (approx - 1, approx, approx + 1) if c > 0 and c**gap == abs(ratio)),
        None,
    )
    if r_abs is None:
        reasons.append(
            f"T_q/T_p = {ratio} is not a perfect (q−p)-th power: r irrational"
        )
        return reasons
    r_lo, r_hi = _GEO_R_ABS
    if not (r_lo <= r_abs <= r_hi):
        reasons.append(f"ratio |r|={r_abs} outside [{r_lo}, {r_hi}]")
    if gap % 2 == 0 and stored_r < 0:
        reasons.append(
            f"even gap {gap} hides the sign of r: stored r={stored_r} not recoverable "
            f"from T_p, T_q"
        )
    if abs(stored_r) != r_abs:
        reasons.append(f"stored r={stored_r} disagrees with recovered |r|={r_abs}")
    return reasons


@in_scope_of(arith_series_find_n)
def arith_series_find_n_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: an arithmetic series (first term a, difference d) and the sum S_n of
    its first n terms; the tutee solves the quadratic d·n² + (2a − d)·n − 2·S_n = 0 for
    n. In scope when there is exactly ONE positive-integer n in band — a naive draw
    (e.g. a non-increasing partial-sum) leaks a second positive root or irrational n."""
    p = instance.params
    a, d, sn = p["a"], p["d"], p["sn"]
    reasons: list[str] = []
    a_lo, a_hi = _ASERIES_A_RANGE
    d_lo, d_hi = _ASERIES_D_RANGE
    if not (a_lo <= a <= a_hi):
        reasons.append(f"a={a} outside [{a_lo}, {a_hi}]")
    if not (d_lo <= d <= d_hi):
        reasons.append(f"d={d} outside [{d_lo}, {d_hi}]")
    A, B, C = d, 2 * a - d, -2 * sn
    if A == 0:
        reasons.append("d = 0: partial sum is linear, not a solvable quadratic in n")
        return reasons
    disc = B * B - 4 * A * C
    if disc < 0:
        reasons.append(f"discriminant {disc} < 0: no real n solves S_n = {sn}")
        return reasons
    root = math.isqrt(disc)
    if root * root != disc:
        reasons.append(f"discriminant {disc} is not a perfect square: n is irrational")
        return reasons
    positive_int_roots = []
    for sign in (root, -root):
        num = -B + sign
        if num % (2 * A) == 0:
            n = num // (2 * A)
            if n >= 1:
                positive_int_roots.append(n)
    positive_int_roots = sorted(set(positive_int_roots))
    if len(positive_int_roots) != 1:
        reasons.append(
            f"S_n = {sn} has {len(positive_int_roots)} positive-integer solutions "
            f"{positive_int_roots}: number of terms is ambiguous"
        )
        return reasons
    n = positive_int_roots[0]
    n_lo, n_hi = _ASERIES_N_RANGE
    if not (n_lo <= n <= n_hi):
        reasons.append(f"answer n={n} outside [{n_lo}, {n_hi}]")
    return reasons


# ── probability Venn "find the intersection" family (ladder 5) ───────────────────
#
# Both are solve-for-unknown: the tutee recovers the intersection from the other three
# quantities via inclusion–exclusion. The F1 surface is *Venn consistency* — the
# recovered intersection must be a legal region (0 < it ≤ min of the two sets, and the
# union ≤ the whole). A naive draw leaks an impossible Venn (a union too small, counts
# exceeding the total); the predicate re-derives the intersection and rejects it.


@in_scope_of(prob_venn_intersection)
def prob_venn_intersection_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: P(A), P(B), P(A∪B). The tutee solves P(A∩B) = P(A)+P(B)−P(A∪B).
    In scope when that intersection is a legal probability consistent with a Venn
    diagram: 0 < P(A∩B) ≤ min(P(A), P(B)), each value in [0, 1], and P(A∪B) ≤ 1."""
    p = instance.params
    pa, pb, paub = p["p_a"], p["p_b"], p["p_aub"]
    reasons: list[str] = []
    for name, v in (("P(A)", pa), ("P(B)", pb), ("P(A∪B)", paub)):
        if not (0 <= v <= 1):
            reasons.append(f"{name} = {v} is not a probability in [0, 1]")
    if paub > 1:
        reasons.append(f"P(A∪B) = {paub} exceeds 1")
    p_ab = pa + pb - paub
    if p_ab <= 0:
        reasons.append(f"P(A∩B) = {p_ab} ≤ 0: events disjoint or Venn inconsistent")
    if p_ab > min(pa, pb):
        reasons.append(
            f"P(A∩B) = {p_ab} exceeds min(P(A), P(B)) = {min(pa, pb)}: impossible Venn"
        )
    return reasons


@in_scope_of(prob_count_intersection)
def prob_count_intersection_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: n(A), n(B), n(neither), n(total). The tutee solves
    n(A∩B) = n(A) + n(B) + n(neither) − n(total). In scope when that count is a legal
    Venn region: 0 ≤ n(A∩B) ≤ min(n(A), n(B)), and no single count exceeds the total."""
    p = instance.params
    nt, na, nb, nn = p["n_total"], p["n_a"], p["n_b"], p["n_neither"]
    reasons: list[str] = []
    if nn < 0:
        reasons.append(f"n(neither) = {nn} is negative")
    n_ab = na + nb + nn - nt
    if n_ab < 0:
        reasons.append(f"n(A∩B) = {n_ab} < 0: counts exceed the total (inconsistent)")
    if n_ab > min(na, nb):
        reasons.append(
            f"n(A∩B) = {n_ab} exceeds min(n(A), n(B)) = {min(na, nb)}: impossible"
        )
    if na > nt or nb > nt:
        reasons.append(f"a single-set count exceeds the total {nt}")
    return reasons


@in_scope_of(three_event_venn)
def three_event_venn_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: N, P(A and B and C), n(B and C), n(A and B, not C), n(B), A and C
    never without B, A and B independent, and only C = none. The tutee recovers
    n(A) from independence and then every region; in scope when each comes out a
    whole number of people, none is negative, at least one person is in none (the
    stem says so), and independence holds for the n(A) it gives."""
    p = instance.params
    n, n_b = p["n_total"], p["n_b"]
    reasons: list[str] = []
    abc = p["p_abc"] * n
    if not abc.is_integer or abc < 1:
        reasons.append(f"P(A and B and C) × N = {abc} is not a whole count of people")
        return reasons
    n_ab = p["ab_only"] + abc
    n_a = sympy.Rational(n_ab * n, n_b)
    if not n_a.is_integer:
        reasons.append(f"independence gives n(A) = {n_a}, not a whole count")
        return reasons
    if n_a * n_b != n_ab * n:
        reasons.append("A and B are not independent for the n(A) recovered")
    regions = {
        "only A": n_a - n_ab,
        "only B and C": p["n_bc"] - abc,
        "only B": n_b - n_ab - (p["n_bc"] - abc),
    }
    rest = n - (n_a + n_b - n_ab)  # outside A and B: only C + none
    for name, k in regions.items():
        if k < 0:
            reasons.append(f"{name} = {k} is negative")
    if rest % 2:
        reasons.append(
            f"only C + none = {rest} is odd: the halving gives no whole count"
        )
    elif rest // 2 < 1:
        reasons.append(f"none = {rest // 2}, but the stem says someone is in none")
    return reasons


@in_scope_of(quad_pattern_in_x)
def quad_pattern_in_x_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: four terms, some of the form px + q, and a target K. The tutee
    equates the two second differences to find x, reads off Tₙ, then solves the
    sum of the first n first differences against K as a quadratic inequality. In
    scope when x is the one solution, the pattern with it is quadratic, the
    inequality's other critical value is negative (so "reject it, n > 0" is all
    the choosing there is), and its answer is the first n by counting."""
    p = instance.params
    x, n = sympy.symbols("x n")
    t = [pi * x + qi for pi, qi in zip(p["ps"], p["qs"], strict=True)]
    reasons: list[str] = []
    sols = sympy.solve(sympy.Eq(t[2] - 2 * t[1] + t[0], t[3] - 2 * t[2] + t[1]), x)
    if len(sols) != 1:
        reasons.append(f"equal second differences give x = {sols}, not one value")
        return reasons
    v = [term.subs(x, sols[0]) for term in t]
    a = sympy.Rational(v[2] - 2 * v[1] + v[0], 2)
    if a == 0:
        reasons.append(f"with x = {sols[0]} the pattern {v} is not quadratic")
        return reasons
    first = v[1] - v[0]
    k = p["target"]
    s_n = n / 2 * (2 * first + (n - 1) * 2 * a)
    roots = sorted(sympy.solve(sympy.expand(s_n - k), n), key=float)
    if len(roots) != 2 or not all(r.is_real for r in roots):
        reasons.append(f"the sum never passes {k}")
        return reasons
    if roots[0] >= 0:
        reasons.append(f"the other critical value {roots[0]} is not negative")
    by_inequality = sympy.floor(roots[1]) + 1
    falls = a < 0
    count = 1
    while not (s_n.subs(n, count) < k if falls else s_n.subs(n, count) > k):
        count += 1
        if count > 1000:
            reasons.append(f"no n up to 1000 takes the sum past {k}")
            return reasons
    if count != by_inequality:
        reasons.append(
            f"counting gives n = {count}, the inequality n = {by_inequality}"
        )
    return reasons


@in_scope_of(slow_clock_series)
def slow_clock_series_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the start and end times on clock A, the interval b, the fraction
    f clock B moves in the first interval and the ratio r after it, and a later
    time T. The tutee counts the intervals, sums the geometric series, rounds to
    the nearest minute, then compares T with S∞. In scope when the intervals fit
    the time exactly, the hand slows (0 < r < 1), a = f·b has one decimal place at
    most, Sₙ is not near enough a half minute to make the rounding a judgement
    call, and T is past the rounded time and not on S∞ itself."""
    p = instance.params

    def minutes(t: str) -> int:
        h, m = t.split(":")
        return 60 * int(h) + int(m)

    reasons: list[str] = []
    b, f, r = p["b"], sympy.Rational(p["f"]), sympy.Rational(p["r"])
    start = minutes(p["start"])
    d = minutes(p["end"]) - start
    if d <= 0 or d % b:
        reasons.append(f"{d} minutes is not a whole number of {b}-minute intervals")
        return reasons
    if not 0 < r < 1:
        reasons.append(f"r = {r}: the hand does not slow, no S∞")
        return reasons
    a = f * b
    if not (10 * a).is_integer:
        reasons.append(f"a = {a} has more than one decimal place")
    n = d // b
    s_n = a * (1 - r**n) / (1 - r)
    if abs(s_n - sympy.floor(s_n) - sympy.Rational(1, 2)) < sympy.Rational(1, 20):
        reasons.append(f"S_{n} = {float(s_n):.3f} is too near a half minute to round")
    k = minutes(p["target"]) - start
    if k <= sympy.floor(s_n + sympy.Rational(1, 2)):
        reasons.append(f"T is {k} minutes on, not past the time clock B shows")
    if k == a / (1 - r):
        reasons.append(f"T is on S∞ = {k}, the limit the clock never reaches")
    return reasons


@in_scope_of(arith_series_term_sum_sigma)
def arith_series_term_sum_sigma_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the first three terms of a series, a value v, and a Σ from n = m
    to N of a linear term. The tutee checks the series is arithmetic, solves
    Tₙ = v, finds Sₙ, and evaluates the Σ as S_N − S_(m−1). In scope when the
    three terms step by the same d, v is a whole term of the series, the Σ's
    term is the series' own and it runs from part-way to that term, and Sₙ
    simplifies to two terms with whole coefficients."""
    p = instance.params
    reasons: list[str] = []
    t1, t2, t3 = p["terms"]
    d = t2 - t1
    if t3 - t2 != d or d == 0:
        reasons.append(f"{t1}; {t2}; {t3} is not an arithmetic series")
        return reasons
    big_n = sympy.Rational(p["value"] - t1, d) + 1
    if not (big_n.is_integer and big_n >= 1):
        reasons.append(f"{p['value']} is not a term: n = {big_n}")
        return reasons
    if p["n_term"] != big_n or not 1 < p["m"] < big_n:
        reasons.append(
            f"the Σ from {p['m']} to {p['n_term']} does not end at T_{big_n}"
        )
    if d % 2:
        reasons.append(f"d = {d} is odd: Sₙ has halves")
    if 2 * t1 == d:
        reasons.append(f"a = d/2 = {t1}: Sₙ has no n term")
    return reasons


@in_scope_of(home_loan_term_total)
def home_loan_term_total_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the price, the deposit, the rate (p.a. compounded monthly), the
    monthly instalment and a whole number of years Y. The tutee takes the loan as
    price less deposit, solves the present-value annuity for n by logs, then adds
    Y years of instalments to the deposit. In scope when the deposit leaves a
    loan, the instalment beats the first month's interest (else the debt never
    clears), and the loan is still being repaid at the end of year Y."""
    p = instance.params
    reasons: list[str] = []
    loan = p["price"] - p["deposit"]
    if loan <= 0:
        reasons.append(f"a deposit of {p['deposit']} leaves no loan")
        return reasons
    i = p["rate"] / 1200
    if p["payment"] <= loan * i:
        reasons.append(
            f"an instalment of {p['payment']} does not beat the interest "
            f"{loan * i:.2f}: the loan never clears"
        )
        return reasons
    months = -math.log(1 - loan * i / p["payment"]) / math.log(1 + i)
    if not 1 <= p["years_on"] <= months / 12:
        reasons.append(
            f"Y = {p['years_on']} is not a whole year within the "
            f"{months:.2f}-month term"
        )
    return reasons


@in_scope_of(grouped_ogive)
def grouped_ogive_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: classes of width 10 and their frequencies. The tutee names the
    modal class, sums the cumulative column, draws the ogive and reads the median
    at n/2. In scope when the classes are 10 wide inside 0–100, every frequency
    is a positive whole number (so the ogive rises across every class) and one
    class has the largest frequency."""
    p = instance.params
    bounds, freqs = p["bounds"], p["freqs"]
    reasons: list[str] = []
    if bounds[0] < 0 or bounds[-1] > 100:
        reasons.append(f"classes run {bounds[0]}–{bounds[-1]}, outside 0–100")
    if any(b - a != 10 for a, b in zip(bounds, bounds[1:])):
        reasons.append("the classes are not all 10 wide")
    if any(not isinstance(f, int) or f < 1 for f in freqs):
        reasons.append(f"a frequency in {freqs} is not a positive whole number")
    elif freqs.count(max(freqs)) != 1:
        reasons.append(f"two classes share the largest frequency {max(freqs)}")
    return reasons


@in_scope_of(box_whisker_in_x)
def box_whisker_in_x_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the minimum, quartiles and median as expressions in x, the
    maximum as a number, and the IQR. The tutee solves Q₃ − Q₁ = IQR for x and
    substitutes. In scope when that equation has one solution, a whole number,
    and at it the five values are whole percentages, in order, inside 0–100."""
    p = instance.params
    x = sympy.Symbol("x")
    exprs = {k: (c * x + e) / d for k, (c, e, d) in p["coeffs"].items()}
    reasons: list[str] = []
    sols = sympy.solve(sympy.Eq(exprs["q3"] - exprs["q1"], p["iqr"]), x)
    if len(sols) != 1 or not sols[0].is_integer:
        reasons.append(f"Q₃ − Q₁ = {p['iqr']} does not give one whole x: {sols}")
        return reasons
    five = [exprs[k].subs(x, sols[0]) for k in ("min", "q1", "median", "q3")]
    five.append(p["maximum"])
    if not all(sympy.sympify(v).is_integer for v in five):
        reasons.append(f"the five values {five} are not all whole percentages")
    elif not (0 <= five[0] and five[-1] <= 100):
        reasons.append(f"the five values {five} leave 0–100")
    elif any(b <= a for a, b in zip(five, five[1:])):
        reasons.append(f"the five values {five} are not in order")
    return reasons


@in_scope_of(circle_diameter_tangent)
def circle_diameter_tangent_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the circle (x − a)² + (y − b)² = r², the line y = mx + c that
    cuts it at T and V (which has the smaller x), the diameter TMR, the tangent
    at R, the points A and C of a second circle on diameter AC, and the sign of
    k. The tutee solves the line into the circle for T and V, takes R = 2M − T,
    the tangent ⊥ TR, then subtracts the circles for their common chord. In
    scope when the line cuts the circle at two whole-number points off the
    diameter, TR and the tangent each have a gradient, the second circle cuts
    the first at two points, and the chord has a y = mx + c form."""
    p = instance.params
    x = sympy.Symbol("x")
    a, b, r, m, c = p["a"], p["b"], p["r"], p["line_m"], p["line_c"]
    reasons: list[str] = []
    roots = sorted(sympy.solve((x - a) ** 2 + (m * x + c - b) ** 2 - r**2, x))
    if len(roots) != 2 or not all(rt.is_integer for rt in roots):
        reasons.append(f"y = {m}x + {c} does not cut the circle at two whole x")
        return reasons
    tx = roots[0] if p["t_left"] else roots[1]
    ty = m * tx + c
    if tx == a or ty == b:
        reasons.append(f"T({tx}; {ty}) is level with M: TR or the tangent is upright")
    if m * a + c == b:
        reasons.append("the line passes through M, so V is R")
    chord_y = 2 * b - p["A"][1] - p["C"][1]
    if chord_y == 0:
        reasons.append("the common chord is vertical")
    (ax, ay), (cx, cy) = p["A"], p["C"]
    nx, ny = sympy.Rational(ax + cx, 2), sympy.Rational(ay + cy, 2)
    rho = sympy.sqrt(sympy.Rational((ax - cx) ** 2 + (ay - cy) ** 2, 4))
    d = sympy.sqrt((nx - a) ** 2 + (ny - b) ** 2)
    if not abs(r - rho) < d < r + rho:
        reasons.append("the circle on AC does not cut the first circle twice")
    if p["k_sign"] not in (1, -1):
        reasons.append(f"k_sign {p['k_sign']} is not ±1")
    return reasons


@in_scope_of(parallel_lines_circle)
def parallel_lines_circle_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: C(0; c) and F(0; f) on the y-axis, B the midpoint of AC, the
    equation of AE, and S. The tutee doubles B − C for A, takes LF parallel to AS
    through F, equates AE and LF for E, shows FS ⊥ AS so CF is a diameter, and
    subtracts inclinations for the angle at E. In scope when C is above the
    x-axis and F below it, A is above it and on AE, AS has a gradient, AE meets
    LF at a whole-number point strictly between G and F, and S is on AS with
    FS ⊥ AS."""
    p = instance.params
    c, f, (bx, by) = p["c"], p["f"], p["B"]
    m_ae, c_ae = sympy.Rational(p["ae_m"]), sympy.Rational(p["ae_c"])
    reasons: list[str] = []
    if not f < 0 < c:
        reasons.append(f"C(0; {c}) and F(0; {f}) are not either side of the x-axis")
    if bx == 0 or by == c:
        reasons.append(f"AS through B({bx}; {by}) and C has no slope across the axes")
        return reasons
    ax, ay = 2 * bx, 2 * by - c
    if ay <= 0:
        reasons.append(f"A({ax}; {ay}) is not above the x-axis")
    if m_ae * ax + c_ae != ay:
        reasons.append(f"A({ax}; {ay}) is not on AE")
    m = sympy.Rational(by - c, bx)
    if m_ae == m:
        reasons.append("AE is parallel to LF")
        return reasons
    ex = (f - c_ae) / (m_ae - m)
    ey = m * ex + f
    if not (ex.is_integer and ey.is_integer):
        reasons.append(f"E({ex}; {ey}) is not a whole-number point")
    if not 0 < ex / (-f / m) < 1:
        reasons.append("E is not between G and F")
    sx, sy = (sympy.Rational(v) for v in p["S"])
    if sy != m * sx + c:
        reasons.append("S is not on AS")
    elif sx == 0 or (sy - f) / sx * m != -1:
        reasons.append("FS is not perpendicular to AS")
    return reasons


@in_scope_of(sinusoid_and_tan)
def sinusoid_and_tan_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f(x) = a·sin(x − p) or a·cos(x − p) drawn on [−180°; 180°], g(x)
    = k·tan x to sketch, x₀ and a sideways shift s. The tutee reads the amplitude
    and where f rises or falls, sketches g, evaluates g − f at x₀ by special
    angles, counts crossings on the sketch, and moves g's asymptotes by s. In scope
    when f is a true shift (p not a multiple of 90°), x₀ gives special-angle values,
    the curves cross at clearly separate points without nearly touching, and h has
    two asymptotes strictly inside the domain."""
    p = instance.params
    fn, a, ph, k, x0, s = p["fn"], p["a"], p["p"], p["k"], p["x0"], p["shift"]
    reasons: list[str] = []
    if ph % 90 == 0:
        reasons.append(f"p = {ph}° turns f into an unshifted sin or cos")
    if x0 % 45 != 0 or x0 % 180 == 90:
        reasons.append(f"tan {x0}° is not 0 or ±1")
    if (x0 - ph) % 30 != 0 and (x0 - ph) % 45 != 0:
        reasons.append(f"{x0}° − {ph}° is not a special angle")
    inside = [x for x in range(-179, 180) if (x - s) % 180 == 90]
    if len(inside) != 2:
        reasons.append(f"h has asymptotes {inside} inside the domain, not two")

    def d(x):
        t = math.radians(x - ph)
        wave = math.sin(t) if fn == "sin" else math.cos(t)
        return k * math.tan(math.radians(x)) - a * wave

    roots: list[float] = []
    for lo, hi in ((-180.0, -90.0), (-90.0, 90.0), (90.0, 180.0)):
        xs = [lo + 0.013 + i * 0.05 for i in range(int((hi - lo) / 0.05) - 1)]
        vs = [d(x) for x in xs]
        for i in range(1, len(xs) - 1):
            if (vs[i] > 0) != (vs[i + 1] > 0):
                roots.append(xs[i])
            elif (vs[i - 1] > 0) == (vs[i] > 0) and abs(vs[i]) <= min(
                abs(vs[i - 1]), abs(vs[i + 1])
            ):
                if abs(vs[i]) < 0.2:
                    reasons.append(f"g and f nearly touch near x = {xs[i]:.0f}°")
    if any(r1 - r0 < 5 for r0, r1 in zip(roots, roots[1:])):
        reasons.append("two crossings of g and f are too close to count on a sketch")
    if len(roots) != int(p["answer_count"]):
        reasons.append(f"g = f has {len(roots)} solutions, not {p['answer_count']}")
    return reasons


@in_scope_of(cubic_level_model)
def cubic_level_model_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: V(t) = a·t²(t − q) + c on 0 ≤ t ≤ q, a volume, and which way it
    turns and changes fastest. The tutee expands, solves V′ = 0 rejecting the
    start, and solves V″ = 0. In scope when V′ = 0 has one root inside the
    interval, a whole day, at which V is the extreme the card names over the
    whole interval, V″ = 0 is a whole day inside it, and V stays positive."""
    p = instance.params
    t = sympy.Symbol("t")
    a, q, c = p["a"], p["q"], p["c"]
    reasons: list[str] = []
    v = a * t**2 * (t - q) + c
    vp = sympy.diff(v, t)
    inside = [r for r in sympy.solve(vp, t) if 0 < r < q]
    if len(inside) != 1 or not inside[0].is_integer:
        reasons.append(f"V′ = 0 gives {inside} inside the interval, not one whole day")
        return reasons
    (te,) = inside
    ends = (v.subs(t, 0), v.subs(t, q))
    least = v.subs(t, te) < min(ends)
    word = p["extreme_word"]
    if (word == "least") != least or (word == "greatest") == least:
        reasons.append(f"V({te}) is not the {word} volume on the interval")
    (tf,) = sympy.solve(sympy.diff(vp, t), t)
    if not (tf.is_integer and 0 < tf < q):
        reasons.append(f"V″ = 0 at t = {tf}, not a whole day inside the interval")
    if min(v.subs(t, te), *ends) <= 0:
        reasons.append("V is not positive on the interval: not a volume")
    return reasons


@in_scope_of(cubic_double_root)
def cubic_double_root_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: h's leading coefficient a, its x-intercepts A and C with a turning
    point at C, B its y-intercept, and a tangent's tan θ and side. The tutee writes
    h = a(x − C)²(x − A) and works from it. In scope when A and C are distinct and
    off the y-axis (else B sits on one of them), the point of inflection is whole,
    and h′(x) = tan θ has two roots of which the side keeps exactly one, a whole
    number."""
    p = instance.params
    x = sympy.Symbol("x")
    a, cx, ax = p["a"], p["c_x"], p["a_x"]
    reasons: list[str] = []
    if cx == ax:
        reasons.append("A and C coincide: the cubic has one root, not two")
        return reasons
    if 0 in (cx, ax):
        reasons.append("an x-intercept is on the y-axis, so B is A or C")
    h = a * (x - cx) ** 2 * (x - ax)
    (xi,) = sympy.solve(sympy.diff(h, x, 2), x)
    if not xi.is_integer:
        reasons.append(f"the point of inflection's x = {xi} is not whole")
    roots = sympy.solve(sympy.diff(h, x) - p["m"], x)
    if len(roots) != 2 or not all(r.is_real for r in roots):
        reasons.append(f"h'(x) = {p['m']} has roots {roots}, not two")
        return reasons
    side = p["side"]

    def on_side(r) -> bool:
        if side == "between B and C":
            return min(0, cx) < r < max(0, cx)
        return r < cx if side == "to the left of C" else r > cx

    kept = [r for r in roots if on_side(r)]
    if len(kept) != 1:
        reasons.append(f"'{side}' keeps {kept} of {roots}, not one point")
    elif not kept[0].is_integer:
        reasons.append(f"the tangent touches at x = {kept[0]}, not a whole number")
    return reasons


# ── statistics solve-mode family (ladder 6) ─────────────────────────────────────
#
# Of the four stats archetypes only ``grouped_mean_solve`` is solve-for-unknown: the
# tutee recovers a single missing frequency k from the presented table and the stated
# estimated mean. The other three (mean/σ, one-var five-number, grouped read-offs) are
# forward read-offs — the dataset IS the draw, answers are whatever it produces, and any
# degeneracy is guarded in the generator — so they carry no F1 surface and no predicate.
#
# The load-bearing property here is that k is a *count*: the linear equation
# x̄ = (Σ_known f·m + k·m_j)/(Σ_known f + k) must yield a positive whole-number k. We
# recover k from the presented midpoints/frequencies/mean — NOT the generator's stored
# ``unknown_frequency`` — so a construction regression that leaks a fractional or
# out-of-band k (or an unknown class whose midpoint equals the mean, dividing by zero)
# is caught here.
_GROUPED_MEAN_K_RANGE = (1, 40)  # grouped_mean_solve draws k as a whole frequency 1..40


@in_scope_of(grouped_mean_solve)
def grouped_mean_solve_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a grouped table (midpoints + frequencies, one class blank) and the
    stated estimated mean x̄. The tutee solves the single linear equation in the unknown
    frequency k. Re-derive k = (x̄·Σ_known f − Σ_known f·m)/(m_j − x̄) from the shown
    table and demand it is a positive whole number in band."""
    p = instance.params
    mids = p["midpoints"]
    freqs = p["frequencies"]  # None marks the unknown class
    j = p["unknown_index"]
    xbar = p["mean_given"]
    reasons: list[str] = []

    m_j = mids[j]
    if m_j == xbar:
        reasons.append(
            f"unknown-class midpoint {m_j} equals the mean {xbar}: divides by zero"
        )
        return reasons

    sum_known_f = sum(f for i, f in enumerate(freqs) if i != j)
    sum_known_fm = sum(f * mids[i] for i, f in enumerate(freqs) if i != j)
    num = xbar * sum_known_f - sum_known_fm
    den = m_j - xbar
    if num % den != 0:
        reasons.append(
            f"solved frequency ({num})/({den}) is not an integer: k must be a count"
        )
        return reasons

    k = num // den
    k_lo, k_hi = _GROUPED_MEAN_K_RANGE
    if not (k_lo <= k <= k_hi):
        reasons.append(f"solved frequency k={k} outside band [{k_lo}, {k_hi}]")
    if "unknown_frequency" in p and k != p["unknown_frequency"]:
        reasons.append(
            f"stored k={p['unknown_frequency']} disagrees with recovered k={k}"
        )
    return reasons


# ── analytic-geometry family (ladder 7) ─────────────────────────────────────────
#
# Of the eight analytic-geo archetypes five carry F1 surface. Three construct *toward a
# target answer-form*: a line equation y = m·x + c and a circle centre/radius fall out
# of scope when a draw makes that form undefined. Two more construct *backward toward an
# integer lattice answer* — the foot of a perpendicular and the circumcentre are placed
# on the integer grid by construction, but the taught method (re-solve two lines) yields
# a lattice point only for the honest draw; a construction regression that widens a
# range leaks an off-lattice or out-of-band answer, which the predicate re-solves out.
#
# The three forward read-offs (triangle five-answers, angle-between-lines, and the
# gradient+inclination of a line through two points) draw raw integer points and report
# whatever midpoint/gradient/surd/angle results — the surds and irrational-degree angles
# ARE the expected answer and every degeneracy is guarded — so they carry no F1 surface.
# (regression_line, ladder 6, is the same forward-report shape: every coefficient is a
# calculator decimal, never clamped toward round numbers, so it too carries no gate.)
#
# Each predicate re-derives the answer-form from the *presented* points/coefficients and
# flags the draw that pushes it out of scope.

_CIRCLE_RSQ_RANGE = (2, 40)  # circle_equation draws r^2 as a whole number 2..40
_PERP_FOOT_BOUND = 6  # perpendicular_foot places the foot on the lattice in [−6, 6]
_CIRCUMCENTRE_BOUND = 6  # circumcentre places the centre on the lattice in [−6, 6]


@in_scope_of(line_equation)
def line_equation_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: line L through two points, a point P, and 'parallel'/'perpendicular'.
    The required line is y = m·x + c. Re-derive m from the shown points and the
    relation; flag the draws where that gradient is undefined — a vertical L (no m),
    or a horizontal L asked for a perpendicular (the required line is vertical)."""
    p = instance.params
    gx1, gy1, gx2, gy2 = p["gx1"], p["gy1"], p["gx2"], p["gy2"]
    px, py = p["px"], p["py"]
    relation = p["relation"]
    reasons: list[str] = []

    if gx1 == gx2:
        reasons.append(
            f"line L is vertical (x={gx1} twice): gradient undefined, no y=mx+c"
        )
        return reasons
    if relation == "perpendicular" and gy1 == gy2:
        reasons.append(
            f"L is horizontal (y={gy1} twice) and the ask is perpendicular: "
            "the required line is vertical, no y=mx+c"
        )
        return reasons

    m_l = sympy.Rational(gy2 - gy1, gx2 - gx1)
    required = m_l if relation == "parallel" else -1 / m_l
    c = sympy.Rational(py) - required * px
    if required != p["required_gradient"]:
        reasons.append(
            f"recovered gradient {required} disagrees with stored "
            f"{p['required_gradient']}"
        )
    if c != p["c"]:
        reasons.append(f"recovered intercept {c} disagrees with stored {p['c']}")
    return reasons


@in_scope_of(circle_equation)
def circle_equation_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: x^2 + y^2 + Dx + Ey + F = 0. Completing the square gives centre
    (-D/2, -E/2) and r^2 = (D/2)^2 + (E/2)^2 - F. Re-derive both from the shown D, E, F
    and demand an integer centre (D, E even) and a positive, in-band, whole r^2 — an odd
    D/E leaks a non-integer centre and F too large leaves an imaginary circle."""
    p = instance.params
    d, e, f = p["D"], p["E"], p["F"]
    reasons: list[str] = []

    if d % 2 != 0 or e % 2 != 0:
        reasons.append(
            f"D={d}, E={e}: completing the square gives a non-integer centre"
        )
    centre_x = sympy.Rational(-d, 2)
    centre_y = sympy.Rational(-e, 2)
    rsq = sympy.Rational(d, 2) ** 2 + sympy.Rational(e, 2) ** 2 - f
    if rsq <= 0:
        reasons.append(f"radius^2 = {rsq} ≤ 0: not a real circle")
        return reasons
    lo, hi = _CIRCLE_RSQ_RANGE
    if rsq != int(rsq) or not (lo <= rsq <= hi):
        reasons.append(f"radius^2 = {rsq} outside the integer band [{lo}, {hi}]")
    if centre_x != p["centre_x"] or centre_y != p["centre_y"]:
        reasons.append(
            f"recovered centre ({centre_x}, {centre_y}) disagrees with stored "
            f"({p['centre_x']}, {p['centre_y']})"
        )
    return reasons


@in_scope_of(circle_tangent)
def circle_tangent_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: centre C(h, k) and point P(px, py) on the circle. The tangent at P is
    y = m·x + c with m = -(px-h)/(py-k). Re-derive the radius offset from the shown
    points; flag py==k (tangent vertical, no y=mx+c) and px==h (radius gradient
    undefined — the taught method divides by px-h)."""
    p = instance.params
    h, k, px, py = p["h"], p["k"], p["px"], p["py"]
    reasons: list[str] = []

    dx, dy = px - h, py - k
    if dx == 0:
        reasons.append(
            f"P is directly above/below the centre (x={px}=h): radius gradient "
            "undefined"
        )
    if dy == 0:
        reasons.append(
            f"P is level with the centre (y={py}=k): tangent is vertical, no y=mx+c"
        )
    if reasons:
        return reasons

    tangent = -sympy.Rational(dx, dy)
    c = sympy.Rational(py) - tangent * px
    if tangent != p["tangent_gradient"]:
        reasons.append(
            f"recovered tangent gradient {tangent} disagrees with stored "
            f"{p['tangent_gradient']}"
        )
    if c != p["c"]:
        reasons.append(f"recovered intercept {c} disagrees with stored {p['c']}")
    return reasons


@in_scope_of(perpendicular_foot)
def perpendicular_foot_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a line L: A·x + B·y + C = 0 and a point P(px, py). The foot of the
    perpendicular is F = P − t·(A, B) with t = (A·px + B·py + C)/(A² + B²). Re-derive t
    from the shown coefficients and demand a genuinely oblique L (A, B ≠ 0, else the
    taught −A/B gradient step is undefined) and a foot that lands on the integer lattice
    within band — a naive draw (P not stepped along the normal) leaves an off-lattice
    foot the tutee cannot reach cleanly."""
    p = instance.params
    A, B, C = p["A"], p["B"], p["C"]
    px, py = p["px"], p["py"]
    reasons: list[str] = []

    if A == 0 or B == 0:
        reasons.append(
            f"line A={A}, B={B} is not oblique: the −A/B gradient method is undefined"
        )
        return reasons

    denom = A * A + B * B
    num = A * px + B * py + C
    if num % denom != 0:
        reasons.append(
            f"foot lands off the lattice: t = ({num})/({denom}) is not an integer"
        )
        return reasons
    fx, fy = px - (num // denom) * A, py - (num // denom) * B
    if abs(fx) > _PERP_FOOT_BOUND or abs(fy) > _PERP_FOOT_BOUND:
        reasons.append(f"foot ({fx}, {fy}) exceeds magnitude band {_PERP_FOOT_BOUND}")
    if fx != p["foot_x"] or fy != p["foot_y"]:
        reasons.append(
            f"recovered foot ({fx}, {fy}) disagrees with stored "
            f"({p['foot_x']}, {p['foot_y']})"
        )
    return reasons


@in_scope_of(circumcentre)
def circumcentre_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: three points A, B, C. The circumcentre P solves the two perpendicular
    bisectors from |PA|² = |PB|² and |PB|² = |PC|² — a 2×2 linear system whose x² and y²
    terms cancel. Re-solve it from the shown coordinates and demand non-collinear points
    (non-zero determinant) and an integer centre in band — a naive lattice triangle
    generally has a *rational* (off-lattice) circumcentre, which this rejects."""
    p = instance.params
    ax, ay = p["ax"], p["ay"]
    bx, by = p["bx"], p["by"]
    cx, cy = p["cx"], p["cy"]
    reasons: list[str] = []

    a1, b1 = 2 * (bx - ax), 2 * (by - ay)
    c1 = (bx * bx + by * by) - (ax * ax + ay * ay)
    a2, b2 = 2 * (cx - bx), 2 * (cy - by)
    c2 = (cx * cx + cy * cy) - (bx * bx + by * by)

    det = a1 * b2 - b1 * a2
    if det == 0:
        reasons.append("points A, B, C are collinear: no unique circumcentre")
        return reasons

    hnum = c1 * b2 - b1 * c2
    knum = a1 * c2 - c1 * a2
    if hnum % det != 0 or knum % det != 0:
        reasons.append(
            f"circumcentre ({hnum}/{det}, {knum}/{det}) is not a lattice point"
        )
        return reasons
    h, k = hnum // det, knum // det
    if abs(h) > _CIRCUMCENTRE_BOUND or abs(k) > _CIRCUMCENTRE_BOUND:
        reasons.append(
            f"centre ({h}, {k}) exceeds magnitude band {_CIRCUMCENTRE_BOUND}"
        )
    if h != p["centre_x"] or k != p["centre_y"]:
        reasons.append(
            f"recovered centre ({h}, {k}) disagrees with stored "
            f"({p['centre_x']}, {p['centre_y']})"
        )
    return reasons


# ── calculus family (ladder 8) ──────────────────────────────────────────────────
#
# Of the seven calculus archetypes only the three that construct *backward toward a
# clean, well-posed answer* carry F1 surface: the cubic-turning-points ask presumes
# two distinct real stationary points, the motion ask presumes a genuine maximum
# velocity in the physical domain, and the optimisation ask presumes a genuine minimum
# for x > 0. A draw that breaks the presumption leaves a question whose own wording is
# wrong. The other four (both differentiations, the tangent line, the concavity
# read-off) are forward reports: a polynomial always has a finite derivative and a
# cubic always has exactly one real inflection, so no draw pushes them out of scope.
# (Integer turning-point/inflection coordinates are cosmetic, not scope —
# numeric_equality accepts the decimal.)
#
# Each predicate re-derives the presumption from the *presented* coefficients — f′ / f″
# solved fresh — independently of the backward construction.


@in_scope_of(cubic_stationary_points)
def cubic_stationary_points_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: cubic f(x) = a·x³ + b·x² + c·x + d, asked for *the two* turning
    points and their max/min classification. f′(x) = 3a·x² + 2b·x + c must have two
    distinct real roots — re-derive its discriminant Δ = (2b)² − 12ac from the shown
    coefficients and flag Δ ≤ 0, where the cubic has a repeated stationary point (Δ = 0,
    an inflection with a horizontal tangent) or none at all (Δ < 0) and the 'two turning
    points' ask is wrong."""
    p = instance.params
    a, b, c = p["a"], p["b"], p["c"]
    reasons: list[str] = []

    disc = (2 * b) ** 2 - 4 * (3 * a) * c
    if disc < 0:
        reasons.append(
            f"f'(x)=3·{a}x²+2·{b}x+{c} has discriminant {disc} < 0: no real "
            "stationary points, the 'two turning points' ask is unsolvable"
        )
        return reasons
    if disc == 0:
        reasons.append(
            f"f'(x) discriminant {disc} = 0: a single repeated stationary point, "
            "not the two distinct turning points the ask presumes"
        )
        return reasons

    xsym = sympy.Symbol("x")
    roots = sympy.solve(3 * a * xsym**2 + 2 * b * xsym + c, xsym)
    if frozenset(roots) != p["stationary_x"]:
        reasons.append(
            f"recovered stationary x {frozenset(roots)} disagrees with stored "
            f"{p['stationary_x']}"
        )
    return reasons


@in_scope_of(motion_calculus)
def motion_calculus_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: displacement s(t) = α·t³ + β·t² + γ·t + δ, asked for the *maximum*
    velocity. v(t) = 3α·t² + 2β·t + γ; its stationary point (a(t) = 6α·t + 2β = 0) is a
    maximum only when the parabola opens downward, i.e. 3α < 0, and lands in the
    physical domain t > 0. Re-derive t* = −β/(3α) and flag α ≥ 0 (the stationary
    velocity is a minimum, so 'maximum velocity' is wrong) and t* ≤ 0 (outside
    t ≥ 0)."""
    p = instance.params
    alpha, beta = p["alpha"], p["beta"]
    reasons: list[str] = []

    if alpha >= 0:
        reasons.append(
            f"α={alpha} ≥ 0: velocity v=3α·t²+… opens upward, its turning point is a "
            "minimum — 'maximum velocity' is wrong"
        )
        return reasons

    t_star = sympy.Rational(-beta, 3 * alpha)
    if t_star <= 0:
        reasons.append(
            f"time of maximum velocity t*={t_star} ≤ 0: outside the physical domain t≥0"
        )
        return reasons
    if t_star != p["t_max"]:
        reasons.append(f"recovered time t*={t_star} disagrees with stored {p['t_max']}")
    return reasons


@in_scope_of(optimisation_solve)
def optimisation_solve_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: quantity Q(x) = a·x + b/x on x > 0, asked to *minimise*. Q′(x) = a −
    b/x² vanishes at x = √(b/a), and Q″ = 2b/x³ > 0 there, giving a genuine minimum,
    only when a > 0 and b > 0. Re-derive from the shown coefficients and flag a ≤ 0 (Q
    decreasing, no minimum for x > 0) or b ≤ 0 (Q′ never zero on x > 0, no stationary
    point)."""
    p = instance.params
    a, b = p["a"], p["b"]
    reasons: list[str] = []

    if a <= 0:
        reasons.append(
            f"a={a} ≤ 0: Q(x)=a·x+b/x has no minimum for x>0 (unbounded below)"
        )
        return reasons
    if b <= 0:
        reasons.append(
            f"b={b} ≤ 0: Q′(x)=a−b/x² never zero for x>0, no minimum to find"
        )
        return reasons

    x_star = sympy.sqrt(sympy.Rational(b, a))
    if x_star != p["optimal_x"]:
        reasons.append(
            f"recovered optimal x={x_star} disagrees with stored {p['optimal_x']}"
        )
    return reasons


@in_scope_of(cylinder_rolled_sheet)
def cylinder_rolled_sheet_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: an x-by-h sheet (x > h) of perimeter P rolled, its h sides
    joined, into an open cylinder of height h; shown V(x), asked the x of the
    greatest volume. Worked here from the geometry, not the draw: the cylinder's
    volume from r = x/(2π) and h = P/2 − x, every stationary point of it on the
    sheet's domain (0 < x < P/2), the greatest one tested by V″ < 0. In scope when
    P is a positive whole number, the printed V is that volume, there is exactly
    one maximum, it keeps x > h, and the stored derivative and x are the ones found
    here."""
    p = instance.params
    perimeter = p["perimeter"]
    if not (isinstance(perimeter, int) and perimeter > 0):
        return [f"perimeter {perimeter!r} is not a positive whole number"]
    x = sympy.Symbol("x", positive=True)
    r, h = x / (2 * sympy.pi), sympy.Rational(perimeter, 2) - x
    volume = sympy.pi * r**2 * h
    out = []

    def in_x(expr):  # the stored expression in this x, whatever its assumptions
        return expr.subs({v: x for v in expr.free_symbols})

    shown = in_x(p["volume"])
    if sympy.simplify(shown - volume) != 0:
        out.append(f"the printed V {p['volume']} is not the cylinder's volume")
    dv = sympy.diff(volume, x)
    stationary = [t for t in sympy.solve(dv, x) if 0 < t < sympy.Rational(perimeter, 2)]
    maxima = [t for t in stationary if sympy.diff(volume, x, 2).subs(x, t) < 0]
    if len(maxima) != 1:
        return [*out, f"{len(maxima)} maxima on the sheet's domain, not one"]
    best = maxima[0]
    if not best > h.subs(x, best):
        out.append(f"at x = {best} the sheet has x ≤ h")
    if best != p["x_max"]:
        out.append(f"stored x_max {p['x_max']}, expected {best}")
    if sympy.simplify(in_x(p["derivative"]) - dv) != 0:
        out.append(f"stored derivative {p['derivative']}, expected {dv}")
    return out


@in_scope_of(derivative_first_principles_linear)
def derivative_first_principles_linear_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a line f(x) = bx + c, asked for f′(x) from first principles. In
    scope when f is a genuine line (b ≠ 0: a constant function makes the
    difference quotient 0/h, a different ask) and the graded numerator and
    derivative are what the definition gives — the limit taken fresh with sympy
    from the printed coefficients, not read from the draw."""
    p = instance.params
    b, c = p["b"], p["c"]
    reasons: list[str] = []
    if b == 0:
        reasons.append("b = 0: f is constant, not a line")
        return reasons
    x, h = sympy.symbols("x h")
    f = sympy.Lambda(x, b * x + c)
    numerator = sympy.expand(f(x + h) - f(x))
    if sympy.simplify(numerator - p["difference"]) != 0:
        reasons.append(f"f(x+h) − f(x) = {numerator}, stored {p['difference']}")
    limit = sympy.limit(numerator / h, h, 0)
    if sympy.simplify(limit - p["derivative"]) != 0:
        reasons.append(f"the limit is {limit}, stored {p['derivative']}")
    return reasons


@in_scope_of(derivative_split_quotient)
def derivative_split_quotient_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: y = (a·x^p + b·x^q)/x^m, asked for dy/dx. In scope when the
    numerator has two distinct nonzero terms (else there is nothing to split) over
    a genuine power of x (m ≥ 1), and the stored derivative is the quotient's
    derivative — differentiated fresh, as a quotient, with sympy."""
    p = instance.params
    a, b, m = p["a"], p["b"], p["m"]
    reasons: list[str] = []
    if a == 0 or b == 0 or p["p"] == p["q"]:
        reasons.append("the numerator is a single term: nothing to split")
    if m < 1:
        reasons.append(f"m = {m}: the denominator is not a power of x")
    if reasons:
        return reasons
    x = sympy.Symbol("x")
    y = (a * x ** p["p"] + b * x ** p["q"]) / x**m
    if sympy.simplify(sympy.diff(y, x) - p["derivative"]) != 0:
        reasons.append(f"dy/dx is {sympy.diff(y, x)}, stored {p['derivative']}")
    return reasons


@in_scope_of(cubic_shared_analysis)
def cubic_shared_analysis_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f(x) = (x − p)(x − k)² with a single root p and a repeated root k,
    a concavity point q, and h = −2f′ on the interval between the turning points.
    Re-deriving from the shown p, k, q alone, the compound is well-posed only when:

    - p ≠ k and 3 | (k + 2p) with x₂ = (k + 2p)/3 ≠ k — f′ = 3(x − k)(x − x₂) then
      has two distinct integer roots, so 9.2's 'two turning points' and 9.5's clean
      interval (k ; x₂) both exist;
    - f″(q) = 6q − 2(p + 2k) ≠ 0 — q misses the inflection, so 9.3's concavity has a
      definite sign; and
    - d = h − f has exactly one interior stationary point on (k ; x₂) that attains
      the maximum gap there — so 9.5's 'maximum vertical distance' is a single
      well-defined value.
    """
    p = instance.params
    pp, kk, qq = p["p"], p["k"], p["q"]
    reasons: list[str] = []

    if pp == kk:
        reasons.append(f"p = k = {kk}: no repeated-root cubic (roots coincide)")
        return reasons
    if (kk + 2 * pp) % 3 != 0:
        reasons.append(
            f"k + 2p = {kk + 2 * pp} not divisible by 3: the second stationary point "
            f"x₂ = (k+2p)/3 is not an integer, so 9.2 has no clean turning point"
        )
        return reasons
    x2 = (kk + 2 * pp) // 3
    if x2 == kk:
        reasons.append(
            f"x₂ = {x2} = k: f′ has a repeated root, not the two distinct turning "
            "points 9.2 presumes"
        )
        return reasons
    if 6 * qq - 2 * (pp + 2 * kk) == 0:
        reasons.append(
            f"f''({qq}) = 0: q is the inflection point, 9.3's concavity has no sign"
        )
        return reasons

    xs = sympy.Symbol("x")
    f = (xs - pp) * (xs - kk) ** 2
    d = sympy.expand(-2 * sympy.diff(f, xs) - f)
    lo, hi = sorted((kk, x2))
    crit = [r for r in sympy.solve(sympy.diff(d, xs), xs) if r.is_real and lo < r < hi]
    if len(crit) != 1:
        reasons.append(
            f"d = h − f has {len(crit)} interior stationary points on ({lo};{hi}): "
            "9.5's 'maximum vertical distance' is not a single well-defined value"
        )
        return reasons

    if x2 != p["x2"]:
        reasons.append(f"recovered x₂={x2} disagrees with stored {p['x2']}")
    d_max = sympy.simplify(d.subs(xs, crit[0]))
    if sympy.simplify(d_max - p["d_max"]) != 0:
        reasons.append(f"recovered d_max={d_max} disagrees with stored {p['d_max']}")
    return reasons


# ── trigonometry family (ladder 9) ──────────────────────────────────────────────
#
# Eleven trig archetypes; three carry F1 surface. The special-angle evaluation is
# rejection-sampled toward an answer in ℚ[√2, √3] — a draw pairing a √2-term with a
# √3-term yields √6, out of Gr10 scope — so it is gated on the *presented* expression.
# The two "solve" archetypes (R-form and its graph twin) construct backward toward a
# solvable equation |k| < R; a draw with k ≥ R leaves the 'two solutions' ask with none,
# so both are gated on R re-derived from the shown coefficients (these two were wired in
# an earlier pass and are gated here for the first time).
#
# The other eight are forward reads with no F1 surface: cast-ratios (a proper-quadrant
# point always gives defined ratios in lowest terms), trig_equation (domain β ∈ [0°,
# 90°/n] forces nβ ∈ [0°, 90°] where each ratio is monotonic, so the tabulated answer is
# unique), and the amplitude / range / decreasing / match / find_R / find_φ read-offs.

_TRIG_FN = {
    "sin": sympy.sin,
    "cos": sympy.cos,
    "tan": sympy.tan,
    "cosec": lambda a: 1 / sympy.sin(a),
    "cot": lambda a: sympy.cos(a) / sympy.sin(a),
}


def _nice_surd(expr: sympy.Basic) -> bool:
    """True iff expr is real, finite, and its only surds are √2 and/or √3."""
    if not expr.is_real or expr.is_infinite:
        return False
    for pw in expr.atoms(sympy.Pow):
        if pw.exp == sympy.Rational(1, 2) and pw.base not in (
            sympy.Integer(2),
            sympy.Integer(3),
        ):
            return False
    return True


@in_scope_of(trig_special_angles)
def trig_special_angles_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a two-term special-angle expression f₁(θ₁) OP f₂(θ₂), asked to
    evaluate in exact form. Gr10 scope keeps the answer in ℚ[√2, √3] — a √2-term times a
    √3-term produces √6, out of scope. Re-evaluate the *shown* functions and angles from
    scratch and flag any answer carrying a surd other than √2/√3, or a trivially-zero
    result."""
    p = instance.params
    reasons: list[str] = []
    v1 = _TRIG_FN[p["func1"]](sympy.pi * p["angle1"] / 180)
    v2 = _TRIG_FN[p["func2"]](sympy.pi * p["angle2"] / 180)
    op = p["op"]
    if op == "+":
        result = v1 + v2
    elif op == "-":
        result = v1 - v2
    elif op == "*":
        result = v1 * v2
    else:
        result = v1 / v2
    result = sympy.simplify(result)

    label = f"{p['func1']}{p['angle1']}° {op} {p['func2']}{p['angle2']}°"
    if result == 0:
        reasons.append(
            f"{label} = 0: a trivially-zero result, not a genuine exact-form evaluation"
        )
        return reasons
    if not _nice_surd(result):
        reasons.append(
            f"{label} = {result} carries a surd beyond √2/√3 (e.g. √6): out of Gr10 "
            "exact-form scope"
        )
    return reasons


@in_scope_of(rform_solve)
def rform_solve_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: R·sin(x − φ) = k with R = √(a² + b²), asked for the two solutions in
    [0°, 360°]. Those exist only when |k| < R (arcsin(k/R) is defined and the line k
    cuts the wave twice). Re-derive R from the shown a, b and flag k ≥ R, where the
    equation has at most one solution — the 'two solutions' ask is wrong."""
    p = instance.params
    a, b, k = p["a"], p["b"], p["k"]
    reasons: list[str] = []
    r_squared = a**2 + b**2
    if k**2 >= r_squared:
        reasons.append(
            f"k={k} ≥ R=√{r_squared}: |k| ≥ amplitude, R·sin(x−φ)=k has no two "
            "solutions in [0°,360°]"
        )
    return reasons


@in_scope_of(trig_graph_solve)
def trig_graph_solve_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a·sin(nx) − b·cos(nx) = k on [0°, 360°/n], asked for the two
    solutions. Written as R·sin(nx − φ) = k with R = √(a² + b²), solutions exist only
    when |k| < R. Re-derive R from the shown a, b and flag k ≥ R, where the line k does
    not cut the wave twice and the 'two solutions' ask is wrong."""
    p = instance.params
    a, b, k = p["a"], p["b"], p["k"]
    reasons: list[str] = []
    r_squared = a**2 + b**2
    if k**2 >= r_squared:
        reasons.append(
            f"k={k} ≥ R=√{r_squared}: |k| ≥ amplitude, a·sin(nx)−b·cos(nx)=k has no "
            "two solutions in the shown domain"
        )
    return reasons


# ── linear-equation family (ladder 1) ───────────────────────────────────────────
#
# Each predicate re-solves the *presented* equation independently of how the generator
# built it, then checks the answer is integer-or-clean-rational, non-degenerate, and in
# the intended teaching band. A naive generator's leak is exactly a non-integer /
# out-of-band / degenerate solution — read off the shown coefficients.

_LINEAR_ADD_A_RANGE = (1, 15)  # linear_add_pos: a is a positive constant in [1, 15]
_LINEAR_ADD_X_BOUND = 10  # ... solution x = b − a lands in [−10, 10]
_LINEAR_EXPAND_X_BOUND = 5  # linear_expand: integer solution in [−5, 5] \ {0}
_LINEAR_EXPAND_A_BOUND = 15  # ... |a| ≤ 15, a ≠ 0
_LINEAR_LITERAL_A_RANGE = (3, 8)  # linear_literal: a in [3, 8]
_LINEAR_LITERAL_B_RANGE = (2, 8)  # ... b in [2, 8]
_LINEAR_RATIONAL_X_BOUND = 8  # linear_rational: integer solution in [−8, 8] \ {0,p,q}
_LINEAR_INEQ_X_BOUND = 10  # linear_double_inequality: integer bounds within [−10, 10]
_SIMUL_XY_BOUND = 5  # simultaneous_2x2: integer x, y in [−5, 5]
_SIMUL_COEFF_BOUND = 4  # ... coefficients a,b,d,e in [−4, 4] \ {0}


@in_scope_of(linear_add_pos)
def linear_add_pos_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: x + a = b. Read a, b only; the answer is x = b − a."""
    p = instance.params
    a, b = p["a"], p["b"]
    reasons: list[str] = []
    a_lo, a_hi = _LINEAR_ADD_A_RANGE
    if not (a_lo <= a <= a_hi):
        reasons.append(f"a={a} outside positive-constant band [{a_lo}, {a_hi}]")
    x = b - a
    if abs(x) > _LINEAR_ADD_X_BOUND:
        reasons.append(f"solution x={x} exceeds magnitude bound {_LINEAR_ADD_X_BOUND}")
    return reasons


@in_scope_of(linear_expand)
def linear_expand_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a − b(cx − d) = −(x − e). Solve independently:
    x·(1 − bc) = e − bd − a ⇒ x must be a nonzero integer in the band."""
    p = instance.params
    a, b, c, d, e = p["a"], p["b"], p["c"], p["d"], p["e"]
    reasons: list[str] = []
    if a == 0 or abs(a) > _LINEAR_EXPAND_A_BOUND:
        reasons.append(f"a={a} is zero or exceeds |a| ≤ {_LINEAR_EXPAND_A_BOUND}")
    denom = 1 - b * c
    if denom == 0:
        reasons.append(f"1 − bc = 0 for b={b}, c={c}: no unique solution")
        return reasons
    num = e - b * d - a
    if num % denom != 0:
        reasons.append(f"solution ({num})/({denom}) is not an integer")
        return reasons
    x = num // denom
    if x == 0:
        reasons.append("solution x = 0 (excluded — trivial)")
    if abs(x) > _LINEAR_EXPAND_X_BOUND:
        reasons.append(f"solution x={x} exceeds band {_LINEAR_EXPAND_X_BOUND}")
    return reasons


@in_scope_of(linear_literal)
def linear_literal_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ax − bq = cx. Solve independently: x = bq/(a − c). In scope when
    a − c ≥ 2 (unique, non-trivial coefficient) and a, b in band."""
    p = instance.params
    a, b, c = p["a"], p["b"], p["c"]
    reasons: list[str] = []
    a_lo, a_hi = _LINEAR_LITERAL_A_RANGE
    b_lo, b_hi = _LINEAR_LITERAL_B_RANGE
    if not (a_lo <= a <= a_hi):
        reasons.append(f"a={a} outside band [{a_lo}, {a_hi}]")
    if not (b_lo <= b <= b_hi):
        reasons.append(f"b={b} outside band [{b_lo}, {b_hi}]")
    if a - c < 2:
        reasons.append(
            f"a − c = {a - c} < 2: coefficient of q is trivial or undefined "
            f"(need a − c ≥ 2 for a unique, non-degenerate x)"
        )
    return reasons


@in_scope_of(linear_rational)
def linear_rational_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: Ax/(x−p) + Bx/(x−q) = (kx² + m)/((x−p)(x−q)). For the equation to
    reduce to a *linear* one the presented x² coefficient k must equal A + B (else it
    stays quadratic). Then the remainder solves to x = −m/(Aq + Bp) — check integer,
    nonzero, in band, and off the excluded values."""
    p = instance.params
    A, B, pp, qq = p["A"], p["B"], p["p"], p["q"]
    k, m = p["rhs_quad_coeff"], p["rhs_const"]
    reasons: list[str] = []
    if pp == qq:
        reasons.append(f"excluded values coincide (p = q = {pp})")
    if k != A + B:
        reasons.append(
            f"x² coefficient {k} ≠ A+B ({A + B}): equation does not reduce to linear"
        )
        return reasons
    denom = A * qq + B * pp
    if denom == 0:
        reasons.append("Aq + Bp = 0: linear term vanishes, no unique solution")
        return reasons
    if (-m) % denom != 0:
        reasons.append(f"solution ({-m})/({denom}) is not an integer")
        return reasons
    x = (-m) // denom
    if x == 0 or x == pp or x == qq:
        reasons.append(f"solution x={x} is excluded (0 or an excluded value)")
    if abs(x) > _LINEAR_RATIONAL_X_BOUND:
        reasons.append(f"solution x={x} exceeds band {_LINEAR_RATIONAL_X_BOUND}")
    return reasons


@in_scope_of(linear_double_inequality)
def linear_double_inequality_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: p < ax + b < q. Solve independently: the two boundary x-values are
    (p−b)/a and (q−b)/a. In scope when both are integers, distinct, and in band. (a<0
    just swaps which is the lower bound — min/max normalise it.)"""
    p = instance.params
    a, b, lo_bound, hi_bound = p["a"], p["b"], p["p"], p["q"]
    reasons: list[str] = []
    if a == 0:
        reasons.append("a = 0: not linear in x")
        return reasons
    n1, n2 = lo_bound - b, hi_bound - b
    if n1 % a != 0 or n2 % a != 0:
        reasons.append(f"boundary x-values ({n1})/({a}), ({n2})/({a}) are not integers")
        return reasons
    xb1, xb2 = n1 // a, n2 // a
    lo, hi = min(xb1, xb2), max(xb1, xb2)
    if lo == hi:
        reasons.append(f"solution bounds coincide (x = {lo}): empty/degenerate range")
    if abs(lo) > _LINEAR_INEQ_X_BOUND or abs(hi) > _LINEAR_INEQ_X_BOUND:
        reasons.append(f"solution bounds {lo}, {hi} exceed band {_LINEAR_INEQ_X_BOUND}")
    return reasons


@in_scope_of(simultaneous_2x2)
def simultaneous_2x2_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ax+by=c, dx+ey=f. Solve independently by Cramer's rule:
    det = ae − bd must be nonzero (unique), and x = (ce−bf)/det, y = (af−cd)/det must
    be integers in band, not both zero."""
    p = instance.params
    a, b, c = p["a"], p["b"], p["c"]
    d, e, f = p["d"], p["e"], p["f"]
    reasons: list[str] = []
    for name, v in (("a", a), ("b", b), ("d", d), ("e", e)):
        if v == 0 or abs(v) > _SIMUL_COEFF_BOUND:
            reasons.append(f"{name}={v} is zero or exceeds |·| ≤ {_SIMUL_COEFF_BOUND}")
    det = a * e - b * d
    if det == 0:
        reasons.append(f"determinant ae − bd = {det}: system is singular")
        return reasons
    nx, ny = c * e - b * f, a * f - c * d
    if nx % det != 0 or ny % det != 0:
        reasons.append(f"solution ({nx}/{det}, {ny}/{det}) is not integer")
        return reasons
    x, y = nx // det, ny // det
    if x == 0 and y == 0:
        reasons.append("solution (0, 0): trivial")
    if abs(x) > _SIMUL_XY_BOUND or abs(y) > _SIMUL_XY_BOUND:
        reasons.append(f"solution ({x}, {y}) exceeds band {_SIMUL_XY_BOUND}")
    return reasons


# ── quadratics family (ladder 2) ─────────────────────────────────────────────────
#
# Each predicate re-solves the *presented* problem via the discriminant, independent of
# the generator's (usually backward) construction, and cross-checks the stored
# set/categorical answer against that independent re-derivation. The leak these guard is
# a draw whose roots are irrational / non-integer / out-of-band, or whose stored
# categorical answer (region, nature, valid-set) disagrees with the shown coefficients.

_QUAD_INEQ_ROOT_BOUND = 8  # quadratic_inequality draws distinct roots in [−8, 8]
_QUAD_AB_COEFF = 2  # quadratic_inequality / discriminant_nature draw a in {±1, ±2}
_SURD_ROOT_BOUND = 6  # surd_equation draws candidate roots p, q in [−6, 6]
_NLS_X_BOUND = 5  # nonlinear_simultaneous draws intersection x-values in [−5, 5]


def _integer_roots(a: int, b: int, c: int) -> tuple[list[int], str | None]:
    """Solve ax²+bx+c=0 over the integers. Return (roots, reason-if-not-clean).

    ``reason`` is None when the roots are two real integers; otherwise it names why
    they are out of the archetype's scope (complex, irrational, non-integer)."""
    disc = b * b - 4 * a * c
    if disc < 0:
        return [], f"discriminant {disc} < 0: non-real roots"
    root = math.isqrt(disc)
    if root * root != disc:
        return [], f"discriminant {disc} is not a perfect square: irrational roots"
    if (-b + root) % (2 * a) != 0 or (-b - root) % (2 * a) != 0:
        return [], f"(-b ± √Δ)/2a is non-integer for a={a}, b={b}, c={c}"
    return [(-b + root) // (2 * a), (-b - root) // (2 * a)], None


@in_scope_of(quadratic_inequality)
def quadratic_inequality_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ax²+bx+c ⧠ 0. Re-derive the two critical values and the sign-analysis
    region from a, b, c and the direction, independent of construction."""
    p = instance.params
    a, b, c = p["a"], p["b"], p["c"]
    reasons: list[str] = []
    if abs(a) > _QUAD_AB_COEFF or a == 0:
        reasons.append(f"a={a} outside {{±1, ±2}}")
    roots, bad = _integer_roots(a, b, c)
    if bad:
        reasons.append(bad)
        return reasons
    r1, r2 = roots
    if r1 == r2:
        reasons.append("double root: this archetype teaches two distinct roots")
    for r in roots:
        if abs(r) > _QUAD_INEQ_ROOT_BOUND:
            reasons.append(f"critical value {r} exceeds band {_QUAD_INEQ_ROOT_BOUND}")
    # Independent sign analysis: positive OUTSIDE the roots iff the parabola opens up.
    wants_positive = p["direction"] in (">", ">=")
    expected = "outside" if (wants_positive == (a > 0)) else "between"
    if p["region"] != expected:
        reasons.append(
            f"stored region '{p['region']}' ≠ sign-analysis result '{expected}'"
        )
    return reasons


_QUAD_INEQ_RAT_DENOM = 5  # the p/q variant: each critical value's denominator ≤ 5


@in_scope_of(quadratic_inequality_rational)
def quadratic_inequality_rational_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ax²+bx+c ⧠ 0 with rational, not both integer, critical values.
    Re-derive the roots from the discriminant and the region from a's sign and the
    direction, independent of construction."""
    p = instance.params
    a, b, c = p["a"], p["b"], p["c"]
    reasons: list[str] = []
    disc = b * b - 4 * a * c
    if a == 0 or disc <= 0:
        return [f"a={a}, Δ={disc}: not two distinct real roots"]
    sq = math.isqrt(disc)
    if sq * sq != disc:
        return [f"Δ={disc} is not a perfect square: irrational critical values"]
    roots = sorted({Fraction(-b - sq, 2 * a), Fraction(-b + sq, 2 * a)})
    if all(r.denominator == 1 for r in roots):
        reasons.append(f"critical values {roots} are both integers: the sibling's job")
    for r in roots:
        if abs(r) > _QUAD_INEQ_ROOT_BOUND:
            reasons.append(f"critical value {r} exceeds band {_QUAD_INEQ_ROOT_BOUND}")
        if r.denominator > _QUAD_INEQ_RAT_DENOM:
            reasons.append(f"critical value {r}: denominator > {_QUAD_INEQ_RAT_DENOM}")
    if {Fraction(int(v.p), int(v.q)) for v in p["critical_values"]} != set(roots):
        reasons.append(f"stored critical values ≠ {roots}")
    content = math.gcd(math.gcd(a, b), c)
    if content > _QUAD_AB_COEFF:
        reasons.append(f"common factor {content} outside {{1, 2}}")
    wants_positive = p["direction"] in (">", ">=")
    expected = "outside" if (wants_positive == (a > 0)) else "between"
    if p["region"] != expected:
        reasons.append(
            f"stored region '{p['region']}' ≠ sign-analysis result '{expected}'"
        )
    return reasons


@in_scope_of(discriminant_nature)
def discriminant_nature_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ax²+bx+c=0. Recompute Δ and reclassify the nature from a, b, c, then
    confirm the stored discriminant value and nature label match."""
    p = instance.params
    a, b, c = p["a"], p["b"], p["c"]
    reasons: list[str] = []
    if abs(a) > _QUAD_AB_COEFF or a == 0:
        reasons.append(f"a={a} outside {{±1, ±2}}")
    disc = b * b - 4 * a * c
    if disc != p["discriminant"]:
        reasons.append(f"stored Δ={p['discriminant']} ≠ b²−4ac={disc}")
    if disc < 0:
        nature = "non_real"
    elif disc == 0:
        nature = "real_equal"
    else:
        root = math.isqrt(disc)
        nature = (
            "real_unequal_rational"
            if root * root == disc
            else "real_unequal_irrational"
        )
    if p["nature"] != nature:
        reasons.append(f"stored nature '{p['nature']}' ≠ Δ-classification '{nature}'")
    return reasons


@in_scope_of(surd_identity_coefficients)
def surd_identity_coefficients_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: (u + √k)(u − √k) ± √N on the left (u itself √m in the surd
    form), (αp + β) + (γa + δp)√b on the right, p and a integers. The tutee
    expands, simplifies √N to a multiple of √b, and equates the rational and the
    √b parts. In scope when √b and √k are irrational (so the parts are what they
    look like), √N is a whole multiple, more than one, of √b, and the two linear
    equations give integers p and a."""
    p = instance.params
    reasons: list[str] = []
    b, k, u, s = p["b"], p["k"], p["u"], p["s"]
    if sympy.sqrt(b).is_rational or any(b % (q * q) == 0 for q in range(2, b)):
        reasons.append(f"b = {b} is not square-free: √{b} is not the surd basis")
        return reasons
    if sympy.sqrt(k).is_rational:
        reasons.append(f"√{k} is rational: the product is not a surd conjugate pair")
    first = u * u if p["form"] == "int" else u
    if p["form"] == "surd" and sympy.sqrt(u).is_rational:
        reasons.append(f"√{u} is rational: write the surd form as a whole number")
    rational = first - k
    n = s * s * b
    if s < 2:
        reasons.append(f"√{n} is already √{b}: nothing to simplify")
    pp = sympy.Rational(rational - p["beta"], p["alpha"])
    if not pp.is_integer:
        reasons.append(f"the rational parts give p = {pp}, not an integer")
        return reasons
    aa = sympy.Rational(p["sign"] * s - p["delta"] * pp, p["gamma"])
    if not aa.is_integer:
        reasons.append(f"the √{b} parts give a = {aa}, not an integer")
    return reasons


@in_scope_of(surd_equation)
def surd_equation_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: √(ax+b) = sx+c. Re-derive the squared quadratic x²+(2sc−a)x+(c²−b)=0,
    solve for the candidate roots, and independently reject where sx+c < 0. Cross-check
    the stored candidate and valid sets."""
    p = instance.params
    a, b, c, s = p["a"], p["b"], p["c"], p["s"]
    reasons: list[str] = []
    if a == 0:
        reasons.append("a = 0: √(constant) = line is degenerate, not a surd equation")
        return reasons
    roots, bad = _integer_roots(1, 2 * s * c - a, c * c - b)
    if bad:
        reasons.append(bad.replace("roots", "candidate roots"))
        return reasons
    cands = frozenset(roots)
    if len(cands) < 2:
        reasons.append("candidate roots are not distinct")
    for t in cands:
        if abs(t) > _SURD_ROOT_BOUND:
            reasons.append(f"candidate root {t} exceeds band {_SURD_ROOT_BOUND}")
    valid = frozenset({t for t in cands if s * t + c >= 0})
    if not valid:
        reasons.append("no candidate survives the sx+c ≥ 0 check: empty solution set")
    if cands != p["candidate_roots"]:
        reasons.append(f"stored candidates {set(p['candidate_roots'])} ≠ {set(cands)}")
    if valid != p["valid_roots"]:
        reasons.append(f"stored valid {set(p['valid_roots'])} ≠ {set(valid)}")
    return reasons


@in_scope_of(nested_radical_equation)
def nested_radical_equation_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: √(a√(1/x) + q) = 1/√x, to solve. Worked here from the printed
    a and q, not the draw: put u = √(1/x) > 0, so √(au + q) = u; squaring gives
    u² − au − q = 0, and each root is kept only when it is positive and
    √(au + q) = u holds exactly. In scope when a and q are whole numbers at least
    1, exactly one root survives (the equation has one solution), the squared
    equation has a second root to reject, and the stored x and rejected x are
    1/u² for the kept and the rejected root."""
    p = instance.params
    a, q = p["a"], p["q"]
    if not (isinstance(a, int) and isinstance(q, int) and a >= 1 and q >= 1):
        return [f"a = {a!r}, q = {q!r}: want whole numbers, each at least 1"]
    u = sympy.Symbol("u")
    roots = sympy.solve(u**2 - a * u - q, u)
    kept = [
        t for t in roots if t > 0 and sympy.simplify(sympy.sqrt(a * t + q) - t) == 0
    ]
    other = [t for t in roots if t not in kept]
    out = []
    if len(kept) != 1:
        return [f"{len(kept)} solutions survive, not one"]
    if len(other) != 1:
        out.append("the squared equation leaves no root to reject")
    elif not other[0].is_rational:
        out.append(f"the rejected root {other[0]} is not rational")
    if not kept[0].is_integer:
        out.append(f"√(1/x) = {kept[0]} is not whole, so x is not 1/n²")
    if 1 / kept[0] ** 2 != p["x"]:
        out.append(f"stored x {p['x']}, expected {1 / kept[0] ** 2}")
    if other and 1 / other[0] ** 2 != p["rejected"]:
        out.append(f"stored rejected {p['rejected']}, expected {1 / other[0] ** 2}")
    return out


@in_scope_of(nonlinear_simultaneous)
def nonlinear_simultaneous_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: y=mx+k and y=x²+px+q. Equate to x²+(p−m)x+(q−k)=0, re-solve for the
    intersection x-values, back-substitute into the line for y, and cross-check the
    stored x-values and (x, y) pairs."""
    p = instance.params
    m, k, pp, qq = p["m"], p["k"], p["p"], p["q"]
    reasons: list[str] = []
    if m == 0:
        reasons.append("m = 0: a horizontal line hides the pairing skill")
    roots, bad = _integer_roots(1, pp - m, qq - k)
    if bad:
        reasons.append(bad.replace("roots", "intersection x-values"))
        return reasons
    xs = frozenset(roots)
    if len(xs) < 2:
        reasons.append("line is tangent (one intersection): not the two-pair scope")
    for x in xs:
        if abs(x) > _NLS_X_BOUND:
            reasons.append(f"intersection x={x} exceeds band {_NLS_X_BOUND}")
    pairs = frozenset({(x, m * x + k) for x in xs})
    if xs != p["x_values"]:
        reasons.append(f"stored x-values {set(p['x_values'])} ≠ {set(xs)}")
    if pairs != p["solution_pairs"]:
        reasons.append(f"stored pairs {set(p['solution_pairs'])} ≠ {set(pairs)}")
    return reasons


_NLS_CONIC_MAX_DENOM = 4  # a half, a third or a quarter — what a paper prints
_NLS_CONIC_MAX_COORD = 8


@in_scope_of(nonlinear_simultaneous_conic)
def nonlinear_simultaneous_conic_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ax+by=c and Ax²+Bxy+Cy²=D. Eliminate whichever variable has a unit
    coefficient in the line, solve the resulting quadratic by its discriminant in
    exact integers, and cross-check the stored x-values and (x, y) pairs.

    Independent of the construction, which walks the line from a chosen point and
    never forms this quadratic."""
    p = instance.params
    a, b, c = p["a"], p["b"], p["c"]
    cA, cB, cC, d = p["A"], p["B"], p["C"], p["D"]
    reasons: list[str] = []
    if cB == 0 or cC == 0:
        reasons.append("no xy or no y² term: not the general second-degree partner")
    if a == 0 or b == 0:
        reasons.append("axis-parallel line: the two pairs would share a coordinate")
        return reasons
    if abs(a) != 1 and abs(b) != 1:
        reasons.append(
            f"line {a}x + {b}y = {c} has no unit coefficient: fractional substitution"
        )
        return reasons

    # Coefficients of the quadratic in the surviving variable v, as integers.
    if abs(b) == 1:  # y = (c − a·x)/b = s·c − s·a·x with s = b
        s = b
        k0, k1 = s * c, -s * a  # y = k0 + k1·x
        qa = cA + cB * k1 + cC * k1 * k1
        qb = cB * k0 + 2 * cC * k0 * k1
        qc = cC * k0 * k0 - d
    else:  # x = (c − b·y)/a with a = ±1
        s = a
        k0, k1 = s * c, -s * b  # x = k0 + k1·y
        qa = cA * k1 * k1 + cB * k1 + cC
        qb = 2 * cA * k0 * k1 + cB * k0
        qc = cA * k0 * k0 - d
    if qa == 0:
        reasons.append("substitution leaves a linear equation: at most one pair")
        return reasons
    disc = qb * qb - 4 * qa * qc
    if disc <= 0:
        reasons.append(f"discriminant {disc} ≤ 0: fewer than two real pairs")
        return reasons
    root = math.isqrt(disc)
    if root * root != disc:
        reasons.append(f"discriminant {disc} is not a perfect square: irrational pairs")
        return reasons
    vs = [sympy.Rational(-qb + sg * root, 2 * qa) for sg in (1, -1)]
    if abs(b) == 1:
        pairs = frozenset((v, k0 + k1 * v) for v in vs)
    else:
        pairs = frozenset((k0 + k1 * v, v) for v in vs)
    for x, y in pairs:
        if max(x.q, y.q) > _NLS_CONIC_MAX_DENOM:
            reasons.append(
                f"pair ({x}, {y}) has a denominator over {_NLS_CONIC_MAX_DENOM}"
            )
        if max(abs(x), abs(y)) > _NLS_CONIC_MAX_COORD:
            reasons.append(f"pair ({x}, {y}) exceeds band {_NLS_CONIC_MAX_COORD}")
    xs = frozenset(x for x, _ in pairs)
    if len(xs) < 2 or len({y for _, y in pairs}) < 2:
        reasons.append("the two pairs share a coordinate: the pairing skill is hidden")
    if xs != p["x_values"]:
        reasons.append(f"stored x-values {set(p['x_values'])} ≠ {set(xs)}")
    if pairs != p["solution_pairs"]:
        reasons.append(f"stored pairs {set(p['solution_pairs'])} ≠ {set(pairs)}")
    return reasons


_NLS_WORDS_FIRST = re.compile(
    r"^\$x\$ is (?:the sum of (\d+) and \$y\$|(\d+) (more|less) than \$y\$), and "
)
_NLS_WORDS_SECOND = re.compile(
    r"(two|three|four|five|six) times the product of \$x\$ and \$y\$ is "
    r"(?:equal to|(\d+) (more|less) than) the square of \$([xy])\$$"
)
_NLS_WORDS_N = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
_NLS_WORDS_MAX_Y = 8


@in_scope_of(nonlinear_simultaneous_words)
def nonlinear_simultaneous_words_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: two sentences — x is k more (less) than y; n times xy is d more
    (less) than the square of x or of y. Read k, n, d and the squared variable back
    out of the printed words, substitute x = y + k, collect the quadratic in y by
    hand-expanded coefficients, solve it by its discriminant in exact integers, and
    cross-check the stored y-values and (x, y) pairs.

    Independent of the generator, which draws one root and backs out the other."""
    p = instance.params
    text = p["statement"]
    reasons: list[str] = []
    first = _NLS_WORDS_FIRST.match(text)
    second = _NLS_WORDS_SECOND.search(text)
    if not first or not second:
        return [f"statement does not read as the two sentences: {text!r}"]
    if first.group(1):
        k = int(first.group(1))
    else:
        k = int(first.group(2)) * (1 if first.group(3) == "more" else -1)
    n = _NLS_WORDS_N[second.group(1)]
    d = (
        int(second.group(2)) * (1 if second.group(3) == "more" else -1)
        if (second.group(2))
        else 0
    )
    square = second.group(4)
    if k == 0:
        reasons.append("x = y: the line is the identity, not a translation")

    # n·y(y + k) = S² + d with S = y + k or y, collected to qa·y² + qb·y + qc = 0.
    qa = n - 1
    if square == "x":
        qb, qc = n * k - 2 * k, -(k * k + d)
    else:
        qb, qc = n * k, -d
    if qa == 0:
        reasons.append("n = 1: the y² terms cancel, a linear equation")
        return reasons
    disc = qb * qb - 4 * qa * qc
    if disc <= 0:
        reasons.append(f"discriminant {disc} ≤ 0: fewer than two pairs")
        return reasons
    root = math.isqrt(disc)
    if root * root != disc:
        reasons.append(f"discriminant {disc} is not a perfect square: surd pairs")
        return reasons
    ys = frozenset(sympy.Rational(-qb + sg * root, 2 * qa) for sg in (1, -1))
    if not any(v.q == 1 for v in ys):
        reasons.append(f"no integer y in {set(ys)}: the quadratic will not factorise")
    for v in ys:
        if abs(v) > _NLS_WORDS_MAX_Y:
            reasons.append(f"y = {v} exceeds band {_NLS_WORDS_MAX_Y}")
    pairs = frozenset((v + k, v) for v in ys)
    if ys != p["y_values"]:
        reasons.append(f"stored y-values {set(p['y_values'])} ≠ {set(ys)}")
    if pairs != p["solution_pairs"]:
        reasons.append(f"stored pairs {set(p['solution_pairs'])} ≠ {set(pairs)}")
    return reasons


# ── exponents & surds family (ladder 10) ─────────────────────────────────────────
#
# Of the three archetypes only exponential_equation carries F1 surface. The two
# "simplify" drills are forward reductions: the rejection loops size the answer into an
# exam band (cosmetic, per the no-cosmetic-range rule) and pick a clean coefficient — no
# draw makes "simplify this expression" ill-posed, and symbolic_equality grades whatever
# the reduction yields. exponential_equation is the value-plus-reason / subset-guard
# shape (the exponential twin of surd_equation): the assessed skill is the u > 0
# rejection and the log_k back-substitution, so a leak is a stored valid-set that keeps
# a non-positive u, or an x-root that isn't log_k of a kept power. Re-derive all three
# sets from the presented base and coefficients.


# the split variant stores base / b_coef / c_coef with the same meaning — the
# equation *after* the exponent is split — so the same predicate re-derives it
@in_scope_of(exponential_equation, exponential_equation_split)
def exponential_equation_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: k^(2x) + b·k^x + c = 0. Substitute u = k^x → u² + b·u + c = 0.
    Re-solve for the candidate u-roots from the shown b, c; independently reject u ≤ 0
    (k^x > 0 for all real x); and back-substitute x = log_k(u), which must be a clean
    non-negative integer (u a power of k). Cross-check the stored candidate / valid /
    x-root sets."""
    p = instance.params
    k, b, c = p["base"], p["b_coef"], p["c_coef"]
    reasons: list[str] = []
    roots, bad = _integer_roots(1, b, c)
    if bad:
        reasons.append(bad.replace("roots", "candidate u-values"))
        return reasons
    cands = frozenset(roots)
    if len(cands) < 2:
        reasons.append("candidate u-values are not distinct")
    valid = frozenset({u for u in cands if u > 0})
    if not valid:
        reasons.append(
            "no candidate u is positive: k^x > 0 leaves an empty solution set"
        )
    x_roots: set[int] = set()
    for u in valid:
        m, v = 0, 1
        while v < u:
            v *= k
            m += 1
        if v != u:
            reasons.append(
                f"valid u={u} is not a power of {k}: x = log_{k}(u) non-integer"
            )
        else:
            x_roots.add(m)
    if cands != p["candidate_u"]:
        reasons.append(f"stored candidates {set(p['candidate_u'])} ≠ {set(cands)}")
    if valid != p["valid_u"]:
        reasons.append(f"stored valid {set(p['valid_u'])} ≠ {set(valid)}")
    if frozenset(x_roots) != p["x_roots"]:
        reasons.append(f"stored x-roots {set(p['x_roots'])} ≠ {x_roots}")
    return reasons


@in_scope_of(exponential_equation_lead)
def exponential_equation_lead_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a·k^(2x) + b·k^x + c = 0 with a ≠ 1. Re-solve a·u² + b·u + c = 0
    from the shown coefficients with sympy; it must have two distinct rational
    roots (factorisable), at least one positive (else no solution), and every
    positive one an integer power of k (x = log_k u an integer, negative or
    not). Cross-check the stored candidate / valid / x-root sets."""
    p = instance.params
    k, a, b, c = p["base"], p["a_coef"], p["b_coef"], p["c_coef"]
    reasons: list[str] = []
    if a in (0, 1):
        reasons.append(f"a = {a}: not the non-monic equation this item asks")
    u = sympy.Symbol("u")
    roots = sympy.solve(a * u**2 + b * u + c, u)
    if len(set(roots)) != 2 or not all(r.is_rational for r in roots):
        reasons.append(f"a·u² + b·u + c has roots {roots}: not two distinct rationals")
        return reasons
    cands = frozenset(roots)
    valid = frozenset(r for r in cands if r > 0)
    if not valid:
        reasons.append("no candidate u is positive: k^x > 0 leaves no solution")
    x_roots = set()
    for r in valid:
        x = sympy.nsimplify(sympy.log(r, k))
        if not x.is_integer:
            reasons.append(f"u = {r} is not an integer power of {k}")
        else:
            x_roots.add(int(x))
    for key, mine in (
        ("candidate_u", cands),
        ("valid_u", valid),
        ("x_roots", frozenset(x_roots)),
    ):
        if mine != p[key]:
            reasons.append(f"stored {key} {set(p[key])} ≠ {set(mine)}")
    return reasons


_HFF_MAX_DENOM = 4


@in_scope_of(hyperbola_from_features)
def hyperbola_from_features_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f(x) = a/(x + p) + q undefined at x = k, an axis of symmetry
    y = ±x + c, the y-intercept y₀, and the ask f ≤ 0 or f ≥ 0. Re-derive p, q and a
    by solving those facts as equations, then solve the inequality with sympy's
    ``solveset`` and cross-check the stored answers.

    Independent of the construction, which draws a, p, q first and builds the
    interval from the q-sign mirror; ``solveset`` knows nothing of that rule, so
    a union of rays or a flipped endpoint would show up here."""
    pr = instance.params
    x, pp, qq, aa = sympy.symbols("x p q a")
    reasons: list[str] = []
    (p,) = sympy.solve(pr["excluded_x"] + pp, pp)  # x + p = 0 at x = k
    slope = 1 if pr["line"] == "rising" else -1
    (q,) = sympy.solve(qq - (slope * -p + pr["line_const"]), qq)  # M on the axis
    (a,) = sympy.solve(aa / p + q - pr["y_intercept"], aa)  # f(0) = y₀
    for name, got in (("p", p), ("q", q), ("a", a)):
        if got != pr[name]:
            reasons.append(f"stored {name} {pr[name]} ≠ re-derived {got}")
    if not (a.is_integer and a != 0):
        reasons.append(f"a = {a} is not a non-zero integer")
        return reasons
    f = a / (x + p) + q
    rel = sympy.Le if pr["ask"] == "le" else sympy.Ge
    region = sympy.solveset(rel(f, 0), x, sympy.S.Reals)
    if not (
        isinstance(region, sympy.Interval)
        and region.start.is_finite
        and region.end.is_finite
    ):
        reasons.append(f"f(x) {pr['ask']} 0 is {region}, not one bounded interval")
        return reasons
    if region != pr["solution_set"]:
        reasons.append(f"stored {pr['solution_set']} ≠ solved {region}")
    (cx,) = sympy.solve(f, x)
    if cx == 0:
        reasons.append("the x-intercept is the y-intercept: C and D coincide")
    if cx.q > _HFF_MAX_DENOM:
        reasons.append(f"x-intercept {cx} has a denominator over {_HFF_MAX_DENOM}")
    return reasons


@in_scope_of(hyperbola_properties)
def hyperbola_properties_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the equation ``f(x) = a/(x - m) + q`` (m = -p). Every sub-part is
    well-posed only if, re-derived from ``a, p, q`` alone (not the stored answers):

    - ``a`` is a positive perfect square — the closest point A = (-p+√a, q+√a) is a
      lattice point (4.5), and A is a genuine distance-minimiser (``u⁴ = a²`` gives
      the real ``u = √a`` iff ``a`` is a square);
    - ``q ≠ 0`` and ``q | a`` — the 4.4 region is one non-empty half-open interval
      with an *integer* x-intercept ``C = -a/q - p``: ``f ≤ 0`` on ``[C, m)`` for
      ``q > 0``, its mirror ``f ≥ 0`` on ``(m, C]`` for ``q < 0``;
    - ``q + √a ≠ 0`` — A is off the x-axis, so it does not collide with C;
    - ``p ≠ 0`` — M = (m, q) is off the y-axis (4.1);
    - ``A_x = -p + √a ≠ 0`` — A is off the y-axis, so under the y-axis reflection
      (4.6) A′ ≠ A and ``AA′ = 2|A_x| ≠ 0``, and A does not collide with D;
    - ``C ≠ 0`` — the x-intercept is off the y-axis (distinct from the y-intercept D).
    """
    p = instance.params
    a, pp, q = p["a"], p["p"], p["q"]
    reasons: list[str] = []

    if a <= 0:
        reasons.append(f"a = {a} ≤ 0: hyperbola opens the wrong way for this archetype")
        return reasons
    r = int(math.isqrt(a))
    if r * r != a:
        reasons.append(f"a = {a} is not a perfect square: A is not a lattice point")
    if q == 0:
        reasons.append("q = 0: the x-axis is an asymptote, so f has no x-intercept C")
    elif a % q != 0:
        reasons.append(f"q = {q} does not divide a = {a}: x-intercept is non-integer")
    elif q + r == 0:
        reasons.append(f"A_y = q+√a = {q + r}: A on the x-axis ⇒ A = C")
    if pp == 0:
        reasons.append("p = 0: asymptote intersection M lies on the y-axis")
    a_x = -pp + r
    if a_x == 0:
        reasons.append(f"A_x = -p+√a = {a_x}: A on the y-axis ⇒ AA′ = 0 and A = D")
    if q != 0:
        c_x = sympy.Rational(-a, q) - pp
        if c_x == 0:
            reasons.append("x-intercept C = 0: C coincides with the y-axis / D")
    return reasons


@in_scope_of(exponential_inverse)
def exponential_inverse_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: A(ax, ay), the f–g intersection, and B(0, by), the y-intercept of
    ``f(x) = p^x + q``. Re-deriving from those two points alone, the archetype is
    well-posed only when:

    - ``q = by - 1`` and ``p^ax = ay - q`` give a base that is an integer ``p ≥ 2``
      (A right of the y-axis, f increasing) or a unit fraction ``p = 1/n``, ``n ≥ 2``
      (A left of it, f decreasing) — so ``ay - q`` must be a perfect ``|ax|``-th
      power ``n^|ax|``, 6.1 has an exact answer, and 6.2's range is ``y > q``;
    - ``ay ≠ 0`` — g = mx + c is not horizontal, so g⁻¹ exists (6.3/6.4);
    - ``ax ≠ by`` — g's two points, A and the swapped B(by, 0), have distinct x, so
      the slope ``m = ay/(ax - by)`` is defined.
    """
    p = instance.params
    ax, ay, by = p["ax"], p["ay"], p["by"]
    reasons: list[str] = []

    if ay == 0:
        reasons.append("ay = 0: g is horizontal, so g⁻¹ does not exist")
    if ax == by:
        reasons.append(f"ax = by = {ax}: g's two points share an x, slope undefined")

    q = by - 1
    power = ay - q  # must equal n^|ax|, for p = n (ax > 0) or p = 1/n (ax < 0)
    if power < 2 or ax == 0:
        reasons.append(f"p^ax = ay - q = {power}: no valid exponential base")
    else:
        k = abs(ax)
        root = round(power ** (1.0 / k))
        if not any(n**k == power for n in (root - 1, root, root + 1) if n >= 2):
            kind = "an integer" if ax > 0 else "a unit fraction"
            reasons.append(
                f"p^ax = {power} is not a perfect {k}-th power: p is not {kind}"
            )
    return reasons


@in_scope_of(log_inverse_shifted_range)
def log_inverse_shifted_range_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f(x) = log_{1/n} x with (P ; t) on it, and h, f⁻¹ moved d units
    right, read for x > x_from. The tutee finds t, A, f⁻¹ and its asymptote,
    sketches f⁻¹, and gives h's y-values there. In scope when the base is a unit
    fraction 1/n (n ≥ 2, so f falls as drawn), P > 1 is a whole power of n (t is a
    whole number below 0, and the point sits right of A as drawn), and h's bound
    h(x_from) is a whole number; and every stored answer matches. Checked
    independently of the generator: t by repeated division, f⁻¹ by composing it
    with f at sample points, h's bound by evaluating h.
    """
    p = instance.params
    n, big_p, d, x_from = p["n"], p["P"], p["d"], p["x_from"]
    reasons: list[str] = []
    if n < 2:
        reasons.append(f"the base 1/{n} is not a unit fraction below 1")
        return reasons
    k, rest = 0, big_p
    while rest > 1 and rest % n == 0:
        rest, k = rest // n, k + 1
    if rest != 1 or k == 0:
        reasons.append(f"P = {big_p} is not a whole power of {n} above 1")
    elif p["t"] != -k:
        reasons.append(f"stored t {p['t']} is not log_(1/{n}) {big_p} = {-k}")
    if tuple(p["A"]) != (1, 0):
        reasons.append(f"stored A {p['A']} is not (1 ; 0)")
    x = sympy.Symbol("x")
    inverse = p["inverse"]
    base = sympy.Rational(1, n)
    for v in (-2, 0, 1, 3):  # f(f⁻¹(v)) = v
        if sympy.simplify(sympy.log(inverse.subs(x, v), base) - v) != 0:
            reasons.append(f"stored inverse {inverse} is not f⁻¹ at x = {v}")
            break
    if p["asymptote"] != 0:
        reasons.append(f"stored asymptote y = {p['asymptote']} is not y = 0")
    bound = base ** (x_from - d)  # h(x_from); h falls, so it is the sup
    if not bound.is_Integer:
        reasons.append(f"h({x_from}) = {bound} is not whole")
    elif p["shifted_range"] != sympy.Interval.open(0, bound):
        reasons.append(f"stored shifted_range {p['shifted_range']} is not (0; {bound})")
    return reasons


@in_scope_of(parabola_properties)
def parabola_properties_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the turning point ``C(h, q)`` and a point ``B(bx, by)`` on a
    parabola ``f(x) = a(x + p)^2 + q`` (p = -h). Re-deriving the stretch from the
    two presented points alone, ``a = (by - q)/(bx - h)^2``, the archetype is
    well-posed only when:

    - ``bx ≠ h`` — B is a genuine *second* point, so the stretch is determined (5.1);
    - ``a`` is a negative integer — the parabola is downward (5.2's "no real roots ⇔
      max < 0 ⇔ k < -q" reasoning, and 5.3's "g' > 0 everywhere ⇒ g strictly
      increasing" conclusion both need a max, not a min), and 5.1 expands to integer
      coefficients (``(bx - h)^2 | (by - q)`` and the quotient is negative);
    - ``q > 0`` — the no-real-roots bound ``k < -q`` is a real negative and the
      reflected g' = 2q - f has a positive minimum (so g never turns).
    """
    p = instance.params
    h, q, bx, by = p["h"], p["q"], p["bx"], p["by"]
    reasons: list[str] = []

    if bx == h:
        reasons.append(f"bx = h = {h}: B is the turning point, not a second point")
        return reasons
    if q <= 0:
        reasons.append(f"q = {q} ≤ 0: no-real-roots bound k < -q is not a negative")

    dx2 = (bx - h) ** 2
    if (by - q) % dx2 != 0:
        reasons.append(
            f"(bx - h)^2 = {dx2} does not divide by - q = {by - q}: a is non-integer"
        )
    else:
        a = (by - q) // dx2
        if a >= 0:
            reasons.append(f"a = {a} ≥ 0: parabola is not downward for this archetype")
    return reasons


@in_scope_of(parabola_and_line)
def parabola_and_line_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ``f`` expanded, and the picture's B, the root the line g passes
    through. Re-deriving from f alone (its leading coefficient and roots, solved
    afresh), the archetype is well-posed only when:

    - f has two distinct, non-zero integer roots, B among them — C is not an
      intercept and g is not the x-axis;
    - the roots are not opposites, so the turning point D is not C;
    - B's x and the roots' sum are even, so the tangent point (over B's x halved)
      and D are whole;
    - C and D are within the printable scale.
    """
    p = instance.params
    f, r = p["f_expanded"], p["r"]
    x = sympy.Symbol("x")
    reasons: list[str] = []
    roots = sympy.solve(f, x)
    if len(roots) != 2 or not all(t.is_integer for t in roots):
        return [f"f = {f}: roots {roots} are not two distinct integers"]
    if r not in roots:
        reasons.append(f"B's x = {r} is not a root of f")
    if 0 in roots:
        reasons.append("a root at 0: C is an x-intercept, g is the x-axis")
    if roots[0] + roots[1] == 0:
        reasons.append("opposite roots: D sits on C")
    if r % 2 or (roots[0] + roots[1]) % 2:
        reasons.append("B's x or the roots' sum is odd: a half-integer answer")
    cy, dy = f.subs(x, 0), f.subs(x, (roots[0] + roots[1]) / 2)
    if abs(cy) > _PL_LIMIT or abs(dy) > _PL_LIMIT:
        reasons.append(f"C's y {cy} or D's y {dy} is beyond ±{_PL_LIMIT}")
    return reasons


@in_scope_of(cubic_graph_analysis)
def cubic_graph_analysis_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the drawn f (its expanded form is what is plotted) and the two
    turning points printed on it. Re-deriving from f alone (f′'s roots solved
    afresh), the archetype is well-posed only when:

    - f is a cubic with integer coefficients;
    - f′ has two distinct integer roots, and they are the printed turning points;
    - their sum is even, so the point of inflection is whole;
    - both turning points are within the printable scale.
    """
    p = instance.params
    f = p["f_expanded"]
    x = sympy.Symbol("x")
    poly = sympy.Poly(f, x)
    if poly.degree() != 3 or not all(c.is_integer for c in poly.all_coeffs()):
        return [f"f = {f} is not a cubic with integer coefficients"]
    roots = sorted(sympy.solve(sympy.diff(f, x), x))
    if len(roots) != 2 or not all(t.is_integer for t in roots):
        return [f"f′ roots {roots} are not two distinct integers"]
    reasons: list[str] = []
    printed = [(p["t1"], p["y1"]), (p["t2"], p["y2"])]
    if printed != [(t, f.subs(x, t)) for t in roots]:
        reasons.append(f"printed turning points {printed} are not f's")
    if (roots[0] + roots[1]) % 2:
        reasons.append("the turning points' x sum is odd: a half-integer inflection")
    if any(abs(f.subs(x, t)) > _CG_LIMIT for t in roots):
        reasons.append(f"a turning point beyond ±{_CG_LIMIT}")
    return reasons


@in_scope_of(hyperbola_and_line)
def hyperbola_and_line_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ``f`` and ``g``. Re-deriving from f alone (its intercepts solved
    afresh) and g's printed equation, the archetype is well-posed only when:

    - f has one whole x-intercept A and a whole y-intercept B, neither at O;
    - g passes through A and through B's mirror (0; −y_B), so −g is the line AB
      and f + g ≥ 0 can be read off f and −g;
    - g is not parallel to h(x) = x + p + q, and meets it at a lattice point (A
      itself is allowed: a coincidence, not an ill-posed question);
    - A, B and that point are within the printable scale;
    - k_area's two k sit d either side of A with |m|d²/2 the printed area.
    """
    p = instance.params
    f, g = p["f_expr"], p["g_expr"]
    x = sympy.Symbol("x")
    reasons: list[str] = []
    roots = sympy.solve(f, x)
    if len(roots) != 1 or not roots[0].is_integer or roots[0] == 0:
        return [f"f = {f}: x-intercepts {roots} are not one whole non-zero x"]
    xa, yb = roots[0], f.subs(x, 0)
    if not yb.is_integer or yb == 0:
        return [f"f(0) = {yb} is not a whole non-zero y"]
    if g.subs(x, xa) != 0 or g.subs(x, 0) != -yb:
        reasons.append(f"g = {g} does not pass through A({xa}; 0) and (0; {-yb})")
    m = sympy.diff(g, x)
    pole = sympy.solve(sympy.denom(sympy.together(f)), x)[0]
    t = sympy.limit(f, x, sympy.oo) - pole  # M = (pole; q) on y = x + t
    if m == 1:
        return reasons + ["g is parallel to h"]
    gh_x = sympy.solve(sympy.Eq(g, x + t), x)[0]
    if not gh_x.is_integer:
        reasons.append(f"g meets h at x = {gh_x}, not a lattice point")
    if max(abs(xa), abs(yb), abs(gh_x), abs(gh_x + t)) > _HL_LIMIT:
        reasons.append(f"A, B or g ∩ h is beyond ±{_HL_LIMIT}")
    lo, hi = sorted(p["k_set"])
    d = sympy.Rational(hi - lo, 2)
    if lo + d != xa or abs(m) * d * d / 2 != p["area"]:
        reasons.append(f"k = {lo}, {hi} do not give area {p['area']} about A")
    return reasons


@in_scope_of(hyperbola_from_line_meetings)
def hyperbola_from_line_meetings_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: g(x) = x + c through the foot of f's vertical asymptote, g meeting
    y = q at x = h and f at x = x_f and on the y-axis. The tutee finds a, p, q, then
    the translation of g onto the axis of symmetry that cuts f. In scope when the
    four conditions fix one f with a ≠ 0 and p ≠ 0, f and g meet nowhere else, g is
    not already that axis (q ≠ 0) and the gradient-1 axis cuts f twice — solved
    here by sympy.solve on the conditions as printed, independently of the
    generator."""
    g = instance.params
    h, x_f = g["h"], g["x_f"]
    a, p, q, c, x = sympy.symbols("a p q c x")
    f = a / (x + p) + q
    line = x + c
    conds = [
        sympy.Eq(p, c),  # g's x-intercept −c is on x = −p
        sympy.Eq(line.subs(x, h), q),
        sympy.Eq(f.subs(x, 0), line.subs(x, 0)),
        sympy.Eq(f.subs(x, x_f), line.subs(x, x_f)),
    ]
    sols = [
        s for s in sympy.solve(conds, [a, p, q, c], dict=True)
        if s[a] != 0 and s[p] != 0
    ]  # fmt: skip
    if len(sols) != 1:
        return [f"h = {h}, x_f = {x_f} fix {len(sols)} hyperbolas, not one"]
    (s,) = sols
    reasons = []
    meet = sympy.solve(sympy.Eq(f.subs(s), line.subs(s)), x)
    if set(meet) != {0, x_f}:
        reasons.append(f"f and g meet at x = {meet}, not only 0 and {x_f}")
    if s[q] == 0:
        reasons.append("q = 0: g is already the axis of symmetry")
    cuts = sympy.solve(sympy.Eq(x + s[p] + s[q], f.subs(s)), x)
    if len([r for r in cuts if r.is_real]) != 2:
        reasons.append(f"a = {s[a]}: the gradient-1 axis does not cut f twice")
    for key in ("a", "p", "q", "c"):
        if g[key] != s[sympy.Symbol(key)]:
            reasons.append(f"stored {key} = {g[key]} ≠ {s[sympy.Symbol(key)]}")
    return reasons


@in_scope_of(parabola_and_exponential)
def parabola_and_exponential_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ``g``, f's sign (−b^x + q or b^x + q), DT, and the printed f of
    the inverse part. Re-deriving D from g′ = 0 and b from b^{x_D} = DT, the
    archetype is well-posed only when:

    - g has two distinct whole non-zero roots and a whole turning point D off the
      y-axis (else T is f's y-intercept, where DT = 1 whatever b, and the k
      interval between g(0) and D's y is empty);
    - b is a positive rational other than 1, and the printed f is ±b^x + D's y;
    - the root-sign word ("positive"/"negative") is the side of the y-axis D is on;
    - g(0), D and DT stay on a printable scale.
    """
    p = instance.params
    g, dt = p["g_expr"], p["dt"]
    x = sympy.Symbol("x")
    roots = sympy.solve(g, x)
    if len(roots) != 2 or not all(r.is_integer and r != 0 for r in roots):
        return [f"g = {g}: roots {roots} are not two whole non-zero x"]
    (xd,) = sympy.solve(sympy.diff(g, x), x)
    if not xd.is_integer or xd == 0:
        return [f"g's turning point is at x = {xd}, not a whole x off the y-axis"]
    yd, cy = g.subs(x, xd), g.subs(x, 0)
    reasons: list[str] = []
    bases = [b for b in sympy.solve(sympy.Symbol("b") ** xd - dt) if b.is_positive]
    if len(bases) != 1 or not bases[0].is_rational or bases[0] == 1:
        return [f"b^{xd} = {dt} gives no single rational base other than 1: {bases}"]
    (b,) = bases
    if sympy.simplify(p["f_expr"] - (p["f_sign"] * b**x + yd)) != 0:
        reasons.append(f"f = {p['f_expr']} is not ±{b}^x + {yd}")
    if p["root_sign"] != ("positive" if xd > 0 else "negative"):
        reasons.append(f"'{p['root_sign']} roots' but D is at x = {xd}")
    if max(abs(cy), abs(yd)) > _PE_LIMIT or max(dt.p, dt.q) > _PE_DT_LIMIT:
        reasons.append(f"g(0) = {cy}, D's y = {yd} or DT = {dt} is off the scale")
    return reasons


# The exact values a student reads off the special-angle table, by function.
_CAC_SPECIAL = {
    "sin": (0.0, 0.5, math.sqrt(2) / 2, math.sqrt(3) / 2, 1.0),
    "cos": (0.0, 0.5, math.sqrt(2) / 2, math.sqrt(3) / 2, 1.0),
    "tan": (0.0, math.sqrt(3) / 3, 1.0, math.sqrt(3)),
}
_CAC_FN = {"sin": math.sin, "cos": math.cos, "tan": math.tan}


def _cac_rhs(p: dict, x: float) -> float:
    a = math.radians(p["alpha"] + p["a_x_sign"] * x)
    b = math.radians(p["beta"] + p["b_x_sign"] * x)
    if p["outer"] == "sin":
        first, second = math.sin(a) * math.cos(b), math.cos(a) * math.sin(b)
        return first + p["form_sign"] * second
    first, second = math.cos(a) * math.cos(b), math.sin(a) * math.sin(b)
    return first - p["form_sign"] * second


@in_scope_of(compound_angle_collapse)
def compound_angle_collapse_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: k·g(x) equal to a compound-angle expansion over (α ± x) and
    (β ± x), on [0°; 360°]. The tutee collapses the expansion to one ratio of a
    constant angle, divides by k, and solves g(x) = a special value. In scope when
    x really cancels (the right-hand side does not move with x), the value g must
    take is one off the special-angle table, and the graded set is every whole
    degree that solves it — checked numerically from the printed angles,
    independently of the generator."""
    p = instance.params
    reasons = []
    c = _cac_rhs(p, 0.0)
    if any(not math.isclose(_cac_rhs(p, x), c, abs_tol=1e-9) for x in (23, 140, 301)):
        return ["x does not cancel: the right-hand side moves with x"]
    w = c / float(p["k"])
    if not any(math.isclose(abs(w), s, abs_tol=1e-9) for s in _CAC_SPECIAL[p["g"]]):
        reasons.append(f"{p['g']} x = {w:.4f} is not a special value")
    fn = _CAC_FN[p["g"]]
    found = {
        x
        for x in range(361)
        if not (p["g"] == "tan" and x % 180 == 90)
        and math.isclose(fn(math.radians(x)), w, abs_tol=1e-9)
    }
    graded = {int(s) for s in p["answer_solutions"]}
    if not found or graded != found:
        reasons.append(
            f"graded solutions {sorted(graded)}, but {sorted(found)} solve it"
        )
    return reasons


@in_scope_of(trig_half_angle_show)
def trig_half_angle_show_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: F(φ) = ±√((cos 2θ ± 1)/2) to show without a calculator. The
    tutee reduces φ to its reference angle, takes the co-ratio, and roots a
    double-angle identity. In scope when the statement is true (checked
    numerically from the printed numbers), φ is past 90° so the reduction is a
    move, and θ is acute so the root is the positive one — independently of the
    generator."""
    p = instance.params
    reasons = []
    phi, theta = p["phi"], p["theta"]
    if not 90 < phi < 360 or phi % 90 == 0:
        reasons.append(f"φ = {phi}° needs no reduction or lies on an axis")
    if not 0 < theta < 90:
        reasons.append(f"θ = {theta}° is not acute")
    lhs = _CAC_FN[p["fn"]](math.radians(phi))
    c = math.cos(math.radians(2 * theta))
    rhs = p["sign"] * math.sqrt((1 + c) / 2 if p["co"] == "cos" else (1 - c) / 2)
    if not math.isclose(lhs, rhs, abs_tol=1e-12):
        reasons.append(f"{p['fn']} {phi}° = {lhs:.6f}, but the right side is {rhs:.6f}")
    return reasons


@in_scope_of(reduce_to_compound_ratio)
def reduce_to_compound_ratio_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a sum of two products of ratios to simplify without a calculator,
    then a double angle in terms of p. The tutee reduces each factor and reads off
    a compound-angle expansion. In scope when every printed angle is past 90° and
    off the axes (each factor is a reduction), the printed sum equals f(θ) for an
    acute θ that is not a multiple of 15° (else p is a known value), and the
    double angle asked for is 2θ — checked numerically from the printed numbers,
    independently of the generator."""
    p = instance.params
    reasons = []
    for fn, phi in p["factors"]:
        if phi <= 90 or phi % 90 == 0:
            reasons.append(f"{fn} {phi}° needs no reduction or lies on an axis")
    (f1, a1), (f2, a2), (f3, a3), (f4, a4) = p["factors"]

    def val(fn, deg):
        return _CAC_FN[fn](math.radians(deg))

    total = val(f1, a1) * val(f2, a2) + p["printed_sign"] * val(f3, a3) * val(f4, a4)
    theta = p["theta"]
    if not 0 < theta < 90 or theta % 15 == 0:
        reasons.append(f"θ = {theta}° is not acute, or is special")
    if not math.isclose(total, val(p["f"], theta), abs_tol=1e-12):
        reasons.append(f"the expression is {total:.6f}, not {p['f']} {theta}°")
    if p["target_latex"] != rf"\{p['target']} {2 * theta}^\circ":
        reasons.append(f"6.1.2 asks {p['target_latex']}, not a ratio of 2θ")
    return reasons


def _tgk_denominator(latex: str, half: float) -> float:
    """The quotient's printed denominator, evaluated at the half angle (degrees)
    from its LaTeX."""
    text = latex.replace(r"\sin^2 {a}", "*sin(a)**2").replace(
        r"\cos^2 {a}", "*cos(a)**2"
    )
    a = sympy.Symbol("a")
    return float(sympy.sympify(text).subs(a, sympy.rad(half)))


@in_scope_of(tan_given_in_k)
def tan_given_in_k_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: tan θ = k for a whole θ, then a co-function of 90° − θ, a
    quotient 2 sin a cos a over a disguised ±2 cos θ (a = θ/2), and sin |2θ − 90°|,
    each in terms of k. The tutee builds the k-1 triangle and uses the
    co-function, double-angle and compound-angle rules. In scope when θ is acute
    and not special (k would be known), a is whole, the three printed angles
    differ and none is 0°, and each answer, at k = tan θ, equals its ratio
    computed in floats from the printed angles — independently of the generator."""
    p = instance.params
    reasons = []
    theta, half = p["theta"], p["half"]
    if not 0 < theta < 90 or theta % 15 == 0:
        reasons.append(f"θ = {theta}° is not acute, or tan θ is a known value")
    if 2 * half != theta:
        reasons.append(f"the half angle {half}° is not θ/2")
    angles = {theta, p["cof_angle"], p["comp_angle"]}
    if len(angles) < 3 or 0 in angles:
        reasons.append(f"the printed angles {sorted(angles)} repeat or include 0°")
    k = math.tan(math.radians(theta))
    den = _tgk_denominator(_TGK_DENOMINATORS[p["den_form"]][0], half)
    h = math.radians(half)
    want = {
        "ans_cof": _CAC_FN[p["cof_fn"]](math.radians(p["cof_angle"])),
        "ans_quot": 2 * math.sin(h) * math.cos(h) / den,
        "ans_comp": math.sin(math.radians(p["comp_angle"])),
    }
    for key, value in want.items():
        got = float(sympy.sympify(p[key]).subs(sympy.Symbol("k"), k))
        if not math.isclose(got, value, abs_tol=1e-12):
            reasons.append(f"{key} is {got:.9f} at k = tan θ, not {value:.9f}")
        if sympy.sympify(p[key]).free_symbols != {sympy.Symbol("k")}:
            reasons.append(f"{key} is not written in terms of k")
    return reasons


def _rsr_value(fn: str, base: int, sign: int, x: float) -> float:
    """A printed factor fn(base° + sign·x) in floats, rounded off near 0."""
    v = _CAC_FN[fn](math.radians(base + sign * x))
    return 0.0 if abs(v) < 1e-9 else v


@in_scope_of(reduce_sqrt_real)
def reduce_sqrt_real_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: E, a quotient of three factors sin or cos of (base° ± x) or −x,
    two over one; E as one ratio, then where √E is real on [0°; 360°]. The tutee
    reduces each factor, cancels, and reads the sign of the ratio off the circle,
    leaving out where E is undefined. In scope when every base is a whole number
    of quarter turns, at least one is past 360°, none is a bare + x, the
    simplified ratio is ± sin x or ± cos x and agrees with E wherever E is
    defined, and the set holds exactly the half-degrees where E is defined and
    ≥ 0 — checked in floats from the printed factors, independently of the
    generator."""
    p = instance.params
    reasons = []
    factors = [
        (p[f"{f}_fn"], p[f"{f}_base"], p[f"{f}_sign"]) for f in ("f1", "f2", "f3")
    ]
    for fn, base, sign in factors:
        if base % 90 or base < 0:
            reasons.append(f"{fn}({base}° ± x) is not a quarter-turn reduction")
        if base == 0 and sign > 0:
            reasons.append(f"{fn} x is printed as it is, no reduction")
    if max(base for _, base, _ in factors) <= 360:
        reasons.append("no base is past 360°: no whole turn to take off")
    x = sympy.Symbol("x")
    ratio = sympy.sympify(p["answer_simplify"])
    if ratio not in (
        sympy.sin(x),
        -sympy.sin(x),
        sympy.cos(x),
        -sympy.cos(x),
    ):
        reasons.append(f"E simplifies to {ratio}, not a single ratio")
        return reasons
    real_set = p["answer_real"]
    pieces = real_set.args if isinstance(real_set, sympy.Union) else (real_set,)
    spans = []
    for i in pieces:  # an isolated point is a closed span of no width
        if isinstance(i, sympy.FiniteSet):
            spans += [(float(v), float(v), False, False) for v in i]
        else:
            spans.append((float(i.start), float(i.end), i.left_open, i.right_open))

    def in_set(deg: float) -> bool:
        return any(
            (lo < deg if l_open else lo <= deg) and (deg < hi if r_open else deg <= hi)
            for lo, hi, l_open, r_open in spans
        )

    fn = math.sin if ratio.has(sympy.sin) else math.cos
    sign = -1 if ratio.could_extract_minus_sign() else 1
    for step in range(721):
        deg = step / 2
        a, b, c = (_rsr_value(*f, deg) for f in factors)
        if c == 0:
            if in_set(deg):
                reasons.append(f"x = {deg}° is in the set but E is undefined there")
            continue
        e = a * b / c
        if not math.isclose(e, sign * fn(math.radians(deg)), abs_tol=1e-9):
            reasons.append(f"E = {e:.6f} at x = {deg}°, not {ratio}")
            break
        if in_set(deg) != (e >= -1e-12):
            reasons.append(f"x = {deg}°: E = {e:.6f}, but the set says otherwise")
            break
    return reasons


@in_scope_of(cubes_identity_proof)
def cubes_identity_proof_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: tan(base° ± x) times 1 − cos²x (or 1 − sin²x) plus the other
    square, to be proved equal to a factored sum or difference of cubes over
    ±cos x or sin x. The tutee reduces the tan, swaps the Pythagorean square,
    writes one fraction and factors the cubes. In scope when the base is a whole
    number of quarter turns in [0°; 540°], the argument is not a bare + x, the
    square printed matches the ratio the reduction leaves (1 − cos²x with tan x,
    1 − sin²x with 1/tan x, so the fraction clears), and the two printed sides
    agree in floats at points away from the asymptotes — computed from the
    printed angle and the printed right side, independently of the generator.
    The variable is x, θ, α or β."""
    p = instance.params
    reasons = []
    base, sign, eps, left = p["base"], p["sign"], p["eps"], p["left"]
    if p["letter"] not in ("x", "theta", "alpha", "beta"):
        reasons.append(f"the variable {p['letter']!r} is not x, θ, α or β")
    if base % 90 or not 0 <= base <= 540:
        reasons.append(f"tan({base}° ± x) is not a quarter-turn reduction in range")
    if base == 0 and sign > 0:
        reasons.append("tan x is printed as it is, no reduction")
    half_turns = base % 180 == 0
    if (left == "tan") != half_turns:
        reasons.append(f"the square printed ({left}) does not suit tan({base}° ± x)")
    for deg in (17.0, 71.0, 133.0, 208.0, 299.0, 341.0):
        r = math.radians(deg)
        s_, c_ = math.sin(r), math.cos(r)
        t = math.tan(math.radians(base + sign * deg))
        lhs = t * s_**2 + c_**2 if left == "tan" else t * c_**2 + s_**2
        if eps < 0:
            num = (s_ - c_) * (1 + s_ * c_)
        else:
            num = (s_ + c_) * (1 - s_ * c_)
        if left == "tan":
            den = -c_ if eps < 0 else c_
        else:
            den = s_
        if not math.isclose(lhs, num / den, rel_tol=1e-9, abs_tol=1e-9):
            reasons.append(f"at x = {deg}°: LHS = {lhs:.6f}, RHS = {num / den:.6f}")
            break
    return reasons


@in_scope_of(ap_trig_general_solution)
def ap_trig_general_solution_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: three terms from a·sin²x, b·cos²x and (c/2)·sin 2x, the first
    three of an arithmetic sequence with d ≠ 0; the general solution. The tutee
    equates the differences, factorises in sin x and cos x, rejects the tan x
    that makes d = 0 and writes x₀ + k·180°. In scope when the three terms are
    one of each kind, the middle is not the sin 2x term (that gives only the
    d = 0 root), the two printed tan values are the two solutions of the
    sequence's condition with exactly one of them giving d = 0, cos x = 0 is no
    solution, and x₀ is in (0°; 180°) with tan x₀ the other value and the terms
    a sequence there with d ≠ 0 — all from the printed coefficients, in floats
    and exact fractions, independently of the generator."""
    p = instance.params
    reasons = []
    names = [p["first_name"], p["middle_name"], p["last_name"]]
    if sorted(names) != ["cos", "mixed", "sin"]:
        reasons.append(f"the terms are {names}, not one of each kind")
        return reasons
    if p["middle_name"] == "mixed":
        reasons.append("sin 2x in the middle: a double root, and that one is d = 0")
    a, b, c = Fraction(p["a"]), Fraction(p["b"]), Fraction(p["c"])

    def over_cos2(name: str, t: Fraction) -> Fraction:  # term / cos²x at tan x = t
        return {"sin": a * t * t, "cos": b, "mixed": c * t}[name]

    def at(name: str, deg: float) -> float:
        r = math.radians(deg)
        s_, c_ = math.sin(r), math.cos(r)
        return {"sin": a * s_ * s_, "cos": b * c_ * c_, "mixed": c * s_ * c_}[name]

    f, m, last = names
    # at cos x = 0 only the a·sin²x term survives, so cos x = 0 solves
    # 2m − f − l = 0 only if its sin²x coefficient there is 0
    lead = sum((2 if n == m else -1) * (a if n == "sin" else 0) for n in names)
    if lead == 0:
        reasons.append("the sin²x terms cancel: cos x = 0 is a solution too")
    tans = sorted(
        Fraction(sympy.Rational(t).p, sympy.Rational(t).q) for t in p["answer_tans"]
    )
    if len(tans) != 2 or tans[0] == tans[1]:
        reasons.append(f"tan x values {tans}: not two distinct")
        return reasons
    zero_d = []
    for t in tans:
        if 2 * over_cos2(m, t) != over_cos2(f, t) + over_cos2(last, t):
            reasons.append(f"tan x = {t} does not make the terms a sequence")
        if over_cos2(f, t) == over_cos2(m, t):
            zero_d.append(t)
    if len(zero_d) != 1:
        reasons.append(f"{len(zero_d)} of the tan values give d = 0, not one")
        return reasons
    kept = next(t for t in tans if t not in zero_d)
    x0 = float(p["answer_x"])
    if not 0 < x0 < 180:
        reasons.append(f"x₀ = {x0}° is not in (0°; 180°)")
    if not math.isclose(math.tan(math.radians(x0)), float(kept), rel_tol=1e-3):
        reasons.append(f"tan {x0}° is not {kept}")
    exact = math.degrees(math.atan(float(kept))) % 180
    for deg in (exact, exact + 180):
        t1, t2, t3 = (at(n, deg) for n in names)
        if not math.isclose(t2 - t1, t3 - t2, abs_tol=1e-9):
            reasons.append(f"at x = {deg:.2f}° the differences are not equal")
        if math.isclose(t2 - t1, 0, abs_tol=1e-9):
            reasons.append(f"at x = {deg:.2f}° the common difference is 0")
    return reasons


@in_scope_of(double_angle_tan_graph)
def double_angle_tan_graph_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f(x) = a·fn(2x) drawn on [−135°; 135°], g(x) = tan 2x ± 1 to
    sketch; f's period, f shifted to h, h's range, and where (tan 2x ± 1)·f(x)
    (or (∓1 − tan 2x)·f(x)) is ≥ 0 or ≤ 0 on one half. The tutee reads the period,
    reduces the shift, and splits the half at the zeros and asymptotes. In scope
    when the period is 180°, h is one ±sin or ±cos of 2x (no phase left) equal to
    f moved the printed way, the range is [−|a|; |a|], the zeros are exactly the
    x in the half where tan 2x = ∓1, and the set holds exactly the half-degrees
    where the product is defined and has the sign — checked in floats on a
    half-degree scan, independently of the generator."""
    p = instance.params
    reasons = []
    fn, a, q, sigma = p["fn"], p["a"], p["q"], p["sigma"]
    lo, hi = {"pos": (0, 135), "neg": (-135, 0)}[p["half"]]
    if p["answer_period"] != 180:
        reasons.append(f"the period is {p['answer_period']}, not 180°")
    if abs(q) != 1:
        reasons.append(f"q = {q}: tan 2x = {-q} has no half-degree roots")
    x = sympy.Symbol("x")
    h = sympy.sympify(p["answer_shift"])
    if h.has(sympy.pi) or len(h.atoms(sympy.sin, sympy.cos)) != 1:
        reasons.append(f"h = {h} is not one ratio of 2x")

    def f_at(deg: float) -> float:
        r = math.radians(2 * deg)
        return a * (math.cos(r) if fn == "cos" else math.sin(r))

    for deg in (7.0, 31.0, 58.0, 100.0):
        got = float(h.subs(x, math.radians(deg)))
        if not math.isclose(got, f_at(deg + p["shift"]), abs_tol=1e-9):
            reasons.append(f"h({deg}°) = {got:.6f}, not f({deg}° + {p['shift']}°)")
            break
    if p["answer_range"] != sympy.Interval(-abs(a), abs(a)):
        reasons.append(f"the range is {p['answer_range']}, not [−{abs(a)}; {abs(a)}]")
    roots = [
        step / 2
        for step in range(2 * lo, 2 * hi + 1)
        if (step / 2 * 2) % 180 != 90
        and math.isclose(math.tan(math.radians(step)), -q, abs_tol=1e-9)
    ]
    if sorted(float(z) for z in p["answer_zeros"]) != roots:
        reasons.append(f"the zeros are {p['answer_zeros']}, the scan gives {roots}")
    want = 1 if p["rel"] == "ge" else -1
    answer = p["answer_sign"]
    pieces = answer.args if isinstance(answer, sympy.Union) else (answer,)
    spans = []
    for i in pieces:  # a lone point is a closed span of no width
        if isinstance(i, sympy.FiniteSet):
            spans += [(float(v), float(v), False, False) for v in i]
        else:
            spans.append((float(i.start), float(i.end), i.left_open, i.right_open))

    def in_set(deg: float) -> bool:
        return any(
            (s < deg if l_open else s <= deg) and (deg < e if r_open else deg <= e)
            for s, e, l_open, r_open in spans
        )

    for step in range(2 * lo, 2 * hi + 1):
        deg = step / 2
        defined = (2 * deg) % 180 != 90
        if defined:
            prod = sigma * (math.tan(math.radians(2 * deg)) + q) * f_at(deg)
            holds = want * prod >= -1e-9
        else:
            holds = False
        if in_set(deg) != holds:
            reasons.append(f"x = {deg}°: in the set is wrong (defined: {defined})")
            break
    return reasons


@in_scope_of(puppet_stage)
def puppet_stage_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a vertical rectangle ABCD of a given area with AB : BC = 1 : r
    on the edge BC of a horizontal base, KB̂C = β and BK̂C = κ in the base; AB
    (a show-that), AC, KC, and KÂC given AB = BK. The tutee solves the area for
    AB, then Pythagoras, the sine rule, Pythagoras and the cosine rule. In scope
    when AB is a whole number, the base triangle closes (β + κ < 180°), BK from
    the printed angles is AB to within the rounding of κ (so "if AB = BK" agrees
    with the base), AC and KC agree with the printed numbers, and KÂC agrees
    with the angle between AK and AC with the stage placed in coordinates (no
    cosine rule) — independently of the generator."""
    p = instance.params
    reasons = []
    area, r, beta, kappa = p["area"], p["r"], p["beta"], float(p["kappa"])
    ab = math.sqrt(area / r)
    if not math.isclose(ab, round(ab)):
        reasons.append(f"AB = √({area}/{r}) is not a whole number")
    if beta + kappa >= 180:
        reasons.append(f"β + κ = {beta + kappa}°: the base triangle does not close")
        return reasons
    bc = r * ab
    rad = math.radians
    bk = bc * math.sin(rad(180 - beta - kappa)) / math.sin(rad(kappa))
    if not math.isclose(bk, ab, rel_tol=0.005):
        reasons.append(f"BK = {bk:.3f} from the base, not AB = {ab:g}")
    if not math.isclose(float(p["answer_ac"]), math.hypot(ab, bc), rel_tol=1e-9):
        reasons.append(f"AC = {p['answer_ac']}, not √(AB² + BC²)")
    kc = bc * math.sin(rad(beta)) / math.sin(rad(kappa))
    if abs(float(p["answer_kc"]) - kc) > 0.006:
        reasons.append(f"KC = {p['answer_kc']}, the sine rule gives {kc:.4f}")
    # the stage in coordinates: B at the origin, BC along x, up is z, K in front
    A = (0.0, 0.0, ab)
    C = (bc, 0.0, 0.0)
    K = (ab * math.cos(rad(beta)), -ab * math.sin(rad(beta)), 0.0)
    u = [k - a for k, a in zip(K, A)]
    v = [c - a for c, a in zip(C, A)]
    dot = sum(x * y for x, y in zip(u, v))
    angle = math.degrees(math.acos(dot / (math.hypot(*u) * math.hypot(*v))))
    # the printed κ is rounded to 0,1°, which moves the sine rule's KC and so the
    # cosine rule's angle by up to 0,17° (β = 124°, r = 2) off the exact stage
    if abs(float(p["answer_kac"]) - angle) > 0.25:
        reasons.append(f"KÂC = {p['answer_kac']}°, the vectors give {angle:.3f}°")
    return reasons


@in_scope_of(exp_trig_quadratic)
def exp_trig_quadratic_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a^(A sin²x) over or with c·a^(B sin x) equal to 1, and a sign
    condition on sin x; the general solution. The tutee equates exponents,
    factorises a quadratic in sin x and keeps the root the condition allows. In
    scope when c is a power of a, the quadratic has rational roots, exactly one of
    them satisfies the condition and lies in [−1; 1], and every printed base angle
    has that sine — checked from the printed numbers, independently of the
    generator."""
    p = instance.params
    reasons = []
    a, c = p["base"], p["c"]
    m = round(math.log(c, a))
    if a**m != c:
        reasons.append(f"{c} is not a power of {a}")
    A, B = p["a_coef"], p["b_coef"]
    disc = B * B + 4 * A * m
    if math.isqrt(disc) ** 2 != disc:
        reasons.append(f"{A}s² − {B}s − {m} does not factorise over ℚ")
        return reasons
    roots = [Fraction(B + s * math.isqrt(disc), 2 * A) for s in (-1, 1)]
    ok = [r for r in roots if (r > 0) == (p["sign"] > 0) and r != 0 and abs(r) <= 1]
    if len(ok) != 1:
        reasons.append(f"roots {roots}: {len(ok)} satisfy the condition")
        return reasons
    for x in p["base_angles"]:
        if not math.isclose(math.sin(math.radians(float(x))), ok[0], abs_tol=1e-4):
            reasons.append(f"sin {x}° is not {ok[0]}")
    return reasons


_SINE_FORM = re.compile(r"\\frac\{\\sin ([A-Z])\}\{([a-z])\}")
_SIDE_FORM = re.compile(r"\\frac\{([a-z])\}\{\\sin ([A-Z])\}")


@in_scope_of(sine_rule_proof)
def sine_rule_proof_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a triangle on the axes, one vertex at the origin, one on the
    positive x-axis and the apex above, with the two sides from the apex labelled;
    prove the sine rule for the two base angles. The tutee drops the height and
    equates its two expressions. In scope when the letters are three, distinct and
    clear of the axes' and the height's, each labelled side is named by the vertex
    it is opposite, the statement pairs each base angle with its own opposite side
    (in either form), and the apex is over the base so the height's foot lies on it
    — independently of the generator."""
    p = instance.params
    o, a, r = p["origin"], p["axis"], p["apex"]
    reasons = []
    if len({o, a, r}) != 3:
        reasons.append(f"the vertices {o}, {a}, {r} are not distinct")
    if {o, a, r} & set("HIOXY"):
        reasons.append("a vertex takes the axes' or the height's letter")
    if p["foot"] in (o, a, r):
        reasons.append(f"the foot {p['foot']} is a vertex")
    want = {r + o: a.lower(), r + a: o.lower()}
    if p["side_labels"] != want:
        reasons.append(f"the sides are labelled {p['side_labels']}, not {want}")
    lhs, _, rhs = p["statement_latex"].partition("=")
    pairs = []
    for half in (lhs, rhs):
        if m := _SINE_FORM.fullmatch(half):
            pairs.append(("sin", m[1], m[2]))
        elif m := _SIDE_FORM.fullmatch(half):
            pairs.append(("side", m[2], m[1]))
        else:
            reasons.append(f"cannot read {half}")
    if len(pairs) == 2:
        if pairs[0][0] != pairs[1][0]:
            reasons.append("the two sides of the statement mix forms")
        if {v for _, v, _ in pairs} != {o, a}:
            reasons.append("the statement is not about the two base angles")
        if any(v.lower() != side for _, v, side in pairs):
            reasons.append("an angle is paired with a side not opposite it")
    x, y = p["apex_xy"]
    if not (0 < x < p["base"] and y > 0):
        reasons.append(f"the apex ({x}; {y}) is not over the base")
    return reasons


_LETTER_FN = re.compile(r"\\(sin|cos|tan) \\(theta|alpha)")
_INNER_FRAC = re.compile(r"\\frac\{([^{}]*)\}\{([^{}]*)\}")


def _letters_value(latex: str, theta: float, alpha: float) -> float:
    """A printed expression in θ and α, evaluated: the LaTeX read into SymPy."""
    from sympy.parsing.sympy_parser import (
        implicit_multiplication_application,
        parse_expr,
        standard_transformations,
    )

    s = latex.replace(r"\left(", "(").replace(r"\right)", ")")
    while _INNER_FRAC.search(s):
        s = _INNER_FRAC.sub(r"((\1)/(\2))", s)
    s = _LETTER_FN.sub(lambda m: f" {m[1]}({m[2]}) ", s)
    expr = parse_expr(
        s,
        transformations=standard_transformations
        + (implicit_multiplication_application,),
    )
    t, a = sympy.symbols("theta alpha")
    return float(expr.subs({t: math.radians(theta), a: math.radians(alpha)}))


@in_scope_of(flagpole_sine_rule_show)
def flagpole_sine_rule_show_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a vertical flagpole AB = h over a horizontal triangle BCD, with
    θ at A (∠BAC) or at C (the elevation ∠ACB), ∠BCD = θ and ∠BDC = α; show BC
    and then DC in letters. The tutee uses the right triangle ABC, then the sine
    rule in BCD. In scope when h is a whole number from 2 and both printed
    statements hold for a spread of θ and α (the triangle BCD's angles from where θ
    sits, the printed LaTeX evaluated) — independently of the generator."""
    p = instance.params
    h = p["h"]
    reasons = []
    if not (isinstance(h, int) and h >= 2):
        reasons.append(f"h = {h} is not a whole number from 2")
    where = {r"B\hat{A}C": "top", r"A\hat{C}B": "elevation"}.get(p["theta_at_latex"])
    if where is None:
        return reasons + [f"θ is at {p['theta_at_latex']}"]
    for theta, alpha in ((20, 35), (35, 80), (50, 60), (70, 25)):
        t = math.radians(theta)
        bc = h * math.tan(t) if where == "top" else h / math.tan(t)
        b = math.radians(180 - theta - alpha)
        dc = bc * math.sin(b) / math.sin(math.radians(alpha))
        for name, want in (("bc", bc), ("dc", dc)):
            got = _letters_value(p[f"{name}_latex"], theta, alpha)
            if not math.isclose(got, want, rel_tol=1e-9):
                reasons.append(f"{name.upper()} at θ={theta}, α={alpha} is {got}")
    return reasons


@in_scope_of(cyclic_quad_equal_chords)
def cyclic_quad_equal_chords_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: five points on a circle at drawn positions, two angles given as
    whole degrees, and ED = DC given in the second part. The tutee chases three
    angles off the figure. In scope when the figure is the geometry the text states:
    the five points go round the circle in the order B, C, D, E, A with room between
    neighbours, the given angles are the drawn ones, and ED = DC on the drawing —
    checked from the positions alone, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    b, c = p["b"], p["c"]
    if not (isinstance(b, int) and isinstance(c, int)):
        reasons.append(f"the givens {b!r}, {c!r} are not whole degrees")
        return reasons
    pos = p["pos"]
    order = "BCDEA"
    # anticlockwise gaps between neighbours, in degrees
    gaps = [(pos[order[(i + 1) % 5]] - pos[order[i]]) % 360 for i in range(5)]
    if not math.isclose(sum(gaps), 360):
        reasons.append(f"the points are not in the order {order} round the circle")
    if min(gaps) < 30:
        reasons.append(f"two neighbouring points are {min(gaps):g}° of arc apart")
    pt = {
        k: (math.cos(math.radians(v)), math.sin(math.radians(v)))
        for k, v in pos.items()
    }

    def angle(v: str, x: str, y: str) -> float:
        (vx, vy), (ax, ay), (bx, by) = pt[v], pt[x], pt[y]
        t = math.atan2(ay - vy, ax - vx) - math.atan2(by - vy, bx - vx)
        return abs(math.degrees(math.atan2(math.sin(t), math.cos(t))))

    if not math.isclose(angle("B", "E", "D"), b, abs_tol=1e-6):
        reasons.append(f"the drawn angle EBD is {angle('B', 'E', 'D'):.3f}°, not {b}°")
    if not math.isclose(angle("C", "B", "D"), c, abs_tol=1e-6):
        reasons.append(f"the drawn angle BCD is {angle('C', 'B', 'D'):.3f}°, not {c}°")
    if not math.isclose(math.dist(pt["E"], pt["D"]), math.dist(pt["D"], pt["C"])):
        reasons.append("ED and DC are not equal on the drawing")
    return reasons


@in_scope_of(semicircle_perp_chord)
def semicircle_perp_chord_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a diameter, a chord perpendicular to it, R the midpoint of the
    chord BS, and one angle given as a letter. The tutee writes three angles in
    terms of the letter. In scope when the figure is the geometry the text states
    and the answers are the drawn angles: BD is a diameter, AS ⟂ BD meeting it
    between O and D, every numbered angle has room for its numeral, and each answer,
    at the drawn size of the given, is the drawn angle it names — checked from the
    positions alone, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    pos = p["pos"]
    pt = {
        k: (math.cos(math.radians(v)), math.sin(math.radians(v)))
        for k, v in pos.items()
    }
    pt["O"] = (0.0, 0.0)
    (ax, ay), (bx, by), (dx, dy), (sx, sy) = pt["A"], pt["B"], pt["D"], pt["S"]
    if not math.isclose(math.dist(pt["B"], pt["D"]), 2.0):
        reasons.append("BD is not a diameter")
        return reasons
    if not math.isclose((sx - ax) * (dx - bx) + (sy - ay) * (dy - by), 0, abs_tol=1e-9):
        reasons.append("AS is not perpendicular to BD")
        return reasons
    # K, where AS crosses BD: the projection of A onto the diameter
    t = ax * dx + ay * dy  # along O → D, in radii
    if not 0 < t < 1:
        reasons.append(f"AS crosses BD at {t:.3f} radii from O, not between O and D")
        return reasons
    pt["K"] = (t * dx, t * dy)
    pt["R"] = ((bx + sx) / 2, (by + sy) / 2)

    def angle(v: str, x: str, y: str) -> float:
        (vx, vy), (px, py), (qx, qy) = pt[v], pt[x], pt[y]
        u = math.atan2(py - vy, px - vx) - math.atan2(qy - vy, qx - vx)
        return abs(math.degrees(math.atan2(math.sin(u), math.cos(u))))

    numbered = [
        angle("A", "B", "S"),
        angle("A", "S", "D"),
        angle("B", "A", "D"),
        angle("B", "D", "S"),
        angle("O", "B", "R"),
        angle("O", "R", "S"),
        angle("O", "K", "S"),
        angle("S", "K", "O"),
        angle("S", "O", "B"),
    ]
    if min(numbered) < 18:
        reasons.append(f"a numbered angle is {min(numbered):.1f}°, too narrow to read")
    b1, d = angle("B", "A", "D"), angle("D", "A", "B")
    given, first = (b1, d) if p["mode"] == "b1" else (d, b1)
    drawn = {
        "answer_semicircle": first,
        "answer_same_segment": angle("B", "D", "S"),
        "answer_isosceles": angle("S", "K", "O"),
    }
    x = sympy.Symbol(p["letter"])
    for key, want in drawn.items():
        expr = sympy.sympify(p[key])
        if expr.free_symbols - {x}:
            reasons.append(f"{key} {expr} is not in terms of {x}")
            continue
        got = float(expr.subs(x, given))
        if not math.isclose(got, want, abs_tol=1e-6):
            reasons.append(
                f"{key} {expr} is {got:.3f}° on the drawing, not {want:.3f}°"
            )
    return reasons


@in_scope_of(diameter_tangent_angles)
def diameter_tangent_angles_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a circle with centre O, the diameter PF, the tangent at F, M on it
    with MO cutting the circle at L, the chord PL, and P̂ in whole degrees. The
    tutee finds Ô₂ = LÔF and M̂ with reasons. In scope when the figure is the
    geometry the text states and the answers are the drawn angles: PF is a
    diameter, OL produced meets the tangent at F on L's side with L between M and
    O, M is on the page (within 2,5 radii of O) and clear of L (0,3 radii), and P̂,
    Ô₂ and M̂ as drawn are the given and the two answers — checked from the
    positions alone, rebuilding M by intersection, independently of the
    generator."""
    p = instance.params
    reasons: list[str] = []
    theta = p["theta"]
    if not isinstance(theta, int):
        reasons.append(f"the given {theta!r} is not a whole number of degrees")
        return reasons
    pt = {
        k: (math.cos(math.radians(v)), math.sin(math.radians(v)))
        for k, v in p["pos"].items()
    }
    pt["O"] = (0.0, 0.0)
    (fx, fy), (lx, ly) = pt["F"], pt["L"]
    if not math.isclose(math.dist(pt["P"], pt["F"]), 2.0):
        reasons.append("PF is not a diameter")
        return reasons
    # M = t·L on the line OL, with (M − F)·F = 0 (the tangent at F is ⟂ OF)
    along = lx * fx + ly * fy
    if along <= 1e-9:
        reasons.append("OL produced never meets the tangent at F on L's side")
        return reasons
    t = 1.0 / along  # OM in radii (F is a unit vector)
    pt["M"] = (t * lx, t * ly)
    if t > 2.5:
        reasons.append(f"M is {t:.2f} radii from O, off the page")
    if t - 1 < 0.3:
        reasons.append(f"M is {t - 1:.2f} radii from L, too close for the letters")

    def angle(v: str, x: str, y: str) -> float:
        (vx, vy), (ax, ay), (bx, by) = pt[v], pt[x], pt[y]
        u = math.atan2(ay - vy, ax - vx) - math.atan2(by - vy, bx - vx)
        return abs(math.degrees(math.atan2(math.sin(u), math.cos(u))))

    drawn = {
        "theta": angle("P", "L", "F"),
        "answer_central": angle("O", "L", "F"),
        "answer_tangent": angle("M", "O", "F"),
    }
    for key, want in drawn.items():
        got = float(p[key])
        if not math.isclose(got, want, abs_tol=1e-6):
            reasons.append(f"{key} is {got:g}° but the drawing has {want:.3f}°")
    if not math.isclose(angle("F", "M", "O"), 90, abs_tol=1e-6):
        reasons.append("MF is not the tangent at F")
    return reasons


@in_scope_of(touching_circles_similar)
def touching_circles_similar_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: two circles touching internally at A, chords AB and AC of the
    larger cutting the smaller at D and E, the tangents at A and at C meeting at G,
    DE produced meeting GC at H, AD : AB = m : n and one of AE, EC. The tutee proves
    two similarities and finds the other length. In scope when the figure is the
    geometry the text states and the length is the drawn one: H falls on GC
    strictly between C and G (with room for its label beside each) and beyond E,
    every numbered angle has room for its numeral, and the printed length times the
    drawn ratio AE : EC is the answer — checked from B's and C's positions alone,
    rebuilding D, E, G and H by intersection, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    m, n = p["m"], p["n"]
    if not (isinstance(m, int) and isinstance(n, int) and 0 < m < n):
        reasons.append(f"AD : AB = {m!r} : {n!r} is not a whole-number ratio below 1")
        return reasons
    # the larger is the unit circle with A at its foot; the smaller, radius m/n,
    # sits on the same diameter so that the two touch at A
    o2 = (0.0, -1.0 + m / n)
    pt = {"O": (0.0, 0.0), "A": (0.0, -1.0)}
    for role, deg in (("B", p["tb"]), ("C", p["tc"])):
        pt[role] = (math.cos(math.radians(deg)), math.sin(math.radians(deg)))

    def second_cut(far: str) -> tuple[float, float]:
        # A + s (far − A) on the smaller circle: s = 0 is A, the other root the cut
        (ax, ay), (fx, fy) = pt["A"], pt[far]
        ux, uy = fx - ax, fy - ay
        s = -2 * (ux * (ax - o2[0]) + uy * (ay - o2[1])) / (ux * ux + uy * uy)
        return (ax + s * ux, ay + s * uy)

    pt["D"], pt["E"] = second_cut("B"), second_cut("C")

    def meet(p1, d1, p2, d2) -> tuple[float, float] | None:
        det = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(det) < 1e-9:
            return None
        t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / det
        return (p1[0] + t * d1[0], p1[1] + t * d1[1])

    (cx, cy), (dx, dy), (ex, ey) = pt["C"], pt["D"], pt["E"]
    g = meet(pt["A"], (1.0, 0.0), pt["C"], (-cy, cx))  # the two tangents
    if g is None:
        reasons.append("the tangent at C is parallel to the tangent at A")
        return reasons
    h = meet(pt["D"], (ex - dx, ey - dy), pt["C"], (g[0] - cx, g[1] - cy))
    if h is None:
        reasons.append("DE is parallel to the tangent at C")
        return reasons
    pt["G"], pt["H"], pt["F"] = g, h, (-0.9, -1.0)
    along_cg = ((h[0] - cx) * (g[0] - cx) + (h[1] - cy) * (g[1] - cy)) / math.dist(
        pt["C"], g
    ) ** 2
    if not 0 < along_cg < 1:
        reasons.append("H is not between C and G")
    elif (near := min(math.dist(h, pt["C"]), math.dist(h, g))) < 0.2:
        reasons.append(f"H is {near:.2f} radii from C or G: their labels collide")
    if (h[0] - ex) * (ex - dx) + (h[1] - ey) * (ey - dy) <= 0:
        reasons.append("H is not on DE produced beyond E")

    def angle(v: str, x: str, y: str) -> float:
        (vx, vy), (px, py), (qx, qy) = pt[v], pt[x], pt[y]
        u = math.atan2(py - vy, px - vx) - math.atan2(qy - vy, qx - vx)
        return abs(math.degrees(math.atan2(math.sin(u), math.cos(u))))

    numbered = [
        angle("A", "F", "D"),
        angle("A", "D", "E"),
        angle("A", "E", "G"),
        angle("C", "B", "A"),
        angle("C", "A", "H"),
        angle("D", "A", "E"),
        angle("D", "B", "E"),
        angle("E", "A", "D"),
        angle("E", "D", "C"),
        angle("E", "C", "H"),
        angle("E", "H", "A"),
        angle("H", "E", "C"),
        angle("H", "E", "G"),
    ]
    if min(numbered) < 15:
        reasons.append(f"a numbered angle is {min(numbered):.1f}°, too narrow to read")
    ae, ec = math.dist(pt["A"], pt["E"]), math.dist(pt["E"], pt["C"])
    if p["given"] == "ae":
        shown, want = p["ae"], p["ae"] * ec / ae
    else:
        shown, want = p["ec"], p["ec"] * ae / ec
    got = float(p["answer_length"])
    if not math.isclose(got, want, abs_tol=1e-9):
        reasons.append(
            f"answer_length {got:g} is not {shown} scaled by the drawn AE : EC "
            f"({want:.4f})"
        )
    elif not got == int(got) > 0:
        reasons.append(f"answer_length {got:g} is not a positive whole number")
    return reasons


@in_scope_of(regression_outlier)
def regression_outlier_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a table of n (x; y) pairs, sometimes with its scatter plot. The
    tutee finds the regression line, predicts at x_pred, counts the y past ȳ ± σ and
    says whether there is an outlier. In scope when every answer is the one the
    table gives and "is there an outlier?" has a clear answer: either every point
    lies within 12 of the line through the other points, or exactly the named one
    lies 25 or more from the line through the rest while those are within 12 of
    each other's. No y may sit within 0.05 of the count's boundary, and the
    prediction is inside the data's range — all refitted here in floats from the
    table, independently of the generator."""
    p = instance.params
    xs, ys = p["xs"], p["ys"]
    reasons: list[str] = []
    if len(set(xs)) != len(xs) or len(xs) < 3:
        return [f"x values {xs} are not at least three distinct values"]
    if min(ys) < 1:
        reasons.append(f"a time of {min(ys)} minutes")

    def line(us, vs):
        n = len(us)
        ub, vb = sum(us) / n, sum(vs) / n
        b = sum((u - ub) * (v - vb) for u, v in zip(us, vs)) / sum(
            (u - ub) ** 2 for u in us
        )
        return vb - b * ub, b

    def off(i, us, vs):
        a, b = line(us[:i] + us[i + 1 :], vs[:i] + vs[i + 1 :])
        return abs(vs[i] - (a + b * us[i]))

    a, b = line(xs, ys)
    for key, want in (("gradient", b), ("intercept", a)):
        if not math.isclose(float(p[key]), want, abs_tol=1e-9):
            reasons.append(f"{key} {float(p[key]):.4f} is not the table's {want:.4f}")
    xp = p["x_pred"]
    if not min(xs) < xp < max(xs) or xp in xs:
        reasons.append(f"x_pred {xp} is not inside the data's range between its x")
    if not math.isclose(float(p["prediction"]), a + b * xp, abs_tol=1e-9):
        reasons.append("the prediction is not the line's value at x_pred")

    n = len(ys)
    mean = sum(ys) / n
    sd = math.sqrt(sum((y - mean) ** 2 for y in ys) / n)
    if not math.isclose(float(p["mean_y"]), mean, abs_tol=1e-9):
        reasons.append(f"mean_y is not {mean:.4f}")
    if abs(p["sd_y"] - sd) > 5e-5:
        reasons.append(f"sd_y {p['sd_y']} is not σ = {sd:.4f}")
    if any(abs(y - e) < 0.05 for y in ys for e in (mean + sd, mean - sd)):
        reasons.append("a y lies on the count's boundary ȳ ± σ, to 2 dp")
    k = {
        "above": sum(y > mean + sd for y in ys),
        "below": sum(y < mean - sd for y in ys),
        "within": sum(mean - sd <= y <= mean + sd for y in ys),
    }[p["direction"]]
    if p["count"] != k:
        reasons.append(f"count {p['count']} is not {k} ({p['direction']})")

    named = p["outlier"]
    if named is None:
        worst = max(off(i, xs, ys) for i in range(n))
        if worst > 12:
            reasons.append(f"no outlier is named, but a point is {worst:.1f} off")
        return reasons
    pairs = list(zip(xs, ys))
    if tuple(named) not in pairs:
        return reasons + [f"the outlier {named} is not in the table"]
    i = pairs.index(tuple(named))
    if off(i, xs, ys) < 25:
        reasons.append(f"the outlier {named} is only {off(i, xs, ys):.1f} off")
    rx, ry = xs[:i] + xs[i + 1 :], ys[:i] + ys[i + 1 :]
    worst = max(off(j, rx, ry) for j in range(n - 1))
    if worst > 12:
        reasons.append(f"without the outlier, a point is still {worst:.1f} off")
    return reasons


@in_scope_of(circle_tangents_apex)
def circle_tangents_apex_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: E(p; y_E), the circle's lowest point on the vertical through its
    centre M(p; q), with AD = (q − k), and a translation along the x-axis. The
    tutee reads p, shows q by Pythagoras, writes the circle, finds the moved
    circle's gap to the y-axis, A and B, the tangent at B, C where the tangents
    meet and AĈB. In scope when exactly one root of the show-that's quadratic
    makes a real figure (q, AD and the radius positive), E is below the axis, the
    moved circle clears the y-axis, and every stored answer agrees with a refit —
    the angle by the kite MACB, 2·tan⁻¹(q/AD) — checked independently of the
    generator."""
    p = instance.params
    reasons: list[str] = []
    px, e = p["E"]
    k, shift = p["k"], p["shift"]
    if e >= 0:
        reasons.append("E is not below the x-axis")
        return reasons
    # (q − e)² = (q − k)² + q²  ⇔  q² + 2(e − k)q + (k² − e²) = 0
    b, c = 2 * (e - k), k * k - e * e
    disc = b * b - 4 * c
    if disc < 0:
        reasons.append("the show-that's quadratic has no real root")
        return reasons
    roots = {(-b + sign * math.sqrt(disc)) / 2 for sign in (1, -1)}
    fits = [q for q in roots if q > 0 and q - k > 0 and q - e > 0]
    if len(fits) != 1:
        reasons.append(f"{len(fits)} roots of the show-that make a real figure")
        return reasons
    q = fits[0]
    r, a = q - e, q - k
    xs, ys = sympy.symbols("x y")
    if sympy.expand(
        sympy.sympify(p["circle"]) - ((xs - px) ** 2 + (ys - q) ** 2 - r * r)
    ).free_symbols:
        reasons.append("the circle's equation is not the one through E about M")
    gap = abs(px + shift) - r
    if gap <= 0:
        reasons.append("the translated circle still meets the y-axis")
    m_bc = a / q
    tangent = sympy.sympify(p["tangent"])
    if (
        abs(float(tangent.diff(xs)) - m_bc) > 1e-9
        or abs(float(tangent.subs(xs, px + a))) > 1e-9
    ):
        reasons.append("the tangent is not the line through B perpendicular to MB")
    checks = {
        "p": (p["p"], px),
        "q": (p["q"], q),
        "gap": (p["gap"], gap),
        "A_x": (p["A_x"], px - a),
        "B_x": (p["B_x"], px + a),
        "m_MB": (p["m_MB"], -q / a),
        "m_BC": (p["m_BC"], m_bc),
        "C_x": (p["C_x"], px),
        "C_y": (p["C_y"], -a * a / q),
        "angle_C": (p["angle_C"], 2 * math.degrees(math.atan(q / a))),
    }
    for key, (got, want) in checks.items():
        tol = 0.02 if key == "angle_C" else 1e-9
        if abs(float(got) - want) > tol:
            reasons.append(f"{key} disagrees with the figure")
    return reasons


@in_scope_of(circle_perpendicular_tangents)
def circle_perpendicular_tangents_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the centre M, P on the circle, R(d; y_R) with the sign of d, and
    the diameter PL. The tutee doubles M − P for L, takes the tangent at P ⊥ MP,
    shows the equation from r² = MP², solves y = y_R in it for d, subtracts the
    inclinations of LP and LR for L̂, and shows the tangents at P and R are
    perpendicular. In scope when R is on the circle, MR ⊥ MP (else PT ⊥ RT is
    false), y = y_R meets the circle at one x of each sign (so the sign picks d),
    MP, LP and LR are neither upright nor level, L is off the x-axis, and the
    x-intercepts of LP and LR lie within 3r of M (the diagram)."""
    p = instance.params
    (a, b), (px, py) = (p["a"], p["b"]), (p["P_x"], p["P_y"])
    d, ry = p["d_shown"], p["R_y"]
    reasons: list[str] = []
    r_sq = (px - a) ** 2 + (py - b) ** 2
    if (d - a) ** 2 + (ry - b) ** 2 != r_sq:
        reasons.append(f"R({d}; {ry}) is not on the circle")
    if (px - a) * (d - a) + (py - b) * (ry - b) != 0:
        reasons.append("MR is not perpendicular to MP: the tangents are not")
    gap = r_sq - (ry - b) ** 2
    root = math.isqrt(gap) if gap >= 0 else -1
    if root * root != gap or not (a - root) * (a + root) < 0:
        reasons.append(f"y = {ry} does not meet the circle once each side of x = 0")
    if (d > 0) != (d == a + root):
        reasons.append("the printed sign of d does not pick R")
    lx, ly = 2 * a - px, 2 * b - py
    for name, (qx, qy) in (("P", (px, py)), ("R", (d, ry))):
        if qx == lx or qy == ly:
            reasons.append(f"L{name} is upright or level")
            continue
        grad = sympy.Rational(qy - ly, qx - lx)
        x0 = lx - ly / grad
        if (x0 - a) ** 2 + b**2 > 9 * r_sq:
            reasons.append(f"L{name} cuts the x-axis more than 3r from M")
    if px == a or py == b:
        reasons.append("MP is upright or level: no tangent gradient")
    if ly == 0:
        reasons.append("L is on the x-axis")
    return reasons


@in_scope_of(circle_common_tangent)
def circle_common_tangent_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the small circle x² + y² = r² about O, D(p; y_D) on it with its
    quadrant, E the midpoint of DF, and the large circle's centre G(t; 0). The
    tutee picks p by the quadrant, doubles E − D for F, takes DF through D and E,
    finds t where the perpendicular to DF at F meets the x-axis, writes the large
    circle from GF², and slides the small circle to touch it inside. In scope
    when D is on the small circle off both axes, DF is the tangent at D (⊥ OD),
    neither upright nor level, t is a whole number, DF passes between O and G,
    the large radius is more than the small one (else no inside touching) and at
    most five times it (the diagram) — checked independently of the generator."""
    p = instance.params
    n, (dx, dy), (ex, ey) = p["small_r_sq"], (p["p"], p["D_y"]), (p["E_x"], p["E_y"])
    reasons: list[str] = []
    if dx * dx + dy * dy != n:
        reasons.append(f"D({dx}; {dy}) is not on x² + y² = {n}")
    if dx == 0 or dy == 0:
        reasons.append("D is on an axis: no quadrant picks p")
    fx, fy = 2 * ex - dx, 2 * ey - dy
    if (fx - dx) * dx + (fy - dy) * dy != 0:
        reasons.append("DF is not perpendicular to OD: not the tangent at D")
    if fx == dx or fy == dy:
        reasons.append("DF is upright or level")
        return reasons
    m = sympy.Rational(fy - dy, fx - dx)
    t = fx + fy * m  # (0 − y_F)/(t − x_F) = −1/m
    if not t.is_integer:
        reasons.append(f"t = {t} is not a whole number")

    def side(x, y):  # which side of DF a point is on
        return (y - dy) - m * (x - dx)

    if side(0, 0) * side(t, 0) >= 0:
        reasons.append("DF does not pass between O and G")
    big = (fx - t) ** 2 + fy**2
    if not n < big <= 25 * n:
        reasons.append(f"R² = {big} is not between r² = {n} and 25r²")
    return reasons


@in_scope_of(arithmetic_series)
def arithmetic_series_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: an arithmetic series (its first three terms, or a and d in
    words), a term count k, a value v and an extension to N terms with S_N. The
    tutee finds Tₖ, Sₖ, which term is v and the added terms' sum. In scope when
    the series really is arithmetic and not constant, v is a later-than-first
    term that is not Tₖ, N > k, and the printed S_N is the sum of the first N
    terms — checked by adding terms one at a time, not by the formula."""
    p = instance.params
    a, d = p["a"], p["d_drawn"]
    reasons = []
    if d == 0:
        reasons.append("d = 0: a constant series")
        return reasons
    k, v, big_n = p["k"], p["value"], p["N"]
    if k < 2:
        reasons.append(f"k = {k}: no series to sum")
    gap = v - a
    if gap % d != 0 or gap // d < 0:
        reasons.append(f"{v} is not a term of the series")
    elif gap // d + 1 == k:
        reasons.append(f"{v} is T_{k}: the which-term part repeats the term part")
    if big_n <= k:
        reasons.append(f"N = {big_n} adds no terms to the {k}")
    total, term = 0, a
    for _ in range(big_n):
        total += term
        term += d
    if total != p["S_N"]:
        reasons.append(
            f"S_N = {p['S_N']} printed, but the {big_n} terms sum to {total}"
        )
    return reasons


@in_scope_of(quad_pattern_from_differences)
def quad_pattern_from_differences_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a quadratic pattern's first three first differences, a far
    term T_K and a term Tₘ. The tutee finds T_{K−1} and the general term. In
    scope when the first differences really grow by a constant non-zero amount
    (so the pattern is quadratic), the term the second part prints is not the
    first part's answer, and the printed T_K and Tₘ belong to one pattern —
    checked by walking the first differences out from Tₘ one term at a time, not
    by the formula."""
    p = instance.params
    f1, s = p["f1"], p["s_drawn"]
    big_k, m = p["K"], p["m"]
    reasons = []
    if s == 0:
        reasons.append("the first differences are constant: the pattern is linear")
        return reasons
    if big_k < 2 or m < 1:
        reasons.append(f"K = {big_k}, m = {m}: no such terms")
        return reasons
    if m in (big_k, big_k - 1):
        reasons.append(f"T_{m} is printed, but the first part asks for T_{big_k - 1}")

    def diff(j):  # T_{j+1} − T_j, the jth first difference
        out = f1
        for _ in range(j - 1):
            out += s
        return out

    t = p["T_m"]
    for j in range(m - 1, 0, -1):
        t -= diff(j)
    for j in range(1, big_k):
        t += diff(j)
    if t != p["T_K"]:
        reasons.append(
            f"T_{big_k} = {p['T_K']} printed, but walking from T_{m} gives {t}"
        )
    return reasons


@in_scope_of(quad_pattern_show)
def quad_pattern_show_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: T₁, T₂ − T₁ and T₃ − T₂ of a quadratic pattern, then three
    claims: Tₚ = v, Tₙ = an² + bn + c, and that the pattern is increasing (or
    decreasing) for all n ∈ ℕ. In scope when the pattern really is quadratic, Tₚ is
    past what the stem prints, both printed results agree with the terms walked out
    one difference at a time, and the monotone claim is true and shown by the
    memo's method: the terms move one way, and Tₙ′ already has that sign at n = 1."""
    p = instance.params
    t1, f1, s, k = p["t1"], p["f1"], p["s_drawn"], p["p"]
    if s == 0:
        return ["the first differences are constant: the pattern is linear"]
    reasons = []
    if k < 4:
        reasons.append(f"T_{k} is printed or one step from it: nothing to show")
    terms, diff = [t1], f1
    for _ in range(max(k, 30)):
        terms.append(terms[-1] + diff)
        diff += s
    if terms[k - 1] != p["claimed_T_p"]:
        reasons.append(
            f"T_{k} = {p['claimed_T_p']} printed, but the terms give {terms[k - 1]}"
        )
    n = sympy.Symbol("n")
    general = p["claimed_general"]
    off = [i for i in range(1, 31) if general.subs(n, i) != terms[i - 1]]
    if off:
        reasons.append(f"the printed T_n misses the pattern at n = {off[0]}")
    steps = {(b > a) - (b < a) for a, b in zip(terms, terms[1:])}
    if len(steps) != 1 or 0 in steps:
        reasons.append("the pattern is not monotone for all n")
    slope_at_1 = sympy.diff(general, n).subs(n, 1)
    if slope_at_1 * s <= 0:
        reasons.append(
            f"T_n' at n = 1 is {slope_at_1}: the memo's derivative argument fails"
        )
    return reasons


@in_scope_of(shrinking_circles)
def shrinking_circles_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: circle 1's radius R, each later circle through the last one's
    centre and touching it internally; asked circle k's radius, the total area of
    the first N circles and which circle has diameter D. In scope when circle k is
    past the one halving read off the stem, N needs the sum formula, and D is some
    circle's diameter, worked out by halving from R — and not circle k's, which
    the radius part would already have found."""
    p = instance.params
    big_r, k, n_circles, d = p["R"], p["k"], p["N"], sympy.Rational(p["D"])
    reasons = []
    if big_r <= 0:
        reasons.append(f"radius {big_r} is not positive")
        return reasons
    if k < 3:
        reasons.append(f"circle {k}'s radius is read off the stem")
    if n_circles < 3:
        reasons.append(f"{n_circles} areas add by hand: no series needed")
    diameter, circle = sympy.Rational(2 * big_r), 1
    while diameter > d:
        diameter /= 2
        circle += 1
    if diameter != d:
        reasons.append(f"no circle has diameter {d}")
    elif circle == k:
        reasons.append(f"diameter {d} is circle {k}'s, found in the radius part")
    elif circle < 3:
        reasons.append(f"diameter {d} is circle {circle}'s, read off the stem")
    return reasons


@in_scope_of(geo_sigma_upper_limit)
def geo_sigma_upper_limit_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: three terms of a geometric series, then Σ_{p=1}^{k} c·baseᵖ = S.
    The tutee writes Tₙ, then sums the Σ's series and finds k. In scope when the
    terms have a whole ratio of at least 2, the Σ adds the same series (c·base is
    the first term, base the ratio), exactly one whole k ≥ 6 gives S, and S fits a
    ten-digit display — checked independently of the generator, by adding the
    Σ's terms one at a time."""
    p = instance.params
    reasons: list[str] = []
    t1, t2, t3 = (sympy.Rational(p[k]) for k in ("t1", "t2", "t3"))
    if t1 == 0 or t2 * t2 != t1 * t3:
        return [f"{t1}; {t2}; {t3} is not geometric"]
    ratio = t2 / t1
    if not (ratio.is_integer and ratio >= 2):
        reasons.append(f"ratio {ratio} is not a whole number of at least 2")
    c, base, total = sympy.Rational(p["c"]), sympy.Rational(p["base"]), p["S"]
    if c * base != t1 or base != ratio:
        reasons.append(f"the sum of {c}({base})^p is not the series {t1}; {t2}; …")
    if not 0 < total <= 10**10 - 1:
        reasons.append(f"S = {total} does not fit a ten-digit display")
        return reasons
    running, k = sympy.Integer(0), 0
    while running < total and k < 200:
        k += 1
        running += c * base**k
    if running != total:
        reasons.append(f"no whole k makes the sum {total}")
    elif k < 6:
        reasons.append(f"k = {k} terms can be added by hand")
    return reasons


@in_scope_of(linked_series_first_term)
def linked_series_first_term_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a geometric ratio r, an arithmetic difference d, a number of
    terms N and a gap, with S_N = S∞ + gap for a shared first term a. The tutee
    writes both sums in a and solves. In scope when the geometric series has a sum
    to infinity, the arithmetic sequence moves, N is too many terms to add by
    hand, and one whole a ≠ 0 fits — checked independently of the generator, by
    adding the arithmetic terms one at a time."""
    p = instance.params
    reasons: list[str] = []
    r, d, big_n, gap = sympy.Rational(p["r"]), p["d"], p["N"], p["gap"]
    if not 0 < abs(r) < 1:
        reasons.append(f"r = {r} has no sum to infinity")
    if d == 0:
        reasons.append("d = 0: the arithmetic sequence is constant")
    if big_n < 10:
        reasons.append(f"N = {big_n} terms can be added by hand")
    if reasons:
        return reasons
    # S_N = N·a + (sum of (i − 1)d), S∞ = a/(1 − r)
    rest = sum((i - 1) * d for i in range(1, big_n + 1))
    coefficient = big_n - 1 / (1 - r)
    if coefficient == 0:
        return ["the a terms cancel: a is not fixed"]
    a = (gap - rest) / coefficient
    if not a.is_integer:
        reasons.append(f"a = {a} is not a whole number")
    elif a == 0:
        reasons.append("a = 0: the geometric sequence is all zeros")
    return reasons


@in_scope_of(geo_series_in_t)
def geo_series_in_t_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: (t + u₁) + (t + u₂) + (t + u₃) + … as an infinite geometric series,
    a value of t to show, and n. The tutee shows t, finds r and Tₙ as a single
    power b^x, then S∞. In scope when exactly one t makes the terms geometric and
    it is the printed one, the ratio has a sum to infinity, the first three terms
    are whole, and Tₙ is positive (else no b^x with b > 0 writes it) — checked
    independently of the generator, by multiplying out Tₙ term by term."""
    p = instance.params
    t = sympy.Symbol("t")
    u1, u2, u3 = p["u"]
    roots = sympy.solve(sympy.Eq((t + u2) ** 2, (t + u1) * (t + u3)), t)
    if roots != [p["t"]]:
        return [f"t = {roots} make the terms geometric, not only {p['t']}"]
    first, second = p["t"] + u1, p["t"] + u2
    if first == 0:
        return ["the first term is 0: no ratio"]
    r = sympy.Rational(second, first)
    reasons: list[str] = []
    if not 0 < abs(r) < 1:
        reasons.append(f"r = {r} has no sum to infinity")
    term = sympy.Integer(first)
    for _ in range(p["n"] - 1):
        term *= r
    if term <= 0:
        reasons.append(f"T_{p['n']} = {term} is not b^x for any b > 0")
    for key, want in (("r", r), ("term", term), ("s_inf", first / (1 - r))):
        if p[key] != want:
            reasons.append(f"stored {key} = {p[key]} ≠ {want}")
    return reasons


@in_scope_of(arith_sigma_lower_limit)
def arith_sigma_lower_limit_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: Σ_{p=k}^{N} (αp + β) = S, and two term numbers i < j. The tutee
    writes T_j − T_i, then n, the last term and k from Sₙ. In scope when exactly
    one whole lower limit gives S (the quadratic's other root is not whole) and
    the series from it has a j-th term — checked independently of the generator,
    by adding terms down from N one at a time."""
    p = instance.params
    alpha, beta, upper, total = p["alpha"], p["beta"], p["upper"], p["S"]
    hits, running = [], 0
    for low in range(upper, upper - 5000, -1):
        running += alpha * low + beta
        if running == total:
            hits.append(low)
    if len(hits) != 1:
        return [f"lower limits {hits} give {total}, not one"]
    (k,) = hits
    terms = [alpha * q + beta for q in range(k, upper + 1)]
    reasons: list[str] = []
    if p["j"] > len(terms):
        reasons.append(f"the series has {len(terms)} terms, no T_{p['j']}")
    else:
        diff = terms[p["j"] - 1] - terms[p["i"] - 1]
        if p["diff"] != diff:
            reasons.append(f"stored diff = {p['diff']} ≠ {diff}")
    if p["k"] != k:
        reasons.append(f"stored k = {p['k']} ≠ {k}")
    if p["last"] != terms[-1]:
        reasons.append(f"stored last = {p['last']} ≠ {terms[-1]}")
    return reasons


@in_scope_of(quad_pattern_context_max)
def quad_pattern_context_max_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the first three values of a quantity said to form a quadratic
    pattern, a step p, and Tₙ to show. The tutee carries the differences on to p,
    shows Tₙ, finds the maximum and when the i-th value comes round again. In
    scope when the three values fit the printed Tₙ, the pattern has a maximum
    (a < 0) reached at a whole step after the table, the first value is positive
    (a depth or a count), p lies past the table and the i-th value recurs —
    checked independently of the generator, by listing the terms."""
    p = instance.params
    a, b, c = p["a"], p["b"], p["c"]
    terms = [a * n * n + b * n + c for n in range(1, 400)]
    if terms[:3] != list(p["terms"]):
        return [f"T_n does not give the printed {p['terms']}"]
    reasons: list[str] = []
    if a >= 0:
        return [f"a = {a}: the pattern has no maximum"]
    top = max(terms)
    at = [n for n, t in enumerate(terms, start=1) if t == top]
    if len(at) != 1:
        reasons.append(f"the maximum {top} is reached at steps {at}, not one")
    elif at[0] <= 3:
        reasons.append(f"the maximum is at step {at[0]}, within the table")
    if terms[0] <= 0:
        reasons.append(f"the first value {terms[0]} is not positive")
    if p["p"] <= 3:
        reasons.append(f"step {p['p']} is printed in the table")
    value = terms[p["i"] - 1]
    later = [n for n, t in enumerate(terms, start=1) if t == value and n > p["i"]]
    if len(later) != 1:
        reasons.append(f"the value {value} comes round {len(later)} more times")
    want = {"next": terms[p["p"] - 1], "n_max": at[0], "max": top}
    if later:
        want["again"] = later[0]
    for key, w in want.items():
        if p[key] != w:
            reasons.append(f"stored {key} = {p[key]} ≠ {w}")
    return reasons


@in_scope_of(cubic_inflection_tangent)
def cubic_inflection_tangent_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f expanded and as a(x − r)²(x − s). The tutee finds the turning
    points from f′ = 0, the k between their heights, the tangent at f″ = 0 and its
    inclination. In scope when the two forms agree, f′ has two distinct whole
    roots (so two turning points and a nonempty k range), the point of inflection
    is whole, and the tangent there is not flat (else it has no angle to find)."""
    p = instance.params
    x = sympy.Symbol("x")
    f = p["f_expanded"]
    reasons: list[str] = []
    if sympy.expand(p["a"] * (x - p["r"]) ** 2 * (x - p["s"]) - f) != 0:
        reasons.append("the expanded and factorised forms of f differ")
    f1 = sympy.diff(f, x)
    stat = sympy.solve(f1, x)
    if len(stat) != 2 or not all(r.is_integer for r in stat):
        reasons.append(f"f'(x) = 0 has roots {stat}, not two whole numbers")
    (xi,) = sympy.solve(sympy.diff(f, x, 2), x)
    if not xi.is_integer:
        reasons.append(f"the point of inflection's x = {xi} is not whole")
    elif f1.subs(x, xi) == 0:
        reasons.append("the tangent at the point of inflection is flat")
    return reasons


@in_scope_of(cubic_graph_positive_roots)
def cubic_graph_positive_roots_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the drawn f (its expanded form is what is plotted), its two
    turning points and its y-intercept printed on it. Re-deriving from f alone,
    the archetype is well-posed only when:

    - f is a cubic with integer coefficients;
    - f′ has two distinct integer roots, and they are the printed turning points;
    - their sum is even, so the point of inflection is whole;
    - both are right of the y-axis, else no line meets f three times at
      positive x;
    - the printed y-intercept is f(0);
    - both turning points are within the printable scale.
    """
    p = instance.params
    f = p["f_expanded"]
    x = sympy.Symbol("x")
    poly = sympy.Poly(f, x)
    if poly.degree() != 3 or not all(c.is_integer for c in poly.all_coeffs()):
        return [f"f = {f} is not a cubic with integer coefficients"]
    roots = sorted(sympy.solve(sympy.diff(f, x), x))
    if len(roots) != 2 or not all(t.is_integer for t in roots):
        return [f"f′ roots {roots} are not two distinct integers"]
    reasons: list[str] = []
    printed = [(p["t1"], p["y1"]), (p["t2"], p["y2"])]
    if printed != [(t, f.subs(x, t)) for t in roots]:
        reasons.append(f"printed turning points {printed} are not f's")
    if (roots[0] + roots[1]) % 2:
        reasons.append("the turning points' x sum is odd: a half-integer inflection")
    if roots[0] <= 0:
        reasons.append(f"a turning point at x = {roots[0]}, not right of the y-axis")
    if p["d"] != f.subs(x, 0):
        reasons.append(f"printed y-intercept {p['d']} is not f(0) = {f.subs(x, 0)}")
    if any(abs(f.subs(x, t)) > _CG_LIMIT for t in roots):
        reasons.append(f"a turning point beyond ±{_CG_LIMIT}")
    return reasons


@in_scope_of(speed_distance)
def speed_distance_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the speed s′(t) alone. The tutee finds the greatest speed
    (s″ = 0), the time it stops (s′ = 0) and s rebuilt from s′ term by term with
    s(0) = 0. Re-deriving from s′ alone, the archetype is well-posed only when:

    - s′ is a quadratic in t with integer coefficients, opening down (a greatest
      speed);
    - its t² coefficient is a multiple of 3 and its t coefficient even, so s's
      coefficients are whole;
    - s′ ≥ 0 at the start and has exactly one positive zero, a whole time, so the
      particle moves one way until it stops;
    - s″ = 0 at a whole time inside the trip.
    """
    t = sympy.Symbol("t")
    v = instance.params["speed"]
    poly = sympy.Poly(v, t)
    coeffs = poly.all_coeffs()
    if poly.degree() != 2 or not all(c.is_integer for c in coeffs):
        return [f"s′ = {v} is not a quadratic with integer coefficients"]
    reasons: list[str] = []
    a2, a1, a0 = coeffs
    if a2 >= 0:
        reasons.append(f"s′ = {v} opens up: no greatest speed")
    if a2 % 3 or a1 % 2:
        reasons.append(f"s′ = {v}: s would have fractional coefficients")
    if a0 < 0:
        reasons.append(f"s′(0) = {a0} < 0: it moves the other way at the start")
    positive = [z for z in sympy.solve(v, t) if z.is_real and z > 0]
    if len(positive) != 1 or not positive[0].is_integer:
        reasons.append(f"s′ zeros at t > 0: {positive}, not one whole time")
        return reasons
    (stop,) = positive
    (peak,) = sympy.solve(sympy.diff(v, t), t)
    if not peak.is_integer or not 0 < peak < stop:
        reasons.append(f"s″ = 0 at t = {peak}, not a whole time inside (0; {stop})")
    return reasons


@in_scope_of(regression_target)
def regression_target_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a table of n (route km; parcels) pairs, the regression line taken
    as a minimum target. The tutee finds the line, r, the target at x_pred, ȳ, the
    effect on σ of changing every y, and the most extra parcels any driver needs. In
    scope when every answer is the one the table gives (refitted here in floats),
    the association is negative, the driver furthest below the line is clear of the
    next distinct point by at least 0.5, and their whole target is the same on the
    exact line and on the 2-dp line the memo writes — independently of the
    generator."""
    p = instance.params
    xs, ys = p["xs"], p["ys"]
    n = len(xs)
    if len(set(xs)) < 3 or min(ys) < 1:
        return [f"the table {list(zip(xs, ys))} is not routes with parcels"]
    xb, yb = sum(xs) / n, sum(ys) / n
    sxx = sum((x - xb) ** 2 for x in xs)
    syy = sum((y - yb) ** 2 for y in ys)
    sxy = sum((x - xb) * (y - yb) for x, y in zip(xs, ys))
    b = sxy / sxx
    a = yb - b * xb
    r = sxy / math.sqrt(sxx * syy)
    reasons: list[str] = []
    if b >= 0:
        reasons.append(f"the association is not negative (B = {b:.4f})")
    for key, want, tol in (
        ("gradient", b, 1e-9),
        ("intercept", a, 1e-9),
        ("correlation", r, 5e-5),
        ("prediction", a + b * p["x_pred"], 1e-9),
        ("mean_y", yb, 1e-9),
    ):
        if abs(float(p[key]) - want) > tol:
            reasons.append(f"{key} {float(p[key]):.4f} is not the table's {want:.4f}")
    xp = p["x_pred"]
    if not min(xs) < xp < max(xs) or xp in xs:
        reasons.append(f"x_pred {xp} is not inside the data's range between its x")
    kind = p["y_shift_kind"]
    # adding or taking away a constant keeps every deviation; doubling or more
    # stretches them
    want = {"add": "stay the same", "subtract": "stay the same"}.get(kind)
    if kind == "multiply" and p["y_shift_by"] > 1:
        want = "increase"
    if p["sd_effect"] != want:
        reasons.append(f"changing every y by {kind} does not {p['sd_effect']} σ")
    if kind == "subtract" and min(ys) < p["y_shift_by"]:
        reasons.append("taking parcels away leaves a driver below zero")
    gaps = sorted({(a + b * x - y, x, y) for x, y in zip(xs, ys)}, reverse=True)
    (gap, x0, y0), nxt = gaps[0], gaps[1]
    if gap - nxt[0] < 0.5:
        reasons.append(f"({x0}; {y0}) is not clearly furthest below the line")
    if tuple(p["furthest_below"]) != (x0, y0):
        reasons.append(f"furthest below is ({x0}; {y0}), not {p['furthest_below']}")

    def two_dp(v):
        return math.copysign(math.floor(abs(v) * 100 + 0.5 + 1e-9) / 100, v)

    whole = math.ceil(a + b * x0 - 1e-9)
    if math.ceil(two_dp(a) + two_dp(b) * x0 - 1e-9) != whole:
        reasons.append("the whole target differs on the 2-dp line")
    if p["increase"] != whole - y0:
        reasons.append(f"the increase {p['increase']} is not {whole} - {y0}")
    return reasons


@in_scope_of(ogive_reading)
def ogive_reading_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: an ogive (its plotted points) of n waiting times, the shortest
    and longest wait, and a threshold T. The tutee reads the median and the
    quartiles across, the count at or over T up, and draws the box plot. In scope
    when every reading is within the grading slack of a ruler's reading between
    the plotted points, T is not a plotted time, and the given extremes lie
    outside the box — checked independently of the generator."""
    p = instance.params
    pts = [(float(x), float(c)) for x, c in p["ogive_points"]]
    n = pts[-1][1]
    reasons = []
    if pts[0] != (0.0, 0.0) or any(
        b[0] <= a[0] or b[1] <= a[1] for a, b in zip(pts, pts[1:])
    ):
        reasons.append("the ogive does not start at the origin and rise")
        return reasons

    def across(y):
        for (x0, c0), (x1, c1) in zip(pts, pts[1:]):
            if c0 <= y <= c1:
                return x0 + (y - c0) * (x1 - x0) / (c1 - c0)
        raise ValueError(y)

    def up(x):
        for (x0, c0), (x1, c1) in zip(pts, pts[1:]):
            if x0 <= x <= x1:
                return c0 + (x - x0) * (c1 - c0) / (x1 - x0)
        raise ValueError(x)

    for key, share in (("q1", 0.25), ("median", 0.5), ("q3", 0.75)):
        if abs(float(p[key]) - across(share * n)) > 1:
            reasons.append(f"{key} {p[key]} is not near the ruler's reading")
    if not p["q1"] < p["median"] < p["q3"]:
        reasons.append("the quartiles are out of order")
    if abs(float(p["iqr"]) - (float(p["q3"]) - float(p["q1"]))) > 1e-6:
        reasons.append(f"the IQR {p['iqr']} is not Q3 - Q1")
    t = p["threshold"]
    if t in [x for x, _ in pts] or not 0 < t < pts[-1][0]:
        reasons.append(f"T = {t} is not a reading between plotted times")
    elif abs(p["count"] - (n - up(t))) > 1:
        reasons.append(f"{p['count']} is not about {n - up(t):.1f} at or over T")
    if Fraction(str(p["pct"])) * p["n"] != 100 * p["count"]:
        reasons.append(f"{p['pct']}% is not {p['count']} of {p['n']}")
    if not 0 < p["shortest"] <= pts[1][0] or p["shortest"] >= p["q1"]:
        reasons.append(f"the shortest wait {p['shortest']} is not below Q1")
    if not pts[-2][0] < p["longest"] <= pts[-1][0] or p["longest"] <= p["q3"]:
        reasons.append(f"the longest wait {p['longest']} is not above Q3")
    return reasons


@in_scope_of(grouped_absent)
def grouped_absent_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a five-class table (a ≤ x < b), a boundary b, two classes the
    absentees split between and the mean M with them. The tutee totals the column,
    counts below b, and solves the mean equation for k. In scope when every answer
    follows from the table, half of k is a whole number of learners, and k is the
    only solution — checked independently of the generator."""
    p = instance.params
    reasons = []
    freqs = p["freqs"]
    lows = [int(lab.split("≤")[0]) for lab in p["labels"]]
    highs = [int(lab.split("<")[1]) for lab in p["labels"]]
    totals = [sum(freqs[: i + 1]) for i in range(len(freqs))]
    if tuple(p["cum_first"]) + tuple(p["cum_last"]) != tuple(totals):
        reasons.append(f"the column {p['cum_first']} {p['cum_last']} is not {totals}")
    if p["n"] != sum(freqs):
        reasons.append(f"n = {p['n']} is not {sum(freqs)}")
    want = sum(f for f, hi in zip(freqs, highs) if hi <= p["below_at"])
    if p["below_at"] not in highs[:-1] or p["below"] != want:
        reasons.append(f"{p['below']} below {p['below_at']} is not {want}")
    a, b = p["split"]
    mid = [Fraction(lo + hi, 2) for lo, hi in zip(lows, highs)]
    k = Fraction(str(p["k"]))
    if k <= 0 or k % 2:
        reasons.append(f"k = {k} does not split into two whole halves")
    total = sum(f * m for f, m in zip(freqs, mid)) + k / 2 * (mid[a] + mid[b])
    if total / (sum(freqs) + k) != p["mean_given"]:
        reasons.append(f"k = {k} does not give the mean {p['mean_given']}")
    if (mid[a] + mid[b]) / 2 == p["mean_given"]:
        reasons.append("the absentees' average midpoint is the mean: any k fits")
    return reasons


@in_scope_of(regression_spread)
def regression_spread_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a table of n (temperature; drinks sold) pairs and n tips. The
    tutee finds the line, ŷ at x_pred, r and what it says, the mean tip, σ, and how
    many tips lie below x̄ − σ. In scope when every answer is the one the data give
    (refitted here in floats, with the statistics module for σ), r is at least 0,03
    from every band edge and from 0 so a rounded r names the same band, and no tip
    is within 0,05 of x̄ − σ so a 2-dp σ counts the same tips — independently of
    the generator."""
    p = instance.params
    xs, ys, tips = p["xs"], p["ys"], p["tips"]
    n = len(xs)
    if len(set(xs)) < 3 or min(ys) < 1 or len(tips) != n:
        return [f"the table {list(zip(xs, ys))} is not days with drinks sold"]
    xb, yb = sum(xs) / n, sum(ys) / n
    sxx = sum((x - xb) ** 2 for x in xs)
    syy = sum((y - yb) ** 2 for y in ys)
    sxy = sum((x - xb) * (y - yb) for x, y in zip(xs, ys))
    b = sxy / sxx
    a = yb - b * xb
    r = sxy / math.sqrt(sxx * syy)
    mu = statistics.fmean(tips)
    sigma = statistics.pstdev(tips)
    reasons: list[str] = []
    for key, want, tol in (
        ("gradient", b, 1e-9),
        ("intercept", a, 1e-9),
        ("prediction", a + b * p["x_pred"], 1e-9),
        ("correlation", r, 5e-5),
        ("mean_tip", mu, 1e-9),
        ("sd_tip", sigma, 5e-5),
        ("count_below", sum(t < mu - sigma for t in tips), 0),
    ):
        if abs(float(p[key]) - want) > tol:
            reasons.append(f"{key} {float(p[key]):.4f} is not the data's {want:.4f}")
    xp = p["x_pred"]
    if not min(xs) < xp < max(xs) or xp in xs:
        reasons.append(f"x_pred {xp} is not inside the data's range between its x")
    for edge in (0.0, 0.3, 0.5, 0.7, 0.9):
        if abs(abs(r) - edge) < 0.03:
            reasons.append(f"r = {r:.4f} is too near {edge} to name its band")
    if r != 0:
        names = ["very weak", "weak", "moderate", "strong", "very strong"]
        strength = names[sum(abs(r) >= e for e in (0.3, 0.5, 0.7, 0.9))]
        want = f"{strength} {'positive' if r > 0 else 'negative'}"
        if p["interpretation"] != want:
            reasons.append(f"r = {r:.4f} is {want}, not {p['interpretation']}")
    if (b > 0) != (p["drink"] == "cold"):
        reasons.append(f"{p['drink']} drinks do not fit a gradient of {b:.4f}")
    near = [t for t in tips if abs(t - (mu - sigma)) < 0.05]
    if near:
        reasons.append(f"tips {near} are too near x̄ − σ = {mu - sigma:.4f}")
    return reasons


@in_scope_of(regression_depreciation)
def regression_depreciation_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a table of n (age; asking price) pairs. The tutee finds the line,
    ŷ at x_pred, r and whether that prediction is valid, and the yearly decrease
    |B|. In scope when every answer is the one the data give (refitted here in
    floats), the line falls (B < 0, so a decrease is asked of a decrease), |r| is
    either at least 0,73 (strong: valid) or under 0,47 (weak: not valid), so a
    rounded r names one verdict, and the age asked about is a whole one strictly
    inside the data's range that no vehicle has — independently of the
    generator."""
    p = instance.params
    xs, ys = p["xs"], p["ys"]
    n = len(xs)
    if len(set(xs)) < 4 or min(ys) <= 0 or len(ys) != n:
        return [f"the table {list(zip(xs, ys))} is not vehicles with prices"]
    xb, yb = sum(xs) / n, sum(ys) / n
    sxx = sum((x - xb) ** 2 for x in xs)
    syy = sum((y - yb) ** 2 for y in ys)
    sxy = sum((x - xb) * (y - yb) for x, y in zip(xs, ys))
    b = sxy / sxx
    a = yb - b * xb
    r = sxy / math.sqrt(sxx * syy)
    reasons: list[str] = []
    for key, want, tol in (
        ("intercept", a, 1e-6),
        ("gradient", b, 1e-6),
        ("prediction", a + b * p["x_pred"], 1e-6),
        ("correlation", r, 5e-5),
        ("decrease", -b, 0.005 + 1e-9),
    ):
        if abs(float(p[key]) - want) > tol:
            reasons.append(f"{key} {float(p[key]):.4f} is not the data's {want:.4f}")
    if b >= 0:
        reasons.append(f"the gradient {b:.2f} is no decrease")
    if abs(r) >= 0.73:
        verdict = "valid"
    elif abs(r) < 0.47:
        verdict = "not valid"
    else:
        verdict = None
        reasons.append(f"r = {r:.4f} gives no clear verdict on the prediction")
    if verdict is not None and p["validity"] != verdict:
        reasons.append(
            f"r = {r:.4f} makes the prediction {verdict}, not {p['validity']}"
        )
    xp = p["x_pred"]
    if not min(xs) < xp < max(xs) or xp in xs or xp != int(xp):
        reasons.append(f"the age {xp} is not a gap inside the data's range")
    return reasons


@in_scope_of(cumulative_skew_missing)
def cumulative_skew_missing_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a cumulative frequency table in five equal classes from 0, and
    n − 1 quiz scores with the mean of all n. The tutee reads off the total and a
    count between two boundaries, takes differences for the histogram, calls the
    skew by mean against median, then finds the missing score, σ and the count
    outside one σ. In scope when the running totals rise in equal classes, every
    stored answer agrees with a refit from the printed numbers, a skewed shape's
    mean and median are clearly apart (a symmetric one mirrors), the missing score
    is a real score, and no score sits on x̄ ± σ — checked independently of the
    generator."""
    p = instance.params
    reasons: list[str] = []
    uppers, cum = list(p["uppers"]), list(p["cum"])
    w = uppers[0]
    if uppers != [w * (i + 1) for i in range(len(uppers))] or len(uppers) != 5:
        reasons.append("the classes are not five equal widths from 0")
    freqs = [b - a for a, b in zip([0, *cum[:-1]], cum)]
    if any(f < 1 for f in freqs):
        reasons.append("the running totals do not rise in every class")
        return reasons
    if p["total"] != cum[-1]:
        reasons.append("the total is not the last running total")
    at = dict(zip(uppers, cum))
    lo, hi = p["between_lo"], p["between_hi"]
    if lo not in at or hi not in at or not lo < hi:
        reasons.append("the count's limits are not two class boundaries")
    elif p["between"] != at[hi] - at[lo]:
        reasons.append("the count between disagrees with the table")
    n = cum[-1]
    mean = sum(Fraction(f) * (u - Fraction(w, 2)) for f, u in zip(freqs, uppers)) / n
    half = Fraction(n, 2)
    k = next(i for i, c in enumerate(cum) if c >= half)
    below = cum[k - 1] if k else 0
    median = (uppers[k] - w) + (half - below) / freqs[k] * w
    if freqs == freqs[::-1]:
        want = "symmetric"
    elif abs(mean - median) < Fraction(w, 40):
        want = None
        reasons.append("the mean and the median are too close to call the skew")
    else:
        want = "positively skewed" if mean > median else "negatively skewed"
    if want is not None and p["skew"] != want:
        reasons.append(f"the data are {want}, not {p['skew']}")
    shown, m, k_n = list(p["shown"]), p["mean_given"], p["n_scores"]
    if len(shown) != k_n - 1:
        reasons.append("the scores shown are not all but one")
    x = k_n * m - sum(shown)
    if x < 0:
        reasons.append("the missing score would be negative")
    if p["missing"] != x:
        reasons.append("the missing score disagrees with the mean")
    scores = [*shown, x]
    sd = statistics.pstdev(scores)
    if abs(float(p["sd"]) - sd) > 0.006:
        reasons.append("σ disagrees with the scores")
    if any(abs(abs(v - m) - sd) < 0.02 for v in scores):
        reasons.append("a score sits on the edge of one σ")
    if p["outside"] != sum(abs(v - m) > sd for v in scores):
        reasons.append("the count outside one σ disagrees with the scores")
    return reasons


@in_scope_of(parabola_at_hyperbola_centre)
def parabola_at_hyperbola_centre_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: g(x) = k/(x − p) + q and a parabola f turning at P(p ; q), where
    g's asymptotes meet, with D, where they meet, printed. The tutee reads g's
    domain and f's range, two x-sets, shows f, and finds MT and the tangent at D.
    In scope when k < 0 and p, q > 0 (the figure's quadrant and branch), D lies on
    g's right branch, f through D opens down, f and g meet only at D right of the
    asymptote, D is above the x-axis, f's x-intercepts are whole with M left of
    the y-axis, and the stored answers hold — each recomputed with SymPy's solvers
    from g, P and D, checked independently of the generator."""
    g = instance.params
    x = sympy.Symbol("x")
    h, q, k, d_x, d_y = g["p"], g["q"], g["k"], g["d_x"], g["d_y"]
    if not (k < 0 and h > 0 and q > 0):
        return [f"k {k}, P({h} ; {q}) are not k < 0 with P in the first quadrant"]
    hyperbola = k / (x - h) + q
    if d_x <= h or hyperbola.subs(x, d_x) != d_y:
        return [f"D({d_x} ; {d_y}) is not on g's right branch"]
    a = sympy.Rational(d_y - q) / (d_x - h) ** 2
    f = a * (x - h) ** 2 + q
    reasons = []
    right_meets = [
        r for r in sympy.solve(sympy.Eq(f, hyperbola), x) if r.is_real and r > h
    ]
    if a >= 0 or right_meets != [d_x]:
        reasons.append(f"f = {f} does not open down meeting g's branch only at D")
    if d_y <= 0:
        reasons.append(f"D({d_x} ; {d_y}) is not above the x-axis")
    roots = sorted(sympy.solve(f, x))
    if len(roots) != 2 or not all(r.is_integer for r in roots) or roots[0] >= 0:
        return reasons + [f"f's x-intercepts {roots} are not whole with M < 0"]
    (t_x,) = sympy.solve(hyperbola, x)
    mirror = 2 * h - d_x
    gradient = sympy.diff(f, x).subs(x, d_x)
    expected = {
        "f_expr": sympy.expand(f),
        "domain_set": sympy.S.Reals - sympy.FiniteSet(h),
        "range_set": sympy.Interval(-sympy.oo, q),
        "g_below_set": sympy.Interval.Lopen(h, d_x),
        "below_d_set": sympy.solveset(f < d_y, x, sympy.S.Reals),
        "m_point": (roots[0], 0),
        "t_x": t_x,
        "mt": t_x - roots[0],
        "tangent_rhs": sympy.expand(gradient * (x - d_x) + d_y),
    }
    if expected["below_d_set"] != sympy.Union(
        sympy.Interval.open(-sympy.oo, mirror), sympy.Interval.open(d_x, sympy.oo)
    ):
        reasons.append("f < D's y is not the two rays beyond D and its mirror")
    for key, want in expected.items():
        have = g[key]
        same = (
            tuple(have) == want
            if isinstance(want, tuple)
            else sympy.simplify(sympy.sympify(have) - want) == 0
            if isinstance(want, sympy.Expr)
            else have == want
        )
        if not same:
            reasons.append(f"stored {key} {have} is not {want}")
    return reasons


@in_scope_of(parabola_hyperbola)
def parabola_hyperbola_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f, h's gradient m and the quadrant R is named in. Re-deriving B
    from f′ = 0, d from B on g and the tangent from mx² + kx − d = 0 with Δ = 0,
    the archetype is well-posed only when:

    - f has two distinct whole x-intercepts and a turning point B off both axes
      (B on the y-axis would make d = 0, and on the x-axis there are no two
      intercepts);
    - m has the sign opposite to d's, so some lines y = mx + k miss g, and −4md
      is a square, so the bound on k is whole;
    - the tangent touching g right of the y-axis does so at a whole x, in the
      quadrant named (first when d > 0, fourth when d < 0);
    - B and f(0) stay on a printable scale.
    """
    p = instance.params
    f, m = p["f_expr"], p["m"]
    x = sympy.Symbol("x")
    roots = sympy.solve(f, x)
    if len(roots) != 2 or not all(r.is_integer for r in roots):
        return [f"f = {f}: roots {roots} are not two whole x"]
    (bx,) = sympy.solve(sympy.diff(f, x), x)
    by = f.subs(x, bx)
    if bx == 0 or by == 0 or not (bx.is_integer and by.is_integer):
        return [f"B = ({bx}; {by}) is not a whole point off both axes"]
    d = bx * by
    reasons: list[str] = []
    if m * d >= 0:
        return [f"m = {m} and d = {d}: every line y = mx + k meets g"]
    bound = sympy.sqrt(-4 * m * d)
    if not bound.is_integer:
        reasons.append(f"the bound on k, √{-4 * m * d}, is not whole")
    rx = sympy.sqrt(sympy.Rational(-d, m))
    if not rx.is_integer:
        reasons.append(f"the tangent touches g at x = {rx}, not a whole x")
    if p["quadrant"] != ("first" if d > 0 else "fourth"):
        reasons.append(f"R named in the {p['quadrant']} quadrant but d = {d}")
    if abs(by) > _PH_Q_LIMIT or abs(f.subs(x, 0)) > _PH_C_LIMIT:
        reasons.append(f"B's y = {by} or f(0) = {f.subs(x, 0)} is off the scale")
    return reasons


@in_scope_of(exponential_and_line)
def exponential_and_line_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f, its domain, the x of the vertical distance and the shift
    that makes g. The archetype is well-posed only when:

    - f is b^x − c with b a positive rational other than 1 and c > 1, and f has
      one real zero, whole (B), so the line through A and B is not vertical and
      g = f + c is b^x, with the log inverse;
    - the domain holds both intercepts, so A and B are on the drawn graph;
    - the distance x is a whole x in the domain other than A's and B's, where h
      and f meet;
    - b^x stays on a printable scale on the domain.
    """
    p = instance.params
    x = sympy.Symbol("x")
    f, dom, x0, shift = p["f_expr"], p["domain"], p["x0"], p["c"]
    g = sympy.simplify(f + shift)
    b = g.subs(x, 1)  # b^x at x = 1, however sympy writes (1/5)^x
    if not b.is_Rational or sympy.simplify(g - b**x) != 0:
        return [f"f + {shift} = {g} is not b^x"]
    if b <= 0 or b == 1 or shift <= 1:
        return [f"base {b} or shift {shift} gives no rising/falling f below 0 at x=0"]
    zeros = sympy.solveset(f, x, sympy.S.Reals)
    if not (isinstance(zeros, sympy.FiniteSet) and len(zeros) == 1):
        return [f"f = 0 at {zeros}, not once"]
    xb = sympy.simplify(next(iter(zeros)))  # log(8)/log(2) is 3
    reasons: list[str] = []
    if not xb.is_integer:
        reasons.append(f"B is at x = {xb}, not whole")
    if 0 not in dom or xb not in dom:
        reasons.append(f"the domain {dom} leaves out A (x = 0) or B (x = {xb})")
    if not (sympy.Integer(x0).is_integer and x0 in dom and x0 not in (0, xb)):
        reasons.append(f"the distance is asked at x = {x0}, off the domain or at A/B")
    top = max(b**dom.inf, b**dom.sup)
    if top > _EL_GROW_LIMIT:
        reasons.append(f"b^x reaches {top} on the domain, off the scale")
    return reasons


@in_scope_of(right_triangle_circumcentre)
def right_triangle_circumcentre_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the vertices L, S and N, with the right angle at L. The tutee
    finds SL, SN's gradient and inclination θ, LN̂S from the inclinations of LN and
    SN, the line through L parallel to SN, the area from the legs, P as the
    midpoint of the diameter SN, and LP̂S as twice LN̂S. In scope when the vertices
    are lattice points within the diagram's reach of 9, the angle at L is exactly
    90° (else neither the area nor P follows), and LN and SN each have a gradient
    and an inclination that is not 0 (so θ and LN̂S are angles with the x-axis)."""
    p = instance.params
    pts = {name: p[name] for name in ("L", "S", "N")}
    reasons: list[str] = []
    for name, (x, y) in pts.items():
        if not (isinstance(x, int) and isinstance(y, int)):
            reasons.append(f"{name} is not a lattice point")
        elif max(abs(x), abs(y)) > 9:
            reasons.append(f"{name} lies outside the diagram")
    (lx, ly), (sx, sy), (nx, ny) = pts["L"], pts["S"], pts["N"]
    if (lx, ly) in ((sx, sy), (nx, ny)) or (sx, sy) == (nx, ny):
        reasons.append("two vertices coincide")
    elif (sx - lx) * (nx - lx) + (sy - ly) * (ny - ly) != 0:
        reasons.append("the angle at L is not 90°")
    for name, (x1, y1), (x2, y2) in (
        ("LN", (lx, ly), (nx, ny)),
        ("SN", (sx, sy), (nx, ny)),
    ):
        if x1 == x2 or y1 == y2:
            reasons.append(f"{name} is upright or level")
    return reasons


@in_scope_of(parallelogram_foot_area)
def parallelogram_foot_area_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the vertices of a triangle PQR. The tutee finds QR (a surd), its
    gradient, inclination and equation, the S that makes PQRS a parallelogram, the
    foot T of the perpendicular from P to QR, and PQRS's area. In scope when QR
    has a gradient, an inclination and a perpendicular gradient (neither vertical
    nor horizontal), QR is a surd and not whole, P is off the line, the foot lies
    strictly inside the segment QR (T is a point on it), and every stored answer
    agrees with a refit by vectors — checked independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    (px, py), (qx, qy), (rx, ry) = p["P"], p["Q"], p["R"]
    dx, dy = rx - qx, ry - qy
    if dx == 0 or dy == 0:
        reasons.append("QR is vertical or horizontal")
        return reasons
    cross = dx * (py - qy) - dy * (px - qx)
    if cross == 0:
        reasons.append("P lies on QR: there is no triangle")
        return reasons
    d2 = dx * dx + dy * dy
    if math.isqrt(d2) ** 2 == d2:
        reasons.append("QR is whole, not a surd")
    lam = Fraction(dx * (px - qx) + dy * (py - qy), d2)
    if not 0 < lam < 1:
        reasons.append("the foot of the perpendicular is not between Q and R")
    tx, ty = qx + lam * dx, qy + lam * dy
    m = Fraction(dy, dx)
    c = qy - m * qx
    theta = math.degrees(math.atan2(dy, dx)) % 180
    xs = sympy.Symbol("x")
    checks = {
        "QR": (float(p["QR"]), math.sqrt(d2)),
        "m_QR": (float(p["m_QR"]), float(m)),
        "theta": (float(p["theta"]), theta),
        "S_x": (float(p["S_x"]), px + dx),
        "S_y": (float(p["S_y"]), py + dy),
        "m_PT": (float(p["m_PT"]), -dx / dy),
        "T_x": (float(p["T_x"]), float(tx)),
        "T_y": (float(p["T_y"]), float(ty)),
        "PT": (float(p["PT"]), abs(cross) / math.sqrt(d2)),
        "area": (float(p["area"]), abs(cross)),
    }
    for key, (got, want) in checks.items():
        tol = 0.006 if key == "theta" else 1e-9
        if abs(got - want) > tol:
            reasons.append(f"{key} disagrees with the vertices")
    for key, (slope, (x0, y0)) in {
        "line_QR": (m, (qx, qy)),
        "line_PT": (Fraction(-dx, dy), (px, py)),
    }.items():
        line = sympy.sympify(p[key])
        if line.diff(xs) != sympy.Rational(slope.numerator, slope.denominator) or (
            line.subs(xs, x0) != y0
        ):
            reasons.append(f"{key} is not the line its part asks for")
    if float(c) != float(p["c_QR"]):
        reasons.append("c_QR disagrees with the vertices")
    return reasons


@in_scope_of(line_gap_arrangement)
def line_gap_arrangement_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: n people in a line and a pair of them. The tutee counts n! and the
    arrangements with exactly k between the pair. In scope when n is a whole number
    of at least 3 and 0 ≤ k ≤ n − 2, so the pair and the gap fit in the line —
    checked independently of the generator."""
    n, k = instance.params["n"], instance.params["k"]
    reasons = []
    if not (isinstance(n, int) and n >= 3):
        reasons.append(f"n = {n} is not a line of at least 3")
    if not (isinstance(k, int) and k >= 0):
        reasons.append(f"k = {k} is not a whole number of people")
    elif isinstance(n, int) and k + 2 > n:
        reasons.append(f"the pair and {k} between them need {k + 2} places")
    return reasons


@in_scope_of(line_order_gap_arrangement)
def line_order_gap_arrangement_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: n competitors finish with no ties; A and B named. The tutee
    counts the orders with B straight after A, and the chance that m or more finish
    between A and B, A first. In scope when n ≥ 3 and 1 ≤ m ≤ n − 2, and the
    stored answers agree with a count of the ordered place pairs (i, j), j − i > m,
    out of n(n − 1), which never mentions rows or (n − 2)! — checked independently
    of the generator."""
    p = instance.params
    n, m = p["n"], p["m"]
    reasons = []
    if not (isinstance(n, int) and n >= 3):
        return [f"n = {n} is not a line of at least 3"]
    if not (isinstance(m, int) and 1 <= m <= n - 2):
        return [f"m = {m} is not between 1 and {n - 2}: no room, or nothing between"]
    total = math.factorial(n)
    block = math.factorial(n - 1)
    pairs = sum(1 for i in range(n) for j in range(i + m + 1, n))
    chance = sympy.Rational(pairs, n * (n - 1))
    if p["block"] != block:
        reasons.append(f"stored block count {p['block']} ≠ (n − 1)! = {block}")
    if p["event"] != chance * total:
        reasons.append(f"stored n(E) {p['event']} ≠ {chance * total}")
    if p["p_at_least"] != chance:
        reasons.append(f"stored probability {p['p_at_least']} ≠ {chance}")
    return reasons


@in_scope_of(exponential_equation_two_unknowns)
def exponential_equation_two_unknowns_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: p^(m+a) ± p^(m+b) = q^(n+c) ± q^(n+d), m and n integers. The
    tutee factors each side and matches prime powers to find m + n. In scope when p
    and q are different primes, a > b and c > d, and each side's bracket
    p^(a−b) ± 1 is a positive power of the *other* prime, so the equation has exactly
    one integer solution and the factoring finds it — checked independently of the
    generator (by SymPy's factorisation)."""
    g = instance.params
    reasons = []
    p, q = g["base_m"], g["base_n"]
    if not (sympy.isprime(p) and sympy.isprime(q) and p != q):
        return [f"bases {p} and {q} are not two different primes"]
    for v, own, other in (("m", p, q), ("n", q, p)):
        hi, lo, sign = g[f"hi_{v}"], g[f"lo_{v}"], g[f"sign_{v}"]
        if not all(isinstance(x, int) for x in (hi, lo)) or hi <= lo:
            reasons.append(f"{v}'s exponents {v}+{hi}, {v}+{lo} do not factor")
            continue
        if sign not in (1, -1):
            reasons.append(f"{v}'s side is not a sum or difference")
            continue
        bracket = own ** (hi - lo) + sign
        if bracket < 2 or set(sympy.factorint(bracket)) != {other}:
            reasons.append(f"{v}'s bracket {bracket} is not a power of {other}")
    return reasons


@in_scope_of(cubic_positive_gradient)
def cubic_positive_gradient_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a cubic f(x) = ax³ + bx² + cx. The tutee finds where f′(x) > 0
    (or < 0): f′, its zeros, then the region from f′'s shape. In scope when f is a
    cubic in x, the relation is strict (< or >), and f′ has two distinct real zeros
    (its discriminant 4b² − 12ac is positive), so the answer is an interval or a pair
    of rays with two critical values — checked independently of the generator."""
    g = instance.params
    x = sympy.Symbol("x")
    reasons = []
    if g["relation"] not in ("<", ">"):
        reasons.append(f"relation {g['relation']!r} is not a strict < or >")
    f = sympy.expand(g["f"])
    if f.free_symbols != {x} or not f.is_polynomial(x):
        return reasons + [f"f = {f} is not a polynomial in x"]
    poly = sympy.Poly(f, x)
    if poly.degree() != 3:
        return reasons + [f"f = {f} is not a cubic"]
    a, b, c = (poly.coeff_monomial(x**k) for k in (3, 2, 1))
    if 4 * b**2 - 12 * a * c <= 0:
        reasons.append(f"f′ of {f} has fewer than two real zeros")
    return reasons


@in_scope_of(cubic_product_sign_line)
def cubic_product_sign_line_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f(x) = x³ + bx² + cx + d drawn with its x-intercepts A, B, C and
    turning points D, E, B's coordinates given, and a line y = mx + t with m
    printed. The tutee finds E, where f is concave down, where f·f″ < 0 and the t
    for which the line meets f three times. In scope when B is a root and the
    other two are whole with A < 0 < B < C (the figure's order), f′ = 0 has
    rational roots with E's x whole, and f′(x) = m has two distinct rational roots
    (so the two tangents of gradient m exist and t's bounds are exact); the stored
    answers are recomputed — the f·f″ set by testing signs between its zeros —
    checked independently of the generator."""
    g = instance.params
    x = sympy.Symbol("x")
    b, c, d, root_b, m = g["b"], g["c"], g["d"], g["r2"], g["m"]
    f = x**3 + b * x**2 + c * x + d
    if f.subs(x, root_b) != 0:
        return [f"B({root_b} ; 0) is not on f = {f}"]
    quotient, rem = sympy.div(f, x - root_b, x)
    others = sympy.roots(sympy.Poly(quotient, x))
    if rem != 0 or len(others) != 2 or not all(r.is_integer for r in others):
        return [f"f / (x − {root_b}) = {quotient} has no two whole roots"]
    left, right = sorted(others)
    reasons = []
    if not left < 0 < root_b < right:
        reasons.append(f"the roots {left}, {root_b}, {right} are not A < 0 < B < C")
    fp, fpp = sympy.diff(f, x), sympy.diff(f, x, 2)
    stationary = sorted(sympy.roots(sympy.Poly(fp, x)))
    if len(stationary) != 2 or not all(r.is_rational for r in stationary):
        return reasons + [f"f′ = {fp} has no two rational roots"]
    e_x = stationary[1]  # f opens up: the larger root is the minimum
    if not e_x.is_integer:
        reasons.append(f"E's x {e_x} is not whole")
    contacts = sorted(sympy.roots(sympy.Poly(fp - m, x)))
    if m >= 0 or len(contacts) != 2 or not all(r.is_rational for r in contacts):
        return reasons + [f"f′(x) = {m} has no two rational roots with m < 0"]
    inflection = -sympy.Rational(b, 3)
    # f·f″ < 0, by its sign between consecutive zeros
    cuts = sorted({left, root_b, right, inflection})
    edges = [-sympy.oo, *cuts, sympy.oo]
    probes = [cuts[0] - 1, *((u + v) / 2 for u, v in zip(cuts, cuts[1:])), cuts[-1] + 1]
    negative = [
        sympy.Interval.open(lo, hi)
        for lo, hi, at in zip(edges, edges[1:], probes)
        if (f * fpp).subs(x, at) < 0
    ]
    g_line = f - m * x
    t_values = sorted(g_line.subs(x, r) for r in contacts)
    expected = {
        "e_x": e_x,
        "e_y": f.subs(x, e_x),
        "concave_down": sympy.Interval.open(-sympy.oo, inflection),
        "a_x": left,
        "c_x": right,
        "product": sympy.Union(*negative),
        "t_low": t_values[0],
        "t_high": t_values[1],
        "t_range": sympy.Interval.open(*t_values),
    }
    for key, want in expected.items():
        if g[key] != want:
            reasons.append(f"stored {key} {g[key]} is not {want}")
    return reasons


@in_scope_of(poster_margins)
def poster_margins_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a printed rectangle ABCD of area P cm² with AD = x cm, a cm from
    the left and right edges of the page and b cm from the top and bottom, AD across
    or down the page. The tutee shows the page's area as a function of x and finds
    the x that minimises it. In scope when P, a and b are positive whole numbers and
    AD runs across or down: the page's area is (x + 2h)(P/x + 2v) for h the margin
    at AD's ends, least at x = √(hP/v), which is then real and positive (asked to
    one decimal place when it is not whole) — checked independently of the
    generator."""
    g = instance.params
    area, a, b, direction = g["area"], g["a"], g["b"], g["direction"]
    if not all(isinstance(n, int) and n > 0 for n in (area, a, b)):
        return [f"area {area} and margins {a}, {b} are not positive whole numbers"]
    if direction not in ("across", "down"):
        return [f"AD runs {direction!r}, not across or down"]
    return []


@in_scope_of(conditional_tree)
def conditional_tree_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: three percentages — a first event, and a second event after it
    happens and after it does not. The tutee draws the tree and adds the two paths
    to one outcome. In scope when every percentage is a whole number strictly
    between 0 and 100 (each branch can happen) and the outcome asked is the second
    event or its complement — checked independently of the generator."""
    g = instance.params
    reasons = []
    for key in ("p_pct", "q1_pct", "q2_pct"):
        v = g.get(key)
        if not isinstance(v, int) or not 0 < v < 100:
            reasons.append(f"{key} = {v!r} is not a whole percentage in 1..99")
    if g.get("ask") not in ("yes", "not"):
        ask = g.get("ask")
        reasons.append(f"ask = {ask!r} is neither the event nor its complement")
    return reasons


@in_scope_of(tree_total_backwards)
def tree_total_backwards_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: N people, a first-stage chance r, one conditional t times the
    other, and the total chance q. The tutee sums the two branch products to q,
    solves for the smaller conditional and scales it to a count. In scope when r
    and q are strictly between 0 and 1, t ≥ 2, both conditionals are probabilities
    and the count asked is whole — solved here by sympy.solve on the printed
    equation, independently of the generator's division."""
    g = instance.params
    r, t, q, n = g["r"], g["t"], g["q"], g["n_people"]
    if not (0 < r < 1 and 0 < q < 1):
        return [f"r = {r}, q = {q}: a chance is not strictly between 0 and 1"]
    if not (isinstance(t, int) and t >= 2):
        return [f"t = {t} is not a whole multiple of at least 2"]
    if g["day"] not in ("yes", "no"):
        return [f"day = {g['day']!r} is neither branch"]
    x = sympy.Symbol("x")
    (sol,) = sympy.solve(sympy.Eq(r * (t * x) + (1 - r) * x, q), x)
    reasons = []
    if not 0 < t * sol <= 1:
        reasons.append(f"the larger conditional {t * sol} is not a probability")
    count = (t * sol if g["day"] == "yes" else sol) * n
    if not count.is_integer:
        reasons.append(f"the count {count} out of {n} is not whole")
    if g["x"] != sol:
        reasons.append(f"stored x {g['x']} ≠ {sol}")
    if g["count"] != count:
        reasons.append(f"stored count {g['count']} ≠ {count}")
    return reasons


@in_scope_of(reciprocal_simultaneous)
def reciprocal_simultaneous_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a line u + b·v = c (u one of x, y) and p/x + q/y = k. The tutee
    isolates u, substitutes, clears the fractions and factorises. In scope when the
    numbers are whole and nonzero (c may be 0), p, q and k share no factor, and the
    system has one or two real solutions, all rational with denominators up to 4,
    coordinates within ±8 and neither coordinate 0 — solved here by sympy.solve on
    the system as printed, independently of the generator."""
    g = instance.params
    b, c, p, q, k = (g[key] for key in ("b", "c", "p", "q", "k"))
    if g["isolate"] not in ("x", "y"):
        return [f"isolate = {g['isolate']!r} is neither x nor y"]
    if not all(isinstance(n, int) for n in (b, c, p, q, k)):
        return [f"b, c, p, q, k = {b}, {c}, {p}, {q}, {k} are not all whole"]
    if 0 in (b, p, q, k):
        return [f"b, p, q, k = {b}, {p}, {q}, {k}: a zero drops a term"]
    reasons = []
    if math.gcd(p, q, k) != 1:
        reasons.append(f"p, q, k = {p}, {q}, {k} share a factor")
    x, y = sympy.symbols("x y")
    u, v = (x, y) if g["isolate"] == "x" else (y, x)
    found = sympy.solve(
        [sympy.Eq(u + b * v, c), sympy.Eq(p / x + q / y, k)], [x, y], dict=True
    )
    if not found:
        return reasons + ["the system has no solution"]
    for sol in found:
        sx, sy = sol[x], sol[y]
        if not (sx.is_Rational and sy.is_Rational):
            reasons.append(f"({sx}; {sy}) is not rational")
            continue
        if sx == 0 or sy == 0:
            reasons.append(f"({sx}; {sy}) makes a denominator 0")
        if max(sx.q, sy.q) > 4:
            reasons.append(f"({sx}; {sy}) has a denominator past 4")
        if max(abs(sx), abs(sy)) > 8:
            reasons.append(f"({sx}; {sy}) is past ±8")
    return reasons


@in_scope_of(monthly_growth_rate)
def monthly_growth_rate_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a deposit of P rand grown to A rand in n months, compounded
    monthly at r% p.a. The tutee finds r to one decimal place, then the effective
    rate from it. In scope when P is a whole number of rand, A is to the cent and
    more than P, n is a whole number of months from 2 to 24, and the rate the
    numbers give, 1200·((A/P)^(1/n) − 1), lies within the corpus's 4 % to 15 % —
    worked in decimals here, independently of the generator."""
    g = instance.params
    principal, amount, months = g["principal"], g["amount"], g["months"]
    reasons = []
    if not isinstance(principal, int) or principal <= 0:
        reasons.append(f"P = {principal!r} is not a positive whole number of rand")
    cents = sympy.Rational(amount) * 100
    if cents.q != 1:
        reasons.append(f"A = {amount} is not to the cent")
    if not isinstance(months, int) or not 2 <= months <= 24:
        reasons.append(f"n = {months!r} is not 2 to 24 months")
    if reasons:
        return reasons
    if amount <= principal:
        return [f"A = {amount} has not grown from P = {principal}"]
    rate = 1200 * ((float(amount) / principal) ** (1 / months) - 1)
    if not 3.95 <= rate < 15.05:
        reasons.append(f"r = {rate:.3f} % is outside 4 % to 15 %")
    return reasons


@in_scope_of(factorised_roots)
def factorised_roots_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: k·(x − m)(x − n) = 0, already factorised. The tutee reads the
    roots off, one factor at a time. In scope when k is a nonzero whole number,
    m and n are whole numbers, and the stored roots are the equation's — solved
    here by sympy from the product, independently of the generator."""
    g = instance.params
    k, m, n = g["k"], g["m"], g["n"]
    reasons = []
    for name, value in (("k", k), ("m", m), ("n", n)):
        if not isinstance(value, int) or isinstance(value, bool):
            reasons.append(f"{name} = {value!r} is not a whole number")
    if reasons:
        return reasons
    if k == 0:
        return ["k = 0: the equation holds for every x"]
    x = sympy.Symbol("x")
    roots = set(sympy.solve(k * (x - m) * (x - n), x))
    if set(g["roots"]) != roots:
        reasons.append(f"the roots {sorted(g['roots'])} are not {sorted(roots)}")
    return reasons


@in_scope_of(parabola_inverse)
def parabola_inverse_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f(x) = ax². The tutee finds f′ from first principles, restricts
    the domain, and finds f⁻¹ on the branch asked for. In scope when a is a nonzero
    whole number, the branch is f⁻¹ ≤ 0 or f⁻¹ ≥ 0, f′ is 2ax, and the stored f⁻¹
    undoes f (f(f⁻¹(x)) = x) with the branch's sign at x = a, where |f⁻¹| = 1 —
    checked here by substitution, independently of the generator."""
    g = instance.params
    a, branch = g["a"], g["branch"]
    if not isinstance(a, int) or isinstance(a, bool) or a == 0:
        return [f"a = {a!r} is not a nonzero whole number"]
    if branch not in ("le", "ge"):
        return [f"the branch {branch!r} is not f⁻¹ ≤ 0 or f⁻¹ ≥ 0"]
    x = sympy.Symbol("x")
    reasons = []
    if sympy.expand(g["derivative"] - 2 * a * x) != 0:
        reasons.append(f"f′ = {g['derivative']} is not {2 * a}x")
    inv = g["inverse"]
    if sympy.simplify(a * inv**2 - x) != 0:
        reasons.append(f"f⁻¹ = {inv} does not undo f")
    if inv.subs(x, a) != (-1 if branch == "le" else 1):
        reasons.append(f"f⁻¹ = {inv} is not on the branch {branch}")
    return reasons


@in_scope_of(exponential_point_image)
def exponential_point_image_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f(x) = a^x + q (q given, a > 0 not), B(k; y_B) on f, and C on f
    at height y_C. The tutee finds a, the range, sketches f, and reflects C in
    y = x. In scope when q is a nonzero whole number; y_B − q is positive and its
    k-th root a rational a ≠ 1; y_C − q is a whole power of a (so C's x comes out
    by a common base); f's x-intercept, when q < 0, is whole too; and the stored
    a, C's x and C' agree — each power tried by exact rational arithmetic here,
    independently of the generator."""
    g = instance.params
    q, (k, y_b), y_c = g["q"], g["B"], g["y_c"]
    if not isinstance(q, int) or isinstance(q, bool) or q == 0:
        return [f"q = {q!r} is not a nonzero whole number"]
    if k in (0, 1, -1):
        return [f"B is at x = {k}: a is read off, not solved for"]
    power = sympy.Rational(y_b) - q
    if power <= 0:
        return [f"y_B − q = {power} is not positive"]
    a = sympy.root(power, k) if k > 0 else 1 / sympy.root(power, -k)
    if not a.is_Rational or a == 1:
        return [f"a = {a} is not a rational base other than 1"]

    def exponent(value) -> int | None:
        found = [n for n in range(-8, 9) if a**n == value]
        return found[0] if found else None

    reasons = []
    x_c = exponent(sympy.Rational(y_c) - q)
    if x_c is None:
        reasons.append(f"y_C − q = {y_c - q} is not a whole power of {a}")
    if q < 0 and exponent(-q) is None:
        reasons.append(f"the x-intercept, {a}^x = {-q}, is not whole")
    if g["a"] != a:
        reasons.append(f"a = {g['a']} is not {a}")
    if x_c is not None and (g["x_c"] != x_c or tuple(g["image"]) != (y_c, x_c)):
        reasons.append(f"C's x {g['x_c']} or C' {g['image']} is not x = {x_c}")
    return reasons


@in_scope_of(venn_totals_independence)
def venn_totals_independence_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: everyone in at least one of three sets, each set's total, the
    three "these two only" counts and one set's "only" count. The tutee fills the
    Venn diagram, finds P(at least two), and tests a pair for independence. In
    scope when the seven regions solve uniquely from those counts (a linear
    system handed to SymPy here) to whole numbers, none negative and not all 0;
    and the stored centre, only regions, counts, P(X)·P(Y), P(X and Y) and
    verdict agree with that solution — independently of the generator."""
    g = instance.params
    key, pair = g["key"], g["pair"]
    if key not in ("a", "b", "c") or pair not in ("ab", "ac", "bc"):
        return [f"key {key!r} or pair {pair!r} is not a set or a pair of sets"]
    names = ("a", "b", "c", "ab", "ac", "bc", "abc")
    r = dict(zip(names, sympy.symbols("r_a r_b r_c r_ab r_ac r_bc r_abc")))

    def in_set(s: str, values: dict):
        return sum(v for n, v in values.items() if s in n)

    equations = [sympy.Eq(in_set(s, r), g[f"n_{s}"]) for s in "abc"]
    equations += [sympy.Eq(r[q], g[f"{q}_only"]) for q in ("ab", "ac", "bc")]
    equations.append(sympy.Eq(r[key], g[f"{key}_only"]))
    solved = sympy.solve(equations, list(r.values()), dict=True)
    if len(solved) != 1 or len(solved[0]) != 7:
        return ["the counts do not fix the seven regions"]
    region = {n: solved[0][v] for n, v in r.items()}
    if any(not v.is_Integer or v < 0 for v in region.values()):
        return [f"a region is not a whole number of at least 0: {region}"]
    total = sum(region.values())
    if total == 0:
        return ["nobody is in any set"]
    x, y = pair
    product = sympy.Rational(in_set(x, region), total) * sympy.Rational(
        in_set(y, region), total
    )
    both = sympy.Rational(region[pair] + region["abc"], total)
    want = {
        "abc": region["abc"],
        "onlys": (region["a"], region["b"], region["c"]),
        "n_two": region["ab"] + region["ac"] + region["bc"] + region["abc"],
        "n_total": total,
        "product": product,
        "p_xy": both,
        "verdict": "independent" if both == product else "not_independent",
    }
    return [f"{k} = {g[k]!r}, not {v!r}" for k, v in want.items() if g[k] != v]


@in_scope_of(two_way_independent_cell)
def two_way_independent_cell_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a 2×2 survey table with totals; the second group's counts m₁,
    m₂ and the grand total N printed, the rest letters; group 2 and choice 1
    said to be independent. Worked here from the printed numbers: f = m₁ + m₂,
    e from m₁N = fe (exact), then every cell by subtraction. In scope when e is a
    whole number, every cell of the completed table is at least 1 (else a group
    or a choice is empty and independence says nothing), and the stored totals,
    b and the probabilities are the ones found here."""
    p = instance.params
    n, m1, m2 = p["total"], p["m1"], p["m2"]
    f = m1 + m2
    if not 0 < f < n:
        return [f"group 2's total {f} leaves no room in N = {n}"]
    e = Fraction(m1 * n, f)
    if e.denominator != 1:
        return [f"e = {e} is not a whole number"]
    e = int(e)
    d, c = n - e, n - f
    a, b = e - m1, d - m2
    out = []
    if min(a, b, m1, m2) < 1:
        out.append(f"a cell under 1: a = {a}, b = {b}, m₁ = {m1}, m₂ = {m2}")
    want = {
        "row2": f,
        "col1": e,
        "a": a,
        "b": b,
        "c": c,
        "d": d,
        "p_joint": Fraction(m1, n),
        "p_row": Fraction(f, n),
        "p_answer": Fraction(b, n),
    }
    for key, value in want.items():
        if Fraction(str(p[key])) != value:
            out.append(f"stored {key} {p[key]}, expected {value}")
    return out


@in_scope_of(code_slot_counting)
def code_slot_counting_in_scope(inst) -> list[str]:
    """Codes counted slot by slot (2024 Nov P1 Q12): the barred letters and barred
    starts are distinct capital letters that do not overlap (a barred start must be
    a letter that could otherwise start the code), the digit rule leaves at least
    one digit, the dropped rule is one of the three, and the stored counts and
    percentage are the counting principle's, worked here by closed form."""
    p = inst.params
    out = []
    barred, starts = set(p["barred"]), set(p["starts"])
    alphabet = set(string.ascii_uppercase)
    if not (barred <= alphabet and starts <= alphabet):
        out.append("a barred letter that is not a capital letter")
    if len(barred) != len(p["barred"]) or len(starts) != len(p["starts"]):
        out.append("a letter listed twice")
    if barred & starts:
        out.append(f"barred starts {sorted(barred & starts)} are barred anyway")
    tests = {
        "odd": lambda d: d % 2,
        "even": lambda d: not d % 2,
        "prime": lambda d: d in (2, 3, 5, 7),
        "more_than": lambda d: d > p["k"],
    }
    if p["rule"] not in tests:
        return [*out, f"unknown digit rule {p['rule']!r}"]
    if p["drop"] not in ("barred", "repeats", "start"):
        return [*out, f"unknown dropped rule {p['drop']!r}"]
    last = sum(1 for d in range(10) if tests[p["rule"]](d))
    if last == 0:
        return [*out, "no digit can end the code"]
    a = 26 - len(barred)
    old = (a - len(starts)) * 9 * (a - 1) * last
    new = {
        "barred": (26 - len(starts)) * 9 * 25 * last,
        "repeats": (a - len(starts)) * 10 * a * last,
        "start": a * 9 * (a - 1) * last,
    }[p["drop"]]
    want = {
        "n_free": 26**2 * 10**2,
        "n_restricted": old,
        "n_relaxed": new,
        "pct": sympy.Rational(100 * (new - old), old) if old else None,
    }
    if old <= 0:
        out.append("no code keeps the rules")
    for key, value in want.items():
        if p.get(key) != value:
            out.append(f"{key} stored as {p.get(key)}, expected {value}")
    return out


@in_scope_of(loan_extra_payment)
def loan_extra_payment_in_scope(inst) -> list[str]:
    """A loan, an extra payment, and how much sooner it is paid off (2024 Nov P1
    7.3). In scope when the instalment clears the loan over its term (to the cent),
    the extra payment comes with an instalment that leaves at least a year to go
    and does not clear the loan, the new term is not within 0.05 of a whole number
    of months (where the method would decide the answer), and every stored value
    is the one worked here, with exact rationals, from the printed numbers."""
    p = inst.params
    out = []
    i = Fraction(str(p["rate"])) / 1200
    n_all = 12 * p["years"]

    def pv(x, n):
        return x * (1 - (1 + i) ** -n) / i

    def to_cents(q):
        return Fraction(math.floor(q * 100 + Fraction(1, 2)), 100)

    x = to_cents(Fraction(p["loan"]) / pv(Fraction(1), n_all))
    if Fraction(str(p["instalment"])) != x:
        out.append(f"instalment {p['instalment']}, expected {float(x)}")
    if not 1 <= p["k"] <= n_all - 12:
        return [*out, f"extra payment with instalment {p['k']} of {n_all}"]
    left = n_all - p["k"]
    owed = to_cents(pv(x, left))
    reduced = owed - p["extra"]
    if not 0 < reduced:
        return [*out, "the extra payment clears the loan"]
    n = -math.log(1 - float(reduced * i / x)) / math.log(1 + float(i))
    if abs(n - round(n)) < 0.05:
        out.append(f"n = {n:.4f} is too near a whole number")
    want = {
        "paid": x * n_all,
        "interest": x * n_all - p["loan"],
        "owed": owed,
        "reduced": reduced,
        "earlier": left - math.ceil(n),
    }
    for key, value in want.items():
        if abs(Fraction(str(p[key])) - value) > Fraction(1, 1000):
            out.append(f"{key} stored as {p[key]}, expected {float(value)}")
    return out


@in_scope_of(loan_deferred_final_payment)
def loan_deferred_final_payment_in_scope(instance: ProblemInstance) -> list[str]:
    """A loan whose first d payments are missed: the months to the final payment
    and the final payment (2025 Nov P1 7.3). Worked here without logs: the balance
    is run month by month in exact fractions — interest added, then the payment
    taken off from month d + 1 — until a month's balance with its interest is at
    most the payment; that is the final payment. In scope when the payment is a
    whole R500s, the loan takes 12 to 360 payments, the term n (from the balance
    left over) is not within 0.05 of a whole number (where A rounded or n read off
    to a few places could move the count), and every stored value is the one worked
    here, to the cent."""
    p = instance.params
    i = Fraction(str(p["rate"])) / 1200
    x, d = Fraction(p["payment"]), p["missed"]
    out = []
    if p["payment"] % 500:
        out.append(f"payment {p['payment']} is not in R500s")
    balance = Fraction(p["loan"]) * (1 + i) ** d
    grown, paid = balance, 0
    while balance * (1 + i) > x:
        balance = balance * (1 + i) - x
        paid += 1
        if paid > 360:
            return [*out, "the loan takes more than 360 payments"]
    if paid + 1 < 12:
        out.append(f"the loan takes {paid + 1} payments, under a year")
    # the last payment, as a fraction of one, gives n − ⌊n⌋
    part = -math.log(1 - float(balance * i / x)) / math.log(1 + float(i))
    if part < 0.05 or part > 0.95:
        out.append(f"n = {paid + part:.4f} is too near a whole number")
    want = {
        "grown": grown,
        "n": paid + Fraction(part),
        "months": d + paid + 1,
        "part": Fraction(part),
        "left": balance,
        "final": balance * (1 + i),
    }
    for key, value in want.items():
        if abs(Fraction(str(p[key])) - value) > Fraction(1, 100):
            out.append(f"{key} stored as {p[key]}, expected {float(value):.4f}")
    return out


@in_scope_of(telescoping_product)
def telescoping_product_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: (1 + d/s)(1 + d/(s + d))···(1 + d/N), N ≥ s, in a drawn letter.
    The tutee telescopes it to (N + d)/s and names every N that makes it whole. In
    scope when s ≥ 2 and d ≥ 1 are integers, the stored product agrees with the
    factors multiplied out with Fractions, and the listed members (and the
    first/period form) are exactly the first N on the list that give an integer —
    checked independently of the generator."""
    p = instance.params
    s, d = p["start"], p["step"]
    if not (isinstance(s, int) and s >= 2 and isinstance(d, int) and d >= 1):
        return [f"s = {s!r}, d = {d!r}: want integers, s ≥ 2 and d ≥ 1"]
    out = []
    big = sympy.Symbol(p["letter"])
    if p["product"].free_symbols != {big}:
        out.append(f"product {p['product']} is not in the letter {p['letter']}")
        return out
    prod, whole = Fraction(1), []
    for last in range(s, 400, d):
        prod *= 1 + Fraction(d, last)
        if sympy.Rational(p["product"].subs(big, last)) != prod:
            out.append(f"stored product is not the factors' product at {last}")
            break
        if prod.denominator == 1:
            whole.append(last)
    k = len(p["members"])
    if whole[:k] != list(p["members"]):
        out.append(f"members {p['members']}, but it is whole at {whole[:k]}")
    form = [p["first"] + i * p["period"] for i in range(len(whole))]
    if whole != form:
        out.append(f"{p['first']} + {p['period']}j is not the whole list")
    if p["every"] != (whole == list(range(s, 400, d))):
        out.append(f"every = {p['every']} disagrees with the list")
    return out


@in_scope_of(touching_circles_tangent)
def touching_circles_tangent_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: two circles touching internally at A with EA a tangent to both,
    a line EBCF touching the smaller at C and cutting the larger at B and F, AC
    produced to G on the larger, AF cutting the smaller at D, and one of EÂG, D̂₁,
    Ĉ₄ named x. The tutee names the four other angles equal to x and proves
    AG·AD = AC·AF, △AGF ||| △ABC and GF² = BC·FC·AF/AD. In scope when what the
    card asks to prove is true of the drawn figure and the figure reads: the five
    angles are equal, DC ∥ GF, both products and the similarity's ratios agree,
    E, B, C, F lie in that order, A's rays run E, B, G, F, every numbered angle
    has room for its numeral and no two points crowd. Checked from the radius and
    C's position alone, rebuilding every other point by intersection (G and D as
    second cuts, not by the scaling), independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    k, phi = p["k"], p["phi"]
    if not 0 < k < 1:
        return [f"the smaller circle's radius {k!r} is not between 0 and 1"]
    if p["given"] not in ("EAG", "D1", "C4"):
        reasons.append(f"the named angle {p['given']!r} is not one of the five")
    o1, o2, a = (0.0, 0.0), (0.0, -1.0 + k), (0.0, -1.0)
    c = (k * math.cos(math.radians(phi)), o2[1] + k * math.sin(math.radians(phi)))
    u = (o2[1] - c[1], c[0] - o2[0])  # perpendicular to the radius O2C
    if abs(u[1]) < 1e-9:
        return reasons + ["the tangent at C is parallel to the tangent at A"]
    e = (c[0] + (a[1] - c[1]) / u[1] * u[0], a[1])

    def cuts(start, d, centre, r) -> list[float]:
        # start + s·d on the circle about centre: both roots, smallest first
        fx, fy = start[0] - centre[0], start[1] - centre[1]
        qa, qb = d[0] ** 2 + d[1] ** 2, 2 * (fx * d[0] + fy * d[1])
        disc = qb * qb - 4 * qa * (fx * fx + fy * fy - r * r)
        if disc <= 0:
            return []
        return sorted(
            ((-qb - math.sqrt(disc)) / (2 * qa), (-qb + math.sqrt(disc)) / (2 * qa))
        )

    # from E along EC: the first cut of the larger circle is B, the second F
    ec = (c[0] - e[0], c[1] - e[1])
    on_line = cuts(e, ec, o1, 1.0)
    if len(on_line) != 2:
        return reasons + ["the tangent at C does not cut the larger circle"]
    sb, sf = on_line
    if not 0 < sb < 1 < sf:
        reasons.append("E, B, C, F are not in that order")
    b = (e[0] + sb * ec[0], e[1] + sb * ec[1])
    f = (e[0] + sf * ec[0], e[1] + sf * ec[1])
    ac, af = (c[0] - a[0], c[1] - a[1]), (f[0] - a[0], f[1] - a[1])
    sg = max(cuts(a, ac, o1, 1.0), default=0.0)  # the root other than A's 0
    sd = max(cuts(a, af, o2, k), default=0.0)
    g = (a[0] + sg * ac[0], a[1] + sg * ac[1])
    d = (a[0] + sd * af[0], a[1] + sd * af[1])
    pt = {"A": a, "B": b, "C": c, "D": d, "E": e, "F": f, "G": g}

    def ang(v: str, x: str, y: str) -> float:
        (vx, vy), (px, py), (qx, qy) = pt[v], pt[x], pt[y]
        t = math.atan2(py - vy, px - vx) - math.atan2(qy - vy, qx - vx)
        return abs(math.degrees(math.atan2(math.sin(t), math.cos(t))))

    five = {
        "EAG": ang("A", "E", "G"),
        "D1": ang("D", "A", "C"),
        "C1": ang("C", "B", "A"),
        "C4": ang("C", "F", "G"),
        "AFG": ang("F", "A", "G"),
    }
    if max(five.values()) - min(five.values()) > 1e-6:
        reasons.append(f"the five angles are not equal: {five}")
    if (
        abs(
            ang("A", "E", "B")
            + ang("A", "B", "G")
            + ang("A", "G", "F")
            - ang("A", "E", "F")
        )
        > 1e-6
    ):
        reasons.append("A's rays do not run E, B, G, F")
    cross = (c[0] - d[0]) * (f[1] - g[1]) - (c[1] - d[1]) * (f[0] - g[0])
    if abs(cross) > 1e-9:
        reasons.append("DC is not parallel to GF")

    def ln(x: str, y: str) -> float:
        return math.dist(pt[x], pt[y])

    if not math.isclose(ln("A", "G") * ln("A", "D"), ln("A", "C") * ln("A", "F")):
        reasons.append("AG·AD is not AC·AF")
    if not math.isclose(ln("G", "F") / ln("B", "C"), ln("A", "F") / ln("A", "C")):
        reasons.append("GF : BC is not AF : AC")
    if not math.isclose(
        ln("G", "F") ** 2, ln("B", "C") * ln("F", "C") * ln("A", "F") / ln("A", "D")
    ):
        reasons.append("GF² is not BC·FC·AF/AD")
    numbered = [
        ang("A", "E", "B"), ang("A", "B", "C"), ang("A", "C", "F"),
        ang("B", "E", "A"), ang("B", "A", "C"),
        ang("C", "B", "A"), ang("C", "A", "D"), ang("C", "D", "F"), ang("C", "F", "G"),
        ang("D", "A", "C"), ang("D", "C", "F"),
        ang("F", "A", "C"), ang("F", "C", "G"),
    ]  # fmt: skip
    if min(numbered) < 15:
        reasons.append(f"a numbered angle is {min(numbered):.1f}°, too narrow to read")
    gap = min(math.dist(pt[x], pt[y]) for x in pt for y in pt if x < y)
    if gap < 0.3:
        reasons.append(f"two points are {gap:.2f} radii apart: their labels collide")
    if abs(e[0]) > 2.2:
        reasons.append(f"E is {abs(e[0]):.2f} radii out: off the figure")
    return reasons


@in_scope_of(cyclic_quad_half_angle)
def cyclic_quad_half_angle_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: four points on a circle at drawn positions, BC produced, the
    diagonal AC, Â₂ and Ĉ₁ in whole degrees and Â₁ = ½B̂. The tutee finds Â₁, then
    proves AD = DC. In scope when the figure is the geometry the text states: the
    four points go round the circle in the order A, B, C, D with room between
    neighbours, the givens and the relation are the drawn ones, the answer is the
    drawn Â₁, AD = DC on the drawing, and every numbered angle has room for its
    numeral — checked from the positions alone, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    a2, c1 = p["a2"], p["c1"]
    if not (isinstance(a2, int) and isinstance(c1, int)):
        return [f"the givens {a2!r}, {c1!r} are not whole degrees"]
    if p["relation"] not in ("half", "double"):
        reasons.append(f"the relation {p['relation']!r} is not a named form")
    pos = p["pos"]
    order = "ABCD"
    gaps = [(pos[order[(i + 1) % 4]] - pos[order[i]]) % 360 for i in range(4)]
    if not math.isclose(sum(gaps), 360):
        reasons.append(f"the points are not in the order {order} round the circle")
        return reasons
    if min(gaps) < 30:
        reasons.append(f"two neighbouring points are {min(gaps):g}° of arc apart")
    pt = {
        k: (math.cos(math.radians(v)), math.sin(math.radians(v)))
        for k, v in pos.items()
    }
    # E beyond C on BC produced
    pt["E"] = (2 * pt["C"][0] - pt["B"][0], 2 * pt["C"][1] - pt["B"][1])

    def angle(v: str, x: str, y: str) -> float:
        (vx, vy), (ax, ay), (bx, by) = pt[v], pt[x], pt[y]
        t = math.atan2(ay - vy, ax - vx) - math.atan2(by - vy, bx - vx)
        return abs(math.degrees(math.atan2(math.sin(t), math.cos(t))))

    if not math.isclose(angle("A", "B", "C"), a2, abs_tol=1e-6):
        reasons.append(f"the drawn A2 is {angle('A', 'B', 'C'):.3f}°, not {a2}°")
    if not math.isclose(angle("C", "D", "E"), c1, abs_tol=1e-6):
        reasons.append(f"the drawn C1 is {angle('C', 'D', 'E'):.3f}°, not {c1}°")
    a1 = angle("A", "C", "D")
    if not math.isclose(angle("B", "A", "C"), 2 * a1, abs_tol=1e-6):
        reasons.append("the drawn angle B is not twice the drawn A1")
    if not math.isclose(float(p["answer_exterior"]), a1, abs_tol=1e-6):
        reasons.append(f"the answer {p['answer_exterior']} is not the drawn A1")
    if not math.isclose(math.dist(pt["A"], pt["D"]), math.dist(pt["D"], pt["C"])):
        reasons.append("AD and DC are not equal on the drawing")
    numbered = {
        "A1": angle("A", "C", "D"),
        "A2": angle("A", "B", "C"),
        "C1": angle("C", "D", "E"),
        "C2": angle("C", "A", "D"),
        "C3": angle("C", "B", "A"),
    }
    narrow = [k for k, v in numbered.items() if v < 15 - 1e-9]
    if narrow:
        reasons.append(f"the numbered angles {narrow} are too narrow for a numeral")
    return reasons


@in_scope_of(diameter_chord_proportion)
def diameter_chord_proportion_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a circle centre O with a diameter PW and a chord PS, OR ⊥ PS at
    R, PS produced to T, SW meeting OT at V, the ratio on OT and ST in whole units.
    The tutee proves OR : WS = 1 : 2, then finds PT (or RT). In scope when the
    figure is the geometry the text states: P, W and S on the circle with PW a
    diameter, R the foot of the perpendicular from O on PS, T beyond S on PS
    produced, V on both SW and OT, the printed ratio and ST : RS the drawn ones,
    the answer the drawn length in the printed units, and room for the letters —
    checked from the drawn points alone, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    n, st = p["n"], p["st"]
    if not (isinstance(n, int) and isinstance(st, int)) or n < 2 or st < 1:
        return [f"the ratio 1 : {n!r} or ST = {st!r} is not a whole-number given"]
    if p["ratio_form"] not in ("OT", "VT"):
        reasons.append(f"the ratio form {p['ratio_form']!r} is not a named form")
    if p["ask"] not in ("PT", "RT"):
        reasons.append(f"the length asked, {p['ask']!r}, is not a named one")
    pt = {k: (float(x), float(y)) for k, (x, y) in p["pts"].items()}
    o = pt["O"]
    radius = math.dist(o, pt["P"])
    for k in "WS":
        if not math.isclose(math.dist(o, pt[k]), radius, abs_tol=1e-9):
            reasons.append(f"{k} is not on the circle")
    mid = ((pt["P"][0] + pt["W"][0]) / 2, (pt["P"][1] + pt["W"][1]) / 2)
    if not math.isclose(math.dist(mid, o), 0.0, abs_tol=1e-9):
        reasons.append("PW is not a diameter")

    def along(a: str, b: str, x: str) -> float:
        """Where x sits on line ab (0 at a, 1 at b), or raise if it is off it."""
        (ax, ay), (bx, by), (xx, xy) = pt[a], pt[b], pt[x]
        dx, dy = bx - ax, by - ay
        cross = dx * (xy - ay) - dy * (xx - ax)
        if not math.isclose(cross, 0.0, abs_tol=1e-9):
            return math.nan
        return ((xx - ax) * dx + (xy - ay) * dy) / (dx * dx + dy * dy)

    r_at, t_at = along("P", "S", "R"), along("P", "S", "T")
    v_on_sw, v_at = along("S", "W", "V"), along("O", "T", "V")
    if math.isnan(r_at) or not 0 < r_at < 1:
        reasons.append("R is not on the chord PS")
    if math.isnan(t_at) or not t_at > 1:
        reasons.append("T is not on PS produced beyond S")
    if math.isnan(v_on_sw) or not 0 < v_on_sw < 1:
        reasons.append("V is not on SW")
    if math.isnan(v_at) or not 0 < v_at < 1:
        reasons.append("V is not on OT")
    if reasons:
        return reasons
    (ox, oy), (rx, ry), (px, py), (sx, sy) = o, pt["R"], pt["P"], pt["S"]
    if not math.isclose((rx - ox) * (sx - px) + (ry - oy) * (sy - py), 0, abs_tol=1e-9):
        reasons.append("OR is not perpendicular to PS")
    if not math.isclose(v_at, 1 / n, abs_tol=1e-9):
        reasons.append(f"the drawn OV : OT is 1 : {1 / v_at:.4f}, not 1 : {n}")
    rs_drawn = math.dist(pt["R"], pt["S"])
    scale = st / math.dist(pt["S"], pt["T"])  # printed units per layout unit
    rs = rs_drawn * scale
    if not math.isclose(rs, round(rs), abs_tol=1e-6):
        reasons.append(f"RS comes to {rs:.4f} units, not a whole number")
    asked = {"PT": "P", "RT": "R"}.get(p["ask"], "P")
    length = math.dist(pt[asked], pt["T"]) * scale
    if not math.isclose(float(p["answer_length"]), length, abs_tol=1e-6):
        reasons.append(
            f"the answer {p['answer_length']} is not the drawn {p['ask']}, {length:.4f}"
        )
    if rs_drawn / radius < 0.3 - 1e-9:
        reasons.append("RS is too short for the letters at R and S")
    if math.dist(o, pt["T"]) / radius > 2.8:
        reasons.append("T is too far out for the figure's viewport")
    return reasons


@in_scope_of(centre_cyclic_quad_in_x)
def centre_cyclic_quad_in_x_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a circle about O, a cyclic quadrilateral ABCD with the radii OB
    and OD, and Ô₁ (the angle BOD on C's side) and Ĉ as linear expressions in a
    letter. The tutee halves Ô₁ for Â, sets Â + Ĉ = 180° and solves. In scope when
    the givens are whole-number expressions (Ô₁'s x-coefficient even, so Â's are
    whole), the solve gives a positive whole value that is the answer, and the
    drawing is that value: Ô₁, Â and Ĉ measured from the drawn points equal the
    printed expressions at it, the vertices are on the circle in order, and no
    two crowd — checked from the drawn points alone, independently of the
    generator."""
    p = instance.params
    reasons: list[str] = []
    coefs = (p["p"], p["q"], p["r"], p["s"])
    if not all(isinstance(c, int) for c in coefs):
        return [f"the coefficients {coefs!r} are not whole numbers"]
    cp, cq, cr, cs = coefs
    if cp <= 0 or cp % 2 or cr <= 0:
        reasons.append(f"Ô₁'s coefficient {cp} or Ĉ's {cr} is not as printed")
    if p["var"] not in ("x", "y"):
        reasons.append(f"the letter {p['var']!r} is not a named one")
    lab = p["labels"]
    if len(set(lab.values())) != 4 or {"O", "I"} & set(lab.values()):
        reasons.append(f"the letters {lab!r} are not four distinct vertex letters")
    if reasons:
        return reasons
    xs = sympy.Symbol("x")
    sol = sympy.solve(
        sympy.Eq(
            sympy.Rational(cp, 2) * xs + sympy.Rational(cq, 2) + cr * xs + cs, 180
        ),
        xs,
    )
    if len(sol) != 1 or not sol[0].is_integer or sol[0] <= 0:
        return [f"the equation gives {sol!r}, not one positive whole value"]
    x = int(sol[0])
    if sympy.simplify(p["answer"] - x) != 0:
        reasons.append(f"the answer {p['answer']} is not the solved {x}")

    pt = {k: (float(a), float(b)) for k, (a, b) in p["pts"].items()}
    o = pt["O"]
    rad = math.dist(o, pt["B"])
    for k in "ACD":
        if not math.isclose(math.dist(o, pt[k]), rad, rel_tol=1e-9):
            reasons.append(f"{k} is not on the circle")
    pos = {
        k: math.degrees(math.atan2(pt[k][1] - o[1], pt[k][0] - o[0])) for k in "ABCD"
    }
    ccw = [(pos[k] - pos["B"]) % 360 for k in "CDA"]  # from B, either way round
    if ccw not in (sorted(ccw), sorted(ccw, reverse=True)):
        reasons.append("the vertices are not in the order A, B, C, D round the circle")
    ring = sorted([0.0, *ccw])
    gaps = [(ring[(i + 1) % 4] - ring[i]) % 360 for i in range(4)]
    if min(gaps) < 28 - 1e-9:
        reasons.append(f"two vertices are only {min(gaps):.1f}° of arc apart")

    def at(v: str, a: str, b: str) -> float:
        (vx, vy), (ax, ay), (bx, by) = pt[v], pt[a], pt[b]
        u = math.atan2(ay - vy, ax - vx) - math.atan2(by - vy, bx - vx)
        return abs(math.degrees(math.atan2(math.sin(u), math.cos(u))))

    # Ô₁ is BOD on C's side: the arc from B to D that holds C.
    tb, tc, td = (math.atan2(pt[k][1] - o[1], pt[k][0] - o[0]) for k in "BCD")
    sweep = math.degrees((td - tb) % (2 * math.pi))
    c_off = math.degrees((tc - tb) % (2 * math.pi))
    centre = sweep if c_off < sweep else 360 - sweep
    drawn = {"Ô₁": (centre, cp * x + cq), "Â": (at("A", "B", "D"), (cp * x + cq) / 2)}
    drawn["Ĉ"] = (at("C", "B", "D"), cr * x + cs)
    for name, (got, want) in drawn.items():
        if not math.isclose(got, want, abs_tol=1e-6):
            reasons.append(f"the drawn {name} is {got:.4f}°, not the printed {want}°")
    return reasons


@in_scope_of(chord_through_small_circle)
def chord_through_small_circle_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a larger circle about O, a smaller circle on its radius OB as
    diameter, and the larger circle's chord AB cutting the smaller again at M; then
    AB (as √AB²) and one of OM, OB. The tutee names OM̂B = 90° (∠ in semi-circle),
    halves AB for MB (line from centre ⊥ chord) and takes the other of OM, OB by
    Pythagoras. In scope when the right angle is 90° for its reason, the length
    solved from the printed AB² and the given is a positive whole number that is
    the answer, and the drawing is that figure: A and B on the larger circle, M on
    the chord and the smaller circle with OM ⊥ AB, the drawn OM : OB the printed
    ratio, and M neither on O nor crowding B — checked from the drawn points alone,
    independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    ob, om, ab_sq, mode = p["R"], p["a"], p["ab_sq"], p["mode"]
    if not all(isinstance(n, int) and n > 0 for n in (ob, om, ab_sq)):
        return [f"OB, OM, AB² = {ob!r}, {om!r}, {ab_sq!r} are not positive wholes"]
    if mode not in ("OB", "OM"):
        return [f"the mode {mode!r} is not a named one"]
    lab = p["labels"]
    letters = [lab[k] for k in ("A", "B", "M")]
    if len(set(letters)) != 3 or {"O", "I"} & set(letters) or lab["O"] != "O":
        reasons.append(f"the letters {lab!r} are not three distinct point letters")
    if p["answer_right"] != 90 or p["reason_right"] != "angle_in_semicircle":
        reasons.append("the right angle is not 90° (∠ in semi-circle)")
    # MB = ½AB; OB² = OM² + MB², solved for whichever is asked
    mb_sq = sympy.Rational(ab_sq, 4)
    want = sympy.sqrt(om**2 + mb_sq) if mode == "OB" else sympy.sqrt(ob**2 - mb_sq)
    drawn = ob if mode == "OB" else om  # the asked length, as the draw has it
    if not (want.is_integer and want > 0):
        reasons.append(f"the length solved is {want}, not one positive whole value")
    elif want != drawn:
        reasons.append(f"the solved {want} does not fit the drawn OB {ob}, OM {om}")
    if p["answer_length"] != want:
        reasons.append(f"the answer {p['answer_length']} is not the solved {want}")
    pt = {k: (float(x), float(y)) for k, (x, y) in p["pts"].items()}
    o, a, b, m = pt["O"], pt["A"], pt["B"], pt["M"]
    r_big = math.dist(o, b)
    if not math.isclose(math.dist(o, a), r_big, rel_tol=1e-9):
        reasons.append("A is not on the larger circle")
    centre = ((o[0] + b[0]) / 2, (o[1] + b[1]) / 2)
    if not math.isclose(math.dist(centre, m), r_big / 2, rel_tol=1e-9):
        reasons.append("M is not on the smaller circle")
    ab = math.dist(a, b)
    if not math.isclose(math.dist(a, m) + math.dist(m, b), ab, rel_tol=1e-9):
        reasons.append("M is not on the chord AB")
    dot = (m[0] - o[0]) * (b[0] - a[0]) + (m[1] - o[1]) * (b[1] - a[1])
    if abs(dot) > 1e-9 * r_big * ab:
        reasons.append("OM is not perpendicular to AB")
    if not math.isclose(math.dist(o, m) / r_big, om / ob, rel_tol=1e-9):
        reasons.append(f"the drawn OM : OB is not the printed {om} : {ob}")
    if not 0.3 <= om / ob <= 0.9:
        reasons.append(f"OM : OB = {om} : {ob} leaves no label room at O or M")
    return reasons


@in_scope_of(parallelogram_produced_side)
def parallelogram_produced_side_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a parallelogram ABCD with AD produced to E, EB crossing DC at F,
    AB, EB and the ratio AD : DE (or AD : AE). The tutee finds FB or EF by the
    prop theorem (DF ∥ AB), proves △EDF ||| △EAB, and finds DF from it, then FC
    with DC = AB. In scope when the ratio is in lowest terms, both lengths solved
    from the printed numbers are positive wholes that are the answers, and the
    drawing is that figure: ABCD a parallelogram, E on AD produced at the printed
    ratio, F on both DC and EB, the drawn EB : AB the printed one, and room for
    the letters (DF and FC at least 0,2 of AB, AD 0,35, DE 0,3, AE at most 2 AB)
    — checked from the drawn points alone, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    m, n, ab, eb = p["m"], p["n"], p["ab"], p["eb"]
    if not all(isinstance(x, int) and x > 0 for x in (m, n, ab, eb)):
        return [f"m, n, AB, EB = {m!r}, {n!r}, {ab!r}, {eb!r} are not positive wholes"]
    named = (
        p["ratio_form"] in ("DE", "AE")
        and p["prop_ask"] in ("FB", "EF")
        and p["length_ask"] in ("FC", "DF")
    )
    if not named:
        return ["the ratio form or a length asked is not a named one"]
    lab = p["labels"]
    letters = [lab[k] for k in ("A", "B", "C", "D", "E", "F")]
    if len(set(letters)) != 6 or "I" in letters:
        reasons.append(f"the letters {lab!r} are not six distinct point letters")
    if math.gcd(m, n) != 1:
        reasons.append(f"the ratio {m} : {n} is not in lowest terms")
    # DF ∥ AB in △EAB: FB/EB = AD/AE, EF/EB = DE/AE; DF/AB = ED/EA (||| △s)
    ae = m + n
    on_eb = {"FB": Fraction(eb * m, ae), "EF": Fraction(eb * n, ae)}
    df = Fraction(ab * n, ae)
    on_dc = {"DF": df, "FC": ab - df}
    for name, want, key in (
        (p["prop_ask"], on_eb[p["prop_ask"]], "answer_prop"),
        (p["length_ask"], on_dc[p["length_ask"]], "answer_length"),
    ):
        if want.denominator != 1 or want <= 0:
            reasons.append(f"{name} solves to {want}, not one positive whole value")
        elif p[key] != want:
            reasons.append(f"the answer {p[key]} is not the solved {name} = {want}")
    pt = {k: (float(x), float(y)) for k, (x, y) in p["pts"].items()}
    a, b, c, d, e, f = (pt[k] for k in ("A", "B", "C", "D", "E", "F"))
    unit = math.dist(a, b)
    if not (
        math.isclose(a[0] + c[0], b[0] + d[0], abs_tol=1e-9 * unit)
        and math.isclose(a[1] + c[1], b[1] + d[1], abs_tol=1e-9 * unit)
    ):
        reasons.append("ABCD is not a parallelogram")
    ad, de, a_e = math.dist(a, d), math.dist(d, e), math.dist(a, e)
    if not math.isclose(ad + de, a_e, rel_tol=1e-9):
        reasons.append("E is not on AD produced")
    elif not math.isclose(ad / de, m / n, rel_tol=1e-9):
        reasons.append(f"the drawn AD : DE is not the printed {m} : {n}")
    dc, eb_drawn = math.dist(d, c), math.dist(e, b)
    df_d, fc_d = math.dist(d, f), math.dist(f, c)
    if not math.isclose(df_d + fc_d, dc, rel_tol=1e-9):
        reasons.append("F is not on DC")
    if not math.isclose(math.dist(e, f) + math.dist(f, b), eb_drawn, rel_tol=1e-9):
        reasons.append("F is not on EB")
    if not math.isclose(eb_drawn / unit, eb / ab, rel_tol=1e-9):
        reasons.append(f"the drawn EB : AB is not the printed {eb} : {ab}")
    roomy = (
        min(df_d, fc_d) >= 0.2 * unit - 1e-9
        and ad >= 0.35 * unit - 1e-9
        and de >= 0.3 * unit - 1e-9
        and a_e <= 2.0 * unit + 1e-9
    )
    if not roomy:
        reasons.append("the drawn figure leaves no label room at D, E or F")
    return reasons


def _shoelace(*pts: tuple[float, float]) -> float:
    """The unsigned area of the polygon through the points in order."""
    total = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        total += x1 * y2 - x2 * y1
    return abs(total) / 2


@in_scope_of(parallel_lines_ratio_area)
def parallel_lines_ratio_area_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: △ABC with E on BA produced, D and F on BC with AD ∥ EF, G where
    EF cuts AC, and the ratios CF/FB = p/q and CG/GA = m/n. The tutee finds FD/CF
    and BA/EA by the prop theorem and △GCF : GFDA by ½ab sin C. In scope when the
    letters are seven distinct point letters, the ratios are positive wholes in
    lowest terms, and the drawing is that figure: B, D, F, C in that order on BC,
    G inside AC, A between B and E, E, G, F in line with AD ∥ EF, the drawn ratios
    the printed ones, each answer the drawn value (areas by the shoelace formula),
    and room for the letters (CF, FD, DB at least 0,12 of CB; CG, GA a fifth of CA;
    AE from a quarter of AB to 0,9 of it) — checked from the drawn points alone,
    independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    m, n, pp, q = p["m"], p["n"], p["p"], p["q"]
    if not all(isinstance(x, int) and x > 0 for x in (m, n, pp, q)):
        return [f"m, n, p, q = {m!r}, {n!r}, {pp!r}, {q!r} are not positive wholes"]
    lab = p["labels"]
    letters = [lab[k] for k in "ABCDEFG"]
    if len(set(letters)) != 7 or {"I", "O"} & set(letters):
        reasons.append(f"the letters {lab!r} are not seven distinct point letters")
    if math.gcd(m, n) != 1 or math.gcd(pp, q) != 1:
        reasons.append(f"the ratios {pp}/{q} and {m}/{n} are not in lowest terms")
    pt = {k: (float(x), float(y)) for k, (x, y) in p["pts"].items()}
    a, b, c, d, e, f, g = (pt[k] for k in "ABCDEFG")
    ab, cb, ca = math.dist(a, b), math.dist(c, b), math.dist(c, a)
    if _shoelace(a, b, c) < 1e-6 * ab * ab:
        return ["A, B and C are in line"]

    def between(x, y, z) -> bool:  # y strictly inside xz
        return (
            math.isclose(
                math.dist(x, y) + math.dist(y, z), math.dist(x, z), rel_tol=1e-9
            )
            and min(math.dist(x, y), math.dist(y, z)) > 1e-9 * ab
        )

    cf, fd, db = math.dist(c, f), math.dist(f, d), math.dist(d, b)
    if not (between(c, f, b) and between(f, d, b)):
        reasons.append("B, D, F and C are not in that order on BC")
    if not between(c, g, a):
        reasons.append("G is not inside AC")
    if not between(b, a, e):
        reasons.append("E is not on BA produced")
    cross = (g[0] - e[0]) * (f[1] - e[1]) - (g[1] - e[1]) * (f[0] - e[0])
    if abs(cross) > 1e-9 * ab * ab:
        reasons.append("E, G and F are not in line")
    par = (d[0] - a[0]) * (f[1] - e[1]) - (d[1] - a[1]) * (f[0] - e[0])
    if abs(par) > 1e-9 * ab * ab:
        reasons.append("AD is not parallel to EF")
    cg, ga = math.dist(c, g), math.dist(g, a)
    if not math.isclose(cf / math.dist(f, b), pp / q, rel_tol=1e-9):
        reasons.append(f"the drawn CF/FB is not the printed {pp}/{q}")
    if not math.isclose(cg / ga, m / n, rel_tol=1e-9):
        reasons.append(f"the drawn CG/GA is not the printed {m}/{n}")
    drawn = {
        "answer_ratio": fd / cf,
        "answer_produced": ab / math.dist(e, a),
        "answer_area": _shoelace(g, c, f) / _shoelace(g, f, d, a),
    }
    for key, value in drawn.items():
        if not math.isclose(float(p[key]), value, rel_tol=1e-9):
            reasons.append(f"{key} = {p[key]} is not the drawn {value:.6f}")
    ae = math.dist(a, e)
    roomy = (
        min(cf, fd, db) >= 0.12 * cb - 1e-9
        and min(cg, ga) >= 0.2 * ca - 1e-9
        and 0.25 * ab - 1e-9 <= ae <= 0.9 * ab + 1e-9
    )
    if not roomy:
        reasons.append("the drawn figure leaves no label room on BC, AC or AE")
    return reasons


@in_scope_of(cyclic_quad_tangent_proportion)
def cyclic_quad_tangent_proportion_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a cyclic quad WVZR, RW and ZV produced to meet at P, Q on RZ
    produced with PQ ∥ WV, E where WV produced meets ZQ, and the tangent QS. The
    tutee proves five riders by hand; nothing is printed but the letters. In scope
    when the letters are eight distinct point letters and the drawing is that
    figure: W, V, Z, S, R round the circle in that order, W between R and P, V
    between Z and P, Z between R and Q, V between W and E, E between Z and Q,
    PQ ∥ WV, OS ⊥ QS, and room for the letters and numerals (every numbered angle
    at least 14°, P and Q within 3,2 radii of the centre, PW, PV, VE, ZE, EQ, ZS
    and SR at least 0,25 radii) — checked from the drawn points alone,
    independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    lab = p["labels"]
    letters = [lab[k] for k in "WVZRPQES"]
    if len(set(letters)) != 8 or {"I", "O"} & set(letters):
        reasons.append(f"the letters {lab!r} are not eight distinct point letters")
    pt = {k: (float(x), float(y)) for k, (x, y) in p["pts"].items()}
    off = [k for k in "WVZSR" if not math.isclose(math.hypot(*pt[k]), 1.0)]
    if off:
        return reasons + [f"{''.join(off)} not on the circle"]
    turn = [math.degrees(math.atan2(pt[k][1], pt[k][0])) for k in "WVZSR"]
    ahead = [(t - turn[0]) % 360 for t in turn[1:]]
    if ahead != sorted(ahead) or len(set(ahead)) != 4:
        reasons.append("W, V, Z, S and R are not in that order round the circle")

    def between(x: str, y: str, z: str) -> bool:  # y strictly inside xz
        a, b, c = pt[x], pt[y], pt[z]
        return (
            math.isclose(
                math.dist(a, b) + math.dist(b, c), math.dist(a, c), rel_tol=1e-9
            )
            and min(math.dist(a, b), math.dist(b, c)) > 1e-9
        )

    for x, y, z in ("RWP", "ZVP", "RZQ", "WVE", "ZEQ"):
        if not between(x, y, z):
            reasons.append(f"{y} is not between {x} and {z}")

    def cross(a: str, b: str, c: str, d: str) -> float:
        (ax, ay), (bx, by), (cx, cy), (dx, dy) = pt[a], pt[b], pt[c], pt[d]
        return (bx - ax) * (dy - cy) - (by - ay) * (dx - cx)

    if abs(cross("P", "Q", "W", "V")) > 1e-9 * math.dist(pt["P"], pt["Q"]):
        reasons.append("PQ is not parallel to WV")
    (sx, sy), (qx, qy) = pt["S"], pt["Q"]
    if abs(sx * (qx - sx) + sy * (qy - sy)) > 1e-9 * math.dist(pt["S"], pt["Q"]):
        reasons.append("QS is not a tangent at S")
    numbered = [
        ("P", "Q", "V"), ("P", "V", "W"), ("W", "P", "V"), ("W", "V", "R"),
        ("V", "P", "W"), ("V", "W", "Z"), ("R", "W", "Z"), ("R", "Z", "S"),
        ("Z", "Q", "S"), ("Z", "S", "R"), ("Q", "P", "Z"), ("Q", "Z", "S"),
        ("S", "Q", "Z"), ("S", "Z", "R"),
    ]  # fmt: skip
    narrow = [
        f"{a}{v}{b}" for v, a, b in numbered if _ictt_angle(pt[v], pt[a], pt[b]) < 14
    ]
    if narrow:
        reasons.append(f"the numbered angles {narrow} leave no room for the numeral")
    far = [k for k in "PQ" if math.hypot(*pt[k]) > 3.2 + 1e-9]
    if far:
        reasons.append(f"{''.join(far)} more than 3,2 radii from the centre")
    for seg in ("PW", "PV", "VE", "ZE", "EQ", "ZS", "SR"):
        length = math.dist(pt[seg[0]], pt[seg[1]])
        if length < 0.25 - 1e-9:
            reasons.append(f"{seg} is {length:.3f} radii, under 0,25 for the labels")
    return reasons


def _ictt_angle(v, r1, r2) -> float:
    """The angle r1-v-r2 in degrees."""
    a1 = math.atan2(r1[1] - v[1], r1[0] - v[0])
    a2 = math.atan2(r2[1] - v[1], r2[0] - v[0])
    d = abs(math.degrees(a1 - a2)) % 360
    return min(d, 360 - d)


def _ictt_on_line(x, p, q, tol=1e-9) -> bool:
    return abs((q[0] - p[0]) * (x[1] - p[1]) - (q[1] - p[1]) * (x[0] - p[0])) <= tol


def _ictt_between(x, p, q, tol=1e-9) -> bool:
    """x on the segment pq, strictly inside it."""
    return (
        math.isclose(math.dist(p, x) + math.dist(x, q), math.dist(p, q), abs_tol=tol)
        and math.dist(p, x) > tol
        and math.dist(x, q) > tol
    )


@in_scope_of(isosceles_cyclic_two_tangents)
def isosceles_cyclic_two_tangents_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a cyclic quad PQRS with PQ = PR, the tangents at P and R meeting at
    A on QS produced, B where RS produced meets AP, C where PS produced meets AR, M
    where PR cuts QS. The tutee proves Ŝ₂ = Ŝ₃, that SMRC is cyclic, and that RP
    touches the circle PSA at P; nothing is computed. In scope when the drawing is
    that figure, checked from the drawn points alone: P, Q, R, S concyclic and in
    that order round the circle, PQ = PR, AP and AR tangent (perpendicular to the
    radius), S between Q and A, S between R and B and B between P and A, S between
    P and C and C between R and A, M inside both PR and QS; every numbered angle
    at least 15° and every two points at least 0,3 radii apart (room for the
    numerals and letters); eight distinct point letters."""
    p = instance.params
    reasons: list[str] = []
    lab = p["labels"]
    letters = [lab[k] for k in ISOSCELES_TANGENTS_ROLES]
    if len(set(letters)) != 8 or {"I", "O"} & set(letters):
        reasons.append(f"the letters {lab!r} are not eight distinct point letters")
    pt = {k: (float(x), float(y)) for k, (x, y) in p["pts"].items()}
    P, Q, R, S, A, B, C, M = (pt[k] for k in ISOSCELES_TANGENTS_ROLES)
    # The circle through P, Q and R.
    (x1, y1), (x2, y2), (x3, y3) = P, Q, R
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-12:
        return ["P, Q and R are collinear: no circle"]
    s1, s2, s3 = x1**2 + y1**2, x2**2 + y2**2, x3**2 + y3**2
    centre = (
        (s1 * (y2 - y3) + s2 * (y3 - y1) + s3 * (y1 - y2)) / d,
        (s1 * (x3 - x2) + s2 * (x1 - x3) + s3 * (x2 - x1)) / d,
    )
    rad = math.dist(centre, P)
    if not math.isclose(math.dist(centre, S), rad, rel_tol=1e-9):
        reasons.append("S is not on the circle through P, Q and R")
    if not math.isclose(math.dist(P, Q), math.dist(P, R), rel_tol=1e-9):
        reasons.append("PQ is not PR")

    def side(x):  # which side of PR a point is on
        return (R[0] - P[0]) * (x[1] - P[1]) - (R[1] - P[1]) * (x[0] - P[0])

    if side(Q) * side(S) >= 0:
        reasons.append("PQRS is not a quad in that order: S is on Q's side of PR")
    for t, name in ((P, "P"), (R, "R")):
        radius = (t[0] - centre[0], t[1] - centre[1])
        along = (A[0] - t[0], A[1] - t[1])
        dot = radius[0] * along[0] + radius[1] * along[1]
        if abs(dot) > 1e-9 * rad * max(math.hypot(*along), rad):
            reasons.append(f"A{name} is not the tangent at {name}")
    tol = 1e-9 * rad
    if not (_ictt_on_line(A, Q, S, tol) and _ictt_between(S, Q, A, tol)):
        reasons.append("A is not on QS produced")
    if not (_ictt_on_line(B, R, S, tol) and _ictt_between(S, R, B, tol)):
        reasons.append("B is not on RS produced")
    elif not _ictt_between(B, P, A, tol):
        reasons.append("B is not on AP")
    if not (_ictt_on_line(C, P, S, tol) and _ictt_between(S, P, C, tol)):
        reasons.append("C is not on PS produced")
    elif not _ictt_between(C, R, A, tol):
        reasons.append("C is not on AR")
    if not (_ictt_between(M, P, R, tol) and _ictt_between(M, Q, S, tol)):
        reasons.append("M is not where PR cuts QS")
    narrow = [
        f"{v}{num}"
        for v, num, r1, r2 in ISOSCELES_TANGENTS_NUMBERED
        if _ictt_angle(pt[v], pt[r1], pt[r2]) < 15.0
    ]
    if narrow:
        reasons.append(f"the numbered angles {narrow} leave no room for the numeral")
    names = list(ISOSCELES_TANGENTS_ROLES)
    close = [
        a + b
        for i, a in enumerate(names)
        for b in names[i + 1 :]
        if math.dist(pt[a], pt[b]) < 0.3 * rad
    ]
    if close:
        reasons.append(f"the points {close} crowd each other's letters")
    return reasons


@in_scope_of(cyclic_quad_perpendicular_chord)
def cyclic_quad_perpendicular_chord_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a cyclic quad PQRS, the chord QT meeting SR at right angles at V,
    the chords PT and ST, Q̂₂ = RQ̂T in whole degrees and R̂ = Ŝ₁. The tutee finds
    QT̂S with reasons, then proves PQ ∥ SR and that PT is a diameter. In scope when
    the drawing is that figure, checked from the circle points' positions alone
    with V rebuilt as the meet of QT and SR: P, Q, R, T, S in that order round the
    circle, V strictly inside both chords and QV̂S = 90°, the drawn RQ̂T the given,
    QR̂S = PŜR, PQ ∥ SR and PT through the centre (what the riders prove), the
    drawn QT̂S the answer; every numbered angle at least 18° (room for its numeral),
    QV at least 0,8 radii (Q̂₂'s numeral and value clear V's corner), VR at least
    0,35 and VT at least 0,5 (V's numerals clear R and T); six distinct point
    letters, none of them O or I."""
    p = instance.params
    reasons: list[str] = []
    lab = p["labels"]
    letters = [lab[k] for k in "PQRSTV"]
    if len(set(letters)) != 6 or {"I", "O"} & set(letters):
        reasons.append(f"the letters {lab!r} are not six distinct point letters")
    alpha = p["alpha"]
    if not isinstance(alpha, int):
        reasons.append(f"the given {alpha!r} is not a whole number of degrees")
        return reasons
    deg = {k: float(p["pos"][k]) for k in "PQRST"}
    pt = {
        k: (math.cos(math.radians(d)), math.sin(math.radians(d)))
        for k, d in deg.items()
    }
    # clockwise from P, each next point a positive turn further, all within one lap
    turns = [(deg["P"] - deg[k]) % 360.0 for k in "PQRTS"]
    if not all(a < b for a, b in zip(turns, turns[1:])) or turns[-1] <= 0:
        reasons.append("the points are not P, Q, R, T, S in order round the circle")
        return reasons
    (qx, qy), (tx, ty), (sx, sy), (rx, ry) = pt["Q"], pt["T"], pt["S"], pt["R"]
    den = (tx - qx) * (ry - sy) - (ty - qy) * (rx - sx)
    if abs(den) < 1e-12:
        reasons.append("QT and SR are parallel: they never meet")
        return reasons
    # Q + a (T − Q) = S + b (R − S)
    a = ((sx - qx) * (ry - sy) - (sy - qy) * (rx - sx)) / den
    b = ((sx - qx) * (ty - qy) - (sy - qy) * (tx - qx)) / den
    if not (0 < a < 1 and 0 < b < 1):
        reasons.append("QT and SR do not cross inside both chords")
        return reasons
    pt["V"] = (qx + a * (tx - qx), qy + a * (ty - qy))

    def angle(v: str, x: str, y: str) -> float:
        (vx, vy), (ax, ay), (bx, by) = pt[v], pt[x], pt[y]
        u = math.atan2(ay - vy, ax - vx) - math.atan2(by - vy, bx - vx)
        return abs(math.degrees(math.atan2(math.sin(u), math.cos(u))))

    if not math.isclose(angle("V", "Q", "S"), 90.0, abs_tol=1e-6):
        reasons.append("QT does not meet SR at right angles")
    if not math.isclose(angle("Q", "R", "T"), alpha, abs_tol=1e-6):
        reasons.append(
            f"alpha is {alpha}° but the drawing has {angle('Q', 'R', 'T'):.3f}°"
        )
    if not math.isclose(angle("R", "Q", "S"), angle("S", "P", "R"), abs_tol=1e-6):
        reasons.append("R̂ is not Ŝ₁ as drawn")
    pq = (pt["Q"][0] - pt["P"][0], pt["Q"][1] - pt["P"][1])
    if abs(pq[0] * (ry - sy) - pq[1] * (rx - sx)) > 1e-9:
        reasons.append("PQ is not parallel to SR")
    if not math.isclose(math.dist(pt["P"], pt["T"]), 2.0, abs_tol=1e-9):
        reasons.append("PT is not a diameter")
    drawn = angle("T", "Q", "S")
    if not math.isclose(float(p["answer_angle"]), drawn, abs_tol=1e-6):
        reasons.append(
            f"answer_angle is {p['answer_angle']}° but the drawing has {drawn:.3f}°"
        )
    narrow = [
        f"{v}{num}"
        for v, num, r1, r2 in PERPENDICULAR_CHORD_NUMBERED
        if angle(v, r1, r2) < 18.0 - 1e-9
    ]
    if narrow:
        reasons.append(f"the numbered angles {narrow} leave no room for the numeral")
    for seg, least in (("QV", 0.8), ("VR", 0.35), ("VT", 0.5)):
        length = math.dist(pt[seg[0]], pt[seg[1]])
        if length < least - 1e-9:
            reasons.append(f"{seg} is {length:.3f} radii, under {least} for the labels")
    return reasons


@in_scope_of(integers_in_double_inequality)
def integers_in_double_inequality_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: lo < n <= hi or lo <= n < hi, integer bounds. The tutee lists the
    integers between them. In scope when one end is strict and the other inclusive
    (the source's configuration), the least integer is in [-6, 2] and there are 3 to
    7 of them — checked independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    lo, hi = p["lo"], p["hi"]
    if not (isinstance(lo, int) and isinstance(hi, int)):
        reasons.append(f"bounds {lo!r}, {hi!r} are not integers")
        return reasons
    if p["lo_strict"] == p["hi_strict"]:
        reasons.append("both ends have the same sign; the source mixes < and ≤")
    first = lo + 1 if p["lo_strict"] else lo
    last = hi - 1 if p["hi_strict"] else hi
    if not -6 <= first <= 2:
        reasons.append(f"least integer {first} outside [-6, 2]")
    if not 3 <= last - first + 1 <= 7:
        reasons.append(f"{last - first + 1} integers listed, not 3 to 7")
    return reasons


@in_scope_of(monomial_quotient_indices)
def monomial_quotient_indices_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: (x^a y^b) ÷ (x^c y^d) in two different letters. The tutee
    simplifies it. In scope when the indices are integers, a and b are 2 to 9, one of
    c and d is -1 to -5 and the other is 1 to one less than the index above it (the
    source's configuration) — checked independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    first, second = p["letters"]
    if first == second:
        reasons.append(f"both letters are {first!r}")
    indices = [*p["top"], *p["below"]]
    if not all(isinstance(i, int) for i in indices):
        reasons.append(f"indices {indices!r} are not all integers")
        return reasons
    for i in p["top"]:
        if not 2 <= i <= 9:
            reasons.append(f"index {i} on top outside [2, 9]")
    negatives = [i for i in p["below"] if i < 0]
    if len(negatives) != 1:
        reasons.append(f"{len(negatives)} negative indices below, not 1")
    elif not -5 <= negatives[0] <= -1:
        reasons.append(f"negative index {negatives[0]} outside [-5, -1]")
    for a, c in zip(p["top"], p["below"], strict=True):
        if c >= 0 and not 1 <= c < a:
            reasons.append(f"index {c} below is not 1 to one less than {a} above")
    return reasons


@in_scope_of(factorise_by_grouping)
def factorise_by_grouping_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: px + pq + sxy + sqy. The tutee factorises it completely. In scope
    when p is 2 to 6, s and q are nonzero and at most 6 in size, and p and s share
    no factor (else the whole expression has one, and (x + q)(p + sy) is not
    complete) — checked independently of the generator."""
    p, q, s = (instance.params[k] for k in ("p", "q", "s"))
    reasons: list[str] = []
    if not all(isinstance(v, int) for v in (p, q, s)):
        reasons.append(f"p, q, s = {p!r}, {q!r}, {s!r} are not all integers")
        return reasons
    if not 2 <= p <= 6:
        reasons.append(f"p = {p} outside [2, 6]")
    for name, v in (("q", q), ("s", s)):
        if not 1 <= abs(v) <= 6:
            reasons.append(f"{name} = {v} not ±1 to ±6")
    common = [d for d in range(2, 7) if p % d == 0 and s % d == 0]
    if common:
        reasons.append(f"p = {p} and s = {s} share the factor {common[0]}")
    return reasons


@in_scope_of(algebraic_fraction_simplify)
def algebraic_fraction_simplify_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: (ap² + acp)/(bp² − br²). The tutee factorises top and bottom and
    cancels. In scope when a is 2 to 9 and b is 2 to 6 (a number to take out on
    each side, as in the source), r is 1 to 9 and c is r or −r, so one bracket
    cancels — checked independently of the generator."""
    a, b, r, c = (instance.params[k] for k in ("a", "b", "r", "c"))
    reasons: list[str] = []
    if not all(isinstance(v, int) for v in (a, b, r, c)):
        reasons.append(f"a, b, r, c = {a!r}, {b!r}, {r!r}, {c!r} are not all integers")
        return reasons
    if not 2 <= a <= 9:
        reasons.append(f"a = {a} outside [2, 9]")
    if not 2 <= b <= 6:
        reasons.append(f"b = {b} outside [2, 6]")
    if not 1 <= r <= 9:
        reasons.append(f"r = {r} outside [1, 9]")
    if abs(c) != r:
        reasons.append(f"c = {c} is not ±r, so no bracket cancels")
    return reasons


@in_scope_of(fraction_equation_cross_multiply)
def fraction_equation_cross_multiply_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a y/(b y + c) = p/q. The tutee clears both denominators and solves
    the linear equation left. In scope when a and b are 2 to 9, c is a nonzero
    integer from −9 to 9, p/q is a proper fraction in lowest terms with q from 2 to
    9, and the letter does not cancel (qa ≠ pb), so there is one solution —
    checked independently of the generator."""
    a, b, c, p, q = (instance.params[k] for k in ("a", "b", "c", "p", "q"))
    reasons: list[str] = []
    if not all(isinstance(v, int) for v in (a, b, c, p, q)):
        reasons.append(
            f"a, b, c, p, q = {a!r}, {b!r}, {c!r}, {p!r}, {q!r} not integers"
        )
        return reasons
    if not 2 <= a <= 9:
        reasons.append(f"a = {a} outside [2, 9]")
    if not 2 <= b <= 9:
        reasons.append(f"b = {b} outside [2, 9]")
    if c == 0 or abs(c) > 9:
        reasons.append(f"c = {c} is not a nonzero integer in [-9, 9]")
    if not (2 <= q <= 9 and 1 <= p < q):
        reasons.append(f"p/q = {p}/{q} is not proper with q in [2, 9]")
    elif math.gcd(p, q) != 1:
        reasons.append(f"p/q = {p}/{q} is not in lowest terms")
    if q * a == p * b:
        reasons.append(f"q·a = p·b = {q * a}: the letter cancels, no solution")
    return reasons


@in_scope_of(root_formula_substitute_rearrange)
def root_formula_substitute_rearrange_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: y = √(k u² x), with values for u and x. The tutee substitutes for
    y, then makes x the subject. In scope when the three letters are distinct, k is
    1 to 5, u's value is 2 to 12, and x's value is 2 to 400 with k·x a perfect
    square, so y comes out whole — checked independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    if len({p["y"], p["u"], p["x"]}) != 3:
        reasons.append(f"letters {p['y']}, {p['u']}, {p['x']} are not distinct")
    k, uv, xv = p["k"], p["u_val"], p["x_val"]
    if not all(isinstance(v, int) for v in (k, uv, xv)):
        reasons.append(f"k, u, x = {k!r}, {uv!r}, {xv!r} are not all integers")
        return reasons
    if not 1 <= k <= 5:
        reasons.append(f"k = {k} outside [1, 5]")
    if not 2 <= uv <= 12:
        reasons.append(f"u = {uv} outside [2, 12]")
    if not 2 <= xv <= 400:
        reasons.append(f"x = {xv} outside [2, 400]")
    elif k > 0 and sympy.sqrt(k * xv).is_Integer is not True:
        reasons.append(f"k·x = {k * xv} is not a perfect square: y is a surd")
    return reasons


@in_scope_of(venn_two_set_counts)
def venn_two_set_counts_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: n(ℰ), the count outside A and B, n(A) and n(B). The tutee finds
    the overlap, then one set only. In scope when the printed counts are whole and
    fit one diagram: the overlap they imply, n(A) + n(B) − (n(ℰ) − outside), is
    neither negative nor more than either total, and the regions are in the draw's
    ranges (each only region 0 to 12, the overlap 0 to 10, the outside 0 to 9) —
    checked independently of the generator."""
    p = instance.params
    n, out, na, nb = p["n_total"], p["none"], p["n_a"], p["n_b"]
    reasons: list[str] = []
    if not all(isinstance(v, int) for v in (n, out, na, nb)):
        reasons.append(f"counts {n!r}, {out!r}, {na!r}, {nb!r} are not all integers")
        return reasons
    both = na + nb - (n - out)
    if not 0 <= both <= min(na, nb):
        reasons.append(f"the overlap {both} does not fit n(A) = {na}, n(B) = {nb}")
        return reasons
    for name, v, top in (
        ("A only", na - both, 12),
        ("B only", nb - both, 12),
        ("the overlap", both, 10),
        ("outside", out, 9),
    ):
        if not 0 <= v <= top:
            reasons.append(f"{name} = {v} outside [0, {top}]")
    if p["only"] not in ("a", "b"):
        reasons.append(f"only = {p['only']!r} names neither set")
    return reasons


@in_scope_of(fraction_tree_complete)
def fraction_tree_complete_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a period of n days and three fractions — a first event, and a
    second event after it happens and after it does not. The tutee finds the
    expected count, completes the tree and adds the two paths to the second event.
    In scope when each fraction is strictly between 0 and 1 with a denominator of
    at most 10 (each branch can happen), and n is a whole 10 to 120 days with
    n times the first chance whole (a count of days) — checked independently of
    the generator."""
    g = instance.params
    reasons = []
    for key in ("p", "q1", "q2"):
        v = sympy.nsimplify(g.get(key))
        if not (v.is_Rational and 0 < v < 1 and v.q <= 10):
            reasons.append(f"{key} = {v!r} is not a fraction in (0, 1) over 2..10")
    n = g.get("n")
    if not (isinstance(n, int) and 10 <= n <= 120):
        reasons.append(f"n = {n!r} is not a whole 10..120 days")
    elif not reasons and (n * sympy.nsimplify(g["p"])).q != 1:
        reasons.append(f"{n} × p = {n * g['p']} is not a whole count of days")
    return reasons


@in_scope_of(segment_length_perpendicular)
def segment_length_perpendicular_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: points A, B and P. The tutee finds AB's length and the line
    perpendicular to AB through P. In scope when every coordinate is an integer
    from −10 to 10 and AB is neither vertical nor horizontal (so AB and its
    perpendicular both have a gradient) — checked independently of the
    generator."""
    g = instance.params
    reasons = []
    for key in ("A", "B", "P"):
        pt = g.get(key)
        ok = isinstance(pt, (tuple, list)) and len(pt) == 2
        if not (ok and all(isinstance(v, int) and -10 <= v <= 10 for v in pt)):
            reasons.append(f"{key} = {pt!r} is not an integer point in −10..10")
    if not reasons:
        (ax, ay), (bx, by) = g["A"], g["B"]
        if ax == bx:
            reasons.append("AB is vertical: it has no gradient")
        if ay == by:
            reasons.append("AB is horizontal: its perpendicular has no gradient")
    return reasons


@in_scope_of(linear_function_range)
def linear_function_range_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f(x) = ax + b and a domain of three values. The tutee lists the
    range. In scope when a is a nonzero integer in [-9, 9] (a constant f is not the
    source's linear function), b an integer in [-10, 10] and the domain three
    distinct integers in [-5, 5] — checked independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    a, b, domain = p["a"], p["b"], p["domain"]
    if not (isinstance(a, int) and isinstance(b, int)):
        reasons.append(f"a = {a!r}, b = {b!r} are not integers")
        return reasons
    if a == 0:
        reasons.append("a is 0, so f is constant")
    elif not -9 <= a <= 9:
        reasons.append(f"a = {a} outside [-9, 9]")
    if not -10 <= b <= 10:
        reasons.append(f"b = {b} outside [-10, 10]")
    if len(domain) != 3 or len(set(domain)) != 3:
        reasons.append(f"domain {domain!r} is not three distinct values")
    if not all(isinstance(x, int) and -5 <= x <= 5 for x in domain):
        reasons.append(f"domain {domain!r} has a value outside the integers -5..5")
    return reasons


@in_scope_of(speed_time_decelerate)
def speed_time_decelerate_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a speed-time graph, v m/s from 0 to t1 s, then a straight line
    to rest at t2 s. The tutee finds the deceleration and the distance. In scope
    when v is an integer 4 to 20, t1 5 to 20, t2 - t1 2 to 8, and v(t2 - t1) is
    even so the distance is whole (the source's kind of number) — checked
    independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    v, t1, t2 = p["v"], p["t1"], p["t2"]
    if not all(isinstance(n, int) for n in (v, t1, t2)):
        reasons.append(f"v, t1, t2 = {v!r}, {t1!r}, {t2!r} are not integers")
        return reasons
    if not 4 <= v <= 20:
        reasons.append(f"speed {v} outside 4 to 20")
    if not 5 <= t1 <= 20:
        reasons.append(f"constant speed for {t1} s, not 5 to 20")
    if not 2 <= t2 - t1 <= 8:
        reasons.append(f"slowing for {t2 - t1} s, not 2 to 8")
    elif v * (t2 - t1) % 2:
        reasons.append("the triangle's area is a half: the distance is not whole")
    return reasons


@in_scope_of(lines_region_draw)
def lines_region_draw_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a grid from 0 to 8, the lines y = mx and x + y = c, and three
    inequalities. The tutee draws the lines and labels the region. In scope when m
    is an integer 1 to 4 and c 2 to 8 (so x + y = c meets both axes on the grid),
    the grid point printed in the memo lies on y = mx and on the grid, and some
    point of the grid satisfies all three inequalities strictly (the region has
    area) — checked on a quarter-unit mesh, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    m, c = p["m"], p["c"]
    if not all(isinstance(n, int) for n in (m, c)):
        reasons.append(f"m, c = {m!r}, {c!r} are not integers")
        return reasons
    if not 1 <= m <= 4:
        reasons.append(f"gradient {m} outside 1 to 4")
    if not 2 <= c <= 8:
        reasons.append(f"x + y = {c}: an intercept is off the 0 to 8 grid")
    k, mk = p["through"]
    if mk != m * k or not (0 < k <= 8 and 0 < mk <= 8):
        reasons.append(f"({k}, {mk}) is not a grid point of y = {m}x")

    def inside(x: sympy.Rational, y: sympy.Rational) -> bool:
        wedge = (y > 0 and y < m * x) if p["below"] else (x > 0 and y > m * x)
        band = x + y > c if p["beyond"] else x + y < c
        return wedge and band

    mesh = [sympy.Rational(i, 4) for i in range(1, 32)]
    if not any(inside(x, y) for x in mesh for y in mesh):
        reasons.append("no point of the grid satisfies all three inequalities")
    return reasons


@in_scope_of(quadrilateral_two_triangles)
def quadrilateral_two_triangles_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the quadrilateral ABCD of two triangles on AC, with AB, BC
    (right-angled at B), AD and angle DAC. The tutee finds angle BAC, BD and the
    distance from D to AC. In scope when the three sides are whole centimetres 5
    to 20 and the angle a whole number of degrees 20 to 80, and angle BAD (BAC +
    DAC) is under 180°, so BD crosses a quadrilateral rather than a reflex corner
    at A — checked in floats, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    sides = {k: p[k] for k in ("ab", "bc", "ad")}
    if not all(isinstance(v, int) and not isinstance(v, bool) for v in sides.values()):
        return [f"sides {sides} are not whole centimetres"]
    if not isinstance(p["dac"], int):
        return [f"angle DAC = {p['dac']!r} is not a whole number of degrees"]
    for k, v in sides.items():
        if not 5 <= v <= 20:
            reasons.append(f"{k.upper()} = {v} cm outside 5 to 20")
    if not 20 <= p["dac"] <= 80:
        reasons.append(f"angle DAC = {p['dac']}° outside 20° to 80°")
    bad = math.degrees(math.atan(p["bc"] / p["ab"])) + p["dac"]
    if bad >= 180:
        reasons.append(f"angle BAD = {bad:.1f}°: A is a reflex corner")
    return reasons


@in_scope_of(interest_simple_compound)
def interest_simple_compound_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: an amount in two equal halves, one at s% simple and one at c%
    compound interest for n years, a target for the compound half, and a separate
    principal that grows to a printed whole-dollar value in N years. The tutee
    finds both values, the percentage increase, the years to pass the target and
    the rate. In scope when each half is a whole number of hundreds of dollars
    $1000 to $5000; s and c are 1% to 6% in half percents; n is 2 to 15; the
    target is a whole number of hundreds above the half and at most double it;
    the separate principal is $1000 to $10 000 in hundreds, N is 5 to 20, and the
    printed value is whole dollars implying a rate of 1% to 8% (with a cent's
    room either side) — checked in fractions, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    ints = ("half", "n", "target", "b_principal", "b_years", "b_amount")
    bad = [k for k in ints if not isinstance(p[k], int) or isinstance(p[k], bool)]
    if bad:
        return [f"{', '.join(bad)} not whole numbers"]
    half, target = p["half"], p["target"]
    if half % 100 or not 1000 <= half <= 5000:
        reasons.append(f"half ${half} not hundreds from $1000 to $5000")
    for key in ("s", "c"):
        rate = Fraction(str(p[key]))
        if (2 * rate).denominator != 1 or not 1 <= rate <= 6:
            reasons.append(f"{key} = {rate}% not 1% to 6% in half percents")
    if not 2 <= p["n"] <= 15:
        reasons.append(f"n = {p['n']} years outside 2 to 15")
    if target % 100 or not half < target <= 2 * half:
        reasons.append(f"target ${target} not hundreds above ${half} up to double")
    bp, by, ba = p["b_principal"], p["b_years"], p["b_amount"]
    if bp % 100 or not 1000 <= bp <= 10000:
        reasons.append(f"principal ${bp} not hundreds from $1000 to $10 000")
    if not 5 <= by <= 20:
        reasons.append(f"N = {by} years outside 5 to 20")
    growth = (ba / bp) ** (1 / by) - 1
    if not 0.0099 <= growth <= 0.0801:
        reasons.append(f"${bp} to ${ba} in {by} years is {100 * growth:.3f}% a year")
    return reasons


@in_scope_of(bounds_greatest_speed)
def bounds_greatest_speed_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a walk's distance to the nearest 100 m and its time to the
    nearest minute. The tutee finds the greatest possible average speed. In scope
    when the distance is 2.0 to 15.0 km to 1 decimal place and the minutes a whole
    number giving a pace of 3 to 6 km/h — checked in fractions, independently of
    the generator."""
    p = instance.params
    tenths = Fraction(str(p["distance"])) * 10
    minutes = p["minutes"]
    if tenths.denominator != 1:
        return [f"distance {p['distance']} km not to 1 decimal place"]
    if not isinstance(minutes, int) or isinstance(minutes, bool):
        return [f"time {minutes!r} not a whole number of minutes"]
    reasons: list[str] = []
    if not 20 <= tenths <= 150:
        reasons.append(f"distance {p['distance']} km outside 2.0 to 15.0")
    pace = tenths / 10 / Fraction(minutes, 60)
    if not 3 <= pace <= 6:
        reasons.append(f"pace {float(pace):.2f} km/h outside 3 to 6")
    return reasons


@in_scope_of(triangle_area_sine)
def triangle_area_sine_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: two sides a and b, the angle x between them and the area. The
    tutee finds sin x. In scope when the sides are whole centimetres, 5 to 20,
    and the area a whole number of cm² with 0 < sin x ≤ 1, i.e. 1 ≤ area ≤ ½ab
    — checked independently of the generator."""
    p = instance.params
    reasons = []
    a, b, area = p.get("a"), p.get("b"), p.get("area")
    for name, v in (("a", a), ("b", b), ("area", area)):
        if not isinstance(v, int) or isinstance(v, bool):
            reasons.append(f"{name} = {v!r} is not a whole number")
    if reasons:
        return reasons
    for name, v in (("a", a), ("b", b)):
        if not 5 <= v <= 20:
            reasons.append(f"side {name} = {v} outside 5 to 20 cm")
    if area < 1:
        reasons.append(f"area {area} is not positive")
    if 2 * area > a * b:
        reasons.append(f"area {area} exceeds half of {a} x {b}: sin x > 1")
    return reasons


@in_scope_of(prism_equilateral_surface)
def prism_equilateral_surface_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a prism's length and the side of its equilateral cross-section.
    The tutee finds the total surface area. In scope when the side is a whole
    number of centimetres from 2 to 15 and the length from 5 to 40 — checked
    independently of the generator."""
    p = instance.params
    reasons = []
    for name, lo, hi in (("side", 2, 15), ("length", 5, 40)):
        v = p.get(name)
        if not isinstance(v, int) or isinstance(v, bool):
            reasons.append(f"{name} = {v!r} is not a whole number")
        elif not lo <= v <= hi:
            reasons.append(f"{name} = {v} outside {lo} to {hi} cm")
    return reasons


@in_scope_of(cuboid_spheres_left)
def cuboid_spheres_left_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a metal cuboid's volume and the sides of its base, then a count
    of spheres and their radius. The tutee finds the height, then the metal left
    over. In scope when the base is whole centimetres 4 to 15 each way and the
    height they leave a whole number 2 to 12; the radius 0.20 to 0.99 cm to 2
    decimal places; the count a multiple of ten from 10; and the spheres take less
    than the whole cuboid — checked in fractions and floats, independently of the
    generator."""
    p = instance.params
    reasons = []
    for name in ("volume", "length", "width", "count"):
        v = p.get(name)
        if not isinstance(v, int) or isinstance(v, bool):
            reasons.append(f"{name} = {v!r} is not a whole number")
    if reasons:
        return reasons
    for name in ("length", "width"):
        if not 4 <= p[name] <= 15:
            reasons.append(f"base side {name} = {p[name]} outside 4 to 15 cm")
    height = Fraction(p["volume"], p["length"] * p["width"])
    if height.denominator != 1 or not 2 <= height <= 12:
        reasons.append(f"height {height} is not a whole number from 2 to 12 cm")
    radius = Fraction(str(p["radius"]))
    if (radius * 100).denominator != 1:
        reasons.append(f"radius {radius} is not to 2 decimal places")
    elif not Fraction(20, 100) <= radius <= Fraction(99, 100):
        reasons.append(f"radius {float(radius)} outside 0.20 to 0.99 cm")
    if p["count"] < 10 or p["count"] % 10:
        reasons.append(f"count {p['count']} is not a multiple of ten from 10")
    used = p["count"] * 4 / 3 * math.pi * float(radius) ** 3
    if used >= p["volume"]:
        reasons.append(f"the spheres take {used:.1f} cm³ of {p['volume']}: none left")
    return reasons


@in_scope_of(map_bearing_back)
def map_bearing_back_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a map drawn to true size, two villages on it and its scale. The
    tutee finds the actual distance, measures a bearing and works out the bearing
    back. In scope when the scale is a whole 1 to 10 km to the centimetre; the
    line on the map a whole number of millimetres, 60 to 110 (long enough to
    measure, short enough to print across a page); and the bearing a whole 91° to
    170° (Q below and right of P, the line back 10° clear of Q's north line) —
    checked independently of the generator."""
    p = instance.params
    reasons = []
    for name, lo, hi in (("scale", 1, 10), ("map_mm", 60, 110), ("bearing", 91, 170)):
        v = p.get(name)
        if not isinstance(v, int) or isinstance(v, bool):
            reasons.append(f"{name} = {v!r} is not a whole number")
        elif not lo <= v <= hi:
            reasons.append(f"{name} = {v} outside {lo} to {hi}")
    return reasons


@in_scope_of(triangle_construct_sss)
def triangle_construct_sss_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: one side of a triangle, PQ, printed to size, and the other two
    sides' lengths. The tutee constructs the triangle. In scope when all three
    are whole centimetres, PQ 6 to 10 and QR and PR 5 to 12, and each is shorter
    than the other two together (a triangle, not a line) — checked independently
    of the generator."""
    p = instance.params
    reasons = []
    for name, lo, hi in (("pq", 6, 10), ("qr", 5, 12), ("pr", 5, 12)):
        v = p.get(name)
        if not isinstance(v, int) or isinstance(v, bool):
            reasons.append(f"{name} = {v!r} is not a whole number")
        elif not lo <= v <= hi:
            reasons.append(f"{name} = {v} outside {lo} to {hi} cm")
    if reasons:
        return reasons
    sides = sorted((p["pq"], p["qr"], p["pr"]))
    if sides[2] >= sides[0] + sides[1]:
        reasons.append(f"sides {sides} make no triangle: the longest is too long")
    return reasons


@in_scope_of(grouped_mean_estimate)
def grouped_mean_estimate_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the heights of 100 students in four classes, with their
    frequencies. The tutee estimates the mean from the classes' mid-values. In
    scope when the five boundaries are whole centimetres, rising, the first 90 to
    140 in tens, the last at most 200 and each width 5 to 50 in fives, and the
    four frequencies are positive whole numbers summing to 100 — checked
    independently of the generator."""
    p = instance.params
    bounds, freqs = p.get("bounds"), p.get("freqs")
    reasons = []
    if not isinstance(bounds, list) or len(bounds) != 5:
        return [f"bounds = {bounds!r} is not five boundaries"]
    if not isinstance(freqs, list) or len(freqs) != 4:
        return [f"freqs = {freqs!r} is not four frequencies"]
    if any(not isinstance(b, int) or isinstance(b, bool) for b in bounds):
        return [f"bounds = {bounds!r} are not all whole numbers"]
    if bounds[0] not in range(90, 141, 10):
        reasons.append(f"first boundary {bounds[0]} not 90 to 140 in tens")
    if bounds[-1] > 200:
        reasons.append(f"last boundary {bounds[-1]} above 200 cm")
    for lo, hi in zip(bounds, bounds[1:]):
        if hi - lo not in range(5, 51, 5):
            reasons.append(f"class {lo} to {hi}: width not 5 to 50 in fives")
    if any(not isinstance(f, int) or isinstance(f, bool) or f < 1 for f in freqs):
        reasons.append(f"freqs = {freqs!r} are not all positive whole numbers")
    elif sum(freqs) != 100:
        reasons.append(f"frequencies sum to {sum(freqs)}, not 100")
    return reasons


@in_scope_of(triangle_vectors_collinear)
def triangle_vectors_collinear_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: triangle OAB with OA = a and OB = b, M on OB with OM : MB
    given and N on AB with BN : NA given, then MQ along MN extended. The tutee
    finds AN and MN and shows Q is on OA extended. In scope when each ratio is two
    whole numbers 1 to 5 in lowest terms, and the line MN meets OA's line beyond
    A: with M a fraction s of the way up OB and N a fraction t of the way from B
    to A, that is s + t > 1 (at s + t = 1, MN is parallel to OA) — checked
    independently of the generator."""
    p = instance.params
    reasons = []
    for name in ("om", "mb", "bn", "na"):
        v = p.get(name)
        if not isinstance(v, int) or isinstance(v, bool) or not 1 <= v <= 5:
            reasons.append(f"{name} = {v!r} is not a whole number 1 to 5")
    if reasons:
        return reasons
    for x, y in (("om", "mb"), ("bn", "na")):
        if math.gcd(p[x], p[y]) != 1:
            reasons.append(f"{x} : {y} = {p[x]} : {p[y]} is not in lowest terms")
    s = Fraction(p["om"], p["om"] + p["mb"])
    t = Fraction(p["bn"], p["bn"] + p["na"])
    if s + t <= 1:
        reasons.append(f"MN does not meet OA beyond A (s + t = {s + t})")
    return reasons


@in_scope_of(power_rule_unknowns)
def power_rule_unknowns_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: y = a x^p + q x^m and its derivative, with p and q unknown.
    The tutee finds p and q. In scope when a is 2 to 5, p 2 to 12, m and q 2 to
    9, all whole numbers, and p differs from m (else y's two terms are one power
    and the derivative cannot tell them apart) — checked independently of the
    generator."""
    params = instance.params
    reasons = []
    for name, lo, hi in (("a", 2, 5), ("p", 2, 12), ("m", 2, 9), ("q", 2, 9)):
        v = params.get(name)
        if not isinstance(v, int) or isinstance(v, bool) or not lo <= v <= hi:
            reasons.append(f"{name} = {v!r} is not a whole number {lo} to {hi}")
    if not reasons and params["p"] == params["m"]:
        reasons.append(f"p = m = {params['m']}: y's two terms are one power")
    return reasons


@in_scope_of(line_curve_meet_2dp)
def line_curve_meet_2dp_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the line y = mx + k and the curve y = x^2 + px + q. The tutee
    finds the two points where they meet, to 2 dp. In scope when m is -3 to 3, k
    and p -5 to 5 and q -9 to 9, all whole numbers, and the line crosses the
    curve twice: x^2 + (p - m)x + (q - k) = 0 has a positive discriminant —
    checked independently of the generator."""
    params = instance.params
    reasons = []
    for name, lo, hi in (("m", -3, 3), ("k", -5, 5), ("p", -5, 5), ("q", -9, 9)):
        v = params.get(name)
        if not isinstance(v, int) or isinstance(v, bool) or not lo <= v <= hi:
            reasons.append(f"{name} = {v!r} is not a whole number {lo} to {hi}")
    if reasons:
        return reasons
    m, k, p, q = (params[n] for n in ("m", "k", "p", "q"))
    if (p - m) ** 2 - 4 * (q - k) <= 0:
        reasons.append("the line does not cross the curve at two points")
    return reasons
