/* main.js — global behaviour: theme toggle, sidebar, flash auto-dismiss */
(function () {
  "use strict";

  // ---- Theme (persisted in localStorage) ----
  const html = document.documentElement;
  const saved = localStorage.getItem("emotionai-theme");
  if (saved) html.setAttribute("data-bs-theme", saved);

  function toggleTheme() {
    const current = html.getAttribute("data-bs-theme");
    const next = current === "dark" ? "light" : "dark";
    html.setAttribute("data-bs-theme", next);
    localStorage.setItem("emotionai-theme", next);
    // Notify charts so they can recolour.
    document.dispatchEvent(new CustomEvent("themechange", { detail: { theme: next } }));
  }

  document.querySelectorAll("#themeToggle, .theme-toggle").forEach((btn) => {
    btn.addEventListener("click", toggleTheme);
  });

  // ---- Sidebar toggle (mobile) ----
  const sidebar = document.getElementById("sidebar");
  const sidebarToggle = document.getElementById("sidebarToggle");
  if (sidebarToggle && sidebar) {
    sidebarToggle.addEventListener("click", () => sidebar.classList.toggle("open"));
    document.addEventListener("click", (e) => {
      if (
        window.innerWidth <= 768 &&
        sidebar.classList.contains("open") &&
        !sidebar.contains(e.target) &&
        !sidebarToggle.contains(e.target)
      ) {
        sidebar.classList.remove("open");
      }
    });
  }

  // ---- Auto-dismiss flash messages ----
  setTimeout(() => {
    document.querySelectorAll(".flash-stack .alert").forEach((el) => {
      el.classList.remove("show");
      setTimeout(() => el.remove(), 300);
    });
  }, 4500);
})();

/* Shared helper used by other page scripts. */
window.EmotionAI = {
  chartColors() {
    const dark = document.documentElement.getAttribute("data-bs-theme") === "dark";
    return {
      grid: dark ? "rgba(148,163,184,0.15)" : "rgba(15,23,42,0.08)",
      text: dark ? "#94a3b8" : "#64748b",
      palette: ["#ef4444", "#84cc16", "#a855f7", "#f59e0b", "#0ea5e9", "#ec4899", "#64748b"],
    };
  },
  emoji: {
    Angry: "😠", Disgust: "🤢", Fear: "😨", Happy: "😊",
    Sad: "😢", Surprise: "😲", Neutral: "😐",
  },
};
