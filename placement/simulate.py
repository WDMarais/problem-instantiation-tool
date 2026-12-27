"""
Simulated students for the placement: each knows a given set of nodes, and answers the
real items (``placement.probes.question``) with typed values that the real grader marks.

A student does a move right when they know its node, and otherwise types a wrong value.
``slip`` is the chance of getting a known move wrong anyway. ``srs.simulate`` has the
other kind of student, whose chances change as they practise.

``uv run python -m placement.simulate [--students N] [--slip P] [--tries N]`` prints how
long placements run and how far their profiles are from the truth.
"""

from __future__ import annotations

import argparse
import random
from collections.abc import Callable
from dataclasses import dataclass, field

from content.graph import Graph
from content.graph.algebra import ALGEBRA
from placement.probes import Question, askable, question
from placement.search import (
    CREDITED,
    MISSED,
    PASSED,
    Answer,
    Profile,
    next_node,
    profile,
)
from srs.simulate import wrong


@dataclass
class Student:
    """Knows the nodes in ``knows``, and slips on a known one with chance ``slip``."""

    knows: frozenset[str]
    slip: float = 0.0
    rng: random.Random = field(default_factory=lambda: random.Random(0))

    def does(self, node: str) -> bool:
        return node in self.knows and self.rng.random() >= self.slip

    def types(self, q: Question) -> dict:
        """The values they type for the question."""
        right = q.item.expected()
        if self.does(q.node):
            return right
        return {name: wrong(v, v) for name, v in right.items()}


def knows_some(graph: Graph, share: float, rng: random.Random) -> frozenset[str]:
    """A set of nodes a student could know: each with chance ``share``, once they know
    everything it requires."""
    known: set[str] = set()
    for n in graph.order():
        if graph.nodes[n].requires.keys() <= known and rng.random() < share:
            known.add(n)
    return frozenset(known)


def place(
    does: Callable[[str, int], bool],
    graph: Graph = ALGEBRA,
    nodes: frozenset[str] | None = None,
    tries: int = 1,
) -> Profile:
    """A whole placement. ``does(node, nth)`` says how the ``nth`` item on a node went;
    ``nodes`` are the ones that can be asked (default: those with items)."""
    nodes = askable() if nodes is None else nodes
    prof = profile(graph, ())
    while (node := next_node(prof, nodes, tries)) is not None:
        nth = sum(a.node == node for a in prof.answers)
        prof = profile(graph, (*prof.answers, Answer(node, does(node, nth))))
    return prof


def place_on_items(student: Student, seed: int, tries: int = 1) -> Profile:
    """A whole placement on real items, graded."""

    def does(node: str, nth: int) -> bool:
        q = question(node, seed, nth)
        return q.passed(student.types(q))

    return place(does, tries=tries)


def report(students: int, slip: float, tries: int) -> str:
    """Placements by how much of the cluster the student knows, on the graph alone (no
    items drawn): the mean of each count per student."""
    lines = [
        f"{students} students a row, slip {slip}, tries {tries}, "
        f"{len(askable())} of {len(ALGEBRA.nodes)} nodes askable",
        "",
        "| knows | asked | most asked | passed | credited | missed "
        "| known but missed | credited but not known |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for share in (0.0, 0.5, 0.8, 0.95, 1.0):
        rng = random.Random(f"{share}|{slip}|{tries}")
        rows = []
        for _ in range(students):
            s = Student(knows_some(ALGEBRA, share, rng), slip, rng)
            p = place(lambda node, _nth: s.does(node), tries=tries)
            missed, credited = set(p.having(MISSED)), set(p.having(CREDITED))
            rows.append(
                (
                    len(p.answers),
                    len(p.having(PASSED)),
                    len(credited),
                    len(missed),
                    len(missed & s.knows),
                    len(credited - s.knows),
                )
            )
        asked, *rest = (sum(c) / students for c in zip(*rows))
        most = max(r[0] for r in rows)
        cells = [f"{share:.0%}", f"{asked:.1f}", str(most), *(f"{v:.1f}" for v in rest)]
        lines.append(f"| {' | '.join(cells)} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--students", type=int, default=200)
    ap.add_argument("--slip", type=float, default=0.0)
    ap.add_argument("--tries", type=int, default=1)
    args = ap.parse_args()
    print(report(args.students, args.slip, args.tries), end="")


if __name__ == "__main__":
    main()
