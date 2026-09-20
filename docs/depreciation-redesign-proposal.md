# Depreciation — making the price earn its place (proposal, 2026-09-20)

> **Decided 2026-09-20 — the price stays.** See [Decision](#decision) at the foot; the
> open either/or below is kept as the reasoning that led there, not as a live question.

`finance_depreciation_to_zero` prints an asset price that cannot affect its answer.
The straight-line value reaches zero at `n = ⌈1/i⌉`, so R12 000 and R200 000 give the
same number of years. The price varies, the answer does not.

This came out of the first variation sweep (`worksheets.variants`), where the type read
4 answers / 4 memos / 23 problems over 60 seeds — the shape of decoration varying while
mathematics stands still. The rate menu has since been widened to 20 values (14 answers,
52 problems), which fixed the pool. It did not make the price matter, and that is what
this proposal is about.

## What the corpus actually does

Worth knowing before changing anything: **the exam does the same thing.**

2023 Nov Q6.2.1, our own anchor, reads "Kuda bought a laptop for R10 000 … depreciates at
20% p.a. straight-line. After how many years will the laptop have a value of R0?" The
R10 000 is never computed with — not in 6.2.1, and not in 6.2.2, which is about a
*different* laptop costing R20 000. It sets a scene for a multi-part story and closes it
neatly (the answer, 5 years, is the replacement date named in the stem).

2024 Nov Q7.2 goes further and gives no rand amount at all: "After 4 years, the value of a
printer was half its original value. Determine the rate of depreciation." A pure ratio.

So an inert price is not a fidelity defect. The difference is that the exam's sits inside
a story that uses the surrounding parts, and ours sits on a bare single-answer card where
nothing else uses it.

## The measurement that changes the recommendation

My earlier framing — "make the inert parameter matter and the pool widens" — is wrong,
and the numbers say so:

| | question | answers | from |
|---|---|---|---|
| **A** | to-zero as-is, `n = ⌈1/i⌉` | **14** | 20 rates |
| **B** | straight-line to a residual value, `n = ⌈(1 − A/P)/i⌉` | **16** | 140 combinations |
| **C** | reducing-balance to a residual value, `n = ⌈log(A/P)/log(1−i)⌉` | **26** | 140 combinations |

Option B makes the price load-bearing and buys two answers for a whole new question
shape. The reason is structural: `1 − A/P` is bounded by 1, so `n ≤ 1/i` whichever
residual value is asked for. The residual ratio only slides the answer *within* the range
the rate already set.

The deeper version of that point: **any "how many years" question is pool-bounded by the
plausible year range.** There are perhaps 23 believable answers between 3 and 25 years,
and the type already reaches 14 of them. Pool size is no longer the argument for changing
this question — so the argument has to be about what the question teaches.

## Options

**A. Leave it.** Corpus-faithful, 14 answers, the price reads as scene-setting.

**B. Straight-line to a residual value.** "A R120 000 machine depreciates at 15% p.a.
straight-line. After how many years is it first worth less than R30 000?" Price genuinely
used. Costs a new template, verifier wiring and a scope predicate, and returns two
answers. **Not recommended** on that evidence.

**C. Reducing-balance to a residual value — a new sibling type.** This is the real gap.
The library has solve-for-n on both annuities (`fv_annuity_n`, `pv_annuity_n`) but none on
compound growth or on reducing-balance decay: `depreciation_amount` runs the reducing
model forwards only. So the family cannot currently ask the one question where the price
is unavoidable.

It is also the conceptually right home for it. A reducing-balance asset *never* reaches
zero, so "to zero" is meaningless under that model — the natural question is "when does it
fall below a given value", and answering it needs logs. That is exam-real maths: 2023 Nov
Q6.3 solves for a period count with logs (5 marks).

**D. Put it in a compound stem, the way the exam does.** One asset, one price, feeding a
to-zero part *and* a sibling part that uses the price (a replacement-cost annuity — which
is literally 2023 Nov Q6.2). The price stops being inert because a neighbour consumes it.
This wants composable compounds, already identified as the engine lever, so it is a
*later* step rather than a competing one.

## Recommendation

**C now, D when composable compounds land, and a decision from you on A.**
*(A is now decided — see [Decision](#decision). C's justification changed with it.)*

C is worth building on its own merits, independent of the inert-price question: it closes
a real gap in the family, it is the only depreciation question where the price cannot be
ignored, and it has the widest pool of the three at 26.

A is a genuine either/or I do not want to decide unilaterally, because the two halves of
the no-presentation-accidents rule pull opposite ways here:

- **Drop the price** and the card becomes honest — but two students drawing the same rate
  then get a *literally identical* question. Distinct problems fall from 52 to about 14,
  and the sameness becomes visible.
- **Keep the price** and they get visibly different questions with the same answer, which
  is the thing you objected to in the first place — though it is also exactly what the
  exam prints.

"Collisions fine, narrow pools not" says drop it. "No presentation accidents" says an
unintended decoy is an accident, which also says drop it. Against both: the corpus keeps
it, and the price is doing real work as scene-setting for a card a student reads as a
story about an asset.

My weak preference is **keep it and build C**, on the grounds that the pool is already
fixed, the exam agrees, and C gives the family a member where the price is genuinely
load-bearing. But it is close, and it is your call.

## Decision

**2026-09-20 — keep the price, and make the family variant about it.** Two reasons, the
second of which is not in the analysis above and changes what we build:

1. The pool is already fixed by the rate menu, so the price is not costing anything.
2. **Reading past an irrelevant given is itself a skill worth drilling.** A student who
   can only solve a question when every printed number is used has learnt a pattern, not
   a method — and the NSC prints inert givens routinely (2023 Nov Q6.2.1, above). Making
   the decoy an *intended* exercise rather than a tolerated artefact is the difference
   between a defect and a design.

That only holds if the price is *sometimes* load-bearing. A family where the price is
always inert teaches "ignore the rand amount", which is the same failure wearing the
other hat. So the threshold varies across the family: some draws ask "when is it worth
R0?" (price inert) and others "when does it first fall below R500?" (price essential),
and the student cannot tell which from the shape of the question. That is option C
above, now wanted for a second and stronger reason than pool width.

Sequencing: **C is queued, not urgent.** Nothing is broken while it waits — the price
staying is a decision, not a stopgap.

## If C is approved — sketch

- **Id** `finance_depreciation_reducing_periods`, straight-line's sibling in
  `content/examples/depreciation.py`, sharing `_RATES` and `_PRINCIPALS`.
- **Answer** `⌈log(A/P) / log(1−i)⌉`, an exact integer count — same verifier kind as
  to-zero (`numeric_equality`, exact).
- **Marks** 3 (formula, log-substitution, round up), against to-zero's 2. Nearest corpus
  shape is 2023 Nov Q6.3 at 5, which is the harder annuity version.
- **Scope predicate** — this type earns a real one, unlike most of the family: reject a
  draw where `P(1−i)^n` lands within a whisker of `A` at an integer `n`, because then
  "below A" and "at most A" disagree and two defensible answers exist. Also hold `n` to a
  believable band (2–30 years) and require `A < P`.
- **Ratios** a residual menu of `A/P ∈ {1/2, 1/3, 1/4, 2/5, 3/5, 3/4}` keeps `A` a whole
  rand for the existing principals, the same constraint that governs the rate menu.

## Not in scope here

The straight-line to-zero *rate* menu is done (20 values, whole and one-decimal, the
corpus's own). This proposal is only about whether the price should do any work, and
about the missing reducing-balance inverse.
