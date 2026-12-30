"""
Reading what a student types for a point, a set of solutions or an interval, in the
notation of the student's syllabus, into SymPy. Each number in it goes through
``worksheets.grading.read_value`` (the whitelist walk, under ``LIMITS``), so nothing
here evaluates text either.

The NSC forms (``NSC_NOTATION``), taken from the memos:

- a point: ``(3 ; 4)``, ``(2,5 ; −1)``: a semicolon between the coordinates, as the
  decimal comma leaves the comma to the numbers. A comma there is read too where only
  one split is possible: ``(3, −4)``, ``(3,−4)``, and ``(2,5, −1)`` by its space;
- solutions: ``x = 2 or x = 6``, ``2 or 6``, ``2 ; 6``;
- a set of points: ``(−3 ; 109) and (3 ; −107)``, also joined by ``or`` or a comma;
- an interval or a union of them: ``x ∈ (−3 ; −1]``, ``[2 ; ∞)``, ``−3 < x < −1``,
  ``1 ≤ x < 3``, ``x ≤ 180``, ``x > 4``, joined by ``or`` or ``∪``; ``x = 2`` is a
  single value among them;
- every value but one, ``x ≠ 1`` or ``x ∈ ℝ ; x ≠ 1``, and all of them, ``x ∈ ℝ``.

Cambridge (``CAMBRIDGE_NOTATION``, IGCSE 0580 and 0625) writes a decimal point, so
the comma is free: a point is ``(3, 4)`` or ``(2.5, −1)``; solutions are also
``x = 2, x = 6``; brackets ``[2, 5)``. A ``;`` reads there too, as nothing else
could be meant by it; a comma inside a number (``2,5``) is unreadable, not guessed.
Both read ``⩽`` and ``⩾``, the signs Cambridge prints.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

import sympy

from worksheets.grading import (
    LIMITS,
    UnreadableValueError,
    ValueOverLimitError,
    read_value,
)

# the most pieces one answer joins: a solution set or a union of intervals
MAX_PIECES = 10


class UnknownNotationError(KeyError):
    """A syllabus with no typed-answer notation here."""


@dataclass(frozen=True)
class Notation:
    """How one syllabus's students type a value: the decimal mark, and the
    separators (a character class) between a point's coordinates, an interval's
    bounds and a list of solutions."""

    name: str
    decimal_comma: bool
    separators: str

    def __post_init__(self):
        sep = self.separators
        # these depend only on the separators; built once per notation
        object.__setattr__(self, "_split", re.compile(rf"\s*{sep}\s*"))
        object.__setattr__(
            self,
            "_solutions",
            re.compile(rf"\s+or\s+|\s+and\s+|\s*{sep}\s*", re.IGNORECASE),
        )
        # "x ∈ (−3 ; −1]", or the brackets alone
        bound = rf"([^{sep[1:-1]}]+?)"
        object.__setattr__(
            self,
            "_brackets",
            re.compile(
                rf"^\s*(?:[A-Za-z]\s*(?:∈|ϵ|\bin\b)\s*)?([(\[])\s*{bound}\s*{sep}"
                rf"\s*{bound}\s*([)\]])\s*$"
            ),
        )


NSC_NOTATION = Notation("nsc", decimal_comma=True, separators="[;]")
CAMBRIDGE_NOTATION = Notation("cambridge", decimal_comma=False, separators="[,;]")
NOTATIONS = {n.name: n for n in (NSC_NOTATION, CAMBRIDGE_NOTATION)}


def notation_for(syllabus: str) -> Notation:
    """The notation of a syllabus named as a paper's ``curriculum`` names it."""
    try:
        return NOTATIONS[syllabus]
    except KeyError:
        raise UnknownNotationError(
            f"no typed-answer notation for {syllabus!r}; known: {sorted(NOTATIONS)}"
        ) from None


_OR = re.compile(r"\s+or\s+|\s*∪\s*", re.IGNORECASE)
_POINTS = re.compile(r"\s+or\s+|\s+and\s+|(?<=\))\s*,\s*(?=\()", re.IGNORECASE)
_SPACED_COMMA, _ANY_COMMA = re.compile(r",\s+"), re.compile(",")
_INFINITY = re.compile(r"^\s*([+-]?)\s*(?:∞|inf(?:inity)?)\s*$", re.IGNORECASE)
_RELATION = re.compile(r"\s*(<=|>=|≤|≥|<|>|=)\s*")
_LESS = {"<": "<", "≤": "≤", "<=": "≤"}
_MORE = {">": ">", "≥": "≥", ">=": "≥"}
# "4 < x" read as "x > 4"
_FLIP = {"<": ">", "≤": "≥", "<=": ">=", ">": "<", "≥": "≤", ">=": "<="}


# "x ∈ ℝ", alone or before what it leaves out; NFKC makes ℝ a plain R
_ALL_REAL = re.compile(r"^[A-Za-z]\s*(?:∈|ϵ|\bin\b)\s*RR?(?![A-Za-z])\s*(?:[;,]\s*)?")
_ALL_BUT = re.compile(r"^[A-Za-z]\s*(?:≠|!=)(.+)$")


def _plain(text: str) -> str:
    if len(text) > LIMITS["length"]:
        raise ValueOverLimitError("length", f"{len(text)} characters")
    s = unicodedata.normalize("NFKC", text).replace("−", "-").replace("–", "-")
    s = s.replace("⩽", "≤").replace("⩾", "≥")  # the signs Cambridge prints
    if not s.strip():
        raise UnreadableValueError("nothing typed")
    return s.strip()


def _pieces(text: str, sep: re.Pattern) -> list[str]:
    parts = sep.split(text)
    if len(parts) > MAX_PIECES:
        raise ValueOverLimitError("terms", f"{len(parts)} pieces (most {MAX_PIECES})")
    if any(not p.strip() for p in parts):
        raise UnreadableValueError(f"{text!r} has an empty piece")
    return [p.strip() for p in parts]


def _number(text: str, notation: Notation) -> sympy.Expr:
    """A bound or a coordinate: a value with no letter in it."""
    if m := _INFINITY.match(text):
        return sympy.oo if m.group(1) != "-" else -sympy.oo
    value = read_value(text, decimal_comma=notation.decimal_comma)
    if value.free_symbols:
        raise UnreadableValueError(f"{text!r} is not a number")
    return value


def _coordinates(inside: str, size: int, notation: Notation) -> list[str]:
    """The text of each coordinate. With a decimal comma and no semicolon, the commas
    with a space after them separate, or every comma if that gives ``size``."""
    if notation.decimal_comma and ";" not in inside:
        for comma in (_SPACED_COMMA, _ANY_COMMA):
            if len(comma.findall(inside)) == size - 1:
                return _pieces(inside, comma)
    return _pieces(inside, notation._split)


def read_point(text: str, size: int, notation: Notation = NSC_NOTATION) -> tuple:
    """``(3 ; 4)`` (NSC) or ``(3, 4)`` (Cambridge) as a tuple of ``size`` numbers."""
    s = _plain(text)
    if not (s.startswith("(") and s.endswith(")")):
        example = "(x ; y)" if notation.decimal_comma else "(x, y)"
        raise UnreadableValueError(f"{text!r}: a point is written {example}")
    parts = _coordinates(s[1:-1], size, notation)
    if len(parts) != size:
        raise UnreadableValueError(f"{text!r} has {len(parts)} coordinates, not {size}")
    return tuple(_number(p, notation) for p in parts)


def read_solutions(text: str, notation: Notation = NSC_NOTATION) -> frozenset:
    """``x = 2 or x = 6`` (or ``2 or 6``, ``2 ; 6``; Cambridge also ``2, 6``) as a
    set of values."""
    return frozenset(
        read_value(p, decimal_comma=notation.decimal_comma)
        for p in _pieces(_plain(text), notation._solutions)
    )


def read_points(
    text: str, size: int, notation: Notation = NSC_NOTATION
) -> sympy.FiniteSet:
    """``(−3 ; 109) and (3 ; −107)`` as a set of points of ``size`` coordinates."""
    return sympy.FiniteSet(
        *(
            sympy.Tuple(*read_point(p, size, notation))
            for p in _pieces(_plain(text), _POINTS)
        )
    )


def _interval(piece: str, notation: Notation) -> sympy.Set:
    if m := notation._brackets.match(piece):
        left, a, b, right = m.groups()
        lo, hi = _number(a, notation), _number(b, notation)
        if (lo == -sympy.oo and left == "[") or (hi == sympy.oo and right == "]"):
            raise UnreadableValueError(f"{piece!r}: ∞ takes a round bracket")
        return sympy.Interval(lo, hi, left == "(", right == ")")
    parts = _RELATION.split(piece)
    # parts alternate: term, relation, term[, relation, term]
    terms, rels = parts[::2], parts[1::2]
    letters = [i for i, t in enumerate(terms) if re.fullmatch(r"[A-Za-z]", t)]
    if len(letters) != 1 or len(terms) not in (2, 3):
        raise UnreadableValueError(f"{piece!r} is not an interval")
    if len(terms) == 2:
        (rel,) = rels
        if rel == "=":
            return sympy.FiniteSet(_number(terms[1 - letters[0]], notation))
        if letters[0] == 1:  # "4 < x" is "x > 4"
            rel = _FLIP[rel]
        bound = _number(terms[1 - letters[0]], notation)
        if rel in _LESS:
            return sympy.Interval(-sympy.oo, bound, True, _LESS[rel] == "<")
        return sympy.Interval(bound, sympy.oo, _MORE[rel] == ">", True)
    if letters != [1]:
        raise UnreadableValueError(f"{piece!r}: the letter goes between the bounds")
    a, b = _number(terms[0], notation), _number(terms[2], notation)
    if all(r in _LESS for r in rels):
        return sympy.Interval(a, b, _LESS[rels[0]] == "<", _LESS[rels[1]] == "<")
    if all(r in _MORE for r in rels):
        return sympy.Interval(b, a, _MORE[rels[1]] == ">", _MORE[rels[0]] == ">")
    raise UnreadableValueError(f"{piece!r}: both relations point the same way")


def read_interval(text: str, notation: Notation = NSC_NOTATION) -> sympy.Set:
    """An interval, a union of them, or single values among them, as a SymPy set."""
    s = _plain(text)
    if real := _ALL_REAL.match(s):
        s = s[real.end() :]
        if not s:
            return sympy.S.Reals
        if not _ALL_BUT.match(s):
            raise UnreadableValueError(f"{text!r} is not an interval")
    if but := _ALL_BUT.match(s):
        return sympy.S.Reals - sympy.FiniteSet(_number(but[1], notation))
    return sympy.Union(*(_interval(p, notation) for p in _pieces(_plain(text), _OR)))


# ── writing one, as reveal shows it ───────────────────────────────────────────


class UnwritableSetError(TypeError):
    """A set of answers with no typed form here (an infinite family, say)."""


def point_text(point: tuple) -> str:
    """``(3 ; 4)``: a form every notation reads."""
    return f"({' ; '.join(str(c) for c in point)})"


def _piece_text(piece: sympy.Set) -> str:
    lo, hi = piece.start, piece.end
    left, right = "<" if piece.left_open else "≤", "<" if piece.right_open else "≤"
    if lo == -sympy.oo:
        return f"x {right} {hi}"
    if hi == sympy.oo:
        return f"x {left.replace('<', '>').replace('≤', '≥')} {lo}"
    return f"{lo} {left} x {right} {hi}"


def set_text(answers: frozenset | sympy.Set) -> str:
    """A set of answers as a student types it: ``2 or 6``, ``(1 ; 2) or (3 ; 4)``,
    ``x < 1 or 2 ≤ x < 5``, ``x ≠ 3``, ``x ∈ ℝ``. The letter of an interval is x
    whatever the question's: the reader takes any."""
    if not isinstance(answers, sympy.Set) or isinstance(answers, sympy.FiniteSet):
        # default_sort_key: numbers in order, and expressions in the same one each time
        ordered = sorted(map(sympy.sympify, answers), key=sympy.default_sort_key)
        return " or ".join(
            point_text(a) if isinstance(a, sympy.Tuple) else str(a) for a in ordered
        )
    if answers == sympy.S.Reals:
        return "x ∈ ℝ"
    pieces = answers.args if isinstance(answers, sympy.Union) else (answers,)
    left_out = sympy.S.Reals - answers
    if isinstance(left_out, sympy.FiniteSet) and len(left_out) == 1:
        return f"x ≠ {left_out.args[0]}"
    out = []
    for piece in pieces:
        if isinstance(piece, sympy.FiniteSet):
            out += [f"x = {v}" for v in piece]
        elif isinstance(piece, sympy.Interval):
            out.append(_piece_text(piece))
        else:
            raise UnwritableSetError(f"{piece!r} has no typed form")
    return " or ".join(out)
