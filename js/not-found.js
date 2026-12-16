(() => {
  "use strict";

  const payload = document.getElementById("not-found-strings");
  if (!payload) return;
  const translations = JSON.parse(payload.textContent);

  // GitHub Pages serves the root 404.html for every missing URL and keeps the
  // requested path in the address bar, so /en/… and /de/… can be answered in
  // their own language from this single file.
  const path = window.location.pathname;
  const language = path.startsWith("/en/") || path === "/en"
    ? "en"
    : path.startsWith("/de/") || path === "/de"
      ? "de"
      : "es";
  const entry = translations[language] || translations.es;

  // Spanish route → localized equivalent (mirrors src/routes.json).
  const routes = {
    "/": { en: "/en/", de: "/de/" },
    "/playa.html": { en: "/en/beach.html", de: "/de/strand.html" },
    "/servicios.html": { en: "/en/services.html", de: "/de/service.html" },
    "/accesibilidad-playa.html": { en: "/en/beach-accessibility.html", de: "/de/barrierefreiheit.html" },
    "/socorrismo.html": { en: "/en/lifeguards.html", de: "/de/rettungsschwimmer.html" },
    "/pistas-deportivas-doctor-jose-also.html": { en: "/en/doctor-jose-also-sports-courts.html", de: "/de/sportplaetze-doctor-jose-also.html" },
    "/tiempo.html": { en: "/en/weather.html", de: "/de/wetter.html" },
    "/viento.html": { en: "/en/wind.html", de: "/de/wind.html" },
    "/mareas.html": { en: "/en/tides.html", de: "/de/gezeiten.html" },
    "/temperatura-agua.html": { en: "/en/water-temperature.html", de: "/de/wassertemperatur.html" },
    "/calidad-agua.html": { en: "/en/water-quality.html", de: "/de/wasserqualitaet.html" },
    "/webcam.html": { en: "/en/live-webcam.html", de: "/de/live-webcam.html" },
    "/politica-de-cookies.html": { en: "/en/cookie-policy.html", de: "/de/cookie-richtlinie.html" },
    "/preguntas-frecuentes.html": { en: "/en/faq.html", de: "/de/haeufige-fragen.html" },
    "/historia/origen-nombre-playa-alcaravaneras.html": { en: "/en/history/origin-of-the-beach-name.html", de: "/de/geschichte/herkunft-des-strandnamens.html" },
  };

  // Rewrite the runtime dictionary before i18n.js parses it (deferred scripts
  // run in document order), so menu aria-labels follow the detected language.
  const runtimeScript = document.getElementById("site-translations");
  if (runtimeScript) {
    runtimeScript.textContent = JSON.stringify({
      locale: entry.locale,
      runtime: entry.runtime,
      fallback: entry.runtime,
    });
  }

  document.documentElement.lang = language;
  document.title = entry.title;
  const description = document.querySelector('meta[name="description"]');
  if (description) description.setAttribute("content", entry.description);

  document.querySelectorAll("[data-i18n]").forEach((element) => {
    const value = entry.strings[element.getAttribute("data-i18n")];
    if (typeof value === "string") element.textContent = value;
  });
  document.querySelectorAll("[data-i18n-html]").forEach((element) => {
    const value = entry.html[element.getAttribute("data-i18n-html")];
    if (typeof value === "string") element.innerHTML = value;
  });
  document.querySelectorAll("[data-i18n-aria]").forEach((element) => {
    const value = entry.strings[element.getAttribute("data-i18n-aria")];
    if (typeof value === "string") element.setAttribute("aria-label", value);
  });

  // Localize internal links; the language switch keeps its fixed routes.
  document.querySelectorAll("a[href]").forEach((link) => {
    if (link.closest(".language-switch")) return;
    const mapped = routes[link.getAttribute("href")];
    const target = mapped && mapped[language];
    if (target) link.setAttribute("href", target);
  });

  document.querySelectorAll(".language-switch a").forEach((link) => {
    if (link.lang === language) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
})();