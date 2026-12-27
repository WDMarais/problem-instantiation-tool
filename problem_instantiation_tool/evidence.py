"""
Evidence: what one attempt at a problem says about each skill it exercised.

A skill is a qualified op, ``"hyperbola.solve_zero"``: the op catalogue (the kind of
object) and the op. The op name alone is not enough, since catalogues reuse names
for different maths (``solve_zero`` on a hyperbola and on a parabola). Which skill
each op of a problem is, is the caller's mapping (``srs.items`` derives it).

Two sources:

- ``from_check``: ``model.check``'s verdicts on typed answers, one record per move
  result. ``correct`` and ``follow_through`` pass (a move done right from the
  student's own earlier value is a move done right; the earlier move carries the
  fail), ``wrong`` fails, and ``missing`` gives no record: a box left blank says
  nothing about the skill. An answer typed into a scaffold (its form printed, the
  numbers left out) is tagged ``scaffolded``: a pass there is weaker evidence than
  one without, as the form was given.
- ``from_self_mark``: a student's own mark for a sub-question against the memo.
  The page marks per sub-question, not per memo line, so the mark is spread over
  every move of the ask: full marks pass them all, anything less fails them all.
  Coarse, and tagged ``source="self"`` so it can be told apart.

Pure data: no storage, no clock. ``day`` is whatever day count the caller keeps.
See docs/ops-srs/design.md.
"""

from __future__ import annotations

from dataclasses import dataclass

from problem_instantiation_tool.exceptions import ProblemEngineError
from problem_instantiation_tool.model import ProblemModel, Verdict


class UnknownSkillError(ProblemEngineError):
    """A move names an op the caller's op → skill mapping does not cover, so its
    evidence would belong to no skill."""


class SelfMarkError(ProblemEngineError):
    """A self-mark is out of range: below 0, above the sub-question's marks, or
    out of no marks at all."""


@dataclass(frozen=True)
class Evidence:
    """One skill's outcome on one move of one attempt. ``status`` is the verdict it
    came from (``correct``, ``follow_through``, ``wrong``) or, for a self-mark,
    ``self_full`` / ``self_short``. ``scaffolded`` is whether the answer's form was
    printed for the student, which makes a pass weaker evidence."""

    skill: str
    problem_id: str
    ask: str
    seed: int
    day: int
    outcome: str  # "pass" | "fail"
    source: str  # "check" | "self"
    status: str
    scaffolded: bool = False


_OUTCOME = {"correct": "pass", "follow_through": "pass", "wrong": "fail"}


def _skill(op: str, skills: dict[str, str], problem_id: str) -> str:
    if op not in skills:
        raise UnknownSkillError(f"{problem_id}: op {op!r} maps to no skill")
    return skills[op]


def from_check(
    verdicts: list[Verdict],
    skills: dict[str, str],
    *,
    problem_id: str,
    seed: int,
    day: int,
    scaffolded: bool = False,
) -> list[Evidence]:
    """One record per verdict that says something: every verdict but ``missing``,
    in the verdicts' order. ``scaffolded`` is how the answers were typed, and goes on
    every record."""
    return [
        Evidence(
            skill=_skill(v.op, skills, problem_id),
            problem_id=problem_id,
            ask=v.ask,
            seed=seed,
            day=day,
            outcome=_OUTCOME[v.status],
            source="check",
            status=v.status,
            scaffolded=scaffolded,
        )
        for v in verdicts
        if v.status != "missing"
    ]


def from_self_mark(
    model: ProblemModel,
    ask: str,
    got: int,
    out_of: int,
    skills: dict[str, str],
    *,
    seed: int,
    day: int,
) -> list[Evidence]:
    """One record per move of the ask: all pass on full marks, all fail otherwise.
    A move that yields several results is still one move, so one record."""
    if out_of <= 0 or not 0 <= got <= out_of:
        raise SelfMarkError(f"{model.problem_id} {ask}: {got} out of {out_of}")
    full = got == out_of
    return [
        Evidence(
            skill=_skill(m.op, skills, model.problem_id),
            problem_id=model.problem_id,
            ask=ask,
            seed=seed,
            day=day,
            outcome="pass" if full else "fail",
            source="self",
            status="self_full" if full else "self_short",
        )
        for m in model.ask(ask).moves
    ]
