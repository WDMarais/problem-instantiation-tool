"""
The prerequisite graph: which moves a move can't be done without, and, kept apart, how
moves attach to each other.

Built top-down from the Gr 12 papers. The top nodes are the ops the corpus tags name
(``docs/corpus-tags/``), since those are what the memos pay for. A lower node is in the
graph only because some node above it needs it or attaches to it, and the edge says why.
Grade 10 definitions that no Gr 12 move needs stay out, however standard they are.

Two relations, never mixed:

- ``requires`` (a precondition). A requires-edge B → A exists only if every way of doing
  B contains A as a step, or B is defined in terms of A. "B's instances can contain A"
  is not enough: what kind of number a draw has (negatives, fractions, surds, decimals)
  is an axis of the probes, not a node, or arithmetic would sit under everything.
  Placement reads only this: a pass on B credits ``below(B)``; a miss sends the search
  down B's edges.
- ``attached`` (an attachment): related moves you can walk between, in either direction
  and starting anywhere, with no order implied. Cycles are fine. One of ``KINDS``. For
  teaching, interleaving and cueing intuitions; never for credit or diagnosis.

A node is a move a student makes ("multiply out (ax + b)(cx + d)"), not a syllabus
topic. ``caps_grade`` is a tag (where a teacher would first teach it), not the reason a
node exists. It is our reading of CAPS, not yet checked against the CAPS documents.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from problem_instantiation_tool.exceptions import ProblemEngineError


class GraphError(ProblemEngineError):
    """The graph doesn't hold together: an edge or attachment to a node that doesn't
    exist, two nodes with one id, a cycle of requires, or an unknown attachment kind."""


KINDS = frozenset({"inverse_of", "deeper_iteration_of", "same_idea", "special_case_of"})
"""The kinds of attachment. ``inverse_of`` and ``same_idea`` read both ways; record
them on one side only."""


@dataclass(frozen=True)
class Attachment:
    """``kind`` (one of ``KINDS``) of ``target``, and why, in a phrase."""

    kind: str
    target: str
    why: str


@dataclass(frozen=True)
class Node:
    """One move. ``requires`` maps each node this one can't be done without to why
    (the edge's reason, in a phrase). ``attached`` are its attachments, which no
    inference reads. ``probes`` are problem ids whose memo has a step that is this
    move, so an item can be drawn to test it."""

    id: str
    does: str
    requires: dict[str, str] = field(default_factory=dict)
    attached: tuple[Attachment, ...] = ()
    caps_grade: int | None = None
    probes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Graph:
    """A cluster's nodes, by id, checked on construction: every edge lands on a node,
    ids are unique, and there is no cycle."""

    name: str
    nodes: dict[str, Node]

    @classmethod
    def of(cls, name: str, nodes: list[Node]) -> Graph:
        by_id: dict[str, Node] = {}
        for n in nodes:
            if n.id in by_id:
                raise GraphError(f"{name}: two nodes are called {n.id!r}")
            by_id[n.id] = n
        for n in nodes:
            for r in n.requires:
                if r not in by_id:
                    raise GraphError(
                        f"{name}: {n.id!r} requires {r!r}, which is no node"
                    )
                if r == n.id:
                    raise GraphError(f"{name}: {n.id!r} requires itself")
            seen: set[tuple[str, str]] = set()
            for a in n.attached:
                if a.kind not in KINDS:
                    raise GraphError(
                        f"{name}: {n.id!r} has an attachment of kind {a.kind!r}"
                    )
                if a.target not in by_id:
                    raise GraphError(
                        f"{name}: {n.id!r} attaches to {a.target!r}, which is no node"
                    )
                if a.target == n.id:
                    raise GraphError(f"{name}: {n.id!r} attaches to itself")
                if (a.kind, a.target) in seen:
                    raise GraphError(
                        f"{name}: {n.id!r} has {a.kind} {a.target!r} twice"
                    )
                seen.add((a.kind, a.target))
        g = cls(name, by_id)
        g.order()  # raises on a cycle
        return g

    def below(self, node_id: str) -> frozenset[str]:
        """Every node ``node_id`` requires, directly or through others: what a pass on
        it credits."""
        seen: set[str] = set()
        stack = list(self.nodes[node_id].requires)
        while stack:
            r = stack.pop()
            if r not in seen:
                seen.add(r)
                stack.extend(self.nodes[r].requires)
        return frozenset(seen)

    def needed_by(self, node_id: str) -> frozenset[str]:
        """The nodes that require ``node_id`` directly."""
        return frozenset(n.id for n in self.nodes.values() if node_id in n.requires)

    def attached_to(self, node_id: str) -> frozenset[str]:
        """The nodes ``node_id`` attaches to, or that attach to it, of any kind."""
        out = {a.target for a in self.nodes[node_id].attached}
        out |= {
            n.id
            for n in self.nodes.values()
            if any(a.target == node_id for a in n.attached)
        }
        return frozenset(out)

    def order(self) -> list[str]:
        """The ids, each after everything it requires (a topological order, ties by
        id so the order is stable)."""
        done: list[str] = []
        state: dict[str, str] = {}

        def visit(i: str, path: tuple[str, ...]) -> None:
            if state.get(i) == "done":
                return
            if state.get(i) == "open":
                loop = " → ".join(path[path.index(i) :] + (i,))
                raise GraphError(f"{self.name}: a cycle, {loop}")
            state[i] = "open"
            for r in sorted(self.nodes[i].requires):
                visit(r, path + (i,))
            state[i] = "done"
            done.append(i)

        for i in sorted(self.nodes):
            visit(i, ())
        return done
