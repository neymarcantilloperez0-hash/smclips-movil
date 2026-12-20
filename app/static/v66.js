/* SmClips Móvil v6.6 · panel de cristal: campanita, Mis clips, Aprobados, Ajustes y estilo, menú de cortar/copiar/pegar,
   diálogos, efectos (luz de agua, metal líquido, rayo del borde, luz bajo el dedo). Si algo falla, la app sigue igual. */
(function () {
  "use strict";
  const K = window.SMK; if (!K) return;
  const { $, $$, esc, LS, api, toast } = K;
  const R = (window.SMX_R = window.SMX_R || {});
  const post = (u, b) => api(u, { json: b || {} });
  /* ---------- idioma (español, inglés, portugués) para lo nuevo de este panel ---------- */
  const T = {
    es: { clips: "Mis clips", today: "Hoy", week: "Semana", month: "Mes", appr: "Aprobados", of: "detectados", ready: "Listos para editar", dur: "Duración", disc: "Descartados", streams: "Streams",
      mar: "Maratón pendiente", marS: "por revisar", go: "Empezar maratón", nothing: "No hay clips por revisar", bs: "Clips por streamer", last7: "Últimos 7 días",
      all: "Todos", published: "Publicados", approved: "Aprobado · listo para editar", readyP: "Listo · ya está en tu galería", pubP: "Publicado", edit: "Editar", empty: "Todavía no hay clips aquí. Aprueba clips en el maratón.",
      set: "Ajustes y estilo", saveIn: "Guardar en", lang: "Idioma", fx: "Efectos de cristal", fxS: "Luz de agua, metal líquido y rayo del borde", noti: "Campanita de novedades", news: "Novedades", pend: "Clips por aprobar", markRead: "Marcar como leído",
      cut: "Cortar", copy: "Copiar", paste: "Pegar", all2: "Seleccionar todo", ok: "Aceptar", cancel: "Cancelar", apr: "Aprobados", on: "Activado", off: "Desactivado", langOk: "Idioma cambiado", clipsN: "clips" },
    en: { clips: "My clips", today: "Today", week: "Week", month: "Month", appr: "Approved", of: "detected", ready: "Ready to edit", dur: "Duration", disc: "Discarded", streams: "Streams",
      mar: "Pending marathon", marS: "to review", go: "Start marathon", nothing: "No clips to review", bs: "Clips by streamer", last7: "Last 7 days",
      all: "All", published: "Published", approved: "Approved · ready to edit", readyP: "Ready · saved to your gallery", pubP: "Published", edit: "Edit", empty: "No clips here yet. Approve clips in the marathon.",
      set: "Settings & style", saveIn: "Save to", lang: "Language", fx: "Glass effects", fxS: "Water light, liquid metal and border beam", noti: "News bell", news: "What's new", pend: "Clips to approve", markRead: "Mark as read",
      cut: "Cut", copy: "Copy", paste: "Paste", all2: "Select all", ok: "OK", cancel: "Cancel", apr: "Approved", on: "On", off: "Off", langOk: "Language changed", clipsN: "clips" },
    pt: { clips: "Meus clipes", today: "Hoje", week: "Semana", month: "Mês", appr: "Aprovados", of: "detectados", ready: "Prontos para editar", dur: "Duração", disc: "Descartados", streams: "Streams",
      mar: "Maratona pendente", marS: "para revisar", go: "Começar maratona", nothing: "Nenhum clipe para revisar", bs: "Clipes por streamer", last7: "Últimos 7 dias",
      all: "Todos", published: "Publicados", approved: "Aprovado · pronto para editar", readyP: "Pronto · salvo na sua galeria", pubP: "Publicado", edit: "Editar", empty: "Ainda não há clipes aqui. Aprove clipes na maratona.",
      set: "Ajustes e estilo", saveIn: "Salvar em", lang: "Idioma", fx: "Efeitos de vidro", fxS: "Luz de água, metal líquido e raio na borda", noti: "Sininho de novidades", news: "Novidades", pend: "Clipes para aprovar", markRead: "Marcar como lido",
      cut: "Recortar", copy: "Copiar", paste: "Colar", all2: "Selecionar tudo", ok: "OK", cancel: "Cancelar", apr: "Aprovados", on: "Ligado", off: "Desligado", langOk: "Idioma alterado", clipsN: "clipes" }
  };
  const LANGS = [["es", "Español"], ["en", "English"], ["pt", "Português"]];
  const lang = () => { const l = LS.get("v66_lang", "es"); return T[l] ? l : "es" };
  const t = k => T[lang()][k] || T.es[k] || k;
  const fmtDur = s => { s = Math.round(s || 0); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0") };
  /* ---------- efectos ---------- */
  const fxApply = () => { document.documentElement.dataset.fx = LS.get("v66_fx", true) ? "on" : "off" };
  fxApply();
  const BELL = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/></svg>';
  const CHEV = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="m9 6 6 6-6 6"/></svg>';
  /* luz bajo el dedo */
  document.addEventListener("pointerdown", e => {
    if (document.documentElement.dataset.fx !== "on") return;
    const b = e.target.closest && e.target.closest(".bnav button,.btn,.v66chip,.v66go,.v66seg button"); if (!b) return;
    const r = b.getBoundingClientRect(); b.style.setProperty("--lx", (e.clientX - r.left) + "px"); b.style.setProperty("--ly", (e.clientY - r.top) + "px");
    b.classList.remove("v66lit"); void b.offsetWidth; b.classList.add("v66lit"); setTimeout(() => b.classList.remove("v66lit"), 750);
  }, { passive: true });
  /* metal líquido en «Armar compilación» y «Renderizar aprobados»; rayo del borde en «Empezar maratón» */
  const decorate = () => {
    document.querySelectorAll("#cpgo,#rvr").forEach(b => b.classList.add("v66metal"));
    document.querySelectorAll("#mgo,#hmg,.v66go.beam").forEach(b => b.classList.add("v66beam"));
  };
  /* ---------- diálogo de cristal ---------- */
  window.SM66 = window.SM66 || {};
  window.SM66.dialog = ({ title, body, ok, cancel, danger }) => new Promise(res => {
    const o = document.createElement("div"); o.className = "v66dlbg";
    o.innerHTML = `<div class="v66dl v66g"><h3>${esc(title || "")}</h3><p>${esc(body || "")}</p><div class="row">${cancel === false ? "" : `<button class="v66no" data-r="0">${esc(cancel || t("cancel"))}</button>`}<button class="${danger ? "v66danger" : "v66ok"}" data-r="1">${esc(ok || t("ok"))}</button></div></div>`;
    document.body.appendChild(o);
    const done = v => { o.remove(); res(v) };
    o.onclick = e => { if (e.target === o) done(false); const b = e.target.closest("[data-r]"); if (b) done(b.dataset.r === "1") };
  });
  /* ---------- menú de cortar / copiar / pegar ---------- */
  let cm = null;
  const closeCm = () => { if (cm) { cm.remove(); cm = null } };
  const openCm = (el, x, y) => {
    closeCm();
    const ro = el.readOnly || el.disabled, sel = (el.value || "").substring(el.selectionStart || 0, el.selectionEnd || 0);
    const items = [[t("cut"), "cut", !sel || ro], [t("copy"), "copy", !sel], [t("paste"), "paste", ro], [t("all2"), "all", false]].filter(i => !i[2]);
    cm = document.createElement("div"); cm.className = "v66cm v66g";
    cm.innerHTML = items.map(i => `<button data-a="${i[1]}">${esc(i[0])}</button>`).join("");
    document.body.appendChild(cm);
    const w = cm.offsetWidth, h = cm.offsetHeight; cm.style.left = Math.max(8, Math.min(x, innerWidth - w - 8)) + "px"; cm.style.top = Math.max(8, Math.min(y, innerHeight - h - 8)) + "px";
    cm.onmousedown = cm.ontouchstart = e => e.preventDefault();
    cm.onclick = async e => {
      const b = e.target.closest("[data-a]"); if (!b) return; const a = b.dataset.a; el.focus();
      try {
        if (a === "all") el.select();
        else if (a === "copy") { await navigator.clipboard.writeText(sel) }
        else if (a === "cut") { await navigator.clipboard.writeText(sel); el.setRangeText("", el.selectionStart, el.selectionEnd, "end"); el.dispatchEvent(new Event("input", { bubbles: true })) }
        else if (a === "paste") { const tx = await navigator.clipboard.readText(); el.setRangeText(tx, el.selectionStart, el.selectionEnd, "end"); el.dispatchEvent(new Event("input", { bubbles: true })) }
      } catch (err) { try { document.execCommand(a === "all" ? "selectAll" : a) } catch (e2) {} }
      closeCm();
    };
  };
  const isText = el => el && el.matches && el.matches('input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=button]):not([type=file]),textarea');
  document.addEventListener("contextmenu", e => { if (isText(e.target)) { e.preventDefault(); openCm(e.target, e.clientX, e.clientY) } });
  let lp = 0; document.addEventListener("touchstart", e => { const el = e.target; if (!isText(el)) return; const p = e.touches[0]; lp = setTimeout(() => openCm(el, p.clientX - 20, p.clientY - 70), 550) }, { passive: true });
  ["touchend", "touchmove", "touchcancel"].forEach(ev => document.addEventListener(ev, () => clearTimeout(lp), { passive: true }));
  document.addEventListener("pointerdown", e => { if (cm && !e.target.closest(".v66cm")) closeCm() });
  /* ---------- campanita ---------- */
  let news = null;
  const seenKey = () => "v66_seen_" + ((news && news.version) || "");
  const bellCount = () => !news ? 0 : (news.pending > 0 ? 1 : 0) + ((LS.get(seenKey(), false) || LS.get("news_seen", "") === news.version) ? 0 : (news.items || []).length);
  const paintBell = () => {
    const b = $("#v66bell"); if (!b) return; const n = LS.get("v66_bell", true) ? bellCount() : 0;
    b.innerHTML = BELL + (n ? `<span class="bd">${n > 9 ? "9+" : n}</span>` : ""); b.style.display = LS.get("v66_bell", true) ? "flex" : "none";
  };
  const loadNews = async () => { try { news = await api("/api/pc/v66/news"); paintBell(); const b = $("#v66bell"); if (b && bellCount()) { b.classList.add("ring"); setTimeout(() => b.classList.remove("ring"), 2200) } } catch (e) {} };
  const closePanel = () => { const p = $("#v66np"); if (p) p.remove() };
  const openPanel = () => {
    if ($("#v66np")) return closePanel(); if (!news) return;
    const p = document.createElement("div"); p.id = "v66np"; p.className = "v66g";
    const it = [];
    if (news.pending > 0) it.push(`<div class="v66ni" data-go="#/maraton"><div class="ic"><svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M13 2 4 14h6l-1 8 9-12h-6z"/></svg></div><div><b>${esc(t("pend"))}: ${news.pending}</b><span>${esc(t("go"))} →</span></div></div>`);
    (news.items || []).forEach(x => it.push(`<div class="v66ni"><div class="ic"><svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2l2.4 6.6L21 11l-6.6 2.4L12 20l-2.4-6.6L3 11l6.6-2.4z"/></svg></div><div><b>${esc(x.t)}</b><span>${esc(x.d)}</span></div></div>`));
    p.innerHTML = `<h3>${esc(t("news"))} · ${esc(news.version || "")}</h3>${it.join("") || `<div class="v66empty">—</div>`}<button class="v66go" style="margin-top:8px" id="v66mr">${esc(t("markRead"))}</button>`;
    document.body.appendChild(p);
    p.onclick = e => { const g = e.target.closest("[data-go]"); if (g) { closePanel(); location.hash = g.dataset.go } };
    $("#v66mr", p).onclick = () => { LS.set(seenKey(), true); LS.set("news_seen", news.version); paintBell(); closePanel() };
  };
  document.addEventListener("pointerdown", e => { if ($("#v66np") && !e.target.closest("#v66np,#v66bell")) closePanel() });
  const buildBell = () => {
    if ($("#v66bell") || !document.querySelector("#shell")) return;
    const b = document.createElement("button"); b.id = "v66bell"; b.className = "v66g"; b.setAttribute("aria-label", "Novedades"); b.onclick = openPanel; document.body.appendChild(b); paintBell(); loadNews();
  };
  /* ---------- vistas ---------- */
  const view = el => { el.className = "view v66v" };
  const ring = (a, b, r2) => { const C1 = 2 * Math.PI * 34, C2 = 2 * Math.PI * 22, pa = b ? Math.min(1, a / b) : 0, pb = b ? Math.min(1, r2 / b) : 0;
    return `<svg width="86" height="86" viewBox="0 0 84 84"><circle cx="42" cy="42" r="34" fill="none" stroke="rgba(120,140,200,.2)" stroke-width="9"/><circle cx="42" cy="42" r="34" fill="none" stroke="#3b82ff" stroke-width="9" stroke-linecap="round" stroke-dasharray="${(C1 * pa).toFixed(1)} ${C1.toFixed(1)}" transform="rotate(-90 42 42)"/><circle cx="42" cy="42" r="22" fill="none" stroke="rgba(120,140,200,.2)" stroke-width="9"/><circle cx="42" cy="42" r="22" fill="none" stroke="#35d6a0" stroke-width="9" stroke-linecap="round" stroke-dasharray="${(C2 * pb).toFixed(1)} ${C2.toFixed(1)}" transform="rotate(-90 42 42)"/></svg>` };
  R.resumen = async (el, arg) => {
    view(el); const rng = ["today", "week", "month"].includes(arg) ? arg : LS.get("v66_rng", "today"); LS.set("v66_rng", rng);
    el.innerHTML = `<h1>${esc(t("clips"))}</h1><div class="sub">…</div>`;
    let d; try { d = await api("/api/pc/v66/stats?r=" + rng) } catch (e) { el.innerHTML = `<h1>${esc(t("clips"))}</h1><div class="v66card">${esc(e.message)}</div>`; return }
    const o = d.tot, mx = Math.max(1, ...d.week.map(x => x.n)), dn = ["D", "L", "M", "X", "J", "V", "S"];
    el.innerHTML = `<h1>${esc(t("clips"))}</h1>
      <div class="v66seg v66g">${[["today", "today"], ["week", "week"], ["month", "month"]].map(([k, l]) => `<button data-r="${k}" class="${rng === k ? "on" : ""}">${esc(t(l))}</button>`).join("")}</div>
      <div class="v66card"><div class="v66ring">${ring(o.approved, o.detected, o.ready)}<div style="flex:1"><div class="v66lab">${esc(t("appr"))}</div><div class="v66big">${o.approved} <small>/ ${o.detected} ${esc(t("of"))}</small></div><div class="v66lab" style="color:var(--g-ok);margin-top:8px">${esc(t("ready"))}</div><div style="font-size:18px;font-weight:700">${o.ready} <small style="font-size:12px;color:var(--tx3);font-weight:500">${esc(t("clipsN"))}</small></div></div></div>
        <div class="v66tiles"><div><span>${esc(t("dur"))}</span><b>${fmtDur(o.secs)}</b></div><div><span>${esc(t("disc"))}</span><b>${o.discarded}</b></div><div><span>${esc(t("streams"))}</span><b>${o.streams}</b></div></div></div>
      <div class="v66card"><div class="v66lab">${esc(t("last7"))}</div><div class="v66bars">${d.week.map(x => `<i style="height:${Math.max(6, Math.round(x.n / mx * 100))}%"></i>`).join("")}</div><div class="v66days">${d.week.map(x => `<span>${dn[new Date(x.d + "T12:00").getDay()]}</span>`).join("")}</div></div>
      <div class="v66card"><div style="display:flex;align-items:center;gap:10px"><div class="v66av" style="background:linear-gradient(135deg,#ff8a4c,#ff4d6d)">!</div><div><b style="font-size:15px">${esc(t("mar"))}</b><div style="font-size:12px;color:var(--tx3)">${d.pending_all} ${esc(t("marS"))} · ${o.approved} ${esc(t("appr")).toLowerCase()}</div></div></div>
        <button class="v66go beam" id="v66mgo" ${d.pending_all ? "" : "disabled"}>${esc(d.pending_all ? t("go") : t("nothing"))}</button></div>
      <div class="v66card"><div class="v66lab" style="margin-bottom:4px">${esc(t("bs"))}</div>${d.streamers.length ? d.streamers.map(s => `<div class="v66row"><div class="v66av">${esc((s.name || "?").trim().charAt(0).toUpperCase())}</div><div class="nm"><b>${esc(s.name)}</b><span>${s.ok} ${esc(t("appr")).toLowerCase()} · ${s.streams} stream${s.streams === 1 ? "" : "s"}</span></div><div class="val"><b style="color:var(--tx)">${s.clips}</b> ${esc(t("clipsN"))}</div></div>`).join("") : `<div class="v66empty">—</div>`}</div>`;
    $$(".v66seg button", el).forEach(b => b.onclick = () => R.resumen(el, b.dataset.r));
    const g = $("#v66mgo", el); if (g) g.onclick = () => { location.hash = "#/maraton" };
    decorate();
  };
  R.aprobados = async (el, arg) => {
    view(el); const f = ["all", "approved", "ready", "published"].includes(arg) ? arg : "all";
    let d; try { d = await api("/api/pc/v66/clips?f=" + f) } catch (e) { el.innerHTML = `<h1>${esc(t("apr"))}</h1><div class="v66card">${esc(e.message)}</div>`; return }
    const lab = { approved: t("approved"), ready: t("readyP"), published: t("pubP") };
    el.innerHTML = `<h1>Clips</h1><div class="sub">${d.n} ${esc(t("clipsN"))}</div>
      <div class="v66chips">${[["all", t("all")], ["approved", t("apr")], ["ready", t("ready")], ["published", t("published")]].map(([k, l]) => `<button class="v66chip ${f === k ? "on" : ""}" data-f="${k}">${esc(l)}</button>`).join("")}</div>
      ${d.items.length ? d.items.map(c => `<div class="v66card v66cl"><div class="th">▶</div><div class="tx"><b>${esc(c.title)}</b><span>${esc(c.streamer)} · ${fmtDur(c.dur)}</span><br><span class="v66pill ${c.state}">${esc(lab[c.state] || "")}</span></div><button class="btn sm ghost" data-ed="${esc(c.job)}:${c.i}">${esc(t("edit"))}</button></div>`).join("") : `<div class="v66empty">${esc(t("empty"))}</div>`}`;
    $$(".v66chip", el).forEach(b => b.onclick = () => R.aprobados(el, b.dataset.f));
    $$("[data-ed]", el).forEach(b => b.onclick = () => { const [j, i] = b.dataset.ed.split(":"); location.href = `/static/capcut.html?j=${encodeURIComponent(j)}&i=${i}&ret=${encodeURIComponent("/#/aprobados")}` });
  };
  const sw = (id, on) => `<div class="v66sw ${on ? "on" : ""}" data-sw="${id}" role="switch" aria-checked="${on}"></div>`;
  R.panel = async el => {
    view(el);
    const L = LANGS.find(x => x[0] === lang());
    el.innerHTML = `<h1>${esc(t("set"))}</h1><div class="sub">SmClips 6.6</div>
      <div class="v66card" style="margin-top:12px">
        <div class="v66row"><div class="nm"><b>${esc(t("saveIn"))}</b></div><div class="val">DCIM</div></div>
        <div class="v66row"><div class="nm"><b>${esc(t("lang"))}</b></div><div class="v66sel"><button class="v66selb v66g" id="v66lb">${esc(L[1])} ${CHEV.replace("m9 6", "m6 9")}</button></div></div>
        <div class="v66row"><div class="nm"><b>${esc(t("fx"))}</b><span>${esc(t("fxS"))}</span></div>${sw("fx", LS.get("v66_fx", true))}</div>
        <div class="v66row"><div class="nm"><b>${esc(t("noti"))}</b></div>${sw("bell", LS.get("v66_bell", true))}</div>
      </div>`;
    $$("[data-sw]", el).forEach(s => s.onclick = () => { const k = s.dataset.sw, v = !s.classList.contains("on"); s.classList.toggle("on", v); LS.set(k === "fx" ? "v66_fx" : "v66_bell", v); fxApply(); paintBell() });
    $("#v66lb", el).onclick = e => {
      e.stopPropagation(); const old = $(".v66sl", el); if (old) return old.remove();
      const m = document.createElement("div"); m.className = "v66sl v66g";
      m.innerHTML = LANGS.map(([k, n]) => `<button data-l="${k}" class="${k === lang() ? "on" : ""}">${n}${k === lang() ? '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12 5 5 9-10"/></svg>' : ""}</button>`).join("");
      $(".v66sel", el).appendChild(m);
      m.onclick = ev => { const b = ev.target.closest("[data-l]"); if (!b) return; LS.set("v66_lang", b.dataset.l); paintBell(); R.panel(el); toast(t("langOk")) };
    };
  };
  /* ---------- arranque ---------- */
  new MutationObserver(() => { buildBell(); decorate() }).observe(document.body, { childList: true, subtree: true });
  buildBell(); setInterval(loadNews, 120000);
  addEventListener("hashchange", () => { closePanel(); closeCm() });
})();
