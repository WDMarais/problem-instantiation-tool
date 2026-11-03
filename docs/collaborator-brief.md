# The problem library API

This note describes what the API gives you, how to call it and what its limits are.
What you do with it is up to you.

## What's behind it

The site generates South African NSC-style maths problems for Grades 10–12. There is
a library of about 150 **problem types**. Each type is written by hand: what it
gives, what it asks, the method, and the logic that writes a worked memo. A **seed**
decides the values (coefficients, points, rates). So a **variant** is one draw of one
type: the question, its numbers and a memo that matches them.

Some types are **compounds**: several sub-parts over one shared stem or diagram, the
way exam questions are built. Types and compounds make up whole exam papers, held to
the real papers' marks.

You can browse the site at <https://beta.chunkingtools.com/>. Note that a seed on
the site names a whole page of questions, while a seed in the API names one variant
of one type. The two don't map onto each other.

## Access

Base URL: `https://beta.chunkingtools.com/api`. Use `beta.`, not `demo.`, because
the redirect from `demo.` drops the token header.

Every request is a GET, every response is JSON, and every request carries your token:

```
Authorization: Bearer <your token>
```

A missing or wrong token gets `401`.

## Endpoints

### `GET /problems`

The whole library. Returns `{"count": N, "problems": [...]}`, one entry per type:

```json
{"problem_id": "hyperbola_properties", "marks": 15, "has_diagram": true,
 "parts": [{"suffix": "1", "key": "M", "marks": 2}, ...],
 "used_in": ["2025_mj_p1 Q4"]}
```

- `parts` is empty for a single-part type.
- `used_in` lists the served exam papers and question numbers that use the type.

### `GET /variants/{problem_id}?seeds=...`

One type across many seeds. `seeds` takes ranges, lists or a mix (`1-200`, `3,9,40`,
`1-20,57`), with at most 200 per request. An unknown `problem_id` gets `404`.

```json
{"problem_id": "quadratic_inequality", "seeds_asked": 40,
 "variants": [{"problem_id": "quadratic_inequality", "seed": 1,
               "instruction": "Solve for x:",
               "display_math": "x^{2} + 10x + 24 < 0",
               "params": {"a": 1, "b": 10, ...},
               "marks": 3, "has_diagram": false, "parts": []}],
 "out_of_scope": []}
```

Each variant has:

- `instruction` and `display_math`: the question. The maths is LaTeX without `$`
  delimiters and is not rendered.
- `params`: the drawn values, plus the answers worked from them. A value with no
  JSON form, such as an interval or a surd, comes through as text, for example
  `"Interval.open(-4, 2)"`.
- `marks`: the headline mark.
- `parts`: on a compound, each sub-part's `suffix`, `key`, `instruction`,
  `display_math`, `marks` and `auto_marks`. `auto_marks` is the share of the marks
  the site grades automatically; the rest are marked by hand.

Options:

- `memo=1` adds the worked memo as `memo_steps`, a list of LaTeX lines. On a compound
  each part gets its own. It's off by default.
- `diagrams=1` adds `graph_svg`, the figure as SVG, for types that have one. It
  replaces `has_diagram`. It's large, so leave it off unless you want the figures.

`out_of_scope` lists seeds whose draw the library's own checks rejected, with the
reasons. It should always be empty; an entry there means something is wrong on our
side.

**Reproducibility:** the same `problem_id` and `seed` always rebuild the same variant
from the code the site runs. Nothing is pre-generated or cached, so any variant can
be referred to by that pair alone. A change to a type's code can change what a seed
draws.

## Planned, not live yet

- a type's method as a replayable sequence of named moves (`/models`);
- checking a sequence of entered values against those moves, with follow-through
  credit after an earlier slip (`/check`);
- the catalogue of moves (`/ops`);
- the unpublished draft papers.

If an endpoint would help, ask.

## Limits

The box is small and serves real readers too.

- **Rate:** 30 requests a minute (one every two seconds, with a burst), counted per
  IP address rather than per token. Over that you get `429`, with nginx's HTML page
  rather than JSON.
- **Concurrency:** at most two API requests run at once, across everyone with a
  token. A third, or any request while the box is busy, gets `503` with a short "the
  box is full" page. Wait and retry, and send your own requests one after another.
- **Time:** a 200-seed request can take up to two minutes.
- **`502`** means the service is restarting. Try again in a minute.

If you need more than this, ask; we'd rather raise a limit on purpose.

## Privacy

Feel free to share the site. Please keep your token to yourself. The token is only
there to tell your requests apart and to let us revoke it without affecting anyone
else. There's no account. The server logs each request with the token's name, the
type and the number of seeds, and the web server logs IP addresses as usual.
