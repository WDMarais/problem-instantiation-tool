"""A long ``\\text{}`` run in a bare-LaTeX memo line is lifted out as prose, so a
phone wraps it, and nothing is lifted where cutting the maths could change it."""

from worksheets.generate import _lift_prose, _memo_step_html


def test_a_whole_prose_line_becomes_one_prose_span():
    assert _lift_prose(r"\text{one mark of the two instead}") == (
        '<span class="mprose">one mark of the two instead</span>'
    )


def test_maths_around_the_prose_stays_maths():
    got = _lift_prose(r"R \text{ where the arcs cross; } QR")
    assert got == (
        '<span class="mmath">$R$</span>'
        ' <span class="mprose"> where the arcs cross; </span>'
        ' <span class="mmath">$QR$</span>'
    )


def test_brackets_hold_the_prose_without_spaces():
    got = _lift_prose(r"q = -1 \quad (\text{D lies on the asymptote})")
    assert got == (
        r'<span class="mmath">$q = -1 \quad ($</span>'
        '<span class="mprose">D lies on the asymptote</span>'
        '<span class="mmath">$)$</span>'
    )


def test_short_runs_stay_in_the_maths():
    for line in (r"16{,}87\text{ m}", r"x = 14 \text{ or } x = 17", r"\text{R}\,910"):
        assert _lift_prose(line) is None, line
        assert _memo_step_html(line) == f"${line}$"


def test_an_escaped_space_before_the_prose_is_kept():
    got = _lift_prose(r"PQ = 9.8\ \text{cm on the map (accept 9.7 to 9.9)}")
    assert got.startswith(r'<span class="mmath">$PQ = 9.8\ $</span> ')


def test_prose_is_escaped_and_maths_keeps_its_entities():
    got = _lift_prose(r"x < 3 \text{ so a < b holds here}")
    assert got == (
        '<span class="mmath">$x &lt; 3$</span>'
        ' <span class="mprose"> so a &lt; b holds here</span>'
    )


def test_no_cut_where_the_pieces_would_not_render_alone():
    for line in (
        r"\left(\text{the first part here}\right)",
        r"\begin{array}{c}\text{a b c}\end{array}",
        r"x_\text{the largest one here}",
        r"\hat\text{the angle at A}",
        r"\frac{1}{\text{three whole words}}",
        r"\text{see \(x\) and more words}",
    ):
        assert _lift_prose(line) is None, line


def test_a_line_with_its_own_delimiters_is_left_alone():
    line = r"Given: $AB = CD$ and more words here"
    assert _memo_step_html(line) == line
