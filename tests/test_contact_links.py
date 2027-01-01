"""A way to get in touch: one address, hello@chunkingtools.com, as a plain mailto
link wherever a newsletter reader might look for it. A mailto link sends nothing
through the site and the site stores nothing for it, so /help's "What we keep" stays
true as written: it is checked here to say only the usual log and problem reports.
"""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

import demo.app as app_module
from content.renderers.katex_static import _deno_bin


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


pytestmark = pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")

client = TestClient(app_module.app)
site = TestClient(app_module.app, base_url="https://chunkingtools.com")

ADDRESS = "hello@chunkingtools.com"
MAILTO = f'href="mailto:{ADDRESS}"'


def _footer(page: str) -> str:
    return page.split("<footer>")[1].split("</footer>")[0]


@pytest.mark.parametrize(
    "page",
    [
        pytest.param(lambda: client.get("/home").text, id="front page"),
        pytest.param(lambda: site.get("/").text, id="landing page"),
        pytest.param(lambda: client.get("/help").text, id="help"),
    ],
)
def test_each_footer_has_the_address_as_a_mailto_link(page):
    assert MAILTO in _footer(page())


def test_help_says_get_in_touch_beside_something_wrong():
    page = client.get("/help").text
    toc = page.split('<nav class="toc"')[1].split("</nav>")[0]
    names = re.findall(r'<a href="([^"]+)">([^<]+)</a>', toc)
    assert names[-2:] == [
        ("#problems", "Something wrong?"),
        ("#contact", "Get in touch"),
    ]
    contact = page.split('<section id="contact">')[1].split("</section>")[0]
    assert "<h2>Get in touch</h2>" in contact and MAILTO in contact


def test_the_srs_line_asks_readers_to_email_to_hear_when_it_is_ready():
    for front in (client.get("/home").text, site.get("/").text):
        coming = front.split('<p class="coming">')[1].split("</p>")[0]
        link = re.search(rf"<a {MAILTO}>([^<]+)</a>([^<]*)", coming)
        assert link and "to hear when it" in (link[1] + link[2]).replace("’", "'")


@pytest.mark.parametrize("path", ["/home", "/me"])
def test_the_review_list_is_an_email_with_a_subject_and_promises_nothing(path):
    page = client.get(path).text
    note = page.split('id="review-list"')[1].split("</section>")[0].split("</p>\n\n")[0]
    assert re.search(rf'href="mailto:{ADDRESS}\?subject=[\w%]+"', note)
    said = " ".join(re.sub(r"<[^>]+>", " ", note).split())
    assert "open yet" in said and "separate from the practice papers" in said
    # no price and no date: neither is settled
    assert not re.search(r"R ?\d|\bfree\b|January|\b20\d\d\b", said)


def test_the_hero_leads_a_tutor_and_a_rewriter_on_from_either_host():
    for front, tool in (
        (client.get("/home").text, ""),
        (site.get("/").text, "https://beta.chunkingtools.com"),
    ):
        hero = front.split('<section class="hero">')[1].split("</section>")[0]
        for path in ("/teachers", "/check/algebra"):
            assert f'href="{tool}{path}"' in hero
            assert client.get(path).status_code == 200


def test_no_other_address_is_written_anywhere_a_reader_lands():
    pages = [client.get(p).text for p in ("/home", "/help", "/srs/simulated")]
    pages.append(site.get("/").text)
    for page in pages:
        assert set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", page)) <= {ADDRESS}


def test_what_we_keep_still_says_the_site_records_only_logs_and_reports():
    # a mailto opens the reader's own mail app: nothing is posted to the site
    keep = client.get("/help").text.split('<section id="privacy">')[1]
    keep = " ".join(keep.split("</section>")[0].split())
    assert "the only thing the site records is a problem report" in keep
