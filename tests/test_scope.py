"""
F1 scope sweep — every trust-gated generator must produce only in-scope draws.

This is the test-time consumer of the in-scope predicate (the per-draw guard,
`assert_in_scope`, is the runtime consumer). A green here is the CI half of the
"no generator ships without a green sweep" acceptance bar
(`docs/history/mvp-scope.md` §4c).

Spec section: F1 trust harness (`problem_instantiation_tool/scope.py`).
"""

from __future__ import annotations

import types

import pytest
import sympy

from content.scope.arithmetic_sequence import (
    arith_find_missing_in_scope,
    arith_find_n_in_scope,
    arith_from_two_terms_in_scope,
)
from content.scope.circle_equation import circle_equation_in_scope
from content.scope.circle_tangent import circle_tangent_in_scope
from content.scope.circumcentre import circumcentre_in_scope
from content.scope.cubic_stationary_points import cubic_stationary_points_in_scope
from content.scope.discriminant_nature import discriminant_nature_in_scope
from content.scope.exponential_equation import exponential_equation_in_scope
from content.scope.geometric_sequence import (
    geo_find_missing_in_scope,
    geo_find_n_in_scope,
    geo_from_two_terms_in_scope,
)
from content.scope.grouped_mean_solve import grouped_mean_solve_in_scope
from content.scope.line_equation import line_equation_in_scope
from content.scope.linear_equation import linear_add_pos_in_scope
from content.scope.linear_equations import (
    linear_double_inequality_in_scope,
    linear_expand_in_scope,
    linear_literal_in_scope,
    linear_rational_in_scope,
    simultaneous_2x2_in_scope,
)
from content.scope.monic_factorise import monic_factorise_in_scope
from content.scope.motion_calculus import motion_calculus_in_scope
from content.scope.nonlinear_simultaneous import (
    nonlinear_simultaneous_conic_in_scope,
    nonlinear_simultaneous_in_scope,
)
from content.scope.optimisation_solve import optimisation_solve_in_scope
from content.scope.perpendicular_foot import perpendicular_foot_in_scope
from content.scope.probability_venn import (
    prob_count_intersection_in_scope,
    prob_venn_intersection_in_scope,
)
from content.scope.quadratic_inequality import quadratic_inequality_in_scope
from content.scope.quadratic_sequence import quad_seq_find_n_in_scope
from content.scope.rform_skills import rform_solve_in_scope
from content.scope.series import arith_series_find_n_in_scope
from content.scope.surd_equation import surd_equation_in_scope
from content.scope.trig import trig_special_angles_in_scope
from content.scope.trig_graph_properties import trig_graph_solve_in_scope
from content.scope_predicates import PREDICATES, PROBLEMS
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.exceptions import ScopeViolationError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.scope import assert_in_scope, assert_scope_holds, sweep


@pytest.fixture(scope="module")
def engine() -> Engine:
    return Engine(registry=InMemoryRegistry(PROBLEMS))


_SCOPE_SWEEP_SEEDS = 2000  # total fixed-seed lattice swept per generator
_SCOPE_SWEEP_CHUNKS = 4  # split into contiguous seed ranges so a heavy generator's
# sweep distributes across xdist workers instead of being the suite's serial long
# pole. The union of chunks is still seeds 0..1999 — identical coverage, just
# parallelisable (an atomic 2000-draw test can't be split across workers).

# Families whose whole draw space is smaller than the sweep's usual floor of 20
# distinct draws: an explain item varies only its setting. For these, each chunk
# must draw every instance there is, which is the stronger check, not a waiver.
_SMALL_DRAW_SPACES = {
    "evaporation_cooling_explain": 4,  # four settings
    "evaporation_rate_explain": 4,  # four settings
    "impact_time_explain": 6,  # six settings
    "impulse_define_explain": 1,  # a definition: one item
    "gas_pressure_explain": 5,  # one per container
    "water_heater_explain": 4,  # two heaters, hotter or cooler
    "light_year_define_explain": 1,  # a definition: one item
    "fission_explain": 2,  # one per fuel
    "nuclear_compare_explain": 2,  # one per rival resource
    "sound_frequency_tap": 3,  # three sentences, the options in a fixed order
    "principal_focus_explain": 1,  # a definition: one item
    "field_lines_draw": 4,  # one per positive plate
}


@pytest.mark.scope
@pytest.mark.parametrize("chunk", range(_SCOPE_SWEEP_CHUNKS))
@pytest.mark.parametrize("problem_id", sorted(PREDICATES))
def test_generator_draws_are_all_in_scope(
    engine: Engine, problem_id: str, chunk: int
) -> None:
    # Contiguous slice of the fixed lattice; the // arithmetic covers 0..N exactly
    # for any chunk count (no reliance on even divisibility).
    lo = chunk * _SCOPE_SWEEP_SEEDS // _SCOPE_SWEEP_CHUNKS
    hi = (chunk + 1) * _SCOPE_SWEEP_SEEDS // _SCOPE_SWEEP_CHUNKS
    # min_distinct guards against a vacuous green: the sweep must actually explore
    # the draw space, not draw one instance for the whole chunk.
    size = _SMALL_DRAW_SPACES.get(problem_id)
    report = assert_scope_holds(
        engine,
        problem_id,
        PREDICATES[problem_id],
        seeds=range(lo, hi),
        min_distinct=size or 20,
    )
    assert report.instances_drawn == hi - lo
    if size is not None:
        assert report.distinct_params == size


@pytest.mark.scope
def test_predicate_has_teeth_catches_out_of_scope() -> None:
    """Negative control: a hand-built out-of-scope instance MUST be flagged, and the
    guard MUST raise. Without this, a predicate that always returns [] would pass the
    sweep vacuously and prove nothing."""
    # x² + x + 0: c == 0 (trivial zero root) — out of scope by construction.
    bad = types.SimpleNamespace(
        params={"b": 1, "c": 0},
        spec=types.SimpleNamespace(id="monic_factorise"),
        seed=None,
    )
    reasons = monic_factorise_in_scope(bad)
    assert reasons, "predicate failed to flag a c==0 instance"

    with pytest.raises(ScopeViolationError) as exc:
        assert_in_scope(bad, monic_factorise_in_scope)
    assert exc.value.problem_id == "monic_factorise"
    assert exc.value.reasons


@pytest.mark.scope
def test_predicate_flags_irrational_and_complex_roots() -> None:
    """The non-tautological core: irrational (non-perfect-square disc) and complex
    (negative disc) presented coefficients are the exact draws a naive generator would
    leak, and the predicate reads them off b, c alone."""
    # x² + x + 1: disc = 1 - 4 = -3 < 0 → complex roots.
    complex_roots = types.SimpleNamespace(params={"b": 1, "c": 1})
    assert any("complex" in r for r in monic_factorise_in_scope(complex_roots))

    # x² + x - 1: disc = 1 + 4 = 5, not a perfect square → irrational roots.
    irrational = types.SimpleNamespace(params={"b": 1, "c": -1})
    assert any("irrational" in r for r in monic_factorise_in_scope(irrational))


@pytest.mark.scope
def test_quad_seq_find_n_predicate_flags_ambiguous_and_non_quadratic() -> None:
    """The non-tautological core for the sequence solve: 'which term equals V' must
    have exactly one positive-integer answer reachable by rational methods. The two
    draws a naive generator would leak are (a) a downward parabola where a second
    positive term also equals the target, and (b) terms that aren't quadratic at all.
    The predicate reads them off the presented terms + target alone."""
    # terms 5, 8, 9 ⇒ a=-1, b=6, c=0 (downward): T_2 = T_4 = 8, so "which term = 8?"
    # has two positive-integer answers — ambiguous.
    ambiguous = types.SimpleNamespace(params={"t1": 5, "t2": 8, "t3": 9, "target": 8})
    reasons = quad_seq_find_n_in_scope(ambiguous)
    assert any("ambiguous" in r for r in reasons), reasons

    # arithmetic run (constant first difference ⇒ second difference 0): not quadratic.
    not_quadratic = types.SimpleNamespace(
        params={"t1": 2, "t2": 4, "t3": 6, "target": 10}
    )
    assert any("not quadratic" in r for r in quad_seq_find_n_in_scope(not_quadratic))


@pytest.mark.scope
@pytest.mark.scope
@pytest.mark.parametrize(
    "predicate, out_of_scope_params, needle",
    [
        # linear_add_pos: x = b − a = 19 blows the [−10, 10] band.
        (linear_add_pos_in_scope, {"a": 1, "b": 20, "answer": 19}, "magnitude bound"),
        # linear_expand: (e − bd − a)/(1 − bc) = (−2)/(−3) is not an integer.
        (
            linear_expand_in_scope,
            {"a": 1, "b": 2, "c": 2, "d": 1, "e": 1},
            "not an integer",
        ),
        # linear_literal: a − c = 1 < 2 makes the coefficient of q trivial.
        (linear_literal_in_scope, {"a": 5, "c": 4, "b": 3}, "a − c"),
        # linear_rational: presented x² coefficient 3 ≠ A + B = 2 → still quadratic.
        (
            linear_rational_in_scope,
            {"A": 1, "B": 1, "p": 2, "q": 3, "rhs_quad_coeff": 3, "rhs_const": -10},
            "does not reduce to linear",
        ),
        # linear_double_inequality: boundary (p − b)/a = 1/2 is not an integer.
        (
            linear_double_inequality_in_scope,
            {"a": 2, "b": 0, "p": 1, "q": 5},
            "not integers",
        ),
        # simultaneous_2x2: det = ae − bd = 0 → singular system.
        (
            simultaneous_2x2_in_scope,
            {"a": 2, "b": 2, "c": 4, "d": 1, "e": 1, "f": 2},
            "singular",
        ),
    ],
)
def test_linear_predicates_have_teeth(
    predicate, out_of_scope_params: dict, needle: str
) -> None:
    """Non-tautological control for the linear ladder: each predicate re-solves the
    *presented* equation and must flag the exact leak its type is vulnerable to (a
    non-integer / out-of-band / degenerate solution), naming why."""
    instance = types.SimpleNamespace(params=out_of_scope_params)
    reasons = predicate(instance)
    assert any(needle in r for r in reasons), (
        f"predicate missed the out-of-scope draw {out_of_scope_params}: {reasons}"
    )


@pytest.mark.scope
@pytest.mark.parametrize(
    "predicate, out_of_scope_params, needle",
    [
        # quadratic_inequality: a>0 and ">0" holds OUTSIDE the roots, but the stored
        # region claims "between" — a sign-analysis contradiction.
        (
            quadratic_inequality_in_scope,
            {"a": 1, "b": 2, "c": -8, "direction": ">", "region": "between"},
            "sign-analysis",
        ),
        # discriminant_nature: Δ = 4 (>0, perfect square) ⇒ rational, but nature says
        # non_real.
        (
            discriminant_nature_in_scope,
            {"a": 1, "b": 8, "c": 15, "discriminant": 4, "nature": "non_real"},
            "Δ-classification",
        ),
        # surd_equation: candidates {−4, −1}, but only −1 survives s·t+c ≥ 0 (s=1,c=2);
        # the stored valid set wrongly keeps the extraneous −4.
        (
            surd_equation_in_scope,
            {
                "a": -1,
                "b": 0,
                "c": 2,
                "s": 1,
                "candidate_roots": frozenset({-4, -1}),
                "valid_roots": frozenset({-4, -1}),
            },
            "stored valid",
        ),
        # nonlinear_simultaneous: intersections (1,3) and (3,7), but the stored pair
        # set carries a wrong y for x=3.
        (
            nonlinear_simultaneous_in_scope,
            {
                "m": 2,
                "k": 1,
                "p": -2,
                "q": 4,
                "x_values": frozenset({1, 3}),
                "solution_pairs": frozenset({(1, 3), (3, 99)}),
            },
            "stored pairs",
        ),
        # nonlinear_simultaneous_conic: x + 3y = −2 against x² + xy + 2y² = 4 meets
        # at (−2, 0) and (7/4, −5/4); the stored set pairs 7/4 with the wrong y.
        (
            nonlinear_simultaneous_conic_in_scope,
            {
                "a": 1,
                "b": 3,
                "c": -2,
                "A": 1,
                "B": 1,
                "C": 2,
                "D": 4,
                "x_values": frozenset({-2, sympy.Rational(7, 4)}),
                "solution_pairs": frozenset(
                    {(-2, 0), (sympy.Rational(7, 4), sympy.Rational(5, 4))}
                ),
            },
            "stored pairs",
        ),
        # …and x + y = 1 against x² + xy + y² = 4 reduces to x² − x − 3 = 0, Δ = 13.
        (
            nonlinear_simultaneous_conic_in_scope,
            {
                "a": 1,
                "b": 1,
                "c": 1,
                "A": 1,
                "B": 1,
                "C": 1,
                "D": 4,
                "x_values": frozenset(),
                "solution_pairs": frozenset(),
            },
            "not a perfect square",
        ),
        # …and a partner with no xy term is the integer sibling's job, not this one.
        (
            nonlinear_simultaneous_conic_in_scope,
            {
                "a": 1,
                "b": 1,
                "c": 1,
                "A": 1,
                "B": 0,
                "C": 1,
                "D": 5,
                "x_values": frozenset({-1, 2}),
                "solution_pairs": frozenset({(-1, 2), (2, -1)}),
            },
            "no xy",
        ),
    ],
)
def test_quadratic_predicates_have_teeth(
    predicate, out_of_scope_params: dict, needle: str
) -> None:
    """Non-tautological control for the quadratics ladder: each predicate re-solves the
    presented problem via the discriminant and cross-checks the stored categorical/set
    answer, flagging a draw whose stored answer disagrees with the coefficients."""
    instance = types.SimpleNamespace(params=out_of_scope_params)
    reasons = predicate(instance)
    assert any(needle in r for r in reasons), (
        f"predicate missed the out-of-scope draw {out_of_scope_params}: {reasons}"
    )


@pytest.mark.scope
@pytest.mark.parametrize(
    "predicate, out_of_scope_params, needle",
    [
        # arith_find_n: (target − a)/d = 5/2 is not an integer ⇒ no term equals 5.
        (arith_find_n_in_scope, {"a": 0, "d": 2, "target": 5}, "not an integer"),
        # arith_find_missing: gap t_after − t_before = 3 is odd ⇒ mean not an integer.
        (arith_find_missing_in_scope, {"t_before": 1, "t_after": 4}, "odd"),
        # arith_from_two_terms: (T_q − T_p)/(q − p) = 10/3 is not an integer d.
        (
            arith_from_two_terms_in_scope,
            {"p": 2, "q": 5, "tp": 0, "tq": 10},
            "not an integer",
        ),
        # geo_find_n: 5 is not a power a·rᵏ of the sequence 1, 2, 4 ⇒ no term equals it.
        (
            geo_find_n_in_scope,
            {"t1": 1, "t2": 2, "t3": 4, "target": 5},
            "not a term",
        ),
        # geo_find_missing: t_before·t_after = 12 is not a perfect square ⇒ surd mean.
        (geo_find_missing_in_scope, {"t_before": 2, "t_after": 6}, "irrational"),
        # geo_from_two_terms: even gap (q − p = 2), stored r = −2 ⇒ sign hidden.
        (
            geo_from_two_terms_in_scope,
            {"p": 1, "q": 3, "tp": 1, "tq": 4, "r": -2},
            "hides the sign",
        ),
        # arith_series_find_n: a=10, d=−2 ⇒ S₄ = S₇ = 28, two positive n solutions.
        (arith_series_find_n_in_scope, {"a": 10, "d": -2, "sn": 28}, "ambiguous"),
    ],
)
def test_sequence_solve_mode_predicates_have_teeth(
    predicate, out_of_scope_params: dict, needle: str
) -> None:
    """Non-tautological control for the sequence solve-mode ladder: each predicate
    re-derives the answer (term index / missing term / ratio) from the presented terms
    and must flag the exact leak its type is vulnerable to — a non-integer, ambiguous,
    or sign-hidden solve — even though the current generator closes that surface."""
    instance = types.SimpleNamespace(params=out_of_scope_params)
    reasons = predicate(instance)
    assert any(needle in r for r in reasons), (
        f"predicate missed the out-of-scope draw {out_of_scope_params}: {reasons}"
    )


@pytest.mark.scope
@pytest.mark.parametrize(
    "predicate, out_of_scope_params, needle",
    [
        # prob_venn_intersection: P(A)+P(B)−P(A∪B) = 0.3 > min(0.2, 0.2) ⇒ impossible.
        (
            prob_venn_intersection_in_scope,
            {"p_a": 0.2, "p_b": 0.2, "p_aub": 0.1},
            "impossible Venn",
        ),
        # prob_count_intersection: 10 + 10 + 5 − 40 = −15 ⇒ counts exceed the total.
        (
            prob_count_intersection_in_scope,
            {"n_total": 40, "n_a": 10, "n_b": 10, "n_neither": 5},
            "inconsistent",
        ),
    ],
)
def test_probability_predicates_have_teeth(
    predicate, out_of_scope_params: dict, needle: str
) -> None:
    """Non-tautological control for the probability Venn ladder: each predicate
    re-derives the intersection via inclusion–exclusion and must flag a draw whose
    presented quantities describe an impossible Venn diagram."""
    instance = types.SimpleNamespace(params=out_of_scope_params)
    reasons = predicate(instance)
    assert any(needle in r for r in reasons), (
        f"predicate missed the out-of-scope draw {out_of_scope_params}: {reasons}"
    )


@pytest.mark.scope
@pytest.mark.parametrize(
    "out_of_scope_params, needle",
    [
        # k = (28·4 − 150)/(25 − 28) = −38/−3 is not a whole number ⇒ k isn't a count.
        (
            {
                "midpoints": [15, 25, 35, 45, 55],
                "frequencies": [1, None, 1, 1, 1],
                "unknown_index": 1,
                "mean_given": 28,
            },
            "not an integer",
        ),
        # unknown class midpoint (35) equals the stated mean (35) ⇒ divides by zero.
        (
            {
                "midpoints": [15, 25, 35, 45, 55],
                "frequencies": [4, 6, None, 6, 4],
                "unknown_index": 2,
                "mean_given": 35,
            },
            "divides by zero",
        ),
        # recovered k = (35·10 − 370)/(55 − 35) = −20/20 = −1 ⇒ negative, out of band.
        (
            {
                "midpoints": [15, 25, 35, 45, 55],
                "frequencies": [1, 1, 3, 5, None],
                "unknown_index": 4,
                "mean_given": 35,
            },
            "outside band",
        ),
    ],
)
def test_grouped_mean_solve_predicate_has_teeth(
    out_of_scope_params: dict, needle: str
) -> None:
    """Non-tautological control for the stats solve-mode: the predicate re-derives the
    unknown frequency k from the presented table + mean and must flag the leaks a naive
    draw would produce — a fractional k, a divide-by-zero unknown class, or an
    out-of-band (negative) count — even though the generator closes that surface."""
    instance = types.SimpleNamespace(params=out_of_scope_params)
    reasons = grouped_mean_solve_in_scope(instance)
    assert any(needle in r for r in reasons), (
        f"predicate missed the out-of-scope draw {out_of_scope_params}: {reasons}"
    )


@pytest.mark.scope
@pytest.mark.parametrize(
    "out_of_scope_params, needle",
    [
        # L is vertical (x=2 twice): its gradient is undefined, so no y=mx+c exists.
        (
            {
                "gx1": 2,
                "gy1": 1,
                "gx2": 2,
                "gy2": 5,
                "px": 0,
                "py": 0,
                "relation": "parallel",
            },
            "L is vertical",
        ),
        # L horizontal (y=3 twice) and the ask is perpendicular ⇒ vertical answer line.
        (
            {
                "gx1": 0,
                "gy1": 3,
                "gx2": 6,
                "gy2": 3,
                "px": 1,
                "py": 1,
                "relation": "perpendicular",
            },
            "required line is vertical",
        ),
    ],
)
def test_line_equation_predicate_has_teeth(
    out_of_scope_params: dict, needle: str
) -> None:
    """Non-tautological control for line_equation: re-derives the required gradient from
    the presented points + relation and flags the draws whose answer line has no finite
    gradient — a vertical L, or a perpendicular asked of a horizontal L."""
    instance = types.SimpleNamespace(params=out_of_scope_params)
    reasons = line_equation_in_scope(instance)
    assert any(needle in r for r in reasons), (
        f"predicate missed the out-of-scope draw {out_of_scope_params}: {reasons}"
    )


@pytest.mark.scope
@pytest.mark.parametrize(
    "out_of_scope_params, needle",
    [
        # D=3 is odd ⇒ centre_x = -3/2 is not an integer (completing-the-square leak).
        ({"D": 3, "E": 4, "F": 100}, "non-integer centre"),
        # r^2 = 0 + 0 - 50 = -50 ≤ 0 ⇒ an imaginary circle, not a real one.
        ({"D": 0, "E": 0, "F": 50}, "not a real circle"),
    ],
)
def test_circle_equation_predicate_has_teeth(
    out_of_scope_params: dict, needle: str
) -> None:
    """Non-tautological control for circle_equation: re-derives centre (-D/2, -E/2) and
    r^2 from the presented D, E, F and flags an odd D/E (non-integer centre) or an
    F that leaves r^2 ≤ 0 (no real circle)."""
    instance = types.SimpleNamespace(params=out_of_scope_params)
    reasons = circle_equation_in_scope(instance)
    assert any(needle in r for r in reasons), (
        f"predicate missed the out-of-scope draw {out_of_scope_params}: {reasons}"
    )


@pytest.mark.scope
@pytest.mark.parametrize(
    "out_of_scope_params, needle",
    [
        # P level with the centre (py=k=5) ⇒ the tangent is vertical, no y=mx+c.
        ({"h": 2, "k": 5, "px": 4, "py": 5}, "tangent is vertical"),
        # P directly above the centre (px=h=2) ⇒ the radius gradient is undefined.
        ({"h": 2, "k": 5, "px": 2, "py": 9}, "radius gradient undefined"),
    ],
)
def test_circle_tangent_predicate_has_teeth(
    out_of_scope_params: dict, needle: str
) -> None:
    """Non-tautological control for circle_tangent: re-derives the radius offset from
    the presented centre + point and flags py==k (vertical tangent) and px==h (radius
    gradient undefined — the taught method divides by px-h)."""
    instance = types.SimpleNamespace(params=out_of_scope_params)
    reasons = circle_tangent_in_scope(instance)
    assert any(needle in r for r in reasons), (
        f"predicate missed the out-of-scope draw {out_of_scope_params}: {reasons}"
    )


@pytest.mark.scope
@pytest.mark.parametrize(
    "out_of_scope_params, needle",
    [
        # L: x+y=0, P(1,0): t = (1+0+0)/(1+1) = 1/2 ⇒ the foot is off the lattice.
        (
            {"A": 1, "B": 1, "C": 0, "px": 1, "py": 0},
            "off the lattice",
        ),
        # A=0 (line y=3) ⇒ the taught −A/B gradient step is undefined.
        (
            {"A": 0, "B": 1, "C": -3, "px": 2, "py": 0},
            "not oblique",
        ),
    ],
)
def test_perpendicular_foot_predicate_has_teeth(
    out_of_scope_params: dict, needle: str
) -> None:
    """Non-tautological control for perpendicular_foot: re-derives the foot from the
    presented line + point and flags an off-lattice foot (P not on the normal) or a
    non-oblique line (the −A/B method undefined)."""
    instance = types.SimpleNamespace(params=out_of_scope_params)
    reasons = perpendicular_foot_in_scope(instance)
    assert any(needle in r for r in reasons), (
        f"predicate missed the out-of-scope draw {out_of_scope_params}: {reasons}"
    )


@pytest.mark.scope
@pytest.mark.parametrize(
    "out_of_scope_params, needle",
    [
        # Right triangle (0,0),(1,0),(0,1): circumcentre (1/2, 1/2) — off the lattice.
        (
            {"ax": 0, "ay": 0, "bx": 1, "by": 0, "cx": 0, "cy": 1},
            "not a lattice point",
        ),
        # Collinear points on y=x ⇒ the perpendicular bisectors never meet.
        (
            {"ax": 0, "ay": 0, "bx": 1, "by": 1, "cx": 2, "cy": 2},
            "collinear",
        ),
    ],
)
def test_circumcentre_predicate_has_teeth(
    out_of_scope_params: dict, needle: str
) -> None:
    """Non-tautological control for circumcentre: re-solves the two perpendicular
    bisectors from the presented vertices and flags a rational (off-lattice) centre or a
    collinear (no-solution) draw."""
    instance = types.SimpleNamespace(params=out_of_scope_params)
    reasons = circumcentre_in_scope(instance)
    assert any(needle in r for r in reasons), (
        f"predicate missed the out-of-scope draw {out_of_scope_params}: {reasons}"
    )


@pytest.mark.scope
@pytest.mark.parametrize(
    "out_of_scope_params, needle",
    [
        # f'(x)=3x²+1 has discriminant 0-12=-12<0 ⇒ no real stationary points.
        ({"a": 1, "b": 0, "c": 1}, "no real stationary points"),
        # f'(x)=3x² has discriminant 0 ⇒ one repeated stationary point, not two.
        ({"a": 1, "b": 0, "c": 0}, "repeated stationary point"),
    ],
)
def test_cubic_stationary_points_predicate_has_teeth(
    out_of_scope_params: dict, needle: str
) -> None:
    """Non-tautological control for cubic_stationary_points: re-derives f′'s
    discriminant from the presented coefficients and flags Δ ≤ 0, where the 'two
    distinct turning points' the ask presumes do not exist."""
    instance = types.SimpleNamespace(params=out_of_scope_params)
    reasons = cubic_stationary_points_in_scope(instance)
    assert any(needle in r for r in reasons), (
        f"predicate missed the out-of-scope draw {out_of_scope_params}: {reasons}"
    )


@pytest.mark.scope
@pytest.mark.parametrize(
    "out_of_scope_params, needle",
    [
        # α=1>0 ⇒ velocity parabola opens upward, its turning point is a minimum.
        ({"alpha": 1, "beta": -3}, "opens upward"),
        # α=-1, β=-3 ⇒ t*=-β/(3α)=-1 ≤ 0, outside the physical domain t≥0.
        ({"alpha": -1, "beta": -3}, "outside the physical domain"),
    ],
)
def test_motion_calculus_predicate_has_teeth(
    out_of_scope_params: dict, needle: str
) -> None:
    """Non-tautological control for motion_calculus: re-derives the sign of 3α (max vs
    min) and t*=-β/(3α) from the presented coefficients and flags the upward-opening
    velocity (no maximum) or a stationary time outside t ≥ 0."""
    instance = types.SimpleNamespace(params=out_of_scope_params)
    reasons = motion_calculus_in_scope(instance)
    assert any(needle in r for r in reasons), (
        f"predicate missed the out-of-scope draw {out_of_scope_params}: {reasons}"
    )


@pytest.mark.scope
@pytest.mark.parametrize(
    "out_of_scope_params, needle",
    [
        # a=-2 ≤ 0 ⇒ Q(x)=-2x+b/x is unbounded below on x>0, no minimum.
        ({"a": -2, "b": 8}, "unbounded below"),
        # b=-8 ≤ 0 ⇒ Q'(x)=a-b/x²=a+8/x²>0 for all x>0, no stationary point.
        ({"a": 2, "b": -8}, "no minimum to find"),
    ],
)
def test_optimisation_solve_predicate_has_teeth(
    out_of_scope_params: dict, needle: str
) -> None:
    """Non-tautological control for optimisation_solve: re-derives the signs of a and b
    from the presented Q(x)=a·x+b/x and flags a ≤ 0 (unbounded below) or b ≤ 0 (Q′ never
    zero on x>0) — either way no genuine minimum for the ask to find."""
    instance = types.SimpleNamespace(params=out_of_scope_params)
    reasons = optimisation_solve_in_scope(instance)
    assert any(needle in r for r in reasons), (
        f"predicate missed the out-of-scope draw {out_of_scope_params}: {reasons}"
    )


@pytest.mark.scope
@pytest.mark.parametrize(
    "out_of_scope_params, needle",
    [
        # sin60°·cosec45° = (√3/2)·√2 = √6/2 — a surd beyond √2/√3.
        (
            {"func1": "sin", "angle1": 60, "func2": "cosec", "angle2": 45, "op": "*"},
            "surd beyond √2/√3",
        ),
        # sin45° − sin45° = 0 — a trivially-zero result.
        (
            {"func1": "sin", "angle1": 45, "func2": "sin", "angle2": 45, "op": "-"},
            "trivially-zero",
        ),
    ],
)
def test_trig_special_angles_predicate_has_teeth(
    out_of_scope_params: dict, needle: str
) -> None:
    """Non-tautological control for trig_special_angles: re-evaluates the presented
    fₙ(θ) expression from scratch and flags an answer carrying √6 (a √2-term times a
    √3-term) or collapsing to zero — neither is a Gr10 exact-form evaluation."""
    instance = types.SimpleNamespace(params=out_of_scope_params)
    reasons = trig_special_angles_in_scope(instance)
    assert any(needle in r for r in reasons), (
        f"predicate missed the out-of-scope draw {out_of_scope_params}: {reasons}"
    )


@pytest.mark.scope
@pytest.mark.parametrize(
    "predicate, out_of_scope_params",
    [
        # a=3,b=4 ⇒ R=5; k=5 ⇒ |k|≥R, sin(x−φ)=1 has one solution, not two.
        (rform_solve_in_scope, {"a": 3, "b": 4, "k": 5}),
        # a=1,b=1 ⇒ R=√2≈1.41; k=5 ≫ R, the line never cuts the wave.
        (trig_graph_solve_in_scope, {"a": 1, "b": 1, "n": 1, "k": 5}),
    ],
)
def test_rform_solvability_predicates_have_teeth(
    predicate, out_of_scope_params: dict
) -> None:
    """Non-tautological control for the two solve archetypes: re-derives R=√(a²+b²)
    from the presented coefficients and flags k ≥ R, where the 'two solutions' the ask
    presumes do not exist."""
    instance = types.SimpleNamespace(params=out_of_scope_params)
    reasons = predicate(instance)
    assert any("≥ amplitude" in r for r in reasons), (
        f"predicate missed the out-of-scope draw {out_of_scope_params}: {reasons}"
    )


@pytest.mark.scope
@pytest.mark.parametrize(
    "out_of_scope_params, needle",
    [
        # "Forgot to reject u≤0": the stored valid set keeps the non-positive root −3.
        (
            {
                "base": 2,
                "b_coef": -1,
                "c_coef": -12,
                "candidate_u": frozenset({-3, 4}),
                "valid_u": frozenset({-3, 4}),
                "x_roots": frozenset({2}),
            },
            "stored valid",
        ),
        # A "valid" u that is not a power of k → x = log_k(u) is non-integer.
        (
            {
                "base": 2,
                "b_coef": -8,
                "c_coef": 12,
                "candidate_u": frozenset({2, 6}),
                "valid_u": frozenset({2, 6}),
                "x_roots": frozenset({1}),
            },
            "not a power of 2",
        ),
    ],
)
def test_exponential_equation_predicate_has_teeth(
    out_of_scope_params: dict, needle: str
) -> None:
    """Non-tautological control for exponential_equation: re-solves the quadratic in
    u=k^x from the presented coefficients, independently applies the u>0 rejection and
    the x=log_k(u) back-substitution, and flags a stored valid-set that keeps a
    non-positive u or an x-root that isn't log_k of a kept power of k."""
    instance = types.SimpleNamespace(params=out_of_scope_params)
    reasons = exponential_equation_in_scope(instance)
    assert any(needle in r for r in reasons), (
        f"predicate missed the out-of-scope draw {out_of_scope_params}: {reasons}"
    )


def test_sweep_report_is_informative_on_failure() -> None:
    """A failing sweep must name the offending seed + params so the author can replay.
    Drive it with a deliberately-broken predicate that rejects everything."""
    engine = Engine(registry=InMemoryRegistry(PROBLEMS))
    report = sweep(
        engine,
        "monic_factorise",
        lambda inst: ["deliberately rejected"],
        seeds=range(10),
    )
    assert not report.ok
    assert len(report.violations) == 10
    summary = report.summary()
    assert "monic_factorise" in summary
    assert "seed=" in summary
