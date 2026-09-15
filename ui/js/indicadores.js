/* ==========================================================================
   LA BARRA DE INDICADORES
   --------------------------------------------------------------------------
   Sale de la captura de Marc que Alfa me paso, filtrada en IDEAS.md 3.46. Lo
   que se copia y lo que no esta razonado alli; esto lo construye.

   LA REGLA QUE ORDENA TODA LA BARRA

   **Un indicador que no tiene dato no se pinta.** Ni con un guion, ni con un
   cero, ni con «—». Un hueco permanente en una barra de estado enseña a no
   mirarla, y ese es el fallo que la deja inutil el dia que si diga algo. Asi
   que la barra esta casi vacia en reposo y se llena cuando hay trabajo.

   LA FASE VIENE DE LOS EVENTOS DE VERDAD

   «Cargando / pensando / escribiendo» no se adivina del estado del avatar: se
   marca donde pasa. `app.js` avisa al mandar, al llegar el primer trozo y al
   terminar. Es la diferencia entre un reloj que mide y uno que estima, y aqui
   importa mas que en ningun otro sitio: el dolor concreto de Alfa es la
   primera respuesta de 45 segundos, y lo que necesita saber es si esta
   SUBIENDO 20 GB a la tarjeta o si ya esta pensando. Un reloj adivinado le
   contestaria esa pregunta a veces.

   Medido el 11 de septiembre con omnicoder-9b: 52,8 s hasta la primera letra,
   de los cuales 20,3 fueron evaluar el prompt. Eso es lo que la barra separa.
   ========================================================================== */
(function () {
    'use strict';

    const MINUTO = 60000;

    let caja = null;
    let fase = null;          // 'esperando' | 'escribiendo' | null
    let desde = 0;            // cuando empezo la fase
    let tictac = null;
    let msDeModelo = 0;       // lo gastado en esta sesion
    let ram = null;
    let carpeta = '';

    const G = (id) => document.getElementById(id);

    function montar() {
        if (caja) return caja;
        const regla = G('regla');
        if (!regla || !regla.parentNode) return null;
        caja = document.createElement('div');
        caja.className = 'indicadores';
        caja.id = 'indicadores';
        regla.parentNode.insertBefore(caja, regla.nextSibling);
        return caja;
    }

    // ─── Las piezas ──────────────────────────────────────────────────────
    function reloj(ms) {
        if (ms < 1000) return Math.round(ms) + ' ms';
        const s = ms / 1000;
        if (s < 60) return s.toFixed(s < 10 ? 1 : 0).replace('.', ',') + ' s';
        const m = Math.floor(s / 60);
        return m + ' min ' + Math.round(s - m * 60) + ' s';
    }

    // Cuantos tokens lleva PENSANDO esta vuelta. Llega por el stream desde
    // backends/ollama_backend.py. Hasta el 15 de septiembre de 2026 esto no
    // existia y la barra ponia «Pensando» sin moverse: Alfa espero nueve
    // minutos sin forma de distinguir eso de estar colgada.
    let razonando = 0;

    function trozos() {
        const t = [];

        // 1. LA FASE, con su reloj. Lo primero porque es lo que se mira
        //    mientras se espera.
        if (fase) {
            const ms = Date.now() - desde;
            if (fase === 'esperando') {
                // El nombre cambia con el tiempo a proposito: a los tres
                // segundos «leyendo lo que le diste» es informacion, y a los
                // treinta lo que hace falta saber es que sigue viva.
                // Si esta razonando, el numero manda sobre el nombre: un
                // contador que sube dice «viva y trabajando» mucho mejor que
                // cualquier palabra quieta.
                const cual = razonando ? 'Razonando'
                    : ms < 3000 ? 'Arrancando'
                    : ms < 15000 ? 'Leyendo lo que le diste'
                    : 'Pensando';
                const cola = razonando ? ' · ' + miles(razonando) + ' tok' : '';
                t.push({ k: 'fase', txt: cual + ' · ' + reloj(ms) + cola,
                         tono: 'trabajando',
                         tit: razonando
                             ? 'Tokens que lleva pensando antes de escribir '
                               + 'nada. Al pasar de 1.500 se le pide que '
                               + 'conteste ya.' : '' });
            } else {
                t.push({ k: 'fase', txt: 'Escribiendo · ' + reloj(ms), tono: 'trabajando' });
            }
        }

        // 2. LOS TOKENS DEL MOTOR. Los de verdad, no estimados. Ver
        //    core/cuentas.js. Sin ellos no se pinta nada aqui.
        const c = window.VioletaCuentas && VioletaCuentas.leer('chat');
        if (c && c.tokS) {
            t.push({ k: 'vel', txt: String(c.tokS).replace('.', ',') + ' tok/s',
                     tit: 'Velocidad de la ultima respuesta. Si baja mucho de '
                          + 'golpe, el modelo se desbordo a la CPU.' });
        }
        if (c && c.total) {
            t.push({ k: 'tok', txt: miles(c.prompt) + ' ent · ' + miles(c.salida) + ' sal',
                     tit: 'Tokens contados por el motor en la ultima vuelta. '
                          + 'La entrada incluye el prompt de sistema entero.' });
        }
        // La espera del primer token, cuando es de las que se notan.
        if (c && c.esperaMs >= 3000 && !fase) {
            t.push({ k: 'esp', txt: reloj(c.esperaMs) + ' de arranque',
                     tit: 'Lo que tardo en leerse el prompt antes de escribir '
                          + 'la primera letra.' });
        }

        // 3. LA MAQUINA. Su limite mas duro, y hoy hay que girar la cabeza
        //    al panel derecho para verlo.
        if (ram && ram.libre_gb != null) {
            const apurado = Number(ram.libre_gb) < 6;
            t.push({ k: 'ram', txt: String(ram.libre_gb).replace('.', ',') + ' GB libres',
                     tono: apurado ? 'apurado' : '',
                     tit: 'Memoria del sistema. De ' + ram.total_gb + ' GB.' });
        }

        // 4. DONDE TRABAJA. El equivalente honesto del «PR #407» de Marc:
        //    cada instruccion del terminal empieza en una carpeta, y hoy eso
        //    no se ve en ninguna parte.
        if (carpeta) {
            const corto = carpeta.replace(/\\/g, '/').split('/').filter(Boolean).slice(-2).join('/');
            t.push({ k: 'cwd', txt: corto, tit: 'Donde trabaja el agente: ' + carpeta });
        }

        // 5. MINUTOS DE MODELO. La version local del coste: no hay dinero que
        //    contar porque todo corre aqui, pero el tiempo si se gasta.
        //    Solo a partir del minuto: antes no es una cifra, es ruido.
        if (msDeModelo >= MINUTO) {
            t.push({ k: 'min', txt: Math.round(msDeModelo / MINUTO) + ' min de modelo',
                     tit: 'Lo que lleva trabajando en esta sesion.' });
        }

        return t;
    }

    function miles(n) {
        // La misma regla que el resto: cuatro cifras sin separador (3619) y
        // cinco con (16.384). Ver core/cuentas.py.
        return Number(n || 0).toLocaleString('es-ES');
    }

    function pintar() {
        const c = montar();
        if (!c) return;
        const t = trozos();
        // Vacia del todo: se quita de en medio en vez de dejar una franja
        // gris sin nada. Es la misma regla de siempre llevada al contenedor.
        c.hidden = t.length === 0;
        c.innerHTML = t.map(function (x) {
            return '<span class="ind ind--' + x.k + (x.tono ? ' ind--' + x.tono : '') + '"'
                 + (x.tit ? ' title="' + String(x.tit).replace(/"/g, '&quot;') + '"' : '')
                 + '>' + String(x.txt).replace(/[&<>]/g, function (ch) {
                       return { '&': '&amp;', '<': '&lt;', '>': '&gt;' }[ch];
                   }) + '</span>';
        }).join('<span class="ind-sep">·</span>');
    }

    // ─── Lo que le cuenta app.js ─────────────────────────────────────────
    function empezar() {
        razonando = 0;
        fase = 'esperando';
        desde = Date.now();
        if (!tictac) tictac = setInterval(pintar, 250);
        pintar();
    }

    function pensando(tokens) {
        razonando = tokens || 0;
        pintar();
    }

    function primerToken() {
        // Ya escribe: el contador de razonamiento deja de mandar.
        razonando = 0;
        if (fase !== 'esperando') return;
        fase = 'escribiendo';
        desde = Date.now();
        pintar();
    }

    function terminar() {
        if (fase) msDeModelo += Date.now() - desde;
        fase = null;
        if (tictac) { clearInterval(tictac); tictac = null; }
        pintar();
    }

    // ─── Lo que se mira solo ─────────────────────────────────────────────
    async function mirarMaquina() {
        try { ram = await (await fetch('/api/reposo')).json(); }
        catch (e) { ram = null; }
        pintar();
    }

    function verCarpeta() {
        // `agentCwd` lo lleva app.js y cambia con /cd en el terminal.
        if (typeof window.agentCwd === 'string' && window.agentCwd) {
            carpeta = window.agentCwd;
        }
        pintar();
    }

    document.addEventListener('DOMContentLoaded', function () {
        montar();
        if (window.VioletaCuentas) VioletaCuentas.alLlegar(pintar);
        mirarMaquina();
        // Medio minuto, igual que el indicador del panel derecho: si Alfa
        // carga un modelo por fuera, el numero cambia sin que pase nada aqui.
        setInterval(mirarMaquina, 30000);
        verCarpeta();
        setInterval(verCarpeta, 5000);
        pintar();
    });

    window.Indicadores = { empezar, primerToken, pensando, terminar, pintar,
                           minutos: function () { return msDeModelo / MINUTO; } };
})();
