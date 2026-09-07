/* Color para los bloques de código.
 *
 * Sin librería, y no por deporte: la primera regla no negociable de Violeta
 * (SPEC §2) es cinco dependencias y ningún empaquetador. Un resaltador de
 * sintaxis completo pesa más que toda la interfaz junta, y para leer un
 * fragmento de treinta líneas hacen falta cuatro colores, no ochenta.
 *
 * UNA SOLA PASADA, Y ES LO QUE IMPORTA. La forma fácil de hacer esto es una
 * cadena de `.replace()`: primero los comentarios, luego las cadenas, luego
 * las palabras clave. Y se rompe siempre, porque cada pasada mira el HTML que
 * dejó la anterior: una palabra clave dentro de una cadena se pinta igual, y
 * un `#` dentro de una URL se come el resto de la línea.
 *
 * Aquí hay UNA expresión regular con alternativas en orden de prioridad. Lo
 * que casa primero gana y el resto del texto ni se mira. Un `#` dentro de una
 * cadena no es comentario porque la cadena casó antes.
 *
 * Se aplica sobre `textContent`, o sea sobre el código de verdad, y se
 * re-escapa al escribirlo. `textContent` sigue devolviendo el código limpio
 * después, así que el botón de copiar copia código y no HTML.
 */
(function () {
  'use strict';

  const PALABRAS = {
    python: 'False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield match case self print len range str int float dict list set bool',
    javascript: 'async await break case catch class const continue debugger default delete do else export extends finally for function if import in instanceof let new of return static super switch this throw try typeof var void while with yield true false null undefined',
    json: 'true false null',
    bash: 'if then else elif fi for while do done case esac function return in export local echo cd ls mkdir rm cp mv cat grep sed awk python pip git',
    css: 'important media supports keyframes import from to and not only',
    html: '',
  };
  // Alias que la gente escribe en las vallas de markdown.
  const ALIAS = {
    py: 'python', js: 'javascript', ts: 'javascript', jsx: 'javascript',
    tsx: 'javascript', sh: 'bash', shell: 'bash', ps1: 'bash', bat: 'bash',
    yml: 'json', yaml: 'json', htm: 'html', scss: 'css',
  };

  function escapar(t) {
    return String(t)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }

  // El orden es la lógica entera de este archivo. No reordenar sin pensarlo:
  //   1. comentarios de bloque    /* ... */   <!-- ... -->   ''' ... '''
  //   2. comentarios de línea     # ...   // ...
  //   3. cadenas                  '...'  "..."  `...`
  //   4. números
  //   5. palabras
  //   6. cualquier otra cosa, un carácter
  const PATRON = new RegExp([
    /\/\*[\s\S]*?\*\//.source,          // bloque /* */
    /<!--[\s\S]*?-->/.source,           // bloque html
    /'''[\s\S]*?'''|"""[\s\S]*?"""/.source,  // docstring de python
    /#[^\n]*/.source,                   // # linea
    /\/\/[^\n]*/.source,                // // linea
    /`(?:\\.|[^`\\])*`/.source,         // plantilla
    /"(?:\\.|[^"\\\n])*"/.source,       // "cadena"
    /'(?:\\.|[^'\\\n])*'/.source,       // 'cadena'
    /\b\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?\b|\b0[xX][0-9a-fA-F]+\b/.source,
    /[A-Za-z_$][\w$]*/.source,          // palabra
    /[\s\S]/.source,                    // lo que quede
  ].join('|'), 'g');

  function clase(trozo, claves) {
    const c = trozo[0];
    if (trozo.startsWith('/*') || trozo.startsWith('<!--')
        || trozo.startsWith("'''") || trozo.startsWith('"""')
        || c === '#' || trozo.startsWith('//')) return 'cd-com';
    if (c === '"' || c === "'" || c === '`') return 'cd-txt';
    if (/^\d/.test(trozo)) return 'cd-num';
    if (/^[A-Za-z_$]/.test(trozo)) return claves.has(trozo) ? 'cd-cla' : '';
    if (/^[{}()[\].,;:]$/.test(trozo)) return 'cd-pun';
    if (/^[+\-*/%=<>!&|^~?]$/.test(trozo)) return 'cd-op';
    return '';
  }

  /** Código -> HTML con `span`es. */
  function resaltar(codigo, lenguaje) {
    const lang = ALIAS[lenguaje] || lenguaje || '';
    const claves = new Set((PALABRAS[lang] || '').split(' ').filter(Boolean));
    let salida = '';
    let m;
    PATRON.lastIndex = 0;
    while ((m = PATRON.exec(codigo)) !== null) {
      const trozo = m[0];
      const c = clase(trozo, claves);
      salida += c ? '<span class="' + c + '">' + escapar(trozo) + '</span>'
                  : escapar(trozo);
      if (m.index === PATRON.lastIndex) PATRON.lastIndex++;   // nunca colgarse
    }
    return salida;
  }

  /** Pinta un <pre> ya renderizado. Idempotente. */
  function pintar(pre) {
    if (!pre || pre.dataset.pintado) return;
    const code = pre.querySelector('code');
    if (!code) return;
    pre.dataset.pintado = '1';
    const fuente = code.textContent || '';
    // Un bloque enorme no merece el gasto: a partir de aqui se deja en gris,
    // que se lee igual y no bloquea el hilo.
    if (fuente.length > 40000) return;
    try {
      code.innerHTML = resaltar(fuente, pre.dataset.lang || '');
    } catch (e) {
      pre.dataset.pintado = '';   // que lo pueda reintentar otro
    }
  }

  function pintarTodo(raiz) {
    (raiz || document).querySelectorAll('pre.md-codigo').forEach(pintar);
  }

  window.Codigo = { resaltar, pintar, pintarTodo };
})();
