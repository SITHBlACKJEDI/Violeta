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

  /* --- LA MEMORIA SE REPLIEGA SOLA ------------------------------------ */
  /*                                                                      */
  /* Alfa, 21 de septiembre de 2026, probandola: «al clickear memoria se   */
  /* desplegara y esos botones se corrieran hacia abajo sin correr el     */
  /* boton configuracion, el configuracion queda fijo. Ya si no quiero    */
  /* usar el boton de memoria, al dejar de estar ubicado ahi, despues de  */
  /* unos segundos deberia replegarse solo para volver a dejar toda la    */
  /* gama de botones visible al usuario».                                 */
  /*                                                                      */
  /* Config ya estaba fijo --vive en `.sidebar-footer`, fuera del scroll-- */
  /* y Dimension V y Cerebro ya se corrian. Lo que fallaba era el tope de  */
  /* la lista: 34vh con su propio scroll DENTRO del scroll de la columna,  */
  /* que es lo que la hacia parecer «muy reducida». Eso se sube en la CSS. */
  /* Esto de aqui es la otra mitad: que se cierre sola.                   */
  /*                                                                      */
  /* CUATRO FRENOS, y cada uno evita un enfado distinto:                  */
  /*   - el raton encima del boton o de la lista: la esta usando.         */
  /*   - algo con el foco dentro: esta escribiendo o navegando con el     */
  /*     teclado, y cerrarle el panel le tira el foco al vacio.           */
  /*   - la vista del centro es `memoria`: esta trabajando con ella.      */
  /*   - una ventana abierta encima: el clic que la cierre no es para     */
  /*     esto.                                                            */
  /* Y SEIS SEGUNDOS, no dos: un panel que se cierra mientras lo lees es  */
  /* peor que uno que se queda abierto. Cualquier interaccion reinicia.   */
  /*                                                                      */
  /* Se cierra con `boton.click()` a proposito, no tocando el atributo a  */
  /* mano: asi pasa por el mismo camino que un clic suyo y queda          */
  /* recordado en localStorage. Dos caminos para cerrar lo mismo se       */
  /* separan en cuanto alguien toque uno.                                 */
  /* -------------------------------------------------------------------- */
  (function memoriaSeRepliegaSola() {
    const boton = document.getElementById('plegar-memoria');
    const lista = document.getElementById('memory-list');
    if (!boton || !lista) return;
    const ESPERA_MS = 6000;
    let reloj = null;

    function laEstaUsando() {
      const foco = document.activeElement;
      // EL FOCO CUENTA DENTRO DE LA LISTA, NO EN EL BOTON. Escrito al
      // reves la primera vez y medido en el navegador a los diez minutos:
      // pulsar un boton le da el foco, asi que el propio clic que la
      // desplegaba dejaba el freno puesto para siempre y no se replegaba
      // nunca. Con el foco en el boton no se pierde nada al cerrar: el foco
      // se queda donde esta y ahi mismo se vuelve a abrir con Enter.
      return boton.matches(':hover') || lista.matches(':hover')
          || !!(foco && lista.contains(foco));
    }

    function cancelar() {
      if (reloj) { clearTimeout(reloj); reloj = null; }
    }

    function programar() {
      cancelar();
      if (boton.getAttribute('aria-expanded') !== 'true') return;
      reloj = setTimeout(function () {
        reloj = null;
        if (boton.getAttribute('aria-expanded') !== 'true') return;
        if (laEstaUsando()) return programar();
        if (app && app.dataset.vista === 'memoria') return programar();
        // `.active`, NO `:not([hidden])`. Escrito con `hidden` la primera vez
        // y medido: las ventanas de esta aplicacion se abren y cierran con la
        // clase `.active` (ui/css/style.css, `.modal-overlay`), asi que
        // `:not([hidden])` casaba con las DIEZ ventanas cerradas del HTML y el
        // freno estaba puesto siempre. Un freno que nunca suelta es lo mismo
        // que no haber escrito la funcion.
        if (document.querySelector('.modal-overlay.active')) return programar();
        boton.click();
      }, ESPERA_MS);
    }

    [boton, lista].forEach(function (el) {
      el.addEventListener('mouseenter', cancelar);
      el.addEventListener('focusin', cancelar);
      el.addEventListener('mouseleave', programar);
      el.addEventListener('focusout', programar);
    });
    // Al desplegarla, la cuenta empieza ya: si la abre y se va sin pasar por
    // encima, tambien tiene que cerrarse.
    boton.addEventListener('click', function () { setTimeout(programar, 0); });

    // Y AL ABRIRLA, QUE SE VEA ENTERA. Desplegar una lista que se queda medio
    // fuera del borde de abajo obliga a buscarla con la rueda, y es justo lo
    // que hacia parecer que no se habia desplegado.
    boton.addEventListener('click', function () {
      if (boton.getAttribute('aria-expanded') !== 'true') return;
      setTimeout(function () {
        try { lista.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }
        catch (e) { /* sin scroll suave tampoco pasa nada */ }
      }, 30);
    });
  })();
})();
