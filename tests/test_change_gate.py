"""The change gate (worksheets/change_gate.py): which served papers a diff reaches.

The trace test is the soundness check: every repo file a real page build runs
must be inside what the gate's map says that paper reaches. A dispatch the import
graph can't see (a registry lookup, a lazy import) fails there, before the gate
can leave a reachable paper out of a deploy check."""

from __future__ import annotations

import difflib
import sys
from pathlib import Path

import pytest

from worksheets import change_gate as g

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def m() -> g.Map:
    return g.build_map()


def _change(path: str, old: str | None, new: str | None) -> g.Change:
    a = (old or "").splitlines()
    b = (new or "").splitlines()
    olds, news = set(), set()
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b).get_opcodes():
        if tag != "equal":
            olds |= set(range(i1 + 1, i2 + 1)) if i2 > i1 else {i1, i1 + 1}
            news |= set(range(j1 + 1, j2 + 1)) if j2 > j1 else {j1, j1 + 1}
    return g.Change(path, olds if old else set(), news if new else set(), old, new)


def _edit(path: str, old: str, new: str, after: str = "") -> g.Change:
    """Replace the first ``old`` that comes after ``after`` in the file."""
    text = (ROOT / path).read_text()
    at = text.index(old, text.index(after))
    return _change(path, text, text[:at] + new + text[at + len(old) :])


def _select(m, *cs) -> g.Selection:
    return g.select(cs, m)


# ── paper.py: specs and paper-keyed tables ────────────────────────────────────


def test_a_slot_changed_in_one_spec_reaches_that_paper_only(m):
    c = _edit(
        g.PAPER_PY,
        '"quadratic — collect to standard form, then the formula",',
        '"quadratic — collected, then the formula",',
        after="_NOV2025_P1 = PaperSpec(",
    )
    sel = _select(m, c)
    assert not sel.everything
    assert sel.papers == {"2025_nov_p1"}


def test_a_comment_inside_a_spec_reaches_nothing(m):
    c = _edit(
        g.PAPER_PY,
        "# Question 1 — equations. 1.1.1 is",
        "# Question 1 — equations (reworded). 1.1.1 is",
    )
    sel = _select(m, c)
    assert not sel.everything and sel.papers == set()


def test_a_papers_entry_reaches_its_paper(m):
    c = _edit(g.PAPER_PY, '"2024_nov_p2": _NOV2024_P2,', '"2024_nov_p2": _NOV2023_P2,')
    sel = _select(m, c)
    assert not sel.everything and sel.papers == {"2024_nov_p2"}


def test_code_in_paper_py_is_everything(m):
    c = _edit(
        g.PAPER_PY,
        "engine = Engine(registry=InMemoryRegistry(REGISTRY))",
        "engine = Engine(registry=InMemoryRegistry(dict(REGISTRY)))",
    )
    assert _select(m, c).everything


# ── predicates: content/scope/ ────────────────────────────────────────────────


def _a_predicate(m) -> tuple[str, str, str]:
    """(a predicate's module path, its def line, its problem), for a predicate
    some papers use but not all."""
    from content.scope_predicates import PREDICATES

    for pid, fn in PREDICATES.items():
        users = m.papers_using({pid})
        if users and users != set(m.papers):
            path = fn.__module__.replace(".", "/") + ".py"
            return path, f"def {fn.__name__}(", pid
    raise AssertionError("no predicate used by some papers but not all")


def test_a_predicate_is_a_root_of_its_family(m):
    from content.scope_predicates import PREDICATES

    for pid in m.roots:
        if pid in PREDICATES:
            assert PREDICATES[pid].__module__ in m.roots[pid]


def test_a_predicate_body_reaches_the_papers_using_its_module(m):
    from content.scope_predicates import PREDICATES

    path, head, pid = _a_predicate(m)
    text = (ROOT / path).read_text()
    start = text.index(head)
    body = text.index("\n", start) + 1  # the line after the def: inside the body
    new = text[:body] + "    _ = None  # an edit\n" + text[body:]
    sel = _select(m, _change(path, text, new))
    module = path[:-3].replace("/", ".")
    same = {q for q, fn in PREDICATES.items() if fn.__module__ == module}
    assert not sel.everything
    assert m.papers_using({pid}) <= sel.papers == m.papers_using(same)


def test_a_shared_predicate_helper_reaches_the_families_importing_it(m):
    c = _edit("content/scope/_shared.py", "def _integer_roots(", "def _integer_roots( ")
    sel = _select(m, c)
    assert not sel.everything
    assert sel.papers == m.papers_reaching("content.scope._shared")
    assert sel.papers and sel.papers != set(m.papers)  # its families, not all


@pytest.mark.parametrize(
    "path", ["content/scope_predicates.py", "content/scope/__init__.py"]
)
def test_the_predicate_registry_is_everything(m, path):
    c = _edit(
        path,
        "from __future__ import annotations\n",
        "from __future__ import annotations\n\n",
    )
    assert _select(m, c).everything


# ── modules, files ────────────────────────────────────────────────────────────


def test_shared_code_is_everything(m):
    assert "demo.app" in m.infra
    c = _edit("demo/app.py", "def paper_page(", "def paper_page(  ")
    assert _select(m, c).everything


def test_a_family_module_reaches_its_papers_not_all(m):
    c = _edit("content/problems/quadratic_formula.py", "\n", "\n\n")
    sel = _select(m, c)
    assert not sel.everything
    assert "2025_nov_p1" in sel.papers
    assert sel.papers != set(m.papers)


def test_a_family_module_names_its_problems(m):
    c = _edit("content/problems/quadratic_formula.py", "\n", "\n\n")
    assert _select(m, c).problems == {"quadratic_formula"}


def test_a_template_change_names_the_problems_running_it(m):
    c = _edit(
        "worksheets/templates/algebra.py",
        'detail: str = "full"',
        'detail: str = "brief"',
        after="@registers(monic_factorise_problem)",
    )
    sel = _select(m, c)
    assert not sel.everything
    assert sel.problems == {"monic_factorise"}


def test_files_no_page_runs_name_no_problems(m):
    sel = _select(m, _change("tests/test_x.py", None, "x = 1\n"))
    assert sel.problems == set()


def test_the_lattice_runs_for_the_problems_a_diff_reaches(m):
    c = _edit("content/problems/quadratic_formula.py", "\n", "\n\n")
    assert g.lattice_problems([c], m) == {"quadratic_formula"}
    assert g.lattice_problems([_change("README.md", "a\n", "b\n")], m) == set()


@pytest.mark.parametrize(
    "path",
    ["tests/test_scope.py", "tests/conftest.py", "problem_instantiation_tool/scope.py"],
)
def test_the_lattice_s_own_code_runs_it_all(m, path):
    assert g.lattice_problems([_edit(path, "\n", "\n\n")], m) is None


def test_shared_code_runs_the_whole_lattice(m):
    c = _edit("demo/app.py", "def paper_page(", "def paper_page(  ")
    assert g.lattice_problems([c], m) is None


def test_files_no_page_runs_reach_nothing(m):
    sel = _select(
        m,
        _change("tests/test_x.py", None, "x = 1\n"),
        _change("README.md", "a\n", "b\n"),
        _change("demo/static/theme.css", "a{}\n", "b{}\n"),
        _change(".gitignore", "*.html\n", "*.html\n!deploy/errors/*.html\n"),
        _change(".githooks/pre-commit", "a\n", "b\n"),
    )
    assert not sel.everything and sel.papers == set()


def test_unplaceable_files_are_everything(m):
    for c in (
        _change("pyproject.toml", "a\n", "b\n"),
        _change("uv.lock", "a\n", "b\n"),
        _change("demo/static/theme.css", "a{}\n", None),  # deleted: a link breaks
        _change("content/problems/tables.json", "{}\n", "[]\n"),  # data
    ):
        assert _select(m, c).everything, c.path


# ── soundness: the map covers what a real build runs ─────────────────────────


def ran_by(paper: str, seeds) -> set[tuple[str, int]]:
    """(file, first line) of every function a real build of the paper runs."""
    from demo.app import _build_paper, _paper_spec, paper_page
    from worksheets.pin_outputs import hash_paper

    ran: set[tuple[str, int]] = set()

    def prof(frame, event, arg):
        if event == "call":
            ran.add((frame.f_code.co_filename, frame.f_code.co_firstlineno))

    spec = _paper_spec(paper)
    for seed in seeds:
        sys.setprofile(prof)
        try:
            rendered = _build_paper(paper, spec, seed)
            paper_page(paper, spec, seed, rendered)
            hash_paper(rendered)
        finally:
            sys.setprofile(None)
    return ran


def outside_map(m: g.Map, paper: str, ran) -> list[str]:
    """What a build ran that the map leaves out: a module, or a top-level name
    in a template module that none of the paper's templates is said to run."""
    names = m.names(paper)
    deps = m.deps(paper)
    out = []
    for f, line in ran:
        p = Path(f)
        if not p.is_relative_to(ROOT) or ".venv" in p.parts:
            continue
        mod = g.module_of(p.relative_to(ROOT).as_posix())
        if mod not in deps:
            out.append(mod)
        elif mod in m.indexes:
            owner = m.indexes[mod].names_at(line)
            if owner is not None and owner and not owner & names.get(mod, set()):
                out.append(f"{mod}:{sorted(owner)}")
    return sorted(set(out))


@pytest.mark.parametrize("paper", sorted(__import__("worksheets.paper").paper.PAPERS))
def test_everything_a_build_runs_is_in_its_papers_map(m, paper):
    missing = outside_map(m, paper, ran_by(paper, (1, 2)))
    assert not missing, f"{paper} ran what the gate's map leaves out: {missing}"
