/* dashboard.js — renders the four analytics charts using Chart.js */
(function () {
  "use strict";

  let charts = {};

  async function fetchData() {
    const res = await fetch(window.ANALYTICS_URL, { headers: { "X-Requested-With": "fetch" } });
    return res.json();
  }

  function destroyAll() {
    Object.values(charts).forEach((c) => c && c.destroy());
    charts = {};
  }

  async function render() {
    const data = await fetchData();
    const c = window.EmotionAI.chartColors();
    Chart.defaults.color = c.text;
    Chart.defaults.font.family = "Inter, sans-serif";

    const labels = Object.keys(data.distribution);
    const counts = Object.values(data.distribution);

    destroyAll();

    // Pie / doughnut — distribution
    charts.dist = new Chart(document.getElementById("distributionChart"), {
      type: "doughnut",
      data: { labels, datasets: [{ data: counts, backgroundColor: c.palette, borderWidth: 0 }] },
      options: {
        responsive: true, maintainAspectRatio: false, cutout: "62%",
        plugins: { legend: { position: "bottom", labels: { boxWidth: 12, padding: 14 } } },
      },
    });

    // Bar — frequency
    charts.bar = new Chart(document.getElementById("barChart"), {
      type: "bar",
      data: {
        labels,
        datasets: [{ label: "Detections", data: counts, backgroundColor: c.palette, borderRadius: 8 }],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: { beginAtZero: true, grid: { color: c.grid }, ticks: { precision: 0 } },
          x: { grid: { display: false } },
        },
      },
    });

    // Line — weekly trend
    charts.weekly = new Chart(document.getElementById("weeklyChart"), {
      type: "line",
      data: {
        labels: data.weekly.labels,
        datasets: [{
          label: "Detections",
          data: data.weekly.counts,
          borderColor: "#6366f1",
          backgroundColor: "rgba(99,102,241,0.15)",
          fill: true, tension: 0.4, pointRadius: 4, pointBackgroundColor: "#6366f1",
        }],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: { beginAtZero: true, grid: { color: c.grid }, ticks: { precision: 0 } },
          x: { grid: { display: false } },
        },
      },
    });

    // Bar — monthly
    charts.monthly = new Chart(document.getElementById("monthlyChart"), {
      type: "bar",
      data: {
        labels: data.monthly.labels,
        datasets: [{
          label: "Detections", data: data.monthly.counts,
          backgroundColor: "rgba(139,92,246,0.7)", borderRadius: 8,
        }],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: { beginAtZero: true, grid: { color: c.grid }, ticks: { precision: 0 } },
          x: { grid: { display: false } },
        },
      },
    });
  }

  document.addEventListener("DOMContentLoaded", render);
  document.addEventListener("themechange", render);
})();
