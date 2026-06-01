/* history.js — delete a detection record via AJAX */
(function () {
  "use strict";

  document.querySelectorAll(".delete-detection").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = btn.dataset.id;
      if (!confirm("Delete this detection record?")) return;
      try {
        const res = await fetch(`/history/delete/${id}`, {
          method: "POST",
          headers: { "X-CSRFToken": window.CSRF_TOKEN },
        });
        const data = await res.json();
        if (data.success) {
          const row = document.getElementById(`row-${id}`);
          if (row) {
            row.style.transition = "opacity .3s";
            row.style.opacity = "0";
            setTimeout(() => row.remove(), 300);
          }
        }
      } catch (e) {
        alert("Could not delete record.");
      }
    });
  });
})();
