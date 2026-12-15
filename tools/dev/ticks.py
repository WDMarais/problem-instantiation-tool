"""
Memo ticks per served-paper slot: our memo lines with the ticks they carry, beside
the DBE memo's tick pattern for the same question, so placing a slot's ticks is
reading two columns rather than hunting through three sources.

    uv run python tools/dev/ticks.py                         # summary per paper
    uv run python tools/dev/ticks.py --family quadratic_formula -v
    uv run python tools/dev/ticks.py --module algebra --todo  # unticked or failing
    uv run python tools/dev/ticks.py --paper 2025_nov_p1 --q 1.1.3 -v --dbe

-v prints each slot's lines (seed 1, or --seed) as  [e2 h1]  line, and the corpus
tag's ops and marks for the source question (docs/corpus-tags). --dbe adds the DBE
memo's ticked lines from the local transcriptions (~/coding-projects/nsc_papers,
not in this repo: read them, never copy their words in). A slot's status is
checked on seeds 1-3, as the suite does (tests/test_memo_ticks.py); --seeds 20
checks 1-20, for branches the first three seeds miss.
"""

from __future__ import annotations

import argparse
import re
from functools import lru_cache
from pathlib import Path

import yaml

from worksheets.generate import PROBLEMS
from worksheets.paper import PAPERS, build_paper
from worksheets.ticks import TickMismatch, check_slot, is_ticked, slot_ticks

ROOT = Path(__file__).resolve().parents[2]
TAGS = ROOT / "docs" / "corpus-tags"
TRANSCRIPTIONS = Path.home() / "coding-projects/nsc_papers/transcriptions/maths"
SEEDS = (1, 2, 3)


@lru_cache(maxsize=None)
def _rendered(paper: str, seed: int):
    return [rs for rs in build_paper(PAPERS[paper], seed=seed) if not rs.is_stem]


def _tag_name(paper: str) -> str:
    return paper.replace("_mj_", "_may_")


@lru_cache(maxsize=None)
def _tags(paper: str) -> dict:
    path = TAGS / f"{_tag_name(paper)}.yaml"
    if not path.exists():
        return {}
    return {str(e["q"]): e for e in yaml.safe_load(path.read_text())}


@lru_cache(maxsize=None)
def _transcription(paper: str) -> list[str]:
    name = paper.replace("_mj_", "_mayjune_")
    path = TRANSCRIPTIONS / f"{name}.md"
    return path.read_text().splitlines() if path.exists() else []


def dbe_memo(paper: str, q: str) -> list[str]:
    """The transcribed DBE memo lines for question ``q`` (after the MEMO heading)."""
    lines = _transcription(paper)
    in_memo = False
    out: list[str] = []
    grab = False
    for line in lines:
        if line.startswith("## "):
            in_memo = "MEMO" in line
            grab = False
            continue
        if not in_memo:
            continue
        m = re.match(r"\*\*(\d[\d.]*(?:\([a-z]\))?)\*\*", line)
        if m:
            grab = m.group(1) == q
            rest = line[m.end() :].strip()
            if grab and rest:
                out.append(rest)
            continue
        if grab and line.strip():
            out.append(line)
    return out


def _family_module(problem_id: str | None) -> str:
    if problem_id is None:
        return "static"
    mod = PROBLEMS[problem_id].template.__module__
    return mod.rsplit(".", 1)[-1]


def status(paper: str, number: str) -> str:
    """ok | unticked | the first mismatch, over seeds 1-3."""
    slots = [
        next(rs for rs in _rendered(paper, s) if rs.slot.number == number)
        for s in SEEDS
    ]
    if not any(is_ticked(rs.memo_steps) for rs in slots):
        return "unticked"
    for seed, rs in zip(SEEDS, slots):
        try:
            check_slot(rs, where=f"seed {seed}: ")
        except TickMismatch as e:
            return f"MISMATCH {e}"
    return "ok"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--paper", choices=list(PAPERS))
    ap.add_argument("--q", help="a slot number, or a prefix: 1.1 takes 1.1.1-1.1.5")
    ap.add_argument("--family", action="append", help="problem id (repeatable)")
    ap.add_argument("--module", help="template module, e.g. algebra; static")
    ap.add_argument("--todo", action="store_true", help="only unticked or failing")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument(
        "--seeds",
        type=int,
        default=3,
        help="check seeds 1..N (default 3, as the suite)",
    )
    ap.add_argument("-v", action="store_true", help="lines, ticks and corpus tags")
    ap.add_argument("--dbe", action="store_true", help="the DBE memo's lines too")
    args = ap.parse_args()
    global SEEDS
    SEEDS = tuple(range(1, args.seeds + 1))

    counts: dict[str, dict[str, int]] = {}
    for paper in [args.paper] if args.paper else PAPERS:
        for rs in _rendered(paper, args.seed):
            pid, number = rs.slot.problem_id, rs.slot.number
            if args.q and not (number == args.q or number.startswith(args.q + ".")):
                continue
            if args.family and pid not in args.family:
                continue
            if args.module and _family_module(pid) != args.module:
                continue
            st = status(paper, number)
            kind = st.split(" ")[0]
            counts.setdefault(paper, {}).setdefault(kind, 0)
            counts[paper][kind] += 1
            if args.todo and kind == "ok":
                continue
            if not (args.v or args.todo or args.family or args.q):
                continue
            got = slot_ticks(rs.memo_steps)
            auto = rs.auto_marks or 0
            print(
                f"{paper} {number} [{rs.slot.marks}: engine {auto} + hand "
                f"{rs.slot.marks - auto}] {pid or 'static'} "
                f"({_family_module(pid)}): {st}"
                + (
                    ""
                    if kind == "unticked"
                    else f" (seed {args.seed}: e{got.engine} h{got.hand})"
                )
            )
            if not args.v:
                continue
            for line in rs.memo_steps:
                e, h = getattr(line, "engine", 0), getattr(line, "hand", 0)
                key = getattr(line, "key", None)
                mark = (
                    f"[e{e} h{h}{' ' + key if key else ''}]" if (e or h or key) else ""
                )
                print(f"    {mark:>14}  {line}")
            tag = _tags(paper).get(number)
            if tag:
                for m in tag["methods"]:
                    pairs = ", ".join(
                        f"{op} {mk}" for op, mk in zip(m["ops"], m["marks"])
                    )
                    print(f"    tag: {pairs}")
            if args.dbe:
                for line in dbe_memo(paper, number):
                    print(f"    dbe: {line}")
            print()
    for paper, c in counts.items():
        print(paper, " ".join(f"{k}={v}" for k, v in sorted(c.items())))


if __name__ == "__main__":
    main()
