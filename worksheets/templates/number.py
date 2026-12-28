"""
Number templates: short non-calculator items on whole numbers, percentages,
fractions of an amount, the order of operations, negatives and indices.
"""

from __future__ import annotations

import itertools
import math

import sympy

from content.problems.digit_cards_in_interval import digit_cards_in_interval
from content.problems.negative_index_value import negative_index_value
from content.problems.negative_minus_negative import negative_minus_negative
from content.problems.order_of_operations_sum import order_of_operations_sum
from content.problems.percentage_missing_part import percentage_missing_part
from content.problems.ratio_simplest_form import ratio_simplest_form
from content.problems.square_multiple_least import square_multiple_least
from content.problems.time_zone_difference import DAYS, time_zone_difference
from content.problems.unit_fraction_left import unit_fraction_left
from content.problems.whole_number_part_rounded import whole_number_part_rounded
from problem_instantiation_tool.clock import (
    DAY,
    clock_text,
    difference_text,
    direction,
    duration_text,
)
from problem_instantiation_tool.number_words import number_in_words
from worksheets.cards import MemoLine, ProblemCard
from worksheets.conventions import NSC, Conventions
from worksheets.registration import registers
from worksheets.templates._compound import (
    PartSpec,
    PartText,
    bind_conv,
    compose_parts,
)
from worksheets.templates._format import _dec_exact


def _whole(n: int, conv: Conventions, separator: str) -> str:
    """A whole number with its thousands grouped where the syllabus groups them."""
    if abs(n) < conv.group_from:
        return str(n)
    return f"{n:,}".replace(",", separator)


def _whole_tex(n: int, conv: Conventions) -> str:
    return _whole(n, conv, conv.group_tex)


def _whole_text(n: int, conv: Conventions) -> str:
    return _whole(n, conv, conv.group_text)


# ── one whole number, two asks ───────────────────────────────────────────────


@registers(whole_number_part_rounded)
def template_whole_number_part_rounded(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for Cambridge 0580 2025 Specimen P1 1(a) to
    1(c): a total and a part of it (see
    ``content/problems/whole_number_part_rounded.py``)."""
    total = _whole_text(params["total"], conv)
    part = _whole_text(params["part"], conv)
    return ProblemCard(
        instruction=f"A library has {total} books. Of these, {part} are fiction.",
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(WHOLE_NUMBER_PART_ROUNDED_PARTS, conv),
            whole_number_part_rounded,
            params,
            detail,
        ),
    )


def _whole_number_rest(p: dict, *, conv: Conventions) -> PartText:
    total, part, rest = (_whole_tex(p[k], conv) for k in ("total", "part", "rest"))
    return PartText(
        "Work out how many of the books are not fiction.",
        [MemoLine(rf"{total} - {part} = {rest}", engine=1)],
    )


def _whole_number_words(p: dict, *, conv: Conventions) -> PartText:
    part = p["part"]
    thousands, rest = divmod(part, 1000)
    groups = rf"{_whole_tex(part, conv)} = {thousands} \text{{ thousand}}"
    if rest:
        groups += rf" + {rest}"
    return PartText(
        f"Write the number {_whole_text(part, conv)} in words.",
        [groups, MemoLine(rf"\text{{{number_in_words(part)}}}", engine=1)],
    )


_PLACE_WORDS = {10: "ten", 100: "hundred", 1000: "thousand"}


def _whole_number_rounded(p: dict, *, conv: Conventions) -> PartText:
    part, place = p["part"], p["place"]
    low = part // place * place
    n, lo, hi, answer = (
        _whole_tex(v, conv) for v in (part, low, low + place, p["rounded"])
    )
    if part == low:
        why = rf"{n} \text{{ is already a whole number of {_PLACE_WORDS[place]}s}}"
    elif 2 * (part - low) == place:
        why = rf"{n} \text{{ is halfway from }} {lo} \text{{ to }} {hi}\text{{: up}}"
    else:
        why = rf"{lo} < {n} < {hi}\text{{, nearer }} {answer}"
    return PartText(
        f"Write the number {_whole_text(part, conv)} correct to the nearest "
        f"{_PLACE_WORDS[place]}.",
        [why, MemoLine(answer, engine=1)],
    )


WHOLE_NUMBER_PART_ROUNDED_PARTS = (
    PartSpec("rest", _whole_number_rest, default_marks=1),
    PartSpec("words", _whole_number_words, default_marks=1),
    PartSpec("rounded", _whole_number_rounded, default_marks=1),
)


# ── multiples and squares ────────────────────────────────────────────────────


def _prime_product(factors: dict[int, int]) -> str:
    return r" \times ".join(
        f"{p}^{{{e}}}" if e > 1 else str(p) for p, e in factors.items()
    )


@registers(square_multiple_least)
def template_square_multiple_least(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0580 2025 Specimen P1 3: the least square that is a
    multiple of k (see ``content/problems/square_multiple_least.py``)."""
    k, square = params["k"], params["square"]
    root = math.isqrt(square)
    factors = sympy.factorint(k)
    odd = [p for p, e in factors.items() if e % 2]
    if odd:
        lines = [
            rf"{k} = {_prime_product(factors)}"
            if len(factors) > 1 or k != odd[0]
            # a prime is its own product: nothing to write out
            else rf"{k} \text{{ is prime}}",
            r"\text{a square has every prime an even number of times}",
        ]
        product = r" \times ".join(str(v) for v in (k, *odd))
        answer = rf"{product} = {square} = {root}^{{2}}"
    else:
        lines = [rf"{k} \text{{ is itself a square, and a multiple of }} {k}"]
        answer = rf"{square} = {root}^{{2}}"
    ticked = MemoLine(answer, engine=2)
    note = (
        rf"\text{{one mark of the two instead for another square or another "
        rf"multiple of {k}}}"
    )
    return ProblemCard(
        instruction=(
            f"Find the smallest number that is both a multiple of {k} and a "
            "square number."
        ),
        display_math="",
        worked_steps=[*lines, ticked, note] if detail == "full" else [ticked],
    )


# ── place value ──────────────────────────────────────────────────────────────


@registers(digit_cards_in_interval)
def template_digit_cards_in_interval(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0580 2025 Specimen P1 5: four digit cards and an
    interval, asked one number in it (see
    ``content/problems/digit_cards_in_interval.py``)."""
    low, high = params["low"], params["high"]
    lead, *rest = str(params["answers"][0])
    made = sorted(int(lead + "".join(p)) for p in itertools.permutations(rest))
    listed = ",\\; ".join(_whole_tex(n, conv) for n in made)
    right = r" \text{ or } ".join(_whole_tex(n, conv) for n in params["answers"])
    working = [
        rf"\text{{between {_whole_text(low, conv)} and {_whole_text(high, conv)}, "
        rf"so the first digit is {lead}}}",
        rf"\text{{in order: }} {listed}",
    ]
    ticked = MemoLine(rf"{right} \text{{ (any one)}}", engine=1)
    return ProblemCard(
        instruction=(
            "Each card has one digit on it. Use all four cards, each of them once, to "
            f"make a number between {_whole_text(low, conv)} and "
            f"{_whole_text(high, conv)}."
        ),
        display_math=r" \quad ".join(rf"\boxed{{{d}}}" for d in params["cards"]),
        worked_steps=[*working, ticked] if detail == "full" else [ticked],
    )


# ── parts of a whole ─────────────────────────────────────────────────────────


@registers(percentage_missing_part)
def template_percentage_missing_part(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0580 2025 Specimen P1 4: two percentages of a whole
    in three parts, asked the third (see
    ``content/problems/percentage_missing_part.py``)."""
    first, second, known, missing = (
        _dec_exact(params[k], conv) for k in ("first", "second", "known", "missing")
    )
    full = [
        MemoLine(rf"{first} + {second} = {known}", engine=1),
        MemoLine(rf"k = 100 - {known} = {missing}", engine=1),
    ]
    return ProblemCard(
        instruction=(
            "A fruit drink is made from apple, pear and lemon juice only. The table "
            "shows the percentage of each juice in the drink. Find the value of $k$."
        ),
        display_math=(
            r"\begin{array}{c|c}\text{juice} & \text{percentage} \\ \hline "
            rf"\text{{apple}} & {first}\% \\ \text{{pear}} & {second}\% \\ "
            r"\text{lemon} & k\%\end{array}"
        ),
        worked_steps=full,
    )


@registers(unit_fraction_left)
def template_unit_fraction_left(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0580 2025 Specimen P1 9: what is left of an amount
    after 1/n of it is used (see ``content/problems/unit_fraction_left.py``)."""
    n, taken, left = params["n"], params["taken"], params["left"]
    amount = _whole_tex(params["amount"], conv)
    grams = r"\ \text{g}"
    rest = _whole_tex(left, conv)
    full = [
        MemoLine(rf"{amount} \div {n} = {taken}{grams}\text{{ used}}", engine=1),
        MemoLine(rf"{amount} - {taken} = {rest}{grams}", engine=1),
    ]
    return ProblemCard(
        instruction=(
            f"A bag holds {_whole_text(params['amount'], conv)}\u00a0g of rice. "
            rf"A cook uses $\frac{{1}}{{{n}}}$ of the rice. Find the mass of the "
            "rice that is left, in grams."
        ),
        display_math="",
        worked_steps=full,
    )


@registers(ratio_simplest_form)
def template_ratio_simplest_form(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0580 2025 Specimen P1 6: a ratio of two whole numbers
    to cancel (see ``content/problems/ratio_simplest_form.py``)."""
    first, second = params["first"], params["second"]
    p, q = params["simplest"]
    factor = first // p
    ticked = MemoLine(rf"{first} : {second} = {p} : {q}", engine=1)
    working = [
        rf"\text{{highest common factor of }} {first} \text{{ and }} {second}"
        rf"\text{{: }} {factor}",
        rf"{first} \div {factor} = {p}, \quad {second} \div {factor} = {q}",
    ]
    return ProblemCard(
        instruction="Simplify this ratio fully.",
        display_math=rf"{first} : {second}",
        worked_steps=[*working, ticked] if detail == "full" else [ticked],
    )


# ── times of day ─────────────────────────────────────────────────────────────


@registers(time_zone_difference)
def template_time_zone_difference(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0580 2025 Specimen P1 13: a flight's local times and its
    length, asked the time difference (see
    ``content/problems/time_zone_difference.py``)."""
    start, end = params["start"], params["end"]
    day = DAYS.index(params["day"])

    def at(minutes: int) -> str:
        return f"{clock_text(minutes)} on {DAYS[(day + minutes // DAY) % 7]}"

    leaves, lands, flight = (params[k] for k in ("leaves", "lands", "flight"))
    difference = params["difference"]
    landed = leaves + flight  # on the clocks of the place it left
    full = [
        rf"\text{{it lands at }} {_clock_tex(leaves)} + "
        rf"\text{{{duration_text(flight)}, on the clocks in {start}:}}",
        MemoLine(rf"\text{{{at(landed)}}}", engine=1),
        rf"\text{{the clocks in {end} show {at(lands)}}}",
        MemoLine(rf"\text{{difference: {duration_text(abs(difference))}}}", engine=1),
        MemoLine(
            rf"\text{{{end} is {direction(difference)} (its clocks show the "
            rf"{'later' if difference > 0 else 'earlier'} time)}}",
            engine=1,
        ),
        rf"\text{{first mark also for }} {_clock_tex(lands - flight)}"
        rf"\text{{, the time in {end} when it left}}",
    ]
    short = [MemoLine(rf"\text{{{end} is {difference_text(difference)}}}", engine=3)]
    return ProblemCard(
        instruction=(
            f"A plane leaves {start} at {at(leaves)}, local time. It lands in {end} "
            f"at {at(lands)}, local time. The flight takes {duration_text(flight)}. "
            f"Work out the time difference between {start} and {end}, and state "
            f"whether the time in {end} is ahead of or behind the time in {start}."
        ),
        display_math="",
        worked_steps=full if detail == "full" else short,
    )


def _clock_tex(minutes: int) -> str:
    return rf"\text{{{clock_text(minutes)}}}"


# ── short drills ─────────────────────────────────────────────────────────────


@registers(order_of_operations_sum)
def template_order_of_operations_sum(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0580 2025 Specimen P1 11(a): a + b × c (see
    ``content/problems/order_of_operations_sum.py``)."""
    a, b, c = params["a"], params["b"], params["c"]
    sum_tex = rf"{a} + {b} \times {c}"
    return ProblemCard(
        instruction="Work out.",
        display_math=sum_tex,
        worked_steps=[
            MemoLine(
                rf"{sum_tex} = {a} + {params['product']} = {params['value']}", engine=1
            )
        ],
    )


@registers(negative_minus_negative)
def template_negative_minus_negative(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0580 2025 Specimen P1 11(b): −m − (−n) (see
    ``content/problems/negative_minus_negative.py``)."""
    m, n = params["m"], params["n"]
    difference = rf"-{m} - (-{n})"
    return ProblemCard(
        instruction="Work out.",
        display_math=difference,
        worked_steps=[
            MemoLine(rf"{difference} = -{m} + {n} = {params['value']}", engine=1)
        ],
    )


@registers(negative_index_value)
def template_negative_index_value(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0580 2025 Specimen P1 11(c): b to the power −n (see
    ``content/problems/negative_index_value.py``)."""
    b, n, power = params["b"], params["n"], params["power"]
    index = rf"{b}^{{-{n}}}"
    under = rf"\frac{{1}}{{{b}^{{{n}}}}} = " if n > 1 else ""
    ticked = MemoLine(rf"{index} = {under}\frac{{1}}{{{power}}}", engine=2)
    note = (
        r"\text{one mark of the two instead for 1 over another number, or for }"
        rf" {power}"
    )
    return ProblemCard(
        instruction="Work out.",
        display_math=index,
        worked_steps=[ticked, note] if detail == "full" else [ticked],
    )
