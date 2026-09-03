"""EXAMEN de la interfaz: ningún botón muerto, ninguna referencia fantasma.

Alfa pidió revisar los botones y las funciones del panel izquierdo y del
derecho. Esto lo hace sin abrir el navegador, cruzando dos listas:

    ids que existen en index.html   vs   ids que el JavaScript usa

    BOTÓN MUERTO   está en el HTML y nadie lo cablea. Se ve, se pulsa, no
                   hace nada. Es exactamente lo que le pasó a Alfa con el
                   formulario "Clave / Valor": estaba ahí sin explicar de
                   qué era ni a qué opción pertenecía.

    FANTASMA       el JS lo busca y no existe. getElementById devuelve null
                   y el panel entero se cae en silencio al primer .addEventListener.

Los dos son invisibles hasta que alguien pulsa. Aquí salen en un segundo.

    python tests/examen_interfaz.py
"""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).parent.parent
HTML = RAIZ / "ui" / "index.html"
JS = sorted((RAIZ / "ui" / "js").glob("*.js"))

# Contenedores y sitios donde se escribe, no se pulsan. No necesitan cableado
# propio: o los rellena el JS por dentro, o son puro decorado.
SIN_CABLE = {
    # los rellena el JS, no se pulsan
    "chat-messages", "sessions-list", "cli-output", "banco-cuerpo",
    "memory-list", "biblio-lista", "tab-lista", "evolution-list",
    "avatar-canvas", "cerebros-panel", "memory-form",
    # La regla de la barra: el JS los rellena, no se pulsan.
    "regla", "regla-tope", "cuenta-caracteres", "cuenta-palabras",
    "contexto-texto", "barra-ctx-llena", "interruptores", "adjuntos",
    "aviso-memoria", "aviso-memoria-texto",
    # Los rellena el JS al abrir su ventana.
    "pieles-rejilla", "op-chat", "op-banco", "op-visibles", "skills-lista",
    "banco-cuerpo",
}


def ids_html():
    """Todo id declarado, con la etiqueta en la que va y su panel."""
    texto = HTML.read_text(encoding="utf-8")
    salida = {}
    for m in re.finditer(r"<(\w+)[^>]*\bid=\"([^\"]+)\"", texto):
        etiqueta, ident = m.group(1), m.group(2)
        salida[ident] = etiqueta
    return salida


def enviados_por_formulario():
    """Botones `type="submit"`: los cablea el `submit` del formulario.

    `btn-skill-guardar` salió como BOTÓN MUERTO y funciona perfectamente:
    nadie escucha su `click` porque el formulario escucha su `submit`, que
    además es lo correcto — así también envía al pulsar Enter. Marcarlo en
    rojo enseñaría a "arreglarlo" empeorándolo.
    """
    texto = HTML.read_text(encoding="utf-8")
    salida = set()
    for etiqueta in re.findall(r'<button[^>]*>', texto):
        if 'type="submit"' in etiqueta:
            m = re.search(r'id="([^"]+)"', etiqueta)
            if m:
                salida.add(m.group(1))
    return salida


def ids_creados_por_js():
    """Ids que el propio JS fabrica al vuelo: `div.id = 'typing'`.

    No son fantasmas. Existen desde el momento en que hacen falta, y
    buscarlos en index.html es buscarlos donde no van.
    """
    creados = set()
    for f in JS:
        texto = f.read_text(encoding="utf-8")
        creados |= set(re.findall(r"\.id\s*=\s*[\"']([\w-]+)", texto))
    return creados


def ids_js():
    """Todo id que el JavaScript busca, de cualquiera de las formas.

    Incluidos los ayudantes. `pieles.js` define `const G = id =>
    document.getElementById(id)` y luego usa `G('btn-pieles')`: buscando solo
    `getElementById("...")` literal, el examen marcó como BOTONES MUERTOS
    trece botones perfectamente cableados. Un examen con puntos ciegos avisa
    en rojo de lo que funciona, y eso es peor que no medir.
    """
    encontrados = set()
    for f in JS:
        texto = f.read_text(encoding="utf-8")
        encontrados |= set(re.findall(r"getElementById\(\s*[\"']([^\"']+)", texto))
        encontrados |= set(re.findall(r"querySelector(?:All)?\(\s*[\"']#([\w-]+)", texto))
        encontrados |= set(re.findall(r"\$\(\s*[\"']#([\w-]+)", texto))

        # Los atajos: `const G = id => document.getElementById(id)` y sus
        # variantes. Se busca cómo se llama el ayudante y luego sus llamadas.
        atajos = re.findall(
            r"(?:const|let|var)\s+(\w+)\s*=\s*\(?\s*\w+\s*\)?\s*=>\s*document\.getElementById",
            texto)
        atajos += re.findall(
            r"function\s+(\w+)\s*\([^)]*\)\s*\{\s*return\s+document\.getElementById",
            texto)
        for atajo in set(atajos):
            encontrados |= set(re.findall(
                rf"\b{re.escape(atajo)}\(\s*[\"']([\w-]+)[\"']\s*\)", texto))
    return encontrados


PANELES = [
    ("PANEL IZQUIERDO", ["btn-new-chat", "sessions-list", "btn-biblioteca",
                         "btn-tablero", "btn-settings"]),
    ("CENTRO · chat", ["btn-edit-name", "btn-cerebros", "backend-select",
                       "model-select", "agent-backend-select",
                       "agent-model-select", "user-input", "send-btn",
                       "btn-toggle-cli"]),
    ("BARRA", ["cuenta-caracteres", "cuenta-palabras", "regla-tope",
               "contexto", "barra-ctx-llena", "interruptores",
               "btn-adjuntar", "adjuntar-input", "adjuntos",
               "aviso-memoria"]),
    ("CENTRO · CLI", ["btn-select-project", "cli-tercio", "cli-mitad",
                      "cli-todo", "btn-cli-clear", "btn-cli-close",
                      "cli-input"]),
    ("PANEL DERECHO", ["avatar-canvas", "banco-cuerpo", "banco-limpiar",
                       "memory-abrir", "memory-key", "memory-value",
                       "btn-add-memory", "memory-list"]),
    ("BIBLIOTECA", ["biblio-q", "biblio-nuevo", "biblio-cerrar", "bf-titulo",
                    "bf-tipo", "bf-contenido", "bf-cancelar", "bf-guardar"]),
    ("TABLERO", ["tab-q", "tab-cerrar", "tn-texto", "tn-prioridad",
                 "tab-limpiar"]),
    ("PIEL Y PANELES", ["btn-pieles", "pieles-rejilla", "btn-close-pieles",
                        "btn-paneles", "op-chat", "op-banco", "op-visibles",
                        "btn-restaurar-paneles", "btn-close-paneles",
                        "banco-mover", "banco-cerrar", "banco-limpiar"]),
    ("HABILIDADES", ["btn-skills", "skills-buscar", "btn-skill-nueva",
                     "skill-form", "sk-nombre", "sk-descripcion",
                     "sk-disparadores", "sk-instrucciones",
                     "btn-skill-guardar", "btn-skill-cancelar",
                     "skills-lista", "btn-close-skills"]),
    ("VENTANAS", ["btn-close-settings", "btn-save-config", "btn-add-evolution",
                  "btn-close-rename", "btn-confirm-rename", "btn-cancel-delete",
                  "btn-confirm-delete", "btn-confirm-name",
                  "btn-save-edit-memory", "btn-close-edit-memory"]),
]


def main():
    html, js = ids_html(), ids_js()
    js |= enviados_por_formulario()
    print(f"\n  EXAMEN DE INTERFAZ · {len(html)} ids en el HTML · "
          f"{len(js)} usados por el JS ({len(JS)} archivos)\n")

    problemas = []

    for panel, esperados in PANELES:
        filas = []
        for ident in esperados:
            if ident not in html:
                estado, nota = "X", "no existe en el HTML"
            elif ident in SIN_CABLE:
                estado, nota = "-", "contenedor"
            elif ident not in js:
                estado, nota = "X", "BOTÓN MUERTO: nadie lo cablea"
            else:
                estado, nota = "O", ""
            filas.append((estado, ident, nota))
            if estado == "X":
                problemas.append(f"{panel} · {ident}: {nota}")
        vivos = sum(1 for e, _, _ in filas if e == "O")
        cont = sum(1 for e, _, _ in filas if e == "-")
        print(f"  {panel:20} {vivos} cableados"
              + (f" · {cont} contenedores" if cont else "")
              + f"   {''.join(e for e, _, _ in filas)}")
        for estado, ident, nota in filas:
            if estado == "X":
                print(f"                       X {ident} — {nota}")

    # Lo que el JS busca y no existe: null silencioso.
    fantasmas = sorted(js - set(html) - ids_creados_por_js())
    if fantasmas:
        print(f"\n  FANTASMAS (el JS los busca, el HTML no los tiene):")
        for i in fantasmas:
            print(f"    X {i}")
        problemas += [f"fantasma: {i}" for i in fantasmas]

    # Lo que existe, se pulsa, y nadie escucha.
    pulsables = {i for i, tag in html.items()
                 if tag in ("button", "input", "select", "textarea", "form")}
    huerfanos = sorted(pulsables - js - SIN_CABLE)
    if huerfanos:
        print(f"\n  SIN CABLEAR (se pulsan y nadie escucha):")
        for i in huerfanos:
            print(f"    X {i} <{html[i]}>")
        problemas += [f"sin cablear: {i}" for i in huerfanos]

    print()
    if problemas:
        print(f"  {len(problemas)} problemas\n")
        return 1
    print("  Todo cableado: ningún botón muerto, ninguna referencia fantasma.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
