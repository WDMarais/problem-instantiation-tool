"""
Steps on sequences and series, as an op catalogue (``OPS``) the problem models'
moves name (``problem_instantiation_tool.model``).

Terms and sums of whole-number series stay ints, so a generator that stores an
int keeps doing so. A general term is a SymPy expression in n. A quadratic's a
and b are halves when its second difference is odd (an exact Rational, never a
float); its terms stay whole.

Each step raises a named error on a sequence it cannot answer (terms that are not
arithmetic, a value that is not a term), not something quietly wrong. Making sure
the draw avoids those is the generator's job.
"""

from __future__ import annotations

import sympy

from problem_instantiation_tool.model import Op

n = sympy.Symbol("n")


class NotArithmeticError(ValueError):
    """``common_difference`` was given terms whose differences are not all equal."""


class NotATermError(ValueError):
    """``which_term`` was given a value that no term of the sequence takes: n
    comes out a fraction, or not positive."""


class NotLinearError(ValueError):
    """``boundary_n`` was given a derivative that is not linear in n."""


class NotQuadraticError(ValueError):
    """``second_difference`` was given terms whose second differences are not one
    nonzero constant."""


class NotAPowerError(ValueError):
    """``geo_which_term`` was given a value that is no whole power of the ratio:
    no term of the sequence takes it."""


class NotConvergentError(ValueError):
    """``geo_inf_of_first`` was given a ratio with |r| ≥ 1: the series has no sum
    to infinity."""


class NoUniqueFirstTermError(ValueError):
    """``solve_first_term`` was given an equation that does not fix the first term
    to one value."""


def common_difference(terms) -> int:
    """d from consecutive terms; every gap must be the same."""
    gaps = {b - a for a, b in zip(terms, terms[1:])}
    if len(gaps) != 1:
        raise NotArithmeticError(f"{terms}: the differences are {sorted(gaps)}")
    return gaps.pop()


def arith_term(a, d, k):
    """Tₖ = a + (k − 1)d."""
    return a + (k - 1) * d


def arith_general_term(a, d) -> sympy.Expr:
    """Tₙ = a + (n − 1)d, expanded to dn + (a − d)."""
    return sympy.expand(a + (n - 1) * d)


def arith_sum(a, d, k):
    """Sₖ = k/2 [2a + (k − 1)d]. Whole a and d give a whole sum: k or k − 1 is
    even."""
    total = k * (2 * a + (k - 1) * d)
    return total // 2 if isinstance(total, int) else total / 2


def terms_for_sum(a, d, total) -> int:
    """The n with Sₙ = n/2 [2a + (n − 1)d] = total: the quadratic in n has one
    positive whole root."""
    roots = sympy.solve(sympy.Eq(n * (2 * a + (n - 1) * d) / 2, total), n)
    found = [x for x in roots if x.is_integer and x > 0]
    if len(found) != 1:
        raise NotATermError(f"S_n = {total} with a = {a}, d = {d} gives n in {roots}")
    return int(found[0])


def linear_sigma(p, q, k) -> int:
    """Σ from i = 1 to k of (p·i + q), split: p·k(k + 1)/2 + q·k."""
    return p * k * (k + 1) // 2 + q * k


def which_term(general_term, value) -> int:
    """The n with Tₙ = value, for a general term linear in n."""
    roots = sympy.solve(sympy.Eq(general_term, value), n)
    if len(roots) != 1 or not roots[0].is_integer or roots[0] < 1:
        raise NotATermError(f"{general_term} = {value} gives n in {roots}")
    return int(roots[0])


def arith_mean(before, after):
    """The term between two others: their mean. Two terms d apart on either side
    of it add to twice it, so whole terms give a whole mean."""
    return _whole(sympy.Rational(before + after, 2))


def add_difference(term, d):
    """The next term: add d."""
    return term + d


def difference_from_two_terms(p, t_p, q, t_q):
    """d from Tₚ = a + (p − 1)d and T_q = a + (q − 1)d: subtract, (q − p)d =
    T_q − Tₚ."""
    return _whole(sympy.Rational(t_q - t_p, q - p))


def first_from_term(k, t_k, d):
    """a from Tₖ = a + (k − 1)d."""
    return t_k - (k - 1) * d


def _whole(x):
    """An exact value as an int when it is one, else as a SymPy Rational."""
    x = sympy.Rational(x)
    return int(x) if x.q == 1 else x


def difference_into(f1, s, k):
    """Tₖ − Tₖ₋₁ for a quadratic pattern whose first differences start at f1 and
    grow by s: the (k − 1)th first difference, f1 + (k − 2)s."""
    return f1 + (k - 2) * s


def quad_a(s):
    """2a = s: the second difference is twice the coefficient of n²."""
    return _whole(sympy.Rational(s, 2))


def quad_b(a, f1):
    """3a + b = T₂ − T₁, the first first difference."""
    return _whole(f1 - 3 * a)


def quad_c(a, b, m, t_m):
    """c from one known term: a·m² + b·m + c = Tₘ."""
    return _whole(t_m - a * m**2 - b * m)


def quad_c_from_first(a, b, t1):
    """c from T₁ = a + b + c."""
    return _whole(t1 - a - b)


def term_by_differences(t1, f1, s, k):
    """Tₖ as T₁ plus the first k − 1 first differences, added one at a time."""
    total = t1
    for j in range(1, k):
        total += f1 + (j - 1) * s
    return total


def derivative_n(general_term) -> sympy.Expr:
    """Tₙ′, treating n as continuous."""
    return sympy.diff(general_term, n)


def boundary_n(derivative):
    """The n where a linear Tₙ′ is zero: its sign is fixed on either side."""
    roots = sympy.solve(derivative, n)
    if len(roots) != 1 or sympy.degree(derivative, n) != 1:
        raise NotLinearError(f"{derivative} is not linear in n")
    return _whole(roots[0])


def quad_general_term(a, b, c) -> sympy.Expr:
    """Tₙ = an² + bn + c."""
    return a * n**2 + b * n + c


def second_difference(terms):
    """The constant second difference of a quadratic pattern's terms."""
    first = [y - x for x, y in zip(terms, terms[1:])]
    second = {y - x for x, y in zip(first, first[1:])}
    if len(second) != 1 or 0 in second:
        raise NotQuadraticError(f"{terms}: second differences {sorted(second)}")
    return second.pop()


def term_at(general_term, k):
    """Tₖ: put n = k into the general term."""
    return _whole(general_term.subs(n, k))


def quad_which_term(general_term, value):
    """The n with Tₙ = value for a quadratic Tₙ, and the root rejected: exactly
    one root must be a positive whole number."""
    roots = sympy.solve(sympy.Eq(general_term, value), n)
    kept = [x for x in roots if x.is_integer and x > 0]
    if len(roots) != 2 or len(kept) != 1:
        raise NotATermError(f"{general_term} = {value} gives n in {roots}")
    (other,) = [x for x in roots if x != kept[0]]
    return int(kept[0]), other


def consecutive_difference(general_term) -> sympy.Expr:
    """Tₙ₊₁ − Tₙ, expanded: linear in n for a quadratic pattern."""
    return sympy.expand(general_term.subs(n, n + 1) - general_term)


def term_after(general_term, index):
    """Tₖ₊₁ for k = index: the larger of the pair Tₖ, Tₖ₊₁ when the pattern
    rises there."""
    return term_at(general_term, index + 1)


def shift_window(boundary, interior):
    """m so that, with m added to every term, the boundary term stays ≥ 0 and the
    largest interior term goes below 0: −boundary ≤ m < −interior. The two
    thresholds, and the half-open interval."""
    low, high = -boundary, -interior
    if low >= high:
        raise NotATermError(f"no m: −{boundary} ≤ m < −{interior} is empty")
    window = sympy.Interval(low, high, left_open=False, right_open=True)
    return low, high, frozenset({low, high}), window


def inner_radius(radius):
    """The radius of a circle drawn through another's centre and touching it
    internally: its diameter is the other's radius."""
    return _whole(sympy.Rational(radius) / 2)


def radius_from_diameter(diameter):
    """r = d/2."""
    return _whole(sympy.Rational(diameter) / 2)


def ratio_of(first, second):
    """r = T₂/T₁."""
    return _exact(sympy.sympify(second) / first)


def circle_area(radius) -> sympy.Expr:
    """A = πr²."""
    return sympy.pi * sympy.Rational(radius) ** 2


def _exact(x):
    """An exact value as an int or Rational when it is one, else simplified."""
    x = sympy.simplify(x)
    return _whole(x) if x.is_Rational else x


def geo_term(a, r, k):
    """Tₖ = a·r^(k − 1)."""
    return _exact(a * sympy.Rational(r) ** (k - 1))


def geo_sum(a, r, k):
    """Sₖ = a(rᵏ − 1)/(r − 1)."""
    r = sympy.Rational(r)
    return _exact(a * (r**k - 1) / (r - 1))


def geo_inf(a, r):
    """S∞ = a/(1 − r), for |r| < 1."""
    r = sympy.Rational(r)
    if abs(r) >= 1:
        raise NotConvergentError(f"r = {r}: no sum to infinity")
    return _exact(sympy.Rational(a) / (1 - r))


def geo_power(a, value):
    """r^(n − 1) = Tₙ/a: the value divided by the first term."""
    return _exact(sympy.sympify(value) / a)


def exponent_of(r, power) -> int:
    """The whole k ≥ 0 with rᵏ = power, read off by walking the powers of r."""
    r, power = sympy.Rational(r), sympy.Rational(power)
    if power == 0 or abs(r) in (0, 1):
        raise NotAPowerError(f"({r})^k = {power}: no single whole k")
    k = 0
    value = sympy.Integer(1)
    while abs(value) > abs(power) if abs(r) < 1 else abs(value) < abs(power):
        value *= r
        k += 1
    if value != power:
        raise NotAPowerError(f"({r})^k = {power} has no whole k")
    return k


def geo_which_term(r, power) -> int:
    """The n with r^(n − 1) = power."""
    return exponent_of(r, power) + 1


def geo_mean(before, after):
    """The positive term between two others: x² = (before)(after)."""
    square = sympy.Rational(before) * sympy.Rational(after)
    root = sympy.sqrt(square)
    if square <= 0 or not root.is_Rational:
        raise NotAPowerError(f"x² = {square}: no positive rational x")
    return _whole(root)


def times_ratio(term, r):
    """The next term: multiply by r."""
    return _exact(sympy.sympify(term) * r)


def ratio_from_power(power, p, q):
    """r from r^(q − p) = power: the real root, positive when the gap is even (the
    two roots ±r are then both candidates; the drawn sequence's is positive)."""
    gap = q - p
    power = sympy.Rational(power)
    if power == 0 or (power < 0 and gap % 2 == 0):
        raise NotAPowerError(f"r^{gap} = {power}: no real r")
    root = sympy.real_root(abs(power), gap) * (-1 if power < 0 else 1)
    if not root.is_Rational:
        raise NotAPowerError(f"r^{gap} = {power}: r is not rational")
    return _whole(root)


def first_from_geo_term(k, t_k, r):
    """a from Tₖ = a·r^(k − 1)."""
    return _exact(sympy.Rational(t_k) / sympy.Rational(r) ** (k - 1))


def geo_general_term(a, r) -> sympy.Expr:
    """Tₙ = a·r^(n − 1)."""
    return sympy.Rational(a) * sympy.Rational(r) ** (n - 1)


def sigma_term(coefficient, base, p):
    """The term of Σ c·baseᵖ at one value of p."""
    return _exact(sympy.Rational(coefficient) * sympy.Rational(base) ** p)


def sigma_count(low, high):
    """How many terms a Σ from low to high adds: both ends count."""
    return high - low + 1


def geo_sum_power(a, r, total):
    """rᵏ from Sₖ = a(rᵏ − 1)/(r − 1) = total: rᵏ = total(r − 1)/a + 1."""
    r = sympy.Rational(r)
    return _exact(sympy.Rational(total) * (r - 1) / a + 1)


first = sympy.Symbol("a")


def arith_sum_of_first(d, k) -> sympy.Expr:
    """Sₖ = k/2 [2a + (k − 1)d] with the first term a unknown, expanded."""
    return sympy.expand(sympy.Rational(k, 2) * (2 * first + (k - 1) * d))


def geo_inf_of_first(r) -> sympy.Expr:
    """S∞ = a/(1 − r) with the first term a unknown."""
    r = sympy.Rational(r)
    if abs(r) >= 1:
        raise NotConvergentError(f"r = {r}: no sum to infinity")
    return first / (1 - r)


def solve_first_term(left, right, gap):
    """The a with left = right + gap, both sides linear in a."""
    found = sympy.solve(sympy.Eq(left, right + gap), first)
    if len(found) != 1:
        raise NoUniqueFirstTermError(f"{left} = {right} + {gap}: a is {found}")
    return _exact(found[0])


def arith_sum_general(a, d) -> sympy.Expr:
    """Sₙ = n/2 [2a + (n − 1)d] in terms of n, expanded."""
    return sympy.expand(n / 2 * (2 * a + (n - 1) * d))


def sigma_by_sums(sum_formula, low, high):
    """Σ from low to high of an arithmetic Tₙ as S_high − S_(low − 1): both sums,
    then the difference."""
    s_high, s_below = sum_formula.subs(n, high), sum_formula.subs(n, low - 1)
    return _whole(s_high), _whole(s_below), _whole(s_high - s_below)


# ── a quadratic pattern with x in its terms ─────────────────────────────────────

pattern_x = sympy.Symbol("x")


class NoUniqueXError(ValueError):
    """``x_from_second_differences`` was given terms whose two second differences
    do not fix x to one value."""


def x_from_second_differences(terms):
    """x from a pattern's four terms in x: its two second differences are equal."""
    first = [y - z for z, y in zip(terms, terms[1:])]
    s1, s2 = first[1] - first[0], first[2] - first[1]
    found = sympy.solve(sympy.Eq(s1, s2), pattern_x)
    if len(found) != 1:
        raise NoUniqueXError(f"{s1} = {s2} gives x in {found}")
    return _whole(found[0])


def substitute_x(terms, x):
    """The terms with x put in."""
    return tuple(_whole(sympy.sympify(t).subs(pattern_x, x)) for t in terms)


def first_term(terms):
    """T₁."""
    return terms[0]


def first_difference(terms):
    """T₂ − T₁."""
    return terms[1] - terms[0]


def first_n_past(sum_formula, target) -> int:
    """The smallest whole n ≥ 1 whose sum is past the target: above it when the
    sum's n² coefficient is positive, below it when negative. Solved as the
    quadratic inequality: n is the first whole number past the larger root."""
    lead = sympy.Poly(sum_formula, n).LC()
    standard = sympy.expand((1 if lead > 0 else -1) * (sum_formula - target))
    roots = sorted(sympy.solve(standard, n), key=float)
    if len(roots) != 2 or roots[0] >= 1:
        raise NotATermError(f"{sum_formula} past {target}: roots {roots}")
    return int(sympy.floor(roots[1])) + 1


# ── a geometric series told as two clocks ───────────────────────────────────────


def _minutes(clock: str) -> int:
    hours, minutes = clock.split(":")
    return 60 * int(hours) + int(minutes)


def minutes_between(start: str, end: str) -> int:
    """How many minutes from one clock reading to a later one."""
    return _minutes(end) - _minutes(start)


def count_intervals(duration, b) -> int:
    """n: how many b-minute intervals fit in the duration."""
    if duration % b:
        raise NotATermError(f"{duration} minutes is not a whole number of {b}s")
    return duration // b


def first_interval(fraction, b):
    """a: the first interval moves the given fraction of b minutes."""
    return sympy.Rational(fraction) * b


def as_ratio(fraction):
    """r: each interval moves the given fraction of the one before."""
    return sympy.Rational(fraction)


def clock_after(start: str, minutes) -> str:
    """The reading a whole number of minutes, rounded half up, after start."""
    whole = int(sympy.floor(sympy.Rational(minutes) + sympy.Rational(1, 2)))
    total = _minutes(start) + whole
    return f"{total // 60}:{total % 60:02d}"


def reaches(limit, minutes) -> str:
    """Whether sums that only ever get closer to ``limit`` pass ``minutes``."""
    return "yes" if minutes < limit else "no"


# ── unknowns in the terms ───────────────────────────────────────────────────────


class NoConvergenceBoundsError(ValueError):
    """``converges_for`` was given a ratio that is not linear in x."""


def gaps_in_x(terms):
    """T₂ − T₁ and T₃ − T₂, simplified, for three terms in x."""
    t1, t2, t3 = terms
    return sympy.expand(t2 - t1), sympy.expand(t3 - t2)


def x_from_equal(left, right):
    """x from two expressions set equal, linear in x."""
    found = sympy.solve(sympy.Eq(left, right), pattern_x)
    if len(found) != 1:
        raise NoUniqueXError(f"{left} = {right} gives x in {found}")
    return _whole(found[0])


def _letter(*exprs) -> sympy.Symbol:
    """The one letter in some expressions."""
    letters = set().union(*(sympy.sympify(e).free_symbols for e in exprs))
    if len(letters) != 1:
        raise NoUniqueXError(f"{exprs}: letters {sorted(map(str, letters))}, not one")
    return letters.pop()


def equal_ratios(terms) -> sympy.Expr:
    """T₂² − T₁T₃, expanded, with no common factor and a positive leading
    coefficient: 0 when the three terms' two ratios are equal."""
    t1, t2, t3 = terms
    poly = sympy.Poly(sympy.expand(t2**2 - t1 * t3), _letter(*terms))
    if poly.is_ground:
        raise NoUniqueXError(f"{terms}: the ratios give no equation in x")
    _, primitive = poly.primitive()
    return (-primitive if primitive.LC() < 0 else primitive).as_expr()


def roots_in_x(equation) -> frozenset:
    """The real values of the letter that make an expression 0."""
    found = sympy.solve(equation, _letter(equation))
    return frozenset(_exact(v) for v in found if v.is_real)


def keep_geometric(terms, roots) -> frozenset:
    """The values of x that leave no term 0: a 0 term has no ratio."""
    return frozenset(v for v in roots if 0 not in substitute_x(terms, v))


def converges_for(r) -> sympy.Interval:
    """The x with −1 < r < 1, for a ratio linear in x."""
    r = sympy.expand(r)
    if sympy.degree(r, pattern_x) != 1:
        raise NoConvergenceBoundsError(f"r = {r} is not linear in x")
    ends = [sympy.solve(sympy.Eq(r, v), pattern_x)[0] for v in (-1, 1)]
    return sympy.Interval.open(min(ends), max(ends))


# ── two sequences taken in turn ─────────────────────────────────────────────────


def split_places(terms):
    """The terms in odd places and those in even places, and what each sequence
    starts from: the first odd term, and the first two even ones."""
    odd, even = tuple(terms[::2]), tuple(terms[1::2])
    return odd, even, odd[0], even[0], even[1]


def place_among_even(place) -> int:
    """Which of the even places a place is: place 2j is the j-th."""
    if place % 2:
        raise NotATermError(f"place {place} is odd")
    return place // 2


def count_places(places):
    """How many of the first ``places`` places are odd, and how many even."""
    return (places + 1) // 2, places // 2


def x_from_total(in_x, number, total):
    """x from a sum in x and a sum of numbers that add to a rounded total, to one
    decimal place."""
    found = sympy.solve(sympy.Eq(in_x + number, total), pattern_x)
    if len(found) != 1:
        raise NoUniqueXError(f"{in_x} + {number} = {total} gives x in {found}")
    return _whole(sympy.floor(found[0] * 10 + sympy.Rational(1, 2)) / 10)


# ── an unknown lower limit, a turning point, telling the type ─────────────────────


def put_in(terms, values) -> tuple:
    """The terms with their letter's one value put in."""
    (value,) = values
    return tuple(_exact(sympy.sympify(t).subs(_letter(t), value)) for t in terms)


def linear_at(alpha, beta, at):
    """A summand αp + β at one value of p, a letter or a number."""
    return alpha * at + beta


def lower_limit(count, first, last, total):
    """The lower limit k from S = n/2 (first + last), n and the first term in k: the
    positive whole root, and the root rejected."""
    k = _letter(count)
    roots = sympy.solve(sympy.Eq(count * (first + last), 2 * total), k)
    kept = [v for v in roots if v.is_integer and v > 0]
    if len(roots) != 2 or len(kept) != 1:
        raise NotATermError(f"a sum of {total} gives a lower limit in {roots}")
    (other,) = [v for v in roots if v != kept[0]]
    return int(kept[0]), other


def turning_n(a, b):
    """n = −b/(2a), where a quadratic pattern turns."""
    return _whole(sympy.Rational(-b, 2 * a))


def ratios(terms) -> tuple:
    """T₂/T₁, T₃/T₂, ...; none at all when a term is 0."""
    if 0 in terms:
        return ()
    return tuple(_exact(sympy.Rational(b, a)) for a, b in zip(terms, terms[1:]))


def _types(differences, quotients, second) -> list[str]:
    fits = {
        "arithmetic": len(set(differences)) == 1,
        "geometric": len(set(quotients)) == 1,
        "quadratic": len(set(second)) == 1 and second[0] != 0,
    }
    return [name for name, yes in fits.items() if yes]


def sequence_type(differences, quotients, second) -> str:
    """The first of arithmetic, geometric and quadratic whose test is constant, else
    ``neither``."""
    return next(iter(_types(differences, quotients, second)), "neither")


def types_that_fit(differences, quotients, second) -> frozenset:
    """Every type whose test is constant on the terms shown."""
    return frozenset(_types(differences, quotients, second))


def type_of(terms) -> str:
    """``sequence_type`` straight from the terms."""
    d = differences_of(terms)
    return sequence_type(d, ratios(terms), differences_of(d))


def differences_of(terms) -> tuple:
    """T₂ − T₁, T₃ − T₂, ..."""
    return tuple(b - a for a, b in zip(terms, terms[1:]))


# ── the sum formulas' proofs ────────────────────────────────────────────────────


def shifted_difference(a, beyond, form) -> sympy.Expr:
    """What subtracting Sₙ and rSₙ leaves: arⁿ − a from rSₙ − Sₙ, or a − arⁿ from
    Sₙ − rSₙ."""
    return beyond - a if form == "r_minus_1" else a - beyond


def divide_out(left, r, form) -> sympy.Expr:
    """Sₙ: the bracket (r − 1), or (1 − r), taken out of the left side and divided
    away."""
    return sympy.factor(left) / (r - 1 if form == "r_minus_1" else 1 - r)


OPS: dict[str, Op] = {
    "common_difference": lambda terms: (common_difference(terms),),
    "arith_term": lambda a, d, k: (arith_term(a, d, k),),
    "arith_general_term": lambda a, d: (arith_general_term(a, d),),
    "arith_sum": lambda a, d, k: (arith_sum(a, d, k),),
    # set Tₙ equal to the value and solve the linear equation for n
    "which_term": lambda general_term, value: (which_term(general_term, value),),
    "arith_mean": lambda before, after: (arith_mean(before, after),),
    "add_difference": lambda term, d: (add_difference(term, d),),
    # subtract one term's equation from the other's to leave d
    "difference_from_two_terms": lambda p, t_p, q, t_q: (
        difference_from_two_terms(p, t_p, q, t_q),
    ),
    # put d back into one term's equation
    "first_from_term": lambda k, t_k, d: (first_from_term(k, t_k, d),),
    # what is left of one sum when another is taken from it
    "subtract": lambda whole, part: (whole - part,),
    # the first difference that leads into Tₖ, read off the arithmetic sequence
    # of first differences
    "difference_into": lambda f1, s, k: (difference_into(f1, s, k),),
    "quad_a": lambda s: (quad_a(s),),
    "quad_b": lambda a, f1: (quad_b(a, f1),),
    "quad_c": lambda a, b, m, t_m: (quad_c(a, b, m, t_m),),
    "quad_general_term": lambda a, b, c: (quad_general_term(a, b, c),),
    "quad_c_from_first": lambda a, b, t1: (quad_c_from_first(a, b, t1),),
    "second_difference": lambda terms: (second_difference(terms),),
    "term_at": lambda general_term, k: (term_at(general_term, k),),
    # set Tₙ equal to the value, solve the quadratic, reject the other root
    "quad_which_term": lambda general_term, value: quad_which_term(general_term, value),
    "consecutive_difference": lambda general_term: (
        consecutive_difference(general_term),
    ),
    "term_after": lambda general_term, index: (term_after(general_term, index),),
    # boundary + m ≥ 0 and interior + m < 0
    "shift_window": lambda boundary, interior: shift_window(boundary, interior),
    "term_by_differences": lambda t1, f1, s, k: (term_by_differences(t1, f1, s, k),),
    "derivative_n": lambda general_term: (derivative_n(general_term),),
    # where Tₙ′ changes sign: past it the pattern only rises (or only falls)
    "boundary_n": lambda derivative: (boundary_n(derivative),),
    # each circle passes through the last one's centre and touches it inside
    "inner_radius": lambda radius: (inner_radius(radius),),
    "radius_from_diameter": lambda diameter: (radius_from_diameter(diameter),),
    "ratio_of": lambda first, second: (ratio_of(first, second),),
    "circle_area": lambda radius: (circle_area(radius),),
    "geo_term": lambda a, r, k: (geo_term(a, r, k),),
    "geo_sum": lambda a, r, k: (geo_sum(a, r, k),),
    "geo_inf": lambda a, r: (geo_inf(a, r),),
    "arith_sum_general": lambda a, d: (arith_sum_general(a, d),),
    # Σ from m to N as S_N − S_(m − 1)
    "sigma_by_sums": lambda sum_formula, low, high: sigma_by_sums(
        sum_formula, low, high
    ),
    # the two second differences, set equal
    "x_from_second_differences": lambda terms: (x_from_second_differences(terms),),
    "substitute_x": lambda terms, x: (substitute_x(terms, x),),
    "first_term": lambda terms: (first_term(terms),),
    "first_difference": lambda terms: (first_difference(terms),),
    # the sum against the target as a quadratic inequality in n
    "first_n_past": lambda sum_formula, target: (first_n_past(sum_formula, target),),
    "minutes_between": lambda start, end: (minutes_between(start, end),),
    "count_intervals": lambda duration, b: (count_intervals(duration, b),),
    "first_interval": lambda fraction, b: (first_interval(fraction, b),),
    "as_ratio": lambda fraction: (as_ratio(fraction),),
    # add the sum to the start and round to the minute
    "clock_after": lambda start, minutes: (clock_after(start, minutes),),
    # S∞ is the most the sums ever reach
    "reaches": lambda limit, minutes: (reaches(limit, minutes),),
    # set Sₙ equal to the total and solve the quadratic for the positive n
    "terms_for_sum": lambda a, d, total: (terms_for_sum(a, d, total),),
    # split the sum: p times the sum of 1..k, plus q added k times
    "linear_sigma": lambda p, q, k: (linear_sigma(p, q, k),),
    # equate the general term to the value and divide by a
    "geo_power": lambda a, value: (geo_power(a, value),),
    # read the exponent off as a power of r
    "geo_which_term": lambda r, power: (geo_which_term(r, power),),
    "geo_general_term": lambda a, r: (geo_general_term(a, r),),
    "geo_mean": lambda before, after: (geo_mean(before, after),),
    "times_ratio": lambda term, r: (times_ratio(term, r),),
    # Tq/Tp = r^(q − p): take the root
    "ratio_from_power": lambda power, p, q: (ratio_from_power(power, p, q),),
    # divide r^(k − 1) back out of Tₖ
    "first_from_geo_term": lambda k, t_k, r: (first_from_geo_term(k, t_k, r),),
    # put p = 1, 2, … into the summand to see the series it adds
    "sigma_term": lambda coefficient, base, p: (sigma_term(coefficient, base, p),),
    # both limits are terms, so one more than their difference
    "sigma_count": lambda low, high: (sigma_count(low, high),),
    # equate Sₖ to the total and make rᵏ the subject
    "geo_sum_power": lambda a, r, total: (geo_sum_power(a, r, total),),
    # read the exponent off as a power of r
    "exponent_of": lambda r, power: (exponent_of(r, power),),
    # a sum written in terms of the unknown first term
    "arith_sum_of_first": lambda d, k: (arith_sum_of_first(d, k),),
    "geo_inf_of_first": lambda r: (geo_inf_of_first(r),),
    # set one sum equal to the other plus the gap and solve for a
    "solve_first_term": lambda left, right, gap: (solve_first_term(left, right, gap),),
    # T₂ − T₁ and T₃ − T₂, still in x
    "gaps_in_x": lambda terms: gaps_in_x(terms),
    "x_from_equal": lambda left, right: (x_from_equal(left, right),),
    # T₂/T₁ = T₃/T₂, multiplied out and taken to one side
    "equal_ratios": lambda terms: (equal_ratios(terms),),
    "roots_in_x": lambda equation: (roots_in_x(equation),),
    # put each root back: a term of 0 has no ratio
    "keep_geometric": lambda terms, roots: (keep_geometric(terms, roots),),
    "converges_for": lambda r: (converges_for(r),),
    # the odd places and the even places, each a sequence of its own
    "split_places": lambda terms: split_places(terms),
    "place_among_even": lambda place: (place_among_even(place),),
    "count_places": lambda places: count_places(places),
    "x_from_total": lambda in_x, number, total: (x_from_total(in_x, number, total),),
    # the first term and the last: every pair adds to the same
    "pair_sum": lambda first, last: (first + last,),
    # Sₙ written both ways round and added
    "all_pairs": lambda pair, k: (k * pair,),
    "half_of": lambda twice: (twice / 2,),
    "shifted_difference": lambda a, beyond, form: (
        shifted_difference(a, beyond, form),
    ),
    "divide_out": lambda left, r, form: (divide_out(left, r, form),),
    "put_in": lambda terms, values: (put_in(terms, values),),
    "first_two": lambda terms: (terms[0], terms[1]),
    # the terms step by d wherever the series starts
    "terms_apart": lambda d, i, j: ((j - i) * d,),
    "linear_at": lambda alpha, beta, at: (linear_at(alpha, beta, at),),
    # a quadratic in k: a lower limit is a positive whole number
    "lower_limit": lambda count, first, last, total: lower_limit(
        count, first, last, total
    ),
    "turning_n": lambda a, b: (turning_n(a, b),),
    # equal values are equally far from the turning point
    "mirror_n": lambda n_turn, i: (2 * n_turn - i,),
    "differences_of": lambda terms: (differences_of(terms),),
    "ratios": lambda terms: (ratios(terms),),
    "sequence_type": lambda differences, quotients, second: (
        sequence_type(differences, quotients, second),
    ),
    "types_that_fit": lambda differences, quotients, second: (
        types_that_fit(differences, quotients, second),
    ),
    # the student's first decision where the question doesn't name the type
    "type_of": lambda terms: (type_of(terms),),
}
