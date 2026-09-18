// ==========================================================================
// TABLERO DE TAREAS — el Google Keep de Alfa
//
// La biblioteca guarda cosas que no cambian; esto guarda lo que SÍ cambia.
// Por eso la tarjeta enseña estado: hecha o pendiente, fijada, con prioridad.
//
// Dos decisiones que valen la pena:
//   1. Apuntar algo cuesta UNA línea, no abrir un formulario. Si capturar
//      cuesta, uno deja de capturar y el tablero se muere vacío.
//   2. Editar y borrar pasan dentro de la propia tarjeta. Un modal para
//      cambiar tres palabras es una interrupción que no hace falta.
//
// Archivo propio por lo mismo que biblioteca.js: app.js pasa de 2000 líneas.
// ==========================================================================

const tabFondo = document.getElementById('tab-fondo');
const tabLista = document.getElementById('tab-lista');
const tabQ = document.getElementById('tab-q');
const tabEtiquetasEl = document.getElementById('tab-etiquetas');

let tabSolo = 'pendientes';   // lo que uno quiere ver al abrir es lo que falta
let tabEtiqueta = '';

const ICO_CHECK = '<svg viewBox="0 0 24 24"><path d="M20 6L9 17l-5-5"/></svg>';
const ICO_PIN = '<svg viewBox="0 0 24 24"><path d="M12 17v5M9 3h6l-1 6 3 3v2H7v-2l3-3z"/></svg>';
const ICO_BORRAR = '<svg viewBox="0 0 24 24"><path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/>'
    + '<path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>';

// esc() vive en biblioteca.js, que carga antes. Respaldo por si acaso.
function escT(t) {
    if (typeof esc === 'function') return esc(t);
    const d = document.createElement('div');
    d.textContent = String(t == null ? '' : t);
    return d.innerHTML;
}

function tabFecha(iso) {
    if (!iso) return '';
    const d = new Date(iso);
    if (isNaN(d)) return '';
    return d.toLocaleDateString('es', { day: 'numeric', month: 'short' });
}

async function tabApi(url, opciones) {
    const r = await fetch(url, opciones);
    return r.json();
}

// --- Carga y pintado -------------------------------------------------------

async function tabCargar() {
    const params = new URLSearchParams();
    if (tabQ && tabQ.value.trim()) {
        params.set('q', tabQ.value.trim());
    } else {
        if (tabSolo) params.set('solo', tabSolo);
        if (tabEtiqueta) params.set('etiqueta', tabEtiqueta);
    }
    // EL TABLERO ES SIEMPRE EL TABLERO. La primera version alternaba entre
    // tablero y lista segun el filtro, y el filtro por defecto es
    // "pendientes": el tablero no se veia nunca. Peor que el fallo era la
    // idea: cambiar de forma al tocar un filtro obliga a reaprender donde
    // esta todo. Los chips filtran COLUMNAS --"Pendientes" esconde la de
    // hechas-- y solo la busqueda, que es puntual, cae a lista.
    if (!(tabQ && tabQ.value.trim())) {
        if (tabLista) tabLista.classList.add('tab-kanban');
        return tabCargarColumnas();
    }
    if (tabLista) tabLista.classList.remove('tab-kanban');
    const r = await tabApi('/api/tareas?' + params);
    tabPintar(r.tareas || []);
    tabContador();
    return r;
}

// El contador de la barra cuenta PENDIENTES, no tareas. Un número que sube
// cuando terminas cosas sería justo la señal contraria.
async function tabContador() {
    const el = document.getElementById('tab-cuenta');
    if (!el) return;
    const r = await tabApi('/api/tareas/resumen');
    el.textContent = r.pendientes || 0;
}

async function tabPintarEtiquetas() {
    if (!tabEtiquetasEl) return;
    const r = await tabApi('/api/tareas/etiquetas');
    tabEtiquetasEl.innerHTML = '';
    (r.etiquetas || []).forEach(function (t) {
        const b = document.createElement('button');
        b.className = 'etiq';
        b.setAttribute('aria-pressed', String(tabEtiqueta === t.nombre));
        b.innerHTML = escT(t.nombre) + '<span class="n">' + t.cuenta + '</span>';
        b.onclick = function () {
            tabEtiqueta = (tabEtiqueta === t.nombre) ? '' : t.nombre;
            if (tabQ) tabQ.value = '';
            tabPintarEtiquetas();
            tabCargar();
        };
        tabEtiquetasEl.appendChild(b);
    });
}

// Las tareas de un Gauntlet tienen su propia vista (spec Dimension V, §11):
// en el tablero general NO se pintan, para no confundir la noche de Violeta
// con el trabajo de Alfa. La etiqueta la pone core/gauntlet.py al crearlas.
function esDeGauntlet(t) {
    return (t.etiquetas || []).some(function (e) { return String(e).startsWith('gauntlet:'); });
}

function tabPintar(tareas) {
    if (!tabLista) return;
    tareas = (tareas || []).filter(function (t) { return !esDeGauntlet(t); });
    if (!tareas.length) {
        tabLista.innerHTML = '<div class="tab-vacio">'
            + (tabSolo === 'pendientes'
                ? 'Nada pendiente. Disfrútalo.'
                : 'El tablero está vacío. Apunta algo arriba, o pídeselo a Violeta.')
            + '</div>';
        return;
    }
    tabLista.innerHTML = '';
    tareas.forEach(function (t) { tabLista.appendChild(tabTarjeta(t)); });
}

/* ==========================================================================
   EL TABLERO EN COLUMNAS

   Alfa, 2026-09-07, con una captura de su Jira: «me parece importante poner
   el título de la columna BACKLOG, To Do, In Progress, In Review y Done», y
   «ponlo en español».

   Los nombres de las columnas NO están aquí: vienen de /api/tareas/columnas,
   que los lee de core/tareas.py. Añadir una columna es tocar un solo sitio, y
   la interfaz pinta las que le manden.

   Se mueve arrastrando, con la API de arrastre del propio navegador: cero
   librerías, funciona con el ratón y no rompe nada si el navegador no la
   soporta —quedan los botones de la tarjeta—.
   ========================================================================== */

let tabColumnas = [];

async function tabCargarColumnas() {
    const params = new URLSearchParams();
    if (tabEtiqueta) params.set('etiqueta', tabEtiqueta);
    const r = await tabApi('/api/tareas/columnas?' + params);
    tabColumnas = r.columnas || [];
    tabPintarColumnas();
    tabContador();
    return r;
}

function tabPintarColumnas() {
    if (!tabLista) return;
    tabLista.innerHTML = '';
    tabLista.classList.add('tab-kanban');

    // El chip decide QUE COLUMNAS se ven, no que forma tiene el tablero.
    const visibles = tabColumnas.filter(function (col) {
        if (tabSolo === 'pendientes') return col.id !== 'hecha';
        if (tabSolo === 'hechas') return col.id === 'hecha';
        return true;
    });

    visibles.forEach(function (col) {
        // Sin las de un Gauntlet: tienen su vista (ver esDeGauntlet).
        const tareasCol = (col.tareas || []).filter(function (t) { return !esDeGauntlet(t); });
        const c = document.createElement('section');
        c.className = 'kb-col kb-' + col.id;
        c.dataset.estado = col.id;

        const cab = document.createElement('header');
        cab.className = 'kb-cab';
        cab.innerHTML = '<span class="kb-nombre">' + escT(col.nombre) + '</span>'
            + '<span class="kb-n">' + tareasCol.length + '</span>';
        c.appendChild(cab);

        const cuerpo = document.createElement('div');
        cuerpo.className = 'kb-cuerpo';
        if (!tareasCol.length) {
            const v = document.createElement('div');
            v.className = 'kb-vacia';
            v.textContent = 'Arrastra algo aquí';
            cuerpo.appendChild(v);
        }
        tareasCol.forEach(function (t) {
            const tarjeta = tabTarjeta(t);
            tarjeta.draggable = true;
            tarjeta.dataset.id = t.id;
            tarjeta.addEventListener('dragstart', function (e) {
                e.dataTransfer.setData('text/plain', t.id);
                e.dataTransfer.effectAllowed = 'move';
                tarjeta.classList.add('arrastrando');
            });
            tarjeta.addEventListener('dragend', function () {
                tarjeta.classList.remove('arrastrando');
            });
            cuerpo.appendChild(tarjeta);
        });
        c.appendChild(cuerpo);

        // Soltar aquí = mover a esta columna.
        c.addEventListener('dragover', function (e) {
            e.preventDefault();
            e.dataTransfer.dropEffect = 'move';
            c.classList.add('kb-encima');
        });
        c.addEventListener('dragleave', function () { c.classList.remove('kb-encima'); });
        c.addEventListener('drop', async function (e) {
            e.preventDefault();
            c.classList.remove('kb-encima');
            const id = e.dataTransfer.getData('text/plain');
            if (id) await tabMover(id, col.id);
        });

        tabLista.appendChild(c);
    });
}

async function tabMover(id, estado) {
    try {
        await tabApi('/api/tareas/' + id + '/mover', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ estado: estado }),
        });
    } catch (e) { /* si falla, el repintado de abajo deja ver la verdad */ }
    tabCargarColumnas();
}

function tabTarjeta(t) {
    const div = document.createElement('div');
    div.className = 'tarea prio-' + (t.prioridad || 'normal')
        + (t.hecha ? ' hecha' : '') + (t.fijada ? ' fijada' : '');

    const etiquetas = (t.etiquetas || []).map(function (e) {
        return '<span class="tarea-etiq">' + escT(e) + '</span>';
    }).join('');
    const fecha = t.hecha && t.completada
        ? '<span class="tarea-fecha">hecha ' + escT(tabFecha(t.completada)) + '</span>' : '';

    div.innerHTML =
        '<div class="tarea-cab">'
        + '<button class="tarea-check" title="' + (t.hecha ? 'Marcar pendiente' : 'Marcar hecha') + '">'
        + ICO_CHECK + '</button>'
        + '<div class="tarea-texto" title="Clic para editar">' + escT(t.texto) + '</div>'
        + '<div class="tarea-acciones">'
        + '<button class="fijar" title="' + (t.fijada ? 'Soltar' : 'Fijar arriba') + '">' + ICO_PIN + '</button>'
        + '<button class="borrar" title="Borrar">' + ICO_BORRAR + '</button>'
        + '</div></div>'
        + '<div class="tarea-pie">'
        + '<button class="tarea-prio' + (t.prioridad === 'alta' ? ' p-alta' : '') + '"'
        + ' title="Clic para cambiar la prioridad">' + escT(t.prioridad || 'normal') + '</button>'
        + etiquetas + fecha
        + '</div>';

    div.querySelector('.tarea-check').onclick = function () { tabMarcar(t); };
    div.querySelector('.fijar').onclick = function () { tabGuardar(t.id, { fijada: !t.fijada }); };
    div.querySelector('.borrar').onclick = function () { tabBorrar(t, div); };
    div.querySelector('.tarea-prio').onclick = function () { tabCiclarPrioridad(t); };
    // EL TEXTO sigue abriendo el editor rapido en linea: para corregir una
    // palabra, abrir la ficha entera es pasarse.
    div.querySelector('.tarea-texto').onclick = function (e) {
        e.stopPropagation();
        tabEditar(t, e.currentTarget);
    };

    // Y EL RESTO DE LA TARJETA abre la ficha, que es donde esta la nota.
    // Hasta hoy la nota no se veia en ningun sitio: las tareas que apunte
    // llevan el razonamiento entero ahi dentro y Alfa tenia veintiocho
    // tarjetas con un titulo cada una y todo el contenido invisible.
    div.dataset.id = t.id;
    div.addEventListener('click', function (e) {
        if (e.target.closest('button, input, textarea, a, .tarea-texto')) return;
        if (window.FichaTarea) FichaTarea.abrir(t);
    });
    return div;
}

// --- Acciones --------------------------------------------------------------

async function tabGuardar(id, cambios) {
    await tabApi('/api/tareas/' + id, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(cambios),
    });
    await tabCargar();
    await tabPintarEtiquetas();
}

function tabMarcar(t) { tabGuardar(t.id, { hecha: !t.hecha }); }

const CICLO = { baja: 'normal', normal: 'alta', alta: 'baja' };
function tabCiclarPrioridad(t) {
    tabGuardar(t.id, { prioridad: CICLO[t.prioridad] || 'alta' });
}

// Editar en el sitio: el texto se convierte en un textarea y se guarda al salir.
function tabEditar(t, el) {
    const ta = document.createElement('textarea');
    ta.className = 'tarea-editor';
    ta.value = t.texto;
    ta.rows = Math.max(1, Math.ceil(t.texto.length / 34));
    el.replaceWith(ta);
    ta.focus();
    ta.setSelectionRange(ta.value.length, ta.value.length);

    let cerrado = false;
    const terminar = function (guardar) {
        if (cerrado) return;
        cerrado = true;
        const nuevo = ta.value.trim();
        if (guardar && nuevo && nuevo !== t.texto) tabGuardar(t.id, { texto: nuevo });
        else tabCargar();
    };
    ta.onblur = function () { terminar(true); };
    ta.onkeydown = function (e) {
        // Enter guarda, Shift+Enter parte la línea, Escape se arrepiente.
        if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); terminar(true); }
        if (e.key === 'Escape') { e.stopPropagation(); terminar(false); }
    };
}

function tabBorrar(t, div) {
    const original = div.innerHTML;
    div.innerHTML = '<div class="tarea-confirm"><span>¿Borrarla?</span>'
        + '<button class="si">Si</button><button class="no">No</button></div>';
    div.querySelector('.no').onclick = function () { div.innerHTML = original; tabCargar(); };
    div.querySelector('.si').onclick = async function () {
        await tabApi('/api/tareas/' + t.id, { method: 'DELETE' });
        await tabCargar();
        await tabPintarEtiquetas();
    };
}

// --- Apuntar algo ----------------------------------------------------------

document.getElementById('tab-nueva')?.addEventListener('submit', async function (e) {
    e.preventDefault();
    const texto = document.getElementById('tn-texto');
    const etiq = document.getElementById('tn-etiquetas');
    const prio = document.getElementById('tn-prioridad');
    if (!texto.value.trim()) return;

    const cuerpo = {
        texto: texto.value.trim(),
        prioridad: prio.value,
        etiquetas: etiq.value.split(',').map(function (s) { return s.trim(); }).filter(Boolean),
    };
    // Los campos se vacían YA, antes de la petición. Si se limpian al volver el
    // POST, lo que escribas mientras tanto se pega a lo anterior y luego
    // desaparece. Apuntar rápido es la gracia del tablero: no puede tener lag.
    texto.value = '';
    // Las etiquetas también: dejarlas puestas aplicaría en silencio las de la
    // tarea anterior a la siguiente, que no tiene nada que ver.
    etiq.value = '';
    texto.focus();   // apuntar una cosa suele venir con la siguiente detrás

    const r = await tabApi('/api/tareas', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(cuerpo),
    });
    if (!r || r.success === false || r.detail) {
        // Si no se guardó, se devuelve lo escrito en vez de tragárselo.
        texto.value = cuerpo.texto;
        etiq.value = cuerpo.etiquetas.join(', ');
        return;
    }
    // Si estabas mirando las hechas, la nueva no aparecería: vuelve a pendientes.
    if (tabSolo === 'hechas') tabModo('pendientes');
    else { await tabCargar(); await tabPintarEtiquetas(); }
});

// Enter envía desde cualquiera de los dos campos. El formulario ya tiene botón
// de submit, así que en teoría sobra — pero apuntar algo y que no pase nada es
// justo el fallo que hace que uno deje de usar el tablero. Explícito y seguro.
['tn-texto', 'tn-etiquetas'].forEach(function (id) {
    document.getElementById(id)?.addEventListener('keydown', function (e) {
        if (e.key !== 'Enter' || e.shiftKey) return;
        e.preventDefault();
        document.getElementById('tab-nueva')?.requestSubmit();
    });
});

// --- Filtros ---------------------------------------------------------------

function tabModo(solo) {
    tabSolo = solo;
    document.querySelectorAll('.tab-modos button').forEach(function (b) {
        b.setAttribute('aria-pressed', String(b.dataset.solo === solo));
    });
    if (tabQ) tabQ.value = '';
    tabCargar();
}

document.querySelectorAll('.tab-modos button').forEach(function (b) {
    b.onclick = function () { tabModo(b.dataset.solo); };
});

// Dos clics para limpiar: el primero pregunta. Es destructivo y no hay deshacer.
let limpiarArmado = null;
document.getElementById('tab-limpiar')?.addEventListener('click', async function () {
    const btn = this;
    if (!limpiarArmado) {
        btn.textContent = '¿Seguro? Borra las hechas';
        limpiarArmado = setTimeout(function () {
            btn.textContent = 'Limpiar hechas';
            limpiarArmado = null;
        }, 4000);
        return;
    }
    clearTimeout(limpiarArmado);
    limpiarArmado = null;
    btn.textContent = 'Limpiar hechas';
    await tabApi('/api/tareas/limpiar', { method: 'POST' });
    await tabCargar();
    await tabPintarEtiquetas();
});

let tecleoTab = null;
tabQ?.addEventListener('input', function () {
    clearTimeout(tecleoTab);
    tecleoTab = setTimeout(function () { tabEtiqueta = ''; tabCargar(); }, 220);
});

// --- Abrir y cerrar --------------------------------------------------------

function tabAbrir(abrir) {
    if (!tabFondo) return;
    tabFondo.hidden = (abrir === false);
    if (abrir !== false) {
        tabCargar();
        tabPintarEtiquetas();
        document.getElementById('tn-texto')?.focus();
    }
}

document.getElementById('btn-tablero')?.addEventListener('click', function () { tabAbrir(true); });
document.getElementById('tab-cerrar')?.addEventListener('click', function () { tabAbrir(false); });
tabFondo?.addEventListener('click', function (e) { if (e.target === tabFondo) tabAbrir(false); });
document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && tabFondo && !tabFondo.hidden) tabAbrir(false);
});

if (typeof COMANDOS !== 'undefined') {
    COMANDOS['/tareas'] = {
        ayuda: 'abre el tablero de tareas',
        run: async function () {
            tabAbrir(true);
            cliPrint('Tablero abierto.', 'cli-ok');
        },
    };
}

tabContador();
