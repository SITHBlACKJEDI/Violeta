/* ==========================================================================
   ESTILOS DEL TERMINAL DEL MODO AGENTE
   --------------------------------------------------------------------------
   Alfa, 11 de septiembre de 2026: «me gustaría que cambiáramos un poco los
   iconos del modo agente, que parezca más una terminal de inteligencia
   artificial real; es que esos iconos se ven como muy crayola, como muy
   primaria. Hagamos algo que sea como de maestría de universidad, algo más
   sofisticado, unos iconos más de desarrollador, de programador real».

   Y luego: «el estilo que tiene en este momento guárdalo porque también me
   gusta... pon otros tres tipos de estilos de terminal donde cambien los
   iconos, el tipo de letra».

   LA CONDICIÓN QUE HACE QUE ESTO NO SEAN CUATRO PALETAS

   Un estilo no es un juego de colores: es **iconografía, tipografía y densidad
   a la vez**. Si sólo cambian los colores, salen cuatro variantes que se
   parecen y elegir deja de significar nada. Cada uno de abajo cambia las tres
   cosas, y por eso se reconocen de un vistazo.

   POR QUÉ LOS ICONOS ESTÁN AQUÍ Y NO EN `app.js`

   Estaban incrustados en las cadenas de `pintarEvento`, uno por caso. Para
   cambiarlos había que editar el código del terminal, que es justo lo que hace
   que nadie los cambie. Ahora son una tabla: añadir un estilo es añadir una
   fila, no tocar la lógica.
   ========================================================================== */
(function () {
    'use strict';

    const LLAVE = 'violeta.terminal.estilo';
    const LLAVE_LETRA = 'violeta.terminal.letra';

    /* Los siete momentos que el terminal tiene que saber decir. Un estilo los
       nombra todos o no es un estilo: si falta uno, ese evento se queda sin
       marca y se lee como si no hubiera pasado. */
    const ESTILOS = {

        neon: {
            nombre: 'Neón',
            lema: 'El de siempre. Emoji, color vivo, espaciado amplio.',
            letra: "'JetBrains Mono', 'Fira Code', Consolas, monospace",
            tam: 12.5, alto: 1.5, espaciado: 0,
            marcas: {
                pensando: '🧠', plan: '🧠', ejecutando: '⚙️', repetido: '↩️',
                ok: '✓', mal: '✗', texto: '💬', fin: '🏁', escribiendo: '✍️',
            },
        },

        glifos: {
            nombre: 'Glifos',
            lema: 'Sin emoji. Símbolos de desarrollador, denso y estrecho.',
            letra: "'JetBrains Mono', 'Fira Code', Consolas, monospace",
            tam: 12, alto: 1.42, espaciado: 0.01,
            // Lo que Alfa pidió: nada de emoji, símbolos que un programador
            // reconoce. El rombo es «decide», el engranaje de texto es
            // «ejecuta», la flecha doble es «responde».
            marcas: {
                pensando: '◈', plan: '◈', ejecutando: '▸', repetido: '↺',
                ok: '✓', mal: '✗', texto: '⟩⟩', fin: '■', escribiendo: '▍',
            },
        },

        bitacora: {
            nombre: 'Bitácora',
            lema: 'Sin iconos. Prefijos de texto, como un log de servidor.',
            letra: "'IBM Plex Mono', Consolas, monospace",
            tam: 11.5, alto: 1.55, espaciado: 0.02,
            // Ningún símbolo: la palabra. Es lo que se lee mejor cuando hay
            // cuarenta líneas y buscas una.
            marcas: {
                pensando: 'PLAN', plan: 'PLAN', ejecutando: 'EXEC', repetido: 'SKIP',
                ok: ' OK ', mal: 'FAIL', texto: 'SAID', fin: 'DONE',
                escribiendo: 'WRIT',
            },
            encuadrado: true,
        },

        ambar: {
            nombre: 'Ámbar',
            lema: 'Terminal de fósforo. Un solo color, letra de máquina.',
            letra: "'VT323', 'Courier New', monospace",
            tam: 15, alto: 1.35, espaciado: 0.03,
            marcas: {
                pensando: '*', plan: '*', ejecutando: '$', repetido: '=',
                ok: '+', mal: '!', texto: '>', fin: '--', escribiendo: '_',
            },
            unicolor: '#F5A524',
        },

        papel: {
            nombre: 'Papel',
            lema: 'Claro y ancho. Para leer tandas largas sin cansarse.',
            letra: "'IBM Plex Mono', Consolas, monospace",
            tam: 13, alto: 1.65, espaciado: 0,
            marcas: {
                pensando: '·', plan: '·', ejecutando: '→', repetido: '↩',
                ok: '✓', mal: '×', texto: '❝', fin: '—', escribiendo: '…',
            },
            claro: true,
        },
    };

    const ORDEN = ['neon', 'glifos', 'bitacora', 'ambar', 'papel'];

    function elegido() {
        try {
            const v = localStorage.getItem(LLAVE);
            return ESTILOS[v] ? v : 'neon';
        } catch (e) { return 'neon'; }
    }

    function letraPropia() {
        try { return JSON.parse(localStorage.getItem(LLAVE_LETRA) || '{}'); }
        catch (e) { return {}; }
    }

    /** La marca de un momento, en el estilo puesto. */
    function marca(que) {
        const e = ESTILOS[elegido()] || ESTILOS.neon;
        return (e.marcas && e.marcas[que]) || '';
    }

    /** El estilo entero, para quien necesite más que la marca. */
    function actual() { return ESTILOS[elegido()] || ESTILOS.neon; }

    function aplicar(id) {
        if (id && ESTILOS[id]) {
            try { localStorage.setItem(LLAVE, id); } catch (e) {}
        }
        const e = actual();
        const panel = document.getElementById('cli-panel');
        const raiz = document.documentElement;
        if (panel) {
            panel.dataset.estilo = elegido();
            panel.classList.toggle('cli-claro', !!e.claro);
            panel.classList.toggle('cli-unicolor', !!e.unicolor);
            panel.classList.toggle('cli-encuadrado', !!e.encuadrado);
        }
        // Los ajustes propios de Alfa mandan sobre los del estilo: eligió el
        // estilo como punto de partida, no como camisa de fuerza.
        const p = letraPropia();
        raiz.style.setProperty('--cli-letra', p.familia || e.letra);
        raiz.style.setProperty('--cli-tam', (p.tam || e.tam) + 'px');
        raiz.style.setProperty('--cli-alto', String(e.alto));
        raiz.style.setProperty('--cli-espaciado', e.espaciado + 'em');
        raiz.style.setProperty('--cli-unicolor', e.unicolor || '');
        if (p.color) raiz.style.setProperty('--cli-color-propio', p.color);
        else raiz.style.removeProperty('--cli-color-propio');
        // Lo ya escrito no se repinta: sus marcas se quedan como estaban. Es
        // honesto —esas líneas ocurrieron con el otro estilo— y evita tener
        // que guardar el tipo de cada línea sólo para poder redibujarla.
    }

    function guardarLetra(cambios) {
        const p = { ...letraPropia(), ...cambios };
        Object.keys(p).forEach((k) => { if (!p[k]) delete p[k]; });
        try { localStorage.setItem(LLAVE_LETRA, JSON.stringify(p)); } catch (e) {}
        aplicar();
    }

    // ─── El panel de Config ──────────────────────────────────────────────
    function pintarPanel() {
        const caja = document.getElementById('est-lista');
        if (!caja) return;
        caja.innerHTML = '';
        const puesto = elegido();
        ORDEN.forEach((id) => {
            const e = ESTILOS[id];
            const b = document.createElement('button');
            b.type = 'button';
            b.className = 'est-opcion';
            b.setAttribute('aria-pressed', id === puesto ? 'true' : 'false');
            // La muestra lleva las marcas de ESE estilo con SU tipografia: es
            // lo que evita tener que probarlos uno a uno para ver en que se
            // diferencian.
            const m = e.marcas;
            b.innerHTML = '<b>' + e.nombre + '</b><span>' + e.lema + '</span>'
                + '<span class="est-muestra' + (e.claro ? ' claro' : '') + '"'
                + ' style="font-family:' + e.letra.replace(/"/g, '&quot;') + '">'
                + [m.plan, m.ejecutando, m.ok, m.texto].join(' ')
                + '</span>';
            b.onclick = () => {
                aplicar(id);
                caja.querySelectorAll('.est-opcion').forEach(
                    (o) => o.setAttribute('aria-pressed', 'false'));
                b.setAttribute('aria-pressed', 'true');
                if (window.Avisos) {
                    Avisos.poner('Terminal en estilo «' + e.nombre + '». Lo ya '
                        + 'escrito se queda como estaba.', 'violeta', 'Terminal', 'est');
                }
            };
            caja.appendChild(b);
        });

        const p = letraPropia();
        const tam = document.getElementById('est-tam');
        const col = document.getElementById('est-color');
        const fam = document.getElementById('est-familia');
        if (tam) { tam.value = p.tam || ''; tam.oninput = () => guardarLetra({ tam: tam.value }); }
        if (fam) { fam.value = p.familia || ''; fam.oninput = () => guardarLetra({ familia: fam.value }); }
        if (col) {
            col.value = p.color || '#E4ECF7';
            col.oninput = () => guardarLetra({ color: col.value });
        }
        const quitar = document.getElementById('est-color-quitar');
        if (quitar) quitar.onclick = () => guardarLetra({ color: '' });
        const rest = document.getElementById('est-restaurar');
        if (rest) rest.onclick = () => {
            try { localStorage.removeItem(LLAVE_LETRA); } catch (e) {}
            aplicar(); pintarPanel();
        };
    }

    document.addEventListener('DOMContentLoaded', function () {
        aplicar();
        pintarPanel();
        // Repintar al abrir Config: los ajustes pueden haber cambiado desde
        // otra pestaña o desde el propio panel.
        document.getElementById('btn-settings')?.addEventListener('click',
            () => setTimeout(pintarPanel, 60));
    });
    if (document.readyState !== 'loading') { aplicar(); pintarPanel(); }

    window.EstiloTerminal = {
        marca, actual, aplicar, elegido, guardarLetra, letraPropia, pintarPanel,
        lista: () => ORDEN.map((id) => ({ id, ...ESTILOS[id] })),
    };
})();
