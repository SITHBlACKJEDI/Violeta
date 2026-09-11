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
