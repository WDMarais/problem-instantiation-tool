# Accounts: threat model

For the security review of `accounts/` and `demo/me.py` (run 11, stream A). It says what
is protected, from whom, by what, and what is left open. Update it with the code.

## State

Off by default. With `PIT_ACCOUNTS` unset every route below `/me/` is a 404 and sets no
cookie. The only other value, `local`, writes the database and the mail to files under
`var/accounts/`, and refuses to run where systemd set `STATE_DIRECTORY` (the box). There
is no mailer that sends, so nothing can go live by a setting alone.

## What is held

| Data | Where | Until |
|---|---|---|
| Parent's, student's, tutor's email address | `accounts` | the account has no role left, or is deleted |
| Nickname, results (skill, passed/missed, day, source) | `profiles`, `results` | the profile is deleted |
| Who agreed, when, to which wording | `consents`, `tutor_terms` | the profile (or the tutor's account) is deleted |
| A parent's address before they answer | `requests`, `links` | they answer, or 7 days |
| Link tokens, session ids | `links`, `sessions` | hashes only; 15 min or 7 days; 30 days idle, 180 at most |
| Who asked for mail (keyed hash) | `sends` | 24 hours |
| Addresses that said "never again" (keyed hash) | `blocked` | kept |

Expired rows are dropped hourly while the site runs, and whenever a mail is asked for.
Never held: a surname, ID number, school, phone number, what was typed as an answer, or
anything about a student before a parent's yes.

## Who we defend against, and how

**A stranger wanting a student's results.** Every read and write of a profile goes
through `Store._role`, inside the same transaction as the work. A profile that isn't
yours and one that doesn't exist give the same reply. Profile ids are random, but no
check rests on that.

**A tutor going beyond what was allowed.** Access needs the parent's tick and the current
terms. A tutor sees the nickname and results only: no addresses, download, deletion or
writing. The parent, the student or the tutor can end it, and it ends at once.

**Someone who steals a link.** Login links last 15 minutes and work once (the row is
deleted in the transaction that uses it). The token follows a `#`, so it isn't in
nginx's log, a Referer header or a proxy's log, and `me.js` takes it out of the address
bar. Opening a link uses nothing up, so mail scanners can't spend it.

**Someone who sends you THEIR login link,** to have your results land in their account.
The page names the address before the tap that logs in.

**Another website (CSRF).** Every POST needs a token derived from the session cookie, or
before login from a random `__Host-` cookie, and an Origin, where sent, that is ours.
Cookies are `__Host-`, HttpOnly, Secure, SameSite=Lax. The sync calls send the token in
a header. No CORS header is ever sent.

**Script injection.** Everything shown is escaped; ids in results are limited to a small
set of characters; the site's CSP allows no inline script but its own hashes.

**Using us to spam.** A mail repeats nothing anyone typed, a nickname or a tutor's
address included. Limits (`accounts/limits.py`): a parent's address 2 a day whoever
asks, one client 20 confirmations an hour, a tutor 40 a day, 500 mails a day over all. A
parent can refuse for good. nginx also holds the forms that mail to 30 requests a minute
per address. One recipient per mail; an address with a comma, space,
newline or non-ASCII is refused.

**Finding out who has an account.** The login reply is the same for a known and an
unknown address, the limit counts both, and the mail goes out after the reply.

**Someone holding a phone that is logged in.** Downloading and deleting need a login from
the last hour. A device's results go nowhere until someone there joins it to a profile.
A device joined to a second profile sends that one only what the first hadn't already
saved (`static/sync.js`). Results never saved anywhere can't be told apart, so the join
button says that what is on the device goes along. Logging out offers to clear them.

**Someone who gets the database file.** Tokens and session ids are SHA-256 of 256 random
bits, so the file logs nobody in. Addresses, nicknames and results are in the clear. The
file is 0600, and deleted rows are overwritten (`secure_delete`).

**Oversized or malformed requests.** Bodies are cut off at 8 KB (forms) or 256 KB
(sync) while reading; records must match the agreed shape exactly, at most 5000 a
profile; the browser is never trusted.

## Known and left open

1. **A student can type their own second address as the parent's.** An emailed link proves
   a mailbox, not a parent. A question for the lawyer (privacy draft, point 1).
2. **Mailbox access is account access.** Whoever reads the mail can log in. No second
   factor.
3. **Locking someone out of logging in.** Anyone can use up an address's 6 login mails an
   hour, or, from many clients, the 500 a day for everyone. Existing sessions keep
   working; the log shows a warning.
4. **A parent who mistypes the student's address** gives a stranger the nickname and later
   results. The profile page shows the address and can change it, which shuts the old one
   out at once.
5. **"Already refused" isn't visible.** Someone asked to confirm again after "never again"
   gets no mail, and the page says only that this may be so.
6. **The key for the keyed hashes is in the same file,** so with the file and guesses,
   the hashed addresses can be tested.
7. **A yes from a confirmation link logs that browser in,** and the link lives 7 days, not
   15 minutes. It is one-use, and goes only to the parent's mailbox.
8. **A student can delete the profile without the parent.** Deliberate: it is their data.
9. **SQLite's journal** is deleted, not overwritten, so disk forensics may find old rows.
10. **Students of 18 and over** have no route yet: every profile needs a parent.

11. **Sync runs only on the profile's page,** when it is opened. Until then results are on
    the device alone, and clearing the browser loses them.

## To settle before it is switched on

- The user's go/no-go (8 January), the final wording, and `/help`'s privacy text first.
- A mailer that sends, with links built from the site's fixed address. `_base` in
  `demo/me.py` uses the request's Host, which is safe only for the local stand-in.
- Encrypted backups: needs a tool and the user's yes. A deleted profile lives on in old
  backups until they expire, and the privacy text must say for how long.
- Client addresses: uvicorn trusts `X-Forwarded-For` from 127.0.0.1 only and nginx
  appends the real address, so the last entry counts. Check on the box that the limits
  see readers' addresses and not 127.0.0.1.
- How long an unused profile is kept (12 months proposed, not built).
