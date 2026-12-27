"""
The placement search: which node to ask next, and what the answers so far say about
every node.

The profile has three states, and a node with none of them has not been reached:

- ``PASSED``: asked, and done right. One right answer is enough: answers are typed, so
  a guess is unlikely to be one.
- ``MISSED``: asked, and not done right.
- ``CREDITED``: not asked; a node that can't be done without it was passed. Kept apart
  from ``PASSED``, with the passes it rests on (``Entry.because``), so a scheduler can
  trust it less.

What a student did outranks what we infer: a node with an answer is never ``CREDITED``.

The search starts at the node with the most under it. A pass credits everything below.
A miss drops to what that node requires. A node that requires a missed one is not asked:
by the graph's rule every way of doing it contains the missed move, so
``Profile.blocked_by`` names what is in the way instead.

Everything is computed from the list of answers, so the caller keeps only that (in a
link, on the device) and can stop at any point with a true, if partial, profile. Nothing
here draws an item, reads a clock or knows of a page.

Placement test, step 4 (board: placement-test.md).
"""

from __future__ import annotations

from collections.abc import Collection, Iterable
from dataclasses import dataclass

from content.graph import Graph
from problem_instantiation_tool.exceptions import ProblemEngineError

PASSED = "passed"
MISSED = "missed"
CREDITED = "credited"


class PlacementError(ProblemEngineError):
    """The search was given something that can't be placed: a node the graph doesn't
    have, or fewer than one try per node."""


@dataclass(frozen=True)
class Answer:
    """How one item on ``node`` went. ``scaffolded``: the form of the answer was given
    (``k( )( )``), so a pass is weaker evidence."""

    node: str
    passed: bool
    scaffolded: bool = False


@dataclass(frozen=True)
class Entry:
    """A node's ``state``. For ``CREDITED``, ``because`` holds the passed nodes above it
    that the credit rests on. ``scaffolded``: every pass behind this state had the
    form given (always false for ``MISSED``)."""

    state: str
    because: tuple[str, ...] = ()
    scaffolded: bool = False


@dataclass(frozen=True)
class Profile:
    """What ``answers``, in the order given, say about ``graph``'s nodes. ``entries``
    has the nodes with a state, in the graph's own order."""

    graph: Graph
    answers: tuple[Answer, ...]
    entries: dict[str, Entry]

    def state(self, node: str) -> str | None:
        """``PASSED``, ``MISSED``, ``CREDITED``, or None for a node not reached."""
        _known(self.graph, [node])
        return self.entries[node].state if node in self.entries else None

    def having(self, state: str) -> tuple[str, ...]:
        """The nodes in ``state``, in the graph's order."""
        return tuple(n for n, e in self.entries.items() if e.state == state)

    def blocked_by(self, node: str) -> frozenset[str]:
        """The missed nodes that ``node`` can't be done without."""
        _known(self.graph, [node])
        return self.graph.below(node) & set(self.having(MISSED))

    def gaps(self) -> tuple[str, ...]:
        """Where to start: the missed nodes with no missed node under them."""
        return tuple(n for n in self.having(MISSED) if not self.blocked_by(n))


def _known(graph: Graph, nodes: Iterable[str]) -> None:
    unknown = sorted(set(nodes) - set(graph.nodes))
    if unknown:
        raise PlacementError(f"{graph.name} has no node {', '.join(unknown)}")


def profile(graph: Graph, answers: Iterable[Answer]) -> Profile:
    """The profile the answers give. A node's latest answer is the one that counts."""
    answers = tuple(answers)
    _known(graph, (a.node for a in answers))
    latest = {a.node: a for a in answers}
    passed = [n for n in graph.nodes if n in latest and latest[n].passed]
    below = {p: graph.below(p) for p in passed}
    entries = {}
    for n in graph.nodes:
        if n in latest:
            a = latest[n]
            entries[n] = Entry(
                PASSED if a.passed else MISSED, scaffolded=a.passed and a.scaffolded
            )
        elif because := tuple(p for p in passed if n in below[p]):
            entries[n] = Entry(
                CREDITED, because, all(latest[p].scaffolded for p in because)
            )
    return Profile(graph, answers, entries)


def next_node(prof: Profile, askable: Collection[str], tries: int = 1) -> str | None:
    """The node to ask next, or None when no answer to an ``askable`` node would add
    anything. ``askable`` are the nodes there are items for; the others can only be
    credited, and the search looks through them to what they require.

    ``tries`` is how many misses it takes to settle a node as missed. With 2, a slip
    gets a second item before the search acts on it."""
    if tries < 1:
        raise PlacementError(f"{tries} tries per node: at least 1 is needed")
    graph = prof.graph
    _known(graph, askable)
    missed = set(prof.having(MISSED))
    for n in graph.nodes:
        if n in missed and n in askable:
            if sum(a.node == n and not a.passed for a in prof.answers) < tries:
                return n
    below = {n: graph.below(n) for n in graph.nodes}
    unsettled = [
        n
        for n in graph.nodes
        if n in askable and n not in prof.entries and not below[n] & missed
    ]
    under_a_miss = set().union(*(below[m] for m in missed))
    pool = [n for n in unsettled if n in under_a_miss] or unsettled
    if not pool:
        return None
    # the most still to learn from a pass; a node has more under it than anything
    # below it does, so this never asks a node before one in the pool that would
    # credit it. Ties go to the graph's order (heaviest in the papers first).
    return max(pool, key=lambda n: len(below[n] - prof.entries.keys()))
