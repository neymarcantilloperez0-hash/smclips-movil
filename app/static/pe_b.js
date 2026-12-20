"use strict";
/* PRO VIDEO EDITOR · línea de tiempo (TL) y operaciones de edición (Ops) */
const HGT = { video: 54, audio: 46, text: 38 };
const waves = {};
const TL = (() => {
  const box = $("#tl"); let heads, scr, inn, ruler, ph, snapl, ghost, rows = [], drag = null;
  box.innerHTML = `<div id="tlt"></div><div id="tlb"><div id="heads"></div><div id="tls"><div id="tlin"><div id="ruler"></div><div id="ph"></div><div id="snapl" class="hide"></div><div id="ghost" class="hide"></div></div></div></div>`;
  heads = $("#heads"); scr = $("#tls"); inn = $("#tlin"); ruler = $("#ruler"); ph = $("#ph"); snapl = $("#snapl"); ghost = $("#ghost");
  const X = t => t * S.zoom, T = x => x / S.zoom;
  const evx = e => e.clientX - scr.getBoundingClientRect().left + scr.scrollLeft;
  const evy = e => e.clientY - scr.getBoundingClientRect().top + scr.scrollTop - 26;

  function toolbar() {
    const b = (id, i, tip, on) => `<button class="ib${on ? " on" : ""}" data-a="${id}" title="${tip}">${ic(i)}</button>`;
    $("#tlt").innerHTML = b("split", "scissors", "Dividir en el cabezal (S)") + b("del", "trash", "Eliminar (Supr)") + b("rdel", "minus", "Eliminar y cerrar hueco (Mayús+Supr)") + b("dup", "copy", "Duplicar (Ctrl+D)") + b("detach", "detach", "Separar audio y vídeo") + b("freeze", "freeze", "Congelar fotograma") +
      `<span class="sep"></span>` + b("snap", "link", "Ajuste automático (imán)", S.snap) + b("addv", "film", "Añadir pista de vídeo") + b("adda", "music", "Añadir pista de audio") + b("addt", "text", "Añadir pista de texto") +
      `<span class="grow"></span><button class="ib" data-a="zout" title="Alejar">${ic("minus")}</button><input type="range" id="zsl" min="0" max="100" value="50" title="Zoom de la línea de tiempo"><button class="ib" data-a="zin" title="Acercar">${ic("plus")}</button><button class="ib" data-a="zfit" title="Ver todo">${ic("full")}</button>`;
    $("#zsl").value = Math.round(Math.log(S.zoom / 4) / Math.log(400 / 4) * 100);
    $("#zsl").oninput = e => setZoom(4 * Math.pow(100, e.target.value / 100));
    $$("#tlt [data-a]").forEach(el => el.onclick = () => Ops.run(el.dataset.a));
  }
  function setZoom(z, anchorX) {
    const ax = anchorX ?? scr.clientWidth / 2, tAt = T(scr.scrollLeft + ax); S.zoom = clamp(z, 4, 400); render(); scr.scrollLeft = X(tAt) - ax;
  }
  function render() {
    toolbar(); const tr = S.P.tracks, vis = [...tr].reverse(); rows = []; let y = 0;
    const wpx = Math.max(scr.clientWidth, X(projEnd() + 12)); inn.style.width = wpx + "px";
    $$(".trk", inn).forEach(n => n.remove());
    heads.innerHTML = vis.map(t => `<div class="th" style="--h:${HGT[t.kind]}px" data-tid="${t.id}"><b title="${esc(t.name)} (doble clic: renombrar)">${esc(t.name)}</b>
      <button class="ib" data-q="vis" title="${t.kind === "audio" ? "Silenciar pista" : "Mostrar/ocultar pista"}">${ic(t.kind === "audio" ? (t.mute ? "mute" : "vol") : (t.hidden ? "eyeoff" : "eye"))}</button><button class="ib" data-q="lock" title="Bloquear pista">${ic(t.lock ? "lock" : "unlock")}</button><button class="ib" data-q="rm" title="Eliminar pista">${ic("x")}</button></div>`).join("");
    vis.forEach((t, i) => {
      const h = HGT[t.kind]; rows.push({ t, top: y, h }); const d = document.createElement("div"); d.className = "trk" + (i % 2 ? " alt" : ""); d.style.cssText = `top:${26 + y}px;--h:${h}px`; d.dataset.tid = t.id; inn.appendChild(d); y += h;
      t.clips.forEach(c => d.appendChild(clipEl(c, t)));
    });
    inn.style.height = 26 + y + 40 + "px"; $$(".th", heads).forEach(n => { const t = tr.find(q => q.id === n.dataset.tid); n.querySelector("b").ondblclick = () => { const nn = prompt("Nombre de la pista", t.name); if (nn) mutate(() => t.name = nn.slice(0, 20)); };
      $$("[data-q]", n).forEach(b => b.onclick = () => { const q = b.dataset.q; if (q === "rm") { if (t.clips.length && !confirm("Esta pista tiene clips. ¿Eliminarla?")) return; if (tr.length <= 1) return toast("Debe quedar al menos una pista."); mutate(() => S.P.tracks.splice(S.P.tracks.indexOf(t), 1)); } else mutate(() => { if (q === "lock") t.lock = !t.lock; else if (t.kind === "audio") t.mute = !t.mute; else t.hidden = !t.hidden; }); }); });
    rulerDraw(wpx); head(); heads.scrollTop = scr.scrollTop;
  }
  function refresh() { render(); }
  function rulerDraw(w) {
    const z = S.zoom, steps = [.1, .2, .5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600], major = steps.find(s => s * z >= 70) || 600, minor = major / 5; let h = "";
    const lab = t => { const m = Math.floor(t / 60), s = t - m * 60; return major < 1 ? `${m}:${s.toFixed(1).padStart(4, "0")}` : `${m}:${String(Math.floor(s + 1e-6)).padStart(2, "0")}`; };
    for (let t = 0; t * z < w; t += minor) { const mj = Math.abs(t / major - Math.round(t / major)) < 1e-6; h += `<div class="tk${mj ? "" : " mi"}" style="left:${t * z}px">${mj ? lab(t) : ""}</div>`; }
    if (z > 120) { const f = frame(); for (let t = 0, n = 0; t * z < Math.min(w, 20000); t += f, n++) if (z * f > 6) h += `<div class="tk mi" style="left:${t * z}px;top:21px;opacity:.5"></div>`; }
    ruler.innerHTML = h; ruler.style.width = w + "px";
  }
  function clipEl(c, t) {
    const d = document.createElement("div"), m = S.lib[c.media], sp = c.speed || 1; d.className = "cl" + (S.sel.includes(c.id) ? " sel" : "") + (t.lock ? " lock" : ""); d.dataset.id = c.id; d.dataset.k = c.kind;
    d.style.left = X(c.start) + "px"; d.style.width = Math.max(4, X(c.dur)) + "px";
    let h = "";
    if (c.kind === "video" && m && m.strip) { const st = m.strip, tw = st.step * S.zoom / sp; h += `<div class="bg" style="background-image:url(/api/pe/strip/${m.id});background-size:${st.n * tw}px 100%;background-position:${-(c.in || 0) / st.step * tw}px 0"></div>`; }
    if (c.kind === "image") h += `<div class="bg" style="background-image:url(/api/pe/thumb/${m ? m.id : ""});background-size:auto 100%"></div>`;
    if (c.kind === "audio" || (c.kind === "video" && m && m.hasAudio && HGT.video > 50 && false)) h += `<canvas></canvas>`;
    if (c.tr && c.tr.type) h += `<div class="trm" style="width:${X(c.tr.dur)}px" title="Transición: ${esc(c.tr.type)}"></div>`;
    const lab = c.kind === "text" ? (c.text.str || "Texto").replace(/\n/g, " ") : (m ? m.name : "Clip");
    h += `<div class="lb">${c.kind === "audio" ? ic("music", 12) : c.kind === "text" ? ic("text", 12) : ""}<span>${esc(lab)}</span>${sp !== 1 ? `<span class="pill">${sp}×</span>` : ""}${(c.fx || []).length ? `<span class="pill">fx ${c.fx.length}</span>` : ""}${c.freeze ? `<span class="pill">❄</span>` : ""}</div>`;
    for (const p of ["x", "y", "s", "r", "o", "vol"]) for (const k of (c.kf || {})[p] || []) h += `<i class="kfm" style="left:${X(k.t)}px"></i>`;
    h += `<div class="hd l" data-h="l"></div><div class="hd r" data-h="r"></div>`; d.innerHTML = h;
    if (c.kind === "audio") drawWave(d, c, m);
    return d;
  }
  async function drawWave(d, c, m) {
    if (!m) return; if (!waves[m.id]) { waves[m.id] = api(`/api/pe/wave/${m.id}`).catch(() => ({ peaks: [], rate: 0 })); } const w = await waves[m.id]; const cv = $("canvas", d); if (!cv || !w.peaks.length) return;
    const W = cv.width = Math.min(4000, Math.max(8, Math.round(X(c.dur)))), H = cv.height = 40, x = cv.getContext("2d"), sp = c.speed || 1; x.fillStyle = "#7dffc0cc";
    for (let i = 0; i < W; i++) { const ts = (c.in || 0) + (i / W) * c.dur * sp, k = Math.floor(ts * w.rate), k2 = Math.max(k + 1, Math.floor((ts + c.dur * sp / W) * w.rate)); let mx = 0; for (let j = k; j < k2 && j < w.peaks.length; j++) mx = Math.max(mx, w.peaks[j]); const hh = Math.max(1, mx / 100 * H * (c.vol ?? 1)); x.fillRect(i, (H - Math.min(H, hh)) / 2, 1, Math.min(H, hh)); }
  }
  function head(keep) {
    ph.style.left = X(S.t) + "px"; if (S.playing || !keep) { const l = scr.scrollLeft, w = scr.clientWidth, x = X(S.t); if (x < l || x > l + w - 30) scr.scrollLeft = S.playing ? x - 40 : Math.max(0, x - w / 2); }
  }
  /* --- ajuste (imán) --- */
  function snapT(t, skip) {
    if (!S.snap) return { t, hit: null }; const th = 9 / S.zoom, pts = [0, S.t]; S.P.tracks.forEach(tr => tr.clips.forEach(c => { if (!skip.includes(c.id)) pts.push(c.start, c.start + c.dur); }));
    let best = null; for (const p of pts) if (Math.abs(p - t) < th && (best === null || Math.abs(p - t) < Math.abs(best - t))) best = p; return best === null ? { t, hit: null } : { t: best, hit: best };
  }
  function showSnap(t) { if (t === null) snapl.classList.add("hide"); else { snapl.classList.remove("hide"); snapl.style.left = X(t) + "px"; } }
  const rowAt = y => rows.find(r => y >= r.top && y < r.top + r.h) || (y < 0 ? rows[0] : rows[rows.length - 1]);
  /* --- punteros --- */
  ruler.addEventListener("pointerdown", e => { ruler.setPointerCapture(e.pointerId); const mv = ev => Engine.seek(snapT(T(evx(ev)), []).t, true); mv(e); ruler.onpointermove = mv; ruler.onpointerup = () => { ruler.onpointermove = null; }; });
  inn.addEventListener("pointerdown", e => {
    if (e.target.closest("#ruler")) return; const ce = e.target.closest(".cl"), hd = e.target.closest(".hd");
    if (!ce) { if (!e.shiftKey) { S.sel = []; render(); UI.sync(); } if (e.target.closest(".trk") || e.target === inn) { Engine.seek(T(evx(e))); inn.setPointerCapture(e.pointerId); const mv = ev => Engine.seek(snapT(T(evx(ev)), []).t, true); inn.onpointermove = mv; inn.onpointerup = () => inn.onpointermove = null; } return; }
    const id = ce.dataset.id, f = findClip(id); if (!f) return; if (f.t.lock) return toast("Pista bloqueada");
    const touch = e.pointerType === "touch", was = S.sel.includes(id);
    if (e.shiftKey || e.ctrlKey || e.metaKey) S.sel = was ? S.sel.filter(q => q !== id) : [...S.sel, id]; else if (!was) S.sel = [id];
    UI.sync(); if (touch && !was) { render(); return; }
    const mode = hd ? hd.dataset.h : "move", sel = S.sel.length ? S.sel : [id], x0 = evx(e), y0 = evy(e);
    drag = { mode, id, x0, y0, moved: false, orig: sel.map(q => { const o = findClip(q); return { id: q, start: o.c.start, dur: o.c.dur, in: o.c.in || 0, tid: o.t.id, kf: J(o.c.kf || {}) }; }), pushed: false };
    inn.setPointerCapture(e.pointerId); e.preventDefault();
  });
  inn.addEventListener("pointermove", e => {
    if (!drag) return; const dx = evx(e) - drag.x0, dy = evy(e) - drag.y0; if (!drag.moved && Math.abs(dx) < 3 && Math.abs(dy) < 3) return;
    if (!drag.pushed) { push(); drag.pushed = true; } drag.moved = true; const ids = drag.orig.map(o => o.id), lead = drag.orig.find(o => o.id === drag.id);
    if (drag.mode === "move") {
      let ns = lead.start + T(dx); const a = snapT(ns, ids), b = snapT(ns + lead.dur, ids); let hit = a.hit; if (a.hit !== null) ns = a.t; else if (b.hit !== null) { ns = b.t - lead.dur; hit = b.hit; } ns = Math.max(0, ns); showSnap(hit); const delta = ns - lead.start;
      const row = rowAt(evy(e)); drag.orig.forEach(o => { const q = findClip(o.id); q.c.start = Math.max(0, o.start + delta); });
      if (row && drag.orig.length === 1) { const q = findClip(drag.id), ok = (q.c.kind === "audio") === (row.t.kind === "audio") && ((q.c.kind === "text") === (row.t.kind === "text")); if (ok && row.t.id !== q.t.id && !row.t.lock) { q.t.clips.splice(q.t.clips.indexOf(q.c), 1); row.t.clips.push(q.c); } }
    } else {
      const q = findClip(drag.id), c = q.c, o = lead, m = S.lib[c.media], sp = c.kind === "video" || c.kind === "audio" ? (c.speed || 1) : 1;
      if (drag.mode === "l") {
        let ns = snapT(o.start + T(dx), ids); showSnap(ns.hit); let t0 = clamp(ns.t, 0, o.start + o.dur - .1), d = t0 - o.start; if (c.kind === "video" || c.kind === "audio") { d = Math.max(d, -(o.in) / sp); t0 = o.start + d; } c.start = t0; c.dur = o.dur - d; if (c.kind === "video" || c.kind === "audio") c.in = o.in + d * sp;
      } else {
        let ne = snapT(o.start + o.dur + T(dx), ids); showSnap(ne.hit); let dur = Math.max(.1, ne.t - o.start); if (m && (c.kind === "video" || c.kind === "audio") && !c.freeze) dur = Math.min(dur, (m.dur - o.in) / sp); c.dur = dur;
      }
    }
    render();
  });
  const end = () => { if (!drag) return; const d = drag; drag = null; showSnap(null); if (d.moved) { S.dirty = true; render(); UI.sync(); Engine.invalidate(); Engine.draw(); } };
  inn.addEventListener("pointerup", end); inn.addEventListener("pointercancel", end);
  inn.addEventListener("dblclick", e => { const ce = e.target.closest(".cl"); if (ce) { const f = findClip(ce.dataset.id); if (f && f.c.kind === "text") UI.openText(f.c); } });
  scr.addEventListener("scroll", () => { heads.scrollTop = scr.scrollTop; });
  scr.addEventListener("wheel", e => { if (e.ctrlKey || e.metaKey) { e.preventDefault(); setZoom(S.zoom * (e.deltaY < 0 ? 1.15 : 1 / 1.15), e.clientX - scr.getBoundingClientRect().left); } }, { passive: false });
  /* pellizco táctil */
  const ptr = new Map(); let pinch = null;
  scr.addEventListener("pointerdown", e => { if (e.pointerType !== "touch") return; ptr.set(e.pointerId, e.clientX); if (ptr.size === 2) { const [a, b] = [...ptr.values()]; pinch = { d: Math.abs(a - b), z: S.zoom }; drag = null; } });
  scr.addEventListener("pointermove", e => { if (!ptr.has(e.pointerId)) return; ptr.set(e.pointerId, e.clientX); if (pinch && ptr.size === 2) { const [a, b] = [...ptr.values()]; setZoom(pinch.z * Math.abs(a - b) / Math.max(10, pinch.d), (a + b) / 2 - scr.getBoundingClientRect().left); } });
  const pe = e => { ptr.delete(e.pointerId); if (ptr.size < 2) pinch = null; }; scr.addEventListener("pointerup", pe); scr.addEventListener("pointercancel", pe);
  /* arrastrar desde la biblioteca */
  scr.addEventListener("dragover", e => {
    if (![...e.dataTransfer.types].includes("text/pe-media")) return; e.preventDefault(); const row = rowAt(evy(e)), m = S.lib[S.dragMedia]; if (!row) return;
    ghost.classList.remove("hide"); const t = snapT(Math.max(0, T(evx(e))), []).t; ghost.style.left = X(t) + "px"; ghost.style.top = 26 + row.top + 4 + "px"; ghost.style.height = row.h - 8 + "px"; ghost.style.width = X(m ? Math.min(m.dur || 5, 60) : 3) + "px";
  });
  scr.addEventListener("dragleave", () => ghost.classList.add("hide"));
  scr.addEventListener("drop", e => { ghost.classList.add("hide"); const id = e.dataTransfer.getData("text/pe-media"); if (!id) return; e.preventDefault(); const row = rowAt(evy(e)); Ops.addMedia(id, snapT(Math.max(0, T(evx(e))), []).t, row && row.t.id); });
  new ResizeObserver(() => render()).observe(scr);
  return { render, refresh, head, setZoom, fit: () => { const e = projEnd() || 10; setZoom((scr.clientWidth - 40) / e); scr.scrollLeft = 0; }, scr };
})();

/* ---------------------------------------------------------------- operaciones */
const Ops = (() => {
  const trackFor = (kind, tid) => { let t = tid && S.P.tracks.find(q => q.id === tid); const want = kind === "audio" ? "audio" : kind === "text" ? "text" : "video"; if (t && t.kind === want && !t.lock) return t; t = S.P.tracks.find(q => q.kind === want && !q.lock); if (!t) { t = { id: uid(), kind: want, name: { video: "Vídeo", audio: "Audio", text: "Texto" }[want] + " " + (S.P.tracks.filter(q => q.kind === want).length + 1), clips: [] }; S.P.tracks.push(t); } return t; };
  const base = (kind, media, start, dur, extra) => Object.assign({ id: uid(), kind, media, start, dur, in: 0, speed: 1, vol: 1, fit: "contain", tf: { x: 0, y: 0, s: 1, r: 0, o: 1 }, fx: [], kf: {} }, extra || {});
  function addMedia(mid, at, tid) {
    const m = S.lib[mid]; if (!m) return; if (m.kind === "cube") return toast("Los archivos .cube se aplican desde Efectos → LUT.");
    const kind = m.kind === "video" ? "video" : m.kind === "audio" ? "audio" : "image", t = trackFor(kind, tid), start = at ?? S.t;
    mutate(() => {
      const dur = m.kind === "image" ? 5 : Math.max(.2, m.dur), c = base(kind, mid, start, dur, kind === "video" || kind === "image" ? { fit: S.P.tracks.some(q => q.clips.length) ? "contain" : (m.w && m.h && (m.w >= m.h) === (S.P.w >= S.P.h) ? "cover" : "contain") } : {});
      if (!S.P.tracks.some(q => q.clips.length) && m.w && m.h && kind !== "audio") { const r = m.w / m.h; if (Math.abs(r - 16 / 9) < .1) { S.P.w = 1920; S.P.h = 1080; } else if (Math.abs(r - 9 / 16) < .1) { S.P.w = 1080; S.P.h = 1920; } else if (Math.abs(r - 1) < .05) { S.P.w = S.P.h = 1080; } c.fit = "cover"; Engine.size(); }
      t.clips.push(c); S.sel = [c.id];
      if (kind === "video" && m.hasAudio && !m.noaudio) { /* el audio del vídeo suena desde el propio clip */ }
    });
    toast(`Añadido: ${m.name}`);
  }
  const targets = () => { const s = selClips(); return s.length ? s : S.P.tracks.filter(t => !t.lock).flatMap(t => t.clips.filter(c => S.t > c.start + .01 && S.t < c.start + c.dur - .01).map(c => ({ c, t }))); };
  function splitAt(c, t, tr) {
    const at = S.t - c.start; if (at <= .02 || at >= c.dur - .02) return null; const r = J(c); r.id = uid(); r.start = S.t; r.dur = c.dur - at; r.tr = null; r.fadeIn = 0;
    if (c.kind === "video" || c.kind === "audio") r.in = (c.in || 0) + at * (c.speed || 1);
    for (const p in (r.kf || {})) r.kf[p] = r.kf[p].map(k => ({ ...k, t: +(k.t - at).toFixed(3) })); c.dur = at; c.fadeOut = 0; tr.clips.push(r); return r;
  }
  const ripple = (tr, from, d, skip) => tr.clips.forEach(c => { if (c.start >= from - 1e-6 && !skip.includes(c.id)) c.start = Math.max(0, c.start + d); });
  const ANIM = {
    in: { fade: { o: [[0, 0], [.5, 1]] }, pop: { s: [[0, .6], [.35, 1.06], [.5, 1]], o: [[0, 0], [.2, 1]] }, left: { x: [[0, -.6], [.5, 0]], o: [[0, 0], [.25, 1]] }, right: { x: [[0, .6], [.5, 0]], o: [[0, 0], [.25, 1]] }, up: { y: [[0, .4], [.5, 0]], o: [[0, 0], [.25, 1]] }, spin: { r: [[0, -90], [.55, 0]], s: [[0, .5], [.55, 1]], o: [[0, 0], [.3, 1]] }, zoom: { s: [[0, 1.5], [.6, 1]], o: [[0, 0], [.3, 1]] }, bounce: { s: [[0, 0], [.3, 1.18], [.45, .94], [.6, 1]] } },
    out: { fade: { o: [[0, 1], [.5, 0]] }, shrink: { s: [[0, 1], [.5, .5]], o: [[0, 1], [.5, 0]] }, left: { x: [[0, 0], [.5, -.6]], o: [[.25, 1], [.5, 0]] }, right: { x: [[0, 0], [.5, .6]], o: [[.25, 1], [.5, 0]] }, down: { y: [[0, 0], [.5, .4]], o: [[.25, 1], [.5, 0]] }, spin: { r: [[0, 0], [.5, 90]], s: [[0, 1], [.5, .5]], o: [[.2, 1], [.5, 0]] }, zoom: { s: [[0, 1], [.5, 1.6]], o: [[.2, 1], [.5, 0]] } }
  };
  function putKf(c, prop, pts, from, to) {
    c.kf = c.kf || {}; const keep = (c.kf[prop] || []).filter(k => k.t < from - 1e-3 || k.t > to + 1e-3); const base = (c.tf || {})[prop] ?? (prop === "s" || prop === "o" ? 1 : 0);
    if (!keep.length && from > 0.01) keep.push({ t: 0, v: base, e: "linear" });
    c.kf[prop] = [...keep, ...pts].sort((a, b) => a.t - b.t); const a = c.kf[prop], rest = a.filter(k => k.t > to + 1e-3);
  }
  function anim(kind, name, c) {
    const D = .5; mutate(() => {
      if (kind === "in" || kind === "out") {
        const def = ANIM[kind][name]; for (const p in def) {
          const from = kind === "in" ? 0 : c.dur - D, pts = def[p].map(([t, v]) => ({ t: +(from + t).toFixed(3), v, e: kind === "in" ? "out" : "in" }));
          const base = (c.tf || {})[p] ?? (p === "s" || p === "o" ? 1 : 0); c.kf = c.kf || {};
          let a = (c.kf[p] || []).filter(k => kind === "in" ? k.t > D + 1e-3 : k.t < c.dur - D - 1e-3);
          if (kind === "in") { pts[pts.length - 1].v = (pts[pts.length - 1].v === 1 && (p === "s" || p === "o")) ? base : pts[pts.length - 1].v; pts.forEach(q => { if (p === "o" && q.v === 1) q.v = base; if (p === "s" && q.v === 1) q.v = base; }); if (!a.length) a.push({ t: +(c.dur).toFixed(3), v: base, e: "linear" }); }
          else { pts.forEach(q => { if ((p === "o" || p === "s") && q.v === 1) q.v = base; }); if (!a.length) a.unshift({ t: 0, v: base, e: "linear" }); }
          c.kf[p] = [...a, ...pts].sort((x, y) => x.t - y.t);
        }
      } else {
        c.kf = c.kf || {}; const d = c.dur, mk = (n, f) => { const out = []; for (let t = 0; t <= d + 1e-6; t += .5) out.push({ t: +t.toFixed(3), v: f(t), e: "inout" }); return out; };
        if (name === "pulse") c.kf.s = mk(0, t => (c.tf.s ?? 1) * (Math.round(t * 2) % 2 ? 1.07 : 1)); else if (name === "float") c.kf.y = mk(0, t => (c.tf.y || 0) + (Math.round(t * 2) % 4 < 2 ? -.012 : .012));
        else if (name === "rotate") c.kf.r = [{ t: 0, v: c.tf.r || 0, e: "linear" }, { t: d, v: (c.tf.r || 0) + 360 * d / 12, e: "linear" }]; else if (name === "zoomslow") c.kf.s = [{ t: 0, v: c.tf.s ?? 1, e: "linear" }, { t: d, v: (c.tf.s ?? 1) * 1.2, e: "linear" }];
        else if (name === "drift") c.kf.x = [{ t: 0, v: c.tf.x || 0, e: "linear" }, { t: d, v: (c.tf.x || 0) + .05, e: "linear" }]; else if (name === "wobble") c.kf.r = mk(0, t => (c.tf.r || 0) + (Math.round(t * 2) % 2 ? 3 : -3));
      }
    }); toast("Animación aplicada");
  }
  function transition(c, t, type, dur) {
    mutate(() => {
      const prev = t.clips.filter(q => q.id !== c.id && q.start < c.start + 1e-6).sort((a, b) => b.start - a.start)[0];
      if (type === "none") { c.tr = null; return; }
      dur = Math.max(.1, Math.min(dur, c.dur - .05));
      if (prev) { const pe = prev.start + prev.dur; if (Math.abs(pe - c.start) < .06) { dur = Math.min(dur, prev.dur - .05); const set = t.clips.filter(q => q.start >= c.start - 1e-6).map(q => q.id); ripple(t, c.start, -dur, []); } else if (pe > c.start) dur = Math.min(dur, pe - c.start); }
      c.tr = { type, dur: +dur.toFixed(2) };
    }); toast("Transición aplicada");
  }
  async function silences(c, t) {
    const m = S.lib[c.media]; if (!m || !m.hasAudio) return toast("Ese clip no tiene audio.");
    toast("Buscando silencios…", 8000); let r; try { r = await api(`/api/pe/silence/${m.id}?db=-35&min=0.45`); } catch (e) { return toast(e.message); }
    const sp = c.speed || 1, a = c.in || 0, b = a + c.dur * sp, keep = []; let cur = a;
    for (const s of r.silences) { const ss = Math.max(s.s + .08, a), se = Math.min(s.e - .08, b); if (se <= ss) continue; if (ss - cur > .15) keep.push([cur, ss]); cur = Math.max(cur, se); }
    if (b - cur > .15) keep.push([cur, b]); if (keep.length <= 1 && keep[0] && Math.abs(keep[0][1] - keep[0][0] - (b - a)) < .3) return toast("No encontré silencios largos en ese clip.");
    mutate(() => {
      const old = c.dur; let cursor = c.start; const neu = keep.map(([s, e]) => { const n = J(c); n.id = uid(); n.in = s; n.dur = (e - s) / sp; n.start = cursor; n.kf = {}; n.tr = null; cursor += n.dur; return n; });
      t.clips.splice(t.clips.indexOf(c), 1); ripple(t, c.start + old - 1e-6, cursor - c.start - old, []); t.clips.push(...neu); S.sel = neu.map(n => n.id);
    }); toast(`Silencios eliminados: ${keep.length} fragmentos`);
  }
  function run(a) {
    const T = targets();
    switch (a) {
      case "split": { if (!T.length) return toast("Pon el cabezal sobre un clip (o selecciónalo)."); mutate(() => { const ns = []; T.forEach(({ c, t }) => { const r = splitAt(c, S.t, t); if (r) ns.push(r.id); }); if (ns.length) S.sel = ns; }); break; }
      case "del": case "rdel": { const s = selClips(); if (!s.length) return toast("Selecciona un clip."); mutate(() => s.forEach(({ c, t }) => { t.clips.splice(t.clips.indexOf(c), 1); if (a === "rdel") ripple(t, c.start + c.dur - 1e-6, -c.dur, []); }));  S.sel = []; afterEdit(true); break; }
      case "dup": { const s = selClips(); if (!s.length) return toast("Selecciona un clip."); mutate(() => { const ns = []; s.forEach(({ c, t }) => { const n = J(c); n.id = uid(); n.start = c.start + c.dur; n.tr = null; t.clips.push(n); ns.push(n.id); }); S.sel = ns; }); break; }
      case "detach": { const s = selClips().filter(x => x.c.kind === "video" && S.lib[x.c.media] && S.lib[x.c.media].hasAudio); if (!s.length) return toast("Selecciona un clip de vídeo con audio."); mutate(() => s.forEach(({ c }) => { const at = trackFor("audio"), n = base("audio", c.media, c.start, c.dur, { in: c.in, speed: c.speed, vol: c.vol, eq: J(c.eq || {}), fadeIn: c.fadeIn, fadeOut: c.fadeOut, denoise: c.denoise }); c.mute = true; at.clips.push(n); })); toast("Audio separado en una pista de audio"); break; }
      case "freeze": { const s = one(); const f = s || (T.length === 1 ? T[0] : null); if (!f || f.c.kind !== "video") return toast("Selecciona un clip de vídeo y pon el cabezal en el fotograma."); mutate(() => { const { c, t } = f, at = S.t - c.start, r = splitAt(c, S.t, t) || null, src = (c.in || 0) + Math.max(0, at) * (c.speed || 1), F = J(c); F.id = uid(); F.start = S.t; F.dur = 2; F.freeze = true; F.in = src; F.kf = {}; F.speed = 1; F.tr = null; F.mute = true; F.fadeIn = 0; F.fadeOut = 0; if (r) { ripple(t, S.t - 1e-6, 2, [F.id, c.id]); r.start += 0; } t.clips.push(F); S.sel = [F.id]; }); break; }
      case "snap": S.snap = !S.snap; TL.render(); toast("Imán " + (S.snap ? "activado" : "desactivado")); break;
      case "addv": mutate(() => S.P.tracks.push({ id: uid(), kind: "video", name: "Vídeo " + (S.P.tracks.filter(q => q.kind === "video").length + 1), clips: [] })); break;
      case "adda": mutate(() => S.P.tracks.push({ id: uid(), kind: "audio", name: "Audio " + (S.P.tracks.filter(q => q.kind === "audio").length + 1), clips: [] })); break;
      case "addt": mutate(() => S.P.tracks.push({ id: uid(), kind: "text", name: "Texto " + (S.P.tracks.filter(q => q.kind === "text").length + 1), clips: [] })); break;
      case "zin": TL.setZoom(S.zoom * 1.4); break; case "zout": TL.setZoom(S.zoom / 1.4); break; case "zfit": TL.fit(); break;
      case "silence": { const f = one(); if (!f || !["video", "audio"].includes(f.c.kind)) return toast("Selecciona un clip con audio."); silences(f.c, f.t); break; }
    }
  }
  function speed(c, t, sp) { sp = clamp(sp, .1, 16); mutate(() => { const span = c.dur * (c.speed || 1); c.speed = sp; c.dur = +(span / sp).toFixed(3); if (c.fadeIn > c.dur) c.fadeIn = 0; }); }
  return { run, addMedia, anim, transition, speed, trackFor, base, splitAt, ripple, ANIM };
})();
