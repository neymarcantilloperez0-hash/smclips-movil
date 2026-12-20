/* SmClips Móvil v6.5 · COMPILACIÓN: los mejores momentos pegados en un solo video (1-2 min), cortes secos, sin pausas. */
(function () {
  "use strict";
  const K = window.SMK; if (!K) return;
  const { $, $$, esc, LS, ic, api, toast } = K;
  const R = (window.SMX_R = window.SMX_R || {});
  const post = (u, b) => api(u, { json: b || {} });
  // Guardar en la galería lo hace el SERVIDOR (copia a Descargas y avisa a Android): no depende de la APK ni del gestor de descargas.
  const guardar = async (jid, cid, what, label) => {
    toast("Guardando " + (label || "") + "…", 4000);
    try {
      const r = await post(`/api/pc/v65/compila/${jid}/${cid}/guardar`, { what });
      toast("✅ Guardado en la galería (DCIM) (" + r.saved.length + (r.saved.length === 1 ? " video" : " videos") + "): " + r.saved.slice(0, 2).join(", ") + (r.saved.length > 2 ? "…" : "") + ". Búscalo en tu galería, álbum «DCIM» o «Cámara».", 12000);
      return true;
    } catch (e) { toast(e.message, 9000); return false }
  };
  window.__cpGuardar = guardar;
  if (!window.__cpDl) {
    window.__cpDl = 1;
    document.addEventListener("click", e => {
      const a = e.target.closest && e.target.closest("a[download][href*='/api/pc/v65/']");
      if (!a) return;
      const m = a.getAttribute("href").match(/compila\/([0-9a-f]{12})\/([0-9a-f]+)\/(file|corte\/(\d+))/);
      if (!m) return;
      e.preventDefault(); e.stopPropagation();
      guardar(m[1], m[2], m[4] != null ? +m[4] : "file", m[4] != null ? "corte " + (+m[4] + 1) : "video");
    }, true);
  }
  const css = document.createElement("style");
  css.textContent = `.cpt{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}.cpt button{border:1px solid #ffffff22;background:#ffffff0d;color:inherit;border-radius:999px;padding:8px 14px;font-weight:700}.cpt button.on{background:linear-gradient(135deg,#7a5cff,#2f9bff);border-color:transparent;color:#fff}
  .cpsum{display:flex;justify-content:space-between;align-items:center;gap:8px;margin:6px 0 10px;font-weight:800;font-size:15px}.cpsum small{opacity:.7;font-weight:600}
  .cprow{display:flex;gap:10px;align-items:center;background:#ffffff0a;border:1px solid #ffffff12;border-radius:14px;padding:8px;margin-bottom:8px}
  .cprow .th{flex:0 0 46px;height:64px;border-radius:9px;background:#1b2648 center/cover;position:relative}.cprow .th b{position:absolute;left:3px;top:3px;background:#000a;border-radius:6px;padding:0 5px;font-size:11px}
  .cprow .tx{flex:1;min-width:0}.cprow .tx b{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:14px}.cprow .tx span{font-size:12px;opacity:.75}
  .cprow .bt{display:flex;gap:4px}.cprow .bt button{width:36px;height:36px;border-radius:10px;border:0;background:#ffffff14;color:inherit;font-size:15px}
  .cped{background:#0d1530;border:1px solid #ffffff1c;border-radius:14px;padding:10px;margin:-2px 0 10px}.cped video{width:100%;max-height:220px;background:#000;border-radius:10px}
  .cped .g{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px}.cped .g div{background:#ffffff0d;border-radius:10px;padding:6px;text-align:center}.cped .g small{display:block;opacity:.7;font-size:11px}
  .cped .g button{margin:2px;border:0;border-radius:8px;background:#ffffff1a;color:inherit;padding:7px 11px;font-weight:700}
  .cpadd{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:8px}.cpadd .c{border-radius:10px;height:110px;background:#1b2648 center/cover;position:relative;border:1px solid #ffffff14}.cpadd .c span{position:absolute;left:4px;right:4px;bottom:4px;font-size:11px;background:#000b;border-radius:6px;padding:2px 5px}
  .cpcut{background:#ffffff0a;border:1px solid #ffffff12;border-radius:12px;padding:8px;margin-top:8px}.cpcut video{width:100%;max-height:200px;background:#000;border-radius:8px;margin:6px 0}
  .cpvid{width:100%;max-height:60vh;background:#000;border-radius:12px}`;
  document.head.appendChild(css);

  const fm = s => { s = Math.max(0, Math.round(s)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0") };
  const fm1 = s => { s = Math.max(0, s); const m = Math.floor(s / 60), r = s - m * 60; return m + ":" + (r < 10 ? "0" : "") + r.toFixed(1) };
  const LAYS = [["entero", "Cuadro completo, sin zoom ni recorte (como tu ejemplo)"], ["solonegro", "Solo cámara recortada · franja con negro"], ["soloblur", "Solo cámara recortada · fondo difuminado"], ["split", "Cámara + gameplay"], ["auto", "Automático (IA)"]];

  R.compila = async (el, jid) => {
    const jobs = await api("/api/jobs").catch(() => []);
    const ready = jobs.filter(j => j.status === "ready");
    if (!jid) {
      el.innerHTML = `<h1>Compilación</h1><div class="sub">Elige el stream del que quieres sacar los mejores momentos.</div>` +
        (ready.length ? ready.map(j => `<div class="card" style="margin-bottom:8px;cursor:pointer" data-j="${j.id}"><b>${esc(j.label || "Stream")}</b><div class="sub" style="margin:2px 0 0">${j.clips} clips detectados</div></div>`).join("") : `<div class="card"><div class="sub" style="margin:0">Todavía no hay streams analizados.</div><button class="btn" style="margin-top:10px" onclick="location.hash='#/nuevo'">${ic("plus")} Nuevo stream</button></div>`);
      $$("[data-j]", el).forEach(c => c.onclick = () => { location.hash = "#/compila/" + c.dataset.j });
      return;
    }
    const job = await api("/api/job/" + jid);
    const key = "comp_" + jid;
    let st = LS.get(key, null) || { segs: null, target: 90, layout: "entero", caps: true };
    if (st.v !== 2) { st.v = 2; st.layout = "entero"; LS.set(key, st) }      // v2: sin zoom, cuadro completo
    let open = -1, adding = false, active = null, timer = 0, preview = null;
    const clipsById = {}; (job.clips || []).forEach(c => clipsById[c.i] = c);
    const save = () => LS.set(key, st);
    const total = () => (st.segs || []).reduce((a, s) => a + (s.end - s.start), 0);
    async function suggest(target) {
      try {
        const r = await api(`/api/pc/v65/compila/${jid}/sugerir?target=${target}`);
        st.segs = r.segments.map(s => ({ i: s.i, start: s.start, end: s.end, title: s.title })); st.target = target; save();
      } catch (e) { toast(e.message, 4000) }
    }
    if (!st.segs) await suggest(st.target);
    const items = await api(`/api/pc/v65/compila/${jid}`).then(r => r.items).catch(() => []);
    active = items.find(r => r.status === "queued" || r.status === "running") || null;

    function stopPrev() { if (preview) { preview.stop && preview.stop(); preview = null } }
    function paint() {
      stopPrev();
      const segs = st.segs || [], tot = total();
      const busy = !!active;
      el.innerHTML = `<h1>Compilación</h1><div class="sub">${esc(job.label || "Stream")} · los mejores momentos pegados en un solo video, sin pausas ni transiciones.</div>
      <div class="card"><b>¿Cuánto debe durar?</b><div class="cpt" id="cpt">${[[60, "1 min"], [90, "1:30"], [120, "2 min"], [180, "3 min"]].map(([v, n]) => `<button data-t="${v}" class="${st.target === v ? "on" : ""}">${n}</button>`).join("")}</div>
        <div class="sub" style="margin:0">Al tocar una duración, SmClips vuelve a escoger los mejores momentos (se pierde lo que cambiaste).</div></div>
      <div class="cpsum" style="margin-top:12px"><span>${segs.length} cortes · ${fm(tot)}</span><small>${tot > 135 ? "Más de 2 min" : tot < 55 ? "Menos de 1 min" : "Duración ideal"}</small></div>
      <div id="cplist">${segs.map((s, k) => rowHtml(s, k)).join("") || `<div class="card"><div class="sub" style="margin:0">No hay cortes. Agrega uno abajo.</div></div>`}</div>
      <div class="row" style="gap:8px;margin:6px 0 14px"><button class="btn ghost" id="cpadd" style="flex:1">${ic("plus", 16)} Agregar corte</button></div>
      <div id="cpaddbox"></div>
      <div class="card"><b>Cómo se ve</b>
        <label class="lab" style="margin-top:8px">Diseño</label><select id="cplay" class="inp" style="width:100%;padding:10px">${LAYS.map(([v, n]) => `<option value="${v}" ${st.layout === v ? "selected" : ""}>${esc(n)}</option>`).join("")}</select>
        <label style="display:flex;gap:10px;align-items:center;margin-top:12px"><input type="checkbox" id="cpcap" ${st.caps ? "checked" : ""}> Subtítulos palabra por palabra</label>
        <div class="sub" style="margin:8px 0 0">Los logos y la marca del streamer salen solos si ya los configuraste en «Estilo y marca» / «Perfiles».</div></div>
      <div id="cpact" style="margin-top:14px"></div>
      <div id="cplist2" style="margin-top:18px"></div>`;
      $$("#cpt button", el).forEach(b => b.onclick = async () => { if (busy) return; b.textContent = "…"; await suggest(+b.dataset.t); open = -1; paint() });
      $("#cplay", el).onchange = e => { st.layout = e.target.value; save() };
      $("#cpcap", el).onchange = e => { st.caps = e.target.checked; save() };
      $("#cpadd", el).onclick = () => { adding = !adding; paintAdd() };
      bindRows(); paintAdd(); paintAct(); paintList();
    }
    function rowHtml(s, k) {
      const c = clipsById[s.i] || {};
      return `<div class="cprow" data-k="${k}"><div class="th" style="background-image:url('/api/pc/v64/thumb/${jid}/${s.i}')"><b>${k + 1}</b></div>
        <div class="tx"><b>${esc(s.title || c.title || "Momento")}</b><span>${fm1(s.start)} a ${fm1(s.end)} · ${Math.round(s.end - s.start)} s</span></div>
        <div class="bt"><button data-a="up" title="Subir">${ic("up", 16)}</button><button data-a="dn" title="Bajar" style="transform:rotate(180deg)">${ic("up", 16)}</button><button data-a="ed" title="Ajustar inicio y final">${ic("cut", 16)}</button><button data-a="rm" title="Quitar">${ic("x", 16)}</button></div></div>` + (open === k ? editHtml(s, k) : "");
    }
    function editHtml(s, k) {
      return `<div class="cped" data-ek="${k}"><video controlslist="nodownload noremoteplayback" disablepictureinpicture id="cpv" src="/vod/${jid}" playsinline controls preload="auto"></video>
        <div class="g"><div><small>Empieza (${fm1(s.start)})</small><button data-d="s-1">−1 s</button><button data-d="s-.5">−.5</button><button data-d="s+.5">+.5</button><button data-d="s+1">+1 s</button></div>
        <div><small>Termina (${fm1(s.end)})</small><button data-d="e-1">−1 s</button><button data-d="e-.5">−.5</button><button data-d="e+.5">+.5</button><button data-d="e+1">+1 s</button></div></div>
        <div class="row" style="gap:6px;margin-top:8px"><button class="btn sm" id="cpplay" style="flex:1">Ver este corte</button><button class="btn sm ghost" id="cpmk1" title="Pon el inicio donde está el video ahora">Inicio aquí</button><button class="btn sm ghost" id="cpmk2" title="Pon el final donde está el video ahora">Final aquí</button></div>
        <div class="sub" style="margin:8px 0 0">Consejo: termina el corte justo cuando acaba la risa para que el siguiente entre de una.</div></div>`;
    }
    function bindRows() {
      $$(".cprow .bt button", el).forEach(b => b.onclick = () => {
        const k = +b.closest(".cprow").dataset.k, a = b.dataset.a, s = st.segs;
        if (a === "rm") { s.splice(k, 1); open = -1 } else if (a === "up" && k > 0) { [s[k - 1], s[k]] = [s[k], s[k - 1]]; open = -1 } else if (a === "dn" && k < s.length - 1) { [s[k + 1], s[k]] = [s[k], s[k + 1]]; open = -1 } else if (a === "ed") open = open === k ? -1 : k;
        save(); paint();
      });
      const ed = $(".cped", el); if (!ed) return;
      const k = +ed.dataset.ek, s = st.segs[k], v = $("#cpv", ed), dur = job.meta && job.meta.duration || 86400;
      const upd = () => { s.start = Math.max(0, Math.min(s.start, s.end - 1.5)); s.end = Math.min(dur, Math.max(s.end, s.start + 1.5)); save() };
      let stop = null;
      const play = () => { v.currentTime = s.start; v.play().catch(() => {}); const iv = setInterval(() => { if (v.currentTime >= s.end - 0.05) { v.pause(); clearInterval(iv) } }, 80); stop = () => clearInterval(iv); preview = { stop: () => { stop && stop(); try { v.pause() } catch (e) {} } } };
      v.addEventListener("loadedmetadata", () => { v.currentTime = s.start });
      $$("[data-d]", ed).forEach(b => b.onclick = () => { const w = b.dataset.d[0], d = parseFloat(b.dataset.d.slice(1)); if (w === "s") s.start += d; else s.end += d; upd(); open = k; const pos = w === "s" ? s.start : Math.max(s.start, s.end - 1.2); paintKeep(); const vv = $("#cpv"); if (vv) { vv.currentTime = pos; vv.play().catch(() => {}); setTimeout(() => { try { vv.pause() } catch (e) {} }, w === "s" ? 1200 : 1300) } });
      $("#cpplay", ed).onclick = play;
      $("#cpmk1", ed).onclick = () => { s.start = v.currentTime; upd(); paintKeep() };
      $("#cpmk2", ed).onclick = () => { s.end = v.currentTime; upd(); paintKeep() };
    }
    function paintKeep() { const y = el.scrollTop || window.scrollY; paint(); try { el.scrollTop = y; window.scrollTo(0, y) } catch (e) {} }
    function paintAdd() {
      const box = $("#cpaddbox", el); if (!box) return;
      if (!adding) { box.innerHTML = ""; return }
      const used = new Set((st.segs || []).map(s => s.i));
      const rest = (job.clips || []).filter(c => !used.has(c.i)).sort((a, b) => (b.intensity || 0) - (a.intensity || 0)).slice(0, 24);
      box.innerHTML = `<div class="card" style="margin-bottom:14px"><b>Agregar un momento detectado</b><div class="cpadd">${rest.map(c => `<div class="c" data-ci="${c.i}" style="background-image:url('/api/pc/v64/thumb/${jid}/${c.i}')"><span>${fm(c.end - c.start)} · ${esc((c.title || "").slice(0, 22))}</span></div>`).join("") || `<div class="sub">Ya usaste todos.</div>`}</div>
        <div style="height:12px"></div><b>O corta uno tú</b><div class="sub" style="margin:2px 0 8px">Busca el momento en el video, toca «Inicio aquí» y «Final aquí».</div>
        <video controlslist="nodownload noremoteplayback" disablepictureinpicture id="cpmv" src="/vod/${jid}" playsinline controls preload="metadata" class="cpvid"></video>
        <div class="row" style="gap:6px;margin-top:8px"><button class="btn sm ghost" id="cpm1" style="flex:1">Inicio aquí <b id="cpm1t">–</b></button><button class="btn sm ghost" id="cpm2" style="flex:1">Final aquí <b id="cpm2t">–</b></button></div>
        <button class="btn" id="cpmadd" style="width:100%;margin-top:8px">Agregar este corte</button></div>`;
      $$("[data-ci]", box).forEach(c => c.onclick = () => { const cc = clipsById[+c.dataset.ci]; st.segs.push({ i: cc.i, start: cc.start, end: Math.min(cc.end, cc.start + 16), title: cc.title }); save(); adding = false; toast("Corte agregado al final"); paint() });
      const v = $("#cpmv", box); let a = null, b = null;
      $("#cpm1", box).onclick = () => { a = v.currentTime; $("#cpm1t", box).textContent = fm1(a) };
      $("#cpm2", box).onclick = () => { b = v.currentTime; $("#cpm2t", box).textContent = fm1(b) };
      $("#cpmadd", box).onclick = () => {
        if (a == null || b == null || b - a < 1.5) return toast("Marca inicio y final (mínimo 1.5 s).", 4000);
        let best = (job.clips || [])[0], bd = 1e9; (job.clips || []).forEach(c => { const d = Math.abs(((c.start + c.end) / 2) - a); if (d < bd) { bd = d; best = c } });
        st.segs.push({ i: best ? best.i : 0, start: a, end: b, title: "Corte mío" }); save(); adding = false; toast("Corte agregado al final"); paint();
      };
    }
    function paintAct() {
      const box = $("#cpact", el); if (!box) return;
      if (active && (active.status === "queued" || active.status === "running")) {
        box.innerHTML = `<div class="card"><b>Armando tu compilación…</b><div class="sub" style="margin:6px 0">${esc(active.stage || "")}</div><div class="bar"><i style="width:${active.progress || 0}%"></i></div>
          <div class="row" style="margin-top:10px"><button class="btn ghost red sm" id="cpcancel">Cancelar</button></div><div class="sub" style="margin:8px 0 0">Puedes salir de esta pantalla; sigue armándose.</div></div>`;
        $("#cpcancel", box).onclick = async () => { await post(`/api/pc/v65/compila/${jid}/${active.id}/cancel`).catch(() => {}); toast("Cancelando…") };
        clearInterval(timer); timer = setInterval(poll, 1800); return;
      }
      box.innerHTML = `<button class="btn" id="cpgo" style="width:100%;padding:14px;background:linear-gradient(135deg,#7a5cff,#2f9bff);color:#fff;border:0;font-size:16px">${ic("film", 18)} Armar compilación (${fm(total())})</button>
        <button class="btn ghost" id="cpsl" style="width:100%;padding:12px;margin-top:8px">${ic("cut", 16)} Cortes sueltos (${(st.segs || []).length}) · para otro editor</button>
        <div class="sub" style="margin:6px 0 0">Cada corte sale como su propio video, con el diseño y subtítulos de arriba. Quita los subtítulos si los vas a poner en otro editor.</div>`;
      const go = async kind => {
        if (!(st.segs || []).length) return toast("Agrega al menos un corte.");
        try {
          const r = await post(`/api/pc/v65/compila/${jid}`, { segments: st.segs, layout: st.layout, captions: st.caps, name: "", kind });
          active = { id: r.id, status: "queued", progress: 0, stage: "En cola…" }; paintAct(); poll();
        } catch (e) { toast(e.message, 6000) }
      };
      $("#cpgo", box).onclick = () => go("comp");
      $("#cpsl", box).onclick = () => go("cortes");
    }
    async function poll() {
      if (!$("#cpact")) { clearInterval(timer); return }
      if (!active) return;
      try {
        const r = await api(`/api/pc/v65/compila/${jid}/${active.id}`); active = r;
        if (r.status === "done") { clearInterval(timer); active = null; toast("¡Compilación lista!", 3000); items.unshift(r); paintAct(); paintList(); return }
        if (r.status === "error" || r.status === "cancelled") { clearInterval(timer); toast(r.status === "error" ? (r.error || "Error") : "Cancelada", 6000); active = null; items.splice(0, items.length, ...(await api(`/api/pc/v65/compila/${jid}`).then(x => x.items))); paintAct(); paintList(); return }
        paintAct();
      } catch (e) {}
    }
    function galHtml(r) {
      const g = r.gallery; if (!g) return "";
      return g.ok ? `<div style="margin:6px 0;color:#5be38b;font-weight:700">✅ Ya quedó en tu galería (DCIM)</div>` : `<div style="margin:6px 0;color:var(--bad)">${esc(g.msg || "No se pudo guardar en la galería")}</div>`;
    }
    function cutsHtml(r) {
      const parts = r.parts || [], and = true;
      return `<div class="card" style="margin-bottom:10px" data-r="${r.id}"><div style="display:flex;justify-content:space-between;gap:8px"><b>${esc(r.name)}</b><span class="sub" style="margin:0">${parts.length} cortes sueltos</span></div>
        <div class="sub" style="margin:4px 0 0">Cada corte es un video aparte, listo para llevarlo a otro editor.</div>${galHtml(r)}
        ${and ? `<button class="btn" data-pall="${r.id}" style="width:100%;margin-top:8px">Guardar todos en la galería</button>` : ""}
        ${parts.map(p => `<div class="cpcut"><b>${p.k + 1}. ${esc(p.title || "Corte")}</b> <span class="sub" style="margin:0">· ${Math.round(p.dur)} s</span>
          ${p.ok ? `<video controlslist="nodownload noremoteplayback" disablepictureinpicture src="/api/pc/v65/compila/${jid}/${r.id}/corte/${p.k}#t=0.1" controls playsinline preload="metadata"></video>
          <div class="row" style="gap:8px;flex-wrap:wrap"><a class="btn" href="/api/pc/v65/compila/${jid}/${r.id}/corte/${p.k}?download=1" download style="flex:1;text-align:center">Descargar</a>${and ? `<button class="btn" data-pshare="${r.id}:${p.k}" style="flex:1">Guardar en galería</button>` : ""}</div>` : `<div style="color:var(--bad);margin:6px 0">Este corte ya no está guardado.</div>`}</div>`).join("")}
        <div class="row" style="gap:8px;margin-top:10px"><button class="btn ghost" data-use="${r.id}">Cambiar cortes</button><button class="btn ghost red" data-del="${r.id}">Borrar</button></div></div>`;
    }
    function paintList() {
      const box = $("#cplist2", el); if (!box) return;
      const done = items.filter(r => r.status === "done" || r.status === "error");
      if (!done.length) { box.innerHTML = ""; return }
      box.innerHTML = `<h2 style="font-size:16px;margin:0 0 8px">Mis compilaciones y cortes</h2>` + done.map(r => r.kind === "cortes" && r.status === "done" ? cutsHtml(r) : `<div class="card" style="margin-bottom:10px" data-r="${r.id}"><div style="display:flex;justify-content:space-between;gap:8px"><b>${esc(r.name)}</b><span class="sub" style="margin:0">${r.status === "done" ? fm(r.dur) + " · " + (r.segments || []).length + " cortes" : ""}</span></div>
        ${r.status === "done" ? `${galHtml(r)}<video controlslist="nodownload noremoteplayback" disablepictureinpicture class="cpvid" src="/api/pc/v65/compila/${jid}/${r.id}/file#t=0.1" controls playsinline preload="auto" style="margin:8px 0"></video><div class="row" style="gap:8px;flex-wrap:wrap"><a class="btn" href="/api/pc/v65/compila/${jid}/${r.id}/file?download=1" download style="flex:1;text-align:center">Descargar</a><button class="btn" data-save="${r.id}" style="flex:1 1 100%">Guardar en la galería</button><button class="btn ghost" data-edit="${r.id}">Editar</button><button class="btn ghost" data-use="${r.id}">Cambiar cortes</button><button class="btn ghost" data-loose="${r.id}">Cortes sueltos</button><button class="btn ghost red" data-del="${r.id}">Borrar</button></div>` : `<div style="color:var(--bad);margin:6px 0">${esc(r.error || "Falló")}</div><div class="row" style="gap:8px"><button class="btn ghost" data-use="${r.id}">Armar de nuevo</button><button class="btn ghost red" data-del="${r.id}">Borrar</button></div>`}</div>`).join("");
      $$("[data-del]", box).forEach(b => b.onclick = async () => { if (!confirm("¿Borrar esta compilación?")) return; try { await api(`/api/pc/v65/compila/${jid}/${b.dataset.del}`, { method: "DELETE" }); const k = items.findIndex(x => x.id === b.dataset.del); if (k >= 0) items.splice(k, 1); paintList() } catch (e) { toast(e.message) } });
      $$("[data-edit]", box).forEach(b => b.onclick = () => openEditor(b));
      $$("[data-loose]", box).forEach(b => b.onclick = async () => {
        const r = items.find(x => x.id === b.dataset.loose); if (!r || active) return;
        try { const n = await post(`/api/pc/v65/compila/${jid}`, { segments: r.segments, layout: r.layout, captions: r.captions, name: "", kind: "cortes" }); active = { id: n.id, status: "queued", progress: 0, stage: "En cola…" }; paintAct(); poll(); toast("Preparando los cortes sueltos…") } catch (e) { toast(e.message, 6000) }
      });
      $$("[data-pshare]", box).forEach(b => b.onclick = async () => { const [c, k] = b.dataset.pshare.split(":"); b.disabled = true; await guardar(jid, c, +k, "corte " + (+k + 1)); b.disabled = false });
      $$("[data-pall]", box).forEach(b => b.onclick = async () => { b.disabled = true; await guardar(jid, b.dataset.pall, "all", "todos los cortes"); b.disabled = false });
      $$("[data-save]", box).forEach(b => b.onclick = async () => { b.disabled = true; await guardar(jid, b.dataset.save, "file", "la compilación"); b.disabled = false });
      $$("[data-use]", box).forEach(b => b.onclick = () => { const r = items.find(x => x.id === b.dataset.use); if (!r) return; st.segs = (r.segments || []).map(s => ({ ...s })); st.layout = r.layout || st.layout; st.caps = !!r.captions; save(); open = -1; paint(); window.scrollTo(0, 0); toast("Cortes cargados. Cámbialos y arma otra.") });
    }
    async function openEditor(b) {
      const cid = b.dataset.edit, old = b.textContent; b.disabled = true; b.textContent = "Abriendo…";
      const back = encodeURIComponent("/#/compila/" + jid), go = id => { location.href = `/static/capcut.html?j=${encodeURIComponent(id)}&i=0&ret=${back}` };
      try {
        const ek = "comp_edit_" + cid, prev = LS.get(ek, null);
        if (prev) { const pj = await api("/api/job/" + prev).catch(() => null); if (pj && pj.status === "ready") return go(prev) }
        const info = await api(`/api/pc/v65/compila/${jid}/${cid}/editar`);
        const fd = new FormData(); fd.append("path", info.path); fd.append("manual", "1"); fd.append("n_clips", "1"); fd.append("clip_len", "40");
        fd.append("settings", JSON.stringify({ layout: "fill", captions: false, titles: false, zoom_peak: false, outro: false }));
        const r = await fetch("/api/analyze", { method: "POST", body: fd }); const d = await r.json().catch(() => ({}));
        if (!r.ok || d.error) throw new Error(d.error || "Error " + r.status);
        for (let k = 0; k < 150; k++) {
          const pj = await api("/api/job/" + d.id).catch(() => null);
          if (pj && pj.status === "ready") { LS.set(ek, d.id); return go(d.id) }
          if (pj && pj.status === "error") throw new Error(pj.error || "No pude abrir el video en el editor");
          b.textContent = "Preparando… " + Math.round((pj && pj.progress) || 0) + "%"; await new Promise(z => setTimeout(z, 1200));
        }
        throw new Error("Tardó demasiado en prepararse");
      } catch (e) { toast(e.message, 6000); b.disabled = false; b.textContent = old }
    }
    paint();
    const stopOnLeave = () => { clearInterval(timer); stopPrev(); window.removeEventListener("hashchange", stopOnLeave) };
    window.addEventListener("hashchange", stopOnLeave);
  };
})();
