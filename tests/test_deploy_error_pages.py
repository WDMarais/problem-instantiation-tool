"""
nginx's error pages (busy, too fast, restarting) are files, deploy/errors/*.html,
served through one snippet, deploy/nginx-errors.conf, that both vhosts include. These
pin that both include it, that no page is left inline in a template, that the snippet
and box.py agree on where the pages go, and that each page still says what it said
when it was an inline `return`.
"""

from __future__ import annotations

import importlib.util
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "deploy_box", Path(__file__).resolve().parents[1] / "deploy" / "box.py"
)
box = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(box)

SNIPPET = box.HERE / "nginx-errors.conf"
INCLUDE = f"include {box.ERROR_SNIPPET};"
VHOSTS = ["nginx.conf.template", "nginx-site.conf.template"]

# The wording each page had as an inline page (2026-12-25), word for word.
WORDING = {
    "busy": (
        "Busy",
        "Lots of people are generating papers right now",
        "Every page is built fresh, and the server is at its limit for a moment."
        " Wait a few seconds and try again.",
    ),
    "toofast": (
        "One moment",
        "Lots of papers asked for from your network at once",
        "A school's Wi-Fi counts as one visitor here, so a class opening its links"
        " together can run past the limit. Wait a few seconds and try again.",
    ),
    "restarting": (
        "Restarting",
        "The site is restarting",
        "It will be back in a few seconds. Wait a moment and try again.",
    ),
}


class _Text(HTMLParser):
    """The text of each <title>, <h1> and <p>, and every link's href."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text: dict[str, str] = {}
        self.hrefs: list[str] = []
        self._in: str | None = None

    def handle_starttag(self, tag, attrs):
        if tag in ("title", "h1", "p"):
            self._in = tag
            self.text[tag] = ""
        if tag == "a":
            self.hrefs.append(dict(attrs)["href"])

    def handle_endtag(self, tag):
        if tag == self._in:
            self._in = None

    def handle_data(self, data):
        if self._in:
            self.text[self._in] += data


@pytest.mark.parametrize("template", VHOSTS)
def test_each_vhost_includes_the_error_pages_once_and_inlines_none(template):
    text = box.render(box.HERE / template, "d.example")
    assert text.count(INCLUDE) == 1
    assert "<html" not in text and "error_page" not in text


def test_the_snippet_sends_each_status_to_its_page():
    text = SNIPPET.read_text(encoding="utf-8")
    sent = dict(re.findall(r"^error_page ([\d =]+?) (\S+);$", text, re.M))
    assert sent == {
        "503": "/pit-errors/busy.html",
        "429": "/pit-errors/toofast.html",
        "502 504 =502": "/pit-errors/restarting.html",
    }


def test_the_snippet_keeps_its_name_on_the_box():
    # one name in the repo, in box.py and in both includes, so a grep finds them all
    assert box.ERROR_SNIPPET.name == SNIPPET.name == "nginx-errors.conf"


def test_the_snippet_serves_the_files_box_py_installs():
    text = SNIPPET.read_text(encoding="utf-8")
    served = re.findall(r"^\s+alias (\S+);$", text, re.M)
    installed = sorted(
        str(box.ERROR_PAGES / "errors" / page.name)
        for page in (box.HERE / "errors").glob("*.html")
    )
    assert sorted(served) == installed
    assert len(installed) == len(WORDING)


@pytest.mark.parametrize("page", sorted(WORDING))
def test_each_page_says_what_it_said_inline(page):
    parser = _Text()
    parser.feed((box.HERE / "errors" / f"{page}.html").read_text(encoding="utf-8"))
    title, heading, body = WORDING[page]
    assert parser.text == {"title": title, "h1": heading, "p": body}
    assert parser.hrefs == [""]  # reloads the same URL, no javascript: link
