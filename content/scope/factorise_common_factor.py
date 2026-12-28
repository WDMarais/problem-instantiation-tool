"""In-scope predicate (F1) for ``content.problems.factorise_common_factor``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.factorise_common_factor import factorise_common_factor
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(factorise_common_factor)
def factorise_common_factor_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ax + b. The tutee takes out the highest common factor. In scope when
    that factor is 2 to 9 and what it leaves is px + q with p from 1 to 6 and q nonzero,
    at most 9 in size — checked independently of the generator."""
    a, b = instance.params["a"], instance.params["b"]
    if not all(isinstance(v, int) for v in (a, b)) or a < 1 or b == 0:
        return [f"{a!r}x + {b!r} is not two terms with whole numbers"]
    factor = max(n for n in range(1, a + 1) if a % n == 0 and b % n == 0)
    reasons = []
    if not 2 <= factor <= 9:
        reasons.append(f"highest common factor {factor} is outside 2 to 9")
    if a // factor > 6 or abs(b) // factor > 9:
        reasons.append(f"{a}x + {b} leaves a bracket past 6x and 9")
    return reasons
