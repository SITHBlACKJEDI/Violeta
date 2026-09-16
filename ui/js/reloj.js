/* ==========================================================================
   RELOJ, CRONOMETRO Y ALARMAS
   --------------------------------------------------------------------------
   Alfa, 16 de septiembre de 2026.

   SON TRES COSAS DISTINTAS Y NO CONVIENE MEZCLARLAS

   El RELOJ es la hora del sistema. El navegador ya la sabe: no hace falta
   preguntarle a nadie.

   El CRONOMETRO cuenta hacia arriba mientras Alfa mira. Si cierra la pestaña
   se acabo la medicion de todas formas, asi que vive aqui y no en disco.

   Las ALARMAS son otra cosa: se ponen ahora para que suenen luego. Si vivieran
   solo aqui, cerrar la pestaña las borraria — y una alarma que se pierde al
   cerrar una ventana no es una alarma, es un recordatorio que hay que
   recordar. Por eso viven en el servidor, y aqui solo se PREGUNTA si ha
   vencido alguna.

   POR QUE PREGUNTA EL NAVEGADOR Y NO AVISA EL SERVIDOR: el servidor no puede
   levantar un toast de Windows sin dependencias. El navegador si. La
   consecuencia buena es que una alarma que vence con Violeta cerrada NO SE
   PIERDE: se queda vencida y salta al abrir. Tarde, pero salta — que es mas de
   lo que hace un setTimeout.
   ========================================================================== */
(function () {
    'use strict';

    const LATIDO = 15000;      // cada cuanto se pregunta por las vencidas
    let cronoDesde = null;
    let cronoParado = 0;

    // ── El reloj ─────────────────────────────────────────────────────────

    function dosDigitos(n) { return String(n).padStart(2, '0'); }

    function horaAhora() {
        const d = new Date();
        return dosDigitos(d.getHours()) + ':' + dosDigitos(d.getMinutes());
    }

    function pintarReloj() {
        const el = document.getElementById('reloj-hora');
        if (el) el.textContent = horaAhora();
    }

    // ── El cronometro ────────────────────────────────────────────────────

    function cronoTexto(ms) {
        const s = Math.floor(ms / 1000);
        const m = Math.floor(s / 60);
        if (m < 60) return m + ':' + dosDigitos(s % 60);
        return Math.floor(m / 60) + ':' + dosDigitos(m % 60) + ':' + dosDigitos(s % 60);
    }

    function pintarCrono() {
        const el = document.getElementById('crono-valor');
        if (!el) return;
        const ms = cronoDesde ? (Date.now() - cronoDesde + cronoParado) : cronoParado;
        el.textContent = cronoTexto(ms);
    }

    function cronoArrancar() {
        if (cronoDesde) return;
        cronoDesde = Date.now();
    }

    function cronoParar() {
        if (!cronoDesde) return;
        cronoParado += Date.now() - cronoDesde;
        cronoDesde = null;
    }

    function cronoCero() {
        cronoDesde = null;
        cronoParado = 0;
        pintarCrono();
    }

    // ── Las alarmas ──────────────────────────────────────────────────────

    async function mirarVencidas() {
        let d;
        try {
            d = await (await fetch('/api/alarmas/vencidas')).json();
        } catch (e) { return; }
        for (const a of (d.vencidas || [])) {
            // `forzar` y `insistir`: una alarma que no suena porque estabas
            // mirando la pantalla no es una alarma, y una que se cierra sola
            // antes de que vuelvas tampoco.
            if (window.VioletaAvisar) {
                VioletaAvisar.avisar('⏰ ' + a.texto,
                    a.tarde_horas > 0.05
                        ? `Era para hace ${Math.round(a.tarde_horas * 60)} min`
                        : 'Es la hora',
                    { tag: 'alarma-' + a.id, forzar: true, insistir: true });
            }
            // Y tambien dentro de la aplicacion: si Alfa la tiene delante, el
            // aviso del escritorio puede no verse.
            if (window.Avisos) {
                Avisos.poner('⏰ ' + a.texto, 'alerta', 'Alarma', 'alarma-' + a.id);
            }
        }
        pintarAlarmas();
    }

    async function pintarAlarmas() {
        const lista = document.getElementById('alarmas-lista');
        if (!lista) return;
        let d;
        try {
            d = await (await fetch('/api/alarmas')).json();
        } catch (e) { return; }
        const alarmas = d.alarmas || [];
        if (!alarmas.length) {
            lista.innerHTML = '<span class="reloj-vacio">ninguna</span>';
            return;
        }
        lista.innerHTML = alarmas.map(function (a) {
            const v = new Date(a.vence);
            const cuando = dosDigitos(v.getHours()) + ':' + dosDigitos(v.getMinutes());
            return '<div class="alarma"><span class="alarma-h">' + cuando + '</span>'
                + '<span class="alarma-t">' + String(a.texto).replace(/[<>&]/g, '') + '</span>'
                + '<button type="button" class="alarma-x" data-id="' + a.id
                + '" title="Quitar">×</button></div>';
        }).join('');
        lista.querySelectorAll('.alarma-x').forEach(function (b) {
            b.addEventListener('click', async function () {
                await fetch('/api/alarmas/' + b.dataset.id, { method: 'DELETE' });
                pintarAlarmas();
            });
        });
    }

    async function poner(texto) {
        if (!texto || !texto.trim()) return;
        const r = await fetch('/api/alarmas', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ texto: texto.trim() }),
        });
        if (!r.ok) {
            const e = await r.json().catch(() => ({}));
            if (window.Avisos) Avisos.poner(e.detail || 'No pude poner la alarma',
                                            'aviso', 'Alarma', 'alarma-error');
            return;
        }
        // Pedir permiso AQUI y no al cargar: es el primer momento en que hay
        // algo real que avisar, y pedirlo al abrir es lo que hace que todo el
        // mundo pulse «bloquear» sin leer.
        if (window.VioletaAvisar) VioletaAvisar.pedirPermiso();
        pintarAlarmas();
    }

    // ── Arranque ─────────────────────────────────────────────────────────

    document.addEventListener('DOMContentLoaded', function () {
        pintarReloj();
        pintarCrono();
        pintarAlarmas();
        setInterval(pintarReloj, 10000);
        setInterval(pintarCrono, 200);
        setInterval(mirarVencidas, LATIDO);
        mirarVencidas();

        document.getElementById('crono-play')?.addEventListener('click', function () {
            if (cronoDesde) { cronoParar(); this.textContent = '▶'; }
            else { cronoArrancar(); this.textContent = '❚❚'; }
        });
        document.getElementById('crono-cero')?.addEventListener('click', function () {
            cronoCero();
            const p = document.getElementById('crono-play');
            if (p) p.textContent = '▶';
        });
        const caja = document.getElementById('alarma-nueva');
        caja?.addEventListener('keydown', function (e) {
            if (e.key !== 'Enter') return;
            poner(caja.value);
            caja.value = '';
        });
    });

    window.VioletaReloj = { poner, pintarAlarmas, mirarVencidas };
})();
