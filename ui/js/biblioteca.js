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
            + '<button class="copiar" title="Copiar">COPIAR</button>'
            + '<button class="editar" title="Editar">EDITAR</button>'
            + '<button class="borrar" title="Borrar">BORRAR</button>'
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

function biblioEditar(r) {
    const titulo = prompt('Titulo', r.titulo);
    if (titulo === null) return;
    const contenido = prompt('Contenido', r.contenido);
    if (contenido === null) return;
    const etiquetas = prompt('Etiquetas (separadas por comas)', (r.etiquetas || []).join(', '));
    if (etiquetas === null) return;

    fetch('/api/biblioteca/' + r.id, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            titulo: titulo,
            contenido: contenido,
            etiquetas: etiquetas.split(',').map(function (s) { return s.trim(); }).filter(Boolean),
        }),
    }).then(async function () {
        await biblioCargar();
        await biblioPintarEtiquetas();
    });
}

async function biblioNuevo() {
    const titulo = prompt('Titulo');
    if (!titulo) return;
    const contenido = prompt('Contenido (link, ruta, fragmento...)');
    if (!contenido) return;
    const tipo = prompt('Tipo (' + TIPOS_BIB.join(' / ') + ')', esUrl(contenido) ? 'link' : 'nota');
    const etiquetas = prompt('Etiquetas (separadas por comas)', '') || '';

    const resp = await fetch('/api/biblioteca', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            titulo: titulo,
            contenido: contenido,
            tipo: TIPOS_BIB.indexOf(tipo) !== -1 ? tipo : 'nota',
            etiquetas: etiquetas.split(',').map(function (s) { return s.trim(); }).filter(Boolean),
        }),
    });
    if (!resp.ok) {
        const e = await resp.json();
        alert(e.detail || 'No se pudo guardar');
        return;
    }
    await biblioCargar();
    await biblioPintarEtiquetas();
}

function biblioAbrir(abrir) {
    if (!biblioFondo) return;
    biblioFondo.hidden = (abrir === false);
    if (abrir !== false) {
        biblioCargar();
        biblioPintarEtiquetas();
        if (biblioQ) biblioQ.focus();
    }
}

document.getElementById('btn-biblioteca')?.addEventListener('click', function () { biblioAbrir(true); });
document.getElementById('biblio-cerrar')?.addEventListener('click', function () { biblioAbrir(false); });
document.getElementById('biblio-nuevo')?.addEventListener('click', biblioNuevo);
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
