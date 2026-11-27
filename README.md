# problem-instantiation-tool

A generic engine that sits between **content definitions** and downstream
**consumers** (spaced-repetition, PDF worksheets, practice mode, Manim, MCP/agent
tooling). It instantiates a problem from a spec — fresh, seeded, or reconstructed
from stored params — and rates submitted answers. It is a **pure data layer**: no
rendering, no input parsing, no presentation concerns live in the engine.

Primary consumer is `nsc_papers` (South African NSC / CAPS maths); `cq` (Chinese
vocabulary cards) is a second consumer kept in view as a cross-domain check.

## Layout

| Path | What it is |
|---|---|
| `problem_instantiation_tool/` | The engine (pure data). `schemas.py` (`Problem`, `ProblemInstance`, attempts), `engine.py` (`instantiate` / `rate`), `verifier.py` (verifier kinds: mcq, exact/numeric/symbolic/set equality, self-graded), `registry.py`, `normalizers/`, `exceptions.py`. |
| `content/` | Content definitions. `problems/` — per-topic `Problem`s and acquisition-sheet entry points; `generators/` — acquisition-sheet builders producing `SheetData`; `sheet.py` — the sheet dataclasses; `renderers/a4.py` — A4 HTML renderer. |
| `render/` | Figures → SVG (presentation, kept out of the engine). `graph.py` (trig curves), `geometry.py` (`GeometryFigure` for Euclidean figures), demo/acquisition-sheet scripts. See `render/DESIGN.md`. |
| `content/scope_predicates.py` | One F1 predicate per problem: an independent check that a draw is well-posed and in syllabus scope, registered with `@in_scope_of(problem)`. |
| `worksheets/templates/` | Per-topic templates turning an instance into a `ProblemCard` (instruction, memo steps, figure; sub-parts for a compound). Each registers itself with `@registers(problem)`. |
| `worksheets/generate.py` | Collects the registered templates into `PROBLEMS` and assembles worksheets. |
| `worksheets/paper.py` | Variable NSC papers: a `PaperSpec` of `PaperSlot`s per sitting, held to the real paper's numbers and marks (`tests/skeletons/`). Served papers in `PAPERS`, ones being filled in in `DRAFT_PAPERS`. |
| `worksheets/audit_marks.py`, `audit_hand_marks.py` | The hollow-marks audits: engine marks that pay for SymPy's work, and a reviewed verdict on every hand-marked share. |
| `worksheets/sweep_seeds.py` | Generates every page the site can serve, at every seed, to find hangs and failures before a deploy. |
| `corpus/` | Reports over the tagged past papers in `docs/corpus-tags/` (`docs/corpus-funnel.md`): `funnel` (ops, recurrence), `coverage` (what the library can already set), `boundary` (against CAPS and the Examination Guidelines). |
| `demo/` | The demo site: a FastAPI app that generates acquisition sheets and papers live, one variant per seed, behind a small picker UI; a class set puts four students' variants side by side. |
| `deploy/` | The production box (see `deploy/README.md`). |
| `tools/dev/` | Development conveniences: scaffold a new problem, finish a build, screenshots, the local server. See below. |
| `tests/` | The behavioural test harness (red tests derived from `spec.md`). |
| `main.py` | Smoke test exercising the engine against real content. |

## Quickstart

Uses [uv](https://docs.astral.sh/uv/).

```bash
uv sync                                   # create .venv, install deps
uv run pytest                             # run the test suite
uv run python main.py                     # engine smoke test
uv run python worksheets/generate.py 10   # -> worksheet.html
uv run python -m worksheets.paper --paper 2025_mj_p1 --seed 4   # -> paper.html
```

Render previews (output HTML is git-ignored):

```bash
uv run python render/geometry_demo.py                    # figure variety
uv run python render/acquisition_triangle_angle_sum.py   # acquisition sheet
uv run python render/acquisition_parallel_line_angles.py # acquisition sheet
```

Demo site (sheets and papers generated live; needs Deno for the maths):

```bash
uv run uvicorn demo.app:app --reload     # -> http://127.0.0.1:8000/
```

## Development

Lint and format with [ruff](https://docs.astral.sh/ruff/) (rules `E`/`F`/`I`,
line length 88):

```bash
uv run ruff check .          # lint
uv run ruff format .         # format
```

A pre-commit hook (`.githooks/pre-commit`) runs both on staged Python files and
blocks the commit on any violation. Activate it once per clone:

```bash
git config core.hooksPath .githooks
```

Bypass a single commit with `git commit --no-verify`.

### Adding a problem

```bash
uv run python tools/dev/scaffold.py my_problem --topic trigonometry \
    --source "2026 May/June P2" --question 5.1.2 --marks 8 \
    [--parts key:marks ...] [--paper 2026_mj_p2]
```

writes `content/problems/my_problem.py`, a template stub in
`worksheets/templates/trigonometry.py`, a predicate stub in
`content/scope_predicates.py` and `tests/test_my_problem.py`, all registered and
all raising `NotImplementedError` until written. With `--parts` it is a compound:
one sub-part and one tagged verifier step per part. It prints the `PaperSlot` to
paste into `worksheets/paper.py`. Then:

1. Write the generator, the template (memo steps are the method, shown), the F1
   predicate (independent of the generator) and the tests (answers recomputed, never
   trusted from the draw; the predicate exercised both ways).
2. Paste the slot. A hand-marked share needs a `Verdict` in
   `worksheets/audit_hand_marks.py` and the mark count in
   `tests/test_audit_hand_marks.py`.
3. `uv run python tools/dev/finish.py [--paper 2026_mj_p2 --q 5]` — lints the
   changed files, records the new compound's snapshot, runs its tests and the full
   suite, prints coverage, and with `--paper` checks KaTeX and writes a review page of
   question and memo screenshots to `var/review/<paper>/index.html`. It stops at the
   first failure and doesn't commit.

### Dev tools

| Tool | What it does |
|---|---|
| `tools/dev/scaffold.py` | A new problem's stubs, wired in (above). |
| `tools/dev/finish.py` | Everything after the design work on a build (above). |
| `tools/dev/server.sh [stop]` | (Re)starts this checkout's demo server with draft papers shown. It takes the first free port in 8790–8799 and records it in `var/server.port`, so each worktree runs its own. |
| `tools/dev/devport.py free\|current` | The port helper the others use. |
| `tools/dev/katex_check.sh PAPER [SEEDS]` | Counts KaTeX errors on a paper from this checkout's server. |
| `tools/dev/shot.py` | Screenshots of a question, a label, a memo row or a figure (Playwright). |
| `tools/dev/turns.py` | Tool calls by kind per commit from an agent transcript: how much of a build was mechanical. |

The full suite and the browser steps take `heavy.lock` in git's common directory,
which every worktree shares, so sessions on one machine queue rather than run them
side by side. Run a heavy command by hand through the same lock with
`tools/dev/heavy.sh` (e.g. `tools/dev/heavy.sh uv run pytest -q`).

Before deploying a change to a served generator, run the seed sweep
(`uv run python -m worksheets.sweep_seeds paper sheet`, about 2½ hours on 4 workers as of 2026-11-27).

## Design docs

- `spec.md` — behavioural spec; the source of truth for *intent*.
- `ARCHITECTURE.md` — design decisions, derived from the spec and tests.
- `render/DESIGN.md` — the rendering layer (Cartesian vs. Euclidean split,
  display-only rule, acquisition-vs-drill figures).
