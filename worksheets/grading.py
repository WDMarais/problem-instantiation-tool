"""
Grading one variant's answer from outside: the shape an answer takes, and its marks.

``worksheets.variants`` hands a variant out as data; this takes an answer back in.
The marks come from the engine's own ``VerifierChain.rate``, the path a worksheet
attempt takes, so a caller outside Python (an eval harness, a pipeline) gets the
same per-step rating a Python caller would: marks awarded and possible, the mistake
type, and for a ``value_and_reason`` step the value and the reason judged apart.

Three things are deliberate:

**An answer is a list in verifier-step order, one entry per graded step.** The
step, not the printed part, is the unit the engine grades, and a part can own
several steps or none (a "prove that" part is marked by hand). ``answer_format``
says what each step wants and which printed part it belongs to.

**Typed text is read, never evaluated.** The verifier's own coercion goes through
``sympify``, which evaluates Python; that is fine for values a generator drew and
not for text from outside. A value is read here by a whitelist walk over Python's
``ast`` (numbers, one-letter names, + − × ÷, powers, brackets, ``sqrt``) and only
the SymPy object that walk builds reaches the verifier. Text outside that grammar
is an *unreadable* answer, which scores like a wrong one and says so
(``value_read``), the way a script with an illegible answer earns nothing.
A value inside the grammar can still cost more than any answer would (a sum to
the tenth power expands to thousands of terms), so ``LIMITS`` bounds its length,
digits, nesting, powers and expanded size; one past a limit refuses the request
and names the limit, rather than scoring.

**A reason is either free text or a pick from the step's menu.** Free text is
matched against the curated aliases, exactly as the verifier matches a typed
reason, so a correct reason in other words scores wrong (that is the grader's
known false-negative risk, and a caller measuring it needs both modes). A pick
(``reason_id``) is graded as that reason's first listed wording, so it measures
the choice of theorem and nothing about phrasing. The menu holds the right reason
among real theorems that are wrong for the step; it never says which is right.
"""

from __future__ import annotations

import ast
import math
import re
import unicodedata
from fractions import Fraction
from typing import Any

import sympy

from content.scope_predicates import PREDICATES
from problem_instantiation_tool.algebra_answers import (
    factored_text,
    split_factor,
    split_named,
)
from problem_instantiation_tool.clock import (
    ClockReadError,
    clock_text,
    difference_text,
    read_clock,
    read_difference,
)
from problem_instantiation_tool.number_words import (
    NumberWordsReadError,
    number_in_words,
    spoken,
)
from problem_instantiation_tool.ratios import RatioReadError, ratio_text, read_ratio
from problem_instantiation_tool.schemas import (
    MistakeType,
    SolutionAttempt,
    SubmittedStep,
)

# the verifier's own reason matcher, so "which theorem did this name" agrees with
# "was it the right one" by construction
from problem_instantiation_tool.verifier import accuracy_of, reasons_named, rounded_text
from worksheets.conventions import CAMBRIDGE
from worksheets.generate import PROBLEMS
from worksheets.pads import pad_of
from worksheets.templates._format import _dec_exact
from worksheets.variants import _draw, _engine, _entry

MAX_REASON_CHARS = 300

# What one typed value may cost. The grammar keeps outside text from running; these
# keep a value it reads from costing more than an answer would. The time a value
# takes is in what the verifier's ``simplify`` does with it, and that grows with the
# number of terms it expands to: (a+b+…+j)**10 is 25 characters, 92378 terms and
# minutes of a worker. Measured 2026-12-21: 286 terms (a 4-term sum to the 10th)
# took 0.6 s, 3003 terms over 8 s. Each limit is far past any answer the library
# asks for (a test types every expected answer in through them).
LIMITS = {
    "length": 200,  # characters: an answer, not an essay
    "digits": 60,  # in one number (an exact rational the reveal prints runs to 41)
    "depth": 20,  # nesting of the expression
    # a power's numerator and denominator, and no power of a power; a whole power of a
    # number may go past it while the result stays inside "digits": (1/3)^13
    "exponent": 10,
    "terms": 200,  # what the value would expand to
}


class GradeRequestError(ValueError):
    """An answer that does not fit its problem's answer format: the wrong number
    of steps, a reason where the step takes none, both a reason and a reason id,
    or a field of the wrong type. A malformed request, not a wrong answer."""


class UntypedAnswerError(GradeRequestError):
    """A type with a step answered otherwise than by a typed value (``UNTYPED_KINDS``:
    taps, ticked points, a self-mark). ``grade`` reads typed values only, so it
    refuses the type rather than read such a step's answer as one."""


# step kinds whose answer is not a typed value, and how each is answered instead
UNTYPED_KINDS = {
    "choices": "a tap per blank",
    "points": "ticks against the memo's points",
    "self_graded": "the student's own mark",
}


class SeedOutOfScopeError(ValueError):
    """The seed's draw is one the problem's F1 predicate refuses, so it serves no
    variant to answer (see ``worksheets.variants``)."""


class UnreadableValueError(ValueError):
    """Typed text outside the value grammar (see ``read_value``)."""


class ValueOverLimitError(ValueError):
    """Typed text past one of ``LIMITS``: inside the grammar, but more work than an
    answer could be. Unlike an unreadable value, which scores as a wrong answer, this
    refuses the request (a 422), and ``limit`` names which limit it passed."""

    def __init__(self, limit: str, detail: str) -> None:
        super().__init__(f"over the {limit!r} limit ({LIMITS[limit]}): {detail}")
        self.limit = limit


# ── reading a typed value ─────────────────────────────────────────────────────

# what a model or a student types for a maths symbol, as the grammar's ASCII
_GLYPHS = str.maketrans(
    {"−": "-", "–": "-", "×": "*", "·": "*", "÷": "/", "√": "sqrt", "^": "**"}
)
# √60 and √x take their operand bare; √(…) already has its brackets
_BARE_ROOT = re.compile(r"√\s*(\d+(?:[.,]\d+)?|[A-Za-z])")
_DEGREES = re.compile(r"\s*(?:°|º|\^\\circ|\\circ|degrees?)")
_DECIMAL_COMMA = re.compile(r"(?<=\d),(?=\d)")
# "1e-5", "2.5e3", "1E+4": a number in e-notation (and a JSON number past a few
# zeros, whose printed form is one), never the letter e; a digit on each side of the
# e and no space, so "2e", "e-5" and "2 e-5" keep reading e as a letter
_E_NOTATION = re.compile(r"(?<![\w.])(\d+(?:\.\d*)?|\.\d+)[eE]([+-]?\d+)(?![\w.])")
# "099°": a bearing's three figures, whose leading zeros Python will not parse
_LEADING_ZEROS = re.compile(r"(?<![\d.])0+(?=\d)")
# "2y" and "3(x + 1)": juxtaposition is multiplication, as on paper
_IMPLICIT = re.compile(r"(?<=[\d)])\s*(?=[A-Za-z(])")


def _number(node: ast.Constant) -> sympy.Rational:
    if isinstance(node.value, bool) or not isinstance(node.value, int | float):
        raise UnreadableValueError(f"{node.value!r} is not a number")
    # through its printed digits, so 2.5 is exactly 5/2
    return (
        sympy.Rational(str(node.value))
        if isinstance(node.value, float)
        else (sympy.Integer(node.value))
    )


_BINARY = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: a / b,
}


def _short_power(base: sympy.Expr, exponent: sympy.Rational) -> bool:
    """Whether a number to a whole power stays inside the ``digits`` limit, told
    without working the power out."""
    if not (base.is_Rational and exponent.is_Integer):
        return False
    size = max(abs(base.p), base.q)
    return (
        size > 1
        and abs(exponent.p) <= 4 * LIMITS["digits"]  # 2**199 has 60 digits
        and abs(exponent.p) * math.log10(size) < LIMITS["digits"]
    )


def _walk(node: ast.AST) -> sympy.Expr:
    if isinstance(node, ast.Expression):
        return _walk(node.body)
    if isinstance(node, ast.Constant):
        return _number(node)
    if isinstance(node, ast.Name):
        if len(node.id) != 1:
            raise UnreadableValueError(f"{node.id!r}: a variable is one letter")
        return sympy.Symbol(node.id)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub | ast.UAdd):
        inner = _walk(node.operand)
        return -inner if isinstance(node.op, ast.USub) else inner
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
        return _BINARY[type(node.op)](_walk(node.left), _walk(node.right))
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
        # a power of a power is how a short string becomes a huge number
        if any(
            isinstance(n, ast.BinOp) and isinstance(n.op, ast.Pow)
            for side in (node.left, node.right)
            for n in ast.walk(side)
        ):
            raise ValueOverLimitError("exponent", "a power inside a power")
        exponent = _walk(node.right)
        if not exponent.is_Rational:
            raise UnreadableValueError("a power is a whole number or a fraction")
        base, top = _walk(node.left), LIMITS["exponent"]
        past = abs(exponent.p) > top or exponent.q > top
        if past and not _short_power(base, exponent):
            raise ValueOverLimitError("exponent", f"a power of {exponent}")
        return base**exponent
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "sqrt"
        and len(node.args) == 1
        and not node.keywords
    ):
        return sympy.sqrt(_walk(node.args[0]))
    raise UnreadableValueError(f"{type(node).__name__} is not part of a value")


def read_value(text: str | int | float, *, decimal_comma: bool = True) -> sympy.Expr:
    """A typed value as SymPy, built by walking its syntax tree and never by
    evaluating it: ``121``, ``121°``, ``2,5``, ``9/7``, ``90 - 2y``, ``√60``,
    ``x = 121°`` (the right-hand side).

    ``decimal_comma`` is the NSC's ``2,5``. Without it (Cambridge, which writes
    ``2.5``) a comma between digits is unreadable rather than guessed at: there it
    could as well be a thousands separator or a list.

    Raises ``UnreadableValueError`` for anything else. A JSON number is read
    through its printed digits, as typed text is.
    """
    if isinstance(text, bool):
        raise UnreadableValueError("true/false is not a value")
    if isinstance(text, int | float):
        text = repr(text)
    if len(text) > LIMITS["length"]:
        raise ValueOverLimitError("length", f"{len(text)} characters")
    # "x = 121°" answers with its right-hand side, as on a script
    s = unicodedata.normalize("NFKC", text).rpartition("=")[2]
    s = _DEGREES.sub(" ", s)  # before the glyphs, which make ^\circ a power
    s = _BARE_ROOT.sub(r"sqrt(\1)", s).translate(_GLYPHS)
    if decimal_comma:
        s = _DECIMAL_COMMA.sub(".", s)
    elif _DECIMAL_COMMA.search(s):
        raise UnreadableValueError(
            f"{text!r}: a comma in a number; write a decimal with a point (2.5)"
        )
    s = _E_NOTATION.sub(_exact_number, s)
    s = _LEADING_ZEROS.sub("", s)
    s = _IMPLICIT.sub("*", s.strip())
    if not s:
        raise UnreadableValueError("nothing typed")
    if longest := max(
        (len(re.sub(r"\D", "", m)) for m in _NUMERAL.findall(s)), default=0
    ):
        if longest > LIMITS["digits"]:
            raise ValueOverLimitError("digits", f"a number of {longest} digits")
    try:
        tree = ast.parse(s, mode="eval")
    # ValueError: half of a surrogate pair, which has no UTF-8 form to parse
    except (SyntaxError, ValueError) as e:
        raise UnreadableValueError(f"{text!r} does not parse") from e
    if (depth := _depth(tree.body)) > LIMITS["depth"]:
        raise ValueOverLimitError("depth", f"nested {depth} deep")
    value = _walk(tree)
    if (terms := _terms(value)) > LIMITS["terms"]:
        raise ValueOverLimitError("terms", f"it expands to about {terms} terms")
    return value


_NUMERAL = re.compile(r"\d[\d.]*")


def read_ratio_value(text: str | int | float) -> tuple[int, ...]:
    """A typed ratio, ``3 : 4``, as its parts: matched by a pattern, never evaluated.

    Raises ``UnreadableValueError`` for anything else, and ``ValueOverLimitError``
    past ``LIMITS``, as ``read_value`` does."""
    if not isinstance(text, str):
        raise UnreadableValueError(f"{text!r} is not a ratio")
    if len(text) > LIMITS["length"]:
        raise ValueOverLimitError("length", f"{len(text)} characters")
    longest = max((len(m) for m in re.findall(r"\d+", text)), default=0)
    if longest > LIMITS["digits"]:
        raise ValueOverLimitError("digits", f"a number of {longest} digits")
    try:
        return read_ratio(text)
    except RatioReadError as e:
        raise UnreadableValueError(e.reason) from e


def read_number_words(text: str | int | float) -> str:
    """A typed number in words, checked to be words and handed on as typed: the
    verifier compares its letters and never evaluates it.

    Raises ``UnreadableValueError`` for digits or signs, and ``ValueOverLimitError``
    past the length limit."""
    if isinstance(text, str) and len(text) > LIMITS["length"]:
        raise ValueOverLimitError("length", f"{len(text)} characters")
    try:
        spoken(text)
    except NumberWordsReadError as e:
        raise UnreadableValueError(e.reason) from e
    return text


def read_clock_value(kind: str, text: str | int | float) -> str:
    """A typed time of day (``21 45``) or time difference (``4 hours 30 minutes
    ahead``), checked to read as one and handed on as typed: the verifier reads it
    again by the same patterns, never evaluating it.

    Raises ``UnreadableValueError`` for anything else, and ``ValueOverLimitError``
    past ``LIMITS``, as ``read_value`` does."""
    if isinstance(text, str):
        if len(text) > LIMITS["length"]:
            raise ValueOverLimitError("length", f"{len(text)} characters")
        longest = max((len(m) for m in re.findall(r"\d+", text)), default=0)
        if longest > LIMITS["digits"]:
            raise ValueOverLimitError("digits", f"a number of {longest} digits")
    elif kind == "clock_time" and isinstance(text, int):
        text = str(text)  # 2145 sent as a number
    try:
        (read_clock if kind == "clock_time" else read_difference)(text)
    except ClockReadError as e:
        raise UnreadableValueError(e.reason) from e
    return text


def read_factored(text: str | int | float, *, decimal_comma: bool = True) -> Any:
    """``3(3x + 4)`` as ``(3, 3x + 4)``, which SymPy would multiply out; anything else
    as ``read_value`` reads it. The bracket goes through ``read_value`` too."""
    if isinstance(text, str) and len(text) <= LIMITS["length"]:
        split = split_factor(unicodedata.normalize("NFKC", text))
        if split is not None:
            try:
                bracket = read_value(split[1], decimal_comma=decimal_comma)
                return int(read_value(str(split[0]))), bracket
            except UnreadableValueError:
                pass  # 3(x + 1)(x + 2): brackets, but not one bracket
    return read_value(text, decimal_comma=decimal_comma)


def read_named_values(
    text: str | int | float, *, decimal_comma: bool = True
) -> dict[str, sympy.Expr]:
    """``x = 4, y = -2`` as its values by letter, each read by ``read_value``.

    Raises ``UnreadableValueError`` where the text is not letters with values, and
    ``ValueOverLimitError`` past ``LIMITS``."""
    if isinstance(text, str) and len(text) > LIMITS["length"]:
        raise ValueOverLimitError("length", f"{len(text)} characters")
    named = split_named(text) if isinstance(text, str) else None
    if named is None:
        raise UnreadableValueError(f"{text!r} is not letters with values (x = 4)")
    return {k: read_value(v, decimal_comma=decimal_comma) for k, v in named.items()}


def _exact_number(m: re.Match) -> str:
    """An e-notation number written out exactly, as the grammar reads numbers:
    ``1e-5`` as ``(1/100000)``, ``2.5e3`` as ``2500``. The power is held to the
    digits limit first, so ``1e999999999`` costs nothing to refuse."""
    power = int(m[2])
    if abs(power) > LIMITS["digits"]:
        raise ValueOverLimitError(
            "digits", f"{m[0]!r} is a number of {abs(power)}+ digits"
        )
    top, bottom = (Fraction(m[1]) * Fraction(10) ** power).as_integer_ratio()
    return str(top) if bottom == 1 else f"({top}/{bottom})"


def _depth(node: ast.AST) -> int:
    """How deeply ``node``'s syntax tree nests (an operator and its operands)."""
    return 1 + max((_depth(c) for c in ast.iter_child_nodes(node)), default=0)


def _terms(value: sympy.Basic) -> int:
    """How many terms ``value`` would expand to: what ``simplify`` pays for.

    A sum adds its parts' counts and a product multiplies them; a sum of t terms
    to the n-th power expands to C(t + n − 1, n) terms (a denominator as much as a
    numerator). An estimate, not ``expand`` itself, which is the cost being bounded.
    """
    if value.is_Add:
        return sum(_terms(a) for a in value.args)
    if value.is_Mul:
        return math.prod(_terms(a) for a in value.args)
    if value.is_Pow:
        inside = _terms(value.base)
        if value.exp.is_Integer and inside > 1:
            n = abs(int(value.exp))
            return math.comb(inside + n - 1, n)
        return inside
    return 1


# ── the shape of an answer ────────────────────────────────────────────────────


def _steps(problem_id: str) -> list[dict]:
    spec = _entry(problem_id).problem.verifier_spec
    return spec if isinstance(spec, list) else [spec]


def answer_format(problem_id: str) -> list[dict]:
    """What each graded step of ``problem_id`` wants, in the order to send it.

    A property of the problem type, not the seed: the part a step belongs to, its
    marks and, for a ``value_and_reason`` step, its split and its reason menu
    (``id`` and a wording for each). ``pad`` names the answer pad the step takes
    (``worksheets.pads``), None where it has none yet. ``suffix`` is the printed part
    number ("2" for 9.2) where the type is a compound, else None. Raises
    ``ProblemNotFoundError`` for a type we do not have.
    """
    _, card = _draw(_entry(problem_id), 1)
    suffix = {sp.part: sp.suffix for sp in card.subparts or []}
    out = []
    for i, step in enumerate(_steps(problem_id)):
        kind = step.get("kind", "symbolic_equality")
        slot: dict[str, Any] = {
            "index": i,
            "part": step.get("part"),
            "suffix": suffix.get(step.get("part")),
            "kind": kind,
            "marks": step.get("marks_possible", 1),
            "pad": pad_of(step),
        }
        if kind == "value_and_reason":
            value_marks = step.get("value_marks", 1)
            slot["value_marks"] = value_marks
            # the verifier's own rule: partial credit only where there is a split
            slot["fused"] = not (step.get("partial_credit", True) and slot["marks"] > 1)
            slot["reason_marks"] = step.get("reason_marks", slot["marks"] - value_marks)
            slot["reasons"] = [
                {"id": rid, "text": surfaces[0]}
                for rid, surfaces in step["reason_set"].items()
            ]
        out.append(slot)
    return out


def reason_problems() -> list[str]:
    """Every problem type with at least one ``value_and_reason`` step."""
    return sorted(
        pid
        for pid in PROBLEMS
        if any(s.get("kind") == "value_and_reason" for s in _steps(pid))
    )


# ── grading ───────────────────────────────────────────────────────────────────

_NEVER_EQUAL = sympy.Dummy("unreadable")  # equal to no answer, by construction


def _terminates(value: Any) -> bool:
    """Whether ``value`` is a fraction (not a whole number) with an exact decimal."""
    if not isinstance(value, sympy.Rational) or value.is_integer:
        return False
    den = int(value.q)
    for p in (2, 5):
        while den % p == 0:
            den //= p
    return den == 1


def _read(kind: str, raw: str | int | float, decimal_comma: bool) -> Any:
    """A typed answer read as its step's kind of value."""
    if kind == "ratio":
        return read_ratio_value(raw)
    if kind == "number_words":
        return read_number_words(raw)
    if kind in ("clock_time", "time_difference"):
        return read_clock_value(kind, raw)
    if kind == "common_factor":
        return read_factored(raw, decimal_comma=decimal_comma)
    if kind == "named_values":
        return read_named_values(raw, decimal_comma=decimal_comma)
    return read_value(raw, decimal_comma=decimal_comma)


def _submitted(slot: dict, answer: Any, decimal_comma: bool) -> tuple[Any, bool]:
    """One answer entry as the value the verifier grades, and whether the typed
    value could be read at all (``decimal_comma`` as ``read_value`` takes it)."""
    where = f"answer {slot['index']}"
    if not isinstance(answer, dict) or "value" not in answer:
        raise GradeRequestError(f"{where}: want an object with a 'value'")
    allowed = {"value", "reason", "reason_id"}
    if extra := set(answer) - allowed:
        raise GradeRequestError(f"{where}: unknown fields {sorted(extra)}")
    raw = answer["value"]
    if not isinstance(raw, str | int | float) or isinstance(raw, bool):
        raise GradeRequestError(f"{where}: 'value' is a string or a number")
    try:
        value, read = _read(slot["kind"], raw, decimal_comma), True
    except UnreadableValueError:
        value, read = _NEVER_EQUAL, False
    except ValueOverLimitError as e:
        raise GradeRequestError(f"{where}: {e}") from e

    if slot["kind"] != "value_and_reason":
        if "reason" in answer or "reason_id" in answer:
            raise GradeRequestError(f"{where}: this step takes a value only")
        return value, read

    given = [k for k in ("reason", "reason_id") if k in answer]
    if len(given) != 1:
        raise GradeRequestError(f"{where}: send one of 'reason' or 'reason_id'")
    reason = answer[given[0]]
    if not isinstance(reason, str) or len(reason) > MAX_REASON_CHARS:
        raise GradeRequestError(
            f"{where}: {given[0]!r} is a string of at most {MAX_REASON_CHARS} chars"
        )
    if given[0] == "reason_id":
        menu = {r["id"]: r["text"] for r in slot["reasons"]}
        # an id off the menu is a wrong pick, not a malformed request
        reason = menu.get(reason, "")
    return {"value": value, "reason": reason}, read


def _facets(slot: dict, mistake: MistakeType, marks: int) -> dict:
    """Value and reason judged apart, read back off the rating.

    With partial credit (all of today's reason steps) the marks are value_ok ·
    value_marks + reason_ok · reason_marks, and the mistake type separates
    "value right, reason wrong" (semantic_error) from the rest. A fused step
    (one mark for both) cannot say whether the reason was right when the value
    was wrong, and says so with None.
    """
    if slot["kind"] != "value_and_reason":
        return {"value_ok": mistake in (MistakeType.correct, MistakeType.ca_correct)}
    if mistake == MistakeType.correct:
        return {"value_ok": True, "reason_ok": True}
    if mistake == MistakeType.semantic_error:
        return {"value_ok": True, "reason_ok": False}
    if slot["fused"]:
        return {"value_ok": False, "reason_ok": None}
    if marks not in (0, slot["reason_marks"]) or slot["reason_marks"] == 0:
        raise GradeRequestError(
            f"step {slot['index']}: {marks} marks with the value wrong does not "
            "separate the reason; this step's split cannot be read back"
        )
    return {"value_ok": False, "reason_ok": marks == slot["reason_marks"]}


def _reason_named(spec: dict, reason: str) -> str | None:
    """The theorem a reason names: the id of the one menu entry whose wordings it
    contains, or None where it names none or several (``_reasons_named`` has
    them all).

    A miss is two different things. Naming another theorem on the menu is a
    confident wrong reason; matching nothing may be the right theorem in other
    words. The second is where free-text grading's false negatives are, so a
    caller counting them needs the two apart.
    """
    named = _reasons_named(spec, reason)
    return named[0] if len(named) == 1 else None


def _reasons_named(spec: dict, reason: str) -> list[str]:
    """Every theorem on the step's menu that ``reason`` names, sorted."""
    return sorted(reasons_named(reason, spec["reason_set"], spec.get("normalize", [])))


def expected_text(slot: dict, spec: dict, expected: Any) -> str:
    """A step's expected value written as ``reveal`` shows it: as the paper wants
    it written, where that differs from SymPy's own text."""
    if isinstance(expected, dict):
        return str(expected["value"])
    if slot["kind"] == "rounded_equality":
        # the rounded answer, as the paper wants it written
        return rounded_text(expected, accuracy_of(spec))
    if slot["kind"] == "ratio":
        return ratio_text(expected)
    if slot["kind"] == "number_words":
        return number_in_words(expected)
    if slot["kind"] == "clock_time":
        return " or ".join(clock_text(t) for t in expected)
    if slot["kind"] == "time_difference":
        return difference_text(expected)
    if slot["kind"] == "common_factor":
        return factored_text(expected)
    if slot["kind"] == "named_values":
        return expected.text
    if slot["kind"] == "one_of":
        return " or ".join(str(v) for v in expected)
    if slot["kind"] == "numeric_equality" and _terminates(expected):
        # a measured answer (33 ± 0.3 km) as a decimal, not 321/10
        return _dec_exact(expected, CAMBRIDGE)
    return str(expected)


def grade(problem_id: str, seed: int, answers: list, *, reveal: bool = False) -> dict:
    """``answers`` graded against ``problem_id`` at ``seed``, step by step.

    Raises ``ProblemNotFoundError`` for an unknown type, ``SeedOutOfScopeError``
    for a seed that serves no variant, and ``GradeRequestError`` for answers that
    do not fit ``answer_format``. ``reveal`` adds each step's expected value (as
    text) and reason id, for reading a transcript afterwards; like ``memo=1`` on
    the variants route, it is never the default.
    """
    slots = answer_format(problem_id)
    if untyped := [s for s in slots if s["kind"] in UNTYPED_KINDS]:
        kind = untyped[0]["kind"]
        raise UntypedAnswerError(
            f"{problem_id} step {untyped[0]['index']} is answered by "
            f"{UNTYPED_KINDS[kind]} (kind {kind!r}); /grade takes typed values only, "
            "so it does not grade this type yet"
        )
    if seed < 1:
        raise GradeRequestError("seeds start at 1")
    if not isinstance(answers, list) or len(answers) != len(slots):
        raise GradeRequestError(
            f"{problem_id} grades {len(slots)} steps; send one answer per step, "
            "in answer_format order"
        )
    instance = _engine().instantiate(problem_id, seed=seed)
    predicate = PREDICATES.get(problem_id)
    if predicate is not None and (reasons := predicate(instance)):
        raise SeedOutOfScopeError(f"{problem_id} seed {seed}: {'; '.join(reasons)}")

    # a 0580 or 0625 type's students write 2.5, and 2,5 is not a number there.
    # Imported here: maths_reader reads its numbers through this module.
    from worksheets.maths_reader import notation_for
    from worksheets.syllabus import syllabus_of

    notation = notation_for(syllabus_of(problem_id))
    submitted = [
        _submitted(slot, a, notation.decimal_comma) for slot, a in zip(slots, answers)
    ]
    rating = instance.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(value) for value, _ in submitted])
    )
    specs = _steps(problem_id)
    steps = []
    for slot, (value, read), r in zip(slots, submitted, rating.steps):
        step = {
            "index": r.index,
            "part": slot["part"],
            "suffix": slot["suffix"],
            "kind": slot["kind"],
            "marks_awarded": r.marks_awarded,
            "marks_possible": r.marks_possible,
            "mistake_type": r.mistake_type.value,
            "value_read": read,
            **_facets(slot, r.mistake_type, r.marks_awarded),
        }
        if slot["kind"] == "value_and_reason":
            step["reason_named"] = _reason_named(specs[r.index], value["reason"])
            step["reasons_named"] = _reasons_named(specs[r.index], value["reason"])
        if reveal:
            expected = instance.verifier.canonicals[r.index]
            step["expected_value"] = expected_text(slot, specs[r.index], expected)
            if isinstance(expected, dict):
                step["expected_reason_id"] = expected["reason"]
        steps.append(step)
    return {
        "problem_id": problem_id,
        "seed": seed,
        "notation": notation.name,
        "marks_awarded": rating.marks_awarded,
        "marks_possible": rating.marks_possible,
        "steps": steps,
    }
