"""
Reading what a student types for a point, a set of solutions or an interval, in the
notation taught here and used by the NSC memos, into SymPy. Each number in it goes
through ``worksheets.grading.read_value`` (the whitelist walk, under ``LIMITS``), so
nothing here evaluates text either.

The forms, taken from the memos:

- a point: ``(3 ; 4)``, ``(2,5 ; −1)``: a semicolon between the coordinates, as the
  decimal comma leaves the comma to the numbers;
- solutions: ``x = 2 or x = 6``, ``2 or 6``, ``2 ; 6``;
- a set of points: ``(−3 ; 109) and (3 ; −107)``, also joined by ``or`` or a comma;
- an interval or a union of them: ``x ∈ (−3 ; −1]``, ``[2 ; ∞)``, ``−3 < x < −1``,
  ``1 ≤ x < 3``, ``x ≤ 180``, ``x > 4``, joined by ``or`` or ``∪``; ``x = 2`` is a
  single value among them.
"""

from __future__ import annotations

import re
import unicodedata

import sympy

from worksheets.grading import (
    LIMITS,
    UnreadableValueError,
    ValueOverLimitError,
    read_value,
)

# the most pieces one answer joins: a solution set or a union of intervals
MAX_PIECES = 10

_OR = re.compile(r"\s+or\s+|\s*∪\s*", re.IGNORECASE)
_SOLUTIONS = re.compile(r"\s+or\s+|\s+and\s+|\s*;\s*", re.IGNORECASE)
_POINTS = re.compile(r"\s+or\s+|\s+and\s+|(?<=\))\s*,\s*(?=\()", re.IGNORECASE)
_INFINITY = re.compile(r"^\s*([+-]?)\s*(?:∞|inf(?:inity)?)\s*$", re.IGNORECASE)
# "x ∈ (−3 ; −1]", or the brackets alone
_BRACKETS = re.compile(
    r"^\s*(?:[A-Za-z]\s*(?:∈|ϵ|\bin\b)\s*)?([(\[])\s*([^;]+?)\s*;\s*([^;]+?)\s*([)\]])\s*$"
)
_RELATION = re.compile(r"\s*(<=|>=|≤|≥|<|>|=)\s*")
_LESS = {"<": "<", "≤": "≤", "<=": "≤"}
_MORE = {">": ">", "≥": "≥", ">=": "≥"}
# "4 < x" read as "x > 4"
_FLIP = {"<": ">", "≤": "≥", "<=": ">=", ">": "<", "≥": "≤", ">=": "<="}


def _plain(text: str) -> str:
    if len(text) > LIMITS["length"]:
        raise ValueOverLimitError("length", f"{len(text)} characters")
    s = unicodedata.normalize("NFKC", text).replace("−", "-").replace("–", "-")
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


def _number(text: str) -> sympy.Expr:
    """A bound or a coordinate: a value with no letter in it."""
    if m := _INFINITY.match(text):
        return sympy.oo if m.group(1) != "-" else -sympy.oo
    value = read_value(text)
    if value.free_symbols:
        raise UnreadableValueError(f"{text!r} is not a number")
    return value


def read_point(text: str, size: int) -> tuple:
    """``(3 ; 4)`` as a tuple of ``size`` numbers."""
    s = _plain(text)
    if not (s.startswith("(") and s.endswith(")")):
        raise UnreadableValueError(f"{text!r}: a point is written (x ; y)")
    parts = _pieces(s[1:-1], re.compile(r"\s*;\s*"))
    if len(parts) != size:
        raise UnreadableValueError(f"{text!r} has {len(parts)} coordinates, not {size}")
    return tuple(_number(p) for p in parts)


def read_solutions(text: str) -> frozenset:
    """``x = 2 or x = 6`` (or ``2 or 6``, ``2 ; 6``) as a set of values."""
    return frozenset(read_value(p) for p in _pieces(_plain(text), _SOLUTIONS))


def read_points(text: str, size: int) -> sympy.FiniteSet:
    """``(−3 ; 109) and (3 ; −107)`` as a set of points of ``size`` coordinates."""
    return sympy.FiniteSet(
        *(sympy.Tuple(*read_point(p, size)) for p in _pieces(_plain(text), _POINTS))
    )


def _interval(piece: str) -> sympy.Set:
    if m := _BRACKETS.match(piece):
        left, a, b, right = m.groups()
        lo, hi = _number(a), _number(b)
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
            return sympy.FiniteSet(_number(terms[1 - letters[0]]))
        if letters[0] == 1:  # "4 < x" is "x > 4"
            rel = _FLIP[rel]
        bound = _number(terms[1 - letters[0]])
        if rel in _LESS:
            return sympy.Interval(-sympy.oo, bound, True, _LESS[rel] == "<")
        return sympy.Interval(bound, sympy.oo, _MORE[rel] == ">", True)
    if letters != [1]:
        raise UnreadableValueError(f"{piece!r}: the letter goes between the bounds")
    a, b = _number(terms[0]), _number(terms[2])
    if all(r in _LESS for r in rels):
        return sympy.Interval(a, b, _LESS[rels[0]] == "<", _LESS[rels[1]] == "<")
    if all(r in _MORE for r in rels):
        return sympy.Interval(b, a, _MORE[rels[1]] == ">", _MORE[rels[0]] == ">")
    raise UnreadableValueError(f"{piece!r}: both relations point the same way")


def read_interval(text: str) -> sympy.Set:
    """An interval, a union of them, or single values among them, as a SymPy set."""
    return sympy.Union(*(_interval(p) for p in _pieces(_plain(text), _OR)))
