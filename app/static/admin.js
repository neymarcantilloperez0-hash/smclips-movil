/* SmClips · panel Admin (Ajustes → botón «Admin»).
   Pide la contraseña que pusiste en el servidor (SMCLIPS_ADMIN_PASS) y deja: ver quién está conectado y qué hace,
   crear/revocar keys, mandar avisos y subir la APK. También manda un «latido» para saber quién está conectado.
   Si algo falla aquí, el resto de la app sigue igual. */
(function () {
  "use strict";

  /* ---------------- latido: avisa al servidor en qué pantalla estás ---------------- */
  function beat() {
    if (document.hidden) return;
    try { fetch("/api/presence", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ view: location.hash || "" }), keepalive: true }).catch(function () {}); } catch (e) {}
  }
  setInterval(beat, 20000);
  addEventListener("hashchange", beat);
  document.addEventListener("visibilitychange", function () { if (!document.hidden) beat(); });
  setTimeout(beat, 2500);

  /* ---------------- utilidades ---------------- */
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  async function call(url, method, body) {
    var o = { method: method || "GET", headers: {}, cache: "no-store" };
    if (body instanceof FormData) o.body = body; else if (body !== undefined) { o.headers["Content-Type"] = "application/json"; o.body = JSON.stringify(body); }
    var r = await fetch(url, o), d = {};
    try { d = await r.json(); } catch (e) {}
    return { status: r.status, ok: r.ok, d: d };
  }
  function ago(ts) {
    if (!ts) return "nunca";
    var s = Math.max(0, Date.now() / 1000 - ts);
    if (s < 60) return "hace unos segundos";
    if (s < 3600) return "hace " + Math.floor(s / 60) + " min";
    if (s < 86400) return "hace " + Math.floor(s / 3600) + " h";
    return "hace " + Math.floor(s / 86400) + " d";
  }
  function fdate(ts) { return ts ? new Date(ts * 1000).toLocaleDateString("es-CO", { day: "2-digit", month: "short", year: "numeric" }) : "Sin vencimiento"; }
  function copy(txt, btn) {
    var done = function () { if (btn) { var o = btn.textContent; btn.textContent = "¡Copiado!"; setTimeout(function () { btn.textContent = o; }, 1200); } };
    try { navigator.clipboard.writeText(txt).then(done, function () { fallback(); }); } catch (e) { fallback(); }
    function fallback() { var t = document.createElement("textarea"); t.value = txt; document.body.appendChild(t); t.select(); try { document.execCommand("copy"); } catch (e) {} t.remove(); done(); }
  }

  /* ---------------- estilos ---------------- */
  var st = document.createElement("style");
  st.textContent =
    "#adm{position:fixed;inset:0;z-index:9500;background:var(--bg,#070a14);color:var(--tx,#fff);overflow-y:auto;-webkit-overflow-scrolling:touch;padding:calc(env(safe-area-inset-top,0px) + 14px) 14px calc(env(safe-area-inset-bottom,0px) + 30px)}" +
    "#adm .aw{max-width:680px;margin:0 auto}" +
    "#adm .ah{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px}" +
    "#adm h1{font-size:21px;margin:0}#adm .sb{color:var(--tx3,#8590ad);font-size:13px;margin:2px 0 0}" +
    "#adm .ab{background:var(--card2,#131a30);border:1px solid var(--line,#1f2845);color:var(--tx,#fff);border-radius:10px;padding:9px 13px;font-size:13px;font-weight:600}" +
    "#adm .ab.pri{background:var(--ac,#2f9bff);border-color:var(--ac,#2f9bff);color:#04101f;font-weight:800}" +
    "#adm .ab.bad{background:#3a1d22;border-color:#5a2a31;color:#ff8f8f}" +
    "#adm .ab:disabled{opacity:.5}" +
    "#adm .tabs{display:flex;gap:6px;margin:14px 0;overflow-x:auto}" +
    "#adm .tabs button{flex:1 0 auto;padding:10px 14px;border-radius:999px;background:var(--card,#0e1325);border:1px solid var(--line,#1f2845);color:var(--tx2,#b9c1d9);font-weight:700;font-size:13px;white-space:nowrap}" +
    "#adm .tabs button.on{background:var(--ac,#2f9bff);border-color:var(--ac,#2f9bff);color:#04101f}" +
    "#adm .ac{background:var(--card,#0e1325);border:1px solid var(--line,#1f2845);border-radius:16px;padding:16px;margin-bottom:12px}" +
    "#adm .lb{display:block;font-size:11px;font-weight:800;letter-spacing:.5px;text-transform:uppercase;color:var(--tx3,#8590ad);margin:0 0 7px}" +
    "#adm input,#adm select,#adm textarea{width:100%;background:var(--inp,#0a0e1b);border:1px solid var(--line2,#2a3659);border-radius:10px;color:var(--tx,#fff);padding:12px;font-size:15px;outline:none;margin-bottom:10px;font-family:inherit}" +
    "#adm input:focus,#adm select:focus,#adm textarea:focus{border-color:var(--ac,#2f9bff)}" +
    "#adm .row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}#adm .ah .row{flex-wrap:nowrap}" +
    "#adm .msg{font-size:13px;min-height:16px;margin-top:6px}#adm .msg.e{color:var(--bad,#ff6b6b)}#adm .msg.o{color:var(--ok,#3ddc84)}" +
    "#adm .us{padding:14px 0;border-bottom:1px solid var(--line,#1f2845)}#adm .us:last-child{border:0;padding-bottom:0}#adm .us:first-child{padding-top:0}" +
    "#adm .ut{display:flex;align-items:center;gap:9px}#adm .ut b{font-size:16px;flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis}" +
    "#adm .dot{width:10px;height:10px;border-radius:50%;background:#59627d;flex:none}#adm .dot.on{background:var(--ok,#3ddc84);box-shadow:0 0 0 4px #3ddc8426}" +
    "#adm .mt{color:var(--tx3,#8590ad);font-size:12.5px;margin-top:3px;line-height:1.45}" +
    "#adm .tk{margin-top:9px;background:var(--card2,#131a30);border-radius:10px;padding:9px 11px;font-size:13px}" +
    "#adm .bar{height:6px;border-radius:9px;background:#ffffff14;margin-top:7px;overflow:hidden}#adm .bar i{display:block;height:100%;background:var(--ac,#2f9bff);border-radius:9px;transition:width .4s}" +
    "#adm .bg{font-size:11px;font-weight:800;padding:2px 8px;border-radius:999px;margin-left:4px}#adm .bg.ok{background:#14301f;color:var(--ok,#3ddc84)}#adm .bg.no{background:#3a1d22;color:#ff8f8f}" +
    "#adm .kk{font-family:ui-monospace,Menlo,monospace;color:var(--ac,#2f9bff);font-size:14px;letter-spacing:.5px;word-break:break-all;margin-top:4px}" +
    "#adm .nk{background:#0c1c14;border:1px solid #1d4a34;border-radius:12px;padding:14px;margin-top:6px}" +
    "#adm .nk .kk{font-size:19px;color:#7ff0b8}" +
    "#adm .warn{background:#2a2410;border:1px solid #5a4a14;color:#f3d77a;border-radius:12px;padding:12px;font-size:13px;line-height:1.45;margin-bottom:12px}" +
    "#adm .lg{display:flex;align-items:center;justify-content:center;min-height:70vh}#adm .lg .ac{width:min(380px,100%);text-align:center}" +
    "#adm .big{font-size:26px;font-weight:800}";
  document.head.appendChild(st);

  /* ---------------- panel ---------------- */
  var root = null, timer = null, tab = "users";

  function close() { if (timer) { clearInterval(timer); timer = null; } if (root) { root.remove(); root = null; } document.body.style.overflow = ""; }

  function shell(inner) {
    root.innerHTML = '<div class="aw">' + inner + "</div>";
    var x = root.querySelector("[data-x]"); if (x) x.onclick = close;
  }

  function loginView(note) {
    if (timer) { clearInterval(timer); timer = null; }
    shell('<div class="ah"><div></div><button class="ab" data-x>Cerrar</button></div>' +
      '<div class="lg"><form class="ac" id="a_f"><div class="big">🔒 Admin</div><div class="sb" style="margin:6px 0 16px">Escribe la contraseña de administrador del servidor</div>' +
      '<input type="password" id="a_p" placeholder="Contraseña de admin" autocomplete="off" autofocus>' +
      '<button class="ab pri" style="width:100%;padding:13px" id="a_go" type="submit">Entrar</button><div class="msg e" id="a_e">' + esc(note || "") + "</div></form></div>");
    var f = root.querySelector("#a_f"), e = root.querySelector("#a_e"), go = root.querySelector("#a_go");
    f.onsubmit = async function (ev) {
      ev.preventDefault(); e.textContent = ""; go.disabled = true;
      try {
        var r = await call("/api/admin/login", "POST", { pass: root.querySelector("#a_p").value });
        if (r.ok && r.d.ok) { panelView(); return; }
        e.textContent = r.d.error || "No se pudo entrar";
      } catch (x) { e.textContent = "No se pudo conectar con el servidor"; }
      go.disabled = false;
    };
  }

  function panelView() {
    shell('<div class="ah"><div><h1>Admin</h1><div class="sb">Usuarios, keys, avisos y la APK</div></div><div class="row"><button class="ab" id="a_out">Salir</button><button class="ab" data-x>Cerrar</button></div></div>' +
      '<div class="tabs" id="a_tabs">' + [["users", "👥 Usuarios"], ["keys", "🔑 Keys"], ["msg", "📣 Aviso"], ["apk", "📲 APK"]].map(function (t) { return '<button data-t="' + t[0] + '">' + t[1] + "</button>"; }).join("") + '</div><div id="a_body"></div>');
    root.querySelector("#a_out").onclick = async function () { try { await call("/api/admin/logout", "POST"); } catch (e) {} loginView(); };
    root.querySelectorAll("[data-t]").forEach(function (b) { b.onclick = function () { tab = b.dataset.t; show(); }; });
    show();
  }

  function show() {
    if (timer) { clearInterval(timer); timer = null; }
    root.querySelectorAll("[data-t]").forEach(function (b) { b.classList.toggle("on", b.dataset.t === tab); });
    var body = root.querySelector("#a_body");
    ({ users: usersTab, keys: keysTab, msg: msgTab, apk: apkTab })[tab](body);
  }

  function unauth() { loginView("Tu sesión de admin venció. Vuelve a entrar."); }

  /* ----- Usuarios ----- */
  function usersTab(body) {
    body.innerHTML = '<div class="ac"><span class="lb">Ahora mismo</span><div class="big" id="u_n">…</div><div class="sb">personas conectadas · se actualiza solo cada 5 segundos</div></div><div id="u_w"></div><div class="ac"><div id="u_l">Cargando…</div></div>';
    var load = async function () {
      if (!root || tab !== "users") return;
      try {
        var r = await call("/api/admin/users");
        if (r.status === 401) { unauth(); return; }
        var us = r.d.users || [];
        body.querySelector("#u_n").textContent = (r.d.online || 0) + " conectada(s)";
        body.querySelector("#u_w").innerHTML = r.d.required ? "" : '<div class="warn">Todavía no hay ninguna key creada, así que <b>cualquiera que tenga el link puede entrar</b>. Crea la primera en la pestaña 🔑 Keys.</div>';
        body.querySelector("#u_l").innerHTML = us.length ? us.map(function (u) {
          var bad = u.revoked ? '<span class="bg no">Revocada</span>' : u.expired ? '<span class="bg no">Vencida</span>' : "";
          var det = u.online ? (u.screen ? esc(u.screen) : "Conectada") : (u.last_seen ? "Última vez " + ago(u.last_seen) : "Todavía no ha entrado");
          var tasks = (u.doing || []).map(function (t) {
            return '<div class="tk">' + (t.t === "analisis" ? "🔍 " : "🎬 ") + esc(t.text) + " · <b>" + t.pct + "%</b>" + (t.stage ? '<span class="mt"> · ' + esc(t.stage) + "</span>" : "") + '<div class="bar"><i style="width:' + Math.max(2, Math.min(100, t.pct)) + '%"></i></div></div>';
          }).join("");
          return '<div class="us"><div class="ut"><span class="dot ' + (u.online ? "on" : "") + '"></span><b>' + esc(u.name) + "</b>" + bad + '</div><div class="mt">' + det + (u.kind === "key" ? " · " + u.clips + " clips hechos · " + u.analyses + " streams" : "") + "</div>" + (tasks || (u.online ? '<div class="mt">Sin nada en proceso</div>' : "")) + "</div>";
        }).join("") : '<div class="sb">Aún no hay usuarios. Cuando crees keys y la gente entre, aparecen aquí.</div>';
      } catch (e) { body.querySelector("#u_l").textContent = "No se pudo cargar. Reintentando…"; }
    };
    load(); timer = setInterval(load, 5000);
  }

  /* ----- Keys ----- */
  function keysTab(body) {
    body.innerHTML = '<div class="ac"><span class="lb">Nueva key</span><input id="k_n" placeholder="Nombre del streamer o cliente" maxlength="60">' +
      '<select id="k_d"><option value="7">7 días</option><option value="30" selected>30 días</option><option value="90">90 días</option><option value="365">1 año</option><option value="0">Sin vencimiento</option></select>' +
      '<button class="ab pri" id="k_go" style="width:100%;padding:13px">Crear key</button><div class="msg e" id="k_e"></div><div id="k_new"></div></div>' +
      '<div class="ac"><span class="lb">Keys creadas</span><div id="k_l">Cargando…</div></div>';
    var list = async function () {
      var r = await call("/api/admin/keys");
      if (r.status === 401) { unauth(); return; }
      var rows = Object.entries(r.d.keys || {}), now = Date.now() / 1000, box = body.querySelector("#k_l");
      if (!box) return;
      box.innerHTML = rows.length ? rows.map(function (p) {
        var id = p[0], k = p[1], exp = k.expires && now > k.expires;
        var bd = k.revoked ? '<span class="bg no">Revocada</span>' : exp ? '<span class="bg no">Vencida</span>' : '<span class="bg ok">Activa</span>';
        return '<div class="us"><div class="ut"><b>' + esc(k.name || "(sin nombre)") + "</b>" + bd + '</div><div class="kk" data-cp="' + esc(k.key) + '">' + esc(k.key) + '</div><div class="mt">Vence: ' + fdate(k.expires) + " · " + (k.clips || 0) + " clips · " + (k.analyses || 0) + " streams · visto " + ago(k.last_seen) + "</div>" +
          '<div class="row" style="margin-top:10px"><button class="ab" data-cpb="' + esc(k.key) + '">Copiar key</button><button class="ab" data-ren="' + id + '">+30 días</button><button class="ab" data-nm="' + id + '">Renombrar</button>' +
          (k.revoked ? '<button class="ab" data-un="' + id + '">Reactivar</button>' : '<button class="ab" data-rv="' + id + '">Revocar</button>') + '<button class="ab bad" data-del="' + id + '">Borrar</button></div></div>';
      }).join("") : '<div class="sb">Todavía no has creado ninguna key.</div>';
      box.querySelectorAll("[data-cpb]").forEach(function (b) { b.onclick = function () { copy(b.dataset.cpb, b); }; });
      box.querySelectorAll("[data-rv]").forEach(function (b) { b.onclick = async function () { await call("/api/admin/keys/" + b.dataset.rv, "POST", { revoked: true }); list(); }; });
      box.querySelectorAll("[data-un]").forEach(function (b) { b.onclick = async function () { await call("/api/admin/keys/" + b.dataset.un, "POST", { revoked: false }); list(); }; });
      box.querySelectorAll("[data-ren]").forEach(function (b) { b.onclick = async function () { await call("/api/admin/keys/" + b.dataset.ren, "POST", { days: 30, revoked: false }); list(); }; });
      box.querySelectorAll("[data-nm]").forEach(function (b) { b.onclick = async function () { var n = prompt("Nuevo nombre:"); if (n && n.trim()) { await call("/api/admin/keys/" + b.dataset.nm, "POST", { name: n.trim() }); list(); } }; });
      box.querySelectorAll("[data-del]").forEach(function (b) { b.onclick = async function () { if (confirm("¿Borrar esta key para siempre? Quien la use perderá el acceso.")) { await call("/api/admin/keys/" + b.dataset.del, "DELETE"); list(); } }; });
    };
    body.querySelector("#k_go").onclick = async function () {
      var n = body.querySelector("#k_n").value.trim(), e = body.querySelector("#k_e"), nk = body.querySelector("#k_new"); e.textContent = "";
      if (!n) { e.textContent = "Ponle un nombre."; return; }
      var r = await call("/api/admin/keys", "POST", { name: n, days: +body.querySelector("#k_d").value });
      if (r.status === 401) { unauth(); return; }
      if (!r.d.ok) { e.textContent = r.d.error || "Algo falló"; return; }
      nk.innerHTML = '<div class="nk"><span class="lb">Key de ' + esc(n) + '</span><div class="kk">' + esc(r.d.key) + '</div><button class="ab pri" style="margin-top:10px" id="k_cp">Copiar key</button></div>';
      nk.querySelector("#k_cp").onclick = function (ev) { copy(r.d.key, ev.target); };
      body.querySelector("#k_n").value = ""; list();
    };
    list();
  }

  /* ----- Aviso ----- */
  function msgTab(body) {
    body.innerHTML = '<div class="ac"><span class="lb">Mensaje para todos los usuarios</span><textarea id="m_t" rows="4" placeholder="Ej: Hay actualización nueva, descárgala aquí: …"></textarea>' +
      '<div class="row"><button class="ab pri" id="m_go">Enviar aviso</button><button class="ab" id="m_cl">Quitar aviso actual</button></div><div class="msg o" id="m_o"></div>' +
      '<div class="sb" style="margin-top:8px">Les sale un cartelito abajo (se puede cerrar y no se repite).</div></div>';
    var o = body.querySelector("#m_o");
    body.querySelector("#m_go").onclick = async function () {
      var t = body.querySelector("#m_t").value.trim(); if (!t) return;
      var r = await call("/api/admin/message", "POST", { text: t });
      if (r.status === 401) { unauth(); return; }
      o.textContent = r.ok ? "Aviso enviado." : (r.d.error || "Error"); if (r.ok) body.querySelector("#m_t").value = "";
    };
    body.querySelector("#m_cl").onclick = async function () { var r = await call("/api/admin/message", "DELETE"); if (r.status === 401) { unauth(); return; } o.textContent = "Aviso quitado."; };
  }

  /* ----- APK ----- */
  function apkTab(body) {
    var base = location.origin, link = base + "/download/app-latest.apk";
    body.innerHTML = '<div class="ac"><span class="lb">Dirección de tu servidor (dásela a tus usuarios)</span><div class="kk" id="p_u">' + esc(base) + '</div><button class="ab" id="p_ucp" style="margin-top:10px">Copiar dirección</button><div class="sb" style="margin-top:8px">Con el túnel gratis de Cloudflare esta dirección cambia cada vez que reinicias con «smclipsm publicar».</div></div>' +'<div class="ac"><span class="lb">APK actual</span><div class="mt" id="p_i" style="font-size:14px">Cargando…</div></div>' +
      '<div class="ac"><span class="lb">Subir APK nueva</span><input type="file" id="p_f" accept=".apk"><button class="ab pri" id="p_go" style="width:100%;padding:13px">Subir APK</button><div class="msg o" id="p_o"></div></div>' +
      '<div class="ac"><span class="lb">Link de descarga para tus usuarios</span><div class="kk">' + esc(link) + '</div><button class="ab" id="p_cp" style="margin-top:10px">Copiar link</button></div>';
    body.querySelector("#p_cp").onclick = function (e) { copy(link, e.target); };
    body.querySelector("#p_ucp").onclick = function (e) { copy(body.querySelector("#p_u").textContent, e.target); };
    call("/api/admin/tunnel").then(function (r) {
      if (r.ok && r.d.url) { base = r.d.url; link = base + "/download/app-latest.apk"; body.querySelector("#p_u").textContent = base; var kk = body.querySelectorAll(".kk"); kk[kk.length - 1].textContent = link; }
    }).catch(function () {});
    var info = async function () {
      var r = await call("/api/admin/apk"); if (r.status === 401) { unauth(); return; }
      var a = r.d.apk; body.querySelector("#p_i").textContent = a ? a.name + " · subida el " + fdate(a.uploaded) : "Todavía no has subido ninguna.";
    };
    body.querySelector("#p_go").onclick = async function () {
      var f = body.querySelector("#p_f").files[0], o = body.querySelector("#p_o");
      if (!f) { o.className = "msg e"; o.textContent = "Elige un archivo .apk primero."; return; }
      var fd = new FormData(); fd.append("file", f); o.className = "msg o"; o.textContent = "Subiendo…";
      try { var r = await call("/api/admin/apk", "POST", fd); if (r.status === 401) { unauth(); return; } o.className = "msg " + (r.ok ? "o" : "e"); o.textContent = r.ok ? "Listo: ya se puede descargar." : (r.d.error || "Error al subir"); info(); }
      catch (e) { o.className = "msg e"; o.textContent = "Error al subir"; }
    };
    info();
  }

  /* ---------------- abrir ---------------- */
  window.SMX_ADMIN = async function () {
    if (root) return;
    root = document.createElement("div"); root.id = "adm"; document.body.appendChild(root); document.body.style.overflow = "hidden";
    shell('<div class="sb" style="padding:40px 0;text-align:center">Abriendo…</div>');
    try {
      var r = await call("/api/admin/ping");
      if (r.ok) { panelView(); return; }
      loginView(r.d && r.d.configured === false ? "Todavía no hay contraseña de admin. En Termux escribe: smclipsm admin  (y luego smclipsm publicar)." : "");
    } catch (e) { loginView("No se pudo conectar con el servidor."); }
  };
})();
