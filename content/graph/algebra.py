"""
The algebra cluster (Paper 1, Q1 and friends): equations, inequalities, factorising,
exponents and surds.

The top is the algebra ops the corpus tags name, heaviest first (by ticks across 24
papers: ``solve.zero_product``, ``rearrange.standard_form.quadratic``,
``factorise.trinomial``, ``solve.quadratic_formula``, …). Ids that are corpus ops keep
the corpus's name, so a node's marks can be read off the tags. Ids the corpus doesn't
have are ours: the moves underneath that no Gr 12 memo ticks, because by Gr 12 they are
assumed.

Some nodes are ideas rather than procedures ("a product is 0 only when a factor is",
"squaring can add a root"). They are in because a Gr 12 move fails without them, and a
student who fails on them needs the idea, not more drill on the move above.
"""

from __future__ import annotations

from content.graph import Attachment, Graph, Node

# Corpus algebra ops left out, and why. Their ticks still count towards a paper's
# marks; they just have nothing under them in this cluster yet.
LEFT_OUT: dict[str, str] = {
    "model.equation_from_words": "setting up an equation from words is its own cluster",
    "pattern.generalise": "number patterns: the sequences cluster",
    "number.parity": "number-theory flavour, one question",
    "rearrange.simplify": "the tags use it for any tidying; too broad to be a move",
    "solve.power": "x^(p/q) = k: comes with the exponent nodes in a second pass",
    "solve.exponential": "logarithms: the functions cluster",
}

NODES: list[Node] = [
    # ── the top: corpus ops ───────────────────────────────────────────────────────
    Node(
        "solve.zero_product",
        "from (x − a)(x − b) = 0, write x = a or x = b",
        requires={
            "idea.zero_product": "the move is this idea, applied",
            "solve.linear": "each factor = 0 is a linear equation",
        },
        caps_grade=10,
        probes=("factorised_roots", "quadratic_factor"),
    ),
    Node(
        "rearrange.standard_form.quadratic",
        "get a quadratic equation to ax² + bx + c = 0",
        requires={
            "equation.balance": "terms move across = by doing the same to both sides",
        },
        caps_grade=10,
    ),
    Node(
        "rearrange.expand",
        "multiply out the brackets in an expression",
        requires={
            "expand.distribute": "every expansion is a(b + c), done term by term",
        },
        caps_grade=9,
        probes=("linear_expand",),
    ),
    Node(
        "factorise.trinomial",
        "write ax² + bx + c as (px + q)(rx + s)",
        requires={
            "number.factor_pairs": "every method searches factor pairs",
        },
        attached=(
            Attachment(
                "inverse_of", "expand.binomial_product", "expanding run backwards"
            ),
        ),
        caps_grade=10,
        probes=("trinomial_factorise",),
    ),
    Node(
        "factorise.common",
        "take out a common factor: 3x² − 6x = 3x(x − 2)",
        requires={
            "number.hcf": "the factor taken out is the highest common one",
        },
        attached=(
            Attachment("inverse_of", "expand.distribute", "a(b + c) read backwards"),
        ),
        caps_grade=9,
    ),
    Node(
        "factorise.difference_of_squares",
        "write a² − b² as (a − b)(a + b)",
        requires={
            "number.squares": "a and b are read off as the terms' square roots",
        },
        attached=(
            Attachment(
                "inverse_of", "expand.binomial_product", "(a − b)(a + b) multiplied out"
            ),
        ),
        caps_grade=9,
    ),
    Node(
        "solve.quadratic_formula",
        "solve ax² + bx + c = 0 with the formula, exact or rounded",
        requires={
            "rearrange.standard_form.quadratic": "a, b and c are read off the = 0 form",
            "substitute.value": "the formula is a, b and c substituted",
        },
        caps_grade=10,
        probes=("quadratic_formula",),
    ),
    Node(
        "inequality.critical_values",
        "the x-values where a quadratic inequality's expression is 0",
        attached=(
            Attachment(
                "deeper_iteration_of",
                "solve.zero_product",
                "the same roots, read as where the sign can change",
            ),
        ),
        caps_grade=11,
        probes=("quadratic_inequality",),
    ),
    Node(
        "inequality.sign_analysis",
        "from the critical values, the x-values where the expression is < 0 or > 0",
        requires={
            "inequality.notation": "the answer is written x < a or x > b, or a < x < b",
        },
        attached=(
            Attachment(
                "same_idea",
                "idea.sign_of_product",
                "a sign chart is the sign rule, region by region",
            ),
        ),
        caps_grade=11,
        probes=("quadratic_inequality",),
    ),
    Node(
        "rearrange.isolate_radical",
        "get the surd alone on one side before squaring",
        requires={"equation.balance": "it is moving terms across ="},
        caps_grade=11,
        probes=("surd_equation",),
    ),
    Node(
        "rearrange.square_both_sides",
        "square both sides of an equation with a surd",
        requires={"surd.square": "(√(x + 3))² = x + 3"},
        caps_grade=11,
        probes=("surd_equation",),
    ),
    # The corpus ticks select.reject_extraneous in two places that need different
    # ideas: after squaring a surd equation (this node), and 2^x = −4 after a
    # u = 2^x substitution (select.reject_nonpositive_power, below). One node for
    # both would let a pass in one credit the other.
    Node(
        "select.reject_extraneous",
        "check each root of a squared surd equation; reject the false ones",
        requires={
            "idea.squaring_adds_roots": "knowing a root can be false is why we check",
            "surd.principal_root": "the check evaluates √ as the non-negative root",
            "substitute.value": "the check is substituting back",
        },
        caps_grade=11,
        probes=("surd_equation",),
    ),
    Node(
        "rearrange.make_subject",
        "y = 3 − x from x + y = 3: one letter in terms of the other",
        requires={"equation.balance": "the same move as solving, with a letter left"},
        caps_grade=10,
        probes=("linear_literal",),
    ),
    Node(
        "substitute.eliminate",
        "put y = 3 − x into the other equation, so it has one letter",
        attached=(
            Attachment(
                "deeper_iteration_of",
                "substitute.value",
                "an expression goes in for a letter, not a number",
            ),
        ),
        caps_grade=11,
        probes=("nonlinear_simultaneous",),
    ),
    Node(
        "substitute.back",
        "put each x back into the simpler equation to find its y",
        requires={
            "substitute.value": "it is substitution, pairing each x with its own y"
        },
        caps_grade=11,
        probes=("nonlinear_simultaneous",),
    ),
    Node(
        "rearrange.clear_fractions",
        "multiply through by the lowest common denominator",
        requires={
            "fraction.lcd": "the LCD of the denominators, letters included",
            "equation.balance": "every term on both sides is multiplied",
        },
        caps_grade=10,
        probes=("linear_rational",),
    ),
    Node(
        "solve.linear",
        "solve ax + b = c",
        requires={"equation.balance": "the method"},
        caps_grade=8,
        probes=("linear_add_pos",),
    ),
    Node(
        "substitute.value",
        "put a number in for a letter and work it out; a negative goes in brackets",
        caps_grade=8,
    ),
    Node(
        "exponent.prime_base",
        "write 8, 1/4 or √2 as a power of 2",
        requires={"number.prime_factorise": "8 = 2 × 2 × 2: the base is a prime"},
        caps_grade=10,
        probes=("exponential_common_base",),
    ),
    Node(
        "exponent.equate",
        "from 2^(x+1) = 2^5, write x + 1 = 5",
        requires={
            "idea.equal_powers": "same base, so the exponents are equal",
        },
        caps_grade=10,
        probes=("exponential_common_base",),
    ),
    Node(
        "exponent.split_power",
        "write 2^(x+1) as 2 · 2^x",
        requires={"exponent.product_law": "it is aᵐ⁺ⁿ = aᵐ · aⁿ read backwards"},
        caps_grade=10,
        probes=("exponential_equation_split", "exponent_simplify_constant"),
    ),
    Node(
        "exponent.factor_common_power",
        "write 2^(x+1) + 2^x as 2^x(2 + 1)",
        requires={
            "exponent.split_power": "each term is split first",
            "factorise.common": "then 2^x is the common factor",
        },
        caps_grade=10,
        probes=("exponential_common_base", "exponent_simplify_constant"),
    ),
    Node(
        "substitute.variable",
        "let u = 2^x, so 4^x − 2^x − 2 = 0 becomes u² − u − 2 = 0",
        requires={
            "exponent.product_law": "4^x = (2^x)² makes it a quadratic in u",
        },
        caps_grade=11,
        probes=(
            "exponential_equation",
            "exponential_equation_split",
            "exponential_equation_lead",
        ),
    ),
    # ── underneath: moves the Gr 12 memos assume ──────────────────────────────────
    Node(
        "select.reject_nonpositive_power",
        "2^x = −4 has no solution: a positive base to any power is positive",
        attached=(
            Attachment(
                "same_idea",
                "select.reject_extraneous",
                "reject a root the original equation can't have",
            ),
        ),
        caps_grade=10,
    ),
    Node(
        "idea.zero_product",
        "a product is 0 only when one of its factors is 0 (and only for 0)",
        caps_grade=10,
    ),
    Node(
        "idea.sign_of_product",
        "the sign of a product from the signs of its factors",
        caps_grade=11,
        probes=("factorise_sign_case",),
    ),
    Node(
        "idea.squaring_adds_roots",
        "a² = b² also holds when a = −b: squaring can add a root",
        caps_grade=11,
    ),
    Node(
        "idea.equal_powers",
        "2^m = 2^n only when m = n",
        caps_grade=10,
    ),
    Node(
        "equation.balance",
        "do the same to both sides of an equation",
        caps_grade=8,
    ),
    Node(
        "inequality.notation",
        "read and write x < a, a ≤ x < b, and 'or' for two pieces",
        caps_grade=10,
        probes=("linear_double_inequality",),
    ),
    Node(
        "algebra.collect_like_terms",
        "add the terms that are the same power of x",
        caps_grade=8,
    ),
    Node(
        "expand.distribute",
        "a(b + c) = ab + ac",
        caps_grade=8,
    ),
    Node(
        "expand.binomial_product",
        "(x + a)(x + b) = x² + (a + b)x + ab",
        requires={
            "expand.distribute": "each term of one bracket multiplies the other",
            "algebra.collect_like_terms": "the two x terms become one",
        },
        attached=(Attachment("special_case_of", "rearrange.expand", "two brackets"),),
        caps_grade=9,
    ),
    Node(
        "expand.square_binomial",
        "(x + a)² = x² + 2ax + a², not x² + a²",
        requires={"expand.binomial_product": "(x + a)² is (x + a)(x + a)"},
        attached=(
            Attachment("special_case_of", "rearrange.expand", "a bracket squared"),
        ),
        caps_grade=9,
    ),
    Node(
        "factorise.trinomial_monic",
        "x² + bx + c = (x + m)(x + n): find m and n with m + n = b and mn = c",
        requires={
            "number.factor_pairs": "the search is through the factor pairs of c",
        },
        attached=(Attachment("special_case_of", "factorise.trinomial", "a = 1"),),
        caps_grade=9,
        probes=("monic_factorise", "factorise_enumerate", "quadratic_factor"),
    ),
    Node(
        "fraction.lcd",
        "the lowest common denominator of fractions, letters included",
        caps_grade=9,
    ),
    Node(
        "surd.square",
        "(√a)² = a for a ≥ 0",
        caps_grade=9,
    ),
    Node(
        "surd.principal_root",
        "√9 = 3, not ±3: the √ sign means the non-negative root",
        caps_grade=9,
    ),
    Node(
        "exponent.product_law",
        "aᵐ · aⁿ = aᵐ⁺ⁿ, and the other laws of exponents with it",
        caps_grade=9,
        probes=("exponent_variable_simplify", "exponent_algebraic_simplify"),
    ),
    Node(
        "number.factor_pairs",
        "every pair of whole numbers whose product is a given number",
        caps_grade=7,
        probes=("factorise_enumerate",),
    ),
    Node(
        "number.hcf",
        "the highest common factor of two numbers or terms",
        caps_grade=7,
    ),
    Node(
        "number.prime_factorise",
        "write a whole number as a product of primes",
        caps_grade=7,
    ),
    Node(
        "number.squares",
        "the square numbers, and seeing 4x² or 49 as a square",
        caps_grade=7,
    ),
]

ALGEBRA = Graph.of("algebra", NODES)
