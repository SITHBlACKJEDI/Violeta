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
    if (!caja || !regla) return;

    let cerebro = null;
    const miles = n => n.toLocaleString('es-ES');

    // Un token viene a ser unos 4 caracteres en español. Es una ESTIMACIÓN, y
    // por eso el rótulo lleva "~": prometer una cuenta exacta sin tokenizador
    // sería mentir con precisión decimal.
    const aTokens = t => Math.ceil((t || '').length / 4);

    // ------------------------------------------------------------------
    // DE QUÉ MODELO HABLA EL CONTADOR
    //
    // Alfa, 7 de septiembre: «falta el indicador de longitud de contexto del
    // modo agente porque creo que solo lo hace para el modo chat».
    //
    // Tenía razón, y era peor que faltar: enseñaba el número EQUIVOCADO. Las
    // tres funciones de aquí leían `cerebro.chat` siempre, así que con el
    // terminal abierto la barra decía 16.384 —la ventana de omnicoder-9b, el
    // modelo de chat— mientras el agente trabajaba de verdad con 32.768 de
    // ornith-1.5-35b. La mitad, y en la dirección que hace pensar que queda
    // menos sitio del que hay.
    //
    // Los dos números existían desde el principio: /api/cerebro devuelve
    // `chat` y `agente`. Solo nadie preguntaba por el segundo.
    function cual() {
        const cli = document.getElementById('cli-panel');
        const enAgente = !!(cli && cli.classList.contains('open'));
        const c = cerebro && (enAgente ? cerebro.agente : cerebro.chat);
        return { c: c, papel: enAgente ? 'agente' : 'chat' };
    }

    function contar() {
        const t = caja.value;
        nCar.textContent = miles(t.length) + ' caracteres';
        nPal.textContent = miles(t.trim() ? t.trim().split(/\s+/).length : 0) + ' palabras';

        const limite = (cual().c && cual().c.contexto) || 0;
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
        const { c, papel } = cual();
        if (!c || !c.contexto) { ctxTexto.textContent = '—'; return; }

        // SI EL NÚMERO ES UNA SUPOSICIÓN, SE DICE. Esto lo encontró Violeta
        // leyendo su propio código el 7 de septiembre: «si el denominador es
        // una suposición, el contador te va mintiendo toda la sesión».
        // Comprobado: `contexto_seguro` se ponía en tres sitios de cerebro.py
        // y lo leía UNO, y no era este. Cuando no se puede medir la ventana,
        // cerebro.py cae en CONTEXTO_SUPUESTO = 8.192 y el contador lo
        // enseñaba igual que un número medido, con su barra y su porcentaje.
        // Ahora lleva «?» delante y la barra se apaga: una barra de progreso
        // sobre un denominador inventado es una mentira con decimales.
        const supuesto = c.contexto_seguro === false;
        const marca = supuesto ? '?' : '';

        ctxTexto.textContent = marca + miles(c.contexto) + ' ctx · ' + papel;

        // EL NÚMERO DEL MOTOR MANDA SOBRE MI ESTIMACIÓN.
        //
        // La estimación contaba el texto VISIBLE del chat a cuatro caracteres
        // por token, y eso deja fuera el prompt de sistema, la personalidad,
        // la memoria y las habilidades — que sí van en lo que se le manda al
        // modelo. O sea que se quedaba corta siempre, y hacia el lado que hace
        // daño: decía que quedaba sitio cuando ya no quedaba.
        //
        // `prompt` del motor es el prompt ENTERO, que es exactamente lo que
        // ocupa la ventana ahora mismo.
        const real = window.VioletaCuentas ? VioletaCuentas.leer(papel) : null;
        const hilo = document.getElementById('chat-messages');
        const gastado = real ? real.prompt : aTokens(hilo ? hilo.innerText : '');
        // Sin el `~` cuando el número es del motor: esa tilde es lo único que
        // distingue un dato de una suposición, y ponerla en los dos casos la
        // vacía de significado.
        const casi = real ? '' : '~';
        const pct = Math.min(100, Math.round(100 * gastado / c.contexto));
        ctxBarra.style.width = supuesto ? '0%' : pct + '%';
        ctxCaja.className = 'contexto'
            + (supuesto ? ' supuesto' : pct > 85 ? ' lleno' : pct > 60 ? ' medio' : '');

        const quien = papel === 'agente' ? 'Modelo del AGENTE' : 'Modelo del CHAT';
        ctxCaja.title = quien + ': ' + c.modelo + ' por ' + c.servidor
            + (c.tamano ? ' · ' + c.tamano : '') + '\n'
            + (supuesto
                ? 'No se pudo leer su ventana real. ' + miles(c.contexto)
                  + ' es un valor de reserva, no una medida, asi que no se '
                  + 'pinta el porcentaje.'
                : miles(c.contexto) + ' tokens de contexto\n'
                  + casi + miles(gastado) + ' gastados (' + pct + '%)'
                  + (real
                      ? '\nContados por el motor, prompt entero incluido'
                        + (real.tokS ? '. Ultima respuesta a '
                            + String(real.tokS).replace('.', ',') + ' tok/s' : '')
                      : '\nEstimado a 4 caracteres por token: solo cuenta lo '
                        + 'que se ve, no el prompt de sistema'));

        // Lo que el modelo AGUANTA frente a lo que este arranque sirve. Alfa
        // lanza llama-server a mano con -c, y saber que tiene 32K puestos de
        // los 262K posibles es justo lo que necesita para decidir si
        // relanzarlo con más antes de una sesión larga.
        if (!supuesto && c.contexto_maximo && c.contexto_maximo > c.contexto * 1.5) {
            ctxTexto.textContent = miles(c.contexto) + ' de '
                + miles(c.contexto_maximo) + ' · ' + papel;
            ctxCaja.title += '\nEl modelo aguanta ' + miles(c.contexto_maximo)
                + ': subelo en el selector si vas a trabajar largo.';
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
        // Del mismo modelo del que habla el contador: unos interruptores que
        // describen las capacidades del modelo de chat mientras trabajas en el
        // agente son tres botones sobre otra cosa.
        const c = cual().c;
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

    }

    // El aviso de memoria se fue a avisos.js: ahora es uno mas de la
    // franja, con su identidad y su X, como pidio Alfa.

    caja.addEventListener('input', contar);
    // Cuando llegan los tokens del motor, repintar YA. El observador de abajo
    // llegaria casi siempre —el cierre de la burbuja mueve el DOM justo
    // despues— pero depender de eso es depender del orden de dos cosas que no
    // tienen por que ir juntas.
    if (window.VioletaCuentas) VioletaCuentas.alLlegar(pintarContexto);
    // Lo gastado cambia con cada respuesta, no con cada tecla.
    const hilo = document.getElementById('chat-messages');
    if (hilo) {
        new MutationObserver(pintarContexto)
            .observe(hilo, { childList: true, subtree: true });
    }
    mirarCerebro();
    setInterval(mirarCerebro, 20000);
    window.violetaCerebro = function () { return cerebro; };
    // Para que el selector de contexto pueda repintar el contador AHORA. La
    // ronda de los 20 segundos llegaria igual, pero veinte segundos mirando el
    // numero viejo despues de cambiarlo se leen como «no ha funcionado».
    window.refrescarContador = mirarCerebro;
    // DE QUIEN habla el contador ahora mismo. Lo pregunta el selector de
    // contexto: si el contador dice «32.768 · agente» y al pulsarlo se abre un
    // panel del modelo de CHAT, son otra vez dos verdades a dos centimetros.
    window.violetaModeloVisible = function () {
        const q = cual();
        return { modelo: (q.c && q.c.modelo) || '', papel: q.papel };
    };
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

    const ES_IMAGEN = /\.(png|jpe?g|webp|gif|bmp)$/i;

    function avisarSiNoLoVe() {
        let aviso = document.getElementById('adjuntos-aviso');
        const hayImagen = puestos.some(function (f) {
            return ES_IMAGEN.test(f.name) || (f.type || '').startsWith('image/');
        });

        // De QUE modelo hablamos: con el terminal abierto, del agente. Es el
        // mismo criterio que sigue el contador de contexto, para que los dos
        // no digan cosas distintas a dos centimetros.
        let c = null;
        try {
            const cer = window.violetaCerebro ? window.violetaCerebro() : null;
            const cli = document.getElementById('cli-panel');
            const enAgente = !!(cli && cli.classList.contains('open'));
            c = cer && (enAgente ? cer.agente : cer.chat);
        } catch (e) { c = null; }

        const ve = !!(c && (c.capacidades || []).includes('vision'));
        const hayQueDecirlo = hayImagen && c && !ve;

        if (!hayQueDecirlo) { if (aviso) aviso.remove(); return; }
        if (!aviso) {
            aviso = document.createElement('div');
            aviso.id = 'adjuntos-aviso';
            aviso.className = 'adjuntos-aviso';
            lista.parentElement.insertBefore(aviso, lista.nextSibling);
        }
        const corto = String(c.modelo || '').split('/').pop();
        aviso.innerHTML = '<b>ojo:</b> ' + esc(corto) + ' no ve imagenes. '
            + 'Te dira que hay una y no podra mirarla. '
            + '<span class="adjuntos-aviso__pista">Con Ollama, ornith-1.5:35b '
            + 'y qwen3.5:9b si ven.</span>';
    }

    function esc(t) {
        const d = document.createElement('div');
        d.textContent = String(t == null ? '' : t);
        return d.innerHTML;
    }

    function pintar() {
        lista.innerHTML = '';
        lista.hidden = puestos.length === 0 && !(repuestos && repuestos.length);

        // Los repuestos primero, con su chip igual que los demas: para Alfa
        // son lo mismo, y si no se vieran creeria que se perdieron.
        (repuestos || []).forEach(function (a, i) {
            const el = document.createElement('span');
            el.className = 'adjunto adjunto--repuesto';
            const nombre = document.createElement('b');
            nombre.textContent = a.nombre;
            el.appendChild(nombre);
            el.appendChild(document.createTextNode(' ' + legible(a.tamano || 0)));
            const x = document.createElement('button');
            x.type = 'button';
            x.title = 'Quitar ' + a.nombre;
            x.setAttribute('aria-label', 'Quitar ' + a.nombre);
            x.innerHTML = '<svg width="11" height="11" viewBox="0 0 24 24" fill="none"'
                + ' stroke="currentColor" stroke-width="2.5"><path d="M18 6L6 18M6 6l12 12"/></svg>';
            x.addEventListener('click', function () { repuestos.splice(i, 1); pintar(); });
            el.appendChild(x);
            lista.appendChild(el);
        });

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

        // ANTES DE MANDARLO, SE DICE SI EL MODELO PODRA LEERLO.
        //
        // Alfa, 10 de septiembre: «debe haber un indicador cuando un modelo
        // puede leer documentos adjuntos y cuando el modelo elegido no puede,
        // para que el usuario no pierda tiempo».
        //
        // Y la respuesta no es la misma para todo: TEXTO lo lee cualquier
        // modelo, porque va dentro del mensaje. IMAGENES solo las ve el que
        // declare `vision`. Asi que el aviso solo aparece cuando hay una
        // imagen puesta y el modelo no la va a ver, que es el unico caso en
        // que Alfa perderia el viaje.
        avisarSiNoLoVe();

        // EL BOTON DICE LO QUE LLEVA. La lista se pintaba debajo de la barra y
        // el boton se quedaba igual, asi que con la lista fuera de la vista no
        // habia forma de saber si llevabas algo adjunto.
        if (boton) {
            boton.classList.toggle('con-algo', puestos.length > 0);
            boton.dataset.cuantos = String(puestos.length);
            boton.title = puestos.length
                ? puestos.length + (puestos.length === 1 ? ' archivo puesto' : ' archivos puestos')
                : 'Adjuntar un archivo';
        }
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

    // ------------------------------------------------------------------
    // LEER LOS ARCHIVOS, que es lo que faltaba desde siempre.
    //
    // Hasta el 10 de septiembre de 2026 `puestos` se llenaba aquí y no lo leía
    // NADIE en todo el proyecto: `window.violetaAdjuntos` se escribía y no se
    // consumía. El botón adjuntaba, arrastraba, pintaba la lista con los
    // tamaños y dejaba quitar archivos, y el modelo no veía ni uno.
    //
    // Qué se manda y por qué:
    //   texto   → tal cual. El recorte a lo que quepa lo hace el servidor,
    //             que es el único que sabe qué modelo hay puesto y cuánta
    //             ventana tiene. Recortar aquí sería adivinar.
    //   imagen  → base64. Ollama las quiere así, en su propio campo.
    //   lo demás→ ni se lee: va el nombre y el tamaño, y el servidor decide.
    //
    // Y se manda el archivo ENTERO aunque pese 5 MB: son cinco megas por
    // localhost, o sea nada, y a cambio el servidor puede decir «de 4.000
    // líneas caben 199» en vez de recibir 199 y creerse que eran todas.
    const BINARIAS = /\.(exe|dll|bin|so|dylib|obj|class|zip|rar|7z|tar|gz|xz|jar|mp3|wav|flac|ogg|mp4|avi|mov|mkv|webm|ico|ttf|otf|woff2?|psd|ai)$/i;
    const IMAGENES = /\.(png|jpe?g|webp|gif|bmp)$/i;

    function leerUno(f) {
        return new Promise(function (listo) {
            const base = { nombre: f.name, tipo: f.type || '', tamano: f.size };
            const esImagen = IMAGENES.test(f.name) || (f.type || '').startsWith('image/');
            if (BINARIAS.test(f.name) && !esImagen) { listo(base); return; }

            const fr = new FileReader();
            // Un error de lectura no puede tragarse el mensaje entero: se
            // manda el adjunto sin contenido y el servidor dirá que no se pudo
            // leer, que es mejor que perder lo que Alfa escribió.
            fr.onerror = function () { listo(base); };
            fr.onload = function () {
                if (esImagen) listo(Object.assign(base, { datos: String(fr.result || '') }));
                else listo(Object.assign(base, { texto: String(fr.result || '') }));
            };
            if (esImagen) fr.readAsDataURL(f);
            else fr.readAsText(f);
        });
    }

    // Los que vuelven del lapiz ya estan LEIDOS: son {nombre, tipo, tamano,
    // texto|datos}, no objetos File. Se guardan aparte porque no se pueden
    // meter en `puestos`, que es una lista de File de verdad.
    let repuestos = [];

    window.leerAdjuntos = async function () {
        const leidos = puestos.length ? await Promise.all(puestos.map(leerUno)) : [];
        const todos = repuestos.concat(leidos);
        return todos.length ? todos : null;
    };

    // Reponer lo que iba en un mensaje que Alfa esta editando. No se vuelve a
    // abrir el archivo: el contenido ya viajo una vez y lo tenemos.
    window.reponerAdjuntos = function (lista) {
        repuestos = (lista || []).filter(function (a) { return a && a.nombre; });
        pintar();
    };

    // Se vacían DESPUÉS de mandarlos, no antes: si la petición falla, los
    // archivos siguen puestos y no hay que volver a elegirlos.
    window.limpiarAdjuntos = function () {
        puestos.length = 0;
        repuestos = [];
        pintar();
    };

    boton.addEventListener('click', function () { entrada.click(); });
    entrada.addEventListener('change', function () {
        anadir(entrada.files);
        entrada.value = '';
    });

    // ------------------------------------------------------------------
    // ARRASTRAR DESDE EL EXPLORADOR DE WINDOWS
    //
    // Alfa, 10 de septiembre: «arrastro y muestra el recuadro en el
    // promptiador que ahi puedo soltar, pero al soltarlo no lo carga; solo lo
    // carga desde el boton».
    //
    // Los escuchas estaban SOLO en `.input-wrapper`, y ahi esta la trampa: en
    // un arrastre de verdad desde el Explorador, si `dragover` no se cancela
    // en el elemento que hay bajo el cursor, Chrome se queda con el archivo y
    // lo abre como pagina en vez de dejarlo soltar. Basta con pasar un
    // instante por encima de cualquier cosa que no fuera el promptiador
    // —la franja de avisos, el borde, una burbuja— para que el arrastre
    // llegara ya cancelado al soltar.
    //
    // Con los escuchas en el DOCUMENTO no hay zona muerta: se puede soltar en
    // cualquier punto de Violeta y el archivo entra. El recuadro sigue
    // iluminandose en el promptiador, que es donde tiene sentido mirar.
    //
    // No pude reproducirlo con eventos sinteticos —un DragEvent hecho a mano
    // se comporta distinto de un arrastre del sistema operativo— asi que esto
    // no es «el fallo encontrado»: es quitarle al fallo todos los sitios
    // donde podia esconderse.
    if (envoltorio) {
        let dentro = 0;

        document.addEventListener('dragenter', function (e) {
            if (!(e.dataTransfer && Array.from(e.dataTransfer.types || []).includes('Files'))) return;
            e.preventDefault();
            dentro++;
            envoltorio.classList.add('arrastrando');
        });

        document.addEventListener('dragover', function (e) {
            if (!(e.dataTransfer && Array.from(e.dataTransfer.types || []).includes('Files'))) return;
            // ESTA LINEA ES LA QUE PERMITE SOLTAR. Sin cancelar `dragover`,
            // el navegador no considera la zona un destino valido y el `drop`
            // no llega nunca.
            e.preventDefault();
            e.dataTransfer.dropEffect = 'copy';
        });

        // `dragleave` se dispara tambien al pasar de un hijo a otro, asi que
        // se lleva la cuenta: bajar el contador en vez de apagar a la primera
        // evita que el recuadro parpadee mientras se mueve el raton.
        document.addEventListener('dragleave', function (e) {
            if (!(e.dataTransfer && Array.from(e.dataTransfer.types || []).includes('Files'))) return;
            dentro = Math.max(0, dentro - 1);
            if (!dentro) envoltorio.classList.remove('arrastrando');
        });

        document.addEventListener('drop', function (e) {
            const hay = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length;
            if (!hay) return;
            e.preventDefault();
            dentro = 0;
            envoltorio.classList.remove('arrastrando');
            anadir(e.dataTransfer.files);
            if (caja) caja.focus();
        });
    }
})();
