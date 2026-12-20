"use strict";
/* PRO VIDEO EDITOR · núcleo: estado, proyecto, fotogramas clave, color, texto y motor de vista previa (canvas). */
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const uid = () => Math.random().toString(36).slice(2, 10);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const J = o => JSON.parse(JSON.stringify(o));
const IC = {
  play: "M7 4l13 8-13 8z", pause: "M7 4h3v16H7zM14 4h3v16h-3z", stepb: "M6 5v14M18 5l-9 7 9 7z", stepf: "M18 5v14M6 5l9 7-9 7z", scissors: "M6 6a3 3 0 100 .01M6 18a3 3 0 100 .01M8.5 8l11 11M8.5 16L19.5 5",
  trash: "M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13", copy: "M9 9h11v11H9zM5 15V4h11", undo: "M9 14L4 9l5-5M4 9h10a6 6 0 010 12h-3", redo: "M15 14l5-5-5-5M20 9H10a6 6 0 000 12h3",
  plus: "M12 5v14M5 12h14", minus: "M5 12h14", film: "M4 4h16v16H4zM8 4v16M16 4v16M4 9h4M4 15h4M16 9h4M16 15h4", music: "M9 18V5l11-2v13M9 18a3 3 0 11-6 0 3 3 0 016 0zM20 16a3 3 0 11-6 0 3 3 0 016 0z",
  text: "M5 6V4h14v2M12 4v16M9 20h6", image: "M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4M9 9.5a1 1 0 100 .01", wand: "M4 20L16 8M14 6l1-3 1 3 3 1-3 1-1 3-1-3-3-1zM18 14l.7-2 .7 2 2 .7-2 .7-.7 2-.7-2-2-.7z",
  zoom: "M11 4a7 7 0 100 14 7 7 0 000-14zM21 21l-5-5M8 11h6M11 8v6", lock: "M6 11h12v9H6zM8 11V8a4 4 0 018 0v3", unlock: "M6 11h12v9H6zM8 11V8a4 4 0 017.5-2", eye: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 100 6 3 3 0 000-6z",
  eyeoff: "M3 3l18 18M10 5.2A9 9 0 0112 5c6 0 10 7 10 7a17 17 0 01-3 3.6M6 7C3.5 8.8 2 12 2 12s4 7 10 7a9 9 0 004-1", vol: "M4 9v6h4l5 4V5L8 9zM16 9a4 4 0 010 6M19 6a8 8 0 010 12", mute: "M4 9v6h4l5 4V5L8 9zM17 9l5 6M22 9l-5 6",
  mic: "M12 3a3 3 0 00-3 3v6a3 3 0 006 0V6a3 3 0 00-3-3zM6 11a6 6 0 0012 0M12 17v4", save: "M5 4h12l3 3v13H5zM8 4v5h7V4M8 20v-6h8v6", download: "M12 4v11M7 11l5 5 5-5M5 20h14", folder: "M3 6h7l2 2h9v11H3z",
  search: "M11 4a7 7 0 100 14 7 7 0 000-14zM21 21l-5-5", layers: "M12 3l9 5-9 5-9-5zM3 13l9 5 9-5M3 17l9 5 9-5", fx: "M12 3l2.5 6 6.5.5-5 4.3 1.6 6.4L12 16.8 6.4 20.2 8 13.8 3 9.5l6.5-.5z",
  trans: "M3 7h6l3 5-3 5H3M21 7h-6l-3 5 3 5h6", anim: "M5 19c4 0 3-14 7-14s3 14 7 14", split: "M12 3v18M7 8l-4 4 4 4M17 8l4 4-4 4", link: "M10 14a4 4 0 005.7 0l3-3a4 4 0 00-5.7-5.7l-1 1M14 10a4 4 0 00-5.7 0l-3 3a4 4 0 005.7 5.7l1-1",
  settings: "M12 9a3 3 0 100 6 3 3 0 000-6zM19 12l2-1-2-4-2 .7-1.5-1L15 4H9l-.5 2.7-1.5 1L5 7 3 11l2 1v0l-2 1 2 4 2-.7 1.5 1L9 20h6l.5-2.7 1.5-1 2 .7 2-4z", prop: "M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0M14 4v4M8 10v4M16 16v4",
  check: "M5 12l5 5 9-10", x: "M6 6l12 12M18 6L6 18", full: "M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5", cmd: "M8 6a2 2 0 10-2 2h12a2 2 0 10-2-2v12a2 2 0 102-2H6a2 2 0 102 2z", target: "M12 3v4M12 17v4M3 12h4M17 12h4M12 8a4 4 0 100 8 4 4 0 000-8z",
  speed: "M4 18a8 8 0 1116 0M12 18l4-6", freeze: "M12 2v20M4 6l16 12M20 6L4 18", mirror: "M12 3v18M8 7L3 12l5 5zM16 7l5 5-5 5z", detach: "M4 14l4-4M16 6l4-4M9 15l-3 3a3 3 0 004 4l3-3M15 9l3-3a3 3 0 00-4-4l-3 3", sub: "M3 5h18v14H3zM7 14h4M13 14h4M7 10h2M12 10h5",
  chev: "M9 6l6 6-6 6", mask: "M4 4h16v16H4zM12 8a4 4 0 100 8 4 4 0 000-8z", key: "M3 3h18v18H3zM8 16l4-8 4 8M9.5 13h5", stab: "M4 12h4l2-6 4 12 2-6h4", rec: "M12 7a5 5 0 100 10 5 5 0 000-10z"
};
const ic = (n, s) => `<svg class="i" viewBox="0 0 24 24"${s ? ` style="width:${s}px;height:${s}px"` : ""}><path d="${IC[n] || IC.x}"/></svg>`;
const DIAMOND = '<svg viewBox="0 0 12 12"><path d="M6 0.5L11.5 6 6 11.5 0.5 6z"/></svg>';

async function api(url, o = {}) {
  const opt = { method: o.method || (o.json || o.body ? "POST" : "GET") };
  if (o.json) { opt.headers = { "Content-Type": "application/json" }; opt.body = JSON.stringify(o.json); }
  if (o.body) opt.body = o.body;
  const r = await fetch(url, opt);
  let d = null; try { d = await r.json(); } catch (e) { }
  if (!r.ok) throw new Error((d && d.error) || `Error ${r.status}`);
  return d;
}
let toastT;
function toast(m, ms = 2600) { const t = $("#toast"); t.textContent = m; t.classList.add("on"); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove("on"), ms); }
const fmtT = (s, fps) => { s = Math.max(0, s); const f = Math.floor((s % 1) * (fps || 30) + 1e-6), t = Math.floor(s), m = Math.floor(t / 60), h = Math.floor(m / 60); return (h ? h + ":" + String(m % 60).padStart(2, "0") : m) + ":" + String(t % 60).padStart(2, "0") + ":" + String(f).padStart(2, "0"); };
const fmtD = s => { s = Math.round(s); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); };

/* ---------------------------------------------------------------- estado y proyecto */
const ASPECTS = { "16:9": [1920, 1080], "9:16": [1080, 1920], "1:1": [1080, 1080], "4:5": [1080, 1350], "21:9": [2560, 1080] };
const newProject = (w = 1080, h = 1920) => ({
  v: 1, id: "", name: "Proyecto sin título", w, h, fps: 30, bg: "#000000", media: {},
  tracks: [{ id: uid(), kind: "video", name: "Vídeo 1", clips: [] }, { id: uid(), kind: "audio", name: "Audio 1", clips: [] }]
});
const S = {
  P: newProject(), lib: {}, cat: { fx: [], tr: [], looks: {}, fonts: [] }, sel: [], t: 0, playing: false, zoom: 70, snap: true, qual: 540,
  hist: [], fut: [], dirty: false, tab: "media", vol: 1, track: null, pickTrack: null
};
const findClip = id => { for (const t of S.P.tracks) { const c = t.clips.find(c => c.id === id); if (c) return { c, t }; } return null; };
const selClips = () => S.sel.map(findClip).filter(Boolean);
const one = () => { const s = selClips(); return s.length === 1 ? s[0] : null; };
const projEnd = () => Math.max(0, ...S.P.tracks.flatMap(t => t.clips.map(c => c.start + c.dur)));
const frame = () => 1 / (S.P.fps || 30);

function push() { S.hist.push(JSON.stringify(S.P)); if (S.hist.length > 120) S.hist.shift(); S.fut = []; S.dirty = true; }
function undo() { if (!S.hist.length) return; S.fut.push(JSON.stringify(S.P)); S.P = JSON.parse(S.hist.pop()); afterEdit(true); }
function redo() { if (!S.fut.length) return; S.hist.push(JSON.stringify(S.P)); S.P = JSON.parse(S.fut.pop()); afterEdit(true); }
function mutate(fn, full = true) { push(); fn(); afterEdit(full); }
function afterEdit(full) {
  S.sel = S.sel.filter(id => findClip(id));
  S.dirty = true; if ((typeof TL!=="undefined")) { full ? TL.render() : TL.refresh(); } if ((typeof UI!=="undefined")) { UI.fit(); UI.sync(); }
  Engine.invalidate(); Engine.draw();
}

/* ---------------------------------------------------------------- fotogramas clave y transiciones (igual que proeditor.py) */
const EASE = { linear: p => p, in: p => p * p, out: p => 1 - (1 - p) * (1 - p), inout: p => p * p * (3 - 2 * p), hold: p => 0 };
function evalKf(kfs, base, t) {
  if (!kfs || kfs.length < 2) return base;
  const k = [...kfs].sort((a, b) => a.t - b.t);
  if (t < k[0].t) return k[0].v;
  for (let i = 0; i < k.length - 1; i++) {
    if (t < k[i + 1].t) { const a = k[i], b = k[i + 1], p = (t - a.t) / Math.max(1e-6, b.t - a.t); return a.v + (b.v - a.v) * (EASE[a.e || "linear"] || EASE.linear)(p); }
  }
  return k[k.length - 1].v;
}
const TRM = {
  fade: { fade: 1 }, dissolve: { fade: 1, s: [[0, 1.08, "out"], [1, 1, "linear"]] }, zoom: { fade: .4, s: [[0, 2.5, "out"], [1, 1, "linear"]] },
  slide: { x: [[0, 1, "out"], [1, 0, "linear"]] }, slideup: { y: [[0, 1, "out"], [1, 0, "linear"]] }, wipe: { wipe: 1 },
  spin: { fade: .5, r: [[0, -180, "out"], [1, 0, "linear"]], s: [[0, .2, "out"], [1, 1, "linear"]] }, blur: { fade: 1, blur: [18, 9, 3] },
  glitch: { rgb: 1, x: [[0, .04, "hold"], [.25, -.03, "hold"], [.5, .02, "hold"], [.75, -.01, "hold"], [1, 0, "linear"]] },
  flash: { hold: .5, flash: "white" }, cine: { hold: .5, flash: "black", s: [[0, 1.12, "out"], [1, 1, "linear"]] }
};
const modEval = (pts, d, tl, neutral) => tl >= d ? neutral : evalKf(pts.map(([p, v, e]) => ({ t: p * d, v, e })), 0, tl);
function props(c, t) {
  const tl = t - c.start, kf = c.kf || {}, tf = c.tf || {};
  let x = evalKf(kf.x, tf.x || 0, tl), y = evalKf(kf.y, tf.y || 0, tl), s = evalKf(kf.s, tf.s ?? 1, tl), r = evalKf(kf.r, tf.r || 0, tl), o = evalKf(kf.o, tf.o ?? 1, tl);
  const M = c.tr && TRM[c.tr.type], trd = M ? Math.max(.05, c.tr.dur || .6) : 0;
  let hold = 0, blurSig = 0, rgb = 0, wipe = null, flash = null;
  if (M) {
    if (M.x) x += modEval(M.x, trd, tl, 0); if (M.y) y += modEval(M.y, trd, tl, 0);
    if (M.s) s *= modEval(M.s, trd, tl, 1); if (M.r) r += modEval(M.r, trd, tl, 0);
    hold = trd * (M.hold || 0);
    if (M.blur && tl < trd) blurSig = M.blur[Math.min(M.blur.length - 1, Math.floor(tl / trd * M.blur.length))];
    if (M.rgb && tl < trd) rgb = 14;
    if (M.wipe) wipe = clamp(tl / trd, 0, 1);
    if (M.flash && tl < trd) { const h = trd / 2; flash = { c: M.flash, a: tl < h ? tl / h : 1 - (tl - h) / h }; }
  }
  const sh = (c.fx || []).find(f => f.id === "shake" && f.on !== false);
  if (sh) { const a = sh.p.amount ?? .4; s *= 1 + .05 * a; x += .012 * a * Math.sin(41 * t); y += .012 * a * Math.cos(53 * t); }
  let fi = c.fadeIn || 0, fo = c.fadeOut || 0;
  if (M && M.fade) fi = Math.max(fi, trd * M.fade);
  if (fi > 0 && tl < fi) o *= tl / fi;
  if (fo > 0 && tl > c.dur - fo) o *= Math.max(0, (c.dur - tl) / fo);
  return { x, y, s, r, o, hidden: tl < hold, blurSig, rgb, wipe, flash, tl };
}
function volAt(c, t, track) {
  const tl = t - c.start; let v = evalKf((c.kf || {}).vol, c.vol ?? 1, tl) * (track.vol ?? 1);
  if (c.fadeIn > 0 && tl < c.fadeIn) v *= tl / c.fadeIn; if (c.fadeOut > 0 && tl > c.dur - c.fadeOut) v *= Math.max(0, (c.dur - tl) / c.fadeOut);
  return Math.max(0, v);
}
/* alta/baja de un fotograma clave en la propiedad `prop` al tiempo del cabezal; `val` = valor actual */
function kfToggle(c, prop, val) {
  const tl = +(S.t - c.start).toFixed(3); c.kf = c.kf || {}; const a = c.kf[prop] = c.kf[prop] || [];
  const i = a.findIndex(k => Math.abs(k.t - tl) < frame() / 2);
  if (i >= 0) a.splice(i, 1); else a.push({ t: tl, v: val, e: "inout" });
  a.sort((x, y) => x.t - y.t);
  if (a.length === 1) { setBase(c, prop, a[0].v); }
  if (!a.length) delete c.kf[prop];
}
const setBase = (c, prop, v) => { if (prop === "vol") c.vol = v; else { c.tf = c.tf || {}; c.tf[prop] = v; } };
function setProp(c, prop, v) {
  const tl = S.t - c.start, a = (c.kf || {})[prop];
  if (a && a.length >= 2) {
    let k = a.find(k => Math.abs(k.t - tl) < frame() / 2);
    if (!k) { k = { t: +tl.toFixed(3), v, e: "inout" }; a.push(k); a.sort((x, y) => x.t - y.t); }
    k.v = v;
  } else setBase(c, prop, v);
}
const getProp = (c, prop, t) => prop === "vol" ? evalKf((c.kf || {}).vol, c.vol ?? 1, t - c.start) : evalKf((c.kf || {})[prop], (c.tf || {})[prop] ?? (prop === "s" || prop === "o" ? 1 : 0), t - c.start);

/* ---------------------------------------------------------------- color (misma fórmula que colorfn en proeditor.py) */
function cfn(P, r, g, b) {
  const c = v => v < 0 ? 0 : v > 1 ? 1 : v, gain = P.gain || [1, 1, 1], lift = P.lift || [0, 0, 0], temp = (P.temp || 0) / 400, tint = (P.tint || 0) / 500;
  const rgb = [r * (1 + temp), g * (1 - tint), b * (1 - temp)], l0 = c(.2126 * rgb[0] + .7152 * rgb[1] + .0722 * rgb[2]), out = [];
  for (let i = 0; i < 3; i++) {
    let v = c(rgb[i]) + (P.br || 0); v = (v - .5) * (P.con ?? 1) + .5; v = c(v); v = Math.pow(v, 1 / Math.max(.05, P.gam ?? 1));
    v = v + (P.sh || 0) / 100 * .25 * Math.pow(1 - l0, 2) + (P.hi || 0) / 100 * .25 * l0 * l0; v = v * gain[i] + lift[i] * (1 - v); out.push(c(v));
  }
  const l = .2126 * out[0] + .7152 * out[1] + .0722 * out[2], s = P.sat ?? 1;
  return out.map(v => c(l + (v - l) * s));
}
function fxP(fx) {
  const p = fx.p || {};
  if (fx.id === "color") return { br: p.brightness || 0, con: p.contrast ?? 1, sat: p.saturation ?? 1, gam: p.gamma ?? 1, temp: p.temperature || 0, tint: p.tint || 0, sh: p.shadows || 0, hi: p.highlights || 0 };
  const L = Object.assign({}, S.cat.looks[p.look || "warm"] || {}); return L;
}
/* aplica color/LUT con tabla 3D 17³ (igual que el .cube que genera el servidor) */
const lutCache = new Map();
function lut3(fx) {
  const key = JSON.stringify([fx.id, fx.p]); if (lutCache.has(key)) return lutCache.get(key);
  const n = 17, d = new Float32Array(n * n * n * 3), P = fxP(fx), am = fx.id === "lut" ? (fx.p.amount ?? 1) : 1; let i = 0;
  for (let b = 0; b < n; b++) for (let g = 0; g < n; g++) for (let r = 0; r < n; r++) {
    const R = r / (n - 1), G = g / (n - 1), B = b / (n - 1); let o = cfn(P, R, G, B);
    if (am < 1) o = [R + (o[0] - R) * am, G + (o[1] - G) * am, B + (o[2] - B) * am]; d[i++] = o[0]; d[i++] = o[1]; d[i++] = o[2];
  }
  if (lutCache.size > 30) lutCache.clear(); lutCache.set(key, d); return d;
}
function applyLut(img, fx) {
  if (fx.id === "lut" && fx.p.look === "custom") return applyCube(img, fx);
  const L = lut3(fx), n = 17, m = n - 1, D = img.data;
  for (let p = 0; p < D.length; p += 4) {
    const r = D[p] / 255 * m, g = D[p + 1] / 255 * m, b = D[p + 2] / 255 * m, r0 = r | 0, g0 = g | 0, b0 = b | 0, r1 = Math.min(m, r0 + 1), g1 = Math.min(m, g0 + 1), b1 = Math.min(m, b0 + 1), fr = r - r0, fg = g - g0, fb = b - b0;
    for (let ch = 0; ch < 3; ch++) {
      const at = (x, y, z) => L[((z * n + y) * n + x) * 3 + ch];
      const c00 = at(r0, g0, b0) * (1 - fr) + at(r1, g0, b0) * fr, c10 = at(r0, g1, b0) * (1 - fr) + at(r1, g1, b0) * fr, c01 = at(r0, g0, b1) * (1 - fr) + at(r1, g0, b1) * fr, c11 = at(r0, g1, b1) * (1 - fr) + at(r1, g1, b1) * fr;
      D[p + ch] = 255 * ((c00 * (1 - fg) + c10 * fg) * (1 - fb) + (c01 * (1 - fg) + c11 * fg) * fb);
    }
  }
}
const cubes = {};
async function loadCube(id) {
  if (cubes[id] !== undefined) return cubes[id]; cubes[id] = null;
  try { const t = await (await fetch(`/api/pe/media/${id}?orig=1`)).text(); const n = +(t.match(/LUT_3D_SIZE\s+(\d+)/) || [])[1]; const v = t.split("\n").filter(l => /^[\d.\-eE+]+\s+[\d.\-eE+]+\s+[\d.\-eE+]+/.test(l)).flatMap(l => l.trim().split(/\s+/).map(Number)); if (n && v.length >= n * n * n * 3) cubes[id] = { n, d: Float32Array.from(v) }; } catch (e) { }
  Engine.draw(); return cubes[id];
}
function applyCube(img, fx) {
  const q = cubes[fx.p.cube]; if (!q) { loadCube(fx.p.cube); return; } const { n, d: L } = q, m = n - 1, D = img.data, am = fx.p.amount ?? 1;
  for (let p = 0; p < D.length; p += 4) {
    const r = Math.round(D[p] / 255 * m), g = Math.round(D[p + 1] / 255 * m), b = Math.round(D[p + 2] / 255 * m), i = ((b * n + g) * n + r) * 3;
    for (let ch = 0; ch < 3; ch++) D[p + ch] = D[p + ch] + (L[i + ch] * 255 - D[p + ch]) * am;
  }
}

/* ---------------------------------------------------------------- texto (el navegador lo dibuja: igual en la vista previa y al exportar) */
const loadedFonts = new Set();
function fontFamily(sp) { return sp.fid ? `pe_${sp.fid}` : (sp.font || "Inter"); }
async function ensureFont(sp) {
  if (!sp.fid || loadedFonts.has(sp.fid)) return;
  try { const ff = new FontFace(`pe_${sp.fid}`, `url(/api/pe/font/${sp.fid})`); await ff.load(); document.fonts.add(ff); loadedFonts.add(sp.fid); } catch (e) { }
}
const TXT_DEF = () => ({ str: "Tu texto", fid: "", font: "Inter", size: 96, weight: 800, italic: false, color: "#ffffff", align: "center", ls: 0, lh: 1.1, maxw: .9, stroke: { on: true, color: "#000000", w: 8 }, shadow: { on: true, color: "#000000aa", blur: 12, x: 0, y: 6 }, bg: { on: false, color: "#000000", alpha: .6, pad: 24, r: 20 }, grad: { on: false, c1: "#ff8a3d", c2: "#ffd23d", ang: 90 } });
function textCanvas(sp, pw, scale = 1) {
  const sz = sp.size * scale, cv = document.createElement("canvas"), x = cv.getContext("2d");
  const font = `${sp.italic ? "italic " : ""}${sp.weight} ${sz}px "${fontFamily(sp)}", Inter, Arial, sans-serif`;
  x.font = font; x.letterSpacing = (sp.ls || 0) * scale + "px";
  const maxW = pw * scale * (sp.maxw || .9), lines = [];
  for (const para of String(sp.str).split("\n")) {
    let cur = ""; for (const w of para.split(" ")) { const t = cur ? cur + " " + w : w; if (x.measureText(t).width > maxW && cur) { lines.push(cur); cur = w; } else cur = t; } lines.push(cur);
  }
  const lh = sz * (sp.lh || 1.1), tw = Math.max(...lines.map(l => x.measureText(l).width), 4), th = lh * lines.length;
  const st = sp.stroke.on ? sp.stroke.w * scale : 0, sh = sp.shadow.on ? sp.shadow : null, mg = Math.ceil(Math.max(st, sh ? sh.blur * scale + Math.abs(sh.x * scale) + Math.abs(sh.y * scale) : 0) + 4);
  const pad = sp.bg.on ? sp.bg.pad * scale : 0, W = Math.ceil(tw + pad * 2 + mg * 2), H = Math.ceil(th + pad * 2 + mg * 2);
  cv.width = W; cv.height = H; x.font = font; x.letterSpacing = (sp.ls || 0) * scale + "px"; x.textBaseline = "middle"; x.lineJoin = "round";
  if (sp.bg.on) { x.globalAlpha = sp.bg.alpha; x.fillStyle = sp.bg.color; const r = sp.bg.r * scale; x.beginPath(); x.roundRect(mg, mg, W - mg * 2, H - mg * 2, r); x.fill(); x.globalAlpha = 1; }
  let fill = sp.color; if (sp.grad.on) { const a = sp.grad.ang * Math.PI / 180, cx = W / 2, cy = H / 2, dx = Math.cos(a) * H / 2, dy = Math.sin(a) * H / 2; const g = x.createLinearGradient(cx - dx, cy - dy, cx + dx, cy + dy); g.addColorStop(0, sp.grad.c1); g.addColorStop(1, sp.grad.c2); fill = g; }
  lines.forEach((l, i) => {
    const w = x.measureText(l).width, px = sp.align === "left" ? mg + pad : sp.align === "right" ? W - mg - pad - w : (W - w) / 2, py = mg + pad + lh * (i + .5);
    if (sh) { x.save(); x.shadowColor = sh.color; x.shadowBlur = sh.blur * scale; x.shadowOffsetX = sh.x * scale; x.shadowOffsetY = sh.y * scale; x.fillStyle = sp.stroke.on ? sp.stroke.color : fill; if (sp.stroke.on) { x.strokeStyle = sp.stroke.color; x.lineWidth = st * 2; x.strokeText(l, px, py); } else x.fillText(l, px, py); x.restore(); }
    if (sp.stroke.on) { x.strokeStyle = sp.stroke.color; x.lineWidth = st * 2; x.strokeText(l, px, py); }
    x.fillStyle = fill; x.fillText(l, px, py);
  });
  return cv;
}

/* ---------------------------------------------------------------- motor de vista previa */
const Engine = (() => {
  const cv = $("#cv"), ctx = cv.getContext("2d"), lc = document.createElement("canvas"), lx = lc.getContext("2d", { willReadFrequently: true }), tc = document.createElement("canvas"), tx = tc.getContext("2d");
  const pool = new Map(); let AC = null, raf = 0, tick = { n: 0, t0: 0 }, textCache = new Map(), noise = null, dirty = true, lastDraw = 0;
  const audioCtx = () => { if (!AC) { try { AC = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { } } if (AC && AC.state === "suspended") AC.resume(); return AC; };
  function size() {
    const pw = S.P.w, ph = S.P.h, k = S.qual / Math.min(pw, ph), W = Math.round(pw * k / 2) * 2, H = Math.round(ph * k / 2) * 2;
    if (cv.width !== W || cv.height !== H) { cv.width = lc.width = tc.width = W; cv.height = lc.height = tc.height = H; }
    return { W, H, k };
  }
  function el(c) {
    let e = pool.get(c.id); const m = S.lib[c.media];
    if (e && e.mid !== c.media) { destroy(c.id); e = null; }
    if (!e) {
      if (c.kind === "image") { const im = new Image(); im.src = `/api/pe/media/${c.media}`; im.onload = () => Engine.draw(); e = { node: im, kind: "image", mid: c.media }; }
      else if (c.kind === "video" || c.kind === "audio") {
        const v = document.createElement(c.kind === "video" ? "video" : "audio"); v.preload = "auto"; v.playsInline = true; v.crossOrigin = "anonymous"; v.src = `/api/pe/media/${c.media}`; v.addEventListener("seeked", () => Engine.draw()); v.addEventListener("loadeddata", () => Engine.draw());
        e = { node: v, kind: c.kind, mid: c.media, last: 0 }; wire(e);
      } else return null;
      pool.set(c.id, e);
    }
    e.last = performance.now(); return e;
  }
  function wire(e) {
    const a = audioCtx(); if (!a || e.nodes) return;
    try {
      const src = a.createMediaElementSource(e.node), lo = a.createBiquadFilter(), mid = a.createBiquadFilter(), hi = a.createBiquadFilter(), gain = a.createGain();
      lo.type = "lowshelf"; lo.frequency.value = 100; mid.type = "peaking"; mid.frequency.value = 1000; mid.Q.value = .7; hi.type = "highshelf"; hi.frequency.value = 8000;
      src.connect(lo); lo.connect(mid); mid.connect(hi); hi.connect(gain); gain.connect(S.master || (S.master = (() => { const g = a.createGain(); g.connect(a.destination); return g; })()));
      e.nodes = { lo, mid, hi, gain };
    } catch (er) { }
  }
  function destroy(id) { const e = pool.get(id); if (!e) return; try { e.node.pause(); e.node.removeAttribute("src"); e.node.load && e.node.load(); } catch (er) { } pool.delete(id); }
  function invalidate() { dirty = true; for (const id of [...pool.keys()]) if (!findClip(id)) destroy(id); }
  const active = (c, t) => t >= c.start - 1e-6 && t < c.start + c.dur - 1e-6;
  function sync(playing) {
    const t = S.t, now = performance.now();
    for (const tr of S.P.tracks) for (const c of tr.clips) {
      if (c.kind === "text") continue;
      const near = t >= c.start - 1.2 && t < c.start + c.dur + .3;
      if (!near) { const e = pool.get(c.id); if (e && e.kind !== "image" && !e.node.paused) e.node.pause(); if (e && now - e.last > 12000) destroy(c.id); continue; }
      const e = el(c); if (!e || e.kind === "image") continue; const v = e.node, act = active(c, t);
      const sp = clamp(c.freeze ? 1 : (c.speed || 1), .0625, 16), want = c.freeze ? (c.in || 0) : (c.in || 0) + (clamp(t, c.start, c.start + c.dur) - c.start) * sp;
      if (v.playbackRate !== sp) v.playbackRate = sp;
      const mute = c.mute || tr.mute || tr.hidden && c.kind === "video" && false;
      if (e.nodes) { const eq = c.eq || {}; e.nodes.lo.gain.value = eq.lo || 0; e.nodes.mid.gain.value = eq.mid || 0; e.nodes.hi.gain.value = eq.hi || 0; e.nodes.gain.gain.value = (mute || c.freeze || !act) ? 0 : volAt(c, t, tr); }
      else v.volume = (mute || !act || c.freeze) ? 0 : clamp(volAt(c, t, tr), 0, 1);
      if (act && playing && !c.freeze) { if (Math.abs(v.currentTime - want) > .3 && v.readyState > 0) v.currentTime = want; if (v.paused) v.play().catch(() => { }); }
      else { if (!v.paused) v.pause(); if (v.readyState > 0 && Math.abs(v.currentTime - want) > (act ? frame() / 2 : .25)) { try { v.currentTime = want; } catch (er) { } } }
    }
  }
  function pixels(c, fxs, tmp) { }
  function drawLayer(c, tr, t, W, H, k) {
    const p = props(c, t); if (p.hidden || p.o <= 0.001) return;
    let src, sw, sh;
    if (c.kind === "text") {
      const key = JSON.stringify(c.text) + "|" + S.P.w + "|" + W; let tcache = textCache.get(c.id);
      if (!tcache || tcache.key !== key) { tcache = { key, cv: textCanvas(c.text, S.P.w, k) }; textCache.set(c.id, tcache); }
      if (c.text.fid && !loadedFonts.has(c.text.fid) && !tcache.wait) { tcache.wait = 1; ensureFont(c.text).then(() => { textCache.delete(c.id); Engine.draw(); }); }
      src = tcache.cv; sw = src.width; sh = src.height;
    } else {
      const e = el(c); if (!e) return; src = e.node; if (c.kind === "image") { if (!src.complete || !src.naturalWidth) return; sw = src.naturalWidth; sh = src.naturalHeight; }
      else { if (src.readyState < 2 || !src.videoWidth) return; sw = src.videoWidth; sh = src.videoHeight; }
    }
    lx.setTransform(1, 0, 0, 1, 0, 0); lx.globalCompositeOperation = "source-over"; lx.filter = "none"; lx.clearRect(0, 0, W, H);
    const mirror = (c.fx || []).some(f => f.id === "mirror" && f.on !== false);
    if (c.kind === "text") { lx.drawImage(src, (W - sw) / 2, (H - sh) / 2); }
    else {
      const fit = c.fit || "contain", sc = fit === "fill" ? null : ((fit === "cover" || fit === "pan") ? Math.max(W / sw, H / sh) : Math.min(W / sw, H / sh)), dw = sc ? sw * sc : W, dh = sc ? sh * sc : H;
      lx.save(); if (mirror) { lx.translate(W, 0); lx.scale(-1, 1); } lx.drawImage(src, (W - dw) / 2 + (fit === "pan" ? p.x * W : 0), (H - dh) / 2, dw, dh); lx.restore();
    }
    const u = Math.max(W, H) / 1080;   // igual que el servidor: lado mayor de la salida / 1080
    let post = [], blur = p.blurSig * u;
    for (const f of c.fx || []) {
      if (f.on === false) continue; const q = f.p || {};
      if (f.id === "blur") blur += (q.amount ?? 8) * u;
    }
    for (const f of c.fx || []) {
      if (f.on === false) continue; const q = f.p || {};
      if (f.id === "color" || f.id === "lut" || f.id === "rgbsplit" || f.id === "glitch" || f.id === "vhs") post.push(f);
    }
    if (post.length || (c.key && c.key.color)) {
      const img = lx.getImageData(0, 0, W, H);
      for (const f of post) {
        const q = f.p || {};
        if (f.id === "color" || f.id === "lut") applyLut(img, f);
        else if (f.id === "rgbsplit" || (f.id === "glitch" && (t % .7) < .12) || f.id === "vhs") {
          const a = Math.round((f.id === "vhs" ? 4 * (q.amount ?? .6) : (q.amount ?? (f.id === "glitch" ? 12 : 8))) * u); if (a) shiftRB(img, a, W, H);
          if (f.id === "vhs") vhsNoise(img, q.amount ?? .6);
        }
      }
      if (c.key && c.key.color) chroma(img, c.key);
      lx.putImageData(img, 0, 0);
    }
    if (p.rgb) { const img = lx.getImageData(0, 0, W, H); shiftRB(img, Math.round(p.rgb * u), W, H); lx.putImageData(img, 0, 0); }
    for (const f of c.fx || []) {
      if (f.on === false) continue; const q = f.p || {};
      if (f.id === "grain") grain(lx, W, H, (q.amount ?? 18) / 60);
      else if (f.id === "vignette") vign(lx, W, H, q.amount ?? .6);
      else if (f.id === "vhs") { vign(lx, W, H, .15 * (q.amount ?? .6)); scan(lx, W, H, .25 * (q.amount ?? .6)); blur += (0.6 + (q.amount ?? .6)) * u * .6; }
      else if (f.id === "cinematic") cine(lx, W, H, q);
      else if (f.id === "glow") glow(lx, W, H, q, u);
    }
    if (blur > .2) { tx.setTransform(1, 0, 0, 1, 0, 0); tx.clearRect(0, 0, W, H); tx.filter = `blur(${blur}px)`; tx.drawImage(lc, 0, 0); tx.filter = "none"; lx.globalCompositeOperation = "copy"; lx.drawImage(tc, 0, 0); lx.globalCompositeOperation = "source-over"; }
    const mk = c.mask; if (mk && mk.shape) maskIt(lx, tx, tc, mk, W, H);
    if (p.wipe !== null) { lx.globalCompositeOperation = "destination-in"; lx.fillStyle = "#000"; lx.fillRect(0, 0, W * p.wipe, H); lx.globalCompositeOperation = "source-over"; }
    ctx.save(); ctx.translate(W / 2 + (c.fit === "pan" ? 0 : p.x) * W, H / 2 + p.y * H); ctx.rotate(p.r * Math.PI / 180); ctx.scale(p.s, p.s); ctx.globalAlpha = clamp(p.o, 0, 1); ctx.drawImage(lc, -W / 2, -H / 2); ctx.restore();
    if (p.flash) { ctx.globalAlpha = clamp(p.flash.a, 0, 1); ctx.fillStyle = p.flash.c; ctx.fillRect(0, 0, W, H); ctx.globalAlpha = 1; }
  }
  function shiftRB(img, a, W, H) { const D = img.data, o = new Uint8ClampedArray(D); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = (y * W + x) * 4, xr = clamp(x - a, 0, W - 1), xb = clamp(x + a, 0, W - 1); D[i] = o[(y * W + xr) * 4]; D[i + 2] = o[(y * W + xb) * 4 + 2]; } }
  function vhsNoise(img, a) { const D = img.data, n = 10 + 25 * a; for (let i = 0; i < D.length; i += 4) { const r = (Math.random() - .5) * n; D[i] += r; D[i + 1] += r; D[i + 2] += r; } }
  function chroma(img, k) {
    const D = img.data, c = k.color.replace("#", ""), R = parseInt(c.slice(0, 2), 16), G = parseInt(c.slice(2, 4), 16), B = parseInt(c.slice(4, 6), 16);
    const uv = (r, g, b) => [128 + (-.169 * r - .331 * g + .5 * b), 128 + (.5 * r - .419 * g - .081 * b)], [ku, kv] = uv(R, G, B), sim = k.sim ?? .3, bl = k.blend ?? .1;
    for (let i = 0; i < D.length; i += 4) { const [u, v] = uv(D[i], D[i + 1], D[i + 2]), d = Math.sqrt(((u - ku) ** 2 + (v - kv) ** 2) / (255 * 255 * 2)); const a = bl > .0001 ? clamp((d - sim) / bl, 0, 1) : (d > sim ? 1 : 0); D[i + 3] *= a; }
  }
  function grain(x, W, H, a) {
    if (!noise) { noise = document.createElement("canvas"); noise.width = noise.height = 160; } const nx = noise.getContext("2d"), id = nx.createImageData(160, 160);
    for (let i = 0; i < id.data.length; i += 4) { const v = Math.random() * 255; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 255; } nx.putImageData(id, 0, 0);
    x.save(); x.globalCompositeOperation = "soft-light"; x.globalAlpha = clamp(a * 1.6, 0, 1); x.fillStyle = x.createPattern(noise, "repeat"); x.fillRect(0, 0, W, H); x.restore();
  }
  function vign(x, W, H, a) { x.save(); x.globalCompositeOperation = "source-atop"; const g = x.createRadialGradient(W / 2, H / 2, Math.min(W, H) * .25 * (1 - a * .5), W / 2, H / 2, Math.hypot(W, H) / 2); g.addColorStop(0, "rgba(0,0,0,0)"); g.addColorStop(1, `rgba(0,0,0,${.35 + .6 * a})`); x.fillStyle = g; x.fillRect(0, 0, W, H); x.restore(); }
  function scan(x, W, H, a) { x.save(); x.globalCompositeOperation = "source-atop"; x.fillStyle = `rgba(0,0,0,${a})`; for (let y = 0; y < H; y += 4) x.fillRect(0, y, W, 1.4); x.restore(); }
  function cine(x, W, H, q) {
    const a = q.amount ?? .7; x.save(); x.globalCompositeOperation = "soft-light"; x.globalAlpha = .45 * a; const g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, "#ff9b4a"); g.addColorStop(1, "#2a8fa0"); x.fillStyle = g; x.fillRect(0, 0, W, H); x.restore();
    vign(x, W, H, a * .9); const b = q.bars || 0; if (b > 0) { x.fillStyle = "#000"; x.fillRect(0, 0, W, H * b); x.fillRect(0, H * (1 - b), W, H * b); }
  }
  function glow(x, W, H, q, u) { tx.setTransform(1, 0, 0, 1, 0, 0); tx.clearRect(0, 0, W, H); tx.filter = `blur(${(q.radius ?? 22) * u}px) brightness(1.15)`; tx.drawImage(lc, 0, 0); tx.filter = "none"; x.save(); x.globalCompositeOperation = "screen"; x.globalAlpha = q.amount ?? .6; x.drawImage(tc, 0, 0); x.restore(); }
  function maskIt(x, tx2, tcv, mk, W, H) {
    tx2.setTransform(1, 0, 0, 1, 0, 0); tx2.clearRect(0, 0, W, H); tx2.filter = `blur(${(mk.feather ?? .02) * Math.min(W, H) * .5}px)`; tx2.fillStyle = "#fff"; tx2.beginPath();
    const cx = (mk.x ?? .5) * W, cy = (mk.y ?? .5) * H, rx = (mk.w ?? .5) / 2 * W, ry = (mk.h ?? .5) / 2 * H;
    if (mk.shape === "ellipse") tx2.ellipse(cx, cy, rx, ry, 0, 0, 7); else tx2.rect(cx - rx, cy - ry, rx * 2, ry * 2); tx2.fill(); tx2.filter = "none";
    x.globalCompositeOperation = mk.invert ? "destination-out" : "destination-in"; x.drawImage(tcv, 0, 0); x.globalCompositeOperation = "source-over";
  }
  function draw() {
    const { W, H, k } = size(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.fillStyle = S.P.bg || "#000"; ctx.fillRect(0, 0, W, H);
    const layers = []; S.P.tracks.forEach((tr, ti) => { if (tr.hidden) return; if (tr.kind === "audio") return; for (const c of tr.clips) if (active(c, S.t) && c.kind !== "audio") layers.push([ti, c.start, c, tr]); });
    layers.sort((a, b) => a[0] - b[0] || a[1] - b[1]); for (const [, , c, tr] of layers) { try { drawLayer(c, tr, S.t, W, H, k); } catch (e) { console.warn(e); } }
    $("#stagehint").textContent = S.P.tracks.some(t => t.clips.length) ? "" : "Importa un vídeo y arrástralo a la línea de tiempo";
    if (S.pickMode && (typeof UI!=="undefined")) UI.drawPick(ctx, W, H);
    dirty = false;
  }
  function loop(now) {
    if (!S.playing) return; S.t = tick.t0 + (now - tick.n) / 1000; const end = projEnd();
    if (S.t >= end) { S.t = end; pause(); } sync(true); draw(); TL.head(); UI.time(); raf = requestAnimationFrame(loop);
  }
  function play() { if (S.playing) return; const end = projEnd(); if (end <= 0) return; if (S.t >= end - .02) S.t = 0; audioCtx(); S.playing = true; tick = { n: performance.now(), t0: S.t }; raf = requestAnimationFrame(loop); UI.sync(); }
  function pause() { S.playing = false; cancelAnimationFrame(raf); sync(false); draw(); UI.sync(); }
  function seek(t, keep) { S.t = clamp(t, 0, Math.max(projEnd(), 0)); if (S.playing) { tick = { n: performance.now(), t0: S.t }; } sync(S.playing); draw(); TL.head(keep); UI.time(); }
  return { draw, play, pause, seek, invalidate, sync, el, cv, textCache, size, pool, toggle: () => S.playing ? pause() : play() };
})();
