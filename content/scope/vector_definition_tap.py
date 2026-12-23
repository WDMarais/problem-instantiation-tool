"""In-scope predicate (F1) for ``content.problems.vector_definition_tap``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.vector_definition_tap import SENTENCES, vector_definition_tap
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# what a vector has and a scalar lacks, written again here: its direction
_DIRECTION = "direction"


@in_scope_of(vector_definition_tap)
def vector_definition_tap_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a sentence on vectors or scalars with one gap and four words.
    The tutee picks the missing word. In scope when the sentence is a known one
    and the gap offers four distinct words, accepting only 'direction', in either
    sentence the one word that is right."""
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
    if list(blank["accepted"]) != [_DIRECTION]:
        problems.append(f"accepts {blank['accepted']}, the word is {_DIRECTION!r}")
    return problems
