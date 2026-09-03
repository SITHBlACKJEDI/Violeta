// ==========================================================================
// LA FRANJA DE AVISOS
//
// El sitio más visible de la aplicación: encima de donde Alfa escribe. No es
// un letrero, es un buzón — de la aplicación y de la propia Violeta.
//
// POR QUÉ LA X NO CERRABA. La primera versión guardaba el TEXTO del aviso
// callado para saber cuál silenciar. El texto llevaba dentro los GB libres,
// que cambian cada poco (4,2 · 3,5 · 3,2 en las capturas de Alfa). Cada
// cambio lo hacía reaparecer a los veinte segundos, así que daba a la X, se
// iba, y volvía. Su conclusión —que el botón no servía— era la razonable.
//
// Ahora cada aviso tiene IDENTIDAD, y la X calla ese identificador en el
// servidor. Cambie lo que cambie su texto, sigue callado.
// ==========================================================================

(function franjaDeAvisos() {
    const caja = document.getElementById('avisos');
    if (!caja) return;

    const ICONOS = {
        info: '<path d="M12 16v-4M12 8h.01"/><circle cx="12" cy="12" r="10"/>',
        aviso: '<path d="M12 9v4M12 17h.01M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/>',
        alerta: '<circle cx="12" cy="12" r="10"/><path d="M12 8v5M12 16h.01"/>',
        violeta: '<path d="M12 3a4 4 0 0 0-4 4v1a3 3 0 0 0 0 6v1a4 4 0 0 0 8 0v-1a3 3 0 0 0 0-6V7a4 4 0 0 0-4-4z"/>',
    };

    let pintados = '';

    function pintar(avisos) {
        // Solo se repinta si CAMBIA algo. Repintar cada cinco segundos
        // reiniciaría la animación de entrada y haría parpadear la franja
        // entera mientras Alfa la lee.
        const huella = JSON.stringify(avisos.map(a => [a.id, a.texto]));
        if (huella === pintados) return;
        pintados = huella;

        caja.innerHTML = '';
        caja.hidden = avisos.length === 0;

        avisos.forEach(a => {
            const el = document.createElement('div');
            el.className = 'aviso aviso--' + (a.tipo || 'violeta');
            el.dataset.id = a.id;

            const ico = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
            ico.setAttribute('viewBox', '0 0 24 24');
            ico.setAttribute('fill', 'none');
            ico.setAttribute('stroke', 'currentColor');
            ico.setAttribute('stroke-width', '2');
            ico.innerHTML = ICONOS[a.tipo] || ICONOS.violeta;
            el.appendChild(ico);

            const cuerpo = document.createElement('div');
            cuerpo.className = 'aviso-cuerpo';
            if (a.titulo) {
                const t = document.createElement('b');
                t.textContent = a.titulo;
                cuerpo.appendChild(t);
            }
            // textContent, no innerHTML: el texto puede venir del modelo.
            const p = document.createElement('span');
            p.textContent = a.texto;
            cuerpo.appendChild(p);
            el.appendChild(cuerpo);

            const x = document.createElement('button');
            x.className = 'aviso-cerrar';
            x.type = 'button';
            x.title = 'Cerrar este aviso';
            x.setAttribute('aria-label', 'Cerrar: ' + (a.titulo || a.texto).slice(0, 40));
            x.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M18 6L6 18M6 6l12 12"/></svg>';
            x.addEventListener('click', async () => {
                // Se quita de la pantalla YA, sin esperar al servidor: la X
                // tiene que responder al dedo, no a la red.
                el.remove();
                pintados = '';
                caja.hidden = caja.children.length === 0;
                try { await fetch('/api/avisos/' + encodeURIComponent(a.id), { method: 'DELETE' }); }
                catch (e) {}
            });
            el.appendChild(x);
            caja.appendChild(el);
        });
    }

    async function mirar() {
        try {
            const d = await (await fetch('/api/avisos')).json();
            pintar(d.avisos || []);
        } catch (e) {}
    }

    mirar();
    setInterval(mirar, 8000);

    // Para que el resto de la aplicación pueda avisar sin pasar por el
    // servidor: `Avisos.poner('he terminado', 'violeta')`.
    window.Avisos = {
        refrescar: mirar,
        async poner(texto, tipo = 'info', titulo = '', id = '') {
            try {
                await fetch('/api/avisos', {
                    method: 'POST', headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ texto, tipo, titulo, id }),
                });
                pintados = '';
                mirar();
            } catch (e) {}
        },
    };
})();
