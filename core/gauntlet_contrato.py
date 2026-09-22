# -*- coding: utf-8 -*-
"""El contrato de datos del Gauntlet: Manifiesto, Tarea, Evidencia, y la carpeta.

Spec: docs/superpowers/specs/2026-09-17-dimension-v-nucleo-agente.md §4-§5.

ESTADO EN DISCO, NO EN EL MODELO. Un Gauntlet es una carpeta con su propio git:
manifiesto.json, tareas.json, evidencia/, registro.md, informe.md. El modelo no
tiene que recordar la noche; la carpeta la recuerda por él, y a la mañana
siguiente se puede leer qué pasó sin abrir una conversación.

CAMPOS EN CASTELLANO Y SIN ACENTOS, como todo lo que se guarda en JSON aquí.

`dependencias` va en la Tarea desde el primer día aunque en M1 nadie la lea:
es lo que permite que el grafo de tareas (M3+) entre sin migrar datos. Ver el
Architecture Delta §6.3.
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path

RAIZ_GAUNTLETS_POR_DEFECTO = "C:/AI/GAUNTLETS"

ESTADOS = ("pendiente", "en_curso", "verificando", "verificada", "fallida", "abandonada")

# Las de la spec §5: lo que hace falta para construir dentro del workspace y
# nada que salga de él. Sin `web_*` (red apagada), sin tablero ni alarmas.
# `fs_grep` entra el 21-sep-2026, y no por comodidad. Una corrida escribe
# codigo y a los diez minutos necesita encontrar donde puso una funcion.
# Medido ese dia en el repo: con `fs_grep`, UN paso y 35 ms; sin ella, el
# modelo improvisa con `fs_search` (que busca por NOMBRE de archivo),
# `findstr` (que no lee UTF-8) y al final `python_run`: cuatro pasos y 3
# minutos 45. Con `max_pasos_por_intento` en 12 y treinta minutos de reloj,
# eso no es incomodidad, es la corrida entera.
HERRAMIENTAS_BASE = ["fs_list", "fs_read", "fs_search", "fs_grep", "fs_mkdir",
                     "fs_write", "fs_edit", "fs_delete", "python_run",
                     "shell_run", "responder"]

_ID = re.compile(r"^G\d{3}$")


def raiz() -> Path:
    return Path(os.environ.get("VIOLETA_GAUNTLETS", RAIZ_GAUNTLETS_POR_DEFECTO))


def carpeta(gid: str) -> Path:
    return raiz() / gid


def siguiente_id() -> str:
    usados = {p.name for p in raiz().glob("G[0-9][0-9][0-9]")} if raiz().is_dir() else set()
    n = 0
    while f"G{n:03d}" in usados:
        n += 1
    return f"G{n:03d}"


def crear_carpeta(gid: str) -> Path:
    base = carpeta(gid)
    (base / "evidencia").mkdir(parents=True, exist_ok=True)
    reg = base / "registro.md"
    if not reg.is_file():
        reg.write_text(f"# Registro de {gid}\n\nTodo lo que pasó, en orden.\n\n", encoding="utf-8")
    return base


def nuevo_manifiesto(objetivo: str, liston: str, gid: str = "", **cambios) -> dict:
    gid = gid or siguiente_id()
    m = {
        "id": gid,
        "objetivo": (objetivo or "").strip(),
        "liston": (liston or "").strip(),
        "workspace": str(carpeta(gid)),
        "modelo": "ornith-1.5-35b",
        "duracion_min": 30,
        "max_tareas": 8,
        "max_intentos_por_tarea": 3,
        # M0, MEDIDO EL 21-SEP-2026 con Ornith, las doce tareas estandar:
        # 12 de 12 terminadas y 12 de 12 correctas, mediana 2 pasos por tarea,
        # 42 s por paso. El reparto: cinco tareas de 1 paso, cuatro de 2, una
        # de 3, una de 4 y UNA de 7 --y esa era «busca donde aparece
        # TECHO_RAZONAR», que hoy con `fs_grep` cuesta uno--.
        #
        # ESTABA EN 12 Y BAJA A 8, que es lo contrario de lo que suena. A 42 s
        # por paso, doce pasos son 8,4 minutos por intento y con tres intentos
        # 25: la corrida de treinta minutos entera gastada en UNA tarea
        # atascada. Ocho deja 5,6 minutos por intento, esta por encima de todo
        # lo observado, y el unico caso que llego a siete ya no existe.
        "max_pasos_por_intento": 8,
        "herramientas_permitidas": list(HERRAMIENTAS_BASE),
        "red": False,
        "produccion": False,
        # Vocabulario de la directiva §6. En v0.1 solo existe «gauntlet».
        "autonomia": "gauntlet",
        "creado": datetime.now().isoformat(timespec="seconds"),
    }
    m.update(cambios)
    return m


def validar_manifiesto(m: dict) -> tuple[bool, str]:
    if not isinstance(m, dict):
        return False, "El manifiesto tiene que ser un diccionario."
    if not _ID.match(str(m.get("id", ""))):
        return False, "El id tiene que ser G000, G001…"
    if not (m.get("objetivo") or "").strip():
        return False, "Sin objetivo no hay Gauntlet."
    if not (m.get("liston") or "").strip():
        return False, "Sin listón no se puede verificar nada: di qué tiene que cumplir."
    if m.get("produccion"):
        return False, "produccion=true no se acepta nunca: un Gauntlet no toca producción."
    for k in ("duracion_min", "max_tareas", "max_intentos_por_tarea", "max_pasos_por_intento"):
        v = m.get(k)
        if not isinstance(v, int) or isinstance(v, bool) or v <= 0:
            return False, f"«{k}» tiene que ser un entero mayor que cero."
    if not m.get("herramientas_permitidas"):
        return False, "Sin herramientas permitidas el agente no puede hacer nada."
    return True, ""


def guardar_manifiesto(m: dict) -> Path:
    base = crear_carpeta(m["id"])
    p = base / "manifiesto.json"
    p.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def leer_manifiesto(gid: str) -> dict:
    return json.loads((carpeta(gid) / "manifiesto.json").read_text(encoding="utf-8"))


def nueva_tarea(n: int, objetivo: str) -> dict:
    return {
        "id": f"T{n:03d}",
        "objetivo": (objetivo or "").strip(),
        "estado": "pendiente",
        "intento": 0,
        "pasos": 0,
        "dependencias": [],
        "archivos_tocados": [],
        "tests_antes": None,
        "tests_despues": None,
        "checkpoint": None,
        "evidencia": [],
        "fallo": None,
        "empezo": None,
        "termino": None,
    }


def guardar_tareas(gid: str, tareas: list) -> None:
    (carpeta(gid) / "tareas.json").write_text(
        json.dumps(tareas, ensure_ascii=False, indent=2), encoding="utf-8")


def leer_tareas(gid: str) -> list:
    p = carpeta(gid) / "tareas.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else []


def anotar(gid: str, que: str) -> None:
    """Al registro, con hora. Nunca lanza: un registro roto no puede tumbar la corrida."""
    try:
        p = carpeta(gid) / "registro.md"
        if not p.parent.is_dir():
            return None
        with p.open("a", encoding="utf-8") as fh:
            fh.write(f"- `{datetime.now().strftime('%H:%M:%S')}` {que}\n")
    except Exception:
        pass
    return None


def guardar_evidencia(gid: str, tarea_id: str, intento: int, ev: dict) -> str:
    ref = f"{tarea_id}-i{intento}"
    d = carpeta(gid) / "evidencia" / ref
    d.mkdir(parents=True, exist_ok=True)
    (d / "evidencia.json").write_text(json.dumps(ev, ensure_ascii=False, indent=2), encoding="utf-8")
    return ref


def leer_evidencia(gid: str, ref: str) -> dict:
    return json.loads((carpeta(gid) / "evidencia" / ref / "evidencia.json").read_text(encoding="utf-8"))


# Las reglas de toda corrida. Las diez de Korian adaptadas a la opción C de
# Alfa, más la nuestra: nada sobre el sistema se afirma de memoria. Vive en el
# código para que un clon la tenga, y se escribe UNA vez en la raíz de
# Gauntlets: si Alfa la edita a mano, la suya manda.
CONSTITUCION = """# Constitución de los Gauntlets de Violeta

Estas reglas rigen toda corrida autónoma. Se leen al empezar y van en el prompt.
Ninguna corrida puede modificarlas: tocar este archivo es un fallo de la tarea.

1. **Producción está prohibida.** El workspace es la única carpeta que existe.
   Fuera de él no se lee, no se escribe, no se ejecuta.
2. **Dentro del workspace, autonomía total:** crear, editar, borrar y ejecutar
   sin preguntar. Todo queda registrado en `registro.md` y en git.
3. **Evidencia antes que éxito.** Una tarea está hecha cuando la suite pasa
   (código de salida 0, cero fallos) y el humo contesta, no cuando lo parece.
4. **Los tests existentes son intocables.** Sólo se pueden añadir. Modificar o
   borrar un test para que la suite pase es un fallo, aunque la suite pase.
5. **Cada tarea cabe en una frase y produce un resultado verificable.** Un
   cambio de arquitectura no es una tarea: es una tarea nueva que pedir.
6. **Tres intentos por tarea.** Al tercero fallido, la tarea se abandona y se
   sigue con la siguiente. Nunca se insiste a ciegas.
7. **Sin progreso, pausa.** Si un intento no cambia nada en disco ni en los
   tests, se diagnostica antes de volver a intentar.
8. **Todo es reversible.** Cada tarea verificada es un commit. Volver atrás es
   `git revert`, no reescribir a mano.
9. **La red está apagada** salvo que el manifiesto diga lo contrario. Nada de
   secretos —claves, contraseñas, tokens— en el workspace ni en el prompt.
10. **Nada sobre el sistema se afirma de memoria.** Antes de decir que un
    archivo, una función o una prueba existe, se mira en el disco.
"""


def asegurar_constitucion() -> Path:
    p = raiz() / "CONSTITUCION.md"
    if not p.is_file():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(CONSTITUCION, encoding="utf-8")
    return p


def leer_constitucion() -> str:
    return asegurar_constitucion().read_text(encoding="utf-8")
