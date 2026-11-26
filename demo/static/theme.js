// Light or dark on screen. A paper follows the reader's system until they pick one
// here; the pick is kept in this browser for every paper, and applied before the page
// first paints by the line the site puts in its <head>. Print is always light.
(() => {
  const nav = document.querySelector('.qnav');
  if (!nav) return;
  const root = document.documentElement;
  const system = window.matchMedia('(prefers-color-scheme: dark)');
  const isDark = () => (root.dataset.theme || (system.matches ? 'dark' : 'light')) === 'dark';

  const button = Object.assign(document.createElement('button'), {
    type: 'button', className: 'pit-theme',
  });
  function draw() {
    button.textContent = isDark() ? 'Light' : 'Dark';
    button.title = isDark() ? 'Light page' : 'Dark page, for reading on screen';
  }
  button.addEventListener('click', () => {
    const theme = isDark() ? 'light' : 'dark';
    root.dataset.theme = theme;
    try { localStorage.setItem('pit-theme', theme); } catch { /* not kept */ }
    draw();
  });
  system.addEventListener('change', draw);
  nav.append(button);
  draw();
})();
