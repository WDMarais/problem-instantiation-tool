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

# finish.py: a change under one of these can break a model's catalogue entry, an op's
# MEANINGS line or the items cut from a model, which these tests check whole (run 8:
# a private `_model` helper and missing MEANINGS lines got past --quick to the full run)
MODEL_PREFIXES = (
    "content/problems/",
    "content/steps/",
    "content/graph/",
    "content/model_catalogue.py",
    "content/op_catalogue.py",
    "problem_instantiation_tool/model.py",
    "placement/",
    "srs/",
)
MODEL_TESTS = (
    "tests/test_api_models.py",
    "tests/test_api_ops.py",
    "tests/test_api_check.py",
    "tests/test_srs_items.py",
    "tests/test_next_lines.py",
    "tests/test_graph_skills.py",
    "tests/test_scaffolds.py",
    "tests/test_placement_search.py",
    "tests/test_placement_estimate.py",
    "tests/test_placement_page.py",
    "tests/test_expand_coefficients.py",
    "tests/test_nonlinear_simultaneous_words_model.py",
)

# finish.py's ignored-files warning: ignored on purpose and expected beside code
SKIP_IGNORED_PREFIXES = ("var/", ".venv/", "node_modules/", "deploy/box.env")
SKIP_IGNORED_PARTS = frozenset({"__pycache__", ".pytest_cache", ".ruff_cache"})
SKIP_IGNORED_SUFFIXES = (".pyc", ".pyo")
SKIP_IGNORED_CONTAINS = (".egg-info/",)
