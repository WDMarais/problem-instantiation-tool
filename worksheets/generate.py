#!/usr/bin/env python3
"""
Minimal HTML worksheet generator.

Usage (from project root):
    .venv/bin/python worksheets/generate.py 10
    .venv/bin/python worksheets/generate.py 10 --seed 42 --title "Revision: Quadratics"
    .venv/bin/python worksheets/generate.py 10 --per-page 3 --output out.html

Extensibility:
  - Add a problem type: write template_<id>(params, detail) -> ProblemCard in
    its topic module under worksheets/templates/, then register a
    WorksheetEntry for it in PROBLEMS (REGISTRY and TEMPLATES derive from it).
  - The card types (ProblemCard, SubPart, WorksheetEntry) live in
    worksheets/cards.py; formatting helpers shared across topics live in
    worksheets/templates/_format.py.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import os
import random
import subprocess
import sys
import tempfile
import time
from functools import partial
from pathlib import Path
from typing import Iterator

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from content.problems.analytic_geometry_acd import problem as analytic_geometry_acd
from content.problems.analytic_geometry_srt import problem as analytic_geometry_srt
from content.problems.analytic_geometry_triangle import (
    problem as analytic_geometry_triangle,
)
from content.problems.angle_between_lines import angle_between_lines
from content.problems.arith_series_term_sum_sigma import arith_series_term_sum_sigma
from content.problems.arithmetic_sequence import (
    find_missing as arith_find_missing,
)
from content.problems.arithmetic_sequence import (
    find_n as arith_find_n,
)
from content.problems.arithmetic_sequence import (
    find_term as arith_find_term,
)
from content.problems.arithmetic_sequence import (
    from_two_terms as arith_from_two_terms,
)
from content.problems.arithmetic_sequence import (
    next_terms as arith_next_terms,
)
from content.problems.arithmetic_sequence import (
    nth_term_formula as arith_nth_term_formula,
)
from content.problems.box_whisker_in_x import box_whisker_in_x
from content.problems.circle_diameter_tangent import circle_diameter_tangent
from content.problems.circle_equation import circle_equation
from content.problems.circle_from_graph import circle_from_graph
from content.problems.circle_geometry_angle_chase import (
    problem as circle_geometry_angle_chase,
)
from content.problems.circle_tangent import circle_tangent
from content.problems.circle_tangent_chain import problem as circle_tangent_chain
from content.problems.circumcentre import circumcentre
from content.problems.common_tangent_parabolas import common_tangent_parabolas
from content.problems.compound_periodic import (
    appreciation,
    compound_amount,
    compound_principal,
    compound_rate,
)
from content.problems.concavity_inflection import concavity_inflection
from content.problems.counting_arrangements import (
    counting_all,
    counting_not_together,
    counting_together,
)
from content.problems.cubic_double_root import cubic_double_root
from content.problems.cubic_graph_analysis import cubic_graph_analysis
from content.problems.cubic_level_model import cubic_level_model
from content.problems.cubic_shared_analysis import cubic_shared_analysis
from content.problems.cubic_stationary_points import cubic_stationary_points
from content.problems.cyclic_quad_opposite_angles import (
    problem as cyclic_quad_opposite_angles,
)
from content.problems.depreciation import (
    depreciation_amount,
    depreciation_rate,
    depreciation_rate_ratio,
    depreciation_to_zero,
)
from content.problems.derivative_first_principles import derivative_first_principles
from content.problems.derivative_polynomial import derivative_polynomial
from content.problems.derivative_rules import (
    derivative_rules,
    derivative_rules_rational_power,
)
from content.problems.derivative_surd_product import derivative_surd_product
from content.problems.digit_count_exactly_one import digit_count_exactly_one
from content.problems.discriminant_nature import discriminant_nature
from content.problems.exponent_laws import (
    exponent_algebraic_simplify,
    exponent_variable_simplify,
)
from content.problems.exponent_simplify_constant import exponent_simplify_constant
from content.problems.exponential_common_base import exponential_common_base
from content.problems.exponential_equation import (
    exponential_equation,
    exponential_equation_split,
)
from content.problems.exponential_from_graph import exponential_from_graph
from content.problems.exponential_inverse import exponential_inverse
from content.problems.factorise_skills import (
    factorise_constraints,
    factorise_enumerate,
    factorise_sign_case,
)
from content.problems.finance import (
    effective_rate,
    lump_plus_annuity,
    simple_interest,
)
from content.problems.future_value_annuity import (
    fv_annuity_amount,
    fv_annuity_deposit,
    fv_annuity_n,
)
from content.problems.game_expected_payout import game_expected_payout
from content.problems.geometric_sequence import (
    find_missing as geo_find_missing,
)
from content.problems.geometric_sequence import (
    find_n as geo_find_n,
)
from content.problems.geometric_sequence import (
    find_term as geo_find_term,
)
from content.problems.geometric_sequence import (
    from_two_terms as geo_from_two_terms,
)
from content.problems.geometric_sequence import (
    next_terms as geo_next_terms,
)
from content.problems.geometric_sequence import (
    nth_term_formula as geo_nth_term_formula,
)
from content.problems.grouped_mean_solve import grouped_mean_solve
from content.problems.grouped_ogive import grouped_ogive
from content.problems.home_loan_term_total import home_loan_term_total
from content.problems.hyperbola_and_line import hyperbola_and_line
from content.problems.hyperbola_from_features import hyperbola_from_features
from content.problems.hyperbola_from_graph import hyperbola_from_graph
from content.problems.hyperbola_properties import hyperbola_properties
from content.problems.inclination_angle import inclination_angle
from content.problems.independent_events import (
    independent_decide,
    independent_intersection,
    independent_union,
)
from content.problems.line_equation import line_equation
from content.problems.line_from_graph import line_from_graph
from content.problems.linear_equation import problem as linear_add_pos_problem
from content.problems.linear_equations import (
    linear_double_inequality,
    linear_expand,
    linear_literal,
    linear_rational,
    simultaneous_2x2,
)
from content.problems.mean_stddev import mean_stddev
from content.problems.monic_factorise import problem as monic_factorise_problem
from content.problems.motion_calculus import motion_calculus
from content.problems.nominal_effective import (
    effective_to_nominal,
    nominal_to_effective,
)
from content.problems.nonlinear_simultaneous import (
    nonlinear_simultaneous,
    nonlinear_simultaneous_conic,
)
from content.problems.optimisation_solve import optimisation_solve
from content.problems.outfit_counting import outfit_counting
from content.problems.parabola_and_exponential import parabola_and_exponential
from content.problems.parabola_and_line import parabola_and_line
from content.problems.parabola_from_graph import parabola_from_graph
from content.problems.parabola_from_turning_point import parabola_from_turning_point
from content.problems.parabola_properties import parabola_properties
from content.problems.parallel_lines_circle import parallel_lines_circle
from content.problems.parallelogram_angles import (
    parallelogram_alternate,
    parallelogram_cointerior,
    parallelogram_opposite,
)
from content.problems.perpendicular_foot import perpendicular_foot
from content.problems.premium_increase_analysis import premium_increase_analysis
from content.problems.present_value_annuity import (
    pv_annuity_amount,
    pv_annuity_n,
    pv_annuity_payment,
    pv_annuity_total_interest,
)
from content.problems.prob_mutually_exclusive import prob_mutually_exclusive
from content.problems.probability_venn import (
    prob_count_intersection,
    prob_venn_intersection,
)
from content.problems.quad_pattern_in_x import quad_pattern_in_x
from content.problems.quadratic_formula import quadratic_formula
from content.problems.quadratic_inequality import quadratic_inequality
from content.problems.quadratic_roots import problem as quadratic_factor_problem
from content.problems.quadratic_sequence import (
    consecutive_diff as quad_consecutive_diff,
)
from content.problems.quadratic_sequence import (
    find_n as quad_find_n,
)
from content.problems.quadratic_sequence import (
    find_term as quad_find_term,
)
from content.problems.quadratic_sequence import (
    next_terms as quad_next_terms,
)
from content.problems.quadratic_sequence import (
    nth_term_formula as quad_nth_term_formula,
)
from content.problems.quadratic_sequence import (
    shift_negative as quad_shift_negative,
)
from content.problems.regression_line import regression_line
from content.problems.rform_skills import (
    rform_find_phi,
    rform_find_R,
    rform_match_coefficients,
    rform_solve,
)
from content.problems.sequence_classification import (
    identify_sequence_type,
    possible_sequence_types,
)
from content.problems.series import (
    arithmetic_series_sum,
    geometric_series_finite,
    geometric_series_infinite,
)
from content.problems.series import (
    find_n_from_sum as arith_series_find_n,
)
from content.problems.series import (
    sigma_evaluate as arith_series_sigma,
)
from content.problems.sinusoid_and_tan import sinusoid_and_tan
from content.problems.slow_clock_series import slow_clock_series
from content.problems.started_block_charge import started_block_charge
from content.problems.statistics_grouped import problem as stats_grouped
from content.problems.statistics_one_var import problem as stats_one_var
from content.problems.surd_equation import surd_equation
from content.problems.surd_identity_coefficients import surd_identity_coefficients
from content.problems.tangent_chord_angle_chase import (
    problem as tangent_chord_angle_chase,
)
from content.problems.tangent_line import tangent_line
from content.problems.three_event_venn import three_event_venn
from content.problems.tree_probability import (
    tree_draw_both,
    tree_draw_one_each,
    tree_total_probability,
)
from content.problems.triangle_angles import (
    triangle_angle_sum,
    triangle_exterior,
    triangle_isosceles,
)
from content.problems.trig import (
    trig_cast_ratios,
    trig_equation,
    trig_special_angles,
)
from content.problems.trig_3d_tower import problem as trig_3d_tower
from content.problems.trig_given_ratio import trig_given_ratio
from content.problems.trig_graph_analysis import trig_graph_analysis
from content.problems.trig_graph_properties import (
    trig_graph_amplitude,
    trig_graph_decreasing,
    trig_graph_range,
    trig_graph_solve,
)
from content.problems.trig_simplify import (
    trig_simplify_product,
    trig_simplify_reduce,
)
from content.problems.trig_sum_to_product import trig_sum_to_product
from content.problems.zero_product_rule import (
    atomic_shuffled_n,
    zero_product_atomic,
    zero_product_extension,
    zero_product_standard,
)
from content.renderers.katex_static import inline_style, prerender_body
from content.scope_predicates import PREDICATES
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.exceptions import ScopeViolationError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import Problem
from worksheets.cards import (
    ProblemCard,
    WorksheetEntry,
)
from worksheets.templates.algebra import (
    template_discriminant_nature,
    template_factorise_constraints,
    template_factorise_enumerate,
    template_factorise_sign_case,
    template_linear_add_pos,
    template_linear_double_inequality,
    template_linear_expand,
    template_linear_literal,
    template_linear_rational,
    template_monic_factorise,
    template_nonlinear_simultaneous,
    template_nonlinear_simultaneous_conic,
    template_quadratic_factor,
    template_quadratic_formula,
    template_quadratic_inequality,
    template_simultaneous_2x2,
    template_surd_equation,
    template_surd_identity_coefficients,
    template_zero_product_atomic,
    template_zero_product_extension,
    template_zero_product_standard,
)
from worksheets.templates.analytic_geometry import (
    template_analytic_geometry_acd,
    template_analytic_geometry_srt,
    template_analytic_geometry_triangle,
    template_angle_between_lines,
    template_circle_diameter_tangent,
    template_circle_equation,
    template_circle_tangent,
    template_circle_tangent_chain,
    template_circumcentre,
    template_inclination_angle,
    template_line_equation,
    template_parallel_lines_circle,
    template_perpendicular_foot,
)
from worksheets.templates.calculus import (
    template_common_tangent_parabolas,
    template_concavity_inflection,
    template_cubic_double_root,
    template_cubic_graph_analysis,
    template_cubic_level_model,
    template_cubic_shared_analysis,
    template_cubic_stationary_points,
    template_derivative_first_principles,
    template_derivative_polynomial,
    template_derivative_rules,
    template_derivative_rules_rational_power,
    template_derivative_surd_product,
    template_motion_calculus,
    template_optimisation_solve,
    template_tangent_line,
)
from worksheets.templates.euclidean_geometry import (
    template_circle_geometry_angle_chase,
    template_cyclic_quad_opposite_angles,
    template_parallelogram_alternate,
    template_parallelogram_cointerior,
    template_parallelogram_opposite,
    template_tangent_chord_angle_chase,
    template_triangle_angle_sum,
    template_triangle_exterior,
    template_triangle_isosceles,
)
from worksheets.templates.exponents import (
    template_exponent_algebraic_simplify,
    template_exponent_simplify_constant,
    template_exponent_variable_simplify,
    template_exponential_common_base,
    template_exponential_equation,
)
from worksheets.templates.finance import (
    template_appreciation,
    template_compound_amount,
    template_compound_principal,
    template_compound_rate,
    template_depreciation_amount,
    template_depreciation_rate,
    template_depreciation_rate_ratio,
    template_depreciation_to_zero,
    template_effective_rate,
    template_effective_to_nominal,
    template_fv_annuity_amount,
    template_fv_annuity_deposit,
    template_fv_annuity_n,
    template_home_loan_term_total,
    template_lump_plus_annuity,
    template_nominal_to_effective,
    template_pv_annuity_amount,
    template_pv_annuity_n,
    template_pv_annuity_payment,
    template_pv_annuity_total_interest,
    template_simple_interest,
)
from worksheets.templates.functions import (
    template_circle_from_graph,
    template_exponential_from_graph,
    template_exponential_inverse,
    template_hyperbola_and_line,
    template_hyperbola_from_features,
    template_hyperbola_from_graph,
    template_hyperbola_properties,
    template_line_from_graph,
    template_parabola_and_exponential,
    template_parabola_and_line,
    template_parabola_from_graph,
    template_parabola_from_turning_point,
    template_parabola_properties,
)
from worksheets.templates.probability import (
    template_counting_all,
    template_counting_not_together,
    template_counting_together,
    template_digit_count_exactly_one,
    template_game_expected_payout,
    template_independent_decide,
    template_independent_intersection,
    template_independent_union,
    template_outfit_counting,
    template_prob_count_intersection,
    template_prob_mutually_exclusive,
    template_prob_venn_intersection,
    template_three_event_venn,
    template_tree_draw_both,
    template_tree_draw_one_each,
    template_tree_total_probability,
)
from worksheets.templates.sequences import (
    template_arith_find_missing,
    template_arith_find_n,
    template_arith_find_term,
    template_arith_from_two_terms,
    template_arith_next_terms,
    template_arith_nth_term_formula,
    template_arith_series_find_n,
    template_arith_series_sigma,
    template_arith_series_sum,
    template_arith_series_term_sum_sigma,
    template_geo_find_missing,
    template_geo_find_n,
    template_geo_find_term,
    template_geo_from_two_terms,
    template_geo_next_terms,
    template_geo_nth_term_formula,
    template_geo_series_finite,
    template_geo_series_infinite,
    template_identify_sequence_type,
    template_possible_sequence_types,
    template_quad_consecutive_diff,
    template_quad_find_n,
    template_quad_find_term,
    template_quad_next_terms,
    template_quad_nth_term_formula,
    template_quad_pattern_in_x,
    template_quad_shift_negative,
    template_slow_clock_series,
)
from worksheets.templates.statistics import (
    template_box_whisker_in_x,
    template_grouped_mean_solve,
    template_grouped_ogive,
    template_mean_stddev,
    template_premium_increase_analysis,
    template_regression_line,
    template_started_block_charge,
    template_stats_grouped,
    template_stats_one_var,
)
from worksheets.templates.trigonometry import (
    template_rform_find_phi,
    template_rform_find_R,
    template_rform_match_coefficients,
    template_rform_solve,
    template_sinusoid_and_tan,
    template_trig_3d_tower,
    template_trig_cast_ratios,
    template_trig_equation,
    template_trig_given_ratio,
    template_trig_graph_amplitude,
    template_trig_graph_analysis,
    template_trig_graph_decreasing,
    template_trig_graph_range,
    template_trig_graph_solve,
    template_trig_simplify_product,
    template_trig_simplify_reduce,
    template_trig_special_angles,
    template_trig_sum_to_product,
)

# ── registry ──────────────────────────────────────────────────────────────────


def _unlabeled_variant(problem, new_id: str):
    """A solving problem re-registered under a new id with its type word withheld
    from the prompt. Same generator, same verifier — only the instruction changes
    (via a labeled=False template), so the student must classify before solving."""
    return Problem(
        id=new_id,
        type_id=problem.type_id,
        name=f"{problem.name} (type unlabelled)",
        artifact_type=problem.artifact_type,
        problem_spec=problem.problem_spec,
        verifier_spec=problem.verifier_spec,
    )


arith_nth_unlabeled = _unlabeled_variant(
    arith_nth_term_formula, "arith_seq_nth_term_unlabeled"
)
geo_nth_unlabeled = _unlabeled_variant(
    geo_nth_term_formula, "geo_seq_nth_term_unlabeled"
)
arith_find_term_unlabeled = _unlabeled_variant(
    arith_find_term, "arith_seq_find_term_unlabeled"
)
geo_find_term_unlabeled = _unlabeled_variant(
    geo_find_term, "geo_seq_find_term_unlabeled"
)
quad_nth_unlabeled = _unlabeled_variant(
    quad_nth_term_formula, "quad_seq_nth_term_unlabeled"
)


PROBLEMS: dict[str, WorksheetEntry] = {
    identify_sequence_type.id: WorksheetEntry(
        problem=identify_sequence_type,
        template=template_identify_sequence_type,
    ),
    possible_sequence_types.id: WorksheetEntry(
        problem=possible_sequence_types,
        template=template_possible_sequence_types,
    ),
    arith_nth_unlabeled.id: WorksheetEntry(
        problem=arith_nth_unlabeled,
        template=partial(template_arith_nth_term_formula, labeled=False),
    ),
    geo_nth_unlabeled.id: WorksheetEntry(
        problem=geo_nth_unlabeled,
        template=partial(template_geo_nth_term_formula, labeled=False),
    ),
    arith_find_term_unlabeled.id: WorksheetEntry(
        problem=arith_find_term_unlabeled,
        template=partial(template_arith_find_term, labeled=False),
    ),
    geo_find_term_unlabeled.id: WorksheetEntry(
        problem=geo_find_term_unlabeled,
        template=partial(template_geo_find_term, labeled=False),
    ),
    quad_nth_unlabeled.id: WorksheetEntry(
        problem=quad_nth_unlabeled,
        template=partial(template_quad_nth_term_formula, labeled=False),
    ),
    arith_nth_term_formula.id: WorksheetEntry(
        problem=arith_nth_term_formula,
        template=template_arith_nth_term_formula,
    ),
    arith_find_term.id: WorksheetEntry(
        problem=arith_find_term,
        template=template_arith_find_term,
    ),
    arith_find_n.id: WorksheetEntry(
        problem=arith_find_n,
        template=template_arith_find_n,
    ),
    arith_find_missing.id: WorksheetEntry(
        problem=arith_find_missing,
        template=template_arith_find_missing,
    ),
    arith_next_terms.id: WorksheetEntry(
        problem=arith_next_terms,
        template=template_arith_next_terms,
    ),
    geo_nth_term_formula.id: WorksheetEntry(
        problem=geo_nth_term_formula,
        template=template_geo_nth_term_formula,
    ),
    geo_find_term.id: WorksheetEntry(
        problem=geo_find_term,
        template=template_geo_find_term,
    ),
    arithmetic_series_sum.id: WorksheetEntry(
        problem=arithmetic_series_sum,
        template=template_arith_series_sum,
    ),
    geometric_series_finite.id: WorksheetEntry(
        problem=geometric_series_finite,
        template=template_geo_series_finite,
    ),
    geometric_series_infinite.id: WorksheetEntry(
        problem=geometric_series_infinite,
        template=template_geo_series_infinite,
    ),
    arith_from_two_terms.id: WorksheetEntry(
        problem=arith_from_two_terms,
        template=template_arith_from_two_terms,
    ),
    geo_from_two_terms.id: WorksheetEntry(
        problem=geo_from_two_terms,
        template=template_geo_from_two_terms,
    ),
    geo_find_missing.id: WorksheetEntry(
        problem=geo_find_missing,
        template=template_geo_find_missing,
    ),
    geo_find_n.id: WorksheetEntry(
        problem=geo_find_n,
        template=template_geo_find_n,
    ),
    geo_next_terms.id: WorksheetEntry(
        problem=geo_next_terms,
        template=template_geo_next_terms,
    ),
    quad_next_terms.id: WorksheetEntry(
        problem=quad_next_terms,
        template=template_quad_next_terms,
    ),
    quad_nth_term_formula.id: WorksheetEntry(
        problem=quad_nth_term_formula,
        template=template_quad_nth_term_formula,
    ),
    quad_find_term.id: WorksheetEntry(
        problem=quad_find_term,
        template=template_quad_find_term,
    ),
    quad_find_n.id: WorksheetEntry(
        problem=quad_find_n,
        template=template_quad_find_n,
    ),
    quad_consecutive_diff.id: WorksheetEntry(
        problem=quad_consecutive_diff,
        template=template_quad_consecutive_diff,
    ),
    quad_shift_negative.id: WorksheetEntry(
        problem=quad_shift_negative,
        template=template_quad_shift_negative,
    ),
    quad_pattern_in_x.id: WorksheetEntry(
        problem=quad_pattern_in_x,
        template=template_quad_pattern_in_x,
    ),
    slow_clock_series.id: WorksheetEntry(
        problem=slow_clock_series,
        template=template_slow_clock_series,
    ),
    arith_series_term_sum_sigma.id: WorksheetEntry(
        problem=arith_series_term_sum_sigma,
        template=template_arith_series_term_sum_sigma,
    ),
    arith_series_find_n.id: WorksheetEntry(
        problem=arith_series_find_n,
        template=template_arith_series_find_n,
    ),
    arith_series_sigma.id: WorksheetEntry(
        problem=arith_series_sigma,
        template=template_arith_series_sigma,
    ),
    monic_factorise_problem.id: WorksheetEntry(
        problem=monic_factorise_problem,
        template=template_monic_factorise,
    ),
    factorise_constraints.id: WorksheetEntry(
        problem=factorise_constraints,
        template=template_factorise_constraints,
    ),
    factorise_sign_case.id: WorksheetEntry(
        problem=factorise_sign_case,
        template=template_factorise_sign_case,
    ),
    factorise_enumerate.id: WorksheetEntry(
        problem=factorise_enumerate,
        template=template_factorise_enumerate,
    ),
    zero_product_atomic.id: WorksheetEntry(
        problem=zero_product_atomic,
        template=template_zero_product_atomic,
        sequence_fn=atomic_shuffled_n,
    ),
    zero_product_standard.id: WorksheetEntry(
        problem=zero_product_standard,
        template=template_zero_product_standard,
    ),
    zero_product_extension.id: WorksheetEntry(
        problem=zero_product_extension,
        template=template_zero_product_extension,
    ),
    trig_graph_amplitude.id: WorksheetEntry(
        problem=trig_graph_amplitude,
        template=template_trig_graph_amplitude,
    ),
    trig_graph_range.id: WorksheetEntry(
        problem=trig_graph_range,
        template=template_trig_graph_range,
    ),
    trig_graph_decreasing.id: WorksheetEntry(
        problem=trig_graph_decreasing,
        template=template_trig_graph_decreasing,
    ),
    trig_graph_solve.id: WorksheetEntry(
        problem=trig_graph_solve,
        template=template_trig_graph_solve,
    ),
    rform_match_coefficients.id: WorksheetEntry(
        problem=rform_match_coefficients,
        template=template_rform_match_coefficients,
    ),
    rform_find_R.id: WorksheetEntry(
        problem=rform_find_R,
        template=template_rform_find_R,
    ),
    rform_find_phi.id: WorksheetEntry(
        problem=rform_find_phi,
        template=template_rform_find_phi,
    ),
    rform_solve.id: WorksheetEntry(
        problem=rform_solve,
        template=template_rform_solve,
    ),
    # ── trigonometry family (ladder 9) ──
    trig_cast_ratios.id: WorksheetEntry(
        problem=trig_cast_ratios,
        template=template_trig_cast_ratios,
    ),
    trig_equation.id: WorksheetEntry(
        problem=trig_equation,
        template=template_trig_equation,
    ),
    trig_special_angles.id: WorksheetEntry(
        problem=trig_special_angles,
        template=template_trig_special_angles,
    ),
    parallelogram_cointerior.id: WorksheetEntry(
        problem=parallelogram_cointerior,
        template=template_parallelogram_cointerior,
    ),
    parallelogram_opposite.id: WorksheetEntry(
        problem=parallelogram_opposite,
        template=template_parallelogram_opposite,
    ),
    parallelogram_alternate.id: WorksheetEntry(
        problem=parallelogram_alternate,
        template=template_parallelogram_alternate,
    ),
    triangle_angle_sum.id: WorksheetEntry(
        problem=triangle_angle_sum,
        template=template_triangle_angle_sum,
    ),
    triangle_isosceles.id: WorksheetEntry(
        problem=triangle_isosceles,
        template=template_triangle_isosceles,
    ),
    triangle_exterior.id: WorksheetEntry(
        problem=triangle_exterior,
        template=template_triangle_exterior,
    ),
    simple_interest.id: WorksheetEntry(
        problem=simple_interest,
        template=template_simple_interest,
    ),
    effective_rate.id: WorksheetEntry(
        problem=effective_rate,
        template=template_effective_rate,
    ),
    lump_plus_annuity.id: WorksheetEntry(
        problem=lump_plus_annuity,
        template=template_lump_plus_annuity,
    ),
    compound_amount.id: WorksheetEntry(
        problem=compound_amount,
        template=template_compound_amount,
    ),
    compound_principal.id: WorksheetEntry(
        problem=compound_principal,
        template=template_compound_principal,
    ),
    compound_rate.id: WorksheetEntry(
        problem=compound_rate,
        template=template_compound_rate,
    ),
    appreciation.id: WorksheetEntry(
        problem=appreciation,
        template=template_appreciation,
    ),
    nominal_to_effective.id: WorksheetEntry(
        problem=nominal_to_effective,
        template=template_nominal_to_effective,
    ),
    effective_to_nominal.id: WorksheetEntry(
        problem=effective_to_nominal,
        template=template_effective_to_nominal,
    ),
    fv_annuity_amount.id: WorksheetEntry(
        problem=fv_annuity_amount,
        template=template_fv_annuity_amount,
    ),
    fv_annuity_deposit.id: WorksheetEntry(
        problem=fv_annuity_deposit,
        template=template_fv_annuity_deposit,
    ),
    fv_annuity_n.id: WorksheetEntry(
        problem=fv_annuity_n,
        template=template_fv_annuity_n,
    ),
    pv_annuity_amount.id: WorksheetEntry(
        problem=pv_annuity_amount,
        template=template_pv_annuity_amount,
    ),
    pv_annuity_payment.id: WorksheetEntry(
        problem=pv_annuity_payment,
        template=template_pv_annuity_payment,
    ),
    pv_annuity_n.id: WorksheetEntry(
        problem=pv_annuity_n,
        template=template_pv_annuity_n,
    ),
    pv_annuity_total_interest.id: WorksheetEntry(
        problem=pv_annuity_total_interest,
        template=template_pv_annuity_total_interest,
    ),
    home_loan_term_total.id: WorksheetEntry(
        problem=home_loan_term_total,
        template=template_home_loan_term_total,
    ),
    depreciation_amount.id: WorksheetEntry(
        problem=depreciation_amount,
        template=template_depreciation_amount,
    ),
    depreciation_rate.id: WorksheetEntry(
        problem=depreciation_rate,
        template=template_depreciation_rate,
    ),
    depreciation_rate_ratio.id: WorksheetEntry(
        problem=depreciation_rate_ratio,
        template=template_depreciation_rate_ratio,
    ),
    depreciation_to_zero.id: WorksheetEntry(
        problem=depreciation_to_zero,
        template=template_depreciation_to_zero,
    ),
    # ── linear-equation family (ladder 1) ──
    linear_add_pos_problem.id: WorksheetEntry(
        problem=linear_add_pos_problem,
        template=template_linear_add_pos,
    ),
    linear_expand.id: WorksheetEntry(
        problem=linear_expand,
        template=template_linear_expand,
    ),
    linear_literal.id: WorksheetEntry(
        problem=linear_literal,
        template=template_linear_literal,
    ),
    linear_rational.id: WorksheetEntry(
        problem=linear_rational,
        template=template_linear_rational,
    ),
    linear_double_inequality.id: WorksheetEntry(
        problem=linear_double_inequality,
        template=template_linear_double_inequality,
    ),
    simultaneous_2x2.id: WorksheetEntry(
        problem=simultaneous_2x2,
        template=template_simultaneous_2x2,
    ),
    # ── quadratics family (ladder 2) ──
    quadratic_factor_problem.id: WorksheetEntry(
        problem=quadratic_factor_problem,
        template=template_quadratic_factor,
    ),
    quadratic_inequality.id: WorksheetEntry(
        problem=quadratic_inequality,
        template=template_quadratic_inequality,
    ),
    discriminant_nature.id: WorksheetEntry(
        problem=discriminant_nature,
        template=template_discriminant_nature,
    ),
    surd_identity_coefficients.id: WorksheetEntry(
        problem=surd_identity_coefficients,
        template=template_surd_identity_coefficients,
    ),
    surd_equation.id: WorksheetEntry(
        problem=surd_equation,
        template=template_surd_equation,
    ),
    nonlinear_simultaneous.id: WorksheetEntry(
        problem=nonlinear_simultaneous,
        template=template_nonlinear_simultaneous,
    ),
    nonlinear_simultaneous_conic.id: WorksheetEntry(
        problem=nonlinear_simultaneous_conic,
        template=template_nonlinear_simultaneous_conic,
    ),
    # ── exponents & surds family (ladder 10) ──
    exponent_variable_simplify.id: WorksheetEntry(
        problem=exponent_variable_simplify,
        template=template_exponent_variable_simplify,
    ),
    exponent_algebraic_simplify.id: WorksheetEntry(
        problem=exponent_algebraic_simplify,
        template=template_exponent_algebraic_simplify,
    ),
    exponent_simplify_constant.id: WorksheetEntry(
        problem=exponent_simplify_constant,
        template=template_exponent_simplify_constant,
    ),
    trig_simplify_reduce.id: WorksheetEntry(
        problem=trig_simplify_reduce,
        template=template_trig_simplify_reduce,
    ),
    trig_simplify_product.id: WorksheetEntry(
        problem=trig_simplify_product,
        template=template_trig_simplify_product,
    ),
    exponential_common_base.id: WorksheetEntry(
        problem=exponential_common_base,
        template=template_exponential_common_base,
    ),
    quadratic_formula.id: WorksheetEntry(
        problem=quadratic_formula,
        template=template_quadratic_formula,
    ),
    exponential_equation.id: WorksheetEntry(
        problem=exponential_equation,
        template=template_exponential_equation,
    ),
    exponential_equation_split.id: WorksheetEntry(
        problem=exponential_equation_split,
        template=template_exponential_equation,
    ),
    # ── functions & graphs family (W3 renderer) ──
    parabola_from_graph.id: WorksheetEntry(
        problem=parabola_from_graph,
        template=template_parabola_from_graph,
    ),
    parabola_from_turning_point.id: WorksheetEntry(
        problem=parabola_from_turning_point,
        template=template_parabola_from_turning_point,
    ),
    hyperbola_from_graph.id: WorksheetEntry(
        problem=hyperbola_from_graph,
        template=template_hyperbola_from_graph,
    ),
    hyperbola_properties.id: WorksheetEntry(
        problem=hyperbola_properties,
        template=template_hyperbola_properties,
    ),
    hyperbola_from_features.id: WorksheetEntry(
        problem=hyperbola_from_features,
        template=template_hyperbola_from_features,
    ),
    parabola_properties.id: WorksheetEntry(
        problem=parabola_properties,
        template=template_parabola_properties,
    ),
    hyperbola_and_line.id: WorksheetEntry(
        problem=hyperbola_and_line,
        template=template_hyperbola_and_line,
    ),
    parabola_and_exponential.id: WorksheetEntry(
        problem=parabola_and_exponential,
        template=template_parabola_and_exponential,
    ),
    parabola_and_line.id: WorksheetEntry(
        problem=parabola_and_line,
        template=template_parabola_and_line,
    ),
    exponential_inverse.id: WorksheetEntry(
        problem=exponential_inverse,
        template=template_exponential_inverse,
    ),
    line_from_graph.id: WorksheetEntry(
        problem=line_from_graph,
        template=template_line_from_graph,
    ),
    circle_from_graph.id: WorksheetEntry(
        problem=circle_from_graph,
        template=template_circle_from_graph,
    ),
    exponential_from_graph.id: WorksheetEntry(
        problem=exponential_from_graph,
        template=template_exponential_from_graph,
    ),
    counting_all.id: WorksheetEntry(
        problem=counting_all,
        template=template_counting_all,
    ),
    counting_together.id: WorksheetEntry(
        problem=counting_together,
        template=template_counting_together,
    ),
    counting_not_together.id: WorksheetEntry(
        problem=counting_not_together,
        template=template_counting_not_together,
    ),
    independent_intersection.id: WorksheetEntry(
        problem=independent_intersection,
        template=template_independent_intersection,
    ),
    independent_union.id: WorksheetEntry(
        problem=independent_union,
        template=template_independent_union,
    ),
    independent_decide.id: WorksheetEntry(
        problem=independent_decide,
        template=template_independent_decide,
    ),
    prob_venn_intersection.id: WorksheetEntry(
        problem=prob_venn_intersection,
        template=template_prob_venn_intersection,
    ),
    prob_count_intersection.id: WorksheetEntry(
        problem=prob_count_intersection,
        template=template_prob_count_intersection,
    ),
    tree_total_probability.id: WorksheetEntry(
        problem=tree_total_probability,
        template=template_tree_total_probability,
    ),
    tree_draw_both.id: WorksheetEntry(
        problem=tree_draw_both,
        template=template_tree_draw_both,
    ),
    tree_draw_one_each.id: WorksheetEntry(
        problem=tree_draw_one_each,
        template=template_tree_draw_one_each,
    ),
    prob_mutually_exclusive.id: WorksheetEntry(
        problem=prob_mutually_exclusive,
        template=template_prob_mutually_exclusive,
    ),
    game_expected_payout.id: WorksheetEntry(
        problem=game_expected_payout,
        template=template_game_expected_payout,
    ),
    digit_count_exactly_one.id: WorksheetEntry(
        problem=digit_count_exactly_one,
        template=template_digit_count_exactly_one,
    ),
    outfit_counting.id: WorksheetEntry(
        problem=outfit_counting,
        template=template_outfit_counting,
    ),
    three_event_venn.id: WorksheetEntry(
        problem=three_event_venn,
        template=template_three_event_venn,
    ),
    # ── statistics family (ladder 6) ──
    grouped_mean_solve.id: WorksheetEntry(
        problem=grouped_mean_solve,
        template=template_grouped_mean_solve,
    ),
    mean_stddev.id: WorksheetEntry(
        problem=mean_stddev,
        template=template_mean_stddev,
    ),
    premium_increase_analysis.id: WorksheetEntry(
        problem=premium_increase_analysis,
        template=template_premium_increase_analysis,
    ),
    stats_one_var.id: WorksheetEntry(
        problem=stats_one_var,
        template=template_stats_one_var,
    ),
    stats_grouped.id: WorksheetEntry(
        problem=stats_grouped,
        template=template_stats_grouped,
    ),
    regression_line.id: WorksheetEntry(
        problem=regression_line,
        template=template_regression_line,
    ),
    grouped_ogive.id: WorksheetEntry(
        problem=grouped_ogive,
        template=template_grouped_ogive,
    ),
    box_whisker_in_x.id: WorksheetEntry(
        problem=box_whisker_in_x,
        template=template_box_whisker_in_x,
    ),
    started_block_charge.id: WorksheetEntry(
        problem=started_block_charge,
        template=template_started_block_charge,
    ),
    trig_given_ratio.id: WorksheetEntry(
        problem=trig_given_ratio,
        template=template_trig_given_ratio,
    ),
    trig_graph_analysis.id: WorksheetEntry(
        problem=trig_graph_analysis,
        template=template_trig_graph_analysis,
    ),
    sinusoid_and_tan.id: WorksheetEntry(
        problem=sinusoid_and_tan,
        template=template_sinusoid_and_tan,
    ),
    trig_sum_to_product.id: WorksheetEntry(
        problem=trig_sum_to_product,
        template=template_trig_sum_to_product,
    ),
    # ── analytic geometry family (ladder 7) ──
    analytic_geometry_srt.id: WorksheetEntry(
        problem=analytic_geometry_srt,
        template=template_analytic_geometry_srt,
    ),
    analytic_geometry_acd.id: WorksheetEntry(
        problem=analytic_geometry_acd,
        template=template_analytic_geometry_acd,
    ),
    circle_diameter_tangent.id: WorksheetEntry(
        problem=circle_diameter_tangent,
        template=template_circle_diameter_tangent,
    ),
    parallel_lines_circle.id: WorksheetEntry(
        problem=parallel_lines_circle,
        template=template_parallel_lines_circle,
    ),
    circle_tangent_chain.id: WorksheetEntry(
        problem=circle_tangent_chain,
        template=template_circle_tangent_chain,
    ),
    trig_3d_tower.id: WorksheetEntry(
        problem=trig_3d_tower,
        template=template_trig_3d_tower,
    ),
    circle_geometry_angle_chase.id: WorksheetEntry(
        problem=circle_geometry_angle_chase,
        template=template_circle_geometry_angle_chase,
    ),
    tangent_chord_angle_chase.id: WorksheetEntry(
        problem=tangent_chord_angle_chase,
        template=template_tangent_chord_angle_chase,
    ),
    cyclic_quad_opposite_angles.id: WorksheetEntry(
        problem=cyclic_quad_opposite_angles,
        template=template_cyclic_quad_opposite_angles,
    ),
    analytic_geometry_triangle.id: WorksheetEntry(
        problem=analytic_geometry_triangle,
        template=template_analytic_geometry_triangle,
    ),
    angle_between_lines.id: WorksheetEntry(
        problem=angle_between_lines,
        template=template_angle_between_lines,
    ),
    line_equation.id: WorksheetEntry(
        problem=line_equation,
        template=template_line_equation,
    ),
    circle_equation.id: WorksheetEntry(
        problem=circle_equation,
        template=template_circle_equation,
    ),
    circle_tangent.id: WorksheetEntry(
        problem=circle_tangent,
        template=template_circle_tangent,
    ),
    inclination_angle.id: WorksheetEntry(
        problem=inclination_angle,
        template=template_inclination_angle,
    ),
    perpendicular_foot.id: WorksheetEntry(
        problem=perpendicular_foot,
        template=template_perpendicular_foot,
    ),
    circumcentre.id: WorksheetEntry(
        problem=circumcentre,
        template=template_circumcentre,
    ),
    # ── calculus family (ladder 8) ──
    derivative_first_principles.id: WorksheetEntry(
        problem=derivative_first_principles,
        template=template_derivative_first_principles,
    ),
    derivative_rules.id: WorksheetEntry(
        problem=derivative_rules,
        template=template_derivative_rules,
    ),
    derivative_rules_rational_power.id: WorksheetEntry(
        problem=derivative_rules_rational_power,
        template=template_derivative_rules_rational_power,
    ),
    derivative_polynomial.id: WorksheetEntry(
        problem=derivative_polynomial,
        template=template_derivative_polynomial,
    ),
    derivative_surd_product.id: WorksheetEntry(
        problem=derivative_surd_product,
        template=template_derivative_surd_product,
    ),
    common_tangent_parabolas.id: WorksheetEntry(
        problem=common_tangent_parabolas,
        template=template_common_tangent_parabolas,
    ),
    cubic_shared_analysis.id: WorksheetEntry(
        problem=cubic_shared_analysis,
        template=template_cubic_shared_analysis,
    ),
    cubic_graph_analysis.id: WorksheetEntry(
        problem=cubic_graph_analysis,
        template=template_cubic_graph_analysis,
    ),
    cubic_double_root.id: WorksheetEntry(
        problem=cubic_double_root,
        template=template_cubic_double_root,
    ),
    cubic_level_model.id: WorksheetEntry(
        problem=cubic_level_model,
        template=template_cubic_level_model,
    ),
    tangent_line.id: WorksheetEntry(
        problem=tangent_line,
        template=template_tangent_line,
    ),
    cubic_stationary_points.id: WorksheetEntry(
        problem=cubic_stationary_points,
        template=template_cubic_stationary_points,
    ),
    optimisation_solve.id: WorksheetEntry(
        problem=optimisation_solve,
        template=template_optimisation_solve,
    ),
    motion_calculus.id: WorksheetEntry(
        problem=motion_calculus,
        template=template_motion_calculus,
    ),
    concavity_inflection.id: WorksheetEntry(
        problem=concavity_inflection,
        template=template_concavity_inflection,
    ),
}

REGISTRY = {id: e.problem for id, e in PROBLEMS.items()}
TEMPLATES = {id: e.template for id, e in PROBLEMS.items()}

# Curated multi-topic worksheets: name → [(problem_id, count), ...]. A bundle
# produces one mixed paper spanning several archetypes, in listed order.
BUNDLES: dict[str, list[tuple[str, int]]] = {
    "sequences": [
        ("arith_seq_nth_term_formula", 1),
        ("arith_seq_find_term", 1),
        ("arith_seq_find_n", 1),
        ("geo_seq_nth_term_formula", 1),
        ("geo_seq_find_term", 1),
        ("arith_series_sum", 1),
        ("geo_series_finite", 1),
        ("geo_series_infinite", 1),
    ],
    # Classification-first: two isolated "which type?" drills, then unlabelled
    # solves that interleave arithmetic and geometric so the student must
    # classify (the withheld first half) before applying a method.
    "sequences_mixed": [
        ("identify_sequence_type", 2),
        ("possible_sequence_types", 1),
        ("arith_seq_nth_term_unlabeled", 1),
        ("geo_seq_nth_term_unlabeled", 1),
        ("quad_seq_nth_term_unlabeled", 1),
        ("geo_seq_find_term_unlabeled", 1),
        ("arith_seq_find_term_unlabeled", 1),
    ],
    # Full sequences & series revision across a few A4 pages: classification,
    # both sequence types (incl. the two-terms and mean/next-term skills), and
    # the series family (sums, sigma, find-n). ~18 problems.
    "sequences_full": [
        ("identify_sequence_type", 2),
        ("possible_sequence_types", 1),
        ("arith_seq_nth_term_formula", 1),
        ("arith_seq_find_term", 1),
        ("arith_seq_find_missing", 1),
        ("arith_seq_from_two_terms", 1),
        ("geo_seq_nth_term_formula", 1),
        ("geo_seq_find_term", 1),
        ("geo_seq_find_missing", 1),
        ("geo_seq_find_n", 1),
        ("geo_seq_next_terms", 1),
        ("geo_seq_from_two_terms", 1),
        ("quad_seq_next_terms", 1),
        ("quad_seq_nth_term_formula", 1),
        ("quad_seq_find_term", 1),
        ("quad_seq_find_n", 1),
        ("quad_seq_consecutive_diff", 1),
        ("quad_seq_shift_negative", 1),
        ("arith_series_sum", 1),
        ("arith_series_find_n", 1),
        ("arith_series_sigma", 1),
        ("geo_series_finite", 1),
        ("geo_series_infinite", 1),
    ],
    # Quadratic sequences (Tₙ = an² + bn + c) in method order: extend the pattern
    # via the constant second difference, recover the general term, evaluate a far
    # term, then solve "which term = V" (a quadratic in n).
    "quadratic_sequences": [
        ("identify_sequence_type", 1),
        ("quad_seq_next_terms", 1),
        ("quad_seq_nth_term_formula", 2),
        ("quad_seq_find_term", 1),
        ("quad_seq_find_n", 1),
        ("quad_seq_consecutive_diff", 1),
        ("quad_seq_shift_negative", 1),
    ],
    # Gr12 finance & annuities revision spanning all five archetypes: compound
    # growth (+ solve-rate), nominal→effective, future- and present-value
    # annuities (incl. the load-bearing solve-N modes), and depreciation.
    "finance": [
        ("finance_compound_periodic_amount", 1),
        ("finance_compound_periodic_rate", 1),
        ("finance_nominal_to_effective", 1),
        ("finance_fv_annuity_amount", 1),
        ("finance_fv_annuity_n", 1),
        ("finance_pv_annuity_payment", 1),
        ("finance_pv_annuity_n", 1),
        ("finance_depreciation_amount", 1),
        ("finance_depreciation_to_zero", 1),
    ],
}


# The finance/annuities section of the official DBE Paper-1 formula sheet, which
# is stable year-to-year and supplied to every candidate. Rendered ONCE at the
# front of a finance worksheet so the formula is available but not printed on any
# single problem — mirroring the exam, where choosing the right formula off this
# sheet is itself part of the skill.
_DBE_FINANCE_FORMULAE: list[tuple[str, str]] = [
    (r"A = P(1 + ni)", "Simple growth (straight-line)"),
    (r"A = P(1 - ni)", "Simple decay / straight-line depreciation"),
    (r"A = P(1 + i)^{n}", "Compound growth"),
    (r"A = P(1 - i)^{n}", "Compound decay (reducing-balance)"),
    (
        r"1 + i_{\text{eff}} = \left(1 + \dfrac{i^{(m)}}{m}\right)^{m}",
        "Nominal $\\leftrightarrow$ effective rate",
    ),
    (
        r"F = \dfrac{x\left[(1 + i)^{n} - 1\right]}{i}",
        "Future value of an annuity",
    ),
    (
        r"P = \dfrac{x\left[1 - (1 + i)^{-n}\right]}{i}",
        "Present value of an annuity",
    ),
]


def _formula_sheet_for(problem_ids: list[str]) -> list[tuple[str, str]] | None:
    """The formula sheet to print for a worksheet, chosen from the problems it
    contains. Any finance problem pulls in the DBE finance sheet; other content
    carries its givens on the card and needs no sheet (returns None)."""
    if any(pid.startswith("finance_") for pid in problem_ids):
        return _DBE_FINANCE_FORMULAE
    return None


# ── HTML / CSS ────────────────────────────────────────────────────────────────

# $$ for display, $ for inline — works cleanly in controlled content with no
# prose dollar signs.  The math is pre-rendered to static KaTeX at build time
# (content.renderers.katex_static, via Deno) and the fonts inlined, so the
# output is fully self-contained — no CDN, no client-side JS, offline/PDF-safe.
_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }

body {
    font-family: Georgia, "Times New Roman", serif;
    background: #ddd;
    color: #111;
}

/* ── page shell: fixed A4 size, generous fixed padding ── */
.page {
    width: 210mm;
    height: 297mm;
    margin: 8mm auto;
    padding: 22mm 24mm 18mm;
    background: #fff;
    display: flex;
    flex-direction: column;
    overflow: hidden;           /* nothing spills past the page boundary */
    page-break-after: always;
    break-after: page;
}

.page-header {
    border-bottom: 1.5px solid #444;
    padding-bottom: 3.5mm;
    margin-bottom: 6mm;
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    flex-shrink: 0;
}
.page-header h1   { font-size: 12.5pt; font-weight: bold; }
.page-header span { font-size: 9pt; color: #666; }

/* problems stack from the top of the page; leftover height is whitespace.
   Boxes size to their content (no flex-stretch), so a box can never be
   inflated past the page edge and clipped. */
.problems {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 6mm;
    min-height: 0;
}

.problem {
    display: flex;
    flex-direction: column;
    border: 1px solid #bbb;
    border-radius: 2px;
    padding: 4.5mm 5.5mm 4mm;
    break-inside: avoid;
    page-break-inside: avoid;
}

.problem-label {
    font-size: 8.5pt;
    font-weight: bold;
    color: #777;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-bottom: 2mm;
    flex-shrink: 0;
    display: flex;
    justify-content: space-between;
    align-items: baseline;
}
.problem-marks {
    font-weight: normal;
    text-transform: none;
    letter-spacing: 0;
    color: #999;
    font-style: italic;
}

.problem-instruction {
    font-size: 10.5pt;
    margin-bottom: 3mm;
    flex-shrink: 0;
}

.problem-equation {
    font-size: 1.2em;
    padding: 0 3mm 3.5mm;
    flex-shrink: 0;
}

/* ruled working space: fixed height (~4 lines) so boxes stay compact and the
   page never overflows. */
.working-space {
    height: 36mm;
    background-image: repeating-linear-gradient(
        to bottom,
        transparent 0, transparent 8.5mm,
        #ccc 8.5mm, #ccc 9mm
    );
}

/* ── answer key: not a fixed-height page, just a trailing block ── */
.answer-key {
    width: 210mm;
    margin: 8mm auto;
    padding: 22mm 24mm 18mm;
    background: #fff;
}
.answer-key h2 {
    font-size: 12.5pt;
    font-weight: bold;
    border-bottom: 1.5px solid #444;
    padding-bottom: 3.5mm;
    margin-bottom: 7mm;
}
.answer-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(80mm, 1fr));
    gap: 5mm 8mm;
}
.answer-row {
    display: flex;
    align-items: flex-start;
    gap: 2.5mm;
    font-size: 11pt;
}
.answer-num { font-weight: bold; color: #777; min-width: 7mm; padding-top: 0.15em; }
.answer-steps { display: flex; flex-direction: column; gap: 1.5mm; flex: 1; }
.answer-marks {
    font-weight: bold;
    color: #444;
    padding-top: 0.15em;
    padding-left: 2mm;
    white-space: nowrap;
}

/* ── formula sheet: a leading reference page, own A4 sheet ── */
.formula-sheet {
    width: 210mm;
    min-height: 297mm;
    margin: 8mm auto;
    padding: 22mm 24mm 18mm;
    background: #fff;
    page-break-after: always;
    break-after: page;
}
.formula-list {
    display: flex;
    flex-direction: column;
    gap: 4mm;
    margin-top: 4mm;
}
.formula-row {
    display: flex;
    align-items: baseline;
    gap: 6mm;
    padding-bottom: 3mm;
    border-bottom: 1px solid #eee;
}
.formula-tex { flex: 0 0 62mm; font-size: 1.15em; }
.formula-desc { font-size: 10.5pt; color: #555; }
.formula-note {
    margin-top: 9mm;
    font-size: 9.5pt;
    font-style: italic;
    color: #777;
}

/* graph + working-space side by side */
.problem-body {
    flex: 1;
    display: flex;
    gap: 4mm;
    min-height: 0;
}
.problem-graph-side {
    flex: 0 0 47%;
    line-height: 0;
}
.problem-graph-side svg { width: 100%; height: auto; }
.problem-body .working-space { min-height: 0; }

/* ── compound: a section of its own that grows with its parts; a printed sheet
   breaks between parts, never inside one ── */
.compound-page {
    display: block;             /* a flex column would shrink the box to fit */
    height: auto;
    min-height: 297mm;
    overflow: visible;
    padding-bottom: 0;          /* else parts ending low push out a blank sheet */
}
.compound-page .problems { display: block; }
.problem.compound {
    display: block;
    break-inside: auto;
    page-break-inside: auto;
    box-decoration-break: clone;   /* the border closes and reopens across sheets */
    -webkit-box-decoration-break: clone;
}
.part {
    margin-top: 5mm;
    padding-top: 3.5mm;
    border-top: 1px solid #ddd;
    break-inside: avoid;
    page-break-inside: avoid;
}
.answer-row.compound { grid-column: 1 / -1; }
.answer-part { font-weight: bold; color: #777; margin-top: 1.5mm; }

@media print {
    /* map each fixed 297mm .page onto exactly one physical sheet: no @page
       margin (the .page padding is the margin), no browser-added splitting. */
    @page       { size: A4; margin: 0; }
    body        { background: none; }
    .page          { margin: 0; }
    .answer-key    { margin: 0; }
    .formula-sheet { margin: 0; }
    /* a compound's sheets take their margins and header from its named @page */
    .compound-page { width: auto; padding: 0; min-height: 0; }
    .compound-page > .page-header { display: none; }
}
"""


def _working_height_mm(marks: int | None) -> int:
    """Ruled working height scaled to the mark load (~9mm per line): 2-mark (or
    unmarked) → 4 lines; 3 → 6; 4+ → 8. Keeps low-mark boxes compact while giving
    multi-step questions room to actually work in."""
    if not marks or marks <= 2:
        return 36
    if marks == 3:
        return 54
    return 72


def _tex_html(body: str) -> str:
    """Escape a LaTeX math body for safe embedding between HTML $$…$$ delimiters.

    KaTeX auto-render reads text-node content *after* the browser's HTML parser
    has run, so a raw ``<`` (e.g. ``10<x``) is consumed as an open tag and the
    closing ``$$`` is swallowed — the whole block then shows as literal source.
    Escaping ``&``/``<``/``>`` to entities makes the parser leave them alone; the
    browser decodes them back to the real characters in the text node, so KaTeX
    still sees ``<`` (a relation) and ``&`` (an array column separator).
    """
    return body.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _memo_step_html(s: str) -> str:
    """One memo line. A bare-LaTeX step (the common case) is the whole line's math,
    wrapped in ``$…$``. A step that already carries ``$…$`` delimiters is mixed
    prose + inline math: the prose is left as HTML so it *wraps* (proof "Given:" /
    "Construction:" lines would otherwise be one non-wrapping ``\\text{}`` box that
    overflows the column), and KaTeX renders the ``$…$`` islands in place."""
    if "$" in s:
        return s
    return f"${_tex_html(s)}$"


def _problem_html(n: int, card: ProblemCard) -> str:
    """One question box. A compound's box holds its stem (and figure) once, then
    each numbered part with its own marks, givens and working space; its stem
    gets working space only beside a figure."""
    if card.graph_svg:
        body = (
            '<div class="problem-body">'
            f'<div class="problem-graph-side">{card.graph_svg}</div>'
            '<div class="working-space"></div>'
            "</div>"
        )
    elif card.subparts:
        body = ""
    else:
        h = _working_height_mm(card.marks)
        body = f'<div class="working-space" style="height:{h}mm"></div>'
    parts = "".join(
        '<div class="part">'
        f'<div class="problem-label">{n}.{sp.suffix}{_marks_html(sp.marks)}</div>'
        f'<div class="problem-instruction">{sp.instruction}</div>'
        f"{_equation_html(sp.display_math)}"
        f'<div class="working-space" style="height:{_working_height_mm(sp.marks)}mm">'
        "</div></div>"
        for sp in card.subparts or []
    )
    return (
        f'<div class="{"problem compound" if card.subparts else "problem"}">'
        f'<div class="problem-label">Question {n}{_marks_html(card.marks)}</div>'
        f'<div class="problem-instruction">{card.instruction}</div>'
        f"{_equation_html(card.display_math)}"
        f"{body}{parts}"
        "</div>"
    )


def _marks_html(marks: int | None) -> str:
    if not marks:
        return ""
    return (
        f'<span class="problem-marks">({marks} '
        f"{'mark' if marks == 1 else 'marks'})</span>"
    )


def _equation_html(display_math: str) -> str:
    # display_math is the problem's givens for sequences/algebra/geometry, but is
    # blank for finance (the stem is self-contained; the formula lives on the
    # front sheet), so the equation row is omitted when there's nothing to show.
    if not display_math:
        return ""
    return f'<div class="problem-equation">$${_tex_html(display_math)}$$</div>'


def _compound_page_html(n: int, card: ProblemCard, title: str) -> str:
    """A compound's own section: it grows with its parts (and breaks across printed
    sheets between parts) where a fixed page would clip them."""
    header = f"<h1>{title}</h1><span>Question {n}</span>"
    return (
        f"<style>{_compound_sheet_css(n, title)}</style>"
        f'<section class="page compound-page" style="page: compound-{n}">'
        f'<div class="page-header">{header}</div>'
        f'<div class="problems">{_problem_html(n, card)}</div>'
        "</section>\n"
    )


def _css_string(text: str) -> str:
    """``text`` as a quoted CSS string."""
    escaped = text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\a ")
    return f'"{escaped}"'


def _compound_sheet_css(n: int, title: str) -> str:
    """The printed sheets of compound ``n``: each, not just the first, carries the
    page header in its top margin, and each has the page's margins. Screen shows
    the section's own header instead (see the print rules in ``_CSS``)."""
    box = (
        "vertical-align: bottom; padding-bottom: 3.5mm; margin-bottom: 6mm;"
        " border-bottom: 1.5px solid #444;"
    )
    return (
        f"@page compound-{n} {{ size: A4; margin: 37mm 24mm 18mm;"
        f" @top-left {{ content: {_css_string(title)}; {box}"
        ' font: bold 12.5pt Georgia, "Times New Roman", serif; color: #111; }'
        f" @top-right {{ content: {_css_string(f'Question {n}')}; {box}"
        ' font: 9pt Georgia, "Times New Roman", serif; color: #666; } }'
    )


def _page_html(
    cards: list[ProblemCard],
    offset: int,
    page_n: int,
    total_pages: int,
    title: str,
) -> str:
    problems = "".join(_problem_html(offset + i + 1, c) for i, c in enumerate(cards))
    return (
        '<section class="page">'
        '<div class="page-header">'
        f"<h1>{title}</h1>"
        f"<span>Page {page_n} of {total_pages}</span>"
        "</div>"
        f'<div class="problems">{problems}</div>'
        "</section>\n"
    )


def _formula_sheet_html(title: str, rows: list[tuple[str, str]]) -> str:
    items = "".join(
        f'<div class="formula-row">'
        f'<div class="formula-tex">$${_tex_html(tex)}$$</div>'
        f'<div class="formula-desc">{desc}</div>'
        f"</div>"
        for tex, desc in rows
    )
    return (
        '<section class="formula-sheet">'
        '<div class="page-header">'
        f"<h1>{title} — Formula Sheet</h1>"
        "<span>Provided</span>"
        "</div>"
        f'<div class="formula-list">{items}</div>'
        '<p class="formula-note">These formulae are provided. Part of the skill '
        "is choosing the right one — none are printed alongside the questions.</p>"
        "</section>\n"
    )


def _answer_key_html(cards: list[ProblemCard]) -> str:
    def _steps_html(steps: list[str]) -> str:
        return "".join(f"<div>{_memo_step_html(s)}</div>" for s in steps)

    def _card_steps_html(n: int, card: ProblemCard) -> str:
        # a compound's memo is each part's, under the part's number
        return _steps_html(card.worked_steps) + "".join(
            f'<div class="answer-part">{n}.{sp.suffix}</div>'
            f"{_steps_html(sp.memo_steps)}"
            for sp in card.subparts or []
        )

    def _key_marks_html(card: ProblemCard) -> str:
        if not card.marks:
            return ""
        return f'<span class="answer-marks">[{card.marks}]</span>'

    rows = "".join(
        f'<div class="{"answer-row compound" if c.subparts else "answer-row"}">'
        f'<span class="answer-num">{i + 1}.</span>'
        f'<div class="answer-steps">{_card_steps_html(i + 1, c)}</div>'
        f"{_key_marks_html(c)}"
        f"</div>"
        for i, c in enumerate(cards)
    )
    return (
        '<section class="answer-key">'
        "<h2>Worked Answers</h2>"
        f'<div class="answer-grid">{rows}</div>'
        "</section>\n"
    )


# Each problem box is ~68mm tall (label + instruction + equation + 36mm ruled
# space + padding + inter-box gap); a page has ~243mm of content height after the
# margins and header.  Beyond 3 boxes the last one is clipped by overflow:hidden.
_MAX_PER_PAGE = 3


def _sections_html(cards: list[ProblemCard], per_page: int, title: str) -> str:
    """The question sections in card order. Each run of flat cards fills fixed
    pages ``per_page`` at a time, numbered among the fixed pages; a compound takes
    a growing section of its own, since its parts would overflow a fixed page."""
    # (offset, cards) per fixed page, or (offset, None) for a compound's section
    blocks: list[tuple[int, list[ProblemCard] | None]] = []
    run_start = 0
    for i, card in enumerate([*cards, None]):
        if card is None or card.subparts:
            blocks.extend(
                (p, cards[p : min(p + per_page, i)])
                for p in range(run_start, i, per_page)
            )
            if card is not None:
                blocks.append((i, None))
            run_start = i + 1
    n_pages = sum(1 for _, page in blocks if page is not None)
    html, page_n = [], 0
    for offset, page in blocks:
        if page is None:
            html.append(_compound_page_html(offset + 1, cards[offset], title))
        else:
            page_n += 1
            html.append(_page_html(page, offset, page_n, n_pages, title))
    return "".join(html)


def build_html(
    title: str,
    cards: list[ProblemCard],
    per_page: int = 2,
    formula_sheet: list[tuple[str, str]] | None = None,
) -> str:
    if per_page > _MAX_PER_PAGE:
        print(
            f"warning: --per-page {per_page} exceeds the {_MAX_PER_PAGE}-box page "
            f"capacity; boxes past #{_MAX_PER_PAGE} will be clipped. "
            f"Use --per-page {_MAX_PER_PAGE} or fewer.",
            file=sys.stderr,
        )
    sheet = _formula_sheet_html(title, formula_sheet) if formula_sheet else ""
    body = sheet + _sections_html(cards, per_page, title) + _answer_key_html(cards)
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '<meta charset="UTF-8">\n'
        f"<title>{title}</title>\n"
        f"{inline_style()}\n"
        f"<style>{_CSS}</style>\n"
        "</head>\n<body>\n" + prerender_body(body) + "</body>\n</html>\n"
    )


# ── generation helpers ────────────────────────────────────────────────────────


def _generate_cards(
    engine: Engine,
    entry: WorksheetEntry,
    rng: random.Random,
    n: int,
    long_count: int,
    template_kwargs: dict | None = None,
) -> list[ProblemCard]:
    """``template_kwargs`` reaches the template as-is — how a paper slot asks for a
    presentation the template offers (e.g. an equation printed un-rearranged). A
    template that does not accept the keyword raises, which is the intent: naming a
    presentation that does not exist is a misconfiguration, not a silent default."""
    if entry.sequence_fn is not None:
        params_list = entry.sequence_fn(rng, n)
    else:
        params_list = _generate_unique_retry(engine, entry.problem.id, rng, n)
    cards = []
    for i in range(len(params_list)):
        card = entry.template(
            params_list[i],
            detail="full" if i < long_count else "short",
            **(template_kwargs or {}),
        )
        set_card_marks(card, entry)
        cards.append(card)
    return cards


def set_card_marks(card: ProblemCard, entry: WorksheetEntry) -> None:
    """Fill in what a freshly templated card is worth, in place.

    A template may price its own card; where it does not, the price comes from the
    problem's verifier_spec. This is the one place that rule lives, so anything
    that instantiates a card outside a worksheet (see ``worksheets.variants``)
    reports the same marks the worksheet would print."""
    if card.subparts:
        # a compound is worth its parts' headline marks, not just the graded ones
        card.marks = sum(sp.marks for sp in card.subparts)
    elif card.marks is None:
        card.marks = _problem_marks(entry.problem)


def _problem_marks(problem: object) -> int | None:
    """Total marks for a problem, summed across a multi-step verifier_spec.

    verifier_spec is either a single dict or a list of per-step dicts; each
    contributes ``marks_possible`` (default 1).  Returns None if absent.
    """
    spec = getattr(problem, "verifier_spec", None)
    if spec is None:
        return None
    steps = spec if isinstance(spec, list) else [spec]
    return sum(int(s.get("marks_possible", 1)) for s in steps)


def _generate_unique_retry(
    engine: Engine,
    problem_id: str,
    rng: random.Random,
    n: int,
    max_retries: int = 50,
) -> list[dict]:
    # F1 runtime gate. If this problem type declares an in-scope predicate, an
    # out-of-scope draw is rejected exactly like a duplicate — dropped and retried —
    # so a pedagogically-wrong instance never reaches the worksheet. A type with no
    # predicate is drawn uniqueness-only, identical to before. The predicate reads the
    # *presented* instance, independent of construction (see scope_predicates.py).
    predicate = PREDICATES.get(problem_id)
    seen: set[str] = set()
    result: list[dict] = []
    for _ in range(n):
        params = None
        fallback = None  # last in-scope (or, ungated, last) candidate — see below
        for _ in range(max_retries):
            candidate = engine.instantiate(problem_id, seed=rng.randint(0, 2**31))
            if predicate is not None and predicate(candidate):
                continue  # out of scope: reject like a duplicate, keep drawing
            fallback = (
                candidate  # in scope (or ungated): safe to emit if uniqueness fails
            )
            key = str(
                sorted(
                    (k, v) for k, v in candidate.params.items() if isinstance(v, str)
                )
            )
            if key not in seen:
                seen.add(key)
                params = candidate.params
                break
        if params is None:
            if fallback is None:
                # Every draw was out of scope. Never silently emit one — raise loudly
                # with the last instance's reasons (a genuine authoring bug: the draw
                # space and the predicate disagree). Only reachable when gated.
                raise ScopeViolationError(
                    candidate.spec.id,
                    dict(candidate.params),
                    predicate(candidate),
                    seed=candidate.seed,
                )
            # Ran out of *unique* in-scope draws — uniqueness is best-effort, so emit
            # an in-scope duplicate rather than fail (unchanged for ungated types).
            params = fallback.params
        result.append(params)
    return result


# ── PDF export ────────────────────────────────────────────────────────────────


def _find_chrome() -> str | None:
    """Locate a Chrome/Chromium binary for headless PDF printing."""
    import shutil

    for name in (
        "chromium",
        "chromium-browser",
        "google-chrome",
        "google-chrome-stable",
        "chrome",
    ):
        found = shutil.which(name)
        if found:
            return found
    # Playwright-managed Chromium (installed in the user cache)
    cache = Path.home() / ".cache" / "ms-playwright"
    if cache.is_dir():
        matches = sorted(cache.glob("chromium*/chrome-linux*/chrome"))
        if matches:
            return str(matches[-1])
    return None


# A headless Chrome print or DOM dump peaks at ~0.5GB (measured PSS). With
# $PIT_CHROME_SLOTS set, at most that many run at once across every process on
# the machine; the test suite sets it from its memory budget (tests/conftest.py).
_CHROME_SLOTS_DIR = Path(tempfile.gettempdir()) / "pit-chrome-slots"


@contextlib.contextmanager
def _chrome_slot(
    slots: int | None = None, lock_dir: Path = _CHROME_SLOTS_DIR
) -> Iterator[None]:
    """Hold one of *slots* lock files for the block, waiting until one is free.

    *slots* defaults to ``$PIT_CHROME_SLOTS``; unset or 0 means no cap. The
    locks are ``flock``s, so a crashed holder frees its slot.
    """
    if slots is None:
        slots = int(os.environ.get("PIT_CHROME_SLOTS", "0"))
    if slots <= 0:
        yield
        return
    lock_dir.mkdir(parents=True, exist_ok=True)
    while True:
        for i in range(slots):
            with open(lock_dir / f"slot-{i}", "w") as f:
                try:
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    continue
                yield  # closing f on the way out releases the lock
                return
        time.sleep(0.1)


def run_chrome(args: list[str], **run_kwargs) -> subprocess.CompletedProcess:
    """Run headless Chrome with *args*, holding a Chrome slot while it runs.

    Every Chrome launch goes through here, so the slot cap covers them all.
    """
    chrome = _find_chrome()
    if chrome is None:
        raise RuntimeError(
            "no Chrome/Chromium found; install chromium or run "
            "'playwright install chromium'"
        )
    with _chrome_slot():
        return subprocess.run(
            [chrome, "--headless", "--disable-gpu", "--no-sandbox", *args],
            **run_kwargs,
        )


def html_to_pdf(html_path: Path, pdf_path: Path) -> None:
    """Render an HTML worksheet to PDF via headless Chrome.

    The HTML is fully self-contained (KaTeX inlined), so no network is needed;
    a virtual-time budget lets KaTeX finish typesetting before the print snapshot.
    """
    run_chrome(
        [
            "--no-pdf-header-footer",
            "--virtual-time-budget=5000",
            f"--print-to-pdf={pdf_path}",
            html_path.resolve().as_uri(),
        ],
        check=True,
        capture_output=True,
    )


# ── CLI ───────────────────────────────────────────────────────────────────────


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate an HTML practice worksheet.")
    ap.add_argument(
        "n",
        type=int,
        nargs="?",
        default=None,
        help="Number of problems (ignored when --bundle is given)",
    )
    ap.add_argument(
        "--bundle",
        default=None,
        choices=list(BUNDLES),
        help="Generate a curated multi-topic worksheet instead of N of one type",
    )
    ap.add_argument(
        "--problem",
        default="monic_factorise",
        choices=list(TEMPLATES),
        metavar="PROBLEM",
        help=f"Problem type: {', '.join(TEMPLATES)}",
    )
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--title", default="Factorisation Practice")
    ap.add_argument("--per-page", type=int, default=2, dest="per_page")
    ap.add_argument("--output", default="worksheet.html")
    ap.add_argument(
        "--pdf",
        action="store_true",
        help="Also render a PDF next to the HTML (via headless Chrome)",
    )
    ap.add_argument(
        "--long",
        type=int,
        default=None,
        dest="long_count",
        metavar="N",
        help=(
            "First N problems get full 6-step worked answer; "
            "rest use 3-step short form."
        ),
    )
    args = ap.parse_args()

    engine = Engine(registry=InMemoryRegistry(REGISTRY))
    rng = random.Random(args.seed)

    if args.bundle is not None:
        cards = []
        for pid, count in BUNDLES[args.bundle]:
            cards.extend(_generate_cards(engine, PROBLEMS[pid], rng, count, count))
        label = f"bundle '{args.bundle}' ({len(cards)} problems)"
        problem_ids = [pid for pid, _ in BUNDLES[args.bundle]]
    else:
        if args.n is None:
            ap.error("provide N (number of problems) or --bundle")
        entry = PROBLEMS[args.problem]
        long_count = args.long_count if args.long_count is not None else args.n
        cards = _generate_cards(engine, entry, rng, args.n, long_count)
        label = f"{args.n} problems ({args.problem})"
        problem_ids = [args.problem]

    html = build_html(
        args.title,
        cards,
        per_page=args.per_page,
        formula_sheet=_formula_sheet_for(problem_ids),
    )
    html_path = Path(args.output)
    html_path.write_text(html, encoding="utf-8")
    print(f"Wrote {label} → {args.output}")

    if args.pdf:
        pdf_path = html_path.with_suffix(".pdf")
        html_to_pdf(html_path, pdf_path)
        print(f"Wrote PDF → {pdf_path}")


if __name__ == "__main__":
    main()
