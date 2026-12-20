/* SmClips PC · efectos de interfaz (v4.26). Escritos desde cero, sin librerías. Se apagan en Mi cuenta → Apariencia
   y se desactivan solos si el sistema pide «reducir movimiento». */
(function () {
  const root = document.documentElement, reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  try { if (localStorage.getItem("fx") === "0" || reduce) root.classList.add("fx-off") } catch (e) {}
  const on = () => !root.classList.contains("fx-off");
  // 1) luz que sigue al mouse en tarjetas y tiles
  let raf = 0, lx = 0, ly = 0, lt = null;
  addEventListener("pointermove", e => { if (!on()) return; lx = e.clientX; ly = e.clientY; lt = e.target; if (raf) return; raf = requestAnimationFrame(() => { raf = 0;
    const c = lt && lt.closest && lt.closest(".card,.clipcard,.mtrack,.prow,.it"); if (c) { const r = c.getBoundingClientRect(); c.style.setProperty("--mx", (lx - r.left) + "px"); c.style.setProperty("--my", (ly - r.top) + "px") }
    // 2) botones principales «magnéticos»
    const b = lt && lt.closest && lt.closest(".btn:not(.ghost):not([disabled])"); document.querySelectorAll(".btn.mag").forEach(x => { if (x !== b) { x.classList.remove("mag"); x.style.transform = "" } });
    if (b) { const r = b.getBoundingClientRect(), dx = (lx - (r.left + r.width / 2)) / r.width, dy = (ly - (r.top + r.height / 2)) / r.height; b.classList.add("mag"); b.style.transform = `translate(${(dx * 5).toFixed(1)}px,${(dy * 4).toFixed(1)}px)` } }) }, { passive: true });
  // 3) onda al hacer clic
  addEventListener("pointerdown", e => { if (!on()) return; const b = e.target.closest && e.target.closest(".btn,.chip,.tb,.rail button,.it"); if (!b) return; const r = b.getBoundingClientRect(), d = Math.max(r.width, r.height) * 2, s = document.createElement("span");
    s.className = "rip"; s.style.cssText = `left:${e.clientX - r.left - d / 2}px;top:${e.clientY - r.top - d / 2}px;width:${d}px;height:${d}px`; if (getComputedStyle(b).position === "static") b.style.position = "relative"; b.classList.add("ripw"); b.appendChild(s); setTimeout(() => s.remove(), 600) }, { passive: true });
  // 4) inclinación suave en las miniaturas de los clips
  addEventListener("pointermove", e => { if (!on()) return; const t = e.target.closest && e.target.closest(".clipcard .th"); document.querySelectorAll(".clipcard .th.tilt").forEach(x => { if (x !== t) { x.classList.remove("tilt"); x.style.transform = "" } });
    if (t) { const r = t.getBoundingClientRect(), px = (e.clientX - r.left) / r.width - .5, py = (e.clientY - r.top) / r.height - .5; t.classList.add("tilt"); t.style.transform = `perspective(600px) rotateY(${(px * 8).toFixed(1)}deg) rotateX(${(-py * 8).toFixed(1)}deg) scale(1.02)` } }, { passive: true });
  // 5) paleta de comandos (Ctrl+K)
  const CMDS = () => [["Inicio", "#/home"], ["Nuevo stream", "#/nuevo"], ["Directo en vivo", "#/directo"], ["Clips", "#/clips"], ["Calendario", "#/calendario"], ["Redes sociales", "#/redes"], ["Analíticas", "#/analiticas"], ["Agente IA", "#/agente"], ["Mi cuenta", "#/cuenta"], ["Editor Pro", "/pro"]];
  function palette() { if (document.getElementById("kpal")) return; const bd = document.createElement("div"); bd.id = "kpal"; bd.className = "mbd";
    bd.innerHTML = `<div class="card mdl" style="width:min(520px,100%);padding:10px"><div class="inp"><input id="kq" placeholder="Ir a… (Streams, Clips, Redes, Cuenta)" autocomplete="off"></div><div id="kl" style="margin-top:8px;max-height:50vh;overflow:auto"></div><div class="hint" style="margin:8px 4px 2px">↑ ↓ para moverte · Enter para ir · Esc para cerrar</div></div>`; document.body.appendChild(bd);
    const q = bd.querySelector("#kq"), l = bd.querySelector("#kl"); let idx = 0, items = [];
    const draw = () => { const t = q.value.trim().toLowerCase(); items = CMDS().filter(c => !t || c[0].toLowerCase().includes(t)); idx = Math.min(idx, Math.max(0, items.length - 1)); l.innerHTML = items.map((c, i) => `<div class="mtrack ${i === idx ? "s" : ""}" data-k="${i}">${c[0]}</div>`).join("") || '<div class="hint">Nada coincide.</div>'; l.querySelectorAll("[data-k]").forEach(n => n.onclick = () => go(+n.dataset.k)) };
    const go = i => { const c = items[i]; if (!c) return; bd.remove(); if (c[1].startsWith("#")) location.hash = c[1]; else location.href = c[1] };
    q.oninput = () => { idx = 0; draw() }; q.onkeydown = e => { if (e.key === "ArrowDown") { idx = Math.min(items.length - 1, idx + 1); draw(); e.preventDefault() } else if (e.key === "ArrowUp") { idx = Math.max(0, idx - 1); draw(); e.preventDefault() } else if (e.key === "Enter") go(idx); else if (e.key === "Escape") bd.remove() };
    bd.onclick = e => { if (e.target === bd) bd.remove() }; draw(); q.focus() }
  addEventListener("keydown", e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); palette() } });

  // 7) carrusel curvo (barril 3D): arrastra, rueda o usa las flechas; clic en el clip central para abrirlo
  window.SMFX = { barrel(box) { const items = [...box.querySelectorAll(".bi")]; if (!items.length) return; const N = items.length; let pos = 0, target = 0, drag = null, moved = 0, raf = 0;
      const W = () => Math.min(box.clientWidth, 1100), step = () => Math.max(120, Math.min(190, W() / 5.2));
      const draw = () => { const st = step(), R = Math.max(220, st * N / (2 * Math.PI)) , f = on();
        items.forEach((it, i) => { let d = i - pos; if (f) { const half = N / 2; d = ((d % N) + N) % N; if (d > half) d -= N } const a = d * (f ? 24 : 0), x = d * st * (f ? .86 : 1.05), z = f ? -Math.abs(d) * 28 : 0, o = Math.max(.25, 1 - Math.abs(d) * .2), sc = 1 - Math.min(.35, Math.abs(d) * .09);
          it.style.transform = `translate(-50%,0) translateX(${x}px) translateZ(${z}px) rotateY(${-a * .5}deg) scale(${sc})`; it.style.opacity = Math.abs(d) > 3.6 ? 0 : o; it.style.zIndex = 100 - Math.round(Math.abs(d) * 10); it.style.pointerEvents = Math.abs(d) > 3.6 ? "none" : "auto"; it.classList.toggle("ctr", Math.abs(d) < .5) }) };
      const loop = () => { raf = 0; const df = target - pos; if (Math.abs(df) > .002) { pos += df * (on() ? .14 : 1); draw(); raf = requestAnimationFrame(loop) } else { pos = target; draw() } }; const go = v => { target = v; if (!raf) raf = requestAnimationFrame(loop) };
      box.tabIndex = 0; box.addEventListener("keydown", e => { if (e.key === "ArrowRight") go(Math.round(target) + 1); if (e.key === "ArrowLeft") go(Math.round(target) - 1) });
      box.addEventListener("wheel", e => { if (Math.abs(e.deltaX) + Math.abs(e.deltaY) < 4) return; e.preventDefault(); go(Math.round(target + Math.sign(e.deltaY || e.deltaX))) }, { passive: false });
      box.addEventListener("pointerdown", e => { drag = { x: e.clientX, p: target }; moved = 0 }); addEventListener("pointermove", e => { if (!drag) return; const dx = e.clientX - drag.x; moved = Math.max(moved, Math.abs(dx)); target = drag.p - dx / step(); if (!raf) raf = requestAnimationFrame(loop) }); addEventListener("pointerup", () => { if (drag) { drag = null; go(Math.round(target)) } });
      items.forEach((it, i) => it.addEventListener("click", () => { if (moved > 6) return; if (it.classList.contains("ctr")) location.hash = it.dataset.go; else { let d = i - Math.round(target); const half = N / 2; d = ((d % N) + N) % N; if (d > half) d -= N; go(Math.round(target) + d) } }));
      addEventListener("resize", draw); draw() } };
  // 6) entrada escalonada de cada pantalla (y del título)
  const mo = new MutationObserver(() => { const v = document.querySelector(".view"); if (!v || v.dataset.fxh === location.hash.split("/")[1]) return; v.dataset.fxh = location.hash.split("/")[1] || "home"; v.classList.remove("enter"); void v.offsetWidth; v.classList.add("enter") });
  const boot = () => { const a = document.getElementById("app"); if (a) mo.observe(a, { childList: true, subtree: true }); else setTimeout(boot, 200) }; boot();
  addEventListener("hashchange", () => { const v = document.querySelector(".view"); if (v) delete v.dataset.fxh });
})();
