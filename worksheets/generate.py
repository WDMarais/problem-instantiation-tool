#!/usr/bin/env python3
"""
Minimal HTML worksheet generator.

Usage (from project root):
    .venv/bin/python worksheets/generate.py 10
    .venv/bin/python worksheets/generate.py 10 --seed 42 --title "Revision: Quadratics"
    .venv/bin/python worksheets/generate.py 10 --per-page 3 --output out.html

Extensibility:
  - Add a problem type: write template_<id>(params, detail) -> ProblemCard in
    its topic module under worksheets/templates/ and decorate it with
    @registers(problem) (worksheets/registration.py); PROBLEMS picks it up, and
    REGISTRY and TEMPLATES derive from it. No edit here.
  - The card types (ProblemCard, SubPart, WorksheetEntry) live in
    worksheets/cards.py; formatting helpers shared across topics live in
    worksheets/templates/_format.py.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import html
import importlib
import os
import pkgutil
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Iterator

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import worksheets.templates
from content.renderers.katex_static import inline_style, prerender_body
from content.scope_predicates import PREDICATES
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.exceptions import ScopeViolationError
from problem_instantiation_tool.registry import InMemoryRegistry
from worksheets.cards import (
    ProblemCard,
    WorksheetEntry,
)
from worksheets.registration import merge_into
from worksheets.verdict_cache import verdict

# ── registry ──────────────────────────────────────────────────────────────────


PROBLEMS: dict[str, WorksheetEntry] = {}  # filled by @registers, below

for _topic in pkgutil.iter_modules(worksheets.templates.__path__):
    if not _topic.name.startswith("_"):
        importlib.import_module(f"worksheets.templates.{_topic.name}")
merge_into(PROBLEMS)  # every @registers template, from the topic modules

REGISTRY = {id: e.problem for id, e in PROBLEMS.items()}
TEMPLATES = {id: e.template for id, e in PROBLEMS.items()}

# Curated multi-topic worksheets: name → [(problem_id, count), ...]. A bundle
# produces one mixed paper spanning several archetypes, in listed order.
BUNDLES: dict[str, list[tuple[str, int]]] = {
    "sequences": [
        ("arith_seq_next_terms", 1),
        ("arith_seq_nth_term_formula", 1),
        ("arith_seq_find_term", 1),
        ("arith_seq_find_n", 1),
        ("geo_seq_nth_term_formula", 1),
        ("geo_seq_find_term", 1),
        ("arith_series_sum", 1),
        ("geo_series_finite", 1),
        ("geo_series_infinite", 1),
    ],
    # Classification-first: two isolated "which type?" drills, then unlabelled
    # solves that interleave arithmetic and geometric so the student must
    # classify (the withheld first half) before applying a method.
    "sequences_mixed": [
        ("identify_sequence_type", 2),
        ("possible_sequence_types", 1),
        ("arith_seq_nth_term_unlabeled", 1),
        ("geo_seq_nth_term_unlabeled", 1),
        ("quad_seq_nth_term_unlabeled", 1),
        ("geo_seq_find_term_unlabeled", 1),
        ("arith_seq_find_term_unlabeled", 1),
    ],
    # Full sequences & series revision across a few A4 pages, 31 questions. The types
    # take turns, so the question before never gives the method away, and where a
    # family has an unlabelled form the question doesn't name the type. Proofs last.
    "sequences_full": [
        ("identify_sequence_type", 1),
        ("arith_seq_nth_term_unlabeled", 1),
        ("geo_seq_next_terms", 1),
        ("quad_seq_next_terms", 1),
        ("arith_seq_find_missing", 1),
        ("geo_seq_find_term_unlabeled", 1),
        ("arith_series_sum", 1),
        ("quad_seq_nth_term_unlabeled", 1),
        ("geo_seq_find_missing", 1),
        ("arith_seq_from_two_terms", 1),
        ("possible_sequence_types", 1),
        ("geo_seq_nth_term_unlabeled", 1),
        ("quad_seq_find_term", 1),
        ("arith_seq_find_term_unlabeled", 1),
        ("geo_series_finite", 1),
        ("arith_terms_in_x", 1),
        ("geo_seq_find_n", 1),
        ("arith_series_sigma", 1),
        ("quad_seq_find_n", 1),
        ("geo_series_infinite", 1),
        ("identify_sequence_type", 1),
        ("arith_series_find_n", 1),
        ("geo_seq_from_two_terms", 1),
        ("quad_seq_consecutive_diff", 1),
        ("geo_terms_in_x", 1),
        ("series_to_sigma", 1),
        ("geo_convergence_in_x", 1),
        ("quad_seq_shift_negative", 1),
        ("geo_series_sigma", 1),
        ("arith_sum_proof", 1),
        ("geo_sum_proof", 1),
    ],
    # An unknown in the terms: x from three terms, then the exam's mix of an
    # arithmetic and a geometric sequence taken in turn.
    "sequences_unknowns": [
        ("arith_terms_in_x", 2),
        ("geo_terms_in_x", 2),
        ("geo_convergence_in_x", 1),
        ("interleaved_sequences_in_x", 1),
    ],
    # Reading and writing sigma notation, when a series converges, and the two
    # proofs the exam can ask for.
    "sequences_sigma": [
        ("arith_series_sigma", 1),
        ("geo_series_sigma", 1),
        ("series_to_sigma", 2),
        ("geo_convergence_in_x", 2),
        ("arith_sum_proof", 1),
        ("geo_sum_proof", 1),
    ],
    # What a logarithm is: change form both ways, then find each of the three numbers.
    "logarithms": [
        ("log_exp_convert", 4),
        ("log_find_unknown", 6),
    ],
    # A quick sort: the two line tests, then increasing or decreasing. All taps.
    "function_kinds": [
        ("function_kind", 8),
    ],
    # A function and its inverse on one set of axes, as mirror images in y = x.
    "inverses": [
        ("line_and_inverse", 2),
        ("parabola_and_inverse", 2),
        ("log_graph_and_inverse", 2),
    ],
    # A hyperbola both ways: its graph from an equation, then its equation from facts.
    "hyperbolas": [
        ("hyperbola_sketch", 2),
        ("hyperbola_from_features", 2),
    ],
    # Quadratic sequences (Tₙ = an² + bn + c) in method order: extend the pattern
    # via the constant second difference, recover the general term, evaluate a far
    # term, then solve "which term = V" (a quadratic in n).
    "quadratic_sequences": [
        ("identify_sequence_type", 1),
        ("quad_seq_next_terms", 1),
        ("quad_seq_nth_term_formula", 2),
        ("quad_seq_find_term", 1),
        ("quad_seq_find_n", 1),
        ("quad_seq_consecutive_diff", 1),
        ("quad_seq_shift_negative", 1),
    ],
    # Gr12 finance & annuities revision spanning all five archetypes: compound
    # growth (+ solve-rate), nominal→effective, future- and present-value
    # annuities (incl. the load-bearing solve-N modes), and depreciation.
    "finance": [
        ("finance_compound_periodic_amount", 1),
        ("finance_compound_periodic_rate", 1),
        ("finance_nominal_to_effective", 1),
        ("finance_fv_annuity_amount", 1),
        ("finance_fv_annuity_n", 1),
        ("finance_pv_annuity_payment", 1),
        ("finance_pv_annuity_n", 1),
        ("finance_depreciation_amount", 1),
        ("finance_depreciation_to_zero", 1),
    ],
}


# The finance/annuities section of the official DBE Paper-1 formula sheet, which
# is stable year-to-year and supplied to every candidate. Rendered ONCE at the
# front of a finance worksheet so the formula is available but not printed on any
# single problem — mirroring the exam, where choosing the right formula off this
# sheet is itself part of the skill.
_DBE_FINANCE_FORMULAE: list[tuple[str, str]] = [
    (r"A = P(1 + ni)", "Simple growth (straight-line)"),
    (r"A = P(1 - ni)", "Simple decay / straight-line depreciation"),
    (r"A = P(1 + i)^{n}", "Compound growth"),
    (r"A = P(1 - i)^{n}", "Compound decay (reducing-balance)"),
    (
        r"1 + i_{\text{eff}} = \left(1 + \dfrac{i^{(m)}}{m}\right)^{m}",
        "Nominal $\\leftrightarrow$ effective rate",
    ),
    (
        r"F = \dfrac{x\left[(1 + i)^{n} - 1\right]}{i}",
        "Future value of an annuity",
    ),
    (
        r"P = \dfrac{x\left[1 - (1 + i)^{-n}\right]}{i}",
        "Present value of an annuity",
    ),
]


def _formula_sheet_for(problem_ids: list[str]) -> list[tuple[str, str]] | None:
    """The formula sheet to print for a worksheet, chosen from the problems it
    contains. Any finance problem pulls in the DBE finance sheet; other content
    carries its givens on the card and needs no sheet (returns None)."""
    if any(pid.startswith("finance_") for pid in problem_ids):
        return _DBE_FINANCE_FORMULAE
    return None


# ── HTML / CSS ────────────────────────────────────────────────────────────────

# $$ for display, $ for inline — works cleanly in controlled content with no
# prose dollar signs.  The math is pre-rendered to static KaTeX at build time
# (content.renderers.katex_static, via Deno) and the fonts inlined, so the
# output is fully self-contained — no CDN, no client-side JS, offline/PDF-safe.
_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }

body {
    font-family: Georgia, "Times New Roman", serif;
    background: #ddd;
    color: #111;
}

/* ── page shell: fixed A4 size, generous fixed padding ── */
.page {
    width: 210mm;
    height: 297mm;
    margin: 8mm auto;
    padding: 22mm 24mm 18mm;
    background: #fff;
    display: flex;
    flex-direction: column;
    overflow: hidden;           /* nothing spills past the page boundary */
    page-break-after: always;
    break-after: page;
}

.page-header {
    border-bottom: 1.5px solid #444;
    padding-bottom: 3.5mm;
    margin-bottom: 6mm;
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    flex-shrink: 0;
}
.page-header h1   { font-size: 12.5pt; font-weight: bold; }
.page-header span { font-size: 9pt; color: #666; }

/* problems stack from the top of the page; leftover height is whitespace.
   Boxes size to their content (no flex-stretch), so a box can never be
   inflated past the page edge and clipped. */
.problems {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 6mm;
    min-height: 0;
}

.problem {
    display: flex;
    flex-direction: column;
    border: 1px solid #bbb;
    border-radius: 2px;
    padding: 4.5mm 5.5mm 4mm;
    break-inside: avoid;
    page-break-inside: avoid;
}

.problem-label {
    font-size: 8.5pt;
    font-weight: bold;
    color: #777;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-bottom: 2mm;
    flex-shrink: 0;
    display: flex;
    justify-content: space-between;
    align-items: baseline;
}
.problem-marks {
    font-weight: normal;
    text-transform: none;
    letter-spacing: 0;
    color: #999;
    font-style: italic;
}

.problem-instruction {
    font-size: 10.5pt;
    margin-bottom: 3mm;
    flex-shrink: 0;
}

.problem-instruction ul {
    margin: 1mm 0 0;
    padding-left: 1.4em;
}

.problem-equation {
    font-size: 1.2em;
    padding: 0 3mm 3.5mm;
    flex-shrink: 0;
}

/* ruled working space: fixed height (~4 lines) so boxes stay compact and the
   page never overflows. */
.working-space {
    height: 36mm;
    background-image: repeating-linear-gradient(
        to bottom,
        transparent 0, transparent 8.5mm,
        #ccc 8.5mm, #ccc 9mm
    );
}

/* memo prose lifted out of the maths to wrap (_lift_prose), in KaTeX's text font */
.mprose { font-family: KaTeX_Main, Georgia, serif; font-size: 1.21em;
          line-height: 1.2; }
/* and the maths between: each piece whole, the line breaking only in the prose */
.mmath { white-space: nowrap; }

/* ── answer key: not a fixed-height page, just a trailing block ── */
.answer-key {
    width: 210mm;
    margin: 8mm auto;
    padding: 22mm 24mm 18mm;
    background: #fff;
}
.answer-key h2 {
    font-size: 12.5pt;
    font-weight: bold;
    border-bottom: 1.5px solid #444;
    padding-bottom: 3.5mm;
    margin-bottom: 7mm;
}
.answer-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(80mm, 1fr));
    gap: 5mm 8mm;
}
.answer-row {
    display: flex;
    align-items: flex-start;
    gap: 2.5mm;
    font-size: 11pt;
}
.answer-num { font-weight: bold; color: #777; min-width: 7mm; padding-top: 0.15em; }
.answer-steps { display: flex; flex-direction: column; gap: 1.5mm; flex: 1; }
.answer-marks {
    font-weight: bold;
    color: #444;
    padding-top: 0.15em;
    padding-left: 2mm;
    white-space: nowrap;
}

/* ── formula sheet: a leading reference page, own A4 sheet ── */
.formula-sheet {
    width: 210mm;
    min-height: 297mm;
    margin: 8mm auto;
    padding: 22mm 24mm 18mm;
    background: #fff;
    page-break-after: always;
    break-after: page;
}
.formula-list {
    display: flex;
    flex-direction: column;
    gap: 4mm;
    margin-top: 4mm;
}
.formula-row {
    display: flex;
    align-items: baseline;
    gap: 6mm;
    padding-bottom: 3mm;
    border-bottom: 1px solid #eee;
}
.formula-tex { flex: 0 0 62mm; font-size: 1.15em; }
.formula-desc { font-size: 10.5pt; color: #555; }
.formula-note {
    margin-top: 9mm;
    font-size: 9.5pt;
    font-style: italic;
    color: #777;
}

/* graph + working-space side by side */
.problem-body {
    flex: 1;
    display: flex;
    gap: 4mm;
    min-height: 0;
}
.problem-graph-side {
    flex: 0 0 47%;
    line-height: 0;
}
.problem-graph-side svg { width: 100%; height: auto; }
.problem-body .working-space { min-height: 0; }

/* ── compound: a section of its own that grows with its parts; a printed sheet
   breaks between parts, never inside one ── */
.compound-page {
    display: block;             /* a flex column would shrink the box to fit */
    height: auto;
    min-height: 297mm;
    overflow: visible;
    padding-bottom: 0;          /* else parts ending low push out a blank sheet */
}
.compound-page .problems { display: block; }
.problem.compound {
    display: block;
    break-inside: auto;
    page-break-inside: auto;
    box-decoration-break: clone;   /* the border closes and reopens across sheets */
    -webkit-box-decoration-break: clone;
}
.part {
    margin-top: 5mm;
    padding-top: 3.5mm;
    border-top: 1px solid #ddd;
    break-inside: avoid;
    page-break-inside: avoid;
}
.answer-row.compound { grid-column: 1 / -1; }
.answer-part { font-weight: bold; color: #777; margin-top: 1.5mm; }

@media print {
    /* map each fixed 297mm .page onto exactly one physical sheet: no @page
       margin (the .page padding is the margin), no browser-added splitting. */
    @page       { size: A4; margin: 0; }
    body        { background: none; }
    .page          { margin: 0; }
    .answer-key    { margin: 0; }
    .formula-sheet { margin: 0; }
    /* a compound's sheets take their margins and header from its named @page */
    .compound-page { width: auto; padding: 0; min-height: 0; }
    .compound-page > .page-header { display: none; }
}
"""


def _working_height_mm(marks: int | None) -> int:
    """Ruled working height scaled to the mark load (~9mm per line): 2-mark (or
    unmarked) → 4 lines; 3 → 6; 4+ → 8. Keeps low-mark boxes compact while giving
    multi-step questions room to actually work in."""
    if not marks or marks <= 2:
        return 36
    if marks == 3:
        return 54
    return 72


def _tex_html(body: str) -> str:
    """Escape a LaTeX math body for safe embedding between HTML $$…$$ delimiters.

    KaTeX auto-render reads text-node content *after* the browser's HTML parser
    has run, so a raw ``<`` (e.g. ``10<x``) is consumed as an open tag and the
    closing ``$$`` is swallowed — the whole block then shows as literal source.
    Escaping ``&``/``<``/``>`` to entities makes the parser leave them alone; the
    browser decodes them back to the real characters in the text node, so KaTeX
    still sees ``<`` (a relation) and ``&`` (an array column separator).
    """
    return body.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _memo_step_html(s: str) -> str:
    """One memo line. A bare-LaTeX step (the common case) is the whole line's math,
    wrapped in ``$…$``. A step that already carries ``$…$`` delimiters is mixed
    prose + inline math: the prose is left as HTML so it *wraps* (proof "Given:" /
    "Construction:" lines would otherwise be one non-wrapping ``\\text{}`` box that
    overflows the column), and KaTeX renders the ``$…$`` islands in place."""
    if "$" in s or getattr(s, "prose", False):
        return s
    lifted = _lift_prose(s)
    if lifted is not None:
        return lifted
    return f"${_tex_html(s)}$"


# A \text{} run of at least this many words is prose: lifted out of the maths so a
# phone can wrap it. Shorter runs (a unit, "or", "R") stay in the maths, unchanged.
_PROSE_MIN_WORDS = 2
# a maths piece this short (TeX characters) is kept whole beside lifted prose, so
# "x + y = 7" never breaks after its "="; a longer one may break where KaTeX allows
_WHOLE_MATH_MAX = 40
# commands that take no argument, so a \text{} straight after one is not its argument
_ARGLESS = frozenset(
    "quad qquad Rightarrow Leftarrow Leftrightarrow implies iff therefore because "
    "ldots dots cdots circ checkmark to text".split()
)
# a line whose maths can't be cut at the top level and still render in pieces
_UNCUTTABLE = ("\\left", "\\right", "\\begin", "&", "\\\\")


def _lift_prose(s: str) -> str | None:
    """A bare-LaTeX step with long ``\\text{}`` prose, as the mixed prose +
    ``$…$`` form, so the prose wraps instead of one ``\\text{}`` box overflowing
    the column on a phone. The prose keeps KaTeX's text font (``.mprose``), so
    the line looks the same where it fits; a short maths piece stays whole
    (``.mmath``), so "x + y = 7" never breaks after its "=". None when there is
    nothing to lift, or
    when cutting the maths could change what it renders: a ``\\left``/``\\begin``/
    ``&`` anywhere, a ``\\text{}`` inside braces, after ``^``/``_`` or after a
    command that may take it as an argument, or prose holding any markup."""
    if any(u in s for u in _UNCUTTABLE):
        return None
    pieces: list[tuple[str, str]] = []  # ("math" | "prose", text)
    depth, start, i, lifted = 0, 0, 0, False
    while i < len(s):
        c = s[i]
        if c == "\\" and s.startswith("\\text{", i) and depth == 0:
            end = s.find("}", i + 6)
            body = s[i + 6 : end] if end != -1 else ""
            before = s[start:i].rstrip()
            command = before[before.rfind("\\") + 1 :] if "\\" in before else ""
            liftable = (
                end != -1
                and not any(ch in body for ch in "\\{$")
                and len(body.split()) >= _PROSE_MIN_WORDS
                and not before.endswith(("^", "_"))
                and not (
                    command.isalpha()
                    and before.endswith(command)
                    and command not in _ARGLESS
                )
            )
            if liftable:
                pieces.append(("math", s[start:i]))
                pieces.append(("prose", body))
                i = start = end + 1
                lifted = True
                continue
        if c == "\\":
            i += 2  # an escaped character (\{, \}, \,) is never a brace
            continue
        depth += {"{": 1, "}": -1}.get(c, 0)
        i += 1
    if not lifted or depth != 0:
        return None
    pieces.append(("math", s[start:]))
    out = []
    for kind, text in pieces:
        if kind == "prose":
            out.append(f'<span class="mprose">{html.escape(text, quote=False)}</span>')
        elif text.strip():
            lead = " " if text[:1].isspace() else ""
            trail = " " if text[-1:].isspace() else ""
            tex = text.strip()
            if tex.endswith("\\"):  # a "\ " space: keep the space it escapes
                tex += " "
            math = f"${_tex_html(tex)}$"
            if len(tex) <= _WHOLE_MATH_MAX:
                math = f'<span class="mmath">{math}</span>'
            out.append(f"{lead}{math}{trail}")
        elif text:
            out.append(" ")
    return "".join(out)


def _problem_html(n: int, card: ProblemCard) -> str:
    """One question box. A compound's box holds its stem (and figure) once, then
    each numbered part with its own marks, givens and working space; its stem
    gets working space only beside a figure."""
    if card.graph_svg:
        body = (
            '<div class="problem-body">'
            f'<div class="problem-graph-side">{card.graph_svg}</div>'
            '<div class="working-space"></div>'
            "</div>"
        )
    elif card.subparts:
        body = ""
    else:
        body = _answer_space_html(str(n), card.response, card.marks)
    parts = "".join(
        '<div class="part">'
        f'<div class="problem-label">{n}.{sp.suffix}{_marks_html(sp.marks)}</div>'
        f'<div class="problem-instruction">{sp.instruction}</div>'
        f"{_equation_html(sp.display_math)}"
        f"{_answer_space_html(f'{n}.{sp.suffix}', sp.response, sp.marks)}"
        "</div>"
        for sp in card.subparts or []
    )
    return (
        f'<div class="{"problem compound" if card.subparts else "problem"}">'
        f'<div class="problem-label">Question {n}{_marks_html(card.marks)}</div>'
        f'<div class="problem-instruction">{card.instruction}</div>'
        f"{_equation_html(card.display_math)}"
        f"{body}{parts}"
        "</div>"
    )


def _answer_space_html(number: str, response, marks: int | None) -> str:
    """Where a question is answered: working space sized by its marks, or the
    layout its item kind gives (``worksheets.items``)."""
    if response is not None:
        return response.question_html(number)
    h = _working_height_mm(marks)
    return f'<div class="working-space" style="height:{h}mm"></div>'


def _marks_html(marks: int | None) -> str:
    if not marks:
        return ""
    return (
        f'<span class="problem-marks">({marks} '
        f"{'mark' if marks == 1 else 'marks'})</span>"
    )


def _equation_html(display_math: str) -> str:
    # display_math is the problem's givens for sequences/algebra/geometry, but is
    # blank for finance (the stem is self-contained; the formula lives on the
    # front sheet), so the equation row is omitted when there's nothing to show.
    if not display_math:
        return ""
    return f'<div class="problem-equation">$${_tex_html(display_math)}$$</div>'


def _compound_page_html(n: int, card: ProblemCard, title: str) -> str:
    """A compound's own section: it grows with its parts (and breaks across printed
    sheets between parts) where a fixed page would clip them."""
    header = f"<h1>{title}</h1><span>Question {n}</span>"
    return (
        f"<style>{_compound_sheet_css(n, title)}</style>"
        f'<section class="page compound-page" style="page: compound-{n}">'
        f'<div class="page-header">{header}</div>'
        f'<div class="problems">{_problem_html(n, card)}</div>'
        "</section>\n"
    )


def _css_string(text: str) -> str:
    """``text`` as a quoted CSS string."""
    escaped = text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\a ")
    return f'"{escaped}"'


def _compound_sheet_css(n: int, title: str) -> str:
    """The printed sheets of compound ``n``: each, not just the first, carries the
    page header in its top margin, and each has the page's margins. Screen shows
    the section's own header instead (see the print rules in ``_CSS``)."""
    box = (
        "vertical-align: bottom; padding-bottom: 3.5mm; margin-bottom: 6mm;"
        " border-bottom: 1.5px solid #444;"
    )
    return (
        f"@page compound-{n} {{ size: A4; margin: 37mm 24mm 18mm;"
        f" @top-left {{ content: {_css_string(title)}; {box}"
        ' font: bold 12.5pt Georgia, "Times New Roman", serif; color: #111; }'
        f" @top-right {{ content: {_css_string(f'Question {n}')}; {box}"
        ' font: 9pt Georgia, "Times New Roman", serif; color: #666; } }'
    )


def _page_html(
    cards: list[ProblemCard],
    offset: int,
    page_n: int,
    total_pages: int,
    title: str,
) -> str:
    problems = "".join(_problem_html(offset + i + 1, c) for i, c in enumerate(cards))
    return (
        '<section class="page">'
        '<div class="page-header">'
        f"<h1>{title}</h1>"
        f"<span>Page {page_n} of {total_pages}</span>"
        "</div>"
        f'<div class="problems">{problems}</div>'
        "</section>\n"
    )


def _formula_sheet_html(title: str, rows: list[tuple[str, str]]) -> str:
    items = "".join(
        f'<div class="formula-row">'
        f'<div class="formula-tex">$${_tex_html(tex)}$$</div>'
        f'<div class="formula-desc">{desc}</div>'
        f"</div>"
        for tex, desc in rows
    )
    return (
        '<section class="formula-sheet">'
        '<div class="page-header">'
        f"<h1>{title} — Formula Sheet</h1>"
        "<span>Provided</span>"
        "</div>"
        f'<div class="formula-list">{items}</div>'
        '<p class="formula-note">These formulae are provided. Part of the skill '
        "is choosing the right one — none are printed alongside the questions.</p>"
        "</section>\n"
    )


def _answer_key_html(cards: list[ProblemCard]) -> str:
    def _steps_html(steps: list[str]) -> str:
        return "".join(f"<div>{_memo_step_html(s)}</div>" for s in steps)

    def _card_steps_html(n: int, card: ProblemCard) -> str:
        # a compound's memo is each part's, under the part's number
        return _steps_html(card.worked_steps) + "".join(
            f'<div class="answer-part">{n}.{sp.suffix}</div>'
            f"{_steps_html(sp.memo_steps)}"
            for sp in card.subparts or []
        )

    def _key_marks_html(card: ProblemCard) -> str:
        if not card.marks:
            return ""
        return f'<span class="answer-marks">[{card.marks}]</span>'

    rows = "".join(
        f'<div class="{"answer-row compound" if c.subparts else "answer-row"}">'
        f'<span class="answer-num">{i + 1}.</span>'
        f'<div class="answer-steps">{_card_steps_html(i + 1, c)}</div>'
        f"{_key_marks_html(c)}"
        f"</div>"
        for i, c in enumerate(cards)
    )
    return (
        '<section class="answer-key">'
        "<h2>Worked Answers</h2>"
        f'<div class="answer-grid">{rows}</div>'
        "</section>\n"
    )


# Each problem box is ~68mm tall (label + instruction + equation + 36mm ruled
# space + padding + inter-box gap); a page has ~243mm of content height after the
# margins and header.  Beyond 3 boxes the last one is clipped by overflow:hidden.
_MAX_PER_PAGE = 3


def _sections_html(cards: list[ProblemCard], per_page: int, title: str) -> str:
    """The question sections in card order. Each run of flat cards fills fixed
    pages ``per_page`` at a time, numbered among the fixed pages; a compound takes
    a growing section of its own, since its parts would overflow a fixed page."""
    # (offset, cards) per fixed page, or (offset, None) for a compound's section
    blocks: list[tuple[int, list[ProblemCard] | None]] = []
    run_start = 0
    for i, card in enumerate([*cards, None]):
        if card is None or card.subparts:
            blocks.extend(
                (p, cards[p : min(p + per_page, i)])
                for p in range(run_start, i, per_page)
            )
            if card is not None:
                blocks.append((i, None))
            run_start = i + 1
    n_pages = sum(1 for _, page in blocks if page is not None)
    html, page_n = [], 0
    for offset, page in blocks:
        if page is None:
            html.append(_compound_page_html(offset + 1, cards[offset], title))
        else:
            page_n += 1
            html.append(_page_html(page, offset, page_n, n_pages, title))
    return "".join(html)


def build_html(
    title: str,
    cards: list[ProblemCard],
    per_page: int = 2,
    formula_sheet: list[tuple[str, str]] | None = None,
) -> str:
    if per_page > _MAX_PER_PAGE:
        print(
            f"warning: --per-page {per_page} exceeds the {_MAX_PER_PAGE}-box page "
            f"capacity; boxes past #{_MAX_PER_PAGE} will be clipped. "
            f"Use --per-page {_MAX_PER_PAGE} or fewer.",
            file=sys.stderr,
        )
    sheet = _formula_sheet_html(title, formula_sheet) if formula_sheet else ""
    body = sheet + _sections_html(cards, per_page, title) + _answer_key_html(cards)
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '<meta charset="UTF-8">\n'
        f"<title>{title}</title>\n"
        f"{inline_style()}\n"
        f"<style>{_CSS}</style>\n"
        "</head>\n<body>\n" + prerender_body(body) + "</body>\n</html>\n"
    )


# ── generation helpers ────────────────────────────────────────────────────────


def _generate_cards(
    engine: Engine,
    entry: WorksheetEntry,
    rng: random.Random,
    n: int,
    long_count: int,
    template_kwargs: dict | None = None,
) -> list[ProblemCard]:
    """``template_kwargs`` reaches the template as-is — how a paper slot asks for a
    presentation the template offers (e.g. an equation printed un-rearranged). A
    template that does not accept the keyword raises, which is the intent: naming a
    presentation that does not exist is a misconfiguration, not a silent default."""
    if entry.sequence_fn is not None:
        params_list = entry.sequence_fn(rng, n)
    else:
        params_list = _generate_unique_retry(engine, entry.problem.id, rng, n)
    cards = []
    for i in range(len(params_list)):
        card = entry.template(
            params_list[i],
            detail="full" if i < long_count else "short",
            **(template_kwargs or {}),
        )
        set_card_marks(card, entry)
        cards.append(card)
    return cards


def set_card_marks(card: ProblemCard, entry: WorksheetEntry) -> None:
    """Fill in what a freshly templated card is worth, in place.

    A template may price its own card; where it does not, the price comes from the
    problem's verifier_spec. This is the one place that rule lives, so anything
    that instantiates a card outside a worksheet (see ``worksheets.variants``)
    reports the same marks the worksheet would print."""
    if card.subparts:
        # a compound is worth its parts' headline marks, not just the graded ones
        card.marks = sum(sp.marks for sp in card.subparts)
    elif card.marks is None:
        card.marks = _problem_marks(entry.problem)


def _problem_marks(problem: object) -> int | None:
    """Total marks for a problem, summed across a multi-step verifier_spec.

    verifier_spec is either a single dict or a list of per-step dicts; each
    contributes ``marks_possible`` (default 1).  Returns None if absent.
    """
    spec = getattr(problem, "verifier_spec", None)
    if spec is None:
        return None
    steps = spec if isinstance(spec, list) else [spec]
    return sum(int(s.get("marks_possible", 1)) for s in steps)


def _generate_unique_retry(
    engine: Engine,
    problem_id: str,
    rng: random.Random,
    n: int,
    max_retries: int = 50,
) -> list[dict]:
    # F1 runtime gate. If this problem type declares an in-scope predicate, an
    # out-of-scope draw is rejected exactly like a duplicate — dropped and retried —
    # so a pedagogically-wrong instance never reaches the worksheet. A type with no
    # predicate is drawn uniqueness-only, identical to before. The predicate reads the
    # *presented* instance, independent of construction (see scope_predicates.py).
    predicate = PREDICATES.get(problem_id)
    seen: set[str] = set()
    result: list[dict] = []
    for _ in range(n):
        params = None
        fallback = None  # last in-scope (or, ungated, last) candidate — see below
        for _ in range(max_retries):
            candidate = engine.instantiate(problem_id, seed=rng.randint(0, 2**31))
            if predicate is not None and verdict(problem_id, predicate, candidate):
                continue  # out of scope: reject like a duplicate, keep drawing
            fallback = (
                candidate  # in scope (or ungated): safe to emit if uniqueness fails
            )
            key = str(
                sorted(
                    (k, v) for k, v in candidate.params.items() if isinstance(v, str)
                )
            )
            if key not in seen:
                seen.add(key)
                params = candidate.params
                break
        if params is None:
            if fallback is None:
                # Every draw was out of scope. Never silently emit one — raise loudly
                # with the last instance's reasons (a genuine authoring bug: the draw
                # space and the predicate disagree). Only reachable when gated.
                raise ScopeViolationError(
                    candidate.spec.id,
                    dict(candidate.params),
                    verdict(problem_id, predicate, candidate),
                    seed=candidate.seed,
                )
            # Ran out of *unique* in-scope draws — uniqueness is best-effort, so emit
            # an in-scope duplicate rather than fail (unchanged for ungated types).
            params = fallback.params
        result.append(params)
    return result


# ── PDF export ────────────────────────────────────────────────────────────────


def _find_chrome() -> str | None:
    """Locate a Chrome/Chromium binary for headless PDF printing."""
    import shutil

    for name in (
        "chromium",
        "chromium-browser",
        "google-chrome",
        "google-chrome-stable",
        "chrome",
    ):
        found = shutil.which(name)
        if found:
            return found
    # Playwright-managed Chromium (installed in the user cache)
    cache = Path.home() / ".cache" / "ms-playwright"
    if cache.is_dir():
        matches = sorted(cache.glob("chromium*/chrome-linux*/chrome"))
        if matches:
            return str(matches[-1])
    return None


# A headless Chrome print or DOM dump peaks at ~0.5GB (measured PSS). With
# $PIT_CHROME_SLOTS set, at most that many run at once across every process on
# the machine; the test suite sets it from its memory budget (tests/conftest.py).
_CHROME_SLOTS_DIR = Path(tempfile.gettempdir()) / "pit-chrome-slots"


@contextlib.contextmanager
def _chrome_slot(
    slots: int | None = None, lock_dir: Path = _CHROME_SLOTS_DIR
) -> Iterator[None]:
    """Hold one of *slots* lock files for the block, waiting until one is free.

    *slots* defaults to ``$PIT_CHROME_SLOTS``; unset or 0 means no cap. The
    locks are ``flock``s, so a crashed holder frees its slot.
    """
    if slots is None:
        slots = int(os.environ.get("PIT_CHROME_SLOTS", "0"))
    if slots <= 0:
        yield
        return
    lock_dir.mkdir(parents=True, exist_ok=True)
    while True:
        for i in range(slots):
            with open(lock_dir / f"slot-{i}", "w") as f:
                try:
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    continue
                yield  # closing f on the way out releases the lock
                return
        time.sleep(0.1)


def run_chrome(args: list[str], **run_kwargs) -> subprocess.CompletedProcess:
    """Run headless Chrome with *args*, holding a Chrome slot while it runs.

    Every Chrome launch goes through here, so the slot cap covers them all.
    """
    chrome = _find_chrome()
    if chrome is None:
        raise RuntimeError(
            "no Chrome/Chromium found; install chromium or run "
            "'playwright install chromium'"
        )
    with _chrome_slot():
        return subprocess.run(
            [chrome, "--headless", "--disable-gpu", "--no-sandbox", *args],
            **run_kwargs,
        )


def html_to_pdf(html_path: Path, pdf_path: Path) -> None:
    """Render an HTML worksheet to PDF via headless Chrome.

    The HTML is fully self-contained (KaTeX inlined), so no network is needed;
    a virtual-time budget lets KaTeX finish typesetting before the print snapshot.
    """
    run_chrome(
        [
            "--no-pdf-header-footer",
            "--virtual-time-budget=5000",
            f"--print-to-pdf={pdf_path}",
            html_path.resolve().as_uri(),
        ],
        check=True,
        capture_output=True,
    )


# ── CLI ───────────────────────────────────────────────────────────────────────


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate an HTML practice worksheet.")
    ap.add_argument(
        "n",
        type=int,
        nargs="?",
        default=None,
        help="Number of problems (ignored when --bundle is given)",
    )
    ap.add_argument(
        "--bundle",
        default=None,
        choices=list(BUNDLES),
        help="Generate a curated multi-topic worksheet instead of N of one type",
    )
    ap.add_argument(
        "--problem",
        default="monic_factorise",
        choices=list(TEMPLATES),
        metavar="PROBLEM",
        help=f"Problem type: {', '.join(TEMPLATES)}",
    )
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--title", default="Factorisation Practice")
    ap.add_argument("--per-page", type=int, default=2, dest="per_page")
    ap.add_argument("--output", default="worksheet.html")
    ap.add_argument(
        "--pdf",
        action="store_true",
        help="Also render a PDF next to the HTML (via headless Chrome)",
    )
    ap.add_argument(
        "--long",
        type=int,
        default=None,
        dest="long_count",
        metavar="N",
        help=(
            "First N problems get full 6-step worked answer; "
            "rest use 3-step short form."
        ),
    )
    args = ap.parse_args()

    engine = Engine(registry=InMemoryRegistry(REGISTRY))
    rng = random.Random(args.seed)

    if args.bundle is not None:
        cards = []
        for pid, count in BUNDLES[args.bundle]:
            cards.extend(_generate_cards(engine, PROBLEMS[pid], rng, count, count))
        label = f"bundle '{args.bundle}' ({len(cards)} problems)"
        problem_ids = [pid for pid, _ in BUNDLES[args.bundle]]
    else:
        if args.n is None:
            ap.error("provide N (number of problems) or --bundle")
        entry = PROBLEMS[args.problem]
        long_count = args.long_count if args.long_count is not None else args.n
        cards = _generate_cards(engine, entry, rng, args.n, long_count)
        label = f"{args.n} problems ({args.problem})"
        problem_ids = [args.problem]

    html = build_html(
        args.title,
        cards,
        per_page=args.per_page,
        formula_sheet=_formula_sheet_for(problem_ids),
    )
    html_path = Path(args.output)
    html_path.write_text(html, encoding="utf-8")
    print(f"Wrote {label} → {args.output}")

    if args.pdf:
        pdf_path = html_path.with_suffix(".pdf")
        html_to_pdf(html_path, pdf_path)
        print(f"Wrote PDF → {pdf_path}")


if __name__ == "__main__":
    main()
