"""What can be refused about an account, one exception per reason. The site turns each
into a page (``demo/me.py``)."""

from __future__ import annotations


class AccountsError(Exception):
    """Base of every refusal below."""


class BadSettingError(AccountsError):
    """``PIT_ACCOUNTS`` is set to something that can't be run. For us, not a reader."""


class BadAddressError(AccountsError):
    """What was typed isn't an email address we can send to."""


class SameAddressError(AccountsError):
    """A student gave one address as both their own and their parent's."""


class BadLabelError(AccountsError):
    """A profile's nickname is empty, too long, or holds something unprintable."""


class MailNotSentError(AccountsError):
    """The mail service refused a mail or couldn't be reached. Names its error code
    only: its own message can hold the address, which must not reach the log."""


class LinkSpentError(AccountsError):
    """A link's token is unknown, used, or out of date. Which one isn't said."""


class WrongCodeError(AccountsError):
    """A typed login code is wrong, used, out of date, tried too often, or was asked for
    in another browser. Which one isn't said."""


class TooManyMailsError(AccountsError):
    """A sending limit was reached (``accounts.limits``)."""


class NotYoursError(AccountsError):
    """This account may not do that to that profile, or there is no such profile. The
    two read the same, so an id can't be tried to see whether it exists."""


class NoTermsError(AccountsError):
    """A tutor did something that needs the current tutor terms accepted first."""


class BadRecordError(AccountsError):
    """A results record that isn't in the agreed shape (``accounts.records``)."""


class TooManyRecordsError(AccountsError):
    """A profile would hold more records than ``records.MAX_PER_PROFILE``."""
