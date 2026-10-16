"""Lo que Violeta escribe, legible en un móvil.

ALFA, 16 de octubre de 2026: «revisa cómo está formateando en telegram... creo
que no es capaz de poner el .md completo, creo que lo corta».

Lo miré con su captura delante y no lo cortaba: lo mandaba SIN FORMATO.
`sendMessage` iba sin `parse_mode`, así que en su teléfono salía esto:

    **INDICE.md · 67 líneas**
    | **Orientarte en 30 segundos** | [LEEME_PRIMERO.md](LEEME_PRIMERO.md) |

Asteriscos a la vista, enlaces con los corchetes a cuestas, y tablas
desarmadas en líneas sueltas. **Parece cortado porque es ilegible**, no porque
falte texto.

POR QUÉ HTML Y NO EL MARKDOWN DE TELEGRAM
-----------------------------------------
Telegram ofrece los dos. El de Markdown se rompe con un solo `*` o `_` suelto
—y el modelo escribe `LEEME_PRIMERO.md` y `agent_mode.py` todo el rato—, y
cuando se rompe Telegram devuelve 400 y **el mensaje no llega**.

En HTML se escapa TODO primero y luego se meten las etiquetas. El escape lo
controlamos nosotros; con Markdown lo controla lo que el modelo haya escrito.

Y aun así, quien llama a esto manda en crudo si Telegram lo rechaza: un
mensaje feo se lee, uno que no llega no. Esa es la regla de la casa.
"""
from __future__ import annotations

import html
import re

# Lo que Telegram acepta dentro de un mensaje. Es una lista corta a propósito:
# no hay encabezados, ni tablas, ni listas numeradas. Todo lo demás hay que
# convertirlo a algo que SÍ exista, o se ve como texto suelto.
#   https://core.telegram.org/bots/api#html-style

_BLOQUE = re.compile(r"```[ \t]*([\w+-]*)[ \t]*\n(.*?)(?:```|\Z)", re.S)
_ENLACE = re.compile(r"\[([^\]\n]+)\]\(([^)\s]+)\)")
_NEGRITA = re.compile(r"\*\*(.+?)\*\*", re.S)
_CODIGO = re.compile(r"`([^`\n]+)`")
_TITULO = re.compile(r"^#{1,6}\s+(.+?)\s*#*$", re.M)
_SEPARADOR_TABLA = re.compile(r"^\s*\|?[\s:|-]*\|[\s:|-]*\|?\s*$")


def _fila_de_tabla(linea: str) -> str:
    """Una fila de tabla, en algo que se lea en un teléfono.

    Telegram no tiene tablas. Dejar las barras verticales es lo que le salía
    ilegible a Alfa; quitarlas y juntar las celdas con un punto medio se lee
    como una línea normal.
    """
    celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
    return " · ".join(c for c in celdas if c)


def _sin_tablas(texto: str) -> str:
    fuera = []
    for linea in texto.split("\n"):
        if _SEPARADOR_TABLA.match(linea) and "|" in linea and "-" in linea:
            continue                      # la fila de guiones no dice nada
        if linea.strip().startswith("|") and linea.count("|") >= 2:
            fuera.append(_fila_de_tabla(linea))
        else:
            fuera.append(linea)
    return "\n".join(fuera)


def _enlace_seguro(m) -> str:
    """Un enlace sólo si es una dirección de verdad.

    Un `[LEEME_PRIMERO.md](LEEME_PRIMERO.md)` no es una dirección: es un
    nombre de archivo, y como enlace no lleva a ninguna parte. Y `javascript:`
    y compañía no entran en un `href` ni aunque el modelo lo escriba.
    """
    texto, url = m.group(1), m.group(2)
    if re.match(r"^https?://", url, re.I):
        return f'<a href="{html.escape(url, quote=True)}">{html.escape(texto)}</a>'
    # Sin corchetes ni paréntesis: lo que importa es el nombre.
    return html.escape(texto)


def para_telegram(texto: str) -> str:
    """Markdown de Violeta → el HTML cortito que Telegram entiende.

    EL ORDEN IMPORTA Y NO ES CAPRICHO:
    1. Los bloques de código se apartan ANTES de tocar nada. Dentro de un
       bloque, `**esto**` son asteriscos de verdad y no negrita.
    2. Se escapa todo lo que quede. A partir de aquí no hay HTML del modelo.
    3. Se meten nuestras etiquetas, que son las únicas.
    4. Se devuelven los bloques, ya escapados.
    """
    if not texto:
        return ""

    guardados = []

    def _apartar(m):
        cuerpo = m.group(2)
        guardados.append(cuerpo)
        return f"\x00BLOQUE{len(guardados) - 1}\x00"

    t = _BLOQUE.sub(_apartar, str(texto))

    t = _sin_tablas(t)
    t = html.escape(t, quote=False)       # ← a partir de aquí, nada ejecuta

    # Los patrones trabajan sobre texto ya escapado: `**` y `[..](..)` no
    # llevan caracteres que el escape toque, así que siguen ahí intactos.
    t = _TITULO.sub(lambda m: f"<b>{m.group(1)}</b>", t)
    t = _NEGRITA.sub(lambda m: f"<b>{m.group(1)}</b>", t)
    t = _CODIGO.sub(lambda m: f"<code>{m.group(1)}</code>", t)
    t = _ENLACE.sub(lambda m: _enlace_seguro(m), t)

    # Viñetas: Telegram tampoco tiene listas.
    t = re.sub(r"^[ \t]*[-*+][ \t]+", "• ", t, flags=re.M)

    for i, cuerpo in enumerate(guardados):
        t = t.replace(f"\x00BLOQUE{i}\x00",
                      "<pre>" + html.escape(cuerpo, quote=False).rstrip("\n") + "</pre>")

    return re.sub(r"\n{3,}", "\n\n", t).strip()


def sin_formato(texto: str) -> str:
    """El mismo texto sin etiquetas, para cuando Telegram rechaza el HTML.

    Un mensaje feo se lee; uno que no llega, no.
    """
    t = re.sub(r"<[^>]+>", "", str(texto or ""))
    return html.unescape(t)


# Telegram corta en 4096 caracteres. Se parte algo antes porque una respuesta
# larga los pasa sin esfuerzo, y la alternativa es que devuelva un error y
# Alfa no reciba NADA.
TOPE_MENSAJE = 3900


def partir(texto: str, tope: int = TOPE_MENSAJE) -> list:
    """Trozos que Telegram acepte, sin romper un bloque de código.

    Cortar a mitad de un `<pre>` deja la segunda parte sin su marca: Telegram
    devuelve 400 y ese trozo no llega. Es justo lo que Alfa describía como
    «creo que lo corta» —sólo que ahí la culpa era del formato—.

    Si hay que cortar dentro de un bloque, se CIERRA en el trozo que sale y se
    vuelve a ABRIR en el siguiente. Así cada mensaje es HTML válido por sí
    solo, que es la condición que Telegram comprueba.
    """
    texto = str(texto or "")
    if not texto:
        return []
    if len(texto) <= tope:
        return [texto]

    trozos, dentro = [], False
    while texto:
        margen = tope - (len("<pre>") + len("</pre>") if dentro else 0)
        if len(texto) <= margen:
            trozos.append(("<pre>" if dentro else "") + texto)
            break

        corte = texto.rfind("\n", 0, margen)
        if corte < margen // 2:
            corte = margen

        trozo = texto[:corte]
        abre = trozo.count("<pre>")
        cierra = trozo.count("</pre>")
        if dentro:
            trozo = "<pre>" + trozo
            cierra += 0
        queda_abierto = (abre + (1 if dentro else 0)) > cierra
        if queda_abierto:
            trozo += "</pre>"
        trozos.append(trozo)
        dentro = queda_abierto
        texto = texto[corte:].lstrip("\n")
    return trozos
