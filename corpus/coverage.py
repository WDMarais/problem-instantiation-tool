"""
Corpus coverage: which tagged sub-questions, across all the papers in
``docs/corpus-tags/``, the library can already set, and what is left, ranked by marks.

Drafting a paper cold is the exact measure, and it costs an evening a paper. This is
the cheap one. A sub-question's tag names its **object** (what it is about: a cubic,
a loan) and what it **asks** (the roots, the term number), and the built papers
already pair tagged sub-questions with generators. So the pairs are learned from the
NSC papers in ``PAPERS`` and ``DRAFT_PAPERS`` (the tags are NSC's), and every tagged
sub-question whose (object, asks) some built paper fills counts as **covered**, in any
year.

That is an estimate, and it leans optimistic: a pair seen once says a generator can
set *a* question of that shape, not that it prints this year's givens (terms on both
sides, a compounding period), or grades every mark. The **check** section measures
the lean on the papers we have built, where the drafted marks are known.

A sub-question no built paper fills is a **gap**, grouped by object, as one of two
kinds:

- **new ask** — the object is covered for some other ask, so a generator exists to
  extend (a cubic's roots are set, its point of inflection is not);
- **new object** — nothing in the library sets this object yet.

A slot marked ``stand_in`` (``PaperSlot.stand_in``) fills its own paper's marks and
is counted apart. A **given** stand-in sets the source's object and ask on other
givens, which is all a learned pair ever claims, so it teaches its pair as any slot
does. Every other kind (direction, context, object, figure) sets something other
than the source's item, so it teaches the matcher no pair: its sub-question stays
uncovered, and so does every other year's with the same pair, until a generator sets
the real thing.

A built slot that matches no tag (a renumbered block, or one part standing for
several) is listed as **unplaced**: it adds nothing to what is learned.

**groups** is the work plan: one row per object, the unit a build session takes on,
with how often it recurs (papers, last year seen), how much is covered, and on the
papers being drafted, how many marks are drafted only as a STAND-IN (**stand-in**),
and how many undrafted marks are a slot away (**wire**: an existing generator sets
that pair) or need a generator (**build**). It names the template
modules the object's setters live in, which two parallel sessions on the same module
would both edit. ``--object X`` lists one object's sub-questions in full.

Run ``uv run python -m corpus.coverage``, or name one report: ``papers``, ``gaps``,
``check``, ``unplaced``, ``groups``.
"""

from __future__ import annotations

import argparse
import re
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field

from corpus.funnel import Record, _table, load, tag_files
from worksheets.slot_number import SlotNumber

Key = tuple[str | None, str | None]  # (object, asks)

# A static slot (a proof, a fixed passage) sets its sub-question too, without a
# generator; it is learned under this name.
STATIC = "static"

# Questions whose built numbering departs from the paper's wholesale, so a slot's
# number names a different sub-question there: 2025 May/June P2's Euclidean strand
# (the renumbered block pinned in tests/test_paper_skeleton.py). Their slots are
# unplaced rather than matched to whatever shares their number.
RENUMBERED = {"2025_may_p2": {"9", "10", "11"}}

# The stand-in kinds that still set the source's (object, asks), on other givens.
TEACHING_STAND_INS = {"given"}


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
    stand_in: str | None = None  # PaperSlot.stand_in: fills, teaches no pair


@dataclass
class Learned:
    by_key: dict[Key, set[str]] = field(default_factory=lambda: defaultdict(set))
    filled: dict[tuple[str, str], int] = field(
        default_factory=dict
    )  # (paper, q) → marks
    unplaced: list[Filled] = field(default_factory=list)
    built: set[str] = field(default_factory=set)  # tag paper ids
    # (paper, q) → the marks of ``filled`` that a stand-in slot drafts
    stood: dict[tuple[str, str], int] = field(default_factory=dict)


def built_slots(seed: int = 1) -> list[Filled]:
    """Every marked slot of every built paper, at ``seed``. Imported here, not at the
    top, so the tag reports run without the engine."""
    from worksheets.paper import DRAFT_PAPERS, PAPERS, build_paper

    out = []
    for pid, spec in {**PAPERS, **DRAFT_PAPERS}.items():
        if spec.curriculum != "nsc":
            continue  # the tags are the NSC corpus: nothing to place another paper on
        for rs in build_paper(spec, seed=seed):
            if rs.is_stem:
                continue
            setter = rs.slot.problem_id or STATIC
            out.append(
                Filled(
                    tag_paper_id(pid),
                    rs.slot.number,
                    rs.slot.marks,
                    setter,
                    rs.slot.stand_in,
                )
            )
    return out


def learn(records: Sequence[Record], slots: Sequence[Filled]) -> Learned:
    by_paper: dict[str, list[Record]] = defaultdict(list)
    for r in records:
        by_paper[r.paper].append(r)
    out = Learned()
    for s in slots:
        out.built.add(s.paper)
        renumbered = SlotNumber.parse(s.number).question in RENUMBERED.get(s.paper, ())
        hits = (
            []
            if renumbered
            else [r for r in by_paper[s.paper] if _matches(s.number, r.q)]
        )
        if not hits:
            out.unplaced.append(s)
            continue
        if s.stand_in is None or s.stand_in in TEACHING_STAND_INS:
            for r in hits:
                out.by_key[key(r)].add(s.setter)
        # a slot standing for an a/b split fills its parts in tag order, as marks last
        left = s.marks
        for r in hits:
            got = min(left, r.marks)
            out.filled[(s.paper, r.q)] = out.filled.get((s.paper, r.q), 0) + got
            if s.stand_in is not None:
                out.stood[(s.paper, r.q)] = out.stood.get((s.paper, r.q), 0) + got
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


@dataclass
class Group:
    """Everything tagged with one object, across every paper: the unit of work a
    build session takes on."""

    object: str | None
    caps: str = ""
    papers: set[str] = field(default_factory=set)
    marks: int = 0
    covered: int = 0
    setters: set[str] = field(default_factory=set)  # generators that set some ask
    gap_asks: Counter = field(default_factory=Counter)  # uncovered ask → marks
    stand_in: int = 0  # target marks drafted only by a stand-in slot
    wire: int = 0  # target marks undrafted, on a pair the library already sets
    build: int = 0  # target marks undrafted, on a pair it does not

    @property
    def last(self) -> str:
        return max(p.split("_")[0] for p in self.papers)

    @property
    def status(self) -> str:
        if self.covered == self.marks:
            return "built"
        return "extend" if self.covered else "new"


def groups(
    records: Sequence[Record], learned: Learned, targets: Sequence[str] = ()
) -> list[Group]:
    """Tagged sub-questions grouped by object. ``targets`` are the tag ids of papers
    being drafted: on them, the marks the draft leaves empty count as ``wire`` when
    their pair is covered (a slot away) and as ``build`` when it is not. Most target
    work first, then most uncovered marks."""
    out: dict[str | None, Group] = {}
    for r in records:
        g = out.setdefault(r.object, Group(r.object, caps=r.caps))
        g.papers.add(r.paper)
        g.marks += r.marks
        if covered(r, learned):
            g.covered += r.marks
            g.setters |= learned.by_key[key(r)] - {STATIC}
        else:
            g.gap_asks[r.asks] += r.marks
        if r.paper in targets:
            g.stand_in += learned.stood.get((r.paper, r.q), 0)
            todo = r.marks - learned.filled.get((r.paper, r.q), 0)
            if covered(r, learned):
                g.wire += todo
            else:
                g.build += todo
    return sorted(
        out.values(),
        key=lambda g: (
            -(g.stand_in + g.wire + g.build),
            -(g.marks - g.covered),
            str(g.object),
        ),
    )


def report_groups(
    records: Sequence[Record],
    learned: Learned,
    targets: Sequence[str],
    modules: dict[str, str],
    top: int | None,
) -> str:
    """``modules`` maps a problem id to its template's topic module, the file two
    sessions extending the same family would both touch."""
    all_groups = groups(records, learned, targets)
    n_papers = len({r.paper for r in records})
    rows = []
    for g in all_groups[:top]:
        asks = ", ".join(f"{a} {m}" for a, m in g.gap_asks.most_common(2))
        if len(g.gap_asks) > 2:
            asks += f", +{len(g.gap_asks) - 2}"
        mods = sorted({modules[s] for s in g.setters if s in modules})
        rows.append(
            (
                g.object or "(none)",
                g.caps,
                f"{len(g.papers)}/{n_papers}",
                g.last,
                g.marks,
                f"{g.covered / g.marks:.0%}",
                g.stand_in or "",
                g.wire or "",
                g.build or "",
                g.status,
                asks,
                ", ".join(mods),
            )
        )
    status = Counter()
    for g in all_groups:
        status[g.status] += 1
    return (
        f"{len(all_groups)} objects: {status['built']} built, {status['extend']} to "
        f"extend, {status['new']} new. Targets: {', '.join(targets) or 'none'}; "
        f"{sum(g.stand_in for g in all_groups)} drafted only as stand-ins, "
        f"{sum(g.wire for g in all_groups)} marks to wire, "
        f"{sum(g.build for g in all_groups)} to build. A wire mark's pair is set "
        "somewhere, not necessarily with this paper's givens: check with --object\n\n"
        + _table(
            rows,
            (
                "object",
                "caps",
                "papers",
                "last",
                "marks",
                "covered",
                "stand-in",
                "wire",
                "build",
                "status",
                "uncovered asks (marks)",
                "setters' modules",
            ),
            left=(0, 1, 9, 10, 11),
        )
    )


def report_group(
    records: Sequence[Record], learned: Learned, targets: Sequence[str], obj: str
) -> str:
    """One object in full: its setters and every tagged sub-question, marked
    covered or not, and drafted or not on a target paper."""
    rs = [r for r in records if r.object == obj]
    if not rs:
        raise UnknownObjectError(f"no sub-question is tagged with object {obj!r}")
    setters = sorted(set().union(*(learned.by_key.get(key(r), set()) for r in rs)))
    lines = [f"{obj}: setters {', '.join(setters) or 'none'}", ""]
    for r in sorted(rs, key=lambda r: (r.paper, r.q)):
        mark = "covered" if covered(r, learned) else "GAP"
        draft = ""
        if r.paper in targets:
            draft = f"  drafted {learned.filled.get((r.paper, r.q), 0)}/{r.marks}"
            if (r.paper, r.q) in learned.stood:
                draft += " (stand-in)"
        lines.append(f"  {r.paper} {r.q:7} {r.marks:2}  {r.asks}  [{mark}]{draft}")
    return "\n".join(lines)


class UnknownObjectError(LookupError):
    """No tagged sub-question names this object."""


def draft_targets() -> list[str]:
    """The tag ids of the papers being drafted (``DRAFT_PAPERS``)."""
    from worksheets.paper import DRAFT_PAPERS

    return [tag_paper_id(p) for p in DRAFT_PAPERS]


def template_modules() -> dict[str, str]:
    """Each registered problem's template module, by its last name."""
    from worksheets.generate import PROBLEMS

    return {
        pid: e.template.__module__.rsplit(".", 1)[-1] for pid, e in PROBLEMS.items()
    }


def report_unplaced(learned: Learned) -> str:
    if not learned.unplaced:
        return "every built slot matches a tag"
    rows = [(s.paper, s.number, s.marks, s.setter) for s in learned.unplaced]
    return (
        f"{len(rows)} built slots match no tagged sub-question; they teach the "
        "matcher nothing\n\n"
        + _table(rows, ("paper", "slot", "marks", "setter"), left=(0, 1, 3))
    )


REPORTS = ("papers", "gaps", "check", "unplaced", "groups")


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[1].strip())
    parser.add_argument("report", nargs="?", choices=(*REPORTS, "all"), default="all")
    parser.add_argument(
        "--top", type=int, default=None, help="gaps, groups: only the first N"
    )
    parser.add_argument("--seed", type=int, default=1, help="the built papers' seed")
    parser.add_argument(
        "--target",
        nargs="*",
        default=None,
        help="groups: tag ids of the papers being drafted (default: DRAFT_PAPERS)",
    )
    parser.add_argument("--object", help="groups: one object in full")
    args = parser.parse_args(argv)
    records = load(tag_files())
    learned = learn(records, built_slots(args.seed))
    targets = draft_targets() if args.target is None else args.target
    out = {
        "papers": lambda: report_papers(records, learned),
        "gaps": lambda: report_gaps(records, learned, args.top),
        "check": lambda: report_check(records, learned),
        "unplaced": lambda: report_unplaced(learned),
        "groups": lambda: (
            report_group(records, learned, targets, args.object)
            if args.object
            else report_groups(records, learned, targets, template_modules(), args.top)
        ),
    }
    chosen = REPORTS if args.report == "all" else (args.report,)
    print("\n\n".join(f"== {name} ==\n\n{out[name]()}" for name in chosen))


if __name__ == "__main__":
    main()
