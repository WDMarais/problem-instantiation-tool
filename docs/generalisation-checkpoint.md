# Generalisation checkpoint — after 2024 (2026-09-25)

Three sittings were transcribed and triaged on 2026-09-13; 2025 M/J was already built. The
plan agreed after that triage was: **build 2024 as a second weld, read what it forces,
generalise only those axes, then build 2023 as a *test* of the generalisation rather than a
third weld.** 2024 is now built. This is the read.

## Where the four papers stand

| paper | marks reached | engine-graded | how |
|---|---|---|---|
| 2025 M/J P1 | 150 / 150 | 100 | built for it, generators wired to its shapes |
| 2025 M/J P2 | 150 / 150 | 69 | as above (its proof block is hand-marked static) |
| 2024 Nov P1 | 66 / 150 | 54 | stand-ins only, no new generators (e9dd298) |
| 2024 Nov P2 | 63 / 150 | 29 | as-is + minor + Q3 compound, then stand-ins (9b9d5cc) |

A **stand-in** is an existing generator asking the source slot's skill about its own object.
Each one's cost is written next to its slot in `worksheets/paper.py`; those comments are the
specification this document ranks.

What blocks the 171 unreached marks of the 2024 pair:

| blocker | P1 (84) | P2 (87) |
|---|---|---|
| new archetype (incl. renderer) | 42 | 39 |
| composition only | 30 | 24 |
| resistant (riders, draw-thes) | 8 | 24 |
| mark arithmetic | 2 | — |

The 2026-09-13 README called composable compounds "the engine-level lever" and read as
P2-heavy. That does not survive the build: P1 is the more composition-shaped paper, and
P2's distinguishing block is resistance, which no generator reaches.

## The axes 2024 forced

Marks are what each axis unlocks in the papers we can see. 2024 is measured — a slot either
filled or it didn't. **2023 is predicted** from its triage tables, so treat it as ±.

| # | axis | size | 2024 | 2023 (pred.) | why now |
|---|---|---|---|---|---|
| A | print the un-rearranged form | S per generator | 13 | 8 | the only axis that makes an existing draft **honest**, not just bigger |
| C | part keys + sub-part pricing | S | 8 | ~14 | the skill is already there and cannot be asked for |
| B | kind-of-number lifts | S code, **needs a decision** | 21 | 17 | blocks whole questions, cheap once decided |
| D | solve-for-the-parameters (reverse direction) | M | 23 | ~14 | the one architectural theme 2024 hit in both papers |
| F | double / compound-angle algebra | M | 9 | ~15 | best marks-per-unit in the new-archetype bucket |
| E | new shared-stem compounds | L each | ~40 | ~60 | the biggest number and the slowest; 2023 should test whether A–D shrink it |
| G | renderers: cubic plot, tan curve, ogive | L each | 17 | ~34 | gated on drawing, not on maths |

### A — print the un-rearranged form

The source prints an equation the student must first rearrange: terms on both sides
(quadratic formula), the radical not isolated (surd equation), the middle term as
`−k^(x+j)` so the exponent law is its own step. Our generators always print theirs tidied.
Today each of those slots fills as a stand-in with the extra mark declared hand-marked.

**That declaration is the Q1.1.1 defect again.** A hand-marked mark is honest only if the
work is on the page, and by their own slot comments three of them are not: 2024 P1 1.1.2
hand-marks the rearranging, 1.1.4 the exponent split, 1.1.5 the isolation — all of them
steps our card performs before printing. The axis is a display branch per generator, no new
maths and no new kind of number, and it converts those marks from paid-for-nothing to
asked-and-graded.

### C — part keys and sub-part pricing

A slot may not grade more than it prints. `trig_cast_ratios` grades sin, cos **and** tan for
3 where the source asks one ratio for 2; `stats_one_var` grades six statistics for 6 where
the source asks the median for 1; `arith_series_sum` grades 3 where 2024 P1 2.1.1 is worth
2. In every case the maths is exactly right and the card cannot be cut down, because it
names no parts. The lift is part tags on the verifier steps plus sub-parts on the template —
the same shape as the work already done for the compounds (a9289f5).

### B — kind-of-number lifts (**your call**)

Per the no-presentation-accidents rule these are decisions, not code changes. The four 2024
asks, with what each unlocks:

- **fractional common ratio** (geometric r = ½ for radii, ¼ for areas) — 2024 P1 Q3, 10 marks;
  answers become fractions or decimals.
- **rational roots in a simultaneous system** (x = 7/2) with the line in `ax + by = c` and a
  second-degree partner carrying y² and xy — 2024 P1 1.2, 5 marks.
- **general rational power** (x^(7/3) where we use √x) — 2024 P1 8.1.2, 4 marks.
- **ratio-form givens in finance** ("the value halves in n years" → 12,5%) — 2024 P1 7.2, 2 marks.

2023 adds a fractional leading coefficient (parabola a = −½, 9 marks), a reciprocal-sum
system with a fractional root (5) and a cube-root term (3).

All four agreed 2026-09-25. Progress:

- **fractional common ratio — done** (`5f3f98b`). Reciprocal ratios only (½, ⅓, ¼), with the
  first term built as u·qⁿ⁻¹⁻ᵗ so an answer carries at most two powers of q below the line.
- **rational roots in a simultaneous system — done.** A second generator,
  `nonlinear_simultaneous_conic`, rather than a mode on the first: with xy and y² in the
  partner the system is no longer "equate the right-hand sides", so the memo and the scope
  oracle are different chains. Half the draws are asked for a fractional solution (free
  draws give one about a third of the time), denominators ≤ 4. It needed `set_equality` to
  grade a set by the number rather than its spelling first — 3.5 and 7/2 hashed apart — which
  landed on its own, pinned against the old grader.
- **general rational power — done.** `derivative_rules_rational_power`: the source's two
  terms, a quotient and a root of a power printed as a radical (p/q over halves, thirds and
  quarters, never ½), so both need the rewrite. The memo's rewrite and derivative lines are
  built term by term, because sympy prints x⁻² back as a quotient — which would hide the very
  line the hand mark pays for.
- **ratio-form finance givens — done.** `finance_depreciation_rate_ratio`: the fraction
  kept (or, half the time, the fraction lost) over n years, no rands. The rate menu turned
  out to hold 12,5 already; what it could not do is serve this form, because it exists to
  keep P·r·n/100 a whole rand. Drawing the fraction and the years directly gives 23 distinct
  rates where the menu gave 9.

Axis B's four 2024 lifts are closed. The 2024 P1 draft's totals do not move — each of the
four slots was already counted as a stand-in — but 1.2, 3, 7.2 and 8.1.2 now ask the
source's own question.

**C, as built (2026-09-26).** The diagnosis above was two problems, not one.
`arith_series_sum` grades a *single* answer for 3, so there is no part to cut. What it
needed was a price: a slot may now set a single answer's auto marks below the card's
total (never to 0, never upwards; several answers stay a part pick). That fills 2024 P1
2.1.1 (68 of 150) and is what 2023 P1 2.1.2 needs too. Part picks on the flat cards
(`trig_cast_ratios`, `stats_one_var`) are **deferred until a consumer exists**: P2 5.1.1
would print a second θ beside the 5.1 stem's (a composition job), P2 2.1/2.2 read an
ogive (raw data would be a stand-in on the given), and 2023 names neither card.

### D — solve for the parameters

Our function generators run forwards: given the equation, read the properties off it. The
papers routinely run backwards — given an excluded domain value, an axis of symmetry and a
y-intercept, find p, q and a; given a point and a length, find the vertex; given the
exterior angle, find the interior. 2024 hit this in both papers (P1 Q5 hyperbola, 8; P2 Q4
circle show-thats, 7; P2 Q9 cyclic quad, 6; P2 8.1 the tower's reverse leg, 2) and it is the
only axis of the four that is a change in what a generator *is* rather than what it prints.

It is also the axis most likely to pay off beyond the corpus: a stem that fixes an object
and derives its equation supports both directions from one instance.

**D, first consumer (2026-09-27).** `hyperbola_from_features` fills 2024 P1 5.1–5.4 (73 of
150). It is a *new* generator, not a reversed mode of `hyperbola_properties`: the
generator still draws a, p, q first and prints the facts they imply, so "backwards" is a
matter of what the stem prints and what the parts ask, and the F1 predicate is the piece
that runs backwards for real (it re-solves p, q, a from the printed facts). The q-sign
mirror from docs/hyperbola-q-sign-enhancement.md lives here, not in the forwards compound,
which still draws a > 0, q > 0. P2's circle show-thats and cyclic quad remain.

### 2023, measured (2026-09-27)

Step 4 of the proposed order, done: both 2023 papers built with nothing added for them.

| paper | filled | auto | triage "as-is" |
|---|---|---|---|
| 2023 Nov P1 | 68 | 56 | 22 |
| 2023 Nov P2 | 53 | 31 | 3 |

What A–D reached, against the predictions in the table above:

| axis | predicted | measured | where |
|---|---|---|---|
| A | 8 | 4 (+4 held out) | P1 1.1.2; P1 1.1.4 needed `quadratic_inequality` to print unrearranged (added after, see below) |
| C | ~14 | 3 | P1 2.1.2, 3.1.1 |
| B | 17 | 3 | P1 7.2.2 (the rational power); 1.2's fraction arrives only as a stand-in |
| D | ~14 | 0 | 2023's hyperbola is y = d/x beside a parabola, not the 2024 shape |

**The axes did not generalise as predicted.** The predictions came from triage rows that
*named* the same axis, but each 2024 fix was built to the 2024 shape: the D generator
solves the 2024 hyperbola's facts, and the B lifts widened the 2024 cards. The rest of
2023's fill came from the same two levers 2024 used, stand-ins and flat cards for
shared stems, which need no axis work at all.

What 2023 would reward next is E, the new compounds: P1 Q4 (exponential on a
restricted domain, 14), P1 Q5 (parabola with y = d/x, 18), P2 Q3 (right triangle, 20, 11
of it now flat stand-ins) and P2 Q4 (two circles, 20). The cheapest honest win was
`display="unrearranged"` on `quadratic_inequality` (P1 1.1.4, +4). It is now done, which
puts P1 at 72, auto 59, and A at the predicted 8.

### E, F, G — deferred on purpose

New compounds are the largest bucket and the slowest, and the point of testing A–D on 2023
first is to find out how much of E they dissolve. The double-angle family (F) is one
archetype serving 2024 P2 5.1.2, 5.2 and 6.3.1 and 2023 P2 5.4 — worth doing early among the
new archetypes, but it is new maths, not a generalisation. The renderers (G) are gated on
drawing, and nothing in A–D touches them.

## The honesty surface this build exposed

Across the four papers, **131 marks are declared hand-marked** on generated slots (2025 P1
50, 2025 P2 49, 2024 P1 12, 2024 P2 20). Each is a claim that the student does work the
engine cannot grade. `worksheets/audit_marks.py` cannot see this class — it screens verifier
steps, and a hand-marked mark has no verifier step by definition.

Three are known bad (A, above). The rest are unscreened. The proposal, matching the pattern
already used for hollow marks and skeleton deviations: **every slot with `marks > auto_marks`
carries a one-line justification naming the work the hand-mark buys, and an unjustified one
fails the suite.** Self-cleaning — a slot that becomes fully graded must lose its note. That
turns a 131-mark blind spot into a list that has been read.

## Proposed order

1. **A** and **C** — both S, no decisions needed, and A removes known-bad marks.
2. **B** — as soon as the four lifts above are decided.
3. **D** — one generator first (the hyperbola, which 2024 P1 Q5 and 2023 P2 both want), to
   find out what a two-direction stem costs before committing the pattern.
4. **Build 2023 with no further work.** The measurement that matters: 2023's drafts under
   A–D versus its 2026-09-13 triage. If the axes generalise, 2023 fills well past the 66/63
   that welding-free stand-ins reached in 2024, and the remaining blockers are E/F/G only.
5. Only then decide how much of E to build, with a third data point instead of two.

The hand-mark screen can land alongside step 1; it is small and it is what stops step 4 from
measuring the wrong thing.
