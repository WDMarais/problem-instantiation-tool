"""The account pages, under /me/: logging in by an emailed link, a parent's yes or no,
a tutor's invitations, a profile's page, and the calls that save a device's results.

Off unless ``PIT_ACCOUNTS`` is set (``accounts.setup``): every route here is then a
404. ``/me`` itself belongs to the site's navigation. The threat model is
``docs/accounts-threat-model.md``; what may be done to which profile is decided in
``accounts.store``, not here.

Every POST needs the page's token (``csrf``), which is derived from a cookie that
other sites can't read or set: the session's, or before login a random one that
identifies nothing in our records.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import hmac
import html
import json
import logging
import secrets
from collections.abc import AsyncIterator, Callable, Mapping
from dataclasses import dataclass
from typing import Annotated, Any
from urllib.parse import parse_qs, urlsplit

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.routing import APIRoute
from starlette.concurrency import run_in_threadpool

from accounts import mail
from accounts.errors import (
    AccountsError,
    BadAddressError,
    BadLabelError,
    BadRecordError,
    LinkSpentError,
    NoTermsError,
    NotYoursError,
    SameAddressError,
    TooManyMailsError,
    TooManyRecordsError,
    WrongCodeError,
)
from accounts.limits import client_of
from accounts.records import Record, key, record
from accounts.setup import Accounts, accounts
from accounts.store import CODE_TRIES, SESSION_MAX, Link, Profile, Session
from accounts.wording import (
    ADULT_CONSENT,
    ADULT_CONSENT_NOW,
    CONSENT,
    CONSENT_NOW,
    TUTOR_TERMS,
    TUTOR_TERMS_NOW,
)
from demo import shell

log = logging.getLogger(__name__)

# __Host-: only this very host, over HTTPS, can have set it, so a page on another
# subdomain can't plant one. (Browsers count http://localhost as secure.)
SESSION_COOKIE = "__Host-pit_session"
FORM_COOKIE = "__Host-pit_form"
FORM_LIMIT = 8 * 1024
SYNC_LIMIT = 256 * 1024
SYNC_ITEMS = 1000  # changes in one call; a device with more sends several
SHOWN = 200  # results listed on a profile's page

_esc = html.escape


# ── pages ─────────────────────────────────────────────────────────────────────


def _page(title: str, body: str, status: int = 200, script: str = "") -> HTMLResponse:
    return HTMLResponse(
        shell.page(
            title,
            f'<div class="me">{body}</div>',
            area=shell.ME,
            head='<link rel="stylesheet" href="/static/me.css">',
            script=script,
        ),
        status_code=status,
    )


# results.js is the report's, and the only thing that touches the device's list
_SYNC_JS = (
    '<script src="/static/results.js" defer></script>'
    '<script src="/static/sync.js" defer></script>'
)


def _notice(
    title: str, text: str, status: int = 200, more: str = "", script: str = ""
) -> HTMLResponse:
    return _page(title, f"<p>{_esc(text)}</p>{more}", status, script)


_LOGIN_AGAIN = '<p><a href="/me/login">Get a login link</a></p>'


def _refusal(e: AccountsError) -> HTMLResponse:
    if isinstance(e, LinkSpentError):
        return _notice(
            "This link no longer works",
            "It has been used already, or it is out of date.",
            410,
            _LOGIN_AGAIN,
        )
    if isinstance(e, TooManyMailsError):
        log.warning("accounts: sending limit reached: %s", e)
        return _notice(
            "Too many emails",
            "We limit how many emails we send, and that limit is reached for now. "
            "Check your inbox and spam folder, or try again later.",
            429,
        )
    if isinstance(e, NotYoursError):
        return _notice("Not found", "There is no such page on your account.", 404)
    if isinstance(e, NoTermsError):
        return _notice(
            "The tutor terms come first",
            "Accept the current tutor terms, then try again.",
            403,
            '<p><a href="/me/tutor">To the terms</a></p>',
        )
    if isinstance(e, BadAddressError | BadLabelError | SameAddressError):
        return _notice("Something to fix", f"{e} Go back and try again.", 422)
    raise e


_SYNC = "/me/sync"  # a script calls it, and reads JSON
_FORM_ERRORS = (400, 403, 413, 422)


class _Route(APIRoute):
    """Refusals become pages, and no reply is kept by a browser or a proxy."""

    def get_route_handler(self) -> Callable:
        handle = super().get_route_handler()

        async def handler(request: Request) -> Response:
            try:
                response = await handle(request)
            except AccountsError as e:
                response = _refusal(e)
            except HTTPException as e:
                if e.status_code not in _FORM_ERRORS or request.url.path == _SYNC:
                    e.headers = {**(e.headers or {}), "Cache-Control": "no-store"}
                    raise
                response = _notice("Something to fix", e.detail, e.status_code)
            response.headers["Cache-Control"] = "no-store"
            return response

        return handler


PURGE_EVERY = 3600  # seconds


def _warn_unused(on: Accounts) -> None:
    """Tell the family of each profile that will soon go for want of use. If no mail
    went out for one, it isn't counted as warned, and the next round tries again."""
    for profile, addresses in on.store.to_warn():
        sent = 0
        for to in addresses:
            try:
                on.mailer.send(mail.unused(to))
                sent += 1
            except Exception:
                log.exception("accounts: a warning of deletion was not sent")
        if not sent:
            on.store.not_warned(profile)


@contextlib.asynccontextmanager
async def purging() -> AsyncIterator[None]:
    """While the site runs, drop what is past its time every hour, starting now, and
    warn of what soon will be. Does nothing while accounts are off; a bad setting stops
    the site from starting."""
    on = accounts()
    if on is None:
        yield
        return

    async def purge() -> None:
        while True:
            try:
                await run_in_threadpool(on.store.purge)
                await run_in_threadpool(_warn_unused, on)
            except Exception:  # a busy database now is no reason to stop for good
                log.exception("accounts: the purge failed")
            await asyncio.sleep(PURGE_EVERY)

    task = asyncio.create_task(purge())
    try:
        yield
    finally:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


# ── who is asking ─────────────────────────────────────────────────────────────


def _on() -> Accounts:
    found = accounts()
    if found is None:
        raise HTTPException(404, "Not Found")
    return found


On = Annotated[Accounts, Depends(_on)]


@dataclass
class Visitor:
    token: str | None  # the session's id, when there is a live session
    session: Session | None
    form_secret: str | None  # the pre-login cookie, when there is no session

    @property
    def csrf(self) -> str | None:
        secret = self.token or self.form_secret
        if secret is None:
            return None
        return hmac.new(secret.encode(), b"pit form", hashlib.sha256).hexdigest()


def _visitor(request: Request, on: On) -> Visitor:
    token = request.cookies.get(SESSION_COOKIE)
    session = on.store.session(token) if token else None
    if session is not None:
        return Visitor(token, session, None)
    return Visitor(None, None, request.cookies.get(FORM_COOKIE) or None)


AnyVisitor = Annotated[Visitor, Depends(_visitor)]


def _logged_in(visitor: AnyVisitor) -> Visitor:
    if visitor.session is None:
        raise HTTPException(303, headers={"Location": "/me/login"})
    return visitor


LoggedIn = Annotated[Visitor, Depends(_logged_in)]


def _fresh(visitor: LoggedIn) -> Visitor:
    """For what can't be undone or leaves with everything: a login within the hour, so
    a phone left logged in isn't enough."""
    if not visitor.session.fresh:
        raise HTTPException(303, headers={"Location": "/me/login?again=1"})
    return visitor


Fresh = Annotated[Visitor, Depends(_fresh)]


# ── forms ─────────────────────────────────────────────────────────────────────


def _hidden(csrf: str, **fields: str) -> str:
    return "".join(
        f'<input type="hidden" name="{n}" value="{_esc(v)}">'
        for n, v in {"csrf": csrf, **fields}.items()
    )


def _form_page(
    visitor: Visitor,
    title: str,
    body: Callable[[str], str],
    script: str = "",
    status: int = 200,
) -> Response:
    """A page whose forms carry this browser's token; *body* is given it."""
    fresh_cookie = visitor.csrf is None
    if fresh_cookie:
        visitor.form_secret = secrets.token_urlsafe(32)
    page = _page(title, body(visitor.csrf), status, script)
    if fresh_cookie:
        _cookie(page, FORM_COOKIE, visitor.form_secret, None)
    return page


def _cookie(response: Response, name: str, value: str, life: int | None) -> None:
    response.set_cookie(
        name, value, max_age=life, path="/", secure=True, httponly=True, samesite="lax"
    )


def _with_session(response: Response, token: str) -> Response:
    _cookie(response, SESSION_COOKIE, token, SESSION_MAX)
    response.delete_cookie(FORM_COOKIE, path="/", secure=True, httponly=True)
    return response


def _to(path: str) -> RedirectResponse:
    return RedirectResponse(path, status_code=303)


async def _body(request: Request, limit: int) -> bytes:
    """The body, given up on as soon as it is past *limit*."""
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > limit:
            raise HTTPException(413, "too much sent for one page")
        chunks.append(chunk)
    return b"".join(chunks)


def _check_origin(request: Request, visitor: Visitor, offered: str) -> None:
    """Refuse a POST that didn't come from a page of ours."""
    origin = request.headers.get("origin")
    if origin is not None and urlsplit(origin).netloc != request.headers.get("host"):
        raise HTTPException(403, "that form is not from this site")
    expected = visitor.csrf
    if expected is None or not hmac.compare_digest(expected.encode(), offered.encode()):
        raise HTTPException(
            403, "This page is out of date. Open it again, with cookies allowed."
        )


async def _form(request: Request, visitor: AnyVisitor) -> dict[str, str]:
    raw = await _body(request, FORM_LIMIT)
    try:
        fields = parse_qs(raw.decode("utf-8"), max_num_fields=20)
    except ValueError:  # a UnicodeDecodeError is one
        raise HTTPException(400, "that form can't be read") from None
    form = {name: values[0] for name, values in fields.items()}
    _check_origin(request, visitor, form.get("csrf", ""))
    return form


Form = Annotated[dict[str, str], Depends(_form)]


def _agreed(form: Mapping[str, str]) -> None:
    if form.get("agree") != "yes":
        raise HTTPException(422, "Tick the box to agree, or leave the page.")


def _client(request: Request) -> str:
    return client_of(request.client.host if request.client else "")


def _send(on: Accounts, later: BackgroundTasks, letter: mail.Mail) -> None:
    """Send after the reply has gone, so its timing doesn't tell whether we did."""
    later.add_task(_deliver, on, letter.subject, lambda: letter)


def _deliver(on: Accounts, name: str, letter: Callable[[], mail.Mail]) -> None:
    try:
        on.mailer.send(letter())
    except Exception:
        # no address in the log
        log.exception("accounts: a mail was not sent (%s)", name)


def _send_login(
    request: Request,
    on: Accounts,
    later: BackgroundTasks,
    visitor: Visitor,
    email: str,
    token: str,
) -> None:
    """Mail a login link, and a code for the browser that asked. The code is made after
    the reply too: an address with no account has none, and that must not show."""
    url, browser = mail.link(_base(request, on), token), visitor.csrf

    def letter() -> mail.Mail:
        return mail.login(email, url, on.store.add_code(token, browser))

    later.add_task(_deliver, on, "login", letter)


def _base(request: Request, on: Accounts) -> str:
    # the request's own Host only for the local stand-in (accounts.setup.Accounts)
    return on.base or str(request.base_url).rstrip("/")


router = APIRouter(
    prefix="/me",
    route_class=_Route,
    dependencies=[Depends(_on)],
    include_in_schema=False,
)


# ── logging in ────────────────────────────────────────────────────────────────

_EMAIL = (
    '<label>{label}<input type="email" name="{name}" maxlength="254" '
    'autocomplete="{auto}" required></label>'
)


def _email_box(label: str, name: str = "email", auto: str = "email") -> str:
    return _EMAIL.format(label=_esc(label), name=name, auto=auto)


@router.get("/login")
def login_page(visitor: AnyVisitor, again: str = "") -> Response:
    lede = (
        "That needs a login from the last hour. We'll send you a new link."
        if again
        else "There is no password: we email you a link that logs you in."
    )
    return _form_page(
        visitor,
        "Log in",
        lambda csrf: (
            f'<p>{lede}</p><form method="post" action="/me/login">{_hidden(csrf)}'
            f"{_email_box('Your email address')}<button>Email me a link</button></form>"
            '<p>No profile yet? <a href="/me/save">Save your practice</a>, or '
            '<a href="/me/tutor">log in as a tutor</a> for the first time.</p>'
        ),
    )


_SENT = (
    "If that address has an account, a login mail is on its way. Look in the spam "
    "folder too."
)


def _code_page(visitor: Visitor, text: str, status: int = 200) -> Response:
    return _form_page(
        visitor,
        "Check your email",
        lambda csrf: (
            f"<p>{_esc(text)}</p>"
            "<p>Open the link in the mail to log in on the device you read it on. To "
            "log in here instead, type the code from the newest mail.</p>"
            f'<form method="post" action="/me/code">{_hidden(csrf)}'
            '<label>Code<input name="code" autocomplete="one-time-code" '
            'autocapitalize="characters" spellcheck="false" maxlength="12" required>'
            "</label><button>Log in here</button></form>"
            "<p>The link or the code works once, for 15 minutes. On a computer that "
            "others use, log out when you are done.</p>"
            '<p><a href="/me/login">Ask for a new mail</a></p>'
        ),
        status=status,
    )


@router.post("/code")
def enter_code(on: On, visitor: AnyVisitor, form: Form) -> Response:
    try:
        session, purpose = on.store.log_in_by_code(
            visitor.csrf, form.get("code", ""), visitor.token
        )
    except WrongCodeError:
        # the same for every reason, so it doesn't say whether a mail was sent
        return _code_page(
            visitor,
            "That code didn't work. Check it, or ask for a new mail: a code stops "
            f"working after {CODE_TRIES} wrong tries.",
            422,
        )
    return _entered(session, purpose)


@router.post("/login")
def ask_login(
    request: Request, on: On, visitor: AnyVisitor, form: Form, later: BackgroundTasks
) -> Response:
    email = mail.address(form.get("email", ""))
    token = on.store.ask_login(email, _client(request))
    if token is not None:
        _send_login(request, on, later, visitor, email, token)
    return _code_page(visitor, _SENT)


@router.get("/link")
def link_page(visitor: AnyVisitor) -> Response:
    """Where every emailed link opens. The token is after the #, which only the
    browser sees; me.js puts it in the box and sends it on. Opening the link uses
    nothing up, so a mail scanner that follows links can't spend it."""
    return _form_page(
        visitor,
        "Open your link",
        lambda csrf: (
            f'<form method="post" action="/me/link" id="link-form">{_hidden(csrf)}'
            '<label>Paste the whole link from the email<input name="token" '
            'autocomplete="off" maxlength="300" required></label>'
            "<button>Go on</button></form>"
        ),
        script='<script src="/static/me.js" defer></script>',
    )


def _token(form: Mapping[str, str]) -> str:
    return form.get("token", "").strip().rpartition("#")[2]


@router.post("/link")
def open_link(on: On, visitor: AnyVisitor, form: Form) -> Response:
    token = _token(form)
    link = on.store.look_at_link(token)
    if link.purpose == "confirm":
        return _form_page(
            visitor,
            "A student asks for your permission",
            lambda csrf: _consent_form(csrf, token, link),
        )
    if link.purpose == "adult":
        return _form_page(
            visitor,
            "Save your practice",
            lambda csrf: _adult_form(csrf, token, link),
        )
    # the address is shown so nobody is logged in to someone else's account by a
    # link that person sent them
    return _form_page(
        visitor,
        "Log in",
        lambda csrf: (
            f"<p>You are about to log in as <b>{_esc(link.email)}</b>. If that isn't "
            "you, close this page.</p>"
            f'<form method="post" action="/me/enter">{_hidden(csrf, token=token)}'
            "<button>Log in</button></form>"
        ),
    )


@router.post("/enter")
def enter(on: On, visitor: AnyVisitor, form: Form) -> Response:
    token = _token(form)
    purpose = on.store.look_at_link(token).purpose
    return _entered(on.store.log_in(token, visitor.token), purpose)


def _entered(session: str, purpose: str) -> Response:
    return _with_session(
        _to("/me/tutor" if purpose == "tutor" else "/me/account"), session
    )


@router.post("/logout")
def log_out(on: On, visitor: LoggedIn, form: Form) -> Response:
    on.store.log_out(visitor.token, everywhere=form.get("everywhere") == "yes")
    clear = form.get("clear") == "yes"
    response = _notice(
        "Logged out",
        "You are logged out on this device.",
        more='<p id="clear-device">Its results are cleared too.</p>' if clear else "",
        script=_SYNC_JS if clear else "",
    )
    response.delete_cookie(SESSION_COOKIE, path="/", secure=True, httponly=True)
    return response


# ── asking a parent, and the parent's answer ──────────────────────────────────


@router.get("/save")
def save_page(visitor: AnyVisitor) -> Response:
    return _form_page(
        visitor,
        "Save your practice",
        lambda csrf: (
            "<p>Your results stay on this device until a parent or guardian says we "
            "may keep them. We email them once to ask. When they say yes, we email you "
            "a link to log in. If they say no, or don't answer in 7 days, we forget "
            "both addresses.</p>"
            f'<form method="post" action="/me/save">{_hidden(csrf)}'
            f"{_email_box('Your parent or guardian’s email address', auto='off')}"
            "<label>Your own email address, so you can log in yourself. No address of "
            "your own? Leave it empty, and log in with your parent's."
            '<input type="email" name="student" maxlength="254" autocomplete="email">'
            "</label><button>Ask them</button></form>"
            "<h2>If you are 18 or older</h2><p>You can agree for yourself. We email "
            "you a link, and keep nothing until you have read what we would keep and "
            "said yes.</p>"
            f'<form method="post" action="/me/adult">{_hidden(csrf)}'
            f"{_email_box('Your own email address')}"
            '<label class="tick"><input type="checkbox" name="adult" value="yes" '
            "required> I am 18 or older</label><button>Email me a link</button></form>"
        ),
    )


@router.post("/adult")
def ask_adult(request: Request, on: On, form: Form, later: BackgroundTasks) -> Response:
    if form.get("adult") != "yes":
        raise HTTPException(
            422, "If you are under 18, a parent or guardian has to agree. Go back."
        )
    email = mail.address(form.get("email", ""))
    token = on.store.ask_adult(email, _client(request))
    if token is not None:
        _send(on, later, mail.adult(email, mail.link(_base(request, on), token)))
    return _notice(
        "Check your email",
        "Unless that address has told us not to write, a link is on its way. It works "
        "once, for 15 minutes. Look in the spam folder too.",
    )


def _adult_form(csrf: str, token: str, link: Link) -> str:
    points = "".join(f"<li>{_esc(p)}</li>" for p in ADULT_CONSENT[ADULT_CONSENT_NOW])
    return (
        f"<p>This sets up a profile for <b>{_esc(link.email)}</b>. If that isn't you, "
        "close this page. We keep nothing unless you agree, so please read this "
        "first.</p>"
        '<form method="post" action="/me/adult/agree">'
        f"{_hidden(csrf, token=token, wording=ADULT_CONSENT_NOW)}<ul>{points}</ul>"
        "<label>A nickname (not your full name)"
        '<input name="nickname" maxlength="30" autocomplete="off" required></label>'
        '<label class="tick"><input type="checkbox" name="agree" value="yes" required> '
        "I have read the points above and I agree</label>"
        "<button>Yes, set it up</button></form>"
    )


@router.post("/adult/agree")
def agree_for_self(on: On, visitor: AnyVisitor, form: Form) -> Response:
    _agreed(form)
    session = on.store.agree_for_self(
        _token(form),
        wording=form.get("wording", ""),
        nickname=form.get("nickname", ""),
        old_session=visitor.token,
    )
    return _with_session(_to("/me/account"), session)


@router.post("/adult/tutor")
def allow_tutor(on: On, visitor: AnyVisitor, form: Form) -> Response:
    session = on.store.allow_tutor(_token(form), visitor.token)
    return _with_session(_to("/me/account"), session)


def _address_or_none(typed: str) -> str | None:
    return mail.address(typed) if typed.strip() else None


def _ask_parent(
    request: Request,
    on: Accounts,
    later: BackgroundTasks,
    typed: str,
    *,
    tutor: int | None = None,
    student: str | None = None,
) -> Response:
    email = mail.address(typed)
    token = on.store.ask_parent(email, _client(request), tutor, student)
    if token is not None:
        _send(on, later, mail.confirm(email, mail.link(_base(request, on), token)))
    return _notice(
        "We've asked",
        "Unless that address has told us not to write, a mail is on its way to it. "
        "The link in it works for 7 days. Nothing is saved until they say yes.",
    )


@router.post("/save")
def ask_parent(
    request: Request, on: On, form: Form, later: BackgroundTasks
) -> Response:
    return _ask_parent(
        request,
        on,
        later,
        form.get("email", ""),
        student=_address_or_none(form.get("student", "")),
    )


def _consent_form(csrf: str, token: str, link: Link) -> str:
    points = "".join(f"<li>{_esc(p)}</li>" for p in CONSENT[CONSENT_NOW])
    tutor = choice = ""
    if link.tutor is not None:
        tutor = (
            f"<p>The tutor <b>{_esc(link.tutor)}</b> asked us to write to you. Only "
            "tick this if you know them.</p>"
            '<label class="tick"><input type="checkbox" name="tutor" value="yes"> '
            "This tutor may see the student's results</label>"
        )
    if link.profiles:
        choice = (
            "<p>Which student is this about?</p>"
            + "".join(
                f'<label class="tick"><input type="radio" name="profile" '
                f'value="{_esc(pid)}" required> {_esc(name)}</label>'
                for pid, name in link.profiles
            )
            + '<label class="tick"><input type="radio" name="profile" value="new" '
            "required> Another student (fill in the boxes below)</label>"
        )
    given = (
        "" if link.student is None else "They gave this one: check that it is theirs. "
    )
    needed = "" if link.profiles else " required"
    own = ""
    if link.own is not None:
        own = (
            f"<h2>For your own profile</h2><p>The tutor <b>{_esc(link.tutor)}</b> "
            "asks to see results. You have a profile of your own here, "
            f"<b>{_esc(link.own[1])}</b>. Only agree if you know them; you can end it "
            "at any time.</p>"
            f'<form method="post" action="/me/adult/tutor">{_hidden(csrf, token=token)}'
            "<button>Let this tutor see my results</button></form>"
            "<h2>For a child of yours</h2>"
        )
    return own + (
        "<p>A student wants to save their maths practice here. We save nothing "
        "unless you agree. Please read this first.</p>"
        f'<form method="post" action="/me/confirm">'
        f"{_hidden(csrf, token=token, wording=CONSENT_NOW)}<ul>{points}</ul>{choice}"
        "<label>A nickname for the student (not their full name)"
        f'<input name="nickname" maxlength="30" autocomplete="off"{needed}></label>'
        f"<label>The student's email address, so they can log in themselves. {given}"
        "Leave it empty to log in for them with yours."
        f'<input type="email" name="student" value="{_esc(link.student or "")}" '
        f'maxlength="254" autocomplete="off"></label>{tutor}'
        '<label class="tick"><input type="checkbox" name="agree" value="yes" required> '
        "I have read the points above and I agree</label>"
        "<button>Yes, set it up</button></form>"
        f'<h2>Or say no</h2><form method="post" action="/me/decline">'
        f"{_hidden(csrf, token=token)}"
        '<label class="tick"><input type="checkbox" name="never" value="yes"> '
        "Don't write to me again about any student</label>"
        '<button class="plain">No, forget this request</button></form>'
    )


@router.post("/confirm")
def confirm(
    request: Request, on: On, visitor: AnyVisitor, form: Form, later: BackgroundTasks
) -> Response:
    _agreed(form)
    chosen = form.get("profile", "new")
    email = _address_or_none(form.get("student", ""))
    session, welcome = on.store.confirm(
        _token(form),
        wording=form.get("wording", ""),
        nickname=form.get("nickname", ""),
        student_email=email,
        allow_tutor=form.get("tutor") == "yes",
        profile=None if chosen == "new" else chosen,
        old_session=visitor.token,
    )
    if welcome is not None:
        _send(on, later, mail.welcome(email, mail.link(_base(request, on), welcome)))
    return _with_session(_to("/me/account"), session)


@router.post("/decline")
def decline(on: On, form: Form) -> Response:
    on.store.decline(_token(form), never_again=form.get("never") == "yes")
    return _notice("Thank you", "We have forgotten the request, and nothing was saved.")


# ── tutors ────────────────────────────────────────────────────────────────────


@router.get("/tutor")
def tutor_page(on: On, visitor: AnyVisitor) -> Response:
    if visitor.session is None:
        return _form_page(
            visitor,
            "For tutors",
            lambda csrf: (
                "<p>See how your students are doing, once their parents agree. We "
                "email you a link that logs you in.</p>"
                f'<form method="post" action="/me/tutor">{_hidden(csrf)}'
                f"{_email_box('Your email address')}<button>Email me a link</button>"
                "</form>"
            ),
        )
    if not on.store.has_terms(visitor.session.account_id):
        points = "".join(f"<li>{_esc(p)}</li>" for p in TUTOR_TERMS[TUTOR_TERMS_NOW])
        return _form_page(
            visitor,
            "Terms for tutors",
            lambda csrf: (
                f'<ul>{points}</ul><form method="post" action="/me/tutor/terms">'
                f"{_hidden(csrf, wording=TUTOR_TERMS_NOW)}"
                '<label class="tick"><input type="checkbox" name="agree" value="yes" '
                "required> I agree to these terms</label><button>Go on</button></form>"
            ),
        )
    waiting = on.store.waiting(visitor.session.account_id)
    asked = "".join(f"<li>{_esc(w)}</li>" for w in waiting)
    return _form_page(
        visitor,
        "Invite a student",
        lambda csrf: (
            "<p>Type the address of the student's parent or guardian. They decide "
            "whether we keep a profile and whether you may see it; your address is "
            "shown to them.</p>"
            f'<form method="post" action="/me/tutor/invite">{_hidden(csrf)}'
            f"{_email_box('The parent’s email address', auto='off')}"
            "<button>Ask them</button></form>"
            + (f"<h2>No answer yet</h2><ul>{asked}</ul>" if asked else "")
            + '<p><a href="/me/account">Your students</a></p>'
        ),
    )


@router.post("/tutor")
def ask_tutor(
    request: Request, on: On, visitor: AnyVisitor, form: Form, later: BackgroundTasks
) -> Response:
    email = mail.address(form.get("email", ""))
    token = on.store.ask_tutor(email, _client(request))
    _send_login(request, on, later, visitor, email, token)
    return _code_page(
        visitor, "A login mail is on its way. Look in the spam folder too."
    )


@router.post("/tutor/terms")
def accept_terms(on: On, visitor: LoggedIn, form: Form) -> Response:
    _agreed(form)
    on.store.accept_terms(visitor.session.account_id, form.get("wording", ""))
    return _to("/me/tutor")


@router.post("/tutor/invite")
def invite(
    request: Request, on: On, visitor: LoggedIn, form: Form, later: BackgroundTasks
) -> Response:
    tutor = visitor.session.account_id
    return _ask_parent(request, on, later, form.get("email", ""), tutor=tutor)


# ── the account and its profiles ──────────────────────────────────────────────

_ROLE = {
    "parent": "You are the parent or guardian",
    "student": "This is yours",
    "tutor": "You are the tutor",
}


@router.get("/account")
def account_page(on: On, visitor: LoggedIn) -> Response:
    session = visitor.session
    profiles = on.store.profiles(session.account_id)
    rows = "".join(
        f'<li><a href="/me/profile/{_esc(p.id)}">{_esc(p.label)}</a> '
        f"({_ROLE[p.role].lower()}, results saved: {p.results})</li>"
        for p in profiles
    )
    return _form_page(
        visitor,
        "Your account",
        lambda csrf: (
            f"<p>Logged in as <b>{_esc(session.email)}</b>.</p>"
            + (f"<ul>{rows}</ul>" if rows else "<p>No profiles yet.</p>")
            + '<p><a href="/me/tutor">For tutors: invite a student</a></p>'
            f'<form method="post" action="/me/logout">{_hidden(csrf)}'
            '<label class="tick"><input type="checkbox" name="everywhere" value="yes">'
            " On all my devices</label>"
            '<label class="tick"><input type="checkbox" name="clear" value="yes">'
            " Clear the results on this device, for a phone or computer others use. "
            "Any you haven't saved to a profile are lost.</label>"
            "<button>Log out</button></form>"
            "<h2>Delete this account</h2><p>This deletes your address, every profile "
            "you are the parent or guardian of, and your own if you set it up "
            "yourself. It can't be undone.</p>"
            f'<form method="post" action="/me/account/delete">{_hidden(csrf)}'
            f"{_TYPE_DELETE}<button>Delete my account</button></form>"
        ),
    )


_TYPE_DELETE = (
    '<label>Type "delete" to go ahead<input name="sure" autocomplete="off" '
    'maxlength="10" required></label>'
)


def _sure(form: Mapping[str, str]) -> None:
    if form.get("sure", "").strip().lower() != "delete":
        raise HTTPException(422, 'Nothing was deleted: type "delete" to go ahead.')


def _gone(text: str) -> Response:
    return _notice("Deleted", text)


@router.post("/account/delete")
def delete_account(on: On, visitor: Fresh, form: Form) -> Response:
    _sure(form)
    on.store.delete_account(visitor.session.account_id)
    response = _gone("Your account is deleted, and you are logged out.")
    response.delete_cookie(SESSION_COOKIE, path="/", secure=True, httponly=True)
    return response


def _profile(on: Accounts, visitor: Visitor, pid: str) -> Profile:
    for p in on.store.profiles(visitor.session.account_id):
        if p.id == pid:
            return p
    raise NotYoursError("no such profile")


def _results_table(records: list[Record]) -> str:
    if not records:
        return "<p>Nothing saved yet.</p>"
    rows = "".join(
        f"<tr><td>{r.day}</td><td>{_esc(r.skill)}</td><td>{r.result}</td>"
        f"<td>{'own mark' if r.how == 'self' else 'checked by us'}</td></tr>"
        for r in reversed(records[-SHOWN:])
    )
    more = (
        f"<p>The latest {SHOWN} of {len(records)}.</p>" if len(records) > SHOWN else ""
    )
    return (
        f'{more}<div class="scroll"><table><thead><tr><th>Date</th><th>What</th>'
        f"<th>Result</th><th>Marked by</th></tr></thead><tbody>{rows}</tbody></table>"
        "</div>"
    )


@router.get("/profile/{pid}")
def profile_page(pid: str, on: On, visitor: LoggedIn) -> Response:
    p = _profile(on, visitor, pid)
    results = _results_table(on.store.results(visitor.session.account_id, pid))
    at = f"/me/profile/{_esc(p.id)}"

    def form(csrf: str, action: str, inside: str, **fields: str) -> str:
        return (
            f'<form method="post" action="{at}/{action}">{_hidden(csrf, **fields)}'
            f"{inside}</form>"
        )

    def body(csrf: str) -> str:
        out = f"<p>{_ROLE[p.role]}.</p><h2>Results</h2>{results}"
        if p.role == "tutor":
            return out + form(
                csrf,
                "tutor/remove",
                "<button>Stop seeing this student</button>",
                tutor=str(visitor.session.account_id),
            )
        here = visitor.session.device_profile == p.id
        out += "<h2>This device</h2>" + (
            '<p id="sync-state">Results on this device are saved to this profile '
            "whenever you open this page.</p>"
            if here
            else "<p>To save practice from this device here, say so. What is on the "
            "device already goes along, so check that it is this student's.</p>"
            + form(csrf, "device", "<button>Save this device's results here</button>")
        )
        out += "<h2>Tutors who can see this</h2>" + (
            "".join(
                form(
                    csrf,
                    "tutor/remove",
                    f"{_esc(email)} <button>Remove</button>",
                    tutor=str(tid),
                )
                for tid, email in p.tutors
            )
            or "<p>None.</p>"
        )
        if p.role == "parent":
            if p.student is None:
                state = "The student has no login of their own."
            else:
                state = f"The student logs in as {p.student}" + (
                    "." if p.student_seen else ", and isn't logged in anywhere now."
                )
            out += f"<h2>The student's login</h2><p>{_esc(state)}</p>" + form(
                csrf,
                "student",
                _email_box("Their email address (this replaces the old one)")
                + "<button>Email them a link</button>",
            )
        out += "<h2>Nickname</h2>" + form(
            csrf,
            "rename",
            '<label>A new nickname (not a full name)<input name="nickname" '
            'maxlength="30" autocomplete="off" required></label>'
            "<button>Change it</button>",
        )
        return (
            out
            + f'<h2>Your copy</h2><p><a href="{at}/download">Download everything we '
            "keep about this profile</a></p><h2>Delete this profile</h2><p>This "
            "deletes the results, the nickname and the agreement. It can't be undone."
            "</p>" + form(csrf, "delete", f"{_TYPE_DELETE}<button>Delete it</button>")
        )

    here = visitor.session.device_profile == p.id
    return _form_page(visitor, p.label, body, _SYNC_JS if here else "")


@router.post("/profile/{pid}/device")
def use_device(pid: str, on: On, visitor: LoggedIn, form: Form) -> Response:
    on.store.use_device_for(visitor.token, visitor.session.account_id, pid)
    return _to(f"/me/profile/{pid}")


@router.post("/profile/{pid}/rename")
def rename(pid: str, on: On, visitor: LoggedIn, form: Form) -> Response:
    on.store.rename(visitor.session.account_id, pid, form.get("nickname", ""))
    return _to(f"/me/profile/{pid}")


@router.post("/profile/{pid}/student")
def set_student(
    pid: str,
    request: Request,
    on: On,
    visitor: LoggedIn,
    form: Form,
    later: BackgroundTasks,
) -> Response:
    email = mail.address(form.get("email", ""))
    token = on.store.set_student(visitor.session.account_id, pid, email)
    _send(on, later, mail.welcome(email, mail.link(_base(request, on), token)))
    return _to(f"/me/profile/{pid}")


@router.post("/profile/{pid}/tutor/remove")
def remove_tutor(pid: str, on: On, visitor: LoggedIn, form: Form) -> Response:
    tutor = form.get("tutor", "")
    if not (tutor.isascii() and tutor.isdigit() and len(tutor) < 19):
        raise NotYoursError("no such tutor")
    on.store.remove_tutor(visitor.session.account_id, pid, int(tutor))
    return _to("/me/account")


@router.get("/profile/{pid}/download")
def download(pid: str, on: On, visitor: Fresh) -> Response:
    data = on.store.download(visitor.session.account_id, pid)
    data["agreement_texts"] = {
        a["wording"]: (CONSENT | ADULT_CONSENT)[a["wording"]]
        for a in data["agreements"]
    }
    return Response(
        json.dumps(data, ensure_ascii=False, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="profile.json"'},
    )


@router.post("/profile/{pid}/delete")
def delete_profile(pid: str, on: On, visitor: Fresh, form: Form) -> Response:
    _sure(form)
    on.store.delete_profile(visitor.session.account_id, pid)
    return _gone("The profile and everything in it is deleted.")


# ── saving a device's results ─────────────────────────────────────────────────


def _device(visitor: AnyVisitor) -> tuple[Visitor, str]:
    """The profile this browser saves to: someone logged in here and chose it."""
    if visitor.session is None or visitor.session.device_profile is None:
        raise HTTPException(409, "this device saves to no profile")
    return visitor, visitor.session.device_profile


Device = Annotated[tuple[Visitor, str], Depends(_device)]


@router.get("/sync")
def saved(on: On, device: Device) -> Response:
    visitor, profile = device
    records = on.store.results(visitor.session.account_id, profile)
    return JSONResponse(
        {
            "csrf": visitor.csrf,
            "profile": profile,
            "results": [r.as_json() for r in records],
        }
    )


def _changes(raw: bytes, on: Accounts) -> tuple[list[Record], list[tuple[str, str]]]:
    try:
        sent: Any = json.loads(raw)
    except (ValueError, RecursionError):
        raise BadRecordError("not JSON") from None
    if not isinstance(sent, dict) or set(sent) != {"put", "removed"}:
        raise BadRecordError("send {put, removed}")
    put, removed = sent["put"], sent["removed"]
    if not isinstance(put, list) or not isinstance(removed, list):
        raise BadRecordError("put and removed are lists")
    if len(put) + len(removed) > SYNC_ITEMS:
        raise BadRecordError(f"at most {SYNC_ITEMS} changes at a time")
    today = on.store.today()
    return [record(r, today) for r in put], [key(r) for r in removed]


async def _sync_body(request: Request, device: Device) -> bytes:
    _check_origin(request, device[0], request.headers.get("x-pit-csrf", ""))
    return await _body(request, SYNC_LIMIT)


@router.post("/sync")
def save(
    on: On, device: Device, raw: Annotated[bytes, Depends(_sync_body)]
) -> Response:
    visitor, profile = device
    try:
        put, removed = _changes(raw, on)
        now = on.store.save(visitor.session.account_id, profile, put, removed)
    except (BadRecordError, TooManyRecordsError) as e:
        return JSONResponse({"detail": str(e)}, status_code=422)
    return JSONResponse({"results": [r.as_json() for r in now]})
