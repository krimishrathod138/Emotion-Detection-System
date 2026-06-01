/* admin.js — admin analytics charts + user management actions */
(function () {
  "use strict";

  let charts = {};

  async function renderCharts() {
    const res = await fetch(window.ADMIN_ANALYTICS_URL);
    const data = await res.json();
    const c = window.EmotionAI.chartColors();
    Chart.defaults.color = c.text;
    Chart.defaults.font.family = "Inter, sans-serif";

    Object.values(charts).forEach((ch) => ch && ch.destroy());
    charts = {};

    const labels = Object.keys(data.distribution);
    const counts = Object.values(data.distribution);

    charts.dist = new Chart(document.getElementById("adminDistChart"), {
      type: "doughnut",
      data: { labels, datasets: [{ data: counts, backgroundColor: c.palette, borderWidth: 0 }] },
      options: {
        responsive: true, maintainAspectRatio: false, cutout: "62%",
        plugins: { legend: { position: "bottom", labels: { boxWidth: 12, padding: 14 } } },
      },
    });

    charts.perUser = new Chart(document.getElementById("perUserChart"), {
      type: "bar",
      data: {
        labels: data.per_user.labels,
        datasets: [{ label: "Detections", data: data.per_user.counts,
          backgroundColor: "rgba(99,102,241,0.75)", borderRadius: 8 }],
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

  // ---- User management ----
  // url_for(..., user_id=0) yields ".../users/0/delete"; swap the 0 placeholder.
  function buildUrl(template, id) {
    return template.replace("/0/", `/${id}/`);
  }

  document.querySelectorAll(".delete-user").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = btn.dataset.id;
      if (!confirm("Delete this user and all their data?")) return;
      const res = await fetch(buildUrl(window.ADMIN_URLS.deleteUser, id), {
        method: "POST",
        headers: { "X-CSRFToken": window.CSRF_TOKEN },
      });
      const data = await res.json();
      if (data.success) {
        const row = document.getElementById(`user-${id}`);
        row && row.remove();
      } else {
        alert(data.error || "Could not delete user.");
      }
    });
  });

  document.querySelectorAll(".toggle-role").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = btn.dataset.id;
      const res = await fetch(buildUrl(window.ADMIN_URLS.toggleRole, id), {
        method: "POST",
        headers: { "X-CSRFToken": window.CSRF_TOKEN },
      });
      const data = await res.json();
      if (data.success) {
        const badge = document.getElementById(`role-${id}`);
        if (badge) {
          badge.textContent = data.role;
          badge.classList.toggle("admin", data.role === "admin");
        }
      } else {
        alert(data.error || "Could not change role.");
      }
    });
  });

  document.addEventListener("DOMContentLoaded", renderCharts);
  document.addEventListener("themechange", renderCharts);
})();
