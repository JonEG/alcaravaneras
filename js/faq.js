(() => {
  "use strict";

  const translate = window.t || ((key) => key);

  function normalizeText(value) {
    return String(value || "")
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/ß/g, "ss")
      .trim();
  }

  function initAccordion(root) {
    const triggers = Array.from(root.querySelectorAll(".faq-trigger"));
    if (!triggers.length) return;

    const setExpanded = (trigger, expanded) => {
      const panelId = trigger.getAttribute("aria-controls");
      const panel = panelId ? document.getElementById(panelId) : null;
      const item = trigger.closest(".faq-item");
      trigger.setAttribute("aria-expanded", expanded ? "true" : "false");
      if (panel) panel.hidden = !expanded;
      if (item) item.classList.toggle("is-open", expanded);
    };

    // Progressive enhancement: collapse all except items explicitly marked open
    triggers.forEach((trigger) => {
      const startOpen = trigger.dataset.defaultOpen === "true";
      setExpanded(trigger, startOpen);

      trigger.addEventListener("click", () => {
        const isExpanded = trigger.getAttribute("aria-expanded") === "true";
        setExpanded(trigger, !isExpanded);
      });

      trigger.addEventListener("keydown", (event) => {
        const visibleTriggers = triggers.filter((btn) => {
          const item = btn.closest(".faq-item");
          const group = btn.closest(".faq-category-group");
          return (!item || !item.hidden) && (!group || !group.hidden);
        });
        const index = visibleTriggers.indexOf(trigger);
        if (index === -1) return;

        let targetIndex = -1;
        if (event.key === "ArrowDown") targetIndex = (index + 1) % visibleTriggers.length;
        else if (event.key === "ArrowUp") targetIndex = (index - 1 + visibleTriggers.length) % visibleTriggers.length;
        else if (event.key === "Home") targetIndex = 0;
        else if (event.key === "End") targetIndex = visibleTriggers.length - 1;

        if (targetIndex >= 0) {
          event.preventDefault();
          visibleTriggers[targetIndex].focus();
        }
      });
    });
  }

  function initFaqPage() {
    const searchInput = document.getElementById("faq-search");
    const clearBtn = document.getElementById("faq-search-clear");
    const statusEl = document.getElementById("faq-search-status");
    const emptyState = document.getElementById("faq-empty-state");
    const emptyResetBtn = document.getElementById("faq-empty-reset");
    const categoryButtons = Array.from(document.querySelectorAll(".faq-category-btn"));
    const groups = Array.from(document.querySelectorAll(".faq-category-group"));
    const items = Array.from(document.querySelectorAll(".faq-item[data-category]"));

    if (!groups.length || !items.length) return;

    let activeCategory = "all";

    const indexedItems = items.map((item) => {
      const trigger = item.querySelector(".faq-trigger");
      const panel = item.querySelector(".faq-panel");
      return {
        element: item,
        trigger,
        panel,
        category: item.dataset.category || "",
        searchText: normalizeText(
          (trigger ? trigger.textContent : "") + " " + (panel ? panel.textContent : "")
        ),
      };
    });

    const applyFilter = () => {
      const rawQuery = searchInput ? searchInput.value : "";
      const query = normalizeText(rawQuery);
      const hasQuery = query.length > 0;

      if (clearBtn) clearBtn.hidden = !hasQuery;

      let visibleCount = 0;
      const groupVisibleCounts = new Map();
      groups.forEach((group) => groupVisibleCounts.set(group.dataset.categoryGroup, 0));

      indexedItems.forEach((entry) => {
        // When searching, search across all categories regardless of selected category
        const matchesCategory = hasQuery || activeCategory === "all" || entry.category === activeCategory;
        const matchesQuery = !hasQuery || entry.searchText.includes(query);
        const visible = matchesCategory && matchesQuery;

        entry.element.hidden = !visible;
        if (visible) {
          visibleCount += 1;
          groupVisibleCounts.set(
            entry.category,
            (groupVisibleCounts.get(entry.category) || 0) + 1
          );
        }
      });

      groups.forEach((group) => {
        const count = groupVisibleCounts.get(group.dataset.categoryGroup) || 0;
        group.hidden = count === 0;
      });

      if (emptyState) {
        emptyState.hidden = visibleCount > 0;
      }

      if (statusEl) {
        if (hasQuery) {
          if (visibleCount === 0) {
            statusEl.textContent = translate("faq.noResultsStatus");
          } else if (visibleCount === 1) {
            statusEl.textContent = translate("faq.oneResultStatus");
          } else {
            statusEl.textContent = translate("faq.manyResultsStatus", { count: visibleCount });
          }
        } else {
          statusEl.textContent = "";
        }
      }
    };

    const setActiveCategory = (category, shouldScroll) => {
      activeCategory = category;
      categoryButtons.forEach((btn) => {
        const isCurrent = btn.dataset.categoryTarget === category;
        btn.setAttribute("aria-pressed", isCurrent ? "true" : "false");
      });
      applyFilter();

      if (shouldScroll && category !== "all") {
        const group = groups.find((g) => g.dataset.categoryGroup === category);
        if (group && !group.hidden) {
          group.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      }
    };

    categoryButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.dataset.categoryTarget || "all";
        if (searchInput && searchInput.value.trim()) {
          searchInput.value = "";
        }
        setActiveCategory(target, target !== "all");
      });
    });

    if (searchInput) {
      searchInput.addEventListener("input", applyFilter);
    }

    const resetAll = () => {
      if (searchInput) {
        searchInput.value = "";
        searchInput.focus();
      }
      setActiveCategory("all", false);
    };

    if (clearBtn) clearBtn.addEventListener("click", resetAll);
    if (emptyResetBtn) emptyResetBtn.addEventListener("click", resetAll);

    applyFilter();
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".faq-accordion-root").forEach(initAccordion);
    if (document.body.dataset.page === "faq") {
      initFaqPage();
    }
  });
})();
