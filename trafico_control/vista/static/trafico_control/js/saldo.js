/* Saldo de la Tarjeta MI: helpers compartidos. Debe cargarse ANTES que recarga.js. */
(() => {
  "use strict";
  const reduce = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;

  const fmt = (n) => String(Math.round(Number(n) || 0));

  const pintar = (v) => {
    document.querySelectorAll("[data-saldo-mi]").forEach((n) => { n.textContent = fmt(v); });
  };

  const leer = () => {
    const n = document.querySelector("[data-saldo-mi]");
    return n ? parseInt(n.textContent, 10) || 0 : 0;
  };

  /* Anima de `desde` a `hasta`. cb(valor, fraccion 0..1). Devuelve una Promise. */
  const animar = (desde, hasta, ms, cb) => new Promise((resolve) => {
    const dur = reduce ? 0 : ms;
    const t0 = performance.now();
    const paso = (now) => {
      const f = dur ? Math.min(1, (now - t0) / dur) : 1;
      const e = 1 - Math.pow(1 - f, 3);
      if (cb) cb(desde + (hasta - desde) * e, f);
      if (f < 1) requestAnimationFrame(paso); else resolve();
    };
    requestAnimationFrame(paso);
  });

  window.Saldo = { fmt, pintar, leer, animar };
})();
