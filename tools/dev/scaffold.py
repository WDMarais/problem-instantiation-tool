"""
The empty shape of a new problem, wired in: its module, a registered template in
the topic module, a registered F1 predicate and a test file, each a stub that
raises until it is written. Prints the paper slot to paste and what is left.

    uv run python tools/dev/scaffold.py ID --topic trigonometry \\
        --source "2026 May/June P2" --question 5.1.2 --marks 8 \\
        [--parts key:marks ...] [--paper 2026_mj_p2] [--name "..."]

With --parts it is a compound: one PartSpec and one tagged verifier step per part,
in the order given. Nothing is written if any target exists or the id is taken.
The design work — generator, memo, predicate, tests — is still the author's;
``finish.py`` takes over after it.
"""

from __future__ import annotations

import argparse
import ast
import re
import subprocess
import sys
from pathlib import Path

from worksheets.slot_number import BadSlotNumber, SlotNumber

ROOT = Path(__file__).resolve().parents[2]
PROBLEMS = ROOT / "content" / "problems"
TEMPLATES = ROOT / "worksheets" / "templates"
PREDICATES = ROOT / "content" / "scope"
TESTS = ROOT / "tests"


class ScaffoldError(RuntimeError):
    """The scaffold would overwrite something, or its arguments are malformed."""


def _parts(raw: list[str]) -> list[tuple[str, int]]:
    out = []
    for item in raw:
        m = re.fullmatch(r"([a-z][a-z0-9_]*):(\d+)", item)
        if not m:
            raise ScaffoldError(f"--parts wants key:marks, got {item!r}")
        out.append((m[1], int(m[2])))
    keys = [k for k, _ in out]
    if len(set(keys)) != len(keys):
        raise ScaffoldError(f"duplicate part keys {keys}")
    return out


def _imported(src: str) -> set[str]:
    names = set()
    for node in ast.parse(src).body:
        if isinstance(node, ast.ImportFrom):
            names |= {a.asname or a.name for a in node.names}
    return names


def _with_imports(src: str, lines: list[tuple[str, str]]) -> str:
    """``src`` with each ``(name, import line)`` whose name it lacks added after
    its last top-level import; ruff sorts them afterwards."""
    have = _imported(src)
    new = [line for name, line in lines if name not in have]
    if not new:
        return src
    last = max(
        n.end_lineno
        for n in ast.parse(src).body
        if isinstance(n, (ast.Import, ast.ImportFrom))
    )
    rows = src.splitlines(keepends=True)
    return "".join(rows[:last] + [line + "\n" for line in new] + rows[last:])


def _problem_module(a, parts) -> str:
    if parts:
        steps = "".join(
            f"""        {{
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_{k}",
            "part": "{k}",
        }},
"""
            for k, _ in parts
        )
    else:
        steps = """        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer",
        },
"""
    return f'''"""
TODO — ``{a.id}`` ({a.source} {a.question}):
what is printed, what is asked.

TODO: the method, then the draw — each range and why, and what is rejected.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem


def _gen(rng: random.Random) -> dict:
    raise NotImplementedError("scaffold: write {a.id}'s generator")


{a.id} = Problem(
    id="{a.id}",
    type_id="{a.type_id or a.id}",
    name="{a.name or "TODO"}",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
{steps}    ],
    corpus_anchor=CorpusAnchor(
        paper="{a.source}", question="{a.question}", marks={a.marks}
    ),
)
'''


def _template(a, parts) -> str:
    stub = f'raise NotImplementedError("scaffold: write {a.id}\'s template")'
    if not parts:
        return f'''

@registers({a.id})
def template_{a.id}(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """TODO: the card for {a.source} {a.question}."""
    {stub}
'''
    const = f"{a.id.upper()}_PARTS"
    renders = "".join(
        f"""

def _{a.id}_{k}(p: dict, *, conv: Conventions) -> PartText:
    raise NotImplementedError("scaffold: write {a.id} part {k}")
"""
        for k, _ in parts
    )
    specs = "".join(
        f'    PartSpec("{k}", _{a.id}_{k}, default_marks={m}),\n' for k, m in parts
    )
    return f'''

@registers({a.id})
def template_{a.id}(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for {a.source} {a.question}. TODO: the stem."""
    return ProblemCard(
        instruction="TODO",
        display_math="",
        worked_steps=[],
        subparts=compose_parts(bind_conv({const}, conv), {a.id}, params, detail),
    )
{renders}

{const} = (
{specs})
'''


def _predicate(a) -> str:
    return f'''"""In-scope predicate (F1) for ``content.problems.{a.id}``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.{a.id} import {a.id}
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of({a.id})
def {a.id}_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: TODO. The tutee TODO. In scope when TODO — checked
    independently of the generator."""
    raise NotImplementedError("scaffold: write {a.id}'s F1 predicate")
'''


def _test(a, parts) -> str:
    keys = [f"answer_{k}" for k, _ in parts] or ["answer"]
    got = ", ".join(f'p["{k}"]' for k in keys)
    return f'''"""
TODO — ``{a.id}`` ({a.source} {a.question}).

The generator's answers are never trusted: TODO (how they are recomputed). Every
mark is round-tripped through the verifier, and the F1 predicate is exercised both
ways.
"""

from content.problems.{a.id} import {a.id}
from content.scope.{a.id} import {a.id}_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry

_SEEDS = range(200)


def _eng():
    return Engine(registry=InMemoryRegistry({{{a.id}.id: {a.id}}}))


def _solve(p):
    """The answers recomputed from what the card prints, not from the draw."""
    raise NotImplementedError("scaffold: write the independent solve")


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate({a.id}.id, seed=seed).params
        assert _solve(p) == ({got},), seed


def test_the_source_numbers_reproduce_its_answers():
    # {a.source} Q{a.question}: TODO (numbers only)
    raise NotImplementedError("scaffold: pin the source's numbers")


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate({a.id}.id, seed=seed)
        assert {a.id}_in_scope(inst) == [], seed


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.{a.topic} import template_{a.id}

    assert PROBLEMS[{a.id}.id].template is template_{a.id}
'''


def _slot(a, parts) -> str:
    if parts:
        picks = "".join(
            f'                PartPick("{k}", {m}, "{i}"),\n'
            for i, (k, m) in enumerate(parts, 1)
        )
        body = f"            parts=(\n{picks}            ),\n"
    else:
        body = "            auto_marks=1,  # TODO: the engine-graded share\n"
    return (
        f"        PaperSlot(\n"
        f'            "{a.question}",\n'
        f"            {a.marks},\n"
        f'            "TODO: the slot\'s one-line description",\n'
        f'            problem_id="{a.id}",\n'
        f"{body}"
        f"        ),"
    )


def scaffold(a) -> list[Path]:
    parts = _parts(a.parts)
    if parts and sum(m for _, m in parts) != a.marks:
        raise ScaffoldError(
            f"the parts sum to {sum(m for _, m in parts)}, not --marks {a.marks}"
        )
    if not re.fullmatch(r"[a-z][a-z0-9_]*", a.id):
        raise ScaffoldError(f"{a.id!r} is not a snake_case id")
    topic = TEMPLATES / f"{a.topic}.py"
    if not topic.exists():
        raise ScaffoldError(f"no topic module {topic.relative_to(ROOT)}")
    module = PROBLEMS / f"{a.id}.py"
    test = TESTS / f"test_{a.id}.py"
    predicate = PREDICATES / f"{a.id}.py"
    for path in (module, test, predicate):
        if path.exists():
            raise ScaffoldError(f"{path.relative_to(ROOT)} exists")
    taken = subprocess.run(
        ["git", "grep", "-l", rf"@registers({a.id})\|@in_scope_of({a.id}[,)]"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    ).stdout
    if taken:
        raise ScaffoldError(f"{a.id} is already registered in {taken.split()}")

    imports = [(a.id, f"from content.problems.{a.id} import {a.id}")]
    tsrc = _with_imports(
        topic.read_text(),
        imports
        + [
            ("ProblemCard", "from worksheets.cards import ProblemCard"),
            ("registers", "from worksheets.registration import registers"),
            ("NSC", "from worksheets.conventions import NSC, Conventions"),
        ]
        + [
            (n, f"from worksheets.templates._compound import {n}")
            for n in ("PartSpec", "PartText", "bind_conv", "compose_parts")
            if parts
        ],
    )

    module.write_text(_problem_module(a, parts))
    test.write_text(_test(a, parts))
    topic.write_text(tsrc.rstrip("\n") + "\n" + _template(a, parts))
    predicate.write_text(_predicate(a))
    written = [module, topic, predicate, test]
    files = [str(p.relative_to(ROOT)) for p in written]
    # fix (imports) and format first, so the check only reports what is left
    ruff = ["uv", "run", "ruff"]
    subprocess.run([*ruff, "check", "--fix-only", "-q", *files], cwd=ROOT)
    subprocess.run([*ruff, "format", "-q", *files], cwd=ROOT)
    subprocess.run([*ruff, "check", "-q", *files], cwd=ROOT)
    return written


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("id")
    ap.add_argument("--topic", required=True, help="worksheets/templates/<topic>.py")
    ap.add_argument("--source", required=True, help='e.g. "2026 May/June P2"')
    ap.add_argument("--question", required=True, help="e.g. 5.1.2")
    ap.add_argument("--marks", type=int, required=True)
    ap.add_argument("--parts", nargs="*", default=[], metavar="KEY:MARKS")
    ap.add_argument("--paper", help="paper key, for the finish command")
    ap.add_argument("--name", help="the Problem's display name")
    ap.add_argument("--type-id", help="defaults to the id")
    a = ap.parse_args()
    try:
        question = SlotNumber.parse(a.question).question
    except BadSlotNumber as e:
        sys.exit(f"scaffold: --question: {e}")
    try:
        written = scaffold(a)
    except ScaffoldError as e:
        sys.exit(f"scaffold: {e}")
    parts = _parts(a.parts)
    print("wrote (each stub raises NotImplementedError until written):")
    for p in written:
        print(f"  {p.relative_to(ROOT)}")
    print("\npaper slot, for worksheets/paper.py (replacing any stand-in):\n")
    print(_slot(a, parts))
    print(
        "\nthen: any hand-marked share needs a Verdict in "
        "worksheets/audit_hand_marks.py\n"
        "      and the mark count in tests/test_audit_hand_marks.py"
    )
    paper = f" --paper {a.paper} --q {question}" if a.paper else ""
    print(f"finish: uv run python tools/dev/finish.py{paper}")


if __name__ == "__main__":
    main()
