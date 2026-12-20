/* SmClips Móvil v6.1 · Maratón de revisión, Estilo y marca, Velocidad, Compartir, Ranking, Buscar por palabra, avisos.
   Usa los ayudantes de pc.js (window.SMK). Si algo falla aquí, el resto de la app sigue igual. */
(function () {
  "use strict";
  const K = window.SMK; if (!K) return;
  const { $, $$, esc, LS, ic, api, toast, S } = K;
  const R = (window.SMX_R = window.SMX_R || {});
  const post = (u, b) => api(u, { json: b || {} });
  const mmss = s => { s = Math.max(0, Math.round(+s || 0)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0") };
  const mins = s => { s = Math.round(+s || 0); return s < 90 ? s + " s" : s < 3600 ? Math.round(s / 60) + " min" : (s / 3600).toFixed(1) + " h" };
  const vib = ms => { try { if (window.SMAndroid && window.SMAndroid.vibrate) window.SMAndroid.vibrate(ms); else if (navigator.vibrate) navigator.vibrate(ms) } catch (e) {} };
  const SV = {
    heart: '<path d="M12 21s-7-4.6-9.3-9A5.2 5.2 0 0 1 12 6.3 5.2 5.2 0 0 1 21.3 12C19 16.4 12 21 12 21z"/>',
    x: '<path d="M6 6l12 12M18 6L6 18"/>', check: '<path d="M4 12.5l5 5L20 6.5"/>', undo: '<path d="M9 7L4 12l5 5"/><path d="M4 12h11a5 5 0 0 1 0 10h-3"/>',
    pause: '<path d="M8 5v14M16 5v14"/>', play: '<path d="M7 4.5v15l12-7.5z"/>', edit: '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13 7l4 4"/>',
    speed: '<path d="M4 17a8 8 0 1 1 16 0"/><path d="M12 17l4-5"/>', vol: '<path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16.5 9a4 4 0 0 1 0 6"/>', mute: '<path d="M4 9v6h4l5 4V5L8 9z"/><path d="M17 9l4 6M21 9l-4 6"/>',
    img: '<rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="9" cy="10" r="1.7"/><path d="M4 18l5-5 4 4 3-3 4 4"/>', trophy: '<path d="M7 4h10v5a5 5 0 0 1-10 0z"/><path d="M7 6H4v2a3 3 0 0 0 3 3M17 6h3v2a3 3 0 0 1-3 3M12 14v4M8 20h8"/>',
    gauge: '<path d="M4 17a8 8 0 1 1 16 0"/><path d="M12 17l3-6"/><circle cx="12" cy="17" r="1.2"/>', wand: '<path d="M5 19L17 7"/><path d="M15 5l4 4"/><path d="M19 2v3M17.5 3.5h3M6 3v2M5 4h2"/>',
    share: '<circle cx="18" cy="5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="19" r="2.5"/><path d="M8.2 10.8l7.6-4.4M8.2 13.2l7.6 4.4"/>', dl: '<path d="M12 4v11M7 11l5 5 5-5M5 20h14"/>',
    cut: '<circle cx="6" cy="6" r="2.5"/><circle cx="6" cy="18" r="2.5"/><path d="M8 7.5L20 18M8 16.5L20 6"/>', up: '<path d="M12 19V6M6 11l6-6 6 6"/>', bell: '<path d="M6 17V11a6 6 0 0 1 12 0v6l1.5 2h-15z"/><path d="M10 21h4"/>',
    search: '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l5 5"/>', bolt: '<path d="M13 3L5 14h6l-1 7 8-11h-6z"/>'
  };
  const I = (k, s = 20) => `<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">${SV[k] || ""}</svg>`;
  const apk = window.SMAndroid || null;
  const copy = async t => { try { await navigator.clipboard.writeText(t); toast("Copiado.") } catch (e) { const a = document.createElement("textarea"); a.value = t; document.body.appendChild(a); a.select(); try { document.execCommand("copy"); toast("Copiado.") } catch (x) { toast("No pude copiar.") } a.remove() } };
  const sw = (id, on, label, sub) => `<label class="v61sw" for="${id}"><span><b>${label}</b>${sub ? `<small>${sub}</small>` : ""}</span><input type="checkbox" id="${id}" ${on ? "checked" : ""}><i></i></label>`;

  /* ================================================================== MARATÓN DE REVISIÓN */
  R.maraton = async (el, arg) => {
    el.className = "view";
    el.innerHTML = `<h1>Maratón de revisión</h1><div class="sub">Cargando tus clips…</div>`;
    let d; try { d = await api("/api/pc/v61/marathon") } catch (e) { el.innerHTML = `<h1>Maratón</h1><div class="card">${esc(e.message)}</div>`; return }
    let only = arg === "r" ? (LS.get("v61_only", "") || "") : (arg || ""); const resume = arg === "r";
    const draw = () => {
      const items = d.items.filter(x => !only || (only.startsWith("s:") ? x.streamer === only.slice(2) : x.job === only)), secs = items.reduce((a, x) => a + (x.dur || 0), 0);
      const learn = d.learned ? `<div class="v61learn ok">${I("wand", 18)}<span><b>La IA ya aprendió de ti</b><small>${d.learn_n} deslizamientos. Cada vez te muestra más clips como los que apruebas.</small></span></div>`
        : `<div class="v61learn">${I("wand", 18)}<span><b>La IA está aprendiendo</b><small>Llevas ${d.learn_n} de 8 deslizamientos. Con 8 empieza a ordenar los clips a tu gusto.</small></span></div>`;
      el.innerHTML = `<h1>Maratón de revisión</h1><div class="sub">Desliza a la derecha para aprobar y a la izquierda para descartar. Lo descartado se borra; lo aprobado se renderiza.</div>
      <div class="v61hero"><div class="v61big"><b>${items.length}</b><span>clips por revisar</span></div><div class="v61big"><b>${items.length ? mins(Math.max(20, items.length * 9)) : "0 s"}</b><span>tiempo aproximado</span></div></div>
      ${learn}
      ${d.groups.length > 1 ? `<div class="v61chips"><span class="v61chip ${!only ? "s" : ""}" data-g="">Todos los streams</span>${d.groups.map(g => `<span class="v61chip ${only === g.job ? "s" : ""}" data-g="${g.job}">${esc(g.name)} · ${g.n}</span>`).join("")}</div>` : ""}
      <button class="v61go" id="mgo" ${items.length ? "" : "disabled"}>${I("bolt", 22)}<span>${items.length ? "Empezar maratón" : "No hay clips por revisar"}</span></button>
      <div class="row" style="margin-top:12px;gap:8px"><button class="btn ghost" id="mren">${I("dl", 16)} Renderizar los aprobados</button><button class="btn ghost" onclick="location.hash='#/estilo'">${I("wand", 16)} Estilo y marca</button></div>
      <div class="v61tip">Gestos: ↑ edita el clip · doble toque lo marca favorito · toca el video para pausar · ×1 ×1.5 ×2 cambia la velocidad.</div>`;
      $$("[data-g]", el).forEach(c => c.onclick = () => { only = c.dataset.g; draw() });
      const go = $("#mgo", el); if (go) go.onclick = () => { LS.set("v61_only", only); startReview(items, () => R.maraton(el, "")) };
      $("#mren", el).onclick = async () => { try { const r = await post("/api/pc/v61/render_approved"); toast(r.started ? `Renderizando ${r.started} clips…` : "No hay clips aprobados para renderizar.", 4500); if (r.started) location.hash = "#/cola" } catch (e) { toast(e.message, 5000) } };
    };
    draw(); if (resume) { const it = d.items.filter(x => !only || (only.startsWith("s:") ? x.streamer === only.slice(2) : x.job === only)); if (it.length) { LS.set("v61_only", only); startReview(it, () => R.maraton(el, "")) } }
  };

  function startReview(items, onClose) {
    if (!items.length) return;
    document.getElementById("v61rv") && document.getElementById("v61rv").remove();
    if (window.SMAndroid && SMAndroid.keepAwake) try { SMAndroid.keepAwake(true) } catch (e) {}
    const st = { k: 0, ok: 0, no: 0, fav: 0, hist: [], speed: +LS.get("v61_speed", 1) || 1, muted: !!LS.get("v61_muted", false), paused: false, busy: false };
    const total = items.length;
    const o = document.createElement("div"); o.id = "v61rv";
    o.innerHTML = `<div class="rvbg" id="rvbg"></div>
      <div class="rvtop"><button class="rvx" id="rvx" aria-label="Cerrar">${I("x", 22)}</button><div class="rvcnt"><b id="rvn">1</b> / ${total}<small id="rvt"></small></div><div class="rvpills"><button id="rvsp" class="rvpill">1×</button><button id="rvmu" class="rvpill">${I("vol", 17)}</button><button id="rvcv" class="rvpill" title="Elegir portada">${I("img", 17)}</button><button id="rvq" class="rvpill" title="Cola de exportación">Cola 0</button></div></div>
      <div class="rvbar"><i id="rvbar"></i></div>
      <div class="rvstage" id="rvst"><div class="rvcard" id="rvc"><video id="v61v" playsinline loop></video>
        <div class="rvstamp ok" id="rvok">APROBAR</div><div class="rvstamp no" id="rvno">DESCARTAR</div><div class="rvstamp ed" id="rved">EDITAR</div>
        <div class="rvpause" id="rvps">${I("play", 44)}</div><div class="rvheart" id="rvhe">${I("heart", 90)}</div>
        <div class="rvinfo"><div class="rvtags"><span class="rvtag" id="rvcat"></span><span class="rvtag rvsc" id="rvsc"></span><span class="rvtag lk" id="rvlk"></span></div><div class="rvttl" id="rvtt"></div><div class="rvwhy" id="rvwh"></div><div class="rvnm" id="rvnm"></div></div>
        <div class="rvscrub" id="rvsb"><i id="rvsbi"></i></div></div></div>
      <div class="rvbtns"><button class="rvb no" id="rvbn" aria-label="Descartar">${I("x", 28)}</button><button class="rvb sm" id="rvbu" aria-label="Deshacer">${I("undo", 20)}</button><button class="rvb sm" id="rvbp" aria-label="Pausar">${I("pause", 20)}</button>
        <button class="rvb sm fav" id="rvbf" aria-label="Favorito">${I("heart", 20)}</button><button class="rvb sm" id="rvbe" aria-label="Editar">${I("edit", 20)}</button><button class="rvb ok" id="rvbo" aria-label="Aprobar">${I("check", 28)}</button></div>`;
    document.body.appendChild(o);
    const v = $("#v61v", o), card = $("#rvc", o);
    let cur = null, lastJob = "";
    const upd = () => { $("#rvn", o).textContent = Math.min(st.k + 1, total); const left = items.slice(st.k).reduce((a, x) => a + Math.min(12, (x.dur || 20) / st.speed), 0); $("#rvt", o).textContent = ` · ≈ ${mins(Math.max(5, left))}` };
    const setSpeed = () => { v.playbackRate = st.speed; $("#rvsp", o).textContent = (st.speed === 1.5 ? "1.5" : st.speed) + "×"; LS.set("v61_speed", st.speed) };
    const setMute = () => { v.muted = st.muted; $("#rvmu", o).innerHTML = I(st.muted ? "mute" : "vol", 17); LS.set("v61_muted", st.muted) };
    const setPause = p => { st.paused = p; if (p) v.pause(); else v.play().catch(() => {}); $("#rvps", o).classList.toggle("on", p); $("#rvbp", o).innerHTML = I(p ? "play" : "pause", 20) };
    const show = () => {
      if (st.k >= total) return finish();
      cur = items[st.k]; upd(); card.style.transition = "none"; card.style.transform = ""; card.style.opacity = "1"; void card.offsetWidth; card.style.transition = "";
      $("#rvbg", o).style.backgroundImage = cur.thumb ? `url('${cur.thumb}')` : "";
      $("#rvtt", o).textContent = cur.title || "Clip sin título"; $("#rvwh", o).textContent = cur.why || ""; $("#rvnm", o).textContent = (cur.name || "") + " · " + mmss(cur.dur || 0);
      $("#rvcat", o).textContent = cur.cat || "otro"; $("#rvsc", o).textContent = "Nota " + cur.score; const lk = $("#rvlk", o); lk.textContent = cur.tag || ""; lk.style.display = cur.tag ? "" : "none";
      $("#rvbf", o).classList.toggle("on", !!cur._fav); $("#rvbar", o).style.width = (st.k / total * 100) + "%";
      const play = () => { try { v.currentTime = cur.start } catch (e) {} setSpeed(); setMute(); setPause(false) };
      if (lastJob !== cur.job) { lastJob = cur.job; v.src = "/vod/" + cur.job; v.onloadedmetadata = play; v.load() } else play();
    };
    v.ontimeupdate = () => {
      if (!cur || !document.getElementById("rvsbi")) return; const a = cur.start, b = cur.end;
      if (v.currentTime >= b - 0.08 || v.currentTime < a - 1) { try { v.currentTime = a } catch (e) {} }
      $("#rvsbi", o).style.width = Math.max(0, Math.min(100, (v.currentTime - a) / Math.max(1, b - a) * 100)) + "%";
    };
    const sb = $("#rvsb", o); sb.onpointerdown = e => { e.stopPropagation(); const r = sb.getBoundingClientRect(), seek = ev => { const f = Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width)); try { v.currentTime = cur.start + f * (cur.end - cur.start) } catch (x) {} }; seek(e); sb.setPointerCapture(e.pointerId); sb.onpointermove = seek; sb.onpointerup = () => { sb.onpointermove = sb.onpointerup = null } };
    $("#rvsp", o).onclick = () => { st.speed = st.speed === 1 ? 1.5 : st.speed === 1.5 ? 2 : 1; setSpeed(); upd() };
    $("#rvmu", o).onclick = () => { st.muted = !st.muted; setMute() };
    $("#rvbp", o).onclick = () => setPause(!st.paused);
    const fav = async () => { if (!cur) return; cur._fav = !cur._fav; $("#rvbf", o).classList.toggle("on", cur._fav); const he = $("#rvhe", o); he.classList.remove("pop"); void he.offsetWidth; he.classList.add("pop"); vib(18); if (cur._fav) st.fav++; try { await post("/api/pc/v61/fav", { job: cur.job, i: cur.i }) } catch (e) {} };
    $("#rvbf", o).onclick = fav;
    const decide = async act => {
      if (st.busy || !cur) return; st.busy = true; const it = cur; vib(act === "approve" ? 25 : 40);
      card.style.transform = `translate(${act === "approve" ? 140 : -140}vw, 30px) rotate(${act === "approve" ? 28 : -28}deg)`; card.style.opacity = "0";
      st.hist.push({ it, act, prev: it.state || "detected" }); if (act === "approve") st.ok++; else st.no++;
      post("/api/pc/v61/swipe", { job: it.job, i: it.i, action: act }).catch(e => toast("No pude guardar tu decisión: " + e.message, 4000));
      setTimeout(() => { st.k++; st.busy = false; show() }, 230);
    };
    $("#rvbo", o).onclick = () => decide("approve"); $("#rvbn", o).onclick = () => decide("discard");
    $("#rvbu", o).onclick = async () => {
      if (st.busy || !st.hist.length) return toast("No hay nada que deshacer.", 1800); const h = st.hist.pop(); st.busy = true;
      try { await post("/api/swipe", { job: h.it.job, i: h.it.i, action: "undo", prev: h.prev, was: h.act }) } catch (e) {}
      if (h.act === "approve") st.ok--; else st.no--; st.k = Math.max(0, st.k - 1); st.busy = false; show(); vib(12)
    };
    const edit = () => { if (!cur) return; v.pause(); LS.set("v61_ret", "#/maraton"); closeAll(); location.href = `/static/capcut.html?j=${encodeURIComponent(cur.job)}&i=${cur.i}&mar=1&ret=${encodeURIComponent("/#/maraton/r")}` };
    $("#rvbe", o).onclick = edit;
    $("#rvcv", o).onclick = async () => {
      if (!cur) return; v.pause(); const n = 5, ts = [...Array(n)].map((_, k) => Math.round(cur.start + (cur.end - cur.start) * (k + .5) / n));
      const m = document.createElement("div"); m.className = "rvsheet"; m.innerHTML = `<div class="rvsbox"><b>Elige la portada</b><div class="rvfr">${ts.map(t => `<button data-t="${t}"><img src="/api/frame/${cur.job}/${t}" alt=""></button>`).join("")}</div><button class="btn ghost" id="rvsx" style="width:100%">Cancelar</button></div>`;
      o.appendChild(m); const close = () => { m.remove(); if (!st.paused) v.play().catch(() => {}) }; $("#rvsx", m).onclick = close; m.onclick = e => { if (e.target === m) close() };
      $$("[data-t]", m).forEach(b => b.onclick = async () => { b.disabled = true; try { await post(`/api/pc/portada/${cur.job}/${cur.i}`, { t: +b.dataset.t, text: cur.title }); toast("Portada lista."); vib(15) } catch (e) { toast(e.message, 4000) } close() });
    };
    // ---- cola de exportación visible
    const qp = async () => { try { const q = await api("/api/pc/v64/queue"); o._q = q; const n = q.running + q.queued; const b = $("#rvq", o); if (b) { b.textContent = n ? "Cola " + n : q.done ? "Listos " + q.done : "Cola 0"; b.classList.toggle("on", n > 0) } } catch (e) {} };
    qp(); const qt = setInterval(() => { if (!document.getElementById("v61rv")) return clearInterval(qt); qp() }, 4000);
    $("#rvq", o).onclick = async () => {
      await qp(); const q = o._q || { items: [] }; v.pause(); const m = document.createElement("div"); m.className = "rvsheet";
      m.innerHTML = `<div class="rvsbox"><b>Cola de exportación</b>${q.items.length ? q.items.map(r => `<div style="display:flex;gap:10px;align-items:center;margin:8px 0;text-align:left"><div style="width:42px;height:56px;border-radius:8px;background:#222 center/cover;background-image:url('${r.thumb}');flex:none"></div><div style="flex:1;min-width:0"><div style="font-weight:700;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(r.title)}</div><div style="font-size:12px;opacity:.7">${r.status === "done" ? "Listo" : r.status === "running" ? esc(r.stage || "Creando…") + " " + r.progress + "%" : "En espera"}</div></div></div>`).join("") : '<div style="opacity:.7;margin:10px 0">No hay clips exportándose. Cuando edites uno y des Exportar, aparece aquí.</div>'}<button class="btn ghost" id="rvqx" style="width:100%">Seguir eligiendo</button></div>`;
      o.appendChild(m); const close = () => { m.remove(); if (!st.paused) v.play().catch(() => {}) }; $("#rvqx", m).onclick = close; m.onclick = e => { if (e.target === m) close() }
    };
    // ---- gestos de la tarjeta
    let g = null, lastTap = 0;
    card.onpointerdown = e => { if (e.target.closest(".rvscrub")) return; g = { x: e.clientX, y: e.clientY, t: Date.now(), dx: 0, dy: 0 }; card.setPointerCapture(e.pointerId); card.style.transition = "none" };
    card.onpointermove = e => {
      if (!g) return; g.dx = e.clientX - g.x; g.dy = e.clientY - g.y; card.style.transform = `translate(${g.dx}px, ${Math.min(0, g.dy) * .6}px) rotate(${g.dx / 22}deg)`;
      const up = g.dy < -50 && Math.abs(g.dx) < 70; $("#rvok", o).style.opacity = up ? 0 : Math.max(0, Math.min(1, g.dx / 110)); $("#rvno", o).style.opacity = up ? 0 : Math.max(0, Math.min(1, -g.dx / 110)); $("#rved", o).style.opacity = up ? Math.min(1, -g.dy / 120) : 0;
      o.dataset.dir = up ? "up" : g.dx > 40 ? "r" : g.dx < -40 ? "l" : "";
    };
    card.onpointerup = card.onpointercancel = e => {
      if (!g) return; const { dx, dy, t } = g; g = null; card.style.transition = ""; o.dataset.dir = ""; ["rvok", "rvno", "rved"].forEach(i => $("#" + i, o).style.opacity = 0);
      if (Math.abs(dx) < 9 && Math.abs(dy) < 9 && Date.now() - t < 280) {          // toque
        const now = Date.now(); if (now - lastTap < 320) { lastTap = 0; fav() } else { lastTap = now; setTimeout(() => { if (lastTap && Date.now() - lastTap >= 300) { lastTap = 0; setPause(!st.paused) } }, 320) }
        card.style.transform = ""; return;
      }
      if (dx > 110) decide("approve"); else if (dx < -110) decide("discard"); else if (dy < -120 && Math.abs(dx) < 80) { card.style.transform = ""; edit() } else card.style.transform = "";
    };
    const closeAll = () => { try { v.pause(); v.removeAttribute("src"); v.load() } catch (e) {} if (window.SMAndroid && SMAndroid.keepAwake) try { SMAndroid.keepAwake(false) } catch (e) {} o.remove(); removeEventListener("keydown", key) };
    const key = e => { if (e.key === "ArrowRight") decide("approve"); else if (e.key === "ArrowLeft") decide("discard"); else if (e.key === " ") { e.preventDefault(); setPause(!st.paused) } else if (e.key === "Escape") { closeAll(); onClose && onClose() } };
    addEventListener("keydown", key);
    $("#rvx", o).onclick = () => { if (st.k < total && !confirm("¿Salir de la maratón? Lo que ya revisaste queda guardado.")) return; closeAll(); onClose && onClose() };
    function finish() {
      try { v.pause() } catch (e) {} $("#rvbar", o).style.width = "100%";
      const stage = $("#rvst", o); $(".rvbtns", o).style.display = "none";
      stage.innerHTML = `<div class="rvend"><div class="rvtrophy">${I("trophy", 56)}</div><h2>¡Maratón lista!</h2>
        <div class="rvsum"><div><b style="color:var(--ok)">${st.ok}</b><span>aprobados</span></div><div><b style="color:var(--bad)">${st.no}</b><span>descartados</span></div><div><b>${st.fav}</b><span>favoritos</span></div></div>
        <p>${st.ok ? "Los aprobados se renderizan con tu estilo, tu reencuadre y tu final de marca." : "No aprobaste ninguno esta vez."}</p>
        <button class="v61go" id="rvr" ${st.ok ? "" : "disabled"}>${I("dl", 22)}<span>Renderizar ${st.ok} aprobados</span></button>
        <button class="btn ghost" id="rvm" style="margin-top:10px;width:100%">Revisar más / volver</button></div>`;
      $("#rvm", o).onclick = () => { closeAll(); onClose && onClose() };
      const r = $("#rvr", o); if (r) r.onclick = async () => { r.disabled = true; r.querySelector("span").textContent = "Enviando…"; try { const x = await post("/api/pc/v61/render_approved"); closeAll(); toast(`Renderizando ${x.started || st.ok} clips. Te aviso cuando terminen.`, 5000); location.hash = "#/cola" } catch (e) { r.disabled = false; r.querySelector("span").textContent = "Reintentar"; toast(e.message, 5000) } };
      vib([30, 40, 30]);
    }
    show();
  }

  /* ---- aviso al terminar de analizar: «¿Revisar ahora?» */
  window.SMX_PROMPT_REVIEW = async function (jid) {
    if (document.getElementById("v61pr")) return;
    let n = 0; try { const d = await api("/api/pc/v61/marathon"); n = d.groups.filter(g => g.job === jid).reduce((a, g) => a + g.n, 0) || d.pending } catch (e) {}
    if (!n) { location.hash = "#/clips/" + jid; return }
    const m = document.createElement("div"); m.id = "v61pr"; m.className = "v61sheet";
    m.innerHTML = `<div class="v61sbg"></div><div class="v61sbox"><div class="v61sico">${I("bolt", 30)}</div><b>Encontré ${n} clips</b><p>¿Los revisamos ahora? Deslizas a la derecha los buenos y a la izquierda los que no sirven.</p>
      <button class="v61go" id="prgo">${I("bolt", 20)}<span>Revisar ahora</span></button><button class="btn ghost" id="prlt" style="width:100%;margin-top:8px">Después (ver los clips)</button></div>`;
    document.body.appendChild(m); requestAnimationFrame(() => m.classList.add("open"));
    const close = () => { m.classList.remove("open"); setTimeout(() => m.remove(), 220) };
    $("#prgo", m).onclick = () => { close(); location.hash = "#/maraton/" + jid }; $("#prlt", m).onclick = () => { close(); location.hash = "#/clips/" + jid }; m.querySelector(".v61sbg").onclick = close;
  };

  /* ================================================================== ESTILO Y MARCA */
  R.estilo = async el => {
    el.className = "view"; el.innerHTML = `<h1>Estilo y marca</h1><div class="sub">Cómo salen tus clips al renderizar. Se aplica solo a los que apruebas, sin pisar lo que ya editaste.</div><div id="v61est"></div>`;
    const box = $("#v61est", el);
    const load = async () => { const [s, t] = await Promise.all([api("/api/pc/v61/style"), api("/api/pc/templates")]); return { s, items: t.items || [] } };
    let D = await load();
    const draw = () => {
      const { s, items } = D, b = s.brand || {};
      box.innerHTML = `
      <div class="v61card"><div class="v61h">${I("wand", 20)}<b>Estilo de edición</b></div>
        ${sw("es_auto", s.auto_style, "Aplicar mi estilo a los aprobados", "Al aprobar, el clip toma este estilo automáticamente")}
        <div class="v61styles">${[{ id: "", name: "Sin estilo (como lo detecta la IA)", v: {} }].concat(items).map(t => `<button class="v61sty ${s.style_default === t.id ? "on" : ""}" data-sty="${esc(t.id)}"><b>${esc(t.name)}</b><small>${t.id === "" ? "Cada clip queda como lo detecta la IA" : esc(styDesc(t.v || {}))}</small></button>`).join("")}</div></div>
      <div class="v61card"><div class="v61h">${I("cut", 20)}<b>Reencuadre inteligente</b></div>
        <div class="v61seg">${[[0, "Apagado"], [1, "Suave"], [2, "Fuerte"]].map(([v, n]) => `<button class="${+s.reframe === v ? "on" : ""}" data-rf="${v}">${n}</button>`).join("")}</div>
        <small class="v61note">La IA sigue tu cara y hace zoom suave en los momentos fuertes para que el video vertical no pierda lo importante. «Fuerte» se acerca más.</small></div>
      <div class="v61card"><div class="v61h">${I("bolt", 20)}<b>Vigilante de clips</b></div>
        <div class="v61seg" id="v62vig">${[["off", "Apagado"], ["normal", "Normal"], ["estricto", "Estricto"]].map(([v, n]) => `<button data-vg="${v}">${n}</button>`).join("")}</div>
        <small class="v61note">Escucha cada momento antes de dejarlo: si en vez de hablar suena <b>música</b> o hay silencio, lo baja de nota o lo saca. «Estricto» también quita los que casi no tienen charla.</small></div>
      <div class="v61card"><div class="v61h">${I("img", 20)}<b>Final con mi marca</b></div>
        ${sw("br_on", b.enabled, "Pegar mi final a cada clip", b.exists ? "Se agrega al terminar cada render" : "Primero crea o sube tu final")}
        ${b.exists ? `<div class="v61brand"><video src="${esc(b.video)}" poster="${esc(b.poster)}" controls playsinline muted></video></div>` : ""}
        <span class="v61lab">Crear mi final con texto</span>
        <input class="inp" id="br_1" placeholder="Nombre (ej: DatoParce)" maxlength="40" value="${esc(b.l1 || "")}"><input class="inp" id="br_2" placeholder="Frase (ej: Sígueme para más clips)" maxlength="50" value="${esc(b.l2 || "")}" style="margin-top:8px"><input class="inp" id="br_3" placeholder="Contacto (ej: @tuusuario)" maxlength="50" value="${esc(b.l3 || "")}" style="margin-top:8px">
        <div class="row" style="margin-top:10px;gap:14px"><label class="v61col">Fondo <input type="color" id="br_bg" value="${esc(b.bg || "#070a14")}"></label><label class="v61col">Acento <input type="color" id="br_ac" value="${esc(b.accent || "#2f9bff")}"></label>
          <label class="v61col">Duración <select class="inp" id="br_s" style="width:auto;padding:6px 8px">${[2, 3, 4, 5].map(x => `<option ${+b.secs === x ? "selected" : ""}>${x}</option>`).join("")}</select> s</label></div>
        <div class="row" style="margin-top:12px;gap:8px"><button class="btn" id="br_mk">${I("wand", 16)} Crear final</button><button class="btn ghost" id="br_lg">Subir logo</button><button class="btn ghost" id="br_up">Subir mi video o imagen</button>${b.exists ? `<button class="btn ghost red" id="br_del">Quitar</button>` : ""}</div>
        <input type="file" id="br_f" accept="video/*,image/*" hidden><input type="file" id="br_lf" accept="image/*" hidden><small class="v61note" id="br_n">El logo sale arriba del texto. Si subes tu propio video (máx. 8 s) se usa tal cual.</small></div>
      <div class="v61card"><div class="v61h">${I("img", 20)}<b>Finales por streamer</b></div><small class="v61note" style="margin:0 0 10px">Si el clip es de un streamer que tiene perfil aquí, se le pega SU final. Si no tiene perfil, se usa el final general de arriba.</small><div id="v61prof">Cargando…</div></div>
      <div class="v61card"><div class="v61h">${I("bell", 20)}<b>Marcador inteligente del Directo</b></div>
        ${sw("mk_on", s.marker, "Avisarme cuando suba el audio", "Mientras ves un directo te pregunta «¿Cortar ahora?»")}
        <div class="v61seg" style="margin-top:8px">${[[12, "Poco"], [9, "Normal"], [7, "Mucho"]].map(([v, n]) => `<button class="${Math.round(s.marker_db) === v ? "on" : ""}" data-mk="${v}">${n} avisos</button>`).join("")}</div></div>`;
      profilesCard($("#v61prof", box));
      api("/api/pc/v62/vigilante").then(c => { $$("[data-vg]", box).forEach(b => b.classList.toggle("on", b.dataset.vg === c.vigilante)) }).catch(() => {});
      $$("[data-vg]", box).forEach(b => b.onclick = async () => { try { await post("/api/pc/v62/vigilante", { vigilante: b.dataset.vg }); $$("[data-vg]", box).forEach(x => x.classList.toggle("on", x === b)); toast("Vigilante: " + b.textContent) } catch (e) { toast(e.message, 4000) } });
      const sv = async b => { try { await post("/api/pc/v61/style", b); D = await load(); draw() } catch (e) { toast(e.message, 4000) } };
      $("#es_auto", box).onchange = e => post("/api/pc/v61/style", { auto_style: e.target.checked }).then(() => toast("Guardado."));
      $$("[data-sty]", box).forEach(x => x.onclick = () => sv({ style_default: x.dataset.sty }));
      $$("[data-rf]", box).forEach(x => x.onclick = () => sv({ reframe: +x.dataset.rf }));
      $$("[data-mk]", box).forEach(x => x.onclick = () => sv({ marker_db: +x.dataset.mk }));
      $("#mk_on", box).onchange = e => post("/api/pc/v61/style", { marker: e.target.checked }).then(() => toast("Guardado."));
      $("#br_on", box).onchange = async e => { try { await post("/api/pc/v61/brand/enable", { on: e.target.checked }); toast("Guardado.") } catch (x) { e.target.checked = false; toast(x.message, 4500) } };
      const note = t => { $("#br_n", box).textContent = t };
      $("#br_mk", box).onclick = async () => {
        const body = { l1: $("#br_1", box).value, l2: $("#br_2", box).value, l3: $("#br_3", box).value, bg: $("#br_bg", box).value, accent: $("#br_ac", box).value, secs: +$("#br_s", box).value };
        if (!body.l1 && !body.l2 && !body.l3) return toast("Escribe al menos una línea de texto.", 3500);
        note("Creando tu final…"); try { await post("/api/pc/v61/brand", body); toast("Final creado y activado."); D = await load(); draw() } catch (e) { note(e.message) }
      };
      const up = async (file, kind) => { const fd = new FormData(); fd.append("file", file); fd.append("kind", kind); fd.append("secs", $("#br_s", box).value); fd.append("bg", $("#br_bg", box).value); note("Subiendo…");
        try { const r = await fetch("/api/pc/v61/brand/upload", { method: "POST", body: fd }), j = await r.json(); if (!r.ok) throw new Error(j.error || "Error " + r.status); toast(kind === "logo" ? "Logo guardado." : "Final listo y activado."); D = await load(); draw() } catch (e) { note(e.message) } };
      $("#br_up", box).onclick = () => $("#br_f", box).click(); $("#br_lg", box).onclick = () => $("#br_lf", box).click();
      $("#br_f", box).onchange = e => e.target.files[0] && up(e.target.files[0], /^image/.test(e.target.files[0].type) ? "image" : "video");
      $("#br_lf", box).onchange = e => e.target.files[0] && up(e.target.files[0], "logo");
      const del = $("#br_del", box); if (del) del.onclick = async () => { if (!confirm("¿Quitar tu final?")) return; await api("/api/pc/v61/brand", { method: "DELETE" }); D = await load(); draw() };
    };
    const styDesc = v => [v.layout && ("formato " + v.layout), v.captions && "subtítulos", v.hook_first && "gancho", v.sfx_auto && "sonidos", v.dyn_zoom && "zoom dinámico", v.progress_bar && "barra"].filter(Boolean).join(" · ") || "estilo guardado";
    draw();
  };


  /* ---- perfiles de final por streamer */
  async function profilesCard(box) {
    if (!box) return;
    let P; try { P = await api("/api/pc/v61/profiles") } catch (e) { box.textContent = e.message; return }
    const draw = (edit) => {
      const items = P.items || [];
      box.innerHTML = `${items.length ? `<div class="v61list">${items.map(p => `<div class="v61row"><div class="v61th" style="width:56px;height:80px;${p.exists ? `background-image:url('${esc(p.poster)}')` : ""}"></div><div class="v61rb"><b>${esc(p.name)}</b><small>${p.exists ? (p.mode === "archivo" ? "Mi video/imagen" : "Hecho con texto") : "Sin final todavía"}${p.aliases && p.aliases.length ? " · también: " + esc(p.aliases.join(", ")) : ""}</small>
        <div class="row" style="gap:6px;margin-top:7px;align-items:center"><label class="v61sw" style="padding:0;gap:8px"><input type="checkbox" data-pe="${p.id}" ${p.enabled && p.exists ? "checked" : ""}><i></i></label><button class="btn sm ghost" data-ped="${p.id}">Editar</button><button class="btn sm ghost red" data-pdel="${p.id}">Quitar</button></div></div></div>`).join("")}</div>` : `<small class="v61note" style="margin:0 0 8px">Aún no tienes perfiles. Crea uno por cada streamer al que le haces clips.</small>`}
      <button class="btn" id="pnew" style="margin-top:10px;width:100%">+ Nuevo perfil de streamer</button><div id="pform"></div>`;
      $("#pnew", box).onclick = () => form(null);
      $$("[data-pe]", box).forEach(c => c.onchange = async () => { try { await post(`/api/pc/v61/profiles/${c.dataset.pe}/enable`, { on: c.checked }); toast("Guardado.") } catch (e) { c.checked = false; toast(e.message, 4000) } });
      $$("[data-pdel]", box).forEach(b => b.onclick = async () => { if (!confirm("¿Quitar este perfil y su final?")) return; await api("/api/pc/v61/profiles/" + b.dataset.pdel, { method: "DELETE" }); P = await api("/api/pc/v61/profiles"); draw() });
      $$("[data-ped]", box).forEach(b => b.onclick = () => form(items.find(x => x.id === b.dataset.ped)));
      if (edit) form(edit);
    };
    const form = (pr) => {
      const f = $("#pform", box), cur = pr || { name: "", l1: "", l2: "", l3: "", bg: "#070a14", accent: "#2f9bff", secs: 3, aliases: [] }; let mode = pr && pr.mode === "archivo" ? "archivo" : "texto";
      f.innerHTML = `<div class="v61card" style="margin:12px 0 0"><div class="v61h"><b>${pr ? "Editar perfil" : "Nuevo perfil"}</b></div>
        <span class="v61lab">Nombre del streamer (igual que en tus clips)</span><input class="inp" id="pf_n" list="pf_known" placeholder="Ej: Iván Taylor" maxlength="50" value="${esc(cur.name)}"><datalist id="pf_known">${(P.known || []).map(n => `<option value="${esc(n)}">`).join("")}</datalist>
        <span class="v61lab">Otros nombres (opcional, separados por coma)</span><input class="inp" id="pf_a" placeholder="ej: ivantaylor, ivan taylor tv" value="${esc((cur.aliases || []).join(", "))}">
        <div class="v61seg" style="margin-top:12px"><button data-pm="texto" class="${mode === "texto" ? "on" : ""}">Crear con texto</button><button data-pm="archivo" class="${mode === "archivo" ? "on" : ""}">Subir mi video o imagen</button></div>
        <div id="pf_t" style="display:${mode === "texto" ? "block" : "none"}"><input class="inp" id="pf_1" placeholder="Nombre" maxlength="40" value="${esc(cur.l1 || "")}" style="margin-top:10px"><input class="inp" id="pf_2" placeholder="Frase" maxlength="50" value="${esc(cur.l2 || "")}" style="margin-top:8px"><input class="inp" id="pf_3" placeholder="Contacto" maxlength="50" value="${esc(cur.l3 || "")}" style="margin-top:8px">
          <div class="row" style="margin-top:10px;gap:14px"><label class="v61col">Fondo <input type="color" id="pf_bg" value="${esc(cur.bg || "#070a14")}"></label><label class="v61col">Acento <input type="color" id="pf_ac" value="${esc(cur.accent || "#2f9bff")}"></label></div>
          <div class="row" style="margin-top:8px;gap:8px"><button class="btn ghost" id="pf_lg">${pr && pr.has_logo ? "Cambiar logo" : "Subir logo"}</button><input type="file" id="pf_lf" accept="image/*" hidden></div></div>
        <div id="pf_u" style="display:${mode === "archivo" ? "block" : "none"}"><button class="btn ghost" id="pf_up" style="margin-top:10px;width:100%">Elegir video o imagen…</button><input type="file" id="pf_f" accept="video/*,image/*" hidden><small class="v61note" id="pf_fn">${pr && pr.exists && pr.mode === "archivo" ? "Ya tiene un archivo; elige otro para cambiarlo." : "Máx. 8 s si es video."}</small></div>
        <div class="row" style="margin-top:12px;gap:8px"><button class="btn" id="pf_ok" style="flex:1">Guardar perfil</button><button class="btn ghost" id="pf_x">Cancelar</button></div><small class="v61note" id="pf_m"></small></div>`;
      let fileSel = null, logoSel = null; const m = t => { $("#pf_m", f).textContent = t };
      $$("[data-pm]", f).forEach(b => b.onclick = () => { mode = b.dataset.pm; $$("[data-pm]", f).forEach(x => x.classList.toggle("on", x === b)); $("#pf_t", f).style.display = mode === "texto" ? "block" : "none"; $("#pf_u", f).style.display = mode === "archivo" ? "block" : "none" });
      $("#pf_up", f).onclick = () => $("#pf_f", f).click(); $("#pf_f", f).onchange = e => { fileSel = e.target.files[0]; $("#pf_fn", f).textContent = fileSel ? "Elegido: " + fileSel.name : "" };
      $("#pf_lg", f).onclick = () => $("#pf_lf", f).click(); $("#pf_lf", f).onchange = e => { logoSel = e.target.files[0]; $("#pf_lg", f).textContent = logoSel ? "Logo: " + logoSel.name.slice(0, 18) : "Subir logo" };
      $("#pf_x", f).onclick = () => { f.innerHTML = "" };
      $("#pf_ok", f).onclick = async () => {
        const name = $("#pf_n", f).value.trim(); if (!name) return m("Escribe el nombre del streamer.");
        if (mode === "archivo" && !fileSel && !(pr && pr.exists && pr.mode === "archivo")) return m("Elige el video o la imagen.");
        const body = { id: pr && pr.id, name, aliases: $("#pf_a", f).value.split(",").map(x => x.trim()).filter(Boolean), l1: $("#pf_1", f).value, l2: $("#pf_2", f).value, l3: $("#pf_3", f).value, bg: $("#pf_bg", f).value, accent: $("#pf_ac", f).value, make: false };
        $("#pf_ok", f).disabled = true; m("Guardando…");
        const upl = async (id, file, kind) => { const fd = new FormData(); fd.append("file", file); fd.append("kind", kind); fd.append("bg", body.bg); const r = await fetch(`/api/pc/v61/profiles/${id}/upload`, { method: "POST", body: fd }), j = await r.json(); if (!r.ok) throw new Error(j.error || "Error " + r.status) };
        try {
          let r = await post("/api/pc/v61/profiles", body); const id = r.id;
          if (logoSel) await upl(id, logoSel, "logo");
          if (mode === "texto") { if (!(body.l1 || body.l2 || body.l3)) throw new Error("Escribe al menos una línea de texto."); m("Creando el final…"); await post("/api/pc/v61/profiles", { ...body, id, make: true }) }
          else if (fileSel) { m("Procesando el archivo…"); await upl(id, fileSel, /^image/.test(fileSel.type) ? "image" : "video") }
          P = await api("/api/pc/v61/profiles"); toast("Perfil «" + name + "» guardado."); draw()
        } catch (e) { m(e.message); $("#pf_ok", f).disabled = false }
      };
    };
    draw();
  }

  /* ================================================================== VELOCIDAD */
  R.velocidad = async el => {
    el.className = "view"; el.innerHTML = `<h1>Velocidad</h1><div class="sub">Qué tan rápido se renderizan los clips en este celular.</div><div id="v61sp"></div>`;
    const box = $("#v61sp", el); let P = await api("/api/pc/v61/perf"), tm = null;
    const MODES = [["auto", "Automático", "Elige solo: Rápido, y baja si el celular se calienta o queda poca batería."], ["rapido", "Rápido", "Usa más núcleos y hasta 2 renders a la vez."], ["equilibrado", "Equilibrado", "Buena calidad sin calentar tanto."], ["ahorro", "Ahorro", "Pocos hilos y calidad un poco menor. Ideal con poca batería."], ["calidad", "Calidad", "Más lento, la mejor imagen."]];
    const draw = () => {
      const b = P.bench || {}, ratio = b.cpu_s && b.hw_s ? (b.cpu_s / b.hw_s) : 0;
      box.innerHTML = `<div class="v61hero"><div class="v61big"><b>${P.cores}</b><span>núcleos${P.soc ? " · " + esc(P.soc) : ""}</span></div><div class="v61big"><b>${P.temp != null ? Math.round(P.temp) + "°" : "–"}</b><span>${P.battery != null ? P.battery + "% de batería" : "temperatura"}</span></div></div>
      ${P.mediatek ? `<div class="v61learn ok">${I("gauge", 18)}<span><b>Tu procesador es MediaTek (Dimensity)</b><small>Tiene buen codificador de video. Pruébalo abajo: si gana a la CPU, queda activado solo.</small></span></div>` : ""}
      <div class="v61card"><div class="v61h">${I("gauge", 20)}<b>Modo</b><span class="v61cur">Ahora: ${esc(P.names[P.effective] || P.effective)}</span></div>
        <div class="v61modes">${MODES.map(([id, n, t]) => `<button class="v61mode ${P.mode === id ? "on" : ""}" data-m="${id}"><b>${n}</b><small>${t}</small></button>`).join("")}</div></div>
      <div class="v61card"><div class="v61h">${I("bolt", 20)}<b>Codificador del celular (hardware)</b></div>
        ${P.hw_tested ? `<div class="v61bench"><div><b>${b.cpu_s != null ? b.cpu_s + " s" : "–"}</b><span>CPU</span></div><div><b>${b.hw_s != null ? b.hw_s + " s" : "falló"}</b><span>Hardware</span></div><div><b>${ratio > 1 ? "×" + ratio.toFixed(1) : "–"}</b><span>más rápido</span></div></div>
          ${sw("hw_on", P.hw, "Usar el codificador del celular", P.hw ? "Activado: los renders usan el chip de video" : (b.hw_ok ? "La prueba no lo vio más rápido; puedes activarlo si quieres" : "Tu celular no lo permitió; se usa la CPU"))}`
          : `<small class="v61note">Todavía no se ha probado. Mide un video de 6 segundos con la CPU y con el chip de video, y activa lo más rápido.</small>`}
        <button class="v61go" id="bn" style="margin-top:12px">${I("gauge", 22)}<span id="bnl">${P.hw_tested ? "Probar otra vez" : "Probar la velocidad de mi celular"}</span></button><small class="v61note" id="bnm"></small></div>
      <small class="v61note">Si tu celular se calienta demasiado (más de ${P.temp_limit}°) el modo Automático baja solo. Lectura de temperatura: ${P.temp != null ? "disponible" : "no disponible en este celular"}.</small>`;
      $$("[data-m]", box).forEach(x => x.onclick = async () => { try { await post("/api/pc/v61/perf", { mode: x.dataset.m }); P = await api("/api/pc/v61/perf"); draw(); toast("Modo guardado.") } catch (e) { toast(e.message, 4000) } });
      const h = $("#hw_on", box); if (h) h.onchange = async e => { await post("/api/pc/v61/perf", { mode: P.mode, hw: e.target.checked }); P = await api("/api/pc/v61/perf"); draw() };
      $("#bn", box).onclick = async () => { const bt = $("#bn", box); bt.disabled = true; $("#bnl", box).textContent = "Probando…"; await post("/api/pc/v61/bench"); poll() };
    };
    const poll = () => { clearTimeout(tm); tm = setTimeout(async () => { if (!document.getElementById("v61sp")) return; try { const s = await api("/api/pc/v61/bench"); const m = $("#bnm", box); if (m) m.textContent = s.msg || ""; if (s.state === "run") return poll(); P = await api("/api/pc/v61/perf"); draw(); toast(s.state === "done" ? "Prueba lista." : "La prueba falló: " + (s.msg || ""), 4500) } catch (e) { poll() } }, 1500) };
    draw(); if (P.bench_state === "run") poll();
  };

  /* ================================================================== COMPARTIR */
  async function shareClip(it) {
    const url = location.origin + it.url;
    if (apk && apk.shareFile) { try { apk.shareFile(url, it.title || "Clip", it.caption || ""); return } catch (e) {} }
    try {
      const r = await fetch(it.url); const blob = await r.blob(), f = new File([blob], (it.title || "clip").replace(/[^\w-]+/g, "_").slice(0, 40) + ".mp4", { type: "video/mp4" });
      if (navigator.canShare && navigator.canShare({ files: [f] })) { await navigator.share({ files: [f], title: it.title, text: it.caption }); return }
    } catch (e) { if (e && e.name === "AbortError") return }
    copy(it.caption || it.title || ""); const a = document.createElement("a"); a.href = it.url + "?dl=1"; a.download = ""; document.body.appendChild(a); a.click(); a.remove();
    toast("Descargando el clip. El texto con hashtags ya está copiado.", 5000);
  }
  R.compartir = async el => {
    el.className = "view"; el.innerHTML = `<h1>Compartir</h1><div class="sub">Tus clips ya renderizados, listos para mandar a TikTok, WhatsApp, Instagram o donde quieras.</div><div id="v61sh">Cargando…</div>`;
    let d; try { d = await api("/api/pc/v61/shareables") } catch (e) { $("#v61sh", el).textContent = e.message; return }
    const box = $("#v61sh", el), items = d.items || [];
    if (!items.length) { box.innerHTML = `<div class="card v61empty">${I("share", 34)}<b>Todavía no hay clips renderizados</b><small>Aprueba clips en la Maratón y renderízalos. Aquí aparecen para compartirlos.</small><button class="btn" onclick="location.hash='#/maraton'">Ir a la Maratón</button></div>`; return }
    box.innerHTML = `<div class="row" style="gap:8px;margin-bottom:12px"><a class="btn" href="/api/pc/v61/zip" download>${I("dl", 16)} ZIP de hoy</a><a class="btn ghost" href="/api/pc/v61/zip?d=7" download>ZIP de 7 días</a></div>
      <div class="v61list">${items.map((it, k) => `<div class="v61row"><div class="v61th" style="${it.thumb ? `background-image:url('${esc(it.thumb)}')` : ""}"><span>${it.score || ""}</span></div><div class="v61rb"><b>${esc(it.title)}</b><small>${esc(it.name)} · ${it.mb} MB</small>
        <div class="row" style="gap:6px;margin-top:8px"><button class="btn sm" data-sh="${k}">${I("share", 14)} Compartir</button><button class="btn sm ghost" data-cp="${k}">${I("dl", 14)} Texto</button><a class="btn sm ghost" href="${esc(it.url)}?dl=1" download>Descargar</a></div></div></div>`).join("")}</div>`;
    $$("[data-sh]", box).forEach(b => b.onclick = () => shareClip(items[+b.dataset.sh])); $$("[data-cp]", box).forEach(b => b.onclick = () => copy(items[+b.dataset.cp].caption));
  };

  /* ================================================================== RANKING Y CLIP DEL DÍA */
  R.ranking = async el => {
    el.className = "view"; let days = +LS.get("v61_rk", 7) || 7;
    const draw = async () => {
      el.innerHTML = `<h1>Ranking</h1><div class="sub">El mejor clip del día y cómo te fue por streamer.</div><div class="v61chips">${[7, 14, 30].map(x => `<span class="v61chip ${days === x ? "s" : ""}" data-d="${x}">${x} días</span>`).join("")}</div><div id="v61rk">Cargando…</div>`;
      $$("[data-d]", el).forEach(c => c.onclick = () => { days = +c.dataset.d; LS.set("v61_rk", days); draw() });
      let r; try { r = await api("/api/pc/v61/ranking?days=" + days) } catch (e) { $("#v61rk", el).textContent = e.message; return }
      const b = r.best_day, box = $("#v61rk", el);
      if (!r.total) { box.innerHTML = `<div class="card v61empty">${I("trophy", 34)}<b>Aún no hay clips en estos días</b><small>Analiza un stream y vuelve.</small></div>`; return }
      box.innerHTML = `${b ? `<div class="v61best" style="${b.thumb ? `background-image:linear-gradient(180deg,rgba(7,10,20,.1),rgba(7,10,20,.92)),url('${esc(b.thumb)}')` : ""}"><span class="v61bd">${I("trophy", 16)} ${r.best_day_is_today ? "Clip del día" : "Mejor clip reciente"}</span><b>${esc(b.title)}</b><small>${esc(b.name)} · nota ${b.score}${b.why ? " · " + esc(b.why) : ""}</small><div class="row" style="gap:8px;margin-top:10px"><button class="btn sm" data-ed="${esc(b.job)}:${b.i}">${I("cut", 14)} Editar en CapCut</button><button class="btn sm ghost" onclick="location.hash='#/clips/${esc(b.job)}'">Ver clips</button></div></div>` : ""}
        <h3 class="v61h3">Por streamer · ${r.total} clips</h3><div class="v61list">${r.streamers.map((s, k) => `<div class="v61row"><div class="v61pos">${k + 1}</div><div class="v61th" style="${s.best && s.best.thumb ? `background-image:url('${esc(s.best.thumb)}')` : ""}"><span>${s.best ? s.best.score : ""}</span></div>
          <div class="v61rb"><b>${esc(s.name)}</b><small>${s.clips} clips · nota media ${s.avg} · ${s.ok} aprobados · ${s.done} renderizados</small><small style="color:var(--tx2)">${s.best ? esc(s.best.title) : ""}</small></div></div>`).join("")}</div>`;
      $$("[data-ed]", box).forEach(x => x.onclick = () => { const [j, i] = x.dataset.ed.split(":"); location.href = `/static/capcut.html?j=${encodeURIComponent(j)}&i=${i}&ret=${encodeURIComponent("/#/ranking")}` });
    };
    draw();
  };


  /* ================================================================== MIS STREAMS (v6.2): ver todo, reanudar lo que se cortó, borrar de verdad */
  const gb = mb => mb >= 1024 ? (mb / 1024).toFixed(1) + " GB" : mb + " MB";
  const when = t => { const d = new Date((+t || 0) * 1000); return d.toLocaleDateString("es", { day: "numeric", month: "short" }) + " " + d.toLocaleTimeString("es", { hour: "2-digit", minute: "2-digit" }) };
  const STN = { ready: ["Listo", "ok"], running: ["Procesando", "go"], queued: ["En cola", "go"], error: ["Se cortó", "bad"], cancelled: ["Cancelado", "bad"] };
  R.misstreams = async el => {
    el.className = "view"; let sel = new Set();
    const draw = async () => {
      if (!document.body.contains(el) || (location.hash || "").indexOf("#/misstreams") !== 0) { clearInterval(tm); return }
      let L; try { L = await api("/api/pc/v62/streams") } catch (e) { el.innerHTML = `<h1>Mis streams</h1><div class="card v61empty">${esc(e.message)}</div>`; return }
      const tot = L.reduce((a, x) => a + (x.mb || 0), 0), bad = L.filter(x => x.status === "error" || x.status === "cancelled");
      el.innerHTML = `<h1>Mis streams</h1><div class="sub">${L.length} streams · ${gb(tot)} en el celular. Aquí reanudas los que se cortaron y borras los que no quieras (se borran de verdad).</div>
        ${bad.length ? `<div class="row" style="gap:8px;margin:6px 0 12px"><button class="btn sm ghost" id="msbad">${I("x", 14)} Borrar los ${bad.length} que fallaron o se cancelaron</button></div>` : ""}
        <div class="v61list">${L.length ? L.map(x => { const st = STN[x.status] || [x.status, ""]; return `<div class="v61row" style="align-items:flex-start;flex-wrap:wrap"><div class="v61rb"><b>${esc(x.label || x.streamer || "Stream")}</b>
          <small><span class="v61st ${st[1]}">${st[0]}</span> · ${when(x.created)}${x.duration ? " · " + mins(x.duration) : ""} · ${gb(x.mb)}</small>
          <small>${x.busy ? esc(x.stage) + " · " + Math.round(x.progress) + "%" : x.status === "ready" ? x.clips + " clips · " + x.done + " renderizados" : esc(x.error || "")}</small></div>
          <div class="row" style="gap:6px;flex:none">${x.status === "ready" ? `<button class="btn sm" data-ms="open|${x.id}">Abrir</button>` : ""}${x.resumable ? `<button class="btn sm" data-ms="res|${x.id}">${I("play", 13)} Reanudar</button>` : ""}${x.busy ? `<button class="btn sm ghost" data-ms="view|${x.id}">Ver</button>` : ""}<button class="btn sm ghost red" data-ms="del|${x.id}">${I("x", 13)} ${x.busy ? "Cancelar y borrar" : "Borrar"}</button></div></div>` }).join("")
          : `<div class="card v61empty">${I("film", 34)}<b>No hay streams</b><small>Cuando analices uno aparecerá aquí.</small></div>`}</div>`;
      const nm = id => (L.find(x => x.id === id) || {}).label || "este stream";
      $$("[data-ms]", el).forEach(b => b.onclick = async () => {
        const [a, id] = b.dataset.ms.split("|");
        try {
          if (a === "open") location.hash = "#/clips/" + id;
          else if (a === "view") location.hash = "#/progreso/" + id;
          else if (a === "res") { await post("/api/pc/v62/resume/" + id); toast("Reanudando…"); location.hash = "#/progreso/" + id }
          else if (a === "del") { if (!confirm("¿Borrar «" + nm(id) + "» del celular? Se elimina el video y sus clips. No se puede deshacer.")) return; await api("/api/cancel/" + id, { method: "POST" }).catch(() => {}); const r = await post("/api/pc/v62/purge", { ids: [id] }); toast(r.removed ? "Borrado." : "Ya no existía."); draw() }
        } catch (e) { toast(e.message, 5000) }
      });
      const mb = $("#msbad", el); if (mb) mb.onclick = async () => { if (!confirm("¿Borrar " + bad.length + " streams que fallaron o se cancelaron? No se puede deshacer.")) return; const r = await post("/api/pc/v62/purge", { ids: bad.map(x => x.id) }); toast(r.removed + " borrados."); draw() };
    };
    const tm = setInterval(draw, 5000); draw();
  };
  /* aviso en Inicio cuando algo se cortó */
  window.SMX_HOME62 = async el => {
    try {
      const L = await api("/api/pc/v62/streams"), cut = L.filter(x => x.resumable);
      if (!cut.length) return;
      el.innerHTML = `<div class="v61card" style="border-color:rgba(255,170,60,.5)"><div class="v61h">${I("play", 20)}<b>${cut.length === 1 ? "Un stream se quedó a medias" : cut.length + " streams se quedaron a medias"}</b></div><small class="v61note">${esc(cut[0].label || "Stream")}${cut.length > 1 ? " y otros" : ""} se cortó (se cerró la app o falló). Puedes seguir desde donde iba.</small><div class="row" style="gap:8px;margin-top:8px"><button class="btn sm" id="h62r">${I("play", 13)} Reanudar${cut.length > 1 ? " el último" : ""}</button><button class="btn sm ghost" onclick="location.hash='#/misstreams'">Ver todos</button></div></div>`;
      $("#h62r", el).onclick = async () => { try { await post("/api/pc/v62/resume/" + cut[0].id); location.hash = "#/progreso/" + cut[0].id } catch (e) { toast(e.message, 5000) } };
    } catch (e) {}
  };

  /* ================================================================== BUSCAR POR PALABRA */
  R.buscar = async el => {
    el.className = "view"; el.innerHTML = `<h1>Buscar por palabra</h1><div class="sub">Escribe lo que dijeron (una o varias palabras separadas por coma) y te armo clips de esos momentos.</div><div id="v61bs">Cargando…</div>`;
    let jobs = []; try { jobs = (await api("/api/jobs")).filter(j => j.status === "ready") } catch (e) {}
    const box = $("#v61bs", el);
    if (!jobs.length) { box.innerHTML = `<div class="card v61empty">${I("search", 34)}<b>Primero analiza un stream</b></div>`; return }
    const last = LS.get("v61_bj", jobs[0].id);
    box.innerHTML = `<div class="v61card"><span class="v61lab">Stream</span><select class="inp" id="bs_j">${jobs.map(j => `<option value="${j.id}" ${j.id === last ? "selected" : ""}>${esc(j.label || j.id)}</option>`).join("")}</select>
      <span class="v61lab">Palabras</span><div class="inp">${I("search", 18)}<input id="bs_q" placeholder="ej: silla gamer, no puede ser" autocapitalize="off"></div>
      <div class="row" style="margin-top:12px;gap:8px"><select class="inp" id="bs_n" style="width:auto"><option>5</option><option selected>8</option><option>12</option></select><button class="v61go" id="bs_go" style="flex:1">${I("search", 20)}<span>Buscar momentos</span></button></div><div id="bs_o" class="v61note" style="margin-top:10px"></div></div>`;
    const out = $("#bs_o", box);
    $("#bs_go", box).onclick = async () => {
      const jid = $("#bs_j", box).value, q = $("#bs_q", box).value.trim(); if (!q) return toast("Escribe una palabra.", 2500); LS.set("v61_bj", jid); out.textContent = "Buscando…";
      try {
        const r = await post("/api/cazador/search/" + jid, { q, max: +$("#bs_n", box).value || 8 });
        if (!r.hits) { out.textContent = "Nadie dijo eso en este stream."; return }
        out.innerHTML = `<b style="color:var(--ok)">${(r.clips || []).length} momentos encontrados</b> (${r.hits} veces dicho).<div class="row" style="margin-top:10px;gap:8px"><button class="btn" id="bs_rv">${I("bolt", 16)} Revisarlos en la Maratón</button><button class="btn ghost" id="bs_cl">Ver en Clips</button></div>`;
        $("#bs_rv", out).onclick = () => location.hash = "#/maraton/" + jid; $("#bs_cl", out).onclick = () => location.hash = "#/clips/" + jid;
      } catch (e) {
        if (/transcrip/i.test(e.message)) { out.innerHTML = `${esc(e.message)}<div class="row" style="margin-top:10px"><button class="btn" id="bs_tr">Transcribir ahora</button></div>`; $("#bs_tr", out).onclick = async () => { try { await post("/api/cazador/transcribe/" + jid); out.textContent = "Transcribiendo… vuelve a buscar en unos minutos."; toast("Transcribiendo el stream.", 4000) } catch (x) { out.textContent = x.message } } }
        else out.textContent = e.message;
      }
    };
  };

  /* ================================================================== INICIO: tarjeta de revisión y clip del día */
  window.SMX_HOME = async function (el) {
    if (!el) return;
    try {
      const [m, r] = await Promise.all([api("/api/pc/v61/marathon"), api("/api/pc/v61/ranking?days=7").catch(() => null)]);
      const b = r && r.best_day;
      el.innerHTML = `<div class="v61card v61home"><div class="v61h">${I("bolt", 20)}<b>Revisión rápida</b></div>
        <div class="v61hrow"><div class="v61big"><b>${m.pending}</b><span>clips por revisar</span></div><button class="v61go" id="hmg" ${m.pending ? "" : "disabled"}>${I("bolt", 20)}<span>${m.pending ? "Empezar maratón" : "Todo revisado"}</span></button></div>
        ${b ? `<div class="v61mini" data-ed="${esc(b.job)}:${b.i}" style="${b.thumb ? `background-image:linear-gradient(90deg,rgba(7,10,20,.92) 45%,rgba(7,10,20,.4)),url('${esc(b.thumb)}')` : ""}"><span class="v61bd">${I("trophy", 14)} ${r.best_day_is_today ? "Clip del día" : "Mejor clip reciente"}</span><b>${esc(b.title)}</b><small>${esc(b.name)} · nota ${b.score}</small></div>` : ""}</div>`;
      const g = $("#hmg", el); if (g) g.onclick = () => location.hash = "#/maraton";
      const mi = $(".v61mini", el); if (mi) mi.onclick = () => { location.hash = "#/ranking" };
    } catch (e) { el.innerHTML = "" }
  };

  /* ================================================================== DIRECTO: marcador inteligente */
  window.SMX_LIVE = async function (el) {
    if (!el) return;
    try {
      const s = await api("/api/pc/v61/style");
      el.innerHTML = `<div class="v61card" style="margin-top:12px"><div class="v61h">${I("bell", 20)}<b>Marcador inteligente</b></div>${sw("lv_mk", s.marker, "Avisarme de momentos fuertes", "Detecto cuando sube el audio y te pregunto si cortamos")}</div>`;
      $("#lv_mk", el).onchange = e => post("/api/pc/v61/style", { marker: e.target.checked }).then(() => toast(e.target.checked ? "Marcador activado." : "Marcador apagado."));
    } catch (e) {}
  };
  setInterval(() => { for (const [id, fn] of [["v61home", window.SMX_HOME], ["v61live", window.SMX_LIVE], ["v62home", window.SMX_HOME62]]) { const e = document.getElementById(id); if (e && !e.dataset.on) { e.dataset.on = "1"; fn(e) } } }, 600);

  let hintSince = null;
  function hintBanner(h) {
    if (document.getElementById("v61hint")) return; vib([60, 60, 90]);
    const b = document.createElement("div"); b.id = "v61hint"; b.className = "v61hint";
    b.innerHTML = `<div>${I("bolt", 22)}<span><b>¿Cortar ahora?</b><small>Subió mucho el audio (+${h.up} dB)</small></span></div><div class="row" style="gap:6px"><button class="btn sm" id="hc">${I("cut", 14)} Cortar 60 s</button><button class="btn sm ghost" id="hx">Ignorar</button></div>`;
    document.body.appendChild(b); requestAnimationFrame(() => b.classList.add("open"));
    const close = () => { b.classList.remove("open"); setTimeout(() => b.remove(), 250) }; const t = setTimeout(close, 20000);
    $("#hx", b).onclick = () => { clearTimeout(t); close() };
    $("#hc", b).onclick = async () => { clearTimeout(t); close(); try { await api("/api/pc/live/clip?s=60", { method: "POST", json: {} }); toast("Cortando los últimos 60 s…", 3500) } catch (e) { toast(e.message, 4500) } };
  }
  async function pollHint() {
    try { const d = await api("/api/pc/v61/live/hint?since=" + (hintSince || 0)); if (hintSince === null) { hintSince = d.last; return } hintSince = d.last; if (d.on && d.items.length) hintBanner(d.items[d.items.length - 1]) } catch (e) {}
  }

  /* ================================================================== AVISOS (eventos) */
  let evSince = null;
  async function pollEvents() {
    try {
      const d = await api("/api/pc/v61/events?since=" + (evSince || 0)); if (evSince === null) { evSince = d.last; return } evSince = d.last;
      for (const e of d.items) {
        if (e.kind === "pico") continue;                               // el aviso de picos ya lo muestra el marcador
        if (document.visibilityState !== "visible" && apk && apk.notifyUser) { try { apk.notifyUser(e.title, e.text) } catch (x) {} }
        if (e.kind === "analisis" && !location.hash.startsWith("#/maraton")) { const jid = (e.go || "").split("/")[2]; window.SMX_PROMPT_REVIEW(jid || ""); vib(30) }
        else if (document.visibilityState === "visible") { toast(e.title + ": " + e.text, 5000); vib(20) }
      }
    } catch (x) {}
  }
  setTimeout(() => { pollEvents(); pollHint(); setInterval(pollEvents, 5000); setInterval(pollHint, 4000) }, 4000);
})();
