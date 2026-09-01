// Avatar procedural de Violeta — wireframe cyberpunk, sin imágenes.
// API pública:  window.violetaAvatar.setEstado('pensando')
// Estados: reposo | pensando | hablando | ejecutando | error

(function () {
  const C = { cyan: '#05d9e8', violet: '#a86cff', rose: '#ff2a6d', warm: '#ffc2e8' };

  const ESTADOS = {
    reposo:     { txt: 'EN REPOSO',  acento: C.cyan,   vel: .55, part: 26, barrido: .10, glitch: .004 },
    pensando:   { txt: 'PENSANDO',   acento: C.violet, vel: 1.5, part: 62, barrido: .38, glitch: .010 },
    hablando:   { txt: 'HABLANDO',   acento: C.warm,   vel: 1.0, part: 38, barrido: .16, glitch: .004 },
    ejecutando: { txt: 'EJECUTANDO', acento: C.cyan,   vel: 2.1, part: 80, barrido: .55, glitch: .014 },
    error:      { txt: 'ERROR',      acento: C.rose,   vel: .8,  part: 20, barrido: .22, glitch: .10  },
  };

  const cv = document.getElementById('avatar-canvas');
  if (!cv) { console.warn('[avatar] falta #avatar-canvas'); return; }
  const cx = cv.getContext('2d');
  const W = 480, H = 640;
  cv.width = W; cv.height = H;

  let estado = 'reposo', t = 0, parpadeo = 0, proxParpadeo = 150, volverA = null;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  const TOP = H * 0.035, ALTO = H * 0.92;
  const CHIN = 0.205, HOMBRO = 0.345;

  // Perfil femenino joven. u: 0 = coronilla, 1 = base.
  // Cabeza pequeña respecto al cuerpo (~5 cabezas) = silueta alta y joven.
  function perfil(u) {
    if (u < 0.012) return 0;
    if (u <= 0.078) { const k = (u - 0.012) / 0.066; return 16 + 33 * Math.sin(k * Math.PI / 2); }
    if (u <= 0.132) return 49 + 2 * Math.sin((u - 0.078) / 0.054 * Math.PI);
    if (u <= CHIN)  { const k = (u - 0.132) / (CHIN - 0.132); return 8 + 42 * Math.pow(1 - k, 1.55); }
    // Cuello corto: iba de 0.205 a 0.285 (casi media cabeza de largo) y la
    // hacía parecer una jirafa. Ahora acaba en 0.245.
    if (u <= 0.245) { const k = (u - CHIN) / 0.04; return 19 - 2 * k; }
    if (u <= HOMBRO){ const k = (u - 0.245) / 0.10; return 17 + 76 * Math.pow(k, .74); }
    if (u <= 0.485) { const k = (u - HOMBRO) / 0.14; return 93 - 7 * k + 6 * Math.sin(k * Math.PI); }
    if (u <= 0.625) { const k = (u - 0.485) / 0.14; return 92 - 33 * Math.pow(k, .90); }
    if (u <= 0.775) { const k = (u - 0.625) / 0.15; return 59 + 25 * Math.sin(k * Math.PI * 0.60); }
    const k = (u - 0.775) / 0.225; return 82 * (1 - k * 0.50);
  }

  const particulas = Array.from({ length: 90 }, () => ({
    x: Math.random() * W, y: Math.random() * H, v: .25 + Math.random() * 1.1,
    r: .5 + Math.random() * 1.5, a: .1 + Math.random() * .5,
  }));

  const trazo = (c, w, b, a) => { cx.strokeStyle = c; cx.lineWidth = w; cx.shadowColor = c; cx.shadowBlur = b; cx.globalAlpha = a; };
  const py = (u, resp) => TOP + u * ALTO + resp * 2.2;

  function suelo(cfg) {
    cx.save(); trazo(cfg.acento, 1, 8, .15);
    const hy = H * 0.82;
    for (let i = 0; i < 9; i++) { const y = hy + Math.pow(i / 8, 2.1) * (H - hy); cx.beginPath(); cx.moveTo(0, y); cx.lineTo(W, y); cx.stroke(); }
    for (let i = -6; i <= 6; i++) { cx.beginPath(); cx.moveTo(W / 2 + i * 20, hy); cx.lineTo(W / 2 + i * 185, H); cx.stroke(); }
    cx.restore();
  }

  function cuerpo(cfg, resp, dx) {
    cx.save();
    const onda = (t * 0.004 * cfg.vel) % 1.6;   // onda de materializacion

    for (let i = 0; i <= 60; i++) {
      const u = i / 60, hw = perfil(u) * (1 + resp * 0.010);
      if (hw <= 1) continue;
      const cerca = 1 - Math.min(1, Math.abs(u - (onda - 0.3)) * 3.4);
      const brillo = .10 + .26 * Math.pow(1 - Math.abs(u - .14) / .95, 3) + .30 * Math.max(0, cerca);
      trazo(cfg.acento, 1, 7, Math.min(.9, brillo));
      cx.beginPath(); cx.ellipse(W / 2 + dx, py(u, resp), hw, hw * 0.17, 0, 0, Math.PI * 2); cx.stroke();
    }

    trazo(cfg.acento, 1.7, 17, .66);
    for (const s of [-1, 1]) {
      cx.beginPath();
      for (let i = 0; i <= 120; i++) {
        const u = i / 120, hw = perfil(u) * (1 + resp * 0.010);
        const x = W / 2 + dx + s * hw, y = py(u, resp);
        i ? cx.lineTo(x, y) : cx.moveTo(x, y);
      }
      cx.stroke();
    }

    trazo(cfg.acento, 1.2, 11, .46);
    for (const s of [-1, 1]) {
      cx.beginPath();
      cx.ellipse(W / 2 + dx + s * 35, py(0.418, resp), 30, 23, s * 0.20, Math.PI * 0.06, Math.PI * 0.99);
      cx.stroke();
    }

    // BRAZOS. Sin manos a proposito: esto es un BUSTO. Probamos a anadirle
    // manos y piernas y salio peor — una figura entera pide dibujo de figura,
    // que las curvas parametricas no dan barato. Un busto bien hecho vale mas
    // que un cuerpo entero torpe.
    trazo(cfg.acento, 1.2, 11, .42);
    for (const s of [-1, 1]) {
      cx.beginPath();
      for (let i = 0; i <= 34; i++) {
        const k = i / 34, u = HOMBRO + k * 0.46;
        cx.lineTo(W / 2 + dx + s * (perfil(u) * 1.05 + 7 * Math.sin(k * Math.PI * 0.9)), py(u, resp));
      }
      cx.stroke();
    }

    // PELO tipo bob. Dos arreglos sobre la version anterior:
    //  - Arranca en la CORONILLA (u=0.010) pegado al craneo, no mas abajo y mas
    //    ancho: por eso antes se le veia la coronilla pelada.
    //  - Termina justo bajo la mandibula, no por la cintura.
    trazo(cfg.acento, 1.05, 10, .34);
    for (let m = 0; m < 20; m++) {
      const s = m < 10 ? -1 : 1, k = (m % 10) / 9;
      cx.beginPath();
      for (let i = 0; i <= 46; i++) {
        const pp = i / 46;
        const u = 0.010 + pp * 0.25;
        const craneo = perfil(Math.min(u, 0.132)) || 20;
        const ancho = u < 0.14
          ? craneo * (1.05 + k * 0.10)
          : (49 + (u - 0.14) * 42) * (1.02 + k * 0.10);
        const onda = u < 0.14 ? 0
          : Math.sin(t * 0.03 * cfg.vel + i * 0.19 + m * 1.1) * (u - 0.14) * 42;
        cx.lineTo(W / 2 + dx + s * ancho + onda * s, py(u, resp));
      }
      cx.stroke();
    }
    // Flequillo: dos trazos cortos sobre la frente, el toque cyborg.
    trazo(cfg.acento, 1.2, 10, .40);
    for (const s of [-1, 1]) {
      cx.beginPath();
      cx.moveTo(W / 2 + dx + s * 47, py(0.052, resp));
      cx.quadraticCurveTo(W / 2 + dx + s * 27, py(0.090, resp),
                          W / 2 + dx + s * 5, py(0.078, resp));
      cx.stroke();
    }


    const abierto = parpadeo > 0 ? 0.10 : 1;
    const oy = py(0.118, resp);
    for (const s of [-1, 1]) {
      const ox = W / 2 + dx + s * 21;
      trazo(cfg.acento, 2, 19, .92);
      cx.beginPath();
      cx.moveTo(ox - 13, oy);
      cx.quadraticCurveTo(ox, oy - 10.5 * abierto, ox + 13, oy);
      cx.quadraticCurveTo(ox, oy + 7.5 * abierto, ox - 13, oy);
      cx.stroke();
      if (abierto > .5) {
        cx.fillStyle = '#fff'; cx.shadowBlur = 24; cx.globalAlpha = .95;
        cx.beginPath(); cx.arc(ox, oy, 2.5, 0, Math.PI * 2); cx.fill();
      }
      trazo(cfg.acento, 1, 8, .40);
      cx.beginPath(); cx.moveTo(ox - 13, oy - 12.5);
      cx.quadraticCurveTo(ox, oy - 17.5, ox + 13.5, oy - 11); cx.stroke();
    }
    trazo(cfg.acento, 1, 7, .28);
    cx.beginPath(); cx.moveTo(W / 2 + dx, oy + 3.5); cx.lineTo(W / 2 + dx - 2.5, py(0.163, resp)); cx.stroke();
    trazo(cfg.acento, 1.3, 10, .44);
    const ly = py(0.180, resp);
    cx.beginPath(); cx.moveTo(W / 2 + dx - 9, ly);
    cx.quadraticCurveTo(W / 2 + dx, ly + 4, W / 2 + dx + 9, ly); cx.stroke();

    const pulso = estado === 'hablando'
      ? .55 + .45 * Math.abs(Math.sin(t * 0.13))
      : .55 + .25 * Math.sin(t * 0.035 * cfg.vel);
    const ny = py(0.445, resp);
    const g = cx.createRadialGradient(W / 2 + dx, ny, 0, W / 2 + dx, ny, 42 * pulso);
    g.addColorStop(0, cfg.acento); g.addColorStop(.35, cfg.acento + '66'); g.addColorStop(1, 'transparent');
    cx.globalAlpha = .52; cx.shadowBlur = 0; cx.fillStyle = g;
    cx.beginPath(); cx.arc(W / 2 + dx, ny, 42 * pulso, 0, Math.PI * 2); cx.fill();
    cx.restore();
  }

  function dibujarParticulas(cfg) {
    cx.save(); cx.shadowColor = cfg.acento;
    for (let i = 0; i < cfg.part; i++) {
      const p = particulas[i]; p.y -= p.v * cfg.vel;
      if (p.y < -4) { p.y = H + 4; p.x = Math.random() * W; }
      cx.globalAlpha = p.a; cx.shadowBlur = 8; cx.fillStyle = cfg.acento;
      cx.beginPath(); cx.arc(p.x, p.y, p.r, 0, Math.PI * 2); cx.fill();
    }
    cx.restore();
  }

  function barrido(cfg) {
    const y = (t * (1.1 + cfg.barrido * 7)) % (H + 140) - 70;
    const g = cx.createLinearGradient(0, y - 34, 0, y + 34);
    g.addColorStop(0, 'transparent'); g.addColorStop(.5, cfg.acento + '2e'); g.addColorStop(1, 'transparent');
    cx.save(); cx.globalAlpha = .85; cx.fillStyle = g; cx.fillRect(0, y - 34, W, 68); cx.restore();
    cx.save(); cx.globalAlpha = .05; cx.fillStyle = '#000';
    for (let i = 0; i < H; i += 3) cx.fillRect(0, i, W, 1);
    cx.restore();
  }

  function frame() {
    const cfg = ESTADOS[estado] || ESTADOS.reposo;
    t += reduce ? 0.25 : 1;
    if (--proxParpadeo <= 0) { parpadeo = 7; proxParpadeo = 180 + Math.random() * 220; }
    if (parpadeo > 0) parpadeo--;
    const resp = Math.sin(t * 0.017 * cfg.vel) * 2.6;
    const glitch = Math.random() < cfg.glitch ? (Math.random() - .5) * 22 : 0;

    cx.clearRect(0, 0, W, H); cx.fillStyle = '#04040a'; cx.fillRect(0, 0, W, H);
    suelo(cfg); dibujarParticulas(cfg);

    cx.globalCompositeOperation = 'lighter';
    cx.save(); cx.translate(-1.6 + glitch * 0.5, 0);
    cuerpo({ ...cfg, acento: estado === 'error' ? C.rose : C.violet }, resp, 0); cx.restore();
    cx.save(); cx.translate(1.6 - glitch * 0.5, 0);
    cuerpo(cfg, resp, glitch); cx.restore();
    cx.globalCompositeOperation = 'source-over';

    barrido(cfg);
    cx.globalAlpha = 1; cx.shadowBlur = 0;

    if (!document.hidden) requestAnimationFrame(frame);
    else setTimeout(frame, 300);   // no quemar CPU con la pestaña oculta
  }

  window.violetaAvatar = {
    setEstado(nuevo, msVolver) {
      if (!ESTADOS[nuevo]) return;
      estado = nuevo;
      const el = document.getElementById('avatar-estado');
      if (el) el.textContent = ESTADOS[nuevo].txt;
      clearTimeout(volverA);
      if (msVolver) volverA = setTimeout(() => window.violetaAvatar.setEstado('reposo'), msVolver);
    },
    getEstado() { return estado; },
  };

  frame();
})();
