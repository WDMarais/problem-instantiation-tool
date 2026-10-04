"""
The CAPS boundary check: the op tags in ``docs/corpus-tags/`` against what the
syllabus says is examinable, listed in ``docs/corpus-boundary.yaml``.

The papers say how often a move comes up and what it is worth; the syllabus says
where the edge is. Three checks, each printed as a section:

- **weights:** each paper's marks per CAPS topic against the guideline weight and
  its ±3 band.
- **bookwork:** the marks for proving a prescribed theorem or deriving a formula,
  per paper, against the cap (6 on P1, 12 on P2).
- **items:** each examinable item, and the sub-questions whose tags name it. An
  item no tag names is a **gap**: content the 24 papers haven't shown, which needs a
  family designed from the spec rather than read off a memo. An excluded item that
  a tag names is printed for review.

A gap means no op, object or ask names the item, which is weaker than "never
examined": a move tagged under a broader op (grouping in pairs as two common
factors) shows as a gap. The file's ``note`` fields record the ones found.

Run ``uv run python -m corpus.boundary``.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import yaml

from corpus.funnel import TAGS_DIR, Record, _table, load, tag_files

BOUNDARY_FILE = TAGS_DIR.parent / "corpus-boundary.yaml"

_CLAUSE_KEYS = {"ops", "objects", "asks", "caps"}
_ITEM_KEYS = {"id", "scope", "item", "match", "note", "seen"}


class BoundaryError(ValueError):
    """The boundary file breaks its format. Lists every problem, not just the first."""


@dataclass(frozen=True)
class Clause:
    ops: frozenset[str] = frozenset()
    objects: frozenset[str] = frozenset()
    asks: frozenset[str] = frozenset()
    caps: frozenset[str] = frozenset()

    def holds(self, r: Record) -> bool:
        """Every field given holds; within a field, any value will do."""
        names = {o for m in r.methods for o in (*m.ops, *m.reasons)}
        return (
            (not self.ops or bool(self.ops & names))
            and (not self.objects or r.object in self.objects)
            and (not self.asks or r.asks in self.asks)
            and (not self.caps or r.caps in self.caps)
        )


@dataclass(frozen=True)
class Item:
    id: str
    scope: str
    item: str
    match: tuple[Clause, ...]
    note: str | None = None
    seen: tuple[str, ...] = ()  # "paper q", found by hand under a broader op

    def matches(self, records: Sequence[Record]) -> list[Record]:
        """Records a clause names, plus the ones listed in ``seen``. A ``seen``
        citation that names no record raises, so a typo can't hide a gap."""
        cited = {f"{r.paper} {r.q}": r for r in records}
        if missing := [s for s in self.seen if s not in cited]:
            raise BoundaryError(
                f"{self.id} ({self.item}): seen names no record: {missing}"
            )
        hand = [cited[s] for s in self.seen]
        return [r for r in records if any(c.holds(r) for c in self.match)] + [
            r for r in hand if not any(c.holds(r) for c in self.match)
        ]


@dataclass(frozen=True)
class Boundary:
    tolerance: int
    weights: dict[str, dict[str, int]]
    bookwork_caps: dict[str, int]
    bookwork_asks: frozenset[str]
    bookwork_objects: frozenset[str]
    items: tuple[Item, ...]

    def is_bookwork(self, r: Record) -> bool:
        return r.asks in self.bookwork_asks or r.object in self.bookwork_objects


def load_boundary(path: Path = BOUNDARY_FILE) -> Boundary:
    raw = yaml.safe_load(path.read_text())
    problems: list[str] = []
    items: list[Item] = []
    for n, it in enumerate(raw.get("items") or []):
        where = f"item {n} ({it.get('id', '?')}: {it.get('item', '?')})"
        if extra := set(it) - _ITEM_KEYS:
            problems.append(f"{where}: unknown keys {sorted(extra)}")
        if missing := {"id", "scope", "item", "match"} - set(it):
            problems.append(f"{where}: missing {sorted(missing)}")
            continue
        if it["scope"] not in ("in", "out"):
            problems.append(f"{where}: scope must be in or out, not {it['scope']!r}")
        clauses = []
        for c in it["match"]:
            if not c or set(c) - _CLAUSE_KEYS:
                problems.append(
                    f"{where}: a clause needs some of {sorted(_CLAUSE_KEYS)}"
                )
                continue
            clauses.append(Clause(**{k: frozenset(v) for k, v in c.items()}))
        items.append(
            Item(
                it["id"],
                it["scope"],
                it["item"],
                tuple(clauses),
                it.get("note"),
                tuple(it.get("seen") or ()),
            )
        )
    if problems:
        raise BoundaryError(f"{path}:\n  " + "\n  ".join(problems))
    w, b = raw["weights"], raw["bookwork"]
    return Boundary(
        tolerance=w["tolerance"],
        weights={"p1": w["p1"], "p2": w["p2"]},
        bookwork_caps={"p1": b["p1"], "p2": b["p2"]},
        bookwork_asks=frozenset(b["asks"]),
        bookwork_objects=frozenset(b["objects"]),
        items=tuple(items),
    )


def _paper_number(paper: str) -> str:
    return paper.rsplit("_", 1)[1]


def report_weights(b: Boundary, records: Sequence[Record]) -> str:
    """Per paper number and topic: the guideline, the corpus mean and range, and how
    many papers fall outside the band. A topic a paper uses that the guideline
    doesn't list is an error in the tags, so it raises."""
    marks: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for r in records:
        marks[r.paper][r.caps] += r.marks
    rows = []
    for pn, weights in b.weights.items():
        papers = sorted(p for p in marks if _paper_number(p) == pn)
        if not papers:
            continue
        stray = {c for p in papers for c in marks[p]} - set(weights)
        if stray:
            raise BoundaryError(
                f"{pn} papers use topics the guideline lacks: {sorted(stray)}"
            )
        for caps, w in weights.items():
            got = [marks[p][caps] for p in papers]
            out = [p for p, m in zip(papers, got) if abs(m - w) > b.tolerance]
            rows.append(
                (
                    pn,
                    caps,
                    w,
                    f"{sum(got) / len(got):.1f}",
                    min(got),
                    max(got),
                    f"{len(out)}/{len(papers)}",
                )
            )
    return _table(
        rows,
        ("paper", "topic", "guide", "mean", "min", "max", "outside ±%d" % b.tolerance),
        left=(0, 1),
    )


def report_bookwork(b: Boundary, records: Sequence[Record]) -> str:
    per: dict[str, list[Record]] = defaultdict(list)
    for r in records:
        per[r.paper]  # every paper gets a row, bookwork or none
        if b.is_bookwork(r):
            per[r.paper].append(r)
    rows = []
    for paper in sorted(per):
        found = per[paper]
        total = sum(r.marks for r in found)
        cap = b.bookwork_caps[_paper_number(paper)]
        rows.append(
            (
                paper,
                total,
                cap,
                "over" if total > cap else "",
                " ".join(f"{r.q}({r.marks})" for r in found),
            )
        )
    return _table(rows, ("paper", "marks", "cap", "", "sub-questions"), left=(0, 4))


def _known_names(records: Sequence[Record]) -> set[str]:
    names = set()
    for r in records:
        names.update(filter(None, (r.object, r.asks, r.caps)))
        for m in r.methods:
            names.update(m.ops, m.reasons)
    return names


def _gaps_by_verdict(gaps: Sequence[Item]) -> str:
    """A note reads "verdict: detail". Gaps sharing a verdict print under it, in
    file order, with any detail after the item; a gap with no note is unreviewed."""
    groups: dict[str, list[tuple[Item, str]]] = defaultdict(list)
    for it in gaps:
        verdict, _, detail = (it.note or "unreviewed").partition(": ")
        groups[verdict].append((it, detail))
    width = max((len(it.id) for it in gaps), default=0)
    lines = []
    for verdict, members in groups.items():
        lines += ["", f"  {verdict} ({len(members)})"]
        lines += [
            f"    {it.id.ljust(width)}  {it.item}" + (f" ({detail})" if detail else "")
            for it, detail in members
        ]
    return "\n".join(lines[1:])


def report_items(b: Boundary, records: Sequence[Record]) -> str:
    """The examinable items by how often the papers show them, then the gaps, then
    the excluded items a tag names. Names in the file that no tag uses come last:
    a typo there would turn a covered item into a false gap."""
    sittings = len({r.paper.rsplit("_", 1)[0] for r in records})
    covered, gaps, breaches = [], [], []
    for it in b.items:
        hits = it.matches(records)
        if it.scope == "out":
            if hits:
                breaches.append((it, hits))
            continue
        if not hits:
            gaps.append(it)
            continue
        seen = {r.paper.rsplit("_", 1)[0] for r in hits}
        covered.append((it, len(hits), len(seen), sum(r.marks for r in hits)))
    n_in = sum(it.scope == "in" for it in b.items)
    lines = [
        f"{n_in} examinable items: {len(covered)} named by some tag, {len(gaps)} gaps. "
        f"{sum(it.scope == 'out' for it in b.items)} excluded items, "
        f"{len(breaches)} named by a tag."
    ]
    thin = sorted((c for c in covered if c[2] <= 2), key=lambda c: (c[2], c[1]))
    lines += [
        "",
        f"thin: shown in one or two of the {sittings} sittings",
        _table(
            [(it.id, it.item, n, s, m) for it, n, s, m in thin],
            ("item", "", "sub-qs", "sittings", "marks"),
            left=(0, 1),
        ),
        "",
        "gaps: no tag names these, grouped by the verdict in their note",
        _gaps_by_verdict(gaps),
    ]
    if breaches:
        lines += ["", "excluded, but a tag names them (review)"]
        for it, hits in breaches:
            lines.append(
                f"  {it.id}  {it.item}: " + " ".join(f"{r.paper} {r.q}" for r in hits)
            )
    known = _known_names(records)
    unknown = sorted(
        {
            n
            for it in b.items
            for c in it.match
            for n in (*c.ops, *c.objects, *c.asks, *c.caps)
        }
        - known
    )
    if unknown:
        lines += [
            "",
            "names in the boundary file that no tag uses: " + ", ".join(unknown),
        ]
    return "\n".join(lines)


REPORTS = ("weights", "bookwork", "items")


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    parser.add_argument("report", nargs="?", choices=(*REPORTS, "all"), default="all")
    parser.add_argument("--dir", type=Path, default=TAGS_DIR)
    parser.add_argument("--boundary", type=Path, default=BOUNDARY_FILE)
    args = parser.parse_args(argv)
    records = load(tag_files(args.dir))
    b = load_boundary(args.boundary)
    out = {
        "weights": lambda: report_weights(b, records),
        "bookwork": lambda: report_bookwork(b, records),
        "items": lambda: report_items(b, records),
    }
    chosen = REPORTS if args.report == "all" else (args.report,)
    print("\n\n".join(f"== {name} ==\n\n{out[name]()}" for name in chosen))


if __name__ == "__main__":
    main()
