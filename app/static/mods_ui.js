/* SmClips · panel «✨ Pro» del editor (efectos que vienen de modulos/*.py).
   Se carga solo desde index(): no hace falta tocar index.html. Si algo falla, el editor sigue igual. */
(function () {
  "use strict";
  const q = (s, r) => (r || document).querySelector(s);
  const qa = (s, r) => Array.from((r || document).querySelectorAll(s));
  const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  let CAT = null, loading = null;

  function loadCat() {
    if (CAT) return Promise.resolve(CAT);
    if (!loading) loading = fetch("/api/mods/catalog").then(r => r.json()).then(j => (CAT = j)).catch(() => (loading = null));
    return loading;
  }

  /* --- los efectos viajan con el clip al guardar y al exportar (el editor original no sabe de ellos) --- */
  const _fetch = window.fetch.bind(window);
  window.fetch = function (url, opts) {
    try {
      const u = String((url && url.url) || url);
      if (opts && typeof opts.body === "string" && /\/api\/(export|clips)\//.test(u)) {
        const b = JSON.parse(opts.body);
        if (b && Array.isArray(b.clips)) {
          let ch = false;
          b.clips.forEach(c => {
            const ed = typeof edits !== "undefined" && edits[c.i];
            if (ed && ed.mods) { c.mods = ed.mods; ch = true; }
          });
          if (ch) opts = Object.assign({}, opts, { body: JSON.stringify(b) });
        }
      }
    } catch (e) { /* si algo raro pasa, se envía sin tocar */ }
    return _fetch(url, opts);
  };

  function hook() {
    if (typeof ccxMount !== "function" || ccxMount.__smx) return false;
    const orig = ccxMount;
    window.ccxMount = function (i) {
      const r = orig.apply(this, arguments);
      try { attach(i); } catch (e) { console.error("smx", e); }
      return r;
    };
    window.ccxMount.__smx = true;
    return true;
  }

  let saveT = null;
  function saveSoon(i) {
    clearTimeout(saveT);
    saveT = setTimeout(async () => {
      try {
        const ed = clipEdit(JOB.clips.find(x => x.i === i));
        await _fetch("/api/clips/" + cur, { method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ clips: [{ i, start: ed.start, end: ed.end, mods: ed.mods }] }) });
        const c0 = JOB.clips.find(x => x.i === i); if (c0) c0.mods = JSON.parse(JSON.stringify(ed.mods));
      } catch (e) { /* se guardará igual al exportar */ }
    }, 700);
  }

  function attach(i) {
    const root = q("#ccx"), tb = q("#ccx_tb");
    if (!root || !tb || typeof JOB === "undefined" || !JOB) return;
    const c = JOB.clips.find(x => x.i === i); if (!c) return;
    const ed = clipEdit(c);
    if (!ed.mods) ed.mods = c.mods ? JSON.parse(JSON.stringify(c.mods)) : { fx: [], cap: "" };
    if (!Array.isArray(ed.mods.fx)) ed.mods.fx = [];
    const M = () => ed.mods;
    const dur = () => Math.max(1, (ed.end || 1) - (ed.start || 0));
    const here = () => Math.max(0, Math.min(dur(), (typeof EDT === "number" ? EDT : ed.start) - ed.start));
    let tab = "presets", prevOn = false;

    /* botón en la barra de herramientas (se vuelve a poner si el editor redibuja la barra) */
    const nBadge = () => (M().fx.length + (M().cap ? 1 : 0)) || "";
    const ensureBtn = () => {
      const isMain = !!tb.querySelector("[data-m]");
      let b = tb.querySelector("[data-smx]");
      if (!isMain) { if (b) b.remove(); return; }
      if (!b) {
        b = document.createElement("button"); b.className = "ccx-t"; b.dataset.smx = "1";
        b.addEventListener("click", ev => { ev.stopPropagation(); openSheet(); });
        tb.insertBefore(b, tb.firstChild);
      }
      b.innerHTML = '<i>✨</i><span>Pro</span>' + (nBadge() ? '<b class="smx-n">' + nBadge() + "</b>" : "");
    };
    new MutationObserver(() => { if (!tb.querySelector("[data-smx]") || !tb.querySelector("[data-m]")) ensureBtn(); }).observe(tb, { childList: true });
    ensureBtn();

    /* hoja inferior */
    let sh = q("#smx"); if (sh) sh.remove();
    sh = document.createElement("div"); sh.id = "smx";
    sh.innerHTML = '<div class="smx-h"><b>✨ Efectos Pro</b><span class="smx-cnt" id="smx_cnt"></span><span style="flex:1"></span><button class="smx-x" id="smx_x" aria-label="Cerrar">✓</button></div><div class="smx-tabs" id="smx_tabs"></div><div class="smx-b" id="smx_b"></div>';
    root.appendChild(sh);
    q("#smx_x", sh).onclick = () => { sh.classList.remove("open"); ensureBtn(); };

    function openSheet() { try { if (typeof stopPlay === "function") stopPlay(); } catch (e) {} sh.classList.add("open"); draw(); }
    function changed() { ensureBtn(); q("#smx_cnt", sh).textContent = nBadge() ? nBadge() + " activos" : ""; saveSoon(i); }

    const fxById = id => (CAT.effects || []).find(e => e.id === id);
    const defaults = e => { const p = {}; (e.params || []).forEach(x => { p[x.k] = x.def; }); return p; };
    function addFx(e) {
      const dt = e.default_t;
      let t0 = 0, t1 = -1;
      if (e.timed && dt) { t0 = Math.round(here() * 10) / 10; t1 = Math.round(Math.min(dur(), t0 + (dt[1] - dt[0])) * 10) / 10; }
      M().fx = M().fx.filter(x => x.id !== e.id).concat([{ id: e.id, t0, t1, p: defaults(e) }]);
    }

    function tabs() {
      const g = (CAT.groups || []).filter(gr => (CAT.effects || []).some(e => e.group === gr.id));
      const list = [["presets", "📦 Paquetes"]].concat(g.map(x => [x.id, x.icon + " " + x.label]))
        .concat([["stack", "🧱 Mi pila" + (M().fx.length ? " (" + M().fx.length + ")" : "")], ["info", "ℹ"]]);
      q("#smx_tabs", sh).innerHTML = list.map(([k, l]) => '<button class="smx-tab' + (tab === k ? " on" : "") + '" data-t="' + k + '">' + esc(l) + "</button>").join("");
      qa(".smx-tab", sh).forEach(b => b.onclick = () => { tab = b.dataset.t; draw(); });
    }

    function kindTag(e) { return e.kind === "retime" || e.kind === "graph" ? '<em title="Usa una pasada extra de render">⏱ extra</em>' : (e.kind === "audio" ? "<em>🔊</em>" : ""); }

    function body() {
      const b = q("#smx_b", sh);
      if (tab === "presets") {
        b.innerHTML = '<div class="smx-note">Un toque y se agregan varios efectos juntos. Después puedes ajustarlos en «Mi pila».</div>' +
          (CAT.presets || []).map(p => '<div class="smx-card"><div class="smx-ci">' + esc(p.icon) + '</div><div class="smx-ct"><b>' + esc(p.label) + "</b><span>" + esc(p.desc) + '</span></div><button class="smx-go" data-p="' + esc(p.id) + '">Aplicar</button></div>').join("") +
          '<button class="smx-clear" id="smx_clr">Quitar todos los efectos Pro de este clip</button>';
        qa("[data-p]", b).forEach(btn => btn.onclick = () => {
          const p = (CAT.presets || []).find(x => x.id === btn.dataset.p); if (!p) return;
          p.effects.forEach(it => { const e = fxById(it.id); if (e) { M().fx = M().fx.filter(x => x.id !== e.id); M().fx.push({ id: e.id, t0: it.t0 || 0, t1: it.t1 == null ? -1 : it.t1, p: Object.assign(defaults(e), it.p || {}) }); } });
          if (p.cap) M().cap = p.cap;
          changed(); tab = "stack"; draw();
        });
        q("#smx_clr", b).onclick = () => { M().fx = []; M().cap = ""; changed(); draw(); };
      } else if (tab === "caps") {
        const cur0 = M().cap || "";
        b.innerHTML = '<div class="smx-note">Estilo de los subtítulos automáticos (se ven al guardar el clip). Se necesita que el clip tenga subtítulos activados en Ajustes.</div><div class="smx-grid">' +
          '<button class="smx-tile' + (!cur0 ? " on" : "") + '" data-c="">📝<span>Original</span></button>' +
          (CAT.captions || []).map(x => '<button class="smx-tile' + (cur0 === x.id ? " on" : "") + '" data-c="' + esc(x.id) + '">' + esc(x.icon) + "<span>" + esc(x.label) + "</span></button>").join("") + "</div>";
        qa("[data-c]", b).forEach(btn => btn.onclick = () => { M().cap = btn.dataset.c; changed(); draw(); });
      } else if (tab === "stack") {
        drawStack(b);
      } else if (tab === "info") {
        b.innerHTML = '<div class="smx-note">Cargando…</div>';
        fetch("/api/mods/status").then(r => r.json()).then(s => {
          b.innerHTML = '<div class="smx-note">' + s.effects + " efectos · " + s.captions + " estilos de subtítulos · " + s.presets + " paquetes. Cada módulo es un archivo de la carpeta <b>modulos/</b>.</div>" +
            s.modules.map(m => '<div class="smx-mod ' + (m.ok ? "ok" : "bad") + '">' + (m.ok ? "✅ " : "❌ ") + "<b>" + esc(m.title || m.mod) + "</b> <small>" + (m.ok ? m.effects + " efectos" + (m.captions ? ", " + m.captions + " subtítulos" : "") + (m.presets ? ", " + m.presets + " paquetes" : "") : esc(m.error)) + "</small></div>").join("");
        }).catch(() => { b.innerHTML = '<div class="smx-note">No pude leer el estado de los módulos.</div>'; });
      } else {
        const list = (CAT.effects || []).filter(e => e.group === tab);
        b.innerHTML = '<div class="smx-grid">' + list.map(e => {
          const on = M().fx.some(x => x.id === e.id);
          return '<button class="smx-tile' + (on ? " on" : "") + '" data-e="' + esc(e.id) + '" title="' + esc(e.desc) + '">' + esc(e.icon) + "<span>" + esc(e.label) + "</span>" + kindTag(e) + "</button>";
        }).join("") + '</div><div class="smx-hint" id="smx_hint">Toca un efecto para ponerlo o quitarlo. Ajusta fuerza y momento en «Mi pila».</div>';
        qa("[data-e]", b).forEach(btn => btn.onclick = () => {
          const e = fxById(btn.dataset.e); if (!e) return;
          if (M().fx.some(x => x.id === e.id)) M().fx = M().fx.filter(x => x.id !== e.id); else addFx(e);
          changed(); draw();
          const h = q("#smx_hint", sh); if (h && !M().fx.some(x => x.id === e.id)) h.textContent = "Quitado: " + e.label; else if (h) h.textContent = "✓ " + e.label + " — " + e.desc;
        });
      }
    }

    function paramHtml(it, e) {
      return (e.params || []).map(pr => {
        const v = it.p[pr.k] != null ? it.p[pr.k] : pr.def, k = esc(pr.k);
        if (pr.type === "color") return '<label class="smx-p"><span>' + esc(pr.label) + '</span><input type="color" data-k="' + k + '" value="#' + esc(v) + '"></label>';
        if (pr.type === "text") return '<label class="smx-p"><span>' + esc(pr.label) + '</span><input type="text" maxlength="' + (pr.max || 40) + '" data-k="' + k + '" value="' + esc(v) + '"></label>';
        if (pr.type === "select") return '<label class="smx-p"><span>' + esc(pr.label) + '</span><select data-k="' + k + '">' + (pr.options || []).map(o => { const ov = o.v != null ? o.v : o; return '<option value="' + esc(ov) + '"' + (ov === v ? " selected" : "") + ">" + esc(o.l || ov) + "</option>"; }).join("") + "</select></label>";
        return '<label class="smx-p"><span>' + esc(pr.label) + ' <b data-v="' + k + '">' + (+v).toFixed(pr.step && pr.step >= 1 ? 0 : 2) + '</b></span><input type="range" data-k="' + k + '" min="' + pr.min + '" max="' + pr.max + '" step="' + (pr.step || 0.01) + '" value="' + v + '"></label>';
      }).join("");
    }

    function previewUrl() {
      const m = { fx: M().fx.filter(x => { const e = fxById(x.id); return e && e.kind === "video"; }), cap: "" };
      return "/api/mods/preview/" + JOB.id + "/" + Math.round(ed.start + here()) + "?m=" + encodeURIComponent(JSON.stringify(m)) + "&r=" + Date.now();
    }

    function drawStack(b) {
      if (!M().fx.length) { b.innerHTML = '<div class="smx-note">Todavía no hay efectos. Elige un paquete o toca efectos en las otras pestañas.</div>'; return; }
      const d = dur();
      b.innerHTML = '<div class="smx-prev">' + (prevOn ? '<img id="smx_img" alt="" src="' + previewUrl() + '">' : "") + '<button class="smx-go" id="smx_pv">' + (prevOn ? "↻ Actualizar cuadro" : "👁 Ver los efectos de video en este momento") + "</button></div>" +
        M().fx.map((it, n) => {
          const e = fxById(it.id); if (!e) return "";
          const timed = e.timed ? '<div class="smx-t"><label>Desde <input type="number" step="0.1" min="0" max="' + d + '" data-t0 value="' + (+it.t0).toFixed(1) + '">s</label><button data-h0 title="Usar la posición actual">⌖</button>' +
            '<label>Hasta <input type="number" step="0.1" min="0" max="' + d + '" data-t1 placeholder="fin" value="' + (it.t1 < 0 ? "" : (+it.t1).toFixed(1)) + '">s</label><button data-h1 title="Usar la posición actual">⌖</button></div>' : "";
          return '<div class="smx-fx" data-n="' + n + '"><div class="smx-fh"><span>' + esc(e.icon) + " <b>" + esc(e.label) + "</b> " + kindTag(e) + '</span><button class="smx-del" data-del aria-label="Quitar">✕</button></div>' + timed + paramHtml(it, e) + "</div>";
        }).join("");
      const refresh = () => { if (prevOn) { const im = q("#smx_img", sh); if (im) im.src = previewUrl(); } };
      q("#smx_pv", b).onclick = () => { prevOn = true; drawStack(b); };
      qa(".smx-fx", b).forEach(card => {
        const it = M().fx[+card.dataset.n]; if (!it) return;
        const e = fxById(it.id);
        card.querySelector("[data-del]").onclick = () => { M().fx.splice(+card.dataset.n, 1); changed(); draw(); };
        const t0 = card.querySelector("[data-t0]"), t1 = card.querySelector("[data-t1]");
        if (t0) {
          const sync = () => { it.t0 = Math.max(0, Math.min(d, +t0.value || 0)); const v = t1.value === "" ? -1 : Math.max(0, Math.min(d, +t1.value)); it.t1 = (v !== -1 && v <= it.t0 + 0.05) ? -1 : v; changed(); refresh(); };
          t0.onchange = sync; t1.onchange = sync;
          card.querySelector("[data-h0]").onclick = () => { t0.value = here().toFixed(1); sync(); };
          card.querySelector("[data-h1]").onclick = () => { t1.value = here().toFixed(1); sync(); };
        }
        qa("[data-k]", card).forEach(inp => {
          const k = inp.dataset.k, pr = (e.params || []).find(x => x.k === k) || {};
          const val = () => pr.type === "color" ? inp.value.replace("#", "") : (inp.type === "range" ? +inp.value : inp.value);
          inp.addEventListener("input", () => { it.p[k] = val(); const lb = card.querySelector('[data-v="' + k + '"]'); if (lb && inp.type === "range") lb.textContent = (+inp.value).toFixed(pr.step && pr.step >= 1 ? 0 : 2); });
          inp.addEventListener("change", () => { it.p[k] = val(); changed(); refresh(); });
        });
      });
      qa("#smx_img", b).forEach(im => { im.onerror = () => { im.replaceWith(Object.assign(document.createElement("div"), { className: "smx-note", textContent: "No pude generar el cuadro (el video de vista previa aún no está listo)." })); }; });
    }

    function draw() {
      if (!CAT) { q("#smx_b", sh).innerHTML = '<div class="smx-note">Cargando efectos…</div>'; loadCat().then(() => { if (CAT) draw(); else q("#smx_b", sh).innerHTML = '<div class="smx-note">No pude cargar el catálogo de efectos.</div>'; }); return; }
      tabs(); body(); q("#smx_cnt", sh).textContent = nBadge() ? nBadge() + " activos" : "";
    }
    loadCat();
  }

  /* el editor se define en el script principal; este archivo carga después, así que ya existe */
  if (!hook()) {
    let tries = 0; const t = setInterval(() => { if (hook() || ++tries > 40) clearInterval(t); }, 250);
  }
})();
