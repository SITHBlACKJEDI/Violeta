/* ==========================================================================
   CEREBRO · el segundo cerebro de Violeta, visto desde el centro (v0.1, lectura)
   --------------------------------------------------------------------------
   Alfa, 17 de septiembre de 2026: el botón CEREBRO debajo de Memoria, abriendo
   un panel entero. Directiva de Korian §23.

   v0.1 SOLO LEE. Enseña lo que core/cerebro_wiki tiene en disco: qué cerebros
   hay, cuántos documentos han entrado, cuántas páginas hay escritas, qué está
   pendiente, y el índice —que es lo único que entra en el prompt—. Escribir
   páginas es el paso 3 del cerebro, y llegará por el agente, no por aquí.

   NADA SE INVENTA: cada número sale de /api/cerebro_wiki, que cuenta archivos.
   ========================================================================== */
(function () {
    'use strict';

    const $ = (id) => document.getElementById(id);
    const esc = (t) => String(t ?? '').replace(/[&<>"']/g, (c) => ({
        '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    })[c]);

    async function pintar() {
        const cuerpo = $('cw-cuerpo');
        if (!cuerpo) return;
        const titulo = $('cw-titulo');
        if (titulo) titulo.textContent = 'cerebros';
        let d;
        try { d = await (await fetch('/api/cerebro_wiki')).json(); }
        catch (e) { cuerpo.innerHTML = '<p class="cfg-nota malo">No pude leer el cerebro.</p>'; return; }
        const cs = d.cerebros || [];
        const n = $('cw-cuenta');
        if (n) n.textContent = cs.length ? String(cs.reduce((s, c) => s + (c.paginas || 0), 0) || '') : '';
        if (!cs.length) {
            cuerpo.innerHTML = '<p class="cfg-intro">Todavía no hay ningún cerebro. Se crea desde el agente '
                + '(<code>cerebro_ingerir</code>) o desde Python: <code>core.cerebro_wiki.crear("NOMBRE")</code>.</p>';
            return;
        }
        cuerpo.innerHTML = '<div class="cw-lista">' + cs.map((c) =>
            `<button type="button" class="cw-cerebro" data-nombre="${esc(c.cerebro)}">`
            + `<span class="cw-nombre">${esc(c.cerebro)}</span>`
            + `<span class="cw-cifras">${c.documentos} documentos · ${c.paginas} páginas · ${c.pendientes} pendientes</span>`
            + '</button>').join('') + '</div>'
            + '<p class="cfg-nota">Las reglas de cada cerebro están en su <code>VIOLETA.md</code>: <code>raw/</code> no se toca, '
            + 'cada afirmación lleva su cita, y todo cambio queda en <code>wiki/log.md</code>.</p>';
        cuerpo.querySelectorAll('.cw-cerebro').forEach((b) =>
            b.addEventListener('click', () => abrir(b.dataset.nombre)));
    }

    async function abrir(nombre) {
        const cuerpo = $('cw-cuerpo');
        if (!cuerpo) return;
        let d;
        try { d = await (await fetch('/api/cerebro_wiki/' + encodeURIComponent(nombre))).json(); }
        catch (e) { cuerpo.innerHTML = '<p class="cfg-nota malo">No pude abrir ' + esc(nombre) + '.</p>'; return; }
        if (!d.success) { cuerpo.innerHTML = '<p class="cfg-nota malo">' + esc(d.error || 'No existe.') + '</p>'; return; }
        const titulo = $('cw-titulo');
        if (titulo) titulo.textContent = nombre;
        const pend = (d.pendientes || []).slice(0, 25);
        cuerpo.innerHTML =
            '<div class="cw-cab-cerebro"><button type="button" class="cfg-btn-suave" id="cw-volver">← cerebros</button>'
            + `<span class="cw-cifras">${d.documentos} documentos · ${d.paginas} páginas · ${(d.pendientes || []).length} pendientes</span>`
            + `<code class="cw-ruta">${esc(d.ruta || '')}</code></div>`
            + '<div class="cw-dos">'
            + '<section><h3 class="dv-h">Índice — lo que entra en el prompt</h3>'
            + `<pre class="cw-indice">${esc(d.indice || '(vacío)')}</pre></section>`
            + '<section><h3 class="dv-h">Pendientes — títulos con texto y sin página</h3>'
            + (pend.length
                ? '<ol class="cw-pendientes">' + pend.map((p) =>
                    `<li><b>${esc(p.titulo)}</b> <span class="cw-cifras">· ${p.en} doc · ${p.trozos} trozos</span></li>`).join('') + '</ol>'
                : '<p class="cfg-nota">nada pendiente</p>')
            + '<p class="cfg-nota">La cola dice qué existe y qué falta; no dice qué merece una página. '
            + 'Eso lo decide el modelo al escribir (paso 3 del cerebro).</p></section>'
            + '</div>';
        $('cw-volver')?.addEventListener('click', pintar);
    }

    document.addEventListener('DOMContentLoaded', function () {
        // La cuenta del botón izquierdo sin abrir la vista.
        fetch('/api/cerebro_wiki').then((r) => r.json()).then((d) => {
            const cs = d.cerebros || [];
            const n = $('cw-cuenta');
            const total = cs.reduce((s, c) => s + (c.paginas || 0), 0);
            if (n) n.textContent = total ? String(total) : '';
            // El botón del panel izquierdo dice de un vistazo qué hay dentro.
            const boton = $('btn-cerebro');
            if (boton) {
                boton.title = cs.length
                    ? `${cs.length} cerebro(s) · ${total} página(s) escritas`
                    : 'Cerebro · todavía no hay ninguno';
            }
        }).catch(() => {});
    });

    window.CerebroVista = { pintar, abrir };
})();
