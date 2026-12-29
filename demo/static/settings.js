// The light/dark setting: kept in this browser as pit-theme, which every page reads
// before it paints (demo/shell.py) and a paper's own switch sets too. Following the
// device is keeping nothing.
(() => {
  const picks = [...document.querySelectorAll('input[name="theme"]')];
  const said = document.getElementById('theme-said');
  const root = document.documentElement;
  function show() {
    const kept = root.dataset.theme || '';
    picks.forEach(p => { p.checked = p.value === kept; });
  }
  picks.forEach(p => p.addEventListener('change', () => {
    if (p.value) root.dataset.theme = p.value;
    else delete root.dataset.theme;
    try {
      if (p.value) localStorage.setItem('pit-theme', p.value);
      else localStorage.removeItem('pit-theme');
      said.textContent = 'Saved in this browser.';
    } catch {
      said.textContent = "This browser won't keep it: it holds for this page only.";
    }
  }));
  show();
})();
