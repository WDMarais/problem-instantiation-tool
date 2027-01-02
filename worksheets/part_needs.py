"""Which earlier parts a part of a shared-stem question uses.

A link to one part of a paper brings these along: 8.3 asks for a point of inflection
on a cubic whose coefficients 8.1 works out, so a link to 8.3 is a link to 8.1 and 8.3.

A part is listed when its wording leans on an earlier one ("hence", a point or a
function only defined there), or when its memo starts from an earlier part's answer.
It is not when the memo only repeats something one line away from the stem. The table
was read off the memos by hand, 2027-01-02; it names only the direct links, and
:func:`earlier_parts` follows them.

It describes the questions and changes nothing in them: no generator reads it, so it
can't move what a seed draws.
"""

from __future__ import annotations

from worksheets.paper import RenderedSlot

# problem id → part → the earlier parts it uses. A family none of whose parts uses
# another has an empty entry: looked at, and nothing found
PART_NEEDS: dict[str, dict[str, tuple[str, ...]]] = {
    # Sequences and series
    "arith_series_term_sum_sigma": {
        "sigma": ("sum_formula",),
    },
    "quad_pattern_in_x": {
        "n_sum": ("x",),
    },
    "slow_clock_series": {},
    "geo_series_in_t": {
        "term": ("t",),
        "s_inf": ("t",),
    },
    "arith_sigma_lower_limit": {},
    "quad_pattern_context_max": {
        "max": ("general",),
        "again": ("max",),
    },
    "arithmetic_series": {},
    "quad_pattern_from_differences": {},
    "shrinking_circles": {},
    "quad_pattern_show": {
        "show_monotone": ("show_general",),
    },
    "geo_sigma_upper_limit": {},
    "interleaved_sequences_in_x": {},
    # Functions and graphs
    "parabola_and_exponential": {
        "monotone": ("turning_point",),
        "k_roots": ("turning_point",),
        "range": ("turning_point",),
        "base_q": ("turning_point",),
        "sketch": ("base_q", "h_inverse"),
    },
    "hyperbola_and_line": {
        "g_h": ("h",),
        "f_plus_g": ("B", "A"),
        "k_area": ("A",),
    },
    "log_inverse_shifted_range": {
        "sketch": ("inverse",),
        "shifted_range": ("inverse",),
    },
    "parabola_at_hyperbola_centre": {
        "mt": ("show",),
        "tangent": ("show",),
    },
    "hyperbola_from_line_meetings": {
        "shift": ("equation",),
    },
    "hyperbola_properties": {
        "t": ("M",),
        "AA'": ("A",),
    },
    "parabola_properties": {
        "k_no_roots": ("f_formula",),
        "sketch_g": ("f_formula",),
    },
    "exponential_inverse": {
        "range": ("p_q",),
        "g_inverse": ("g",),
    },
    "exponential_point_image": {
        "sketch": ("base",),
        "image": ("base",),
    },
    "hyperbola_from_features": {
        "a": ("q",),
        "sign": ("q", "a"),
        "transform": ("q", "a"),
    },
    "parabola_and_line": {
        "max_distance": ("g",),
    },
    "parabola_inverse": {},
    "exponential_and_line": {
        "line_equation": ("x_intercept",),
        "vertical_distance": ("line_equation",),
        "inverse_domain": ("shifted",),
        "inverse_equation": ("shifted", "inverse_domain"),
    },
    "parabola_hyperbola": {
        "d_value": ("turning_point",),
        "k_no_meet": ("d_value",),
        "shift_to_tangent": ("d_value", "k_no_meet"),
    },
    "line_and_inverse": {
        "length": ("meet",),
        "area": ("meet", "length"),
    },
    "parabola_and_inverse": {
        "inverse": ("a",),
    },
    "log_graph_and_inverse": {
        "inverse": ("base",),
        "inequality": ("base",),
        "area": ("image", "base"),
    },
    "hyperbola_sketch": {
        "sketch": ("asymptotes", "x_intercept", "y_intercept"),
        "inequality": ("sketch",),
        "axis": ("asymptotes",),
    },
    # Finance
    "home_loan_term_total": {},
    "loan_deferred_final_payment": {
        "final": ("months",),
    },
    "loan_extra_payment": {},
    "monthly_growth_rate": {
        "effective": ("rate",),
    },
    # Calculus
    "cubic_graph_analysis": {},
    "cubic_double_root": {
        "ob": ("coefficients",),
        "inflection": ("coefficients",),
        "tangent": ("coefficients",),
    },
    "cubic_level_model": {},
    "cubic_product_sign_line": {
        "product": ("concave",),
    },
    "cylinder_rolled_sheet": {
        "max": ("volume",),
    },
    "cubic_shared_analysis": {
        "sketch": ("k", "turning_points"),
    },
    "cubic_graph_positive_roots": {},
    "speed_distance": {},
    "cubic_inflection_tangent": {
        "sketch": ("turning_points",),
        "k_three_roots": ("turning_points",),
        "inclination": ("tangent",),
    },
    "poster_margins": {
        "minimise": ("show",),
    },
    # Counting and probability
    "outfit_counting": {},
    "three_event_venn": {
        "diagram": ("n_a",),
    },
    "two_way_independent_cell": {
        "joint": ("show",),
    },
    "line_order_gap_arrangement": {},
    "digit_count_exactly_one": {
        "complement_probability": ("count",),
    },
    "venn_totals_independence": {
        "at_least_two": ("diagram",),
        "independence": ("diagram",),
    },
    "code_slot_counting": {
        "relaxed": ("restricted",),
    },
    "conditional_tree": {},
    "line_gap_arrangement": {},
    "fraction_tree_complete": {},
    "venn_two_set_counts": {
        "only": ("intersection",),
    },
    # Statistics
    "regression_outlier": {
        "predict": ("line",),
    },
    "grouped_ogive": {
        "ogive": ("cumulative",),
        "median": ("ogive",),
    },
    "regression_depreciation": {
        "predict": ("line",),
        "valid": ("predict",),
        "decrease": ("line",),
    },
    "cumulative_skew_missing": {
        "skew": ("histogram",),
    },
    "premium_increase_analysis": {
        "within_1sd": ("mean", "stddev"),
    },
    "regression_line": {
        "predict": ("line",),
        "intercept_reason": ("line",),
    },
    "regression_target": {
        "predict": ("line",),
        "shortfall": ("line",),
    },
    "ogive_reading": {
        "iqr": ("q1",),
        "box": ("median", "q1", "iqr"),
    },
    "regression_spread": {
        "predict": ("line",),
        "interpret": ("r",),
        "sd": ("mean",),
        "below": ("mean", "sd"),
    },
    "grouped_absent": {},
    # Analytical geometry
    "parallel_lines_circle": {
        "E": ("LF",),
    },
    "circle_diameter_tangent": {
        "V": ("T",),
        "grad_TR": ("T",),
        "tangent": ("T", "grad_TR"),
    },
    "parallelogram_foot_area": {
        "inclination": ("gradient",),
        "line": ("gradient",),
        "foot": ("gradient", "line"),
        "area": ("side", "foot"),
    },
    "circle_tangents_apex": {
        "circle": ("q",),
        "translate": ("circle",),
        "intercepts": ("circle",),
        "tangent": ("q", "intercepts"),
        "apex": ("tangent",),
        "angle": ("intercepts", "tangent", "apex"),
    },
    "analytic_geometry_srt": {
        "RT": ("R",),
        "m": ("R", "RT"),
        "VR": ("R", "m"),
        "V": ("VR",),
        "area": ("R", "V"),
    },
    "circle_tangent_chain": {
        "DM": ("tangent",),
        "p": ("tangent",),
        "S": ("p",),
        "S_inside": ("S",),
        "ETM": ("p",),
    },
    "analytic_geometry_acd": {
        "line_DC": ("grad_DC",),
        "k": ("line_DC",),
        "DB_DC": ("k", "DC"),
        "area_ratio": ("DB_DC",),
    },
    "circle_perpendicular_tangents": {
        "d": ("equation",),
        "angle_l": ("diameter_end", "d"),
        "perp": ("tangent", "d"),
    },
    "right_triangle_circumcentre": {
        "inclination": ("gradient",),
        "angle_n": ("inclination",),
        "parallel": ("gradient",),
        "area": ("side",),
        "angle_p": ("angle_n", "centre"),
    },
    "circle_common_tangent": {
        "f": ("p",),
        "tangent": ("p",),
        "t": ("f", "tangent"),
        "large_circle": ("f", "t"),
        "translate": ("t", "large_circle"),
    },
    "segment_length_perpendicular": {},
    # Trigonometry
    "compound_angle_collapse": {
        "solve": ("derive",),
    },
    "reduce_to_compound_ratio": {
        "hence": ("reduce",),
    },
    "sinusoid_and_tan": {
        "diff": ("sketch",),
        "count": ("sketch",),
        "asymptotes": ("sketch",),
    },
    "flagpole_sine_rule_show": {
        "dc": ("bc",),
    },
    "tan_given_in_k": {},
    "reduce_sqrt_real": {
        "real": ("simplify",),
    },
    "double_angle_tan_graph": {
        "range": ("shift",),
    },
    "puppet_stage": {
        "diagonal": ("show",),
        "base": ("show",),
        "apex": ("show", "diagonal", "base"),
    },
    "trig_given_ratio": {
        "compound": ("sin2",),
    },
    "trig_sum_to_product": {
        "simplify": ("prove",),
        "solve": ("simplify",),
    },
    "trig_graph_analysis": {},
    "trig_3d_tower": {
        "TF": ("AF", "show_TF"),
    },
    "terminal_arm_compound": {
        "double": ("ratio",),
        "compound": ("ratio",),
    },
    "double_angle_extreme": {
        "x": ("value",),
    },
    "tan_and_double_angle": {
        "general": ("sketch",),
    },
    "building_worker": {
        "below": ("base",),
    },
    "ratio_double_reduction": {
        "double": ("other",),
    },
    "quotient_identity": {
        "minimum": ("prove",),
    },
    "sine_compound_equation": {
        "general": ("derive",),
    },
    "sine_and_shifted_cosine": {},
    "mast_area_angle": {
        "show": ("side",),
        "angle": ("show",),
    },
    # Euclidean geometry
    "cyclic_quad_equal_chords": {
        "exterior": ("opposite",),
    },
    "semicircle_perp_chord": {
        "same_segment": ("semicircle",),
        "isosceles": ("semicircle", "same_segment"),
    },
    "touching_circles_similar": {
        "length": ("similar",),
        "ratio": ("similar",),
        "product": ("length", "ratio"),
    },
    "diameter_tangent_angles": {
        "tangent": ("central",),
    },
    "cyclic_quad_perpendicular_chord": {
        "parallel": ("angle",),
        "diameter": ("parallel",),
    },
    "parallel_lines_ratio_area": {
        "produced": ("ratio",),
        "area": ("ratio",),
    },
    "cyclic_quad_tangent_proportion": {
        "equal": ("square", "similar"),
        "combined": ("length", "square"),
    },
    "circle_geometry_angle_chase": {},
    "tangent_chord_angle_chase": {
        "central": ("tan_chord",),
    },
    "cyclic_quad_opposite_angles": {},
    "cyclic_quad_half_angle": {
        "isosceles": ("exterior",),
    },
    "diameter_chord_proportion": {
        "length": ("ratio",),
    },
    "touching_circles_tangent": {
        "product": ("four_angles",),
        "similar": ("four_angles",),
        "square": ("four_angles", "similar"),
    },
    "chord_through_small_circle": {
        "length": ("right",),
    },
    "parallelogram_produced_side": {
        "length": ("similar",),
    },
    "isosceles_cyclic_two_tangents": {
        "cyclic": ("equal",),
        "tangent": ("equal",),
    },
    # Cambridge (0580 maths, 0625 physics)
    "map_bearing_back": {
        "back": ("bearing",),
    },
    "cuboid_spheres_left": {},
    "lines_region_draw": {
        "region": ("lines",),
    },
    "speed_time_decelerate": {},
    "quadrilateral_two_triangles": {
        "diagonal": ("angle",),
    },
    "interest_simple_compound": {
        "increase": ("values",),
    },
    "root_formula_substitute_rearrange": {},
    "triangle_vectors_collinear": {},
    "speed_time_journey": {},
    "shower_heating": {
        "power": ("energy",),
    },
    "sensor_relay_tap": {},
}


class NeededPartMissing(LookupError):
    """A paper asks a part without an earlier part it uses, or asks it first."""


def earlier_parts(rendered: list[RenderedSlot]) -> dict[str, list[str]]:
    """Part number → the numbers of the earlier parts it uses, and those they use in
    turn, in paper order. Parts that use none are left out."""
    out: dict[str, list[str]] = {}
    numbers: dict[str, str] = {}  # part → number, for the shared stem being read
    order: list[str] = []
    for rs in rendered:
        if rs.is_stem:
            numbers = {}
        if rs.part is None:
            continue
        number, problem = rs.slot.number, rs.slot.problem_id
        used: set[str] = set()
        for part in PART_NEEDS.get(problem, {}).get(rs.part, ()):
            if part not in numbers:
                raise NeededPartMissing(f"{number} ({problem}) uses {part}")
            used |= {numbers[part], *out.get(numbers[part], ())}
        numbers[rs.part] = number
        order.append(number)
        if used:
            out[number] = [n for n in order if n in used]
    return out
