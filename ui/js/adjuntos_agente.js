/* ==========================================================================
   SOLTAR ARCHIVOS EN LA VENTANA DEL MODO AGENTE
   --------------------------------------------------------------------------
   Alfa, 15 de septiembre de 2026: «deberiamos poder arrastrar un archivo desde
   mi explorador o de mi escritorio a la ventana del modo agente tal como
   sucede con el chat de Violeta».

   POR QUE NO FUNCIONABA, medido ese dia. El `drop` de `barra.js` SI es de
   documento —o sea que el arrastre llegaba—, pero su funcion `anadir()` mete
   los archivos en `#user-input` / `.input-wrapper`, que es la caja del CHAT.
   El terminal del agente tiene la suya y no recibia nada. No era que faltara
   escuchar: era que lo escuchado iba al sitio equivocado.

   POR QUE UNA LISTA APARTE Y NO LA DEL CHAT. Son dos conversaciones distintas
   que pueden estar a medias a la vez: Alfa puede tener un PDF preparado en el
   chat y soltar un log en el terminal sin que lo uno se lleve lo otro. Si
   compartieran lista, mandar en un sitio vaciaria el otro.

   LO QUE ESTO NO ES. Soltar un archivo SUBE SU CONTENIDO, porque el navegador
   no da la ruta de verdad —la esconde a proposito—. Para señalar una ruta que
   el agente pueda leer, trocear o editar esta el arroba `@`, que es otra cosa
   y va aparte.
   ========================================================================== */
(function () {
    'use strict';

    const panel = document.getElementById('cli-panel');
    const fila = document.querySelector('.cli-input-row');
    if (!panel || !fila) return;

    const TOPE_BYTES = 5 * 1024 * 1024;
    const puestos = [];

    function legible(n) {
        if (n < 1024) return n + ' B';
        if (n < 1048576) return (n / 1024).toFixed(0) + ' KB';
        return (n / 1048576).toFixed(1) + ' MB';
    }

    // La tira de lo puesto, encima de la linea de escribir.
    const tira = document.createElement('div');
    tira.className = 'cli-adjuntos';
    tira.id = 'cli-adjuntos';
    tira.hidden = true;
    fila.parentNode.insertBefore(tira, fila);

    function pintar() {
        tira.hidden = !puestos.length;
        tira.innerHTML = puestos.map(function (f, i) {
            return '<span class="cli-adj">'
                + '<span class="cli-adj-n">' + f.name.replace(/[<>&]/g, '') + '</span>'
                + '<span class="cli-adj-t">' + legible(f.size) + '</span>'
                + '<button type="button" class="cli-adj-x" data-i="' + i
                + '" title="Quitar">×</button></span>';
        }).join('');
        tira.querySelectorAll('.cli-adj-x').forEach(function (b) {
            b.addEventListener('click', function () {
                puestos.splice(Number(b.dataset.i), 1);
                pintar();
            });
        });
    }

    function anadir(archivos) {
        for (const f of archivos) {
            if (f.size > TOPE_BYTES) {
                if (window.cliPrint) {
                    cliPrint('⚠ ' + f.name + ' pesa ' + legible(f.size)
                        + ' y el tope son 5 MB.', 'cli-warn');
                }
                continue;
            }
            const repetido = puestos.some(function (p) {
                return p.name === f.name && p.size === f.size;
            });
            if (!repetido) puestos.push(f);
        }
        pintar();
    }

    // ── El arrastre, sobre el panel del agente ───────────────────────────
    //
    // Se cuenta con un contador y no con un booleano: `dragleave` salta
    // tambien al pasar por encima de un hijo, y con un booleano el marco
    // parpadeaba al mover el raton por dentro. Es el mismo apaño que barra.js.
    let dentro = 0;

    panel.addEventListener('dragenter', function (e) {
        if (!e.dataTransfer || !Array.from(e.dataTransfer.types || []).includes('Files')) return;
        e.preventDefault();
        dentro++;
        panel.classList.add('cli-arrastrando');
    });

    panel.addEventListener('dragover', function (e) {
        if (!e.dataTransfer || !Array.from(e.dataTransfer.types || []).includes('Files')) return;
        // ESTA LINEA ES LA QUE PERMITE SOLTAR. Sin cancelar `dragover`, el
        // navegador no considera la zona un destino valido y el `drop` no
        // llega nunca.
        e.preventDefault();
        e.stopPropagation();
        e.dataTransfer.dropEffect = 'copy';
    });

    panel.addEventListener('dragleave', function () {
        dentro = Math.max(0, dentro - 1);
        if (!dentro) panel.classList.remove('cli-arrastrando');
    });

    panel.addEventListener('drop', function (e) {
        const hay = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length;
        if (!hay) return;
        // `stopPropagation` para que el `drop` de documento de barra.js no lo
        // recoja tambien y el archivo acabe ADEMAS en la caja del chat.
        e.preventDefault();
        e.stopPropagation();
        dentro = 0;
        panel.classList.remove('cli-arrastrando');
        anadir(e.dataTransfer.files);
        const caja = document.getElementById('cli-input');
        if (caja) caja.focus();
    });

    // ── Lo que lee app.js al mandar la instruccion ───────────────────────

    function leerUno(f) {
        return new Promise(function (resolve) {
            const lector = new FileReader();
            lector.onload = function () {
                resolve({ nombre: f.name, tipo: f.type, tamano: f.size,
                          texto: String(lector.result || '') });
            };
            lector.onerror = function () {
                resolve({ nombre: f.name, tipo: f.type, tamano: f.size, texto: '' });
            };
            lector.readAsText(f);
        });
    }

    window.leerAdjuntosAgente = async function () {
        if (!puestos.length) return null;
        return await Promise.all(puestos.map(leerUno));
    };

    // Se vacia DESPUES de mandar, no antes: si la peticion falla, los archivos
    // siguen puestos y Alfa no tiene que volver a arrastrarlos.
    window.limpiarAdjuntosAgente = function () {
        puestos.length = 0;
        pintar();
    };

    window.hayAdjuntosAgente = function () { return puestos.length; };
})();
