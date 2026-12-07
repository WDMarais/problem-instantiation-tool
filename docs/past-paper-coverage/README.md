# Past-paper coverage vs the library (2026-09-13)

Can the parameterised library we have produce the *other* NSC papers, not just the 2025
M/J pair it was built around? This was checked before any engine-level generalisation.
It supersedes the July numbers in `docs/history/corpus-crosswalk.md`, which were measured against 32
archetypes; the library now has 148 problem ids.

## Method

1. **Catalogue** (`catalogue.md`): one entry per `PROBLEMS` id. Each entry says what it
   gives, what it asks (per sub-part, with marks), the answer kind, whether it draws a
   diagram, its fixed choices and limits, and which 2025 M/J slots use it. It's a snapshot
   of HEAD f22279a plus the uncommitted variety work.
2. **Per-paper classification**: one pass per transcribed paper
   (`~/coding-projects/nsc_papers/transcriptions/maths/`), finest numbered grain, against
   that catalogue:
   - **A (fits as-is)**: an existing id asks this shape; only the numbers differ.
   - **V (variant)**: the archetype exists but needs a different unknown or given, a new
     sub-part, a lifted limit, or a new kind of number. Sized S, M or L.
   - **G (gap)**: no archetype.
   - **R (resistant)**: proof, show-that, explain or draw. Where an honest calculate-version
     exists, it's noted as substitutable.

Caveats: each paper had one classifier and no second pass, so read the totals as ±10
marks. The "needs compound" rule was applied strictly: sub-parts that share a stem only
count as A if one compound id covers them together. The 2025 M/J skeleton itself filled
some shared-stem sequence parts with separate flat slots; if that precedent is accepted,
some V rows move towards A.

## Totals (marks)

| paper | A | V | G | R | file |
|---|---|---|---|---|---|
| 2023 Nov P1 | 22 | 88 | 22 | 18 | `2023_nov_p1.md` |
| 2024 Nov P1 | 14 | 96 | 29 | 11 | `2024_nov_p1.md` |
| 2025 Nov P1 | 11 | 94 | 25 | 20 | `2025_nov_p1.md` |
| 2023 Nov P2 | 3 | 91 | 21 | 35 | `2023_nov_p2.md` |
| 2024 Nov P2 | 6 | 56 | 36 | 52 | `2024_nov_p2.md` |
| 2025 Nov P2 | 0 | 87 | 21 | 42 | `2025_nov_p2.md` |
| **P1 (450)** | 47 (10%) | 278 (62%) | 76 (17%) | 49 (11%) | |
| **P2 (450)** | 9 (2%) | 234 (52%) | 78 (17%) | 129 (29%) | |
| **All (900)** | **56 (6%)** | **512 (57%)** | **154 (17%)** | **178 (20%)** | |

## Main finding: the maths exists, the compositions don't

Most V marks don't need new maths. They need a **new shared-stem compound built from
sub-part logic we already have**:

| compound | where | marks over 3 papers |
|---|---|---|
| triangle on coordinates (length, gradient, inclination, lines, 4th vertex, foot, area, circumcentre) | P2 Q3 | ~52 |
| circle + tangents (general centre, diameter end, tangent at a point, angles) | P2 Q4 | ~37 (≈21/paper with substitutes + gaps) |
| cubic (graph reading, k-range for 3 roots, tangent at inflection) | P1 Q8/9 | ~35 |
| parabola + hyperbola (shared vertex/asymptotes, two-curve inequalities) | P1 Q5 | ~30 |
| trig given ratio (given sin / parametric k / terminal-arm point, double + compound angle) | P2 Q5 | ~28 |
| trig graphs pair (tan with asymptotes, product-sign sets) | P2 Q6/7 | ~23 |
| regression (negative association, different sub-part sets) | P2 Q1 | ~18 |

The compound cards are hand-wired to the 2025 M/J question shapes, and when this was
written a compound slot always printed all its sub-parts, so even `regression_line`
couldn't fill another year's regression question. **The engine-level lever is composable
compounds**: a stem generator plus a library of pickable sub-parts, so another year's Q3
becomes a list of sub-part names over a shared triangle.

### What building 2024 did to that finding (2026-09-24)

Part picks landed on 2026-09-15 (a9289f5), so a slot can now ask a subset. Both 2024
drafts were then filled as far as the library reaches with no new generators: **P1 0 → 66
of 150, P2 57 → 63**. Two corrections come out of it.

- **The lever is not P2's.** Of what each paper still cannot reach, composition-only is
  30 of P1's 84 and 24 of P2's 87 — the compound table above is P2-heavy because that is
  where the *built* compounds are, not where the remaining upside is. P2's distinguishing
  block is **resistant**: 24 marks of riders and draw-thes with no calculate-version,
  against 8 in P1.
- **Part keys are a separate, cheaper lever.** Several slots are blocked not by missing
  maths but by a card that grades more than the slot prints and names no parts
  (`trig_cast_ratios` 3 vs 2, `stats_one_var` 6 vs 1). A slot may not grade more than it
  is worth, so the skill sits right there and cannot be asked for. Adding part tags and
  template sub-parts is S-sized and reaches ~6 marks in 2024 P2 alone.

Each draft's slot comments name what its stand-in costs; those comments are the
specification for the generalising pass, and 2023 is the test of it rather than a third
weld.

## Recurring items

- **Presentation variants (S)**: equations printed un-rearranged. The quadratic-formula
  1.1.2 in all three P1s gives the equation not in standard form; likewise the inequality,
  a surd equation with the root not isolated, and exponential forms. ~37 marks, and a
  presentation accident in its own right (our equations always arrive tidied).
- **Kind-of-number lifts (needs a decision)**: fractional a (parabola −½), fractional r
  (geometric), rational roots (simultaneous, inequality), surd radii and lengths (√20),
  fractional gradients.
- **Gaps (G)**:
  - log / inverse functions (~15 marks over the P1s)
  - general-solution trig equations plus a periodic-solution verifier (~22)
  - Euclidean numeric proportion and similarity riders (~24)
  - code / positional counting, two-way table, three-set Venn (~20)
  - loan balance and deferred first payment (~18)
- **Renderers missing**: cubic plot, tan curve with asymptotes, log curve, ogive.

## Defects found along the way

- `hyperbola_properties` 4.6 printed h(x) = −a/(x − m) + q, which is a reflection in an
  asymptote, while the memo and grader assume f(−x). **Fixed 2026-09-13**: the printed h
  is now −a/(x + m) + q; test `test_printed_h_is_f_of_minus_x`.
- `finance_effective_to_nominal` printed its given rate to 15 decimals. **Fixed
  2026-09-17** (2e65458): the given rate is 2 dp and both rate memos end on 2 dp.
- `trig_equation` (fills 2025 M/J P2 6.2) only asks for one angle in a small fixed
  interval, never a general solution. Still to check against the source slot.
- The 2025 Nov P1 Q6 transcription contradicts itself (the 6.4 memo's tangent can't exist
  for that curve). Check it against the PDF in `nsc_papers`.
