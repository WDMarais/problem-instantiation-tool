"""
``model.check`` is fed only values a reader built, never outside text.

``check`` re-runs every move's op on the student's own values (follow-through), and
an op that calls ``simplify``, ``expand`` or ``sympify`` on an input turns a string
into an expression by evaluating it: SymPy's string parsing runs Python. So text
from outside must reach ``check`` as what a reader built from it: the API's
``worksheets.grading.read_value`` (a whitelist walk over ``ast``, under ``LIMITS``),
or the entry page's own number and point patterns (``worksheets.entry``).

What these pin, for ``POST /api/check`` (``worksheets.model_check``) and the rest:

- the hazard itself: raw text handed to ``check`` is evaluated by an op;
- the reader hands back SymPy objects, never text;
- which modules call ``check`` at all, each with the reader it uses; a new caller
  fails here until it is added deliberately, with its reader named;
- no module on the API's path calls anything that evaluates text.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
import sympy

from problem_instantiation_tool.model import Ask, Move, ProblemModel, check
from worksheets.grading import read_value

ROOT = Path(__file__).parent.parent

# Every module that calls model.check, and what its submitted values are built by.
CHECK_CALLERS = {
    "worksheets/entry.py": "its own patterns: numbers, points and menu choices",
    "placement/next_lines.py": (
        "its callers': placement/page.py and placement/sequences_page.py, by "
        "worksheets.grading.read_value; "
        "placement/simulate.py, values the model drew"
    ),
    "srs/simulate.py": "simulated students: values the model drew, no outside text",
    "worksheets/model_check.py": (
        "worksheets.grading.read_value by the model value's shape, and "
        "worksheets.maths_reader (points, solutions, intervals) built on it"
    ),
}

# what turns text into an expression by running it: SymPy's parsers, by any name,
# and Python's own builtins (called bare: re.compile is not compile)
PARSERS = {"sympify", "parse_expr", "S"}
BUILTINS = {"eval", "exec", "compile", "__import__"}

# the modules outside text passes through on its way into the engine via the API
API_PATH = [
    "demo/api.py",
    "worksheets/grading.py",
    "worksheets/variants.py",
    "worksheets/model_check.py",
    "worksheets/maths_reader.py",
    "placement/page.py",
    "placement/sequences_page.py",
]


def _modules() -> list[Path]:
    dirs = [
        "demo",
        "worksheets",
        "srs",
        "placement",
        "content",
        "problem_instantiation_tool",
    ]
    return [p for d in dirs for p in (ROOT / d).rglob("*.py")]


def _calls_check(tree: ast.AST) -> bool:
    """Whether a module imports ``check`` from the model, or calls ``model.check``."""
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and "model" in node.module:
            if any(a.name == "check" for a in node.names):
                return True
        if (
            isinstance(node, ast.Attribute)
            and node.attr == "check"
            and isinstance(node.value, ast.Name)
            and node.value.id == "model"
        ):
            return True
    return False


def test_raw_text_handed_to_check_is_evaluated_by_an_op():
    """The hazard the door exists for: ``"2**3 + 0*x"`` is run, not compared."""
    eight = sympy.Integer(8)
    model = ProblemModel(
        "demo",
        {"n": eight},
        (
            Ask(
                "a",
                (
                    Move("copy", {"x": "n"}, {"a": eight}),
                    Move("next", {"x": "a"}, {"r": eight + 1}),
                ),
                ("r",),
            ),
        ),
    )
    ops = {"copy": lambda x: (x,), "next": lambda x: (sympy.simplify(x) + 1,)}
    verdicts = check(model, ops, {"a": "2**3 + 0*x"})
    assert verdicts[1].followed == 9  # the text became 8 by being evaluated


@pytest.mark.parametrize("typed", ["121", "9/7", "90 - 2y", "√60", "x = 2,5", 7, 2.5])
def test_the_reader_hands_back_sympy_never_text(typed):
    assert isinstance(read_value(typed), sympy.Basic)


def test_only_the_listed_modules_call_check():
    callers = {
        str(p.relative_to(ROOT))
        for p in _modules()
        if p.name != "model.py" and _calls_check(ast.parse(p.read_text()))
    }
    assert callers == set(CHECK_CALLERS), (
        "a new caller of model.check: feed it only what a reader built, and list "
        "it in CHECK_CALLERS with that reader"
    )


@pytest.mark.parametrize("module", API_PATH)
def test_nothing_on_the_api_path_evaluates_text(module):
    tree = ast.parse((ROOT / module).read_text())
    called = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            called |= {n.func.id} & (PARSERS | BUILTINS)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            called |= {n.func.attr} & PARSERS
    assert not called, f"{module} calls {sorted(called)}"
