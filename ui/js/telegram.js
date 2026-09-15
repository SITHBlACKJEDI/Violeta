/* ==========================================================================
   TELEGRAM · hablarle a Violeta desde el movil
   --------------------------------------------------------------------------
   Alfa, 15 de septiembre de 2026. La API de bots es HTTPS y nada mas, asi que
   esto no añadio ninguna dependencia: `requests` ya estaba.

   DOS COSAS QUE ESTE ARCHIVO HACE A PROPOSITO

   1. El token se manda y NO se vuelve a pedir. El servidor nunca lo devuelve
      —acabaria en cualquier captura de pantalla de la ventana de Config— asi
      que aqui solo se sabe SI hay uno puesto, no cual es. El campo se deja
      vacio con un aviso de que ya hay uno guardado, en vez de enseñar puntos
      falsos que invitan a borrarlos sin querer.

   2. Los ids desconocidos se enseñan con un boton para autorizarlos. Sin eso,
      Alfa tendria que buscar su propio chat_id por internet: le escribe al
      bot una vez, su id aparece aqui, y lo autoriza de un clic.
   ========================================================================== */
(function () {
    'use strict';

    const $ = (id) => document.getElementById(id);

    function estadoTexto(tg) {
        if (!tg) return '';
        if (tg.escuchando) {
            return `escuchando · ${tg.recibidos} mensaje(s)`
                + (tg.error ? ` · ultimo fallo: ${tg.error}` : '');
        }
        if (!tg.hay_token) return 'sin token todavia';
        if (!tg.permitidos) return 'falta autorizar un chat';
        return 'parado';
    }

    async function pintar() {
        let tg = null;
        try {
            const r = await fetch('/api/canales');
            tg = (await r.json()).canales.find((c) => c.nombre === 'telegram');
        } catch (e) { return; }
        if (!tg) return;

        const est = $('tg-estado');
        if (est) est.textContent = estadoTexto(tg);

        const btn = $('tg-escuchar');
        if (btn) btn.textContent = tg.escuchando ? 'Dejar de escuchar' : 'Empezar a escuchar';

        const tok = $('tg-token');
        if (tok && tg.hay_token && !tok.value) {
            tok.placeholder = 'ya hay uno guardado — escribe otro para cambiarlo';
        }

        // Los que han escrito y no estan autorizados. Aqui es donde Alfa
        // encuentra su propio id sin tener que buscarlo por ahi fuera.
        const desc = $('tg-desconocidos');
        if (desc) {
            if (!tg.desconocidos || !tg.desconocidos.length) {
                desc.hidden = true;
            } else {
                desc.hidden = false;
                desc.innerHTML = 'Han escrito sin estar autorizados: '
                    + tg.desconocidos.map((id) =>
                        `<button type="button" class="est-restaurar tg-aut" data-id="${id}"
                                 style="margin:0 4px 0 0;padding:2px 8px">${id} · autorizar</button>`
                    ).join('');
                desc.querySelectorAll('.tg-aut').forEach((b) => {
                    b.addEventListener('click', () => autorizar(b.dataset.id));
                });
            }
        }
    }

    function idsDelCampo() {
        const v = ($('tg-permitidos') || {}).value || '';
        return v.split(/[,\s]+/).map((x) => x.trim()).filter(Boolean);
    }

    async function guardar(extra) {
        const cuerpo = Object.assign({ permitidos: idsDelCampo() }, extra || {});
        const tok = ($('tg-token') || {}).value || '';
        // Solo se manda si Alfa ha escrito algo: mandar vacio borraria el que
        // ya hay, y el campo SIEMPRE nace vacio porque el token no vuelve.
        if (tok.trim()) cuerpo.token = tok.trim();
        const r = await fetch('/api/canales/telegram', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(cuerpo),
        });
        const d = await r.json();
        if ($('tg-token')) $('tg-token').value = '';
        if ($('tg-permitidos')) $('tg-permitidos').value = (d.permitidos || []).join(', ');
        return d;
    }

    async function autorizar(id) {
        const ids = idsDelCampo();
        if (!ids.includes(String(id))) ids.push(String(id));
        if ($('tg-permitidos')) $('tg-permitidos').value = ids.join(', ');
        await guardar();
        pintar();
    }

    document.addEventListener('DOMContentLoaded', function () {
        if (!$('tg-escuchar')) return;

        $('tg-escuchar').addEventListener('click', async function () {
            const b = this;
            b.disabled = true;
            const antes = b.textContent;
            b.textContent = 'un momento…';
            try {
                await guardar();
                const parando = antes.startsWith('Dejar');
                const r = await fetch('/api/canales/telegram/escuchar', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ activo: !parando }),
                });
                const d = await r.json();
                if (d.error && $('tg-estado')) $('tg-estado').textContent = d.error;
            } catch (e) {
                if ($('tg-estado')) $('tg-estado').textContent = 'no pude hablar con el servidor';
            }
            b.disabled = false;
            pintar();
        });

        // Al guardar la configuracion entera, esto va con ella: si no, Alfa
        // escribe el token, pulsa GUARDAR y no pasa nada.
        $('btn-save-config')?.addEventListener('click', () => guardar().then(pintar));

        pintar();
        // Cada diez segundos mientras Config este abierto: el contador de
        // mensajes y los ids desconocidos cambian solos, por mensajes que
        // llegan de fuera.
        setInterval(function () {
            const m = document.getElementById('settings-modal');
            if (m && m.classList.contains('active')) pintar();
        }, 10000);
    });

    window.VioletaTelegram = { pintar };
})();
