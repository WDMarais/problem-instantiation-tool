"""The headers that tell a browser what a reply may do.

Every reply carries them, a 500 included. They matter only if something else goes
wrong: a hole that let someone's markup onto a page would still find that the page
runs no script but the site's own.

The policy names each inline script by its hash, so an inline script is one we wrote
or it doesn't run. The hashes come from the sources, never from the page being sent:
hashing what a page holds would also vouch for whatever had been injected into it.
"""

from __future__ import annotations

import base64
import hashlib
import re

_INLINE = re.compile(r"<script>(.*?)</script>", re.DOTALL)


class NoInlineScriptError(ValueError):
    """A source given to ``script_hashes`` holds no plain ``<script>`` element, so
    the script it was meant to allow has moved."""


def script_hashes(source: str) -> list[str]:
    """The CSP source expression for each inline script in *source*, our own markup."""
    scripts = _INLINE.findall(source)
    if not scripts:
        raise NoInlineScriptError(f"no <script> in {source[:60]!r}")
    return [
        f"'sha256-{base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()}'"
        for s in scripts
    ]


def content_policy(hashes: list[str]) -> str:
    """The Content-Security-Policy: everything from the site itself, and inline only
    where a page needs it."""
    return "; ".join(
        (
            "default-src 'self'",
            f"script-src 'self' {' '.join(hashes)}",
            # KaTeX and the figures set style= on their elements, which no hash covers
            "style-src 'self' 'unsafe-inline'",
            # a class print keeps its fonts in the page
            "font-src 'self' data:",
            "object-src 'none'",
            "base-uri 'none'",
            "form-action 'self'",
            # the viewer frames the site's own pages; no other site may
            "frame-ancestors 'self'",
        )
    )
