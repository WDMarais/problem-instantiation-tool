"""
The model catalogue: which problem types have a structured model, and the op table
each model's moves are run with. Served at ``GET /api/models``.

A ``ProblemModel`` is built by a function in the problem's module (``model``, or
``<ask>_model`` where one module holds several types), and its moves name ops by
their key in a table. Most modules name that table as ``OPS``; the hyperbola,
parabola and circle modules don't (their tests import a step cluster's table), so
those pairings are written here. Every pairing is listed by hand rather than found
by scanning: a test holds this table to every model function in content/problems,
and checks each one by replaying its moves with the table named here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from content.problems import (
    ap_trig_general_solution,
    arith_series_term_sum_sigma,
    arith_sigma_lower_limit,
    arith_terms_in_x,
    arithmetic_sequence,
    arithmetic_series,
    box_whisker_in_x,
    building_worker,
    circle_common_tangent,
    circle_diameter_tangent,
    circle_equation,
    circle_from_graph,
    circle_perpendicular_tangents,
    circle_tangent,
    circle_tangent_chain,
    circle_tangents_apex,
    code_slot_counting,
    concavity_inflection,
    conditional_tree,
    cubic_double_root,
    cubic_graph_analysis,
    cubic_graph_positive_roots,
    cubic_inflection_tangent,
    cubic_level_model,
    cubic_positive_gradient,
    cubic_shared_analysis,
    cubic_stationary_points,
    cumulative_skew_missing,
    double_angle_extreme,
    double_angle_in_p,
    double_angle_tan_graph,
    exponent_laws,
    exponent_simplify_constant,
    exponential_and_line,
    exponential_common_base,
    exponential_equation,
    exponential_equation_lead,
    exponential_equation_two_unknowns,
    exponential_point_image,
    factorise_skills,
    factorised_roots,
    fraction_tree_complete,
    function_kind,
    geo_convergence_in_x,
    geo_series_in_t,
    geo_series_sigma,
    geo_sigma_upper_limit,
    geo_terms_in_x,
    geometric_sequence,
    grouped_absent,
    grouped_mean_solve,
    grouped_ogive,
    hyperbola_and_line,
    hyperbola_from_features,
    hyperbola_from_graph,
    hyperbola_properties,
    hyperbola_sketch,
    interleaved_sequences_in_x,
    line_and_inverse,
    line_gap_arrangement,
    line_order_gap_arrangement,
    linear_equation,
    linear_equations,
    linked_series_first_term,
    log_exp_convert,
    log_find_unknown,
    log_graph_and_inverse,
    mast_area_angle,
    mean_stddev,
    monic_factorise,
    monthly_growth_rate,
    motion_calculus,
    nonlinear_simultaneous,
    nonlinear_simultaneous_words,
    ogive_reading,
    parabola_and_exponential,
    parabola_and_inverse,
    parabola_and_line,
    parabola_from_graph,
    parabola_from_turning_point,
    parabola_hyperbola,
    parabola_inverse,
    parabola_properties,
    parallelogram_foot_area,
    poster_margins,
    premium_increase_analysis,
    puppet_stage,
    quad_pattern_context_max,
    quad_pattern_from_differences,
    quad_pattern_in_x,
    quad_pattern_show,
    quadratic_formula,
    quadratic_inequality,
    quadratic_roots,
    quadratic_sequence,
    quotient_identity,
    ratio_double_reduction,
    reciprocal_simultaneous,
    reduce_sqrt_real,
    regression_depreciation,
    regression_line,
    regression_outlier,
    regression_spread,
    regression_target,
    right_triangle_circumcentre,
    root_trig_quadratic,
    segment_length_perpendicular,
    sequence_classification,
    series,
    series_to_sigma,
    shrinking_circles,
    sine_and_shifted_cosine,
    sine_compound_equation,
    sinusoid_and_tan,
    slow_clock_series,
    speed_distance,
    statistics_grouped,
    statistics_one_var,
    sum_formula_proofs,
    surd_equation,
    tan_and_double_angle,
    tan_given_in_k,
    tangent_line,
    terminal_arm_compound,
    trig_graph_analysis,
    trig_graph_properties,
    trinomial_factorise,
    triple_angle_quotient,
    unlabeled_sequences,
    venn_totals_independence,
)
from content.steps import circle, exponential, hyperbola, lines, parabola
from problem_instantiation_tool.exceptions import ProblemEngineError
from problem_instantiation_tool.model import Op, ProblemModel


class NoModelError(ProblemEngineError):
    """A problem type the library has, but with no structured model yet: its method
    exists only as the memo's prose."""


@dataclass(frozen=True)
class Family:
    """A problem type's model function and the op table its moves are run with.

    ``scenarios`` are named params, one per run of moves the model can have, for a
    type whose moves depend on the draw (a difference of squares and a trinomial are
    factorised by different moves). They show what the model covers without a search
    for seeds. Empty where every draw has the same moves. What is served still comes
    from seeds."""

    model: Callable[[dict], ProblemModel]
    ops: dict[str, Op]
    scenarios: dict[str, dict] = field(default_factory=dict)


_LINES_CIRCLE = {**lines.OPS, **circle.OPS}
_PARABOLA_EXPONENTIAL = {**parabola.OPS, **exponential.OPS}

MODELS: dict[str, Family] = {
    "ap_trig_general_solution": Family(
        ap_trig_general_solution.model, ap_trig_general_solution.OPS
    ),
    "arith_seq_find_missing": Family(
        arithmetic_sequence.find_missing_model, arithmetic_sequence.OPS
    ),
    "arith_seq_find_n": Family(
        arithmetic_sequence.find_n_model, arithmetic_sequence.OPS
    ),
    "arith_seq_find_term": Family(
        arithmetic_sequence.find_term_model, arithmetic_sequence.OPS
    ),
    "arith_seq_from_two_terms": Family(
        arithmetic_sequence.from_two_terms_model, arithmetic_sequence.OPS
    ),
    "arith_seq_next_terms": Family(
        arithmetic_sequence.next_terms_model, arithmetic_sequence.OPS
    ),
    "arith_seq_nth_term_formula": Family(
        arithmetic_sequence.nth_term_model, arithmetic_sequence.OPS
    ),
    "arith_series_find_n": Family(series.find_n_model, series.OPS),
    "arith_series_sigma": Family(series.sigma_model, series.OPS),
    "arith_series_sum": Family(series.arith_sum_model, series.OPS),
    "arith_series_term_sum_sigma": Family(
        arith_series_term_sum_sigma.model, arith_series_term_sum_sigma.OPS
    ),
    "arith_seq_find_term_unlabeled": Family(
        unlabeled_sequences.arith_find_term_model, unlabeled_sequences.OPS
    ),
    "arith_seq_nth_term_unlabeled": Family(
        unlabeled_sequences.arith_nth_model, unlabeled_sequences.OPS
    ),
    "arith_sigma_lower_limit": Family(
        arith_sigma_lower_limit.model, arith_sigma_lower_limit.OPS
    ),
    "arith_sum_proof": Family(
        sum_formula_proofs.arith_model,
        sum_formula_proofs.OPS,
        sum_formula_proofs.ARITH_SCENARIOS,
    ),
    "arith_terms_in_x": Family(arith_terms_in_x.model, arith_terms_in_x.OPS),
    "arithmetic_series": Family(arithmetic_series.model, arithmetic_series.OPS),
    "box_whisker_in_x": Family(
        box_whisker_in_x.model, box_whisker_in_x.OPS, box_whisker_in_x.SCENARIOS
    ),
    "building_worker": Family(building_worker.model, building_worker.OPS),
    "circle_common_tangent": Family(
        circle_common_tangent.model, circle_common_tangent.OPS
    ),
    "circle_diameter_tangent": Family(circle_diameter_tangent.model, _LINES_CIRCLE),
    "circle_equation": Family(circle_equation.model, circle.OPS),
    "circle_from_graph": Family(circle_from_graph.model, _LINES_CIRCLE),
    "circle_perpendicular_tangents": Family(
        circle_perpendicular_tangents.model, circle_perpendicular_tangents.OPS
    ),
    "circle_tangent": Family(circle_tangent.model, lines.OPS),
    "circle_tangent_chain": Family(circle_tangent_chain.model, _LINES_CIRCLE),
    "circle_tangents_apex": Family(
        circle_tangents_apex.model, circle_tangents_apex.OPS
    ),
    "code_slot_counting": Family(
        code_slot_counting.model, code_slot_counting.OPS, code_slot_counting.SCENARIOS
    ),
    "concavity_inflection": Family(
        concavity_inflection.model, concavity_inflection.OPS
    ),
    "conditional_tree": Family(conditional_tree.model, conditional_tree.OPS),
    "cubic_double_root": Family(cubic_double_root.model, cubic_double_root.OPS),
    "cubic_graph_analysis": Family(
        cubic_graph_analysis.model, cubic_graph_analysis.OPS
    ),
    "cubic_graph_positive_roots": Family(
        cubic_graph_positive_roots.model, cubic_graph_positive_roots.OPS
    ),
    "cubic_inflection_tangent": Family(
        cubic_inflection_tangent.model, cubic_inflection_tangent.OPS
    ),
    "cubic_level_model": Family(cubic_level_model.model, cubic_level_model.OPS),
    "cubic_positive_gradient": Family(
        cubic_positive_gradient.model, cubic_positive_gradient.OPS
    ),
    "cubic_shared_analysis": Family(
        cubic_shared_analysis.model, cubic_shared_analysis.OPS
    ),
    "cubic_stationary_points": Family(
        cubic_stationary_points.model, cubic_stationary_points.OPS
    ),
    "cumulative_skew_missing": Family(
        cumulative_skew_missing.model, cumulative_skew_missing.OPS
    ),
    "double_angle_extreme": Family(
        double_angle_extreme.model, double_angle_extreme.OPS
    ),
    "double_angle_in_p": Family(double_angle_in_p.model, double_angle_in_p.OPS),
    "double_angle_tan_graph": Family(
        double_angle_tan_graph.model, double_angle_tan_graph.OPS
    ),
    "exponent_algebraic_simplify": Family(
        exponent_laws.algebraic_simplify_model, exponent_laws.OPS
    ),
    "exponent_simplify_constant": Family(
        exponent_simplify_constant.model, exponent_simplify_constant.OPS
    ),
    "exponent_variable_simplify": Family(
        exponent_laws.variable_simplify_model,
        exponent_laws.OPS,
        exponent_laws.VARIABLE_SIMPLIFY_SCENARIOS,
    ),
    "exponential_and_line": Family(
        exponential_and_line.model, exponential_and_line.OPS
    ),
    "exponential_common_base": Family(
        exponential_common_base.model, exponential_common_base.OPS
    ),
    "exponential_equation": Family(
        exponential_equation.model, exponential_equation.OPS
    ),
    "exponential_equation_lead": Family(
        exponential_equation_lead.model, exponential_equation_lead.OPS
    ),
    "exponential_equation_split": Family(
        exponential_equation.split_model, exponential_equation.OPS
    ),
    "exponential_equation_two_unknowns": Family(
        exponential_equation_two_unknowns.model, exponential_equation_two_unknowns.OPS
    ),
    "exponential_point_image": Family(
        exponential_point_image.model,
        exponential_point_image.OPS,
        exponential_point_image.SCENARIOS,
    ),
    "factorise_enumerate": Family(
        factorise_skills.enumerate_model, factorise_skills.OPS
    ),
    "factorise_sign_case": Family(
        factorise_skills.sign_case_model, factorise_skills.OPS
    ),
    "factorised_roots": Family(factorised_roots.model, factorised_roots.OPS),
    "fraction_tree_complete": Family(
        fraction_tree_complete.model, fraction_tree_complete.OPS
    ),
    "geo_convergence_in_x": Family(
        geo_convergence_in_x.model, geo_convergence_in_x.OPS
    ),
    "geo_seq_find_missing": Family(
        geometric_sequence.find_missing_model, geometric_sequence.OPS
    ),
    "geo_seq_find_n": Family(geometric_sequence.find_n_model, geometric_sequence.OPS),
    "geo_seq_find_term": Family(
        geometric_sequence.find_term_model, geometric_sequence.OPS
    ),
    "geo_seq_from_two_terms": Family(
        geometric_sequence.from_two_terms_model, geometric_sequence.OPS
    ),
    "geo_seq_next_terms": Family(
        geometric_sequence.next_terms_model, geometric_sequence.OPS
    ),
    "geo_seq_nth_term_formula": Family(
        geometric_sequence.nth_term_model, geometric_sequence.OPS
    ),
    "geo_series_finite": Family(series.geo_finite_model, series.OPS),
    "geo_series_infinite": Family(series.geo_infinite_model, series.OPS),
    "geo_seq_find_term_unlabeled": Family(
        unlabeled_sequences.geo_find_term_model, unlabeled_sequences.OPS
    ),
    "geo_seq_nth_term_unlabeled": Family(
        unlabeled_sequences.geo_nth_model, unlabeled_sequences.OPS
    ),
    "geo_series_in_t": Family(geo_series_in_t.model, geo_series_in_t.OPS),
    "geo_series_sigma": Family(geo_series_sigma.model, geo_series_sigma.OPS),
    "geo_sum_proof": Family(sum_formula_proofs.geo_model, sum_formula_proofs.OPS),
    "geo_terms_in_x": Family(geo_terms_in_x.model, geo_terms_in_x.OPS),
    "geo_sigma_upper_limit": Family(
        geo_sigma_upper_limit.model, geo_sigma_upper_limit.OPS
    ),
    "grouped_absent": Family(grouped_absent.model, grouped_absent.OPS),
    "grouped_mean_solve": Family(grouped_mean_solve.model, grouped_mean_solve.OPS),
    "grouped_ogive": Family(grouped_ogive.model, grouped_ogive.OPS),
    "hyperbola_and_line": Family(hyperbola_and_line.model, hyperbola.OPS),
    "hyperbola_from_features": Family(hyperbola_from_features.model, hyperbola.OPS),
    "hyperbola_from_graph": Family(hyperbola_from_graph.model, hyperbola.OPS),
    "hyperbola_properties": Family(hyperbola_properties.model, hyperbola.OPS),
    "hyperbola_sketch": Family(hyperbola_sketch.model, hyperbola_sketch.OPS),
    "line_gap_arrangement": Family(
        line_gap_arrangement.model, line_gap_arrangement.OPS
    ),
    "line_order_gap_arrangement": Family(
        line_order_gap_arrangement.model, line_order_gap_arrangement.OPS
    ),
    "linear_add_pos": Family(linear_equation.model, linear_equation.OPS),
    "linear_double_inequality": Family(
        linear_equations.inequality_model,
        linear_equations.OPS,
        linear_equations.INEQUALITY_SCENARIOS,
    ),
    "linear_expand": Family(linear_equations.expand_model, linear_equations.OPS),
    "linear_literal": Family(linear_equations.literal_model, linear_equations.OPS),
    "linear_rational": Family(linear_equations.rational_model, linear_equations.OPS),
    "identify_sequence_type": Family(
        sequence_classification.identify_model, sequence_classification.OPS
    ),
    "possible_sequence_types": Family(
        sequence_classification.possible_model, sequence_classification.OPS
    ),
    "interleaved_sequences_in_x": Family(
        interleaved_sequences_in_x.model, interleaved_sequences_in_x.OPS
    ),
    "linked_series_first_term": Family(
        linked_series_first_term.model, linked_series_first_term.OPS
    ),
    "mast_area_angle": Family(mast_area_angle.model, mast_area_angle.OPS),
    "mean_stddev": Family(mean_stddev.model, mean_stddev.OPS),
    "monic_factorise": Family(monic_factorise.model, monic_factorise.OPS),
    "monthly_growth_rate": Family(monthly_growth_rate.model, monthly_growth_rate.OPS),
    "motion_calculus": Family(motion_calculus.model, motion_calculus.OPS),
    "nonlinear_simultaneous": Family(
        nonlinear_simultaneous.model, nonlinear_simultaneous.OPS
    ),
    "nonlinear_simultaneous_conic": Family(
        nonlinear_simultaneous.conic_model, nonlinear_simultaneous.CONIC_OPS
    ),
    "nonlinear_simultaneous_words": Family(
        nonlinear_simultaneous_words.model, nonlinear_simultaneous_words.OPS
    ),
    "ogive_reading": Family(ogive_reading.model, ogive_reading.OPS),
    "parabola_and_exponential": Family(
        parabola_and_exponential.model, _PARABOLA_EXPONENTIAL
    ),
    "parabola_and_line": Family(parabola_and_line.model, parabola.OPS),
    "parabola_from_graph": Family(parabola_from_graph.model, parabola.OPS),
    "parabola_from_turning_point": Family(
        parabola_from_turning_point.model, parabola.OPS
    ),
    "parabola_hyperbola": Family(parabola_hyperbola.model, parabola_hyperbola.OPS),
    "parabola_inverse": Family(parabola_inverse.model, parabola_inverse.OPS),
    "parabola_properties": Family(parabola_properties.model, parabola.OPS),
    "parallelogram_foot_area": Family(
        parallelogram_foot_area.model, parallelogram_foot_area.OPS
    ),
    "poster_margins": Family(poster_margins.model, poster_margins.OPS),
    "premium_increase_analysis": Family(
        premium_increase_analysis.model, premium_increase_analysis.OPS
    ),
    "puppet_stage": Family(puppet_stage.model, puppet_stage.OPS),
    "quad_pattern_from_differences": Family(
        quad_pattern_from_differences.model, quad_pattern_from_differences.OPS
    ),
    "quad_pattern_in_x": Family(quad_pattern_in_x.model, quad_pattern_in_x.OPS),
    "quad_pattern_show": Family(quad_pattern_show.model, quad_pattern_show.OPS),
    "quad_seq_consecutive_diff": Family(
        quadratic_sequence.consecutive_diff_model, quadratic_sequence.OPS
    ),
    "quad_pattern_context_max": Family(
        quad_pattern_context_max.model, quad_pattern_context_max.OPS
    ),
    "quad_seq_nth_term_unlabeled": Family(
        unlabeled_sequences.quad_nth_model, unlabeled_sequences.OPS
    ),
    "quad_seq_find_n": Family(quadratic_sequence.find_n_model, quadratic_sequence.OPS),
    "quad_seq_find_term": Family(
        quadratic_sequence.find_term_model, quadratic_sequence.OPS
    ),
    "quad_seq_next_terms": Family(
        quadratic_sequence.next_terms_model, quadratic_sequence.OPS
    ),
    "quad_seq_nth_term_formula": Family(
        quadratic_sequence.nth_term_model, quadratic_sequence.OPS
    ),
    "quad_seq_shift_negative": Family(
        quadratic_sequence.shift_negative_model, quadratic_sequence.OPS
    ),
    "quadratic_factor": Family(
        quadratic_roots.model, quadratic_roots.OPS, quadratic_roots.SCENARIOS
    ),
    "quadratic_formula": Family(quadratic_formula.model, quadratic_formula.OPS),
    "quadratic_inequality": Family(
        quadratic_inequality.model, quadratic_inequality.OPS
    ),
    "quadratic_inequality_rational": Family(
        quadratic_inequality.rational_model, quadratic_inequality.OPS
    ),
    "quotient_identity": Family(quotient_identity.model, quotient_identity.OPS),
    "ratio_double_reduction": Family(
        ratio_double_reduction.model, ratio_double_reduction.OPS
    ),
    "reciprocal_simultaneous": Family(
        reciprocal_simultaneous.model, reciprocal_simultaneous.OPS
    ),
    "reduce_sqrt_real": Family(reduce_sqrt_real.model, reduce_sqrt_real.OPS),
    "regression_depreciation": Family(
        regression_depreciation.model, regression_depreciation.OPS
    ),
    "regression_line": Family(regression_line.model, regression_line.OPS),
    "regression_outlier": Family(regression_outlier.model, regression_outlier.OPS),
    "regression_spread": Family(regression_spread.model, regression_spread.OPS),
    "regression_target": Family(regression_target.model, regression_target.OPS),
    "right_triangle_circumcentre": Family(
        right_triangle_circumcentre.model, right_triangle_circumcentre.OPS
    ),
    "root_trig_quadratic": Family(root_trig_quadratic.model, root_trig_quadratic.OPS),
    "segment_length_perpendicular": Family(
        segment_length_perpendicular.model, segment_length_perpendicular.OPS
    ),
    "shrinking_circles": Family(shrinking_circles.model, shrinking_circles.OPS),
    "sine_and_shifted_cosine": Family(
        sine_and_shifted_cosine.model, sine_and_shifted_cosine.OPS
    ),
    "sine_compound_equation": Family(
        sine_compound_equation.model,
        sine_compound_equation.OPS,
        sine_compound_equation.SCENARIOS,
    ),
    "sinusoid_and_tan": Family(sinusoid_and_tan.model, sinusoid_and_tan.OPS),
    "line_and_inverse": Family(line_and_inverse.model, line_and_inverse.OPS),
    "parabola_and_inverse": Family(
        parabola_and_inverse.model, parabola_and_inverse.OPS
    ),
    "function_kind": Family(function_kind.model, function_kind.OPS),
    "log_exp_convert": Family(
        log_exp_convert.model, log_exp_convert.OPS, log_exp_convert.SCENARIOS
    ),
    "log_graph_and_inverse": Family(
        log_graph_and_inverse.model, log_graph_and_inverse.OPS
    ),
    "log_find_unknown": Family(
        log_find_unknown.model, log_find_unknown.OPS, log_find_unknown.SCENARIOS
    ),
    "series_to_sigma": Family(
        series_to_sigma.model, series_to_sigma.OPS, series_to_sigma.SCENARIOS
    ),
    "slow_clock_series": Family(slow_clock_series.model, slow_clock_series.OPS),
    "speed_distance": Family(speed_distance.model, speed_distance.OPS),
    "stats_grouped": Family(statistics_grouped.model, statistics_grouped.OPS),
    "stats_one_var": Family(statistics_one_var.model, statistics_one_var.OPS),
    "surd_equation": Family(surd_equation.model, surd_equation.OPS),
    "tan_and_double_angle": Family(
        tan_and_double_angle.model, tan_and_double_angle.OPS
    ),
    "tan_given_in_k": Family(tan_given_in_k.model, tan_given_in_k.OPS),
    "tangent_line": Family(tangent_line.model, tangent_line.OPS),
    "terminal_arm_compound": Family(
        terminal_arm_compound.model,
        terminal_arm_compound.OPS,
        terminal_arm_compound.SCENARIOS,
    ),
    "trig_graph_amplitude": Family(
        trig_graph_properties.amplitude_model, trig_graph_properties.OPS
    ),
    "trig_graph_analysis": Family(trig_graph_analysis.model, trig_graph_analysis.OPS),
    "trig_graph_decreasing": Family(
        trig_graph_properties.decreasing_model, trig_graph_properties.OPS
    ),
    "trig_graph_range": Family(
        trig_graph_properties.range_model, trig_graph_properties.OPS
    ),
    "trinomial_factorise": Family(trinomial_factorise.model, trinomial_factorise.OPS),
    "trig_graph_solve": Family(
        trig_graph_properties.solve_model, trig_graph_properties.OPS
    ),
    "triple_angle_quotient": Family(
        triple_angle_quotient.model,
        triple_angle_quotient.OPS,
        triple_angle_quotient.SCENARIOS,
    ),
    "venn_totals_independence": Family(
        venn_totals_independence.model, venn_totals_independence.OPS
    ),
}


def family(problem_id: str) -> Family:
    """The model and op table for ``problem_id``; ``NoModelError`` if it has none."""
    try:
        return MODELS[problem_id]
    except KeyError:
        raise NoModelError(
            f"problem type {problem_id!r} has no structured model yet "
            f"({len(MODELS)} types have one)"
        ) from None
