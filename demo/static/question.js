// Links to one question of a paper. On the whole paper, each part has a button that
// copies a link to that part, at this paper's number, with the earlier parts of its
// question that it uses (worksheets/part_needs.py), if any; a page of some parts has
// one that draws the same parts again with new numbers. A link carries the paper, its
// number and the part, and whether the memo is held back: never marks or answers.
(() => {
  const mount = document.querySelector('.pit-question');
  if (!mount) return;
  const MAX_SEED = 9999;
  const here = new URLSearchParams(location.search);

  if (mount.dataset.parts) {
    const again = document.querySelector('.pit-again button');
    again.hidden = false;
    again.addEventListener('click', () => {
      const seed = Number(here.get('seed'));
      let s;
      do { s = 1 + Math.floor(Math.random() * MAX_SEED); } while (s === seed);
      // the rest of the address stays: the parts, a memo held back, a redo
      location.href = location.pathname +
        location.search.replace(/([?&]seed=)\d+/, `$1${s}`);
    });
    return;
  }

  // the seed last: a chat app can leave a closing bracket, as in 6.2.2(b), off the
  // end of a link
  const needs = JSON.parse(mount.dataset.needs);
  const linkTo = nums => `${location.origin}${location.pathname}?parts=${nums.join(',')}` +
    `${here.get('memo') === '0' ? '&memo=0' : ''}&seed=${here.get('seed')}`;

  const list = nums => nums.length < 2 ? nums.join('')
    : `${nums.slice(0, -1).join(', ')} and ${nums[nums.length - 1]}`;

  for (const slot of document.querySelectorAll('.qsection .slot:not(.stem)')) {
    const num = slot.querySelector('.slot-num').textContent.trim();
    const copy = document.createElement('button');
    copy.type = 'button';
    copy.className = 'pit-copy-link';
    copy.textContent = 'Copy link to this question';
    copy.setAttribute('aria-label', `Copy link to this question, ${num}`);
    const said = document.createElement('span');
    said.className = 'pit-copied';
    said.setAttribute('role', 'status');
    const earlier = needs[num] ?? [];
    let timer;
    copy.addEventListener('click', async () => {
      const link = linkTo([...earlier, num]);
      clearTimeout(timer);
      try {
        await navigator.clipboard.writeText(link);
        said.textContent = earlier.length
          ? `Copied, with ${list(earlier)}, which it needs` : 'Copied';
        // longer on the screen when there is more to read
        timer = setTimeout(() => { said.textContent = ''; }, earlier.length ? 8000 : 3000);
      } catch {
        // no clipboard access (an old browser, or not https): show it, to copy by hand
        said.textContent = link;
        getSelection().selectAllChildren(said);
      }
    });
    slot.querySelector('.slot-content').append(copy, said);
  }
})();
