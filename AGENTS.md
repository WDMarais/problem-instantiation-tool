# Working in this repo (agents)

`README.md` has the layout, the quickstart and the dev tools; read it first. This
file is the working rules a fresh session (or a worktree) needs and would not find
in the code.

## Building a problem

- Start with `tools/dev/scaffold.py`; end with `tools/dev/finish.py`. Use the tools
  in `tools/dev/` rather than re-deriving their steps or rebuilding them in a
  scratch directory. If one is missing a step you keep repeating, extend it.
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
  Bringing a new kind of number into a family (integers → fractions, surds,
  decimals) is the user's call; give exact values, not ≈.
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
- Ruff (`E`/`F`/`I`, line length 88) runs in the pre-commit hook. `finish.py` lints
  changed files in the right order (fix, format, check).
- Ask before adding a dependency or installing a tool. Ask, rather than hand-rolling
  something a standard tool does.

## The machine

- 7.8 GB of RAM. One heavy run at a time: never the full suite and the seed sweep
  together, and never stack a rerun on a slow run (suspect swap first).
  `finish.py`'s suite and browser steps take a lock shared by every worktree
  (`heavy.lock` in git's common directory); run the full suite or the seed sweep
  by hand through `tools/dev/heavy.sh` so it takes the same lock. It also logs the
  run to `var/heavy/latest.log`: read progress there, and never start a long run
  whose only output goes through `| tail`.
- The suite runs in parallel (`-n auto --dist worksteal`) under a memory budget
  (`tests/conftest.py`); `-n0` to debug one test.
- Local servers: `tools/dev/server.sh` picks a free port in 8790–8799 per checkout;
  never assume a port. Check listeners with `ss -ltn`; never `pkill -f`.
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
  `uv run python -m worksheets.sweep_seeds paper sheet` (about 2½ hours as of 2026-11-27) on its
  own.
- Draft papers (`DRAFT_PAPERS`) are not served, so they can change freely; a served
  paper's seeds are links people hold, so changing what a seed draws is a decision.
  `tests/pins/` holds a hash of every served link (document, seed, question);
  `uv run python -m worksheets.pin_outputs check` (about 65 minutes) names what a
  change moved, and `--accept` rewrites the pins once that is the change meant.
  The suite checks seeds 1–3 against them.
