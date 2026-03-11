(function () {
  // Empêche double init (si le script est chargé 2x par erreur)
  if (window.__DASHBOARD_CHARTS_INIT__) return;
  window.__DASHBOARD_CHARTS_INIT__ = true;

  function getData() {
    return window.DASHBOARD_DATA || {
      trendLabels: [],
      trendIncome: [],
      trendExpense: [],
      catLabels: [],
      catValues: [],
    };
  }

  function destroyIfExists(key) {
    if (window[key] && typeof window[key].destroy === "function") {
      window[key].destroy();
      window[key] = null;
    }
  }

  function hide(el) { if (el) el.style.display = "none"; }
  function show(el) { if (el) el.style.display = ""; }

  function buildTrendChart() {
    const canvas = document.getElementById("trendChart");
    const fallback = document.getElementById("trendFallback");
    if (!canvas) return;

    const { trendLabels, trendIncome, trendExpense } = getData();
    const hasTrend = Array.isArray(trendLabels) && trendLabels.length &&
                     Array.isArray(trendIncome) && trendIncome.length &&
                     Array.isArray(trendExpense) && trendExpense.length;

    if (!hasTrend) {
      hide(canvas);
      show(fallback);
      destroyIfExists("__trendChart");
      return;
    }

    show(canvas);
    hide(fallback);

    // ✅ important: détruire avant de recréer
    destroyIfExists("__trendChart");

    window.__trendChart = new Chart(canvas, {
      type: "line",
      data: {
        labels: trendLabels,
        datasets: [
          { label: "Revenus", data: trendIncome, tension: 0.35 },
          { label: "Dépenses", data: trendExpense, tension: 0.35 }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false, // on gère la hauteur via CSS
        animation: false,           // évite des effets lourds
      }
    });
  }

  function buildCategoryChart() {
    const canvas = document.getElementById("categoryChart");
    const fallback = document.getElementById("catFallback");
    if (!canvas) return;

    const { catLabels, catValues } = getData();
    const hasCat = Array.isArray(catLabels) && catLabels.length &&
                   Array.isArray(catValues) && catValues.length;

    if (!hasCat) {
      hide(canvas);
      show(fallback);
      destroyIfExists("__catChart");
      return;
    }

    show(canvas);
    hide(fallback);

    // ✅ important: détruire avant de recréer
    destroyIfExists("__catChart");

    window.__catChart = new Chart(canvas, {
      type: "doughnut",
      data: {
        labels: catLabels,
        datasets: [{ data: catValues }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
      }
    });
  }

  function init() {
    // Si Chart.js n’est pas encore chargé, on réessaie vite.
    if (typeof Chart === "undefined") {
      setTimeout(init, 50);
      return;
    }
    buildTrendChart();
    buildCategoryChart();
  }

  // Init au chargement
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
