"""
The items that test a graph node: every move, in any modelled family drawn at a
seed, whose skill is that node (``content.graph.skills``), as a "do the next line"
item asking for just that move.

A node's ``probes`` list the problems whose memo has the step, modelled or not; the
items come from the models, so a family whose moves map to the node gives items
whether or not it is listed, and a listed probe with no model gives none.

Placement test, step 2 (board: placement-test.md).
"""

from __future__ import annotations

from content.graph.skills import NODES_OF
from content.model_catalogue import MODELS
from placement.next_lines import NextLines, next_lines
from srs.items import qualify
from worksheets.variants import variant


def items_for(node_id: str, seed: int) -> list[NextLines]:
    """One item per move that is ``node_id``, across the modelled families drawn at
    ``seed``, in catalogue order and then move order."""
    skills = {s for s, nodes in NODES_OF.items() if node_id in nodes}
    out = []
    for pid, fam in MODELS.items():
        q = qualify(fam.ops, pid)
        if not skills & set(q.values()):
            continue
        model = fam.model(variant(pid, seed).params)
        for a in model.asks:
            for k, mv in enumerate(a.moves):
                if q[mv.op] in skills:
                    out.append(next_lines(model, a.key, k))
    return out
