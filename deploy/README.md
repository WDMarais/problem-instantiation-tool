# Deploying the demo site

The demo (`demo/app.py`) generates every page live: a seeded sympy build plus a Deno
KaTeX pass, about 0.2–0.6 s a page. There is no database and nothing is stored, so the
box holds no state — it is a checkout, a venv, and two services.

Two machines, as in lang-pages: this one launches and drives, the box only serves.

| File | Where it runs | What it does |
|---|---|---|
| `box.env` | both | the untracked settings (account ids, hostname); copy `box.env.example` |
| `launch-box.sh` | dev machine | creates the EC2 box: security group, SSM, Elastic IP, `ssh pit` |
| `add-deploy-key.sh` | dev machine | gives the box a read-only deploy key for the private repo |
| `bootstrap.sh` | box, once | installs nginx, certbot, uv and Deno, then hands over to `box.py setup` |
| `box.py` | box | `setup` / `update` / `check` — everything that decides anything |
| `deploy.sh` | dev machine | push main, then run `box.py update` over `ssh pit` |
| `nginx.conf.template` | box | the vhost: HTTPS, a rate limit on generated pages, proxy to uvicorn |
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
3. Add the DNS A record `PIT_DOMAIN` → that IP, and wait for it to resolve;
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

## What runs by itself

- `certbot.timer` renews the certificate and reloads nginx through the deploy hook.
- `pit-demo.service` restarts the site on failure and starts it at boot.

Nothing else is scheduled: no cron, no build step on the box.

## What is deliberately not there

- **No database, no user accounts, no stored submissions.** The site hands out generated
  pages; a seed in the URL is what makes one reproducible.
- **No Chrome.** The PDF path (`worksheets.paper --pdf`) is a CLI thing and stays on the
  dev machine.
- **No test tooling.** `uv sync --no-dev` leaves pytest and ruff off the box.
- **Nothing found by search.** The app sends `X-Robots-Tag: noindex` and a blanket
  `robots.txt`; the site is shared by link.
