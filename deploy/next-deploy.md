# Next deploy: what to check

What still needs a look now that it is live (deployed 2026-11-21, 4d2b4e8); lines
marked "not yet deployed" wait for the next deploy. Delete the lines as they are
checked, and the file when it's empty.

If the API's auditor has the old base URL, send them `https://beta.chunkingtools.com/api`:
a redirect to another name drops the `Authorization` header.

## Look at, on the phone

- **Depreciation to zero** (237dbd1): November 2023 Paper 1's memo
  for 6.2.1 shows 100/r as a step and rounds up only when the years come out as a
  fraction. Its served links moved on purpose (pins accepted in the same commit).
- **SRS teaser** (not yet deployed, branch srs-teaser): `/srs/simulated` is
  served without drafts now, still linked from nowhere. On the phone: it opens on
  day 7 with a plain intro, ← Day / Day → buttons, each question's steps in plain
  words with "back in N days", and a strip per step at the end. No sideways
  scroll. Stream 2 links it from the front page once you're happy.
- **November P2s** (6256b68): the menu lists November 2024 and 2023
  Paper 2, each after its Paper 1, with no "Draft" label; both open with memos and
  self-marking, and What's new on the landing page names them. In Hand out a
  class, a printed set starts each student on a fresh sheet: 2024 P2 is 23 + 7
  pages (its memo starts Q10 and Q11 on fresh pages), 2023 P2 24 + 6. 2024 P2's
  10.1 rotates five proofs by seed (the proportionality theorem in two ratio forms,
  the equiangular theorem with its construction at A, B or C): flick through a few
  seeds and check each figure matches its memo.

- **What's new in the tool** (4d2b4e8): on `beta.`, the header has a
  "What's new" fold-out under "How to use this" with the newest three entries;
  "All updates →" opens the landing page's full list. Fits the phone's width.

- **Landing page**: `https://chunkingtools.com/` is the front page, What's new at the
  bottom; every link into the tool opens on `beta.`. Paste `chunkingtools.com` into
  WhatsApp: the card shows. (The redirects from `www.`, `http://` and `demo.` were
  checked from the PC.)

- **November P1s**: the menu lists November 2024 and November 2023 Paper 1 after the
  May/June papers, with no "Draft" label, in the left column with the sheets on the
  right (one column on the phone). Both papers open with their memos and
  self-marking. On `/home`, both have a tab. In Hand out a class, a printed set of
  either starts each student on a fresh sheet (22 + 7 pages).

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
- **Saved classes**: in Hand out a class, Class → New class…, name it and paste names;
  reload and it's still chosen. Copy the list, then under Earlier hand-outs, "Memo
  list" copies that hand-out's memo links with the names. Back up classes downloads a
  file; Restore takes it back (try it on the phone from the PC's file, too). On the
  phone, the panel scrolls itself when it's taller than the screen.
- **Versions**: in Hand out a class, Versions → 4. The list deals 4 IDs in turn down
  the class, and the papers/memos print links print just those 4. Earlier hand-outs
  says "in 4 versions"; the setting is still chosen after a reload.
- **Front page** (50c7c82): `/home` opens on a paper's Q1 for a random student; New
  numbers changes the question and memo together; Q4 shows its diagram; the bar with
  the button stays pinned while scrolling a long question; the two links under the
  card open that student in the tool. Still open: whether it drops the site-wide
  `noindex`.
- **Repeated roots** (d26f652): `/paper/2025_mj_p1?seed=26`, memo 1.1.1 reads
  `2(x + 6)² = 0`, `x + 6 = 0 (repeated real roots)`, `x = −6`, with no "or".

- **Self-marking**: open a paper's Memo tab. Each line has buttons 0 to its marks;
  tapping one fills in the total in the tab bar and the per-question chips; tapping it
  again takes it back. Reload: the marks are still there. On the phone a 6-mark line's
  buttons fit on one line. A `&memo=0` paper has no buttons, and printing the memo
  leaves them off.

- **How-to page**: `/help` reads well on the phone; its contents links jump to their
  sections. It's linked from the tool's "How to use this" (The full guide →), from
  `/home` (top bar and under Open the papers), and from the self-marking box on a memo.

## Check on the box

- **Grading fixes** (6f901ca, a3e6c2e, f0f711f, eefeb72, 2656f8f):
  through the API, "40°" scores like "40", "(2,375; -3)" reads as a point, 0,00 no
  longer scores for a nonzero answer, and {5; 8} for {5; -8} scores 1 of 2.

- **Sandbox** (pit-demo.service): `ssh pit 'systemd-analyze security pit-demo | tail -1'`
  scores lower (better) than the ~9.6 "UNSAFE" of an unsandboxed unit.
- **Auto-reboot and swap**:
  `ssh pit 'swapon --show; sysctl vm.swappiness; apt-config dump | grep Automatic-Reboot'`
  shows `/swapfile` 1G, `10`, and Automatic-Reboot "true" at "23:30". After the next
  kernel update the box reboots itself at 01:30 SAST; `uptime` the morning after.
- **Stats and the 16 cap**: open a few pages, then
  `ssh pit 'python3 ~/problem-instantiation-tool/deploy/box.py stats --hours 1'` lists
  them with their times. `grep inflight /etc/nginx/sites-enabled/beta.chunkingtools.com`
  says 16.
- **Once, while there:**
  `ssh pit 'systemctl is-enabled unattended-upgrades; ls /var/run/reboot-required 2>/dev/null; stat -c %a ~/problem-instantiation-tool/deploy/box.env'`
  should say `enabled`, list no pending reboot (or reboot it at a quiet hour), and
  `600`.
