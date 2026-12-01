(function () {
  "use strict";

  const mapElement = document.getElementById("sports-courts-map");
  const consentPlaceholder = document.getElementById("sports-map-consent");
  const mapStatus = document.getElementById("sports-map-status");
  if (!mapElement || !consentPlaceholder) return;

  let activeMap = null;
  let activeTileLayer = null;
  let leafletPromise = null;

  const COURTS = [
    {
      id: "volleyball",
      color: "#c26a1b",
      fillColor: "#ea904b",
      titleKey: "sportsMap.volleyballTitle",
      descKey: "sportsMap.volleyballDesc",
      center: [28.1324639, -15.4290511],
      coords: [
        [28.1325277, -15.4291241],
        [28.1324404, -15.4291504],
        [28.1324, -15.428978],
        [28.1324873, -15.4289517],
      ],
    },
    {
      id: "basketball",
      color: "#07558a",
      fillColor: "#0096c7",
      titleKey: "sportsMap.basketballTitle",
      descKey: "sportsMap.basketballDesc",
      center: [28.1325992, -15.4289959],
      coords: [
        [28.1326866, -15.4291053],
        [28.1325711, -15.42914],
        [28.1325118, -15.4288864],
        [28.1326273, -15.4288517],
      ],
    },
    {
      id: "soccer",
      color: "#1e6b45",
      fillColor: "#2d936c",
      titleKey: "sportsMap.soccerTitle",
      descKey: "sportsMap.soccerDesc",
      center: [28.1327914, -15.4288963],
      coords: [
        [28.1329179, -15.4290578],
        [28.1327538, -15.429108],
        [28.132665, -15.4287348],
        [28.132829, -15.4286846],
      ],
    },
  ];

  function loadLeaflet() {
    if (window.L) return Promise.resolve();
    if (leafletPromise) return leafletPromise;
    leafletPromise = new Promise((resolve, reject) => {
      const stylesheet = document.createElement("link");
      stylesheet.rel = "stylesheet";
      stylesheet.href = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css";
      stylesheet.integrity = "sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=";
      stylesheet.crossOrigin = "";
      document.head.append(stylesheet);

      const script = document.createElement("script");
      script.src = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js";
      script.integrity = "sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=";
      script.crossOrigin = "";
      script.onload = resolve;
      script.onerror = () => reject(new Error("leaflet"));
      document.head.append(script);
    });
    return leafletPromise;
  }

  function escapeHtml(value) {
    return String(value || "").replace(/[&<>"']/g, (ch) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    }[ch]));
  }

  function disableMap() {
    if (activeTileLayer) activeTileLayer.remove();
    mapElement.hidden = true;
    consentPlaceholder.hidden = false;
  }

  function enableMap() {
    if (!window.AlcaravanerasConsent?.has("openstreetmap")) return;
    if (activeMap) {
      mapElement.hidden = false;
      consentPlaceholder.hidden = true;
      activeTileLayer?.addTo(activeMap);
      window.setTimeout(() => activeMap.invalidateSize(), 80);
      return;
    }
    loadLeaflet().then(initializeMap).catch(() => {
      consentPlaceholder.hidden = false;
      if (mapStatus) mapStatus.textContent = window.t("errors.map");
      leafletPromise = null;
    });
  }

  function initializeMap() {
    if (activeMap || !window.L || !window.AlcaravanerasConsent?.has("openstreetmap")) return;
    const t = window.t;
    const tileUrl = window.ALCARAVANERAS_MAP_TILE_URL || mapElement.dataset.tileUrl || "https://tile.openstreetmap.org/{z}/{x}/{y}.png";

    mapElement.hidden = false;
    consentPlaceholder.hidden = true;

    const map = activeMap = L.map(mapElement, {
      center: [28.132642, -15.429037],
      zoom: 19,
      scrollWheelZoom: false,
      zoomControl: true,
      attributionControl: true,
    });

    activeTileLayer = L.tileLayer(tileUrl, {
      maxZoom: 20,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors</a>',
      crossOrigin: true,
    }).addTo(map).on("tileerror", () => {
      if (mapStatus) mapStatus.textContent = t("map.tilesError");
    });

    const courtLayers = {};
    const categoryLabel = t("sportsMap.category");
    const osmNote = t("map.osmSource");

    COURTS.forEach((court) => {
      const title = t(court.titleKey);
      const description = t(court.descKey);
      const popupHtml =
        '<p class="beach-popup-category">' + escapeHtml(categoryLabel) + "</p>" +
        '<h3 class="beach-popup-title">' + escapeHtml(title) + "</h3>" +
        '<p class="beach-popup-description">' + escapeHtml(description) + "</p>" +
        '<span class="beach-popup-approx">' + escapeHtml(osmNote) + "</span>";

      const polygon = L.polygon(court.coords, {
        color: court.color,
        weight: 2,
        opacity: 0.95,
        fillColor: court.fillColor,
        fillOpacity: 0.35,
      }).bindPopup(popupHtml, { minWidth: 190, maxWidth: 260 });

      const icon = L.divIcon({
        className: "",
        html: '<span class="facility-marker category-sports" style="background:' + court.color + '"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg></span>',
        iconSize: [34, 34],
        iconAnchor: [17, 17],
        popupAnchor: [0, -16],
      });

      const marker = L.marker(court.center, {
        icon: icon,
        title: title,
        alt: title,
        keyboard: true,
      }).bindPopup(popupHtml, { minWidth: 190, maxWidth: 260 });

      const group = L.featureGroup([polygon, marker]);
      courtLayers[court.id] = group;

      const filter = document.querySelector('[data-court-filter="' + court.id + '"]');
      if (!filter || filter.checked) group.addTo(map);
    });

    document.querySelectorAll("[data-court-filter]").forEach((input) => {
      input.addEventListener("change", () => {
        const layer = courtLayers[input.dataset.courtFilter];
        if (!layer) return;
        if (input.checked) layer.addTo(map);
        else map.removeLayer(layer);
      });
    });

    const fullscreenButton = document.getElementById("sports-map-fullscreen");
    const exitFullscreenButton = document.getElementById("sports-map-exit-fullscreen");
    const shell = document.getElementById("sports-map-shell");
    if (fullscreenButton && exitFullscreenButton && shell) {
      const updateFullscreenButton = () => {
        const full = document.fullscreenElement === shell || shell.classList.contains("is-fullscreen-fallback");
        fullscreenButton.textContent = t("map.fullscreen");
        fullscreenButton.setAttribute("aria-label", t("map.fullscreen"));
        exitFullscreenButton.textContent = t("map.exitFullscreen");
        exitFullscreenButton.hidden = !full;
        window.setTimeout(() => map.invalidateSize(), 80);
      };
      fullscreenButton.addEventListener("click", async () => {
        try {
          if (document.fullscreenElement === shell) await document.exitFullscreen();
          else if (shell.requestFullscreen) await shell.requestFullscreen();
          else shell.classList.toggle("is-fullscreen-fallback");
        } catch (error) {
          shell.classList.toggle("is-fullscreen-fallback");
        }
        updateFullscreenButton();
      });
      exitFullscreenButton.addEventListener("click", async () => {
        try {
          if (document.fullscreenElement === shell) await document.exitFullscreen();
          else shell.classList.remove("is-fullscreen-fallback");
        } catch (error) {
          shell.classList.remove("is-fullscreen-fallback");
        }
        updateFullscreenButton();
      });
      document.addEventListener("fullscreenchange", updateFullscreenButton);
      document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && shell.classList.contains("is-fullscreen-fallback")) {
          shell.classList.remove("is-fullscreen-fallback");
          updateFullscreenButton();
          window.setTimeout(() => map.invalidateSize(), 80);
        }
      });
    }

    window.addEventListener("resize", () => map.invalidateSize({ debounceMoveend: true }));
    window.setTimeout(() => map.invalidateSize(), 250);
  }

  document.addEventListener("site-consent-change", (event) => {
    if (event.detail?.openstreetmap) enableMap();
    else disableMap();
  });
  if (window.AlcaravanerasConsent?.has("openstreetmap")) enableMap();
  else disableMap();
})();
