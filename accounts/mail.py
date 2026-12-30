"""The emails, and how they are sent: to a folder on this machine, or by Amazon SES,
which nothing switches on yet (``accounts.setup``).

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
from typing import Any, Protocol

from accounts.errors import BadAddressError, MailNotSentError

# where links in a mail that really goes out must lead, whatever Host a request claims
SITE = "https://beta.chunkingtools.com"
SENDER = "Chunking Tools <hello@chunkingtools.com>"
REGION = "af-south-1"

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
    delivers: bool  # whether mail leaves this machine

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

    delivers = False

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def send(self, mail: Mail) -> None:
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        count = len(list(self.folder.glob("*.eml")))
        path = self.folder / f"{count:04d}-{secrets.token_hex(4)}.eml"
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with open(fd, "wb") as file:
            file.write(message(mail).as_bytes())


def ses_client() -> Any:
    """SES in Cape Town, with whatever AWS login the machine has (on the box, its role).
    Nothing calls this yet (``accounts.setup``)."""
    # here, not at the top: it is slow to load, and accounts are off
    import boto3
    from botocore.config import Config

    # a mail goes out from one of the site's threads: don't let AWS hold it for minutes
    config = Config(
        connect_timeout=5, read_timeout=10, retries={"total_max_attempts": 2}
    )
    return boto3.client("sesv2", region_name=REGION, config=config)


class SesMailer:
    """Sends through Amazon SES. *client* is ``ses_client()``, handed in so that the
    tests need no AWS.

    The API and not SMTP: SES has no SMTP endpoint in Cape Town, and SMTP needs a
    long-lived key, where the API takes the box's own role. No configuration set is
    named, and mails are plain text, so opens and clicks aren't tracked."""

    delivers = True

    def __init__(self, client: Any) -> None:
        self._client = client

    def send(self, mail: Mail) -> None:
        def part(text: str) -> dict[str, str]:
            return {"Data": text, "Charset": "UTF-8"}

        try:
            self._client.send_email(
                FromEmailAddress=SENDER,
                Destination={"ToAddresses": [mail.to]},
                Content={
                    "Simple": {
                        "Subject": part(mail.subject),
                        "Body": {"Text": part(mail.text)},
                    }
                },
            )
        except Exception as e:
            response = getattr(e, "response", None) or {}
            code = response.get("Error", {}).get("Code", type(e).__name__)
            raise MailNotSentError(str(code)) from None


# The token follows a #, the part of an address a browser never sends: it reaches
# neither our server's log nor another site. The page reads it (static/me.js).
def link(base: str, token: str) -> str:
    return f"{base}/me/link#{token}"


_FOOT = f"\n\nChunking Tools\n{SITE}/help\n"


def login(to: str, url: str, code: str) -> Mail:
    return Mail(
        to,
        "Your login link",
        f"Open this link to log in to Chunking Tools:\n\n{url}\n\n"
        "Logging in on another device? Type this code there, on the page where you "
        f"asked for this mail:\n\n{code}\n\n"
        "One of the two works once, for 15 minutes. If you didn't ask for this mail, "
        "ignore it: nobody can log in without it. Don't pass on the link or the code. "
        "We will never ask you for them." + _FOOT,
    )


def confirm(to: str, url: str) -> Mail:
    return Mail(
        to,
        "A student asks for your permission",
        "Someone typed in your address as the parent or guardian of a student who "
        "wants to save their maths practice on Chunking Tools.\n\n"
        f"To read what would be kept, and say yes or no, open:\n\n{url}\n\n"
        "The link works for 7 days. Unless you say yes, we save no practice, and we "
        "forget the request when you say no or the 7 days are over. If this isn't for "
        "you, ignore this mail, or open the link to tell us not to write again."
        + _FOOT,
    )


def welcome(to: str, url: str) -> Mail:
    return Mail(
        to,
        "Your practice can now be saved",
        "A parent or guardian has set up a profile for you on Chunking Tools. Open "
        f"this link to log in:\n\n{url}\n\n"
        "It works once, for 15 minutes. After that, ask for a new link at "
        f"{SITE}/me/login. If this isn't for you, ignore it." + _FOOT,
    )


def adult(to: str, url: str) -> Mail:
    return Mail(
        to,
        "Save your practice",
        "Someone typed in your address to save their own maths practice on Chunking "
        "Tools, and said they are 18 or older. If that was you, open this link to read "
        f"what would be kept, and say yes:\n\n{url}\n\n"
        "It works once, for 15 minutes. We keep nothing unless you say yes. If it "
        "wasn't you, ignore this mail." + _FOOT,
    )


def unused(to: str) -> Mail:
    return Mail(
        to,
        "Your saved practice will be deleted in 30 days",
        "A practice profile on Chunking Tools that is linked to this address hasn't "
        "been opened for 11 months. We don't keep profiles nobody uses, so we will "
        "delete it, with its results, in 30 days.\n\n"
        f"To keep it, log in before then: {SITE}/me/login\n"
        "You can also download it there. To let it go, do nothing." + _FOOT,
    )
