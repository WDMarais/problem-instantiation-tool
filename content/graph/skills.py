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
    # ── end of stream F ──
    # ── run 8, stream L: linear (write only under your own) ──
    # ── end of stream L ──
    # ── run 8, stream Q: quadratic (write only under your own) ──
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
}

UNPLACED: dict[str, str] = {
    "parabola.solve_zero": "a quadratic's roots: by factorising or by the formula",
    "parabola.solve_equal": "f = g: linear or quadratic, by any method",
    "simultaneous.roots": "the quadratic in v: by factorising or by the formula",
    "cubic.zeros": "a cubic's roots: by the factor theorem, the graph or given factors",
    # ── run 8, stream F: factorising (write only under your own) ──
    # ── end of stream F ──
    # ── run 8, stream L: linear (write only under your own) ──
    # ── end of stream L ──
    # ── run 8, stream Q: quadratic (write only under your own) ──
    # ── end of stream Q ──
    # ── run 8, stream E: exponents (write only under your own) ──
    "exponents.u_roots": "the quadratic in u: by factorising or by the formula",
    "exponents.cancelled": "a common factor cancelled in a fraction: no node yet",
    "exponents.times": "two numbers multiplied: arithmetic, below this graph",
    # ── end of stream E ──
}
