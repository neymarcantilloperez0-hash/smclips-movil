/* SmClips v4.12 · música del panel: tus propias canciones, lo-fi de la app o Spotify.
   La música se pausa sola cuando reproduces un clip (con sonido) y vuelve cuando el clip se pausa o termina. */
(function () {
  "use strict";
  const $ = s => document.querySelector(s);
  const LS = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) {} return null; };
  const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const note = (t, x) => { try { window.smDetected && window.smDetected(t, x); } catch (e) {} };
  const I = {
    note: '<svg viewBox="0 0 24 24"><path d="M9 18V5l11-2v13M9 18a3 3 0 1 1-3-3 3 3 0 0 1 3 3zm11-2a3 3 0 1 1-3-3 3 3 0 0 1 3 3z"/></svg>',
    play: '<svg viewBox="0 0 24 24"><path d="M7 4l13 8-13 8z"/></svg>', pause: '<svg viewBox="0 0 24 24"><path d="M7 4v16M17 4v16"/></svg>',
    next: '<svg viewBox="0 0 24 24"><path d="M5 4l10 8-10 8zM19 4v16"/></svg>', prev: '<svg viewBox="0 0 24 24"><path d="M19 4L9 12l10 8zM5 4v16"/></svg>',
    shuf: '<svg viewBox="0 0 24 24"><path d="M3 7h4l10 10h4M3 17h4l3-3M14 10l3-3h4M18 4l3 3-3 3M18 14l3 3-3 3"/></svg>', x: '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>'
  };

  let S = { src: "files", vol: 0.6, shuffle: false, idx: 0, on: false, spot: "", yt: "" };
  try { S = Object.assign(S, JSON.parse(LS("sm_mus2") || "{}")); } catch (e) {}
  const save = () => LS("sm_mus2", JSON.stringify(S));
  let tracks = [], ducked = false, SY = null, spotCtl = null, spotPaused = true, spotReady = false, ytPlayer = null, ytPlaying = false;
  const A = new Audio(); A.preload = "auto"; A.volume = S.vol;

  /* ---------- estado de reproducción por fuente ---------- */
  const playing = () => S.src === "files" ? !A.paused : S.src === "synth" ? !!(SY && SY.playing) : S.src === "spotify" ? !spotPaused : S.src === "youtube" ? ytPlaying : false;
  function fade(to, ms) {
    const from = A.volume, t0 = performance.now();
    (function f(t) { const k = Math.min(1, (t - t0) / ms); A.volume = from + (to - from) * k; if (k < 1) requestAnimationFrame(f); })(t0);
  }
  function startCur() {
    if (S.src === "files") {
      if (!tracks.length) { note("Aún no tienes canciones", "Agrégalas en el botón de música"); return; }
      if (!A.src || A.dataset.id !== tracks[S.idx % tracks.length].id) setTrack(S.idx);
      A.volume = 0; A.play().then(() => fade(S.vol, 500)).catch(() => {});
    } else if (S.src === "synth" && typeof window.smSynth === "function") {
      if (!SY) { SY = window.smSynth(); SY.playing = false; }
      SY.on(); SY.playing = true;
    } else if (S.src === "spotify" && spotCtl) { spotCtl.resume ? spotCtl.resume() : spotCtl.togglePlay(); }
    else if (S.src === "youtube" && ytPlayer && ytPlayer.playVideo) { ytPlayer.playVideo(); }
    paint();
  }
  function stopCur(soft) {
    if (S.src === "files") { if (soft) { fade(0, 250); setTimeout(() => A.pause(), 260); } else A.pause(); }
    else if (S.src === "synth" && SY) { SY.off(); SY.playing = false; }
    else if (S.src === "spotify" && spotCtl) { spotCtl.pause(); }
    else if (S.src === "youtube" && ytPlayer && ytPlayer.pauseVideo) { ytPlayer.pauseVideo(); }
    paint();
  }
  function toggle() { if (playing()) { S.on = false; stopCur(false); } else { S.on = true; startCur(); } save(); }
  function setTrack(i) {
    if (!tracks.length) return; S.idx = ((i % tracks.length) + tracks.length) % tracks.length; const t = tracks[S.idx];
    A.src = "/jukebox/" + encodeURIComponent(t.id); A.dataset.id = t.id; save(); media(t); paint();
  }
  function next(dir) {
    if (!tracks.length) return;
    const n = S.shuffle && tracks.length > 1 ? (S.idx + 1 + Math.floor(Math.random() * (tracks.length - 1))) : S.idx + (dir || 1);
    setTrack(n); if (S.on) { A.volume = S.vol; A.play().catch(() => {}); }
  }
  A.addEventListener("ended", () => next(1));
  A.addEventListener("play", paint); A.addEventListener("pause", paint);
  function media(t) {
    try {
      if (!("mediaSession" in navigator)) return;
      navigator.mediaSession.metadata = new MediaMetadata({ title: t.name, artist: "SmClips", album: "Tu música" });
      navigator.mediaSession.setActionHandler("play", () => { S.on = true; startCur(); });
      navigator.mediaSession.setActionHandler("pause", () => { S.on = false; stopCur(false); });
      navigator.mediaSession.setActionHandler("nexttrack", () => next(1));
      navigator.mediaSession.setActionHandler("previoustrack", () => next(-1));
    } catch (e) {}
  }

  /* ---------- pausa automática cuando suena un clip ---------- */
  const vids = new Set();
  const isClip = v => v instanceof HTMLVideoElement && !v.muted && v.volume > 0;
  function duck() { if (ducked || !S.on || !playing()) return; ducked = true; stopCur(true); }
  function unduck() { if (!ducked) return; ducked = false; if (S.on) startCur(); }
  document.addEventListener("play", e => { if (isClip(e.target)) { vids.add(e.target); duck(); } }, true);
  document.addEventListener("playing", e => { if (isClip(e.target)) { vids.add(e.target); duck(); } }, true);
  const gone = e => { if (!(e.target instanceof HTMLVideoElement)) return; if (vids.delete(e.target) && !vids.size) setTimeout(() => { if (!vids.size) unduck(); }, 400); };
  ["pause", "ended", "emptied", "abort", "error"].forEach(ev => document.addEventListener(ev, gone, true));
  document.addEventListener("volumechange", e => { const v = e.target; if (!(v instanceof HTMLVideoElement)) return; if (!v.paused && isClip(v)) { vids.add(v); duck(); } else gone(e); }, true);

  /* ---------- canciones del servidor ---------- */
  async function loadTracks() {
    try { tracks = (await (await fetch("/api/jukebox")).json()).tracks || []; } catch (e) { tracks = []; }
    if (S.idx >= tracks.length) S.idx = 0;
    if (S.src === "files" && tracks.length && !A.src) { A.src = "/jukebox/" + encodeURIComponent(tracks[S.idx].id); A.dataset.id = tracks[S.idx].id; media(tracks[S.idx]); }
    paint();
  }
  async function upload(files) {
    if (!files || !files.length) return; const fd = new FormData(); [...files].forEach(f => fd.append("files", f));
    const st = $("#mpst"); if (st) st.textContent = "Subiendo " + files.length + " archivo(s)…";
    try { const r = await fetch("/api/jukebox", { method: "POST", body: fd }); const j = await r.json(); if (!r.ok) throw new Error(j.error || "Error"); tracks = j.tracks || []; note("Música agregada", (j.added || 0) + " canción(es) nuevas"); }
    catch (e) { note("No se pudo subir la música", String(e.message || e)); }
    paint();
  }
  async function del(id) { try { tracks = (await (await fetch("/api/jukebox/delete", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id }) })).json()).tracks || []; if (S.idx >= tracks.length) S.idx = 0; if (!tracks.length) { A.pause(); A.removeAttribute("src"); A.dataset.id = ""; } else if (A.dataset.id === id) setTrack(S.idx); } catch (e) {} paint(); }

  /* ---------- Spotify (reproductor incrustado; hay que tener sesión iniciada en el navegador) ---------- */
  function spotUri(u) { const m = String(u).match(/open\.spotify\.com\/(?:intl-[a-z]+\/)?(playlist|album|track|artist|show|episode)\/([A-Za-z0-9]+)/) || String(u).match(/^spotify:(playlist|album|track|artist|show|episode):([A-Za-z0-9]+)/); return m ? "spotify:" + m[1] + ":" + m[2] : ""; }
  function spotLoad() {
    const uri = spotUri(S.spot), host = $("#mpspot"); if (!host) return;
    if (!uri) { host.innerHTML = ""; return; }
    host.innerHTML = '<div id="mpspi"></div>';
    const make = api => api.createController($("#mpspi"), { uri, width: "100%", height: 152 }, c => {
      spotCtl = c; spotReady = true; c.addListener("playback_update", e => { spotPaused = !!(e.data && e.data.isPaused); paint(); });
    });
    if (window.SpotifyIframeApi) make(window.SpotifyIframeApi);
    else {
      window.onSpotifyIframeApiReady = api => { window.SpotifyIframeApi = api; make(api); };
      if (!document.getElementById("mpspjs")) { const s = document.createElement("script"); s.id = "mpspjs"; s.src = "https://open.spotify.com/embed/iframe-api/v1"; s.async = true; s.onerror = () => note("No pude cargar Spotify", "Revisa tu internet"); document.head.appendChild(s); }
    }
  }

  /* ---------- YouTube: canciones completas (playlists de YouTube y de YouTube Music) ---------- */
  function ytParse(u) {
    u = String(u || "").trim(); let m = u.match(/[?&]list=([A-Za-z0-9_-]+)/); if (m) return { list: m[1] };
    m = u.match(/(?:youtu\.be\/|[?&]v=|\/embed\/|\/shorts\/)([A-Za-z0-9_-]{11})/); return m ? { id: m[1] } : null;
  }
  function ytLoad() {
    const o = ytParse(S.yt), host = $("#mpyt"); if (!host) return;
    if (!o) { host.innerHTML = ""; return; }
    host.innerHTML = '<div id="mpyti"></div>';
    const mk = () => { try { ytPlayer = new window.YT.Player("mpyti", { width: "100%", height: "220", videoId: o.id, playerVars: Object.assign({ playsinline: 1, rel: 0 }, o.list ? { listType: "playlist", list: o.list } : {}), events: { onStateChange: e => { ytPlaying = e.data === 1; paint(); } } }); } catch (e) {} };
    if (window.YT && window.YT.Player) mk();
    else { window.onYouTubeIframeAPIReady = mk; if (!document.getElementById("mpytjs")) { const s = document.createElement("script"); s.id = "mpytjs"; s.src = "https://www.youtube.com/iframe_api"; s.async = true; s.onerror = () => note("No pude cargar YouTube", "Revisa tu internet"); document.head.appendChild(s); } }
  }

  /* ---------- panel ---------- */
  let panel = null;
  function build() {
    if (panel) return panel;
    panel = document.createElement("div"); panel.id = "fxmp"; panel.hidden = true;
    panel.innerHTML = `<div class="mpbk" data-a="x"></div><div class="mpsh"><div class="mphd"><b>Música</b><button data-a="x" class="mpx">${I.x}</button></div>
      <div class="mpsrc"><button data-s="files">Mis canciones</button><button data-s="synth">Lo-fi de la app</button><button data-s="spotify">Spotify</button><button data-s="youtube">YouTube</button></div>
      <div id="mpbody"></div><p class="mpnote">La música se pausa sola cuando reproduces un clip y vuelve cuando el clip termina o lo pausas.</p></div>`;
    document.body.appendChild(panel);
    panel.addEventListener("click", e => {
      const b = e.target.closest("[data-a],[data-s],[data-t],[data-d]"); if (!b) return;
      if (b.dataset.s) { if (b.dataset.s !== S.src) { if (playing()) stopCur(false); S.src = b.dataset.s; save(); } paint(); return; }
      if (b.dataset.t) { S.on = true; setTrack(+b.dataset.t); A.volume = S.vol; A.play().catch(() => {}); save(); return; }
      if (b.dataset.d) { del(b.dataset.d); return; }
      const a = b.dataset.a;
      if (a === "x") panel.hidden = true; else if (a === "tg") toggle(); else if (a === "nx") next(1); else if (a === "pv") next(-1);
      else if (a === "sh") { S.shuffle = !S.shuffle; save(); paint(); } else if (a === "add") $("#mpfile").click();
      else if (a === "sp") { S.spot = ($("#mpsin").value || "").trim(); if (!spotUri(S.spot)) { note("Ese link no es de Spotify", "Pega un link de playlist, álbum o canción"); return; } save(); spotLoad(); }
      else if (a === "yt") { S.yt = ($("#mpyin").value || "").trim(); if (!ytParse(S.yt)) { note("Ese link no es de YouTube", "Pega el link de una playlist o de un video"); return; } save(); ytLoad(); }
    });
    panel.addEventListener("input", e => { if (e.target.id === "mpvol") { S.vol = +e.target.value; if (!ducked) A.volume = S.vol; save(); } });
    panel.addEventListener("change", e => { if (e.target.id === "mpfile") { upload(e.target.files); e.target.value = ""; } });
    return panel;
  }
  function paint() {
    const mb = $("#fxmu"); if (mb) { mb.classList.toggle("on", playing()); }
    const s2 = $("#fxmu2s"); if (s2) { const cur = S.src === "files" && tracks.length ? tracks[S.idx % tracks.length].name : ""; s2.textContent = playing() ? "Sonando" + (cur ? ": " + cur : "") : "Tus canciones, lo-fi, Spotify o YouTube mientras trabajas."; }
    if (!panel || panel.hidden) return;
    panel.querySelectorAll(".mpsrc button").forEach(b => b.classList.toggle("on", b.dataset.s === S.src));
    const body = $("#mpbody"); let h = "";
    const ctl = `<div class="mpctl"><button data-a="pv">${I.prev}</button><button class="mpbig" data-a="tg">${playing() ? I.pause : I.play}</button><button data-a="nx">${I.next}</button><button data-a="sh" class="${S.shuffle ? "on" : ""}">${I.shuf}</button></div>`;
    if (S.src === "files") {
      const cur = tracks[S.idx % (tracks.length || 1)];
      h = `<div class="mpnow">${cur ? esc(cur.name) : "Sin canciones todavía"}</div>${tracks.length ? ctl : ""}
        <label class="mpv">Volumen<input id="mpvol" type="range" min="0" max="1" step="0.05" value="${S.vol}"></label>
        <div class="mplist">${tracks.map((t, i) => `<div class="mprow${i === S.idx ? " cur" : ""}"><button data-t="${i}">${esc(t.name)}</button><button class="mpdel" data-d="${esc(t.id)}" aria-label="Quitar">${I.x}</button></div>`).join("")}</div>
        <button class="btn" data-a="add">Agregar canciones</button><input id="mpfile" type="file" accept="audio/*,.mp3,.m4a,.aac,.ogg,.opus,.wav,.flac" multiple hidden><div id="mpst" class="mpnote"></div>`;
    } else if (S.src === "synth") h = `<div class="mpnow">Lo-fi de la app</div>${ctl}`;
    else if (S.src === "youtube") h = `<div class="mpnow">YouTube</div><div class="mpsp"><input id="mpyin" placeholder="Pega el link de tu playlist o video de YouTube" value="${esc(S.yt)}"><button class="btn" data-a="yt">Cargar</button></div><div id="mpyt"></div><p class="mpnote">Suena cada canción completa (puede traer anuncios). Sirve con playlists de YouTube y de YouTube Music. Toca play dentro del reproductor.</p>`;
    else h = `<div class="mpnow">Spotify</div><div class="mpsp"><input id="mpsin" placeholder="Pega el link de tu playlist, álbum o canción" value="${esc(S.spot)}"><button class="btn" data-a="sp">Cargar</button></div>
        <div id="mpspot"></div><p class="mpnote">Para oír las canciones completas, Spotify exige tener la sesión iniciada en este navegador con una cuenta Premium; si no, solo da fragmentos de 30 segundos. Toca play dentro del reproductor.</p><a class="btn sec" href="https://accounts.spotify.com/login" target="_blank" rel="noopener">Iniciar sesión en Spotify</a>`;
    if (body._h !== h) { body._h = h; const keep = ["#mpsin", "#mpyin"].some(q => $(q) && document.activeElement === $(q)); if (!keep) { body.innerHTML = h; if (S.src === "spotify") setTimeout(spotLoad, 0); else if (S.src === "youtube") setTimeout(ytLoad, 0); } }
  }
  function openPanel() { build(); panel.hidden = false; paint(); loadTracks(); }

  /* ---------- botón de música: v4.14 ya no flota; vive en el encabezado del inicio y en Cuenta → Música ---------- */
  function hook() {
    const mb = $("#fxmu"); if (mb) { mb.innerHTML = I.note; mb.setAttribute("aria-label", "Música"); mb.onclick = openPanel; }
    const b2 = $("#fxmu2"); if (b2) b2.onclick = openPanel;
  }
  hook(); loadTracks();
  if (S.on) { const first = e => { if (e.target.closest && e.target.closest("#fxmu,#fxmp")) return; document.removeEventListener("pointerdown", first); if (S.on && !playing() && !ducked) startCur(); }; document.addEventListener("pointerdown", first); }
  document.addEventListener("visibilitychange", () => { if (document.hidden && S.src === "synth" && playing()) stopCur(false); });
  window.smMusic = { open: openPanel, toggle, duck, unduck };
})();
