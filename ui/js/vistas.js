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
    if (nombre === 'biblioteca' && typeof biblioCargar === 'function') biblioCargar();
    if (nombre === 'tablero' && typeof tabCargar === 'function') tabCargar();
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
  ['biblio-cerrar', 'tab-cerrar', 'lab-cerrar'].forEach(function (id) {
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
  /* El historial plegable.                                             */
  /*                                                                    */
  /* Alfa: "haz que el historial de chats se pueda ocultar y desplegar,  */
  /* así ganamos espacio para incluir nuevos botones en el panel         */
  /* izquierdo". Plegado, la sección deja de estirarse y lo de debajo    */
  /* sube a ocupar el sitio.                                            */
  /* ------------------------------------------------------------------ */
  const seccion = document.getElementById('nav-conversaciones');
  const boton = document.getElementById('plegar-historial');
  const CERRADO = 'violeta.historialPlegado';

  function plegar(si) {
    if (!seccion || !boton) return;
    seccion.classList.toggle('plegada', si);
    boton.setAttribute('aria-expanded', si ? 'false' : 'true');
    try { localStorage.setItem(CERRADO, si ? '1' : '0'); } catch (e) {}
  }

  boton?.addEventListener('click', function () {
    plegar(!seccion.classList.contains('plegada'));
  });

  let plegado = false;
  try { plegado = localStorage.getItem(CERRADO) === '1'; } catch (e) {}
  plegar(plegado);

  // La cuenta al lado del rótulo: plegado, es lo único que te dice cuántas
  // conversaciones hay ahí dentro.
  const lista = document.getElementById('sessions-list');
  const cuenta = document.getElementById('sesiones-cuenta');
  if (lista && cuenta) {
    const contar = function () {
      const n = lista.querySelectorAll('.session-item, .sesion, [data-session-id]').length;
      cuenta.textContent = n ? String(n) : '';
    };
    new MutationObserver(contar).observe(lista, { childList: true, subtree: true });
    contar();
  }
})();
