// ==========================================================================
// EL PROMPTIADOR Y EL BANCO
//
// Dos cosas que Alfa pidió después de usar Violeta de verdad un rato, que es
// cuando se ven:
//
//   - Escribe prompts largos y quiere verlos enteros: la caja se estira
//     tirando de su borde superior.
//   - El banco replegado dejaba un hueco negro abajo y desordenaba todo. Ahora
//     se repliega a una pestaña, y al abrirla vuelve a DONDE ESTABA.
// ==========================================================================

(function estirarPromptiador() {
    const tirador = document.getElementById('tirador-prompt');
    const caja = document.getElementById('user-input');
    const area = document.querySelector('.input-area');
    if (!tirador || !caja || !area) return;

    const MINIMO = 44;
    const maximo = () => Math.max(120, window.innerHeight * 0.6);

    function poner(px, recordar = true) {
        const alto = Math.max(MINIMO, Math.min(maximo(), px));
        caja.style.height = alto + 'px';
        // La caja se autoajusta al escribir (app.js). Con una altura puesta a
        // mano eso pelearía: mientras Alfa la tenga estirada, manda él.
        caja.dataset.estirada = alto > MINIMO ? '1' : '';
        if (recordar) {
            try { localStorage.setItem('violeta.prompt.alto', alto); } catch (e) {}
        }
    }

    let arrastrando = false, empiezaY = 0, empiezaAlto = 0;

    tirador.addEventListener('mousedown', function (e) {
        arrastrando = true;
        empiezaY = e.clientY;
        empiezaAlto = caja.getBoundingClientRect().height;
        tirador.classList.add('arrastrando');
        area.classList.add('estirando');
        document.body.style.cursor = 'ns-resize';
        e.preventDefault();
    });

    document.addEventListener('mousemove', function (e) {
        if (!arrastrando) return;
        // Se tira HACIA ARRIBA para agrandar: por eso la resta.
        poner(empiezaAlto + (empiezaY - e.clientY), false);
    });

    document.addEventListener('mouseup', function () {
        if (!arrastrando) return;
        arrastrando = false;
        tirador.classList.remove('arrastrando');
        area.classList.remove('estirando');
        document.body.style.cursor = '';
        poner(caja.getBoundingClientRect().height);
    });

    // Doble clic: vuelve a lo normal. Deshacer sin tener que apuntar.
    tirador.addEventListener('dblclick', function () {
        caja.style.height = '';
        caja.dataset.estirada = '';
        try { localStorage.removeItem('violeta.prompt.alto'); } catch (e) {}
    });

    try {
        const guardado = parseInt(localStorage.getItem('violeta.prompt.alto'), 10);
        if (guardado > MINIMO) poner(guardado, false);
    } catch (e) {}
})();


(function bancoQueSeRepliega() {
    const app = document.querySelector('.app');
    const banco = document.getElementById('banco');
    const pestana = document.getElementById('banco-pestana');
    const sep = document.getElementById('resizer-banco');
    if (!app || !banco) return;

    const leer = () => {
        try { return JSON.parse(localStorage.getItem('violeta.paneles') || '{}'); }
        catch (e) { return {}; }
    };
    const escribir = d => {
        try { localStorage.setItem('violeta.paneles', JSON.stringify(d)); } catch (e) {}
    };

    function poner(sitio) {
        const d = leer();
        // Antes de replegar se apunta DÓNDE estaba, para volver ahí y no a
        // una posición por defecto que no era la que había elegido Alfa.
        if (sitio === 'replegado' && d.banco && d.banco !== 'replegado') {
            d.bancoPrevio = d.banco;
        }
        d.banco = sitio;
        escribir(d);
        app.dataset.banco = sitio;
        banco.dataset.sitio = sitio;
        banco.hidden = (sitio === 'oculto' || sitio === 'replegado');
        if (window.violetaPintarPaneles) window.violetaPintarPaneles(d);
    }

    document.getElementById('banco-cerrar')
        ?.addEventListener('click', () => poner('replegado'));

    pestana?.addEventListener('click', () => poner(leer().bancoPrevio || 'derecha'));

    // El separador, igual que los de los laterales.
    if (sep) {
        let arrastrando = false;
        const horizontal = () => app.dataset.banco !== 'abajo';

        sep.addEventListener('mousedown', function (e) {
            arrastrando = true;
            sep.classList.add('arrastrando');
            document.body.style.cursor = horizontal() ? 'col-resize' : 'row-resize';
            document.body.style.userSelect = 'none';
            e.preventDefault();
        });
        document.addEventListener('mousemove', function (e) {
            if (!arrastrando) return;
            const r = banco.getBoundingClientRect();
            if (horizontal()) {
                // A la izquierda crece hacia la derecha; a la derecha, al revés.
                const izq = (app.dataset.banco || '').includes('izq');
                const px = izq ? e.clientX - r.left : r.right - e.clientX;
                banco.style.width = Math.max(150, Math.min(700, px)) + 'px';
            } else {
                // SIN EL TOPE DEL 60%. Alfa: «dale la libertad de expandirlo
                // incluso hasta la linea superior por completo si es mi
                // deseo». El 0.6 era un numero a ojo que decidia por el.
                //
                // Lo que SI se respeta es el suelo de 90px —por debajo no cabe
                // ni una fila y el panel deja de servir— y dejar 40px arriba,
                // que es lo que impide que el banco se coma su propia manija y
                // ya no se pueda volver a bajar.
                const techo = Math.max(120, window.innerHeight - 40);
                banco.style.height = Math.max(90, Math.min(techo,
                                                           r.bottom - e.clientY)) + 'px';
            }
        });
        document.addEventListener('mouseup', function () {
            if (!arrastrando) return;
            arrastrando = false;
            sep.classList.remove('arrastrando');
            document.body.style.cursor = '';
            document.body.style.userSelect = '';
            const d = leer();
            // Solo el eje que se ha arrastrado. Guardar los dos escribia el
            // valor vacio del otro encima del que si valia.
            if (horizontal()) d.bancoAncho = banco.style.width;
            else d.bancoAlto = banco.style.height;
            escribir(d);
        });
        medirBanco();
    }

    // CADA MEDIDA EN SU EJE, Y SOLO EN SU EJE.
    //
    // Antes se aplicaban las dos a la vez y sin mirar la posicion, asi que el
    // alto que Alfa arrastro con el banco ABAJO se le quedaba pegado tambien
    // cuando lo movia a un lado: ahi el banco es una columna y tiene que
    // ocupar el alto entero, pero se quedaba cortado a la altura que tuviera
    // guardada. Su descripcion fue justo esa —«la unica posicion donde esta
    // ocupando el espacio correcto es en posicion inferior»—.
    //
    // Se limpia el eje que NO manda en vez de dejarlo puesto: una medida
    // vieja de la otra orientacion es exactamente lo que causaba el corte.
    function medirBanco() {
        if (!banco) return;
        const d = leer();
        const abajo = (app.dataset.banco === 'abajo');
        if (abajo) {
            banco.style.width = '';
            banco.style.height = d.bancoAlto || '';
        } else {
            banco.style.height = '';
            banco.style.width = d.bancoAncho || '';
        }
    }

    window.violetaBanco = poner;
    // Para que quien mueva el banco de sitio pueda re-medirlo: la medida
    // buena depende de donde este, asi que cambiar de sitio la cambia.
    window.violetaMedirBanco = medirBanco;
})();
