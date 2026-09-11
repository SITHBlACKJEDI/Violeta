/* ==========================================================================
   LA MEMORIA, EN EL CENTRO
   --------------------------------------------------------------------------
   Alfa, 11 de septiembre de 2026: «así como chat, biblioteca, laboratorio,
   tablero y memoria abren el panel completo en el espacio de trabajo, los
   subbotones de memoria también deberían hacerlo; así podemos organizar la
   información más bonita, más visible y de forma más elegante, que allá abajo
   veo que queda como muy acosado para el humano visualizar ahí información
   cosita por cosita con el slide bar».

   POR QUÉ ES MEJOR QUE LO QUE HABÍA, Y NO SÓLO MÁS GRANDE

   Lo que propone es que **el centro sea el espacio de trabajo y el panel
   izquierdo el índice** — que es cómo funcionan VS Code y Antigravity, y la
   razón por la que se pueden usar todo el día. Mirar la memoria por una
   rendija de 180 px es *consultarla*; verla en el centro es **trabajarla**:
   comparar entradas, editar varias seguidas, buscar.

   LA CONDICIÓN QUE LE PUSE

   Que abrir esto NO cueste perder el hilo. Se vuelve al chat con Esc o con la
   X, y el chat no se desmonta: sigue donde estaba, con su conversación y su
   scroll. Un espacio de trabajo que cobra por entrar se deja de usar.
   ========================================================================== */
(function () {
    'use strict';

    let categoria = 'facts';

    const esc = (t) => String(t == null ? '' : t)
        .replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

    function G(id) { return document.getElementById(id); }

    /* Los datos ya los tiene `app.js` en `memoryData` / `agentMemoryData`, y
       los reutilizo en vez de volver a pedirlos: dos copias de lo mismo se
       desincronizan en cuanto alguien edite por un lado. */
    function traer(cat) {
        const d = window.memoryData || {};
        if (cat === 'user') {
            const n = d.identity && d.identity.user_name;
            return n ? [{ clave: 'Cómo te llamas', valor: n }] : [];
        }
        if (cat === 'agent_memory') {
            const a = window.agentMemoryData || {};
            const salida = [];
            [['files_read', 'Archivos leídos'], ['files_edited', 'Archivos editados'],
             ['decisions', 'Decisiones'], ['open_tasks', 'Tareas abiertas'],
             ['discovered_bugs', 'Fallos encontrados']].forEach(([k, nom]) => {
                (a[k] || []).forEach((x) => salida.push({
                    clave: nom,
                    valor: typeof x === 'string' ? x : (x.texto || x.path || JSON.stringify(x)),
                }));
            });
            return salida;
        }
        return (d[cat] || []).map((x, i) => ({
            clave: x.key || x.name || x.trait || ('#' + (i + 1)),
            valor: x.value || x.description || x.observation || x.entry || x.content || '',
            cuando: x.timestamp || x.created_at || '',
            idx: i,
        }));
    }

    function nombreDe(cat) {
        // El nombre que Alfa reconoce, no la clave del campo. Lo publica
        // renderMemory al pintar la lista del panel izquierdo, asi que las dos
        // listas dicen lo mismo por construccion.
        return (window.MEMORY_NOMBRES && window.MEMORY_NOMBRES[cat]) || cat;
    }

    function pintar(cat) {
        if (cat) categoria = cat;
        const cuerpo = G('mem-cuerpo');
        const titulo = G('mem-titulo');
        if (!cuerpo) return;

        // Las pestañas de categoría, arriba: entrar por una y poder saltar a
        // otra sin volver al panel izquierdo es medio motivo de traerlo aquí.
        const tabs = G('mem-tabs');
        if (tabs) {
            tabs.innerHTML = '';
            (window.MEMORY_ORDEN || []).forEach((k) => {
                const n = traer(k).length;
                const b = document.createElement('button');
                b.type = 'button';
                b.className = 'mem-tab';
                b.setAttribute('aria-pressed', k === categoria ? 'true' : 'false');
                b.innerHTML = esc(nombreDe(k)) + (n ? ' <i>' + n + '</i>' : '');
                b.onclick = () => pintar(k);
                tabs.appendChild(b);
            });
        }

        const filas = traer(categoria);
        if (titulo) titulo.textContent = nombreDe(categoria);

        if (!filas.length) {
            cuerpo.innerHTML = '<div class="mem-vacio">Aquí no hay nada todavía.'
                + '<span>Lo que Violeta aprenda de ti, o lo que le enseñes, '
                + 'aparecerá aquí.</span></div>';
            return;
        }

        cuerpo.innerHTML = filas.map((f) => (
            '<article class="mem-ficha">'
            + '<header><b>' + esc(f.clave) + '</b>'
            + (f.cuando ? '<time>' + esc(String(f.cuando).slice(0, 10)) + '</time>' : '')
            + '</header>'
            + '<p>' + esc(f.valor) + '</p>'
            + '</article>'
        )).join('');
    }

    /* ── Entrar y salir ───────────────────────────────────────────────── */
    function abrir(cat) {
        if (!window.Vistas) return;
        pintar(cat);
        Vistas.ir('memoria');
    }

    document.addEventListener('DOMContentLoaded', function () {
        // Los sub-botones del panel izquierdo abren esto. Se engancha en
        // captura y por delegación: la lista se repinta entera cada vez que
        // cambia la memoria, así que un escucha por botón se perdería.
        document.addEventListener('click', function (e) {
            const pill = e.target.closest && e.target.closest('.memory-pill');
            if (!pill || !pill.dataset.category) return;
            if (pill.classList.contains('memory-pill--disabled')) return;
            e.stopImmediatePropagation();
            e.preventDefault();
            abrir(pill.dataset.category);
        }, true);

        G('mem-cerrar')?.addEventListener('click', () => window.Vistas && Vistas.ir('chat'));
        G('mem-anadir')?.addEventListener('click', () => {
            if (typeof showEditModal === 'function') {
                showEditModal({ mode: 'add', category: categoria });
            }
        });
    });

    window.VistaMemoria = { abrir, pintar, categoria: () => categoria };
})();
