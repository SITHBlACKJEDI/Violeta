// ==========================================================================
// EL DISCO DE ALFA, DENTRO DE VIOLETA
//
// Alfa, 7 de septiembre de 2026: «no sé si incluir ahí un explorador de
// archivos que conecte directamente con mi explorador de archivos de windows
// de mi disco duro todo real que me haga ver mis archivos para poder hacer
// cualquier cosa también desde ahí y que VIOLETA sea consciente de ello y
// pueda leer».
//
// Vive DENTRO del panel de la Biblioteca, como una pestaña más, y no como una
// vista aparte. El motivo no es ahorrar sitio: es que la biblioteca y el disco
// son la misma pregunta hecha dos veces —«¿dónde tenía yo esto?»— y separarlas
// obliga a acordarse de en cuál de las dos se guardó la respuesta. Aquí se
// mira lo guardado y lo real con el mismo gesto, y la vista previa de la
// derecha es la misma para los dos.
//
// TRES COSAS QUE ESTE EXPLORADOR HACE Y EL DE WINDOWS NO
//
// 1. Enseña SOLO lo que Violeta puede tocar. Las raíces salen de
//    /api/fs/sandbox, o sea de ALLOWED_ROOTS, no de una lista escrita aquí.
//    El día que Alfa amplíe el sandbox, este explorador crece solo. Y lo que
//    no está, no está: no hay carpetas que se vean y luego fallen.
//
// 2. Convierte un archivo en algo que Violeta SABE. El botón «Guardar en la
//    biblioteca» crea un recurso de tipo `ruta`, que es lo que hace que
//    `biblio_buscar` lo encuentre después. Ver un archivo no se lo enseña a
//    Violeta; guardarlo, sí. Esa es la parte de «que sea consciente de ello».
//
// 3. Abre el Explorador de Windows de verdad, y NUNCA abre el archivo. Lanzar
//    un .pdf o un .xlsx sería ejecutar el programa que Windows tenga asociado
//    a esa extensión. El endpoint siempre lanza explorer.exe y a un archivo le
//    hace `/select,` para dejarlo señalado en su carpeta.
// ==========================================================================

(function () {
    'use strict';

    // Un valor que ningún tipo de la biblioteca puede tener: los tipos del
    // backend son link, nota, codigo, ruta, api y guia.
    const TAB = '__disco';

    let raices = null;          // las de ALLOWED_ROOTS, cacheadas
    let aqui = '';              // carpeta en la que estamos; '' = las raíces
    let seleccionado = null;    // { path, name, type }

    const esc = (t) => (typeof escapeHtml === 'function'
        ? escapeHtml(t)
        : String(t ?? '').replace(/[&<>"']/g, (c) => ({
            '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
        })[c]));

    const CODIGO = /\.(py|js|mjs|ts|tsx|jsx|json|html|css|md|txt|ini|cfg|toml|yml|yaml|sh|bat|ps1|sql|c|h|cpp|java|go|rs|rb|php|xml|csv|log)$/i;

    // Tamaños en algo que se lee de un vistazo. «1048576» no dice nada;
    // «1,0 MB» sí.
    function tamano(n) {
        if (n === null || n === undefined) return '';
        if (n < 1024) return n + ' B';
        if (n < 1024 * 1024) return (n / 1024).toFixed(0) + ' KB';
        return (n / 1024 / 1024).toFixed(1).replace('.', ',') + ' MB';
    }

    function icono(e) {
        if (e.type === 'dir') return '📁';
        const n = (e.name || '').toLowerCase();
        if (/\.(png|jpe?g|gif|webp|bmp|ico|svg)$/.test(n)) return '🖼️';
        if (/\.(mp4|avi|mov|mkv|webm)$/.test(n)) return '🎬';
        if (/\.(mp3|wav|flac|ogg)$/.test(n)) return '🎵';
        if (/\.(zip|rar|7z|tar|gz)$/.test(n)) return '🗜️';
        if (/\.pdf$/.test(n)) return '📕';
        if (/\.(exe|dll|bin|msi)$/.test(n)) return '⚙️';
        if (CODIGO.test(n)) return '📄';
        return '📃';
    }

    async function traerRaices() {
        if (raices) return raices;
        try {
            const r = await (await fetch('/api/fs/sandbox')).json();
            raices = r.allowed_roots || [];
        } catch (e) { raices = []; }
        return raices;
    }

    // La carpeta padre, sin pasarse de la raíz. Windows mezcla las dos barras
    // y una ruta puede venir con cualquiera de las dos.
    function padre(ruta) {
        const limpia = String(ruta || '').replace(/[\\/]+$/, '');
        const corte = Math.max(limpia.lastIndexOf('\\'), limpia.lastIndexOf('/'));
        if (corte <= 2) return '';          // "C:\algo" -> a las raíces
        return limpia.slice(0, corte);
    }

    // Un trozo de la ruta solo es pulsable si de verdad se puede ir ahi. En
    // "C:\\AI\\gauntlet" el trozo "C:" NO lo es: esta fuera del sandbox, y un
    // boton que siempre contesta "fuera del sandbox" es un boton roto. Se
    // pinta apagado y no responde.
    function navegable(acum) {
        const a = String(acum).toLowerCase();
        return (raices || []).some(function (x) {
            return a.startsWith(String(x).toLowerCase());
        });
    }

    function migas(ruta) {
        if (!ruta) return '<span class="dsk-miga activa">Mis carpetas</span>';
        const trozos = String(ruta).replace(/[\\/]+$/, '').split(/[\\/]/);
        let acum = '';
        const partes = ['<button class="dsk-miga" data-ir="">Mis carpetas</button>'];
        trozos.forEach(function (t, i) {
            acum = acum ? acum + '\\' + t : t;
            const ultimo = i === trozos.length - 1;
            if (ultimo) {
                partes.push('<span class="dsk-miga activa">' + esc(t) + '</span>');
            } else if (navegable(acum)) {
                partes.push('<button class="dsk-miga" data-ir="' + esc(acum) + '">'
                    + esc(t) + '</button>');
            } else {
                partes.push('<span class="dsk-miga muerta">' + esc(t) + '</span>');
            }
        });
        return partes.join('<span class="dsk-sep">›</span>');
    }

    async function pintar(caja) {
        caja.className = 'biblio-lista dsk';
        const rs = await traerRaices();     // cacheadas; las migas las necesitan
        if (!aqui) {
            caja.innerHTML =
                '<div class="dsk-migas">' + migas('') + '</div>'
                + '<div class="dsk-aviso">Estas son las carpetas que Violeta '
                + 'puede leer y escribir. Se sacan del sandbox, no de una lista '
                + 'escrita en la interfaz: si lo amplías, aparecen aquí solas.</div>'
                + '<div class="dsk-filas">'
                + (rs.length
                    ? rs.map(function (p) {
                        return '<button class="dsk-fila" data-dir="' + esc(p) + '">'
                            + '<span class="dsk-ico">🗂️</span>'
                            + '<span class="dsk-nom">' + esc(p) + '</span></button>';
                    }).join('')
                    : '<div class="biblio-vacio">El sandbox está vacío.</div>')
                + '</div>';
            enganchar(caja);
            return;
        }

        caja.innerHTML = '<div class="dsk-migas">' + migas(aqui) + '</div>'
            + '<div class="dsk-cargando">Leyendo…</div>';
        let r;
        try {
            r = await (await fetch('/api/fs/list', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ path: aqui, show_hidden: false }),
            })).json();
        } catch (e) {
            r = { success: false, error: 'No se pudo hablar con el servidor.' };
        }

        if (!r.success) {
            // El error se enseña TAL CUAL lo da el backend y con la salida a
            // mano. Un «no se pudo» sin salida deja atrapado en una carpeta.
            caja.innerHTML = '<div class="dsk-migas">' + migas(aqui) + '</div>'
                + '<div class="biblio-vacio">' + esc(r.error || 'No se pudo abrir.')
                + '<br><button class="dsk-fila dsk-volver" data-dir="'
                + esc(padre(aqui)) + '">↑ Volver</button></div>';
            enganchar(caja);
            return;
        }

        const filas = (r.entries || []).map(function (e) {
            const cual = e.type === 'dir' ? 'data-dir' : 'data-file';
            return '<button class="dsk-fila' + (seleccionado && seleccionado.path === e.path ? ' elegida' : '')
                + '" ' + cual + '="' + esc(e.path) + '" data-nom="' + esc(e.name) + '">'
                + '<span class="dsk-ico">' + icono(e) + '</span>'
                + '<span class="dsk-nom">' + esc(e.name) + '</span>'
                + '<span class="dsk-tam">' + esc(tamano(e.size)) + '</span>'
                + '</button>';
        }).join('');

        // El recuento lo hace el backend. Contar una lista es aritmética, y la
        // aritmética no se le pide al modelo ni se rehace aquí.
        caja.innerHTML = '<div class="dsk-migas">' + migas(aqui) + '</div>'
            + '<div class="dsk-barra">'
            + '<button class="dsk-fila dsk-volver" data-dir="' + esc(padre(aqui)) + '">↑ Subir</button>'
            + '<span class="dsk-cuenta">' + (r.dirs || 0) + ' carpetas · '
            + (r.files || 0) + ' archivos</span>'
            + '<button class="dsk-win" data-abrir="' + esc(aqui) + '" '
            + 'title="Abrir esta carpeta en el Explorador de Windows">Abrir en Windows</button>'
            + '</div>'
            + '<div class="dsk-filas">'
            + (filas || '<div class="biblio-vacio">Carpeta vacía.</div>')
            + '</div>';
        enganchar(caja);
    }

    function enganchar(caja) {
        caja.querySelectorAll('[data-ir]').forEach(function (b) {
            b.onclick = function () { aqui = b.getAttribute('data-ir'); pintar(caja); };
        });
        caja.querySelectorAll('[data-dir]').forEach(function (b) {
            b.onclick = function () { aqui = b.getAttribute('data-dir'); pintar(caja); };
        });
        caja.querySelectorAll('[data-file]').forEach(function (b) {
            b.onclick = function () {
                caja.querySelectorAll('.dsk-fila.elegida').forEach(function (x) {
                    x.classList.remove('elegida');
                });
                b.classList.add('elegida');
                ver(b.getAttribute('data-file'), b.getAttribute('data-nom'));
            };
        });
        caja.querySelectorAll('[data-abrir]').forEach(function (b) {
            b.onclick = function (e) { e.stopPropagation(); abrirEnWindows(b.getAttribute('data-abrir')); };
        });
    }

    async function abrirEnWindows(ruta) {
        try {
            const r = await (await fetch('/api/fs/abrir', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ path: ruta }),
            })).json();
            if (!r.success && window.Avisos) {
                Avisos.poner('No se pudo abrir el Explorador: ' + (r.error || '?'),
                    'error', 'Explorador', 'dsk-abrir');
            }
        } catch (e) { /* ya lo dirá el aviso si hay uno */ }
    }

    // ------------------------------------------------------------------
    // LA VISTA PREVIA. Es el mismo panel que usa la biblioteca, a propósito:
    // dos paneles de vista previa distintos en la misma pantalla serían dos
    // sitios donde mirar lo mismo.
    // ------------------------------------------------------------------
    async function ver(ruta, nombre) {
        seleccionado = { path: ruta, name: nombre, type: 'file' };
        const caja = document.getElementById('biblio-previa');
        if (!caja) return;
        caja.innerHTML = '<div class="bib-previa-vacia">Leyendo ' + esc(nombre) + '…</div>';

        let r;
        try {
            r = await (await fetch('/api/fs/read', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ path: ruta, start_line: 0, max_lines: 400 }),
            })).json();
        } catch (e) {
            r = { success: false, error: 'No se pudo hablar con el servidor.' };
        }

        const cab = '<header class="bib-previa-cab">'
            + '<span class="recurso-tipo tipo-ruta">archivo</span>'
            + '<b title="' + esc(ruta) + '">' + esc(nombre) + '</b>'
            + '<button class="bib-previa-cerrar" title="Cerrar la vista previa">✕</button>'
            + '</header>'
            + '<div class="dsk-ruta">' + esc(ruta) + '</div>';

        let cuerpo;
        if (!r.success) {
            cuerpo = '<div class="bib-previa-texto salida-mal">' + esc(r.error || 'No se pudo leer.') + '</div>';
        } else if (r.binary) {
            // Un binario no se enseña como texto. Se dice lo que es y se ofrece
            // el único gesto que tiene sentido: verlo en el Explorador.
            cuerpo = '<div class="bib-previa-texto">Es un archivo binario ('
                + esc(tamano(r.size)) + '). No se enseña como texto.</div>';
        } else {
            const texto = r.content || r.contenido || '';
            const esCodigo = CODIGO.test(nombre || '');
            cuerpo = esCodigo
                ? '<pre class="md-codigo"><code>' + esc(texto) + '</code></pre>'
                : '<div class="bib-previa-texto">' + esc(texto) + '</div>';
            // Si el archivo se cortó, se DICE. Un archivo recortado que parece
            // entero es la peor forma de leer un archivo.
            if (r.truncated) {
                cuerpo += '<div class="dsk-corte">Se enseñan '
                    + (r.lines_returned || 400) + ' líneas de ' + (r.total_lines || '?')
                    + '. Violeta puede leer el resto con fs_read.</div>';
            }
        }

        const pie = '<div class="dsk-acciones">'
            + '<button class="dsk-accion" id="dsk-guardar">📚 Guardar en la biblioteca</button>'
            + '<button class="dsk-accion" id="dsk-explorar">🗂️ Ver en Windows</button>'
            + '</div>';

        caja.innerHTML = cab + cuerpo + pie;
        if (window.Codigo) window.Codigo.pintarTodo(caja);
        if (window.Copiar) window.Copiar.ponerEnBloques(caja);

        caja.querySelector('.bib-previa-cerrar').onclick = function () {
            seleccionado = null;
            caja.innerHTML = '<div class="bib-previa-vacia">Elige algo de la lista '
                + 'para verlo aquí entero.</div>';
            document.querySelectorAll('.dsk-fila.elegida').forEach(function (x) {
                x.classList.remove('elegida');
            });
        };
        caja.querySelector('#dsk-explorar').onclick = function () { abrirEnWindows(ruta); };
        caja.querySelector('#dsk-guardar').onclick = function () { guardar(ruta, nombre); };
    }

    // ESTO es «que Violeta sea consciente de ello». Verlo no se lo enseña;
    // guardarlo como recurso de tipo `ruta` sí, porque entonces biblio_buscar
    // lo encuentra cuando Alfa pregunte dónde tenía aquello.
    async function guardar(ruta, nombre) {
        const boton = document.getElementById('dsk-guardar');
        try {
            const resp = await fetch('/api/biblioteca', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    titulo: nombre,
                    tipo: 'ruta',
                    contenido: ruta,
                    notas: 'Guardado desde el explorador de archivos.',
                    etiquetas: ['disco'],
                }),
            });
            const r = await resp.json();
            // El endpoint NO devuelve {success:false} cuando falla: levanta un
            // HTTPException 400 y lo que llega es {detail}. Mirar solo
            // `success` daria por bueno un guardado que no ocurrio.
            const mal = !resp.ok || r.success === false;
            if (window.Avisos) {
                Avisos.poner(mal
                    ? 'No se pudo guardar: ' + (r.detail || r.error || resp.status)
                    : '«' + nombre + '» ya está en la biblioteca. Violeta lo '
                      + 'encontrará con biblio_buscar.',
                    mal ? 'error' : 'violeta', 'Biblioteca', 'dsk-guardar');
            }
            // Guardado y a otra cosa. Sin esto, dos clics dejan el mismo
            // archivo dos veces en la biblioteca y no hay forma de notarlo.
            if (!mal && boton) {
                boton.textContent = '✓ Guardado';
                boton.disabled = true;
            }
            if (typeof biblioContador === 'function') biblioContador();
        } catch (e) {
            if (window.Avisos) {
                Avisos.poner('No se pudo guardar: ' + e, 'error', 'Biblioteca', 'dsk-guardar');
            }
        }
    }

    window.Archivos = {
        TAB: TAB,
        activo: function () { return false; },   // lo decide biblioteca.js
        pintar: pintar,
        reiniciar: function () { aqui = ''; seleccionado = null; },
    };
})();
