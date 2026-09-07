/* Copiar lo que Violeta responde: entero, o solo un trozo.
 *
 * Alfa, 6 de septiembre de 2026: "debemos incluir un botón para poder copiar
 * el output completo en el chat y en el modo agente, luego botones para
 * copiar digamos una tabla que me dé como respuesta o cuando dé archivos .md
 * además del botón de copiar la respuesta completa, poder copiar secciones o
 * formatos o archivos".
 *
 * POR QUÉ NO VALE COPIAR LO QUE SE VE. Ese mismo día Alfa copió una tabla del
 * chat para pegármela y me llegó aplanada a tabuladores. El renderizador la
 * pinta como `<table>` de verdad, pero seleccionar y copiar HTML a un campo de
 * texto pierde la estructura: las barras verticales que la hacían una tabla ya
 * no existen en el DOM.
 *
 * Así que aquí se copia MARKDOWN, no lo que hay en pantalla:
 *
 *   - la respuesta entera, tal como la escribió el modelo (se guarda el
 *     original antes de renderizarlo; ver `marcar`);
 *   - un bloque de código, sin el adorno del marco;
 *   - una tabla, RECONSTRUIDA con sus barras y su alineación, de forma que
 *     pegada en cualquier sitio sigue siendo una tabla.
 */
(function () {
  'use strict';

  // El markdown original de cada burbuja. WeakMap y no un atributo `data-`:
  // una respuesta larga en un atributo del DOM es medio megabyte de HTML que
  // el navegador tiene que reparsear, y no sirve para nada más.
  const crudo = new WeakMap();

  const ICONO = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">'
    + '<rect x="9" y="9" width="12" height="12" rx="2"/>'
    + '<path d="M5 15V5a2 2 0 0 1 2-2h10"/></svg>';
  const VISTO = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4">'
    + '<path d="M20 6L9 17l-5-5"/></svg>';

  async function alPortapapeles(texto) {
    try {
      await navigator.clipboard.writeText(texto);
      return true;
    } catch (e) {
      // `navigator.clipboard` necesita contexto seguro. 127.0.0.1 lo es, pero
      // si algún día Violeta se sirve por red esto la salva.
      try {
        const ta = document.createElement('textarea');
        ta.value = texto;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        const ok = document.execCommand('copy');
        ta.remove();
        return ok;
      } catch (e2) { return false; }
    }
  }

  function boton(titulo, etiqueta, dame) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'copiar-btn';
    b.title = titulo;
    b.setAttribute('aria-label', titulo);
    b.innerHTML = ICONO + (etiqueta ? '<span>' + etiqueta + '</span>' : '');
    b.addEventListener('click', async function (e) {
      e.stopPropagation();
      e.preventDefault();
      const texto = dame();
      if (!texto) return;
      const ok = await alPortapapeles(texto);
      const antes = b.innerHTML;
      b.innerHTML = (ok ? VISTO : ICONO) + '<span>' + (ok ? 'copiado' : 'no pude') + '</span>';
      b.classList.add(ok ? 'copiado' : 'fallo');
      setTimeout(function () {
        b.innerHTML = antes;
        b.classList.remove('copiado', 'fallo');
      }, 1400);
    });
    return b;
  }

  /* --------------------------------------------------- tabla -> markdown */

  function celdaTexto(td) {
    // Una celda que contenga una barra rompería la tabla al pegarla.
    return (td.textContent || '').trim().replace(/\|/g, '\\|');
  }

  function guionesSegun(th) {
    const a = (th.style.textAlign || getComputedStyle(th).textAlign || 'left');
    if (a === 'right') return '---:';
    if (a === 'center') return ':---:';
    return '---';
  }

  function tablaAMarkdown(tabla) {
    const cabs = [...tabla.querySelectorAll('thead th')];
    const filas = [...tabla.querySelectorAll('tbody tr')];
    if (!cabs.length) return '';
    const lineas = [
      '| ' + cabs.map(celdaTexto).join(' | ') + ' |',
      '| ' + cabs.map(guionesSegun).join(' | ') + ' |',
    ];
    filas.forEach(function (tr) {
      const tds = [...tr.children].map(celdaTexto);
      lineas.push('| ' + tds.join(' | ') + ' |');
    });
    return lineas.join('\n');
  }

  /* ------------------------------------------------- bloques de un mensaje */

  function ponerEnBloques(raiz) {
    // El color va aqui y no en markdown.js porque markdown.js escapa el texto
    // antes de nada: el resaltador necesita el codigo de verdad, y en el DOM
    // `textContent` lo devuelve. Ver ui/js/codigo.js.
    if (window.Codigo) window.Codigo.pintarTodo(raiz);

    raiz.querySelectorAll('pre').forEach(function (pre) {
      if (pre.dataset.copiar) return;
      pre.dataset.copiar = '1';
      const code = pre.querySelector('code') || pre;
      const b = boton('Copiar este código', 'código', () => code.textContent || '');
      b.classList.add('copiar-btn--bloque');
      pre.appendChild(b);
    });

    raiz.querySelectorAll('.md-tabla').forEach(function (caja) {
      if (caja.dataset.copiar) return;
      caja.dataset.copiar = '1';
      const tabla = caja.querySelector('table');
      if (!tabla) return;
      const b = boton('Copiar esta tabla en Markdown', 'tabla',
                      () => tablaAMarkdown(tabla));
      b.classList.add('copiar-btn--bloque');
      caja.appendChild(b);
    });
  }

  /* ------------------------------------------------------------ público */

  /** Marca una burbuja ya renderizada: guarda su markdown y le pone botones.
   *  `texto` es el original que escribió el modelo; si no se pasa, se cae al
   *  textContent, que sirve para un párrafo y no para una tabla. */
  function marcar(burbuja, texto) {
    if (!burbuja) return;
    if (texto != null) crudo.set(burbuja, texto);
    ponerEnBloques(burbuja);
    if (burbuja.dataset.copiarTodo) return;
    burbuja.dataset.copiarTodo = '1';
    const b = boton('Copiar la respuesta completa', '',
                    () => crudo.get(burbuja) || burbuja.textContent || '');
    b.classList.add('copiar-btn--todo');
    burbuja.appendChild(b);
  }

  /* -------------------------------------------------------- modo agente */

  // El terminal del agente no son burbujas de markdown: es una lista de pasos,
  // resultados y avisos. Aqui no hay original que guardar, asi que se copia lo
  // que se ve --que en un terminal ES el texto-- y se le ponen botones a los
  // bloques de codigo que aparezcan dentro.
  document.addEventListener('DOMContentLoaded', function () {
    const b = document.getElementById('btn-cli-copiar');
    const salida = document.getElementById('cli-output');
    if (!b || !salida) return;
    b.addEventListener('click', async function () {
      const texto = (salida.innerText || '')
        .replace(/\n{3,}/g, '\n\n')
        .trim();
      const ok = await alPortapapeles(texto);
      b.classList.add(ok ? 'copiado' : 'fallo');
      setTimeout(() => b.classList.remove('copiado', 'fallo'), 1400);
    });
    // Los bloques que vayan apareciendo llevan su propio boton.
    new MutationObserver(() => ponerEnBloques(salida))
      .observe(salida, { childList: true, subtree: true });
  });

  window.Copiar = { marcar, tablaAMarkdown, alPortapapeles, ponerEnBloques };
})();
