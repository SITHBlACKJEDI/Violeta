// ==========================================================================
// LA BARRA DE ESCRIBIR: contadores, contexto, interruptores y adjuntar
//
// Alfa lo pidió así: "es importantísimo" saber el tope ANTES de pegar un texto
// largo, no enterarse cuando ya ha fallado. Y el contador de tokens "como en
// Pi Agent", porque el contexto es lo que de verdad se agota: sus propios
// datos decían 68% de 65K tras solo seis tareas.
//
// Los interruptores salen de lo que el servidor CONFIRMA que el modelo sabe
// hacer — Ollama publica `capabilities: [vision, tools, thinking]`. Un ojo
// apagado en un modelo que no ve imágenes es una promesa falsa, y de esas
// vive la desconfianza en una aplicación.
// ==========================================================================

(function reglaDeLaBarra() {
    const caja = document.getElementById('user-input');
    const regla = document.getElementById('regla');
    const nCar = document.getElementById('cuenta-caracteres');
    const nPal = document.getElementById('cuenta-palabras');
    const tope = document.getElementById('regla-tope');
    const ctxCaja = document.getElementById('contexto');
    const ctxTexto = document.getElementById('contexto-texto');
    const ctxBarra = document.getElementById('barra-ctx-llena');
    const interruptores = document.getElementById('interruptores');
    const aviso = document.getElementById('aviso-memoria');
    const avisoTexto = document.getElementById('aviso-memoria-texto');
    if (!caja || !regla) return;

    let cerebro = null;
    const miles = n => n.toLocaleString('es-ES');

    // Un token viene a ser unos 4 caracteres en español. Es una ESTIMACIÓN, y
    // por eso el rótulo lleva "~": prometer una cuenta exacta sin tokenizador
    // sería mentir con precisión decimal.
    const aTokens = t => Math.ceil((t || '').length / 4);

    function contar() {
        const t = caja.value;
        nCar.textContent = miles(t.length) + ' caracteres';
        nPal.textContent = miles(t.trim() ? t.trim().split(/\s+/).length : 0) + ' palabras';

        const limite = (cerebro && cerebro.chat && cerebro.chat.contexto) || 0;
        if (!limite) { tope.textContent = ''; regla.className = 'regla'; return; }

        // A la caja se le deja como mucho la mitad del contexto: la otra mitad
        // hace falta para la respuesta y para lo que ya lleva la conversación.
        const cabe = Math.floor(limite / 2);
        const usados = aTokens(t);
        const pct = usados / cabe;
        tope.textContent = usados ? '· ~' + miles(usados) + ' de ' + miles(cabe) + ' tokens' : '';
        regla.className = 'regla' + (pct > 1 ? ' pasado' : pct > 0.8 ? ' cerca' : '');
        if (pct > 1) tope.textContent += ' — no cabe';
    }

    function pintarContexto() {
        const c = cerebro && cerebro.chat;
        if (!c || !c.contexto) { ctxTexto.textContent = '—'; return; }
        ctxTexto.textContent = miles(c.contexto) + ' ctx';

        const hilo = document.getElementById('chat-messages');
        const gastado = aTokens(hilo ? hilo.innerText : '');
        const pct = Math.min(100, Math.round(100 * gastado / c.contexto));
        ctxBarra.style.width = pct + '%';
        ctxCaja.className = 'contexto' + (pct > 85 ? ' lleno' : pct > 60 ? ' medio' : '');
        ctxCaja.title = c.modelo + ' por ' + c.servidor
            + (c.tamano ? ' · ' + c.tamano : '') + '\n'
            + miles(c.contexto) + ' tokens de contexto\n'
            + '~' + miles(gastado) + ' gastados (' + pct + '%)';

        // Lo que el modelo AGUANTA frente a lo que este arranque sirve. Alfa
        // lanza llama-server a mano con -c, y saber que tiene 32K puestos de
        // los 262K posibles es justo lo que necesita para decidir si
        // relanzarlo con más antes de una sesión larga.
        if (c.contexto_maximo && c.contexto_maximo > c.contexto * 1.5) {
            ctxTexto.textContent = miles(c.contexto) + ' de ' + miles(c.contexto_maximo);
            ctxCaja.title += '\nEl modelo aguanta ' + miles(c.contexto_maximo)
                + ': relanza llama-server con -c ' + c.contexto_maximo
                + ' si vas a trabajar largo.';
        }
    }

    const ICONOS = {
        thinking: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 3a4 4 0 0 0-4 4v1a3 3 0 0 0 0 6v1a4 4 0 0 0 8 0v-1a3 3 0 0 0 0-6V7a4 4 0 0 0-4-4z"/></svg>',
        vision: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7-11-7-11-7z"/><circle cx="12" cy="12" r="3"/></svg>',
        tools: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14.7 6.3a4 4 0 0 1 5 5L20 12l-8 8H8v-4l8-8z"/></svg>'
    };
    const ETIQUETA = { thinking: 'razonar', vision: 'ver', tools: 'herramientas' };

    function guardadoDe(modelo, cap) {
        try { return localStorage.getItem('violeta.cap.' + modelo + '.' + cap) !== 'no'; }
        catch (e) { return true; }
    }

    function rotulo(cap, activo) {
        return ETIQUETA[cap] + (activo ? ': activado. Clic para apagarlo.'
                                       : ': apagado. Clic para encenderlo.');
    }

    function pintarInterruptores() {
        const c = cerebro && cerebro.chat;
        interruptores.innerHTML = '';
        if (!c || !c.capacidades || !c.capacidades.length) return;

        c.capacidades.forEach(function (cap) {
            if (cap === 'completion' || !ICONOS[cap]) return;
            const b = document.createElement('button');
            b.type = 'button';
            b.className = 'interruptor';
            const activo = guardadoDe(c.modelo, cap);
            b.setAttribute('aria-pressed', activo ? 'true' : 'false');
            b.innerHTML = ICONOS[cap] + '<span>' + ETIQUETA[cap] + '</span>';
            b.title = rotulo(cap, activo);
            b.addEventListener('click', function () {
                const nuevo = b.getAttribute('aria-pressed') !== 'true';
                b.setAttribute('aria-pressed', nuevo ? 'true' : 'false');
                b.title = rotulo(cap, nuevo);
                // Se recuerda POR MODELO: razonar en el pequeño y no en el
                // grande es una preferencia legítima, no una inconsistencia.
                try {
                    localStorage.setItem('violeta.cap.' + c.modelo + '.' + cap,
                                         nuevo ? 'si' : 'no');
                } catch (e) {}
            });
            interruptores.appendChild(b);
        });
    }

    async function mirarCerebro() {
        try { cerebro = await (await fetch('/api/cerebro')).json(); }
        catch (e) { return; }
        pintarContexto();
        pintarInterruptores();
        contar();

        pintarAviso(cerebro.memoria);
    }

    // El aviso de memoria: aparece cuando los dos modelos no caben, y SE VA
    // SOLO cuando deja de aplicar.
    //
    // CERRARLO CALLA LA SITUACIÓN, NO EL TEXTO. La primera versión guardaba la
    // frase exacta y volvía a enseñarla si cambiaba... y el texto lleva los GB
    // libres dentro, que cambian cada poco: 4,2 · 3,5 · 3,2. Alfa le daba a la
    // X, el aviso se iba, y a los veinte segundos volvía con otro número. Su
    // conclusión —razonable— fue que la X no funcionaba.
    //
    // Ahora se calla la CONDICIÓN. Vuelve a hablar solo cuando la situación
    // cambia de verdad: que quepan otra vez, o que se duerma.
    let callado = false;

    function pintarAviso(mem) {
        if (!mem || mem.caben) {
            aviso.hidden = true;
            callado = false;     // se acabó el problema: la próxima vez se avisa
            return;
        }
        // El texto se actualiza aunque esté callado, para que al reaparecer no
        // enseñe una cifra vieja.
        avisoTexto.textContent = (mem.motivo + ' ' + mem.consejo).trim();
        aviso.hidden = callado;
    }

    document.getElementById('aviso-memoria-cerrar')
        ?.addEventListener('click', function () {
            callado = true;
            aviso.hidden = true;
        });

    caja.addEventListener('input', contar);
    // Lo gastado cambia con cada respuesta, no con cada tecla.
    const hilo = document.getElementById('chat-messages');
    if (hilo) {
        new MutationObserver(pintarContexto)
            .observe(hilo, { childList: true, subtree: true });
    }
    mirarCerebro();
    setInterval(mirarCerebro, 20000);
    window.violetaCerebro = function () { return cerebro; };
})();


// ==========================================================================
// ADJUNTAR ARCHIVOS
// Con arrastrar y soltar, porque es como se adjunta de verdad cuando tienes el
// archivo delante. El botón es para cuando no lo tienes a mano.
// ==========================================================================
(function adjuntar() {
    const boton = document.getElementById('btn-adjuntar');
    const entrada = document.getElementById('adjuntar-input');
    const lista = document.getElementById('adjuntos');
    const caja = document.getElementById('user-input');
    const envoltorio = document.querySelector('.input-wrapper');
    if (!boton || !entrada || !lista) return;

    const puestos = [];
    const TOPE_BYTES = 5 * 1024 * 1024;

    function legible(n) {
        if (n < 1024) return n + ' B';
        if (n < 1048576) return (n / 1024).toFixed(0) + ' KB';
        return (n / 1048576).toFixed(1) + ' MB';
    }

    function pintar() {
        lista.innerHTML = '';
        lista.hidden = puestos.length === 0;
        puestos.forEach(function (f, i) {
            const el = document.createElement('span');
            el.className = 'adjunto';
            const nombre = document.createElement('b');
            nombre.textContent = f.name;          // textContent, no innerHTML:
            el.appendChild(nombre);               // un nombre de archivo es
            el.appendChild(document.createTextNode(' ' + legible(f.size)));
            const x = document.createElement('button');
            x.type = 'button';
            x.setAttribute('aria-label', 'Quitar ' + f.name);
            x.innerHTML = '<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M18 6L6 18M6 6l12 12"/></svg>';
            x.addEventListener('click', function () { puestos.splice(i, 1); pintar(); });
            el.appendChild(x);
            lista.appendChild(el);
        });
        window.violetaAdjuntos = puestos;
    }

    function anadir(archivos) {
        for (const f of archivos) {
            if (f.size > TOPE_BYTES) {
                alert(f.name + ' pesa ' + legible(f.size) + ' y el tope son 5 MB.');
                continue;
            }
            const repetido = puestos.some(p => p.name === f.name && p.size === f.size);
            if (!repetido) puestos.push(f);
        }
        pintar();
    }

    boton.addEventListener('click', function () { entrada.click(); });
    entrada.addEventListener('change', function () {
        anadir(entrada.files);
        entrada.value = '';
    });

    if (envoltorio) {
        ['dragenter', 'dragover'].forEach(function (ev) {
            envoltorio.addEventListener(ev, function (e) {
                e.preventDefault();
                envoltorio.classList.add('arrastrando');
            });
        });
        ['dragleave', 'drop'].forEach(function (ev) {
            envoltorio.addEventListener(ev, function (e) {
                e.preventDefault();
                envoltorio.classList.remove('arrastrando');
            });
        });
        envoltorio.addEventListener('drop', function (e) {
            if (e.dataTransfer && e.dataTransfer.files.length) anadir(e.dataTransfer.files);
            if (caja) caja.focus();
        });
    }
})();
