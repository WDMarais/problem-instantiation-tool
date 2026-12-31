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
``ast`` (numbers, one-letter names, + − × ÷, powers, brackets, ``sqrt``, ``log`` to
a number's base) and only the SymPy object that walk builds reaches the verifier.
Text outside that grammar is an *unreadable* answer, which scores like a wrong one
and says so (``value_read``), the way a script with an illegible answer earns
nothing.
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
from worksheets.pads import POINT, items_in, max_items, pad_of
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
    "exponent": 12,  # a right answer of 2/x^12 is the most asked for
    "terms": 200,  # what the value would expand to
    # logs and powers with a letter in them, together, and none inside another: sixteen
    # logs under one fraction line took the verifier past 40 s
    "functions": 3,
    "function_terms": 40,  # "terms", for a value with one of those in it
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
    "quantity": "a number and a unit picked from a list",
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
# "log_2 8", "log 5", "log_(1/3)(x)": a log's base, then what it is of. A bare
# operand is a number, a letter or both (log_2 8x); anything after it that could
# belong to the log (log x^2) leaves the text unreadable rather than guessed at.
_LOG = re.compile(r"(?<![A-Za-z])log(?![A-Za-z])\s*(_)?\s*")
_LOG_BASE = re.compile(r"\d+(?:\.\d+)?")
_LOG_OF = re.compile(r"\s*(\d+(?:\.\d+)?[A-Za-z]?|[A-Za-z])(?!\s*[\w.(*])")
_OPENS = {"(": ")", "{": "}"}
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


def _letter_power(base: sympy.Expr, exponent: sympy.Expr) -> sympy.Expr:
    """A number to a power with letters in it, 2^(x - 1): the exponent is a sum of
    letters and numbers, each number inside the ``exponent`` limit."""
    if not (base.is_Rational and base.is_positive and base != 1):
        raise UnreadableValueError("a letter in a power needs a number under it")
    letters = sorted(exponent.free_symbols, key=str)
    if not exponent.is_polynomial(*letters):
        raise UnreadableValueError("a power is a sum of letters and numbers")
    poly, top = sympy.Poly(exponent, *letters), LIMITS["exponent"]
    if poly.total_degree() > 1 or not all(c.is_Rational for c in poly.coeffs()):
        raise UnreadableValueError("a power is a sum of letters and numbers")
    if any(abs(c.p) > top or c.q > top for c in poly.coeffs()):
        raise ValueOverLimitError("exponent", f"a power of {exponent}")
    if not _short_power(base, sympy.Integer(top)):
        raise ValueOverLimitError("digits", f"{base} to a power with a letter in it")
    return base**exponent


def _log(of: sympy.Expr, base: sympy.Expr) -> sympy.Expr:
    if not (base.is_Rational and base.is_positive and base != 1):
        raise UnreadableValueError("a log's base is a positive number, not 1")
    if of.is_number and not of.is_positive:
        raise UnreadableValueError("a log is of a positive number")
    # what a log is of is positive, so log(1/x) is -log(x); SymPy won't assume it
    return sympy.expand_log(sympy.log(of), force=True) / sympy.log(base)


def _check_functions(value: sympy.Expr) -> None:
    """Holds ``value`` to the ``functions`` limit."""

    def grows(n: sympy.Basic) -> bool:
        return (
            isinstance(n, sympy.log)
            and bool(n.free_symbols)
            or bool(n.is_Pow and n.exp.free_symbols)
        )

    found = [n for n in sympy.preorder_traversal(value) if grows(n)]
    if len(found) > LIMITS["functions"]:
        raise ValueOverLimitError("functions", f"{len(found)} logs or powers")
    if found and (terms := _terms(value)) > LIMITS["function_terms"]:
        raise ValueOverLimitError("function_terms", f"it expands to about {terms}")
    if any(
        grows(inner)
        for n in found
        for a in n.args
        for inner in a.atoms(sympy.log, sympy.Pow)
    ):
        raise ValueOverLimitError("functions", "a log or a power inside another")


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
        base, top = _walk(node.left), LIMITS["exponent"]
        if exponent.free_symbols:
            return _letter_power(base, exponent)
        if not exponent.is_Rational:
            raise UnreadableValueError("a power is a whole number or a fraction")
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
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Subscript)  # log[base](of), as _log_text writes
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "log"
        and len(node.args) == 1
        and not node.keywords
    ):
        return _log(_walk(node.args[0]), _walk(node.func.slice))
    raise UnreadableValueError(f"{type(node).__name__} is not part of a value")


def _closing(s: str, start: int) -> int:
    """Where the bracket opened at ``start`` closes."""
    opened, closed, depth = s[start], _OPENS[s[start]], 0
    for i in range(start, len(s)):
        depth += (s[i] == opened) - (s[i] == closed)
        if not depth:
            return i
    raise UnreadableValueError("a bracket is not closed")


def _log_text(s: str) -> str:
    """``s`` with every log written ``log[base](of)``, which parses with its base and
    can't be mistaken for a product. No base is base 10, as in the NSC's papers."""
    if "[" in s or "]" in s:
        raise UnreadableValueError("square brackets are not part of a value")
    out, at = [], 0
    while m := _LOG.search(s, at):
        out.append(s[at : m.start()])
        base, at = "10", m.end()
        if m[1]:
            if s[at : at + 1] in _OPENS:
                end = _closing(s, at)
                base, at = s[at + 1 : end], end + 1
            elif given := _LOG_BASE.match(s, at):
                base, at = given[0], given.end()
            else:
                raise UnreadableValueError("a log's base is a number")
        out.append(f"log[{base}]")
        at += len(s[at:]) - len(s[at:].lstrip())
        if s[at : at + 1] == "{":
            raise UnreadableValueError("a log is of a bracket, number or letter")
        if s[at : at + 1] != "(":
            if not (of := _LOG_OF.match(s, at)):
                raise UnreadableValueError("a log is of a bracket, number or letter")
            out.append(f"({of[1]})")
            at = of.end()
    return "".join([*out, s[at:]])


def read_value(text: str | int | float, *, decimal_comma: bool = True) -> sympy.Expr:
    """A typed value as SymPy, built by walking its syntax tree and never by
    evaluating it: ``121``, ``121°``, ``2,5``, ``9/7``, ``90 - 2y``, ``√60``,
    ``x = 121°`` (the right-hand side), ``2^(x - 1)``, ``log_2(x)``.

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
    s = _IMPLICIT.sub("*", _log_text(s.strip()))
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
    _check_functions(value)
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
    if isinstance(value, sympy.log):
        return _terms(value.args[0])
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
    (``worksheets.pads``), None where it has none yet, and ``max_items`` the longest
    answer it takes, None where it sets no such limit. ``suffix`` is the printed part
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
            "max_items": max_items(step),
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


def _read_set(kind: str, raw: str | int | float, notation: Any) -> Any:
    """A typed set of answers. ``set_equality`` takes its values (``x = 2 or x = 6``)
    or points; ``set_solution`` an interval, a union, or single values."""
    from worksheets import maths_reader as reader

    text = repr(raw) if isinstance(raw, int | float) else raw
    if kind == "set_solution":
        try:
            return reader.read_interval(text, notation)
        except UnreadableValueError:
            return sympy.FiniteSet(*reader.read_solutions(text, notation))
    try:
        return reader.read_solutions(text, notation)
    except UnreadableValueError:
        points = reader.read_points(text, 2, notation)
        return frozenset(tuple(p) for p in points)


def _read(slot: dict, raw: str | int | float, notation: Any) -> Any:
    """A typed answer read as its step's kind of value, and as a point where the
    step's pad is one."""
    kind, decimal_comma = slot["kind"], notation.decimal_comma
    if kind in ("set_equality", "set_solution"):
        return _read_set(kind, raw, notation)
    if slot["pad"] == POINT:
        from worksheets.maths_reader import read_point

        return read_point(str(raw), 2, notation)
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


def _submitted(slot: dict, answer: Any, notation: Any) -> tuple[Any, bool]:
    """One answer entry as the value the verifier grades, and whether the typed
    value could be read at all, in the type's ``maths_reader.Notation``."""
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
        value, read = _read(slot, raw, notation), True
    except UnreadableValueError:
        value, read = _NEVER_EQUAL, False
    except ValueOverLimitError as e:
        raise GradeRequestError(f"{where}: {e}") from e
    most = slot["max_items"]
    if read and most is not None and (n := items_in(str(raw))) > most:
        raise GradeRequestError(f"{where}: {n} items; this step takes at most {most}")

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


def _in_its_letters(value: Any, expected: Any) -> Any:
    """``value`` in the letters of the expected answer. One drawn with an assumption
    (x > 0) is not the same symbol to SymPy as a typed x, and 2/x**4 would be wrong."""
    if not (isinstance(value, sympy.Expr) and isinstance(expected, sympy.Expr)):
        return value
    return value.subs({sympy.Symbol(s.name): s for s in expected.free_symbols})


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
    if slot["kind"] in ("set_equality", "set_solution"):
        from worksheets.maths_reader import set_text

        return set_text(expected)
    if slot["pad"] == POINT:
        from worksheets.maths_reader import point_text

        return point_text(expected)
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
    submitted = [_submitted(slot, a, notation) for slot, a in zip(slots, answers)]
    rating = instance.verifier.rate(
        SolutionAttempt(
            steps=[
                SubmittedStep(_in_its_letters(value, expected))
                for (value, _), expected in zip(
                    submitted, instance.verifier.canonicals, strict=True
                )
            ]
        )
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
