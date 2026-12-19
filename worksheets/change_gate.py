"""
Which served papers a change can reach: the deploy check's scope for a diff.

    uv run python -m worksheets.change_gate main          # since main, worktree too
    uv run python -m worksheets.change_gate A B           # commits A..B
    uv run python -m worksheets.change_gate main --why    # each file's reason

It prints the papers to sweep (``sweep_seeds paper sheet --pins --only ...``; the
sheets are seconds, so they always run) or ``everything``. It fails safe: a file it
can't place counts as everything, never as nothing.

How a file is placed, from the code rather than a hand list:

- **A paper's families.** Each slot names a problem; its roots are the template's
  module (``@registers``), the ``content/problems`` module that defines the
  problem and its ``sequence_fn``'s module. A family reaches the static import
  closure of its roots (every ``import`` in the file, function bodies included).
- **Shared code** (infra): the closure of the modules every page runs through
  (the route, ``build_paper``, the sweep and the pin hash), not entering family
  modules. A change here is everything.
- **Refined shared files**: in ``worksheets/paper.py`` a change only inside one
  paper's ``PaperSpec(...)`` or its ``PAPERS`` entry reaches that paper; in
  ``content/scope_predicates.py`` a change only inside one ``@in_scope_of``
  predicate reaches the papers that use its problems. Any other line of either
  file is everything.
- Not run by a page: ``tests/``, ``docs/``, ``tools/``, ``deploy/`` and top-level
  ``*.md`` files, unless the import graph says a page imports it. Nor is a
  ``demo/`` page or asset that still exists: a paper page only hashes an asset
  into its link, and the sweep checks neither (deleted, it counts as everything).
- Anything else (a data file, a stylesheet, ``pyproject.toml``, ``uv.lock``) is
  everything.

What it doesn't promise: a change that breaks every import (a syntax error) is
the test suite's to catch, not this. tests/test_change_gate.py traces real page
builds and checks every file they run is inside what this map says the paper
reaches, so a dispatch the import graph can't see fails there.
"""

from __future__ import annotations

import ast
import re
import subprocess
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# every served page runs through these (demo.app's route, the sweep, the pin hash)
ENTRY = (
    "demo.app",
    "worksheets.paper",
    "worksheets.generate",
    "worksheets.sweep_seeds",
    "worksheets.pin_outputs",
)
# a file under these, or a top-level *.md, runs in no page unless imported by one
NOT_RUN = ("tests/", "docs/", "tools/", "deploy/")
PAPER_PY = "worksheets/paper.py"
PREDICATES_PY = "content/scope_predicates.py"


class GateError(RuntimeError):
    """The gate could not read the diff or the code it needs."""


@dataclass
class Selection:
    """What a diff reaches. ``everything`` wins over ``papers``."""

    everything: bool = False
    papers: set[str] = field(default_factory=set)
    why: dict[str, str] = field(default_factory=dict)  # path → reason

    def add(self, path: str, papers: Iterable[str], reason: str) -> None:
        self.papers |= set(papers)
        self.why[path] = reason

    def all(self, path: str, reason: str) -> None:
        self.everything = True
        self.why[path] = f"everything: {reason}"


# ── the import graph ──────────────────────────────────────────────────────────


def module_of(path: str) -> str | None:
    """'content/steps/lines.py' → 'content.steps.lines'; None for a non-module."""
    if not path.endswith(".py"):
        return None
    parts = path[:-3].split("/")
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def _repo_modules() -> dict[str, Path]:
    out = {}
    for p in ROOT.rglob("*.py"):
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith((".venv/", "var/")) or "/." in "/" + rel:
            continue
        name = module_of(rel)
        if name:
            out[name] = p
    return out


def _parents(name: str) -> list[str]:
    parts = name.split(".")
    return [".".join(parts[:i]) for i in range(1, len(parts))]


def import_graph(modules: dict[str, Path]) -> dict[str, set[str]]:
    """module → the repo modules it imports anywhere in the file (packages'
    __init__ included, since importing a.b runs a/__init__.py)."""
    graph: dict[str, set[str]] = {}
    for name, path in modules.items():
        is_pkg = path.name == "__init__.py"
        deps: set[str] = set()
        for node in ast.walk(ast.parse(path.read_text(), str(path))):
            targets: list[str] = []
            if isinstance(node, ast.Import):
                targets = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level:
                    pkg = name if is_pkg else name.rpartition(".")[0]
                    for _ in range(node.level - 1):
                        pkg = pkg.rpartition(".")[0]
                    base = f"{pkg}.{base}" if base else pkg
                targets = [base] + [f"{base}.{a.name}" for a in node.names]
            for t in targets:
                for m in [*_parents(t), t]:
                    if m in modules and m != name:
                        deps.add(m)
        graph[name] = deps
    return graph


def closure(
    roots: Iterable[str], graph: dict[str, set[str]], stop: set[str]
) -> set[str]:
    """Everything reachable from ``roots``, not passing through ``stop`` (roots
    themselves are always in)."""
    seen = set(roots)
    todo = list(seen)
    while todo:
        for dep in graph.get(todo.pop(), ()):
            if dep not in seen and dep not in stop:
                seen.add(dep)
                todo.append(dep)
    return seen


# ── the map: papers → families → modules ──────────────────────────────────────


@dataclass
class Map:
    papers: dict[str, set[str]]  # paper → problem ids
    roots: dict[str, set[str]]  # problem id → its family's root modules
    reach: dict[str, set[str]]  # problem id → modules its family reaches
    infra: set[str]  # modules every page runs through
    problem_vars: dict[str, str]  # scope_predicates.py's name for a problem → id
    spec_vars: dict[str, str]  # paper.py variable (_NOV2025_P1) → paper id
    modules: dict[str, Path]

    def papers_using(self, problem_ids: Iterable[str]) -> set[str]:
        ids = set(problem_ids)
        return {p for p, used in self.papers.items() if used & ids}

    def papers_reaching(self, module: str) -> set[str]:
        return self.papers_using(p for p, mods in self.reach.items() if module in mods)

    def deps(self, paper: str) -> set[str]:
        """Every module the paper can run: shared code and its families'."""
        out = set(self.infra)
        for pid in self.papers[paper]:
            out |= self.reach[pid]
        return out


def _defined_in(fn) -> str:
    """A function's module, through any functools.partial around it."""
    while hasattr(fn, "func"):
        fn = fn.func
    return fn.__module__


def build_map() -> Map:
    from content import scope_predicates
    from worksheets import paper
    from worksheets.generate import PROBLEMS

    modules = _repo_modules()
    graph = import_graph(modules)

    papers = {
        pid: {s.problem_id for s in spec.slots if s.problem_id}
        for pid, spec in paper.PAPERS.items()
    }
    roots: dict[str, set[str]] = {}
    for pid, entry in PROBLEMS.items():
        r = {_defined_in(entry.template)}
        if entry.sequence_fn is not None:
            r.add(_defined_in(entry.sequence_fn))
        for name, mod in list(sys.modules.items()):
            if name.startswith("content.problems.") and any(
                v is entry.problem for v in vars(mod).values()
            ):
                r.add(name)
        unknown = r - set(modules)
        if unknown:
            raise GateError(f"{pid}: its roots aren't repo modules: {sorted(unknown)}")
        roots[pid] = r
    family = set().union(*roots.values())
    infra = closure(ENTRY, graph, stop=family)
    reach = {pid: closure(r, graph, stop=infra) for pid, r in roots.items()}

    problem_vars = {
        name: val.id
        for name, val in vars(scope_predicates).items()
        if getattr(val, "id", None) in PROBLEMS and val is PROBLEMS[val.id].problem
    }
    spec_vars = {
        var: pid
        for var, val in vars(paper).items()
        for pid, spec in paper.PAPERS.items()
        if val is spec and var != "PAPERS"
    }
    return Map(papers, roots, reach, infra, problem_vars, spec_vars, modules)


# ── the diff ──────────────────────────────────────────────────────────────────


@dataclass
class Change:
    """One file's change: its lines on the old side and on the new side."""

    path: str
    old: set[int]  # line numbers removed or changed in the base's file
    new: set[int]  # line numbers added or changed in the new file
    old_text: str | None  # the file at the base (None: added)
    new_text: str | None  # the file now (None: deleted)


_HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", re.M)


def _git(*args: str) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, errors="replace"
    )
    if proc.returncode:
        raise GateError(f"git {' '.join(args)}: {proc.stderr.strip()}")
    return proc.stdout


def _lines(start: str, count: str | None) -> set[int]:
    n = 1 if count is None else int(count)
    s = int(start)
    # a pure insertion (count 0) sits between s and s+1: count both neighbours
    return set(range(s, s + n)) if n else {s, s + 1}


def changes(base: str, head: str | None = None) -> list[Change]:
    """Every file changed from ``base`` to ``head`` (None: the worktree, untracked
    files included)."""
    rev = [base] if head is None else [base, head]
    paths = set(_git("diff", "--name-only", "--no-renames", *rev).split())
    if head is None:
        paths |= set(_git("ls-files", "--others", "--exclude-standard").split())
    out = []
    for path in sorted(paths):
        diff = _git("diff", "-U0", "--no-renames", *rev, "--", path)
        old, new = set(), set()
        for m in _HUNK.finditer(diff):
            if m.group(2) != "0":
                old |= _lines(m.group(1), m.group(2))
            if m.group(4) != "0":
                new |= _lines(m.group(3), m.group(4))
        out.append(Change(path, old, new, _show(base, path), _now(head, path)))
    return out


def _show(rev: str, path: str) -> str | None:
    proc = subprocess.run(
        ["git", "show", f"{rev}:{path}"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        errors="replace",  # an image: only whether it exists matters
    )
    return proc.stdout if proc.returncode == 0 else None


def _now(head: str | None, path: str) -> str | None:
    if head is not None:
        return _show(head, path)
    p = ROOT / path
    return p.read_text(errors="replace") if p.exists() else None


# ── refining the two shared files every family edits ─────────────────────────


def _top_level_spans(text: str) -> list[tuple[int, int, ast.stmt]]:
    tree = ast.parse(text)
    out = []
    for node in tree.body:
        first = min(
            [node.lineno, *(d.lineno for d in getattr(node, "decorator_list", []))]
        )
        out.append((first, node.end_lineno, node))
    return out


def _owner(spans, line: int):
    for first, last, node in spans:
        if first <= line <= last:
            return node
    return None  # between statements: a blank line or a comment


def _family_import(node: ast.stmt, m: Map) -> set[str] | None:
    """A top-level ``from <family module> import ...``: the papers reaching that
    module (importing it earlier changes nothing else). None for any other import."""
    if (
        isinstance(node, ast.ImportFrom)
        and not node.level
        and node.module in m.modules
        and node.module not in m.infra
    ):
        return m.papers_reaching(node.module)
    return None


def _assigned(node: ast.stmt) -> tuple[str, ast.expr] | None:
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        target = node.targets[0]
    elif isinstance(node, ast.AnnAssign) and node.value is not None:
        target = node.target
    else:
        return None
    return (target.id, node.value) if isinstance(target, ast.Name) else None


def _is_spec(value: ast.expr) -> bool:
    return (
        isinstance(value, ast.Call)
        and isinstance(value.func, ast.Name)
        and value.func.id == "PaperSpec"
    )


def _entries(value: ast.expr) -> dict[str, str] | None:
    """A dict literal with only string keys: key → its value's AST, else None."""
    if not isinstance(value, ast.Dict) or not all(
        isinstance(k, ast.Constant) and isinstance(k.value, str) for k in value.keys
    ):
        return None
    return {k.value: ast.dump(v) for k, v in zip(value.keys, value.values)}


def _paper_ids(tree_body: list[ast.stmt]) -> set[str]:
    """The ids PAPERS and DRAFT_PAPERS name in one side's paper.py."""
    ids: set[str] = set()
    for node in tree_body:
        got = _assigned(node)
        if got and got[0] in ("PAPERS", "DRAFT_PAPERS"):
            ids |= set(_entries(got[1]) or {})
    return ids


def _paper_py(c: Change, m: Map) -> set[str] | None:
    """The papers a change to paper.py reaches, or None (everything) if a changed
    line is in anything but a ``PaperSpec(...)`` assignment, a dict keyed by paper
    id (PAPERS, DRAFT_PAPERS, page counts ...) or a family import. Specs and
    entries are compared as ASTs, so a comment or a reflow reaches nothing."""
    sides = {"old": c.old_text, "new": c.new_text}
    if any(t is None for t in sides.values()):
        return None  # paper.py itself added or deleted
    bodies = {k: ast.parse(t).body for k, t in sides.items()}
    ids = _paper_ids(bodies["old"]) | _paper_ids(bodies["new"])
    touched: set[str] = set()  # names of specs and paper-keyed dicts
    found: set[str] = set()
    for side, lines in (("old", c.old), ("new", c.new)):
        spans = _top_level_spans(sides[side])
        for line in lines:
            node = _owner(spans, line)
            if node is None:
                continue  # a blank line or a comment between statements
            fam = _family_import(node, m)
            if fam is not None:
                found |= fam
                continue
            got = _assigned(node)
            if got is None:
                return None
            name, value = got
            entries = _entries(value)
            if not (_is_spec(value) or (entries is not None and set(entries) <= ids)):
                return None
            touched.add(name)
    values = {
        side: {g[0]: g[1] for n in body if (g := _assigned(n)) and g[0] in touched}
        for side, body in bodies.items()
    }
    for name in touched:
        old, new = values["old"].get(name), values["new"].get(name)
        if old is not None and new is not None and ast.dump(old) == ast.dump(new):
            continue
        if _is_spec(new) or _is_spec(old):
            if name in m.spec_vars:
                found.add(m.spec_vars[name])
            continue  # a spec no served paper uses (a draft, or one removed)
        olds = _entries(old) if old is not None else {}
        news = _entries(new) if new is not None else {}
        if olds is None or news is None:
            return None
        found |= {k for k in set(olds) | set(news) if olds.get(k) != news.get(k)} & set(
            m.papers
        )
    return found


def _predicates_py(text: str, lines: set[int], m: Map) -> set[str] | None:
    """The papers using the problems whose predicates these lines are in (or a
    family these lines import), or None if any line is outside both."""
    spans = _top_level_spans(text)
    found: set[str] = set()  # problem ids
    papers: set[str] = set()
    for line in lines:
        node = _owner(spans, line)
        if node is None:
            continue
        fam = _family_import(node, m)
        if fam is not None:
            papers |= fam
            continue
        scopes = [
            d
            for d in getattr(node, "decorator_list", [])
            if isinstance(d, ast.Call) and getattr(d.func, "id", None) == "in_scope_of"
        ]
        if not isinstance(node, ast.FunctionDef) or not scopes:
            return None
        # the problems named in its decorators, on this side: a predicate moved
        # from one problem to another reaches both
        for d in scopes:
            for arg in d.args:
                if not isinstance(arg, ast.Name) or arg.id not in m.problem_vars:
                    return None  # a problem the gate can't name
                found.add(m.problem_vars[arg.id])
    return papers | m.papers_using(found)


# ── placing a change ──────────────────────────────────────────────────────────


def place(c: Change, m: Map, sel: Selection) -> None:
    mod = module_of(c.path)
    known = mod in m.modules or (c.old_text is not None and mod is not None)
    if c.path == PAPER_PY:
        papers = _paper_py(c, m)
        if papers is None:
            sel.all(c.path, "a change outside the specs and paper-keyed tables")
        else:
            sel.add(c.path, papers, f"specs of {sorted(papers) or 'no served paper'}")
        return
    if c.path == PREDICATES_PY:
        papers = set()
        for text, lines in ((c.old_text, c.old), (c.new_text, c.new)):
            if not lines:
                continue
            got = _predicates_py(text, lines, m) if text is not None else None
            if got is None:
                sel.all(c.path, "a line outside any one predicate")
                return
            papers |= got
        sel.add(c.path, papers, f"predicates of {sorted(papers) or 'no served paper'}")
        return
    if mod is not None and known:
        if mod in m.infra:
            sel.all(c.path, "shared by every page")
            return
        if mod in m.modules:
            papers = m.papers_reaching(mod)
            sel.add(
                c.path, papers, f"families of {sorted(papers) or 'no served paper'}"
            )
            return
        # deleted: whatever imported it changed too, and is placed on its own
        sel.add(c.path, (), "deleted; its importers are placed on their own")
        return
    if c.path.startswith("demo/") and c.new_text is not None:
        # other routes' pages (home.html ...) and static assets: a paper page only
        # hashes an asset into its link, and the sweep checks neither. Deleted,
        # one could break a page that links it: then the line below.
        sel.add(c.path, (), "a demo page or asset the sweep doesn't check")
        return
    if c.path.startswith(NOT_RUN) or ("/" not in c.path and c.path.endswith(".md")):
        sel.add(c.path, (), "not run by a page")
        return
    sel.all(c.path, "not a module the gate can place")


def select(cs: Iterable[Change], m: Map | None = None) -> Selection:
    m = m or build_map()
    sel = Selection()
    for c in cs:
        place(c, m, sel)
    return sel


def main(argv: list[str] | None = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("base", help="the commit the deploy check last passed at")
    ap.add_argument("head", nargs="?", help="default: the worktree, untracked too")
    ap.add_argument("--why", action="store_true", help="each file's reason")
    a = ap.parse_args(argv)
    sel = select(changes(a.base, a.head))
    if a.why:
        for path, reason in sorted(sel.why.items()):
            print(f"  {path}: {reason}", file=sys.stderr)
    print("everything" if sel.everything else " ".join(sorted(sel.papers)))
    return 0


if __name__ == "__main__":  # pragma: no cover — the module's own CLI
    sys.exit(main())
