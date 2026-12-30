"""
Characterization snapshot for the compound (shared-stem) cards and the two
2025 M/J papers — step 0 of the composable-compounds refactor
(docs/composable-compounds-design.md).

It pins today's output so every later step (tag verifier steps with ``part``,
split templates into stem + parts, derive ``auto_marks``) is *checked* to be
behaviour-preserving rather than asserted to be. Per compound id × seed it records
the params, the card (stem instruction/display/memo, an SVG hash, every sub-part's
suffix/instruction/display/marks/auto_marks/memo), the verifier steps and their
canonicals; per paper × seed, every rendered slot. One file per record:
``tests/snapshots/compound/<id>.json`` and ``compound/papers/<paper>.json``, so a
test reads only its own and a change re-pins only its own.

A verifier step's ``part``, ``pad``, ``asks`` and ``letters`` keys are stripped before
recording: which sub-part a step belongs to, the keys its answer is typed with and the
label on its box are not a change in what is graded.

Regenerate (only when a change is *meant* to alter output, and say so):

    PYTHONPATH=. .venv/bin/python tests/test_compound_characterization.py --write

or, to record only compounds the snapshot doesn't have yet (a new one), ``--add``;
to re-pin only the named ones (a change meant for them alone), ``--repin ID ...``.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest
import sympy

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from worksheets.generate import PROBLEMS, REGISTRY
from worksheets.paper import _MJ2025_P1, _MJ2025_P2, build_paper

SNAPSHOTS = Path(__file__).parent / "snapshots" / "compound"
PAPER_SNAPSHOTS = SNAPSHOTS / "papers"

SEEDS = range(30)
UNGRADED_KEYS = ("part", "pad", "asks", "letters", "items")
PAPERS = {"2025_mj_p1": _MJ2025_P1, "2025_mj_p2": _MJ2025_P2}
PAPER_SEEDS = range(3)


def _sha(s: str | None) -> str | None:
    return hashlib.sha256(s.encode()).hexdigest()[:16] if s else None


def _numbers(e) -> bool:
    """A whole number, a fraction, or a tuple of them: hashed by value, so a set
    of them iterates in the same order in every process."""
    if isinstance(e, tuple):
        return all(_numbers(v) for v in e)
    return isinstance(e, int) or (isinstance(e, sympy.Basic) and e.is_Rational)


def _ordered(x):
    """Sets of anything else (√5, −√5) print sorted: SymPy hashes those by their
    strings, so their order moves with PYTHONHASHSEED from one run to the next."""
    if isinstance(x, (set, frozenset)) and not all(_numbers(e) for e in x):
        items = ", ".join(map(str, sorted(x, key=sympy.default_sort_key)))
        return f"{type(x).__name__}({{{items}}})"
    if isinstance(x, dict):
        return {k: _ordered(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_ordered(v) for v in x]
    return x


def _jsonable(x):
    """Round-trip through JSON so the record compares equal to its stored form
    (tuples → lists, non-JSON leaves → their str, unstable sets sorted)."""
    return json.loads(json.dumps(_ordered(x), default=str, sort_keys=True))


def _card_record(card) -> dict:
    return {
        "instruction": card.instruction,
        "display_math": card.display_math,
        "worked_steps": list(card.worked_steps),
        "graph_svg": _sha(card.graph_svg),
        "marks": card.marks,
        "subparts": [
            {
                "suffix": sp.suffix,
                "instruction": sp.instruction,
                "display_math": sp.display_math,
                "marks": sp.marks,
                "auto_marks": sp.auto_marks,
                "memo_steps": list(sp.memo_steps),
                # only where there is one, so a figure's arrival touches only its part
                **({"memo_svg": _sha(sp.memo_svg)} if sp.memo_svg else {}),
            }
            for sp in card.subparts or []
        ],
    }


def _compound_record(engine: Engine, pid: str, seed: int) -> dict:
    inst = engine.instantiate(pid, seed=seed)
    template = PROBLEMS[pid].template
    steps = inst.spec.verifier_spec
    steps = steps if isinstance(steps, list) else [steps]
    return _jsonable(
        {
            "params": inst.params,
            "card": _card_record(template(inst.params, detail="full")),
            "card_short": _card_record(template(inst.params, detail="short")),
            "verifier_steps": [
                {k: v for k, v in s.items() if k not in UNGRADED_KEYS} for s in steps
            ],
            "canonicals": [str(c) for c in inst.verifier.canonicals],
        }
    )


def _paper_record(spec, seed: int) -> list[dict]:
    return _jsonable(
        [
            {
                "number": rs.slot.number,
                "marks": rs.slot.marks,
                "topic": rs.slot.topic,
                "problem_id": rs.slot.problem_id,
                "instruction": rs.instruction,
                "display_math": rs.display_math,
                "memo_steps": rs.memo_steps,
                "graph_svg": _sha(rs.graph_svg),
                "generated": rs.generated,
                "auto_marks": rs.auto_marks,
                "warnings": rs.warnings,
                "is_stem": rs.is_stem,
                **({"memo_svg": _sha(rs.memo_svg)} if rs.memo_svg else {}),
            }
            for rs in build_paper(spec, seed=seed)
        ]
    )


def _engine() -> Engine:
    return Engine(registry=InMemoryRegistry(REGISTRY))


def _collect_compound(pid: str) -> dict:
    engine = _engine()
    return {str(seed): _compound_record(engine, pid, seed) for seed in SEEDS}


def _collect_paper(name: str) -> dict:
    return {str(seed): _paper_record(PAPERS[name], seed) for seed in PAPER_SEEDS}


def compound_ids() -> list[str]:
    """Every registered problem whose card has sub-parts: every compound."""
    engine = _engine()
    return sorted(
        pid
        for pid, entry in PROBLEMS.items()
        if entry.template(engine.instantiate(pid, seed=0).params).subparts
    )


# the compounds the snapshot pins; test_every_compound_is_pinned holds it to all
PINNED = sorted(p.stem for p in SNAPSHOTS.glob("*.json"))


def _read(folder: Path, name: str) -> dict:
    return json.loads((folder / f"{name}.json").read_text())


def _write(folder: Path, name: str, record: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    text = json.dumps(record, indent=1, sort_keys=True) + "\n"
    (folder / f"{name}.json").write_text(text)


def test_every_compound_is_pinned():
    """The snapshot must cover every compound card, so a new one can't slip past it
    (record it with --add) and a removed one doesn't linger."""
    compounds = set(compound_ids())
    assert not compounds - set(PINNED), "not pinned yet; run --add"
    assert not set(PINNED) - compounds, "pinned but no longer a compound"


@pytest.mark.parametrize("pid", PINNED)
def test_compound_matches_snapshot(pid):
    want = _read(SNAPSHOTS, pid)
    got = _collect_compound(pid)
    for seed in want:
        assert got[seed] == want[seed], f"{pid} seed {seed}"


@pytest.mark.parametrize("name", PAPERS)
def test_paper_matches_snapshot(name):
    want = _read(PAPER_SNAPSHOTS, name)
    got = _collect_paper(name)
    for seed in want:
        assert got[seed] == want[seed], f"{name} seed {seed}"


def _add(pids: list[str] | None = None) -> list[str]:
    """Record the named compounds, or (by default) the ones the snapshot lacks;
    every other record stays as it was, so one change can't quietly re-pin
    another compound."""
    compounds = compound_ids()
    unknown = set(pids or ()) - set(compounds)
    if unknown:
        sys.exit(f"not a compound: {', '.join(sorted(unknown))}")
    new = pids or [pid for pid in compounds if pid not in PINNED]
    for pid in new:
        _write(SNAPSHOTS, pid, _collect_compound(pid))
    return new


def _write_all() -> None:
    """Every record afresh; a compound that is no longer one loses its file."""
    compounds = compound_ids()
    for pid in set(PINNED) - set(compounds):
        (SNAPSHOTS / f"{pid}.json").unlink()
    for pid in compounds:
        _write(SNAPSHOTS, pid, _collect_compound(pid))
    for name in PAPERS:
        _write(PAPER_SNAPSHOTS, name, _collect_paper(name))


if __name__ == "__main__":
    if sys.argv[1:] == ["--add"]:
        print("added: " + (", ".join(_add()) or "nothing"))
        sys.exit()
    if sys.argv[1:2] == ["--repin"] and sys.argv[2:]:
        print("re-pinned: " + ", ".join(_add(sys.argv[2:])))
        sys.exit()
    if sys.argv[1:] != ["--write"]:
        sys.exit(f"usage: {sys.argv[0]} --write | --add | --repin ID ...")
    _write_all()
    print(f"wrote {SNAPSHOTS}")
