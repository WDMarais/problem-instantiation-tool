# Auditing the problem library at scale

This is a brief for someone pointing a pipeline at our maths-problem generators. It
assumes you will write code against a JSON endpoint rather than read pages, and that
an LLM will do most of the reading. If you would rather work by eye, there is a
separate brief for that (`qa-brief.md`) and a site at
<https://beta.chunkingtools.com/>.

## What the thing is

We generate South African NSC-style maths problems. There is a library of about 150
**problem types**. Each type is written by hand, once: its shape, what it gives and
what it asks, the method, and the logic that produces the worked memo. None of that
is improvised. What *is* decided fresh, every time a problem is asked for, is the
**values** — the coefficients, the points, the rates — drawn from a seed.

So a "variant" is one draw of one type. Two students get the same question and the
same method with different numbers, and each gets a memo matching their own numbers.

That design is the thing worth auditing. Hand-authoring a type once and drawing its
values is only as good as the drawing: if a generator's pool is narrow, every student
gets near enough the same problem and the point is lost. If the memo logic is right
for the typical draw but wrong for an edge of the pool, we have shipped a wrong answer
to whoever drew that edge. **Both failures are invisible from one page and obvious
from two hundred.** That is the job.

## The address

`problem_id` + `seed` names a variant. The same pair always rebuilds the same one, so
anything you report is reproducible by us exactly. Nothing is stored — a variant is
generated on request, from the same code the site runs.

Note this is a *different* address from the site's, where a seed names a whole page of
forty-odd questions. Don't try to translate between them; report against the pair.

## The endpoints

Base: `https://beta.chunkingtools.com/api`. Everything is GET, everything is JSON.
Send your token on every request:

```
Authorization: Bearer <your token>
```

The token is yours alone; it identifies your requests so we can see the load is you
and withdraw it without affecting anyone else. It is not a login: there is no account,
and we store nothing about you.

### `GET /problems`

The whole library. For each type: its id, what it is worth in marks, whether it
carries a diagram, its sub-parts if it is a compound, and which exam papers use it.

```json
{"problem_id": "hyperbola_properties", "marks": 15, "has_diagram": true,
 "parts": [{"suffix": "1", "key": "M", "marks": 2}, ...],
 "used_in": ["2025_mj_p1 Q4"]}
```

Start here: `used_in` being non-empty means the type is on a paper a student would
actually sit, which is a reasonable way to prioritise.

### `GET /variants/{problem_id}?seeds=1-200`

The main one. `seeds` takes `1-200` or `3,9,40` or a mix; 200 seeds a request is the
cap, because each one is generated live.

```json
{"problem_id": "quadratic_inequality", "seeds_asked": 40,
 "variants": [{"problem_id": "...", "seed": 1,
               "instruction": "Solve for x:",
               "display_math": "x^{2} + 10x + 24 < 0",
               "params": {"a": 1, "b": 10, ...},
               "marks": 3, "has_diagram": false, "parts": []}],
 "out_of_scope": []}
```

Options:

- **`memo=1`** adds our worked answer, step by step, as `memo_steps` (and per part on
  a compound). *Without it you get the problem and nothing else.* That default is
  deliberate — see below.
- **`diagrams=1`** adds `graph_svg` for the types that carry one. Large; leave it off
  unless you are looking at diagrams.

The maths is LaTeX bodies without `$` delimiters, exactly as our generators emit it.
It is not typeset: rendering is the expensive half of a page and no use to you.

`params` are the drawn values. Some are SymPy objects with no JSON form (an interval,
a surd); those come through as their own text, e.g. `"Interval.open(-4, 2)"`.

`out_of_scope` should always be empty. It lists seeds our own guard rejected as
pedagogically wrong draws — non-integer where an integer was meant, that sort of
thing. We design the problems and their parameter ranges so this cannot happen, and a
test sweeps two thousand seeds per guarded type demanding it. **If you ever see an
entry there, that on its own is a bug worth reporting**, whatever the variant looks
like.

## Please solve before you look

The memo is withheld by default because the cheapest way to check a worked answer is
to work it independently and compare, and the cheapest way to *fail* to check it is to
read ours and nod. If your pipeline solves blind and then fetches `memo=1` to compare,
disagreements are real signal. If it reads our memo first, it will mostly agree with
us, including where we are wrong.

We would rather have a hundred careful disagreements than a thousand confirmations.

## What we want to know

Roughly in order of value to us.

**1. Does the type actually vary?** Take 200 seeds of one type and look at the spread.
Are there ten distinct problems wearing different numbers, or two hundred? Are the
*answers* clustered even where the givens are not? Is some part of the problem
constant by construction — the same intercept, the same coefficient, the same final
value every time — while everything around it moves? We know of at least two places
where a sub-part does not vary at all; there are probably more.

Collisions are fine. Two students drawing the same problem out of two hundred is
expected and harmless. A pool of twelve possible problems is not.

**2. Is the memo right?** Work the problem, compare. We want arithmetic errors, wrong
signs, a method applied correctly to the wrong quantity, an answer that does not
satisfy its own equation, a solution set with the wrong endpoints or the wrong
inclusivity.

**3. Is the memo *well-formed*?** Separate from being right: expressions that were
never simplified (`(x - -2)` where `(x + 2)` was meant), a degree symbol on a quantity
that is not an angle, a unit that is wrong or missing, rounding that changes between
steps or disagrees with what the question asked for, a decimal where the exact form
was the point.

**4. Does the question determine its answer?** Under-specified problems — not enough
given to reach the answer uniquely — and over-specified ones where the givens
contradict each other. Also: a question whose answer is obtainable without doing the
intended work.

**5. Does the mark allocation make sense?** Each part carries `marks` and `auto_marks`
— the headline, and the portion our engine grades. Three marks for a one-line
substitution, or one mark for a page of work, is worth flagging.

## What we don't want

- **Style opinions on the maths.** If the method is sound but you would have done it
  differently, that is not a finding.
- **Curriculum arguments.** Whether a topic belongs in Grade 12 is settled elsewhere.
- **Fixes.** Tell us what is wrong and where; don't send patched LaTeX. Diagnosis is
  the expensive part and the part we want from you.
- **Certainty.** Flag what looks wrong and say how sure you are. A false positive
  costs us a few minutes; a missed wrong memo reaches a student.

## Reporting back

One row per finding, in whatever format is easy for you — JSON Lines, CSV, a
spreadsheet. What we need in each:

| field | |
|---|---|
| `problem_id` | which type |
| `seed` | which draw, or several if it reproduces across them |
| `part` | the sub-part suffix, if it's a compound |
| `kind` | variation / memo-wrong / memo-malformed / under-specified / marks / other |
| `what` | one or two sentences. What you expected, what you got |
| `confidence` | your call — high, medium, low |

**Group by `problem_id`, not chronologically.** Twenty findings on one type is one
conversation about one generator; the same twenty read in time order is twenty
conversations. If a type produces more than about twenty findings, stop sweeping it
and tell us — at that point the generator wants a re-look and the marginal report
isn't earning anything.

A systemic finding beats a pile of instances. "Every seed of this type where the
discriminant is negative produces a memo that silently drops a root" is worth more
than forty rows of the same thing.

## Limits and manners

- **Rate:** one request every two seconds, with a burst. At 200 seeds a request that
  is 6000 variants a minute, which is more than enough; if you get a `429`, back off
  and carry on. Note the `429` body is nginx's own HTML, not JSON. The limit is
  counted per IP address, not per token, so two people behind one address share it.
- **Two at a time:** at most two API requests run at once, across everyone who has
  a token, so run your requests one after another rather than in parallel. A large
  request may take up to two minutes. A third request while two are running, or any
  request while the whole box is busy, gets `503` with a short "the box is full"
  page; wait a little and retry.
- **The box is small.** The site serves real readers off the same machine. If you want
  to run something heavier than the limit allows, ask — we would rather raise it
  deliberately than have you work around it.
- **The site is not indexed** and not public in any real sense. Please don't share the
  URL or the token.

## Scope

Everything `/problems` lists is in scope: the single-part types and the
**compounds**, which are several sub-parts over one shared stem or diagram (the ones
with a non-empty `parts`). The compounds are most of what the exam papers are built
from, so a compound with a non-empty `used_in` is a good place to start.

On a compound, report per sub-part (the `part` field) and check that the parts agree
with each other: a value found in one part and used in a later one should be the same
value in both, and the sub-part marks should add up to the headline.
