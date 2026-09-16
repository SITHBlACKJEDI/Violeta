/* ==========================================================================
   AVISOS EN EL ESCRITORIO DE WINDOWS
   --------------------------------------------------------------------------
   Alfa, 16 de septiembre de 2026, mientras trabajaba en otro proyecto: hacen
   falta notificaciones del escritorio.

   POR QUE ESTA VIA Y NO UN TOAST DE POWERSHELL

   Violeta corre en un navegador, y la Notification API de Chrome produce avisos
   NATIVOS de Windows: salen en la esquina, entran en el centro de
   notificaciones, y suenan como los de cualquier programa. Cero instalacion,
   cero dependencias, funciona sin internet.

   La alternativa —un toast por PowerShell— hace falta el dia que Violeta tenga
   que avisar CON LA APLICACION CERRADA, y entonces ya no es gratis: BurntToast
   o XML de plantilla, y Violeta corriendo como servicio. Eso es otra tarea y
   otro dia.

   LAS TRES REGLAS, y las tres son de no molestar

   1. NO se avisa de lo que Alfa esta mirando. Si la pestaña esta delante, ya lo
      ve: un aviso encima de lo que estas leyendo es ruido puro. Solo se avisa
      con `document.hidden`.
   2. NO se pide permiso al cargar. Un navegador que pide permiso de
      notificaciones nada mas abrir es lo que hace que todo el mundo le de a
      «bloquear» sin leer. Se pide la primera vez que hay algo REAL que decir.
   3. Un aviso que se repite NO se apila. Doce avisos identicos son cero avisos:
      se aprende a barrerlos sin mirar, y entonces el que importaba tampoco se
      lee. Cada uno lleva su `tag`, y el nuevo sustituye al viejo.
   ========================================================================== */
(function () {
    'use strict';

    const HAY = typeof Notification !== 'undefined';
    const ICONO = '/favicon.ico';

    function permiso() {
        return HAY ? Notification.permission : 'denied';
    }

    /** Pide permiso. Devuelve si se puede avisar. */
    async function pedirPermiso() {
        if (!HAY) return false;
        if (Notification.permission === 'granted') return true;
        if (Notification.permission === 'denied') return false;
        try {
            return (await Notification.requestPermission()) === 'granted';
        } catch (e) {
            return false;
        }
    }

    /**
     * Avisa en el escritorio. `forzar` salta la regla de «solo si esta oculta»,
     * y solo lo usan las alarmas: una alarma que no suena porque estabas
     * mirando la pantalla no es una alarma.
     */
    async function avisar(titulo, cuerpo, opciones) {
        const o = opciones || {};
        if (!HAY) return false;
        // Lo que Alfa esta viendo no se le repite encima.
        if (!o.forzar && !document.hidden) return false;
        if (!(await pedirPermiso())) return false;
        try {
            const n = new Notification(titulo, {
                body: cuerpo || '',
                icon: ICONO,
                // El `tag` es lo que impide que doce avisos iguales se apilen:
                // el nuevo sustituye al anterior con el mismo tag.
                tag: o.tag || 'violeta',
                // Una alarma tiene que quedarse hasta que Alfa la vea. Un aviso
                // de «he terminado» puede desaparecer solo.
                requireInteraction: !!o.insistir,
                silent: !!o.callado,
            });
            n.onclick = function () {
                // Traer la ventana al frente es LO QUE SE ESPERA al pulsar un
                // aviso. Sin esto hay que buscar la pestaña a mano, y entonces
                // el aviso ha costado mas de lo que ahorraba.
                try { window.focus(); } catch (e) { /* algunos navegadores no dejan */ }
                if (o.alPulsar) { try { o.alPulsar(); } catch (e) { /* nunca tumba el aviso */ } }
                n.close();
            };
            if (o.cerrarEn) setTimeout(() => { try { n.close(); } catch (e) {} }, o.cerrarEn);
            return true;
        } catch (e) {
            return false;
        }
    }

    // ── Lo que avisa solo ────────────────────────────────────────────────
    //
    // Estos son los dos casos que Alfa nombro: esta trabajando en otra cosa y
    // quiere enterarse. Todo lo demas sigue dentro de la pestaña.

    document.addEventListener('DOMContentLoaded', function () {
        // El agente, al terminar una tanda. Es el caso que lo justifica: doce
        // pasos son minutos, y nadie se queda mirando.
        document.addEventListener('violeta:agente-fin', function (e) {
            const d = (e && e.detail) || {};
            avisar('Violeta · tanda terminada',
                   `${d.pasos || 0} paso${d.pasos === 1 ? '' : 's'}`
                   + (d.tiempo ? ` · ${d.tiempo}` : ''),
                   { tag: 'agente-fin', cerrarEn: 12000 });
        });

        // Cuando el agente para a pedir permiso. Si Alfa no esta delante, la
        // tanda se queda congelada esperando un clic que nadie va a dar.
        document.addEventListener('violeta:agente-pregunta', function (e) {
            const d = (e && e.detail) || {};
            avisar('Violeta necesita tu permiso',
                   d.que || 'Ha parado a preguntarte algo.',
                   { tag: 'agente-pregunta', insistir: true });
        });
    });

    window.VioletaAvisar = { avisar, pedirPermiso, permiso, hay: HAY };
})();
