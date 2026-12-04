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
 *    el cambio entra cuando el motor se reinicie: uno o dos minutos de
 *    recarga. Un botón que no avisa de eso parece roto.
 *
 * 3. Deja escribir el número. Alfa, 7 de septiembre: «tanto poderlo ingresar
 *    en número manualmente como tres botones». Los tres niveles son para
 *    decidir rápido; el campo es para cuando ya se sabe qué se quiere. Manda
 *    el último que se tocó, y guardar uno borra el otro: con los dos vivos, el
 *    panel diría «Media» mientras el motor sirve otra cosa.
 *
 * 4. Enseña TODOS los modelos, no solo el puesto. La pregunta de Alfa era
 *    «con cuánto contexto trabaja cada modelo que cargo, y cómo lo
 *    configuro», y eso no se contesta con un selector de uno en uno. La tabla
 *    trae tres columnas: con cuánto trabaja, de dónde sale ese número y dónde
 *    se cambia.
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
      // El MISMO modelo del que habla el contador. Sin este parametro el
      // endpoint contesta por el de chat, y con el terminal abierto el
      // contador dice «agente» y el panel abriria el de chat.
      const v = window.violetaModeloVisible
        ? window.violetaModeloVisible() : { modelo: '', papel: 'chat' };
      const q = v.modelo ? '?modelo=' + encodeURIComponent(v.modelo) : '';
      datos = await (await fetch('/api/contexto' + q)).json();
      datos.papel = v.papel;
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

  // Un solo camino para las tres formas de guardar: un nivel, un número, o
  // soltar. Antes había una función por forma y tres sitios donde olvidarse
  // de refrescar o de contar el coste.
  async function guardar(cuerpo, comoSeLlama) {
    if (!datos) return null;
    try {
      const resp = await fetch('/api/contexto', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(Object.assign({ modelo: datos.modelo }, cuerpo)),
      });
      const r = await resp.json();
      // El endpoint levanta un 400 con {detail} cuando el número no vale.
      // Mirar solo `success` daría por bueno un guardado que no ocurrió.
      if (!resp.ok) {
        if (window.Avisos) {
          Avisos.poner(String(r.detail || ('Error ' + resp.status)),
            'error', 'Longitud de contexto', 'ctx-nivel');
        }
        return null;
      }
      if (window.Avisos) {
        Avisos.poner(comoSeLlama + ': ' + miles(r.tokens) + ' tokens. '
          + (r.aviso || ''), 'violeta', 'Longitud de contexto', 'ctx-nivel');
      }
      datos = null;                       // la próxima vez se relee
      if (window.refrescarCerebros) window.refrescarCerebros();
      // El contador de la barra saca su número de /api/cerebro, que se cachea
      // en el servidor. El POST ya tira esa caché; esto pide el número nuevo.
      if (window.refrescarContador) window.refrescarContador();
      return r;
    } catch (e) {
      if (window.Avisos) {
        Avisos.poner('No se pudo guardar: ' + e, 'error',
          'Longitud de contexto', 'ctx-nivel');
      }
      return null;
    }
  }

  async function elegir(nivel) {
    const r = await guardar({ nivel }, 'Nivel ' + (NOMBRES[nivel] || [nivel])[0]);
    if (r) cerrar();
  }

  async function elegirNumero(n) {
    const r = await guardar({ tokens: n }, 'Ventana a mano');
    if (r) cerrar();
  }

  async function soltar() {
    const r = await guardar({ soltar: true }, 'Decide Violeta');
    if (r) cerrar();
  }

  function pintar() {
    cerrar();
    if (!datos) return;
    panel = document.createElement('div');
    panel.className = 'ctx-panel';
    panel.setAttribute('role', 'menu');

    const cab = document.createElement('div');
    cab.className = 'ctx-panel__cab';
    cab.textContent = 'Longitud de contexto · '
      + (datos.papel === 'agente' ? 'modelo del AGENTE' : 'modelo del CHAT');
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

    // ---------------------------------------------------- el número a mano
    const fila = document.createElement('div');
    fila.className = 'ctx-mano';
    const puesto = datos.manual || 0;
    fila.innerHTML =
      '<label class="ctx-mano__et" for="ctx-n">o escribe el número</label>'
      + '<div class="ctx-mano__caja">'
      + '<input id="ctx-n" class="ctx-mano__n" type="number" inputmode="numeric"'
      + ' min="' + (datos.minimo || 2048) + '" max="' + (datos.maximo || 1048576) + '"'
      + ' step="1024" value="' + (puesto || enVigor || '') + '">'
      + '<button type="button" class="ctx-mano__ok">Poner</button>'
      + '</div>'
      + '<div class="ctx-mano__pista">Entre ' + miles(datos.minimo || 2048)
      + ' y lo que aguante la tarjeta. Por debajo de ' + miles(datos.minimo || 2048)
      + ' el modo agente no cabe ni en sus propias instrucciones.</div>';
    panel.appendChild(fila);

    const campo = fila.querySelector('#ctx-n');
    const poner = function () {
      const n = parseInt(campo.value, 10);
      if (!n) { campo.focus(); return; }
      elegirNumero(n);
    };
    fila.querySelector('.ctx-mano__ok').addEventListener('click', poner);
    campo.addEventListener('keydown', function (e) {
      // Enter pone el número. Sin esto hay que ir al botón con el ratón, que
      // es justo lo que no quiere quien está escribiendo un número.
      if (e.key === 'Enter') { e.preventDefault(); poner(); }
      e.stopPropagation();
    });

    // El camino de vuelta. Solo se ofrece si hay algo que soltar: un botón
    // «decide tú» cuando ya decide ella no hace nada y confunde.
    if (puesto || datos.nivel) {
      const v = document.createElement('button');
      v.type = 'button';
      v.className = 'ctx-soltar';
      v.textContent = '↺ Que decida Violeta por lo medido';
      v.addEventListener('click', soltar);
      panel.appendChild(v);
    }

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

    // ----------------------------------------- con cuánto trabaja cada uno
    // La pregunta literal de Alfa el 7 de septiembre. No se contesta con un
    // selector de uno en uno: hace falta verlos todos a la vez.
    const tabla = document.createElement('div');
    tabla.className = 'ctx-todos';
    tabla.innerHTML = '<div class="ctx-todos__cargando">Leyendo los modelos…</div>';
    panel.appendChild(tabla);
    pintarTodos(tabla);

    caja.parentElement.appendChild(panel);
    caja.setAttribute('aria-expanded', 'true');
    setTimeout(() => document.addEventListener('click', fuera, true), 0);
  }

  async function pintarTodos(donde) {
    let d;
    try {
      d = await (await fetch('/api/contexto/modelos')).json();
    } catch (e) {
      donde.innerHTML = '<div class="ctx-todos__cargando">No se pudo leer la '
        + 'lista de modelos.</div>';
      return;
    }
    const filas = (d.modelos || []);
    if (!filas.length) { donde.innerHTML = ''; return; }
    const enUso = d.en_uso || {};
    const marca = function (m) {
      const q = [];
      if (enUso.chat === m) q.push('chat');
      if (enUso.agente === m) q.push('agente');
      return q.length ? '<span class="ctx-todos__uso">' + q.join(' · ') + '</span>' : '';
    };
    donde.innerHTML =
      '<div class="ctx-todos__cab">Con cuánto trabaja cada modelo</div>'
      + '<table class="ctx-tabla"><thead><tr>'
      + '<th>modelo</th><th>motor</th><th>en vigor</th><th>de dónde sale</th>'
      + '</tr></thead><tbody>'
      + filas.map(function (x) {
        // «Pendiente» cuando lo elegido no es lo que se sirve. Es el único
        // estado que se puede malinterpretar, así que se dice con palabras.
        const pend = x.elegido && x.elegido !== x.en_vigor
          ? '<span class="ctx-todos__pend" title="Elegido ' + miles(x.elegido)
            + ', entra al reiniciar el motor">pendiente</span>'
          : '';
        return '<tr><td>' + x.modelo + marca(x.modelo) + '</td>'
          + '<td>' + x.motor + '</td>'
          + '<td class="ctx-tabla__n">' + miles(x.en_vigor) + pend + '</td>'
          + '<td>' + x.de_donde + '</td></tr>';
      }).join('')
      + '</tbody></table>'
      + '<div class="ctx-todos__nota">' + (d.explicacion || '') + '</div>';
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
  //
  // SE LLAMABAN `chat-model` Y `agent-model`, QUE NO EXISTEN. Los selectores
  // son `model-select` y `agent-model-select`, así que el `?.` se tragaba
  // las dos líneas sin decir nada y la ficha seguía enseñando los números del
  // modelo ANTERIOR: un dato falso con cara de dato bueno, que es la peor
  // clase. Salió el 3 de diciembre de 2026, enterrado bajo treinta y cinco
  // falsos positivos del examen de interfaz.
  document.getElementById('model-select')?.addEventListener('change', () => { datos = null; });
  document.getElementById('agent-model-select')?.addEventListener('change', () => { datos = null; });
  // Abrir o cerrar el terminal cambia de que modelo se habla, asi que lo
  // guardado ya no vale.
  document.getElementById('btn-toggle-cli')?.addEventListener('click', () => { datos = null; });
  document.getElementById('btn-cli-close')?.addEventListener('click', () => { datos = null; });
  window.ContextoNiveles = { traer, refrescar: () => { datos = null; } };
})();
