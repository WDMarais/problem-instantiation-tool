// "Something wrong here?" on a generated page. The page knows which document and
// which seed it is, so a report carries the variant with it and can be replayed —
// the reader never has to copy the address or describe which one they had.
const mount = document.querySelector('.pit-report');
const doc = mount.dataset.doc;
const seed = Number(mount.dataset.seed);

const el = (tag, props) => Object.assign(document.createElement(tag), props);

function form() {
  const question = el('input', {
    type: 'text', id: 'pit-q', maxLength: 20, placeholder: 'e.g. 4.2',
  });
  const text = el('textarea', {
    id: 'pit-text', maxLength: 500, rows: 3,
    placeholder: 'What looks wrong? One or two lines is plenty.',
  });
  const send = el('button', { type: 'submit', className: 'pit-send', textContent: 'Send' });
  const note = el('p', { className: 'pit-note' });
  const panel = el('form', { className: 'pit-panel' });
  panel.append(
    el('label', { htmlFor: 'pit-q', textContent: 'Question' }), question,
    el('label', { htmlFor: 'pit-text', textContent: 'What is wrong' }), text,
    send, note,
  );

  panel.addEventListener('submit', async event => {
    event.preventDefault();
    if (!text.value.trim()) return;
    send.disabled = true;
    note.textContent = 'Sending…';
    try {
      const response = await fetch('/report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          doc, seed, question: question.value.trim(), text: text.value.trim(),
        }),
      });
      if (!response.ok) throw new Error(response.status);
      // the seed is what makes it findable again, so say it back
      panel.replaceChildren(el('p', {
        className: 'pit-thanks',
        textContent: `Thanks — logged against variant #${String(seed).padStart(4, '0')}.`,
      }));
    } catch {
      // the typed text stays in the box: a failed send must not lose it
      send.disabled = false;
      note.textContent = 'That did not send. Try again in a moment.';
    }
  });
  return panel;
}

const open = el('button', {
  type: 'button', className: 'pit-open', textContent: 'Something wrong here?',
});
open.addEventListener('click', () => {
  open.remove();
  const panel = form();
  mount.append(panel);
  panel.querySelector('#pit-q').focus();
});
mount.append(open);
