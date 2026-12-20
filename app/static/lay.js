/* SmClips · vista vertical en vivo (v4.22).
   Dibuja el cuadro 9:16 final a partir de un <video> o <img> usando la misma geometría que el render (aproximada):
   LAY.draw(ctx, W, H, src, st)  ·  LAY.hit(st, W, H, x, y)  ·  LAY.FL (medidas por defecto de «Cámara flotante»)
   st = { layout, cam:{x,y,w,h}|null, game:{x,y,w,h}|null, cx, cy, zoom, split_pct, cam_order, fl, lbg:{mode,color,blur}, badge:"/CANAL" } */
(function () {
  const FL = { cam: { x: .144, y: .089, w: .667, h: .252 }, game: { x: .083, y: .24, w: .834, h: .64 }, radius: .065, gr: 0, badge: false };
  const SOLO = { w: .98, h: .60, y: .20 }, CARD = { w: .60, h: .29, y: .085 };
  const tmp = document.createElement("canvas"); tmp.width = 27; tmp.height = 48; const tc = tmp.getContext("2d");
  const dim = s => [s.videoWidth || s.naturalWidth || 1920, s.videoHeight || s.naturalHeight || 1080];
  const clone = o => JSON.parse(JSON.stringify(o));
  function flOf(st) {
    const f = st.fl || {}, o = clone(FL);
    ["cam", "game"].forEach(k => { if (f[k]) Object.assign(o[k], f[k]) });
    if (f.radius != null) o.radius = f.radius; if (f.gr != null) o.gr = f.gr; if (f.badge === false) o.badge = false;
    return o;
  }
  function rr(c, x, y, w, h, r) { r = Math.max(0, Math.min(r, w / 2, h / 2)); c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r); c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath() }
  function cover(c, src, r, d, px, py, z) {            // r = rect en px del origen, d = destino {x,y,w,h}
    const ar = d.w / d.h; let cw = r.w, ch = r.h;
    if (cw / ch > ar) cw = ch * ar; else ch = cw / ar;
    z = Math.max(1, z || 1); cw /= z; ch /= z;
    const x = r.x + (r.w - cw) * (px == null ? .5 : px), y = r.y + (r.h - ch) * (py == null ? .5 : py);
    try { c.drawImage(src, x, y, cw, ch, d.x, d.y, d.w, d.h) } catch (e) {}
  }
  function noCam(cam) {                                // igual que game_rect_without_cam (normalizado)
    if (!cam) return { x: 0, y: 0, w: 1, h: 1 };
    const m = .006, o = [];
    if (cam.x + cam.w >= .97) o.push({ x: 0, y: 0, w: cam.x - m, h: 1 });
    if (cam.x <= .03) o.push({ x: cam.x + cam.w + m, y: 0, w: 1 - (cam.x + cam.w + m), h: 1 });
    if (cam.y <= .03) o.push({ x: 0, y: cam.y + cam.h + m, w: 1, h: 1 - (cam.y + cam.h + m) });
    if (cam.y + cam.h >= .97) o.push({ x: 0, y: 0, w: 1, h: cam.y - m });
    let best = null; o.forEach(r => { if (r.w >= .3 && r.h >= .3 && (!best || r.w * r.h > best.w * best.h)) best = r });
    return best || { x: 0, y: 0, w: 1, h: 1 };
  }
  function bg(c, W, H, src, st, vw, vh) {
    const b = st.lbg || { mode: "blur" };
    if (b.mode === "black") { c.fillStyle = "#000"; c.fillRect(0, 0, W, H) }
    else if (b.mode === "color") { c.fillStyle = "#" + (b.color || "000000"); c.fillRect(0, 0, W, H) }
    else if (b.mode === "none") {
      c.fillStyle = "#cfcfd6"; c.fillRect(0, 0, W, H); c.fillStyle = "#e9e9ee"; const s = Math.max(8, Math.round(W / 22));
      for (let y = 0; y < H; y += s) for (let x = ((y / s) & 1) * s; x < W; x += 2 * s) c.fillRect(x, y, s, s);
    } else {
      cover(tc, src, { x: 0, y: 0, w: vw, h: vh }, { x: 0, y: 0, w: 27, h: 48 }, .5, .5, 1);
      c.imageSmoothingEnabled = true; c.drawImage(tmp, 0, 0, W, H); c.fillStyle = "rgba(0,0,0,.12)"; c.fillRect(0, 0, W, H);
    }
  }
  function badge(c, W, H, y, text) {
    if (!text) return; const h = W * .085; c.font = `800 ${Math.round(h * .62)}px system-ui,sans-serif`;
    const tw = c.measureText(text).width, bw = tw + h * 1.5, x = (W - bw) / 2;
    c.fillStyle = "#0b0b0f"; rr(c, x, y, bw, h, h * .22); c.fill(); c.fillStyle = "#53fc18"; rr(c, x + h * .18, y + h * .18, h * .64, h * .64, h * .12); c.fill();
    c.fillStyle = "#fff"; c.textBaseline = "middle"; c.fillText(text, x + h * 1.0, y + h * .52);
  }
  function draw(c, W, H, src, st) {
    const [vw, vh] = dim(src), full = { x: 0, y: 0, w: vw, h: vh }, R = r => ({ x: r.x * vw, y: r.y * vh, w: r.w * vw, h: r.h * vh });
    const L = st.layout || "fill", cx = st.cx == null ? .5 : st.cx, cy = st.cy == null ? .5 : st.cy, z = st.zoom || 1;
    const cam = st.cam ? R(st.cam) : null, game = st.game ? R(st.game) : (st.cam ? R(noCam(st.cam)) : full);
    c.save(); c.clearRect(0, 0, W, H); c.imageSmoothingQuality = "high";
    if (L === "flotante") {
      const f = flOf(st); bg(c, W, H, src, st, vw, vh);
      const g = { x: f.game.x * W, y: f.game.y * H, w: f.game.w * W, h: f.game.h * H }, cb = { x: f.cam.x * W, y: f.cam.y * H, w: f.cam.w * W, h: f.cam.h * H };
      c.save(); if (f.gr > .001) { rr(c, g.x, g.y, g.w, g.h, g.w * f.gr); c.clip() } cover(c, src, game, g, cx, cy, z); c.restore();
      c.save(); rr(c, cb.x, cb.y, cb.w, cb.h, cb.w * f.radius); c.clip(); cover(c, src, cam || full, cb, .5, .5, 1); c.restore();
      if (f.badge) badge(c, W, H, g.y + g.h - W * .085 * .55, st.badge);
    } else if (L === "split") {
      const Hc = H * (st.split_pct || 38) / 100, top = (st.cam_order || "top") === "top";
      const dc = { x: 0, y: top ? 0 : H - Hc, w: W, h: Hc }, dg = { x: 0, y: top ? Hc : 0, w: W, h: H - Hc };
      cover(c, src, game, dg, cx, .5, 1); cover(c, src, cam || full, dc, .5, .5, 1);
    } else if (L === "soloblur" || L === "solonegro" || L === "solo") {
      const b2 = L === "solonegro" ? Object.assign({}, st, { lbg: { mode: "black" } }) : st; bg(c, W, H, src, b2, vw, vh);
      const w = L === "solo" ? W * SOLO.w : W, d = { x: (W - w) / 2, y: H * SOLO.y, w, h: H * SOLO.h };
      c.save(); if (L === "solo") { rr(c, d.x, d.y, d.w, d.h, d.w * .07); c.clip() } cover(c, src, full, d, cx, cy, z); c.restore();
    } else if (L === "duo") {
      const hh = H / 2, ps = st.people;
      [0, 1].forEach(k => { const d = { x: 0, y: k ? hh : 0, w: W, h: hh }, asp = d.w / d.h, q = ps && ps[k];
        let r;
        if (q) { const fx = q.x * vw, fy = q.y * vh, fw = q.w * vw, fh = q.h * vh; let cw = Math.max(fw * 4.4, .2 * vw), ch = cw / asp; if (ch < fh * 3.2) { ch = fh * 3.2; cw = ch * asp }
          if (cw > vw) { cw = vw; ch = cw / asp } if (ch > vh) { ch = vh; cw = ch * asp }
          r = { x: Math.min(Math.max(fx + fw / 2 - cw / 2, 0), vw - cw), y: Math.min(Math.max(fy + fh / 2 + .16 * ch - ch / 2, 0), vh - ch), w: cw, h: ch } }
        else r = { x: k ? vw / 2 : 0, y: 0, w: vw / 2, h: vh };
        cover(c, src, r, d, .5, .5, 1) });
    } else if (L === "card") {
      cover(c, src, game, { x: 0, y: 0, w: W, h: H }, cx, cy, z);
      const cb = { x: (W - W * CARD.w) / 2, y: H * CARD.y, w: W * CARD.w, h: H * CARD.h };
      c.save(); rr(c, cb.x, cb.y, cb.w, cb.h, cb.w * .09); c.clip(); cover(c, src, cam || full, cb, .5, .5, 1); c.restore();
    } else if (L === "cam") cover(c, src, cam || full, { x: 0, y: 0, w: W, h: H }, .5, .5, 1);
    else if (L === "game") cover(c, src, game, { x: 0, y: 0, w: W, h: H }, cx, cy, z);
    else if (L === "horizontal") { c.fillStyle = "#000"; c.fillRect(0, 0, W, H); const h = W * vh / vw; try { c.drawImage(src, 0, (H - h) / 2, W, h) } catch (e) {} }
    else cover(c, src, full, { x: 0, y: 0, w: W, h: H }, cx, cy, z);       // fill / auto / smart / dual / ometv / multicam / circle (aproximado)
    c.restore();
  }
  function hit(st, W, H, x, y) {                        // solo «flotante»: qué caja se toca (cámara encima del gameplay)
    if (st.layout !== "flotante") return null; const f = flOf(st);
    for (const k of ["cam", "game"]) {
      const b = f[k], bx = b.x * W, by = b.y * H, bw = b.w * W, bh = b.h * H;
      if (x >= bx && x <= bx + bw && y >= by && y <= by + bh) return { k, handle: x > bx + bw - 18 && y > by + bh - 18 };
    }
    return null;
  }

  function tiktok(c, W, H, o) {                        // capa que imita la interfaz de TikTok para ver qué tapa
    o = o || {}; c.save(); c.textBaseline = "alphabetic"; c.fillStyle = "#fff"; c.strokeStyle = "#fff";
    const u = W / 270, ico = (x, y, r, draw) => { c.save(); c.translate(x, y); draw(r); c.restore() };
    c.font = `600 ${11 * u}px system-ui,sans-serif`; c.shadowColor = "rgba(0,0,0,.55)"; c.shadowBlur = 4 * u;
    c.fillText("Siguiendo", W * .27, H * .055); c.font = `800 ${11 * u}px system-ui,sans-serif`; c.fillText("Para ti", W * .5, H * .055); c.fillRect(W * .5, H * .066, 30 * u, 1.6 * u);
    const cx = W - 20 * u, ys = [.56, .65, .73, .81];
    c.beginPath(); c.arc(cx, H * .47, 12 * u, 0, 7); c.fillStyle = "#53fc18"; c.fill(); c.fillStyle = "#fff";
    const PI = ["M12 21s-8-5.2-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 10c0 5.8-8 11-8 11z", "M4 5h16v11H9l-5 4z", "M6 3h12v18l-6-4-6 4z", "M14 4l7 7-7 7v-4c-6 0-9 2-11 5 1-6 4-10 11-10z"];
    [["", "12,4 mil"], ["", "318"], ["", "Guardar"], ["", "Compartir"]].forEach(([g, t], k) => { c.font = `${22 * u}px system-ui,sans-serif`; c.textAlign = "center"; c.save(); c.translate(cx - 12 * u, H * ys[k] - 12 * u); c.scale(u, u); c.fillStyle = "#fff"; c.fill(new Path2D(PI[k])); c.restore(); c.font = `600 ${8 * u}px system-ui,sans-serif`; c.fillText(t, cx, H * ys[k] + 11 * u) });
    c.textAlign = "left"; c.font = `800 ${11 * u}px system-ui,sans-serif`; c.fillText("@" + (o.user || "tu_canal"), 12 * u, H * .875);
    c.font = `500 ${10 * u}px system-ui,sans-serif`; c.fillText((o.caption || "Tu descripción aparece aquí… #fyp #clips").slice(0, 44), 12 * u, H * .905);
    c.fillText("sonido original", 12 * u, H * .935);
    c.shadowBlur = 0; c.fillStyle = "rgba(0,0,0,.55)"; c.fillRect(0, H * .955, W, H * .045);
    c.fillStyle = "rgba(255,80,80,.18)"; c.fillRect(0, H * .84, W * .82, H * .115);   // zona donde TikTok tapa con texto
    c.fillRect(W * .86, H * .44, W * .14, H * .42);                                  // columna de botones
    c.restore();
  }
  window.LAY = { draw, hit, FL, flOf, noCam, tiktok };
})();
