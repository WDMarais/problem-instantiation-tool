"""
A4 print renderer for acquisition sheets.

Takes a SheetData and returns a complete HTML string (two pages, print-ready).
Section B accepts an optional note for renderer-level label annotations.
"""

from __future__ import annotations

from content.renderers.katex_static import inline_style, prerender_body
from content.sheet import (
    CollapsedEx,
    FiveStep,
    FourStep,
    PracticeEx,
    SheetData,
    SixStep,
    ThreeStep,
)

_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: Georgia, "Times New Roman", serif; background: #ddd; color: #111; }

.page {
    width: 210mm; height: 297mm;
    margin: 8mm auto; padding: 16mm 18mm 14mm;
    background: #fff;
    display: flex; flex-direction: column;
    overflow: hidden;
    page-break-after: always; break-after: page;
}

.page-header {
    border-bottom: 1.5px solid #444;
    padding-bottom: 3mm; margin-bottom: 4mm;
    display: flex; justify-content: space-between; align-items: baseline;
    flex-shrink: 0;
}
.page-header h1 { font-size: 12pt; font-weight: bold; }
.page-header h1 .katex { font-size: 1.1em; }  /* KaTeX's 1.21em dwarfs the words */
.page-header > span { font-size: 9pt; color: #666; }  /* not the heading's maths */

.balance-caption {
    font-size: 9pt; color: #444; font-style: italic;
    border-left: 3px solid #2563EB; padding-left: 5px;
    margin-bottom: 5mm; flex-shrink: 0; line-height: 1.5;
}

.section-label {
    font-size: 7.5pt; font-weight: bold; text-transform: uppercase;
    letter-spacing: 0.07em; color: #888;
    margin-bottom: 2mm; padding-bottom: 1mm; border-bottom: 1px solid #ececec;
    flex-shrink: 0;
}

.examples-grid {
    display: grid; grid-template-columns: 1fr 1fr;
    align-items: start;
    gap: 2.5mm 10mm; margin-bottom: 5mm; flex-shrink: 0;
}
.worked-ex {
    display: flex; flex-direction: column; gap: 1.5mm;
    padding: 2mm 0 2mm 3mm; border-left: 2px solid #ddd;  /* the gap pads the right */
}
.worked-step { font-size: 12pt; line-height: 1.4; }
.worked-step.intermediate {
    color: #888; font-style: italic; font-size: 10.5pt;
    display: flex; align-items: baseline; gap: 3mm;
}
.model-ref {
    font-size: 7pt; font-style: normal; color: #bbb;
    white-space: nowrap; flex-shrink: 0;
}
.worked-step.result {
    font-weight: bold;
    border-top: 1px solid #eee; margin-top: 0.5mm; padding-top: 0.5mm;
}

.collapsed-grid { display: grid; gap: 3.5mm 6mm; flex-shrink: 0; }
.collapsed-ex {
    font-size: 11.5pt; line-height: 1.55;
    display: flex; align-items: baseline;
}
.collapsed-num {
    font-size: 7.5pt; font-weight: bold; color: #bbb;
    width: 5mm; flex-shrink: 0;
}
.nowrap { white-space: nowrap; }

.practice-intro {
    font-size: 8.5pt; color: #555; margin-bottom: 3mm; flex-shrink: 0;
}
.practice-grid {
    display: grid; grid-template-columns: repeat(4, 1fr);
    gap: 3mm 5mm; flex-shrink: 0;
}
.practice-item { display: flex; flex-direction: column; gap: 1mm; }
.practice-num { font-size: 7.5pt; font-weight: bold; color: #bbb; }
.practice-num.starred { color: #2563EB; }
.star { font-size: 10pt; }
.practice-eq { font-size: 11pt; line-height: 1.3; }
.answer-box {
    height: 10mm; border: 1px solid #bbb; border-radius: 1px;
    margin-top: auto; background: #fafafa;  /* auto: boxes line up along a row */
}

.practice-def { font-size: 11pt; line-height: 1.3; }
.practice-call {
    display: flex; align-items: center; gap: 1.5mm;
    margin-top: 1.5mm; font-size: 11pt;
    white-space: nowrap;  /* a long call squeezes the box, never breaks */
}
.answer-box-inline {
    height: 8mm; width: 20mm; min-width: 14mm;
    border: 1px solid #bbb; border-radius: 1px; background: #fafafa;
}

.answers-block {
    margin-top: auto; padding-top: 3.5mm; border-top: 1px dashed #ccc;
    flex-shrink: 0;
}
.answers-label {
    font-size: 7.5pt; font-weight: bold; color: #888;
    text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 2mm;
}
.answers-grid {
    display: grid; grid-template-columns: repeat(4, 1fr);
    gap: 1.5mm 6mm;
}
.answer-entry {
    font-size: 11pt; display: flex; gap: 2mm; align-items: baseline;
    white-space: nowrap;
}
.answer-entry .n { font-weight: bold; color: #bbb; min-width: 5mm; }

@media print {
    /* .page carries its own margins as padding; Chrome's default page margins
       on top would push each 297mm .page onto two sheets */
    @page { size: A4; margin: 0; }
    body { background: none; }
    .page { margin: 0; }
}
"""


def _eq_divs(equation: str) -> str:
    """Render equation as one or more worked-step divs. Split on literal \\n."""
    return "".join(
        f'<div class="worked-step">${line}$</div>' for line in equation.split("\n")
    )


def _render_three(ex: ThreeStep) -> str:
    return (
        '<div class="worked-ex">'
        + _eq_divs(ex.equation)
        + f'<div class="worked-step">${ex.operation}$</div>'
        f'<div class="worked-step result">${ex.result}$</div>'
        "</div>"
    )


def _render_four(ex: FourStep) -> str:
    ref_html = (
        f'<span class="model-ref">&#8594; {ex.model_ref}</span>' if ex.model_ref else ""
    )
    return (
        '<div class="worked-ex">'
        + _eq_divs(ex.equation)
        + f'<div class="worked-step">${ex.operation}$</div>'
        f'<div class="worked-step intermediate">${ex.intermediate}${ref_html}</div>'
        f'<div class="worked-step result">${ex.result}$</div>'
        "</div>"
    )


def _render_five(ex: FiveStep) -> str:
    return (
        '<div class="worked-ex">'
        + _eq_divs(ex.equation)
        + f'<div class="worked-step">${ex.op1}$</div>'
        f'<div class="worked-step intermediate">${ex.mid}$</div>'
        f'<div class="worked-step">${ex.op2}$</div>'
        f'<div class="worked-step result">${ex.result}$</div>'
        "</div>"
    )


def _render_six(ex: SixStep) -> str:
    return (
        '<div class="worked-ex">'
        + _eq_divs(ex.equation)
        + f'<div class="worked-step">${ex.op1}$</div>'
        f'<div class="worked-step intermediate">${ex.mid1}$</div>'
        f'<div class="worked-step">${ex.op2}$</div>'
        f'<div class="worked-step intermediate">${ex.mid2}$</div>'
        f'<div class="worked-step result">${ex.result}$</div>'
        "</div>"
    )


def _render_detailed(ex: ThreeStep | FourStep | FiveStep | SixStep) -> str:
    if isinstance(ex, SixStep):
        return _render_six(ex)
    if isinstance(ex, FiveStep):
        return _render_five(ex)
    if isinstance(ex, FourStep):
        return _render_four(ex)
    return _render_three(ex)


def _render_collapsed(ex: CollapsedEx, n: int | None = None) -> str:
    num_html = f'<span class="collapsed-num">{n}.</span>' if n is not None else ""
    # Two unbreakable halves: a line too long for its column wraps at the arrow,
    # never inside the equation or the answer. The number hangs in its own gutter
    # so a wrapped arrow lines up under the equation.
    return (
        f'<div class="collapsed-ex">{num_html}<div>'
        # the arrow opens a new formula, so it loses its left relation space: \;\;
        f'<span class="nowrap">${ex.equation} \\;\\;$</span><wbr>'
        f'<span class="nowrap">$\\Rightarrow\\; {ex.answer}$</span>'
        f"</div></div>"
    )


def _render_practice_item(i: int, ex: PracticeEx) -> str:
    starred = ex.answer is not None
    num_class = "practice-num starred" if starred else "practice-num"
    label = f'{i}.<span class="star">*</span>' if starred else f"{i}."
    if ex.equation2 is not None:
        return (
            f'<div class="practice-item">'
            f'<div class="{num_class}">{label}</div>'
            f'<div class="practice-eq">${ex.equation}$</div>'
            f'<div class="practice-eq">${ex.equation2}$</div>'
            f'<div class="practice-call">'
            f"<span>${ex.answer_var} = $</span>"
            f'<span class="answer-box-inline"></span>'
            f"</div>"
            f"</div>"
        )
    if ex.definition is not None and ex.call_expr is not None:
        return (
            f'<div class="practice-item">'
            f'<div class="{num_class}">{label}</div>'
            f'<div class="practice-def">${ex.definition}$</div>'
            f'<div class="practice-call">'
            f"<span>${ex.call_expr} = $</span>"
            f'<span class="answer-box-inline"></span>'
            f"</div>"
            f"</div>"
        )
    return (
        f'<div class="practice-item">'
        f'<div class="{num_class}">{label}</div>'
        f'<div class="practice-eq">${ex.equation}$</div>'
        f'<div class="answer-box"></div>'
        f"</div>"
    )


def _render_answer_entry(i: int, ex: PracticeEx) -> str:
    if ex.answer is None:
        return ""
    return (
        f'<div class="answer-entry">'
        f'<span class="n">{i}.</span>'
        f"<span>${ex.answer}$</span>"
        f"</div>"
    )


# Not a count: the examples' lines include simplifications, so "six steps" for
# what the caption calls three moves would contradict it.
_SECTION_A_LABEL = "A: Worked examples: every step shown"


def _section_b_label(note: str) -> str:
    base = "B: Shorthand: same idea in one step"
    if not note:
        return base
    styled = (
        f'<span style="font-weight:normal;text-transform:none;'
        f'letter-spacing:0;color:#aaa">({note})</span>'
    )
    return f"{base} {styled}"


def _heading(data: SheetData) -> str:
    return f"${data.form}$ &mdash; {data.title}" if data.form else data.title


def _page1(data: SheetData, section_b_note: str) -> str:
    detailed_html = "".join(_render_detailed(d) for d in data.detailed)
    collapsed_html = "".join(
        _render_collapsed(c, i) for i, c in enumerate(data.collapsed, 1)
    )
    return (
        '<section class="page">'
        '<div class="page-header">'
        f"<h1>{_heading(data)}</h1>"
        "<span>Page 1 of 2</span>"
        "</div>"
        f'<div class="balance-caption">{data.caption}</div>'
        f'<div class="section-label">{_SECTION_A_LABEL}</div>'
        f'<div class="examples-grid">{detailed_html}</div>'
        f'<div class="section-label">{_section_b_label(section_b_note)}</div>'
        '<div class="collapsed-grid" '
        f'style="grid-template-columns: repeat({data.collapsed_cols}, 1fr);">'
        f"{collapsed_html}</div>"
        "</section>\n"
    )


def _page2(data: SheetData) -> str:
    practice_html = "".join(
        _render_practice_item(i, ex) for i, ex in enumerate(data.practice, 1)
    )
    answers_html = "".join(
        _render_answer_entry(i, ex) for i, ex in enumerate(data.practice, 1)
    )
    return (
        '<section class="page">'
        '<div class="page-header">'
        f"<h1>{_heading(data)}</h1>"
        "<span>Page 2 of 2</span>"
        "</div>"
        '<div class="section-label">C: Your turn</div>'
        f'<div class="practice-intro">'
        + (
            data.practice_intro
            if data.practice_intro
            else (
                "Solve for $x$. Show your working on a separate sheet "
                "and write only your final answer in the box. "
                'Problems marked <span class="star">*</span> '
                "have answers at the bottom. "
                "Some answers are negative &mdash; check your sign."
            )
        )
        + "</div>"
        '<div class="practice-grid" '
        f'style="grid-template-columns: repeat({data.practice_cols}, 1fr);">'
        f"{practice_html}</div>"
        '<div class="answers-block">'
        '<div class="answers-label">Answers: starred problems</div>'
        '<div class="answers-grid" '
        f'style="grid-template-columns: repeat({data.practice_cols}, 1fr);">'
        f"{answers_html}</div>"
        "</div>"
        "</section>\n"
    )


def build_html(data: SheetData, *, section_b_note: str = "") -> str:
    body = _page1(data, section_b_note) + _page2(data)
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '<meta charset="UTF-8">\n'
        # the head isn't prerendered: a title's lone $x$ reads fine as plain x
        f"<title>{data.title.replace('$', '')}</title>\n"
        f"{inline_style()}\n"
        f"<style>{_CSS}</style>\n"
        "</head>\n<body>\n" + prerender_body(body) + "</body>\n</html>\n"
    )
