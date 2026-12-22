"""In-scope predicate (F1) for ``content.problems.nuclear_compare_explain``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.nuclear_compare_explain import (
    RIVALS,
    nuclear_compare_explain,
)
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# the words each point must use, written out again here rather than read from
# the generator: reliability and scale for; waste, accident, renewability against
_ADVANTAGES = (("reliable", "day and night"), ("large output", "small area"))
_DISADVANTAGES = (
    ("radioactive waste",),
    ("accident", "radioactive"),
    ("not renewable", "run out"),
)


def _texts(group: dict) -> list[str]:
    return [p if isinstance(p, str) else p.get("text", "") for p in group["points"]]


def _check(label, texts, wanted) -> list[str]:
    if len(texts) != len(wanted):
        return [f"{len(wanted)} {label}s, got {len(texts)}"]
    out = []
    for n, (text, words) in enumerate(zip(texts, wanted), 1):
        if not text.startswith(f"{label.capitalize()}:"):
            out.append(f"{label} {n} isn't labelled as one: {text!r}")
        missing = [w for w in words if w not in text.lower()]
        if missing:
            out.append(f"{label} {n} doesn't say {missing}: {text!r}")
    return out


@in_scope_of(nuclear_compare_explain)
def nuclear_compare_explain_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: nuclear fuel against another resource for generating
    electricity; the tutee gives one advantage and one disadvantage. In scope
    when the rival is a known one and the memo offers two groups, advantages then
    disadvantages, each earning one mark for any one of its points, the
    reliability point naming what the rival needs."""
    key = instance.params.get("rival")
    if key not in RIVALS:
        return [f"no such resource: {key!r}"]
    groups = instance.params.get("points") or []
    if len(groups) != 2 or any(g.get("cap") != 1 for g in groups):
        return [f"two groups of one mark each, got {groups}"]
    pros, cons = (_texts(g) for g in groups)
    problems = _check("advantage", pros, _ADVANTAGES)
    problems += _check("disadvantage", cons, _DISADVANTAGES)
    rival, need, _ = RIVALS[key]
    if pros and f"{rival} need {need}" not in pros[0]:
        problems.append(f"the reliability point doesn't say {rival} need {need}")
    return problems
