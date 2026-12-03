/* Recargas de la Tarjeta MI (sección Tarjetas del panel de Tráfico).
   Requiere saldo.js cargado antes. Envía el formulario por fetch y anima según el método. */
(() => {
  "use strict";
  const root = document.querySelector("[data-rc-root]");
  if (!root) return;
  const form = root.querySelector("[data-rc-form]");
  if (!form) return;

  const $ = (s, r = root) => r.querySelector(s);
  const $$ = (s, r = root) => Array.from(r.querySelectorAll(s));
  const reduce = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  const wait = (ms) => new Promise((r) => setTimeout(r, reduce ? Math.min(ms, 30) : ms));
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const toInt = (t) => parseInt(String(t || "").replace(/\D/g, ""), 10) || 0;
  const S = window.Saldo;
  if (!S) { console.error("recarga.js: falta saldo.js (debe cargarse antes)."); return; }

  const MIN = 10;
  const montoInput = $("[data-rc-monto-input]");
  const hint = $("[data-rc-hint]");
  const go = $("[data-rc-go]");
  const goLabel = $("[data-rc-go-label]");
  const nota = $("[data-rc-nota]");
  const banner = $("[data-rc-banner]");
  const tokenInput = $("[data-rc-token]");
  const actions = $("[data-rc-actions]");
  const body = $("[data-rc-body]");
  const lleno = $("[data-rc-lleno]");
  const meter = $("[data-rc-meter]");
  const badge = $("[data-rc-badge]");
  const numBox = $("[data-rc-num]");
  const live = $("[data-live]");
  const pills = $$("[data-rc-pills] .wl-pill");

  const st = { saldo: S.leer(), disponible: toInt($("[data-disponible]")?.textContent), busy: false };

  /* ───────── helpers de interfaz ───────── */
  const metodoActual = () => (form.querySelector('input[name="metodo"]:checked') || {}).value || "tarjeta";
  const montoVal = () => toInt(montoInput.value);
  const setText = (sel, v, r = root) => $$(sel, r).forEach((n) => { n.textContent = v; });
  const bloquear = (on) => $$("[data-rc-lock]").forEach((f) => { f.disabled = on; });
  const showBanner = (msg) => {
    if (!banner) return;
    banner.textContent = msg || "";
    banner.classList.toggle("hidden", !msg);
  };
  const avisar = (msg) => { if (live) live.textContent = msg; };
  const reflow = (el) => { void el.offsetWidth; };

  function validar() {
    const m = montoVal();
    if (st.disponible < MIN) return { ok: false, msg: "Tu tarjeta ya tiene el saldo máximo." };
    if (m < MIN) return { ok: false, msg: `El monto mínimo es $${MIN}.` };
    if (m > st.disponible) return { ok: false, msg: `Solo puedes recargar hasta $${st.disponible}.` };
    return { ok: true };
  }

  function pintarMonto() {
    const m = montoVal();
    const v = validar();
    setText("[data-rc-monto]", m);
    setText("[data-tq-total]", m);
    setText("[data-wl-ok-amt]", m);
    setText("[data-wl-despues]", st.saldo + m);
    if (goLabel) goLabel.textContent = `Recargar $${m}`;
    if (hint) {
      hint.textContent = v.ok || m === 0 && st.disponible >= MIN ? `Puedes recargar hasta $${st.disponible}.` : v.msg;
      hint.classList.toggle("is-error", !v.ok && m !== 0);
    }
    if (montoInput) montoInput.setAttribute("aria-invalid", !v.ok && m !== 0 ? "true" : "false");
    if (go) go.disabled = !v.ok;
    pills.forEach((p) => {
      const val = toInt(p.dataset.v);
      p.setAttribute("aria-pressed", String(val === m));
      p.disabled = val > st.disponible;
    });
  }

  function pintarNota() {
    const r = form.querySelector('input[name="metodo"]:checked');
    if (nota) nota.textContent = r ? r.dataset.nota || "" : "";
  }

  function mostrarPane() {
    const m = metodoActual();
    $$("[data-pane]").forEach((p) => { p.hidden = p.dataset.pane !== m; });
  }

  /* ───────── eventos del formulario ───────── */
  montoInput?.addEventListener("input", () => {
    montoInput.value = montoInput.value.replace(/\D/g, "").slice(0, 3);
    pintarMonto();
  });
  $$(".wl-step").forEach((b) => b.addEventListener("click", () => {
    const paso = parseInt(b.dataset.step, 10) || 0;
    const tope = Math.max(MIN, st.disponible);
    montoInput.value = String(Math.min(tope, Math.max(MIN, montoVal() + paso)));
    pintarMonto();
  }));
  pills.forEach((p) => p.addEventListener("click", () => {
    montoInput.value = p.dataset.v;
    pintarMonto();
  }));
  $$('input[name="metodo"]').forEach((r) => r.addEventListener("change", () => { pintarNota(); mostrarPane(); }));

  /* ───────── piezas de animación ───────── */
  const DEN = [500, 200, 100, 50, 20, 10, 5, 2, 1];
  function desglose(m) {
    const out = [];
    for (const d of DEN) { while (m >= d && out.length < 12) { out.push(d); m -= d; } }
    return out;
  }
  function pieza(v) {
    const w = document.createElement("div");
    w.className = "rc-piece";
    w.style.setProperty("--r0", `${Math.round(Math.random() * 40 - 20)}deg`);
    w.style.setProperty("--r1", `${Math.round(Math.random() * 12 - 6)}deg`);
    const i = document.createElement("div");
    i.className = `${v >= 20 ? "tq-bill" : "tq-coin"} v-${v}`;
    i.textContent = `$${v}`;
    w.appendChild(i);
    return w;
  }
  function token(rail) {
    const t = document.createElement("i");
    t.className = "wl-token";
    t.textContent = "$";
    t.style.left = "calc(50% - 11px)";
    t.style.transition = reduce ? "none" : "transform .8s linear, opacity .8s ease";
    rail.appendChild(t);
    requestAnimationFrame(() => requestAnimationFrame(() => { t.style.opacity = "1"; t.style.transform = "translateY(98px)"; }));
    setTimeout(() => t.remove(), 900);
  }

  /* ───────── animación: MÁQUINA ───────── */
  async function animMaquina(monto, antes, despues) {
    const p = $('[data-pane="maquina"]');
    const scenes = $$("[data-scene]", p);
    const show = (n) => scenes.forEach((s) => s.classList.toggle("is-on", s.dataset.scene === n));
    const card = $("[data-card]", p), led = $("[data-led]", p), ring = $("[data-ring]", p);
    const flash = $("[data-flash]", p), count = $("[data-mq-count]", p), bar = $("[data-mq-bar]", p);
    count.textContent = antes;
    bar.style.transform = "scaleX(0)";
    show("prompt"); card.dataset.pos = "near"; avisar("Acerque la tarjeta al lector");
    await wait(1300);
    card.dataset.pos = "tap"; await wait(280); card.dataset.pos = "rest";
    ring.classList.remove("is-on"); reflow(ring); ring.classList.add("is-on");
    led.classList.add("is-on");
    show("load"); avisar("Recargando");
    await S.animar(antes, despues, 1900, (v, f) => {
      count.textContent = Math.round(v);
      bar.style.transform = `scaleX(${f})`;
    });
    flash.classList.remove("is-on"); reflow(flash); flash.classList.add("is-on");
    setText("[data-mq-monto]", monto, p); setText("[data-mq-final]", despues, p);
    show("ok"); avisar(`Recarga exitosa. Saldo ${despues} pesos`);
    await wait(1800);
    card.dataset.pos = "out"; led.classList.remove("is-on");
    await wait(600);
  }
  function resetMaquina() {
    const p = $('[data-pane="maquina"]');
    $$("[data-scene]", p).forEach((s) => s.classList.toggle("is-on", s.dataset.scene === "idle"));
    $("[data-card]", p).dataset.pos = "away";
    $("[data-led]", p).classList.remove("is-on");
    $("[data-ring]", p).classList.remove("is-on");
    $("[data-flash]", p).classList.remove("is-on");
    $("[data-mq-bar]", p).style.transform = "scaleX(0)";
    setText("[data-mq-count]", st.saldo, p);
  }

  /* ───────── animación: TAQUILLA ───────── */
  async function animTaquilla(monto, antes, despues) {
    const p = $('[data-pane="taquilla"]');
    const tray = $("[data-tray]", p), box = $("[data-tray-box]", p), status = $("[data-status]", p);
    const ticket = $("[data-ticket]", p), rec = $("[data-tq-recibido]", p);
    const piezas = desglose(monto);
    let acum = 0;
    status.textContent = "Entrega el efectivo al cajero";
    avisar("Entrega el efectivo al cajero");
    for (const v of piezas) {
      tray.appendChild(pieza(v));
      acum += v; rec.textContent = acum;
      await wait(380);
    }
    await wait(500);
    status.textContent = "Contando el efectivo…";
    await wait(800);
    $$(".rc-piece", tray).forEach((n) => n.classList.add("is-scoop"));
    await wait(650);
    tray.innerHTML = "";
    box.classList.remove("is-on"); reflow(box); box.classList.add("is-on");
    status.textContent = "Recargando tu tarjeta…";
    await wait(1000);
    setText("[data-tq-final]", despues, p); setText("[data-tq-total]", monto, p);
    status.textContent = "";
    ticket.classList.add("is-on");
    avisar(`Recarga exitosa. Saldo ${despues} pesos`);
    await wait(1800);
  }
  function resetTaquilla() {
    const p = $('[data-pane="taquilla"]');
    $("[data-tray]", p).innerHTML = "";
    $("[data-tray-box]", p).classList.remove("is-on");
    $("[data-ticket]", p).classList.remove("is-on");
    $("[data-tq-recibido]", p).textContent = "0";
    $("[data-status]", p).textContent = "Entrega el efectivo al cajero";
    setText("[data-tq-final]", st.saldo, p);
  }

  /* ───────── animación: TARJETA BANCARIA ───────── */
  const titulo = (t, s) => {
    const p = $('[data-pane="tarjeta"]');
    const a = $("[data-status-title]", p), b = $("[data-status-sub]", p);
    if (a) a.textContent = t || "";
    if (b) b.textContent = s || "";
  };
  async function animTarjeta(monto, antes, despues) {
    const p = $('[data-pane="tarjeta"]');
    const wl = $("[data-wl]", p), mi = $("[data-mi]", p), shine = $("[data-shine]", p), ident = $("[data-ident]", p);
    const summary = $("[data-summary]", p), prog = $("[data-prog]", p), okb = $("[data-okblock]", p);
    const rail = $("[data-rail]", p), amt = $("[data-wl-amt]", p), bar = $("[data-wl-bar]", p), pct = $("[data-wl-pct]", p);
    const saldoMi = $("[data-wl-saldo]", p);
    titulo("Identificando tarjeta…", "Conectando con tu banco");
    summary.classList.add("is-out"); wl.dataset.state = "active";
    shine.classList.remove("is-on"); reflow(shine); shine.classList.add("is-on");
    await wait(800);
    ident.classList.add("is-on");
    await wait(500);
    wl.dataset.lane = "on"; prog.classList.add("is-on");
    titulo("Transfiriendo…", `$${monto} a tu Tarjeta MI`);
    avisar("Transfiriendo");
    const timer = setInterval(() => token(rail), reduce ? 400 : 170);
    await S.animar(0, monto, 2200, (v, f) => {
      amt.textContent = Math.round(v);
      bar.style.transform = `scaleX(${f})`;
      pct.textContent = `${Math.round(f * 100)}%`;
      saldoMi.textContent = Math.round(antes + (despues - antes) * f);
    });
    clearInterval(timer);
    prog.classList.remove("is-on"); okb.classList.add("is-on");
    mi.classList.remove("is-pulse"); reflow(mi); mi.classList.add("is-pulse");
    titulo("Recarga exitosa", `Saldo $${despues}`);
    avisar(`Recarga exitosa. Saldo ${despues} pesos`);
    await wait(1600);
  }
  function resetTarjeta() {
    const p = $('[data-pane="tarjeta"]');
    const wl = $("[data-wl]", p);
    wl.dataset.state = "idle"; delete wl.dataset.lane;
    $("[data-mi]", p).classList.remove("is-pulse");
    $("[data-shine]", p).classList.remove("is-on");
    $("[data-ident]", p).classList.remove("is-on");
    $("[data-summary]", p).classList.remove("is-out");
    $("[data-prog]", p).classList.remove("is-on");
    $("[data-okblock]", p).classList.remove("is-on");
    $("[data-wl-bar]", p).style.transform = "scaleX(0)";
    $("[data-wl-pct]", p).textContent = "0%";
    $("[data-wl-amt]", p).textContent = "0";
    $("[data-rail]", p).innerHTML = '<i class="wl-rail-line"></i>';
    setText("[data-wl-saldo]", st.saldo, p);
    titulo("Todo listo", "Revisa el resumen y pulsa «Recargar»");
  }

  const ANIM = { maquina: animMaquina, taquilla: animTaquilla, tarjeta: animTarjeta };

  /* ───────── resultado ───────── */
  function agregarMov(m) {
    const box = $("[data-movs]");
    if (!box || !m) return;
    $$(":scope > p", box).forEach((n) => n.remove());
    const el = document.createElement("div");
    el.className = "mov mov-new";
    el.innerHTML = `<span>+</span><div class="min-w-0"><p class="truncate text-sm text-white">${esc(m.titulo)}</p><p class="text-xs">${esc(m.detalle)}</p></div><div class="text-right"><p class="font-display text-emerald-300">+$${esc(m.monto)}</p></div>`;
    box.prepend(el);
  }

  async function aplicarSaldo(d, antes, monto) {
    st.saldo = d.saldo; st.disponible = d.disponible;
    setText("[data-disponible]", d.disponible);
    if (meter) meter.style.width = `${d.porcentaje}%`;
    if (badge) {
      badge.textContent = `+$${monto}`; badge.hidden = false;
      badge.classList.remove("is-on"); reflow(badge); badge.classList.add("is-on");
    }
    if (numBox) { numBox.classList.remove("num-flash"); reflow(numBox); numBox.classList.add("num-flash"); }
    await S.animar(antes, d.saldo, 900, (v) => S.pintar(v));
    S.pintar(d.saldo);
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (st.busy) return;
    const v = validar();
    if (!v.ok) { if (hint) { hint.textContent = v.msg; hint.classList.add("is-error"); } return; }

    st.busy = true;
    showBanner("");
    const metodo = metodoActual(), monto = montoVal();
    const datos = new FormData(form);           // se arma ANTES de bloquear (los campos deshabilitados no se envían)
    bloquear(true);

    let d;
    try {
      const r = await fetch(form.action, {
        method: "POST", body: datos, credentials: "same-origin",
        headers: { "X-Requested-With": "XMLHttpRequest" },
      });
      d = await r.json();
    } catch (err) {
      d = { ok: false, error: "No se pudo contactar al servidor." };
    }
    if (d.token && tokenInput) tokenInput.value = d.token;
    if (!d.ok) { showBanner(d.error || "No se pudo completar la recarga."); bloquear(false); st.busy = false; return; }

    const antes = st.saldo;
    await ANIM[metodo](monto, antes, d.saldo);
    await aplicarSaldo(d, antes, monto);
    agregarMov(d.mov);
    if (actions) actions.hidden = false;
    st.busy = false;
  });

  $("[data-rc-again]")?.addEventListener("click", () => {
    resetMaquina(); resetTaquilla(); resetTarjeta();
    if (actions) actions.hidden = true;
    if (badge) badge.hidden = true;
    bloquear(false);
    const hayCupo = st.disponible >= MIN;
    if (body) body.hidden = !hayCupo;
    if (lleno) lleno.hidden = hayCupo;
    if (hayCupo && montoVal() > st.disponible) montoInput.value = String(st.disponible - (st.disponible % 10) || MIN);
    pintarMonto();
  });

  /* ───────── arranque ───────── */
  pintarNota();
  mostrarPane();
  pintarMonto();
  resetTarjeta();
})();
