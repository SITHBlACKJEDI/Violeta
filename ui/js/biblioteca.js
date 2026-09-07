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

/* La vista previa: el contenido entero del recurso, a la derecha. La lista
   enseña un resumen; esto enseña la cosa. */
function biblioVerPrevia(r) {
    biblioSel = r;
    const caja = document.getElementById('biblio-previa');
    if (!caja) return;
    if (!r) {
        caja.innerHTML = '<div class="bib-previa-vacia">Elige algo de la lista '
            + 'para verlo aquí entero.</div>';
        return;
    }
    const esCodigo = r.tipo === 'codigo';
    const cuerpo = esUrl(r.contenido)
        ? '<a href="' + esc(r.contenido) + '" target="_blank" rel="noopener">'
          + esc(r.contenido) + '</a>'
        : (esCodigo
            ? '<pre class="md-codigo"><code>' + esc(r.contenido) + '</code></pre>'
            : '<div class="bib-previa-texto">' + esc(r.contenido) + '</div>');
    caja.innerHTML =
        '<header class="bib-previa-cab">'
        + '<span class="recurso-tipo tipo-' + esc(r.tipo) + '">' + esc(r.tipo) + '</span>'
        + '<b>' + esc(r.titulo) + '</b>'
        + '<button class="bib-previa-cerrar" title="Cerrar la vista previa">✕</button>'
        + '</header>'
        + cuerpo
        + (r.notas ? '<div class="recurso-notas">' + esc(r.notas) + '</div>' : '')
        + '<div class="recurso-etiq">'
        + (r.etiquetas || []).map(function (e) { return '<span>' + esc(e) + '</span>'; }).join('')
        + '</div>';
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
