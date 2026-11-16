# Next deploy: what to check

What still needs a look once it is live; the lines marked "not yet deployed" wait for
the next deploy. Delete the lines as they are checked, and the file when it's empty.

## Before this deploy: the new names

The tool moves to `beta.chunkingtools.com`, the bare domain becomes the landing page,
and `demo.` redirects to `beta.`. Do these first, or nginx has no site for `beta.`:

1. DNS: A records for `chunkingtools.com`, `www` and `beta` → `15.240.144.24` (the
   parking ALIAS/CNAME removed, MX left alone). Wait until
   `dig +short beta.chunkingtools.com chunkingtools.com www.chunkingtools.com` gives
   the box's address for all three.
2. On the box, `ssh pit` and edit `~/problem-instantiation-tool/deploy/box.env`:
   `PIT_DOMAIN="beta.chunkingtools.com"`, and add
   `PIT_SITE_DOMAIN="chunkingtools.com"` and
   `PIT_MOVED_DOMAINS="demo.chunkingtools.com"`. Same edit in the local copy.
3. Deploy as usual. The update fetches the two new certificates itself (it says
   "certificates" and runs certbot twice), then checks all three names.
4. If the API's auditor has the old base URL, send them `https://beta.chunkingtools.com/api`:
   a redirect to another name drops the `Authorization` header.

## Look at, on the phone

- **Landing page** (not yet deployed): `https://chunkingtools.com/` is the front page,
  What's new at the bottom; every link into the tool opens on `beta.`. `www.` and
  `http://` both land on it. `https://demo.chunkingtools.com/paper/2025_mj_p1?seed=7`
  ends up at the same path on `beta.`. Paste `chunkingtools.com` into WhatsApp: the card
  shows.

- **November P1s** (not yet deployed): the menu lists November 2024 and
  November 2023 Paper 1 after the May/June papers, with no "Draft" label;
  `/paper/2024_nov_p1?seed=77` and `/paper/2023_nov_p1?seed=11` open, with their
  memos and self-marking. On `/home`, both have a tab. In Hand out a class, a
  printed set of either starts each student on a fresh sheet (22 + 7 pages).

- **Question dropdown** (7edb1b3): a paper's tabs are one "Question N" dropdown, and
  picking "Memo" jumps to the memo.
- **Print in Facebook's browser** (e402b31): open a link from Messenger and tap Print; it
  says how to open the page in a browser that prints, instead of doing nothing.
- **Memo later** (e0273f2, 7417530): in Hand out a class, untick the memo box; the paper
  links end `&memo=0` and open with no memo; "Copy memo list, for later" gives
  `&memo=only` links that open the memo alone, titled "#NNNN memo".
- **Hand-out panel** (e0273f2): it fits the phone's width and isn't cut off at the left.
- **Link preview** (e925131): pasting the site into WhatsApp shows "Gr 12 NSC Maths
  Papers - new numbers + memo every time" without the cut eating the point.
- **Pitch** (26d90aa): the masthead says a class is handed out, not printed.
- **Linked fonts** (720fc78): the maths looks as before, on the phone and in a printed
  PDF, and Next loads a new variant noticeably faster. (Size and caching checked live
  2026-10-08: a paper is 55 KB over the wire, was 327 KB.)
- **Saved classes** (not yet deployed): in Hand out a class, Class → New class…, name it
  and paste names; reload and it's still chosen. Copy the list, then under Earlier
  hand-outs, "Memo list" copies that hand-out's memo links with the names. Back up
  classes downloads a file; Restore takes it back (try it on the phone from the PC's
  file, too). On the phone, the panel scrolls itself when it's taller than the screen.
- **Versions** (not yet deployed): in Hand out a class, Versions → 4. The list deals
  4 IDs in turn down the class, and the papers/memos print links print just those 4.
  Earlier hand-outs says "in 4 versions"; the setting is still chosen after a reload.
- **Front page** (50c7c82, not yet deployed): `/home` opens on 2025 P1 Q1 for a random
  student; New numbers changes the question and memo together; Q4 shows its diagram;
  the bar with the button stays pinned while scrolling a long question; the two links
  under the card open that student in the tool. Only at `/home` for now: serving it at
  the bare `chunkingtools.com` waits on the apex DNS + cert, and on whether it drops
  the site-wide `noindex`.
- **Repeated roots** (d26f652, not yet deployed): `/paper/2025_mj_p1?seed=26`, memo 1.1.1
  reads `2(x + 6)² = 0`, `x + 6 = 0 (repeated real roots)`, `x = −6`, with no "or".

- **Self-marking** (not yet deployed): open a paper's Memo tab. Each line has buttons
  0 to its marks; tapping one fills in the total in the tab bar and the per-question
  chips; tapping it again takes it back. Reload: the marks are still there. On the
  phone a 6-mark line's buttons fit on one line. A `&memo=0` paper has no buttons, and
  printing the memo leaves them off.

- **How-to page** (not yet deployed): `/help` reads well on the phone; its contents
  links jump to their sections. It's linked from the tool's "How to use this" (The
  full guide →), from `/home` (top bar and under Open the papers), and from the
  self-marking box on a memo.

## Check on the box (not yet deployed)

- **Seed 1414** (12ba8b9): `/paper/2025_mj_p2?seed=1414` opens. Until this deploys,
  don't open it on the live site: it holds one of the two workers until a restart.
- **Headers** (fb49305): `curl -sD - -o /dev/null https://beta.chunkingtools.com/healthz`
  shows `server: nginx` with no version, `strict-transport-security`,
  `x-frame-options: SAMEORIGIN`, `x-content-type-options: nosniff` and a
  `referrer-policy`.
- **Sandbox** (pit-demo.service): `box.py update`'s checks pass, then
  `ssh pit 'systemd-analyze security pit-demo | tail -1'` scores lower (better) than
  the ~9.6 "UNSAFE" of an unsandboxed unit.
- **Auto-reboot and swap** (not yet deployed): the update prints a "system" step. Then
  `ssh pit 'swapon --show; sysctl vm.swappiness; apt-config dump | grep Automatic-Reboot'`
  shows `/swapfile` 1G, `10`, and Automatic-Reboot "true" at "23:30". After the next
  kernel update the box reboots itself at 01:30 SAST; `uptime` the morning after.
- **Stats and the 16 cap** (not yet deployed): open a few pages, then
  `ssh pit 'python3 ~/problem-instantiation-tool/deploy/box.py stats --hours 1'` lists
  them with their times. `grep inflight /etc/nginx/sites-enabled/beta.chunkingtools.com`
  says 16.
- **Once, while there:**
  `ssh pit 'systemctl is-enabled unattended-upgrades; ls /var/run/reboot-required 2>/dev/null; stat -c %a ~/problem-instantiation-tool/deploy/box.env'`
  should say `enabled`, list no pending reboot (or reboot it at a quiet hour), and
  `600`.
