from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP, Decimal, localcontext
from fractions import Fraction
from typing import Any

import sympy

from .algebra_answers import factored_pair, named_values, split_factor, split_named
from .choices import (
    ChoiceAttemptError,
    ChoiceSpecError,
    blanks_of,
    check_groups,
    check_thresholds,
    count_right,
    full_count,
    groups_right,
    marks_for,
)
from .clock import (
    ClockReadError,
    clock_times,
    direction,
    read_clock,
    read_difference,
    signed_difference,
)
from .exceptions import (
    AnswerFormError,
    AttemptValidationError,
    CanonicalResolutionError,
    OneOfSpecError,
    RoundingRuleError,
    SetPartialRuleError,
)
from .number_words import NumberWordsReadError, number_in_words, spoken
from .points import PointsAttemptError, check_marks, groups_of
from .points import marks_for as points_marks_for
from .quantities import QuantitySpecError
from .quantities import ratio as unit_ratio
from .ratios import RatioReadError, lowest_ratio, read_ratio, same_ratio
from .schemas import (
    MistakeType,
    ProvidedStep,
    SolutionAttempt,
    SolutionRating,
    StepRating,
    SubmittedStep,
    ValidationMode,
)

_DEGREE_SIGNS = str.maketrans({"°": " ", "º": " "})


def _without_degrees(text: str) -> str:
    """``text`` with each degree sign (and the look-alike ordinal º) made a space,
    so "40°" and "90° - x" parse. A space rather than nothing, so "4°0" stays
    unparseable instead of becoming 40."""
    return text.translate(_DEGREE_SIGNS)


def _to_sympy(val: Any) -> sympy.Basic:
    if isinstance(val, sympy.Basic):
        return val
    if isinstance(val, bool):
        return sympy.Integer(1) if val else sympy.Integer(0)
    if isinstance(val, (int, float)):
        return sympy.sympify(val)
    if isinstance(val, str):
        text = val
        if ";" in text:
            # the SA way of writing a point, (2,375; −3): the semicolon separates
            # the coordinates, so a comma is a decimal comma
            text = text.replace(",", ".").replace(";", ",")
        try:
            return sympy.sympify(_without_degrees(text))
        except Exception:
            return sympy.Symbol(text)
    return sympy.sympify(val)


def _as_point(val: Any) -> Any:
    """``val`` through _to_sympy, with a point (a tuple, list or SymPy ``Tuple``,
    typed "(19/8, -3)" or drawn) as a plain tuple of its coordinates."""
    if isinstance(val, (tuple, list, sympy.Tuple)):
        return tuple(val)
    s = _to_sympy(val)
    return tuple(s) if isinstance(s, (tuple, list, sympy.Tuple)) else s


def _coordinatewise(a: Any, b: Any, same: Callable[[Any, Any], bool]) -> bool:
    """Whether two points have the same length and ``same`` holds for each pair of
    coordinates. A point never equals a lone number."""
    return (
        isinstance(a, tuple)
        and isinstance(b, tuple)
        and len(a) == len(b)
        and all(same(x, y) for x, y in zip(a, b))
    )


def _sympy_equal(a: Any, b: Any) -> bool:
    try:
        pa, pb = _as_point(a), _as_point(b)
    except Exception:
        return a == b
    if isinstance(pa, tuple) or isinstance(pb, tuple):
        return _coordinatewise(pa, pb, _sympy_equal)
    try:
        sa, sb = _to_sympy(a), _to_sympy(b)
        diff = sa - sb
        if diff == 0:
            return True
        # the cheap answers first: simplify tries many rewritings, and on a long
        # wrong answer costs a thousand times what two sample values do
        if _differ_at_a_sample(sa, sb):
            return False
        return sympy.expand(diff) == 0 or sympy.simplify(diff) == 0
    except Exception:
        return a == b


# Where two expressions are compared: a value per letter, in order. Not round numbers,
# at which different expressions can agree (x^2 and 2x at 2).
_SAMPLES = (sympy.Rational(37, 13), sympy.Rational(71, 29), sympy.Rational(53, 11))
_SAMPLE_DIGITS = 30
_SAMPLE_GAP = sympy.Float("1e-12")  # far past what is lost in 30 digits


def _differ_at_a_sample(a: sympy.Basic, b: sympy.Basic) -> bool:
    """Whether ``a`` and ``b`` have clearly different values at a sample point, so
    can't be equal: 2x + 3 and 2x + 5 at x = 37/13 are 8.69 and 10.69.

    Only ever a "no". Agreeing at the point, or having no value there, proves
    nothing and is False, for the caller to settle exactly.
    """
    if not (isinstance(a, sympy.Expr) and isinstance(b, sympy.Expr)):
        return False
    letters = sorted(a.free_symbols | b.free_symbols, key=str)
    at = {}
    for i, letter in enumerate(letters):
        value = _SAMPLES[i % len(_SAMPLES)] + i // len(_SAMPLES)
        # a letter declared a whole number or negative is sampled as one
        if letter.is_integer:
            value = sympy.Integer(5 + 2 * i)
        at[letter] = -value if letter.is_negative else value
    # the exact fraction goes in, and rounding comes last: rounded first, 1/(x - 37/13)
    # has a huge value where it has none
    va, vb = (e.subs(at).evalf(_SAMPLE_DIGITS) for e in (a, b))
    if not all(v.is_number and v.is_finite for v in (va, vb)):
        return False
    gap = abs(va - vb)
    return bool(gap > _SAMPLE_GAP * max(1, abs(va), abs(vb)))


# The shapes an answer can be *required* to have, each a test on the top node of its
# expression tree. See _answer_form_ok for why a "simplify" question needs this at all.
#
# Most forms name the head they want. "factorised" is the exception and names the one
# it will not accept: a factorised quadratic is a ``Mul`` for distinct roots,
# a(x − r₁)(x − r₂), but a ``Pow`` for a repeated one, (x − r)², and a bare ``Symbol``
# is the honest factorisation of a·x². Requiring ``Mul`` would therefore reject correct
# work on about one seed in twelve, which is the expensive direction to be wrong in.
# What all of them have in common is the thing the question is asking the student to
# get rid of: the sum.
_ANSWER_FORMS: dict[str, Callable[[sympy.Basic], bool]] = {
    "product": lambda e: isinstance(e, sympy.Mul),
    "sum": lambda e: isinstance(e, sympy.Add),
    "factorised": lambda e: not isinstance(e, sympy.Add),
    # "simplify" an algebraic fraction: top and bottom share no factor with a letter
    # in it. The fraction copied back keeps its common bracket; a number left
    # uncancelled (4p/(2p + 8)) is not judged here, as the source's memos accept it.
    "lowest_terms": lambda e: (
        not sympy.gcd(*sympy.fraction(sympy.together(e))).free_symbols
    ),
    # "to a single trigonometric ratio": a number times one trig function, 2 sin x
    # or −tan 2x. A quotient of ratios, even one equal to it, is not one.
    "single_ratio": lambda e: isinstance(
        e.as_coeff_Mul()[1],
        sympy.functions.elementary.trigonometric.TrigonometricFunction,
    ),
}


def _answer_form_ok(value: Any, form: str | None) -> bool:
    """Does an answer have the shape the question asked for?

    ``symbolic_equality`` is blind to form, and for most questions that is exactly
    right — 1/2 and 0,5 are the same answer. But "simplify" asks for a *form*, and
    the unsimplified expression is symbolically equal to its own simplification:
    ``sin4x − sin10x`` and ``−2cos7x·sin3x`` differ by zero, so copying the question
    back off the page would score the mark. Where the instruction names a form, the
    top-level node has to match it.

    Deliberately shallow: it checks the outermost node and nothing else. A deeper
    "is this really simpler" judgement is not decidable in general, and a gate that
    pretends otherwise would fail correct work.
    """
    if form is None:
        return True
    ok = _ANSWER_FORMS.get(form)
    if ok is None:
        raise AnswerFormError(
            form, f"not a known answer form — pick one of {sorted(_ANSWER_FORMS)}"
        )
    try:
        return ok(_to_sympy(value))
    except Exception:
        return False


# Generous defaults for the symbolic grader's decimal fallback (see
# _numeric_close). Chosen to accept a calculator answer rounded to 2 decimals
# (e.g. 7.07 for √50, 1.41 for √2) while rejecting a sloppier 1-dp value. A
# problem that tests exact/surd form sets ``require_exact_form`` to opt out. A whole
# number has nothing to round, so it gets neither default (see _whole_close).
_DECIMAL_ABS_TOL = 5e-3
_DECIMAL_REL_TOL = 1e-3
# Room for the float error in a difference, so a bound is met when it is met
# exactly: 0.18 for 7/40 is off by exactly 0.005, but 0.18 - 0.175 in floats is
# 0.0050000000000000044.
_FLOAT_SLACK = 1e-9

# set_equality partial-credit rules (a step's "set_partial")
SET_PARTIAL_RULES = frozenset({"per_element", "mark_off_per_error"})


def _is_whole(value: Any) -> bool:
    """Whether a canonical is a whole number known exactly: 12 or √144, but not the
    float 12.0, which a calculation may only have landed on."""
    s = _to_sympy(value)
    return isinstance(s, sympy.Expr) and s.is_integer is True and s.is_number


def _whole_close(student: Any, canonical: Any, spec: "_StepSpec") -> bool:
    """``_numeric_close`` for a whole-number canonical: exact (3268 is not 3267),
    bar the float error of a computed answer, unless the step sets a ``tolerance``
    or ``rel_tol`` of its own. Compared exactly, as floats run out of digits."""
    s = _exact_number(student)
    if s is None:
        return False
    c = _to_sympy(canonical)
    diff = abs(sympy.N(s - c, _ROUNDING_DIGITS))
    if not (diff.is_real and diff.is_finite):
        return False
    return bool(diff <= max(_FLOAT_SLACK, spec.tolerance, spec.rel_tol * abs(c)))


def _numeric_close(student: Any, canonical: Any, spec: "_StepSpec") -> bool:
    """Fallback for ``symbolic_equality``: does the student's *decimal* match the
    canonical *number* within tolerance?

    Only fires when both sides evaluate to a finite real number — a symbolic
    answer with a free symbol (e.g. a tangent line ``m·x + c``) is not float-able,
    so ``float(...)`` raises and this returns ``False``, leaving such graders
    strictly symbolic. This is how "√50 and 7.07 both score" without loosening
    equation/expression grading. A point is compared coordinate by coordinate,
    each coordinate passing exactly or within tolerance, so (2.375; −3) scores for
    (19/8; −3). A whole-number canonical has no room at all: see _whole_close.
    """
    try:
        ps, pc = _as_point(student), _as_point(canonical)
    except Exception:
        return False
    if isinstance(ps, tuple) or isinstance(pc, tuple):
        return _coordinatewise(
            ps,
            pc,
            lambda s, c: _sympy_equal(s, c) or _numeric_close(s, c, spec),
        )
    try:
        s = float(_to_sympy(student))
        c = float(_to_sympy(canonical))
    except (TypeError, ValueError):
        return False
    if s != s or c != c or s in (float("inf"), float("-inf")):  # NaN / inf guard
        return False
    if s == 0 and c != 0:
        # 0,00 is a two-place rounding of 0,004, but an answer that isn't zero
        # never scores as zero: it says the event can't happen
        return False
    if _is_whole(canonical):
        return _whole_close(student, canonical, spec)
    abs_tol = spec.tolerance or _DECIMAL_ABS_TOL
    rel_tol = spec.rel_tol or _DECIMAL_REL_TOL
    diff = abs(s - c) - _FLOAT_SLACK * max(1.0, abs(c))
    return diff <= abs_tol or diff <= rel_tol * abs(c)


# ── a rounded answer (Cambridge's accuracy rule) ─────────────────────────────
#
# Cambridge 0580's front page: a non-exact answer to 3 significant figures, an
# angle in degrees to 1 decimal place, unless the question says otherwise. Its
# mark schemes then accept "the rounded value or a range of more accurate values":
# 49.4 or 49.39 to 49.40 for 49.398…°, 22.4 or 22.36 to 22.37 for 22.368…. The
# range is the true value taken one figure further, down and up, so an answer
# rounded too early (49.35, which rounds to 49.4 but came from a rounded working
# value) is out, as it is on the paper. A ``rounded_equality`` step names the
# accuracy (``sf`` or ``dp``) and holds the exact value as its canonical; a value
# typed exactly (a fraction, a surd) is the true value and passes too.
#
# Cambridge 0625's mark schemes are looser: any answer that rounds to the MS value
# at its accuracy earns the mark (265 and 274 both earn 270's), however early the
# working was rounded. A step opts in with ``"accept": "rounds_to"``; the default,
# ``"range"``, is 0580's rule above.

ACCEPT_RULES = ("range", "rounds_to")

_ROUNDING_DIGITS = 40  # the true value's precision: far past any figure graded


def _true_decimal(canonical: Any) -> Decimal:
    """``canonical`` as a 40-digit Decimal, raising ``RoundingRuleError`` if it is
    not a finite real number."""
    try:
        v = sympy.N(_to_sympy(canonical), _ROUNDING_DIGITS)
    except Exception as e:
        raise RoundingRuleError(canonical, "the canonical does not evaluate") from e
    if not (v.is_real and v.is_finite):
        raise RoundingRuleError(canonical, "the canonical is not a finite real number")
    return Decimal(str(v))


# the step kinds whose number is asked for to an accuracy
_ROUNDED_KINDS = ("rounded_equality", "quantity")


def accuracy_of(spec_dict: dict) -> tuple[str, int] | None:
    """The step's accuracy, ``("sf", n)`` or ``("dp", n)``; None for a step that
    names none, which only a step kind outside ``_ROUNDED_KINDS`` may do."""
    given = [k for k in ("sf", "dp") if k in spec_dict]
    kind = spec_dict.get("kind", "symbolic_equality")
    if kind not in _ROUNDED_KINDS:
        if given:
            raise RoundingRuleError(
                given, f"only a rounded_equality step takes sf or dp, not {kind}"
            )
        return None
    if len(given) != 1:
        raise RoundingRuleError(given, f"a {kind} step names one of sf, dp")
    key = given[0]
    n = spec_dict[key]
    least = 1 if key == "sf" else 0
    if not isinstance(n, int) or isinstance(n, bool) or n < least:
        raise RoundingRuleError((key, n), f"{key} is a whole number from {least}")
    return key, n


def accept_of(spec_dict: dict) -> str:
    """The step's acceptance rule: ``"range"`` (0580's, the default) or
    ``"rounds_to"`` (0625's); only a rounded kind of step names one."""
    kind = spec_dict.get("kind", "symbolic_equality")
    if "accept" not in spec_dict:
        return "range"
    rule = spec_dict["accept"]
    if kind not in _ROUNDED_KINDS:
        raise RoundingRuleError(
            rule, f"only a rounded_equality step takes accept, not {kind}"
        )
    if rule not in ACCEPT_RULES:
        raise RoundingRuleError(rule, f"accept is one of {list(ACCEPT_RULES)}")
    return rule


def _place(v: Decimal, accuracy: tuple[str, int]) -> int:
    """The power of ten of the last figure kept: -1 for 1 dp; for 3 sf of
    22.36…, -1 too (the tenths)."""
    key, n = accuracy
    return -n if key == "dp" else v.adjusted() - n + 1


def _quantize(v: Decimal, place: int, rounding: str) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = 2 * _ROUNDING_DIGITS
        return v.quantize(Decimal(1).scaleb(place), rounding=rounding)


def rounded_text(canonical: Any, accuracy: tuple[str, int]) -> str:
    """The answer as the paper wants it written: ``canonical`` rounded half up to
    ``accuracy`` (``("sf", 3)`` or ``("dp", 1)``), e.g. "49.4" or "500"; in
    positional notation, so 1499.9 to 3 sf is "1500", not Decimal's "1.50E+3"."""
    v = _true_decimal(canonical)
    return format(_quantize(v, _place(v, accuracy), ROUND_HALF_UP), "f")


def _exact_number(value: Any) -> sympy.Basic | None:
    """A student's value as an exact SymPy number: a typed decimal is already a
    Rational; a float is read through its printed digits, as typed text is. None
    for anything that is not a number (a symbol, an equation, a point)."""
    if isinstance(value, float):
        return sympy.Rational(repr(value))
    try:
        s = _to_sympy(value)
    except Exception:
        return None
    if isinstance(s, sympy.Float):
        return sympy.Rational(str(s))
    return s if isinstance(s, sympy.Expr) and s.is_number else None


def _rate_rounded(student: Any, spec: "_StepSpec") -> MistakeType:
    """``correct`` for the rounded value, a value in the range one figure further,
    or the exact value; ``semantic_error`` for a value within a unit of the last
    figure kept (the right number, at the wrong accuracy or rounded too early);
    ``computation_error`` otherwise."""
    return _rate_rounded_to(
        student, spec.true_value, spec.place, spec.canonical, spec.accept
    )


def _rounds_at(x: Fraction, place: int) -> Decimal:
    """``x`` rounded half up at ``place``, worked to well past any figure graded."""
    with localcontext() as ctx:
        ctx.prec = 2 * _ROUNDING_DIGITS
        d = Decimal(x.numerator) / Decimal(x.denominator)
    return _quantize(d, place, ROUND_HALF_UP)


def _rate_rounded_to(
    student: Any, v: Decimal, place: int, canonical: Any, accept: str = "range"
) -> MistakeType:
    """``_rate_rounded`` against the true value ``v`` (``canonical`` as a
    Decimal), its last figure kept at ``place``, under the ``accept`` rule."""
    s = _exact_number(student)
    if s is None:
        return MistakeType.computation_error
    if s.is_Rational:
        x = Fraction(int(s.p), int(s.q))
        lo = Fraction(_quantize(v, place - 1, ROUND_FLOOR))
        hi = Fraction(_quantize(v, place - 1, ROUND_CEILING))
        rounded = _quantize(v, place, ROUND_HALF_UP)
        if x == Fraction(rounded) or lo <= x <= hi:
            return MistakeType.correct
        if accept == "rounds_to" and _rounds_at(x, place) == rounded:
            return MistakeType.correct
        near = abs(x - Fraction(v)) <= Fraction(Decimal(1).scaleb(place))
        return MistakeType.semantic_error if near else MistakeType.computation_error
    # an exact form (a surd, an inverse tan): the true value itself, or nothing
    try:
        gap = abs(sympy.N(s - _to_sympy(canonical), _ROUNDING_DIGITS))
    except Exception:
        return MistakeType.computation_error
    if gap.is_number and gap < sympy.Float(10) ** (-_ROUNDING_DIGITS // 2):
        return MistakeType.correct
    return MistakeType.computation_error


def accepted_range(
    value: Any, accuracy: tuple[str, int]
) -> tuple[Decimal, Decimal, bool]:
    """The numbers the ``"rounds_to"`` rule takes for a positive ``value``, as
    ``(from, to, whether "to" itself counts)``: all that round half up to its
    rounded value, and the range one figure further (``_rate_rounded_to``)."""
    v = _true_decimal(value)
    if v <= 0:
        raise QuantitySpecError(f"a quantity's number is positive, got {value}")
    place = _place(v, accuracy)
    rounded = _quantize(v, place, ROUND_HALF_UP)
    half = Decimal(5).scaleb(place - 1)
    lo = min(rounded - half, _quantize(v, place - 1, ROUND_FLOOR))
    hi = _quantize(v, place - 1, ROUND_CEILING)
    return lo, max(rounded + half, hi), hi >= rounded + half


def quantity_ranges(
    spec_dict: dict, value: Any
) -> dict[str, tuple[Decimal, Decimal, bool]]:
    """The numbers a ``quantity`` step takes in each unit it offers that measures
    the same thing as its answer (``value``, in the step's ``unit``). The rounding is
    judged in the unit picked."""
    own, offered = spec_dict["unit"], spec_dict["units"]
    if own not in offered:
        raise QuantitySpecError(f"the answer's unit {own!r} is not offered: {offered}")
    if accept_of(spec_dict) != "rounds_to":
        raise QuantitySpecError('a quantity step accepts by "rounds_to"')
    accuracy = accuracy_of(spec_dict)
    ranges = {}
    for unit in offered:
        times = unit_ratio(own, unit)
        if times is not None:
            ranges[unit] = accepted_range(sympy.sympify(value) * times, accuracy)
    return ranges


def _within(x: Fraction, taken: tuple[Decimal, Decimal, bool]) -> bool:
    lo, hi, closed = taken
    return Fraction(lo) <= x < Fraction(hi) or (closed and x == Fraction(hi))


FIGURES_SHIFT = 12  # the powers of ten, either way, that right figures may be out by


def _rate_quantity(
    student: Any, spec: "_StepSpec", step_index: int
) -> tuple[MistakeType, int]:
    """A number and a unit, ``{"number": ..., "unit": ...}`` (either None when not
    given). All the marks for a number right in the unit picked, whichever that is
    ("1.4 N/cm²" or "14 000 Pa"); ``figures_marks`` for the right figures with the
    wrong unit, none, or the wrong power of ten (Cambridge's C1: the method was
    right); nothing for a unit alone."""
    if not isinstance(student, dict) or set(student) != {"number", "unit"}:
        raise AttemptValidationError(
            step_index, f"quantity expects a number and a unit, got {student!r}"
        )
    unit = student["unit"]
    if unit is not None and unit not in spec.units:
        raise AttemptValidationError(
            step_index, f"{unit!r} is not one of the units offered: {spec.units}"
        )
    s = None if student["number"] is None else _exact_number(student["number"])
    if s is None or not s.is_Rational:
        return MistakeType.computation_error, 0
    x = Fraction(int(s.p), int(s.q))
    if unit in spec.ranges and _within(x, spec.ranges[unit]):
        return MistakeType.correct, spec.marks_possible
    own = next(iter(spec.ranges.values()))
    shifts = range(-FIGURES_SHIFT, FIGURES_SHIFT + 1)
    if any(_within(x * Fraction(10) ** k, own) for k in shifts):
        return MistakeType.semantic_error, spec.figures_marks
    return MistakeType.computation_error, 0


def _rate_rounded_carried(
    student: Any,
    spec: "_StepSpec",
    mistake: MistakeType,
    ca_values: dict[int, Any],
    validation_mode: ValidationMode,
) -> MistakeType:
    """A carried-forward ``rounded_equality`` step (Cambridge's ecf): ``mistake``,
    the rating against the step's own true value, checked again against the value
    the student's earlier steps give, to the same accuracy. Right from the
    student's own values is ``ca_correct``; right only from the true ones is
    ``correct`` in lenient mode, as on a symbolic step. Wrong both ways, a
    ``semantic_error`` either way (the right number, rounded wrongly) wins."""
    ca = _eval_symbolic(spec.symbolic_expr, ca_values, spec.depends_on)
    v = _true_decimal(ca)
    if v == spec.true_value:  # the earlier steps were right: nothing carried
        return mistake
    carried = _rate_rounded_to(student, v, _place(v, spec.accuracy), ca, spec.accept)
    if carried is MistakeType.correct:
        return (
            MistakeType.correct
            if mistake is MistakeType.correct
            else (MistakeType.ca_correct)
        )
    if mistake is MistakeType.correct:
        if validation_mode == ValidationMode.LENIENT:
            return MistakeType.correct
        return MistakeType.semantic_error
    if MistakeType.semantic_error in (mistake, carried):
        return MistakeType.semantic_error
    return MistakeType.computation_error


def _eval_symbolic(
    expr: sympy.Basic,
    ca_values: dict[int, Any],
    depends_on: list[int],
) -> Any:
    subs = {
        sympy.Symbol(f"step{j}_result"): _to_sympy(ca_values[j]) for j in depends_on
    }
    result = expr.subs(subs)
    if result.is_Number:
        return int(result) if result.is_Integer else float(result)
    return result


def _answer_param(params: dict, kind: str, key: str) -> Any:
    """Resolve the canonical answer from a conventional key (``answer``/``correct``).

    Falls back to the sole param when there is exactly one (unambiguous). Raises
    rather than silently grabbing the first of several — guessing an answer out of
    {sequence_type, a, d, n} is how a verifier ends up comparing 33 to 'arithmetic'.
    """
    if key in params:
        return params[key]
    if len(params) == 1:
        return next(iter(params.values()))
    raise CanonicalResolutionError(
        kind,
        list(params.keys()),
        f"no '{key}' param and {len(params)} params are ambiguous; add an "
        f"'{key}' param to the generator or a 'param_key' to the verifier spec",
    )


def _set_canonical(params: dict) -> frozenset:
    """Canonical answer set for set_equality.

    Prefers the ``root*`` convention (root1, root2, ...). Falls back to the sole
    param when there is exactly one (a collection becomes the set; a scalar a
    singleton). Raises rather than the old ``frozenset(params.values())`` guess,
    which silently swept unrelated fields (e.g. leading_coeff) into the answer.
    """
    root_vals = [v for k, v in params.items() if k.startswith("root")]
    if root_vals:
        return frozenset(root_vals)
    if len(params) == 1:
        sole = next(iter(params.values()))
        if isinstance(sole, (set, frozenset, list, tuple)):
            return frozenset(sole)
        return frozenset({sole})
    raise CanonicalResolutionError(
        "set_equality",
        list(params.keys()),
        "no 'root*' params; cannot tell which fields form the answer set — name "
        "them root1/root2/... or give the verifier a 'param_key'",
    )


def _value_and_reason_canonical(spec: dict, params: dict) -> dict:
    """Canonical for the compound ``value_and_reason`` step: ``{"value","reason"}``.

    Resolves the value from ``value_key`` (default ``answer``) and the reason *id*
    from ``reason_key`` (default ``reason``), and validates that id against the
    closed ``reason_set`` up front — a reason id the set doesn't know is an
    authoring bug, surfaced at instantiation rather than silently mis-graded.
    """
    vkey = spec.get("value_key", "answer")
    rkey = spec.get("reason_key", "reason")
    for k in (vkey, rkey):
        if k not in params:
            raise CanonicalResolutionError(
                "value_and_reason",
                list(params.keys()),
                f"names '{k}' but the generator produced no such param",
            )
    reason_set = spec.get("reason_set")
    if not isinstance(reason_set, dict) or not reason_set:
        raise CanonicalResolutionError(
            "value_and_reason",
            list(params.keys()),
            "requires a non-empty 'reason_set' dict {canonical_id: [surfaces]}",
        )
    reason_id = params[rkey]
    if reason_id not in reason_set:
        raise CanonicalResolutionError(
            "value_and_reason",
            list(reason_set.keys()),
            f"canonical reason id '{reason_id}' is not a key in the reason_set",
        )
    for needs, may_add in reason_routes(spec, reason_id):
        unknown = sorted((needs | may_add) - reason_set.keys())
        if unknown:
            raise CanonicalResolutionError(
                "value_and_reason",
                list(reason_set.keys()),
                f"a reason route names {unknown}, not keys in the reason_set",
            )
    return {"value": params[vkey], "reason": reason_id}


def reason_routes(spec: dict, canonical_id: str) -> list[tuple[frozenset, frozenset]]:
    """The ways a ``value_and_reason`` step's reason earns its mark, each a pair
    ``(needs, may_add)``: the reason names every theorem in ``needs`` and nothing
    outside ``needs | may_add``.

    The first route is the expected theorem, with ``reason_may_add``: the theorems
    the part's own working also writes (the triangle after "tan ⊥ radius" gives
    M̂), which a reason may name beside it but which earn nothing alone.
    ``reason_routes`` adds the other valid routes, each ``{"needs": [...],
    "may_add": [...]}``. They are fixed per step, so they suit a step whose
    expected theorem is the same in every variant. Without either key the one
    route is the expected theorem alone.
    """
    routes = [(frozenset({canonical_id}), frozenset(spec.get("reason_may_add", ())))]
    for route in spec.get("reason_routes", ()):
        routes.append((frozenset(route["needs"]), frozenset(route.get("may_add", ()))))
    return routes


def _compute_canonicals(specs: list[dict], params: dict) -> list[Any]:
    canonicals: list[Any] = []
    for spec in specs:
        depends_on = spec.get("depends_on")
        symbolic_expr_str = spec.get("symbolic_expr")
        kind = spec.get("kind", "symbolic_equality")

        if depends_on is not None and symbolic_expr_str is not None:
            expr = sympy.sympify(symbolic_expr_str)
            prior = {j: canonicals[j] for j in depends_on}
            canonical = _eval_symbolic(expr, prior, depends_on)
        elif "param_key" in spec:
            key = spec["param_key"]
            if key not in params:
                raise CanonicalResolutionError(
                    kind,
                    list(params.keys()),
                    f"verifier names param_key '{key}', but the generator "
                    f"produced no such param",
                )
            canonical = params[key]
        elif kind == "mcq":
            canonical = _answer_param(params, kind, "correct")
        elif kind == "choices":
            canonical = _answer_param(params, kind, "blanks")
        elif kind == "points":
            canonical = _answer_param(params, kind, "points")
        elif kind == "exact_equality":
            canonical = _answer_param(params, kind, "answer")
        elif kind == "self_graded":
            canonical = True
        elif kind == "set_equality":
            canonical = _set_canonical(params)
        elif kind == "set_solution":
            canonical = _answer_param(params, kind, "solution")
        elif kind == "value_and_reason":
            canonical = _value_and_reason_canonical(spec, params)
        elif not params:
            canonical = 0
        else:  # symbolic, numeric and rounded equality, and unknown kinds
            canonical = _answer_param(params, kind, "answer")

        canonicals.append(canonical)
    return canonicals


def _extract_student_set(value: Any) -> frozenset:
    if isinstance(value, frozenset):
        return value
    if isinstance(value, set):
        return frozenset(value)
    if isinstance(value, dict):
        for v in value.values():
            if isinstance(v, (set, frozenset)):
                return frozenset(v)
        return frozenset(value.values())
    return frozenset({value})


def _exact_rational(value: Any) -> sympy.Rational | None:
    """The exact rational ``value`` denotes, or None if it does not denote one.

    A terminating decimal is read through its *printed* digits, so 3.5 becomes
    7/2 rather than the binary float's true expansion. A surd, a symbol, a word
    and a non-terminating decimal all return None and stay matched exactly.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, sympy.Integer)):
        return sympy.Integer(int(value))
    if isinstance(value, sympy.Rational):
        return value
    if isinstance(value, (float, Decimal, sympy.Float)):
        return sympy.Rational(str(value))
    if isinstance(value, Fraction):
        return sympy.Rational(value.numerator, value.denominator)
    if isinstance(value, str):
        try:
            parsed = sympy.sympify(_without_degrees(value).strip())
        except (sympy.SympifyError, SyntaxError, TypeError, ValueError):
            return None
        if isinstance(parsed, sympy.Float):
            return sympy.Rational(str(parsed))
        return parsed if isinstance(parsed, sympy.Rational) else None
    return None


def _set_element_key(value: Any) -> Any:
    """Hashable match key for one ``set_equality`` element.

    The set graders match by hash — that is what lets partial credit be counted
    as the size of the intersection — and hashing is exact, so 3.5 and
    ``Rational(7, 2)`` are the same number but neither equal nor alike-hashed.
    Every element that denotes a rational is therefore keyed by its reduced
    numerator and denominator, and a tuple is keyed coordinate-wise, so an (x, y)
    pair with a rational coordinate is gradable from a calculator decimal.
    Anything else is returned untouched and still matched exactly.
    """
    if isinstance(value, tuple):
        return tuple(_set_element_key(v) for v in value)
    q = _exact_rational(value)
    return ("q", q.p, q.q) if q is not None else value


def _as_solution_set(value: Any) -> sympy.Set:
    """Coerce an answer into a SymPy ``Set`` for ``set_solution`` grading.

    Accepts a SymPy set directly (``Interval``/``Union``/``FiniteSet`` — an
    inequality's true solution), a string that sympifies to one, or a finite
    collection / scalar (→ ``FiniteSet``). Unlike ``_extract_student_set`` this
    keeps interval structure and endpoint openness, which are the whole point.
    """
    if isinstance(value, sympy.Set):
        return value
    if isinstance(value, str):
        parsed = sympy.sympify(_without_degrees(value))
        if isinstance(parsed, sympy.Set):
            return parsed
        return sympy.FiniteSet(parsed)
    if isinstance(value, (set, frozenset, list, tuple)):
        return sympy.FiniteSet(*value)
    return sympy.FiniteSet(value)


def _solution_sets_equal(a: sympy.Set, b: sympy.Set) -> bool:
    """Robust set equality that sidesteps the ``symbolic_equality`` trap the
    ``quadratic_inequality`` docstring warns about: ``simplify(A - A)`` is
    ``EmptySet`` and ``EmptySet == 0`` is ``False`` → a false negative on a
    *correct* set. Compare by mutual subset (decidable for real intervals),
    falling back to structural equality when SymPy can't decide."""
    left = a.is_subset(b)
    right = b.is_subset(a)
    if left is None or right is None:
        return bool(a == b)
    return bool(left and right)


def _normalize_string(value: str, normalize: list[str]) -> str:
    s = unicodedata.normalize("NFC", value).lower()
    if "pinyin" in normalize:
        from .normalizers.pinyin import normalize as _pinyin_normalize

        s = _pinyin_normalize(s)
    if "accents" in normalize or "tone_marks" in normalize:
        s = unicodedata.normalize("NFD", s)
        s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    if "whitespace" in normalize:
        s = " ".join(s.split())
    return s


def _rate_common_factor(spec: "_StepSpec", student: Any) -> tuple[MistakeType, int]:
    """A pair (factor, bracket), its text, or any other expression, which has no
    factor taken out. An equal answer not fully factorised is the wrong form."""
    factor, bracket = spec.canonical
    if isinstance(student, str) and (split := split_factor(student)) is not None:
        student = split
    taken_out = isinstance(student, (tuple, list)) and len(student) == 2
    value = student[0] * _to_sympy(student[1]) if taken_out else student
    if not _sympy_equal(value, factor * bracket):
        return MistakeType.computation_error, 0
    if taken_out and abs(student[0]) == factor:
        return MistakeType.correct, spec.marks_possible
    return MistakeType.semantic_error, 0


def _rate_named_values(spec: "_StepSpec", student: Any) -> tuple[MistakeType, int]:
    """Every value right earns the marks; one right, or a full set that satisfies one
    of the equations, earns one (Cambridge's A1, or its SC1)."""
    if isinstance(student, str):
        student = split_named(student)
    if not isinstance(student, dict):
        return MistakeType.computation_error, 0
    wanted = spec.canonical
    right = wanted.right(student)
    if right == len(wanted.values) == len(student):
        return MistakeType.correct, spec.marks_possible
    some = right > 0 or wanted.fits_an_equation(student)
    return MistakeType.computation_error, 1 if some else 0


def _any_of(canonical: Any) -> tuple[int, ...]:
    """A ``one_of`` step's own right answers, smallest first, checked."""
    if not isinstance(canonical, (tuple, list, set, frozenset)) or not all(
        type(v) is int for v in canonical
    ):
        raise OneOfSpecError(canonical)
    if len(set(canonical)) != len(canonical) or len(canonical) < 2:
        raise OneOfSpecError(canonical)
    return tuple(sorted(canonical))


class _StepSpec:
    def __init__(self, spec_dict: dict, canonical: Any) -> None:
        self.kind: str = spec_dict.get("kind", "symbolic_equality")
        self.marks_possible: int = spec_dict.get("marks_possible", 1)
        self.canonical = canonical
        self.depends_on: list[int] | None = spec_dict.get("depends_on")
        raw_expr = spec_dict.get("symbolic_expr")
        self.symbolic_expr: sympy.Basic | None = (
            sympy.sympify(raw_expr) if raw_expr is not None else None
        )
        self.normalize: list[str] = spec_dict.get("normalize", [])
        self.tolerance: float = spec_dict.get("tolerance", 0.0)
        self.rel_tol: float = spec_dict.get("rel_tol", 0.0)
        self.partial_credit: bool = spec_dict.get("partial_credit", True)
        # set_equality's partial rule. The default ("per_element") gives a mark per
        # right element; "mark_off_per_error" starts from full marks and takes one
        # off per value wrong or missing (Cambridge: "B1 for 2 correct" of 3).
        self.set_partial: str = spec_dict.get("set_partial", "per_element")
        if self.set_partial not in SET_PARTIAL_RULES:
            raise SetPartialRuleError(
                self.set_partial,
                f"set_partial must be one of {sorted(SET_PARTIAL_RULES)}",
            )
        # symbolic_equality accepts a decimal equivalent of a numeric answer by
        # default (generous, matching DBE marking). A problem that requires exact
        # / surd form ("leave your answer in simplest surd form") sets this True.
        self.require_exact_form: bool = spec_dict.get("require_exact_form", False)
        # A "simplify to a product / a sum" step also constrains the answer's shape;
        # symbolic equality alone cannot tell a simplification from its own input.
        self.answer_form: str | None = spec_dict.get("answer_form")
        # A correct answer that implies the method marks before it (Cambridge: "a
        # correct answer earns full marks"; the M ticks are implied). Opt-in on the
        # answer step: when it earns all its marks, every earlier step of the same
        # part earns all of its own. Wrong, the earlier steps keep their own marks.
        self.part: str | None = spec_dict.get("part")
        self.implies_earlier: bool = spec_dict.get("implies_earlier", False)
        # the same, from part of the marks: the least number of its marks at which
        # the step implies the earlier ones (Cambridge: "B2 for the size alone", of 3)
        self.implies_from: int | None = spec_dict.get("implies_from")
        # rounded_equality: the accuracy asked for and the true value it rounds
        self.accuracy = accuracy_of(spec_dict)
        self.accept = accept_of(spec_dict)
        if self.accuracy is not None:
            self.true_value = _true_decimal(canonical)
            self.place = _place(self.true_value, self.accuracy)
        if self.answer_form is not None and not _answer_form_ok(
            self.canonical, self.answer_form
        ):
            raise AnswerFormError(
                self.answer_form,
                f"the step's own canonical answer {self.canonical!r} is not a "
                f"{self.answer_form}, so every correct answer would be rejected",
            )
        # value_and_reason compound step (see _rate_submitted_step): the value
        # facet reuses an existing comparator; the reason facet is closed-set
        # membership against reason_set, split into value_marks + reason_marks.
        self.value_kind: str = spec_dict.get("value_kind", "symbolic_equality")
        self.value_marks: int = spec_dict.get("value_marks", 1)
        self.reason_set: dict = spec_dict.get("reason_set") or {}
        self.reason_routes = (
            reason_routes(spec_dict, canonical["reason"])
            if self.kind == "value_and_reason"
            else []
        )
        self.reason_marks: int = spec_dict.get(
            "reason_marks", self.marks_possible - self.value_marks
        )
        # choices: the blanks (problem_instantiation_tool.choices), and the counts
        # each mark needs where it isn't one mark per right pick, or the groups of
        # blanks that share a mark
        self.thresholds: tuple[int, ...] | None = None
        self.groups: tuple[tuple[int, ...], ...] | None = None
        if self.kind == "choices":
            self.canonical = blanks_of(canonical)
            raw = spec_dict.get("thresholds")
            self.thresholds = None if raw is None else tuple(raw)
            check_thresholds(self.thresholds, self.marks_possible)
            split = spec_dict.get("groups")
            self.groups = None if split is None else tuple(tuple(g) for g in split)
            check_groups(self.groups, self.canonical, self.marks_possible)
            if self.groups is not None and self.thresholds is not None:
                raise ChoiceSpecError("a choices step has groups or thresholds")
            needs = self.thresholds[-1] if self.thresholds else self.marks_possible
            if needs > full_count(self.canonical):
                raise ChoiceSpecError(
                    f"a fully right answer counts {full_count(self.canonical)}, "
                    f"short of the {needs} that full marks need"
                )
        # points: the memo's points in groups, each with a cap
        # (problem_instantiation_tool.points); the student ticks the ones they made
        if self.kind == "points":
            self.canonical = groups_of(canonical)
            check_marks(self.canonical, self.marks_possible)
        # ratio: whole numbers a : b in lowest terms (problem_instantiation_tool.ratios)
        if self.kind == "ratio":
            self.canonical = lowest_ratio(canonical)
        # number_words: a whole number written in words
        # (problem_instantiation_tool.number_words); the canonical is the number
        if self.kind == "number_words":
            self.spoken = spoken(number_in_words(canonical))
        # clock_time and time_difference (problem_instantiation_tool.clock): minutes
        # after midnight, any of several right; signed minutes, + for ahead
        if self.kind == "clock_time":
            self.canonical = clock_times(canonical)
        if self.kind == "time_difference":
            self.canonical = signed_difference(canonical)
        # quantity: a number with a unit picked from ``units``
        # (problem_instantiation_tool.quantities), taken in any that fits
        if self.kind == "quantity":
            if "depends_on" in spec_dict:
                raise QuantitySpecError("a quantity step carries nothing forward yet")
            self.units: tuple[str, ...] = tuple(spec_dict["units"])
            self.ranges = quantity_ranges(spec_dict, canonical)
            self.figures_marks: int = spec_dict.get("figures_marks", 0)
            if not 0 <= self.figures_marks < self.marks_possible:
                raise QuantitySpecError(
                    f"figures_marks {self.figures_marks} of {self.marks_possible}"
                )
        # one_of: several whole numbers, any one of which is a full answer
        if self.kind == "one_of":
            self.canonical = _any_of(canonical)
        # common_factor and named_values (problem_instantiation_tool.algebra_answers):
        # a factor and its bracket kept apart; the solution of simultaneous equations
        if self.kind == "common_factor":
            self.canonical = factored_pair(canonical)
        if self.kind == "named_values":
            self.canonical = named_values(canonical)


def _value_facet_ok(student: Any, canonical: Any, spec: "_StepSpec") -> bool:
    """The value half of a value_and_reason step, via an existing comparator."""
    kind = spec.value_kind
    if kind == "numeric_equality":
        try:
            c = float(canonical)
            diff = abs(float(student) - c)
        except (TypeError, ValueError):
            return False
        return diff <= spec.tolerance or diff <= spec.rel_tol * abs(c)
    if kind == "exact_equality":
        return _normalize_string(str(student), spec.normalize) == _normalize_string(
            str(canonical), spec.normalize
        )
    # symbolic_equality (default) — same generous decimal fallback as a plain step
    ok = _sympy_equal(student, canonical)
    if not ok and not spec.require_exact_form:
        ok = _numeric_close(student, canonical, spec)
    return ok


# Words a reason can drop or add without changing the theorem it names: "angle in
# a semicircle" and "angle in semicircle" are one wording.
_REASON_FILLER = frozenset({"a", "an", "the", "of", "in", "on", "at", "is", "are"})
_REASON_TOKEN = re.compile(r"[^\W_]+|[^\w\s]")
_REASON_PUNCTUATION = frozenset(",.;:()[]{}'\"!?")
# One spelling per symbol: dashes read as a hyphen, ⟂ (U+27C2) as ⊥ (U+22A5), the
# three triangles (∆ U+2206, Greek Δ, △) as △, and ∥ as ||.
_REASON_SYMBOLS = str.maketrans(
    {"–": "-", "—": "-", "⟂": "⊥", "∆": "△", "Δ": "△", "δ": "△", "∥": "||"}
)
# A point label (B, ED, ABCD, B̂₃) and a run of them joined by "and", "=" or a
# comma: "equal chords ED and DC subtend equal angles" reads as the wording.
_LABEL = r"[A-Z](?:[A-Z\d̀-ͯ₀-₉]){0,5}"
_LABEL_RUN = re.compile(rf"\b{_LABEL}(?:\s*(?:and|=|,)\s*{_LABEL})*\b")


def _without_labels(text: str, vocabulary: frozenset[str]) -> str:
    """``text`` with its point labels taken out. A capitalised word that a wording
    uses ("EXT ∠ of cyclic quad") is a word, not a label; and in a reason typed all
    in capitals ("TAN ⊥ RADIUS") every capital is a word."""
    s = unicodedata.normalize("NFD", text)
    if not any(c.islower() for c in s):
        return text

    def _drop(m: re.Match) -> str:
        labels = re.findall(_LABEL, m.group(0))
        words = [re.sub(r"[^A-Za-z]", "", lab).lower() for lab in labels]
        return m.group(0) if any(w in vocabulary for w in words) else " "

    return _LABEL_RUN.sub(_drop, s)


def _reason_tokens(
    text: str, normalize: list[str], vocabulary: frozenset[str] = frozenset()
) -> tuple[str, ...]:
    """``text`` as the words a reason is matched on: point labels taken out (but
    not a word in ``vocabulary``), normalised, hyphens split ("semi-circle" → semi
    circle), punctuation and filler words dropped. Symbols such as ∠ and ⊥ stay,
    each its own token."""
    s = _without_labels(text.translate(_REASON_SYMBOLS), vocabulary)
    s = _normalize_string(s, normalize).replace("-", " ")
    return tuple(
        t
        for t in _REASON_TOKEN.findall(s)
        if t not in _REASON_PUNCTUATION and t not in _REASON_FILLER
    )


def _wording_spans(
    tokens: tuple[str, ...], reason_set: dict, normalize: list[str]
) -> list[tuple[int, int, str]]:
    """Every place a wording from ``reason_set`` occurs in ``tokens`` as a run of
    whole words: ``(start, end, reason id)``."""
    spans = []
    for rid, wordings in reason_set.items():
        for wording in wordings:
            want = _reason_tokens(str(wording), normalize)
            n = len(want)
            if n == 0:
                continue
            spans += [
                (i, i + n, rid)
                for i in range(len(tokens) - n + 1)
                if tokens[i : i + n] == want
            ]
    return spans


def reasons_named(
    student_reason: Any, reason_set: dict, normalize: list[str]
) -> frozenset[str]:
    """The theorems a reason names: the ids whose wordings occur in it as whole
    words, anywhere, so a gloss around the name ("OL is a diameter, so ∠ in
    semicircle") does not hide it.

    Still closed-set, not NLP: only the curated wordings count. Where one id's
    wording sits inside a longer wording of another id, only the longer one is
    named ("angles in the same segment" is not also a bare "angles").
    """
    vocabulary = frozenset(
        t
        for wordings in reason_set.values()
        for wording in wordings
        for t in _reason_tokens(str(wording), normalize)
    )
    tokens = _reason_tokens(str(student_reason), normalize, vocabulary)
    spans = _wording_spans(tokens, reason_set, normalize)
    return frozenset(
        rid
        for start, end, rid in spans
        if not any(
            s <= start and end <= e and (e - s) > (end - start) and r != rid
            for s, e, r in spans
        )
    )


def _reason_facet_ok(
    student_reason: Any,
    canonical_id: Any,
    reason_set: dict,
    normalize: list[str],
    routes: list[tuple[frozenset, frozenset]] | None = None,
) -> bool:
    """The reason half: the theorems the reason names fit one of the step's
    ``routes`` (``reason_routes``); by default, the expected theorem and no other.

    Naming a theorem outside every route loses the mark, so listing every theorem
    on the menu earns nothing. A phrasing whose words are not a curated wording is
    wrong: the fix is to widen the list, never to fuzzy-match.
    """
    if routes is None:
        routes = [(frozenset({canonical_id}), frozenset())]
    named = reasons_named(student_reason, reason_set, normalize)
    return any(needs <= named <= needs | may_add for needs, may_add in routes)


def _rate_submitted_step(
    spec: _StepSpec,
    student_value: Any,
    ca_values: dict[int, Any],
    validation_mode: ValidationMode,
    step_index: int,
) -> tuple[MistakeType, int]:
    kind = spec.kind

    if kind == "self_graded":
        if not isinstance(student_value, bool):
            raise AttemptValidationError(
                step_index,
                f"SelfGraded expects bool, got {type(student_value).__name__}",
            )
        if student_value:
            return MistakeType.correct, spec.marks_possible
        return MistakeType.computation_error, 0

    if kind == "choices":
        if not isinstance(student_value, (list, tuple)):
            raise AttemptValidationError(
                step_index,
                f"choices expects one answer per blank, got "
                f"{type(student_value).__name__}",
            )
        try:
            count = count_right(spec.canonical, student_value)
            if spec.groups is None:
                marks = marks_for(count, spec.marks_possible, spec.thresholds)
            else:
                marks = groups_right(spec.canonical, student_value, spec.groups)
        except ChoiceAttemptError as exc:
            raise AttemptValidationError(step_index, exc.reason) from exc
        if count == full_count(spec.canonical) and marks == spec.marks_possible:
            return MistakeType.correct, marks
        return MistakeType.computation_error, marks

    if kind == "points":
        try:
            marks = points_marks_for(spec.canonical, student_value, spec.marks_possible)
        except PointsAttemptError as exc:
            raise AttemptValidationError(step_index, exc.reason) from exc
        if marks == spec.marks_possible:
            return MistakeType.correct, marks
        return MistakeType.computation_error, marks

    if kind == "mcq":
        if str(student_value) == str(spec.canonical):
            return MistakeType.correct, spec.marks_possible
        return MistakeType.computation_error, 0

    if kind == "ratio":
        try:
            parts = read_ratio(student_value)
        except RatioReadError:
            return MistakeType.computation_error, 0
        if parts == spec.canonical:
            return MistakeType.correct, spec.marks_possible
        if same_ratio(parts, spec.canonical):
            # the right ratio, not in the simplest form the question asked for
            return MistakeType.semantic_error, 0
        return MistakeType.computation_error, 0

    if kind == "number_words":
        try:
            right = spoken(student_value) == spec.spoken
        except NumberWordsReadError:
            right = False
        if right:
            return MistakeType.correct, spec.marks_possible
        return MistakeType.computation_error, 0

    if kind == "clock_time":
        try:
            right = read_clock(student_value) in spec.canonical
        except ClockReadError:
            right = False
        if right:
            return MistakeType.correct, spec.marks_possible
        return MistakeType.computation_error, 0

    if kind == "time_difference":
        try:
            size, named = read_difference(student_value)
        except ClockReadError:
            return MistakeType.computation_error, 0
        if size != abs(spec.canonical):
            return MistakeType.computation_error, 0
        if named == direction(spec.canonical):
            return MistakeType.correct, spec.marks_possible
        # the right size, the direction wrong or not given: one mark off
        return MistakeType.semantic_error, spec.marks_possible - 1

    if kind == "common_factor":
        return _rate_common_factor(spec, student_value)

    if kind == "named_values":
        return _rate_named_values(spec, student_value)

    if kind == "one_of":
        if any(_sympy_equal(student_value, right) for right in spec.canonical):
            return MistakeType.correct, spec.marks_possible
        return MistakeType.computation_error, 0

    if kind == "exact_equality":
        student_norm = _normalize_string(str(student_value), spec.normalize)
        canonical_norm = _normalize_string(str(spec.canonical), spec.normalize)
        if student_norm == canonical_norm:
            return MistakeType.correct, spec.marks_possible
        return MistakeType.computation_error, 0

    if kind == "set_equality":
        student_set = frozenset(
            _set_element_key(v) for v in _extract_student_set(student_value)
        )
        canonical_set = frozenset(_set_element_key(v) for v in spec.canonical)
        if student_set == canonical_set:
            return MistakeType.correct, spec.marks_possible
        if spec.partial_credit and spec.set_partial == "mark_off_per_error":
            # a value wrong in place of a right one is one error, not two: the
            # errors are the larger of the values missing and the values not in
            # the answer. {-14, -5, 7} for {-14, -5, 1} is 1 of 2
            errors = max(
                len(canonical_set - student_set), len(student_set - canonical_set)
            )
            return MistakeType.computation_error, max(0, spec.marks_possible - errors)
        if spec.partial_credit and spec.marks_possible > 1:
            # a mark per right element, less one per element listed beyond the
            # answer's count, never below 0: {0; 3; 5} for {0; 3} is 1 of 2, not
            # the 2 its two right roots would give. A wrong root in place of a
            # right one ({5; 8} for {5; -8}) costs only its own mark
            matched = len(student_set & canonical_set)
            extras = max(0, len(student_set) - len(canonical_set))
            marks = max(0, min(matched, spec.marks_possible) - extras)
            return MistakeType.computation_error, marks
        return MistakeType.computation_error, 0

    if kind == "set_solution":
        canonical_set = _as_solution_set(spec.canonical)
        try:
            student_set = _as_solution_set(student_value)
        except (TypeError, ValueError, sympy.SympifyError):
            return MistakeType.computation_error, 0
        if _solution_sets_equal(student_set, canonical_set):
            return MistakeType.correct, spec.marks_possible
        return MistakeType.computation_error, 0

    if kind == "value_and_reason":
        if (
            not isinstance(student_value, dict)
            or "value" not in student_value
            or "reason" not in student_value
        ):
            raise AttemptValidationError(
                step_index,
                "value_and_reason expects a {'value': ..., 'reason': ...} dict",
            )
        canonical = spec.canonical
        value_ok = _value_facet_ok(student_value["value"], canonical["value"], spec)
        reason_ok = _reason_facet_ok(
            student_value["reason"],
            canonical["reason"],
            spec.reason_set,
            spec.normalize,
            spec.reason_routes,
        )
        if spec.partial_credit and spec.marks_possible > 1:
            marks = value_ok * spec.value_marks + reason_ok * spec.reason_marks
            if value_ok and reason_ok:
                return MistakeType.correct, marks
            if value_ok:  # right number, wrong/missing theorem — the S/R signal
                return MistakeType.semantic_error, marks
            return MistakeType.computation_error, marks
        # fused: both facets required for the mark (DBE "unjustified → no mark")
        if value_ok and reason_ok:
            return MistakeType.correct, spec.marks_possible
        if value_ok:
            return MistakeType.semantic_error, 0
        return MistakeType.computation_error, 0

    if kind == "quantity":
        return _rate_quantity(student_value, spec, step_index)

    if kind == "rounded_equality":
        mistake = _rate_rounded(student_value, spec)
        if spec.depends_on is not None and spec.symbolic_expr is not None:
            mistake = _rate_rounded_carried(
                student_value, spec, mistake, ca_values, validation_mode
            )
        marks = (
            spec.marks_possible
            if mistake in (MistakeType.correct, MistakeType.ca_correct)
            else 0
        )
        return mistake, marks

    if kind == "numeric_equality":
        try:
            diff = abs(float(student_value) - float(spec.canonical))
            rel_band = spec.rel_tol * abs(float(spec.canonical))
            if diff <= spec.tolerance or diff <= rel_band:
                return MistakeType.correct, spec.marks_possible
        except (TypeError, ValueError):
            pass
        return MistakeType.computation_error, 0

    # symbolic_equality (and unknown kinds — fall through to symbolic comparison)
    if not _answer_form_ok(student_value, spec.answer_form):
        # right value, wrong shape — the question asked for a form and this is not
        # it (classically: the question copied back as its own "simplification")
        return MistakeType.semantic_error, 0
    is_canonical_match = _sympy_equal(student_value, spec.canonical)
    if not is_canonical_match and not spec.require_exact_form:
        # generous default: accept a calculator decimal for a numeric answer
        # (no-op for symbolic/expression answers — see _numeric_close)
        is_canonical_match = _numeric_close(student_value, spec.canonical, spec)

    if spec.depends_on is None or spec.symbolic_expr is None:
        if is_canonical_match:
            return MistakeType.correct, spec.marks_possible
        return MistakeType.computation_error, 0

    # CA step: compute ca_canonical
    ca_canonical = _eval_symbolic(spec.symbolic_expr, ca_values, spec.depends_on)
    is_ca_match = _sympy_equal(student_value, ca_canonical)
    ca_equals_canonical = _sympy_equal(ca_canonical, spec.canonical)

    # When ProvidedStep reset the chain, ca_canonical == canonical → treat as
    # independent step
    if ca_equals_canonical:
        if is_canonical_match:
            return MistakeType.correct, spec.marks_possible
        return MistakeType.computation_error, 0

    # Full CA logic
    if is_canonical_match and is_ca_match:
        return MistakeType.correct, spec.marks_possible
    if not is_canonical_match and is_ca_match:
        return MistakeType.ca_correct, spec.marks_possible
    if is_canonical_match and not is_ca_match:
        if validation_mode == ValidationMode.LENIENT:
            return MistakeType.correct, spec.marks_possible
        return MistakeType.semantic_error, 0
    return MistakeType.semantic_error, 0


class VerifierChain:
    def __init__(self, step_specs: list[_StepSpec]) -> None:
        self._step_specs = step_specs
        self.canonicals: list[Any] = [s.canonical for s in step_specs]

    def rate(
        self,
        attempt: SolutionAttempt,
        *,
        validation_mode: ValidationMode = ValidationMode.LENIENT,
    ) -> SolutionRating:
        ca_values: dict[int, Any] = {}
        step_ratings: list[StepRating] = []

        n = min(len(attempt.steps), len(self._step_specs))
        for i in range(n):
            step = attempt.steps[i]
            spec = self._step_specs[i]

            if step is None:
                raise AttemptValidationError(i, "None only valid in presented_attempt")

            if isinstance(step, ProvidedStep):
                ca_values[i] = step.value
                continue

            if isinstance(step, SubmittedStep):
                mistake_type, marks_awarded = _rate_submitted_step(
                    spec, step.value, ca_values, validation_mode, i
                )
                ca_values[i] = step.value
                step_ratings.append(
                    StepRating(
                        index=i,
                        marks_awarded=marks_awarded,
                        marks_possible=spec.marks_possible,
                        mistake_type=mistake_type,
                        verifier_type=spec.kind,
                    )
                )

        step_ratings = self._credit_implied(step_ratings)
        total_awarded = sum(r.marks_awarded for r in step_ratings)
        total_possible = sum(r.marks_possible for r in step_ratings)
        return SolutionRating(
            steps=step_ratings,
            marks_awarded=total_awarded,
            marks_possible=total_possible,
            is_correct=total_awarded == total_possible,
        )

    def _credit_implied(self, ratings: list[StepRating]) -> list[StepRating]:
        """``ratings`` with the steps a fully correct ``implies_earlier`` step
        implies (the earlier steps of its part) raised to their full marks. A step
        right only on the student's own earlier values (``ca_correct``) implies
        nothing: its marks are the follow-through, not the earlier work. A step with
        ``implies_from`` implies them from that many of its marks up."""
        implied: set[int] = set()
        for r in ratings:
            spec = self._step_specs[r.index]
            in_full = (
                spec.implies_earlier
                and r.mistake_type is MistakeType.correct
                and r.marks_awarded == r.marks_possible
            )
            in_part = (
                spec.implies_from is not None
                and r.mistake_type is not MistakeType.ca_correct
                and r.marks_awarded >= spec.implies_from
            )
            if in_full or in_part:
                implied |= {
                    i for i in range(r.index) if self._step_specs[i].part == spec.part
                }
        return [
            r.model_copy(
                update={
                    "marks_awarded": r.marks_possible,
                    "mistake_type": MistakeType.correct,
                }
            )
            if r.index in implied and r.marks_awarded < r.marks_possible
            else r
            for r in ratings
        ]


# A tolerance read from the params is widened by this relative hair, so an answer
# typed exactly on the edge of the band (32.7 for 33 ± 0.3) is not lost to binary
# rounding in the float comparison.
_TOLERANCE_HAIR = 1e-9


def _resolve_tolerance(spec: dict, params: dict) -> dict:
    """``spec`` with a ``tolerance_key`` turned into its ``tolerance``: the band a
    numeric answer may fall in when it depends on the draw (a map's scale: a
    millimetre of measuring error is more kilometres at 1 cm to 5 km than at 1 cm
    to 2 km). A spec without one comes back as it is."""
    if "tolerance_key" not in spec:
        return spec
    key = spec["tolerance_key"]
    kind = spec.get("kind", "symbolic_equality")
    if kind != "numeric_equality":
        raise CanonicalResolutionError(
            kind, list(params), "only a numeric_equality step takes a tolerance_key"
        )
    if "tolerance" in spec:
        raise CanonicalResolutionError(
            kind, list(params), "give a tolerance or a tolerance_key, not both"
        )
    if key not in params:
        raise CanonicalResolutionError(
            kind,
            list(params),
            f"verifier names tolerance_key '{key}', but the generator produced no "
            "such param",
        )
    tolerance = float(params[key])
    return {k: v for k, v in spec.items() if k != "tolerance_key"} | {
        "tolerance": tolerance * (1 + _TOLERANCE_HAIR)
    }


def _resolve_carried_params(spec: dict, params: dict) -> dict:
    """``spec`` with the draw's values put into its ``symbolic_expr``: a carried
    step may name a param (``step0_result / m``) rather than have the number
    written into the spec. Names that are not params stay as they are."""
    raw = spec.get("symbolic_expr")
    if raw is None or spec.get("depends_on") is None:
        return spec
    expr = sympy.sympify(raw)
    subs = {
        sym: _to_sympy(params[sym.name])
        for sym in expr.free_symbols
        if sym.name in params
    }
    if not subs:
        return spec
    return spec | {"symbolic_expr": str(expr.subs(subs))}


def build_verifier_chain(
    verifier_spec: dict | list[dict],
    params: dict,
) -> VerifierChain:
    specs = verifier_spec if isinstance(verifier_spec, list) else [verifier_spec]
    specs = [_resolve_tolerance(spec, params) for spec in specs]
    specs = [_resolve_carried_params(spec, params) for spec in specs]
    canonicals = _compute_canonicals(specs, params)
    step_specs = [_StepSpec(spec, can) for spec, can in zip(specs, canonicals)]
    return VerifierChain(step_specs)
