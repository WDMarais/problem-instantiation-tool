"""
The corpus funnel: load the op tags in ``docs/corpus-tags/``, check them, and report.

Each tag file holds one past paper's sub-questions, each read off the DBE memo: the
marks, and one or more methods, each a sequence of ops with the memo's ticks per op
(``docs/corpus-funnel.md`` has the record and the rules). An op is one discrete move
toward the answer, and the ticks are evidence of where the moves are, not their
definition: a move can earn nothing, or several marks. So the reports keep two
measures apart that a marks-only count would merge:

- **how often** a move is needed (occurrences in main methods), and
- **what it is paid** (the ticks on it).

A third, **reach**, is the marks of every sub-question whose main method needs the
move at all. That is the number for "rearranging earns no marks itself but is needed
for half the paper". Every move on a path is needed for the path's marks, so reach
is not a share, and reaches summed over ops exceed the paper's total.

Headline counts use each sub-question's first method, the memo's main one; the other
methods count as "also accepted".

Run ``uv run python -m corpus.funnel`` for every report, or name one: ``validate``,
``freq``, ``families``, ``recurrence``, ``reach``, ``flags``.
"""

from __future__ import annotations

import argparse
import re
from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

import yaml

TAGS_DIR = Path(__file__).resolve().parent.parent / "docs" / "corpus-tags"

# Every NSC Mathematics paper is out of 150, November and May/June alike.
PAPER_MARKS = 150

_RECORD_KEYS = {
    "paper",
    "q",
    "marks",
    "caps",
    "object",
    "givens",
    "asks",
    "uses",
    "methods",
    "notes",
}
_REQUIRED_KEYS = {"paper", "q", "marks", "caps", "methods"}
_METHOD_KEYS = {"ops", "marks", "uses", "reasons"}
_DOTTED = re.compile(r"^[a-z0-9_]+(\.[a-z0-9_]+)+$")
_PAPER_ID = re.compile(r"^(\d{4})_(nov|may)_p([12])$")


class TagError(ValueError):
    """A tag file breaks the record format. Lists every problem, not just the first."""


@dataclass(frozen=True)
class Method:
    ops: tuple[str, ...]
    marks: tuple[int, ...]
    uses: tuple[str, ...] = ()
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class Record:
    paper: str
    q: str
    marks: int
    caps: str
    methods: tuple[Method, ...]
    object: str | None = None
    givens: tuple[str, ...] = ()
    asks: str | None = None
    uses: tuple[str, ...] = ()
    notes: str | None = None

    @property
    def year(self) -> str:
        return self.paper.split("_")[0]

    @property
    def main(self) -> Method:
        return self.methods[0]


def family(op: str) -> str:
    return op.split(".")[0]


# --- loading and checking -------------------------------------------------------


def _check(path: Path, raw: object) -> list[str]:
    """Every problem in one file's raw YAML, as messages."""
    if not isinstance(raw, list):
        return [f"{path.name}: expected a list of records"]
    problems = []
    paper_id = path.stem
    if not _PAPER_ID.match(paper_id):
        problems.append(f"{path.name}: file name is not a paper id like 2023_nov_p1")
    qs = [r.get("q") for r in raw if isinstance(r, dict)]
    for q, n in Counter(qs).items():
        if n > 1:
            problems.append(f"{paper_id} {q}: tagged {n} times")
    for r in raw:
        if not isinstance(r, dict):
            problems.append(f"{paper_id}: a record that is not a mapping: {r!r}")
            continue
        where = f"{paper_id} {r.get('q')}"
        if missing := _REQUIRED_KEYS - r.keys():
            problems.append(f"{where}: missing {sorted(missing)}")
            continue
        if extra := r.keys() - _RECORD_KEYS:
            problems.append(f"{where}: unknown keys {sorted(extra)}")
        if r["paper"] != paper_id:
            problems.append(f"{where}: paper {r['paper']!r} in file {path.name}")
        for u in r.get("uses") or []:
            if u not in qs:
                problems.append(f"{where}: uses {u!r}, which is not tagged")
        if not r["methods"]:
            problems.append(f"{where}: no methods")
        for i, m in enumerate(r["methods"], 1):
            mw = f"{where} method {i}"
            if extra := m.keys() - _METHOD_KEYS:
                problems.append(f"{mw}: unknown keys {sorted(extra)}")
            ops, marks = m.get("ops") or [], m.get("marks") or []
            if len(ops) != len(marks):
                problems.append(f"{mw}: {len(ops)} ops but {len(marks)} marks")
            if sum(marks) != r["marks"]:
                problems.append(f"{mw}: marks sum to {sum(marks)}, not {r['marks']}")
            if any(not isinstance(k, int) or k < 0 for k in marks):
                problems.append(f"{mw}: marks must be whole numbers ≥ 0: {marks}")
            for name in [*ops, *(m.get("reasons") or [])]:
                if not _DOTTED.match(name):
                    problems.append(f"{mw}: {name!r} is not a dotted op name")
            for u in m.get("uses") or []:
                if u not in qs:
                    problems.append(f"{mw}: uses {u!r}, which is not tagged")
    total = sum(r["marks"] for r in raw if isinstance(r, dict) and "marks" in r)
    if total != PAPER_MARKS:
        problems.append(f"{paper_id}: marks total {total}, not {PAPER_MARKS}")
    return problems


def _record(r: dict) -> Record:
    return Record(
        paper=r["paper"],
        q=str(r["q"]),
        marks=r["marks"],
        caps=r["caps"],
        methods=tuple(
            Method(
                ops=tuple(m["ops"]),
                marks=tuple(m["marks"]),
                uses=tuple(m.get("uses") or ()),
                reasons=tuple(m.get("reasons") or ()),
            )
            for m in r["methods"]
        ),
        object=r.get("object"),
        givens=tuple(r.get("givens") or ()),
        asks=r.get("asks"),
        uses=tuple(r.get("uses") or ()),
        notes=r.get("notes"),
    )


def tag_files(directory: Path = TAGS_DIR) -> list[Path]:
    return sorted(directory.glob("*.yaml"))


def load(paths: Iterable[Path]) -> list[Record]:
    """Every record in ``paths``; raises ``TagError`` listing all problems found."""
    records, problems = [], []
    for path in paths:
        try:
            raw = yaml.safe_load(path.read_text())
        except yaml.YAMLError as err:
            problems.append(f"{path.name}: not valid YAML: {err}")
            continue
        found = _check(path, raw)
        problems += found
        if not found:
            records += [_record(r) for r in raw]
    if problems:
        raise TagError("\n".join(problems))
    if not records:
        raise TagError("no tag files found")
    return records


def open_questions(paths: Iterable[Path]) -> dict[str, int]:
    """Per file, the ``# ?`` comments: tags to revisit at the stock-take. YAML drops
    comments on load, so these are counted from the text."""
    return {p.stem: p.read_text().count("# ?") for p in paths}


# --- reports --------------------------------------------------------------------


@dataclass
class OpStats:
    occurrences: int = 0  # in main methods, repeats within a method counted
    subquestions: int = 0  # main methods it appears in
    paid: int = 0  # ticks on it, main methods
    reach: int = 0  # marks of sub-questions whose main method needs it
    also: int = 0  # other methods it appears in
    papers: frozenset[str] = frozenset()


def op_stats(records: Sequence[Record], key=lambda op: op) -> dict[str, OpStats]:
    """Per op (or per ``key(op)``, e.g. ``family``), the measures above. Only ops in
    some main method get an entry; ``alternative_only`` lists the rest."""
    stats: dict[str, OpStats] = defaultdict(OpStats)
    for r in records:
        main = r.main
        for k in {key(o) for o in main.ops}:
            s = stats[k]
            s.subquestions += 1
            s.reach += r.marks
            s.papers = s.papers | {r.paper}
        for o, m in zip(main.ops, main.marks):
            stats[key(o)].occurrences += 1
            stats[key(o)].paid += m
    for r in records:
        for alt in r.methods[1:]:
            for k in {key(o) for o in alt.ops} & stats.keys():
                stats[k].also += 1
    return dict(stats)


def alternative_only(records: Sequence[Record]) -> list[str]:
    """Ops the memo accepts somewhere but never in a main method."""
    main = {o for r in records for o in r.main.ops}
    return sorted({o for r in records for m in r.methods[1:] for o in m.ops} - main)


def _table(
    rows: list[Sequence[object]], header: Sequence[str], left: Collection[int] = (0,)
) -> str:
    """Columns line up; the ones in ``left`` (text) are left-justified, the rest
    (numbers) right-justified."""
    cells = [list(map(str, header)), *[list(map(str, row)) for row in rows]]
    widths = [max(len(c[i]) for c in cells) for i in range(len(header))]
    lines = [
        "  ".join(
            c.ljust(w) if i in left else c.rjust(w)
            for i, (c, w) in enumerate(zip(row, widths))
        )
        for row in cells
    ]
    lines.insert(1, "  ".join("-" * w for w in widths))
    return "\n".join(lines)


def _total(records: Sequence[Record]) -> int:
    return sum(r.marks for r in records)


def report_validate(records: Sequence[Record], paths: Sequence[Path]) -> str:
    per = Counter(r.paper for r in records)
    marks = Counter()
    for r in records:
        marks[r.paper] += r.marks
    qs = open_questions(paths)
    rows = [(p, per[p], marks[p], qs.get(p, 0)) for p in sorted(per)]
    return _table(rows, ("paper", "sub-qs", "marks", "# ?"))


def report_freq(
    records: Sequence[Record],
    key=lambda op: op,
    top: int | None = None,
) -> str:
    total = _total(records)
    stats = op_stats(records, key)
    order = sorted(stats.items(), key=lambda kv: (-kv[1].reach, -kv[1].paid, kv[0]))
    rows = [
        (
            k,
            s.occurrences,
            s.subquestions,
            s.paid,
            f"{s.paid / total:.1%}",
            s.reach,
            f"{s.reach / total:.0%}",
            s.also,
            len(s.papers),
        )
        for k, s in order[:top]
    ]
    head = (
        "op" if key is not family else "family",
        "times",
        "sub-qs",
        "paid",
        "paid%",
        "reach",
        "reach%",
        "also",
        "papers",
    )
    return (
        f"{len(records)} sub-questions, {total} marks, {len(stats)} "
        f"{'ops' if key is not family else 'families'} in main methods "
        f"(and {len(alternative_only(records))} ops in alternatives only)\n\n"
        + _table(rows, head)
    )


def report_recurrence(records: Sequence[Record]) -> str:
    """Per year, how many of its ops appear in some other year, and their marks."""
    by_year: dict[str, list[Record]] = defaultdict(list)
    for r in records:
        by_year[r.year].append(r)
    if len(by_year) < 2:
        return "recurrence needs at least two years tagged"
    ops_of = {y: {o for r in rs for o in r.main.ops} for y, rs in by_year.items()}
    rows = []
    for y, rs in sorted(by_year.items()):
        others = set().union(*(ops_of[z] for z in ops_of if z != y))
        shared = ops_of[y] & others
        paid = sum(
            m for r in rs for o, m in zip(r.main.ops, r.main.marks) if o in shared
        )
        rows.append(
            (
                y,
                len(ops_of[y]),
                len(shared),
                f"{len(shared) / len(ops_of[y]):.0%}",
                f"{paid / _total(rs):.0%}",
            )
        )
    stats = op_stats(records)
    once = sum(1 for s in stats.values() if s.subquestions == 1)
    return (
        _table(rows, ("year", "ops", "elsewhere", "ops%", "paid%"))
        + f"\n\n{len(stats)} ops in all; {once} ({once / len(stats):.0%}) "
        "appear in one sub-question only"
    )


def report_reach(records: Sequence[Record], prefixes: Sequence[str]) -> str:
    """Reach and pay of a group of ops (by prefix), per paper number."""

    # "rearrange." is a family; "solve.linear" is that op and any child of it.
    def member(op: str) -> bool:
        return any(
            op.startswith(p) if p.endswith(".") else op == p or op.startswith(p + ".")
            for p in prefixes
        )

    rows = []
    for label, rs in [
        ("P1", [r for r in records if r.paper.endswith("p1")]),
        ("P2", [r for r in records if r.paper.endswith("p2")]),
        ("all", list(records)),
    ]:
        if not rs:
            continue
        total = _total(rs)
        reach = sum(r.marks for r in rs if any(member(o) for o in r.main.ops))
        paid = sum(m for r in rs for o, m in zip(r.main.ops, r.main.marks) if member(o))
        rows.append(
            (label, total, reach, f"{reach / total:.0%}", paid, f"{paid / total:.0%}")
        )
    return f"ops matching: {', '.join(prefixes)}\n\n" + _table(
        rows, ("papers", "marks", "reach", "reach%", "paid", "paid%")
    )


# The moves the remedial idea is about: algebra that rarely earns a tick of its own.
CORE_ALGEBRA = (
    "rearrange.",
    "factorise.",
    "substitute.",
    "solve.linear",
    "solve.zero_product",
    "solve.quadratic_formula",
    "solve.simultaneous_linear",
    "solve.power",
)


def report_flags(records: Sequence[Record]) -> str:
    """Things for a person to look at: not errors, so they don't fail the load."""
    stats = op_stats(records)
    alt_only = alternative_only(records)
    lines = []
    leaves: dict[str, set[str]] = defaultdict(set)
    for op in {*stats, *alt_only}:
        leaves[op.split(".", 1)[1]].add(op)
    same_leaf = {k: v for k, v in leaves.items() if len(v) > 1}
    lines.append(f"same name, different family ({len(same_leaf)}):")
    lines += [f"  {', '.join(sorted(v))}" for _, v in sorted(same_leaf.items())]
    repeats = [
        (r.paper, r.q, i, a)
        for r in records
        for i, m in enumerate(r.methods, 1)
        for a, b in zip(m.ops, m.ops[1:])
        if a == b
    ]
    lines.append(
        f"\nthe same op twice in a row ({len(repeats)}), two inputs or one move?"
    )
    lines += [f"  {p} {q} method {i}: {o}" for p, q, i, o in repeats]
    unpaid = sorted(k for k, s in stats.items() if s.paid == 0)
    lines.append(f"\nnever paid in a main method ({len(unpaid)}):")
    lines += [f"  {o}" for o in unpaid]
    lines.append(f"\nonly in alternative methods ({len(alt_only)}):")
    lines += [f"  {o}" for o in alt_only]
    once = sorted(k for k, s in stats.items() if s.subquestions == 1)
    lines.append(f"\nin one sub-question only ({len(once)}):")
    lines += [f"  {o}" for o in once]
    return "\n".join(lines)


REPORTS = ("validate", "freq", "families", "recurrence", "reach", "flags")


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    parser.add_argument("report", nargs="?", choices=(*REPORTS, "all"), default="all")
    parser.add_argument("--dir", type=Path, default=TAGS_DIR)
    parser.add_argument(
        "--top", type=int, default=None, help="freq: only the first N ops"
    )
    parser.add_argument(
        "--ops",
        nargs="+",
        default=list(CORE_ALGEBRA),
        help="reach: op names or prefixes (default: core algebra)",
    )
    args = parser.parse_args(argv)
    paths = tag_files(args.dir)
    records = load(paths)
    out = {
        "validate": lambda: report_validate(records, paths),
        "freq": lambda: report_freq(records, top=args.top),
        "families": lambda: report_freq(records, key=family),
        "recurrence": lambda: report_recurrence(records),
        "reach": lambda: report_reach(records, args.ops),
        "flags": lambda: report_flags(records),
    }
    chosen = REPORTS if args.report == "all" else (args.report,)
    print("\n\n".join(f"== {name} ==\n\n{out[name]()}" for name in chosen))


if __name__ == "__main__":
    main()
