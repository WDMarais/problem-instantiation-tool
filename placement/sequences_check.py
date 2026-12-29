"""
The sequences check: seven short questions, about 20 minutes (a target, not measured),
and for each move of the sequences graph one of three answers: right, missed, or not
sure yet. ``placement.sequences_page`` is its page.

Unlike the algebra check (``placement.estimate``) it estimates no marks. It asks for the
lines of the working, not only the answer, so one question tests several moves and a
miss says where it was. Each line is marked on the student's own earlier lines
(``model.check``), so one slip is one miss.

"Not sure yet" (``UNSURE``) is what we say whenever a line doesn't settle the move:

- it was left blank or skipped, or not asked;
- it is wrong, but so was (or is blank) a line above it, and we can't work out what this
  line should have been from what was typed;
- two questions asked the move and it went both ways.

A move that can't be done without one that was right is credited (``Said.credited``) and
shown as right with that said; it is never kept as a result.

The state is the seed and a letter per line so far, so it fits in the page's form.
Nothing here knows of a page or a student. Board: parallel-run-11.md, R.
"""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from typing import Any

from content.graph.sequences import SEQUENCES
from content.model_catalogue import MODELS
from placement.next_lines import NextLines, grade, next_lines
from placement.probes import in_scope
from problem_instantiation_tool.exceptions import ProblemEngineError
from worksheets.variants import variant

RIGHT = "right"
MISSED = "missed"
UNSURE = "unsure"

LETTERS = {RIGHT: "r", MISSED: "m", UNSURE: "u"}
_SAID = {v: k for k, v in LETTERS.items()}

_DRAWS = 100
_LAST_SEED = 9999  # the seeds a page can have


class SequencesCheckError(ProblemEngineError):
    """A state the check can't have reached, an unknown question, or no draw in
    scope."""


@dataclass(frozen=True)
class Line:
    """One line to type: the model's result ``name``, printed after ``label`` (TeX).
    ``node`` is the graph's move it is. ``in_n``: an expression in n, not a number."""

    name: str
    label: str
    node: str
    in_n: bool = False


@dataclass(frozen=True)
class Question:
    """A kind of question: ``problem_id``'s last ask, and the lines asked of it.
    ``unless_missed``: not asked once that move has been missed."""

    problem_id: str
    lines: tuple[Line, ...]
    unless_missed: str | None = None


_D = Line("d", "d", "series.arith.common_difference")
_R = Line("r", "r", "series.geo.common_ratio")
_COEFFICIENTS = "pattern.quad.coefficient_relations"

QUESTIONS: dict[str, Question] = {
    "arith_term": Question(
        "arith_seq_find_n",
        (
            _D,
            Line("general_term", "T_n", "series.arith.general_term", in_n=True),
            Line("n_value", "n", "series.term_position"),
        ),
    ),
    "arith_sum": Question(
        "arith_series_sum", (_D, Line("S_k", r"\text{sum}", "series.arith.sum"))
    ),
    "arith_terms": Question(
        "arith_series_find_n",
        (_D, Line("n_value", "n", "series.terms_for_sum")),
        unless_missed="series.arith.sum",
    ),
    "geo_term": Question(
        "geo_seq_find_n", (_R, Line("n_value", "n", "series.term_position"))
    ),
    "geo_sum": Question(
        "geo_series_finite", (_R, Line("S_k", r"\text{sum}", "series.geo.sum"))
    ),
    "geo_infinity": Question(
        "geo_series_infinite",
        (_R, Line("S_inf", r"S_\infty", "series.geo.sum_to_infinity")),
    ),
    "quadratic": Question(
        "quad_seq_nth_term_formula",
        (
            Line("s", r"\text{second difference}", "pattern.quad.second_difference"),
            Line("a", "a", _COEFFICIENTS),
            Line("b", "b", _COEFFICIENTS),
            Line("c", "c", _COEFFICIENTS),
        ),
    ),
}

_LINE_NODES = {ln.node for q in QUESTIONS.values() for ln in q.lines}
ASKED: tuple[str, ...] = tuple(n for n in SEQUENCES.nodes if n in _LINE_NODES)
"""The moves the check asks, in the graph's order."""


@dataclass(frozen=True)
class Item:
    """The question ``key`` as drawn: ``problem_id`` at ``seed``."""

    key: str
    problem_id: str
    seed: int
    whole: NextLines

    @property
    def lines(self) -> tuple[Line, ...]:
        return QUESTIONS[self.key].lines


@dataclass(frozen=True)
class Outcome:
    """How the question ``key`` went: one of the three per line."""

    key: str
    lines: tuple[str, ...]

    def nodes(self) -> dict[str, str]:
        """What the question says about each move in it. A move spread over several
        lines (a, b and c) is right only if all of them are."""
        by: dict[str, list[str]] = {}
        for line, said in zip(QUESTIONS[self.key].lines, self.lines, strict=True):
            by.setdefault(line.node, []).append(said)
        return {
            n: MISSED if MISSED in s else UNSURE if UNSURE in s else RIGHT
            for n, s in by.items()
        }


@cache
def item(key: str, seed: int) -> Item:
    """The question ``key`` of the check with this ``seed``."""
    if key not in QUESTIONS:
        raise SequencesCheckError(f"no question {key!r} (there are {list(QUESTIONS)})")
    pid = QUESTIONS[key].problem_id
    rng = random.Random(f"{seed}|{key}")
    for _ in range(_DRAWS):
        at = rng.randint(1, _LAST_SEED)
        if in_scope(pid, at):
            model = MODELS[pid].model(variant(pid, at).params)
            ask = model.asks[-1]
            whole = next_lines(model, ask.key, 0, len(ask.moves) - 1)
            return Item(key, pid, at, whole)
    raise SequencesCheckError(f"{pid}: no draw in scope in {_DRAWS} from seed {seed}")


def mark(it: Item, typed: Mapping[str, Any]) -> Outcome:
    """The outcome of the typed values, by result name, already parsed. A line left
    out was left blank."""
    unknown = set(typed) - {ln.name for ln in it.lines}
    if unknown:
        raise SequencesCheckError(f"{it.key}: not asked: {sorted(unknown)}")
    verdicts = {
        v.name: v for v in grade(it.whole, MODELS[it.problem_id].ops, dict(typed))
    }
    said: list[str] = []
    for line in it.lines:
        v = verdicts[line.name]
        if v.status in ("correct", "follow_through"):
            said.append(RIGHT)
        elif v.status == "missing":
            said.append(UNSURE)
        else:
            # Wrong. Its own miss only if every line above settles: a blank one may be
            # where it went wrong, and after a wrong one it has to be a line we could
            # follow through to.
            blank_above = UNSURE in said
            lost = MISSED in said and v.followed is None
            said.append(UNSURE if blank_above or lost else MISSED)
    return Outcome(it.key, tuple(said))


def cannot(key: str) -> Outcome:
    """The outcome when the student says they can't do any of it: a miss on every line.
    Someone who can do a line types it, and leaves the others blank."""
    return Outcome(key, (MISSED,) * len(QUESTIONS[key].lines))


def skipped(key: str) -> Outcome:
    """The outcome when the student passes the question over, for any reason: nothing is
    settled. It is never right, however sure they are, and as nothing is kept of it, it
    can't clear an earlier miss."""
    return Outcome(key, (UNSURE,) * len(QUESTIONS[key].lines))


def next_question(done: Sequence[Outcome]) -> str | None:
    """The question after ``done``, or None at the end."""
    keys = [o.key for o in done]
    for key in _order(done):
        if not keys:
            return key
        if keys.pop(0) != key:
            break
    else:
        if not keys:
            return None
    raise SequencesCheckError(f"the check doesn't ask {[o.key for o in done]} in turn")


def _order(done: Sequence[Outcome]) -> list[str]:
    """The questions this student gets, as far as ``done`` settles it."""
    out = []
    for i, (key, q) in enumerate(QUESTIONS.items()):
        before = [o for o in done if list(QUESTIONS).index(o.key) < i]
        if q.unless_missed is None or not any(
            o.nodes().get(q.unless_missed) == MISSED for o in before
        ):
            out.append(key)
    return out


@dataclass(frozen=True)
class Said:
    """What the check says about one move. ``credited``: the moves that were right and
    can't be done without this one, where it rests on them alone."""

    state: str
    credited: tuple[str, ...] = ()


def result(done: Sequence[Outcome]) -> dict[str, Said]:
    """What the answers say about every move the check asks, and any other it can
    credit, in the graph's order."""
    seen: dict[str, set[str]] = {}
    for o in done:
        for node, how in o.nodes().items():
            seen.setdefault(node, set()).add(how)
    settled = {}
    for node, hows in seen.items():
        hows = hows - {UNSURE}  # a blank line takes nothing from one that was marked
        settled[node] = hows.pop() if len(hows) == 1 else UNSURE
    right = [n for n, s in settled.items() if s == RIGHT]
    out = {}
    for node in SEQUENCES.nodes:
        above = tuple(n for n in right if node in SEQUENCES.below(n))
        # what the student did outranks what we infer: credit only where no line was
        # marked either way
        marked = seen.get(node, set()) - {UNSURE}
        if above and not marked:
            out[node] = Said(RIGHT, above)
        elif node in ASKED:
            out[node] = Said(settled.get(node, UNSURE))
    return out


def encode(done: Sequence[Outcome]) -> str:
    """The state as text: a letter a line, a dot between questions."""
    return ".".join("".join(LETTERS[s] for s in o.lines) for o in done)


def decode(text: str) -> tuple[Outcome, ...]:
    """The state ``encode`` wrote. Which question each part is follows from the ones
    before it."""
    done: list[Outcome] = []
    for part in text.split(".") if text else []:
        key = next_question(done)
        if (
            key is None
            or len(part) != len(QUESTIONS[key].lines)
            or not set(part) <= set(_SAID)
        ):
            raise SequencesCheckError(f"not a state of this check: {text[:40]!r}")
        done.append(Outcome(key, tuple(_SAID[c] for c in part)))
    return tuple(done)
