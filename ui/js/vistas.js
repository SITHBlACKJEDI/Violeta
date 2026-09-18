/* Las vistas del centro: chat, biblioteca, tablero.
 *
 * Alfa, 6 de septiembre de 2026: "haz que biblioteca y tablero no aparezcan
 * simplemente como ventanas emergentes, debe ser un panel visible, como una
 * pestaña, para organizar diferentes paneles como un NOTION".
 *
 * Eran dos ventanas a pantalla completa con fondo oscuro: para mirar una
 * tarea había que tapar la conversación, y al cerrarla se perdía el sitio.
 * Ahora la columna del centro tiene TRES vistas y los botones de la izquierda
 * eligen cuál. Los paneles laterales no se mueven.
 *
 * Aquí no hay lógica de biblioteca ni de tablero: eso sigue en biblioteca.js
 * y tareas.js sin tocar. Esto solo decide QUÉ SE VE.
 */
(function () {
  const app = document.querySelector('.app');
  const VISTAS = {
    chat:       { el: () => document.querySelector('.chat-main') },
    biblioteca: { el: () => document.getElementById('biblio-fondo') },
    tablero:    { el: () => document.getElementById('tab-fondo') },
    laboratorio:{ el: () => document.getElementById('lab-fondo') },
    // La memoria tambien ocupa el centro: los subbotones del panel izquierdo
    // la abren aqui en vez de desplegarse en una rendija de 180px.
    memoria:    { el: () => document.getElementById('mem-fondo') },
    // Alfa, 17 de septiembre de 2026: dos botones mas debajo de Memoria, y
    // «un area de visualizacion para ver paneles enteros». Entran por aqui,
    // con el mismo mecanismo: una dimension interna, no otra aplicacion.
    dimensionv: { el: () => document.getElementById('dv-fondo') },
    cerebro:    { el: () => document.getElementById('cw-fondo') },
  };

  const RECUERDO = 'violeta.vista';
  let actual = 'chat';

  function ir(nombre) {
    if (!VISTAS[nombre]) nombre = 'chat';
    actual = nombre;
    for (const [k, v] of Object.entries(VISTAS)) {
      const el = v.el();
      if (el) el.hidden = (k !== nombre);
    }
    // `.chat-main` no se oculta con [hidden] sino por CSS, porque es un flex
    // item con reglas propias; el atributo lo pondría en display:none y se
    // perdería el layout al volver.
    const chat = VISTAS.chat.el();
    if (chat) chat.hidden = false;
    if (app) app.dataset.vista = nombre;

    // IR AL CHAT SIGNIFICA QUERER EL CHAT, pase lo que pase.
    //
    // El modo «solo el agente» oculta todo lo del chat menos el terminal, y
    // pulsar el boton de Chat no lo deshacia: Alfa pulsaba Chat, la vista
    // cambiaba a «chat»... y seguia sin ver el chat. Medido el 12 de
    // septiembre: `vuelve_el_chat: false`.
    //
    // Un boton que dice «Chat» y no trae el chat es peor que no tenerlo,
    // porque el usuario deja de buscar la salida donde estaba.
    if (nombre === 'chat' && app && app.classList.contains('solo-agente')
        && window.violetaSoloAgente) {
        window.violetaSoloAgente(false);
    }

    document.querySelectorAll('.btn-vista').forEach(function (b) {
      b.setAttribute('aria-current', b.dataset.vista === nombre ? 'true' : 'false');
    });
    // El laboratorio lee del disco y pregunta al motor: se pinta al ENTRAR,
    // no al cargar la pagina, porque si nadie mira no hace falta.
    if (nombre === 'laboratorio' && window.Laboratorio) window.Laboratorio.pintar();

    // BIBLIOTECA Y TABLERO SE ABRIAN VACIOS. El critico del 2026-09-07 lo
    // vio a la primera: insignia "6", lista con cero hijos, ni siquiera el
    // estado vacio. La causa era mia y de la noche anterior: el
    // stopImmediatePropagation de abajo se adelanta a biblioAbrir(true) y
    // tabAbrir(true) para que no abran la ventana emergente... y esos dos
    // eran justo los que llamaban a biblioCargar() y tabCargar(). Quite la
    // ventana y me lleve los datos con ella. Se cargan aqui, al entrar.
    if (nombre === 'memoria' && window.VistaMemoria) VistaMemoria.pintar();
    if (nombre === 'biblioteca' && typeof biblioCargar === 'function') biblioCargar();
    if (nombre === 'tablero' && typeof tabCargar === 'function') tabCargar();
    if (nombre === 'dimensionv' && window.DimensionV) DimensionV.pintar();
    if (nombre === 'cerebro' && window.CerebroVista) CerebroVista.pintar();
    try { localStorage.setItem(RECUERDO, nombre); } catch (e) {}
  }

  document.querySelectorAll('.btn-vista').forEach(function (b) {
    b.addEventListener('click', function (e) {
      // Se adelanta a los manejadores viejos de biblioteca.js y tareas.js,
      // que llamaban a biblioAbrir(true) / tabAbrir(true).
      e.stopImmediatePropagation();
      ir(b.dataset.vista);
    }, true);
  });

  // Las X de las cabeceras ya no cierran una ventana: vuelven al chat.
  ['biblio-cerrar', 'tab-cerrar', 'lab-cerrar', 'mem-cerrar', 'dv-cerrar', 'cw-cerrar'].forEach(function (id) {
    const b = document.getElementById(id);
    if (!b) return;
    b.title = 'Volver al chat';
    b.addEventListener('click', function (e) {
      e.stopImmediatePropagation();
      ir('chat');
    }, true);
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && actual !== 'chat') ir('chat');
  });

  // Para que otro código pueda llevarte a una vista (p. ej. cuando Violeta
  // guarda algo en la biblioteca y quiere que lo veas).
  window.Vistas = { ir, actual: () => actual };

  let guardada = 'chat';
  try { guardada = localStorage.getItem(RECUERDO) || 'chat'; } catch (e) {}
  ir(guardada);


  /* ------------------------------------------------------------------ */
  /* Las secciones del panel izquierdo se pliegan.                      */
  /*                                                                    */
  /* Alfa: "haz que el historial de chats se pueda ocultar y desplegar,  */
  /* asi ganamos espacio para incluir nuevos botones en el panel         */
  /* izquierdo". Plegada, la seccion deja de estirarse y lo de debajo    */
  /* sube a ocupar el sitio.                                            */
  /*                                                                    */
  /* SIRVE PARA CUALQUIERA, y no por gusto de generalizar: el 11 de      */
  /* septiembre la memoria se mudo aqui desde el panel derecho, y dos    */
  /* secciones una encima de otra donde solo una se pliega se lee como   */
  /* que a la otra le falta algo. Copiar las treinta lineas habria       */
  /* dejado dos versiones que se separan en cuanto se toque una.        */
  /* ------------------------------------------------------------------ */
  const PLEGABLES = [
    { seccion: 'nav-conversaciones', boton: 'plegar-historial',
      llave: 'violeta.historialPlegado',
      lista: 'sessions-list', cuenta: 'sesiones-cuenta',
      que: '.session-item, .sesion, [data-session-id]' },
    // La memoria ya no es una seccion: es un boton mas de HERRAMIENTAS, con
    // su lista colgando. Alfa: «debe ir en el mismo diseño del boton
    // LABORATORIO, TABLERO Y TODO LO DEMAS». Asi que no hay `seccion` que
    // plegar —lo que se esconde es la lista, y de eso se encarga la CSS por
    // el `aria-expanded` del boton— pero el resto del mecanismo es el mismo:
    // se recuerda, y la cuenta sale al lado del rotulo.
    { boton: 'plegar-memoria', llave: 'violeta.memoriaPlegada',
      lista: 'memory-list', cuenta: 'memoria-cuenta',
      que: '.memory-pill:not(.memory-pill--disabled)' },
  ];

  PLEGABLES.forEach(function (cfg) {
    const boton = document.getElementById(cfg.boton);
    if (!boton) return;
    // `seccion` es opcional: el historial ES una seccion y se pliega entera;
    // la memoria es un boton y lo que se pliega es su lista. El estado vive
    // en el `aria-expanded` del boton, que es el que lo dice de verdad.
    const seccion = cfg.seccion ? document.getElementById(cfg.seccion) : null;
    if (cfg.seccion && !seccion) return;

    function plegar(si) {
      if (seccion) seccion.classList.toggle('plegada', si);
      boton.setAttribute('aria-expanded', si ? 'false' : 'true');
      try { localStorage.setItem(cfg.llave, si ? '1' : '0'); } catch (e) {}
    }

    boton.addEventListener('click', function () {
      plegar(boton.getAttribute('aria-expanded') === 'true');
    });

    let plegado = false;
    try { plegado = localStorage.getItem(cfg.llave) === '1'; } catch (e) {}
    plegar(plegado);

    // La cuenta al lado del rotulo: plegada, es lo unico que te dice cuanto
    // hay ahi dentro.
    const lista = document.getElementById(cfg.lista);
    const cuenta = document.getElementById(cfg.cuenta);
    if (lista && cuenta) {
      const contar = function () {
        const n = lista.querySelectorAll(cfg.que).length;
        cuenta.textContent = n ? String(n) : '';
      };
      new MutationObserver(contar).observe(lista, { childList: true, subtree: true });
      contar();
    }
  });
})();
