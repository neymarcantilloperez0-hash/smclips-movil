/* SmClips Móvil v6.0 · pantallas nuevas: Más, Novedades, Perfiles, Cola, Espacio, Soporte.
   Usa los ayudantes de pc.js (window.SMK). Si algo falla, el resto de la app sigue igual. */
(function () {
  "use strict";
  const K = window.SMK; if (!K) return;
  const { $, $$, esc, LS, ic, api, toast, S } = K;
  const ver = () => (S.info && S.info.version) || "";
  const cur = () => (location.hash || "#/home").replace(/^#\//, "").split("/")[0] || "home";
  const copy = async t => { try { await navigator.clipboard.writeText(t); toast("Copiado.") } catch (e) { const a = document.createElement("textarea"); a.value = t; document.body.appendChild(a); a.select(); try { document.execCommand("copy"); toast("Copiado.") } catch (x) { toast("No pude copiar.") } a.remove() } };
  const R = (window.SMX_R = window.SMX_R || {});

  /* ---------------- Qué hay de nuevo ---------------- */
  async function newsData() { try { return await api("/api/pc/novedades") } catch (e) { return { items: [] } } }
  const newsHtml = d => `<div style="display:flex;flex-direction:column;gap:10px">${(d.items || []).map((x, k) => `<div class="card" style="padding:12px 14px"><b style="display:flex;gap:8px;align-items:center">${ic(["spark", "film", "users", "bolt", "list", "trash", "grid", "chat", "gear", "star", "play"][k % 11], 16)} ${esc(x.t)}</b><div style="color:var(--tx2);font-size:13.5px;line-height:1.5;margin-top:4px">${esc(x.d)}</div></div>`).join("")}</div>`;
  R.novedades = async el => { const d = await newsData(); el.innerHTML = `<h1>${esc(d.title || "Qué hay de nuevo")}</h1><div class="sub">Versión ${esc(ver() || d.version || "")}</div>${newsHtml(d)}`; LS.set("news_seen", d.version || ver()) };
  async function maybeNews() {
    return;   /* v6.6: el aviso emergente se cambió por la campanita de arriba a la derecha (v66.js) */
    try { const d = await newsData(); if (!d.version || LS.get("news_seen", "") === d.version) return; if (document.querySelector(".vmodal")) return;
      const m = document.createElement("div"); m.className = "vmodal";
      m.innerHTML = `<div class="vbox" style="grid-template-columns:1fr;max-width:560px;padding:20px;display:block"><b style="font-size:19px">${esc(d.title || "Qué hay de nuevo")}</b><div class="sub" style="margin:4px 0 12px">Esto es lo que cambió en tu app.</div><div style="max-height:58vh;overflow:auto">${newsHtml(d)}</div><div class="row" style="justify-content:flex-end;margin-top:14px"><button class="btn" id="nwx">Entendido</button></div></div>`;
      document.body.appendChild(m); const close = () => { LS.set("news_seen", d.version); m.remove() }; $("#nwx", m).onclick = close; m.onclick = e => { if (e.target === m) close() } } catch (e) {}
  }

  /* ---------------- Perfiles por streamer ---------------- */
  R.perfiles = async el => {
    let P = (await api("/api/pc/perfiles")).profiles || {}, sel = "";
    const draw = () => {
      const p = P[sel] || { name: "", tone: "", hashtags: [], censor: [], allowed: [] };
      el.innerHTML = `<h1>Perfiles por streamer</h1><div class="sub">Guarda aquí lo propio de cada streamer. La app lo usa sola en los títulos, en los hashtags al publicar y al tapar groserías.</div>
      <div class="row" style="flex-wrap:wrap;margin-bottom:12px">${Object.entries(P).map(([k, v]) => `<span class="chip ${k === sel ? "s" : ""}" data-pf="${esc(k)}">${esc(v.name)}</span>`).join("")}<span class="chip ${sel === "" ? "s" : ""}" data-pf="">${ic("plus", 13)} Nuevo</span></div>
      <div class="card"><span class="lab">Nombre del streamer (como debe salir en los títulos)</span><div class="inp"><input id="pf_n" value="${esc(p.name)}" placeholder="Ej: ElViejoEsteban"></div>
      <span class="lab" style="margin-top:12px">Tono o estilo (opcional)</span><div class="inp"><input id="pf_t" value="${esc(p.tone)}" placeholder="Ej: humor, directo, sin groserías"></div>
      <span class="lab" style="margin-top:12px">Hashtags de este streamer (separados por coma)</span><div class="inp"><input id="pf_h" value="${esc((p.hashtags || []).join(", "))}" placeholder="elviejoesteban, kick, colombia"></div>
      <span class="lab" style="margin-top:12px">Palabras que SIEMPRE se tapan solo con este streamer</span><textarea class="inp" id="pf_c" rows="2" style="width:100%">${esc((p.censor || []).join(", "))}</textarea>
      <span class="lab" style="margin-top:12px">Palabras que NUNCA se tapan con este streamer (apodos, nombres)</span><textarea class="inp" id="pf_a" rows="2" style="width:100%">${esc((p.allowed || []).join(", "))}</textarea>
      <div class="row" style="margin-top:14px"><button class="btn" id="pf_s">Guardar perfil</button>${sel ? `<button class="btn ghost" id="pf_d">${ic("trash", 14)} Borrar</button>` : ""}</div></div>`;
      $$("[data-pf]", el).forEach(b => b.onclick = () => { sel = b.dataset.pf; draw() });
      $("#pf_s", el).onclick = async () => { try { const r = await api("/api/pc/perfiles", { json: { name: $("#pf_n", el).value, slug: sel || undefined, tone: $("#pf_t", el).value, hashtags: $("#pf_h", el).value, censor: $("#pf_c", el).value, allowed: $("#pf_a", el).value } }); P = r.profiles; sel = Object.keys(P).find(k => P[k].name === $("#pf_n", el).value.trim()) || sel; toast("Perfil guardado."); draw() } catch (e) { toast(e.message, 4500) } };
      if (sel) $("#pf_d", el).onclick = async () => { if (!confirm("¿Borrar este perfil?")) return; const r = await api("/api/pc/perfiles/" + sel, { method: "DELETE" }); P = r.profiles; sel = ""; draw() };
    };
    draw();
  };

  /* ---------------- Cola de trabajo ---------------- */
  R.cola = async el => {
    el.innerHTML = `<h1>Cola de trabajo</h1><div class="sub">Todo lo que la app está haciendo ahora. Se actualiza sola.</div><div id="cq" style="display:flex;flex-direction:column;gap:10px"></div>`;
    const draw = async () => {
      if (!document.body.contains(el) || cur() !== "cola") return clearInterval(t);
      let it = []; try { it = (await api("/api/pc/cola")).items } catch (e) { return }
      $("#cq", el).innerHTML = it.length ? it.map(x => `<div class="card" style="padding:12px"><div style="display:flex;gap:8px;align-items:center;justify-content:space-between"><b style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${x.kind === "export" ? "Clip: " : "Stream: "}${esc(x.label)}</b><button class="btn sm ghost" data-cx="${esc(x.job)}|${x.kind === "export" ? x.n : ""}">${ic("x", 13)} Cancelar</button></div><div class="bar" style="margin:8px 0 4px"><i style="width:${Math.max(3, x.progress)}%"></i></div><small style="color:var(--tx3)">${esc(x.status)} · ${x.progress}%${x.eta ? " · faltan " + K.fmt(x.eta) : ""}${x.msg ? " · " + esc(x.msg) : ""}</small></div>`).join("")
        : `<div class="card" style="text-align:center;color:var(--tx3);padding:26px">No hay nada en proceso. Cuando saques clips o exportes, los verás aquí.</div>`;
      $$("[data-cx]", el).forEach(b => b.onclick = async () => { const [j, n] = b.dataset.cx.split("|"); if (!confirm("¿Cancelar este trabajo?")) return; try { if (n !== "") await api(`/api/export/${j}/${n}`, { method: "DELETE" }); else await api("/api/cancel/" + j, { method: "POST" }); toast("Cancelado."); draw() } catch (e) { toast(e.message, 4000) } });
    };
    const t = setInterval(draw, 2500); draw();
  };

  /* ---------------- Espacio y limpieza ---------------- */
  R.espacio = async el => {
    const [h, c] = await Promise.all([api("/api/pc/health").catch(() => ({})), api("/api/pc/limpieza").catch(() => ({ days: 0, keep_fav: true }))]);
    el.innerHTML = `<h1>Espacio y limpieza</h1><div class="sub">${h.free_gb != null ? `Te quedan <b>${h.free_gb} GB</b> libres en el celular.` : ""} Los streams viejos ocupan mucho. Aquí eliges cuándo borrarlos solos.</div>
    <div class="card"><span class="lab">Borrar solos los streams con más de…</span><select class="inp" id="lp_d">${[[0, "Nunca (lo hago yo)"], [3, "3 días"], [7, "7 días"], [14, "14 días"], [30, "30 días"]].map(([v, n]) => `<option value="${v}" ${v === c.days ? "selected" : ""}>${n}</option>`).join("")}</select>
    <label style="display:flex;gap:8px;align-items:center;margin-top:12px"><input type="checkbox" id="lp_f" ${c.keep_fav ? "checked" : ""}> Respetar los que tienen clips ya publicados</label>
    <div id="lp_p" style="margin-top:12px;color:var(--tx2);font-size:13.5px;line-height:1.5"></div>
    <div class="row" style="margin-top:12px"><button class="btn" id="lp_s">Guardar</button><button class="btn ghost" id="lp_r">${ic("trash", 14)} Limpiar ahora</button></div></div>`;
    const prev = c => { const p = c.preview || {}; $("#lp_p", el).textContent = c.days ? (p.items && p.items.length ? `Con esto se borrarían ${p.items.length} streams y se liberarían unos ${p.freed_mb} MB.` : "Ahora mismo no hay nada que borrar con ese tiempo.") : "La limpieza automática está apagada." };
    prev(c);
    $("#lp_s", el).onclick = async () => { await api("/api/pc/limpieza", { json: { days: +$("#lp_d", el).value, keep_fav: $("#lp_f", el).checked } }); const n = await api("/api/pc/limpieza"); prev(n); toast("Guardado.") };
    $("#lp_r", el).onclick = async () => { const d = +$("#lp_d", el).value; if (!d) { toast("Elige primero cuántos días.", 3500); return } if (!confirm("Se borrarán los streams con más de " + d + " días. ¿Seguro?")) return; const r = await api("/api/pc/limpieza", { json: { days: d, keep_fav: $("#lp_f", el).checked, run: true } }); toast(`Listo: ${r.result.deleted} streams borrados (${r.result.freed_mb} MB).`, 5000); prev(await api("/api/pc/limpieza")) };
  };

  /* ---------------- Soporte ---------------- */
  R.soporte = async el => {
    const wa = S.info.wa || "573107245124", h = await api("/api/pc/health").catch(() => ({ checks: [] }));
    const prev = LS.get("last_route", "home");
    const msg = `Hola, necesito ayuda con SmClips.\nVersión: ${ver()}\nPantalla: ${prev}\nEquipo: ${(navigator.userAgent.match(/\(([^)]+)\)/) || [, ""])[1].slice(0, 60)}\n\nMi problema: `;
    el.innerHTML = `<h1>Soporte</h1><div class="sub">Si algo no funciona, escríbenos. El mensaje ya lleva tu versión y la pantalla donde estabas.</div>
    <div class="card"><a class="btn" style="width:100%;text-decoration:none;justify-content:center" target="_blank" rel="noopener" href="https://wa.me/${esc(wa)}?text=${encodeURIComponent(msg)}">${ic("chat", 16)} Escribir por WhatsApp</a>
    <button class="btn ghost" id="sp_log" style="width:100%;margin-top:10px;justify-content:center">${ic("copy", 15)} Copiar registro de errores</button><div class="sub" style="margin:8px 0 0;font-size:12.5px">Pégalo en el chat de soporte si te lo piden. Las claves de IA se ocultan solas.</div></div>
    <div class="card" style="margin-top:12px"><b>Estado de tu app</b><div style="margin-top:8px;display:flex;flex-direction:column;gap:6px">${(h.checks || []).map(x => `<div style="display:flex;gap:8px;align-items:flex-start"><span class="dot ${x.ok ? "" : "bad"}" style="margin-top:6px"></span><div style="font-size:14px">${esc(x.label)}${x.ok ? "" : `<div style="color:var(--tx3);font-size:12.5px">${esc(x.fix)}</div>`}</div></div>`).join("")}</div><div class="sub" style="margin:10px 0 0;font-size:12.5px">Versión ${esc(ver())}</div></div>`;
    $("#sp_log", el).onclick = async () => { try { const r = await api("/api/pc/errlog?n=80"); await copy(`SmClips ${ver()}\n` + (r.text || "(registro vacío)")) } catch (e) { toast(e.message, 4000) } };
  };

  /* ---------------- Más (hoja inferior para el celular) ---------------- */
  const MORE = [
    ["maraton", "bolt", "Maratón"], ["compartir", "share", "Compartir"], ["ranking", "star", "Ranking"], ["buscar", "search", "Buscar palabra"], ["estilo", "spark", "Estilo y marca"], ["velocidad", "bolt", "Velocidad"],
    ["home", "home", "Inicio"], ["nuevo", "radio", "Streams"], ["directo", "live", "Directo"], ["clips", "film", "Clips"],
    ["calendario", "cal", "Calendario"], ["redes", "share", "Redes"], ["analiticas", "chart", "Analíticas"],
    ["agente", "spark", "Agente IA"], ["perfiles", "users", "Perfiles"], ["misstreams", "film", "Mis streams"], ["cola", "list", "Cola de trabajo"], ["espacio", "trash", "Espacio"],
    ["ajustes", "key", "Claves de IA"], ["cuenta", "user", "Mi cuenta"], ["novedades", "star", "Qué hay de nuevo"], ["soporte", "chat", "Soporte"]
  ];
  window.SMX_MORE = async function () {
    if ($("#msheet")) return closeMore();
    const m = document.createElement("div"); m.id = "msheet";
    m.innerHTML = `<div class="msbg"></div><div class="msbox"><div class="mshd"><i></i></div><div class="msst" id="msst"><span class="dot"></span><span>Revisando…</span></div>
      <div class="msgrid">${MORE.map(([id, i, n]) => `<button data-mo="${id}" class="${cur() === id ? "on" : ""}">${ic(i, 24)}<span>${n}</span></button>`).join("")}</div>
      <div class="msft">SmClips ${esc(ver())} · by Neymar cp</div></div>`;
    document.body.appendChild(m); requestAnimationFrame(() => m.classList.add("open"));
    m.querySelector(".msbg").onclick = closeMore; m.querySelector(".mshd").onclick = closeMore;
    $$("[data-mo]", m).forEach(b => b.onclick = () => { const id = b.dataset.mo; closeMore(); location.hash = "#/" + id });
    try { const h = await api("/api/pc/health"), bad = (h.checks || []).filter(x => !x.ok), st = $("#msst", m); if (st) { st.querySelector(".dot").className = "dot" + (bad.length ? " bad" : ""); st.querySelector("span:last-child").textContent = bad.length ? "Atención: " + bad.map(x => x.label.replace(/\s*\(.*$/, "").replace(/:.*$/, "")).join(", ") : "Todo en orden"; if (bad.length) st.onclick = () => { closeMore(); location.hash = "#/soporte" } } } catch (e) {}
  };
  function closeMore() { const m = $("#msheet"); if (!m) return; m.classList.remove("open"); setTimeout(() => m.remove(), 220) }
  window.SMX_CLOSE = closeMore;

  addEventListener("hashchange", () => { const c = cur(); if (c !== "soporte") LS.set("last_route", c) });
  setTimeout(maybeNews, 7000);
})();
