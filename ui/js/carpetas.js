/* ==========================================================================
   LAS CARPETAS DE VIOLETA, editables desde Config
   --------------------------------------------------------------------------
   Alfa, 7 de septiembre de 2026, eligiendo la opción C del sandbox: «siempre
   y cuando los directorios mencionados no pasen a ser únicamente dominio de
   Violeta, y haz que eso lo pueda redefinir o modificar... pon una opción para
   definir estas rutas por si más adelante quiero cambiarlas».

   Y el motivo de producto: Marc entró al repositorio ese día. `C:\AI` y
   `C:\DISCOPLUTON` son carpetas de Oscar y estaban escritas dentro de
   `core/filesystem.py`. Ahora la lista es de cada usuario.

   DOS COSAS QUE ESTE PANEL HACE Y NO SE VEN

   1. Avisa en vez de vetar, y avisa CON EL MOTIVO. Añadir `C:\` se puede: es
      tu ordenador. Lo que no es opcional es decir qué significa, y decirlo con
      la frase entera («deja el disco entero dentro, Violeta podría escribir en
      Windows») y no con un signo de exclamación, porque un aviso sin motivo no
      enseña nada y se aprende a ignorar.

   2. No deja quedarse sin ninguna. Sin carpetas, Violeta no puede leer ni su
      propio código y no habría forma de arreglarlo desde dentro. El backend lo
      impide y aquí la última se ve deshabilitada, para que no parezca un
      botón que falla.
   ========================================================================== */
(function () {
    'use strict';

    const modal = document.getElementById('settings-modal');
    if (!modal) return;

    const lista = document.getElementById('cfg-carpetas-lista');
    const intro = document.getElementById('cfg-carpetas-intro');
    const campo = document.getElementById('cfg-carpeta-nueva');
    const btnAnadir = document.getElementById('cfg-btn-anadir');
    const btnReset = document.getElementById('cfg-btn-restablecer');
    const aviso = document.getElementById('cfg-carpeta-aviso');

    const esc = (t) => (typeof escapeHtml === 'function'
        ? escapeHtml(t)
        : String(t ?? '').replace(/[&<>"']/g, (c) => ({
            '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
        })[c]));

    // ---------------------------------------------------------- pestañas
    function verHoja(cual) {
        modal.querySelectorAll('.cfg-tab').forEach(function (b) {
            const suya = b.dataset.cfg === cual;
            b.classList.toggle('activa', suya);
            b.setAttribute('aria-selected', String(suya));
        });
        modal.querySelectorAll('[data-hoja]').forEach(function (h) {
            h.hidden = h.dataset.hoja !== cual;
        });
        if (cual === 'carpetas') cargar();
    }

    modal.querySelectorAll('.cfg-tab').forEach(function (b) {
        b.addEventListener('click', () => verHoja(b.dataset.cfg));
    });

    // ---------------------------------------------------------- la lista
    function decirAviso(texto, malo) {
        if (!aviso) return;
        aviso.hidden = !texto;
        aviso.textContent = texto || '';
        aviso.className = 'cfg-nota' + (malo ? ' mal' : texto ? ' ojo' : '');
    }

    async function cargar() {
        if (!lista) return;
        lista.innerHTML = '<div class="cfg-nota">Leyendo…</div>';
        let d;
        try {
            d = await (await fetch('/api/carpetas')).json();
        } catch (e) {
            lista.innerHTML = '<div class="cfg-nota mal">No se pudo leer la lista.</div>';
            return;
        }
        if (intro) intro.textContent = d.explicacion || '';
        const cs = d.carpetas || [];
        const ultima = cs.length <= 1;
        lista.innerHTML = cs.map(function (c) {
            return '<div class="cfg-carpeta riesgo-' + esc(c.riesgo || 'bajo') + '">'
                + '<span class="cfg-carpeta__ruta">' + esc(c.ruta) + '</span>'
                + (c.motivo ? '<span class="cfg-carpeta__ojo">' + esc(c.motivo) + '</span>' : '')
                + '<button class="cfg-carpeta__x" data-quitar="' + esc(c.ruta) + '"'
                + (ultima ? ' disabled title="Es la última: Violeta no podría leer'
                          + ' ni su propio código. Añade otra antes de quitar esta."'
                          : ' title="Quitar esta carpeta"')
                + '>✕</button>'
                + '</div>';
        }).join('') || '<div class="cfg-nota mal">No hay ninguna.</div>';

        lista.querySelectorAll('[data-quitar]').forEach(function (b) {
            b.addEventListener('click', () => cambiar({ quitar: b.dataset.quitar }));
        });
        decirAviso(d.por_defecto
            ? 'Estas son las calculadas para tu usuario. Nadie las ha cambiado.'
            : '', false);
    }

    async function cambiar(cuerpo) {
        try {
            const resp = await fetch('/api/carpetas', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(cuerpo),
            });
            const r = await resp.json();
            // El endpoint levanta un 400 con {detail} cuando no vale. Mirar
            // solo `success` daría por bueno un cambio que no ocurrió.
            if (!resp.ok) { decirAviso(String(r.detail || resp.status), true); return; }
            await cargar();
            if (r.aviso) decirAviso(r.aviso, false);
            if ((r.descartadas || []).length) {
                decirAviso(r.descartadas.map(d => d.ruta + ': ' + d.motivo).join(' · '), true);
            }
            // El explorador saca sus raíces de esta misma lista.
            if (window.Archivos) window.Archivos.reiniciar();
        } catch (e) {
            decirAviso('No se pudo guardar: ' + e, true);
        }
    }

    function anadir() {
        const v = (campo?.value || '').trim();
        if (!v) { campo?.focus(); return; }
        cambiar({ anadir: v }).then(() => { if (campo) campo.value = ''; });
    }

    btnAnadir?.addEventListener('click', anadir);
    campo?.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') { e.preventDefault(); anadir(); }
    });
    btnReset?.addEventListener('click', () => cambiar({ restablecer: true }));

    // Al abrir Config se vuelve a Identidad: es donde estaba antes todo, y
    // abrir siempre en la última pestaña usada sorprende.
    document.getElementById('btn-settings')?.addEventListener('click', () => verHoja('identidad'));

    window.Carpetas = { cargar, verHoja };
})();
