/* MemoryVault recap preview: five layouts animated on canvas.
   Original implementation inspired by Kenny's RecapFilm HK concepts. */
(function () {
  "use strict";
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ---- job progress polling ----
  if (window.MV_JOB) {
    var bar = document.getElementById("jobBar"), st = document.getElementById("jobStatus");
    var timer = setInterval(function () {
      fetch("/api/recap/jobs/" + window.MV_JOB).then(function (r) { return r.json(); }).then(function (j) {
        if (bar) bar.style.width = j.progress + "%";
        if (st) st.textContent = j.status + " " + j.progress + "%" + (j.message ? " · " + j.message : "");
        if (["done", "failed", "cancelled"].indexOf(j.status) >= 0) {
          clearInterval(timer); setTimeout(function () { location.reload(); }, 600);
        }
      }).catch(function () {});
    }, 1200);
    return;
  }

  var data = window.MV_RECAP || { photos: [], occasions: {} };
  var canvas = document.getElementById("recapCanvas");
  if (!canvas) return;
  var ctx = canvas.getContext("2d");
  var imgs = data.photos.map(function (p) {
    var im = new Image(); im.src = p.src; return im;
  });
  var frame = 0, playing = !reduced, last = 0;

  function el(id) { return document.getElementById(id); }
  function layout() { return (el("layoutSel") || {}).value || "calendar"; }
  function tone() { return (el("toneInput") || {}).value || "#0f5132"; }
  function title() { return (el("titleInput") || {}).value || "回顧影集"; }

  function setRatio() {
    var r = (el("ratioSel") || {}).value || "9:16";
    if (r === "1:1") { canvas.width = 720; canvas.height = 720; }
    else if (r === "16:9") { canvas.width = 960; canvas.height = 540; }
    else { canvas.width = 540; canvas.height = 960; }
    draw(performance.now());
  }

  function cover(im, x, y, w, h) {
    if (!im.complete || !im.naturalWidth) { ctx.fillStyle = "#ddd"; ctx.fillRect(x, y, w, h); return; }
    var s = Math.max(w / im.naturalWidth, h / im.naturalHeight);
    var dw = im.naturalWidth * s, dh = im.naturalHeight * s;
    ctx.save(); ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip();
    ctx.drawImage(im, x + (w - dw) / 2, y + (h - dh) / 2, dw, dh); ctx.restore();
  }
  function containBlur(im, x, y, w, h) {
    cover(im, x, y, w, h);
    ctx.fillStyle = "rgba(0,0,0,.25)"; ctx.fillRect(x, y, w, h);
    if (!im.complete || !im.naturalWidth) return;
    var s = Math.min(w / im.naturalWidth, h / im.naturalHeight);
    var dw = im.naturalWidth * s, dh = im.naturalHeight * s;
    ctx.drawImage(im, x + (w - dw) / 2, y + (h - dh) / 2, dw, dh);
  }
  function text(str, x, y, size, color, bold, align) {
    ctx.font = (bold ? "800 " : "600 ") + size + "px -apple-system,'PingFang HK','Noto Sans TC',sans-serif";
    ctx.fillStyle = color; ctx.textAlign = align || "center"; ctx.fillText(str, x, y);
  }

  function draw(now) {
    var W = canvas.width, H = canvas.height, n = imgs.length;
    ctx.fillStyle = "#fffaf2"; ctx.fillRect(0, 0, W, H);
    if (!n) { text("🖼️", W / 2, H / 2, 80, tone()); return; }
    var idx = Math.floor(frame) % n, p = data.photos[idx], lay = layout();
    var head = Math.max(56, H / 12);
    if (lay === "calendar" || lay === "mosaic" || lay === "diary") {
      var per = lay === "calendar" ? 12 : lay === "mosaic" ? 9 : 4;
      var page = Math.floor(idx / per), start = page * per;
      var chunk = imgs.slice(start, start + per);
      var cols = lay === "diary" && W < H ? 2 : 3;
      var rows = Math.ceil(chunk.length / cols), pad = 10;
      ctx.fillStyle = tone(); ctx.fillRect(0, 0, W, head);
      text(lay === "calendar" && data.photos[start] ? data.photos[start].date.slice(0, 7) : title(),
           W / 2, head / 2 + 12, Math.max(26, W / 18), "#fff", true);
      var cw = (W - pad * (cols + 1)) / cols, ch = (H - head - pad * (rows + 1)) / rows;
      chunk.forEach(function (im, i) {
        var x = pad + (i % cols) * (cw + pad), y = head + pad + Math.floor(i / cols) * (ch + pad);
        var reveal = reduced ? 1 : Math.min(1, Math.max(0.15, (frame - start - i) + 1));
        ctx.save(); ctx.globalAlpha = reveal; cover(im, x, y, cw, ch); ctx.restore();
        var meta = data.photos[start + i];
        var label = lay === "calendar" ? meta.date.slice(8) : lay === "diary" ? (meta.date + " " + meta.desc) : "";
        if (label) {
          ctx.fillStyle = "rgba(0,0,0,.65)"; ctx.fillRect(x, y + ch - 34, cw, 34);
          text(label.slice(0, 22), x + 8, y + ch - 10, 20, "#fff", false, "left");
        }
      });
      if (lay === "mosaic") {
        ctx.fillStyle = "rgba(0,0,0,.45)"; ctx.fillRect(W * 0.12, H / 2 - 52, W * 0.76, 104);
        text(title().slice(0, 8), W / 2, H / 2 + 24, Math.max(44, W / 9), "#fff", true);
      }
    } else if (lay === "floating") {
      ctx.fillStyle = tone() + "33"; ctx.fillRect(0, 0, W, H);
      text((p.date || "").slice(0, 4) || title().slice(0, 4), W / 2, H / 8, Math.max(64, W / 6), tone(), true);
      var cw2 = W * 0.78, ch2 = H * 0.6, bob = reduced ? 0 : Math.sin(now / 700) * 8;
      ctx.save(); ctx.translate(W / 2, H / 2 + bob); ctx.rotate((idx % 2 ? 2.5 : -2.5) * Math.PI / 180);
      ctx.fillStyle = "#fff"; ctx.fillRect(-cw2 / 2, -ch2 / 2, cw2, ch2);
      containBlur(imgs[idx], -cw2 / 2 + 14, -ch2 / 2 + 14, cw2 - 28, ch2 - 84);
      text((p.date + " " + p.desc).slice(0, 26), 0, ch2 / 2 - 24, 24, "#444");
      ctx.restore();
    } else { /* flip */
      ctx.fillStyle = "#f3ead6"; ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = tone(); ctx.fillRect(0, 0, Math.max(22, W / 22), H);
      containBlur(imgs[idx], W / 22 + 24, 44, W - W / 22 - 48, H - 140);
      text((p.date + " " + p.desc).slice(0, 30), W / 22 + 28, H - 48, 24, "#463c28", false, "left");
      text((idx + 1) + "/" + n, W - 60, H - 48, 24, "#463c28");
    }
  }

  function tick(now) {
    if (playing && now - last > 1100) { frame += 1; last = now; }
    draw(now);
    if (!reduced) requestAnimationFrame(tick);
  }
  imgs.forEach(function (im) { im.onload = function () { draw(performance.now()); }; });
  ["layoutSel", "toneInput", "titleInput"].forEach(function (id) {
    var e = el(id); if (e) e.addEventListener("input", function () { draw(performance.now()); });
  });
  if (el("ratioSel")) el("ratioSel").addEventListener("change", setRatio);
  if (el("recapPlay")) el("recapPlay").addEventListener("click", function () {
    playing = !playing; if (playing && reduced) { frame += 1; draw(performance.now()); }
  });
  if (el("recapNext")) el("recapNext").addEventListener("click", function () {
    frame += 1; draw(performance.now());
  });

  // ---- occasion template fill + anniversary info ----
  var occSel = el("occasionSel");
  function fillOccasion() {
    var occ = data.occasions[occSel.value];
    if (!occ) return;
    if (el("layoutSel")) el("layoutSel").value = occ.layout;
    if (el("toneInput")) el("toneInput").value = occ.tone;
    var names = (el("namesInput") || {}).value.trim();
    if (el("titleInput") && !el("titleInput").dataset.touched)
      el("titleInput").value = names ? names + " · " + occ.title : occ.title;
    if (el("blessingInput") && !el("blessingInput").dataset.touched)
      el("blessingInput").value = occ.blessing;
    draw(performance.now());
  }
  if (occSel) occSel.addEventListener("change", fillOccasion);
  ["titleInput", "blessingInput"].forEach(function (id) {
    var e = el(id); if (e) e.addEventListener("input", function () { e.dataset.touched = "1"; });
  });
  function annivInfo() {
    var v = (el("annivDate") || {}).value, box = el("annivInfo");
    if (!v || !box) return;
    var start = new Date(v + "T00:00:00"), today = new Date(); today.setHours(0, 0, 0, 0);
    var days = Math.round((today - start) / 86400000);
    var years = today.getFullYear() - start.getFullYear();
    var thisYear = new Date(today.getFullYear(), start.getMonth(), Math.min(start.getDate(),
      new Date(today.getFullYear(), start.getMonth() + 1, 0).getDate()));
    if (today < thisYear) years -= 1;
    var s = data.strings;
    box.textContent = (years > 0 ? s.nthYear.replace("{n}", years) + " · " : "") +
      s.yearsTogether.replace("{days}", days) +
      (today.getTime() === thisYear.getTime() && years > 0 ? " · " + s.today : "");
  }
  if (el("annivDate")) el("annivDate").addEventListener("change", annivInfo);
  if (el("namesInput")) el("namesInput").addEventListener("input", fillOccasion);

  setRatio();
  if (!reduced) requestAnimationFrame(tick); else draw(performance.now());
})();
