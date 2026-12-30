# problem-instantiation-tool (pit)

pit generates South African NSC Grade 12 maths problems with verified answers and
worked memos. Each problem type is written once, by hand: its shape, what it gives,
what it asks, and the method. A seed draws the values, so one type yields as many
variants as there are seeds. The same `problem_id` + `seed` always rebuilds the same
variant, with a memo for exactly those numbers.

On top of the problem library sit whole papers held to the real NSC papers' numbers
and marks, a public site (https://beta.chunkingtools.com/), a JSON API, and a
spaced-repetition prototype that schedules individual operations rather than whole
questions.

Three ideas run through the code:

- **The engine is a pure data layer.** `problem_instantiation_tool/` instantiates a
  problem and rates an attempt. It imports nothing from content, worksheets, the site
  or the SRS: no rendering, no input parsing, no presentation.
- **Answers are checked, never trusted.** Tests recompute every answer from what the
  card prints. Each problem has an independent in-scope predicate (F1) that rejects
  ill-posed draws, exercised both ways. Graders follow the NSC memos' marks, step by
  step.
- **The method is data.** A problem's model (`model.py`) holds its givens and, per
  ask, the method as a list of `Move`s (an operation, what it reads, what it yields).
  The memo, per-move evidence and the SRS all read from that.

`AGENTS.md` holds the working rules for agents (and humans) changing the code; read it
after this file.

## Spec, instance, grade

One problem type, one seed, one graded attempt. Run it with `uv run python` from the
repo root:

```python
import sympy as sp

from content.problems.quadratic_roots import problem
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

engine = Engine(registry=InMemoryRegistry({problem.id: problem}))
inst = engine.instantiate(problem.id, seed=7)  # same seed, same variant, always
print(inst.params)
# {'root1': 0, 'root2': -6, 'leading_coeff': 2, 'b': 12, 'c': 0, ...}
# i.e. solve 2x^2 + 12x = 0

x = sp.Symbol("x")
attempt = SolutionAttempt(steps=[
    SubmittedStep(value=2 * x * (x + 6)),  # step 1: factorise
    SubmittedStep(value={0, 6}),           # step 2: the roots, with a sign slip
])
rating = inst.verifier.rate(attempt)
for step in rating.steps:
    print(step.index, step.mistake_type.value, step.marks_awarded, "/", step.marks_possible)
# 0 correct 1 / 1
# 1 computation_error 1 / 2
print(rating.marks_awarded, "/", rating.marks_possible)
# 2 / 3
```

The factorisation earns its mark, the root that's right earns one of the two root
marks, and the slip is located and named. Answer-only grading would have said "wrong".

## Beyond NSC maths: why this matters for evals

The engine was built for a tutoring product, but its properties are the ones an
evaluation needs:

- **Deterministic ground truth.** An item is `(problem_id, seed)`, rebuilt exactly
  every time. The answer comes from the generator, and tests work it out again,
  independently, from the printed question, rather than trusting a stored answer
  key.
- **Fresh items on demand.** A hand-specified type yields a new variant per seed, so
  a model can be tested on numbers no one has seen. The current library's types follow
  NSC exam questions, which are public; that's a product choice, not something the
  engine requires. A type can just as well be written to match no published question,
  which takes contamination of the type off the table too. Where a family carries a
  `CorpusAnchor` (the real exam's numbers), the exam's own item and fresh seeds can be
  compared directly.
- **Specification, instantiation and grading are separate.** The engine imports nothing
  from the content (see the three ideas above), so a family is a spec the engine
  instantiates and a verifier chain the engine applies. Neither knows about prompts,
  rendering or the model being tested.
- **Method-level scoring, not answer-only.** Marks are per step, as the NSC memos award
  them. Geometry steps grade a value and a reason separately (`value_and_reason`, with
  a closed set of accepted reasons), so "right answer, wrong reason" is measurable. The
  verifier also supports carry-forward marks: a step marked against the student's own
  earlier result.
- **Validity checks on the generator itself.** F1 predicates reject ill-posed draws,
  the seed sweep builds every servable page, and pins hash every served link, so a
  change to what an item asks shows up as a named diff.

An external harness grades through the API: `GET /api/answer_format/{id}` says what an
answer looks like, and `POST /api/grade` rates it step by step. `docs/tour.md` covers
one such harness (reason-check).

## Quickstart

Uses [uv](https://docs.astral.sh/uv/). The site's maths rendering needs
[Deno](https://deno.com/) (KaTeX runs server-side).

```bash
uv sync                                    # create .venv, install deps
git config core.hooksPath .githooks        # once per clone: ruff on commit
uv run python main.py                      # engine smoke test
uv run python -m worksheets.paper --paper 2025_mj_p1 --seed 4   # -> paper.html
tools/dev/server.sh                        # local site; port in var/server.port
```

Tests run in parallel under a memory budget. Run targeted tests directly, and the full
suite through the shared lock (it takes about 15 minutes):

```bash
uv run pytest tests/test_verifier_value_and_reason.py   # one file
tools/dev/heavy.sh uv run pytest -q                     # the full suite
```

## The API

`demo/api.py` serves the library as JSON. Access is a bearer token per person, listed
in `PIT_API_TOKENS` as `name:token` pairs.

| Route | What it returns |
|---|---|
| `GET /api/problems` | The catalogue: every problem id with its marks, parts, whether it has a diagram, and which paper slots use it. |
| `GET /api/variants/{problem_id}?seeds=1-200` | One variant per seed: instruction, display maths, params, marks per part. `memo=1` adds the worked memo, `diagrams=1` the SVG. |
| `GET /api/answer_format/{problem_id}` | The structured answer the grader takes: one entry per marked step, with a reason menu where a step asks for one. |
| `POST /api/grade` | Grades an answer for a problem id and seed: marks per step, mistake type, the value/reason split, which theorem a reason named, and carry-forward marks. |

`docs/collaborator-brief.md` is the guide for someone calling it; `docs/api-brief.md`
is the brief for auditing the library at scale with it.

## Layout

| Path | What it is |
|---|---|
| `problem_instantiation_tool/` | The engine. `engine.py` (`instantiate` / `rate`), `schemas.py` (`Problem`, `ProblemInstance`, attempts, `CorpusAnchor`), `verifier.py` (verifier kinds: exact/numeric/symbolic/set equality, MCQ, `value_and_reason`, carry-forward), `model.py` (`ProblemModel`, `Move`, `Ask`), `evidence.py` (what an attempt says about each skill), `scope.py` (the F1 harness), `registry.py`, `normalizers/`, `exceptions.py`. |
| `content/problems/` | One module per problem family: generator, verifier spec, method. |
| `content/scope/` | One F1 predicate per problem, in a module per family (`content/scope/<family>.py`), registered with `@in_scope_of(problem)`; `content/scope_predicates.py` imports them all. |
| `content/generators/`, `sheet.py`, `renderers/` | Acquisition sheets (short drills on one move) and their A4 renderer. |
| `worksheets/templates/` | Per-topic templates turning an instance into a `ProblemCard`: instruction, memo steps, figure, sub-parts for a compound. Each registers itself with `@registers(problem)`. |
| `worksheets/generate.py` | Collects the registered templates into `PROBLEMS` (about 270) and assembles worksheets. |
| `worksheets/paper.py` | Papers: a `PaperSpec` of `PaperSlot`s per sitting, held to the real paper (`tests/skeletons/`). Served papers in `PAPERS` (2023–2026, ten so far); ones being built in `DRAFT_PAPERS`. |
| `worksheets/audit_marks.py`, `audit_hand_marks.py` | Mark audits: engine marks that only pay for SymPy's work, and a reviewed verdict on every hand-marked share. |
| `worksheets/sweep_seeds.py`, `pin_outputs.py` | Pre-deploy checks: every servable page at every seed; a hash per served link (`tests/pins/`). |
| `worksheets/change_gate.py BASE [--why]` | Which served papers a change since commit `BASE` can reach (import graph, down to the template functions each paper's problems use); anything it can't place is every paper. `sweep_seeds --changed-since BASE` sweeps just those. |
| `render/` | Figures to SVG: graphs, Euclidean geometry, Venn, box-and-whisker, 3D scenes. See `render/DESIGN.md`. |
| `srs/` | Spaced-repetition prototype: skills are qualified operations, scheduled with FSRS from the evidence ledger and served as (problem, ask) items at fresh seeds. See `docs/ops-srs/design.md`. |
| `corpus/` | Reports over the tagged past papers in `docs/corpus-tags/`: `funnel` (operations, recurrence), `coverage` (what the library can set), `boundary` (against CAPS and the Examination Guidelines). Numbers and tags only, never the exam's words. |
| `demo/` | The site: a FastAPI app (`app.py`) that builds sheets, papers and class sets live, one variant per seed, plus the JSON API (`api.py`). |
| `accounts/` | Saved profiles behind an emailed login and a parent's yes; its pages are `demo/me.py`. Off unless `PIT_ACCOUNTS=local` is set, which is for a developer's machine only (mail goes to `var/accounts/mail/`). `accounts/backup.py` makes and restores encrypted backups; it needs the `age` program. See `docs/accounts-threat-model.md`. |
| `deploy/` | The production box. See `deploy/README.md`. |
| `tools/dev/` | Development tools (below). |
| `tests/` | The test suite (about 6,000 tests), skeletons of the real papers, and pins. |
| `docs/` | Design notes, briefs, past-paper coverage and corpus tags (below). |

---

# Working on the code

## Adding a problem

```bash
uv run python tools/dev/scaffold.py my_problem --topic trigonometry \
    --source "2026 May/June P2" --question 5.1.2 --marks 8 \
    [--parts key:marks ...] [--paper 2026_mj_p2]
```

This writes `content/problems/my_problem.py`, a template stub in
`worksheets/templates/trigonometry.py`, a predicate stub in
`content/scope/my_problem.py` and `tests/test_my_problem.py`. All are registered and
all raise `NotImplementedError` until written. With `--parts` it is a compound: one
sub-part and one tagged verifier step per part. It prints the `PaperSlot` to paste
into `worksheets/paper.py`. Then:

1. Write the generator, the template (memo steps show the method), the F1 predicate
   (independent of the generator) and the tests (answers recomputed from the card; the
   predicate exercised both ways).
2. Paste the slot. A hand-marked share needs a `Verdict` in
   `worksheets/audit_hand_marks.py` and the mark count in
   `tests/test_audit_hand_marks.py`.
3. `uv run python tools/dev/finish.py [--paper 2026_mj_p2 --q 5]` lints the changed
   files, records a new compound's snapshot, runs its tests and the full suite, prints
   coverage, and with `--paper` checks KaTeX and writes a review page of question and
   memo screenshots to `var/review/<paper>/index.html`. It stops at the first failure
   and doesn't commit.

## Dev tools

| Tool | What it does |
|---|---|
| `tools/dev/scaffold.py` | A new problem's stubs, wired in (above). |
| `tools/dev/finish.py` | Everything after the design work on a build (above). |
| `tools/dev/heavy.sh CMD` | Runs a heavy command (full suite, sweep, pin check) under `heavy.lock`, shared by every worktree, and logs it to `var/heavy/latest.log`. |
| `tools/dev/page_profile.py` | Where a paper page's time goes (generation, KaTeX, route HTML, pin hash), and how often TeX strings repeat. Heavy if it runs past a minute: through `heavy.sh`. |
| `tools/dev/heavylock.py status` | Who holds `heavy.lock` (worktree, branch, command, pid, since when) and when it should be free, from the last successful run of the same command. A run that has to wait prints the same. |
| `tools/dev/server.sh [stop]` | (Re)starts this checkout's site with draft papers shown, on the first free port in 8790–8799 (`var/server.port`), so each worktree runs its own. |
| `tools/dev/devport.py free\|current` | The port helper the others use. |
| `tools/dev/katex_check.sh PAPER [SEEDS]` | Counts KaTeX errors on a paper from this checkout's server. |
| `tools/dev/shot.py` | Screenshots of a question, memo row, figure or page, at phone widths and in dark mode (Playwright). |
| `tools/dev/turns.py` | Tool calls by kind per commit from an agent transcript: how much of a build was mechanical. |
| `tools/dev/cards.py ready\|claim N\|reviews N\|graph --as LOGIN` | Cards on the local Forgejo, through `tea api`: the ready ones (open, unassigned, unclaimed, blockers closed); a race-safe claim (earliest claim comment wins, only the winner assigns, a loser yields and exits 1); a PR's review bodies and inline comments, which `tea pr N` hides; `graph [--out SVG]`, the whole card DAG as an SVG (`var/cards/graph.svg`), each card coloured done / in progress / ready / blocked, with an arrow from each dependency and the PR that closed it. |

Lint and format with [ruff](https://docs.astral.sh/ruff/) (`E`/`F`/`I`, line length
88). The pre-commit hook runs both on staged files; `finish.py` runs them in the right
order.

Before deploying a change to a served generator, run the seed sweep with the pin
check in the same pass (`tools/dev/heavy.sh uv run python -m worksheets.sweep_seeds
paper sheet --pins`, about 1½ hours). See `AGENTS.md` for when it is needed.

## Docs

Current:

- `AGENTS.md`: working rules for changing the code.
- `render/DESIGN.md`: the rendering layer (Cartesian vs Euclidean, display-only rule).
- `docs/ops-srs/design.md`: what one review item is, what counts as evidence, how
  evidence becomes a day's route.
- `docs/corpus-funnel.md`, `docs/corpus-tags/`, `docs/past-paper-coverage/`: the past
  papers as numbers and tags, and what the library covers of each.
- `docs/collaborator-brief.md`, `docs/api-brief.md`, `docs/qa-brief.md`: briefs for
  people working with the library from outside.
- `deploy/README.md`: the box.

History, in `docs/history/` (kept for the reasoning; the code and tests are the
current truth):

- `spec.md`, `ARCHITECTURE.md`: the original behavioural spec and architecture
  (May 2026), written before the first code. `case-interview-prompt.md` and
  `case-interview-prompt-mvp.md` are the prompts that set up the spec interviews.
- `mvp-scope.md`, `family-build-specs.md`, `finance-family-spec.md`,
  `reason-verifier-spec.md`, `corpus-crosswalk.md` (superseded by
  `docs/past-paper-coverage/`), `INCOMING.md`: planning notes from the build-up,
  July to October 2026. `docs/generalisation-checkpoint.md` is from the same time.

## License

Source-available, not open source ([LICENSE.md](LICENSE.md)). Anyone may read the
code. An individual may use, change and run it for their own work, paid tutoring of
their own students included. Use by or for an organisation (a school, university or
tutoring company), or offering it to others as a product or service, needs
permission: hello@chunkingtools.com.
