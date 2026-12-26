(() => {
  const $ = (s, r=document) => r.querySelector(s);
  const langSel = $("#langSelect");
  if (langSel) langSel.addEventListener("change", () => location.href = "/set-lang/" + langSel.value);
  const modeBtn = $("#modeToggle");
  if (modeBtn) modeBtn.addEventListener("click", () =>
    location.href = "/set-mode/" + (window.MV.mode === "general" ? "advanced" : "general"));
  document.querySelectorAll("[data-copy]").forEach(btn => btn.addEventListener("click", async () => {
    const el = document.getElementById(btn.dataset.copy);
    try { await navigator.clipboard.writeText(el.value); btn.textContent = window.MV.strings.copied; }
    catch { el.select(); document.execCommand("copy"); }
  }));
  document.querySelectorAll("form[data-confirm]").forEach(f =>
    f.addEventListener("submit", e => { if (!confirm(window.MV.strings.confirmDelete)) e.preventDefault(); }));
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});

  // ---------- slideshow ----------
  const show = $("#slideshow");
  if (show) {
    let slides = [];
    try { slides = JSON.parse(show.dataset.slides || "[]"); } catch {}
    let i = 0, timer = null;
    const img = $("#slideImg"), cap = $("#slideCap");
    const render = () => { if (!slides.length) { cap.textContent = "—"; return; }
      img.src = slides[i].src; img.alt = slides[i].name;
      cap.textContent = slides[i].desc || slides[i].name; };
    const step = d => { i = (i + d + slides.length) % Math.max(slides.length, 1); render(); };
    $("#slideNext").onclick = () => step(1);
    $("#slidePrev").onclick = () => step(-1);
    $("#slideTv").onclick = () => document.body.classList.toggle("tv");
    $("#slidePlay").onclick = () => {
      if (timer) { clearInterval(timer); timer = null; }
      else timer = setInterval(() => step(1), 5000);
    };
    document.addEventListener("keydown", e => {
      if (e.key === "ArrowRight") step(1);
      if (e.key === "ArrowLeft") step(-1);
    });
    render();
  }

  // ---------- mobile batch upload queue (chunked, resumable) ----------
  const drop = $("#dropZone");
  if (!drop) return;
  const CHUNK = 2 * 1024 * 1024;
  let queue = [], paused = false, running = false, batchIds = [], startedAt = 0, sentBytes = 0;
  const list = $("#queueList"), status = $("#queueStatus"), totalBar = $("#totalBar");
  const fmt = n => n > 1048576 ? (n/1048576).toFixed(1) + " MB" : Math.round(n/1024) + " KB";
  function render() {
    list.innerHTML = "";
    queue.forEach((item, idx) => {
      const row = document.createElement("div"); row.className = "queue-item";
      const thumb = item.file.type.startsWith("image/")
        ? `<img alt="" src="${item.preview}">` : `<img alt="" src="/static/icons/video-placeholder.svg">`;
      row.innerHTML = `${thumb}<div class="grow"><div class="name"></div>
        <div>${fmt(item.file.size)} · <span class="st"></span></div>
        <div class="mini-progress"><div style="width:${item.progress||0}%"></div></div></div>
        <button type="button" class="btn small" aria-label="remove">✕</button>`;
      row.querySelector(".name").textContent = item.file.name;
      const labels={"zh-Hant":{waiting:"等候中",uploading:"上載中",done:"完成",duplicate:"重複略過",failed:"失敗",cancelled:"已取消"},
      "zh-Hans":{waiting:"等候中",uploading:"上传中",done:"完成",duplicate:"重复略过",failed:"失败",cancelled:"已取消"},
      en:{waiting:"Waiting",uploading:"Uploading",done:"Done",duplicate:"Duplicate skipped",failed:"Failed",cancelled:"Cancelled"}};
      row.querySelector(".st").textContent = ((labels[window.MV.lang]||labels.en)[item.state]||item.state) + (item.message ? " · " + item.message : "");
      row.querySelector("button").onclick = () => {
        if (item.state === "uploading") item.cancelled = true;
        queue.splice(idx, 1); render();
      };
      list.appendChild(row);
    });
    const total = queue.reduce((a, q) => a + q.file.size, 0);
    const done = queue.reduce((a, q) => a + q.file.size * (q.progress || 0) / 100, 0);
    totalBar.style.width = total ? (done / total * 100) + "%" : "0";
    if (running && startedAt) {
      const secs = (Date.now() - startedAt) / 1000;
      const speed = secs > 0 ? sentBytes / secs : 0;
      const eta = speed > 0 ? Math.ceil((total - done) / speed) : 0;
      status.textContent = `${queue.filter(q=>q.state==="done"||q.state==="duplicate").length}/${queue.length} · ${fmt(speed)}/s · ETA ~${eta}s`;
    }
  }
  function addFiles(files) {
    for (const file of files) {
      if (!file.size) continue;
      queue.push({file, state: "waiting", progress: 0, received: new Set(),
                  preview: file.type.startsWith("image/") ? URL.createObjectURL(file) : ""});
    }
    render();
  }
  ["fileInput", "cameraInput", "folderInput"].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.addEventListener("change", () => { addFiles(el.files); el.value = ""; });
  });
  ["dragenter", "dragover"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove("over"); }));
  drop.addEventListener("drop", e => addFiles(e.dataTransfer.files));
  window.addEventListener("offline", () => { paused = true; status.textContent = "Offline — paused, will resume"; });
  window.addEventListener("online", () => { if (paused && running) { paused = false; pump(); } });

  async function sha256(file) {
    if (!crypto.subtle || file.size > 64 * 1024 * 1024) return "";
    const buf = await file.arrayBuffer();
    const hash = await crypto.subtle.digest("SHA-256", buf);
    return [...new Uint8Array(hash)].map(b => b.toString(16).padStart(2, "0")).join("");
  }
  async function api(path, opts = {}) {
    const resp = await fetch(path, {...opts, headers: {"X-CSRF-Token": window.MV.csrf,
      "X-Requested-With": "fetch", ...(opts.headers || {})}});
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) throw new Error(data.error || resp.status);
    return data;
  }
  async function uploadOne(item) {
    item.state = "uploading"; render();
    if (!item.uploadId) {
      const init = await api("/api/uploads/init", {method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({filename: item.file.name, size: item.file.size, chunk_size: CHUNK,
          sha256: await sha256(item.file),
          album_id: $("#upAlbum").value || null, tags: $("#upTags").value,
          description: $("#upDesc").value})});
      if (init.duplicate) { item.state = "duplicate"; item.progress = 100; item.message = init.message; render(); return; }
      item.uploadId = init.upload_id; item.totalChunks = init.total_chunks;
      (init.received || []).forEach(n => item.received.add(n));
    } else {
      const st = await api(`/api/uploads/${item.uploadId}/status`);
      item.received = new Set(st.received);
    }
    for (let n = 0; n < item.totalChunks; n++) {
      if (item.received.has(n)) continue;
      while (paused && !item.cancelled) await new Promise(r => setTimeout(r, 400));
      if (item.cancelled) {
        await api(`/api/uploads/${item.uploadId}`, {method: "DELETE"}).catch(() => {});
        item.state = "cancelled"; render(); return;
      }
      const blob = item.file.slice(n * CHUNK, Math.min(item.file.size, (n + 1) * CHUNK));
      await api(`/api/uploads/${item.uploadId}/chunk/${n}`, {method: "POST", body: blob});
      item.received.add(n); sentBytes += blob.size;
      item.progress = Math.round(item.received.size / item.totalChunks * 100); render();
    }
    const done = await api(`/api/uploads/${item.uploadId}/complete`, {method: "POST"});
    item.state = done.status === "duplicate" ? "duplicate" : "done";
    item.progress = 100; item.message = done.message;
    if (done.asset_id && done.status === "imported") batchIds.push(done.asset_id);
    render();
  }
  async function pump() {
    if (running && !paused) { /* already pumping */ }
    running = true; startedAt = startedAt || Date.now();
    const parallel = parseInt(($("#upParallel") || {}).value || "2", 10);
    const workers = Array.from({length: parallel}, async () => {
      while (true) {
        const item = queue.find(q => q.state === "waiting" || q.state === "failed-retry");
        if (!item) return;
        try { await uploadOne(item); }
        catch (err) { item.state = "failed"; item.message = String(err.message || err); render(); }
      }
    });
    await Promise.all(workers);
    running = false;
    const ok = queue.filter(q => q.state === "done").length;
    const dup = queue.filter(q => q.state === "duplicate").length;
    const bad = queue.filter(q => q.state === "failed").length;
    status.textContent = `✓ ${ok} · duplicate ${dup} · failed ${bad}`;
    const undo = $("#undoBatch");
    if (batchIds.length) undo.hidden = false;
    render();
  }
  $("#startUpload").onclick = () => {
    if ($("#wifiOnly").checked && navigator.connection &&
        navigator.connection.type && navigator.connection.type !== "wifi" &&
        navigator.connection.type !== "ethernet") {
      status.textContent = "Wi-Fi only is on — waiting for Wi-Fi"; return;
    }
    paused = false; sentBytes = 0; startedAt = Date.now(); pump();
  };
  $("#pauseUpload").onclick = () => { paused = !paused; if (!paused) pump(); render(); };
  $("#retryUpload").onclick = () => {
    queue.forEach(q => { if (q.state === "failed") q.state = "waiting"; });
    paused = false; pump();
  };
  $("#undoBatch").onclick = async () => {
    await api("/api/batch/trash", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({ids: batchIds})});
    batchIds = []; $("#undoBatch").hidden = true; status.textContent = "↩";
  };
})();
