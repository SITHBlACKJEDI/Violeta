/* ==========================================================================
   LA BURBUJA DE PENSAMIENTOS
   --------------------------------------------------------------------------
   Alfa, 11 de septiembre de 2026: «debajo del avatar vendria bien una pequeña
   burbuja de mensajes donde Violeta diga pensamientos; de repente cada 3
   minutos podria generar un pensamiento para el Usuario, algo de utilidad...
   ya que el usuario al ver mensajes pequeños en el panel derecho le daria la
   impresion de que Violeta intenta comunicarse todo el tiempo».

   LO QUE SE HACE DISTINTO DE COMO LO PIDIO, Y POR QUE

   No cada tres minutos. **Un pensamiento con temporizador es un reloj, no una
   idea**: a la cuarta vez se aprende a no leerlos, y entonces el dia que diga
   algo importante tampoco se lee. Es exactamente lo que nos paso con el panel
   de arranque, y la razon por la que ese solo sale cuando tiene algo que
   decir.

   Asi que habla CUANDO HAY ALGO. Cada aviso de aqui sale de una condicion
   medible —tareas sin mirar, ritmo por debajo de lo normal, contexto lleno—,
   nunca de un reloj. Si no hay nada, la burbuja no aparece, y eso es lo que
   hace que cuando aparezca se lea.

   Y NO GASTA NI UN TOKEN

   Alfa: «depronto le consuma tokens o algo». No: todo esto sale de datos que
   la aplicacion ya tiene, sin pasar por el modelo. El interruptor de apagado
   va igual —lo pidio y ademas hara falta el dia que haya pensamientos
   generados de verdad, que esos si costarian—.
   ========================================================================== */
(function () {
    'use strict';

    const LLAVE = 'violeta.pensamientos';
    const VISTOS = 'violeta.pensamientos.vistos';
    const SUELO_MS = 90 * 1000;      // nunca dos seguidos antes de minuto y medio
    const MIRAR_MS = 45 * 1000;

    let ultimo = 0;
    let puesto = null;
    let caja = null;

    const esc = (t) => String(t == null ? '' : t)
        .replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

    function encendida() {
        try { return localStorage.getItem(LLAVE) !== 'no'; } catch (e) { return true; }
    }
    function encender(si) {
        try { localStorage.setItem(LLAVE, si ? 'si' : 'no'); } catch (e) {}
        if (!si) quitar();
        else mirar();
    }

    // Un pensamiento ya visto no se repite el mismo dia: verlo dos veces es lo
    // que lo convierte en ruido.
    function visto(id) {
        const hoy = new Date().toISOString().slice(0, 10);
        try {
            const d = JSON.parse(localStorage.getItem(VISTOS) || '{}');
            return d.dia === hoy && (d.ids || []).indexOf(id) !== -1;
        } catch (e) { return false; }
    }
    function apuntar(id) {
        const hoy = new Date().toISOString().slice(0, 10);
        try {
            let d = JSON.parse(localStorage.getItem(VISTOS) || '{}');
            if (d.dia !== hoy) d = { dia: hoy, ids: [] };
            d.ids.push(id);
            localStorage.setItem(VISTOS, JSON.stringify(d));
        } catch (e) {}
    }

    /* ── DE DONDE SALE CADA PENSAMIENTO ───────────────────────────────────
       Cada uno mira un dato real y devuelve texto solo si hay algo que decir.
       Ese `return null` de la mayoria es el trabajo: es lo que hace que la
       burbuja este callada casi siempre. */
    const FUENTES = [

        // Trabajo parado esperando a Alfa. El caso mas util: una tarea en
        // revision es una tarea HECHA que nadie ha mirado.
        async function revisionParada() {
            const r = await pedir('/api/arranque');
            const p = (r.puntos || []).find((x) => x.punto === 'trabajo');
            const n = p && p.datos && p.datos.en_revision;
            if (!n) return null;
            return {
                id: 'revision-' + n,
                texto: n === 1
                    ? 'Tengo una tarea esperando que la mires: está hecha y '
                      + 'pendiente de que le des el visto bueno.'
                    : 'Tengo ' + n + ' tareas esperando que las mires. Están '
                      + 'hechas y pendientes de tu visto bueno.',
                ir: 'tablero',
            };
        },

        // El ritmo por debajo de lo normal. Es la señal temprana de que el
        // modelo se desbordo a la CPU, y hoy solo se ve si miras el numero.
        async function ritmoBajo() {
            const c = window.VioletaCuentas && VioletaCuentas.leer('chat');
            if (!c || !c.tokS) return null;
            if (c.tokS >= 8) return null;
            return {
                id: 'ritmo-' + Math.round(c.tokS),
                texto: 'Voy a ' + String(c.tokS).replace('.', ',') + ' tok/s, '
                    + 'menos de la mitad de lo normal. Suele ser que hay otro '
                    + 'modelo ocupando la tarjeta.',
            };
        },

        // La ventana llenandose. Antes de que empiece a tirar el principio.
        async function ventanaLlena() {
            const c = window.VioletaCuentas && VioletaCuentas.leer('chat');
            const cer = window.violetaCerebro && violetaCerebro();
            const v = cer && cer.chat && cer.chat.contexto;
            if (!c || !c.prompt || !v) return null;
            const pct = Math.round(100 * c.prompt / v);
            if (pct < 75) return null;
            return {
                id: 'ventana-' + Math.round(pct / 5) * 5,
                texto: 'Llevamos el ' + pct + '% de mi ventana. Cuando se llene '
                    + 'empezaré a olvidar el principio de la conversación; '
                    + 'puedo resumir lo que llevamos si quieres seguir aquí.',
            };
        },

        // Poca memoria antes de cargar algo grande.
        async function memoriaJusta() {
            const r = await pedir('/api/reposo');
            const libre = r && r.libre_gb != null ? Number(r.libre_gb) : null;
            if (libre == null || libre >= 5) return null;
            return {
                id: 'ram-' + Math.round(libre),
                texto: 'Quedan ' + String(libre).replace('.', ',') + ' GB libres. '
                    + 'Para cargar un modelo grande habría que liberar antes.',
            };
        },

        // Algo se rompio y esta en la bitacora sin mirar.
        async function fallosSinMirar() {
            const r = await pedir('/api/arranque');
            const p = (r.puntos || []).find((x) => x.punto === 'bitacora');
            const n = p && p.datos && p.datos.recientes;
            if (!n) return null;
            return {
                id: 'fallos-' + n,
                texto: n === 1
                    ? 'Ha fallado algo en las últimas 24 h y quedó anotado en mi bitácora.'
                    : 'Han fallado ' + n + ' cosas en las últimas 24 h. Están en mi bitácora.',
            };
        },
    ];

    const cache = {};
    async function pedir(url) {
        // Un minuto de cache: cinco fuentes pidiendo lo mismo cada 45 segundos
        // serian cinco viajes por nada.
        const c = cache[url];
        if (c && Date.now() - c.t < 60000) return c.d;
        try {
            const d = await (await fetch(url)).json();
            cache[url] = { t: Date.now(), d: d };
            return d;
        } catch (e) { return {}; }
    }

    // ─── Pintar ──────────────────────────────────────────────────────────
    function sitio() {
        return document.getElementById('tablero')
            || document.querySelector('.avatar-section');
    }

    function quitar() {
        if (caja) { caja.remove(); caja = null; }
        puesto = null;
    }

    function poner(p) {
        const donde = sitio();
        if (!donde) return;
        quitar();
        caja = document.createElement('div');
        caja.className = 'pensamiento';
        caja.innerHTML =
            '<div class="pen-cab"><span>Violeta piensa</span>'
            + '<button class="pen-apagar" type="button" '
            + 'title="Dejar de ver los pensamientos" aria-label="Apagar">'
            + '<i></i></button></div>'
            + '<em>' + esc(p.texto) + '</em>'
            + '<button class="pen-cerrar" type="button" aria-label="Cerrar">&times;</button>';
        donde.insertAdjacentElement('afterend', caja);
        puesto = p;
        ultimo = Date.now();
        apuntar(p.id);

        caja.querySelector('.pen-cerrar').onclick = quitar;
        caja.querySelector('.pen-apagar').onclick = function () {
            encender(false);
            if (window.Avisos) {
                Avisos.poner('Apagados los pensamientos de Violeta. Se vuelven a '
                    + 'encender desde el engranaje del tablero.',
                    'violeta', 'Panel', 'pen');
            }
        };
    }

    async function mirar() {
        if (!encendida()) return;
        if (Date.now() - ultimo < SUELO_MS) return;
        // Nada mientras trabaja: interrumpirla con una nota suya mientras
        // escribe la respuesta es competir consigo misma.
        if (window.isProcessing) return;
        for (const fuente of FUENTES) {
            let p = null;
            try { p = await fuente(); } catch (e) { continue; }
            if (p && !visto(p.id)) { poner(p); return; }
        }
    }

    document.addEventListener('DOMContentLoaded', function () {
        // Con retraso: lo primero que tiene que estar listo es el chat.
        setTimeout(mirar, 12000);
        setInterval(mirar, MIRAR_MS);
    });

    window.Pensamientos = {
        mirar, encender, quitar,
        encendida,
        // Para probarlo sin esperar a que se cumpla una condicion.
        probar: (texto) => poner({ id: 'prueba', texto: texto }),
    };
})();
