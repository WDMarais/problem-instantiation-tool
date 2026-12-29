// Saves this browser's results (results.js) to the profile it was joined to, and takes
// the profile's own list back. It runs on the account's pages, for a browser someone
// joined to a profile there; nothing is sent from anywhere else.
//
// What changed is worked out against the list as it stood after the last sync, kept
// here as "pit.synced", so a mark made on a page without this script isn't missed. The
// list belongs to one profile: joined to another, this browser first sets aside what
// it had saved for the last one, so one student's results never go to another's.
(() => {
  const KEY = "pit.synced";
  const AT_ONCE = 500;
  const state = document.getElementById("sync-state");
  const results = window.pitResults;

  if (document.getElementById("clear-device")) {
    results.clear();
    localStorage.removeItem(KEY);
    return;
  }
  if (!state) return;

  const keyOf = (r) => `${r.from} ${r.skill}`;
  const text = JSON.stringify;

  function lastSync() {
    try {
      const got = JSON.parse(localStorage.getItem(KEY));
      return Array.isArray(got?.results) ? got : null;
    } catch {
      return null;
    }
  }

  // what turns the list `from` into the list `to`
  function changes(from, to) {
    const was = new Map(from.map((r) => [keyOf(r), text(r)]));
    const is = new Set(to.map(keyOf));
    return {
      put: to.filter((r) => was.get(keyOf(r)) !== text(r)),
      removed: from
        .filter((r) => !is.has(keyOf(r)))
        .map(({ from: source, skill }) => ({ from: source, skill })),
    };
  }

  async function call(options) {
    const reply = await fetch("/me/sync", { credentials: "same-origin", ...options });
    if (!reply.ok) throw new Error(`sync: ${reply.status}`);
    return reply.json();
  }

  async function sync() {
    const { csrf, profile, results: held } = await call({});
    const last = lastSync();
    let sent = results.all();
    let todo = changes(last ? last.results : [], sent);
    // someone else's profile: what is missing here was never removed from this one
    if (last && last.profile !== profile) todo.removed = [];
    let server = held;
    for (;;) {
      while (todo.put.length || todo.removed.length) {
        const removed = todo.removed.splice(0, AT_ONCE);
        const put = todo.put.splice(0, AT_ONCE);
        const reply = await call({
          method: "POST",
          headers: { "Content-Type": "application/json", "X-Pit-Csrf": csrf },
          body: text({ put, removed }),
        });
        server = reply.results;
      }
      // a mark made in another tab meanwhile goes too, before the list is replaced
      const now = results.all();
      todo = changes(sent, now);
      if (!todo.put.length && !todo.removed.length) break;
      sent = now;
    }
    results.replace(server);
    localStorage.setItem(KEY, text({ profile, results: results.all() }));
    state.textContent = "This device's results are saved to this profile.";
  }

  // one tab at a time, where the browser can say so
  const run = () =>
    sync().catch((e) => {
      console.error(e);
      state.textContent =
        "Not saved this time. Your results are still on this device; open this page " +
        "again to retry.";
    });
  if (navigator.locks) navigator.locks.request("pit.sync", run);
  else run();
})();
