/* SmClips v4.9 · fondo clipero, medidor de FPS con nivel automático, barra de «clip detectado», cuenta regresiva,
   modo directo y tarjetas que se reproducen solas. Si algo falla, la interfaz base sigue igual. */
(function () {
  "use strict";
  const $ = s => document.querySelector(s), H = document.documentElement;
  const R = matchMedia("(prefers-reduced-motion:reduce)").matches;
  const rnd = (a, b) => a + Math.random() * (b - a);
  let pref = "auto", lvl = "alto";
  try { pref = localStorage.getItem("sm_fx") || "auto"; } catch (e) {}
  const setLvl = l => { lvl = l; H.dataset.fxl = l; };
  setLvl(pref === "auto" ? "alto" : pref);

  /* intros: clásica (por defecto), logo 3D y claqueta */
  const CLASSIC = '<div id="intro"><div class="iwrap"><img src="/smclips-logo.jpg" alt="SmClips"><div class="itxt">Sm<b>Clips</b></div><div class="isub">Tus clips, listos para volverse virales</div><div class="ibar"><i></i></div></div></div>';
  const intros = () => [$("#intro"), $("#fxin"), $("#fx3d")].filter(Boolean);
  function introInit() {
    intros().forEach(I => {
      const kill = () => { I.style.display = "none"; };
      I.addEventListener("animationend", e => { if (/^(fxv?out|introOut)/.test(e.animationName)) kill(); });
      I.onclick = () => I.classList.add("skip");
      setTimeout(kill, 4300);
    });
  }
  introInit();
  function replayIntro() {
    if (H.dataset.intro === "classic" && !$("#intro")) { const d = document.createElement("div"); d.innerHTML = CLASSIC; document.body.prepend(d.firstChild); }
    intros().forEach(I => { const n = I.cloneNode(true); n.classList.remove("skip"); n.style.display = ""; I.replaceWith(n); });
    introInit();
  }

  /* fondo clipero */
  const G = [["#18c9ff", "#2862ff"], ["#ff8a3d", "#c2358f"], ["#16e0cf", "#2862ff"], ["#7c5cff", "#18c9ff"], ["#ffd43b", "#ff647c"], ["#ff647c", "#7c5cff"], ["#18c9ff", "#16e0cf"], ["#c2358f", "#2862ff"]];
  function build() {
    if ($("#fxbg")) return;
    const b = document.createElement("div"); b.id = "fxbg";
    let h = '<div class="fxs" style="top:12%;--a:#18c9ff;--d:46s"><div class="in"></div></div><div class="fxs s2" style="top:60%;--a:#7c5cff;--d:60s"><div class="in rev"></div></div>';
    G.forEach((g, i) => {
      const z = .5 + Math.random() * .9;
      h += `<div class="fxp${i > 3 ? " hi" : ""}" style="left:${(i * 13 + rnd(0, 8)) % 92}%;--g1:${g[0]};--g2:${g[1]};--o:${(.1 + z * .12).toFixed(2)};--t:${(34 - z * 12).toFixed(0)}s;--dl:${(-rnd(0, 30)).toFixed(1)}s;--r:${rnd(-15, 15).toFixed(0)}deg;--dx:${rnd(-40, 40).toFixed(0)}px;width:${(46 * z).toFixed(0)}px;height:${(82 * z).toFixed(0)}px"></div>`;
    });
    h += '<div class="fxt"><div class="r"></div><div class="r r2"></div><div class="r r3"></div><i class="cut"></i></div><div id="fxch"></div><div id="fxrx"></div>';
    b.innerHTML = h; document.body.prepend(b);
    const o = document.createElement("div");
    o.innerHTML = '<div class="fxg"></div><div class="fxv"></div><div class="fxf"><i></i><i></i><i></i><i></i><b><u></u><span id="fxrec">REC</span></b></div>';
    while (o.firstChild) document.body.appendChild(o.firstChild);
    let bg = "1"; try { bg = localStorage.getItem("lc_bg") || "1"; } catch (e) {}
    if (bg === "0") b.style.display = "none";
    const t = $("#th_bg"); if (t) t.addEventListener("change", () => { b.style.display = t.checked ? "" : "none"; });
  }
  const NM = [["kuke", "#18c9ff"], ["lauti_22", "#ff8a3d"], ["Mel", "#ff647c"], ["xDarkx", "#7c5cff"], ["pablito", "#16e0cf"], ["ana.v", "#ffd43b"]];
  const MS = ["JAJAJAJA", "NO PUEDE SER", "CLIPEALO", "AAAAAA", "EL CLIP DEL AÑO", "qué fue eso", "se rompió todo", "lo vi y no lo creo", "F", "otra vez otra vez", "GOOOOL", "me muero"];
  const SV = ['<svg viewBox="0 0 24 24"><path fill="#ff4d6d" d="M12 21s-8-5.2-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 10c0 5.8-8 11-8 11z"/></svg>',
    '<svg viewBox="0 0 24 24"><path fill="#ffa23d" d="M12 2c1 4 5 6 5 11a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 0-4-1-6 1-10z"/></svg>', "<i>JAJA</i>"];
  function spawn(host, cls, html, css) {
    const p = $(host); if (!p || document.hidden) return;
    const e = document.createElement("div"); e.className = cls; e.innerHTML = html; e.style.cssText = css;
    e.addEventListener("animationend", () => e.remove()); p.appendChild(e);
  }
  function chat() {
    if (lvl === "bajo" || R) return;
    const n = NM[(Math.random() * NM.length) | 0];
    spawn("#fxch", "fxc", `<b style="color:${n[1]}">${n[0]}</b>${MS[(Math.random() * MS.length) | 0]}`, `left:${rnd(3, 55).toFixed(0)}%`);
  }
  function react() {
    if (lvl === "bajo" || R) return;
    spawn("#fxrx", "fxr", SV[(Math.random() * 3) | 0], `right:${rnd(5, 24).toFixed(0)}%;--x:${rnd(-60, 40).toFixed(0)}px`);
  }
  build();
  setInterval(chat, 2300);
  setInterval(() => { if (lvl === "alto" || Math.random() < .5) react(); }, 700);

  /* medidor de FPS: baja el nivel solo si la app se traba */
  let fr = 0, t0 = performance.now(), low = 0;
  (function f(t) {
    requestAnimationFrame(f); fr++;
    if (t - t0 >= 1000) {
      const dt = t - t0, fps = Math.round(fr * 1000 / dt); fr = 0; t0 = t;
      const e = $("#fxfps"); if (e) e.textContent = fps + " FPS";
      if (pref === "auto" && dt < 1600 && !document.hidden) {
        if (fps < 50) { if (++low >= 3) { low = 0; const L = ["alto", "medio", "bajo"], i = L.indexOf(lvl); if (i < 2) setLvl(L[i + 1]); } } else low = 0;
      }
    }
  })(t0);
  function ui() {
    const s = $(".side .sys"); if (!s || s.querySelector("#fxsel")) return;
    const d = document.createElement("div"); d.id = "fxsel"; d.style.marginTop = "8px";
    d.innerHTML = '<span class="chipx" id="fxfps">-- FPS</span>' + ["auto", "alto", "medio", "bajo"].map(l => `<span class="chipx fxo${l === pref ? " on" : ""}" data-l="${l}">${l}</span>`).join("");
    s.appendChild(d);
    d.onclick = e => {
      const l = e.target.dataset && e.target.dataset.l; if (!l) return;
      pref = l; try { localStorage.setItem("sm_fx", l); } catch (x) {}
      setLvl(l === "auto" ? "alto" : l);
      d.querySelectorAll(".fxo").forEach(c => c.classList.toggle("on", c.dataset.l === l));
    };
  }
  ui();

  /* destello, barra de clip detectado y vibración */
  const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  function flash() { const f = document.createElement("div"); f.className = "fxfl"; document.body.appendChild(f); setTimeout(() => f.remove(), 480); }
  /* v4.14: avisos ARRIBA (debajo de la barra del celular), pequeños, con X y se quitan deslizando hacia un lado o hacia arriba */
  function ensureStack() { let st = $("#fxtoasts"); if (!st) { st = document.createElement("div"); st.id = "fxtoasts"; document.body.appendChild(st); } return st; }
  function dismiss(el) { if (!el || el._gone) return; el._gone = 1; clearTimeout(el._t); el.classList.remove("show"); setTimeout(() => el.remove(), 260); }
  function detected(t, x, cb, ms) {
    const st = ensureStack(), key = String(t) + "|" + String(x);
    [...st.children].forEach(c => { if (c.dataset.k === key) dismiss(c); });
    while (st.children.length >= 3) dismiss(st.firstChild);
    const el = document.createElement("div"); el.className = "fxt"; el.dataset.k = key;
    el.innerHTML = `<u></u><div class="fxtx"><b>${esc(t)}</b>${x ? `<span>${esc(x)}</span>` : ""}</div><button class="fxtc" aria-label="Cerrar">×</button>`;
    st.appendChild(el); void el.offsetWidth; el.classList.add("show");
    el.querySelector(".fxtc").onclick = ev => { ev.stopPropagation(); dismiss(el); };
    let x0 = null, y0 = null, dx = 0, dy = 0;
    el.addEventListener("pointerdown", e => { if (e.target.closest(".fxtc")) return; x0 = e.clientX; y0 = e.clientY; dx = dy = 0; el.style.transition = "none"; clearTimeout(el._t); try { el.setPointerCapture(e.pointerId); } catch (_) {} });
    el.addEventListener("pointermove", e => { if (x0 === null) return; dx = e.clientX - x0; dy = Math.min(0, e.clientY - y0); el.style.transform = `translate3d(${dx}px,${dy}px,0)`; el.style.opacity = String(Math.max(.15, 1 - Math.max(Math.abs(dx) / 220, Math.abs(dy) / 90))); });
    const end = () => { if (x0 === null) return; const moved = Math.abs(dx) > 8 || Math.abs(dy) > 8; x0 = null; el.style.transition = ""; if (Math.abs(dx) > 70 || dy < -35) { dismiss(el); return; } el.style.transform = ""; el.style.opacity = ""; if (!moved && cb) { cb(); dismiss(el); } else el._t = setTimeout(() => dismiss(el), 4000); };
    el.addEventListener("pointerup", end); el.addEventListener("pointercancel", end);
    el._t = setTimeout(() => dismiss(el), ms || 4500);
    try { navigator.vibrate && navigator.vibrate(20); } catch (e) {}
    return el;
  }
  window.smDetected = detected;
  window.smToast = function (t, x, u) {
    const cb = u && String(u).indexOf("job=") >= 0 ? () => { try { window.openJob(String(u).split("job=")[1]); } catch (e) {} } : null;
    return detected(t, x, cb, 5000);
  };

  /* cuenta regresiva 3-2-1-REC antes de iniciar la creación de clips */
  function countdown(done) {
    const o = document.createElement("div"); o.className = "fxcd"; document.body.appendChild(o);
    const q = ["3", "2", "1", "REC"]; let i = 0;
    (function n() {
      if (i >= q.length) { o.remove(); done(); return; }
      o.innerHTML = `<b class="${q[i] === "REC" ? "rec" : ""}">${q[i]}</b>`;
      try { navigator.vibrate && navigator.vibrate(15); } catch (e) {}
      i++; setTimeout(n, i === 4 ? 380 : 420);
    })();
  }
  document.addEventListener("click", e => {
    const b = e.target.closest && e.target.closest("#go"); if (!b || b._ok || R) return;
    e.preventDefault(); e.stopImmediatePropagation();
    countdown(() => { b._ok = 1; b.click(); b._ok = 0; });
  }, true);

  /* modo directo: el fondo se enciende cuando hay un LIVE grabando */
  async function live() {
    try {
      const j = await (await fetch("/api/live")).json();
      const act = (j.sessions || []).filter(s => !["terminado", "error", "interrumpida"].includes(s.status)).length;
      if (act) H.dataset.mode = "live"; else delete H.dataset.mode;
      const r = $("#fxrec"); if (r) r.textContent = act ? "LIVE" : "REC";
    } catch (e) {}
  }
  live(); setInterval(live, 8000);

  /* v4.14: se quitó la vista automática de ~3 s al pasar por las tarjetas (se trababa). La revisión de clips completos sigue igual. */

  /* ===== v4.10: streamers con foto real, toque que abre «Clips de hoy», racha, directo, música, anti-doble render ===== */
  const LS = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) {} return null; };
  const QA = s => document.querySelectorAll(s);
  const J = async (u, o) => (await fetch(u, o)).json();
  let ST = {}, HOME = {}, multi = false, sel = [];
  const ago = ts => { const m = Math.max(1, Math.round((Date.now() / 1000 - ts) / 60)); return m < 60 ? "hace " + m + " min" : m < 1440 ? "hace " + Math.round(m / 60) + " h" : "hace " + Math.round(m / 1440) + " d"; };
  const dur = s => { const h = Math.floor(s / 3600), m = Math.round((s % 3600) / 60); return h ? h + " h" + (m ? " " + m + " min" : "") : m + " min"; };

  /* un mismo export nunca se manda dos veces seguidas + captura de /api/home */
  const _f = window.fetch.bind(window), rec = {};
  window.fetch = function (u, o) {
    try {
      const s = String((u && u.url) || u), m = ((o && o.method) || "GET").toUpperCase();
      if (m === "POST" && /\/api\/export\/[^/?]+$/.test(s) && o && typeof o.body === "string") {
        const k = s + "|" + o.body, t = Date.now();
        if (rec[k] && t - rec[k].t < 5000) return rec[k].p.then(r => r.clone());
        const p = _f(u, o); rec[k] = { t, p }; return p.then(r => r.clone());
      }
      if (/\/api\/home(\?|$)/.test(s)) return _f(u, o).then(r => {
        r.clone().json().then(h => { HOME = {}; (h.streamers || []).forEach(x => HOME[x.slug] = x); enhance(); }).catch(() => {}); return r;
      });
    } catch (e) {}
    return _f(u, o);
  };

  window.smConfetti = confetti;
  function confetti() {
    if (R) return;
    let c = $("#fxcf"); if (!c) { c = document.createElement("canvas"); c.id = "fxcf"; c.style.cssText = "position:fixed;inset:0;z-index:98;pointer-events:none"; document.body.appendChild(c); }
    c.width = innerWidth; c.height = innerHeight; const x = c.getContext("2d"), cols = ["#18c9ff", "#ffd43b", "#7c5cff", "#16e0cf", "#ff647c", "#fff"];
    let P = Array.from({ length: 110 }, (_, i) => { const a = Math.random() * 6.283, s = 4 + Math.random() * 9; return { x: innerWidth / 2, y: innerHeight * .4, vx: Math.cos(a) * s, vy: Math.sin(a) * s - 6, w: 5 + Math.random() * 6, h: 3 + Math.random() * 5, r: Math.random() * 6, vr: (Math.random() - .5) * .4, c: cols[i % 6], l: 1 }; });
    (function f() {
      x.clearRect(0, 0, c.width, c.height); P = P.filter(p => p.l > 0 && p.y < c.height + 20);
      P.forEach(p => { p.vx *= .985; p.vy += .22; p.x += p.vx; p.y += p.vy; p.r += p.vr; p.l -= .006; x.save(); x.globalAlpha = Math.max(p.l, 0); x.translate(p.x, p.y); x.rotate(p.r); x.fillStyle = p.c; x.fillRect(-p.w / 2, -p.h / 2, p.w, p.h); x.restore(); });
      if (P.length) requestAnimationFrame(f); else c.remove();
    })();
  }

  /* abrir «Clips de hoy» con el/los nombres ya escritos */
  async function openToday(list) {
    const slugs = list.slice(0, 4), md = $("#modal");
    if (md) md.style.removeProperty("--ac");
    if (typeof window.todayMode !== "function") return;
    await window.todayMode();
    slugs.forEach((k, i) => { const e = $("#today_s" + i); if (e) e.value = k; });
    let mem = {}; try { mem = JSON.parse(LS("sm_today_" + slugs[0]) || "{}"); } catch (e) {}
    const n = $("#today_n"), m = $("#today_mode");
    if (mem.n && n) n.value = mem.n;
    if (mem.mode && m) m.value = mem.mode;
    const c = (ST[slugs[0]] || {}).color; if (c && md) md.style.setProperty("--ac", c);
    setTimeout(() => { const b = $("#todaysearch"); if (b) b.click(); }, 350);
  }
  window.smOpenToday = openToday;
  { const md = $("#modal"); if (md) new MutationObserver(() => { if (md.classList.contains("hide")) md.style.removeProperty("--ac"); }).observe(md, { attributes: true, attributeFilter: ["class"] }); }
  document.addEventListener("click", e => {
    const b = e.target.closest && e.target.closest("#todaysearch"); if (!b) return;
    const s0 = (($("#today_s0") || {}).value || "").trim().toLowerCase().replace(/^@/, "");
    if (s0) LS("sm_today_" + s0, JSON.stringify({ n: ($("#today_n") || {}).value, mode: ($("#today_mode") || {}).value }));
  }, true);

  /* fila de streamers: foto real, contador, racha, directo, último VOD, + y varios */
  function enhance() {
    const row = $(".h45-st"); if (!row) return;
    const sig = JSON.stringify([ST, HOME, sel, multi]); if (row._sig === sig) return; row._sig = sig;
    row.querySelectorAll(".fxbd,.fxst,.fxlv,.fxsub,.fxadd").forEach(e => e.remove());
    row.querySelectorAll("button[data-st]").forEach(b => {
      const k = b.dataset.st, h = HOME[k] || {}, s = ST[k] || {}, av = b.querySelector(".av"), nm = b.querySelector(".nm");
      b.classList.toggle("live", !!s.live); b.classList.toggle("sel", sel.includes(k));
      if (s.color) b.style.setProperty("--sc", s.color);
      if (s.avatar && av) { av.style.backgroundImage = `url('${s.avatar}')`; av.classList.add("fxav"); }
      if (h.good) b.insertAdjacentHTML("beforeend", `<u class="fxbd">${h.good}</u>`);
      if (h.streak >= 2) b.insertAdjacentHTML("beforeend", `<u class="fxst"><svg viewBox="0 0 24 24"><path d="M12 2c1 4 5 6 5 11a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 0-4-1-6 1-10z"/></svg>${h.streak}</u>`);
      if (s.live) b.insertAdjacentHTML("beforeend", '<u class="fxlv">LIVE</u>');
      if (nm && h.last) nm.insertAdjacentHTML("afterend", `<span class="fxsub">${ago(h.last)}${h.dur ? " · " + dur(h.dur) : ""}</span>`);
      if (h.streak) {
        const key = "sm_stk_" + k, prev = LS(key);
        if (prev !== null && h.streak > +prev && [3, 5, 7, 10, 14, 21, 30, 50, 100].includes(h.streak)) { detected(h.streak + " días seguidos con " + (h.name || k), "Racha por streamer"); confetti(); }
        LS(key, String(h.streak));
      }
    });
    row.insertAdjacentHTML("beforeend", `<button class="fxadd" data-fx="add"><span class="av">+</span><span class="nm">Agregar</span></button><button class="fxadd${multi ? " sel" : ""}" data-fx="multi"><span class="av">✓</span><span class="nm">${multi ? "Listo" : "Varios"}</span></button>`);
  }
  { const hb = $("#home45"); if (hb) new MutationObserver(enhance).observe(hb, { childList: true, subtree: true }); }

  function multiBar() {
    let b = $("#fxmulti");
    if (!multi) { if (b) b.remove(); return; }
    if (!b) {
      b = document.createElement("button"); b.id = "fxmulti"; b.className = "fxbar show"; b.style.cssText = "cursor:pointer;font:inherit;text-align:left";
      document.body.appendChild(b); b.onclick = () => { if (sel.length) { const l = sel.slice(); toggleMulti(); openToday(l); } };
    }
    b.innerHTML = `<u></u><div><b>Clips de hoy (${sel.length})</b><span>${sel.length ? "Toca aquí para abrir con los elegidos" : "Elige hasta 4 streamers"}</span></div>`;
  }
  function toggleMulti() { multi = !multi; sel = []; multiBar(); enhance(); }
  async function addStreamer() {
    const v = prompt("Nombre de Kick del streamer (o su link)"); if (!v) return;
    try {
      const r = await fetch("/api/streamers/quick", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ slug: v }) });
      const j = await r.json(); if (!r.ok) throw new Error(j.error || "No se pudo agregar");
      detected("Streamer agregado", j.name || v);
      if (typeof window.renderHome45 === "function") window.renderHome45();
      setTimeout(poll, 1500); setTimeout(poll, 8000);
    } catch (e) { detected("No se pudo agregar", e.message); }
  }
  const SB = ".h45-st button[data-st]";
  document.addEventListener("pointerdown", e => {
    const b = e.target.closest && e.target.closest(SB); if (!b) return;
    b._lp = false; clearTimeout(b._t);
    b._t = setTimeout(() => { b._lp = true; try { navigator.vibrate && navigator.vibrate(25); } catch (x) {} b._orig = 1; b.click(); b._orig = 0; }, 550);
  }, true);
  ["pointerup", "pointercancel"].forEach(ev => document.addEventListener(ev, e => { const b = e.target.closest && e.target.closest(SB); if (b) clearTimeout(b._t); }, true));
  document.addEventListener("click", e => {
    const a = e.target.closest && e.target.closest(".h45-st button[data-fx]");
    if (a) { e.preventDefault(); e.stopImmediatePropagation(); if (a.dataset.fx === "add") addStreamer(); else toggleMulti(); return; }
    const b = e.target.closest && e.target.closest(SB); if (!b) return;
    if (b._orig) return;                                   /* pulsación larga: logo y look (flujo original) */
    e.preventDefault(); e.stopImmediatePropagation();
    if (b._lp) { b._lp = false; return; }
    const k = b.dataset.st;
    if (multi) { sel = sel.includes(k) ? sel.filter(x => x !== k) : sel.concat(k).slice(0, 4); multiBar(); enhance(); return; }
    openToday([k]);
  }, true);

  /* estado en vivo (foto, directo, color) y aviso cuando termina un directo */
  async function poll() {
    try {
      const n = await J("/api/streamers_status"), was = ST; ST = n;
      for (const k in n) if (was[k] && was[k].live && !n[k].live) detected(((HOME[k] && HOME[k].name) || k) + " terminó su directo", "Toca para sacar los clips de hoy", () => openToday([k]));
      enhance();
    } catch (e) {}
  }
  poll(); setTimeout(poll, 9000); setInterval(poll, 90000);

  /* atajo de pantalla: abre directo «Clips de hoy» de un streamer (?today=nombre) */
  { const q = new URLSearchParams(location.search).get("today"); if (q) setTimeout(() => { openToday([q]); history.replaceState(null, "", "/"); }, 1800); }

  /* música opcional: sintetizada (no necesita archivos); si pones static/musica.mp3 usa ese */
  let MU = null, mOn = false, hasF = null, started = false;
  async function hasFile() { if (hasF !== null) return hasF; try { hasF = (await _f("/static/musica.mp3", { method: "HEAD" })).ok; } catch (e) { hasF = false; } return hasF; }
  function fileAudio() { const a = new Audio("/static/musica.mp3"); a.loop = true; a.volume = .35; return { on() { a.play().catch(() => {}); }, off() { a.pause(); } }; }
  window.smSynth = synth;
  function synth() {
    const A = new (window.AudioContext || window.webkitAudioContext)(), M = A.createGain(), F = A.createBiquadFilter();
    F.type = "lowpass"; F.frequency.value = 1500; M.gain.value = 0; M.connect(F); F.connect(A.destination);
    const sp = 60 / 80 / 2, CH = [[57, 60, 64, 67], [53, 57, 60, 64], [48, 52, 55, 59], [55, 59, 62, 65]], fq = m => 440 * Math.pow(2, (m - 69) / 12);
    const nb = A.createBuffer(1, A.sampleRate, A.sampleRate), nd = nb.getChannelData(0); for (let i = 0; i < nd.length; i++) nd[i] = Math.random() * 2 - 1;
    const tone = (m, t, d, ty, v) => { const o = A.createOscillator(), g = A.createGain(); o.type = ty; o.frequency.value = fq(m); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + .03); g.gain.exponentialRampToValueAtTime(.0001, t + d); o.connect(g); g.connect(M); o.start(t); o.stop(t + d + .05); };
    const kick = t => { const o = A.createOscillator(), g = A.createGain(); o.frequency.setValueAtTime(130, t); o.frequency.exponentialRampToValueAtTime(40, t + .14); g.gain.setValueAtTime(.55, t); g.gain.exponentialRampToValueAtTime(.0001, t + .22); o.connect(g); g.connect(M); o.start(t); o.stop(t + .25); };
    const hit = (t, d, f, v) => { const s = A.createBufferSource(), h = A.createBiquadFilter(), g = A.createGain(); s.buffer = nb; h.type = "highpass"; h.frequency.value = f; g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.0001, t + d); s.connect(h); h.connect(g); g.connect(M); s.start(t); s.stop(t + d + .02); };
    let step = 0, nx = 0, tm = null;
    const run = () => {
      while (nx < A.currentTime + .5) {
        const s = step % 32, ch = CH[(s / 8) | 0];
        if (s % 8 === 0) { ch.forEach(m => tone(m, nx, sp * 8, "triangle", .05)); tone(ch[0] - 24, nx, sp * 4, "sine", .16); }
        if (s % 4 === 0) kick(nx); if (s % 8 === 4) hit(nx, .18, 1800, .18); if (s % 2 === 0) hit(nx, .04, 7000, .06);
        if (s % 8 === 3 || s % 8 === 6) tone(ch[(s * 3) % 4] + 12, nx, .5, "sine", .05);
        nx += sp; step++;
      }
    };
    return {
      on() { A.resume(); nx = A.currentTime + .1; if (!tm) tm = setInterval(run, 150); M.gain.cancelScheduledValues(0); M.gain.linearRampToValueAtTime(.4, A.currentTime + 1.2); },
      off() { M.gain.cancelScheduledValues(0); M.gain.linearRampToValueAtTime(0, A.currentTime + .6); setTimeout(() => { clearInterval(tm); tm = null; A.suspend(); }, 700); }
    };
  }
  const mb = document.createElement("button");
  mb.id = "fxmu"; mb.setAttribute("aria-label", "Música"); mb.innerHTML = '<svg viewBox="0 0 24 24"><path d="M9 18V5l11-2v13M9 18a3 3 0 1 1-3-3 3 3 0 0 1 3 3zm11-2a3 3 0 1 1-3-3 3 3 0 0 1 3 3z"/></svg>';
  document.body.appendChild(mb);
  async function setMusic(v) {
    started = true; mOn = v; LS("sm_music", v ? "1" : "0"); mb.classList.toggle("on", v);
    if (!MU) MU = (await hasFile()) ? fileAudio() : synth();
    if (v) MU.on(); else MU.off();
  }
  mb.onclick = () => setMusic(!mOn);
  if (mOn) { mb.classList.add("on"); mOn = false; document.addEventListener("pointerdown", e => { if (started || (e.target.closest && e.target.closest("#fxmu"))) return; setMusic(true); }); }
  document.addEventListener("visibilitychange", () => { if (MU && mOn) { if (document.hidden) MU.off(); else MU.on(); } });

  /* selector de intro en «Sistema en línea» */
  { const s = $(".side .sys");
    if (s && !s.querySelector("#fxsel2")) {
      const d = document.createElement("div"); d.id = "fxsel2"; d.style.marginTop = "6px";
      d.innerHTML = '<span class="chipx">Intro</span>' + [["classic", "clásica"], ["3d", "logo 3D"], ["claqueta", "claqueta"], ["none", "ninguna"]].map(([l, t]) => `<span class="chipx fxo${H.dataset.intro === l ? " on" : ""}" data-i="${l}">${t}</span>`).join("");
      s.appendChild(d);
      d.onclick = e => { const l = e.target.dataset && e.target.dataset.i; if (!l) return; LS("sm_intro", l); H.dataset.intro = l; d.querySelectorAll(".fxo").forEach(c => c.classList.toggle("on", c.dataset.i === l)); if (l !== "none") replayIntro(); };
    } }

})();
