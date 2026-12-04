/* Quien esta usando ESTA ventana de Violeta.
 *
 * EL 3 DE DICIEMBRE DE 2026 Violeta paso a tener dos personas a la vez: Alfa
 * desde su escritorio y su hija desde el ASUS, contra el mismo servidor por
 * la red de la casa. Y los chats de los dos salian mezclados en la misma
 * lista. Alfa creyo que no, porque no veia los de ella --pero su pagina
 * llevaba horas abierta y la lista solo se pide al abrirla--. Un F5 y se los
 * habria encontrado todos.
 *
 * ESTO NO ES UNA SESION NI UNA CREDENCIAL. No hay contrasena: quien escriba
 * este valor es quien diga que es. Es una etiqueta para que dos personas que
 * comparten una Violeta no se pisen el contexto de trabajo. Si algun dia hace
 * falta una frontera de verdad, hacen falta cuentas, y esto no sirve.
 *
 * VIVE EN EL NAVEGADOR, no en el servidor, y es justo lo que se quiere: el
 * ASUS de ella y el escritorio de el son dos puestos distintos de la misma
 * Violeta, y cada uno recuerda quien se sienta delante.
 */
(function () {
    'use strict';

    var LLAVE = 'violeta_quien';
    var CABECERA = 'X-Violeta-Quien';

    function quienSoy() {
        try {
            return (localStorage.getItem(LLAVE) || '').trim();
        } catch (e) {
            // Ventana privada, o almacenamiento bloqueado. No es motivo para
            // dejar a nadie sin Violeta: sin nombre, el servidor devuelve
            // todo, que es como funcionaba antes de existir esto.
            return '';
        }
    }

    function meLlamo(nombre) {
        try {
            localStorage.setItem(LLAVE, (nombre || '').trim());
        } catch (e) { /* ver arriba */ }
    }

    /* El envoltorio va sobre `fetch` y no sobre cada llamada: en app.js hay
     * decenas repartidas por tres mil lineas, y la que se olvide es la que
     * devuelve los chats del otro sin que nadie entienda por que. Un sitio. */
    var original = window.fetch;
    window.fetch = function (recurso, opciones) {
        var yo = quienSoy();
        if (!yo) return original.apply(this, arguments);

        opciones = opciones || {};
        var cabeceras = new Headers(opciones.headers || {});
        cabeceras.set(CABECERA, yo);
        var copia = {};
        for (var k in opciones) { if (Object.prototype.hasOwnProperty.call(opciones, k)) copia[k] = opciones[k]; }
        copia.headers = cabeceras;
        return original.call(this, recurso, copia);
    };

    window.VioletaQuien = { soy: quienSoy, meLlamo: meLlamo, LLAVE: LLAVE, CABECERA: CABECERA };
})();
