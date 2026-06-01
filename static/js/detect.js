/* detect.js — webcam live detection + image upload detection */
(function () {
  "use strict";

  const EMOJI = window.EmotionAI.emoji;

  /* ---------- shared rendering ---------- */
  function renderResults(container, faces) {
    if (!faces.length) {
      container.innerHTML =
        '<div class="result-placeholder"><i class="bi bi-emoji-frown"></i><p>No face detected.</p></div>';
      return;
    }
    container.innerHTML = faces
      .map((f, i) => {
        const scores = Object.entries(f.scores)
          .sort((a, b) => b[1] - a[1])
          .map(
            ([k, v]) => `
            <div class="score-row">
              <span class="score-label">${k}</span>
              <span class="score-track"><span class="score-fill" style="width:${v}%"></span></span>
              <span class="score-val">${v.toFixed(0)}%</span>
            </div>`
          )
          .join("");
        return `
        <div class="emotion-result">
          <div class="er-head">
            <div><span class="er-emoji">${f.emoji || EMOJI[f.emotion] || ""}</span>
              <span class="er-name">${f.emotion}</span>
              ${faces.length > 1 ? `<small class="text-muted"> · Face ${i + 1}</small>` : ""}
            </div>
            <span class="er-conf">${f.confidence.toFixed(1)}%</span>
          </div>
          ${scores}
          <div class="er-insight"><i class="bi bi-lightbulb"></i> ${f.insight || ""}</div>
        </div>`;
      })
      .join("");
  }

  /* ================= WEBCAM ================= */
  const video = document.getElementById("webcam");
  const overlay = document.getElementById("overlay");
  const placeholder = document.getElementById("videoPlaceholder");
  const startBtn = document.getElementById("startCam");
  const stopBtn = document.getElementById("stopCam");
  const captureBtn = document.getElementById("captureCam");
  const autoDetect = document.getElementById("autoDetect");
  const webcamResultList = document.getElementById("webcamResultList");
  const webcamPlaceholder = document.getElementById("webcamPlaceholder");

  let stream = null;
  let detectTimer = null;
  let lastFaces = [];
  let busy = false;

  function grabFrame() {
    const tmp = document.createElement("canvas");
    tmp.width = video.videoWidth;
    tmp.height = video.videoHeight;
    tmp.getContext("2d").drawImage(video, 0, 0, tmp.width, tmp.height);
    return tmp.toDataURL("image/jpeg", 0.8);
  }

  function drawBoxes(faces) {
    const ctx = overlay.getContext("2d");
    overlay.width = video.videoWidth;
    overlay.height = video.videoHeight;
    ctx.clearRect(0, 0, overlay.width, overlay.height);
    ctx.lineWidth = 3;
    ctx.strokeStyle = "#6366f1";
    ctx.fillStyle = "#6366f1";
    ctx.font = "bold 22px Inter, sans-serif";
    faces.forEach((f) => {
      const [x, y, w, h] = f.box;
      ctx.strokeRect(x, y, w, h);
      const label = `${f.emotion} ${f.confidence.toFixed(0)}%`;
      ctx.fillRect(x, Math.max(0, y - 28), ctx.measureText(label).width + 14, 26);
      ctx.fillStyle = "#fff";
      ctx.fillText(label, x + 7, Math.max(18, y - 8));
      ctx.fillStyle = "#6366f1";
    });
  }

  async function detectFrame(save) {
    if (busy || !stream) return;
    busy = true;
    try {
      const res = await fetch(window.URLS.webcam, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRFToken": window.CSRF_TOKEN },
        body: JSON.stringify({ image: grabFrame(), save: !!save }),
      });
      const data = await res.json();
      if (data.success) {
        lastFaces = data.faces;
        drawBoxes(data.faces);
        webcamPlaceholder.style.display = data.faces.length ? "none" : "";
        renderResults(webcamResultList, data.faces);
        if (save && data.record_id) flashToast("Detection saved to history.");
      } else if (data.error) {
        webcamResultList.innerHTML = `<div class="alert alert-warning">${data.error}</div>`;
      }
    } catch (e) {
      console.error(e);
    } finally {
      busy = false;
    }
  }

  async function startCamera() {
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user" } });
      video.srcObject = stream;
      placeholder.style.display = "none";
      startBtn.classList.add("d-none");
      stopBtn.classList.remove("d-none");
      captureBtn.classList.remove("d-none");
      await video.play();
      detectTimer = setInterval(() => {
        if (autoDetect.checked) detectFrame(false);
      }, 1200);
    } catch (e) {
      alert("Could not access camera: " + e.message);
    }
  }

  function stopCamera() {
    if (detectTimer) clearInterval(detectTimer);
    detectTimer = null;
    if (stream) stream.getTracks().forEach((t) => t.stop());
    stream = null;
    video.srcObject = null;
    placeholder.style.display = "";
    startBtn.classList.remove("d-none");
    stopBtn.classList.add("d-none");
    captureBtn.classList.add("d-none");
    const ctx = overlay.getContext("2d");
    ctx && ctx.clearRect(0, 0, overlay.width, overlay.height);
  }

  if (startBtn) startBtn.addEventListener("click", startCamera);
  if (stopBtn) stopBtn.addEventListener("click", stopCamera);
  if (captureBtn) captureBtn.addEventListener("click", () => detectFrame(true));
  window.addEventListener("beforeunload", stopCamera);

  /* ================= UPLOAD ================= */
  const dropzone = document.getElementById("dropzone");
  const imageInput = document.getElementById("imageInput");
  const previewWrap = document.getElementById("previewWrap");
  const previewImg = document.getElementById("previewImg");
  const uploadBtn = document.getElementById("uploadBtn");
  const uploadForm = document.getElementById("uploadForm");
  const uploadResultList = document.getElementById("uploadResultList");
  const uploadPlaceholder = document.getElementById("uploadPlaceholder");

  function showPreview(file) {
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (e) => {
      previewImg.src = e.target.result;
      previewWrap.classList.remove("d-none");
      uploadBtn.disabled = false;
    };
    reader.readAsDataURL(file);
  }

  if (imageInput) {
    imageInput.addEventListener("change", () => showPreview(imageInput.files[0]));
  }
  if (dropzone) {
    ["dragover", "dragenter"].forEach((ev) =>
      dropzone.addEventListener(ev, (e) => {
        e.preventDefault();
        dropzone.classList.add("dragover");
      })
    );
    ["dragleave", "drop"].forEach((ev) =>
      dropzone.addEventListener(ev, (e) => {
        e.preventDefault();
        dropzone.classList.remove("dragover");
      })
    );
    dropzone.addEventListener("drop", (e) => {
      const file = e.dataTransfer.files[0];
      if (file) {
        imageInput.files = e.dataTransfer.files;
        showPreview(file);
      }
    });
  }

  if (uploadForm) {
    uploadForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!imageInput.files.length) return;
      uploadBtn.disabled = true;
      uploadBtn.innerHTML = '<i class="bi bi-arrow-repeat spin"></i> Detecting…';

      const fd = new FormData();
      fd.append("image", imageInput.files[0]);
      try {
        const res = await fetch(window.URLS.upload, {
          method: "POST",
          headers: { "X-CSRFToken": window.CSRF_TOKEN },
          body: fd,
        });
        const data = await res.json();
        uploadPlaceholder.style.display = "none";
        if (data.success) {
          renderResults(uploadResultList, data.faces);
        } else {
          uploadResultList.innerHTML = `<div class="alert alert-warning">${data.error || "Detection failed."}</div>`;
        }
      } catch (err) {
        uploadResultList.innerHTML = `<div class="alert alert-danger">Network error.</div>`;
      } finally {
        uploadBtn.disabled = false;
        uploadBtn.innerHTML = '<i class="bi bi-search"></i> Detect Emotion';
      }
    });
  }

  /* ---------- tiny toast ---------- */
  function flashToast(msg) {
    const t = document.createElement("div");
    t.className = "alert alert-success shadow-sm";
    t.style.cssText = "position:fixed;bottom:1.5rem;right:1.5rem;z-index:3000;";
    t.innerHTML = `<i class="bi bi-check-circle-fill"></i> ${msg}`;
    document.body.appendChild(t);
    setTimeout(() => t.remove(), 2500);
  }
})();
