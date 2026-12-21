"""
``space_timescale_match`` (0625 2026 May/June P42 11(a)): match events to times.

The generator's answers are never trusted: each time is worked out again from the
physics of the event the card prints (a light-time from distance and speed, the
others from the rotation and orbits), every row is marked by the engine, and the
F1 predicate is exercised both ways. Numbers only: the words are ours.
"""

import re

import pytest

from content.problems.space_timescale_match import space_timescale_match
from content.scope.space_timescale_match import space_timescale_match_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)
_HOUR = 3600
_DAY = 24 * _HOUR


def _seconds(time: str) -> float:
    n, unit = time.split(" ")
    return (
        float(n)
        * {"hours": _HOUR, "days": _DAY, "month": 30 * _DAY, "minutes": 60}[unit]
    )


def _takes(event_words: str) -> float:
    """How long the printed event takes, in seconds, from the physics."""
    if event_words.startswith("light"):
        return 1.5e11 / 3.0e8  # the Sun–Earth distance at the speed of light
    if "spin" in event_words:
        return _DAY
    if "Moon" in event_words:
        return 27.3 * _DAY  # sidereal month
    return 365.25 * _DAY


def _eng():
    return Engine(
        registry=InMemoryRegistry({space_timescale_match.id: space_timescale_match})
    )


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[space_timescale_match.id].template(params)


def _solve(card):
    """Each row's time: the printed option nearest (by ratio) to the physics."""
    html = card.response.question_html("11(a)")
    picks = []
    for row in re.findall(r'class="tap-row".*?</div></div>', html):
        words = re.search(r"The time for (.*?) is about", row).group(1)
        options = re.findall(r'class="tap-opt"[^>]*>([^<]*)</button>', row)
        t = _takes(words)
        picks.append(min(options, key=lambda o: abs(_seconds(o) / t - 1)))
    return picks


def _marks(inst, picks):
    attempt = SolutionAttempt(steps=[SubmittedStep(value=picks)])
    return inst.verifier.rate(attempt).marks_awarded


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(space_timescale_match.id, seed=seed)
        picks = _solve(_card(inst.params))
        assert len(picks) == 3, seed
        assert _marks(inst, picks) == 2, seed


def test_one_or_two_right_earn_one_mark():
    inst = _eng().instantiate(space_timescale_match.id, seed=5)
    right = _solve(_card(inst.params))
    options = inst.params["blanks"][0]["options"]
    wrong = [next(o for o in options if o != r) for r in right]
    assert _marks(inst, [right[0], wrong[1], wrong[2]]) == 1
    assert _marks(inst, [right[0], right[1], wrong[2]]) == 1
    assert _marks(inst, wrong) == 0


def test_the_given_pair_is_printed_and_not_asked():
    for seed in range(20):
        inst = _eng().instantiate(space_timescale_match.id, seed=seed)
        card = _card(inst.params)
        assert "One is done for you" in card.instruction
        assert len(card.response.rows) == 3


def test_the_source_shape_reproduces_its_marks():
    # 0625 2026 May/June P42 Q11(a): four events, one given, B2 / B1 for 1 or 2
    params = {
        "given": "orbit",
        "rows": ["spin", "light", "moon"],
        "blanks": [
            {
                "options": ["8.3 minutes", "24 hours", "1 month", "365 days"],
                "accepted": [a],
            }
            for a in ["24 hours", "8.3 minutes", "1 month"]
        ],
    }
    inst = _eng().instantiate(space_timescale_match.id, params=params)
    assert space_timescale_match_in_scope(inst) == []
    assert _marks(inst, ["24 hours", "8.3 minutes", "1 month"]) == 2
    assert _marks(inst, ["24 hours", "1 month", "8.3 minutes"]) == 1


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(space_timescale_match.id, seed=seed)
        assert space_timescale_match_in_scope(inst) == [], seed


def _broken(change):
    params = _eng().instantiate(space_timescale_match.id, seed=1).params
    params = {**params, "blanks": [dict(b) for b in params["blanks"]]}
    change(params)
    return _eng().instantiate(space_timescale_match.id, params=params)


@pytest.mark.parametrize(
    "change, complaint",
    [
        (lambda p: p.update(rows=[p["given"], *p["rows"][1:]]), "once each"),
        (
            lambda p: p["blanks"][0].update(
                accepted=[
                    next(
                        o
                        for o in p["blanks"][0]["options"]
                        if o not in p["blanks"][0]["accepted"]
                    )
                ]
            ),
            "accepts",
        ),
        (
            lambda p: p["blanks"][0].update(
                options=list(reversed(p["blanks"][0]["options"]))
            ),
            "different order",
        ),
    ],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, complaint):
    found = space_timescale_match_in_scope(_broken(change))
    assert any(complaint in f for f in found), found


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.physics_recall import template_space_timescale_match

    assert PROBLEMS[space_timescale_match.id].template is template_space_timescale_match
