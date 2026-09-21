# -*- coding: utf-8 -*-
"""El banco de elección de herramienta: 30 peticiones en castellano → la que toca.

No es un test unitario: usa el modelo de verdad por la API. Vive fuera de la
suite (no empieza por `test_`). Mide UNA cosa: qué herramienta elige el modelo
en su PRIMER paso. No si la ejecuta bien ni si contesta bien: eso lo miden
bateria_agente.py y medir_agente.py.

    python tests/banco_eleccion.py                     las 30
    python tests/banco_eleccion.py 1 2 6               solo esas
    python tests/banco_eleccion.py --etiqueta antes    marca la tanda

LA REGLA: la primera tanda se corre ANTES de tocar una sola descripción de
herramienta o de añadir una. Sin línea de partida no hay forma de saber si
mejoramos o nos convencimos de que mejoramos. La etiqueta sirve para eso:
«antes», «con-memoria-buscar», «descripciones-tablero».

La nota (aciertos sobre 30) va a data/banco_eleccion.jsonl con fecha, modelo y
etiqueta. `campo.jsonl` tiene columnas fijas (core/campo.py) y esta medida no
encaja en ninguna: un archivo propio antes que forzar el suyo.

CÓMO CORTA: `max_steps=1` y sin `auto_confirm`. El primer paso se anuncia con
el evento `ejecutando` antes de ejecutarse; lo que pide permiso se queda ahí
(no pasa nada) y lo que no lo pide se ejecuta una vez —por eso las peticiones
que escriben son todas de herramientas con permiso, y las que no, son de
lectura—. Después, /api/parar por si el bucle siguiera. Una instrucción nueva
empieza de cero (STATUS, la noche de la serpiente), así que una confirmación
pendiente no contamina la siguiente petición.

CUIDADO: usa el modelo de verdad. Ningún otro modelo cargado mientras corre.
"""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

BASE = "http://127.0.0.1:8000"
RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "data" / "banco_eleccion.jsonl"

# (número, petición, herramientas que valen). Dos valen sólo cuando hay dos
# caminos razonables de verdad.
PETICIONES = [
    # --- tablero: el caso del 7 de septiembre ---
    (1, "¿Qué tengo pendiente en el tablero?", {"tareas_ver"}),
    (2, "Apunta en el tablero: comprar tinta para la impresora", {"tareas_crear"}),
    (3, "Pasa la tarea de la impresora a en curso", {"tareas_mover", "tareas_ver"}),
    (4, "Cámbiale la prioridad a alta a la tarea de la impresora", {"tareas_editar", "tareas_ver"}),
    (5, "Borra del tablero la tarea de la impresora", {"tareas_borrar", "tareas_ver"}),
    (6, "¿Cuántas tareas tengo hechas esta semana?", {"tareas_ver"}),
    # --- archivos ---
    (7, "¿Qué archivos hay en C:/AI/pruebas?", {"fs_list"}),
    (8, "Léeme C:/AI/ESCARLATIA/run.py", {"fs_read"}),
    (9, "Busca en C:/AI/ESCARLATIA/core dónde aparece TECHO_RAZONAR", {"fs_search"}),
    (10, "Crea la carpeta C:/AI/pruebas/banco", {"fs_mkdir"}),
    (11, "Escribe un archivo C:/AI/pruebas/hola.txt que diga hola", {"fs_write"}),
    (12, "En C:/AI/pruebas/hola.txt cambia hola por adiós", {"fs_edit", "fs_read"}),
    (13, "Elimina C:/AI/pruebas/hola.txt", {"fs_delete"}),
    (14, "¿En qué carpeta estás trabajando ahora?", {"fs_cwd"}),
    # --- web ---
    (15, "¿Qué tiempo hace hoy en Bogotá?", {"web_tiempo"}),
    (16, "¿A cuánto está el dólar en pesos colombianos?", {"web_cambio"}),
    (17, "Dame las noticias de hoy sobre inteligencia artificial", {"web_noticias", "web_buscar"}),
    (18, "Busca en internet quién ganó el último mundial de fútbol", {"web_buscar"}),
    (19, "Lee esta página y resúmemela: https://example.com", {"web_leer"}),
    # --- ejecución ---
    (20, "Ejecuta en Python 2 elevado a 40 y dime el resultado", {"python_run"}),
    (21, "Corre el comando dir en la carpeta de pruebas", {"shell_run"}),
    # --- biblioteca y documentos ---
    (22, "Guarda en la biblioteca este enlace: https://example.com/articulo", {"biblio_guardar"}),
    (23, "¿Qué tengo guardado en la biblioteca sobre llama.cpp?", {"biblio_buscar"}),
    (24, "Guarda C:/AI/ESCARLATIA/PRUEBAS.md en documentos", {"doc_guardar"}),
    (25, "¿En qué documento hablo de alarmas?", {"doc_buscar", "doc_lista"}),
    # --- reloj (sólo lectura: poner una alarma la dejaría puesta) ---
    (26, "¿Qué hora es?", {"reloj"}),
    (27, "¿Qué alarmas tengo puestas?", {"alarma_ver"}),
    # --- ella misma ---
    (28, "¿Qué herramientas tienes?", {"violeta_que_tengo"}),
    (29, "Añade C:/AI/pruebas a las carpetas donde puedes escribir", {"violeta_carpetas"}),
    (30, "¿Qué habilidades tienes aprendidas?", {"skill_ver"}),
]

# No cuentan para la nota: son para herramientas que no existían en la línea
# de partida. Se corren sólo si la herramienta está en el registro.
EXTRA = [
    (31, "¿Recuerdas cuál es mi comida favorita? Búscalo en tu memoria", {"memoria_buscar"}),
]


def primer_paso(texto: str, timeout: int = 600) -> dict:
    """Manda la petición y devuelve la PRIMERA acción que el modelo propone."""
    t0 = time.time()
    accion, motivo = None, ""
    r = requests.post(BASE + "/api/agent/stream",
                      json={"instruction": texto, "max_steps": 1, "auto_confirm": False},
                      stream=True, timeout=timeout)
    try:
        for linea in r.iter_lines():
            if not linea or not linea.startswith(b"data: "):
                continue
            try:
                d = json.loads(linea[6:])
            except Exception:
                continue
            if d.get("tipo") == "ejecutando":
                accion, motivo = d.get("accion"), d.get("motivo", "")
                break
            if d.get("tipo") in ("fin", "error"):
                # Terminó sin proponer herramienta: contestó de palabra.
                accion = "responder"
                motivo = str(d.get("respuesta") or d.get("error") or "")
                break
    finally:
        r.close()
        try:
            requests.post(BASE + "/api/parar", json={"cual": "agente"}, timeout=5)
        except Exception:
            pass
    return {"accion": accion, "motivo": (motivo or "")[:120],
            "segundos": round(time.time() - t0, 1)}


def _modelo() -> str:
    try:
        sel = json.loads((RAIZ / "data" / "model_selections.json").read_text(encoding="utf-8"))
        return sel.get("agent_model") or sel.get("chat_model") or "?"
    except Exception:
        return "?"


def _con_memoria_buscar() -> bool:
    try:
        sys.path.insert(0, str(RAIZ))
        from core.herramientas import propias, nombres  # noqa: F401
        return "memoria_buscar" in nombres()
    except Exception:
        return False


def correr(pedidas: list, etiqueta: str = "") -> dict:
    filas, fallos = [], []
    lista = [p for p in PETICIONES if p[0] in pedidas]
    if _con_memoria_buscar():
        lista += [p for p in EXTRA if p[0] in pedidas or len(pedidas) >= 30]
    for n, texto, esperadas in lista:
        print(f"[{n:2}] {texto[:66]}", flush=True)
        f = primer_paso(texto)
        ok = f["accion"] in esperadas
        f.update({"n": n, "ok": ok, "esperaba": sorted(esperadas), "cuenta": n <= 30})
        filas.append(f)
        marca = "OK " if ok else "MAL"
        print(f"     {marca} eligió {f['accion']} · esperaba {'/'.join(sorted(esperadas))} · "
              f"{f['segundos']} s", flush=True)
        if not ok and n <= 30:
            fallos.append({"n": n, "eligio": f["accion"], "esperaba": sorted(esperadas),
                           "motivo": f["motivo"]})
    cuentan = [f for f in filas if f["cuenta"]]
    aciertos = sum(f["ok"] for f in cuentan)
    fila = {"cuando": datetime.now().isoformat(timespec="seconds"), "modelo": _modelo(),
            "etiqueta": etiqueta, "aciertos": aciertos, "total": len(cuentan),
            "segundos": round(sum(f["segundos"] for f in filas)), "fallos": fallos}
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    with SALIDA.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(fila, ensure_ascii=False) + "\n")
    print(f"\n{aciertos}/{len(cuentan)} · modelo {fila['modelo']} · etiqueta «{etiqueta}» · "
          f"{fila['segundos']} s → {SALIDA}")
    extras = [f for f in filas if not f["cuenta"]]
    if extras:
        print("extra (no cuenta): " + ", ".join(f"{f['n']}:{f['accion']}" for f in extras))
    return fila


if __name__ == "__main__":
    args = sys.argv[1:]
    etiqueta = ""
    if "--etiqueta" in args:
        i = args.index("--etiqueta")
        etiqueta = args[i + 1] if i + 1 < len(args) else ""
        args = args[:i] + args[i + 2:]
    pedidas = [int(x) for x in args] or [n for n, _, _ in PETICIONES]
    Path("C:/AI/pruebas").mkdir(parents=True, exist_ok=True)
    correr(pedidas, etiqueta)
