/* El Laboratorio: lo que Violeta ha MEDIDO de sus propios modelos.
 *
 * Alfa, 6 de septiembre de 2026: «dame ideas de qué otros botones deberíamos
 * incluir en el panel de la izquierda que sean prácticos y den características
 * muy buenas a VIOLETA».
 *
 * Éste es mi propuesta, y la elijo por una razón concreta: es lo único de esta
 * aplicación que ninguna otra tiene, y no porque sea difícil — es que nadie
 * mide. Todas las apps de agentes locales te dejan elegir un modelo y una
 * ventana de contexto a ciegas. Violeta carga el modelo de verdad, sube la
 * ventana escalón a escalón, apunta cuánta VRAM ocupa y a cuántos tokens por
 * segundo va, y guarda la curva bajo una huella de ESTA máquina.
 *
 * Ese trabajo estaba invisible: vivía en `data/fichas.json` y en un script de
 * terminal. Aquí se ve, y se ve la diferencia que más importa: qué está
 * MEDIDO y qué es una suposición.
 */
(function () {
  'use strict';

  const miles = (n) => String(n ?? '—').replace(/\B(?=(\d{3})+(?!\d))/g, '.');

  function barra(valor, maximo, clase) {
    const pct = maximo ? Math.max(3, Math.round(valor / maximo * 100)) : 0;
    return '<span class="lab-barra"><i class="' + clase + '" style="width:'
      + pct + '%"></i></span>';
  }

  function curva(puntos) {
    const validos = puntos.filter((p) => !p.error && p.tok_s);
    if (!validos.length) return '<div class="lab-nada">sin medidas válidas</div>';
    const maxTok = Math.max(...validos.map((p) => p.tok_s));
    const filas = validos.map(function (p) {
      const enCPU = /CPU/i.test(p.donde || '');
      return '<tr>'
        + '<td class="lab-n">' + miles(p.ctx) + '</td>'
        + '<td class="lab-n">' + (p.gb ? p.gb.toFixed(1) + ' GB' : '—') + '</td>'
        + '<td class="lab-donde' + (enCPU ? ' lab-cpu' : '') + '">'
        + (p.donde || '—') + '</td>'
        + '<td class="lab-n">' + p.tok_s.toFixed(1) + '</td>'
        + '<td>' + barra(p.tok_s, maxTok, enCPU ? 'lab-lento' : 'lab-rapido') + '</td>'
        + '</tr>';
    }).join('');
    // "ocupa" y no "VRAM": el numero sale de la columna SIZE de `ollama ps`,
    // que es RAM+VRAM juntas. El critico del 2026-09-07 leyo "VRAM 19.0 GB"
    // en una tarjeta de 8.188 MiB, y tenia razon en que eso es imposible.
    // Lo que mide la tarjeta sola esta en la columna "donde corre".
    return '<table class="lab-tabla"><thead><tr>'
      + '<th>ventana</th><th title="RAM + VRAM que reporta el motor">ocupa</th>'
      + '<th>dónde corre</th><th>tok/s</th><th></th>'
      + '</tr></thead><tbody>' + filas + '</tbody></table>';
  }

  function ficha(m, estado, puestos) {
    const donde = [];
    if (puestos.chat === m.modelo) donde.push('chat');
    if (puestos.agente === m.modelo) donde.push('agente');
    const carga = estado[m.modelo];
    return '<article class="lab-ficha">'
      + '<header>'
      +   '<b>' + m.modelo + '</b>'
      +   (donde.length ? '<span class="lab-puesto">' + donde.join(' + ') + '</span>' : '')
      +   (carga ? '<span class="lab-carga lab-carga--' + carga + '">' + carga + '</span>' : '')
      +   '<span class="lab-fecha">medido ' + (m.medido || '?') + '</span>'
      + '</header>'
      + curva(m.curva || [])
      + '<footer>'
      +   '<span>chat <b>' + miles(m.ventana_chat) + '</b></span>'
      +   '<span>agente <b>' + miles(m.ventana_agente) + '</b></span>'
      +   '<span>nivel elegido <b>' + (m.nivel || 'ninguno') + '</b></span>'
      + '</footer>'
      + '</article>';
  }

  async function pintar() {
    const caja = document.getElementById('lab-cuerpo');
    if (!caja) return;
    caja.innerHTML = '<div class="lab-nada">midiendo…</div>';
    let d;
    try {
      d = await (await fetch('/api/laboratorio')).json();
    } catch (e) {
      caja.innerHTML = '<div class="lab-nada">No pude leer el laboratorio.</div>';
      return;
    }

    let html = '<div class="lab-maquina">'
      + '<span class="lab-maquina__rot">esta máquina</span>'
      + '<b>' + (d.huella || '?') + '</b>'
      + '<span class="lab-maquina__pie">Los números de abajo valen para esta '
      + 'máquina y solo para esta. Si cambia la tarjeta o la RAM, hay que '
      + 'volver a medir.</span>'
      + '</div>';

    if (d.medidos.length) {
      html += d.medidos.map((m) => ficha(m, d.estado || {}, d.puestos || {})).join('');
    } else {
      html += '<div class="lab-nada">Todavía no se ha medido ningún modelo aquí.</div>';
    }

    if (d.sin_medir.length) {
      html += '<div class="lab-pendiente">'
        + '<span class="lab-maquina__rot">sin medir</span>'
        + '<p>Estos se pueden elegir, pero su ventana es una <b>suposición</b>, '
        + 'no una medida:</p>'
        + '<ul>' + d.sin_medir.map((m) => '<li>' + m + '</li>').join('') + '</ul>'
        + '<code>' + (d.como_medir || '') + '</code>'
        + '</div>';
    }
    caja.innerHTML = html;
  }

  window.Laboratorio = { pintar };

  // Se pinta al entrar en la vista, no al cargar la página: son varias
  // llamadas a stat() y una consulta al motor, y no hacen falta si nadie mira.
  document.getElementById('btn-laboratorio')?.addEventListener('click', pintar);

  // «VOLVER A LEER» ESTABA MUERTO desde que se puso: el botón existía en el
  // HTML y nadie lo escuchaba. Lo encontró la auditoría del 14 de septiembre
  // vaciando el panel y pulsándolo: se quedó vacío.
  //
  // Es el fallo que más veces hemos visto esta semana y siempre del mismo
  // modo: algo que PARECE que está. Un botón sin manejador no da error, no
  // avisa, no se distingue de uno lento — sólo no hace nada.
  document.getElementById('lab-refrescar')?.addEventListener('click', function () {
    const b = document.getElementById('lab-refrescar');
    // Y que se note que se pulsó: leer el disco y preguntarle al motor tarda
    // un segundo largo, y un botón que no acusa el golpe se pulsa tres veces.
    const antes = b.textContent;
    b.textContent = 'Leyendo…';
    b.disabled = true;
    Promise.resolve(pintar()).finally(function () {
      b.textContent = antes;
      b.disabled = false;
    });
  });
})();
