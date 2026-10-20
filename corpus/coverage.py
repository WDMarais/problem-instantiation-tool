"""
Corpus coverage: which tagged sub-questions, across all the papers in
``docs/corpus-tags/``, the library can already set, and what is left, ranked by marks.

Drafting a paper cold is the exact measure, and it costs an evening a paper. This is
the cheap one. A sub-question's tag names its **object** (what it is about: a cubic,
a loan) and what it **asks** (the roots, the term number), and the built papers
already pair tagged sub-questions with generators. So the pairs are learned from the
papers in ``PAPERS`` and ``DRAFT_PAPERS``, and every tagged sub-question whose
(object, asks) some built paper fills counts as **covered**, in any year.

That is an estimate, and it leans optimistic: a pair seen once says a generator can
set *a* question of that shape, not that it prints this year's givens (terms on both
sides, a compounding period), or grades every mark. The **check** section measures
the lean on the papers we have built, where the drafted marks are known.

A sub-question no built paper fills is a **gap**, grouped by object, as one of two
kinds:

- **new ask** — the object is covered for some other ask, so a generator exists to
  extend (a cubic's roots are set, its point of inflection is not);
- **new object** — nothing in the library sets this object yet.

A built slot that matches no tag (a renumbered block, or one part standing for
several) is listed as **unplaced**: it adds nothing to what is learned.

Run ``uv run python -m corpus.coverage``, or name one report: ``papers``, ``gaps``,
``check``, ``unplaced``.
"""

from __future__ import annotations

import argparse
import re
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field

from corpus.funnel import Record, _table, load, tag_files

Key = tuple[str | None, str | None]  # (object, asks)

# A static slot (a proof, a fixed passage) sets its sub-question too, without a
# generator; it is learned under this name.
STATIC = "static"

# Questions whose built numbering departs from the paper's wholesale, so a slot's
# number names a different sub-question there: 2025 May/June P2's Euclidean strand
# (the renumbered block pinned in tests/test_paper_skeleton.py). Their slots are
# unplaced rather than matched to whatever shares their number.
RENUMBERED = {"2025_may_p2": {"9", "10", "11"}}


def key(r: Record) -> Key:
    return (r.object, r.asks)


def tag_paper_id(paper_id: str) -> str:
    """The tag files' name for a built paper: ``2025_mj_p1`` is ``2025_may_p1``."""
    return paper_id.replace("_mj_", "_may_")


def _matches(number: str, q: str) -> bool:
    """A slot numbered ``2.2.1`` sets the tagged ``2.2.1``, and ``2.2.1a`` and
    ``2.2.1b`` when the memo splits a part the paper prints as one. A part the
    paper prints lettered, ``6.2.2(a)``, is tagged ``6.2.2a``."""
    number = re.sub(r"\(([a-z])\)$", r"\1", number)
    return q == number or bool(re.fullmatch(re.escape(number) + r"[a-z]", q))


@dataclass(frozen=True)
class Filled:
    """One built slot, as the matcher sees it."""

    paper: str  # tag paper id
    number: str
    marks: int
    setter: str  # problem id, or STATIC


@dataclass
class Learned:
    by_key: dict[Key, set[str]] = field(default_factory=lambda: defaultdict(set))
    filled: dict[tuple[str, str], int] = field(
        default_factory=dict
    )  # (paper, q) → marks
    unplaced: list[Filled] = field(default_factory=list)
    built: set[str] = field(default_factory=set)  # tag paper ids


def built_slots(seed: int = 1) -> list[Filled]:
    """Every marked slot of every built paper, at ``seed``. Imported here, not at the
    top, so the tag reports run without the engine."""
    from worksheets.paper import DRAFT_PAPERS, PAPERS, build_paper

    out = []
    for pid, spec in {**PAPERS, **DRAFT_PAPERS}.items():
        for rs in build_paper(spec, seed=seed):
            if rs.is_stem:
                continue
            setter = rs.slot.problem_id or STATIC
            out.append(Filled(tag_paper_id(pid), rs.slot.number, rs.slot.marks, setter))
    return out


def learn(records: Sequence[Record], slots: Sequence[Filled]) -> Learned:
    by_paper: dict[str, list[Record]] = defaultdict(list)
    for r in records:
        by_paper[r.paper].append(r)
    out = Learned()
    for s in slots:
        out.built.add(s.paper)
        renumbered = s.number.split(".")[0] in RENUMBERED.get(s.paper, ())
        hits = (
            []
            if renumbered
            else [r for r in by_paper[s.paper] if _matches(s.number, r.q)]
        )
        if not hits:
            out.unplaced.append(s)
            continue
        for r in hits:
            out.by_key[key(r)].add(s.setter)
        # a slot standing for an a/b split fills its parts in tag order, as marks last
        left = s.marks
        for r in hits:
            got = min(left, r.marks)
            out.filled[(s.paper, r.q)] = out.filled.get((s.paper, r.q), 0) + got
            left -= got
    return out


def covered(r: Record, learned: Learned) -> bool:
    return key(r) in learned.by_key


# --- reports --------------------------------------------------------------------


def report_papers(records: Sequence[Record], learned: Learned) -> str:
    total, cov = Counter(), Counter()
    for r in records:
        total[r.paper] += r.marks
        if covered(r, learned):
            cov[r.paper] += r.marks
    drafted = Counter()
    for (p, _), m in learned.filled.items():
        drafted[p] += m
    rows = [
        (
            p,
            cov[p],
            f"{cov[p] / total[p]:.0%}",
            drafted[p] if p in learned.built else "",
        )
        for p in sorted(total)
    ]
    all_cov, all_tot = sum(cov.values()), sum(total.values())
    rows.append(("all", all_cov, f"{all_cov / all_tot:.0%}", ""))
    return (
        f"{len(learned.by_key)} (object, asks) pairs learned from "
        f"{len(learned.built)} built papers\n\n"
        + _table(rows, ("paper", "covered", "of 150", "drafted"))
    )


@dataclass
class Gap:
    object: str | None
    marks: int = 0
    parts: int = 0
    papers: set[str] = field(default_factory=set)
    asks: Counter = field(default_factory=Counter)  # ask → marks
    caps: str = ""


def gaps(records: Sequence[Record], learned: Learned) -> list[Gap]:
    """Uncovered sub-questions grouped by object, most marks first."""
    out: dict[str | None, Gap] = {}
    for r in records:
        if covered(r, learned):
            continue
        g = out.setdefault(r.object, Gap(r.object, caps=r.caps))
        g.marks += r.marks
        g.parts += 1
        g.papers.add(r.paper)
        g.asks[r.asks] += r.marks
    return sorted(out.values(), key=lambda g: (-g.marks, str(g.object)))


def report_gaps(records: Sequence[Record], learned: Learned, top: int | None) -> str:
    known = {o for o, _ in learned.by_key}
    all_gaps = gaps(records, learned)
    total = sum(r.marks for r in records)
    rows = []
    for g in all_gaps[:top]:
        asks = ", ".join(f"{a} {m}" for a, m in g.asks.most_common(3))
        if len(g.asks) > 3:
            asks += f", +{len(g.asks) - 3}"
        rows.append(
            (
                g.object or "(none)",
                g.caps,
                g.marks,
                f"{g.marks / total:.1%}",
                g.parts,
                len(g.papers),
                "new ask" if g.object in known else "new object",
                asks,
            )
        )
    by_caps: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for r in records:
        by_caps[r.caps][1] += r.marks
        if not covered(r, learned):
            by_caps[r.caps][0] += r.marks
    caps_rows = [
        (c, gap, tot, f"{1 - gap / tot:.0%}")
        for c, (gap, tot) in sorted(by_caps.items(), key=lambda kv: -kv[1][0])
    ]
    gap_marks = sum(g.marks for g in all_gaps)
    by_kind = Counter()
    for g in all_gaps:
        by_kind["new ask" if g.object in known else "new object"] += g.marks
    return (
        f"{gap_marks} of {total} marks uncovered: {by_kind['new ask']} on objects the "
        f"library sets for some other ask, {by_kind['new object']} on new objects\n\n"
        + _table(caps_rows, ("caps topic", "uncovered", "of", "covered"))
        + "\n\n"
        + _table(
            rows,
            (
                "object",
                "caps",
                "marks",
                "share",
                "parts",
                "papers",
                "kind",
                "asks (marks)",
            ),
            left=(0, 1, 6, 7),
        )
    )


def report_check(records: Sequence[Record], learned: Learned) -> str:
    """On the built papers: what the matcher calls covered but the draft leaves
    empty (an easy win, or a match too loose), and the reverse (a slot's pair that
    only it fills, so nothing else in the corpus is counted for it)."""
    by_q = {(r.paper, r.q): r for r in records}
    loose = [
        r
        for r in records
        if r.paper in learned.built
        and covered(r, learned)
        and (r.paper, r.q) not in learned.filled
    ]
    lines = [
        f"covered by the matcher, empty in the draft ({len(loose)} parts, "
        f"{sum(r.marks for r in loose)} marks):"
    ]
    lines += [
        f"  {r.paper} {r.q} ({r.marks}): {r.object} / {r.asks} ← "
        f"{', '.join(sorted(learned.by_key[key(r)]))}"
        for r in loose
    ]
    drafted = {k for k in learned.filled}
    unmarked = sorted(
        (p, q) for p, q in drafted if learned.filled[(p, q)] < by_q[(p, q)].marks
    )
    lines.append(f"\ndrafted for fewer marks than the tag ({len(unmarked)}):")
    lines += [
        f"  {p} {q}: {learned.filled[(p, q)]} of {by_q[(p, q)].marks}"
        for p, q in unmarked
    ]
    return "\n".join(lines)


def report_unplaced(learned: Learned) -> str:
    if not learned.unplaced:
        return "every built slot matches a tag"
    rows = [(s.paper, s.number, s.marks, s.setter) for s in learned.unplaced]
    return (
        f"{len(rows)} built slots match no tagged sub-question; they teach the "
        "matcher nothing\n\n"
        + _table(rows, ("paper", "slot", "marks", "setter"), left=(0, 1, 3))
    )


REPORTS = ("papers", "gaps", "check", "unplaced")


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[1].strip())
    parser.add_argument("report", nargs="?", choices=(*REPORTS, "all"), default="all")
    parser.add_argument("--top", type=int, default=None, help="gaps: only the first N")
    parser.add_argument("--seed", type=int, default=1, help="the built papers' seed")
    args = parser.parse_args(argv)
    records = load(tag_files())
    learned = learn(records, built_slots(args.seed))
    out = {
        "papers": lambda: report_papers(records, learned),
        "gaps": lambda: report_gaps(records, learned, args.top),
        "check": lambda: report_check(records, learned),
        "unplaced": lambda: report_unplaced(learned),
    }
    chosen = REPORTS if args.report == "all" else (args.report,)
    print("\n\n".join(f"== {name} ==\n\n{out[name]()}" for name in chosen))


if __name__ == "__main__":
    main()
