# Ops and SRS: a design note (2026-11-17)

Branch `ops-srs`, run 1 stream 2 (board: `run1-ops-srs.md`). This note says what one
review item is, what counts as evidence, and how evidence becomes a day's route. It
is a prototype beside the paper machinery, not a rewrite of it.

## Where the model already is

The brief expected the model to stop at the hyperbola. On main it does not:

- **78 problem modules carry a `model()`** (and the flat families carry several, e.g.
  `arithmetic_sequence.nth_term_model`), read by their cards, byte-identical.
- **22 op catalogues in `content/steps/`**, 339 op names: sequences (60), stats (48),
  trig graphs and ratios (33 each), cubic (32), hyperbola (26), parabola (23), lines
  (17), circle (14), and small ones (venn, codes, trees, counting, compounding, …).
- Points-and-lines (`lines`, e.g. `right_triangle_circumcentre`) and sequences are
  both on it. So the brief's goal 2 ("does the Move/op shape hold outside
  functions?") has an answer already: **it does**, across sequences, data, counting,
  probability, finance and trig. What the spread shows instead is below.

### What 339 ops across 22 catalogues tell us

1. **An op name is not a skill id on its own.** 17 names appear in more than one
   catalogue, and in all 17 the functions differ: `solve_zero` on a hyperbola is
   a/(x − m) + q = 0, on a parabola a quadratic; `evaluate`, `difference`, `product`
   mean four different things. A skill is **(catalogue, op)**: `hyperbola.solve_zero`.
   The catalogue is the object kind, which is the survey's cluster.
2. **Problems mix catalogues** (`circle_common_tangent` uses circle and lines,
   `parabola_hyperbola` parabola and reciprocal). The qualification is found per op by
   function identity: the op in a problem's `OPS` is the same object as the one in
   its catalogue's `OPS`. An op defined in the problem file itself is qualified by the
   problem id.
3. **Not every op is a move a student makes.** `intersect` is `(x, y) → (x, y)`,
   `write_f` packs three numbers into a dict. Some moves are bookkeeping the model
   needs and a student barely does. They still get evidence (cheaply), but a route
   should not schedule a review *for* them. See question Q4.
4. **No problem→model registry exists.** Templates call their module's `model()`
   directly; seven hyperbola/parabola/circle modules don't expose `OPS` at all (the
   tests import the catalogue). The prototype needs `problem_id → (model, ops)`; it
   lives in the route package (below), not in the engine.

## What carries over from earlier SRS work

**srs-tool** (`~/coding-projects/srs-tool`):
- *Carries over:* the seam. srs-tool owns "what is due and how urgent"
  (`due_concepts`, `prioritize`, `select_for_session` with `SessionConfig`
  new/review/total caps); the domain owns "how to arrange it". Pure functions, the
  clock passed in. I keep that split and those three names' roles.
- *Carries over:* **evidence propagation** ("solving a composite is evidence for its
  components"). With moves this is not a heuristic any more: `check` gives a verdict
  per move, so each component gets its own evidence directly.
- *Carries over:* conditional marking is exactly `check`'s follow-through, already
  built.
- *Doesn't:* SM-2's 0–5 grade. Our evidence is per move and mostly pass/fail; a 0–5
  self-rating per move would be invented. SM-2 also has known failure modes (ease
  hell) that FSRS was built to fix.
- *Doesn't (yet):* tiers and composite unlocks by slot type. They need the skill
  graph (daily-route.md step 2), which does not exist; this prototype introduces new
  skills in a fixed programme order instead.
- *Deferred, as srs-tool also deferred it:* predecessor boost on failure.

**nsc_papers/backend/competency** (the earlier backend):
- *Carries over:* `StepCheck` with `inherited_error`, which is our `follow_through`.
- *A lesson, not a design:* it reduced a problem's steps to **one SM-2 update per
  concept, worst grade wins**. That throws away the per-step signal the steps were
  built to produce. Here each move's verdict is its own evidence record.
- *Doesn't:* the SQLModel repository. The brief says no storage; the ledger is a list
  of records and the scheduler state is recomputed from it (a fold), so storage
  later is "persist the list".

## The design

### One review item

Three levels, kept separate:

| level | what it is | role |
|---|---|---|
| **skill** | a qualified op, `sequences.common_difference` | the unit of evidence and of schedule state |
| **item** | a (problem, ask) pair: `arithmetic_sequence` nth term, `hyperbola_properties` ask `A` | the unit a student is shown |
| **instance** | an item at a seed | what is drawn on a given day; never the same seed twice for one student |

A student is never shown a bare op: "find the common difference" means something
only on a sequence. So the route schedules **skills** and serves **items** that
exercise them: on a day, take the due skills and pick items whose moves cover them,
fewest items first (greedy set cover), at fresh seeds. One item reviews every skill
its moves touch, due or not; that is extra evidence, not waste.

This is the recommendation, and question **Q1** on the card.

### Evidence

`problem_instantiation_tool/evidence.py`, pure data:

```python
@dataclass(frozen=True)
class Evidence:
    skill: str        # "hyperbola.solve_zero"
    problem_id: str
    ask: str
    seed: int
    day: int          # days since the student's start; the caller owns the clock
    outcome: str      # "pass" | "fail"
    source: str       # "check" (typed, auto-checked) | "self" (self-marked)
    status: str       # the Verdict it came from: correct, follow_through, wrong, …
```

From `check`'s verdicts:

| verdict | evidence | why |
|---|---|---|
| `correct` | pass | |
| `follow_through` | **pass** for this move | the move was done right from the student's own value; the earlier wrong move carries the fail. This is the whole point of CA. |
| `wrong` | fail | |
| `missing` | none | not attempted says nothing about the skill; a student who leaves a box blank shouldn't be scheduled as if they'd failed it. (Q2) |

From self-marking: the served page today marks **per sub-question** ("your mark, out
of 3"), not per memo line, so a self-mark is evidence for an ask, not a move. The
prototype spreads it: full marks → pass for every move in the ask; anything less →
fail for every move in the ask, `source="self"`. That is coarse on purpose and
honest about it. Per-line self-marking (a tick per memo line, each line being a
move) would make it fine-grained, but memo lines are not keyed to moves today (the
part renderers read values from the model, not move by move), so that is template
work per family. (Q3)

### Schedule

State per skill is a fold over its evidence in day order; nothing is stored but the
ledger. The scheduler takes the ledger and a day and returns the route:

1. **due** = skills whose next-due day ≤ today, most overdue first (srs-tool's
   `prioritize`, overdue days scaled by how fragile the skill is);
2. **items** = greedy cover of the due skills by items, capped at `max_items`;
3. **new** = up to `new_per_day` items whose moves include skills never seen, taken
   from a programme list (an ordered list of items, the stand-in for the skill graph);
4. **done** when the list is empty. A day never grows past `max_items`; if the due
   pile is larger than that, the route says so ("12 skills due, 8 fit today") rather
   than quietly dropping them.

The update rule (Q5) is pass/fail → FSRS ratings Again/Good, or srs-tool's SM-2
with fail = 1, pass = 4. The scheduler is written against a small interface
(`initial`, `update(state, outcome, day)`, `due(state)`), so the choice is one module.

### The simulated student

For the week's demo: a student with a hidden per-skill probability of getting a
move right, rising each time they practise it and decaying with days since. They
"answer" an instance by drawing a verdict per move, and wrong moves feed the next
move a wrong value, so `check`'s follow-through is exercised for real: the simulator
produces a `submitted` dict, not verdicts. Run over a week at fixed seeds, the output
is a table per day: due skills, the items picked, the evidence, and what moved.

## Questions, and what was decided

Put on the card's log (Q1–Q6). **All six were agreed as recommended (2026-11-17),
FSRS with the `fsrs` package.** The user also set a direction for later: dogfood
it (the user practising the matric work themselves), and take other skill sources
in as add-on graphs (lang-pages' Chinese, Math Academy). So skill ids stay plain
strings and the scheduler knows nothing about where a skill comes from.

The questions as asked:

- **Q1** review item: schedule skills (qualified ops), serve (problem, ask) items.
- **Q2** a `missing` move is no evidence (not a fail).
- **Q3** self-marks: per-ask now, spread over its moves, tagged `source="self"`; per-line
  ticks later. Counted at the same weight as a check?
- **Q4** bookkeeping ops (`intersect`, `write_f`, …): recorded, never scheduled for
  their own sake. A hand list per catalogue, or leave them all in for now?
- **Q5** the scheduler: FSRS (the `fsrs` package, a new dependency) or srs-tool's SM-2
  copied in (no dependency).
- **Q6** new skills in programme order (a hand list) until the skill graph exists.

## As built

- `problem_instantiation_tool/evidence.py`: `Evidence`, `from_check`, `from_self_mark`.
- `route/items.py`: eleven families (sequences, lines, hyperbola, parabola, stats) as
  28 items; `qualify` (op → skill by function identity); `attempt_asks`, since a
  later part of a compound reads earlier parts (A needs M), so an attempt at A
  works through M too. `circle_tangent` and the right-triangle family share the
  `lines` skills, so a review of one counts for the other.
- `route/schedule.py`: `fold` (FSRS state from the ledger, one review per skill per
  day, fail wins), `plan_day`. FSRS runs with its minute-scale learning steps and its
  fuzz off, so a ledger always gives the same route.
- `route/simulate.py`: the simulated student and the week; `week.md` is its output.

Found on the way: `hyperbola.distance` and `lines.length` are the same maths in two
catalogues. Skills that should count as one need an explicit "same skill" mapping
later; the scheduler shouldn't guess from names.

## Not in this prototype

Accounts, storage, the skill graph and unlocks, predecessor boost, "how sure are
you?", integrations and distinctions as their own items, minutes-based day sizing.
