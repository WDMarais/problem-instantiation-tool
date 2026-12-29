"""Whether accounts are on, and with what. ``PIT_ACCOUNTS`` unset: off, everywhere.

The only other value is ``local``, for a developer's machine: the database and the
"sent" mail are files under ``var/``. It refuses to run as the box's service, so
nothing can be stored on a served page by setting a variable. Turning accounts on for
real takes code that isn't here: a value that uses ``mail.SesMailer``, the final
wording, and the new /help text.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from accounts.errors import BadSettingError
from accounts.mail import FolderMailer, Mailer
from accounts.store import Store

ENV = "PIT_ACCOUNTS"
_VAR = Path(__file__).resolve().parents[1] / "var" / "accounts"


@dataclass(frozen=True)
class Accounts:
    store: Store
    mailer: Mailer
    # the address links in mail lead to; None takes the request's, which anyone can
    # claim, so it is for the local stand-in alone
    base: str | None = None

    def __post_init__(self) -> None:
        if self.mailer.delivers and self.base is None:
            raise BadSettingError("a mailer that delivers needs the site's own address")


@lru_cache(maxsize=None)
def _local(folder: Path) -> Accounts:
    return Accounts(Store(folder / "accounts.db"), FolderMailer(folder / "mail"))


def accounts(env: Mapping[str, str] = os.environ) -> Accounts | None:
    """The accounts this site runs, or None when they are off."""
    value = env.get(ENV, "").strip()
    if not value:
        return None
    if value != "local":
        raise BadSettingError(f"{ENV}={value!r}: set it to local or leave it unset")
    if env.get("STATE_DIRECTORY"):  # systemd sets it for the box's service
        raise BadSettingError(f"{ENV}=local is for a developer's machine, not a server")
    return _local(_VAR)
