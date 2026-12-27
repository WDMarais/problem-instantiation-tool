# Deploying the demo site

The demo (`demo/app.py`) generates every page live: a seeded sympy build plus a Deno
KaTeX pass, about 0.2–0.6 s a page. There is no database; the box is a checkout, a venv,
and two services, plus one file of reader reports under `/var/lib/pit-demo`.

Two machines, as in lang-pages: this one launches and drives, the box only serves.

| File | Where it runs | What it does |
|---|---|---|
| `box.env` | both | the untracked settings (account ids, hostname); copy `box.env.example` |
| `launch-box.sh` | dev machine | creates the EC2 box: security group, SSM, Elastic IP, `ssh pit` |
| `add-deploy-key.sh` | dev machine | gives the box a read-only deploy key for the private repo |
| `bootstrap.sh` | box, once | installs nginx, certbot, uv and Deno, then hands over to `box.py setup` |
| `box.py` | box | `setup` / `update` / `check` / `reports` / `stats` — everything that decides anything |
| `deploy.sh` | dev machine | push main, then run `box.py update` over `ssh pit` |
| `nginx.conf.template` | box | the vhost: HTTPS, a rate limit on generated pages, proxy to uvicorn |
| `nginx-errors.conf`, `errors/` | box | the busy, too-fast and restarting pages, included by both vhosts; `box.py update` installs them under `/etc/nginx/pit/` (as `nginx-errors.conf` and `errors/`) |
| `nginx-catch-all.conf.template` | box | refuses requests for the bare IP or a name that isn't ours |
| `nginx-acme.conf.template` | box | the port-80 stand-in used only to get the first certificate |
| `pit-demo.service` | box | uvicorn under systemd: 2 workers, restart on failure, memory caps |

Shell stops where decisions start. `launch-box.sh` is a straight run of AWS CLI calls,
and `bootstrap.sh` has to run before uv exists; everything else — certificates, vhosts,
the service, the checks — is `box.py`, which is stdlib-only (so the box's own `python3`
runs it), raises named exceptions, and whose checks are themselves tested by
`tests/test_deploy_check.py` against the app.

## Bringing up a box

1. `cp deploy/box.env.example deploy/box.env` and fill it in.
2. `aws sso login --profile <PIT_AWS_PROFILE>`, then `bash deploy/launch-box.sh`.
   It prints the Elastic IP and appends a `Host pit` block to `~/.ssh/config`.
3. Add the DNS A record `PIT_DOMAIN` → that IP (and for `PIT_SITE_DOMAIN`, its
   `www.`, and any `PIT_MOVED_DOMAINS`, if set), and wait for them to resolve;
   certbot's challenge needs it.
4. `bash deploy/add-deploy-key.sh` — the repo is private, so the box needs its own
   read-only key before it can clone.
5. On the box:

   ```bash
   scp deploy/box.env pit:/tmp/box.env
   ssh pit 'git clone git@github.com:WDMarais/problem-instantiation-tool.git \
            && mv /tmp/box.env problem-instantiation-tool/deploy/box.env \
            && bash problem-instantiation-tool/deploy/bootstrap.sh'
   ```

`box.py setup` then fetches the certificate with `certonly --webroot`, installs the
vhost and the service, and finishes by checking the live URL.

## Updating

From the dev machine, `bash deploy/deploy.sh`: it refuses unless you are on `main` with
nothing uncommitted, pushes, then runs `box.py update` on the box. That pulls, syncs the
locked deps without the test tools, warms the KaTeX cache, re-renders the vhost, restarts
the service and checks it.

`python3 deploy/box.py check [base]` on its own answers "is it serving?" from anywhere.

## The names it answers to

One app serves three kinds of name; `box.env` lists them and `update` gives each a
certificate the first time it sees it.

- `PIT_DOMAIN` — the tool (`beta.chunkingtools.com` since 2026-10-11). Everything a
  reader's browser keeps (class lists, self-marking) belongs to this name alone.
- `PIT_SITE_DOMAIN` — the landing page on the bare domain, `www.` sent to it. The app
  recognises the host (`SITE_HOST` in `demo/app.py`, which must match) and serves only
  the landing page there; any other path is sent to the tool.
- `PIT_MOVED_DOMAINS` — the tool's old names (`demo.chunkingtools.com`). nginx sends
  each to the same path on the tool, so handed-out links still work.

## Who is using it

Both the tool and the landing page log to `/var/log/nginx/pit.log`, one tab-separated
line per request with how long it took (the `pit` format in `nginx.conf.template`).
Nothing else is collected: no analytics script, no cookies, which is what `/help#privacy`
tells readers.

```bash
ssh pit 'python3 ~/problem-instantiation-tool/deploy/box.py stats'            # last 24 h
ssh pit 'python3 ~/problem-instantiation-tool/deploy/box.py stats --hours 2'
```

It prints how many visitors opened a question or a paper — the number that means
people, since scanners ask for `/` by the dozen but never for a paper — then requests
and distinct addresses (bots, Meta's link checks and the box's own `pit-check` apart;
your own browsing still counts), each kind of page with its median, 95th-percentile
and slowest time, the busiest minute, and how many were turned away: 503 means the 24-in-flight cap was full, 429 one address going too
fast. Many 503s, or a 95% creeping past a few seconds, is the sign to look at a bigger
box. It reads today's log and yesterday's; logrotate keeps 14 days, older ones gzipped.

A link handed out somewhere (a newsletter, a post) can carry `?from=<tag>`, e.g.
`https://chunkingtools.com/?from=nov-2026-nl`; the page is the same with or without it. Stats
then add a line per tag: how many addresses came by it and how many of those opened a
question or a paper. Tags are lowercase letters, digits and `-`, up to 32 characters.

## Reading what people report

Every generated page carries a "Something wrong here?" form. It posts the document, the
seed, the question and one line to `/report`, which appends a JSON line to
`/var/lib/pit-demo/reports.jsonl` — the unit's `StateDirectory=`, so systemd creates it
owned by the service and leaves it alone across deploys.

```bash
ssh pit 'python3 ~/problem-instantiation-tool/deploy/box.py reports'
```

Each one prints with the URL that regenerates the exact page it is about, numbers and
all. Nothing notifies you; at this volume, looking is the right interface. nginx holds
`/report` to a far tighter rate than the pages, since it is the one path that writes.

## Letting someone audit the library

`/api` serves the same generators as JSON — one problem type across many seeds, for
someone checking variation and memo correctness at a scale no reader reaches. It is off
unless `PIT_API_TOKENS` is set in `box.env` as `name:token` pairs, so a box that was
never meant to serve it does not.

```bash
ssh pit 'cd problem-instantiation-tool/deploy && python3 -c "
import secrets; print(secrets.token_urlsafe(32))"'     # then add name:token to box.env
ssh pit 'sudo systemctl restart pit-demo'               # a token change needs no deploy
```

Keep `box.env` at `chmod 600`. To withdraw one person, delete their pair and restart —
nobody else is affected. `box.py check` asks `/api/problems` expecting a `401`: that
says the route is wired and shut, and needs no secret to verify. `503` there means the
tokens never reached the service. The brief handed to whoever uses it is
`docs/api-brief.md`.

## Hearing about a report

A reader's "Something wrong here?" is appended to `/var/lib/pit-demo/reports.jsonl`
(`box.py reports` lists them), and, if `PIT_NTFY_TOPIC` is set in `box.env`, pushed to
any phone subscribed to that topic in the ntfy app, with a tap through to the page.
The file is the record; the push is a nudge, and one that fails is logged, not raised.

```bash
python3 -c "import secrets; print('pit-' + secrets.token_urlsafe(16))"  # the topic
# add PIT_NTFY_TOPIC="<topic>" to the box's box.env, subscribe in the app, then:
ssh pit 'sudo systemctl restart pit-demo'
```

## Hearing that it's down

UptimeRobot (free plan, the user's own account, alerts by email and its phone app)
checks every 5 minutes, from outside AWS, with plain HTTP monitors:

| Monitor | URL |
|---|---|
| tool up | `https://beta.chunkingtools.com/healthz` |
| a paper builds | `https://beta.chunkingtools.com/paper/2025_mj_p1?seed=7` |
| landing page | `https://chunkingtools.com/` |

Each only asks for a 2xx; keyword, SSL and domain checks are on the paid plans. The
paper monitor still notices a broken Deno/KaTeX pass while `/healthz` answers, since a
failed render is a 5xx. The free plan asks with `HEAD`, which the app answers wherever
it answers `GET` (`_HeadAsGet` in `demo/app.py`); a 405 there means that broke. A down/up pair around 01:30 SAST is the nightly reboot below, not a
fault. The AWS-native alternative (Route 53 health checks + a us-east-1 CloudWatch
alarm + SNS email) was weighed on 2026-10-11 and left for later: about $2.50 a month
per check against free.

## What runs by itself

- `certbot.timer` renews the certificate and reloads nginx through the deploy hook.
- `pit-demo.service` restarts the site on failure and starts it at boot.
- `unattended-upgrades` installs security updates nightly and, when one needs it,
  reboots at 23:30 UTC (01:30 SAST); `box.py update` installs that setting
  (`apt-auto-reboot.conf`) and the 1 GB `/swapfile`.

Nothing else is scheduled: no cron, no build step on the box.

## What is deliberately not there

- **No database, no user accounts, no stored answers.** The site hands out generated
  pages; a seed in the URL is what makes one reproducible. The only thing written is a
  report someone chose to send, and it holds no more than they typed. An API token is
  not an account either: it names a request so it can be withdrawn, and nothing about
  its holder is kept.
- **No Chrome.** The PDF path (`worksheets.paper --pdf`) is a CLI thing and stays on the
  dev machine.
- **No test tooling.** `uv sync --no-dev` leaves pytest and ruff off the box.
- **The tool isn't found by search.** On `beta.` the app sends `X-Robots-Tag: noindex`
  and a blanket `robots.txt` (link previews excepted); the tool is shared by link. Only
  the landing page on the bare domain may be indexed.
