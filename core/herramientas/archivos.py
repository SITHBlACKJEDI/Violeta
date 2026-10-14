"""Las ocho herramientas de archivos, cada una en su sitio.

Migradas tal cual desde las cinco cadenas de `agent_mode.py` el 2026-09-02:
mismo comportamiento, mismos textos. Lo que cambia es dónde viven, no qué
hacen. Los tests de antes tienen que seguir pasando sin tocarlos.
"""
from __future__ import annotations

from ..filesystem import (
    list_dir, read_file, write_file, edit_file, mkdir,
    delete as borrar, search_files, grep_files,
)
from .base import Herramienta


def _r(resultado: dict) -> dict:
    """El resultado propio, esté envuelto o no."""
    return resultado.get("result", resultado) if isinstance(resultado, dict) else {}


class FsList(Herramienta):
    nombre = "fs_list"
    descripcion = ("Lista un directorio. El resultado ya viene CONTADO: "
                   "no cuentes tu, usa el numero que te da. Y cada nombre "
                   "va entre comillas porque una carpeta puede llevar "
                   "espacios: \"APPS STUDIOS CURSO\" es UNA, no tres.")
    args = {"path": "ruta ABSOLUTA, ej: C:/AI (dentro del sandbox)"}
    icono = "📂"

    def ejecutar(self, args, cwd):
        return list_dir(args.get("path", cwd), args.get("show_hidden", False))

    def para_humano(self, args):
        return f"📂 Listar: {args.get('path', '?')}"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        entries = r.get("entries", [])
        # La cuenta va en la PRIMERA linea. Enterrada al final el modelo se la
        # salta y se pone a contar el, que es donde fallaba. Y la ruta absoluta
        # tambien: sin ella, un "crea una carpeta AHI" despues de listar es una
        # adivinanza.
        cabecera = (f"En {r.get('path', '?')} hay {r.get('dirs', 0)} carpeta(s) "
                    f"y {r.get('files', 0)} archivo(s).")
        if not entries:
            return cabecera + " Esta vacio."
        # Una por linea y entre comillas: "APPS STUDIOS CURSO" es UNA carpeta,
        # y sin comillas el modelo la partio en tres.
        items = [f"{'[dir] ' if e['type'] == 'dir' else '[arc] '}\"{e['name']}\""
                 for e in entries]
        return cabecera + "\n" + self.recorte(items, 60, "entradas")

    def resumen(self, resultado):
        r = _r(resultado)
        entries = r.get("entries", [])
        if not entries:
            return "(directorio vacío)"
        return f"{r.get('count', len(entries))} items"


class FsRead(Herramienta):
    nombre = "fs_read"
    descripcion = ("Lee el contenido de un archivo de texto. Si es largo te "
                   "llega un trozo y se te dice con qué `start_line` SEGUIR "
                   "desde donde se cortó; subir `max_lines` no sirve para eso.")
    args = {"path": "string",
            "start_line": "int opcional · desde qué línea, para SEGUIR leyendo "
                          "un archivo que llegó cortado",
            "max_lines": "int opcional (default 500)"}
    icono = "📄"

    # LEER UN ARCHIVO TIENE POR UNICO TRABAJO ENTREGAR CONTENIDO.
    #
    # Las demas herramientas devuelven un resumen y 800 caracteres les sobran.
    # Aqui 800 son unas doce lineas: no es leer un archivo, es asomarse. Un .md
    # de notas corriente son dos o tres mil caracteres y tiene que caber de una
    # vez. El tope no se quita --volcar 26 KB en cada paso llena la ventana del
    # agente y el problema vuelve disfrazado-- pero se pone a la altura del
    # oficio.
    TOPE = 6000

    def ejecutar(self, args, cwd):
        return read_file(args.get("path", ""), int(args.get("start_line", 0)),
                         int(args.get("max_lines", 500)))

    def para_humano(self, args):
        return f"📄 Leer: {args.get('path', '?')}"

    def para_modelo(self, resultado, tope=None):
        """Y si corta, DICE COMO SEGUIR.

        EL 13 DE OCTUBRE DE 2026 Alfa pidio «muestrame el ROADMAP_20.md» y
        Violeta lo leyo diez veces seguidas. El mensaje de antes era:

            ... (truncado, 464 lineas total)

        Le decia que habia mas y no le decia como llegar. El modelo dedujo lo
        unico razonable --«me falta subir el limite»-- y subio `max_lines`, que
        no es lo que cortaba. Mismo trozo, otra vuelta, hasta que el
        presupuesto de repeticiones paro la tanda.

        Un recorte sin salida convierte a cualquier modelo en un bucle, y eso
        no es culpa del modelo. Es la misma regla del 15 de septiembre --«un
        recorte callado es peor que no enseñar nada»-- con un paso mas: no
        basta con decir cuanto falta, hay que decir como pedirlo.
        """
        r = _r(resultado)
        if r.get("binary"):
            return f"[binario, {r.get('size', 0)} bytes]"
        content = r.get("content", "")
        tope = self.TOPE if tope is None else tope

        total = r.get("total_lines") or 0
        desde = r.get("start_line") or 0
        dadas = len(content.splitlines())

        if len(content) > tope:
            content = content[:tope]
            # Las lineas que de verdad caben despues del corte, que no son las
            # que se leyeron: si se cuentan mal, el modelo relee lo mismo o se
            # salta un trozo.
            dadas = len(content.splitlines())
        siguiente = desde + dadas

        if siguiente < total:
            content += (f"\n\n[CORTADO AQUI. Te he dado las lineas "
                        f"{desde + 1}-{siguiente} de {total}. Para seguir desde "
                        f"donde se corto, vuelve a llamar a fs_read con "
                        f"start_line={siguiente}. Subir max_lines NO sirve.]")
        return content

    def resumen(self, resultado):
        r = _r(resultado)
        if r.get("binary"):
            return f"binario, {r.get('size', 0)} bytes"
        return f"{r.get('total_lines', 0)} líneas, {r.get('size', 0)} bytes"


class FsSearch(Herramienta):
    nombre = "fs_search"
    descripcion = ("Busca ARCHIVOS por nombre dentro de un directorio. Solo "
                   "nombres de archivo: para buscar TEXTO DENTRO de los "
                   "archivos —donde aparece o donde se define algo— es "
                   "fs_grep, y para saber algo del mundo es web_buscar.")
    args = {"path": "string", "pattern": "string", "max_results": "int opcional"}
    icono = "🔍"

    def ejecutar(self, args, cwd):
        return search_files(args.get("path", cwd), args.get("pattern", ""),
                            int(args.get("max_results", 100)))

    def para_humano(self, args):
        return f"🔍 Buscar '{args.get('pattern', '?')}' en {args.get('path', '?')}"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        results = r.get("results", [])
        return self.recorte(results, 20, "coincidencias", r.get("count", 0))

    def resumen(self, resultado):
        return f"{_r(resultado).get('count', 0)} resultados"


class FsGrep(Herramienta):
    """Buscar TEXTO dentro de los archivos. Ver `filesystem.grep_files`.

    LA DESCRIPCION SE NOMBRA CON FS_SEARCH A PROPOSITO, y al revés también.
    Las dos se llaman «buscar» y el modelo tiene que elegir entre ellas en un
    segundo: si la descripción no dice en qué se diferencian, elige a cara o
    cruz. Es el fallo del 7 de septiembre —`fs_list` tres veces en vez de
    `tareas_ver`— con otra ropa. Aquí van las palabras con las que Alfa
    pregunta de verdad: «dónde aparece», «dónde se define», «en qué archivo
    está», «busca en la carpeta».
    """

    nombre = "fs_grep"
    descripcion = ("Busca TEXTO DENTRO de los archivos de una carpeta y te dice "
                   "archivo y numero de linea. Es la que se usa cuando Alfa "
                   "pregunta donde aparece algo, donde se define una funcion o "
                   "variable, en que archivo esta escrita una frase, o te pide "
                   "buscar dentro del codigo. Lee UTF-8, se salta binarios y "
                   "__pycache__. Para buscar por NOMBRE de archivo es fs_search, "
                   "no esta.")
    args = {"path": "carpeta o archivo donde buscar (absoluta; si falta, el directorio de trabajo)",
            "texto": "el texto que hay que encontrar dentro de los archivos",
            "extension": "opcional, para mirar solo un tipo: py, js, md",
            "max_results": "int opcional, por defecto 60"}
    icono = "🔎"

    def _texto(self, args) -> str:
        # El modelo lo llama de cuatro maneras distintas y todas quieren lo
        # mismo. Rechazarle el sinonimo le cuesta un paso y no ensena nada.
        for clave in ("texto", "patron", "consulta", "pattern", "query"):
            v = str(args.get(clave) or "").strip()
            if v:
                return v
        return ""

    def ejecutar(self, args, cwd):
        return grep_files(
            str(args.get("path") or cwd),
            self._texto(args),
            max_results=int(args.get("max_results", 60) or 60),
            ignorar_caso=str(args.get("ignorar_caso", "1")).lower() not in ("0", "false", "no"),
            extension=str(args.get("extension") or ""),
        )

    def para_humano(self, args):
        return f"🔎 Buscar el texto '{self._texto(args)[:40]}' en {args.get('path', '?')}"

    def para_modelo(self, resultado, tope=1600):
        r = _r(resultado)
        if not r.get("success"):
            return r.get("error", "falló")
        if not r.get("count"):
            return (f"No aparece «{r.get('texto')}» en ningún archivo de "
                    f"{r.get('path')} ({r.get('revisados', 0)} revisados). "
                    f"No te lo inventes: si esperabas encontrarlo, prueba con "
                    f"otra palabra o en otra carpeta.")
        lineas = [f"{h['archivo']}:{h['linea']}: {h['texto']}"
                  for h in r.get("results", [])]
        return (f"«{r.get('texto')}» aparece {r.get('count')} vez/veces:\n"
                + self.recorte(lineas, 25, "coincidencias", r.get("count", 0)))[:tope]

    def resumen(self, resultado):
        r = _r(resultado)
        if not r.get("success"):
            return r.get("error", "falló")
        n = r.get("count", 0)
        donde = len({h["archivo"] for h in r.get("results", [])})
        return (f"{n} coincidencia(s) en {donde} archivo(s)" if n
                else f"sin coincidencias ({r.get('revisados', 0)} archivos revisados)")


class FsCwd(Herramienta):
    nombre = "fs_cwd"
    descripcion = "Devuelve el directorio de trabajo actual del agente."
    args = {}
    icono = "📍"

    def ejecutar(self, args, cwd):
        return {"success": True, "cwd": cwd}

    def para_humano(self, args):
        return "📍 Mirar en qué directorio estoy"

    def para_modelo(self, resultado, tope=800):
        return f"cwd: {_r(resultado).get('cwd', '?')}"

    def resumen(self, resultado):
        return _r(resultado).get("cwd", "?")


class FsMkdir(Herramienta):
    nombre = "fs_mkdir"
    descripcion = ("Crea un directorio. La ruta tiene que ser ABSOLUTA: si "
                   "pones solo el nombre acaba colgando del directorio de "
                   "trabajo, que casi nunca es donde Alfa queria. Si te "
                   "dice 'crea una carpeta ahi', 'ahi' es la ruta que "
                   "acabas de listar, no tu cwd.")
    args = {"path": "ruta ABSOLUTA, ej: C:/AI/MiCarpeta"}
    pide_permiso = True
    icono = "📁"

    def ejecutar(self, args, cwd):
        return mkdir(args.get("path", ""), bool(args.get("parents", True)))

    def para_humano(self, args):
        return f"📁 Crear dir: {args.get('path', '?')}"

    def para_modelo(self, resultado, tope=800):
        return f"OK ({_r(resultado).get('path')})"

    def resumen(self, resultado):
        return f"creado: {_r(resultado).get('path')}"


class FsWrite(Herramienta):
    nombre = "fs_write"
    descripcion = ("Crea o sobrescribe un archivo. Ruta ABSOLUTA: con una "
                   "relativa el archivo acaba en el directorio de trabajo "
                   "y no donde Alfa lo pidio.")
    args = {"path": "ruta ABSOLUTA", "content": "string"}
    pide_permiso = True
    icono = "✏️"

    def ejecutar(self, args, cwd):
        return write_file(args.get("path", ""), args.get("content", ""),
                          bool(args.get("overwrite", True)))

    def para_humano(self, args):
        size = len(args.get("content", ""))
        return f"✏️ Escribir {size} chars → {args.get('path', '?')}"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        return f"OK ({'sobrescrito' if r.get('overwritten') else 'creado'}, {r.get('size', 0)} chars)"

    def resumen(self, resultado):
        r = _r(resultado)
        return f"{'Sobrescrito' if r.get('overwritten') else 'Creado'} ({r.get('size', 0)} chars)"


class FsEdit(Herramienta):
    nombre = "fs_edit"
    descripcion = "Edita un archivo reemplazando un fragmento exacto por otro."
    args = {"path": "string", "old_text": "string", "new_text": "string",
            "replace_all": "bool opcional"}
    pide_permiso = True
    icono = "🔧"

    def ejecutar(self, args, cwd):
        return edit_file(args.get("path", ""), args.get("old_text", ""),
                         args.get("new_text", ""), bool(args.get("replace_all", False)))

    def para_humano(self, args):
        return f"🔧 Editar: {args.get('path', '?')}"

    def para_modelo(self, resultado, tope=800):
        return f"OK ({_r(resultado).get('replacements', 0)} reemplazos)"

    def resumen(self, resultado):
        return f"{_r(resultado).get('replacements', 0)} reemplazos"


class FsDelete(Herramienta):
    nombre = "fs_delete"
    descripcion = "Borra un archivo o directorio. IRREVERSIBLE."
    args = {"path": "string"}
    pide_permiso = True
    icono = "🗑️"

    def ejecutar(self, args, cwd):
        return borrar(args.get("path", ""), confirm=True)

    def para_humano(self, args):
        return f"🗑️ BORRAR: {args.get('path', '?')}"

    def para_modelo(self, resultado, tope=800):
        return f"OK ({_r(resultado).get('deleted')})"

    def resumen(self, resultado):
        return f"borrado ({_r(resultado).get('deleted')})"


# En el orden en que estaban en AGENT_TOOLS, para que el prompt no cambie.
# `fs_grep` va pegada a `fs_search` y no al final: son las dos «buscar» y el
# modelo las lee seguidas, que es justo cuando puede comparar sus descripciones
# y elegir bien. Añadida el 21-sep-2026.
TODAS = [FsList(), FsRead(), FsSearch(), FsGrep(), FsCwd(), FsMkdir(),
         FsWrite(), FsEdit(), FsDelete()]
