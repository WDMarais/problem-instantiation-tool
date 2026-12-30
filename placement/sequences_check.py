"""
The sequences check: up to nine short questions, about 15 minutes (a target, not
measured), and for each move of the sequences graph one of three answers:
right, missed, or not sure yet. ``placement.sequences_page`` is its page.

Unlike the algebra check (``placement.estimate``) it estimates no marks. It asks for the
lines of the working, not only the answer, so one question tests several moves and a
miss says where it was.

Most questions ask for the choice and not the arithmetic (``Question.set_up``): which
formula of the exam's sheet fits, and what its letters are here. The sheet gives the
formula and a calculator the sum, so working it out shows little, and people who could
do it don't bother. Those lines don't build on each other, so each is marked alone. The
one question worked to the end is marked on the student's own earlier lines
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
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import cache
from typing import Any

import sympy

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
    """One line to answer: ``name`` (the model's result, where the model marks it),
    printed after ``label`` (TeX). ``node`` is the graph's move it is. ``letter``: an
    expression in that letter, not a number. ``options``: picked from these (key
    to TeX), not typed; from a ``menu`` if they are plain enough for one. ``sign``
    goes between the label and the box."""

    name: str
    label: str
    node: str
    letter: str = ""
    options: Mapping[str, str] = field(default_factory=dict, hash=False)
    menu: bool = False
    sign: str = "="


@dataclass(frozen=True)
class Question:
    """A kind of question: ``problem_id``'s last ask, and the lines asked of it.
    ``set_up``: the right lines from the draw's parameters, for a question that asks
    only how it is set up; without it the model marks. ``unless_missed``: not asked
    once that move has been missed. ``wants``: only draws whose parameters pass it."""

    problem_id: str
    lines: tuple[Line, ...]
    set_up: Callable[[Mapping[str, Any]], dict[str, Any]] | None = None
    unless_missed: str | None = None
    wants: Callable[[Mapping[str, Any]], bool] | None = None


FORMULAS: dict[str, str] = {
    "arith_term": "T_n = a + (n - 1)d",
    "arith_sum": r"S_n = \frac{n}{2}[2a + (n - 1)d]",
    "geo_term": "T_n = ar^{n-1}",
    "geo_sum": r"S_n = \frac{a(r^n - 1)}{r - 1}",
    "geo_infinity": r"S_\infty = \frac{a}{1 - r}",
}
"""The exam formula sheet's formulas for sequences, in its order."""

IN_LETTERS: dict[str, str] = {
    "a": "a",
    "2a": "2a",
    "b": "b",
    "a+b": "a + b",
    "3a+b": "3a + b",
    "c": "c",
    "a+b+c": "a + b + c",
}
"""What a term or a difference of an^2 + bn + c can be matched to."""

CONVERGES: dict[str, str] = {
    "below": "r < 1",
    "positive": "r > 0",
    "fraction": "0 < r < 1",
    "between": "-1 < r < 1",
    "ends": "-1 \u2264 r \u2264 1",
}
"""When a geometric series might be said to converge."""

_D = Line("d", "d", "series.arith.common_difference")
_R = Line("r", "r", "series.geo.common_ratio")
_RELATIONS = "pattern.quad.coefficient_relations"


def _set_up(node: str, step: Line, *rest: str) -> tuple[Line, ...]:
    """Pick the formula, then say what its letters are: a, ``step`` (d or r) and
    ``rest``. All of it but ``step`` is the move ``node``."""
    labels = {"n": "n", "value": r"\text{value of } T_n \text{ or } S_n"}
    return (
        Line("formula", r"\text{formula}", node, options=FORMULAS),
        Line("a", "a", node),
        step,
        *(Line(name, labels[name], node) for name in rest),
    )


def _in_letters(name: str, label: str) -> Line:
    return Line(
        name,
        label + r"\text{ using } a, b, c",
        _RELATIONS,
        options=IN_LETTERS,
        menu=True,
    )


QUESTIONS: dict[str, Question] = {
    # worked to the end: short, and the one place we see an equation solved for n
    "arith_term": Question(
        "arith_seq_find_n",
        (
            _D,
            Line("general_term", "T_n", "series.arith.general_term", letter="n"),
            Line("n_value", "n", "series.term_position"),
        ),
    ),
    "arith_sum": Question(
        "arith_series_sum",
        _set_up("series.arith.sum", _D, "n"),
        lambda p: {"formula": "arith_sum", "a": p["a"], "d": p["d"], "n": p["n"]},
    ),
    "arith_terms": Question(
        "arith_series_find_n",
        _set_up("series.terms_for_sum", _D, "value"),
        lambda p: {"formula": "arith_sum", "a": p["a"], "d": p["d"], "value": p["sn"]},
        unless_missed="series.arith.sum",
    ),
    "geo_term": Question(
        "geo_seq_find_n",
        _set_up("series.geo.general_term", _R, "value"),
        lambda p: {
            "formula": "geo_term",
            "a": p["a"],
            "r": p["r"],
            "value": p["target"],
        },
    ),
    "geo_sum": Question(
        "geo_series_finite",
        _set_up("series.geo.sum", _R, "n"),
        lambda p: {"formula": "geo_sum", "a": p["a"], "r": p["r"], "n": p["n"]},
    ),
    "sigma": Question(
        "geo_series_sigma",
        (
            Line("first", r"\text{first term}", "series.expand_sigma"),
            Line("second", r"\text{second term}", "series.expand_sigma"),
            Line("count", r"\text{number of terms}", "series.count_terms"),
        ),
        lambda p: {
            "first": p["first"],
            "second": p["first"] * p["base"],
            "count": p["n_terms"],
        },
        # from 1, the number of terms is only the number on top
        wants=lambda p: p["low"] != 1,
    ),
    "geo_infinity": Question(
        "geo_series_infinite",
        _set_up("series.geo.sum_to_infinity", _R),
        lambda p: {"formula": "geo_infinity", "a": p["a"], "r": p["r"]},
    ),
    "convergence": Question(
        "geo_convergence_in_x",
        (
            Line("r", "r", "series.geo.common_ratio", letter="x"),
            Line(
                "condition",
                r"\text{it converges when}",
                "series.geo.convergence_test",
                options=CONVERGES,
                menu=True,
                sign="",
            ),
        ),
        lambda p: {"r": p["r"], "condition": "between"},
    ),
    "quadratic": Question(
        "quad_seq_nth_term_formula",
        (
            Line("s", r"\text{second difference}", "pattern.quad.second_difference"),
            _in_letters("s_is", r"\text{second difference}"),
            _in_letters("t1_is", "T_1"),
            _in_letters("step_is", "T_2 - T_1"),
        ),
        lambda p: {
            "s": p["second_diff"],
            "s_is": "2a",
            "t1_is": "a+b+c",
            "step_is": "3a+b",
        },
    ),
}

SET_UP_ONLY: frozenset[str] = frozenset(
    ln.node for q in QUESTIONS.values() for ln in q.lines if ln.options
)
"""The moves asked by a pick: we see them set up, never worked out."""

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
    pid, wants = QUESTIONS[key].problem_id, QUESTIONS[key].wants
    rng = random.Random(f"{seed}|{key}")
    for _ in range(_DRAWS):
        at = rng.randint(1, _LAST_SEED)
        if in_scope(pid, at) and (wants is None or wants(variant(pid, at).params)):
            model = MODELS[pid].model(variant(pid, at).params)
            ask = model.asks[-1]
            whole = next_lines(model, ask.key, 0, len(ask.moves) - 1)
            return Item(key, pid, at, whole)
    raise SequencesCheckError(f"{pid}: no draw in scope in {_DRAWS} from seed {seed}")


def _same(typed: Any, want: Any) -> bool:
    """Whether a pick is the right one, or a number equal to it."""
    if isinstance(typed, str):
        return typed == want
    return sympy.simplify(typed - sympy.sympify(want)) == 0


def mark(it: Item, typed: Mapping[str, Any]) -> Outcome:
    """The outcome of the typed values, by result name, already parsed (a pick is
    its key). A line left
    out was left blank."""
    unknown = set(typed) - {ln.name for ln in it.lines}
    if unknown:
        raise SequencesCheckError(f"{it.key}: not asked: {sorted(unknown)}")
    set_up = QUESTIONS[it.key].set_up
    if set_up is not None:
        want = set_up(variant(it.problem_id, it.seed).params)
        return Outcome(
            it.key,
            tuple(
                UNSURE
                if ln.name not in typed
                else RIGHT
                if _same(typed[ln.name], want[ln.name])
                else MISSED
                for ln in it.lines
            ),
        )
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
