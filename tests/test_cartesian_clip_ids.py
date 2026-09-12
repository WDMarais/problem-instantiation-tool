"""
Clip-path ids in ``render.cartesian`` graphs.

Each graph clips its curves to the plot area with a clip path, and an SVG id is
page-wide. What these pin:

- the id is named after the graph, so the same graph is always the same bytes: a
  re-served or cached page doesn't change under the reader;
- different graphs get different ids;
- no paper repeats one: a repeated id resolves to its first copy, and Chrome won't
  clip with that copy when it sits in a hidden tab (``display: none``).
"""

from __future__ import annotations

import re

import pytest

from content.renderers.katex_static import _deno_bin
from render.cartesian import render_scene
from render.parabola import parabola_scene
from worksheets.paper import PAPERS, build_paper, render_paper_html


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


def _clip_ids(html: str) -> list[str]:
    return re.findall(r'<clipPath id="([^"]+)"', html)


def _graph(a: int, r1: int, r2: int) -> str:
    return render_scene(parabola_scene(a, r1, r2, show_intercepts=True))


def test_the_same_graph_renders_the_same_bytes():
    assert _graph(1, -2, 3) == _graph(1, -2, 3)


def test_different_graphs_get_different_clip_ids():
    assert _clip_ids(_graph(1, -2, 3)) != _clip_ids(_graph(1, -1, 3))


def test_every_curve_is_clipped_by_its_own_graph():
    svg = _graph(1, -2, 3)
    (clip,) = _clip_ids(svg)
    assert set(re.findall(r"url\(#([^)]+)\)", svg)) == {clip}


@pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")
@pytest.mark.parametrize("pid", sorted(PAPERS))
@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_no_paper_repeats_a_clip_id(pid, seed):
    spec = PAPERS[pid]
    ids = _clip_ids(render_paper_html(spec, build_paper(spec, seed=seed), seed=seed))
    assert ids, "no graphs: this test would pass vacuously"
    assert len(set(ids)) == len(ids)
