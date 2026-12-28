"""
``whole_number_part_rounded`` (Cambridge 0580 2025 Specimen P1 1(a) to 1(c)).
Numbers only.

The total and the part are read off the card. The rest is checked by adding it back,
the rounding through ``decimal``, the words by a word table of the test's
own; the marks go through the verifier and the F1
predicate is exercised both ways.
"""

import re
from decimal import ROUND_HALF_UP, Decimal

import pytest

from content.problems.whole_number_part_rounded import whole_number_part_rounded
from content.scope.whole_number_part_rounded import whole_number_part_rounded_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain
from worksheets.cards import line_ticks
from worksheets.conventions import CAMBRIDGE, NSC
from worksheets.grading import grade
from worksheets.templates.number import template_whole_number_part_rounded

_SEEDS = range(300)
_ENGINE = Engine(
    registry=InMemoryRegistry({whole_number_part_rounded.id: whole_number_part_rounded})
)


def _inst(seed):
    return _ENGINE.instantiate(whole_number_part_rounded.id, seed=seed)


def _card(seed, conv=CAMBRIDGE):
    return template_whole_number_part_rounded(_inst(seed).params, conv=conv)


def _marks(params, *typed):
    chain = build_verifier_chain(whole_number_part_rounded.verifier_spec, params)
    steps = [SubmittedStep(t) for t in typed]
    return chain.rate(SolutionAttempt(steps=steps)).marks_awarded


def _bad(**change):
    inst = _inst(1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


_STEM = re.compile(r"has ([\d\u00a0]+) books\. Of these, ([\d\u00a0]+) are")
_PLACES = {"ten": 1, "hundred": 2, "thousand": 3}


def _int(text):
    return int(re.sub(r"\\,|\u00a0", "", text))


def _printed(card):
    total, part = (_int(t) for t in _STEM.search(card.instruction).groups())
    assert (
        _int(re.search(r"number ([\d\u00a0]+) in", card.subparts[1].instruction)[1])
        == part
    )
    asked = card.subparts[2].instruction
    assert _int(re.search(r"number ([\d\u00a0]+) correct", asked)[1]) == part
    return total, part, re.search(r"nearest (\w+)\.", asked)[1]


def _rounded(part, word):
    return int(Decimal(part).quantize(Decimal(f"1e{_PLACES[word]}"), ROUND_HALF_UP))


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        params, card = _inst(seed).params, _card(seed)
        total, part, word = _printed(card)
        rest = _int(str(card.subparts[0].memo_steps[-1]).split("= ")[1])
        assert rest + part == total and rest == params["rest"], seed
        rounded = _int(str(card.subparts[2].memo_steps[-1]))
        assert rounded == params["rounded"] == _rounded(part, word), seed


def test_the_source_numbers_reproduce_its_answers():
    # 20 000 and 17 875 to the nearest hundred: 2125 and 17 900
    p = {"total": 20000, "part": 17875, "place": 100, "rest": 2125, "rounded": 17900}
    assert _rounded(17875, "hundred") == 17900
    words = "seventeen thousand eight hundred and seventy-five"
    assert _marks(p, "2125", words, "17900") == 3
    assert _marks(p, "2125", words, "17800") == 2
    assert _marks(p, "2126", "17 thousand 875", "17901") == 0


_UNITS = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen "
    "fourteen fifteen sixteen seventeen eighteen nineteen"
).split()
_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()


def _value(words):
    """The number a wording says, read word by word."""
    total = group = 0
    for word in re.findall(r"[a-z]+", words):
        if word in _UNITS:
            group += _UNITS.index(word)
        elif word in _TENS:
            group += 10 * (_TENS.index(word) + 2)
        elif word == "hundred":
            group *= 100
        elif word == "thousand":
            total, group = total + 1000 * group, 0
        else:
            assert word == "and", word
    return total + group


def test_the_memo_words_say_the_printed_number():
    for seed in _SEEDS:
        params, card = _inst(seed).params, _card(seed)
        _, part, _ = _printed(card)
        words = re.fullmatch(r"\\text\{(.+)\}", card.subparts[1].memo_steps[-1])[1]
        assert _value(words) == part, seed
        typed = (str(params["rest"]), words, str(params["rounded"]))
        assert _marks(params, *typed) == 3, seed


def test_grade_reads_the_words_it_reveals():
    pid = whole_number_part_rounded.id
    shown = grade(pid, 1, [{"value": "0"}] * 3, reveal=True)["steps"]
    typed = [{"value": s["expected_value"]} for s in shown]
    again = grade(pid, 1, typed)
    assert again["marks_awarded"] == again["marks_possible"] == 3
    digits = grade(pid, 1, [typed[0], typed[0], typed[2]])["steps"][1]
    assert (digits["marks_awarded"], digits["value_read"]) == (0, False)


@pytest.mark.parametrize(
    ("part", "place", "rounded", "why"),
    [
        (24300, 100, 24300, "already a whole number of hundreds"),
        (24350, 100, 24400, "halfway"),
        (24349, 100, 24300, r"24\,300 < 24\,349 < 24\,400"),
        (29996, 10, 30000, r"29\,990 < 29\,996 < 30\,000"),
    ],
)
def test_the_memo_says_which_way_and_why(part, place, rounded, why):
    from content.problems.whole_number_part_rounded import round_to

    assert round_to(part, place) == rounded
    p = {"total": 40000, "part": part, "place": place}
    p |= {"rest": 40000 - part, "rounded": rounded}
    memo = template_whole_number_part_rounded(p, conv=CAMBRIDGE).subparts[2].memo_steps
    assert why in memo[0]


def test_the_syllabus_decides_where_thousands_are_grouped():
    p = {"total": 20000, "part": 17875, "place": 100, "rest": 2125, "rounded": 17900}
    memo = {
        conv.name: template_whole_number_part_rounded(p, conv=conv)
        .subparts[0]
        .memo_steps[-1]
        for conv in (CAMBRIDGE, NSC)
    }
    assert memo["cambridge"].endswith("= 2125")
    assert memo["nsc"].endswith(r"= 2\,125")


def test_the_memo_ticks_add_up_to_the_marks():
    for sp in _card(1).subparts:
        assert [sum(t) for t in zip(*map(line_ticks, sp.memo_steps))] == [1, 0]
        assert sp.marks == sp.auto_marks == 1


@pytest.mark.parametrize(
    "change",
    [
        {"total": 20500},
        {"total": 60000},
        {"part": 9999},
        {"part": 10000},
        {"total": 20000, "part": 20000},
        {"place": 50},
        {"part": 17875.5},
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    assert whole_number_part_rounded_in_scope(_bad(**change))


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert whole_number_part_rounded_in_scope(_inst(seed)) == [], seed


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert (
        PROBLEMS[whole_number_part_rounded.id].template
        is template_whole_number_part_rounded
    )
