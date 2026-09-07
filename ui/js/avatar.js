// ==========================================================================
// NÚCLEO DE VIOLETA — poliedro wireframe en 3D real, sin librerías.
//
// Antes esto era una figura humana dibujada con curvas. Funcionaba como busto,
// pero pedirle manos y piernas la volvía torpe: una figura entera es dibujo de
// figura, y las curvas paramétricas no lo dan barato.
//
// Esto es otra cosa: un icosaedro que gira, respira y se deforma según lo que
// Violeta esté haciendo. Se lee como "una inteligencia pensando" sin fingir un
// cuerpo, y el movimiento es información, no adorno — cada estado tiene su
// forma, su color y su ritmo.
//
// API pública:  window.violetaAvatar.setEstado('pensando')
// Estados: reposo | pensando | hablando | ejecutando | error
// ==========================================================================

(function () {
  const C = { cian: '#22D3EE', violeta: '#7C5CFF', rosa: '#F0ABFC',
              verde: '#34D399', rojo: '#F43F5E' };

  const ESTADOS = {
    reposo: {
      txt: 'LISTA', color: C.cian, giro: 0.22, pulso: 0.5,
      caos: 0.04, anillos: 0.5, part: 22, glitch: 0.002, escala: 1,
    },
    pensando: {
      txt: 'PENSANDO', color: C.violeta, giro: 0.85, pulso: 1.6,
      caos: 0.34, anillos: 1.8, part: 60, glitch: 0.008, escala: 1.05,
    },
    hablando: {
      txt: 'HABLANDO', color: C.rosa, giro: 0.35, pulso: 2.6,
      caos: 0.10, anillos: 0.9, part: 34, glitch: 0.003, escala: 1.02,
    },
    ejecutando: {
      txt: 'EJECUTANDO', color: C.verde, giro: 1.5, pulso: 1.2,
      caos: 0.55, anillos: 2.6, part: 78, glitch: 0.02, escala: 1.1,
    },
    error: {
      txt: 'ERROR', color: C.rojo, giro: 0.15, pulso: 0.8,
      caos: 0.8, anillos: 0.3, part: 16, glitch: 0.14, escala: 0.94,
    },
  };

  const cv = document.getElementById('avatar-canvas');
  if (!cv) { console.warn('[avatar] falta #avatar-canvas'); return; }
  const cx = cv.getContext('2d');

  // EL LIENZO SE MIDE SOLO, Y EL DIBUJO NO SE ENTERA.
  //
  // Antes el buffer eran 420x560 fijos y el CSS le pedia 200px de ancho
  // dentro de un contenedor con `max-width: 128px`: el dibujo se salia 72px
  // de su caja, y por eso se veia pegado a la derecha. Al ampliar el panel no
  // crecia, porque nada le decia que habia mas sitio.
  //
  // La solucion no toca una sola linea de geometria: W y H siguen siendo el
  // espacio LOGICO de 420x560 en el que estan escritos el icosaedro, el
  // suelo y las particulas. Lo que cambia es el buffer real del canvas
  // --ancho del contenedor por devicePixelRatio, para que se vea nitido-- y
  // una transformacion de escala que traduce de uno al otro. Se reaplica en
  // cada fotograma, asi que ningun save/restore del dibujo puede perderla.
  const W = 420, H = 560;
  const CX = W / 2, CY = H * 0.42;     // centro, en el espacio logico

  function medir() {
    const caja = cv.parentElement;
    const ancho = Math.max(140, Math.round(caja ? caja.clientWidth : 320));
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const buffer = Math.round(ancho * dpr);
    if (cv.width === buffer) return;
    cv.width = buffer;
    cv.height = Math.round(buffer * H / W);
  }

  function encajar() {
    const k = cv.width / W;
    cx.setTransform(k, 0, 0, k, 0, 0);
  }

  let estado = 'reposo', t = 0, volverA = null;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Los parámetros se interpolan hacia el estado destino: los cambios se ven
  // como una transición, no como un corte.
  const act = { ...ESTADOS.reposo };

  // --- Icosaedro: 12 vértices, 30 aristas ---------------------------------
  const PHI = (1 + Math.sqrt(5)) / 2;
  const VERTICES = [
    [-1, PHI, 0], [1, PHI, 0], [-1, -PHI, 0], [1, -PHI, 0],
    [0, -1, PHI], [0, 1, PHI], [0, -1, -PHI], [0, 1, -PHI],
    [PHI, 0, -1], [PHI, 0, 1], [-PHI, 0, -1], [-PHI, 0, 1],
  ].map(function (v) {
    const n = Math.hypot(v[0], v[1], v[2]);
    return [v[0] / n, v[1] / n, v[2] / n];
  });

  // En un icosaedro normalizado las aristas son los pares más cercanos.
  const ARISTAS = [];
  for (let i = 0; i < 12; i++) {
    for (let j = i + 1; j < 12; j++) {
      const d = Math.hypot(VERTICES[i][0] - VERTICES[j][0],
                           VERTICES[i][1] - VERTICES[j][1],
                           VERTICES[i][2] - VERTICES[j][2]);
      if (d < 1.2) ARISTAS.push([i, j]);
    }
  }

  // Semilla fija por vértice: el caos deforma, pero siempre igual para el mismo
  // vértice. Si fuera aleatorio por fotograma temblaría como ruido de televisión.
  const SEMILLA = VERTICES.map(function (_, i) { return i * 2.399963; });

  const R = 96;                        // radio base
  // CX y CY los fija medir(): cambian con el tamaño del panel.
  const CAMARA = 3.2;                  // distancia, para la perspectiva

  function rotar(v, ax, ay) {
    let x = v[0], y = v[1], z = v[2];
    let c = Math.cos(ay), s = Math.sin(ay);
    const x2 = x * c - z * s; z = x * s + z * c; x = x2;
    c = Math.cos(ax); s = Math.sin(ax);
    const y2 = y * c - z * s; z = y * s + z * c; y = y2;
    return [x, y, z];
  }

  function proyectar(v) {
    const f = CAMARA / (CAMARA - v[2]);   // lo cercano se ve más grande
    return { x: CX + v[0] * R * f, y: CY + v[1] * R * f, z: v[2] };
  }

  const particulas = Array.from({ length: 80 }, function () {
    return {
      x: Math.random() * W, y: Math.random() * H,
      v: 0.2 + Math.random() * 1.2, r: 0.5 + Math.random() * 1.5,
      a: 0.08 + Math.random() * 0.45,
    };
  });

  function trazo(color, ancho, blur, alfa) {
    cx.strokeStyle = color; cx.lineWidth = ancho;
    cx.shadowColor = color; cx.shadowBlur = blur; cx.globalAlpha = alfa;
  }

  function fondo() {
    cx.fillStyle = '#05060d';
    cx.fillRect(0, 0, W, H);
    // Rejilla en perspectiva, muy tenue: da suelo sin robar protagonismo.
    cx.save(); trazo(act.color, 1, 6, 0.10);
    const hy = H * 0.80;
    for (let i = 0; i < 8; i++) {
      const y = hy + Math.pow(i / 7, 2.2) * (H - hy);
      cx.beginPath(); cx.moveTo(0, y); cx.lineTo(W, y); cx.stroke();
    }
    for (let i = -5; i <= 5; i++) {
      cx.beginPath(); cx.moveTo(CX + i * 18, hy); cx.lineTo(CX + i * 170, H); cx.stroke();
    }
    cx.restore();
  }

  function pintarParticulas() {
    cx.save(); cx.shadowColor = act.color;
    const n = Math.round(act.part);
    for (let i = 0; i < n; i++) {
      const p = particulas[i];
      p.y -= p.v * (0.4 + act.giro);
      if (p.y < -4) { p.y = H + 4; p.x = Math.random() * W; }
      cx.globalAlpha = p.a; cx.shadowBlur = 8; cx.fillStyle = act.color;
      cx.beginPath(); cx.arc(p.x, p.y, p.r, 0, Math.PI * 2); cx.fill();
    }
    cx.restore();
  }

  function anillos(gl) {
    // Tres órbitas en planos distintos. Giran más rápido cuanto más ocupada está.
    cx.save();
    for (let a = 0; a < 3; a++) {
      const fase = t * 0.006 * (0.4 + act.anillos) + a * 2.1;
      const rx = R * (1.45 + a * 0.16);
      const ry = rx * (0.16 + 0.30 * Math.abs(Math.sin(fase)));
      const inc = fase * 0.7 + a;
      trazo(act.color, 1.1, 10, 0.13 + 0.16 * Math.abs(Math.cos(fase)));
      cx.beginPath();
      cx.ellipse(CX + gl, CY, rx, ry, inc, 0, Math.PI * 2);
      cx.stroke();

      // Un punto recorriendo la órbita: se lee como proceso en marcha.
      const ang = fase * 2.4 + a;
      const ex = Math.cos(ang) * rx, ey = Math.sin(ang) * ry;
      const px = CX + gl + ex * Math.cos(inc) - ey * Math.sin(inc);
      const py = CY + ex * Math.sin(inc) + ey * Math.cos(inc);
      cx.globalAlpha = 0.85; cx.shadowBlur = 16; cx.fillStyle = act.color;
      cx.beginPath(); cx.arc(px, py, 2.2, 0, Math.PI * 2); cx.fill();
    }
    cx.restore();
  }

  function poliedro(color, gl) {
    const ax = t * 0.004 * act.giro, ay = t * 0.006 * act.giro;
    const respira = 1 + Math.sin(t * 0.02) * 0.035;

    // Cada vértice se aleja o acerca del centro según el caos del estado:
    // en reposo es casi una esfera, ejecutando es un erizo.
    const puntos = VERTICES.map(function (v, i) {
      const d = (1 + act.caos * Math.sin(t * 0.03 + SEMILLA[i] * 3) * 0.55)
                * respira * act.escala;
      return proyectar(rotar([v[0] * d, v[1] * d, v[2] * d], ax, ay));
    });

    cx.save();
    // Aristas: la profundidad marca el brillo, así se lee el volumen.
    for (const par of ARISTAS) {
      const a = puntos[par[0]], b = puntos[par[1]];
      const prof = ((a.z + b.z) / 2 + 1) / 2;      // 0 lejos .. 1 cerca
      trazo(color, 0.7 + 0.9 * prof, 8, 0.12 + 0.55 * prof);
      cx.beginPath();
      cx.moveTo(a.x + gl, a.y); cx.lineTo(b.x + gl, b.y);
      cx.stroke();
    }
    // Vértices
    for (const p of puntos) {
      const prof = (p.z + 1) / 2;
      cx.globalAlpha = 0.25 + 0.7 * prof;
      cx.shadowBlur = 14; cx.shadowColor = color; cx.fillStyle = '#fff';
      cx.beginPath(); cx.arc(p.x + gl, p.y, 1.1 + 1.6 * prof, 0, Math.PI * 2);
      cx.fill();
    }
    cx.restore();
  }

  function nucleo() {
    // El corazón. Hablando late con la voz; el resto del tiempo, respira.
    const pulso = estado === 'hablando'
      ? 0.55 + 0.45 * Math.abs(Math.sin(t * 0.11))
      : 0.55 + 0.22 * Math.sin(t * 0.02 * act.pulso);
    const r = 34 * pulso * act.escala;
    const g = cx.createRadialGradient(CX, CY, 0, CX, CY, r);
    g.addColorStop(0, '#ffffff');
    g.addColorStop(0.25, act.color);
    g.addColorStop(1, 'transparent');
    cx.save();
    cx.globalAlpha = 0.5; cx.shadowBlur = 0; cx.fillStyle = g;
    cx.beginPath(); cx.arc(CX, CY, r, 0, Math.PI * 2); cx.fill();
    cx.restore();
  }

  function barrido() {
    const y = (t * (0.6 + act.anillos * 1.6)) % (H + 120) - 60;
    const g = cx.createLinearGradient(0, y - 30, 0, y + 30);
    g.addColorStop(0, 'transparent');
    g.addColorStop(0.5, act.color + '26');
    g.addColorStop(1, 'transparent');
    cx.save(); cx.globalAlpha = 0.8; cx.fillStyle = g;
    cx.fillRect(0, y - 30, W, 60); cx.restore();

    cx.save(); cx.globalAlpha = 0.05; cx.fillStyle = '#000';
    for (let i = 0; i < H; i += 3) cx.fillRect(0, i, W, 1);
    cx.restore();
  }

  function acercar(destino) {
    // Los cambios se ven como transición, no como corte.
    const k = 0.06;
    ['giro', 'pulso', 'caos', 'anillos', 'part', 'glitch', 'escala'].forEach(function (campo) {
      act[campo] += (destino[campo] - act[campo]) * k;
    });
    act.color = destino.color;   // el color sí cambia de golpe: es una señal
  }

  function frame() {
    // Medir y encajar ANTES de dibujar. `cv.width = ...` resetea la
    // transformacion, y el dibujo hace save/restore por su cuenta: aplicarla
    // aqui cada fotograma es lo que la vuelve inmune a las dos cosas.
    medir();
    encajar();
    acercar(ESTADOS[estado] || ESTADOS.reposo);
    t += reduce ? 0.3 : 1;

    const gl = Math.random() < act.glitch ? (Math.random() - 0.5) * 26 : 0;

    cx.clearRect(0, 0, W, H);
    fondo();
    pintarParticulas();
    anillos(gl);

    // Aberración cromática: una copia desplazada en modo aditivo.
    cx.globalCompositeOperation = 'lighter';
    cx.save(); cx.translate(-1.8 + gl * 0.4, 0);
    poliedro(estado === 'error' ? C.rojo : C.violeta, 0);
    cx.restore();
    cx.save(); cx.translate(1.8 - gl * 0.4, 0);
    poliedro(act.color, gl);
    cx.restore();
    cx.globalCompositeOperation = 'source-over';

    nucleo();
    barrido();

    cx.globalAlpha = 1; cx.shadowBlur = 0;
    if (!document.hidden) requestAnimationFrame(frame);
    else setTimeout(frame, 300);     // no quemar CPU con la pestaña oculta
  }

  window.violetaAvatar = {
    setEstado: function (nuevo, msVolver) {
      if (!ESTADOS[nuevo]) return;
      estado = nuevo;
      const el = document.getElementById('avatar-estado');
      if (el) el.textContent = ESTADOS[nuevo].txt;
      clearTimeout(volverA);
      if (msVolver) {
        volverA = setTimeout(function () { window.violetaAvatar.setEstado('reposo'); }, msVolver);
      }
    },
    getEstado: function () { return estado; },
  };

  frame();
})();
