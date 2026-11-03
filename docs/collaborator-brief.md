# Working with the problem library

This is an open brief. It says what the system is, how to get at it, the questions
we care about and the ground rules, then leaves the choice of what to build to you.
A list of directions we would welcome is below, but it is a menu, not an
assignment. If you see something better, do that, and tell us early what you are
going for.

## What the thing is

We generate South African NSC-style maths problems (Grades 10–12, aimed at the
final exams). There is a library of about 150 **problem types**. Each is written by
hand, once: what it gives, what it asks, the method, and the logic that writes a
worked memo. What is decided fresh each time is the **values**, drawn from a seed.
So every student in a class can get the same question with their own numbers and a
memo that matches them. Peer help then has to pass on the method, because the
answer is no use to the person next to you.

Types combine into **compounds** (several parts over one shared stem or diagram),
and compounds into whole exam papers held to the real papers' marks. Under that
sits a newer layer: a type's method written as a sequence of **moves** (named
operations, each with its inputs and results) that can be replayed. That lets us
check a student's working move by move, with follow-through credit after an
earlier slip, rather than only the final answer.

The longer aim is a drill-first tool. It should be small steps, practised until
they are automatic, with the bookkeeping (what to revise and when) carried by the
tool rather than by willpower.

The site is at <https://beta.chunkingtools.com/>. Clicking through a few papers and
their memos is the fastest way in.

## Getting at it

Base: `https://beta.chunkingtools.com/api`. Use `beta.`, not `demo.`: the redirect
from `demo.` drops the token header. Everything is GET and JSON, and every request
carries your token:

```
Authorization: Bearer <your token>
```

- `GET /problems`: the library. For each type, its id, marks, sub-parts, whether it
  has a diagram, and which exam papers use it.
- `GET /variants/{problem_id}?seeds=1-200`: one type across many seeds. You get the
  question (LaTeX, unrendered), the drawn values, marks and parts. Add `memo=1` for
  our worked memo and `diagrams=1` for the SVG figures. Seeds can be `1-50`,
  `3,9,40` or a mix, with at most 200 a request.

`problem_id` + `seed` always rebuilds the same variant, so anything you find is
reproducible exactly. Nothing is stored; each variant is generated live from the
code the site runs. The audit brief, sent alongside this one, has the field-level
detail.

**Planned, not live yet:** a type's move-by-move model (`/models`), checking a
sequence of entered moves against it (`/check`), the catalogue of operations
(`/ops`), and the unpublished draft papers behind a flag. The API grows with what
you need. If an endpoint would unblock you, ask for it.

## Directions we'd welcome

In no particular order:

- **Audit at scale.** Do the types really vary, and are the memos right at the
  edges of the draw? This is the ready-made project, with its own brief
  (sent alongside).
- **An interaction surface.** Prototype how a student would enter working on one
  family, move by move, once `/models` and `/check` exist.
- **Error diagnosis.** Take worked solutions with a planted slip, a conceptual
  mistake, or a correct follow-through after an earlier error. Can a model find the
  error, judge the follow-through, say how sure it is and give a bounded hint? Score
  the diagnosis objectively and judge the hint separately.
- **Recognition cards.** Generate "which family is this?" cards from the variants.
  Recognising the shape of a problem is a skill of its own, separate from solving
  it.
- **Simulated students.** Simulate learners over the skill graph to estimate how
  big a daily session should be.
- **Translation drafting.** Draft Afrikaans (and other languages) with an LLM,
  checked against the exam authority's own terminology, for a human to review.
- **A tool survey.** Look at Math Academy, GeoGebra, Desmos Activity Builder, Khan
  Academy, WaniKani and similar. Say what each does, and pick one idea from each
  that would suit a drill-first design.
- **Tutor authoring.** Can a tutor state a real need with the existing families plus
  a preview/edit/approve step, with less preparation than they spend now? Record
  where the current API can express it and where it can't.

## What's useful back

- Findings we can reproduce: `problem_id`, `seed`, the part, what you expected and
  what you got.
- Prototypes and pipelines we can run or adopt. Code in a repo is fine, and so is a
  notebook.
- Short write-ups. Say what you tried, what happened and how confident you are.
  Negative results count.
- A systemic finding ("every draw where X happens breaks Y") beats a pile of
  instances.

## Ground rules

- **No exam text.** Past papers are the yardstick, but we only take numbers, marks
  and citations from them, never their wording. Please do the same in anything you
  send back.
- **The box is small,** and real readers use it too.
  - Requests: 30 a minute (one every two seconds, with a burst), counted per IP
    address. Past that you get `429`.
  - At most two API requests run at once across everyone with a token, so send
    yours one after another. A third gets `503` "the box is full": wait and retry.
  - A big request can take up to two minutes.
  - If you need more, ask; we'd rather raise a limit deliberately.
- **Keep it private.** The site isn't indexed. Don't share the URL or your token.
  The token only says the requests are yours and lets us revoke it. There's no
  account, and nothing is stored about you.
