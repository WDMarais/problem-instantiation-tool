# Composable compounds: pickable sub-parts over a shared stem (design, 2026-09-13)

## Why

The past-paper audit (`docs/past-paper-coverage/`) found that only ~6% of the other
papers' marks fit the library as it stands. But ~57% need only a *variant* of an existing
archetype, and most of that is recomposition, not new maths. Another year's P2 Q3 asks
length, gradient, inclination, a line, a fourth vertex and a foot of a triangle: sub-parts
we can already compute, just not over one shared triangle in that order.

Two things weld today's compounds to the 2025 M/J shapes:

1. **A compound slot prints all its sub-parts.** The paper layer can't pick a subset, drop
   one or reorder them. That alone keeps `regression_line` out of other years' Q1s: it
   always adds the scatter-plot and intercept-reason parts.
2. **The sub-part ↔ grading link is implicit.** The generator's `verifier_spec` is a flat
   list of steps. The template's `SubPart.auto_marks` only has to *sum* to that list's
   total (`_expand_compound`, `worksheets/paper.py:181`). Nothing records which verifier
   steps belong to which sub-part, so a subset can't be graded or mark-reconciled.

Goal: **another year's compound question becomes configuration**, i.e. a stem family,
the parts to ask, their order, and their marks. Adding a new ask to a family is one
part function plus its tagged verifier steps.

Non-goals (for now):
- a topic-weighted blueprint paper (level 3 of the generification ladder);
- assembling the stem text from the picked parts (phase 2, below);
- per-part scope relaxation (phase 2).

## Today's model (facts)

- `Problem` (engine): generator → params, plus a flat `verifier_spec` list. Each step has
  `kind`, `marks_possible`, and `param_key` or `value_key`/`reason_key`. No compound step
  uses `depends_on` or `symbolic_expr`.
- `WorksheetEntry(problem, template)`: the template turns params into a
  `ProblemCard(instruction, display_math, graph_svg, subparts=[SubPart(suffix,
  instruction, marks, memo_steps, auto_marks, display_math)])`.
- `build_paper` → `_expand_compound`: a stem `RenderedSlot` plus one per sub-part.
  Two checks run: the sum of auto_marks equals the verifier total, and the sum of marks
  equals the slot marks.
- 15 compound ids and ~74 verifier steps (hyperbola 8, SRT 8, circle chain 9, …).
  Suffixes are positional ("1"…"7"), except `trig_graph_analysis`, which nests
  ("4.1", "4.2").

## Design

1. **Parts own their verifier steps.** Every step in a compound's `verifier_spec` gets a
   `"part": "<key>"` tag, e.g. `"M"`, `"D"`, `"t"`, `"f_le_0"`, `"A"`, `"AA'"`. The
   tag lives in the generator, next to the marks it describes. A part's auto marks become
   *derived* (the sum of its tagged steps) rather than hand-declared, which removes one
   duplicated claim.
2. **A compound is a stem plus named parts.** The template splits into
   `stem(params) → (instruction, display_math, svg)` and a registry of
   `PartSpec(key, render(params) → SubPart content, default_marks, requires=(), after=())`.
   Calling the template with no pick composes every part in today's order, so the output
   is identical.
3. **Paper slots pick.** `PaperSlot.parts: tuple[PartPick, ...] | None`, where a
   `PartPick` is a key or `(key, marks[, suffix])`. `None` means all parts in the default
   order, which is today's behaviour. Numbering is positional by default; an explicit
   suffix covers nesting (7.4.1).
4. **Marks.** A pick's headline marks are the *paper's* fact, because another year may give
   3 marks where 2025 gave 2. They default to the part's `default_marks`. A part's auto
   marks come from its steps, and the rest is manual, as now. The slot's generator total
   becomes the sum over the picked parts' steps. Both existing checks keep their shape.
5. **Grading a subset.** The verifier chain is built from the picked parts' steps only.
   An engine option, e.g. `Engine.instantiate(..., parts=...)`, filters `verifier_spec`
   by tag. These are loud errors:
   - a picked part with no steps and no manual marks;
   - an untagged step on a compound;
   - a `requires`/`after` violation (a part whose text says "hence" after a part that
     wasn't picked, or picked in the wrong order).
6. **Stem text (phase 1: unchanged).** The stem still names every point it names today, so
   dropping a part can leave a named-but-unused point. That's acceptable at first.
   Phase 2 lets parts contribute stem facts and figure labels, so the stem only states
   what the picked parts use.
7. **Stem options (phase 2).** Many audit variants widen the *stem*, not the parts: a
   circle centre anywhere rather than (a;0), a negative-association regression. These
   become generator options a slot can set (`stem_options={...}`). A part declares which
   options it supports, so an incompatible pick fails at build time, not in print.
   Per-part scope predicates come with this: a constraint only one part needs, like the
   A-lattice condition, stops narrowing the draws for picks that omit that part.

## Step plan (behaviour-preserving first; verify each step)

0. **Characterization snapshot.** For all 15 compound ids × ~30 seeds, dump the card
   (instruction, display math, SVG hash, sub-parts with suffix/instruction/marks/auto/memo)
   plus the verifier steps and canonicals. Also dump `build_paper` for both 2025 M/J
   papers × a few seeds. Add a test comparing against it.
1. **Tag every compound verifier step with `part`**, and add a test that each sub-part's
   derived auto marks equal its declared `auto_marks`. There's no output change. If the
   check finds a split that's attributed to the wrong sub-part, report it; don't fix it
   silently.
2. **Split each compound template** into a stem function plus part functions, composed in
   default order. Snapshot identical.
3. **Derive `SubPart.auto_marks` from the tags** and delete the hand-declared numbers.
   Snapshot identical.
4. **Add `PaperSlot.parts` and the engine's part filter.** This is new behaviour, and
   `None` stays identical, so the snapshot is unchanged. Tests cover subset marks
   accounting, order and numbering, and each loud error.
5. **First consumer: a `regression_line` subset** in another year's Q1 shape (line,
   predict, r; without the scatter and intercept reason). It's the smallest proof that
   picking alone unlocks a past-paper question. Render → eyeball → commit.
6. **Families by audit yield.** Each family grows its stem options and parts one at a
   time:
   - P2 Q3 triangle: merge `analytic_geometry_srt` / `analytic_geometry_triangle` /
     `inclination_angle` / `perpendicular_foot` parts over one triangle stem (~52 marks);
   - P2 Q4 circle (~37);
   - P1 cubic (~35);
   - P1 parabola + hyperbola (~30).

## Open questions

- **Where do multi-year paper specs live?** `paper.py` is ~1600 lines with two papers.
  Proposal: a `worksheets/papers/` package, one data module per paper, once a third paper
  appears.
- **Is a picked subset still "faithful"?** It should be: the past papers are themselves
  subsets of what each family can ask. The corpus-provenance rule is unaffected; a slot
  stores part keys and marks, not wording.
- **Nested numbering** beyond `trig_graph_analysis`: is explicit suffixes on picks enough,
  or do parts need groups (7.4 → 7.4.1/7.4.2)? Start with explicit suffixes.
