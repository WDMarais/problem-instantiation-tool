# Range audit: the quadratic families

What each family draws, the reason the code gives, and whether the reason still
holds. Written 2026-11-21, before widening `quadratic_inequality` for 2025 Nov P1
1.1.3 (8x² > 2x: a leading coefficient of 8 and a critical value of 1/4).

Why an audit: a range should be there for a reason with a consumer (the skill the
item isolates, a viewport, a well-posed answer, seed stability), never for looks
(AGENTS.md: "don't clamp a parameter range for looks"). Today the ranges are
`rng` calls inside each `_gen`, with the reason in a comment or the docstring, or
nowhere. This table is the hand-made version of a declared range (the range, its
reason, its consumer); see "Next" below.

"Served" lists the live papers' slots (from `worksheets.paper.PAPERS`).

| Family | Served | Draw | Reason given | Holds? |
|---|---|---|---|---|
| `quadratic_inequality` | 2026 MJ 1.1.3, 2025 MJ 1.1.4, 2024 Nov 1.1.3, 2023 Nov 1.1.4 | distinct integer roots −8..8; a ∈ {±1, ±2}; direction any of < ≤ > ≥; `display="rearrange"` moves terms right | the item tests **sign analysis**, not root-finding (`quadratic_roots` covers that), so roots are cheap; a < 0 half the time for the flip; distinct roots, since a double root or no real roots is a separate skill; extra draws go last so served seeds keep their numbers | Yes, for the sign-analysis item. It can't serve 1.1.3, which wants a non-unit a with a rational root. |
| `monic_factorise` | 2026 MJ 1.1.1 | roots −8..8; b ≠ 0; c ≠ 0 | b = 0 is the difference of two squares (its own generator); c = 0 is trivial (x(x − r)) | Yes; monic is the definition. −8..8 has no stated reason, harmless. |
| `quadratic_factor` (`quadratic_roots.py`) | 2025 MJ 1.1.1, 2023 Nov 1.1.1 | integer roots −10..10; a ∈ 1..3; built as a(x − r₁)(x − r₂); (0, 0) excluded | "keeps every instance factorisable over the integers"; (0, 0) would make the factorising step free | **Narrower than its reason.** 3x² − 5x − 2 = (3x + 1)(x − 2) factorises over the integers too, with root −1/3. Built this way, a is only ever a common factor: the non-monic skill (splitting the middle term, roots p/q) never comes up. Also never a < 0, with no reason given. |
| `quadratic_formula` | 2026 MJ, 2025 MJ, 2024 Nov, 2023 Nov, all 1.1.2 | a ∈ 2..5; b, c ∈ −12..12; Δ > 0 and not a perfect square; \|roots\| ≤ 20; roots distinct to 2 dp | not a square, or it factorises (then not a formula item); distinct to 2 dp, or the answer is ill-posed | Both hold. \|roots\| ≤ 20 ("exam-sized") reads as cosmetic. a > 0 only: no reason. Answers are always 2 dp; "simplest surd form" is never asked. |
| `discriminant_nature` | none (sheets) | a ∈ {±1, ±2}; target nature drawn uniformly, then built: rational from integer roots −5..5, equal from r −5..5, non-real/irrational from vertex form with h −4..4, \|v\| ∈ {1, 2, 3, 5, 6, 7} | the classification is the skill, not the solving; the label is re-derived from Δ | Yes. But "rational, unequal" always means integer roots: Δ = 9 from 2x² − x − 1 never appears. |
| `cubic_positive_gradient` | 2023 Nov 7.3 | a, b ∈ −3..3 (a ≠ 0); c ∈ −12..12; f′ with fewer than two zeros redrawn | the source; critical values are whatever f′ gives (integer, fraction or surd), kept exact; surds OK'd by the user 2026-11-11 | Yes. Already the "whatever falls out, exact" design. |

## Findings

1. **Rational roots mean integer roots, everywhere.** No family draws a root p/q with
   q > 1 from a factorable quadratic. Non-monic factoring, (px + q)(rx + s), is a core
   Gr 10–12 move and absent from the library. It is what 2025 Nov 1.1.3 needs
   (8x² > 2x → 2x(4x − 1) > 0).
2. **No negative leading coefficient** in `quadratic_factor` or `quadratic_formula`,
   with no reason recorded. `quadratic_inequality` has one on purpose.
3. **One cosmetic-looking cap**: `quadratic_formula`'s \|roots\| ≤ 20.
4. **Surds stay exact only in `cubic_positive_gradient`.** `quadratic_formula` asks for
   2 dp, which is the papers' usual ask; an exact-surd mode would be new.

## Proposed order (each a decision for the user; served links move only by choice)

1. A p/q-roots option, built from (px − q)(rx − s) with p, r > 1 allowed, shared by
   `quadratic_factor` and `quadratic_inequality`. New variant option first; the 2025
   Nov 1.1.3 slot uses it, the served slots keep their draws.
   **Built 2026-11-22 for the inequality** as the sibling `quadratic_inequality_rational`
   (roots n/d, d ≤ 5, |n| ≤ 8, content k ∈ {±1, ±2}); `quadratic_factor` still to share it.
2. Then decide per served slot whether to widen it (pins move, accepted once meant).
3. A "the formula earns its keep" inequality: surd critical values, factoring hard on
   purpose, the memo saying why it switches to the formula. Probably a problem of its
   own, since its method differs.
4. Negative a and the \|roots\| ≤ 20 cap: each a one-line decision.

## Next: declared ranges

The table above is what a declared range would hold: name, range, reason, consumer
(e.g. "a ∈ {±1, ±2}: keeps root-finding trivial so the item tests sign analysis").
It fits the families-with-variant-options refactor. With it, this audit becomes a
query: list every range whose reason is missing, or is looks.
