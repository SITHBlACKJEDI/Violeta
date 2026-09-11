/* ==========================================================================
   COLOCAR LOS PANELES · el orden lo decide Alfa, columna por columna
   --------------------------------------------------------------------------
   Alfa, 11 de septiembre de 2026: «hay que arreglar las funciones del botón
   paneles: aparecen unas opciones de reorganizar los paneles pero dice dónde
   va el chat y reorganiza es el panel derecho. Está bien que me permita
   seleccionar dónde iría el panel derecho, si lo quiero a la derecha o a la
   izquierda, y también que me permita seleccionar dónde va el chat; también
   estaría bien el banco de trabajo, también el panel de historial de chat...
   todo debería poder elegir el usuario dónde ubicarlo o volver a la posición
   original».

   POR QUÉ LA ETIQUETA MENTÍA

   No era un texto mal escrito: era el modelo. Había UN ajuste —«dónde va el
   chat»— para ordenar TRES columnas, y estaba implementado con
   `direction: rtl` sobre toda la aplicación. O sea que no movía el chat:
   invertía las tres de golpe. Por eso Alfa elegía «a la izquierda» y lo que
   veía moverse era el panel derecho. Y «A la derecha» no tenía ninguna regla
   CSS detrás, así que no hacía absolutamente nada.

   EL MODELO NUEVO

   Una lista con el orden de las tres columnas. Cada una se mueve por su
   cuenta, y lo que dice el botón es lo que pasa:

       orden: ['lateral', 'chat', 'violeta']

   El `grid-template-areas` se calcula de esa lista en vez de estar escrito a
   mano. Con tres columnas, siete sitios para el banco y dos interruptores de
   visibilidad salen más de ochenta combinaciones: escribirlas como reglas CSS
   era justo lo que hacía que sólo unas pocas funcionaran.

   LOS PERFILES

   Alfa: «podríamos hacer que el usuario reubique los paneles y las cintas de
   opciones y pueda personalizar un perfil y guardarlo como OrganizacionTrabajo,
   Organizacion2... así el usuario puede ir haciendo perfiles de su interfaz a
   su gusto para diferentes usos, o en caso de que en el mismo computador
   varios usuarios usen la aplicación».

   Se guardan enteros, con nombre, y se cambia entre ellos de un clic. Lo que
   está puesto ahora NO es un perfil hasta que se guarda: así se puede trastear
   sin miedo a estropear el que funciona.
   ========================================================================== */
(function () {
    'use strict';

    const LLAVE = 'violeta.paneles.v2';
    const LLAVE_VIEJA = 'violeta.paneles';

    // Las tres columnas, con el nombre que Alfa usa para cada una.
    const COLUMNAS = [
        { id: 'lateral', nombre: 'Conversaciones y herramientas', area: 'izq' },
        { id: 'chat', nombre: 'El chat', area: 'centro' },
        { id: 'violeta', nombre: 'El panel de Violeta', area: 'der' },
    ];

    const SITIOS = [
        ['izquierda', 'A la izquierda'],
        ['centro', 'En el medio'],
        ['derecha', 'A la derecha'],
    ];

    const BANCO = [
        ['izquierda', 'Pegado al chat, izquierda'],
        ['derecha', 'Pegado al chat, derecha'],
        ['fuera-izq', 'En el borde izquierdo'],
        ['fuera-der', 'En el borde derecho'],
        ['abajo', 'Debajo del chat'],
        ['replegado', 'Replegado en su pestaña'],
        ['oculto', 'Apagado'],
    ];

    const DE_FABRICA = {
        orden: ['lateral', 'chat', 'violeta'],
        banco: 'derecha',
        ver: { lateral: true, violeta: true },
    };

    const G = (id) => document.getElementById(id);
    const clon = (o) => JSON.parse(JSON.stringify(o));

    // ─── Lo guardado ─────────────────────────────────────────────────────
    function todo() {
        let d = {};
        try { d = JSON.parse(localStorage.getItem(LLAVE) || '{}'); } catch (e) {}
        if (!d.puesto) d.puesto = heredar();
        if (!d.perfiles) d.perfiles = {};
        return d;
    }

    // La disposición vieja no se tira: si Alfa ya había colocado sus paneles,
    // perderlo al actualizar sería empezar de cero sin avisar.
    function heredar() {
        let v = {};
        try { v = JSON.parse(localStorage.getItem(LLAVE_VIEJA) || '{}'); } catch (e) {}
        const d = clon(DE_FABRICA);
        if (v.banco) d.banco = v.banco;
        if (typeof v.izq === 'boolean') d.ver.lateral = v.izq;
        if (typeof v.der === 'boolean') d.ver.violeta = v.der;
        // El viejo `chat: 'izquierda'` invertía las tres columnas, así que su
        // equivalente honesto es el orden dado la vuelta.
        if (v.chat === 'izquierda') d.orden = ['violeta', 'chat', 'lateral'];
        return d;
    }

    function puesto() { return todo().puesto; }

    function guardar(d) {
        const t = todo();
        t.puesto = d;
        try { localStorage.setItem(LLAVE, JSON.stringify(t)); } catch (e) {}
    }

    // ─── Aplicarlo a la pantalla ─────────────────────────────────────────
    //
    // `grid-template-areas` calculado, no escrito. El HTML no se mueve: lo
    // único que cambia es en qué celda cae cada panel, que es lo que hace que
    // «volver a como venía» sea de verdad una línea.
    function aplicar(d) {
        const app = document.querySelector('.app');
        if (!app) return;

        const visibles = d.orden.filter(
            (id) => id === 'chat' || d.ver[id] !== false);

        const cel = [];   // nombres de área, en orden
        const anc = [];   // el ancho de cada una

        function meter(area, ancho) { cel.push(area); anc.push(ancho); }

        // El banco fuera va pegado al borde de la ventana, por delante o por
        // detrás de todo lo demás.
        if (d.banco === 'fuera-izq') { meter('bancoizq', 'auto'); meter('rzbanco', 'auto'); }

        visibles.forEach((id, i) => {
            const col = COLUMNAS.find((c) => c.id === id);
            // El banco «pegado al chat» va justo al lado del chat, del lado
            // que se haya pedido, con SU SEPARADOR entre los dos.
            //
            // El separador se me olvido al escribir esto y Alfa lo noto donde
            // mas se usa: «ese panel no se puede ampliar hacia arriba, en el
            // separador del promptiador y banco de trabajo deberia poder pasar
            // el puntero». Medido: el elemento existia, con su `grid-area:
            // rzbanco`, pero esa area no estaba en la rejilla que calculo aqui
            // — asi que el navegador lo dejaba fuera, con CERO pixeles de
            // ancho. Invisible e inagarrable, pero ahi.
            if (id === 'chat' && d.banco === 'izquierda') {
                meter('bancoizq', 'auto'); meter('rzbanco', 'auto');
            }
            // El separador de una columna viaja CON ella, no en un sitio fijo:
            // si el lateral se va a la derecha, su separador se va con él, o
            // se arrastraría desde el lado contrario al que se mueve.
            const sep = id === 'lateral' ? 'rzi' : id === 'violeta' ? 'rzd' : null;
            const alFinal = i === visibles.length - 1;
            if (sep && alFinal) { meter(sep, 'auto'); }
            meter(col.area, id === 'chat' ? '1fr' : 'auto');
            if (sep && !alFinal) { meter(sep, 'auto'); }
            if (id === 'chat' && d.banco === 'derecha') {
                meter('rzbanco', 'auto'); meter('bancoder', 'auto');
            }
        });

        if (d.banco === 'fuera-der') { meter('rzbanco', 'auto'); meter('bancoder', 'auto'); }

        const fila = cel.join(' ');
        app.style.gridTemplateColumns = anc.join(' ');
        if (d.banco === 'abajo') {
            // El banco se lleva una fila entera bajo el chat, con el separador
            // en su propia fila entre los dos: es el que Alfa usa para
            // agrandarlo, y es la posicion que mas usa.
            const sep = cel.map((c) => (c === 'centro' ? 'rzbanco' : c)).join(' ');
            const abajo = cel.map((c) => (c === 'centro' ? 'bancoabajo' : c)).join(' ');
            app.style.gridTemplateRows = '1fr auto auto';
            app.style.gridTemplateAreas = `"${fila}" "${sep}" "${abajo}"`;
        } else {
            app.style.gridTemplateRows = '1fr';
            app.style.gridTemplateAreas = `"${fila}"`;
        }

        // Se siguen poniendo los atributos viejos: hay CSS y JS que los miran
        // (el separador del banco, su pestaña replegada, los estilos del
        // propio banco). Lo que ya NO se usa es `data-chat`, que era el que
        // invertía todo con `direction: rtl`.
        app.dataset.banco = d.banco;
        app.removeAttribute('data-chat');
        app.classList.toggle('sin-izq', d.ver.lateral === false);
        app.classList.toggle('sin-der', d.ver.violeta === false);

        const banco = G('banco');
        if (banco) {
            banco.dataset.sitio = d.banco;
            banco.hidden = (d.banco === 'oculto' || d.banco === 'replegado');
        }
        // La medida buena del banco depende de dónde esté.
        if (window.violetaMedirBanco) window.violetaMedirBanco();

        guardar(d);
        pintar();
    }

    // Mueve una columna al sitio pedido y recoloca las otras dos sin que se
    // pisen: se saca y se vuelve a meter en la posición que toca.
    function mover(id, sitio) {
        const d = puesto();
        const resto = d.orden.filter((x) => x !== id);
        const donde = sitio === 'izquierda' ? 0 : sitio === 'derecha' ? resto.length : 1;
        resto.splice(donde, 0, id);
        aplicar({ ...d, orden: resto });
    }

    function sitioDe(d, id) {
        const i = d.orden.indexOf(id);
        return i === 0 ? 'izquierda' : i === d.orden.length - 1 ? 'derecha' : 'centro';
    }

    // ─── El panel de opciones ────────────────────────────────────────────
    function boton(texto, activo, alPulsar, titulo) {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'opcion';
        b.textContent = texto;
        if (titulo) b.title = titulo;
        b.setAttribute('aria-pressed', activo ? 'true' : 'false');
        b.addEventListener('click', alPulsar);
        return b;
    }

    function pintar() {
        const caja = G('paneles-cuerpo');
        if (!caja) return;
        const d = puesto();
        caja.innerHTML = '';

        // Una columna, una fila de botones. Lo que dice el botón es lo que
        // hace: ese era el problema entero del panel viejo.
        COLUMNAS.forEach((col) => {
            const visible = col.id === 'chat' || d.ver[col.id] !== false;
            const g = document.createElement('div');
            g.className = 'config-group';
            const lab = document.createElement('label');
            lab.textContent = col.nombre;
            g.appendChild(lab);

            const fila = document.createElement('div');
            fila.className = 'opciones-fila';
            SITIOS.forEach(([valor, texto]) => {
                const b = boton(texto, visible && sitioDe(d, col.id) === valor,
                                () => mover(col.id, valor));
                b.disabled = !visible;
                fila.appendChild(b);
            });
            // El chat no se puede apagar: sin él no queda aplicación.
            if (col.id !== 'chat') {
                fila.appendChild(boton(visible ? 'Apagarlo' : 'Encenderlo', false, () => {
                    const n = clon(d);
                    n.ver[col.id] = !visible;
                    aplicar(n);
                }, visible ? 'Dejar de verlo' : 'Volver a verlo'));
            }
            g.appendChild(fila);
            caja.appendChild(g);
        });

        const gb = document.createElement('div');
        gb.className = 'config-group';
        const lb = document.createElement('label');
        lb.textContent = 'El banco de trabajo';
        gb.appendChild(lb);
        const fb = document.createElement('div');
        fb.className = 'opciones-fila';
        BANCO.forEach(([valor, texto]) => {
            fb.appendChild(boton(texto, d.banco === valor,
                                 () => aplicar({ ...puesto(), banco: valor })));
        });
        gb.appendChild(fb);
        caja.appendChild(gb);

        pintarPerfiles(caja);
    }

    // ─── Perfiles ────────────────────────────────────────────────────────
    function pintarPerfiles(caja) {
        const t = todo();
        const nombres = Object.keys(t.perfiles || {});

        const g = document.createElement('div');
        g.className = 'config-group perfiles-grupo';
        const lab = document.createElement('label');
        lab.textContent = 'Tus organizaciones';
        g.appendChild(lab);

        const nota = document.createElement('p');
        nota.className = 'perfiles-nota';
        nota.textContent = nombres.length
            ? 'Pulsa una para ponerla. Lo que tengas ahora no se pierde hasta '
              + 'que la guardes con un nombre.'
            : 'Coloca los paneles como te gusten y guárdalo con un nombre. '
              + 'Puedes tener varias y cambiar de una a otra: una para trabajar, '
              + 'otra para leer, o una por persona si compartís el ordenador.';
        g.appendChild(nota);

        const fila = document.createElement('div');
        fila.className = 'opciones-fila';
        nombres.forEach((n) => {
            const b = boton(n, t.activo === n, () => {
                const x = todo();
                x.activo = n;
                try { localStorage.setItem(LLAVE, JSON.stringify(x)); } catch (e) {}
                aplicar(clon(x.perfiles[n]));
            }, 'Poner esta organización');
            // La X para borrarla, dentro del propio botón: una fila de
            // papeleras al lado ocuparía tanto como los nombres.
            const x = document.createElement('span');
            x.className = 'perfil-borrar';
            x.textContent = '×';
            x.title = 'Borrar «' + n + '»';
            x.addEventListener('click', (e) => {
                e.stopPropagation();
                const y = todo();
                delete y.perfiles[n];
                if (y.activo === n) delete y.activo;
                try { localStorage.setItem(LLAVE, JSON.stringify(y)); } catch (e2) {}
                pintar();
            });
            b.appendChild(x);
            fila.appendChild(b);
        });

        const guardarBtn = document.createElement('button');
        guardarBtn.type = 'button';
        guardarBtn.className = 'opcion opcion-guardar';
        guardarBtn.textContent = '+ Guardar como…';
        guardarBtn.addEventListener('click', () => pedirNombre(fila, guardarBtn));
        fila.appendChild(guardarBtn);

        g.appendChild(fila);
        caja.appendChild(g);
    }

    // Un campo en su sitio, no un `prompt()`. El diálogo del navegador se sale
    // del estilo de la aplicación y en algunos navegadores ni sale.
    function pedirNombre(fila, boton) {
        if (fila.querySelector('.perfil-nombre')) return;
        boton.hidden = true;
        const caja = document.createElement('span');
        caja.className = 'perfil-nombre';
        const inp = document.createElement('input');
        inp.type = 'text';
        inp.maxLength = 24;
        inp.placeholder = 'OrganizacionTrabajo';
        const ok = document.createElement('button');
        ok.type = 'button';
        ok.textContent = 'Guardar';

        function cerrar() { caja.remove(); boton.hidden = false; }
        function confirmar() {
            const n = inp.value.trim();
            if (!n) { cerrar(); return; }
            const t = todo();
            t.perfiles[n] = clon(t.puesto);
            t.activo = n;
            try { localStorage.setItem(LLAVE, JSON.stringify(t)); } catch (e) {}
            pintar();
            if (window.Avisos) {
                Avisos.poner('Guardada la organización «' + n + '». La tienes en '
                             + 'Paneles para volver a ella.', 'violeta', 'Paneles', 'pan');
            }
        }
        ok.addEventListener('click', confirmar);
        inp.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') { e.preventDefault(); confirmar(); }
            if (e.key === 'Escape') { e.preventDefault(); cerrar(); }
        });
        caja.appendChild(inp);
        caja.appendChild(ok);
        fila.appendChild(caja);
        inp.focus();
    }

    // ─── Arranque ────────────────────────────────────────────────────────
    function volverAlPrincipio() {
        aplicar(clon(DE_FABRICA));
        if (window.Avisos) {
            Avisos.poner('Los paneles vuelven a como venían de fábrica. Tus '
                         + 'organizaciones guardadas siguen ahí.',
                         'violeta', 'Paneles', 'pan');
        }
    }

    document.addEventListener('DOMContentLoaded', function () {
        G('btn-restaurar-paneles')?.addEventListener('click', volverAlPrincipio);
        aplicar(puesto());
    });
    // Y ya, por si el script entra después de que la página esté montada.
    if (document.readyState !== 'loading') aplicar(puesto());

    window.VioletaPaneles = { aplicar, puesto, pintar, deFabrica: volverAlPrincipio };
})();
