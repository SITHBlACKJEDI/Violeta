/* ==========================================================================
   EL ÁNIMO DE VIOLETA · el LED de emoción, y de dónde sale
   --------------------------------------------------------------------------
   Alfa, 11 de septiembre de 2026: «debería haber otro bombillo, otro led
   indicador de emociones y el nombre de la emoción, así el usuario siempre
   visualiza la emoción, la asocia con un color de la luz led y la asocia con
   el movimiento que está generando Violeta».

   Y lo que de verdad importa, dicho por él: «que sea ella la que lo genere,
   no que sea un libreto».

   POR QUÉ ESTO NO ES UN GUION, Y ES LA ÚNICA RAZÓN POR LA QUE EXISTE

   La forma fácil sería: si el mensaje de Alfa tiene un signo de exclamación,
   poner cara de alegría. Eso es un libreto, se descubre a la semana, y es la
   regla 4 del SPEC —«no inventa»— rota con carita.

   Aquí el ánimo lo declara VIOLETA, en su propia respuesta, con un bloque
   invisible igual que los de memoria:

       [ANIMO: curiosa]

   Se emite mientras escribe, así que **no cuesta ni una llamada más al
   modelo**: viaja dentro del texto que ya estaba generando. El servidor lo
   saca del mensaje antes de que Alfa lo vea, y llega aquí por el mismo canal
   de eventos que el resto.

   Y la consecuencia que lo mantiene honesto: **si ella no declara nada, aquí
   no se inventa nada**. El LED se queda apagado y el alma sigue con el color
   de lo que esté haciendo. Un ánimo que aparece sin que ella lo diga sería
   exactamente lo que no queremos.

   LOS COLORES SON DEL ALMA, NO DEL CUERPO

   El cuerpo del avatar dice QUÉ ESTÁ HACIENDO —pensando, ejecutando—. El alma
   dice CÓMO LO LLEVA. Son dos informaciones distintas y con un solo color
   solo cabe una, así que el ánimo pinta el centro y deja el cuerpo en paz.
   ========================================================================== */
(function () {
    'use strict';

    // Los ánimos que Violeta puede declarar, con su color y con lo que le hace
    // al avatar. La lista es CORTA a propósito: veinte matices no se
    // distinguen en un LED, y un modelo acierta mejor entre siete que entre
    // veinte. Cada uno tiene que poder reconocerse de un vistazo.
    const ANIMOS = {
        curiosa:    { txt: 'CURIOSA',    color: '#22D3EE', ritmo: 1.25, giro: 1.2 },
        contenta:   { txt: 'CONTENTA',   color: '#34D399', ritmo: 1.45, giro: 1.1 },
        entusiasmada: { txt: 'ENTUSIASMADA', color: '#FBBF24', ritmo: 1.8, giro: 1.35 },
        pensativa:  { txt: 'PENSATIVA',  color: '#7C5CFF', ritmo: 0.7,  giro: 0.75 },
        concentrada:{ txt: 'CONCENTRADA', color: '#818CF8', ritmo: 0.9, giro: 0.85 },
        cauta:      { txt: 'CAUTA',      color: '#F59E0B', ritmo: 0.8,  giro: 0.7 },
        preocupada: { txt: 'PREOCUPADA', color: '#F43F5E', ritmo: 0.65, giro: 0.6 },
        timida:     { txt: 'TÍMIDA',     color: '#F0ABFC', ritmo: 0.55, giro: 0.65 },
    };

    // Sinónimos que el modelo escribe de verdad en vez del nombre exacto. Es
    // más barato aceptarlos que pelearse con el prompt para que acierte la
    // palabra: la lección de `tareas_crear`, que se llamaba con «texto» y el
    // modelo mandaba «tarea».
    const SINONIMOS = {
        curiosidad: 'curiosa', interesada: 'curiosa', intrigada: 'curiosa',
        alegre: 'contenta', alegria: 'contenta', feliz: 'contenta',
        emocionada: 'entusiasmada', entusiasmo: 'entusiasmada',
        ilusionada: 'entusiasmada',
        reflexiva: 'pensativa', meditativa: 'pensativa', pensando: 'pensativa',
        atenta: 'concentrada', enfocada: 'concentrada', seria: 'concentrada',
        prudente: 'cauta', dudosa: 'cauta',
        inquieta: 'preocupada', triste: 'preocupada',
        timidez: 'timida', apenada: 'timida',
    };

    let actual = null;      // {clave, txt, color, ritmo, giro} o null
    let caduca = 0;

    // Cuánto vive un ánimo sin que ella lo renueve. Un ánimo eterno dejaría a
    // Violeta «entusiasmada» tres horas después de la conversación que la
    // entusiasmó, y eso ya sería mentira otra vez.
    const VIVE_MS = 4 * 60 * 1000;

    function normalizar(bruto) {
        let k = String(bruto || '').trim().toLowerCase();
        // Fuera tildes: el modelo escribe «tímida» y la clave es «timida».
        k = k.normalize('NFD').replace(/[̀-ͯ]/g, '');
        k = k.replace(/[^a-z]/g, '');
        if (ANIMOS[k]) return k;
        if (SINONIMOS[k] && ANIMOS[SINONIMOS[k]]) return SINONIMOS[k];
        return null;
    }

    function pintar() {
        const led = document.getElementById('animo-led');
        const nom = document.getElementById('animo-nombre');
        const caja = document.getElementById('animo');
        if (!caja) return;
        if (!actual) {
            // APAGADO, no inventado. Es la mitad honesta de la idea.
            caja.classList.add('apagado');
            if (led) led.style.background = '';
            if (nom) nom.textContent = '—';
            caja.title = 'Violeta no ha declarado ningún ánimo en su última '
                       + 'respuesta. Cuando lo haga, se enciende.';
            return;
        }
        caja.classList.remove('apagado');
        if (led) {
            led.style.background = actual.color;
            led.style.boxShadow = '0 0 8px ' + actual.color
                                + ', 0 0 16px ' + actual.color + '80';
        }
        if (nom) nom.textContent = actual.txt;
        caja.title = 'Violeta declaró «' + actual.txt.toLowerCase()
                   + '» en su última respuesta. El color del centro del avatar '
                   + 'es este.';
    }

    function poner(bruto) {
        const k = normalizar(bruto);
        if (!k) return false;
        actual = Object.assign({ clave: k }, ANIMOS[k]);
        caduca = Date.now() + VIVE_MS;
        pintar();
        return true;
    }

    function soltar() {
        actual = null;
        pintar();
    }

    // El avatar pregunta en cada fotograma, así que esto tiene que ser barato
    // y tiene que caducar solo.
    function color() {
        if (actual && Date.now() > caduca) soltar();
        return actual ? actual.color : null;
    }

    function factor(campo) {
        if (actual && Date.now() > caduca) soltar();
        return actual ? (actual[campo] || 1) : 1;
    }

    window.VioletaAnimo = {
        poner: poner, soltar: soltar, color: color, factor: factor,
        actual: function () { return actual ? actual.clave : null; },
        // Para el prompt y para las pruebas: la lista viva, no una copia a mano.
        nombres: function () { return Object.keys(ANIMOS); },
    };

    document.addEventListener('DOMContentLoaded', pintar);
    pintar();
})();
