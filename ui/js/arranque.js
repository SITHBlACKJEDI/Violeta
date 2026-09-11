/* ==========================================================================
   EL ARRANQUE · lo que Violeta se revisa a sí misma al empezar
   --------------------------------------------------------------------------
   Alfa, 11 de septiembre de 2026: «he estado preguntándome qué protocolos
   debería ejecutar Violeta todos los días al empezar, qué debería revisar».

   DOS DECISIONES QUE HACEN QUE ESTO NO ESTORBE

   1. **No se abre solo cada vez.** Se abre una vez al día, y solo si hay algo
      que mirar. Un panel que sale siempre, aunque todo esté bien, se aprende a
      cerrar sin leerlo en tres días, y entonces el día que diga algo
      importante tampoco se lee.

   2. **No bloquea.** Sale al lado, se cierra con Esc, y Violeta funciona
      igual sin abrirlo. Una revisión que obliga a atenderla antes de trabajar
      es un peaje.

   El botón del estado —el «LISTA» de debajo del avatar— es el que lo abre a
   mano, porque es donde uno mira cuando se pregunta si está todo bien.
   ========================================================================== */
(function () {
    'use strict';

    const HOY = () => new Date().toISOString().slice(0, 10);
    const CLAVE = 'violeta.arranque.visto';

    let ultimo = null;

    const esc = (t) => (typeof escapeHtml === 'function'
        ? escapeHtml(t)
        : String(t == null ? '' : t).replace(/[&<>"']/g, (c) => ({
            '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
        })[c]));

    const ICONO = {
        bien: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"'
            + ' stroke-linecap="round" stroke-linejoin="round"><path d="M20 6L9 17l-5-5"/></svg>',
        ojo: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"'
            + ' stroke-linecap="round"><path d="M12 8v5M12 17h.01"/></svg>',
        mal: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"'
            + ' stroke-linecap="round"><path d="M18 6L6 18M6 6l12 12"/></svg>',
    };

    function caja() {
        let c = document.getElementById('arranque');
        if (c) return c;
        c = document.createElement('aside');
        c.id = 'arranque';
        c.className = 'arranque';
        c.hidden = true;
        document.body.appendChild(c);
        return c;
    }

    function cerrar() {
        const c = document.getElementById('arranque');
        if (c) c.hidden = true;
        try { localStorage.setItem(CLAVE, HOY()); } catch (e) {}
    }

    function pintar(r, conPruebas) {
        const c = caja();
        c.hidden = false;
        c.innerHTML =
            '<header class="arr-cab arr-' + esc(r.veredicto) + '">'
            + '<span class="arr-ico">' + ICONO[r.veredicto] + '</span>'
            + '<b>' + esc(r.frase) + '</b>'
            + '<span class="arr-ms">' + (r.tardo_ms > 1500
                ? (r.tardo_ms / 1000).toFixed(1).replace('.', ',') + ' s'
                : r.tardo_ms + ' ms') + '</span>'
            + '<button class="arr-cerrar" aria-label="Cerrar">✕</button>'
            + '</header>'
            + '<div class="arr-puntos">'
            + (r.puntos || []).map(function (p) {
                return '<div class="arr-punto arr-' + esc(p.nivel) + '">'
                    + '<span class="arr-ico">' + ICONO[p.nivel] + '</span>'
                    + '<div class="arr-txt">'
                    + '<b>' + esc(p.titulo) + '</b>'
                    + '<span>' + esc(p.detalle) + '</span>'
                    // El arreglo solo cuando hay algo que arreglar: una línea
                    // de consejo debajo de algo que está bien es ruido.
                    + (p.arreglo ? '<i>' + esc(p.arreglo) + '</i>' : '')
                    + '</div></div>';
              }).join('')
            + '</div>'
            + '<footer class="arr-pie">'
            + (conPruebas ? ''
                : '<button class="arr-pruebas">Correr también las pruebas'
                  + ' <span>~23 s</span></button>')
            + '<button class="arr-otra">Repetir</button>'
            + '</footer>';

        c.querySelector('.arr-cerrar').onclick = cerrar;
        c.querySelector('.arr-otra').onclick = function () { revisar(conPruebas, true); };
        const bp = c.querySelector('.arr-pruebas');
        if (bp) bp.onclick = function () {
            bp.textContent = 'Corriendo las pruebas…';
            bp.disabled = true;
            revisar(true, true);
        };
    }

    async function revisar(conPruebas, mostrarSiempre) {
        try {
            const r = await (await fetch('/api/arranque'
                + (conPruebas ? '?pruebas=1' : ''))).json();
            ultimo = r;
            // Si está todo bien y nadie lo pidió, no se enseña. Ese es el
            // trato: solo molesta cuando tiene algo que decir.
            if (!mostrarSiempre && r.veredicto === 'bien') {
                try { localStorage.setItem(CLAVE, HOY()); } catch (e) {}
                return r;
            }
            pintar(r, conPruebas);
            return r;
        } catch (e) {
            return null;
        }
    }

    // Una vez al día. Se apunta el día, no la hora: abrir Violeta cuatro veces
    // en una tarde no son cuatro arranques.
    function alEmpezar() {
        let visto = null;
        try { visto = localStorage.getItem(CLAVE); } catch (e) {}
        if (visto === HOY()) return;
        // Con retraso: lo primero que tiene que estar listo es el chat, no un
        // panel de diagnóstico.
        setTimeout(function () { revisar(false, false); }, 2500);
    }

    document.addEventListener('keydown', function (e) {
        if (e.key !== 'Escape') return;
        const c = document.getElementById('arranque');
        if (c && !c.hidden) { cerrar(); e.stopPropagation(); }
    });

    // El rótulo de estado del avatar lo abre a mano: es donde uno mira cuando
    // se pregunta si está todo bien.
    document.addEventListener('DOMContentLoaded', function () {
        const est = document.querySelector('.avatar-status');
        if (est) {
            est.style.cursor = 'pointer';
            est.title = 'Revisar el estado de Violeta';
            est.addEventListener('click', function () { revisar(false, true); });
        }
        alEmpezar();
    });

    window.Arranque = { revisar: revisar, cerrar: cerrar,
                        ultimo: function () { return ultimo; } };
})();
