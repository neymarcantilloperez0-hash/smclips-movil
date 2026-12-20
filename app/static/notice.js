/* Aviso del admin: aparece ARRIBA, pequeño, con una X grande. Se cierra solo a los 12 s.
   Una vez cerrado (X, deslizar o por tiempo) no vuelve a salir, aunque reinicies la app. */
(function () {
  var KEY = "sm_notice_seen", mem = "";
  function seen(id) {
    if (mem === id) return true;
    try { if (localStorage.getItem(KEY) === id) return true } catch (e) {}
    try { if (sessionStorage.getItem(KEY) === id) return true } catch (e) {}
    try { if (document.cookie.indexOf(KEY + "=" + id) >= 0) return true } catch (e) {}
    return false;
  }
  function mark(id) {
    mem = id;
    try { localStorage.setItem(KEY, id) } catch (e) {}
    try { sessionStorage.setItem(KEY, id) } catch (e) {}
    try { document.cookie = KEY + "=" + id + ";path=/;max-age=31536000;SameSite=Lax" } catch (e) {}
  }
  function render(n) {
    if (!n || !n.id || seen(n.id)) return;
    var old = document.getElementById("sm_notice"); if (old) return;
    var b = document.createElement("div");
    b.id = "sm_notice";
    b.style.cssText = "position:fixed;left:10px;right:10px;top:calc(8px + env(safe-area-inset-top,0px));z-index:2147483000;" +
      "background:#101829;border:1px solid #2a3344;border-radius:14px;padding:10px 6px 10px 14px;color:#eef2f8;" +
      "font:14px/1.35 -apple-system,system-ui,Segoe UI,Roboto,sans-serif;box-shadow:0 10px 30px #0009;" +
      "display:flex;gap:6px;align-items:center;max-height:30vh;overflow:auto";
    var txt = document.createElement("div");
    txt.style.cssText = "flex:1;white-space:pre-wrap;word-break:break-word";
    txt.textContent = n.text || "";
    var x = document.createElement("button");
    x.type = "button"; x.textContent = "✕"; x.setAttribute("aria-label", "Cerrar aviso");
    x.style.cssText = "flex:none;width:44px;height:44px;background:#1b2538;border:0;border-radius:12px;color:#eef2f8;font-size:20px;line-height:1;cursor:pointer";
    function close() { mark(n.id); try { clearTimeout(t) } catch (e) {} if (b.parentNode) b.parentNode.removeChild(b) }
    x.addEventListener("click", close); x.addEventListener("touchend", function (e) { e.preventDefault(); close() });
    var sx = null;                                         // deslizar hacia un lado o hacia arriba también lo quita
    b.addEventListener("touchstart", function (e) { sx = [e.touches[0].clientX, e.touches[0].clientY] }, { passive: true });
    b.addEventListener("touchend", function (e) { if (!sx) return; var t2 = e.changedTouches[0]; if (Math.abs(t2.clientX - sx[0]) > 50 || sx[1] - t2.clientY > 30) close(); sx = null }, { passive: true });
    b.appendChild(txt); b.appendChild(x);
    document.body.appendChild(b);
    var t = setTimeout(close, 12000);
  }
  function check() {
    fetch("/api/notice", { cache: "no-store" })
      .then(function (r) { return r.ok ? r.json() : null })
      .then(function (d) { if (d && d.id) render(d) })
      .catch(function () {});
  }
  var start = function () { setTimeout(check, 1500) };
  if (document.readyState === "complete") start(); else window.addEventListener("load", start);
  setInterval(check, 5 * 60 * 1000);
})();
