# Corpus funnel: unit operations from the papers (proposal, 2026-09-27)

Branch `unit-steps`. Follows `unit-steps-survey.md`: instead of cutting steps from our
generators, read them off the papers.

## Sources (in `~/coding-projects/nsc_papers/sources`, not in this repo)

| what | files |
|---|---|
| NSC Nov papers + memos | 2020–2025 (the 2025 P2 memo added 2026-09-27) |
| May/June papers + memos | 2021–2026 (2026 added 2026-09-27, 2021–2024 on 2026-10-04); there was no May/June 2020 sitting |
| CAPS Mathematics FET 10–12 (2010) + short-term changes (2018) | `caps_maths_*` |
| Examination Guidelines Gr 12 (2021, the latest edition the DBE site lists) | `exam_guidelines_maths_gr12_2021` |

The text of every PDF is in `sources/text-extract/`. The script and URLs live in
`nsc_papers`. Only the tagged output (numbers, tags, citations) comes into this repo,
which is the provenance rule.

## Why the memo, and which column

A DBE memo prints each sub-question's working on the left, and on the right **one
descriptor per mark**: "substitution into gradient formula", "x_A", "translation: 4 left
and 2 up". That column is the examiners' own split of the work into marked operations.
It's the nearest thing to a ground truth for "unit operation" that exists. Alternative
methods are printed as `OR` blocks, each with its own descriptors, so one sub-question
can have more than one valid operation sequence.

## Record per sub-question

```yaml
- paper: 2023_nov_p2
  q: "3.4"
  marks: 3
  caps: analytical_geometry          # CAPS topic
  object: points_lines               # what the stem sets up (the shared object)
  givens: [points, right_angle]      # fact types printed in the stem
  asks: angle_at_vertex              # fact type asked
  uses: ["3.3"]                      # earlier sub-answers it consumes
  methods:                           # one per OR block
    - ops: [gradient_two_points, inclination_obtuse, angle_from_inclinations]
      marks: [1, 1, 1]               # the memo's ticks, per op
      reasons: [euclid.tan_perp_radius]  # optional: theorems that license an op, not ops themselves
  notes: method_depends_on_numbers?  # e.g. 3.8 below
```

`ops` come from a controlled vocabulary that grows as papers are tagged. Adding a term
is a decision, recorded with its first citation.

## Worked example: 2023 Nov P2 Q3 (from the DBE memo's descriptors)

`|` separates the memo's alternative methods (its `OR` blocks).

| q | marks | uses | methods: ops (one per tick) |
|---|---|---|---|
| 3.1 | 2 | | distance_two_points (substitute, answer) |
| 3.2 | 2 | | gradient_two_points (substitute, answer) |
| 3.3 | 2 | 3.2 | inclination_from_gradient (tan θ = m, answer) |
| 3.4 | 3 | 3.3 | gradient_two_points, inclination_obtuse, angle_from_inclinations **\|** distance_two_points (SN), trig_ratio_right_triangle ×3 variants (sin, tan, cos; uses 3.1) |
| 3.5 | 3 | 3.2 | parallel_same_gradient, intercept_through_point, line_equation |
| 3.6 | 3 | 3.1 | distance_two_points (LN), area_half_legs, answer **\|** area_half_ab_sinC (uses 3.4) |
| 3.7 | 3 | | converse_angle_in_semicircle → diameter, midpoint (x, y) **\|** equidistant_equations ×2, solve_simultaneous (x, y) |
| 3.8 | 2 | 3.3 / 3.4 | alternate_angles (needs LP ∥ x-axis) **\|** angle_at_centre **\|** isosceles_radii, angle_sum_triangle **\|** cosine_rule |

Already visible in one question:

- **Operations recur inside a question** (gradient ×2, distance ×3). A step catalogue
  is real, not an artefact of our generators.
- **`uses` edges are the chain,** and they differ by method: 3.4 uses 3.3 by one route
  and 3.1 by another. The shared-stem shape comes from the edges without anyone
  designing it.
- **Topics cross.** 3.4's trig route, 3.7 and 3.8 are trigonometry and circle geometry
  on an analytical figure. The CAPS topic belongs on the op, not only on the question.
- **Methods that depend on the numbers exist, but the memo also accepts a general
  method.** 3.8's first method needs P and L to share a y-coordinate; the memo also
  accepts the angle at the centre (126,88), which works on any such triangle. So a
  generator can take the general method and still be faithful to the memo.
- **Several methods are the rule, not the exception** (four for 3.4). A step graph
  should hold them all as paths, and the memo we print can pick one.

## What the funnel produces

`uv run python -m corpus.funnel [report]` loads and checks every tag file (each
method's ticks sum to the question's, every paper to 150, every `uses` resolves) and
prints the reports. Built so far: `freq` and `families` (report 1), `recurrence`
across years, `reach`, and `flags` (things to review at the stock-take: the same op
twice in a row, unpaid ops, ops only in alternative methods, ops used once). The
counts use main methods.

1. **Op frequencies** across every paper, in three measures: how often a move is
   needed, what its ticks pay, and its **reach** (the marks of every sub-question
   whose main method needs it). On all 24 papers (2020–2026), the core algebra moves
   (`rearrange`, `factorise`, `substitute`, the basic `solve`s) reach 65% of P1's marks
   and 46% of P2's, but are paid 35% and 18%. Reach is not a share: every move on a path is
   needed for its marks, so reaches add up to more than the paper.
2. **Co-occurrence:** ops that travel together within one question. These are the
   candidate objects (points & lines, a cubic, a function pair).
3. **Givens → asks pairs,** with frequencies: the edges of each object's fact graph,
   including the reverse ones (find k from the line, m from a ratio).
4. **Coverage:** each op against our library (built as a step / only inside a
   generator / missing).

## Vocabulary: decided and open

Decided:

- **An op is one discrete thing the student does on the way to the answer.** Marks
  are the memo's evidence about ops, not their definition. An op can earn no tick
  (factorising before the zero-product step), and one op can earn several: writing
  a(x − x₁)(x − x₂) is one move whatever the memo pays for x₁ and x₂, and the
  zero-product rule gives both roots in one move. The same move on two different
  inputs (f(2), then h(2)) is two ops. So the reports count ops by occurrence (what a
  student has to do) separately from marks (what the paper pays for it).
- **Op names are dotted families** (`rearrange.standard_form.quadratic`,
  `formula.gradient.reverse`), so a report can count at either level.
- **Marks are the memo's, exactly.** No weighting of our own: the ops and their marks
  are fitted to the NSC as examined. A syllabus-neutral "learning maths" graph might
  ground students better, but a student who scores 85% instead of 90% can lose
  university options, so the NSC fit comes first. Our own weightings can come later,
  as a separate layer. When a sub-question has several methods, the headline counts
  use the memo's first (main) method, and the others are counted separately as "also
  accepted".
- **Granularity: a step is its own op if the corpus asks for it on its own
  somewhere.** That needs the whole corpus, so the rule is applied at the stock-take,
  not while tagging.
- **While tagging, record the more informative form.** Merging or dropping later is a
  mechanical rename over the YAML; splitting or adding later means re-reading the
  memo. So tag at the finest grain of moves, using the memo's ticks to see where the
  moves are, and keep the moves that earn nothing. Each open
  question below has a recording default that keeps the detail until it's decided.

Proposed, and applied in the drafts:

- **A formula op is the substitution; solving for the unknown is a `solve.*` op.**
  Finance does this every time (substitute into the annuity formula, then solve for
  x, i or n), and it retires names like `formula.gradient.reverse`: the direction
  shows in `asks`, not in the op. `solve.linear` becomes the most used op (12
  methods), as the glue after each substitution.
- **A Euclidean theorem is one op whose marks are its ticks:** the statement (S) and
  the reason (R).
- **Name the op by its move; the object goes on the record.** `intercept.x` serves a
  line and a circle alike, and `substitute.value` is any "put the known values in and
  evaluate", whether into a function, an identity or a formula. A child name only
  where the method differs by object: `function.range.hyperbola` against
  `function.range.trig`. Generic moves (`rearrange`, `solve`, `substitute`, `equate`,
  `select`, `intercept`, `graph`) sit beside the topic families (`series`, `finance`,
  `trig`, `euclid`, ...), and a topic family keeps the equations only it solves
  (`trig.solve.general`).
- **A quadratic solved by factorising is `factorise.trinomial` then
  `solve.zero_product`** (question 1 below, decided 2026-10-03). They are two moves,
  and the corpus asks for factorising on its own. The 2023 `solve.quadratic` tags are
  split to match, the factorising at 0 marks where the memo gives it no tick.
  `solve.quadratic_formula` stays one op: substituting into the formula and
  evaluating it is the move.
- **Name an op by its computation; a theorem that licenses it is a reason**
  (question 5 below, decided 2026-10-03). In analytical geometry the tangent's
  gradient is `line.perpendicular_gradient`, with `reasons: [euclid.tan_perp_radius]`
  on the method; where the theorem only supplies a right angle for Pythagoras (2022 P2
  4.4.1), it is a reason with no op of its own. In a Euclid proof, stating the theorem
  is the move, so there it stays an op with its S/R ticks. Knowing the theorem and
  computing the negative reciprocal are separate skills a student can have one
  without the other, which a name by reason would hide.

Open, decided at the stock-take (the `# ?` comments in `corpus-tags/`). Each has a
recording default meanwhile:

1. **Granularity** (the rule decided). One op or several. Settled so far, both as
   splits: `solve.quadratic` into `factorise.trinomial` + `solve.zero_product`, and
   2023 P1 2.2.2's `pattern.quad.general_term` into three
   `pattern.quad.coefficient_relations` + `solve.linear` pairs (2a, 3a + b, a + b + c,
   the same op as 2022 P1 3.1). Which other ops merge or split waits for the corpus.
   *Meanwhile:* the finest grain of moves.
2. **Zero-mark ops.** Keep the necessary steps that earn no tick (P1 1.1.3's
   factorising, 3.1.1's sigma expansion), or leave them out? *Meanwhile:* keep them,
   with 0 marks.
3. **Near-duplicate methods.** One method with a noted choice, or separate methods: the
   three trig ratios (P2 3.4), either variable as the subject (P1 1.2), "write Tn, then
   substitute" (P1 2.1.1). *Meanwhile:* separate methods, as the memo prints them.
4. **Traits, not ops.** Rounding (`roots_2dp`, P1 1.1.2), "show that" asks (P1 2.2.1),
   an unknown carried symbolically (P1 3.2): properties of the question or the op, not
   ops of their own? *Meanwhile:* on the record (`asks`, `notes`), not as ops.
5. ~~**Name by computation or by reason.**~~ Decided: by computation, the theorem
   in `reasons` (above).
6. **Ticks that don't split.** An "S or R" tick (P2 9.2) earns for either the
   statement or the reason, so it belongs to no one op. *Meanwhile:* on the theorem's
   op, with an "S or R" comment.

## Plan

1. Settle the vocabulary on 2023 (both papers) by hand, together. Drafts in
   `docs/corpus-tags/`: batch 1 is P1 Q1–Q3 and P2 Q3–Q4; batch 2 is one question per
   remaining topic (P1 Q5, Q6, Q8, Q10; P2 Q1, Q5, Q9); batch 3 completes both papers
   at the finest grain. 104 sub-questions, 174 ops, each paper's marks summing to 150.
   67% of the ops appear in only one sub-question (74% after batch 2). The real test
   of recurrence is a second year, since each paper puts each topic in one place.

   **Recurrence check, 2022 (both papers, same rules, 103 sub-questions).** 172 ops
   against 2023's 174 (all methods), with 126 shared. Counting main methods only, as
   `corpus.funnel recurrence` does after the 2026-10-03 rulings: of each year's ops,
   72–73% appear in the other year, and they carry 77–80% of the marks. Over both
   years, 38% of the 198 main-method ops appear in one sub-question only (down from
   67% on one year). The new ops
   are mostly content 2023 didn't examine (congruence proofs, the midpoint theorem, an
   ogive, a deferred loan), not new names for old moves, so the vocabulary is about
   the right grain. Of the 25 families, 24 appear in both years; only `number`
   (parity, percentage) is new. Top by marks over both years: `solve.linear` 31,
   `substitute.value` 24, `calculus.derivative.power_rule` 13, `line.through_point` 12.
   Pairs that the stock-take should rule on: `solve.quadratic` (2023) against
   `factorise.trinomial` + `solve.zero_product` (2022, open question 1), and
   `euclid.tan_perp_radius` against `circle.tangent_perp_radius` (open question 5).
   Both were ruled on 2026-10-03 (see the Decided list).
2. Tag the rest by the same rules. It's mechanical once the vocabulary is fixed, and
   could be done in parallel.

   **2024 (both papers, 99 sub-questions), tagged 2026-10-04.** 145 main-method ops;
   79% of them appear in another year, carrying 89% of the marks. Against the other two
   years, 85% of 2022's ops and 79% of 2023's now recur. Over three years, 81 of 228 ops
   (36%) appear in one sub-question only. The 31 new ops are again mostly unexamined
   content (residuals, a box-and-whisker plot, an inverse with a restricted domain,
   paying off a loan early, six Euclid theorems), not new names for old moves. With
   2024 the core algebra moves reach 58% of P1's marks and 42% of P2's (paid 32% and
   17%). Six `# ?` comments; one is a grain clash for question 1: 2024 P1 12.2 tags
   a restricted arrangement as one op per restricted position, where 2022 P1 10.2.1
   tagged the positions as one op.

   **2025 (both papers, 103 sub-questions), tagged 2026-10-04.** 160 main-method ops;
   83% of them appear in another year, carrying 88% of the marks. The earlier years now
   recur at 90% (2022), 88% (2023) and 83% (2024). Over four years, 80 of 255 ops (31%)
   appear in one sub-question only. The 27 ops only 2025 uses are again mostly
   unexamined content (equations from words, a histogram and skewness, a cylinder's
   volume, a contingency table, a kite, a difference of cubes). A few are new names
   that the stock-take should check against old ones: `select.in_domain` against
   `select.naturals` and `select.reject_extraneous`, `graph.read.coordinate`, and
   `circle.gap_to_line`. With 2025 the core algebra moves reach 60% of P1's marks and
   44% of P2's (paid 32% and 18%). One `# ?`: 2025 P1 11.3.2's second method halves
   an arrangement count for order, which no other year tags.

   **Every sitting 2020–2026, tagged 2026-10-04.** November 2020–2025 and May/June
   2021–2026: 24 papers, 1 214 sub-questions, each paper at 150 marks. 300 ops in main
   methods (12 more only in alternatives), in 26 families. Over all of them, 43 ops
   (14%) appear in one sub-question only, down from 31% on four Novembers. Each
   year's ops recur in another year at 91–100%, carrying 96–100% of its marks; 2021
   recurs in full. The vocabulary grew by 45 ops (255 to 300) over the sixteen papers
   added after those four Novembers, mostly unexamined content again (a sinking fund,
   reducing-balance depreciation,
   the convergence test for a geometric series, an ogive drawn, a box's volume and
   surface area, a few Euclid converses), plus two pattern moves that only the
   May/June papers ask for (`pattern.swap_position_value`,
   `pattern.split_interleaved`). Two caveats for reading it. `recurrence` groups by
   the year in the paper id, so a year now pools its May/June and November sittings
   and "another year" means another calendar year, not another sitting. And the
   May/June question papers are scans (except 2026), read off the page against the
   memo's text layer, whose signs the 2022 and 2023 memos have lost. 28 `# ?`
   comments remain, all on November papers and May/June 2026; the May/June 2021–2025
   papers have none.
3. Reports 1–4 (report 1 built, in `corpus/funnel.py`), then the step catalogue and
   fact graphs from them.
4. **The CAPS boundary check, built 2026-10-05.** The papers show what comes up and
   what it pays; the syllabus says where the edge is. `docs/corpus-boundary.yaml`
   lists the edge item by item, cited by section and paraphrased:
   - CAPS 2010 sets the content;
   - the 2018 short-term changes set the ±3 mark bands and the bookwork caps;
   - the 2021 exam guidelines set the weights, the explicit ins and outs, the Euclid
     reasons and the prescribed proofs.

   Each item carries match clauses over ops, objects, asks and topics.
   `uv run python -m corpus.boundary [weights|bookwork|items|all]` checks the tags
   against it. On all 24 papers:
   - **Weights.** Six of the ten topics stay inside the band on every paper. Outside
     it: P1 calculus on 4 of 12 papers (30–41 against 35), P1 functions on 3 (30–38
     against 35), P2 trigonometry on 2 (40–50 against 50) and P2 Euclidean geometry
     on 2 (40–49 against 40).
   - **Bookwork.** P1 has none on any paper, though 6 marks are allowed. P2 carries
     5–12 marks, and May/June 2026 is at the cap of 12.
   - **Items.** Of 215 examinable items, 184 are named by some tag and 33 of those
     only in one or two of the 13 sittings. None of the 11 excluded items appears.

   The 31 gaps carry a verdict in their `note`, and the report groups them by it:
   - **Absent (18):** the papers don't ask it. Most are Grade 10 content that
     doesn't reach a Grade 12 paper (simple interest, foreign exchange, recurring
     decimals, composite solids, relative frequency) or prose statistics (bias,
     errors in measurement, sampling). The ones the guidelines name and a paper
     could set tomorrow are:
     - the P1 sum-formula proof;
     - percentiles;
     - collinearity;
     - arrangements with repeated letters;
     - choosing a fit other than linear;
     - a cone, sphere or pyramid in optimisation.

     These are the candidates for families designed from the spec, since no memo
     shows them.
   - **Reason not cited (11):** a Euclid reason no memo writes, mostly about
     quadrilaterals, plus converse Pythagoras, RHS and the midpoint converse. Each
     may sit inside a proof under a neighbouring reason. They belong in a Euclid
     reason menu, not in families of their own.
   - **Prescribed proof, not yet asked (2):** centre ⊥ chord bisects it (only the
     other direction has been set) and Pythagoras by similar triangles.

   A gap means no tag names the item, which is weaker than "never examined". A move
   tagged under a broader op shows as a gap. Three of those were found by hand and
   are recorded in the file: two through `seen` (grouping in pairs, a tree without
   replacement) and one through a widened clause (a tangent length).
