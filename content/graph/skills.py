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
    "parabola.expand_factored": {
        "expand.binomial_product": "a(x − x₁)(x − x₂): the two brackets multiplied",
    },
    "parabola.expand_vertex_form": {
        "expand.square_binomial": "a(x − p)² + q: the bracket squared",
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
    "factorising.monic_trinomial": {
        "factorise.trinomial_monic": "x² + bx + c, no term missing, as its brackets",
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
    # trinomial_factorise: ax² + bx + c, a > 1 and no common factor
    "factorising.trinomial": {
        "factorise.trinomial": "ax² + bx + c, a > 1, as (px + q)(rx + s)",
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
    # quadratic_formula: ax² + bx + c = 0 with irrational roots, to 2 dp
    "quadratics.discriminant": {
        "substitute.value": "a, b and c put into b² − 4ac and worked out",
    },
    "quadratics.formula_roots": {
        "solve.quadratic_formula": "the step is the formula with a, b and D put in",
    },
    # quadratic_inequality: ax² + bx + c against 0
    "quadratics.critical_values": {
        "inequality.critical_values": "each factor's zero, where the sign can change",
    },
    "quadratics.where_holds": {
        "inequality.sign_analysis": "the critical values and the sign give the region",
    },
    # surd_equation: √(ax + b) ∓ x = c
    "quadratics.isolate_radical": {
        "rearrange.isolate_radical": "the x term moved across, the surd left alone",
    },
    "quadratics.square_sides": {
        "rearrange.square_both_sides": "√A = B gives A = B²",
    },
    "quadratics.standard_form": {
        "rearrange.standard_form.quadratic": "every term on one side, = 0",
    },
    "quadratics.survivors": {
        "select.reject_extraneous": "each candidate tested in the unsquared equation",
    },
    # nonlinear_simultaneous: a line and a parabola, both y = …
    "simultaneous.equated": {
        "substitute.eliminate": "y replaced by the line's expression in x",
    },
    # nonlinear_simultaneous_conic: a line and Ax² + Bxy + Cy² = D
    "simultaneous.made_subject": {
        "rearrange.make_subject": "x or y from ax + by = c",
    },
    "simultaneous.put_in": {
        "substitute.eliminate": "u replaced by the line's expression in v",
    },
    # nonlinear_simultaneous_words: x = y + k and nxy = x² + d (or y² + d)
    "simultaneous.put_in_sides": {
        "substitute.eliminate": "x replaced by y + k on both sides",
    },
    "simultaneous.expanded_sides": {
        "rearrange.expand": "n(y + k)y always leaves a bracket to multiply out",
    },
    # reciprocal_simultaneous's middle steps, once one step on five nodes
    "simultaneous.substituted": {
        "substitute.eliminate": "u replaced by the line's expression in v",
    },
    "simultaneous.cleared": {
        "rearrange.clear_fractions": "multiplied through by xy",
    },
    "simultaneous.expanded": {
        "rearrange.expand": "the brackets the substitution leaves multiplied out",
        "algebra.collect_like_terms": "the left side always has like terms in v",
    },
    "simultaneous.one_side": {
        "rearrange.standard_form.quadratic": "brought to one side, square term first",
    },
    # ── end of stream Q ──
    # ── run 8, stream E: exponents (write only under your own) ──
    # exponential_common_base: a^(x+k) + a^x = N (its other moves are prime_powers')
    "exponents.power_alone": {
        "equation.balance": "c · a^x = N with both sides divided by c",
    },
    # exponential_equation, _split and _lead: a·k^(2x) + b·k^x + c = 0
    "exponents.split": {
        "exponent.split_power": "b^(x+k) written as b^k · b^x",
    },
    "exponents.in_u": {
        "substitute.variable": "u = k^x, and k^(2x) = u²",
    },
    "exponents.positive_only": {
        "select.reject_nonpositive_power": "k^x > 0 decides which u are kept",
    },
    "exponents.equate_each": {
        "exponent.prime_base": "each u written as a power of the prime k",
        "exponent.equate": "k^x = k^n, so x = n",
    },
    # exponent_variable_simplify and exponent_algebraic_simplify
    "exponents.one_power": {
        "exponent.product_law": "(b^p)^n · b^d = b^(pn+d)",
    },
    "exponents.weighted_bracket": {
        "exponent.factor_common_power": "k·b^hi − m·b^lo = b^lo(k·b^(hi−lo) − m)",
    },
    "exponents.quotient": {
        "exponent.product_law": "b^hi / b^lo = b^(hi−lo), the division law",
    },
    "exponents.monomial_power": {
        "exponent.product_law": "(c·x^i)^p = c^p · x^(ip), the power law",
    },
    "exponents.monomial_product": {
        "exponent.product_law": "x^i · x^j = x^(i+j)",
    },
    "exponents.less_a_power": {
        "algebra.collect_like_terms": "c·x^i − x^i = (c − 1)x^i",
    },
    # ── end of stream E ──
    # line_and_inverse: x = my + c
    "inverse.y_subject": {
        "rearrange.make_subject": "y = (x − c)/m from x = my + c",
    },
    # log_find_unknown, once the log is written as a power
    "exponents.as_power": {
        "exponent.prime_base": "8 = 2^3 and 1/9 = 3^(−2): a number as a power",
    },
    "exponents.common_base": {
        "exponent.prime_base": "9 and 27 both written as powers of 3",
    },
    "exponents.equate": {
        "exponent.equate": "r^(mx) = r^n, so mx = n",
    },
    "exponents.power_of_power": {
        "exponent.product_law": "(r^m)^c = r^(mc), the power law",
    },
}

UNPLACED: dict[str, str] = {
    "parabola.solve_zero": "a quadratic's roots: by factorising or by the formula",
    "parabola.solve_equal": "f = g: linear or quadratic, by any method",
    "simultaneous.more_or_less": (
        "a sentence written as an equation: model.equation_from_words, which this "
        "cluster leaves out (content.graph.algebra.LEFT_OUT)"
    ),
    "simultaneous.roots": "the quadratic in v: by factorising or by the formula",
    "cubic.zeros": "a cubic's roots: by the factor theorem, the graph or given factors",
    # ── run 8, stream F: factorising (write only under your own) ──
    "factorising.scaled_trinomial": (
        "a divides b and c: a taken out and then a monic trinomial, or the brackets "
        "found straight from ax² + bx + c, as in (2x + 6)(x − 1)"
    ),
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
    "quadratics.factorised": "a common factor, a difference of squares or a "
    "trinomial, whichever the draw gives",
    "quadratics.roots": "the squared equation's roots: by factorising or the formula",
    "quadratics.rounded": "rounding to 2 dp: the graph has no node for it",
    # ── end of stream Q ──
    # ── run 8, stream E: exponents (write only under your own) ──
    "exponents.u_roots": "the quadratic in u: by factorising or by the formula",
    "exponents.cancelled": "a common factor cancelled in a fraction: no node yet",
    "exponents.times": "two numbers multiplied: arithmetic, below this graph",
    # ── end of stream E ──
    "exponents.power": "a whole power worked out: arithmetic, below this graph",
    "exponents.undo": "both sides to the power 1/c: the graph has no node yet",
    "logs.exponential_form": "the definition of a log: the graph has no node yet",
    "logs.to_log": "the definition of a log: the graph has no node yet",
    "logs.to_power": "the definition of a log: the graph has no node yet",
    "logs.base_of": "x^c = k for whole c, x > 0: the graph has no node yet",
}
