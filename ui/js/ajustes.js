/* ==========================================================================
   CONFIG > MOTOR · cuánto puede pensar Violeta, y las redes de seguridad
   --------------------------------------------------------------------------
   Alfa, 17 de septiembre de 2026: «no quiero limitar el pensamiento y la
   inteligencia del modelo… todo tiene que poder ser personalizable pero que
   sea intuitivo, que tenga instrucciones».

   LO QUE PASÓ ANTES. El techo de razonamiento del chat estaba escrito a fuego
   en 500 tokens. El ensayo de campo midió que TODOS los turnos lo tocaban y
   que al tocarlo se repreguntaba sin pensar. Alfa lo notó: «contesta muy
   básica». Un número que nadie puede cambiar es un límite, no un ajuste.

   LAS EXPLICACIONES VIENEN DEL SERVIDOR (core/ajustes.FICHAS), no están
   escritas aquí: el texto que explica un número tiene que vivir al lado del
   código que lo aplica, o se desincroniza el primer día.

   NADA SE REINICIA SOLO. El presupuesto entra al reiniciar el motor, y eso lo
   decide Alfa: reiniciar aquí tiraría el modelo que tenga cargado a media
   conversación. Se avisa, y se dice cómo.
   ========================================================================== */
(function () {
    'use strict';

    const modal = document.getElementById('settings-modal');
    if (!modal) return;

    const CAMPOS = {
        presupuesto: 'cfg-presupuesto',
        techo_chat: 'cfg-techo-chat',
        techo_agente: 'cfg-techo-agente',
    };
    const aviso = document.getElementById('cfg-ajustes-aviso');
    const btnGuardar = document.getElementById('cfg-ajustes-guardar');
    const btnReset = document.getElementById('cfg-ajustes-restablecer');
    let predeterminados = {};

    function decir(texto, malo) {
        if (!aviso) return;
        aviso.hidden = !texto;
        aviso.textContent = texto || '';
        aviso.classList.toggle('malo', !!malo);
    }

    function sinLimite(n) {
        return Number(n) === 0 ? ' (0 = sin límite)' : '';
    }

    function pintar(d) {
        predeterminados = d.predeterminados || {};
        Object.keys(CAMPOS).forEach(function (clave) {
            const caja = modal.querySelector('.cfg-ajuste[data-ajuste="' + clave + '"]');
            const input = document.getElementById(CAMPOS[clave]);
            if (!caja || !input) return;
            const ficha = (d.fichas || {})[clave] || {};
            const valor = (d.ajustes || {})[clave];
            input.value = valor ?? '';
            caja.querySelector('.cfg-ajuste-nombre').textContent =
                (ficha.nombre || clave) + sinLimite(valor);
            // La explicación, tal como la escribe el servidor. Más el valor
            // inicial, para que se sepa a qué se vuelve con «restablecer».
            caja.querySelector('.cfg-ajuste-explica').textContent =
                (ficha.explica || '')
                + (predeterminados[clave] !== undefined
                    ? ' Valor inicial: ' + predeterminados[clave] + '.'
                    : '');
            caja.classList.toggle('reinicia', !!ficha.reinicia_motor);
        });
    }

    async function cargar() {
        try {
            const d = await (await fetch('/api/ajustes')).json();
            pintar(d);
            decir('', false);
        } catch (e) {
            decir('No pude leer los ajustes: ' + e, true);
        }
    }

    function leerCampos() {
        const cuerpo = {};
        Object.keys(CAMPOS).forEach(function (clave) {
            const input = document.getElementById(CAMPOS[clave]);
            if (!input || input.value === '') return;
            cuerpo[clave] = parseInt(input.value, 10);
        });
        return cuerpo;
    }

    async function mandar(cuerpo) {
        try {
            const resp = await fetch('/api/ajustes', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(cuerpo),
            });
            const r = await resp.json();
            // Un 400 trae {detail} con el motivo. Mirar solo `success`
            // daría por bueno un cambio que no ocurrió.
            if (!resp.ok) { decir(String(r.detail || resp.status), true); return; }
            await cargar();
            let texto = 'Guardado.';
            if (r.hay_que_reiniciar) {
                texto = (r.aviso || 'Guardado.') + ' Recuerda: el presupuesto entra al '
                      + 'reiniciar el motor.';
                if (window.Avisos) {
                    Avisos.poner('El presupuesto de razonar cambió: entra al reiniciar el motor.',
                                 'aviso', 'Motor', 'ajustes-reinicio');
                }
            } else if (r.aviso) {
                texto = r.aviso;
            }
            decir(texto, false);
        } catch (e) {
            decir('No se pudo guardar: ' + e, true);
        }
    }

    btnGuardar?.addEventListener('click', function () {
        const cuerpo = leerCampos();
        if (!Object.keys(cuerpo).length) { decir('No hay nada que guardar.', true); return; }
        mandar(cuerpo);
    });
    btnReset?.addEventListener('click', () => mandar({ restablecer: true }));

    // Enter en cualquiera de los tres números guarda, como en Carpetas.
    Object.values(CAMPOS).forEach(function (id) {
        document.getElementById(id)?.addEventListener('keydown', function (e) {
            if (e.key === 'Enter') { e.preventDefault(); btnGuardar?.click(); }
        });
    });

    // Se carga al abrir la pestaña. Las pestañas las conmuta carpetas.js;
    // aquí solo se escucha el clic en la nuestra.
    modal.querySelectorAll('.cfg-tab').forEach(function (b) {
        b.addEventListener('click', function () {
            if (b.dataset.cfg === 'motor') cargar();
        });
    });

    window.VioletaAjustes = { cargar };
})();
