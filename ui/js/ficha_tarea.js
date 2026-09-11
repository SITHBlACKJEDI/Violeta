/* ==========================================================================
   LA FICHA DE UNA TAREA · el visualizador que faltaba
   --------------------------------------------------------------------------
   Alfa, 11 de septiembre de 2026: «cada nota o ticket o etiqueta debería poder
   ser editada, y debería poder al clicar acceder a la nota y que se abra una
   ventana emergente o un visualizador de la nota».

   Y el motivo de verdad, que es peor que un hueco de interfaz: **las tareas
   que apunté llevan la nota entera con el razonamiento** —por qué se hace,
   qué se probó, qué NO haría y por qué— y en el tablero no se veía ni una
   línea de eso. Alfa tenía veintiocho tarjetas con un título cada una y todo
   el contenido invisible.

   POR QUÉ UN PANEL Y NO UNA VENTANA EMERGENTE

   Él escribió «ventana emergente o visualizador», y las dos valen, pero la
   regla que ya nos pusimos es que nada importante tape lo demás: la Biblioteca
   y el Tablero dejaron de ser modales por eso mismo. Una ficha que tapa el
   tablero impide lo que más se hace con ella —mirar una tarea y compararla con
   la de al lado—.

   Así que va al lado. Y para que quepa, el panel izquierdo se pliega entero,
   que es exactamente lo que él pidió.
   ========================================================================== */
(function () {
    'use strict';

    let abierta = null;      // el id de la tarea que se está viendo

    const esc = (t) => (typeof escapeHtml === 'function'
        ? escapeHtml(t)
        : String(t == null ? '' : t).replace(/[&<>"']/g, (c) => ({
            '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
        })[c]));

    const NOMBRES = {
        pila: 'Pila', por_hacer: 'Por hacer', en_curso: 'En curso',
        en_revision: 'En revisión', hecha: 'Hechas',
    };

    function caja() {
        return document.getElementById('tarea-ficha');
    }

    function cuando(iso) {
        if (!iso) return '';
        try {
            const d = new Date(iso);
            return d.toLocaleDateString('es-ES', { day: '2-digit', month: 'short' })
                 + ' ' + d.toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' });
        } catch (e) { return String(iso).slice(0, 16).replace('T', ' '); }
    }

    function cerrar() {
        abierta = null;
        const c = caja();
        if (c) c.hidden = true;
        document.querySelectorAll('.tarea.mirando').forEach(function (e) {
            e.classList.remove('mirando');
        });
        // El panel izquierdo vuelve solo si lo plegó la ficha, no si lo plegó
        // Alfa: quitarle un plegado que hizo él sería decidir por él.
        if (window.PanelIzq && window.PanelIzq.plegadoPorFicha()) {
            window.PanelIzq.desplegar();
        }
    }

    async function abrir(t) {
        const c = caja();
        if (!c) return;
        if (abierta === t.id) { cerrar(); return; }
        abierta = t.id;

        document.querySelectorAll('.tarea.mirando').forEach(function (e) {
            e.classList.remove('mirando');
        });
        const tarjeta = document.querySelector('.tarea[data-id="' + t.id + '"]');
        if (tarjeta) tarjeta.classList.add('mirando');

        // Sitio para la ficha: se pliega el panel izquierdo entero, que es lo
        // que pidió Alfa. Se recuerda que lo plegamos nosotros para poder
        // devolverlo al cerrar.
        if (window.PanelIzq) window.PanelIzq.plegarPorFicha();

        c.hidden = false;
        pintar(t);
    }

    function pintar(t) {
        const c = caja();
        const etiquetas = (t.etiquetas || []).map(function (e) {
            return '<span class="fic-etiq">' + esc(e) + '</span>';
        }).join('');

        c.innerHTML =
            '<header class="fic-cab">'
            + '<span class="fic-estado est-' + esc(t.estado || 'por_hacer') + '">'
            + esc(NOMBRES[t.estado] || t.estado || 'Por hacer') + '</span>'
            + '<span class="fic-prio prio-' + esc(t.prioridad || 'normal') + '">'
            + esc(t.prioridad || 'normal') + '</span>'
            + '<button class="fic-cerrar" aria-label="Cerrar la ficha">✕</button>'
            + '</header>'

            + '<label class="fic-et" for="fic-texto">Qué hay que hacer</label>'
            + '<textarea id="fic-texto" class="fic-texto" rows="2">'
            + esc(t.texto || '') + '</textarea>'

            // LA NOTA, que es lo que no se veía y es donde está todo.
            + '<label class="fic-et" for="fic-nota">La nota · el porqué, lo que se'
            + ' probó, lo que no haría</label>'
            + '<textarea id="fic-nota" class="fic-nota" rows="14" '
            + 'placeholder="Aquí cabe el razonamiento entero: por qué se hace, '
            + 'qué se midió, qué no harías y por qué.">'
            + esc(t.nota || '') + '</textarea>'

            + '<div class="fic-fila">'
            + '<label class="fic-et" for="fic-etiq">Etiquetas</label>'
            + '<input id="fic-etiq" class="fic-input" value="'
            + esc((t.etiquetas || []).join(', ')) + '" placeholder="separadas por coma">'
            + '</div>'
            + (etiquetas ? '<div class="fic-etiqs">' + etiquetas + '</div>' : '')

            + '<div class="fic-mover">'
            + Object.keys(NOMBRES).map(function (k) {
                return '<button class="fic-col' + (t.estado === k ? ' aqui' : '')
                    + '" data-mover="' + k + '">' + NOMBRES[k] + '</button>';
              }).join('')
            + '</div>'

            + '<footer class="fic-pie">'
            + '<span>creada ' + esc(cuando(t.creada || t.cuando)) + '</span>'
            + (t.hecha ? '<span>· hecha</span>' : '')
            + '<button class="fic-guardar">Guardar</button>'
            + '</footer>';

        c.querySelector('.fic-cerrar').onclick = cerrar;
        c.querySelector('.fic-guardar').onclick = function () { guardar(t); };
        c.querySelectorAll('[data-mover]').forEach(function (b) {
            b.onclick = function () { mover(t, b.dataset.mover); };
        });

        // Ctrl+Enter guarda desde cualquiera de los dos campos: escribir una
        // nota larga y tener que ir al botón con el ratón corta el hilo.
        c.querySelectorAll('textarea').forEach(function (ta) {
            ta.addEventListener('keydown', function (e) {
                if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
                    e.preventDefault();
                    guardar(t);
                }
                if (e.key === 'Escape') cerrar();
            });
        });
        const tx = c.querySelector('#fic-texto');
        if (tx) { tx.focus(); tx.setSelectionRange(tx.value.length, tx.value.length); }
    }

    async function guardar(t) {
        const c = caja();
        const cambios = {
            texto: c.querySelector('#fic-texto').value.trim(),
            nota: c.querySelector('#fic-nota').value,
            etiquetas: c.querySelector('#fic-etiq').value
                .split(',').map(function (x) { return x.trim(); })
                .filter(Boolean),
        };
        if (!cambios.texto) {
            // Una tarea sin texto es una tarjeta en blanco que nadie sabe qué
            // era. Mejor negarse que dejarla muda.
            if (window.Avisos) Avisos.poner('La tarea necesita un texto.', 'error',
                                            'Tablero', 'ficha');
            return;
        }
        try {
            const resp = await fetch('/api/tareas/' + t.id, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(cambios),
            });
            const r = await resp.json();
            if (!resp.ok) {
                if (window.Avisos) Avisos.poner(String(r.detail || resp.status),
                                                'error', 'Tablero', 'ficha');
                return;
            }
            if (typeof tabCargar === 'function') await tabCargar();
            if (window.Avisos) Avisos.poner('Guardado.', 'violeta', 'Tablero', 'ficha');
            // Se queda abierta: guardar no es cerrar, y muchas veces se guarda
            // a mitad de escribir.
            const nueva = Object.assign({}, t, cambios);
            pintar(nueva);
        } catch (e) {
            if (window.Avisos) Avisos.poner('No se pudo guardar: ' + e, 'error',
                                            'Tablero', 'ficha');
        }
    }

    async function mover(t, estado) {
        try {
            await fetch('/api/tareas/' + t.id + '/mover', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ estado: estado }),
            });
            if (typeof tabCargar === 'function') await tabCargar();
            pintar(Object.assign({}, t, { estado: estado }));
        } catch (e) { /* el aviso lo da tabCargar si falla */ }
    }

    window.FichaTarea = { abrir: abrir, cerrar: cerrar,
                          viendo: function () { return abierta; } };
})();
