// ==========================================================================
// BIBLIOTECA — links, rutas, fragmentos y notas de Alfa
//
// Guardaba estas cosas por diez sitios distintos. Aquí las tiene todas, con
// buscador y etiquetas. Y no es solo un formulario: Violeta puede consultarla
// ella misma con las herramientas biblio_buscar y biblio_guardar, que es lo
// que la convierte en SU biblioteca y no en un marcador de navegador.
//
// Vive en su propio archivo a propósito: app.js ya pasa de 2000 líneas, y un
// fs_edit sobre un archivo así tiene demasiada superficie para romper algo sin
// que se note. Esto es el primer paso de partirlo en módulos.
// ==========================================================================

const biblioFondo = document.getElementById('biblio-fondo');
const biblioLista = document.getElementById('biblio-lista');
const biblioQ = document.getElementById('biblio-q');
const biblioEtiquetasEl = document.getElementById('biblio-etiquetas');

const TIPOS_BIB = ['link', 'nota', 'codigo', 'ruta', 'api', 'guia'];
let biblioFiltro = '';

const esUrl = (t) => /^https?:\/\//i.test(String(t || '').trim());

// escapeHtml vive en app.js; si aún no cargó, un respaldo mínimo.
function esc(t) {
    if (typeof escapeHtml === 'function') return escapeHtml(t);
    const d = document.createElement('div');
    d.textContent = String(t ?? '');
    return d.innerHTML;
}

async function biblioCargar() {
    const params = new URLSearchParams();
    if (biblioQ && biblioQ.value.trim()) params.set('q', biblioQ.value.trim());
    else if (biblioFiltro) params.set('etiqueta', biblioFiltro);

    const r = await (await fetch('/api/biblioteca?' + params)).json();
    const todos = r.recursos || [];
    // Las pestañas se calculan sobre TODO lo que trajo la consulta, no sobre
    // lo ya filtrado: si contaran lo filtrado, elegir «Links» dejaría el
    // resto de pestañas a cero y no habría por dónde volver.
    biblioPintarTipos(todos);

    // Con la pestaña del disco puesta, la lista la pinta otro módulo. La
    // consulta de arriba se hace igual porque las pestañas necesitan sus
    // cuentas: si no, volver del disco a «Todo» encontraría todo a cero.
    if (biblioTipo === (window.Archivos && window.Archivos.TAB)) {
        if (biblioLista) window.Archivos.pintar(biblioLista);
        biblioContador(r.total);
        return r;
    }

    const vistos = biblioTipo ? todos.filter(function (x) { return x.tipo === biblioTipo; }) : todos;
    biblioPintar(vistos);
    biblioContador(r.total);
    // Si lo que se estaba viendo ya no está en la lista, la previa se limpia:
    // una vista previa de algo que ya no se ve es un fantasma.
    if (biblioSel && !vistos.some(function (x) { return x.id === biblioSel.id; })) {
        biblioVerPrevia(null);
    }
    return r;
}

async function biblioContador(n) {
    const el = document.getElementById('biblio-cuenta');
    if (!el) return;
    if (n === undefined) {
        const r = await (await fetch('/api/biblioteca')).json();
        n = r.total || 0;
    }
    el.textContent = n;
}

async function biblioPintarEtiquetas() {
    if (!biblioEtiquetasEl) return;
    const r = await (await fetch('/api/biblioteca/etiquetas')).json();
    biblioEtiquetasEl.innerHTML = '';
    (r.etiquetas || []).forEach(function (t) {
        const b = document.createElement('button');
        b.className = 'etiq';
        b.setAttribute('aria-pressed', String(biblioFiltro === t.nombre));
        b.innerHTML = esc(t.nombre) + '<span class="n">' + t.cuenta + '</span>';
        b.onclick = function () {
            biblioFiltro = (biblioFiltro === t.nombre) ? '' : t.nombre;
            if (biblioQ) biblioQ.value = '';
            biblioPintarEtiquetas();
            biblioCargar();
        };
        biblioEtiquetasEl.appendChild(b);
    });
}

/* ==========================================================================
   PESTAÑAS POR TIPO Y VISTA PREVIA

   Alfa, 2026-09-07, con una captura de su Celestia anterior: «agregar en el
   panel de la biblioteca los botones de opciones para mirar recursos, links,
   código y notas... y en el panel de la derecha se podía visualizar el
   archivo o recurso que uno clickeaba, su contenido».

   Alfa pidió cuatro: «botones de opciones para mirar recursos links codigo y
   notas». Esas cuatro salen SIEMPRE, aunque estén a cero, porque si la pestaña
   aparece y desaparece según lo guardado no se aprende dónde está nada, y una
   pestaña que nunca se ve parece una función que falta. A cero se ven apagadas
   y siguen pulsables: entonces la lista explica cómo añadir de ese tipo.

   Los demás tipos del backend (ruta, api, guía) solo asoman cuando hay algo,
   y lo mismo un tipo nuevo que se invente mañana.
   ========================================================================== */

let biblioTipo = '';        // '' = todos
let biblioSel = null;       // el recurso que se está viendo

const NOMBRE_TIPO = {
    link: 'Links', nota: 'Notas', codigo: 'Código',
    ruta: 'Rutas', api: 'APIs', guia: 'Guías',
};
const TIPOS_FIJOS = ['link', 'codigo', 'nota'];   // los que pidió, siempre a la vista

function biblioPintarTipos(recursos) {
    const caja = document.getElementById('biblio-tipos');
    if (!caja) return;
    const cuenta = {};
    (recursos || []).forEach(function (r) {
        cuenta[r.tipo] = (cuenta[r.tipo] || 0) + 1;
    });
    const extras = Object.keys(cuenta).filter(function (t) {
        return TIPOS_FIJOS.indexOf(t) === -1;
    }).sort();
    caja.innerHTML = '';
    const poner = function (id, texto, n) {
        const b = document.createElement('button');
        b.className = 'bib-tab' + (biblioTipo === id ? ' activa' : '')
            + (n === 0 ? ' vacia' : '');
        b.setAttribute('aria-pressed', String(biblioTipo === id));
        b.innerHTML = esc(texto) + '<span class="n">' + n + '</span>';
        b.onclick = function () {
            biblioTipo = (biblioTipo === id) ? '' : id;
            biblioCargar();
        };
        caja.appendChild(b);
    };
    poner('', 'Todo', (recursos || []).length);
    TIPOS_FIJOS.forEach(function (t) { poner(t, NOMBRE_TIPO[t], cuenta[t] || 0); });
    extras.forEach(function (t) { poner(t, NOMBRE_TIPO[t] || t, cuenta[t]); });

    // EL DISCO, la última y separada. No es un tipo de recurso: es el disco
    // de verdad. Va aquí y no en una vista aparte porque «¿dónde tenía yo
    // esto?» se pregunta igual mirando lo guardado que mirando la carpeta, y
    // la vista previa de la derecha sirve para las dos.
    if (window.Archivos) {
        const b = document.createElement('button');
        b.className = 'bib-tab bib-tab-disco'
            + (biblioTipo === window.Archivos.TAB ? ' activa' : '');
        b.title = 'Tus carpetas de verdad, las que Violeta puede leer';
        b.innerHTML = '🗂️ Disco';
        b.onclick = function () {
            biblioTipo = (biblioTipo === window.Archivos.TAB) ? '' : window.Archivos.TAB;
            if (biblioTipo) window.Archivos.reiniciar();
            biblioCargar();
        };
        caja.appendChild(b);
    }
}

/* ══════════════════════════════════════════════════════════════════════════
   LAS PESTAÑAS DEL VISOR

   Alfa, 11 de septiembre: «el visor tambien deberia permitirme no solo ver un
   archivo sino, si yo selecciono otro archivo, deberia abrir una segunda
   pestaña en el editor que me permita cambiar de un archivo a otro y cerrarlos
   con una x cuando no necesite los archivos».

   Es la diferencia entre mirar un archivo y trabajar con varios: comparar dos
   ficheros era abrir uno, perderlo, abrir el otro y acordarse.

   Se guardan en memoria, no en disco: son de esta sesion de mirar cosas, no
   una lista que haya que mantener.
   ══════════════════════════════════════════════════════════════════════════ */
const bibAbiertos = [];       // los recursos abiertos, en orden
let bibActivo = null;         // el id del que se ve

function bibClave(r) {
    return String((r && (r.id ?? r.ruta ?? r.titulo)) || '');
}

function bibPintarPestanas() {
    const caja = document.getElementById('bib-pestanas');
    if (!caja) return;
    // Con uno solo no hay nada que elegir: la barra sobra y roba alto.
    caja.hidden = bibAbiertos.length < 2;
    caja.innerHTML = '';
    bibAbiertos.forEach(function (r) {
        const k = bibClave(r);
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'bib-pestana';
        b.setAttribute('aria-selected', k === bibActivo ? 'true' : 'false');
        b.title = r.titulo || '';
        b.innerHTML = '<span>' + esc(corto(r.titulo || 'sin nombre')) + '</span>'
                    + '<i title="Cerrar">×</i>';
        b.onclick = function (e) {
            if (e.target.tagName === 'I') { bibCerrar(k); return; }
            biblioVerPrevia(r);
        };
        caja.appendChild(b);
    });
}

// Un nombre de archivo largo se corta por el MEDIO: el final —la extension y
// las ultimas letras— es lo que distingue dos archivos de la misma carpeta.
function corto(t) {
    t = String(t);
    if (t.length <= 26) return t;
    return t.slice(0, 14) + '…' + t.slice(-10);
}

function bibCerrar(k) {
    const i = bibAbiertos.findIndex(function (x) { return bibClave(x) === k; });
    if (i === -1) return;
    bibAbiertos.splice(i, 1);
    if (bibActivo === k) {
        // Al cerrar el que se ve, se pasa al vecino: el de la derecha si lo
        // hay, si no el de la izquierda. Es lo que hace cualquier editor.
        const sig = bibAbiertos[i] || bibAbiertos[i - 1] || null;
        biblioVerPrevia(sig);
    } else {
        bibPintarPestanas();
    }
}

/* La vista previa: el contenido entero del recurso, a la derecha. La lista
   enseña un resumen; esto enseña la cosa. */
function biblioVerPrevia(r) {
    biblioSel = r;
    const caja = document.getElementById('biblio-previa');
    if (!caja) return;
    if (!r) {
        bibAbiertos.length = 0;
        bibActivo = null;
        caja.innerHTML = '<div class="bib-pestanas" id="bib-pestanas" hidden></div>'
            + '<div class="bib-previa-vacia">Elige algo de la lista '
            + 'para verlo aquí entero.</div>';
        return;
    }
    // Se apunta en la lista de abiertos si es nuevo.
    const k = bibClave(r);
    if (!bibAbiertos.some(function (x) { return bibClave(x) === k; })) {
        bibAbiertos.push(r);
    }
    bibActivo = k;
    const esCodigo = r.tipo === 'codigo';
    const cuerpo = esUrl(r.contenido)
        ? '<a href="' + esc(r.contenido) + '" target="_blank" rel="noopener">'
          + esc(r.contenido) + '</a>'
        : (esCodigo
            ? '<pre class="md-codigo"><code>' + esc(r.contenido) + '</code></pre>'
            : '<div class="bib-previa-texto">' + esc(r.contenido) + '</div>');
    caja.innerHTML =
        '<div class="bib-pestanas" id="bib-pestanas" hidden></div>'
        + '<header class="bib-previa-cab">'
        + '<span class="recurso-tipo tipo-' + esc(r.tipo) + '">' + esc(r.tipo) + '</span>'
        + '<b>' + esc(r.titulo) + '</b>'
        + '<button class="bib-previa-cerrar" title="Cerrar la vista previa">✕</button>'
        + '</header>'
        // El cuerpo en su propia caja con scroll en los DOS ejes: el de
        // arriba y abajo ya estaba; el de izquierda a derecha faltaba, y sin
        // el una linea de codigo larga simplemente no se podia leer.
        + '<div class="bib-previa-cuerpo">'
        + cuerpo
        + (r.notas ? '<div class="recurso-notas">' + esc(r.notas) + '</div>' : '')
        + '<div class="recurso-etiq">'
        + (r.etiquetas || []).map(function (e) { return '<span>' + esc(e) + '</span>'; }).join('')
        + '</div></div>';
    bibPintarPestanas();
    // El código se colorea con el mismo resaltador del chat: un fragmento
    // guardado se lee igual de mal en gris aquí que allí.
    if (esCodigo && window.Codigo) window.Codigo.pintarTodo(caja);
    if (window.Copiar) window.Copiar.ponerEnBloques(caja);
    caja.querySelector('.bib-previa-cerrar').onclick = function () {
        biblioVerPrevia(null);
        document.querySelectorAll('.recurso.elegido').forEach(function (e) {
            e.classList.remove('elegido');
        });
    };
}

function biblioPintar(recursos) {
    if (!biblioLista) return;
    // El explorador le pone `dsk` a la caja para su propia maquetación. Si no
    // se le quita al volver, la lista de recursos hereda una rejilla que no
    // es la suya y se ve descolocada.
    biblioLista.className = 'biblio-lista';
    if (!recursos.length) {
        // El vacío dice de QUÉ está vacío. «Nada por aquí» con la pestaña
        // «Notas» pulsada hace pensar que la biblioteca entera está vacía.
        const qual = biblioTipo
            ? 'No hay nada de tipo «' + esc(NOMBRE_TIPO[biblioTipo] || biblioTipo) + '» todavía.'
            : 'Nada por aquí todavía.';
        biblioLista.innerHTML = '<div class="biblio-vacio">' + qual
            + ' Guarda un link, una ruta o un fragmento con «Guardar algo»'
            + ' — o pídeselo a Violeta.</div>';
        return;
    }
    biblioLista.innerHTML = '';
    recursos.forEach(function (r) {
        const div = document.createElement('div');
        div.className = 'recurso';
        const contenido = esUrl(r.contenido)
            ? '<a href="' + esc(r.contenido) + '" target="_blank" rel="noopener">' + esc(r.contenido) + '</a>'
            : esc(r.contenido);
        div.innerHTML =
            '<div class="recurso-cab">'
            + '<span class="recurso-titulo">' + esc(r.titulo) + '</span>'
            + '<span class="recurso-tipo tipo-' + esc(r.tipo) + '">' + esc(r.tipo) + '</span>'
            + '<div class="recurso-acciones">'
            + '<button class="copiar" title="Copiar" aria-label="Copiar">'
            + '<svg viewBox="0 0 24 24"><rect x="9" y="9" width="12" height="12" rx="2"/>'
            + '<path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg></button>'
            + '<button class="editar" title="Editar" aria-label="Editar">'
            + '<svg viewBox="0 0 24 24"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/>'
            + '<path d="M18.5 2.5a2.1 2.1 0 0 1 3 3L12 15l-4 1 1-4z"/></svg></button>'
            + '<button class="borrar" title="Borrar" aria-label="Borrar">'
            + '<svg viewBox="0 0 24 24"><path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/>'
            + '<path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg></button>'
            + '</div></div>'
            + '<div class="recurso-contenido">' + contenido + '</div>'
            + (r.notas ? '<div class="recurso-notas">' + esc(r.notas) + '</div>' : '')
            + '<div class="recurso-etiq">'
            + (r.etiquetas || []).map(function (e) { return '<span>' + esc(e) + '</span>'; }).join('')
            + '</div>';
        div.querySelector('.copiar').onclick = function () {
            if (typeof copyToClipboard === 'function') copyToClipboard(r.contenido);
            else navigator.clipboard.writeText(r.contenido);
        };
        div.querySelector('.editar').onclick = function () { biblioEditar(r); };
        // Clic en la tarjeta (fuera de sus botones) = verla entera al lado.
        div.addEventListener('click', function (e) {
            if (e.target.closest('button') || e.target.closest('a')) return;
            document.querySelectorAll('.recurso.elegido').forEach(function (x) {
                x.classList.remove('elegido');
            });
            div.classList.add('elegido');
            biblioVerPrevia(r);
        });
        div.querySelector('.borrar').onclick = function () { biblioBorrar(r, div); };
        biblioLista.appendChild(div);
    });
}

// Borrar pregunta EN LA PROPIA FILA, igual que el panel de memoria. Un modal
// para confirmar un borrado es una interrupción que no hace falta.
function biblioBorrar(r, div) {
    const original = div.innerHTML;
    div.innerHTML =
        '<div class="recurso-cab">'
        + '<span class="recurso-titulo">¿Borrar &laquo;' + esc(r.titulo) + '&raquo;?</span>'
        + '<div class="recurso-acciones" style="opacity:1">'
        + '<button class="si">Si</button><button class="no">No</button>'
        + '</div></div>';
    div.querySelector('.no').onclick = function () { div.innerHTML = original; biblioCargar(); };
    div.querySelector('.si').onclick = async function () {
        await fetch('/api/biblioteca/' + r.id, { method: 'DELETE' });
        await biblioCargar();
        await biblioPintarEtiquetas();
    };
}

// --- Formulario integrado -------------------------------------------------
// Antes esto eran tres prompt() del navegador seguidos: cajas grises sin decir
// para que servia ninguna. Ahora es un formulario que se explica solo.
const bf = {
    form: document.getElementById('biblio-form'),
    titulo: document.getElementById('bf-titulo'),
    tipo: document.getElementById('bf-tipo'),
    contenido: document.getElementById('bf-contenido'),
    etiquetas: document.getElementById('bf-etiquetas'),
    notas: document.getElementById('bf-notas'),
    error: document.getElementById('bf-error'),
    guardar: document.getElementById('bf-guardar'),
};
let editandoId = null;

function bfAbrir(recurso) {
    if (!bf.form) return;
    editandoId = recurso ? recurso.id : null;
    bf.titulo.value = recurso ? recurso.titulo : '';
    bf.tipo.value = recurso ? recurso.tipo : 'link';
    bf.contenido.value = recurso ? recurso.contenido : '';
    bf.etiquetas.value = recurso ? (recurso.etiquetas || []).join(', ') : '';
    bf.notas.value = recurso ? (recurso.notas || '') : '';
    bf.error.textContent = '';
    bf.guardar.textContent = recurso ? 'Guardar cambios' : 'Guardar';
    bf.form.hidden = false;
    bf.titulo.focus();
}

function bfCerrar() {
    if (bf.form) bf.form.hidden = true;
    editandoId = null;
}

function biblioEditar(r) { bfAbrir(r); }

async function bfEnviar(e) {
    e.preventDefault();
    const titulo = bf.titulo.value.trim();
    const contenido = bf.contenido.value.trim();
    if (!titulo || !contenido) {
        bf.error.textContent = 'El título y el contenido hacen falta.';
        return;
    }
    const cuerpo = {
        titulo: titulo,
        contenido: contenido,
        tipo: bf.tipo.value,
        etiquetas: bf.etiquetas.value.split(',').map(function (s) { return s.trim(); }).filter(Boolean),
        notas: bf.notas.value.trim(),
    };
    bf.guardar.disabled = true;
    try {
        const url = editandoId ? '/api/biblioteca/' + editandoId : '/api/biblioteca';
        const resp = await fetch(url, {
            method: editandoId ? 'PUT' : 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(cuerpo),
        });
        if (!resp.ok) {
            const err = await resp.json();
            bf.error.textContent = err.detail || 'No se pudo guardar.';
            return;
        }
        bfCerrar();
        await biblioCargar();
        await biblioPintarEtiquetas();
    } finally {
        bf.guardar.disabled = false;
    }
}

bf.form?.addEventListener('submit', bfEnviar);
document.getElementById('bf-cancelar')?.addEventListener('click', bfCerrar);
// El tipo se adivina al pegar: si es una URL, es un link.
bf.contenido?.addEventListener('blur', function () {
    if (!editandoId && esUrl(bf.contenido.value)) bf.tipo.value = 'link';
});

function biblioAbrir(abrir) {
    if (!biblioFondo) return;
    biblioFondo.hidden = (abrir === false);
    if (abrir !== false) {
        bfCerrar();
        biblioCargar();
        biblioPintarEtiquetas();
        if (biblioQ) biblioQ.focus();
    }
}

document.getElementById('btn-biblioteca')?.addEventListener('click', function () { biblioAbrir(true); });
document.getElementById('biblio-cerrar')?.addEventListener('click', function () { biblioAbrir(false); });
document.getElementById('biblio-nuevo')?.addEventListener('click', function () { bfAbrir(null); });
biblioFondo?.addEventListener('click', function (e) { if (e.target === biblioFondo) biblioAbrir(false); });
document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && biblioFondo && !biblioFondo.hidden) biblioAbrir(false);
});

let tecleoBiblio = null;
biblioQ?.addEventListener('input', function () {
    clearTimeout(tecleoBiblio);
    tecleoBiblio = setTimeout(function () {
        biblioFiltro = '';
        biblioCargar();
        biblioPintarEtiquetas();
    }, 220);
});

// Comando del terminal, para abrirla sin soltar el teclado.
if (typeof COMANDOS !== 'undefined') {
    COMANDOS['/biblioteca'] = {
        ayuda: 'abre la biblioteca de links, rutas y fragmentos',
        run: async function () {
            biblioAbrir(true);
            cliPrint('Biblioteca abierta.', 'cli-ok');
        },
    };
}

biblioContador();


/* ══════════════════════════════════════════════════════════════════════════
   EL SEPARADOR DE LA BIBLIOTECA

   Alfa: «ahi deberia haber un separador que yo pueda expandir para dejarle el
   espacio minimo al explorador... eso hara que la aplicacion iguale un poco a
   la versatilidad que se tiene al abrir Visual Studio Code, Antigravity,
   OpenCode».

   El reparto se recuerda: repartir el espacio es una decision, y una decision
   que hay que repetir en cada arranque acaba siendo una molestia.
   ══════════════════════════════════════════════════════════════════════════ */
(function separadorBiblioteca() {
    const LLAVE = 'violeta.biblioteca.reparto';
    const split = document.getElementById('bib-split');
    const sep = document.getElementById('bib-sep');
    if (!split || !sep) return;

    function poner(pct) {
        const v = Math.max(14, Math.min(78, pct));
        split.style.setProperty('--bib-lista', v.toFixed(1) + '%');
        return v;
    }

    let guardado = 46;
    try { guardado = parseFloat(localStorage.getItem(LLAVE)) || 46; } catch (e) {}
    poner(guardado);

    let arrastrando = false;
    function mover(x) {
        const r = split.getBoundingClientRect();
        if (!r.width) return;
        const v = poner(((x - r.left) / r.width) * 100);
        try { localStorage.setItem(LLAVE, String(v)); } catch (e) {}
    }

    sep.addEventListener('mousedown', function (e) {
        arrastrando = true;
        sep.classList.add('arrastrando');
        split.classList.add('arrastrando');
        document.body.style.cursor = 'col-resize';
        e.preventDefault();
    });
    document.addEventListener('mousemove', function (e) {
        if (arrastrando) mover(e.clientX);
    });
    document.addEventListener('mouseup', function () {
        if (!arrastrando) return;
        arrastrando = false;
        sep.classList.remove('arrastrando');
        split.classList.remove('arrastrando');
        document.body.style.cursor = '';
    });

    // Con el teclado tambien: las flechas mueven de 4 en 4. Un separador que
    // solo obedece al raton deja fuera a quien no puede usarlo.
    sep.addEventListener('keydown', function (e) {
        const ahora = parseFloat(
            getComputedStyle(split).getPropertyValue('--bib-lista')) || 46;
        let v = null;
        if (e.key === 'ArrowLeft') v = ahora - 4;
        if (e.key === 'ArrowRight') v = ahora + 4;
        if (v === null) return;
        e.preventDefault();
        const puesto = poner(v);
        try { localStorage.setItem(LLAVE, String(puesto)); } catch (e2) {}
    });

    // Doble clic: vuelve al reparto de fabrica. Es el gesto que todo el mundo
    // prueba cuando ha estirado algo demasiado.
    sep.addEventListener('dblclick', function () {
        poner(46);
        try { localStorage.setItem(LLAVE, '46'); } catch (e) {}
    });
})();
