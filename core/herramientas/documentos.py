"""Las herramientas de documentos: leer lo que no es texto, y buscar dentro.

Lo que hacen posible, dicho en una frase: que Alfa pueda soltarle un PDF de 200
paginas y preguntarle por una clausula.

POR QUE SON TRES Y NO UNA. La tentacion es «lee este PDF», y con un PDF de 9,2
millones de caracteres —medido, uno suyo— eso no cabe ni de lejos en los 32.768
tokens de ventana. Asi que el trabajo se parte:

    doc_guardar   convierte, trocea y deja el documento listo
    doc_buscar    saca SOLO los trozos que hacen falta
    doc_lista     que hay guardado

El modelo nunca ve el documento entero. Ve seis trozos con su procedencia, que
es lo que cabe y lo que hace falta.
"""
from __future__ import annotations

from .base import Herramienta


def _r(resultado: dict) -> dict:
    return resultado.get("result", resultado) if isinstance(resultado, dict) else {}


class DocGuardar(Herramienta):
    nombre = "doc_guardar"
    descripcion = ("Lee un documento que NO es texto plano —.pdf, .docx, .xlsx, "
                   ".pptx, .epub, .odt, .rtf— y lo deja guardado y buscable. "
                   "Usala cuando Alfa te pase un archivo de esos, ANTES de "
                   "intentar contestar sobre el.")
    args = {"ruta": "ruta ABSOLUTA del archivo"}
    pide_permiso = True
    icono = "\U0001f4d6"

    def ejecutar(self, args, cwd):
        from ..documentos import guardar
        return guardar(args.get("ruta", ""))

    def para_humano(self, args):
        return f"\U0001f4d6 Leer y guardar: {args.get('ruta', '?')}"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        if not r.get("success"):
            return r.get("error", "no pude leerlo")
        return (f"Guardado «{r.get('nombre')}»: {r.get('caracteres', 0)} "
                f"caracteres en {r.get('trozos', 0)} trozos. Ahora puedes "
                f"buscar dentro con doc_buscar.")

    def resumen(self, resultado):
        r = _r(resultado)
        return r.get("error") or f"{r.get('trozos', 0)} trozos"


class DocBuscar(Herramienta):
    nombre = "doc_buscar"
    descripcion = ("Busca dentro de los documentos que Alfa te ha dado. Devuelve "
                   "solo los trozos que encajan, con el archivo y el apartado de "
                   "donde salen. Usala SIEMPRE que pregunte algo que pueda estar "
                   "en un documento suyo, en vez de contestar de memoria.")
    args = {"consulta": "que buscar, en palabras",
            "documento": "ruta de UN documento, opcional; vacio busca en todos"}
    icono = "\U0001f50e"

    def ejecutar(self, args, cwd):
        from ..documentos import buscar
        return buscar(args.get("consulta", ""), 6, args.get("documento", ""))

    def para_humano(self, args):
        return f"\U0001f50e Buscar en los documentos: {args.get('consulta', '?')}"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        res = r.get("resultados", [])
        if not res:
            return (f"(no encontre nada sobre «{r.get('consulta','')}» en los "
                    f"{r.get('de', 0)} trozos guardados)")
        # CON LA PROCEDENCIA, siempre. Sin ella el modelo mezcla lo que dice un
        # documento con lo que dice otro y contesta una media que no esta en
        # ninguno — y Alfa no puede comprobar nada.
        partes = []
        for x in res:
            cabecera = x["nombre"] + (f" › {x['titulo']}" if x.get("titulo") else "")
            partes.append(f"[{cabecera}]\n{x['texto']}")
        return "\n\n".join(partes)

    def resumen(self, resultado):
        return f"{len(_r(resultado).get('resultados', []))} trozo(s)"


class DocLista(Herramienta):
    nombre = "doc_lista"
    descripcion = ("Que documentos tienes guardados y buscables. Usala cuando "
                   "Alfa pregunte que has leido, o antes de decir que no tienes "
                   "algo.")
    args = {}
    icono = "\U0001f4da"

    def ejecutar(self, args, cwd):
        from ..documentos import documentos
        return {"success": True, "documentos": documentos()}

    def para_humano(self, args):
        return "\U0001f4da Ver que documentos hay guardados"

    def para_modelo(self, resultado, tope=800):
        docs = _r(resultado).get("documentos", [])
        if not docs:
            return "(no hay ningun documento guardado todavia)"
        return self.recorte(
            [f"- {d['nombre']} ({d['trozos']} trozos, {d['caracteres']} car)"
             for d in docs], 30, "documentos")

    def resumen(self, resultado):
        return f"{len(_r(resultado).get('documentos', []))} documento(s)"


TODAS = [DocGuardar(), DocBuscar(), DocLista()]
