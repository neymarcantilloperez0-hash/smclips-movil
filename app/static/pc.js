/* SmClips PC · interfaz nueva (v4.19). Usa la misma API de siempre (clip.py) + /api/pc/* y /api/lic/*. Sin emojis: iconos de línea. */
(() => {
"use strict";
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const LS = { get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v) } catch (e) { return d } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)) } catch (e) {} } };
const P = {
  home: '<path d="M3 11l9-8 9 8M5 10v10h5v-6h4v6h5V10"/>', radio: '<circle cx="12" cy="12" r="2"/><path d="M7.8 7.8a6 6 0 000 8.4M16.2 7.8a6 6 0 010 8.4M4.9 4.9a10 10 0 000 14.2M19.1 4.9a10 10 0 010 14.2"/>',
  share: '<circle cx="6" cy="12" r="3"/><circle cx="18" cy="5" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.6 10.6l6.8-4M8.6 13.4l6.8 4"/>',
  film: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 4v16M17 4v16M3 9h4M17 9h4M3 15h4M17 15h4"/>', cal: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
  chart: '<path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 6-7"/>', spark: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8zM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.5-7 8-7s8 3 8 7"/>', users: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c0-3.5 3-6 6.5-6s6.5 2.5 6.5 6"/><path d="M16 4.5a3.5 3.5 0 010 7M18 14.5c2 .7 3.5 2.7 3.5 5.5"/>',
  star: '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>', bolt: '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>', plus: '<path d="M12 5v14M5 12h14"/>',
  up: '<path d="M12 16V4M7 9l5-5 5 5M4 20h16"/>', link: '<path d="M10 14a4 4 0 005.7 0l3-3a4 4 0 00-5.7-5.7l-1 1M14 10a4 4 0 00-5.7 0l-3 3a4 4 0 005.7 5.7l1-1"/>',
  chat: '<path d="M21 12a8 8 0 01-11.8 7L3 21l2-5.5A8 8 0 1121 12z"/>', check: '<path d="M5 12l5 5 9-10"/>', sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19M5 19l1.5-1.5M17.5 6.5L19 5"/>',
  moon: '<path d="M20 14.5A8.5 8.5 0 019.5 4 8.5 8.5 0 1020 14.5z"/>', live: '<circle cx="12" cy="12" r="3"/><path d="M6 6a8.5 8.5 0 000 12M18 6a8.5 8.5 0 010 12"/>',
  tag: '<path d="M3 12V3h9l9 9-9 9z"/><circle cx="7.5" cy="7.5" r="1.2"/>', grid: '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/>',
  dl: '<path d="M12 3v12M7 10l5 5 5-5M4 20h16"/>', search: '<circle cx="11" cy="11" r="7"/><path d="M21 21l-5-5"/>', play: '<path d="M7 4l13 8-13 8z"/>', pause: '<path d="M7 4h3v16H7zM14 4h3v16h-3z"/>',
  cut: '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4L8.5 15.5M14.5 14.5L20 20M8.5 8.5L12 12"/>', zoom: '<circle cx="11" cy="11" r="7"/><path d="M21 21l-5-5M11 8v6M8 11h6"/>',
  crop: '<path d="M6 2v14a2 2 0 002 2h14M2 6h14a2 2 0 012 2v14"/>', music: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
  text: '<path d="M4 7V4h16v3M9 20h6M12 4v16"/>', layout: '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 12h18"/>', undo: '<path d="M9 14L4 9l5-5M4 9h10a6 6 0 010 12h-3"/>',
  redo: '<path d="M15 14l5-5-5-4M20 9H10a6 6 0 000 12h3"/>', back: '<path d="M15 5l-7 7 7 7"/>', fwd: '<path d="M9 5l7 7-7 7"/>', list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>', book: '<path d="M4 5a2 2 0 012-2h13v16H6a2 2 0 00-2 2zM4 19a2 2 0 012-2h13"/>', cpu: '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
  x: '<path d="M6 6l12 12M18 6L6 18"/>', trash: '<path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/>', flame: '<path d="M12 22c4 0 7-3 7-7 0-3-2-5-3-7-1 2-2 3-3 3 0-3-1-6-4-9 0 4-4 6-4 12 0 4 3 8 7 8z"/>',
  copy: '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 012-2h9"/>', gear: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M5 19l2-2M17 7l2-2"/>',
  key: '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M16 8l3 3"/>', save: '<path d="M5 3h12l4 4v14H5z"/><path d="M8 3v6h8V3M8 21v-7h8v7"/>'
};
const ic = (k, s = 18) => `<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${P[k] || ""}</svg>`;
const fmt = s => { s = Math.max(0, Math.round(+s || 0)); const h = (s / 3600) | 0, m = ((s % 3600) / 60) | 0, x = s % 60; return (h ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(x).padStart(2, "0") };
const fmtT = s => { s = Math.max(0, +s || 0); return fmt(s) + "." + String(Math.floor((s % 1) * 10)) };
const parseT = v => { v = String(v).trim(); if (!v) return NaN; const p = v.split(":").map(Number); if (p.some(isNaN)) return NaN; return p.reduce((a, b) => a * 60 + b, 0) };
const slug = s => String(s || "clip").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^A-Za-z0-9]+/g, "_").replace(/^_|_$/g, "").slice(0, 40) || "clip";

const S = { lic: {}, info: {}, timer: null, cleanup: null };
let toastT = 0;
function toast(m, ms = 3200) { let t = $(".toast"); if (!t) { t = document.createElement("div"); t.className = "toast"; document.body.appendChild(t) } t.textContent = m; t.style.display = "block"; clearTimeout(toastT); toastT = setTimeout(() => t.style.display = "none", ms) }
async function api(u, o = {}) {
  if (o.json !== undefined) { o.method = o.method || "POST"; o.headers = { "Content-Type": "application/json" }; o.body = JSON.stringify(o.json) }
  const r = await fetch(u, o); let d = null; try { d = await r.json() } catch (e) {}
  if (r.status === 402) { refreshLic(true); throw new Error("Licencia no activa") }
  if (!r.ok) throw new Error((d && d.error) || ("Error " + r.status));
  return d;
}
function setTheme(t) { document.documentElement.setAttribute("data-theme", t === "light" ? "light" : "dark"); LS.set("theme", t) }
setTheme(LS.get("theme", "dark"));

/* ------------------------------------------------------------------ licencia / arranque */
async function refreshLic(force) {
  try { S.lic = await (await fetch("/api/lic/status")).json() } catch (e) { S.lic = { licensed: false, status: "sin_conexion" } }
  try { S.info = await (await fetch("/api/pc/info")).json() } catch (e) {}
  if (S.info.prefs && S.info.prefs.theme && !LS.get("theme_set", false)) setTheme(S.info.prefs.theme);
  if (!S.lic.licensed) { if (!$(".lic")) showActivation(); else paintActivation() } else if (!$("#shell")) { buildShell(); route() } else { paintBanners() }
}
function showActivation() {
  stopView(); const el = document.getElementById("app"); el.innerHTML = `<div class="lic"><div class="card" id="licbox"></div></div>`; paintActivation();
}
function paintActivation() {
  const box = $("#licbox"); if (!box) return; const st = S.lic.status || "sin_key";
  const msg = { suspendida: "Tu servicio está suspendido. Escribe a soporte para reactivarlo.", vencida: "Tu plan venció. Escribe a soporte para renovarlo.", invalida: "Esta licencia ya no es válida en este equipo. Pide una key nueva.", sin_conexion: "No hay conexión con el servidor de licencias. Revisa tu internet." }[st] || "";
  const need = !S.lic.server;
  box.innerHTML = `<img src="/static/logo.png" alt=""><h1>Sm<span style="color:var(--ac)">Clips</span></h1><div class="sub" style="margin-bottom:20px">by Neymar cp</div>
  ${msg ? `<div class="pill" style="margin-bottom:14px;padding:8px 12px;white-space:normal;color:var(--bad);border-color:var(--bad)">${esc(msg)}</div>` : ""}
  ${["sin_key", "invalida", "sin_conexion"].includes(st) || !st ? `<span class="lab" style="text-align:left">Pega tu key (o el bloque completo que te mandaron)</span>
  <textarea id="lkey" class="inp" rows="3" placeholder="SM-XXXX-XXXX-XXXX" style="font-family:monospace;resize:none"></textarea>
  ${need ? `<span class="lab" style="text-align:left;margin-top:10px">Dirección del servidor (si no venía en el bloque)</span><input id="lsrv" class="inp" placeholder="https://...">` : ""}
  <div id="lerr" style="color:var(--bad);margin:10px 0;min-height:18px"></div><button class="btn" id="lgo" style="width:100%">${ic("key")} Activar</button>
  <div class="sub" style="margin:14px 0 0">La key se usa una sola vez y queda atada a esta computadora.</div>` : `<button class="btn ghost" id="lre" style="width:100%">Volver a comprobar</button>`}
  <a class="btn ghost" style="width:100%;margin-top:12px;text-decoration:none" target="_blank" href="https://wa.me/${S.info.wa || "573107245124"}?text=${encodeURIComponent("Hola, necesito ayuda con SmClips")}">${ic("chat")} Contactar soporte por WhatsApp</a>`;
  const go = $("#lgo"); if (go) go.onclick = async () => {
    go.disabled = true; $("#lerr").textContent = "";
    try { await api("/api/lic/activate", { json: { key: $("#lkey").value, server: $("#lsrv") ? $("#lsrv").value : "" } }); document.getElementById("app").innerHTML = ""; await refreshLic() } catch (e) { $("#lerr").textContent = e.message; go.disabled = false }
  };
  const re = $("#lre"); if (re) re.onclick = async () => { try { await api("/api/lic/refresh", { method: "POST" }) } catch (e) {} refreshLic() };
}

/* ------------------------------------------------------------------ estructura */
const NAV = [["ESTUDIO", [["home", "home", "Inicio"], ["nuevo", "radio", "Streams"], ["directo", "live", "Directo en vivo"], ["clips", "film", "Clips"], ["editorpro", "film", "Editor Pro"]]], ["DISTRIBUCIÓN", [["calendario", "cal", "Calendario"], ["redes", "share", "Redes sociales"], ["analiticas", "chart", "Analíticas"], ["agente", "spark", "Agente IA"]]], ["AJUSTES", [["perfiles", "users", "Perfiles por streamer"], ["cola", "list", "Cola de trabajo"], ["espacio", "trash", "Espacio y limpieza"], ["cuenta", "user", "Mi cuenta"], ["ajustes", "gear", "Claves de IA y ajustes"], ["novedades", "star", "Qué hay de nuevo"], ["soporte", "chat", "Soporte"]]]];
function buildShell() {
  document.getElementById("app").innerHTML = `<div class="side" id="shell">
  <div class="brand" onclick="location.hash='#/home'"><img src="/static/logo.png" alt=""><div><b>Sm<span>Clips</span></b><small>by Neymar cp</small></div></div>
  <div class="ws"><div class="i">${ic("users")}</div><div><small>Cuenta</small><br><b id="wsname"></b></div></div>
  <button class="new" onclick="location.hash='#/nuevo'">${ic("plus")} Nuevo stream</button>
  ${NAV.map(([sec, its]) => `<div class="sec">${sec}</div>` + its.map(([id, i, n]) => `<button class="it" data-nav="${id}">${ic(i)} ${n}</button>`).join("")).join("")}
  <div class="sys"><div><span class="dot" id="sysdot"></span><b>Sistema en línea</b></div><div id="sysinfo" style="margin-top:6px;color:var(--tx3);font-size:12px"></div>
  <div class="row" style="margin-top:8px"><button class="chip" id="themebtn" style="padding:5px 10px"></button></div></div>
  <div class="user"><div class="av" id="avl"></div><div><b id="usern"></b><br><small id="userp" style="color:var(--ok)"></small></div></div></div>
  <div class="main"><div id="banners"></div><div class="view" id="view"></div></div>`;
  $$("[data-nav]").forEach(b => b.onclick = () => { location.hash = "#/" + b.dataset.nav });
  $("#themebtn").onclick = () => { const t = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light"; LS.set("theme_set", true); setTheme(t); api("/api/pc/prefs", { json: { theme: t } }).catch(() => {}); paintShell() };
  paintShell(); paintBanners();
}
function paintShell() {
  const l = S.lic, light = document.documentElement.getAttribute("data-theme") === "light";
  $("#wsname").textContent = l.name || "—"; $("#usern").textContent = l.name || "—"; $("#avl").textContent = (l.name || "S")[0].toUpperCase();
  $("#userp").textContent = "Plan activo · " + (l.plan || "—"); $("#themebtn").innerHTML = (light ? ic("moon", 15) + " Modo oscuro" : ic("sun", 15) + " Modo claro");
  $("#sysinfo").textContent = "IA activa · " + (S.info.gpu || "CPU"); $("#sysdot").className = "dot" + (l.offline ? " bad" : "");
}
function paintBanners() {
  paintShell(); const b = $("#banners"); if (!b) return; let h = "";
  const m = S.lic.message; if (m && m.text && LS.get("msg_seen", 0) !== m.id) h += `<div class="banner"><b>Mensaje de Neymar:</b> <span style="flex:1">${esc(m.text)}</span><button class="btn sm ghost" id="msgx">Entendido</button></div>`;
  const u = S.lic.update; if (u && u.newer && u.available) h += `<div class="banner"><b>Nueva versión ${esc(u.version)} disponible.</b> <span style="flex:1">Se descarga y se aplica sola; después reinicia SmClips.</span><button class="btn sm" id="updgo">${ic("dl", 15)} Actualizar ahora</button></div>`;
  if (S.lic.offline) h += `<div class="banner"><span>Sin conexión al servidor de licencias. Puedes seguir usando SmClips unas horas más.</span></div>`;
  b.innerHTML = h; const x = $("#msgx"); if (x) x.onclick = () => { LS.set("msg_seen", m.id); paintBanners() };
  const g = $("#updgo"); if (g) g.onclick = doUpdate;
}
async function doUpdate() { toast("Descargando actualización…", 6000); try { await api("/api/pc/update/apply", { method: "POST" }); toast("Actualización lista. Cierra SmClips y ábrelo de nuevo.", 9000) } catch (e) { toast(e.message, 6000) } }


/* ------------------------------------------------------------------ directo en vivo (ver + cortar) · pensado para el celular */
function normLive(u) {
  u = (u || "").trim().replace(/^@/, ""); if (!u) return "";
  if (/^[A-Za-z0-9_-]{2,40}$/.test(u)) return "https://kick.com/" + u;              // solo el nombre = canal de Kick
  if (/^(www\.|m\.)?(kick\.com|twitch\.tv|youtube\.com)\/|^youtu\.be\//i.test(u)) return "https://" + u;
  return u;
}
function liveEmbed(u) {
  u = (u || "").trim(); let m;
  if ((m = u.match(/kick\.com\/([A-Za-z0-9_-]+)/i)) && !/\/(videos|clips)\b/i.test(u) && !/^(video|categories|browse)$/i.test(m[1])) return `https://player.kick.com/${m[1]}?autoplay=true&muted=false`;
  if ((m = u.match(/twitch\.tv\/([A-Za-z0-9_]+)/i)) && !/\/videos?\//i.test(u) && m[1].toLowerCase() !== "videos") return `https://player.twitch.tv/?channel=${m[1]}&parent=${location.hostname}&autoplay=true&muted=false`;
  if ((m = u.match(/(?:youtu\.be\/|[?&]v=|\/live\/|\/embed\/)([A-Za-z0-9_-]{11})/))) return `https://www.youtube.com/embed/${m[1]}?autoplay=1&playsinline=1`;
  return "";
}
async function cutNow(secs) {
  const ti = document.getElementById("dvtitle"), title = ti ? ti.value.trim() : "";
  try { const r = await api("/api/pc/live/clip" + (secs ? "?s=" + secs : ""), { method: "POST", json: { title } }); if (ti) { ti.value = "" } try { navigator.vibrate && navigator.vibrate(60) } catch (e) {} toast(`✂ Listo, guardando los últimos ${r.seconds} s. Puedes seguir cortando.`, 1800); return true }
  catch (e) { toast(e.message, 4500); return false }
}
async function vDirecto(el) {
  const SECS = [30, 60, 90, 120, 180]; let mode = LS.get("live_mode", "platform"), shown = "", sel = new Set(), seen = new Set(), tick = 0, lastS = null, sess = { clips: [] };
  el.innerHTML = `<div class="lvm"><h1>Directo en vivo</h1><div class="sub">Pega el link de Kick, míralo aquí y toca <b>Cortar clip</b> cuando pase algo bueno.</div>
  <div class="card" id="dvconn"><div class="inp">${ic("link")}<input id="dvurl2" placeholder="kick.com/usuario" inputmode="url" autocapitalize="off" autocomplete="off" spellcheck="false"></div>
   <div class="row" style="margin-top:10px"><button class="btn" id="dvgo2" style="flex:1">${ic("live", 16)} Conectar</button><button class="btn ghost" id="dvstop2" style="display:none;flex:1">Desconectar</button></div>
   <div id="dvst2" style="margin-top:10px;font-size:13px;color:var(--tx3)">Desconectado</div></div>
  <div id="v61live"></div><div class="card lvplayer"><div id="dvplayer">El directo aparecerá aquí cuando lo conectes.</div>
   <div class="row lvmodes"><span class="chip" data-m="platform">Reproductor de Kick</span><span class="chip" data-m="app">Ver desde la app</span><a class="chip" id="dvopen" target="_blank" rel="noopener" style="text-decoration:none;display:none">Abrir en Kick ↗</a></div></div>
  <div class="card" style="padding:10px 12px"><div class="inp" style="padding:8px 12px"><input id="dvtitle" maxlength="70" placeholder="Título del clip (vacío = lo escribe la IA)"></div></div>
  <div class="lvcut"><button class="btn" id="dvcut" disabled>${ic("cut", 20)}<span id="dvcutl">Cortar clip</span></button></div>
  <div class="card"><span class="lab">Cortar los últimos</span><div class="row" id="dvsecs2">${SECS.map(n => `<span class="chip" data-s="${n}">${n} s</span>`).join("")}</div>
   <div class="row" style="margin-top:10px;flex-wrap:nowrap"><div class="inp" style="padding:8px 12px"><input id="dvcs" type="number" min="10" max="600" placeholder="otro tiempo (s)" inputmode="numeric"></div><button class="btn sm ghost" id="dvcsb">Usar</button></div></div>
  <div class="card"><b style="display:block;margin-bottom:8px">Cortes</b><div id="dvinfo" style="font-size:13px;color:var(--tx3);line-height:1.6">—</div>
   <div class="row" style="margin-top:10px"><span class="chip" id="dvlight">Modo ligero (editar al terminar)</span><button class="btn sm ghost" id="dvproc2" style="display:none">Procesar ahora</button></div>
   <div style="margin-top:8px;font-size:12px;color:var(--tx3);line-height:1.5">Cada corte se guarda y se edita al instante (título, layout, subtítulos, logo) y aparece en Clips. Si el celular se calienta mientras ves, activa el modo ligero: guarda los cortes y los edita al terminar.</div></div>
  <div class="card" id="dvsess"><div class="row" style="justify-content:space-between;flex-wrap:nowrap"><b style="display:flex;gap:8px;align-items:center">${ic("flame", 17)} Clips del directo</b><span class="pill" id="dvsn">0</span></div>
   <div id="dvsnote" style="margin:6px 0 10px;font-size:13px;color:var(--tx3)">Aquí aparecen tus cortes ya editados, con nota y título. La app te sugiere cuáles subir.</div>
   <div id="dvslist"></div>
   <div class="row" id="dvsact" style="margin-top:12px;display:none"><button class="btn sm ghost" id="dvbest">${ic("check", 14)} Marcar los mejores</button><button class="btn sm" id="dvfav">${ic("star", 14)} Guardar marcados</button><button class="btn sm ghost red" id="dvdrop">${ic("trash", 14)} Tirar los no marcados</button><a class="btn sm ghost" href="#/clips" style="text-decoration:none">Ver Clips</a></div></div></div>`;
  const player = (u, force) => {
    const box = $("#dvplayer"); if (!box) return; const emb = liveEmbed(u), key = mode + "|" + emb + "|" + (mode === "app" ? 1 : 0); if (!force && key === shown) return; shown = key;
    $$(".lvmodes .chip[data-m]").forEach(c => c.classList.toggle("s", c.dataset.m === mode));
    const op = $("#dvopen"); if (op) { op.style.display = u ? "" : "none"; op.href = u || "#" }
    if (mode === "app") { box.innerHTML = `<video id="dvvid" playsinline autoplay muted controls src="/api/pc/live/preview.m3u8?t=${Date.now()}"></video><div class="lvhint">Vista desde la grabación de la app (unos 20–30 s de retraso). Si no se ve, usa el reproductor de Kick.</div>`; return }
    box.innerHTML = emb ? `<iframe src="${esc(emb)}" allowfullscreen allow="autoplay; fullscreen; encrypted-media; picture-in-picture"></iframe>`
      : (u ? `No puedo mostrar este directo aquí (${esc(detectPlat(u) || "enlace")}), pero la grabación y el corte funcionan igual. Prueba «Ver desde la app».` : "El directo aparecerá aquí cuando lo conectes.");
  };
  const row = r => { const sc = r.score == null ? "–" : r.score, k = r.score == null ? "" : r.score >= 80 ? "hi" : r.score >= 60 ? "mid" : "lo";
    return `<div class="dvrow ${sel.has(r.jid) ? "on" : ""}" data-jid="${esc(r.jid)}"><label class="dvck"><input type="checkbox" data-ck="${esc(r.jid)}" ${sel.has(r.jid) ? "checked" : ""}></label><div class="dvsc ${k}">${sc}</div>
    <div class="dvt"><b>${esc(r.title)}</b><small>${r.dur ? fmt(r.dur) + " · " : ""}${r.best ? "★ sugerido" : "flojo / repetido"}${r.fav ? " · en favoritos" : ""}</small></div><a class="btn sm ghost" href="#/editor/${esc(r.jid)}/${r.i || 0}" style="text-decoration:none">Abrir</a></div>` };
  const paintSess = () => {
    const rows = sess.clips || []; if (!$("#dvslist")) return;
    $("#dvsn").textContent = rows.length; $("#dvsact").style.display = rows.length ? "" : "none";
    $("#dvsnote").textContent = rows.length ? (sess.note || "") : "Aquí aparecen tus cortes ya editados, con nota y título. La app te sugiere cuáles subir.";
    $("#dvslist").innerHTML = rows.map(row).join("");
    $$("[data-ck]").forEach(i => i.onchange = () => { i.checked ? sel.add(i.dataset.ck) : sel.delete(i.dataset.ck); paintSess() });
    const n = rows.filter(r => !sel.has(r.jid)).length; $("#dvdrop").lastChild.textContent = ` Tirar los no marcados (${n})`; $("#dvdrop").disabled = !n;
    $("#dvfav").lastChild.textContent = ` Guardar marcados (${rows.filter(r => sel.has(r.jid)).length})`;
  };
  const loadSess = async () => {
    try { sess = await api("/api/pc/live/session") } catch (e) { return }
    (sess.clips || []).forEach(r => { if (!seen.has(r.jid)) { seen.add(r.jid); if (r.best) sel.add(r.jid) } }); paintSess();
  };
  const paint = async () => {
    let s; try { s = await api("/api/pc/live/status") } catch (e) { return } if (!$("#dvst2")) return; lastS = s;
    const inp = $("#dvurl2"); if (inp && !inp.value && s.saved_url && document.activeElement !== inp) { inp.value = s.saved_url }
    player(normLive(inp ? inp.value : "") || s.saved_url || "");
    $("#dvgo2").style.display = s.running ? "none" : ""; $("#dvstop2").style.display = s.running || s.queue ? "" : "none"; $("#dvcut").disabled = !s.running || !s.buffer_s;
    $("#dvcutl").textContent = !s.running ? "Conecta un directo para cortar" : !s.buffer_s ? "Esperando video del directo…" : `Cortar clip · últimos ${s.secs} s` + (s.cutting ? ` · ${s.cutting} guardando…` : "");
    $$("#dvsecs2 .chip").forEach(c => c.classList.toggle("s", +c.dataset.s === s.secs));
    $("#dvlight").classList.toggle("s", !!s.light); $("#dvlight").textContent = s.light ? "✓ Modo ligero (editar al terminar)" : "Modo ligero (editar al terminar)";
    $("#dvst2").innerHTML = s.running ? `<span class="dot" style="background:${s.err && !s.buffer_s ? "var(--bad)" : "var(--ok)"}"></span>${s.buffer_s ? "Grabando el directo · listo para cortar (buffer " + fmt(s.buffer_s) + ")" : "Conectando… esperando video del directo"}${s.err ? `<div style="color:var(--bad)">${esc(s.err)}</div>` : ""}` : (s.saved_url ? "Enlace guardado · desconectado" : "Desconectado");
    $("#dvinfo").innerHTML = `${s.queue} ${s.queue === 1 ? "corte guardado" : "cortes guardados"}${s.processing ? ` · editando ${Math.min(s.done + 1, s.total)} de ${s.total}` : ""}${s.stage ? `<br>${esc(s.stage)}${s.msg ? ": " + esc(s.msg) : ""}` : ""}${s.stage === "listo" && s.jid ? ` · <a href="#/editor/${s.jid}/0" style="color:var(--ac)">ver clip</a>` : ""}`;
    $("#dvproc2").style.display = s.queue && !s.processing ? "" : "none";
    try { window.SMAndroid && window.SMAndroid.keepAwake(!!s.running) } catch (e) {}     // en la app de Android: la pantalla no se apaga mientras ves el directo
    if (!(tick++ % 2)) loadSess();
  };
  $("#dvurl2").oninput = () => player(normLive($("#dvurl2").value));
  $$(".lvmodes .chip[data-m]").forEach(c => c.onclick = () => { mode = c.dataset.m; LS.set("live_mode", mode); player(normLive($("#dvurl2").value) || (lastS && lastS.saved_url) || "", true) });
  $("#dvgo2").onclick = async () => { const u = normLive($("#dvurl2").value); if (!u) return toast("Pega el link del directo o el nombre del canal."); $("#dvurl2").value = u;
    try { await api("/api/pc/live/start", { json: { url: u, name: S.lic.name || "" } }); player(u, true); toast("Conectado. Cuando pase algo bueno, toca «Cortar clip»."); paint() } catch (e) { toast(e.message, 6000) } };
  $("#dvstop2").onclick = async () => { await api("/api/pc/live/stop", { method: "POST" }).catch(() => {}); toast("Desconectado. Se editan los cortes guardados."); paint() };
  $("#dvcut").onclick = async () => { await cutNow(); paint() };
  $$("#dvsecs2 .chip").forEach(c => c.onclick = () => api("/api/pc/prefs", { json: { live_secs: +c.dataset.s } }).then(paint));
  $("#dvcsb").onclick = () => { const v = +$("#dvcs").value; if (!(v >= 10 && v <= 600)) return toast("Pon entre 10 y 600 segundos."); api("/api/pc/prefs", { json: { live_secs: v } }).then(() => { toast("Se cortarán los últimos " + v + " s"); paint() }) };
  $("#dvlight").onclick = () => api("/api/pc/live/light", { json: { on: !(lastS && lastS.light) } }).then(paint);
  $("#dvproc2").onclick = () => api("/api/pc/live/process", { method: "POST", json: {} }).then(paint).catch(e => toast(e.message));
  $("#dvbest").onclick = () => { sel = new Set((sess.clips || []).filter(r => r.best).map(r => r.jid)); paintSess() };
  $("#dvfav").onclick = async () => { const rows = (sess.clips || []).filter(r => sel.has(r.jid)); if (!rows.length) return toast("Marca al menos un clip."); for (const r of rows) await api("/api/pc/meta", { json: { jid: r.jid, i: r.i || 0, fav: true } }).catch(() => {}); toast(`${rows.length} clips guardados en Favoritos. Súbelos desde Clips → Favoritos.`, 5000); loadSess() };
  $("#dvdrop").onclick = async () => { const rows = (sess.clips || []).filter(r => !sel.has(r.jid)); if (!rows.length) return; if (!confirm(`¿Tirar ${rows.length} clips que no marcaste?\n\nVan a la papelera de SmClips (7 días) por si te arrepientes.`)) return;
    try { const r = await api("/api/pc/live/discard", { json: { jids: rows.map(x => x.jid) } }); toast(`${r.removed} clips tirados.`); loadSess() } catch (e) { toast(e.message) } };
  paint(); S.timer = setInterval(paint, 2500); S.cleanup = () => { try { window.SMAndroid && window.SMAndroid.keepAwake(false) } catch (e) {} };
}
addEventListener("keydown", e => { if (e.key === "F9" && !e.ctrlKey && !e.altKey && !e.shiftKey && !e.metaKey && document.getElementById("shell")) { e.preventDefault(); cutNow() } });
/* ------------------------------------------------------------------ router */
function stopView() { if (S.timer) { clearInterval(S.timer); S.timer = null } if (S.cleanup) { try { S.cleanup() } catch (e) {} S.cleanup = null } }
function showViewErr(v, e, name) {
  console.error(e); v.className = "view";
  v.innerHTML = `<div class="card" style="max-width:640px"><b style="color:var(--bad)">Esta pantalla no pudo cargar</b><div class="sub" style="margin:8px 0">${esc((e && e.message) || String(e))}</div><div class="row"><button class="btn sm" id="verr_r">Reintentar</button><button class="btn sm ghost" id="verr_c">Copiar error</button></div><div class="sub" style="margin-top:8px;font-size:12px">Pantalla: ${esc(name)}</div></div>`;
  $("#verr_r").onclick = () => route();
  $("#verr_c").onclick = () => { try { navigator.clipboard.writeText(name + ": " + ((e && e.stack) || e)); toast("Error copiado. Mándaselo a soporte.") } catch (x) {} };
}
window.addEventListener("unhandledrejection", ev => { try { toast("Algo falló: " + String((ev.reason && ev.reason.message) || ev.reason).slice(0, 140), 6000) } catch (x) {} });
function toCapcut(el, jid, ci) { jid = String(jid || ""); if (!jid) { location.replace("#/clips"); return } el.innerHTML = '<div class="sub" style="padding:40px;text-align:center">Abriendo el editor…</div>'; location.replace(`/static/capcut.html?j=${encodeURIComponent(jid)}&i=${+ci || 0}&ret=${encodeURIComponent("/#/clips/" + jid)}`) }
function route() {
  const v = $("#view"); if (!v) return; stopView();
  const h = (location.hash || "#/home").replace(/^#\//, "").split("/"); const name = h[0] || "home";
  v.className = "view"; v.scrollTop = 0;
  const navId = { progreso: "nuevo", hoy: "home", editor: "clips", live: "nuevo" }[name] || name;
  $$("[data-nav]").forEach(b => b.classList.toggle("on", b.dataset.nav === navId));
  const R = { home: vHome, nuevo: vNuevo, hoy: vHoy, progreso: vProgreso, clips: vClips, editor: toCapcut, editorpro: () => { location.replace("#/clips") }, proclip: toCapcut, directo: vDirecto, calendario: vCal, redes: vRedes, analiticas: vAna, agente: vAgente, ajustes: vAjustes, live: vDirecto, cuenta: vCuenta, ...(window.SMX_R || {}) };
  try { const r = (R[name] || vHome)(v, h[1], h[2]); if (r && r.catch) r.catch(e => showViewErr(v, e, name)) } catch (e) { showViewErr(v, e, name) }
}
window.addEventListener("hashchange", () => { if ($("#view")) route() });

/* ------------------------------------------------------------------ datos comunes */
const score = c => c.vx ? c.vx.score : Math.round((c.intensity || 0) * 10);
async function jobsList() { try { return await api("/api/jobs") } catch (e) { return [] } }
function thumbStyle(c) { return c.thumb ? `style="background-image:url('${esc(c.thumb)}')"` : "" }
const CATN = { risa: "Risa", fracaso: "Fracaso", sorpresa: "Sorpresa", furia: "Furia", epico: "Épico", épico: "Épico", clutch: "Clutch", susto: "Susto" };
const catName = c => CATN[String(c || "").toLowerCase()] || (c ? String(c)[0].toUpperCase() + String(c).slice(1) : "Momento");
const LAYN = { duo: "Dos personas", "": "Automático (IA)", smart: "Inteligente", split: "Cámara + gameplay", soloblur: "Solo cámara · blur", solonegro: "Solo cámara · negro", solo: "Solo cámara", flotante: "Cámara flotante", card: "Tarjeta", game: "Gameplay", fill: "Pantalla completa" };

/* ------------------------------------------------------------------ INICIO */
async function vHome(el) {
  const hr = new Date().getHours(), hi = hr < 6 ? "Buena madrugada" : hr < 12 ? "Buenos días" : hr < 19 ? "Buenas tardes" : "Buenas noches";
  el.innerHTML = `<h1>${hi}</h1><div class="sub" id="hsub">Cargando…</div>
  <div class="quick"><button class="btn" onclick="location.hash='#/nuevo'">${ic("plus")} Nuevo stream</button><button class="btn ghost" id="qfav">${ic("star")} Último favorito</button><button class="btn ghost" onclick="location.hash='#/hoy'">${ic("bolt")} Clips de hoy</button><button class="btn ghost" onclick="location.hash='#/feed'">${ic("play")} Vista feed</button><button class="btn ghost" onclick="location.hash='#/streamer'">${ic("users")} Modo Streamer</button></div>
  <div id="v62home"></div><div id="v61home"></div><div class="stats" id="hst"></div><div class="card"><b style="display:flex;gap:8px;align-items:center;margin-bottom:12px">${ic("flame", 17)} Tus mejores clips</b><div class="row" id="hbest" style="flex-wrap:nowrap;overflow:auto;gap:12px"></div></div>`;
  const jobs = await jobsList(); const ready = jobs.filter(j => j.status === "ready");
  let all = [], pub = 0, done = 0;
  for (const j of ready.slice(0, 3)) { try { const d = await api("/api/job/" + j.id); d.clips.forEach(c => all.push({ c, jid: j.id })); done += d.exports.filter(e => e.status === "done").length } catch (e) {} }
  const total = jobs.reduce((a, j) => a + (j.clips || 0), 0), avg = all.length ? Math.round(all.reduce((a, x) => a + score(x.c), 0) / all.length * 10) / 10 : 0;
  const good = all.filter(x => score(x.c) >= 65).length;
  $("#hsub").textContent = `Hoy: ${all.length} clips encontrados · ${good} muy buenos`;
  $("#hst").innerHTML = [["Clips generados", total, `score medio ${avg}/100`], ["Exportados", done, `${done} listos para subir`], ["Streams", jobs.length, "analizados"], ["Mejor clip", all.length ? Math.max(...all.map(x => score(x.c))) : 0, "nota sobre 100"]].map(s => `<div class="card st"><small>${s[0]}</small><b>${s[1]}</b><small>${s[2]}</small></div>`).join("");
  all.sort((a, b) => score(b.c) - score(a.c));
  $("#hbest").innerHTML = all.slice(0, 8).map((x, k) => `<div class="bi" data-go="#/editor/${x.jid}/${x.c.i}" style="cursor:pointer"><div class="th" style="width:150px;height:200px" data-thumb="${esc(x.c.thumb || "")}"><div class="th-shade"></div><div class="sc">${score(x.c)}</div><b style="position:absolute;left:8px;bottom:6px;z-index:2">#${k + 1}</b></div><div class="hbest-title" style="margin-top:6px;font-weight:700;font-size:13px">${esc(x.c.title)}</div><div class="pill" style="margin-top:4px">${esc(catName(x.c.cat))} · ${fmt(x.c.end - x.c.start)}</div></div>`).join("") || `<div class="sub">Todavía no hay clips. Empieza con un nuevo stream.</div>`;
  $$("#hbest .th").forEach(el => { const url = el.dataset.thumb; if (!url) return; const im = new Image(); im.onload = () => { el.style.backgroundImage = `url(${JSON.stringify(url)})`; el.style.backgroundSize = "cover"; el.style.backgroundPosition = "center" }; im.onerror = () => {}; im.src = url });
  if (all.length > 2 && window.SMFX) { const hb = $("#hbest"); hb.classList.add("barrel"); hb.style.cssText = ""; SMFX.barrel(hb) }
  $("#qfav").onclick = async () => { const m = await api("/api/pc/meta"); const k = Object.keys(m).reverse().find(k => m[k].fav); if (!k) return toast("Aún no tienes favoritos."); const [jid, i] = k.split(":"); location.hash = `#/editor/${jid}/${i}` };
}

/* ------------------------------------------------------------------ NUEVO STREAM */
function detectPlat(u) { u = (u || "").toLowerCase(); return /youtu\.?be/.test(u) ? "YouTube" : /twitch\.tv/.test(u) ? "Twitch" : /kick\.com/.test(u) ? "Kick" : /tiktok\.com/.test(u) ? "TikTok" : "" }
const PLATS = ["YouTube", "Twitch", "Kick", "TikTok"];
async function vNuevo(el) {
  const cfg = LS.get("nv", { n: 30, solo: "blur", estilo: "gamer" }); let file = null;
  el.innerHTML = `<h1>Nuevo stream</h1><div class="sub">Pega el enlace del directo o arrastra el archivo. La IA detecta el layout sola.</div>
  <div style="display:flex;gap:18px;align-items:flex-start"><div style="flex:1;display:flex;flex-direction:column;gap:14px;min-width:0">
  <div class="card"><span class="lab">Enlace del directo (YouTube, Twitch, Kick o TikTok)</span><div style="display:flex;gap:10px"><div class="inp" style="flex:1">${ic("link")}<input id="nurl" placeholder="https://www.twitch.tv/videos/…"></div><button class="btn" id="nbuscar">${ic("search")} Buscar VOD</button></div>
  <div class="row" style="margin-top:12px" id="nplat">${PLATS.map(p => `<span class="chip" data-p="${p}">${p}</span>`).join("")}</div></div>
  <div class="drop" id="ndrop"><div class="ci">${ic("up", 30)}</div><div style="font-size:20px;font-weight:800;color:var(--tx)" id="ndtitle">Arrastra aquí tu directo descargado</div><div id="ndsub">o haz clic para elegir el archivo</div><div style="font-size:12px">MP4, MKV, MOV, TS · directos de hasta 12 horas</div><input type="file" id="nfile" accept="video/*,.mkv,.ts" hidden></div>
  <div class="row" style="font-size:13px;color:var(--tx3)">Si el archivo es enorme, pega su ruta para no copiarlo: <div class="inp" style="flex:1;padding:7px 12px"><input id="npath" placeholder="C:\\Videos\\directo.mp4"></div></div>
  <div class="card" style="display:grid;grid-template-columns:1.1fr 1.3fr 1.3fr;gap:18px">
  <div><span class="lab">Nombre del streamer</span><div class="inp"><input id="nname" value="${esc(LS.get("lastname", S.lic.name || ""))}" placeholder="ElviejoEsteban"></div></div>
  <div><span class="lab">Clips a buscar (la IA marca los mejores)</span><div class="row" id="ncount">${[30, 40, 50].map(n => `<span class="chip" data-n="${n}">${n}</span>`).join("")}</div></div>
  <div><span class="lab">Cámara sola: fondo</span><div class="row" id="nsolo"><span class="chip" data-s="blur">Blur</span><span class="chip" data-s="negro">Negro</span></div></div>
  <div style="grid-column:1/-1"><span class="lab">¿Qué tipo de stream es? (cambia cómo la IA busca y arma los clips)</span><div class="row" id="ncat"></div><div id="ncathint" style="color:var(--tx3);font-size:12px;margin-top:6px"></div></div>
  <div style="grid-column:1/-1"><span class="lab">Estilo de un clic</span><div class="row" id="nest"></div></div>
  <div style="grid-column:1/-1;color:var(--tx3);font-size:13px">${ic("spark", 14)} Layout automático: la IA decide por cada clip entre cámara + gameplay y cámara sola (con el fondo que elegiste).</div></div>
  <button class="btn" id="ngo" style="font-size:16px;padding:15px">${ic("play", 16)} Empezar a buscar clips</button><div id="nerr" style="color:var(--bad)"></div></div>
  <div style="width:300px;display:flex;flex-direction:column;gap:14px;flex:none"><div class="card" style="border-color:var(--ac)"><div style="display:flex;gap:10px;align-items:center;margin-bottom:10px;color:var(--ac)">${ic("live", 22)}<b style="color:var(--tx);font-size:16px">Live de TikTok</b></div>
  <div style="color:var(--tx3);line-height:1.5;font-size:13px">Pega el usuario de un directo en curso y SmClips lo graba en vivo. Cuando termina, o tú lo detienes, busca los mejores momentos y crea los clips.</div>
  <div class="inp" style="margin-top:12px;padding:9px 12px"><input id="tkuser" placeholder="@usuario"></div><button class="btn ghost" id="tkgo" style="margin-top:10px;width:100%">Grabar live de TikTok</button></div>
  <div class="card" id="dvcard"><div style="display:flex;gap:10px;align-items:center;margin-bottom:8px;color:var(--ac)">${ic("bolt", 20)}<b style="color:var(--tx);font-size:16px">Directo en vivo</b></div>
  <div style="color:var(--tx3);font-size:13px;line-height:1.5">Pega el link de un directo de Kick, míralo en la app y corta clips con un botón. La IA les pone título, layout y subtítulos y te sugiere cuáles subir.</div>
  <div id="dvst" style="margin-top:10px;font-size:13px;color:var(--tx3)">Desconectado</div>
  <button class="btn" id="dvopen" style="width:100%;margin-top:12px">${ic("live", 16)} Configurar y conectar</button></div>
  <div class="card"><b style="display:block;margin-bottom:10px">Qué hace la IA</b><div style="color:var(--tx3);font-size:13px;line-height:1.9">${["Detecta solo cámara o cámara + gameplay", "Elige el layout de cada clip", "Escribe títulos y hashtags", "Pone subtítulos y reencuadra a la cara"].map(t => ic("check", 14) + " " + t).join("<br>")}</div></div>
  <div class="card"><b style="display:block;margin-bottom:10px">Streams recientes</b><div id="nrecent" style="font-size:13px"></div></div></div></div>`;
  const mark = () => { $$("#ncount .chip").forEach(c => c.classList.toggle("s", +c.dataset.n === cfg.n)); $$("#nsolo .chip").forEach(c => c.classList.toggle("s", c.dataset.s === cfg.solo)); $$("#nest .chip").forEach(c => c.classList.toggle("s", c.dataset.e === cfg.estilo)); LS.set("nv", cfg) };
  api("/api/pc/estilos").then(es => { $("#nest").innerHTML = es.map(e => `<span class="chip" data-e="${e.id}">${e.nombre}</span>`).join("") + `<span class="chip" data-e="">Ninguno</span>`; $$("#nest .chip").forEach(c => c.onclick = () => { cfg.estilo = c.dataset.e; mark() }); mark() }).catch(() => {});
  $$("#ncount .chip").forEach(c => c.onclick = () => { cfg.n = +c.dataset.n; mark() }); $$("#nsolo .chip").forEach(c => c.onclick = () => { cfg.solo = c.dataset.s; api("/api/pc/prefs", { json: { solo_style: cfg.solo } }).catch(() => {}); mark() }); mark();
  const url = $("#nurl"), upd = () => { const p = detectPlat(url.value); $$("#nplat .chip").forEach(c => c.classList.toggle("s", c.dataset.p === p)) };
  url.oninput = upd; $$("#nplat .chip").forEach(c => c.onclick = () => { const ex = { YouTube: "https://www.youtube.com/watch?v=", Twitch: "https://www.twitch.tv/videos/", Kick: "https://kick.com/", TikTok: "https://www.tiktok.com/@" }[c.dataset.p]; if (!url.value.trim() || PLATS.some(p0 => url.value.trim() === ({ YouTube: "https://www.youtube.com/watch?v=", Twitch: "https://www.twitch.tv/videos/", Kick: "https://kick.com/", TikTok: "https://www.tiktok.com/@" })[p0])) url.value = ex; url.focus(); upd() });
  const paintCat = () => { const cur = CATS.find(c => c[0] === (cfg.cat || "auto")) || CATS[0]; $("#ncat").innerHTML = CATS.map(c => `<span class="chip ${c[0] === cur[0] ? "s" : ""}" data-c="${c[0]}">${c[1]}</span>`).join(""); $("#ncathint").textContent = cur[2]; $$("#ncat .chip").forEach(ch => ch.onclick = () => { cfg.cat = ch.dataset.c; LS.set("nv", cfg); paintCat() }) }; paintCat();
  const drop = $("#ndrop"), fi = $("#nfile"), setFile = f => { file = f; $("#ndtitle").textContent = f ? f.name : "Arrastra aquí tu directo descargado"; $("#ndsub").textContent = f ? (f.size / 1e9).toFixed(2) + " GB · listo para analizar" : "o haz clic para elegir el archivo" };
  drop.onclick = () => fi.click(); fi.onchange = () => setFile(fi.files[0] || null);
  ["dragenter", "dragover"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add("over") })); ["dragleave", "drop"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove("over") }));
  drop.addEventListener("drop", e => { const f = e.dataTransfer.files[0]; if (f) { setFile(f); toast("Archivo listo. Pulsa «Empezar a buscar clips».") } });
  const go = async () => {
    const err = $("#nerr"); err.textContent = "";
    const u = url.value.trim(), path = $("#npath").value.trim();
    if (!u && !file && !path) { err.textContent = "Pega el enlace del directo o arrastra el archivo."; return }
    const fd = new FormData(); if (u) fd.append("url", u); else if (path) fd.append("path", path); else fd.append("file", file);
    const name = $("#nname").value.trim(); if (name) { fd.append("streamer_name", name); LS.set("lastname", name) }
    await startAnalyze(fd, cfg, !u && !path && file, err, $("#ngo"));
  };
  $("#ngo").onclick = go; $("#nbuscar").onclick = go;
  $("#tkgo").onclick = async () => { const u = $("#tkuser").value.trim().replace(/^@/, ""); if (!u) { toast("Escribe el usuario del directo, por ejemplo @usuario."); $("#tkuser").focus(); return } const fd = new FormData(); fd.append("url", `https://www.tiktok.com/@${u}/live`); fd.append("streamer_name", u); try { const r0 = await api("/api/analyze", { method: "POST", body: fd }); toast("Grabando el live de @" + u); location.hash = "#/progreso/" + (r0 && r0.id || "") } catch (e) { toast(e.message, 5000) } };
  api("/api/pc/live/status").then(v => { const d = $("#dvst"); if (d) d.innerHTML = v.running ? `<span class="dot" style="background:var(--ok)"></span>Conectado${v.win === false ? "" : ` · atajo <b>${esc(v.hotkey || "Ctrl+Alt+F9")}</b>`}` : (v.saved_url ? "Enlace guardado · desconectado" : "Desconectado") }).catch(() => {});
  $("#dvopen").onclick = () => { if (true) location.hash = "#/directo"; else deckWizard(() => { location.hash = "#/directo" }) };
  jobsList().then(js => { $("#nrecent").innerHTML = js.slice(0, 5).map(j => `<div style="padding:6px 0;border-bottom:1px solid var(--line);cursor:pointer;display:flex;justify-content:space-between;gap:8px" onclick="location.hash='#/${j.status === "ready" ? "clips" : "progreso"}/${j.id}'"><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(j.label || "Stream")}</span><span class="pill ${j.status === "ready" ? "ok" : "wait"}">${j.status === "ready" ? j.clips + " clips" : Math.round(j.progress || 0) + "%"}</span></div>`).join("") || `<span class="sub" style="margin:0">Aún no hay streams.</span>`; if (js.length) $("#nrecent").innerHTML += `<button class="btn sm ghost" style="margin-top:8px;width:100%" onclick="location.hash='#/misstreams'">Ver todos · reanudar o borrar</button>` });
}
async function startAnalyze(fd, cfg, hasFile, errEl, btn) {
  const settings = { layout: "smart", solo_style: cfg.solo || "blur" };
  if (cfg.estilo) { try { Object.assign(settings, await api("/api/pc/estilo/" + cfg.estilo)) } catch (e) {} }
  if (cfg.cat && cfg.cat !== "auto") fd.append("category", cfg.cat); fd.append("settings", JSON.stringify(settings)); fd.append("n_clips", String(cfg.n || 30)); fd.append("rigor", "flexible"); fd.append("min_score", "0"); fd.append("no_limit", "1"); fd.append("deep", "1"); fd.append("use_chat", "1");
  btn.disabled = true; const old = btn.innerHTML;
  try {
    let d;
    if (hasFile) {
      d = await new Promise((res, rej) => { const x = new XMLHttpRequest(); x.open("POST", "/api/analyze"); x.upload.onprogress = e => { if (e.lengthComputable) btn.textContent = "Subiendo archivo… " + Math.round(e.loaded / e.total * 100) + "%" }; x.onload = () => { let j = {}; try { j = JSON.parse(x.responseText) } catch (e) {} x.status < 300 ? res(j) : rej(new Error(j.error || "Error " + x.status)) }; x.onerror = () => rej(new Error("No se pudo subir el archivo")); x.send(fd) });
    } else d = await api("/api/analyze", { method: "POST", body: fd });
    if (d && d.id) location.hash = "#/progreso/" + d.id; else location.hash = "#/directo";
  } catch (e) { errEl.textContent = e.message; btn.disabled = false; btn.innerHTML = old }
}

/* ------------------------------------------------------------------ CLIPS DE HOY */
function vHoy(el) {
  const cfg = LS.get("hoy", { plat: "Kick", n: 10 }); const nv = LS.get("nv", { solo: "blur", estilo: "gamer" });
  el.innerHTML = `<h1>Clips de hoy</h1><div class="sub">Dime de qué directo quieres sacar clips y la IA hace el resto.</div>
  <div style="display:flex;justify-content:center"><div class="card" style="width:640px;padding:28px">
  <span class="lab">Nombre del streamer</span><div class="inp" style="margin-bottom:20px">${ic("user")}<input id="hname" value="${esc(LS.get("lastname", S.lic.name || ""))}"></div>
  <span class="lab">Plataforma donde estuvo en directo</span><div class="row" id="hplat" style="margin-bottom:20px">${PLATS.map(p => `<span class="chip" data-p="${p}">${p}</span>`).join("")}</div>
  <span class="lab">Cuántos clips quieres al final</span><div class="row" id="hn" style="margin-bottom:6px">${[5, 10, 15, 20, 30, 40, 50].map(n => `<span class="chip" data-n="${n}">${n}</span>`).join("")}<span class="chip" id="hcw" style="padding:0 6px 0 12px;display:inline-flex;align-items:center;gap:6px">Otro <input id="hcu" type="number" inputmode="numeric" min="1" max="60" placeholder="máx 60" style="width:92px;background:var(--inp);border:1px solid var(--line2);border-radius:8px;color:var(--tx);padding:5px 6px;font:inherit"></span></div>
  <div style="color:var(--tx3);font-size:12px;margin-bottom:20px">La IA analiza el directo, busca más de 30 momentos y te deja los mejores arriba. Puedes poner el número que quieras (hasta 60).</div>
  <span class="lab">Cámara sola: fondo</span><div class="row" id="hsolo" style="margin-bottom:20px"><span class="chip" data-s="blur">Blur</span><span class="chip" data-s="negro">Negro</span></div>
  <div class="card" style="background:var(--bg2);color:var(--tx3);font-size:13px;line-height:1.8;margin-bottom:20px"><b style="color:var(--tx)">La IA se encarga de:</b><br>${["Elegir el layout de cada clip", "Crear títulos claros según lo que pasa", "Ponerle hashtags y subtítulos"].map(t => ic("check", 14) + " " + t).join("<br>")}</div>
  <div id="herr" style="color:var(--bad);margin-bottom:10px"></div><button class="btn" id="hgo" style="width:100%;font-size:16px">${ic("search", 17)} Buscar clips de hoy</button></div></div>`;
  const mark = () => { $$("#hplat .chip").forEach(c => c.classList.toggle("s", c.dataset.p === cfg.plat)); $$("#hn .chip[data-n]").forEach(c => c.classList.toggle("s", +c.dataset.n === cfg.n)); const hc = $("#hcw"); if (hc) { const std = [5, 10, 15, 20, 30, 40, 50].includes(cfg.n); hc.classList.toggle("s", !std); const hu = $("#hcu"); if (hu && !std && document.activeElement !== hu) hu.value = cfg.n } $$("#hsolo .chip").forEach(c => c.classList.toggle("s", c.dataset.s === nv.solo)); LS.set("hoy", cfg) };
  $$("#hplat .chip").forEach(c => c.onclick = () => { cfg.plat = c.dataset.p; mark() }); $$("#hn .chip[data-n]").forEach(c => c.onclick = () => { cfg.n = +c.dataset.n; const hu = $("#hcu"); if (hu) hu.value = ""; mark() }); const hu0 = $("#hcu"); if (hu0) hu0.oninput = () => { const v = Math.max(1, Math.min(60, parseInt(hu0.value, 10) || 0)); if (v) { cfg.n = v; mark() } }; $$("#hsolo .chip").forEach(c => c.onclick = () => { nv.solo = c.dataset.s; LS.set("nv", nv); mark() }); mark();
  $("#hgo").onclick = async () => {
    const name = $("#hname").value.trim(), err = $("#herr"); err.textContent = ""; if (!name) { err.textContent = "Escribe el nombre del streamer."; return } LS.set("lastname", name);
    const b = $("#hgo"); b.disabled = true; b.textContent = "Buscando el directo…";
    try {
      const r = await api("/api/pc/today", { json: { platform: cfg.plat.toLowerCase(), name } });
      const fd = new FormData(); fd.append("url", r.url); fd.append("streamer_name", name); fd.append("streamer", name.toLowerCase());
      LS.set("topn_next", cfg.n); await startAnalyze(fd, { n: Math.min(60, Math.max(30, cfg.n)), solo: nv.solo, estilo: nv.estilo }, false, err, b);
    } catch (e) { err.textContent = e.message; b.disabled = false; b.innerHTML = ic("search", 17) + " Buscar clips de hoy" }
  };
}

/* ------------------------------------------------------------------ PROGRESO */
function vProgreso(el, jid) {
  if (!jid) { location.hash = "#/nuevo"; return }
  el.innerHTML = `<h1>Preparando tu stream</h1><div class="sub">Puedes minimizar esta pantalla. Te avisamos cuando los clips estén listos.</div><div style="display:flex;gap:18px"><div class="card" style="flex:1;padding:8px 22px" id="psteps"></div>
  <div style="width:320px;display:flex;flex-direction:column;gap:14px;flex:none"><div class="card" id="pinfo"></div><div class="card" style="text-align:center"><div style="font-size:34px;font-weight:800" id="ppct">0%</div><div style="color:var(--tx3);margin-bottom:12px">Progreso total</div><div class="bar"><i id="pbar" style="width:0"></i></div></div>
  <button class="btn" id="presume" style="display:none;order:-1">Reanudar donde iba</button><button class="btn ghost" onclick="location.hash='#/home'">Minimizar</button><button class="btn ghost red" id="pcancel">Cancelar y borrar</button></div></div>`;
  $("#pcancel").onclick = async () => { if (!confirm("¿Cancelar este stream y borrarlo del celular? Se elimina también lo que ya se había descargado.")) return; try { await api("/api/cancel/" + jid, { method: "POST" }).catch(() => {}); await api("/api/pc/v62/purge", { json: { ids: [jid] } }); toast("Stream borrado.") } catch (e) { toast(e.message, 4000); return } clearInterval(S.timer); location.hash = "#/nuevo" };
  $("#presume").onclick = async () => { try { await api("/api/pc/v62/resume/" + jid, { json: {} }); toast("Reanudando…"); $("#presume").style.display = "none"; if (S.timer) clearInterval(S.timer); S.timer = setInterval(tick, 1500); tick() } catch (e) { toast(e.message, 5000) } };
  const STEPS = [["Buscando el VOD", 0, 6], ["Descargando", 6, 40], ["Detectando momentos", 40, 70], ["Analizando layout con IA", 70, 85], ["Generando clips, títulos y hashtags", 85, 100]];
  const tick = async () => {
    let j; try { j = await api("/api/job/" + jid) } catch (e) { return }
    const p = Math.max(0, Math.min(100, j.progress || 0));
    if (j.status === "ready") { toast("Tus clips están listos."); location.hash = "#/clips/" + jid; if (window.SMX_PROMPT_REVIEW) setTimeout(() => window.SMX_PROMPT_REVIEW(jid), 400); return }
    $("#ppct").textContent = Math.round(p) + "%"; $("#pbar").style.width = p + "%";
    const isLive = /LIVE/.test(j.label || ""), LN = ["Buscando el directo", "Grabando el directo", "Detectando momentos", "Analizando layout con IA", "Generando clips, títulos y hashtags"]; $("#psteps").innerHTML = STEPS.map(([n0, a, b], k) => { const n = isLive ? LN[k] : n0; const st = p >= b ? "done" : p >= a ? "cur" : "w"; return `<div class="step ${st}"><div class="c">${st === "done" ? ic("check", 16) : st === "cur" ? "●" : "○"}</div><div style="flex:1"><b>${n}</b><div style="color:var(--tx3);font-size:13px;margin-top:2px">${st === "cur" ? esc(j.stage || "En curso…") : st === "done" ? "Listo" : "En espera"}</div>${st === "cur" ? `<div class="bar" style="margin-top:8px;max-width:420px"><i style="width:${Math.round((p - a) / (b - a) * 100)}%"></i></div>` : ""}</div></div>` }).join("");
    const m = j.meta;
    $("#pinfo").innerHTML = `<span class="lab">Streamer</span><b>${esc(j.streamer_name || j.label || "—")}</b><div style="height:12px"></div><span class="lab">Duración</span><b>${m ? fmt(m.duration) : "—"}</b><div style="height:12px"></div><span class="lab">Estado</span><b>${esc(j.stage || j.status)}</b>${j.error ? `<div style="color:var(--bad);margin-top:10px">${esc(j.error)}</div>` : ""}`;
    if (j.status === "error" || j.status === "cancelled") { clearInterval(S.timer); $("#pcancel").textContent = "Borrar este stream"; api("/api/pc/v62/streams").then(l => { const me = l.find(x => x.id === jid); if (me && me.resumable) $("#presume").style.display = "" }).catch(() => {}) }
  };
  tick(); S.timer = setInterval(tick, 1500);
}

/* ------------------------------------------------------------------ CLIPS (cuadrícula 3x3 / 4x4 + cola) */
async function vClips(el, jid) {
  const jobs = await jobsList();
  if (!jid) { const r = jobs.find(j => j.status === "ready"); jid = r && r.id }
  if (!jid) { el.innerHTML = `<h1>Clips</h1><div class="sub">Todavía no hay clips.</div><button class="btn" onclick="location.hash='#/nuevo'">${ic("plus")} Nuevo stream</button>`; return }
  let job = await api("/api/job/" + jid), meta = await api("/api/pc/meta").catch(() => ({}));
  const SHUT = { on: false, supported: false }; api("/api/pc/shutdown").then(r => { SHUT.on = r.on; SHUT.supported = r.supported; if (typeof render === "function") render() }).catch(() => {});
  const st = { grid: S.info.prefs && S.info.prefs.grid || 3, page: 0, filter: "best", sel: new Set(), topn: LS.get("topn_" + jid, LS.get("topn_next", 15)) };
  const exps = () => { const m = {}; (job.exports || []).forEach(e => { if (e.i != null) m[e.i] = e }); return m };
  const payload2 = c => { const o = { i: c.i, start: c.start, end: c.end, title: c.title, layout: c.layout || "" }; ["fl", "lbg", "dyn_zoom", "cut_silence", "cam", "game", "cx", "cy", "zoom", "captions", "cap_style", "loop_fade", "follow_face", "hook_first", "sfx_auto", "progress_bar", "title_hl"].forEach(k => { if (c[k] != null) o[k] = c[k] }); return o };
  const viewClip = i => {
    const c = job.clips.find(x => x.i === i); if (!c) return; const e = exps()[i], done = !!(e && e.status === "done"), busy = !!(e && (e.status === "running" || e.status === "queued"));
    const m = document.createElement("div"); m.className = "vmodal";
    m.innerHTML = `<div class="vbox"><div class="vp">${done ? `<video id="vv" src="/clipfile/${jid}/${e.n}" controls autoplay loop playsinline></video>` : `<canvas id="vc" width="540" height="960"></canvas><video id="vsrc" src="/vod/${jid}" preload="auto" playsinline style="display:none"></video>`}</div>
    <div class="vi"><div style="display:flex;justify-content:space-between;gap:10px"><b style="font-size:17px;line-height:1.3">${esc(c.title || "Clip")}</b><button class="btn ghost sm" id="vx" title="Cerrar (Esc)">✕</button></div>
    <div class="row" style="gap:6px;margin:8px 0"><span class="pill">${esc(catName(c.cat))}</span><span class="pill top">${score(c)} pts</span><span class="pill">${fmt(c.end - c.start)}</span></div>
    ${c.vx ? `<div style="color:var(--tx3);font-size:12px;margin-bottom:6px">⚡ ${esc(c.vx.reason)}</div>` : ""}
    <div class="sub" style="margin:6px 0 12px">${done ? "✅ Clip final con todos sus efectos, en la calidad exportada." : busy ? "⏳ Creando el clip final…" : "Vista previa rápida (aproximada). Toca «Crear clip final» para verlo ya editado y en calidad completa."}</div>
    <div class="row" style="gap:8px;flex-wrap:wrap"><button class="btn" id="vcc" style="background:linear-gradient(135deg,#7a5cff,#2f9bff);color:#fff;border:0">Editar</button>${done ? `<a class="btn ghost" href="/clipfile/${jid}/${e.n}?dl=1" download>Descargar</a><button class="btn ghost" id="vre">Rehacer</button>` : `<button class="btn" id="vgen" ${busy ? "disabled" : ""}>Crear clip final</button>`}</div>
    <div id="vmsg" class="sub" style="margin-top:10px"></div></div></div>`;
    document.body.appendChild(m);
    let alive = true, tmr = 0; const g = id => m.querySelector("#" + id);
    const kd = ev => { if (ev.key === "Escape") close() };
    function close() { alive = false; clearInterval(tmr); document.removeEventListener("keydown", kd); window.removeEventListener("hashchange", close); m.remove() }
    document.addEventListener("keydown", kd); window.addEventListener("hashchange", close);
    m.onclick = ev => { if (ev.target === m) close() }; g("vx").onclick = close; g("vcc").onclick = () => { close(); location.href = `/static/capcut.html?j=${encodeURIComponent(jid)}&i=${i}&ret=${encodeURIComponent("/#/clips/" + jid)}` };
    const wait = () => { tmr = setInterval(async () => { try { job = await api("/api/job/" + jid) } catch (x) { return } const ee = exps()[i];
      if (ee && ee.status === "done") { close(); render(); viewClip(i) } else if (ee && ee.status === "error") { clearInterval(tmr); g("vmsg").textContent = "No se pudo crear el clip: " + (ee.error || "error") } else if (ee) g("vmsg").textContent = (ee.stage || "Creando el clip…") + " " + Math.round(ee.progress || 0) + "%" }, 1500) };
    const gen = async () => { g("vmsg").textContent = "Enviando a exportar…"; try { await api("/api/export/" + jid, { json: { clips: [payload2(c)], settings: {}, force: true } }); job = await api("/api/job/" + jid); wait() } catch (x) { g("vmsg").textContent = x.message } };
    if (g("vgen")) g("vgen").onclick = () => { g("vgen").disabled = true; gen() }; if (g("vre")) g("vre").onclick = () => { g("vre").disabled = true; gen() }; if (busy) wait();
    if (!done) {
      const vs = g("vsrc"), cv = g("vc"), cx = cv.getContext("2d"), fc = job.facecam && typeof job.facecam === "object" && job.facecam.w ? { x: job.facecam.x, y: job.facecam.y, w: job.facecam.w, h: job.facecam.h } : null;
      const st = { layout: c.layout || "fill", cam: c.cam || fc, game: c.game || job.gamerect || null, cx: c.cx == null ? .5 : c.cx, cy: c.cy == null ? .5 : c.cy, zoom: c.zoom || 1, split_pct: (job.settings && job.settings.split_pct) || 38, cam_order: (job.settings && job.settings.cam_order) || "top", fl: c.fl, lbg: c.lbg || { mode: "blur" }, badge: "" };
      if (["split", "card", "flotante", "circle", "smart"].includes(st.layout) || !c.layout) api("/api/cazador/scene/" + jid + "/" + i).then(sc => { if (sc && sc.kind === "cam_only") st.layout = "soloblur"; else if (!c.layout || st.layout === "smart") st.layout = fc ? "split" : "fill" }).catch(() => {});
      vs.onloadedmetadata = () => { vs.currentTime = c.start; vs.play().catch(() => {}) }; vs.ontimeupdate = () => { if (vs.currentTime >= c.end) vs.currentTime = c.start };
      const loop = () => { if (!alive) return; if (vs.readyState >= 2 && window.LAY) { try { LAY.draw(cx, 540, 960, vs, st) } catch (x) {} } requestAnimationFrame(loop) }; loop();
      cv.onclick = () => vs.paused ? vs.play() : vs.pause();
    }
  };
  const render = () => {
    const per = st.grid === 1 ? 8 : st.grid * st.grid, all = [...job.clips].sort((a, b) => score(b) - score(a)); const rank = {}; all.forEach((c, k) => rank[c.i] = k + 1);
    const M = c => meta[jid + ":" + c.i] || {}; const cats = [...new Set(all.map(c => c.cat).filter(Boolean))];
    let list = all.filter(c => st.filter === "best" ? rank[c.i] <= st.topn : st.filter === "fav" ? M(c).fav : st.filter === "tag" ? (M(c).tags || []).includes("Para subir hoy") : st.filter === "search" ? !!c.search : st.filter === "all" ? true : c.cat === st.filter);
    const pages = Math.max(1, Math.ceil(list.length / per)); st.page = Math.min(st.page, pages - 1); const show = list.slice(st.page * per, st.page * per + per), E = exps();
    const live = (job.exports || []).filter(e => e.status !== "cancelled"), nd = live.filter(e => e.status === "done").length, wait = live.filter(e => e.status !== "done" && e.status !== "error").reduce((a, e) => a + (e.eta || 0), 0);
    el.innerHTML = `<div style="display:flex;align-items:center;gap:12px;margin-bottom:14px;flex-wrap:wrap"><div style="flex:1;min-width:240px"><h1>Clips de ${esc(job.streamer_name || job.label || "tu stream")}</h1><div class="sub" style="margin:2px 0 0">${job.clips.length} clips · los ${st.topn} mejores arriba</div></div>
    <select class="inp" id="cjob" style="width:auto;padding:8px 12px">${jobs.filter(j => j.status === "ready").map(j => `<option value="${j.id}" ${j.id === jid ? "selected" : ""}>${esc(j.label || j.id)}</option>`).join("")}</select>
    <span class="chip ${st.grid === 1 ? "s" : ""}" data-g="1" title="Una fila por clip">${ic("list", 15)} Lista</span><span class="chip ${st.grid === 3 ? "s" : ""}" data-g="3">${ic("grid", 15)} 3 × 3</span><span class="chip ${st.grid === 4 ? "s" : ""}" data-g="4">${ic("grid", 15)} 4 × 4</span>${SHUT.supported ? `<span class="chip ${SHUT.on ? "s" : ""}" id="shut" title="Cuando terminen todas las exportaciones, el PC se apaga en 90 s (puedes cancelar)">⏻ Apagar PC al terminar: ${SHUT.on ? "Sí" : "No"}</span>` : ""}
    <button class="btn ghost sm" id="cbest">Marcar los mejores</button><button class="btn ghost sm" id="cviral" title="Nota viral 0-100 con la razón">⚡ Puntuación viral</button><a class="btn ghost sm" id="czip" href="/api/cazador/zip/${jid}" download>${ic("dl", 15)} ZIP</a><button class="btn" id="cexp" ${st.sel.size ? "" : "disabled"}>${ic("dl", 16)} Exportar seleccionados (${st.sel.size})</button></div>
    <div class="row" style="margin-bottom:12px;gap:8px"><div class="inp" style="flex:1;min-width:260px;padding:8px 12px"><input id="csq" placeholder="🔎 Buscar clips por palabra: westcol, silla gamer, otra palabra…" value="${esc(st.q || "")}"></div><select class="inp" id="csn" style="width:auto;padding:8px 10px"><option>5</option><option selected>8</option><option>12</option><option>20</option></select><button class="btn sm" id="csbtn">Buscar clips</button></div>
    <div class="selbar"><b>${ic("check", 16)} Selección</b><span style="color:var(--tx3);font-size:13px;flex:1;min-width:200px">Marca los clips buenos con el cuadro de la esquina y borra de una vez los demás.</span><button class="btn sm ghost" id="sall">Marcar todos</button><button class="btn sm ghost" id="snone">Quitar marcas</button><button class="btn sm ghost" id="sinv">Invertir</button><select class="inp" id="stpl" style="padding:6px 8px;max-width:190px" title="Aplica un estilo a los clips marcados (o a todos si no marcaste ninguno)"><option value="">Aplicar estilo…</option>${(st.tpls || []).map(t => `<option value="${esc(t.id)}">${esc(t.name)}</option>`).join("")}</select><button class="btn sm ghost" id="scat" title="Cada clip usa el estilo que elegiste para su categoría">Estilo por categoría</button><button class="btn sm red ghost" id="sdel" ${st.sel.size && st.sel.size < job.clips.length ? "" : "disabled"}>${ic("trash", 14)} Borrar los no marcados (${st.sel.size ? Math.max(0, job.clips.length - st.sel.size) : 0})</button></div>
    <div class="row" style="margin-bottom:14px"><span class="chip ${st.filter === "best" ? "s" : ""}" data-f="best">Mejores ${st.topn}</span><span class="chip ${st.filter === "all" ? "s" : ""}" data-f="all">Todos</span><span class="chip ${st.filter === "fav" ? "s" : ""}" data-f="fav">${ic("star", 14)} Favoritos</span>${cats.map(c => `<span class="chip ${st.filter === c ? "s" : ""}" data-f="${esc(c)}">${esc(catName(c))}</span>`).join("")}<span class="chip ${st.filter === "tag" ? "s" : ""}" data-f="tag">${ic("tag", 14)} Para subir hoy</span><span class="chip ${st.filter === "search" ? "s" : ""}" data-f="search">🔎 Búsqueda</span></div>
    <div class="grid2 cgrid" style="grid-template-columns:repeat(${st.grid},minmax(0,1fr))">${show.map(c => { const e = E[c.i], m = M(c), fav = m.fav, sel = st.sel.has(c.i), lay = LAYN[c.layout || ""] || c.layout;
      const hs = (c.hashtags && c.hashtags.length ? c.hashtags : ["fyp", "clips", "streamer", c.cat || "momento"]).slice(0, 5).map(h => "#" + String(h).replace(/^#/, "")).join(" ");
      let state = ""; if (e) { if (e.status === "done") state = `<div class="row" style="gap:6px;margin-top:6px"><span class="pill ok">Listo</span><a class="btn sm ghost" style="padding:4px 9px" href="/clipfile/${jid}/${e.n}?dl=1" download>${ic("dl", 13)}</a><button class="btn sm ghost" style="padding:4px 9px" data-copy="${c.i}" title="Copiar título y hashtags">${ic("copy", 13)}</button></div>`; else if (e.status === "error") state = `<div style="margin-top:6px"><span class="pill" style="color:var(--bad);border-color:var(--bad)">Error</span></div>`; else if (e.status === "running") state = `<div style="margin-top:6px"><div style="display:flex;justify-content:space-between;font-size:12px;color:var(--tx2)"><span>Renderizando</span><b>${Math.round(e.progress || 0)}%</b></div><div class="bar" style="margin-top:4px"><i style="width:${Math.round(e.progress || 0)}%"></i></div>${e.eta ? `<div style="font-size:11px;color:var(--tx3);margin-top:2px">faltan ${fmt(e.eta)}</div>` : ""}</div>`; else state = `<div style="margin-top:6px"><span class="pill wait">En espera</span></div>` }
      return `<div class="clipcard ${sel ? "sel" : ""}" data-i="${c.i}"><div class="th" ${thumbStyle(c)} data-view="${c.i}" style="cursor:pointer" title="Ver el clip"><span class="pick ${sel ? "on" : ""}" data-pick="${c.i}" title="Marcar como bueno">${sel ? ic("check", 14) : ""}</span><div class="sc">${score(c)}</div></div><div style="display:flex;flex-direction:column;flex:1;min-width:0"><div style="display:flex;justify-content:space-between;gap:6px"><b style="font-size:13px;line-height:1.3">${esc(c.title || "Clip")}</b><button data-fav="${c.i}" style="color:${fav ? "var(--ac)" : "var(--tx3)"}">${ic("star", 17)}</button></div>
      <div class="row" style="gap:6px;margin-top:6px"><span class="pill">${ic("tag", 12)} ${esc(catName(c.cat))}</span>${rank[c.i] <= st.topn ? `<span class="pill top">Top ${rank[c.i]}</span>` : ""}${(m.tags || []).map(t => `<span class="pill">${esc(t)}</span>`).join("")}</div>
      <div style="color:var(--tx3);font-size:12px;margin-top:6px">${fmt(c.end - c.start)} · ${esc(lay)}</div>${c.vx ? `<div style="color:var(--tx3);font-size:12px;margin-top:4px">⚡ ${esc(c.vx.reason)}</div>` : ""}${c.search ? `<div style="color:var(--ac);font-size:12px;margin-top:4px">🔎 «${esc(c.search.q)}»</div>` : ""}${state}
      <div style="margin-top:auto;display:flex;gap:6px;padding-top:8px;flex-wrap:wrap"><button class="btn sm ghost" data-view="${c.i}">▶ Ver</button><button class="btn sm ghost" data-open="${c.i}">Editar</button><button class="btn sm ghost" data-pro="${c.i}" title="Editor Pro: timeline, texto, imágenes, música y efectos">Pro</button><button class="btn sm ghost" data-sel="${c.i}">${sel ? "Desmarcar" : "Marcar"}</button><button class="btn sm ghost" data-tag="${c.i}">${ic("tag", 13)}</button></div></div></div>` }).join("")}</div>
    <div style="display:flex;justify-content:center;gap:10px;margin-top:14px;align-items:center"><button class="btn ghost sm" id="pprev" ${st.page ? "" : "disabled"}>Anterior</button><span style="color:var(--tx3)">Página ${st.page + 1} de ${pages}</span><button class="btn ghost sm" id="pnext" ${st.page < pages - 1 ? "" : "disabled"}>Siguiente</button></div>
    ${live.length ? `<div class="qbar">${ic("dl", 16)} Cola de exportación: ${nd} de ${live.length} listos${wait ? " · faltan " + fmt(wait) : ""}<div class="bar" style="flex:1"><i style="width:${Math.round(live.reduce((a, e) => a + (e.status === "done" ? 100 : e.progress || 0), 0) / live.length)}%"></i></div><b>${Math.round(live.reduce((a, e) => a + (e.status === "done" ? 100 : e.progress || 0), 0) / live.length)}%</b></div>` : ""}`;
    $("#cjob").onchange = e => { location.hash = "#/clips/" + e.target.value };
    if ($("#shut")) $("#shut").onclick = async () => { const want = !SHUT.on; if (want && !confirm("Cuando terminen TODAS las exportaciones, el PC se apagará en 90 segundos.\n\nGuarda tu trabajo. Podrás cancelar desde aquí con «No apagar».")) return; try { const r = await api("/api/pc/shutdown", { json: { on: want } }); SHUT.on = r.on; render(); toast(want ? "Listo: se apagará al terminar de exportar." : "Apagado cancelado.") } catch (e) { toast(e.message, 5000) } };
    $$("[data-g]").forEach(b => b.onclick = () => { st.grid = +b.dataset.g; st.page = 0; api("/api/pc/prefs", { json: { grid: st.grid } }).catch(() => {}); render() });
    $$("[data-f]").forEach(b => b.onclick = () => { st.filter = b.dataset.f; st.page = 0; render() });
    $("#pprev").onclick = () => { st.page--; render() }; $("#pnext").onclick = () => { st.page++; render() };
    $$("[data-pick]").forEach(b => b.onclick = e => { e.stopPropagation(); const i = +b.dataset.pick; st.sel.has(i) ? st.sel.delete(i) : st.sel.add(i); render() });
    if (!st.tpls) api("/api/pc/templates").then(r => { st.tpls = r.items; if ($("#stpl")) render() }).catch(() => { st.tpls = [] });
    if ($("#stpl")) $("#stpl").onchange = async e => { const id = e.target.value; if (!id) return; const ids = [...st.sel]; try { const r = await api("/api/pc/templates/apply/" + jid, { json: { id, ids } }); toast(`Estilo aplicado a ${r.applied} clips.`); await refresh() } catch (er) { toast(er.message, 5000) } };
    if ($("#scat")) $("#scat").onclick = async () => { try { const r = await api("/api/pc/templates/applycat/" + jid, { json: {} }); toast(r.applied ? `Estilo por categoría aplicado a ${r.applied} clips.` : "Aún no elegiste estilo para ninguna categoría (se elige en el editor → Estilos).", 5000); await refresh() } catch (er) { toast(er.message, 5000) } };
    $("#sall").onclick = () => { job.clips.forEach(c => st.sel.add(c.i)); render() }; $("#snone").onclick = () => { st.sel.clear(); render() };
    $("#sinv").onclick = () => { const n = new Set(); job.clips.forEach(c => { if (!st.sel.has(c.i)) n.add(c.i) }); st.sel = n; render() };
    $("#sdel").onclick = async () => { const keep = job.clips.filter(c => st.sel.has(c.i)).map(c => c.i), del = job.clips.length - keep.length; if (!keep.length || !del) return;
      if (!confirm(`Se quedan ${keep.length} clips marcados y se borran ${del} que no marcaste (también sus videos ya exportados). Esto no se puede deshacer. ¿Seguir?`)) return;
      try { const r = await api("/api/pc/clips/keep/" + jid, { json: { keep } }); st.page = 0; st.filter = "all"; toast(`Borrados ${r.removed} clips. Quedan ${r.kept}.`); await refresh() } catch (e) { toast(e.message, 5000) } };
    $("#cbest").onclick = () => { all.slice(0, st.topn).forEach(c => st.sel.add(c.i)); render() };
    $("#cviral").onclick = async () => { const ai = confirm("¿Usar también la IA para dar la razón? (Aceptar = con IA si tienes clave · Cancelar = rápido y gratis)"); toast("Calculando puntuación viral…");
      try { await api("/api/cazador/viral/" + jid, { json: { ai } }); await refresh(); toast("Listo: ordenados por puntuación viral.") } catch (e) { toast(e.message, 5000) } };
    $("#csq").oninput = e => { st.q = e.target.value }; $("#csq").onkeydown = e => { if (e.key === "Enter") $("#csbtn").click() };
    $("#csbtn").onclick = async () => { const q = ($("#csq").value || "").trim(); if (!q) { toast("Escribe una palabra o frase para buscar."); return } st.q = q; $("#csbtn").disabled = true; $("#csbtn").textContent = "Buscando…";
      try { const r = await api("/api/cazador/search/" + jid, { json: { q, max: +$("#csn").value || 8 } }); await refresh(); st.filter = "search"; st.page = 0; render();
        toast(r.clips.length ? `Encontré ${r.clips.length} clips con «${q}» (${r.hits} menciones).` : `No encontré «${q}» en lo que se dijo.`, 5000) }
      catch (e) { $("#csbtn").disabled = false; $("#csbtn").textContent = "Buscar clips";
        if (/transcripci/i.test(e.message) && confirm(e.message + "\n\n¿Transcribir ahora? (tarda y gasta saldo de tu clave de voz)")) {
          try { await api("/api/cazador/transcribe/" + jid, { json: {} }); toast("Transcribiendo… te aviso cuando termine.", 6000);
            const tmr = setInterval(async () => { try { const s = await api("/api/cazador/transcribe/" + jid); if (s.state === "done" || s.has) { clearInterval(tmr); toast("Transcripción lista: vuelve a buscar.", 6000) } else if (s.state === "error") { clearInterval(tmr); toast(s.msg || "No se pudo transcribir.", 7000) } } catch (x) {} }, 5000) } catch (x) { toast(x.message, 6000) }
        } else toast(e.message, 6000) } };
    $$("[data-open]").forEach(b => b.onclick = () => location.hash = `#/editor/${jid}/${b.dataset.open}`);
    $$("[data-pro]").forEach(b => b.onclick = () => location.hash = `#/proclip/${jid}/${b.dataset.pro}`);
    $$("[data-view]").forEach(b => b.onclick = () => viewClip(+b.dataset.view));
    $$("[data-sel]").forEach(b => b.onclick = () => { const i = +b.dataset.sel; st.sel.has(i) ? st.sel.delete(i) : st.sel.add(i); render() });
    $$("[data-fav]").forEach(b => b.onclick = async () => { const i = +b.dataset.fav, c = job.clips.find(x => x.i === i), cur = M(c); const r = await api("/api/pc/meta", { json: { jid, i, fav: !cur.fav } }); meta[jid + ":" + i] = r.meta; render() });
    $$("[data-tag]").forEach(b => b.onclick = async () => { const i = +b.dataset.tag, cur = meta[jid + ":" + i] || {}; const v = prompt("Etiquetas separadas por coma (ej.: Para subir hoy, Mejor del stream)", (cur.tags || []).join(", ")); if (v == null) return; const r = await api("/api/pc/meta", { json: { jid, i, tags: v.split(",") } }); meta[jid + ":" + i] = r.meta; render() });
    $$("[data-copy]").forEach(b => b.onclick = async () => { const c = job.clips.find(x => x.i === +b.dataset.copy); const hs = (c.hashtags && c.hashtags.length ? c.hashtags : ["fyp", "clips", "streamer", c.cat || "momento"]).slice(0, 6).map(h => "#" + String(h).replace(/^#/, "")).join(" "); try { await navigator.clipboard.writeText(c.title + "\n" + hs); toast("Título y hashtags copiados.") } catch (e) { prompt("Copia esto:", c.title + "\n" + hs) } });
    $("#cexp").onclick = async () => {
      const clips = job.clips.filter(c => st.sel.has(c.i)).map(c => ({ i: c.i, start: c.start, end: c.end, title: c.title, layout: c.layout || "" }));
      try { const r = await api("/api/export/" + jid, { json: { clips, settings: {} } }); st.sel.clear(); toast(`En cola: ${clips.length} clips.`); await refresh() } catch (e) { toast(e.message, 5000) }
    };
  };
  const refresh = async () => { try { job = await api("/api/job/" + jid) } catch (e) { return } render() };
  render(); S.timer = setInterval(() => { if ((job.exports || []).some(e => e.status === "running" || e.status === "queued")) refresh() }, 2000);
}

/* ------------------------------------------------------------------ EDITOR (recortar · zoom · encuadre · música · título · layout) */
async function vEditor(el, jid, ci) {
  ci = +ci; el.className = "view flush"; let job; try { job = await api("/api/job/" + jid) } catch (e) { el.innerHTML = `<div style="padding:30px">${esc(e.message)}</div>`; return }
  const c0 = job.clips.find(c => c.i === ci); if (!c0) { location.hash = "#/clips/" + jid; return }
  const total = (job.meta && job.meta.duration) || 3600, sw = (job.meta && job.meta.width) || 1920, sh = (job.meta && job.meta.height) || 1080;
  const fc = job.facecam && typeof job.facecam === "object" ? job.facecam : null;
  const E = { start: c0.start, end: c0.end, title: c0.title || "", layout: c0.layout || "", cx: c0.cx == null ? .5 : c0.cx, cy: c0.cy == null ? .5 : c0.cy, zoom: c0.zoom || 1, title_on: c0.title_on !== false, overlays: JSON.parse(JSON.stringify(c0.overlays || [])), title_y: c0.title_y == null ? null : c0.title_y, title_scale: c0.title_scale || 1, title_style: c0.title_style || (job.settings && job.settings.title_style) || "lines", cam: c0.cam || (fc && fc.w ? { x: fc.x, y: fc.y, w: fc.w, h: fc.h } : { x: .68, y: .58, w: .3, h: .38 }), music: (job.settings && job.settings.music) || "", mvol: (job.settings && job.settings.music_volume != null) ? job.settings.music_volume : .18,
    fl: c0.fl || null, lbg: Object.assign({ mode: "blur", color: "000000", blur: 30 }, c0.lbg || {}), game: c0.game || null,
    title_hl: c0.title_hl || null, captions: c0.captions == null ? !(job.settings && job.settings.captions === false) : !!c0.captions, cap_style: c0.cap_style || (job.settings && job.settings.caption_style) || "karaoke", loop_fade: !!c0.loop_fade, follow_face: !!c0.follow_face, hook_first: !!c0.hook_first, sfx_auto: !!c0.sfx_auto, progress_bar: !!c0.progress_bar,
    dyn_zoom: c0.dyn_zoom || 0, cut_silence: c0.cut_silence == null ? !!(job.settings && job.settings.cut_silence) : !!c0.cut_silence,
    vs: { enhance_speech: !!(job.settings && job.settings.enhance_speech), normalize: !(job.settings && job.settings.normalize === false), speed: (job.settings && job.settings.speed) || 1,
          mute_profanity: !!(job.settings && job.settings.mute_profanity), profanity_sound: (job.settings && job.settings.profanity_sound) || "mute", tts_text: "", tts_voice: (job.settings && job.settings.tts_voice) || "nova" } };
  if (E.layout === "solonegro") { E.layout = "soloblur"; E.lbg.mode = "black" }      // el fondo negro ahora es una opción de fondo
  let T0 = Math.max(0, E.start - 90), T1 = Math.min(total, E.end + 90); let loopOn = true, tab = "cut", ovl = "frame", hist = [JSON.stringify(E)], hi = 0, tracks = [], dirty = false;
  el.innerHTML = `<div class="ed"><div class="top"><button class="btn ghost sm" id="eback">${ic("back", 15)} Clips</button><b>Editor</b><span style="color:var(--tx3)" id="etitle"></span><div style="flex:1"></div>
  <button class="btn ghost sm" id="eun" title="Deshacer (Ctrl+Z)">${ic("undo", 15)} Deshacer</button><button class="btn ghost sm" id="ere" title="Rehacer (Ctrl+Y)">${ic("redo", 15)} Rehacer</button><button class="btn ghost sm" id="esave" title="Ctrl+S">${ic("save", 15)} Guardar</button><button class="btn ghost sm" id="epro" title="Abrir en el Editor Pro (timeline, imágenes, efectos)">Editor Pro</button><button class="btn sm" id="eexp" title="Ctrl+E">${ic("dl", 15)} Exportar</button></div>
  <div class="mid"><div class="rail">${[["cut", "cut", "Recortar"], ["zoom", "zoom", "Zoom"], ["frame", "crop", "Encuadre"], ["music", "music", "Música"], ["title", "text", "Título"], ["text", "text", "Texto"], ["lay", "layout", "Layout"], ["subs", "text", "Subtítulos"], ["rhythm", "zoom", "Ritmo"], ["fx", "spark", "Efectos"], ["voice", "music", "Voz"], ["tpl", "layout", "Estilos"], ["pub", "dl", "Publicar"]].map(([id, i, n]) => `<button data-t="${id}">${ic(i, 20)}${n}</button>`).join("")}</div>
  <div class="panel" id="epanel"></div><div class="stage"><div class="vwrap" id="vw"><video id="vid" src="/vod/${jid}" preload="auto"></video><div id="ovl"></div></div><div class="lvw"><canvas id="lv" width="270" height="480"></canvas><label class="lvh" style="cursor:pointer"><input type="checkbox" id="tkt"> Ver como TikTok (rojo = lo que tapa la app)</label></div></div></div>
  <div class="tlw"><div class="tbar"><button class="tb" id="etoS" title="Ir al inicio del clip (Inicio)">${ic("back", 15)}</button><button class="tb" id="em1" title="−1 s (←)">−1s</button><button class="tb pl" id="eplay" title="Reproducir (Espacio)">${ic("play", 16)}</button><button class="tb" id="ep1" title="+1 s (→)">+1s</button><button class="tb" id="etoE" title="Ir al final del clip (Fin)">${ic("fwd", 15)}</button>
    <span class="tc"><b id="etime">0:00.0</b><span style="color:var(--tx3)"> / <b id="edur"></b></span></span><label class="tl" title="Repetir el clip al llegar al final"><input type="checkbox" id="eloop" checked> Repetir</label><div style="flex:1"></div>
    <span class="tl" style="gap:4px">Línea de tiempo <button class="tb" id="tzo" title="Alejar">−</button><button class="tb" id="tzf" title="Ajustar al clip">Ajustar</button><button class="tb" id="tzi" title="Acercar">+</button></span></div>
  <div class="lanes" id="lanes"><div class="lrow"><div class="ll"></div><div class="lc ruler" id="ruler"></div></div>
    <div class="lrow"><div class="ll">${ic("film", 13)} Video</div><div class="lc"><div class="track" id="trk"><canvas id="wave" height="44"></canvas><div class="seg" id="seg"></div><div class="hd" id="h0"></div><div class="hd" id="h1"></div></div></div></div>
    <div class="lrow s"><div class="ll">${ic("text", 13)} Título</div><div class="lc" id="ln_t"></div></div>
    <div class="lrow s"><div class="ll">${ic("text", 13)} Textos</div><div class="lc" id="ln_x"></div></div>
    <div class="lrow s"><div class="ll">${ic("text", 13)} Subtít.</div><div class="lc" id="ln_s"></div></div>
    <div class="lrow s"><div class="ll">${ic("music", 13)} Audio</div><div class="lc" id="ln_a"></div></div>
    <div class="phwrap"><div class="ph" id="ph"></div></div></div></div></div>`;
  const vid = $("#vid"), trk = $("#trk");
  const warn = m => { if (!el.querySelector(".edwarn")) el.insertAdjacentHTML("beforeend", `<div class="edwarn">${m}</div>`) };
  const vdiag = hard => fetch("/vod/" + jid, { method: "HEAD" }).then(r => { if (r.status === 404) warn("Este directo ya no tiene su video de trabajo (se borró o no se llegó a crear). Vuelve a analizar el directo para poder editarlo."); else if (!r.ok) warn("El servidor no pudo entregar el video (error " + r.status + ")."); else if (hard) warn("El video existe pero esta ventana no pudo reproducirlo. Cierra SmClips y ábrelo de nuevo; si sigue igual, avisa a soporte.") }).catch(() => warn("No se pudo contactar el servidor de SmClips. Ciérralo y ábrelo de nuevo."));
  vid.addEventListener("error", () => vdiag(true)); setTimeout(() => { if (vid.readyState < 1) vdiag(false) }, 9000);
  const SCN = { kind: "unknown", people: null }, GUARD = ["split", "card", "flotante", "circle", "smart"];
  api("/api/cazador/scene/" + jid + "/" + ci).then(sc => { SCN.kind = (sc && sc.kind) || "unknown"; SCN.people = (sc && sc.people) || null; if (SCN.kind === "duo" && ["", "smart", "auto"].includes(E.layout)) toast("Detecté dos personas: se exporta como «Dos personas» (una arriba y otra abajo).", 5000); if (SCN.kind === "cam_only" && GUARD.includes(E.layout)) toast("Este clip es de solo cámara: se exporta como Solo cámara (layout inteligente).", 5000) }).catch(() => {}); $("#etitle").textContent = "· Clip " + (job.clips.findIndex(c => c.i === ci) + 1) + " · " + esc(c0.title || "");
  const px = t => (t - T0) / (T1 - T0) * trk.clientWidth, tt = x => T0 + x / trk.clientWidth * (T1 - T0);
  const snap = () => { const s = JSON.stringify(E); if (s === hist[hi]) return; hist = hist.slice(0, hi + 1); hist.push(s); hi = hist.length - 1; dirty = true };
  const restore = s => { Object.assign(E, JSON.parse(s)); dirty = true; paint() };
  const undo = () => { if (hi > 0) { hi--; restore(hist[hi]) } }, redo = () => { if (hi < hist.length - 1) { hi++; restore(hist[hi]) } };
  const stepsT = [1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 1200];
  function paintRuler() { const r = $("#ruler"), w = trk.clientWidth, span = T1 - T0; if (!r || !w) return; const want = Math.max(4, Math.floor(w / 90)), st = stepsT.find(x => span / x <= want) || 1200; let h = ""; for (let t = Math.ceil(T0 / st) * st; t <= T1; t += st) h += `<i style="left:${px(t)}px"><b>${fmt(t)}</b></i>`; r.innerHTML = h }
  const blk = (a, b, cls, label, tip) => { const l = px(Math.max(a, T0)), r = px(Math.min(b, T1)); if (r <= l) return ""; return `<div class="blk ${cls}" style="left:${l}px;width:${Math.max(3, r - l)}px" title="${esc(tip || label)}">${esc(label)}</div>` };
  function paintLanes() { const dur = E.end - E.start, set = (id, h) => { const n = document.getElementById(id); if (n) n.innerHTML = h };
    paintRuler();
    set("ln_t", E.title_on && E.title ? blk(E.start, E.end, "t", E.title) : "");
    set("ln_x", (E.overlays || []).filter(o => o.type === "text").map(o => blk(E.start + (o.t0 || 0), o.t1 != null && o.t1 >= 0 ? E.start + o.t1 : E.end, "x", o.text || "Texto")).join(""));
    set("ln_s", E.captions ? blk(E.start, E.end, "s", "Subtítulos · " + ({ karaoke: "palabra resaltada", palabra: "una palabra", simple: "frase simple" }[E.cap_style] || "")) : "");
    const pk = E.start + Math.min(Math.max((c0.t_peak != null ? c0.t_peak - c0.start : dur * .6), .8), Math.max(.8, dur - .8));
    set("ln_a", (E.music ? blk(E.start, E.end, "a", "♪ " + ((tracks.find(t => t.id === E.music) || {}).name || E.music)) : "") + (E.sfx_auto ? `<i class="mk" style="left:${px(E.start + .05)}px" title="Whoosh"></i><i class="mk" style="left:${px(pk)}px" title="Golpe en el momento fuerte"></i>` : "") + (E.hook_first ? `<i class="mk hk" style="left:${px(pk)}px" title="Este tramo se repite al inicio como gancho"></i>` : "")) }
  let waveD = null; const waveKey = () => T0.toFixed(1) + "-" + T1.toFixed(1);
  async function paintWave() { const cv = $("#wave"); if (!cv) return; const w = trk.clientWidth; if (!w) return; cv.width = w; const g = cv.getContext("2d"); g.clearRect(0, 0, w, 44);
    const k = waveKey(); if (!waveD || waveD.k !== k) { try { const r = await api(`/api/cazador/wave/${jid}?a=${T0.toFixed(2)}&b=${T1.toFixed(2)}&n=${Math.min(600, Math.round(w / 2))}`); waveD = { k, p: r.peaks || [] } } catch (e) { waveD = { k, p: [] } } }
    if (!alive) return; const p = waveD.p, bw = w / Math.max(1, p.length); g.fillStyle = "rgba(160,190,255,.35)"; p.forEach((v, i) => { const h = Math.max(1, v * 38); g.fillRect(i * bw, 22 - h / 2, Math.max(1, bw - 1), h) }) }
  const setWin = (a, b) => { T0 = Math.max(0, a); T1 = Math.min(total, b); waveD = null; paintTrack(); paintPh(); paintWave() };
  const zoomTL = f => { const c = vid.currentTime || (E.start + E.end) / 2, span = Math.min(total, Math.max(12, (T1 - T0) * f)); let a = c - span / 2; a = Math.max(0, Math.min(a, total - span)); setWin(a, a + span) };
  function paintTrack() { paintLanes(); $("#seg").style.left = px(E.start) + "px"; $("#seg").style.width = Math.max(2, px(E.end) - px(E.start)) + "px"; $("#h0").style.left = px(E.start) - 5 + "px"; $("#h1").style.left = px(E.end) - 5 + "px"; $("#edur").textContent = fmt(E.end - E.start) }
  function paintPh() { $("#ph").style.left = px(vid.currentTime || E.start) + "px"; $("#etime").textContent = fmtT(vid.currentTime || 0) }
  function paintOvl() {
    const o = $("#ovl"); o.innerHTML = ""; const mk = (cls, r, drag, onmove) => { const d = document.createElement("div"); d.className = "ovl " + cls; d.style.cssText = `left:${r.x * 100}%;top:${r.y * 100}%;width:${r.w * 100}%;height:${r.h * 100}%`; if (cls === "cam") d.innerHTML = '<span class="h"></span>'; o.appendChild(d); d.onpointerdown = ev => dragRect(ev, d, r, onmove, ev.target.classList.contains("h")); return d };
    if (tab === "frame" && ovl === "cam") { mk("cam", E.cam, true, (x, y, w, h) => { E.cam = { x, y, w, h } }) }
    else if (tab === "frame" || tab === "zoom") { const wf = Math.min(1, (9 / 16) * (sh / sw) / E.zoom), hf = Math.min(1, 1 / E.zoom), r = { x: E.cx * (1 - wf), y: E.cy * (1 - hf), w: wf, h: hf }; mk("fr", r, true, (x, y) => { E.cx = wf >= .999 ? .5 : Math.max(0, Math.min(1, x / (1 - wf))); E.cy = hf >= .999 ? .5 : Math.max(0, Math.min(1, y / (1 - hf))) }, true) }
  }
  function dragRect(ev, d, r, set, resize) {
    ev.preventDefault(); const vw = $("#vw").getBoundingClientRect(), sx = ev.clientX, sy = ev.clientY, o = { ...r };
    const mv = e => { const dx = (e.clientX - sx) / vw.width, dy = (e.clientY - sy) / vw.height; let x = o.x, y = o.y, w = o.w, h = o.h;
      if (resize) { w = Math.max(.08, Math.min(1 - x, o.w + dx)); h = Math.max(.08, Math.min(1 - y, o.h + dy)) } else { x = Math.max(0, Math.min(1 - w, o.x + dx)); y = Math.max(0, Math.min(1 - h, o.y + dy)) }
      set(x, y, w, h); paintOvl() };
    const up = () => { removeEventListener("pointermove", mv); removeEventListener("pointerup", up); snap(); paintPanel() }; addEventListener("pointermove", mv); addEventListener("pointerup", up);
  }
  const LAYS = [["", "Automático (la IA decide al exportar)"], ["smart", "Inteligente (solo cámara o cámara + gameplay según el clip)"], ["split", "Cámara + gameplay (dividido)"], ["flotante", "Cámara flotante (cámara redonda sobre el gameplay)"],
    ["duo", "Dos personas (una arriba y otra abajo)"], ["card", "Tarjeta (gameplay completo + cámara arriba)"], ["soloblur", "Solo cámara · borde a borde"], ["solo", "Solo cámara · redondeada"], ["fill", "Pantalla completa vertical"], ["game", "Solo gameplay"], ["horizontal", "Horizontal (barras negras)"]];
  const BG = [["blur", "Desenfocado"], ["black", "Negro"], ["color", "Color"], ["none", "Transparente"]];
  const DZ = [[0, "Apagado"], [1, "Suave"], [2, "Medio"], [3, "Fuerte"]];
  const bgUsed = () => ["flotante", "soloblur", "solo"].includes(E.layout);
  const clampN = (v, a, b) => Math.max(a, Math.min(b, v));
  // ---- vista vertical en vivo: el layout, el fondo y las medidas se ven al instante (aproximado; el export final es el que manda)
  const lv = document.getElementById("lv"), lvc = lv.getContext("2d");
  const badgeText = () => { const u = (job.params && job.params.url) || "", ch = (job.settings && job.settings.channel_url) || ""; const m = (ch || u).match(/kick\.com\/([A-Za-z0-9_.-]+)/i); return m ? "/" + m[1].toUpperCase() : "" };
  const effLay = () => { const L = E.layout || "fill"; if (SCN.kind === "duo" && ["", "smart", "auto"].includes(E.layout)) return "duo"; if (SCN.kind === "cam_only" && GUARD.includes(L)) return "soloblur"; return L === "smart" ? "fill" : L };
  const liveState = () => ({ layout: effLay(), cam: E.cam, game: E.game || job.gamerect || null, cx: E.cx, cy: E.cy, zoom: E.zoom,
    split_pct: (job.settings && job.settings.split_pct) || 38, cam_order: (job.settings && job.settings.cam_order) || "top", fl: E.fl, lbg: E.lbg, badge: badgeText(), people: SCN.people });
  let tkOn = false; const tkEl = () => document.getElementById("tkt");
  const TIMG = {}; let lastT = null;
  const tImg = () => { const q = `/api/title_png?text=${encodeURIComponent(E.title)}&style=${E.title_style || "lines"}&red=${E.title_red === false ? 0 : 1}${E.title_hl && E.title_hl.length ? "&hl=" + encodeURIComponent(E.title_hl.join(",")) : ""}`; let o = TIMG[q]; if (!o && E.title.trim()) { o = TIMG[q] = new Image(); o.onload = () => drawLive(); o.src = q } if (o && o.complete && o.naturalWidth) lastT = o; return E.title.trim() ? lastT : null };
  const titleC = () => { if (E.title_y != null) return E.title_y; const l = effLay(); if (l === "split") { const p = ((job.settings && job.settings.split_pct) || 38) / 100; return (job.settings && job.settings.cam_order) === "bottom" ? 1 - p : p } if (/^solo/.test(l)) return .12; if (l === "multicam" || l === "duo") return .5; return .16 };
  const titleRect = (W, H) => { const im = E.title_on ? tImg() : null; if (!im) return null; const sc = W / 1080 * (E.title_scale || 1), w = im.naturalWidth * sc, h = im.naturalHeight * sc; return { im, x: (W - w) / 2, y: Math.max(3, Math.min(H - h - 3, H * titleC() - h / 2)), w, h } };
  const FONTS = { system: "Arial, sans-serif", impact: "Impact, Arial Black, sans-serif", serif: "Georgia, serif", mono: "Consolas, monospace", rounded: "Trebuchet MS, sans-serif" };
  const ovRect = (c, o, W, H) => { const fs = Math.max(10, W * (o.size || .06)); c.font = `800 ${fs}px ${FONTS[o.font] || FONTS.system}`; const w = c.measureText(o.text).width; return { fs, w, x: o.x * W - w / 2, y: o.y * H - fs / 2, h: fs } };
  const drawTexts = (c, W, H) => { const tr = titleRect(W, H); if (tr) c.drawImage(tr.im, tr.x, tr.y, tr.w, tr.h);
    (E.overlays || []).forEach(o => { if (o.type !== "text" || !o.text) return; const r = ovRect(c, o, W, H); c.textBaseline = "middle"; c.textAlign = "left";
      if (o.bg === "card") { c.fillStyle = "#fff"; c.fillRect(r.x - r.fs * .4, r.y - r.fs * .15, r.w + r.fs * .8, r.h * 1.3) } else if (o.bg === "box") { c.fillStyle = "rgba(0,0,0,.65)"; c.fillRect(r.x - r.fs * .3, r.y - r.fs * .1, r.w + r.fs * .6, r.h * 1.2) }
      const sk = { black: "#000", white: "#fff", yellow: "#ff0", red: "#f00", blue: "#00f", green: "#0f0" }[o.stroke || "black"];
      if (o.bg !== "card" && sk) { c.lineJoin = "round"; c.lineWidth = Math.max(2, r.fs * .16); c.strokeStyle = sk; c.strokeText(o.text, r.x, o.y * H) }
      c.fillStyle = o.bg === "card" ? "#000" : "#" + (o.color || "ffffff"); c.fillText(o.text, r.x, o.y * H) }) };
  const tHit = (x, y) => { for (let k = (E.overlays || []).length - 1; k >= 0; k--) { const o = E.overlays[k]; if (o.type !== "text" || !o.text) continue; const r = ovRect(lvc, o, lv.width, lv.height); if (x >= r.x - 8 && x <= r.x + r.w + 8 && y >= r.y - 8 && y <= r.y + r.h + 8) return { k } } const t = titleRect(lv.width, lv.height); if (t && x >= t.x && x <= t.x + t.w && y >= t.y && y <= t.y + t.h) return { title: true }; return null };
  function drawLive() { if (window.LAY && vid.readyState >= 2) { try { LAY.draw(lvc, lv.width, lv.height, vid, liveState()); drawTexts(lvc, lv.width, lv.height); if (tkEl() && tkEl().checked) LAY.tiktok(lvc, lv.width, lv.height, { user: (job.streamer_name || job.label || "tu_canal").replace(/\s+/g, "").toLowerCase(), caption: E.title }) } catch (e) {} } }
  let alive = true; const liveLoop = () => { if (!alive) return; drawLive(); requestAnimationFrame(liveLoop) }; liveLoop();
  const lvPos = ev => { const r = lv.getBoundingClientRect(); return [(ev.clientX - r.left) / r.width * lv.width, (ev.clientY - r.top) / r.height * lv.height, r] };
  const lvHover = lv.onpointermove = ev => { if (lv.dataset.drag) return; const [x, y] = lvPos(ev), h = (window.LAY && LAY.hit(liveState(), lv.width, lv.height, x, y)) || tHit(x, y); lv.style.cursor = h ? (h.handle ? "nwse-resize" : "move") : "default" };
  lv.onpointerdown = ev => {
    const [x, y, r] = lvPos(ev), th = tHit(x, y);
    if (th) { ev.preventDefault(); lv.dataset.drag = "1"; lv.setPointerCapture(ev.pointerId); const o = th.title ? null : E.overlays[th.k], ox = o ? o.x - x / lv.width : 0, oy = o ? o.y - y / lv.height : 0;
      lv.onpointermove = e => { const [mx, my] = lvPos(e); if (o) { o.x = clampN(mx / lv.width + ox, .02, .98); o.y = clampN(my / lv.height + oy, .02, .98) } else E.title_y = clampN(my / lv.height, .03, .97) };
      lv.onpointerup = () => { delete lv.dataset.drag; lv.onpointermove = lvHover; lv.onpointerup = null; snap(); paintPanel() }; return }
    const h = LAY.hit(liveState(), lv.width, lv.height, x, y); if (!h) return; ev.preventDefault();
    if (!E.fl) E.fl = LAY.flOf({}); E.fl = LAY.flOf({ fl: E.fl }); const b = E.fl[h.k], o = { ...b }, sx = ev.clientX, sy = ev.clientY; lv.dataset.drag = "1"; lv.setPointerCapture(ev.pointerId);
    lv.onpointermove = e => { const dx = (e.clientX - sx) / r.width, dy = (e.clientY - sy) / r.height;
      if (h.handle) { b.w = clampN(o.w + dx, .1, 1 - b.x); b.h = clampN(o.h + dy, .05, 1 - b.y) } else { b.x = clampN(o.x + dx, 0, 1 - b.w); b.y = clampN(o.y + dy, 0, 1 - b.h) } };
    lv.onpointerup = () => { delete lv.dataset.drag; lv.onpointermove = lvHover; lv.onpointerup = null; snap(); paintPanel() };
  };
  const layPanel = () => { const f = LAY.flOf({ fl: E.fl });
    return `<h4>Layout de este clip</h4><div style="color:var(--tx3);font-size:12px;margin:-4px 0 10px">Se cambia al instante en la vista vertical de la derecha.</div>
    ${LAYS.map(([v, n]) => `<div class="mtrack ${E.layout === v ? "s" : ""}" data-l="${v}">${n}</div>`).join("")}
    ${bgUsed() ? `<span class="lab" style="margin-top:14px">Fondo</span><div class="row">${BG.map(([v, n]) => `<span class="chip ${E.lbg.mode === v ? "s" : ""}" data-bg="${v}">${n}</span>`).join("")}</div>
      ${E.lbg.mode === "color" ? `<div class="row" style="margin-top:8px"><input type="color" id="bgc" value="#${E.lbg.color}"><span style="color:var(--tx3);font-size:12px">Color del fondo</span></div>` : ""}
      ${E.lbg.mode === "blur" ? `<span class="lab" style="margin-top:8px">Desenfoque <b id="bgbv">${E.lbg.blur}</b></span><input type="range" class="rg" id="bgb" min="5" max="60" value="${E.lbg.blur}">` : ""}
      ${E.lbg.mode === "none" ? `<div style="color:var(--tx3);font-size:12px;margin-top:8px">Transparente: este clip sale como <b>.webm con transparencia</b> (para ponerlo sobre otro video en un editor). TikTok e Instagram lo muestran con fondo negro. En este modo no se aplican silencios, velocidad, voz IA ni música.</div>` : ""}` : ""}
    ${E.layout === "flotante" ? `<span class="lab" style="margin-top:14px">Arrastra la cámara o el gameplay en la vista de la derecha · la esquina de abajo cambia el tamaño</span>
      <span class="lab">Esquinas de la cámara <b id="flrv">${Math.round(f.radius * 100)}%</b></span><input type="range" class="rg" id="flr" min="0" max="30" value="${Math.round(f.radius * 100)}">
      <span class="lab" style="margin-top:8px">Esquinas del gameplay <b id="flgv">${Math.round(f.gr * 100)}%</b></span><input type="range" class="rg" id="flg" min="0" max="30" value="${Math.round(f.gr * 100)}">
      <button class="btn sm ghost" id="flreset">Restablecer medidas</button>
      <div style="color:var(--tx3);font-size:12px;margin-top:8px">¿La cámara sale mal? Ve a «Encuadre → Cámara» y ajusta el recuadro azul.</div>` : ""}
    <div style="color:var(--tx3);font-size:12px;margin-top:12px">Para aplicar este layout y fondo a todos los clips, guarda este y usa «Aplicar a todos».</div>
    <button class="btn sm ghost" id="layall" style="margin-top:6px">Aplicar a todos los clips</button>` };
  const rhythmPanel = () => `<h4>Ritmo del clip</h4>
    <span class="lab">Zoom dinámico (se acerca en los momentos fuertes)</span><div class="row">${DZ.map(([v, n]) => `<span class="chip ${E.dyn_zoom === v ? "s" : ""}" data-dz="${v}">${n}</span>`).join("")}</div>
    <div class="row" style="margin-top:10px"><button class="btn sm ghost" id="dzpk" ${E.dyn_zoom ? "" : "disabled"}>Ver dónde acerca</button></div><div id="dzout" style="color:var(--tx3);font-size:12px;margin-top:6px"></div>
    <span class="lab" style="margin-top:18px">Silencios</span>
    <label style="display:flex;gap:8px;align-items:center;margin-bottom:8px"><input type="checkbox" id="csil" ${E.cut_silence ? "checked" : ""}> Quitar silencios de ESTE clip</label>
    <button class="btn sm ghost" id="silpk">¿Cuánto quitaría?</button><div id="silout" style="color:var(--tx3);font-size:12px;margin-top:6px"></div>
    <div style="color:var(--tx3);font-size:12px;margin-top:10px">El zoom se aplica a todo el cuadro. La vista previa en vivo no lo anima; se ve en el clip exportado.</div>`;
  const voicePanel = () => { const v = E.vs; return `<h4>Voz y audio</h4>
    <label style="display:flex;gap:8px;align-items:center;margin:6px 0"><input type="checkbox" id="vs_enh" ${v.enhance_speech ? "checked" : ""}> Mejorar la voz (quita ruido y parejo el volumen)</label>
    <label style="display:flex;gap:8px;align-items:center;margin:6px 0"><input type="checkbox" id="vs_nor" ${v.normalize ? "checked" : ""}> Normalizar volumen (-16 LUFS)</label>
    <span class="lab" style="margin-top:12px">Velocidad <b id="vs_spv">${(+v.speed).toFixed(2)}×</b></span><input type="range" class="rg" id="vs_sp" min="80" max="150" value="${Math.round(v.speed * 100)}">
    <span class="lab" style="margin-top:12px">Groserías</span><div class="row">${[["", "Dejar"], ["mute", "Silenciar"], ["beep", "Pitido"]].map(([k, n]) => `<span class="chip ${(!v.mute_profanity && k === "") || (v.mute_profanity && v.profanity_sound === k) ? "s" : ""}" data-pf="${k}">${n}</span>`).join("")}</div>
    <span class="lab" style="margin-top:12px">Voz con IA (se suma al inicio del clip)</span><div class="inp"><input id="vs_tt" placeholder="Texto que dirá la voz (vacío = sin voz)" value="${esc(v.tts_text)}"></div>
    <select class="inp" id="vs_tv" style="margin-top:8px">${["nova", "alloy", "echo", "fable", "onyx", "shimmer", "local"].map(x => `<option ${v.tts_voice === x ? "selected" : ""}>${x}</option>`).join("")}</select>
    <div style="color:var(--tx3);font-size:12px;margin-top:10px">Estos ajustes se aplican al exportar este clip (la voz IA necesita clave de OpenAI; «local» usa la voz del sistema).</div>` };
  const T3 = { done: {}, last: {} };
  function paintT3(r) { const o = document.getElementById("toptl"); if (!o) return;
    o.innerHTML = r.titles.map((t, k) => `<div class="mtrack ${E.title === t.title ? "s" : ""}" data-tt="${k}" title="${esc(t.style)}">${t.ai ? "✨ " : ""}${esc(t.title)}${(t.hl || []).length ? `<div style="font-size:11px;color:var(--tx3);margin-top:2px">En color: ${t.hl.map(esc).join(", ")}</div>` : ""}</div>`).join("") + (r.ai ? "" : '<div style="color:var(--tx3);font-size:12px">Sin clave de IA: opciones locales según lo que se dice. Con una clave gratis de Gemini salen más variadas.</div>');
    $$("[data-tt]").forEach(b => b.onclick = () => { const t = r.titles[+b.dataset.tt]; E.title = t.title; E.title_hl = t.hl && t.hl.length ? t.hl : null; snap(); paintPanel() }) }
  const chk = (id, on, label, hint) => `<label style="display:flex;gap:8px;align-items:flex-start;margin:10px 0"><input type="checkbox" id="${id}" ${on ? "checked" : ""} style="margin-top:3px"><span>${label}${hint ? `<div style="color:var(--tx3);font-size:12px;line-height:1.4">${hint}</div>` : ""}</span></label>`;
  const subsPanel = () => `<h4>Subtítulos</h4>${chk("sb_on", E.captions, "Poner subtítulos en este clip", "Se escriben mientras se dice cada palabra. Necesita la clave de voz gratis (Groq) en Mi cuenta.")}
    <span class="lab" style="margin-top:8px">Estilo</span><div class="row">${[["karaoke", "Palabra resaltada"], ["palabra", "Una palabra grande"], ["simple", "Frase simple"]].map(([v, n]) => `<span class="chip ${E.cap_style === v ? "s" : ""}" data-cs="${v}">${n}</span>`).join("")}</div>
    <div style="color:var(--tx3);font-size:12px;margin-top:12px;line-height:1.5">Se ven al exportar (la vista previa no los anima).</div>`;
  const fxPanel = () => `<h4>Efectos del clip</h4>
    ${chk("fx_hook", E.hook_first, "Gancho: el mejor momento va primero", "Pone 1,6 s del punto más fuerte al inicio y luego el clip completo.")}
    ${chk("fx_sfx", E.sfx_auto, "Efectos de sonido automáticos", "Un «whoosh» al empezar y un golpe en el momento fuerte. La música baja sola cuando hablas.")}
    ${chk("fx_face", E.follow_face, "Seguir la cara", "En el layout «Llenar» el recorte sigue a la persona aunque se mueva. Si no encuentra caras, queda centrado.")}
    ${chk("fx_loop", E.loop_fade, "Loop suave", "El final y el inicio se funden para que el video se repita sin corte.")}
    ${chk("fx_bar", E.progress_bar, "Barra de progreso", "Una barra fina que avanza durante el clip.")}`;
  const TPL = { items: null, by_cat: {} };
  const TKEYS = ["layout", "title_style", "title_red", "title_on", "title_scale", "captions", "cap_style", "loop_fade", "follow_face", "hook_first", "sfx_auto", "progress_bar", "dyn_zoom", "cut_silence"];
  const tplPanel = () => { if (!TPL.items) { api("/api/pc/templates").then(r => { TPL.items = r.items; TPL.by_cat = r.by_cat; if (tab === "tpl") paintPanel() }).catch(() => {}); return `<h4>Estilos</h4><div style="color:var(--tx3)">Cargando…</div>` }
    const cat = c0.cat || "";
    return `<h4>Estilos guardados</h4><div style="color:var(--tx3);font-size:12px;line-height:1.5;margin-bottom:8px">Un estilo junta layout, título, subtítulos y efectos. Toca uno para usarlo en este clip.</div>
    ${TPL.items.map(t => `<div class="mtrack" style="display:flex;align-items:center;gap:6px"><span style="flex:1;cursor:pointer" data-tp="${esc(t.id)}">${esc(t.name)}${TPL.by_cat[cat] === t.id ? " · para «" + esc(catName(cat)) + "»" : ""}</span>${t.builtin ? "" : `<button class="btn sm ghost" data-tdel="${esc(t.id)}" title="Borrar">${ic("trash", 13)}</button>`}</div>`).join("")}
    <div class="inp" style="margin-top:10px"><input id="tp_name" placeholder="Nombre para guardar el estilo de este clip"></div><button class="btn sm ghost" id="tp_save" style="margin-top:6px">${ic("save", 14)} Guardar este estilo</button>
    ${cat ? `<span class="lab" style="margin-top:16px">Estilo automático para «${esc(catName(cat))}»</span><select class="inp" id="tp_cat" style="margin-top:4px"><option value="">Ninguno</option>${TPL.items.map(t => `<option value="${esc(t.id)}" ${TPL.by_cat[cat] === t.id ? "selected" : ""}>${esc(t.name)}</option>`).join("")}</select><div style="color:var(--tx3);font-size:12px;margin-top:6px">En Clips, el botón «Estilo por categoría» lo aplica a todos los clips de ese tipo.</div>` : ""}` };
  const PUB = { data: null, files: null };
  const pubPanel = () => { const d = PUB.data;
    return `<h4>Publicar</h4>
    <div class="card" style="padding:12px;margin-bottom:10px;border-color:var(--ac)"><button class="btn" id="pb_one" style="width:100%">${ic("bolt", 16)} Publicar con un toque</button><div style="color:var(--tx3);font-size:12px;margin-top:6px;line-height:1.45">Manda el clip ya exportado a todas tus cuentas conectadas, con la descripción y los hashtags de cada red. Te muestra qué va a enviar antes de confirmar.</div></div>
    <div class="card" style="padding:12px;margin-bottom:10px"><b>Portada</b><div style="color:var(--tx3);font-size:12px;margin:4px 0 8px">Una imagen vertical con el título encima, lista para subir.</div><button class="btn sm ghost" id="pb_cov">${ic("film", 14)} Crear portada con el título</button><div id="pb_covo" style="margin-top:8px"></div></div>
    <button class="btn sm" id="pb_gen">${ic("spark", 14)} Escribir descripción y hashtags</button><div style="color:var(--tx3);font-size:12px;margin:6px 0 10px">Una versión para TikTok, Reels y Shorts, a partir de lo que se dice en el clip.</div>
    ${d ? d.nets.map(([k, n]) => `<div class="card" style="padding:10px;margin-top:8px"><b>${esc(n.name)}</b><textarea class="inp" data-pt="${k}" rows="4" style="width:100%;margin-top:6px">${esc(n.text)}</textarea><button class="btn sm ghost" data-pcopy="${k}" style="margin-top:6px">Copiar</button></div>`).join("") + (d.ai ? "" : '<div style="color:var(--tx3);font-size:12px;margin-top:6px">Sin clave de IA: texto local. Con Gemini gratis sale mejor.</div>') : ""}
    <span class="lab" style="margin-top:16px">Un archivo por red</span><div style="color:var(--tx3);font-size:12px;margin-bottom:8px">Primero exporta el clip. Luego crea copias listas para cada red (recorta a 60 s para Shorts y 90 s para Reels si hace falta).</div>
    <div class="row"><button class="btn sm ghost" id="pb_multi">Crear archivos TikTok · Reels · Shorts</button><button class="btn sm" id="pb_pub">${ic("share", 14)} Publicar o programar…</button></div><div id="pb_files" style="margin-top:8px"></div>` };
  const lastExport = async () => { let jj = job; try { jj = await api("/api/job/" + jid) } catch (e) {} const ex = (jj.exports || []).filter(e => e.i === ci && e.status === "done" && e.file); return ex.length ? ex[ex.length - 1] : null };
  function bindExtra2() { const g = id => document.getElementById(id);
    if (g("sb_on")) g("sb_on").onchange = e => { E.captions = e.target.checked; snap() };
    $$("[data-cs]").forEach(b => b.onclick = () => { E.cap_style = b.dataset.cs; snap(); paintPanel() });
    [["fx_hook", "hook_first"], ["fx_sfx", "sfx_auto"], ["fx_face", "follow_face"], ["fx_loop", "loop_fade"], ["fx_bar", "progress_bar"]].forEach(([id, k]) => { if (g(id)) g(id).onchange = e => { E[k] = e.target.checked; snap() } });
    $$("[data-tp]").forEach(b => b.onclick = () => { const t = TPL.items.find(x => x.id === b.dataset.tp); if (!t) return; Object.keys(t.v).forEach(k => { if (k === "layout" || TKEYS.includes(k)) E[k] = t.v[k] }); snap(); paintPanel(); drawLive(); toast("Estilo «" + t.name + "» aplicado a este clip.") });
    $$("[data-tdel]").forEach(b => b.onclick = async () => { if (!confirm("¿Borrar este estilo?")) return; try { const r = await api("/api/pc/templates/" + b.dataset.tdel, { method: "DELETE" }); TPL.items = r.items; TPL.by_cat = r.by_cat; paintPanel() } catch (e) { toast(e.message, 4000) } });
    if (g("tp_save")) g("tp_save").onclick = async () => { const name = g("tp_name").value.trim(); if (!name) { toast("Escribe un nombre.", 3000); return } const v = {}; TKEYS.forEach(k => { if (E[k] != null) v[k] = E[k] }); v.layout = E.layout || undefined;
      try { const r = await api("/api/pc/templates", { json: { name, v } }); TPL.items = r.items; TPL.by_cat = r.by_cat; paintPanel(); toast("Estilo guardado.") } catch (e) { toast(e.message, 4000) } };
    if (g("tp_cat")) g("tp_cat").onchange = async e => { try { const r = await api("/api/pc/templates/bycat", { json: { cat: c0.cat || "", id: e.target.value } }); TPL.by_cat = r.by_cat; toast(e.target.value ? "Listo: se usará para este tipo de clip." : "Quitado.") } catch (er) { toast(er.message, 4000) } };
    if (g("pb_gen")) g("pb_gen").onclick = async () => { g("pb_gen").disabled = true; g("pb_gen").textContent = "Escribiendo…"; try { const r = await api("/api/pc/post/" + jid + "/" + ci, { json: {} }); PUB.data = { ai: r.ai, nets: Object.entries(r.nets) }; paintPanel() } catch (e) { toast(e.message, 5000); paintPanel() } };
    $$("[data-pcopy]").forEach(b => b.onclick = async () => { const ta = document.querySelector(`[data-pt="${b.dataset.pcopy}"]`); try { await navigator.clipboard.writeText(ta.value); toast("Copiado.") } catch (e) { ta.select(); document.execCommand("copy"); toast("Copiado.") } });
    if (g("pb_pub")) g("pb_pub").onclick = async () => { const ex = await lastExport(); if (!ex) { toast("Primero exporta este clip (botón Exportar) y espera a que termine.", 5000); return }
      let n = PUB.data && PUB.data.nets.find(x => x[0] === "tiktok"); if (!PUB.data) { try { const r = await api("/api/pc/post/" + jid + "/" + ci, { json: {} }); PUB.data = { ai: r.ai, nets: Object.entries(r.nets) }; n = PUB.data.nets.find(x => x[0] === "tiktok") } catch (e) {} }
      const nn = n ? n[1] : { desc: "", tags: [] }; openPublish(jid, ci, ex, { title: E.title, desc: nn.desc, tags: nn.tags }) };
    if (g("pb_cov")) g("pb_cov").onclick = async () => { g("pb_cov").disabled = true; g("pb_covo").textContent = "Creando…"; try { const r = await api("/api/pc/portada/" + jid + "/" + ci, { json: { text: E.title || c0.title || "" } }); g("pb_covo").innerHTML = `<img src="${r.url}" style="width:100%;max-width:240px;border-radius:12px;display:block"><a class="btn sm ghost" style="margin-top:8px;display:inline-flex" href="${r.url}&dl=1" download="${r.name}">${ic("dl", 13)} Descargar portada</a>` } catch (e) { g("pb_covo").textContent = ""; toast(e.message, 5000) } g("pb_cov").disabled = false };
    if (g("pb_one")) g("pb_one").onclick = async () => { const ex = await lastExport(); if (!ex) { toast("Primero exporta este clip (botón Exportar) y espera a que termine.", 5500); return }
      try { const st = await api("/api/social/state"); const acc = st.accounts.filter(a => a.ok); if (!acc.length) { toast("Primero conecta una cuenta en Redes sociales.", 5000); location.hash = "#/redes"; return }
        if (!PUB.data) { const r = await api("/api/pc/post/" + jid + "/" + ci, { json: {} }); PUB.data = { ai: r.ai, nets: Object.entries(r.nets) } }
        const key = p => ({ tiktok: "tiktok", instagram: "reels", facebook: "reels", youtube: "shorts" }[p] || "tiktok"); const nets = Object.fromEntries(PUB.data.nets);
        if (!confirm("Se va a enviar a:\n\n" + acc.map(a => "• " + a.name + " (" + a.platform + ")").join("\n") + "\n\nPrivacidad: privada (puedes cambiarla en «Publicar o programar»). ¿Continuar?")) return;
        const r = await api("/api/social/enqueue", { json: { jid, n: ex.n, when: null, targets: acc.map(a => { const n = nets[key(a.platform)] || { desc: "", tags: [] }; return { account_id: a.id, title: E.title || c0.title || "", desc: n.desc, tags: n.tags, privacy: "private" } }) } });
        toast(r.queued ? `En la cola: ${r.queued}.` + (r.skipped.length ? " " + r.skipped.map(x => x.why).join(" ") : "") : (r.skipped[0] ? r.skipped[0].why : "No se añadió nada."), 7000); if (r.queued) location.hash = "#/redes" } catch (e) { toast(e.message, 6000) } };
    if (g("pb_multi")) g("pb_multi").onclick = async () => { const ex = await lastExport(); if (!ex) { toast("Primero exporta este clip (botón Exportar) y espera a que termine.", 5000); return }
      g("pb_files").textContent = "Creando…"; try { const r = await api("/api/pc/multired/" + jid + "/" + ex.n, { json: { nets: ["tiktok", "reels", "shorts"] } }); g("pb_files").innerHTML = r.files.map(f => f.file ? `<div style="margin:6px 0"><a class="btn sm ghost" href="${f.url}" download>${ic("dl", 13)} ${esc(f.name)}</a>${f.trimmed ? `<div style="color:var(--tx3);font-size:12px">${esc(f.note)}</div>` : ""}</div>` : `<div style="color:var(--red,#f66)">${esc(f.name)}: ${esc(f.note || "falló")}</div>`).join("") } catch (e) { g("pb_files").textContent = e.message } };
  }
  function bindExtra() {
    const g = id => document.getElementById(id);
    bindExtra2();
    $$("[data-bg]").forEach(b => b.onclick = () => { E.lbg.mode = b.dataset.bg; snap(); paintPanel() });
    if (g("bgc")) { g("bgc").oninput = e => { E.lbg.color = e.target.value.replace("#", "") }; g("bgc").onchange = () => snap() }
    if (g("bgb")) { g("bgb").oninput = e => { E.lbg.blur = +e.target.value; g("bgbv").textContent = e.target.value }; g("bgb").onchange = () => snap() }
    if (g("flr")) { g("flr").oninput = e => { E.fl = LAY.flOf({ fl: E.fl }); E.fl.radius = e.target.value / 100; g("flrv").textContent = e.target.value + "%" }; g("flr").onchange = () => snap() }
    if (g("flg")) { g("flg").oninput = e => { E.fl = LAY.flOf({ fl: E.fl }); E.fl.gr = e.target.value / 100; g("flgv").textContent = e.target.value + "%" }; g("flg").onchange = () => snap() }
    if (g("flreset")) g("flreset").onclick = () => { E.fl = null; snap(); paintPanel() };
    if (g("layall")) g("layall").onclick = async () => { if (!confirm("¿Poner este layout y fondo en TODOS los clips de este stream?")) return;
      try { await api("/api/clips/" + jid, { json: { clips: job.clips.slice(0, 40).map(c => ({ i: c.i, layout: E.layout, lbg: E.lbg, fl: E.fl || undefined })) } }); toast("Listo: todos los clips usan este layout.") } catch (e) { toast(e.message, 5000) } };
    $$("[data-dz]").forEach(b => b.onclick = () => { E.dyn_zoom = +b.dataset.dz; snap(); paintPanel() });
    if (g("dzpk")) g("dzpk").onclick = async () => { try { const r = await api("/api/cazador/zoompeaks/" + jid + "/" + ci + "?level=" + E.dyn_zoom); g("dzout").textContent = r.peaks.length ? "Acerca en: " + r.peaks.map(t => fmtT(t)).join(" · ") : "No encontré momentos fuertes; no acercará." } catch (e) { toast(e.message, 4000) } };
    if (g("csil")) g("csil").onchange = e => { E.cut_silence = e.target.checked; snap() };
    if (g("silpk")) g("silpk").onclick = async () => { g("silout").textContent = "Midiendo…"; try { const r = await api("/api/cazador/silences/" + jid + "/" + ci); g("silout").textContent = r.removed >= .6 ? `Quitaría ${r.removed.toFixed(1)} s de ${r.total.toFixed(0)} s (${r.pauses} pausas) → quedaría de ${r.after.toFixed(1)} s. Mide el recorte guardado.` : "No hay silencios largos que quitar." } catch (e) { g("silout").textContent = e.message } };
    const V = E.vs;
    if (g("vs_enh")) g("vs_enh").onchange = e => { V.enhance_speech = e.target.checked; snap() };
    if (g("vs_nor")) g("vs_nor").onchange = e => { V.normalize = e.target.checked; snap() };
    if (g("vs_sp")) { g("vs_sp").oninput = e => { V.speed = e.target.value / 100; g("vs_spv").textContent = V.speed.toFixed(2) + "×" }; g("vs_sp").onchange = () => snap() }
    $$("[data-pf]").forEach(b => b.onclick = () => { const k = b.dataset.pf; V.mute_profanity = !!k; if (k) V.profanity_sound = k; snap(); paintPanel() });
    if (g("vs_tt")) { g("vs_tt").oninput = e => { V.tts_text = e.target.value }; g("vs_tt").onchange = () => snap() }
    if (g("vs_tv")) g("vs_tv").onchange = e => { V.tts_voice = e.target.value; snap() };
    if (g("topts")) g("topts").onclick = async () => { const o = g("toptl"); o.innerHTML = '<span style="color:var(--tx3);font-size:12px">Leyendo lo que pasa en el clip y pensando títulos…</span>';
      try { const r = await api("/api/pc/titles3/" + jid + "/" + ci, { json: {} }); T3.last[ci] = r; paintT3(r) } catch (e) { o.textContent = e.message } };
    if (T3.last[ci] && g("toptl")) paintT3(T3.last[ci]);
  }
  const textPanel = () => `<h4>Texto</h4><div style="color:var(--tx3);font-size:12px;margin:-4px 0 10px;line-height:1.5">Pon los textos que quieras: se ven al instante en la vista vertical y puedes <b>arrastrarlos</b> ahí mismo.</div><button class="btn sm" id="txadd">${ic("plus", 14)} Añadir texto</button>
    ${(E.overlays || []).map((o, k) => o.type !== "text" ? "" : `<div class="card" style="padding:12px;margin-top:10px"><div class="inp"><input data-ot="${k}" value="${esc(o.text)}" placeholder="Escribe aquí"></div>
      <div class="row" style="margin-top:8px;flex-wrap:nowrap"><input type="color" data-oc="${k}" value="#${o.color || "ffffff"}" title="Color"><select class="inp" data-ob="${k}" style="padding:6px 8px;flex:1">${[["outline", "Con contorno"], ["card", "Tarjeta blanca"], ["box", "Caja oscura"], ["none", "Sin fondo"]].map(([v, n]) => `<option value="${v}" ${o.bg === v ? "selected" : ""}>${n}</option>`).join("")}</select><button class="btn sm ghost red" data-od="${k}" title="Borrar">${ic("trash", 13)}</button></div>
      <span class="lab" style="margin-top:8px">Tamaño</span><input type="range" class="rg" data-os="${k}" min="25" max="200" value="${Math.round((o.size || .06) * 1000)}"></div>`).join("")}`;
  function paintPanel() {
    const p = $("#epanel"); $$(".rail button").forEach(b => b.classList.toggle("on", b.dataset.t === tab));
    if (tab === "cut") p.innerHTML = `<h4>Recortar el clip</h4><span class="lab">Inicio</span><div class="row"><div class="inp" style="flex:1;padding:8px 12px"><input id="in0" value="${fmtT(E.start)}"></div><button class="btn sm ghost" id="set0">Aquí</button></div><span class="lab" style="margin-top:12px">Final</span><div class="row"><div class="inp" style="flex:1;padding:8px 12px"><input id="in1" value="${fmtT(E.end)}"></div><button class="btn sm ghost" id="set1">Aquí</button></div><div style="margin-top:14px;color:var(--tx3);font-size:13px">Arrastra las manijas blancas de la línea de tiempo o usa I / O en el teclado. Duración: <b>${fmt(E.end - E.start)}</b>.</div><div class="row" style="margin-top:14px"><button class="btn sm ghost" id="ext0">−5 s al inicio</button><button class="btn sm ghost" id="ext1">+5 s al final</button></div>`;
    if (tab === "zoom") p.innerHTML = `<h4>Zoom del clip</h4><span class="lab">Intensidad <b id="zv">${Math.round(E.zoom * 100)}%</b></span><input type="range" class="rg" id="zr" min="100" max="300" value="${Math.round(E.zoom * 100)}"><div style="margin-top:12px;color:var(--tx3);font-size:13px">Arrastra el cuadro amarillo del video para centrar el zoom (por ejemplo en tu cara). El zoom se aplica a todo el clip.</div><button class="btn sm ghost" id="zreset" style="margin-top:14px">Sin zoom</button>`;
    if (tab === "frame") p.innerHTML = `<h4>Encuadre</h4><div class="row"><span class="chip ${ovl === "frame" ? "s" : ""}" data-o="frame">Vista vertical</span><span class="chip ${ovl === "cam" ? "s" : ""}" data-o="cam">Cámara</span></div><div style="margin-top:12px;color:var(--tx3);font-size:13px;line-height:1.5">${ovl === "cam" ? "Mueve y cambia de tamaño el cuadro azul para marcar dónde estás tú (para el layout cámara + gameplay). No se renderiza nada hasta que exportas." : "Mueve el cuadro amarillo: es lo que se verá en el video vertical."}</div>${ovl === "cam" ? `<button class="btn sm ghost" id="camauto" style="margin-top:12px">Detectar mi cámara</button>` : ""}`;
    if (tab === "music") p.innerHTML = `<h4>Música</h4><div class="mtrack ${!E.music ? "s" : ""}" data-m="">Sin música</div>${tracks.map(t => `<div class="mtrack ${E.music === t.id ? "s" : ""}" data-m="${esc(t.id)}">${ic("music", 15)} ${esc(t.name)}</div>`).join("")}<button class="btn sm ghost" id="madd" style="margin-top:8px">${ic("plus", 14)} Agregar canciones</button><input type="file" id="mfile" accept="audio/*" multiple hidden><span class="lab" style="margin-top:16px">Volumen <b id="mv">${Math.round(E.mvol * 100)}%</b></span><input type="range" class="rg" id="mr" min="0" max="100" value="${Math.round(E.mvol * 100)}"><div style="color:var(--tx3);font-size:12px;margin-top:8px">La música se aplica al exportar y baja sola cuando hablas.</div>`;
    if (tab === "title") p.innerHTML = `<h4>Título</h4><div class="row" style="margin-bottom:8px"><button class="btn sm ghost" id="topts">✨ 3 títulos con IA para este video</button></div><div id="toptl"></div><div class="inp"><input id="ti" value="${esc(E.title)}" placeholder="Escribe el título"></div><label style="display:flex;gap:8px;align-items:center;margin:12px 0"><input type="checkbox" id="ton" ${E.title_on ? "checked" : ""}> Mostrar título en el video</label><button class="btn sm ghost" id="tia">${ic("spark", 14)} Otro título con IA</button>
    <span class="lab" style="margin-top:16px">Tamaño <b id="tsv">${Math.round((E.title_scale || 1) * 100)}%</b></span><input type="range" class="rg" id="tsr" min="30" max="150" value="${Math.round((E.title_scale || 1) * 100)}">
    <span class="lab" style="margin-top:12px">Posición vertical (o arrástralo en la vista de la derecha)</span><div class="row" style="flex-wrap:nowrap"><input type="range" class="rg" id="tyr" min="3" max="97" value="${Math.round(titleC() * 100)}" style="flex:1"><button class="btn sm ghost" id="tyauto">Auto</button></div>
    <span class="lab" style="margin-top:12px">Estilo</span><div class="row">${[["lines", "Líneas"], ["card", "Tarjeta"], ["outline", "Contorno"]].map(([v, n]) => `<span class="chip ${(E.title_style || "lines") === v ? "s" : ""}" data-ts="${v}">${n}</span>`).join("")}</div>`;
    if (tab === "text") p.innerHTML = textPanel();
    if (tab === "lay") p.innerHTML = layPanel();
    if (tab === "rhythm") p.innerHTML = rhythmPanel();
    if (tab === "voice") p.innerHTML = voicePanel();
    if (tab === "subs") p.innerHTML = subsPanel();
    if (tab === "fx") p.innerHTML = fxPanel();
    if (tab === "tpl") p.innerHTML = tplPanel();
    if (tab === "pub") p.innerHTML = pubPanel();
    if (tab === "title" && !T3.done[ci]) { T3.done[ci] = 1; setTimeout(() => { const b = document.getElementById("topts"); if (b) b.click() }, 60) }
    bindPanel(); paintOvl(); drawLive()
  }
  function bindPanel() {
    const g = id => document.getElementById(id), on = (id, ev, f) => { const x = g(id); if (x) x[ev] = f };
    on("in0", "onchange", e => { const v = parseT(e.target.value); if (!isNaN(v)) { E.start = Math.max(0, Math.min(v, E.end - 3)); snap(); paint() } });
    on("in1", "onchange", e => { const v = parseT(e.target.value); if (!isNaN(v)) { E.end = Math.min(total, Math.max(v, E.start + 3)); snap(); paint() } });
    on("set0", "onclick", () => { E.start = Math.max(0, Math.min(vid.currentTime, E.end - 3)); snap(); paint() }); on("set1", "onclick", () => { E.end = Math.min(total, Math.max(vid.currentTime, E.start + 3)); snap(); paint() });
    on("ext0", "onclick", () => { E.start = Math.max(0, E.start - 5); snap(); paint() }); on("ext1", "onclick", () => { E.end = Math.min(total, E.end + 5); snap(); paint() });
    on("zr", "oninput", e => { E.zoom = e.target.value / 100; g("zv").textContent = e.target.value + "%"; paintOvl() }); on("zr", "onchange", () => snap()); on("zreset", "onclick", () => { E.zoom = 1; E.cx = E.cy = .5; snap(); paintPanel() });
    $$("[data-o]").forEach(b => b.onclick = () => { ovl = b.dataset.o; paintPanel() });
    on("camauto", "onclick", async () => { try { await api("/api/facecam/" + jid + "/detect", { method: "POST" }); const j2 = await api("/api/job/" + jid); if (j2.facecam && j2.facecam.w) { E.cam = { x: j2.facecam.x, y: j2.facecam.y, w: j2.facecam.w, h: j2.facecam.h }; snap(); paintOvl(); toast("Cámara detectada.") } } catch (e) { toast(e.message, 4000) } });
    $$("[data-m]").forEach(b => b.onclick = () => { E.music = b.dataset.m; snap(); paintPanel() }); on("mr", "oninput", e => { E.mvol = e.target.value / 100; g("mv").textContent = e.target.value + "%" }); on("mr", "onchange", () => snap());
    on("madd", "onclick", () => g("mfile").click()); on("mfile", "onchange", async e => { const fd = new FormData(); [...e.target.files].forEach(f => fd.append("files", f)); try { const d = await api("/api/jukebox", { method: "POST", body: fd }); tracks = d.tracks || tracks; paintPanel(); toast("Canciones agregadas.") } catch (er) { toast(er.message, 4000) } });
    on("ti", "oninput", e => { E.title = e.target.value; drawLive() }); on("ti", "onchange", () => snap()); on("ton", "onchange", e => { E.title_on = e.target.checked; snap() });
    on("tia", "onclick", async () => { try { const d = await api("/api/retitle/" + jid, { json: { ids: [ci] } }); if (d.titles && d.titles[0]) { E.title = d.titles[0].title; snap(); paintPanel() } } catch (e) { toast(e.message, 4000) } });
    $$("[data-l]").forEach(b => b.onclick = () => { E.layout = b.dataset.l; snap(); paintPanel(); drawLive() });
    on("tsr", "oninput", e => { E.title_scale = e.target.value / 100; g("tsv").textContent = e.target.value + "%"; drawLive() }); on("tsr", "onchange", () => snap());
    on("tyr", "oninput", e => { E.title_y = e.target.value / 100; drawLive() }); on("tyr", "onchange", () => snap()); on("tyauto", "onclick", () => { E.title_y = null; snap(); paintPanel() });
    $$("[data-ts]").forEach(b => b.onclick = () => { E.title_style = b.dataset.ts; snap(); paintPanel() });
    on("txadd", "onclick", () => { E.overlays = E.overlays || []; E.overlays.push({ type: "text", text: "Tu texto", color: "ffffff", bg: "outline", stroke: "black", size: .07, x: .5, y: .5, font: "system", shadow: "hard", strokeWidth: 2, t0: 0, t1: -1 }); snap(); paintPanel(); setTimeout(() => { const i = $$("[data-ot]").pop(); if (i) { i.focus(); i.select() } }, 30) });
    $$("[data-ot]").forEach(i => { i.oninput = () => { E.overlays[+i.dataset.ot].text = i.value; drawLive() }; i.onchange = () => snap() });
    $$("[data-oc]").forEach(i => { i.oninput = () => { E.overlays[+i.dataset.oc].color = i.value.replace("#", ""); drawLive() }; i.onchange = () => snap() });
    $$("[data-ob]").forEach(i => i.onchange = () => { E.overlays[+i.dataset.ob].bg = i.value; snap(); drawLive() });
    $$("[data-os]").forEach(i => { i.oninput = () => { E.overlays[+i.dataset.os].size = i.value / 1000; drawLive() }; i.onchange = () => snap() });
    $$("[data-od]").forEach(i => i.onclick = () => { E.overlays.splice(+i.dataset.od, 1); snap(); paintPanel(); drawLive() });
    bindExtra();
  }
  function paint() { paintTrack(); paintPh(); paintPanel() }
  // línea de tiempo
  const seek = t => { vid.currentTime = Math.max(0, Math.min(total, t)) };
  trk.onpointerdown = ev => { if (ev.target.classList.contains("hd")) return; seek(tt(ev.clientX - trk.getBoundingClientRect().left)) };
  [["h0", "start"], ["h1", "end"]].forEach(([id, k]) => { $("#" + id).onpointerdown = ev => { ev.preventDefault(); ev.stopPropagation(); const r = trk.getBoundingClientRect(); const mv = e => { const t = tt(e.clientX - r.left); if (k === "start") E.start = Math.max(0, Math.min(t, E.end - 3)); else E.end = Math.min(total, Math.max(t, E.start + 3)); seek(k === "start" ? E.start : E.end); paintTrack(); if (tab === "cut") paintPanel() }; const up = () => { removeEventListener("pointermove", mv); removeEventListener("pointerup", up); snap() }; addEventListener("pointermove", mv); addEventListener("pointerup", up) } });
  const playBtn = () => $("#eplay").innerHTML = vid.paused ? ic("play", 15) : ic("pause", 15);
  const toggle = () => { if (vid.paused) { if (vid.currentTime < E.start || vid.currentTime >= E.end) seek(E.start); vid.play() } else vid.pause() };
  $("#eplay").onclick = toggle; vid.onplay = vid.onpause = playBtn;
  $("#etoS").onclick = () => seek(E.start); $("#etoE").onclick = () => seek(Math.max(E.start, E.end - .05)); $("#em1").onclick = () => seek(vid.currentTime - 1); $("#ep1").onclick = () => seek(vid.currentTime + 1);
  $("#eloop").onchange = e => { loopOn = e.target.checked }; $("#tzi").onclick = () => zoomTL(.5); $("#tzo").onclick = () => zoomTL(2); $("#tzf").onclick = () => setWin(Math.max(0, E.start - 90), Math.min(total, E.end + 90));
  { let drag = false; const at = ev => { const r = trk.getBoundingClientRect(); seek(tt(ev.clientX - r.left)) }; $("#lanes").addEventListener("pointerdown", ev => { if (ev.target.classList.contains("hd") || ev.target.closest(".ll")) return; drag = true; at(ev); try { ev.target.setPointerCapture(ev.pointerId) } catch (e) {} }); $("#lanes").addEventListener("pointermove", ev => { if (drag) at(ev) }); addEventListener("pointerup", () => { drag = false }) }
  addEventListener("resize", () => { if (alive) { paintTrack(); paintPh(); paintWave() } });
  vid.ontimeupdate = () => { if (!vid.paused && vid.currentTime >= E.end) { if (loopOn) seek(E.start); else { vid.pause(); seek(E.end) } } paintPh() };
  vid.onloadedmetadata = () => { seek(E.start) };
  $$(".rail button").forEach(b => b.onclick = () => { tab = b.dataset.t; paintPanel() });
  $("#eun").onclick = undo; $("#ere").onclick = redo; $("#eback").onclick = () => { if (dirty && !confirm("Hay cambios sin guardar. ¿Salir?")) return; location.hash = "#/clips/" + jid };
  const clipPayload = () => ({ i: ci, start: E.start, end: E.end, title: E.title, layout: E.layout, cx: E.cx, cy: E.cy, zoom: E.zoom, cam: E.cam, title_on: E.title_on,
    lbg: E.lbg, fl: E.fl || undefined, dyn_zoom: E.dyn_zoom, cut_silence: E.cut_silence, overlays: E.overlays, title_y: E.title_y, title_scale: E.title_scale, title_style: E.title_style, title_hl: E.title_hl || undefined,
    captions: E.captions, cap_style: E.cap_style, loop_fade: E.loop_fade, follow_face: E.follow_face, hook_first: E.hook_first, sfx_auto: E.sfx_auto, progress_bar: E.progress_bar });
  const save = async (quiet) => { try { await api("/api/clips/" + jid, { json: { clips: [clipPayload()] } }); dirty = false; if (!quiet) toast("Cambios guardados.") } catch (e) { toast(e.message, 5000) } };
  const exportIt = async () => { try { await save(true); const st = { music: E.music || "", music_volume: E.mvol, enhance_speech: E.vs.enhance_speech, normalize: E.vs.normalize, speed: E.vs.speed, mute_profanity: E.vs.mute_profanity, profanity_sound: E.vs.profanity_sound, tts_voice: E.vs.tts_voice, tts_text: (E.vs.tts_text || "").trim() }; await api("/api/export/" + jid, { json: { clips: [clipPayload()], settings: st, lane: "edit" } }); toast("Exportando este clip. Míralo en la cola."); dirty = false; location.hash = "#/clips/" + jid } catch (e) { toast(e.message, 5000) } };
  $("#esave").onclick = () => save(); $("#eexp").onclick = exportIt; $("#epro").onclick = async () => { await save(true); location.hash = "#/proclip/" + jid + "/" + ci };
  const key = e => {
    const t = e.target.tagName; if (t === "INPUT" || t === "TEXTAREA" || t === "SELECT") { if (!(e.ctrlKey && "szyeSZYE".includes(e.key))) return }
    const k = e.key.toLowerCase();
    if (e.ctrlKey && k === "z") { e.preventDefault(); undo() } else if (e.ctrlKey && k === "y") { e.preventDefault(); redo() } else if (e.ctrlKey && k === "s") { e.preventDefault(); save() } else if (e.ctrlKey && k === "e") { e.preventDefault(); exportIt() }
    else if (k === " ") { e.preventDefault(); toggle() } else if (k === "arrowleft") { e.preventDefault(); seek(vid.currentTime - (e.shiftKey ? 5 : 1)) } else if (k === "arrowright") { e.preventDefault(); seek(vid.currentTime + (e.shiftKey ? 5 : 1)) }
    else if (k === "i") { E.start = Math.max(0, Math.min(vid.currentTime, E.end - 3)); snap(); paint() } else if (k === "o") { E.end = Math.min(total, Math.max(vid.currentTime, E.start + 3)); snap(); paint() }
    else if (k === "?" || (k === "/" && e.shiftKey)) { toast("Atajos: Espacio reproducir · I/O inicio/final · ←/→ ±1 s (Shift ±5 s) · +/- zoom · 1-9 pestañas · Ctrl+Z/Y · Ctrl+S guardar · Ctrl+E exportar · Esc volver", 9000) } else if (/^[1-9]$/.test(k) && !e.ctrlKey && !e.altKey) { const rb = $$(".rail button")[+k - 1]; if (rb) rb.click() }
    else if (k === "escape") { $("#eback").click() } else if (k === "+" || k === "=") { E.zoom = Math.min(3, E.zoom + .1); snap(); paintPanel() } else if (k === "-") { E.zoom = Math.max(1, E.zoom - .1); snap(); paintPanel() }
  };
  addEventListener("keydown", key); S.cleanup = () => { alive = false; removeEventListener("keydown", key); try { vid.pause() } catch (e) {} };
  api("/api/jukebox").then(d => { tracks = d.tracks || []; if (tab === "music") paintPanel() }).catch(() => {});
  paint(); setTimeout(paintWave, 80);
}

/* ------------------------------------------------------------------ CALENDARIO */

/* ------------------------------------------------------------------ REDES SOCIALES */
const PBRAND = { youtube: ["YT", "#FF0000"], tiktok: ["TT", "#111"], facebook: ["f", "#1877F2"], instagram: ["IG", "#E4405F"] };
const pbadge = (pl, size = 34) => `<span style="width:${size}px;height:${size}px;border-radius:${Math.round(size / 4)}px;background:${(PBRAND[pl.id || pl] || ["", "#444"])[1]};color:#fff;font-weight:800;font-size:${Math.round(size * .38)}px;display:inline-flex;align-items:center;justify-content:center;flex:none;overflow:hidden">${pl.brand ? `<img src="/static/brands/${pl.id}.svg" style="width:70%;height:70%" alt="">` : (PBRAND[pl.id || pl] || ["?"])[0]}</span>`;
const STL = { needs_approval: "Falta aprobar", scheduled: "Programado", running: "Publicando…", done: "Publicado", failed: "Falló", canceled: "Cancelado" };
async function vRedes(el) {
  let R = await api("/api/social/state"), tab = LS.get("redes_tab", "cuentas"), cfgOpen = null, poll = null;
  const fmtW = t => t ? new Date(t * 1000).toLocaleString("es", { dateStyle: "medium", timeStyle: "short" }) : "Lo antes posible";
  const draw = async () => {
    const tabs = [["cuentas", "Cuentas"], ["manual", "Subida manual"], ["cola", "Cola"], ["auto", "Automática"], ["stats", "Estadísticas"]];
    let body = "";
    if (tab === "cuentas") body = `<div class="card cp">${R.platforms.map(pl => { const accs = R.accounts.filter(a => a.platform === pl.id), ck = pl.id === "youtube" || pl.id === "tiktok" ? pl.id : "meta";
      return `<div class="prow"><div class="prow-h">${pbadge(pl, 30)}<b class="pn">${esc(pl.name)}</b><span class="dot ${accs.length ? "ok" : pl.configured ? "mid" : ""}" title="${accs.length ? "Conectada" : pl.configured ? "App lista, falta conectar" : "Falta configurar"}"></span><span class="pst">${accs.length ? accs.length + (accs.length > 1 ? " cuentas" : " cuenta") : pl.configured ? "Lista para conectar" : "Sin configurar"}</span><span style="flex:1"></span>
        <button class="btn sm ghost" data-guide="${pl.id}" title="Guía paso a paso">${ic("book", 14)} Guía</button><button class="btn sm ghost" data-cfg="${pl.id}" title="ID y secreto de la app">${ic("gear", 14)} App</button><button class="btn sm" data-conn="${pl.id}" ${pl.configured ? "" : "disabled"} title="${pl.configured ? "Conectar una cuenta" : "Primero configura la app"}">${ic("plus", 14)} Conectar</button></div>
        ${accs.length ? `<div class="chips">${accs.map(a => `<span class="achip" title="${esc(a.handle || "")}${a.ok ? "" : " · " + esc(a.error)}">${a.avatar ? `<img src="${esc(a.avatar)}" alt="">` : ""}${esc(a.name)}${a.ok ? "" : " ⚠"}<button data-unlink="${esc(a.id)}" title="Desconectar">×</button></span>`).join("")}</div>` : ""}
        ${cfgOpen === pl.id ? `<div class="cfgbox"><div class="hint">Dirección de retorno (regístrala tal cual en tu app):</div><div class="inp"><input readonly value="${esc(pl.redirect)}" onclick="this.select()"></div><div class="row" style="flex-wrap:nowrap;gap:8px;margin-top:8px"><div class="inp" style="flex:1"><input id="cf_id" placeholder="${pl.id === "tiktok" ? "Client key" : pl.id === "youtube" ? "ID de cliente" : "ID de la app de Meta"}"></div><div class="inp" style="flex:1"><input id="cf_sec" type="password" placeholder="Secreto (cifrado en tu PC)"></div><button class="btn sm" data-cfgsave="${ck}">Guardar</button></div></div>` : ""}</div>` }).join("")}</div>
      <div class="hint" style="margin-top:10px">Tokens y claves se guardan cifrados (${esc(R.crypto)}) solo en este dispositivo. ¿Una red no te deja crear la app (por ejemplo Meta pide verificar tu celular)? Abre su <b>Guía</b>, o usa la pestaña <b>Subida manual</b>: no necesita app ni conexión.</div>`;
    if (tab === "manual") body = `<div class="card"><b>Subida manual asistida</b><div class="hint" style="margin:6px 0 12px">Sin conectar nada: elige un clip exportado, copia su texto, descarga el archivo y abre la página oficial de cada red para subirlo.</div>
      <div class="row" style="gap:8px;align-items:center"><select class="inp" id="mn_clip" style="flex:1;min-width:240px"><option value="">Cargando clips exportados…</option></select></div><div id="mn_out" style="margin-top:12px"></div></div>`;

    if (tab === "cola") body = R.queue.length ? R.queue.slice().reverse().map(it => `<div class="card" style="margin-bottom:10px;padding:14px"><div class="row" style="flex-wrap:nowrap;gap:10px;align-items:center">${pbadge(it.platform, 28)}<b style="flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(it.title || "Clip")} <span style="color:var(--tx3);font-weight:400">→ ${esc(it.account_name)}</span></b><span class="chip ${it.state === "done" ? "s" : ""}">${STL[it.state] || it.state}${it.state === "running" ? " " + it.progress + "%" : ""}</span></div>
      <div style="color:var(--tx3);font-size:12px;margin:6px 0">${it.state === "done" ? "Publicado " + fmtW(it.finished) : "Salida: " + fmtW(it.when)} · privacidad: ${esc({ public: "pública", private: "privada", unlisted: "no listada", friends: "amigos" }[it.privacy] || it.privacy)}${it.error ? ` · <span style="color:#f87171">${esc(it.error)}</span>` : ""}${it.result && it.result.url ? ` · <a href="${esc(it.result.url)}" target="_blank" rel="noopener" style="color:var(--ac)">Abrir</a>` : ""}${it.result && it.result.note ? " · " + esc(it.result.note) : ""}</div>
      <div class="row">${it.state === "needs_approval" ? `<button class="btn sm" data-qa="approve" data-id="${it.id}">Aprobar</button>` : ""}${["needs_approval", "scheduled"].includes(it.state) ? `<button class="btn sm ghost" data-qa="now" data-id="${it.id}">Publicar ahora</button><button class="btn sm ghost" data-qe="${it.id}">Editar</button>` : ""}${["needs_approval", "scheduled", "failed"].includes(it.state) ? `<button class="btn sm ghost" data-qa="cancel" data-id="${it.id}">Cancelar</button>` : ""}${["failed", "canceled"].includes(it.state) ? `<button class="btn sm ghost" data-qa="retry" data-id="${it.id}">Reintentar</button>` : ""}</div></div>`).join("") : `<div class="card" style="color:var(--tx3)">Aún no hay publicaciones. Exporta un clip y, en el editor → <b>Publicar</b>, elige «Publicar o programar».</div>`;
    if (tab === "auto") body = `<div class="card"><b>Preparar publicaciones solas</b><div style="color:var(--tx3);font-size:13px;line-height:1.5;margin:6px 0 12px">Cuando un clip termina de exportarse, SmClips escribe su título, descripción y hashtags para cada red y lo deja en la cola <b>por aprobar</b>. No se publica nada sin tu aprobación.</div>
      <label style="display:flex;gap:8px;align-items:center;margin-bottom:10px"><input type="checkbox" id="au_on" ${R.auto.on ? "checked" : ""}> Activar</label>
      <span class="lab">Cuentas</span>${R.accounts.length ? R.accounts.map(a => `<label style="display:flex;gap:8px;align-items:center;margin:6px 0"><input type="checkbox" data-aua="${esc(a.id)}" ${R.auto.accounts.includes(a.id) ? "checked" : ""}> ${esc(a.name)} <span style="color:var(--tx3)">(${esc(a.platform)})</span></label>`).join("") : '<div style="color:var(--tx3)">Conecta una cuenta primero.</div>'}
      <span class="lab" style="margin-top:12px">Salir a las… horas después de exportar</span><div class="inp" style="max-width:120px"><input id="au_h" type="number" min="0" max="72" step="0.5" value="${R.auto.delay_h}"></div>
      <span class="lab" style="margin-top:12px">Privacidad</span><select class="inp" id="au_p" style="max-width:220px">${[["private", "Privada"], ["unlisted", "No listada"], ["public", "Pública"]].map(([v, n]) => `<option value="${v}" ${R.auto.privacy === v ? "selected" : ""}>${n}</option>`).join("")}</select><div style="margin-top:14px"><button class="btn sm" id="au_save">Guardar</button></div></div>`;
    if (tab === "stats") body = `<div class="card"><div class="row"><button class="btn sm" id="st_go">${ic("chart", 14)} Consultar números ahora</button></div><div id="st_out" style="margin-top:12px;color:var(--tx3)">Se consultan a cada red al momento; no se inventa nada.</div></div>`;
    el.innerHTML = `<h1>Redes sociales</h1><div class="sub">Conecta tus cuentas y publica o programa tus clips con las APIs oficiales.</div><div class="row" style="margin:14px 0">${tabs.map(([k, n]) => `<span class="chip ${tab === k ? "s" : ""}" data-rt="${k}">${n}${k === "cola" && R.queue.filter(x => ["needs_approval", "scheduled"].includes(x.state)).length ? " (" + R.queue.filter(x => ["needs_approval", "scheduled"].includes(x.state)).length + ")" : ""}</span>`).join("")}</div>${body}`;
    $$("[data-rt]").forEach(b => b.onclick = () => { tab = b.dataset.rt; LS.set("redes_tab", tab); draw() });
    $$("[data-guide]").forEach(b => b.onclick = () => openGuide(b.dataset.guide));
    if ($("#mn_clip")) manualInit();
    $$("[data-cfg]").forEach(b => b.onclick = () => { cfgOpen = cfgOpen === b.dataset.cfg ? null : b.dataset.cfg; draw() });
    $$("[data-cfgsave]").forEach(b => b.onclick = async () => { const id = $("#cf_id").value.trim(); if (!id) { toast("Pega el ID de la app.", 3000); return } try { await api("/api/social/config", { json: { platform: b.dataset.cfgsave, client_id: id, client_secret: $("#cf_sec").value } }); cfgOpen = null; R = await api("/api/social/state"); toast("Guardado (cifrado)."); draw() } catch (e) { toast(e.message, 5000) } });
    $$("[data-conn]").forEach(b => b.onclick = async () => { try { const r = await api("/api/social/connect/" + b.dataset.conn); window.open(r.url, "_blank", "noopener"); toast("Se abrió la página oficial para dar permiso. Cuando termines vuelve aquí.", 7000); const n0 = R.accounts.length; clearInterval(poll); let k = 0; poll = setInterval(async () => { if (++k > 60 || !document.body.contains(el)) { clearInterval(poll); return } try { const r2 = await api("/api/social/state"); if (r2.accounts.length !== n0) { clearInterval(poll); R = r2; toast("Cuenta conectada."); draw() } } catch (e) {} }, 3000) } catch (e) { toast(e.message, 6000) } });
    $$("[data-unlink]").forEach(b => b.onclick = async () => { if (!confirm("¿Desconectar esta cuenta? Se cancelan sus publicaciones pendientes.")) return; await api("/api/social/account/" + b.dataset.unlink, { method: "DELETE" }); R = await api("/api/social/state"); draw() });
    $$("[data-qa]").forEach(b => b.onclick = async () => { try { await api(`/api/social/item/${b.dataset.id}/${b.dataset.qa}`, { json: {} }); R = await api("/api/social/state"); draw() } catch (e) { toast(e.message, 5000) } });
    $$("[data-qe]").forEach(b => b.onclick = () => { const it = R.queue.find(x => x.id === b.dataset.qe); const t = prompt("Título", it.title); if (t == null) return; const d = prompt("Descripción", it.desc); if (d == null) return; const tg = prompt("Hashtags separados por coma", (it.tags || []).join(", ")); if (tg == null) return;
      api(`/api/social/item/${it.id}/edit`, { json: { title: t, desc: d, tags: tg.split(",").map(x => x.trim()).filter(Boolean) } }).then(async () => { R = await api("/api/social/state"); draw() }).catch(e => toast(e.message, 5000)) });
    if ($("#au_save")) $("#au_save").onclick = async () => { try { await api("/api/social/auto", { json: { on: $("#au_on").checked, accounts: $$("[data-aua]").filter(x => x.checked).map(x => x.dataset.aua), delay_h: +$("#au_h").value, privacy: $("#au_p").value } }); R = await api("/api/social/state"); toast("Guardado."); draw() } catch (e) { toast(e.message, 5000) } };
    if ($("#st_go")) $("#st_go").onclick = async () => { $("#st_out").textContent = "Consultando…"; try { const r = await api("/api/social/stats"); $("#st_out").innerHTML = (r.rows.length ? `<table style="width:100%;border-collapse:collapse;color:var(--tx)"><tr style="color:var(--tx3);text-align:left"><th>Red</th><th>Título</th><th>Vistas</th><th>Likes</th><th>Comentarios</th></tr>${r.rows.map(x => `<tr><td>${esc(x.platform)}</td><td>${esc(x.title)}</td><td>${x.views ?? "—"}</td><td>${x.likes ?? "—"}</td><td>${x.comments ?? "—"}</td></tr>`).join("")}</table>` : "Aún no has publicado nada.") + `<div style="margin-top:12px">${r.best ? `Con tus ${r.best.n} publicaciones medidas, la hora con más vistas promedio es las <b>${r.best.hour}:00</b> (${r.best.avg_views} vistas).` : "Todavía no hay datos suficientes para recomendar un horario (hacen falta al menos 8 publicaciones con vistas)."}</div><div style="margin-top:8px;font-size:12px">${esc(r.note)}</div>` } catch (e) { $("#st_out").textContent = e.message } };
  };
  async function manualInit() { const sel = $("#mn_clip"); let rows = []; try { const jobs = await jobsList(); for (const j of jobs.slice(0, 12)) { let jj; try { jj = await api("/api/job/" + j.id) } catch (e) { continue } (jj.exports || []).filter(e => e.status === "done" && e.file).forEach(e => rows.push({ jid: j.id, n: e.n, i: e.i, title: e.title || "Clip" })) } } catch (e) {}
    sel.innerHTML = rows.length ? '<option value="">Elige un clip exportado…</option>' + rows.map((r, k) => `<option value="${k}">${esc(r.title)} (export ${r.n})</option>`).join("") : '<option value="">Aún no hay clips exportados</option>';
    sel.onchange = async () => { const r = rows[+sel.value], out = $("#mn_out"); if (!r) { out.innerHTML = ""; return } out.textContent = "Preparando…";
      try { const [post, mr] = await Promise.all([api(`/api/pc/post/${r.jid}/${r.i}`, { json: {} }), api(`/api/pc/multired/${r.jid}/${r.n}`, { json: { nets: ["tiktok", "reels", "shorts"] } })]);
        const nets = Object.entries(post.nets); out.innerHTML = nets.map(([k, n]) => { const f = mr.files.find(x => x.net === k), pg = NETPAGES[k];
          return `<div class="prow"><div class="prow-h">${pbadge(k === "reels" ? "instagram" : k === "shorts" ? "youtube" : k, 26)}<b class="pn">${esc(n.name)}</b><span style="flex:1"></span>${f && f.file ? `<a class="btn sm ghost" href="${f.url}" download>${ic("dl", 13)} Archivo</a>` : ""}<button class="btn sm ghost" data-mcopy="${k}">Copiar texto</button><button class="btn sm" data-mopen="${k}">Abrir ${esc(pg[1])}</button></div><textarea class="inp" id="mt_${k}" rows="3" style="width:100%;margin-top:6px">${esc(n.text)}</textarea>${f && f.trimmed ? `<div class="hint">${esc(f.note)}</div>` : ""}</div>` }).join("");
        $$("[data-mcopy]").forEach(b => b.onclick = async () => { const t = $("#mt_" + b.dataset.mcopy); try { await navigator.clipboard.writeText(t.value) } catch (e) { t.select(); document.execCommand("copy") } toast("Texto copiado.") });
        $$("[data-mopen]").forEach(b => b.onclick = () => window.open(NETPAGES[b.dataset.mopen][0], "_blank", "noopener")) } catch (e) { out.textContent = e.message } } }
  draw(); S.timer = setInterval(async () => { if (!document.body.contains(el) || (tab !== "cola" && tab !== "cuentas")) return; if (cfgOpen) return; try { const r = await api("/api/social/state"); if (JSON.stringify(r.queue) !== JSON.stringify(R.queue) || r.accounts.length !== R.accounts.length) { R = r; draw() } } catch (e) {} }, 4000);
}
const GUIDES = {
  youtube: { t: "YouTube", steps: ["Entra a console.cloud.google.com con tu cuenta de Google y crea un proyecto (nombre libre).", "Menú «APIs y servicios» → «Biblioteca» → busca «YouTube Data API v3» → Habilitar.", "«Pantalla de consentimiento OAuth»: tipo Externo, pon tu correo y, en «Usuarios de prueba», añade tu correo de YouTube.", "«Credenciales» → Crear credenciales → ID de cliente de OAuth → tipo «Aplicación web» y pega como URI de redireccionamiento la dirección que muestra SmClips (botón App).", "Copia el ID de cliente y el secreto en SmClips (botón App) y pulsa Conectar.", "Mientras la app esté en «Prueba», YouTube sube los vídeos como privados; para públicos hay que pedir la verificación de Google."], tip: "Es la red más fácil de activar: empieza por esta." },
  tiktok: { t: "TikTok", steps: ["Entra a developers.tiktok.com con tu cuenta de TikTok y crea una app.", "Añade el producto «Content Posting API» y el permiso «Direct Post» (y Login Kit con los permisos user.info.basic, video.publish, video.upload).", "En Login Kit registra como Redirect URI la dirección que muestra SmClips (botón App).", "Copia el Client key y el Client secret en SmClips y pulsa Conectar.", "Sin auditoría de TikTok, las publicaciones salen solo como privadas. Para públicas hay que enviar la app a revisión."], tip: "La revisión de TikTok puede tardar días." },
  facebook: { t: "Facebook (Páginas)", steps: ["Entra a developers.facebook.com con tu cuenta de Facebook y crea una app tipo «Empresa».", "Añade «Inicio de sesión con Facebook» y en sus ajustes registra como URI de redireccionamiento válido la dirección que muestra SmClips.", "Copia el ID y la clave secreta de la app (Configuración → Básica) en SmClips y pulsa Conectar.", "Debes ser administrador de la Página donde publicarás.", "En modo desarrollo solo publican las cuentas con rol en la app; para el público, Meta pide revisión de los permisos."], tip: "Instagram usa la misma app de Meta.", meta: true },
  instagram: { t: "Instagram (Reels)", steps: ["Tu Instagram debe ser cuenta profesional (Empresa o Creador) y estar vinculada a una Página de Facebook.", "Usa la misma app de Meta que creaste para Facebook (ID y secreto).", "Pulsa Conectar en Instagram y acepta los permisos de contenido.", "Meta pide revisión del permiso instagram_content_publish para uso público; en desarrollo solo funciona con tus propias cuentas."], tip: "Primero haz funcionar Facebook; Instagram comparte la app.", meta: true }
};
const METAHELP = ["Si Meta te dice que hay un error con tu número de celular, estas son las causas más comunes (no las puedo comprobar desde SmClips; dependen de tu cuenta de Meta):", "El número ya está confirmado en otra cuenta de Facebook, o es un número virtual / de internet, que Meta suele rechazar.", "Escríbelo con el código de país (por ejemplo +57…) y pide el código por SMS o por llamada.", "Confírmalo antes en Facebook → Configuración → Centro de cuentas → Información personal → Datos de contacto, y activa la verificación en dos pasos.", "Prueba desde el celular con la app de Facebook y la misma red que usas siempre. Demasiados intentos bloquean la verificación unas 24 horas.", "Si tu cuenta es nueva, usa una más antigua o espera unos días.", "Mientras tanto no estás bloqueado: usa la pestaña «Subida manual» o Meta Business Suite (business.facebook.com) para programar Reels de Facebook e Instagram sin crear ninguna app."];
const NETPAGES = { youtube: ["https://studio.youtube.com", "YouTube Studio"], tiktok: ["https://www.tiktok.com/upload", "TikTok"], reels: ["https://business.facebook.com/latest/composer", "Meta Business Suite (Facebook e Instagram)"], shorts: ["https://studio.youtube.com", "YouTube Studio"] };
function openGuide(id) { const g = GUIDES[id]; const bd = document.createElement("div"); bd.className = "mbd";
  bd.innerHTML = `<div class="card mdl"><div class="row" style="flex-wrap:nowrap;align-items:center"><b style="font-size:17px;flex:1">Guía: ${esc(g.t)}</b><button class="btn ghost sm" id="gx">Cerrar</button></div><ol class="gl">${g.steps.map(x => `<li>${esc(x)}</li>`).join("")}</ol><div class="hint">${esc(g.tip)}</div>
    ${g.meta ? `<div class="warnbox"><b>¿Meta rechaza tu celular?</b><ul>${METAHELP.map((x, k) => k ? `<li>${esc(x)}</li>` : `<div style="margin-bottom:6px">${esc(x)}</div>`).join("")}</ul></div>` : ""}</div>`;
  document.body.appendChild(bd); bd.onclick = e => { if (e.target === bd || e.target.id === "gx") bd.remove() } }
async function openPublish(jid, ci, ex, defaults) {
  const R = await api("/api/social/state"); if (!R.accounts.length) { toast("Primero conecta una cuenta en Redes sociales.", 5000); location.hash = "#/redes"; return }
  const bd = document.createElement("div"); bd.style.cssText = "position:fixed;inset:0;background:#0009;z-index:90;display:flex;align-items:center;justify-content:center;padding:20px";
  const now = new Date(Date.now() + 3600e3); now.setMinutes(0, 0, 0); const dt = new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
  bd.innerHTML = `<div class="card" style="width:min(560px,100%);max-height:90vh;overflow:auto"><b style="font-size:17px">Publicar o programar</b>
    <span class="lab" style="margin-top:12px">Cuentas</span>${R.accounts.map(a => `<label style="display:flex;gap:8px;align-items:center;margin:6px 0"><input type="checkbox" data-pa="${esc(a.id)}" data-pl="${esc(a.platform)}" ${a.ok ? "checked" : "disabled"}> ${pbadge(R.platforms.find(p => p.id === a.platform) || a.platform, 22)} ${esc(a.name)}</label>`).join("")}
    <span class="lab" style="margin-top:10px">Título</span><div class="inp"><input id="pp_t" value="${esc(defaults.title || "")}"></div>
    <span class="lab" style="margin-top:10px">Descripción</span><textarea class="inp" id="pp_d" rows="4" style="width:100%">${esc(defaults.desc || "")}</textarea>
    <span class="lab" style="margin-top:10px">Hashtags (separados por coma)</span><div class="inp"><input id="pp_h" value="${esc((defaults.tags || []).join(", "))}"></div>
    <div class="row" style="margin-top:10px"><div style="flex:1"><span class="lab">Privacidad</span><select class="inp" id="pp_p"><option value="private">Privada</option><option value="unlisted">No listada</option><option value="public">Pública</option></select></div>
    <div style="flex:1"><span class="lab">Cuándo</span><select class="inp" id="pp_w"><option value="now">Ahora</option><option value="later">Programar…</option></select></div></div>
    <input type="datetime-local" class="inp" id="pp_dt" value="${dt}" style="margin-top:8px;display:none">
    <div style="color:var(--tx3);font-size:12px;margin-top:10px">TikTok/Instagram/Facebook pueden forzar «privada» mientras tu app no esté aprobada.</div>
    <div class="row" style="margin-top:14px;justify-content:flex-end"><button class="btn ghost sm" id="pp_x">Cancelar</button><button class="btn sm" id="pp_ok">Añadir a la cola</button></div></div>`;
  document.body.appendChild(bd); const q = s => bd.querySelector(s);
  q("#pp_w").onchange = e => q("#pp_dt").style.display = e.target.value === "later" ? "" : "none"; q("#pp_x").onclick = () => bd.remove();
  q("#pp_ok").onclick = async () => { const ids = [...bd.querySelectorAll("[data-pa]")].filter(x => x.checked).map(x => x.dataset.pa); if (!ids.length) { toast("Elige al menos una cuenta.", 3000); return }
    const when = q("#pp_w").value === "later" ? new Date(q("#pp_dt").value).getTime() / 1000 : null; if (q("#pp_w").value === "later" && !(when > Date.now() / 1000)) { toast("Elige una hora futura.", 3500); return }
    const tags = q("#pp_h").value.split(",").map(x => x.trim().replace(/^#/, "")).filter(Boolean);
    try { const r = await api("/api/social/enqueue", { json: { jid, n: ex.n, when, targets: ids.map(id => ({ account_id: id, title: q("#pp_t").value, desc: q("#pp_d").value, tags, privacy: q("#pp_p").value })) } });
      bd.remove(); toast(r.queued ? `En la cola: ${r.queued}.` + (r.skipped.length ? " " + r.skipped.map(x => x.why).join(" ") : "") : (r.skipped[0] ? r.skipped[0].why : "No se añadió nada."), 7000); if (r.queued) location.hash = "#/redes" } catch (e) { toast(e.message, 6000) } };
}
async function calQueue() { const el = $("#calq") || (() => { const d = document.createElement("div"); d.id = "calq"; d.style.marginTop = "18px"; document.querySelector(".view").appendChild(d); return d })();
  try { const r = await api("/api/social/state"); const q = r.queue.filter(x => x.when && (x.state === "scheduled" || x.state === "needs_approval"));
    el.innerHTML = q.length ? `<h3 style="margin:0 0 8px">Publicaciones programadas</h3>` + q.map(x => `<div class="mtrack" style="display:flex;gap:10px;align-items:center"><span class="chip">${esc(x.platform)}</span><b style="flex:1">${esc(x.title || "Clip")}</b><span style="color:var(--tx3)">${new Date(x.when * 1000).toLocaleString("es", { dateStyle: "medium", timeStyle: "short" })}${x.state === "needs_approval" ? " · falta aprobar" : ""}</span></div>`).join("") : "" } catch (e) {} }
async function vCal(el) {
  const jobs = await jobsList(); const now = new Date(); let y = now.getFullYear(), m = now.getMonth();
  const draw = () => {
    const first = new Date(y, m, 1), days = new Date(y, m + 1, 0).getDate(), off = (first.getDay() + 6) % 7, by = {};
    jobs.forEach(j => { const d = new Date(j.created * 1000); if (d.getFullYear() === y && d.getMonth() === m) (by[d.getDate()] = by[d.getDate()] || []).push(j) });
    el.innerHTML = `<div style="display:flex;align-items:center;gap:12px;margin-bottom:14px"><h1 style="flex:1">Calendario</h1><button class="btn ghost sm" id="cp">${ic("back", 14)}</button><b style="min-width:150px;text-align:center">${first.toLocaleString("es", { month: "long", year: "numeric" })}</b><button class="btn ghost sm" id="cn" style="transform:scaleX(-1)">${ic("back", 14)}</button></div>
    <div class="grid2" style="grid-template-columns:repeat(7,1fr)">${["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"].map(d => `<div style="color:var(--tx3);text-align:center;font-size:12px">${d}</div>`).join("")}${Array(off).fill("<div></div>").join("")}${Array.from({ length: days }, (_, k) => { const d = k + 1, js = by[d] || []; return `<div class="card" style="min-height:90px;padding:8px;${d === now.getDate() && m === now.getMonth() && y === now.getFullYear() ? "border-color:var(--ac)" : ""}"><div style="color:var(--tx3);font-size:12px">${d}</div>${js.map(j => `<div class="pill" style="margin-top:4px;cursor:pointer;max-width:100%;overflow:hidden;white-space:nowrap" onclick="location.hash='#/${j.status === "ready" ? "clips" : "progreso"}/${j.id}'">${j.clips || 0} clips · ${esc(j.label || "Stream")}</div>`).join("")}</div>` }).join("")}</div>`;
    calQueue();
    $("#cp").onclick = () => { if (--m < 0) { m = 11; y-- } draw() }; $("#cn").onclick = () => { if (++m > 11) { m = 0; y++ } draw() };
  }; draw();
}

/* ------------------------------------------------------------------ pantallas de la interfaz clásica (Analíticas, Agente IA, Live) */
function vLegacy(v, src) { v.className = "view flush"; v.innerHTML = `<iframe class="leg" src="${src || "/legacy"}"></iframe>` }

/* ------------------------------------------------------------------ MI CUENTA */
async function vCuenta(el) {
  await refreshLic(); const l = S.lic, p = S.info.prefs || {}; const gpu = await api("/api/pc/gpu").catch(() => ({ name: "CPU", on: true })); const bak = await api("/api/pc/backup/list").catch(() => []);
  const exp = l.expires ? new Date(l.expires * 1000).toLocaleDateString("es") : "Sin vencimiento";
  el.innerHTML = `<h1>Mi cuenta</h1><div class="sub">Tu licencia, apariencia y rendimiento.</div><div class="grid2" style="grid-template-columns:1fr 1fr;align-items:start">
  <div class="card"><b style="display:flex;gap:8px;align-items:center;margin-bottom:12px">${ic("key", 17)} Licencia</b><div style="line-height:2"><span style="color:var(--tx3)">Streamer:</span> <b>${esc(l.name || "—")}</b><br><span style="color:var(--tx3)">Plan:</span> <b>${esc(l.plan || "—")}</b><br><span style="color:var(--tx3)">Vence:</span> <b>${exp}</b><br><span style="color:var(--tx3)">Estado:</span> <b style="color:var(--ok)">${esc(l.status || "activa")}</b><br><span style="color:var(--tx3)">Versión:</span> <b>${esc(l.version || S.info.version)}</b> · <span style="color:var(--tx3)">Equipo:</span> <code>${esc(l.machine || "")}</code></div>
  <div class="row" style="margin-top:12px"><button class="btn sm ghost" id="crefresh">Comprobar ahora</button>${l.update && l.update.newer && l.update.available ? `<button class="btn sm" id="cupd">${ic("dl", 14)} Actualizar a ${esc(l.update.version)}</button>` : `<span class="sub" style="margin:0">Estás en la última versión.</span>`}</div></div>
  <div class="card"><b style="display:flex;gap:8px;align-items:center;margin-bottom:12px">${ic("cpu", 17)} Rendimiento</b><div style="line-height:1.9"><span style="color:var(--tx3)">Exportar con:</span> <b>${esc(gpu.name)}</b></div><label style="display:flex;gap:8px;align-items:center;margin-top:10px"><input type="checkbox" id="cgpu" ${gpu.on ? "checked" : ""}> Usar la tarjeta de video para exportar más rápido</label><div class="sub" style="margin:8px 0 0">Si la GPU falla, SmClips vuelve solo al procesador.</div></div>
  <div class="card"><b style="display:flex;gap:8px;align-items:center;margin-bottom:12px">${ic("sun", 17)} Apariencia</b><div class="row"><span class="chip" data-th="dark">${ic("moon", 15)} Oscuro</span><span class="chip" data-th="light">${ic("sun", 15)} Claro</span></div><div class="row" style="margin-top:10px"><span class="chip ${LS.get("fx", "1") !== "0" ? "s" : ""}" id="fxtog" title="Luz que sigue al mouse, animaciones de pantalla y botones magnéticos">✨ Efectos de interfaz: ${LS.get("fx", "1") !== "0" ? "Sí" : "No"}</span></div><span class="lab" style="margin-top:14px">Cuadrícula de clips</span><div class="row"><span class="chip" data-gr="3">3 × 3</span><span class="chip" data-gr="4">4 × 4</span></div></div>
  <div class="card"><b style="display:flex;gap:8px;align-items:center;margin-bottom:12px">${ic("save", 17)} Copias de seguridad</b><div class="sub" style="margin:0 0 10px">Se guardan solas cada 10 minutos (tus trabajos, clips y ajustes).</div><button class="btn sm ghost" id="cbak">Hacer una copia ahora</button><div style="margin-top:10px;font-size:13px">${bak.slice(0, 4).map(b => `<div style="display:flex;justify-content:space-between;gap:8px;padding:5px 0;border-bottom:1px solid var(--line)"><span>${esc(b.name)} · ${b.mb} MB</span><button class="btn sm ghost" data-rb="${esc(b.name)}" style="padding:3px 9px">Restaurar</button></div>`).join("") || "Aún no hay copias."}</div></div>
  <div class="card" id="caikeys" style="grid-column:1/-1"><b style="display:flex;gap:8px;align-items:center;margin-bottom:8px">${ic("key", 17)} Claves de IA</b><div class="sub">Cargando…</div></div>
  <div class="card" style="grid-column:1/-1"><b style="display:flex;gap:8px;align-items:center;margin-bottom:8px">${ic("gear", 17)} Ajustes avanzados</b><div class="sub" style="margin:0 0 10px">Censura de groserías en varios idiomas, claves de IA y diagnóstico.</div><button class="btn sm ghost" onclick="location.hash='#/ajustes'">Abrir ajustes</button></div></div>`;
  aiKeysCard($("#caikeys"));
  const th = document.documentElement.getAttribute("data-theme"); const mk = () => { $$("[data-th]").forEach(c => c.classList.toggle("s", c.dataset.th === document.documentElement.getAttribute("data-theme"))); $$("[data-gr]").forEach(c => c.classList.toggle("s", +c.dataset.gr === (p.grid || 3))) }; mk();
  if ($("#fxtog")) $("#fxtog").onclick = () => { const on = LS.get("fx", "1") === "0"; LS.set("fx", on ? "1" : "0"); document.documentElement.classList.toggle("fx-off", !on); $("#fxtog").classList.toggle("s", on); $("#fxtog").textContent = "✨ Efectos de interfaz: " + (on ? "Sí" : "No") };
  $$("[data-th]").forEach(c => c.onclick = () => { LS.set("theme_set", true); setTheme(c.dataset.th); api("/api/pc/prefs", { json: { theme: c.dataset.th } }); paintShell(); mk() });
  $$("[data-gr]").forEach(c => c.onclick = () => { p.grid = +c.dataset.gr; api("/api/pc/prefs", { json: { grid: p.grid } }); mk() });
  $("#cgpu").onchange = e => api("/api/pc/prefs", { json: { gpu: e.target.checked } }).then(() => toast(e.target.checked ? "GPU activada." : "GPU desactivada."));
  $("#crefresh").onclick = async () => { await api("/api/lic/refresh", { method: "POST" }).catch(() => {}); route() }; const cu = $("#cupd"); if (cu) cu.onclick = doUpdate;
  $("#cbak").onclick = async () => { try { const r = await api("/api/pc/backup/now", { method: "POST" }); toast("Copia lista: " + r.name); route() } catch (e) { toast(e.message, 4000) } };
  $$("[data-rb]").forEach(b => b.onclick = async () => { if (!confirm("Se restauran tus datos de esa copia. ¿Seguro?")) return; try { const r = await api("/api/pc/backup/restore", { json: { name: b.dataset.rb } }); toast(`Restaurado (${r.restored} archivos). Reinicia SmClips.`, 6000) } catch (e) { toast(e.message, 4000) } });
}


/* ------------------------------------------------------------------ claves de IA (v4.24) */
const AIUSE = { gemini: "Títulos, elegir los mejores clips y ver el video · gratis", groq: "Voz a texto: transcribe el directo (necesaria para buscar por palabra) · gratis", openrouter: "Una sola clave para muchos modelos de texto e imágenes" };
async function aiKeysCard(el) {
  if (!el) return; let cfg; try { cfg = await api("/api/config") } catch (e) { el.innerHTML = `<b>Claves de IA</b><div class="sub" style="color:var(--rd)">No pude leer la configuración: ${esc(e.message)}</div>`; return }
  const P = cfg.providers || [];
  el.innerHTML = `<b style="display:flex;gap:8px;align-items:center;margin-bottom:6px">${ic("key", 17)} Claves de IA</b>
  <div class="sub" style="margin:0 0 12px">Sin estas claves los títulos salen genéricos y no se puede buscar por palabra. Pega la clave, toca <b>Guardar</b> y luego <b>Probar</b>. Se guardan solo en este equipo.</div>
  ${P.map(p => `<div class="row" style="align-items:center;gap:10px;margin:8px 0;flex-wrap:wrap"><div style="flex:1 1 230px"><b>${esc(p.name)}</b> ${p.has ? `<span class="chip s" style="font-size:11px">✓ ${esc(p.mask)}</span>` : `<span style="color:var(--tx3);font-size:12px">sin clave</span>`}<div class="sub" style="margin:2px 0 0;font-size:12px">${esc(AIUSE[p.id] || "")}</div></div>
    <input type="password" data-k="${esc(p.id)}" placeholder="${p.has ? "Pegar otra para cambiarla" : "Pega tu clave aquí"}" style="flex:1 1 220px" autocomplete="off">
    <button class="btn sm" data-sv="${esc(p.id)}">Guardar</button>${p.has ? `<button class="btn sm ghost" data-rm="${esc(p.id)}">Quitar</button>` : ""}<a class="btn sm ghost" href="${esc(p.key_url)}" target="_blank" rel="noopener" style="text-decoration:none">Conseguir clave</a></div>`).join("")}
  <div class="row" style="margin-top:12px"><button class="btn sm ghost" id="aitest">🧪 Probar IA</button><span class="sub" id="aires" style="margin:0"></span></div>`;
  const save = async (pid, val) => { try { await api("/api/config", { json: { keys: { [pid]: val } } }); toast(val === "-" ? "Clave quitada." : "Clave guardada."); aiKeysCard(el) } catch (e) { toast(e.message, 4500) } };
  el.querySelectorAll("[data-sv]").forEach(b => b.onclick = () => { const v = el.querySelector(`[data-k="${b.dataset.sv}"]`).value.trim(); if (!v) return toast("Pega primero la clave."); save(b.dataset.sv, v) });
  el.querySelectorAll("[data-rm]").forEach(b => b.onclick = () => { if (confirm("¿Quitar esta clave?")) save(b.dataset.rm, "-") });
  $("#aitest").onclick = async () => { const o = $("#aires"); o.textContent = "Probando…"; try { const r = await api("/api/ai/test", { method: "POST" }); const R = r.results || []; o.innerHTML = R.length ? R.map(x => `${x.ok ? "✅" : "❌"} ${esc(x.task)} (${esc(x.provider)})${x.ok ? "" : ": " + esc(x.msg)}`).join("<br>") : "No hay ninguna clave guardada todavía." } catch (e) { o.textContent = e.message } };
}

/* ------------------------------------------------------------------ v4.24 · pantallas NATIVAS de PC (antes eran la interfaz del celular dentro de un marco) */
const CATS = [["auto", "Automático", "La IA lo detecta sola"], ["gaming", "Juegos", "Jugadas épicas, clutch, fails y reacciones"], ["chatting", "Just Chatting", "Historias con remate, opiniones y reacciones al chat"],
  ["irl", "IRL", "Calle: interacciones, sustos y situaciones raras"], ["podcast", "Podcast", "Varias personas: multicámara que sigue a quien habla y frases fuertes"], ["react", "Reacción", "Reacciones a videos"]];
async function vAna(el) {
  el.innerHTML = `<h1>Analíticas</h1><div class="sub">Cómo van tus streams y tus clips.</div><div class="card"><span class="sub" style="margin:0">Cargando…</span></div>`;
  const [h, sts, jobs] = await Promise.all([api("/api/home").catch(() => ({})), api("/api/stats/streamers").catch(() => []), jobsList()]);
  const ready = jobs.filter(j => j.status === "ready").slice(0, 10); const det = [];
  await Promise.all(ready.map(j => api("/api/job/" + j.id).then(d => det.push({ j, d })).catch(() => {})));
  const all = []; det.forEach(({ j, d }) => (d.clips || []).forEach(c => all.push({ c, jid: j.id, label: j.label || d.label || "Stream" })));
  const sc = all.map(x => score(x.c)), avg = sc.length ? Math.round(sc.reduce((a, b) => a + b, 0) / sc.length * 10) / 10 : 0;
  const exp = det.reduce((a, { d }) => a + (d.exports || []).filter(e => e.status === "done").length, 0), good = sc.filter(s => s >= 65).length;
  const buckets = [["0-39", 0, 39], ["40-59", 40, 59], ["60-74", 60, 74], ["75-89", 75, 89], ["90-100", 90, 100]].map(b => [b[0], sc.filter(s => s >= b[1] && s <= b[2]).length]);
  const mxB = Math.max(1, ...buckets.map(b => b[1])); const cats = {}; all.forEach(x => { const k = x.c.cat || "otro"; (cats[k] = cats[k] || []).push(score(x.c)) });
  const catRows = Object.entries(cats).sort((a, b) => b[1].length - a[1].length), mxC = Math.max(1, ...catRows.map(r => r[1].length));
  const stat = (t, v, s) => `<div class="card st"><small>${t}</small><b>${v}</b><small>${s}</small></div>`;
  el.innerHTML = `<h1>Analíticas</h1><div class="sub">Cómo van tus streams y tus clips${ready.length ? ` · basado en tus últimos ${ready.length} streams` : ""}.</div>
  <div class="stats">${stat("Momentos hallados", h.found != null ? h.found : all.length, "por la IA")}${stat("Nota media", avg, "sobre 100")}${stat("Muy buenos", good, "nota de 65 o más")}${stat("Exportados", exp, "clips listos")}</div>
  <div style="display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px;align-items:start">
  <div class="card"><b style="display:block;margin-bottom:12px">Reparto de notas</b>${buckets.map(b => `<div class="arow"><span>${b[0]}</span><div class="bar"><i style="width:${100 * b[1] / mxB}%"></i></div><b>${b[1]}</b></div>`).join("") || ""}${sc.length ? "" : `<div class="sub" style="margin:0">Todavía no hay clips analizados.</div>`}</div>
  <div class="card"><b style="display:block;margin-bottom:12px">Clips por categoría</b>${catRows.map(([k, v]) => `<div class="arow"><span>${esc(catName(k))}</span><div class="bar"><i style="width:${100 * v.length / mxC}%"></i></div><b>${v.length}</b><small>${Math.round(v.reduce((a, b) => a + b, 0) / v.length)} pts</small></div>`).join("") || `<div class="sub" style="margin:0">Sin datos todavía.</div>`}</div>
  <div class="card"><b style="display:block;margin-bottom:12px">Por streamer</b>${sts.length ? `<table class="atab"><tr><th>Canal</th><th>Streams</th><th>Clips</th><th>Exportados</th><th>Subidos</th></tr>${sts.map(s => `<tr><td>${esc(s.name)}</td><td>${s.jobs}</td><td>${s.clips}</td><td>${s.exports}</td><td>${s.published}</td></tr>`).join("")}</table>` : `<div class="sub" style="margin:0">Sin datos todavía.</div>`}</div>
  <div class="card"><b style="display:block;margin-bottom:12px">Tus 6 mejores clips</b>${all.sort((a, b) => score(b.c) - score(a.c)).slice(0, 6).map((x, k) => `<div class="arow" style="cursor:pointer;grid-template-columns:22px 1fr auto" onclick="location.hash='#/clips/${x.jid}'"><b>${k + 1}</b><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(x.c.title || "Clip")}<small style="display:block;color:var(--tx3)">${esc(x.label)} · ${esc(catName(x.c.cat))}</small></span><span class="pill top">${score(x.c)} pts</span></div>`).join("") || `<div class="sub" style="margin:0">Sin datos todavía.</div>`}</div></div>`;
}
const AGL = { multicam: "Multicámara", ometv: "OmeTV", card: "Tarjeta", fill: "Pantalla completa", split: "Cámara + gameplay", circle: "Cámara en círculo", dual: "Dos pantallas", smart: "Inteligente", flotante: "Cámara flotante" };
async function vAgente(el) {
  el.innerHTML = `<h1>Agente IA</h1><div class="sub">Cuéntale cómo quieres tus clips o sube un video de referencia: la IA lee su estilo (diseño, marca de agua, textos fijos) y lo copia con <b>tu nombre</b>. Necesita una clave de IA con visión (Gemini).</div>
  <div style="display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px;align-items:start"><div class="card">
  <span class="lab">Tu nombre o canal (reemplaza al de la referencia)</span><div class="inp"><input id="agn" maxlength="40" placeholder="MiCanal" value="${esc(LS.get("lastname", S.lic.name || ""))}"></div>
  <span class="lab" style="margin-top:14px">Video de referencia (opcional)</span><div class="inp"><input id="agf" type="file" accept="video/*"></div>
  <span class="lab" style="margin-top:14px">Instrucciones</span><textarea class="inp" id="agp" rows="5" style="resize:vertical" placeholder="Ej.: mi nombre arriba con el logo de Kick, subtítulos animados, pantalla completa y título en tarjeta blanca"></textarea>
  <div class="row" style="margin-top:14px"><button class="btn" id="agg">${ic("spark", 16)} Analizar y crear estilo</button></div><div id="agm" style="margin-top:10px;color:var(--tx3)"></div></div>
  <div class="card" id="agr"><b>Resultado</b><div class="sub" style="margin:6px 0 0">Aquí verás el estilo que encontró la IA y podrás usarlo como tu estilo por defecto o guardarlo como plantilla.</div></div></div>`;
  let res = null;
  $("#agg").onclick = async () => {
    const f = $("#agf").files[0], name = $("#agn").value.trim(), prompt = $("#agp").value.trim();
    if (!f && !prompt) { $("#agm").textContent = "Sube un video de referencia o escribe lo que quieres."; return }
    $("#agm").textContent = "Analizando… puede tardar un poco."; $("#agg").disabled = true;
    try { if (f) { const fd = new FormData(); fd.append("file", f); fd.append("name", name); fd.append("prompt", prompt); res = await api("/api/reference", { method: "POST", body: fd }) } else res = await api("/api/agent", { json: { name, prompt } }); $("#agm").textContent = ""; show() }
    catch (e) { $("#agm").innerHTML = `<span style="color:var(--bad)">${esc(e.message)}</span>${/clave|key|IA/i.test(e.message) ? ` · <a href="#/ajustes" style="color:var(--ac)">Poner mi clave de IA</a>` : ""}` }
    $("#agg").disabled = false;
  };
  const show = () => {
    const st = res.settings || {}, ov = res.overlays || [];
    $("#agr").innerHTML = `<b>Estilo encontrado</b><div class="sub" style="margin:6px 0 10px">${esc(res.notes || "")}</div><div class="row" style="gap:6px;margin-bottom:12px">${st.layout ? `<span class="pill top">Diseño: ${esc(AGL[st.layout] || st.layout)}</span>` : ""}${st.titles !== undefined ? `<span class="pill">Título: ${st.titles ? "sí" : "no"}</span>` : ""}${st.captions !== undefined ? `<span class="pill">Subtítulos: ${st.captions ? "sí" : "no"}</span>` : ""}${st.caption_style ? `<span class="pill">Subtítulos: ${esc(st.caption_style)}</span>` : ""}${ov.map(o => `<span class="pill">${ic("text", 12)} ${esc(o.text)}</span>`).join("")}</div>
    <div class="row"><button class="btn" id="agd">Usar como mi estilo por defecto</button><button class="btn ghost" id="agt">Guardar como plantilla</button></div><div id="agm2" style="margin-top:10px;color:var(--tx3)"></div>`;
    const merged = base => Object.assign({}, base, st, { overlays: ov });
    $("#agd").onclick = async () => { try { const cfg = await api("/api/config"); await api("/api/config", { json: { defaults: merged(cfg.defaults || {}) } }); $("#agm2").textContent = "Listo: los próximos streams usan este estilo." } catch (e) { $("#agm2").textContent = e.message } };
    $("#agt").onclick = async () => { const n = prompt("Nombre de la plantilla:"); if (!n) return; try { const cfg = await api("/api/config"); await api("/api/templates", { json: { name: n, settings: merged(cfg.defaults || {}) } }); $("#agm2").textContent = "Plantilla guardada." } catch (e) { $("#agm2").textContent = e.message } };
  };
}
async function vAjustes(el) {
  el.innerHTML = `<div style="display:flex;align-items:center;justify-content:space-between;gap:10px"><h1>Ajustes</h1><button class="btn ghost" id="sadmin" style="flex:none">${ic("key", 15)} Admin</button></div><div class="sub">Claves de IA, censura de groserías y diagnóstico.</div><div style="display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px;align-items:start">
  <div class="card" id="skeys" style="grid-column:1/-1"></div>
  <div class="card"><b style="display:flex;gap:8px;align-items:center;margin-bottom:6px">${ic("x", 17)} Censura de groserías</b><div class="sub" style="margin:0 0 12px">Ya viene con más de 700 palabras en español, inglés, portugués, francés, alemán, italiano y más, y entiende cosas como <b>puuuta</b>, <b>pu7a</b>, <b>f*ck</b> o una letra mal oída. Ninguna lista puede ser perfecta: aquí añades lo que falte o quitas lo que no quieres tapar.</div>
  <span class="lab">Palabras que SIEMPRE se tapan (separadas por coma)</span><textarea class="inp" id="cdw" rows="3" style="resize:vertical"></textarea>
  <span class="lab" style="margin-top:12px">Palabras que NUNCA se tapan (nombres, apodos…)</span><textarea class="inp" id="cda" rows="2" style="resize:vertical"></textarea>
  <div class="row" style="margin-top:12px"><button class="btn sm" id="cds">Guardar</button><span id="cdm" class="sub" style="margin:0"></span></div>
  <span class="lab" style="margin-top:16px">Prueba una frase</span><div class="inp"><input id="cdt" placeholder="Escribe algo para ver qué se taparía"></div><div id="cdo" style="margin-top:10px;line-height:1.9"></div></div>
  <div class="card"><b style="display:flex;gap:8px;align-items:center;margin-bottom:8px">${ic("cpu", 17)} Diagnóstico</b><div id="sdiag" style="line-height:1.9;font-size:14px;color:var(--tx2)">Cargando…</div></div></div>`;
  aiKeysCard($("#skeys"));
  { const ab = $("#sadmin"); if (ab) ab.onclick = () => { if (window.SMX_ADMIN) window.SMX_ADMIN(); else alert("El panel Admin no cargó. Actualiza la página."); }; }
  const sp = v => String(v || "").split(/[,\n]/).map(x => x.trim()).filter(Boolean);
  api("/api/censura").then(d => { $("#cdw").value = (d.words || []).join(", "); $("#cda").value = (d.allowed || []).join(", ") }).catch(() => {});
  $("#cds").onclick = async () => { try { await api("/api/censura", { json: { words: sp($("#cdw").value), allowed: sp($("#cda").value) } }); $("#cdm").textContent = "Guardado." } catch (e) { $("#cdm").textContent = e.message } };
  let t; $("#cdt").oninput = () => { clearTimeout(t); t = setTimeout(async () => { const v = $("#cdt").value; if (!v.trim()) { $("#cdo").textContent = ""; return } try { const d = await api("/api/censura/test", { json: { text: v } }); $("#cdo").innerHTML = (d.words || []).map(w => w.hit ? `<span class="pill" style="color:var(--bad);border-color:var(--bad)">${esc(w.w)} → ▮▮▮</span>` : `<span>${esc(w.w)}</span>`).join(" ") } catch (e) {} }, 300) };
  const [inf, gpu, st] = await Promise.all([api("/api/pc/info").catch(() => ({})), api("/api/pc/gpu").catch(() => ({})), api("/api/pc/live/status").catch(() => ({}))]);
  const ai = await api("/api/config").catch(() => ({})); const hasKey = (ai.providers || []).filter(p => p.has).map(p => p.name);
  $("#sdiag").innerHTML = [["Versión", inf.version || "—"], ["Exportar con", gpu.name || "CPU"], ["IA", hasKey.length ? hasKey.join(", ") : "sin claves (títulos genéricos)"], ["Atajo de corte", st.hotkey || "Ctrl+Alt+F9"], ["Memoria de trabajos", inf.jobs != null ? inf.jobs + " streams" : "—"]].map(r => `<div style="display:flex;justify-content:space-between;gap:10px;border-bottom:1px solid var(--line)"><span style="color:var(--tx3)">${r[0]}</span><b>${esc(r[1])}</b></div>`).join("");
}
function deckWizard(onGo) {
  const m = document.createElement("div"); m.className = "vmodal"; let k = 0; const hk = () => (S.deckHotkey || "Ctrl+Alt+F9");
  const STEPS = [
    ["Qué vas a conectar", `<p>SmClips <b>ve tu directo</b> (Kick, Twitch o YouTube) y lo guarda en memoria unos minutos. Cuando pase algo bueno pulsas un botón y la app <b>corta los últimos segundos</b> y los convierte en clip.</p><p>El botón puede ser tu <b>Stream Deck</b> o una tecla del teclado. No hace falta tener el directo abierto en OBS para que esto funcione: solo el enlace.</p>`],
    ["Configura el botón del Stream Deck", `<ol><li>Abre la app <b>Stream Deck</b> y elige un botón vacío.</li><li>Arrastra la acción <b>Hotkey</b> (carpeta «System» o «Sistema»).</li><li>En «Hotkey», pulsa el atajo <b>${esc(hk())}</b> (Ctrl, Alt y la tecla a la vez). Puedes cambiarlo después en la pantalla Directo.</li><li>Ponle un nombre como «Clip» y listo.</li></ol><p style="color:var(--tx3)">Si tu Stream Deck solo manda teclas sueltas, puedes cambiar el atajo en la pantalla Directo, siempre con Ctrl, Alt o Shift.</p>`],
    ["Conecta el directo y prueba", `<ol><li>Pega el enlace del directo y toca <b>Conectar</b>.</li><li>Espera a que diga <b>«Grabando el directo»</b>.</li><li>Pulsa tu botón (o <b>Cortar ahora</b>) para hacer una prueba: aparece «Cortando…» y luego el clip.</li></ol><p>Cada clip se edita solo: la IA mira el corte y escoge cámara + gameplay, cámara sola o varias cámaras, así que <b>no tienes que ajustar el diseño cada vez</b>.</p>`]];
  const draw = () => { m.innerHTML = `<div class="vbox" style="grid-template-columns:1fr;max-width:620px;padding:26px"><div style="display:flex;justify-content:space-between"><b style="font-size:19px">${ic("bolt", 18)} ${STEPS[k][0]}</b><span style="color:var(--tx3)">${k + 1} de ${STEPS.length}</span></div><div class="deckbody">${STEPS[k][1]}</div>
    <div class="row" style="justify-content:space-between;margin-top:16px"><label style="display:flex;gap:8px;align-items:center;color:var(--tx3);font-size:13px"><input type="checkbox" id="dkx" ${LS.get("deck_seen", false) ? "checked" : ""}> No mostrar de nuevo</label><div class="row">${k ? `<button class="btn ghost" id="dkb">Atrás</button>` : `<button class="btn ghost" id="dkc">Cerrar</button>`}${k < STEPS.length - 1 ? `<button class="btn" id="dkn">Siguiente</button>` : `<button class="btn" id="dkg">${onGo ? "Entendido, conectar" : "Listo"}</button>`}</div></div></div>`;
    const x = m.querySelector("#dkx"); if (x) x.onchange = () => LS.set("deck_seen", x.checked); const g = id => m.querySelector("#" + id);
    if (g("dkb")) g("dkb").onclick = () => { k--; draw() }; if (g("dkn")) g("dkn").onclick = () => { k++; draw() }; if (g("dkc")) g("dkc").onclick = () => m.remove(); if (g("dkg")) g("dkg").onclick = () => { m.remove(); if (onGo) onGo() } };
  m.onclick = e => { if (e.target === m) m.remove() }; document.body.appendChild(m); draw();
}

/* ------------------------------------------------------------------ EDITAR -> Editor Pro independiente
   La IA edita el clip (sin título quemado) y se abre en el Editor Pro, donde se puede cambiar el título,
   agregar imágenes, texto, música y efectos. Si el clip aún no está exportado, se exporta primero. */
async function vEditorPro(el, jid, ci) {
  ci = +ci; el.className = "view";
  el.innerHTML = `<div style="max-width:520px;margin:60px auto;text-align:center"><h1>Preparando el editor</h1><div class="sub" id="epmsg">Buscando el clip…</div><div class="bar" style="margin-top:14px"><i id="epbar" style="width:3%"></i></div><button class="btn ghost" style="margin-top:18px" onclick="location.hash='#/clips/${jid}'">Cancelar</button></div>`;
  const msg = t => { const m = $("#epmsg"); if (m) m.textContent = t }, bar = p => { const b = $("#epbar"); if (b) b.style.width = Math.max(3, Math.min(100, p)) + "%" };
  const go = (n, title) => { location.href = `/pro?jid=${encodeURIComponent(jid)}&n=${n}&title=${encodeURIComponent(title || "")}` };
  try {
    let job = await api("/api/job/" + jid); const c = job.clips.find(x => x.i === ci);
    if (!c) { location.hash = "#/clips/" + jid; return }
    const find = () => (job.exports || []).filter(e => e.i === ci && e.title_on === false && e.status !== "cancelled" && e.status !== "error").pop();
    let e = find();
    if (e && e.status === "done") return go(e.n, c.title);
    if (!e) {
      msg("La IA está editando el clip (layout inteligente)…");
      const p = { i: c.i, start: c.start, end: c.end, title: c.title || "", layout: c.layout || "", cx: c.cx, cy: c.cy, zoom: c.zoom, cam: c.cam, title_on: false, lbg: c.lbg, fl: c.fl || undefined, dyn_zoom: c.dyn_zoom, cut_silence: c.cut_silence };
      await api("/api/export/" + jid, { json: { clips: [p], settings: (job.settings || {}), lane: "edit" } });
    }
    const t0 = Date.now();
    while (Date.now() - t0 < 15 * 60 * 1000) {
      if (!$("#epmsg")) return;                                   // el usuario salió de esta pantalla
      await new Promise(r => setTimeout(r, 1500));
      job = await api("/api/job/" + jid); e = find();
      if (e && e.status === "error") { msg("No se pudo editar el clip. Revisa el registro (smclips.log)."); return }
      if (e && e.status === "done") return go(e.n, c.title);
      if (e) { bar(e.progress || 5); msg(`Renderizando… ${Math.round(e.progress || 0)}%${e.eta ? " · faltan " + fmt(e.eta) : ""}`) }
    }
    msg("Tardó demasiado. Vuelve a Clips y revisa la cola de exportación.");
  } catch (err) { msg("Error: " + err.message) }
}

/* ------------------------------------------------------------------ arranque */
refreshLic().then(() => { setInterval(() => refreshLic(), 60000) });
window.SMIC = ic;
window.SMK = { $, $$, esc, LS, ic, api, toast, S, fmt };
})();
