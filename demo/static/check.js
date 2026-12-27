// The algebra check's result page: a button that copies the result's link. Without
// this script the link is still there to select.
(() => {
  const link = document.getElementById('share-link');
  const copy = document.getElementById('share-copy');
  if (!link || !copy) return;
  copy.hidden = false;
  copy.addEventListener('click', async () => {
    link.select();
    try {
      await navigator.clipboard.writeText(link.value);
      copy.textContent = 'Copied';
    } catch {
      copy.textContent = 'Selected: now copy it';
    }
  });
})();
