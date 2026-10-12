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

  // LOS PULSOS: «modos de secuencia», pero cada modo SIGNIFICA algo.
  //
  // Alfa lo pidió como las luces de navidad, con modos distintos. Le añado la
  // condición que hace que no sea adorno: cada modo tiene que poder leerse.
  // Si «pensando» y «hablando» se movieran igual, el avatar sería un
  // salvapantallas bonito; moviéndose al revés uno del otro, se sabe en qué
  // anda sin leer el rótulo.
  //
  //   ritmo    cuántos pulsos nacen por fotograma
  //   veloz    cuánto avanzan por fotograma, en fracción de arista
  //   hacia    'dentro' converge al centro · 'fuera' se escapa · 'ronda' da la
  //            vuelta por la estructura · 'muere' se apaga a medio camino
  //   estela   cuánto rastro deja detrás
  const ESTADOS = {
    reposo: {
      txt: 'LISTA', color: C.cian, giro: 0.22, pulso: 0.5,
      caos: 0.04, anillos: 0.5, part: 22, glitch: 0.002, escala: 1,
      // Un latido lento que sube. Está quieta, no apagada.
      ritmo: 0.055, veloz: 0.010, hacia: 'fuera', estela: 0.30,
    },
    pensando: {
      txt: 'PENSANDO', color: C.violeta, giro: 0.85, pulso: 1.6,
      caos: 0.34, anillos: 1.8, part: 60, glitch: 0.008, escala: 1.05,
      // HACIA DENTRO: pensar es recoger. Muchos y rápidos, convergiendo.
      ritmo: 0.42, veloz: 0.028, hacia: 'dentro', estela: 0.55,
    },
    hablando: {
      txt: 'HABLANDO', color: C.rosa, giro: 0.35, pulso: 2.6,
      caos: 0.10, anillos: 0.9, part: 34, glitch: 0.003, escala: 1.02,
      // HACIA FUERA: hablar es emitir. Es el mismo gesto del revés.
      ritmo: 0.34, veloz: 0.022, hacia: 'fuera', estela: 0.45,
    },
    ejecutando: {
      txt: 'EJECUTANDO', color: C.verde, giro: 1.5, pulso: 1.2,
      caos: 0.55, anillos: 2.6, part: 78, glitch: 0.02, escala: 1.1,
      // RONDA: una corriente recorriendo un circuito. Está trabajando.
      ritmo: 0.60, veloz: 0.045, hacia: 'ronda', estela: 0.70,
    },
    error: {
      txt: 'ERROR', color: C.rojo, giro: 0.15, pulso: 0.8,
      caos: 0.8, anillos: 0.3, part: 16, glitch: 0.14, escala: 0.94,
      // MUERE: los pulsos arrancan y se apagan a mitad. Se ve el fallo.
      ritmo: 0.20, veloz: 0.030, hacia: 'muere', estela: 0.20,
    },
    parada: {
      // El estado que faltaba desde que existe el botón de STOP: Alfa paró y
      // el avatar seguía pensando, que es contarle otra cosa de la que pasó.
      txt: 'PARADA', color: '#F59E0B', giro: 0.10, pulso: 0.4,
      caos: 0.05, anillos: 0.2, part: 12, glitch: 0.004, escala: 0.97,
      ritmo: 0.0, veloz: 0.004, hacia: 'muere', estela: 0.15,
    },
    dormida: {
      // Con la RAM liberada. Una Violeta dormida que parece despierta es peor
      // que no tener el botón: Alfa escribe y no pasa nada.
      txt: 'DORMIDA', color: '#64748B', giro: 0.05, pulso: 0.25,
      caos: 0.02, anillos: 0.1, part: 6, glitch: 0, escala: 0.9,
      ritmo: 0.012, veloz: 0.006, hacia: 'dentro', estela: 0.10,
    },
    nube: {
      // DORMIDA PERO TRABAJANDO. El 12 de octubre de 2026 Alfa estaba en modo
      // agente con gpt-oss:120b-cloud, creando carpetas y escribiendo
      // ficheros, y este panel decía DORMIDA en gris. Sus palabras: «aparece
      // en gris como cuando está dormida, pero ahí está trabajando».
      //
      // Azul cielo porque las otras siete casillas de la paleta están
      // ocupadas --cian, violeta, rosa, verde, rojo, ámbar y gris-- y el azul
      // es la única familia libre; que además se lea como «nube» es suerte.
      //
      // Y EL MOVIMIENTO DICE EL RESTO, que es lo que el color solo no puede:
      // los pulsos se ESCAPAN del cuerpo y dejan estela larga. El trabajo está
      // ocurriendo en otro sitio, y eso se ve sin leer el rótulo. «Lista»
      // también va hacia fuera, pero lenta y sin rastro: aquí se nota que algo
      // sale. La escala no se encoge como en dormida porque no está apagada.
      txt: 'NUBE', color: '#60A5FA', giro: 0.30, pulso: 0.9,
      caos: 0.04, anillos: 0.35, part: 12, glitch: 0, escala: 1.0,
      ritmo: 0.18, veloz: 0.020, hacia: 'fuera', estela: 0.65,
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

  // ========================================================================
  // EL SUELO COMO CARRETERA
  //
  // Alfa, 11 de septiembre: «cuando esté haciendo búsquedas o trabajando
  // debería empezar a pasar el plano de abajo, el piso del avatar, a pasar
  // rápido, como a girar o pasar como una carretera: eso le da velocidad a la
  // aplicación».
  //
  // Apunté que la rejilla «ya se desplaza» y era falso: existe y está QUIETA,
  // sus líneas están en posiciones fijas. Se vio abriendo el archivo.
  //
  // LO QUE HACE QUE ESTO NO SEA UN ADORNO
  //
  // La velocidad son los **tok/s de verdad** que cuenta el motor, no un número
  // elegido para que quede bien. Así el suelo no sugiere velocidad: la mide.
  // Es un velocímetro, y se puede mirar para saber si hoy va lenta.
  //
  // Y cuando NO se sabe el ritmo —un backend que no da cuentas, o la primera
  // respuesta antes de que llegue ninguna— el suelo se mueve a un paso fijo y
  // tranquilo. Eso no es fingir: que está trabajando es un hecho que sí
  // sabemos; lo que no sabemos es a cuánto. Un suelo parado mientras genera
  // diría algo falso, y uno a toda velocidad, también.
  const TOK_S_LLENO = 30;     // medido: ornith a 33 tok/s es su techo aquí
  const PASO_SIN_DATO = 0.35; // «trabajando, ritmo desconocido»
  const SUELO_MAX = 0.055;    // por fotograma; más marea
  let suelo = 0;              // la fase, lo único que se acumula

  function velocidadSuelo() {
    // Solo corre cuando hay trabajo. En reposo una carretera en marcha sería
    // el salvapantallas que Alfa NO pidió.
    if (estado !== 'pensando' && estado !== 'hablando' && estado !== 'ejecutando') {
      return 0;
    }
    let k = PASO_SIN_DATO;
    // Son los tok/s de la respuesta ANTERIOR, y no hay forma de que sean otra
    // cosa: el ritmo de la que se está generando no se sabe hasta que acaba.
    // Vale igual porque lo que mide es esta máquina con este modelo, que es
    // lo que no cambia entre una respuesta y la siguiente. Lo que sí se nota
    // —y es el sentido de todo esto— es cambiar de ornith a omnicoder: el
    // suelo pasa de una vuelta cada 2,4 s a una cada 6,4.
    const c = window.VioletaCuentas && VioletaCuentas.leer('chat');
    if (c && c.tokS > 0) k = Math.min(1, c.tokS / TOK_S_LLENO);
    return SUELO_MAX * k;
  }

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
    cx.save();
    // Alfa: «debes resaltar un poco mas las lineas, estan muy suaves, sin ir a
    // opacar el brillo del avatar». De 0,10 a 0,17: se leen, y siguen a menos
    // de una quinta parte del brillo del icosaedro, que es lo que manda.
    const TENUE = 0.17;
    trazo(act.color, 1, 6, TENUE);
    const hy = H * 0.80;
    // La fase avanza y las líneas bajan: hacia el espectador se lee como
    // avanzar. Si se restara, parecería ir marcha atrás.
    suelo = (suelo + (reduce ? 0 : velocidadSuelo())) % 1;
    for (let i = 0; i < 8; i++) {
      // `i + suelo` en vez de `i`: la misma curva de perspectiva, recorrida.
      // El módulo hace que la línea que sale por abajo reaparezca arriba, en
      // el horizonte, que es justo donde nace una carretera.
      const f = ((i + suelo) % 8) / 7;
      const y = hy + Math.pow(f, 2.2) * (H - hy);
      // Las del horizonte casi no se ven: sin esto la línea que reaparece
      // arriba «aparece» de golpe y se ve el truco. Va MULTIPLICADO por el
      // alfa tenue, no en su lugar: puesto encima dejaba las líneas diez veces
      // más visibles de lo que pide el diseño, y de paso se llevaba por
      // delante las verticales de abajo, que usan el mismo alfa.
      cx.globalAlpha = TENUE * Math.min(1, f * 3.2);
      // Las de delante, mas gruesas: son las que se ven pasar, y el grosor
      // creciente es lo que convierte ocho lineas en una carretera.
      cx.lineWidth = 0.8 + f * 1.1;
      cx.beginPath(); cx.moveTo(0, y); cx.lineTo(W, y); cx.stroke();
    }
    cx.lineWidth = 1;
    cx.globalAlpha = TENUE * 0.8;
    for (let i = -5; i <= 5; i++) {
      cx.beginPath(); cx.moveTo(CX + i * 18, hy); cx.lineTo(CX + i * 170, H); cx.stroke();
    }
    cx.restore();
    // LA CIFRA SE MUDO FUERA, el 16 de septiembre. Alfa: «creo que me gusta
    // pero vendria mejor por fuera de la dimension del avatar, debajo del
    // margen inferior, en un formato numerico muy elegante tipo letra digital,
    // algo que represente velocidad de un tablero digital».
    //
    // Tenia razon y ademas se nota al hacerlo: el numero competia con la
    // rejilla —hubo que ponerle un fondo oscuro detras para que no parpadease
    // cada vez que le pasaba una linea— y eso ya era la señal de que estaba en
    // el sitio equivocado. Fuera no compite con nada y se lee de un vistazo.
    //
    // La BARRITA del velocimetro se queda dentro: esa si pertenece al dibujo,
    // es el suelo-carretera y solo tiene sentido sobre la rejilla.
    barraDelSuelo();
  }

  // EL VELOCIMETRO DE LA REJILLA.
  //
  // Alfa: «no se si la velocidad es simplemente efecto visual o si esta
  // marcando alguna velocidad realmente... deberiamos ponerle unos numeritos
  // pequeños como un pequeño velocimetro a la grilla».
  //
  // Y tenia razon en dudarlo aunque el numero fuera real: **un velocimetro sin
  // escala es una animacion**. Ver la rejilla correr no dice si va rapido o
  // lento porque no hay contra que compararlo. La aguja de un coche tampoco
  // sirve sin los numeros pintados debajo.
  //
  // Va en el borde de abajo, pequeña, y SOLO si hay dato: cuando no se sabe el
  // ritmo la rejilla va a su paso tranquilo y aqui no hay numero, que es lo
  // honesto — moverse sin cifra dice «trabajando», moverse CON cifra dice «a
  // esto».
  function barraDelSuelo() {
    const c = window.VioletaCuentas && VioletaCuentas.leer('chat');
    if (!c || !c.tokS) return;
    cx.save();
    // EL TAMAÑO VA EN ESPACIO LOGICO, que es donde esta escrito todo el
    // dibujo: 420x560. El canvas real mide lo que quepa en el panel —247px
    // medido— asi que todo se escala por 247/420 = 0,59. La primera version
    // la puse a 11px «de texto pequeño» y salia a SEIS pixeles y medio
    // reales: invisible. Medido, tres pixeles encendidos en toda la franja.
    // 19 logicos son ~11 reales, que es el tamaño que queria.
    cx.font = '600 19px ui-monospace, monospace';
    cx.textAlign = 'right';
    cx.textBaseline = 'alphabetic';
    const k = Math.max(0, Math.min(1, c.tokS / TOK_S_LLENO));
    const x = W - 18, y = H - 26;
    const an = 96;

    // LA ESCALA, que es lo que convierte el numero en un velocimetro. Alfa:
    // «no se si la velocidad es simplemente efecto visual o si esta marcando
    // alguna velocidad realmente». La barrita dice cuanto de su techo va, o
    // sea: contra que se compara lo que ves moverse.
    cx.globalAlpha = 0.22;
    cx.fillRect(x - an, y + 5, an, 3);
    cx.globalAlpha = 0.85;
    cx.fillRect(x - an, y + 5, an * k, 3);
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
    return puntos;
  }

  // --------------------------------------------------------------- pulsos
  //
  // Cada pulso es un punto de luz viajando por UNA arista. No se guarda su
  // posición en pantalla sino su avance de 0 a 1 sobre la arista, así que la
  // figura puede girar y deformarse por debajo y el pulso sigue donde toca.
  const pulsos = [];
  const TOPE_PULSOS = 90;      // por encima no se distinguen y cuesta CPU

  function nacerPulsos(puntos) {
    if (!ARISTAS.length) return;
    // `ritmo` es fraccionario: 0,42 significa «uno cada dos fotogramas y
    // medio». Se acumula el resto para que un ritmo bajo no sea CERO.
    nacerPulsos.deuda = (nacerPulsos.deuda || 0) + (act.ritmo || 0);
    while (nacerPulsos.deuda >= 1 && pulsos.length < TOPE_PULSOS) {
      nacerPulsos.deuda -= 1;
      const i = (Math.random() * ARISTAS.length) | 0;
      const par = ARISTAS[i];
      const a = puntos[par[0]], b = puntos[par[1]];
      if (!a || !b) continue;

      // La DIRECCIÓN es lo que hace legible el modo. «Dentro» y «fuera» se
      // deciden mirando cuál de los dos extremos está más cerca del centro en
      // pantalla: no hace falta recorrer el grafo para que se lea.
      let alReves = false;
      const da = (a.x - CX) * (a.x - CX) + (a.y - CY) * (a.y - CY);
      const db = (b.x - CX) * (b.x - CX) + (b.y - CY) * (b.y - CY);
      if (act.hacia === 'dentro') alReves = db > da;
      else if (act.hacia === 'fuera') alReves = db < da;
      else if (act.hacia === 'ronda') alReves = (i % 2) === 0;
      else alReves = Math.random() < 0.5;

      pulsos.push({
        arista: i, p: 0, alReves: alReves,
        // Un poco de variedad: doce pulsos idénticos parecen un metrónomo.
        v: (act.veloz || 0.02) * (0.75 + Math.random() * 0.5),
        // Los de «muere» traen su propia fecha de caducidad.
        hasta: act.hacia === 'muere' ? 0.25 + Math.random() * 0.35 : 1,
      });
    }
  }

  function pintarPulsos(puntos, color, gl) {
    if (!pulsos.length) return;
    cx.save();
    cx.globalCompositeOperation = 'lighter';
    for (let k = pulsos.length - 1; k >= 0; k--) {
      const pu = pulsos[k];
      pu.p += pu.v;
      if (pu.p >= pu.hasta) { pulsos.splice(k, 1); continue; }

      const par = ARISTAS[pu.arista];
      let a = puntos[par[0]], b = puntos[par[1]];
      if (!a || !b) { pulsos.splice(k, 1); continue; }
      if (pu.alReves) { const q = a; a = b; b = q; }

      const x = a.x + (b.x - a.x) * pu.p + gl;
      const y = a.y + (b.y - a.y) * pu.p;
      const prof = ((a.z + b.z) / 2 + 1) / 2;

      // La estela: un trozo de arista detrás del pulso, encendido. Es lo que
      // lo hace parecer energía y no una mosca.
      const largo = (act.estela || 0.3) * 0.22;
      const px = a.x + (b.x - a.x) * Math.max(0, pu.p - largo) + gl;
      const py = a.y + (b.y - a.y) * Math.max(0, pu.p - largo);
      const g = cx.createLinearGradient(px, py, x, y);
      g.addColorStop(0, 'transparent');
      g.addColorStop(1, color);
      cx.globalAlpha = 0.25 + 0.55 * prof;
      cx.strokeStyle = g;
      cx.lineWidth = 0.8 + 0.9 * prof;
      cx.shadowBlur = 8; cx.shadowColor = color;
      cx.beginPath(); cx.moveTo(px, py); cx.lineTo(x, y); cx.stroke();

      // La cabeza. MAS PEQUEÑA QUE UN VERTICE, a proposito: Alfa dijo que los
      // pulsos «tienen el tamaño practicamente de los nodos, entonces se me
      // pierde el centro». Si tres cosas brillan del mismo tamaño, el ojo no
      // sabe cual mirar. Jerarquia: el alma manda, los vertices marcan la
      // forma, los pulsos son el trafico.
      cx.globalAlpha = 0.5 + 0.4 * prof;
      cx.fillStyle = '#ffffff';
      cx.beginPath(); cx.arc(x, y, 0.6 + 0.8 * prof, 0, Math.PI * 2); cx.fill();
    }
    cx.restore();
  }

  // Mezclar dos colores hexadecimales. Hace falta para que el alma DERIVE de
  // un tono a otro en vez de saltar: un salto de color se lee como un aviso,
  // y esto no es un aviso, es que está viva.
  function mezclar(a, b, k) {
    const h = function (c) {
      c = String(c || '').trim().replace('#', '');
      if (c.length === 3) c = c[0] + c[0] + c[1] + c[1] + c[2] + c[2];
      const p = [parseInt(c.slice(0, 2), 16), parseInt(c.slice(2, 4), 16),
                 parseInt(c.slice(4, 6), 16)];
      // Un color que no se entiende sale BLANCO, no NaN. Un NaN aqui se
      // convierte en un color invalido cuatro lineas mas abajo, y eso lanza.
      return p.map(function (v) { return Number.isFinite(v) ? v : 255; });
    };
    const A = h(a), B = h(b);
    // DEVUELVE HEXADECIMAL, no `rgb(...)`, y esto no es estilo: es lo que
    // permite ENCADENARLA. Devolviendo `rgb()` y pasandole ese resultado como
    // entrada, el parser leia `parseInt('rg', 16)` -> NaN y salia
    // `rgb(NaN,NaN,NaN)`. `addColorStop` con eso lanza, y al lanzar dentro de
    // `frame()` se perdia el `requestAnimationFrame`: el avatar se quedaba
    // congelado. Solo pasaba con animo puesto, que es cuando se encadena.
    const dos = function (n) {
      const v = Math.max(0, Math.min(255, Math.round(n) || 0));
      return (v < 16 ? '0' : '') + v.toString(16);
    };
    return '#' + dos(A[0] + (B[0] - A[0]) * k)
               + dos(A[1] + (B[1] - A[1]) * k)
               + dos(A[2] + (B[2] - A[2]) * k);
  }

  function nucleo() {
    // EL ALMA. Alfa, 11 de septiembre: «que parpadee, aumente o disminuya su
    // intensidad de luz y cambie de colores, así le daríamos apariencia de
    // más vida».
    //
    // Tres cosas a la vez, y ninguna es aleatoria:
    //
    // 1. RESPIRA con el ritmo del estado. Hablando late más deprisa porque
    //    está soltando texto; dormida casi no se mueve.
    // 2. PARPADEA con un segundo seno de otra frecuencia. Dos senos que no
    //    son múltiplos nunca vuelven a coincidir, así que el brillo no repite
    //    un patrón que el ojo pueda aprender. Es la diferencia entre respirar
    //    y ser un intermitente.
    // 3. DERIVA de color entre el tono del estado y el siguiente de la rueda,
    //    muy despacio. El color dice en qué anda; la deriva dice que está
    //    viva mientras lo está haciendo.
    const respira = estado === 'hablando'
      ? 0.55 + 0.45 * Math.abs(Math.sin(t * 0.11))
      : 0.55 + 0.22 * Math.sin(t * 0.02 * act.pulso);

    // El parpadeo: frecuencia deliberadamente no múltiplo de la de respirar.
    const parpadeo = 0.86 + 0.14 * Math.sin(t * 0.047 * (0.6 + act.pulso * 0.5));

    // Y un chispazo de vez en cuando, corto y sin patrón: el ojo lo lee como
    // un pensamiento pasando. Más a menudo cuanto más activa está.
    if (nucleo.chispa === undefined) nucleo.chispa = 0;
    if (nucleo.chispa > 0) nucleo.chispa -= 0.08;
    else if (Math.random() < 0.004 * (1 + act.pulso)) nucleo.chispa = 1;
    const chispa = Math.max(0, nucleo.chispa);

    // AL DOBLE, y el punto blanco al triple. Alfa: «se me pierde a veces el
    // centro, el alma». Tenia razon y el motivo era de jerarquia visual: el
    // punto medía 2,2px y los vertices 2,7, asi que el centro no era el
    // centro, era una luz mas entre veinte.
    const r = 62 * respira * act.escala * (1 + chispa * 0.18);

    // EL ALMA TIENE SU PROPIO COLOR, distinto del cuerpo.
    //
    // Alfa: «darle colores RGB al alma, al centro, distintos a los que
    // muestra el resto del avatar cuando cambia de emocion». Y tiene sentido
    // mas alla del gusto: el cuerpo dice QUE ESTA HACIENDO —pensando,
    // ejecutando— y el alma dice COMO LO LLEVA. Son dos informaciones, y con
    // un solo color solo cabe una.
    //
    // Sin animo declarado, el alma tiñe el color del cuerpo hacia su vecino,
    // que es lo que ya hacia. Con animo, manda el animo.
    const deAnimo = window.VioletaAnimo && window.VioletaAnimo.color();
    const vecinos = { '#22D3EE': '#7C5CFF', '#7C5CFF': '#F0ABFC',
                      '#F0ABFC': '#22D3EE', '#34D399': '#22D3EE',
                      '#F43F5E': '#F0ABFC', '#F59E0B': '#F43F5E',
                      '#64748B': '#22D3EE' };
    const base = deAnimo || act.color;
    const hacia = deAnimo ? mezclar(deAnimo, '#ffffff', 0.35)
                          : (vecinos[act.color] || act.color);
    const k = deAnimo
      // Con animo, el RGB gira de verdad: el alma respira color, no solo luz.
      ? 0.15 + 0.35 * (0.5 + 0.5 * Math.sin(t * 0.013))
      : 0.18 + 0.15 * (0.5 + 0.5 * Math.sin(t * 0.009));
    const tono = mezclar(base, hacia, k);

    cx.save();

    // El halo grande, difuso: es lo que se ve de lejos.
    const g = cx.createRadialGradient(CX, CY, 0, CX, CY, r);
    g.addColorStop(0, '#ffffff');
    g.addColorStop(0.18, tono);
    g.addColorStop(1, 'transparent');
    cx.globalAlpha = (0.42 * parpadeo) + chispa * 0.2;
    cx.shadowBlur = 0; cx.fillStyle = g;
    cx.beginPath(); cx.arc(CX, CY, r, 0, Math.PI * 2); cx.fill();

    // Un segundo halo mas pequeño y mas saturado. Dos capas hacen que el
    // centro tenga PROFUNDIDAD: sin esto es una mancha plana que se difumina.
    const r2 = r * 0.42;
    const g2 = cx.createRadialGradient(CX, CY, 0, CX, CY, r2);
    g2.addColorStop(0, '#ffffff');
    g2.addColorStop(0.5, tono);
    g2.addColorStop(1, 'transparent');
    cx.globalAlpha = 0.55 * parpadeo + chispa * 0.25;
    cx.fillStyle = g2;
    cx.beginPath(); cx.arc(CX, CY, r2, 0, Math.PI * 2); cx.fill();

    // Y el punto durisimo, AL TRIPLE. Es lo que convierte una mancha de luz
    // en un nucleo: el ojo necesita un centro donde mirar, y tiene que ser
    // inequivocamente el objeto mas brillante del cuadro.
    cx.globalAlpha = Math.min(1, 0.7 + 0.3 * parpadeo + chispa * 0.3);
    cx.shadowBlur = 26; cx.shadowColor = tono;
    cx.fillStyle = '#ffffff';
    cx.beginPath();
    cx.arc(CX, CY, 6.5 + chispa * 3.2, 0, Math.PI * 2);
    cx.fill();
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
    ['giro', 'pulso', 'caos', 'anillos', 'part', 'glitch', 'escala',
     'ritmo', 'veloz', 'estela'].forEach(function (campo) {
      act[campo] += (destino[campo] - act[campo]) * k;
    });
    act.color = destino.color;   // el color sí cambia de golpe: es una señal
    act.hacia = destino.hacia;   // la dirección tampoco se interpola
  }

  // CUANTOS FOTOGRAMAS SEGUIDOS PUEDEN FALLAR antes de rendirse. Uno suelto es
  // un parpadeo y no se ve; doscientos seguidos es un fallo de verdad y hay
  // que dejar de quemar CPU, pero se anota en consola para que no desaparezca.
  let fallos = 0;
  const FALLOS_TOPE = 200;

  function frame() {
    // UN FOTOGRAMA MALO NO PUEDE MATAR LA ANIMACION.
    //
    // Antes `requestAnimationFrame` era la ultima linea del dibujo, asi que
    // cualquier excepcion a mitad se llevaba por delante la peticion del
    // fotograma siguiente y el avatar se quedaba quieto PARA SIEMPRE. Le pasó
    // a Alfa el 11 de septiembre con un color invalido: la figura cambiaba y
    // se congelaba.
    //
    // Pedir el siguiente en un `finally` convierte «Violeta se quedo quieta»
    // en «se salto un fotograma», que nadie nota. Y no tapa el fallo: la
    // consola lo dice y al doscientos se para de verdad.
    try {
      dibujar();
      fallos = 0;
    } catch (e) {
      if (fallos === 0) console.error('[avatar] fotograma perdido:', e);
      fallos++;
    } finally {
      if (fallos < FALLOS_TOPE) {
        if (!document.hidden) requestAnimationFrame(frame);
        else setTimeout(frame, 300);
      } else {
        console.error('[avatar] ' + FALLOS_TOPE + ' fotogramas seguidos han '
                      + 'fallado: paro para no quemar CPU.');
      }
    }
  }

  function dibujar() {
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
    const puntos = poliedro(act.color, gl);
    cx.restore();
    cx.globalCompositeOperation = 'source-over';

    // Los pulsos, sobre las aristas de la pasada buena. Después del poliedro
    // y antes del núcleo: por encima de las aristas y por debajo del corazón.
    if (!reduce) {
      cx.save(); cx.translate(1.8 - gl * 0.4, 0);
      nacerPulsos(puntos);
      pintarPulsos(puntos, act.color, gl);
      cx.restore();
    }

    nucleo();
    barrido();

    cx.globalAlpha = 1; cx.shadowBlur = 0;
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
