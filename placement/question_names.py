"""
What the report calls each exam question, in words for a student: what you do in it,
starting with the verb. The papers' own slot titles are notes on the method, for us.

A question's parts share its name (``placement.skill_names``), so a name covers the
whole question. A question with no name here goes by its slot title;
tests/test_question_names.py wants one for every question of a served paper.
"""

from __future__ import annotations

QUESTION_NAMES: dict[str, str] = {
    # algebra
    "monic_factorise": "Solve a quadratic equation by factorising (x² on its own)",
    "quadratic_factor": "Solve a quadratic equation by factorising",
    "factorised_roots": "Solve a quadratic equation that is already factorised",
    "quadratic_formula": "Solve a quadratic equation with the formula, to 2 decimals",
    "quadratic_inequality": "Solve a quadratic inequality",
    "quadratic_inequality_rational": (
        "Solve a quadratic inequality with fraction answers"
    ),
    "surd_equation": "Solve an equation with a square root, and check the answers",
    "nested_radical_equation": "Solve an equation with a root inside a root",
    "surd_identity_coefficients": (
        "Find unknowns by matching the surd parts of two sides"
    ),
    "nonlinear_simultaneous": "Solve two equations together, one of them not a line",
    "nonlinear_simultaneous_conic": (
        "Solve two equations together, one of them with squares"
    ),
    "nonlinear_simultaneous_words": "Turn words into two equations, then solve them",
    "reciprocal_simultaneous": (
        "Solve two equations together, one of them with fractions"
    ),
    "exponential_common_base": (
        "Solve for an exponent by writing both sides in one base"
    ),
    "exponential_equation_split": (
        "Solve an exponential equation by splitting the powers"
    ),
    "exponential_equation_lead": (
        "Solve an exponential equation that turns into a quadratic"
    ),
    "exponential_equation_two_unknowns": (
        "Find two unknown exponents by comparing prime factors"
    ),
    "exponent_simplify_constant": "Simplify powers of the same base to a number",
    "telescoping_product": "Simplify a long product where the fractions cancel",
    "integers_in_double_inequality": "List the whole numbers between two limits",
    "monomial_quotient_indices": "Simplify a fraction with the laws of exponents",
    "linear_function_range": "Find the range of a straight-line function",
    "factorise_by_grouping": "Factorise four terms by grouping",
    "root_formula_substitute_rearrange": (
        "Put values into a formula, then change its subject"
    ),
    "fraction_equation_cross_multiply": "Solve an equation with a fraction in it",
    "algebraic_fraction_simplify": "Simplify an algebraic fraction",
    "bounds_greatest_speed": "Use upper and lower bounds to find a greatest speed",
    "line_curve_meet_2dp": "Find where a line meets a parabola, to 2 decimals",
    # sequences and series
    "arith_seq_nth_term_formula": "Find the formula for any term, arithmetic sequence",
    "arith_seq_find_n": "Find which term has a given value, arithmetic sequence",
    "arith_series_sum": "Add up an arithmetic series",
    "arith_series_term_sum_sigma": (
        "Work with an arithmetic series: a term, the sum, sigma notation"
    ),
    "arithmetic_series": (
        "Add up an arithmetic series, and write a sum in sigma notation"
    ),
    "arith_sigma_lower_limit": "Find where a sum in sigma notation starts",
    "geo_seq_nth_term_formula": "Find the formula for any term, geometric sequence",
    "geo_seq_find_n": "Find which term has a given value, geometric sequence",
    "geo_series_finite": "Add up a geometric series",
    "geo_series_infinite": "Add up a geometric series that never ends",
    "geo_series_in_t": "Work with a geometric series that has a letter in its terms",
    "geo_sigma_upper_limit": "Find where a geometric sum in sigma notation stops",
    "slow_clock_series": "Turn a story into a geometric series, and add it up",
    "shrinking_circles": "Use a geometric series on circles that keep halving",
    "linked_series_first_term": (
        "Find the first term shared by an arithmetic and a geometric sequence"
    ),
    "quad_seq_nth_term_formula": "Find the formula for any term, quadratic pattern",
    "quad_seq_consecutive_diff": (
        "Find two neighbouring terms of a quadratic pattern from the gap between them"
    ),
    "quad_seq_shift_negative": (
        "Shift a quadratic pattern so that only some terms are negative"
    ),
    "quad_pattern_in_x": "Find x in a quadratic pattern, then its formula",
    "quad_pattern_from_differences": (
        "Build a quadratic pattern from its first differences"
    ),
    "quad_pattern_context_max": (
        "Use a quadratic pattern in a story, and find its maximum"
    ),
    "quad_pattern_show": "Find a quadratic pattern's formula, and show how it behaves",
    # functions and graphs
    "hyperbola_properties": "Read a hyperbola's features off its equation",
    "hyperbola_from_features": "Find a hyperbola's equation from its features",
    "hyperbola_and_line": "Work with a hyperbola and a line on one graph",
    "hyperbola_from_line_meetings": "Find a hyperbola from where a line meets it",
    "parabola_properties": "Find a parabola's equation, then reflect and sketch it",
    "parabola_and_line": "Work with a parabola and a line on one graph",
    "parabola_and_exponential": "Work with a parabola and an exponential on one graph",
    "parabola_hyperbola": "Work with a parabola and a hyperbola on one graph",
    "parabola_at_hyperbola_centre": (
        "Work with a parabola that turns where a hyperbola's asymptotes cross"
    ),
    "exponential_inverse": "Work with an exponential, a line and an inverse",
    "exponential_and_line": "Work with an exponential, a line and a log inverse",
    "exponential_point_image": (
        "Find an exponential from a point, sketch it, reflect it"
    ),
    "log_inverse_shifted_range": "Work with a log graph and its inverse",
    "lines_region_draw": "Draw two lines and mark the region that fits",
    "speed_time_decelerate": "Read a speed-time graph: slowing down, and distance",
    # finance
    "finance_compound_periodic_rate": "Find the interest rate from how much money grew",
    "finance_compound_periodic_amount": "Work out compound interest, paid quarterly",
    "finance_effective_rate": "Turn a nominal interest rate into an effective one",
    "monthly_growth_rate": (
        "Find a nominal rate from monthly growth, then the effective"
    ),
    "finance_appreciation": "Work out a price that grows every year",
    "finance_depreciation_rate_ratio": (
        "Find the yearly rate, straight-line depreciation"
    ),
    "finance_depreciation_to_zero": (
        "Find when a value reaches zero, straight-line depreciation"
    ),
    "finance_pv_annuity_amount": "Find a home loan's amount from its monthly payment",
    "finance_pv_annuity_n": "Find how many withdrawals an investment lasts",
    "finance_lump_plus_annuity": (
        "Add up a single deposit and monthly payments over time"
    ),
    "finance_fv_annuity_amount": "Find what regular deposits grow to",
    "finance_fv_annuity_deposit": "Find the monthly deposit needed to reach a target",
    "home_loan_term_total": "Find how long a home loan takes, and the total paid",
    "loan_extra_payment": "Work out what an extra payment saves on a loan",
    "loan_deferred_final_payment": (
        "Work out a loan with missed payments, to the last one"
    ),
    "interest_simple_compound": "Compare simple and compound interest",
    # calculus
    "derivative_first_principles": "Find a derivative from first principles",
    "derivative_first_principles_linear": (
        "Find a straight line's derivative from first principles"
    ),
    "derivative_polynomial": "Differentiate a polynomial",
    "derivative_rules_rational_power": (
        "Differentiate roots and fractions as powers of x"
    ),
    "derivative_surd_product": "Multiply out, write as powers of x, then differentiate",
    "derivative_split_quotient": "Split a fraction into terms, then differentiate",
    "power_rule_unknowns": "Find unknowns by comparing a function with its derivative",
    "tangent_line": "Find the tangent to a cubic at a point",
    "common_tangent_parabolas": "Find one tangent that two parabolas share",
    "function_kind": "Tell what kind of function a graph shows",
    "hyperbola_sketch": "Sketch a hyperbola from its equation",
    "line_and_inverse": "Find a line's inverse and where the two meet",
    "parabola_and_inverse": "Find the inverse of half a parabola and draw it",
    "log_graph_and_inverse": "Find a log graph's inverse and the triangle between them",
    "parabola_inverse": (
        "Differentiate a parabola from first principles, find its inverse"
    ),
    "cubic_shared_analysis": "Analyse a cubic with a repeated root",
    "cubic_graph_analysis": "Analyse a cubic from its turning points",
    "cubic_double_root": "Find a cubic that touches the x-axis, and analyse it",
    "cubic_graph_positive_roots": "Read a cubic's behaviour off its graph",
    "cubic_product_sign_line": (
        "Analyse a cubic from its roots: turning points and signs"
    ),
    "cubic_positive_gradient": "Find where a cubic goes up or down",
    "cubic_inflection_tangent": (
        "Sketch a cubic, and find the tangent at its point of inflection"
    ),
    "cubic_level_model": "Use a cubic to model a level that rises and falls",
    "speed_distance": "Use a speed formula: greatest speed, and distance",
    "poster_margins": "Find the smallest page area for a given printed area",
    "cylinder_rolled_sheet": "Find the greatest volume of a rolled-up sheet",
    # probability
    "prob_mutually_exclusive": "Find a probability when two events can't both happen",
    "independent_intersection": (
        "Find the chance that two independent events both happen"
    ),
    "independent_union": "Find the chance that at least one of two events happens",
    "two_way_independent_cell": "Use independence to fill in a two-way table",
    "outfit_counting": "Count outfits, with rules about colours",
    "digit_count_exactly_one": "Count numbers that have a digit exactly once",
    "code_slot_counting": "Count codes, slot by slot",
    "line_gap_arrangement": "Count line-ups with a pair a set distance apart",
    "line_order_gap_arrangement": (
        "Count finishing orders, with rules about who is where"
    ),
    "three_event_venn": "Draw a Venn diagram for three events, using independence",
    "venn_totals_independence": (
        "Draw a Venn diagram from totals, and test independence"
    ),
    "venn_two_set_counts": "Use a Venn diagram with two sets",
    "conditional_tree": "Draw a tree diagram, and use it",
    "tree_total_backwards": "Work backwards through a tree diagram",
    "fraction_tree_complete": "Complete a tree diagram, and use it",
    "game_expected_payout": "Find the prize a game can pay and still make its profit",
    # statistics
    "regression_line": "Find the line of best fit, and say how good it is",
    "regression_outlier": "Find the line of best fit, and spot an outlier",
    "regression_spread": "Find the line of best fit, the mean and the spread",
    "regression_target": "Use the line of best fit to check a target",
    "regression_depreciation": "Use the line of best fit on a value that drops",
    "premium_increase_analysis": "Find a mean and standard deviation, and use them",
    "grouped_ogive": "Draw an ogive from grouped marks, and read the median",
    "ogive_reading": "Read an ogive: median, quartiles, box plot",
    "grouped_absent": "Work with a cumulative frequency table",
    "cumulative_skew_missing": "Read a cumulative table, and find a missing score",
    "grouped_mean_estimate": "Estimate the mean of grouped data",
    "box_whisker_in_x": "Find x from a box-and-whisker diagram",
    "started_block_charge": "Work out a charge that goes up in steps",
    # analytical geometry
    "analytic_geometry_srt": (
        "Work with a triangle on the axes: lengths, lines, an area"
    ),
    "analytic_geometry_acd": (
        "Work with a triangle on the axes: ratios of sides and areas"
    ),
    "right_triangle_circumcentre": "Work with a right-angled triangle on the axes",
    "parallelogram_foot_area": (
        "Work with a parallelogram on the axes, and find its area"
    ),
    "parallel_lines_circle": "Find midpoints and parallel lines, then a circle",
    "segment_length_perpendicular": "Find a length, and a line at right angles to it",
    "circle_tangent_chain": "Work with a circle and a tangent on the axes",
    "circle_diameter_tangent": "Find a circle's centre, diameter and tangent",
    "circle_perpendicular_tangents": (
        "Work with a circle and two tangents at right angles"
    ),
    "circle_common_tangent": "Work with two circles that share a tangent",
    "circle_tangents_apex": "Find a circle's equation, and where its tangents meet",
    "triangle_vectors_collinear": "Use vectors to show that points are on one line",
    # trigonometry
    "trig_given_ratio": "Find trig values from one given ratio",
    "ratio_double_reduction": "Use one trig ratio to find others, and a double angle",
    "terminal_arm_compound": "Find trig values from a point, and a sum of two angles",
    "tan_given_in_k": "Write trig values in terms of k",
    "double_angle_in_p": "Write a double angle in terms of p",
    "reduce_to_compound_ratio": (
        "Reduce to one ratio, then a double angle in terms of p"
    ),
    "trig_simplify_reduce": "Simplify a trig expression to one ratio",
    "trig_simplify_product": "Simplify a trig expression to an exact value",
    "triple_angle_quotient": "Simplify a trig fraction with 3x in it",
    "reduce_sqrt_real": "Simplify to one ratio, then find where its root exists",
    "trig_half_angle_show": "Show that a trig ratio equals a root",
    "cubes_identity_proof": "Prove a trig identity with cubes",
    "quotient_identity": "Prove a trig identity, and find where it is undefined",
    "trig_sum_to_product": "Prove a trig identity, then use it to solve",
    "compound_angle_collapse": "Derive a compound-angle formula, then use it to solve",
    "sine_compound_equation": "Derive the sine compound-angle formula, then use it",
    "exp_trig_quadratic": "Solve an exponential equation that has sin x in it",
    "ap_trig_general_solution": "Solve a trig equation that comes from a sequence",
    "root_trig_quadratic": "Solve a trig equation that turns into a quadratic",
    "double_angle_extreme": "Find a trig expression's greatest or smallest value",
    "trig_graph_analysis": "Read two trig graphs: range, period, signs, a shift",
    "sinusoid_and_tan": "Work with a shifted sine or cosine graph and a tan graph",
    "sine_and_shifted_cosine": "Work with a sine graph and a shifted cosine graph",
    "tan_and_double_angle": "Work with a tan graph and a double-angle graph",
    "double_angle_tan_graph": "Work with a double-angle graph and a tan graph: shifts",
    "sine_rule_proof": "Prove the sine rule",
    "trig_3d_tower": "Find a tower's height in 3D, with the sine rule",
    "flagpole_sine_rule_show": "Show two results about a flagpole in 3D",
    "building_worker": "Find distances and heights on a building in 3D",
    "mast_area_angle": "Find a mast's height in 3D, with the area rule",
    "puppet_stage": "Find sides and angles in a 3D stand",
    "triangle_area_sine": "Find an angle from a triangle's area",
    "quadrilateral_two_triangles": (
        "Split a four-sided shape into triangles to solve it"
    ),
    "map_bearing_back": "Use a map scale, and find a bearing back",
    "cuboid_spheres_left": "Use volumes: a block of metal made into balls",
    "prism_equilateral_surface": "Find the surface area of a triangular prism",
    # Euclidean geometry
    "circle_geometry_angle_chase": (
        "Find angles in a circle: same segment, and the centre"
    ),
    "tangent_chord_angle_chase": "Find angles between a tangent and a chord",
    "cyclic_quad_opposite_angles": "Find angles in a cyclic quadrilateral",
    "cyclic_quad_equal_chords": "Find angles from equal chords in a circle",
    "cyclic_quad_half_angle": "Find angles in a cyclic quadrilateral with a diagonal",
    "centre_cyclic_quad_in_x": "Find x from the angles in a circle",
    "diameter_tangent_angles": "Find angles with a diameter and a tangent",
    "semicircle_perp_chord": "Use a diameter at right angles to a chord",
    "chord_through_small_circle": "Find a chord's length through a smaller circle",
    "diameter_chord_proportion": (
        "Find a length with a diameter, a chord and proportion"
    ),
    "cyclic_quad_perpendicular_chord": "Prove results about a cyclic quad and a chord",
    "cyclic_quad_tangent_proportion": (
        "Prove results about a cyclic quad, a tangent and a parallel line"
    ),
    "isosceles_cyclic_two_tangents": (
        "Prove results about a cyclic quad and two tangents"
    ),
    "touching_circles_similar": "Prove triangles similar in two touching circles",
    "touching_circles_tangent": (
        "Prove results about two touching circles and a tangent"
    ),
    "parallel_lines_ratio_area": "Use parallel lines in a triangle: ratios and areas",
    "parallelogram_produced_side": (
        "Use proportion and similar triangles on a parallelogram"
    ),
    "triangle_construct_sss": "Construct a triangle from its three sides",
    # physics (Cambridge 0625)
    "speed_time_journey": (
        "Read a speed-time graph: describe the motion and find the distance"
    ),
    "vector_definition_tap": "Say what makes a quantity a vector",
    "vector_quantity_pick": "Pick the vectors from a list of quantities",
    "orbit_force_tap": "Give the direction of the force on a body in a circular orbit",
    "rocket_resultant_acceleration": (
        "Find a rocket's acceleration from its thrust and weight"
    ),
    "gas_pressure_explain": "Explain gas pressure in terms of particles",
    "kelvin_to_celsius": "Change a temperature from kelvin to degrees Celsius",
    "shower_heating": "Find the mass, energy and power for heating water",
    "water_heater_explain": "Suggest why a heater at fixed power gives hotter water",
    "impulse_define_explain": "Define impulse",
    "impulse_resultant_force": (
        "Find the force that stops a moving body, from its momentum"
    ),
    "impact_time_explain": "Explain how a longer stopping time lowers the force",
    "pressure_area_cm2": (
        "Find a pressure from a force and an area in cm², with its unit"
    ),
    "evaporation_cooling_explain": (
        "Explain in terms of particles why evaporation cools"
    ),
    "evaporation_rate_explain": "Give two ways to make evaporation faster",
    "principal_focus_explain": "Define the principal focus of a converging lens",
    "ray_diagram_draw": "Draw a ray diagram to find the image in a converging lens",
    "em_spectrum_end_tap": (
        "Pick a region of the electromagnetic spectrum by its wavelength"
    ),
    "loudspeaker_tap": "Explain how a loudspeaker makes a sound",
    "wave_wavelength": "Find a wavelength from the speed and frequency, with its unit",
    "sound_frequency_tap": "Complete a fact about sound and its frequency",
    "field_definition_tap": "Complete the definition of an electric field",
    "field_lines_draw": "Draw the electric field lines between two charged plates",
    "sensor_relay_tap": "Name a sensor and explain how its circuit switches a lamp",
    "charge_current_time": "Find the charge that flows from a current and a time",
    "isotope_nuclei_tap": "Complete sentences about the nuclei of isotopes",
    "decay_curve_draw": "Sketch a decay curve from a half-life",
    "background_radiation_tap": "Complete a sentence about background radiation",
    "background_source_tap": "Pick a main source of background radiation",
    "fission_explain": "Describe nuclear fission",
    "power_station_tap": "Complete the energy steps of a power station",
    "nuclear_compare_explain": (
        "Compare nuclear power with solar cells: one plus, one minus"
    ),
    "sun_source_tap": "Pick the energy resource that comes from the Sun",
    "space_timescale_match": "Match events in space to the time they take",
    "orbital_period_show": "Show an orbital period from the orbit's radius and speed",
    "light_year_define_explain": "Define a light-year",
    "hubble_recession_speed": "Find a galaxy's speed away from us with Hubble's law",
}
