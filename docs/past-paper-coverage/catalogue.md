# Generator catalogue — problem-instantiation-tool (snapshot 2026-09-13, HEAD f22279a + uncommitted WIP)

Purpose: check whether a past NSC Gr12 P1/P2 question can be produced by an existing generator
as-is, or needs a variant. One entry per `PROBLEMS` id (148) in `worksheets/generate.py`.
"auto/total" marks = engine-graded / headline. Question shapes are described generically; no exam wording.

## Summary
- **Counts per family** (148 total): Algebra/equations 11 · Sequences & series 29 · Functions & graphs 8 · Finance 18 · Calculus 11 · Probability & counting 14 · Statistics 5 · Analytic geometry 10 · Trigonometry 16 · Euclidean geometry 3 · Foundational/Gr10 23
- **Marks model**: a generator's `verifier_spec` total = its engine-graded (auto) marks. When a paper slot
  prints more marks, `PaperSlot.auto_marks` declares the split; the rest are hand-marked "manual" method
  marks (the paper layer raises if the claim does not match the generator total).
- **Compound shared-stem cards** (15 ids): hyperbola_properties, parabola_properties, exponential_inverse,
  cubic_shared_analysis, digit_count_exactly_one, premium_increase_analysis, regression_line,
  analytic_geometry_srt, circle_tangent_chain, trig_given_ratio, trig_graph_analysis, trig_3d_tower,
  circle_geometry_angle_chase, tangent_chord_angle_chase, cyclic_quad_opposite_angles. One instance
  gives a stem (0 marks, diagram drawn once) plus numbered `SubPart`s (each with marks/auto_marks);
  the sub-parts' auto_marks must sum to the generator total. Everything else is a flat one-question card.
- **Verifier kinds** (step counts over all ids): symbolic_equality 144 (default: exact or expression
  answers; numeric answers accept calculator decimals unless `require_exact_form`) · numeric_equality 72
  (money, dp answers, finance, stats) · set_equality 16 (finite root sets, order-free) · set_solution 9
  (interval/union answers: quadratic_inequality, quad_seq_shift_negative, hyperbola/parabola_properties,
  exponential_inverse, trig_graph_analysis) · value_and_reason 9 (Euclid angle + graded reason tag:
  parallelogram_*, circle/tangent-chord/cyclic-quad angle chases) · exact_equality 8 (categorical tags:
  sequence type, nature of roots, concavity, inside/outside, independent yes/no) · mcq 1
  (factorise_sign_case) · self_graded 1 (stats_grouped).
- **Scope predicates**: 40 ids have a runtime in-scope filter (`content/scope_predicates.py`). Out-of-scope
  draws are rejected and redrawn, so the reachable instance space is narrower than the generator's raw ranges.
- **Diagrams**: 26 ids render an inline SVG (cartesian graphs via render/*.py, Euclid figures via
  render/geometry.py, a 3-D wireframe via render/scene3d.py). All others are text/LaTeX only; any
  "sketch" sub-part is hand-marked.
- **Not generators**: P2 6.1 (trig identity proof) and 9.3/10.3/11.3 (theorem proofs) are hand-marked
  `StaticPool`s in worksheets/paper.py, drawn per seed from a small fixed set.
- **Cheap-variant mechanisms**: `labeled=False` template partials (sequence "unlabeled" ids reuse the
  labelled generator but withhold the type); `sequence_fn` (zero_product_atomic, shuffled O(n) draw);
  any id prefixed `finance_` pulls the DBE finance formula sheet onto the worksheet.
- **Headline narrowness flags** (check these first when matching an exam item; details in each entry):
  quadratic_factor presents the equation ALREADY factorised (no trinomial-solve; non-monic trinomials have no generator) ·
  trig_equation gives one reference angle in a fixed small interval, never a general solution ·
  geometric Tₙ/finite-series use integer r (|r|≥2, often only {2,3}); fractional r only in geo_series_infinite ·
  quadratic sequences always have integer a (never a = ½) ·
  annuity ordinary/due is a random `timing` flag on 4 ids only; solve-for-n is ordinary only; no sinking fund / outstanding balance ·
  SD is always population (÷n); regression is one fixed context ·
  game_expected_payout has hard-coded P(win) = 2/13 ·
  no 3-set Venn, contingency table, with-replacement draw, or repeated-letter counting ·
  some cards have small pools (identical draws across seeds): geo_seq_find_n, geo_seq_find_missing, game_expected_payout, hyperbola_properties ·
  no log function anywhere; the only inverse is of a line (exponential_inverse); exponentials are bare b^x (never b^(x+p)) ·
  first principles uses quadratics only; the cubic is always the monic repeated-root (x−p)(x−k)²; optimisation is only ax + b/x, and motion only asks for max velocity.
- **Known grading bug (verified by hand) — FIXED 2026-09-13**: in hyperbola_properties sub-part 6, the printed h(x) = −a/(x−m)+q was a reflection in an asymptote (true AA′ = 2√a), but the memo and grader use a y-axis reflection (AA′ = 2|A_x|). The printed h is now −a/(x+m)+q = f(−x), matching the key.
- **Stale comments**: the paper.py notes say "no diagram" for P2 Q3 (analytic_geometry_srt) and Q7 (trig_graph_analysis), but both templates render a figure.

---

## Algebra/equations

### quadratic_factor  (file: content/problems/quadratic_roots.py, template: template_quadratic_factor)
- Gives: a quadratic equation that is ALREADY FACTORISED, a(x − r1)(x − r2) = 0 (a shown only when ≠ 1; a factor with root 0 shows as a bare "x").
- Asks: "Solve for x" → both roots 2/2 (one mark per root, partial credit). Paper slot gives 3 marks, auto 2, 1 manual (the factorising method line).
- Answer kind: integer roots (set); verifier kind(s): set_equality (2).
- Diagram: none.
- Fixed choices / limits: the student is NEVER given a trinomial to factorise; the card is a zero-product read-off of a factored form. Leading coefficient a ∈ {1, 2, 3}, never negative, and it is never distributed into a bracket. r1, r2 are drawn independently from [−10, 10], so a repeated root (a set with one element) and a root of 0 can both occur. Dict-spec generator with no modes or flags. For a real "factorise this trinomial" question, the closer match is monic_factorise (monic only; it grades the factored form, not the roots). A non-monic trinomial has no generator. Scope predicate re-checks integer roots within ±10 and a ∈ [1, 3].
- Used in: 2025 M/J P1 1.1.1 (3m; auto 2, manual 1).

### quadratic_formula  (file: content/problems/quadratic_formula.py, template: template_quadratic_formula)
- Gives: ax² + bx + c = 0 in standard form (= 0), with integer coefficients.
- Asks: "Solve for x (correct to two decimal places)" → smaller root 1 + larger root 1. Paper slot gives 3 marks, auto 2, 1 manual (the formula-substitution line).
- Answer kind: decimal, 2 dp; verifier kind(s): numeric_equality ×2 (absolute tolerance 0.01, so a more precise calculator decimal also passes).
- Diagram: none.
- Fixed choices / limits: a ∈ [2, 5], so never monic and never negative. b, c ∈ [−12, 12] (b = 0 is possible; c = 0 is effectively excluded because it gives a square Δ). Δ > 0 and never a perfect square, so it never factorises and never has non-real roots. Both |roots| ≤ 20, and the roots must differ at 2 dp. Rounding is always 2 dp. Never asks for exact or surd form, and never needs rearranging into standard form first (e.g. x(x+1) = 3 or a fractional equation). No scope predicate.
- Used in: 2025 M/J P1 1.1.2 (3m; auto 2, manual 1).

### exponential_common_base  (file: content/problems/exponential_common_base.py, template: template_exponential_common_base)
- Gives: a^(x+k) + a^x = N, with integer N.
- Asks: "Solve for x" → value of a^x after factoring out the common power and dividing (1), then x (1). Paper slot gives 3 marks, auto 2, 1 manual (the factoring line a^x(a^k + 1)).
- Answer kind: integer (a power of a, then the exponent); verifier kind(s): symbolic_equality ×2.
- Diagram: none.
- Fixed choices / limits: base set is fixed to {2, 3, 5}. Gap k: {1, 2, 3, 4} for base 2, {1, 2} for bases 3 and 5. Answer x = n: [3, 9] for base 2, [2, 5] for base 3, [2, 3] for base 5, so x is always a positive integer. Always a SUM of exactly two terms, both with coefficient 1, and the lower term is always bare a^x. Never a difference, never a^(x−k), never three terms, never a coefficient like 3·2^x, and never mixed bases needing conversion (e.g. 4^x vs 2^x). No substitution or quadratic in u (that is exponential_equation). No scope predicate.
- Used in: 2025 M/J P1 1.1.3 (3m; auto 2, manual 1).

### quadratic_inequality  (file: content/problems/quadratic_inequality.py, template: template_quadratic_inequality)
- Gives: ax² + bx + c ⧠ 0, expanded, with 0 on the right.
- Asks: "Solve for x" → critical values 2/2 (partial credit) + solution set 1/1. Paper slot 3m with auto_marks unset, so all 3 are auto.
- Answer kind: integer critical values (set) + interval or union of two rays (endpoint openness graded); verifier kind(s): set_equality (2) + set_solution (1).
- Diagram: none.
- Fixed choices / limits: BOTH the direction and the sign of a vary. a ∈ {−2, −1, 1, 2} (a < 0 half the time), and the direction is drawn uniformly from <, ≤, >, ≥, so the answer can be "between" or "outside", open or closed. Roots are always two distinct integers in [−8, 8]; a root of 0 (c = 0) is possible. Never a double root and never no real roots. Always already in "… ⧠ 0" form; never needs rearranging (e.g. x² < 4x, or a product form like (x−1)(x+3) ≥ 5). Never non-integer critical values. Scope predicate re-derives the roots and the region.
- Used in: 2025 M/J P1 1.1.4 (3m; all auto).

### surd_equation  (file: content/problems/surd_equation.py, template: template_surd_equation)
- Gives: √(ax + b) = s·x + c with s = ±1.
- Asks: "Solve for x (reject any extraneous roots)" → candidate roots of the squared quadratic 2/2 (partial credit) + valid roots 1/1. Paper slot gives 4 marks, auto 3, 1 manual (the squaring-setup line).
- Answer kind: integer roots (sets); verifier kind(s): set_equality (2) + set_equality (1).
- Diagram: none.
- Fixed choices / limits: exactly ONE radical, with a linear radicand, already isolated alone on the left. The RHS is always a linear term whose x-coefficient is ±1 (never 2x + c, never a constant alone). Never two radicals, never a radical with another term beside it, never a quadratic radicand, never a cube root. Candidate roots are distinct integers in [−6, 6], 0 allowed. About 70% of draws have exactly one extraneous root and 30% have both valid; the valid set is never empty. s = ±1 means the rejected root is sometimes the larger one. a ≠ 0. Scope predicate re-derives the candidate and valid sets.
- Used in: 2025 M/J P1 1.1.5 (4m; auto 3, manual 1).

### nonlinear_simultaneous  (file: content/problems/nonlinear_simultaneous.py, template: template_nonlinear_simultaneous)
- Gives: y = mx + k and y = x² + px + q, both already in "y =" form.
- Asks: "Solve the system simultaneously" → the two x-values 2/2 (partial credit) + the two (x, y) pairs 2/2 (a pair scores only if both coordinates match). Paper slot gives 6 marks, auto 4, 2 manual (the substitution/equating setup lines).
- Answer kind: integer x-values (set) + integer coordinate pairs (set of tuples); verifier kind(s): set_equality ×2.
- Diagram: none.
- Fixed choices / limits: ALWAYS a line plus a MONIC upright parabola, both given solved for y. Never a hyperbola (xy = c), a circle, a non-monic or downward parabola, or a line given as ax + by = c needing rearrangement. Never an x²/xy/y² mix (e.g. x² − xy + y² = …). Slope m ∈ {±1, ±2}, never 0. k ∈ [−5, 5]. Intersection x-values are two distinct integers in [−5, 5], so it is never tangent (one pair) and never has non-integer or surd x. Scope predicate re-solves and cross-checks the pairs.
- Used in: 2025 M/J P1 1.2 (6m; auto 4, manual 2).

### exponent_simplify_constant  (file: content/problems/exponent_simplify_constant.py, template: template_exponent_simplify_constant)
- Gives: (a^(x+m) − a^x) / a^(x+k), with x an integer.
- Asks: "Simplify to a single rational number, without a calculator" → the value 2/2. Paper slot gives 3 marks, auto 2, 1 manual (the factor-and-cancel line).
- Answer kind: fraction (a^m − 1)/a^k in lowest terms, never an integer; verifier kind(s): symbolic_equality (2; its decimal is also accepted).
- Diagram: none.
- Fixed choices / limits: base a ∈ {2, 3, 4, 5, 6, 7}; m, k ∈ {1, 2, 3} independently. Fixed shape: always a two-term DIFFERENCE with the second term a bare a^x, every coefficient 1, and a single power in the denominator. Never a sum, never mixed bases (e.g. 2^x and 4^x, or 12^x = 3^x·4^x), never a product of powers in the denominator. Posed as "simplify", not "prove that … = constant" (the source item was a prove-type). No scope predicate.
- Used in: 2025 M/J P1 1.3 (3m; auto 2, manual 1).

### exponent_variable_simplify  (file: content/problems/exponent_laws.py, template: template_exponent_variable_simplify)
- Gives: (k·b^(pn+a) − m·b^(pn+c)) / ((b^p)^n · b^d), with n a natural number. The denominator is shown as e.g. 9^n or 3^n·3^1; the b^d factor is omitted when d = 0.
- Asks: "Simplify to a single value" → the value 1/1.
- Answer kind: integer in [2, 100]; verifier kind(s): symbolic_equality (1).
- Diagram: none.
- Fixed choices / limits: b ∈ {2, 3, 5, 7}. p ∈ {1, 2}; p = 2 makes the denominator a square base, e.g. 9^n or 49^n, which is the only base-conversion it contains. Offsets a > c ≥ d ≥ 0 with d ∈ {0, 1} and a − c ∈ {1, 2}. k ∈ [1, 4] and m < k·b^(a−c). The numerator is always a DIFFERENCE of two terms in one base; the answer is always a positive integer. Never has a composite base to split (e.g. 6^n = 2^n·3^n) and never a sum. No scope predicate.
- Used in: not in a paper.

### exponent_algebraic_simplify  (file: content/problems/exponent_laws.py, template: template_exponent_algebraic_simplify)
- Gives: (C^k·x^(ka))^(−1/k) · B·x^(−a) − x^(−2a), with x > 0.
- Asks: "Simplify, leaving positive exponents" → the simplified expression 1/1.
- Answer kind: expression t·x^(−2a), with t ∈ {0, 1, 2, 3}, so the answer can be 0; verifier kind(s): symbolic_equality (1).
- Diagram: none.
- Fixed choices / limits: one fixed shape: a negative unit-fraction power of a monomial, times a monomial, minus a power of x. k ∈ {2, 3} (square or cube root). C ∈ {2, 3, 4}; a ∈ {2, 3, 4, 6} with ka ≤ 12; B = C(1 + t). Single variable x, no numeric bases with variable exponents, no surds shown as √. The instruction says "positive exponents" but the memo's last line is written as t·x^(−2a); either form passes the symbolic check. No scope predicate.
- Used in: not in a paper.

### exponential_equation  (file: content/problems/exponential_equation.py, template: template_exponential_equation)
- Gives: k^(2x) + b·k^x + c = 0, written literally with k^{2x}.
- Asks: "Solve for x" → candidate u-values of u² + bu + c = 0 2/2 (partial credit) + valid u (u > 0) 1/1 + x-roots 1/1. Total 4.
- Answer kind: integers (sets): u-values, then x-values; verifier kind(s): set_equality ×3.
- Diagram: none.
- Fixed choices / limits: base k ∈ {2, 3, 5}. The substitution form is FIXED: always k^(2x), coefficient 1, plus b·k^x plus a constant. Never written as (k^x)², 4^x, k^(x+1) or k^(−x); never has a leading coefficient ≠ 1; never needs a step to reach quadratic form (e.g. multiplying through by k^x). About 70% of draws: one valid u = k^m (m ∈ {0, 1, 2}) and one rejected u ∈ [−5, 0]. u = 0 gives c = 0, i.e. k^(2x) + b·k^x = 0. About 30%: two valid powers k^m1, k^m2 with distinct m ∈ {0, 1, 2}, giving two x answers. x is always an integer in [0, 2], never a logarithm. Scope predicate re-derives all three sets.
- Used in: not in a paper. The CorpusAnchor cites a 2025 Nov P1 1.1.4 4-mark item.

### discriminant_nature  (file: content/problems/discriminant_nature.py, template: template_discriminant_nature)
- Gives: ax² + bx + c = 0 with numeric integer coefficients, in standard form.
- Asks: "Determine the nature of the roots" → Δ value 1/1 + nature category 1/1.
- Answer kind: integer Δ + categorical label (non_real / real_equal / real_unequal_rational / real_unequal_irrational); verifier kind(s): numeric_equality (1) + exact_equality (1).
- Diagram: none.
- Fixed choices / limits: asks ONLY for the nature of the roots of a fully numeric quadratic. It NEVER asks for k-values (e.g. "for which k are the roots equal / real / non-real"), never has a parameter in the coefficients, and never asks to prove roots are real for all k. a ∈ {−2, −1, 1, 2}. The four natures are drawn equally often. Rational/equal cases are built from integer roots in [−5, 5]; non-real/irrational cases from vertex form with h ∈ [−4, 4] and |v| ∈ {1, 2, 3, 5, 6, 7}. Scope predicate recomputes Δ and the label.
- Used in: not in a paper. The CorpusAnchor cites 2025 M/J P1 5.2 (2m), but no paper slot uses it.

## Sequences & series

### identify_sequence_type  (file: content/problems/sequence_classification.py, template: template_identify_sequence_type)
- Gives: the first four terms T1; T2; T3; T4; … of an unlabelled integer sequence.
- Asks: state (with a reason) whether it is arithmetic, geometric, quadratic or neither: 1/1. Only the label is graded. The instruction asks for a reason, but the reason is not graded.
- Answer kind: categorical (one of arithmetic / geometric / quadratic / neither); verifier kind(s): exact_equality.
- Diagram: none.
- Fixed choices / limits: the type is drawn uniformly from the 4 options. Arithmetic: a ∈ [−12,12], d ∈ ±1..9 (d can be negative, never 0, so no constant sequence). Geometric: a ∈ ±1..6, r ∈ {−3,−2,2,3} (r can be negative; never fractional, never |r|<1). Quadratic: an²+bn+c with a ∈ {−2,−1,1,2,3} and b,c ∈ [−6,6]; draws that also read as geometric are rejected. "Neither" is always a near-miss arithmetic run with one of T2..T4 nudged by ±2/±3, never some other pattern. Always integer terms, always four consecutive terms from T1, no sigma.
- Used in: not in a paper.

### possible_sequence_types  (file: content/problems/sequence_classification.py, template: template_possible_sequence_types)
- Gives: only the first three terms T1; T2; T3; … of an unlabelled integer sequence.
- Asks: list every type (arithmetic / geometric / quadratic) the sequence is still consistent with: 2/2. Partial credit, one mark per correct type in the set.
- Answer kind: set of categories; the only reachable answers are {arithmetic}, {quadratic} and {geometric, quadratic}. Verifier kind(s): set_equality.
- Diagram: none.
- Fixed choices / limits: the shape is drawn from 3 options. Arithmetic: a ∈ [−10,10], d ∈ ±1..9 (d can be negative). Geometric: a ∈ ±1..6, r ∈ {−3,−2,2,3} (r can be negative; never fractional). Quadratic: a ∈ {−2,−1,1,2,3}, b,c ∈ [−6,6], rejected if it also reads as geometric. "Neither" is never offered. Integer terms only, first three terms only, no sigma.
- Used in: not in a paper.

### arith_seq_nth_term_formula  (file: content/problems/arithmetic_sequence.py, template: template_arith_nth_term_formula)
- Gives: the first three terms T1; T2; T3; … of a sequence labelled as arithmetic.
- Asks: the general term Tₙ: 2/2.
- Answer kind: linear expression in n (any equivalent form is accepted, e.g. a+(n−1)d or dn+(a−d)); verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: a ∈ [−20,20] (a = 0 is possible); d ∈ [−10,10]\{0}, so d can be negative but never 0. Integer terms only; never fractional or surd d. Always presented as the first three terms, never as two non-consecutive terms or in words; no sigma. The scope predicate (arith_nth_term_in_scope) re-checks that the terms are genuinely arithmetic with d ≠ 0 and the values within those bounds.
- Used in: 2025 M/J P1 2.1.1 (2 marks; auto_marks unset, so all 2 are engine-graded).

### arith_seq_nth_term_unlabeled  (file: content/problems/arithmetic_sequence.py, template: template_arith_nth_term_formula(partial labeled=False))
- Gives: the same first three terms as arith_seq_nth_term_formula, but the prompt says "the sequence" and never says "arithmetic".
- Asks: the general term Tₙ: 2/2. The student has to classify the sequence before applying a+(n−1)d.
- Answer kind: linear expression in n; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: identical generator and verifier to arith_seq_nth_term_formula (a ∈ [−20,20], d ∈ ±1..10 so d can be negative, integer terms only, first three terms shown, no sigma). The only change is the instruction wording. No scope predicate is registered for this id, but the draws are the same.
- Used in: not in a paper.

### arith_seq_find_term  (file: content/problems/arithmetic_sequence.py, template: template_arith_find_term)
- Gives: the first three terms T1; T2; T3; … of a labelled arithmetic sequence, plus a term number k.
- Asks: calculate T_k: 2/2.
- Answer kind: integer; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: a ∈ [−20,20], d ∈ ±1..10 (d can be negative), k ∈ [10,30]. Integer terms only. Always presented as the first three terms, never as a formula or two non-consecutive terms; no sigma. Asks for one term only, never a sum.
- Used in: not in a paper.

### arith_seq_find_term_unlabeled  (file: content/problems/arithmetic_sequence.py, template: template_arith_find_term(partial labeled=False))
- Gives: the same first three terms and term number k as arith_seq_find_term, but the prompt says "the sequence" and never says "arithmetic".
- Asks: calculate T_k: 2/2. The student has to classify the sequence first.
- Answer kind: integer; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: identical generator and verifier to arith_seq_find_term (a ∈ [−20,20], d ∈ ±1..10 so d can be negative, k ∈ [10,30], integer terms, first three terms shown, no sigma). The only change is the instruction wording.
- Used in: not in a paper.

### arith_seq_find_n  (file: content/problems/arithmetic_sequence.py, template: template_arith_find_n)
- Gives: the first three terms of a labelled arithmetic sequence, plus a target value V.
- Asks: which term equals V (the index n): 2/2.
- Answer kind: positive integer n; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: a ∈ [−20,20], d ∈ ±1..10 (d can be negative, so V can be negative), answer n ∈ [5,50]. V is always an exact term, so there is never a "no term equals V" or "first term exceeding V" inequality case. Integer terms only, first three terms shown, no sigma. The scope predicate requires (V−a)/d to be an integer with n in band.
- Used in: 2025 M/J P1 2.1.2 (2 marks; auto_marks unset, so all 2 are engine-graded).

### arith_seq_find_missing  (file: content/problems/arithmetic_sequence.py, template: template_arith_find_missing)
- Gives: three consecutive arithmetic terms with the middle one unknown, "T_before; x; T_after", with no ellipsis.
- Asks: the value of x: 2/2.
- Answer kind: integer; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: a ∈ [−20,20], d ∈ ±1..10 (d can be negative), and the gap sits at positions 3–20 deep in the sequence. The given terms are plain numbers, never algebraic expressions in x (no "2x+1; x+4; …" style solve-for-x). Integer terms only, no sigma. The scope predicate requires an even gap, i.e. an integer mean.
- Used in: not in a paper.

### arith_seq_from_two_terms  (file: content/problems/arithmetic_sequence.py, template: template_arith_from_two_terms)
- Gives: two non-consecutive terms, T_p = u and T_q = v, of an arithmetic sequence.
- Asks: (a) d 2/2; (b) a 2/2. Total 4, all auto.
- Answer kind: two integers; verifier kind(s): symbolic_equality ×2.
- Diagram: none.
- Fixed choices / limits: a ∈ [−15,15], d ∈ ±1..10 (d can be negative), p ∈ [2,5], q = p + (3..7). So the two terms are never consecutive and T1 is never one of them. Only term values are given, never a sum or a relation such as "T5 = 3·T2". Integer d and a only, no sigma. The scope predicate requires integer d and a within band.
- Used in: not in a paper.

### geo_seq_nth_term_formula  (file: content/problems/geometric_sequence.py, template: template_geo_nth_term_formula)
- Gives: the first three terms T1; T2; T3; … of a sequence labelled as geometric.
- Asks: the general term Tₙ: 2/2.
- Answer kind: exponential expression a·rⁿ⁻¹ in n (equivalent forms accepted); verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: a ∈ ±1..6; r ∈ {−3,−2,2,3}, so r can be negative but is always an integer with |r| ≥ 2. Never a fractional r and never |r| < 1 (a sequence like 8; 4; 2 is not producible). Integer terms only. Always presented as the first three terms, never two non-consecutive terms; no sigma.
- Used in: 2025 M/J P1 2.2.1 (2 marks; auto_marks unset, so all 2 are engine-graded).

### geo_seq_nth_term_unlabeled  (file: content/problems/geometric_sequence.py, template: template_geo_nth_term_formula(partial labeled=False))
- Gives: the same first three terms as geo_seq_nth_term_formula, but the prompt says "the sequence" and never says "geometric".
- Asks: the general term Tₙ: 2/2. The student has to classify the sequence first.
- Answer kind: exponential expression in n; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: identical generator and verifier to geo_seq_nth_term_formula (a ∈ ±1..6; r ∈ {−3,−2,2,3}, which can be negative but is never fractional or |r|<1; integer terms; first three terms shown; no sigma). The only change is the instruction wording.
- Used in: not in a paper.

### geo_seq_find_term  (file: content/problems/geometric_sequence.py, template: template_geo_find_term)
- Gives: the first three terms of a labelled geometric sequence, plus a term number k.
- Asks: calculate T_k: 2/2.
- Answer kind: integer; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: a ∈ ±1..6 (a can be negative); r ∈ {2,3}, positive only. This is narrower than nth_term: r is never negative and never fractional. k ∈ [4,7]. Integer terms only, first three terms shown, no sigma.
- Used in: not in a paper.

### geo_seq_find_term_unlabeled  (file: content/problems/geometric_sequence.py, template: template_geo_find_term(partial labeled=False))
- Gives: the same first three terms and term number k as geo_seq_find_term, but the prompt says "the sequence" and never says "geometric".
- Asks: calculate T_k: 2/2. The student has to classify the sequence first.
- Answer kind: integer; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: identical generator and verifier to geo_seq_find_term (a ∈ ±1..6; r ∈ {2,3} positive only, never negative or fractional; k ∈ [4,7]; integer terms; first three terms shown; no sigma). The only change is the instruction wording.
- Used in: not in a paper.

### geo_seq_find_n  (file: content/problems/geometric_sequence.py, template: template_geo_find_n)
- Gives: the first three terms of a labelled geometric sequence, plus a target value V.
- Asks: which term equals V (the index n): 3/3.
- Answer kind: positive integer n; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: a ∈ {1,2,3}, positive only; r ∈ {2,3}, positive integer only (never negative, never fractional); n ∈ [5,8]. So every term and V are positive. The pool is only 24 combinations and repeats are common. V is always an exact term, so the case is solvable by inspection or logs, and there is never an inequality such as "first term exceeding V". Integer terms, first three terms shown, no sigma. The scope predicate requires V = a·r^(n−1) exactly, with n in band.
- Used in: 2025 M/J P1 2.2.2 (3 marks; auto_marks unset, so all 3 are engine-graded).

### geo_seq_find_missing  (file: content/problems/geometric_sequence.py, template: template_geo_find_missing)
- Gives: three consecutive geometric terms with the middle one unknown, "T_before; x; T_after".
- Asks: the positive value of x (the geometric mean): 2/2.
- Answer kind: positive integer; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: a ∈ [1,6] and r ∈ {2,3}, all positive, so there is no ± choice and the prompt says "positive value". The first known term is a·r^pos with pos ∈ [1,4]. The pool is only 48 combinations. The given terms are plain numbers, never expressions in x (no "x−1; x+2; 2x+5" solve). Integer terms only, no sigma. The scope predicate requires a perfect-square product and an integer r ∈ {2,3}.
- Used in: not in a paper.

### geo_seq_from_two_terms  (file: content/problems/geometric_sequence.py, template: template_geo_from_two_terms)
- Gives: two terms of a geometric sequence, T_p = u and T_q = v.
- Asks: (a) r 2/2; (b) a 2/2. Total 4, all auto.
- Answer kind: two integers; verifier kind(s): symbolic_equality ×2.
- Diagram: none.
- Fixed choices / limits: a ∈ ±1..4; r ∈ {−3,−2,2,3}, so r can be negative but is always an integer with |r| ≥ 2 (never fractional). p ∈ {1,2,3}. The gap q−p is in {1,2,3} when r > 0, but only {1,3} when r < 0, because an odd gap is forced so that the sign of r is recoverable. The terms can be consecutive (gap 1) and can include T1 (p = 1). Only term values are given, never sums or ratios such as "T4/T2 = …". No sigma. The scope predicate requires an exact (q−p)-th-power ratio and a recoverable sign.
- Used in: not in a paper.

### geo_seq_next_terms  (file: content/problems/geometric_sequence.py, template: template_geo_next_terms)
- Gives: the first 3 or 4 terms of a labelled geometric sequence.
- Asks: (a) next term 1/1; (b) the term after that 1/1.
- Answer kind: two integers; verifier kind(s): symbolic_equality ×2.
- Diagram: none.
- Fixed choices / limits: a ∈ ±1..6; r ∈ {−3,−2,2,3}, so it can be negative (alternating signs) but is never fractional and never |r|<1. 3 or 4 terms are shown, always from T1. Integer terms only, no sigma.
- Used in: not in a paper.

### quad_seq_nth_term_formula  (file: content/problems/quadratic_sequence.py, template: template_quad_nth_term_formula)
- Gives: the first four terms T1; T2; T3; T4; … of a sequence labelled as quadratic.
- Asks: the general term Tₙ = an²+bn+c: 3/3.
- Answer kind: quadratic expression in n (equivalent forms accepted); verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: a ∈ {−2,−1,1,2,3}, so a can be negative. The second difference is 2a ∈ {−4,−2,2,4,6}, always even, which means a is always an integer: never a half-integer a, never an odd second difference. b, c ∈ [−6,6]. Integer terms only. Always presented as the first four consecutive terms from T1, never with a missing term to solve for (no "x; …" unknown term) and never as first differences only. No sigma.
- Used in: 2025 M/J P1 3.1 (3 marks; auto_marks unset, so all 3 are engine-graded).

### quad_seq_nth_term_unlabeled  (file: content/problems/quadratic_sequence.py, template: template_quad_nth_term_formula(partial labeled=False))
- Gives: the same first four terms as quad_seq_nth_term_formula, but the prompt says "the sequence" and never says "quadratic".
- Asks: the general term Tₙ: 3/3. The student has to see the constant second difference first.
- Answer kind: quadratic expression in n; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: identical generator and verifier to quad_seq_nth_term_formula (a ∈ {−2,−1,1,2,3}, so a is an integer and the second difference is even; b,c ∈ [−6,6]; integer terms; four terms from T1; no sigma). The only change is the instruction wording.
- Used in: not in a paper.

### quad_seq_next_terms  (file: content/problems/quadratic_sequence.py, template: template_quad_next_terms)
- Gives: the first four terms of a labelled quadratic sequence.
- Asks: (a) T5 1/1; (b) T6 1/1.
- Answer kind: two integers; verifier kind(s): symbolic_equality ×2.
- Diagram: none.
- Fixed choices / limits: a ∈ {−2,−1,1,2,3} (can be negative; the second difference is always even), b,c ∈ [−6,6]. Always exactly four terms from T1 and always asks for T5 and T6. Integer terms, no sigma.
- Used in: not in a paper.

### quad_seq_find_term  (file: content/problems/quadratic_sequence.py, template: template_quad_find_term)
- Gives: only the first three terms of a labelled quadratic sequence, plus a term number k.
- Asks: calculate T_k: 3/3. The student must derive Tₙ first.
- Answer kind: integer; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: a ∈ {−2,−1,1,2,3} (can be negative; integer a, even second difference), b,c ∈ [−6,6], k ∈ [10,20]. Three terms shown, so there is only one second difference. Integer terms, no sigma.
- Used in: not in a paper.

### quad_seq_find_n  (file: content/problems/quadratic_sequence.py, template: template_quad_find_n)
- Gives: the first three terms of a labelled quadratic sequence, plus a target value V.
- Asks: which term equals V (the index n): 4/4. The student derives Tₙ, solves the quadratic in n, and rejects the negative root.
- Answer kind: positive integer n; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: a ∈ {1,2} (positive only); b ∈ [0,6] (never negative); c ∈ [−4,6]; n ∈ [4,9]. The sequence is therefore always strictly increasing, and the other root is always negative. There is never a case with two valid positive indices, never a decreasing or negative-a sequence, and never a surd root. Integer terms, three terms shown, no sigma. The scope predicate requires a perfect-square discriminant and exactly one positive-integer root.
- Used in: not in a paper.

### quad_seq_consecutive_diff  (file: content/problems/quadratic_sequence.py, template: template_quad_consecutive_diff)
- Gives: the first four terms of a labelled quadratic sequence, plus a positive number D that is the difference between two consecutive terms.
- Asks: the larger of the two consecutive terms. Graded as (a) index n 1/1 and (b) the larger term T_(n+1) 2/2, total 3.
- Answer kind: integers; verifier kind(s): symbolic_equality ×2.
- Diagram: none.
- Fixed choices / limits: a ∈ {1,2,3}, positive only, so the first differences increase. b,c ∈ [−6,6]. The smaller index n ∈ [8,16], so D is always positive. Always asks for the larger term, never the smaller one or the index alone. Tₙ is not given, so the student derives it from the four terms (it is the 3.1 skill). Integer terms, no sigma.
- Used in: 2025 M/J P1 3.2 (3 marks; auto_marks unset, so all 3 are engine-graded).

### quad_seq_shift_negative  (file: content/problems/quadratic_sequence.py, template: template_quad_shift_negative)
- Gives: the first four terms of a quadratic sequence, with its general term Tₙ stated in the prompt. The prompt says that m is added to every term.
- Asks: the values of m for which only the terms strictly between T1 and T_L are negative. Graded as (a) the two threshold values 2/2 (set_equality, partial credit) and (b) the interval 1/1 (set_solution, endpoint openness checked). Total 3.
- Answer kind: a half-open integer interval −T1 ≤ m < −T2; verifier kind(s): set_equality + set_solution.
- Diagram: none.
- Fixed choices / limits: built in vertex form a(n−h)²+d with a ∈ {1,2,3} (positive only, so the sequence has a minimum) and integer axis h ∈ {3,4,5,6}, which makes the window symmetric: L = 2h−1 ∈ {5,7,9,11}. The minimum term d ∈ [1,10] keeps every original term positive. The interval is always closed at the low end and open at the high end. The window always starts at T1, never "negative from term k onward". Tₙ is given, so the question does not depend on 3.1. Integer terms, no sigma.
- Used in: 2025 M/J P1 3.3 (3 marks; auto_marks unset, so all 3 are engine-graded).

### arith_series_sum  (file: content/problems/series.py, template: template_arith_series_sum)
- Gives: an arithmetic series written as its first three terms "a + (a+d) + (a+2d) + …" (sign-aware), plus a number of terms n.
- Asks: Sₙ: 3/3.
- Answer kind: integer; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: a ∈ [−10,15], d ∈ ±1..6 (d can be negative), n ∈ [8,25]. Always presented as the first three terms plus n: never given the last term instead of n, never in sigma notation, never asks for the number of terms. Integer only.
- Used in: 2025 M/J P1 2.1.3 (3 marks; auto_marks unset, so all 3 are engine-graded).

### arith_series_find_n  (file: content/problems/series.py, template: template_arith_series_find_n)
- Gives: the first three terms of an arithmetic series, plus the value of Sₙ.
- Asks: the number of terms n: 4/4. The student solves a quadratic in n and rejects the negative root.
- Answer kind: positive integer; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: a ∈ [1,10] and d ∈ [1,6], both positive only, so d is never negative; n ∈ [5,12]. The partial sums increase, so there is exactly one positive root. There is never a decreasing series with two valid n, and never a sigma form. Integer only. The scope predicate requires a perfect-square discriminant and a unique positive-integer n.
- Used in: not in a paper.

### arith_series_sigma  (file: content/problems/series.py, template: template_arith_series_sigma)
- Gives: a sum in sigma notation, Σ_{k=1}^{n} (p·k + q).
- Asks: evaluate it: 3/3.
- Answer kind: integer; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: this is the only sigma item in the family. The summand is always linear in k (arithmetic, never geometric like 2^k). The lower limit is always 1. p ∈ [1,4] (positive only, so d > 0), q ∈ [−5,5], n ∈ [4,8] (small upper limits only). The task is always "evaluate": never "find n" in the upper limit, never "write this series in sigma notation", never a lower limit other than 1. Integer only.
- Used in: not in a paper.

### geo_series_finite  (file: content/problems/series.py, template: template_geo_series_finite)
- Gives: a geometric series written as its first three terms "a + ar + ar² + …" (sign-aware), plus a number of terms n.
- Asks: Sₙ: 3/3.
- Answer kind: integer; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: a ∈ ±1..6 (a can be negative); r ∈ {2,3}, positive integer only, so never negative, never fractional, never |r|<1. n ∈ [5,9]. Always presented as the first three terms plus n: never sigma, never given the last term, never asks for n from Sₙ. Integer only.
- Used in: 2025 M/J P1 2.2.3 (3 marks; auto_marks unset, so all 3 are engine-graded).

### geo_series_infinite  (file: content/problems/series.py, template: template_geo_series_infinite)
- Gives: a geometric series written as its first three terms (fractions shown as \frac), described as convergent.
- Asks: S∞: 3/3.
- Answer kind: exact fraction (rational); verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: r = num/den with den ∈ {2,3,4,5} and num a non-zero integer with |num| < den. So r can be negative and is always fractional with |r| < 1; possible values include ±1/2, ±1/3, ±2/3, ±1/4, ±3/4 and ±k/5. a ∈ ±1..6, an integer (can be negative). The prompt already states the series converges. It never asks for the convergence condition, never uses r in terms of x (no "for which x does it converge"), never asks for a or r given S∞, and never uses sigma notation.
- Used in: 2025 M/J P1 2.2.4 (3 marks; auto_marks unset, so all 3 are engine-graded).

## Functions & graphs

### parabola_from_graph  (file: content/problems/parabola_from_graph.py, template: template_parabola_from_graph)
- Gives: a sketch of a parabola with its two x-intercepts labelled (by x-value) and its y-intercept labelled as (0; c); the target form f(x) = ax² + bx + c.
- Asks: the equation of f in expanded form, 3/3 (worked as factored form a(x−x₁)(x−x₂), then the y-intercept gives a, then expand).
- Answer kind: expression (a quadratic with integer coefficients); verifier kind(s): symbolic_equality (3).
- Diagram: rendered graph of the parabola showing both roots and the y-intercept. The turning point is not marked.
- Fixed choices / limits: the roots are distinct integers from {−4..−1, 1..4}, so a root is never 0 and never a surd or fraction. a ∈ {±1, ±2, ±3}, so the parabola can open either way. It is always "two x-intercepts + y-intercept → equation": never a turning point plus a point (that is parabola_from_turning_point), never a single root (tangent to the axis), never a non-integer a. The answer is always requested in expanded form ax²+bx+c, though symbolic_equality accepts any equivalent form. There is no scope predicate.
- Used in: not in a paper (corpus anchor points at 2025 M/J P1 4.1).

### parabola_from_turning_point  (file: content/problems/parabola_from_turning_point.py, template: template_parabola_from_turning_point)
- Gives: a sketch of a parabola with its turning point labelled (p; q) and its y-intercept labelled (0; c); the target form f(x) = ax² + bx + c. The display line shows a(x − p)² + q.
- Asks: the equation of f in expanded form, 3/3 (vertex form, then the y-intercept gives a, then expand).
- Answer kind: expression (a quadratic with integer coefficients); verifier kind(s): symbolic_equality (3).
- Diagram: rendered graph showing the labelled turning point and the labelled y-intercept. The x-intercepts are never labelled (they may be irrational).
- Fixed choices / limits: the vertex is always off the y-axis: p ∈ {±1, ±2, ±3} and q ∈ {±1..±4}, never 0. a ∈ {±1, ±2, ±3}, either sign. The second given point is always the y-intercept, never an arbitrary point on the curve. The turning point is always a lattice point. There is no scope predicate.
- Used in: not in a paper (corpus anchor points at 2025 M/J P1 4.2).

### hyperbola_from_graph  (file: content/problems/hyperbola_from_graph.py, template: template_hyperbola_from_graph)
- Gives: a sketch of y = a/(x+p) + q with both asymptotes drawn and labelled as equations (x = −p, y = q), plus one lattice point on the curve labelled with its coordinates; the target form y = a/(x+p) + q.
- Asks: the equation of the hyperbola, 3/3 (read the asymptotes, substitute the point to solve for a, state the equation).
- Answer kind: expression (a rational function); verifier kind(s): symbolic_equality (3). A combined single-fraction form is accepted.
- Diagram: rendered graph of both branches with dashed asymptotes and one marked point.
- Fixed choices / limits: p, q ∈ {±1, ±2, ±3}, so the asymptotes are never on the axes. a = d·k with d, k ∈ {±1, ±2, ±3}, so a ∈ {±1, ±2, ±3, ±4, ±6, ±9} and **either sign of a and of q occurs** (unlike hyperbola_properties). The point is always a lattice point off both asymptotes. The given point is never an intercept by design, though it can coincide with one. There is no scope predicate.
- Used in: not in a paper (corpus anchor points at 2025 M/J P1 4.3).

### hyperbola_properties  (file: content/problems/hyperbola_properties.py, template: template_hyperbola_properties) — COMPOUND shared stem
- Gives: the equation f(x) = a/(x − m) + q (with m = −p) **and** a rendered graph with M (the asymptote intersection), C (the x-intercept), D (the y-intercept) and A (the point closest to M) marked by letter only, no coordinates.
- Asks (6 sub-parts, headline 15, auto 9 / manual 6):
  - (1) coordinates of M: 2/2.
  - (2) coordinates of D, the y-intercept: 1/2.
  - (3) t, if y = x + t is an axis of symmetry: 1/2.
  - (4) the x-values for which f(x) ≤ 0: 2/4.
  - (5) coordinates of A, the point on f closest to M: 2/3.
  - (6) a single transformation maps f to h(x) = −a/(x − m) + q; find the length AA′: 1/2.
- Answer kind: M, A, t and AA′ are integers; D_y is an integer or a fraction (a/p + q); (4) is a half-open interval [C; m) with integer ends. Verifier kind(s): symbolic_equality (M and A graded coordinate-wise), set_solution (the (4) interval, 2 marks).
- Diagram: rendered hyperbola with its asymptotes, and M, C, D, A marked.
- Fixed choices / limits:
  - **a > 0 only**, and a ∈ {1, 4, 9} (a perfect square, so A is a lattice point).
  - **q > 0 only**, with q | a. A q-sign extension that would mirror (4) is deferred per memory.
  - p ∈ {±1, ±2, ±3}, with p ≠ √a and p ≠ −a/q.
  - The pool is only about 30 distinct stems; seeds 1 and 2 give the same stem.
  - (3) always uses the y = x + t axis, never y = −x + t.
  - (4) is always "f ≤ 0", never ≥, < or >.
  - A is always on the upper-right branch.
  - **(6) mismatch:** the printed h is f reflected in its asymptote, but the memo and grader use a y-axis reflection (AA′ = 2|A_x|). The correct value for the printed h is 2√a, and the two disagree in all 3 samples.
  - Scope predicate: True.
- Used in: 2025 M/J P1 Q4 (15m; auto 9, manual 6).

### parabola_properties  (file: content/problems/parabola_properties.py, template: template_parabola_properties) — COMPOUND shared stem
- Gives: f(x) = a(x + p)² + q, with the turning point C(h; q) and a second point B(bx; by) stated in the text, plus a rendered graph of f with C and B marked.
- Asks (3 sub-parts, headline 9, auto 3 / manual 6):
  - (1) show that f(x) = [expanded form], i.e. find a from B and expand: 2/3.
  - (2) the value(s) of k for which f(x) + k has no real roots: 1/2.
  - (3) g′ is f reflected in y = q; sketch g given g(0) < 0, showing the stationary points: 0/4 (sketch).
- Answer kind: a is an integer; f is an expanded expression; k is an interval (−∞; −q). Verifier kind(s): symbolic_equality (a, f), set_solution (the k-set).
- Diagram: rendered downward parabola with C and B marked. Sub-part (3) is a student-drawn sketch, hand-marked in full.
- Fixed choices / limits:
  - **The parabola is always downward**: a ∈ {−1, −2, −3}.
  - h ∈ {±1, ±2}, so the vertex is always off the y-axis.
  - **q > 0 only**: q ∈ {2, 3, 4, 6}.
  - B always sits 1 or 2 units horizontally from the vertex.
  - (1) is always a "show that", so the target equation appears in the question.
  - (2) is always "no real roots" (k < −q), never "two real roots" or "equal roots".
  - (3) always reflects in y = q (the turning point's y-value) and always uses g(0) < 0. The resulting g is always strictly increasing with no stationary points; a g with turning points never occurs.
  - Scope predicate: True.
- Used in: 2025 M/J P1 Q5 (9m; auto 3, manual 6).

### exponential_inverse  (file: content/problems/exponential_inverse.py, template: template_exponential_inverse) — COMPOUND shared stem
- Gives: f(x) = p^x + q and g(x) = mx + c meeting at A(ax; ay), with A's coordinates, B(0; by) (the y-intercept of f) and E (the x-intercept of g, not given as coordinates), plus a rendered graph of both.
- Asks (4 sub-parts, headline 11, auto 6 / manual 5):
  - (1) the values of p and q: 2/4.
  - (2) the range of f: 1/1.
  - (3) g⁻¹ also passes through B; find the equation of g: 2/4.
  - (4) the equation of g⁻¹: 1/2.
- Answer kind: p is an integer or a unit fraction; q is an integer; the range is the interval (q; ∞); g and g⁻¹ are linear expressions whose slopes are usually fractions. Verifier kind(s): symbolic_equality (p, q, the slope of g, g, g⁻¹), set_solution (the range).
- Diagram: rendered exponential, line, asymptote y = q and the points A, B, E, all on one set of axes.
- Fixed choices / limits:
  - **f is always p^x + q**: never a·p^x, never p^(x+k), no leading coefficient, no horizontal shift.
  - The base/x-coordinate pairs are (p, ax) ∈ {(2,2), (2,3), (3,2), (4,2)} or their reciprocal mirrors (1/2,−2), (1/2,−3), (1/3,−2), (1/4,−2), so f can increase or decrease.
  - by ∈ {−6..6} \ {0, 1}, so q ∈ {−7..−2, 1..5}.
  - The range is always y > q; y < q never occurs.
  - **The inverse is only ever of the straight line g**, never of the exponential. **No log function appears anywhere.**
  - The coupling hook is always "g⁻¹ passes through B".
  - E is marked but never asked about.
  - Scope predicate: True.
- Used in: 2025 M/J P1 Q6 (11m; auto 6, manual 5).

### circle_from_graph  (file: content/problems/circle_from_graph.py, template: template_circle_from_graph)
- Gives: a sketch of a circle with its centre labelled (a; b), one lattice point on the circle labelled, and a radius segment drawn between them; the target form (x−a)² + (y−b)² = r².
- Asks: the equation of the circle, 3/3 (read the centre, compute r² with the distance formula, state the equation).
- Answer kind: equation (graded as its "= 0" side; the expanded form is also accepted); verifier kind(s): symbolic_equality (3).
- Diagram: rendered circle at equal aspect ratio, with the centre, the point and the radius marked.
- Fixed choices / limits: this is a P2 analytic-geometry item. The centre is always off both axes: a, b ∈ {±1, ±2}, never the origin. The point sits at offset (dx, dy) ∈ {±1, ±2, ±3}², so r² is an integer in {2, 5, 8, 10, 13, 18} and r is never asked as a surd. The centre is always given; it is never found from a diameter's endpoints or by completing the square. There is no tangent-line part. There is no scope predicate.
- Used in: not in a paper (corpus anchor points at 2025 M/J P2 3.1).

### exponential_from_graph  (file: content/problems/exponential_from_graph.py, template: template_exponential_from_graph)
- Gives: a sketch of y = a·b^x + q with the asymptote labelled y = q and two labelled points, (0; a+q) and (1; ab+q); the target form y = a·b^x + q.
- Asks: the equation, 3/3 (q from the asymptote, a from the y-intercept, b from the point at x = 1).
- Answer kind: expression; verifier kind(s): symbolic_equality (3).
- Diagram: rendered exponential with the dashed asymptote and the two marked points.
- Fixed choices / limits: **the exponent is always b^x**, never b^(x+p), with no horizontal shift. **The base b ∈ {2, 3} only**: never a fraction or decay base, never e. a ∈ {±1, ±2, ±3} (either sign, so the graph can be reflected), q ∈ {±1, ±2, ±3} (never 0). The two points are always at x = 0 and x = 1. **No log or inverse is involved.** There is no scope predicate.
- Used in: not in a paper (corpus anchor points at 2025 M/J P1 4.4).

## Finance

### finance_effective_rate  (file: content/problems/finance.py, template: template_effective_rate)
- Gives: a nominal rate r% p.a. compounded m times a year (investment framing).
- Asks: the annual effective rate as a percentage, correct to 2 dp. 2/2 marks.
- Answer kind: decimal percentage (2 dp asked); verifier kind: numeric_equality (±0.01 abs OR rel 1e-4).
- Diagram: none
- Fixed choices / limits: r ∈ {9, 10.5, 12, 13.5, 15, 16.5, 18}; m ∈ {2, 4, 12} (semi-annual, quarterly, monthly; **never annual**). Direction is nominal→effective only; **the unknown is i_eff**. No principal and no amount. The instruction explicitly asks for 2 dp. The paper anchor (15% monthly → 16.08%) is inside the menus. Sinking fund / outstanding balance: n/a (rate-only card).
- Used in: 2025 M/J P1 7.1 (2m, auto_marks=None → fully engine-graded, whole value)

### finance_lump_plus_annuity  (file: content/problems/finance.py, template: template_lump_plus_annuity)
- Gives: a once-off lump sum P invested at r% p.a. compounded monthly. After d years, monthly deposits of x begin and run for k years. The last deposit falls on the valuation date, which is L = d + k years after the start.
- Asks: the total in the account immediately after the final deposit. 6/6 marks, a single value. The memo splits it into lump FV + annuity FV.
- Answer kind: money (cents); verifier kind: numeric_equality.
- Diagram: none (no timeline drawn)
- Fixed choices / limits:
  - **Monthly compounding only** (m = 12 hard-coded) and **deposits are monthly only**.
  - The deposit stream is an **ordinary annuity** (last deposit on the valuation date). There is **no due option and no timing flag**.
  - The deferral **always exists**: d = L − k ≥ 1 year. The lump always starts at t = 0. The deposit stream always ends exactly at the valuation date; it never stops earlier and then grows on.
  - L ∈ {3, 4, 5} years; k ∈ {1, 2, 3} with k < L. P ∈ {8000, 10000, 12000, 15000, 20000}; x ∈ {300, 400, 500, 750, 1000}; r ∈ {8, 9, 9.5, 10.5, 11}.
  - **The unknown is only the total F**. Never x, n or P.
  - No withdrawals, no rate change, no second lump, no sinking fund, no outstanding balance.
- Used in: 2025 M/J P1 7.3 (6m, auto_marks=None → whole 6 engine-graded)

### finance_compound_periodic_amount  (file: content/problems/compound_periodic.py, template: template_compound_amount)
- Gives: principal P, nominal r% p.a. compounded m times a year, for n years.
- Asks: the accumulated amount A. 3/3 marks.
- Answer kind: money (cents); verifier kind: numeric_equality.
- Diagram: none
- Fixed choices / limits:
  - m ∈ {4, 12} only (quarterly or monthly). **Never annual, never semi-annual, never daily.** Annual lives in the unassigned id finance_compound_growth.
  - P ∈ {5000, 12000, 25000, 48000, 85000, 150000, 320000, 750000, 1600000}; r ∈ {5.8, 6, 6.8, 7.8, 8.7, 9.5, 11.2, 13.5, 15}; n ∈ 2..16 whole years.
  - **The unknown is A.** One lump sum, one rate, no mid-term rate change or extra deposit.
  - There is no "solve n (years) by logs" mode for a lump sum anywhere in the family. No sinking fund or outstanding balance.
- Used in: not in a paper

### finance_compound_periodic_principal  (file: content/problems/compound_periodic.py, template: template_compound_principal)
- Gives: a target amount A, r% p.a. compounded m times a year, and n years.
- Asks: the amount P to invest now. 2/2 marks.
- Answer kind: money (cents); verifier kind: numeric_equality.
- Diagram: none
- Fixed choices / limits:
  - m ∈ {4, 12} only. A ∈ {50000, 100000, 250000, 500000, 1000000, 1600000} (round targets). r and n come from the same menus as _amount.
  - **The unknown is P (present value).** Single lump; no annuity element; no sinking fund or outstanding balance.
- Used in: not in a paper

### finance_compound_periodic_rate  (file: content/problems/compound_periodic.py, template: template_compound_rate)
- Gives: P, the amount A it grows to (shown to the cent), n years, and m.
- Asks: the nominal annual rate. 3/3 marks.
- Answer kind: percentage (always a clean menu value, e.g. 6 or 5.8); verifier kind: numeric_equality (±0.01 abs).
- Diagram: none
- Fixed choices / limits:
  - m ∈ {4, 12} only. n is **whole years** 2..16. The anchor's 6-month term is not reachable because the period count is always m × whole years.
  - **The unknown is r (nominal).** Never effective, never n.
  - A is built by growing a menu rate, so the answer is exactly that rate. No sinking fund or outstanding balance.
- Used in: not in a paper

### finance_appreciation  (file: content/problems/compound_periodic.py, template: template_appreciation)
- Gives: the current price of an item and an annual price-rise rate r%.
- Asks: its cost in n years. 2/2 marks.
- Answer kind: money (cents); verifier kind: numeric_equality.
- Diagram: none
- Fixed choices / limits:
  - **Annual compounding only** (m = 1 by convention). Growth only; decay is in the depreciation ids.
  - Price ∈ {8500, 15000, 24999, 42000, 68000, 125000, 350000}; r ∈ {5.8, 6, 6.8, 7.8, 8.7}; n ∈ 3..10.
  - **The unknown is A.** Never the rate or n.
  - Always framed as "rises in price"; the word "inflation" never appears. No sinking fund.
- Used in: not in a paper

### finance_nominal_to_effective  (file: content/problems/nominal_effective.py, template: template_nominal_to_effective)
- Gives: a nominal rate i% p.a. compounded m times a year.
- Asks: convert it to the effective annual rate. 2/2 marks.
- Answer kind: percentage decimal; verifier kind: numeric_equality (±0.01 abs only, no rel band).
- Diagram: none
- Fixed choices / limits:
  - m ∈ {4, 12} only. This differs from finance_effective_rate, which also allows semi-annual (m = 2).
  - i ∈ {6, 6.8, 7.8, 8.7, 9.5, 11.2, 12, 13.5, 15}.
  - **The unknown is i_eff.** No principal.
  - The instruction does **not** ask for 2 dp, and the memo prints the unrounded float (e.g. "8,987975522562873%").
  - Near-duplicate of finance_effective_rate with a different menu. Sinking fund / outstanding balance: n/a (rate-only).
- Used in: not in a paper

### finance_effective_to_nominal  (file: content/problems/nominal_effective.py, template: template_effective_to_nominal)
- Gives: an effective annual rate and a target compounding frequency m.
- Asks: the equivalent nominal rate compounded m times a year. 2/2 marks.
- Answer kind: percentage (always a clean menu value); verifier kind: numeric_equality (±0.01 abs).
- Diagram: none
- Fixed choices / limits:
  - m ∈ {4, 12} only. The effective rate is generated by growing a nominal menu value.
  - **The given effective rate is displayed unrounded** in the instruction (e.g. "8,987975522562873%"). This is a presentation defect; an exam would give 2 dp.
  - **The unknown is i_nom.** No principal. Sinking fund / outstanding balance: n/a (rate-only).
- Used in: not in a paper

### finance_fv_annuity_amount  (file: content/problems/future_value_annuity.py, template: template_fv_annuity_amount)
- Gives: a regular deposit x, r% p.a. compounded m times a year, for n years. The stem states whether deposits are made at the end or the start of each period.
- Asks: the future value F. 4/4 marks.
- Answer kind: money (cents); verifier kind: numeric_equality.
- Diagram: none
- Fixed choices / limits:
  - **`timing` param ∈ {ordinary, due}, drawn 50/50.** A due annuity multiplies the ordinary F by (1+i).
  - m ∈ {4, 12}. The deposit period always equals the compounding period.
  - x ∈ {500, 750, 1000, 1500, 2000, 2300, 3000, 5000}; r ∈ {5.8, 6.8, 7.8, 8.7, 9.5}; n ∈ 3..20 years.
  - Deposits start immediately: **no deferral, no gap, no stop-then-grow**. Not framed as a sinking fund; outstanding balance n/a.
  - **The unknown is F.**
  - Marks are fixed at 4 whatever the timing (the memory note flags an ordinary 3 vs due 4 split as deferred).
- Used in: not in a paper

### finance_fv_annuity_deposit  (file: content/problems/future_value_annuity.py, template: template_fv_annuity_deposit)
- Gives: a round savings goal F, r% p.a. compounded m times a year, n years, and the deposit timing (end or start of each period).
- Asks: the regular deposit x. 4/4 marks.
- Answer kind: money (cents); verifier kind: numeric_equality.
- Diagram: none
- Fixed choices / limits:
  - `timing` ∈ {ordinary, due}, random. m ∈ {4, 12}. F ∈ {100000, 250000, 500000, 750000, 1000000, 1500000}. r and n come from the same menus as _amount.
  - **The unknown is x.** No deferral.
  - **No sinking-fund framing:** no asset replacement cost and no scrap-value offset.
- Used in: not in a paper

### finance_fv_annuity_n  (file: content/problems/future_value_annuity.py, template: template_fv_annuity_n)
- Gives: a deposit x, r% p.a. compounded m times a year, and a target amount (shown to the cent, never round).
- Asks: how many deposits reach at least the target. 4/4 marks.
- Answer kind: integer count of deposits; verifier kind: numeric_equality (tol 0.01 → exact).
- Diagram: none
- Fixed choices / limits:
  - **Ordinary only**: timing is fixed, with no due option.
  - **Rounding is CEILING.** The target sits midway between the (N−1)-th and N-th accumulated values, so the unrounded n always ends in .50 (visible in the samples).
  - N ∈ 12..60. m ∈ {4, 12}. x and r come from the same menus as _amount.
  - **The unknown is n (number of deposits)**, not years, and it is never converted to years. Not framed as a sinking fund.
- Used in: not in a paper

### finance_pv_annuity_amount  (file: content/problems/present_value_annuity.py, template: template_pv_annuity_amount)
- Gives: a payment x made at the end or start of each period, r% p.a. compounded m times a year, over n years (loan framing).
- Asks: the loan amount (present value). 3/3 marks.
- Answer kind: money (cents); verifier kind: numeric_equality.
- Diagram: none
- Fixed choices / limits:
  - **`timing` ∈ {ordinary, due}, random.** A due annuity multiplies by (1+i).
  - m ∈ {4, 12}. x ∈ {2300.98, 10000, 11250, 20000}; r ∈ {6, 6.8, 11.2, 13.5}; n ∈ 5..25 years.
  - Always a loan framing, never a retirement or withdrawal fund.
  - **No deferred first payment** (the "first payment k months after the loan" pattern is absent).
  - **The unknown is P.** No outstanding-balance or sinking-fund part.
- Used in: not in a paper

### finance_pv_annuity_payment  (file: content/problems/present_value_annuity.py, template: template_pv_annuity_payment)
- Gives: a loan amount P, n years, r% p.a. compounded m times a year, and the payment timing (end or start of each period).
- Asks: the equal payment x. 4/4 marks.
- Answer kind: money (cents); verifier kind: numeric_equality.
- Diagram: none
- Fixed choices / limits:
  - `timing` ∈ {ordinary, due}, random. m ∈ {4, 12}.
  - P ∈ {100000, 250000, 500000, 750000, 1000000, 1250000, 1600000}; r and n come from the same menus as _amount.
  - **The unknown is x.**
  - No deferral, no deposit or balloon payment, no outstanding balance, no sinking fund. The payment period always equals the compounding period.
- Used in: not in a paper

### finance_pv_annuity_n  (file: content/problems/present_value_annuity.py, template: template_pv_annuity_n)
- Gives: a present value (shown to the cent, never round), a payment or withdrawal x, and r% p.a. compounded m times a year.
- Asks: either "how many payments clear the loan" or "how many full withdrawals are possible". 5/5 marks.
- Answer kind: integer count; verifier kind: numeric_equality (tol 0.01 → exact).
- Diagram: none
- Fixed choices / limits:
  - **`mode` ∈ {loan → CEILING, withdrawal → FLOOR}, random 50/50.**
  - **Ordinary only**: no due option.
  - The unrounded N* is placed 0.15–0.85 inside the gap, so the rounding direction is unambiguous. N ∈ 24..180.
  - x ∈ {2300.98, 10000, 11250, 20000}; r ∈ {6, 6.8, 11.2, 13.5}; m ∈ {4, 12}.
  - PV is derived from x, so it is **never a round figure**. The anchor's round R500 000 fund can't be reproduced verbatim, though its x, r and m are on the menu.
  - Does **not** ask for the final partial payment or withdrawal, or the balance left over. No sinking fund.
  - **The unknown is n.**
- Used in: 2025 M/J P1 7.2 (5m, auto_marks=None → whole 5 engine-graded)

### finance_pv_annuity_total_interest  (file: content/problems/present_value_annuity.py, template: template_pv_annuity_total_interest)
- Gives: a loan P, the number of payments N, the instalment x (shown to the cent), and the rate and term as context.
- Asks: the total interest paid, x·N − P. 2/2 marks.
- Answer kind: money (cents); verifier kind: numeric_equality.
- Diagram: none
- Fixed choices / limits:
  - The instalment is **given** (computed as ordinary); the student does not solve it.
  - Ordinary only. m ∈ {4, 12}; P, r and n come from the pv_annuity_payment menus.
  - A standalone card: not chained to a previous "find x" part.
  - **The unknown is total interest.** Not interest in year k, not the outstanding balance. No sinking fund.
- Used in: not in a paper

### finance_depreciation_amount  (file: content/problems/depreciation.py, template: template_depreciation_amount)
- Gives: the asset price P, a depreciation rate r% p.a., the method (named in the stem), and n years.
- Asks: the book value after n years. 2/2 marks.
- Answer kind: money (cents); verifier kind: numeric_equality.
- Diagram: none
- Fixed choices / limits:
  - **`model` ∈ {straight_line, reducing_balance}, random**, and named in the stem.
  - P ∈ {5000, 12000, 18000, 45000, 80000, 120000, 200000}; r ∈ {10, 15, 20, 25}; n ∈ 3..8.
  - For straight-line, i·n ≤ 0.85, so the book value never reaches 0.
  - Annual only: no compounding frequency. **The unknown is A.**
  - No scrap-value or trade-in comparison, and no sinking fund to replace the asset.
- Used in: not in a paper

### finance_depreciation_rate  (file: content/problems/depreciation.py, template: template_depreciation_rate)
- Gives: the asset price P, the book value A after n years, and that the method is straight-line.
- Asks: the annual depreciation rate. 2/2 marks.
- Answer kind: percentage (always 10, 15, 20 or 25); verifier kind: numeric_equality (±0.01 abs).
- Diagram: none
- Fixed choices / limits:
  - **Straight-line only**: there is **no reducing-balance solve-rate** (which would need a root).
  - Absolute rands are always given; the anchor's "value halves" ratio form is not produced.
  - Answer set is only {10, 15, 20, 25}%. n ∈ 3..8 with i·n ≤ 0.85.
  - **The unknown is r.** No sinking fund.
  - The sampled draws repeat heavily: 2 of 3 seeds are identical, and all three answer 10.
- Used in: not in a paper

### finance_depreciation_to_zero  (file: content/problems/depreciation.py, template: template_depreciation_to_zero)
- Gives: the asset price P and a straight-line rate r%.
- Asks: after how many years the book value is zero. 2/2 marks.
- Answer kind: integer years; verifier kind: numeric_equality (tol 0.01 → exact).
- Diagram: none
- Fixed choices / limits:
  - **Straight-line only.** **CEILING** of 100/r. r ∈ {10, 15, 20, 25}, so the answer is only ever 10, 7, 5 or 4. P is cosmetic and does not affect the answer.
  - **The unknown is n.**
  - No reducing-balance "years to reach value X" (log solve) mode exists. No sinking fund.
- Used in: not in a paper

## Calculus

### derivative_first_principles  (file: content/problems/derivative_first_principles.py, template: template_derivative_first_principles)
- Gives: f(x) = ax² + bx + c as an equation.
- Asks: determine f′(x) from first principles. Two graded steps: the simplified difference quotient [f(x+h)−f(x)]/h = 2ax + ah + b, 3 marks; and the limit f′(x), 2 marks. Total 5/5.
- Answer kind: expressions (one in x and h, one in x); verifier kind(s): symbolic_equality ×2.
- Diagram: none.
- Fixed choices / limits: **quadratics only**: a ∈ {±1, ±2, ±3}, b, c ∈ [−6, 6] integers. It is never a cubic, never a/x or a√x, never a bare ax², and never "f′ at a point". Answering with only the power-rule result earns just the 2 derivative marks. There is no scope predicate.
- Used in: 2025 M/J P1 8.1 (5m, fully auto 5/5).

### derivative_rules  (file: content/problems/derivative_rules.py, template: template_derivative_rules)
- Gives: f(x) = a₁xⁿ + a₂√x + a₃/xᵐ + k as an equation (the terms are shown in shuffled order).
- Asks: differentiate f, rewriting surds and quotients as powers first: 3/3.
- Answer kind: expression with negative and half powers; verifier kind(s): symbolic_equality (3).
- Diagram: none.
- Fixed choices / limits:
  - **Always exactly four terms.**
  - A power term with n ∈ {2, 3, 4}.
  - A **square-root term only**, never a cube root or x^(3/2).
  - A reciprocal a/xᵐ with m ∈ {1, 2, 3}.
  - A nonzero constant.
  - Coefficients are nonzero integers from ±2..±6.
  - There is never a product, a quotient of polynomials, or a Leibniz-notation (dy/dx) variant with y instead of f.
  - There is no scope predicate.
- Used in: not in a paper.

### derivative_polynomial  (file: content/problems/derivative_polynomial.py, template: template_derivative_polynomial)
- Gives: a polynomial f(x) of degree 2 or 3.
- Asks: determine d/dx[f(x)]: 2/2.
- Answer kind: expression (a polynomial); verifier kind(s): symbolic_equality (2).
- Diagram: none.
- Fixed choices / limits: the top degree is 2 or 3. The leading coefficient is from ±2..±4, and the next term's coefficient from ±2..±5 is always nonzero. The linear coefficient is in [−6, 6] and may be 0. **A nonzero constant is always present**, so the source's constant-free shape never occurs exactly. Coefficients are integers only (no fractions, no negative powers). There is no scope predicate.
- Used in: 2025 M/J P1 8.2.1 (2m, fully auto 2/2).

### derivative_surd_product  (file: content/problems/derivative_surd_product.py, template: template_derivative_surd_product)
- Gives: g(x) = c√x(x − r)².
- Asks: determine g′(x), multiplying out and writing each term as a power first: 4/4.
- Answer kind: expression with powers x^(3/2), x^(1/2), x^(−1/2), often with fractional coefficients; verifier kind(s): symbolic_equality (4).
- Diagram: none.
- Fixed choices / limits: **the shape is always √x × (squared binomial)**: c, r ∈ {±1..±5}. It is never a cube root, never (x−r)³, never a quotient like (x²−1)/√x, never x^(-1)·(…). There is no scope predicate.
- Used in: 2025 M/J P1 8.2.2 (4m, fully auto 4/4).

### common_tangent_parabolas  (file: content/problems/common_tangent_parabolas.py, template: template_common_tangent_parabolas)
- Gives: the line y = mx + k, f(x) = Ax² + Bx + C in full, and g(x) = ax² + bx + c₀ with a and b unknown and c₀ given. The line touches both parabolas at the same point.
- Asks: the values of a and b: 1 mark each, 2/2 auto. The paper slot gives 6 marks: auto 2, and 4 manual method (f′ = m, the touch point, setting up the 2×2 system).
- Answer kind: two integers; verifier kind(s): numeric_equality ×2.
- Diagram: none (the "line below" is the displayed equation).
- Fixed choices / limits: A ∈ {±1, ±2}, B ∈ [−6, 6], C ∈ [−9, 9]. The touch point x_t ∈ {±1, ±2, ±3}. a ∈ {±1, ±2, ±3} \ {A}. **It is always a common touch point**: never a line tangent to the two curves at different points, never "find the tangent line" itself. f is always fully known, and only g's constant is given. There is no scope predicate.
- Used in: 2025 M/J P1 8.3 (6m; auto 2, manual 4).

### cubic_shared_analysis  (file: content/problems/cubic_shared_analysis.py, template: template_cubic_shared_analysis) — COMPOUND shared stem
- Gives: a cubic stated both as f(x) = x³ + … (expanded) and as (x − p)(x − k)², with k an unknown.
- Asks (5 sub-parts, headline 18, auto 6 / manual 12):
  - (1) show that k = [value]: 1/2.
  - (2) coordinates of the turning points: 2/4.
  - (3) the concavity of f at x = q: 1/2.
  - (4) draw the graph of f, labelling the turning points and intercepts: 0/4 (sketch).
  - (5) the maximum vertical distance between f and h = −2f′ on the open interval between the turning-point x-values: 2/6.
- Answer kind: k, x₂ and y₂ are integers; the concavity is categorical (concave_up / concave_down); d_max is a surd a + b√n, and a 2-dp decimal is accepted. Verifier kind(s): numeric_equality (k, x₂, y₂), exact_equality (the concavity tag), symbolic_equality (d_max, 2 marks).
- Diagram: no stem diagram. Sub-part (4) asks the student to sketch.
- Fixed choices / limits:
  - **Always the repeated-root form (x−p)(x−k)², and always monic** (leading coefficient 1, never −1 or 2).
  - p ∈ {−4..5}, k ∈ {−4..4}, p ≠ k, and 3 | (k+2p). The turning points are always (k; 0) and the integer point ((k+2p)/3; y₂).
  - (1) is always "show that k = …", so the value appears in the question.
  - h = −2f′ is hard-coded.
  - The concavity point q is always 1–4 units left of both turning points. Because f is monic, **(3) is always "concave down"** (confirmed in all 3 samples).
  - Scope predicate: True.
- Used in: 2025 M/J P1 Q9 (18m; auto 6, manual 12).

### tangent_line  (file: content/problems/tangent_line.py, template: template_tangent_line)
- Gives: a cubic f(x) = ax³ + bx² + cx + d and a point given as x = x₀.
- Asks: the equation of the tangent at x = x₀. The gradient f′(x₀) is 1 mark and the tangent y = mx + k is 2 marks: 3/3.
- Answer kind: an integer gradient, and a linear expression; verifier kind(s): numeric_equality (1), symbolic_equality (2).
- Diagram: none.
- Fixed choices / limits: **always a cubic, with the tangent at a given x-value.** It is never at a given gradient, never from an external point, never a normal line, never on a quadratic or hyperbola. a ∈ {±1, ±2}, b ∈ [−4, 4], c, d ∈ [−6, 6], x₀ ∈ [−3, 3] (x₀ = 0 can occur). All values are integers. There is no scope predicate.
- Used in: not in a paper.

### cubic_stationary_points  (file: content/problems/cubic_stationary_points.py, template: template_cubic_stationary_points)
- Gives: a general cubic f(x) = ax³ + bx² + cx + d as an equation.
- Asks: find the turning points and classify each as a local max or min (three graded steps, 6/6):
  - the stationary x-values: 2 marks.
  - the turning-point coordinates: 2 marks.
  - the max/min classification by the f″ test: 2 marks.
- Answer kind: a set of integers, a set of integer coordinate pairs, and a set of (x, max/min) pairs; verifier kind(s): set_equality ×3 (partial credit per element).
- Diagram: none.
- Fixed choices / limits: the cubic is built backward from **two distinct integer stationary x-values** in [−4, 4]. a ∈ {±1, ±2}, d ∈ [−6, 6], all coefficients are integers. It is **not** necessarily a repeated-root form, and the cubic's roots are never asked. There is never a single stationary or inflection-type point (the scope predicate rejects Δ ≤ 0). There is never a "k for three real roots" or other graph-reading variant (noted as deferred). Scope predicate: True.
- Used in: not in a paper.

### optimisation_solve  (file: content/problems/optimisation_solve.py, template: template_optimisation_solve)
- Gives: a ready-made quantity Q(x) = ax + b/x with x > 0.
- Asks: the x that minimises Q, and the minimum value. Three graded steps, 3/3: Q′(x) is 1 mark, the optimal x is 1 mark, the minimum value is 1 mark.
- Answer kind: an expression, and two integers; verifier kind(s): symbolic_equality (1), numeric_equality ×2.
- Diagram: none.
- Fixed choices / limits: **the model is only a·x + b/x**, with a ∈ [2, 6] and the optimal x = m ∈ [2, 6], b = a·m². **It is always a minimum**, never a maximum. **The model is always given**: the word-problem setup and "show that Q = …" step is skipped, so there is no area, volume, cost or other context. Other models (volume cubics, surface area, distance-squared) never occur. The answer is always an integer (min = 2am). Scope predicate: True.
- Used in: not in a paper.

### motion_calculus  (file: content/problems/motion_calculus.py, template: template_motion_calculus)
- Gives: displacement s(t) = αt³ + βt² + γt + δ, in metres after t seconds.
- Asks: the velocity function, and the maximum velocity where the acceleration is 0. Three graded steps, 3/3: v(t) is 1 mark, t* is 1 mark, v(t*) is 1 mark.
- Answer kind: an expression in t, and two integers; verifier kind(s): symbolic_equality (1), numeric_equality ×2.
- Diagram: none.
- Fixed choices / limits: **it goes displacement → velocity, using s″ only to locate t\***. The acceleration value is never asked. It is never "when is the body at rest", never total distance, never speed. α ∈ {−1, −2} (**always a maximum**), t* ∈ {1..4} (an integer), γ, δ ∈ [−5, 8]. The wording is "maximum velocity", not "maximum speed". Scope predicate: True.
- Used in: not in a paper.

### concavity_inflection  (file: content/problems/concavity_inflection.py, template: template_concavity_inflection)
- Gives: a cubic f(x) = ax³ + bx² + cx + d as an equation.
- Asks: the point of inflection and the concavity. Only the inflection x-value is graded (1 mark), plus the concavity to the right of it (1 mark): 2/2. The inflection y-value appears in the memo only.
- Answer kind: an integer, and a categorical tag (concave_up / concave_down); verifier kind(s): numeric_equality (1), exact_equality (1).
- Diagram: none.
- Fixed choices / limits: a ∈ {±1, ±2}, the inflection x ∈ [−3, 3] is an integer, b = −3a·x_infl, c, d ∈ [−6, 6]. The concavity is always reported for x > x_infl, and it is concave up iff a > 0. It is never "concavity at a given point" (that appears only inside cubic_shared_analysis), never given as an interval answer, and never from a graph of f′ or f″. There is no scope predicate.
- Used in: not in a paper.

## Probability & counting

### counting_all  (file: content/problems/counting_arrangements.py, template: template_counting_all)
- Gives: n different objects (a single-letter tag each, e.g. books/learners/cars/trophies/friends) to be arranged in a row/on a shelf/bench.
- Asks: (a) number of arrangements 1/1.
- Answer kind: integer (n!); verifier kind(s): numeric_equality.
- Diagram: none.
- Fixed choices / limits: n ∈ [5, 8]. Objects are ALWAYS distinct: there are never repeated letters, so no n!/(a!b!) division, and never "arrange the letters of a word". No restriction of any kind (no starts-with, ends-with, or fixed-position condition). A single row only (never circular). No selections (nCr), and no PIN/code counting with repetition allowed. The 5 context nouns are cosmetic.
- Used in: not in a paper.

### counting_together  (file: content/problems/counting_arrangements.py, template: template_counting_together)
- Gives: n different tagged objects in a row, plus a named block of k of them that must stay together.
- Asks: (a) number of arrangements with the block kept together 1/1.
- Answer kind: integer (k!·(n−k+1)!); verifier kind(s): numeric_equality.
- Diagram: none.
- Fixed choices / limits: n ∈ [5, 8] and block size k ∈ {2, 3}, both random. Objects are always distinct (no repeated letters). Together is the only restriction: never starts/ends-with, never "boys and girls alternate", never two separate blocks. The block may be in any internal order (always ×k!); it is never held in a fixed order.
- Used in: not in a paper.

### counting_not_together  (file: content/problems/counting_arrangements.py, template: template_counting_not_together)
- Gives: n different tagged objects in a row, plus a named PAIR that must never be adjacent.
- Asks: (a) number of arrangements with the pair never adjacent 1/1.
- Answer kind: integer (n! − 2·(n−1)!); verifier kind(s): numeric_equality.
- Diagram: none.
- Fixed choices / limits: n ∈ [5, 8]. Always exactly 2 objects kept apart (never 3+). The memo uses the complement method. Objects are always distinct (no repeated letters). No starts-with, ends-with, or other positional restriction.
- Used in: not in a paper.

### independent_intersection  (file: content/problems/independent_events.py, template: template_independent_intersection)
- Gives: A and B stated to be independent, with P(A) and P(B) shown as fractions.
- Asks: (a) P(A∩B) 1/1.
- Answer kind: fraction (a terminating decimal is also accepted); verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: P(A) and P(B) are each drawn from the 11-value terminating pool {1/4, 1/2, 3/4, 1/5, 2/5, 3/5, 4/5, 1/10, 3/10, 7/10, 9/10} (P(A) may equal P(B)). Given values are always fractions, never decimals or percentages. No Venn diagram or contingency/two-way table. Complements (P(A′)) are never involved.
- Used in: not in a paper.

### independent_union  (file: content/problems/independent_events.py, template: template_independent_union)
- Gives: A and B stated to be independent, with P(A) and P(B) shown as fractions.
- Asks: (a) P(A∪B) = P(A)+P(B)−P(A)P(B) 1/1.
- Answer kind: fraction (terminating decimal accepted); verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: uses the same 11-value terminating pool as independent_intersection. Always forward (find the union). Never the reverse (given the union and one probability, find the other). No "P(neither)" or complement. No table or Venn.
- Used in: not in a paper.

### independent_decide  (file: content/problems/independent_events.py, template: template_independent_decide)
- Gives: P(A), P(B) and P(A∩B), all shown as fractions.
- Asks: (a) P(A)·P(B) 1/1; (b) verdict, independent or not 1/1 (2 marks total).
- Answer kind: fraction + categorical token ("independent"/"not_independent"); verifier kind(s): numeric_equality (product), exact_equality (verdict).
- Diagram: none.
- Fixed choices / limits: the verdict is about 50/50. When the events are dependent, P(A∩B) is a multiple of 1/20, at most min(P(A), P(B)), keeps the union ≤ 1, and is not equal to the product. P(A∩B) is always given directly: never recovered from P(A∪B), a Venn diagram, or counts. NO contingency/two-way table and no counts-based independence test anywhere in the family (repo-wide grep: none). Mutual exclusivity is never the thing to decide.
- Used in: not in a paper.

### prob_venn_intersection  (file: content/problems/probability_venn.py, template: template_prob_venn_intersection)
- Gives: P(A), P(B) and P(A∪B) as fractions, for 2 events.
- Asks: (a) P(A∩B) by inclusion–exclusion 1/1.
- Answer kind: fraction (a decimal on the 0.05 grid is accepted); verifier kind(s): symbolic_equality.
- Diagram: none. No Venn is drawn, and the student is never asked to draw one.
- Fixed choices / limits: always 2 sets, never 3. P(A) and P(B) are multiples of 1/20 in [0.10, 0.60]. The answer P(A∩B) is a multiple of 1/20, strictly between 0 and min(P(A), P(B)), so it is never 0: the events are never mutually exclusive. The union is ≤ 1. The unknown is always the intersection (never P(A), P(B), P(A′) or P(only A)). No "neither" region. Scope predicate: True (rejects an impossible Venn).
- Used in: not in a paper.

### prob_count_intersection  (file: content/problems/probability_venn.py, template: template_prob_count_intersection)
- Gives: counts n(A), n(B), n(neither) and the group total ("people doing activity A/B").
- Asks: (a) n(A∩B), how many do both 1/1.
- Answer kind: integer count; verifier kind(s): symbolic_equality.
- Diagram: none (no Venn drawn or asked to draw).
- Fixed choices / limits: always 2 sets, never 3. Total ∈ {50, 100, 150, 200}. n(A∩B) ∈ [3, total/5]. n(A) and n(B) ∈ [n(A∩B)+3, 2·total/3]. n(neither) ≥ 5. Only the count is asked: never a probability, never an algebraic unknown x in a region, never "only A". Scope predicate: True.
- Used in: not in a paper.

### tree_total_probability  (file: content/problems/tree_probability.py, template: template_tree_total_probability)
- Gives: a two-stage experiment described by P(first branch)=p and the conditional success probabilities q1 and q2 (as fractions), in 3 cosmetic settings (bag/route/machine).
- Asks: (a) P(success) = p·q1 + (1−p)·q2 1/1.
- Answer kind: fraction (terminating decimal accepted); verifier kind(s): symbolic_equality.
- Diagram: none. No tree is rendered, and the student is never asked to draw one.
- Fixed choices / limits: always 2 branches at each of 2 stages. p, q1 and q2 come from the 9-value terminating pool {1/4, 1/2, 3/4, 1/5, 2/5, 3/5, 4/5, 3/10, 7/10}. Conditional probabilities are given directly (never derived from counts). Always forward total probability: never a reverse/Bayes P(first | success), never a 3-stage tree.
- Used in: not in a paper.

### tree_draw_both  (file: content/problems/tree_probability.py, template: template_tree_draw_both)
- Gives: a bag with r of one colour and s of another (sweets/marbles/chocolates/pens/beads). Two are drawn at random.
- Asks: (a) P(both are the named colour) 1/1.
- Answer kind: fraction (often non-terminating, e.g. 1/21); verifier kind(s): symbolic_equality.
- Diagram: none (no tree).
- Fixed choices / limits: ALWAYS without replacement, never with replacement. Always exactly 2 draws and exactly 2 colours. r, s ∈ [2, 5], so N = r+s ∈ [4, 10]; the docstring says N ≤ 9, but the code allows 10. The target colour is chosen at random. Never "at least one" or 3+ draws.
- Used in: not in a paper.

### tree_draw_one_each  (file: content/problems/tree_probability.py, template: template_tree_draw_one_each)
- Gives: the same bag set-up as tree_draw_both (r of colour A, s of colour B; two drawn at random).
- Asks: (a) P(one of each colour) = 2rs/(N(N−1)) 1/1.
- Answer kind: fraction; verifier kind(s): symbolic_equality.
- Diagram: none (no tree).
- Fixed choices / limits: always without replacement, 2 draws, 2 colours. r, s ∈ [2, 5] (N ∈ [4, 10]). No with-replacement mode, and no "second is X given first is Y" conditional.
- Used in: not in a paper.

### prob_mutually_exclusive  (file: content/problems/prob_mutually_exclusive.py, template: template_prob_mutually_exclusive)
- Gives: A and B stated to be mutually exclusive, with P(A) and P(A or B) shown as two-decimal numbers (comma decimal, e.g. 0,33).
- Asks: (a) P(B) 2/2 (a single answer, fully engine-graded).
- Answer kind: two-decimal probability (a fraction is also accepted); verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: P(A) ∈ [0.20, 0.55] and P(B) ∈ [0.15, 0.40], both in hundredths. The unknown is always P(B). Never "decide whether mutually exclusive", never P(A and B), never a complement.
- Used in: 2025 M/J P1 10.1 (2m, auto_marks=None, i.e. all 2 marks engine-graded).

### game_expected_payout  (file: content/problems/game_expected_payout.py, template: template_game_expected_payout)
- Gives: a game where you roll a fair 6-sided die and draw a card from 52 (16 picture cards); a win needs an odd roll AND a picture card. Also N players each paying a price, and an owner's target profit %.
- Asks: (a) the maximum payout per winner (a single instruction), graded at 2 checkpoints: P(win) 1 and max payout 1 (2 marks). The paper slot gives 6 marks: auto 2, the rest manual method (revenue, payout pool, expected winners).
- Answer kind: fraction (2/13) + rand amount to 2 dp; verifier kind(s): symbolic_equality ×2.
- Diagram: none.
- Fixed choices / limits: the game itself is HARD-CODED, so P(win) = 1/2·4/13 = 2/13 every draw. The die, the odd condition, the deck size and the 16-picture-card count never vary. Only the money varies: players ∈ {130, 156, …, 260} (13 × an even number from 10 to 20), price ∈ {R5, R10, R15, R20}, profit ∈ {50, 60, 70, 80}%. There is no general expected-value table and no other win condition (or/not). Seeds 1 and 2 dumped identical cards.
- Used in: 2025 M/J P1 10.2 (6m, auto_marks=2).

### digit_count_exactly_one  (file: content/problems/digit_count_exactly_one.py, template: template_digit_count_exactly_one)  — COMPOUND shared stem
- Gives: the three-digit numbers from k00+1 up to 999, shown as a set.
- Asks: (11.1) how many have EXACTLY one digit equal to t 1/4; (11.2) P(a number in the range does NOT satisfy 11.1) 1/3. Total auto 2 / 7.
- Answer kind: integer count; fraction (the memo also shows ≈ 2 dp); verifier kind(s): numeric_equality (11.1), symbolic_equality (11.2).
- Diagram: none.
- Fixed choices / limits: k ∈ {1..8} and t ∈ {0..9} are drawn independently, so t may or may not be a possible hundreds digit (t = 0 occurs). The range ALWAYS starts at k00+1 and ALWAYS ends at 999: never an arbitrary start/end, never 4-digit numbers. The condition is always "exactly one digit = t": never "at least one", never all-digits-different, never even/odd or divisibility. The probability part is always the complement.
- Used in: 2025 M/J P1 11 (7m, auto_marks=None; the compound sub-parts sum to auto 2, 5 manual).

## Statistics

### grouped_mean_solve  (file: content/problems/grouped_mean_solve.py, template: template_grouped_mean_solve)
- Gives: a 5-class grouped frequency table with one frequency shown as k, plus the stated estimated mean (a whole number).
- Asks: determine k. 1/1 mark. The corpus anchor (2023 Nov P2 2.4) is 4 method marks; here only the final value is scored.
- Answer kind: positive integer; verifier kind: numeric_equality (no tolerance → exact).
- Diagram: none (table only)
- Fixed choices / limits:
  - **Classes are hard-coded** as 10<x≤20, 20<x≤30, …, 50<x≤60 (width 10, midpoints 15–55). This is the **a<x≤b** convention, unlike stats_grouped's a≤x<b.
  - Mean ∈ 28..45 (integer). Known frequencies ∈ 3..20; k ∈ 1..40. The unknown class is random (any of the 5).
  - Only the unknown-frequency inverse is asked. **No ogive, no modal class, no estimated-mean forward computation.**
  - scope_predicate True: it re-derives k and demands a whole number in 1..40.
- Used in: not in a paper

### mean_stddev  (file: content/problems/mean_stddev.py, template: template_mean_stddev)
- Gives: a raw ungrouped data list of n values, displayed sorted.
- Asks: (a) mean 1/1; (b) standard deviation 1/1; (c) the number of values within one σ of the mean 1/1. Flat card, 3 marks total.
- Answer kind: decimals (mean and σ, memo at 2 dp) and an integer count; verifier kind: numeric_equality (mean ±0.05, σ ±0.05, count exact).
- Diagram: none
- Fixed choices / limits:
  - **Population σ (÷n)**, and the instruction says "(population)" explicitly. A sample SD (÷(n−1)) is rejected by the ±0.05 band.
  - n ∈ {8, 9, 10, 11, 12}; integer values 10..90 (duplicates allowed). The within-1σ interval is closed.
  - No context story, no outlier or variance question, no "effect of adding k to every value".
- Used in: not in a paper

### premium_increase_analysis  (file: content/problems/premium_increase_analysis.py, template: template_premium_increase_analysis)
- Gives: a shared stem with 15 distinct monthly insurance premiums (integer rands, 120..1250), displayed sorted in rows of 5.
- Asks:
  - (1) mean 1/2
  - (2) write down the SD 1/1
  - (3) the count within one σ 1/2
  - (4) premiums below R500 rise by p% and those at or above R500 by k%; the new mean is given (to the cent); solve k. 1/4
- Answer kind: decimals (x̄, σ), an integer count, an integer percentage k; verifier kind: numeric_equality ×4 (x̄ ±0.05, σ ±0.05, count exact, k ±0.5).
- Diagram: none
- Fixed choices / limits:
  - **n = 15 fixed.** **Population σ** (memo formula ÷n; the stem does not say "population").
  - **Threshold fixed at R500.** p ∈ {10, 12, 15, 18, 20}; k ∈ {15, 18, 20, 21, 24, 25, 28, 30}. Both groups have ≥ 4 values.
  - The context (insurance premiums) is fixed.
  - No box-whisker, quartile or ogive part.
  - **Manual marks:** the sum-then-divide line in (1), the σ-interval bounds in (3), and the weighted-mean set-up in (4).
- Used in: 2025 M/J P2 1 (compound slot: 9m, auto 4 = 1+1+1+1, manual 5)

### stats_one_var  (file: content/problems/statistics_one_var.py, template: template_stats_one_var)
- Gives: an ordered raw dataset of n integer values.
- Asks: mode 1/1, median 1/1, Q1 1/1, Q3 1/1, range 1/1, percentage of data above Q3 1/1. Flat card, 6 marks total.
- Answer kind: integers or halves (exact rationals) and a percentage; verifier kind: symbolic_equality ×5 (mode, median, Q1, Q3, range) + numeric_equality (% above Q3, ±0.5).
- Diagram: none
- Fixed choices / limits:
  - n ∈ {20, 25, 30}; values 10..90.
  - **Exclusive-median quartile convention** (the SA method: the median is left out of both halves for odd n).
  - A unique mode is enforced by resampling.
  - Q1, median and Q3 are asked but **not as a named "five-number summary"**: min and max are not asked separately (range only).
  - **No box-and-whisker drawing, no IQR, no outlier test, no skewness comment, no ogive.** No mean or SD here.
  - No context story.
- Used in: not in a paper

### regression_line  (file: content/problems/regression_line.py, template: template_regression_line)
- Gives: a shared stem with n (x, y) pairs: number of items in an online order vs minutes to pack. The table is split into blocks of at most 5 columns.
- Asks:
  - (1) draw a scatter plot "on the grid provided" 0/3 (manual)
  - (2) least-squares line ŷ = A + Bx 2/3
  - (3) correlation coefficient r 1/1
  - (4) predict ŷ at a given x 1/2
  - (5) explain why the y-intercept makes no sense in context 0/1 (manual)
- Answer kind: decimals (A, B and the prediction to 2 dp in the memo; r to 4 dp); verifier kind: numeric_equality ×4 (B ±0.05, A ±0.5, r ±0.05, prediction ±1.0).
- Diagram: none. **No grid is actually rendered**, though part (1) refers to one.
- Fixed choices / limits:
  - **Least-squares y-on-x via calculator STAT mode** (the memo says so).
  - **Positive association only**: slope 2..5, intercept 10..40, noise ±6. n ∈ {7, 8, 9, 10}; x values are distinct integers 1..20.
  - **The prediction x is always interpolation** (an integer inside [min x, max x] and not a data x); there is no extrapolation or reliability question.
  - **Context is fixed** (items vs minutes), so the intercept reason in (5) is always the same.
  - No outlier identification, no "describe the correlation" categorical part, no exponential or quadratic fit.
  - **Manual marks:** the scatter plot (3), 1 method mark in (2), 1 method mark in (4), and the reason (1).
- Used in: 2025 M/J P2 2 (compound slot: 10m, auto 4 = 2+1+1, manual 6)

## Analytic geometry

### analytic_geometry_srt  (file: content/problems/analytic_geometry_srt.py, template: template_analytic_geometry_srt)  — COMPOUND shared stem
- Gives: ΔSRT with R on the x-axis and T on the y-axis, the line RT as kx − y + t = 0, and S = (m; s_y) to the left of R. A later part adds the ratio q(RT)² = p(SR)².
- Asks: (3.1) coordinates of R 2/2; (3.2) length RT in surd form 2/3; (3.3) m from the ratio (reject a root using "S left of R") 2/4; (3.4) equation of VR ⊥ ST, y = mx + c 2/5 (gradient 1 + intercept 1); (3.5) show that V = (given coordinates) 2/2 (Vx 1 + Vy 1); (3.6) area of RVTR′, R′ the reflection of R in x = 0, 2/5. Total auto 12 / 21.
- Answer kind: integer, surd, rational gradient/intercept, rational coordinates, rational area; verifier kind(s): symbolic_equality ×8.
- Diagram: YES, a rendered schematic Cartesian figure (triangle SRT + VR, labelled by letter only). The generator docstring and the paper.py slot comment both say "no diagram"; those are stale.
- Fixed choices / limits: all vertex coordinates are integers, but V is rational (denominators ≤ 6). k ∈ {1, 2, 3, 4}, so RT ALWAYS has a positive integer gradient. R = (−|r|; 0) with |r| ∈ [2, 12], so R is always on the NEGATIVE x-axis. T = (0; k|r|) is always on the positive y-axis. s_y ∈ {1, 2, 3}. m is an integer in [−|r|−16, −|r|−1] (always left of R). Ratio coefficients: p ≠ q, both ≤ 20. V always lies strictly inside segment ST. The reflection is always in the y-axis. The area is always of that specific quadrilateral (shoelace memo). Distance and area are present; there is no midpoint, inclination or collinearity part. Note: 3.5 prints V's value but is still auto-graded 2 (contrast circle_tangent_chain 4.4, auto 0).
- Used in: 2025 M/J P2 3 (21m, auto_marks=None; the compound sub-parts sum to auto 12, 9 manual).

### circle_tangent_chain  (file: content/problems/circle_tangent_chain.py, template: template_circle_tangent_chain)  — COMPOUND shared stem
- Gives: a circle (x − a)² + y² = R² with centre M(a; 0), a point E on it (coordinates given), and the tangent EC at E, which cuts the x-axis at D. MT is produced to meet the tangent at C(cx; p).
- Asks: (4.1) size of CÊM 1/1 (always 90°); (4.2) tangent EC as y = mx + c 2/4 (gradient 1 + c 1); (4.3) length DM 2/3; (4.4) show that p = given value 0/1; (4.5) S such that SEMC is a parallelogram, x_S < 0, 2/3 (Sx 1 + Sy 1); (4.6) radius increased by Δ, is S inside or outside? 2/3 (MS surd 1 + region tag 1); (4.7) size of ÊTM 2/5. Total auto 11 / 20.
- Answer kind: angle (integer), rational gradient/intercept, rational length, integer coordinates, surd, categorical inside/outside, angle in degrees (2 dp); verifier kind(s): numeric_equality (4.1; 4.7 with tolerance 0.5°), symbolic_equality (4.2/4.3/4.5/MS), exact_equality (region).
- Diagram: YES, a rendered schematic figure (circle, tangent EC, the line MC, points M/E/D/C/T labelled by letter only; S not drawn).
- Fixed choices / limits: the centre is ALWAYS on the x-axis at (a; 0) with a ∈ [−3, 7] (the origin only when a = 0). It is never a general (a; b). The circle is always given in centre-radius form, never general form. The radius is an integer: E − M is a sign/order permutation of (3,4), (5,12), (6,8) or (9,12), so R ∈ {5, 13, 10, 15}. E and C are lattice points, p is an integer, and C lies outside the circle. The tangent is ONLY at a point on the circle, never from an external point. Only the x_S < 0 parallelogram branch is used. Δ ∈ [3, 8]. The code allows both inside and outside (anything within 3 of the boundary is rejected); all 3 samples came out outside. ÊTM is spread evenly over tan EM̂C = k/g values.
- Used in: 2025 M/J P2 4 (20m, auto_marks=None; the compound sub-parts sum to auto 11, 9 manual).

### analytic_geometry_triangle  (file: content/problems/analytic_geometry_triangle.py, template: template_analytic_geometry_triangle)
- Gives: triangle ABC with the three vertex coordinates shown.
- Asks (all in one instruction, not sub-parts): midpoint of BC 2/2 (x 1 + y 1); gradient of AC 1/1; length BC 1/1; area of the triangle 1/1 (5 marks).
- Answer kind: rational (half-integer midpoint), rational gradient, surd length, rational area; verifier kind(s): symbolic_equality ×5.
- Diagram: none.
- Fixed choices / limits: integer (lattice) coordinates in [−8, 8]. The triangle is non-collinear and AC is not vertical. The segments asked are FIXED: always midpoint of BC, gradient of AC, length of BC. The area memo uses the shoelace formula (never ½·base·height via a perpendicular). There is no collinearity test, inclination, or "find the unknown coordinate" part.
- Used in: not in a paper.

### angle_between_lines  (file: content/problems/angle_between_lines.py, template: template_angle_between_lines)
- Gives: line AB and line CD, each given only by two points.
- Asks: (a) inclination θ₁ of AB 1/1; (b) inclination θ₂ of CD 1/1; (c) acute angle between the lines 1/1.
- Answer kind: angles in degrees (2 dp); verifier kind(s): numeric_equality (tolerance 0.05).
- Diagram: none.
- Fixed choices / limits: integer (lattice) points in [−8, 8]. Neither line is vertical, and the lines are never parallel. A horizontal line (θ = 0) and a perpendicular pair (90°) are allowed. The lines are never given as equations. Always the acute angle, folded into (0°, 90°]. The intersection point is never asked. The four points are drawn independently (not vertices of a shared triangle).
- Used in: not in a paper.

### line_equation  (file: content/problems/line_equation.py, template: template_line_equation)
- Gives: a line L through two shown points, and a point P.
- Asks: (a) gradient of the required line 1/1; (b) its equation y = mx + c 2/2 (3 marks).
- Answer kind: rational gradient + linear expression; verifier kind(s): symbolic_equality ×2.
- Diagram: none.
- Fixed choices / limits: integer (lattice) coordinates in [−8, 8]. L is never vertical or horizontal. The relation is chosen at random, parallel or perpendicular 50/50 (a flag). L is never given as an equation, and never the plain "line through two points". The answer is always in y = mx + c form (never a vertical answer). Scope predicate: True.
- Used in: not in a paper.

### circle_equation  (file: content/problems/circle_equation.py, template: template_circle_equation)
- Gives: a circle in general form x² + y² + Dx + Ey + F = 0.
- Asks: (a) centre x 1/1; (b) centre y 1/1; (c) radius 1/1 (by completing the square).
- Answer kind: integer centre coordinates; radius as a surd or integer (a decimal is accepted); verifier kind(s): numeric_equality ×2, symbolic_equality.
- Diagram: none.
- Fixed choices / limits: a GENERAL centre (h, k) with integer coordinates in [−6, 6] (the origin is possible but rare). r² is an integer in [2, 40]. The x² and y² coefficients are always 1 (never 2x² + 2y² …). Only the forward direction exists: never "write the equation given the centre and radius", never a point-on-circle check. Scope predicate: True.
- Used in: not in a paper.

### circle_tangent  (file: content/problems/circle_tangent.py, template: template_circle_tangent)
- Gives: a centre C(h, k) and a point P on the circle (the circle's equation is not shown).
- Asks: (a) tangent gradient 1/1; (b) tangent equation y = mx + c 2/2 (3 marks).
- Answer kind: rational gradient + linear expression; verifier kind(s): symbolic_equality ×2.
- Diagram: none.
- Fixed choices / limits: a general integer centre in [−6, 6]². P = C + (dx, dy) with dx, dy ∈ ±1..±6 (both non-zero), so the radius is never horizontal or vertical. All coordinates are integer (lattice). The tangent is ONLY at a given point on the circle: never from an external point, never "a tangent parallel to a given line", never the circle given by its equation. Scope predicate: True.
- Used in: not in a paper.

### inclination_angle  (file: content/problems/inclination_angle.py, template: template_inclination_angle)
- Gives: two points A and B.
- Asks: (a) gradient of AB 1/1; (b) angle of inclination θ, 0° ≤ θ < 180°, rounded to 2 dp 1/1.
- Answer kind: rational gradient; angle in degrees (2 dp); verifier kind(s): symbolic_equality, numeric_equality (tolerance 0.05).
- Diagram: none.
- Fixed choices / limits: integer (lattice) points in [−8, 8]. The line is never vertical or horizontal. A negative gradient needs the obtuse 180° + tan⁻¹(m) adjustment (this happens about half the time). Only the forward direction exists: never "given θ, find the gradient or a coordinate", never the line given as an equation.
- Used in: not in a paper.

### perpendicular_foot  (file: content/problems/perpendicular_foot.py, template: template_perpendicular_foot)
- Gives: a line L: Ax + By + C = 0 and a point P off it.
- Asks: (a) foot x 1/1; (b) foot y 1/1.
- Answer kind: integer coordinates; verifier kind(s): numeric_equality ×2.
- Diagram: none.
- Fixed choices / limits: the foot F is an integer (lattice) point in [−6, 6]². A and B are non-zero reduced integers from [−5, 5], with B > 0 (L is always oblique). P = F + t(A, B) with t ∈ ±1..±3. The perpendicular distance |PF| is never asked, and neither is the reflection of P. Scope predicate: True.
- Used in: not in a paper.

### circumcentre  (file: content/problems/circumcentre.py, template: template_circumcentre)
- Gives: three points A, B, C.
- Asks: (a) x-coordinate of the point P equidistant from A, B and C 1/1; (b) its y-coordinate 1/1.
- Answer kind: integer coordinates; verifier kind(s): numeric_equality ×2.
- Diagram: none.
- Fixed choices / limits: the centre is an integer (lattice) point in [−6, 6]². r² ∈ {25, 50, 65, 85, 125, 130, 169}, and the vertices are lattice points on that circle. The radius and the circle equation are never asked. Only three points are ever given (never "equidistant from two points and on a line"). Scope predicate: True.
- Used in: not in a paper.

## Trigonometry

### trig_graph_amplitude  (file: content/problems/trig_graph_properties.py, template: template_trig_graph_amplitude)
- Gives: a drawn graph of f(x) = a·sin(nx) and g(x) = b·cos(nx); the equations are shown only in letter form (a, b unknown).
- Asks: (a) a 1/1; (b) b 1/1 (flat card, 2 marks).
- Answer kind: two positive integers; verifier kind(s): symbolic_equality ×2.
- Diagram: rendered trig graph of both curves on x ∈ [−360°/n; 360°/n].
- Fixed choices / limits: f is always sin and g is always cos (never tan). a, b ∈ {1..5}, drawn independently (they may be equal) and always positive (no reflection). n ∈ {1, 2} is shared by both curves, giving period 360° or 180°. No vertical shift q and no phase shift. Asks only the amplitudes: never the period, n, q or the range.
- Used in: not in a paper.

### trig_graph_range  (file: content/problems/trig_graph_properties.py, template: template_trig_graph_range)
- Gives: f(x) = a·fn(nx + θ°) + q as an equation, plus its graph.
- Asks: range of f: (a) minimum 1/1; (b) maximum 1/1 (the endpoints are graded separately).
- Answer kind: two integers (the endpoints of the closed interval [q−a; q+a]); verifier kind(s): symbolic_equality ×2 (not set_solution).
- Diagram: rendered graph of f over one period [0°; 360°/n], with the range drawn as a shaded horizontal band that has its own y-ticks, so the figure shows the answer.
- Fixed choices / limits: fn ∈ {sin, cos}, never tan. a ∈ {1..5} and always > 0. n ∈ {1, 2}. q ∈ {−3..3}. A phase shift IS present: θ ∈ {0, 45, 90, …, 315}°, always written as "+θ°" inside the bracket. No restricted domain. The answer never depends on fn, n or θ.
- Used in: not in a paper.

### trig_graph_decreasing  (file: content/problems/trig_graph_properties.py, template: template_trig_graph_decreasing)
- Gives: f(x) = a·fn(nx) + q and its graph over a stated domain.
- Asks: the interval on which f is strictly decreasing: (a) lower endpoint 1/1; (b) upper endpoint 1/1.
- Answer kind: two integer-degree endpoints of a single open interval; verifier kind(s): symbolic_equality ×2.
- Diagram: rendered graph with the decreasing interval shaded as a vertical strip, so the figure shows the answer.
- Fixed choices / limits: fn ∈ {sin, cos}. a ∈ {1..5} and always > 0 (never reflected, so the interval never flips). n ∈ {1, 2}. q ∈ {−3..3}. No phase shift. The domain is fixed by fn: for cos it is [−180°/n; 180°/n] with answer (0°; 180°/n); for sin it is [0°; 360°/n] with answer (90°/n; 270°/n). Only four answer pairs are possible. Always exactly one interval: never a union, never "increasing".
- Used in: not in a paper.

### trig_graph_solve  (file: content/problems/trig_graph_properties.py, template: template_trig_graph_solve)
- Gives: a·sin(nx) − b·cos(nx) = k with x ∈ [0°; 360°/n], plus a graph.
- Asks: (a) first solution x₁ 1/1; (b) second solution x₂ 1/1.
- Answer kind: decimal degrees (the memo shows 1 dp), tolerance ±0.5°; verifier kind(s): numeric_equality ×2.
- Diagram: rendered graph of the SEPARATE curves a·sin(nx) and b·cos(nx) on [0°; 360°/n], plus the horizontal line y = k. The difference curve is not drawn.
- Fixed choices / limits: the form is always "sin minus cos". a, b ∈ {1, 2, 3} and always > 0. n ∈ {1, 2}. k is an integer from 1 to ⌊R⌋ with k < R = √(a²+b²); the scope predicate rejects k ≥ R, so there are always exactly two solutions. The interval is always exactly one period [0°; 360°/n]; a general solution is never asked. The memo method is R-form R·sin(nx − φ), which is not an NSC CAPS technique, so exam matches are unlikely.
- Used in: not in a paper.

### rform_match_coefficients  (file: content/problems/rform_skills.py, template: template_rform_match_coefficients)
- Gives: the expression a·sin x − b·cos x and the identity sin(A−B) = sinA cosB − cosA sinB.
- Asks: fill in R cos φ = ? 1/1 and R sin φ = ? 1/1.
- Answer kind: two positive integers (just a and b); verifier kind(s): symbolic_equality ×2.
- Diagram: none.
- Fixed choices / limits: a, b ∈ {1..4} and always > 0, so φ ∈ (0°; 90°). The target form is always R·sin(x − φ): never R·cos(x ± φ), never "+". The argument is always x (no nx). R-form is outside NSC CAPS.
- Used in: not in a paper.

### rform_find_R  (file: content/problems/rform_skills.py, template: template_rform_find_R)
- Gives: R cos φ = a and R sin φ = b.
- Asks: R, by squaring and adding (the instruction prescribes the method), 1/1.
- Answer kind: surd √(a²+b²), an integer when a, b = 3, 4; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: a, b ∈ {1..4} and always > 0. R-form drill only.
- Used in: not in a paper.

### rform_find_phi  (file: content/problems/rform_skills.py, template: template_rform_find_phi)
- Gives: R cos φ = a and R sin φ = b.
- Asks: φ, by dividing to get tan φ = b/a, 1/1.
- Answer kind: decimal degrees, tolerance ±0.5°; verifier kind(s): numeric_equality.
- Diagram: none.
- Fixed choices / limits: a, b ∈ {1..4} and always > 0, so φ is always first-quadrant (0°; 90°). No quadrant adjustment is ever needed.
- Used in: not in a paper.

### rform_solve  (file: content/problems/rform_skills.py, template: template_rform_solve)
- Gives: √(a²+b²)·sin(x − φ) = k, with R shown as a surd and φ as a decimal to 1 dp.
- Asks: the two solutions for x ∈ [0°; 360°]: x₁ 1/1, x₂ 1/1.
- Answer kind: decimal degrees, tolerance ±0.5°; verifier kind(s): numeric_equality ×2.
- Diagram: none.
- Fixed choices / limits: always sin and always (x − φ), with n = 1. a, b ∈ {1..4}. k is a positive integer with k < R (scope predicate), so there are always two solutions. The interval is fixed at [0°; 360°]; never a general solution.
- Used in: not in a paper.

### trig_cast_ratios  (file: content/problems/trig.py, template: template_trig_cast_ratios)
- Gives: a point P(x; y) on the terminal arm of θ (r not given).
- Asks: (a) sin θ 1/1; (b) cos θ 1/1; (c) tan θ 1/1.
- Answer kind: signed fractions in lowest terms; verifier kind(s): symbolic_equality ×3.
- Diagram: none.
- Fixed choices / limits: coordinates come from the triples {3-4-5, 5-12-13, 8-15-17, 7-24-25}, with the legs swapped 50% of the time. The quadrant is 1–4, uniform (quadrant 1 included), and the point is never on an axis. Only sin, cos and tan; never cosec, sec or cot. Never an unknown coordinate (e.g. P(−5; t)), never "given one ratio" (that is trig_given_ratio), never an expression to evaluate.
- Used in: not in a paper.

### trig_equation  (file: content/problems/trig.py, template: template_trig_equation)
- Gives: trig(nβ) = c, where c is an exact special value.
- Asks: β in a fixed interval, 1 mark.
- Answer kind: integer degrees; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: a lookup of 17 cases. fn ∈ {sin, cos, tan}. n ∈ {2, 3}: a multiplied angle only, never a double-angle identity. nβ ∈ {30°, 45°, 60°, 90°}, with 45° only when n = 3. The RHS is always a positive special value (½, √2/2, √3/2, 1, √3/3, √3); never negative, never a calculator value. The interval is FIXED at [0°; 90°/n], i.e. [0°; 45°] or [0°; 30°], with exactly one first-quadrant solution. NOT a general solution; no quadrant work, compound angles, factorising, quadratic in sin, or reciprocal ratios.
- Used in: 2025 M/J P2 6.2 (7 marks, auto 1, 6 manual). The slot comment says the general-solution method is hand-marked, but the generator never asks for a general solution, so a real 6.2 needs a variant.

### trig_special_angles  (file: content/problems/trig.py, template: template_trig_special_angles)
- Gives: a two-term expression f₁(θ₁) OP f₂(θ₂).
- Asks: evaluate without a calculator, in exact form, 1 mark.
- Answer kind: a nonzero exact value in ℚ[√2, √3]; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: functions are sin, cos, tan, cosec and cot. sec NEVER appears. Angles are only 30°, 45°, 60°, 90°: first quadrant, so no reduction. Zero or undefined values are excluded (cos 90°, tan 90°, cot 90°). Exactly two terms, OP ∈ {+, −, ×, ÷}. No powers (sin²), no variables. The scope predicate rejects √6 results and 0. This is a Gr10-level skill.
- Used in: not in a paper.

### trig_simplify_reduce  (file: content/problems/trig_simplify.py, template: template_trig_simplify_reduce)
- Gives: a quotient of reduction/co-function terms in x: 2–3 factors in the numerator, 1–2 in the denominator.
- Asks: simplify to a single trig ratio without a calculator, 3 marks (flat).
- Answer kind: expression ±sin x, ±cos x, ±tan x or ±1; verifier kind(s): symbolic_equality (strict symbolic, no decimal fallback).
- Diagram: none.
- Fixed choices / limits: factors are sin, cos or tan only. The reduction set is {180°−x, 180°+x, 360°−x, −x, 90°−x, 90°+x}: never 360°+x, 270°±x, x−180°, or numeric angles. tan(90°±x) is excluded because it gives cot, so cot, cosec and sec never appear. Products and quotients only: no sums, no squares, no sin²+cos²=1 step, no special-angle numeric factors, no double or compound angles. An answer of ±1 occurs only when there are 3 or more factors.
- Used in: 2025 M/J P2 5.2 (6 marks, auto 3, 3 manual for the reduction lines).

### trig_simplify_product  (file: content/problems/trig_simplify.py, template: template_trig_simplify_product)
- Gives: a product of 2–3 trig ratios at specific angles.
- Asks: evaluate without a calculator, 2 marks (flat).
- Answer kind: an exact constant in ℚ[√2, √3], never 0 and never ±1; verifier kind(s): symbolic_equality.
- Diagram: none.
- Fixed choices / limits: functions are sin, cos, tan, each drawn independently per factor. Angles come only from {120, 135, 150, 210, 225, 240, 300, 315, 330}°. Never angles above 360° (the docstring's cos 480° is not in the pool), negative angles, quadrantal angles or first-quadrant angles. Products only: no sums, quotients or powers.
- Used in: 2025 M/J P2 5.3 (4 marks, auto 2, 2 manual).

### trig_given_ratio  (file: content/problems/trig_given_ratio.py, template: template_trig_given_ratio)
- Gives: cos θ = ±adj/hyp together with a strict quadrant interval, e.g. 180° < θ < 270°.
- Asks: (1) sin²θ without a calculator 1/3; (2) one reduction-formula ratio 1/2; (3) one compound-angle value 1/4.
- Answer kind: (1) fraction; (2) signed fraction; (3) exact surd expression; verifier kind(s): symbolic_equality ×3 (a calculator decimal is also accepted).
- Diagram: none.
- Fixed choices / limits: the given ratio is ALWAYS cos θ, never sin or tan, and never a parameter or surd form. The quadrant is always 2, 3 or 4 (never 1). Coordinates come from 8 triples (3-4-5, 5-12-13, 8-15-17, 7-24-25, 20-21-29, 12-35-37, 9-40-41, 11-60-61), with the legs swapped 50% of the time. Part (1) is always sin²θ, never sin θ or an expression. Part (2) is one of six: tan(360°−θ), sin(180°+θ), cos(180°−θ), sin(360°−θ), tan(180°−θ), cos(−θ). Part (3) is sin(θ±A) or cos(θ±A) with A ∈ {30, 45, 60, 120, 135, 150}°. Compound angle: yes. Double angle (sin 2θ, cos 2θ): never.
- Used in: 2025 M/J P2 5.1 (9 marks; auto 3 = 1+1+1, 6 manual).

### trig_graph_analysis  (file: content/problems/trig_graph_analysis.py, template: template_trig_graph_analysis)
- Gives: f(x) = a·cos x + q and g(x) = sin(bx) on x ∈ [−180°; 180°], both drawn.
- Asks: (1) range of f 1/1; (2) period of g 1/1; (3) where f is increasing 1/1; (4.1) where g(x)·f′(x) < 0 2/2; (4.2) where f(x) ≤ 0 3/3; (5) the equation of h, which is g shifted s° right, in simplest form 2/2.
- Answer kind: parts (1), (3), (4.1) and (4.2) are intervals or unions of intervals (set_solution); part (2) is an integer in degrees (numeric_equality); part (5) is ±sin(bx) or ±cos(bx) (symbolic_equality).
- Diagram: rendered graph of both curves on [−180°; 180°]. The paper.py slot comment says "No diagram", which is stale.
- Fixed choices / limits: f is always a cosine, with no phase shift and period 360°. (|a|, q) ∈ {(2,±1), (4,±2), (2,0), (3,0), (4,0)}, so the f = 0 boundary is at 60°, 90° or 120°. a can be negative only when b ≠ 1. g is always sin with amplitude 1, b ∈ {1, 2, 3}, and no phase or vertical shift. The domain is fixed at [−180°; 180°]. The shift is always rightward by a multiple of 90°/b (b=1: 90/180/270; b=2: 45/90/135; b=3: 30/60/90). No tan graph. No intersection points, turning-point coordinates, or f ≥ g parts. Part (4.1) uses a derivative. Memo quirk: the range memo puts degree signs on the y-values.
- Used in: 2025 M/J P2 7 (10 marks, auto 10).

### trig_3d_tower  (file: content/problems/trig_3d_tower.py, template: template_trig_3d_tower)
- Gives: a horizontal triangle AFB with AB = d m, the base angles FÂB = α and FB̂A = β, and the angle of elevation θ of T from A. FT is a vertical tower.
- Asks: (1) AF 3/3; (2) show that TF = AF·tan θ 0/2; (3) height TF 3/3.
- Answer kind: decimal lengths in metres (2 dp), tolerance ±0.5; verifier kind(s): numeric_equality ×2. Part (2) is manual.
- Diagram: rendered 3D wireframe (elevated axonometric). Points are lettered and the given angles labelled.
- Fixed choices / limits: ALWAYS a vertical tower on a horizontal plane. Always the sine rule in the ground triangle (two angles and the side AB between them given; the third angle is 180°−α−β), then tan of the elevation angle from A. NEVER the cosine rule, the area rule, an angle of depression, or a general-symbol "show that" (e.g. with x or k). Letters are fixed as A, B, F, T. α, β ∈ [35°, 70°], integers, α ≠ β, α+β ≤ 145°. θ ∈ [25°, 60°]. d ∈ [20, 70] m, an integer. BF is computed but never asked.
- Used in: 2025 M/J P2 8 (8 marks; auto 6, 2 manual for 8.2).

## Euclidean geometry

### circle_geometry_angle_chase  (file: content/problems/circle_geometry_angle_chase.py, template: template_circle_geometry_angle_chase)
- Gives: a circle with centre O through four points (roles A, B, C, D); the inscribed angle AĈB = c. The figure labels x = AD̂B and y = AÔB.
- Asks: (1) x with a reason 2/2; (2) y with a reason 2/2.
- Answer kind: integer degrees; verifier kind(s): value_and_reason ×2 (1 mark value + 1 mark reason each). The reason is graded against a closed set that includes distractors (cyclic quad, semicircle, tan-chord).
- Diagram: faithful (to-scale) circle figure with centre O, chords from C and from D to A and B, and radii OA and OB. The given angle, x and y are marked. Rotation, scale and reflection are random.
- Fixed choices / limits: theorems used are only "∠s in the same segment" and "∠ at centre = 2 × ∠ at circumference". The given is ALWAYS the inscribed angle, never the central angle. c ∈ [24°, 50°], so y = 2c ∈ [48°, 100°] (never reflex). C and D are both on the major arc. The answer is only ever an angle, never a length or ratio, and never an algebraic angle expression. Letter runs come from 6 options (ABCD, PQRS, KLMN, DEFG, RSTU, EFGH), and O is always the centre. No proof part (see static pools).
- Used in: 2025 M/J P2 9 (4 marks, auto 4).

### tangent_chord_angle_chase  (file: content/problems/tangent_chord_angle_chase.py, template: template_tangent_chord_angle_chase)
- Gives: points A, B, C on a circle with centre O; a tangent at A, with a labelled end M; the tangent-chord angle MÂB = t. The figure labels x = AĈB and y = AÔB.
- Asks: (1) x with a reason 2/2; (2) y with a reason 2/2.
- Answer kind: integer degrees; verifier kind(s): value_and_reason ×2 (1 value + 1 reason each). The closed set includes distractors (same segment, cyclic quad, semicircle).
- Diagram: faithful circle figure with the tangent line through A, chords, and radii OA and OB. The given angle, x and y are marked. The pose is random.
- Fixed choices / limits: theorems used are only the tan-chord theorem and "∠ at centre = 2 × ∠ at circumference". The given is always the tangent-chord angle. t ∈ [26°, 48°], so y = 2t ∈ [52°, 96°]. There is one tangent, at a point on the circle: never two tangents from an external point, never "tangent ⊥ radius", never equal tangents. C is always on the major (alternate) arc. The answer is only ever an angle. Letter runs come from 5 options; O is always the centre.
- Used in: 2025 M/J P2 10 (4 marks, auto 4).

### cyclic_quad_opposite_angles  (file: content/problems/cyclic_quad_opposite_angles.py, template: template_cyclic_quad_opposite_angles)
- Gives: A, B, C, D in order on a circle, with BC produced to E and the interior angle DÂB = a. The figure labels x = BĈD and y = DĈE.
- Asks: (1) x with a reason 2/2; (2) y with a reason 2/2.
- Answer kind: integer degrees; verifier kind(s): value_and_reason ×2 (1 value + 1 reason each). The closed set includes distractors (same segment, centre, tan-chord).
- Diagram: faithful circle and cyclic quadrilateral with the extension CE. The centre is not drawn. The given angle, x and y are marked. The pose is random.
- Fixed choices / limits: theorems used are only "opp ∠s of a cyclic quad are supplementary" and "ext ∠ of a cyclic quad = interior opposite ∠". The given is always the interior angle at A, and both asks are always at C. a ∈ [55°, 80°] (always acute), so x = 180°−a ∈ [100°, 125°] and y = a. The answer is only ever an angle. Letter runs come from 5 options.
- Used in: 2025 M/J P2 11 (4 marks, auto 4).

### (static pools — not generators)
- Source: worksheets/paper.py StaticPool slots. Fixed wording, one variant drawn per seed, entirely hand-marked (auto 0), no numbers varied.
- P2 6.1 (6 marks): 5 trig identity proofs, using sin, cos and tan only (one with 1/cos²x). No double or compound angles, no "for which values is it undefined" part.
- P2 9.3 (10 marks): 4 bookwork circle-theorem proofs, each with a figure: ∠ at centre = 2 × ∠ at circumference; opposite ∠s of a cyclic quad; perpendicular from the centre bisects a chord; two tangents from an external point are equal.
- P2 10.3 (8 marks): 4 bookwork proofs: tan-chord; exterior ∠ of a cyclic quad; ∠s in the same segment; ∠ in a semicircle.
- P2 11.3 (10 marks): 2 bookwork similarity proofs: equiangular triangles have proportional sides; a line parallel to one side divides the other two sides in proportion. No riders or numeric ratio/length questions exist anywhere in the repo.

## Foundational/Gr10

### arith_seq_next_terms  (file: content/problems/arithmetic_sequence.py, template: template_arith_next_terms)
- Gives: the first 3, 4 or 5 terms of a labelled arithmetic (linear) sequence.
- Asks: (a) the next term 1/1; (b) the term after that 1/1.
- Answer kind: two integers; verifier kind(s): symbolic_equality ×2.
- Diagram: none.
- Fixed choices / limits: a ∈ [−20,20], d ∈ ±1..10 (d can be negative, never 0). The number of terms shown is drawn from 3–5, always starting at T1. Integer terms only, no sigma. This is a Gr10 linear-pattern drill and is not an NSC Gr12-level item.
- Used in: not in a paper.

### monic_factorise  (file: content/problems/monic_factorise.py, template: template_monic_factorise)
- Gives: x² + bx + c = 0 (expanded trinomial).
- Asks: "Factorise completely, then solve for x" → the factored form 1/1. The roots appear only in the memo and are not graded.
- Answer kind: expression (x − r1)(x − r2); verifier kind(s): symbolic_equality (1). It accepts any equivalent form, including the expanded one.
- Diagram: none.
- Fixed choices / limits: leading coefficient ALWAYS 1 (monic only). r1, r2 are drawn independently from [−8, 8], so a repeated root (perfect-square trinomial) can occur. b ≠ 0 (never a difference of squares) and c ≠ 0 (never a common-factor x(x − r)). Always integer roots; never non-monic, never a common factor first. This is the only generator that presents an unfactored trinomial to solve, which a Gr12 1.1.1 "factorise and solve" item would need, but it grades the factorisation, not the roots. The template has full/short memo modes. Scope predicate re-derives the roots within ±8.
- Used in: not in a paper.

### factorise_constraints  (file: content/problems/factorise_skills.py, template: template_factorise_constraints)
- Gives: x² + bx + c = 0 plus the identity (x − m)(x − n) = x² − (m+n)x + mn.
- Asks: write down mn 1/1 and m + n 1/1.
- Answer kind: integers; verifier kind(s): symbolic_equality ×2.
- Diagram: none.
- Fixed choices / limits: monic only. The sign case is drawn uniformly from both positive ([1, 8]), both negative ([−8, −1]) or opposite signs; roots are distinct and nonzero. b = 0 can occur in the opposite-sign case. Atomic drill: one sub-skill of monic factorising.
- Used in: not in a paper.

### factorise_sign_case  (file: content/problems/factorise_skills.py, template: template_factorise_sign_case)
- Gives: numeric values of mn and m + n.
- Asks: MCQ, the signs of m and n: (A) both positive, (B) both negative, (C) opposite signs → 1/1.
- Answer kind: categorical (MCQ); verifier kind(s): mcq (1).
- Diagram: none.
- Fixed choices / limits: the three options are fixed. Same root draw as factorise_constraints (distinct nonzero integers within ±8, sign case uniform).
- Used in: not in a paper.

### factorise_enumerate  (file: content/problems/factorise_skills.py, template: template_factorise_enumerate)
- Gives: mn, m + n and the sign case, stated.
- Asks: "Find m and n" → both values 2/2 (partial credit).
- Answer kind: integers (set); verifier kind(s): set_equality (2).
- Diagram: none.
- Fixed choices / limits: same root draw as the other factorise drills (distinct nonzero integers within ±8). The memo lists the factor-pair table.
- Used in: not in a paper.

### zero_product_atomic  (file: content/problems/zero_product_rule.py, template: template_zero_product_atomic)
- Gives: x ± A = 0, or (x ± A ± B) = 0, where A and B are "opaque" expressions.
- Asks: "State the root" → 1/1.
- Answer kind: symbolic expression (e.g. −A − B); verifier kind(s): symbolic_equality (1).
- Diagram: none.
- Fixed choices / limits: A and B come from a fixed pool: made-up functions zig/grep/blorp/quux(n), surds like √5 and 2√3, trig-named sin30°/cos45° etc. (never evaluated), and letters p, q, m, n, k, α, β, λ. 50/50 single-term vs two-term form; four sign patterns for the two-term form. Structural sign-flip drill with no arithmetic.
- Used in: not in a paper.

### zero_product_standard  (file: content/problems/zero_product_rule.py, template: template_zero_product_standard)
- Gives: (x − M)(x − N) = 0 with M, N opaque expressions from the same pool as zero_product_atomic.
- Asks: "State all roots (do not evaluate)" → 2/2 (partial credit).
- Answer kind: symbolic expressions (set); verifier kind(s): set_equality (2).
- Diagram: none.
- Fixed choices / limits: always the "x − expr" form, so no sign flip is ever needed. M and N are distinct pool entries. Monic, two linear factors only.
- Used in: not in a paper.

### zero_product_extension  (file: content/problems/zero_product_rule.py, template: template_zero_product_extension)
- Gives: (x + p + qi) = 0, where i is treated as an opaque symbol.
- Asks: "State the root" → 1/1.
- Answer kind: expression −p − qi; verifier kind(s): symbolic_equality (1).
- Diagram: none.
- Fixed choices / limits: p ∈ [−5, 5] \ {0}; q ∈ [1, 5], so the i-term is always "+qi". Enrichment drill; no complex-number knowledge is expected.
- Used in: not in a paper.

### linear_add_pos  (file: content/problems/linear_equation.py, template: template_linear_add_pos)
- Gives: x + a = b.
- Asks: "Solve for x" → 1/1.
- Answer kind: integer; verifier kind(s): symbolic_equality (1).
- Diagram: none.
- Fixed choices / limits: a ∈ [1, 15], always positive (never x − a). x ∈ [−10, 10], 0 allowed. One-step only. Scope predicate checks the a band and |x| ≤ 10.
- Used in: not in a paper.

### linear_expand  (file: content/problems/linear_equations.py, template: template_linear_expand)
- Gives: a − b(cx − d) = −(x − e).
- Asks: "Solve for x" → 1/1.
- Answer kind: integer; verifier kind(s): symbolic_equality (1).
- Diagram: none.
- Fixed choices / limits: the shape is fixed; the RHS is always −(x − e). b ∈ {2, 3, 4}; c ∈ {2, 3}; d, e ∈ [1, 8]; x ∈ [−5, 5] \ {0}; a is back-computed with 0 < |a| ≤ 15. No fractions in the equation. Scope predicate re-solves the equation.
- Used in: not in a paper.

### linear_literal  (file: content/problems/linear_equations.py, template: template_linear_literal)
- Gives: ax − bq = cx.
- Asks: "Solve for x in terms of q" → 1/1.
- Answer kind: expression (b/(a − c))·q, reduced; verifier kind(s): symbolic_equality (1).
- Diagram: none.
- Fixed choices / limits: the literal is always q and the shape is fixed. a ∈ [3, 8]; c ∈ [1, a − 2], so a − c ≥ 2; b ∈ [2, 8]; all positive. Never changes the subject of a formula, and never has a literal in the denominator. Scope predicate checks the bands.
- Used in: not in a paper.

### linear_rational  (file: content/problems/linear_equations.py, template: template_linear_rational)
- Gives: Ax/(x − p) + Bx/(x − q) = ((A+B)x² + C)/((x − p)(x − q)), with the RHS denominator shown factored.
- Asks: "Solve for x (state any restrictions)" → x 1/1. The restrictions appear in the memo but are NOT graded.
- Answer kind: integer; verifier kind(s): symbolic_equality (1).
- Diagram: none.
- Fixed choices / limits: A, B ∈ {1, 2}; p ∈ [1, 5] and q ∈ [1, 7] with p ≠ q, so the excluded values are always positive. x ∈ [−8, 8] \ {0, p, q}. The x² terms always cancel, leaving a linear equation. Never gives an extraneous root to reject, and never reduces to a quadratic. Scope predicate re-solves the equation.
- Used in: not in a paper.

### linear_double_inequality  (file: content/problems/linear_equations.py, template: template_linear_double_inequality)
- Gives: p < ax + b < q.
- Asks: "Solve for x" → lower bound 1/1 + upper bound 1/1.
- Answer kind: two integer bounds (not graded as an interval); verifier kind(s): symbolic_equality ×2.
- Diagram: none.
- Fixed choices / limits: always strict < on both sides (never ≤) and always a compound (double) inequality. a ∈ {±2, ±3}, so a negative a (flipping the inequality) is possible. b ∈ [−4, 4]. Lower solution bound in [−4, 2], interval width in [2, 5]. Scope predicate re-solves the inequality.
- Used in: not in a paper.

### simultaneous_2x2  (file: content/problems/linear_equations.py, template: template_simultaneous_2x2)
- Gives: ax + by = c and dx + ey = f.
- Asks: "Solve the system for x and y" → x 1/1 + y 1/1.
- Answer kind: integers; verifier kind(s): symbolic_equality ×2.
- Diagram: none.
- Fixed choices / limits: both equations are linear and in standard form. a, b, d, e ∈ [−4, 4] \ {0}, never singular. x, y ∈ [−5, 5], not both 0. Never linear + quadratic (that is nonlinear_simultaneous). Scope predicate applies Cramer's rule.
- Used in: not in a paper.

### finance_simple_interest  (file: content/problems/finance.py, template: template_simple_interest)
- Gives: a principal P at r% p.a. simple interest for t years.
- Asks: the accumulated amount. 1/1 mark.
- Answer kind: money (always whole rand, exact); verifier kind: numeric_equality (±0.01 abs only).
- Diagram: none
- Fixed choices / limits:
  - **Simple interest only, annual.** The file itself calls it "Gr10 filler".
  - P ∈ {500, 1000, 1500, 2000, 2500, 3000, 5000}; r ∈ 5..12 (integer %); t ∈ 2..5 years.
  - **The unknown is A only.** Never P, r or t. No sinking fund or balance.
- Used in: not in a paper

### stats_grouped  (file: content/problems/statistics_grouped.py, template: template_stats_grouped)
- Gives: a grouped frequency table with 4–5 equal-width classes labelled a ≤ x < b, and a total count.
- Asks: least-frequent class 1/1, the class containing the p-th percentile 1/1, the pie-chart angle of the modal class 1/1, and "draw the histogram" (self-graded) 0/1. Flat card, 4 marks total. Pie angle and histogram are Gr8–10 data handling.
- Answer kind: class-label strings, integer degrees; verifier kind: exact_equality ×2 (case-insensitive label string), numeric_equality (angle ±1°), self_graded (histogram).
- Diagram: none (the student draws the histogram; no grid is rendered)
- Fixed choices / limits:
  - Lower bound ∈ {0, 10, 20, 30}; width ∈ {10, 20}; total ∈ {80, 100, 120}; p ∈ {40, 50, 60, 70}.
  - The modal and least-frequent classes are both unique. The percentile class is never the first class.
  - The percentile is read as a class only (first cumulative frequency ≥ p% of the total). **No ogive drawing or reading, no cumulative-frequency column shown, no estimated mean, no interpolation.**
  - **Manual:** the histogram (self-graded).
- Used in: not in a paper

### line_from_graph  (file: content/problems/line_from_graph.py, template: template_line_from_graph)
- Gives: a sketch of a straight line with two lattice points labelled by their coordinates; the target form y = mx + c.
- Asks: the equation of the line, 3/3 (gradient, substitute a point to find c, state the equation).
- Answer kind: a linear expression with integer coefficients; verifier kind(s): symbolic_equality (3).
- Diagram: rendered line with the two marked points. The y-axis carries a tick label at c.
- Fixed choices / limits: m ∈ {±1, ±2, ±3} (**integer gradient only**, never horizontal or vertical). c ∈ {±1..±4} (never through the origin). The two points have distinct x ∈ {±1, ±2, ±3}, never on the y-axis. It is never from an intercept pair, never parallel/perpendicular to a given line, never an inverse. This Gr9–10 skill appears in Gr12 only as a sub-step (for example g in exponential_inverse). There is no scope predicate.
- Used in: not in a paper (corpus anchor points at 2025 M/J P1 4.1).

### parallelogram_cointerior  (file: content/problems/parallelogram_angles.py, template: template_parallelogram_cointerior)
- Gives: a parallelogram (4 letters) with the angle at the first vertex given, e.g. Q̂ = 34°.
- Asks: the adjacent angle at the second vertex, giving a reason, 2 marks (1 value + 1 reason).
- Answer kind: integer degrees (180° − given); verifier kind(s): value_and_reason. The closed reason set is {opp ∠s of parm, co-interior ∠s, alternate ∠s}.
- Diagram: parallelogram with parallel-arrow chevrons, the given angle labelled and the sought angle marked x. Rotation, scale and reflection are random.
- Fixed choices / limits: the given is in [28°, 78°] ∪ [102°, 148°]. Always one step, adjacent angle only. The reason is graded. Letter runs come from 8 options (ABCD, PQRS, KLMN, DEFG, WXYZ, QRST, EFGH, TUVW). The answer is only ever an angle. Gr10-level.
- Used in: not in a paper.

### parallelogram_opposite  (file: content/problems/parallelogram_angles.py, template: template_parallelogram_opposite)
- Gives: a parallelogram with the angle at the first vertex given.
- Asks: the opposite angle (third vertex), giving a reason, 2 marks (1 value + 1 reason).
- Answer kind: integer degrees (equal to the given); verifier kind(s): value_and_reason, same closed 3-reason set.
- Diagram: same parallelogram figure as parallelogram_cointerior, with the sought angle marked x.
- Fixed choices / limits: the given is in [28°, 78°] ∪ [102°, 148°]. Always one step, opposite angle only. The reason is graded. Letter runs come from 8 options. Gr10-level.
- Used in: not in a paper.

### parallelogram_alternate  (file: content/problems/parallelogram_angles.py, template: template_parallelogram_alternate)
- Gives: a parallelogram with a diagonal from the first vertex to the third, and the angle between the diagonal and the side at the third vertex (e.g. DĈA).
- Asks: the alternate angle at the first vertex (e.g. BÂC), giving a reason, 2 marks (1 value + 1 reason).
- Answer kind: integer degrees (equal to the given); verifier kind(s): value_and_reason, same closed 3-reason set.
- Diagram: parallelogram with chevrons and the diagonal drawn, to scale (the drawn interior angle at the first vertex is an obtuse 100°–126°). The pose is random.
- Fixed choices / limits: the given is in [22°, 60°]. Always a single Z-angle step across the one diagonal. The reason is graded. Letter runs come from 8 options. Gr10-level.
- Used in: not in a paper.

### triangle_angle_sum  (file: content/problems/triangle_angles.py, template: template_triangle_angle_sum)
- Gives: △ABC with Â and B̂ given.
- Asks: Ĉ, 1 mark. The instruction says "giving a reason", but the reason is NOT graded.
- Answer kind: integer degrees (180° − Â − B̂, landing in [20°, 100°]); verifier kind(s): symbolic_equality.
- Diagram: to-scale triangle with the given angles labelled and the sought angle marked x. The pose is random.
- Fixed choices / limits: Â, B̂ ∈ [40°, 80°]. Letters are always A, B, C. One step only. Gr8-level.
- Used in: not in a paper.

### triangle_isosceles  (file: content/problems/triangle_angles.py, template: template_triangle_isosceles)
- Gives: △ABC with AB = AC (tick marks) and the base angle B̂.
- Asks: the apex angle Â, 1 mark. The reasons are not graded.
- Answer kind: integer degrees (180° − 2B̂, landing in [32°, 100°]); verifier kind(s): symbolic_equality.
- Diagram: to-scale triangle with equal-side ticks, the given base angle labelled and the apex marked x. The pose is random.
- Fixed choices / limits: B̂ ∈ [40°, 74°]. Always base angle to apex, never apex to base angle. Letters are always A, B, C. Gr8-level.
- Used in: not in a paper.

### triangle_exterior  (file: content/problems/triangle_angles.py, template: template_triangle_exterior)
- Gives: △ABC with AB produced to P, and the remote interior angles Â and Ĉ.
- Asks: the exterior angle CB̂P, 1 mark. The reason is not graded.
- Answer kind: integer degrees (Â + Ĉ); verifier kind(s): symbolic_equality.
- Diagram: to-scale triangle with the extension BP, the given angles labelled and the exterior angle marked x. The pose is random.
- Fixed choices / limits: Â, Ĉ ∈ [35°, 70°]. Always two interiors to the exterior; never "exterior plus one interior gives the other interior". Letters are always A, B, C, P. Gr8-level.
- Used in: not in a paper.
