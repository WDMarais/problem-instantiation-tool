# Next deploy: what to check

What is on `unit-steps` but not yet live, and what to look at once it is. Delete the
lines as they are checked, and the file when it's empty.

## Ship

1. `git checkout main && git merge --ff-only unit-steps` (once the suite is green).
2. `! git checkout main && bash deploy/deploy.sh; git checkout unit-steps`
   (attended: AWS SSO login, sudo prompts).

## Turn on the report push (once, on the box)

1. Make a topic: `python3 -c "import secrets; print('pit-' + secrets.token_urlsafe(16))"`
2. Subscribe to it in the ntfy phone app.
3. Add `PIT_NTFY_TOPIC="<topic>"` to `deploy/box.env` on the box.
4. `ssh pit 'sudo systemctl restart pit-demo'`

## Look at, on the phone

- **Report push** (cee4baa): send a report from a paper; the push arrives, and tapping it
  opens that paper at that variant. `box.py reports` still lists it.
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
- **Linked fonts**: the maths looks as before, on the phone and in a printed PDF;
  Next loads a new variant noticeably faster. From here:
  `curl -s -o /dev/null -H 'Accept-Encoding: gzip' -w '%{size_download}\n'
  'https://demo.chunkingtools.com/paper/2025_mj_p1?seed=412'` is ~36000, not ~327000,
  and `curl -s -o /dev/null -D - https://demo.chunkingtools.com/static/katex/0.16.11/katex.css`
  says
  `cache-control: public, max-age=31536000, immutable`.
