(() => {
  "use strict";
  const root = document.documentElement;
  const control = document.querySelector("[data-theme-toggle]");
  if (!control) return;
  const preference = window.matchMedia("(prefers-color-scheme: light)");
  let chosen = null;
  try {
    const value = localStorage.getItem("sashido01-theme");
    if (value === "dark" || value === "light") chosen = value;
  } catch (_) { /* browser storage may be disabled */ }
  function apply() {
    if (chosen) root.dataset.theme = chosen;
    else delete root.dataset.theme;
    const dark = chosen ? chosen === "dark" : !preference.matches;
    control.textContent = dark ? control.dataset.labelLight : control.dataset.labelDark;
    control.setAttribute("aria-label", control.textContent);
    for (const img of document.querySelectorAll("img[data-picture]")) {
      const source = img.parentElement.querySelector("source");
      if (chosen) {
        source.media = "not all";
        img.src = "assets/" + img.dataset.picture + "-" + chosen + ".svg";
      } else {
        source.media = "(prefers-color-scheme: light)";
        img.src = "assets/" + img.dataset.picture + "-dark.svg";
      }
    }
  }
  control.addEventListener("click", () => {
    const dark = chosen ? chosen === "dark" : !preference.matches;
    chosen = dark ? "light" : "dark";
    try { localStorage.setItem("sashido01-theme", chosen); } catch (_) {}
    apply();
  });
  if (preference.addEventListener) preference.addEventListener("change", apply);
  apply();
  control.hidden = false;
})();
