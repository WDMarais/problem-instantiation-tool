# Working in this repo (agents)

`README.md` has the layout, the quickstart and the dev tools; read it first. This
file is the working rules a fresh session (or a worktree) needs and would not find
in the code.

## Product stance

Check a feature against these before building it.

- **Operations, not topics.** The unit of practice, evidence and scheduling is a
  move in a problem's method (an operation), not a chapter or a whole question.
- **Five-minute snippets.** Students already have class, extra lessons and video
  explanations; what they lack is tracked work in short pieces. A unit of work
  finishes in about five minutes, starts with almost no setup, prefers taps to
  typing on a phone, gives feedback at once and ends with a clear "done".
- **Explain the units, link out for the rest** (a leaning, not a hard rule).
  Quick explanations at the level of a term or an operation are ours: the glossary
  layer (a term, its symbolic form, its graph) and bite-sized automaticity. Long
  topic-level teaching that ties those together already exists online; point to it
  rather than rewrite it.
- **Understanding over exam-gaming.** Variants may go past the source's exact case
  so students learn the point, not the paper. Edge cases come at their natural rate,
  never over-weighted.
- **Stateless is free, state is the product** (a direction, not settled).
  Generation, papers and class sets stay free; profiles, SRS and tailored papers are
  the paid side. Never write copy promising that the site is free.
- **Aggregates over individuals.** No third-party analytics. Anything that sends a
  student's answers or marks to the server is opt-in and anonymous, and the privacy
  text on `/help` changes first.

## Building a problem

- Start with `tools/dev/scaffold.py`; end with `tools/dev/finish.py`. Use the tools
  in `tools/dev/` rather than re-deriving their steps or rebuilding them in a
  scratch directory. If one is missing a step you keep repeating, extend it.
  Two tiers of check. A stream checks each step with `finish.py --quick` (lint,
  snapshot, the changed families' tests, last failures; aim for under 90 s), never
  the full suite or `--fast`, which turn into the whole suite once a diff touches
  shared code. The integrator merges a batch, then runs the plain `finish.py` (full
  suite) on main once, and the deploy checks below before a deploy. A break outside
  a stream's own families is found at the batch run; that is the trade.
- Templates register with `@registers(problem)`, predicates with
  `@in_scope_of(problem)`. Nothing is listed by hand in `generate.py`, and the
  compound snapshot's ids are derived. New tests import templates from their topic
  module (`worksheets.templates.<topic>`), not from `worksheets.generate`.
- Tests never trust the generator's answers: recompute them from what the card
  prints. The F1 predicate is written independently of the generator and exercised
  both ways.
- The memo shows the method, step by step; it is not just the answer.
- Exclude only ill-posed draws. Keep well-posed coincidences at their natural rate
  (the memo can name them), and don't clamp a parameter range for looks; constrain
  it only for a real consumer (a graph's viewport, a diagram's label room).
  Two changes to a family are the user's call: bringing in a new value type (for
  numbers, a wider set: N → Z → Q, then Q′ such as surds or π, then non-real; beyond
  numbers, a tuple, vector, interval, quantity with a unit, and so on) and changing how
  values are written on the card (fractions ↔ decimals, surds kept or evaluated). A
  rounding rule (3 sf, 2 dp) is neither; follow the source's. Work exactly and round
  only at the end, never ≈ midway.
- Papers are held to the real paper's numbers and marks (`tests/skeletons/`).
  A slot that stands in for the source's item says so in a `STAND-IN` comment.

## Code

- Python 3.11, run through `uv run`. In f-string expressions: no backslashes and no
  nested quotes of the same type.
- Fail loudly: raise a named exception (`class XError(...)` with a docstring), never
  return `None` or a sentinel for a failure.
- Refactors go in small behaviour-preserving steps, each checked: pin the current
  output (a characterization test or a dump) before touching code, and change
  behaviour only in a separate, deliberate step.
- Ruff runs in the pre-commit hook; lint through `finish.py`, which runs fix,
  format and check in the right order.
- Ask before adding a dependency or installing a tool. Ask, rather than hand-rolling
  something a standard tool does.

## The machine

- 7.8 GB of RAM. One heavy run at a time: never the full suite and the seed sweep
  together, and never stack a rerun on a slow run (suspect swap first).
- Run the full suite, the seed sweep and the pin check by hand only through
  `tools/dev/heavy.sh`, so they take the lock every worktree and `finish.py` share.
  Read progress in `var/heavy/latest.log`; never start a long run whose only output
  goes through `| tail`.
- `-n0` to debug one test (the suite otherwise runs in parallel under the memory
  budget in `tests/conftest.py`).
- Local servers: start them with `tools/dev/server.sh` and read the port from
  `var/server.port`; never assume one. Check listeners with `ss -ltn`; never
  `pkill -f`.
- Open files in the user's browser with `wslview <file>`.
- Leave `git stash` entries alone unless asked.

## Content and the corpus

- Past papers and memos live outside this repo (`~/coding-projects/nsc_papers`). Only
  numbers, tags and citations come in, never the exam's words or structure
  (`CorpusAnchor` is facts-only by design). Test docstrings say "numbers only".
- Grading follows the NSC memos' marks first; any weighting of our own is a later
  layer on top.

## Git and deploys

- Commit only when asked. One logical change per commit, with a message that says
  what and why.
- Never read, list or change `deploy/box.env` (it holds the box's settings); say
  what to edit and let the user do it.
- Deploys, and anything outward-facing (pushes, posts, fetches that publish), wait
  for the user's go-ahead. Before deploying a change to a served generator, run
  `uv run python -m worksheets.sweep_seeds paper sheet worksheet --pins --changed-since BASE`
  on its own, BASE being the last deployed commit: the seed sweep and the pin check
  in one pass, over only the papers the change can reach (`worksheets.change_gate`;
  anything it can't place sweeps every paper; sheets and worksheets are swept
  whole). Drop `--changed-since` (every paper, about 1½ hours, projected
  2026-12-16) when the gate says everything, when unsure of BASE, and at least
  weekly.
- Draft papers (`DRAFT_PAPERS`) are not served, so they can change freely; a served
  paper's seeds are links people hold, so changing what a seed draws is a decision.
  `tests/pins/` holds a hash of every served link (document, seed, question;
  seeds 1–50 one by one, the rest as one digest per 100 seeds, with the full
  table cached in `var/pins-full/`);
  the sweep's `--pins` (or `uv run python -m worksheets.pin_outputs check` alone)
  names what a change moved, and `pin_outputs accept` then writes what that check
  found (no second run; refused if the code changed since) once that is the change
  meant.
  The suite checks seeds 1–3 against them.
