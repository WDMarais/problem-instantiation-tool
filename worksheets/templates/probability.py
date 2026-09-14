"""
Probability templates: counting, independent events, Venn and tree diagrams,
mutually exclusive events, expected payout and the digit-count compound.
"""

from __future__ import annotations

from dataclasses import dataclass

import sympy

from content.examples.digit_count_exactly_one import digit_count_exactly_one
from worksheets.cards import ProblemCard
from worksheets.templates._compound import PartSpec, PartText, compose_parts
from worksheets.templates._format import (
    _numtex,
    _rand,
    _zar,
)

# ── probability templates (ladder 5) ─────────────────────────────────────────
#
# All values are exact (SymPy Integers / Rationals); worked_steps show the counting
# principle or probability identity substituted, then the closed value. The two Venn
# "find the intersection" types are solve-for-unknown (F1-gated); the rest are
# forward-compute from a menu (no F1 surface).


def template_counting_all(params: dict, detail: str = "full") -> ProblemCard:
    n = params["n"]
    ans = params["answer"]
    full = [
        rf"\text{{arrange }} {n} \text{{ distinct objects in a row: }} {n}!",
        rf"{n}! = {sympy.latex(ans)}",
    ]
    return ProblemCard(
        instruction=(
            f"In how many different ways can {n} different "
            f"{params['noun_plural']} be arranged {params['setting']}?"
        ),
        display_math=rf"\text{{objects: }} {', '.join(params['labels'])}",
        worked_steps=full if detail == "full" else full[-1:],
    )


def template_counting_together(params: dict, detail: str = "full") -> ProblemCard:
    n, k = params["n"], params["block_size"]
    des = params["designated"]
    ans = params["answer"]
    units = n - k + 1
    full = [
        rf"\text{{treat the {k} designated objects as one block}} "
        rf"\Rightarrow {units} \text{{ units}}",
        rf"\text{{units arrange in }} {units}!,\ \text{{block internally in }} {k}!",
        rf"{k}! \times {units}! = {sympy.latex(ans)}",
    ]
    return ProblemCard(
        instruction=(
            f"The {n} {params['noun_plural']} are arranged {params['setting']}. "
            f"In how many ways can this be done if {', '.join(des)} must stay "
            f"together?"
        ),
        display_math=rf"\text{{objects: }} {', '.join(params['labels'])}",
        worked_steps=full if detail == "full" else full[-2:],
    )


def template_counting_not_together(params: dict, detail: str = "full") -> ProblemCard:
    n = params["n"]
    des = params["designated"]
    ans = params["answer"]
    full = [
        rf"\text{{total arrangements: }} {n}!",
        rf"\text{{with {des[0]} and {des[1]} adjacent (as a block): }} "
        rf"2 \times ({n}-1)!",
        rf"{n}! - 2\times {n - 1}! = {sympy.latex(ans)}",
    ]
    return ProblemCard(
        instruction=(
            f"The {n} {params['noun_plural']} are arranged {params['setting']}. "
            f"In how many ways can this be done if {des[0]} and {des[1]} are "
            f"never next to each other?"
        ),
        display_math=rf"\text{{objects: }} {', '.join(params['labels'])}",
        worked_steps=full if detail == "full" else full[-2:],
    )


def template_independent_intersection(
    params: dict, detail: str = "full"
) -> ProblemCard:
    pa, pb, ans = params["p_a"], params["p_b"], params["answer"]
    full = [
        r"P(A \cap B) = P(A)\cdot P(B)",
        rf"= {sympy.latex(pa)} \times {sympy.latex(pb)} = {sympy.latex(ans)}",
    ]
    return ProblemCard(
        instruction=r"$A$ and $B$ are independent events. Determine $P(A \cap B)$.",
        display_math=rf"P(A) = {sympy.latex(pa)}, \quad P(B) = {sympy.latex(pb)}",
        worked_steps=full if detail == "full" else full[-1:],
    )


def template_independent_union(params: dict, detail: str = "full") -> ProblemCard:
    pa, pb, ans = params["p_a"], params["p_b"], params["answer"]
    full = [
        r"P(A \cup B) = P(A) + P(B) - P(A)\cdot P(B)",
        rf"= {sympy.latex(pa)} + {sympy.latex(pb)} "
        rf"- {sympy.latex(pa)}\times {sympy.latex(pb)}",
        rf"= {sympy.latex(ans)}",
    ]
    return ProblemCard(
        instruction=r"$A$ and $B$ are independent events. Determine $P(A \cup B)$.",
        display_math=rf"P(A) = {sympy.latex(pa)}, \quad P(B) = {sympy.latex(pb)}",
        worked_steps=full if detail == "full" else full[-2:],
    )


def template_independent_decide(params: dict, detail: str = "full") -> ProblemCard:
    pa, pb, pab = params["p_a"], params["p_b"], params["p_ab"]
    prod, verdict = params["product"], params["verdict"]
    concl = "independent" if verdict == "independent" else "not independent"
    rel = "=" if verdict == "independent" else r"\neq"
    full = [
        rf"P(A)\cdot P(B) = {sympy.latex(pa)} \times {sympy.latex(pb)} "
        rf"= {sympy.latex(prod)}",
        rf"P(A \cap B) = {sympy.latex(pab)}",
        rf"{sympy.latex(prod)} {rel} {sympy.latex(pab)} \;\Rightarrow\; "
        rf"\text{{{concl}}}",
    ]
    return ProblemCard(
        instruction=(
            r"Calculate $P(A)\cdot P(B)$ and hence state whether $A$ and $B$ are "
            r"independent."
        ),
        display_math=(
            rf"P(A) = {sympy.latex(pa)},\quad P(B) = {sympy.latex(pb)},\quad "
            rf"P(A \cap B) = {sympy.latex(pab)}"
        ),
        worked_steps=full if detail == "full" else full[-2:],
    )


def template_prob_venn_intersection(params: dict, detail: str = "full") -> ProblemCard:
    pa, pb, paub = params["p_a"], params["p_b"], params["p_aub"]
    ans = params["answer"]
    full = [
        r"P(A \cap B) = P(A) + P(B) - P(A \cup B)",
        rf"= {sympy.latex(pa)} + {sympy.latex(pb)} - {sympy.latex(paub)} "
        rf"= {sympy.latex(ans)}",
    ]
    return ProblemCard(
        instruction=r"For events $A$ and $B$, determine $P(A \cap B)$.",
        display_math=(
            rf"P(A) = {sympy.latex(pa)},\quad P(B) = {sympy.latex(pb)},\quad "
            rf"P(A \cup B) = {sympy.latex(paub)}"
        ),
        worked_steps=full if detail == "full" else full[-1:],
    )


def template_prob_count_intersection(params: dict, detail: str = "full") -> ProblemCard:
    nt, na, nb, nn = (
        params["n_total"],
        params["n_a"],
        params["n_b"],
        params["n_neither"],
    )
    ans = params["answer"]
    n_aub = nt - nn
    full = [
        rf"n(A \cup B) = n(\text{{total}}) - n(\text{{neither}}) "
        rf"= {nt} - {nn} = {n_aub}",
        rf"n(A \cap B) = n(A) + n(B) - n(A \cup B) "
        rf"= {na} + {nb} - {n_aub} = {sympy.latex(ans)}",
    ]
    return ProblemCard(
        instruction=(
            f"In a group of {nt} people, {na} do activity $A$, {nb} do activity "
            f"$B$, and {nn} do neither. How many do both?"
        ),
        display_math=(
            rf"n(A) = {na},\quad n(B) = {nb},\quad "
            rf"n(\text{{neither}}) = {nn},\quad n(\text{{total}}) = {nt}"
        ),
        worked_steps=full if detail == "full" else full[-1:],
    )


def template_tree_total_probability(params: dict, detail: str = "full") -> ProblemCard:
    p, q1, q2 = (
        params["p_branch1"],
        params["p_success_given1"],
        params["p_success_given2"],
    )
    ans = params["answer"]
    one_minus_p = 1 - p
    full = [
        r"P(\text{success}) = p\cdot q_1 + (1-p)\cdot q_2",
        rf"= {sympy.latex(p)}\times {sympy.latex(q1)} "
        rf"+ {sympy.latex(one_minus_p)}\times {sympy.latex(q2)}",
        rf"= {sympy.latex(ans)}",
    ]
    return ProblemCard(
        instruction=(
            f"A two-stage experiment involves {params['setting']}. Using the "
            f"branch probabilities below, find $P(\\text{{{params['outcome']}}})$."
        ),
        display_math=(
            rf"P(\text{{first branch}}) = {sympy.latex(p)},\quad "
            rf"q_1 = {sympy.latex(q1)},\quad q_2 = {sympy.latex(q2)}"
        ),
        worked_steps=full if detail == "full" else full[-2:],
    )


def template_tree_draw_both(params: dict, detail: str = "full") -> ProblemCard:
    ca, cb, item = params["colour_a"], params["colour_b"], params["item"]
    ra, rb, n = params["count_a"], params["count_b"], params["n_total"]
    target = params["target_colour"]
    t = ra if target == ca else rb
    ans = params["answer"]
    full = [
        rf"P(\text{{both {target}}}) = \frac{{{t}}}{{{n}}}\times "
        rf"\frac{{{t}-1}}{{{n}-1}}",
        rf"= \frac{{{t}}}{{{n}}}\times \frac{{{t - 1}}}{{{n - 1}}} "
        rf"= {sympy.latex(ans)}",
    ]
    return ProblemCard(
        instruction=(
            f"A bag holds {ra} {ca} and {rb} {cb} {item}. Two are drawn at random "
            f"without replacement. Find the probability that both are {target}."
        ),
        display_math=rf"{ra}\ \text{{{ca}}},\ {rb}\ \text{{{cb}}}\ \text{{{item}}}",
        worked_steps=full if detail == "full" else full[-1:],
    )


def template_tree_draw_one_each(params: dict, detail: str = "full") -> ProblemCard:
    ca, cb, item = params["colour_a"], params["colour_b"], params["item"]
    ra, rb, n = params["count_a"], params["count_b"], params["n_total"]
    ans = params["answer"]
    full = [
        rf"P(\text{{one of each}}) = \frac{{{ra}}}{{{n}}}\times \frac{{{rb}}}{{{n}-1}} "
        rf"+ \frac{{{rb}}}{{{n}}}\times \frac{{{ra}}}{{{n}-1}}",
        rf"= \frac{{2\times {ra}\times {rb}}}{{{n}\times {n - 1}}} "
        rf"= {sympy.latex(ans)}",
    ]
    return ProblemCard(
        instruction=(
            f"A bag holds {ra} {ca} and {rb} {cb} {item}. Two are drawn at random "
            f"without replacement. Find the probability of drawing one of each "
            f"colour."
        ),
        display_math=rf"{ra}\ \text{{{ca}}},\ {rb}\ \text{{{cb}}}\ \text{{{item}}}",
        worked_steps=full if detail == "full" else full[-1:],
    )


def template_prob_mutually_exclusive(params: dict, detail: str = "full") -> ProblemCard:
    p_a, p_aub, ans = params["p_a"], params["p_aub"], params["answer"]
    full = [
        r"\text{mutually exclusive: } P(A \text{ or } B) = P(A) + P(B)",
        rf"P(B) = P(A \text{{ or }} B) - P(A) = {_numtex(float(p_aub))} "
        rf"- {_numtex(float(p_a))}",
        rf"= {_numtex(float(ans))}",
    ]
    return ProblemCard(
        instruction=(
            "$A$ and $B$ are mutually exclusive events. Given "
            f"$P(A) = {_numtex(float(p_a))}$ and "
            f"$P(A \\text{{ or }} B) = {_numtex(float(p_aub))}$, calculate $P(B)$."
        ),
        display_math=(
            rf"P(A) = {_numtex(float(p_a))},\quad "
            rf"P(A \text{{ or }} B) = {_numtex(float(p_aub))}"
        ),
        worked_steps=full if detail == "full" else full[-1:],
    )


def template_game_expected_payout(params: dict, detail: str = "full") -> ProblemCard:
    players, price, profit = params["players"], params["price"], params["profit"]
    p_win, pool = params["p_win"], params["payout_pool"]
    winners, revenue = params["expected_winners"], params["revenue"]
    max_payout = params["max_payout"]
    keep_pct = 100 - int(profit * 100)  # % of revenue that forms the payout pool
    full = [
        rf"P(\text{{odd}}) = \tfrac{{{params['odd_faces']}}}{{{params['die_sides']}}}"
        rf" = \tfrac12,\quad P(\text{{picture}}) = "
        rf"\tfrac{{{params['picture']}}}{{{params['deck']}}} = \tfrac{{4}}{{13}}",
        rf"P(\text{{win}}) = \tfrac12 \times \tfrac{{4}}{{13}} = "
        rf"{sympy.latex(p_win)}",
        rf"\text{{revenue}} = {players} \times {_zar(float(price), 0)} = "
        rf"{_zar(float(revenue), 0)}",
        rf"\text{{payout pool}} = {keep_pct}\% \times {_zar(float(revenue), 0)} = "
        rf"{_zar(float(pool))}",
        rf"\text{{expected winners}} = {players} \times {sympy.latex(p_win)} = "
        rf"{winners}",
        rf"\text{{max payout}} = \dfrac{{{_zar(float(pool))}}}{{{winners}}} = "
        rf"{_zar(float(max_payout))}",
    ]
    return ProblemCard(
        instruction=(
            "A fun-park game: a player rolls a fair six-sided die and draws one card "
            "from a standard deck of 52 (with 16 picture cards). A player WINS on an "
            "odd number AND a picture card. Each of the "
            f"{players} players pays {_rand(float(price), 0)} to play one game in the "
            f"hour. If the owner wants a {int(profit * 100)}% profit on the hour's "
            "takings, calculate the maximum amount payable to each winner."
        ),
        # two stacked lines, not one: the single-line summary overran an A5 print column
        display_math=(
            r"\begin{gathered}\text{win: odd roll AND picture card}\\ "
            rf"{players}\ \text{{players}} \times {_zar(float(price), 0)}"
            r"\end{gathered}"
        ),
        worked_steps=full if detail == "full" else full[-3:],
    )


def template_digit_count_exactly_one(params: dict, detail: str = "full") -> ProblemCard:
    """Compound (shared-stem) card for the NSC Q11. One range of three-digit numbers
    carries both sub-parts: count those with exactly one digit ``t`` (11.1, casework),
    then the complement probability (11.2). No diagram. Engine-graded auto 1 + 1 = the
    canonical 2; the casework lines and the total/complement setup are hand-marked."""
    v = _digit_count_values(params)
    return ProblemCard(
        instruction=(
            f"Consider the three-digit numbers from ${v.start}$ up to ${v.end}$."
        ),
        display_math=rf"\{{{v.start},\ {v.start + 1},\ \dots,\ {v.end}\}}",
        worked_steps=[],
        subparts=compose_parts(DIGIT_COUNT_PARTS, digit_count_exactly_one, v, detail),
    )


@dataclass(frozen=True)
class _DigitCountValues:
    """The values the digit-count stem shares with its parts."""

    k: int  # lowest hundreds digit; the range starts at 100k
    t: int  # the digit counted
    start: int
    end: int
    total: int
    count: int  # the 11.1 answer
    prob: sympy.Rational  # the 11.2 answer
    others: int  # hundreds digits other than t
    hundreds_can_be_t: bool
    drop_k00: bool


def _digit_count_values(params: dict) -> _DigitCountValues:
    return _DigitCountValues(
        k=params["k"],
        t=params["t"],
        start=params["start"],
        end=params["end"],
        total=params["total"],
        count=params["answer_11_1"],
        prob=params["answer_11_2"],
        others=params["other_hundreds"],
        hundreds_can_be_t=params["hundreds_can_be_t"],
        drop_k00=params["drop_k00"],
    )


def _digit_count_count(v: _DigitCountValues) -> PartText:
    k, t, others = v.k, v.t, v.others
    k00 = 100 * k
    casework = [
        rf"H \neq {t},\ T = {t},\ U \neq {t}:\ {others}\times 1\times 9 = {9 * others}",
        rf"H \neq {t},\ T \neq {t},\ U = {t}:\ {others}\times 9\times 1 = {9 * others}",
    ]
    if v.hundreds_can_be_t:
        opening = (
            rf"\text{{hundreds }} H \in \{{{k}, \dots, 9\}};\ "
            rf"\text{{count over }} [{k00}; 999]"
        )
        casework.insert(
            0, rf"H = {t},\ T \neq {t},\ U \neq {t}:\ 1 \times 9 \times 9 = 81"
        )
        subtotal = rf"81 + 2\times {9 * others} = {81 + 18 * others}"
    else:
        opening = (
            rf"\text{{hundreds }} H \in \{{{k}, \dots, 9\}},\ \text{{so }} H \neq {t};"
            rf"\ \text{{count over }} [{k00}; 999]"
        )
        subtotal = rf"2\times {9 * others} = {18 * others}"
    if v.drop_k00:
        closing = (
            rf"{subtotal};\ \text{{drop }} {k00}\ (\text{{one }} {t}):\ = {v.count}"
        )
    else:
        closing = rf"{subtotal}\ ({k00} \text{{ is not counted, so none to drop}})"
    return PartText(
        f"How many of these numbers have EXACTLY one digit equal to ${t}$?",
        [opening, *casework, closing],
    )


def _digit_count_complement(v: _DigitCountValues) -> PartText:
    return PartText(
        "Calculate the probability that a number chosen from this range does "
        "NOT satisfy the condition in 11.1.",
        [
            rf"\text{{numbers from }} {v.start} \text{{ to }} {v.end}:\ "
            rf"{v.end} - {v.start} + 1 = {v.total}",
            rf"P(\text{{not}}) = \frac{{{v.total} - {v.count}}}{{{v.total}}} = "
            rf"{sympy.latex(v.prob)} \approx {_numtex(round(float(v.prob), 2))}",
        ],
    )


DIGIT_COUNT_PARTS = (
    PartSpec("count", _digit_count_count, default_marks=4),
    PartSpec(
        "complement_probability",
        _digit_count_complement,
        default_marks=3,
    ),
)
