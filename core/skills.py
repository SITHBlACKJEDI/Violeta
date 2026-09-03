"""Skills: enseñarle a Violeta CÓMO hacer algo, sin programar nada.

Una herramienta le da una capacidad nueva —leer un archivo, buscar en
internet— y hay que escribirla en Python. Una skill no le da ninguna
capacidad: le da un PROCEDIMIENTO con las que ya tiene. «Cuando te pida
revisar código, léelo entero antes de opinar, señala solo lo que esté mal, y
di la línea exacta.» Eso no es código: es un texto.

Por eso una skill es un archivo Markdown y no una clase. Alfa puede escribir
una, copiar una de internet, pedírsela a Violeta en el chat, o pasársela a
otro usuario por correo. Ese es todo el diseño.

    data/skills/revisar-codigo.md

    ---
    descripcion: Revisa un archivo buscando errores y los explica
    disparadores: revisa, revisar, échale un ojo
    activa: true
    ---

    Cuando te pidan revisar un archivo:
    1. Léelo entero antes de opinar
    2. Señala solo lo que esté MAL, no lo que harías distinto
    3. Di la línea exacta de cada problema

CÓMO LLEGAN AL MODELO. No todas, todo el rato: eso ahogaría el prompt igual
que lo ahogaban las catorce herramientas de MCP. Solo entran las que
DISPARAN — porque lo que pidió Alfa coincide con una de sus palabras, o
porque la nombró. Las demás existen y no cuestan nada.

EL FRONTMATTER SE PARSEA A MANO. Añadir PyYAML por seis campos rompería la
regla de las cinco dependencias, y el formato es de dos líneas de código.
"""
from __future__ import annotations

import os
import re
import unicodedata
from datetime import datetime
from pathlib import Path

_POR_DEFECTO = Path(__file__).parent.parent / "data" / "skills"

# Un nombre de skill es también un nombre de archivo. Se limita a lo que no
# puede hacer daño: nada de rutas, nada de subir un directorio.
_NOMBRE_OK = re.compile(r"^[a-z0-9][a-z0-9_-]{0,58}$")

TOPE_INSTRUCCIONES = 8000   # una skill es un procedimiento, no un manual


def carpeta() -> Path:
    base = os.environ.get("VIOLETA_DATA_DIR")
    ruta = (Path(base) / "skills") if base else _POR_DEFECTO
    ruta.mkdir(parents=True, exist_ok=True)
    return ruta


def normalizar_nombre(texto: str) -> str:
    """'Revisar Código' -> 'revisar-codigo'. Sin acentos, sin espacios."""
    texto = unicodedata.normalize("NFKD", (texto or "").strip().lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[^a-z0-9]+", "-", texto).strip("-")
    return texto[:58]


def _sin_acentos(t: str) -> str:
    t = unicodedata.normalize("NFKD", (t or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c))


# --- El archivo ------------------------------------------------------------

def _leer_archivo(ruta: Path) -> dict | None:
    """Un .md con frontmatter -> dict. None si no se puede leer."""
    try:
        texto = ruta.read_text(encoding="utf-8")
    except Exception:
        return None

    cabecera, cuerpo = {}, texto
    if texto.startswith("---"):
        partes = texto.split("---", 2)
        if len(partes) >= 3:
            cuerpo = partes[2].lstrip("\n")
            for linea in partes[1].strip().splitlines():
                if ":" in linea:
                    k, _, v = linea.partition(":")
                    cabecera[k.strip().lower()] = v.strip()

    disparadores = [d.strip() for d in
                    (cabecera.get("disparadores") or "").split(",") if d.strip()]
    return {
        "nombre": ruta.stem,
        "descripcion": cabecera.get("descripcion", ""),
        "disparadores": disparadores,
        # Solo "false" apaga. Una skill sin el campo está encendida: lo
        # contrario haría que una copiada de internet no funcione y nadie
        # sepa por qué.
        "activa": cabecera.get("activa", "true").strip().lower() != "false",
        "autor": cabecera.get("autor", ""),
        "creada": cabecera.get("creada", ""),
        "instrucciones": cuerpo.strip(),
        "lineas": len(cuerpo.strip().splitlines()),
    }


def _escribir_archivo(s: dict) -> Path:
    ruta = carpeta() / f"{s['nombre']}.md"
    cabecera = [
        "---",
        f"descripcion: {s.get('descripcion', '')}",
        f"disparadores: {', '.join(s.get('disparadores') or [])}",
        f"activa: {'true' if s.get('activa', True) else 'false'}",
        f"autor: {s.get('autor', 'Alfa')}",
        f"creada: {s.get('creada') or datetime.now().strftime('%Y-%m-%d')}",
        "---",
        "",
    ]
    ruta.write_text("\n".join(cabecera) + s.get("instrucciones", "").strip() + "\n",
                    encoding="utf-8")
    return ruta


# --- Lo que se usa desde fuera --------------------------------------------

def listar() -> list[dict]:
    skills = [s for s in (_leer_archivo(r) for r in sorted(carpeta().glob("*.md"))) if s]
    return skills


def leer(nombre: str) -> dict | None:
    nombre = normalizar_nombre(nombre)
    ruta = carpeta() / f"{nombre}.md"
    return _leer_archivo(ruta) if ruta.is_file() else None


def guardar(nombre: str, descripcion: str, instrucciones: str,
            disparadores=None, activa: bool = True, autor: str = "Alfa") -> dict:
    """Crea o reemplaza una skill. La usan la interfaz y la propia Violeta."""
    nombre = normalizar_nombre(nombre)
    if not _NOMBRE_OK.match(nombre):
        return {"success": False,
                "error": "El nombre solo puede llevar letras, números y guiones."}
    if not (instrucciones or "").strip():
        return {"success": False,
                "error": "Una skill sin instrucciones no enseña nada."}
    if len(instrucciones) > TOPE_INSTRUCCIONES:
        return {"success": False,
                "error": (f"Son {len(instrucciones)} caracteres y el tope son "
                          f"{TOPE_INSTRUCCIONES}: una skill es un procedimiento, "
                          f"no un manual. Pártela en varias.")}

    if isinstance(disparadores, str):
        disparadores = [d.strip() for d in disparadores.split(",") if d.strip()]
    previa = leer(nombre)
    s = {"nombre": nombre, "descripcion": (descripcion or "").strip(),
         "instrucciones": instrucciones.strip(),
         "disparadores": disparadores or [], "activa": activa, "autor": autor,
         "creada": (previa or {}).get("creada", "")}
    _escribir_archivo(s)
    return {"success": True, "skill": leer(nombre),
            "reemplazada": previa is not None}


def borrar(nombre: str) -> dict:
    nombre = normalizar_nombre(nombre)
    ruta = carpeta() / f"{nombre}.md"
    if not ruta.is_file():
        return {"success": False, "error": f"No existe la skill '{nombre}'."}
    ruta.unlink()
    return {"success": True, "nombre": nombre}


def encender(nombre: str, activa: bool) -> dict:
    s = leer(nombre)
    if not s:
        return {"success": False, "error": f"No existe la skill '{nombre}'."}
    s["activa"] = activa
    _escribir_archivo(s)
    return {"success": True, "skill": leer(nombre)}


# --- Cuáles entran en el prompt -------------------------------------------

def buscar_relevantes(peticion: str, tope: int = 3) -> list[dict]:
    """Las que disparan con lo que pidió Alfa.

    No entran todas: catorce skills en el prompt lo ahogarían igual que
    ahogaban las catorce herramientas de MCP. Se puntúa y entran las mejores.

      +10  la nombró tal cual («usa la skill revisar-codigo»)
      +3   una de sus palabras disparadoras aparece
      +1   una palabra de su descripción aparece
    """
    p = _sin_acentos(peticion)
    if not p.strip():
        return []
    puntuadas = []
    for s in listar():
        if not s["activa"]:
            continue
        punto = 0
        if _sin_acentos(s["nombre"]) in p or s["nombre"].replace("-", " ") in p:
            punto += 10
        for d in s["disparadores"]:
            if _sin_acentos(d) in p:
                punto += 3
        for palabra in _sin_acentos(s["descripcion"]).split():
            if len(palabra) > 4 and palabra in p:
                punto += 1
        if punto:
            puntuadas.append((punto, s))
    puntuadas.sort(key=lambda x: -x[0])
    return [s for _, s in puntuadas[:tope]]


def bloque_prompt(peticion: str) -> str:
    """El texto que se le inyecta. Vacío si ninguna dispara."""
    relevantes = buscar_relevantes(peticion)
    if not relevantes:
        return ""
    partes = ["HABILIDADES QUE APLICAN A ESTO (Alfa te las enseñó; síguelas):"]
    for s in relevantes:
        partes.append(f"\n### {s['nombre']} — {s['descripcion']}\n{s['instrucciones']}")
    return "\n".join(partes)


def resumen() -> dict:
    todas = listar()
    return {"total": len(todas),
            "activas": sum(1 for s in todas if s["activa"]),
            "nombres": [s["nombre"] for s in todas]}
