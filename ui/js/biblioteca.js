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
    biblioPintar(r.recursos || []);
    biblioContador(r.total);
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

function biblioPintar(recursos) {
    if (!biblioLista) return;
    if (!recursos.length) {
        biblioLista.innerHTML = '<div class="biblio-vacio">Nada por aquí todavía. '
            + 'Guarda un link, una ruta o un fragmento — o pídeselo a Violeta.</div>';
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
