"""The emails, and how they are sent. For now only to a folder on this machine.

A mail never repeats anything a person typed, except the address it goes to: words
someone else chose, sent under our name, would make the form a way to send spam.
"""

from __future__ import annotations

import os
import re
import secrets
from dataclasses import dataclass
from email.message import EmailMessage
from pathlib import Path
from typing import Protocol

from accounts.errors import BadAddressError

SENDER = "Chunking Tools <hello@chunkingtools.com>"

# deliberately narrower than the RFC: plain ASCII, one @, a dot in the domain, and
# nothing a mail header could read as more than one address
_ADDRESS = re.compile(
    r"[a-z0-9!#$%&'*+/=?^_`{|}~\-]+(\.[a-z0-9!#$%&'*+/=?^_`{|}~\-]+)*"
    r"@([a-z0-9]([a-z0-9\-]*[a-z0-9])?\.)+[a-z][a-z0-9\-]*[a-z0-9]"
)


def address(typed: str) -> str:
    """*typed* as the address we store and compare: trimmed, in lower case."""
    out = typed.strip().lower()
    local = out.partition("@")[0]
    if len(out) > 254 or len(local) > 64 or not _ADDRESS.fullmatch(out):
        raise BadAddressError("That doesn't look like an email address.")
    return out


@dataclass(frozen=True)
class Mail:
    to: str
    subject: str
    text: str


class Mailer(Protocol):
    def send(self, mail: Mail) -> None: ...


def message(mail: Mail) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = SENDER
    msg["To"] = mail.to
    msg["Subject"] = mail.subject
    msg.set_content(mail.text)
    return msg


class FolderMailer:
    """The local stand-in: each mail is a file in *folder*, and goes nowhere else."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def send(self, mail: Mail) -> None:
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        count = len(list(self.folder.glob("*.eml")))
        path = self.folder / f"{count:04d}-{secrets.token_hex(4)}.eml"
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with open(fd, "wb") as file:
            file.write(message(mail).as_bytes())


# The token follows a #, the part of an address a browser never sends: it reaches
# neither our server's log nor another site. The page reads it (static/me.js).
def link(base: str, token: str) -> str:
    return f"{base}/me/link#{token}"


_FOOT = "\n\nChunking Tools\nhttps://beta.chunkingtools.com/help\n"


def login(to: str, url: str) -> Mail:
    return Mail(
        to,
        "Your login link",
        f"Open this link to log in to Chunking Tools:\n\n{url}\n\n"
        "It works once, for 15 minutes. If you didn't ask for it, ignore this mail: "
        "nobody can log in without it, so don't pass it on." + _FOOT,
    )


def confirm(to: str, url: str) -> Mail:
    return Mail(
        to,
        "A student asks for your permission",
        "Someone typed in your address as the parent or guardian of a student who "
        "wants to save their maths practice on Chunking Tools.\n\n"
        f"To read what would be kept, and say yes or no, open:\n\n{url}\n\n"
        "The link works for 7 days. We keep nothing about the student unless you say "
        "yes. If this isn't for you, ignore this mail, or open the link to tell us not "
        "to write again." + _FOOT,
    )


def welcome(to: str, url: str) -> Mail:
    return Mail(
        to,
        "Your practice can now be saved",
        "A parent or guardian has set up a profile for you on Chunking Tools. Open "
        f"this link to log in:\n\n{url}\n\n"
        "It works once, for 15 minutes. After that, ask for a new link at "
        "https://beta.chunkingtools.com/me/login. If this isn't for you, ignore it."
        + _FOOT,
    )
