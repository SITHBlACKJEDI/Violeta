# -*- coding: utf-8 -*-
"""El segundo cerebro: una wiki que Violeta escribe y mantiene.

EL MÉTODO, EN UNA FRASE. En vez de darle los documentos al modelo cada vez que
preguntas, el modelo **escribe una vez una wiki y la mantiene**. Después
preguntas a la wiki. Es el patrón LLM-wiki de Karpathy, adaptado a una máquina
de 32 GB que va a 24 tok/s.

    <raíz>/<cerebro>/
        VIOLETA.md          las reglas de ESTE cerebro
        raw/                los documentos de Alfa
        wiki/
            index.md        cada página, con una línea de qué tiene
            log.md          qué se ingirió, qué se escribió, qué se corrigió
            conceptos/ casos/ fuentes/

LO QUE HACE QUE FUNCIONE NO SON LAS PÁGINAS: ES EL ÍNDICE. Es pequeño, cabe en
el prompt, y le dice al modelo qué página abrir. Sin él la wiki es otra carpeta
que hay que releer entera — que es exactamente el problema del que se venía
huyendo.

LAS TRES REGLAS, Y LAS TRES ESTÁN EN EL CÓDIGO Y NO EN UN DOCUMENTO

1. **`raw/` es sagrado.** Aquí se COPIA lo que trae Alfa y nada más. Ninguna
   función de escribir páginas puede apuntar ahí: `_dentro_de()` lo impide, no
   lo pide por favor. Si la wiki sale mal se borra `wiki/` y se reconstruye; si
   se tocara `raw/` se habría perdido el original.

2. **Cada afirmación lleva su cita.** `escribir_pagina()` **rechaza** una
   página sin una sola marca `[^1]`, y rechaza una marca que no tenga fuente
   detrás. El 15 de septiembre Violeta metió en una tabla dos modelos que Alfa
   no tiene y se inventó una diferencia de velocidad entre dos que están
   medidos empatados. Una página de wiki con eso dentro es **peor** que no
   tener wiki: se queda escrita, se reinyecta, y parece conocimiento
   acumulado. Lo que de las fuentes no sale, se escribe «no consta».

3. **Todo cambio va al `log.md`.** Es la pieza que todo el mundo se salta y la
   que hace esto auditable. Aquí además es donde se caza que se invente: si
   una página cambió y el log no dice por qué, pasó algo que nadie pidió.

ESTE MÓDULO NO LLAMA AL MODELO. A propósito. Es la estructura, la ingesta y la
cola de pendientes, y por eso se puede probar entera en milisegundos. Quien
escribe las páginas es el paso siguiente, y se apoya en esto.
"""
from __future__ import annotations

import json
import os
import re
import shutil
from datetime import datetime
from pathlib import Path

# Donde viven los cerebros. Dentro de la bóveda de Obsidian de Alfa —el formato
# es Markdown con enlaces `[[así]]`, así que Obsidian lo abre sin convertir nada
# y el grafo sale gratis— pero en **su propia subcarpeta**.
#
# No es manía de orden. `C:/AI/BUNKER/VIOLETA` ya existe: son las 32 notas
# escritas a mano, con su propio `VIOLETA.md`. Con la raíz puesta en la bóveda
# entera, crear el cerebro llamado «VIOLETA» —que es justo el primero que hay
# que hacer— habría escrito encima de esa nota. Un cerebro se puede borrar y
# reconstruir; una nota escrita a mano, no.
RAIZ_POR_DEFECTO = "C:/AI/BUNKER/cerebros"

CARPETAS = ("conceptos", "casos", "fuentes")

# La marca de cita. Es la nota al pie de Markdown, así que Obsidian la pinta
# como nota al pie y no como texto raro.
MARCA = re.compile(r"\[\^(\d+)\]")

# Lo que se escribe cuando de las fuentes no sale. Tiene que ser una cadena
# concreta y no «algo parecido»: es lo que distingue un hueco declarado de un
# hueco rellenado a ojo.
NO_CONSTA = "no consta"

MAX_NOMBRE = 80

# Quitarle al encabezado todo lo que no es el concepto. Medido el 16 de
# septiembre sobre los 35 documentos de Violeta: sin esto, los 288 candidatos
# salían «en 1 documento» **los 288**, porque `1. El suelo del avatar ✅ ·
# **11 de septiembre**` no se parece a nada aunque hable de lo mismo que el
# punto equivalente del otro archivo. La numeración, el emoji de estado y la
# fecha son del documento; el concepto es lo de en medio.
# `2.`, `3.65`, `2b.` — la numeración de cualquiera de los tres documentos.
_NUMERACION = re.compile(r"^\d+[a-zA-Z]?(?:\.\d+)*[.)]?$|^\d+[a-zA-Z]?(?:\.\d+)*[.)]\s+")
_ENLACE = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_ADORNOS = re.compile(r"[*`_~#]")
# Todo lo que no sea letra, número o los signos normales de una frase.
_SIMBOLOS = re.compile(r"[^\w\sáéíóúüñÁÉÍÓÚÜÑ,;:'\"()«»/+-]", re.UNICODE)
_LETRA = re.compile(r"[^\W\d_]", re.UNICODE)
# Una línea de la hoja de fuente: `- Título — 12 trozos`. El guión largo con
# espacios no aparece dentro de un encabezado real, y si apareciera sólo se
# perdería la cuenta de ese: el título seguiría bien.
_LINEA_TITULO = re.compile(r"^- (.+) — (\d+) trozos$")


def limpiar_titulo(titulo: str) -> str:
    """El concepto que hay dentro de un encabezado, con sus mayúsculas.

    UN ENCABEZADO NO ES UN CONCEPTO, y los tres documentos de Violeta lo
    escriben de tres maneras:

        `## 3.65 · Configuración por pestañas`     IDEAS
        `## 14. Configuración por pestañas ⬜`      CHECKLIST
        `## 1 · Qué es`                            SPEC

    El primer intento partía por `·` y se quedaba con lo de delante, «porque
    lo de detrás es contexto». Medido: salían doce candidatos llamados «1»,
    «2», «3»… El SPEC pone el número delante y el concepto detrás, justo al
    revés que la bitácora. Así que no se elige por posición: **se coge el
    primer trozo que tenga letras de verdad**, que funciona con los tres.
    """
    # EL ORDEN IMPORTA Y ME EQUIVOQUÉ UNA VEZ. El filtro de símbolos se come
    # el `·` y el `.`, que son justo por donde hay que partir y lo que marca
    # la numeración. Aplicado primero, dejaba «14 Configuración por pestañas»
    # y «1 Qué es»: los números seguían dentro y no coincidía nada.
    # Así que se parte primero, se quita la numeración después, y los emoji
    # al final.
    t = _ADORNOS.sub("", _ENLACE.sub(r"\1", titulo or ""))
    for trozo in t.split(" · "):
        trozo = _NUMERACION.sub("", " ".join(trozo.split()))
        trozo = " ".join(_SIMBOLOS.sub("", trozo).split()).strip(" ,;:.-")
        if _LETRA.search(trozo):
            return trozo
    return ""


def normalizar(titulo: str) -> str:
    """Lo mismo, para comparar: sin mayúsculas."""
    return limpiar_titulo(titulo).lower()


# --- Dónde está todo -------------------------------------------------------

def raiz() -> Path:
    return Path(os.environ.get("VIOLETA_CEREBROS", RAIZ_POR_DEFECTO))


def _limpio(nombre: str) -> str:
    """Un nombre de archivo que no se escapa de su carpeta.

    Un título de página lo propone el modelo, y un modelo que propone
    `../../../datos` no está atacando a nadie: está repitiendo un patrón que
    vio mil veces. Da igual la intención, el resultado es el mismo.
    """
    nombre = (nombre or "").strip().replace("\\", "/")
    nombre = nombre.split("/")[-1]                  # fuera cualquier ruta
    nombre = re.sub(r'[<>:"|?*\x00-\x1f]', "", nombre)
    nombre = nombre.strip(". ")                     # Windows odia los puntos finales
    return nombre[:MAX_NOMBRE].strip()


def _dentro_de(padre: Path, hijo: Path) -> bool:
    try:
        hijo.resolve().relative_to(padre.resolve())
        return True
    except (ValueError, OSError):
        return False


def ruta(cerebro: str) -> Path:
    return raiz() / _limpio(cerebro)


def existe(cerebro: str) -> bool:
    c = _limpio(cerebro)
    return bool(c) and (ruta(c) / "wiki").is_dir()


# --- Crear -----------------------------------------------------------------

PORTADA = """---
cerebro: {nombre}
creado: {fecha}
---

# {nombre}

{sobre}

## Cómo se trabaja en este cerebro

- `raw/` son los documentos originales. **No se tocan.**
- `wiki/` lo escribe Violeta. Si sale mal, se borra y se reconstruye.
- **Cada afirmación lleva su cita.** Lo que de las fuentes no sale, se escribe
  «{no_consta}». Una página con un dato inventado es peor que no tener página.
- Todo cambio queda en `wiki/log.md`.

El índice de `wiki/index.md` es lo que entra en el prompt. Las páginas, no.
"""


def crear(nombre: str, sobre: str = "") -> dict:
    """Levanta un cerebro vacío. No pisa uno que ya exista."""
    limpio = _limpio(nombre)
    if not limpio:
        return {"success": False, "error": "El cerebro necesita un nombre."}
    base = ruta(limpio)
    if existe(limpio):
        return {"success": False, "error": f"«{limpio}» ya existe.",
                "ruta": str(base)}
    # Y tampoco sobre una carpeta que ya tiene algo dentro aunque no sea un
    # cerebro. `crear` escribe `VIOLETA.md`: si la carpeta era de Alfa, eso es
    # pisarle un archivo suyo. Vale más un error molesto que un original menos.
    if base.is_dir() and any(base.iterdir()):
        return {"success": False, "ruta": str(base),
                "error": f"«{limpio}» ya es una carpeta con cosas dentro, y no "
                         f"es un cerebro. No escribo ahí: elige otro nombre."}

    (base / "raw").mkdir(parents=True, exist_ok=True)
    for c in CARPETAS:
        (base / "wiki" / c).mkdir(parents=True, exist_ok=True)

    (base / "VIOLETA.md").write_text(
        PORTADA.format(nombre=limpio, fecha=datetime.now().strftime("%Y-%m-%d"),
                       sobre=sobre.strip() or "_Sin descripción todavía._",
                       no_consta=NO_CONSTA),
        encoding="utf-8")
    (base / "wiki" / "log.md").write_text(
        f"# Registro de {limpio}\n\nQué se ingirió, qué se escribió, qué se "
        f"corrigió. En orden.\n\n", encoding="utf-8")
    _reconstruir_indice(limpio)
    anotar(limpio, "cerebro creado")
    return {"success": True, "cerebro": limpio, "ruta": str(base)}


def cerebros() -> list[dict]:
    """Los que hay, con lo que tiene cada uno. Barato: sólo cuenta archivos."""
    fuera = []
    r = raiz()
    if not r.is_dir():
        return fuera
    for d in sorted(r.iterdir()):
        if not (d / "wiki").is_dir():
            continue
        fuera.append({
            "cerebro": d.name,
            "documentos": len([f for f in (d / "raw").glob("*") if f.is_file()])
                          if (d / "raw").is_dir() else 0,
            "paginas": len(paginas(d.name)),
            "pendientes": len(pendientes(d.name)),
        })
    return fuera


# --- El registro -----------------------------------------------------------

def anotar(cerebro: str, que: str) -> None:
    """Al log. Nunca levanta: un registro que rompe lo que registra no sirve."""
    try:
        p = ruta(cerebro) / "wiki" / "log.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as fh:
            fh.write(f"- `{datetime.now().strftime('%Y-%m-%d %H:%M')}` {que}\n")
    except Exception:
        pass


# --- Ingerir ---------------------------------------------------------------

def ingerir(cerebro: str, origen: str, reemplazar: bool = False) -> dict:
    """Trae un documento de Alfa a `raw/` y lo deja buscable.

    Dos cosas pasan aquí y conviene no confundirlas: la COPIA, que es el
    original intacto y es lo que hace que la wiki se pueda tirar y rehacer; y
    el troceado con `documentos.py`, que es lo que permitirá luego encontrar
    los pasajes de un concepto para escribir su página.

    Reemplazar un documento **no se hace solo**. Alfa puede soltar dos veces el
    mismo nombre con contenidos distintos, y pisar el que había en silencio es
    perder el original — que es justo lo que `raw/` existe para evitar.
    """
    if not existe(cerebro):
        return {"success": False, "error": f"No hay un cerebro «{cerebro}»."}
    o = Path(origen)
    if not o.is_file():
        return {"success": False, "error": f"No encuentro «{origen}»."}

    destino = ruta(cerebro) / "raw" / _limpio(o.name)
    if destino.exists() and not reemplazar:
        if destino.read_bytes() == o.read_bytes():
            return {"success": True, "ya_estaba": True, "nombre": destino.name,
                    "mensaje": f"«{destino.name}» ya estaba, y es el mismo."}
        return {"success": False, "ya_estaba": True, "nombre": destino.name,
                "error": f"Ya hay un «{destino.name}» distinto en raw/. Si es "
                         f"una versión nueva, dilo con reemplazar."}

    shutil.copy2(o, destino)

    # Trocear. Si el formato no da texto, la copia se deshace: un raw/ con un
    # archivo que no se puede leer es una fuente que parece existir.
    try:
        from .documentos import guardar
        r = guardar(str(destino))
    except Exception as e:                                # pragma: no cover
        r = {"success": False, "error": str(e)}
    if not r.get("success"):
        try:
            destino.unlink()
        except OSError:
            pass
        return {"success": False, "error": r.get("error", "No pude leerlo.")}

    hoja = _hoja_de_fuente(cerebro, destino)
    anotar(cerebro, f"ingerido **{destino.name}** — {r['trozos']} trozos, "
                    f"{len(hoja)} títulos")
    return {"success": True, "cerebro": _limpio(cerebro), "nombre": destino.name,
            "ruta": str(destino), "trozos": r["trozos"], "titulos": len(hoja)}


def _hoja_de_fuente(cerebro: str, doc: Path) -> list[str]:
    """Una página por documento con sus títulos. La escribe el CÓDIGO.

    Esto no es síntesis y por eso no lleva citas: es el inventario mecánico de
    lo que hay dentro —qué títulos, cuántos trozos—, y es de donde sale la cola
    de pendientes. Va marcada como automática para que nadie la lea como si
    Violeta hubiera entendido algo.
    """
    from .documentos import trocear, convertir
    try:
        trozos = trocear(convertir(str(doc)), str(doc))
    except Exception:                                     # pragma: no cover
        trozos = []

    # Cuántos trozos hay bajo cada título. Es la segunda señal de la cola y
    # sale gratis aquí: de algo con cuarenta trozos hay mucho escrito; de algo
    # con uno, una línea. No dice qué es importante —para eso hay que leer—
    # pero sí de qué hay material para escribir una página.
    cuantos: dict[str, int] = {}
    titulos: list[str] = []
    for t in trozos:
        cabeza = (t.get("titulo") or "").split(" › ")[-1].strip()
        if not cabeza:
            continue
        if cabeza.lower() not in cuantos:
            titulos.append(cabeza)
        cuantos[cabeza.lower()] = cuantos.get(cabeza.lower(), 0) + 1

    p = ruta(cerebro) / "wiki" / "fuentes" / (_limpio(doc.stem) + ".md")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        "---\nautomatico: true\n"
        f"documento: {doc.name}\n"
        f"ingerido: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
        f"trozos: {len(trozos)}\n---\n\n"
        f"# {doc.stem}\n\n"
        "_Inventario automático: qué títulos trae el documento. No es un "
        "resumen y no lo ha leído nadie._\n\n## Títulos\n\n"
        + ("\n".join(f"- {t} — {cuantos[t.lower()]} trozos" for t in titulos)
           if titulos else "_Sin títulos: el documento no trae encabezados._")
        + "\n", encoding="utf-8")
    return titulos


# --- La cola de pendientes -------------------------------------------------

def pendientes(cerebro: str) -> list[dict]:
    """Qué merece una página y todavía no la tiene, **lo mejor primero**.

    SIN MODELO. Los candidatos son los encabezados de los documentos, que ya
    los saca `documentos.trocear`. «De esto hay texto y no hay página» es una
    pregunta que se contesta contando archivos y es verdad siempre.

    PERO UNA LISTA DE ENCABEZADOS NO ES UNA COLA. Se probó el 16 de septiembre
    con los documentos reales de Violeta: 35 documentos, **288 candidatos**, y
    los primeros eran «Lo que se arregló», «El patrón del día, otra vez» —
    títulos de sección de una bitácora, que como páginas de wiki no valen
    nada. A 45 segundos por página eso son tres horas y media escribiendo
    basura bien citada.

    LA SEÑAL, Y ES MECÁNICA: **un título que sale en varios documentos es un
    concepto; uno que sale en uno solo es una sección.** «Reposo» aparece en
    el SPEC, en el checklist y en dos notas; «Lo que se arregló» aparece en un
    diario y nada más. No hace falta entender nada para distinguirlos, sólo
    contar — y contar no se equivoca.

    No se filtra, se ORDENA. Un candidato de un solo documento puede ser
    perfectamente válido; lo que no puede es salir antes que uno de cuatro.
    """
    if not existe(cerebro):
        return []
    hechas = {normalizar(p) for p in paginas(cerebro)}

    donde: dict[str, list[str]] = {}
    tal_cual: dict[str, str] = {}
    trozos: dict[str, int] = {}
    for f in sorted((ruta(cerebro) / "wiki" / "fuentes").glob("*.md")):
        dentro = False
        for linea in f.read_text(encoding="utf-8").splitlines():
            if linea.strip() == "## Títulos":
                dentro = True
                continue
            if not dentro or not linea.startswith("- "):
                continue
            m = _LINEA_TITULO.match(linea)
            t, n = (m.group(1), int(m.group(2))) if m else (linea[2:].strip(), 1)
            clave = normalizar(t)
            if not clave or clave in hechas:
                continue
            tal_cual.setdefault(clave, limpiar_titulo(t))
            trozos[clave] = trozos.get(clave, 0) + n
            if f.stem not in donde.setdefault(clave, []):
                donde[clave].append(f.stem)

    fuera = [{"titulo": tal_cual[c], "en": len(d), "trozos": trozos[c], "de": d[:4]}
             for c, d in donde.items()]
    # Primero por cuántos documentos lo mencionan, luego por cuánto texto hay.
    # Y a igualdad, alfabético: que la cola no baile entre dos llamadas.
    fuera.sort(key=lambda x: (-x["en"], -x["trozos"], x["titulo"].lower()))
    return fuera


# --- Las páginas -----------------------------------------------------------

def paginas(cerebro: str) -> list[str]:
    """Las que escribió el modelo. `fuentes/` no cuenta: es inventario."""
    base = ruta(cerebro) / "wiki"
    if not base.is_dir():
        return []
    fuera = []
    for c in ("conceptos", "casos"):
        fuera += [p.stem for p in sorted((base / c).glob("*.md"))]
    return fuera


def _ruta_pagina(cerebro: str, titulo: str, carpeta: str) -> Path | None:
    if carpeta not in CARPETAS:
        return None
    nombre = _limpio(titulo)
    if not nombre:
        return None
    wiki = ruta(cerebro) / "wiki"
    p = wiki / carpeta / (nombre + ".md")
    # El cinturón después de los tirantes: `_limpio` ya quitó la ruta, y aun
    # así se comprueba que el resultado cae dentro. Lo que protege `raw/` no
    # puede depender de que una expresión regular esté bien escrita.
    return p if _dentro_de(wiki, p) else None


def escribir_pagina(cerebro: str, titulo: str, cuerpo: str,
                    fuentes: list[str] | None = None,
                    carpeta: str = "conceptos", resumen: str = "") -> dict:
    """Guarda una página. **Sin citas no se guarda.**

    Ésta es la regla que no se negocia, y está aquí y no en un documento que
    el modelo tendría que acordarse de leer. Dos comprobaciones:

    · una página sin una sola marca `[^n]` —y que tampoco diga «no consta»— es
      texto que suena bien y no se puede comprobar. No entra.
    · una marca sin fuente detrás es peor que ninguna: parece comprobada.

    El precio es páginas más cortas y con huecos declarados. Ese precio es
    exactamente lo que las hace fiables.
    """
    fuentes = [f.strip() for f in (fuentes or []) if f and f.strip()]
    cuerpo = (cuerpo or "").strip()
    if not cuerpo:
        return {"success": False, "error": "La página está vacía."}

    p = _ruta_pagina(cerebro, titulo, carpeta)
    if p is None:
        return {"success": False,
                "error": f"«{titulo}» no es un nombre de página válido, o "
                         f"«{carpeta}» no es una carpeta de la wiki."}
    if not existe(cerebro):
        return {"success": False, "error": f"No hay un cerebro «{cerebro}»."}

    marcas = {int(m) for m in MARCA.findall(cuerpo)}
    if not marcas and NO_CONSTA not in cuerpo.lower():
        return {"success": False, "error":
                f"Esta página no cita nada. Cada afirmación lleva su `[^1]`, y "
                f"lo que de las fuentes no salga se escribe «{NO_CONSTA}»."}
    huerfanas = sorted(m for m in marcas if not 1 <= m <= len(fuentes))
    if huerfanas:
        return {"success": False, "error":
                f"Las citas {huerfanas} no tienen fuente detrás. Hay "
                f"{len(fuentes)} fuentes. Una cita que no lleva a ningún sitio "
                f"es peor que ninguna: parece comprobada."}

    nueva = not p.exists()
    cita_md = "\n".join(f"[^{i}]: {f}" for i, f in enumerate(fuentes, 1))
    p.write_text(
        f"---\ncerebro: {_limpio(cerebro)}\n"
        f"actualizada: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
        f"fuentes: {len(fuentes)}\n---\n\n"
        f"# {titulo}\n\n{cuerpo}\n"
        + (f"\n## Fuentes\n\n{cita_md}\n" if fuentes else ""),
        encoding="utf-8")

    _reconstruir_indice(cerebro)
    anotar(cerebro, ("escrita" if nueva else "revisada")
           + f" [[{_limpio(titulo)}]] — {len(fuentes)} fuentes, "
             f"{len(marcas)} citas")
    return {"success": True, "cerebro": _limpio(cerebro), "titulo": titulo,
            "nueva": nueva, "ruta": str(p), "citas": len(marcas),
            "fuentes": len(fuentes)}


def leer_pagina(cerebro: str, titulo: str) -> dict:
    for c in CARPETAS:
        p = _ruta_pagina(cerebro, titulo, c)
        if p is not None and p.is_file():
            return {"success": True, "titulo": titulo, "carpeta": c,
                    "texto": p.read_text(encoding="utf-8")}
    return {"success": False, "error": f"No hay una página «{titulo}»."}


# --- El índice, que es lo único que entra en el prompt ---------------------

def _primera_frase(texto: str) -> str:
    """De qué va la página, en una línea, sin inventarse nada.

    Se coge la primera línea de prosa de verdad: ni el frontmatter, ni el
    título, ni una lista. Si no hay, se dice que no hay.
    """
    lineas = texto.splitlines()
    # El frontmatter, fuera. Sólo cuenta si el archivo EMPIEZA por `---`: un
    # `---` a mitad de página es una regla horizontal, no metadatos.
    if lineas and lineas[0].strip() == "---":
        for i in range(1, len(lineas)):
            if lineas[i].strip() == "---":
                lineas = lineas[i + 1:]
                break

    prosa = ""
    for linea in lineas:
        s = linea.strip()
        if not s or s.startswith(("#", "-", "*", ">", "|", "[^", "_")):
            continue
        prosa = s
        break
    if not prosa:
        return "_sin resumen_"
    linea = MARCA.sub("", prosa)
    corte = linea.find(". ")
    if corte > 30:
        linea = linea[:corte + 1]
    return (linea[:160] + "…") if len(linea) > 160 else linea


def _reconstruir_indice(cerebro: str) -> str:
    """El índice se REGENERA, no se edita.

    Un índice que se va editando a mano se desincroniza de las páginas, y un
    índice desincronizado es peor que ninguno: manda al modelo a abrir páginas
    que no existen y le esconde las que sí. Se hace contando archivos, que es
    lo único que no puede mentir.
    """
    base = ruta(cerebro) / "wiki"
    if not base.is_dir():
        return ""
    trozos = [f"# Índice de {_limpio(cerebro)}\n",
              "_Regenerado solo. No editar a mano: se pisa._\n"]
    total = 0
    for c in CARPETAS:
        archivos = sorted((base / c).glob("*.md"))
        if not archivos:
            continue
        trozos.append(f"\n## {c}\n")
        for a in archivos:
            total += 1
            trozos.append(f"- [[{a.stem}]] — {_primera_frase(a.read_text(encoding='utf-8'))}")
    if not total:
        trozos.append("\n_Vacío todavía. Ingiere algo con `cerebro_ingerir`._")
    texto = "\n".join(trozos) + "\n"
    (base / "index.md").write_text(texto, encoding="utf-8")
    return texto


def indice(cerebro: str) -> str:
    """Lo que se le enseña al modelo para que decida qué página abrir."""
    p = ruta(cerebro) / "wiki" / "index.md"
    return p.read_text(encoding="utf-8") if p.is_file() else ""


def estado(cerebro: str) -> dict:
    if not existe(cerebro):
        return {"success": False, "error": f"No hay un cerebro «{cerebro}»."}
    pend = pendientes(cerebro)
    return {"success": True, "cerebro": _limpio(cerebro),
            "ruta": str(ruta(cerebro)),
            "documentos": len([f for f in (ruta(cerebro) / "raw").glob("*")
                               if f.is_file()]),
            "paginas": len(paginas(cerebro)),
            "pendientes": len(pend),
            "siguientes": [p["titulo"] for p in pend[:8]]}
