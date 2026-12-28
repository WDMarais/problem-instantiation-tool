"""
``time_zone_difference`` (Cambridge 0580 2025 Specimen P1 13). Numbers only.

The times, days and flight are read off the card and worked through ``datetime``; the
city offsets are checked against the time zone database; the marks go through the
verifier and /grade, and the F1 predicate is exercised both ways.
"""

import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from content.problems.time_zone_difference import (
    DAYS,
    ROUTES,
    UTC_MINUTES,
    time_zone_difference,
)
from content.scope.time_zone_difference import time_zone_difference_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain
from worksheets.cards import line_ticks
from worksheets.conventions import CAMBRIDGE
from worksheets.grading import grade
from worksheets.templates.number import template_time_zone_difference

_SEEDS = range(300)
_ENGINE = Engine(
    registry=InMemoryRegistry({time_zone_difference.id: time_zone_difference})
)
_ZONES = {
    "Accra": "Africa/Accra",
    "Brisbane": "Australia/Brisbane",
    "Colombo": "Asia/Colombo",
    "Dubai": "Asia/Dubai",
    "Johannesburg": "Africa/Johannesburg",
    "Kathmandu": "Asia/Kathmandu",
    "Lagos": "Africa/Lagos",
    "Mumbai": "Asia/Kolkata",
    "Nairobi": "Africa/Nairobi",
    "Perth": "Australia/Perth",
    "Singapore": "Asia/Singapore",
    "Tokyo": "Asia/Tokyo",
}
_CARD = re.compile(
    r"A plane leaves (\w+) at (\d\d) (\d\d) on (\w+), local time\. "
    r"It lands in (\w+) at (\d\d) (\d\d) on (\w+), local time\. "
    r"The flight takes (\d+) hours?(?: (\d+) minutes?)?\. .*"
)


def _inst(seed):
    return _ENGINE.instantiate(time_zone_difference.id, seed=seed)


def _card(seed, detail="full"):
    return template_time_zone_difference(_inst(seed).params, detail, conv=CAMBRIDGE)


def _printed(card):
    """Departure, arrival (as the clocks show them) and flight, from the card."""
    m = _CARD.fullmatch(card.instruction)
    monday = datetime(2024, 1, 1)
    leaves, lands = (
        monday + timedelta(days=DAYS.index(d), hours=int(h), minutes=int(mi))
        for h, mi, d in (m.group(2, 3, 4), m.group(6, 7, 8))
    )
    if lands < leaves:  # Sunday to Monday
        lands += timedelta(days=7)
    return leaves, lands, timedelta(hours=int(m[9]), minutes=int(m[10] or 0))


def _bad(**change):
    inst = _inst(1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        card, params = _card(seed), _inst(seed).params
        leaves, lands, flight = _printed(card)
        ahead = lands - (leaves + flight)
        assert timedelta(minutes=params["difference"]) == ahead, seed
        home, away = leaves + flight, lands - flight
        assert params["clock"] == tuple(60 * t.hour + t.minute for t in (home, away))
        memo = [str(line) for line in card.worked_steps]
        assert f"{home:%H %M} on {DAYS[home.weekday()]}" in memo[1], seed
        assert f"{away:%H %M}" in memo[5], seed
        minutes = int(abs(ahead).total_seconds()) // 60
        said = [int(n) for n in re.findall(r"\d+", memo[3])]
        assert said == [n for n in divmod(minutes, 60) if n], seed
        assert ("ahead" in memo[4]) == (ahead > timedelta(0)), seed
        assert ("later" in memo[4]) == (ahead > timedelta(0)), seed


def test_the_cities_keep_these_times_all_year():
    assert {city for route in ROUTES for city in route} == set(UTC_MINUTES)
    for city, minutes in UTC_MINUTES.items():
        for month in range(1, 13):
            there = datetime(2026, month, 1, tzinfo=ZoneInfo(_ZONES[city]))
            assert there.utcoffset() == timedelta(minutes=minutes), (city, month)


@pytest.mark.parametrize(
    ("typed", "marks"),
    [
        (("21 45", "4 hours 30 min ahead"), 3),
        (("", "4 hours 30 min ahead"), 3),
        (("", "4.5 hours"), 2),
        (("21 45", "4.5 hours behind"), 2),
        (("21 45", "5 hours ahead"), 1),
        (("12 50", ""), 1),
        (("02 15", "ahead"), 0),
    ],
)
def test_the_source_numbers_reproduce_its_marks(typed, marks):
    # 08 20 + 13 h 25 min; 02 15 the next day
    params = {"clock": (21 * 60 + 45, 12 * 60 + 50), "difference": 270}
    chain = build_verifier_chain(time_zone_difference.verifier_spec, params)
    rating = chain.rate(SolutionAttempt(steps=[SubmittedStep(t) for t in typed]))
    assert rating.marks_awarded == marks


def test_the_answers_grade_reveals_earn_the_marks_typed_back():
    blank = [{"value": ""}] * 2
    for seed in range(1, 21):
        first, last = grade(time_zone_difference.id, seed, blank, reveal=True)["steps"]
        assert (first["value_read"], last["value_read"]) == (False, False)
        for clock in first["expected_value"].split(" or "):
            typed = [{"value": clock}, {"value": "none"}]
            assert grade(time_zone_difference.id, seed, typed)["marks_awarded"] == 1
        typed = [{"value": "none"}, {"value": last["expected_value"]}]
        assert grade(time_zone_difference.id, seed, typed)["marks_awarded"] == 3


def test_the_memo_ticks_add_up_to_the_marks():
    for detail in ("full", "short"):
        assert sum(line_ticks(ln)[0] for ln in _card(1, detail).worked_steps) == 3


def test_both_directions_and_both_sides_of_midnight_are_drawn():
    params = [_inst(seed).params for seed in _SEEDS]
    assert {p["difference"] > 0 for p in params} == {True, False}
    assert {p["leaves"] + p["flight"] >= 1440 for p in params} == {True, False}


@pytest.mark.parametrize(
    "change",
    [
        {"leaves": 600, "lands": 1500, "flight": 900},  # no difference
        {"leaves": 100, "lands": 700, "flight": 400},  # lands the same day
        {"leaves": 600, "lands": 1500, "flight": 890},  # 10 minutes
        {"leaves": 100, "lands": 1500, "flight": 500},  # 15 hours
        {"flight": 60},
        {"leaves": 601},
        {"leaves": 8.5},
        {"start": "Dubai", "end": "Dubai"},
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    assert time_zone_difference_in_scope(_bad(**change))


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert time_zone_difference_in_scope(_inst(seed)) == [], seed


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[time_zone_difference.id].template is template_time_zone_difference
