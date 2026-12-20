/* SmClips Móvil · barra inferior y menú lateral en pantallas pequeñas. Si falla, la interfaz sigue igual. */
(function () {
  "use strict";
  const ITEMS = [["home", "home", "Inicio"], ["nuevo", "radio", "Streams"], ["directo", "live", "Directo", 1], ["clips", "film", "Clips"], ["menu", "list", "Más"]];
  function build() {
    const app = document.getElementById("app"); if (!app || !app.querySelector("#shell") || app.querySelector("#bnav")) return;
    const n = document.createElement("nav"); n.className = "bnav"; n.id = "bnav";
    n.innerHTML = ITEMS.map(([id, ic_, label, rec]) => `<button data-bn="${id}" class="${rec ? "rec" : ""}">${(window.SMIC ? window.SMIC(ic_, 22) : "")}<span>${label}</span></button>`).join("");
    app.appendChild(n);
    n.onclick = e => { const b = e.target.closest("[data-bn]"); if (!b) return; const id = b.dataset.bn; if (id === "menu") { if (window.SMX_MORE) window.SMX_MORE(); else document.body.classList.toggle("navopen"); return } document.body.classList.remove("navopen"); if (window.SMX_CLOSE) window.SMX_CLOSE(); location.hash = "#/" + id };
    const side = app.querySelector("#shell");
    side.addEventListener("click", e => { if (e.target.closest("[data-nav],.new,.brand")) document.body.classList.remove("navopen") });
    document.addEventListener("click", e => { if (document.body.classList.contains("navopen") && !e.target.closest("#shell,#bnav")) document.body.classList.remove("navopen") });
    mark();
  }
  function mark() {
    const h = (location.hash || "#/home").replace(/^#\//, "").split("/")[0] || "home";
    let id = { progreso: "nuevo", hoy: "home", editor: "clips", live: "directo" }[h] || h; if (!["home", "nuevo", "directo", "clips"].includes(id)) id = "menu";
    document.querySelectorAll("#bnav [data-bn]").forEach(b => b.classList.toggle("on", b.dataset.bn === id));
  }
  addEventListener("hashchange", mark);
  new MutationObserver(build).observe(document.body, { childList: true, subtree: true }); build();
})();
