"""
A day's route from the evidence ledger: FSRS state per skill, then the items that
cover today's due skills, then a few new ones, then done.

State is never stored: ``fold`` rebuilds it from the ledger, so persisting progress
later means persisting the list of ``Evidence``. Days are whole numbers from the
student's start; FSRS sees them as noons after a fixed epoch, with its minute-scale
learning steps and its random fuzz turned off, so the same ledger always gives the
same route.

A skill's evidence on one day is one FSRS review: Good if every record that day
passed, Again if any failed. Two items on one day that both use a skill are one
sitting, not two reviews.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Iterable

from fsrs import Card, Rating, Scheduler

from problem_instantiation_tool.evidence import Evidence
from route.items import BOOKKEEPING, item_skills, programme

EPOCH = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)  # day 0; only gaps matter
SCHEDULER = Scheduler(learning_steps=(), relearning_steps=(), enable_fuzzing=False)


def _at(day: int) -> datetime:
    return EPOCH + timedelta(days=day)


@dataclass(frozen=True)
class SkillState:
    """One skill's FSRS card after its reviews so far."""

    skill: str
    card: Card
    reviews: int
    lapses: int  # days it was failed
    last_day: int

    @property
    def due_day(self) -> int:
        return (self.card.due - EPOCH).days

    def recall(self, day: int) -> float:
        """FSRS's estimate that the student would get this skill right on ``day``."""
        return SCHEDULER.get_card_retrievability(self.card, _at(day))


def fold(ledger: Iterable[Evidence]) -> dict[str, SkillState]:
    """Every skill's state from its evidence, one review per skill per day."""
    by_day: dict[str, dict[int, bool]] = {}
    for e in ledger:
        days = by_day.setdefault(e.skill, {})
        days[e.day] = days.get(e.day, True) and e.outcome == "pass"
    out = {}
    for skill, days in by_day.items():
        card, lapses = Card(card_id=1, due=_at(min(days))), 0
        for day in sorted(days):
            passed = days[day]
            card, _ = SCHEDULER.review_card(
                card, Rating.Good if passed else Rating.Again, _at(day)
            )
            lapses += not passed
        out[skill] = SkillState(skill, card, len(days), lapses, max(days))
    return out


@dataclass(frozen=True)
class DayConfig:
    """How big a day may be: at most ``max_items`` items, of which at most
    ``new_items`` bring in skills not yet seen (new items only fill what reviews
    leave free)."""

    max_items: int = 6
    new_items: int = 2


@dataclass(frozen=True)
class Route:
    """One day's work. ``due`` is the due skills, least likely recalled first;
    ``reviews`` and ``new`` are item keys; ``uncovered`` is the due skills that did
    not fit today (said, not dropped)."""

    day: int
    due: tuple[str, ...]
    reviews: tuple[str, ...]
    new: tuple[str, ...]
    uncovered: tuple[str, ...]

    @property
    def items(self) -> tuple[str, ...]:
        return self.reviews + self.new


def plan_day(
    ledger: Iterable[Evidence], day: int, config: DayConfig = DayConfig()
) -> Route:
    """The route for ``day`` from the evidence before it."""
    states = fold(e for e in ledger if e.day < day)
    due = sorted(
        (s for s in states.values() if s.due_day <= day and s.skill not in BOOKKEEPING),
        key=lambda s: (s.recall(day), s.skill),
    )
    seen = set(states)
    # an item can review only skills already met: one with an unseen skill is new
    known = [it.key for it in programme() if set(item_skills(it.key)) <= seen]

    remaining = [s.skill for s in due]
    reviews: list[str] = []
    stuck: list[str] = []
    while remaining and len(reviews) < config.max_items:
        # the most urgent skill left picks the item: of those that exercise it, the
        # one covering most of what is left, then the smallest, then programme order
        urgent = remaining[0]
        options = [k for k in known if urgent in item_skills(k) and k not in reviews]
        if not options:  # only items with skills not yet met exercise it
            stuck.append(remaining.pop(0))
            continue
        best = max(
            options,
            key=lambda k: (
                sum(s in item_skills(k) for s in remaining),
                -len(item_skills(k)),
                -known.index(k),
            ),
        )
        reviews.append(best)
        remaining = [s for s in remaining if s not in item_skills(best)]

    new: list[str] = []
    met = seen | {s for k in reviews for s in item_skills(k)}
    budget = min(config.new_items, config.max_items - len(reviews))
    for it in programme():
        if len(new) >= budget:
            break
        fresh = set(item_skills(it.key)) - met - BOOKKEEPING
        if fresh and it.key not in reviews:
            new.append(it.key)
            met |= set(item_skills(it.key))

    return Route(
        day=day,
        due=tuple(s.skill for s in due),
        reviews=tuple(reviews),
        new=tuple(new),
        uncovered=tuple(stuck + remaining),
    )
