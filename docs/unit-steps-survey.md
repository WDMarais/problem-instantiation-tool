# Unit steps: a survey of the generators (2026-09-27)

Branch `unit-steps`. Read-only survey; no code changed.

## Why

The cold 2023 build measured axes A–D at 10 marks against ~53 predicted
(`generalisation-checkpoint.md`). Each 2024 fix was built to the 2024 shape, and what
filled 2023 were stand-ins and flat cards. The hunch: the generators are cut to NSC
question shapes where they should be cut to steps that stand on their own, so a new
paper that combines familiar steps differently finds nothing to reuse.

## What the library looks like

156 registered generators in 101 modules. 65 grade more than one step; 80 are used by no
paper slot yet (they serve worksheets).

**No generator uses another's steps.** Across 101 modules there is one import from one
generator to another (`geometric_sequence._shrinking_term`). Every generator works out
its own gradients, turning points and asymptotes.

The failure has two faces.

### 1. Compounds fuse the object and its steps

A compound (`analytic_geometry_acd`, `_srt`, `hyperbola_properties`,
`cubic_shared_analysis`, `circle_tangent_chain`, …) spreads each step over three places:

| where | what it holds | why it can't travel |
|---|---|---|
| generator `_instance` | the answer, worked from the *construction's* parameters (`m_DC = Rational(v, u)`, `DC² = g²(u² + v²)`) | the formula is in terms of this construction's hidden u, v, g, not of two points |
| template `_acd_grad_dc(v: _AcdValues)` | the instruction and memo lines | written against a per-paper dataclass (`v.m_dc`, `v.d_x`) |
| paper slot | marks, auto, part picks | fine as is |

So "the gradient of the line through two named points" exists in the library several
times over (ACD's DC, SRT's ST, `line_equation`, `inclination_angle`,
`angle_between_lines`, …) and never once in a form a new figure could call.

`compose_parts` / `PartSpec` / `PartText` (`worksheets/templates/_compound.py`) is
already the right *shape* for the composing side. What's missing is parts that aren't
bound to one paper's values.

### 2. Flat families draw their own object per step

`arithmetic_sequence` has seven generators (find a term, find n, nth-term formula,
next terms, …), and each `_gen` draws a fresh sequence. The same holds for the
geometric, quadratic, annuity, depreciation and trig-graph-property families. The steps
exist as separate items, but two of them can't be asked of *one* sequence. That's
exactly the NSC shape (2.1.1, 2.1.2, 2.1.3 off one stem), and it's why 2023 filled
those as flat cards.

### Both have the same fix

Separate **the object** (a figure, a function, a sequence, a dataset: drawn by a
construction) from **the step** (object → answer, memo lines, verifier step). A
compound becomes a construction plus a list of steps. A flat item is a construction
plus one step.

Constructions stay paper-shaped, legitimately: "lattice triangle, right angle at L,
integer circumcentre" is what makes the numbers nice. Steps must not be.

## The clusters

Each row is an object type. For each: the steps it would carry, the generators that
already compute those steps separately, and what 2023 needed from it that the library
couldn't give.

| object | steps | computed today in | 2023 needs |
|---|---|---|---|
| **points & lines** (named lattice points) | distance, gradient, midpoint, inclination, angle between lines, line through a point (given / ∥ / ⊥), solve a coordinate on a line, area, circumcentre, foot of perpendicular | analytic_geometry_acd, _srt, _triangle, line_equation, inclination_angle, angle_between_lines, circumcentre, perpendicular_foot, line_from_graph | **P2 Q3, 20** (right triangle: every step on the left, 8 of them) |
| **circle** (centre, r, points on / off it) | equation, centre and radius from the general form, tangent at a point, inside/outside, two circles: distance between centres, touch/intersect | circle_equation, circle_from_graph, circle_tangent, circle_tangent_chain | **P2 Q4, 20** (two circles) |
| **function** (hyperbola, parabola, exponential, line) | intercepts, asymptotes, axis of symmetry, turning point, domain/range, inverse, value at x, *two functions*: intersection, where f ≥ g, vertical gap | hyperbola_properties/_from_graph/_from_features, parabola_properties/_from_graph/_from_turning_point, exponential_inverse/_from_graph, line_from_graph | **P1 Q4, 14; P1 Q5, 18** (parabola + y = d/x on one stem) |
| **polynomial** (cubic) | derivative, stationary points, nature, inflection, concavity interval, increasing/decreasing, tangent at x | cubic_shared_analysis, cubic_stationary_points, concavity_inflection, tangent_line, derivative_* | P1 8.3, 8.4 (8); 8.1 is a stand-in today |
| **sequence** (arithmetic, geometric, quadratic) | term, n for a value, nth-term formula, next terms, sum, sum to infinity, convergence | arithmetic_sequence, geometric_sequence, quadratic_sequence, series | shared stems in P1 Q2/Q3 (today flat cards) |
| **trig graph** (a, n, θ, q) | amplitude, period, range, decreasing interval, shift, solve f = g | trig_graph_properties (4 flat), trig_graph_analysis (compound): the same steps twice | P2 Q6 (6.2 held out as hollow) |
| **dataset** | mean, sd, regression line, r, predict, outliers | stats_one_var, stats_grouped, mean_stddev, regression_line, grouped_mean_solve, premium_increase_analysis | P2 Q1, Q2 sub-parts |

Finance, probability, Euclidean geometry and the Q1 algebra items are mostly single
steps already, and the papers ask them as separate items. They're low priority. Finance
does chain on one scenario (6.2.1 → 6.2.2), so it may join later.

## What a step is

A sketch, to argue with, not a spec:

```python
@dataclass(frozen=True)
class Step:
    key: str                              # "gradient"
    instruction: Callable[[Labels], str]  # "Calculate the gradient of $SN$."
    answer: Callable[[Obj], Any]          # exact, from the object, not the construction
    memo: Callable[[Obj, Labels], list[str]]
    grading: dict                         # verifier kind + marks, part-tagged when composed
```

A compound is then `construction` + `((Step, labels, marks), …)`. The generator stores
the object plus each step's answer under its part key; the template renders each part
through the same `compose_parts` it uses today.

## Hard parts, named now

1. **The method can depend on the figure.** 2023 3.7 finds the circumcentre as the
   midpoint of the hypotenuse *because* L̂ = 90°. A general step can't know that. Either
   the step takes the fact from the object ("right angle at L"), or the compound picks
   the method. That's the same question as `display=`, one level up.
2. **Preconditions must be loud.** An inclination of a vertical line, or a gradient
   between coincident points, raises a named error. Constructions carry the guarantees;
   steps check them.
3. **Niceness belongs to the construction.** A step computes exactly whatever it's
   given. Whether the answer is an integer or a surd is the construction's contract, and
   the F1 scope predicates stay where they are.
4. **Memo text differs today.** ACD prints `m_{DC} = \frac{d_y - 0}{d_x - (c)}`;
   `line_equation` prints its own form. Moving ACD onto a shared step while keeping its
   snapshot (`tests/test_compound_characterization.py`) byte-for-byte means the step
   reproduces ACD's text. Unifying the text is a separate, deliberate change with its
   own snapshot diff.
5. **Seeds must keep their numbers.** A migrated generator keeps its draw order.

## Proposed order

1. **Pilot, points & lines.** Extract gradient, distance, midpoint, inclination,
   angle between lines and line through a point as steps, with no behaviour change:
   ACD and SRT move onto them under the snapshot. Then build 2023 P2 Q3 as a
   construction plus a step list. The measure: new lines in the construction against
   reused steps, and 2023 P2's marks.
2. If the pilot holds: **polynomial** (2023 P1 Q8) and **function**, which is the
   two-functions-on-one-stem case (P1 Q4/Q5).
3. **Sequence** shared draw, then **circle** (P2 Q4), **trig graph** and **dataset**.

Re-measure 2023 after each. A step that nobody reuses by the second cluster is a sign
the cut is wrong.

## Appendix: which slots use what

Paper slots per generator, from `PAPERS` + `DRAFT_PAPERS`, are regenerable with the
survey script (kept out of the repo).
