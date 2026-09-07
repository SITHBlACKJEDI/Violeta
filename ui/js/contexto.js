/* El selector de longitud de contexto: básica · media · máxima.
 *
 * Alfa, 6 de septiembre de 2026: «necesito que pongas un selector de longitud
 * de contexto para los modelos, digamos longitud básica, longitud media y
 * máxima longitud»... y más tarde: «recuerda el botón de selector de longitud
 * de contexto es importante para diversas tareas».
 *
 * DOS COSAS QUE ESTE SELECTOR HACE Y OTROS NO.
 *
 * 1. Los números salen de lo MEDIDO en esta máquina, no de potencias de dos.
 *    Un selector que ofrezca 4K / 32K / 128K está ofreciendo tres cosas de
 *    las que dos pueden no caber en la tarjeta. Los tres niveles vienen de la
 *    curva que midió `core/ficha.py` con el modelo cargado de verdad.
 *
 * 2. Dice lo que CUESTA, y no cuesta lo mismo en los dos motores. En Ollama
 *    la ventana va en cada petición: cambiarla es gratis y se nota en el
 *    mensaje siguiente. En llama.cpp se fija al arrancar el servidor, así que
 *    el cambio entra cuando el motor se reinicie — uno o dos minutos de
 *    recarga. Un botón que no avisa de eso parece roto.
 */
(function () {
  'use strict';

  const caja = document.getElementById('contexto');
  if (!caja) return;

  let datos = null;
  let panel = null;

  const miles = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.');

  const NOMBRES = {
    basica: ['Básica', 'lo más rápido'],
    media: ['Media', 'el equilibrio'],
    maxima: ['Máxima', 'para trabajo largo'],
  };

  async function traer() {
    try {
      datos = await (await fetch('/api/contexto')).json();
    } catch (e) { datos = null; }
    return datos;
  }

  function cerrar() {
    if (panel) { panel.remove(); panel = null; }
    caja.setAttribute('aria-expanded', 'false');
    document.removeEventListener('click', fuera, true);
  }

  function fuera(e) {
    if (panel && !panel.contains(e.target) && e.target !== caja
        && !caja.contains(e.target)) cerrar();
  }

  async function elegir(nivel) {
    if (!datos) return;
    try {
      const r = await (await fetch('/api/contexto', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ modelo: datos.modelo, nivel }),
      })).json();
      datos.nivel = nivel;
      if (window.Avisos && r.hay_que_reiniciar) {
        Avisos.poner(
          'Ventana de ' + miles(r.tokens) + ' tokens elegida. ' + r.aviso,
          'violeta', 'Longitud de contexto', 'ctx-nivel');
      }
      if (window.refrescarCerebros) window.refrescarCerebros();
    } catch (e) {}
    cerrar();
  }

  function pintar() {
    cerrar();
    if (!datos) return;
    panel = document.createElement('div');
    panel.className = 'ctx-panel';
    panel.setAttribute('role', 'menu');

    const cab = document.createElement('div');
    cab.className = 'ctx-panel__cab';
    cab.textContent = 'Longitud de contexto';
    panel.appendChild(cab);

    // DOS VERDADES A DOS CENTÍMETROS, y esto las separa. El crítico del
    // 2026-09-07: el botón decía «32.768» (lo que llama.cpp sirve de verdad)
    // y el selector marcaba «Media 8.192» como puesta (un valor por defecto
    // que nadie había elegido). Ahora se distinguen tres cosas:
    //   en vigor    lo que el motor está sirviendo AHORA (viene de la API)
    //   elegida     lo que Alfa pidió, si pidió algo
    //   pendiente   elegida ≠ en vigor: entra al reiniciar el motor
    const enVigor = datos.en_vigor || null;
    Object.keys(NOMBRES).forEach(function (nivel) {
      const tok = datos.niveles?.[nivel];
      if (!tok) return;
      const elegida = datos.nivel === nivel;
      const vigente = enVigor != null && tok === enVigor;
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'ctx-opcion' + (elegida ? ' puesta' : '') + (vigente ? ' vigente' : '');
      b.setAttribute('role', 'menuitemradio');
      b.setAttribute('aria-checked', elegida ? 'true' : 'false');
      let etiqueta = '';
      if (vigente && elegida) etiqueta = 'en vigor';
      else if (vigente) etiqueta = 'en vigor';
      else if (elegida) etiqueta = 'elegida · pendiente de reiniciar';
      b.innerHTML = '<b>' + NOMBRES[nivel][0] + '</b>'
        + '<span class="ctx-opcion__n">' + miles(tok) + '</span>'
        + '<span class="ctx-opcion__q">' + NOMBRES[nivel][1]
        + (etiqueta ? ' — <i>' + etiqueta + '</i>' : '') + '</span>';
      b.addEventListener('click', () => elegir(nivel));
      panel.appendChild(b);
    });

    const pie = document.createElement('div');
    pie.className = 'ctx-panel__pie';
    // Una sola frase para el coste, y viene de la API: antes había una aquí y
    // otra distinta en /api/contexto, y el crítico las leyó las dos.
    pie.textContent = datos.cuesta
      ? 'Cambiar de nivel: ' + datos.cuesta + '.'
      : '';
    if (enVigor != null && !Object.values(datos.niveles || {}).includes(enVigor)) {
      pie.textContent += ' Ahora mismo se sirven ' + miles(enVigor) + ' tokens.';
    }
    panel.appendChild(pie);

    caja.parentElement.appendChild(panel);
    caja.setAttribute('aria-expanded', 'true');
    setTimeout(() => document.addEventListener('click', fuera, true), 0);
  }

  caja.setAttribute('aria-haspopup', 'menu');
  caja.setAttribute('aria-expanded', 'false');
  caja.addEventListener('click', async function (e) {
    e.preventDefault();
    if (panel) { cerrar(); return; }
    if (!datos) await traer();
    pintar();
  });

  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') cerrar(); });

  // Al cambiar de modelo, los niveles son otros: la ficha es del par
  // (modelo, máquina), no del modelo.
  document.getElementById('chat-model')?.addEventListener('change', () => { datos = null; });
  window.ContextoNiveles = { traer, refrescar: () => { datos = null; } };
})();
