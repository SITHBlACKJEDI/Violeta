"""Leer cualquier documento, trocearlo, y encontrar el trozo que hace falta.

POR QUÉ LAS TRES COSAS SON UNA SOLA PIEZA

Alfa pidió que Violeta leyera `.docx`, `.pdf`, `.xlsx` y lo demás. Convertir es
lo fácil y ya está resuelto por `anydoc`. **El problema es el tamaño.**

Medido el 15 de septiembre con un PDF suyo de 9,2 MB: salieron **9,2 millones
de caracteres**. La ventana del modelo son 32.768 tokens, o sea unos 130.000
caracteres. El documento entero es **setenta veces** lo que cabe.

Así que un botón de «leer PDF» sin trocear no es media función: es una función
que cuelga Violeta con el primer archivo de verdad. Por eso van juntas.

CÓMO SE TROCEA, Y POR QUÉ ASÍ

Por **títulos** primero. Un documento ya viene troceado por su autor —capítulos,
secciones, apartados— y esa división es mejor que cualquiera que inventemos:
respeta el significado. `anydoc` devuelve markdown, así que los títulos llegan
como `#`, `##`, `###`.

Cuando una sección sigue siendo demasiado grande se parte por párrafos, nunca a
mitad de frase. Y cada trozo se queda con **su ruta de títulos**: un fragmento
que dice «el plazo es de 30 días» no significa nada; «Contrato › Rescisión ›
Plazos: el plazo es de 30 días» sí.

POR QUÉ NO HAY EMBEDDINGS

Sería lo estándar y aquí no cabe. Un modelo de embeddings es un segundo modelo
en memoria, y en esta máquina el primero ya llena la tarjeta: el 15 de
septiembre, dos modelos a la vez dejaron 1,67 GB libres de 32 y la velocidad
cayó de 24 a 2,29 tok/s.

Así que se busca por palabras, con BM25, que es lo que usaban los buscadores
antes de los vectores y sigue funcionando muy bien cuando la consulta y el
documento comparten vocabulario — que es el caso cuando alguien busca dentro de
SU propio documento. Es stdlib pura y cuesta milisegundos.

LA REGLA DURA DEL OCR

`anydoc` puede mandar un PDF escaneado a un servicio de pago de Firecrawl.
**Nunca se activa.** Un PDF sin texto se avisa y se acabó. Está aquí y no sólo
en la documentación porque las reglas que viven en un README se rompen solas.
"""
from __future__ import annotations

import json
import math
import os
import re
import unicodedata
from collections import Counter
from pathlib import Path

_POR_DEFECTO = Path(__file__).parent.parent / "data" / "documentos.jsonl"

# Lo que mide un trozo. Sale de una cuenta y no del gusto: con 32.768 tokens de
# ventana caben unos 130.000 caracteres, de los que el prompt de sistema y la
# conversación se llevan la mitad. Doce trozos de mil caracteres son 12.000:
# sitio de sobra para que el modelo vea varios sin ahogar el resto.
TROZO = 1000
TROZO_MAX = 1800          # antes de partir por párrafos aunque sea una sección
SOLAPE = 120              # arrastra el final del anterior: una frase cortada
                          # por el borde aparece entera en uno de los dos

_PALABRA = re.compile(r"[0-9a-záéíóúüñ]+", re.I)

# Palabras que aparecen en todo y no distinguen nada. No es una lista de
# «palabras prohibidas»: BM25 ya las castiga solo por frecuentes. Están aquí
# para no gastar el presupuesto de la consulta en ellas.
VACIAS = {
    "de", "la", "que", "el", "en", "y", "a", "los", "del", "se", "las", "por",
    "un", "para", "con", "no", "una", "su", "al", "lo", "como", "mas", "pero",
    "sus", "le", "ya", "o", "este", "si", "porque", "esta", "entre", "cuando",
    "muy", "sin", "sobre", "tambien", "me", "hasta", "hay", "donde", "quien",
    "desde", "todo", "nos", "durante", "todos", "uno", "les", "ni", "contra",
    "otros", "ese", "eso", "ante", "ellos", "e", "esto", "mi", "antes", "algunos",
    "the", "of", "and", "to", "in", "is", "it", "for", "on", "with", "as", "at",
}


def _plano(texto: str) -> str:
    """Minúsculas y sin acentos: buscar «codigo» encuentra «código»."""
    sin = unicodedata.normalize("NFD", str(texto or ""))
    return "".join(c for c in sin if unicodedata.category(c) != "Mn").lower()


def _palabras(texto: str) -> list[str]:
    return [p for p in _PALABRA.findall(_plano(texto))
            if len(p) > 1 and p not in VACIAS]


def _ruta() -> Path:
    base = os.environ.get("VIOLETA_DATA_DIR")
    return Path(base) / "documentos.jsonl" if base else _POR_DEFECTO


# ─────────────────────────────────────────────────────────────── convertir

class SinTexto(Exception):
    """El archivo no tiene texto que sacar: escaneado, o vacío."""


def convertir(ruta: str) -> str:
    """El documento, en markdown. Sin salir a internet jamás.

    `anydoc` lee `.docx`, `.pdf`, `.xlsx`, `.pptx`, `.epub`, `.odt`, `.rtf` y
    `.csv` localmente. Lo único que sale a la red es su OCR de pago, y aquí no
    se pide nunca: un PDF escaneado levanta `SinTexto` y Alfa se entera, en vez
    de recibir una factura o un resumen de nada.
    """
    p = Path(ruta)
    if not p.is_file():
        raise SinTexto(f"No existe: {ruta}")

    # Lo que ya es texto no pasa por el conversor: es más rápido y evita que
    # una librería decida cosas raras sobre un .md que ya está bien.
    if p.suffix.lower() in (".md", ".markdown", ".txt", ".rst", ".mmd"):
        return p.read_text(encoding="utf-8", errors="replace")

    try:
        import anydoc
    except ImportError as e:
        raise SinTexto(
            "Falta la librería que lee documentos. Instálala con: "
            "pip install firecrawl-anydoc") from e

    try:
        # SIN el argumento de OCR. Se deja explícito en el comentario porque la
        # ausencia de una llamada no se ve al leer el código, y es una decisión.
        texto = anydoc.to_markdown(str(p))
    except Exception as e:
        nombre = type(e).__name__
        if "Ocr" in nombre or "Hosted" in nombre:
            raise SinTexto(
                f"«{p.name}» son imágenes escaneadas, no texto. Se podría leer "
                f"con OCR, pero ese servicio es de pago y no lo uso.") from e
        raise SinTexto(f"No pude leer «{p.name}»: {nombre}") from e

    if not (texto or "").strip():
        raise SinTexto(
            f"«{p.name}» no tiene texto que sacar. Si es un PDF, probablemente "
            f"sean imágenes escaneadas.")
    return texto


# ───────────────────────────────────────────────────────────────── trocear

_TITULO = re.compile(r"^(#{1,6})\s+(.*)$")


def trocear(texto: str, fuente: str = "") -> list[dict]:
    """Los trozos, cada uno con su ruta de títulos.

    La ruta es lo que convierte un fragmento suelto en algo útil. «El plazo es
    de 30 días» no dice nada; «Contrato › Rescisión › Plazos» delante, sí.
    """
    lineas = (texto or "").splitlines()
    fuera: list[dict] = []
    pila: list[str] = []          # los títulos abiertos, por nivel
    buffer: list[str] = []
    desde = 0
    pos = 0

    def cerrar(hasta: int):
        cuerpo = "\n".join(buffer).strip()
        buffer.clear()
        if not cuerpo:
            return
        for trozo in _partir(cuerpo):
            fuera.append({
                "fuente": fuente,
                "titulo": " › ".join(pila),
                "texto": trozo,
                "desde": desde,
                "hasta": hasta,
                "n": len(fuera),
            })

    for linea in lineas:
        m = _TITULO.match(linea)
        if m:
            cerrar(pos)
            nivel = len(m.group(1))
            del pila[nivel - 1:]
            pila.append(m.group(2).strip())
            desde = pos
        else:
            buffer.append(linea)
        pos += len(linea) + 1
    cerrar(pos)
    return fuera


def _partir(cuerpo: str) -> list[str]:
    """Una sección grande, en trozos que no cortan frases.

    Se parte por párrafos, y sólo si un párrafo suelto pasa del máximo se corta
    por frases. Cortar a mitad de frase hace que los dos trozos mientan: el
    primero acaba en una idea incompleta y el segundo empieza sin sujeto.
    """
    if len(cuerpo) <= TROZO_MAX:
        return [cuerpo]
    fuera, actual = [], ""
    for parrafo in re.split(r"\n\s*\n", cuerpo):
        parrafo = parrafo.strip()
        if not parrafo:
            continue
        if len(actual) + len(parrafo) + 2 <= TROZO:
            actual = (actual + "\n\n" + parrafo).strip()
            continue
        if actual:
            fuera.append(actual)
            # El solape: la última frase del anterior abre el siguiente, para
            # que una idea partida por el borde esté entera en alguno.
            actual = actual[-SOLAPE:] if SOLAPE else ""
        while len(parrafo) > TROZO_MAX:
            corte = parrafo.rfind(". ", 0, TROZO_MAX)
            if corte < TROZO_MAX // 3:
                corte = TROZO_MAX
            fuera.append((actual + "\n\n" + parrafo[:corte + 1]).strip())
            parrafo = parrafo[corte + 1:].strip()
            actual = ""
        actual = (actual + "\n\n" + parrafo).strip()
    if actual.strip():
        fuera.append(actual.strip())
    return fuera


# ────────────────────────────────────────────────────────── el almacén

_CACHE: dict = {"mtime": 0.0, "trozos": []}


def _cargar() -> list[dict]:
    """Los trozos en memoria, releídos sólo si el archivo cambió.

    Sin la caché, cada búsqueda leería el archivo entero: con un PDF grande
    troceado son miles de líneas, y la búsqueda es lo que se hace muchas veces.
    Con ella, se paga una vez y se compara un `mtime`, que cuesta microsegundos.
    """
    p = _ruta()
    try:
        mtime = p.stat().st_mtime
    except OSError:
        _CACHE["mtime"], _CACHE["trozos"] = 0.0, []
        return []
    if mtime == _CACHE["mtime"]:
        return _CACHE["trozos"]
    trozos = []
    try:
        with p.open(encoding="utf-8") as fh:
            for linea in fh:
                linea = linea.strip()
                if not linea:
                    continue
                try:
                    trozos.append(json.loads(linea))
                except Exception:
                    continue          # una línea rota no se lleva el resto
    except OSError:
        pass
    _CACHE["mtime"], _CACHE["trozos"] = mtime, trozos
    return trozos


def guardar(ruta: str) -> dict:
    """Convierte un documento, lo trocea y lo deja listo para buscar.

    Si ese archivo ya estaba, se reemplaza: guardar dos veces el mismo
    documento tiene que dar UNA copia, no dos. Es lo que pasa cuando alguien
    corrige un contrato y lo vuelve a soltar.
    """
    fuente = str(Path(ruta).resolve())
    try:
        texto = convertir(fuente)
    except SinTexto as e:
        return {"success": False, "error": str(e)}

    trozos = trocear(texto, fuente)
    if not trozos:
        return {"success": False,
                "error": f"«{Path(fuente).name}» no dio ningún trozo con texto."}

    otros = [t for t in _cargar() if t.get("fuente") != fuente]
    p = _ruta()
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as fh:
        for t in otros + trozos:
            fh.write(json.dumps(t, ensure_ascii=False) + "\n")
    _CACHE["mtime"] = 0.0          # forzar relectura

    return {"success": True, "fuente": fuente, "nombre": Path(fuente).name,
            "trozos": len(trozos), "caracteres": len(texto),
            "reemplazado": len(_cargar()) - len(otros) != len(trozos)}


def olvidar(ruta: str = "") -> dict:
    """Quita un documento del almacén. Sin ruta, los quita todos."""
    if not ruta:
        try:
            _ruta().unlink()
        except OSError:
            pass
        _CACHE["mtime"], _CACHE["trozos"] = 0.0, []
        return {"success": True, "quitados": "todos"}
    fuente = str(Path(ruta).resolve())
    quedan = [t for t in _cargar() if t.get("fuente") != fuente]
    with _ruta().open("w", encoding="utf-8") as fh:
        for t in quedan:
            fh.write(json.dumps(t, ensure_ascii=False) + "\n")
    _CACHE["mtime"] = 0.0
    return {"success": True, "quitados": Path(fuente).name}


def documentos() -> list[dict]:
    """Qué hay guardado, uno por archivo."""
    por_fuente: dict = {}
    for t in _cargar():
        f = t.get("fuente", "?")
        d = por_fuente.setdefault(f, {"fuente": f, "nombre": Path(f).name,
                                      "trozos": 0, "caracteres": 0})
        d["trozos"] += 1
        d["caracteres"] += len(t.get("texto", ""))
    return sorted(por_fuente.values(), key=lambda x: x["nombre"].lower())


# ────────────────────────────────────────────────────────────── buscar

# Las dos constantes de BM25. No son mágicas y tienen significado:
#   k1  cuánto vale repetir una palabra. Alto = repetir mucho puntúa mucho.
#   b   cuánto se castiga que el trozo sea largo. 0,75 es el valor clásico.
BM25_K1 = 1.5
BM25_B = 0.75


def buscar(consulta: str, tope: int = 8, fuente: str = "") -> dict:
    """Los trozos que mejor encajan, con su procedencia.

    BM25 y no «cuántas veces aparece la palabra»: una palabra que sale en TODOS
    los trozos no distingue nada —«contrato» dentro de un contrato— y una que
    sale en dos vale mucho. Esa es exactamente la diferencia que hace que el
    resultado sea útil, y es lo que cuenta la parte `idf` de la fórmula.
    """
    términos = _palabras(consulta)
    trozos = [t for t in _cargar()
              if not fuente or t.get("fuente") == fuente]
    if not términos or not trozos:
        return {"success": True, "consulta": consulta, "resultados": [],
                "de": len(trozos)}

    bolsas = [Counter(_palabras(t.get("texto", "") + " " + t.get("titulo", "")))
              for t in trozos]
    largos = [sum(b.values()) or 1 for b in bolsas]
    medio = sum(largos) / len(largos)

    # En cuántos trozos sale cada término: lo que le da su peso.
    en_cuantos = Counter()
    for b in bolsas:
        for t in set(términos):
            if b.get(t):
                en_cuantos[t] += 1

    n = len(trozos)
    puntuados = []
    for i, bolsa in enumerate(bolsas):
        punto = 0.0
        for t in términos:
            f = bolsa.get(t, 0)
            if not f:
                continue
            idf = math.log(1 + (n - en_cuantos[t] + 0.5) / (en_cuantos[t] + 0.5))
            norma = 1 - BM25_B + BM25_B * largos[i] / medio
            punto += idf * (f * (BM25_K1 + 1)) / (f + BM25_K1 * norma)
        if punto > 0:
            puntuados.append((punto, i))

    puntuados.sort(reverse=True)
    fuera = []
    for punto, i in puntuados[:max(1, tope)]:
        t = trozos[i]
        fuera.append({
            "nombre": Path(t.get("fuente", "")).name,
            "fuente": t.get("fuente", ""),
            "titulo": t.get("titulo", ""),
            "texto": t.get("texto", ""),
            "punto": round(punto, 2),
        })
    return {"success": True, "consulta": consulta, "resultados": fuera,
            "de": n}


def para_el_modelo(consulta: str, tope: int = 6, fuente: str = "") -> str:
    """Los trozos, listos para meter en el prompt, CON su procedencia.

    La procedencia no es adorno: sin ella, el modelo mezcla lo que dice un
    documento con lo que dice otro y contesta una media que no está en ninguno.
    Y Alfa no puede comprobar nada.
    """
    r = buscar(consulta, tope, fuente)
    if not r["resultados"]:
        return (f"(no encontré nada sobre «{consulta}» en los {r['de']} trozos "
                f"guardados)")
    partes = []
    for x in r["resultados"]:
        cabecera = x["nombre"] + (f" › {x['titulo']}" if x["titulo"] else "")
        partes.append(f"[{cabecera}]\n{x['texto']}")
    return "\n\n".join(partes)
