"""
Probability templates: counting, independent events, Venn and tree diagrams,
mutually exclusive events, expected payout, and the digit-count, outfit and
three-event Venn compounds.
"""

from __future__ import annotations

from dataclasses import dataclass

import sympy

from content.problems.code_slot_counting import code_slot_counting
from content.problems.conditional_tree import CONTEXTS as CONDITIONAL_TREE_CONTEXTS
from content.problems.conditional_tree import conditional_tree
from content.problems.conditional_tree import model as tree_model
from content.problems.counting_arrangements import (
    counting_all,
    counting_not_together,
    counting_together,
)
from content.problems.digit_count_exactly_one import digit_count_exactly_one
from content.problems.fraction_tree_complete import (
    CONTEXTS as FRACTION_TREE_CONTEXTS,
)
from content.problems.fraction_tree_complete import fraction_tree_complete
from content.problems.fraction_tree_complete import model as fraction_tree_model
from content.problems.game_expected_payout import game_expected_payout
from content.problems.independent_events import (
    independent_decide,
    independent_intersection,
    independent_union,
)
from content.problems.line_gap_arrangement import line_gap_arrangement
from content.problems.line_order_gap_arrangement import line_order_gap_arrangement
from content.problems.outfit_counting import CATEGORIES, outfit_counting
from content.problems.prob_mutually_exclusive import prob_mutually_exclusive
from content.problems.probability_venn import (
    prob_count_intersection,
    prob_venn_intersection,
)
from content.problems.three_event_venn import three_event_venn
from content.problems.tree_probability import (
    tree_draw_both,
    tree_draw_one_each,
    tree_total_probability,
)
from content.problems.tree_total_backwards import CONTEXTS as TREE_BACKWARDS_CONTEXTS
from content.problems.tree_total_backwards import tree_total_backwards
from content.problems.two_way_independent_cell import CONTEXTS as TW_CONTEXTS
from content.problems.two_way_independent_cell import two_way_independent_cell
from content.problems.venn_totals_independence import venn_totals_independence
from content.problems.venn_two_set_counts import venn_two_set_counts
from render.geometry import GeometryFigure, Point, Segment, render_figure
from render.venn import REGION_SPOTS, blank_venn3, filled_venn3, venn2
from worksheets.cards import MemoLine, ProblemCard, Ticked
from worksheets.conventions import NSC, Conventions
from worksheets.registration import registers
from worksheets.templates._compound import (
    PartSpec,
    PartText,
    bind_conv,
    compose_parts,
)
from worksheets.templates._format import _half_up

# ── probability templates (ladder 5) ─────────────────────────────────────────
#
# All values are exact (SymPy Integers / Rationals); worked_steps show the counting
# principle or probability identity substituted, then the closed value. The two Venn
# "find the intersection" types are solve-for-unknown (F1-gated); the rest are
# forward-compute from a menu (no F1 surface).


@registers(counting_all)
def template_counting_all(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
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


@registers(counting_together)
def template_counting_together(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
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


@registers(counting_not_together)
def template_counting_not_together(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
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


@registers(independent_intersection)
def template_independent_intersection(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    pa, pb, ans = params["p_a"], params["p_b"], params["answer"]
    full = [
        MemoLine(r"P(A \cap B) = P(A)\cdot P(B)", hand=1),
        MemoLine(
            rf"= {sympy.latex(pa)} \times {sympy.latex(pb)} = {sympy.latex(ans)}",
            engine=1,
        ),
    ]
    return ProblemCard(
        instruction=r"$A$ and $B$ are independent events. Determine $P(A \cap B)$.",
        display_math=rf"P(A) = {sympy.latex(pa)}, \quad P(B) = {sympy.latex(pb)}",
        worked_steps=full if detail == "full" else full[-1:],
    )


@registers(independent_union)
def template_independent_union(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    pa, pb, ans = params["p_a"], params["p_b"], params["answer"]
    full = [
        r"P(A \cup B) = P(A) + P(B) - P(A)\cdot P(B)",
        MemoLine(
            rf"= {sympy.latex(pa)} + {sympy.latex(pb)} "
            rf"- {sympy.latex(pa)}\times {sympy.latex(pb)}",
            hand=1,
        ),
        MemoLine(rf"= {sympy.latex(ans)}", engine=1),
    ]
    return ProblemCard(
        instruction=r"$A$ and $B$ are independent events. Determine $P(A \cup B)$.",
        display_math=rf"P(A) = {sympy.latex(pa)}, \quad P(B) = {sympy.latex(pb)}",
        worked_steps=full if detail == "full" else full[-2:],
    )


@registers(independent_decide)
def template_independent_decide(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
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


@registers(prob_venn_intersection)
def template_prob_venn_intersection(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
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


@registers(prob_count_intersection)
def template_prob_count_intersection(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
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


@registers(tree_total_probability)
def template_tree_total_probability(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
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


_TIMES = {2: "twice", 3: "three times", 4: "four times"}


@registers(tree_total_backwards)
def template_tree_total_backwards(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """2025 November P1 11.2: the total probability over a two-branch tree is
    given; one conditional is t times the other. Let the smaller be x, sum the two
    branch products to the total, solve for x, then scale to a count (see
    ``content/problems/tree_total_backwards.py``)."""
    p = params
    c = TREE_BACKWARDS_CONTEXTS[p["context"]]
    r, t, q, x, n = p["r"], p["t"], p["q"], p["x"], p["n_people"]
    pct = int(r * 100)
    ev = c["event"]
    coef = r * t + 1 - r
    tex = sympy.latex
    full = [
        rf"\text{{Let }} P(\text{{{ev}}} \mid \text{{{c['no']}}}) = x"
        rf"\text{{, so }} P(\text{{{ev}}} \mid \text{{{c['yes']}}}) = {t}x",
        # both branch products and their total: a mark each, by hand
        MemoLine.of(
            Ticked(rf"{tex(r)}({t}x)", hand=1),
            Ticked(rf" + {tex(1 - r)}x", hand=1),
            Ticked(rf" = {tex(q)}", hand=1),
        ),
        rf"{tex(r * t)}x + {tex(1 - r)}x = {tex(q)}",
        rf"{tex(coef)}x = {tex(q)} \quad\Rightarrow\quad x = {tex(x)}",
    ]
    if p["day"] == "no":
        full.append(
            MemoLine(
                rf"{tex(x)} \times {n} = {tex(p['count'])} \text{{ {c['units']}}}",
                engine=1,
            )
        )
    else:
        full.append(
            MemoLine(
                rf"{t} \times {tex(x)} \times {n} = {tex(p['count'])} "
                rf"\text{{ {c['units']}}}",
                engine=1,
            )
        )
    day = c["yes"] if p["day"] == "yes" else c["no"]
    return ProblemCard(
        instruction=(
            f"At {c['place']}, {n} people each buy either {c['either']}. The "
            f"chance of {c['stage']} is {pct}%. The chance of a person {c['buy']} "
            f"on {c['yes']} is {_TIMES[t]} the chance of the person {c['buy']} "
            f"on {c['no']}. The probability of a person {c['buy']} on any given "
            f"day is ${tex(q)}$. Calculate the number of {c['units']} that will "
            f"be sold on {day}."
        ),
        display_math="",
        worked_steps=full if detail == "full" else full[-1:],
    )


@registers(tree_draw_both)
def template_tree_draw_both(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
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


@registers(tree_draw_one_each)
def template_tree_draw_one_each(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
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


@registers(prob_mutually_exclusive)
def template_prob_mutually_exclusive(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    p_a, p_aub, ans = params["p_a"], params["p_aub"], params["answer"]
    full = [
        r"\text{mutually exclusive: } P(A \text{ or } B) = P(A) + P(B)",
        rf"P(B) = P(A \text{{ or }} B) - P(A) = {conv.num_tex(float(p_aub))} "
        rf"- {conv.num_tex(float(p_a))}",
        MemoLine(rf"= {conv.num_tex(float(ans))}", engine=2),
    ]
    return ProblemCard(
        instruction=(
            "$A$ and $B$ are mutually exclusive events. Given "
            f"$P(A) = {conv.num_tex(float(p_a))}$ and "
            f"$P(A \\text{{ or }} B) = {conv.num_tex(float(p_aub))}$, calculate $P(B)$."
        ),
        display_math=(
            rf"P(A) = {conv.num_tex(float(p_a))},\quad "
            rf"P(A \text{{ or }} B) = {conv.num_tex(float(p_aub))}"
        ),
        worked_steps=full if detail == "full" else full[-1:],
    )


@registers(game_expected_payout)
def template_game_expected_payout(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    players, price, profit = params["players"], params["price"], params["profit"]
    p_win, pool = params["p_win"], params["payout_pool"]
    winners, revenue = params["expected_winners"], params["revenue"]
    max_payout = params["max_payout"]
    keep_pct = 100 - int(profit * 100)  # % of revenue that forms the payout pool
    full = [
        MemoLine(
            rf"P(\text{{odd}}) = "
            rf"\tfrac{{{params['odd_faces']}}}{{{params['die_sides']}}}"
            rf" = \tfrac12,\quad P(\text{{picture}}) = "
            rf"\tfrac{{{params['picture']}}}{{{params['deck']}}} = \tfrac{{4}}{{13}}",
            hand=1,
        ),
        MemoLine(
            rf"P(\text{{win}}) = \tfrac12 \times \tfrac{{4}}{{13}} = "
            rf"{sympy.latex(p_win)}",
            engine=1,
        ),
        MemoLine(
            rf"\text{{revenue}} = {players} \times {conv.money_tex(float(price), 0)} = "
            rf"{conv.money_tex(float(revenue), 0)}",
            hand=1,
        ),
        MemoLine(
            rf"\text{{payout pool}} = {keep_pct}\% \times"
            rf" {conv.money_tex(float(revenue), 0)} = "
            rf"{conv.money_tex(float(pool))}",
            hand=1,
        ),
        MemoLine(
            rf"\text{{expected winners}} = {players} \times {sympy.latex(p_win)} = "
            rf"{winners}",
            hand=1,
        ),
        MemoLine(
            rf"\text{{max payout}} ="
            rf" \dfrac{{{conv.money_tex(float(pool))}}}{{{winners}}} = "
            rf"{conv.money_tex(float(max_payout))}",
            engine=1,
        ),
    ]
    return ProblemCard(
        instruction=(
            "A fun-park game: a player rolls a fair six-sided die and draws one card "
            "from a standard deck of 52 (with 16 picture cards). A player WINS on an "
            "odd number AND a picture card. Each of the "
            f"{players} players pays {conv.money_text(float(price), 0)} to play one "
            f"game in the hour. If the owner wants a {int(profit * 100)}% profit on "
            "the hour's takings, calculate the maximum amount payable to each winner."
        ),
        # two stacked lines, not one: the single-line summary overran an A5 print column
        display_math=(
            r"\begin{gathered}\text{win: odd roll AND picture card}\\ "
            rf"{players}\ \text{{players}} \times {conv.money_tex(float(price), 0)}"
            r"\end{gathered}"
        ),
        worked_steps=full if detail == "full" else full[-3:],
    )


@registers(digit_count_exactly_one)
def template_digit_count_exactly_one(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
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
        subparts=compose_parts(
            bind_conv(DIGIT_COUNT_PARTS, conv), digit_count_exactly_one, v, detail
        ),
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


def _digit_count_count(v: _DigitCountValues, *, conv: Conventions) -> PartText:
    k, t, others = v.k, v.t, v.others
    k00 = 100 * k
    # a hand mark per case; where H can't be t, the third sits on saying so
    casework = [
        MemoLine(
            rf"H \neq {t},\ T = {t},\ U \neq {t}:\ "
            rf"{others}\times 1\times 9 = {9 * others}",
            hand=1,
        ),
        MemoLine(
            rf"H \neq {t},\ T \neq {t},\ U = {t}:\ "
            rf"{others}\times 9\times 1 = {9 * others}",
            hand=1,
        ),
    ]
    if v.hundreds_can_be_t:
        opening = (
            rf"\text{{hundreds }} H \in \{{{k}, \dots, 9\}};\ "
            rf"\text{{count over }} [{k00}; 999]"
        )
        casework.insert(
            0,
            MemoLine(
                rf"H = {t},\ T \neq {t},\ U \neq {t}:\ 1 \times 9 \times 9 = 81",
                hand=1,
            ),
        )
        subtotal = rf"81 + 2\times {9 * others} = {81 + 18 * others}"
    else:
        opening = MemoLine(
            rf"\text{{hundreds }} H \in \{{{k}, \dots, 9\}},\ \text{{so }} H \neq {t};"
            rf"\ \text{{count over }} [{k00}; 999]",
            hand=1,
        )
        subtotal = rf"2\times {9 * others} = {18 * others}"
    if v.drop_k00:
        closing = MemoLine(
            rf"{subtotal};\ \text{{drop }} {k00}\ (\text{{one }} {t}):\ = {v.count}",
            engine=1,
        )
    else:
        closing = MemoLine(
            rf"{subtotal}\ ({k00} \text{{ is not counted, so none to drop}})",
            engine=1,
        )
    return PartText(
        f"How many of these numbers have EXACTLY one digit equal to ${t}$?",
        [opening, *casework, closing],
    )


def _digit_count_complement(v: _DigitCountValues, *, conv: Conventions) -> PartText:
    return PartText(
        "Calculate the probability that a number chosen from this range does "
        "NOT satisfy the condition in 11.1.",
        [
            MemoLine(
                rf"\text{{numbers from }} {v.start} \text{{ to }} {v.end}:\ "
                rf"{v.end} - {v.start} + 1 = {v.total}",
                hand=1,
            ),
            # the complement's numerator by hand, the probability by the engine
            MemoLine.of(
                Ticked(
                    rf"P(\text{{not}}) = \frac{{{v.total} - {v.count}}}{{{v.total}}}",
                    hand=1,
                ),
                rf" = {sympy.latex(v.prob)} \approx "
                rf"{conv.num_tex(round(float(v.prob), 2))}",
                engine=1,
            ),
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


# ── a wardrobe of outfits (outfit_counting) ───────────────────────────────────


@registers(outfit_counting)
def template_outfit_counting(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the P1 outfit question: one wardrobe table and
    three parts off it — every outfit, outfits that keep two colours apart, and the
    chance of an outfit in two colours only (see
    ``content/problems/outfit_counting.py``)."""
    v = _outfit_values(params)
    return ProblemCard(
        instruction=(
            "A wardrobe holds the ties, trousers and shirts below, listed by colour. "
            "Every item is different, even from others of the same colour. "
            "An outfit is one tie, one pair of trousers and one shirt."
        ),
        display_math=_wardrobe_tex(v.wardrobe),
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(OUTFIT_PARTS, conv), outfit_counting, v, detail
        ),
    )


@dataclass(frozen=True)
class _OutfitValues:
    """The values the wardrobe stem shares with its parts."""

    wardrobe: dict[str, tuple[tuple[str, int], ...]]
    sizes: dict[str, int]
    pair: tuple[str, str]  # the two colours kept apart, in the question's order
    c1: str  # the pair's colour that comes as a tie
    c2: str  # the pair's colour that comes only as a shirt
    c1_ties: int
    c2_shirts: int
    s: tuple[str, str]  # the two colours of the "only" outfit
    only: dict[str, int]
    total: int
    forbidden: int
    restricted: int
    only_prob: sympy.Rational


def _outfit_values(params: dict) -> _OutfitValues:
    return _OutfitValues(
        wardrobe={cat: params[cat] for cat in CATEGORIES},
        sizes=params["sizes"],
        pair=params["pair"],
        c1=params["c1"],
        c2=params["c2"],
        c1_ties=params["c1_ties"],
        c2_shirts=params["c2_shirts"],
        s=params["s"],
        only=params["only"],
        total=params["total"],
        forbidden=params["forbidden"],
        restricted=params["restricted"],
        only_prob=params["only_prob"],
    )


def _wardrobe_tex(wardrobe: dict) -> str:
    rows = max(len(items) for items in wardrobe.values())
    head = " & ".join(rf"\textbf{{{cat.capitalize()}}}" for cat in CATEGORIES)
    body = []
    for i in range(rows):
        cells = []
        for cat in CATEGORIES:
            items = wardrobe[cat]
            cells.append(
                rf"{items[i][1]}\text{{ {items[i][0]}}}" if i < len(items) else ""
            )
        body.append(" & ".join(cells))
    return (
        r"\begin{array}{lll}"
        + head
        + r" \\ \hline "
        + r" \\ ".join(body)
        + r"\end{array}"
    )


def _dfrac(q: sympy.Rational) -> str:
    """A fraction at full size, as an answer line prints it."""
    return sympy.latex(q).replace(r"\frac", r"\dfrac")


def _exact_or_approx(q: sympy.Rational, conv: Conventions) -> str:
    """'= 0{,}0375' when the fraction ends as a decimal within four places, else
    '\\approx 0{,}1282'."""
    if sympy.Rational(round(q * 10**4), 10**4) == q:
        return "= " + conv.num_tex(f"{float(q):.4f}".rstrip("0").rstrip("."))
    return r"\approx " + conv.num_tex(f"{_half_up(q, 4):.4f}")


def _oc_total(v: _OutfitValues, *, conv: Conventions) -> PartText:
    t, r, s = (v.sizes[cat] for cat in CATEGORIES)
    return PartText(
        "How many different outfits can be made from this wardrobe?",
        [
            rf"\text{{ties }} {t},\ \text{{trousers }} {r},\ \text{{shirts }} {s}",
            MemoLine(rf"{t} \times {r} \times {s} = {v.total}", engine=1),
        ],
    )


def _oc_restricted(v: _OutfitValues, *, conv: Conventions) -> PartText:
    p0, p1 = v.pair
    r = v.sizes["trousers"]
    return PartText(
        f"How many different outfits are possible if {p0} and {p1} are never worn "
        "together?",
        [
            MemoLine(
                rf"\text{{{v.c1} with {v.c2}: a {v.c1} tie and a {v.c2} shirt: }} "
                rf"{v.c1_ties} \times {r} \times {v.c2_shirts} = {v.forbidden}",
                hand=1,
            ),
            MemoLine(rf"{v.total} - {v.forbidden} = {v.restricted}", engine=1),
        ],
    )


def _oc_only_prob(v: _OutfitValues, *, conv: Conventions) -> PartText:
    s1, s2 = v.s
    t, r, s = (v.only[cat] for cat in CATEGORIES)
    return PartText(
        "An outfit is chosen at random. Calculate the probability that it uses only "
        f"{s1} and {s2} items.",
        [
            MemoLine(
                rf"\text{{{s1} or {s2}: ties }} {t},\ \text{{trousers }} {r},\ "
                rf"\text{{shirts }} {s}",
                hand=1,
            ),
            MemoLine(
                rf"P = \dfrac{{{t} \times {r} \times {s}}}{{{v.total}}} = "
                rf"{_dfrac(v.only_prob)} {_exact_or_approx(v.only_prob, conv)}",
                engine=1,
            ),
        ],
    )


OUTFIT_PARTS = (
    PartSpec("total", _oc_total, default_marks=1),
    PartSpec("restricted", _oc_restricted, default_marks=2),
    PartSpec("only_prob", _oc_only_prob, default_marks=2),
)


# ── a three-event Venn diagram from clues (three_event_venn) ──────────────────


@registers(three_event_venn)
def template_three_event_venn(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the P1 three-event Venn question: one survey's
    clues, n(A) by independence, then the whole diagram (see
    ``content/problems/three_event_venn.py``). The blank diagram is drawn in the
    stem for the student to fill in."""
    p = params
    n = p["n_total"]
    # the clues are a prose list, which wraps: as one display block of \text lines
    # they overran an A5 print column by 37 mm
    clues = [
        "At least one person takes part in none of the three.",
        rf"$P(A \text{{ and }} B \text{{ and }} C) = {sympy.latex(p['p_abc'])}$",
        f"{_people(p['n_bc'])} part in B and C.",
        f"{_people(p['ab_only'])} part in A and B but not C.",
        f"{_people(p['n_b'])} part in B.",
        "Nobody takes part in A and C but not B.",
        "Taking part in A is independent of taking part in B.",
        r"$P(\text{not } (A \text{ or } B)) = "
        r"2\,P(\text{not } (A \text{ or } B \text{ or } C))$",
    ]
    return ProblemCard(
        instruction=(
            f"A survey asked {n} people which of three activities, A, B and C, they "
            "take part in. It found:"
            '<ul class="clues">' + "".join(f"<li>{c}</li>" for c in clues) + "</ul>"
        ),
        display_math="",
        worked_steps=[],
        graph_svg=blank_venn3(),
        subparts=compose_parts(VENN3_PARTS, three_event_venn, p, detail),
    )


def _people(k: int) -> str:
    return "1 person takes" if k == 1 else f"{k} people take"


def _venn_n_a(p: dict) -> PartText:
    n = p["n_total"]
    return PartText(
        "Calculate how many people take part in A.",
        [
            rf"n(A \text{{ and }} B \text{{ and }} C) = {_dfrac(p['p_abc'])} "
            rf"\times {n} = {p['abc']}",
            MemoLine(
                rf"n(A \text{{ and }} B) = {p['ab_only']} + {p['abc']} = {p['n_ab']}",
                hand=1,
            ),
            r"P(A \text{ and } B) = P(A) \times P(B)",
            MemoLine(
                rf"\dfrac{{{p['n_ab']}}}{{{n}}} = \dfrac{{n(A)}}{{{n}}} \times "
                rf"\dfrac{{{p['n_b']}}}{{{n}}}",
                hand=1,
            ),
            MemoLine(rf"n(A) = {p['n_a']}", engine=1),
        ],
    )


def _venn_diagram(p: dict) -> PartText:
    n = p["n_total"]
    inner = (
        p["a_only"]
        + p["ab_only"]
        + p["abc"]
        + p["bc_only"]
        + p["b_only"]
        + p["ac_only"]
    )
    return PartText(
        "Complete the Venn diagram with the number of people in each region.",
        [
            MemoLine(r"\text{only A and C: } 0", engine=1),
            MemoLine(rf"\text{{A, B and C: }} {p['abc']}", engine=1),
            MemoLine(
                rf"\text{{only B and C: }} {p['n_bc']} - {p['abc']} = {p['bc_only']}",
                engine=1,
            ),
            MemoLine(
                rf"\text{{only B: }} {p['n_b']} - {p['ab_only']} - {p['abc']} - "
                rf"{p['bc_only']} = {p['b_only']}",
                engine=1,
            ),
            rf"\text{{only A: }} {p['n_a']} - {p['ab_only']} - {p['abc']} - 0 = "
            rf"{p['a_only']}",
            r"P(\text{not } (A \text{ or } B)) = 2\,P(\text{none}) \Rightarrow "
            r"\text{only C} = \text{none}",
            # two regions' answers: only C and none
            MemoLine(
                rf"\text{{only C}} = \text{{none}} = \dfrac{{{n} - {inner}}}{{2}} = "
                rf"{p['none']}",
                engine=2,
            ),
        ],
        memo_svg=filled_venn3({region: p[region] for region in REGION_SPOTS}),
    )


VENN3_PARTS = (
    PartSpec("n_a", _venn_n_a, default_marks=3),
    PartSpec("diagram", _venn_diagram, default_marks=6),
)


@registers(line_gap_arrangement)
def template_line_gap_arrangement(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the P1 line-gap question: n people arranged
    at random in a line, then the chance of exactly k between a named pair (see
    ``content/problems/line_gap_arrangement.py``)."""
    p = params
    return ProblemCard(
        instruction=f"{p['n']} {p['noun']} {p['setting']}.",
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            LINE_GAP_ARRANGEMENT_PARTS, line_gap_arrangement, p, detail
        ),
    )


def _grouped(n) -> str:
    """A whole number for LaTeX with space-grouped thousands: ``322\\,560``."""
    return f"{int(n):,}".replace(",", r"\,")


def _line_gap_all(p: dict) -> PartText:
    n = p["n"]
    return PartText(
        f"In how many different ways can the {n} {p['noun']} be arranged?",
        [
            rf"\text{{{n} different {p['noun']} in {n} places: }} {n}!",
            MemoLine(rf"n(S) = {n}! = {_grouped(p['total'])}", engine=1),
        ],
    )


def _gap_event(p: dict) -> str:
    k, pair, noun = p["k"], p["pair"], p["noun"]
    if k == 0:
        return f"the {pair} will be next to each other"
    others = p["one"] if k == 1 else noun
    return f"there will be exactly {k} {others} between the {pair}"


def _positions(count: int) -> str:
    return "position" if count == 1 else "positions"


def _gap_places(positions: int) -> str:
    """Where the first of the pair can stand, as a list of places."""
    if positions == 1:
        return r"\text{only place } 1"
    if positions == 2:
        return r"\text{place } 1 \text{ or } 2"
    return rf"\text{{places }} 1 \text{{ to }} {positions}"


def _line_gap_gap(p: dict) -> PartText:
    n, k, pos = p["n"], p["k"], p["positions"]
    rest = n - 2
    fill = (
        r"\text{the pair side by side fill } 2"
        if k == 0
        else rf"\text{{the pair and the {k} between them fill }} {k + 2}"
    )
    return PartText(
        f"Calculate the probability that {_gap_event(p)}.",
        [
            rf"{fill} \text{{ places}}",
            MemoLine(
                rf"\text{{the first of the pair stands in }} {_gap_places(pos)}: "
                rf"{pos} \text{{ {_positions(pos)}}}",
                hand=1,
            ),
            MemoLine(
                rf"\text{{the pair can swap: }} 2;\ \text{{the other }} {rest} "
                rf"\text{{ fill the rest: }} {rest}!",
                hand=1,
            ),
            MemoLine(
                rf"n(E) = {pos} \times 2 \times {rest}! = {_grouped(p['event'])}",
                hand=1,
            ),
            MemoLine(
                rf"P(E) = \dfrac{{{_grouped(p['event'])}}}{{{n}!}} = "
                rf"{_dfrac(p['p_gap'])}",
                engine=1,
            ),
        ],
    )


LINE_GAP_ARRANGEMENT_PARTS = (
    PartSpec("all", _line_gap_all, default_marks=1),
    PartSpec("gap", _line_gap_gap, default_marks=4),
)


_COUNT_WORDS = (
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten",
)  # fmt: skip


@registers(line_order_gap_arrangement)
def template_line_order_gap_arrangement(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2025 November P1 11.3: n competitors finish
    with no ties; a named pair adjacent in a set order, then m or more between
    them (see ``content/problems/line_order_gap_arrangement.py``)."""
    p = params
    return ProblemCard(
        instruction=(
            f"{p['n']} {p['noun']} compete in {p['contest']}, where there are no "
            f"tied finishes. {p['first']} and {p['second']} are two of the "
            f"{p['noun']}."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            LINE_ORDER_GAP_ARRANGEMENT_PARTS, line_order_gap_arrangement, p, detail
        ),
    )


def _order_block(p: dict) -> PartText:
    n, a, b = p["n"], p["first"], p["second"]
    return PartText(
        f"Calculate the number of different ways in which the {n} {p['noun']} can "
        f"finish if {b} finishes immediately after {a}.",
        [
            rf"\text{{{a} then {b} as one unit, in that order: }} {n - 1} "
            r"\text{ units}",
            MemoLine(rf"{n - 1}! = {_grouped(p['block'])}", engine=2),
        ],
    )


def _order_rows(n: int, m: int, a: str, b: str) -> list[str]:
    """Where B can finish for each place of A, a row each (the DBE memo's list);
    a long list keeps its first two rows and its last."""
    top = n - m - 1

    def row(i: int) -> str:
        lo, count = i + m + 1, n - m - i
        where = (
            rf"\text{{place }} {n}"
            if lo == n
            else rf"\text{{places }} {lo} \text{{ to }} {n}"
        )
        return rf"\text{{{a} {_ordinal(i)}: {b} in }} {where}: {count}"

    if top == 1:
        return []  # the next line says it: one place each
    if top <= 4:
        return [row(i) for i in range(1, top + 1)]
    return [row(1), row(2), r"\vdots", row(top)]


def _ordinal(i: int) -> str:
    suffix = {1: "st", 2: "nd", 3: "rd"}.get(i if i < 20 else i % 10, "th")
    return f"{i}{suffix}"


def _order_sum(top: int) -> str:
    if top <= 4:
        return " + ".join(str(t) for t in range(top, 0, -1))
    return rf"{top} + {top - 1} + \cdots + 1"


def _order_at_least(p: dict) -> PartText:
    n, m, a, b = p["n"], p["m"], p["first"], p["second"]
    top, pos, rest = n - m - 1, p["positions"], n - 2
    noun = p["noun"] if m > 1 else p["noun"][:-1]
    sum_line = (
        rf"\text{{places for the pair: }} {_order_sum(top)} = {pos}"
        if top > 1
        else rf"\text{{only {a} 1st and {b} {_ordinal(n)}: }} 1"
    )
    return PartText(
        f"Calculate the probability that {_COUNT_WORDS[m]} or more {p['noun']} "
        f"finish after {a} and before {b}."
        if m > 1
        else f"Calculate the probability that at least one {noun} finishes after "
        f"{a} and before {b}.",
        [
            rf"\text{{{b} finishes at least }} {m + 1} \text{{ places after {a}}}",
            *_order_rows(n, m, a, b),
            sum_line,
            rf"\text{{the other }} {rest} \text{{ finish in }} {rest}! "
            r"\text{ ways}",
            MemoLine.of(  # the memo's ✓✓ sit on the product
                Ticked(rf"n(E) = {pos} \times {rest}!", engine=2),
                rf" = {_grouped(p['event'])}",
            ),
            # the n! below by hand (the memo ticks the denominator), the answer by
            # the engine
            MemoLine.of(
                Ticked(rf"P(E) = \dfrac{{{pos} \times {rest}!}}{{{n}!}}", hand=1),
                rf" = {_dfrac(p['p_at_least'])}",
                engine=1,
            ),
        ],
    )


LINE_ORDER_GAP_ARRANGEMENT_PARTS = (
    PartSpec("block", _order_block, default_marks=2),
    PartSpec("at_least", _order_at_least, default_marks=4),
)


@registers(conditional_tree)
def template_conditional_tree(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 Nov P1 10.2: three percentages for a
    two-stage experiment, the tree, then one outcome's chance (see
    ``content/problems/conditional_tree.py``)."""
    p = params
    c = CONDITIONAL_TREE_CONTEXTS[p["context"]]
    return ProblemCard(
        instruction=(
            f"The probability that {c['first']} is {p['p_pct']}%. {c['if_yes']}, "
            f"the probability that {c['second']} is {p['q1_pct']}%. {c['if_no']}, "
            f"the probability that {c['second']} is {p['q2_pct']}%."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(CONDITIONAL_TREE_PARTS, conv),
            conditional_tree,
            {**p, **tree_model(p).results()},
            detail,
        ),
    )


def _tree_dec(r, mark: str) -> str:
    """An exact probability of hundredths (or their products) as a decimal with
    decimal mark ``mark``: ``63/100`` → ``0{,}63``, ``1263/2000`` → ``0{,}6315``
    (NSC, in LaTeX)."""
    r = sympy.Rational(r)
    scaled = r * 10**4
    if scaled.q != 1:
        raise NotADecimalError(f"{r} is not a whole number of ten-thousandths")
    whole, frac = divmod(int(scaled), 10**4)
    digits = f"{frac:04d}".rstrip("0")
    return f"{whole}{mark}{digits}" if digits else str(whole)


class NotADecimalError(ValueError):
    """A tree's probability that does not end within four decimal places."""


_TREE_BRANCHES = ("p", "p_not", "q1", "q1_not", "q2", "q2_not")


def _tree_figure(p: dict, conv: Conventions) -> str:
    """The tree on its side: the first fork, then a fork after each branch, each
    branch with its probability and each end with its outcome."""
    labels = CONDITIONAL_TREE_CONTEXTS[p["context"]]["labels"]
    return _tree_svg(labels, {k: _plain(p[k], conv) for k in _TREE_BRANCHES})


def _tree_svg(labels: tuple[str, str, str, str], probs: dict[str, str]) -> str:
    """A two-stage tree on its side. ``labels`` name the first event, its
    complement, the second event and its complement; ``probs`` gives each branch's
    printed text by its key in ``_TREE_BRANCHES``."""
    a, a_not, b, b_not = labels
    pts = [Point("O", 0, 0, dot=False, label="")]
    segs = []
    first = (("F1", 60, a, probs["p"]), ("F0", -60, a_not, probs["p_not"]))
    seconds = {
        "F1": ((30, b, probs["q1"]), (-30, b_not, probs["q1_not"])),
        "F0": ((30, b, probs["q2"]), (-30, b_not, probs["q2_not"])),
    }
    for name, y, label, prob in first:
        up = 1.0 if y > 0 else -1.0
        pts += [
            Point(name, 120, y, dot=False, label=""),
            # the fork's name above (or below) it, ending just past the node, so
            # it clears both the branch in and the branch out
            Point(
                f"{name}n",
                128 - _half_width(label),
                y + 16 * up,
                dot=False,
                label=label,
                label_dir=(0.0, 0.0),
            ),
            Point(
                f"{name}p",
                60,
                y / 2,
                dot=False,
                label=prob,
                label_dir=(-0.4, up),
            ),
        ]
        segs.append(Segment("O", name))
        for i, (dy, leaf, q) in enumerate(seconds[name]):
            leaf_y = y + dy
            n = f"{name}L{i}"
            pts += [
                Point(n, 250, leaf_y, dot=False, label=""),
                # centred on its own point, starting a gap past the branch's end
                Point(
                    f"{n}n",
                    256 + _half_width(leaf),
                    leaf_y,
                    dot=False,
                    label=leaf,
                    label_dir=(0.0, 0.0),
                ),
                Point(
                    f"{n}p",
                    185,
                    y + dy / 2,
                    dot=False,
                    label=q,
                    label_dir=(-0.3, 1.0 if dy > 0 else -1.0),
                ),
            ]
            segs.append(Segment(name, n))
    # the figure fits its points, not its text: an empty point at the end of the
    # widest leaf name keeps it inside the frame
    edge = 256 + 2 * max(_half_width(b), _half_width(b_not))
    pts.append(Point("E", edge, 0, dot=False, label=""))
    fig = GeometryFigure(points=pts, segments=segs, width=380, height=260, pad=20)
    return render_figure(fig)


def _half_width(label: str) -> float:
    """Half a 14px italic label's width, in the tree's layout units (about 1 px
    each at its size)."""
    return 3.6 * len(label)


def _plain(r, conv: Conventions) -> str:
    """``_tree_dec`` for an SVG label: the prose decimal mark."""
    return _tree_dec(r, conv.decimal_text)


def _tree_decs(p: dict, conv: Conventions) -> dict[str, str]:
    """Every tree probability the memo prints, as a LaTeX decimal in ``p``'s
    conventions."""
    mark = conv.decimal_tex
    keys = ("p", "p_not", "q1", "q1_not", "q2", "q2_not")
    keys += ("via_first", "via_other", "answer")
    return {k: _tree_dec(p[k], mark) for k in keys}


def _conditional_tree_tree(p: dict, *, conv: Conventions) -> PartText:
    d = _tree_decs(p, conv)
    a, a_not, b, b_not = CONDITIONAL_TREE_CONTEXTS[p["context"]]["labels"]
    return PartText(
        "Draw a tree diagram to show this information, with the probability on "
        "every branch.",
        [
            MemoLine(
                rf"\text{{first fork: {a} }} {d['p']},\ \text{{{a_not} }} "
                rf"1 - {d['p']} = {d['p_not']}",
                engine=1,
            ),
            MemoLine(
                rf"\text{{after {a}: {b} }} {d['q1']},\ \text{{{b_not} }} "
                rf"1 - {d['q1']} = {d['q1_not']}",
                engine=1,
            ),
            MemoLine(
                rf"\text{{after {a_not}: {b} }} {d['q2']},\ \text{{{b_not} }} "
                rf"1 - {d['q2']} = {d['q2_not']}",
                engine=1,
            ),
        ],
        memo_svg=_tree_figure(p, conv),
    )


def _conditional_tree_total(p: dict, *, conv: Conventions) -> PartText:
    d = _tree_decs(p, conv)
    c = CONDITIONAL_TREE_CONTEXTS[p["context"]]
    a, a_not, b, b_not = c["labels"]
    yes = p["ask"] == "yes"
    out = b if yes else b_not
    d1, d2 = (d["q1"], d["q2"]) if yes else (d["q1_not"], d["q2_not"])
    return PartText(
        f"Calculate the probability that {c['second'] if yes else c['second_not']}.",
        [
            rf"P(\text{{{out}}}) = P(\text{{{a}; {out}}}) + "
            rf"P(\text{{{a_not}; {out}}})",
            # a path product each, by hand
            MemoLine.of(
                "= ",
                Ticked(rf"{d['p']} \times {d1}", hand=1),
                " + ",
                Ticked(rf"{d['p_not']} \times {d2}", hand=1),
            ),
            MemoLine(
                rf"= {d['via_first']} + {d['via_other']} = {d['answer']}",
                engine=1,
            ),
        ],
    )


CONDITIONAL_TREE_PARTS = (
    PartSpec("tree", _conditional_tree_tree, default_marks=3),
    PartSpec("total", _conditional_tree_total, default_marks=3),
)


# ── a three-set Venn from its totals (venn_totals_independence) ───────────────


def _vt_set(s: str) -> str:
    return s.upper()


def _vt_both(pair: str) -> str:
    return f"{_vt_set(pair[0])} and {_vt_set(pair[1])}"


def _vt_members(k: int, what: str) -> str:
    """A clue line: "7 members play A and B only"."""
    if k == 0:
        return f"No member plays {what}."
    if k == 1:
        return f"1 member plays {what}."
    return f"{k} members play {what}."


@registers(venn_totals_independence)
def template_venn_totals_independence(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for a three-set Venn built from each set's total
    (see ``content/problems/venn_totals_independence.py``): the diagram, the chance
    of at least two, and whether a pair of sets is independent. The student draws
    the diagram; the memo shows it filled."""
    p = params
    key = p["key"]
    clues = [
        *(_vt_members(p[f"n_{s}"], _vt_set(s)) for s in "abc"),
        *(
            _vt_members(p[f"{q}_only"], f"{_vt_both(q)} only")
            for q in ("ab", "ac", "bc")
        ),
        _vt_members(p[f"{key}_only"], f"{_vt_set(key)} only"),
    ]
    return ProblemCard(
        instruction=(
            "Every member of a club plays at least one of three sports, A, B and C."
            '<ul class="clues">' + "".join(f"<li>{c}</li>" for c in clues) + "</ul>"
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(VENN_TOTALS_PARTS, venn_totals_independence, p, detail),
    )


def _vt_pairs_of(s: str) -> list[str]:
    return [q for q in ("ab", "ac", "bc") if s in q]


def _vt_diagram(p: dict) -> PartText:
    key = p["key"]
    k1, k2 = _vt_pairs_of(key)
    # the placed pair counts earn a mark by hand (on the first); the engine grades
    # the centre and the two "only" regions (on the last)
    lines = [
        MemoLine(
            rf"\text{{{_vt_both(q)} only: }} {p[q + '_only']}", hand=int(q == "ab")
        )
        for q in ("ab", "ac", "bc")
    ]
    lines.append(
        MemoLine(
            rf"\text{{all three: }} {p['n_' + key]} - {p[key + '_only']} - "
            rf"{p[k1 + '_only']} - {p[k2 + '_only']} = {p['abc']}",
            engine=1,
        )
    )
    rest = [s for s in "abc" if s != key]
    for s in rest:
        q1, q2 = _vt_pairs_of(s)
        lines.append(
            MemoLine(
                rf"\text{{{_vt_set(s)} only: }} {p['n_' + s]} - {p[q1 + '_only']} - "
                rf"{p[q2 + '_only']} - {p['abc']} = {p[s + '_only']}",
                engine=int(s == rest[-1]),
            )
        )
    counts = {r: p[r] for r in REGION_SPOTS if r != "none"} | {"none": 0}
    return PartText(
        "Draw a Venn diagram showing how many members are in each region.",
        lines,
        memo_svg=filled_venn3(counts),
    )


def _vt_regions_sum(p: dict, names) -> str:
    return " + ".join(str(p[r]) for r in names)


def _vt_at_least_two(p: dict) -> PartText:
    two = ("ab_only", "ac_only", "bc_only", "abc")
    every = ("a_only", "b_only", "c_only", *two)
    return PartText(
        "A member is chosen at random. Calculate the probability that they play "
        "at least two of the sports.",
        [
            MemoLine(rf"n(S) = {_vt_regions_sum(p, every)} = {p['n_total']}", engine=1),
            MemoLine(
                rf"P(\text{{at least two}}) = \dfrac{{{_vt_regions_sum(p, two)}}}"
                rf"{{{p['n_total']}}} = \dfrac{{{p['n_two']}}}{{{p['n_total']}}}"
                rf" = {_dfrac(p['p_two'])}",
                engine=1,
            ),
        ],
    )


def _vt_independence(p: dict) -> PartText:
    x, y = p["pair"]
    n = p["n_total"]
    X, Y = _vt_set(x), _vt_set(y)
    rel = "=" if p["verdict"] == "independent" else r"\neq"
    concl = "independent" if p["verdict"] == "independent" else "not independent"
    return PartText(
        f"Are playing {X} and playing {Y} independent? Show calculations to "
        "support your answer.",
        [
            # the set-up by hand, the product by the engine
            MemoLine.of(
                Ticked(
                    rf"P({X}) \times P({Y}) = \dfrac{{{p['n_' + x]}}}{{{n}}} \times "
                    rf"\dfrac{{{p['n_' + y]}}}{{{n}}}",
                    hand=1,
                ),
                rf" = {_dfrac(p['product'])}",
                engine=1,
            ),
            MemoLine(
                rf"P({X} \text{{ and }} {Y}) = \dfrac{{{p[p['pair'] + '_only']} + "
                rf"{p['abc']}}}{{{n}}} = {_dfrac(p['p_xy'])}",
                engine=1,
            ),
            rf"P({X} \text{{ and }} {Y}) {rel} P({X}) \times P({Y})",
            MemoLine(
                rf"\therefore\ {X} \text{{ and }} {Y} \text{{ are {concl}}}", engine=1
            ),
        ],
    )


VENN_TOTALS_PARTS = (
    PartSpec("diagram", _vt_diagram, default_marks=3),
    PartSpec("at_least_two", _vt_at_least_two, default_marks=2),
    PartSpec("independence", _vt_independence, default_marks=4),
)


# ── codes counted slot by slot (code_slot_counting) ───────────────────────────


def _cc_int(n: int) -> str:
    """A count as LaTeX with space-grouped thousands: ``67\\,600``."""
    return f"{n:,}".replace(",", r"\,")


def _cc_letters(letters, joiner: str = "or") -> str:
    """'W', 'W or Z', 'D, F, I or Q' ('and' for a list of letters all meant)."""
    letters = list(letters)
    if len(letters) == 1:
        return letters[0]
    return ", ".join(letters[:-1]) + f" {joiner} " + letters[-1]


def _cc_rule(p: dict) -> str:
    """The last digit's rule as a phrase: 'an odd digit', 'a digit more than 4'."""
    return {
        "odd": "an odd digit",
        "even": "an even digit",
        "prime": "a prime digit",
        "more_than": f"a digit more than {p['k']}",
    }[p["rule"]]


@registers(code_slot_counting)
def template_code_slot_counting(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for codes counted slot by slot (see
    ``content/problems/code_slot_counting.py``): free, restricted, then one rule
    dropped and the percentage rise."""
    return ProblemCard(
        instruction=(
            "A company gives each customer a four-character code of the form "
            "letter, digit, letter, digit, using the 26 letters of the alphabet "
            "and the digits 0 to 9."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(CODE_SLOT_PARTS, conv), code_slot_counting, params, detail
        ),
    )


def _cc_free(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        "How many codes are possible if letters and digits may be repeated?",
        [
            MemoLine.of(
                Ticked(r"26 \times 10 \times 26 \times 10", hand=1),
                rf" = {_cc_int(p['n_free'])}",
                engine=1,
            )
        ],
    )


def _cc_rules(p: dict) -> list[str]:
    return [
        f"The letters {_cc_letters(p['barred'], 'and')} may not be used.",
        f"A code may not start with {_cc_letters(p['starts'])}.",
        "No letter or digit may appear twice in a code.",
        f"A code must end in {_cc_rule(p)}.",
    ]


def _cc_restricted(p: dict, *, conv: Conventions) -> PartText:
    rules = "".join(f"<li>{r}</li>" for r in _cc_rules(p))
    n_b, n_s = len(p["barred"]), len(p["starts"])
    return PartText(
        f'How many codes are possible under these rules?<ul class="clues">{rules}</ul>',
        [
            rf"\text{{letters allowed: }} 26 - {n_b} = {p['allowed']}",
            MemoLine(
                rf"\text{{first letter: }} {p['allowed']} - {n_s} = {p['first']}",
                hand=1,
            ),
            rf"\text{{last digit: }} {p['last']}",
            MemoLine(rf"\text{{first digit: }} 10 - 1 = {p['second']}", hand=1),
            MemoLine(
                rf"\text{{second letter: }} {p['allowed']} - 1 = {p['third']}", hand=1
            ),
            MemoLine(
                rf"{p['first']} \times {p['second']} \times {p['third']} \times "
                rf"{p['last']} = {_cc_int(p['n_restricted'])}",
                engine=1,
            ),
        ],
    )


def _cc_dropped(p: dict) -> str:
    return {
        "barred": f"now allows {_cc_letters(p['barred'], 'and')} to be used",
        "repeats": "now allows letters and digits to be repeated",
        "start": f"now allows a code to start with {_cc_letters(p['starts'])}",
    }[p["drop"]]


def _cc_changed(p: dict) -> list[str]:
    """The slots whose options change once the rule is dropped."""
    a, n_s = p["allowed"], len(p["starts"])
    if p["drop"] == "barred":
        return [
            rf"\text{{first letter: }} 26 - {n_s} = {p['r_first']}",
            rf"\text{{second letter: }} 26 - 1 = {p['r_third']}",
        ]
    if p["drop"] == "repeats":
        return [
            rf"\text{{first digit: }} {p['r_second']}",
            rf"\text{{second letter: }} {p['r_third']}",
        ]
    return [
        rf"\text{{first letter: }} {p['r_first']}",
        rf"\text{{second letter: }} {a} - 1 = {p['r_third']}",
    ]


def _cc_relaxed(p: dict, *, conv: Conventions) -> PartText:
    pct = conv.dp2tex(_half_up(p["pct"]))
    return PartText(
        f"The company {_cc_dropped(p)}; the other rules of the previous question "
        "still hold. Calculate the percentage increase in the number of codes, "
        "correct to two decimal places.",
        [
            *_cc_changed(p),
            MemoLine(
                rf"{p['r_first']} \times {p['r_second']} \times {p['r_third']} \times "
                rf"{p['last']} = {_cc_int(p['n_relaxed'])}",
                engine=1,
            ),
            MemoLine(
                rf"\dfrac{{{_cc_int(p['n_relaxed'])} - {_cc_int(p['n_restricted'])}}}"
                rf"{{{_cc_int(p['n_restricted'])}}} \times 100 = {pct}\%",
                engine=1,
            ),
        ],
    )


CODE_SLOT_PARTS = (
    PartSpec("free", _cc_free, default_marks=2),
    PartSpec("restricted", _cc_restricted, default_marks=4),
    PartSpec("relaxed", _cc_relaxed, default_marks=2),
)


def _tw_frac(q) -> str:
    return sympy.latex(q).replace(r"\frac", r"\dfrac")


def _tw_table(p: dict) -> str:
    ctx = TW_CONTEXTS[p["context"]]
    (r1, r2), (c1, c2) = ctx["rows"], ctx["cols"]
    return (
        r"\begin{array}{|l|c|c|c|} \hline "
        rf"& \text{{{c1}}} & \text{{{c2}}} & \text{{Total}} \\ \hline "
        rf"\text{{{r1}}} & a & b & c \\ \hline "
        rf"\text{{{r2}}} & {p['m1']} & {p['m2']} & f \\ \hline "
        rf"\text{{Total}} & e & d & {p['total']} \\ \hline "
        r"\end{array}"
    )


@registers(two_way_independent_cell)
def template_two_way_independent_cell(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for a two-way table with independent events:
    a missing total shown, then a probability (see
    ``content/problems/two_way_independent_cell.py``)."""
    p = params
    return ProblemCard(
        instruction=TW_CONTEXTS[p["context"]]["stem"],
        display_math=_tw_table(p),
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(TWO_WAY_INDEPENDENT_CELL_PARTS, conv),
            two_way_independent_cell,
            p,
            detail,
        ),
    )


def _tw_show(p: dict, *, conv: Conventions) -> PartText:
    ctx = TW_CONTEXTS[p["context"]]
    row, col = ctx["rows"][1], ctx["cols"][0]
    n, f, m1 = p["total"], p["row2"], p["m1"]
    event = rf"P(\text{{{row} and {col}}})"
    return PartText(
        f'The events "{row}" and "{col}" are independent. Show that $e = {p["col1"]}$.',
        [
            MemoLine(rf"{event} = P(\text{{{row}}}) \times P(\text{{{col}}})", hand=1),
            # the joint and the row's probability, a mark each
            MemoLine.of(
                rf"f = {m1} + {p['m2']} = {f}, \quad ",
                Ticked(rf"\dfrac{{{m1}}}{{{n}}}", engine=1),
                " = ",
                Ticked(rf"\dfrac{{{f}}}{{{n}}}", engine=1),
                rf" \times \dfrac{{e}}{{{n}}}",
            ),
            rf"e = \dfrac{{{m1} \times {n}}}{{{f}}} = {p['col1']}",
        ],
    )


def _tw_joint(p: dict, *, conv: Conventions) -> PartText:
    ctx = TW_CONTEXTS[p["context"]]
    n, b = p["total"], p["b"]
    answer = _tw_frac(p["p_answer"])
    if p["p_answer"].q != n:  # it simplifies: show the count over N first
        answer = rf"\dfrac{{{b}}}{{{n}}} = {answer}"
    exact = (p["p_answer"] * 100).q == 1
    approx = ("= " if exact else r"\approx ") + conv.num_tex(
        f"{_half_up(p['p_answer']):.2f}"
    )
    return PartText(
        "A learner is chosen at random from everyone in the survey. Calculate the "
        f"probability that the learner is {ctx['row_noun'][0]} and "
        f"{ctx['col_noun'][1]}.",
        [
            MemoLine(rf"d = {n} - {p['col1']} = {p['d']}", hand=1),
            MemoLine(rf"b = {p['d']} - {p['m2']} = {b}", engine=1),
            MemoLine(rf"P = {answer} {approx}", engine=1),
        ],
    )


TWO_WAY_INDEPENDENT_CELL_PARTS = (
    PartSpec("show", _tw_show, default_marks=3),
    PartSpec("joint", _tw_joint, default_marks=3),
)


@registers(venn_two_set_counts)
def template_venn_two_set_counts(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Two sets from their totals (Cambridge 0580 2025 Specimen P4 11): the stem
    prints n(ℰ), the count outside both, n(A) and n(B), and the diagram with the
    outside count in; (a) the overlap, (b) one set only."""
    p = params
    return ProblemCard(
        instruction=(
            rf"$n(\mathscr{{E}}) = {p['n_total']}$, "
            rf"$n\left((A \cup B)'\right) = {p['none']}$, "
            rf"$n(A) = {p['n_a']}$ and $n(B) = {p['n_b']}$. "
            "The Venn diagram shows the count outside both sets."
        ),
        display_math="",
        worked_steps=[],
        graph_svg=venn2({"none": p["none"]}),
        subparts=compose_parts(
            bind_conv(VENN_TWO_SET_COUNTS_PARTS, conv),
            venn_two_set_counts,
            params,
            detail,
        ),
    )


def _venn_two_set_counts_intersection(p: dict, *, conv: Conventions) -> PartText:
    filled = {
        "a_only": p["a_only"],
        "b_only": p["b_only"],
        "ab": p["both"],
        "none": p["none"],
    }
    return PartText(
        r"Find $n(A \cap B)$.",
        [
            MemoLine(
                rf"n(A \cup B) = {p['n_total']} - {p['none']} = {p['union']}",
                engine=1,
            ),
            MemoLine(
                rf"n(A \cap B) = {p['n_a']} + {p['n_b']} - {p['union']} = {p['both']}"
                r" \quad \text{(the overlap is counted in both totals)}",
                engine=1,
            ),
        ],
        memo_svg=venn2(filled),
    )


def _venn_two_set_counts_only(p: dict, *, conv: Conventions) -> PartText:
    if p["only"] == "b":
        asked, total = r"A' \cap B", p["n_b"]
    else:
        asked, total = r"A \cap B'", p["n_a"]
    return PartText(
        f"Find $n({asked})$.",
        [
            MemoLine(
                rf"n({asked}) = {total} - {p['both']} = {p['answer_only']}", engine=1
            )
        ],
    )


VENN_TWO_SET_COUNTS_PARTS = (
    PartSpec("intersection", _venn_two_set_counts_intersection, default_marks=2),
    PartSpec("only", _venn_two_set_counts_only, default_marks=1),
)


@registers(fraction_tree_complete)
def template_fraction_tree_complete(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for Cambridge 0580 2025 specimen P4 7: three
    fractions for a two-stage day, and the tree with the first event's branch and
    the second's after it filled in (see
    ``content/problems/fraction_tree_complete.py``)."""
    p = params
    c = FRACTION_TREE_CONTEXTS[p["context"]]
    return ProblemCard(
        instruction=(
            f"On any day, the probability that {c['first']} is ${_ft(p['p'])}$. "
            f"{c['if_yes']}, the probability that {c['second']} is "
            f"${_ft(p['q1'])}$. {c['if_no']}, the probability that {c['second']} "
            f"is ${_ft(p['q2'])}$."
        ),
        display_math="",
        worked_steps=[],
        graph_svg=_fraction_tree(p, given_only=True),
        subparts=compose_parts(
            bind_conv(FRACTION_TREE_COMPLETE_PARTS, conv),
            fraction_tree_complete,
            {**p, **fraction_tree_model(p).results()},
            detail,
        ),
    )


def _ft(r) -> str:
    """A probability as a small LaTeX fraction (no $ delimiters)."""
    r = sympy.Rational(r)
    return str(r.p) if r.q == 1 else rf"\tfrac{{{r.p}}}{{{r.q}}}"


_TREE_BLANK = "______"


def _fraction_tree(p: dict, *, given_only: bool = False) -> str:
    """The tree with every branch's fraction, or (``given_only``) only the first
    event's branch and the second's after it, the other four left blank to fill."""
    shown = ("p", "q1") if given_only else _TREE_BRANCHES
    probs = {
        k: (f"{p[k].p}/{p[k].q}" if k in shown else _TREE_BLANK) for k in _TREE_BRANCHES
    }
    return _tree_svg(FRACTION_TREE_CONTEXTS[p["context"]]["labels"], probs)


def _fraction_tree_complete_expected(p: dict, *, conv: Conventions) -> PartText:
    c = FRACTION_TREE_CONTEXTS[p["context"]]
    return PartText(
        f"In a period of {p['n']} days, on how many days would you expect "
        f"{c['expect']}?",
        [MemoLine(rf"{p['n']} \times {_ft(p['p'])} = {p['expected']}", engine=1)],
    )


def _fraction_tree_complete_tree(p: dict, *, conv: Conventions) -> PartText:
    a, a_not, b, b_not = FRACTION_TREE_CONTEXTS[p["context"]]["labels"]
    f = {k: _ft(p[k]) for k in _TREE_BRANCHES}
    return PartText(
        "Complete the tree diagram.",
        [
            rf"\text{{{a_not}: }} 1 - {f['p']} = {f['p_not']}",
            MemoLine(
                rf"\text{{after {a}, {b_not}: }} 1 - {f['q1']} = {f['q1_not']}",
                hand=1,
            ),
            rf"\text{{after {a_not}, {b}: }} {f['q2']}"
            r"\quad\text{(given)}",
            MemoLine(
                rf"\text{{after {a_not}, {b_not}: }} 1 - {f['q2']} = {f['q2_not']}",
                hand=1,
            ),
            r"\text{M1 for two or three of the four right}",
        ],
        memo_svg=_fraction_tree(p),
    )


def _fraction_tree_complete_total(p: dict, *, conv: Conventions) -> PartText:
    c = FRACTION_TREE_CONTEXTS[p["context"]]
    a, a_not, b, _ = c["labels"]
    f = {k: _ft(p[k]) for k in (*_TREE_BRANCHES, "via_first", "via_other", "answer")}
    return PartText(
        f"Find the probability that, on any day, {c['second']}.",
        [
            rf"P(\text{{{b}}}) = P(\text{{{a}, {b}}}) + P(\text{{{a_not}, {b}}})",
            MemoLine(
                rf"= {f['p']} \times {f['q1']} + {f['p_not']} \times {f['q2']}"
                r"\quad\text{(M1 for one product)}",
                engine=2,
            ),
            MemoLine(
                rf"= {f['via_first']} + {f['via_other']} = {f['answer']}", engine=1
            ),
        ],
    )


FRACTION_TREE_COMPLETE_PARTS = (
    PartSpec("expected", _fraction_tree_complete_expected, default_marks=1),
    PartSpec("tree", _fraction_tree_complete_tree, default_marks=2),
    PartSpec("total", _fraction_tree_complete_total, default_marks=3),
)
