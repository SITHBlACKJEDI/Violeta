// ==========================================================================
// PIELES, PANELES Y HABILIDADES
//
// Las tres cosas que Alfa pidió la noche del 2 de septiembre, y van juntas
// porque comparten la misma idea: LO QUE VE EL USUARIO ES SUYO. La piel, dónde
// está cada panel, y qué procedimientos sabe Violeta.
//
// Todo se guarda en el navegador y todo tiene vuelta atrás. Un ajuste sin
// "volver a como estaba" no es personalización: es una trampa.
// ==========================================================================

(function pielesYPaneles() {
    const G = id => document.getElementById(id);

    // ─── PIELES ──────────────────────────────────────────────────────────
    // El orden importa: las cinco primeras son las de andar por casa, las
    // cinco últimas las que Alfa pidió "para ingenieros muy avanzados".
    const PIELES = [
        // LA PRIMERA ES LA DE LA CASA. Alfa, 21 de septiembre: azul eléctrico
        // y blanco neón, «que el usuario se sienta en una nave espacial».
        // Va delante porque es la cara con la que Violeta se presenta, y por
        // eso mismo es la que un comprador ve al abrirla.
        { id: 'violeta', nombre: 'Violeta', lema: 'La de la casa',
          para: 'Azul eléctrico y blanco neón. Luz en los cantos.' },
        { id: 'neon', nombre: 'Neón', lema: 'La de siempre',
          para: 'Rosa y cian sobre negro. Con carácter.' },
        { id: 'nocturno', nombre: 'Nocturno', lema: 'La que no descarta nadie',
          para: 'Azul de medianoche, un acento cálido.' },
        { id: 'fosforo', nombre: 'Fósforo', lema: 'Terminal de verdad',
          para: 'Verde sobre negro, sin una curva.' },
        { id: 'estudio', nombre: 'Estudio', lema: 'Papel y filete',
          para: 'Clara y editorial. Mejor de día.' },
        { id: 'tinta', nombre: 'Tinta', lema: 'La que aprueba un jefe',
          para: 'Blanca, azul, cero brillo.' },
        { id: 'matriz', nombre: 'Matriz', lema: 'La lluvia',
          para: 'Verde sobre negro absoluto. Densidad máxima.' },
        { id: 'tron', nombre: 'Tron', lema: 'La rejilla',
          para: 'Cian eléctrico; el ámbar solo avisa.' },
        { id: 'neuromante', nombre: 'Neuromante', lema: 'Consola sucia de los 80',
          para: 'Magenta y ámbar sobre gris carbón.' },
        { id: 'replicante', nombre: 'Replicante', lema: 'Ámbar entre la lluvia',
          para: 'Cálido sobre frío. La de más atmósfera.' },
        { id: 'cero', nombre: 'Cero', lema: 'Ingeniería sin adorno',
          para: 'Gris sobre gris. El color solo significa estado.' },
    ];
    // Quien abre Violeta por primera vez ve la suya. Las once siguen ahí y
    // la elección se guarda: a quien ya tenía otra puesta no se le cambia.
    const PIEL_POR_DEFECTO = 'violeta';

    const recordar = (k, v) => { try { localStorage.setItem('violeta.' + k, v); } catch (e) {} };
    const recordado = (k, x) => { try { return localStorage.getItem('violeta.' + k) ?? x; } catch (e) { return x; } };

    function ponerPiel(id) {
        document.documentElement.setAttribute('data-piel', id);
        recordar('piel', id);
        document.querySelectorAll('.piel-tarjeta').forEach(t =>
            t.setAttribute('aria-pressed', t.dataset.piel === id ? 'true' : 'false'));
    }

    function pintarPieles() {
        const rejilla = G('pieles-rejilla');
        if (!rejilla || rejilla.children.length) return;
        const actual = document.documentElement.getAttribute('data-piel');
        PIELES.forEach(p => {
            const t = document.createElement('button');
            t.type = 'button';
            t.className = 'piel-tarjeta';
            t.dataset.piel = p.id;
            t.setAttribute('aria-pressed', p.id === actual ? 'true' : 'false');
            // La muestra usa las variables de ESA piel, no de la puesta: se ve
            // cómo quedaría antes de elegirla.
            t.innerHTML =
                `<span class="piel-muestra" data-piel="${p.id}">
                   <i class="m-fondo"></i><i class="m-uno"></i><i class="m-dos"></i><i class="m-tres"></i>
                 </span>
                 <span class="piel-nombre">${p.nombre}</span>
                 <span class="piel-lema">${p.lema}</span>
                 <span class="piel-para">${p.para}</span>`;
            t.addEventListener('click', () => ponerPiel(p.id));
            rejilla.appendChild(t);
        });
    }

    // ─── PANELES ─────────────────────────────────────────────────────────
    // Se fueron a ui/js/paneles.js. Aqui vivian porque el boton esta en el
    // mismo pie que el de las pieles, pero no tienen nada que ver: una piel
    // son colores y una disposicion son sitios. Y al crecer —tres columnas
    // que se mueven por separado, y perfiles con nombre— dejo de caber al
    // lado de otra cosa.

    // ─── HABILIDADES ─────────────────────────────────────────────────────
    async function cargarSkills() {
        const lista = G('skills-lista');
        if (!lista) return;
        let d;
        try { d = await (await fetch('/api/habilidades')).json(); }
        catch (e) { lista.innerHTML = '<p class="skills-vacio">No pude leerlas.</p>'; return; }

        const filtro = (G('skills-buscar')?.value || '').toLowerCase();
        const skills = (d.skills || []).filter(s =>
            !filtro || (s.nombre + ' ' + s.descripcion).toLowerCase().includes(filtro));

        if (!skills.length) {
            lista.innerHTML = filtro
                ? '<p class="skills-vacio">Ninguna coincide con eso.</p>'
                : `<p class="skills-vacio">Violeta no tiene habilidades aprendidas
                   todavía. Créale una, o díselo en el chat: <em>«cuando revises
                   código hazlo así… apúntatelo»</em> y se la escribe ella.</p>`;
            return;
        }

        lista.innerHTML = '';
        skills.forEach(s => {
            const el = document.createElement('article');
            el.className = 'skill' + (s.activa ? '' : ' apagada');
            const disp = s.disparadores.length
                ? s.disparadores.map(x => `<code>${x}</code>`).join(' ')
                : '<em>solo si la pides por su nombre</em>';
            el.innerHTML =
                `<header>
                   <b>${s.nombre}</b>
                   <span class="skill-lineas">${s.lineas} líneas</span>
                 </header>
                 <p class="skill-desc">${s.descripcion || '<em>sin descripción</em>'}</p>
                 <p class="skill-disp">Se activa con: ${disp}</p>
                 <details><summary>Ver las instrucciones</summary><pre>${
                    s.instrucciones.replace(/[<>&]/g, c => ({'<':'&lt;','>':'&gt;','&':'&amp;'}[c]))
                 }</pre></details>
                 <footer>
                   <button class="skill-btn" data-accion="encender">${s.activa ? 'Apagar' : 'Encender'}</button>
                   <button class="skill-btn peligro" data-accion="borrar">Borrar</button>
                 </footer>`;
            el.querySelector('[data-accion="encender"]').addEventListener('click', async () => {
                await fetch(`/api/habilidades/${s.nombre}/encender`, {
                    method: 'POST', headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ activa: !s.activa }) });
                cargarSkills();
            });
            el.querySelector('[data-accion="borrar"]').addEventListener('click', async () => {
                // Borrar es irreversible: se pregunta, y se dice qué se pierde.
                if (!confirm(`¿Borrar la habilidad «${s.nombre}»?\n\n${s.descripcion}\n\nVioleta dejará de saber hacerlo así. No se puede deshacer.`)) return;
                await fetch(`/api/habilidades/${s.nombre}`, { method: 'DELETE' });
                cargarSkills();
            });
            lista.appendChild(el);
        });
    }

    function formularioSkill(abrir) {
        const f = G('skill-form');
        if (!f) return;
        f.hidden = !abrir;
        if (abrir) { f.reset(); G('sk-nombre').focus(); }
    }

    // ─── Ventanas ────────────────────────────────────────────────────────
    function abrir(id, alAbrir) {
        const m = G(id);
        if (!m) return;
        m.classList.add('active');
        if (alAbrir) alAbrir();
    }
    const cerrar = id => G(id)?.classList.remove('active');

    function cablear() {
        G('btn-pieles')?.addEventListener('click', () => abrir('pieles-modal', pintarPieles));
        G('btn-close-pieles')?.addEventListener('click', () => cerrar('pieles-modal'));

        G('btn-paneles')?.addEventListener('click', () => abrir('paneles-modal',
            () => window.VioletaPaneles && VioletaPaneles.pintar()));
        G('btn-close-paneles')?.addEventListener('click', () => cerrar('paneles-modal'));
        // El de restaurar lo lleva paneles.js: ahi esta lo que es «de fabrica».

        G('btn-skills')?.addEventListener('click', () => abrir('skills-modal', () => {
            formularioSkill(false);
            cargarSkills();
        }));
        G('btn-close-skills')?.addEventListener('click', () => cerrar('skills-modal'));
        G('skills-buscar')?.addEventListener('input', cargarSkills);
        G('btn-skill-nueva')?.addEventListener('click', () => formularioSkill(true));
        G('btn-skill-cancelar')?.addEventListener('click', () => formularioSkill(false));

        // ── EL SKILLKREATOR ──────────────────────────────────────────────
        // Le pide a Violeta los cuatro campos y los pone en el formulario. NO
        // guarda: el formulario se queda abierto para que Alfa lea lo que
        // escribio antes de aceptarlo. Una habilidad se le inyecta al modelo
        // en cada mensaje que la dispare, asi que guardarla sin mirar seria
        // dejarle editar su propio prompt sin supervision.
        G('btn-sk-generar')?.addEventListener('click', async () => {
            const campo = G('sk-pedir');
            const boton = G('btn-sk-generar');
            const nota = G('sk-nota');
            const pedido = (campo?.value || '').trim();
            if (!pedido) { campo?.focus(); return; }

            // Lo escribe el modelo del AGENTE, que es el lento y el bueno: un
            // minuto largo es normal, y un boton que no dice nada en ese rato
            // parece roto.
            boton.disabled = true;
            boton.textContent = 'Escribiéndola…';
            nota.hidden = false;
            nota.className = 'sk-nota trabajando';
            nota.textContent = 'Está pensándola. Usa el modelo del agente, así '
                             + 'que puede tardar un minuto.';
            try {
                const r = await (await fetch('/api/habilidades/proponer', {
                    method: 'POST', headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ peticion: pedido }),
                })).json();

                if (!r.ok) {
                    nota.className = 'sk-nota mal';
                    nota.textContent = r.error || 'No pudo escribirla.';
                    if (r.dijo) nota.textContent += ' Dijo: «' + r.dijo.slice(0, 120) + '…»';
                    return;
                }
                formularioSkill(true);
                const c = r.campos;
                G('sk-nombre').value = c.nombre;
                G('sk-descripcion').value = c.descripcion;
                G('sk-disparadores').value = c.disparadores;
                G('sk-instrucciones').value = c.instrucciones;
                nota.className = 'sk-nota bien';
                // Se dice lo que hubo que arreglarle: un campo corregido en
                // silencio es un campo que Alfa no revisa.
                nota.textContent = 'Ahí la tienes. Léela y cámbiale lo que quieras '
                    + 'antes de guardar'
                    + (r.avisos && r.avisos.length ? ' — ' + r.avisos.join('; ') : '')
                    + '.';
                G('sk-nombre').focus();
            } catch (e) {
                nota.className = 'sk-nota mal';
                nota.textContent = 'No se pudo pedir: ' + e.message;
            } finally {
                boton.disabled = false;
                boton.textContent = 'Que la escriba';
            }
        });
        G('sk-pedir')?.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') { e.preventDefault(); G('btn-sk-generar')?.click(); }
        });

        G('skill-form')?.addEventListener('submit', async e => {
            e.preventDefault();
            const r = await (await fetch('/api/habilidades', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    nombre: G('sk-nombre').value,
                    descripcion: G('sk-descripcion').value,
                    disparadores: G('sk-disparadores').value,
                    instrucciones: G('sk-instrucciones').value,
                }) })).json();
            if (!r.success) { alert(r.error); return; }
            formularioSkill(false);
            cargarSkills();
        });

        // El banco: mover y cerrar desde su propia cabecera, que es donde se
        // busca cuando estorba.
        const SITIOS = ['derecha', 'izquierda', 'fuera-der', 'fuera-izq', 'abajo'];
        G('banco-mover')?.addEventListener('click', () => {
            if (!window.VioletaPaneles) return;
            const d = VioletaPaneles.puesto();
            const i = SITIOS.indexOf(d.banco);
            VioletaPaneles.aplicar({ ...d, banco: SITIOS[(i + 1) % SITIOS.length] });
        });
        // El cerrar del banco lo lleva promptiador.js: repliega a la
        // pestaña y recuerda dónde estaba para volver ahí.

        document.querySelectorAll('#pieles-modal, #paneles-modal, #skills-modal')
            .forEach(m => m.addEventListener('click', e => {
                if (e.target === m) m.classList.remove('active');
            }));
        document.addEventListener('keydown', e => {
            if (e.key === 'Escape') {
                ['pieles-modal', 'paneles-modal', 'skills-modal'].forEach(cerrar);
            }
        });
    }

    // promptiador.js repliega y despliega el banco; necesita repintar estas
    // opciones para que el botón marcado sea el de verdad.

    ponerPiel(recordado('piel', PIEL_POR_DEFECTO));
    cablear();
    window.violetaPiel = ponerPiel;
})();
