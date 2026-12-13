"""
How a free-text reason is matched to a theorem, pinned before the matcher changes
(board item reason-routes, 3a).

Two kinds of check:

- An invariant that holds before and after: every wording in a step's reason set
  is matched to its own id and to no other, so a reason menu's own text always
  grades as that theorem.
- A characterization snapshot of real free-text reasons: about 600 distinct
  reasons two models wrote in the pit-evals reason-check runs (model text, not
  exam text), each with the theorem the step expects. It records, per reason,
  whether it earns the reason mark and which theorem it is read as naming. A
  change to the matcher shows up here as a list of reasons that moved.

Regenerate the recorded outcomes (only when a change is *meant* to alter them, and
say so):

    PYTHONPATH=. .venv/bin/python tests/test_reason_matching.py --write

``--seed FILE`` replaces the reasons themselves with FILE's
``[{"problem_id", "step", "reason", "expected"}]`` list before recording.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from problem_instantiation_tool.verifier import _reason_facet_ok, reason_routes
from worksheets.grading import _reason_named, _steps, reason_problems

SNAPSHOT = Path(__file__).parent / "snapshots" / "reason_corpus.json"


def _reason_steps() -> list[tuple[str, int, dict]]:
    return [
        (pid, i, step)
        for pid in reason_problems()
        for i, step in enumerate(_steps(pid))
        if step.get("kind") == "value_and_reason"
    ]


def _outcome(row: dict) -> dict:
    spec = _steps(row["problem_id"])[row["step"]]
    ok = _reason_facet_ok(
        row["reason"],
        row["expected"],
        spec["reason_set"],
        spec.get("normalize", []),
        reason_routes(spec, row["expected"]),
    )
    return {"ok": ok, "named": _reason_named(spec, row["reason"])}


@pytest.mark.parametrize(
    "pid,index,step",
    _reason_steps(),
    ids=lambda x: str(x) if not isinstance(x, dict) else "",
)
def test_every_wording_names_its_own_theorem(pid, index, step):
    reason_set, normalize = step["reason_set"], step.get("normalize", [])
    for rid, wordings in reason_set.items():
        for wording in wordings:
            assert _reason_named(step, wording) == rid, (pid, index, wording)
            for other in reason_set:
                assert _reason_facet_ok(wording, other, reason_set, normalize) == (
                    other == rid
                ), (pid, index, wording, other)


def test_corpus_matches_snapshot():
    rows = json.loads(SNAPSHOT.read_text())
    moved = []
    for row in rows:
        got = _outcome(row)
        want = {"ok": row["ok"], "named": row["named"]}
        if got != want:
            moved.append(
                f"{row['problem_id']}[{row['step']}] {row['reason']!r}: {want} -> {got}"
            )
    assert not moved, f"{len(moved)} reasons moved:\n" + "\n".join(moved[:40])


def _write(seed: Path | None) -> None:
    source = seed if seed is not None else SNAPSHOT
    rows = [
        {k: r[k] for k in ("problem_id", "step", "reason", "expected")}
        for r in json.loads(source.read_text())
    ]
    out = [{**r, **_outcome(r)} for r in rows]
    SNAPSHOT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    ok = sum(r["ok"] for r in out)
    named = sum(r["named"] is not None for r in out)
    print(f"{len(out)} reasons: {ok} earn the mark, {named} name a theorem")


if __name__ == "__main__":
    if "--write" not in sys.argv:
        raise SystemExit("usage: --write [--seed FILE]")
    seed = (
        Path(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else None
    )
    _write(seed)
