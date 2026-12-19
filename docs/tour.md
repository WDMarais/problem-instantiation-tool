# A tour: how pit keeps generated content correct

For a reader from evals. pit generates South African NSC Grade 12 maths problems
from hand-written specs, one variant per seed, and grades answers to them step by
step as the exam memos award marks. A generator is only useful if its items are
right. Generating unlimited items is easy; proving every one of them correct is the
work. This tour walks through the checks in the order an item meets them, and then
how a model outside pit is graded by the same machinery. The README has the
quickstart and a worked grading example.

## 1. An item is an address, not a stored record

An item is `(problem_id, seed)`. The engine
([`engine.py`](../problem_instantiation_tool/engine.py)) rebuilds it on demand from
the problem's generator: the givens, the question, the answer and the worked memo.
Nothing is stored, so there is no answer key to drift out of sync with the questions.
Generation is deterministic across processes and hash seeds.

A problem's method is data too: [`model.py`](../problem_instantiation_tool/model.py)
holds its givens and, per question, the steps as a list of `Move`s (an operation,
what it reads, what it yields). The memo and the per-step grading both read from it.

## 2. Answers are recomputed, never trusted

The generator builds the question and its answer together, so the answer is
consistent with the generator by construction. That proves nothing if the generator
is wrong. So every problem's tests work the answer out again, independently, from
what the card *prints*: they read the givens off the rendered question and solve
it. The tests never ask the generator what it thinks the answer is.

The geometry families go further and check the figure. In
[`tests/test_cyclic_quad_opposite_angles.py`](../tests/test_cyclic_quad_opposite_angles.py)
the test rebuilds the drawn vertices and measures the angles in the actual
picture, so a diagram that contradicts its own question fails the suite.

## 3. Valid draws are a checked property (F1)

A draw can be mathematically valid and still wrong for the exam: a non-integer
coefficient where the exam always has integers, roots outside the intended band,
a discriminant that makes a "factorise" question unfactorisable. That is pit's one
mathematical failure mode for generated items (called F1).
[`scope.py`](../problem_instantiation_tool/scope.py) turns it into a checked
property. Each problem has an in-scope predicate in
[`content/scope_predicates.py`](../content/scope_predicates.py), written
independently of the generator and stated on the presented problem, not on how it
was built. A predicate that only restates the generator's construction catches
nothing, so the rule is that it re-derives the property from what the student sees.

The predicate has two consumers:
- a guard that rejects and redraws a bad draw at generation time, so it never
  reaches a reader;
- a sweep in [`tests/test_scope.py`](../tests/test_scope.py) that draws two
  thousand seeds per gated problem and requires every one in scope.

Each predicate is tested both ways: it accepts good draws and rejects
constructed bad ones.

What F1 doesn't exclude matters too. Coincidences in a well-posed draw (an answer
that happens to equal a given, a root of 0) are kept at their natural rate, and the
memo can name them. Narrowing a range to look tidier would train the exam, not
the maths.

## 4. Marks follow the memo, and the marks are audited

A verifier chain ([`verifier.py`](../problem_instantiation_tool/verifier.py))
grades an attempt per step, with the marks the NSC memo gives that step:
- exact, numeric, symbolic and set equality;
- multiple choice;
- `value_and_reason` for geometry, where the angle and the theorem cited for it
  earn separate marks;
- carry-forward ("ca") marks, where a step is marked correct against the student's
  own earlier wrong result, as NSC markers do.

Marks can be awarded for work the student never did, so two audits check them:

- [`worksheets/audit_marks.py`](../worksheets/audit_marks.py) screens for *hollow*
  marks. The case that prompted it: a question asked students to simplify
  `sin(π + x)` and friends, but SymPy applies those reduction formulae when the
  expression is built. The question as printed was already equal to the answer,
  so a student who copied the question back earned 3 marks. A mark is hollow when
  the question asks for a transformation and the grader can't tell the transformed
  answer from the question. The screen over-approximates on purpose, and each
  candidate gets a reviewed verdict.
- [`worksheets/audit_hand_marks.py`](../worksheets/audit_hand_marks.py) covers the
  other ledger: marks a slot says a human marks. It flags any whose memo is too
  thin to mark against.

Whole papers are held to the real papers. A skeleton of each source in
[`tests/skeletons/`](../tests/skeletons/) holds its question numbers and mark
allocations, and [`tests/test_paper_skeleton.py`](../tests/test_paper_skeleton.py)
checks the built paper against it. A divergence is allowed only when it is recorded
with a reason. A recorded divergence that comes back into line fails the test until
the record is deleted. Only the numbers and the citation come from the exam, never
its wording.

## 5. Every served item is built before deploy, and pinned after

The public site serves seeds 1 to 9999, so the set of reachable pages is finite,
and pit builds all of them:

- [`worksheets/sweep_seeds.py`](../worksheets/sweep_seeds.py) generates every
  served page at every seed, under a timeout. Its first run found a seed that sent
  one generator into an infinite SymPy loop. On the live site, that link would
  have hung a server worker.
- [`worksheets/pin_outputs.py`](../worksheets/pin_outputs.py) keeps a hash of each
  question at each seed in [`tests/pins/`](../tests/pins/) (compactly: one digest
  per question for each 100 seeds past the first 50). A change that moves what
  a held link shows comes out as a named diff (which paper, which question, how many
  seeds) and goes live only when accepted on purpose.

## 6. Grading from outside: the API

[`demo/api.py`](../demo/api.py) serves the library as JSON to callers with a bearer
token. The grading half is in
[`worksheets/grading.py`](../worksheets/grading.py) and uses the same
`VerifierChain.rate` path a worksheet attempt takes. A model outside pit is
graded by exactly the grader a student is.

| Route | What it does |
|---|---|
| `GET /api/problems` | The catalogue: every problem id, its marks and parts. |
| `GET /api/variants/{problem_id}?seeds=1-200` | Variants as data: instruction, display maths, params, marks; `memo=1`, `diagrams=1` add the memo and the SVG figure. |
| `GET /api/answer_format/{problem_id}` | What a grade request needs for this type: one entry per graded step, in order, and for a reason step its menu of theorems. |
| `POST /api/grade` | One answer graded per step: marks awarded/possible, the mistake type, the value and reason judged apart, which theorem a wrong reason named. `reveal` adds the expected answers, for reading transcripts. |

Three choices in the grading route are deliberate:

- **The unit is the graded step, not the printed part.** A part can own several
  steps or none (a "prove that" is marked by hand).
- **Typed values are read, never evaluated.** The engine's own input conversion
  uses SymPy's `sympify`, which evaluates Python. That is fine for values a
  generator drew, but not for text from a model. The route reads a value by
  walking its Python syntax tree against a whitelist: numbers, one-letter
  variables, + − × ÷, powers, brackets and `sqrt`. Anything else is *unreadable*:
  it scores like a wrong answer, and the rating says why.
- **A reason is free text or a pick from a menu.** The menu holds the right
  theorem among real theorems that are wrong for that step, and nothing on it says
  which is which. A pick measures the choice of theorem; free text also measures
  phrasing, which makes the grader's matching part of the result (section 8).

The route's tests ([`tests/test_api_grade.py`](../tests/test_api_grade.py))
follow the same rule as section 2. They read the given angle off the printed
question, work out the answer, send it over HTTP and expect full marks. Each test
checks one property of the grader:
- the right value with the wrong theorem keeps only the value mark;
- a correct reason in other words is marked wrong, a known limit pinned as a test;
- text outside the grammar is never run.

## 7. The harness: reason-check

The models run outside pit, in a separate (private) repo, `pit-evals`. It holds an
[Inspect](https://inspect.aisi.org.uk/) task against a local pit server; the
harness refuses any host but a local one. pit stays a pure data layer: it serves
items and grades them, and knows nothing about prompts or models.

**The question:** standard maths evals score only the final answer. This one scores
the answer and the reason apart, and reports the **answer-getting rate**: right
value, wrong theorem. Being right for the wrong reason is the failure an
answer-only score cannot see.

**The items:** pit's `value_and_reason` geometry types, 13 problem types with 21
reason steps between them. Fresh seeds give items nobody has seen.

**The conditions:**
- reasons by menu or as free text;
- the figure sent as an image, or the text alone.

The text-only condition tests whether a model reads the picture. Some of pit's
figures are tested to be drawn to the values they print (section 2), so a model
could measure an angle instead of reasoning about it. An off-scale figure would
separate the two.

**The scorer only parses.** It reads the model's JSON reply and sends it to
`/api/grade`; every judgement of right and wrong is pit's. A reply with no readable
JSON still goes to pit as blank answers, so it scores zero instead of dropping out
of the denominator.

**The metrics, per reason step:**
- value rate and reason rate;
- answer-getting rate;
- wrong reason given a right value;
- answer-getting on the "clean" steps, where a wrong reason can only be the model's
  (see the limits below);
- the share of wrong reasons that named no theorem at all: the pool to hand-check
  for grader false negatives;
- parse rate.

**The harness is checked before any paid run.** A dry run on Inspect's mock
provider plays three scripted models with known results:
- an oracle: every answer right, answer-getting 0;
- an answer-getter: every value right, every reason wrong, answer-getting 1;
- the mock provider's default reply: no JSON, scores nothing.

It fails on any mismatch, in every condition. The checker is shown to go red on
known-wrong answers before its greens are trusted.

**Known limits, reported rather than hidden:**
- **More than one valid reason (8 of the 21 steps).** On these steps the memo shows
  a second route or the question asks for "reasons", but pit grades one theorem.
  They are reported apart from the clean 13.
- **Steps aren't independent.** Steps in one item share a figure and a stem, so the
  standard error is on per-item marks only.
- **Contamination isn't measured yet.** Comparing the exam's own numbers with
  fresh seeds is a planned second result.

## 8. Reason matching

A reason is graded against a closed set of accepted theorems, each with curated
wordings: the memo's shorthand, the statement from the DBE examination guidelines
(§4.1) and the names other curricula use (`content/reasons.py`). A reason earns its
mark when a wording of the expected theorem occurs in it as whole words, with case,
filler words, hyphens, symbol variants (∥, ⟂, Δ) and point labels ignored. It must
name no other theorem on the step's menu, so listing several theorems in the hope one
is accepted earns nothing. It is never fuzzy matching.

A miss is reported as either a different theorem or no recognised theorem at all, so
grader false negatives can be counted. The first free-text runs showed why this
matters: most reasons marked wrong were the right theorem stated in full, where the
accepted wordings held only the memo's shorthand. That was the grader, not the models.
Measuring the grader comes before reporting a model's score.

So the matcher was changed against a pinned corpus: 604 distinct free-text reasons from
those runs, each recorded with whether it earns the mark and which theorem it is read
as naming (`tests/snapshots/reason_corpus.json`). Exact matching passed 22 of them; the
current matcher passes 363, and every change moved reasons in one direction only. The
remaining misses that name the right theorem mostly add a second one, "angle sum of a
triangle", as a working step; a step that accepts a set of reasons is the planned fix.
