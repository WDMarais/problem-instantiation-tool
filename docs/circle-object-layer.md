# The circle object layer: a sketch (2026-11-01)

**Status: deferred** to after the family pass (agreed 2026-11-01). Every family
goes onto the problem model first, and the objects get cut from what recurs across
them, combinations included (parabola ∩ hyperbola). Taken now: new families get their
answers by replaying their model, not by computing them by hand. On naming: concrete
types are named for the maths (`Circle`, `Sequence`, `Dataset`), the shared protocol
is `MathObject` (not "Figure", which fits only what can be drawn), and a combination
is an object holding objects.

A sketch to argue with, not a spec. It builds on `docs/unit-steps-survey.md` ("separate
the object from the step"), which the problem-model refactor has half done: the steps
are ops now (`content/steps/`), and a family's `model()` names its givens, asks and
moves. What is still private to each family is the object and its constraints. The
circle is the first place to pull that out, because three paper questions sit on one
shape (a circle, points on it, the tangent there) and differ only in asks and pins:

- 2025 May P2 Q4: the built `circle_tangent_chain`. Centre on the x-axis.
- 2024 Nov P2 Q4: general centre; diameter end, tangent, equation, d on the circle,
  angle between chords, perpendicular tangents.
- 2023 Nov P2 Q4: two circles, a common tangent, translate one to touch the other.

## Three layers

| layer | holds | example (2025 chain) |
|---|---|---|
| **object** | the mathematical things and the invariants that make them what they are | circle M(a; b), r; E on it; C on the tangent at E |
| **problem** | which values print (givens), what's asked (asks → moves → ops), the pins and the niceness the asks need | givens M, r², E, x_C; asks CEM … ETM; pin b = 0; p an integer; x_S < 0 |
| **card** | the words, memo lines, diagram, marks | today's template, unchanged |

The card layer exists. The problem layer is `model()` plus the graded spec. This
sketch is about the object layer, and about moving the constraints that live in
generators today to the layer they belong to.

## The object

```python
@dataclass(frozen=True)
class Circle:
    centre: tuple[Rational, Rational]
    radius_sq: Rational

@dataclass(frozen=True)
class CircleFigure:
    circles: dict[str, Circle]            # "c" or, for two circles, "small" / "large"
    points: dict[str, tuple]              # every named point, exact
    on: dict[str, str]                    # point name → the circle it lies on
    lines: dict[str, tuple]               # named lines as (m, c): tangents, chords
```

On construction it checks its own invariants and raises loudly
(`OffTheCircleError`, `NotATangentError`, …): a point said to be on a circle is on
it, a tangent touches at its point, r² > 0. Those are the only constraints it knows.
It knows nothing about integers, quadrants or which side of the y-axis S falls.

## Where each constraint goes

The chain's generator mixes four kinds today. Sorted:

| kind | example | layer | how it's enforced |
|---|---|---|---|
| invariant | E on the circle; the tangent ⊥ ME | object | constructor raises |
| ask precondition | a gradient needs a non-vertical line; inside/outside needs a point off the circle | ops (already) | the op raises a named error; the sampler redraws |
| pin | b = 0 | problem | an argument to the sampler: a pinned variable is *not drawn* |
| niceness | p an integer, DM rational, \|MS² − r²\| ≥ 3, x_S < 0 | problem | a predicate on the model's results; the sampler redraws |

Niceness stays the problem's call, as the survey said: it's what makes a paper's
numbers work, and the F1 scope predicates keep checking it independently.

## Generating, then

```python
def generate(rng, sampler, problem, pins):
    for _ in range(N):
        fig = sampler(rng, **pins)              # draws only the free variables
        try:
            m = problem.model(fig)               # givens + asks from the figure
            results = replay(m, OPS)             # every answer, by the ops
        except (ObjectError, OpError):
            continue                             # ill-posed for these asks
        if all(ok(results) for ok in problem.niceness):
            return problem.params(fig, results)
    raise NoCleanInstanceError(problem.id)
```

The payoff: a generator stops computing answers by hand. Today `_instance` works out
m, c, D, DM, p, S, MS and the angle itself, and the model then restates them as move
results that the tests replay. With this loop the ops compute them once, and the
model is the only statement of the method.

## Samplers stay construction-shaped

A generic "draw a circle and some points, reject until nice" sampler is too slow for
lattice constraints, and it skews distributions. The chain draws tan EM̂C first,
evenly, for that reason. So a problem may bring its own sampler. The object layer
gives it a type to return and invariants to check, not a recipe. Expected samplers:

- `lattice_point_circle(rng, offsets, centre_box, b=None)`: centre in a box, a point
  at a Pythagorean offset (the chain, 2024 Q4, `circle_tangent`).
- `two_circles_with_tangent(rng, ...)`: 2023 Q4. The small circle's r² isn't a
  square (√20), so it needs its own lattice search.

Pins are sampler arguments with a rule that keeps seeds: **a pinned variable consumes
no draw, and the draw order of the free variables is fixed**. Then `b=0` is the
chain's existing order exactly, and 2025 links keep their numbers. A pin isn't a slot
argument (slots and links know only a problem id and a seed). It's part of the
problem declaration: the 2025 chain is "lattice circle, pinned b = 0, these asks".

## The three questions as declarations

**2025 chain** (`circle_tangent_chain`, migrated, seeds unchanged):
sampler `lattice_point_circle`, pins `b=0`; points E (on), C (on the tangent at E);
asks as `model()` has them now; niceness: p integer, C outside, x_S < 0, MS off the
boundary by 3.

**2024 Nov Q4** (new):
the same sampler, b free; points E, its diameter end F, a third point P on the
circle (y = d, d > 0); asks:

- 4.1 `diameter_end`
- 4.2 `gradient` → `perpendicular` → `intercept`
- 4.3 `distance_sq` → `write_circle` (shown, so printed)
- 4.4 substitute into the circle, choose d > 0 (a new op, `solve_on_circle`)
- 4.5 inclinations → `acute_between`
- 4.6 a gradient product of −1 (a new op, or `perpendicular` with a check)

Niceness: d an integer, the chords' inclinations not equal.

**2023 Nov Q4** (new):
sampler `two_circles_with_tangent`; asks:

- 4.1 a point on the small circle by quadrant (`solve_on_circle` again)
- 4.2 an endpoint from a midpoint (`opposite_vertex`'s cousin: `2M − A`, which is
  `diameter_end` under another name)
- 4.3 tangent at F
- 4.4 the large centre where the normal at F meets the x-axis (`x_intercept`)
- 4.5 `write_circle`
- 4.6 translate to touch internally, |d| = R − r (a new op, surd answers)

New ops across both: `solve_on_circle`, `touch_internally` (and maybe
`perpendicular_check`). Everything else already exists.

## Migration, in small steps

1. Add `Circle` / `CircleFigure` with the invariant checks. Make the chain's
   `_instance` build one and read from it. Byte-identical cards (the dumps used for
   401dfd5).
2. Move the chain's answers off hand computation onto `replay(model)`. Byte-identical
   again: the ops already reproduce every stored value (the replay test proves it
   over 500 seeds).
3. Pull the chain's sampler out as `lattice_point_circle(rng, b=0)`, with the draw
   order kept. Pins unchanged over 9999 seeds.
4. Build 2024 Q4 on it, with b free. It's a draft paper, so free to change.
5. Build `two_circles_with_tangent` and 2023 Q4.
6. Later, and only if it pays: the flat circle families onto the same object.

Steps 1–3 are refactors; 4–5 are the Nov marks (38 between them, against about 20 of
stand-ins today).

## Open questions

1. **Names.** "Scene" means the diagram builder in the code. Use `CircleFigure`, or
   a general `Figure` with circles, points and lines, which points & lines and the
   triangle families could share later?
2. **Does the object own the diagram?** The diagram builders read params today. A
   figure is most of what they need. Moving them is a separate step, but it decides
   whether "named points" carry label hints.
3. **Pins in the declaration vs on the slot.** This sketch keeps them in the
   declaration, so a link stays (problem id, seed). Pins on the slot would need the
   link to carry them too. Worth it only if many papers differ by pins alone.
4. **Niceness as predicates vs inside the sampler.** Rejecting on predicates is
   simple, but slow for rare conditions. The rule of thumb: a sampler builds in what's
   structural (lattice points, the tan spread), and predicates catch the rest.
