"""In-scope predicate (F1) for ``content.problems.ray_diagram_draw``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import re
from fractions import Fraction

from content.problems.ray_diagram_draw import ray_diagram_draw
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance
from render.ray_diagram import HALF_WIDTH, LENS_HALF_HEIGHT


@in_scope_of(ray_diagram_draw)
def ray_diagram_draw_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a converging lens on a grid, F marked on both sides, and an
    object. The tutee draws two rays and the image. In scope when the object is
    beyond F (a real image), the object and image are on the grid, every ray meets
    the lens, the image is tall enough to draw, and the memo offers three rays (two
    count) and one image, at the place where the rays cross.

    The image is found from two rays as straight lines, not by the lens formula."""
    p = instance.params
    u, f, height = p.get("u"), p.get("f"), p.get("height")
    if not all(isinstance(n, int) and n > 0 for n in (u, f, height)):
        return [f"whole positive lengths, got {u=}, {f=}, {height=}"]
    if u <= f:
        return [f"no real image: the object is {u} from the lens and F is {f}"]
    # after the lens: y = height - (height/f) x, through F, and y = -(height/u) x,
    # straight through the centre
    x = Fraction(height) / (Fraction(height, f) - Fraction(height, u))
    y = -Fraction(height, u) * x
    problems = []
    if u >= HALF_WIDTH or x >= HALF_WIDTH:
        problems.append(f"off the grid: object at {u}, image at {float(x):.1f}")
    if height >= LENS_HALF_HEIGHT or -y >= LENS_HALF_HEIGHT:
        problems.append("a ray passes the lens by")
    if -y < 3:
        problems.append(f"the image is {float(-y):.1f} squares tall, too small to draw")
    groups = p.get("points") or []
    shape = [(len(g["points"]), g["cap"]) for g in groups]
    if shape != [(3, 2), (1, 1)]:
        return [*problems, f"any two of three rays, then the image; got {shape}"]
    said = [int(n) for n in re.findall(r"(\d+) squares", groups[1]["points"][0])]
    if len(said) != 2 or any(
        abs(n - w) > Fraction(1, 2) for n, w in zip(said, (x, -y))
    ):
        problems.append(f"the memo puts the image at {said}, the rays at {x}, {-y}")
    return problems
