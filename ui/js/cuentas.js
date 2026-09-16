/* ==========================================================================
   LOS TOKENS DE VERDAD · lo que dice el motor, no lo que yo calculo
   --------------------------------------------------------------------------
   Hasta hoy el contador de contexto hacía dos suposiciones, y las dos fallaban
   en la misma dirección:

     1. **Cuatro caracteres por token.** Por eso el rótulo llevaba `~`.
     2. **Contaba el texto VISIBLE del chat** — `chat-messages.innerText`.

   La segunda es la grave y no la habíamos mirado: lo que se le manda al modelo
   incluye el prompt de sistema, la personalidad, la memoria y las habilidades,
   y nada de eso aparece en la conversación. O sea que el contador venía
   quedándose corto siempre, y de forma sistemática, justo en la dirección que
   hace daño: decía que quedaba sitio cuando ya no quedaba.

   Ahora el motor da el número exacto —`prompt_eval_count` en Ollama, `usage`
   en llama.cpp— y ese número es el prompt ENTERO. Ver core/cuentas.py.

   LO QUE SE GUARDA Y LO QUE NO

   Solo las últimas, y por papel (chat / agente). No es un histórico: la
   pregunta que contesta el contador es «¿cuánto llevo gastado AHORA?», y para
   eso el dato de hace seis mensajes no sirve de nada.

   Y si no hay cuentas, no hay cuentas: se cae a la estimación con su `~`
   delante. Un cero no es un «no lo sé».
   ========================================================================== */
(function () {
    'use strict';

    const ultimas = { chat: null, agente: null };

    function poner(c, papel) {
        if (!c || !c.hay) return null;
        const cual = papel === 'agente' ? 'agente' : 'chat';
        ultimas[cual] = {
            prompt: c.prompt | 0,
            salida: c.salida | 0,
            total: c.total | 0,
            tokS: +c.tok_s || 0,
            esperaMs: c.espera_ms | 0,
            motor: c.motor || '',
            cuando: Date.now(),
        };
        avisar(cual);
        return ultimas[cual];
    }

    function leer(papel) {
        return ultimas[papel === 'agente' ? 'agente' : 'chat'];
    }

    // Quien quiera repintarse cuando lleguen. Sin esto habría que preguntar en
    // un temporizador, que es pintar noventa y nueve veces de más por una que
    // cambia algo.
    const oyentes = [];
    function alLlegar(fn) { if (typeof fn === 'function') oyentes.push(fn); }
    function avisar(papel) {
        oyentes.forEach(function (fn) {
            try { fn(ultimas[papel], papel); } catch (e) {}
        });
    }

    window.VioletaCuentas = { poner: poner, leer: leer, alLlegar: alLlegar };
})();

/* ── EL MARCADOR DE VELOCIDAD ─────────────────────────────────────────────
   Vive aqui y no en avatar.js porque el dato es de aqui: `cuentas.js` es quien
   sabe los tok/s de verdad —los que cuenta el motor— y ya avisa a quien se
   suscriba. Ponerlo en el avatar obligaria a que el avatar supiera de cuentas.

   Alfa, 16 de septiembre: lo quiso FUERA del dibujo. Estaba dentro y competia
   con la rejilla en movimiento; hubo que ponerle un fondo oscuro detras para
   que no parpadease, que ya era la señal de que estaba mal colocado. */
(function marcador() {
    'use strict';
    const caja = document.getElementById('marcador-velocidad');
    const num = document.getElementById('marcador-n');
    if (!caja || !num) return;

    // Los umbrales salen de lo medido en la 4060 Ti: por encima de 30 tok/s va
    // suelta, por debajo de 12 la espera se nota.
    const RAPIDO = 30;
    const LENTO = 12;

    function pintar() {
        const c = window.VioletaCuentas && VioletaCuentas.leer('chat');
        if (!c || !c.tokS) {
            // Sin dato NO se enseña un cero. Un marcador a cero dice «parada»,
            // y lo que pasa es que todavia no se sabe: son cosas distintas y
            // enseñar la equivocada es peor que no enseñar nada.
            caja.hidden = true;
            return;
        }
        caja.hidden = false;
        num.textContent = String(c.tokS).replace('.', ',');
        caja.classList.toggle('rapido', c.tokS >= RAPIDO);
        caja.classList.toggle('lento', c.tokS < LENTO);
        caja.title = 'Velocidad de la ultima respuesta, contada por el motor';
    }

    if (window.VioletaCuentas && VioletaCuentas.alLlegar) {
        VioletaCuentas.alLlegar(pintar);
    }
    pintar();
})();
