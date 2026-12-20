/* SmClips Móvil v6.4 · menú ordenado, Modo Streamer, Vista tipo feed, Limpieza automática. Si algo falla aquí, el resto sigue igual. */
(function () {
  "use strict";
  const K = window.SMK; if (!K) return;
  const { $, $$, esc, LS, ic, api, toast, S } = K;
  const R = (window.SMX_R = window.SMX_R || {});
  const post = (u, b) => api(u, { json: b || {} });
  const ver = () => (S.info && S.info.version) || "";
  const cur = () => (location.hash || "#/home").replace(/^#\//, "").split("/")[0] || "home";
  const css = document.createElement("style");
  css.textContent = `.mssec{grid-column:1/-1;font-size:11px;font-weight:800;letter-spacing:1px;text-transform:uppercase;color:var(--ac2,#5cc8ff);margin:10px 2px 0;opacity:.9}.mssec:first-child{margin-top:2px}
  .v64sc{display:flex;gap:8px;overflow:auto;margin:10px 0}.v64sc i{flex:0 0 74px;height:104px;border-radius:10px;background:#1b2648 center/cover;border:1px solid #ffffff14}
  .v64st{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:8px 0}.v64st div{background:#ffffff0d;border-radius:12px;padding:10px;text-align:center}.v64st b{display:block;font-size:20px}.v64st small{opacity:.7;font-size:11px}
  #v64fd{position:fixed;inset:0;z-index:90;background:#000;overflow-y:scroll;scroll-snap-type:y mandatory;overscroll-behavior:contain}
  #v64fd .fi{position:relative;height:100dvh;scroll-snap-align:start;display:grid;place-items:center;background:#000}
  #v64fd video{width:100%;height:100%;object-fit:contain;background:#000}
  #v64fd .fx{position:absolute;top:calc(env(safe-area-inset-top) + 12px);left:12px;width:40px;height:40px;border-radius:50%;background:#0008;color:#fff;border:0;display:grid;place-items:center;z-index:3}
  #v64fd .ft{position:absolute;top:calc(env(safe-area-inset-top) + 18px);left:0;right:0;text-align:center;color:#fff;font-weight:700;font-size:13px;text-shadow:0 1px 4px #000;pointer-events:none}
  #v64fd .fr{position:absolute;right:10px;bottom:28%;display:flex;flex-direction:column;gap:20px;align-items:center;color:#fff;font-size:11px;text-shadow:0 1px 3px #000}
  #v64fd .fr button{background:none;border:0;color:#fff;display:flex;flex-direction:column;align-items:center;gap:3px;font-size:11px}
  #v64fd .fb{position:absolute;left:14px;right:80px;bottom:calc(env(safe-area-inset-bottom) + 24px);color:#fff;text-shadow:0 1px 4px #000;pointer-events:none}
  #v64fd .fb b{display:block;font-size:15px}#v64fd .fb span{font-size:13px;opacity:.9}
  #v64fd .fp{position:absolute;inset:0;display:none;place-items:center;color:#fff;pointer-events:none}#v64fd .fi.paused .fp{display:grid}`;
  document.head.appendChild(css);

  /* ---------------- Menú «Más» ordenado por grupos ---------------- */
  const GROUPS = [
    ["Mi panel", [["resumen", "chart", "Mis clips"], ["aprobados", "film", "Aprobados"], ["panel", "key", "Ajustes y estilo"]]],
    ["Crear", [["home", "home", "Inicio"], ["maraton", "bolt", "Maratón"], ["nuevo", "radio", "Streams"], ["edvid", "cut", "Editar mi video"], ["directo", "live", "Directo"], ["clips", "film", "Clips"], ["compila", "film", "Compilación"], ["streamer", "users", "Modo Streamer"]]],
    ["Mis cosas", [["feed", "play", "Vista feed"], ["compartir", "share", "Compartir"], ["misstreams", "film", "Mis streams"], ["cola", "list", "Cola de trabajo"], ["ranking", "star", "Ranking"], ["buscar", "search", "Buscar palabra"]]],
    ["Estilo y publicar", [["estilo", "spark", "Estilo y marca"], ["perfiles", "users", "Perfiles"], ["velocidad", "bolt", "Velocidad"], ["calendario", "cal", "Calendario"], ["redes", "share", "Redes"], ["analiticas", "chart", "Analíticas"], ["agente", "spark", "Agente IA"]]],
    ["Cuenta y ajustes", [["ajustes", "key", "Claves de IA"], ["limpieza", "trash", "Limpieza"], ["espacio", "cpu", "Espacio"], ["cuenta", "user", "Mi cuenta"], ["novedades", "star", "Qué hay de nuevo"], ["soporte", "chat", "Soporte"]]]
  ];
  const closeMore = () => { const m = $("#msheet"); if (!m) return; m.classList.remove("open"); setTimeout(() => m.remove(), 220) };
  window.SMX_MORE = async function () {
    if ($("#msheet")) return closeMore();
    const m = document.createElement("div"); m.id = "msheet";
    m.innerHTML = `<div class="msbg"></div><div class="msbox"><div class="mshd"><i></i></div><div class="msst" id="msst"><span class="dot"></span><span>Revisando…</span></div>
      <div class="msgrid">${GROUPS.map(([t, a]) => `<div class="mssec">${t}</div>` + a.map(([id, i, n]) => `<button data-mo="${id}" class="${cur() === id ? "on" : ""}">${ic(i, 24)}<span>${n}</span></button>`).join("")).join("")}</div>
      <div class="msft">SmClips ${esc(ver())} · by Neymar cp</div></div>`;
    document.body.appendChild(m); requestAnimationFrame(() => m.classList.add("open"));
    m.querySelector(".msbg").onclick = closeMore; m.querySelector(".mshd").onclick = closeMore;
    $$("[data-mo]", m).forEach(b => b.onclick = () => { const id = b.dataset.mo; closeMore(); location.hash = "#/" + id });
    try { const h = await api("/api/pc/health"), bad = (h.checks || []).filter(x => !x.ok), st = $("#msst", m); if (st) { st.querySelector(".dot").className = "dot" + (bad.length ? " bad" : ""); st.querySelector("span:last-child").textContent = bad.length ? "Algo necesita atención: " + bad[0].label : "Todo en orden" } } catch (e) {}
  };
  window.SMX_CLOSE = closeMore;

  /* ---------------- Editar mi video (subida manual, con layout elegido) ---------------- */
  R.edvid = el => {
    el.className = "view";
    const LAYS = [["soloblur", "Solo cámara · blur"], ["solonegro", "Solo cámara · negro"], ["split", "Cámara + gameplay"], ["duo", "Podcast · dos personas"]];
    let lay = LS.get("edvid_lay", "soloblur"), files = [];
    el.innerHTML = `<h1>Editar mi video</h1><div class="sub">Sube uno o varios videos y edítalos aquí, con el diseño que elijas. No se buscan clips: se edita el video completo.</div>
    <div class="card"><span class="lab">¿Cómo quieres el video?</span><div class="row" id="ev_lay" style="margin-top:8px">${LAYS.map(([k, t]) => `<span class="chip" data-lay="${k}">${t}</span>`).join("")}</div></div>
    <div class="drop" id="ev_drop" style="margin-top:14px"><div class="ci">${ic("up", 30)}</div><div style="font-size:20px;font-weight:800;color:var(--tx)" id="ev_t">Arrastra aquí tu(s) video(s)</div><div id="ev_s">o haz clic para elegirlos (puedes elegir varios a la vez)</div><input type="file" id="ev_f" accept="video/*" multiple hidden></div>
    <div id="ev_err" style="color:var(--bad);margin-top:10px"></div><button class="btn" id="ev_go" style="margin-top:14px;font-size:16px;padding:15px;width:100%">${ic("play", 16)} Editar</button>`;
    const mark = () => $$("#ev_lay .chip", el).forEach(c => c.classList.toggle("s", c.dataset.lay === lay));
    mark(); $$("#ev_lay .chip", el).forEach(c => c.onclick = () => { lay = c.dataset.lay; LS.set("edvid_lay", lay); mark() });
    const drop = $("#ev_drop", el), fi = $("#ev_f", el);
    const setFiles = fs => { files = [...fs]; $("#ev_t", el).textContent = files.length ? (files.length === 1 ? files[0].name : files.length + " videos elegidos") : "Arrastra aquí tu(s) video(s)"; $("#ev_s", el).textContent = files.length ? "Listo para editar" : "o haz clic para elegirlos (puedes elegir varios a la vez)" };
    drop.onclick = () => fi.click(); fi.onchange = () => setFiles(fi.files);
    ["dragenter", "dragover"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add("over") }));
    ["dragleave", "drop"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove("over") }));
    drop.addEventListener("drop", e => { if (e.dataTransfer.files.length) setFiles(e.dataTransfer.files) });
    $("#ev_go", el).onclick = async () => {
      const err = $("#ev_err", el); err.textContent = "";
      if (!files.length) { err.textContent = "Elige al menos un video."; return }
      const btn = $("#ev_go", el); btn.disabled = true; const old = btn.innerHTML;
      let okCount = 0, lastId = null;
      for (const f of files) {
        const fd = new FormData(); fd.append("file", f); fd.append("manual", "1"); fd.append("n_clips", "1"); fd.append("clip_len", "40"); fd.append("settings", JSON.stringify({ layout: lay }));
        try {
          btn.textContent = "Subiendo " + (f.name.length > 22 ? f.name.slice(0, 20) + "…" : f.name) + "…";
          const d = await new Promise((res, rej) => { const x = new XMLHttpRequest(); x.open("POST", "/api/analyze"); x.upload.onprogress = e => { if (e.lengthComputable) btn.textContent = "Subiendo… " + Math.round(e.loaded / e.total * 100) + "%" }; x.onload = () => { let j = {}; try { j = JSON.parse(x.responseText) } catch (e) {} x.status < 300 ? res(j) : rej(new Error(j.error || "Error " + x.status)) }; x.onerror = () => rej(new Error("No se pudo subir " + f.name)); x.send(fd) });
          if (d && d.error) { toast(f.name + ": " + d.error, 5000); continue }
          okCount++; lastId = d.id;
        } catch (e) { toast(f.name + ": " + e.message, 5000) }
      }
      btn.disabled = false; btn.innerHTML = old;
      if (!okCount) return;
      if (okCount === 1) { location.hash = "#/progreso/" + lastId; return }
      toast("Se mandaron " + okCount + " video(s) a editar.", 4000); location.hash = "#/misstreams";
    };
  };

  /* ---------------- Modo Streamer ---------------- */
  R.streamer = async (el, arg) => {
    el.className = "view"; el.innerHTML = `<h1>Modo Streamer</h1><div class="sub">Un panel por cada streamer: lo último que sacó, cuántos clips esperan tu revisión y atajos para trabajarlo.</div><div id="v64s">Cargando…</div>`;
    let d; try { d = await api("/api/pc/v64/streamers") } catch (e) { $("#v64s", el).textContent = e.message; return }
    let L = d.items || []; if (arg) L = L.filter(x => x.slug === arg);
    const box = $("#v64s", el);
    if (!L.length) { box.innerHTML = `<div class="card"><b>Todavía no hay streamers</b><div class="sub">Analiza un stream y aquí aparece su panel.</div><button class="btn" onclick="location.hash='#/nuevo'">Nuevo stream</button></div>`; return }
    box.innerHTML = L.map(s => `<div class="card" style="margin-bottom:12px"><b style="font-size:17px">${esc(s.name)}</b>
      <div class="v64st"><div><b>${s.pending}</b><small>por revisar</small></div><div><b>${s.exported}</b><small>exportados</small></div><div><b>${s.streams}</b><small>streams</small></div></div>
      <div class="v64sc">${s.clips.map(c => `<i style="background-image:url('${esc(c.thumb)}')" data-ed="${esc(c.job)}:${c.i}" title="${esc(c.title)}"></i>`).join("") || '<div class="sub">Sin clips todavía.</div>'}</div>
      <div class="row" style="gap:8px;flex-wrap:wrap"><button class="btn" data-rv="${esc(s.slug)}" ${s.pending ? "" : "disabled"}>${ic("bolt", 15)} Revisar sus clips</button><button class="btn ghost" data-nw="${esc(s.name)}">${ic("plus", 15)} Nuevo stream</button><button class="btn ghost" onclick="location.hash='#/estilo'">${ic("spark", 15)} Su estilo</button></div></div>`).join("");
    $$("[data-rv]", box).forEach(b => b.onclick = () => location.hash = "#/maraton/s:" + b.dataset.rv);
    $$("[data-nw]", box).forEach(b => b.onclick = () => { LS.set("v64_streamer", b.dataset.nw); location.hash = "#/nuevo" });
    $$("[data-ed]", box).forEach(b => b.onclick = () => { const [j, i] = b.dataset.ed.split(":"); location.href = `/static/capcut.html?j=${encodeURIComponent(j)}&i=${i}&ret=${encodeURIComponent("/#/streamer")}` });
  };

  /* ---------------- Vista tipo feed ---------------- */
  R.feed = async el => {
    el.className = "view"; el.innerHTML = `<h1>Vista feed</h1><div class="sub">Cargando tus clips…</div>`;
    let d; try { d = await api("/api/pc/v61/shareables") } catch (e) { el.innerHTML = `<h1>Vista feed</h1><div class="card">${esc(e.message)}</div>`; return }
    const items = d.items || [];
    if (!items.length) { el.innerHTML = `<h1>Vista feed</h1><div class="card"><b>Aún no hay clips exportados</b><div class="sub">Exporta algunos clips y aquí los ves deslizando como en TikTok.</div><button class="btn" onclick="location.hash='#/maraton'">Ir a la Maratón</button></div>`; return }
    el.innerHTML = `<h1>Vista feed</h1><div class="sub">Abriendo…</div>`;
    const o = document.createElement("div"); o.id = "v64fd";
    const heart = '<svg width="34" height="34" viewBox="0 0 24 24" fill="#fff"><path d="M12 21s-8-5.2-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 10c0 5.8-8 11-8 11z"/></svg>', bub = '<svg width="34" height="34" viewBox="0 0 24 24" fill="#fff"><path d="M4 5h16v11H9l-5 4z"/></svg>', shr = '<svg width="34" height="34" viewBox="0 0 24 24" fill="#fff"><path d="M14 4l7 7-7 7v-4c-6 0-9 2-11 5 1-6 4-10 11-10z"/></svg>';
    o.innerHTML = `<button class="fx" id="v64x">${ic("x", 22)}</button>` + items.map((it, k) => `<div class="fi" data-k="${k}"><video src="${esc(it.url)}" loop playsinline preload="${k < 2 ? "auto" : "none"}" poster="${esc(it.thumb || "")}"></video><div class="ft">Para ti</div>
      <div class="fr"><button>${heart}<span>${it.score ? it.score * 120 : "12,4 mil"}</span></button><button>${bub}<span>318</span></button><button data-sh="${k}">${shr}<span>Compartir</span></button></div>
      <div class="fb"><b>@${esc(String(it.name || "tu_canal").replace(/\s+/g, "").toLowerCase())}</b><span>${esc(it.title)}</span></div><div class="fp">${ic("play", 60)}</div></div>`).join("");
    document.body.appendChild(o);
    const vids = $$("video", o), close = () => { vids.forEach(v => { try { v.pause(); v.removeAttribute("src"); v.load() } catch (e) {} }); o.remove(); removeEventListener("hashchange", hc); if (cur() === "feed") location.hash = "#/clips" };
    const hc = () => { if (cur() !== "feed") close() }; addEventListener("hashchange", hc);
    const io = new IntersectionObserver(es => es.forEach(e => { const v = e.target.querySelector("video"), k = +e.target.dataset.k; if (e.isIntersecting && e.intersectionRatio > .6) { v.preload = "auto"; v.play().catch(() => {}); const nx = vids[k + 1]; if (nx) nx.preload = "auto" } else { v.pause() } }), { root: o, threshold: [0, .6, 1] });
    $$(".fi", o).forEach(f => { io.observe(f); f.onclick = e => { if (e.target.closest("button")) return; const v = f.querySelector("video"); if (v.paused) { v.play(); f.classList.remove("paused") } else { v.pause(); f.classList.add("paused") } } });
    $("#v64x", o).onclick = close;
    $$("[data-sh]", o).forEach(b => b.onclick = async e => { e.stopPropagation(); const it = items[+b.dataset.sh]; try { const bl = await (await fetch(it.url)).blob(), f = new File([bl], "clip.mp4", { type: "video/mp4" }); if (navigator.canShare && navigator.canShare({ files: [f] })) { await navigator.share({ files: [f], title: it.title, text: it.caption || it.title }); return } } catch (x) { if (x && x.name === "AbortError") return } const a = document.createElement("a"); a.href = it.url + "?dl=1"; a.download = ""; document.body.appendChild(a); a.click(); a.remove() });
  };

  /* ---------------- Limpieza automática y ajustes de v6.4 ---------------- */
  R.limpieza = async el => {
    el.className = "view"; el.innerHTML = `<h1>Limpieza y ajustes</h1><div class="sub">La app borra sola lo que ya no sirve para que el celular no se llene. Tus favoritos y los clips publicados no se tocan.</div><div id="v64l">Cargando…</div>`;
    let d; try { d = await api("/api/pc/v64/cfg") } catch (e) { $("#v64l", el).textContent = e.message; return }
    const c = d.cfg, p = d.preview || {}, box = $("#v64l", el), opt = (a, v) => a.map(([x, n]) => `<option value="${x}" ${+x === +v ? "selected" : ""}>${n}</option>`).join("");
    box.innerHTML = `<div class="card"><label style="display:flex;gap:10px;align-items:center"><input type="checkbox" id="l_on" ${c.clean_on ? "checked" : ""}><span><b>Limpieza automática</b><br><small style="opacity:.7">Se revisa cada 6 horas mientras la app esté abierta.</small></span></label>
      <span class="lab" style="display:block;margin-top:14px">Borrar errores y archivos de prueba con más de…</span><select class="inp" id="l_lg">${opt([[0, "Nunca"], [3, "3 días"], [7, "7 días"], [14, "14 días"]], c.logs_days)}</select>
      <span class="lab" style="display:block;margin-top:12px">Borrar clips exportados con más de…</span><select class="inp" id="l_cl">${opt([[0, "Nunca"], [7, "7 días"], [14, "14 días"], [30, "30 días"], [60, "60 días"]], c.clips_days)}</select>
      <span class="lab" style="display:block;margin-top:12px">Borrar el video bajado de streams con más de… (se vuelve a bajar si lo necesitas)</span><select class="inp" id="l_vd">${opt([[0, "Nunca"], [7, "7 días"], [14, "14 días"], [30, "30 días"]], c.vod_days)}</select>
      <div id="l_pv" style="margin-top:12px;opacity:.8;font-size:13.5px"></div>
      <div class="row" style="gap:8px;margin-top:12px"><button class="btn" id="l_sv">Guardar</button><button class="btn ghost" id="l_go">${ic("trash", 14)} Limpiar ahora</button></div></div>
      <div class="card" style="margin-top:12px"><label style="display:flex;gap:10px;align-items:center"><input type="checkbox" id="l_re" ${c.reaction ? "checked" : ""}><span><b>Reacción automática</b><br><small style="opacity:.7">Al analizar, cada clip empieza justo donde está la reacción (grito, risa o susto), sin segundos de espera antes.</small></span></label><div class="row" style="margin-top:10px"><button class="btn" id="l_sr">Guardar</button></div></div>`;
    const pv = x => $("#l_pv", box).textContent = (x.logs || x.clips || x.vods) ? `Ahora mismo se liberarían unos ${x.freed_mb} MB (${x.logs} archivos de prueba, ${x.clips} clips, ${x.vods} videos).` : "Ahora mismo no hay nada que limpiar con esos tiempos.";
    pv(p);
    const val = () => ({ clean_on: $("#l_on", box).checked, logs_days: +$("#l_lg", box).value, clips_days: +$("#l_cl", box).value, vod_days: +$("#l_vd", box).value });
    $("#l_sv", box).onclick = async () => { await post("/api/pc/v64/cfg", val()); const n = await api("/api/pc/v64/cfg"); pv(n.preview); toast("Guardado.") };
    $("#l_sr", box).onclick = async () => { await post("/api/pc/v64/cfg", { reaction: $("#l_re", box).checked }); toast("Guardado.") };
    $("#l_go", box).onclick = async () => { if (!confirm("Se borrará lo que supere esos tiempos (favoritos y publicados se respetan). ¿Seguro?")) return; await post("/api/pc/v64/cfg", val()); try { const r = await post("/api/pc/v64/cleanup"); toast(`Listo: se liberaron ${r.freed_mb} MB.`, 5000); pv({ freed_mb: 0, logs: 0, clips: 0, vods: 0 }) } catch (e) { toast(e.message, 5000) } };
  };
})();
