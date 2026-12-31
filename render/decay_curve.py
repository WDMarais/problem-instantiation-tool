"""
A decay curve's figures: the axes to draw it on, and the same axes with the curve.

Both are one scene (``render.cartesian``) at one size and scale, so the model
drawing reads against what the student drew. The axes give only the starting
amount and the end of the time axis; the model adds the curve, exact at every
sample, and its points at one and two half-lives with their values on the axes.
"""

from __future__ import annotations

from render.cartesian import (
    _AXIS_COLOR,
    _GRID_COLOR,
    _TICK_COLOR,
    CartesianScene,
    Label,
    Point,
    Polyline,
    render_scene,
)

_SIZE = {"width": 440, "height": 290, "margins": (44, 26, 10, 42)}
_HEADROOM = 1.16  # the amount axis past its start, for the axis's name
_SAMPLES = 80


class DecayCurveError(ValueError):
    """The figure can't be drawn: an amount, half-life or time span that isn't
    positive, or a span too short for the two half-lives the model labels."""


def _number(v: float) -> str:
    """An axis value as 0625 prints it: ``4.5``, ``5700``, ``11 400``."""
    whole = round(v)
    if abs(v - whole) > 1e-9:
        return f"{v:.1f}"
    return f"{whole:,}".replace(",", "\u00a0") if whole >= 10_000 else str(whole)


def _scene(start: float, half_life: float, span: float, names, *, model: bool) -> str:
    if min(start, half_life, span) <= 0:
        raise DecayCurveError(f"not positive: {start}, {half_life}, {span}")
    if span <= 2 * half_life:
        raise DecayCurveError(f"two half-lives of {half_life} don't fit in {span}")
    marked = [(n * half_life, start / 2**n) for n in (1, 2)] if model else []
    times = [0, *(t for t, _ in marked), span]
    amounts = [0, *(a for _, a in marked), start]
    top = start * _HEADROOM
    below, left = -0.075 * top, -0.015 * span
    # the starting amount's level and the axis's end, faint; their numbers are the
    # labels below, since the scene's own ticks don't group thousands
    items: list[object] = [
        Polyline(line, color=_GRID_COLOR, width=1.0)
        for line in (((0, start), (span, start)), ((span, 0), (span, top)))
    ]
    if model:
        items.append(
            Polyline(
                tuple(
                    (t, start * 2 ** (-t / half_life))
                    for t in (span * k / _SAMPLES for k in range(_SAMPLES + 1))
                )
            )
        )
        items += [Point(t, a, droplines=True) for t, a in marked]
    items += [Label(t, below, _number(t), color=_TICK_COLOR) for t in times]
    items += [
        Label(left, a - 0.015 * top, _number(a), color=_TICK_COLOR, anchor="end")
        for a in amounts
    ]
    time_name, amount_name = names
    items.append(
        Label(span / 2, 2.05 * below, time_name, color=_AXIS_COLOR, italic=True)
    )
    return render_scene(
        CartesianScene(
            x_min=0,
            x_max=span,
            y_min=0,
            y_max=top,
            items=tuple(items),
            x_label="",
            y_label=amount_name,
        ),
        **_SIZE,
    )


def decay_axes_svg(
    start: float, half_life: float, span: float, names: tuple[str, str]
) -> str:
    """The empty axes: the starting amount, the end of the time axis, and the
    axes' ``names`` (time, amount)."""
    return _scene(start, half_life, span, names, model=False)


def decay_curve_svg(
    start: float, half_life: float, span: float, names: tuple[str, str]
) -> str:
    """The same axes with the curve and its first two half-life points."""
    return _scene(start, half_life, span, names, model=True)
