# Auditing the problem library at scale

This is a brief for someone pointing a pipeline at our problem generators. It
assumes you will write code against a JSON endpoint rather than read pages, and that
an LLM will do most of the reading. If you would rather work by eye, there is a
separate brief for that (`qa-brief.md`) and a site at
<https://beta.chunkingtools.com/>.

## What the thing is

We generate exam-style problems, mapped from real past papers: South African NSC
Mathematics, Cambridge IGCSE Mathematics (0580) and, newer and smaller, IGCSE Physics
(0625). There is a library of about 300 **problem types** (`/problems` lists them
all), and more come as papers are mapped. Each type is written by hand, once: its
shape, what it gives and what it asks, the method, and the logic that produces the
worked memo. None of that is improvised. What *is* decided fresh, every time a problem is asked for, is the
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

Base: `https://beta.chunkingtools.com/api`. Everything is JSON except `/guide`
(this brief as a page), and everything but `/grade` and `/check` is a GET. Send your
token on every request but `/guide`, which opens in a browser without one:

```
Authorization: Bearer <your token>
```

The token is yours alone; it identifies your requests so we can see the load is you
and withdraw it without affecting anyone else. It is not a login: there is no account,
and we store nothing about you.

Every JSON reply carries `api_version` (`"1.2"`), errors included, so a finding
can say which API it was made against; the changelog at the end says what each
version changed. Errors are `{"api_version": ..., "detail": ...}`, where `detail` is
a sentence, or a list of what failed for a request that does not match its route's
shape. The two replies nginx sends itself (a `429`, and the "box is full" `503`) are
HTML and carry no version.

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

`?drafts=1` adds the papers still being put together, which the site does not
serve. Their slots join `used_in` marked `(draft)`, and `draft_papers` lists each
draft paper, labelled with `"seeds": "unstable"`. A draft can change freely, slots
and what a seed draws included, so a finding against one may not reproduce later.
Without the flag nothing about drafts is shown.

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

### `GET /ops`

The operations a worked method is made of, each with what it does in one line. These
are the moves our memos are built from, so this is the vocabulary a per-move finding
can use.

```json
{"count": 409, "ops": [{"op": "lines.gradient", "table": "lines",
  "name": "gradient", "means": "the gradient of the line through two points"}, ...],
 "graph": "Op ids and the prerequisite graph's node ids are separate ..."}
```

An op's id is `table.name`. The name alone repeats across topics (`expand` in
`cubic` and in `parabola` are different operations), so report against the id. A
table is a topic's cluster of steps, or one problem type's own ops.

`graph` says how these ids relate to our prerequisite graph (which moves need which):
for now they are separate vocabularies, linked only through the problem types.

### `GET /models` and `GET /models/{problem_id}?seed=4`

One draw as data rather than as a page: the values the student is given, then for
each part the method as moves, each an op from `/ops` with the values it reads and
the values it yields. Over a hundred of the types have such a model so far:
`GET /models` lists them, and asking for one without is a `404` that says so. The
address is the one `/grade` uses: the same seed is the same draw.

```json
{"problem_id": "hyperbola_properties", "seed": 4,
 "givens": {"f": {"kind": "record", "fields": {"a": {"kind": "number", "latex": "9",
                  "text": "9", "symbols": []}, "m": ..., "q": ...}},
            "domain": {"kind": "set",
                       "text": "Union(Interval.open(-oo, 4), Interval.open(4, oo))",
                       "latex": "...", "symbols": []}, ...},
 "asks": [{"key": "M", "givens": {}, "answers": ["m_x", "m_y"],
           "moves": [{"op": "hyperbola.read_asymptotes",
                      "inputs": {"f": {"ref": "f"}},
                      "results": {"x_asymptote": {"kind": "number", "text": "4", ...},
                                  "y_asymptote": {"kind": "number", "text": "9", ...}}},
                     ...]}, ...]}
```

A value has a `kind`. `number`, `expression` and `set` carry `latex` and `text`:
`text` is SymPy notation (`x**2 - 3*x`, `sqrt(2)/2`, `Interval.open(-3, -1)`,
`Union(...)`, `FiniteSet(90, 270)`), which `sympy.parse_expr` reads back, and
`symbols` names its unknowns, to declare when parsing (SymPy reads some names, such
as `S` and `beta`, as its own). A decimal is written as Python writes the float, so
it reads back exactly. `label` (a name used as a value, such as a relation `ge`)
and `truth` carry `value`; `blank` is an empty cell; `tuple` and `list` carry
`items`, `record` carries `fields`. A move's input is `{"ref": name}` (a given or
an earlier result; `{"refs": [...]}` for several) or a value of its own,
`{"value": ...}`. `answers` names the results a part's marks are for.

This holds every answer, as `memo=1` does: solve first.

### `POST /check/{problem_id}?seed=4`

Your values for one draw, checked move by move, the way the memos' "CA" marks
work: a value that is wrong only because an earlier one was is a follow-through,
not a second mistake. Send values by the result names `/models` shows; any you
leave out are `missing`, and later moves then go on from what that move gives.

```json
POST /api/check/hyperbola_properties?seed=4
{"values": {"x_asymptote": "4", "y_asymptote": "8", "m_x": "4", "m_y": "8",
            "solution_set": "3 ≤ x < 4", "a_prime": "(−7 ; 12)"}}

{"problem_id": "hyperbola_properties", "seed": 4, "notation": "nsc",
 "verdicts": [
   {"ask": "M", "op": "hyperbola.read_asymptotes", "name": "x_asymptote", "status": "correct"},
   {"ask": "M", "op": "hyperbola.read_asymptotes", "name": "y_asymptote", "status": "wrong"},
   {"ask": "M", "op": "hyperbola.intersect", "name": "m_x", "status": "correct"},
   {"ask": "M", "op": "hyperbola.intersect", "name": "m_y", "status": "follow_through"},
   {"ask": "D", "op": "hyperbola.substitute", "name": "d_y", "status": "missing"},
   ...
   {"ask": "f_le_0", "op": "hyperbola.sign_region", "name": "solution_set", "status": "correct"},
   ...
   {"ask": "AA'", "op": "hyperbola.image", "name": "a_prime", "status": "correct"}, ...]}
```

A verdict's `status` is `correct`, `follow_through`, `wrong`, `missing` or
`unreadable` (with `why`). `reveal: true` adds `expected` and `followed` (what the
move gives from your own earlier values), as `/models` writes values.

Values are typed as a student of the type's syllabus writes them, not in SymPy
notation, and `notation` in the reply says which it read with. For an NSC type
(`"nsc"`): `2,5` or `2.5`, `121°`, `x = …` (its right-hand side), `√60`; a point
`(3 ; 4)`, or `(3, 4)` where only one split is possible; solutions `x = 2 or x = 6`; an interval `x ∈ (−3 ; −1]`, `[2 ; ∞)`,
`−3 < x < −1`, `x ≤ 180`, pieces joined by `or` or `∪`, or `x ≠ 1` or `x ∈ ℝ` alone. For a Cambridge type, IGCSE
0580 or 0625 (`"cambridge"`), the decimal mark is a point, so the comma separates:
`2.5`, a point `(3, 4)`, solutions `x = 2, x = 6`, an interval `[2, 5)`; `;` still
reads there, and a comma inside a number (`2,5`) is `unreadable`. Both read `⩽`
and `⩾`. A type's syllabus is its papers' (`used_in`), or for a type on no paper,
the paper it was made from. A record (a function by its
coefficients) is a JSON object, and a list or a point may also be a JSON array; a
truth is a JSON boolean; a label (`ge`, `30 < x ≤ 40`, `11:01`) a string, spacing
and case aside. Where the model's value is a number, a value with a letter in it
is `unreadable`.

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

## What each route accepts

The code is public, so this is the whole of what the box takes from outside, and
where each input is bounded. Over a limit is a `422` (or `413` for a body) whose
`detail` names the limit; nothing outside text holds is ever evaluated.

**Every `/api` route**

| Input | Bound |
|---|---|
| `Authorization: Bearer <token>` | compared against each token in constant time; `401` without one, `403` for a wrong one, `503` where the API is off |
| request body | at most 32 KiB (`413`); nginx caps the location at the same size |
| time | each draw and each grading is stopped at the site's per-page limit (10 s on the box), and a whole request at 100 s: a `503` naming the problem and seed, or how many seeds it got through |

**`GET /api/problems`**, **`GET /api/ops`** and **`GET /api/models`**: nothing but
the token; `/problems` also takes `drafts`, a boolean. **`GET /api/guide`** takes
nothing, not even the token.

**`GET /api/variants/{problem_id}`**

| Input | Bound |
|---|---|
| `problem_id` | must be one of `/problems`' ids (`404`) |
| `seeds` | `1-200`, `3,9,40` or a mix; at most 200 seeds a request, counted before a range is built; each seed at least 1 and at most 9 digits |
| `memo`, `diagrams` | booleans |

**`GET /api/answer_format/{problem_id}`**: `problem_id`, as above.

**`GET /api/models/{problem_id}`**

| Input | Bound |
|---|---|
| `problem_id` | one of `/problems`' ids (`404`), and one of `/models`' (a `404` saying it has no model yet) |
| `seed` | required; a whole number, at least 1 and at most 9 digits; a seed whose draw the type's own check refuses is a `422` |

**`POST /api/grade`** (a JSON body)

| Input | Bound |
|---|---|
| `problem_id` | at most 100 characters, one of the library's ids (`404`) |
| `seed` | a whole number, at least 1; a seed whose draw the type's own check refuses is a `422` |
| `answers` | a list, one entry per graded step in `answer_format` order (at most 30; the largest type has 14) |
| `answers[i].value` | a string or a number, read by a whitelist (numbers, one-letter names, `+ − × ÷`, powers, brackets, `sqrt`, e-notation such as `1e-5`), never evaluated; text outside it scores as unreadable (`value_read: false`). Inside it, at most 200 characters, 60 digits in one number, nesting 20 deep, powers with numerator and denominator at most 12 and no power of a power, and at most about 200 terms when expanded (`(a+b+c+d)**10` is 286). A step of kind `ratio` takes `3 : 4` instead: whole numbers with `:` between, matched by a pattern, under the same length and digits limits. One of kind `number_words` takes a whole number written in words (`twelve thousand and six`), compared letter by letter, at most 200 characters. One of kind `clock_time` takes a time of day (`21 45`, `21:45`, `2145` or `9:45 pm`), and one of kind `time_difference` a length of time with `ahead` or `behind` (`4 hours 30 minutes ahead`, `4.5 h ahead`, `270 min ahead`); the right length without the right word earns all but one of its marks. Any other word beside them leaves the answer unread. A step of kind `one_of` takes one number, any of several being right; `reveal` lists them all (`3051 or 3105 or 3150`). One of kind `common_factor` takes a number and a bracket (`3(3x + 4)`), and an equal expression not fully factorised earns nothing. One of kind `named_values` takes a value per letter in one answer (`x = 4, y = -2`): all right earns every mark; one right, or a pair that satisfies one of the equations, earns one. One of kind `set_equality` takes its values (`x = 2 or x = 6`) or points (`(1 ; 2) or (3 ; 4)`), one of kind `set_solution` an interval, a union (`x < 2 or x ≥ 5`), `x ≠ 1`, `x ∈ ℝ` or single values, and one whose `pad` is `point` a point (`(3 ; 4)`; a comma, `(3, 4)`, is read too). A value may hold logs (`log_2(x)`, `log 5` to base 10) and powers of a number with a letter in them (`2^(x - 1)`): at most 3 of the two together, none inside another, and at most about 40 terms with them. A step whose `answer_format` has a `max_items` takes an answer of at most that many: digits, letters, signs and points, with `sqrt`, a log and `or` one each, and brackets, times signs and spaces not counted. A longer one is a `422` |
| `answers[i].reason` | free text, at most 300 characters, matched against the accepted wordings (substring matching, nothing run) |
| `answers[i].reason_id` | a string; one off the menu is a wrong reason, not an error |
| `reveal` | a boolean |

**`POST /api/check/{problem_id}`** (a JSON body)

| Input | Bound |
|---|---|
| `problem_id`, `seed` | as for `/api/models/{problem_id}` |
| `values` | an object, at most 100 names, each one of the model's result names (`422` naming the others) |
| a value | read by the shape of the model's value under that name. Every number in it goes through `/grade`'s whitelist and its limits; a point, a set of solutions or an interval is split on `;` (and `,` for a Cambridge type), `or` and `∪` into at most 10 pieces first. A JSON array or object holds at most 50 items; a label is at most 40 characters with no brackets, quotes, dots or `=`. Text outside these is `unreadable`, not an error; over a limit is a `422` |
| `reveal` | a boolean |

`/grade` takes typed values. A type with a step answered some other way is refused
whole, a `422` naming the step's kind, before anything is read. Those kinds are
`choices` (a tap per blank), `points` (ticks against the memo's points) and
`self_graded` (the student's own mark). `/answer_format` names each step's `kind`,
so you can see beforehand which types `/grade` takes.

A value is read in the notation of the type's syllabus, as `/check` reads it, and
`notation` in the reply names it: for an NSC type `2,5` and `2.5` are both two and a
half; for a Cambridge type (0580, 0625) only `2.5` is, and `2,5` scores as
unreadable, since there a comma could as well group thousands.

**The site's routes** (no token; for completeness)

| Route | Outside input and its bound |
|---|---|
| `/sheet/{name}`, `/classset/sheet/{name}` | `name` one of the sheets; `seed` 1–9999 |
| `/paper/{pid}`, `/classset/paper/{pid}` | `pid` one of the served papers; `seed` 1–9999; `memo` one of `1`, `0`, `only`; `parts` at most 400 characters matching the part-number pattern |
| `/print/paper/{pid}` | as `/paper`, plus `count` 1–5 and `copy` `paper` or `memo` |
| `/home/paper/{pid}` | `pid`; `seed` 1–9999; `q` one of the paper's generated questions |
| `/entry/{problem_id}` | drafts only; `seed` 1–9999; a form body of at most 4 KiB, each box read by number and point patterns |
| `/srs/simulated` | `student` at most 40 characters; `day` 0–28 |
| `/report` | `doc` one of the pages; `seed` 1–9999; `question` at most 20 characters; `text` 1–500 characters; nginx caps the body at 4 KiB |
| `/static/katex/{version}/…` | `version` must be the one served; a font `name` must be one of its files |

Every page is built through the same per-page time limit. nginx limits the request
rate and the number of requests in flight per location (below).

## Limits and manners

- **Rate:** one request every two seconds, with a burst. At 200 seeds a request that
  is 6000 variants a minute, which is more than enough; if you get a `429`, back off
  and carry on. Note the `429` body is nginx's own HTML, not JSON. The limit is
  counted per IP address, not per token, so two people behind one address share it.
- **Two at a time:** at most two API requests run at once, across everyone who has
  a token, so run your requests one after another rather than in parallel. A large
  request is stopped at 100 seconds, with a JSON `503` saying how many seeds it got
  through; ask for fewer at a time. A third request while two are running, or any
  request while the whole box is busy, gets `503` with a short "the box is full"
  HTML page; wait a little and retry. A JSON `503` naming one problem and seed is
  different: that draw ran past its time limit, will do so again, and is a bug to
  report.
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

## Changelog

Newest first. The minor number moves when something is added or a request is newly
refused; the major one would move if a request that worked were read differently,
and none has been.

### 2.4

- `/grade` reads answers it could not before, in the notation `/check` takes. A step of
  kind `set_equality` takes several values (`x = 2 or x = 6`) or points; one of kind
  `set_solution` an interval or a union (`x < 2 or x ≥ 5`). Both had taken a single
  value only.
- `x ≠ 1`, `x ∈ ℝ` and `x ∈ ℝ ; x ≠ 1` are intervals, in `/check` too.
- A value may have a letter in a power (`2^(x - 1)`) and logs (`log_2(x)`,
  `log_(1/3)(x)`; `log 5` is to base 10).
- A power may go up to 12, from 10: a right answer to one type is `2/x^12`.
- `answer_format` has four new pads: `interval`, `solutions`, `point` (whose step takes
  `(3 ; 4)`) and `log`.
- An NSC point may have a comma between its coordinates, `(3, -4)` or `(2,5, -1)`, in
  `/check` too, where only one split is possible: `(2,5,1)` is still unreadable.
- `answer_format` has a `max_items` for each step answered on a line of maths (20, or
  more where the type's answers are long), and `/grade` refuses a longer answer there.
  It is `null` for every other step. This refuses text 2.3 took, all of it more than
  twice as long as nearly any right answer.
- `reveal` writes a set as it is typed: `2 or 6`, not `frozenset({2, 6})`.
- A fix: a right answer in `x` to `exponent_algebraic_simplify`, which says `x > 0`,
  was marked wrong.

### 2.3

- Eight new sequence types: geometric sums in sigma notation, writing a series in sigma
  notation, unknowns in arithmetic and geometric terms, convergence of a geometric series
  in x, a mixed arithmetic and geometric question, and proofs of the two sum formulas
  (marked by hand). Every sequence type now has a model and pads.
- `/check` and `/grade` read a number to a whole power above 10 (e.g. `(1/3)^13`) while
  the result stays within 60 digits; it was refused before. Letters keep the limit of 10.
  Nothing accepted before is read differently.
- A whole-number answer is marked exactly: 3268 no longer passes for 3267 (it was within
  the 0.1% a rounded decimal is allowed). A step that sets a tolerance of its own keeps
  it, and fractions and surds still take a rounded decimal. This is the one change in
  2.3 that refuses an answer accepted before.

### 2.2

- `GET /answer_format/{problem_id}`: each step has a `pad`, the kind of answer pad our own
  page gives it (`number`, `expression`, `ratio`, `clock`, `difference`, `named`,
  `words`), or `null` where it has none yet. How answers are typed and marked is
  unchanged.

### 2.1

- Fourteen new types, for the 0580 Paper 1 specimen's Number questions and four short
  algebra ones (see `GET /problems`).
- `/grade` takes seven new kinds of step answer, each described under `answers[i].value`:
  `ratio` (`3 : 4`), `number_words`, `clock_time`, `time_difference` (with `ahead` or
  `behind`), `one_of`, `common_factor` (`3(3x + 4)`) and `named_values`
  (`x = 4, y = -2`). Nothing that was accepted before is read differently.

### 2.0

- Requests that named these are now read differently, hence the major number. In the
  five families that multiply out (parabola_from_graph, parabola_from_turning_point,
  parabola_properties, cubic_double_root, cubic_level_model) an expansion's results
  are its coefficients, highest power first, and the results `answer`, `f_expanded`,
  `h_expanded` and `V_expanded` are gone: `GET /models/{problem_id}` has the new
  names. `cubic.expand` keeps its name and now gives four coefficients. The brackets
  no longer count as their own expansion in `/check`.
- The op `parabola.expand` is split by what is multiplied out:
  `parabola.expand_factored` (two brackets) and `parabola.expand_vertex_form` (a
  bracket squared).
- `nonlinear_simultaneous_words` has a step model.

### 1.3

- A `422` for a field of the wrong type no longer repeats what you sent (`input`);
  `loc` still says where it was, and `msg` what was wrong with it.
- Seeds are written in the digits 0-9; other scripts' digits are refused (`422`).
- Fixes: four requests that got a `500` are now refused properly. A token with a
  non-ASCII character is a `403`, `seeds=²` a `422`, and a body with `NaN`,
  `Infinity` or half of a surrogate pair where the field can't take it a `422`. A
  typed value holding half of a surrogate pair scores as unreadable.

### 1.2

- `GET /guide`: this brief as an HTML page, open without the token so a browser
  can show it; its version is in the `X-API-Version` header and at the top of the page.
- `GET /problems?drafts=1`: the draft papers too, each labelled as unstable seeds;
  without the flag the reply is as before.
- `POST /check/{problem_id}?seed=`: your values for a draw, a verdict per move,
  with follow-through for a value that is right given an earlier mistake. Values
  are typed in the notation of the type's syllabus, named in the reply: NSC
  (`2,5`, `(3 ; 4)`, `x ∈ (−3 ; −1]`) or Cambridge (`2.5`, `(3, 4)`). `/grade`
  reads by syllabus too, and its reply also names the notation: a Cambridge type's
  `2,5` is now unreadable, where it was read as 2.5.
- `GET /models` and `GET /models/{problem_id}?seed=`: a draw's model, its givens
  and each part's moves, every value as LaTeX and as text SymPy reads back.
- `GET /ops`: the op catalogue, every operation's id and what it does in one line.
- `/grade` refuses a type with a step answered by taps, ticked points or a self-mark
  (`422` naming the kind); it takes typed values only.
- A fix: a number in e-notation (`1e-5`, `2.5e3`, `1E+4`, and a JSON number such
  as `0.00001`, which prints as `1e-05`) is read as that number, exactly. It used to
  read as the letter e: `1e-5` was e − 5, a wrong answer with no error. A bare `e`
  (`2e`, `e-5`, `2 e-5`) is still the letter.
- `api_version` in every JSON reply, errors included. A crash of ours is now a JSON
  `500` rather than plain text.
- Bounds on everything a request sends, each refused by name before any work is
  done (see "What each route accepts"): a seed has at most 9 digits, and a seed ask
  is refused before it is built; a typed value is held to a length, digits, nesting,
  power and expanded-size limit (`422` naming the limit); a body is at most 32 KiB
  (`413`).
- Time limits: one draw or grading is stopped at the site's per-page limit, a whole
  request at 100 s (`503`, saying which).

### 1.1

- `POST /grade` and `GET /answer_format/{problem_id}`: an answer graded per step,
  against our engine.

### 1.0

- `GET /problems` and `GET /variants/{problem_id}`, behind a bearer token, with the
  memo withheld unless asked for.
