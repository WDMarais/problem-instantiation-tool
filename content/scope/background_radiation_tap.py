"""In-scope predicate (F1) for ``content.problems.background_radiation_tap``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.background_radiation_tap import (
    SENTENCES,
    background_radiation_tap,
)
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# the radiation always present, and what a detector counts with no source
# nearby, is background radiation; written again here
_NAME = "background"


@in_scope_of(background_radiation_tap)
def background_radiation_tap_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a sentence with one gap and four words. The tutee picks the
    radiation's name. In scope when the sentence is a known one and the gap
    offers four distinct words, accepting only 'background'."""
    if instance.params.get("sentence") not in SENTENCES:
        return [f"no such sentence: {instance.params.get('sentence')!r}"]
    blanks = instance.params.get("blanks") or []
    if len(blanks) != 1:
        return [f"one gap, got {len(blanks)}"]
    blank = blanks[0]
    problems = []
    if blank.get("multi"):
        problems.append("the gap takes one word")
    if len(blank["options"]) != 4 or len(set(blank["options"])) != 4:
        problems.append(f"four distinct words, got {blank['options']}")
    if list(blank["accepted"]) != [_NAME]:
        problems.append(f"accepts {blank['accepted']}, the name is {_NAME!r}")
    return problems
