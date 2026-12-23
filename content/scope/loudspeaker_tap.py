"""In-scope predicate (F1) for ``content.problems.loudspeaker_tap``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.loudspeaker_tap import loudspeaker_tap
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# the chain, written again here: the coil carries the alternating current, the
# permanent magnet's field is what it pushes against, and the air carries sound
_CHAIN = ("current", "magnet", "air")


@in_scope_of(loudspeaker_tap)
def loudspeaker_tap_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: three sentences on a loudspeaker, a gap each with four words.
    In scope when each gap offers four distinct words, its link of the chain
    among them, and accepts only that link."""
    blanks = instance.params.get("blanks") or []
    if len(blanks) != len(_CHAIN):
        return [f"{len(_CHAIN)} gaps, got {len(blanks)}"]
    problems = []
    for n, (blank, word) in enumerate(zip(blanks, _CHAIN), 1):
        options = blank["options"]
        if len(options) != 4 or len(set(options)) != 4 or word not in options:
            problems.append(f"gap {n} offers {options}")
        if blank.get("multi"):
            problems.append(f"gap {n} takes one word")
        if list(blank["accepted"]) != [word]:
            problems.append(f"gap {n} accepts {blank['accepted']}, wants {word!r}")
    return problems
