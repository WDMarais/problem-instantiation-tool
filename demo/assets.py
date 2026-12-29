"""Our own scripts and styles, addressed by their contents.

A page links /static/selfmark.js?v=<hash of the file>: once the file changes, so
does the address, and a browser holding the old copy fetches the new one rather
than running an old script against a new page.
"""

from __future__ import annotations

import hashlib
import re
from functools import lru_cache
from pathlib import Path

STATIC = Path(__file__).parent / "static"
_STATIC_REF = re.compile(r'(src|href)="/static/(?!katex/)([^"?#]+)"')


class StaticAssetNotFound(FileNotFoundError):
    """A page links a file that is not in demo/static."""


@lru_cache(maxsize=None)
def _digest(path: Path, mtime_ns: int) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:10]


def static(name: str) -> str:
    """The address of demo/static/*name*, versioned by its contents."""
    path = STATIC / name
    try:
        mtime = path.stat().st_mtime_ns  # an edit during development counts too
    except FileNotFoundError:
        raise StaticAssetNotFound(f"{path}: linked from a page, but missing") from None
    return f"/static/{name}?v={_digest(path, mtime)}"


def with_asset_versions(page: str) -> str:
    """Every /static/ link in a page template, versioned by its file's contents."""
    return _STATIC_REF.sub(lambda m: f'{m[1]}="{static(m[2])}"', page)
