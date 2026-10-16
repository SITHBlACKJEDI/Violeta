// Lo que pasa en Violeta, pintado MIENTRAS pasa.
//
// ALFA, 16 de octubre de 2026, con las capturas delante: «sale el mensaje que
// escribo en telegram en el chat de la aplicacion pero solo cuando recargo el
// navegador, no sale instantaneamente, no veo trabajar a Violeta».
//
// Era literal. Violeta tenia streaming de sobra, pero TODO POR PETICION: esta
// pagina abre un stream para el turno que lanza ella misma. Un mensaje que
// entra por Telegram escribia en la sesion sin contarselo a nadie.
//
// Esto se engancha UNA VEZ al arrancar y se queda escuchando. Lo que llega por
// el movil aparece aqui solo, con el avatar trabajando, como si lo hubieras
// escrito en esta ventana. Que es lo que es: la misma Violeta.
(function () {
    'use strict';

    // SOLO LO QUE VIENE DE FUERA. Lo que se escribe en esta ventana ya lo
    // pinta `app.js` por su camino; pintarlo dos veces seria peor que no
    // pintarlo, porque la conversacion quedaria con todo duplicado.
    const DE_FUERA = { telegram: true };

    function mismaConversacion(e) {
        // Sin sesion en el aviso no se puede saber: se pinta, que es lo que
        // Alfa pidio. Con sesion, SOLO si es la que tiene abierta: escribir
        // en la conversacion equivocada es peor que no escribir.
        if (!e.sesion) return true;
        return typeof currentSession !== 'undefined'
            && currentSession && currentSession.id === e.sesion;
    }

    function avatar(estado, msVolver) {
        try {
            if (typeof avatarSet === 'function') avatarSet(estado, msVolver);
        } catch (_) { /* el avatar es adorno: nunca tumba el pintado */ }
    }

    function pintar(e) {
        if (!DE_FUERA[e.de]) return;
        if (typeof addMessage !== 'function') return;

        switch (e.tipo) {
            case 'mensaje':
                if (!mismaConversacion(e)) return;
                addMessage('user', e.texto || '');
                break;
            case 'pensando':
                // EL ESTADO QUE ALFA DECIA NO VER. No esta escrito en ningun
                // sitio --empieza y termina-- asi que o llega por aqui o no
                // existe para esta ventana.
                avatar('pensando');
                break;
            case 'respuesta':
                if (!mismaConversacion(e)) { avatar('reposo'); return; }
                addMessage('assistant', e.texto || '');
                avatar('hablando', 2500);
                break;
            case 'fallo':
                // Un fallo que solo llega al movil deja esta ventana colgada
                // en «pensando» para siempre.
                if (mismaConversacion(e)) addMessage('assistant', e.texto || '');
                avatar('reposo');
                break;
        }
    }

    let fuente = null;
    let esperaReconexion = 1000;

    function conectar() {
        try {
            fuente = new EventSource('/api/sucesos');
        } catch (_) {
            return;                       // sin EventSource, la pagina va igual
        }

        fuente.onopen = function () { esperaReconexion = 1000; };

        fuente.onmessage = function (ev) {
            let e;
            try {
                e = JSON.parse(ev.data);
            } catch (_) {
                return;                   // un aviso roto no tumba el hilo
            }
            try {
                pintar(e);
            } catch (_) { /* ni un fallo al pintar */ }
        };

        fuente.onerror = function () {
            // EventSource reintenta solo, pero si el servidor se reinicia deja
            // la conexion en un estado del que no sale. Se cierra y se vuelve
            // con espera creciente: reintentar cada 100 ms contra un servidor
            // apagado es una tormenta de peticiones para nada.
            try { fuente.close(); } catch (_) { }
            setTimeout(conectar, esperaReconexion);
            esperaReconexion = Math.min(esperaReconexion * 2, 30000);
        };
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', conectar);
    } else {
        conectar();
    }
})();
