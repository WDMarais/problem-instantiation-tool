"""The site's shell: the one header nav every page carries, and a page to put in it.

``with_nav`` adds the nav to a page rendered elsewhere (a paper, a sheet, a check).
``page`` makes a whole page of the site's own, for text and forms: the home of
anything new under /me, /teachers or /settings. A new page is a route in its own
module, and needs nothing from ``demo.app``:

    from demo.shell import ME, page

    @router.get("/me/results")
    def results() -> HTMLResponse:
        return HTMLResponse(page("My results", "<section>…</section>", area=ME))

No inline script or on...= attribute goes in a body: the site's policy stops it
(``demo/headers.py``). Put script in demo/static/ and pass its tag as *script*.
"""

from __future__ import annotations

import html

from demo.assets import static, with_asset_versions

PAPERS = "/"
TEACHERS = "/teachers"
ME = "/me"
SETTINGS = "/settings"
HELP = "/help"

# In the nav's order: its address, its name, and the words a phone has no room for.
_AREAS = (
    (PAPERS, "Papers", ""),
    (TEACHERS, "Teachers", " and tutors"),
    (ME, "My page", ""),
    (SETTINGS, "Settings", ""),
    (HELP, "Help", ""),
)

# the light/dark pick made in Settings or on a paper, applied before a page first
# paints
THEME_PICKED = (
    "<script>try{var t=localStorage.getItem('pit-theme');"
    "if(t==='dark'||t==='light')document.documentElement.dataset.theme=t"
    "}catch(e){}</script>"
)
# The tool shows a paper in a frame, under its own nav: the paper's nav is hidden
# there (nav.css), decided before it paints.
FRAMED = (
    "<script>if(self!==top)document.documentElement.classList.add('framed')</script>"
)


class UnknownAreaError(ValueError):
    """A page names an area that the nav doesn't list."""


class PageHasNoHeadError(ValueError):
    """A rendered page has no ``</head>`` to put the light/dark pick before."""


class PageHasNoBodyError(ValueError):
    """A rendered page has no plain ``<body>`` to put the nav at the top of."""


def nav(area: str | None = None, *, tool: str = "", home: str = "/home") -> str:
    """The header nav, *area* marked as the one the reader is in (None: in none).

    *tool* is the tool's address, for the landing page on its own host; *home* is
    where the brand leads.
    """
    if area is not None and area not in {path for path, _, _ in _AREAS}:
        raise UnknownAreaError(f"{area!r} is not an area of the nav")
    links = "".join(
        f'<li><a href="{tool}{path}"'
        + (' aria-current="page"' if path == area else "")
        + f">{name}"
        + (f'<span class="sn-long">{more}</span>' if more else "")
        + "</a></li>"
        for path, name, more in _AREAS
    )
    return (
        f'<link rel="stylesheet" href="{static("nav.css")}">{FRAMED}'
        '<nav class="site-nav" aria-label="Site">'
        f'<a class="sn-brand" href="{home}">Chunking Tools '
        '<span class="product">· Exam Papers</span> '
        '<span class="beta">Beta</span></a>'
        f"<ul>{links}</ul></nav>"
    )


def with_theme(page: str) -> str:
    """*page* with the reader's light/dark pick applied before it first paints."""
    if THEME_PICKED in page:
        return page
    if "</head>" not in page:
        raise PageHasNoHeadError(f"no </head> in {page[:60]!r}")
    return page.replace("</head>", f"{THEME_PICKED}</head>", 1)


def with_nav(page: str, area: str | None = None) -> str:
    """*page*, a rendered document, with the nav at the top of its body, and the
    reader's light/dark pick applied."""
    if "<body>" not in page:
        raise PageHasNoBodyError(f"no <body> in {page[:60]!r}")
    return with_theme(page).replace("<body>", f"<body>{nav(area)}", 1)


def page(
    title: str, body: str, *, area: str | None, head: str = "", script: str = ""
) -> str:
    """A page of the site's own: *body* (HTML, ``<section>`` by ``<section>``) under
    the nav and the heading *title* (plain text)."""
    name = html.escape(title)
    return with_nav(
        with_asset_versions(
            '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="UTF-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f"<title>{name} · Chunking Tools</title>\n"
            f'<link rel="stylesheet" href="/static/home.css">\n{head}'
            "</head>\n<body>\n"
            f'<main class="help">\n<div class="hero"><h1>{name}</h1></div>\n'
            f"{body}\n</main>\n{script}</body>\n</html>\n"
        ),
        area,
    )
