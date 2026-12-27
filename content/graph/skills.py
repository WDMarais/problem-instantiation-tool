"""
Which graph nodes each modelled skill is: the join between the problem models'
moves and the prerequisite graph.

A skill is a qualified op, ``"<catalogue>.<op>"`` (``srs.items.qualify``). The
graph's ids are the corpus's ops and ours, a different vocabulary at a different
grain, so the join is written by hand, here, with a reason per pair.

The rule is the graph's own for ``requires``: a skill maps to a node only if every
way of doing the step, as the model defines it, is that move. A pass on the step
then credits the node, and with it ``below(node)``. A step that leaves the method
open (a quadratic's roots, by factorising or by the formula) maps to no node: it
is in ``UNPLACED``, with why, so it is not mistaken for one nobody looked at.
Bookkeeping steps (packing a pair, adding two answers) are in neither.

Algebra cluster only, so far.
"""

from __future__ import annotations

NODES_OF: dict[str, dict[str, str]] = {
    # factorised_roots: k(x − m)(x − n) = 0
    "zero_product.nonzero": {
        "idea.zero_product": "k ≠ 0, so k can't be the factor that is 0",
    },
    "zero_product.zero_of": {
        "solve.zero_product": "one factor of the product set to 0 and solved",
    },
    # reciprocal_simultaneous: a line and p/x + q/y = k
    "simultaneous.isolated": {
        "rearrange.make_subject": "u = c − b·v from the line",
    },
    "simultaneous.cleared": {
        "substitute.eliminate": "u replaced by the line's expression in v",
        "rearrange.clear_fractions": "multiplied through by xy",
        "rearrange.expand": "the brackets the substitution leaves multiplied out",
        "algebra.collect_like_terms": "the x², x and constant terms gathered",
        "rearrange.standard_form.quadratic": "brought to one side, square term first",
    },
    "simultaneous.pairs": {
        "substitute.back": "each root put back into the line for the other letter",
    },
    # exponential_equation_two_unknowns: sums of powers of two primes
    "prime_powers.bracket": {
        "exponent.factor_common_power": "b^(v+hi) ± b^(v+lo) = b^(v+lo)(b^(hi−lo) ± 1)",
    },
    "prime_powers.exact_power": {
        "exponent.prime_base": "the bracket's value written as a power of the prime",
    },
    "prime_powers.exponent": {
        "exponent.equate": "equal powers of one prime, so the exponents agree",
    },
    # shared by the function families
    "parabola.expand": {
        "rearrange.expand": "a vertex or factorised form multiplied out",
    },
    "cubic.expand": {
        "rearrange.expand": "the brackets of the cubic multiplied out",
    },
    "parabola.evaluate": {
        "substitute.value": "a number put in for x and worked out",
    },
    "cubic.evaluate": {
        "substitute.value": "a number put in for x and worked out",
    },
    "lines.y_at": {
        "substitute.value": "y = mx + c at a given x",
    },
    # ── run 8, stream F: factorising (write only under your own) ──
    # quadratic_factor: ax² + bx + c = 0, by factorising; the op is the draw's shape
    "factorising.trinomial": {
        "factorise.trinomial": "ax² + bx + c, no term missing, written as brackets",
    },
    "factorising.common_factor": {
        "factorise.common": "ax² + bx = kx(x − r): the common factor taken out",
    },
    "factorising.difference_of_squares": {
        "factorise.difference_of_squares": "k(x² − r²) = k(x − r)(x + r)",
    },
    "zero_product.each_zero": {
        "solve.zero_product": "each factor of the product set to 0 and solved",
    },
    # monic_factorise: x² + bx + c = 0 by way of m + n and mn
    "factorising.m_and_n": {
        "factorise.trinomial_monic": "m and n found from their product and sum",
    },
    # factorise_enumerate and factorise_sign_case: steps inside that search
    "factorising.factor_pairs": {
        "number.factor_pairs": "every pair of whole numbers with product |mn| listed",
    },
    "factorising.signs_of_product": {
        "idea.sign_of_product": "mn > 0: m and n have the same sign; mn < 0: opposite",
    },
    # ── end of stream F ──
    # ── run 8, stream L: linear (write only under your own) ──
    # linear_add_pos: x + a = b
    "linear.solve": {
        "solve.linear": "the whole of a linear equation solved for x",
    },
    # linear_expand: a − b(cx − d) = −(x − e); adding the left side's two constants
    # is arithmetic, so it is in neither table
    "linear.expand": {
        "rearrange.expand": "a number times a bracket, multiplied out term by term",
    },
    "linear.gather": {
        "equation.balance": "terms taken across = by doing the same to both sides",
        "algebra.collect_like_terms": "the two x terms become one",
    },
    # kx = m has no constant to move, so it is not yet solve.linear
    "linear.divide": {
        "equation.balance": "both sides divided by the x coefficient",
    },
    # linear_literal: ax − bq = cx
    "linear.make_subject": {
        "rearrange.make_subject": "(a − c)x = bq turned into x in terms of q",
    },
    # linear_rational: Ax/(x − p) + Bx/(x − q) = (kx² + C)/((x − p)(x − q))
    "linear.clear_fractions": {
        "rearrange.clear_fractions": "both sides multiplied by (x − p)(x − q)",
    },
    "linear.expand_quadratic": {
        "rearrange.expand": "Ax(x − q) and Bx(x − p) multiplied out",
        "algebra.collect_like_terms": "the two x² terms, and the two x terms, added",
    },
    "linear.cancel_squares": {
        "equation.balance": "the same x² term taken from both sides",
    },
    # linear_double_inequality: p < ax + b < q
    "linear.between": {
        "inequality.notation": "5 > x > −1 read, and written −1 < x < 5",
    },
    # ── end of stream L ──
    # ── run 8, stream Q: quadratic (write only under your own) ──
    # ── end of stream Q ──
    # ── run 8, stream E: exponents (write only under your own) ──
    # ── end of stream E ──
}

UNPLACED: dict[str, str] = {
    "parabola.solve_zero": "a quadratic's roots: by factorising or by the formula",
    "parabola.solve_equal": "f = g: linear or quadratic, by any method",
    "simultaneous.roots": "the quadratic in v: by factorising or by the formula",
    "cubic.zeros": "a cubic's roots: by the factor theorem, the graph or given factors",
    # ── run 8, stream F: factorising (write only under your own) ──
    "factorising.sum_and_product": (
        "m + n = −b and mn = c read off the coefficients: sets up "
        "factorise.trinomial_monic, but a pass would credit its search and the factor "
        "pairs under it"
    ),
    "factorising.sign_case": (
        "both positive or both negative from the sum's sign: no node for the sign of "
        "a sum, and it finds neither m nor n"
    ),
    "factorising.brackets": (
        "(x − m)(x − n) written from m and n already found: no search left in it"
    ),
    # ── end of stream F ──
    # ── run 8, stream L: linear (write only under your own) ──
    "linear.excluded": "the values a denominator rules out: the graph has no node yet",
    "linear.subtract_from_parts": (
        "an inequality's three parts, not an equation's two sides: no node yet"
    ),
    "linear.divide_parts": (
        "the signs reverse when dividing by a negative: the graph has no node yet"
    ),
    # ── end of stream L ──
    # ── run 8, stream Q: quadratic (write only under your own) ──
    # ── end of stream Q ──
    # ── run 8, stream E: exponents (write only under your own) ──
    # ── end of stream E ──
}
