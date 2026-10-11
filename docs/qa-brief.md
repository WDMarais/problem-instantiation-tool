# Gig brief — human acceptance QA on generated worksheets and papers

**What this is:** paid acceptance checking of generated output on two fronts — does it
*look* like a real exam question and render correctly, and **is the memo right**: correct
answer, steps that follow, sensible rounding. No programming, no install: it all happens
in a browser. The value is a careful, dogged eye and Grade-12 maths.

**Where the work is:** <https://beta.chunkingtools.com/> — pick a sheet or a paper and it
is generated for you on the spot. Please don't share the link on.

---

## The split — what you check vs what a script checks

| Layer | Who | Examples |
|---|---|---|
| **Structural** | a **script** (the gate) | marks reconcile against each generator's own total; every paper builds without warnings; schema valid |
| **Perceptual / presentational** | **you** | does it look like a real question; does it render right; is anything visually broken or ambiguous |
| **Math-semantic** | **you**; disputes come back to us | is the memo's answer right; do the steps follow; is the rounding sane |

The structural gate exists and runs before anything is deployed (a ~2 000-test suite,
including a mark-reconciliation rule that refuses a paper whose slot marks disagree with
the generator's own total without that gap being declared). So you only ever see output
that already passed it — nobody is paying a human to add up marks.

---

## The fence

**You flag; you don't fix, and you don't have to be certain.** An answer you believe is
wrong, a step you can't follow, and a step you merely find odd are all worth logging —
say which of the three it is. A flag that turns out to be fine costs a minute; a wrong
memo that ships costs a student an afternoon.

Two things to stay off:

- **Don't rewrite the maths.** Don't supply a corrected memo unless it's quick and you're
  confident; "the answer should be x = −3, not x = 3" is welcome, a rewritten solution is
  not what we're paying for.
- **Don't argue with the method.** A memo may take a longer route than you would. That is
  only a finding if the route is *wrong*, or is one no NSC memo would use.

---

## The seed is the bug report

Every page is generated fresh, but the address names the variant. Open a paper and the
URL becomes something like:

    https://beta.chunkingtools.com/paper/2025_mj_p1?seed=4173

That `seed=4173` is the whole variant. Given it, we get the *identical* page back — same
numbers, same memo, same layout. The **"Something wrong here?"** button in the corner of
every page sends it for you, along with the question number and your line about what's
wrong, so the usual way to report something is to press that and type. If you log an
issue anywhere else instead — because it needs a screenshot, say — **copy the address bar
with it**; a report without the variant is much weaker than one with it. (Reload gives
you the same page; for a different one, go back to the front page and pick again, or edit
the seed to any number from 1 to 9999.)

Two views are worth knowing:

- **A document** (`/paper/…`, `/sheet/…`) — one student's paper or worksheet, with its
  memo. This is the main thing to check.
- **A class set** (`/classset/paper/…`) — four students side by side, same questions,
  different numbers. Useful for one specific check below: whether the four columns are
  *too alike*.

## What's there to check

| | |
|---|---|
| **Papers** | `2025_mj_p1` and `2025_mj_p2` — full 150-mark practice papers shaped after the 2025 May/June pair |
| **Worksheets** | the linear-equation ladder and two function sheets — short, single-topic acquisition sheets |

The two papers are the priority: they are the output that has to survive comparison with
a real one.

## What to look for (perceptual / structural only)

- **Shape mismatch** against the real paper: a question laid out unlike anything in a real
  paper, a weird mark distribution, a question that reads as though a part is missing.
- **Rendering problems:** broken maths formatting, symbols that didn't come out, text
  overlapping or running off the page, raw code or markup showing through, a diagram that
  is missing, cut off, or has labels sitting on top of each other or off the figure.
- **Surface implausibility:** a question phrased in a way no real exam would, obviously
  silly numbers (a 340-year loan, a −2 m length, an angle of 0°), a duplicated or empty
  question, an answer of an unexpected shape (a screenful of decimals where the paper
  would want a neat value).
- **Too little variation** (class-set view): four students whose questions differ so
  little that copying the neighbour's answer would work, or a value that is visibly the
  same for all four when it ought to differ.
- **Interaction breakage:** a page that errors, a link or button that does nothing, a page
  that takes absurdly long.

## What to look for in the memo

The memo is the last section of a paper, one row per question. Work a question yourself
first, *then* read its memo — an answer you've already committed to is much better at
catching a wrong one than an answer you read first.

- **The answer is wrong.** The headline one. Say what you got.
- **A step doesn't follow** from the one above it: a sign that flips for no reason, a term
  that appears or vanishes, a substitution into the wrong place.
- **The answer doesn't answer the question**: the question asks for the length, the memo
  gives the square of it; it asks for two roots and only one is listed; it asks for a
  range and the memo gives a single value.
- **Rounding.** This is the one to be fussy about:
  - the question says "correct to two decimal places" and the memo gives three, or one;
  - a rounded value is carried into the next step and the final answer drifts;
  - a value that should be exact (a surd, a fraction, an exact root) is given as a
    decimal, or the other way round;
  - money that isn't to the cent, an angle to a ridiculous precision, a number of people
    or terms that isn't a whole number.
- **Rejected roots.** A quadratic with an inadmissible root (a negative length, a value
  outside the domain, an extraneous root from squaring) should say the root was rejected
  and why. Silently keeping both, or silently dropping one, is a finding.
- **Missing units, degrees, or notation**: cm vs cm², a bare number where the paper wants
  R or °, a set answer written as a list.
- **A memo that gives away nothing**: a single line where a 4-mark question needs working.

**A green "auto" badge doesn't mean the memo has been checked by a human.** It means the
engine can mark a student's attempt at that part automatically — it compares the student
against the same memo you're reading. So auto rows are exactly as worth checking as
manual ones.

Everything above is a *presentation* judgment, which is exactly the judgment we want a
human for. Reload-with-a-new-seed a few times on any question that looks suspect: if it
only misbehaves on one seed, say so — that is a more valuable report, not a less valuable
one.

## Workflow

1. Open a generated paper alongside a **real past paper as the gold reference** (we'll
   send the matching one, or use DBE's own PDF).
2. Read the questions first, side by side with the real paper, looking for the
   presentation problems above.
3. Then work the questions — pen and paper, calculator, as a candidate would — and only
   afterwards read the memo section and compare.
4. Log each issue with the **"Something wrong here?"** button in the corner of the page:
   it already knows which document and which variant you are on, so you only type the
   question number and a line about what's wrong (for a maths finding, what you got
   instead). Use the shared log as well for anything needing a screenshot.
5. Every twenty minutes or so, open a fresh seed rather than staring at one paper — most
   problems only appear on some variants.

You will not finish a 150-mark paper in a session, and you're not meant to. A slow,
complete pass over eight questions beats a skim over all of them.

## Definition of done (per pass)

- A time-boxed pass completed over an agreed range of questions.
- A log with each issue: URL + question number + screenshot + a one-line description
  (plus your own answer, where it's a maths finding).
- A closing line on how far you got, so the next pass can start there.

---

## Pay

- **Rate:** time-boxed hourly, **R100/hr** (QA output is exploratory — we pay for a
  thorough pass, *not* per bug, which would just reward noise).
- **Shape:** scoped sessions, e.g. "a 2-hour pass over P1 questions 1–5." Time-boxed so it
  can't sprawl.

---

## Context, if you want it

The site draws on a library of about 150 problem types. Each one is **written by hand,
once**: its shape, what it gives and asks, the method, and the logic that produces the
memo. None of that is improvised at the moment you load the page. What *is* decided at
that moment is the **values** — each request draws a fresh set, and the memo is then
computed from those same values rather than transcribed. So two students get the same
question and a different arithmetic path through it.

That's why a single finding is worth more than it looks: a mistake in a problem type is a
mistake in every variant of it, on every seed, forever, and a mistake in the memo logic
ships a wrong answer to everyone who ever draws that question. You are checking the type,
through one of its instances.

The other half of the job exists because a problem type can be mathematically correct and
still produce something that doesn't *look* like an exam question on a particular draw —
numbers that land badly, an answer that comes out degenerate, a layout that only breaks
at certain values. No amount of testing the logic catches that; only a person reading the
page does.
