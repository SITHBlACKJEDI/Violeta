/* ==========================================================================
   EL ARROBA · señalar archivos y carpetas al agente
   --------------------------------------------------------------------------
   Alfa, 15 de septiembre de 2026: «el arroba para que el agente pueda leer lo
   que yo le indique». No existia en ninguna parte de la interfaz.

   Y NO ES LO MISMO QUE ADJUNTAR, aunque se parezcan:

       adjuntar  sube el CONTENIDO del archivo dentro del mensaje
       @         señala una RUTA y deja que el agente decida que hacer

   La diferencia se nota con un log de 200 MB: adjuntarlo no cabe y hay que
   recortarlo antes de que el modelo lo vea; señalarlo con `@` deja que el
   agente lea las ultimas cien lineas, busque dentro, o lo edite en su sitio.

   TRES COSAS QUE HACEN QUE NO ESTORBE

   1. Se pide con retraso y se cancela lo anterior. Sin eso, escribir
      «@servidor» son ocho peticiones y llegan desordenadas: la de «@serv»
      puede contestar despues que la de «@servidor» y pisar la lista buena.

   2. Se cierra con Escape, y Escape NO llega al terminal. Si llegara, cerrar
      el desplegable pararia al agente o cerraria el panel, que es justo lo que
      Alfa no queria hacer.

   3. La ruta se pega ENTRE COMILLAS si lleva espacios. Sin ellas, «Mis
      Documentos» llega al agente partido en dos argumentos.
   ========================================================================== */
(function () {
    'use strict';

    const caja = document.getElementById('cli-input');
    const fila = document.querySelector('.cli-input-row');
    if (!caja || !fila) return;

    const ESPERA = 140;   // ms antes de preguntar: una pausa al teclear
    let temporizador = null;
    let peticion = null;  // para cancelar la anterior
    let sugerencias = [];
    let elegido = 0;

    const lista = document.createElement('div');
    lista.className = 'arroba-lista';
    lista.id = 'arroba-lista';
    lista.hidden = true;
    fila.style.position = fila.style.position || 'relative';
    fila.appendChild(lista);

    function cerrar() {
        lista.hidden = true;
        sugerencias = [];
        elegido = 0;
        if (peticion) { peticion.abort(); peticion = null; }
    }

    /** Lo que hay escrito tras el ultimo `@`, si el cursor sigue dentro. */
    function trozoArroba() {
        const v = caja.value;
        const cur = caja.selectionStart;
        const at = v.lastIndexOf('@', cur - 1);
        if (at < 0) return null;
        // Tiene que estar al principio o tras un espacio: un correo
        // (alfa@casa.com) no abre el desplegable.
        if (at > 0 && !/\s/.test(v[at - 1])) return null;
        const trozo = v.slice(at + 1, cur);
        // Un espacio cierra la ruta. Las que llevan espacios se eligen de la
        // lista, no se teclean enteras.
        if (/\s/.test(trozo)) return null;
        return { desde: at, texto: trozo };
    }

    function pintar() {
        if (!sugerencias.length) { lista.hidden = true; return; }
        lista.hidden = false;
        lista.innerHTML = sugerencias.map(function (s, i) {
            const corta = s.ruta.length > 58 ? '…' + s.ruta.slice(-57) : s.ruta;
            return '<div class="arroba-op' + (i === elegido ? ' es' : '') + '" data-i="' + i + '">'
                + '<span class="arroba-ico">' + (s.dir ? '📁' : '📄') + '</span>'
                + '<span class="arroba-n">' + s.nombre.replace(/[<>&]/g, '') + '</span>'
                + '<span class="arroba-r">' + corta.replace(/[<>&]/g, '') + '</span>'
                + '</div>';
        }).join('');
        lista.querySelectorAll('.arroba-op').forEach(function (d) {
            d.addEventListener('mousedown', function (e) {
                e.preventDefault();   // no robarle el foco a la caja
                poner(Number(d.dataset.i));
            });
        });
        const act = lista.querySelector('.arroba-op.es');
        if (act && act.scrollIntoView) act.scrollIntoView({ block: 'nearest' });
    }

    function poner(i) {
        const s = sugerencias[i];
        const t = trozoArroba();
        if (!s || !t) { cerrar(); return; }
        // Comillas si lleva espacios: sin ellas, «Mis Documentos» llega al
        // agente partido en dos argumentos.
        let ruta = s.ruta;
        if (/\s/.test(ruta)) ruta = '"' + ruta + '"';
        // Una carpeta no termina la eleccion: casi siempre Alfa va a seguir
        // bajando, asi que se deja la barra y el desplegable abierto.
        const cola = s.dir ? (ruta.endsWith('"') ? ruta : ruta + '/') : ruta + ' ';
        const v = caja.value;
        caja.value = v.slice(0, t.desde) + '@' + cola + v.slice(caja.selectionStart);
        const nuevo = t.desde + 1 + cola.length;
        caja.setSelectionRange(nuevo, nuevo);
        cerrar();
        if (s.dir) consultar();
        caja.focus();
    }

    async function consultar() {
        const t = trozoArroba();
        if (!t) { cerrar(); return; }
        if (peticion) peticion.abort();
        peticion = new AbortController();
        try {
            const r = await fetch('/api/rutas?q=' + encodeURIComponent(t.texto),
                                  { signal: peticion.signal });
            const d = await r.json();
            sugerencias = d.sugerencias || [];
            elegido = 0;
            pintar();
        } catch (e) {
            // `abort` es lo normal aqui: escribir rapido cancela la anterior.
            if (e.name !== 'AbortError') cerrar();
        }
    }

    caja.addEventListener('input', function () {
        clearTimeout(temporizador);
        if (!trozoArroba()) { cerrar(); return; }
        temporizador = setTimeout(consultar, ESPERA);
    });

    // En `keydown` y con captura: tiene que ver las teclas ANTES que el
    // manejador del terminal, o Enter manda la instruccion a medias y Escape
    // cierra el panel entero en vez del desplegable.
    caja.addEventListener('keydown', function (e) {
        if (lista.hidden || !sugerencias.length) return;
        if (e.key === 'ArrowDown') {
            elegido = (elegido + 1) % sugerencias.length;
            e.preventDefault(); e.stopPropagation(); pintar();
        } else if (e.key === 'ArrowUp') {
            elegido = (elegido - 1 + sugerencias.length) % sugerencias.length;
            e.preventDefault(); e.stopPropagation(); pintar();
        } else if (e.key === 'Enter' || e.key === 'Tab') {
            e.preventDefault(); e.stopPropagation(); poner(elegido);
        } else if (e.key === 'Escape') {
            e.preventDefault(); e.stopPropagation(); cerrar();
        }
    }, true);

    caja.addEventListener('blur', function () { setTimeout(cerrar, 120); });

    window.VioletaArroba = { cerrar, abierto: () => !lista.hidden };
})();
