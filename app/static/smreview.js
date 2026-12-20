/* SmClips v4.11 · revisión de clips a pantalla completa (deslizar), modo maratón, aprende de ti,
   mejor clip de la semana, qué te funciona, recordatorios, compartir y intro con tus clips. */
(function () {
  "use strict";
  const $ = s => document.querySelector(s);
  const LS = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) {} return null; };
  const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const note = (t, x, cb) => { try { window.smDetected && window.smDetected(t, x, cb); } catch (e) {} };
  const J = async (u, o) => { const r = await fetch(u, o); if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || "Error"); return r.json(); };
  const post = (u, b) => J(u, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(b || {}) });
  const fmt = s => { s = Math.max(0, Math.round(s)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); };
  const SVG = { x: '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>', ok: '<svg viewBox="0 0 24 24"><path d="M4 12l5 5L20 6"/></svg>', undo: '<svg viewBox="0 0 24 24"><path d="M9 14L4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3"/></svg>', img: '<svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="9" cy="10" r="2"/><path d="M21 16l-5-5-8 8"/></svg>', vol: '<svg viewBox="0 0 24 24"><path d="M4 9v6h4l5 4V5L8 9zM16 9a4 4 0 0 1 0 6"/></svg>', mute: '<svg viewBox="0 0 24 24"><path d="M4 9v6h4l5 4V5L8 9zM17 9l4 6M21 9l-4 6"/></svg>', share: '<svg viewBox="0 0 24 24"><path d="M12 3v12M7 8l5-5 5 5M5 14v5a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-5"/></svg>' };

  /* ---------- pantalla de revisión ---------- */
  let Q = [], idx = 0, hist = [], stats = { ok: 0, no: 0, noSec: 0 }, t0 = 0, tmr = null, root = null, muted = false, busy = false;

  function build() {
    if (root) return root;
    root = document.createElement("div"); root.id = "fxrv";
    root.innerHTML = `<div class="rvt"><button class="rvb" data-a="close" aria-label="Cerrar">${SVG.x}</button>
      <div class="rvc"><b id="rvn">0 / 0</b><span id="rvm">Maratón</span></div><button class="rvb wide" data-a="disc">Descartados</button></div>
      <div class="rvstage"><div class="rvcard" id="rvcard"><video id="rvv" playsinline preload="auto"></video>
        <i class="rvst ok">SE QUEDA</i><i class="rvst no">DESCARTAR</i>
        <div class="rvinfo"><div class="rvtags"><span id="rvs"></span><span id="rvsc"></span><span id="rvaf"></span></div><h3 id="rvh"></h3><p id="rvw"></p></div></div></div>
      <div class="rvp" id="rvp"><i id="rvpf"></i></div><div class="rvtm"><span id="rvct">0:00</span><span id="rvdur">0:00</span></div>
      <div class="rvbtns"><button class="rvr no" data-a="no" aria-label="Descartar">${SVG.x}<small>Descartar</small></button>
        <button class="rvr sm" data-a="undo" aria-label="Deshacer">${SVG.undo}<small>Deshacer</small></button>
        <button class="rvr sm" data-a="cover" aria-label="Portada">${SVG.img}<small>Portada</small></button>
        <button class="rvr sm" data-a="mute" id="rvmu" aria-label="Sonido">${SVG.vol}<small>Sonido</small></button>
        <button class="rvr ok" data-a="ok" aria-label="Aprobar">${SVG.ok}<small>Se queda</small></button></div>
      <div class="rvcov" id="rvcov" hidden><span>Elige la portada</span><input type="range" id="rvr" min="0" max="1" step="0.1" value="0"><button class="btn" data-a="coverok">Usar este cuadro</button></div>
      <div class="rvpanel" id="rvpan" hidden></div>`;
    document.body.appendChild(root);
    root.addEventListener("click", onBtn);
    const v = $("#rvv");
    v.addEventListener("loadedmetadata", () => { const it = Q[idx]; if (it) { try { v.currentTime = it.start; } catch (e) {} v.play().catch(() => {}); } });
    v.addEventListener("timeupdate", () => { const it = Q[idx]; if (!it) return; if (v.currentTime >= it.end - 0.05) { v.currentTime = it.start; v.play().catch(() => {}); } prog(); });
    $("#rvp").addEventListener("click", e => { const it = Q[idx]; if (!it) return; const r = e.currentTarget.getBoundingClientRect(); v.currentTime = it.start + (it.end - it.start) * ((e.clientX - r.left) / r.width); });
    $("#rvr").addEventListener("input", e => { v.pause(); v.currentTime = +e.target.value; });
    gestures();
    return root;
  }
  function prog() {
    const it = Q[idx], v = $("#rvv"); if (!it || !v) return;
    const f = Math.min(1, Math.max(0, (v.currentTime - it.start) / Math.max(1, it.end - it.start)));
    $("#rvpf").style.transform = `scaleX(${f})`; $("#rvct").textContent = fmt(v.currentTime - it.start);
  }
  function show() {
    const it = Q[idx], card = $("#rvcard"), v = $("#rvv");
    if (!it) return finish();
    $("#rvn").textContent = (idx + 1) + " / " + Q.length;
    $("#rvh").textContent = it.title || "Clip sin título";
    $("#rvs").textContent = it.name || it.streamer || "";
    $("#rvsc").textContent = "Nota " + it.score; $("#rvsc").className = it.score >= 80 ? "hot" : "";
    $("#rvaf").textContent = it.tag || ""; $("#rvaf").style.display = it.tag ? "" : "none";
    $("#rvw").textContent = it.why ? "Por qué: " + it.why : "";
    $("#rvdur").textContent = fmt(it.end - it.start);
    const r = $("#rvr"); r.min = it.start; r.max = it.end; r.value = it.start;
    card.style.transition = "none"; card.style.transform = ""; card.style.opacity = "0"; void card.offsetWidth;
    card.style.transition = "opacity .25s, transform .25s"; card.style.opacity = "1";
    $("#rvcov").hidden = true;
    const src = "/vod/" + it.job;
    v.muted = muted;
    if (v.dataset.jid === it.job && v.readyState >= 1) { v.currentTime = it.start; v.play().catch(() => {}); }
    else { v.dataset.jid = it.job; v.src = src; v.load(); }
    busy = false;
  }
  function tick() { const s = Math.round((Date.now() - t0) / 1000); const m = $("#rvm"); if (m) m.textContent = "Maratón · " + fmt(s) + " · " + (stats.ok + stats.no) + " revisados"; }
  async function open() {
    build(); root.classList.add("on"); document.documentElement.classList.add("rv-lock");
    $("#rvpan").hidden = true;
    try {
      const d = await J("/api/review_queue"); Q = d.items || [];
    } catch (e) { Q = []; note("No pude cargar los clips", String(e.message || e)); }
    idx = 0; hist = []; stats = { ok: 0, no: 0, noSec: 0 }; t0 = Date.now(); clearInterval(tmr); tmr = setInterval(tick, 1000); tick();
    Q.length ? show() : finish();
  }
  function close() {
    clearInterval(tmr); const v = $("#rvv"); if (v) { v.pause(); v.removeAttribute("src"); v.dataset.jid = ""; v.load(); }
    if (root) root.classList.remove("on"); document.documentElement.classList.remove("rv-lock"); refreshHome(true);
  }
  function finish() {
    const v = $("#rvv"); if (v) v.pause(); clearInterval(tmr);
    const p = $("#rvpan"); p.hidden = false;
    const min = Math.round(stats.noSec / 60);
    if (!Q.length) { p.innerHTML = `<h2>Nada por revisar</h2><p>Cuando analices un stream, sus clips aparecen aquí para que los apruebes o los botes.</p><button class="btn" data-a="close">Cerrar</button>`; return; }
    p.innerHTML = `<h2>¡Listo!</h2><p><b>${stats.ok}</b> se quedan · <b>${stats.no}</b> descartados${min ? ` · te ahorraste ~${min} min de video sin renderizar` : ""}.</p>
      ${stats.ok ? `<button class="btn" data-a="render">Renderizar aprobados (${stats.ok})</button>` : ""}
      <button class="btn sec" data-a="disc">Ver descartados</button><button class="btn sec" data-a="close">Cerrar</button>`;
    if (stats.ok && window.smConfetti) window.smConfetti();
  }
  async function decide(act) {
    if (busy) return; const it = Q[idx]; if (!it) return; busy = true;
    const card = $("#rvcard"), dir = act === "approve" ? 1 : -1;
    card.style.transition = "transform .28s ease-in, opacity .28s"; card.style.transform = `translate3d(${dir * 130}vw,0,0) rotate(${dir * 18}deg)`; card.style.opacity = "0";
    try { navigator.vibrate && navigator.vibrate(act === "approve" ? 25 : 12); } catch (e) {}
    const prev = it.state || "detected";
    post("/api/swipe", { job: it.job, i: it.i, action: act }).catch(() => note("No se guardó ese clip", "Revisa la conexión con la app"));
    hist.push({ it, act, prev }); if (act === "approve") stats.ok++; else { stats.no++; stats.noSec += (it.end - it.start); }
    idx++; setTimeout(show, 260);
  }
  async function undo() {
    if (busy || !hist.length) return; const h = hist.pop(); busy = true;
    post("/api/swipe", { job: h.it.job, i: h.it.i, action: "undo", was: h.act, prev: h.prev }).catch(() => {});
    if (h.act === "approve") stats.ok--; else { stats.no--; stats.noSec -= (h.it.end - h.it.start); }
    idx = Math.max(0, idx - 1); $("#rvpan").hidden = true; show();
  }
  async function discarded() {
    const p = $("#rvpan"); p.hidden = false; p.innerHTML = "<p>Cargando…</p>";
    try {
      const d = await J("/api/review_queue?discarded=1"), L = d.items || [];
      p.innerHTML = `<h2>Descartados (${L.length})</h2><div class="rvlist">${L.map(x => `<div class="rvrow" data-j="${x.job}" data-i="${x.i}">${x.thumb ? `<img src="${x.thumb}" alt="">` : "<span></span>"}<div><b>${esc(x.title || "Clip")}</b><small>${esc(x.name || x.streamer)} · ${fmt(x.end - x.start)}</small></div><button class="btn sec" data-a="restore">Recuperar</button></div>`).join("") || "<p>No hay descartados.</p>"}</div><button class="btn sec" data-a="back">Volver</button>`;
    } catch (e) { p.innerHTML = "<p>No pude cargar la lista.</p><button class='btn sec' data-a='back'>Volver</button>"; }
  }
  async function render() {
    try { const r = await post("/api/render_approved"); note(r.started + " clips en cola", "Se renderizan solo los que aprobaste"); } catch (e) { note("No pude mandarlos a renderizar", String(e.message || e)); }
    close();
  }
  async function onBtn(e) {
    const b = e.target.closest("[data-a]"); if (!b) return; const a = b.dataset.a;
    if (a === "close") close(); else if (a === "ok") decide("approve"); else if (a === "no") decide("discard");
    else if (a === "undo") undo(); else if (a === "disc") discarded(); else if (a === "render") render();
    else if (a === "back") { if (Q[idx]) { $("#rvpan").hidden = true; $("#rvv").play().catch(() => {}); } else finish(); }
    else if (a === "mute") { muted = !muted; $("#rvv").muted = muted; b.querySelector("svg").outerHTML = muted ? SVG.mute : SVG.vol; }
    else if (a === "cover") { const c = $("#rvcov"); c.hidden = !c.hidden; if (!c.hidden) $("#rvv").pause(); }
    else if (a === "coverok") {
      const it = Q[idx]; if (!it) return;
      try { const r = await post(`/api/cover/${it.job}/${it.i}`, { t: $("#rvv").currentTime }); it.thumb = r.thumb; note("Portada lista", "Se guardó el cuadro que elegiste"); $("#rvcov").hidden = true; $("#rvv").play().catch(() => {}); }
      catch (x) { note("No pude guardar la portada", String(x.message || x)); }
    } else if (a === "restore") {
      const row = b.closest(".rvrow"); try { await post("/api/swipe", { job: row.dataset.j, i: +row.dataset.i, action: "restore" }); row.remove(); } catch (x) {}
    }
  }
  function gestures() {
    const card = $("#rvcard"), ok = card.querySelector(".ok"), no = card.querySelector(".no"); let sx = 0, dx = 0, drag = false, moved = false;
    card.addEventListener("pointerdown", e => { if (busy) return; drag = true; moved = false; sx = e.clientX; dx = 0; card.style.transition = "none"; try { card.setPointerCapture(e.pointerId); } catch (x) {} });
    card.addEventListener("pointermove", e => {
      if (!drag) return; dx = e.clientX - sx; if (Math.abs(dx) > 8) moved = true;
      card.style.transform = `translate3d(${dx}px,0,0) rotate(${dx / 20}deg)`; ok.style.opacity = Math.min(1, Math.max(0, dx / 110)); no.style.opacity = Math.min(1, Math.max(0, -dx / 110));
    });
    const end = () => {
      if (!drag) return; drag = false; ok.style.opacity = no.style.opacity = 0;
      if (dx > 110) decide("approve"); else if (dx < -110) decide("discard");
      else { card.style.transition = "transform .25s"; card.style.transform = ""; if (!moved) { const v = $("#rvv"); if (v.paused) v.play().catch(() => {}); else v.pause(); } }
      dx = 0;
    };
    card.addEventListener("pointerup", end); card.addEventListener("pointercancel", end);
  }

  /* ---------- tarjetas del inicio: revisar, mejor clip, qué te funciona, recordatorios ---------- */
  let INS = null, QN = 0, lastF = 0;
  async function refreshHome(force) {
    const now = Date.now(); if (!force && now - lastF < 45000) return; lastF = now;
    try { const [q, i] = await Promise.all([J("/api/review_queue?count=1"), J("/api/insights")]); QN = q.pending || 0; INS = i; try { LS("sm_vtops", JSON.stringify(i.thumbs || [])); } catch (e) {} } catch (e) { return; }
    paint(); remind();
  }
  function paint() {
    const hb = $("#home45"); if (!hb) return;
    let d = $("#fxhome"); if (!d) { d = document.createElement("div"); d.id = "fxhome"; hb.insertBefore(d, hb.firstChild); }
    const i = INS || {}, bc = i.best, L = i.learn || {};
    let h = "";
    if (QN) h += `<div class="card fxc1"><div><b>${QN} clips por revisar</b><small>Míralos completos y desliza: derecha se queda, izquierda se descarta.</small></div><button class="btn" data-fx="rev">Revisar clips</button></div>`;
    if (bc) h += `<div class="card fxc1 fxbest" data-job="${bc.job}">${bc.thumb ? `<img src="${bc.thumb}" alt="">` : ""}<div><small>Mejor clip de la semana</small><b>${esc(bc.title || "Clip")}</b><small>Nota ${bc.score} · ${esc(bc.name || bc.streamer)} · ${i.week_n || 0} clips esta semana${i.top_streamer ? " · más activo: " + esc(i.top_streamer) : ""}</small></div></div>`;
    const rows = [];
    if ((L.n || 0) >= 10 && L.cat && L.cat.length) rows.push("Te quedas más con: " + L.cat.slice(0, 3).map(x => `${esc(x.k)} ${x.pct}%`).join(" · "));
    if (i.views && i.views.length) rows.push("Más vistas: " + i.views.slice(0, 3).map(x => `${esc(x.k)} ${x.avg} (${x.n})`).join(" · "));
    if (i.best_hour) rows.push(`Mejor hora para publicar: ${i.best_hour.h}:00 (promedio ${i.best_hour.avg} vistas)`);
    if (rows.length) h += `<div class="card fxc2"><small>Qué te funciona</small>${rows.map(r => `<p>${r}</p>`).join("")}</div>`;
    else if ((L.n || 0) < 10) h += `<div class="card fxc2"><small>Qué te funciona</small><p>Revisa unos 10 clips deslizando y aquí aparece qué tipo de clip te gusta. Anota las vistas en «Publicado» para ver la mejor hora.</p></div>`;
    if (i.remind && i.remind.length) h += `<div class="card fxc2"><small>Recordatorios</small>${i.remind.slice(0, 4).map(r => `<button class="fxrem" data-slug="${esc(r.slug)}">Hace ${r.days} días no sacas clips de <b>${esc(r.name)}</b> · Abrir</button>`).join("")}</div>`;
    if (d._h !== h) { d._h = h; d.innerHTML = h; }
  }
  function remind() {
    const i = INS; if (!i || !i.remind || !i.remind.length) return;
    const day = new Date().toISOString().slice(0, 10); if (LS("sm_rem_day") === day) return; LS("sm_rem_day", day);
    const r = i.remind[0]; setTimeout(() => note("Hace " + r.days + " días no sacas clips de " + r.name, "Toca para abrir sus clips de hoy", () => window.smOpenToday && window.smOpenToday([r.slug])), 4500);
  }
  document.addEventListener("click", e => {
    const f = e.target.closest && e.target.closest("[data-fx=rev]"); if (f) { open(); return; }
    const r = e.target.closest && e.target.closest(".fxrem"); if (r) { window.smOpenToday && window.smOpenToday([r.dataset.slug]); return; }
    const b = e.target.closest && e.target.closest(".fxbest"); if (b && b.dataset.job) location.hash = "#job=" + b.dataset.job;
  });
  { const hb = $("#home45"); if (hb) new MutationObserver(() => { if (!$("#fxhome")) paint(); else if (INS) paint(); }).observe(hb, { childList: true }); }
  refreshHome(true); setInterval(() => refreshHome(false), 60000);
  window.smReview = open;

  /* ---------- compartir clips ya renderizados ---------- */
  async function share(url, title) {
    try {
      const r = await fetch(url), b = await r.blob(), nm = (title || "clip").replace(/[^\w\- ]/g, "").trim().slice(0, 40) || "clip";
      const f = new File([b], nm + ".mp4", { type: "video/mp4" });
      if (navigator.canShare && navigator.canShare({ files: [f] })) { await navigator.share({ files: [f], title: title || "Clip", text: title || "" }); return; }
    } catch (e) { if (e && e.name === "AbortError") return; }
    const a = document.createElement("a"); a.href = url; a.download = "clip.mp4"; document.body.appendChild(a); a.click(); a.remove();
    note("Tu navegador no deja compartir directo", "Se descargó el clip para que lo envíes");
  }
  setInterval(() => document.querySelectorAll('video[src*="/clipfile/"]:not([data-fxs])').forEach(v => {
    v.dataset.fxs = 1; const b = document.createElement("button"); b.className = "btn sec fxshare"; b.innerHTML = SVG.share + "Compartir";
    b.onclick = () => share(v.getAttribute("src"), (v.closest(".cc") && v.closest(".cc").querySelector("h3,.ct,b") || {}).textContent);
    v.insertAdjacentElement("afterend", b);
  }), 2000);

  /* ---------- intro con tus clips ---------- */
  try {
    const I = document.getElementById("fxvs"), t = JSON.parse(LS("sm_vtops") || "[]");
    if (I && t.length) { const d = document.createElement("div"); d.className = "vtp"; d.innerHTML = t.slice(0, 5).map(u => `<img src="${esc(u)}" alt="">`).join(""); I.insertBefore(d, I.firstChild); }
  } catch (e) {}
})();
