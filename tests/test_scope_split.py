"""
The predicates split by family (``content/scope/``) are the ones in
``content/scope_predicates.py``, moved: the same registry, the same code, and each
name in the code bound to the same thing. Holds while both exist.
"""

from __future__ import annotations

import ast
import importlib
import inspect
import pkgutil
from collections import Counter
from pathlib import Path

import pytest

import content.scope as scope
from content import scope_predicates as old

FAMILIES = [
    importlib.import_module(f"content.scope.{m.name}")
    for m in pkgutil.iter_modules(scope.__path__)
]


def _statements(module) -> Counter:
    """Every top-level statement but imports and the docstring, as ast dumps."""
    tree = ast.parse(Path(module.__file__).read_text())
    return Counter(
        ast.dump(n)
        for n in tree.body
        if not isinstance(n, (ast.Import, ast.ImportFrom))
        and not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))
    )


def _ours(obj) -> bool:
    mod = getattr(obj, "__module__", "") or ""
    return (
        mod == old.__name__ or mod.startswith("content.scope.") or mod == scope.__name__
    )


def test_the_registry_is_the_same():
    assert scope.PREDICATES.keys() == old.PREDICATES.keys()
    for pid, fn in old.PREDICATES.items():
        new = scope.PREDICATES[pid]
        assert new.__name__ == fn.__name__, pid
        assert ast.dump(ast.parse(inspect.getsource(new))) == ast.dump(
            ast.parse(inspect.getsource(fn))
        ), pid
        assert scope.PROBLEMS[pid] is old.PROBLEMS[pid], pid


def test_every_statement_moved_once_and_none_was_added():
    moved = sum((_statements(m) for m in [scope, *FAMILIES]), Counter())
    assert moved == _statements(old)


def _defined(module) -> set[str]:
    out = set()
    for n in ast.parse(Path(module.__file__).read_text()).body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            out.add(n.name)
        elif isinstance(n, ast.Assign):
            out |= {t.id for t in n.targets if isinstance(t, ast.Name)}
        elif isinstance(n, ast.AnnAssign):
            out.add(n.target.id)
    return out


OLD_DEFINED = _defined(old)


@pytest.mark.parametrize("module", [scope, *FAMILIES], ids=lambda m: m.__name__)
def test_each_imported_name_is_bound_to_what_it_was(module):
    """A name the module imports means what it meant in the old file: the same
    object, or (for one of ours, now in another module) the function or class of
    the same name and code. Names it defines are the statements moved above."""
    own = _defined(module)
    assert own <= OLD_DEFINED
    for name, now in vars(module).items():
        if (
            name.startswith("__")
            or name in own
            or inspect.ismodule(now)
            and (now.__name__.startswith("content.scope"))
        ):
            continue
        assert hasattr(old, name), name
        before = getattr(old, name)
        if name in OLD_DEFINED and not (
            inspect.isfunction(now) or inspect.isclass(now)
        ):
            assert now == before, name  # a shared bound, moved
        elif name in OLD_DEFINED:
            assert now.__name__ == before.__name__, name
            assert inspect.getsource(now) == inspect.getsource(before), name
        else:
            assert now is before, name
