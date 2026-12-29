// The emailed link's token sits after the #, which no server is sent. Move it into the
// form, take it out of the address bar and the history, and go on. This only looks the
// link up: using it takes a tap on the next page.
(() => {
  const form = document.getElementById("link-form");
  const token = location.hash.slice(1);
  if (!form || !token) return;
  history.replaceState(null, "", location.pathname);
  form.elements.token.value = token;
  form.submit();
})();
