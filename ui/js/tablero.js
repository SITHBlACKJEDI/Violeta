/* ==========================================================================
   EL TABLERO · lo que va debajo del avatar
   --------------------------------------------------------------------------
   Alfa, 11 de septiembre de 2026: «esa parte del panel derecho debajo del
   avatar debemos mejorarla, eso deberia verse como un tablero de un automovil
   electrico de ultima generacion con leds indicadores, informacion y tablero
   digital... que no solo sea bonito para ver sino que sea de utilidad de
   verdad para los Usuarios».

   De las cinco propuestas le gustaron las cuatro, asi que se hacen las cuatro
   y ELIGE EL USUARIO. Su frase: «deberiamos poder combinarlas o que el Usuario
   pueda escoger el tipo de tablero».

   LA REGLA QUE ORDENA TODO ESTO

   **Ninguna aguja mide algo inventado.** Cada pieza pide su dato a quien lo
   tiene de verdad —`VioletaCuentas` para los tokens, `/api/reposo` para la
   memoria, `/api/cerebro` para la ventana— y si el dato no está, la pieza no
   se pinta. Un velocimetro a cero porque todavia no ha hablado nadie miente
   mas que no tener velocimetro.

   POR QUE LAS PIEZAS ESTAN SUELTAS

   Porque Alfa pidio poder mezclarlas: «si le añade algo que le guste de los
   otros tableros y personalizar su propio tablero». Hoy se eligen los cuatro
   montajes ya hechos; manaña, con las piezas ya separadas, elegir cuales van
   en cual es una lista, no un rediseño.
   ========================================================================== */
(function () {
    'use strict';

    const LLAVE = 'violeta.tablero';
    const TOK_S_LLENO = 33;    // medido: ornith con A-XMP, el techo de esta maquina

    const MONTAJES = [
        { id: 'vitales', nombre: 'Constantes vitales',
          lema: 'Tres cifras, grandes. Se leen de lejos.' },
        { id: 'mandos', nombre: 'Cuadro de mandos',
          lema: 'Aguja de velocidad y depositos.' },
        { id: 'telemetria', nombre: 'Consola de telemetría',
          lema: 'Todo cifras, con la curva de las últimas respuestas.' },
        { id: 'control', nombre: 'Torre de control',
          lema: 'Qué está tocando ahora, no a qué velocidad.' },
        { id: 'cinta', nombre: 'Cinta plegada',
          lema: 'Una línea. Para cuando quieres el avatar grande.' },
    ];

    // Lo que se sabe ahora mismo. Se rellena solo; lo que falte se queda en
    // null y las piezas que dependan de ello no se pintan.
    const dato = {
        tokS: null, prompt: null, salida: null, esperaMs: null,
        ventana: null, ramLibre: null, ramTotal: null,
        modeloChat: null, modeloAgente: null,
        fase: null, faseDesde: 0,
        paso: null, pasos: null, haciendo: null, esperaPermiso: false,
        enCurso: null, revision: null, fallos: null,
        historial: [],   // los ultimos tok/s, para la curva
    };

    let caja = null;
    let tictac = null;

    const G = (id) => document.getElementById(id);
    const num = (n) => Number(n || 0).toLocaleString('es-ES');
    const esc = (t) => String(t == null ? '' : t)
        .replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

    function elegido() {
        try { return localStorage.getItem(LLAVE) || 'vitales'; }
        catch (e) { return 'vitales'; }
    }
    function elegir(id) {
        try { localStorage.setItem(LLAVE, id); } catch (e) {}
        pintar();
    }

    function reloj(ms) {
        if (ms == null) return '';
        if (ms < 1000) return Math.round(ms) + ' ms';
        const s = ms / 1000;
        if (s < 60) return s.toFixed(s < 10 ? 1 : 0).replace('.', ',') + ' s';
        return Math.floor(s / 60) + ' min';
    }

    // ─── Las piezas ──────────────────────────────────────────────────────
    // Cada una devuelve HTML o cadena vacia. La cadena vacia es la que hace
    // que un tablero sin datos no enseñe ceros.

    function anillo(valor, texto, unidad, pct, color, explica) {
        if (valor == null) return '';
        const R = 26, C = 2 * Math.PI * R;
        const off = C * (1 - Math.max(0, Math.min(1, pct)));
        // La lectura al pasar por encima. Alfa: «cuando paso el mouse por
        // encima deberia darme una lectura pequeña en un texto, un cuadrito
        // que aparece cuando paso el puntero por encima de cada uno de los
        // indicadores». Un anillo dice «23%» y no dice de que; el cuadrito es
        // donde cabe el resto sin llenar el panel de letra pequeña.
        const tit = explica ? ' title="' + explica.replace(/"/g, '&quot;') + '"' : '';
        return '<div class="tb-anillo"' + tit + '>'
            + '<svg viewBox="0 0 64 64" aria-hidden="true">'
            + `<circle cx="32" cy="32" r="${R}" fill="none" stroke="var(--border)" stroke-width="5.5"/>`
            + `<circle cx="32" cy="32" r="${R}" fill="none" stroke="${color}" stroke-width="5.5"`
            + ` stroke-linecap="round" transform="rotate(-90 32 32)"`
            + ` stroke-dasharray="${C.toFixed(1)}" stroke-dashoffset="${off.toFixed(1)}"/>`
            + `<text x="32" y="33" text-anchor="middle" class="tb-anillo-n">${esc(texto)}</text>`
            + `<text x="32" y="43" text-anchor="middle" class="tb-anillo-u">${esc(unidad)}</text>`
            + '</svg>'
            + `<span>${esc(valor)}</span></div>`;
    }

    function aguja() {
        if (dato.tokS == null) return '';
        const k = Math.max(0, Math.min(1, dato.tokS / TOK_S_LLENO));
        // Semicirculo de 180 grados, de izquierda a derecha.
        const ang = Math.PI * (1 - k);
        const cx = 110, cy = 92, r = 74;
        const x = cx + Math.cos(ang) * (r - 12);
        const y = cy - Math.sin(ang) * (r - 12);
        const fin = {
            x: cx + Math.cos(ang) * r, y: cy - Math.sin(ang) * r,
        };
        const largo = k > 0.5 ? 1 : 0;
        return '<div class="tb-aguja">'
            + '<svg viewBox="0 0 220 104" aria-hidden="true">'
            + `<path d="M36 92 A${r} ${r} 0 0 1 184 92" fill="none" stroke="var(--border)" stroke-width="8"/>`
            + `<path d="M36 92 A${r} ${r} 0 0 1 ${fin.x.toFixed(1)} ${fin.y.toFixed(1)}"`
            + ` fill="none" stroke="var(--accent-secondary)" stroke-width="8" stroke-linecap="round"`
            + ` data-largo="${largo}"/>`
            + `<line x1="${cx}" y1="${cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}"`
            + ' stroke="#F5A524" stroke-width="2.2" stroke-linecap="round"/>'
            + `<circle cx="${cx}" cy="${cy}" r="4" fill="var(--bg-panel)" stroke="#F5A524" stroke-width="1.5"/>`
            + '</svg>'
            + `<b>${String(dato.tokS).replace('.', ',')}<u>TOK / S</u></b></div>`;
    }

    function barra(nombre, hecho, total, sufijo, clase) {
        if (hecho == null || !total) return '';
        const pct = Math.max(0, Math.min(100, 100 * hecho / total));
        return '<div class="tb-barra-fila">'
            + `<div class="tb-barra-cab"><span>${esc(nombre)}</span>`
            + `<b>${num(hecho)}${sufijo || ''} / ${num(total)}</b></div>`
            + `<div class="tb-barra"><i class="${clase || ''}" style="width:${pct.toFixed(0)}%"></i></div>`
            + '</div>';
    }

    function cifra(nombre, valor, unidad, clase) {
        if (valor == null) return '';
        return `<div><span>${esc(nombre)}</span><b class="${clase || ''}">${esc(valor)}`
            + (unidad ? `<u> ${esc(unidad)}</u>` : '') + '</b></div>';
    }

    function curva() {
        const h = dato.historial;
        if (h.length < 3) return '';
        const max = Math.max.apply(null, h.concat([1]));
        const paso = 260 / (h.length - 1);
        const pts = h.map((v, i) => [i * paso, 30 - (v / max) * 26]);
        const linea = pts.map((p, i) => (i ? 'L' : 'M') + p[0].toFixed(0) + ' ' + p[1].toFixed(1)).join(' ');
        const ultimo = pts[pts.length - 1];
        return '<svg class="tb-curva" viewBox="0 0 260 32" preserveAspectRatio="none" aria-hidden="true">'
            + `<path d="${linea} L260 32 L0 32 Z" class="tb-curva-area"/>`
            + `<path d="${linea}" class="tb-curva-linea"/>`
            + `<circle cx="${ultimo[0].toFixed(0)}" cy="${ultimo[1].toFixed(1)}" r="2.4" class="tb-curva-fin"/>`
            + '</svg>'
            + `<div class="tb-barra-cab"><span>Últimas ${h.length} respuestas</span>`
            + `<b>media ${(h.reduce((a, b) => a + b, 0) / h.length).toFixed(1).replace('.', ',')}</b></div>`;
    }

    function leds() {
        const l = [];
        if (dato.modeloChat) l.push(['on', 'Motor']);
        if (dato.fase) l.push(['v', 'Pensando']);
        const animo = window.VioletaAnimo && VioletaAnimo.actual && VioletaAnimo.actual();
        if (animo && animo.nombre) l.push(['v', animo.nombre]);
        if (dato.ramLibre != null && dato.ramLibre < 6) l.push(['w', 'RAM baja']);
        if (!l.length) return '';
        return '<div class="tb-leds">' + l.map(
            ([c, t]) => `<span class="tb-led ${c}"><i></i>${esc(t)}</span>`).join('') + '</div>';
    }

    function ahora() {
        if (!dato.haciendo && !dato.fase) return '';
        const q = dato.haciendo || (dato.fase === 'esperando' ? 'Leyendo lo que le diste' : 'Escribiendo');
        const t = dato.faseDesde ? reloj(Date.now() - dato.faseDesde) : '';
        const paso = (dato.paso && dato.pasos) ? `paso ${dato.paso} de ${dato.pasos}` : '';
        return '<div class="tb-ahora' + (dato.esperaPermiso ? ' pide' : '') + '">'
            + '<span class="tb-ahora-cab">'
            + (dato.esperaPermiso ? 'Esperando tu permiso' : 'Ahora mismo') + '</span>'
            + `<div class="tb-ahora-q">${esc(q)}</div>`
            + (paso || t ? `<div class="tb-ahora-m">${esc([paso, t].filter(Boolean).join(' · '))}</div>` : '')
            + '</div>';
    }

    function trabajo() {
        if (dato.enCurso == null) return '';
        return '<div class="tb-cifras tres">'
            + cifra('En curso', dato.enCurso, '', dato.enCurso ? 'a' : '')
            + cifra('Revisión', dato.revision, '', dato.revision ? 'c' : '')
            + cifra('Fallos 24 h', dato.fallos, '', dato.fallos ? 'r' : 'g')
            + '</div>';
    }

    function cinta() {
        const t = [];
        if (dato.tokS != null) t.push(`<span class="c">${String(dato.tokS).replace('.', ',')}</span>`);
        if (dato.prompt != null && dato.ventana) {
            t.push(Math.round(100 * dato.prompt / dato.ventana) + ' %');
        }
        if (dato.ramLibre != null) t.push(String(dato.ramLibre).replace('.', ',') + ' GB');
        if (!t.length) return '';
        return '<div class="tb-cinta">' + t.join('<span class="sep">·</span>') + '</div>';
    }

    // ─── Los montajes ────────────────────────────────────────────────────
    const PINTA = {
        vitales() {
            const a = [];
            if (dato.prompt != null && dato.ventana) {
                a.push(anillo('Contexto', Math.round(100 * dato.prompt / dato.ventana), '%',
                              dato.prompt / dato.ventana, 'var(--accent-secondary)',
                              num(dato.prompt) + ' de ' + num(dato.ventana) + ' tokens '
                              + 'ocupados en su ventana.\n'
                              + 'Incluye el prompt de sistema entero, no solo lo '
                              + 'que ves escrito.\n'
                              + 'Cuando se llena, empieza a olvidar el principio '
                              + 'de la conversacion.'));
            }
            if (dato.ramLibre != null) {
                a.push(anillo('Libre', String(dato.ramLibre).replace('.', ','), 'GB',
                              dato.ramTotal ? dato.ramLibre / dato.ramTotal : 0, '#34D399',
                              String(dato.ramLibre).replace('.', ',') + ' GB libres de '
                              + String(dato.ramTotal).replace('.', ',') + '.\n'
                              + 'Es la memoria del sistema, no la de la tarjeta.\n'
                              + 'Por debajo de 6 GB no cabe un modelo grande.'));
            }
            if (dato.tokS != null) {
                a.push(anillo('Ritmo', String(dato.tokS).replace('.', ','), 'TOK/S',
                              dato.tokS / TOK_S_LLENO, '#F5A524',
                              String(dato.tokS).replace('.', ',') + ' tokens por segundo '
                              + 'en la ultima respuesta.\n'
                              + 'El anillo se llena sobre ' + TOK_S_LLENO
                              + ', que es el techo de esta maquina.\n'
                              + 'Es el mismo numero que mueve la rejilla del suelo.\n'
                              + 'Si cae a menos de la mitad, suele ser que el modelo '
                              + 'se desbordo a la CPU.'));
            }
            return a.length ? '<div class="tb-anillos">' + a.join('') + '</div>' : '';
        },
        mandos() {
            return aguja()
                + barra('Contexto', dato.prompt, dato.ventana, '', '')
                + barra('Memoria', dato.ramLibre, dato.ramTotal, ' GB', 'g')
                + leds();
        },
        telemetria() {
            const c = cifra('Velocidad', dato.tokS != null ? String(dato.tokS).replace('.', ',') : null, 'tok/s', 'c')
                + cifra('Arranque', dato.esperaMs != null ? Math.round(dato.esperaMs / 1000) : null, 's', 'a')
                + cifra('Entrada', dato.prompt != null ? num(dato.prompt) : null)
                + cifra('Salida', dato.salida != null ? num(dato.salida) : null);
            return (c ? '<div class="tb-cifras">' + c + '</div>' : '')
                + curva()
                + barra('Ventana', dato.prompt, dato.ventana, '', '')
                + (dato.modeloChat ? '<div class="tb-modelos">'
                    + `<div><i class="c"></i><span>${esc(dato.modeloChat)}</span><em>chat</em></div>`
                    + (dato.modeloAgente ? `<div><i class="v"></i><span>${esc(dato.modeloAgente)}</span><em>agente</em></div>` : '')
                    + '</div>' : '');
        },
        control() {
            return ahora()
                + (dato.paso && dato.pasos
                    ? `<div class="tb-barra"><i class="a" style="width:${Math.round(100 * dato.paso / dato.pasos)}%"></i></div>`
                    : '')
                + trabajo();
        },
        cinta() { return leds() + cinta(); },
    };

    // ─── El pintado ──────────────────────────────────────────────────────
    function montar() {
        if (caja) return caja;
        const ancla = document.querySelector('.avatar-section');
        if (!ancla) return null;
        caja = document.createElement('div');
        caja.className = 'tablero';
        caja.id = 'tablero';
        // Antes del interruptor de la RAM, que es el siguiente bloque.
        const ram = document.querySelector('.btn-reposo');
        if (ram && ram.parentNode === ancla) ancla.insertBefore(caja, ram);
        else ancla.appendChild(caja);
        return caja;
    }

    function pintar() {
        const c = montar();
        if (!c) return;
        // En modo agente manda la torre de control, y no es un capricho: ahi la
        // pregunta deja de ser «a que velocidad» y pasa a ser «que esta
        // tocando». Un tablero que enseña lo mismo en las dos situaciones esta
        // enseñando lo de menos en una de ellas. Se puede apagar.
        let cual = elegido();
        if (autoAgente() && (dato.haciendo || dato.esperaPermiso)) cual = 'control';
        const html = (PINTA[cual] || PINTA.vitales)();
        c.innerHTML = html
            + '<button class="tb-elegir" type="button" title="Cambiar de tablero">'
            + '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">'
            + '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3'
            + 'M4.9 4.9l2.1 2.1M16.9 16.9l2.1 2.1M19.1 4.9L17 7M7 17l-2.1 2.1"/></svg>'
            + '</button>';
        c.hidden = !html;
        const b = c.querySelector('.tb-elegir');
        if (b) b.onclick = abrirSelector;
    }

    function autoAgente() {
        try { return localStorage.getItem('violeta.tablero.auto') !== 'no'; }
        catch (e) { return true; }
    }

    function abrirSelector() {
        let m = G('tablero-modal');
        if (m) { m.classList.add('active'); return; }
        m = document.createElement('div');
        m.className = 'modal-overlay active';
        m.id = 'tablero-modal';
        m.innerHTML = '<div class="modal modal-small"><div class="modal-header">'
            + '<h3>TU TABLERO</h3><button class="btn-close" type="button">&times;</button>'
            + '</div><div class="modal-body">'
            + '<p class="modal-nota">Los cuatro enseñan datos de verdad; cambia cuál '
            + 'y cómo. Puedes cambiarlo cuando quieras.</p>'
            + '<div class="tb-lista"></div>'
            + '<label class="tb-auto"><input type="checkbox"> '
            + 'Cambiar a <b>Torre de control</b> mientras trabaja sola</label>'
            + '</div></div>';
        document.body.appendChild(m);
        const lista = m.querySelector('.tb-lista');
        MONTAJES.forEach((x) => {
            const b = document.createElement('button');
            b.type = 'button';
            b.className = 'tb-opcion';
            b.setAttribute('aria-pressed', x.id === elegido() ? 'true' : 'false');
            b.innerHTML = `<b>${esc(x.nombre)}</b><span>${esc(x.lema)}</span>`;
            b.onclick = () => {
                elegir(x.id);
                lista.querySelectorAll('.tb-opcion').forEach(
                    (o) => o.setAttribute('aria-pressed', 'false'));
                b.setAttribute('aria-pressed', 'true');
            };
            lista.appendChild(b);
        });
        const chk = m.querySelector('.tb-auto input');
        chk.checked = autoAgente();
        chk.onchange = () => {
            try { localStorage.setItem('violeta.tablero.auto', chk.checked ? 'si' : 'no'); }
            catch (e) {}
            pintar();
        };
        m.querySelector('.btn-close').onclick = () => m.classList.remove('active');
        m.addEventListener('mousedown', (e) => {
            if (e.target === m) m.classList.remove('active');
        });
    }

    // ─── De donde salen los datos ────────────────────────────────────────
    function delasCuentas(c) {
        if (!c) return;
        dato.tokS = c.tokS || null;
        dato.prompt = c.prompt || null;
        dato.salida = c.salida || null;
        dato.esperaMs = c.esperaMs || null;
        if (c.tokS) {
            dato.historial.push(c.tokS);
            if (dato.historial.length > 12) dato.historial.shift();
        }
        pintar();
    }

    async function mirarMaquina() {
        try {
            const r = await (await fetch('/api/reposo')).json();
            dato.ramLibre = r.libre_gb != null ? Number(r.libre_gb) : null;
            dato.ramTotal = r.total_gb != null ? Number(r.total_gb) : null;
        } catch (e) {}
        try {
            const c = window.violetaCerebro && violetaCerebro();
            if (c) {
                dato.ventana = (c.chat && c.chat.contexto) || null;
                dato.modeloChat = (c.chat && c.chat.modelo) || null;
                dato.modeloAgente = (c.agente && c.agente.modelo) || null;
            }
        } catch (e) {}
        pintar();
    }

    async function mirarTrabajo() {
        try {
            const r = await (await fetch('/api/arranque')).json();
            const p = (r.puntos || []).find((x) => x.punto === 'trabajo');
            const f = (r.puntos || []).find((x) => x.punto === 'bitacora');
            if (p) {
                dato.enCurso = (p.datos && p.datos.en_curso) || 0;
                dato.revision = (p.datos && p.datos.en_revision) || 0;
            }
            if (f) dato.fallos = (f.datos && f.datos.recientes) || 0;
        } catch (e) {}
        pintar();
    }

    // Lo que le cuenta el resto de la aplicacion.
    const api = {
        pintar,
        fase(cual) {
            dato.fase = cual;
            dato.faseDesde = cual ? Date.now() : 0;
            if (!cual) { dato.haciendo = null; dato.paso = null; dato.pasos = null; }
            if (cual && !tictac) tictac = setInterval(pintar, 500);
            if (!cual && tictac) { clearInterval(tictac); tictac = null; }
            pintar();
        },
        haciendo(texto, paso, pasos) {
            dato.haciendo = texto || null;
            dato.paso = paso || null;
            dato.pasos = pasos || null;
            pintar();
        },
        permiso(si) { dato.esperaPermiso = !!si; pintar(); },
        elegir,
        montajes: () => MONTAJES.slice(),
    };

    document.addEventListener('DOMContentLoaded', function () {
        montar();
        if (window.VioletaCuentas) VioletaCuentas.alLlegar(delasCuentas);
        mirarMaquina();
        setInterval(mirarMaquina, 30000);
        mirarTrabajo();
        setInterval(mirarTrabajo, 120000);
        pintar();
    });

    window.Tablero = api;
})();
