/* ==========================================================================
   DIMENSIÓN V · la corrida autónoma acotada, vista desde el centro
   --------------------------------------------------------------------------
   Alfa, 17 de septiembre de 2026: «un área de visualización para ver paneles
   enteros al presionar los botones». Directiva de Korian §3-§6: objetivo,
   listón, workspace, modelo, límites, INICIAR con confirmación, Live Run,
   evidencia, informe, y CERRAR × que vuelve al chat.

   EL BANCO DE TRABAJO SE ENTIENDE SIN LEER UNA TRANSCRIPCIÓN (Operiva, §12):
   objetivo, listón, tarea actual, estado de cada tarea, el MAYOR HUECO ACTUAL
   —el último diagnóstico— y dónde está la evidencia. Nada de aquí lo calcula
   el navegador: todo sale de /api/gauntlet, que lee la carpeta de la corrida.

   INICIAR PIDE CONFIRMACIÓN. El nivel «gauntlet» es autonomía total dentro del
   workspace; que empiece por un clic accidental sería lo contrario del freno.
   ========================================================================== */
(function () {
    'use strict';

    const LATIDO = 5000;            // cada cuánto se pregunta por una corrida viva
    let siguiendo = null;           // id de la corrida que se está mirando
    let temporizador = null;

    const $ = (id) => document.getElementById(id);
    const esc = (t) => String(t ?? '').replace(/[&<>"']/g, (c) => ({
        '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    })[c]);

    function decir(texto, malo) {
        const a = $('dv-aviso');
        if (!a) return;
        a.hidden = !texto;
        a.textContent = texto || '';
        a.classList.toggle('malo', !!malo);
    }

    // ── El selector de modelo: los que hay, no los que recuerde nadie ─────
    async function modelos() {
        const sel = $('dv-modelo');
        if (!sel) return;
        try {
            const [estado, eleccion] = await Promise.all([
                (await fetch('/api/modelos/estado')).json(),
                (await fetch('/api/model-selections')).json(),
            ]);
            const nombres = Object.keys(estado || {});
            sel.innerHTML = nombres.map((n) => `<option value="${esc(n)}">${esc(n)}</option>`).join('');
            const actual = (eleccion || {}).agent_model || (eleccion || {}).chat_model;
            if (actual && nombres.includes(actual)) sel.value = actual;
        } catch (e) { /* sin lista, el servidor pone el de defecto */ }
    }

    // ── Las corridas que hay ────────────────────────────────────────────────
    async function lista() {
        const caja = $('dv-lista');
        if (!caja) return;
        let d;
        try { d = await (await fetch('/api/gauntlet')).json(); } catch (e) { return; }
        const gs = d.gauntlets || [];
        const hayViva = gs.some((g) => g.corriendo);
        const n = $('dv-cuenta');
        if (n) n.textContent = hayViva ? '●' : (gs.length ? String(gs.length) : '');
        // El botón del panel izquierdo se enciende mientras hay una corrida
        // viva: se ve desde el chat sin abrir la vista.
        const boton = $('btn-dimensionv');
        if (boton) {
            boton.classList.toggle('viva', hayViva);
            boton.title = hayViva ? 'Hay una corrida en marcha' : 'Dimensión V · corridas autónomas acotadas';
        }
        if (!gs.length) { caja.innerHTML = '<span class="reloj-vacio">ninguna todavía</span>'; return; }
        caja.innerHTML = gs.slice().reverse().map((g) =>
            `<button type="button" class="dv-corrida${g.corriendo ? ' viva' : ''}" data-id="${esc(g.id)}">`
            + `<span class="dv-id">${esc(g.id)}</span>`
            + `<span class="dv-obj">${esc(g.objetivo || '')}</span>`
            + `<span class="dv-n">${g.verificadas}/${g.tareas}${g.corriendo ? ' · corriendo' : ''}</span>`
            + '</button>').join('');
        caja.querySelectorAll('.dv-corrida').forEach((b) =>
            b.addEventListener('click', () => seguir(b.dataset.id)));
    }

    // ── El banco de trabajo de UNA corrida ──────────────────────────────────
    function pintarLive(e) {
        const live = $('dv-live');
        if (!live) return;
        live.hidden = false;
        const m = e.manifiesto || {};
        const ts = e.tareas || [];
        const actual = ts.find((t) => t.estado === 'en_curso' || t.estado === 'verificando');
        const ultimaFallida = ts.slice().reverse().find((t) => t.fallo);
        const r = e.resultado || {};
        const cab = $('dv-estado-cab');
        if (cab) cab.textContent = e.corriendo ? 'corriendo · ' + e.id : (e.resultado ? 'terminada · ' + e.id : e.id);

        const filas = ts.map((t) => {
            const cls = t.estado === 'verificada' ? 'ok' : (t.estado === 'abandonada' ? 'mal'
                      : (t.estado === 'en_curso' || t.estado === 'verificando') ? 'viva' : '');
            return `<tr class="${cls}"><td>${esc(t.id)}</td><td>${esc(t.estado)}</td>`
                 + `<td>${esc(t.objetivo)}</td><td>${t.intento}</td><td>${t.pasos}</td>`
                 + `<td>${t.checkpoint ? '<code>' + esc(t.checkpoint) + '</code>' : ''}</td></tr>`;
        }).join('');

        live.innerHTML =
            `<h3 class="dv-h">${esc(e.id)} · ${e.corriendo ? '<span class="dv-viva">● corriendo</span>' : 'terminada'}</h3>`
            + `<div class="dv-grid">`
            + `<div><span class="dv-k">Objetivo</span><div>${esc(m.objetivo || '')}</div></div>`
            + `<div><span class="dv-k">Listón</span><div>${esc(m.liston || '')}</div></div>`
            + `<div><span class="dv-k">Modelo</span><div>${esc(m.modelo || '')} · ${m.duracion_min || '?'} min · ${m.max_intentos_por_tarea || '?'} intentos</div></div>`
            + `<div><span class="dv-k">Workspace</span><div><code>${esc(m.workspace || '')}</code></div></div>`
            + `<div><span class="dv-k">Tarea actual</span><div>${actual ? esc(actual.id + ' · ' + actual.objetivo + ' · intento ' + actual.intento) : (e.corriendo ? 'planificando…' : '—')}</div></div>`
            + `<div><span class="dv-k">Mayor hueco actual</span><div>${ultimaFallida ? esc(ultimaFallida.id + ': ' + String(ultimaFallida.fallo).split('\n')[0]) : 'ninguno registrado'}</div></div>`
            + `</div>`
            + (r.tareas !== undefined
                ? `<p class="dv-resumen">${r.verificadas} verificadas · ${r.fallidas} fallidas · ${r.abandonadas} abandonadas de ${r.tareas} · VTCR ${(r.vtcr * 100).toFixed(0)}% · ${Math.round((r.duracion_s || 0) / 60)} min${r.parado ? ' · parada' : ''}</p>`
                : '')
            + `<table class="dv-tabla"><thead><tr><th>id</th><th>estado</th><th>tarea</th><th>int.</th><th>pasos</th><th>checkpoint</th></tr></thead><tbody>${filas || '<tr><td colspan="6">sin tareas todavía</td></tr>'}</tbody></table>`
            + `<p class="cfg-nota">Evidencia y registro: <code>${esc((m.workspace || '') + '\\evidencia\\')}</code> · <code>registro.md</code> · <code>informe.md</code></p>`;

        const parar = $('dv-parar');
        if (parar) parar.hidden = !e.corriendo;
    }

    async function seguir(id) {
        siguiendo = id;
        clearTimeout(temporizador);
        let e;
        try { e = await (await fetch('/api/gauntlet/' + encodeURIComponent(id))).json(); }
        catch (err) { decir('No pude leer la corrida ' + id, true); return; }
        if (!e.existe) { decir('No hay una corrida ' + id, true); return; }
        pintarLive(e);
        if (e.corriendo) temporizador = setTimeout(() => seguir(id), LATIDO);
        else lista();
    }

    // ── Iniciar y parar ─────────────────────────────────────────────────────
    async function iniciar() {
        const objetivo = ($('dv-objetivo')?.value || '').trim();
        const liston = ($('dv-liston')?.value || '').trim();
        const minutos = parseInt($('dv-minutos')?.value || '30', 10);
        const maxTareas = parseInt($('dv-max-tareas')?.value || '8', 10);
        const modelo = $('dv-modelo')?.value || '';
        if (!objetivo || !liston) { decir('Hacen falta el objetivo y el listón.', true); return; }
        // La confirmación es el freno antes del freno: autonomía total dentro
        // del workspace no puede empezar por un clic que se fue.
        const ok = confirm(`Violeta va a trabajar SOLA durante ${minutos} minutos en una carpeta nueva de C:\\AI\\GAUNTLETS, con ${modelo || 'el modelo por defecto'}.\n\nObjetivo: ${objetivo}\nListón: ${liston}\n\n¿Iniciar el Gauntlet?`);
        if (!ok) return;
        decir('Arrancando…', false);
        try {
            const resp = await fetch('/api/gauntlet', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ objetivo, liston, duracion_min: minutos, max_tareas: maxTareas,
                                       modelo: modelo || null }),
            });
            const r = await resp.json();
            if (!resp.ok) { decir(String(r.detail || resp.status), true); return; }
            decir(`Gauntlet ${r.id} en marcha · ${r.workspace}`, false);
            if (window.Avisos) Avisos.poner(`Gauntlet ${r.id} en marcha`, 'info', 'Dimensión V', 'dv-' + r.id);
            await lista();
            seguir(r.id);
        } catch (e) { decir('No se pudo arrancar: ' + e, true); }
    }

    async function parar() {
        if (!siguiendo) return;
        try {
            const r = await (await fetch('/api/gauntlet/' + encodeURIComponent(siguiendo) + '/parar', { method: 'POST' })).json();
            decir(r.success ? 'Parada pedida: termina la tarea en curso y se detiene.' : 'Esa corrida no está corriendo.', !r.success);
        } catch (e) { decir('No pude pedir la parada: ' + e, true); }
    }

    // ── Pintar al entrar ────────────────────────────────────────────────────
    async function pintar() {
        await Promise.all([modelos(), lista()]);
        if (siguiendo) seguir(siguiendo);
    }

    document.addEventListener('DOMContentLoaded', function () {
        $('dv-iniciar')?.addEventListener('click', iniciar);
        $('dv-parar')?.addEventListener('click', parar);
        // La cuenta del botón izquierdo, sin abrir la vista: si hay una
        // corrida viva se ve el punto desde el chat.
        lista();
    });

    window.DimensionV = { pintar, seguir, lista };
})();
