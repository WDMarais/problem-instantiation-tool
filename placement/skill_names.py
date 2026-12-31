"""
What a result record's ``skill`` is called on the report, and its topic.

A record (demo/static/results.js) names what was done by an id: ``node:<id>``, a move on
a prerequisite graph, or ``part:<problem_id>`` / ``part:<problem_id>/<key>``, a whole
exam question or one of its parts. An id is never widened: a question got right is not
recorded as the moves in its method.

A question goes by its plain name (``placement.question_names``), or by the paper's slot
title (``PaperSlot.topic``) if it has none yet. Its parts share that name; the report
tells them apart by the question number in ``from``.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from functools import partial

from content.graph import Graph
from content.graph.algebra import ALGEBRA
from content.graph.sequences import SEQUENCES
from placement.question_names import QUESTION_NAMES
from problem_instantiation_tool.exceptions import ProblemEngineError
from worksheets.generate import PROBLEMS
from worksheets.paper import PaperSpec, RenderedSlot


class UnnamedTopicError(ProblemEngineError):
    """A template module has no topic title here, so its questions can't be grouped
    on the report."""


TOPICS: dict[str, str] = {
    "algebra": "Algebra",
    "exponents": "Algebra",
    "number": "Number",
    "sequences": "Sequences and series",
    "sequences_practice": "Sequences and series",
    "logs_practice": "Functions and graphs",
    "inverses": "Functions and graphs",
    "hyperbolas": "Functions and graphs",
    "function_kinds": "Functions and graphs",
    "functions": "Functions and graphs",
    "finance": "Finance",
    "calculus": "Calculus",
    "probability": "Probability",
    "statistics": "Statistics",
    "analytic_geometry": "Analytical geometry",
    "trigonometry": "Trigonometry",
    "euclidean_geometry": "Euclidean geometry",
    "physics": "Physics",
    "physics_explain": "Physics",
    "physics_recall": "Physics",
    "physics_motion": "Physics",
    "physics_draw": "Physics",
}
"""Each template module's topic, in the order the report lists them."""

GRAPHS: dict[str, Graph] = {"Algebra": ALGEBRA, "Sequences and series": SEQUENCES}
"""The prerequisite graph of each topic that has one."""


def topic_of(problem_id: str) -> str:
    """The topic a problem is listed under."""
    template = PROBLEMS[problem_id].template
    while isinstance(template, partial):
        template = template.func
    module = template.__module__.rpartition(".")[2]
    if module not in TOPICS:
        raise UnnamedTopicError(f"{problem_id}: no topic title for templates.{module}")
    return TOPICS[module]


def _part_id(rs: RenderedSlot) -> str:
    skill = f"part:{rs.slot.problem_id}"
    # a record's ids are plain letters, digits and a little punctuation: AA' has a prime
    return f"{skill}/{rs.part.replace(chr(39), '-prime')}" if rs.part else skill


def paper_skills(rendered: Iterable[RenderedSlot]) -> dict[str, str]:
    """The skill id of each marked line of a built paper, by its printed number. A
    static question tests nothing we have a name for, so it has none."""
    return {
        rs.slot.number: _part_id(rs)
        for rs in rendered
        if not rs.is_stem and rs.slot.problem_id is not None
    }


def names(papers: Mapping[str, PaperSpec]) -> dict[str, tuple[str, str]]:
    """(name, topic) of every skill a record can hold: the graphs' moves, and the
    questions of these ``papers`` (an id without its part key)."""
    out = {
        f"node:{n.id}": (n.does[0].upper() + n.does[1:], topic)
        for topic, graph in GRAPHS.items()
        for n in graph.nodes.values()
    }
    for spec in papers.values():
        for slot in spec.slots:
            pid = slot.problem_id
            if pid is not None and f"part:{pid}" not in out:
                title = slot.topic.replace(" (hand-marked)", "")
                name = QUESTION_NAMES.get(pid, title)
                out[f"part:{pid}"] = (name, topic_of(pid))
    return out
