/* SmClips · acceso a la pantalla «🔴 TikTok LIVE». Se carga solo desde index(); si falla, la interfaz sigue igual. */
(function () {
  "use strict";
  function addMenu() {
    const side = document.querySelector("#side");
    if (!side || side.querySelector(".smx-live")) return;
    const b = document.createElement("button");
    b.className = "it smx-live";
    b.innerHTML = '<span class="ic">🔴</span>TikTok LIVE';
    b.onclick = () => { location.href = "/live"; };
    const ref = side.querySelector('[data-t="clips"]');
    if (ref && ref.nextSibling) side.insertBefore(b, ref.nextSibling); else side.appendChild(b);
  }
  async function pill() {
    try {
      const j = await (await fetch("/api/live")).json();
      const act = (j.sessions || []).filter(s => !["terminado", "error", "interrumpida"].includes(s.status));
      let el = document.querySelector(".smx-livepill");
      if (!act.length) { if (el) el.remove(); return; }
      if (!el) { el = document.createElement("a"); el.className = "smx-livepill"; el.href = "/live"; document.body.appendChild(el); }
      const n = act.reduce((a, s) => a + (s.clips_total || 0), 0);
      el.innerHTML = "<i></i>LIVE · " + act.length + (act.length > 1 ? " directos" : " directo") + (n ? " · " + n + " clips" : "");
    } catch (e) { /* sin servidor o sin módulo: no pasa nada */ }
  }
  addMenu(); new MutationObserver(addMenu).observe(document.body, { childList: true, subtree: true });
  pill(); setInterval(pill, 8000);
})();
