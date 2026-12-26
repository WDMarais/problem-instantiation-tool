"""Settings for the dev tools, in one place rather than inline where they're used.

Plain Python under tools/, so a change here reaches no served page by the change
gate (pyproject.toml would count as everything) and needs no parser.
"""

from __future__ import annotations

# finish.py: tests that always run in the targeted step, whatever the diff
ALWAYS_TESTS = (
    "tests/test_compound_characterization.py",
    "tests/test_audit_hand_marks.py",
)

# finish.py's ignored-files warning: ignored on purpose and expected beside code
SKIP_IGNORED_PREFIXES = ("var/", ".venv/", "node_modules/", "deploy/box.env")
SKIP_IGNORED_PARTS = frozenset({"__pycache__", ".pytest_cache", ".ruff_cache"})
SKIP_IGNORED_SUFFIXES = (".pyc", ".pyo")
SKIP_IGNORED_CONTAINS = (".egg-info/",)
