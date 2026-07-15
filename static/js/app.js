(function () {
  const form = document.getElementById("generate-form");
  const promptInput = document.getElementById("prompt-input");
  const charCount = document.getElementById("char-count");
  const typePicker = document.getElementById("type-picker");
  const generateBtn = document.getElementById("generate-btn");
  const tracker = document.getElementById("tracker");

  const previewEmpty = document.getElementById("preview-empty");
  const previewContent = document.getElementById("preview-content");
  const previewMedia = document.getElementById("preview-media");
  const previewPrompt = document.getElementById("preview-prompt");
  const previewProvider = document.getElementById("preview-provider");
  const previewDownload = document.getElementById("preview-download");
  const previewError = document.getElementById("preview-error");

  const historyGrid = document.getElementById("history-grid");
  const historyEmpty = document.getElementById("history-empty");
  const historyFilter = document.getElementById("history-filter");

  let selectedType = "image";
  let currentFilter = "all";

  // --- Media type picker ---
  typePicker.addEventListener("click", (e) => {
    const btn = e.target.closest(".type-pill");
    if (!btn) return;
    typePicker.querySelectorAll(".type-pill").forEach((el) => el.classList.remove("active"));
    btn.classList.add("active");
    selectedType = btn.dataset.type;
  });

  // --- Character counter ---
  promptInput.addEventListener("input", () => {
    charCount.textContent = `${promptInput.value.length} / 1000`;
  });

  // --- Tracker helpers ---
  function setTrackerStage(stage) {
    const order = ["prompt", "call", "generate", "ready"];
    const idx = order.indexOf(stage);
    tracker.querySelectorAll(".tracker-step").forEach((el) => {
      const stepIdx = order.indexOf(el.dataset.step);
      el.classList.remove("active", "done");
      if (stepIdx < idx) el.classList.add("done");
      else if (stepIdx === idx) el.classList.add("active");
    });
  }
  function resetTracker() {
    tracker.querySelectorAll(".tracker-step").forEach((el) => el.classList.remove("active", "done"));
  }

  function buildMediaElement(item, small) {
    const url = item.url;
    if (!url) return document.createTextNode("");
    if (item.media_type === "image") {
      const img = document.createElement("img");
      img.src = url;
      img.alt = item.prompt;
      return img;
    }
    if (item.media_type === "video") {
      const vid = document.createElement("video");
      vid.src = url;
      vid.controls = true;
      vid.autoplay = false;
      vid.loop = true;
      if (small) vid.muted = true;
      return vid;
    }
    // audio
    const audio = document.createElement("audio");
    audio.src = url;
    audio.controls = true;
    return audio;
  }

  function renderPreview(item) {
    previewError.classList.add("d-none");
    if (item.status !== "completed") {
      previewError.textContent = item.error_message || "Generation failed. Please try again.";
      previewError.classList.remove("d-none");
      previewContent.classList.add("d-none");
      previewEmpty.classList.remove("d-none");
      return;
    }
    previewEmpty.classList.add("d-none");
    previewContent.classList.remove("d-none");
    previewMedia.innerHTML = "";
    previewMedia.appendChild(buildMediaElement(item, false));
    previewPrompt.textContent = `"${item.prompt}"`;
    previewProvider.textContent = item.provider || "mock";
    previewDownload.href = item.download_url || "#";
  }

  function renderHistoryCard(item) {
    const card = document.createElement("div");
    card.className = "history-card";
    card.dataset.type = item.media_type;

    const thumb = document.createElement("div");
    thumb.className = "thumb";
    if (item.status === "completed") {
      thumb.appendChild(buildMediaElement(item, true));
    } else {
      thumb.textContent = item.status === "pending" ? "Processing…" : "Failed";
    }
    card.appendChild(thumb);

    const p = document.createElement("p");
    p.className = "h-prompt";
    p.textContent = item.prompt;
    card.appendChild(p);

    const meta = document.createElement("div");
    meta.className = "h-meta";
    const tag = document.createElement("span");
    tag.className = `status-tag status-${item.status}`;
    tag.textContent = item.media_type;
    const date = document.createElement("span");
    date.textContent = item.created_at;
    meta.appendChild(tag);
    meta.appendChild(date);
    card.appendChild(meta);

    const actions = document.createElement("div");
    actions.className = "h-actions";
    if (item.status === "completed") {
      const dl = document.createElement("a");
      dl.href = item.download_url;
      dl.className = "icon-btn";
      dl.textContent = "Download";
      actions.appendChild(dl);
    }
    const del = document.createElement("button");
    del.className = "icon-btn";
    del.textContent = "Delete";
    del.addEventListener("click", () => deleteItem(item.id, card));
    actions.appendChild(del);
    card.appendChild(actions);

    return card;
  }

  function applyFilter() {
    historyGrid.querySelectorAll(".history-card").forEach((card) => {
      card.style.display =
        currentFilter === "all" || card.dataset.type === currentFilter ? "" : "none";
    });
  }

  historyFilter.addEventListener("click", (e) => {
    const btn = e.target.closest(".filter-pill");
    if (!btn) return;
    historyFilter.querySelectorAll(".filter-pill").forEach((el) => el.classList.remove("active"));
    btn.classList.add("active");
    currentFilter = btn.dataset.filter;
    applyFilter();
  });

  async function loadHistory() {
    try {
      const res = await fetch("/api/history");
      const data = await res.json();
      historyGrid.innerHTML = "";
      if (!data.items || data.items.length === 0) {
        historyEmpty.classList.remove("d-none");
        return;
      }
      historyEmpty.classList.add("d-none");
      data.items.forEach((item) => historyGrid.appendChild(renderHistoryCard(item)));
      applyFilter();
    } catch (err) {
      console.error("Failed to load history", err);
    }
  }

  async function deleteItem(id, cardEl) {
    if (!confirm("Delete this item? This cannot be undone.")) return;
    try {
      const res = await fetch(`/api/media/${id}`, { method: "DELETE" });
      if (res.ok) {
        cardEl.remove();
        if (!historyGrid.children.length) historyEmpty.classList.remove("d-none");
      }
    } catch (err) {
      console.error("Failed to delete item", err);
    }
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const prompt = promptInput.value.trim();
    if (!prompt) return;

    generateBtn.disabled = true;
    generateBtn.textContent = "Generating…";
    previewError.classList.add("d-none");
    setTrackerStage("prompt");

    try {
      await new Promise((r) => setTimeout(r, 300));
      setTrackerStage("call");

      const resPromise = fetch("/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt, media_type: selectedType }),
      });

      await new Promise((r) => setTimeout(r, 400));
      setTrackerStage("generate");

      const res = await resPromise;
      const data = await res.json();

      setTrackerStage("ready");

      if (data.item) {
        renderPreview(data.item);
        await loadHistory();
      }
      if (!res.ok) {
        previewError.textContent = data.error || "Generation failed.";
        previewError.classList.remove("d-none");
      }
    } catch (err) {
      previewError.textContent = "Network error — please try again.";
      previewError.classList.remove("d-none");
      console.error(err);
    } finally {
      generateBtn.disabled = false;
      generateBtn.textContent = "Generate";
      setTimeout(resetTracker, 1500);
    }
  });

  // Initial load
  loadHistory();
})();
