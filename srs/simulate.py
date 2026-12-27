"""
A simulated student, and the routes a run of days gives them.

The student has a hidden chance of doing each skill's move right: it starts low,
rises with each day they practise the skill, and fades with the days since (more
slowly the more they have practised). Some skills are harder than others, by a
fixed per-skill amount.

They work an attempt the way a student does, move by move on their *own* values:
a move done right is the op re-run on what they wrote before (so a right move after
a wrong one is follow-through), a move done wrong is that value knocked off. The
result is a ``submitted`` dict, and ``check`` marks it, so the route sees exactly
the evidence real typed answers would give.

``uv run python -m srs.simulate [--days 7] [--student NAME]`` prints the run.
"""

from __future__ import annotations

import argparse
import math
import random
from dataclasses import dataclass, field
from typing import Any

import sympy

from problem_instantiation_tool.evidence import Evidence, from_check
from problem_instantiation_tool.exceptions import ProblemEngineError
from problem_instantiation_tool.model import check, givens_of, run_move, same
from srs.items import attempt_asks, draw, fresh_seed, item, qualify
from srs.schedule import DayConfig, Route, fold, plan_day


class CannotPerturbError(ProblemEngineError):
    """The simulator was asked to get wrong a value of a kind it has no wrong
    version of."""


_FLOOR, _START, _CEIL = 0.3, 0.45, 0.97


def _bump(v: Any) -> Any:
    if isinstance(v, bool):
        return not v
    if isinstance(v, str):
        return f"not {v}"
    if isinstance(v, (int, float, sympy.Expr)):
        return v + 1
    if isinstance(v, sympy.Interval):
        return sympy.Interval(v.start + 1, v.end + 1, v.left_open, v.right_open)
    if isinstance(v, sympy.Set):  # a union, a finite set: one more point in it
        more = sympy.Union(v, sympy.FiniteSet(sympy.Integer(10**6) + len(v.args)))
        if more != v:
            return more
        if isinstance(v, sympy.Union):  # it runs to ∞, past that point: move its ends
            return sympy.Union(*(_bump(a) for a in v.args))
    if isinstance(v, (tuple, list)) and v:
        return type(v)([_bump(v[0]), *v[1:]])
    if isinstance(v, frozenset) and v:
        first, *rest = sorted(v, key=str)
        return frozenset([_bump(first), *rest])
    if isinstance(v, dict) and v:
        k = next(iter(v))
        return {**v, k: _bump(v[k])}
    raise CannotPerturbError(f"no wrong version of {v!r}")


def wrong(value: Any, expected: Any) -> Any:
    """A value unlike both what the student's own working gives and the model's."""
    w = value
    for _ in range(8):
        w = _bump(w)
        if not (same(w, expected) or same(w, value)):
            return w
    raise CannotPerturbError(f"no wrong version of {value!r} found apart from both")


@dataclass
class Student:
    """A simulated student: ``practice`` holds, per skill, the days they did it."""

    name: str
    practice: dict[str, list[int]] = field(default_factory=dict)

    def chance(self, skill: str, day: int) -> float:
        days = self.practice.get(skill, [])
        n = len(days)
        hard = random.Random(f"{self.name}|{skill}").uniform(0, 0.2)
        learned = _START + (_CEIL - _START) * (1 - math.exp(-n / 2)) - hard
        if not days:
            return max(_FLOOR, learned)
        fade = math.exp(-(day - days[-1]) / (3 * (1 + n)))
        return _FLOOR + (max(_FLOOR, learned) - _FLOOR) * fade


_CANNOT_FOLLOW = (ValueError, TypeError, ZeroDivisionError)


def attempt(student: Student, key: str, seed: int, day: int) -> list[Evidence]:
    """The student works the item at ``seed``; ``check`` marks it."""
    it = item(key)
    model = draw(it.family, seed)
    ops, skills = it.family.ops, qualify(it.family.ops, it.problem_id)
    rng = random.Random(f"{student.name}|{key}|{seed}|{day}")
    env, submitted, practised = givens_of(model), {}, set()
    for a in attempt_asks(model, it.ask):
        for m in model.ask(a).moves:
            try:
                own = run_move(m, ops, env)
            except _CANNOT_FOLLOW:  # their earlier value makes the move meaningless
                own = dict(m.results)
            right = rng.random() < student.chance(skills[m.op], day)
            for name, expected in m.results.items():
                v = own[name] if right else wrong(own[name], expected)
                submitted[name] = env[name] = v
            practised.add(skills[m.op])
    for s in practised:
        days = student.practice.setdefault(s, [])
        if not days or days[-1] != day:
            days.append(day)
    return from_check(
        check(model, ops, submitted),
        skills,
        problem_id=it.problem_id,
        seed=seed,
        day=day,
    )


@dataclass(frozen=True)
class Day:
    route: Route
    seeds: tuple[int, ...]  # per item, in ``route.items`` order
    evidence: tuple[Evidence, ...]


def run(
    name: str = "sim-1", days: int = 7, config: DayConfig = DayConfig()
) -> list[Day]:
    """``days`` days of routes for a new simulated student."""
    student, ledger, out = Student(name), [], []
    for d in range(days):
        route = plan_day(ledger, d, config)
        seeds, ev = [], []
        for key in route.items:
            seed = fresh_seed(name, key, d)
            seeds.append(seed)
            ev += attempt(student, key, seed, d)
        ledger += ev
        out.append(Day(route, tuple(seeds), tuple(ev)))
    return out


def _tally(ev) -> str:
    n = {s: sum(e.status == s for e in ev) for s in ("correct", "follow_through")}
    bad = sum(e.outcome == "fail" for e in ev)
    ft = f" + {n['follow_through']} CA" if n["follow_through"] else ""
    return f"{n['correct']} right{ft}, {bad} wrong"


def report(run_days: list[Day]) -> str:
    """The run as Markdown: per day the due skills, the items with their seeds and
    how they went, and at the end every skill's state."""
    lines = []
    ledger: list[Evidence] = []
    for day in run_days:
        r = day.route
        lines.append(f"## Day {r.day}")
        lines.append("")
        due = ", ".join(r.due) or "none"
        lines.append(f"Due ({len(r.due)}): {due}")
        if r.uncovered:
            lines.append(
                f"Not today ({len(r.uncovered)} due, no room): "
                + ", ".join(r.uncovered)
            )
        lines.append("")
        lines.append("| item | kind | seed | result |")
        lines.append("|---|---|---|---|")
        for key, seed in zip(r.items, day.seeds):
            kind = "review" if key in r.reviews else "new"
            ev = [e for e in day.evidence if e.seed == seed and e.problem_id in key]
            lines.append(f"| {key} | {kind} | {seed} | {_tally(ev)} |")
        if not r.items:
            lines.append("| (nothing due, nothing new: done) | | | |")
        lines.append("")
        ledger += day.evidence
    last = run_days[-1].route.day + 1
    lines.append(f"## Skills after day {last - 1}")
    lines.append("")
    lines.append("| skill | days practised | days failed | next due | recall now |")
    lines.append("|---|---|---|---|---|")
    for s in sorted(fold(ledger).values(), key=lambda s: s.skill):
        lines.append(
            f"| {s.skill} | {s.reviews} | {s.lapses} | day {s.due_day} "
            f"| {s.recall(last):.2f} |"
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--student", default="sim-1")
    ap.add_argument("--max-items", type=int, default=DayConfig.max_items)
    ap.add_argument("--new-items", type=int, default=DayConfig.new_items)
    args = ap.parse_args()
    config = DayConfig(max_items=args.max_items, new_items=args.new_items)
    print(report(run(args.student, args.days, config)), end="")


if __name__ == "__main__":
    main()
