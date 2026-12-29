// Keeps what the sequences check just marked, in this browser, for the report
// (/me/report). The page carries the results as data, without the day; results.js does
// the keeping. Nothing is sent.
(() => {
  const data = document.getElementById('check-results');
  const results = window.pitResults;
  if (!data || !results) return;
  const date = results.today();
  results.put(JSON.parse(data.textContent).map(r => ({ ...r, date })));
})();
