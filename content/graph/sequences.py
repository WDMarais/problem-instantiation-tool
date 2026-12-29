"""
The sequences cluster (Paper 1, Q2 and Q3): arithmetic, geometric and quadratic
patterns, and their series.

The top is the sequences ops the corpus tags name (``caps: sequences_series``), under
the corpus's names. Two nodes are ours: finding which term has a value, and how many
terms make a sum. The tags write those as ``equate.value`` and ``solve.linear``, which
says how the last line goes, not that a formula is being run backwards.

The edges are few, by the graph's rule (``content.graph``): d sits under Tₙ because
every way to Tₙ uses it. A sum's formula doesn't sit under anything: Sₙ from the first
and last terms needs no d. The three kinds of pattern need nothing from each other.
"""

from __future__ import annotations

from content.graph import Attachment, Graph, Node

_ALGEBRA = "a move of the algebra cluster (content.graph.algebra)"
_INEQUALITY = (
    "solved by moves of the algebra cluster (equation.balance, inequality.notation)"
)
_FUNCTIONS = "Tₙ read as a quadratic function: the functions cluster"
_CALCULUS = "Tₙ differentiated as if n were continuous: the calculus cluster"

# Ops the tags use in sequences questions that are no node here, and why.
LEFT_OUT: dict[str, str] = {
    "solve.linear": _ALGEBRA,
    "substitute.value": _ALGEBRA,
    "rearrange.standard_form.quadratic": _ALGEBRA,
    "rearrange.expand": _ALGEBRA,
    "factorise.trinomial": _ALGEBRA,
    "solve.zero_product": _ALGEBRA,
    "exponent.prime_base": _ALGEBRA,
    "exponent.equate": _ALGEBRA,
    "solve.linear_inequality": _INEQUALITY,
    "inequality.between_bounds": _INEQUALITY,
    "solve.power": "x^(p/q) = k: comes with the exponent nodes in a second pass",
    "solve.exponential": "logarithms: the functions cluster",
    "function.axis_of_symmetry": _FUNCTIONS,
    "function.symmetric_points": _FUNCTIONS,
    "transform.translation_step": _FUNCTIONS,
    "calculus.derivative.power_rule": _CALCULUS,
    "calculus.stationary_condition": _CALCULUS,
    "rearrange.simplify": "the tags use it for any tidying; too broad to be a move",
    "equate.value": "setting a formula equal to a value: part of series.term_position "
    "and series.terms_for_sum here",
    "equate.relation": "an equation between two of a question's own quantities: "
    "different in every question",
    "substitute.expression": "a letter's expression put into a formula: any formula",
    "select.naturals": "keeping the whole positive n: the end of series.term_position "
    "and series.terms_for_sum",
    "select.compare": "comparing two numbers: arithmetic, below this graph",
}

NODES: list[Node] = [
    # ── arithmetic ────────────────────────────────────────────────────────────────
    Node(
        "series.arith.common_difference",
        "find d of an arithmetic sequence: the same number is added every time",
        attached=(
            Attachment(
                "same_idea", "series.geo.common_ratio", "added each time, or multiplied"
            ),
        ),
        caps_grade=9,
        probes=("arith_seq_nth_term_formula", "arith_series_sum"),
    ),
    Node(
        "series.arith.term",
        "work out one term of an arithmetic sequence: Tₖ = a + (k − 1)d",
        requires={
            "series.arith.common_difference": "by the formula or by counting on, "
            "every way steps by d",
        },
        caps_grade=9,
        probes=("arith_seq_find_term",),
    ),
    Node(
        "series.arith.general_term",
        "write Tₙ = a + (n − 1)d for an arithmetic sequence",
        requires={
            "series.arith.common_difference": "d is the number in front of n",
        },
        caps_grade=9,
        probes=("arith_seq_nth_term_formula",),
    ),
    Node(
        "series.arith.sum",
        "add n terms of an arithmetic series: Sₙ = n/2 [2a + (n − 1)d]",
        attached=(
            Attachment(
                "same_idea",
                "series.arith.sum_first_last",
                "the same sum, with the last term written out as a + (n − 1)d",
            ),
        ),
        caps_grade=12,
        probes=("arith_series_sum",),
    ),
    Node(
        "series.arith.sum_first_last",
        "add an arithmetic series from its first and last terms: Sₙ = n/2 (a + l)",
        caps_grade=12,
    ),
    # ── geometric ─────────────────────────────────────────────────────────────────
    Node(
        "series.geo.common_ratio",
        "find r of a geometric sequence: each term is multiplied by the same number",
        caps_grade=9,
        probes=("geo_seq_nth_term_formula", "geo_series_finite"),
    ),
    Node(
        "series.geo.term",
        "work out one term of a geometric sequence: Tₖ = a·rᵏ⁻¹",
        requires={
            "series.geo.common_ratio": "by the formula or term by term, every way "
            "multiplies by r",
        },
        caps_grade=12,
        probes=("geo_seq_find_term",),
    ),
    Node(
        "series.geo.general_term",
        "write Tₙ = a·rⁿ⁻¹ for a geometric sequence",
        requires={"series.geo.common_ratio": "r is the base of the power"},
        caps_grade=12,
        probes=("geo_seq_nth_term_formula",),
    ),
    Node(
        "series.geo.sum",
        "add n terms of a geometric series: Sₙ = a(rⁿ − 1)/(r − 1)",
        requires={"series.geo.common_ratio": "the formula is in a, r and n"},
        caps_grade=12,
        probes=("geo_series_finite",),
    ),
    Node(
        "series.geo.convergence_test",
        "a geometric series has a sum to infinity only when −1 < r < 1",
        requires={"series.geo.common_ratio": "the condition is on r"},
        caps_grade=12,
    ),
    Node(
        "series.geo.sum_to_infinity",
        "add a geometric series that never ends: S∞ = a/(1 − r)",
        requires={"series.geo.common_ratio": "the formula is in a and r"},
        attached=(
            Attachment(
                "special_case_of", "series.geo.sum", "Sₙ as rⁿ shrinks towards 0"
            ),
            Attachment(
                "same_idea",
                "series.geo.convergence_test",
                "there is such a sum only when the test holds",
            ),
        ),
        caps_grade=12,
        probes=("geo_series_infinite",),
    ),
    # ── either kind ───────────────────────────────────────────────────────────────
    Node(
        "series.term_position",
        "find which term has a given value: set Tₙ equal to it and solve for n",
        attached=(
            Attachment(
                "inverse_of", "series.arith.general_term", "from the value back to n"
            ),
            Attachment(
                "inverse_of", "series.geo.general_term", "from the value back to n"
            ),
        ),
        caps_grade=10,
        probes=("arith_seq_find_n", "geo_seq_find_n"),
    ),
    Node(
        "series.terms_for_sum",
        "find how many terms make a given sum: set Sₙ equal to it and solve for n",
        attached=(
            Attachment("inverse_of", "series.arith.sum", "from the sum back to n"),
            Attachment("inverse_of", "series.geo.sum", "from the sum back to n"),
        ),
        caps_grade=12,
        probes=("arith_series_find_n",),
    ),
    Node(
        "series.expand_sigma",
        "read Σ: write out its first few terms",
        caps_grade=12,
    ),
    Node(
        "series.count_terms",
        "count the terms from k = m to k = n: n − m + 1",
        attached=(
            Attachment("same_idea", "series.expand_sigma", "how many terms Σ has"),
        ),
        caps_grade=12,
    ),
    Node(
        "series.sum_between",
        "add only some of the terms: Sₙ less the sum of the ones before",
        caps_grade=12,
    ),
    # ── quadratic patterns ────────────────────────────────────────────────────────
    Node(
        "pattern.first_differences",
        "subtract each term of a pattern from the next",
        attached=(
            Attachment(
                "same_idea",
                "series.arith.common_difference",
                "the same subtraction, where the answers needn't be equal",
            ),
        ),
        caps_grade=9,
        probes=("quad_seq_nth_term_formula",),
    ),
    Node(
        "pattern.quad.second_difference",
        "find the second difference: how much each first difference changes by",
        requires={
            "pattern.first_differences": "it is the difference between those",
        },
        caps_grade=11,
        probes=("quad_seq_nth_term_formula",),
    ),
    Node(
        "pattern.quad.coefficient_relations",
        "find a, b and c of Tₙ = an² + bn + c from the differences",
        requires={
            "pattern.quad.second_difference": "a is half of it",
        },
        caps_grade=11,
        probes=("quad_seq_nth_term_formula",),
    ),
    Node(
        "pattern.quad.extend_differences",
        "carry the pattern of differences on to reach the next terms",
        requires={
            "pattern.quad.second_difference": "it is what each first difference "
            "grows by",
        },
        caps_grade=11,
        probes=("quad_seq_next_terms",),
    ),
    Node(
        "pattern.locate_difference",
        "say which two terms a given first difference lies between",
        requires={"pattern.first_differences": "it is one of those"},
        caps_grade=11,
    ),
    Node(
        "pattern.split_interleaved",
        "see two patterns taking turns, and work with each on its own",
        caps_grade=11,
    ),
]

SEQUENCES = Graph.of("sequences", NODES)
