"""
Sequences & series: five solving problems with the type word withheld ("the sequence",
not "the arithmetic sequence"), so the student tells the type before choosing a method.

Same generators and verifiers as the labelled problems; only the instruction changes (a
``labeled=False`` template). The models are the labelled ones with that first decision
in front.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable

from content.problems import arithmetic_sequence as arith
from content.problems import geometric_sequence as geo
from content.problems import quadratic_sequence as quad
from content.steps import sequences
from problem_instantiation_tool.model import Move, ProblemModel
from problem_instantiation_tool.schemas import Problem

OPS = sequences.OPS


def _unlabeled_variant(problem: Problem, new_id: str) -> Problem:
    return Problem(
        id=new_id,
        type_id=problem.type_id,
        name=f"{problem.name} (type unlabelled)",
        artifact_type=problem.artifact_type,
        problem_spec=problem.problem_spec,
        verifier_spec=problem.verifier_spec,
    )


arith_nth_unlabeled = _unlabeled_variant(
    arith.nth_term_formula, "arith_seq_nth_term_unlabeled"
)
geo_nth_unlabeled = _unlabeled_variant(
    geo.nth_term_formula, "geo_seq_nth_term_unlabeled"
)
arith_find_term_unlabeled = _unlabeled_variant(
    arith.find_term, "arith_seq_find_term_unlabeled"
)
geo_find_term_unlabeled = _unlabeled_variant(
    geo.find_term, "geo_seq_find_term_unlabeled"
)
quad_nth_unlabeled = _unlabeled_variant(
    quad.nth_term_formula, "quad_seq_nth_term_unlabeled"
)


def _told_apart(
    problem: Problem, labeled: Callable[[dict], ProblemModel], p: dict, kind: str
) -> ProblemModel:
    """The labelled model under this id, its one ask starting with the type."""
    m = labeled(p)
    (ask,) = m.asks
    first = Move("type_of", {"terms": "terms"}, {"type": kind})
    ask = dataclasses.replace(ask, moves=(first, *ask.moves))
    return dataclasses.replace(m, problem_id=problem.id, asks=(ask,))


def arith_nth_model(p: dict) -> ProblemModel:
    return _told_apart(arith_nth_unlabeled, arith.nth_term_model, p, "arithmetic")


def geo_nth_model(p: dict) -> ProblemModel:
    return _told_apart(geo_nth_unlabeled, geo.nth_term_model, p, "geometric")


def arith_find_term_model(p: dict) -> ProblemModel:
    return _told_apart(
        arith_find_term_unlabeled, arith.find_term_model, p, "arithmetic"
    )


def geo_find_term_model(p: dict) -> ProblemModel:
    return _told_apart(geo_find_term_unlabeled, geo.find_term_model, p, "geometric")


def quad_nth_model(p: dict) -> ProblemModel:
    return _told_apart(quad_nth_unlabeled, quad.nth_term_model, p, "quadratic")
