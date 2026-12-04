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

Y DESDE EL 3 DE DICIEMBRE DE 2026 TAMBIÉN DESDE LA SUITE, en
`test_la_interfaz_no_tiene_cables_sueltos.py`. Vivía aparte y se corría a
mano, así que podía pudrirse en silencio entre una vez y la siguiente — y se
pudrió: ese día sacaba 37 problemas de los que **treinta y cinco eran suyos**,
botones perfectamente cableados que no sabía ver. Los dos de verdad quedaban
enterrados debajo.

LA REGLA QUE SALIÓ DE ESO, y está escrita porque cuesta cada vez que se
olvida: **un examen con puntos ciegos avisa en rojo de lo que funciona, y eso
es peor que no medir.** Nadie arregla una lista de la que la mayoría son
falsas alarmas; se mira por encima y se deja para otro día, que es como los
dos de verdad llevaban meses ahí.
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
    "avatar-canvas", "avatar-estado", "cerebros-panel",
    # La regla de la barra: el JS los rellena, no se pulsan.
    "regla", "regla-tope", "cuenta-caracteres", "cuenta-palabras",
    "contexto-texto", "barra-ctx-llena", "interruptores", "adjuntos",
    "avisos", "sesiones-cuenta", "memoria-cuenta",
    # Los rellena el JS al abrir su ventana.
    "pieles-rejilla", "paneles-cuerpo", "skills-lista", "banco-pestana",
}


def elementos_html():
    """Cada id declarado, con su etiqueta, sus clases y sus atributos `data-`.

    Las clases y los `data-` hacen falta porque **no todo se cablea por id**:
    `btn-vista-chat` no aparece en ningún JavaScript, y funciona, porque
    `vistas.js` lo coge con `querySelectorAll('.btn-vista')`.
    """
    texto = HTML.read_text(encoding="utf-8")
    salida = {}
    for m in re.finditer(r"<(\w+)([^>]*\bid=\"([^\"]+)\"[^>]*)>", texto):
        etiqueta, resto, ident = m.group(1), m.group(2), m.group(3)
        clases = set()
        mc = re.search(r'\bclass="([^"]*)"', resto)
        if mc:
            clases = set(mc.group(1).split())
        atributos = set(re.findall(r"\b(data-[\w-]+)", resto))
        salida[ident] = {"etiqueta": etiqueta, "clases": clases,
                         "atributos": atributos}
    return salida


def ids_html():
    """Solo id -> etiqueta, para lo que no necesita más."""
    return {i: d["etiqueta"] for i, d in elementos_html().items()}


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


def ids_creados_en(texto):
    """Ids que el propio JS fabrica. No son fantasmas: existen desde el
    momento en que hacen falta, y buscarlos en index.html es buscarlos donde
    no van.

    Dos formas, y la segunda es la que faltaba: `div.id = 'typing'`, y un
    `id="ctx-n"` escrito dentro de la cadena de un `innerHTML`. Por la
    segunda entran `ctx-n`, `dsk-guardar`, `dsk-explorar`, `fic-texto`,
    `fic-nota` y `fic-etiq` — seis "fantasmas" que no lo eran.
    """
    creados = set(re.findall(r"\.id\s*=\s*[\"']([\w-]+)", texto))
    creados |= set(re.findall(r"\bid=\\?[\"']([\w-]+)", texto))
    return creados


def ids_creados_por_js():
    creados = set()
    for f in JS:
        creados |= ids_creados_en(f.read_text(encoding="utf-8"))
    return creados


def enganches_en(texto):
    """Clases y atributos por los que el JS agarra elementos sin nombrarlos.

    `querySelectorAll('.btn-vista')` cablea los tres botones de vista de una
    vez; ninguno aparece por su id en ningún sitio.
    """
    clases = set(re.findall(r"querySelector(?:All)?\(\s*[\"'][^\"']*?\.([\w-]+)",
                            texto))
    atributos = set(re.findall(
        r"querySelector(?:All)?\(\s*[\"'][^\"']*?\[(data-[\w-]+)", texto))
    atributos |= set(re.findall(r"closest\(\s*[\"'][^\"']*?\[(data-[\w-]+)",
                                texto))
    clases |= set(re.findall(r"closest\(\s*[\"'][^\"']*?\.([\w-]+)", texto))
    return clases, atributos


def enganches_js():
    clases, atributos = set(), set()
    for f in JS:
        c, a = enganches_en(f.read_text(encoding="utf-8"))
        clases |= c
        atributos |= a
    return clases, atributos


def ids_en(texto):
    """Todo id que este JavaScript busca, de cualquiera de las formas.

    CINCO FORMAS, Y CADA UNA DEJÓ CIEGO AL EXAMEN UNA VEZ:

    1. `getElementById("literal")`, `querySelector("#literal")`.
    2. Un ayudante: `pieles.js` define `const G = id =>
       document.getElementById(id)` y luego usa `G('btn-pieles')`. Buscando
       solo lo literal, el examen marcó TRECE botones vivos como muertos.
    3. El ayudante se llama **`$`**. Se buscaba su nombre con `\\w+`, y el
       dólar no es `\\w`: `dimensionv.js`, `telegram.js` y `cerebro_vista.js`,
       enteros, invisibles.

    LA CUARTA —el id que viaja dentro de una lista o de un mapa— NO se
    resuelve aquí, y es a propósito. Ver `mencionados_en`.
    """
    encontrados = set(re.findall(r"getElementById\(\s*[\"']([^\"']+)", texto))
    encontrados |= set(re.findall(
        r"querySelector(?:All)?\(\s*[\"']#([\w-]+)", texto))

    # Los atajos: `const G = id => document.getElementById(id)` y variantes.
    # El nombre puede ser `$`, así que no vale `\w+`.
    atajos = re.findall(
        r"(?:const|let|var)\s+([\w$]+)\s*=\s*\(?\s*\w+\s*\)?\s*=>\s*"
        r"document\.getElementById", texto)
    atajos += re.findall(
        r"function\s+([\w$]+)\s*\([^)]*\)\s*\{\s*return\s+"
        r"document\.getElementById", texto)
    for atajo in set(atajos):
        encontrados |= set(re.findall(
            rf"(?<![\w$]){re.escape(atajo)}\(\s*[\"']([\w-]+)[\"']\s*\)", texto))

    return encontrados


def ids_js():
    encontrados = set()
    for f in JS:
        encontrados |= ids_en(f.read_text(encoding="utf-8"))
    return encontrados


# Cualquier cadena con pinta de id. A lo bruto, y a propósito.
_PINTA_DE_ID = re.compile(r"[\"']([a-z][\w]*(?:-[\w]+)+)[\"']")


def mencionados_en(texto):
    """Cadenas del JS con pinta de id. Para la pregunta de los HUÉRFANOS.

    EL EXAMEN HACE DOS PREGUNTAS Y NO ADMITEN LA MISMA PRECISIÓN. Mezclarlas
    costó un intento: con la regla ancha metida en `ids_en`, los 37 problemas
    pasaron a 324, porque cada nombre de clase CSS que el JS escribe
    (`tb-anillos`, `ctx-panel`) se convirtió en «un id que el JS busca y el
    HTML no tiene».

        ¿QUÉ IDS BUSCA EL JS?      hay que ser exacto: lo que sobre aquí sale
                                   como fantasma y manda a perseguir humo.
                                   -> `ids_en`

        ¿ESTE BOTÓN ESTÁ MUERTO?   basta con ser amplio: si su id no aparece
                                   en NINGUNA cadena de NINGÚN JavaScript,
                                   está muerto seguro. Si aparece, alguien lo
                                   escribió por algo.
                                   -> esta función

    Lo que se pierde: una cadena que coincida por casualidad taparía un botón
    muerto de verdad. Lo que se gana: no volver a marcar en rojo veintidós
    botones que funcionan. Seguir la cadena hasta el `getElementById` que la
    recibe es, en general, indecidible sin ejecutar el código.
    """
    return set(_PINTA_DE_ID.findall(texto))


def mencionados_js():
    encontrados = set()
    for f in JS:
        encontrados |= mencionados_en(f.read_text(encoding="utf-8"))
    return encontrados


PANELES = [
    ("PANEL IZQUIERDO", ["btn-new-chat", "plegar-historial", "sessions-list",
                         "plegar-memoria", "memory-list", "btn-biblioteca",
                         "btn-tablero", "btn-settings"]),
    ("CENTRO · chat", ["btn-edit-name", "btn-cerebros", "backend-select",
                       "model-select", "agent-backend-select",
                       "agent-model-select", "user-input", "send-btn",
                       "btn-toggle-cli"]),
    ("BARRA", ["cuenta-caracteres", "cuenta-palabras", "regla-tope",
               "contexto", "barra-ctx-llena", "interruptores",
               "btn-adjuntar", "adjuntar-input", "adjuntos",
               "avisos"]),
    ("CENTRO · CLI", ["btn-select-project", "cli-tercio", "cli-mitad",
                      "cli-todo", "btn-cli-clear", "btn-cli-close",
                      "cli-input"]),
    # El 11 de septiembre la memoria se mudó de aquí al panel izquierdo. La
    # lista siguió nombrando `memory-abrir`, `memory-key`, `memory-value` y
    # `btn-add-memory` hasta el 3 de diciembre: cuatro rojos por un panel que
    # ya no existía.
    ("PANEL DERECHO", ["avatar-canvas", "avatar-estado", "banco-pestana",
                       "banco-mover", "banco-limpiar", "banco-cerrar",
                       "banco-cuerpo"]),
    ("BIBLIOTECA", ["biblio-q", "biblio-nuevo", "biblio-cerrar", "bf-titulo",
                    "bf-tipo", "bf-contenido", "bf-cancelar", "bf-guardar"]),
    ("TABLERO", ["tab-q", "tab-cerrar", "tn-texto", "tn-prioridad",
                 "tab-limpiar"]),
    ("PIEL Y PANELES", ["btn-pieles", "pieles-rejilla", "btn-close-pieles",
                        "btn-paneles", "paneles-cuerpo",
                        "btn-restaurar-paneles", "btn-close-paneles"]),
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


def revisar():
    """Devuelve (filas por panel, fantasmas, huerfanos). Sin imprimir nada."""
    elementos = elementos_html()
    html = set(elementos)
    buscados = ids_js()
    clases, atributos = enganches_js()
    # Para decir si algo está CABLEADO vale la pregunta amplia; para decir si
    # el JS busca un FANTASMA hace falta la exacta. Ver `mencionados_en`.
    cableados = (buscados | mencionados_js() | enviados_por_formulario())

    def agarrado_sin_nombre(ident):
        return bool(elementos[ident]["clases"] & clases
                    or elementos[ident]["atributos"] & atributos)

    por_panel = []
    for panel, esperados in PANELES:
        filas = []
        for ident in esperados:
            if ident not in html:
                filas.append(("X", ident, "no existe en el HTML"))
            elif ident in SIN_CABLE:
                filas.append(("-", ident, "contenedor"))
            elif ident not in cableados and not agarrado_sin_nombre(ident):
                filas.append(("X", ident, "BOTÓN MUERTO: nadie lo cablea"))
            else:
                filas.append(("O", ident, ""))
        por_panel.append((panel, filas))

    fantasmas = sorted(buscados - html - ids_creados_por_js())

    pulsables = {i for i, d in elementos.items()
                 if d["etiqueta"] in ("button", "input", "select", "textarea",
                                      "form")}
    huerfanos = sorted(i for i in pulsables - cableados - SIN_CABLE
                       if not agarrado_sin_nombre(i))
    return por_panel, fantasmas, huerfanos


def problemas():
    """La lista de problemas, en una línea cada uno. Vacía es que está bien."""
    por_panel, fantasmas, huerfanos = revisar()
    salida = [f"{panel} · {ident}: {nota}"
              for panel, filas in por_panel
              for estado, ident, nota in filas if estado == "X"]
    salida += [f"fantasma: {i}" for i in fantasmas]
    salida += [f"sin cablear: {i}" for i in huerfanos]
    return salida


def main():
    elementos = elementos_html()
    por_panel, fantasmas, huerfanos = revisar()
    print(f"\n  EXAMEN DE INTERFAZ · {len(elementos)} ids en el HTML · "
          f"{len(ids_js())} usados por el JS ({len(JS)} archivos)\n")

    for panel, filas in por_panel:
        vivos = sum(1 for e, _, _ in filas if e == "O")
        cont = sum(1 for e, _, _ in filas if e == "-")
        print(f"  {panel:20} {vivos} cableados"
              + (f" · {cont} contenedores" if cont else "")
              + f"   {''.join(e for e, _, _ in filas)}")
        for estado, ident, nota in filas:
            if estado == "X":
                print(f"                       X {ident} — {nota}")

    if fantasmas:
        print("\n  FANTASMAS (el JS los busca, el HTML no los tiene):")
        for i in fantasmas:
            print(f"    X {i}")

    if huerfanos:
        print("\n  SIN CABLEAR (se pulsan y nadie escucha):")
        for i in huerfanos:
            print(f"    X {i} <{elementos[i]['etiqueta']}>")

    print()
    malos = problemas()
    if malos:
        print(f"  {len(malos)} problemas\n")
        return 1
    print("  Todo cableado: ningún botón muerto, ninguna referencia fantasma.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
